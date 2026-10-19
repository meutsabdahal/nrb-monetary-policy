"""Derive the stance lexicon from the lexicon_dev documents only.

Every function that reads documents calls nrbnlp.splits.guard_lexicon_inputs first,
with the documents it will read and the columns it will read from them. A lexicon_test
document, a document outside lexicon_dev or a registry rate column raises before
anything is read. Rate data is never read here.

R1 counts each candidate's forms in the pooled prose segments of the lexicon_dev
documents that are in scope (nrbnlp.scope: the body, the primary scope since decision
7, or every prose segment): runs of tokens, ignoring case, with overlaps between
candidates resolved as in scoring clause S3 (longest first, then earliest), so "repo"
inside "reverse repo" counts only for "reverse repo". A candidate with fewer
occurrences than R1's min_occurrences is withheld with its count, never deleted. A
candidate already dropped, failed under R2 or excluded keeps its count but is not
withheld again.

The audit lists every occurrence of every lexicon term on the lexicon_dev prose, with
whether it fired, for the R6 sense-purity judgement. A two_way occurrence that a hold
word kept from pairing (S11) names that hold word in held_by. The monetary and
hold_correct columns are left empty for the user's judgements: R6 purity, and whether
the hold word says that the instrument itself is unchanged.
"""

import re
from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

from nrbnlp.config import Config
from nrbnlp.lm_scoring import word_spans, words
from nrbnlp.registry import STATUS_COLUMNS, read_unavailable
from nrbnlp.scope import SCOPES, in_scope
from nrbnlp.splits import guard_lexicon_inputs
from nrbnlp.stance import Lexicon, resolve_matches, segment_hits, segment_holds

# The only columns read from segment files: no registry column, so no rate column. The
# section columns let nrbnlp.scope.in_scope tell the body.
SEGMENT_COLUMNS = ("doc_id", "seg_id", "para_id", "text", "is_prose", "section_id", "section")
# Roles whose occurrences the audit lists: every entry role (negators come from config).
AUDITED_ROLES = ("two_way", "one_way", "direction")

_WITHHELD_BLOCK = re.compile(
    r"^# Candidates withheld by R1.*?^withheld_by_r1:[^\n]*\n(?:  [^\n]*\n)*\n?", re.M | re.S
)


@dataclass(frozen=True)
class Candidate:
    term: str
    forms: tuple[str, ...]
    out: str | None = None  # why it is already out of the lexicon, if it is


def load_candidates(path: Path) -> list[Candidate]:
    """Candidates with their forms. Every candidate must list forms, each in one candidate."""
    values = yaml.safe_load(path.read_text(encoding="utf-8"))
    candidates, owner = [], {}
    for raw in values["terms"]:
        forms = tuple(raw.get("forms") or ())
        if not forms:
            raise ValueError(f"{raw['term']}: no forms; fix forms before R1 runs")
        for form in forms:
            key = tuple(words(form))
            if not key:
                raise ValueError(f"{raw['term']}: form {form!r} has no tokens")
            if owner.setdefault(key, raw["term"]) != raw["term"]:
                raise ValueError(f"form {form!r} is in both {owner[key]} and {raw['term']}")
        out = None
        if str(raw.get("class", "")).startswith("dropped"):
            out = "dropped"
        elif str(raw.get("r2", "")).startswith("fail"):
            out = "failed_r2"
        elif raw.get("excluded"):
            out = "excluded"
        candidates.append(Candidate(raw["term"], forms, out))
    return candidates


def unavailable_dev(config: Config, doc_ids: Sequence[str]) -> dict[str, str]:
    """The lexicon_dev documents marked unavailable in the registry, with their reasons.

    Calls the leakage guard first, and reads only the registry's status columns.
    """
    guard_lexicon_inputs(doc_ids, config.values["splits"], STATUS_COLUMNS)
    return read_unavailable(config.path(config.values["registry"]["path"]), doc_ids)


def read_dev_prose(
    config: Config, doc_ids: Sequence[str], scope: str
) -> tuple[pd.DataFrame, list[str]]:
    """Prose segments in scope of lexicon_dev documents, and those with no segment file.

    scope is body or document (nrbnlp.scope). Calls the leakage guard before reading
    anything.
    """
    if scope not in SCOPES:
        raise ValueError(f"scope {scope!r} is not one of {', '.join(SCOPES)}")
    guard_lexicon_inputs(doc_ids, config.values["splits"], SEGMENT_COLUMNS)
    interim = config.path(config.values["paths"]["interim"])
    name = config.values["segmentation"]["segments_name"]
    frames, missing = [], []
    for doc_id in doc_ids:
        path = interim / name.format(doc_id=doc_id)
        if not path.is_file():
            missing.append(doc_id)
            continue
        frame = pd.read_parquet(path, columns=list(SEGMENT_COLUMNS))
        frames.append(frame[in_scope(frame, scope)])
    if not frames:
        return pd.DataFrame(columns=list(SEGMENT_COLUMNS)), missing
    return pd.concat(frames, ignore_index=True), missing


def r1_counts(
    segments: Iterable[tuple[str, str]], candidates: Sequence[Candidate]
) -> dict[str, tuple[int, int]]:
    """Occurrences and documents of each candidate in (doc_id, text) prose segments."""
    forms = {candidate.term: candidate.forms for candidate in candidates}
    occurrences: Counter[str] = Counter()
    documents: defaultdict[str, set[str]] = defaultdict(set)
    for doc_id, text in segments:
        for term, _, _, _ in resolve_matches(words(text), forms):
            occurrences[term] += 1
            documents[term].add(doc_id)
    return {c.term: (occurrences[c.term], len(documents[c.term])) for c in candidates}


def r1_status(candidate: Candidate, occurrences: int, min_occurrences: int) -> str:
    """passed, withheld_by_r1, or why the candidate was already out."""
    if candidate.out is not None:
        return candidate.out
    return "passed" if occurrences >= min_occurrences else "withheld_by_r1"


def with_withheld(lexicon_text: str, withheld: Sequence[tuple[str, int]]) -> str:
    """The lexicon file text with its withheld_by_r1 block written or replaced.

    The block goes just before the terms list and the comment lines directly above it,
    so a comment on the terms stays with them; nothing else in the file changes.
    """
    lines = [
        "# Candidates withheld by R1: fewer occurrences than min_occurrences in the",
        "# pooled lexicon_dev prose. Written by scripts/07_derive_lexicon.py; never deleted.",
    ]
    if withheld:
        lines.append("withheld_by_r1:")
        lines += [f'  - {{term: "{term}", count: {count}}}' for term, count in withheld]
    else:
        lines.append("withheld_by_r1: []")
    block = "\n".join(lines) + "\n\n"
    text = _WITHHELD_BLOCK.sub("", lexicon_text)
    position = re.search(r"^(?:#[^\n]*\n)*terms:", text, re.M)
    if position is None:
        raise ValueError("the lexicon file has no terms list")
    return text[: position.start()] + block + text[position.start() :]


def occurrence_rows(text: str, lexicon: Lexicon) -> list[dict[str, Any]]:
    """Every occurrence of every audited lexicon term in one segment, fired or not.

    Occurrences of a term are its own forms' matches, longest first; whether one fired
    comes from the engine's hits for the segment, and whether a hold word kept it from
    pairing from the engine's holds.
    """
    tokens, spans = words(text), word_spans(text)
    hits = segment_hits(text, lexicon)
    holds = {(hold.term, hold.start): hold for hold in segment_holds(text, lexicon)}
    fired = {(hit.term, hit.start): hit for hit in hits}
    paired = {hit.direction_start: hit for hit in hits if hit.direction_start is not None}
    rows = []
    for entry in lexicon.entries:
        if entry.role not in AUDITED_ROLES:
            continue
        blocked = resolve_matches(tokens, {"blocked": entry.blocked})
        anchors = resolve_matches(tokens, {"anchor": entry.anchors})
        for _, form, start, last in resolve_matches(tokens, {entry.term: entry.forms}):
            if entry.role == "direction":
                hit = paired.get(start)
                hit = hit if hit is not None and hit.direction == form else None
            else:
                hit = fired.get((entry.term, start))
            held = holds.get((entry.term, start)) if entry.role == "two_way" else None
            near_anchor = any(
                max(a_start - last, start - a_last, 0) <= lexicon.window
                for _, _, a_start, a_last in anchors
            )
            rows.append(
                {
                    "term": entry.term,
                    "role": entry.role,
                    "polarity": entry.polarity,
                    "form": form,
                    "span": text[spans[start][0] : spans[last][1]],
                    "token": start,
                    "fired": hit is not None,
                    "stance": hit.stance if hit else None,
                    "voided": hit.voided if hit else None,
                    "direction_word": hit.direction if hit and entry.role == "two_way" else None,
                    "distance": hit.distance if hit else None,
                    "tie": hit.tie if hit and entry.role == "two_way" else None,
                    "paired_with": hit.term if hit and entry.role == "direction" else None,
                    "anchor_present": near_anchor if entry.anchors else None,
                    "blocked": any(b <= start and last <= e for _, _, b, e in blocked),
                    # Left empty for the user: R6 purity (monetary sense, yes or no) and,
                    # for a held occurrence, whether the hold word says the instrument
                    # itself is unchanged.
                    "monetary": None,
                    "held_by": held.hold_word if held else None,
                    "hold_correct": None,
                    "sentence": text,
                }
            )
    return sorted(rows, key=lambda row: row["token"])


def term_summary(rows: Sequence[Mapping[str, Any]], lexicon: Lexicon) -> pd.DataFrame:
    """Per audited term: occurrences, hits, voided hits, ties, held, documents, never fired.

    rows are occurrence_rows output with the caller's doc_id added to each.
    """
    table = []
    for entry in lexicon.entries:
        if entry.role not in AUDITED_ROLES:
            continue
        mine = [row for row in rows if row["term"] == entry.term and row["role"] == entry.role]
        live = [row for row in mine if row["fired"] and not row["voided"]]
        table.append(
            {
                "term": entry.term,
                "role": entry.role,
                "polarity": entry.polarity,
                "occurrences": len(mine),
                "hits": len(live),
                "voided": sum(bool(row["fired"] and row["voided"]) for row in mine),
                # Pairs decided by the tie rule (S5): decision 3's audit count.
                "ties": sum(bool(row["fired"] and row["tie"]) for row in mine),
                # Occurrences a hold word kept from pairing (S11).
                "held": sum(row["held_by"] is not None for row in mine),
                "documents": len({row["doc_id"] for row in live}),
                "never_fired": not any(row["fired"] for row in mine),
            }
        )
    return pd.DataFrame(table)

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

The R6 audit (eighth amendment of the decision log) lists the scored hits on the
lexicon_dev prose in scope, and each two_way occurrence a hold word kept from pairing
(S11) with that hold word in held_by. The monetary and hold_correct columns are left
empty for the user's judgements: the monetary sense with the direction right, and
whether the hold word says that the instrument itself is unchanged. Direction words,
unpaired words, blocked forms and voided hits are counted, not listed. A segment that
names another central bank is not scored (S13), so it gives no row and no count.

When the lexicon changes after judgements exist, the judgements carry over to the rows
that still exist (eleventh amendment, K6), and the new rows are left blank for the user.
"""

import io
import math
import random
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
from nrbnlp.splits import derivation_docs, guard_lexicon_inputs
from nrbnlp.stance import (
    Lexicon,
    names_other_bank,
    resolve_matches,
    segment_hits,
    segment_holds,
    segment_occurrences,
)

# The only columns read from segment files: no registry column, so no rate column. The
# section columns let nrbnlp.scope.in_scope tell the body.
SEGMENT_COLUMNS = ("doc_id", "seg_id", "para_id", "text", "is_prose", "section_id", "section")
# The R6 worksheet's columns and the summary's counts (eighth amendment, H5). unscored
# applies to two_way terms, paired_hits and unpaired to direction words.
WORKSHEET_COLUMNS = (
    "term", "role", "row_type", "doc_id", "seg_id", "span", "stance", "direction_word",
    "direction_term", "held_by", "negator", "tie", "sampled", "sentence", "monetary",
    "hold_correct",
)  # fmt: skip
# What identifies a worksheet row, to tell whether a judged worksheet still matches the
# audit; and the judgement values (eighth and ninth amendments).
ROW_KEY = ("doc_id", "seg_id", "term", "row_type", "span", "direction_word", "held_by", "sampled")
JUDGEMENT_VALUES = ("y", "n")
SUMMARY_COUNTS = (
    "occurrences", "hits", "ties", "held", "negation_voided", "in_blocked", "unscored",
    "paired_hits", "unpaired",
)  # fmt: skip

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


def r6_segment(text: str, lexicon: Lexicon) -> tuple[list[dict[str, Any]], Counter]:
    """One segment's R6 worksheet rows, and its counts keyed (term, count name).

    Rows (eighth amendment, H1) are the scored hits, not voided: a one_way term's
    occurrence that scores, or a two_way instrument's hit with the direction word it
    took; and each two_way occurrence a hold word kept from pairing (S11). Direction
    words get no rows. The counts are those of SUMMARY_COUNTS, from the occurrences the
    engine resolved, plus in_blocked: occurrences of a term's forms inside one of its
    blocked collocations, which the engine never considers. A segment that names another
    central bank has neither (S13).
    """
    if names_other_bank(text, lexicon):
        return [], Counter()
    tokens, spans = words(text), word_spans(text)
    hits = segment_hits(text, lexicon)
    holds = segment_holds(text, lexicon)
    occurrences = segment_occurrences(text, lexicon)
    direction_at = {o.start: o.term for o in occurrences if o.role == "direction"}
    direction_term = {
        form.lower(): e.term for e in lexicon.entries if e.role == "direction" for form in e.forms
    }
    counts: Counter = Counter()
    for occurrence in occurrences:
        counts[occurrence.term, "occurrences"] += 1
    for entry in lexicon.entries:
        if not entry.blocked:
            continue
        blocked = resolve_matches(tokens, {"blocked": entry.blocked})
        for _, _, start, last in resolve_matches(tokens, {entry.term: entry.forms}):
            if any(b_start <= start and last <= b_last for _, _, b_start, b_last in blocked):
                counts[entry.term, "in_blocked"] += 1

    def span(start: int, form: str) -> str:
        return text[spans[start][0] : spans[start + len(words(form)) - 1][1]]

    rows, paired = [], set()
    for hit in hits:
        paired_term = direction_at.get(hit.direction_start) if hit.role == "two_way" else None
        if hit.direction_start is not None:
            paired.add(hit.direction_start)
        if hit.voided:
            counts[hit.term, "negation_voided"] += 1
            if paired_term:
                counts[paired_term, "negation_voided"] += 1
            continue
        counts[hit.term, "hits"] += 1
        counts[hit.term, "ties"] += hit.tie
        if paired_term:
            counts[paired_term, "paired_hits"] += 1
        rows.append(
            {
                "term": hit.term,
                "role": hit.role,
                "row_type": "hit",
                "token": hit.start,
                "span": span(hit.start, hit.form),
                "stance": hit.stance,
                "direction_word": hit.direction,
                "direction_term": paired_term,
                "held_by": None,
                "tie": hit.tie if hit.role == "two_way" else None,
            }
        )
    for hold in holds:
        counts[hold.term, "held"] += 1
        rows.append(
            {
                "term": hold.term,
                "role": "two_way",
                "row_type": "held",
                "token": hold.start,
                "span": span(hold.start, hold.form),
                "stance": None,
                # The direction word it would have taken.
                "direction_word": hold.direction,
                "direction_term": direction_term.get(hold.direction.lower()),
                "held_by": hold.hold_word,
                "tie": None,
            }
        )
    for occurrence in occurrences:
        if occurrence.role == "direction" and occurrence.start not in paired:
            counts[occurrence.term, "unpaired"] += 1
    for entry in lexicon.entries:
        if entry.role == "two_way":
            scored = sum(counts[entry.term, k] for k in ("hits", "negation_voided", "held"))
            counts[entry.term, "unscored"] += counts[entry.term, "occurrences"] - scored
    for row in rows:
        # A voided hit is no row, so no row has a negator within the window (S7).
        row.update(negator=None, sentence=text, monetary=None, hold_correct=None)
    return sorted(rows, key=lambda row: row["token"]), counts


def r6_sample(
    rows: Sequence[dict[str, Any]], lexicon: Lexicon, size: int, seed: int
) -> list[dict[str, Any]]:
    """The worksheet rows with sampled set (eighth amendment, H4), in the rows' order.

    A term with more than size hit rows has size of them drawn for its purity, from a
    generator seeded with seed and the term, so one term's draw never depends on
    another's. All instrument rows stay (direction words use every instrument hit); a
    one_way term keeps only its sampled rows. Held rows are always kept and are not
    part of any term's sample (sampled is None).
    """
    chosen: set[int] = set()
    drop: set[int] = set()
    for entry in lexicon.entries:
        mine = [i for i, row in enumerate(rows) if row["term"] == entry.term
                and row["row_type"] == "hit"]  # fmt: skip
        if len(mine) <= size:
            chosen.update(mine)
            continue
        picked = set(random.Random(f"{seed}:{entry.term}").sample(mine, size))
        chosen.update(picked)
        if entry.role == "one_way":
            drop.update(set(mine) - picked)
    return [
        {**row, "sampled": (i in chosen) if row["row_type"] == "hit" else None}
        for i, row in enumerate(rows)
        if i not in drop
    ]


def r6_summary(
    counts: Mapping[tuple[str, str], int],
    documents: Mapping[str, set[str]],
    rows: Sequence[Mapping[str, Any]],
    lexicon: Lexicon,
) -> pd.DataFrame:
    """Per term: the counts of r6_segment summed over documents, rows and sample size.

    documents maps a term to the documents it occurs in. rows are r6_sample output. A
    direction word's purity uses every instrument hit it took part in, so its sample
    size is its paired_hits. No per-document score or total is computed.
    """
    table = []
    for entry in lexicon.entries:
        term = entry.term
        mine = [row for row in rows if row["term"] == term]
        row = {
            "term": term,
            "role": entry.role,
            "polarity": entry.polarity,
            "occurrences": counts.get((term, "occurrences"), 0),
            "documents": len(documents.get(term, ())),
            "hits": counts.get((term, "hits"), 0),
            "rows": len(mine),
            "sample_size": sum(bool(r["sampled"]) for r in mine),
            **{name: counts.get((term, name), 0) for name in SUMMARY_COUNTS[2:]},
        }
        if entry.role == "direction":
            row["sample_size"] = row["paired_hits"]
            row["never_fires"] = row["paired_hits"] == 0
        else:
            row["never_fires"] = row["hits"] == 0
        table.append(row)
    return pd.DataFrame(table)


def r6_audit(
    config: Config, lexicon: Lexicon, scope: str
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """The R6 worksheet and summary of the lexicon_dev prose in scope, and what was read.

    Reads the pinned derivation set (splits.lexicon_derivation_docs) only, through
    unavailable_dev and read_dev_prose, which call the leakage guard first. The
    worksheet has WORKSHEET_COLUMNS, sampled with config's stance.r6 sample_size and
    seed.
    """
    r6 = config.values["stance"]["r6"]
    doc_ids = derivation_docs(config.values["splits"])
    unavailable = unavailable_dev(config, doc_ids)
    prose, missing = read_dev_prose(config, [d for d in doc_ids if d not in unavailable], scope)
    rows: list[dict[str, Any]] = []
    counts: Counter = Counter()
    documents: defaultdict[str, set[str]] = defaultdict(set)
    for segment in prose.itertuples(index=False):
        found, segment_counts = r6_segment(segment.text, lexicon)
        rows += [{"doc_id": segment.doc_id, "seg_id": segment.seg_id, **row} for row in found]
        counts.update(segment_counts)
        for (term, name), n in segment_counts.items():
            if name == "occurrences" and n:
                documents[term].add(segment.doc_id)
    rows = r6_sample(rows, lexicon, int(r6["sample_size"]), int(r6["seed"]))
    worksheet = pd.DataFrame(rows, columns=list(WORKSHEET_COLUMNS))
    read = {
        "unavailable": unavailable,
        "missing": missing,
        "documents": prose["doc_id"].nunique(),
        "segments": len(prose),
        "other_bank_segments": sum(names_other_bank(text, lexicon) for text in prose["text"]),
    }
    return worksheet, r6_summary(counts, documents, rows, lexicon), read


def as_written(frame: pd.DataFrame) -> pd.DataFrame:
    """frame as a CSV writes and reads it back: every cell a string, a missing one ""."""
    text = frame.to_csv(index=False, lineterminator="\n")
    return pd.read_csv(io.StringIO(text), dtype=str, keep_default_na=False)


def row_keys(frame: pd.DataFrame) -> Counter:
    """The worksheet's rows by ROW_KEY, as written, counted."""
    return Counter(as_written(frame)[list(ROW_KEY)].itertuples(index=False, name=None))


def judged(frame: pd.DataFrame) -> bool:
    """Whether any row of a worksheet as written holds a judgement."""
    cells = frame[["monetary", "hold_correct"]].astype(str).apply(lambda c: c.str.strip())
    return bool((cells != "").to_numpy().any())


def carry_judgements(
    existing: pd.DataFrame, fresh: pd.DataFrame
) -> tuple[pd.DataFrame, pd.Series, int]:
    """The fresh worksheet with the judgements of the rows that still exist (K6).

    Both are worksheets; existing is as written. A fresh row still exists when a judged
    row has its ROW_KEY. Where several rows share a key, the judgements carry only when
    fresh has no more rows with that key than existing, and either the counts match
    (carried in order) or the judgements agree; otherwise every fresh row with that key
    is left blank. Returns the worksheet as written, which fresh rows were left blank
    (the new rows), and how many existing rows no longer exist.
    """
    columns = ["monetary", "hold_correct"]
    out = as_written(fresh)
    old: defaultdict[tuple, list[tuple[str, ...]]] = defaultdict(list)
    for key, values in zip(
        existing[list(ROW_KEY)].itertuples(index=False, name=None),
        existing[columns].itertuples(index=False, name=None),
        strict=True,
    ):
        old[key].append(values)
    keys = list(out[list(ROW_KEY)].itertuples(index=False, name=None))
    wanted = Counter(keys)
    taken: Counter = Counter()
    new = []
    for i, key in enumerate(keys):
        values = old.get(key, [])
        carries = 0 < wanted[key] <= len(values) and (
            wanted[key] == len(values) or len(set(values)) == 1
        )
        if carries:
            out.loc[i, columns] = list(values[taken[key]])
            taken[key] += 1
        new.append(not carries)
    removed = sum(max(len(values) - wanted[key], 0) for key, values in old.items())
    return out, pd.Series(new, index=out.index), removed


def r6_purity(frame: pd.DataFrame, lexicon: Lexicon, min_purity: float) -> pd.DataFrame:
    """Purity with its n per term, direction word and hold word (eighth, ninth amendments).

    frame is the worksheet as written (strings). monetary, and hold_correct on held
    rows, hold y, n or a blank for a row not yet judged; another value raises
    ValueError. Purity is the share of y among the judged rows:

    - a term: in monetary, among its hit rows marked sampled; held rows are not in it;
    - a direction word: in monetary, among every instrument hit row it took part in,
      sampled or not;
    - a hold word: in hold_correct, among its held rows.

    n counts the judged rows and pending the blank ones. status is pending while any
    row is blank (K6), and otherwise pass at or above min_purity, below under it, and
    no rows when n is 0.
    """
    frame = frame.copy()
    for column in ("monetary", "hold_correct"):
        frame[column] = frame[column].astype(str).str.strip().str.lower()
    held = frame["row_type"] == "held"
    problems = []
    for column, rows in (("monetary", frame), ("hold_correct", frame[held])):
        wrong = sorted(set(rows[column]) - {"", *JUDGEMENT_VALUES})
        if wrong:
            problems.append(f"{column} must be y or n, not {', '.join(wrong)}")
    if problems:
        raise ValueError("; ".join(problems))

    hits = frame[frame["row_type"] == "hit"]
    table = []

    def add(kind: str, name: str, role: str, polarity: str, values: pd.Series) -> None:
        pending = int((values == "").sum())
        n, yes = len(values) - pending, int((values == "y").sum())
        purity = yes / n if n else math.nan
        status = "no rows" if not n else ("pass" if purity >= min_purity else "below")
        table.append(
            {
                "kind": kind,
                "name": name,
                "role": role,
                "polarity": polarity,
                "n": n,
                "y": yes,
                "pending": pending,
                "purity": purity,
                "min_purity": min_purity,
                "status": "pending" if pending else status,
            }
        )

    for entry in lexicon.entries:
        if entry.role == "direction":
            mine = hits[(hits["role"] == "two_way") & (hits["direction_term"] == entry.term)]
            add("direction_word", entry.term, entry.role, entry.polarity, mine["monetary"])
        else:
            mine = hits[(hits["term"] == entry.term) & (hits["sampled"] == "True")]
            add("term", entry.term, entry.role, entry.polarity, mine["monetary"])
    for word in lexicon.hold_words:
        mine = frame[held & (frame["held_by"] == word)]
        add("hold_word", word, "hold", "", mine["hold_correct"])
    return pd.DataFrame(table)

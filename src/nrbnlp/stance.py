"""Hawkish and dovish stance scores from the rule-governed lexicon.

Implements the scoring clauses (S1 to S10) of data/stance_lexicon/hawkish_dovish.yaml.
Each term lists its forms explicitly and has one role: two_way (an instrument with no
direction of its own), one_way (carries its direction), direction (an up or down word)
or negator. A segment is matched in two passes. The first pairs two_way occurrences
with direction words within the R4 window, nearest first, each direction word used
once. The second matches one_way forms on the tokens the pairs did not consume. A
negator just before a hit voids it. Blocked forms and missing anchors remove a
candidate before overlaps are resolved.

Per document, a segment is hawkish or dovish when it has at least one such hit, and
each intensity is those segments per 100 prose segments. Net stance, from hit counts,
is a secondary figure only.
"""

import hashlib
import math
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Any

import yaml

from nrbnlp.lm_scoring import words

# Valid polarities for each role; a negator has none.
POLARITIES: dict[str, tuple[str | None, ...]] = {
    "two_way": ("direct", "reverse"),
    "one_way": ("hawkish", "dovish"),
    "direction": ("up", "down"),
    "negator": (None,),
}
# Roles matched in the same pass, where a form may belong to only one entry (S3).
_PASSES = (("two_way", "direction"), ("one_way",), ("negator",))
# The stance a two_way hit takes from its polarity and its direction word (S5).
_TWO_WAY_STANCE = {
    ("direct", "up"): "hawkish",
    ("direct", "down"): "dovish",
    ("reverse", "up"): "dovish",
    ("reverse", "down"): "hawkish",
}


@dataclass(frozen=True)
class Entry:
    term: str
    role: str
    polarity: str | None
    forms: tuple[str, ...]
    anchors: tuple[str, ...] = ()
    blocked: tuple[str, ...] = ()


@dataclass(frozen=True)
class Lexicon:
    entries: tuple[Entry, ...]
    window: int  # R4 window_tokens
    negation: int  # S7 negation_tokens
    frozen: bool
    digest: str  # short sha256 of the lexicon file


@dataclass(frozen=True)
class Hit:
    term: str
    form: str
    role: str
    stance: str  # hawkish or dovish
    start: int  # token index of the term
    direction: str | None = None  # the direction word of a two_way hit
    direction_start: int | None = None
    distance: int | None = None
    voided: bool = False


@dataclass(frozen=True)
class _Match:
    entry: Entry
    form: str
    start: int
    last: int  # index of the last token, inclusive


class FreezeError(RuntimeError):
    """Held-out documents were handed to an engine whose lexicon is not frozen."""


@cache
def _tokens(form: str) -> tuple[str, ...]:
    return tuple(words(form))


def load_lexicon(path: Path) -> Lexicon:
    """Read the lexicon file: its terms, R4 window, S7 negation window and freeze flag."""
    raw = path.read_bytes()
    return lexicon_from_values(yaml.safe_load(raw), hashlib.sha256(raw).hexdigest()[:12])


def lexicon_from_values(values: Mapping[str, Any], digest: str = "") -> Lexicon:
    """Build a Lexicon from the parsed file, checking every entry."""
    entries = tuple(_entry(raw) for raw in values.get("terms") or ())
    for roles in _PASSES:
        owner: dict[tuple[str, ...], str] = {}
        for entry in entries:
            if entry.role not in roles:
                continue
            for form in entry.forms:
                if owner.setdefault(_tokens(form), entry.term) != entry.term:
                    raise ValueError(
                        f"form {form!r} belongs to both {owner[_tokens(form)]} and {entry.term}"
                    )
    return Lexicon(
        entries=entries,
        window=clause_parameter(values["rules"], "R4", "window_tokens"),
        negation=clause_parameter(values["scoring"], "S7", "negation_tokens"),
        frozen=bool(values["frozen"]),
        digest=digest,
    )


def clause_parameter(clauses: Iterable[Mapping[str, Any]], clause_id: str, key: str) -> int:
    for clause in clauses:
        if clause["id"] == clause_id:
            return int(clause[key])
    raise ValueError(f"no clause {clause_id} with {key}")


def _entry(raw: Mapping[str, Any]) -> Entry:
    term, role, polarity = raw["term"], raw["role"], raw.get("polarity")
    if role not in POLARITIES:
        raise ValueError(f"{term}: unknown role {role!r}")
    if polarity not in POLARITIES[role]:
        raise ValueError(f"{term}: polarity {polarity!r} is not valid for {role}")
    entry = Entry(
        term=term,
        role=role,
        polarity=polarity,
        forms=tuple(raw.get("forms") or ()),
        anchors=tuple(raw.get("anchors") or ()),
        blocked=tuple(raw.get("blocked") or ()),
    )
    if not entry.forms:
        raise ValueError(f"{term}: no forms")
    for form in (*entry.forms, *entry.anchors, *entry.blocked):
        if not _tokens(form):
            raise ValueError(f"{term}: form {form!r} has no tokens")
    return entry


def _distance(a: _Match | tuple[int, int], b: _Match | tuple[int, int]) -> int:
    """Start of the later span minus the end of the earlier, in tokens; 0 if they overlap."""
    a_start, a_last = (a.start, a.last) if isinstance(a, _Match) else a
    b_start, b_last = (b.start, b.last) if isinstance(b, _Match) else b
    if a_last < b_start:
        return b_start - a_last
    if b_last < a_start:
        return a_start - b_last
    return 0


def _occurrences(tokens: Sequence[str], forms: Iterable[str]) -> list[tuple[int, int, str]]:
    found = []
    for form in forms:
        run = _tokens(form)
        for start in range(len(tokens) - len(run) + 1):
            if tuple(tokens[start : start + len(run)]) == run:
                found.append((start, start + len(run) - 1, form))
    return found


def _candidates(tokens: Sequence[str], entries: Iterable[Entry], window: int) -> list[_Match]:
    """Occurrences of the entries' forms that survive blocked forms and anchors (S4)."""
    found = []
    for entry in entries:
        blocked = _occurrences(tokens, entry.blocked)
        anchors = _occurrences(tokens, entry.anchors)
        for start, last, form in _occurrences(tokens, entry.forms):
            if any(b_start <= start and last <= b_last for b_start, b_last, _ in blocked):
                continue
            span = (start, last)
            if entry.anchors and not any(_distance(span, a[:2]) <= window for a in anchors):
                continue
            found.append(_Match(entry, form, start, last))
    return found


def resolve_matches(
    tokens: Sequence[str], forms: Mapping[str, Iterable[str]]
) -> list[tuple[str, str, int, int]]:
    """Non-overlapping matches of several owners' forms, longest first, then earliest.

    forms maps an owner, such as a term, to its forms. Returns (owner, form, start,
    last) in token order, resolving overlaps as S3 does.
    """
    found = [
        (owner, form, start, last)
        for owner, owner_forms in forms.items()
        for start, last, form in _occurrences(tokens, owner_forms)
    ]
    taken: set[int] = set()
    chosen = []
    for match in sorted(found, key=lambda m: (m[2] - m[3], m[2])):
        span = range(match[2], match[3] + 1)
        if taken.isdisjoint(span):
            taken.update(span)
            chosen.append(match)
    return sorted(chosen, key=lambda m: m[2])


def _select(candidates: Iterable[_Match], taken: set[int]) -> list[_Match]:
    """Resolve overlaps: longest first, then earliest; a token joins one match (S3)."""
    chosen = []
    for match in sorted(candidates, key=lambda m: (m.start - m.last, m.start)):
        span = range(match.start, match.last + 1)
        if taken.isdisjoint(span):
            taken.update(span)
            chosen.append(match)
    return sorted(chosen, key=lambda m: m.start)


def _pairs(
    instruments: Sequence[_Match], directions: Sequence[_Match], window: int
) -> list[tuple[_Match, _Match, int]]:
    """Pair two_way occurrences with direction words, nearest first, each word once (S5).

    An occurrence whose nearest unused direction words include an up and a down word
    at the same distance pairs with neither and consumes nothing.
    """
    options = sorted(
        (_distance(inst, direction), inst.start, direction.start, i, d)
        for i, inst in enumerate(instruments)
        for d, direction in enumerate(directions)
        if _distance(inst, direction) <= window
    )
    resolved: set[int] = set()
    used: set[int] = set()
    pairs = []
    for distance, _, _, i, d in options:
        if i in resolved or d in used:
            continue
        resolved.add(i)
        polarity = directions[d].entry.polarity
        if any(
            other not in used
            and directions[other].entry.polarity != polarity
            and _distance(instruments[i], directions[other]) == distance
            for other in range(len(directions))
        ):
            continue
        used.add(d)
        pairs.append((instruments[i], directions[d], distance))
    return pairs


def _negated(start: int, negators: Iterable[_Match], negation: int) -> bool:
    """Whether a negator ends within negation tokens before start (S7)."""
    return any(neg.last < start and start - neg.last <= negation for neg in negators)


def segment_hits(text: str, lexicon: Lexicon) -> list[Hit]:
    """All hits in one segment, voided ones included, in token order."""
    tokens = words(text)
    by_role = {role: [e for e in lexicon.entries if e.role == role] for role in POLARITIES}
    negators = _select(_candidates(tokens, by_role["negator"], lexicon.window), set())

    first = _select(
        _candidates(tokens, by_role["two_way"] + by_role["direction"], lexicon.window), set()
    )
    instruments = [m for m in first if m.entry.role == "two_way"]
    directions = [m for m in first if m.entry.role == "direction"]
    consumed = {t for m in instruments for t in range(m.start, m.last + 1)}
    hits = []
    for inst, direction, distance in _pairs(instruments, directions, lexicon.window):
        consumed.update(range(direction.start, direction.last + 1))
        hits.append(
            Hit(
                term=inst.entry.term,
                form=inst.form,
                role="two_way",
                stance=_TWO_WAY_STANCE[inst.entry.polarity, direction.entry.polarity],
                start=inst.start,
                direction=direction.form,
                direction_start=direction.start,
                distance=distance,
                voided=_negated(inst.start, negators, lexicon.negation)
                or _negated(direction.start, negators, lexicon.negation),
            )
        )

    second = _select(_candidates(tokens, by_role["one_way"], lexicon.window), consumed)
    for match in second:
        hits.append(
            Hit(
                term=match.entry.term,
                form=match.form,
                role="one_way",
                stance=match.entry.polarity,
                start=match.start,
                voided=_negated(match.start, negators, lexicon.negation),
            )
        )
    return sorted(hits, key=lambda h: h.start)


def document_scores(segments: Iterable[tuple[str, bool]], lexicon: Lexicon) -> dict[str, Any]:
    """Per-document counts, intensities and net stance from (text, is_prose) segments.

    Debris is skipped (S1). Intensities are hawkish or dovish segments per 100 prose
    segments (S8); net stance is (hawkish - dovish) / (hawkish + dovish) hits. Both are
    NaN when undefined.
    """
    prose = hawkish_segments = dovish_segments = hawkish = dovish = negated = 0
    for text, is_prose in segments:
        if not is_prose:
            continue
        prose += 1
        hits = segment_hits(text, lexicon)
        live = [hit for hit in hits if not hit.voided]
        negated += len(hits) - len(live)
        seg_hawkish = sum(hit.stance == "hawkish" for hit in live)
        seg_dovish = len(live) - seg_hawkish
        hawkish += seg_hawkish
        dovish += seg_dovish
        hawkish_segments += seg_hawkish > 0
        dovish_segments += seg_dovish > 0
    return {
        "prose_segments": prose,
        "hawkish_segments": hawkish_segments,
        "dovish_segments": dovish_segments,
        "hawkish_intensity": 100 * hawkish_segments / prose if prose else math.nan,
        "dovish_intensity": 100 * dovish_segments / prose if prose else math.nan,
        "hawkish_hits": hawkish,
        "dovish_hits": dovish,
        "negated_hits": negated,
        "net_stance": (hawkish - dovish) / (hawkish + dovish) if hawkish + dovish else math.nan,
        "lexicon_sha256": lexicon.digest,
    }


def guard_held_out(doc_ids: Iterable[str], splits: Mapping[str, Any], lexicon: Lexicon) -> None:
    """Raise FreezeError if any document is in lexicon_test and the lexicon is not frozen.

    Every caller that scores documents must call this first (G3).
    """
    held_out = sorted(set(doc_ids) & set(splits["lexicon_test"]))
    if held_out and not lexicon.frozen:
        raise FreezeError(f"lexicon not frozen; refusing lexicon_test documents: {held_out}")


def guard_replacement(
    saved: Iterable[tuple[str, str]], splits: Mapping[str, Any], lexicon: Lexicon
) -> None:
    """Raise FreezeError if saved held-out scores were made with a different lexicon (G3).

    saved holds the (doc_id, lexicon_sha256) pairs of the scores already on disk.
    """
    held_out = set(splits["lexicon_test"])
    other = sorted(doc for doc, digest in saved if doc in held_out and digest != lexicon.digest)
    if other:
        raise FreezeError(
            f"held-out scores made with a different lexicon would be replaced: {other}"
        )

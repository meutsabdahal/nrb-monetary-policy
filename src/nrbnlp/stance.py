"""Hawkish and dovish stance scores from the rule-governed lexicon.

Implements the scoring clauses (S1 to S13) of data/stance_lexicon/hawkish_dovish.yaml.
Each term lists its forms explicitly and has one role: two_way (an instrument with no
direction of its own), one_way (carries its direction) or direction (an up or down
word). Negators and hold words come from config's stance section. A segment is matched
in two passes. The first pairs two_way occurrences with direction words within the R4
window, nearest first, each direction word used once; an occurrence whose nearest hold
word is as near as the direction word it would take pairs with nothing, and between an
equally near up and down word the one before the occurrence wins. The second matches
one_way forms on the tokens the pairs did not consume. A negator just before a hit's
term or its direction word voids the hit. Blocked forms and missing anchors remove a
candidate before overlaps are resolved. A segment that names another central bank
(config's stance.other_central_banks) is not scored at all (S13).

Per document, a segment is hawkish or dovish when it has at least one such hit, and
each intensity is those segments per 100 prose segments. Net stance, from hit counts,
is a secondary figure only. Every figure is computed with all terms and again without
the rate_term entries.
"""

import hashlib
import json
import math
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from functools import cache
from pathlib import Path
from typing import Any

import yaml

from nrbnlp.lm_scoring import words

# Valid polarities for each role.
POLARITIES: dict[str, tuple[str, ...]] = {
    "two_way": ("direct", "reverse"),
    "one_way": ("hawkish", "dovish"),
    "direction": ("up", "down"),
}
# Roles matched in the same pass, where a form may belong to only one entry (S3).
_PASSES = (("two_way", "direction"), ("one_way",))
# The stance a two_way hit takes from its polarity and its direction word (S5).
_TWO_WAY_STANCE = {
    ("direct", "up"): "hawkish",
    ("direct", "down"): "dovish",
    ("reverse", "up"): "dovish",
    ("reverse", "down"): "hawkish",
}
# The versions of every per-document figure (S12), as stance.versions in config.
VERSIONS = ("all_terms", "excluding_rate_terms")
# Tie rules the engine implements (S5); stance.tie_rule must be one of them.
TIE_RULES = ("preceding",)
# The settings in config's stance section that scoring reads; they enter the digest (S9).
SETTINGS = (
    "hold_words", "hold_word_blocked", "tie_rule", "negators", "negation_window", "rate_terms",
    "other_central_banks",
)  # fmt: skip


@dataclass(frozen=True)
class Entry:
    term: str
    role: str
    polarity: str
    forms: tuple[str, ...]
    anchors: tuple[str, ...] = ()
    blocked: tuple[str, ...] = ()
    rate_term: bool = False


@dataclass(frozen=True)
class Lexicon:
    entries: tuple[Entry, ...]
    window: int  # R4 window_tokens
    negation: int  # stance.negation_window
    negators: tuple[str, ...]  # stance.negators
    hold_words: tuple[str, ...]  # stance.hold_words
    # stance.hold_word_blocked: (hold word, its blocked collocations), S11
    hold_blocked: tuple[tuple[str, tuple[str, ...]], ...]
    other_banks: tuple[str, ...]  # stance.other_central_banks, S13
    frozen: bool
    digest: str  # short sha256 of the lexicon file and its scoring settings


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
    tie: bool = False  # an up and a down word were equally near (S5)
    voided: bool = False


@dataclass(frozen=True)
class Hold:
    """A two_way occurrence that a hold word kept from pairing (S11), for the audit."""

    term: str
    form: str
    start: int  # token index of the term
    hold_word: str
    hold_start: int
    distance: int  # to the hold word
    direction: str  # the direction word it would otherwise have taken
    direction_distance: int


@dataclass(frozen=True)
class Occurrence:
    """An entry's form as the engine resolved it in a segment (S3, S4), for the audit."""

    term: str
    role: str
    form: str
    start: int  # token index of the first token
    last: int  # token index of the last token, inclusive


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


def versioned(name: str, version: str) -> str:
    """A figure's name in a version: as is for all_terms, with the version appended else."""
    return name if version == VERSIONS[0] else f"{name}_{version}"


def version_of(name: str) -> str:
    """The version a figure's name belongs to (the inverse of versioned)."""
    return next((v for v in VERSIONS[1:] if name.endswith(f"_{v}")), VERSIONS[0])


def unversioned(name: str) -> str:
    """A figure's name without its version suffix."""
    version = version_of(name)
    return name if version == VERSIONS[0] else name[: -len(version) - 1]


def lexicon_digest(raw: bytes, settings: Mapping[str, Any]) -> str:
    """Short sha256 of the lexicon file and the scoring settings it reads (S9, G3)."""
    used = json.dumps({key: settings[key] for key in SETTINGS}, sort_keys=True)
    return hashlib.sha256(raw + b"\n" + used.encode("utf-8")).hexdigest()[:12]


def load_lexicon(path: Path, settings: Mapping[str, Any]) -> Lexicon:
    """Read the lexicon file, with the scoring settings of config's stance section."""
    raw = path.read_bytes()
    return lexicon_from_values(yaml.safe_load(raw), settings, lexicon_digest(raw, settings))


def lexicon_from_values(
    values: Mapping[str, Any], settings: Mapping[str, Any], digest: str = ""
) -> Lexicon:
    """Build a Lexicon from the parsed file and config's stance section, checking both."""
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
    if settings["tie_rule"] not in TIE_RULES:
        raise ValueError(f"stance.tie_rule {settings['tie_rule']!r} is not one of {TIE_RULES}")
    rate_terms = set(settings["rate_terms"])
    for entry in entries:
        if entry.rate_term != (entry.term in rate_terms):
            raise ValueError(
                f"{entry.term}: rate_term is {entry.rate_term}, but stance.rate_terms "
                f"{'lists' if entry.term in rate_terms else 'does not list'} it"
            )
    hold_blocked = tuple(
        (word, tuple(collocations))
        for word, collocations in (settings["hold_word_blocked"] or {}).items()
    )
    for word, collocations in hold_blocked:
        if word not in settings["hold_words"]:
            raise ValueError(f"stance.hold_word_blocked: {word!r} is not a hold word")
        for collocation in collocations:
            if not _occurrences(_tokens(collocation), [word]):
                raise ValueError(
                    f"stance.hold_word_blocked: {collocation!r} does not contain {word!r}"
                )
    forms = {_tokens(form): entry.term for entry in entries for form in entry.forms}
    for name in settings["other_central_banks"]:
        if not _tokens(name):
            raise ValueError(f"stance.other_central_banks: {name!r} has no tokens")
    for key in ("negators", "hold_words"):
        for word in settings[key]:
            if not _tokens(word):
                raise ValueError(f"stance.{key}: {word!r} has no tokens")
            if _tokens(word) in forms:
                raise ValueError(f"stance.{key}: {word!r} is also a form of {forms[_tokens(word)]}")
    return Lexicon(
        entries=entries,
        window=clause_parameter(values["rules"], "R4", "window_tokens"),
        negation=int(settings["negation_window"]),
        negators=tuple(settings["negators"]),
        hold_words=tuple(settings["hold_words"]),
        hold_blocked=hold_blocked,
        other_banks=tuple(settings["other_central_banks"]),
        frozen=bool(values["frozen"]),
        digest=digest,
    )


def without_rate_terms(lexicon: Lexicon) -> Lexicon:
    """The lexicon with its rate_term entries removed: the excluding_rate_terms version."""
    return replace(lexicon, entries=tuple(e for e in lexicon.entries if not e.rate_term))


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
    rate_term = raw.get("rate_term", False)
    if not isinstance(rate_term, bool):
        raise ValueError(f"{term}: rate_term {rate_term!r} is not true or false")
    entry = Entry(
        term=term,
        role=role,
        polarity=polarity,
        forms=tuple(raw.get("forms") or ()),
        anchors=tuple(raw.get("anchors") or ()),
        blocked=tuple(raw.get("blocked") or ()),
        rate_term=rate_term,
    )
    if not entry.forms:
        raise ValueError(f"{term}: no forms")
    for form in (*entry.forms, *entry.anchors, *entry.blocked):
        if not _tokens(form):
            raise ValueError(f"{term}: form {form!r} has no tokens")
    for form in entry.blocked:
        if not _occurrences(_tokens(form), entry.forms):
            raise ValueError(f"{term}: blocked form {form!r} contains none of its forms")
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
    instruments: Sequence[_Match],
    directions: Sequence[_Match],
    holds: Sequence[tuple[int, int, str]],
    window: int,
) -> tuple[list[tuple[_Match, _Match, int, bool]], list[Hold]]:
    """Pair two_way occurrences with direction words, nearest first, each word once.

    Options are taken in order of distance, then the occurrence's start, then the
    direction word's start, so between an equally near up and down word the one before
    the occurrence wins (S5); such a pair is flagged as a tie. When an occurrence's
    nearest hold word (the earlier of two equally near) is as near as the direction
    word it would take, it pairs with nothing and the direction word stays free (S11).
    Returns the pairs, as (occurrence, direction word, distance, tie), and the holds.
    """
    options = sorted(
        (_distance(inst, direction), inst.start, direction.start, i, d)
        for i, inst in enumerate(instruments)
        for d, direction in enumerate(directions)
        if _distance(inst, direction) <= window
    )
    nearest = [
        min(((_distance(inst, h[:2]), h[0], h[2]) for h in holds), default=None)
        for inst in instruments
    ]
    resolved: set[int] = set()
    used: set[int] = set()
    pairs, held = [], []
    for distance, _, _, i, d in options:
        if i in resolved or d in used:
            continue
        resolved.add(i)
        hold = nearest[i]
        if hold is not None and hold[0] <= distance:
            inst, direction = instruments[i], directions[d]
            held.append(
                Hold(
                    inst.entry.term,
                    inst.form,
                    inst.start,
                    hold[2],
                    hold[1],
                    hold[0],
                    direction.form,
                    distance,
                )  # fmt: skip
            )
            continue
        polarity = directions[d].entry.polarity
        tie = any(
            other not in used
            and directions[other].entry.polarity != polarity
            and _distance(instruments[i], directions[other]) == distance
            for other in range(len(directions))
        )
        used.add(d)
        pairs.append((instruments[i], directions[d], distance, tie))
    return pairs, held


def _negated(start: int, negators: Iterable[tuple[int, int, str]], negation: int) -> bool:
    """Whether a negator ends within negation tokens before start (S7)."""
    return any(last < start and start - last <= negation for _, last, _ in negators)


def names_other_bank(text: str, lexicon: Lexicon) -> bool:
    """Whether a segment names another central bank, so that it is not scored (S13)."""
    return bool(_occurrences(words(text), lexicon.other_banks))


def segment_hits(text: str, lexicon: Lexicon) -> list[Hit]:
    """All hits in one segment, voided ones included, in token order."""
    return _segment(text, lexicon)[0]


def segment_holds(text: str, lexicon: Lexicon) -> list[Hold]:
    """Every two_way occurrence in one segment that a hold word kept from pairing (S11)."""
    return _segment(text, lexicon)[1]


def segment_occurrences(text: str, lexicon: Lexicon) -> list[Occurrence]:
    """Every occurrence the engine considered in one segment, in token order.

    The first pass's two_way and direction occurrences and the second pass's one_way
    occurrences, after blocked forms, anchors and overlaps (S3, S4), whether or not they
    scored. Scoring does not use this; the audit counts from it.
    """
    return _segment(text, lexicon)[2]


def _segment(text: str, lexicon: Lexicon) -> tuple[list[Hit], list[Hold], list[Occurrence]]:
    tokens = words(text)
    # A segment naming another central bank has no hit, hold or occurrence (S13).
    if _occurrences(tokens, lexicon.other_banks):
        return [], [], []
    by_role = {role: [e for e in lexicon.entries if e.role == role] for role in POLARITIES}
    negators = _occurrences(tokens, lexicon.negators)
    # A hold word inside one of its blocked collocations does not hold (S11).
    blocked = {word: _occurrences(tokens, forms) for word, forms in lexicon.hold_blocked}
    holds = [
        hold
        for hold in _occurrences(tokens, lexicon.hold_words)
        if not any(b_start <= hold[0] and hold[1] <= b_last
                   for b_start, b_last, _ in blocked.get(hold[2], ()))
    ]  # fmt: skip

    first = _select(
        _candidates(tokens, by_role["two_way"] + by_role["direction"], lexicon.window), set()
    )
    instruments = [m for m in first if m.entry.role == "two_way"]
    directions = [m for m in first if m.entry.role == "direction"]
    consumed = {t for m in instruments for t in range(m.start, m.last + 1)}
    hits = []
    pairs, held = _pairs(instruments, directions, holds, lexicon.window)
    for inst, direction, distance, tie in pairs:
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
                tie=tie,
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
    occurrences = sorted(
        (Occurrence(m.entry.term, m.entry.role, m.form, m.start, m.last) for m in first + second),
        key=lambda o: o.start,
    )
    return sorted(hits, key=lambda h: h.start), sorted(held, key=lambda h: h.start), occurrences


def document_scores(segments: Iterable[tuple[str, bool]], lexicon: Lexicon) -> dict[str, Any]:
    """Per-document counts, intensities and net stance from (text, is_prose) segments.

    Debris is skipped (S1). Intensities are hawkish or dovish segments per 100 prose
    segments (S8); net stance is (hawkish - dovish) / (hawkish + dovish) hits. Both are
    NaN when undefined. Every figure but prose_segments and the digest is given in each
    version (S12), named as versioned gives.
    """
    lexicons = {VERSIONS[0]: lexicon, VERSIONS[1]: without_rate_terms(lexicon)}
    names = ("hawkish_segments", "dovish_segments", "hawkish", "dovish", "negated")
    counts = {version: dict.fromkeys(names, 0) for version in VERSIONS}
    prose = 0
    for text, is_prose in segments:
        if not is_prose:
            continue
        prose += 1
        hits = {}
        for version, scoring in lexicons.items():
            # Without rate terms the excluding version is the same scoring again.
            same = version != VERSIONS[0] and scoring.entries == lexicon.entries
            hits[version] = hits[VERSIONS[0]] if same else segment_hits(text, scoring)
            live = [hit for hit in hits[version] if not hit.voided]
            seg_hawkish = sum(hit.stance == "hawkish" for hit in live)
            seg_dovish = len(live) - seg_hawkish
            count = counts[version]
            count["negated"] += len(hits[version]) - len(live)
            count["hawkish"] += seg_hawkish
            count["dovish"] += seg_dovish
            count["hawkish_segments"] += seg_hawkish > 0
            count["dovish_segments"] += seg_dovish > 0
    row: dict[str, Any] = {"prose_segments": prose}
    for version in VERSIONS:
        c = counts[version]
        hawkish, dovish = c["hawkish"], c["dovish"]
        figures = {
            "hawkish_segments": c["hawkish_segments"],
            "dovish_segments": c["dovish_segments"],
            "hawkish_intensity": 100 * c["hawkish_segments"] / prose if prose else math.nan,
            "dovish_intensity": 100 * c["dovish_segments"] / prose if prose else math.nan,
            "hawkish_hits": hawkish,
            "dovish_hits": dovish,
            "negated_hits": c["negated"],
            "net_stance": (hawkish - dovish) / (hawkish + dovish) if hawkish + dovish else math.nan,
        }
        row.update({versioned(name, version): value for name, value in figures.items()})
    row["lexicon_sha256"] = lexicon.digest
    return row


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

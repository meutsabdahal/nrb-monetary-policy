"""Module 7: Hawkish-Dovish stance index.

Builds a directional stance score in [-1, 1] from the domain lexicon:
    net_stance = (hawkish - dovish) / (hawkish + dovish)
Positive = hawkish/tightening, negative = dovish/easing. Phrase terms are
matched on the normalised text; single-word terms on whole-word boundaries so
"cut" does not fire inside "circuit".

Counting has three parts, layered so each stays auditable:
  1. plain lexicon terms,
  2. disambiguation rules (anchors, blocked collocations) that suppress
     non-monetary senses,
  3. two-way policy instruments scored by the DIRECTION applied to them, since
     an instrument name alone ("cash reserve ratio") is not a stance.

Note on aggregation: `net_stance` is a ratio, so it is confounded by how much
programme description a document contains. Report the hawkish and dovish
intensities separately (hits per unit text) alongside it.
"""
from __future__ import annotations

import bisect
import re
from dataclasses import dataclass, asdict, field
from functools import lru_cache
from pathlib import Path

import yaml


@lru_cache(maxsize=1)
def load_stance_lexicon(path: str) -> tuple[list[str], list[str]]:
    if not Path(path).is_file():
        raise FileNotFoundError(
            f"Stance lexicon not found at {path}. It is version controlled; "
            "check paths.stance_lexicon in config/config.yaml."
        )
    with open(path, "r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    return data.get("hawkish", []), data.get("dovish", [])


def load_stance_rules(path: str) -> "StanceRules":
    """Load the disambiguation rules that sit alongside the term lists."""
    with open(path, "r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    return StanceRules(
        anchors=[a.lower() for a in data.get("anchors", [])],
        two_way=[t.lower() for t in data.get("two_way_instruments", [])],
        tightening=[t.lower() for t in data.get("tightening_directions", [])],
        easing=[t.lower() for t in data.get("easing_directions", [])],
        instr_window=int(data.get("instrument_window_tokens", 12)),
        require_anchor={t.lower() for t in data.get("require_anchor", [])},
        blocked={
            k.lower(): [p.lower() for p in v]
            for k, v in (data.get("blocked_collocations") or {}).items()
        },
        window=int(data.get("anchor_window_tokens", 8)),
    )


@dataclass
class StanceRules:
    anchors: list[str]
    require_anchor: set[str]
    blocked: dict[str, list[str]]
    window: int = 8
    two_way: list[str] = field(default_factory=list)
    tightening: list[str] = field(default_factory=list)
    easing: list[str] = field(default_factory=list)
    instr_window: int = 12


_WORD_RE = re.compile(r"[a-z]+")


def _term_positions(term: str, text_lower: str) -> list[int]:
    if " " in term:  # phrase: substring match on normalised text
        return [m.start() for m in re.finditer(re.escape(term), text_lower)]
    return [m.start() for m in re.finditer(rf"\b{re.escape(term)}\b", text_lower)]


def _has_anchor(segment: str, anchors: list[str]) -> bool:
    for a in anchors:
        if " " in a:
            if a in segment:
                return True
        elif re.search(rf"\b{re.escape(a)}\b", segment):
            return True
    return False


def _direction_span(segment: str, words: list[str], offset: int) -> tuple[int, int] | None:
    """Absolute span of the first direction word in a segment, if any."""
    best = None
    for w in words:
        m = re.search(rf"\b{re.escape(w)}\b", segment)
        if m and (best is None or m.start() < best[0]):
            best = (m.start(), m.end())
    return (best[0] + offset, best[1] + offset) if best else None


def _instrument_hits(text_lower: str, rules: "StanceRules"):
    """Score two-way policy instruments by the DIRECTION applied to them.

    An instrument name alone says nothing: "CRR increased by 1 percentage
    point" tightens, "CRR decreased from 4 percent to 3 percent" eases, and
    "CRR kept unchanged" does neither. Returns (hawkish, dovish, consumed),
    where `consumed` holds the spans of direction words already counted here so
    they cannot fire again as plain lexicon terms.
    """
    if not rules.two_way:
        return 0, 0, []
    spans = [(m.start(), m.end()) for m in _WORD_RE.finditer(text_lower)]
    if not spans:
        return 0, 0, []
    starts = [s for s, _ in spans]
    hawk = dove = 0
    consumed: list[tuple[int, int]] = []
    for instr in rules.two_way:
        for p in _term_positions(instr, text_lower):
            i = bisect.bisect_left(starts, p)
            lo = spans[max(0, i - rules.instr_window)][0]
            hi = spans[min(len(spans) - 1, i + rules.instr_window)][1]
            seg = text_lower[lo:hi]
            up = _direction_span(seg, rules.tightening, lo)
            dn = _direction_span(seg, rules.easing, lo)
            if up and not dn:
                hawk += 1
                consumed.append(up)
            elif dn and not up:
                dove += 1
                consumed.append(dn)
            # both directions, or neither ("kept unchanged"): no stance counted
    return hawk, dove, consumed


def _count_term(term: str, text_lower: str, rules: "StanceRules | None" = None,
                consumed: list[tuple[int, int]] | None = None) -> int:
    """Count occurrences of a term, applying disambiguation rules if supplied.

    Without rules this is the plain v0 behaviour, so callers that pass raw term
    lists (and the unit tests) are unaffected.
    """
    term = term.lower().strip()
    positions = _term_positions(term, text_lower)
    if not positions or rules is None:
        return len(positions)


    blocked = rules.blocked.get(term, [])
    needs_anchor = term in rules.require_anchor
    if consumed:
        positions = [p for p in positions
                     if not any(a <= p < b for a, b in consumed)]
    if not blocked and not needs_anchor:
        return len(positions)

    spans = [(m.start(), m.end()) for m in _WORD_RE.finditer(text_lower)]
    starts = [s for s, _ in spans]
    n = 0
    for p in positions:
        if blocked and any(
            phrase in text_lower[max(0, p - 40): p + len(term) + 40] for phrase in blocked
        ):
            continue
        if needs_anchor:
            i = bisect.bisect_left(starts, p)
            lo = spans[max(0, i - rules.window)][0]
            hi = spans[min(len(spans) - 1, i + rules.window)][1]
            if not _has_anchor(text_lower[lo:hi], rules.anchors):
                continue
        n += 1
    return n


@dataclass
class StanceScore:
    doc_id: str
    hawkish_hits: int
    dovish_hits: int
    net_stance: float          # (h - d) / (h + d), in [-1, 1]
    stance_direction: str      # 'hawkish' | 'dovish' | 'neutral'
    # Instrument hits scored by direction, reported separately so the two-way
    # contribution stays auditable.
    instrument_hawkish: int = 0
    instrument_dovish: int = 0


def score_stance(doc_id: str, text: str, hawkish: list[str], dovish: list[str],
                 rules: StanceRules | None = None) -> StanceScore:
    tl = text.lower()
    ih, idv, consumed = _instrument_hits(tl, rules) if rules else (0, 0, [])
    h = sum(_count_term(t, tl, rules, consumed) for t in hawkish) + ih
    d = sum(_count_term(t, tl, rules, consumed) for t in dovish) + idv
    total = h + d
    net = (h - d) / total if total > 0 else 0.0
    direction = "neutral" if net == 0 else ("hawkish" if net > 0 else "dovish")
    return StanceScore(doc_id, h, d, net, direction, ih, idv)


def score_stance_from_config(doc_id: str, text: str, cfg) -> StanceScore:
    path = str(cfg.path("stance_lexicon"))
    hawkish, dovish = load_stance_lexicon(path)
    return score_stance(doc_id, text, hawkish, dovish, load_stance_rules(path))


def stance_to_dict(s: StanceScore) -> dict:
    return asdict(s)

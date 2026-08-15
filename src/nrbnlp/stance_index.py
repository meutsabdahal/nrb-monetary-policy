"""Module 7: Hawkish-Dovish stance index.

Builds a directional stance score in [-1, 1] from the domain lexicon:
    net_stance = (hawkish - dovish) / (hawkish + dovish)
Positive = hawkish/tightening, negative = dovish/easing. Phrase terms are
matched on the normalised text; single-word terms on whole-word boundaries so
"cut" does not fire inside "circuit".
"""
from __future__ import annotations

import bisect
import re
from dataclasses import dataclass, asdict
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


def _count_term(term: str, text_lower: str, rules: "StanceRules | None" = None) -> int:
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


def score_stance(doc_id: str, text: str, hawkish: list[str], dovish: list[str],
                 rules: StanceRules | None = None) -> StanceScore:
    tl = text.lower()
    h = sum(_count_term(t, tl, rules) for t in hawkish)
    d = sum(_count_term(t, tl, rules) for t in dovish)
    total = h + d
    net = (h - d) / total if total > 0 else 0.0
    direction = "neutral" if net == 0 else ("hawkish" if net > 0 else "dovish")
    return StanceScore(doc_id, h, d, net, direction)


def score_stance_from_config(doc_id: str, text: str, cfg) -> StanceScore:
    path = str(cfg.path("stance_lexicon"))
    hawkish, dovish = load_stance_lexicon(path)
    return score_stance(doc_id, text, hawkish, dovish, load_stance_rules(path))


def stance_to_dict(s: StanceScore) -> dict:
    return asdict(s)

"""Module 7: Hawkish-Dovish stance index.

Builds a directional stance score in [-1, 1] from the domain lexicon:
    net_stance = (hawkish - dovish) / (hawkish + dovish)
Positive = hawkish/tightening, negative = dovish/easing. Phrase terms are
matched on the normalised text; single-word terms on whole-word boundaries so
"cut" does not fire inside "circuit".
"""
from __future__ import annotations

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


def _count_term(term: str, text_lower: str) -> int:
    term = term.lower().strip()
    if " " in term:  # phrase: substring match on normalised text
        return text_lower.count(term)
    return len(re.findall(rf"\b{re.escape(term)}\b", text_lower))


@dataclass
class StanceScore:
    doc_id: str
    hawkish_hits: int
    dovish_hits: int
    net_stance: float          # (h - d) / (h + d), in [-1, 1]
    stance_direction: str      # 'hawkish' | 'dovish' | 'neutral'


def score_stance(doc_id: str, text: str, hawkish: list[str], dovish: list[str]) -> StanceScore:
    tl = text.lower()
    h = sum(_count_term(t, tl) for t in hawkish)
    d = sum(_count_term(t, tl) for t in dovish)
    total = h + d
    net = (h - d) / total if total > 0 else 0.0
    direction = "neutral" if net == 0 else ("hawkish" if net > 0 else "dovish")
    return StanceScore(doc_id, h, d, net, direction)


def score_stance_from_config(doc_id: str, text: str, cfg) -> StanceScore:
    hawkish, dovish = load_stance_lexicon(str(cfg.path("stance_lexicon")))
    return score_stance(doc_id, text, hawkish, dovish)


def stance_to_dict(s: StanceScore) -> dict:
    return asdict(s)

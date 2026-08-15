"""Module 6: Loughran-McDonald lexicon scoring.

Computes document-level LM category proportions. The UNCERTAINTY proportion is
the primary dependent variable for H2; the Strong/Weak modal ratio is the
forward-guidance confidence gauge.

Uses the official LM Master Dictionary CSV (download once):
  https://sraf.nd.edu/loughranmcdonald-master-dictionary/
In that file a word belongs to a category when the category column holds a
NON-ZERO value (the value is the first year of inclusion). We read membership,
not the year.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from functools import lru_cache
from pathlib import Path

import pandas as pd

from .preprocessing import tokenize_words

# Category column -> output key. Master dict columns are upper-case.
_LM_CATEGORIES = {
    "Negative": "negative",
    "Positive": "positive",
    "Uncertainty": "uncertainty",
    "Litigious": "litigious",
    "Strong_Modal": "strong_modal",
    "Weak_Modal": "weak_modal",
    "Constraining": "constraining",
}


@lru_cache(maxsize=1)
def load_lm_dictionary(csv_path: str) -> dict[str, set[str]]:
    """Load the master dictionary into {category_key: set(words)}."""
    if not Path(csv_path).is_file():
        raise FileNotFoundError(
            f"Loughran-McDonald master dictionary not found at {csv_path}. "
            "Download it (see data/lexicons/README.md) or correct "
            "paths.lm_master_dict in config/config.yaml."
        )
    df = pd.read_csv(csv_path)
    df.columns = [c.strip() for c in df.columns]
    word_col = "Word" if "Word" in df.columns else df.columns[0]
    df[word_col] = df[word_col].astype(str).str.lower()

    cats: dict[str, set[str]] = {}
    for src_col, key in _LM_CATEGORIES.items():
        if src_col not in df.columns:
            cats[key] = set()
            continue
        mask = pd.to_numeric(df[src_col], errors="coerce").fillna(0) != 0
        cats[key] = set(df.loc[mask, word_col])
    return cats


@dataclass
class LMScores:
    doc_id: str
    total_words: int
    uncertainty: float      # PRIMARY H2 measure (proportion)
    negative: float
    positive: float
    litigious: float
    strong_modal: float
    weak_modal: float
    constraining: float
    modal_confidence: float  # strong / (strong + weak); forward-guidance gauge


def score_lm(doc_id: str, text: str, lm_dict: dict[str, set[str]]) -> LMScores:
    tokens = tokenize_words(text)
    total = len(tokens)
    if total == 0:
        return LMScores(doc_id, 0, *[0.0] * 8)

    counts = {key: sum(1 for t in tokens if t in words) for key, words in lm_dict.items()}
    prop = {key: counts[key] / total for key in counts}

    strong, weak = counts["strong_modal"], counts["weak_modal"]
    modal_conf = strong / (strong + weak) if (strong + weak) > 0 else 0.0

    return LMScores(
        doc_id=doc_id,
        total_words=total,
        uncertainty=prop["uncertainty"],
        negative=prop["negative"],
        positive=prop["positive"],
        litigious=prop["litigious"],
        strong_modal=prop["strong_modal"],
        weak_modal=prop["weak_modal"],
        constraining=prop["constraining"],
        modal_confidence=modal_conf,
    )


def score_lm_from_config(doc_id: str, text: str, cfg) -> LMScores:
    lm_dict = load_lm_dictionary(str(Path(cfg.path("lm_master_dict"))))
    return score_lm(doc_id, text, lm_dict)


def lm_to_dict(s: LMScores) -> dict:
    return asdict(s)

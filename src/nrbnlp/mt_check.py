"""English originals against IndicTrans2 translations of the Nepali originals, per measure.

An optional robustness check only, never an input to main results. For each measure,
over the documents scored both ways: the mean absolute difference between the
translation and the original, the median difference and a Wilcoxon signed-rank test
of the differences (bias), Pearson's r and Spearman's rho between the two, and a
resolution diagnostic: the median gap between documents adjacent in the original's
order, divided by the mean absolute difference. Below 1, translation differences are
larger than the typical spacing of documents, and the rank correlation cannot resolve
their order; the Spearman result then carries the note RANK_NOTE. Every p-value is
diagnostic. Results are reported as they are: there is no pass or fail.
"""

import math
from collections.abc import Sequence
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats

from nrbnlp.h1 import correlate

RANK_NOTE = "rank test not informative at this resolution"

# Where each measure comes from.
SOURCES = {
    "hawkish_intensity": "stance",
    "dovish_intensity": "stance",
    "net_stance": "stance",
    "uncertainty_prop": "lm",
    "modal_confidence": "lm",
    "pos_minus_neg": "finbert",
    "share_neutral": "finbert",
}


def compare(original: Sequence[float], translated: Sequence[float]) -> dict[str, Any]:
    """Agreement statistics of one measure over documents with both values."""
    pairs = [
        (a, b)
        for a, b in zip(original, translated, strict=True)
        if math.isfinite(a) and math.isfinite(b)
    ]
    row: dict[str, Any] = {
        "n": len(pairs),
        "mean_abs_diff": math.nan,
        "median_diff": math.nan,
        "wilcoxon_statistic": math.nan,
        "wilcoxon_p_diagnostic": math.nan,
        "median_adjacent_gap": math.nan,
        "resolution_ratio": math.nan,
        "spearman_note": "",
    }
    if not pairs:
        return {**row, **{k: v for k, v in correlate([], []).items() if k != "n"}}
    a, b = (np.array(column, dtype=float) for column in zip(*pairs, strict=True))
    difference = b - a
    row["mean_abs_diff"] = float(np.abs(difference).mean())
    row["median_diff"] = float(np.median(difference))
    if np.any(difference != 0):
        test = stats.wilcoxon(difference)
        row["wilcoxon_statistic"] = float(test.statistic)
        row["wilcoxon_p_diagnostic"] = float(test.pvalue)
    if len(a) > 1:
        row["median_adjacent_gap"] = float(np.median(np.diff(np.sort(a))))
        if row["mean_abs_diff"] > 0:
            row["resolution_ratio"] = row["median_adjacent_gap"] / row["mean_abs_diff"]
    if math.isfinite(row["resolution_ratio"]) and row["resolution_ratio"] < 1:
        row["spearman_note"] = RANK_NOTE
    correlations = correlate(list(a), list(b))
    note = correlations.pop("note")
    correlations.pop("n")
    return {**row, **correlations, "note": note}


def _cell(value: float, digits: int = 4) -> str:
    return f"{value:.{digits}f}" if math.isfinite(value) else "n/a"


def _p(value: float) -> str:
    return "< 0.001" if math.isfinite(value) and value < 0.001 else _cell(value, 3)


def summary_markdown(table: pd.DataFrame, audit: pd.DataFrame, context: Sequence[str]) -> str:
    """A short Markdown summary of the audit and of compare() for every measure."""
    lines = ["# Translation check: English originals against IndicTrans2 of the Nepali", ""]
    lines += [f"- {line}" for line in context]
    lines += [
        "- An optional robustness check only, never an input to main results.",
        "- Differences are translation minus original. Every p-value is diagnostic only.",
        "- Resolution: median gap between documents adjacent in the original's order, over "
        "the mean absolute difference. Below 1, the Spearman result carries the note "
        f'"{RANK_NOTE}".',
        "",
        "## Devanagari audit",
        "",
        "| doc_id | Devanagari share | replacement share | pages below share "
        "| word-initial vowel signs |",
        "|---|---|---|---|---|",
    ]
    for row in audit.itertuples():
        lines.append(
            f"| {row.doc_id} | {row.devanagari_share:.4f} | {row.replacement_share:.5f} "
            f"| {row.pages_below_min_share} of {row.pages} | {row.word_initial_vowel_signs} |"
        )
    lines += [
        "",
        "## Measures",
        "",
        "| measure | n | mean abs diff | median diff | Wilcoxon p (diagnostic) | Pearson r "
        "| Spearman rho | p (diagnostic) | resolution | |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for row in table.itertuples():
        lines.append(
            f"| {row.measure} | {row.n} | {_cell(row.mean_abs_diff)} | {_cell(row.median_diff)} "
            f"| {_p(row.wilcoxon_p_diagnostic)} | {_cell(row.pearson_r, 3)} "
            f"| {_cell(row.spearman_rho, 3)} | {_p(row.spearman_p_diagnostic)} "
            f"| {_cell(row.resolution_ratio, 2)} | {row.spearman_note} |"
        )
    return "\n".join(lines) + "\n"

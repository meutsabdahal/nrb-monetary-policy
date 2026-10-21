"""Agreement between instruments, per document, and the sentences behind disagreements.

FinBERT is a comparison instrument, not ground truth, and so is every other instrument
here: a disagreement says that two instruments order a document differently, never
which of them is right. Both sides of every disagreement are listed the same way.

Three comparisons, each across documents with Pearson's r and Spearman's rho
(diagnostic p-values): FinBERT's document score (length-weighted mean of P(positive) -
P(negative)) against net stance with all terms and against net stance excluding rate
terms (S12), each labelled with its version, and FinBERT's neutral share against LM
uncertainty.

Rank disagreement. Each instrument ranks the documents (average ranks for ties). The
two instruments have no built-in common direction (good news is not hawkish), so the
second instrument's ranks are reversed when the observed Spearman's rho is negative;
a document's gap is its first rank minus its aligned second rank, and the documents
with the largest absolute gaps disagree most.

Sentences that drive a gap. Every instrument's document value is a ratio of sums over
its sentences, value = sum(numerator) / sum(weight):

- FinBERT score: words x (P(positive) - P(negative)) over words;
- FinBERT neutral share: 1 for a neutral label over 1 per sentence;
- LM uncertainty: uncertainty words over words;
- net stance: hawkish minus dovish hits over hawkish plus dovish hits.

A sentence's contribution is (numerator - reference x weight) / sum(weight), where the
reference is the instrument's mean over the documents in the comparison: how far the
sentence moves its document above (positive) or below (negative) the average document.
A document's contributions sum to its value minus the reference. On each instrument
the drivers are the sentences that move the value furthest toward where that
instrument places the document: the largest positive contributions when its value is
above the reference, the largest negative ones when below. The gap chooses which
documents to explain; the drivers show what puts each instrument's value where it is.
Neutral-share ties are broken by P(neutral).
"""

import math
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.ticker import MultipleLocator, PercentFormatter  # noqa: E402
from scipy.stats import rankdata  # noqa: E402

from nrbnlp import plotstyle as ps  # noqa: E402
from nrbnlp.figures import point_labels, reserve_top  # noqa: E402
from nrbnlp.h1 import correlate  # noqa: E402
from nrbnlp.stance import VERSIONS, version_of, versioned  # noqa: E402

# FinBERT's score against net stance in each version (S12), then its neutral share
# against LM uncertainty.
NET_STANCE = {versioned("net_stance", version): version for version in VERSIONS}
COMPARISONS = {
    **{
        versioned("finbert_score_vs_net_stance", version): ("finbert_score", instrument)
        for instrument, version in NET_STANCE.items()
    },
    "finbert_neutral_vs_lm_uncertainty": ("finbert_neutral_share", "lm_uncertainty"),
}


def comparison_version(name: str) -> str:
    """The stance version a comparison uses, or "" when it has no stance instrument."""
    return next((version_of(i) for i in COMPARISONS[name] if i in NET_STANCE), "")


def _numerator_weight(sentences: pd.DataFrame, instrument: str) -> tuple[np.ndarray, np.ndarray]:
    """Each sentence's numerator and weight for an instrument's ratio of sums."""
    if instrument == "finbert_score":
        words = sentences["words"].to_numpy(float)
        tone = (sentences["p_positive"] - sentences["p_negative"]).to_numpy(float)
        return words * tone, words
    if instrument == "finbert_neutral_share":
        neutral = (sentences["label"] == "neutral").to_numpy(float)
        return neutral, np.ones(len(sentences))
    if instrument == "lm_uncertainty":
        return sentences["uncertainty_words"].to_numpy(float), sentences["words"].to_numpy(float)
    if instrument in NET_STANCE:
        version = NET_STANCE[instrument]
        hawkish = sentences[versioned("hawkish_hits", version)].to_numpy(float)
        dovish = sentences[versioned("dovish_hits", version)].to_numpy(float)
        return hawkish - dovish, hawkish + dovish
    raise ValueError(f"unknown instrument {instrument!r}")


def document_value(sentences: pd.DataFrame, instrument: str) -> float:
    """The instrument's document value recomputed from its sentences."""
    numerator, weight = _numerator_weight(sentences, instrument)
    return float(numerator.sum() / weight.sum()) if weight.sum() else math.nan


def contributions(numerator: np.ndarray, weight: np.ndarray, reference: float) -> np.ndarray:
    """(numerator - reference x weight) / total weight per sentence; zeros without weight.

    They sum to the document's value minus the reference.
    """
    total = weight.sum()
    if not total:
        return np.zeros(len(numerator))
    return (numerator - reference * weight) / total


def drivers(
    sentences: pd.DataFrame, instrument: str, direction: int, k: int, reference: float
) -> pd.DataFrame:
    """The k sentences moving the value furthest from reference in direction (+1 or -1).

    Only sentences that move it that way are listed, so there may be fewer than k.
    """
    numerator, weight = _numerator_weight(sentences, instrument)
    table = sentences.assign(
        contribution=contributions(numerator, weight, reference),
        sentence_value=np.divide(
            numerator, weight, out=np.full(len(numerator), np.nan), where=weight > 0
        ),
    )
    table = table[direction * table["contribution"] > 0]
    keys, ascending = ["_pull"], [False]
    table = table.assign(_pull=direction * table["contribution"])
    if instrument == "finbert_neutral_share":
        table = table.assign(_tie=direction * table["p_neutral"])
        keys, ascending = ["_pull", "_tie"], [False, False]
    table = table.sort_values([*keys, "seg_id"], ascending=[*ascending, True], kind="stable")
    table = table.drop(columns=[c for c in ("_pull", "_tie") if c in table]).head(k)
    return table.assign(rank=range(1, len(table) + 1)).reset_index(drop=True)


def agreement(
    documents: pd.DataFrame, a: str, b: str, top: int
) -> tuple[dict[str, Any], pd.DataFrame]:
    """Correlations, the alignment used, and every document's ranks and gap.

    documents has doc_id and columns a and b. The returned table is sorted by absolute
    gap, largest first, and marks the top documents; each has the direction its
    drivers are drawn in on each instrument: the sign of its value minus the
    instrument's mean over these documents (0 at the mean).
    """
    frame = documents[["doc_id", a, b]].astype({a: float, b: float}).dropna()
    row = correlate(list(frame[a]), list(frame[b]))
    alignment = -1 if math.isfinite(row["spearman_rho"]) and row["spearman_rho"] < 0 else 1
    n = len(frame)
    rank_a, rank_b = rankdata(frame[a]), rankdata(frame[b])
    aligned_b = rank_b if alignment == 1 else n + 1 - rank_b
    gap = rank_a - aligned_b
    reference_a, reference_b = float(frame[a].mean()), float(frame[b].mean())
    table = frame.assign(
        rank_a=rank_a,
        rank_b=rank_b,
        aligned_rank_b=aligned_b,
        gap=gap,
        abs_gap=np.abs(gap),
        direction_a=np.sign(frame[a] - reference_a).astype(int),
        direction_b=np.sign(frame[b] - reference_b).astype(int),
    )
    table = table.sort_values(["abs_gap", "doc_id"], ascending=[False, True], kind="stable")
    table = table.reset_index(drop=True)
    table["top"] = (table.index < top) & (table["abs_gap"] > 0)
    references = {"reference_a": reference_a, "reference_b": reference_b}
    return {**row, "alignment": alignment, **references}, table


def _clip(text: str, limit: int = 220) -> str:
    text = " ".join(str(text).split()).replace("|", "/")
    return text if len(text) <= limit else text[: limit - 3] + "..."


def _cell(value: float, digits: int = 3) -> str:
    return f"{value:.{digits}f}" if math.isfinite(value) else "n/a"


def _p(value: float) -> str:
    return "< 0.001" if math.isfinite(value) and value < 0.001 else _cell(value)


def summary_markdown(
    results: Mapping[str, tuple[dict[str, Any], pd.DataFrame]],
    sentences: pd.DataFrame,
    skipped: Mapping[str, str],
    context: list[str],
) -> str:
    """A short Markdown summary: correlations, the top disagreements and their drivers."""
    lines = ["# Agreement between instruments", ""]
    lines += [f"- {line}" for line in context]
    lines += [
        "- **No instrument is ground truth, FinBERT included.** A disagreement means two "
        "instruments order a document differently, not that either is wrong.",
        "- Every p-value is diagnostic only: a handful of yearly statements.",
        "- Drivers are the sentences moving each instrument's value furthest toward where "
        "that instrument places the document, measured from the instrument's mean over "
        "the documents compared; a document's contributions sum to its distance from it.",
    ]
    for name, reason in skipped.items():
        lines += ["", f"## {name}", "", f"Not run: {reason}."]
    for name, (row, table) in results.items():
        a, b = COMPARISONS[name]
        version = comparison_version(name)
        lines += [
            "",
            f"## {name}",
            "",
            *([f"Stance version: {version}.", ""] if version else []),
            f"{row['n']} documents. Pearson r {_cell(row['pearson_r'])} "
            f"(p {_p(row['pearson_p_diagnostic'])}, diagnostic); "
            f"Spearman rho {_cell(row['spearman_rho'])} "
            f"(p {_p(row['spearman_p_diagnostic'])}, diagnostic). {row['note']}",
            "",
            f"Ranks of {b} are {'as they are' if row['alignment'] == 1 else 'reversed'} "
            "for the gaps, following the sign of Spearman's rho.",
            "",
            f"| doc_id | {a} | rank | {b} | rank | aligned rank | gap |",
            "|---|---|---|---|---|---|---|",
        ]
        for doc in table[table["top"]].itertuples():
            lines.append(
                f"| {doc.doc_id} | {_cell(getattr(doc, a), 4)} | {doc.rank_a:g} "
                f"| {_cell(getattr(doc, b), 4)} | {doc.rank_b:g} | {doc.aligned_rank_b:g} "
                f"| {doc.gap:+g} |"
            )
        lines += [
            "",
            f"Reference (mean over the documents): {a} {_cell(row['reference_a'], 4)}, "
            f"{b} {_cell(row['reference_b'], 4)}.",
        ]
        for doc in table[table["top"]].itertuples():
            for instrument, direction in ((a, doc.direction_a), (b, doc.direction_b)):
                chosen = sentences[
                    (sentences["comparison"] == name)
                    & (sentences["doc_id"] == doc.doc_id)
                    & (sentences["instrument"] == instrument)
                ]
                way = {1: "raise", -1: "lower"}.get(direction, "neither raise nor lower")
                lines += [
                    "",
                    f"### {doc.doc_id}: {instrument}, sentences that {way} it most",
                    "",
                    "| # | seg_id | section | contribution | sentence |",
                    "|---|---|---|---|---|",
                ]
                for s in chosen.itertuples():
                    section = s.section if isinstance(s.section, str) else "(none)"
                    lines.append(
                        f"| {s.rank} | {s.seg_id} | {section} | {s.contribution:+.5f} "
                        f"| {_clip(s.text)} |"
                    )
                if not len(chosen):
                    lines.append("| | | | | (no sentence moves it this way) |")
    return "\n".join(lines) + "\n"


# Figure names: each instrument's axis label (and the factor its values are shown at), and
# the panel title of each instrument_b.
AXIS_NAMES = {
    "finbert_score": ("FinBERT score", 1),
    "finbert_neutral_share": ("FinBERT neutral share", 1),
    "net_stance": ("Net stance (hit balance)", 1),
    "net_stance_excluding_rate_terms": ("Net stance (hit balance)", 1),
    "lm_uncertainty": ("Uncertainty (percent of words)", 100),
}
PANEL_NAMES = {
    "net_stance": "All terms",
    "net_stance_excluding_rate_terms": "Excluding rate terms",
    "lm_uncertainty": "Uncertainty",
}


def plot_agreement(
    documents: pd.DataFrame, correlations: pd.DataFrame, calendar: pd.DataFrame, path: Path
) -> None:
    """agreement_figure, saved to path."""
    figure = agreement_figure(documents, correlations, calendar)
    ps.save(figure, path)
    plt.close(figure)


def agreement_figure(
    documents: pd.DataFrame, correlations: pd.DataFrame, calendar: pd.DataFrame
) -> plt.Figure:
    """One scatter panel per comparison run: each statement a point, top gaps named.

    documents and correlations are the rows of agreement_documents.csv and
    agreement.csv; calendar gives each statement's Gregorian fiscal year and rate era
    (nrbnlp.plotstyle.calendar). Each panel has its own axes, Spearman's rho and n in a
    band above its data, and the marker's shape is the rate era. Net stance is violet,
    lighter and hollow for the excluding version, and LM uncertainty green. Only the
    statements with
    the largest rank gaps are named, each with a leader line, placed where it covers no
    point and no other text (nrbnlp.figures).
    """
    runs = list(correlations.itertuples())
    by_doc = calendar.set_index("doc_id")
    figure, grid = ps.figure(3.3, columns=max(len(runs), 1))
    named = []
    for k, (axis, run) in enumerate(zip(grid[0], runs, strict=False)):
        mine = documents[documents["comparison"] == run.comparison]
        a, b = run.instrument_a, run.instrument_b
        (a_name, a_scale), (b_name, b_scale) = (AXIS_NAMES.get(i, (i, 1)) for i in (a, b))
        # Net stance violet (the excluding version lighter and hollow), LM uncertainty green.
        if b in NET_STANCE:
            colour, hollow = ps.version_style(ps.NET, version_of(b))
        else:
            colour, hollow = ps.UNCERTAINTY, False
        ps.style_axis(axis)
        rate_types = [by_doc["rate_type"].get(d, "") for d in mine["doc_id"]]
        for x, y, rate_type in zip(mine[a] * a_scale, mine[b] * b_scale, rate_types, strict=True):
            axis.scatter(x, y, zorder=3, **ps.scatter_marker(colour, rate_type, hollow))
        top = mine[mine["top"].astype(bool)]
        labels = [
            (getattr(d, a) * a_scale, getattr(d, b) * b_scale,
             by_doc["fy_gregorian"].get(d.doc_id, d.doc_id))
            for d in top.itertuples()
        ]  # fmt: skip
        named.append((axis, ps.rho_note(run.spearman_rho, run.n), labels))
        ps.panel_title(axis, "abcdefgh"[k], PANEL_NAMES.get(b, b))
        axis.set_xlabel(a_name)
        axis.set_ylabel(b_name)
        if b_scale == 100:
            # Ticks every 0.1 percentage points, so one decimal names each one.
            axis.yaxis.set_major_locator(MultipleLocator(0.1))
            axis.yaxis.set_major_formatter(PercentFormatter(xmax=100, decimals=1))
    ps.legend_above(figure, ps.era_keys(list(calendar["rate_type"])))
    for axis, note, _ in named:
        reserve_top(figure, axis, ps.TOP_BAND)
        axis.annotate(note, (0, 1), xycoords="axes fraction", xytext=(2, -2),
                      textcoords="offset points", ha="left", va="top", color=ps.SECONDARY,
                      fontsize=ps.TICK_SIZE)  # fmt: skip
    for axis, _, labels in named:
        point_labels(figure, axis, labels, leaders_only=True, color=ps.SECONDARY,
                     fontsize=ps.TICK_SIZE)  # fmt: skip
    return figure

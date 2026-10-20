"""Stance measures against the policy rate: a development fit and held-out residuals.

Each measure (hawkish and dovish intensity, and net stance as a secondary figure, S9),
in both versions (all terms, and excluding rate terms, S12), is fitted against
policy_rate: Spearman's rho, and the least-squares line measure =
intercept + slope x policy_rate. A fit's residual standard deviation is
sqrt(SSR / (n - 2)). A document's residual, observed minus predicted measure, is also
given in units of the residual standard deviation of the fit that predicted it.

Three designs:

- dev_to_test: the fit on lexicon_dev documents only, with the in-sample residual of
  each of them (role fitted) and the prediction of every lexicon_test document (role
  held_out), in development residual standard deviations.
- all: one fit on every document, with each document's in-sample residual.
- loo: each document predicted by a fit on all the others (role held_out).

Each design is run within each rate_type, and, when the documents have more than one,
on all rate types together. bank_rate and repo_rate are different instruments, so a
row whose fit or predicted document spans both is flagged pooled_rate_types.

Every p-value is diagnostic only and is named so: the samples are a handful of yearly
statements, which are not independent of each other.
"""

import math
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats

from nrbnlp.registry import RATE_TYPES, undefined_columns
from nrbnlp.stance import VERSIONS, version_of, versioned

# The measures in each version (S12); net stance is secondary in both.
BASE_MEASURES = ("hawkish_intensity", "dovish_intensity", "net_stance")
MEASURES = tuple(versioned(measure, version) for version in VERSIONS for measure in BASE_MEASURES)
SECONDARY = tuple(versioned("net_stance", version) for version in VERSIONS)
POOLED = "all_rate_types"
# A residual standard deviation needs more documents than the line's two parameters.
MIN_DOCUMENTS = 3

COLUMNS = (
    "design",
    "rate_group",
    "pooled_rate_types",
    "measure",
    "version",
    "secondary",
    "role",
    "doc_id",
    "split",
    "rate_type",
    "policy_rate",
    "observed",
    "predicted",
    "residual",
    "residual_sd_units",
    "fit_n",
    "fit_slope",
    "fit_intercept",
    "fit_residual_sd",
    "fit_r_squared",
    "fit_slope_p_diagnostic",
    "fit_spearman_rho",
    "fit_spearman_p_diagnostic",
    "fit_note",
    "document_note",
)
# Text columns that are empty when there is nothing to note.
NOTES = ("fit_note", "document_note")


@dataclass(frozen=True)
class Fit:
    n: int
    slope: float = math.nan
    intercept: float = math.nan
    residual_sd: float = math.nan
    r_squared: float = math.nan
    slope_p_diagnostic: float = math.nan
    spearman_rho: float = math.nan
    spearman_p_diagnostic: float = math.nan
    note: str = ""


def fit(x: Sequence[float], y: Sequence[float]) -> Fit:
    """Spearman's rho and the least-squares line of y on x, over pairs where both are finite.

    Everything is NaN, with a note, when there are fewer than MIN_DOCUMENTS pairs or x
    does not vary. When y does not vary, rho and the p-values are NaN.
    """
    pairs = [(a, b) for a, b in zip(x, y, strict=True) if math.isfinite(a) and math.isfinite(b)]
    n = len(pairs)
    if n < MIN_DOCUMENTS:
        return Fit(n, note=f"fewer than {MIN_DOCUMENTS} documents with a value")
    xs, ys = (np.array(column, dtype=float) for column in zip(*pairs, strict=True))
    if np.ptp(xs) == 0:
        return Fit(n, note="policy_rate is the same in every document")
    line = stats.linregress(xs, ys)
    residuals = ys - (line.intercept + line.slope * xs)
    residual_sd = math.sqrt(float(np.sum(residuals**2)) / (n - 2))
    if np.ptp(ys) == 0:
        return Fit(
            n, float(line.slope), float(line.intercept), residual_sd,
            note="the measure is the same in every document",
        )  # fmt: skip
    rho, rho_p = stats.spearmanr(xs, ys)
    return Fit(
        n=n,
        slope=float(line.slope),
        intercept=float(line.intercept),
        residual_sd=residual_sd,
        r_squared=float(line.rvalue**2),
        slope_p_diagnostic=float(line.pvalue),
        spearman_rho=float(rho),
        spearman_p_diagnostic=float(rho_p),
    )


def rate_table(
    registry: Iterable[Mapping[str, str | None]], doc_ids: Sequence[str]
) -> tuple[pd.DataFrame, list[str]]:
    """policy_rate and rate_type of each document, and every problem with them.

    A blank or invalid cell is reported, never filled in or guessed. A document whose
    rate_status leaves policy_rate undefined (no_fixed_rate) has no level: its
    policy_rate is NaN, it is no problem, and no fit uses it.
    """
    rows = {row["doc_id"]: row for row in registry}
    table, problems = [], []
    for doc_id in doc_ids:
        row = rows.get(doc_id)
        if row is None:
            problems.append(f"{doc_id}: not in the registry")
            continue
        rate_type = (row.get("rate_type") or "").strip()
        cell = (row.get("policy_rate") or "").strip()
        try:
            rate = float(cell)
        except ValueError:
            rate = math.nan
        status = (row.get("rate_status") or "").strip()
        if "policy_rate" in undefined_columns(status):
            if cell:
                problems.append(
                    f"{doc_id}: policy_rate is entered, but rate_status {status} leaves it "
                    "undefined"
                )
            rate = math.nan
        elif not cell:
            problems.append(f"{doc_id}: policy_rate is blank")
        elif not math.isfinite(rate):
            problems.append(f"{doc_id}: policy_rate {cell!r} is not a number")
        if rate_type not in RATE_TYPES:
            shown = repr(rate_type) if rate_type else "blank"
            problems.append(f"{doc_id}: rate_type is {shown}, not one of {', '.join(RATE_TYPES)}")
        table.append({"doc_id": doc_id, "rate_type": rate_type, "policy_rate": rate})
    return pd.DataFrame(table, columns=["doc_id", "rate_type", "policy_rate"]), problems


def _rows(
    design: str,
    group: str,
    measure: str,
    result: Fit,
    fitted: pd.DataFrame,
    documents: pd.DataFrame,
    role: str,
) -> list[dict[str, Any]]:
    rows = []
    fitted_types = set(fitted["rate_type"])
    for document in documents.itertuples(index=False):
        observed = float(getattr(document, measure))
        predicted = result.intercept + result.slope * document.policy_rate
        residual = observed - predicted
        units = residual / result.residual_sd if result.residual_sd > 0 else math.nan
        rows.append(
            {
                "design": design,
                "rate_group": group,
                "pooled_rate_types": len(fitted_types | {document.rate_type}) > 1,
                "measure": measure,
                "version": version_of(measure),
                "secondary": measure in SECONDARY,
                "role": role,
                "doc_id": document.doc_id,
                "split": document.split,
                "rate_type": document.rate_type,
                "policy_rate": document.policy_rate,
                "observed": observed,
                "predicted": predicted,
                "residual": residual,
                "residual_sd_units": units,
                "fit_n": result.n,
                "fit_slope": result.slope,
                "fit_intercept": result.intercept,
                "fit_residual_sd": result.residual_sd,
                "fit_r_squared": result.r_squared,
                "fit_slope_p_diagnostic": result.slope_p_diagnostic,
                "fit_spearman_rho": result.spearman_rho,
                "fit_spearman_p_diagnostic": result.spearman_p_diagnostic,
                "fit_note": result.note,
                "document_note": _document_note(observed, document.policy_rate),
            }
        )
    return rows


def _document_note(observed: float, policy_rate: float) -> str:
    if not math.isfinite(policy_rate):
        return "no fixed policy rate"
    return "" if math.isfinite(observed) else "the measure is undefined"


def _fit(documents: pd.DataFrame, measure: str) -> Fit:
    return fit(list(documents["policy_rate"]), list(documents[measure].astype(float)))


def oos_table(documents: pd.DataFrame) -> pd.DataFrame:
    """Every design, rate group and measure, one row per document and fit.

    documents has one row per document: doc_id, split (lexicon_dev or lexicon_test),
    rate_type, policy_rate and each of MEASURES.
    """
    present = [rate_type for rate_type in RATE_TYPES if rate_type in set(documents["rate_type"])]
    groups = [(rate_type, documents[documents["rate_type"] == rate_type]) for rate_type in present]
    if len(present) > 1:
        groups.append((POOLED, documents))
    rows: list[dict[str, Any]] = []
    for group, frame in groups:
        frame = frame.reset_index(drop=True)
        dev = frame[frame["split"] == "lexicon_dev"]
        test = frame[frame["split"] == "lexicon_test"]
        for measure in MEASURES:
            result = _fit(dev, measure)
            rows += _rows("dev_to_test", group, measure, result, dev, dev, "fitted")
            rows += _rows("dev_to_test", group, measure, result, dev, test, "held_out")
            result = _fit(frame, measure)
            rows += _rows("all", group, measure, result, frame, frame, "fitted")
            for i in frame.index:
                rest = frame.drop(index=i)
                result = _fit(rest, measure)
                rows += _rows("loo", group, measure, result, rest, frame.loc[[i]], "held_out")
    return pd.DataFrame(rows, columns=list(COLUMNS))


def read_oos_table(path: Path) -> pd.DataFrame:
    """oos_table output as saved to stance.oos_report, with its empty notes restored."""
    table = pd.read_csv(path, dtype=dict.fromkeys(NOTES, str))
    table[list(NOTES)] = table[list(NOTES)].fillna("")
    return table


def documents_line(table: pd.DataFrame) -> str:
    """The documents of oos_table output by split and rate_type, counting only those with a level.

    A document whose policy_rate is undefined (no_fixed_rate) is in no fit and has no
    residual, so it is named, not counted.
    """
    documents = table.drop_duplicates("doc_id")
    level = documents["policy_rate"].notna()
    counts = documents[level].groupby(["split", "rate_type"]).size()
    line = "Documents with a level: " + ", ".join(
        f"{split} {rate_type} {n}" for (split, rate_type), n in counts.items()
    )
    without = list(documents.loc[~level, "doc_id"])
    if without:
        line += f"; no level, so in no fit and without a residual: {', '.join(without)}"
    return line


def summary_context(
    table: pd.DataFrame,
    written: str,
    scope: str,
    rate_terms: Sequence[str],
    unavailable: str = "",
    missing: Sequence[str] = (),
) -> list[str]:
    """The lines that head the summary: who wrote it, the documents and how they were scored.

    unavailable is the registry's unavailable_line, and missing the documents left out
    for having no segments.
    """
    return [
        written,
        documents_line(table)
        + (f"; {unavailable}" if unavailable else "")
        + (f". Not segmented, left out: {', '.join(missing)}." if missing else "."),
        "Each measure is fitted against policy_rate; residuals are observed minus "
        "predicted measure, in residual SDs of the fit that predicted them.",
        f"Scoring scope: {scope} (nrbnlp.scope; scoring_scope in config).",
        "Every measure is reported in two versions (S12): all terms, and excluding rate "
        "terms (names ending in _excluding_rate_terms), scored again without the rate_term "
        f"entries ({', '.join(rate_terms) or 'none'}).",
    ]


def _number(value: float, digits: int = 3) -> str:
    return f"{value:.{digits}f}" if math.isfinite(value) else "n/a"


def _p(value: float) -> str:
    return "< 0.001" if math.isfinite(value) and value < 0.001 else _number(value)


def summary_markdown(table: pd.DataFrame, context: Sequence[str]) -> str:
    """A short Markdown summary of oos_table output; context lines head the page."""
    lines = ["# Stance against the policy rate", ""]
    lines += [f"- {line}" for line in context]
    lines += [
        "- **Every p-value below is diagnostic only**, not a test: the samples are a "
        "handful of yearly statements, which are not independent of each other.",
        "- Hawkish and dovish intensity are the measures; net stance is secondary (S9).",
        "- Rows marked **pooled** fit or predict bank_rate and repo_rate documents "
        "together, two different instruments.",
        "",
        "## Fits on lexicon_dev (dev_to_test) and on all documents (all)",
        "",
        "| design | rate group | measure | n | slope | Spearman rho | Spearman p (diagnostic) "
        "| slope p (diagnostic) | residual SD | note |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    # One fit per design, rate group and measure; its rows all carry the same figures.
    fits = table[table["design"] != "loo"]
    for (design, group, measure), rows in fits.groupby(
        ["design", "rate_group", "measure"], sort=False
    ):
        first = rows.iloc[0]
        pooled = " **pooled**" if rows["pooled_rate_types"].any() else ""
        lines.append(
            f"| {design} | {group}{pooled} | {measure} | {first.fit_n} "
            f"| {_number(first.fit_slope)} | {_number(first.fit_spearman_rho)} "
            f"| {_p(first.fit_spearman_p_diagnostic)} "
            f"| {_p(first.fit_slope_p_diagnostic)} | {_number(first.fit_residual_sd)} "
            f"| {first.fit_note} |"
        )
    lines += [
        "",
        "## lexicon_test residuals, in development residual SDs",
        "",
        "| doc_id | rate group | " + " | ".join(MEASURES) + " |",
        "|---|---|" + "---|" * len(MEASURES),
    ]
    held = table[(table["design"] == "dev_to_test") & (table["role"] == "held_out")]
    for (doc_id, group), rows in held.groupby(["doc_id", "rate_group"], sort=False):
        by_measure = rows.set_index("measure")
        pooled = " **pooled**" if rows["pooled_rate_types"].any() else ""
        cells = [_number(by_measure.at[m, "residual_sd_units"], 2) for m in MEASURES]
        lines.append(f"| {doc_id} | {group}{pooled} | " + " | ".join(cells) + " |")
    if held.empty:
        lines.append("| (no lexicon_test document) | | " + " | ".join("" for _ in MEASURES) + " |")
    lines += [
        "",
        "## Leave-one-out",
        "",
        "| rate group | measure | documents with a level | slope, lowest to highest "
        "| largest absolute residual (SDs) |",
        "|---|---|---|---|---|",
    ]
    loo = table[table["design"] == "loo"]
    for (group, measure), rows in loo.groupby(["rate_group", "measure"], sort=False):
        pooled = " **pooled**" if rows["pooled_rate_types"].any() else ""
        slopes = rows["fit_slope"].dropna()
        spread = f"{_number(slopes.min())} to {_number(slopes.max())}" if len(slopes) else "n/a"
        largest = rows["residual_sd_units"].abs().max()
        level = int(rows["policy_rate"].notna().sum())
        lines.append(
            f"| {group}{pooled} | {measure} | {level} | {spread} | {_number(largest, 2)} |"
        )
    return "\n".join(lines) + "\n"

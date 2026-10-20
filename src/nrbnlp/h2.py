"""H2: LM uncertainty in shock against stable statements.

Which statements are shocks comes from config (periods.shock), set by the user and
never chosen here (AGENTS.md section 5). Every other LM-scored statement is stable.
For each measure, three comparisons: all shock statements against stable, and each
shock alone against stable.

H2 tests uncertainty_prop only. Modal confidence takes the role set in
h2.modal_confidence (decision 8 of
notes/experiments/2026-10-18_decisions-before-freeze.md): descriptive, so its rows give
both groups' means and SDs and nothing else, or tested, so it is treated as
uncertainty_prop is.

Each tested comparison gives both groups' means and SDs and Cohen's d, (mean shock - mean
stable) / pooled SD, with the pooled SD from both groups' squared deviations over
n_shock + n_stable - 2. The interval is a percentile bootstrap: each draw resamples
each group with replacement, within the group, from a generator seeded with the
configured seed, so every comparison is reproducible on its own. A draw whose pooled
SD is 0 has no d; such draws are counted, not used. Leave-one-out recomputes d without
each statement in turn and names any whose removal reverses its sign.

The declared variant (fifth amendment of the decision log; sensitivity.variants lists
uncertainty_excluding_risk) is uncertainty_prop without the words of
sensitivity.risk_family, compared in the same way and reported next to the H2 primary
result only.

Exploratory, not a test of H2, and conceived after the H2 result had been seen: the
time trend of the measure (Spearman's rho with the fiscal year), and each shock
statement against the mean of its neighbours in fiscal-year order. Differences only, no
p-value.
"""

import math
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy import stats  # noqa: E402

from nrbnlp.figures import reserve_top, save  # noqa: E402
from nrbnlp.lm_scoring import MayMonth, word_hits, words  # noqa: E402

MEASURES = ("uncertainty_prop", "modal_confidence")
# H2 tests this measure; the role of the other comes from config (measure_roles).
TESTED = "uncertainty_prop"
ROLES = ("tested", "descriptive")
ALL_SHOCKS = "all_shocks"
# The declared H2 variant: its name in sensitivity.variants, and its measure.
VARIANT_NAME = "uncertainty_excluding_risk"
VARIANT = "uncertainty_excluding_risk_prop"
EFFECT_COLUMNS = [
    "measure", "role", "comparison", "n_shock", "n_stable", "mean_shock", "mean_stable",
    "sd_shock", "sd_stable", "cohens_d", "ci_low", "ci_high", "ci_level", "bootstrap_draws",
    "bootstrap_seed", "undefined_draws", "loo_d_min", "loo_d_max", "loo_sign_flipped_by",
    "shock_doc_ids", "note",
]  # fmt: skip

# Figure colours: the validated default palette's first two categorical slots.
SURFACE, INK, MUTED, GRID = "#fcfcfb", "#52514e", "#898781", "#e1e0d9"
STABLE_COLOUR, SHOCK_COLOUR = "#2a78d6", "#eb6834"


def measure_roles(settings: Mapping[str, Any]) -> dict[str, str]:
    """Each measure's role: TESTED is tested, modal_confidence as h2.modal_confidence says."""
    role = settings.get("modal_confidence")
    if role not in ROLES:
        raise ValueError(f"h2.modal_confidence is {role!r}, not one of {', '.join(ROLES)}")
    return {measure: "tested" if measure == TESTED else role for measure in MEASURES}


def shock_problems(
    periods: Mapping[str, Any],
    registry: Iterable[Mapping[str, str | None]],
    scored: Iterable[str],
) -> list[str]:
    """Every reason the configured shock lists cannot be used yet. Empty when usable.

    Each list must be non-empty, each doc_id in one list only, in the registry with a
    release date, and LM-scored; and the user must have set confirmed to true.
    """
    problems = []
    if periods.get("confirmed") is not True:
        problems.append(
            "periods.confirmed is not true: the user confirms each listed statement's "
            "release date against the registry first"
        )
    rows = {row["doc_id"]: row for row in registry}
    scored, seen = set(scored), {}
    for name, doc_ids in (periods.get("shock") or {}).items():
        if not doc_ids:
            problems.append(f"periods.shock.{name} is empty: the user lists its doc_ids")
        for doc_id in doc_ids or []:
            if doc_id in seen:
                problems.append(f"{doc_id} is in both {seen[doc_id]} and {name}")
            seen[doc_id] = name
            if doc_id not in rows:
                problems.append(f"{doc_id} ({name}) is not in the registry")
                continue
            if not (rows[doc_id].get("release_date") or "").strip():
                problems.append(f"{doc_id} ({name}) has no release_date in the registry")
            if doc_id not in scored:
                problems.append(f"{doc_id} ({name}) has no LM scores")
    if not periods.get("shock"):
        problems.append("periods.shock lists no shock")
    return problems


def _squares(values: np.ndarray) -> np.ndarray:
    """Sum of squared deviations from the mean, along the last axis."""
    return ((values - values.mean(axis=-1, keepdims=True)) ** 2).sum(axis=-1)


def cohens_d(shock: Sequence[float], stable: Sequence[float]) -> float:
    """(mean shock - mean stable) / pooled SD; NaN when undefined."""
    a, b = np.asarray(shock, dtype=float), np.asarray(stable, dtype=float)
    if len(a) < 1 or len(b) < 1 or len(a) + len(b) < 3:
        return math.nan
    pooled = (_squares(a) + _squares(b)) / (len(a) + len(b) - 2)
    if pooled == 0:
        return math.nan
    return float((a.mean() - b.mean()) / math.sqrt(pooled))


def bootstrap_interval(
    shock: Sequence[float], stable: Sequence[float], draws: int, seed: int, level: float
) -> tuple[float, float, int]:
    """Percentile interval of d over draws resampling each group within itself.

    Returns the lower and upper bound and the number of draws without a d (pooled SD
    0). The bounds are NaN when d itself is undefined.
    """
    a, b = np.asarray(shock, dtype=float), np.asarray(stable, dtype=float)
    if math.isnan(cohens_d(a, b)):
        return math.nan, math.nan, 0
    rng = np.random.default_rng(seed)
    resampled_a = a[rng.integers(0, len(a), size=(draws, len(a)))]
    resampled_b = b[rng.integers(0, len(b), size=(draws, len(b)))]
    pooled = (_squares(resampled_a) + _squares(resampled_b)) / (len(a) + len(b) - 2)
    defined = pooled > 0
    d = (resampled_a.mean(axis=1) - resampled_b.mean(axis=1))[defined] / np.sqrt(pooled[defined])
    tail = (1 - level) / 2 * 100
    low, high = np.percentile(d, [tail, 100 - tail])
    return float(low), float(high), int((~defined).sum())


def _flips(full: float, dropped: float) -> bool:
    return (
        math.isfinite(full)
        and math.isfinite(dropped)
        and full != 0
        and dropped != 0
        and math.copysign(1, full) != math.copysign(1, dropped)
    )


def comparisons(
    scores: pd.DataFrame,
    shocks: Mapping[str, Sequence[str]],
    bootstrap: Mapping[str, Any],
    roles: Mapping[str, str],
    measures: Sequence[str] = MEASURES,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Every measure and comparison, and every leave-one-out d of a measure not descriptive.

    scores has one row per LM-scored statement with doc_id and each of measures.
    bootstrap holds bootstrap_seed, bootstrap_draws and interval. roles gives each
    measure's role, as measure_roles() does: a descriptive measure's rows have its group
    means and SDs, and no d, interval or leave-one-out.
    """
    every_shock = {doc_id for doc_ids in shocks.values() for doc_id in doc_ids}
    stable = scores[~scores["doc_id"].isin(every_shock)]
    groups = {ALL_SHOCKS: sorted(every_shock), **{k: list(v) for k, v in shocks.items()}}
    effects, details = [], []
    for measure in measures:
        for comparison, doc_ids in groups.items():
            shock = scores[scores["doc_id"].isin(doc_ids)]
            a = shock[measure].astype(float).dropna()
            b = stable[measure].astype(float).dropna()
            means = {
                "measure": measure,
                "role": roles[measure],
                "comparison": comparison,
                "n_shock": len(a),
                "n_stable": len(b),
                "mean_shock": float(a.mean()) if len(a) else math.nan,
                "mean_stable": float(b.mean()) if len(b) else math.nan,
                "sd_shock": float(a.std(ddof=1)) if len(a) > 1 else math.nan,
                "sd_stable": float(b.std(ddof=1)) if len(b) > 1 else math.nan,
            }
            if roles[measure] == "descriptive":
                effects.append(
                    {
                        **means,
                        "shock_doc_ids": ";".join(shock["doc_id"]),
                        "note": "descriptive (h2.modal_confidence): means and SDs only, not tested",
                    }
                )
                continue
            d = cohens_d(a, b)
            low, high, undefined = bootstrap_interval(
                a,
                b,
                bootstrap["bootstrap_draws"],
                bootstrap["bootstrap_seed"],
                bootstrap["interval"],
            )
            loo = []
            for group, frame, series in (("shock", shock, a), ("stable", stable, b)):
                for index in series.index:
                    rest = series.drop(index=index)
                    pair = (rest, b) if group == "shock" else (a, rest)
                    dropped = cohens_d(*pair)
                    loo.append(
                        {
                            "measure": measure,
                            "comparison": comparison,
                            "dropped": frame.at[index, "doc_id"],
                            "dropped_from": group,
                            "cohens_d": dropped,
                            "sign_flip": _flips(d, dropped),
                        }
                    )
            details += loo
            values = [row["cohens_d"] for row in loo if math.isfinite(row["cohens_d"])]
            note = []
            if len(a) < 2:
                note.append("one shock statement: its group has no spread of its own")
            if undefined:
                note.append(f"{undefined} bootstrap draws had pooled SD 0 and no d")
            effects.append(
                {
                    **means,
                    "cohens_d": d,
                    "ci_low": low,
                    "ci_high": high,
                    "ci_level": bootstrap["interval"],
                    "bootstrap_draws": bootstrap["bootstrap_draws"],
                    "bootstrap_seed": bootstrap["bootstrap_seed"],
                    "undefined_draws": undefined,
                    "loo_d_min": min(values, default=math.nan),
                    "loo_d_max": max(values, default=math.nan),
                    "loo_sign_flipped_by": ";".join(r["dropped"] for r in loo if r["sign_flip"]),
                    "shock_doc_ids": ";".join(shock["doc_id"]),
                    "note": "; ".join(note),
                }
            )
    # A descriptive row leaves every effect column empty.
    return pd.DataFrame(effects, columns=EFFECT_COLUMNS), pd.DataFrame(details)


def without_words(
    texts: Iterable[str],
    uncertainty: frozenset[str],
    family: Sequence[str],
    may_month: MayMonth | None,
) -> dict[str, float]:
    """Words and uncertainty words of texts, those in family, and VARIANT.

    Counted as nrbnlp.lm_scoring.score counts them (every word, the month "may" in no
    list), so total_words and uncertainty_count reproduce the LM scores of the same
    texts. VARIANT is the uncertainty words outside family over all words.
    """
    texts = list(texts)
    hits = word_hits(texts, uncertainty, may_month)
    total = sum(len(words(text)) for text in texts)
    count = sum(hits.values())
    in_family = sum(hits[word] for word in family)
    return {
        "total_words": total,
        "uncertainty_count": count,
        "risk_family_count": in_family,
        VARIANT: (count - in_family) / total if total else math.nan,
    }


def fiscal_year(fy_bs: str) -> int:
    """The first Bikram Sambat year of a fiscal year such as "2072/73"."""
    return int(str(fy_bs).split("/")[0])


def time_trend(scores: pd.DataFrame, measure: str = TESTED) -> tuple[int, float]:
    """Statements with a value, and Spearman's rho of measure with the fiscal year.

    Exploratory: no p-value is computed.
    """
    rows = scores.dropna(subset=[measure])
    if len(rows) < 2:
        return len(rows), math.nan
    years = rows["fy_bs"].map(fiscal_year)
    return len(rows), float(stats.spearmanr(years, rows[measure].astype(float)).statistic)


NEIGHBOUR_COLUMNS = [
    "shock", "doc_id", "fy_bs", "value", "before", "after", "mean_before", "mean_after",
    "mean_neighbours", "difference", "note",
]  # fmt: skip


def neighbour_differences(
    scores: pd.DataFrame, shocks: Mapping[str, Sequence[str]], k: int, measure: str = TESTED
) -> pd.DataFrame:
    """Each shock statement against the mean of the k statements before and k after it.

    Statements are ordered by fiscal year. Other shock statements and statements without
    a value are skipped as neighbours; a side with fewer than k is used as found, and
    noted. difference is the statement's value minus the mean of all its neighbours.
    Exploratory: differences only, no p-value.
    """
    every = {doc_id for doc_ids in shocks.values() for doc_id in doc_ids}
    ordered = scores.dropna(subset=[measure]).sort_values("fy_bs").reset_index(drop=True)
    around = ordered[~ordered["doc_id"].isin(every)]
    rows = []
    for shock, doc_ids in shocks.items():
        for doc_id in doc_ids:
            mine = ordered[ordered["doc_id"] == doc_id]
            if mine.empty:
                rows.append({"shock": shock, "doc_id": doc_id, "note": "no value"})
                continue
            fy, value = mine["fy_bs"].iloc[0], float(mine[measure].iloc[0])
            before = around[around["fy_bs"] < fy].tail(k)
            after = around[around["fy_bs"] > fy].head(k)
            both = pd.concat([before, after])[measure].astype(float)
            sides = {"before": before, "after": after}
            short = [side for side, found in sides.items() if len(found) < k]
            rows.append(
                {
                    "shock": shock,
                    "doc_id": doc_id,
                    "fy_bs": fy,
                    "value": value,
                    "before": ";".join(before["doc_id"]),
                    "after": ";".join(after["doc_id"]),
                    "mean_before": float(before[measure].mean()) if len(before) else math.nan,
                    "mean_after": float(after[measure].mean()) if len(after) else math.nan,
                    "mean_neighbours": float(both.mean()) if len(both) else math.nan,
                    "difference": value - float(both.mean()) if len(both) else math.nan,
                    "note": "; ".join(f"fewer than {k} {side}" for side in short),
                }
            )
    return pd.DataFrame(rows, columns=NEIGHBOUR_COLUMNS)


def exploratory_markdown(
    trend: tuple[int, float], table: pd.DataFrame, context: Sequence[str], measure: str = TESTED
) -> str:
    """The exploratory summary: the time trend and each shock statement's difference."""
    n, rho = trend
    lines = ["# Exploratory, not a test of H2: uncertainty over time and around shocks", ""]
    lines += [f"- {line}" for line in context]
    lines += [
        "- **Exploratory, conceived after the H2 result had been seen.** Neither analysis is "
        "a test of H2, and no p-value is computed or reported.",
        "",
        "## Time trend",
        "",
        f"Spearman's rho of {measure} with the fiscal year, over {n} statements: {_cell(rho)}.",
        "",
        "## Each shock statement against its neighbours",
        "",
        f"difference = the statement's {measure} minus the mean of its neighbours (the "
        "statements before and after it in fiscal-year order, other shock statements "
        "skipped).",
        "",
        "| shock | statement | value | before | mean before | after | mean after "
        "| mean of neighbours | difference | note |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for row in table.itertuples():
        lines.append(
            f"| {row.shock} | {row.doc_id} | {_cell(row.value, 5)} "
            f"| {str(row.before).replace(';', ', ')} | {_cell(row.mean_before, 5)} "
            f"| {str(row.after).replace(';', ', ')} | {_cell(row.mean_after, 5)} "
            f"| {_cell(row.mean_neighbours, 5)} | {_cell(row.difference, 5)} | {row.note} |"
        )
    return "\n".join(lines) + "\n"


def _cell(value: float, digits: int = 3) -> str:
    return f"{value:.{digits}f}" if math.isfinite(value) else "n/a"


def _digits(measure: str) -> int:
    return 5 if measure.endswith("_prop") else 3


def _effect_lines(rows: pd.DataFrame, heading: str) -> list[str]:
    """The table of one measure that is compared, with d, its interval and leave-one-out."""
    lines = [
        "",
        f"## {heading}",
        "",
        "| comparison | n shock | n stable | mean shock | mean stable | d "
        "| interval | leave-one-out d | flipped by | note |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for row in rows.itertuples():
        digits = _digits(row.measure)
        lines.append(
            f"| {row.comparison} | {row.n_shock} | {row.n_stable} "
            f"| {_cell(row.mean_shock, digits)} | {_cell(row.mean_stable, digits)} "
            f"| {_cell(row.cohens_d, 2)} | {_cell(row.ci_low, 2)} to {_cell(row.ci_high, 2)} "
            f"| {_cell(row.loo_d_min, 2)} to {_cell(row.loo_d_max, 2)} "
            f"| {row.loo_sign_flipped_by or 'none'} | {row.note} |"
        )
    return lines


_EFFECT_NOTES = [
    "- Cohen's d is (mean shock - mean stable) / pooled SD. The interval is a "
    "percentile bootstrap, resampling each group within itself.",
    "- *Flipped by* names each statement whose removal reverses the sign of d.",
]


def summary_markdown(effects: pd.DataFrame, context: Sequence[str], figure: str) -> str:
    """A short Markdown summary of comparisons() output."""
    lines = ["# H2: uncertainty in shock and stable statements", ""]
    lines += [f"- {line}" for line in context]
    tested = [
        m for m in MEASURES if (effects.loc[effects["measure"] == m, "role"] == "tested").any()
    ]
    lines += [
        f"- Tested in H2: {', '.join(tested)}. A measure marked descriptive is reported "
        "with each group's mean and SD only.",
        *_EFFECT_NOTES,
        f"- Figure: `{figure}`.",
    ]
    for measure in MEASURES:
        rows = effects[effects["measure"] == measure]
        digits = _digits(measure)
        if (rows["role"] == "descriptive").all():
            lines += [
                "",
                f"## {measure} (descriptive, not tested)",
                "",
                "| comparison | n shock | n stable | mean shock | mean stable | SD shock "
                "| SD stable |",
                "|---|---|---|---|---|---|---|",
            ]
            for row in rows.itertuples():
                lines.append(
                    f"| {row.comparison} | {row.n_shock} | {row.n_stable} "
                    f"| {_cell(row.mean_shock, digits)} | {_cell(row.mean_stable, digits)} "
                    f"| {_cell(row.sd_shock, digits)} | {_cell(row.sd_stable, digits)} |"
                )
            continue
        lines += _effect_lines(rows, measure)
    return "\n".join(lines) + "\n"


def variant_markdown(effects: pd.DataFrame, context: Sequence[str]) -> str:
    """A short Markdown summary of comparisons() output for VARIANT."""
    lines = ["# H2 variant: uncertainty excluding the risk family", ""]
    lines += [f"- {line}" for line in context]
    lines += [
        "- A sensitivity variant, declared before any H2 result (fifth amendment of the "
        "decision log). It is reported next to the H2 primary result and replaces nothing.",
        *_EFFECT_NOTES,
    ]
    lines += _effect_lines(effects[effects["measure"] == VARIANT], VARIANT)
    return "\n".join(lines) + "\n"


# Room, in points: above the data for the shock names, and between the title and the
# panel for the legend row.
SHOCK_BAND, LEGEND_ROW = 18, 17


def plot_uncertainty(
    years: Sequence[str],
    scores: pd.DataFrame,
    shocks: Mapping[str, Sequence[str]],
    path: Path,
) -> None:
    """uncertainty_figure, saved to path."""
    figure = uncertainty_figure(years, scores, shocks)
    save(figure, path, dpi=200, facecolor=SURFACE)
    plt.close(figure)


def uncertainty_figure(
    years: Sequence[str], scores: pd.DataFrame, shocks: Mapping[str, Sequence[str]]
) -> plt.Figure:
    """Uncertainty words as a percent of prose words over fiscal years, shocks marked.

    years is every fiscal year in the corpus, so a statement without scores is a gap.
    Shock statements are drawn larger in the second palette colour; each shock's name
    is written once, above its statements, in a band that holds no data. The legend
    (stable and shock) has its own row under the title.
    """
    shock_of = {doc_id: name for name, doc_ids in shocks.items() for doc_id in doc_ids}
    by_year = scores.set_index("fy_bs")
    x = list(range(len(years)))
    y = [100 * by_year["uncertainty_prop"].get(fy, math.nan) for fy in years]
    plt.rcParams.update({"font.family": "sans-serif", "font.size": 9})
    figure, axis = plt.subplots(figsize=(8, 3.8), facecolor=SURFACE)
    axis.set_facecolor(SURFACE)
    axis.grid(axis="y", color=GRID, linewidth=0.75)
    axis.set_axisbelow(True)
    for side in ("top", "right"):
        axis.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        axis.spines[side].set_color(MUTED)
    axis.tick_params(colors=MUTED, labelcolor=INK)
    axis.plot(
        x,
        y,
        color=STABLE_COLOUR,
        linewidth=2,
        marker="o",
        markersize=6,
        markeredgecolor=SURFACE,
        markeredgewidth=1.5,
        label="stable statement",
    )
    marked, positions = False, {}
    for i, fy in enumerate(years):
        doc_id = by_year["doc_id"].get(fy) if fy in by_year.index else None
        if doc_id in shock_of and math.isfinite(y[i]):
            axis.plot(
                i,
                y[i],
                linestyle="none",
                marker="o",
                markersize=10,
                color=SHOCK_COLOUR,
                markeredgecolor=SURFACE,
                markeredgewidth=2,
                label=None if marked else "shock statement",
            )
            positions.setdefault(shock_of[doc_id], []).append(i)
            marked = True
    axis.set_title(
        "LM uncertainty words, percent of prose words, by statement",
        loc="left",
        color=INK,
        pad=LEGEND_ROW,
    )
    axis.legend(frameon=False, loc="lower right", bbox_to_anchor=(1, 1), ncol=2,
                labelcolor=INK, borderaxespad=0.1)  # fmt: skip
    axis.set_xticks(x, years, rotation=45, ha="right")
    axis.set_xlabel("Fiscal year (Bikram Sambat)", color=INK)
    axis.margins(y=0.1)
    figure.tight_layout()
    if positions:
        reserve_top(figure, axis, SHOCK_BAND)
    for name, places in positions.items():
        axis.annotate(
            name,
            (sum(places) / len(places), 1),
            xycoords=("data", "axes fraction"),
            xytext=(0, -3),
            textcoords="offset points",
            ha="center",
            va="top",
            color=INK,
        )
    figure.tight_layout()
    return figure

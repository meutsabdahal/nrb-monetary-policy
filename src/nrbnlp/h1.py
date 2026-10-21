"""H1: stance measures and the policy rate, with leave-one-out checks.

Primary (H1): the contemporaneous association between each stance measure (hawkish
intensity, dovish intensity, and net stance as a secondary figure, S9) and the level
of the policy rate in the same statement, over all documents and within each rate_type
era. An era is a run of consecutive fiscal years with the same rate_type; a group that
spans more than one rate_type is flagged pooled_rate_types.

Exploratory, never a test of H1 (AGENTS.md section 5): the association with the next
statement's rate_change_bp, and mean stance for statements whose rate_direction is
hike, cut or hold. A next change measured across a change of rate_type compares two
instruments; it is flagged, and it never enters an era's figures.

A statement marked unavailable in the registry has no stance score. It belongs to no
era and does not end one, and its policy facts are never required. When its
rate_change_bp is entered, it is still the previous statement's next change, since it
is the following fiscal year's statement.

A statement's rate_status can leave its rate cells undefined (nrbnlp.registry). One
with no_fixed_rate has no level, so the level tests skip it; one with no_fixed_rate or
change_undefined has no change, so it is the previous statement's next change only as
a missing value. Neither is a problem, and neither is ever filled.

Associations are Spearman's rho and Pearson's r over documents where both values are
defined. Every correlation is recomputed leaving out each document in turn, and a
document whose removal reverses the sign of the full-sample correlation is named. Every
p-value is diagnostic only and is named so: a handful of yearly statements, which are
not independent of each other.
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

from nrbnlp import plotstyle as ps  # noqa: E402
from nrbnlp.figures import point_labels, reserve_top  # noqa: E402
from nrbnlp.registry import (  # noqa: E402
    DIRECTIONS,
    RATE_STATUSES,
    RATE_TYPES,
    unavailable_statements,
    undefined_columns,
)
from nrbnlp.stance import VERSIONS, version_of, versioned  # noqa: E402
from nrbnlp.stance_oos import MEASURES, MIN_DOCUMENTS, SECONDARY  # noqa: E402

OVERALL = "all_documents"
PRIMARY, EXPLORATORY = "primary (H1)", "exploratory, not a test of H1"
TARGETS = {"policy_rate": PRIMARY, "next_rate_change_bp": EXPLORATORY}


def registry_facts(
    registry: Iterable[Mapping[str, str | None]], doc_ids: Sequence[str]
) -> tuple[pd.DataFrame, list[str]]:
    """Every registry row in fiscal-year order with its rate facts, era and next change.

    Each row has doc_id, fy_bs, policy_rate, rate_type, rate_change_bp, rate_direction,
    rate_status, era, next_rate_change_bp and next_crosses_rate_type. Problems are listed
    for the documents in doc_ids (rate facts) and for the statement after each of them
    (its rate_change_bp and rate_type) unless that statement is unavailable; a blank or
    invalid cell is reported, never filled. A cell the row's rate_status leaves undefined
    is not needed and is NaN; entered anyway, it is a problem. An unavailable statement
    has no era.
    """
    rows = sorted(registry, key=lambda row: row["fy_bs"] or "")
    unavailable = unavailable_statements(rows)
    table, problems = [], []
    position = {row["doc_id"]: i for i, row in enumerate(rows)}
    needed: dict[int, set[str]] = {}
    for doc_id in doc_ids:
        if doc_id not in position:
            problems.append(f"{doc_id}: not in the registry")
            continue
        i = position[doc_id]
        needed.setdefault(i, set()).update(
            ("policy_rate", "rate_type", "rate_change_bp", "rate_direction")
        )
        if i + 1 < len(rows) and rows[i + 1]["doc_id"] not in unavailable:
            needed.setdefault(i + 1, set()).update(("rate_type", "rate_change_bp"))
    for i, row in enumerate(rows):
        cells = {key: (row.get(key) or "").strip() for key in row}
        status = cells.get("rate_status", "")
        undefined = undefined_columns(status)
        facts = {
            "doc_id": cells["doc_id"],
            "fy_bs": cells["fy_bs"],
            "policy_rate": _number(cells.get("policy_rate", "")),
            "rate_type": cells.get("rate_type", ""),
            "rate_change_bp": _number(cells.get("rate_change_bp", "")),
            "rate_direction": cells.get("rate_direction", ""),
            "rate_status": status,
        }
        if i in needed and status and status not in RATE_STATUSES:
            allowed = ", ".join(RATE_STATUSES)
            problems.append(f"{facts['doc_id']}: rate_status {status!r} is not one of {allowed}")
        for column in sorted(needed.get(i, ())):
            if column in undefined:
                if cells.get(column, ""):
                    problems.append(
                        f"{facts['doc_id']}: {column} is entered, but rate_status {status} "
                        "leaves it undefined"
                    )
                continue
            problem = _problem(column, cells.get(column, ""))
            if problem:
                problems.append(f"{facts['doc_id']}: {problem}")
        for column in undefined:
            facts[column] = math.nan if column != "rate_direction" else ""
        table.append(facts)
    frame = pd.DataFrame(
        table,
        columns=[
            "doc_id", "fy_bs", "policy_rate", "rate_type", "rate_change_bp", "rate_direction",
            "rate_status",
        ],
    )  # fmt: skip
    # An unavailable statement is in no era and does not end one.
    kept = ~frame["doc_id"].isin(unavailable)
    frame["era"] = None
    frame.loc[kept, "era"] = eras(
        list(frame.loc[kept, "rate_type"]), list(frame.loc[kept, "fy_bs"])
    )
    following = frame["rate_type"].where(frame["rate_type"] != "").shift(-1)
    frame["next_rate_change_bp"] = frame["rate_change_bp"].shift(-1)
    frame["next_crosses_rate_type"] = following.notna() & (following != frame["rate_type"])
    return frame, problems


def _number(cell: str) -> float:
    try:
        value = float(cell)
    except ValueError:
        return math.nan
    return value if math.isfinite(value) else math.nan


def _problem(column: str, cell: str) -> str | None:
    if not cell:
        return f"{column} is blank"
    if column in ("policy_rate", "rate_change_bp") and math.isnan(_number(cell)):
        return f"{column} {cell!r} is not a number"
    allowed = {"rate_type": RATE_TYPES, "rate_direction": DIRECTIONS}.get(column)
    if allowed and cell not in allowed:
        return f"{column} {cell!r} is not one of {', '.join(allowed)}"
    return None


def eras(rate_types: Sequence[str], fiscal_years: Sequence[str]) -> list[str | None]:
    """Each row's era: its rate_type and the first and last fiscal year of its run."""
    labels: list[str | None] = [None] * len(rate_types)
    start = 0
    types, years = list(rate_types), list(fiscal_years)
    for i in range(1, len(types) + 1):
        if i == len(types) or types[i] != types[start]:
            if types[start]:
                label = f"{types[start]} {years[start]} to {years[i - 1]}"
                labels[start:i] = [label] * (i - start)
            start = i
    return labels


def rate_type_changes(frame: pd.DataFrame) -> list[tuple[str, str, str, str]]:
    """(fy before, fy after, rate_type before, rate_type after) at every change of type.

    Compares consecutive statements that have an era, so an unavailable statement between
    two others never hides a change.
    """
    changes = []
    typed = frame[frame["era"].notna()]
    for before, after in zip(typed.itertuples(), typed.iloc[1:].itertuples(), strict=False):
        if before.rate_type != after.rate_type:
            changes.append((before.fy_bs, after.fy_bs, before.rate_type, after.rate_type))
    return changes


def correlate(x: Sequence[float], y: Sequence[float]) -> dict[str, Any]:
    """n, Spearman's rho and Pearson's r with their diagnostic p-values, over finite pairs."""
    pairs = [(a, b) for a, b in zip(x, y, strict=True) if math.isfinite(a) and math.isfinite(b)]
    row: dict[str, Any] = {
        "n": len(pairs),
        "spearman_rho": math.nan,
        "spearman_p_diagnostic": math.nan,
        "pearson_r": math.nan,
        "pearson_p_diagnostic": math.nan,
        "note": "",
    }
    if len(pairs) < MIN_DOCUMENTS:
        row["note"] = f"fewer than {MIN_DOCUMENTS} documents with both values"
        return row
    xs, ys = (np.array(column, dtype=float) for column in zip(*pairs, strict=True))
    if np.ptp(xs) == 0 or np.ptp(ys) == 0:
        row["note"] = "one of the two is the same in every document"
        return row
    rho, rho_p = stats.spearmanr(xs, ys)
    r, r_p = stats.pearsonr(xs, ys)
    row.update(
        spearman_rho=float(rho),
        spearman_p_diagnostic=float(rho_p),
        pearson_r=float(r),
        pearson_p_diagnostic=float(r_p),
    )
    return row


def _flips(full: float, dropped: float) -> bool:
    return (
        math.isfinite(full)
        and math.isfinite(dropped)
        and full != 0
        and dropped != 0
        and math.copysign(1, full) != math.copysign(1, dropped)
    )


def leave_one_out(
    doc_ids: Sequence[str], x: Sequence[float], y: Sequence[float]
) -> list[dict[str, Any]]:
    """Each correlation without one document, for every document with both values."""
    full = correlate(x, y)
    rows = []
    for i, doc_id in enumerate(doc_ids):
        if not (math.isfinite(x[i]) and math.isfinite(y[i])):
            continue
        rest = correlate([*x[:i], *x[i + 1 :]], [*y[:i], *y[i + 1 :]])
        rows.append(
            {
                "dropped": doc_id,
                "n": rest["n"],
                "spearman_rho": rest["spearman_rho"],
                "pearson_r": rest["pearson_r"],
                "spearman_sign_flip": _flips(full["spearman_rho"], rest["spearman_rho"]),
                "pearson_sign_flip": _flips(full["pearson_r"], rest["pearson_r"]),
            }
        )
    return rows


def _groups(documents: pd.DataFrame, target: str) -> list[tuple[str, pd.DataFrame]]:
    """The overall group and each era; an era's next change never crosses a rate_type."""
    groups = [(OVERALL, documents)]
    for era in dict.fromkeys(documents["era"].dropna()):
        frame = documents[documents["era"] == era]
        if target == "next_rate_change_bp":
            frame = frame[~frame["next_crosses_rate_type"]]
        groups.append((era, frame))
    return groups


def _pooled(frame: pd.DataFrame, target: str) -> bool:
    crossing = target == "next_rate_change_bp" and bool(frame["next_crosses_rate_type"].any())
    return frame["rate_type"].nunique() > 1 or crossing


def associations(documents: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Every association and every leave-one-out correlation.

    documents has one row per scored document: doc_id, fy_bs, rate_type, era,
    policy_rate, next_rate_change_bp, next_crosses_rate_type and each of MEASURES.
    """
    summary, details = [], []
    for target, analysis in TARGETS.items():
        for group, frame in _groups(documents, target):
            for measure in MEASURES:
                ids = list(frame["doc_id"])
                x, y = list(frame[target].astype(float)), list(frame[measure].astype(float))
                full = correlate(x, y)
                loo = leave_one_out(ids, x, y)
                keys = {
                    "analysis": analysis,
                    "target": target,
                    "group": group,
                    "pooled_rate_types": _pooled(frame, target),
                    "measure": measure,
                    "version": version_of(measure),
                    "secondary": measure in SECONDARY,
                }
                details += [{**keys, **row} for row in loo]
                loo_rho = [row["spearman_rho"] for row in loo if math.isfinite(row["spearman_rho"])]
                loo_r = [row["pearson_r"] for row in loo if math.isfinite(row["pearson_r"])]
                summary.append(
                    {
                        **keys,
                        **{k: v for k, v in full.items() if k != "note"},
                        "loo_spearman_min": min(loo_rho, default=math.nan),
                        "loo_spearman_max": max(loo_rho, default=math.nan),
                        "loo_pearson_min": min(loo_r, default=math.nan),
                        "loo_pearson_max": max(loo_r, default=math.nan),
                        "spearman_sign_flipped_by": ";".join(
                            row["dropped"] for row in loo if row["spearman_sign_flip"]
                        ),
                        "pearson_sign_flipped_by": ";".join(
                            row["dropped"] for row in loo if row["pearson_sign_flip"]
                        ),
                        "note": full["note"],
                    }
                )
    return pd.DataFrame(summary), pd.DataFrame(details)


def direction_means(documents: pd.DataFrame) -> pd.DataFrame:
    """Mean and standard deviation of each measure for hike, cut and hold statements."""
    rows = []
    for group, frame in _groups(documents, "policy_rate"):
        for direction in DIRECTIONS:
            chosen = frame[frame["rate_direction"] == direction]
            for measure in MEASURES:
                values = chosen[measure].astype(float).dropna()
                rows.append(
                    {
                        "analysis": EXPLORATORY,
                        "group": group,
                        "pooled_rate_types": frame["rate_type"].nunique() > 1,
                        "rate_direction": direction,
                        "measure": measure,
                        "version": version_of(measure),
                        "secondary": measure in SECONDARY,
                        "n": len(values),
                        "mean": float(values.mean()) if len(values) else math.nan,
                        "sd": float(values.std(ddof=1)) if len(values) > 1 else math.nan,
                        "doc_ids": ";".join(chosen.loc[values.index, "doc_id"]),
                    }
                )
    return pd.DataFrame(rows)


def _cell(value: float, digits: int = 3) -> str:
    return f"{value:.{digits}f}" if math.isfinite(value) else "n/a"


def _p(value: float) -> str:
    return "< 0.001" if math.isfinite(value) and value < 0.001 else _cell(value)


def summary_markdown(
    table: pd.DataFrame, means: pd.DataFrame, context: Sequence[str], figure: str
) -> str:
    """A short Markdown summary of associations() and direction_means() output."""
    lines = ["# H1: stance and the policy rate", ""]
    lines += [f"- {line}" for line in context]
    lines += [
        "- **Every p-value below is diagnostic only**, not a test: the samples are a "
        "handful of yearly statements, which are not independent of each other.",
        "- Hawkish and dovish intensity are the measures; net stance is secondary (S9).",
        "- Groups marked **pooled** mix bank_rate and repo_rate, two different instruments.",
        "- *Flipped by* names each document whose removal reverses the correlation's sign.",
        f"- Figure: `{figure}`.",
    ]
    for target in TARGETS:
        title = {
            "policy_rate": "Primary (H1): stance and the policy rate level",
            "next_rate_change_bp": "Exploratory, not a test of H1: stance and the next "
            "statement's rate change",
        }[target]
        lines += [
            "",
            f"## {title}",
            "",
            "| group | measure | n | Spearman rho | p (diagnostic) | leave-one-out rho "
            "| flipped by | Pearson r | p (diagnostic) | leave-one-out r | flipped by | note |",
            "|---|---|---|---|---|---|---|---|---|---|---|---|",
        ]
        for row in table[table["target"] == target].itertuples():
            pooled = " **pooled**" if row.pooled_rate_types else ""
            lines.append(
                f"| {row.group}{pooled} | {row.measure} | {row.n} "
                f"| {_cell(row.spearman_rho)} | {_p(row.spearman_p_diagnostic)} "
                f"| {_cell(row.loo_spearman_min)} to {_cell(row.loo_spearman_max)} "
                f"| {row.spearman_sign_flipped_by or 'none'} "
                f"| {_cell(row.pearson_r)} | {_p(row.pearson_p_diagnostic)} "
                f"| {_cell(row.loo_pearson_min)} to {_cell(row.loo_pearson_max)} "
                f"| {row.pearson_sign_flipped_by or 'none'} | {row.note} |"
            )
    lines += [
        "",
        "## Exploratory, not a test of H1: mean stance by rate decision",
        "",
        "| group | rate_direction | measure | n | mean | sd |",
        "|---|---|---|---|---|---|",
    ]
    for row in means.itertuples():
        pooled = " **pooled**" if row.pooled_rate_types else ""
        lines.append(
            f"| {row.group}{pooled} | {row.rate_direction} | {row.measure} | {row.n} "
            f"| {_cell(row.mean)} | {_cell(row.sd)} |"
        )
    return "\n".join(lines) + "\n"


# The lexicon split whose statements are held out (AGENTS.md section 6).
HELD_OUT = "lexicon_test"
INTENSITY_LABEL = "Per 100 prose segments"


def _series(
    axis: Any,
    values: Sequence[float],
    colour: str,
    rate_types: Sequence[str],
    held_out: Sequence[bool],
    dashed: bool = False,
) -> None:
    """A line by position through values, broken at NaN, and a marker on each value.

    The marker's shape is the statement's rate era and a hollow one a held-out statement.
    A dashed series (the excluding-rate-terms version) has every marker hollow.
    """
    xs = range(len(values))
    axis.plot(xs, values, color=colour, linewidth=ps.LINE, zorder=2,
              linestyle=ps.DASHED if dashed else "-", solid_capstyle="round")  # fmt: skip
    for x, y, rate_type, held in zip(xs, values, rate_types, held_out, strict=True):
        if math.isfinite(y):
            axis.plot([x], [y], linestyle="none", zorder=3,
                      **ps.marker(colour, rate_type, held or dashed))  # fmt: skip


def plot_timeline(
    facts: pd.DataFrame, documents: pd.DataFrame, gregorian: Mapping[str, str], path: Path
) -> None:
    """timeline_figure, saved to path."""
    figure = timeline_figure(facts, documents, gregorian)
    ps.save(figure, path)
    plt.close(figure)


def timeline_figure(
    facts: pd.DataFrame, documents: pd.DataFrame, gregorian: Mapping[str, str]
) -> plt.Figure:
    """Policy rate, hawkish and dovish intensity and net stance over fiscal years.

    Four panels share the time axis, one y-scale each; the two intensities share theirs.
    Panels (b) to (d) overlay both stance versions (S12): all terms in the measure's
    colour, excluding rate terms in its lighter tint, dashed, with hollow markers. Net
    stance is violet and the policy rate, context, secondary ink. The marker's shape is the rate era
    and a hollow marker a held-out statement. A thin divider marks each change of
    rate_type, with the eras named over the rate panel's data, and the rate line breaks
    there, so a bank rate is never joined to a repo rate. Missing statements are gaps.
    gregorian maps each fy_bs to its Gregorian fiscal year, for the ticks.
    """
    fys = list(facts["fy_bs"])
    rate_types = list(facts["rate_type"])
    scored = documents.set_index("fy_bs")
    held = [scored["split"].get(fy) == HELD_OUT for fy in fys]
    figure, grid = ps.figure(7.6, rows=4, sharex=True, height_ratios=[0.8, 1, 1, 0.8])
    axes = list(grid[:, 0])
    axes[2].sharey(axes[1])
    for axis in axes:
        ps.style_axis(axis)
    for era in dict.fromkeys(facts["era"].dropna()):
        # Only this era's rates, so the line breaks at a change of rate_type and over an
        # unavailable statement.
        rates = facts["policy_rate"].where(facts["era"] == era)
        _series(axes[0], list(rates), ps.RATE, rate_types, held)
    panels = (("hawkish_intensity", ps.HAWKISH), ("dovish_intensity", ps.DOVISH),
              ("net_stance", ps.NET))  # fmt: skip
    for axis, (measure, colour) in zip(axes[1:], panels, strict=True):
        # The excluding version first, so that the all-terms marks lie on top of it.
        for version in reversed(VERSIONS):
            tint, excluding = ps.version_style(colour, version)
            values = [scored[versioned(measure, version)].get(fy, math.nan) for fy in fys]
            _series(axis, values, tint, rate_types, held, dashed=excluding)
    ps.panel_title(axes[0], "a", "Policy rate")
    axes[0].set_ylabel("Percent")
    ps.panel_title(axes[1], "b", ps.MEASURE_NAMES["hawkish_intensity"])
    ps.panel_title(axes[2], "c", ps.MEASURE_NAMES["dovish_intensity"])
    for axis in axes[1:3]:
        axis.set_ylabel(INTENSITY_LABEL)
    ps.panel_title(axes[3], "d", f"{ps.MEASURE_NAMES['net_stance']} (secondary measure)")
    axes[3].set_ylabel("Hit balance")
    axes[3].axhline(0, color=ps.AXIS, linewidth=0.8, zorder=1)
    axes[3].set_ylim(-1.15, 1.15)
    axes[3].set_yticks([-1, 0, 1])
    changes = rate_type_changes(facts)
    x = {fy: i for i, fy in enumerate(fys)}
    for before, after, _, _ in changes:
        for axis in axes:
            axis.axvline((x[before] + x[after]) / 2, color=ps.AXIS, linewidth=0.8, zorder=1)
    ps.year_axis(axes[3], [(gregorian.get(fy, fy), fy) for fy in fys])
    axes[3].set_xlabel(ps.YEAR_LABEL)
    figure.align_ylabels(axes)
    keys = [*ps.version_keys(), *ps.era_keys(rate_types, any(held))]
    ps.legend_above(figure, keys, columns=3)

    # Each change has the era names on either side, in a band above the data.
    if changes:
        reserve_top(figure, axes[0], ps.TOP_BAND)
    for before, after, old, new in changes:
        boundary = (x[before] + x[after]) / 2
        for name, offset, align in ((old, -4, "right"), (new, 4, "left")):
            axes[0].annotate(ps.ERA_NAMES.get(name, name), (boundary, 1),
                             xycoords=("data", "axes fraction"), xytext=(offset, -2),
                             textcoords="offset points", ha=align, va="top",
                             color=ps.SECONDARY, fontsize=ps.TICK_SIZE)  # fmt: skip
    return figure


def _extremes(frame: pd.DataFrame, column: str) -> list[int]:
    """The rows holding the largest and the smallest value of column, unless tied."""
    values = frame[column].astype(float)
    chosen = []
    for target in (values.max(), values.min()):
        rows = list(frame.index[values == target])
        if len(rows) == 1 and rows[0] not in chosen:
            chosen.append(rows[0])
    return chosen


def plot_scatter(
    documents: pd.DataFrame, table: pd.DataFrame, gregorian: Mapping[str, str], path: Path
) -> None:
    """scatter_figure, saved to path."""
    figure = scatter_figure(documents, table, gregorian)
    ps.save(figure, path)
    plt.close(figure)


def scatter_figure(
    documents: pd.DataFrame, table: pd.DataFrame, gregorian: Mapping[str, str]
) -> plt.Figure:
    """Each intensity against the policy rate: rows hawkish and dovish, columns the versions.

    documents has one row per scored statement (fy_bs, split, rate_type, policy_rate and
    MEASURES); a statement with no fixed rate is left out. table is the associations()
    output, from which each panel shows the pooled Spearman rho and n against the policy
    rate, so the figure states the numbers of the H1 table. The marker's shape is the
    rate era and a hollow marker a held-out statement; the excluding version takes the
    lighter tint of the measure's colour, with every marker hollow, so held-out
    statements are told apart in the all-terms column only. Only the statements with the
    largest and smallest
    intensity in a panel are named, by their Gregorian fiscal year.
    """
    shown = documents[documents["policy_rate"].astype(float).notna()]
    figure, grid = ps.figure(5.4, rows=2, columns=2, sharex=True, sharey="row")
    named = []
    for row, measure in enumerate(("hawkish_intensity", "dovish_intensity")):
        colour = ps.MEASURE_COLOURS[measure]
        for column, version in enumerate(VERSIONS):
            axis, name = grid[row, column], versioned(measure, version)
            ps.style_axis(axis)
            tint, excluding = ps.version_style(colour, version)
            for item in shown.itertuples():
                hollow = excluding or item.split == HELD_OUT
                style = ps.scatter_marker(tint, item.rate_type, hollow)
                axis.scatter(item.policy_rate, getattr(item, name), zorder=3, **style)
            short = ps.MEASURE_NAMES[measure].split()[0]
            ps.panel_title(
                axis, "abcd"[2 * row + column], f"{short}, {ps.VERSION_NAMES[version].lower()}"
            )
            match = table[(table["target"] == "policy_rate") & (table["group"] == OVERALL)
                          & (table["measure"] == name)]  # fmt: skip
            note = ""
            if len(match):
                rho, n = float(match["spearman_rho"].iloc[0]), int(match["n"].iloc[0])
                note = ps.rho_note(rho, n)
            labels = [(shown.loc[i, "policy_rate"], shown.loc[i, name],
                       gregorian.get(shown.loc[i, "fy_bs"], shown.loc[i, "fy_bs"]))
                      for i in _extremes(shown, name)]  # fmt: skip
            named.append((axis, note, labels))
        grid[row, 0].set_ylabel(INTENSITY_LABEL)
    for axis in grid[1]:
        axis.set_xlabel("Policy rate (percent)")
    ps.legend_above(figure, ps.era_keys(list(shown["rate_type"]),
                                        bool((shown["split"] == HELD_OUT).any())))  # fmt: skip
    for axis, _, _ in named[::2]:
        reserve_top(figure, axis, ps.TOP_BAND)
    for axis, note, labels in named:
        axis.annotate(note, (0, 1), xycoords="axes fraction", xytext=(2, -2),
                      textcoords="offset points", ha="left", va="top", color=ps.SECONDARY,
                      fontsize=ps.TICK_SIZE)  # fmt: skip
        point_labels(figure, axis, labels, color=ps.SECONDARY, fontsize=ps.TICK_SIZE)
    return figure

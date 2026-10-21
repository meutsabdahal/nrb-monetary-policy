"""Final thesis figures and tables, built only from the outputs the analysis scripts wrote.

Nothing here scores a document or fits anything: every number comes from a CSV written
by an earlier script. Figures are saved as PNG at 300 dpi; tables as CSV and as a
LaTeX booktabs tabular.
"""

import math
import re
from collections.abc import Callable, Sequence
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from nrbnlp import plotstyle as ps  # noqa: E402
from nrbnlp.sensitivity import largest_drops  # noqa: E402
from nrbnlp.stance import VERSIONS, unversioned, version_of  # noqa: E402

FORMATS = ("png",)
_LATEX_SPECIAL = {
    "\\": r"\textbackslash{}",
    "&": r"\&",
    "%": r"\%",
    "$": r"\$",
    "#": r"\#",
    "_": r"\_",
    "{": r"\{",
    "}": r"\}",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
}


def latex_escape(text: str) -> str:
    return "".join(_LATEX_SPECIAL.get(char, char) for char in str(text))


def _latex_cell(value: object, digits: int) -> str:
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, float):
        return f"{value:.{digits}f}" if math.isfinite(value) else "--"
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "--"
    return latex_escape(value)


def latex_table(frame: pd.DataFrame, caption: str, label: str, digits: int = 3) -> str:
    """A booktabs table: escaped headers and cells, numbers to digits places."""
    columns = "l" * len(frame.columns)
    lines = [
        r"\begin{table}[htbp]",
        r"\centering",
        rf"\caption{{{latex_escape(caption)}}}",
        rf"\label{{{label}}}",
        rf"\begin{{tabular}}{{{columns}}}",
        r"\toprule",
        " & ".join(latex_escape(c) for c in frame.columns) + r" \\",
        r"\midrule",
    ]
    for row in frame.itertuples(index=False):
        cells = [_latex_cell(v if not pd.isna(v) else None, digits) for v in row]
        lines.append(" & ".join(cells) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    return "\n".join(lines) + "\n"


def read_report(path: Path) -> pd.DataFrame:
    """An earlier script's CSV, every float read back exactly as written.

    pandas' default parser can change a float's last digit; a table copied from a report
    must hold the report's values, so floats are parsed round trip.
    """
    return pd.read_csv(path, float_precision="round_trip")


def write_table(frame: pd.DataFrame, stem: str, caption: str, folder: Path) -> list[Path]:
    """frame as folder/stem.csv and folder/stem.tex; returns both paths."""
    folder.mkdir(parents=True, exist_ok=True)
    csv, tex = folder / f"{stem}.csv", folder / f"{stem}.tex"
    frame.to_csv(csv, index=False, lineterminator="\n")
    tex.write_text(latex_table(frame, caption, f"tab:{stem}"), encoding="utf-8")
    return [csv, tex]


def save_figure(plot: Callable[[Path], None], stem: str, folder: Path) -> list[Path]:
    """Run plot(path) once per format; returns the paths written."""
    paths = [folder / f"{stem}.{extension}" for extension in FORMATS]
    for path in paths:
        plot(path)
    return paths


def robustness_table(sensitivity: pd.DataFrame, top_drops: int, version: str) -> pd.DataFrame:
    """The sensitivity summary for one stance version (S12): rho per group and measure.

    Rows are the frozen lexicon, the document scope when the table has it (the step 4.2
    check, kind scope), every window variant and the top_drops drops with the largest
    change, as scripts/14_sensitivity.py ranks them over both versions. Each
    group and measure has a rho column and a change column, the measure named without
    its version suffix so that both versions share one layout; a group that mixes rate
    types is named with "(pooled)".
    """
    pooled = set(sensitivity.loc[sensitivity["pooled_rate_types"].astype(bool), "group"])
    chosen = robustness_variants(sensitivity, top_drops)
    versions = [version_of(measure) for measure in sensitivity["measure"]]
    sensitivity = sensitivity[[v == version for v in versions]]
    rows = []
    for label in chosen:
        mine = sensitivity[sensitivity["label"] == label]
        row: dict[str, object] = {"variant": label}
        for item in mine.itertuples():
            group = f"{item.group} (pooled)" if item.group in pooled else item.group
            key = f"{group}: {unversioned(item.measure)}"
            row[f"{key} rho"] = item.spearman_rho
            row[f"{key} change"] = item.spearman_change
        rows.append(row)
    return pd.DataFrame(rows)


def robustness_variants(sensitivity: pd.DataFrame, top_drops: int) -> list[str]:
    """The variants the robustness table and figure show, in order.

    The frozen lexicon, the document scope when the table has it (kind scope), every
    window variant, and the top_drops drops with the largest change (largest_drops).
    """
    chosen = []
    for kind in ("baseline", "scope", "window"):
        chosen += list(dict.fromkeys(sensitivity.loc[sensitivity["kind"] == kind, "label"]))
    return chosen + largest_drops(sensitivity, top_drops)


def variant_name(label: str) -> str:
    """A variant's label in plain words: "without increase (direction)" is Without "increase"."""
    match = re.fullmatch(r"without (.+) \((?:direction|one_way|two_way)\)", label)
    if match:
        return f"Without “{match[1]}”"
    return label[:1].upper() + label[1:]


def group_name(group: str) -> str:
    """A sensitivity group in plain words: all statements, or its rate era."""
    if group == "all_documents":
        return "All statements"
    return ps.ERA_NAMES.get(group.split(" ", 1)[0], group)


def plot_robustness(sensitivity: pd.DataFrame, top_drops: int, path: Path) -> None:
    """robustness_figure, saved to path."""
    figure = robustness_figure(sensitivity, top_drops)
    ps.save(figure, path)
    plt.close(figure)


def robustness_figure(sensitivity: pd.DataFrame, top_drops: int) -> plt.Figure:
    """Spearman's rho with the policy rate under each lexicon variant, as a dot plot.

    One row per variant (robustness_variants), one panel per measure (rows) and group
    (columns: all statements, then each rate era), the x axis from -1 to 1 with a line
    at zero. Each row has two dots: all terms in the measure's colour (net stance
    violet), just above, and excluding rate terms, hollow in its lighter tint, just
    below. A rho that is undefined is left out.
    """
    variants = robustness_variants(sensitivity, top_drops)
    groups = list(dict.fromkeys(sensitivity["group"]))
    measures = list(ps.MEASURE_NAMES)
    figure, grid = ps.figure(7.2, rows=len(measures), columns=len(groups), sharex=True,
                             sharey=True)  # fmt: skip
    rows = {label: k for k, label in enumerate(variants)}
    offset = {VERSIONS[0]: -0.18, VERSIONS[1]: 0.18}
    for r, measure in enumerate(measures):
        colour = ps.MEASURE_COLOURS[measure]
        for c, group in enumerate(groups):
            axis = grid[r, c]
            ps.style_axis(axis)
            axis.axvline(0, color=ps.NEUTRAL, linewidth=0.8, zorder=1)
            mine = sensitivity[(sensitivity["group"] == group)
                               & (sensitivity["measure"].map(unversioned) == measure)
                               & sensitivity["label"].isin(rows)]  # fmt: skip
            for item in mine.itertuples():
                if not math.isfinite(item.spearman_rho):
                    continue
                version = version_of(item.measure)
                tint, excluding = ps.version_style(colour, version)
                axis.scatter(item.spearman_rho, rows[item.label] + offset[version], zorder=3,
                             **ps.scatter_marker(tint, held_out=excluding,
                                                 size=ps.px(7)))  # fmt: skip
            short = ps.MEASURE_NAMES[measure].split()[0]
            ps.panel_title(axis, "abcdefghijklmnop"[r * len(groups) + c],
                           f"{short}\n{group_name(group)}")  # fmt: skip
    axis = grid[0, 0]
    axis.set_yticks(range(len(variants)), [variant_name(v) for v in variants])
    axis.set_ylim(len(variants) - 0.5, -0.5)
    axis.set_xlim(-1.05, 1.05)
    axis.set_xticks([-1, -0.5, 0, 0.5, 1], ["−1", "−0.5", "0", "0.5", "1"])
    for axis in grid[-1]:
        axis.set_xlabel("Spearman's ρ")
    keys = [ps.key(ps.VERSION_NAMES[VERSIONS[0]], **ps.marker(ps.SECONDARY, size=ps.px(7))),
            ps.key(ps.VERSION_NAMES[VERSIONS[1]],
                   **ps.marker(ps.LIGHTER[ps.SECONDARY], held_out=True,
                               size=ps.px(7)))]  # fmt: skip
    ps.legend_above(figure, keys)
    return figure


def selected(frame: pd.DataFrame, columns: Sequence[str]) -> pd.DataFrame:
    """frame with only the given columns, in that order, those that exist."""
    return frame[[c for c in columns if c in frame.columns]]

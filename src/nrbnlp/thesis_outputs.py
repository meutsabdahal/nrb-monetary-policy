"""Final thesis figures and tables, built only from the outputs the analysis scripts wrote.

Nothing here scores a document or fits anything: every number comes from a CSV written
by an earlier script. Figures are saved as PDF (TrueType fonts, so text stays
editable) and PNG; tables as CSV and as a LaTeX booktabs tabular.
"""

import math
from collections.abc import Callable, Sequence
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from nrbnlp.figures import save  # noqa: E402
from nrbnlp.h1 import INK, SURFACE  # noqa: E402
from nrbnlp.sensitivity import largest_drops  # noqa: E402
from nrbnlp.stance import unversioned, version_of  # noqa: E402

FORMATS = ("pdf", "png")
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
    plt.rcParams["pdf.fonttype"] = 42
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
    chosen = list(dict.fromkeys(sensitivity.loc[sensitivity["kind"] == "baseline", "label"]))
    chosen += list(dict.fromkeys(sensitivity.loc[sensitivity["kind"] == "scope", "label"]))
    chosen += list(dict.fromkeys(sensitivity.loc[sensitivity["kind"] == "window", "label"]))
    chosen += largest_drops(sensitivity, top_drops)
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


def robustness_display(table: pd.DataFrame) -> pd.DataFrame:
    """robustness_table as text for a figure: one "rho (change)" cell per group and measure.

    Headers are three lines: the group's first word (its rate type), the rest of the
    group (its years, or "(pooled)"), and the measure without "_intensity".
    """
    shown = pd.DataFrame({"variant": table["variant"]})
    for column in table.columns:
        if not column.endswith(" rho"):
            continue
        key = column[: -len(" rho")]
        group, measure = key.rsplit(": ", 1)
        first, _, rest = group.partition(" ")
        header = f"{first}\n{rest}\n{measure.replace('_intensity', '')}"
        cells = []
        for rho, change in zip(table[column], table[f"{key} change"], strict=True):
            if not math.isfinite(rho):
                cells.append("n/a")
            elif math.isfinite(change) and change != 0:
                cells.append(f"{rho:.3f} ({change:+.3f})")
            else:
                cells.append(f"{rho:.3f}")
        shown[header] = cells
    return shown


def plot_table(frame: pd.DataFrame, title: str, path: Path, first_width: float = 2.6) -> None:
    """table_figure, saved to path."""
    figure = table_figure(frame, title, first_width)
    save(figure, path, dpi=200, facecolor=SURFACE, bbox_inches="tight")
    plt.close(figure)


def table_figure(frame: pd.DataFrame, title: str, first_width: float = 2.6) -> plt.Figure:
    """A text table drawn as a figure; the first column is first_width times wider."""
    plt.rcParams.update({"font.family": "sans-serif", "font.size": 7})
    columns = len(frame.columns)
    width = 1.35 * (columns - 1 + first_width)
    figure, axis = plt.subplots(figsize=(width, 0.32 * (len(frame) + 2) + 0.4), facecolor=SURFACE)
    axis.axis("off")
    axis.set_title(title, loc="left", color=INK, fontsize=9)
    table = axis.table(
        cellText=frame.astype(str).values,
        colLabels=list(frame.columns),
        cellLoc="left",
        colLoc="left",
        bbox=[0, 0, 1, 1],
    )
    table.auto_set_font_size(False)
    table.set_fontsize(7)
    unit = 1 / (columns - 1 + first_width)
    for (row, column), cell in table.get_celld().items():
        cell.set_width(unit * (first_width if column == 0 else 1))
        cell.set_edgecolor("#e1e0d9")
        cell.get_text().set_color(INK)
        if row == 0:
            cell.set_height(cell.get_height() * 2.2)
            cell.get_text().set_weight("bold")
    figure.tight_layout()
    return figure


def selected(frame: pd.DataFrame, columns: Sequence[str]) -> pd.DataFrame:
    """frame with only the given columns, in that order, those that exist."""
    return frame[[c for c in columns if c in frame.columns]]

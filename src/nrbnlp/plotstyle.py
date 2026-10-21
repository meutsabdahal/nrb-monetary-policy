"""The thesis figure style, used by every figure: size, type, chrome, colour roles, marks.

Presentation only. Nothing here reads, changes or computes a plotted number.

- Size: thesis text width (WIDTH inches), height set per figure; 9 pt DejaVu Sans with
  8 pt ticks on a white background.
- Chrome: hairline horizontal gridlines, no vertical grid, no top or right spine.
- Marks: lines 2 px, markers 8 px with a white ring (px are CSS pixels, 0.75 pt).
- Fixed colour roles in every figure: hawkish blue, dovish orange, net stance violet,
  LM uncertainty green, shock statements red, the policy rate secondary ink (context),
  trends gray. The rate era is the marker's shape and a held-out statement a hollow
  marker. The excluding-rate-terms version is always the lighter tint of its series'
  colour (LIGHTER), with a dashed line and hollow markers (VERSION_STYLE), never a new
  colour.
- Labels: Gregorian fiscal years as the primary ticks, Bikram Sambat as a second line.
- Export: PNG at DPI.

The blue, orange and gray lighter steps were checked with the dataviz validator
(validate_palette.js --ordinal against white). The violet step and the 2026-10-21
roles (violet, green, red) were set by the user and not run through it.
"""

from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.figure import Figure  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

from nrbnlp.figures import save as _save  # noqa: E402

WIDTH = 6.3  # inches, the thesis text width
DPI = 300
FONT = "DejaVu Sans"
FONT_SIZE, TICK_SIZE = 9, 8

SURFACE, INK, SECONDARY = "#ffffff", "#0b0b0b", "#52514e"
GRID, AXIS = "#e1e0d9", "#c3c2b7"
HAWKISH, DOVISH, NET = "#2a78d6", "#eb6834", "#6250d6"
UNCERTAINTY, SHOCK = "#199e70", "#e34948"
NEUTRAL = "#898781"
TREND = NEUTRAL
# The policy rate is context, in secondary ink.
RATE = SECONDARY
# The lighter tint of each series colour, for the excluding-rate-terms version; the
# gray one is for legend keys that stand for either version.
LIGHTER = {HAWKISH: "#86b6ef", DOVISH: "#f39d79", NET: "#a99fe9", SECONDARY: "#a3a29b"}
DASHED = (0, (3, 2))


def px(pixels: float) -> float:
    """CSS pixels in points."""
    return pixels * 0.75


LINE = px(2)
MARKER = px(8)
RING = px(1.5)
HAIRLINE = 0.5
# Room, in points, above a panel's data for a line of text: era or shock names, or rho
# and n over a scatter.
TOP_BAND = 14

ERA_MARKERS = {"bank_rate": "o", "repo_rate": "s"}
# A square looks larger than a circle of the same size; this evens them out.
_SHAPE_SCALE = {"o": 1.0, "s": 0.88}
ERA_NAMES = {"bank_rate": "Bank-rate era", "repo_rate": "Repo-rate era"}
SHOCK_NAMES = {"earthquake_2015": "2015 earthquake", "covid_2020_21": "COVID-19"}
VERSION_NAMES = {"all_terms": "All terms", "excluding_rate_terms": "Excluding rate terms"}


def version_style(colour: str, version: str) -> tuple[str, bool]:
    """A series' colour and whether it is the excluding version, drawn lighter, dashed
    and with hollow markers."""
    excluding = version != "all_terms"
    return (LIGHTER[colour] if excluding else colour), excluding


MEASURE_NAMES = {
    "hawkish_intensity": "Hawkish intensity",
    "dovish_intensity": "Dovish intensity",
    "net_stance": "Net stance",
}
MEASURE_COLOURS = {"hawkish_intensity": HAWKISH, "dovish_intensity": DOVISH, "net_stance": NET}


def number(value: float, digits: int = 2) -> str:
    """A number for figure text, with a true minus sign as on the axes."""
    return f"{value:.{digits}f}".replace("-", "−")


def rho_note(rho: float, n: int) -> str:
    """Spearman's rho and n for a panel corner."""
    return f"ρ = {number(rho)}, n = {n}" if rho == rho else f"ρ n/a, n = {n}"


def apply() -> None:
    """Set matplotlib's defaults to the thesis style."""
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": [FONT],
            "font.size": FONT_SIZE,
            "axes.titlesize": FONT_SIZE,
            "axes.labelsize": FONT_SIZE,
            "xtick.labelsize": TICK_SIZE,
            "ytick.labelsize": TICK_SIZE,
            "legend.fontsize": TICK_SIZE,
            "text.color": INK,
            "axes.labelcolor": INK,
            "axes.titlecolor": INK,
            "axes.edgecolor": AXIS,
            "axes.linewidth": 0.8,
            "axes.facecolor": SURFACE,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": False,
            "xtick.color": AXIS,
            "ytick.color": AXIS,
            "xtick.labelcolor": SECONDARY,
            "ytick.labelcolor": SECONDARY,
            "figure.facecolor": SURFACE,
            "savefig.facecolor": SURFACE,
            "legend.frameon": False,
            "lines.linewidth": LINE,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
        }
    )


def figure(height: float, rows: int = 1, columns: int = 1, **options: Any) -> tuple[Figure, Any]:
    """A WIDTH-wide figure of the given height in inches, with constrained layout."""
    apply()
    return plt.subplots(
        rows, columns, figsize=(WIDTH, height), layout="constrained", squeeze=False, **options
    )


def style_axis(axis: Any, grid: str = "y") -> None:
    """Hairline gridlines along grid ("y", "x" or "none"), drawn under the data."""
    axis.set_facecolor(SURFACE)
    if grid != "none":
        axis.grid(axis=grid, color=GRID, linewidth=HAIRLINE)
    axis.set_axisbelow(True)
    axis.tick_params(width=0.8, length=3)


def panel_title(axis: Any, letter: str, text: str, **options: Any) -> None:
    """A short left-aligned panel title, "(a) Text"."""
    axis.set_title(f"({letter}) {text}", loc="left", fontsize=FONT_SIZE, color=INK, **options)


def year_axis(axis: Any, years: Sequence[tuple[str, str]], every: int = 2) -> None:
    """Fiscal years on axis's x: a minor tick for each, every-th labelled.

    years are (Gregorian, Bikram Sambat) labels by position. A label is the Gregorian
    year over the Bikram Sambat one, flat; every second year is labelled so that the two
    lines fit.
    """
    axis.set_xticks(range(len(years)), minor=True)
    shown = list(range(0, len(years), every))
    axis.set_xticks(shown, [f"{years[i][0]}\n{years[i][1]}" for i in shown])
    axis.tick_params(axis="x", which="minor", length=2, width=0.6)
    axis.set_xlim(-0.6, len(years) - 0.4)


YEAR_LABEL = "Fiscal year (Gregorian, with Bikram Sambat below)"
CALENDAR_COLUMNS = ["doc_id", "fy_bs", "fy_gregorian", "rate_type"]


def calendar(registry: Iterable[Mapping[str, str | None]]) -> pd.DataFrame:
    """Every registry statement's CALENDAR_COLUMNS, in fiscal-year order."""
    rows = [{key: (row.get(key) or "").strip() for key in CALENDAR_COLUMNS} for row in registry]
    return pd.DataFrame(rows, columns=CALENDAR_COLUMNS).sort_values("fy_bs", ignore_index=True)


def gregorian(registry: Iterable[Mapping[str, str | None]]) -> dict[str, str]:
    """Each fy_bs's Gregorian fiscal year, from the registry."""
    frame = calendar(registry)
    return dict(zip(frame["fy_bs"], frame["fy_gregorian"], strict=True))


def marker(
    colour: str, rate_type: str | None = None, held_out: bool = False, size: float = MARKER
) -> dict[str, Any]:
    """Line2D marker options: shape by era, hollow when held out, white ring otherwise."""
    shape = ERA_MARKERS.get(rate_type or "", "o")
    return {
        "marker": shape,
        "markersize": size * _SHAPE_SCALE[shape],
        "markerfacecolor": SURFACE if held_out else colour,
        "markeredgecolor": colour if held_out else SURFACE,
        "markeredgewidth": px(1.5) if held_out else RING,
    }


def scatter_marker(
    colour: str, rate_type: str | None = None, held_out: bool = False, size: float = MARKER
) -> dict[str, Any]:
    """Axes.scatter options matching marker()."""
    options = marker(colour, rate_type, held_out, size)
    return {
        "marker": options["marker"],
        "s": options["markersize"] ** 2,
        "facecolors": options["markerfacecolor"],
        "edgecolors": options["markeredgecolor"],
        "linewidths": options["markeredgewidth"],
    }


def key(label: str, colour: str = SECONDARY, **options: Any) -> Line2D:
    """A legend entry: a marker or line sample with label."""
    style = {"linestyle": "none", "color": colour, **options}
    return Line2D([], [], label=label, **style)


def era_keys(rate_types: Sequence[str], held_out: bool = False) -> list[Line2D]:
    """Legend entries for each era's marker shape, and the hollow held-out marker."""
    keys = [
        key(ERA_NAMES[t], **marker(SECONDARY, t))
        for t in dict.fromkeys(rate_types)
        if t in ERA_NAMES
    ]
    if held_out:
        keys.append(key("Held-out statement", **marker(SECONDARY, held_out=True)))
    return keys


def legend_above(fig: Figure, handles: Sequence[Any], columns: int | None = None) -> Any:
    """One figure legend in a row above every panel."""
    return fig.legend(
        handles=list(handles),
        loc="outside upper left",
        ncols=columns or len(handles),
        frameon=False,
        handlelength=2.2,
        columnspacing=1.4,
        labelcolor=INK,
    )


def version_keys() -> list[Line2D]:
    """Legend entries for the two stance versions, in neutral ink."""
    return [
        key(VERSION_NAMES["all_terms"], SECONDARY, linestyle="-", linewidth=LINE,
            **marker(SECONDARY)),
        key(VERSION_NAMES["excluding_rate_terms"], LIGHTER[SECONDARY], linestyle=DASHED,
            linewidth=LINE, **marker(LIGHTER[SECONDARY], held_out=True)),
    ]  # fmt: skip


def save(fig: Figure, path: Path) -> None:
    """The figure at its own size, as a PNG at DPI."""
    _save(fig, path, dpi=DPI, facecolor=SURFACE)

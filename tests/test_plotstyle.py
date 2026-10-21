"""Tests for the thesis figure style: defaults, colour roles, markers, labels and export."""

import matplotlib.pyplot as plt
import pytest
from matplotlib.colors import to_hex

from nrbnlp import plotstyle as ps
from nrbnlp.registry import COLUMNS


def test_a_figure_is_the_text_width_in_the_thesis_type():
    figure, grid = ps.figure(3.0, rows=2, columns=2)
    assert tuple(figure.get_size_inches()) == (ps.WIDTH, 3.0) == (6.3, 3.0)
    assert grid.shape == (2, 2)
    assert plt.rcParams["font.sans-serif"][0] == "DejaVu Sans"
    assert plt.rcParams["font.size"] == 9 and plt.rcParams["xtick.labelsize"] == 8
    assert plt.rcParams["pdf.fonttype"] == 42
    assert not plt.rcParams["axes.spines.top"] and not plt.rcParams["axes.spines.right"]
    assert to_hex(plt.rcParams["axes.edgecolor"]) == ps.AXIS == "#c3c2b7"
    plt.close(figure)


def test_only_horizontal_hairline_gridlines():
    figure, grid = ps.figure(2.0)
    axis = grid[0, 0]
    ps.style_axis(axis)
    figure.canvas.draw()
    assert all(line.get_visible() for line in axis.yaxis.get_gridlines())
    assert not any(line.get_visible() for line in axis.xaxis.get_gridlines())
    assert to_hex(axis.yaxis.get_gridlines()[0].get_color()) == ps.GRID == "#e1e0d9"
    plt.close(figure)


def test_fixed_colour_roles_and_lighter_steps_of_the_same_hue():
    roles = (ps.HAWKISH, ps.DOVISH, ps.NET, ps.UNCERTAINTY, ps.SHOCK, ps.RATE, ps.TREND)
    assert roles == ("#2a78d6", "#eb6834", "#6250d6", "#199e70", "#e34948", "#52514e",
                     "#898781")  # fmt: skip
    assert (ps.INK, ps.SECONDARY) == ("#0b0b0b", "#52514e")
    for colour in (ps.HAWKISH, ps.DOVISH, ps.NET):
        assert colour in ps.LIGHTER and ps.LIGHTER[colour] != colour
    # The excluding-rate-terms version: the lighter tint, dashed and hollow.
    assert ps.version_style(ps.NET, "excluding_rate_terms") == (ps.LIGHTER[ps.NET], True)
    assert ps.version_style(ps.NET, "all_terms") == (ps.NET, False)


def test_markers_carry_the_era_by_shape_and_held_out_as_hollow():
    filled = ps.marker(ps.HAWKISH, "bank_rate")
    assert filled["marker"] == "o" and filled["markerfacecolor"] == ps.HAWKISH
    assert filled["markeredgecolor"] == ps.SURFACE  # the white ring
    assert filled["markersize"] >= ps.px(8)
    hollow = ps.marker(ps.HAWKISH, "repo_rate", held_out=True)
    assert hollow["marker"] == "s" and hollow["markerfacecolor"] == ps.SURFACE
    assert hollow["markeredgecolor"] == ps.HAWKISH
    scatter = ps.scatter_marker(ps.DOVISH, "bank_rate")
    assert scatter["s"] == pytest.approx(filled["markersize"] ** 2)
    keys = [k.get_label() for k in ps.era_keys(["bank_rate", "repo_rate", "bank_rate"], True)]
    assert keys == ["Bank-rate era", "Repo-rate era", "Held-out statement"]


def test_numbers_use_a_true_minus_and_rho_notes_read_plainly():
    assert ps.number(-0.2794) == "−0.28"
    assert ps.rho_note(0.39287, 16) == "ρ = 0.39, n = 16"
    assert ps.rho_note(float("nan"), 3) == "ρ n/a, n = 3"


def test_year_axis_puts_gregorian_over_bikram_sambat_flat():
    figure, grid = ps.figure(2.0)
    axis = grid[0, 0]
    years = [(f"20{9 + i:02d}/{10 + i:02d}", f"20{66 + i}/{67 + i}") for i in range(5)]
    ps.year_axis(axis, years)
    labels = [t.get_text() for t in axis.get_xticklabels()]
    assert labels == ["2009/10\n2066/67", "2011/12\n2068/69", "2013/14\n2070/71"]
    assert all(t.get_rotation() == 0 for t in axis.get_xticklabels())
    # A tick at every year: the labelled ones, and a minor tick between them.
    ticks = sorted([*axis.get_xticks(), *axis.get_xticks(minor=True)])
    assert ticks == [0, 1, 2, 3, 4]
    plt.close(figure)


def test_calendar_comes_from_the_registry_in_fiscal_year_order():
    rows = []
    for doc_id, fy, gregorian, kind in (("mp_b", "2067/68", "2010/11", "bank_rate"),
                                        ("mp_a", "2066/67", "2009/10", "bank_rate")):  # fmt: skip
        row = dict.fromkeys(COLUMNS, "")
        row.update(doc_id=doc_id, fy_bs=fy, fy_gregorian=gregorian, rate_type=kind)
        rows.append(row)
    assert list(ps.calendar(rows)["doc_id"]) == ["mp_a", "mp_b"]
    assert ps.gregorian(rows) == {"2066/67": "2009/10", "2067/68": "2010/11"}


def test_export_is_a_300_dpi_png(tmp_path):
    figure, grid = ps.figure(2.0)
    grid[0, 0].set_title("Title")
    ps.save(figure, tmp_path / "f.png")
    plt.close(figure)
    from PIL import Image

    with Image.open(tmp_path / "f.png") as image:
        assert image.size == (round(6.3 * 300), 600)

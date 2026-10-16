"""Tests for PDF extraction: the pure page merge first, then one small real PDF."""

from pathlib import Path

import pytest

from nrbnlp.extraction import (
    PAGE_BREAK,
    TableRow,
    TextLine,
    cell_lines,
    extract_pdf,
    is_rotated,
    join_words,
    merge_page,
    outermost,
    sideways_directions,
)

# merge_page with fake lines and rows


def test_table_row_goes_in_at_its_vertical_position() -> None:
    lines = [TextLine(100, "The policy rate will be raised."), TextLine(300, "Inflation fell.")]
    rows = [TableRow(200, ("Raise CRR", "Implemented"))]
    assert merge_page(lines, rows, rotated=False) == [
        "The policy rate will be raised.",
        "",
        "Raise CRR",
        "",
        "Implemented",
        "",
        "Inflation fell.",
    ]


def test_table_above_all_text_comes_first_not_last() -> None:
    lines = [TextLine(400, "Text below the table.")]
    rows = [TableRow(50, ("Header",)), TableRow(60, ("Value",))]
    assert merge_page(lines, rows, rotated=False) == [
        "Header",
        "",
        "Value",
        "",
        "Text below the table.",
    ]


def test_status_cell_never_joins_a_sentence() -> None:
    lines = [TextLine(10, "Banks will maintain the CRR at 4 percent."), TextLine(30, "Next.")]
    rows = [TableRow(20, ("Maintain CRR", "Implemented"))]
    merged = merge_page(lines, rows, rotated=False)
    assert all("Implemented" not in line or line == "Implemented" for line in merged)
    # Set off by blank lines, so joining wrapped lines later cannot reattach it.
    i = merged.index("Implemented")
    assert merged[i - 1] == "" and merged[i + 1] == ""


def test_rows_of_two_tables_interleave_with_text() -> None:
    lines = [TextLine(10, "a"), TextLine(40, "b"), TextLine(70, "c")]
    rows = [TableRow(20, ("t1r1",)), TableRow(30, ("t1r2",)), TableRow(55, ("t2r1",))]
    merged = merge_page(lines, rows, rotated=False)
    assert merged == ["a", "", "t1r1", "", "t1r2", "", "b", "", "t2r1", "", "c"]


def test_upright_lines_are_ordered_by_position_not_input_order() -> None:
    lines = [TextLine(30, "third"), TextLine(10, "first"), TextLine(20, "second")]
    assert merge_page(lines, [], rotated=False) == ["first", "second", "third"]


def test_text_line_wins_a_tie_with_a_row() -> None:
    lines = [TextLine(50, "text")]
    rows = [TableRow(50, ("cell",))]
    assert merge_page(lines, rows, rotated=False) == ["text", "", "cell"]


def test_page_without_tables_is_just_its_lines() -> None:
    lines = [TextLine(10, "only"), TextLine(20, "text")]
    assert merge_page(lines, [], rotated=False) == ["only", "text"]


def test_blank_text_lines_and_empty_cells_are_dropped() -> None:
    lines = [TextLine(10, "kept"), TextLine(20, "   ")]
    rows = [TableRow(15, ("", None, "value"))]
    assert merge_page(lines, rows, rotated=False) == ["kept", "", "value"]


def test_rotated_page_keeps_given_order() -> None:
    # Positions on a sideways page say nothing about reading order.
    lines = [TextLine(90, "first"), TextLine(10, "second"), TextLine(50, "third")]
    assert merge_page(lines, [], rotated=True) == ["first", "second", "third"]


def test_rotated_page_refuses_table_rows() -> None:
    with pytest.raises(ValueError, match="rotated"):
        merge_page([TextLine(0, "text")], [TableRow(5, ("cell",))], rotated=True)


# Cells


def test_each_cell_is_its_own_line() -> None:
    assert cell_lines(("Raise CRR", "Implemented")) == ["Raise CRR", "Implemented"]


def test_line_breaks_inside_a_cell_become_spaces() -> None:
    assert cell_lines(("Partially\nimplemented",)) == ["Partially implemented"]


def test_empty_and_merged_cells_are_skipped() -> None:
    assert cell_lines(("", None, "  ", "x")) == ["x"]


# Nested tables


def test_table_inside_another_table_is_dropped() -> None:
    big, header, separate = (100, 100, 500, 400), (150, 105, 200, 120), (100, 450, 500, 600)
    assert outermost([big, header, separate]) == [0, 2]


def test_identical_tables_keep_the_first() -> None:
    box = (0, 0, 10, 10)
    assert outermost([box, box]) == [0]


def test_partly_overlapping_tables_are_both_kept() -> None:
    assert outermost([(0, 0, 10, 10), (5, 5, 15, 15)]) == [0, 1]


# Rotation


@pytest.mark.parametrize(
    ("upright", "rotated"),
    [
        ([True] * 10, False),
        ([False] * 10, True),
        ([True] * 2 + [False] * 8, True),
        ([True] * 5 + [False] * 5, False),  # exactly at the threshold: not rotated
        ([], False),  # no characters: nothing to rotate
    ],
)
def test_is_rotated(upright: list[bool], rotated: bool) -> None:
    assert is_rotated(upright, 0.5) is rotated


def test_sideways_text_running_up_reads_bottom_to_top() -> None:
    assert sideways_directions([1.0, 1.0, -1.0]) == ("ltr", "btt")


def test_sideways_text_running_down_reads_top_to_bottom() -> None:
    assert sideways_directions([-1.0, -1.0, 1.0]) == ("rtl", "ttb")


def test_words_on_one_column_join_into_a_line() -> None:
    words = [(False, 100.0, "Annex"), (False, 100.5, "table"), (False, 180.0, "Second")]
    assert join_words(words, 3) == ["Annex table", "Second"]


def test_upright_word_on_a_sideways_page_starts_its_own_line() -> None:
    words = [(False, 100.0, "sideways"), (False, 100.0, "text"), (True, 100.0, "12")]
    assert join_words(words, 3) == ["sideways text", "12"]


# One small real PDF, drawn with matplotlib


@pytest.fixture(scope="module")
def sample_pdf(tmp_path_factory: pytest.TempPathFactory) -> Path:
    matplotlib = pytest.importorskip("matplotlib")
    matplotlib.use("Agg")
    matplotlib.rcParams["pdf.fonttype"] = 42
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages

    path = tmp_path_factory.mktemp("pdf") / "sample.pdf"
    with PdfPages(path) as pdf:
        # Page 1: a sentence, a ruled 2 x 2 table, a sentence.
        fig = plt.figure(figsize=(6, 8))
        fig.text(0.1, 0.90, "The policy rate will be raised.", fontsize=12)
        for y in (0.55, 0.65, 0.75):
            fig.add_artist(plt.Line2D([0.1, 0.9], [y, y], color="black", lw=1))
        for x in (0.1, 0.5, 0.9):
            fig.add_artist(plt.Line2D([x, x], [0.55, 0.75], color="black", lw=1))
        fig.text(0.12, 0.69, "Raise CRR", fontsize=12)
        fig.text(0.52, 0.69, "Implemented", fontsize=12)
        fig.text(0.12, 0.59, "Ease credit", fontsize=12)
        fig.text(0.52, 0.59, "Partially implemented", fontsize=12)
        fig.text(0.1, 0.40, "Inflation is expected to remain moderate.", fontsize=12)
        pdf.savefig(fig)
        plt.close(fig)
        # Pages 2 and 3: sideways text, running up and running down.
        for rotation, x0, x1 in ((90, 0.3, 0.5), (270, 0.7, 0.5)):
            fig = plt.figure(figsize=(6, 8))
            for x in (0.3, 0.5, 0.7):
                fig.add_artist(plt.Line2D([x, x], [0.1, 0.9], color="black", lw=1))
            fig.text(x0, 0.5, "Annex table printed sideways", fontsize=12, rotation=rotation)
            fig.text(x1, 0.5, "Second sideways line", fontsize=12, rotation=rotation)
            pdf.savefig(fig)
            plt.close(fig)
    return path


def test_real_pdf_keeps_table_in_place(sample_pdf: Path) -> None:
    text, report = extract_pdf(sample_pdf, 0.5)
    first_page = text.split(PAGE_BREAK)[0].splitlines()
    assert first_page == [
        "The policy rate will be raised.",
        "",
        "Raise CRR",
        "",
        "Implemented",
        "",
        "Ease credit",
        "",
        "Partially implemented",
        "",
        "Inflation is expected to remain moderate.",
    ]
    assert report["per_page"][0]["tables"] == 1


@pytest.mark.parametrize("page", [2, 3])
def test_real_pdf_reads_rotated_page_plainly(sample_pdf: Path, page: int) -> None:
    text, report = extract_pdf(sample_pdf, 0.5)
    lines = text.split(PAGE_BREAK)[page - 1].splitlines()
    assert lines == ["Annex table printed sideways", "Second sideways line"]
    assert report["per_page"][page - 1]["rotated"]
    assert report["per_page"][page - 1]["tables"] == 0


def test_real_pdf_report(sample_pdf: Path) -> None:
    text, report = extract_pdf(sample_pdf, 0.5)
    assert report["pages"] == 3
    assert report["rotated_pages"] == [2, 3]
    assert report["empty_pages"] == []
    assert report["tables"] == 1
    assert report["text_chars"] == len(text)
    assert text.count(PAGE_BREAK) == 3

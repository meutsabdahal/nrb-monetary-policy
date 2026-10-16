"""Extract statement text from PDFs with pdfplumber, keeping tables in reading order.

On each page, text lines and table rows are merged by vertical position, so a table
row lands where it sits on the page instead of after the page text. Every table cell
becomes its own line, set off by blank lines, so a status cell such as "Implemented"
can never run into a policy sentence, not even when later steps join wrapped lines
(they treat a blank line as a hard break). A page whose characters are mostly not
upright is sideways: table extraction never runs on it, its text is extracted
plainly, and it is flagged.

In the output text every page ends with a form feed, as in pdftotext, so later steps
can map lines back to pages.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pdfplumber
from pdfplumber.utils.text import DEFAULT_Y_TOLERANCE

PAGE_BREAK = "\f"

Box = tuple[float, float, float, float]


@dataclass(frozen=True)
class TextLine:
    top: float
    text: str


@dataclass(frozen=True)
class TableRow:
    top: float
    cells: tuple[str | None, ...]


def upright_share(upright: Sequence[bool]) -> float | None:
    """Share of a page's characters that are upright, or None if it has none."""
    return sum(upright) / len(upright) if upright else None


def is_rotated(upright: Sequence[bool], min_upright_share: float) -> bool:
    """A page is sideways when less than min_upright_share of its characters is upright."""
    share = upright_share(upright)
    return share is not None and share < min_upright_share


def sideways_directions(sines: Sequence[float]) -> tuple[str, str]:
    """pdfplumber line and character directions for reading sideways text.

    sines are the b entries of the sideways characters' text matrices: positive when
    text runs up the page (turned counterclockwise), negative when it runs down. The
    majority decides. pdfplumber's own default assumes text running down, which
    reverses every word of text running up.
    """
    up = sum(1 for b in sines if b > 0)
    down = sum(1 for b in sines if b < 0)
    return ("ltr", "btt") if up > down else ("rtl", "ttb")


def join_words(words: Sequence[tuple[bool, float, str]], tolerance: float) -> list[str]:
    """Join words, given in reading order, into lines.

    Each word is (upright, line position, text). A new line starts when uprightness
    changes or the line position moves by more than tolerance. pdfplumber's own text
    rendering puts every sideways word on a line of its own, hence this.
    """
    lines: list[list[str]] = []
    previous: tuple[bool, float] | None = None
    for upright, position, text in words:
        if previous is None or upright != previous[0] or abs(position - previous[1]) > tolerance:
            lines.append([])
        lines[-1].append(text)
        previous = (upright, position)
    return [" ".join(line) for line in lines]


def cell_lines(cells: Sequence[str | None]) -> list[str]:
    """One line per non-empty cell, with line breaks inside a cell folded into spaces."""
    lines = []
    for cell in cells:
        text = " ".join((cell or "").split())
        if text:
            lines.append(text)
    return lines


def merge_page(lines: Sequence[TextLine], rows: Sequence[TableRow], rotated: bool) -> list[str]:
    """Return a page's lines in reading order.

    On an upright page, text lines and table rows are ordered by vertical position,
    top first, and each row's cells follow at the row's position, one line per cell.
    Every cell is set off by blank lines ("") from whatever precedes and follows it.
    On a tie the text line comes first. A rotated page keeps its lines in the given
    order and must come without table rows, since table extraction never runs on it.
    """
    if rotated:
        if rows:
            raise ValueError("table rows given for a rotated page")
        return [line.text for line in lines if line.text.strip()]
    entries = [(line.top, 0, [line.text]) for line in lines]
    entries += [
        (row.top, 1, [part for cell in cell_lines(row.cells) for part in ("", cell, "")])
        for row in rows
    ]
    entries.sort(key=lambda entry: entry[:2])
    merged: list[str] = []
    for _, _, texts in entries:
        for text in texts:
            if text.strip():
                merged.append(text)
            elif merged and merged[-1]:
                merged.append("")
    while merged and not merged[-1]:
        merged.pop()
    return merged


def outermost(boxes: Sequence[Box]) -> list[int]:
    """Indices of the boxes that do not lie inside another box.

    pdfplumber sometimes finds a boxed header cell as a small table of its own inside a
    larger table, which would emit that text twice. Of identical boxes, the first wins.
    """

    def inside(a: Box, b: Box) -> bool:
        return b[0] <= a[0] and b[1] <= a[1] and a[2] <= b[2] and a[3] <= b[3]

    return [
        i
        for i, box in enumerate(boxes)
        if not any(
            j != i and inside(box, other) and (box != other or j < i)
            for j, other in enumerate(boxes)
        )
    ]


def _midpoint_in(obj: dict[str, Any], box: Box) -> bool:
    # The rule pdfplumber's Table.extract uses to give a character to a cell, so every
    # character goes either to exactly one cell or to the page text.
    x0, top, x1, bottom = box
    h_mid = (obj["x0"] + obj["x1"]) / 2
    v_mid = (obj["top"] + obj["bottom"]) / 2
    return x0 <= h_mid < x1 and top <= v_mid < bottom


def extract_page(page: Any, min_upright_share: float) -> tuple[list[str], dict[str, Any]]:
    """Extract one pdfplumber page into lines, with a report on the page."""
    number, raw_chars = page.page_number, len(page.chars)
    # Some PDFs draw each character twice, slightly offset, to fake bold.
    page = page.dedupe_chars()
    chars = page.chars
    upright = [bool(char["upright"]) for char in chars]
    rotated = is_rotated(upright, min_upright_share)
    share = upright_share(upright)
    report = {
        "page": number,
        "chars": len(chars),
        "duplicate_chars": raw_chars - len(chars),
        "upright_share": None if share is None else round(share, 3),
        "rotated": rotated,
        "tables": 0,
    }
    if rotated:
        sines = [char["matrix"][1] for char in chars if not char["upright"]]
        line_dir, char_dir = sideways_directions(sines)
        report["sideways_char_dir"] = char_dir
        words = page.extract_words(line_dir_rotated=line_dir, char_dir_rotated=char_dir)
        # Sideways lines are columns: their position is x0 or x1, depending on direction.
        edge = "x0" if line_dir == "ltr" else "x1"
        entries = [(w["upright"], w["top"] if w["upright"] else w[edge], w["text"]) for w in words]
        joined = join_words(entries, DEFAULT_Y_TOLERANCE)
        lines = [TextLine(index, line) for index, line in enumerate(joined)]
        return merge_page(lines, [], rotated=True), report

    found = page.find_tables()
    tables = [found[i] for i in outermost([table.bbox for table in found])]
    cells = [cell for table in tables for row in table.rows for cell in row.cells if cell]

    def outside_tables(obj: dict[str, Any]) -> bool:
        return obj.get("object_type") != "char" or not any(_midpoint_in(obj, c) for c in cells)

    text_page = page.filter(outside_tables)
    lines = [TextLine(line["top"], line["text"]) for line in text_page.extract_text_lines()]
    rows = [
        TableRow(row.bbox[1], tuple(texts))
        for table in tables
        for row, texts in zip(table.rows, table.extract(), strict=True)
    ]
    report["tables"] = len(tables)
    return merge_page(lines, rows, rotated=False), report


def extract_pdf(path: Path, min_upright_share: float) -> tuple[str, dict[str, Any]]:
    """Extract a whole PDF. Returns its text and an extraction report."""
    pages, page_reports = [], []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            lines, report = extract_page(page, min_upright_share)
            pages.append("".join(line + "\n" for line in lines) + PAGE_BREAK)
            page_reports.append(report)
            page.close()
    text = "".join(pages)
    report = {
        "pages": len(page_reports),
        "rotated_pages": [page["page"] for page in page_reports if page["rotated"]],
        "empty_pages": [page["page"] for page in page_reports if page["chars"] == 0],
        "tables": sum(page["tables"] for page in page_reports),
        "chars": sum(page["chars"] for page in page_reports),
        "text_chars": len(text),
        "min_upright_share": min_upright_share,
        "per_page": page_reports,
    }
    return text, report

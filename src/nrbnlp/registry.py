"""Corpus registry: one row per annual monetary policy statement.

The generator fills only identifiers, fiscal years and PDF paths. Every policy fact
(release date, governor, rate and its source) is entered by hand from NRB sources,
and the validator checks those entries before any later step relies on them.
"""

import csv
import math
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

COLUMNS = (
    "doc_id",
    "fy_bs",
    "fy_gregorian",
    "release_date",
    "governor",
    "policy_rate",
    "rate_type",
    "rate_change_bp",
    "rate_direction",
    "rate_source",
    "en_pdf",
    "ne_pdf",
    "en_pages",
    "notes",
)
PDF_COLUMNS = ("en_pdf", "ne_pdf")
RATE_COLUMNS = ("policy_rate", "rate_type", "rate_change_bp", "rate_direction", "rate_source")
RATE_TYPES = ("bank_rate", "repo_rate")
DIRECTIONS = ("hike", "cut", "hold")

# The fiscal year starts on 1 Shrawan, in mid-July. Shrawan of BS year Y falls in
# Gregorian year Y - 57, so FY 2076/77 is FY 2019/20.
BS_TO_GREGORIAN_OFFSET = 57

_FY_PATTERN = re.compile(r"^(\d{4})/(\d{2})$")


def parse_fy(fy: str) -> int:
    """Return the first year of a fiscal year written like "2066/67"."""
    match = _FY_PATTERN.match(fy)
    if match is None or int(match[2]) != (int(match[1]) + 1) % 100:
        raise ValueError(f"not a fiscal year like 2066/67: {fy!r}")
    return int(match[1])


def _fy_label(year: int) -> str:
    return f"{year}/{(year + 1) % 100:02d}"


def _short_label(year: int) -> str:
    return f"{year % 100:02d}-{(year + 1) % 100:02d}"


def doc_id_for(year: int) -> str:
    """Document id for the statement of the fiscal year starting in BS year, e.g. mp_2066_67."""
    return "mp_" + _fy_label(year).replace("/", "_")


def build_rows(
    first_fy: str, last_fy: str, en_dir: str, ne_dir: str, pdf_name: str
) -> list[dict[str, str]]:
    """One row per fiscal year, with every policy fact left blank."""
    first, last = parse_fy(first_fy), parse_fy(last_fy)
    if last < first:
        raise ValueError(f"last_fy {last_fy} comes before first_fy {first_fy}")
    rows = []
    for year in range(first, last + 1):
        gregorian = year - BS_TO_GREGORIAN_OFFSET
        doc_id = doc_id_for(year)
        name = pdf_name.format(doc_id=doc_id, bs=_short_label(year), ad=_short_label(gregorian))
        row = dict.fromkeys(COLUMNS, "")
        row.update(
            doc_id=doc_id,
            fy_bs=_fy_label(year),
            fy_gregorian=_fy_label(gregorian),
            en_pdf=str(PurePosixPath(en_dir, name)),
            ne_pdf=str(PurePosixPath(ne_dir, name)),
        )
        rows.append(row)
    return rows


def write_registry(rows: Sequence[dict[str, str]], path: Path, overwrite: bool = False) -> None:
    """Write the registry CSV.

    Refuses to replace an existing file unless overwrite is set, because that file
    may already hold hand-entered policy facts.
    """
    if path.exists() and not overwrite:
        raise FileExistsError(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def read_registry(path: Path) -> tuple[list[str], list[dict[str, str | None]]]:
    """Return the header and rows, tolerating the byte order mark spreadsheets add."""
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)
        return list(reader.fieldnames or []), rows


@dataclass(frozen=True)
class Issue:
    doc_id: str
    column: str
    problem: str

    def __str__(self) -> str:
        return f"{self.doc_id}: {self.column}: {self.problem}"


def validate_registry(
    fieldnames: Sequence[str],
    rows: Iterable[dict[str, str | None]],
    root: Path,
    required: Iterable[str],
) -> list[Issue]:
    """Return every problem in the registry. An empty list means it is valid.

    PDF paths are resolved against root.
    """
    missing = [column for column in COLUMNS if column not in fieldnames]
    if missing:
        return [Issue("(header)", column, "column missing") for column in missing]

    # A policy rate means nothing without knowing which rate it is.
    required = set(required) | {"rate_type"}
    unknown = required - set(COLUMNS)
    if unknown:
        raise ValueError(f"required lists unknown columns: {sorted(unknown)}")

    issues = []
    for line, row in enumerate(rows, start=2):
        cells = {column: (row.get(column) or "").strip() for column in COLUMNS}
        doc_id = cells["doc_id"] or f"line {line}"
        issues += [Issue(doc_id, c, "blank") for c in COLUMNS if c in required and not cells[c]]
        if cells["rate_type"] and cells["rate_type"] not in RATE_TYPES:
            issues.append(_not_one_of(doc_id, "rate_type", cells["rate_type"], RATE_TYPES))
        issues += _check_direction(doc_id, cells["rate_direction"], cells["rate_change_bp"])
        for column in PDF_COLUMNS:
            if cells[column] and not (root / cells[column]).is_file():
                issues.append(Issue(doc_id, column, f"no file at {cells[column]}"))
    return issues


def _not_one_of(doc_id: str, column: str, value: str, allowed: Sequence[str]) -> Issue:
    return Issue(doc_id, column, f"{value!r} is not one of {', '.join(allowed)}")


def _check_direction(doc_id: str, direction: str, change: str) -> list[Issue]:
    """Check rate_direction against the sign of rate_change_bp."""
    issues = []
    if direction and direction not in DIRECTIONS:
        issues.append(_not_one_of(doc_id, "rate_direction", direction, DIRECTIONS))
    bp = None
    if change:
        try:
            bp = float(change)
        except ValueError:
            pass
        if bp is None or not math.isfinite(bp):
            issues.append(Issue(doc_id, "rate_change_bp", f"{change!r} is not a number"))
            bp = None
    if direction in DIRECTIONS and bp is not None:
        implied = "hike" if bp > 0 else "cut" if bp < 0 else "hold"
        if direction != implied:
            issues.append(
                Issue(
                    doc_id, "rate_direction", f"{direction} disagrees with rate_change_bp {change}"
                )
            )
    return issues

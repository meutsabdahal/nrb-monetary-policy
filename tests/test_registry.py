"""Tests for registry generation and, above all, the registry validator.

Policy values in these fixtures are synthetic placeholders, not NRB facts.
"""

from pathlib import Path

import pytest

from nrbnlp.registry import (
    COLUMNS,
    POLICY_FACTS,
    RATE_COLUMNS,
    build_rows,
    parse_fy,
    read_registry,
    read_unavailable,
    unavailable_line,
    unavailable_statements,
    validate_registry,
    write_registry,
)

# Every column but those that may be blank: notes always, and the two reasons unless
# their status needs one.
REQUIRED = [
    column for column in COLUMNS
    if column not in ("notes", "pdf_status_reason", "rate_status_reason")
]  # fmt: skip
REASON = "no English or Nepali PDF found"


def make_row(**changes: str) -> dict[str, str]:
    row = {
        "doc_id": "mp_2000_01",
        "fy_bs": "2000/01",
        "fy_gregorian": "1943/44",
        "release_date": "1999-01-01",
        "governor": "Example Governor",
        "policy_rate": "1.0",
        "rate_type": "repo_rate",
        "rate_change_bp": "25",
        "rate_direction": "hike",
        "rate_status": "fixed",
        "rate_status_reason": "",
        "rate_source": "https://example.org/statement.pdf, p. 1",
        "en_pdf": "en/statement.pdf",
        "ne_pdf": "ne/statement.pdf",
        "pdf_status": "available",
        "pdf_status_reason": "",
        "en_pages": "10",
        "notes": "",
    }
    row.update(changes)
    return row


def unavailable_row(**changes: str) -> dict[str, str]:
    """An unavailable statement: no PDF on disk, pages and policy facts left blank."""
    blank = dict.fromkeys((*POLICY_FACTS, "en_pages"), "")
    paths = {"en_pdf": "en/missing.pdf", "ne_pdf": "ne/missing.pdf"}
    status = {"pdf_status": "unavailable", "pdf_status_reason": REASON}
    return make_row(**{**blank, **paths, **status, **changes})


@pytest.fixture
def root(tmp_path: Path) -> Path:
    for relative in ("en/statement.pdf", "ne/statement.pdf"):
        (tmp_path / relative).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / relative).touch()
    return tmp_path


def problems(root: Path, *rows: dict[str, str], required=REQUIRED) -> list[tuple[str, str]]:
    issues = validate_registry(list(COLUMNS), rows, root, required)
    return [(issue.column, issue.problem) for issue in issues]


# Validator


def test_complete_row_passes(root: Path) -> None:
    assert problems(root, make_row()) == []


def test_blank_notes_is_allowed(root: Path) -> None:
    assert problems(root, make_row(notes="")) == []


@pytest.mark.parametrize("column", REQUIRED)
def test_blank_required_cell_fails(root: Path, column: str) -> None:
    assert (column, "blank") in problems(root, make_row(**{column: ""}))


def test_whitespace_only_cell_counts_as_blank(root: Path) -> None:
    assert ("governor", "blank") in problems(root, make_row(governor="   "))


def test_rate_type_required_even_if_config_omits_it(root: Path) -> None:
    required = [column for column in REQUIRED if column != "rate_type"]
    assert ("rate_type", "blank") in problems(root, make_row(rate_type=""), required=required)


def test_unknown_rate_type_fails(root: Path) -> None:
    found = problems(root, make_row(rate_type="policy_rate"))
    assert [column for column, _ in found] == ["rate_type"]


@pytest.mark.parametrize(
    ("direction", "change"),
    [
        ("hike", "25"),
        ("hike", "+50"),
        ("cut", "-25"),
        ("cut", "-0.5"),
        ("hold", "0"),
        ("hold", "-0"),
    ],
)
def test_direction_matching_sign_passes(root: Path, direction: str, change: str) -> None:
    assert problems(root, make_row(rate_direction=direction, rate_change_bp=change)) == []


@pytest.mark.parametrize(
    ("direction", "change"),
    [("hike", "-25"), ("hike", "0"), ("cut", "25"), ("cut", "0"), ("hold", "25"), ("hold", "-25")],
)
def test_direction_disagreeing_with_sign_fails(root: Path, direction: str, change: str) -> None:
    found = problems(root, make_row(rate_direction=direction, rate_change_bp=change))
    assert found == [("rate_direction", f"{direction} disagrees with rate_change_bp {change}")]


def test_unknown_direction_fails(root: Path) -> None:
    found = problems(root, make_row(rate_direction="increase"))
    assert [column for column, _ in found] == ["rate_direction"]


@pytest.mark.parametrize("change", ["25bp", "n/a", "nan", "inf"])
def test_non_numeric_change_fails(root: Path, change: str) -> None:
    found = problems(root, make_row(rate_change_bp=change))
    assert found == [("rate_change_bp", f"{change!r} is not a number")]


@pytest.mark.parametrize("column", ["en_pdf", "ne_pdf"])
def test_missing_pdf_fails(root: Path, column: str) -> None:
    found = problems(root, make_row(**{column: "en/absent.pdf"}))
    assert found == [(column, "no file at en/absent.pdf")]


def test_pdf_path_must_be_a_file(root: Path) -> None:
    assert ("en_pdf", "no file at en") in problems(root, make_row(en_pdf="en"))


def test_unavailable_statement_with_a_reason_passes(root: Path) -> None:
    # Its PDFs are not on disk, and its pages and policy facts are blank.
    assert problems(root, unavailable_row()) == []
    assert problems(root, unavailable_row(en_pdf="", ne_pdf="")) == []


def test_unavailable_statement_needs_a_reason(root: Path) -> None:
    assert problems(root, unavailable_row(pdf_status_reason=" ")) == [
        ("pdf_status_reason", "blank")
    ]


def test_policy_facts_of_an_unavailable_statement_are_still_checked(root: Path) -> None:
    row = unavailable_row(rate_type="policy_rate", rate_direction="cut", rate_change_bp="25")
    assert problems(root, row) == [
        ("rate_type", "'policy_rate' is not one of bank_rate, repo_rate"),
        ("rate_direction", "cut disagrees with rate_change_bp 25"),
    ]


def test_pdf_status_required_even_if_config_omits_it(root: Path) -> None:
    required = [column for column in REQUIRED if column != "pdf_status"]
    assert problems(root, make_row(pdf_status=""), required=required) == [("pdf_status", "blank")]


def test_unknown_pdf_status_fails(root: Path) -> None:
    # Anything but "unavailable" is checked as an available statement.
    assert problems(root, make_row(pdf_status="missing", en_pdf="en/none.pdf")) == [
        ("pdf_status", "'missing' is not one of available, unavailable"),
        ("en_pdf", "no file at en/none.pdf"),
    ]


# rate_status: a rate cell may be blank only when rate_status documents why.

NO_LEVEL = {"policy_rate": "", "rate_change_bp": "", "rate_direction": ""}


def test_no_fixed_rate_leaves_level_and_change_blank(root: Path) -> None:
    row = make_row(rate_status="no_fixed_rate", rate_status_reason="no level", **NO_LEVEL)
    assert problems(root, row) == []


def test_change_undefined_leaves_only_the_change_blank(root: Path) -> None:
    blank = {"rate_change_bp": "", "rate_direction": ""}
    row = make_row(rate_status="change_undefined", rate_status_reason="no rate before", **blank)
    assert problems(root, row) == []
    assert problems(root, {**row, "policy_rate": ""}) == [("policy_rate", "blank")]


def test_blanks_need_a_documented_rate_status(root: Path) -> None:
    assert problems(root, make_row(**NO_LEVEL)) == [
        ("policy_rate", "blank"),
        ("rate_change_bp", "blank"),
        ("rate_direction", "blank"),
    ]
    assert problems(root, make_row(rate_status="")) == [("rate_status", "blank")]


def test_a_rate_status_other_than_fixed_needs_a_reason(root: Path) -> None:
    row = make_row(rate_status="no_fixed_rate", **NO_LEVEL)
    assert problems(root, row) == [
        ("rate_status_reason", "blank, but rate_status is no_fixed_rate")
    ]


def test_a_cell_the_rate_status_leaves_undefined_must_be_blank(root: Path) -> None:
    row = make_row(rate_status="change_undefined", rate_status_reason="no rate before")
    assert problems(root, row) == [
        ("rate_change_bp", "entered, but rate_status change_undefined leaves it undefined"),
        ("rate_direction", "entered, but rate_status change_undefined leaves it undefined"),
    ]


def test_unknown_rate_status_fails(root: Path) -> None:
    assert problems(root, make_row(rate_status="floating")) == [
        ("rate_status", "'floating' is not one of fixed, no_fixed_rate, change_undefined")
    ]


def test_an_unavailable_statement_may_leave_rate_status_blank(root: Path) -> None:
    assert problems(root, unavailable_row(rate_status="")) == []


def test_rate_status_columns_are_rate_data_for_the_leakage_guard() -> None:
    assert {"rate_status", "rate_status_reason"} <= set(RATE_COLUMNS)


def test_unavailable_statements_are_named_on_one_line() -> None:
    rows = [
        make_row(doc_id="mp_a"),
        unavailable_row(doc_id="mp_b"),
        unavailable_row(doc_id="mp_c"),
        unavailable_row(doc_id="mp_d", pdf_status_reason="withdrawn"),
    ]
    found = unavailable_statements(rows)
    assert found == {"mp_b": REASON, "mp_c": REASON, "mp_d": "withdrawn"}
    assert unavailable_line(found) == (
        f"unavailable, skipped: mp_b, mp_c ({REASON}); mp_d (withdrawn)"
    )


def test_read_unavailable_reads_the_status_of_the_documents_asked_for(tmp_path: Path) -> None:
    path = tmp_path / "registry.csv"
    rows = [make_row(doc_id="mp_a"), unavailable_row(doc_id="mp_b"), unavailable_row(doc_id="mp_c")]
    write_registry(rows, path)
    assert read_unavailable(path) == {"mp_b": REASON, "mp_c": REASON}
    assert read_unavailable(path, ["mp_a", "mp_c"]) == {"mp_c": REASON}


def test_missing_column_fails(root: Path) -> None:
    fieldnames = [column for column in COLUMNS if column != "rate_type"]
    issues = validate_registry(fieldnames, [make_row()], root, REQUIRED)
    assert [(issue.column, issue.problem) for issue in issues] == [("rate_type", "column missing")]


def test_unknown_required_column_is_a_config_error(root: Path) -> None:
    with pytest.raises(ValueError, match="unknown columns"):
        validate_registry(list(COLUMNS), [make_row()], root, [*REQUIRED, "goverenor"])


def test_problems_name_the_document(root: Path) -> None:
    issues = validate_registry(list(COLUMNS), [make_row(governor="")], root, REQUIRED)
    assert str(issues[0]) == "mp_2000_01: governor: blank"


def test_blank_doc_id_is_reported_by_line(root: Path) -> None:
    issues = validate_registry(list(COLUMNS), [make_row(), make_row(doc_id="")], root, REQUIRED)
    assert [str(issue) for issue in issues] == ["line 3: doc_id: blank"]


def test_validates_what_was_read_from_disk(root: Path) -> None:
    path = root / "registry.csv"
    write_registry([make_row(), make_row(doc_id="mp_2001_02", rate_direction="cut")], path)
    fieldnames, rows = read_registry(path)
    issues = validate_registry(fieldnames, rows, root, REQUIRED)
    assert [str(issue) for issue in issues] == [
        "mp_2001_02: rate_direction: cut disagrees with rate_change_bp 25"
    ]


def test_reads_spreadsheet_byte_order_mark(root: Path) -> None:
    path = root / "registry.csv"
    write_registry([make_row()], path)
    path.write_bytes(b"\xef\xbb\xbf" + path.read_bytes())
    fieldnames, rows = read_registry(path)
    assert validate_registry(fieldnames, rows, root, REQUIRED) == []


# Generation


def test_rows_cover_the_fiscal_year_range() -> None:
    rows = build_rows("2066/67", "2082/83", "en", "ne", "{doc_id}.pdf")
    assert len(rows) == 17
    assert (rows[0]["doc_id"], rows[0]["fy_bs"]) == ("mp_2066_67", "2066/67")
    assert (rows[-1]["doc_id"], rows[-1]["fy_bs"]) == ("mp_2082_83", "2082/83")


def test_gregorian_years_match_the_raw_file_names() -> None:
    # The raw PDFs for FY 2076/77 are named "Monetary Policy for 19-20 (76-77).pdf".
    (row,) = build_rows("2076/77", "2076/77", "data/raw/en", "data/raw/ne", "x.pdf")
    assert row["fy_gregorian"] == "2019/20"
    (row,) = build_rows("2066/67", "2066/67", "en", "ne", "x.pdf")
    assert row["fy_gregorian"] == "2009/10"


def test_pdf_paths_follow_the_name_pattern() -> None:
    pattern = "Monetary Policy for {ad} ({bs}).pdf"
    (row,) = build_rows("2076/77", "2076/77", "data/raw/en", "data/raw/ne", pattern)
    assert row["en_pdf"] == "data/raw/en/Monetary Policy for 19-20 (76-77).pdf"
    assert row["ne_pdf"] == "data/raw/ne/Monetary Policy for 19-20 (76-77).pdf"


def test_policy_facts_are_left_blank() -> None:
    generated = {"doc_id", "fy_bs", "fy_gregorian", "en_pdf", "ne_pdf", "pdf_status"}
    for row in build_rows("2066/67", "2082/83", "en", "ne", "{doc_id}.pdf"):
        assert list(row) == list(COLUMNS)
        assert row["pdf_status"] == "available"
        assert all(row[column] == "" for column in COLUMNS if column not in generated)


@pytest.mark.parametrize("fy", ["2066/68", "2066-67", "66/67", "2066"])
def test_malformed_fiscal_year_is_rejected(fy: str) -> None:
    with pytest.raises(ValueError):
        parse_fy(fy)


def test_existing_registry_is_not_overwritten(tmp_path: Path) -> None:
    path = tmp_path / "registry.csv"
    path.write_text("hand-entered\n", encoding="utf-8")
    with pytest.raises(FileExistsError):
        write_registry([make_row()], path)
    assert path.read_text(encoding="utf-8") == "hand-entered\n"

"""Tests for the baseline comparison and comparability helpers."""

import math

import pytest

from nrbnlp.corpus_stats import (
    baseline_failures,
    below_share_of_median,
    has_note,
    relative_change,
    rows_digest,
)

COLUMNS = ("segments", "prose")


def counts(segments: int, prose: int) -> dict[str, int]:
    return {"segments": segments, "prose": prose}


# Baseline comparison


def test_change_within_tolerance_passes() -> None:
    assert baseline_failures({"d": counts(102, 49)}, {"d": counts(100, 50)}, COLUMNS, 0.02) == []


def test_change_beyond_tolerance_fails() -> None:
    failures = baseline_failures({"d": counts(103, 50)}, {"d": counts(100, 50)}, COLUMNS, 0.02)
    assert failures == ["d: segments 100 -> 103 (+3.0%)"]


def test_drop_beyond_tolerance_fails() -> None:
    failures = baseline_failures({"d": counts(100, 45)}, {"d": counts(100, 50)}, COLUMNS, 0.02)
    assert failures == ["d: prose 50 -> 45 (-10.0%)"]


def test_baseline_values_read_from_csv_as_text_work() -> None:
    baseline = {"d": {"segments": "100", "prose": "50"}}
    assert baseline_failures({"d": counts(100, 50)}, baseline, COLUMNS, 0.02) == []


def test_documents_gained_or_lost_fail() -> None:
    failures = baseline_failures({"new": counts(1, 1)}, {"old": counts(1, 1)}, COLUMNS, 0.02)
    assert failures == ["new: not in the baseline", "old: in the baseline but not produced"]


def test_change_from_zero_is_infinite() -> None:
    assert relative_change(0, 0) == 0.0
    assert relative_change(0, 3) == math.inf


def test_digest_names_exact_rows() -> None:
    columns = ("doc_id", "segments")
    rows = [{"doc_id": "a", "segments": 10}]
    assert rows_digest(rows, columns) == rows_digest([{"doc_id": "a", "segments": 10}], columns)
    assert rows_digest(rows, columns) != rows_digest([{"doc_id": "a", "segments": 11}], columns)


# Comparability


def test_documents_under_half_the_median_are_flagged() -> None:
    median, short = below_share_of_median({"a": 1000, "b": 900, "c": 1100, "d": 400}, 0.5)
    assert median == 950
    assert short == {"d"}


def test_exactly_half_the_median_is_not_flagged() -> None:
    _, short = below_share_of_median({"a": 100, "b": 100, "c": 50}, 0.5)
    assert short == set()


@pytest.mark.parametrize(
    ("text", "found"),
    [
        ("Unofficial Translation\nMonetary Policy for 2012/13", True),
        ("an UNOFFICIAL\ntranslation of the statement", True),
        ("This translation is official.", False),
    ],
)
def test_translation_note(text: str, found: bool) -> None:
    assert has_note(text, "unofficial translation") is found

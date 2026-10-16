"""Tests for segmentation: repair (paragraph numbers), splitting, then filtering."""

from pathlib import Path

import pytest

from nrbnlp.config import load_config
from nrbnlp.segmentation import alphabetic_words, segment_text, split_sentences, suspected_splice

SETTINGS = load_config(Path(__file__).resolve().parents[1] / "config" / "config.yaml").values[
    "segmentation"
]
ABBREVIATIONS = SETTINGS["protected_abbreviations"]
PHRASES = SETTINGS["status_phrases"]


def segments(text: str):
    return segment_text(text, ABBREVIATIONS, 5, PHRASES)


# Splitting


def test_rupee_amount_stays_one_sentence() -> None:
    text = "Deposits increased to Rs. 1435.14 billion."
    assert split_sentences(text, ABBREVIATIONS) == [text]


def test_rupee_amount_followed_by_a_sentence() -> None:
    text = "Deposits increased to Rs. 1435.14 billion. Credit grew."
    assert split_sentences(text, ABBREVIATIONS) == [
        "Deposits increased to Rs. 1435.14 billion.",
        "Credit grew.",
    ]


@pytest.mark.parametrize("abbreviation", ABBREVIATIONS)
def test_no_split_after_protected_abbreviation(abbreviation: str) -> None:
    text = f"The figure for {abbreviation} Nepal was revised."
    assert split_sentences(text, ABBREVIATIONS) == [text]


def test_protected_abbreviation_ignores_case() -> None:
    text = "The GOVT. Of Nepal approved it."
    assert split_sentences(text, ABBREVIATIONS) == [text]


def test_no_split_inside_a_spaced_decimal() -> None:
    text = "Inflation stood at 5. 5 percent."
    assert split_sentences(text, ABBREVIATIONS) == [text]


def test_sentence_may_end_with_a_decimal() -> None:
    assert split_sentences("Growth was 4.5. The rate rose.", ABBREVIATIONS) == [
        "Growth was 4.5.",
        "The rate rose.",
    ]


def test_plain_sentences_split() -> None:
    assert split_sentences("The rate rose. Inflation fell!", ABBREVIATIONS) == [
        "The rate rose.",
        "Inflation fell!",
    ]


def test_no_split_before_lowercase() -> None:
    text = "The U.S. economy slowed."
    assert split_sentences(text, ABBREVIATIONS) == [text]


def test_closing_quote_stays_with_its_sentence() -> None:
    assert split_sentences('It said "rates will rise." Markets moved.', ABBREVIATIONS) == [
        'It said "rates will rise."',
        "Markets moved.",
    ]


# Paragraph numbers (repair)


def test_numbered_paragraphs_do_not_become_sentences() -> None:
    result = segments(
        "12. The policy rate was raised today.\n13. Inflation fell sharply this year.\n"
    )
    assert [(s.para_id, s.text) for s in result] == [
        (12, "The policy rate was raised today."),
        (13, "Inflation fell sharply this year."),
    ]


def test_number_alone_on_its_line_is_a_paragraph_id() -> None:
    result = segments("12.\nThe policy rate was raised by the bank.\n")
    assert [(s.para_id, s.text) for s in result] == [
        (12, "The policy rate was raised by the bank.")
    ]


def test_wrapped_lines_join_and_keep_the_paragraph_id() -> None:
    result = segments("7. The policy rate\nwas raised today by the bank. It will\nstay there.\n")
    assert [(s.para_id, s.text) for s in result] == [
        (7, "The policy rate was raised today by the bank."),
        (7, "It will stay there."),
    ]


def test_year_at_line_start_is_not_a_paragraph_number() -> None:
    result = segments("Prices rose sharply in\n2024. Growth slowed down a lot.\n")
    assert [(s.para_id, s.text) for s in result] == [
        (None, "Prices rose sharply in 2024."),
        (None, "Growth slowed down a lot."),
    ]


def test_text_before_the_first_number_has_no_paragraph_id() -> None:
    result = segments("Monetary Policy for 2024/25\n1. The primary objective is price stability.\n")
    assert [s.para_id for s in result] == [None, 1]


# Hard breaks and pages


def test_blank_line_is_a_hard_break() -> None:
    text = (
        "The policy rate will be raised.\n\nRaise CRR\n\nImplemented\n\n"
        "Inflation is expected to remain moderate.\n"
    )
    assert [s.text for s in segments(text)] == [
        "The policy rate will be raised.",
        "Raise CRR",
        "Implemented",
        "Inflation is expected to remain moderate.",
    ]


def test_sentence_continues_across_a_page_break() -> None:
    (segment,) = segments("The policy rate will\n\fbe raised by the bank today.\n\f")
    assert segment.text == "The policy rate will be raised by the bank today."
    assert (segment.page_start, segment.page_end) == (1, 2)


# Filtering: prose and debris


def test_debris_is_separated_not_dropped() -> None:
    text = "Table 3\n\n1435.14 2210.50 18.6\n\nThe policy rate was raised to curb inflation.\n"
    assert [(s.text, s.is_prose) for s in segments(text)] == [
        ("Table 3", False),
        ("1435.14 2210.50 18.6", False),
        ("The policy rate was raised to curb inflation.", True),
    ]


@pytest.mark.parametrize(
    ("text", "count"),
    [
        ("Rs. 1435.14 billion", 2),
        ("inter-bank rate's level", 3),
        ("COVID-19 cases rose", 2),
        ("(a) S.N. 2024/25", 1),
    ],
)
def test_alphabetic_words(text: str, count: int) -> None:
    assert alphabetic_words(text) == count


def test_prose_threshold_is_inclusive() -> None:
    five, four = "one two three four five.", "one two three four."
    assert [s.is_prose for s in segment_text(f"{five}\n\n{four}\n", [], 5, [])] == [True, False]


# Suspected splices: counted, never edited


def test_status_phrase_mid_sentence_is_a_suspected_splice() -> None:
    text = "The duration of repayment on a) Implemented by issuing circular."
    assert suspected_splice(text, PHRASES)


@pytest.mark.parametrize(
    "text",
    [
        "These measures have been implemented.",
        "Implemented by issuing a circular in July.",
        "The provision was partially implemented last year.",
    ],
)
def test_ordinary_use_is_not_a_splice(text: str) -> None:
    assert not suspected_splice(text, PHRASES)


def test_splice_is_flagged_but_text_kept() -> None:
    text = "The duration of repayment on a) Implemented by issuing circular.\n"
    (segment,) = segments(text)
    assert segment.suspected_splice
    assert segment.text == text.strip()

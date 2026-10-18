"""Tests for segmentation: repair (paragraph numbers), splitting, then filtering."""

from pathlib import Path

import pytest

from nrbnlp.config import load_config
from nrbnlp.segmentation import (
    HeadingRules,
    alphabetic_words,
    outline,
    running_lines,
    segment_text,
    split_sentences,
    suspected_splice,
)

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


# List markers start a segment


def test_list_marker_starts_the_next_item() -> None:
    text = "a. The repayment period will be extended b. The interest rate will be cut."
    assert split_sentences(text, ABBREVIATIONS) == [
        "a. The repayment period will be extended",
        "b. The interest rate will be cut.",
    ]


def test_list_marker_after_a_full_stop() -> None:
    text = "a. The repayment period will be extended. b. The interest rate will be cut."
    assert split_sentences(text, ABBREVIATIONS) == [
        "a. The repayment period will be extended.",
        "b. The interest rate will be cut.",
    ]


def test_roman_list_marker_starts_the_next_item() -> None:
    assert split_sentences("i. Raise the rate ii. Cut the ratio.", ABBREVIATIONS) == [
        "i. Raise the rate",
        "ii. Cut the ratio.",
    ]


# Running headers and footers


def test_running_lines_ignore_digits_and_need_enough_pages() -> None:
    pages = [
        ["9 Nepal Rastra Bank", "body one", "middle", "9"],
        ["10 Nepal Rastra Bank", "body two", "middle", "10"],
        ["11 Nepal Rastra Bank", "body three", "middle", "11"],
        ["Only twice", "x"],
        ["Only twice", "y"],
    ]
    found = running_lines(pages, depth=1, min_pages=3)
    assert found == {"# Nepal Rastra Bank", "#"}


def test_running_lines_only_look_at_page_edges() -> None:
    pages = [["top", "repeated", "repeated", "repeated", "bottom"]] * 3
    assert "repeated" not in running_lines(pages, depth=1, min_pages=3)


def test_running_header_is_lifted_out_of_a_sentence() -> None:
    text = (
        "Inflation was contained last year by the bank.\nThe policy rate will\n\f"
        "9 Nepal Rastra Bank\nbe raised by the bank this year.\n\f"
        "10 Nepal Rastra Bank\nGrowth is expected to pick up soon.\n\f"
        "11 Nepal Rastra Bank\nCredit to the private sector will grow.\n\f"
    )
    result = segment_text(
        text, ABBREVIATIONS, 5, PHRASES, header_footer_lines=2, min_running_pages=3
    )
    texts = [s.text for s in result]
    assert "The policy rate will be raised by the bank this year." in texts
    headers = [s for s in result if s.header_footer]
    assert [s.text for s in headers] == [
        "9 Nepal Rastra Bank",
        "10 Nepal Rastra Bank",
        "11 Nepal Rastra Bank",
    ]
    assert not any(s.is_prose for s in headers)
    # Reading order: the header follows the sentence it interrupted.
    assert (
        texts.index("9 Nepal Rastra Bank")
        == texts.index("The policy rate will be raised by the bank this year.") + 1
    )


def test_paragraph_number_at_page_top_is_not_a_running_header() -> None:
    bodies = {
        11: "Banks will lend more to small farmers.",
        12: "The cash reserve ratio stays unchanged.",
        13: "Inflation is projected to ease gradually.",
    }
    text = "".join(f"9 Nepal Rastra Bank\n{n}.\n{body}\n\f" for n, body in bodies.items())
    result = segment_text(
        text, ABBREVIATIONS, 5, PHRASES, header_footer_lines=2, min_running_pages=3
    )
    assert [(s.para_id, s.text) for s in result if s.is_prose] == list(bodies.items())
    assert [s.text for s in result if s.header_footer] == ["9 Nepal Rastra Bank"] * 3


def test_long_running_header_is_still_debris() -> None:
    bodies = ["The economy grew steadily over the year.", "Exports rose", "Imports fell"]
    text = "".join(f"Monetary Policy for Fiscal Year 2014/15\n{body}\n\f" for body in bodies)
    result = segment_text(
        text, ABBREVIATIONS, 5, PHRASES, header_footer_lines=1, min_running_pages=3
    )
    assert [(s.text, s.header_footer, s.is_prose) for s in result][:2] == [
        ("Monetary Policy for Fiscal Year 2014/15", True, False),
        ("The economy grew steadily over the year.", False, True),
    ]


# Rotated pages


def test_segments_from_rotated_pages_are_debris() -> None:
    text = (
        "The policy rate was raised to curb inflation.\n\f"
        "Objectives Programs Implementation Status of the stabilization fund program\n\f"
    )
    result = segment_text(text, ABBREVIATIONS, 5, PHRASES, rotated_pages={2})
    assert [(s.is_prose, s.rotated) for s in result] == [(True, False), (False, True)]


def test_sentence_running_onto_a_rotated_page_is_debris() -> None:
    text = "The policy rate will\n\fbe raised by the bank this year.\n\f"
    (segment,) = segment_text(text, ABBREVIATIONS, 5, PHRASES, rotated_pages={2})
    assert segment.rotated and not segment.is_prose


# Sections from the statements' own headings

RULES = HeadingRules(max_words=12, max_lines=3, max_paragraph_gap=3)

# Page 1 is front matter with the table of contents. Pages 2 and 3 are the body, each
# under a running header. Page 4 is back matter, whose numbered table rows restart at 1.
STATEMENT = (
    "Monetary Policy for 2030/31\n"
    "Table of Contents\n"
    "Background ........ 1\n"
    "Status of Sectoral Credit and Concessional Lending ........ 2\n"
    "Review of Monetary Policy for Fiscal Year 2029/30 ........ 2\n"
    "Monetary Policy Stance 3\n"
    "Appendix 1: Projection of Monetary Survey 5\n\f"
    "Nepal Rastra Bank\n"
    "Monetary Policy for 2030/31\n"
    "Background\n"
    "1. The bank sets its monetary policy every year.\n"
    "2. Growth was slow. Inflation stayed high in the\n"
    "review year.\n"
    "Status of Sectoral Credit and Concessional\n"
    "Lending\n"
    "3. Credit grew fast during the year. Lending to firms hit by COVID-\n"
    "19. Such lending will be reduced gradually.\n"
    "Review of Monetary Policy for\n"
    "Fiscal Year 2029/30\n"
    "4. The policy of last year was implemented as planned.\n"
    "Note: Figures Are Provisional\n"
    "Lastly,\n"
    "5. The bank thanks all the stakeholders for their support.\n\f"
    "Nepal Rastra Bank\n"
    "Monetary Policy Stance\n"
    "6. The stance of monetary policy will remain cautious this year.\n\f"
    "Appendix 1\n"
    "Projection of Monetary Survey\n"
    "1. Foreign Assets, Net 120.5\n"
    "Percent\n"
    "2. Net Domestic Assets 30.1\n"
)


def statement_outline():
    return outline(STATEMENT, RULES, header_footer_lines=1, min_running_pages=2)


def test_headings_are_the_lines_before_numbered_paragraphs() -> None:
    found = statement_outline()
    assert [(h.text, h.paragraph, h.page) for h in found.headings] == [
        ("Monetary Policy for 2030/31", 1, 2),
        ("Background", 1, 2),
        ("Status of Sectoral Credit and Concessional Lending", 3, 2),
        ("Review of Monetary Policy for Fiscal Year 2029/30", 4, 2),
        ("Lastly", 5, 2),
        ("Monetary Policy Stance", 6, 3),
    ]
    assert [h.section_id for h in found.headings] == [1, 2, 3, 4, 5, 6]
    assert found.body_end_page == 3


def test_headings_are_checked_against_the_contents() -> None:
    flags = {h.text: h.in_contents for h in statement_outline().headings}
    assert flags == {
        "Monetary Policy for 2030/31": False,
        "Background": True,
        # Joined across two lines because the contents list them as one entry.
        "Status of Sectoral Credit and Concessional Lending": True,
        # Joined because the first line ends in "for"; the year survives the parse.
        "Review of Monetary Policy for Fiscal Year 2029/30": True,
        "Lastly": False,
        "Monetary Policy Stance": True,
    }
    without = outline(STATEMENT.split("\f", 1)[1], RULES, 1, 2)
    assert {h.in_contents for h in without.headings} == {None}


def test_lines_that_are_not_headings() -> None:
    texts = {h.text for h in statement_outline().headings}
    # A running header, a line with a colon, contents entries, and back matter lines
    # before a table row that restarts the numbering at 1 are never headings.
    assert "Nepal Rastra Bank" not in texts
    assert not any(":" in text for text in texts)
    assert "Projection of Monetary Survey" not in texts and "Percent" not in texts


def test_a_wrapped_number_does_not_continue_the_numbering() -> None:
    # "COVID-" wrapping onto "19." is not paragraph 19, so paragraph 4 still counts.
    assert 4 in [h.paragraph for h in statement_outline().headings]


def test_heading_lines_are_limited_in_words_and_number() -> None:
    long = "A Heading With Far Too Many Words In It To Count As A Heading Here"
    found = outline(f"{long}\n1. The bank sets its policy every year.\n", RULES)
    assert found.headings == ()
    stacked = "One\nTwo\nThree\nFour\n1. The bank sets its policy every year.\n"
    assert [h.text for h in outline(stacked, RULES).headings] == ["Two", "Three", "Four"]


def test_sections_label_segments_and_change_nothing_else() -> None:
    plain = segment_text(STATEMENT, ABBREVIATIONS, 5, PHRASES, header_footer_lines=1,
                         min_running_pages=2)  # fmt: skip
    labelled = segment_text(STATEMENT, ABBREVIATIONS, 5, PHRASES, header_footer_lines=1,
                            min_running_pages=2, sections=statement_outline())  # fmt: skip
    assert [(s.text, s.para_id, s.is_prose) for s in plain] == [
        (s.text, s.para_id, s.is_prose) for s in labelled
    ]
    assert all(s.section_id is None for s in plain)
    section = {s.text: s.section for s in labelled}
    assert section["The bank sets its monetary policy every year."] == "Background"
    assert section["Credit grew fast during the year."] == (
        "Status of Sectoral Credit and Concessional Lending"
    )
    assert section["Status of Sectoral Credit and Concessional Lending"] == (
        "Status of Sectoral Credit and Concessional Lending"
    )
    assert section["The stance of monetary policy will remain cautious this year."] == (
        "Monetary Policy Stance"
    )
    # Front matter before the first heading and back matter after the body have none.
    outside = {s.page_start for s in labelled if s.section_id is None and not s.header_footer}
    assert outside == {1, 4}
    assert all(s.section_id is None for s in labelled if s.page_start in (1, 4))

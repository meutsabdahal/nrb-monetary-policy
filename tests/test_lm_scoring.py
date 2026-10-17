"""Tests for Loughran-McDonald dictionary loading and scoring."""

import math
from pathlib import Path

import pytest

from nrbnlp.lm_scoring import CATEGORIES, load_dictionary, score, words

# Toy word lists covering every category, a word in two of them and a word in none.
TOY = {
    "Uncertainty": frozenset({"MAY", "COULD", "RISK"}),
    "Strong_Modal": frozenset({"WILL", "MUST"}),
    "Weak_Modal": frozenset({"MAY", "COULD"}),
    "Negative": frozenset({"LOSS", "DECLINE"}),
    "Positive": frozenset({"GAIN"}),
    "Litigious": frozenset({"LAWSUIT"}),
    "Constraining": frozenset({"REQUIRED"}),
}

# Thirty words in four segments, a third of them stopwords (the, and, it, a, no).
TOY_SEGMENTS = [
    "The Bank will act, and it must act now.",  # 9 words: will, must
    "Inflation may rise; risk could persist and may remain.",  # 9: may, risk, could, may
    "A loss, a decline and a gain were required.",  # 9: loss, decline, gain, required
    "No lawsuit followed.",  # 3: lawsuit
]


# Words


def test_words_keep_stopwords() -> None:
    assert words("It may be that the rate will rise.") == [
        "IT",
        "MAY",
        "BE",
        "THAT",
        "THE",
        "RATE",
        "WILL",
        "RISE",
    ]


def test_words_split_hyphens_keep_apostrophes_and_drop_numbers() -> None:
    assert words("NRB's mid-May rate of 5.5 percent, the bank’s 2024 target") == [
        "NRB'S",
        "MID",
        "MAY",
        "RATE",
        "OF",
        "PERCENT",
        "THE",
        "BANK'S",
        "TARGET",
    ]


# Scores


def test_proportions_on_toy_text() -> None:
    row = score(TOY_SEGMENTS, TOY)
    assert row["total_words"] == 30  # 20 if the stopwords had been dropped
    expected = {
        "uncertainty": 4,
        "strong_modal": 2,
        "weak_modal": 3,
        "negative": 2,
        "positive": 1,
        "litigious": 1,
        "constraining": 1,
    }
    for name, count in expected.items():
        assert row[f"{name}_count"] == count, name
        assert row[f"{name}_prop"] == pytest.approx(count / 30), name
    assert row["modal_confidence"] == pytest.approx(2 / 5)


def test_columns_follow_category_order() -> None:
    names = [category.lower() for category in CATEGORIES]
    assert list(score(TOY_SEGMENTS, {c: TOY[c] for c in CATEGORIES})) == [
        "total_words",
        *[f"{name}_{kind}" for name in names for kind in ("count", "prop")],
        "modal_confidence",
    ]


def test_matching_ignores_case() -> None:
    row = score(["MAY may May"], TOY)
    assert row["weak_modal_count"] == 3


def test_modal_confidence_is_nan_without_modals() -> None:
    row = score(["A loss and a gain."], TOY)
    assert row["strong_modal_count"] == row["weak_modal_count"] == 0
    assert math.isnan(row["modal_confidence"])


def test_proportions_are_nan_without_words() -> None:
    row = score(["12.5 30"], TOY)
    assert row["total_words"] == 0
    assert math.isnan(row["uncertainty_prop"])


# Dictionary


def write_dictionary(path: Path, rows: list[str]) -> Path:
    header = "Word,Seq_num," + ",".join(CATEGORIES) + ",Source"
    path.write_text("\n".join([header, *rows]) + "\n", encoding="utf-8")
    return path


def test_any_non_zero_value_puts_a_word_in_a_category(tmp_path: Path) -> None:
    # Columns: Uncertainty, Strong_Modal, Weak_Modal, Negative, Positive, Litigious,
    # Constraining. A positive value is the year a word joined, a negative one the
    # year it was dropped.
    path = write_dictionary(
        tmp_path / "lm.csv",
        [
            "MAY,1,2009,0,2009,0,0,0,0,x",
            "EFFECTIVE,2,0,0,0,0,-2020,0,0,x",
            "BANK,3,0,0,0,0,0,0,0,x",
            "NULL,4,0,0,0,2014,0,0,0,x",
        ],
    )
    dictionary = load_dictionary(path)
    assert list(dictionary) == list(CATEGORIES)
    assert dictionary["Uncertainty"] == dictionary["Weak_Modal"] == {"MAY"}
    assert dictionary["Positive"] == {"EFFECTIVE"}
    assert dictionary["Negative"] == {"NULL"}  # the word NULL, not a missing value
    assert all("BANK" not in members for members in dictionary.values())


def test_missing_category_column_raises(tmp_path: Path) -> None:
    path = tmp_path / "lm.csv"
    path.write_text("Word,Uncertainty\nMAY,2009\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Strong_Modal"):
        load_dictionary(path)

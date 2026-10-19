"""Tests for Loughran-McDonald dictionary loading and scoring."""

import importlib.util
import math
import random
import sys
from pathlib import Path

import pandas as pd
import pytest
import yaml

from nrbnlp.lm_scoring import (
    CATEGORIES,
    MayMonth,
    category_counts,
    load_dictionary,
    may_month_rule,
    month_reasons,
    score,
    words,
)
from nrbnlp.registry import COLUMNS, write_registry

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

# The LM rules as config sets them, for the other tests' configs, and the month rule.
LM_RULES = {
    "positive_years_only": True,
    "exclude_may_month": True,
    "may_month": {"preceded_by": ["mid-"], "digit_window": 2},
}
RULE = MayMonth(preceded_by=("mid-",), digit_window=2)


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
    row = score(TOY_SEGMENTS, TOY, may_month=RULE)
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
    assert list(score(TOY_SEGMENTS, {c: TOY[c] for c in CATEGORIES}, may_month=RULE)) == [
        "total_words",
        *[f"{name}_{kind}" for name in names for kind in ("count", "prop")],
        "modal_confidence",
        "may_month_count",
    ]


def test_matching_ignores_case() -> None:
    row = score(["MAY may May"], TOY, may_month=RULE)
    assert row["weak_modal_count"] == 3


def test_modal_confidence_is_nan_without_modals() -> None:
    row = score(["A loss and a gain."], TOY, may_month=RULE)
    assert row["strong_modal_count"] == row["weak_modal_count"] == 0
    assert math.isnan(row["modal_confidence"])


def test_proportions_are_nan_without_words() -> None:
    row = score(["12.5 30"], TOY, may_month=RULE)
    assert row["total_words"] == 0
    assert math.isnan(row["uncertainty_prop"])


# Dictionary


def write_dictionary(path: Path, rows: list[str]) -> Path:
    header = "Word,Seq_num," + ",".join(CATEGORIES) + ",Source"
    path.write_text("\n".join([header, *rows]) + "\n", encoding="utf-8")
    return path


# Columns: Uncertainty, Strong_Modal, Weak_Modal, Negative, Positive, Litigious,
# Constraining. A positive value is the year a word joined, a negative one the year LM
# removed it.
ROWS = [
    "MAY,1,2009,0,2009,0,0,0,0,x",
    "EFFECTIVE,2,0,0,0,0,-2020,0,0,x",
    "BANK,3,0,0,0,0,0,0,0,x",
    "NULL,4,0,0,0,2014,0,0,0,x",
    "GAIN,5,0,0,0,0,2009,0,0,x",
]


def test_only_a_positive_year_puts_a_word_in_a_category(tmp_path: Path) -> None:
    path = write_dictionary(tmp_path / "lm.csv", ROWS)
    dictionary = load_dictionary(path, positive_years_only=True)
    assert list(dictionary) == list(CATEGORIES)
    assert dictionary["Uncertainty"] == dictionary["Weak_Modal"] == {"MAY"}
    # EFFECTIVE, removed from Positive in 2020, is in no category.
    assert dictionary["Positive"] == {"GAIN"}
    assert all("EFFECTIVE" not in members for members in dictionary.values())
    assert dictionary["Negative"] == {"NULL"}  # the word NULL, not a missing value
    assert all("BANK" not in members for members in dictionary.values())


def test_a_removed_word_no_longer_scores(tmp_path: Path) -> None:
    path = write_dictionary(tmp_path / "lm.csv", ROWS)
    text = ["The measures were effective and a gain."]
    positive = score(text, load_dictionary(path, positive_years_only=True), may_month=RULE)
    assert positive["positive_count"] == 1  # gain only
    before = score(text, load_dictionary(path, positive_years_only=False), may_month=RULE)
    assert before["positive_count"] == 2  # the non-zero rule of 2026-10-17


def test_missing_category_column_raises(tmp_path: Path) -> None:
    path = tmp_path / "lm.csv"
    path.write_text("Word,Uncertainty\nMAY,2009\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Strong_Modal"):
        load_dictionary(path, positive_years_only=True)


# The month "may"


def month(text: str) -> list[str]:
    """The reason of each MAY word in text, in order."""
    return [r for w, r in zip(words(text), month_reasons(text, RULE), strict=True) if w == "MAY"]


@pytest.mark.parametrize(
    ("text", "reasons"),
    [
        ("Inflation eased by mid-May 2020.", ["after mid-; number within 2 tokens"]),
        ("Prices rose until Mid-May.", ["after mid-"]),
        ("The decision of 15 May was final.", ["number within 2 tokens"]),
        ("As of May 2020, deposits grew.", ["number within 2 tokens"]),
        ("On 29th May the Bank acted.", ["number within 2 tokens"]),  # 29, th, May
        ("It was decided on 15 of May.", ["number within 2 tokens"]),
        ("Inflation may reach 7 percent.", ["number within 2 tokens"]),  # the rule errs
        ("May the economy grow.", [""]),
        ("Inflation may rise later in 2020.", [""]),  # 2020 is three tokens after
        ("It was 15 percent, and may rise.", [""]),  # 15 is three tokens before
        ("Pressure may persist amid-May rains.", ["", ""]),  # amid- is not mid-
    ],
)
def test_month_rule(text: str, reasons: list[str]) -> None:
    assert month(text) == reasons


def test_month_rule_reasons_follow_words() -> None:
    text = "The 2019 rate may rise by mid-May."
    assert len(month_reasons(text, RULE)) == len(words(text))
    assert month_reasons(text, MayMonth(preceded_by=(), digit_window=1)) == [""] * 7


def test_month_may_is_a_word_in_no_category() -> None:
    texts = ["Inflation may rise.", "Deposits grew until mid-May.", "The meeting of 15 May."]
    row = score(texts, TOY, may_month=RULE)
    assert row["total_words"] == 12  # every may is still a word
    assert row["uncertainty_count"] == row["weak_modal_count"] == 1
    assert row["may_month_count"] == 2
    without = score(texts, TOY, may_month=None)
    assert without["uncertainty_count"] == without["weak_modal_count"] == 3
    assert without["may_month_count"] == 0


def test_category_counts_match_score() -> None:
    total, counts = category_counts("Growth may slow by mid-May 2020.", TOY, RULE)
    assert total == 6 and counts["Uncertainty"] == counts["Weak_Modal"] == 1


def test_may_month_rule_from_config() -> None:
    assert may_month_rule(LM_RULES) == RULE
    assert may_month_rule({**LM_RULES, "exclude_may_month": False}) is None


# The "may" check (scripts/06b_lm_may_check.py), on a temporary project.

# (para_id, is_prose, text): every "may" here, the rule's verdict on it, and in the body.
MAY_ROWS = [
    (None, True, "Released by the Bank in mid-May 2030 for the year."),  # month, front matter
    (1, True, "Inflation may rise this year and may fall later on."),  # modal, modal
    (1, True, "The figures of 15 May show growth in deposits."),  # month
    (1, False, "May 2030 June 2030"),  # debris, never sampled
    (1, True, "Growth eased this year, but may recover soon."),  # modal
    (1, True, "No modal verb at all in this sentence."),
]


def load_may_check():
    path = Path(__file__).parent.parent / "scripts" / "06b_lm_may_check.py"
    spec = importlib.util.spec_from_file_location("lm_may_check", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def make_may_project(root: Path, sample_size: int, digit_window: int = 2) -> Path:
    for folder in ("config", "interim"):
        (root / folder).mkdir(exist_ok=True)
    pd.DataFrame(
        {
            "doc_id": "mp_a",
            "seg_id": range(1, len(MAY_ROWS) + 1),
            "para_id": pd.array([r[0] for r in MAY_ROWS], dtype="Int64"),
            "text": [r[2] for r in MAY_ROWS],
            "is_prose": [r[1] for r in MAY_ROWS],
            "section_id": pd.array([None if r[0] is None else 1 for r in MAY_ROWS], dtype="Int64"),
            "section": pd.array(["Review" if r[0] else None for r in MAY_ROWS], dtype="string"),
        }
    ).to_parquet(root / "interim" / "mp_a.segments.parquet", index=False)
    rows = []
    for doc_id, status in (("mp_gone", "unavailable"), ("mp_a", "available")):
        row = dict.fromkeys(COLUMNS, "")
        row.update(doc_id=doc_id, fy_bs="2030/31", pdf_status=status)
        if status == "unavailable":
            row["pdf_status_reason"] = "no PDF"
        rows.append(row)
    write_registry(rows, root / "registry.csv", overwrite=True)
    values = {
        "paths": {"interim": "interim"},
        "registry": {"path": "registry.csv"},
        "segmentation": {"segments_name": "{doc_id}.segments.parquet"},
        "lm": {
            **LM_RULES,
            "may_month": {"preceded_by": ["mid-"], "digit_window": digit_window},
            "may_check": {"path": "reports/may.csv", "sample_size": sample_size, "seed": 1},
        },
    }
    config = root / "config" / "config.yaml"
    config.write_text(yaml.safe_dump(values), encoding="utf-8")
    return config


def run_may_check(monkeypatch, config: Path) -> int:
    monkeypatch.setattr(sys, "argv", ["06b_lm_may_check.py", "--config", str(config)])
    return load_may_check().main()


def test_may_check_draws_a_seeded_sample_of_prose_mays(tmp_path, monkeypatch, capsys):
    config = make_may_project(tmp_path, sample_size=3)
    assert run_may_check(monkeypatch, config) == 0
    sample = pd.read_csv(tmp_path / "reports" / "may.csv", keep_default_na=False)
    assert list(sample.columns) == load_may_check().COLUMNS
    # The population, in segment and word order: seg 1, seg 2 (twice), seg 3, seg 5.
    population = [(1, 6), (2, 1), (2, 7), (3, 4), (5, 5)]
    drawn = sorted(random.Random(1).sample(range(5), 3))
    assert list(zip(sample["seg_id"], sample["word_index"], strict=True)) == [
        population[i] for i in drawn
    ]
    assert set(sample["judgement"]) == {""}
    out = capsys.readouterr().out
    assert '5 "may" words in prose, 4 in the body; the rule calls 2 the month' in out
    assert out.count("mp_gone") == 1


def test_may_check_rows_and_evaluation(tmp_path, monkeypatch, capsys):
    config = make_may_project(tmp_path, sample_size=50)
    assert run_may_check(monkeypatch, config) == 0
    path = tmp_path / "reports" / "may.csv"
    sample = pd.read_csv(path, keep_default_na=False)
    assert len(sample) == 5  # all of them, fewer than sample_size
    first = sample.iloc[0]
    assert (first["as_written"], first["in_body"], first["rule_verdict"]) == ("May", False, "month")
    assert first["rule_reason"] == "after mid-; number within 2 tokens"
    assert first["context"] == "Released by the Bank in mid-[May] 2030 for the year"
    assert first["sentence"] == MAY_ROWS[0][2]
    assert list(sample["rule_verdict"]) == ["month", "modal", "modal", "month", "modal"]

    # Unjudged: the file is kept and nothing is computed.
    before = path.read_bytes()
    assert run_may_check(monkeypatch, config) == 1
    assert "5 of 5 rows have no judgement yet" in capsys.readouterr().err
    assert path.read_bytes() == before

    # One false month (15 May judged modal) and one missed month (seg 5 judged month).
    sample["judgement"] = ["month", "modal", "modal", " Modal", "month"]
    sample.to_csv(path, index=False)
    assert run_may_check(monkeypatch, config) == 0
    out = capsys.readouterr().out
    assert "all: 5 rows, precision 0.500, recall 0.500" in out
    assert "body: 4 rows, precision 0.000, recall 0.000" in out


def test_may_check_refuses_bad_judgements_and_a_changed_rule(tmp_path, monkeypatch, capsys):
    config = make_may_project(tmp_path, sample_size=50)
    assert run_may_check(monkeypatch, config) == 0
    path = tmp_path / "reports" / "may.csv"
    sample = pd.read_csv(path, keep_default_na=False)
    sample["judgement"] = ["month", "modal", "modal", "maybe", "modal"]
    sample.to_csv(path, index=False)
    assert run_may_check(monkeypatch, config) == 1
    assert "must be month or modal, not maybe" in capsys.readouterr().err
    sample["judgement"] = ["month", "modal", "modal", "month", "modal"]
    sample.to_csv(path, index=False)
    # "15 May" is no month with a window of 0 tokens.
    config = make_may_project(tmp_path, sample_size=50, digit_window=0)
    assert run_may_check(monkeypatch, config) == 1
    assert "the rule changed after the sample was drawn" in capsys.readouterr().err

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
    word_hits,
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
    "may_month": {
        "preceded_by": ["mid-"],
        "digit_window": 2,
        "digits_for_lower_case": False,
        "capitalised_not_first": True,
    },
}
RULE = MayMonth(
    preceded_by=("mid-",), digit_window=2, digits_for_lower_case=False, capitalised_not_first=True
)
CAPITAL = "capitalised, not the first word"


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
    row = score(["MAY may May"], TOY, may_month=None)
    assert row["weak_modal_count"] == 3
    # With the month rule, the capitalised "May" after the first word is the month.
    assert score(["MAY may May"], TOY, may_month=RULE)["weak_modal_count"] == 2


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
        ("Inflation eased by mid-May 2020.", [f"after mid-; number within 2 tokens; {CAPITAL}"]),
        ("Prices rose until Mid-May.", [f"after mid-; {CAPITAL}"]),
        ("Prices rose until mid-may.", ["after mid-"]),
        ("The decision of 15 May was final.", [f"number within 2 tokens; {CAPITAL}"]),
        ("As of May 2020, deposits grew.", [f"number within 2 tokens; {CAPITAL}"]),
        ("On 29th May the Bank acted.", [f"number within 2 tokens; {CAPITAL}"]),  # 29, th, May
        ("It was decided on 15 of May.", [f"number within 2 tokens; {CAPITAL}"]),
        ("May 15 was the date.", ["number within 2 tokens"]),  # the first word
        ("Inflation may reach 7 percent.", [""]),  # lower case: a number does not count
        ("Prices rose in May and June.", [CAPITAL]),
        ("January February March April May June", [CAPITAL]),  # a month-header row
        ("THE BANK MAY ACT.", [CAPITAL]),  # an upper-case first letter is capitalised
        ("Deposits grew. May the trend last.", [CAPITAL]),  # the rule errs: not the segment's start
        ("May the economy grow.", [""]),  # the segment's first word
        ("Inflation may rise later in 2020.", [""]),  # 2020 is three tokens after
        ("It was 15 percent, and may rise.", [""]),  # 15 is three tokens before
        ("Pressure may persist amid-may rains.", ["", ""]),  # amid- is not mid-
    ],
)
def test_month_rule(text: str, reasons: list[str]) -> None:
    assert month(text) == reasons


def test_month_rule_without_the_capital_condition() -> None:
    rule = MayMonth(
        preceded_by=("mid-",), digit_window=2, digits_for_lower_case=False,
        capitalised_not_first=False,
    )  # fmt: skip
    reasons = month_reasons("Prices rose in May, and mid-May 2020.", rule)
    assert [r for r in reasons if r] == ["after mid-; number within 2 tokens"]


def test_numbers_make_a_lower_case_may_a_month_only_when_configured() -> None:
    text = "Of 25 companies, 1 may not comply, and in 2020 it may fail."
    assert month(text) == ["", ""]
    rule = MayMonth(
        preceded_by=("mid-",), digit_window=2, digits_for_lower_case=True,
        capitalised_not_first=True,
    )  # fmt: skip
    reasons = month_reasons(text, rule)
    assert [r for w, r in zip(words(text), reasons, strict=True) if w == "MAY"] == [
        "number within 2 tokens",
        "number within 2 tokens",
    ]


def test_month_rule_reasons_follow_words() -> None:
    text = "The 2019 rate may rise by mid-May."
    assert len(month_reasons(text, RULE)) == len(words(text))
    rule = MayMonth(
        preceded_by=(), digit_window=1, digits_for_lower_case=True, capitalised_not_first=False
    )
    assert month_reasons(text, rule) == [""] * 7


def test_month_may_is_a_word_in_no_category() -> None:
    texts = [
        "Inflation may rise.",
        "Deposits grew until mid-May.",
        "The meeting of 15 May.",
        "Prices rose in May.",
    ]
    row = score(texts, TOY, may_month=RULE)
    assert row["total_words"] == 16  # every may is still a word
    assert row["uncertainty_count"] == row["weak_modal_count"] == 1
    assert row["may_month_count"] == 3
    without = score(texts, TOY, may_month=None)
    assert without["uncertainty_count"] == without["weak_modal_count"] == 4
    assert without["may_month_count"] == 0


def test_category_counts_match_score() -> None:
    total, counts = category_counts("Growth may slow by mid-May 2020.", TOY, RULE)
    assert total == 6 and counts["Uncertainty"] == counts["Weak_Modal"] == 1


def test_word_hits_sum_to_the_category_count() -> None:
    texts = ["Risk may rise; risk could persist.", "Exports grew in May 2020."]
    hits = word_hits(texts, TOY["Uncertainty"], RULE)
    assert hits == {"RISK": 2, "MAY": 1, "COULD": 1}  # the month May is not a hit
    assert sum(hits.values()) == score(texts, TOY, may_month=RULE)["uncertainty_count"]


def test_may_month_rule_from_config() -> None:
    assert may_month_rule(LM_RULES) == RULE
    assert may_month_rule({**LM_RULES, "exclude_may_month": False}) is None


# The "may" check (scripts/06b_lm_may_check.py), on a temporary project.

# mp_a's segments, (para_id, is_prose, text), with each "may"'s verdict under RULE.
MAY_ROWS = [
    (None, True, "Released by the Bank in mid-May 2030 for the year."),  # month, front matter
    (1, True, "Inflation may rise this year and may fall later on."),  # modal, modal
    (1, True, "The figures of 15 May show growth in deposits."),  # month
    (1, False, "May 2030 June 2030"),  # debris, never sampled
    (1, True, "Growth eased this year, but may recover soon."),  # modal
    (1, True, "Prices rose in May and June this year."),  # month
    (1, True, "May the economy grow faster next year."),  # modal
]
# Every "may" of mp_a's prose as (seg_id, word_index), in order, and its verdict.
MAY_POPULATION = [(1, 6), (2, 1), (2, 6), (3, 3), (5, 5), (6, 3), (7, 0)]
MAY_VERDICTS = ["month", "modal", "modal", "month", "modal", "month", "modal"]
# mp_b is a lexicon_test statement: its "may" is never sampled.
HELD_OUT_ROWS = [(1, True, "Exports fell in May and may recover this year.")]


def load_may_check():
    path = Path(__file__).parent.parent / "scripts" / "06b_lm_may_check.py"
    spec = importlib.util.spec_from_file_location("lm_may_check", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def may_segments(rows) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "seg_id": range(1, len(rows) + 1),
            "para_id": pd.array([r[0] for r in rows], dtype="Int64"),
            "text": [r[2] for r in rows],
            "is_prose": [r[1] for r in rows],
            "section_id": pd.array([None if r[0] is None else 1 for r in rows], dtype="Int64"),
            "section": pd.array(["Review" if r[0] else None for r in rows], dtype="string"),
        }
    )


def make_may_project(root: Path, per_verdict: int, capitalised: bool = True) -> Path:
    for folder in ("config", "interim"):
        (root / folder).mkdir(exist_ok=True)
    for doc_id, rows in (("mp_a", MAY_ROWS), ("mp_b", HELD_OUT_ROWS)):
        may_segments(rows).to_parquet(root / "interim" / f"{doc_id}.segments.parquet")
    registry = []
    for doc_id, status in (("mp_gone", "unavailable"), ("mp_a", "available"), ("mp_b", "x")):
        row = dict.fromkeys(COLUMNS, "")
        row.update(doc_id=doc_id, fy_bs="2030/31", pdf_status=status)
        if status == "unavailable":
            row["pdf_status_reason"] = "no PDF"
        registry.append(row)
    write_registry(registry, root / "registry.csv", overwrite=True)
    values = {
        "paths": {"interim": "interim"},
        "registry": {"path": "registry.csv"},
        "segmentation": {"segments_name": "{doc_id}.segments.parquet"},
        "splits": {"lexicon_dev": ["mp_gone", "mp_a"], "lexicon_test": ["mp_b"]},
        "lm": {
            **LM_RULES,
            "may_month": {**LM_RULES["may_month"], "capitalised_not_first": capitalised},
            "may_check": {
                "path": "reports/may.csv",
                "split": "lexicon_dev",
                "per_verdict": per_verdict,
                "seed": 1,
            },
        },
    }
    config = root / "config" / "config.yaml"
    config.write_text(yaml.safe_dump(values), encoding="utf-8")
    return config


def run_may_check(monkeypatch, config: Path) -> int:
    monkeypatch.setattr(sys, "argv", ["06b_lm_may_check.py", "--config", str(config)])
    return load_may_check().main()


def test_may_check_draws_per_verdict_from_the_split_only(tmp_path, monkeypatch, capsys):
    config = make_may_project(tmp_path, per_verdict=2)
    assert run_may_check(monkeypatch, config) == 0
    sample = pd.read_csv(tmp_path / "reports" / "may.csv", keep_default_na=False)
    assert list(sample.columns) == load_may_check().COLUMNS
    assert set(sample["doc_id"]) == {"mp_a"}  # nothing from mp_b, a lexicon_test statement
    rng = random.Random(1)
    drawn = []
    for verdict in ("month", "modal"):
        stratum = [i for i, v in enumerate(MAY_VERDICTS) if v == verdict]
        drawn += rng.sample(stratum, 2)
    expected = [MAY_POPULATION[i] for i in sorted(drawn)]
    assert list(zip(sample["seg_id"], sample["word_index"], strict=True)) == expected
    assert sorted(sample["rule_verdict"]) == ["modal", "modal", "month", "month"]
    assert set(sample["judgement"]) == {""}
    out = capsys.readouterr().out
    assert "population: 7" in out and "the rule calls 3 the month and 4 the modal" in out
    assert out.count("mp_gone") == 1


def test_may_check_rows_and_evaluation(tmp_path, monkeypatch, capsys):
    config = make_may_project(tmp_path, per_verdict=50)
    assert run_may_check(monkeypatch, config) == 0
    path = tmp_path / "reports" / "may.csv"
    sample = pd.read_csv(path, keep_default_na=False)
    # Every word, as each kind has fewer than per_verdict.
    assert list(zip(sample["seg_id"], sample["word_index"], strict=True)) == MAY_POPULATION
    assert list(sample["rule_verdict"]) == MAY_VERDICTS
    first = sample.iloc[0]
    assert (first["as_written"], first["in_body"]) == ("May", False)
    assert first["rule_reason"] == f"after mid-; number within 2 tokens; {CAPITAL}"
    assert first["context"] == "Released by the Bank in mid-[May] 2030 for the year"
    assert first["sentence"] == MAY_ROWS[0][2]

    # Unjudged: the file is kept and nothing is computed.
    before = path.read_bytes()
    assert run_may_check(monkeypatch, config) == 1
    assert "no judgement yet (judgement and user_judgement are empty)" in capsys.readouterr().err
    assert path.read_bytes() == before

    # One false month (15 May judged modal) and one missed month (seg 5 judged month).
    sample["judgement"] = ["month", "modal", "modal", " Modal", "month", "month", "modal"]
    sample.to_csv(path, index=False)
    assert run_may_check(monkeypatch, config) == 0
    out = capsys.readouterr().out
    assert "strata (population / sample): month 3 / 3, modal 4 / 4" in out
    assert "judgement, all: 7 rows, weighted precision 0.667, recall 0.667" in out
    assert "judgement, body: 6 rows, weighted precision 0.500, recall 0.500" in out
    assert "user_judgement: not filled yet" in out and "agreement" not in out


def test_may_check_weights_each_stratum_by_its_population(tmp_path, monkeypatch, capsys):
    config = make_may_project(tmp_path, per_verdict=2)
    assert run_may_check(monkeypatch, config) == 0
    path = tmp_path / "reports" / "may.csv"
    sample = pd.read_csv(path, keep_default_na=False)
    sample["judgement"] = "month"
    sample.to_csv(path, index=False)
    assert run_may_check(monkeypatch, config) == 0
    out = capsys.readouterr().out
    assert "strata (population / sample): month 3 / 2, modal 4 / 2" in out
    # Recall (2 x 3/2) / (2 x 3/2 + 2 x 4/2) = 3/7, not the sample's 2/4.
    assert "judgement, all: 4 rows, weighted precision 1.000, recall 0.429" in out


def test_may_check_refuses_bad_judgements_a_changed_rule_and_held_out_rows(
    tmp_path, monkeypatch, capsys
):
    config = make_may_project(tmp_path, per_verdict=50)
    assert run_may_check(monkeypatch, config) == 0
    path = tmp_path / "reports" / "may.csv"
    sample = pd.read_csv(path, keep_default_na=False)
    sample["judgement"] = ["month", "modal", "modal", "maybe", "modal", "month", "modal"]
    sample.to_csv(path, index=False)
    assert run_may_check(monkeypatch, config) == 1
    assert "must be month or modal, not maybe" in capsys.readouterr().err
    sample["judgement"] = MAY_VERDICTS
    sample.to_csv(path, index=False)
    # Without the capital condition, "Prices rose in May" is no month.
    config = make_may_project(tmp_path, per_verdict=50, capitalised=False)
    assert run_may_check(monkeypatch, config) == 1
    assert "the rule or the segments changed" in capsys.readouterr().err
    config = make_may_project(tmp_path, per_verdict=50)
    sample.loc[0, "doc_id"] = "mp_b"
    sample.to_csv(path, index=False)
    assert run_may_check(monkeypatch, config) == 1
    assert "rows outside splits.lexicon_dev: mp_b" in capsys.readouterr().err


def test_may_check_reports_both_passes_and_their_agreement(tmp_path, monkeypatch, capsys):
    config = make_may_project(tmp_path, per_verdict=50)
    assert run_may_check(monkeypatch, config) == 0
    path = tmp_path / "reports" / "may.csv"
    sample = pd.read_csv(path, keep_default_na=False)
    assert list(sample.columns[-2:]) == ["judgement", "user_judgement"]
    assert set(sample["user_judgement"]) == {""}
    sample["judgement"] = ["month", "modal", "modal", "modal", "month", "month", "modal"]
    sample["user_judgement"] = MAY_VERDICTS[:6] + [""]
    sample.to_csv(path, index=False)
    assert run_may_check(monkeypatch, config) == 1
    assert "user_judgement is blank in 1 of 7 rows" in capsys.readouterr().err
    # The two passes differ on rows 4 and 5 (15 May, and seg 5).
    sample["user_judgement"] = MAY_VERDICTS
    sample.to_csv(path, index=False)
    assert run_may_check(monkeypatch, config) == 0
    out = capsys.readouterr().out
    assert "user_judgement, all: 7 rows, weighted precision 1.000, recall 1.000" in out
    # Agreement 5/7; chance (3/7)^2 + (4/7)^2 = 25/49; kappa (35 - 25) / (49 - 25) = 10/24.
    assert "agreement: 5 of 7 rows (0.714), Cohen's kappa 0.417" in out
    assert "differ: mp_a seg 3 word 3: modal against month" in out
    assert "differ: mp_a seg 5 word 5: month against modal" in out


# The word shares (scripts/06c_lm_word_shares.py), on a temporary project.

# (para_id, text): seg 1 is front matter, the others are body.
SHARE_ROWS = [
    (None, "Risk weight and risk management rules were revised."),
    (1, "The risk weight was reduced and the rule was revised."),
    (1, "Growth may slow, and risks remain uncertain."),
    (1, "Prices rose in May 2020."),
]


def load_word_shares():
    path = Path(__file__).parent.parent / "scripts" / "06c_lm_word_shares.py"
    spec = importlib.util.spec_from_file_location("lm_word_shares", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def make_share_project(root: Path, words=("RISK", "RISKS", "REVISED")) -> Path:
    for folder in ("config", "interim", "processed"):
        (root / folder).mkdir(exist_ok=True)
    may_segments([(r[0], True, r[1]) for r in SHARE_ROWS]).to_parquet(
        root / "interim" / "mp_a.segments.parquet"
    )
    registry = []
    for doc_id, status in (("mp_gone", "unavailable"), ("mp_a", "available")):
        row = dict.fromkeys(COLUMNS, "")
        row.update(doc_id=doc_id, fy_bs="2030/31", pdf_status=status)
        if status == "unavailable":
            row["pdf_status_reason"] = "no PDF"
        registry.append(row)
    write_registry(registry, root / "registry.csv", overwrite=True)
    year = {"MAY": "2009", "RISK": "2009", "RISKS": "2009", "REVISED": "2009", "UNCERTAIN": "2009"}
    lines = [f"{w},0,{y},0,0,0,0,0,0,x" for w, y in year.items()]
    write_dictionary(root / "lm.csv", lines)
    values = {
        "paths": {"interim": "interim"},
        "registry": {"path": "registry.csv"},
        "segmentation": {"segments_name": "{doc_id}.segments.parquet"},
        "lm": {
            **LM_RULES,
            "dictionary": "lm.csv",
            "path": "processed/lm_scores.csv",
            "word_shares": {"words": list(words), "path": "reports/shares.csv"},
        },
    }
    config = root / "config" / "config.yaml"
    config.write_text(yaml.safe_dump(values), encoding="utf-8")
    return config


def run_word_shares(monkeypatch, config: Path) -> int:
    monkeypatch.setattr(sys, "argv", ["06c_lm_word_shares.py", "--config", str(config)])
    return load_word_shares().main()


def test_word_shares_in_both_scopes(tmp_path, monkeypatch, capsys):
    config = make_share_project(tmp_path)
    assert run_word_shares(monkeypatch, config) == 0
    table = pd.read_csv(tmp_path / "reports" / "shares.csv").set_index("scoring_scope")
    # Body: risk, revised, may, risks, uncertain (the month May is no hit): 2 of the 5
    # are RISK or REVISED, 1 is RISKS.
    body = table.loc["body"]
    assert (body["uncertainty_hits"], body["risk"], body["risks"], body["revised"]) == (5, 1, 1, 1)
    assert body["chosen_share"] == pytest.approx(3 / 5)
    # The document adds the front matter: risk twice and revised.
    document = table.loc["document"]
    assert (document["uncertainty_hits"], document["chosen_hits"]) == (8, 6)
    out = capsys.readouterr().out
    assert "hit counts match no LM score file" in out and out.count("mp_gone") == 1


def test_word_shares_must_match_the_lm_scores(tmp_path, monkeypatch, capsys):
    config = make_share_project(tmp_path)
    pd.DataFrame({"doc_id": ["mp_a"], "uncertainty_count": [5]}).to_csv(
        tmp_path / "processed" / "lm_scores.csv", index=False
    )
    assert run_word_shares(monkeypatch, config) == 0
    assert "hit counts match processed/lm_scores.csv" in capsys.readouterr().out
    pd.DataFrame({"doc_id": ["mp_a"], "uncertainty_count": [9]}).to_csv(
        tmp_path / "processed" / "lm_scores_document.csv", index=False
    )
    assert run_word_shares(monkeypatch, config) == 1
    assert "uncertainty_count differs for mp_a" in capsys.readouterr().err


def test_word_shares_refuse_a_word_outside_the_uncertainty_list(tmp_path, monkeypatch, capsys):
    config = make_share_project(tmp_path, words=("RISK", "WEIGHT"))
    assert run_word_shares(monkeypatch, config) == 1
    assert "not in the Uncertainty list: WEIGHT" in capsys.readouterr().err

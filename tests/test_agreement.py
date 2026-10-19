"""Tests for agreement between instruments: contributions, drivers, rank gaps, the
summary and the script, on synthetic documents only."""

import importlib.util
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from nrbnlp import finbert, lm_scoring, stance
from nrbnlp.agreement import (
    COMPARISONS,
    agreement,
    contributions,
    document_value,
    drivers,
    summary_markdown,
)
from nrbnlp.registry import COLUMNS, write_registry
from test_lm_scoring import LM_RULES
from test_stance import SETTINGS, TERMS


def test_contributions_sum_to_the_distance_from_the_reference():
    numerator, weight = np.array([3.0, 0.0, 2.0]), np.array([10.0, 10.0, 20.0])
    # Value 5 / 40 = 0.125, reference 0.1: the first moves it up, the second down, and
    # the third, at 2 / 20, sits exactly at the reference.
    c = contributions(numerator, weight, 0.1)
    assert c == pytest.approx([(3 - 1) / 40, (0 - 1) / 40, 0.0])
    assert c.sum() == pytest.approx(0.125 - 0.1)
    assert contributions(np.zeros(2), np.zeros(2), 0.1).tolist() == [0.0, 0.0]


def test_an_extreme_value_still_has_drivers():
    # Net stance 1.0: every hit is hawkish. Measured from a reference of 0, the hawkish
    # segments are what put the document there.
    table = SENTENCES.assign(dovish_hits=[0, 0, 0, 0])
    assert document_value(table, "net_stance") == pytest.approx(1.0)
    assert list(drivers(table, "net_stance", +1, 10, 0.0)["seg_id"]) == [4, 1]


SENTENCES = pd.DataFrame(
    {
        "seg_id": [1, 2, 3, 4],
        "section": ["A", "A", None, "B"],
        "text": ["one", "two", "three", "four"],
        "words": [10, 20, 10, 10],
        "p_positive": [0.9, 0.1, 0.5, 0.2],
        "p_negative": [0.05, 0.6, 0.1, 0.1],
        "p_neutral": [0.05, 0.3, 0.4, 0.7],
        "label": ["positive", "negative", "positive", "neutral"],
        "uncertainty_words": [2, 0, 1, 0],
        "hawkish_hits": [1, 0, 0, 2],
        "dovish_hits": [0, 1, 0, 0],
    }
)


def test_document_values_are_ratios_of_sums():
    tone = (10 * 0.85 + 20 * -0.5 + 10 * 0.4 + 10 * 0.1) / 50
    assert document_value(SENTENCES, "finbert_score") == pytest.approx(tone)
    assert document_value(SENTENCES, "finbert_neutral_share") == pytest.approx(0.25)
    assert document_value(SENTENCES, "lm_uncertainty") == pytest.approx(3 / 50)
    assert document_value(SENTENCES, "net_stance") == pytest.approx((3 - 1) / 4)


def test_drivers_pull_in_the_direction_asked():
    # Reference 0.05: rates 0.2, 0, 0.1 and 0 against it.
    up = drivers(SENTENCES, "lm_uncertainty", +1, 10, 0.05)
    assert list(up["seg_id"]) == [1, 3] and list(up["rank"]) == [1, 2]
    down = drivers(SENTENCES, "lm_uncertainty", -1, 10, 0.05)
    assert list(down["seg_id"]) == [2, 4]  # the longest segment without one moves it most
    assert (down["contribution"] < 0).all()
    assert len(drivers(SENTENCES, "lm_uncertainty", +1, 1, 0.05)) == 1


def test_drivers_skip_sentences_without_weight():
    # Segment 3 has no stance hit, so it can never drive net stance.
    both = pd.concat(
        [
            drivers(SENTENCES, "net_stance", +1, 10, 0.0),
            drivers(SENTENCES, "net_stance", -1, 10, 0.0),
        ]
    )
    assert 3 not in set(both["seg_id"])
    assert drivers(SENTENCES, "net_stance", -1, 10, 0.0)["seg_id"].tolist() == [2]


def test_neutral_share_ties_are_broken_by_p_neutral():
    table = SENTENCES.assign(label=["neutral", "neutral", "positive", "neutral"])
    up = drivers(table, "finbert_neutral_share", +1, 10, 0.5)
    assert list(up["seg_id"]) == [4, 2, 1]  # equal pull; most confident neutral first
    assert list(drivers(table, "finbert_neutral_share", -1, 10, 0.5)["seg_id"]) == [3]


def documents(b_values) -> pd.DataFrame:
    return pd.DataFrame(
        {"doc_id": ["d1", "d2", "d3", "d4", "d5"], "a": [1.0, 2.0, 3.0, 4.0, 5.0], "b": b_values}
    )


def test_gaps_follow_a_positive_rank_correlation():
    row, table = agreement(documents([1.0, 2.0, 5.0, 4.0, 3.0]), "a", "b", top=2)
    assert row["alignment"] == 1 and row["n"] == 5
    assert (row["reference_a"], row["reference_b"]) == (3.0, 3.0)
    by = table.set_index("doc_id")
    assert by.at["d3", "gap"] == 3 - 5 and by.at["d5", "gap"] == 5 - 3
    assert list(table.loc[table["top"], "doc_id"]) == ["d3", "d5"]
    # Drivers show what puts each value where it is: the side of the mean (3) it is on.
    assert (by.at["d5", "direction_a"], by.at["d5", "direction_b"]) == (1, 0)
    assert (by.at["d3", "direction_a"], by.at["d3", "direction_b"]) == (0, 1)
    assert (by.at["d1", "direction_a"], by.at["d1", "direction_b"]) == (-1, -1)


def test_gaps_reverse_the_second_ranks_after_a_negative_correlation():
    row, table = agreement(documents([5.0, 4.0, 1.0, 2.0, 3.0]), "a", "b", top=2)
    assert row["alignment"] == -1
    by = table.set_index("doc_id")
    assert by.at["d3", "aligned_rank_b"] == 6 - 1
    assert by.at["d3", "gap"] == 3 - 5
    # Directions are in each instrument's own raw terms, whatever the alignment.
    assert (by.at["d3", "direction_a"], by.at["d3", "direction_b"]) == (0, -1)
    assert (by.at["d1", "direction_a"], by.at["d1", "direction_b"]) == (-1, 1)


def test_documents_without_a_value_and_without_a_gap():
    row, table = agreement(documents([1.0, 2.0, 3.0, 4.0, math.nan]), "a", "b", top=3)
    assert row["n"] == 4 and "d5" not in set(table["doc_id"])
    assert not table["top"].any()  # perfect agreement: no gaps to explain


def test_summary_never_calls_an_instrument_right():
    row, table = agreement(documents([1.0, 2.0, 5.0, 4.0, 3.0]), "a", "b", top=1)
    name = "finbert_score_vs_net_stance"
    table = table.rename(columns={"a": "finbert_score", "b": "net_stance"})
    text = summary_markdown(
        {name: (row, table)},
        pd.DataFrame(columns=["comparison", "doc_id", "instrument", "direction"]),
        {"finbert_neutral_vs_lm_uncertainty": "no LM scores"},
        ["context"],
    )
    assert "No instrument is ground truth, FinBERT included" in text
    assert "Not run: no LM scores." in text
    assert "(diagnostic)" not in text and "diagnostic)" in text
    assert "(no sentence moves it this way)" in text
    assert "sentences that raise it most" in text and "none" not in text


# The script, end to end, on a temporary project.

TEXTS = {
    "mp_a": ["The CRR was raised to curb strong demand.", "Risk may rise if credit grows fast.",
             "Growth was steady until mid-May 2030.", "The bank will continue the policy."],
    "mp_b": ["The CRR was cut to support growth.", "Inflation could ease in the coming year.",
             "Exports may recover if demand improves.", "The bank will monitor the situation."],
    "mp_c": ["The SLR was raised and tightening continued.", "Prices rose sharply last year.",
             "The economy may face uncertain risks ahead.", "Credit growth was strong overall."],
    "mp_d": ["Monetary easing continued with a cut in the CRR.", "Growth may slow further.",
             "The outlook remains uncertain for exports.", "The policy rate was raised."],
}  # fmt: skip
TONE = {"mp_a": 0.6, "mp_b": -0.4, "mp_c": 0.2, "mp_d": -0.1}
CATEGORIES = lm_scoring.CATEGORIES


def load_script():
    path = Path(__file__).parent.parent / "scripts" / "12_agreement.py"
    spec = importlib.util.spec_from_file_location("agreement_script", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def make_project(root: Path, frozen: bool = True, stance_scores: bool = True) -> Path:
    for folder in ("config", "interim", "processed"):
        (root / folder).mkdir()
    dictionary = root / "lm.csv"
    rows = ["Word," + ",".join(CATEGORIES)]
    for word in ("MAY", "COULD", "RISK", "UNCERTAIN", "RISKS"):
        rows.append(
            f"{word}," + ",".join("2009" if c == "Uncertainty" else "0" for c in CATEGORIES)
        )
    dictionary.write_text("\n".join(rows) + "\n", encoding="utf-8")
    lexicon_values = {
        "rules": [{"id": "R4", "window_tokens": 12}],
        "frozen": frozen,
        "terms": TERMS,
    }
    (root / "lexicon.yaml").write_text(yaml.safe_dump(lexicon_values), encoding="utf-8")
    lexicon = stance.load_lexicon(root / "lexicon.yaml", SETTINGS)
    words_lists = lm_scoring.load_dictionary(dictionary, positive_years_only=True)
    sentence_rows, finbert_rows, lm_rows, stance_rows = [], [], [], []
    for d, (doc_id, texts) in enumerate(TEXTS.items()):
        pd.DataFrame(
            {
                "doc_id": doc_id,
                "seg_id": range(1, len(texts) + 1),
                "para_id": pd.array([1] * len(texts), dtype="Int64"),
                "text": texts,
                "is_prose": True,
                "section_id": pd.array([1] * len(texts), dtype="Int64"),
                "section": "Monetary Policy Stance",
            }
        ).to_parquet(root / "interim" / f"{doc_id}.segments.parquet", index=False)
        results = []
        for s, text in enumerate(texts):
            positive = 0.2 + 0.15 * ((d + s) % 4)
            negative = 0.6 - positive if positive < 0.6 else 0.05
            label = (
                "neutral"
                if (d + s) % 3 == 0
                else ("positive" if positive > negative else "negative")
            )
            result = {"pieces": 5, "truncated": False, "p_positive": positive,
                      "p_negative": negative, "p_neutral": 1 - positive - negative,
                      "label": label}  # fmt: skip
            results.append(result)
            sentence_rows.append(
                {
                    "doc_id": doc_id,
                    "seg_id": s + 1,
                    "para_id": 1,
                    "words": len(lm_scoring.words(text)),
                    **result,
                    "text": text,
                }  # fmt: skip
            )
        finbert_rows.append({"doc_id": doc_id, **finbert.document_scores(texts, results)})
        lm = lm_scoring.score(texts, words_lists, may_month=lm_scoring.may_month_rule(LM_RULES))
        lm_rows.append({"doc_id": doc_id, **lm})
        stance_rows.append(
            {
                "doc_id": doc_id,
                "split": "lexicon_test",
                **stance.document_scores([(t, True) for t in texts], lexicon),
            }  # fmt: skip
        )
    pd.DataFrame(sentence_rows).to_csv(root / "processed" / "finbert_sentences.csv", index=False)
    pd.DataFrame(finbert_rows).to_csv(root / "processed" / "finbert_scores.csv", index=False)
    pd.DataFrame(lm_rows).to_csv(root / "processed" / "lm_scores.csv", index=False)
    if stance_scores:
        pd.DataFrame(stance_rows).to_csv(root / "processed" / "stance_scores.csv", index=False)
    registry = []
    for doc_id in ("mp_gone", *TEXTS):
        row = dict.fromkeys(COLUMNS, "")
        row.update(doc_id=doc_id, pdf_status="available")
        if doc_id == "mp_gone":
            row.update(pdf_status="unavailable", pdf_status_reason="no PDF")
        registry.append(row)
    write_registry(registry, root / "registry.csv")
    values = {
        "paths": {"interim": "interim"},
        "scoring_scope": "body",
        "registry": {"path": "registry.csv"},
        "segmentation": {"segments_name": "{doc_id}.segments.parquet"},
        "finbert": {
            "path": "processed/finbert_scores.csv",
            "sentences": "processed/finbert_sentences.csv",
        },  # fmt: skip
        "lm": {"path": "processed/lm_scores.csv", "dictionary": "lm.csv", **LM_RULES},
        "stance": {"lexicon": "lexicon.yaml", "scores": "processed/stance_scores.csv", **SETTINGS},
        "agreement": {
            "top_documents": 2,
            "top_sentences": 3,
            "correlations": "reports/agreement.csv",
            "documents": "reports/agreement_documents.csv",
            "sentences": "reports/agreement_sentences.csv",
            "summary": "reports/agreement_summary.md",
        },
    }
    config = root / "config" / "config.yaml"
    config.write_text(yaml.safe_dump(values), encoding="utf-8")
    return config


def run(monkeypatch, config: Path) -> int:
    monkeypatch.setattr(sys, "argv", ["12_agreement.py", "--config", str(config)])
    return load_script().main()


def test_script_runs_both_comparisons_and_lists_drivers(tmp_path, monkeypatch, capsys):
    config = make_project(tmp_path)
    assert run(monkeypatch, config) == 0
    correlations = pd.read_csv(tmp_path / "reports" / "agreement.csv")
    assert set(correlations["comparison"]) == set(COMPARISONS)
    sentences = pd.read_csv(tmp_path / "reports" / "agreement_sentences.csv")
    documents = pd.read_csv(tmp_path / "reports" / "agreement_documents.csv")
    for name, (a, b) in COMPARISONS.items():
        top = documents[(documents["comparison"] == name) & documents["top"]]
        assert 1 <= len(top) <= 2
        mine = sentences[sentences["comparison"] == name]
        assert set(mine["doc_id"]) <= set(top["doc_id"])
        assert set(mine["instrument"]) <= {a, b}
        assert mine.groupby(["doc_id", "instrument"]).size().max() <= 3
    summary = (tmp_path / "reports" / "agreement_summary.md").read_text(encoding="utf-8")
    assert "No instrument is ground truth" in summary
    assert capsys.readouterr().out.count("unavailable, skipped: mp_gone (no PDF)") == 1
    # Net stance in both versions, labelled in the same report (S12). mp_d's policy rate
    # hit counts only with all terms: easing and the CRR cut are dovish, so -1/3 against -1.
    versions = correlations.set_index("comparison")["version"]
    assert versions["finbert_score_vs_net_stance"] == "all_terms"
    assert versions["finbert_score_vs_net_stance_excluding_rate_terms"] == "excluding_rate_terms"
    assert pd.isna(versions["finbert_neutral_vs_lm_uncertainty"])
    mp_d = documents[documents["doc_id"] == "mp_d"].set_index("comparison")
    assert mp_d.at["finbert_score_vs_net_stance", "net_stance"] == pytest.approx(-1 / 3)
    excluding = "finbert_score_vs_net_stance_excluding_rate_terms"
    assert mp_d.at[excluding, "net_stance_excluding_rate_terms"] == -1
    assert "Stance version: excluding_rate_terms." in summary


def test_script_skips_the_stance_comparison_until_stance_scores_exist(
    tmp_path, monkeypatch, capsys
):
    config = make_project(tmp_path, stance_scores=False)
    assert run(monkeypatch, config) == 0
    assert "finbert_score_vs_net_stance: not run" in capsys.readouterr().err
    correlations = pd.read_csv(tmp_path / "reports" / "agreement.csv")
    assert list(correlations["comparison"]) == ["finbert_neutral_vs_lm_uncertainty"]
    summary = (tmp_path / "reports" / "agreement_summary.md").read_text(encoding="utf-8")
    assert "Not run: no stance scores" in summary


def test_sentences_count_uncertainty_as_lm_does_without_the_month_may(
    tmp_path, monkeypatch, capsys
):
    # mp_a's "mid-May 2030" is no uncertainty word in its LM score, so a sentence count
    # that took it for the modal would not reproduce that score. Every document is a
    # top document here, so every one is recomputed from its sentences.
    config = make_project(tmp_path)
    values = yaml.safe_load(config.read_text(encoding="utf-8"))
    values["agreement"]["top_documents"] = len(TEXTS)
    config.write_text(yaml.safe_dump(values), encoding="utf-8")
    lm = pd.read_csv(tmp_path / "processed" / "lm_scores.csv").set_index("doc_id")
    assert lm.at["mp_a", "may_month_count"] == 1
    assert run(monkeypatch, config) == 0
    assert "from its sentences is" not in capsys.readouterr().err
    documents = pd.read_csv(tmp_path / "reports" / "agreement_documents.csv")
    assert "mp_a" in set(documents.loc[documents["top"], "doc_id"])


def test_script_refuses_scores_its_sentences_cannot_reproduce(tmp_path, monkeypatch, capsys):
    config = make_project(tmp_path)
    path = tmp_path / "processed" / "lm_scores.csv"
    frame = pd.read_csv(path)
    frame["uncertainty_prop"] = frame["uncertainty_prop"] * 1.5 + 0.01
    frame.to_csv(path, index=False)
    assert run(monkeypatch, config) == 1
    assert "from its sentences is" in capsys.readouterr().err


def test_script_refuses_when_nothing_can_run(tmp_path, monkeypatch, capsys):
    config = make_project(tmp_path, frozen=False)
    (tmp_path / "processed" / "finbert_scores.csv").unlink()
    assert run(monkeypatch, config) == 1
    err = capsys.readouterr().err
    assert "no FinBERT outputs" in err and "not final" in err

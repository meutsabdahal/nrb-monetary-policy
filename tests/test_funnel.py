"""Tests for the RQ2 funnel: each stage's count, the check against the saved scores, the
figure and the script, on synthetic segments and a toy lexicon only."""

import importlib.util
import math
import sys
from pathlib import Path

import pandas as pd
import yaml

from nrbnlp.figures import overlaps
from nrbnlp.funnel import (
    STAGES,
    TOTAL,
    document_funnel,
    funnel_figure,
    holds_form,
    mismatches,
    shares,
    stage_names,
    stance_forms,
    with_total,
)
from nrbnlp.lm_scoring import words
from nrbnlp.registry import COLUMNS, write_registry
from nrbnlp.stance import document_scores, load_lexicon
from test_stance import LEXICON, SETTINGS, TERMS

EXCLUDING_HIT = STAGES[-1]
TEXTS = [
    ("The CRR was raised this year.", True),  # a hit in both versions
    ("The policy rate was raised.", True),  # a hit with all terms only (a rate term)
    ("Prices increased in the quarter.", True),  # a direction word alone: no stance term
    ("Growth was steady over the year.", True),  # no lexicon form
    ("Table 1", False),  # debris
    ("The CRR was not raised.", True),  # a form whose hit is voided by "not"
]


def segments(texts=TEXTS) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "text": [t for t, _ in texts],
            "is_prose": [p for _, p in texts],
            "para_id": None,
            "section_id": None,
            "section": None,
        }
    )


def test_stance_terms_are_instruments_and_one_way_terms_matched_as_whole_tokens():
    forms = stance_forms(LEXICON)
    assert ("CASH", "RESERVE", "RATIO") in forms and ("POLICY", "RATE") in forms
    assert ("TIGHTENING",) in forms and ("RAISED",) not in forms  # no direction word
    assert holds_form(words("the cash reserve ratio"), forms)
    assert not holds_form(words("the CRRs and reposition"), forms)


def test_every_stage_is_counted():
    row = document_funnel(segments(), "document", LEXICON)
    counts = [row[stage] for stage in STAGES]
    assert counts == [6, 5, 5, 3, 2, 1]


def test_counts_match_the_engines_document_scores():
    row = document_funnel(segments(), "document", LEXICON)
    scores = pd.DataFrame([{"doc_id": "mp_a", **document_scores(TEXTS, LEXICON)}])
    funnel = pd.DataFrame([{"doc_id": "mp_a", **row}])
    assert mismatches(funnel, scores) == []
    scores.loc[0, "hawkish_segments"] += 1
    assert mismatches(funnel, scores) == ["mp_a: hawkish_segments 2 but the scores have "
                                          "hawkish_segments 3"]  # fmt: skip
    assert mismatches(funnel.assign(doc_id="mp_z"), scores) == ["mp_z: not in the stance scores"]


def test_total_and_shares_of_the_previous_stage():
    one = {"doc_id": "mp_a", **dict(zip(STAGES, [10, 8, 4, 2, 1, 1], strict=True))}
    two = {"doc_id": "mp_b", **dict(zip(STAGES, [10, 2, 2, 2, 1, 0], strict=True))}
    table = with_total(pd.DataFrame([one, two]))
    total = table[table["doc_id"] == TOTAL].iloc[0]
    assert [total[stage] for stage in STAGES] == [20, 10, 6, 4, 2, 1]
    share = shares(total)
    assert math.isnan(share[STAGES[0]])
    assert [share[stage] for stage in STAGES[1:]] == [0.5, 0.6, 4 / 6, 0.5, 0.5]


def test_stages_are_named_in_plain_words_for_the_scope():
    assert stage_names("body")["scope_segments"] == "Body segments"
    assert stage_names("document")["scope_segments"] == "In-scope segments"
    assert stage_names("body")[EXCLUDING_HIT] == "With a scored hit, excluding rate terms"


def test_figure_labels_every_bar_with_count_and_share():
    import matplotlib.pyplot as plt

    total = dict(zip(STAGES, [35967, 9608, 5619, 1693, 65, 54], strict=True))
    figure = funnel_figure(total, 17, "body")
    assert overlaps(figure) == []
    texts = [t.get_text() for t in figure.axes[0].texts]
    assert texts[0] == "35,967" and texts[-1] == "54 (83.1% of previous)"
    assert len(figure.axes[0].patches) == len(STAGES)
    plt.close(figure)


# The script, end to end, on a temporary project.


def load_script():
    path = Path(__file__).parent.parent / "scripts" / "09c_rq2_funnel.py"
    spec = importlib.util.spec_from_file_location("funnel_script", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def make_project(root: Path, tamper: bool = False) -> Path:
    (root / "config").mkdir()
    (root / "interim").mkdir()
    lexicon_path = root / "lexicon.yaml"
    values = {"rules": [{"id": "R4", "window_tokens": 12}], "frozen": True, "terms": TERMS}
    lexicon_path.write_text(yaml.safe_dump(values, allow_unicode=True), encoding="utf-8")
    lexicon = load_lexicon(lexicon_path, SETTINGS)
    rows, scores = [], []
    for i, doc_id in enumerate(("mp_a", "mp_b")):
        row = dict.fromkeys(COLUMNS, "")
        row.update(doc_id=doc_id, fy_bs=f"20{66 + i}/{67 + i}", fy_gregorian=f"20{9 + i:02d}/x")
        rows.append(row)
        texts = TEXTS[: 3 + i]
        segments(texts).to_parquet(root / "interim" / f"{doc_id}.segments.parquet")
        scores.append({"doc_id": doc_id, "split": "lexicon_test",
                       **document_scores(texts, lexicon)})  # fmt: skip
    write_registry(rows, root / "registry.csv")
    frame = pd.DataFrame(scores)
    if tamper:
        frame.loc[0, "dovish_segments"] = 9
    # In the document scope the scores are those named for it (nrbnlp.scope.scoped).
    frame.to_csv(root / "stance_scores_document.csv", index=False)
    config = {
        "scoring_scope": "document",
        "paths": {"interim": "interim"},
        "segmentation": {"segments_name": "{doc_id}.segments.parquet"},
        "registry": {"path": "registry.csv"},
        "splits": {"lexicon_dev": [], "lexicon_test": ["mp_a", "mp_b"]},
        "stance": {"lexicon": "lexicon.yaml", "scores": "stance_scores.csv",
                   "funnel": "reports/rq2_funnel.csv", **SETTINGS},
    }  # fmt: skip
    path = root / "config" / "config.yaml"
    path.write_text(yaml.safe_dump(config), encoding="utf-8")
    return path


def run(monkeypatch, config: Path) -> int:
    monkeypatch.setattr(sys, "argv", ["09c_rq2_funnel.py", "--config", str(config)])
    return load_script().main()


def test_script_writes_each_statement_and_the_total(tmp_path, monkeypatch, capsys):
    assert run(monkeypatch, make_project(tmp_path)) == 0
    # A run outside the primary scope is named for its scope.
    table = pd.read_csv(tmp_path / "reports" / "rq2_funnel_document.csv")
    assert list(table["doc_id"]) == ["mp_a", "mp_b", TOTAL]
    assert list(table.loc[2, list(STAGES)]) == [7, 7, 7, 4, 4, 2]
    assert "counts reproduce the saved stance scores" in capsys.readouterr().out


def test_script_refuses_counts_that_differ_from_the_saved_scores(tmp_path, monkeypatch, capsys):
    assert run(monkeypatch, make_project(tmp_path, tamper=True)) == 1
    assert "mp_a: dovish_segments 0 but the scores have dovish_segments 9" in (
        capsys.readouterr().err
    )
    assert not (tmp_path / "reports").exists()

"""Tests for the scoring scope (decision 7) and the scripts that score in it, on synthetic
segments only."""

import importlib.util
import sys
from pathlib import Path

import pandas as pd
import pytest
import yaml

from nrbnlp import finbert, lm_scoring
from nrbnlp.registry import COLUMNS, write_registry
from nrbnlp.scope import headings, in_scope, scope_of, scoped
from test_lm_scoring import LM_RULES

TITLES = {
    1: "Review of the Monetary and Financial Situation",
    2: "Monetary Policy Framework for the Year",
    3: "Monetary Policy Stance",
    4: "Programs for the Financial Sector This Year",
}
# (para_id, section_id, is_prose, text, in the body)
ROWS = [
    (None, None, True, "Nepal Rastra Bank Monetary Policy for the year 2030", False),  # front
    (None, None, True, "Contents Background 1 Review of the Situation 2 Stance 5", False),
    (None, 1, True, TITLES[1], False),  # a heading before paragraph 1
    (1, 1, True, "The economy grew by four percent last year.", True),
    (1, 2, True, f"{TITLES[2]} {TITLES[3]}", False),  # a part title over a section title
    (2, 3, True, "The policy rate was kept at five percent this year.", True),
    (2, 3, True, "Monetary Policy Stance remains accommodative this year.", True),
    (2, 4, True, f"{TITLES[4]}:", False),  # a heading with trailing punctuation
    (3, 4, False, "Table 1", False),  # debris
    (3, 4, True, "Banks will raise capital to meet the new rules.", True),
    (1, None, True, "Appendix 1 progress of the programs announced last year", False),  # back
]


def segments() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "doc_id": "mp_a",
            "seg_id": range(1, len(ROWS) + 1),
            "para_id": pd.array([r[0] for r in ROWS], dtype="Int64"),
            "text": [r[3] for r in ROWS],
            "is_prose": [r[2] for r in ROWS],
            "section_id": pd.array([r[1] for r in ROWS], dtype="Int64"),
            "section": pd.array([TITLES.get(r[1]) for r in ROWS], dtype="string"),
        }
    )


def test_body_is_numbered_prose_inside_the_body_without_headings():
    assert list(in_scope(segments(), "body")) == [r[4] for r in ROWS]


def test_document_is_every_prose_segment():
    assert list(in_scope(segments(), "document")) == [r[2] for r in ROWS]


def test_headings_alone_stacked_or_with_trailing_punctuation():
    found = headings(segments())
    assert list(found[found].index + 1) == [3, 5, 8]


def test_an_unknown_scope_is_refused():
    with pytest.raises(ValueError, match="not one of body, document"):
        in_scope(segments(), "outlook")
    with pytest.raises(ValueError, match="scoring_scope"):
        scope_of({"scoring_scope": "whole_document"})
    assert scope_of({"scoring_scope": "body"}) == "body"


def test_only_outputs_of_another_scope_than_the_primary_are_renamed():
    assert scoped("data/processed/lm_scores.csv", "body") == "data/processed/lm_scores.csv"
    assert scoped("data/processed/lm_scores.csv", "document") == (
        "data/processed/lm_scores_document.csv"
    )
    assert scoped("reports/figures", "document") == "reports/figures_document"


# The scripts on a temporary project.

CATEGORIES = lm_scoring.CATEGORIES


def load(name: str):
    path = Path(__file__).parent.parent / "scripts" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name.replace(".", "_"), path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run(monkeypatch, module, config: Path) -> int:
    monkeypatch.setattr(sys, "argv", ["script.py", "--config", str(config)])
    return module.main()


def make_project(root: Path, scope: str = "body") -> Path:
    for folder in ("config", "interim"):
        (root / folder).mkdir(exist_ok=True)
    segments().to_parquet(root / "interim" / "mp_a.segments.parquet", index=False)
    rows = []
    for doc_id, status in (("mp_gone", "unavailable"), ("mp_a", "available")):
        row = dict.fromkeys(COLUMNS, "")
        row.update(doc_id=doc_id, fy_bs="2030/31", fy_gregorian="1973/74", pdf_status=status)
        if status == "unavailable":
            row["pdf_status_reason"] = "no PDF"
        rows.append(row)
    write_registry(rows, root / "registry.csv", overwrite=True)
    lines = ["Word," + ",".join(CATEGORIES)]
    for word in ("WILL", "UNCERTAIN"):
        category = "Strong_Modal" if word == "WILL" else "Uncertainty"
        lines.append(f"{word}," + ",".join("2009" if c == category else "0" for c in CATEGORIES))
    (root / "lm.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    values = {
        "scoring_scope": scope,
        "paths": {"interim": "interim"},
        "registry": {"path": "registry.csv"},
        "segmentation": {
            "segments_name": "{doc_id}.segments.parquet",
            "body_scope_report": "reports/body_scope.csv",
        },
        "lm": {"dictionary": "lm.csv", "path": "processed/lm_scores.csv", **LM_RULES},
        "finbert": {
            "model": "fb",
            "revision": "r1",
            "batch_size": 8,
            "max_length": 512,
            "cache_name": "{doc_id}.finbert.cache.json",
            "sentences": "processed/finbert_sentences.csv",
            "path": "processed/finbert_scores.csv",
        },
    }
    config = root / "config" / "config.yaml"
    config.write_text(yaml.safe_dump(values), encoding="utf-8")
    return config


def test_body_scope_report_counts_prose_and_body_and_changes_no_segment(
    tmp_path, monkeypatch, capsys
):
    config = make_project(tmp_path)
    before = (tmp_path / "interim" / "mp_a.segments.parquet").read_bytes()
    assert run(monkeypatch, load("03c_body_scope"), config) == 0
    report = pd.read_csv(tmp_path / "reports" / "body_scope.csv")
    assert report.to_dict("records") == [
        {"doc_id": "mp_a", "fy_bs": "2030/31", "prose_segments": 10, "body_segments": 4,
         "body_share": 0.4}
    ]  # fmt: skip
    assert (tmp_path / "interim" / "mp_a.segments.parquet").read_bytes() == before
    assert capsys.readouterr().out.count("unavailable, skipped: mp_gone (no PDF)") == 1


def test_lm_scores_the_configured_scope_and_never_replaces_the_body_scores(tmp_path, monkeypatch):
    config = make_project(tmp_path, "body")
    assert run(monkeypatch, load("06_score_lm"), config) == 0
    body_path = tmp_path / "processed" / "lm_scores.csv"
    body = pd.read_csv(body_path)
    assert (body.at[0, "scoring_scope"], body.at[0, "scored_segments"]) == ("body", 4)
    before = body_path.read_bytes()
    config = make_project(tmp_path, "document")
    assert run(monkeypatch, load("06_score_lm"), config) == 0
    document = pd.read_csv(tmp_path / "processed" / "lm_scores_document.csv")
    assert (document.at[0, "scoring_scope"], document.at[0, "scored_segments"]) == (
        "document",
        10,
    )
    assert body_path.read_bytes() == before


def fake_results(texts):
    return [
        {"pieces": 5, "truncated": False, "p_positive": 0.1 * (i % 5), "p_negative": 0.05,
         "p_neutral": 0.95 - 0.1 * (i % 5), "label": "neutral" if i % 2 else "positive"}
        for i, _ in enumerate(texts)
    ]  # fmt: skip


def test_finbert_aggregates_the_scope_from_its_cached_sentences(tmp_path, monkeypatch):
    config = make_project(tmp_path, "body")
    frame = segments()
    texts = list(frame.loc[frame["is_prose"], "text"])
    key = finbert.cache_key("fb", "r1", 8, 512, texts)
    finbert.cached_classify(texts, tmp_path / "interim" / "mp_a.finbert.cache.json", key,
                            fake_results)  # fmt: skip
    script = load("08_score_finbert")

    def refuse(*args):
        raise AssertionError("the model was loaded: the cache should have served")

    monkeypatch.setattr(script, "load_model", refuse)
    assert run(monkeypatch, script, config) == 0
    body = pd.read_csv(tmp_path / "processed" / "finbert_scores.csv")
    chosen = list(in_scope(frame[frame["is_prose"]].reset_index(drop=True), "body"))
    results = fake_results(texts)
    expected = finbert.document_scores(
        [t for t, keep in zip(texts, chosen, strict=True) if keep],
        [r for r, keep in zip(results, chosen, strict=True) if keep],
    )
    assert body.at[0, "sentences"] == 4
    assert body.at[0, "pos_minus_neg"] == pytest.approx(expected["pos_minus_neg"])
    sentences = pd.read_csv(tmp_path / "processed" / "finbert_sentences.csv")
    assert len(sentences) == 10  # every prose sentence, in either scope
    config = make_project(tmp_path, "document")
    assert run(monkeypatch, script, config) == 0
    document = pd.read_csv(tmp_path / "processed" / "finbert_scores_document.csv")
    assert document.at[0, "sentences"] == 10

"""Tests for lexicon derivation: the leakage guard, R1 counts and the audit rows."""

from pathlib import Path

import pandas as pd
import pytest
import yaml

from nrbnlp import lexicon_derivation
from nrbnlp.config import Config
from nrbnlp.lexicon_derivation import (
    SEGMENT_COLUMNS,
    Candidate,
    load_candidates,
    occurrence_rows,
    r1_counts,
    r1_status,
    read_dev_prose,
    term_summary,
    with_withheld,
)
from nrbnlp.registry import RATE_COLUMNS
from nrbnlp.splits import LeakageError
from test_stance import TERMS, make_lexicon

SPLITS = {"lexicon_dev": ["mp_dev", "mp_gone"], "lexicon_test": ["mp_test"]}


def make_config(root: Path) -> Config:
    values = {
        "paths": {"interim": "interim"},
        "segmentation": {"segments_name": "{doc_id}.segments.parquet"},
        "splits": SPLITS,
    }
    (root / "interim").mkdir()
    return Config(values=values, root=root)


def write_segments(
    config: Config, doc_id: str, rows: list[tuple[str, bool]], body: list[bool] | None = None
) -> None:
    """Segments of one document; body marks those inside a numbered body paragraph."""
    body = body or [True] * len(rows)
    frame = pd.DataFrame(
        {
            "doc_id": doc_id,
            "seg_id": range(1, len(rows) + 1),
            "para_id": pd.array([1 if b else None for b in body], dtype="Int64"),
            "text": [text for text, _ in rows],
            "is_prose": [prose for _, prose in rows],
            "section_id": pd.array([1 if b else None for b in body], dtype="Int64"),
            "section": pd.array(["Review" if b else None for b in body], dtype="string"),
            "policy_rate": 5.0,  # a column that must never be read
        }
    )
    frame.to_parquet(config.path("interim") / f"{doc_id}.segments.parquet", index=False)


# The leakage guard


def test_segment_columns_hold_no_rate_column() -> None:
    assert not set(SEGMENT_COLUMNS) & set(RATE_COLUMNS)


@pytest.mark.parametrize("doc_id", ["mp_test", "mp_elsewhere"])
def test_guard_refuses_before_anything_is_read(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, doc_id: str
) -> None:
    config = make_config(tmp_path)

    def no_reading(*args, **kwargs):
        raise AssertionError("a document was read before the guard ran")

    monkeypatch.setattr(lexicon_derivation.pd, "read_parquet", no_reading)
    with pytest.raises(LeakageError):
        read_dev_prose(config, ["mp_dev", doc_id], "body")


def test_reads_only_dev_prose_and_segment_columns(tmp_path: Path) -> None:
    config = make_config(tmp_path)
    write_segments(config, "mp_dev", [("The CRR was raised.", True), ("Table 3", False)])
    prose, missing = read_dev_prose(config, ["mp_dev", "mp_gone"], "document")
    assert prose["text"].tolist() == ["The CRR was raised."]
    assert list(prose.columns) == list(SEGMENT_COLUMNS)
    assert missing == ["mp_gone"]


def test_reads_the_body_or_every_prose_segment(tmp_path: Path) -> None:
    config = make_config(tmp_path)
    rows = [("Monetary Policy for the year 2030 is here.", True), ("The CRR was raised.", True)]
    write_segments(config, "mp_dev", rows, body=[False, True])
    body, _ = read_dev_prose(config, ["mp_dev"], "body")
    assert body["text"].tolist() == ["The CRR was raised."]
    document, _ = read_dev_prose(config, ["mp_dev"], "document")
    assert len(document) == 2
    with pytest.raises(ValueError, match="not one of body, document"):
        read_dev_prose(config, ["mp_dev"], "outlook")


# Candidates and R1


def write_candidates(path: Path, terms: list[dict]) -> Path:
    path.write_text(yaml.safe_dump({"terms": terms}), encoding="utf-8")
    return path


def test_candidates_need_forms(tmp_path: Path) -> None:
    path = write_candidates(tmp_path / "c.yaml", [{"term": "repo"}])
    with pytest.raises(ValueError, match="no forms"):
        load_candidates(path)


def test_a_form_belongs_to_one_candidate(tmp_path: Path) -> None:
    terms = [{"term": "repo", "forms": ["repo"]}, {"term": "repos", "forms": ["REPO"]}]
    with pytest.raises(ValueError, match="in both"):
        load_candidates(write_candidates(tmp_path / "c.yaml", terms))


def test_dropped_r2_failures_and_exclusions_are_marked_out(tmp_path: Path) -> None:
    terms = [
        {"term": "repo", "forms": ["repo"]},
        {"term": "fund rate", "forms": ["fund rate"], "class": "dropped by the user"},
        {"term": "employment", "forms": ["employment"], "r2": "fail: no mandate"},
        {"term": "inflation", "forms": ["inflation"], "excluded": "decision 1"},
    ]
    candidates = load_candidates(write_candidates(tmp_path / "c.yaml", terms))
    assert [c.out for c in candidates] == [None, "dropped", "failed_r2", "excluded"]
    assert r1_status(candidates[3], 50, 2) == "excluded"  # counted, never passed


CANDIDATES = [
    Candidate("repo", ("repo", "repos")),
    Candidate("reverse repo", ("reverse repo",)),
    Candidate("cash reserve ratio", ("cash reserve ratio", "CRR")),
    Candidate("credit ceilings", ("credit ceilings",), out="dropped"),
]


def test_r1_counts_forms_together_ignoring_case_across_documents() -> None:
    segments = [
        ("mp_a", "The CRR and the cash reserve ratio."),
        ("mp_b", "Repos and a reverse repo; crr again."),
    ]
    counts = r1_counts(segments, CANDIDATES)
    assert counts["cash reserve ratio"] == (3, 2)
    # "repo" inside "reverse repo" counts only for "reverse repo".
    assert counts["repo"] == (1, 1)
    assert counts["reverse repo"] == (1, 1)
    assert counts["credit ceilings"] == (0, 0)


@pytest.mark.parametrize(("occurrences", "status"), [(2, "passed"), (1, "withheld_by_r1")])
def test_r1_threshold(occurrences: int, status: str) -> None:
    assert r1_status(CANDIDATES[0], occurrences, 2) == status


def test_candidates_already_out_are_not_withheld_again() -> None:
    assert r1_status(CANDIDATES[3], 0, 2) == "dropped"


LEXICON_TEXT = """rules: []
# Set to true only when the lexicon is final.
frozen: false

terms: []
"""


def test_withheld_block_goes_before_terms_and_is_replaced() -> None:
    once = with_withheld(LEXICON_TEXT, [("repo", 1), ("tightening", 0)])
    values = yaml.safe_load(once)
    assert values["withheld_by_r1"] == [
        {"term": "repo", "count": 1},
        {"term": "tightening", "count": 0},
    ]
    assert once.index("withheld_by_r1") < once.index("terms:")
    twice = with_withheld(once, [("repo", 1)])
    assert yaml.safe_load(twice)["withheld_by_r1"] == [{"term": "repo", "count": 1}]
    assert twice.count("withheld_by_r1") == once.count("withheld_by_r1")
    assert (
        with_withheld(twice, []).replace(
            "# Candidates withheld by R1: fewer occurrences than min_occurrences in the\n"
            "# pooled lexicon_dev prose. Written by scripts/07_derive_lexicon.py; never deleted.\n"
            "withheld_by_r1: []\n\n",
            "",
        )
        == LEXICON_TEXT
    )


def test_a_comment_on_the_terms_stays_with_them() -> None:
    text = LEXICON_TEXT.replace("terms: []", "# Draft entries.\nterms: []")
    once = with_withheld(text, [("repo", 1)])
    assert "# Draft entries.\nterms: []" in once
    assert once.index("withheld_by_r1") < once.index("# Draft entries.")
    assert with_withheld(once, [("repo", 1)]) == once


# The audit


def test_occurrence_rows_mark_fired_and_unfired_occurrences() -> None:
    lexicon = make_lexicon()
    text = "The CRR was Raised; the SLR stayed put."
    rows = {(r["term"], r["form"]): r for r in occurrence_rows(text, lexicon)}
    crr = rows["cash reserve ratio", "CRR"]
    assert (crr["fired"], crr["stance"], crr["direction_word"], crr["distance"]) == (
        True,
        "hawkish",
        "raised",
        2,
    )
    raised = rows["up", "raised"]
    assert (raised["fired"], raised["paired_with"], raised["span"]) == (
        True,
        "cash reserve ratio",
        "Raised",
    )
    assert rows["statutory liquidity requirement", "SLR"]["fired"] is False
    assert crr["sentence"] == text


def test_occurrence_rows_show_anchor_and_blocked() -> None:
    lexicon = make_lexicon()
    rows = occurrence_rows("Easing of rules may reduce risk.", lexicon)
    by_term = {r["term"]: r for r in rows}
    assert (by_term["easing"]["fired"], by_term["easing"]["anchor_present"]) == (False, False)
    assert (by_term["down"]["fired"], by_term["down"]["blocked"]) == (False, True)


def test_audit_lists_held_occurrences_with_their_hold_word() -> None:
    lexicon = make_lexicon()
    text = "The CRR was kept unchanged though other rates were raised."
    rows = [{**row, "doc_id": "d"} for row in occurrence_rows(text, lexicon)]
    crr = next(row for row in rows if row["term"] == "cash reserve ratio")
    # "kept" (2 tokens away) is nearer than "unchanged" (3); both judgements are empty.
    assert (crr["fired"], crr["held_by"], crr["hold_correct"], crr["monetary"]) == (
        False,
        "kept",
        None,
        None,
    )
    assert all(row["held_by"] is None for row in rows if row is not crr)
    columns = list(crr)
    assert columns.index("held_by") == columns.index("monetary") + 1
    assert columns.index("hold_correct") == columns.index("held_by") + 1
    summary = term_summary(rows, lexicon).set_index("term")
    assert summary.at["cash reserve ratio", "held"] == 1
    assert summary.at["statutory liquidity requirement", "held"] == 0


def test_audit_flags_and_counts_ties() -> None:
    # "raised" and "cut" are both 1 token from the CRR: the word before wins (S5).
    lexicon = make_lexicon()
    rows = [{**row, "doc_id": "d"} for row in occurrence_rows("They raised CRR cut.", lexicon)]
    crr = [row for row in rows if row["term"] == "cash reserve ratio"]
    assert [(row["fired"], row["stance"], row["tie"]) for row in crr] == [(True, "hawkish", True)]
    summary = term_summary(rows, lexicon).set_index("term")
    assert summary.at["cash reserve ratio", "ties"] == 1
    assert summary.at["statutory liquidity requirement", "ties"] == 0


def test_term_summary_counts_hits_documents_and_never_fired() -> None:
    lexicon = make_lexicon()
    rows = [
        {"doc_id": doc_id, **row}
        for doc_id, text in [("mp_a", "The CRR was raised."), ("mp_b", "The CRR was cut.")]
        for row in occurrence_rows(text, lexicon)
    ]
    summary = term_summary(rows, lexicon).set_index("term")
    assert summary.loc["cash reserve ratio", ["occurrences", "hits", "documents"]].tolist() == [
        2,
        2,
        2,
    ]
    assert bool(summary.loc["repo", "never_fired"]) is True
    assert len(summary) == len(TERMS)

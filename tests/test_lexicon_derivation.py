"""Tests for lexicon derivation: the leakage guard, R1 counts and the audit rows."""

import io
from collections import Counter
from pathlib import Path

import pandas as pd
import pytest
import yaml

from nrbnlp import lexicon_derivation
from nrbnlp.config import Config
from nrbnlp.lexicon_derivation import (
    SEGMENT_COLUMNS,
    Candidate,
    carry_judgements,
    judged,
    load_candidates,
    r1_counts,
    r1_status,
    r6_purity,
    r6_sample,
    r6_segment,
    r6_summary,
    read_dev_prose,
    row_keys,
    with_withheld,
)
from nrbnlp.registry import RATE_COLUMNS
from nrbnlp.splits import LeakageError
from test_stance import TERMS, make_lexicon

SPLITS = {
    "lexicon_dev": ["mp_dev", "mp_gone"],
    "lexicon_test": ["mp_test"],
    "lexicon_derivation_docs": ["mp_dev", "mp_gone"],
}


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


# The R6 audit (eighth amendment of the decision log)


def audit(text: str, lexicon=None):
    rows, counts = r6_segment(text, lexicon or make_lexicon())
    return rows, counts


def test_rows_are_scored_hits_with_the_direction_word_taken() -> None:
    text = "The CRR was Raised; the SLR stayed put."
    rows, counts = audit(text)
    assert [(r["term"], r["row_type"], r["span"], r["stance"], r["direction_word"],
             r["direction_term"], r["tie"]) for r in rows] == [
        ("cash reserve ratio", "hit", "CRR", "hawkish", "raised", "up", False)
    ]  # fmt: skip
    assert rows[0]["sentence"] == text
    assert rows[0]["monetary"] is None and rows[0]["hold_correct"] is None
    assert counts["cash reserve ratio", "hits"] == 1
    assert counts["up", "paired_hits"] == 1
    # The SLR has no direction word and no hold word: counted, not a row (H3).
    assert counts["statutory liquidity requirement", "unscored"] == 1


def test_held_occurrences_are_rows_with_their_hold_word() -> None:
    rows, counts = audit("The CRR was kept unchanged though other rates were raised.")
    # "kept" (2 tokens away) is nearer than "unchanged" (3).
    assert [(r["row_type"], r["held_by"], r["direction_word"], r["direction_term"], r["stance"])
            for r in rows] == [("held", "kept", "raised", "up", None)]  # fmt: skip
    assert counts["cash reserve ratio", "held"] == 1
    assert counts["cash reserve ratio", "unscored"] == 0
    assert counts["up", "unpaired"] == 1  # "raised" stays free


def test_voided_hits_are_counted_not_listed() -> None:
    rows, counts = audit("The CRR was not raised this year.")
    assert rows == []
    assert counts["cash reserve ratio", "negation_voided"] == 1
    assert counts["up", "negation_voided"] == 1
    assert counts["cash reserve ratio", "hits"] == 0


def test_one_way_rows_blocked_forms_and_overlaps() -> None:
    rows, counts = audit("Reverse repo auctions mopped up liquidity; rules may reduce risk.")
    assert [(r["term"], r["role"], r["span"], r["direction_word"]) for r in rows] == [
        ("reverse repo", "one_way", "Reverse repo", None)
    ]
    # "repo" inside "reverse repo" is the longer form's (S3): no repo occurrence.
    assert counts["repo", "occurrences"] == 0
    # "reduce" inside the blocked "reduce risk" is never considered.
    assert counts["down", "occurrences"] == 0 and counts["down", "in_blocked"] == 1


def test_ties_are_flagged_and_counted() -> None:
    # "raised" and "cut" are both 1 token from the CRR: the word before wins (S5).
    rows, counts = audit("They raised CRR cut.")
    assert [(r["stance"], r["tie"]) for r in rows] == [("hawkish", True)]
    assert counts["cash reserve ratio", "ties"] == 1


def hit_rows(term: str, role: str, n: int) -> list[dict]:
    return [{"term": term, "role": role, "row_type": "hit", "token": i} for i in range(n)]


def test_sample_keeps_every_instrument_row_and_trims_one_way_terms() -> None:
    lexicon = make_lexicon()
    rows = (hit_rows("cash reserve ratio", "two_way", 6) + hit_rows("repo", "one_way", 7)
            + hit_rows("tightening", "one_way", 2)
            + [{"term": "cash reserve ratio", "role": "two_way", "row_type": "held"}])  # fmt: skip
    sampled = r6_sample(rows, lexicon, size=3, seed=5)
    crr = [r for r in sampled if r["term"] == "cash reserve ratio" and r["row_type"] == "hit"]
    assert len(crr) == 6 and sum(r["sampled"] for r in crr) == 3
    repo = [r for r in sampled if r["term"] == "repo"]
    assert len(repo) == 3 and all(r["sampled"] for r in repo)
    assert [r["sampled"] for r in sampled if r["term"] == "tightening"] == [True, True]
    assert [r["sampled"] for r in sampled if r["row_type"] == "held"] == [None]
    # Seeded per term: the same draw again, and repo's draw does not move the CRR's.
    assert r6_sample(rows, lexicon, size=3, seed=5) == sampled
    alone = r6_sample(hit_rows("cash reserve ratio", "two_way", 6), lexicon, size=3, seed=5)
    assert [r["sampled"] for r in alone] == [r["sampled"] for r in crr]


def test_summary_counts_per_term_and_never_fires() -> None:
    lexicon = make_lexicon()
    rows, counts, documents = [], Counter(), {}
    for doc_id, text in [("mp_a", "The CRR was raised."), ("mp_b", "The CRR was cut.")]:
        found, c = r6_segment(text, lexicon)
        rows += [{"doc_id": doc_id, **r} for r in found]
        counts.update(c)
        for (term, name), n in c.items():
            if name == "occurrences" and n:
                documents.setdefault(term, set()).add(doc_id)
    summary = r6_summary(counts, documents, r6_sample(rows, lexicon, 40, 1), lexicon)
    summary = summary.set_index("term")
    columns = ["occurrences", "documents", "hits", "rows", "sample_size"]
    assert summary.loc["cash reserve ratio", columns].tolist() == [2, 2, 2, 2, 2]
    # A direction word's sample is every instrument hit it took part in.
    assert summary.loc["up", ["rows", "paired_hits", "sample_size"]].tolist() == [0, 1, 1]
    assert bool(summary.loc["repo", "never_fires"]) and not summary.loc["up", "never_fires"]
    assert len(summary) == len(TERMS)


# R6 purity (ninth amendment), fixed before any judgement


def worksheet_row(term, role, row_type="hit", direction_term="", sampled="True", monetary="y",
                  held_by="", hold_correct="", **extra) -> dict:  # fmt: skip
    return {"term": term, "role": role, "row_type": row_type, "direction_term": direction_term,
            "sampled": sampled, "monetary": monetary, "held_by": held_by,
            "hold_correct": hold_correct, **extra}  # fmt: skip


def purity_frame() -> pd.DataFrame:
    rows = [
        # CRR: 10 sampled hits, 9 y, so 0.9; one unsampled hit, n, left out of its purity.
        *[worksheet_row("cash reserve ratio", "two_way", direction_term="up") for _ in range(9)],
        worksheet_row("cash reserve ratio", "two_way", direction_term="down", monetary="n"),
        worksheet_row(
            "cash reserve ratio", "two_way", direction_term="up", sampled="False", monetary="n"
        ),  # fmt: skip
        # A held CRR row: the hold word's, not the CRR's.
        worksheet_row(
            "cash reserve ratio",
            "two_way",
            row_type="held",
            direction_term="up",
            sampled="",
            monetary="n",
            held_by="kept",
            hold_correct="y",
        ),  # fmt: skip
        worksheet_row("repo", "one_way", monetary="Y"),
        worksheet_row("repo", "one_way", monetary="n"),
    ]
    return pd.DataFrame(rows)


def test_purity_per_term_direction_word_and_hold_word_with_n() -> None:
    purity = r6_purity(purity_frame(), make_lexicon(), 0.9).set_index(["kind", "name"])
    row = purity.loc[("term", "cash reserve ratio")]
    assert (row["n"], row["y"], row["purity"], row["status"]) == (10, 9, 0.9, "pass")
    # A direction word takes every instrument hit it took part in, sampled or not.
    up = purity.loc[("direction_word", "up")]
    assert (up["n"], up["y"], up["status"]) == (10, 9, "pass")
    down = purity.loc[("direction_word", "down")]
    assert (down["n"], down["purity"], down["status"]) == (1, 0.0, "below")
    repo = purity.loc[("term", "repo")]
    assert (repo["n"], repo["purity"], repo["status"]) == (2, 0.5, "below")
    kept = purity.loc[("hold_word", "kept")]
    assert (kept["n"], kept["y"], kept["purity"], kept["status"]) == (1, 1, 1.0, "pass")
    assert purity.loc[("term", "tightening"), "status"] == "no rows"
    assert purity.loc[("hold_word", "remained"), "n"] == 0
    assert set(purity.reset_index()["kind"]) == {"term", "direction_word", "hold_word"}


def test_purity_refuses_unknown_judgements() -> None:
    frame = purity_frame()
    frame.loc[0, "monetary"] = "maybe"
    with pytest.raises(ValueError, match="monetary must be y or n, not maybe"):
        r6_purity(frame, make_lexicon(), 0.9)
    frame = purity_frame()
    frame.loc[frame["row_type"] == "held", "hold_correct"] = "x"
    with pytest.raises(ValueError, match="hold_correct must be y or n, not x"):
        r6_purity(frame, make_lexicon(), 0.9)


def test_rows_not_yet_judged_leave_their_items_pending() -> None:
    # K6: a blank is a row not yet judged. Its items are pending, with purity over the
    # judged rows; an item whose rows are all judged is computed as before.
    frame = purity_frame()
    frame.loc[0, "monetary"] = ""
    frame.loc[frame["row_type"] == "held", "hold_correct"] = ""
    purity = r6_purity(frame, make_lexicon(), 0.9).set_index(["kind", "name"])
    crr = purity.loc[("term", "cash reserve ratio")]
    assert (crr["n"], crr["y"], crr["pending"], crr["status"]) == (9, 8, 1, "pending")
    assert crr["purity"] == pytest.approx(8 / 9)
    assert purity.loc[("direction_word", "up"), ["n", "pending", "status"]].tolist() == [
        9, 1, "pending"]  # fmt: skip
    assert purity.loc[("hold_word", "kept"), ["n", "pending", "status"]].tolist() == [
        0, 1, "pending"]  # fmt: skip
    complete = r6_purity(purity_frame(), make_lexicon(), 0.9).set_index(["kind", "name"])
    columns = ["n", "y", "pending", "purity", "status"]
    repo = ("term", "repo")
    assert purity.loc[repo, columns].tolist() == complete.loc[repo, columns].tolist()
    assert (complete["pending"] == 0).all()


# Carrying judgements over (eleventh amendment, K6)


def keyed(term: str, seg_id: int, monetary: str = "", span: str = "", **extra) -> dict:
    row = dict.fromkeys(lexicon_derivation.WORKSHEET_COLUMNS, "")
    row.update(doc_id="d", seg_id=str(seg_id), term=term, row_type="hit", span=span or term,
               sampled="True", monetary=monetary, **extra)  # fmt: skip
    return row


def test_judgements_carry_to_the_rows_that_still_exist() -> None:
    existing = pd.DataFrame([keyed("repo", 1, "n"), keyed("repo", 2, "y"), keyed("SLR", 3, "y")])
    # Segment 1's repo is gone, segment 2's remains, and segment 4 gives a new row.
    fresh = pd.DataFrame([keyed("repo", 2), keyed("SLR", 3), keyed("easing", 4)])
    out, new, removed = carry_judgements(existing, fresh)
    assert out["monetary"].tolist() == ["y", "y", ""]
    assert new.tolist() == [False, False, True]
    assert removed == 1
    assert out.drop(columns="monetary").equals(as_written_frame(fresh).drop(columns="monetary"))


def test_rows_sharing_a_key_carry_only_when_unambiguous() -> None:
    same = [keyed("repo", 1, "n"), keyed("repo", 1, "n")]
    mixed = [keyed("repo", 1, "n"), keyed("repo", 1, "y")]
    # The same judgements: they carry to fewer rows with the key.
    out, new, removed = carry_judgements(pd.DataFrame(same), pd.DataFrame([keyed("repo", 1)]))
    assert (out["monetary"].tolist(), new.tolist(), removed) == (["n"], [False], 1)
    # The same count: carried in order.
    out, _, _ = carry_judgements(pd.DataFrame(mixed), pd.DataFrame([keyed("repo", 1)] * 2))
    assert out["monetary"].tolist() == ["n", "y"]
    # Different judgements on fewer rows, or more rows than were judged: left blank.
    out, new, _ = carry_judgements(pd.DataFrame(mixed), pd.DataFrame([keyed("repo", 1)]))
    assert (out["monetary"].tolist(), new.tolist()) == ([""], [True])
    out, new, _ = carry_judgements(pd.DataFrame(same), pd.DataFrame([keyed("repo", 1)] * 3))
    assert out["monetary"].tolist() == ["", "", ""] and new.all()


def as_written_frame(frame: pd.DataFrame) -> pd.DataFrame:
    return lexicon_derivation.as_written(frame)


def test_a_segment_naming_another_central_bank_gives_no_row_or_count() -> None:
    lexicon = make_lexicon()
    text = "The Reserve Bank of India raised the CRR, and reduce risk."
    assert r6_segment(text, lexicon) == ([], Counter())
    rows, counts = r6_segment("The CRR was raised, to reduce risk.", lexicon)
    assert [r["term"] for r in rows] == ["cash reserve ratio"] and counts["down", "in_blocked"] == 1


def test_row_keys_and_judged_read_a_worksheet_as_written() -> None:
    rows, _ = r6_segment("The CRR was raised.", make_lexicon())
    fresh = pd.DataFrame([{"doc_id": "d", "seg_id": 1, **r, "sampled": True} for r in rows])
    written = pd.read_csv(io.StringIO(fresh.to_csv(index=False)), dtype=str, keep_default_na=False)
    assert row_keys(written) == row_keys(fresh)
    assert not judged(written)
    written.loc[0, "monetary"] = "y"
    assert judged(written) and row_keys(written) == row_keys(fresh)

"""Tests for the stance scoring engine, on synthetic sentences only (G1)."""

import copy
import math
from pathlib import Path

import pytest

from nrbnlp.stance import (
    FreezeError,
    document_scores,
    guard_held_out,
    guard_replacement,
    lexicon_from_values,
    load_lexicon,
    segment_hits,
)

# A toy lexicon with every role, a reverse two_way term, a blocked form and an anchor.
TERMS = [
    {"term": "cash reserve ratio", "role": "two_way", "polarity": "direct",
     "forms": ["CRR", "cash reserve ratio"]},
    {"term": "statutory liquidity requirement", "role": "two_way", "polarity": "direct",
     "forms": ["SLR"]},
    {"term": "refinancing facility", "role": "two_way", "polarity": "reverse",
     "forms": ["refinancing facility"]},
    {"term": "up", "role": "direction", "polarity": "up",
     "forms": ["raise", "raised", "increase", "increased", "expanded"]},
    {"term": "down", "role": "direction", "polarity": "down",
     "forms": ["cut", "reduce", "reduced", "decrease", "decreased"], "blocked": ["reduce risk"]},
    {"term": "tightening", "role": "one_way", "polarity": "hawkish", "forms": ["tightening"]},
    {"term": "reverse repo", "role": "one_way", "polarity": "hawkish", "forms": ["reverse repo"]},
    {"term": "repo", "role": "one_way", "polarity": "dovish", "forms": ["repo"]},
    {"term": "easing", "role": "one_way", "polarity": "dovish", "forms": ["easing"],
     "anchors": ["monetary"]},
    {"term": "negation", "role": "negator", "forms": ["did not", "was not", "will not"]},
]  # fmt: skip


def make_lexicon(terms: list[dict] = TERMS, frozen: bool = False):
    values = {
        "rules": [{"id": "R4", "window_tokens": 12}],
        "scoring": [{"id": "S7", "negation_tokens": 3}],
        "frozen": frozen,
        "terms": terms,
    }
    return lexicon_from_values(values, digest="toy")


LEXICON = make_lexicon()


def scored(text: str, lexicon=LEXICON) -> list[tuple[str, str]]:
    """(term, stance) of the hits that are not voided."""
    return [(h.term, h.stance) for h in segment_hits(text, lexicon) if not h.voided]


def edited(term: str, **changes) -> list[dict]:
    terms = copy.deepcopy(TERMS)
    for entry in terms:
        if entry["term"] == term:
            entry.update(changes)
    return terms


# The step 3.3 prompt's cases


def test_crr_decreased_scores_dovish() -> None:
    hits = segment_hits("CRR decreased from 4 percent to 3 percent", LEXICON)
    assert [(h.term, h.stance, h.direction, h.distance) for h in hits] == [
        ("cash reserve ratio", "dovish", "decreased", 1)
    ]


def test_crr_kept_unchanged_scores_nothing() -> None:
    assert scored("The CRR was kept unchanged at 4 percent.") == []


def test_reduce_risk_is_blocked() -> None:
    text = "Banks maintain the CRR to reduce risk."
    assert scored(text) == []
    unblocked = make_lexicon(edited("down", blocked=[]))
    assert scored(text, unblocked) == [("cash reserve ratio", "dovish")]


def test_tightened_matches_only_if_listed() -> None:
    text = "Monetary policy was tightened."
    assert scored(text) == []
    listed = make_lexicon(edited("tightening", forms=["tightening", "tightened"]))
    assert scored(text, listed) == [("tightening", "hawkish")]


def test_direction_word_never_counts_twice() -> None:
    assert scored("The NRB raised the CRR and the SLR.") == [("cash reserve ratio", "hawkish")]
    both = scored("The NRB raised the CRR and increased the SLR.")
    assert both == [
        ("cash reserve ratio", "hawkish"),
        ("statutory liquidity requirement", "hawkish"),
    ]


# Two-way terms and direction words (R4, S5)


@pytest.mark.parametrize(("fillers", "expected"), [(11, 1), (12, 0)])
def test_window_is_twelve_tokens(fillers: int, expected: int) -> None:
    # CRR at token 0, the direction word at fillers + 1: distance 12, then 13.
    assert len(scored("CRR " + "word " * fillers + "raised")) == expected


def test_numbers_are_not_tokens() -> None:
    assert scored("CRR " + "word " * 11 + "5.5 percent 2024 raised") == []
    assert scored("CRR " + "word " * 10 + "5.5 2024 raised") == [("cash reserve ratio", "hawkish")]


def test_nearest_direction_word_wins() -> None:
    assert scored("Rates were cut while the CRR was raised.") == [("cash reserve ratio", "hawkish")]


def test_equidistant_up_and_down_cancel() -> None:
    assert scored("They raised CRR cut.") == []


def test_no_direction_word_across_segments() -> None:
    scores = document_scores([("The CRR", True), ("was raised sharply", True)], LEXICON)
    assert scores["hawkish_hits"] == scores["dovish_hits"] == 0


def test_direction_word_alone_never_scores() -> None:
    assert scored("Rates were raised and then cut.") == []


def test_reverse_term_scores_the_other_way() -> None:
    assert scored("The refinancing facility was expanded.") == [("refinancing facility", "dovish")]
    assert scored("The refinancing facility was reduced.") == [("refinancing facility", "hawkish")]


# One-way terms and matching order (S3, S6)


def test_one_way_term_scores_alone() -> None:
    assert scored("The NRB announced a tightening.") == [("tightening", "hawkish")]


def test_longest_match_reverse_repo_is_not_repo() -> None:
    assert scored("The NRB conducted reverse repo auctions.") == [("reverse repo", "hawkish")]
    assert scored("It held reverse repo and repo auctions.") == [
        ("reverse repo", "hawkish"),
        ("repo", "dovish"),
    ]


def test_consumed_direction_word_is_not_matched_again() -> None:
    terms = edited("up", forms=["raised", "tightened"])
    terms.append({"term": "tightened", "role": "one_way", "polarity": "hawkish",
                  "forms": ["tightened"]})  # fmt: skip
    lexicon = make_lexicon(terms)
    assert scored("The CRR was tightened.", lexicon) == [("cash reserve ratio", "hawkish")]
    assert scored("Policy was tightened.", lexicon) == [("tightened", "hawkish")]


def test_anchor_required_within_window() -> None:
    assert scored("A monetary easing was announced.") == [("easing", "dovish")]
    assert scored("Easing of import restrictions continued.") == []
    assert scored("monetary " + "word " * 12 + "easing") == []


# Negation (S7)


@pytest.mark.parametrize(("text", "voided"), [
    ("The NRB did not further quickly raise the CRR.", True),
    ("The NRB did not further very quickly raise the CRR.", False),
])  # fmt: skip
def test_negator_voids_within_three_tokens(text: str, voided: bool) -> None:
    hits = segment_hits(text, LEXICON)
    assert [(h.term, h.voided) for h in hits] == [("cash reserve ratio", voided)]


def test_negated_one_way_is_counted_separately() -> None:
    scores = document_scores([("The NRB was not tightening.", True)], LEXICON)
    assert (scores["hawkish_hits"], scores["negated_hits"]) == (0, 1)


# Document scores (S1, S8, S9)


def test_debris_is_never_scored() -> None:
    scores = document_scores(
        [("The CRR was raised.", False), ("Nothing here bears on policy.", True)], LEXICON
    )
    assert scores["prose_segments"] == 1
    assert scores["hawkish_hits"] == 0


def test_segment_counts_once_per_polarity_and_can_count_for_both() -> None:
    segments = [
        ("The NRB raised the CRR and held reverse repo and repo auctions.", True),
        ("No policy terms appear in this sentence.", True),
    ]
    scores = document_scores(segments, LEXICON)
    assert (scores["hawkish_hits"], scores["dovish_hits"]) == (2, 1)
    assert (scores["hawkish_segments"], scores["dovish_segments"]) == (1, 1)
    assert scores["hawkish_intensity"] == scores["dovish_intensity"] == 50.0
    assert scores["net_stance"] == pytest.approx(1 / 3)
    assert scores["lexicon_sha256"] == "toy"


def test_net_stance_is_nan_without_hits() -> None:
    scores = document_scores([("Nothing here bears on policy.", True)], LEXICON)
    assert math.isnan(scores["net_stance"])
    assert scores["hawkish_intensity"] == 0.0


# Loading and safeguards


def test_committed_lexicon_loads_with_its_parameters() -> None:
    path = Path(__file__).resolve().parents[1] / "data" / "stance_lexicon" / "hawkish_dovish.yaml"
    lexicon = load_lexicon(path)
    assert (lexicon.window, lexicon.negation, lexicon.frozen) == (12, 3, False)
    assert len(lexicon.digest) == 12


@pytest.mark.parametrize(("change", "message"), [
    ({"role": "modal"}, "unknown role"),
    ({"polarity": "up"}, "not valid for two_way"),
    ({"forms": []}, "no forms"),
    ({"forms": ["4.5"]}, "has no tokens"),
])  # fmt: skip
def test_invalid_entries_are_refused(change: dict, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        make_lexicon(edited("cash reserve ratio", **change))


def test_form_in_two_entries_of_one_pass_is_refused() -> None:
    with pytest.raises(ValueError, match="belongs to both"):
        make_lexicon(edited("repo", forms=["repo", "tightening"]))


def test_held_out_documents_need_a_frozen_lexicon() -> None:
    splits = {"lexicon_dev": ["mp_dev"], "lexicon_test": ["mp_test"]}
    guard_held_out(["mp_dev"], splits, LEXICON)
    with pytest.raises(FreezeError, match="mp_test"):
        guard_held_out(["mp_dev", "mp_test"], splits, LEXICON)
    guard_held_out(["mp_test"], splits, make_lexicon(frozen=True))


def test_held_out_scores_from_another_lexicon_are_never_replaced() -> None:
    splits = {"lexicon_dev": ["mp_dev"], "lexicon_test": ["mp_test"]}
    lexicon = make_lexicon(frozen=True)  # digest "toy"
    guard_replacement([("mp_test", "toy"), ("mp_dev", "other")], splits, lexicon)
    with pytest.raises(FreezeError, match="mp_test"):
        guard_replacement([("mp_test", "other")], splits, lexicon)

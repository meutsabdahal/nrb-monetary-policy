"""Tests for the stance scoring engine, on synthetic sentences only (G1)."""

import copy
import math
from pathlib import Path

import pytest
import yaml

from nrbnlp import stance
from nrbnlp.stance import (
    VERSIONS,
    FreezeError,
    document_scores,
    guard_held_out,
    guard_replacement,
    lexicon_from_values,
    load_lexicon,
    names_other_bank,
    segment_hits,
    segment_holds,
    segment_occurrences,
    unversioned,
    version_of,
    versioned,
    without_rate_terms,
)

ROOT = Path(__file__).resolve().parents[1]
STANCE_CONFIG = yaml.safe_load((ROOT / "config" / "config.yaml").read_text(encoding="utf-8"))[
    "stance"
]
# The scoring settings of config's stance section: the decided hold words, tie rule,
# negators, negation window and rate terms.
SETTINGS = {key: STANCE_CONFIG[key] for key in stance.SETTINGS}
EXCLUDING = VERSIONS[1]

# A toy lexicon with every role, a reverse two_way term, a rate term, a blocked form and
# an anchor.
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
    {"term": "policy rate", "role": "two_way", "polarity": "direct", "forms": ["policy rate"],
     "rate_term": True},
]  # fmt: skip


def make_lexicon(terms: list[dict] = TERMS, frozen: bool = False, settings=SETTINGS):
    values = {"rules": [{"id": "R4", "window_tokens": 12}], "frozen": frozen, "terms": terms}
    return lexicon_from_values(values, settings, digest="toy")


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


@pytest.mark.parametrize(("text", "expected"), [
    ("They raised CRR cut.", "hawkish"),
    ("They cut CRR raised.", "dovish"),
])  # fmt: skip
def test_equidistant_up_and_down_word_before_wins_and_is_flagged(text, expected) -> None:
    hits = segment_hits(text, LEXICON)
    assert [(h.term, h.stance, h.tie) for h in hits] == [("cash reserve ratio", expected, True)]


def test_raised_crr_and_cut_slr_gives_one_hit_each() -> None:
    hits = segment_hits("The NRB raised the CRR and cut the SLR.", LEXICON)
    assert [(h.term, h.stance, h.direction, h.tie) for h in hits] == [
        ("cash reserve ratio", "hawkish", "raised", True),
        ("statutory liquidity requirement", "dovish", "cut", False),
    ]


# Hold words (S11)


def test_unchanged_instrument_does_not_borrow_a_nearby_direction_word() -> None:
    text = "the CRR was kept unchanged though other rates were raised"
    assert segment_hits(text, LEXICON) == []


def test_holds_name_the_hold_word_and_the_direction_word_left_free() -> None:
    holds = segment_holds("the CRR was kept unchanged though other rates were raised", LEXICON)
    assert [(h.term, h.hold_word, h.distance, h.direction, h.direction_distance)
            for h in holds] == [("cash reserve ratio", "kept", 2, "raised", 8)]  # fmt: skip
    assert segment_holds("The CRR was raised.", LEXICON) == []


def test_a_blocked_collocation_stops_a_hold_word_from_holding() -> None:
    blocked = make_lexicon(settings={**SETTINGS, "hold_word_blocked": {"kept": ["kept rising"]}})
    # "kept" is 3 tokens from the CRR and "raised" 7: held, unless "kept rising" is blocked.
    text = "The CRR, as inflation kept rising, was later raised further."
    assert scored(text) == []
    assert scored(text, blocked) == [("cash reserve ratio", "hawkish")]
    assert segment_holds(text, blocked) == []
    # The instruction's example: "raised" (2 tokens) is nearer than "kept" (4), so the
    # CRR scores hawkish whether or not "kept rising" is blocked.
    example = "inflation kept rising and the CRR was raised"
    assert scored(example) == scored(example, blocked) == [("cash reserve ratio", "hawkish")]
    # "kept" elsewhere still holds.
    assert scored("The CRR was kept, though rates were raised.", blocked) == []


@pytest.mark.parametrize(("blocked", "message"), [
    ({"rising": ["kept rising"]}, "is not a hold word"),
    ({"kept": ["remained high"]}, "does not contain"),
])  # fmt: skip
def test_invalid_hold_word_collocations_are_refused(blocked: dict, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        make_lexicon(settings={**SETTINGS, "hold_word_blocked": blocked})


def test_hold_word_as_near_as_the_direction_word_holds_the_instrument() -> None:
    assert segment_hits("Kept CRR raised.", LEXICON) == []
    # A hold word farther than the direction word does not.
    assert scored("The CRR was raised and later kept unchanged.") == [
        ("cash reserve ratio", "hawkish")
    ]


def test_held_instrument_leaves_its_direction_word_to_another() -> None:
    # The CRR is nearer "raised" but held, so the SLR takes it; one hold word is not
    # consumed by holding.
    assert scored("The CRR unchanged, raised in turn the SLR.") == [
        ("statutory liquidity requirement", "hawkish")
    ]
    assert scored("The CRR and SLR unchanged, raised.") == []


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


# Blocked forms (S4)


def test_a_blocked_form_needs_one_of_its_entrys_forms() -> None:
    # "interbank rate" is the tokens INTERBANK RATE, which never contain "policy rate".
    with pytest.raises(ValueError, match="contains none of its forms"):
        make_lexicon(edited("policy rate", blocked=["interbank rate"]))
    lexicon = make_lexicon(edited("policy rate", blocked=["inter-policy rate"]))
    assert scored("The inter-policy rate was raised.", lexicon) == []
    assert scored("The policy rate was raised.", lexicon) == [("policy rate", "hawkish")]


# Other central banks (S13)


@pytest.mark.parametrize("text", [
    "The Reserve Bank of India raised the CRR.",
    "The RBI raised the CRR and the NRB raised the SLR.",
    "The People’s Bank of China raised the CRR.",
    "Like other central banks, the NRB raised the CRR.",
    "The Fed raised rates and the NRB raised the CRR.",
])  # fmt: skip
def test_a_segment_naming_another_central_bank_is_not_scored(text: str) -> None:
    assert names_other_bank(text, LEXICON)
    assert segment_hits(text, LEXICON) == []
    assert segment_holds(text, LEXICON) == []
    assert segment_occurrences(text, LEXICON) == []


@pytest.mark.parametrize("text", [
    "The federal government raised the CRR.",
    "The central bank raised the CRR.",
    "The NRB raised the CRR as other banks did.",
])  # fmt: skip
def test_names_match_as_runs_of_tokens(text: str) -> None:
    # FEDERAL is not FED, and "central bank" is not the plural "central banks".
    assert not names_other_bank(text, LEXICON)
    assert scored(text) == [("cash reserve ratio", "hawkish")]


def test_an_unscored_segment_still_counts_in_the_denominator() -> None:
    segments = [("The Reserve Bank of India raised the CRR.", True), ("The CRR was raised.", True)]
    scores = document_scores(segments, LEXICON)
    assert scores["prose_segments"] == 2
    assert (scores["hawkish_hits"], scores["hawkish_intensity"]) == (1, 50.0)


def test_the_other_central_banks_come_from_config() -> None:
    lexicon = make_lexicon(settings={**SETTINGS, "other_central_banks": ["Bank of Korea"]})
    assert scored("The Bank of Korea raised the CRR.", lexicon) == []
    assert scored("The RBI raised the CRR.", lexicon) == [("cash reserve ratio", "hawkish")]


# Negation (S7)


@pytest.mark.parametrize(("text", "voided"), [
    ("The NRB did not further quickly raise the CRR.", True),
    ("The NRB did not further very quickly raise the CRR.", False),
    ("The NRB cannot raise the CRR.", True),
    ("Never was the CRR raised.", True),
])  # fmt: skip
def test_negator_voids_within_three_tokens(text: str, voided: bool) -> None:
    hits = segment_hits(text, LEXICON)
    assert [(h.term, h.voided) for h in hits] == [("cash reserve ratio", voided)]


def test_policy_rate_has_not_been_raised_scores_nothing() -> None:
    hits = segment_hits("The policy rate has not been raised.", LEXICON)
    assert [(h.term, h.voided) for h in hits] == [("policy rate", True)]
    scores = document_scores([("The policy rate has not been raised.", True)], LEXICON)
    assert (scores["hawkish_hits"], scores["dovish_hits"], scores["negated_hits"]) == (0, 0, 1)


def test_negator_before_the_instrument_voids_its_hit() -> None:
    # "not" is 2 tokens before the CRR and 7 before "raised".
    hits = segment_hits("Not the CRR, which the bank then raised.", LEXICON)
    assert [(h.term, h.voided) for h in hits] == [("cash reserve ratio", True)]


def test_negators_and_window_come_from_config() -> None:
    lexicon = make_lexicon(settings={**SETTINGS, "negators": ["hardly"], "negation_window": 1})
    assert [h.voided for h in segment_hits("The NRB hardly raised the CRR.", lexicon)] == [True]
    assert [h.voided for h in segment_hits("The NRB did not raise the CRR.", lexicon)] == [False]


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


# Rate terms and the two versions (S12)


def test_rate_term_hit_counts_in_the_all_terms_figures_only() -> None:
    scores = document_scores([("The policy rate was raised.", True)], LEXICON)
    assert (scores["hawkish_hits"], scores["hawkish_intensity"]) == (1, 100.0)
    excluded = {name: scores[versioned(name, EXCLUDING)] for name in ("hawkish_hits",
                "hawkish_intensity", "net_stance")}  # fmt: skip
    assert excluded["hawkish_hits"] == 0 and excluded["hawkish_intensity"] == 0.0
    assert math.isnan(excluded["net_stance"])


def test_without_rate_terms_a_shared_direction_word_goes_to_the_other_instrument() -> None:
    text = "The NRB raised the policy rate and the CRR."
    assert scored(text) == [("policy rate", "hawkish")]
    assert scored(text, without_rate_terms(LEXICON)) == [("cash reserve ratio", "hawkish")]
    scores = document_scores([(text, True)], LEXICON)
    assert scores["hawkish_hits"] == scores[versioned("hawkish_hits", EXCLUDING)] == 1


def test_every_figure_is_given_in_both_versions() -> None:
    scores = document_scores([("The CRR was raised.", True)], LEXICON)
    figures = ["hawkish_segments", "dovish_segments", "hawkish_intensity", "dovish_intensity",
               "hawkish_hits", "dovish_hits", "negated_hits", "net_stance"]  # fmt: skip
    assert list(scores) == [
        "prose_segments",
        *(versioned(name, version) for version in VERSIONS for name in figures),
        "lexicon_sha256",
    ]
    assert all(version_of(versioned(name, v)) == v for v in VERSIONS for name in figures)
    assert all(unversioned(versioned(name, v)) == name for v in VERSIONS for name in figures)


def test_rate_term_flags_must_match_config() -> None:
    with pytest.raises(ValueError, match="does not list"):
        make_lexicon(settings={**SETTINGS, "rate_terms": []})
    with pytest.raises(ValueError, match="lists"):
        make_lexicon(edited("policy rate", rate_term=False))
    with pytest.raises(ValueError, match="not true or false"):
        make_lexicon(edited("policy rate", rate_term="yes"))


def test_net_stance_is_nan_without_hits() -> None:
    scores = document_scores([("Nothing here bears on policy.", True)], LEXICON)
    assert math.isnan(scores["net_stance"])
    assert scores["hawkish_intensity"] == 0.0


# Loading and safeguards


def test_committed_lexicon_loads_with_its_parameters() -> None:
    path = ROOT / "data" / "stance_lexicon" / "hawkish_dovish.yaml"
    lexicon = load_lexicon(path, SETTINGS)
    assert (lexicon.window, lexicon.negation, lexicon.frozen) == (12, 3, True)
    assert lexicon.hold_words == tuple(STANCE_CONFIG["hold_words"])
    assert len(lexicon.digest) == 12


def test_the_frozen_lexicon_has_the_digest_recorded_in_config() -> None:
    # Any change to the lexicon file or its scoring settings after the freeze fails here.
    lexicon = load_lexicon(ROOT / "data" / "stance_lexicon" / "hawkish_dovish.yaml", SETTINGS)
    assert lexicon.frozen
    assert lexicon.digest == STANCE_CONFIG["frozen_lexicon_sha256"]


def test_digest_covers_the_lexicon_file_and_its_scoring_settings(tmp_path: Path) -> None:
    path = tmp_path / "lexicon.yaml"
    path.write_text(yaml.safe_dump({"rules": [{"id": "R4", "window_tokens": 12}],
                                    "frozen": True, "terms": TERMS}), encoding="utf-8")  # fmt: skip
    # Without the configured hold word collocations, so that hold_words can change alone.
    settings = {**SETTINGS, "hold_word_blocked": {}}
    digest = load_lexicon(path, settings).digest
    assert load_lexicon(path, dict(settings)).digest == digest
    for key, value in (("negators", ["not"]), ("hold_words", ["kept"]), ("negation_window", 2),
                       ("hold_word_blocked", {"kept": ["kept rising"]}),
                       ("other_central_banks", ["RBI"])):  # fmt: skip
        assert load_lexicon(path, {**settings, key: value}).digest != digest


def test_config_names_the_engines_versions_and_tie_rule() -> None:
    assert tuple(STANCE_CONFIG["versions"]) == VERSIONS
    assert STANCE_CONFIG["tie_rule"] in stance.TIE_RULES


@pytest.mark.parametrize(("change", "message"), [
    ({"role": "modal"}, "unknown role"),
    ({"polarity": "up"}, "not valid for two_way"),
    ({"forms": []}, "no forms"),
    ({"forms": ["4.5"]}, "has no tokens"),
    ({"role": "negator", "polarity": None}, "unknown role"),
])  # fmt: skip
def test_invalid_entries_are_refused(change: dict, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        make_lexicon(edited("cash reserve ratio", **change))


@pytest.mark.parametrize(("settings", "message"), [
    # Without the configured collocations, whose hold word would no longer be listed.
    ({"hold_words": ["raised"], "hold_word_blocked": {}}, "also a form of up"),
    ({"negators": ["CRR"]}, "also a form of cash reserve ratio"),
    ({"negators": ["4.5"]}, "has no tokens"),
    ({"other_central_banks": ["4.5"]}, "has no tokens"),
    ({"tie_rule": "cancel"}, "not one of"),
])  # fmt: skip
def test_invalid_scoring_settings_are_refused(settings: dict, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        make_lexicon(settings={**SETTINGS, **settings})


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


def test_segment_occurrences_are_the_engines_resolved_matches() -> None:
    found = stance.segment_occurrences(
        "Reverse repo auctions continued, and the CRR was raised to reduce risk.", LEXICON
    )
    assert [(o.term, o.role, o.form, o.start) for o in found] == [
        ("reverse repo", "one_way", "reverse repo", 0),
        ("cash reserve ratio", "two_way", "CRR", 6),
        ("up", "direction", "raised", 8),
    ]  # "repo" is inside the longer form, and "reduce" inside the blocked "reduce risk"

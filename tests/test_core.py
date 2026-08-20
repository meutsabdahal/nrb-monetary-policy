"""Unit tests for the deterministic, model-free parts of the pipeline.

These cover the maths that must be exactly right (LM proportions, stance index,
agreement metrics, decision logic) without loading any transformer.
"""
import numpy as np

from nrbnlp.lm_scoring import score_lm
from nrbnlp.preprocessing import (clean_text, filter_prose_segments,
                                  split_sentences_english, split_sentences_nepali,
                                  tokenize_words)
from nrbnlp.stance_index import score_stance
from nrbnlp.validation import (direction_agreement, paired_measure_agreement,
                               sentence_label_agreement)


def test_tokenize_keeps_modals():
    toks = tokenize_words("Inflation may rise; we could tighten.")
    assert "may" in toks and "could" in toks  # modals preserved for LM


def test_clean_dehyphenates():
    assert "inflation" in clean_text("infla-\ntion pressure")


def test_nepali_sentence_split_on_danda():
    text = "पहिलो वाक्य। दोस्रो वाक्य।"
    assert len(split_sentences_nepali(text)) == 2


def test_english_sentence_split():
    sents = split_sentences_english("Rates held. Inflation eased. Growth returned.")
    assert len(sents) == 3


def test_rupee_abbreviation_does_not_split_sentence():
    # The real failure: punkt broke after "Rs." and stranded the figure, so
    # "...increased to Rs." and "1435.14 billion a year ago." scored separately.
    text = "Market capitalization increased to Rs. 1435.14 billion a year ago."
    sents = split_sentences_english(text)
    assert len(sents) == 1
    assert "Rs. 1435.14 billion" in sents[0]


def test_paragraph_marker_is_not_a_sentence():
    # NRB numbers its policy paragraphs; the bare marker is structure, not prose.
    text = "Growth returned.\n21. Stock market remained stable in the review year."
    sents = split_sentences_english(text)
    assert not any(s.strip() == "21." for s in sents)
    assert any("Stock market remained stable" in s for s in sents)


def test_paragraph_marker_does_not_eat_decimals():
    # A decimal figure at line start must survive: 4 digits, and no space
    # after the point, so the marker pattern cannot match it.
    sents = split_sentences_english("Reserves rose.\n1435.14 billion was recorded.")
    assert any("1435.14" in s for s in sents)


def test_prose_filter_drops_annex_debris():
    debris = ["0.", "4.0.", "The Rs.", "87 crores.", "12. 85, 995.0"]
    assert filter_prose_segments(debris) == []


def test_prose_filter_keeps_policy_sentences():
    keep = [
        "Inflation remained within the target range during the review period.",
        "The policy rate was reduced to 5.0 percent in mid-July 2020.",
    ]
    assert filter_prose_segments(keep) == keep


def test_prose_filter_is_content_blind():
    # Hawkish and dovish sentences of equal shape must fare identically, or the
    # filter would bias the stance index it feeds.
    hawk = "The Bank will tighten policy to contain inflationary pressure ahead."
    dove = "The Bank will ease policy to support credit expansion and recovery."
    assert filter_prose_segments([hawk, dove]) == [hawk, dove]


def test_prose_filter_rejects_digit_heavy_row():
    # Clears the token bar (5 alphabetic tokens) but is overwhelmingly digits.
    row = "Total deposit credit ratio 1234.5 2345.6 3456.7 4567.8 5678.9 6789.0"
    assert filter_prose_segments([row]) == []


def test_lm_uncertainty_proportion():
    lm_dict = {
        "uncertainty": {"may", "uncertain", "possibly"},
        "negative": set(), "positive": set(), "litigious": set(),
        "strong_modal": {"will", "must"}, "weak_modal": {"may", "could"},
        "constraining": set(),
    }
    s = score_lm("d", "inflation may rise possibly and will persist", lm_dict)
    # 7 tokens: uncertainty hits = may, possibly = 2/7
    assert abs(s.uncertainty - 2 / 7) < 1e-9
    # modal confidence = strong / (strong+weak) = will(1) / (will + may) = 1/2
    assert abs(s.modal_confidence - 0.5) < 1e-9


def test_stance_index_direction():
    hawkish = ["tighten", "inflationary", "price stability"]
    dovish = ["ease", "stimulus"]
    s = score_stance("d", "We will tighten amid inflationary price stability risks.", hawkish, dovish)
    assert s.hawkish_hits == 3 and s.dovish_hits == 0
    assert s.net_stance == 1.0 and s.stance_direction == "hawkish"


def _rules(**kw):
    from nrbnlp.stance_index import StanceRules
    kw.setdefault("anchors", ["inflation", "policy rate", "liquidity"])
    kw.setdefault("require_anchor", set())
    kw.setdefault("blocked", {})
    return StanceRules(**kw)


def test_anchor_rule_keeps_monetary_sense():
    r = _rules(require_anchor={"contain"})
    s = score_stance("d", "Monetary management will contain inflation within 6.5 percent.",
                     ["contain"], [], r)
    assert s.hawkish_hits == 1


def test_anchor_rule_drops_non_monetary_sense():
    # "contain the spread of COVID19" is not a tightening signal
    r = _rules(require_anchor={"contain"})
    s = score_stance("d", "Measures adopted worldwide to contain the spread of COVID19.",
                     ["contain"], [], r)
    assert s.hawkish_hits == 0


def test_blocked_collocation_drops_loan_recovery():
    r = _rules(blocked={"recovery": ["loan recovery", "recovery of loan"]})
    s = score_stance("d", "Notices related to loan recovery during the lockdown.",
                     [], ["recovery"], r)
    assert s.dovish_hits == 0


def test_blocked_collocation_keeps_economic_recovery():
    r = _rules(blocked={"recovery": ["loan recovery", "recovery of loan"]})
    s = score_stance("d", "Policy will support the economic recovery.", [], ["recovery"], r)
    assert s.dovish_hits == 1


def test_rules_are_optional():
    # Without rules the v0 behaviour is unchanged.
    s = score_stance("d", "Measures to contain the spread of COVID19.", ["contain"], [])
    assert s.hawkish_hits == 1


def test_stance_whole_word_boundary():
    # 'cut' must not fire inside 'circuit'
    s = score_stance("d", "the circuit stayed open", ["hike"], ["cut"])
    assert s.hawkish_hits == 0 and s.dovish_hits == 0


def test_paired_agreement_perfect():
    a = [0.1, 0.2, 0.3, 0.4]
    r = paired_measure_agreement(a, a)
    assert r["mad"] == 0.0 and abs(r["spearman"] - 1.0) < 1e-9


def test_direction_agreement():
    assert direction_agreement(["hawkish", "dovish"], ["hawkish", "hawkish"]) == 0.5


def test_sentence_label_agreement_kappa():
    r = sentence_label_agreement(["positive", "negative", "neutral"],
                                 ["positive", "negative", "neutral"])
    assert r["label_agreement"] == 1.0 and abs(r["cohen_kappa"] - 1.0) < 1e-9


def _instr_rules():
    from nrbnlp.stance_index import StanceRules
    return StanceRules(
        anchors=[], require_anchor=set(), blocked={},
        two_way=["cash reserve", "policy rate"],
        tightening=["increase", "increased", "raised"],
        easing=["reduce", "reduced", "decreased", "waived"],
    )


def test_instrument_counts_hawkish_when_raised():
    # Real sentence, mp_2079_80.
    s = score_stance("d", "The cash reserve ratio to be maintained by the BFIs will be "
                          "increased by 1 percentage point to 4 percent.",
                     [], [], _instr_rules())
    assert (s.hawkish_hits, s.dovish_hits) == (1, 0)


def test_instrument_counts_dovish_when_cut():
    # Real sentence, mp_2077_78. v0 counted this HAWKISH.
    s = score_stance("d", "Cash Reserve Ratio (CRR) decreased from 4 percent to 3 percent.",
                     [], [], _instr_rules())
    assert (s.hawkish_hits, s.dovish_hits) == (0, 1)


def test_instrument_ignored_when_unchanged():
    # Real sentence, mp_2080_81. Carries no stance either way.
    s = score_stance("d", "Cash Reserve Ratio (CRR) and the Statutory Liquidity Ratio "
                          "(SLR) have been kept unchanged.", [], [], _instr_rules())
    assert (s.hawkish_hits, s.dovish_hits) == (0, 0)


def test_direction_word_not_double_counted():
    # "reduced" must score once via the instrument, not again as a plain term.
    r = _instr_rules()
    s = score_stance("d", "The policy rate was reduced to 5 percent.", [], ["reduced"], r)
    assert s.dovish_hits == 1

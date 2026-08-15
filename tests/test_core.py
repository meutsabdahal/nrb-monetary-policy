"""Unit tests for the deterministic, model-free parts of the pipeline.

These cover the maths that must be exactly right (LM proportions, stance index,
agreement metrics, decision logic) without loading any transformer.
"""
import numpy as np

from nrbnlp.lm_scoring import score_lm
from nrbnlp.preprocessing import (clean_text, split_sentences_english,
                                  split_sentences_nepali, tokenize_words)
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

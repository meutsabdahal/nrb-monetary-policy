"""Tests for the FinBERT comparison instrument, on a tiny random model and toy results.

No test downloads or loads ProsusAI/finbert: classify runs on a two-layer BERT built
here, with the same labels, so batching, truncation and order can be checked.
"""

import json
import math

import pytest
import torch
from transformers import BertConfig, BertForSequenceClassification, BertTokenizerFast

from nrbnlp.finbert import (
    LABELS,
    cache_key,
    cached_classify,
    classify,
    document_scores,
    model_labels,
)

VOCAB = [
    "[PAD]", "[UNK]", "[CLS]", "[SEP]", "[MASK]",
    "the", "bank", "raised", "cut", "rate", "inflation", "rose", "fell", "growth", "will",
    ".", ",",
]  # fmt: skip

TEXTS = [
    "The bank raised the rate.",
    "Inflation rose.",
    "The bank will cut the rate and growth fell, the bank will cut the rate.",
    "Growth fell.",
    "The rate will rise.",
]


@pytest.fixture(scope="module")
def tiny(tmp_path_factory):
    vocab = tmp_path_factory.mktemp("tiny") / "vocab.txt"
    vocab.write_text("\n".join(VOCAB) + "\n", encoding="utf-8")
    tokenizer = BertTokenizerFast(vocab_file=str(vocab), do_lower_case=True)
    torch.manual_seed(0)
    config = BertConfig(
        vocab_size=len(VOCAB),
        hidden_size=8,
        num_hidden_layers=2,
        num_attention_heads=2,
        intermediate_size=16,
        max_position_embeddings=64,
        num_labels=3,
        id2label=dict(enumerate(LABELS)),
        label2id={label: i for i, label in enumerate(LABELS)},
    )
    return tokenizer, BertForSequenceClassification(config).eval()


def result(p_positive, p_negative, label, truncated=False):
    p_neutral = 1 - p_positive - p_negative
    return {
        "pieces": 3,
        "truncated": truncated,
        "p_positive": p_positive,
        "p_negative": p_negative,
        "p_neutral": p_neutral,
        "label": label,
    }


def test_classify_gives_probabilities_and_the_most_probable_label(tiny):
    tokenizer, model = tiny
    out = classify(TEXTS, tokenizer, model, batch_size=2, max_length=64)
    assert len(out) == len(TEXTS)
    for row in out:
        probabilities = {label: row[f"p_{label}"] for label in LABELS}
        assert sum(probabilities.values()) == pytest.approx(1, abs=1e-6)
        assert row["label"] == max(probabilities, key=probabilities.get)


def test_classify_returns_input_order_whatever_the_batching(tiny):
    # Batches are formed in order of length; each text must keep its own result.
    tokenizer, model = tiny
    batched = classify(TEXTS, tokenizer, model, batch_size=2, max_length=64)
    for text, row in zip(TEXTS, batched, strict=True):
        alone = classify([text], tokenizer, model, batch_size=1, max_length=64)[0]
        for label in LABELS:
            assert row[f"p_{label}"] == pytest.approx(alone[f"p_{label}"], abs=1e-5)
        assert row["pieces"] == alone["pieces"]


def test_classify_counts_pieces_and_flags_truncation(tiny):
    # "Inflation rose." is 3 pieces (with the full stop); room is max_length - 2.
    tokenizer, model = tiny
    out = classify(["Inflation rose.", TEXTS[2]], tokenizer, model, batch_size=2, max_length=5)
    assert out[0]["pieces"] == 3 and not out[0]["truncated"]
    assert out[1]["pieces"] > 3 and out[1]["truncated"]
    exact = classify(["Inflation rose."], tokenizer, model, batch_size=1, max_length=4)
    assert exact[0]["truncated"]


def test_classify_unknown_words_are_scored_not_dropped(tiny):
    tokenizer, model = tiny
    out = classify(["Remittances surged sharply."], tokenizer, model, batch_size=1, max_length=64)
    assert out[0]["pieces"] == 4  # three [UNK] and the full stop


def test_classify_nothing_gives_nothing(tiny):
    tokenizer, model = tiny
    assert classify([], tokenizer, model, batch_size=4, max_length=64) == []


def test_model_labels_must_be_finbert_labels(tiny):
    _, model = tiny
    assert model_labels(model) == list(LABELS)
    other = BertForSequenceClassification(
        BertConfig(
            vocab_size=len(VOCAB),
            hidden_size=8,
            num_hidden_layers=1,
            num_attention_heads=2,
            intermediate_size=16,
            num_labels=2,
        )
    )
    with pytest.raises(ValueError, match="not positive, negative, neutral"):
        model_labels(other)


def test_document_scores_weights_by_words():
    texts = [
        "Inflation rose sharply this year.",  # 5 words
        "Growth fell.",  # 2 words
        "The 2024 rate is 5.5 percent.",  # 4 words: numbers are not words
    ]
    results = [
        result(0.7, 0.1, "positive"),
        result(0.1, 0.8, "negative"),
        result(0.2, 0.2, "neutral"),
    ]
    row = document_scores(texts, results)
    # (5 x 0.6 + 2 x -0.7 + 4 x 0.0) / 11 = 1.6 / 11
    assert row["pos_minus_neg"] == pytest.approx(1.6 / 11)
    assert row["sentences"] == 3
    assert row["words"] == 11
    assert row["share_positive"] == pytest.approx(1 / 3)
    assert row["share_negative"] == pytest.approx(1 / 3)
    assert row["share_neutral"] == pytest.approx(1 / 3)
    assert row["truncated"] == 0


def test_document_scores_label_shares_are_of_sentences_not_words():
    texts = ["One two three four five six seven eight nine.", "Ten.", "Eleven."]
    results = [
        result(0.9, 0.0, "positive"),
        result(0.0, 0.0, "neutral"),
        result(0.0, 0.0, "neutral"),
    ]
    row = document_scores(texts, results)
    assert row["share_positive"] == pytest.approx(1 / 3)
    assert row["share_neutral"] == pytest.approx(2 / 3)
    assert row["pos_minus_neg"] == pytest.approx(9 * 0.9 / 11)


def test_document_scores_counts_truncated_sentences():
    texts = ["Growth fell.", "Inflation rose."]
    results = [result(0.1, 0.1, "neutral", truncated=True), result(0.1, 0.1, "neutral")]
    assert document_scores(texts, results)["truncated"] == 1


def test_document_scores_without_sentences_are_nan():
    row = document_scores([], [])
    assert row["sentences"] == 0 and row["words"] == 0
    assert math.isnan(row["pos_minus_neg"])
    assert all(math.isnan(row[f"share_{label}"]) for label in LABELS)


def key(texts, **changes):
    values = {"model": "m", "revision": "abc", "batch_size": 2, "max_length": 64, **changes}
    return cache_key(
        values["model"], values["revision"], values["batch_size"], values["max_length"], texts
    )


def counting_classifier(calls):
    def classifier(texts):
        calls.append(list(texts))
        return [result(0.5, 0.25, "positive") for _ in texts]

    return classifier


def test_cache_is_read_instead_of_scoring_on_a_rerun(tmp_path):
    path, calls = tmp_path / "d.finbert.cache.json", []
    first, from_cache = cached_classify(TEXTS, path, key(TEXTS), counting_classifier(calls))
    assert not from_cache and len(calls) == 1

    def refuse(texts):
        raise AssertionError("scored although the cache matches")

    second, from_cache = cached_classify(TEXTS, path, key(TEXTS), refuse)
    assert from_cache and second == first


@pytest.mark.parametrize(
    "changes",
    [{"revision": "def"}, {"model": "other"}, {"batch_size": 4}, {"max_length": 128}],
)
def test_cache_is_not_used_when_a_setting_changes(tmp_path, changes):
    path, calls = tmp_path / "d.finbert.cache.json", []
    cached_classify(TEXTS, path, key(TEXTS), counting_classifier(calls))
    _, from_cache = cached_classify(TEXTS, path, key(TEXTS, **changes), counting_classifier(calls))
    assert not from_cache and len(calls) == 2
    assert json.loads(path.read_text(encoding="utf-8"))["key"] == key(TEXTS, **changes)


def test_cache_is_not_used_when_the_prose_changes(tmp_path):
    path, calls = tmp_path / "d.finbert.cache.json", []
    cached_classify(TEXTS, path, key(TEXTS), counting_classifier(calls))
    edited = [*TEXTS[:-1], "The rate will fall."]
    _, from_cache = cached_classify(edited, path, key(edited), counting_classifier(calls))
    assert not from_cache and calls[-1] == edited


def test_cache_key_records_library_versions():
    values = key(TEXTS)
    assert values["torch"] == torch.__version__
    assert {"transformers", "prose_sha256"} <= values.keys()
    assert key(TEXTS)["prose_sha256"] != key(TEXTS[1:])["prose_sha256"]

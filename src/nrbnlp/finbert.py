"""ProsusAI/finbert probabilities for statement prose: a comparison instrument only.

FinBERT is not a measure of stance or uncertainty in this study. It is an off-the-shelf
classifier of financial text into positive, negative and neutral, run for inference
only, on CPU, so that the stance and uncertainty measures can be compared with it. It
is never trained or tuned here, and it never informs the choice of a lexicon term.

Each prose segment (a sentence, nrbnlp.segmentation) is one input. The model gives
P(positive), P(negative) and P(neutral), and the label is the most probable of the
three. An input longer than max_length word pieces, [CLS] and [SEP] included, is
truncated and flagged. Per document, the score is the mean of P(positive) -
P(negative) weighted by each sentence's length in words (nrbnlp.lm_scoring.words, the
tokens the other measures count), and each label's share is its share of sentences.

Probabilities are cached per document, keyed by everything that can change them: the
model and its revision, the batch size, max_length, the torch and transformers
versions, and the document's prose. A rerun with the same key scores nothing.
"""

import hashlib
import json
import math
import os
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

import torch
import transformers
from transformers import AutoModelForSequenceClassification, AutoTokenizer

from nrbnlp.lm_scoring import words

LABELS = ("positive", "negative", "neutral")

Classifier = Callable[[Sequence[str]], list[dict[str, Any]]]


def load_model(name: str, revision: str) -> tuple[Any, Any]:
    """Tokenizer and model at a pinned revision, in evaluation mode on CPU."""
    # Loading a pytorch_model.bin otherwise starts a background thread that looks for,
    # and may request, a safetensors conversion on the Hub. Only the pinned weights load.
    os.environ.setdefault("DISABLE_SAFETENSORS_CONVERSION", "true")
    tokenizer = AutoTokenizer.from_pretrained(name, revision=revision)
    model = AutoModelForSequenceClassification.from_pretrained(
        name, revision=revision, use_safetensors=False
    )
    model.to("cpu").eval()
    model_labels(model)
    return tokenizer, model


def model_labels(model: Any) -> list[str]:
    """The model's labels in output order; they must be exactly LABELS."""
    labels = [model.config.id2label[i].lower() for i in range(model.config.num_labels)]
    if sorted(labels) != sorted(LABELS):
        raise ValueError(f"model labels {labels} are not {', '.join(LABELS)}")
    return labels


def classify(
    texts: Sequence[str], tokenizer: Any, model: Any, batch_size: int, max_length: int
) -> list[dict[str, Any]]:
    """Per text, in input order: word pieces, truncated, the three probabilities, label.

    pieces counts word pieces without [CLS] and [SEP]. Texts are batched in order of
    length, which only saves padding; results are returned in input order.
    """
    labels = model_labels(model)
    if not texts:
        return []
    pieces = [len(ids) for ids in tokenizer(list(texts), add_special_tokens=False)["input_ids"]]
    room = max_length - tokenizer.num_special_tokens_to_add(pair=False)
    order = sorted(range(len(texts)), key=lambda i: pieces[i])
    probabilities: list[list[float]] = [[] for _ in texts]
    with torch.inference_mode():
        for begin in range(0, len(order), batch_size):
            batch = order[begin : begin + batch_size]
            encoded = tokenizer(
                [texts[i] for i in batch],
                padding=True,
                truncation=True,
                max_length=max_length,
                return_tensors="pt",
            )
            rows = torch.softmax(model(**encoded).logits, dim=-1).tolist()
            for i, row in zip(batch, rows, strict=True):
                probabilities[i] = row
    out = []
    for count, row in zip(pieces, probabilities, strict=True):
        p = dict(zip(labels, row, strict=True))
        out.append(
            {
                "pieces": count,
                "truncated": count > room,
                **{f"p_{label}": p[label] for label in LABELS},
                "label": max(LABELS, key=lambda label: p[label]),
            }
        )
    return out


def cache_key(
    model: str, revision: str, batch_size: int, max_length: int, texts: Sequence[str]
) -> dict[str, Any]:
    """Everything that can change a document's probabilities, its prose included."""
    prose = json.dumps(list(texts), ensure_ascii=False).encode("utf-8")
    return {
        "model": model,
        "revision": revision,
        "batch_size": batch_size,
        "max_length": max_length,
        "torch": torch.__version__,
        "transformers": transformers.__version__,
        "prose_sha256": hashlib.sha256(prose).hexdigest(),
    }


def cached_classify(
    texts: Sequence[str], path: Path, key: Mapping[str, Any], classifier: Classifier
) -> tuple[list[dict[str, Any]], bool]:
    """Per-text results from the cache at path when its key matches, else from classifier.

    Returns the results and whether they came from the cache. A new result replaces
    the cache file.
    """
    if path.is_file():
        values = json.loads(path.read_text(encoding="utf-8"))
        if values.get("key") == dict(key) and len(values["sentences"]) == len(texts):
            return values["sentences"], True
    results = classifier(texts)
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_name(path.name + ".partial")
    partial.write_text(json.dumps({"key": dict(key), "sentences": results}), encoding="utf-8")
    partial.replace(path)
    return results, False


def document_scores(texts: Sequence[str], results: Sequence[Mapping[str, Any]]) -> dict:
    """Length-weighted mean of P(positive) - P(negative), and each label's share.

    The weight is a sentence's word count (nrbnlp.lm_scoring.words). Both are NaN for a
    document without sentences or words.
    """
    weights = [len(words(text)) for text in texts]
    total = sum(weights)
    net = sum(
        weight * (result["p_positive"] - result["p_negative"])
        for weight, result in zip(weights, results, strict=True)
    )
    row: dict[str, Any] = {
        "sentences": len(results),
        "words": total,
        "truncated": sum(bool(result["truncated"]) for result in results),
        "pos_minus_neg": net / total if total else math.nan,
    }
    for label in LABELS:
        hits = sum(result["label"] == label for result in results)
        row[f"share_{label}"] = hits / len(results) if results else math.nan
    return row

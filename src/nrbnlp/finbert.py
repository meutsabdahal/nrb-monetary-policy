"""Module 8: FinBERT inference (complementary tone measure).

ProsusAI/finbert in INFERENCE mode only: a pre-calibrated instrument, never
fine-tuned. Scores each sentence as {positive, negative, neutral}; the
document tone is the length-weighted mean of (P_positive - P_negative). Also
returns per-sentence hard labels for the sentence-level agreement statistics
in Module 10.
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict

import torch

from .config import Config
from .preprocessing import split_sentences_english

_LABELS = ["positive", "negative", "neutral"]


class FinBERT:
    def __init__(self, cfg: Config, device: str | None = None):
        self.cfg = cfg
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self._model = None
        self._tokenizer = None

    def _lazy_load(self):
        if self._model is not None:
            return
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        name = self.cfg.models.finbert_model
        self._tokenizer = AutoTokenizer.from_pretrained(name)
        self._model = AutoModelForSequenceClassification.from_pretrained(name).to(self.device)
        self._model.eval()
        # Map the model's own id2label to our canonical order.
        self._id2label = {i: l.lower() for i, l in self._model.config.id2label.items()}

    def score_sentences(self, sentences: list[str]) -> list[dict]:
        self._lazy_load()
        bs = self.cfg.models.finbert_batch_size
        results: list[dict] = []
        for i in range(0, len(sentences), bs):
            batch = sentences[i : i + bs]
            enc = self._tokenizer(
                batch, truncation=True, padding=True, max_length=256, return_tensors="pt"
            ).to(self.device)
            with torch.no_grad():
                logits = self._model(**enc).logits
            probs = torch.softmax(logits, dim=-1).cpu()
            for sent, p in zip(batch, probs):
                dist = {self._id2label[j]: float(p[j]) for j in range(len(p))}
                label = max(dist, key=dist.get)
                results.append(
                    {
                        "sentence": sent,
                        "positive": dist.get("positive", 0.0),
                        "negative": dist.get("negative", 0.0),
                        "neutral": dist.get("neutral", 0.0),
                        "label": label,
                        "tone": dist.get("positive", 0.0) - dist.get("negative", 0.0),
                        "n_tokens": len(sent.split()),
                    }
                )
        return results


@dataclass
class FinBERTDoc:
    doc_id: str
    doc_tone: float                      # length-weighted (pos - neg)
    n_sentences: int
    sentences: list[dict] = field(default_factory=list)


def score_document(
    doc_id: str, text: str, model: FinBERT, sentences: list[str] | None = None
) -> FinBERTDoc:
    """Score a document. Pass `sentences` to score a pre-selected segment list
    (Stage 04 supplies the prose-filtered segments so that FinBERT, the LM
    lexicon and the stance index all measure exactly the same text)."""
    sents = sentences if sentences is not None else split_sentences_english(text)
    scored = model.score_sentences(sents)
    weights = [s["n_tokens"] for s in scored]
    wsum = sum(weights) or 1
    doc_tone = sum(s["tone"] * w for s, w in zip(scored, weights)) / wsum
    return FinBERTDoc(doc_id=doc_id, doc_tone=doc_tone, n_sentences=len(scored), sentences=scored)


def finbert_doc_to_dict(d: FinBERTDoc) -> dict:
    out = asdict(d)
    return out

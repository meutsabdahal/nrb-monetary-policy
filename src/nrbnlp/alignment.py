"""Module 9: Sentence alignment (MT-English vs NRB-English).

A human translator splits and merges sentences differently from IndicTrans2,
so sentence i of the MT output does NOT correspond to sentence i of NRB's
English. We align the two English renderings via a multilingual sentence
encoder and mutual-best-match above a cosine floor. Aligned pairs feed the
sentence-level FinBERT agreement statistics (label agreement, Cohen's kappa).

Unaligned sentences are reported, not silently dropped; a low alignment rate
is itself a signal that the two translations diverge structurally.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .config import Config


class SentenceAligner:
    def __init__(self, cfg: Config):
        self.cfg = cfg
        self._model = None

    def _lazy_load(self):
        if self._model is None:
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer(self.cfg.models.aligner_model)

    def _embed(self, sents: list[str]) -> np.ndarray:
        self._lazy_load()
        emb = self._model.encode(sents, convert_to_numpy=True, normalize_embeddings=True)
        return emb

    def align(self, mt_sents: list[str], human_sents: list[str]) -> "AlignmentResult":
        floor = self.cfg.thresholds.alignment_similarity_min
        if not mt_sents or not human_sents:
            return AlignmentResult([], mt_sents, human_sents, 0.0)

        a = self._embed(mt_sents)
        b = self._embed(human_sents)
        sim = a @ b.T  # cosine (embeddings normalised)

        # mutual best match: i's best is j AND j's best is i, above the floor
        best_for_a = sim.argmax(axis=1)
        best_for_b = sim.argmax(axis=0)
        pairs: list[AlignedPair] = []
        used_b: set[int] = set()
        for i, j in enumerate(best_for_a):
            if best_for_b[j] == i and sim[i, j] >= floor and j not in used_b:
                pairs.append(AlignedPair(i, int(j), mt_sents[i], human_sents[j], float(sim[i, j])))
                used_b.add(int(j))

        matched_a = {p.mt_idx for p in pairs}
        matched_b = {p.human_idx for p in pairs}
        unmatched_mt = [s for i, s in enumerate(mt_sents) if i not in matched_a]
        unmatched_human = [s for j, s in enumerate(human_sents) if j not in matched_b]
        rate = len(pairs) / max(len(mt_sents), len(human_sents))
        return AlignmentResult(pairs, unmatched_mt, unmatched_human, rate)


@dataclass
class AlignedPair:
    mt_idx: int
    human_idx: int
    mt_sentence: str
    human_sentence: str
    similarity: float


@dataclass
class AlignmentResult:
    pairs: list[AlignedPair]
    unmatched_mt: list[str]
    unmatched_human: list[str]
    alignment_rate: float

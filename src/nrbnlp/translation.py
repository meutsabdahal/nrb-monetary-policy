"""Module 4: Machine translation (Devanagari -> English) via IndicTrans2.

Wraps AI4Bharat's IndicTrans2 (npi_Deva -> eng_Latn). Translation is done at
the SENTENCE level: IndicTrans2 is a sentence-level NMT model, and sentence
granularity is also what the downstream aligner needs. The distilled 200M
checkpoint runs on CPU / Colab-free.

NOTE: IndicTrans2 requires the IndicTransToolkit `IndicProcessor` for the
pre/post-processing IndicTrans2 was trained with. Verify call signatures
against the current toolkit README if the API has moved:
https://github.com/AI4Bharat/IndicTrans2

The checkpoint ships its own modeling and tokenizer code (trust_remote_code)
written against transformers 4.4x, so this module carries two compatibility
shims for newer runtimes: see `_load_indic_processor` and
`_force_legacy_cache`. pyproject pins transformers below 5, where the remote
code cannot be imported at all. Both the model repo and the checkpoint are
gated on Hugging Face; HF_TOKEN is read from the project `.env` by
`nrbnlp.config.load_dotenv`.
"""
from __future__ import annotations

from typing import Iterable

import torch

from .config import Config
from .preprocessing import split_sentences_nepali


_INSTALL_HINT = (
    "IndicTransToolkit is required for stage 03 but is not installed. "
    'Install the translation extra: pip install -e ".[translate]" '
    '(uv: uv pip install -e ".[translate]").'
)


def _load_indic_processor():
    """Import `IndicProcessor`, working around toolkit/transformers skew.

    Two things make the plain import fragile:
      * the class moved between `IndicTransToolkit` and
        `IndicTransToolkit.processor` across toolkit versions;
      * the package `__init__` imports `IndicDataCollator`, which does
        `from transformers.tokenization_utils import PreTrainedTokenizerBase`.
        That name moved to `transformers.tokenization_utils_base` in
        transformers 5, so the whole package fails to import even though the
        processor itself is fine. Both import paths run that `__init__`, so a
        try/except over them alone cannot recover; the name is re-exported
        first instead.
    """
    import transformers.tokenization_utils as _tok_utils

    if not hasattr(_tok_utils, "PreTrainedTokenizerBase"):
        from transformers.tokenization_utils_base import PreTrainedTokenizerBase

        _tok_utils.PreTrainedTokenizerBase = PreTrainedTokenizerBase

    try:
        from IndicTransToolkit.processor import IndicProcessor
    except ModuleNotFoundError as exc:
        if (exc.name or "").startswith("IndicTransToolkit"):
            try:  # older toolkit layout
                from IndicTransToolkit import IndicProcessor  # type: ignore
            except ModuleNotFoundError:
                raise ImportError(_INSTALL_HINT) from exc
        else:
            raise
    return IndicProcessor


def _force_legacy_cache(model) -> None:
    """Make `generate` feed this model the tuple cache its own code expects.

    transformers 4.53+ passes `generate` a `Cache` object, but the IndicTrans2
    remote modeling code (written against 4.4x) indexes `past_key_values` as
    nested tuples, so the first decode step dies with
    `'NoneType' object has no attribute 'shape'`. Declaring that the model
    cannot take a default dynamic cache restores the legacy tuple path, which
    that code implements end to end, `_reorder_cache` for beam search included.
    Passing `use_cache=False` also avoids the crash but is far too slow on CPU
    to translate the corpus.
    """
    if hasattr(type(model), "_supports_default_dynamic_cache"):
        model._supports_default_dynamic_cache = lambda: False


class IndicTranslator:
    """Lazy-loaded IndicTrans2 wrapper. Load once, translate many."""

    def __init__(self, cfg: Config, device: str | None = None):
        self.cfg = cfg
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self._model = None
        self._tokenizer = None
        self._processor = None

    def _lazy_load(self):
        if self._model is not None:
            return
        from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

        IndicProcessor = _load_indic_processor()

        name = self.cfg.models.translation_model
        self._tokenizer = AutoTokenizer.from_pretrained(name, trust_remote_code=True)
        self._model = AutoModelForSeq2SeqLM.from_pretrained(
            name, trust_remote_code=True
        ).to(self.device)
        self._model.eval()
        _force_legacy_cache(self._model)
        self._processor = IndicProcessor(inference=True)

    def translate_sentences(self, sentences: list[str]) -> list[str]:
        """Translate a list of Nepali sentences into English."""
        return self._translate(sentences)[0]

    def _translate(self, sentences: list[str]) -> tuple[list[str], int]:
        """Translate, and also report how many inputs hit the token cap.

        A sentence tokenised to `translation_max_tokens` was probably cut off,
        which silently drops source text from the measurement. The count is
        returned so a caller can report it rather than lose it.

        Batches are filled in length order and the results put back in document
        order afterwards. Padding is to the longest member of a batch, and the
        corpus mixes 20-token prose with 250-token annex blocks, so document
        order wastes most of the compute on padding. The processor's
        placeholder-entity queue is FIFO, so each batch is still preprocessed
        and postprocessed as a unit, only the grouping changes.
        """
        self._lazy_load()
        cfg = self.cfg.models
        src, tgt = cfg.translation_src_lang, cfg.translation_tgt_lang
        bs = cfg.translation_batch_size
        out: list[str] = [""] * len(sentences)
        at_cap = 0
        order = sorted(range(len(sentences)), key=lambda i: len(sentences[i]))

        for i in range(0, len(order), bs):
            idx = order[i : i + bs]
            batch = [sentences[j] for j in idx]
            prepped = self._processor.preprocess_batch(batch, src_lang=src, tgt_lang=tgt)
            enc = self._tokenizer(
                prepped,
                truncation=True,
                padding="longest",
                max_length=cfg.translation_max_tokens,
                return_tensors="pt",
            ).to(self.device)
            at_cap += int(
                (enc["attention_mask"].sum(dim=1) >= cfg.translation_max_tokens)
                .sum()
                .item()
            )
            with torch.no_grad():
                gen = self._model.generate(
                    **enc,
                    num_beams=5,
                    max_length=cfg.translation_max_tokens,
                    num_return_sequences=1,
                )
            decoded = self._tokenizer.batch_decode(
                gen, skip_special_tokens=True, clean_up_tokenization_spaces=True
            )
            for j, translated in zip(idx, self._processor.postprocess_batch(decoded, lang=tgt)):
                out[j] = translated
        return out, at_cap

    def translate_document(self, nepali_text: str) -> dict:
        """Translate a full Nepali document; return sentences + joined text."""
        ne_sents = split_sentences_nepali(nepali_text)
        en_sents, at_cap = self._translate(ne_sents)
        return {
            "ne_sentences": ne_sents,
            "mt_en_sentences": en_sents,
            "mt_en_text": " ".join(en_sents),
            "sentences_at_token_cap": at_cap,
        }


def translate_all(nepali_docs: Iterable[tuple[str, str]], cfg: Config) -> dict[str, dict]:
    """Translate many documents. `nepali_docs` is an iterable of (doc_id, text)."""
    translator = IndicTranslator(cfg)
    results: dict[str, dict] = {}
    for doc_id, text in nepali_docs:
        results[doc_id] = translator.translate_document(text)
    return results

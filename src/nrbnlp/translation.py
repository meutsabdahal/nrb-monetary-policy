"""Nepali originals: the Devanagari audit, sentence splitting and IndicTrans2 to English.

An optional robustness check only, never an input to main results (AGENTS.md section
4). The distilled IndicTrans2 model translates npi_Deva to eng_Latn, for inference only,
on CPU, at a pinned revision.

The audit checks that a Nepali PDF extracted as real Unicode Devanagari. Legacy
Nepali fonts (Preeti and the like) extract as Latin letters, and glyphs without a
Unicode mapping extract as U+FFFD or as pdfplumber's "(cid:N)". The Devanagari share
is Devanagari letters and marks over all letters and marks; the replacement share is
replacement characters over non-space characters, each "(cid:N)" counting as one. Two
diagnostics are reported but never decide anything: pages whose own share is below the
minimum, and dependent vowel signs at the start of a word, a sign of vowel signs
extracted in visual instead of logical order.

Sentences: running headers and footers are dropped, lines are joined within runs that
a blank line or a numbered paragraph (Devanagari or Latin digits) ends, and runs are
split after a danda (U+0964), a double danda, "?" or "!". Only sentences with at least
min_words words containing Devanagari are translated.
"""

import hashlib
import json
import os
import re
import unicodedata
from collections.abc import Sequence
from importlib.metadata import version
from typing import Any

from nrbnlp.extraction import PAGE_BREAK
from nrbnlp.segmentation import _edge_indices, _normalize, _page_lines, running_lines

_CID = re.compile(r"\(cid:\d+\)")
_PARAGRAPH = re.compile(r"^\s*[(]?(\d{1,3})[.)]\s*")
_SENTENCE_END = re.compile(r"(?<=[\u0964\u0965?!])\s+")
_DEPENDENT_VOWEL = re.compile(r"(?:^|(?<=\s))[\u093e-\u094c\u0962\u0963]")


def is_devanagari(char: str) -> bool:
    return "\u0900" <= char <= "\u097f" or "\ua8e0" <= char <= "\ua8ff"


def _counts(text: str) -> tuple[int, int, int, int]:
    """Letters and marks, Devanagari among them, replacements, non-space characters."""
    text = _CID.sub("\ufffd", text)  # each "(cid:N)" becomes one replacement character
    letters = devanagari = 0
    for char in text:
        if unicodedata.category(char)[0] in "LM":
            letters += 1
            devanagari += is_devanagari(char)
    return letters, devanagari, text.count("\ufffd"), sum(not c.isspace() for c in text)


def devanagari_audit(text: str, min_share: float) -> dict[str, Any]:
    """Shares and diagnostics of one document's extracted text."""
    letters, devanagari, replacements, characters = _counts(text)
    low_pages = 0
    pages = text.split(PAGE_BREAK)
    for page in pages:
        page_letters, page_devanagari, _, _ = _counts(page)
        if page_letters and page_devanagari / page_letters < min_share:
            low_pages += 1
    return {
        "letters_and_marks": letters,
        "devanagari_share": devanagari / letters if letters else 0.0,
        "replacement_characters": replacements,
        "replacement_share": replacements / characters if characters else 0.0,
        "pages": len([p for p in pages if p.strip()]),
        "pages_below_min_share": low_pages,
        "word_initial_vowel_signs": len(_DEPENDENT_VOWEL.findall(text)),
    }


def audit_problems(audit: dict[str, Any], min_share: float, max_replacement: float) -> list[str]:
    """Why a document's extraction cannot be used; empty when it can."""
    problems = []
    if audit["devanagari_share"] < min_share:
        problems.append(f"Devanagari share {audit['devanagari_share']:.4f} is below {min_share}")
    if audit["replacement_share"] > max_replacement:
        problems.append(
            f"replacement share {audit['replacement_share']:.5f} is above {max_replacement}"
        )
    return problems


def _devanagari_words(sentence: str) -> int:
    return sum(any(is_devanagari(c) for c in token) for token in sentence.split())


def nepali_paragraphs(
    text: str, min_words: int, header_footer_lines: int = 0, min_running_pages: int = 1
) -> list[list[str]]:
    """Sentences to translate, grouped by paragraph, in reading order."""
    pages = _page_lines(text)
    running = running_lines(pages, header_footer_lines, min_running_pages)
    runs: list[list[str]] = []
    current: list[str] = []
    for lines in pages:
        edges = _edge_indices(lines, header_footer_lines)
        for index, line in enumerate(lines):
            if index in edges and _normalize(line) in running:
                continue
            number = _PARAGRAPH.match(line)
            if not line or number:
                if current:
                    runs.append(current)
                current = []
                if not number:
                    continue
                line = line[number.end() :]
                if not line:
                    continue
            current.append(line)
    if current:
        runs.append(current)
    paragraphs = []
    for run in runs:
        joined = " ".join(" ".join(run).split())
        sentences = [s for s in _SENTENCE_END.split(joined) if _devanagari_words(s) >= min_words]
        if sentences:
            paragraphs.append(sentences)
    return paragraphs


def load_translator(name: str, revision: str) -> tuple[Any, Any, Any]:
    """Tokenizer, model and IndicProcessor at a pinned revision, on CPU, for inference."""
    import torch  # noqa: F401
    from IndicTransToolkit.processor import IndicProcessor
    from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

    os.environ.setdefault("DISABLE_SAFETENSORS_CONVERSION", "true")
    tokenizer = AutoTokenizer.from_pretrained(name, revision=revision, trust_remote_code=True)
    model = AutoModelForSeq2SeqLM.from_pretrained(name, revision=revision, trust_remote_code=True)
    model.to("cpu").eval()
    return tokenizer, model, IndicProcessor(inference=True)


def translate(
    sentences: Sequence[str], tokenizer: Any, model: Any, processor: Any, settings: dict
) -> list[dict[str, str]]:
    """English translations, in input order, as {"text": ...} per sentence."""
    import torch

    out: list[dict[str, str]] = []
    size = settings["batch_size"]
    for begin in range(0, len(sentences), size):
        batch = list(sentences[begin : begin + size])
        prepared = processor.preprocess_batch(
            batch, src_lang=settings["src_lang"], tgt_lang=settings["tgt_lang"]
        )
        inputs = tokenizer(
            prepared,
            truncation=True,
            padding="longest",
            max_length=settings["max_length"],
            return_tensors="pt",
        )
        with torch.inference_mode():
            generated = model.generate(
                **inputs,
                num_beams=settings["num_beams"],
                max_length=settings["max_length"],
                use_cache=True,
            )
        decoded = tokenizer.batch_decode(
            generated, skip_special_tokens=True, clean_up_tokenization_spaces=True
        )
        english = processor.postprocess_batch(decoded, lang=settings["tgt_lang"])
        out += [{"text": text} for text in english]
    return out


def cache_key(settings: dict, sentences: Sequence[str]) -> dict[str, Any]:
    """Everything that can change a document's translations, its sentences included."""
    import torch
    import transformers

    source = json.dumps(list(sentences), ensure_ascii=False).encode("utf-8")
    keys = ("model", "revision", "src_lang", "tgt_lang", "batch_size", "max_length", "num_beams")
    return {
        **{key: settings[key] for key in keys},
        "torch": torch.__version__,
        "transformers": transformers.__version__,
        "indictranstoolkit": version("IndicTransToolkit"),
        "source_sha256": hashlib.sha256(source).hexdigest(),
    }


def english_text(paragraphs: Sequence[Sequence[str]]) -> str:
    """Translated paragraphs as one text, a blank line between paragraphs."""
    return "\n\n".join(" ".join(paragraph) for paragraph in paragraphs) + "\n"

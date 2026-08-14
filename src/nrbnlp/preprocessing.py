"""Module 5: Text cleaning and sentence segmentation.

Two consumers with opposite needs:
  * LM lexicon + stance index score FULL word forms, so cleaning must NOT
    strip stopwords or modals (may / could / will are the signal, not noise).
  * FinBERT and the aligner need sentence boundaries.

English uses NLTK punkt; Nepali uses the danda (।) plus fallbacks. `clean_text`
only normalises whitespace, page furniture, and hyphenation.
"""
from __future__ import annotations

import re

# Page furniture commonly left by pdfplumber
_PAGE_NUM = re.compile(r"^\s*\d+\s*$", re.MULTILINE)
_MULTI_WS = re.compile(r"[ \t]+")
_MULTI_NL = re.compile(r"\n{2,}")
# de-hyphenate words split across line breaks: "infla-\ntion" -> "inflation"
_HYPHEN_BREAK = re.compile(r"(\w)-\n(\w)")
# Nepali sentence terminator (danda / double danda) and western punctuation
_NE_SENT_SPLIT = re.compile(r"(?<=[।॥\.\?!])\s+")


def clean_text(text: str) -> str:
    """Whitespace/furniture normalisation only. Preserves all word forms."""
    text = _HYPHEN_BREAK.sub(r"\1\2", text)
    text = _PAGE_NUM.sub("", text)
    text = _MULTI_WS.sub(" ", text)
    text = _MULTI_NL.sub("\n", text)
    return text.strip()


def split_sentences_english(text: str) -> list[str]:
    """Sentence-split English with NLTK punkt, with a regex fallback."""
    text = clean_text(text).replace("\n", " ")
    try:
        import nltk

        try:
            nltk.data.find("tokenizers/punkt")
        except LookupError:  # pragma: no cover - one-off download
            nltk.download("punkt", quiet=True)
            nltk.download("punkt_tab", quiet=True)
        from nltk.tokenize import sent_tokenize

        sents = sent_tokenize(text)
    except Exception:  # pragma: no cover - defensive fallback
        sents = re.split(r"(?<=[\.\?!])\s+", text)
    return [s.strip() for s in sents if s.strip()]


def split_sentences_nepali(text: str) -> list[str]:
    """Sentence-split Devanagari text on danda/purna-viram and western stops."""
    text = clean_text(text).replace("\n", " ")
    sents = _NE_SENT_SPLIT.split(text)
    return [s.strip() for s in sents if s.strip()]


def tokenize_words(text: str) -> list[str]:
    """Lowercased alphabetic word tokens: the unit LM/stance counting expects.

    No stopword removal by design (LM counts full forms including modals).
    """
    return re.findall(r"[a-zA-Z]+", text.lower())

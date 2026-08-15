"""Module 5: Text cleaning, sentence segmentation, and prose selection.

Two consumers with opposite needs:
  * LM lexicon + stance index score FULL word forms, so cleaning must NOT
    strip stopwords or modals (may / could / will are the signal, not noise).
  * FinBERT and the aligner need sentence boundaries.

English uses NLTK punkt; Nepali uses the danda (।) plus fallbacks. `clean_text`
only normalises whitespace, page furniture, and hyphenation.

`is_prose_segment` separates policy prose from statistical-annex debris. NRB
statements carry large numeric annexes; punkt splits on the period inside
decimal numerals, so one annex row becomes many one-token segments ('0.',
'4.0.', 'The Rs.'). Measured on the 2026-08-15 run, 35.6 percent of MT
segments and 32.7 percent of NRB-English segments held no alphabetic character
at all. That debris does not read as policy communication, it is not what the
constructs are defined over, and it halves the achievable sentence alignment
rate. Selection is on prose-likeness, never on measured content, so it cannot
bias stance or uncertainty toward any value.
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

# NRB statements number their policy paragraphs ("21. Stock market remained
# stable..."). After newline collapsing punkt reads the bare "21." as its own
# sentence, which both fragments the inventory and strands the paragraph. The
# marker is document structure, not prose, so it is removed as page furniture.
# Anchored to line starts and requires 1 to 3 digits plus trailing space, so it
# cannot touch a decimal figure such as "1435.14".
_PARA_MARKER = re.compile(r"^[ \t]*\d{1,3}\.(?=[ \t]+\S)", re.MULTILINE)

# Abbreviations whose full stop is NOT a sentence boundary. "Rs." is the one
# that matters: it appears mid-sentence before every rupee figure and punkt
# breaks the sentence there ("...increased to Rs." / "1435.14 billion a year
# ago."). Protected by a sentinel across splitting, then restored verbatim.
_ABBREVIATIONS = (
    "Rs", "No", "Nos", "Fig", "Govt", "Ltd", "Pvt", "Pte", "Co",
    "Dr", "Mr", "Mrs", "Ms", "Prof", "Sr", "Jr", "vs", "etc", "approx",
)
_DOT_SENTINEL = ""
_ABBREV_DOT = re.compile(r"\b(" + "|".join(_ABBREVIATIONS) + r")\.", re.IGNORECASE)


def clean_text(text: str) -> str:
    """Whitespace/furniture normalisation only. Preserves all word forms."""
    text = _HYPHEN_BREAK.sub(r"\1\2", text)
    text = _PAGE_NUM.sub("", text)
    text = _PARA_MARKER.sub("", text)
    text = _MULTI_WS.sub(" ", text)
    text = _MULTI_NL.sub("\n", text)
    return text.strip()


def split_sentences_english(text: str) -> list[str]:
    """Sentence-split English with NLTK punkt, with a regex fallback.

    Abbreviation full stops are masked before splitting and restored after, so
    a rupee figure cannot tear a sentence in two.
    """
    text = clean_text(text).replace("\n", " ")
    text = _ABBREV_DOT.sub(lambda m: m.group(1) + _DOT_SENTINEL, text)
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
    sents = [s.replace(_DOT_SENTINEL, ".") for s in sents]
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


# --- prose selection (statistical-annex exclusion) --------------------------
# Defaults match config/config.yaml `segmentation:`; callers should pass the
# configured values rather than rely on these.
MIN_ALPHA_TOKENS = 4
MIN_ALPHA_CHAR_RATIO = 0.5


def is_prose_segment(
    sent: str,
    min_alpha_tokens: int = MIN_ALPHA_TOKENS,
    min_alpha_char_ratio: float = MIN_ALPHA_CHAR_RATIO,
) -> bool:
    """True if a segment reads as policy prose rather than annex table debris.

    Two independent conditions, both required:
      1. at least `min_alpha_tokens` alphabetic word tokens. Table rows carry
         one or two label words at most; a policy sentence carries many.
      2. alphabetic characters are at least `min_alpha_char_ratio` of the
         non-whitespace characters. This catches long rows that do carry a few
         label words but are overwhelmingly digits.

    Deliberately content-blind: it asks how much running text a segment has,
    never what that text says.
    """
    tokens = tokenize_words(sent)
    if len(tokens) < min_alpha_tokens:
        return False
    dense = [c for c in sent if not c.isspace()]
    if not dense:
        return False
    alpha_ratio = sum(1 for c in dense if c.isalpha()) / len(dense)
    return alpha_ratio >= min_alpha_char_ratio


def filter_prose_segments(
    sentences: list[str],
    min_alpha_tokens: int = MIN_ALPHA_TOKENS,
    min_alpha_char_ratio: float = MIN_ALPHA_CHAR_RATIO,
) -> list[str]:
    """Keep only prose segments, preserving order."""
    return [
        s
        for s in sentences
        if is_prose_segment(s, min_alpha_tokens, min_alpha_char_ratio)
    ]

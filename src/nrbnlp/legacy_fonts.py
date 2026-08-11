"""Module 3b: legacy Nepali font decoding (Preeti / Fontasy Himali -> Unicode).

Why this module exists
----------------------
NRB publishes its Devanagari statements with 8-bit legacy fonts (Preeti and
relatives). Those fonts hijack the Latin codepoints: the PDF genuinely stores
"cfly{s jif{" and only the font's glyph shapes make it read as
"आर्थिक वर्ष". Every ToUnicode CMap in the corpus maps back to that Latin
carrier text, so pdfplumber returns ASCII noise and the Devanagari audit in
`extraction` fails at ratio 0.00 for every document.

Decoding is therefore a hard prerequisite for translation and for every measure
downstream. Two properties make it safe to automate:

1. It is deterministic. The legacy encoding is a fixed keyboard layout, not a
   recognition problem, so the mapping is exact rather than probabilistic
   (unlike OCR, which is kept only as a fallback and as an independent
   cross-check, see `scripts/audit_legacy_decoding.py`).
2. It is auditable. Every codepoint is listed below, and anything not listed is
   counted and reported instead of being silently dropped.

The tables were derived from the corpus itself: each entry could be read off
known NRB vocabulary in the carrier text (for example "g]kfn /fi6« a}+s" ->
"नेपाल राष्ट्र
बैंक"), and the decoded pages were cross-checked against
Tesseract `nep` OCR of the same pages.

Encoding notes (these drive the reordering passes)
--------------------------------------------------
* The legacy layout is VISUAL: glyphs appear in the order they are drawn, not
  in Unicode logical order. Two consequences must be undone.
  - The vowel sign i-matra is drawn before its consonant but stored after it in
    Unicode. `_reorder_i_matra` moves it.
  - Reph is drawn after the cluster it sits above but stored before it in
    Unicode. `_reorder_reph` moves it.
* Several consonants have no full-form key: the half form plus the stem glyph
  (the same glyph as the aa-matra) composes the full letter, so half-sha plus
  stem is the letter sha, not half-sha followed by an aa-matra.
  `_join_halant_stem` collapses those.
* Vowels and the o/au matras are typed as pieces (aa-matra + e-matra) and are
  recomposed by `_compose_vowels`.
"""
from __future__ import annotations

import re
import unicodedata
from collections import Counter

# ---------------------------------------------------------------------------
# Preeti family
# ---------------------------------------------------------------------------
# Multi-character sequences must be tried before single characters. The "m" key
# is a shape modifier in this layout, not a letter of its own.
PREETI_DIGRAPHS: dict[str, str] = {
    "O{": "ई",              # I + reph key composes long II
    "km": "फ",              # pha
    "Km": "फ्",        # half pha
    "Qm": "क्त",  # kta
    "qm": "क्र",  # kra
    "em": "झ",              # jha
    "pm": "ऊ",              # UU
}

PREETI_SINGLES: dict[str, str] = {
    # lowercase letters
    "a": "ब", "b": "द", "c": "अ", "d": "म",
    "e": "भ", "f": "ा", "g": "न", "h": "ज",
    "i": "ष्", "j": "व", "k": "प", "l": "ि",
    "m": "्", "n": "ल", "o": "य", "p": "उ",
    "q": "त्र", "r": "च", "s": "क", "t": "त",
    "u": "ग", "v": "ख", "w": "ध", "x": "ह",
    "y": "थ", "z": "श",
    # uppercase letters (mostly the half forms)
    "A": "ब्", "B": "द्य", "C": "ऋ", "D": "म्",
    "E": "भ्", "F": "ँ", "G": "न्",
    "H": "ज्", "I": "क्ष्",
    # K is half-PA; half-PHA is the "Km" digraph and the alternate glyph below
    "J": "व्", "K": "प्", "L": "ी", "M": "ः",
    "N": "ल्", "O": "इ", "P": "ए",
    "Q": "त्त", "R": "च्", "S": "क्",
    "T": "त्", "U": "ग्", "V": "ख्",
    "W": "ध्", "X": "ह्", "Y": "थ्",
    "Z": "श्",
    # unshifted digit row: consonants
    "0": "ण्", "1": "ज्ञ", "2": "द्द",
    "3": "घ", "4": "द्ध", "5": "छ", "6": "ट",
    "7": "ठ", "8": "ड", "9": "ढ",
    # shifted digit row: Devanagari numerals
    ")": "०", "!": "१", "@": "२", "#": "३",
    "$": "४", "%": "५", "^": "६", "&": "७",
    "*": "८", "(": "९",
    # matras, marks and joiners
    "[": "ृ", "]": "े", "}": "ै", "\\": "्",
    "|": "्र", "«": "्र",
    "'": "ु", '"': "ू", "+": "ं",
    "~": "ञ्", "`": "ञ",
    "¥": "र्‍",   # eyelash ra
    "Ë": "ङ", "ª": "ङ", "°": "ङ", "Í": "ङ्क",
    "¿": "रू", "?": "रु",
    ";": "स", ":": "स्", ">": "श्र",
    "¢": "द्ध", "§": "ट्ट",
    "ˆ": "फ्",
    # alternate glyphs for shapes that also have a primary key
    "å": "द्व",   # as in विद्वत, उद्यमीद्वारा
    "›": "द्र",   # alternate of "b|", as in मुद्रा, केन्द्रीय
    "‘": "ु",              # alternate u-matra, as in गर्नुपर्ने
    "…": "‘", "Ù": "‘", "Ú": "’",
    # punctuation: the brackets move because "(" and ")" carry numerals here
    "-": "(", "_": ")", "=": ".", ".": "।", "/": "र", "÷": "/",
    "±": "+", "æ": "“", "Æ": "”", ",": ",",
}

# ---------------------------------------------------------------------------
# Fontasy Himali family
# ---------------------------------------------------------------------------
# In this corpus the Himali fonts carry numerals, table figures and list markers
# only (digits, separators, a stray bracket), so the table is deliberately
# narrow. Anything else in a Himali run is reported as unmapped, never guessed.
HIMALI_SINGLES: dict[str, str] = {
    "0": "०", "1": "१", "2": "२", "3": "३",
    "4": "४", "5": "५", "6": "६", "7": "७",
    "8": "८", "9": "९",
    ".": ".", ",": ",", "-": "-", "/": "/", "+": "+", "*": "*",
    "(": "(", ")": ")", "@": "@", "#": "#", "!": "!",
    "=": ".",   # list markers are typed "1=", "2=" in the TT variants
}

# ---------------------------------------------------------------------------
# Font classification
# ---------------------------------------------------------------------------
# PDF subset prefixes ("EFYFDF+Preeti") and spacing vary between documents, so
# names are normalised before matching. The Fontasy Himali variants disagree
# with each other: "FontasyHimali" and "FONTASYHIMALITTNORMAL" set numerals and
# list markers, while "FONTASY_HIMALI_TT" sets Preeti-layout letters. They are
# therefore pinned by exact name rather than by substring.
PREETI = "preeti"
HIMALI = "himali"
LATIN = "latin"

_EXACT_FAMILY = {
    "fontasyhimali": HIMALI,
    "fontasyhimalittnormal": HIMALI,
    "fontasyhimalitt": PREETI,
}
_PREETI_FONTS = ("preeti", "kantipur", "nagarik", "himalb")
_HIMALI_FONTS = ("fontasyhimali", "akshar")


def normalise_font_name(fontname: str) -> str:
    """Strip the PDF subset prefix and reduce to lowercase alphanumerics."""
    base = fontname.split("+")[-1]
    return re.sub(r"[^a-z0-9]", "", base.lower())


def font_family(fontname: str) -> str:
    """Classify a PDF font into the decoder that applies to its text."""
    n = normalise_font_name(fontname)
    if n in _EXACT_FAMILY:
        return _EXACT_FAMILY[n]
    if any(k in n for k in _PREETI_FONTS):
        return PREETI
    if any(k in n for k in _HIMALI_FONTS):
        return HIMALI
    return LATIN


# ---------------------------------------------------------------------------
# Reordering and composition passes
# ---------------------------------------------------------------------------
_CONSONANT = "क-हक़-य़"
_HALANT = "्"
_ZWJ = "‍"
_MATRA = "ऀ-ः़ा-्‍"
_I_MATRA = "ि"

# One orthographic cluster: any number of half consonants plus the full
# consonant they hang off. The optional ZWJ keeps the eyelash ra intact.
_CLUSTER = f"(?:[{_CONSONANT}]{_HALANT}{_ZWJ}?)*[{_CONSONANT}]"

# Reph decodes to a placeholder first, so the reordering pass can tell a reph
# apart from an ordinary ra + halant that is already in the right place.
REPH_MARKER = ""

_RE_I_MATRA = re.compile(f"{_I_MATRA}({_CLUSTER})")
_RE_REPH = re.compile(f"({_CLUSTER}[{_MATRA}]*){REPH_MARKER}")
_RE_HALANT_STEM = re.compile(f"{_HALANT}ा")


def _join_halant_stem(text: str) -> str:
    """Half consonant + stem glyph is the full consonant, not consonant + aa."""
    return _RE_HALANT_STEM.sub("", text)


def _reorder_i_matra(text: str) -> str:
    """Move the i-matra from its visual position to after its cluster."""
    return _RE_I_MATRA.sub(r"\1" + _I_MATRA, text)


def _reorder_reph(text: str) -> str:
    """Move reph from after its cluster to before it, in one left-to-right pass.

    `re.sub` never rescans what it substituted, so a reph that has been placed
    cannot be moved a second time.
    """
    text = _RE_REPH.sub("र" + _HALANT + r"\1", text)
    # A marker with no cluster in front of it (stray glyph, or a run split
    # mid-word) still has to render as something readable.
    return text.replace(REPH_MARKER, "र" + _HALANT)


_COMPOSITIONS = (
    ("ाे", "ो"),   # aa + e   -> o matra
    ("ाै", "ौ"),   # aa + ai  -> au matra
    ("अा", "आ"),   # A + aa   -> AA
    ("अो", "ओ"),   # A + o    -> O
    ("अौ", "औ"),   # A + au   -> AU
    ("अे", "ए"),   # A + e    -> E
    ("अै", "ऐ"),   # A + ai   -> AI
    ("उू", "ऊ"),   # U + uu   -> UU
    ("इी", "ई"),   # I + ii   -> II
)


def _compose_vowels(text: str) -> str:
    for src, dst in _COMPOSITIONS:
        text = text.replace(src, dst)
    return text


# ---------------------------------------------------------------------------
# Decoders
# ---------------------------------------------------------------------------
_PREETI_REPH_KEY = "{"


def _map_chars(text: str, singles: dict[str, str], digraphs: dict[str, str],
               unmapped: Counter | None) -> str:
    out: list[str] = []
    i = 0
    n = len(text)
    while i < n:
        pair = text[i:i + 2]
        if pair in digraphs:
            out.append(digraphs[pair])
            i += 2
            continue
        ch = text[i]
        if ch in singles:
            out.append(singles[ch])
        elif ch.isspace() or ch in "–—…":
            out.append(ch)
        else:
            # Never invent a character: keep it, and record it for the audit.
            if unmapped is not None:
                unmapped[ch] += 1
            out.append(ch)
        i += 1
    return "".join(out)


def convert_preeti(text: str, unmapped: Counter | None = None) -> str:
    """Decode one run of Preeti-family carrier text to Unicode Devanagari."""
    singles = dict(PREETI_SINGLES)
    singles[_PREETI_REPH_KEY] = REPH_MARKER
    s = _map_chars(text, singles, PREETI_DIGRAPHS, unmapped)
    s = _join_halant_stem(s)
    s = _reorder_i_matra(s)
    s = _reorder_reph(s)
    s = _compose_vowels(s)
    return unicodedata.normalize("NFC", s)


def convert_himali(text: str, unmapped: Counter | None = None) -> str:
    """Decode a run of Fontasy Himali carrier text (numerals and separators)."""
    return _map_chars(text, HIMALI_SINGLES, {}, unmapped)


def convert_run(text: str, family: str, unmapped: Counter | None = None) -> str:
    """Decode a run of text according to its font family. Latin passes through."""
    if family == PREETI:
        return convert_preeti(text, unmapped)
    if family == HIMALI:
        return convert_himali(text, unmapped)
    return text

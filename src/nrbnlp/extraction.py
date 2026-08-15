"""Module 3: PDF text extraction (+ Devanagari quality audit).

English extraction is routine. Devanagari is the fragile step, and in this
corpus it fails by default: every NRB Nepali statement is typeset in legacy
8-bit fonts (Preeti and relatives) whose glyphs sit on Latin codepoints, so a
plain extraction returns ASCII carrier text at Devanagari ratio 0.00. Text is
therefore extracted PER FONT RUN and decoded through `legacy_fonts` before the
audit sees it.

The audit itself (Devanagari codepoint ratio, U+FFFD replacement ratio) still
runs on every Nepali document and flags anything that should fall back to OCR,
because extraction errors here silently poison translation and every measure
downstream.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, asdict
from pathlib import Path

import pdfplumber

from .legacy_fonts import LATIN, convert_run, font_family

# Devanagari Unicode block: U+0900..U+097F
_DEVANAGARI_RANGE = range(0x0900, 0x0980)
_REPLACEMENT_CHAR = "\uFFFD"


# Words on the same printed line rarely differ in `top` by more than a couple of
# points; anything larger is a new line.
_LINE_TOLERANCE = 3.0

# The statistical annexes are printed sideways, reading bottom to top, with
# successive lines advancing left to right. Without this pdfplumber assembles
# them along the wrong axis and every word comes out reversed, which silently
# corrupts a third of some documents. The English PDFs carry the same rotated
# annexes, so both sides of the validation gate need it.
_ROTATED_DIRS = {"char_dir_rotated": "btt", "line_dir_rotated": "ltr"}


def _decode(word: dict, unmapped: Counter | None) -> str:
    return convert_run(word["text"], font_family(word["fontname"]), unmapped)


def _upright_lines(words: list[dict], unmapped: Counter | None) -> list[str]:
    """Group upright words into printed lines by vertical position."""
    lines: dict[int, list[dict]] = defaultdict(list)
    for w in words:
        lines[int(w["top"] / _LINE_TOLERANCE)].append(w)
    return [
        " ".join(_decode(w, unmapped) for w in sorted(lines[key], key=lambda w: w["x0"]))
        for key in sorted(lines)
    ]


def _rotated_lines(words: list[dict], unmapped: Counter | None) -> list[str]:
    """Keep pdfplumber's rotated reading order, breaking lines by column.

    A sideways line of text sits at a roughly constant x, so a change of x
    bucket marks the next line. The words themselves arrive already ordered by
    `_ROTATED_DIRS`, and re-sorting them here would undo that.
    """
    out: list[str] = []
    current: list[str] = []
    bucket = None
    for w in words:
        b = int(w["x0"] / _LINE_TOLERANCE)
        if bucket is not None and b != bucket and current:
            out.append(" ".join(current))
            current = []
        bucket = b
        current.append(_decode(w, unmapped))
    if current:
        out.append(" ".join(current))
    return out


def _page_text_by_font(page, unmapped: Counter | None) -> str:
    """Rebuild a page's text with each word decoded by the font that drew it.

    `extract_words` splits a word whenever `fontname` changes, so a run never
    straddles two encodings. Upright and sideways text are then assembled along
    their own axes, which preserves reading order without relying on
    pdfplumber's own (font-blind) text assembly.
    """
    words = page.dedupe_chars(tolerance=1).extract_words(
        extra_attrs=["fontname", "upright"], **_ROTATED_DIRS
    )
    upright = [w for w in words if w["upright"]]
    rotated = [w for w in words if not w["upright"]]

    lines = _upright_lines(upright, unmapped)
    lines.extend(_rotated_lines(rotated, unmapped))
    return "\n".join(lines)


def _in_any_bbox(obj: dict, bboxes: list[tuple]) -> bool:
    """True if an object's centre falls inside any bbox (x0, top, x1, bottom)."""
    cx = (obj["x0"] + obj["x1"]) / 2
    cy = (obj["top"] + obj["bottom"]) / 2
    return any(x0 <= cx <= x1 and top <= cy <= bottom for x0, top, x1, bottom in bboxes)


def _page_text_with_tables(page) -> str:
    """Extract a page, reading table cells individually instead of across rows.

    The monetary-policy review tables are laid out as
    `S.N. | policy provision | implementation status`. pdfplumber's default
    assembly reads along the printed line, so the status cell lands spliced
    into the middle of the policy sentence ("...not to collect any penalty or
    Directive has been issued on 25 May 2021. additional charges..."). Emitting
    each cell as its own line keeps the two columns from merging.

    Applies to the English PDFs only. The Nepali path is font-run based and
    assembles its own lines, so it never enters here.
    """
    tables = sorted(page.find_tables(), key=lambda t: t.bbox[1])
    if not tables:
        return page.extract_text(**_ROTATED_DIRS) or ""

    # Walk the page top to bottom, alternating prose bands and table cells, so
    # reading order survives. Emitting all prose first and all cells afterwards
    # would reorder the page and join text that was never adjacent.
    parts: list[str] = []
    y = 0.0
    for table in tables:
        top, bottom = table.bbox[1], table.bbox[3]
        if top > y:
            parts.append(_band_text(page, y, top))
        if _is_upright_region(page, table.bbox):
            for row in table.extract():
                for cell in row:
                    if cell and cell.strip():
                        parts.append(" ".join(cell.split()))
        else:
            # `Table.extract` ignores the rotated char/line directions, so on a
            # sideways annex it returns the text reversed ("sutatS
            # noitatnemelpmI"). Those pages keep the band path, which honours
            # _ROTATED_DIRS. Only the upright review tables need cell splitting.
            parts.append(_band_text(page, top, bottom))
        y = max(y, bottom)
    if y < page.height:
        parts.append(_band_text(page, y, page.height))
    return "\n".join(p for p in parts if p and p.strip())


def _is_upright_region(page, bbox: tuple, min_share: float = 0.9) -> bool:
    """True when a region's characters are predominantly upright."""
    chars = [c for c in page.chars if _in_any_bbox(c, [bbox])]
    if not chars:
        return True
    upright = sum(1 for c in chars if c.get("upright", True))
    return upright / len(chars) >= min_share


def _band_text(page, top: float, bottom: float) -> str:
    """Text of a full-width horizontal band, tolerating degenerate crops."""
    top = max(0.0, min(top, page.height))
    bottom = max(0.0, min(bottom, page.height))
    if bottom - top < 1.0:
        return ""
    try:
        band = page.crop((0, top, page.width, bottom))
    except ValueError:  # pragma: no cover - crop outside page bounds
        return ""
    return band.extract_text(**_ROTATED_DIRS) or ""


def extract_pdf_text(pdf_path: str | Path, decode_legacy: bool = True,
                     unmapped: Counter | None = None) -> str:
    """Extract text from a PDF, page by page, preserving reading order.

    Documents that are actually typeset in legacy Nepali fonts go through the
    font-aware path and come back as Unicode Devanagari. Everything else (the
    NRB-English PDFs) keeps pdfplumber's own text assembly, and only inherits
    the sideways-annex handling, which those PDFs need just as much. Pass
    `decode_legacy=False` to inspect the raw carrier text.
    """
    pages = []
    with pdfplumber.open(str(pdf_path)) as pdf:
        legacy = decode_legacy and _has_legacy_fonts(pdf)
        for page in pdf.pages:
            if legacy:
                pages.append(_page_text_by_font(page, unmapped))
            else:
                pages.append(_page_text_with_tables(page))
    return "\n".join(pages)


def _font_family_counts(pdf, max_pages: int | None = None) -> Counter:
    counts: Counter = Counter()
    pages = pdf.pages if max_pages is None else pdf.pages[:max_pages]
    for page in pages:
        for c in page.chars:
            counts[font_family(c["fontname"])] += 1
    return counts


def _has_legacy_fonts(pdf, min_share: float = 0.10, max_pages: int | None = 10) -> bool:
    counts = _font_family_counts(pdf, max_pages)
    total = sum(counts.values())
    if not total:
        return False
    return (total - counts[LATIN]) / total >= min_share


def pdf_font_families(pdf_path: str | Path) -> Counter:
    """Count characters per font family. Drives the extraction audit."""
    with pdfplumber.open(str(pdf_path)) as pdf:
        return _font_family_counts(pdf)


def is_legacy_encoded(pdf_path: str | Path, min_share: float = 0.10) -> bool:
    """True when a meaningful share of the PDF is drawn in legacy Nepali fonts."""
    with pdfplumber.open(str(pdf_path)) as pdf:
        return _has_legacy_fonts(pdf, min_share, max_pages=None)


def devanagari_ratio(text: str) -> float:
    letters = [c for c in text if not c.isspace()]
    if not letters:
        return 0.0
    deva = sum(1 for c in letters if ord(c) in _DEVANAGARI_RANGE)
    return deva / len(letters)


def replacement_ratio(text: str) -> float:
    if not text:
        return 0.0
    return text.count(_REPLACEMENT_CHAR) / len(text)


@dataclass
class ExtractionAudit:
    doc_id: str
    language: str
    n_chars: int
    devanagari_ratio: float
    replacement_ratio: float
    unmapped_chars: int
    passed: bool
    reason: str


def audit_devanagari(doc_id: str, text: str, cfg,
                     unmapped: Counter | None = None) -> ExtractionAudit:
    """Decide whether a Nepali extraction is trustworthy or needs OCR.

    Devanagari ratio is measured over letters only. Tables of figures make up a
    large share of these documents, and Devanagari numerals are counted as
    Devanagari, but Latin punctuation and units are not, so the threshold is
    read as "is this text, or is it garbled font output".
    """
    dv = devanagari_ratio(text)
    rr = replacement_ratio(text)
    n_unmapped = sum(unmapped.values()) if unmapped else 0
    min_dv = cfg.audit.min_devanagari_char_ratio
    max_rr = cfg.audit.max_replacement_char_ratio

    passed, reason = True, "ok"
    if dv < min_dv:
        passed, reason = False, f"devanagari_ratio {dv:.2f} < {min_dv} (likely garbled font)"
    elif rr > max_rr:
        passed, reason = False, f"replacement_ratio {rr:.3f} > {max_rr} (encoding loss)"

    return ExtractionAudit(
        doc_id=doc_id,
        language="ne",
        n_chars=len(text),
        devanagari_ratio=round(dv, 4),
        replacement_ratio=round(rr, 5),
        unmapped_chars=n_unmapped,
        passed=passed,
        reason=reason,
    )


def ocr_pdf_nepali(pdf_path: str | Path, dpi: int = 300) -> str:
    """OCR fallback for Devanagari PDFs whose embedded text is unusable.

    Requires system Tesseract with the Nepali pack (`nep`) and `pdf2image`
    (which needs poppler). Kept optional so the core pipeline has no heavy
    system deps unless a document actually fails the audit.
    """
    try:
        import pytesseract
        from pdf2image import convert_from_path
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError(
            "OCR fallback needs `pytesseract` + `pdf2image` (and system tesseract "
            "with the `nep` language pack and poppler)."
        ) from exc

    images = convert_from_path(str(pdf_path), dpi=dpi)
    return "\n".join(pytesseract.image_to_string(img, lang="nep") for img in images)


def audit_to_dict(a: ExtractionAudit) -> dict:
    return asdict(a)

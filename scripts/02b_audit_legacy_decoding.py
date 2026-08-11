"""Stage 02b: validate the legacy Nepali font decoding.

The decoder in `nrbnlp.legacy_fonts` is a hand-built mapping table, which makes
it the same kind of soft validity link as the stance lexicon: it must be
evidenced, not asserted. This script produces that evidence in two ways.

1. Coverage. Every Preeti/Himali codepoint in the corpus is either in the
   mapping table or counted as unmapped. Unmapped characters are reported with
   the words they appear in, so the residue can be inspected rather than
   assumed harmless.

2. Independent agreement. A sample of pages is rendered and read with Tesseract
   `nep`, an instrument that shares no code and no assumptions with the
   mapping, and the decoded text is compared with the OCR text. OCR is itself
   noisy on Devanagari, so this is a corroboration check (are we reading the
   same document?), not a gold standard: an agreement in the region of 0.7 to
   0.9 is the expected result for a correct decoding, and a low score points at
   a broken mapping.

Usage:
    python scripts/02b_audit_legacy_decoding.py [--pages-per-doc 3]

Outputs:
    reports/legacy_decoding_audit.csv    per-document coverage + OCR agreement
    reports/legacy_decoding_unmapped.csv  every unmapped codepoint, with context
"""
from __future__ import annotations

import argparse
import difflib
import re
import shutil
import subprocess
import tempfile
from collections import Counter
from pathlib import Path

import pandas as pd
import pdfplumber

from nrbnlp.config import load_config
from nrbnlp.extraction import _page_text_by_font, devanagari_ratio
from nrbnlp.legacy_fonts import PREETI, convert_run, font_family
from nrbnlp.registry import load_registry

_WS = re.compile(r"\s+")


def ocr_page(pdf_path: str, page_number: int, dpi: int = 300) -> str | None:
    """OCR a single page with Tesseract `nep`. None when the tools are absent."""
    if not (shutil.which("pdftoppm") and shutil.which("tesseract")):
        return None
    with tempfile.TemporaryDirectory() as tmp:
        stem = Path(tmp) / "page"
        subprocess.run(
            ["pdftoppm", "-r", str(dpi), "-f", str(page_number), "-l",
             str(page_number), "-png", pdf_path, str(stem)],
            check=True, capture_output=True,
        )
        images = sorted(Path(tmp).glob("page*.png"))
        if not images:
            return None
        out = Path(tmp) / "ocr"
        # --psm 1 turns on orientation detection, without which Tesseract reads
        # the sideways statistical annexes as noise and the comparison measures
        # the OCR's failure rather than the decoder's.
        subprocess.run(
            ["tesseract", str(images[0]), str(out), "-l", "nep", "--psm", "1"],
            check=True, capture_output=True,
        )
        return (out.with_suffix(".txt")).read_text(encoding="utf-8", errors="replace")


def similarity(a: str, b: str) -> float:
    """Character-level agreement between two renderings of the same page."""
    a = _WS.sub("", a)
    b = _WS.sub("", b)
    if not a or not b:
        return 0.0
    return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()


def sample_pages(n_pages: int, k: int) -> list[int]:
    """Evenly spaced 1-based page numbers, skipping the cover page."""
    if n_pages <= 1:
        return [1]
    k = min(k, n_pages - 1)
    step = max(1, (n_pages - 1) // (k + 1))
    return [min(n_pages, 1 + step * (i + 1)) for i in range(k)]


def audit_document(doc_id: str, pdf_path: str, pages_per_doc: int) -> tuple[dict, list[dict]]:
    unmapped: Counter = Counter()
    contexts: dict[str, Counter] = {}
    decoded_pages: list[str] = []

    with pdfplumber.open(pdf_path) as pdf:
        n_pages = len(pdf.pages)
        for page in pdf.pages:
            before = sum(unmapped.values())
            text = _page_text_by_font(page, unmapped)
            decoded_pages.append(text)
            if sum(unmapped.values()) > before:
                _collect_contexts(page, contexts)
        sampled = sample_pages(n_pages, pages_per_doc)
        pairs = []
        for pno in sampled:
            ocr = ocr_page(pdf_path, pno)
            if ocr is None:
                continue
            pairs.append(similarity(decoded_pages[pno - 1], ocr))

    text = "\n".join(decoded_pages)
    n_chars = len(_WS.sub("", text))
    row = {
        "doc_id": doc_id,
        "n_pages": n_pages,
        "n_chars": n_chars,
        "devanagari_ratio": round(devanagari_ratio(text), 4),
        "n_unmapped": sum(unmapped.values()),
        "unmapped_ratio": round(sum(unmapped.values()) / max(n_chars, 1), 6),
        "ocr_pages_compared": len(pairs),
        "ocr_similarity_mean": round(sum(pairs) / len(pairs), 4) if pairs else None,
        "ocr_similarity_min": round(min(pairs), 4) if pairs else None,
    }
    residue = [
        {
            "doc_id": doc_id,
            "codepoint": f"U+{ord(ch):04X}",
            "char": ch,
            "count": n,
            "example_words": " ".join(w for w, _ in contexts.get(ch, Counter()).most_common(5)),
        }
        for ch, n in unmapped.most_common()
    ]
    return row, residue


def _collect_contexts(page, contexts: dict[str, Counter]) -> None:
    """Record the carrier words that contain still-unmapped codepoints."""
    for w in page.dedupe_chars(tolerance=1).extract_words(extra_attrs=["fontname"]):
        family = font_family(w["fontname"])
        if family == PREETI:
            probe: Counter = Counter()
            convert_run(w["text"], family, probe)
            for ch in probe:
                contexts.setdefault(ch, Counter())[w["text"]] += 1


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pages-per-doc", type=int, default=3,
                    help="pages per document to cross-check against OCR")
    args = ap.parse_args()

    cfg = load_config()
    reg = load_registry(cfg)
    rows, residues = [], []

    for _, r in reg.iterrows():
        if r["ne_available"] not in ("True", True):
            continue
        row, residue = audit_document(r["doc_id"], r["pdf_path_ne"], args.pages_per_doc)
        rows.append(row)
        residues.extend(residue)
        print(f"{row['doc_id']}: deva={row['devanagari_ratio']:.3f} "
              f"unmapped={row['n_unmapped']} ({row['unmapped_ratio']:.5f}) "
              f"ocr_sim={row['ocr_similarity_mean']}")

    reports = cfg.path("reports")
    reports.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(reports / "legacy_decoding_audit.csv", index=False)
    pd.DataFrame(residues).to_csv(reports / "legacy_decoding_unmapped.csv", index=False)
    print(f"\nWritten: {reports / 'legacy_decoding_audit.csv'}")
    print(f"Written: {reports / 'legacy_decoding_unmapped.csv'}")


if __name__ == "__main__":
    main()

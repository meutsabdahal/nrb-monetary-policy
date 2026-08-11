"""Module 2: Corpus registry.

Builds and loads the per-document metadata table for the validation subset.
Each row links a document to its two source PDFs (Devanagari + NRB-English)
and the policy facts H1 will need. Governor / policy_rate / rate_direction are
left EMPTY on purpose; populate them from verified NRB sources, never guess,
because H1's correspondence test depends on them.
"""
from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

from .config import Config

_DIGITS = re.compile(r"\d+")


def _year_pair(fiscal_year: str) -> tuple[str, str] | None:
    """Turn '2076/77' (or '2019/20', '76-77') into its two two-digit years.

    Returns ('76', '77'); None if the string holds no usable year pair.
    """
    runs = _DIGITS.findall(str(fiscal_year))
    if len(runs) < 2:
        return None
    return runs[0][-2:], runs[1][-2:]


def _filename_pairs(name: str) -> set[tuple[str, str]]:
    """Every consecutive two-digit year pair appearing in a filename.

    'Monetary Policy for 19-20 (76-77).pdf' -> {('19','20'), ('20','76'),
    ('76','77')}. Matching on pairs rather than single years keeps
    '2076/77' from colliding with a file that merely mentions 76 elsewhere.
    """
    runs = [r[-2:] for r in _DIGITS.findall(name)]
    return {(a, b) for a, b in zip(runs, runs[1:])}


def find_pdf(directory: Path, doc_id: str, fiscal_year_bs: str,
             gregorian: str = "") -> Path | None:
    """Locate a document's PDF in `directory`.

    The documented convention is `<doc_id>.pdf`, but NRB's downloads keep their
    own names ('Monetary Policy for 19-20 (76-77).pdf'). Try the convention
    first, then fall back to matching the Bikram Sambat year pair in the
    filename, then the Gregorian pair. Returns None if nothing matches.
    """
    exact = directory / f"{doc_id}.pdf"
    if exact.is_file():
        return exact
    if not directory.is_dir():
        return None

    candidates = sorted(p for p in directory.glob("*.pdf") if p.is_file())
    for fiscal_year in (fiscal_year_bs, gregorian):
        pair = _year_pair(fiscal_year)
        if pair is None:
            continue
        matches = [p for p in candidates if pair in _filename_pairs(p.name)]
        if len(matches) == 1:
            return matches[0]
        if len(matches) > 1:
            raise ValueError(
                f"Ambiguous PDF for {doc_id} in {directory}: "
                f"{[m.name for m in matches]}. Rename the intended file to "
                f"{doc_id}.pdf to disambiguate."
            )
    return None

REGISTRY_COLUMNS = [
    "doc_id",
    "fiscal_year_bs",
    "gregorian",
    "pdf_path_en",
    "pdf_path_ne",
    "en_available",
    "ne_available",
    "governor",          # TODO: fill from NRB
    "policy_rate",       # TODO: prevailing policy (bank) rate at publication
    "rate_direction",    # TODO: one of {hike, cut, hold} at the review
    "notes",
]


def build_registry(cfg: Config) -> pd.DataFrame:
    """Construct the registry from the validation_documents list in config.

    PDF paths are stored RELATIVE to the project root so the registry stays
    valid when the repository is moved, cloned, or shared.
    """
    raw_en = cfg.path("raw_en")
    raw_ne = cfg.path("raw_ne")
    rows = []
    for d in cfg.validation_documents:
        doc_id = d["doc_id"]
        gregorian = d.get("gregorian", "")
        en_pdf = find_pdf(raw_en, doc_id, d["fiscal_year_bs"], gregorian)
        ne_pdf = find_pdf(raw_ne, doc_id, d["fiscal_year_bs"], gregorian)
        rows.append(
            {
                "doc_id": doc_id,
                "fiscal_year_bs": d["fiscal_year_bs"],
                "gregorian": gregorian,
                "pdf_path_en": cfg.relativize(en_pdf) if en_pdf else "",
                "pdf_path_ne": cfg.relativize(ne_pdf) if ne_pdf else "",
                "en_available": en_pdf is not None,
                "ne_available": ne_pdf is not None,
                "governor": "",
                "policy_rate": "",
                "rate_direction": "",
                "notes": "",
            }
        )
    return pd.DataFrame(rows, columns=REGISTRY_COLUMNS)


def save_registry(df: pd.DataFrame, cfg: Config) -> Path:
    out = cfg.path("registry_csv")
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False)
    return out


def load_registry(cfg: Config) -> pd.DataFrame:
    """Load the registry, resolving stored paths against THIS checkout's root.

    Stored paths are relative, so they are re-anchored here; any absolute path
    left over from another machine is re-resolved by filename lookup.
    availability is recomputed from the filesystem rather than trusted from the
    CSV, so a stale registry cannot make a stage silently skip every document.
    """
    path = cfg.path("registry_csv")
    if not path.is_file():
        raise FileNotFoundError(
            f"Registry not found at {path}. Run: python scripts/01_build_registry.py"
        )
    df = pd.read_csv(path, dtype=str).fillna("")

    for side, raw_key in (("en", "raw_en"), ("ne", "raw_ne")):
        raw_dir = cfg.path(raw_key)
        col = f"pdf_path_{side}"
        resolved = []
        for _, row in df.iterrows():
            candidate = cfg.resolve(row[col]) if row[col] else None
            if candidate is None or not candidate.is_file():
                # Stale or foreign path (e.g. written on another machine):
                # fall back to locating the PDF in this checkout.
                candidate = find_pdf(raw_dir, row["doc_id"], row["fiscal_year_bs"],
                                     row.get("gregorian", ""))
            resolved.append(str(candidate) if candidate else "")
        df[col] = resolved
        df[f"{side}_available"] = [str(bool(p)) for p in resolved]

    return df

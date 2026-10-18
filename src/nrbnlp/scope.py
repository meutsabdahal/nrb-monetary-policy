"""Scoring scope: which prose segments LM, the stance lexicon and FinBERT score.

Decision 7 of notes/experiments/2026-10-18_decisions-before-freeze.md. config's
scoring_scope is one of:

- body, the primary scope: prose segments in a numbered paragraph inside the statement
  body, from the section labels of the segmentation (commit 4f4db16). A section
  starts at the first heading after the contents page and runs up to the page that
  holds the last numbered paragraph, so a segment inside the body has a section. It
  must also have a paragraph id and not be a heading. A heading segment's text is its
  own section's heading, or that heading followed by the next ones when a part title
  stands over a section title and the two join into one segment.
- document: every prose segment, the step 4.2 check.

A run in another scope than the primary one writes every scope-dependent output to the
configured path with the scope added to its name (scoped), so that switching
scoring_scope never replaces a primary output.
"""

import string
from collections.abc import Mapping
from pathlib import Path, PurePosixPath
from typing import Any

import pandas as pd

SCOPES = ("body", "document")
# The primary scope (decision 7); the other one is the step 4.2 check.
PRIMARY_SCOPE = "body"
# The segment columns in_scope reads.
SCOPE_COLUMNS = ["text", "is_prose", "para_id", "section_id", "section"]


def scope_of(values: Mapping[str, Any]) -> str:
    """config's scoring_scope, checked."""
    scope = values["scoring_scope"]
    if scope not in SCOPES:
        raise ValueError(f"scoring_scope {scope!r} is not one of {', '.join(SCOPES)}")
    return scope


def scoped(path: str, scope: str) -> str:
    """A scope-dependent output's path: as configured for the primary scope, else named."""
    if scope == PRIMARY_SCOPE:
        return path
    p = PurePosixPath(path)
    return str(p.with_name(f"{p.stem}_{scope}{p.suffix}"))


def scoped_path(config, relative: str) -> Path:
    """config.path of a scope-dependent output, for config's scoring_scope."""
    return config.path(scoped(relative, scope_of(config.values)))


def _normal(text: str) -> str:
    """Whitespace collapsed and trailing punctuation dropped, for comparing headings."""
    return " ".join(str(text).split()).rstrip(string.punctuation + " ")


def headings(segments: pd.DataFrame) -> pd.Series:
    """Whether each segment is a heading: its section's heading, alone or stacked."""
    titles = {
        int(section_id): _normal(title)
        for section_id, title in segments.dropna(subset=["section_id"])
        .groupby("section_id")["section"]
        .first()
        .items()
    }
    flags = []
    for text, section_id in zip(segments["text"], segments["section_id"], strict=True):
        found = False
        if not pd.isna(section_id):
            text, s, joined = _normal(text), int(section_id), ""
            while s in titles and len(joined) < len(text) and not found:
                joined = f"{joined} {titles[s]}".strip()
                found = joined == text
                s += 1
        flags.append(found)
    return pd.Series(flags, index=segments.index, dtype=bool)


def in_scope(segments: pd.DataFrame, scope: str) -> pd.Series:
    """Which of a document's segments the instruments score in scope (body or document).

    segments has the SCOPE_COLUMNS of a segmentation output. Debris is never in scope.
    """
    if scope not in SCOPES:
        raise ValueError(f"scoring_scope {scope!r} is not one of {', '.join(SCOPES)}")
    prose = segments["is_prose"].astype(bool)
    if scope == "document":
        return prose
    numbered = segments["para_id"].notna() & segments["section_id"].notna()
    return prose & numbered & ~headings(segments)

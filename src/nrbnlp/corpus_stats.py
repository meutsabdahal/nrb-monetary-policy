"""Per-document counts shared by the baseline check and the comparability report.

Words are whitespace-separated tokens across all of a document's segments, prose and
debris alike, so paragraph numbers stripped during segmentation are not counted.
"""

import hashlib
import json
import math
import re
import statistics
from collections.abc import Iterable, Mapping, Sequence
from typing import Any

import pandas as pd

from nrbnlp.config import Config

STAT_COLUMNS = (
    "pages",
    "rotated_pages",
    "words",
    "segments",
    "prose",
    "debris",
    "suspected_splices",
)
# Columns whose change against the baseline fails the check.
GATED_COLUMNS = ("segments", "prose")


def document_stats(config: Config, doc_id: str) -> dict[str, Any] | None:
    """Counts for one document, or None if it has not been extracted and segmented."""
    interim = config.path(config.values["paths"]["interim"])
    extraction, segmentation = config.values["extraction"], config.values["segmentation"]
    paths = [
        interim / extraction["report_name"].format(doc_id=doc_id),
        interim / segmentation["report_name"].format(doc_id=doc_id),
        interim / segmentation["segments_name"].format(doc_id=doc_id),
    ]
    if not all(path.is_file() for path in paths):
        return None
    extracted = json.loads(paths[0].read_text(encoding="utf-8"))
    segmented = json.loads(paths[1].read_text(encoding="utf-8"))
    texts = pd.read_parquet(paths[2], columns=["text"])["text"]
    return {
        "doc_id": doc_id,
        "pages": extracted["pages"],
        "rotated_pages": len(extracted["rotated_pages"]),
        "words": int(sum(len(text.split()) for text in texts)),
        "segments": segmented["segments"],
        "prose": segmented["prose"],
        "debris": segmented["debris"],
        "suspected_splices": segmented["suspected_splices"],
    }


def relative_change(old: float, new: float) -> float:
    """Signed change relative to old. Any change from zero is infinite."""
    if old == 0:
        return 0.0 if new == 0 else math.copysign(math.inf, new)
    return (new - old) / old


def baseline_failures(
    current: Mapping[str, Mapping[str, int]],
    baseline: Mapping[str, Mapping[str, int]],
    columns: Sequence[str],
    tolerance: float,
) -> list[str]:
    """Problems that fail the check: gated moves beyond tolerance, documents gained or lost."""
    failures = []
    for doc_id in sorted(set(current) | set(baseline)):
        if doc_id not in baseline:
            failures.append(f"{doc_id}: not in the baseline")
            continue
        if doc_id not in current:
            failures.append(f"{doc_id}: in the baseline but not produced")
            continue
        for column in columns:
            old, new = int(baseline[doc_id][column]), int(current[doc_id][column])
            change = relative_change(old, new)
            if abs(change) > tolerance:
                failures.append(f"{doc_id}: {column} {old} -> {new} ({change:+.1%})")
    return failures


def rows_digest(rows: Iterable[Mapping[str, Any]], columns: Sequence[str]) -> str:
    """Short hash of rows as they would be written, so an acceptance can name them."""
    lines = [",".join(columns)]
    lines += [",".join(str(row[c]) for c in columns) for row in rows]
    return hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest()[:10]


def below_share_of_median(lengths: Mapping[str, float], share: float) -> tuple[float, set[str]]:
    """The corpus median and the documents whose length is below share of it."""
    median = statistics.median(lengths.values())
    return median, {doc_id for doc_id, length in lengths.items() if length < share * median}


def has_note(text: str, note: str) -> bool:
    """Whether text contains note, ignoring case and line breaks inside it."""
    return note.lower() in re.sub(r"\s+", " ", text).lower()

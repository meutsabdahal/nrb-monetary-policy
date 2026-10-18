"""List every section heading found, per document, with the segments under it.

Reads each segmented document's segmentation report (its headings) and segments, and
writes segmentation.headings_report: one row per heading with its page, the paragraph
it stands before, whether the table of contents lists it (blank without one), and its
segments and prose segments. A last row per document counts the segments outside any
section (front matter before the first heading, back matter after the body).
Statements marked unavailable in the registry are skipped and named once.
"""

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

from nrbnlp.config import load_config
from nrbnlp.registry import read_registry, unavailable_line, unavailable_statements


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, default=Path("config/config.yaml"))
    args = parser.parse_args()

    config = load_config(args.config)
    settings = config.values["segmentation"]
    interim = config.path(config.values["paths"]["interim"])
    _, registry = read_registry(config.path(config.values["registry"]["path"]))
    unavailable = unavailable_statements(registry)

    rows, missing = [], []
    for entry in registry:
        doc_id = entry["doc_id"]
        if doc_id in unavailable:
            continue
        report_path = interim / settings["report_name"].format(doc_id=doc_id)
        segments_path = interim / settings["segments_name"].format(doc_id=doc_id)
        if not (report_path.is_file() and segments_path.is_file()):
            missing.append(doc_id)
            continue
        report = json.loads(report_path.read_text(encoding="utf-8"))
        if "headings" not in report:
            print(
                f"{doc_id}: no headings in its report; rerun scripts/03_segment.py", file=sys.stderr
            )
            return 1
        segments = pd.read_parquet(segments_path, columns=["section_id", "is_prose"])
        counts = segments.groupby("section_id", dropna=False)["is_prose"].agg(["size", "sum"])
        for heading in report["headings"] + [None]:
            key = heading["section_id"] if heading else pd.NA
            found = counts.loc[[key]] if key in counts.index else None
            rows.append(
                {
                    "doc_id": doc_id,
                    "section_id": key,
                    "heading": heading["text"] if heading else "(no section)",
                    "page": heading["page"] if heading else pd.NA,
                    "paragraph": heading["paragraph"] if heading else pd.NA,
                    "in_contents": heading["in_contents"] if heading else pd.NA,
                    "segments": int(found["size"].iloc[0]) if found is not None else 0,
                    "prose_segments": int(found["sum"].iloc[0]) if found is not None else 0,
                }
            )
    if not rows:
        print("no segmented documents", file=sys.stderr)
        return 1

    table = pd.DataFrame(rows).astype(
        {"section_id": "Int64", "page": "Int64", "paragraph": "Int64", "in_contents": "boolean"}
    )
    out = config.path(settings["headings_report"])
    out.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(out, index=False, lineterminator="\n")

    print(f"config {config.digest()}")
    for doc_id, frame in table.groupby("doc_id", sort=False):
        outside = frame[frame["section_id"].isna()]["prose_segments"].sum()
        print(
            f"{doc_id}: {frame['section_id'].notna().sum()} headings, "
            f"{frame['prose_segments'].sum()} prose segments, {outside} outside any section"
        )
    if unavailable:
        print(unavailable_line(unavailable))
    if missing:
        print(f"not segmented, left out: {', '.join(missing)}")
    print(f"wrote {settings['headings_report']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Segment extracted statement text into sentences, then classify prose and debris.

Statements marked unavailable in the registry are skipped and named once. For each
document with extracted text in paths.interim, writes a parquet file of
segments (doc_id, seg_id, para_id, text, is_prose, section_id, section) and a JSON
report of counts and headings. The report counts suspected splices of table status
phrases into sentences; the text itself is never edited. Sections come from the
statements' own headings and only label segments.
"""

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

from nrbnlp.config import load_config
from nrbnlp.registry import read_registry, unavailable_line, unavailable_statements
from nrbnlp.segmentation import HeadingRules, outline, segment_text


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, default=Path("config/config.yaml"))
    parser.add_argument(
        "--doc", action="append", metavar="DOC_ID", help="only this document (repeatable)"
    )
    args = parser.parse_args()

    config = load_config(args.config)
    extraction, settings = config.values["extraction"], config.values["segmentation"]
    rules = HeadingRules(**settings["headings"])
    interim = config.path(config.values["paths"]["interim"])
    _, rows = read_registry(config.path(config.values["registry"]["path"]))
    doc_ids = [row["doc_id"] for row in rows]
    if args.doc:
        unknown = sorted(set(args.doc) - set(doc_ids))
        if unknown:
            print(f"not in the registry: {', '.join(unknown)}", file=sys.stderr)
            return 1
        doc_ids = [doc_id for doc_id in doc_ids if doc_id in args.doc]
    unavailable = unavailable_statements(row for row in rows if row["doc_id"] in doc_ids)
    doc_ids = [doc_id for doc_id in doc_ids if doc_id not in unavailable]

    print(f"config {config.digest()}")
    if unavailable:
        print(unavailable_line(unavailable))
    skipped = []
    for doc_id in doc_ids:
        text_path = interim / extraction["text_name"].format(doc_id=doc_id)
        if not text_path.is_file():
            skipped.append(doc_id)
            continue
        extraction_report = interim / extraction["report_name"].format(doc_id=doc_id)
        rotated = set(json.loads(extraction_report.read_text(encoding="utf-8"))["rotated_pages"])
        text = text_path.read_text(encoding="utf-8")
        sections = outline(
            text, rules, settings["header_footer_lines"], settings["min_running_pages"]
        )
        segments = segment_text(
            text,
            settings["protected_abbreviations"],
            settings["min_prose_words"],
            settings["status_phrases"],
            rotated_pages=rotated if settings["debris_on_rotated_pages"] else (),
            header_footer_lines=settings["header_footer_lines"],
            min_running_pages=settings["min_running_pages"],
            sections=sections,
        )

        frame = pd.DataFrame(
            {
                "doc_id": [doc_id] * len(segments),
                "seg_id": range(1, len(segments) + 1),
                "para_id": pd.array([s.para_id for s in segments], dtype="Int64"),
                "text": [s.text for s in segments],
                "is_prose": [s.is_prose for s in segments],
                "section_id": pd.array([s.section_id for s in segments], dtype="Int64"),
                "section": pd.array([s.section for s in segments], dtype="string"),
            }
        )
        frame.to_parquet(interim / settings["segments_name"].format(doc_id=doc_id), index=False)

        splices = [(i, s) for i, s in enumerate(segments, start=1) if s.suspected_splice]
        prose = [s for s in segments if s.is_prose]
        report = {
            "doc_id": doc_id,
            "config": config.digest(),
            "segments": len(segments),
            "prose": len(prose),
            "debris": len(segments) - len(prose),
            "distinct_para_ids": len({s.para_id for s in segments if s.para_id is not None}),
            "suspected_splices": len(splices),
            "suspected_splices_in_prose": sum(s.is_prose for _, s in splices),
            "suspected_splices_on_rotated_pages": sum(
                any(p in rotated for p in range(s.page_start, s.page_end + 1)) for _, s in splices
            ),
            "suspected_splice_seg_ids": [i for i, _ in splices],
            "prose_spanning_page_break": sum(s.page_end > s.page_start for s in prose),
            "header_footer_segments": sum(s.header_footer for s in segments),
            "debris_from_rotated_pages": sum(s.rotated for s in segments),
            "body_end_page": sections.body_end_page,
            "prose_outside_sections": sum(s.section_id is None for s in prose),
            "headings": [
                {
                    "section_id": h.section_id,
                    "text": h.text,
                    "page": h.page,
                    "paragraph": h.paragraph,
                    "in_contents": h.in_contents,
                }
                for h in sections.headings
            ],
        }
        report_path = interim / settings["report_name"].format(doc_id=doc_id)
        report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(
            f"{doc_id}: {report['segments']} segments, {report['prose']} prose, "
            f"{report['debris']} debris, {report['suspected_splices']} suspected splices "
            f"({report['suspected_splices_on_rotated_pages']} on rotated pages), "
            f"{len(sections.headings)} headings"
        )
    if skipped:
        print(f"skipped, no extracted text: {', '.join(skipped)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

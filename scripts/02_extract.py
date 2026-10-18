"""Extract English text from the statement PDFs listed in the corpus registry.

Reads only doc_id, en_pdf, pdf_status and pdf_status_reason from the registry. For each
document whose PDF is on disk, writes its text and a JSON extraction report to
paths.interim. Statements marked unavailable are skipped and named once; any other
document without a PDF is skipped and listed.
"""

import argparse
import json
import sys
from pathlib import Path

from nrbnlp.config import load_config
from nrbnlp.extraction import extract_pdf
from nrbnlp.registry import read_registry, unavailable_line, unavailable_statements


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, default=Path("config/config.yaml"))
    parser.add_argument(
        "--doc", action="append", metavar="DOC_ID", help="only this document (repeatable)"
    )
    args = parser.parse_args()

    config = load_config(args.config)
    settings = config.values["extraction"]
    interim = config.path(config.values["paths"]["interim"])
    _, rows = read_registry(config.path(config.values["registry"]["path"]))
    documents = [(row["doc_id"], row["en_pdf"]) for row in rows]
    if args.doc:
        unknown = sorted(set(args.doc) - {doc_id for doc_id, _ in documents})
        if unknown:
            print(f"not in the registry: {', '.join(unknown)}", file=sys.stderr)
            return 1
        documents = [(doc_id, pdf) for doc_id, pdf in documents if doc_id in args.doc]
    unavailable = unavailable_statements(row for row in rows if row["doc_id"] in dict(documents))
    documents = [(doc_id, pdf) for doc_id, pdf in documents if doc_id not in unavailable]

    print(f"config {config.digest()}")
    if unavailable:
        print(unavailable_line(unavailable))
    interim.mkdir(parents=True, exist_ok=True)
    skipped = []
    for doc_id, pdf in documents:
        if not pdf or not config.path(pdf).is_file():
            skipped.append(doc_id)
            continue
        text, report = extract_pdf(config.path(pdf), settings["min_upright_share"])
        report = {"doc_id": doc_id, "pdf": pdf, "config": config.digest(), **report}
        text_path = interim / settings["text_name"].format(doc_id=doc_id)
        text_path.write_text(text, encoding="utf-8")
        report_path = interim / settings["report_name"].format(doc_id=doc_id)
        report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(
            f"{doc_id}: {report['pages']} pages, {report['tables']} tables, "
            f"rotated {report['rotated_pages'] or 'none'}, "
            f"empty {report['empty_pages'] or 'none'}, {report['chars']} chars"
        )
    if skipped:
        print(f"skipped, no PDF on disk: {', '.join(skipped)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

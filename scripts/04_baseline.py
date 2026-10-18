"""Check per-document segmentation counts against the accepted baseline.

Records pages, rotated pages, words, segments, prose, debris and suspected splices for
every segmented document and compares them with baseline.path. Fails when a
document's segments or prose segments move by more than baseline.tolerance, or when
a document appears or disappears. Statements marked unavailable in the registry are
skipped and named once. Every run prints the diff and a token naming the
current counts. --accept TOKEN rewrites the baseline, and only when TOKEN matches,
so what is accepted is exactly the diff that was reviewed.
"""

import argparse
import csv
import sys
from pathlib import Path

from nrbnlp.config import load_config
from nrbnlp.corpus_stats import (
    GATED_COLUMNS,
    STAT_COLUMNS,
    baseline_failures,
    document_stats,
    relative_change,
    rows_digest,
)
from nrbnlp.registry import read_registry, unavailable_line, unavailable_statements

COLUMNS = ("doc_id", *STAT_COLUMNS)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, default=Path("config/config.yaml"))
    parser.add_argument(
        "--accept",
        metavar="TOKEN",
        help="rewrite the baseline with the current counts; TOKEN is printed by a review run",
    )
    args = parser.parse_args()

    config = load_config(args.config)
    settings = config.values["baseline"]
    _, registry = read_registry(config.path(config.values["registry"]["path"]))
    unavailable = unavailable_statements(registry)
    rows = [
        stats
        for r in registry
        if r["doc_id"] not in unavailable and (stats := document_stats(config, r["doc_id"]))
    ]
    current = {row["doc_id"]: row for row in rows}
    token = rows_digest(rows, COLUMNS)

    path = config.path(settings["path"])
    baseline = None
    if path.is_file():
        with path.open(encoding="utf-8", newline="") as handle:
            baseline = {row["doc_id"]: row for row in csv.DictReader(handle)}

    print(f"config {config.digest()}")
    print(f"baseline {settings['path']}: {'missing' if baseline is None else 'found'}")
    if unavailable:
        print(unavailable_line(unavailable))
    print(f"{'doc_id':11}" + "".join(f"{c:>18}" for c in STAT_COLUMNS))
    for doc_id in sorted(set(current) | set(baseline or {})):
        cells = []
        for column in STAT_COLUMNS:
            new = current.get(doc_id, {}).get(column)
            old = (baseline or {}).get(doc_id, {}).get(column)
            if old is None or new is None:
                cells.append(f"{'-' if new is None else new:>18}")
            elif int(old) == new:
                cells.append(f"{new:>18}")
            else:
                change = relative_change(int(old), new)
                cells.append(f"{f'{old}>{new} {change:+.1%}':>18}")
        print(f"{doc_id:11}" + "".join(cells))
    print(f"token {token}")

    if args.accept is not None:
        if args.accept != token:
            print(
                f"refused: --accept {args.accept} does not match the current counts "
                f"(token {token}). Review the diff above first.",
                file=sys.stderr,
            )
            return 1
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=COLUMNS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        print(f"baseline written: {settings['path']} ({len(rows)} documents)")
        return 0

    if baseline is None:
        print(f"FAIL: no baseline yet. After review, accept with --accept {token}")
        return 1
    failures = baseline_failures(current, baseline, GATED_COLUMNS, settings["tolerance"])
    if failures:
        print(f"FAIL: {len(failures)} changes beyond tolerance {settings['tolerance']:.0%}")
        for failure in failures:
            print(f"  {failure}")
        print(f"If intended, review and accept with --accept {token}")
        return 1
    print(f"OK: segments and prose within {settings['tolerance']:.0%} of the baseline")
    return 0


if __name__ == "__main__":
    sys.exit(main())

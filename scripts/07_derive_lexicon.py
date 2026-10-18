"""Apply R1 to every stance candidate on the pooled lexicon_dev prose.

Calls the leakage guard before reading anything: only lexicon_dev documents, their
segment columns and their registry status columns are read, never a lexicon_test
document or rate data. lexicon_dev statements marked unavailable are skipped and named
once. Counts each
candidate's forms (R1), writes every count to stance.r1_report, and writes the
candidates that fail into the lexicon file's withheld_by_r1 block with their counts.
A frozen lexicon is never rewritten: R1 is only checked against its withheld block,
and the script fails if the block would change.
"""

import argparse
import sys
from collections import Counter
from pathlib import Path

import pandas as pd
import yaml

from nrbnlp.config import load_config
from nrbnlp.lexicon_derivation import (
    load_candidates,
    r1_counts,
    r1_status,
    read_dev_prose,
    unavailable_dev,
    with_withheld,
)
from nrbnlp.registry import unavailable_line
from nrbnlp.stance import clause_parameter


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, default=Path("config/config.yaml"))
    args = parser.parse_args()

    config = load_config(args.config)
    settings = config.values["stance"]
    lexicon_path = config.path(settings["lexicon"])
    lexicon_text = lexicon_path.read_text(encoding="utf-8")
    minimum = clause_parameter(yaml.safe_load(lexicon_text)["rules"], "R1", "min_occurrences")
    candidates = load_candidates(config.path(settings["candidates"]))

    doc_ids = list(config.values["splits"]["lexicon_dev"])
    unavailable = unavailable_dev(config, doc_ids)
    prose, missing = read_dev_prose(config, [d for d in doc_ids if d not in unavailable])
    counts = r1_counts(zip(prose["doc_id"], prose["text"], strict=True), candidates)

    rows = []
    for candidate in candidates:
        occurrences, documents = counts[candidate.term]
        status = r1_status(candidate, occurrences, minimum)
        rows.append(
            {
                "term": candidate.term,
                "occurrences": occurrences,
                "documents": documents,
                "status": status,
            }
        )
    table = pd.DataFrame(rows)
    out = config.path(settings["r1_report"])
    out.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(out, index=False, lineterminator="\n")

    withheld = [(r["term"], r["occurrences"]) for r in rows if r["status"] == "withheld_by_r1"]
    updated = with_withheld(lexicon_text, withheld)
    if yaml.safe_load(lexicon_text).get("frozen") is True:
        # A frozen lexicon is never rewritten (G3): R1 is only checked against it.
        if updated != lexicon_text:
            print(
                f"{settings['lexicon']} is frozen and R1 would change its withheld_by_r1 "
                "block; not written",
                file=sys.stderr,
            )
            return 1
        print(f"{settings['lexicon']} is frozen; R1 reproduces its withheld_by_r1 block")
    else:
        lexicon_path.write_text(updated, encoding="utf-8")

    read = sorted(set(prose["doc_id"]))
    print(f"config {config.digest()}")
    print(f"R1 min_occurrences {minimum}")
    print(f"lexicon_dev documents read: {len(read)} ({', '.join(read)})")
    if unavailable:
        print(unavailable_line(unavailable))
    if missing:
        print(f"lexicon_dev documents with no segments, left out: {', '.join(missing)}")
    print(f"prose segments: {len(prose)}")
    print(table.to_string(index=False))
    print(", ".join(f"{status} {n}" for status, n in sorted(Counter(table["status"]).items())))
    print(f"wrote {settings['r1_report']}; withheld_by_r1 in {settings['lexicon']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

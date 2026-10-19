"""Apply R1 to every stance candidate on the pooled prose in scope of the derivation set.

Calls the leakage guard before reading anything: only the pinned derivation set
(splits.lexicon_derivation_docs, inside lexicon_dev), their segment columns and their
registry status columns are read, never a lexicon_test document or rate data. Those
marked unavailable are skipped and named once. Counts each candidate's forms (R1) in
the prose segments of the configured scoring_scope (decision 7: the body is primary)
and writes every count to stance.r1_report, named for the scope when it is not the
primary one.

Only a primary-scope run writes the lexicon file, and only its withheld_by_r1 block:
the candidates that fail, with their counts. The terms list, and so every entry the
user has approved, is never written. A frozen lexicon is never rewritten: R1 is only
checked against its withheld block, and the script fails if the block would change.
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
from nrbnlp.scope import PRIMARY_SCOPE, scope_of, scoped
from nrbnlp.splits import derivation_docs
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

    scope = scope_of(config.values)
    doc_ids = derivation_docs(config.values["splits"])
    unavailable = unavailable_dev(config, doc_ids)
    prose, missing = read_dev_prose(config, [d for d in doc_ids if d not in unavailable], scope)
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
    report = scoped(settings["r1_report"], scope)
    out = config.path(report)
    out.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(out, index=False, lineterminator="\n")

    withheld = [(r["term"], r["occurrences"]) for r in rows if r["status"] == "withheld_by_r1"]
    updated = with_withheld(lexicon_text, withheld)
    # The terms list is outside the withheld block, so no entry, approved or draft, can
    # change; and a term with an entry is never withheld behind the user's back.
    entries = yaml.safe_load(lexicon_text).get("terms") or []
    if yaml.safe_load(updated).get("terms") != entries:
        print(f"R1 would change the terms of {settings['lexicon']}; not written", file=sys.stderr)
        return 1
    failing = sorted({e["term"] for e in entries} & {term for term, _ in withheld})
    if failing:
        print(
            f"R1 now withholds terms that have entries in {settings['lexicon']}: "
            f"{', '.join(failing)}; not written, the user decides",
            file=sys.stderr,
        )
        return 1
    if scope != PRIMARY_SCOPE:
        print(f"scoring_scope {scope} is not primary: {settings['lexicon']} is not written")
    elif yaml.safe_load(lexicon_text).get("frozen") is True:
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
    print(f"config {config.digest()}; scoring_scope {scope}")
    print(f"R1 min_occurrences {minimum}")
    print(f"lexicon_dev documents read: {len(read)} ({', '.join(read)})")
    if unavailable:
        print(unavailable_line(unavailable))
    if missing:
        print(f"lexicon_dev documents with no segments, left out: {', '.join(missing)}")
    print(f"prose segments: {len(prose)}")
    print(table.to_string(index=False))
    print(", ".join(f"{status} {n}" for status, n in sorted(Counter(table["status"]).items())))
    written = f"; withheld_by_r1 in {settings['lexicon']}" if scope == PRIMARY_SCOPE else ""
    print(f"wrote {report}{written}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

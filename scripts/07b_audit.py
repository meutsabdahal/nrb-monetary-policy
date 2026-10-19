"""Audit every occurrence of the lexicon's terms on the lexicon_dev prose, for R6.

Calls the leakage guard before reading anything and never reads rate data. lexicon_dev
statements marked unavailable in the registry are skipped and named once. Writes one
row per occurrence (doc_id, seg_id, para_id, term, role, matched span, whether it
fired, direction word, tie, anchor present, the hold word that kept it from pairing,
the sentence) to stance.occurrences, with the monetary and hold_correct columns left
empty for the user's judgements, and a per-term summary (occurrences, hits, voided,
ties, held, documents, never fired) to stance.term_summary.
Segments carry no section labels, so seg_id and para_id locate each occurrence.
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

from nrbnlp.config import load_config
from nrbnlp.lexicon_derivation import (
    occurrence_rows,
    read_dev_prose,
    term_summary,
    unavailable_dev,
)
from nrbnlp.registry import unavailable_line
from nrbnlp.stance import load_lexicon

LOCATION = ("doc_id", "seg_id", "para_id")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, default=Path("config/config.yaml"))
    args = parser.parse_args()

    config = load_config(args.config)
    settings = config.values["stance"]
    lexicon = load_lexicon(config.path(settings["lexicon"]), settings)
    if not lexicon.entries:
        print("the lexicon has no terms yet: enter R1 survivors with roles first", file=sys.stderr)
        return 1

    doc_ids = list(config.values["splits"]["lexicon_dev"])
    unavailable = unavailable_dev(config, doc_ids)
    # Every prose segment, not yet the body: step 8.7 moves the audit to the body.
    prose, missing = read_dev_prose(
        config, [d for d in doc_ids if d not in unavailable], "document"
    )
    rows = []
    for segment in prose.itertuples(index=False):
        location = {key: getattr(segment, key) for key in LOCATION}
        rows += [{**location, **row} for row in occurrence_rows(segment.text, lexicon)]

    occurrences = pd.DataFrame(rows)
    summary = term_summary(rows, lexicon)
    for key, table in (("occurrences", occurrences), ("term_summary", summary)):
        out = config.path(settings[key])
        out.parent.mkdir(parents=True, exist_ok=True)
        table.to_csv(out, index=False, lineterminator="\n")

    print(f"config {config.digest()}")
    print(f"lexicon sha256 {lexicon.digest}")
    print(f"lexicon_dev documents read: {prose['doc_id'].nunique()}; prose segments {len(prose)}")
    if unavailable:
        print(unavailable_line(unavailable))
    if missing:
        print(f"lexicon_dev documents with no segments, left out: {', '.join(missing)}")
    print(summary.to_string(index=False))
    never = summary.loc[summary["never_fired"], "term"].tolist()
    print(f"never fired: {', '.join(never) or 'none'}")
    # Hold words are judged one by one (R6's threshold per hold word), so count them.
    held = occurrences.get("held_by", pd.Series(dtype=object)).dropna().value_counts()
    print("held, by hold word: " + (", ".join(f"{w} {n}" for w, n in held.items()) or "none"))
    print(f"wrote {settings['occurrences']} and {settings['term_summary']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

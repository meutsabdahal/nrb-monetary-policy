"""Write the R6 worksheet and summary for the lexicon's terms on the lexicon_dev prose.

Calls the leakage guard before reading anything and never reads rate data. lexicon_dev
statements marked unavailable in the registry are skipped and named once. Reads the
prose segments of the configured scoring_scope (the body; nrbnlp.scope) and, following
the eighth amendment of the decision log, writes to stance.r6.worksheet one row per
scored hit and per held occurrence, with empty monetary and hold_correct columns for
the user, a seeded sample marked where a term has more than stance.r6.sample_size rows;
and to stance.r6.summary one row per term with its counts (occurrences, documents,
hits, rows, sample size, ties, held, negation-voided, in blocked collocations,
unscored, paired and unpaired) and whether it never fires. Outputs are named for the
scope when it is not the primary one. No per-document score or total is computed.
"""

import argparse
import sys
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd

from nrbnlp.config import load_config
from nrbnlp.lexicon_derivation import (
    WORKSHEET_COLUMNS,
    r6_sample,
    r6_segment,
    r6_summary,
    read_dev_prose,
    unavailable_dev,
)
from nrbnlp.registry import unavailable_line
from nrbnlp.scope import scope_of, scoped
from nrbnlp.stance import load_lexicon


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, default=Path("config/config.yaml"))
    args = parser.parse_args()

    config = load_config(args.config)
    settings = config.values["stance"]
    r6 = settings["r6"]
    lexicon = load_lexicon(config.path(settings["lexicon"]), settings)
    if not lexicon.entries:
        print("the lexicon has no terms yet: enter R1 survivors with roles first", file=sys.stderr)
        return 1

    scope = scope_of(config.values)
    doc_ids = list(config.values["splits"]["lexicon_dev"])
    unavailable = unavailable_dev(config, doc_ids)
    prose, missing = read_dev_prose(config, [d for d in doc_ids if d not in unavailable], scope)
    rows, counts, documents = [], Counter(), defaultdict(set)
    for segment in prose.itertuples(index=False):
        found, segment_counts = r6_segment(segment.text, lexicon)
        rows += [{"doc_id": segment.doc_id, "seg_id": segment.seg_id, **row} for row in found]
        counts.update(segment_counts)
        for (term, name), n in segment_counts.items():
            if name == "occurrences" and n:
                documents[term].add(segment.doc_id)
    rows = r6_sample(rows, lexicon, int(r6["sample_size"]), int(r6["seed"]))
    worksheet = pd.DataFrame(rows, columns=list(WORKSHEET_COLUMNS))
    summary = r6_summary(counts, documents, rows, lexicon)
    names = {key: scoped(r6[key], scope) for key in ("worksheet", "summary")}
    for key, table in (("worksheet", worksheet), ("summary", summary)):
        out = config.path(names[key])
        out.parent.mkdir(parents=True, exist_ok=True)
        table.to_csv(out, index=False, lineterminator="\n")

    print(f"config {config.digest()}; scoring_scope {scope}")
    print(f"lexicon sha256 {lexicon.digest}")
    print(f"lexicon_dev documents read: {prose['doc_id'].nunique()}; prose segments {len(prose)}")
    if unavailable:
        print(unavailable_line(unavailable))
    if missing:
        print(f"lexicon_dev documents with no segments, left out: {', '.join(missing)}")
    print(summary.to_string(index=False))
    never = summary.loc[summary["never_fires"], "term"].tolist()
    print(f"never fire: {', '.join(never) or 'none'}")
    # Hold words are judged one by one (R6's threshold per hold word, C1), so count them.
    held = worksheet["held_by"].dropna().value_counts()
    print("held, by hold word: " + (", ".join(f"{w} {n}" for w, n in held.items()) or "none"))
    print(f"worksheet rows {len(worksheet)}; wrote {names['worksheet']} and {names['summary']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

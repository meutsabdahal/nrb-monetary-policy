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

A worksheet that already holds judgements is never replaced. When the audit gives the
same rows it is kept as it is; when the rows differ the script stops, and the user
decides what becomes of the judgements.
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

from nrbnlp.config import load_config
from nrbnlp.lexicon_derivation import judged, r6_audit, row_keys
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
    worksheet, summary, read = r6_audit(config, lexicon, scope)
    names = {key: scoped(r6[key], scope) for key in ("worksheet", "summary")}
    path = config.path(names["worksheet"])
    kept = False
    if path.is_file():
        existing = pd.read_csv(path, dtype=str, keep_default_na=False)
        if judged(existing):
            if row_keys(existing) != row_keys(worksheet):
                print(
                    f"{names['worksheet']} holds judgements and the audit now gives other rows; "
                    "nothing written: the user decides what becomes of the judgements",
                    file=sys.stderr,
                )
                return 1
            kept = True
    path.parent.mkdir(parents=True, exist_ok=True)
    if not kept:
        worksheet.to_csv(path, index=False, lineterminator="\n")
    summary.to_csv(config.path(names["summary"]), index=False, lineterminator="\n")

    print(f"config {config.digest()}; scoring_scope {scope}")
    print(f"lexicon sha256 {lexicon.digest}")
    print(f"lexicon_dev documents read: {read['documents']}; prose segments {read['segments']}")
    if read["unavailable"]:
        print(unavailable_line(read["unavailable"]))
    if read["missing"]:
        print(f"lexicon_dev documents with no segments, left out: {', '.join(read['missing'])}")
    print(summary.to_string(index=False))
    never = summary.loc[summary["never_fires"], "term"].tolist()
    print(f"never fire: {', '.join(never) or 'none'}")
    # Hold words are judged one by one (R6's threshold per hold word, C1), so count them.
    held = worksheet["held_by"].dropna().value_counts()
    print("held, by hold word: " + (", ".join(f"{w} {n}" for w, n in held.items()) or "none"))
    if kept:
        print(f"{names['worksheet']} holds judgements and its rows are unchanged: kept as it is")
    written = names["summary"] if kept else f"{names['worksheet']} and {names['summary']}"
    print(f"worksheet rows {len(worksheet)}; wrote {written}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

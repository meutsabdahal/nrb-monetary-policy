"""Write the R6 worksheet and summary for the lexicon's terms on the lexicon_dev prose.

Calls the leakage guard before reading anything and never reads rate data. Reads only
the pinned derivation set (splits.lexicon_derivation_docs); those marked unavailable in
the registry are skipped and named once. Reads the
prose segments of the configured scoring_scope (the body; nrbnlp.scope) and, following
the eighth amendment of the decision log, writes to stance.r6.worksheet one row per
scored hit and per held occurrence, with empty monetary and hold_correct columns for
the user, a seeded sample marked where a term has more than stance.r6.sample_size rows;
and to stance.r6.summary one row per term with its counts (occurrences, documents,
hits, rows, sample size, ties, held, negation-voided, in blocked collocations,
unscored, paired and unpaired) and whether it never fires. Outputs are named for the
scope when it is not the primary one. No per-document score or total is computed.
Segments that name another central bank are not scored (S13) and are counted.

Judgements are never lost or made up. When the audit gives the same rows as a judged
worksheet, the worksheet is kept as it is. When the rows differ, as after an R6 remedy,
the judgements carry over to the rows that still exist (eleventh amendment, K6), the
new rows are left blank and listed for the user, and the rows that no longer exist are
counted.
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

from nrbnlp.config import load_config
from nrbnlp.lexicon_derivation import carry_judgements, judged, r6_audit, row_keys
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
    kept, carried = False, None
    if path.is_file():
        existing = pd.read_csv(path, dtype=str, keep_default_na=False)
        if judged(existing):
            if row_keys(existing) == row_keys(worksheet):
                kept = True
            else:
                worksheet, new, removed = carry_judgements(existing, worksheet)
                carried = (new, removed)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not kept:
        worksheet.to_csv(path, index=False, lineterminator="\n")
    summary.to_csv(config.path(names["summary"]), index=False, lineterminator="\n")

    print(f"config {config.digest()}; scoring_scope {scope}")
    print(f"lexicon sha256 {lexicon.digest}")
    print(f"lexicon_dev documents read: {read['documents']}; prose segments {read['segments']}")
    print(f"segments naming another central bank, not scored (S13): {read['other_bank_segments']}")
    if read["unavailable"]:
        print(unavailable_line(read["unavailable"]))
    if read["missing"]:
        print(f"lexicon_dev documents with no segments, left out: {', '.join(read['missing'])}")
    print(summary.to_string(index=False))
    never = summary.loc[summary["never_fires"], "term"].tolist()
    print(f"never fire: {', '.join(never) or 'none'}")
    # Hold words are judged one by one (R6's threshold per hold word, C1), so count them.
    held = worksheet["held_by"].fillna("")
    held = held[held != ""].value_counts()
    print("held, by hold word: " + (", ".join(f"{w} {n}" for w, n in held.items()) or "none"))
    if kept:
        print(f"{names['worksheet']} holds judgements and its rows are unchanged: kept as it is")
    if carried is not None:
        new, removed = carried
        print(
            f"{names['worksheet']} held judgements and the rows changed: judgements kept on "
            f"{int((~new).sum())} rows that still exist; {removed} rows no longer exist; "
            f"{int(new.sum())} new rows left blank for the user"
        )
        for number, row in worksheet[new].iterrows():
            print(
                f"  new row {number + 1}: {row['term']} ({row['role']}, {row['row_type']}), "
                f"span {row['span']!r}, direction word {row['direction_word'] or '-'}, "
                f"held_by {row['held_by'] or '-'}"
            )
    written = names["summary"] if kept else f"{names['worksheet']} and {names['summary']}"
    print(f"worksheet rows {len(worksheet)}; wrote {written}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

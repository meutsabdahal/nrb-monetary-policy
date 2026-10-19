"""R6 purity, with its n, per term, direction word and hold word, from the judged worksheet.

Fixed before any judgement existed (ninth amendment of the decision log). Reads
stance.r6.worksheet of the configured scoring_scope, whose monetary and held rows'
hold_correct hold y, n or a blank for a row not yet judged, and which must still be
what the audit gives: the rows are recomputed from the prose of the pinned derivation set
(splits.lexicon_derivation_docs, through the leakage guard, never rate data) with the
current lexicon and compared. Purity is the
share of y among the judged rows:

- a term: in monetary, among its hit rows marked sampled; held rows are not in it;
- a direction word: in monetary, among every instrument hit it took part in;
- a hold word: in hold_correct, among its held rows.

Each is compared with R6's min_purity in the lexicon file and reported with its n, as
pass, below or no rows; an item with a row not yet judged is pending, with the number
of such rows (eleventh amendment, K6). Writes stance.r6.purity, named for the scope
when it is not the primary one. No per-document score or total is computed.
"""

import argparse
import sys
from pathlib import Path

import pandas as pd
import yaml

from nrbnlp.config import load_config
from nrbnlp.lexicon_derivation import WORKSHEET_COLUMNS, r6_audit, r6_purity, row_keys
from nrbnlp.scope import scope_of, scoped
from nrbnlp.stance import load_lexicon


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, default=Path("config/config.yaml"))
    args = parser.parse_args()

    config = load_config(args.config)
    settings = config.values["stance"]
    r6 = settings["r6"]
    lexicon_path = config.path(settings["lexicon"])
    lexicon = load_lexicon(lexicon_path, settings)
    rules = yaml.safe_load(lexicon_path.read_text(encoding="utf-8"))["rules"]
    # R6's threshold is a share, read as it is: clause_parameter casts to an integer.
    min_purity = float(next(r["min_purity"] for r in rules if r["id"] == "R6"))
    scope = scope_of(config.values)
    names = {key: scoped(r6[key], scope) for key in ("worksheet", "purity")}
    path = config.path(names["worksheet"])
    if not path.is_file():
        print(f"{names['worksheet']} not found: run scripts/07b_audit.py", file=sys.stderr)
        return 1
    worksheet = pd.read_csv(path, dtype=str, keep_default_na=False)
    if list(worksheet.columns) != list(WORKSHEET_COLUMNS):
        print(f"{names['worksheet']} does not have the worksheet's columns", file=sys.stderr)
        return 1
    fresh, _, _ = r6_audit(config, lexicon, scope)
    if row_keys(worksheet) != row_keys(fresh):
        print(
            f"{names['worksheet']} no longer matches the audit with the current lexicon: "
            "rerun 07b_audit.py and judge the changed rows",
            file=sys.stderr,
        )
        return 1
    try:
        purity = r6_purity(worksheet, lexicon, min_purity)
    except ValueError as error:
        print(f"{names['worksheet']}: {error}", file=sys.stderr)
        return 1
    out = config.path(names["purity"])
    out.parent.mkdir(parents=True, exist_ok=True)
    purity.to_csv(out, index=False, lineterminator="\n")

    print(f"config {config.digest()}; scoring_scope {scope}; lexicon sha256 {lexicon.digest}")
    print(f"R6 min_purity {min_purity}; worksheet rows {len(worksheet)}")
    print(purity.to_string(index=False, float_format="{:.3f}".format))
    below = purity.loc[purity["status"] == "below", "name"].tolist()
    print(f"below min_purity: {', '.join(below) or 'none'}")
    pending = purity.loc[purity["status"] == "pending", "name"].tolist()
    if pending:
        print(f"pending, with rows not yet judged: {', '.join(pending)}")
    print(f"wrote {names['purity']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

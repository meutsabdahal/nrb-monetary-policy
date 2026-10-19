"""The share of each statement's LM uncertainty hits that are the configured words.

For every segmented statement and both scoring scopes (body and document, nrbnlp.scope),
counts the Uncertainty hits in the prose segments in scope, the hits of each word in
lm.word_shares.words, and their combined share of the hits. Counting follows 06 exactly
(the dictionary years, the month "may"; nrbnlp.lm_scoring), and where 06's scores for a
scope exist, each statement's hit count must equal their uncertainty_count. Reported
only: no word is removed from any measure. Writes lm.word_shares.path. Statements
marked unavailable in the registry are skipped and named once.
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

from nrbnlp.config import load_config
from nrbnlp.lm_scoring import load_dictionary, may_month_rule, word_hits
from nrbnlp.registry import read_registry, unavailable_line, unavailable_statements
from nrbnlp.scope import SCOPE_COLUMNS, SCOPES, in_scope, scoped


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, default=Path("config/config.yaml"))
    args = parser.parse_args()

    config = load_config(args.config)
    lm = config.values["lm"]
    chosen = [w.upper() for w in lm["word_shares"]["words"]]
    dictionary_path = config.path(lm["dictionary"])
    if not dictionary_path.is_file():
        print(f"missing {lm['dictionary']}: download the Master Dictionary", file=sys.stderr)
        return 1
    uncertainty = load_dictionary(dictionary_path, positive_years_only=lm["positive_years_only"])[
        "Uncertainty"
    ]
    outside = [w for w in chosen if w not in uncertainty]
    if outside:
        print(f"not in the Uncertainty list: {', '.join(outside)}", file=sys.stderr)
        return 1
    may_month = may_month_rule(lm)
    interim = config.path(config.values["paths"]["interim"])
    segments_name = config.values["segmentation"]["segments_name"]
    _, registry = read_registry(config.path(config.values["registry"]["path"]))
    unavailable = unavailable_statements(registry)

    rows, missing = [], []
    for entry in registry:
        if entry["doc_id"] in unavailable:
            continue
        path = interim / segments_name.format(doc_id=entry["doc_id"])
        if not path.is_file():
            missing.append(entry["doc_id"])
            continue
        segments = pd.read_parquet(path, columns=SCOPE_COLUMNS)
        for scope in SCOPES:
            hits = word_hits(
                segments.loc[in_scope(segments, scope), "text"], uncertainty, may_month
            )
            total = sum(hits.values())
            found = sum(hits[w] for w in chosen)
            rows.append(
                {
                    "doc_id": entry["doc_id"],
                    "fy_bs": entry["fy_bs"],
                    "scoring_scope": scope,
                    "uncertainty_hits": total,
                    **{w.lower(): hits[w] for w in chosen},
                    "chosen_hits": found,
                    "chosen_share": found / total if total else float("nan"),
                }
            )
    if not rows:
        print("no segmented documents", file=sys.stderr)
        return 1
    table = pd.DataFrame(rows)

    checked = []
    for scope in SCOPES:
        name = scoped(lm["path"], scope)
        if not config.path(name).is_file():
            continue
        scores = pd.read_csv(config.path(name)).set_index("doc_id")["uncertainty_count"]
        mine = table[table["scoring_scope"] == scope].set_index("doc_id")["uncertainty_hits"]
        differ = [d for d in mine.index if scores.get(d) != mine[d]]
        if differ:
            print(
                f"{name}: uncertainty_count differs for {', '.join(differ)}; rerun 06",
                file=sys.stderr,
            )
            return 1
        checked.append(name)

    out = config.path(lm["word_shares"]["path"])
    out.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(out, index=False, lineterminator="\n")
    print(f"config {config.digest()}; words {', '.join(chosen)}")
    print(table.to_string(index=False, float_format="{:.3f}".format))
    print(f"hit counts match {', '.join(checked) if checked else 'no LM score file'}")
    if unavailable:
        print(unavailable_line(unavailable))
    if missing:
        print(f"not segmented, left out: {', '.join(missing)}")
    print(f"wrote {lm['word_shares']['path']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

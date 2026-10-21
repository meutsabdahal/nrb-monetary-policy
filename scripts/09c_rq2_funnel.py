"""RQ2 funnel: how many segments reach each stage on the way to a scored stance hit.

For every statement with saved stance scores: all segments, prose segments, segments in
the configured scoring_scope (the body in the primary scope), those holding any
lexicon form, and those with a scored hit, with all terms and excluding rate terms
(nrbnlp.funnel). Writes one row per statement and a last row summing them to
stance.funnel (named for the scope when it is not the primary one), and prints the
totals with each stage's share of the stage before it.

Reads the saved segments and the saved stance scores only; reads no rate. Writes no
score: the hits are the frozen engine's in memory, and the run refuses unless the
lexicon is frozen, every saved score was made with it, and each statement's hawkish and
dovish segment counts and scope segments equal the saved scores.
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

from nrbnlp.config import load_config
from nrbnlp.funnel import (
    STAGES,
    TOTAL,
    document_funnel,
    mismatches,
    shares,
    stage_names,
    with_total,
)
from nrbnlp.registry import read_registry, unavailable_line, unavailable_statements
from nrbnlp.scope import SCOPE_COLUMNS, scope_of, scoped
from nrbnlp.stance import FreezeError, guard_held_out, load_lexicon


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, default=Path("config/config.yaml"))
    args = parser.parse_args()

    config = load_config(args.config)
    settings = config.values["stance"]
    scope = scope_of(config.values)
    lexicon = load_lexicon(config.path(settings["lexicon"]), settings)
    if not lexicon.entries or not lexicon.frozen:
        print(
            f"{settings['lexicon']} is not final: it needs terms and frozen: true", file=sys.stderr
        )
        return 1
    scores_name = scoped(settings["scores"], scope)
    if not config.path(scores_name).is_file():
        print(f"{scores_name} not found: run scripts/09_stance_oos.py first", file=sys.stderr)
        return 1
    scores = pd.read_csv(config.path(scores_name), dtype={"doc_id": str, "lexicon_sha256": str})
    other = sorted(scores.loc[scores["lexicon_sha256"] != lexicon.digest, "doc_id"])
    if other:
        print(f"scores made with a lexicon other than {lexicon.digest}: {', '.join(other)}",
              file=sys.stderr)  # fmt: skip
        return 1
    try:
        guard_held_out(scores["doc_id"], config.values["splits"], lexicon)
    except FreezeError as error:
        print(error, file=sys.stderr)
        return 1

    _, registry = read_registry(config.path(config.values["registry"]["path"]))
    unavailable = unavailable_statements(registry)
    if unavailable:
        print(unavailable_line(unavailable))
    scored = set(scores["doc_id"])
    order = [row["doc_id"] for row in sorted(registry, key=lambda r: r["fy_bs"] or "")
             if row["doc_id"] in scored]  # fmt: skip
    interim = config.path(config.values["paths"]["interim"])
    name = config.values["segmentation"]["segments_name"]
    paths = {doc_id: interim / name.format(doc_id=doc_id) for doc_id in order}
    missing = [doc_id for doc_id, path in paths.items() if not path.is_file()]
    if missing:
        print(f"segments not found: {', '.join(missing)}: run scripts/03_segment.py",
              file=sys.stderr)  # fmt: skip
        return 1

    rows = []
    for doc_id in order:
        segments = pd.read_parquet(paths[doc_id], columns=SCOPE_COLUMNS)
        rows.append({"doc_id": doc_id, **document_funnel(segments, scope, lexicon)})
    funnel = pd.DataFrame(rows)
    problems = mismatches(funnel, scores)
    if problems:
        print(f"the counts do not reproduce the saved scores ({len(problems)}):", file=sys.stderr)
        for problem in problems:
            print(f"  {problem}", file=sys.stderr)
        return 1

    fy = {row["doc_id"]: (row["fy_bs"], row["fy_gregorian"]) for row in registry}
    funnel.insert(1, "fy_bs", [fy[d][0] for d in funnel["doc_id"]])
    funnel.insert(2, "fy_gregorian", [fy[d][1] for d in funnel["doc_id"]])
    funnel.insert(3, "split", list(scores.set_index("doc_id").loc[funnel["doc_id"], "split"]))
    table = with_total(funnel[["doc_id", "fy_bs", "fy_gregorian", "split", *STAGES]])
    out_name = scoped(settings["funnel"], scope)
    out = config.path(out_name)
    out.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(out, index=False, lineterminator="\n")

    total = table[table["doc_id"] == TOTAL].iloc[0]
    share = shares(total)
    print(f"config {config.digest()}, lexicon {lexicon.digest} (frozen), scoring_scope {scope}")
    print(f"{len(funnel)} statements; counts reproduce the saved stance scores")
    for stage, label in stage_names(scope).items():
        part = "" if pd.isna(share[stage]) else f"  ({100 * share[stage]:.1f}% of previous)"
        print(f"  {label}: {int(total[stage])}{part}")
    print(f"wrote {out_name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

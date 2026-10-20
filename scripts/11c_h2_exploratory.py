"""Exploratory, not a test of H2: LM uncertainty over time and around each shock.

Conceived after the H2 result had been seen, and planned in
notes/experiments/2026-10-20_exploratory-uncertainty.md before this script first ran.
Two analyses of uncertainty_prop over the LM-scored statements of the configured
scoring_scope (nrbnlp.scope):

- the time trend: Spearman's rho with the fiscal year;
- each shock statement (periods.shock) minus the mean of the h2.exploratory.neighbours
  statements before it and as many after it, in fiscal-year order, other shock
  statements skipped.

Differences and rho only: no p-value is computed or reported. Refuses, as 11 does,
unless the shock lists are filled in, dated and confirmed. Writes the neighbour table and
a summary, named for the scope when it is not the primary one. Statements marked
unavailable in the registry are skipped and named once.
"""

import argparse
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

from nrbnlp.config import load_config
from nrbnlp.h2 import (
    TESTED,
    exploratory_markdown,
    neighbour_differences,
    shock_problems,
    time_trend,
)
from nrbnlp.registry import read_registry, unavailable_line, unavailable_statements
from nrbnlp.scope import scope_of, scoped


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, default=Path("config/config.yaml"))
    args = parser.parse_args()

    config = load_config(args.config)
    periods, settings = config.values["periods"], config.values["h2"]["exploratory"]
    scope = scope_of(config.values)
    names = {key: scoped(settings[key], scope) for key in ("table", "summary")}
    scores_name = scoped(config.values["lm"]["path"], scope)
    scores_path = config.path(scores_name)
    if not scores_path.is_file():
        print(f"{scores_name} not found: run scripts/06_score_lm.py first", file=sys.stderr)
        return 1
    _, registry = read_registry(config.path(config.values["registry"]["path"]))
    unavailable = unavailable_statements(registry)
    if unavailable:
        print(unavailable_line(unavailable))
    # Only the ids are read until the shock lists are known to be ready, as in 11.
    scored = pd.read_csv(scores_path, usecols=["doc_id"])["doc_id"]
    problems = shock_problems(periods, registry, scored)
    if problems:
        print(f"shock periods are not ready ({len(problems)}):", file=sys.stderr)
        for problem in problems:
            print(f"  {problem}", file=sys.stderr)
        return 1

    scores = pd.read_csv(scores_path, usecols=["doc_id", "fy_bs", TESTED], dtype={"fy_bs": str})
    shocks = {name: list(doc_ids) for name, doc_ids in periods["shock"].items()}
    k = int(settings["neighbours"])
    trend = time_trend(scores)
    table = neighbour_differences(scores, shocks, k)
    out = config.path(names["table"])
    out.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(out, index=False, lineterminator="\n")

    context = [
        f"Written {datetime.now().astimezone():%Y-%m-%d %H:%M %z} by "
        f"scripts/11c_h2_exploratory.py; config `{config.digest()}`.",
        f"Measure: {TESTED} from `{scores_name}`; scoring scope {scope}.",
        "Shock statements (periods.shock, listed by the user): "
        + "; ".join(f"{name} {', '.join(ids)}" for name, ids in shocks.items())
        + ".",
        f"Neighbours: {k} before and {k} after (h2.exploratory.neighbours); the fiscal year "
        "is the first Bikram Sambat year of fy_bs.",
    ]
    summary = config.path(names["summary"])
    summary.write_text(exploratory_markdown(trend, table, context), encoding="utf-8")

    print(f"config {config.digest()}, scoring_scope {scope}")
    print(f"time trend: Spearman's rho {trend[1]:.3f} over {trend[0]} statements (exploratory)")
    print(table.to_string(index=False, float_format="{:.5f}".format))
    print(f"wrote {', '.join(names.values())}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

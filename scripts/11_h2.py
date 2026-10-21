"""H2: LM uncertainty in shock against stable statements.

Shock statements come from config (periods.shock), listed by the user; every other
LM-scored statement is stable. H2 tests uncertainty_prop only: both groups' means,
Cohen's d with a seeded percentile bootstrap interval, and d without each statement in
turn, for all shocks together and for each shock alone against stable. Modal
confidence takes the role in h2.modal_confidence: descriptive gives its group means
and SDs only (decision 8). Plots uncertainty over fiscal years with shock statements
marked.

Refuses before reading any LM measure unless every shock list is filled in, each
listed statement has a release date in the registry and LM scores, and the user has
set periods.confirmed to true. Statements marked unavailable in the registry are
skipped and named once. Reads the LM scores of the configured scoring_scope
(nrbnlp.scope) and writes its outputs named for the scope when it is not the primary
one.
"""

import argparse
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

from nrbnlp import plotstyle as ps
from nrbnlp.config import load_config
from nrbnlp.h2 import (
    MEASURES,
    comparisons,
    measure_roles,
    plot_uncertainty,
    shock_problems,
    summary_markdown,
)
from nrbnlp.registry import read_registry, unavailable_line, unavailable_statements
from nrbnlp.scope import scope_of, scoped


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, default=Path("config/config.yaml"))
    args = parser.parse_args()

    config = load_config(args.config)
    periods, settings = config.values["periods"], config.values["h2"]
    scope = scope_of(config.values)
    roles = measure_roles(settings)
    names = {
        key: scoped(settings[key], scope)
        for key in ("effects", "leave_one_out", "summary", "figure")
    }
    scores_name = scoped(config.values["lm"]["path"], scope)
    scores_path = config.path(scores_name)
    if not scores_path.is_file():
        print(f"{scores_name} not found: run scripts/06_score_lm.py first", file=sys.stderr)
        return 1
    _, registry = read_registry(config.path(config.values["registry"]["path"]))
    unavailable = unavailable_statements(registry)
    if unavailable:
        print(unavailable_line(unavailable))
    # Only the ids are read until the shock lists are known to be ready.
    scored = pd.read_csv(scores_path, usecols=["doc_id"])["doc_id"]
    problems = shock_problems(periods, registry, scored)
    if problems:
        print(f"shock periods are not ready ({len(problems)}):", file=sys.stderr)
        for problem in problems:
            print(f"  {problem}", file=sys.stderr)
        return 1

    scores = pd.read_csv(scores_path, usecols=["doc_id", "fy_bs", *MEASURES], dtype={"fy_bs": str})
    shocks = {name: list(doc_ids) for name, doc_ids in periods["shock"].items()}
    effects, loo = comparisons(scores, shocks, settings, roles)
    for key, frame in (("effects", effects), ("leave_one_out", loo)):
        out = config.path(names[key])
        out.parent.mkdir(parents=True, exist_ok=True)
        frame.to_csv(out, index=False, lineterminator="\n")
    plot_uncertainty(ps.calendar(registry), scores, shocks, config.path(names["figure"]), scope)

    unscored = sorted(
        set(row["doc_id"] for row in registry) - set(scores["doc_id"]) - set(unavailable)
    )
    context = [
        f"Written {datetime.now().astimezone():%Y-%m-%d %H:%M %z} by scripts/11_h2.py; "
        f"config `{config.digest()}`.",
        "Shock statements (periods.shock, listed by the user): "
        + "; ".join(f"{name} {', '.join(ids)}" for name, ids in shocks.items())
        + ". Every other LM-scored statement is stable.",
        f"Not LM-scored, left out: {', '.join(unscored) or 'none'}"
        + (f"; {unavailable_line(unavailable)}." if unavailable else "."),
        f"Bootstrap: {settings['bootstrap_draws']} draws, seed {settings['bootstrap_seed']}, "
        f"{settings['interval']:.0%} percentile interval.",
        f"Scoring scope: {scope} (nrbnlp.scope; scoring_scope in config).",
        "Measure roles (h2.modal_confidence): "
        + "; ".join(f"{measure} {role}" for measure, role in roles.items())
        + ".",
    ]
    summary = config.path(names["summary"])
    summary.write_text(summary_markdown(effects, context, names["figure"]), encoding="utf-8")

    print(f"config {config.digest()}, scoring_scope {scope}")
    shown = ["measure", "role", "comparison", "n_shock", "n_stable", "mean_shock",
             "mean_stable", "cohens_d", "ci_low", "ci_high"]  # fmt: skip
    print(effects[shown].to_string(index=False, float_format="{:.3f}".format))
    print(f"wrote {', '.join(names.values())}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

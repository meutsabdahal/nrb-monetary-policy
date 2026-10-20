"""H2's declared variant: LM uncertainty without the risk family, shock against stable.

The fifth amendment of notes/experiments/2026-10-18_decisions-before-freeze.md declared
it before any H2 result: uncertainty_prop without RISK, RISKS and RISKY
(sensitivity.risk_family), run next to the H2 primary result in step 8.12. It runs only
while sensitivity.variants lists uncertainty_excluding_risk.

Each LM-scored statement's uncertainty words are counted again from its prose segments
in the configured scoring_scope (nrbnlp.scope), as scripts/06_score_lm.py counts them,
and the run refuses unless the count reproduces lm.path's uncertainty_count and
total_words. The variant is the uncertainty words outside the family over all words. The
shock lists and their checks, the bootstrap and leave-one-out are those of
scripts/11_h2.py (nrbnlp.h2). Writes the per-statement values, the effects, leave-one-out
d and a summary, named for the scope when it is not the primary one; the H2 primary
outputs are never touched. Statements marked unavailable in the registry are skipped and
named once.
"""

import argparse
import hashlib
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

from nrbnlp.config import load_config
from nrbnlp.h2 import (
    TESTED,
    VARIANT,
    VARIANT_NAME,
    comparisons,
    shock_problems,
    variant_markdown,
    without_words,
)
from nrbnlp.lm_scoring import load_dictionary, may_month_rule
from nrbnlp.registry import read_registry, unavailable_line, unavailable_statements
from nrbnlp.scope import SCOPE_COLUMNS, in_scope, scope_of, scoped

# The LM figures the recount must reproduce.
CHECKED = ("total_words", "uncertainty_count")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, default=Path("config/config.yaml"))
    args = parser.parse_args()

    config = load_config(args.config)
    values = config.values
    periods, h2, settings, lm = values["periods"], values["h2"], values["sensitivity"], values["lm"]
    if VARIANT_NAME not in settings["variants"]:
        print(f"sensitivity.variants does not list {VARIANT_NAME}: nothing to run")
        return 0
    scope = scope_of(values)
    names = {key: scoped(path, scope) for key, path in settings["risk_variant"].items()}
    scores_name = scoped(lm["path"], scope)
    scores_path = config.path(scores_name)
    if not scores_path.is_file():
        print(f"{scores_name} not found: run scripts/06_score_lm.py first", file=sys.stderr)
        return 1
    dictionary_path = config.path(lm["dictionary"])
    if not dictionary_path.is_file():
        print(f"missing {lm['dictionary']}: download it separately", file=sys.stderr)
        return 1
    _, registry = read_registry(config.path(values["registry"]["path"]))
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

    uncertainty = load_dictionary(
        dictionary_path, ("Uncertainty",), positive_years_only=lm["positive_years_only"]
    )["Uncertainty"]
    family = [word.upper() for word in settings["risk_family"]]
    outside = [word for word in family if word not in uncertainty]
    if outside:
        print(
            f"sensitivity.risk_family holds words outside the Uncertainty list: "
            f"{', '.join(outside)}",
            file=sys.stderr,
        )
        return 1
    rule = may_month_rule(lm)
    saved = pd.read_csv(
        scores_path, usecols=["doc_id", "fy_bs", *CHECKED, TESTED], dtype={"fy_bs": str}
    )
    interim = config.path(values["paths"]["interim"])
    segments_name = values["segmentation"]["segments_name"]
    rows = []
    for doc_id in saved["doc_id"]:
        path = interim / segments_name.format(doc_id=doc_id)
        frame = pd.read_parquet(path, columns=SCOPE_COLUMNS)
        texts = frame.loc[in_scope(frame, scope), "text"]
        rows.append({"doc_id": doc_id, **without_words(texts, uncertainty, family, rule)})
    merged = saved.merge(pd.DataFrame(rows), on="doc_id", suffixes=("", "_recounted"))
    differ = [c for c in CHECKED if not (merged[c] == merged[f"{c}_recounted"]).all()]
    if differ:
        print(
            f"recounting does not reproduce {scores_name} ({', '.join(differ)}): rerun 06",
            file=sys.stderr,
        )
        return 1
    table = merged[["doc_id", "fy_bs", *CHECKED, "risk_family_count", TESTED, VARIANT]]

    shocks = {name: list(doc_ids) for name, doc_ids in periods["shock"].items()}
    effects, loo = comparisons(table, shocks, h2, {VARIANT: "variant"}, measures=(VARIANT,))
    for key, frame in (("scores", table), ("effects", effects), ("leave_one_out", loo)):
        out = config.path(names[key])
        out.parent.mkdir(parents=True, exist_ok=True)
        frame.to_csv(out, index=False, lineterminator="\n")

    share = table["risk_family_count"].sum() / table["uncertainty_count"].sum()
    digest = hashlib.sha256(dictionary_path.read_bytes()).hexdigest()[:12]
    context = [
        f"Written {datetime.now().astimezone():%Y-%m-%d %H:%M %z} by "
        f"scripts/11b_h2_excluding_risk.py; config `{config.digest()}`, dictionary sha256 "
        f"`{digest}`.",
        f"Variant {VARIANT_NAME}: {TESTED} without {', '.join(family)} "
        f"(sensitivity.risk_family). They are {table['risk_family_count'].sum()} of the "
        f"{table['uncertainty_count'].sum()} uncertainty words ({share:.3f}); per statement "
        f"in `{names['scores']}`.",
        "Recounted from the segments; the recount reproduces "
        f"{', '.join(CHECKED)} of `{scores_name}` for all {len(table)} statements.",
        "Shock statements (periods.shock, listed by the user): "
        + "; ".join(f"{name} {', '.join(ids)}" for name, ids in shocks.items())
        + ". Every other LM-scored statement is stable.",
        f"Bootstrap: {h2['bootstrap_draws']} draws, seed {h2['bootstrap_seed']}, "
        f"{h2['interval']:.0%} percentile interval, as for the H2 primary result "
        f"(`{scoped(h2['summary'], scope)}`).",
        f"Scoring scope: {scope} (nrbnlp.scope; scoring_scope in config).",
    ]
    summary = config.path(names["summary"])
    summary.write_text(variant_markdown(effects, context), encoding="utf-8")

    print(f"config {config.digest()}, scoring_scope {scope}, dictionary {digest}")
    print(context[1])
    shown = ["comparison", "n_shock", "n_stable", "mean_shock", "mean_stable", "cohens_d",
             "ci_low", "ci_high", "loo_d_min", "loo_d_max"]  # fmt: skip
    print(effects[shown].to_string(index=False, float_format="{:.4f}".format))
    print(f"wrote {', '.join(names.values())}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

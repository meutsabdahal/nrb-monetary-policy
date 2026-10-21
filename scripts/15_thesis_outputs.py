"""Build the final thesis figures and tables from the outputs of the earlier scripts.

Figures, as PNG at 300 dpi in thesis.figures_dir, all in the thesis style
(nrbnlp.plotstyle): stance and the policy rate over time, each intensity against the
policy rate, LM uncertainty over time with shock statements marked, inter-method
agreement, the robustness of the H1 correlations to the lexicon, and the RQ2 funnel of
segments up to a scored stance hit. Each stance figure shows both stance versions
(S12), all terms and excluding rate terms. Tables, as CSV and LaTeX in
thesis.tables_dir: the corpus, step 4.1 (stance against the policy rate), H1 primary
and exploratory, H2, agreement,
robustness, and the translation check when it has run (it is optional). Every stance
table holds both versions, labelled by a version column.

Nothing is scored or fitted here. All or nothing: unless every required input exists
and is consistent (stance scores from the frozen lexicon, registry rate facts, confirmed
shock periods, and each script's report), the script lists what is missing and writes
nothing. Statements marked unavailable in the registry are skipped and named once.
Reads the outputs of the configured scoring_scope (nrbnlp.scope) and writes the figures
and tables to folders named for the scope when it is not the primary one.
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

from nrbnlp import plotstyle as ps
from nrbnlp.agreement import plot_agreement
from nrbnlp.config import load_config
from nrbnlp.funnel import TOTAL, plot_funnel
from nrbnlp.h1 import plot_scatter, plot_timeline, registry_facts
from nrbnlp.h2 import plot_uncertainty, shock_problems
from nrbnlp.registry import read_registry, unavailable_line, unavailable_statements
from nrbnlp.scope import scope_of, scoped
from nrbnlp.stance import VERSIONS, load_lexicon
from nrbnlp.stance_oos import MEASURES
from nrbnlp.thesis_outputs import (
    plot_robustness,
    read_report,
    robustness_table,
    save_figure,
    selected,
    write_table,
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, default=Path("config/config.yaml"))
    args = parser.parse_args()

    config = load_config(args.config)
    v = config.values
    settings = v["thesis"]
    scope = scope_of(v)
    reports = {
        "stance scores": v["stance"]["scores"],
        "step 4.1 report": v["stance"]["oos_report"],
        "H1 associations": v["h1"]["associations"],
        "H1 direction means": v["h1"]["direction_means"],
        "LM scores": v["lm"]["path"],
        "H2 effects": v["h2"]["effects"],
        "agreement correlations": v["agreement"]["correlations"],
        "agreement documents": v["agreement"]["documents"],
        "sensitivity table": v["sensitivity"]["table"],
        "RQ2 funnel": v["stance"]["funnel"],
    }
    reports = {name: scoped(path, scope) for name, path in reports.items()}
    missing = [
        f"{name}: {path} not found"
        for name, path in reports.items()
        if not config.path(path).is_file()
    ]
    lexicon = load_lexicon(config.path(v["stance"]["lexicon"]), v["stance"])
    if not lexicon.frozen:
        missing.append(f"{v['stance']['lexicon']} is not frozen")
    if missing:
        print(f"thesis outputs need every input first ({len(missing)} missing):", file=sys.stderr)
        for line in missing:
            print(f"  {line}", file=sys.stderr)
        return 1

    load = {name: read_report(config.path(path)) for name, path in reports.items()}
    problems = []
    stance = load["stance scores"]
    if (stance["lexicon_sha256"].astype(str) != lexicon.digest).any():
        problems.append(f"stance scores were made with a lexicon other than {lexicon.digest}")
    _, registry = read_registry(config.path(v["registry"]["path"]))
    unavailable = unavailable_statements(registry)
    if unavailable:
        print(unavailable_line(unavailable))
    facts, fact_problems = registry_facts(registry, list(stance["doc_id"]))
    problems += fact_problems
    problems += shock_problems(v["periods"], registry, load["LM scores"]["doc_id"])
    if problems:
        print(f"thesis outputs need consistent inputs ({len(problems)} problems):", file=sys.stderr)
        for line in problems:
            print(f"  {line}", file=sys.stderr)
        return 1

    figures = config.path(scoped(settings["figures_dir"], scope))
    tables = config.path(scoped(settings["tables_dir"], scope))
    names, written = settings["figures"], []
    documents = stance[["doc_id", "split", *MEASURES]].merge(facts, on="doc_id", validate="1:1")
    calendar = ps.calendar(registry)
    gregorian = ps.gregorian(registry)
    # Both stance versions (S12) in one figure each.
    written += save_figure(
        lambda path: plot_timeline(facts, documents, gregorian, path),
        names["stance_rate"],
        figures,
    )
    written += save_figure(
        lambda path: plot_scatter(documents, load["H1 associations"], gregorian, path),
        names["h1_scatter"],
        figures,
    )
    shocks = {name: list(ids) for name, ids in v["periods"]["shock"].items()}
    lm = load["LM scores"].astype({"fy_bs": str})
    written += save_figure(
        lambda path: plot_uncertainty(calendar, lm, shocks, path, scope),
        names["uncertainty"],
        figures,
    )
    written += save_figure(
        lambda path: plot_agreement(
            load["agreement documents"], load["agreement correlations"], calendar, path
        ),
        names["agreement"],
        figures,
    )
    top_drops = v["sensitivity"]["top_drops"]
    written += save_figure(
        lambda path: plot_robustness(load["sensitivity table"], top_drops, path),
        names["robustness"],
        figures,
    )
    funnel = load["RQ2 funnel"]
    total = funnel[funnel["doc_id"] == TOTAL].iloc[0]
    written += save_figure(
        lambda path: plot_funnel(total, int((funnel["doc_id"] != TOTAL).sum()), scope, path),
        names["funnel"],
        figures,
    )
    # The robustness table holds both versions, labelled.
    robustness = {
        version: robustness_table(load["sensitivity table"], top_drops, version)
        for version in VERSIONS
    }
    robustness_both = pd.concat(
        [frame.assign(version=version) for version, frame in robustness.items()],
        ignore_index=True,
    )
    robustness_both = robustness_both[
        ["version", *(c for c in robustness_both.columns if c != "version")]
    ]

    t = settings["tables"]
    corpus = (
        stance[["doc_id", "split", "prose_segments"]]
        .merge(lm[["doc_id", "fy_bs", "fy_gregorian", "total_words"]], on="doc_id")
        .merge(facts[["doc_id", "rate_type", "policy_rate"]], on="doc_id")
        .sort_values("fy_bs")
    )
    corpus = corpus[["doc_id", "fy_bs", "fy_gregorian", "split", "prose_segments",
                     "total_words", "rate_type", "policy_rate"]]  # fmt: skip
    oos = load["step 4.1 report"]
    fits = oos.drop_duplicates(["design", "rate_group", "measure"]).loc[
        lambda f: f["design"] != "loo"
    ]
    h1 = load["H1 associations"]
    h1_columns = ["group", "pooled_rate_types", "measure", "version", "secondary", "n",
                  "spearman_rho",
                  "spearman_p_diagnostic", "pearson_r", "pearson_p_diagnostic",
                  "loo_spearman_min", "loo_spearman_max", "spearman_sign_flipped_by"]  # fmt: skip
    built = [
        (corpus, t["corpus"], "Statements analysed"),
        (
            selected(
                fits,
                [
                    "design",
                    "rate_group",
                    "pooled_rate_types",
                    "measure",
                    "version",
                    "fit_n",
                    "fit_slope",
                    "fit_spearman_rho",
                    "fit_spearman_p_diagnostic",
                    "fit_residual_sd",
                    "fit_note",
                ],
            ),  # fmt: skip
            t["stance_oos"],
            "Stance against the policy rate: development and all-document fits "
            "(p-values diagnostic)",
        ),
        (
            selected(h1[h1["target"] == "policy_rate"], h1_columns),
            t["h1_primary"],
            "H1 primary: stance and the policy rate level (p-values diagnostic)",
        ),
        (
            selected(h1[h1["target"] == "next_rate_change_bp"], h1_columns),
            t["h1_exploratory"],
            "Exploratory, not a test of H1: stance and the next rate change (p-values diagnostic)",
        ),
        (
            load["H1 direction means"].drop(columns=["analysis"], errors="ignore"),
            t["h1_direction_means"],
            "Exploratory, not a test of H1: mean stance by rate decision",
        ),
        (
            selected(
                load["H2 effects"],
                [
                    "measure",
                    "role",
                    "comparison",
                    "n_shock",
                    "n_stable",
                    "mean_shock",
                    "mean_stable",
                    "cohens_d",
                    "ci_low",
                    "ci_high",
                    "loo_d_min",
                    "loo_d_max",
                    "loo_sign_flipped_by",
                ],
            ),  # fmt: skip
            t["h2"],
            "H2: shock against stable statements; Cohen's d and bootstrap interval for a "
            "tested measure, means and SDs only for a descriptive one (role column)",
        ),
        (
            load["agreement correlations"],
            t["agreement"],
            "Agreement between instruments; no instrument is ground truth (p-values diagnostic)",
        ),
        (
            robustness_both,
            t["robustness"],
            "Sensitivity of the H1 primary result to the lexicon, in both stance versions",
        ),
    ]
    mt_path = config.path(scoped(v["mt"]["report"], scope))
    if mt_path.is_file():
        built.append(
            (
                read_report(mt_path),
                t["mt_check"],
                "Translation check, an optional robustness check (p-values diagnostic)",
            )
        )
    for frame, stem, caption in built:
        written += write_table(frame, stem, caption, tables)

    print(f"config {config.digest()}, lexicon {lexicon.digest} (frozen), scoring_scope {scope}")
    if not mt_path.is_file():
        print(f"no translation check ({mt_path.name}); its table is left out")
    for path in written:
        print(f"wrote {path.relative_to(config.root)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

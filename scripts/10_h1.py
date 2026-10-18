"""H1: stance measures against the policy rate level, with exploratory relations.

Primary (H1): Spearman and Pearson correlations of hawkish intensity, dovish
intensity and net stance (secondary) with the policy rate of the same statement, over
all documents and within each rate_type era. Exploratory, never a test of H1: the
correlation with the next statement's rate_change_bp, and mean stance for hike, cut
and hold statements. Every correlation is recomputed leaving out each document, and a
document whose removal reverses its sign is named. Every p-value is diagnostic. Plots
the policy rate and stance over time on one figure with each rate_type change marked.
Every stance measure is reported with all terms and excluding rate terms (S12), each
version labelled, with one figure per version. Reads and writes the outputs of the
configured scoring_scope (nrbnlp.scope), named for the scope when it is not the primary
one.

Reads the stance scores that scripts/09_stance_oos.py wrote once with the frozen
lexicon; scores nothing itself. Refuses unless the lexicon is frozen and every score
was made with it, and, only then, unless the registry's rate facts are filled in.
Statements marked unavailable in the registry are skipped and named once.
"""

import argparse
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

from nrbnlp.config import load_config
from nrbnlp.h1 import (
    associations,
    direction_means,
    figure_path,
    plot_timeline,
    rate_type_changes,
    registry_facts,
    summary_markdown,
)
from nrbnlp.registry import read_registry, unavailable_line, unavailable_statements
from nrbnlp.scope import scope_of, scoped
from nrbnlp.stance import VERSIONS, load_lexicon
from nrbnlp.stance_oos import MEASURES


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, default=Path("config/config.yaml"))
    args = parser.parse_args()

    config = load_config(args.config)
    stance, settings = config.values["stance"], config.values["h1"]
    scope = scope_of(config.values)
    lexicon = load_lexicon(config.path(stance["lexicon"]), stance)

    # Nothing about rates is read until the scores are known to come from the final lexicon.
    if not lexicon.entries or not lexicon.frozen:
        print(f"{stance['lexicon']} is not final: it needs terms and frozen: true", file=sys.stderr)
        return 1
    scores_name = scoped(stance["scores"], scope)
    scores_path = config.path(scores_name)
    if not scores_path.is_file():
        print(f"{scores_name} not found: run scripts/09_stance_oos.py first", file=sys.stderr)
        return 1
    scores = pd.read_csv(scores_path, dtype={"doc_id": str, "lexicon_sha256": str})
    other = sorted(scores.loc[scores["lexicon_sha256"] != lexicon.digest, "doc_id"])
    if other:
        print(
            f"scores made with a lexicon other than {lexicon.digest}: {', '.join(other)}",
            file=sys.stderr,
        )
        return 1

    _, registry = read_registry(config.path(config.values["registry"]["path"]))
    unavailable = unavailable_statements(registry)
    if unavailable:
        print(unavailable_line(unavailable))
    facts, problems = registry_facts(registry, list(scores["doc_id"]))
    if problems:
        print(f"registry rate facts are not ready ({len(problems)}):", file=sys.stderr)
        for problem in problems:
            print(f"  {problem}", file=sys.stderr)
        return 1

    documents = scores[["doc_id", "split", *MEASURES]].merge(facts, on="doc_id", validate="1:1")
    documents = documents.sort_values("fy_bs").reset_index(drop=True)
    table, loo = associations(documents)
    means = direction_means(documents)

    outputs = {
        "associations": table,
        "leave_one_out": loo,
        "direction_means": means,
    }
    names = {key: scoped(settings[key], scope) for key in (*outputs, "summary", "figure")}
    for key, frame in outputs.items():
        out = config.path(names[key])
        out.parent.mkdir(parents=True, exist_ok=True)
        frame.to_csv(out, index=False, lineterminator="\n")
    figures = [figure_path(names["figure"], version) for version in VERSIONS]
    for version, figure in zip(VERSIONS, figures, strict=True):
        plot_timeline(facts, documents, config.path(figure), version)

    changes = rate_type_changes(facts)
    missing = [
        doc_id
        for doc_id in facts["doc_id"]
        if doc_id not in set(documents["doc_id"]) and doc_id not in unavailable
    ]
    context = [
        f"Written {datetime.now().astimezone():%Y-%m-%d %H:%M %z} by scripts/10_h1.py; "
        f"config `{config.digest()}`, lexicon sha256 `{lexicon.digest}` (frozen).",
        f"{len(documents)} scored documents; not scored: {', '.join(missing) or 'none'}"
        + (f"; {unavailable_line(unavailable)}." if unavailable else "."),
        "Rate_type changes: "
        + (", ".join(f"{old} to {new} between {a} and {b}" for a, b, old, new in changes) or "none")
        + ".",
        "Next rate change: the rate_change_bp of the following fiscal year's statement, "
        "read from the registry; flagged when it crosses a rate_type change.",
        "Every measure is reported in two versions (S12): all terms, and excluding rate "
        "terms (names ending in _excluding_rate_terms), scored again without the rate_term "
        f"entries ({', '.join(e.term for e in lexicon.entries if e.rate_term) or 'none'}).",
        f"Scoring scope: {scope} (nrbnlp.scope; scoring_scope in config).",
        f"Figures: {', '.join(figures)}.",
    ]
    summary = config.path(names["summary"])
    summary.write_text(summary_markdown(table, means, context, names["figure"]), encoding="utf-8")

    primary = table[table["target"] == "policy_rate"]
    print(f"config {config.digest()}, lexicon {lexicon.digest} (frozen), scoring_scope {scope}")
    print(
        primary[["group", "measure", "n", "spearman_rho", "spearman_sign_flipped_by"]].to_string(
            index=False, float_format="{:.3f}".format
        )
    )
    print("wrote " + ", ".join([*(names[key] for key in (*outputs, "summary")), *figures]))
    return 0


if __name__ == "__main__":
    sys.exit(main())

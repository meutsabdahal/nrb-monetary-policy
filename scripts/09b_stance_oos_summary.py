"""Rewrite the stance summary from the saved table, scoring nothing.

Reads stance.oos_report and stance.scores, as scripts/09_stance_oos.py wrote them, and
writes stance.oos_summary again, so that a change to the summary alone needs no second
scoring of the held-out documents. Refuses unless the lexicon is frozen and every saved
score was made with it, in the configured scoring_scope, for the documents the table
holds. The scores and the table are only read; of the registry, only the status columns.
"""

import argparse
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

from nrbnlp.config import load_config
from nrbnlp.registry import read_unavailable, unavailable_line
from nrbnlp.scope import scope_of, scoped
from nrbnlp.stance import load_lexicon
from nrbnlp.stance_oos import read_oos_table, summary_context, summary_markdown


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, default=Path("config/config.yaml"))
    args = parser.parse_args()

    config = load_config(args.config)
    settings, splits = config.values["stance"], config.values["splits"]
    lexicon = load_lexicon(config.path(settings["lexicon"]), settings)
    if not lexicon.frozen:
        print(f"{settings['lexicon']} is not frozen: no summary to rewrite", file=sys.stderr)
        return 1

    scope = scope_of(config.values)
    outputs = {key: scoped(settings[key], scope) for key in ("scores", "oos_report", "oos_summary")}
    for key in ("scores", "oos_report"):
        if not config.path(outputs[key]).is_file():
            print(f"{outputs[key]} not found: run scripts/09_stance_oos.py first", file=sys.stderr)
            return 1
    scores = pd.read_csv(
        config.path(outputs["scores"]),
        usecols=["doc_id", "scoring_scope", "lexicon_sha256"],
        dtype=str,
    )
    table = read_oos_table(config.path(outputs["oos_report"]))
    problems = []
    if set(scores["lexicon_sha256"]) != {lexicon.digest}:
        made = ", ".join(sorted(set(scores["lexicon_sha256"])))
        problems.append(f"the scores were made with lexicon {made}, not {lexicon.digest}")
    if set(scores["scoring_scope"]) != {scope}:
        made = ", ".join(sorted(set(scores["scoring_scope"])))
        problems.append(f"the scores are in scoring_scope {made}, not {scope}")
    if set(table["doc_id"]) != set(scores["doc_id"]):
        problems.append(f"{outputs['oos_report']} and {outputs['scores']} hold other documents")
    if problems:
        print("the saved outputs do not belong together, nothing written:", file=sys.stderr)
        for problem in problems:
            print(f"  {problem}", file=sys.stderr)
        return 1

    doc_ids = [*splits["lexicon_dev"], *splits["lexicon_test"]]
    unavailable = read_unavailable(config.path(config.values["registry"]["path"]), doc_ids)
    scored = set(scores["doc_id"])
    missing = sorted(d for d in doc_ids if d not in unavailable and d not in scored)
    context = summary_context(
        table,
        f"Rewritten {datetime.now().astimezone():%Y-%m-%d %H:%M %z} by "
        f"scripts/09b_stance_oos_summary.py from {outputs['oos_report']}, as "
        f"scripts/09_stance_oos.py wrote it; nothing was scored again. Config "
        f"`{config.digest()}`, lexicon sha256 `{lexicon.digest}` (frozen).",
        scope,
        [entry.term for entry in lexicon.entries if entry.rate_term],
        unavailable_line(unavailable) if unavailable else "",
        missing,
    )
    config.path(outputs["oos_summary"]).write_text(
        summary_markdown(table, context), encoding="utf-8"
    )
    print(f"config {config.digest()}, lexicon {lexicon.digest} (frozen), scoring_scope {scope}")
    print(context[1])
    print(f"wrote {outputs['oos_summary']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

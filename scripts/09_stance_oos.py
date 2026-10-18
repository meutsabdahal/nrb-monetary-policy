"""Score every document's stance and relate each measure to the policy rate.

Fits hawkish intensity, dovish intensity and net stance (secondary), each with all
terms and excluding rate terms (S12), against policy_rate on lexicon_dev only, with
Spearman's rho and a linear fit, and predicts every lexicon_test document, with
residuals in development residual standard deviations. Also fits all documents
together and leave-one-out, within each rate_type and, flagged, across them. Every
p-value is diagnostic. Writes the scores to stance.scores, the table to
stance.oos_report and a summary to stance.oos_summary.

Refuses before any rate is read or any document is scored unless the lexicon has terms
and is frozen (G3), and refuses to replace held-out scores made with another lexicon.
Rates come only from the registry; a blank or invalid cell stops the run. Statements
marked unavailable in the registry are skipped and named once.

Documents are scored on the prose segments in the configured scoring_scope
(nrbnlp.scope). The primary scope is the body. A run in the document scope is the step
4.2 check: its outputs are named for the scope, and it refuses unless the primary scores
exist and were made with this lexicon, so the held-out statements' one primary scoring
always comes first.
"""

import argparse
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

from nrbnlp.config import load_config
from nrbnlp.registry import read_registry, unavailable_line, unavailable_statements
from nrbnlp.scope import PRIMARY_SCOPE, SCOPE_COLUMNS, in_scope, scope_of, scoped
from nrbnlp.stance import (
    FreezeError,
    document_scores,
    guard_held_out,
    guard_replacement,
    load_lexicon,
)
from nrbnlp.stance_oos import MEASURES, oos_table, rate_table, summary_markdown


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, default=Path("config/config.yaml"))
    args = parser.parse_args()

    config = load_config(args.config)
    settings, splits = config.values["stance"], config.values["splits"]
    lexicon = load_lexicon(config.path(settings["lexicon"]), settings)
    split_of = {doc_id: name for name in ("lexicon_dev", "lexicon_test") for doc_id in splits[name]}

    # Nothing about rates is read until the lexicon is final.
    if not lexicon.entries:
        print(f"{settings['lexicon']} has no terms: derive and freeze it first", file=sys.stderr)
        return 1
    try:
        guard_held_out(split_of, splits, lexicon)
    except FreezeError as error:
        print(f"{error}: set frozen: true only when the lexicon is final", file=sys.stderr)
        return 1

    interim = config.path(config.values["paths"]["interim"])
    segments_name = config.values["segmentation"]["segments_name"]
    _, registry = read_registry(config.path(config.values["registry"]["path"]))
    unavailable = unavailable_statements(row for row in registry if row["doc_id"] in split_of)
    order = [
        row["doc_id"]
        for row in registry
        if row["doc_id"] in split_of and row["doc_id"] not in unavailable
    ]
    if unavailable:
        print(unavailable_line(unavailable))
    paths = {doc_id: interim / segments_name.format(doc_id=doc_id) for doc_id in order}
    segmented = [doc_id for doc_id in order if paths[doc_id].is_file()]
    missing = [doc_id for doc_id in order if doc_id not in segmented]

    rates, problems = rate_table(registry, segmented)
    if problems:
        print(f"registry rates are not ready, nothing scored ({len(problems)}):", file=sys.stderr)
        for problem in problems:
            print(f"  {problem}", file=sys.stderr)
        return 1

    scope = scope_of(config.values)
    if scope != PRIMARY_SCOPE:
        primary = config.path(settings["scores"])
        made = (
            set(pd.read_csv(primary, usecols=["lexicon_sha256"], dtype=str)["lexicon_sha256"])
            if primary.is_file()
            else set()
        )
        if made != {lexicon.digest}:
            print(
                f"scoring_scope {scope} is the step 4.2 check: score the {PRIMARY_SCOPE} "
                f"first, with this lexicon ({settings['scores']})",
                file=sys.stderr,
            )
            return 1
    outputs = {key: scoped(settings[key], scope) for key in ("scores", "oos_report", "oos_summary")}
    scores_path = config.path(outputs["scores"])
    if scores_path.is_file():
        saved = pd.read_csv(scores_path, usecols=["doc_id", "lexicon_sha256"], dtype=str)
        try:
            guard_replacement(
                zip(saved["doc_id"], saved["lexicon_sha256"], strict=True), splits, lexicon
            )
        except FreezeError as error:
            print(error, file=sys.stderr)
            return 1

    fy = {row["doc_id"]: (row["fy_bs"], row["fy_gregorian"]) for row in registry}
    scores = []
    for doc_id in segmented:
        segments = pd.read_parquet(paths[doc_id], columns=SCOPE_COLUMNS)
        chosen = in_scope(segments, scope)
        row = document_scores(zip(segments["text"], chosen, strict=True), lexicon)
        fy_bs, fy_gregorian = fy[doc_id]
        scores.append(
            {
                "doc_id": doc_id,
                "fy_bs": fy_bs,
                "fy_gregorian": fy_gregorian,
                "split": split_of[doc_id],
                "scoring_scope": scope,
                **row,
            }
        )
    scores = pd.DataFrame(scores)
    scores_path.parent.mkdir(parents=True, exist_ok=True)
    scores.to_csv(scores_path, index=False, lineterminator="\n")

    documents = scores[["doc_id", "split", *MEASURES]].merge(rates, on="doc_id", validate="1:1")
    table = oos_table(documents)
    report = config.path(outputs["oos_report"])
    report.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(report, index=False, lineterminator="\n")

    counts = documents.groupby(["split", "rate_type"]).size()
    context = [
        f"Written {datetime.now().astimezone():%Y-%m-%d %H:%M %z} by scripts/09_stance_oos.py; "
        f"config `{config.digest()}`, lexicon sha256 `{lexicon.digest}` (frozen).",
        "Documents: "
        + ", ".join(f"{split} {rate_type} {n}" for (split, rate_type), n in counts.items())
        + (f"; {unavailable_line(unavailable)}" if unavailable else "")
        + (f". Not segmented, left out: {', '.join(missing)}." if missing else "."),
        "Each measure is fitted against policy_rate; residuals are observed minus "
        "predicted measure, in residual SDs of the fit that predicted them.",
        f"Scoring scope: {scope} (nrbnlp.scope; scoring_scope in config).",
        "Every measure is reported in two versions (S12): all terms, and excluding rate "
        "terms (names ending in _excluding_rate_terms), scored again without the rate_term "
        f"entries ({', '.join(e.term for e in lexicon.entries if e.rate_term) or 'none'}).",
    ]
    summary = config.path(outputs["oos_summary"])
    summary.write_text(summary_markdown(table, context), encoding="utf-8")

    print(f"config {config.digest()}, lexicon {lexicon.digest} (frozen), scoring_scope {scope}")
    print(
        scores[["doc_id", "split", *MEASURES]].to_string(index=False, float_format="{:.3f}".format)
    )
    if missing:
        print(f"not segmented, left out: {', '.join(missing)}")
    print(f"wrote {', '.join(outputs.values())}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Draw, or evaluate, the sample of "may" tokens that checks the LM month rule.

The population is every "may" word, in any case, in the prose segments (the document
scope, which holds the body scope) of the statements listed in
splits[lm.may_check.split] (the pinned derivation set, lexicon_derivation_docs), ordered
by registry row, segment and position. The sample is
stratified by the rule's verdict: lm.may_check.per_verdict of the words the rule takes
for the month and per_verdict of the others, drawn at random with lm.may_check.seed
(all of a kind when it has fewer). It is written to lm.may_check.path, sorted by
document and position, with:

- doc_id, seg_id, word_index (the word's position among the segment's words, from 0);
- in_body, whether the segment is in the body scope;
- as_written, the word as the statement prints it;
- rule_verdict, month or modal, and rule_reason, from lm.may_month (nrbnlp.lm_scoring);
- context, the eight tokens either side with the word in brackets, and sentence, the
  whole segment;
- judgement and user_judgement, empty, each to be filled with month or modal: two
  judging passes, the first (in the 2026-10-19 sample, Claude's) and the user's.

Never replaces the file. When it exists, checks that each judgement column is either
empty or filled with month or modal in every row, and that every row is still in the
population with the same verdict (so neither the rule nor the segments changed after
the draw). For each filled column it then prints the rule's precision (true months
among the words it calls the month) and recall (words it calls the month among the true
months), for all rows and for the body rows. Each row is weighted by its stratum's
population over its stratum's sample, so the figures estimate the population's, not the
balanced sample's. When both columns are filled, it prints their agreement: the share
of rows on which they agree, Cohen's kappa (unweighted, over the sample's rows) and the
rows on which they differ. Statements marked unavailable in the registry are skipped and
named once.
"""

import argparse
import math
import random
import sys
from pathlib import Path

import pandas as pd

from nrbnlp.config import load_config
from nrbnlp.lm_scoring import MAY, may_month_rule, month_reasons, word_spans, words
from nrbnlp.registry import read_registry, unavailable_line, unavailable_statements
from nrbnlp.scope import SCOPE_COLUMNS, in_scope

COLUMNS = [
    "doc_id",
    "seg_id",
    "word_index",
    "in_body",
    "as_written",
    "rule_verdict",
    "rule_reason",
    "context",
    "sentence",
    "judgement",
    "user_judgement",
]
# The two judging passes, in the order they are reported.
JUDGEMENTS = ("judgement", "user_judgement")
VERDICTS = ("month", "modal")
CONTEXT_WORDS = 8


def context(text: str, index: int) -> str:
    """CONTEXT_WORDS words either side of word index, with that word in brackets."""
    spans = word_spans(text)
    start = spans[max(0, index - CONTEXT_WORDS)][0]
    end = spans[min(len(spans) - 1, index + CONTEXT_WORDS)][1]
    word_start, word_end = spans[index]
    return " ".join(
        f"{text[start:word_start]}[{text[word_start:word_end]}]{text[word_end:end]}".split()
    )


def population(config, registry, unavailable, rule, doc_ids) -> tuple[list[dict], list[str]]:
    """Every "may" word in the prose of doc_ids, with the rule's verdict, and the unsegmented."""
    interim = config.path(config.values["paths"]["interim"])
    segments_name = config.values["segmentation"]["segments_name"]
    rows, missing = [], []
    for entry in registry:
        doc_id = entry["doc_id"]
        if doc_id in unavailable or doc_id not in doc_ids:
            continue
        path = interim / segments_name.format(doc_id=doc_id)
        if not path.is_file():
            missing.append(doc_id)
            continue
        segments = pd.read_parquet(path, columns=["seg_id", *SCOPE_COLUMNS])
        body = in_scope(segments, "body")
        prose = in_scope(segments, "document")
        for index in segments.index[prose]:
            text = segments.at[index, "text"]
            found = words(text)
            if MAY not in found:
                continue
            reasons, spans = month_reasons(text, rule), word_spans(text)
            for i, word in enumerate(found):
                if word != MAY:
                    continue
                rows.append(
                    {
                        "doc_id": doc_id,
                        "seg_id": int(segments.at[index, "seg_id"]),
                        "word_index": i,
                        "in_body": bool(body[index]),
                        "as_written": text[spans[i][0] : spans[i][1]],
                        "rule_verdict": "month" if reasons[i] else "modal",
                        "rule_reason": reasons[i],
                        "context": context(text, i),
                        "sentence": text,
                        "judgement": "",
                        "user_judgement": "",
                    }
                )
    return rows, missing


def rates(frame: pd.DataFrame, weights: pd.Series, column: str) -> tuple[int, float, float]:
    """Rows, and the weighted precision and recall of the rule's month verdicts."""
    month, judged = frame["rule_verdict"] == "month", frame[column] == "month"
    w = weights.loc[frame.index]
    hits = float(w[month & judged].sum())
    precision = hits / float(w[month].sum()) if month.any() else math.nan
    recall = hits / float(w[judged].sum()) if judged.any() else math.nan
    return len(frame), precision, recall


def evaluate(frame: pd.DataFrame, relative: str, rule, every: pd.DataFrame) -> int:
    """Check a filled sample against its population and print precision and recall."""
    if list(frame.columns) != COLUMNS:
        print(f"{relative} does not have the columns {', '.join(COLUMNS)}", file=sys.stderr)
        return 1
    filled = []
    for column in JUDGEMENTS:
        frame[column] = frame[column].str.strip().str.lower()
        blank = int((frame[column] == "").sum())
        if blank == len(frame):
            continue
        if blank:
            print(f"{relative}: {column} is blank in {blank} of {len(frame)} rows", file=sys.stderr)
            return 1
        wrong = frame.loc[~frame[column].isin(VERDICTS), column]
        if len(wrong):
            print(
                f"{relative}: {column} must be month or modal, not {', '.join(sorted(set(wrong)))}",
                file=sys.stderr,
            )
            return 1
        filled.append(column)
    if not filled:
        print(
            f"{relative}: no judgement yet ({' and '.join(JUDGEMENTS)} are empty)", file=sys.stderr
        )
        return 1
    key = ["doc_id", "seg_id", "word_index"]
    known = every.astype({c: str for c in key}).set_index(key)["rule_verdict"]
    changed = [
        f"{row.doc_id} seg {row.seg_id} word {row.word_index}"
        for row in frame.itertuples()
        if known.get((row.doc_id, row.seg_id, row.word_index)) != row.rule_verdict
    ]
    if changed:
        print(
            f"{relative}: {len(changed)} rows are no longer in the population with the "
            f"sampled verdict ({'; '.join(changed[:5])}): the rule or the segments changed "
            "after the sample was drawn",
            file=sys.stderr,
        )
        return 1
    sizes = every["rule_verdict"].value_counts()
    drawn = frame["rule_verdict"].value_counts()
    weights = frame["rule_verdict"].map(lambda v: sizes[v] / drawn[v])
    print(f"rule {rule}; rows {len(frame)}")
    print(
        "strata (population / sample): "
        + ", ".join(f"{v} {sizes.get(v, 0)} / {drawn.get(v, 0)}" for v in VERDICTS)
    )
    for column in JUDGEMENTS:
        if column not in filled:
            print(f"{column}: not filled yet")
            continue
        for label, part in (("all", frame), ("body", frame[frame["in_body"] == "True"])):
            n, precision, recall = rates(part, weights, column)
            print(
                f"{column}, {label}: {n} rows, weighted precision {precision:.3f}, "
                f"recall {recall:.3f}"
            )
        print(pd.crosstab(frame["rule_verdict"], frame[column]).to_string())
    if len(filled) == len(JUDGEMENTS):
        first, second = (frame[c] for c in JUDGEMENTS)
        differ = frame[first != second]
        print(
            f"agreement: {len(frame) - len(differ)} of {len(frame)} rows "
            f"({(first == second).mean():.3f}), Cohen's kappa {kappa(first, second):.3f}"
        )
        print(pd.crosstab(first, second).to_string())
        for row in differ.itertuples():
            print(
                f"  differ: {row.doc_id} seg {row.seg_id} word {row.word_index}: "
                f"{row.judgement} against {row.user_judgement}"
            )
    return 0


def kappa(first: pd.Series, second: pd.Series) -> float:
    """Cohen's kappa of two judgement columns; NaN when chance agreement is 1."""
    observed = float((first == second).mean())
    chance = sum(float((first == v).mean()) * float((second == v).mean()) for v in VERDICTS)
    return (observed - chance) / (1 - chance) if chance < 1 else math.nan


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, default=Path("config/config.yaml"))
    args = parser.parse_args()

    config = load_config(args.config)
    settings = config.values["lm"]
    check = settings["may_check"]
    doc_ids = set(config.values["splits"][check["split"]])
    # The rule as configured, checked here even when exclude_may_month is false.
    rule = may_month_rule({**settings, "exclude_may_month": True})
    _, registry = read_registry(config.path(config.values["registry"]["path"]))
    unavailable = unavailable_statements(registry)
    rows, missing = population(config, registry, unavailable, rule, doc_ids)
    every = pd.DataFrame(rows, columns=COLUMNS)
    out = config.path(check["path"])
    if out.is_file():
        frame = pd.read_csv(out, dtype=str, keep_default_na=False)
        outside = sorted(set(frame["doc_id"]) - doc_ids)
        if outside:
            print(
                f"{check['path']} has rows outside splits.{check['split']}: {', '.join(outside)}",
                file=sys.stderr,
            )
            return 1
        return evaluate(frame, check["path"], rule, every)
    if not rows:
        print(f'no "may" in the prose of splits.{check["split"]}', file=sys.stderr)
        return 1

    rng, drawn = random.Random(check["seed"]), []
    for verdict in VERDICTS:
        stratum = [i for i, row in enumerate(rows) if row["rule_verdict"] == verdict]
        drawn += rng.sample(stratum, min(int(check["per_verdict"]), len(stratum)))
    sample = pd.DataFrame([rows[i] for i in sorted(drawn)], columns=COLUMNS)
    out.parent.mkdir(parents=True, exist_ok=True)
    sample.to_csv(out, index=False, lineterminator="\n")

    print(f"config {config.digest()}; rule {rule}")
    for label, frame in (("population", every), ("sample", sample)):
        verdicts = frame["rule_verdict"].value_counts()
        print(
            f'{label}: {len(frame)} "may" words in the prose of splits.{check["split"]}, '
            f"{int(frame['in_body'].sum())} in the body; the rule calls "
            f"{verdicts.get('month', 0)} the month and {verdicts.get('modal', 0)} the modal"
        )
    print(f"drawn with seed {check['seed']}, at most {check['per_verdict']} per verdict")
    if unavailable:
        print(unavailable_line(unavailable))
    if missing:
        print(f"not segmented, left out: {', '.join(missing)}")
    print(
        f"wrote {check['path']}: fill judgement or user_judgement with month or modal, then "
        "run this again"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())

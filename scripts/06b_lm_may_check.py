"""Draw, or evaluate, the sample of "may" tokens that checks the LM month rule.

The population is every "may" word, in any case, in the prose segments of every
segmented statement: the document scope, which holds the body scope. It is ordered by
registry row, segment and position. lm.may_check.sample_size of them are drawn at
random with lm.may_check.seed (all of them when there are fewer) and written to
lm.may_check.path, sorted by document and position, with:

- doc_id, seg_id, word_index (the word's position among the segment's words, from 0);
- in_body, whether the segment is in the body scope;
- as_written, the word as the statement prints it;
- rule_verdict, month or modal, and rule_reason, from lm.may_month (nrbnlp.lm_scoring);
- context, the eight tokens either side with the word in brackets, and sentence, the
  whole segment;
- judgement, empty, for the user to fill with month or modal.

Never replaces the file. When it exists, checks that every judgement is month or modal
and that the rule still gives each row's verdict, then prints the rule's precision
(true months among the words it calls the month) and recall (words it calls the month
among the true months), for all rows and for the body rows. Statements marked
unavailable in the registry are skipped and named once.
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
]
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


def population(config, registry, unavailable, rule) -> tuple[list[dict], list[str]]:
    """Every "may" word in prose, with the rule's verdict, and the unsegmented doc_ids."""
    interim = config.path(config.values["paths"]["interim"])
    segments_name = config.values["segmentation"]["segments_name"]
    rows, missing = [], []
    for entry in registry:
        doc_id = entry["doc_id"]
        if doc_id in unavailable:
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
                    }
                )
    return rows, missing


def rates(frame: pd.DataFrame) -> tuple[int, float, float]:
    """Rows, precision and recall of the rule's month verdicts against the judgements."""
    month, judged = frame["rule_verdict"] == "month", frame["judgement"] == "month"
    hits = int((month & judged).sum())
    precision = hits / int(month.sum()) if month.any() else math.nan
    recall = hits / int(judged.sum()) if judged.any() else math.nan
    return len(frame), precision, recall


def evaluate(path: Path, relative: str, rule) -> int:
    """Check a filled sample file and print the rule's precision and recall."""
    frame = pd.read_csv(path, dtype=str, keep_default_na=False)
    if list(frame.columns) != COLUMNS:
        print(f"{relative} does not have the columns {', '.join(COLUMNS)}", file=sys.stderr)
        return 1
    frame["judgement"] = frame["judgement"].str.strip().str.lower()
    blank = int((frame["judgement"] == "").sum())
    if blank:
        print(f"{relative}: {blank} of {len(frame)} rows have no judgement yet", file=sys.stderr)
        return 1
    wrong = frame.loc[~frame["judgement"].isin(VERDICTS), "judgement"]
    if len(wrong):
        print(
            f"{relative}: judgement must be month or modal, not {', '.join(sorted(set(wrong)))}",
            file=sys.stderr,
        )
        return 1
    changed = [
        f"{row.doc_id} seg {row.seg_id} word {row.word_index}"
        for row in frame.itertuples()
        if ("month" if month_reasons(row.sentence, rule)[int(row.word_index)] else "modal")
        != row.rule_verdict
    ]
    if changed:
        print(
            f"{relative}: the configured rule no longer gives the sampled verdict for "
            f"{len(changed)} rows ({'; '.join(changed[:5])}): the rule changed after the "
            "sample was drawn",
            file=sys.stderr,
        )
        return 1
    print(f"rule {rule}; judged rows {len(frame)}")
    for label, part in (("all", frame), ("body", frame[frame["in_body"] == "True"])):
        n, precision, recall = rates(part)
        print(f"{label}: {n} rows, precision {precision:.3f}, recall {recall:.3f}")
    table = pd.crosstab(frame["rule_verdict"], frame["judgement"])
    print(table.to_string())
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, default=Path("config/config.yaml"))
    args = parser.parse_args()

    config = load_config(args.config)
    settings = config.values["lm"]
    check = settings["may_check"]
    # The rule as configured, checked here even when exclude_may_month is false.
    rule = may_month_rule({**settings, "exclude_may_month": True})
    out = config.path(check["path"])
    if out.is_file():
        return evaluate(out, check["path"], rule)

    _, registry = read_registry(config.path(config.values["registry"]["path"]))
    unavailable = unavailable_statements(registry)
    rows, missing = population(config, registry, unavailable, rule)
    if not rows:
        print('no "may" in any segmented statement\'s prose', file=sys.stderr)
        return 1
    size = min(int(check["sample_size"]), len(rows))
    drawn = sorted(random.Random(check["seed"]).sample(range(len(rows)), size))
    sample = pd.DataFrame([rows[i] for i in drawn], columns=COLUMNS)
    out.parent.mkdir(parents=True, exist_ok=True)
    sample.to_csv(out, index=False, lineterminator="\n")

    every = pd.DataFrame(rows, columns=COLUMNS)
    print(f"config {config.digest()}; rule {rule}")
    print(
        f'population: {len(every)} "may" words in prose, {int(every["in_body"].sum())} in '
        f"the body; the rule calls {int((every['rule_verdict'] == 'month').sum())} the month"
    )
    print(
        f"sample: {size} drawn with seed {check['seed']}, {int(sample['in_body'].sum())} in "
        f"the body; the rule calls {int((sample['rule_verdict'] == 'month').sum())} the month"
    )
    if unavailable:
        print(unavailable_line(unavailable))
    if missing:
        print(f"not segmented, left out: {', '.join(missing)}")
    print(f"wrote {check['path']}: fill judgement with month or modal, then run this again")
    return 0


if __name__ == "__main__":
    sys.exit(main())

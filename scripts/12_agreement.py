"""Agreement between FinBERT, the stance lexicon and LM uncertainty, per document.

Pearson and Spearman across documents between FinBERT's document score and net stance,
with all terms and excluding rate terms (S12), each comparison labelled with its
version in the same report, and between FinBERT's neutral share and LM uncertainty.
For each comparison, the documents whose ranks disagree most and, for each, the
sentences that pull each instrument's value toward where it places the document. No
instrument, FinBERT included, is treated as ground truth.

A comparison runs only when both of its instruments are available: FinBERT's outputs
(scripts/08_score_finbert.py), LM scores and the LM dictionary (scripts/06_score_lm.py),
or stance scores made with the frozen lexicon (scripts/09_stance_oos.py). Sentence
values are recomputed from the segments in the configured scoring_scope (nrbnlp.scope)
and must reproduce each document value. Reads and writes the outputs of that scope,
named for it when it is not the primary one.
Statements marked unavailable in the registry are skipped and named once.
"""

import argparse
import math
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

from nrbnlp.agreement import (
    COMPARISONS,
    NET_STANCE,
    agreement,
    comparison_version,
    document_value,
    drivers,
    summary_markdown,
)
from nrbnlp.config import load_config
from nrbnlp.lm_scoring import category_counts, load_dictionary, may_month_rule
from nrbnlp.registry import read_unavailable, unavailable_line
from nrbnlp.scope import SCOPE_COLUMNS, in_scope, scope_of, scoped, scoped_path
from nrbnlp.stance import VERSIONS, load_lexicon, segment_hits, versioned, without_rate_terms

FINBERT_COLUMNS = ["seg_id", "words", "p_positive", "p_negative", "p_neutral", "label"]


def available(config) -> tuple[dict[str, pd.Series], dict[str, str], dict]:
    """Each available instrument's document values, why the others are missing, and inputs."""
    values, missing, inputs = {}, {}, {}
    finbert = config.values["finbert"]
    finbert_path = scoped_path(config, finbert["path"])
    if finbert_path.is_file() and config.path(finbert["sentences"]).is_file():
        scores = pd.read_csv(finbert_path).set_index("doc_id")
        values["finbert_score"] = scores["pos_minus_neg"]
        values["finbert_neutral_share"] = scores["share_neutral"]
        inputs["finbert_sentences"] = pd.read_csv(config.path(finbert["sentences"]))
    else:
        reason = f"no FinBERT outputs ({finbert['path']}): run scripts/08_score_finbert.py"
        missing["finbert_score"] = missing["finbert_neutral_share"] = reason
    lm = config.values["lm"]
    lm_path = scoped_path(config, lm["path"])
    if lm_path.is_file() and config.path(lm["dictionary"]).is_file():
        values["lm_uncertainty"] = pd.read_csv(lm_path).set_index("doc_id")["uncertainty_prop"]
        dictionary = load_dictionary(
            config.path(lm["dictionary"]), positive_years_only=lm["positive_years_only"]
        )
        inputs["uncertainty"] = {"Uncertainty": dictionary["Uncertainty"]}
        inputs["may_month"] = may_month_rule(lm)
    else:
        missing["lm_uncertainty"] = f"no LM scores or dictionary ({lm['path']})"
    stance = config.values["stance"]
    lexicon = load_lexicon(config.path(stance["lexicon"]), stance)
    scores_path = scoped_path(config, stance["scores"])
    reason = None
    if not lexicon.entries or not lexicon.frozen:
        reason = "the stance lexicon is not final (terms and frozen: true)"
    elif not scores_path.is_file():
        reason = f"no stance scores ({stance['scores']}): run 09_stance_oos.py"
    else:
        scores = pd.read_csv(scores_path, dtype={"lexicon_sha256": str}).set_index("doc_id")
        if (scores["lexicon_sha256"] != lexicon.digest).any():
            reason = f"stance scores made with a lexicon other than {lexicon.digest}"
        else:
            # Net stance in both versions (S12).
            for instrument in NET_STANCE:
                values[instrument] = scores[instrument]
            inputs["lexicon"] = lexicon
    if reason:
        missing.update(dict.fromkeys(NET_STANCE, reason))
    return values, missing, inputs


def sentence_table(config, doc_id: str, instruments: tuple[str, str], inputs) -> pd.DataFrame:
    """A document's prose segments in scope, with every column the instruments need."""
    settings = config.values["segmentation"]
    path = config.path(config.values["paths"]["interim"]) / settings["segments_name"].format(
        doc_id=doc_id
    )
    segments = pd.read_parquet(path, columns=["seg_id", *SCOPE_COLUMNS])
    chosen = in_scope(segments, scope_of(config.values))
    table = segments.loc[chosen, ["seg_id", "text", "section"]].reset_index(drop=True)
    if any(i.startswith("finbert") for i in instruments):
        finbert = inputs["finbert_sentences"]
        mine = finbert.loc[finbert["doc_id"] == doc_id, FINBERT_COLUMNS]
        merged = table.merge(mine, on="seg_id", how="inner", validate="1:1")
        if len(merged) != len(table):
            raise ValueError(f"{doc_id}: FinBERT sentences do not match the prose segments")
        table = merged
    if "lm_uncertainty" in instruments:
        # Counted as 06 counts them (nrbnlp.lm_scoring), the month "may" left out.
        counted = [
            category_counts(text, inputs["uncertainty"], inputs["may_month"])
            for text in table["text"]
        ]
        table["words"] = [n for n, _ in counted]
        table["uncertainty_words"] = [c["Uncertainty"] for _, c in counted]
    for version in VERSIONS:
        if versioned("net_stance", version) not in instruments:
            continue
        # Excluding rate terms, each sentence is scored without the rate_term entries.
        lexicon = inputs["lexicon"]
        scoring = lexicon if version == VERSIONS[0] else without_rate_terms(lexicon)
        hits = [[h for h in segment_hits(text, scoring) if not h.voided] for text in table["text"]]
        table[versioned("hawkish_hits", version)] = [
            sum(h.stance == "hawkish" for h in hs) for hs in hits
        ]
        table[versioned("dovish_hits", version)] = [
            sum(h.stance == "dovish" for h in hs) for hs in hits
        ]
    return table


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, default=Path("config/config.yaml"))
    args = parser.parse_args()

    config = load_config(args.config)
    settings = config.values["agreement"]
    unavailable = read_unavailable(config.path(config.values["registry"]["path"]))
    if unavailable:
        print(unavailable_line(unavailable))
    values, missing, inputs = available(config)
    values = {
        key: series.drop(index=list(unavailable), errors="ignore") for key, series in values.items()
    }
    runnable, skipped = {}, {}
    for name, pair in COMPARISONS.items():
        reasons = [missing[i] for i in pair if i in missing]
        if reasons:
            skipped[name] = "; ".join(dict.fromkeys(reasons))
        else:
            runnable[name] = pair
    for name, reason in skipped.items():
        print(f"{name}: not run: {reason}", file=sys.stderr)
    if not runnable:
        return 1

    results, correlations, documents, chosen = {}, [], [], []
    for name, (a, b) in runnable.items():
        frame = pd.concat({a: values[a], b: values[b]}, axis=1).reset_index(names="doc_id")
        row, table = agreement(frame, a, b, settings["top_documents"])
        results[name] = (row, table)
        version = comparison_version(name)
        correlations.append(
            {"comparison": name, "version": version, "instrument_a": a, "instrument_b": b, **row}
        )
        documents.append(table.assign(comparison=name, version=version))
        for doc in table[table["top"]].itertuples():
            sentences = sentence_table(config, doc.doc_id, (a, b), inputs)
            for instrument, direction in ((a, doc.direction_a), (b, doc.direction_b)):
                recomputed = document_value(sentences, instrument)
                if not math.isclose(
                    recomputed, getattr(doc, instrument), rel_tol=1e-9, abs_tol=1e-12
                ):
                    print(
                        f"{doc.doc_id}: {instrument} from its sentences is {recomputed}, not "
                        f"{getattr(doc, instrument)}; rerun the script that wrote it",
                        file=sys.stderr,
                    )
                    return 1
                reference = row["reference_a" if instrument == a else "reference_b"]
                top = drivers(
                    sentences, instrument, direction, settings["top_sentences"], reference
                )
                chosen.append(
                    top.assign(
                        comparison=name,
                        version=version,
                        doc_id=doc.doc_id,
                        instrument=instrument,
                        direction={1: "raise", -1: "lower"}.get(direction, "neither"),
                    )
                )

    sentences = pd.concat(chosen, ignore_index=True) if chosen else pd.DataFrame()
    first = ["comparison", "version", "doc_id", "instrument", "direction", "rank", "seg_id",
             "section"]  # fmt: skip
    if len(sentences):
        sentences = sentences[first + [c for c in sentences.columns if c not in first]]
    outputs = {
        "correlations": pd.DataFrame(correlations),
        "documents": pd.concat(documents, ignore_index=True),
        "sentences": sentences,
    }
    scope = scope_of(config.values)
    names = {key: scoped(settings[key], scope) for key in (*outputs, "summary")}
    for key, frame in outputs.items():
        out = config.path(names[key])
        out.parent.mkdir(parents=True, exist_ok=True)
        frame.to_csv(out, index=False, lineterminator="\n")
    context = [
        f"Written {datetime.now().astimezone():%Y-%m-%d %H:%M %z} by scripts/12_agreement.py; "
        f"config `{config.digest()}`.",
        f"Top {settings['top_documents']} documents per comparison, "
        f"{settings['top_sentences']} sentences per instrument; full text in "
        f"`{names['sentences']}`.",
        f"Scoring scope: {scope} (nrbnlp.scope; scoring_scope in config).",
    ]
    summary = config.path(names["summary"])
    summary.write_text(summary_markdown(results, sentences, skipped, context), encoding="utf-8")

    print(f"config {config.digest()}, scoring_scope {scope}")
    print(outputs["correlations"].to_string(index=False, float_format="{:.3f}".format))
    print("wrote " + ", ".join(names.values()))
    return 0


if __name__ == "__main__":
    sys.exit(main())

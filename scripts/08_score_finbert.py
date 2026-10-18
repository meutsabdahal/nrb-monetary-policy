"""Score each statement's prose segments with ProsusAI/finbert, a comparison instrument.

FinBERT is not a measure of stance or uncertainty; it is run, for inference only and on
CPU, to compare the lexicon measures against. Per sentence (prose segment): word
pieces, whether it was truncated, P(positive), P(negative), P(neutral) and the label.
Per document: the length-weighted mean of P(positive) - P(negative) and each label's
share of sentences, over the prose segments in the configured scoring_scope
(nrbnlp.scope). Every prose segment is classified, so the per-sentence cache, kept per
document in paths.interim, serves either scope; a rerun reads it instead of scoring
when nothing that can change the probabilities has changed. The per-document table is
named for the scope when it is not the primary one.
Statements marked unavailable in the registry are skipped and named once.
"""

import argparse
import sys
import time
from pathlib import Path

import pandas as pd

from nrbnlp.config import load_config
from nrbnlp.finbert import cache_key, cached_classify, classify, document_scores, load_model
from nrbnlp.lm_scoring import words
from nrbnlp.registry import read_registry, unavailable_line, unavailable_statements
from nrbnlp.scope import SCOPE_COLUMNS, in_scope, scope_of, scoped

SEGMENT_COLUMNS = ["doc_id", "seg_id", *SCOPE_COLUMNS]
SHOWN = (
    "doc_id",
    "sentences",
    "truncated",
    "pos_minus_neg",
    "share_positive",
    "share_negative",
    "share_neutral",
    "source",
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, default=Path("config/config.yaml"))
    args = parser.parse_args()

    config = load_config(args.config)
    settings = config.values["finbert"]
    interim = config.path(config.values["paths"]["interim"])
    segments_name = config.values["segmentation"]["segments_name"]
    scope = scope_of(config.values)
    _, registry = read_registry(config.path(config.values["registry"]["path"]))
    unavailable = unavailable_statements(registry)

    loaded = {}

    def classifier(texts):
        # The model loads only when a document is not in the cache.
        if not loaded:
            loaded["model"] = load_model(settings["model"], settings["revision"])
        tokenizer, model = loaded["model"]
        return classify(texts, tokenizer, model, settings["batch_size"], settings["max_length"])

    documents, sentences, missing = [], [], []
    started = time.perf_counter()
    for entry in registry:
        doc_id = entry["doc_id"]
        if doc_id in unavailable:
            continue
        path = interim / segments_name.format(doc_id=doc_id)
        if not path.is_file():
            missing.append(doc_id)
            continue
        segments = pd.read_parquet(path, columns=SEGMENT_COLUMNS)
        prose = segments[segments["is_prose"]].reset_index(drop=True)
        texts = list(prose["text"])
        # Aggregated over the segments in scope, from the per-sentence results.
        chosen = list(in_scope(prose, scope))
        key = cache_key(
            settings["model"],
            settings["revision"],
            settings["batch_size"],
            settings["max_length"],
            texts,
        )
        cache = interim / settings["cache_name"].format(doc_id=doc_id)
        results, from_cache = cached_classify(texts, cache, key, classifier)
        documents.append(
            {
                "doc_id": doc_id,
                "fy_bs": entry["fy_bs"],
                "fy_gregorian": entry["fy_gregorian"],
                "scoring_scope": scope,
                **document_scores(
                    [t for t, keep in zip(texts, chosen, strict=True) if keep],
                    [r for r, keep in zip(results, chosen, strict=True) if keep],
                ),
                "source": "cache" if from_cache else "scored",
            }
        )
        for segment, text, result in zip(prose.itertuples(), texts, results, strict=True):
            sentences.append(
                {
                    "doc_id": doc_id,
                    "seg_id": segment.seg_id,
                    "para_id": segment.para_id,
                    "words": len(words(text)),
                    **result,
                    "text": text,
                }
            )
    elapsed = time.perf_counter() - started
    if not documents:
        print("no segmented documents to score", file=sys.stderr)
        return 1

    table = pd.DataFrame(documents)
    outputs = {
        scoped(settings["path"], scope): table.drop(columns="source"),
        # Every prose sentence, in either scope.
        settings["sentences"]: sentences,
    }
    for relative, frame in outputs.items():
        out = config.path(relative)
        out.parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(frame).to_csv(out, index=False, lineterminator="\n")

    print(f"config {config.digest()}")
    print(
        f"model {settings['model']} at {settings['revision'][:12]}, batch size "
        f"{settings['batch_size']}, max length {settings['max_length']}"
    )
    print(table[list(SHOWN)].to_string(index=False, float_format="{:.4f}".format))
    scored = int((table["source"] == "scored").sum())
    print(f"{scored} documents scored, {len(table) - scored} read from the cache, {elapsed:.1f}s")
    if unavailable:
        print(unavailable_line(unavailable))
    if missing:
        print(f"not segmented, left out: {', '.join(missing)}")
    print(f"scoring_scope {scope}")
    print(f"wrote {' and '.join(outputs)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

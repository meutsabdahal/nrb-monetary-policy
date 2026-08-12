#!/usr/bin/env python
"""Stage 03: translate the Devanagari text to English with IndicTrans2.

Reads data/interim/<doc_id>.ne.txt, writes data/interim/<doc_id>.mt_en.txt and
a sentence-level JSON (ne + mt_en sentences) used later for alignment.

This is the slow stage: roughly 6,400 sentences of beam search on CPU. It is
resumable by default, so a lost terminal costs one document rather than the
whole corpus. Pass --force to retranslate documents that already have output,
which is what a model or decoding-parameter change requires.
"""

import argparse
import json

from nrbnlp.config import load_config
from nrbnlp.registry import load_registry
from nrbnlp.translation import IndicTranslator


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--force", action="store_true",
                    help="retranslate documents that already have output")
    args = ap.parse_args()

    cfg = load_config()
    reg = load_registry(cfg)
    interim = cfg.path("interim")
    interim.mkdir(parents=True, exist_ok=True)
    translator = IndicTranslator(cfg)

    for _, row in reg.iterrows():
        doc_id = row["doc_id"]
        ne_path = interim / f"{doc_id}.ne.txt"
        mt_path = interim / f"{doc_id}.mt_en.txt"
        sent_path = interim / f"{doc_id}.sentences.json"
        if not ne_path.exists():
            print(f"skip {doc_id}: no Nepali text", flush=True)
            continue
        if not args.force and mt_path.exists() and sent_path.exists():
            print(f"skip {doc_id}: already translated (--force to redo)", flush=True)
            continue

        ne_text = ne_path.read_text(encoding="utf-8")
        result = translator.translate_document(ne_text)
        mt_path.write_text(result["mt_en_text"], encoding="utf-8")
        with open(sent_path, "w", encoding="utf-8") as fh:
            json.dump(result, fh, ensure_ascii=False, indent=2)
        at_cap = result["sentences_at_token_cap"]
        warn = f"  WARNING: {at_cap} sentence(s) hit the token cap" if at_cap else ""
        print(f"translated {doc_id}: {len(result['mt_en_sentences'])} sentences{warn}",
              flush=True)


if __name__ == "__main__":
    main()

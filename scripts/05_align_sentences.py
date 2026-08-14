#!/usr/bin/env python
"""Stage 05: align MT-English and NRB-English sentences, pair FinBERT outputs.

For each doc, align the two English renderings, then read the per-sentence
FinBERT results from Stage 04 and emit paired (mt_label, human_label) and
(mt_tone, human_tone) lists for the sentence-level agreement statistics.
Writes data/processed/aligned_pairs.json.
"""

import json

from nrbnlp.alignment import SentenceAligner
from nrbnlp.config import load_config
from nrbnlp.registry import load_registry


def main():
    cfg = load_config()
    reg = load_registry(cfg)
    interim = cfg.path("interim")
    processed = cfg.path("processed")
    aligner = SentenceAligner(cfg)

    all_pairs = {}
    for _, row in reg.iterrows():
        doc_id = row["doc_id"]
        fb_path = processed / f"{doc_id}.finbert.json"
        if not fb_path.exists():
            continue
        fb = json.loads(fb_path.read_text(encoding="utf-8"))
        mt_sents = [s["sentence"] for s in fb["mt"]]
        hu_sents = [s["sentence"] for s in fb["human"]]

        result = aligner.align(mt_sents, hu_sents)

        mt_by_text = {s["sentence"]: s for s in fb["mt"]}
        hu_by_text = {s["sentence"]: s for s in fb["human"]}
        paired = []
        for p in result.pairs:
            m = mt_by_text.get(p.mt_sentence, {})
            h = hu_by_text.get(p.human_sentence, {})
            paired.append({
                "similarity": p.similarity,
                "mt_label": m.get("label"), "human_label": h.get("label"),
                "mt_tone": m.get("tone"), "human_tone": h.get("tone"),
            })
        all_pairs[doc_id] = {"alignment_rate": result.alignment_rate, "pairs": paired}
        print(f"{doc_id}: {len(paired)} aligned pairs (rate {result.alignment_rate:.2%})")

    out = processed / "aligned_pairs.json"
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(all_pairs, fh, ensure_ascii=False, indent=2)
    print(f"\nAligned pairs written: {out}")


if __name__ == "__main__":
    main()

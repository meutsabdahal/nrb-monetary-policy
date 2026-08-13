#!/usr/bin/env python
"""Stage 04: score every measure on BOTH English renderings.

For each document, compute LM scores, stance index, and FinBERT tone on:
  * the MT-English (IndicTrans2 output)   -> suffix _mt
  * NRB's unofficial English              -> suffix _human
Writes data/processed/measures.csv (document level) and per-document FinBERT
sentence JSONs for the sentence-level agreement stage.
"""

import json

import pandas as pd

from nrbnlp.config import load_config
from nrbnlp.finbert import FinBERT, score_document
from nrbnlp.lm_scoring import load_lm_dictionary, score_lm, lm_to_dict
from nrbnlp.registry import load_registry
from nrbnlp.stance_index import load_stance_lexicon, score_stance, stance_to_dict


def _score_side(doc_id, text, lm_dict, hawkish, dovish, finbert):
    lm = lm_to_dict(score_lm(doc_id, text, lm_dict))
    st = stance_to_dict(score_stance(doc_id, text, hawkish, dovish))
    fb = score_document(doc_id, text, finbert)
    return lm, st, fb


def main():
    cfg = load_config()
    reg = load_registry(cfg)
    interim = cfg.path("interim")
    processed = cfg.path("processed")
    processed.mkdir(parents=True, exist_ok=True)

    lm_dict = load_lm_dictionary(str(cfg.path("lm_master_dict")))
    hawkish, dovish = load_stance_lexicon(str(cfg.path("stance_lexicon")))
    finbert = FinBERT(cfg)

    rows = []
    for _, row in reg.iterrows():
        doc_id = row["doc_id"]
        mt_path = interim / f"{doc_id}.mt_en.txt"
        hu_path = interim / f"{doc_id}.en.txt"
        if not (mt_path.exists() and hu_path.exists()):
            print(f"skip {doc_id}: need both mt_en and en text")
            continue

        mt_text = mt_path.read_text(encoding="utf-8")
        hu_text = hu_path.read_text(encoding="utf-8")

        lm_mt, st_mt, fb_mt = _score_side(doc_id, mt_text, lm_dict, hawkish, dovish, finbert)
        lm_hu, st_hu, fb_hu = _score_side(doc_id, hu_text, lm_dict, hawkish, dovish, finbert)

        # persist FinBERT sentences for the alignment/sentence stage
        with open(processed / f"{doc_id}.finbert.json", "w", encoding="utf-8") as fh:
            json.dump({"mt": fb_mt.sentences, "human": fb_hu.sentences}, fh,
                      ensure_ascii=False, indent=2)

        rows.append({
            "doc_id": doc_id,
            "fiscal_year_bs": row["fiscal_year_bs"],
            "uncertainty_mt": lm_mt["uncertainty"],
            "uncertainty_human": lm_hu["uncertainty"],
            "modal_conf_mt": lm_mt["modal_confidence"],
            "modal_conf_human": lm_hu["modal_confidence"],
            "net_stance_mt": st_mt["net_stance"],
            "net_stance_human": st_hu["net_stance"],
            "stance_dir_mt": st_mt["stance_direction"],
            "stance_dir_human": st_hu["stance_direction"],
            "finbert_tone_mt": fb_mt.doc_tone,
            "finbert_tone_human": fb_hu.doc_tone,
        })
        print(f"scored {doc_id}")

    df = pd.DataFrame(rows)
    out = processed / "measures.csv"
    df.to_csv(out, index=False)
    print(f"\nMeasures written: {out}")


if __name__ == "__main__":
    main()

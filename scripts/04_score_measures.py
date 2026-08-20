#!/usr/bin/env python
"""Stage 04: score every measure on BOTH English renderings.

For each document, compute LM scores, stance index, and FinBERT tone on:
  * the MT-English (IndicTrans2 output)   -> suffix _mt
  * NRB's unofficial English              -> suffix _human
Writes data/processed/measures.csv (document level) and per-document FinBERT
sentence JSONs for the sentence-level agreement stage.

All three instruments read ONE prose corpus per rendering: the document is
segmented, statistical-annex debris is filtered out (see preprocessing
`is_prose_segment`), and the retained segments are what LM, stance and FinBERT
each measure. Scoring the instruments on different text would make their
disagreements uninterpretable. Retention counts go into measures.csv so the
exclusion is auditable rather than silent.
"""

import json

import pandas as pd

from nrbnlp.config import load_config
from nrbnlp.finbert import FinBERT, score_document
from nrbnlp.lm_scoring import load_lm_dictionary, score_lm, lm_to_dict
from nrbnlp.preprocessing import filter_prose_segments, split_sentences_english
from nrbnlp.registry import load_registry
from nrbnlp.stance_index import (load_stance_lexicon, load_stance_rules, score_stance,
                                 stance_to_dict)


def _score_side(doc_id, text, lm_dict, hawkish, dovish, finbert, seg, rules):
    """Segment, keep prose only, then measure everything on that same text."""
    segments = split_sentences_english(text)
    prose = filter_prose_segments(segments, seg.min_alpha_tokens, seg.min_alpha_char_ratio)
    prose_text = " ".join(prose)

    lm = lm_to_dict(score_lm(doc_id, prose_text, lm_dict))
    st = stance_to_dict(score_stance(doc_id, prose_text, hawkish, dovish, rules))
    fb = score_document(doc_id, prose_text, finbert, sentences=prose)
    return lm, st, fb, len(segments), len(prose)


def main():
    cfg = load_config()
    reg = load_registry(cfg)
    interim = cfg.path("interim")
    processed = cfg.path("processed")
    processed.mkdir(parents=True, exist_ok=True)

    lm_dict = load_lm_dictionary(str(cfg.path("lm_master_dict")))
    stance_path = str(cfg.path("stance_lexicon"))
    hawkish, dovish = load_stance_lexicon(stance_path)
    rules = load_stance_rules(stance_path)
    finbert = FinBERT(cfg)
    seg = cfg.segmentation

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

        lm_mt, st_mt, fb_mt, seg_mt, prose_mt = _score_side(
            doc_id, mt_text, lm_dict, hawkish, dovish, finbert, seg, rules)
        lm_hu, st_hu, fb_hu, seg_hu, prose_hu = _score_side(
            doc_id, hu_text, lm_dict, hawkish, dovish, finbert, seg, rules)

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
            # Intensities are reported ALONGSIDE the net ratio: the ratio is
            # confounded by how much programme description a document carries,
            # so the two sides are also given separately per 100 prose segments.
            "hawk_per100_mt": st_mt["hawkish_hits"] / max(prose_mt, 1) * 100,
            "dov_per100_mt": st_mt["dovish_hits"] / max(prose_mt, 1) * 100,
            "hawk_per100_human": st_hu["hawkish_hits"] / max(prose_hu, 1) * 100,
            "dov_per100_human": st_hu["dovish_hits"] / max(prose_hu, 1) * 100,
            "instr_hawk_human": st_hu["instrument_hawkish"],
            "instr_dov_human": st_hu["instrument_dovish"],
            "net_stance_mt": st_mt["net_stance"],
            "net_stance_human": st_hu["net_stance"],
            "stance_dir_mt": st_mt["stance_direction"],
            "stance_dir_human": st_hu["stance_direction"],
            "finbert_tone_mt": fb_mt.doc_tone,
            "finbert_tone_human": fb_hu.doc_tone,
            # prose retention, so the annex exclusion is auditable
            "segments_mt": seg_mt,
            "prose_mt": prose_mt,
            "segments_human": seg_hu,
            "prose_human": prose_hu,
        })
        print(f"scored {doc_id}  prose MT {prose_mt}/{seg_mt}, human {prose_hu}/{seg_hu}")

    df = pd.DataFrame(rows)
    out = processed / "measures.csv"
    df.to_csv(out, index=False)
    print(f"\nMeasures written: {out}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python
"""Stage 06: compute agreement, run the decision gate, write the report.

Consumes measures.csv (Stage 04) and aligned_pairs.json (Stage 05). Produces:
  reports/gate_report.json        machine-readable decision + all metrics
  reports/gate_summary.md         human-readable summary
  reports/*.png                   MT-vs-human comparison plots
"""

import json

import pandas as pd

from nrbnlp.config import load_config
from nrbnlp.reporting import (per_doc_difference_bar, save_json, scatter_mt_vs_human,
                              write_markdown_summary)
from nrbnlp.validation import (GateReport, decide, direction_agreement, gate_to_dict,
                               paired_measure_agreement, sentence_label_agreement,
                               sentence_tone_agreement)


def main():
    cfg = load_config()
    processed = cfg.path("processed")
    reports = cfg.path("reports")
    reports.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(processed / "measures.csv")
    pairs = json.loads((processed / "aligned_pairs.json").read_text(encoding="utf-8"))

    report = GateReport()

    # document-level LM uncertainty (primary H2 measure)
    report.lm_uncertainty = paired_measure_agreement(
        df["uncertainty_mt"].tolist(), df["uncertainty_human"].tolist()
    )

    # stance: direction + rank
    stance = paired_measure_agreement(df["net_stance_mt"].tolist(), df["net_stance_human"].tolist())
    stance["direction_agreement"] = direction_agreement(
        df["stance_dir_mt"].tolist(), df["stance_dir_human"].tolist()
    )
    report.stance = stance

    # FinBERT document tone
    report.finbert_doc = paired_measure_agreement(
        df["finbert_tone_mt"].tolist(), df["finbert_tone_human"].tolist()
    )

    # FinBERT sentence-level (pooled across docs)
    mt_labels, hu_labels, mt_tone, hu_tone, rates = [], [], [], [], []
    for doc_id, block in pairs.items():
        rates.append(block["alignment_rate"])
        for p in block["pairs"]:
            if p["mt_label"] and p["human_label"]:
                mt_labels.append(p["mt_label"]); hu_labels.append(p["human_label"])
                mt_tone.append(p["mt_tone"]); hu_tone.append(p["human_tone"])
    sent = sentence_label_agreement(mt_labels, hu_labels)
    sent.update(sentence_tone_agreement(mt_tone, hu_tone))
    report.finbert_sentence = sent
    report.alignment_rate = sum(rates) / len(rates) if rates else 0.0

    report = decide(report, cfg)

    save_json(gate_to_dict(report), reports / "gate_report.json")
    write_markdown_summary(gate_to_dict(report), reports / "gate_summary.md")
    scatter_mt_vs_human(df, "uncertainty", reports / "scatter_uncertainty.png",
                        "LM uncertainty proportion")
    scatter_mt_vs_human(df, "net_stance", reports / "scatter_stance.png", "Hawkish-dovish net stance")
    per_doc_difference_bar(df, "uncertainty", reports / "diff_uncertainty.png",
                           "Per-document uncertainty difference (MT - NRB)")

    print(f"\nDECISION: {report.decision}")
    for r in report.rationale:
        print(f"  - {r}")
    print(f"\nFull report: {reports / 'gate_report.json'}")


if __name__ == "__main__":
    main()

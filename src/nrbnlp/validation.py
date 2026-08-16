"""Module 10: Agreement metrics and the decision gate.

Compares MT-English vs NRB-English measurements and returns a structured
decision. Governing principle: translation disagreement must be SMALL relative
to the shock-vs-stable gap H2 aims to detect.

Three-way outcome:
  PASS     -> agree on both LEVEL and SHAPE. Translate the pre-2019 corpus and
              build the full 2010-2024 series.
  PARTIAL  -> agree on SHAPE (rankings) but not absolute LEVEL. Longitudinal
              analysis is valid for RELATIVE movement; caveat absolute-level
              claims and lead with changes.
  FAIL     -> shape disagreement. Do NOT MT-everything; fall back to
              human-translating the critical docs (2015 above all) or narrow
              scope and report pre-2019 as exploratory.
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict

import numpy as np
from scipy.stats import pearsonr, spearmanr, wilcoxon
from sklearn.metrics import cohen_kappa_score


# ---- document-level measure agreement -------------------------------------
def paired_measure_agreement(mt: list[float], human: list[float]) -> dict:
    mt_a, hu_a = np.asarray(mt, float), np.asarray(human, float)
    diff = mt_a - hu_a
    mad = float(np.mean(np.abs(diff)))
    mean_signed = float(np.mean(diff))
    # Wilcoxon signed-rank tests for systematic bias (needs >0 nonzero diffs)
    try:
        bias_p = float(wilcoxon(diff).pvalue) if np.any(diff != 0) else 1.0
    except ValueError:
        bias_p = 1.0
    sp = float(spearmanr(mt_a, hu_a).correlation) if len(mt_a) > 2 else float("nan")
    pe = float(pearsonr(mt_a, hu_a)[0]) if len(mt_a) > 2 else float("nan")
    return {
        "n": int(len(mt_a)),
        "mad": mad,                    # mean absolute difference (same units)
        "mean_signed_diff": mean_signed,
        "bias_wilcoxon_p": bias_p,     # low => systematic bias
        "spearman": sp,                # rank / SHAPE preservation
        "pearson": pe,
    }


def direction_agreement(mt_dir: list[str], human_dir: list[str]) -> float:
    same = sum(1 for a, b in zip(mt_dir, human_dir) if a == b)
    return same / len(mt_dir) if mt_dir else 0.0


# ---- sentence-level FinBERT agreement -------------------------------------
def sentence_label_agreement(mt_labels: list[str], human_labels: list[str]) -> dict:
    if not mt_labels:
        return {"n": 0, "label_agreement": float("nan"), "cohen_kappa": float("nan")}
    agree = sum(1 for a, b in zip(mt_labels, human_labels) if a == b) / len(mt_labels)
    try:
        kappa = float(cohen_kappa_score(mt_labels, human_labels))
    except Exception:
        kappa = float("nan")
    return {"n": len(mt_labels), "label_agreement": float(agree), "cohen_kappa": kappa}


def sentence_tone_agreement(mt_tone: list[float], human_tone: list[float]) -> dict:
    if len(mt_tone) < 3:
        return {"n": len(mt_tone), "pearson": float("nan")}
    return {"n": len(mt_tone), "pearson": float(pearsonr(mt_tone, human_tone)[0])}


# ---- the gate -------------------------------------------------------------
@dataclass
class GateReport:
    lm_uncertainty: dict = field(default_factory=dict)
    stance: dict = field(default_factory=dict)
    finbert_doc: dict = field(default_factory=dict)
    finbert_sentence: dict = field(default_factory=dict)
    alignment_rate: float = 0.0
    checks: dict = field(default_factory=dict)
    decision: str = ""
    rationale: list[str] = field(default_factory=list)


def _ok(value: float, floor: float) -> bool:
    return not np.isnan(value) and value >= floor


def decide(report: GateReport, cfg) -> GateReport:
    t = cfg.thresholds
    c: dict[str, bool] = {}

    # LEVEL: LM uncertainty MAD small AND no systematic bias
    c["lm_level"] = (
        report.lm_uncertainty.get("mad", 1e9) <= t.lm_uncertainty_mad_pp / 100.0
        and report.lm_uncertainty.get("bias_wilcoxon_p", 0.0) >= t.lm_bias_pvalue_min
    )
    # SHAPE: LM uncertainty rank preservation
    c["lm_shape"] = _ok(report.lm_uncertainty.get("spearman", float("nan")), t.lm_spearman_min)

    # Stance: direction + rank
    c["stance_direction"] = (
        report.stance.get("direction_agreement", 0.0) >= t.stance_direction_agreement_min
    )
    c["stance_shape"] = _ok(report.stance.get("spearman", float("nan")), t.stance_spearman_min)

    # FinBERT doc-level (descriptive) + sentence-level (powered)
    c["finbert_doc"] = _ok(report.finbert_doc.get("pearson", float("nan")), t.finbert_doc_pearson_min)
    c["finbert_sent_kappa"] = _ok(
        report.finbert_sentence.get("cohen_kappa", float("nan")), t.finbert_sent_kappa_min
    )
    c["finbert_sent_agreement"] = _ok(
        report.finbert_sentence.get("label_agreement", float("nan")),
        t.finbert_sent_label_agreement_min,
    )

    report.checks = c
    shape_ok = c["lm_shape"] and c["stance_shape"] and c["finbert_sent_kappa"]
    level_ok = c["lm_level"] and c["stance_direction"]

    rationale: list[str] = []
    if shape_ok and level_ok:
        report.decision = "PASS"
        rationale.append("Agreement on both level and shape: MT pipeline is trustworthy.")
        rationale.append("Proceed: translate pre-2019 corpus, build full 2010-2024 series.")
    elif shape_ok and not level_ok:
        report.decision = "PARTIAL"
        rationale.append("Rankings preserved but absolute levels differ (systematic offset).")
        rationale.append("Longitudinal analysis valid for RELATIVE movement; caveat level claims.")
    else:
        report.decision = "FAIL"
        rationale.append("Shape disagreement: MT distorts the ordering of the measures.")
        rationale.append("Fall back: human-translate critical docs (2015 first) or scope down.")
    report.rationale = rationale
    return report


def gate_to_dict(r: GateReport) -> dict:
    return asdict(r)

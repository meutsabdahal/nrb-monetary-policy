"""Module 11: Reporting.

Turns the scored measures and the gate report into artefacts you can drop into
the thesis: a machine-readable decision JSON, CSV tables, a human-readable
Markdown summary, and MT-vs-human comparison plots.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # headless
import matplotlib.pyplot as plt
import pandas as pd


def save_json(obj: dict, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=2, ensure_ascii=False)
    return path


def save_table(df: pd.DataFrame, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    return path


def scatter_mt_vs_human(df: pd.DataFrame, measure: str, path: Path, title: str) -> Path:
    """One measure: MT (x) vs human (y) with the identity line."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(5, 5))
    x, y = df[f"{measure}_mt"], df[f"{measure}_human"]
    ax.scatter(x, y)
    lo = min(x.min(), y.min())
    hi = max(x.max(), y.max())
    ax.plot([lo, hi], [lo, hi], linestyle="--", linewidth=1)  # y = x
    for _, r in df.iterrows():
        ax.annotate(str(r["doc_id"]).replace("mp_", ""), (r[f"{measure}_mt"], r[f"{measure}_human"]),
                    fontsize=7, alpha=0.7)
    ax.set_xlabel(f"MT-English {measure}")
    ax.set_ylabel(f"NRB-English {measure}")
    ax.set_title(title)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def per_doc_difference_bar(df: pd.DataFrame, measure: str, path: Path, title: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(7, 4))
    diff = df[f"{measure}_mt"] - df[f"{measure}_human"]
    ax.bar(df["doc_id"].str.replace("mp_", ""), diff)
    ax.axhline(0, linewidth=1)
    ax.set_ylabel(f"MT - NRB ({measure})")
    ax.set_title(title)
    ax.tick_params(axis="x", rotation=45)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def write_markdown_summary(gate: dict, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = ["# Validation gate: MT-English vs NRB-English", ""]
    lines.append(f"**Decision: {gate.get('decision', 'N/A')}**")
    lines.append("")
    for r in gate.get("rationale", []):
        lines.append(f"- {r}")
    lines.append("")
    lines.append(f"Sentence alignment rate: {gate.get('alignment_rate', 0):.2%}")
    lines.append("")
    lines.append("## Checks")
    for k, v in gate.get("checks", {}).items():
        lines.append(f"- {'PASS' if v else 'FAIL'}: {k}")
    lines.append("")
    lines.append("## Metric detail")
    for block in ["lm_uncertainty", "stance", "finbert_doc", "finbert_sentence"]:
        lines.append(f"### {block}")
        for k, v in gate.get(block, {}).items():
            lines.append(f"- {k}: {v}")
        lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")
    return path

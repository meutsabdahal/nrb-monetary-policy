"""Sensitivity of the H1 primary result to the lexicon, without editing the lexicon file.

Every variant is built in memory from the frozen lexicon and is reported only, never fed
back into it (AGENTS.md section 1):

- window: R4's window_tokens set to each configured value. The engine uses the same
  window for anchors (S4), so the anchor distance moves with it.
- drop: each term left out in turn, whatever its role.
- add back: the withheld_by_r1 terms added, with the role and polarity recorded for each
  in the lexicon file and the forms listed for it in candidates.yaml. Without a role for
  every withheld term, or with a form that clashes, the variant is not built and the
  reason is reported.

Each variant scores every document and gives the H1 primary associations (Spearman and
Pearson of each measure with the policy rate, overall and within each rate_type era), for
both versions of every measure (all terms, and excluding rate terms, S12).
A variant's digest is the frozen lexicon's digest plus its label, so its scores can
never pass for the frozen ones.
"""

import copy
import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any

import pandas as pd

from nrbnlp.h1 import associations
from nrbnlp.stance import VERSIONS, Lexicon, document_scores, lexicon_from_values, version_of
from nrbnlp.stance_oos import MEASURES, SECONDARY

PRIMARY_COLUMNS = [
    "group", "pooled_rate_types", "measure", "version", "n", "spearman_rho", "pearson_r",
]  # fmt: skip


@dataclass(frozen=True)
class Variant:
    label: str
    kind: str  # baseline, window, drop or add_back
    detail: str
    lexicon: Lexicon


def baseline(lexicon: Lexicon) -> Variant:
    return Variant("frozen lexicon", "baseline", f"window {lexicon.window}", lexicon)


def window_variants(lexicon: Lexicon, windows: Sequence[int]) -> list[Variant]:
    """The frozen lexicon with each R4 window (and so each anchor window)."""
    return [
        Variant(
            f"window {w}" + (" (frozen)" if w == lexicon.window else ""),
            "window",
            str(w),
            replace(lexicon, window=w, digest=f"{lexicon.digest}+window{w}"),
        )
        for w in windows
    ]


def drop_variants(lexicon: Lexicon) -> list[Variant]:
    """The frozen lexicon without each of its terms in turn."""
    return [
        Variant(
            f"without {entry.term} ({entry.role})",
            "drop",
            entry.term,
            replace(
                lexicon,
                entries=tuple(e for e in lexicon.entries if e is not entry),
                digest=f"{lexicon.digest}-{entry.term}",
            ),
        )
        for entry in lexicon.entries
    ]


def add_back_variant(
    values: Mapping[str, Any],
    settings: Mapping[str, Any],
    digest: str,
    candidates: Mapping[str, Sequence[str]],
) -> Variant | str:
    """The frozen lexicon with the withheld_by_r1 terms added, or why it cannot be built.

    values is the parsed lexicon file, settings config's stance section, and candidates
    maps each candidate term to its forms.
    """
    withheld = values.get("withheld_by_r1") or []
    if not withheld:
        return "the lexicon file withholds no term"
    missing = [w["term"] for w in withheld if "role" not in w]
    if missing:
        return (
            f"{len(missing)} withheld terms have no role and polarity in the lexicon file "
            f"(for example {missing[0]}); they must be set before the lexicon is frozen"
        )
    unknown = [w["term"] for w in withheld if w["term"] not in candidates]
    if unknown:
        return f"withheld terms not in candidates.yaml: {', '.join(unknown)}"
    added = copy.deepcopy(dict(values))
    added["terms"] = list(added.get("terms") or []) + [
        {
            "term": w["term"],
            "role": w["role"],
            "polarity": w.get("polarity"),
            "forms": list(candidates[w["term"]]),
        }
        for w in withheld
    ]
    try:
        lexicon = lexicon_from_values(added, settings, digest=f"{digest}+withheld")
    except ValueError as error:
        return f"adding the withheld terms back breaks a rule: {error}"
    return Variant(f"withheld_by_r1 added back ({len(withheld)} terms)", "add_back", "", lexicon)


def score_documents(
    segments: Mapping[str, Sequence[tuple[str, bool]]], lexicon: Lexicon
) -> pd.DataFrame:
    """document_scores for every document, one row each."""
    return pd.DataFrame(
        [{"doc_id": doc_id, **document_scores(rows, lexicon)} for doc_id, rows in segments.items()]
    )


def primary(scores: pd.DataFrame, facts: pd.DataFrame) -> pd.DataFrame:
    """The H1 primary rows (policy_rate) for one variant's scores."""
    documents = scores[["doc_id", *MEASURES]].merge(facts, on="doc_id", validate="1:1")
    table, _ = associations(documents.sort_values("fy_bs").reset_index(drop=True))
    return table.loc[table["target"] == "policy_rate", PRIMARY_COLUMNS].reset_index(drop=True)


def with_changes(rows: pd.DataFrame, base: pd.DataFrame) -> pd.DataFrame:
    """rows with each correlation's change from the baseline's same group and measure."""
    keyed = base.set_index(["group", "measure"])[["spearman_rho", "pearson_r"]]
    merged = rows.join(keyed, on=["group", "measure"], rsuffix="_baseline")
    merged["spearman_change"] = merged["spearman_rho"] - merged["spearman_rho_baseline"]
    merged["pearson_change"] = merged["pearson_r"] - merged["pearson_r_baseline"]
    return merged.drop(columns=["spearman_rho_baseline", "pearson_r_baseline"])


def largest_drops(table: pd.DataFrame, k: int) -> list[str]:
    """The k drop variants that move a primary correlation most.

    The size of a variant's change is its largest absolute change in Spearman's rho
    over the two intensities (the measures; net stance is secondary) in any group.
    """
    drops = table[(table["kind"] == "drop") & ~table["measure"].isin(SECONDARY)]
    size = drops.groupby("label")["spearman_change"].apply(
        lambda changes: changes.abs().max() if changes.notna().any() else math.nan
    )
    size = size.dropna().sort_values(ascending=False, kind="stable")
    ranked = sorted(size.items(), key=lambda item: (-item[1], item[0]))
    return [label for label, _ in ranked[:k]]


def _cell(value: float) -> str:
    return f"{value:.3f}" if math.isfinite(value) else "n/a"


def summary_markdown(
    table: pd.DataFrame, chosen: Sequence[str], skipped: Mapping[str, str], context: Sequence[str]
) -> str:
    """One table per version: Spearman's rho of each measure in each group, a row per variant."""
    pooled = set(table.loc[table["pooled_rate_types"], "group"])
    lines = ["# Sensitivity of the H1 primary result", ""]
    lines += [f"- {line}" for line in context]
    lines += [
        "- Each cell is Spearman's rho with the policy rate; the change from the frozen "
        "lexicon is in brackets. Pearson's r is in the CSV.",
        "- Variants are built in memory and reported only; the frozen lexicon file is never "
        "edited, and no variant may replace it.",
        "- Groups marked **pooled** mix bank_rate and repo_rate. Net stance is secondary.",
    ]
    for version in VERSIONS:
        mine = table[[version_of(m) == version for m in table["measure"]]]
        lines += _version_table(mine, version, pooled, chosen, skipped)
    return "\n".join(lines) + "\n"


def _version_table(
    table: pd.DataFrame,
    version: str,
    pooled: set[str],
    chosen: Sequence[str],
    skipped: Mapping[str, str],
) -> list[str]:
    columns = list(dict.fromkeys(zip(table["group"], table["measure"], strict=True)))
    lines = [
        "",
        f"## {version}",
        "",
        "| variant | "
        + " | ".join(f"{g}{' **pooled**' if g in pooled else ''}: {m}" for g, m in columns)
        + " |",
        "|---|" + "---|" * len(columns),
    ]
    for label in chosen:
        rows = table[table["label"] == label].set_index(["group", "measure"])
        cells = []
        for key in columns:
            if key not in rows.index:
                cells.append("n/a")
                continue
            rho, change = rows.at[key, "spearman_rho"], rows.at[key, "spearman_change"]
            kind = rows["kind"].iloc[0]
            shown = _cell(rho) if kind == "baseline" else f"{_cell(rho)} ({change:+.3f})"
            cells.append(shown if math.isfinite(change) or kind == "baseline" else _cell(rho))
        lines.append(f"| {label} | " + " | ".join(cells) + " |")
    for label, reason in skipped.items():
        lines.append(f"| {label} | not built: {reason} |" + " |" * (len(columns) - 1))
    return lines

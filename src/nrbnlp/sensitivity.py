"""Sensitivity of the H1 primary result to the lexicon, without editing the lexicon file.

Every variant is built in memory from the frozen lexicon and is reported only, never fed
back into it (AGENTS.md section 1):

- window: R4's window_tokens set to each configured value. The engine uses the same
  window for anchors (S4), so the anchor distance moves with it.
- drop: each term left out in turn, whatever its role.

sensitivity.variants in config lists which are built: window and drop_one (decision 11
of notes/experiments/2026-10-18_decisions-before-freeze.md, which dropped the variant
that added the withheld_by_r1 terms back). It may also list uncertainty_excluding_risk,
an H2 variant (the fifth amendment of that log), which is no lexicon and is not built
here: scripts/11b_h2_excluding_risk.py runs it next to the H2 primary result.

Each variant scores every document and gives the H1 primary associations (Spearman and
Pearson of each measure with the policy rate, overall and within each rate_type era), for
both versions of every measure (all terms, and excluding rate terms, S12).
A variant's digest is the frozen lexicon's digest plus its label, so its scores can
never pass for the frozen ones.
"""

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace

import pandas as pd

from nrbnlp.h1 import associations
from nrbnlp.stance import VERSIONS, Lexicon, document_scores, version_of
from nrbnlp.stance_oos import MEASURES, SECONDARY

PRIMARY_COLUMNS = [
    "group", "pooled_rate_types", "measure", "version", "n", "spearman_rho", "pearson_r",
]  # fmt: skip


@dataclass(frozen=True)
class Variant:
    label: str
    kind: str  # baseline, window or drop (a table row may also be kind scope)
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


# The variants sensitivity.variants may list (decision 11 and the fifth amendment), and
# the kind each builds. Only the lexicon kinds are built here.
VARIANT_KINDS = {"window": "window", "drop_one": "drop", "uncertainty_excluding_risk": "h2"}
LEXICON_KINDS = ("window", "drop")


def build_variants(lexicon: Lexicon, names: Sequence[str], windows: Sequence[int]) -> list[Variant]:
    """The lexicon variants config lists, in its order; an unknown name raises ValueError.

    A listed H2 variant is known but not built: it is no lexicon.
    """
    unknown = [name for name in names if name not in VARIANT_KINDS]
    if unknown:
        raise ValueError(
            f"sensitivity.variants lists {unknown}; known variants: {', '.join(VARIANT_KINDS)}"
        )
    built = []
    for name in names:
        if VARIANT_KINDS[name] == "window":
            built += window_variants(lexicon, windows)
        elif VARIANT_KINDS[name] == "drop":
            built += drop_variants(lexicon)
    return built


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


# The step 4.2 check in the sensitivity table: H1's primary result in the other scope.
SCOPE_LABEL = "document scope"


def scope_rows(
    scores: pd.DataFrame, facts: pd.DataFrame, base: pd.DataFrame, scope: str
) -> pd.DataFrame:
    """The H1 primary rows of the frozen lexicon's scores in another scope, kind scope.

    scores are those 09 saved in that scope; changes are from base, the primary scope's
    rows. Not a lexicon variant: the lexicon is the frozen one, the segments differ.
    """
    return with_changes(primary(scores, facts), base).assign(
        label=SCOPE_LABEL, kind="scope", detail=f"every prose segment (scoring_scope {scope})"
    )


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


def summary_markdown(table: pd.DataFrame, chosen: Sequence[str], context: Sequence[str]) -> str:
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
        lines += _version_table(mine, version, pooled, chosen)
    return "\n".join(lines) + "\n"


def _version_table(
    table: pd.DataFrame, version: str, pooled: set[str], chosen: Sequence[str]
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
    return lines

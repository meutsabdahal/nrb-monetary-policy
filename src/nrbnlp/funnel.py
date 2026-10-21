"""RQ2: how far the frozen stance lexicon reaches into the statements, as a funnel.

For each statement, the segments that reach each stage on the way to a scored stance
hit, counted from the saved segmentation with the frozen lexicon (STAGES):

1. every segment, debris included;
2. prose segments;
3. segments in the scoring scope (nrbnlp.scope; the body in the primary scope);
4. of those, segments holding a stance term: any form of an instrument (two_way entry)
   or a one-way term, matched as the engine tokenises them, before blocked forms,
   anchors, hold words, negation or the other-central-bank rule. Direction words do not
   count: alone they can never score;
5. segments with a scored hit (one the engine does not void), all terms;
6. the same, excluding rate terms (S12).

Nothing is scored over or written over: stages 5 and 6 are the engine's hits in memory,
and each statement's hawkish and dovish segment counts from those hits must equal the
saved stance scores (mismatches), so the funnel describes the scores the analyses used.
"""

import math
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from nrbnlp import plotstyle as ps  # noqa: E402
from nrbnlp.lm_scoring import words  # noqa: E402
from nrbnlp.scope import PRIMARY_SCOPE, in_scope  # noqa: E402
from nrbnlp.stance import VERSIONS, Lexicon, segment_hits, versioned, without_rate_terms  # noqa: E402

STAGES = (
    "all_segments",
    "prose_segments",
    "scope_segments",
    "with_stance_term",
    "with_scored_hit",
    versioned("with_scored_hit", VERSIONS[1]),
)
# The saved stance score columns each statement's counts are checked against.
CHECKED = tuple(
    versioned(name, version)
    for version in VERSIONS
    for name in ("hawkish_segments", "dovish_segments")
)
TOTAL = "all_statements"


def stage_names(scope: str) -> dict[str, str]:
    """Each stage in plain words; the scope stage is named for the scope."""
    where = "Body" if scope == PRIMARY_SCOPE else "In-scope"
    return {
        "all_segments": "All segments",
        "prose_segments": "Prose segments",
        "scope_segments": f"{where} segments",
        "with_stance_term": "Containing a stance term",
        "with_scored_hit": "With a scored hit, all terms",
        versioned("with_scored_hit", VERSIONS[1]): "With a scored hit, excluding rate terms",
    }


def stance_forms(lexicon: Lexicon) -> list[tuple[str, ...]]:
    """Every form of every instrument and one-way term (no direction word), as the
    engine's token runs, without repeats."""
    return list(
        dict.fromkeys(
            tuple(words(form))
            for entry in lexicon.entries
            if entry.role != "direction"
            for form in entry.forms
        )
    )


def holds_form(tokens: Sequence[str], forms: Iterable[tuple[str, ...]]) -> bool:
    """Whether any form occurs in tokens as a run of whole tokens."""
    for form in forms:
        size = len(form)
        if size and any(tuple(tokens[i : i + size]) == form for i in range(len(tokens) - size + 1)):
            return True
    return False


def document_funnel(segments: pd.DataFrame, scope: str, lexicon: Lexicon) -> dict[str, Any]:
    """One statement's count at every stage, and its hawkish and dovish segment counts.

    segments has the SCOPE_COLUMNS of a segmentation output. The hawkish and dovish
    counts are those nrbnlp.stance.document_scores makes, named as in the scores, so
    that mismatches can compare them.
    """
    lexicons = {VERSIONS[0]: lexicon, VERSIONS[1]: without_rate_terms(lexicon)}
    forms = stance_forms(lexicon)
    chosen = in_scope(segments, scope)
    row: dict[str, Any] = {
        "all_segments": len(segments),
        "prose_segments": int(segments["is_prose"].astype(bool).sum()),
        "scope_segments": int(chosen.sum()),
        "with_stance_term": 0,
        **dict.fromkeys(STAGES[4:], 0),
        **dict.fromkeys(CHECKED, 0),
    }
    for text in segments.loc[chosen, "text"]:
        row["with_stance_term"] += holds_form(words(text), forms)
        for version, scoring in lexicons.items():
            live = [hit for hit in segment_hits(text, scoring) if not hit.voided]
            row[versioned("with_scored_hit", version)] += bool(live)
            hawkish = any(hit.stance == "hawkish" for hit in live)
            row[versioned("hawkish_segments", version)] += hawkish
            row[versioned("dovish_segments", version)] += any(
                hit.stance != "hawkish" for hit in live
            )
    return row


def with_total(funnel: pd.DataFrame) -> pd.DataFrame:
    """funnel with a last row, doc_id TOTAL, summing every stage over the statements."""
    total = {"doc_id": TOTAL, **{stage: int(funnel[stage].sum()) for stage in STAGES}}
    return pd.concat([funnel, pd.DataFrame([total])], ignore_index=True)


def mismatches(funnel: pd.DataFrame, scores: pd.DataFrame) -> list[str]:
    """Every statement whose counts differ from its saved stance scores, or is not in them.

    funnel holds document_funnel rows with doc_id; scores the saved stance scores, whose
    prose_segments is the count of scope segments.
    """
    saved = scores.set_index("doc_id")
    found = []
    for row in funnel.itertuples(index=False):
        if row.doc_id not in saved.index:
            found.append(f"{row.doc_id}: not in the stance scores")
            continue
        pairs = [("scope_segments", "prose_segments"), *((c, c) for c in CHECKED)]
        for mine, theirs in pairs:
            if int(getattr(row, mine)) != int(saved.loc[row.doc_id, theirs]):
                found.append(
                    f"{row.doc_id}: {mine} {getattr(row, mine)} but the scores have "
                    f"{theirs} {saved.loc[row.doc_id, theirs]}"
                )
    return found


def shares(total: Mapping[str, int]) -> dict[str, float]:
    """Each stage's count as a share of the stage before it (NaN for the first)."""
    out, previous = {}, None
    for stage in STAGES:
        count = total[stage]
        out[stage] = count / previous if previous else math.nan
        previous = count
    return out


def plot_funnel(total: Mapping[str, int], statements: int, scope: str, path: Path) -> None:
    """funnel_figure, saved to path."""
    figure = funnel_figure(total, statements, scope)
    ps.save(figure, path)
    plt.close(figure)


def funnel_figure(total: Mapping[str, int], statements: int, scope: str) -> plt.Figure:
    """Horizontal bars, one per stage from the top, each with its count and share.

    total maps every stage to its count over the statements. A bar is labelled at its
    end with the count and, after the first, its share of the stage above. The bars are
    violet, the excluding-rate-terms stage in its lighter tint.
    """
    names = stage_names(scope)
    share = shares(total)
    figure, grid = ps.figure(2.9)
    axis = grid[0, 0]
    ps.style_axis(axis, grid="none")
    top = max(total[stage] for stage in STAGES) or 1
    for k, stage in enumerate(STAGES):
        lighter = stage == versioned("with_scored_hit", VERSIONS[1])
        axis.barh(k, total[stage] - 1, left=1, height=0.6, zorder=2,
                  color=ps.LIGHTER[ps.NET] if lighter else ps.NET)  # fmt: skip
        text = f"{total[stage]:,}"
        if math.isfinite(share[stage]):
            text += f" ({100 * share[stage]:.1f}% of previous)"
        axis.annotate(text, (total[stage], k), xytext=(4, 0), textcoords="offset points",
                      va="center", ha="left", color=ps.SECONDARY,
                      fontsize=ps.TICK_SIZE)  # fmt: skip
    axis.set_yticks(range(len(STAGES)), [names[stage] for stage in STAGES])
    axis.tick_params(axis="y", length=0)
    axis.set_ylim(len(STAGES) - 0.5, -0.5)
    # A log scale, so that the scored stages, a few dozen segments among tens of
    # thousands, still show as bars. Every bar is labelled with its exact count, so the
    # x axis is left out, and the scale runs far enough right for the longest label.
    axis.set_xscale("log")
    axis.set_xlim(1, top * 300)
    axis.xaxis.set_visible(False)
    axis.spines["bottom"].set_visible(False)
    axis.set_title(f"Segments reaching each stage, all {statements} statements (log scale)",
                   loc="left", color=ps.INK)  # fmt: skip
    return figure

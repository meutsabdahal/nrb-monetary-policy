# Figure revision: colour roles, the stance-term funnel stage, PNG only, Word captions

- **Date:** 2026-10-21, all times +0545.
- **Question:**
  - Can the figures take the user's colour roles and the excluding-version style, with no numeric output changing beyond the funnel stage the user redefined?
  - How many body segments contain a stance term (an instrument or a one-way term, no direction word)?
- **Config hash:**
  - `f07c3135d4d4` (body), unchanged from `2026-10-21_thesis-figure-style.md`;
  - `507fad7dfa1a` for the document-scope reruns of 10 and 11 (`config/document_scope.yaml`, as written by `make document-scope`).
  - Lexicon sha256 `40b1dd07b762` (frozen).
- **Command:**
  - `uv run python scripts/09c_rq2_funnel.py`;
  - `uv run python scripts/10_h1.py` and `scripts/11_h2.py`, each with and without `--config config/document_scope.yaml`;
  - `uv run python scripts/15_thesis_outputs.py`.
- **Checks skipped, on the user's instruction:** the palette validator, the overlap checker and new tests. Existing tests that asserted the old behaviour (PDF output, the old colours, the old funnel stage) were updated.

## What changed (presentation, plus the one funnel stage)

- **Colour roles** (`nrbnlp.plotstyle`), the same in every figure and in both scopes:

  | role | colour |
  |---|---|
  | hawkish | `#2a78d6` |
  | dovish | `#eb6834` |
  | net stance | `#6250d6` |
  | LM uncertainty | `#199e70` |
  | shock statements | `#e34948` |
  | policy rate (context) | `#52514e` |

  The exploratory trend stays `#898781`.
- **The excluding-rate-terms version** is always the lighter tint of the same colour, with a dashed line and hollow markers. The tints are hawkish `#86b6ef`, dovish `#f39d79` and net stance `#a99fe9` (new, not validated). Era stays the marker's shape and a held-out statement a hollow marker.
- **Per figure:**
  - **Timeline:** (d) net stance is violet.
  - **Robustness:** the net-stance row is violet, and excluding dots are hollow.
  - **Agreement:** (a) violet points, (b) lighter and hollow violet, (c) green.
  - **Uncertainty chart:** the line and points are green and the shock statements red.
    - Each shock statement is named beside its point: "2015 earthquake", and "COVID-19" at each of its two statements.
    - The labels are placed clear of the plotted lines (new `avoid_lines` option of `nrbnlp.figures.point_labels`).
    - The y ticks are fixed at every 0.1 percentage point, so one decimal never repeats a label.
  - **Funnel:** violet bars, with the excluding-rate-terms bar in the lighter tint.
- **Hollow markers in the excluding version:** in a panel that shows only that version (scatter column 2, agreement (b)), every marker is hollow. Held-out statements cannot be told apart there; they still can in the all-terms panels.
- **Output:**
  - PNG only, at 300 dpi; `thesis_outputs.FORMATS` is `("png",)`.
  - The six figure PDFs were deleted (four were tracked).
- **Captions:** `reports/figures/captions.tex` was replaced by `reports/figures/captions.md`, plain text with one caption per figure, ready for Word, and then shortened. The user then deleted `captions.md` for now, so no caption file is committed, and the README and `docs/methods.md` no longer point to one.

## The funnel stage "Containing a stance term"

- **Definition:** a body segment holding any form of an instrument (two_way entry) or a one-way term, matched as whole token runs as the engine tokenises them, before blocked forms, anchors, hold words, negation and the other-central-bank rule. Direction words no longer count: alone they can never score. The column is now `with_stance_term`; it was `with_lexicon_form`.
- **Result (17 statements, body scope):**

| stage | count | share of the stage before |
|---|---|---|
| all segments | 35,967 | |
| prose segments | 9,608 | 26.7% |
| body segments | 5,619 | 58.5% |
| containing a stance term | 306 | 5.4% |
| with a scored hit, all terms | 65 | 21.2% |
| with a scored hit, excluding rate terms | 54 | 83.1% |

- **Before the change:** the stage counted 1,693 segments (any lexicon form, direction words included; `2026-10-21_thesis-figure-style.md`). The other five counts are unchanged.
- **Per statement:** the counts are in `reports/rq2_funnel.csv`. Every statement again reproduced its saved scope segments and hawkish and dovish segment counts in both versions.

## The funnel's recomputation for held-out statements: accepted by the user

On 2026-10-21 the user accepted that `scripts/09c_rq2_funnel.py` applies the frozen engine to the held-out (lexicon_test) statements in memory. The grounds are:

- **The lexicon is frozen:** sha256 `40b1dd07b762`, checked against every saved score, and `guard_held_out` passes.
- **It runs after step 8.10:** the one held-out scoring, logged in `2026-10-20_stance-oos-heldout.md`.
- **It writes no score:** the hits stay in memory, and only segment counts are written.
- **It matches the saved scores exactly:** the run refuses unless each statement's scope segments and hawkish and dovish segment counts, in both versions, equal the saved stance scores. All 17 matched.

It is not a second held-out test. It recounts, in more detail, the segments that the one scoring of step 8.10 already counted.

## Result

- **CSVs:** all 49 CSVs present before this work are byte identical (sha256 against the snapshot taken before it began), and so are the LaTeX tables. The only CSV that changed is `reports/rq2_funnel.csv`, in the redefined column.
- **Summaries:** the four H1 and H2 summaries differed only in their "Written" line and were restored from git. The H1 ones keep the earlier deletion of the stale "Figures:" line.
- **Figures:** every PNG was rendered and inspected, both scopes for 10 and 11.
- **Tests and lint:** the suite passes with warnings as errors (556 tests), and ruff check and format are clean.

## Decision

The new colour roles, the stance-term stage and PNG-only output are in place. Nothing is committed until the user has seen the figures.

## Caveats

- **Unvalidated colours:** the violet tint and the new roles were not run through the palette validator, on the user's instruction.
- **Not checked by the overlap checker:** the revised figures were inspected by eye only. Label placement itself still avoids markers, labels and, where asked, lines.
- **Held-out marking:** in the excluding-version panels, hollow markers no longer distinguish held-out statements.

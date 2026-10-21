# Thesis figures in one style, two new figures, and the RQ2 funnel

> Revised later the same day in `2026-10-21_figure-revision.md`: new colour roles, PNG only, captions in `captions.md`, and the funnel stage redefined as "Containing a stance term" (306, not 1,693).

- **Date:** 2026-10-21, all times +0545. The final renders ran from 08:40 to 08:44.
- **Question:**
  - Can every thesis figure be redrawn in one shared style, with two new figures (H1 scatter, RQ2 funnel), without changing any numeric output?
  - How many segments reach each stage from all segments to a scored stance hit?
- **Config hash:**
  - `f07c3135d4d4` (body). It differs from `5e80cc3a207a` by three new keys only: `stance.funnel`, `thesis.figures.h1_scatter` and `thesis.figures.funnel`. No threshold, split, lexicon term or setting changed.
  - `507fad7dfa1a` for the document-scope reruns of 10 and 11. They used `config/document_scope.yaml`, written by the same `sed` as `make document-scope`, which differs only in `scoring_scope: document`.
  - Lexicon sha256 `40b1dd07b762` (frozen).
- **Command:**
  - `uv run python scripts/09c_rq2_funnel.py` (new);
  - `uv run python scripts/10_h1.py` and `scripts/11_h2.py`, each with and without `--config config/document_scope.yaml`;
  - `uv run python scripts/15_thesis_outputs.py`.

## What changed (presentation only)

- **Style module `nrbnlp.plotstyle`**, used by every figure:
  - **Size and type:** 6.3 in wide; 9 pt DejaVu Sans with 8 pt ticks on white.
  - **Chrome:** hairline horizontal gridlines `#e1e0d9` and no vertical grid; no top or right spine; axis lines `#c3c2b7`; ink `#0b0b0b`, secondary `#52514e`.
  - **Marks:** lines 2 px, markers 8 px with a white ring (px = 0.75 pt).
  - **Fixed colour roles:**
    - hawkish `#2a78d6`, dovish and shock statements `#eb6834`;
    - neutral and trend `#898781`;
    - net stance and the policy rate `#52514e` (secondary ink).
  - **Marker encodings:** the marker's shape is the era (circle bank rate, square repo rate), and a hollow marker is a held-out (lexicon_test) statement.
  - **Labels:** Gregorian fiscal-year ticks with the Bikram Sambat year on a second line. Every second year is labelled, flat. Panel titles are short, with (a), (b), (c).
  - **Export:** a PDF with embedded TrueType fonts (`/FontFile2`, no Type 3) and no creation date, and a PNG at 300 dpi (1890 px wide).
- **The excluding-rate-terms version** takes the lighter step of its series' hue, never a new hue:
  - hawkish `#86b6ef`, dovish `#f39d79`, secondary `#a3a29b`, neutral `#adaca5`.
  - Where both versions share a panel, the excluding version is also dashed.
- **Redesigned:**
  - **H1 timeline:**
    - panels (a) policy rate with a thin era divider and the era names, (b) hawkish, (c) dovish (shared scale) and (d) net stance (secondary);
    - both versions overlaid in (b) to (d), and held-out statements hollow;
    - 10 and 15 now write one figure, not one per version.
  - **H2:**
    - y in percent of body words ("prose words" in the document scope), and the shock statements orange, named "2015 earthquake" and "COVID-19" above the data;
    - a light dashed least-squares line, named "Trend (exploratory)" in the legend. It is a guide for the eye: its coefficients are not reported. The legend holds the label because a direct label landed on the data line in the document-scope figure;
    - era by marker shape.
  - **Agreement:** the three scatters, with rho and n in a band at the top of each panel and the era by marker shape. Only the largest rank-gap statements (12's `top`) are named, each with a leader line.
  - **Robustness:**
    - the table image is replaced by a dot plot: one row per variant (the same rows as `table_robustness`), rho as a dot, a line at zero;
    - one panel per measure (rows) and group (columns: all statements, bank-rate era, repo-rate era);
    - all terms darker, excluding rate terms lighter, offset within the row.
- **New:**
  - **H1 scatter (`fig_h1_scatter`):**
    - policy rate against each intensity; rows hawkish and dovish, columns the versions;
    - rho and n read from `reports/h1_associations.csv` (all_documents, pooled across eras), so the figure states the H1 table's numbers;
    - only the highest and lowest intensity in a panel are named, and none when tied. It is built from the saved scores and the registry; nothing is rescored.
  - **RQ2 funnel (`fig_rq2_funnel`):** horizontal bars from `reports/rq2_funnel.csv`, each labelled with its count and its share of the stage before.
    - **Log axis:** the scored stages are about 0.2% of all segments and would not show on a linear axis.
    - **No x axis:** every bar carries its exact count, so the axis is left out.
- **Removed:** the per-version figure files `fig_stance_policy_rate_excluding_rate_terms.*`, `fig_robustness_excluding_rate_terms.*`, `h1_stance_rate_excluding_rate_terms.png` and `h1_stance_rate_document_excluding_rate_terms.png`.
- **Label placement (`nrbnlp.figures.point_labels`):**
  - a label without a leader may not sit nearer another marker than its own point;
  - labels keep 2 pt clear of each other;
  - a leader line may not cross a label, a marker or another leader;
  - every order of up to four labels is tried;
  - `leaders_only` (used by the agreement figure) always draws a leader;
  - point labels are kept out of the constrained layout.

## The RQ2 funnel (`scripts/09c_rq2_funnel.py`, `nrbnlp.funnel`)

- **Inputs:** the saved segments (`data/interim/*.segments.parquet`) and the saved stance scores only. No rate is read.
- **Guards:** it refuses unless:
  - the lexicon is frozen and every saved score has its digest;
  - `guard_held_out` passes.
- **Hits:** they are the frozen engine's (`segment_hits`) in memory. Nothing is written over a score.
- **Check against the saved scores:** the run refuses unless, for every statement, three counts equal the saved stance scores in both versions:
  - its scope segments equal the saved `prose_segments`;
  - its hawkish segments equal the saved hawkish segments;
  - its dovish segments equal the saved dovish segments.

  All 17 matched.
- **"Containing a lexicon form":** a body segment with any form of any entry (instrument, one-way term or direction word) as a run of whole tokens, matched as the engine tokenises them. This is counted before blocked forms, anchors, hold words, negation and the other-central-bank rule.

| stage | count, 17 statements | share of the stage before |
|---|---|---|
| all segments | 35,967 | |
| prose segments | 9,608 | 26.7% |
| body segments | 5,619 | 58.5% |
| containing a lexicon form | 1,693 | 30.1% |
| with a scored hit, all terms | 65 | 3.8% |
| with a scored hit, excluding rate terms | 54 | 83.1% |

- **Subset check:** the last stage is a subset of the one before. No body segment scores only without the rate terms (0 of 54), so "share of the stage before" is a true proportion.
- **Per statement:** the counts are in `reports/rq2_funnel.csv`, with a last row `all_statements`.

## Colour validation (dataviz `validate_palette.js`, against white)

- **Ordinal checks:** each lighter step against its base passes `--ordinal` (single hue, lightness step of 0.06 or more, light end at 2:1 or more):
  - `#86b6ef`/`#2a78d6` (2.11:1);
  - `#f39d79`/`#eb6834` (2.12:1);
  - `#a3a29b`/`#52514e` (2.56:1);
  - `#adaca5`/`#898781` (2.28:1).
- **Scatter checks:** `--pairs all` was run on each scatter's colour set. The H1 scatter and agreement panels each hold one colour. The neutral grays fail the chroma floor by design: they are the neutral role.
- **Trade-off (orange):** no step of `#eb6834` clears both the 15 normal-vision floor and 2:1 contrast on white. `#f39d79` keeps 2:1 at a normal-vision ΔE of about 12, and `#f4ad91` reaches ΔE 16 at 1.87:1. Contrast was kept. Where both dovish versions share a panel (timeline (c)), the dash and the legend carry the difference.

## Result

- **Overlaps:** `overlaps` finds none on any figure:
  - the six thesis figures;
  - the four diagnostic PNGs of 10 and 11 in both scopes, built by the same code.
- **Inspected:** every PNG was inspected as rendered.
- **Determinism:** a second run of 15 wrote byte-identical PDFs and PNGs.
- **CSVs:** all 49 CSVs present before the change (tracked reports and tables, and the local processed scores) are byte identical, checked by sha256 after the final renders. The LaTeX tables are unchanged too. The one new CSV is `reports/rq2_funnel.csv`, and a rerun of 09c wrote it byte for byte.
- **Summaries:**
  - 10 and 11 rewrote their four Markdown summaries. They differed only in the "Written" line (time and config hash), and the H1 ones also lacked the line naming the second per-version figure.
  - All four were restored from git to keep the provenance of the runs that produced their numbers, as in `2026-10-20_figure-overlaps.md`.
  - The obsolete "Figures:" line was then deleted from the two H1 summaries, because those files no longer exist.
- **Tests and lint:** the suite passes with warnings as errors, and ruff check and format are clean.
  - **New tests:** `tests/test_plotstyle.py`, `tests/test_funnel.py` (stage counts, the check against scores, the figure, the script and its refusal), and label-rule tests in `tests/test_figures.py`.
  - **Rewritten tests:** the H1, H2, agreement and robustness figure tests, for the new figures.
- **Captions:** draft LaTeX captions, one sentence of finding and one of how to read the figure, are in `reports/figures/captions.tex`. Every number in them was read from the saved reports.

## Decision

The figures use the shared style, and the H1 scatter and RQ2 funnel are added to 15, the Makefile (09c after 09), the README and `docs/methods.md`. Nothing is committed until the user has seen the figures.

## Caveats

- **The trend line is exploratory:**
  - it is a least-squares fit of uncertainty on fiscal-year position, drawn for orientation only;
  - the logged exploratory trend is Spearman's rho, -0.46 (`reports/h2_exploratory.md`);
  - the line's slope is not reported anywhere.
- **"Containing a lexicon form"** counts direction words, which are common, so this stage is wide by construction. Counting instruments and one-way terms only would narrow it: that is a one-line change, not made.
- **The funnel's log axis** shows stages that differ by orders of magnitude. Bar length is then not proportional to count, which the title states and the labels correct.
- **The H1 scatter pools both eras.** Its rho and n are the pooled H1 row, flagged pooled in the H1 table.
- **The orange version pair** is below the normal-vision floor (see the colour validation section above).
- **The overlap check** covers text against text, markers and the figure edge, not against lines. Lines were checked by eye, which found the H2 trend label on the data line and moved it to the legend.

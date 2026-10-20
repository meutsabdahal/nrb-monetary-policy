# Figure text overlaps fixed, presentation only (step 8.13, part B)

- **Date:** 2026-10-20, all times +0545. The reruns ran from 09:46:55 to 09:47:11.
- **Question:** Can every text overlap in the H1, H2, agreement and robustness figures, in both scopes, be removed without changing any numeric output?
- **Config hash:**
  - `0e2bdcae00f8` (body);
  - `f54c7621edf8` for the document-scope reruns, from a temporary copy of the config that differs only in `scoring_scope: document`. The copy was deleted after the runs, and `config/config.yaml` was not edited.
- **Command:**
  - `uv run python scripts/10_h1.py`, `scripts/11_h2.py` and `scripts/12_agreement.py`;
  - `uv run python scripts/10_h1.py --config config/document_scope.tmp.yaml`, and the same for `scripts/11_h2.py`.

## The faults

The overlaps seen by eye, and found again by the new check on the code committed before the fix:

- **H1, both versions:** the "bank_rate" era label sits on the 2071/72 rate point (8.0).
- **H1, excluding rate terms:** the legend overlaps the end of the middle-panel title.
- **H2:** the legend overlaps the title, and the "earthquake_2015" label sits on a point.
- **Agreement** (written by 15 only):
  - the labels mp_2075_76, mp_2080_81, mp_2082_83 and mp_2072_73 sit on other points;
  - the third panel's title runs out of the figure.
- **Robustness tables:** no overlap, before or after.

## The fix (presentation only)

- **`nrbnlp.figures`** (new):
  - `reserve_top` raises a panel's upper limit so that its top band holds no data;
  - `end_labels` moves line-end labels apart, with leader lines, when they would touch;
  - `point_labels` places each point label at the first offset (right, left, above, below, then farther with a leader line) that covers no marker and no other text and stays in the panel;
  - `overlaps` lists every text overlapping another text or a marker, or leaving the figure. Rotated tick labels are compared as drawn, not by their axis-aligned boxes;
  - `save` writes PDFs without a creation date, so a rerun gives the same bytes.
- **H1:** the rate_type names sit in a reserved band above the rate panel's data, and the intensity legend has its own row between the panel title and the plot.
- **H2:**
  - the legend has its own row under the title;
  - each shock's name is written once, centred over its statements, in a reserved band above the data;
  - the per-point labels are gone.
- **Agreement:**
  - each panel title takes three lines (measure, "against" the other, rho and n);
  - one legend sits above the panels;
  - the gap labels are placed by `point_labels`.
- **Structure:** each figure is built by a function that returns it (`timeline_figure`, `uncertainty_figure`, `agreement_figure`, `table_figure`), and the `plot_*` functions save it.
- **No data, scale, colour or mark changed.**
- **Tests:** 530 pass (warnings as errors), and ruff is clean. New tests:
  - `tests/test_figures.py`: the check finds text on text, text on a marker, text out of the figure, and flat but not 45° tick labels; crowded point labels and touching end labels come out clear; the reserved band; byte-identical PDFs;
  - a no-overlap test for each figure on synthetic data (H1 in both versions, H2, a crowded agreement figure, the robustness table).

## Result

- **Every figure checked.** `overlaps` on every figure, built from the saved inputs as 10, 11 and 15 build them, finds none:
  - H1 body and document, each in both versions;
  - H2 body and document;
  - agreement;
  - robustness in both versions.
- **Every figure inspected as rendered.** The six PNGs that 10 and 11 wrote, and the agreement and robustness figures rendered by the same code into the scratchpad, show no overlap.
- **Numeric outputs:**
  - **CSVs:** every CSV written by 10, 11 and 12 in either scope is byte identical to the committed one (`git status` lists none). The 13 files are `h1_associations`, `h1_leave_one_out`, `h1_direction_means`, `h2_effects` and `h2_leave_one_out` (body and document), plus `agreement`, `agreement_documents` and `agreement_sentences`.
  - **Summaries:** each of the five Markdown summaries differed in exactly one line, its "Written" line (time and config hash). All five were restored from git, so they keep the provenance of the runs that produced their numbers.
- **Changed:** only the six PNG figures under `reports/figures/`.
- **12 writes no figure.** The agreement figure is written by 15 (part C).

## Decision

The figures are fixed and committed. The numbers are untouched.

## Caveats

- **What the check covers.** It covers text against text, markers and the figure edge, not text against a line segment. The reserved bands keep labels off the lines in H1 and H2, and the agreement figure has no lines.
- **Restored summaries.** Restoring them means their "Written" line names the earlier run, not this re-render. The numbers in them are those of that earlier run, which this run reproduced exactly.

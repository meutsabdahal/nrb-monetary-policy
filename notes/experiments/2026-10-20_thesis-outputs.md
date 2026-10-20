# Thesis tables and figures, checked against their sources (step 8.13, part C)

- **Date:** 2026-10-20, all times +0545. 15 ran from 09:52:40 to 09:52:52, and again, after the fix below, from 09:55:19 to 09:55:30.
- **Question:** Does `scripts/15_thesis_outputs.py` build every thesis table and figure, and does each table hold exactly what its source CSV holds?
- **Config hash:** `0e2bdcae00f8` (body scope). Lexicon sha256 `40b1dd07b762` (frozen).
- **Command:** `uv run python scripts/15_thesis_outputs.py`, twice. The first run found the fault fixed below.

## Result

### Outputs

- **Tables:** 8, each as CSV and LaTeX in `reports/tables/`:
  - `table_corpus`, `table_stance_oos`;
  - `table_h1_primary`, `table_h1_exploratory`, `table_h1_direction_means`;
  - `table_h2`, `table_agreement`, `table_robustness`.

  `table_mt_check` was left out, as designed: the translation check was dropped (decision 10).
- **Figures:** 6, each as PDF and PNG in `reports/figures/`:
  - `fig_stance_policy_rate` and `fig_stance_policy_rate_excluding_rate_terms`;
  - `fig_uncertainty_shocks`;
  - `fig_agreement`;
  - `fig_robustness` and `fig_robustness_excluding_rate_terms`.

### The tables against their sources

A scratchpad script (`check_tables.py`) rebuilt each table's expected rows from its source, independently of 15's code, and compared every cell:

| table | source | rows | after the fix |
|---|---|---|---|
| table_corpus | stance scores, LM scores, registry | 17 | every cell matches |
| table_stance_oos | `reports/stance_oos.csv`, one row per fit outside leave-one-out | 36 | every cell matches |
| table_h1_primary | `reports/h1_associations.csv`, target policy_rate | 18 | every cell matches |
| table_h1_exploratory | the same, target next_rate_change_bp | 18 | every cell matches |
| table_h1_direction_means | `reports/h1_direction_means.csv` | 54 | every cell matches |
| table_h2 | `reports/h2_effects.csv` | 6 | every cell matches |
| table_agreement | `reports/agreement.csv` | 3 | every cell matches |
| table_robustness | `reports/sensitivity.csv`: the rows `reports/sensitivity.md` shows (frozen lexicon, document scope, windows 8, 12, 16, the five largest drops), both versions | 20 | every cell matches |

- **The LaTeX tables:** each `.tex` has the same rows as its CSV, and every cell is the CSV value as `latex_table` formats it (three decimals, yes/no, "--" for a missing value, escaped text). Captions label every p-value diagnostic and mark the exploratory tables.

### The fault found and fixed

- **What the first run gave.** 382 cells differed from their sources in the last digits, for example `0.0865070235842402` against `0.08650702358424028`. The largest relative difference was 2.2e-13. Every row, column and label was right, and `table_corpus` matched exactly.
- **The cause.** 15 read its inputs with pandas' default float parser, which does not read every float back exactly.
- **The fix.** `nrbnlp.thesis_outputs.read_report` reads them with `float_precision="round_trip"`, and 15 uses it for every input. No other script changed, so no other output moved.
- **The tests:**
  - a float the default parser changes is read exactly;
  - in the end-to-end project, `table_agreement.csv` is byte for byte its source.

  Ruff is clean.
- **After the fix,** every cell of every table matches its source.

### The figures

- **Reproducible.** Both runs gave byte-identical files, PDF and PNG; PDFs hold no creation date since part B.
- **Byte copies of inspected figures.** Each PNG is byte identical to a figure inspected in part B:
  - `fig_stance_policy_rate*` are `h1_stance_rate*`;
  - `fig_uncertainty_shocks` is `h2_uncertainty`;
  - `fig_agreement` and both `fig_robustness*` are the part B scratchpad renders.
- **Inspected here.** Both robustness tables were viewed again as rendered: no overlap. `fig_agreement.pdf` renders as its PNG, with embedded text.

## Decision

The thesis tables and figures exist, and each table holds exactly its source's values.

## Caveats

- **15 writes the body scope only.** Its tables leave out the H2 risk-family variant, the exploratory H2 analyses and the document-scope results other than the robustness row. Those are in `reports/` (`h2_excluding_risk.md`, `h2_exploratory.md`, `*_document.*`).
- **`table_stance_oos`** takes each fit's pooled flag from the fit's first row, as the source's rows of one fit all carry the same fit.

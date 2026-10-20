# Two limitations from the step 8.12 results (step 8.13, part A)

- **Date:** 2026-10-20.
- **Question:** Which of the step 8.12 results does the thesis state as limitations?
- **Config hash:** `0e2bdcae00f8` (unchanged; nothing was run).
- **Command:** none. `notes/limitations.md` was edited by hand on the user's instruction.

## Result

A new section, "H1 and H2 results", holds two entries:
- **20. The H1 primary correlations are not robust.** Their sign reverses with the document scope, with window 8, and with single direction-word drops. The figures come from `reports/sensitivity.md`: for example, pooled hawkish rho is 0.393 in the body and -0.279 in the document scope, and repo_rate hawkish is 0.451 with "increase" and -0.222 without it.
- **21. The H2 contrast is confounded with a downward time trend.** LM uncertainty has rho -0.456 with the fiscal year. The shock statements show no consistent rise against their neighbours: -0.00146, -0.00006 and +0.00122. Both figures are labelled exploratory (`reports/h2_exploratory.md`).

Every figure was copied from the cited outputs and logs; none was recomputed.

## Decision

Both are stated limitations. Nothing else in the file changed.

## Caveats

- **Entry 20 lists examples only.** The full set of variants is in `reports/sensitivity.csv`.
- **Entry 21's figures are exploratory.** They were conceived after the H2 result had been seen.

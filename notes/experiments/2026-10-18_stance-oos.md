# Stance against the policy rate: development fit and held-out residuals (code only)

- **Date:** 2026-10-18 (code written and tested; refused run at 09:04:23 +0545)
- **Question:** Does each stance measure (hawkish intensity, dovish intensity, and net stance as a secondary figure) track policy_rate?
  - Fitted on lexicon_dev only (Spearman and a linear fit), with every lexicon_test document predicted and its residual given in development residual standard deviations.
  - Also fitted on all documents together and leave-one-out, within each rate_type.
  - bank_rate and repo_rate are never pooled without a flag.
- **Config hash:** `a4b5c3d421ae`. The `stance` section gained `scores`, `oos_report` and `oos_summary`.

## Status: no result exists yet

The script cannot produce a result yet, and it refuses as it should. Two things block it:

1. **The lexicon has no terms and is not frozen.** Step 3.4 is waiting on the user's decisions on condition nouns (open item 2), hold words (10) and the tie rule (11). The audit and R6 come after those. "Score all documents" includes lexicon_test, and G3 and AGENTS.md section 6 allow held-out documents to be scored only once, with the frozen lexicon. Running this script on the frozen lexicon is that one scoring.
2. **The registry's policy facts are blank** (open item 9). `policy_rate` and `rate_type` are empty in all 17 rows. They are entered by hand from NRB sources. The script never fills or guesses one.

## Code

- **`src/nrbnlp/stance_oos.py`:**
  - **`fit(x, y)`:**
    - It gives Spearman's rho and the least-squares line `measure = intercept + slope x policy_rate`, using `scipy.stats.linregress` and `spearmanr`.
    - The residual SD is `sqrt(SSR / (n - 2))`. It also reports r squared and both p-values.
    - Pairs with an undefined measure are dropped, since net stance is NaN without hits.
    - With fewer than 3 documents, or a policy_rate that never varies, everything is NaN and a note says why. Three is the minimum for a residual SD with two parameters, not a tuned threshold.
    - With a constant measure, rho and the p-values are NaN.
  - **`rate_table(registry, doc_ids)`:** it reads policy_rate and rate_type for each document. A blank or non-numeric policy_rate, a rate_type outside `bank_rate, repo_rate`, or a document missing from the registry is reported, never filled.
  - **`oos_table(documents)`:** one row per document per fit, for every design, rate group and measure.
    - `dev_to_test`: the fit on lexicon_dev. Each lexicon_dev document gets its in-sample residual (role `fitted`), and each lexicon_test document is predicted (role `held_out`) and its residual given in development residual SDs.
    - `all`: one fit on every document, with each document's in-sample residual.
    - `loo`: each document predicted by a fit on all the others, in that fit's residual SDs.
    - **Rate groups:** each rate_type alone, plus `all_rate_types` when the documents have both types. A row is flagged `pooled_rate_types` when its fit documents and predicted document span both types, so only rows that actually mix them are flagged.
    - **Columns:** design, rate_group, pooled_rate_types, measure, secondary, role, doc_id, split, rate_type, policy_rate, observed, predicted, residual, residual_sd_units, fit_n, fit_slope, fit_intercept, fit_residual_sd, fit_r_squared, fit_slope_p_diagnostic, fit_spearman_rho, fit_spearman_p_diagnostic, fit_note, document_note.
    - **p-values:** every p-value column ends in `_p_diagnostic`.
  - **`summary_markdown(table, context)`:** the short summary for `reports/stance_oos.md`, in three tables (one row per fit, the lexicon_test residuals, and a leave-one-out summary). It states that every p-value is diagnostic only, labels each p column "(diagnostic)", marks pooled rows **pooled**, and says that net stance is secondary.
- **`src/nrbnlp/stance.py`:** new `guard_replacement`, the part of G3 that was not yet in code. It refuses to replace held-out scores already saved with a different lexicon sha256.
- **`scripts/09_stance_oos.py`, in this order:**
  1. Refuses if the lexicon has no terms.
  2. Refuses if any document is lexicon_test and the lexicon is not frozen (`guard_held_out`). Both checks run before the registry is opened, so no rate is read while the lexicon can still change.
  3. Then reads the registry and refuses, listing every problem and scoring nothing, unless every segmented document has a valid policy_rate and rate_type.
  4. Refuses to replace held-out scores made with another lexicon.
  5. Only then scores every segmented document (S1 to S10) and writes `data/processed/stance_scores.csv`, with split and lexicon sha256 per document.
  6. Writes `reports/stance_oos.csv` and `reports/stance_oos.md`. Documents without segments (mp_2066_67, mp_2068_69) are left out and named.
- **Tests:** `tests/test_stance_oos.py` has 19 tests, all on synthetic documents and rates. It covers:
  - **Fits:**
    - a hand-computed fit: x = 1..4 and y = 3, 5, 8, 9 give slope 2.1, intercept 1.0, residual SD sqrt(0.35) and rho 1
    - too few documents, a constant rate, undefined measures dropped, and a constant measure
  - **Designs:**
    - a held-out residual of -1.5 / sqrt(0.35) SDs
    - the dev fit unchanged when a held-out value changes
    - the all-documents fit
    - leave-one-out checked against fits on the rest
  - **Labels:**
    - net stance marked secondary
    - one rate type never flagged
    - both types split, with only mixing rows flagged
    - all p columns named diagnostic
    - the summary labels
    - the rate_table problems
  - **The script end to end on a temporary project:**
    - unfrozen lexicon refused with the registry reader patched to fail
    - no terms refused
    - blank rates refused with nothing written
    - a full run writing scores, report and summary
    - held-out scores from another lexicon never replaced

  `tests/test_stance.py` gained one test for `guard_replacement`. The full suite has 253 tests, all passing with warnings as errors, and ruff is clean.

## Command

```
uv run python scripts/09_stance_oos.py
```

Exit 1: `data/stance_lexicon/hawkish_dovish.yaml has no terms: derive and freeze it first`. Nothing was scored, no rate was read, and none of the three outputs exists. The code was committed after this refused run as `4fa87df` (09:05:36 +0545).

## Design choices (made before any result; the user may change any of them before the first real run)

1. **Which way the fit runs.** "Fit net stance and each intensity against policy_rate" is read as the measure on policy_rate: the measure is the outcome. Residuals are in measure units, then in SDs. This fits a measurement study, where the question is whether the text measure follows the rate, not a forecast of the rate. The reverse fit is a small change.
2. **Leave-one-out runs over all documents** in each rate group, not only lexicon_dev.
3. **Spearman is computed on each fit's own documents only**, on lexicon_dev for `dev_to_test`. No separate Spearman on the lexicon_test documents alone was asked for, and none is reported.
4. **A residual is always in units of the residual SD of the fit that predicted it**: the development SD for held-out documents, and the fit-on-the-rest SD for leave-one-out.
5. **`all_rate_types` exists only when both types occur.** Otherwise it would repeat the single group.

## Caveats

- **Rate types and the two periods.** If lexicon_dev and lexicon_test documents differ in rate_type, the within-type `dev_to_test` fits cannot predict the held-out documents of the other type. Those documents are then predicted only in the flagged `all_rate_types` rows. Whether this happens depends on the registry entries, which do not exist yet.
- **Small samples.** lexicon_dev has 7 segmented documents. Split by rate_type, a group may have fewer than 3 and then has no fit.
- **What the replacement guard covers.** It protects scores on disk only. If the lexicon were unfrozen, edited and the scores file deleted, only this log and git history would show it. The protection there is the rule itself.
- **Net stance** is a secondary figure (S9) and undefined for a document without hits. Such documents drop out of its fits.

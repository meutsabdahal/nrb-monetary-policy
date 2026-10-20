# Held-out stance test (step 8.10)

- **Run:** `uv run python scripts/09_stance_oos.py`, once, on 2026-10-20 from 08:36:16 to 08:36:26 +0545, exit 0.
- **Settings:**
  - config `5e80cc3a207a`;
  - lexicon sha256 `40b1dd07b762` (frozen, tag `lexicon-v1-frozen`);
  - scoring_scope `body`.
- **Sources:**
  - Written by hand from the outputs of that run: `reports/stance_oos.csv` (612 rows) and `data/processed/stance_scores.csv` (17 statements).
  - The script's own summary is `reports/stance_oos.md`.
  - Nothing here was recomputed.
- **Every p-value on this page is diagnostic only, not a test.** The samples are a handful of yearly statements, and those statements are not independent of each other.
- **Measures:** hawkish and dovish intensity are the measures, in segments per 100 body prose segments. Net stance, (hawkish - dovish) / (hawkish + dovish) hits, is secondary (S9).
- **Pooled rows:** rows marked **pooled** fit or predict bank_rate and repo_rate statements together, two different instruments.
- **Fits:** each measure is fitted on policy_rate (percent). A residual is observed minus predicted. It is given in the residual SD of the fit that predicted it: the development fit's SD for lexicon_test statements, and the SD of the fit on the rest for leave-one-out.

## Checks before the run (all passed)

| check | result |
|---|---|
| tag `lexicon-v1-frozen` exists | yes, on `fc8ca44` |
| lexicon digest matches config | `nrbnlp.stance.load_lexicon` gives `40b1dd07b762`, which is `stance.frozen_lexicon_sha256`; `frozen: true`, 30 entries; `git diff lexicon-v1-frozen -- data/stance_lexicon/` is empty, and the `stance` section of config is unchanged since the tag |
| scoring_scope is body | `scoring_scope: body` |
| `splits.lexicon_derivation_docs` unchanged | `git diff c1a4c61 HEAD -- config/config.yaml` is empty (`c1a4c61` pinned the list) |
| registry validator passes | `scripts/01b_validate_registry.py`: "checked data/registry/corpus_registry.csv: 17 rows", OK |

No stance scores and no `stance_oos` output existed before the run.

## Statements in each group

| group | rate_type | statements | n |
|---|---|---|---|
| lexicon_dev, in the development fit | bank_rate | mp_2066_67, mp_2067_68, mp_2069_70, mp_2070_71, mp_2071_72, mp_2072_73 | 6 |
| lexicon_dev, in the development fit | repo_rate | mp_2075_76 | 1 |
| lexicon_dev, skipped | repo_rate | mp_2073_74 | 1 |
| lexicon_test | bank_rate | mp_2068_69 | 1 |
| lexicon_test | repo_rate | mp_2074_75, mp_2076_77, mp_2077_78, mp_2078_79, mp_2079_80, mp_2080_81, mp_2081_82, mp_2082_83 | 8 |

**Skipped: mp_2073_74, which has no level.**
- Its rate_status is `no_fixed_rate`. The registry gives the reason: "The statement names the two-week repo rate as its policy rate but sets it as the interbank rate plus 200 basis points, with no level (p. 11)."
- It was scored, and its stance figures are below, but no fit uses it and it has no residual.
- It still has rows in `reports/stance_oos.csv`, with document_note "no fixed policy rate".
- As 09 first wrote it, `reports/stance_oos.md` counted it in "lexicon_dev repo_rate 2" and in its leave-one-out "documents" column (10 repo_rate, 17 pooled). On 2026-10-20 the summary was rewritten from the saved table, without rescoring, and now counts only statements with a level: lexicon_dev repo_rate 1, and 9 and 16 in leave-one-out. It names mp_2073_74 apart (`notes/experiments/2026-10-20_stance-oos-summary-counts.md`).

**Other statements:**
- None was unavailable or unsegmented.
- mp_2074_75 has rate_status `change_undefined`. This leaves only its rate change and direction blank, and its level (5.0) is defined, so every fit below uses it.
- mp_2066_67 is lexicon_dev and in the development fit, but took no part in deriving the lexicon (it is not in `splits.lexicon_derivation_docs`).

How many statements each fit uses:

| rate group | lexicon_dev fit | lexicon_test predicted | all documents | leave-one-out residuals |
|---|---|---|---|---|
| bank_rate | 6 | 1 (mp_2068_69) | 7 | 7 |
| repo_rate | no fit: 1 statement with a level, fewer than 3 | none of the 8 | 9 | 9 |
| all_rate_types **pooled** | 7 | 9 | 16 | 16 |

## Scores

The two versions (S12): all terms, and excluding the rate terms (bank rate, policy rate). Hits are hawkish / dovish.

| statement | split | rate_type | policy_rate | body prose segments | hawkish | dovish | net | hits | hawkish, excl. | dovish, excl. | net, excl. | hits, excl. |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| mp_2066_67 | dev | bank | 6.5 | 537 | 0.559 | 0.372 | 0.000 | 3 / 3 | 0.559 | 0.372 | 0.000 | 3 / 3 |
| mp_2067_68 | dev | bank | 7.0 | 490 | 0.408 | 0.612 | -0.143 | 3 / 4 | 0.408 | 0.612 | -0.143 | 3 / 4 |
| mp_2068_69 | test | bank | 7.0 | 435 | 0.460 | 0.690 | 0.000 | 3 / 3 | 0.460 | 0.690 | 0.000 | 3 / 3 |
| mp_2069_70 | dev | bank | 8.0 | 417 | 0.240 | 0.719 | -0.600 | 1 / 4 | 0.240 | 0.719 | -0.600 | 1 / 4 |
| mp_2070_71 | dev | bank | 8.0 | 274 | 0.730 | 1.460 | -0.333 | 2 / 4 | 0.730 | 1.460 | -0.333 | 2 / 4 |
| mp_2071_72 | dev | bank | 8.0 | 305 | 0.984 | 0.000 | 1.000 | 4 / 0 | 0.984 | 0.000 | 1.000 | 4 / 0 |
| mp_2072_73 | dev | bank | 7.0 | 313 | 0.639 | 0.639 | 0.333 | 4 / 2 | 0.639 | 0.639 | 0.333 | 4 / 2 |
| mp_2073_74 | dev | repo | none | 337 | 0.297 | 0.297 | 0.333 | 4 / 2 | 0.297 | 0.297 | 0.333 | 4 / 2 |
| mp_2074_75 | test | repo | 5.0 | 341 | 0.000 | 0.587 | -1.000 | 0 / 5 | 0.000 | 0.587 | -1.000 | 0 / 5 |
| mp_2075_76 | dev | repo | 5.0 | 264 | 0.379 | 0.758 | -0.333 | 1 / 2 | 0.379 | 0.758 | -0.333 | 1 / 2 |
| mp_2076_77 | test | repo | 4.5 | 245 | 0.408 | 1.224 | -0.429 | 2 / 5 | 0.408 | 0.816 | -0.333 | 2 / 4 |
| mp_2077_78 | test | repo | 3.0 | 322 | 0.311 | 0.932 | -0.667 | 1 / 5 | 0.311 | 0.621 | -0.600 | 1 / 4 |
| mp_2078_79 | test | repo | 3.5 | 277 | 0.722 | 0.361 | -0.200 | 2 / 3 | 0.722 | 0.361 | -0.200 | 2 / 3 |
| mp_2079_80 | test | repo | 7.0 | 265 | 0.755 | 0.755 | -0.200 | 2 / 3 | 0.377 | 0.377 | -0.333 | 1 / 2 |
| mp_2080_81 | test | repo | 6.5 | 279 | 1.075 | 1.792 | -0.273 | 4 / 7 | 0.358 | 1.075 | -0.429 | 2 / 5 |
| mp_2081_82 | test | repo | 5.0 | 253 | 0.395 | 0.791 | -0.500 | 1 / 3 | 0.395 | 0.395 | -0.333 | 1 / 2 |
| mp_2082_83 | test | repo | 4.5 | 265 | 0.377 | 0.755 | -0.333 | 1 / 2 | 0.377 | 0.000 | 1.000 | 1 / 0 |

No hit was negated in either version.

**Where the two versions differ:**
- Every statement from mp_2066_67 to mp_2075_76 has the same figures in both versions, and so does mp_2078_79.
- The versions differ only in mp_2076_77, mp_2077_78, mp_2079_80, mp_2080_81, mp_2081_82 and mp_2082_83, all of them lexicon_test and repo_rate.
- The hawkish figures differ only in mp_2079_80 and mp_2080_81; in the other four, only the dovish figures differ.
- The figures are the same in lexicon_dev even though lexicon_dev has one rate-term hit: "bank rate" in mp_2067_68, segment 367, the R6 worksheet row judged y. Without the rate terms, "refinance rate" in the same segment takes the same direction word ("increased") and is also scored hawkish (see Caveats).

## lexicon_dev fit (the same in both versions)

| rate group | measure | n | intercept | slope | r squared | Spearman rho | Spearman p (diagnostic) | slope p (diagnostic) | residual SD |
|---|---|---|---|---|---|---|---|---|---|
| bank_rate | hawkish_intensity | 6 | -0.048 | 0.087 | 0.050 | 0.278 | 0.594 | 0.672 | 0.282 |
| bank_rate | dovish_intensity | 6 | -0.738 | 0.185 | 0.065 | 0.370 | 0.470 | 0.625 | 0.521 |
| bank_rate | net_stance (secondary) | 6 | 0.179 | -0.018 | 0.000 | -0.278 | 0.594 | 0.968 | 0.631 |
| repo_rate | every measure | 1 | n/a | n/a | n/a | n/a | n/a | n/a | n/a (fewer than 3 statements with a value) |
| all_rate_types **pooled** | hawkish_intensity | 7 | -0.060 | 0.088 | 0.150 | 0.374 | 0.408 | 0.391 | 0.252 |
| all_rate_types **pooled** | dovish_intensity | 7 | 0.502 | 0.021 | 0.003 | 0.019 | 0.968 | 0.911 | 0.484 |
| all_rate_types **pooled** | net_stance (secondary) | 7 | -0.735 | 0.102 | 0.044 | -0.057 | 0.904 | 0.651 | 0.572 |

In-sample residuals of the development statements, in the fit's residual SDs (both versions):

| statement | bank_rate: hawkish | dovish | net | **pooled**: hawkish | dovish | net |
|---|---|---|---|---|---|---|
| mp_2066_67 | 0.16 | -0.18 | -0.09 | 0.18 | -0.55 | 0.12 |
| mp_2067_68 | -0.53 | 0.11 | -0.31 | -0.59 | -0.08 | -0.22 |
| mp_2069_70 | -1.43 | -0.04 | -1.00 | -1.61 | 0.10 | -1.20 |
| mp_2070_71 | 0.31 | 1.38 | -0.58 | 0.34 | 1.63 | -0.73 |
| mp_2071_72 | 1.21 | -1.42 | 1.53 | 1.35 | -1.39 | 1.60 |
| mp_2072_73 | 0.29 | 0.16 | 0.45 | 0.33 | -0.02 | 0.61 |
| mp_2075_76 | (repo_rate) | | | -0.01 | 0.31 | -0.19 |

## lexicon_test residuals, in development residual SDs

**Within rate type.** mp_2068_69 (bank_rate) is the only lexicon_test statement with a within-type prediction. Its residuals are the same in both versions:
- hawkish -0.35;
- dovish 0.26;
- net -0.08.

The 8 repo_rate lexicon_test statements have no within-type prediction, because the repo_rate development fit does not exist.

**Pooled (all_rate_types), every row flagged pooled:**

| statement | rate_type | hawkish | dovish | net | hawkish, excl. | dovish, excl. | net, excl. |
|---|---|---|---|---|---|---|---|
| mp_2068_69 | bank | -0.38 | 0.08 | 0.03 | -0.38 | 0.08 | 0.03 |
| mp_2074_75 | repo | -1.51 | -0.04 | -1.36 | -1.51 | -0.04 | -1.36 |
| mp_2076_77 | repo | 0.29 | 1.30 | -0.27 | 0.29 | 0.45 | -0.10 |
| mp_2077_78 | repo | 0.42 | 0.76 | -0.42 | 0.42 | 0.11 | -0.30 |
| mp_2078_79 | repo | 1.88 | -0.44 | 0.31 | 1.88 | -0.44 | 0.31 |
| mp_2079_80 | repo | 0.79 | 0.22 | -0.32 | -0.71 | -0.56 | -0.55 |
| mp_2080_81 | repo | 2.24 | 2.38 | -0.36 | -0.61 | 0.90 | -0.63 |
| mp_2081_82 | repo | 0.06 | 0.38 | -0.48 | 0.06 | -0.44 | -0.19 |
| mp_2082_83 | repo | 0.16 | 0.33 | -0.10 | 0.16 | -1.23 | 2.23 |

Pooled residuals beyond 1 and 2 SDs, of 9:

| version | measure | beyond 1 SD | beyond 2 SDs |
|---|---|---|---|
| all terms | hawkish | 3: mp_2074_75, mp_2078_79, mp_2080_81 | 1: mp_2080_81 |
| all terms | dovish | 2: mp_2076_77, mp_2080_81 | 1: mp_2080_81 |
| all terms | net | 1: mp_2074_75 | 0 |
| excluding rate terms | hawkish | 2: mp_2074_75, mp_2078_79 | 0 |
| excluding rate terms | dovish | 1: mp_2082_83 | 0 |
| excluding rate terms | net | 2: mp_2074_75, mp_2082_83 | 1: mp_2082_83 |

## All documents

| rate group | version | measure | n | intercept | slope | r squared | Spearman rho | Spearman p (diagnostic) | slope p (diagnostic) | residual SD |
|---|---|---|---|---|---|---|---|---|---|---|
| bank_rate | both (identical) | hawkish | 7 | -0.171 | 0.101 | 0.069 | 0.231 | 0.618 | 0.568 | 0.255 |
| bank_rate | both (identical) | dovish | 7 | -0.571 | 0.165 | 0.055 | 0.386 | 0.393 | 0.612 | 0.469 |
| bank_rate | both (identical) | net (secondary) | 7 | 0.115 | -0.011 | 0.000 | -0.272 | 0.554 | 0.978 | 0.564 |
| repo_rate | all terms | hawkish | 9 | -0.084 | 0.118 | 0.229 | 0.451 | 0.223 | 0.193 | 0.293 |
| repo_rate | all terms | dovish | 9 | 0.244 | 0.131 | 0.162 | 0.098 | 0.801 | 0.283 | 0.404 |
| repo_rate | all terms | net (secondary) | 9 | -0.728 | 0.060 | 0.086 | 0.288 | 0.453 | 0.445 | 0.264 |
| repo_rate | excluding rate terms | hawkish | 9 | 0.535 | -0.034 | 0.055 | -0.218 | 0.573 | 0.544 | 0.190 |
| repo_rate | excluding rate terms | dovish | 9 | 0.278 | 0.057 | 0.052 | 0.196 | 0.614 | 0.553 | 0.327 |
| repo_rate | excluding rate terms | net (secondary) | 9 | -0.122 | -0.033 | 0.006 | -0.191 | 0.622 | 0.841 | 0.571 |
| all_rate_types **pooled** | all terms | hawkish | 16 | 0.138 | 0.065 | 0.145 | 0.393 | 0.132 | 0.146 | 0.266 |
| all_rate_types **pooled** | all terms | dovish | 16 | 0.820 | -0.007 | 0.001 | -0.170 | 0.528 | 0.922 | 0.444 |
| all_rate_types **pooled** | all terms | net (secondary) | 16 | -1.044 | 0.136 | 0.242 | 0.446 | 0.083 | 0.053 | 0.404 |
| all_rate_types **pooled** | excluding rate terms | hawkish | 16 | 0.187 | 0.046 | 0.105 | 0.308 | 0.246 | 0.221 | 0.223 |
| all_rate_types **pooled** | excluding rate terms | dovish | 16 | 0.293 | 0.050 | 0.050 | 0.192 | 0.476 | 0.406 | 0.367 |
| all_rate_types **pooled** | excluding rate terms | net (secondary) | 16 | -0.550 | 0.068 | 0.042 | 0.189 | 0.483 | 0.445 | 0.542 |

## Leave-one-out

Each statement is predicted by a fit on all the others in its rate group. "Slope sign kept" means every leave-one-out slope has the sign of the all-documents slope.

| rate group | version | measure | statements | slope, lowest to highest | slope sign kept | largest residual (SDs) | beyond 2 SDs |
|---|---|---|---|---|---|---|---|
| bank_rate | both (identical) | hawkish | 7 | -0.036 to 0.261 | no | -3.89, mp_2069_70 | 2 |
| bank_rate | both (identical) | dovish | 7 | -0.120 to 0.464 | no | -4.15, mp_2071_72 | 2 |
| bank_rate | both (identical) | net (secondary) | 7 | -0.399 to 0.241 | no | 6.17, mp_2071_72 | 1 |
| repo_rate | all terms | hawkish | 9 | 0.046 to 0.175 | yes | -2.48, mp_2074_75 | 3 |
| repo_rate | all terms | dovish | 9 | 0.004 to 0.253 | yes | 3.77, mp_2080_81 | 1 |
| repo_rate | all terms | net (secondary) | 9 | 0.026 to 0.106 | yes | -4.47, mp_2074_75 | 1 |
| repo_rate | excluding rate terms | hawkish | 9 | -0.063 to 0.011 | no | -3.17, mp_2074_75 | 2 |
| repo_rate | excluding rate terms | dovish | 9 | -0.021 to 0.146 | no | -2.28, mp_2082_83 | 2 |
| repo_rate | excluding rate terms | net (secondary) | 9 | -0.124 to 0.011 | no | 5.35, mp_2082_83 | 1 |
| all_rate_types **pooled** | all terms | hawkish | 16 | 0.045 to 0.094 | yes | 2.37, mp_2080_81 | 3 |
| all_rate_types **pooled** | all terms | dovish | 16 | -0.050 to 0.040 | no | 3.08, mp_2080_81 | 3 |
| all_rate_types **pooled** | all terms | net (secondary) | 16 | 0.077 to 0.177 | yes | 3.78, mp_2071_72 | 2 |
| all_rate_types **pooled** | excluding rate terms | hawkish | 16 | 0.019 to 0.076 | yes | 2.72, mp_2071_72 | 3 |
| all_rate_types **pooled** | excluding rate terms | dovish | 16 | 0.003 to 0.093 | yes | 3.05, mp_2070_71 | 2 |
| all_rate_types **pooled** | excluding rate terms | net (secondary) | 16 | 0.006 to 0.121 | yes | 3.31, mp_2082_83 | 2 |

## What the run shows

1. **Within rate type, the held-out test has one statement.**
   - mp_2068_69 is within 0.35 development SDs on every measure, in both versions.
   - The other 8 lexicon_test statements are repo_rate. The repo_rate development set has one statement with a level (mp_2075_76), so those 8 are predicted only by the pooled fit.
2. **The development fits show no clear relation to the policy rate level.**
   - In bank_rate (n 6), |rho| is at most 0.370 and r squared at most 0.065.
   - In the pooled fit (n 7), r squared is at most 0.150.
   - Every diagnostic p-value of the development fits is 0.391 or above.
   - With slopes this flat, a held-out residual says how far a statement is from the development statements, more than how far it is from a prediction made from the rate. Small held-out residuals therefore do not show that stance follows the rate.
3. **In the repo_rate period, the rate terms carry the positive hawkish slope.** In the all-documents repo_rate fit:
   - hawkish intensity has slope 0.118 (rho 0.451) with all terms, and -0.034 (rho -0.218) without the rate terms;
   - net stance has slope 0.060 with all terms, and -0.033 without;
   - every leave-one-out hawkish slope is positive with all terms, but they run from -0.063 to 0.011 without them.
4. **The strongest figure in the table is pooled.**
   - It is the all-documents net stance with all terms: slope 0.136, rho 0.446, slope p 0.053 (diagnostic), Spearman p 0.083 (diagnostic).
   - It pools the two instruments, and net stance is secondary.
   - Without the rate terms it is slope 0.068 and rho 0.189.
5. **The bank_rate fits rest on single statements.**
   - Every bank_rate leave-one-out slope changes sign depending on which statement is left out.
   - The largest leave-one-out residual is mp_2071_72's net stance, 6.17 SDs. Its 4 hawkish hits and no dovish hit give a net of 1.000.

## Caveats

- **Very few scored segments.**
  - A statement has 0 to 3 hawkish segments and 0 to 5 dovish segments, among 245 to 537 body prose segments.
  - One segment moves an intensity by 0.19 to 0.41 per 100 prose segments.
  - Net stance rests on 3 to 11 hits per statement with all terms, and on 1 hit for mp_2082_83 without the rate terms.
- **Small, dependent samples.** The fits use 6 to 16 statements, yearly and not independent; the p-values are diagnostic only.
- **Two instruments in the pooled rows.** The rows that predict the repo_rate lexicon_test statements all pool bank_rate and repo_rate.
- **The excluding-rate-terms version re-pairs direction words.**
  - In mp_2067_68 segment 367, without "bank rate", "refinance rate" takes "increased" and is scored hawkish.
  - The same statement says the refinance rate was reduced to 7 percent (segment 381, an R6 row judged y as dovish).
  - The R6 worksheet holds the all-terms hit in segment 367; the excluding-version hit is not a worksheet row and has not been judged.
  - Nothing was changed: the lexicon is frozen, and this is for the user to decide.
- **Counts that included mp_2073_74.** The generated `reports/stance_oos.md` first counted mp_2073_74 (no level) in its documents line and its leave-one-out "documents" column. Fixed on 2026-10-20 without rescoring (`notes/experiments/2026-10-20_stance-oos-summary-counts.md`).
- **Held out once.** The lexicon_test statements were scored once, with the frozen lexicon. No other analysis script was run. These have not been run:
  - the step 4.2 document-scope run of 09;
  - 10_h1.py;
  - any held-out sensitivity variant (`sensitivity.allow_held_out_variants` is false).

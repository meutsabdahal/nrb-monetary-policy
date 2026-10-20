# Step 8.12: sensitivity, the document scope and the H2 risk variant (part C)

- **Date:** 2026-10-20, all times +0545:
  - code and config committed as `18c7f1e` before any part C run;
  - 09, 10 and 11 in the document scope from 09:21:34 to 09:22:05;
  - 14 from 09:22:17;
  - 11b from 09:27:54 to 09:27:56.
- **Question:** How sensitive are the primary results? The planned checks are:
  1. the R4 window (8, 12, 16) and each term dropped, for H1's primary result in both stance versions;
  2. every prose segment (the document scope, step 4.2) against the body, for 09, H1 and H2;
  3. H2 with uncertainty excluding RISK, RISKS and RISKY, the variant declared in the fifth amendment.
- **Config hash:**
  - `3cc741e17e98` for 14 and 11b, in the body scope;
  - `6882cef8081f` for the document-scope runs, with `scoring_scope: document` set for them and set back to `body` straight after. `git diff` of config was then empty against `18c7f1e`.
- **Commands:**
  - `uv run python scripts/09_stance_oos.py`, `scripts/10_h1.py` and `scripts/11_h2.py`, with `scoring_scope: document`;
  - `uv run python scripts/14_sensitivity.py`
  - `uv run python scripts/11b_h2_excluding_risk.py`

## The permission and the code

- **The permission:** `sensitivity.allow_held_out_variants: true`, set on the user's instruction for this step. Decision 11 of the decision log made this choice on 2026-10-18, before the freeze (2026-10-19): held-out variants are allowed once 09 has run and been logged, which happened on 2026-10-20 (`2026-10-20_stance-oos-heldout.md`). The config comment says so.
- **The code (`18c7f1e`), written before any of these runs:**
  - `scripts/11b_h2_excluding_risk.py`, with functions in `nrbnlp.h2`.
    - It recounts each statement's uncertainty words from its segments and refuses unless the recount reproduces the LM scores.
    - It drops `sensitivity.risk_family` and compares shock with stable statements as 11 does: the same lists, checks, bootstrap and leave-one-out.
    - It runs only while `sensitivity.variants` lists the variant.
  - **14:** in the body scope, a "document scope" row with H1's primary result on 09's document-scope scores. It refuses unless they carry the frozen digest, are in the document scope, cover the same statements, and are reproduced by rescoring.
  - **`robustness_table`** (15) shows that row after the frozen lexicon.
  - **H2's summary** was refactored; it renders the committed `reports/h2_summary.md` byte for byte.
  - 515 tests pass, and ruff is clean.

## Guards

No guard refused, and none was changed:
- **09 in the document scope** needs body scores made with this lexicon; it passed.
- **14:**
  - the lexicon is frozen;
  - the permission is set;
  - rescoring reproduces the body scores and the document-scope scores;
  - the rates are filled in.
- **11 and 11b:** the shock lists are confirmed and complete. In 11b, the recount reproduces `total_words` and `uncertainty_count` for all 17 statements.
- **Body outputs untouched:** checksums of the body outputs of 09, 10 and 11, taken before the document-scope runs, matched afterwards.

## Result

**Every p-value is diagnostic only.** Rows marked **pooled** mix bank_rate and repo_rate.

### 1. Window and drop-one (`reports/sensitivity.md`, `reports/sensitivity.csv`)

H1 primary Spearman's rho. The change from the frozen lexicon is in brackets; "excl." is the excluding-rate-terms version.

| variant | pooled hawkish | pooled net | bank_rate hawkish | bank_rate dovish | repo_rate hawkish | repo_rate net | repo_rate net, excl. |
|---|---|---|---|---|---|---|---|
| frozen lexicon (window 12) | 0.393 | 0.446 | 0.231 | 0.386 | 0.451 | 0.288 | -0.191 |
| window 8 | 0.297 (-0.095) | 0.327 (-0.119) | 0.231 (0) | 0.386 (0) | 0.090 (-0.361) | -0.270 (-0.557) | -0.616 (-0.425) |
| window 16 | 0.411 (+0.018) | 0.546 (+0.100) | 0.116 (-0.116) | 0.386 (0) | 0.451 (0) | 0.386 (+0.099) | -0.107 (+0.084) |
| without increase | 0.156 (-0.237) | 0.250 (-0.196) | 0.694 (+0.463) | 0.386 (0) | -0.222 (-0.673) | -0.356 (-0.644) | -0.470 (-0.278) |
| without reduce | 0.423 (+0.030) | 0.540 (+0.094) | 0.231 (0) | -0.270 (-0.656) | 0.451 (0) | 0.192 (-0.095) | -0.176 (+0.015) |
| without outright sale | 0.167 (-0.225) | 0.218 (-0.228) | -0.309 (-0.540) | 0.386 (0) | 0.451 (0) | 0.288 (0) | -0.191 (0) |
| without standing liquidity facility | 0.393 (0) | 0.297 (-0.149) | 0.231 (0) | 0.270 (-0.116) | 0.451 (0) | 0.249 (-0.039) | -0.054 (+0.138) |
| without reverse repo | 0.553 (+0.160) | 0.570 (+0.123) | 0.386 (+0.154) | 0.154 (-0.231) | 0.684 (+0.233) | 0.588 (+0.300) | 0.209 (+0.400) |

- The five drops shown are the ones that move an intensity's rho most, over both versions (decision 12, choice 20). All 30 are in the CSV.
- **The direction words "increase" and "reduce" carry the most.** Without "increase", the repo_rate hawkish rho goes from 0.451 to -0.222. Without "reduce", the bank_rate dovish rho goes from 0.386 to -0.270.
- **The window matters in the repo_rate era:** at 8 tokens, the repo_rate hawkish rho is 0.090 against 0.451.
- **Several primary correlations change sign under a single drop or window.** The H1 primary result is not robust to the lexicon's details.

### 2. Body against document

**H1 primary Spearman's rho**, from the document-scope row of the sensitivity table. It equals `reports/h1_associations_document.csv` on all 18 group and measure pairs.

| group | measure | body, all terms | document, all terms | body, excl. | document, excl. |
|---|---|---|---|---|---|
| all **pooled** (16) | hawkish | 0.393 | -0.279 | 0.308 | -0.310 |
| all **pooled** (16) | dovish | -0.170 | -0.148 | 0.192 | 0.267 |
| all **pooled** (16) | net (secondary) | 0.446 | 0.009 | 0.189 | -0.333 |
| bank_rate (7) | hawkish | 0.231 | -0.579 | 0.231 | -0.501 |
| bank_rate (7) | dovish | 0.386 | 0.231 | 0.386 | 0.231 |
| bank_rate (7) | net (secondary) | -0.272 | -0.424 | -0.272 | -0.428 |
| repo_rate (9) | hawkish | 0.451 | -0.094 | -0.218 | -0.494 |
| repo_rate (9) | dovish | 0.098 | 0.136 | 0.196 | 0.136 |
| repo_rate (9) | net (secondary) | 0.288 | -0.139 | -0.191 | -0.601 |

- **Every hawkish correlation is negative in the document scope.** Pooled hawkish goes from 0.393 to -0.279, and bank_rate hawkish from 0.231 to -0.579.
- **The smallest document-scope diagnostic p-value** is repo_rate net stance excluding rate terms: rho -0.601, Spearman p 0.087 (diagnostic). Every Pearson p is 0.122 or above.
- **In the document scope the rate terms score in lexicon_dev too.** mp_2066_67's hawkish intensity is 0.882 with them and 0.772 without, so the two versions differ there, unlike in the body.

**09 in the document scope** (`reports/stance_oos_document.md`):
- **lexicon_dev fit:**
  - bank_rate (n 6): hawkish slope -0.190, rho -0.617 (Spearman p 0.192, diagnostic).
  - pooled (n 7): hawkish rho -0.767, Spearman p 0.044 and slope p 0.021 (both diagnostic).
  - repo_rate: no fit, as in the body.
- **mp_2068_69, the only within-type held-out statement:**
  - all terms: hawkish -0.39, dovish 0.78, net -0.46 development SDs;
  - excluding rate terms: -1.00, 0.78, -0.62.
- **Pooled held-out residuals** reach -5.88 SDs (mp_2082_83, hawkish). With a negative development slope, the low repo rates predict high hawkish intensity.

**H2 in the document scope** (`reports/h2_summary_document.md`), uncertainty_prop:

| comparison | body d (interval) | document d (interval) | document leave-one-out d |
|---|---|---|---|
| all_shocks | -0.73 (-1.96 to -0.01) | -0.62 (-1.65 to 0.02) | -0.89 to -0.46, no flip |
| earthquake_2015 | -1.03 (-2.24 to -0.49) | -0.69 (-1.65 to -0.17) | -0.96 to -0.61, no flip |
| covid_2020_21 | -0.54 (-1.68 to 0.21) | -0.54 (-1.61 to 0.16) | -0.85 to -0.20, no flip |

Modal confidence (descriptive): shock 0.977, stable 0.940.

### 3. H2 without the risk family (`reports/h2_excluding_risk.md`), body

- **How many words go.** RISK, RISKS and RISKY are 182 of the 599 uncertainty words (0.304). Per statement the share runs from 0.000 (mp_2076_77) to 0.520 (mp_2082_83). In the shock statements it is 0.263 (mp_2072_73), 0.421 (mp_2077_78) and 0.250 (mp_2078_79).

| comparison | primary d (interval) | variant d (interval) | variant leave-one-out d | flipped by |
|---|---|---|---|---|
| all_shocks | -0.73 (-1.96 to -0.01) | -0.63 (-1.54 to 0.20) | -0.98 to -0.38 | none |
| earthquake_2015 | -1.03 (-2.24 to -0.49) | -0.82 (-1.50 to -0.38) | -1.00 to -0.75 | none |
| covid_2020_21 | -0.54 (-1.68 to 0.21) | -0.50 (-1.55 to 0.51) | -1.06 to 0.08 | mp_2077_78 |

- **d stays below zero in every comparison.** Without mp_2077_78, the COVID group is mp_2078_79 alone, and d is +0.08.
- **The all-shocks interval now spans zero** (-1.54 to 0.20).

## Decision

- The sensitivity, document-scope and variant results stand as recorded.
- The H2 sign holds in every scope and variant: shock statements are less uncertain than stable ones on LM's list.
- H1's primary correlations depend on the scope, the window and single direction words.
- No threshold, split, lexicon term, shock list or guard was changed after seeing a result.

## Caveats

- **Held-out scoring outside the frozen lexicon's one primary scoring.**
  - 14 rescored the lexicon_test statements with variant lexicons, under the user's permission.
  - 14 also rescored them with the frozen lexicon in the document scope, to check the saved scores.
  - 09 scored them in the document scope, the planned step 4.2 check (decision 7).
- **What the document scope adds.** It includes headings, contents, back matter and table rows (`2026-10-18_body-scope.md`). The body is the primary scope.
- **Small, dependent samples.** p-values are diagnostic, and the shock groups have 1 and 2 statements.
- **The document-scope figures** (`h1_stance_rate_document*.png`, `h2_uncertainty_document.png`) were written but not inspected. They use the same plotting code as the body figures, whose overlaps are noted in `2026-10-20_h1.md` and `2026-10-20_h2.md`.
- **The drop-one ranking** uses the intensities only, not net stance (decision 12, choice 20).

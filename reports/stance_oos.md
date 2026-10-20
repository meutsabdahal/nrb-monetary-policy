# Stance against the policy rate

- Rewritten 2026-10-20 08:52 +0545 by scripts/09b_stance_oos_summary.py from reports/stance_oos.csv, as scripts/09_stance_oos.py wrote it; nothing was scored again. Config `5e80cc3a207a`, lexicon sha256 `40b1dd07b762` (frozen).
- Documents with a level: lexicon_dev bank_rate 6, lexicon_dev repo_rate 1, lexicon_test bank_rate 1, lexicon_test repo_rate 8; no level, so in no fit and without a residual: mp_2073_74.
- Each measure is fitted against policy_rate; residuals are observed minus predicted measure, in residual SDs of the fit that predicted them.
- Scoring scope: body (nrbnlp.scope; scoring_scope in config).
- Every measure is reported in two versions (S12): all terms, and excluding rate terms (names ending in _excluding_rate_terms), scored again without the rate_term entries (bank rate, policy rate).
- **Every p-value below is diagnostic only**, not a test: the samples are a handful of yearly statements, which are not independent of each other.
- Hawkish and dovish intensity are the measures; net stance is secondary (S9).
- Rows marked **pooled** fit or predict bank_rate and repo_rate documents together, two different instruments.

## Fits on lexicon_dev (dev_to_test) and on all documents (all)

| design | rate group | measure | n | slope | Spearman rho | Spearman p (diagnostic) | slope p (diagnostic) | residual SD | note |
|---|---|---|---|---|---|---|---|---|---|
| dev_to_test | bank_rate | hawkish_intensity | 6 | 0.087 | 0.278 | 0.594 | 0.672 | 0.282 |  |
| all | bank_rate | hawkish_intensity | 7 | 0.101 | 0.231 | 0.618 | 0.568 | 0.255 |  |
| dev_to_test | bank_rate | dovish_intensity | 6 | 0.185 | 0.370 | 0.470 | 0.625 | 0.521 |  |
| all | bank_rate | dovish_intensity | 7 | 0.165 | 0.386 | 0.393 | 0.612 | 0.469 |  |
| dev_to_test | bank_rate | net_stance | 6 | -0.018 | -0.278 | 0.594 | 0.968 | 0.631 |  |
| all | bank_rate | net_stance | 7 | -0.011 | -0.272 | 0.554 | 0.978 | 0.564 |  |
| dev_to_test | bank_rate | hawkish_intensity_excluding_rate_terms | 6 | 0.087 | 0.278 | 0.594 | 0.672 | 0.282 |  |
| all | bank_rate | hawkish_intensity_excluding_rate_terms | 7 | 0.101 | 0.231 | 0.618 | 0.568 | 0.255 |  |
| dev_to_test | bank_rate | dovish_intensity_excluding_rate_terms | 6 | 0.185 | 0.370 | 0.470 | 0.625 | 0.521 |  |
| all | bank_rate | dovish_intensity_excluding_rate_terms | 7 | 0.165 | 0.386 | 0.393 | 0.612 | 0.469 |  |
| dev_to_test | bank_rate | net_stance_excluding_rate_terms | 6 | -0.018 | -0.278 | 0.594 | 0.968 | 0.631 |  |
| all | bank_rate | net_stance_excluding_rate_terms | 7 | -0.011 | -0.272 | 0.554 | 0.978 | 0.564 |  |
| dev_to_test | repo_rate | hawkish_intensity | 1 | n/a | n/a | n/a | n/a | n/a | fewer than 3 documents with a value |
| all | repo_rate | hawkish_intensity | 9 | 0.118 | 0.451 | 0.223 | 0.193 | 0.293 |  |
| dev_to_test | repo_rate | dovish_intensity | 1 | n/a | n/a | n/a | n/a | n/a | fewer than 3 documents with a value |
| all | repo_rate | dovish_intensity | 9 | 0.131 | 0.098 | 0.801 | 0.283 | 0.404 |  |
| dev_to_test | repo_rate | net_stance | 1 | n/a | n/a | n/a | n/a | n/a | fewer than 3 documents with a value |
| all | repo_rate | net_stance | 9 | 0.060 | 0.288 | 0.453 | 0.445 | 0.264 |  |
| dev_to_test | repo_rate | hawkish_intensity_excluding_rate_terms | 1 | n/a | n/a | n/a | n/a | n/a | fewer than 3 documents with a value |
| all | repo_rate | hawkish_intensity_excluding_rate_terms | 9 | -0.034 | -0.218 | 0.573 | 0.544 | 0.190 |  |
| dev_to_test | repo_rate | dovish_intensity_excluding_rate_terms | 1 | n/a | n/a | n/a | n/a | n/a | fewer than 3 documents with a value |
| all | repo_rate | dovish_intensity_excluding_rate_terms | 9 | 0.057 | 0.196 | 0.614 | 0.553 | 0.327 |  |
| dev_to_test | repo_rate | net_stance_excluding_rate_terms | 1 | n/a | n/a | n/a | n/a | n/a | fewer than 3 documents with a value |
| all | repo_rate | net_stance_excluding_rate_terms | 9 | -0.033 | -0.191 | 0.622 | 0.841 | 0.571 |  |
| dev_to_test | all_rate_types **pooled** | hawkish_intensity | 7 | 0.088 | 0.374 | 0.408 | 0.391 | 0.252 |  |
| all | all_rate_types **pooled** | hawkish_intensity | 16 | 0.065 | 0.393 | 0.132 | 0.146 | 0.266 |  |
| dev_to_test | all_rate_types **pooled** | dovish_intensity | 7 | 0.021 | 0.019 | 0.968 | 0.911 | 0.484 |  |
| all | all_rate_types **pooled** | dovish_intensity | 16 | -0.007 | -0.170 | 0.528 | 0.922 | 0.444 |  |
| dev_to_test | all_rate_types **pooled** | net_stance | 7 | 0.102 | -0.057 | 0.904 | 0.651 | 0.572 |  |
| all | all_rate_types **pooled** | net_stance | 16 | 0.136 | 0.446 | 0.083 | 0.053 | 0.404 |  |
| dev_to_test | all_rate_types **pooled** | hawkish_intensity_excluding_rate_terms | 7 | 0.088 | 0.374 | 0.408 | 0.391 | 0.252 |  |
| all | all_rate_types **pooled** | hawkish_intensity_excluding_rate_terms | 16 | 0.046 | 0.308 | 0.246 | 0.221 | 0.223 |  |
| dev_to_test | all_rate_types **pooled** | dovish_intensity_excluding_rate_terms | 7 | 0.021 | 0.019 | 0.968 | 0.911 | 0.484 |  |
| all | all_rate_types **pooled** | dovish_intensity_excluding_rate_terms | 16 | 0.050 | 0.192 | 0.476 | 0.406 | 0.367 |  |
| dev_to_test | all_rate_types **pooled** | net_stance_excluding_rate_terms | 7 | 0.102 | -0.057 | 0.904 | 0.651 | 0.572 |  |
| all | all_rate_types **pooled** | net_stance_excluding_rate_terms | 16 | 0.068 | 0.189 | 0.483 | 0.445 | 0.542 |  |

## lexicon_test residuals, in development residual SDs

| doc_id | rate group | hawkish_intensity | dovish_intensity | net_stance | hawkish_intensity_excluding_rate_terms | dovish_intensity_excluding_rate_terms | net_stance_excluding_rate_terms |
|---|---|---|---|---|---|---|---|
| mp_2068_69 | bank_rate | -0.35 | 0.26 | -0.08 | -0.35 | 0.26 | -0.08 |
| mp_2074_75 | repo_rate | n/a | n/a | n/a | n/a | n/a | n/a |
| mp_2076_77 | repo_rate | n/a | n/a | n/a | n/a | n/a | n/a |
| mp_2077_78 | repo_rate | n/a | n/a | n/a | n/a | n/a | n/a |
| mp_2078_79 | repo_rate | n/a | n/a | n/a | n/a | n/a | n/a |
| mp_2079_80 | repo_rate | n/a | n/a | n/a | n/a | n/a | n/a |
| mp_2080_81 | repo_rate | n/a | n/a | n/a | n/a | n/a | n/a |
| mp_2081_82 | repo_rate | n/a | n/a | n/a | n/a | n/a | n/a |
| mp_2082_83 | repo_rate | n/a | n/a | n/a | n/a | n/a | n/a |
| mp_2068_69 | all_rate_types **pooled** | -0.38 | 0.08 | 0.03 | -0.38 | 0.08 | 0.03 |
| mp_2074_75 | all_rate_types **pooled** | -1.51 | -0.04 | -1.36 | -1.51 | -0.04 | -1.36 |
| mp_2076_77 | all_rate_types **pooled** | 0.29 | 1.30 | -0.27 | 0.29 | 0.45 | -0.10 |
| mp_2077_78 | all_rate_types **pooled** | 0.42 | 0.76 | -0.42 | 0.42 | 0.11 | -0.30 |
| mp_2078_79 | all_rate_types **pooled** | 1.88 | -0.44 | 0.31 | 1.88 | -0.44 | 0.31 |
| mp_2079_80 | all_rate_types **pooled** | 0.79 | 0.22 | -0.32 | -0.71 | -0.56 | -0.55 |
| mp_2080_81 | all_rate_types **pooled** | 2.24 | 2.38 | -0.36 | -0.61 | 0.90 | -0.63 |
| mp_2081_82 | all_rate_types **pooled** | 0.06 | 0.38 | -0.48 | 0.06 | -0.44 | -0.19 |
| mp_2082_83 | all_rate_types **pooled** | 0.16 | 0.33 | -0.10 | 0.16 | -1.23 | 2.23 |

## Leave-one-out

| rate group | measure | documents with a level | slope, lowest to highest | largest absolute residual (SDs) |
|---|---|---|---|---|
| bank_rate | hawkish_intensity | 7 | -0.036 to 0.261 | 3.89 |
| bank_rate | dovish_intensity | 7 | -0.120 to 0.464 | 4.15 |
| bank_rate | net_stance | 7 | -0.399 to 0.241 | 6.17 |
| bank_rate | hawkish_intensity_excluding_rate_terms | 7 | -0.036 to 0.261 | 3.89 |
| bank_rate | dovish_intensity_excluding_rate_terms | 7 | -0.120 to 0.464 | 4.15 |
| bank_rate | net_stance_excluding_rate_terms | 7 | -0.399 to 0.241 | 6.17 |
| repo_rate | hawkish_intensity | 9 | 0.046 to 0.175 | 2.48 |
| repo_rate | dovish_intensity | 9 | 0.004 to 0.253 | 3.77 |
| repo_rate | net_stance | 9 | 0.026 to 0.106 | 4.47 |
| repo_rate | hawkish_intensity_excluding_rate_terms | 9 | -0.063 to 0.011 | 3.17 |
| repo_rate | dovish_intensity_excluding_rate_terms | 9 | -0.021 to 0.146 | 2.28 |
| repo_rate | net_stance_excluding_rate_terms | 9 | -0.124 to 0.011 | 5.35 |
| all_rate_types **pooled** | hawkish_intensity | 16 | 0.045 to 0.094 | 2.37 |
| all_rate_types **pooled** | dovish_intensity | 16 | -0.050 to 0.040 | 3.08 |
| all_rate_types **pooled** | net_stance | 16 | 0.077 to 0.177 | 3.78 |
| all_rate_types **pooled** | hawkish_intensity_excluding_rate_terms | 16 | 0.019 to 0.076 | 2.72 |
| all_rate_types **pooled** | dovish_intensity_excluding_rate_terms | 16 | 0.003 to 0.093 | 3.05 |
| all_rate_types **pooled** | net_stance_excluding_rate_terms | 16 | 0.006 to 0.121 | 3.31 |

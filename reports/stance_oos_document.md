# Stance against the policy rate

- Written 2026-10-20 09:21 +0545 by scripts/09_stance_oos.py; config `6882cef8081f`, lexicon sha256 `40b1dd07b762` (frozen).
- Documents with a level: lexicon_dev bank_rate 6, lexicon_dev repo_rate 1, lexicon_test bank_rate 1, lexicon_test repo_rate 8; no level, so in no fit and without a residual: mp_2073_74.
- Each measure is fitted against policy_rate; residuals are observed minus predicted measure, in residual SDs of the fit that predicted them.
- Scoring scope: document (nrbnlp.scope; scoring_scope in config).
- Every measure is reported in two versions (S12): all terms, and excluding rate terms (names ending in _excluding_rate_terms), scored again without the rate_term entries (bank rate, policy rate).
- **Every p-value below is diagnostic only**, not a test: the samples are a handful of yearly statements, which are not independent of each other.
- Hawkish and dovish intensity are the measures; net stance is secondary (S9).
- Rows marked **pooled** fit or predict bank_rate and repo_rate documents together, two different instruments.

## Fits on lexicon_dev (dev_to_test) and on all documents (all)

| design | rate group | measure | n | slope | Spearman rho | Spearman p (diagnostic) | slope p (diagnostic) | residual SD | note |
|---|---|---|---|---|---|---|---|---|---|
| dev_to_test | bank_rate | hawkish_intensity | 6 | -0.190 | -0.617 | 0.192 | 0.160 | 0.164 |  |
| all | bank_rate | hawkish_intensity | 7 | -0.181 | -0.579 | 0.174 | 0.122 | 0.149 |  |
| dev_to_test | bank_rate | dovish_intensity | 6 | 0.165 | 0.339 | 0.510 | 0.485 | 0.320 |  |
| all | bank_rate | dovish_intensity | 7 | 0.128 | 0.231 | 0.618 | 0.546 | 0.303 |  |
| dev_to_test | bank_rate | net_stance | 6 | -0.221 | -0.432 | 0.392 | 0.467 | 0.409 |  |
| all | bank_rate | net_stance | 7 | -0.192 | -0.424 | 0.343 | 0.465 | 0.374 |  |
| dev_to_test | bank_rate | hawkish_intensity_excluding_rate_terms | 6 | -0.145 | -0.525 | 0.285 | 0.243 | 0.157 |  |
| all | bank_rate | hawkish_intensity_excluding_rate_terms | 7 | -0.121 | -0.501 | 0.252 | 0.282 | 0.154 |  |
| dev_to_test | bank_rate | dovish_intensity_excluding_rate_terms | 6 | 0.165 | 0.339 | 0.510 | 0.485 | 0.320 |  |
| all | bank_rate | dovish_intensity_excluding_rate_terms | 7 | 0.128 | 0.231 | 0.618 | 0.546 | 0.303 |  |
| dev_to_test | bank_rate | net_stance_excluding_rate_terms | 6 | -0.197 | -0.432 | 0.392 | 0.521 | 0.415 |  |
| all | bank_rate | net_stance_excluding_rate_terms | 7 | -0.158 | -0.428 | 0.338 | 0.557 | 0.385 |  |
| dev_to_test | repo_rate | hawkish_intensity | 1 | n/a | n/a | n/a | n/a | n/a | fewer than 3 documents with a value |
| all | repo_rate | hawkish_intensity | 9 | -0.034 | -0.094 | 0.811 | 0.757 | 0.375 |  |
| dev_to_test | repo_rate | dovish_intensity | 1 | n/a | n/a | n/a | n/a | n/a | fewer than 3 documents with a value |
| all | repo_rate | dovish_intensity | 9 | 0.054 | 0.136 | 0.727 | 0.703 | 0.490 |  |
| dev_to_test | repo_rate | net_stance | 1 | n/a | n/a | n/a | n/a | n/a | fewer than 3 documents with a value |
| all | repo_rate | net_stance | 9 | -0.011 | -0.139 | 0.722 | 0.881 | 0.252 |  |
| dev_to_test | repo_rate | hawkish_intensity_excluding_rate_terms | 1 | n/a | n/a | n/a | n/a | n/a | fewer than 3 documents with a value |
| all | repo_rate | hawkish_intensity_excluding_rate_terms | 9 | -0.148 | -0.494 | 0.177 | 0.165 | 0.343 |  |
| dev_to_test | repo_rate | dovish_intensity_excluding_rate_terms | 1 | n/a | n/a | n/a | n/a | n/a | fewer than 3 documents with a value |
| all | repo_rate | dovish_intensity_excluding_rate_terms | 9 | 0.004 | 0.136 | 0.727 | 0.974 | 0.400 |  |
| dev_to_test | repo_rate | net_stance_excluding_rate_terms | 1 | n/a | n/a | n/a | n/a | n/a | fewer than 3 documents with a value |
| all | repo_rate | net_stance_excluding_rate_terms | 9 | -0.114 | -0.601 | 0.087 | 0.380 | 0.438 |  |
| dev_to_test | all_rate_types **pooled** | hawkish_intensity | 7 | -0.182 | -0.767 | 0.044 | 0.021 | 0.147 |  |
| all | all_rate_types **pooled** | hawkish_intensity | 16 | -0.040 | -0.279 | 0.295 | 0.394 | 0.286 |  |
| dev_to_test | all_rate_types **pooled** | dovish_intensity | 7 | 0.032 | 0.187 | 0.688 | 0.788 | 0.305 |  |
| all | all_rate_types **pooled** | dovish_intensity | 16 | -0.024 | -0.148 | 0.585 | 0.722 | 0.410 |  |
| dev_to_test | all_rate_types **pooled** | net_stance | 7 | -0.122 | -0.374 | 0.408 | 0.421 | 0.375 |  |
| all | all_rate_types **pooled** | net_stance | 16 | 0.030 | 0.009 | 0.974 | 0.549 | 0.308 |  |
| dev_to_test | all_rate_types **pooled** | hawkish_intensity_excluding_rate_terms | 7 | -0.173 | -0.711 | 0.073 | 0.022 | 0.142 |  |
| all | all_rate_types **pooled** | hawkish_intensity_excluding_rate_terms | 16 | -0.059 | -0.310 | 0.242 | 0.213 | 0.283 |  |
| dev_to_test | all_rate_types **pooled** | dovish_intensity_excluding_rate_terms | 7 | 0.032 | 0.187 | 0.688 | 0.788 | 0.305 |  |
| all | all_rate_types **pooled** | dovish_intensity_excluding_rate_terms | 16 | 0.055 | 0.267 | 0.317 | 0.333 | 0.342 |  |
| dev_to_test | all_rate_types **pooled** | net_stance_excluding_rate_terms | 7 | -0.117 | -0.374 | 0.408 | 0.441 | 0.377 |  |
| all | all_rate_types **pooled** | net_stance_excluding_rate_terms | 16 | -0.054 | -0.333 | 0.208 | 0.404 | 0.396 |  |

## lexicon_test residuals, in development residual SDs

| doc_id | rate group | hawkish_intensity | dovish_intensity | net_stance | hawkish_intensity_excluding_rate_terms | dovish_intensity_excluding_rate_terms | net_stance_excluding_rate_terms |
|---|---|---|---|---|---|---|---|
| mp_2068_69 | bank_rate | -0.39 | 0.78 | -0.46 | -1.00 | 0.78 | -0.62 |
| mp_2074_75 | repo_rate | n/a | n/a | n/a | n/a | n/a | n/a |
| mp_2076_77 | repo_rate | n/a | n/a | n/a | n/a | n/a | n/a |
| mp_2077_78 | repo_rate | n/a | n/a | n/a | n/a | n/a | n/a |
| mp_2078_79 | repo_rate | n/a | n/a | n/a | n/a | n/a | n/a |
| mp_2079_80 | repo_rate | n/a | n/a | n/a | n/a | n/a | n/a |
| mp_2080_81 | repo_rate | n/a | n/a | n/a | n/a | n/a | n/a |
| mp_2081_82 | repo_rate | n/a | n/a | n/a | n/a | n/a | n/a |
| mp_2082_83 | repo_rate | n/a | n/a | n/a | n/a | n/a | n/a |
| mp_2068_69 | all_rate_types **pooled** | -0.40 | 0.57 | -0.35 | -1.22 | 0.57 | -0.56 |
| mp_2074_75 | all_rate_types **pooled** | -1.90 | 0.91 | -1.39 | -1.72 | 0.91 | -1.33 |
| mp_2076_77 | all_rate_types **pooled** | -0.08 | 1.61 | -1.03 | 0.18 | 0.66 | -0.73 |
| mp_2077_78 | all_rate_types **pooled** | -3.67 | 0.93 | -1.81 | -3.43 | 0.20 | -1.49 |
| mp_2078_79 | all_rate_types **pooled** | -5.28 | -0.20 | -1.65 | -5.14 | -0.66 | -1.33 |
| mp_2079_80 | all_rate_types **pooled** | -2.53 | -1.32 | -0.51 | -3.71 | -1.88 | -0.83 |
| mp_2080_81 | all_rate_types **pooled** | 1.58 | 3.28 | -0.86 | -3.08 | 1.01 | -1.24 |
| mp_2081_82 | all_rate_types **pooled** | -5.52 | 3.00 | -2.63 | -5.47 | -1.36 | -1.46 |
| mp_2082_83 | all_rate_types **pooled** | -5.88 | -0.19 | -1.68 | -5.81 | -2.18 | 1.93 |

## Leave-one-out

| rate group | measure | documents with a level | slope, lowest to highest | largest absolute residual (SDs) |
|---|---|---|---|---|
| bank_rate | hawkish_intensity | 7 | -0.233 to -0.124 | 2.71 |
| bank_rate | dovish_intensity | 7 | -0.022 to 0.269 | 2.17 |
| bank_rate | net_stance | 7 | -0.366 to -0.084 | 2.39 |
| bank_rate | hawkish_intensity_excluding_rate_terms | 7 | -0.171 to -0.081 | 2.09 |
| bank_rate | dovish_intensity_excluding_rate_terms | 7 | -0.022 to 0.269 | 2.17 |
| bank_rate | net_stance_excluding_rate_terms | 7 | -0.331 to -0.048 | 2.54 |
| repo_rate | hawkish_intensity | 9 | -0.102 to 0.058 | 1.52 |
| repo_rate | dovish_intensity | 9 | -0.069 to 0.276 | 4.00 |
| repo_rate | net_stance | 9 | -0.031 to -0.005 | 3.53 |
| repo_rate | hawkish_intensity_excluding_rate_terms | 9 | -0.185 to -0.107 | 1.78 |
| repo_rate | dovish_intensity_excluding_rate_terms | 9 | -0.079 to 0.129 | 2.10 |
| repo_rate | net_stance_excluding_rate_terms | 9 | -0.180 to -0.079 | 6.53 |
| all_rate_types **pooled** | hawkish_intensity | 16 | -0.059 to -0.023 | 1.89 |
| all_rate_types **pooled** | dovish_intensity | 16 | -0.053 to -0.003 | 2.70 |
| all_rate_types **pooled** | net_stance | 16 | 0.008 to 0.052 | 3.03 |
| all_rate_types **pooled** | hawkish_intensity_excluding_rate_terms | 16 | -0.076 to -0.040 | 1.97 |
| all_rate_types **pooled** | dovish_intensity_excluding_rate_terms | 16 | 0.027 to 0.074 | 2.11 |
| all_rate_types **pooled** | net_stance_excluding_rate_terms | 16 | -0.081 to -0.013 | 3.83 |

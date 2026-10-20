# H1: stance and the policy rate

- Written 2026-10-20 09:22 +0545 by scripts/10_h1.py; config `6882cef8081f`, lexicon sha256 `40b1dd07b762` (frozen).
- 17 scored documents; not scored: none.
- Rate_type changes: bank_rate to repo_rate between 2072/73 and 2073/74.
- Next rate change: the rate_change_bp of the following fiscal year's statement, read from the registry; flagged when it crosses a rate_type change.
- Every measure is reported in two versions (S12): all terms, and excluding rate terms (names ending in _excluding_rate_terms), scored again without the rate_term entries (bank rate, policy rate).
- Scoring scope: document (nrbnlp.scope; scoring_scope in config).
- Figures: reports/figures/h1_stance_rate_document.png, reports/figures/h1_stance_rate_document_excluding_rate_terms.png.
- **Every p-value below is diagnostic only**, not a test: the samples are a handful of yearly statements, which are not independent of each other.
- Hawkish and dovish intensity are the measures; net stance is secondary (S9).
- Groups marked **pooled** mix bank_rate and repo_rate, two different instruments.
- *Flipped by* names each document whose removal reverses the correlation's sign.
- Figure: `reports/figures/h1_stance_rate_document.png`.

## Primary (H1): stance and the policy rate level

| group | measure | n | Spearman rho | p (diagnostic) | leave-one-out rho | flipped by | Pearson r | p (diagnostic) | leave-one-out r | flipped by | note |
|---|---|---|---|---|---|---|---|---|---|---|---|
| all_documents **pooled** | hawkish_intensity | 16 | -0.279 | 0.295 | -0.456 to -0.176 | none | -0.229 | 0.394 | -0.348 to -0.140 | none |  |
| all_documents **pooled** | dovish_intensity | 16 | -0.148 | 0.585 | -0.305 to -0.025 | none | -0.097 | 0.722 | -0.201 to -0.012 | none |  |
| all_documents **pooled** | net_stance | 16 | 0.009 | 0.974 | -0.146 to 0.167 | mp_2066_67;mp_2068_69;mp_2071_72;mp_2072_73;mp_2074_75;mp_2081_82;mp_2082_83 | 0.162 | 0.549 | 0.045 to 0.273 | none |  |
| all_documents **pooled** | hawkish_intensity_excluding_rate_terms | 16 | -0.310 | 0.242 | -0.454 to -0.187 | none | -0.329 | 0.213 | -0.429 to -0.238 | none |  |
| all_documents **pooled** | dovish_intensity_excluding_rate_terms | 16 | 0.267 | 0.317 | 0.132 to 0.360 | none | 0.259 | 0.333 | 0.133 to 0.356 | none |  |
| all_documents **pooled** | net_stance_excluding_rate_terms | 16 | -0.333 | 0.208 | -0.517 to -0.214 | none | -0.224 | 0.404 | -0.331 to -0.073 | none |  |
| bank_rate 2066/67 to 2072/73 | hawkish_intensity | 7 | -0.579 | 0.174 | -0.772 to -0.293 | none | -0.640 | 0.122 | -0.844 to -0.437 | none |  |
| bank_rate 2066/67 to 2072/73 | dovish_intensity | 7 | 0.231 | 0.618 | -0.062 to 0.525 | mp_2070_71 | 0.278 | 0.546 | -0.059 to 0.574 | mp_2070_71 |  |
| bank_rate 2066/67 to 2072/73 | net_stance | 7 | -0.424 | 0.343 | -0.802 to -0.216 | none | -0.333 | 0.465 | -0.611 to -0.148 | none |  |
| bank_rate 2066/67 to 2072/73 | hawkish_intensity_excluding_rate_terms | 7 | -0.501 | 0.252 | -0.679 to -0.293 | none | -0.474 | 0.282 | -0.628 to -0.283 | none |  |
| bank_rate 2066/67 to 2072/73 | dovish_intensity_excluding_rate_terms | 7 | 0.231 | 0.618 | -0.062 to 0.525 | mp_2070_71 | 0.278 | 0.546 | -0.059 to 0.574 | mp_2070_71 |  |
| bank_rate 2066/67 to 2072/73 | net_stance_excluding_rate_terms | 7 | -0.428 | 0.338 | -0.814 to -0.219 | none | -0.271 | 0.557 | -0.552 to -0.084 | none |  |
| repo_rate 2073/74 to 2082/83 | hawkish_intensity | 9 | -0.094 | 0.811 | -0.270 to 0.098 | mp_2076_77;mp_2079_80 | -0.121 | 0.757 | -0.343 to 0.178 | mp_2079_80 |  |
| repo_rate 2073/74 to 2082/83 | dovish_intensity | 9 | 0.136 | 0.727 | -0.049 to 0.638 | mp_2080_81 | 0.149 | 0.703 | -0.213 to 0.683 | mp_2080_81 |  |
| repo_rate 2073/74 to 2082/83 | net_stance | 9 | -0.139 | 0.722 | -0.272 to -0.049 | none | -0.059 | 0.881 | -0.130 to -0.024 | none |  |
| repo_rate 2073/74 to 2082/83 | hawkish_intensity_excluding_rate_terms | 9 | -0.494 | 0.177 | -0.639 to -0.270 | none | -0.506 | 0.165 | -0.584 to -0.320 | none |  |
| repo_rate 2073/74 to 2082/83 | dovish_intensity_excluding_rate_terms | 9 | 0.136 | 0.727 | -0.074 to 0.503 | mp_2080_81 | 0.013 | 0.974 | -0.264 to 0.375 | mp_2078_79;mp_2080_81;mp_2082_83 |  |
| repo_rate 2073/74 to 2082/83 | net_stance_excluding_rate_terms | 9 | -0.601 | 0.087 | -0.738 to -0.460 | none | -0.334 | 0.380 | -0.550 to -0.215 | none |  |

## Exploratory, not a test of H1: stance and the next statement's rate change

| group | measure | n | Spearman rho | p (diagnostic) | leave-one-out rho | flipped by | Pearson r | p (diagnostic) | leave-one-out r | flipped by | note |
|---|---|---|---|---|---|---|---|---|---|---|---|
| all_documents **pooled** | hawkish_intensity | 14 | -0.075 | 0.799 | -0.207 to 0.051 | mp_2075_76;mp_2076_77;mp_2080_81 | -0.075 | 0.798 | -0.193 to 0.028 | mp_2075_76;mp_2076_77;mp_2078_79 |  |
| all_documents **pooled** | dovish_intensity | 14 | -0.075 | 0.799 | -0.339 to 0.034 | mp_2076_77;mp_2078_79;mp_2080_81;mp_2081_82 | -0.201 | 0.491 | -0.395 to -0.043 | none |  |
| all_documents **pooled** | net_stance | 14 | -0.101 | 0.732 | -0.216 to 0.136 | mp_2071_72;mp_2075_76;mp_2076_77 | -0.095 | 0.747 | -0.305 to 0.166 | mp_2071_72 |  |
| all_documents **pooled** | hawkish_intensity_excluding_rate_terms | 14 | 0.139 | 0.636 | 0.040 to 0.297 | none | 0.023 | 0.938 | -0.081 to 0.163 | mp_2066_67;mp_2077_78;mp_2079_80;mp_2080_81;mp_2081_82 |  |
| all_documents **pooled** | dovish_intensity_excluding_rate_terms | 14 | 0.130 | 0.658 | 0.000 to 0.310 | none | 0.084 | 0.774 | -0.037 to 0.364 | mp_2071_72;mp_2079_80;mp_2081_82 |  |
| all_documents **pooled** | net_stance_excluding_rate_terms | 14 | -0.066 | 0.822 | -0.156 to 0.179 | mp_2071_72;mp_2075_76;mp_2076_77 | -0.136 | 0.644 | -0.258 to 0.153 | mp_2071_72 |  |
| bank_rate 2066/67 to 2072/73 | hawkish_intensity | 6 | 0.213 | 0.686 | -0.224 to 0.783 | mp_2066_67 | 0.254 | 0.627 | -0.002 to 0.634 | mp_2066_67 |  |
| bank_rate 2066/67 to 2072/73 | dovish_intensity | 6 | 0.516 | 0.295 | 0.112 to 0.821 | none | 0.491 | 0.322 | -0.136 to 0.866 | mp_2071_72 |  |
| bank_rate 2066/67 to 2072/73 | net_stance | 6 | -0.030 | 0.954 | -0.224 to 0.783 | mp_2071_72 | -0.358 | 0.486 | -0.520 to 0.678 | mp_2071_72 |  |
| bank_rate 2066/67 to 2072/73 | hawkish_intensity_excluding_rate_terms | 6 | 0.213 | 0.686 | -0.224 to 0.783 | mp_2066_67 | -0.070 | 0.896 | -0.571 to 0.385 | mp_2068_69;mp_2071_72 |  |
| bank_rate 2066/67 to 2072/73 | dovish_intensity_excluding_rate_terms | 6 | 0.516 | 0.295 | 0.112 to 0.821 | none | 0.491 | 0.322 | -0.136 to 0.866 | mp_2071_72 |  |
| bank_rate 2066/67 to 2072/73 | net_stance_excluding_rate_terms | 6 | -0.123 | 0.816 | -0.344 to 0.631 | mp_2071_72 | -0.489 | 0.325 | -0.612 to 0.542 | mp_2071_72 |  |
| repo_rate 2073/74 to 2082/83 | hawkish_intensity | 8 | -0.191 | 0.651 | -0.453 to -0.039 | none | -0.140 | 0.740 | -0.367 to 0.127 | mp_2078_79 |  |
| repo_rate 2073/74 to 2082/83 | dovish_intensity | 8 | -0.355 | 0.389 | -0.670 to -0.178 | none | -0.413 | 0.309 | -0.688 to -0.199 | none |  |
| repo_rate 2073/74 to 2082/83 | net_stance | 8 | -0.084 | 0.844 | -0.307 to 0.123 | mp_2075_76;mp_2076_77 | 0.054 | 0.898 | -0.281 to 0.261 | mp_2081_82 |  |
| repo_rate 2073/74 to 2082/83 | hawkish_intensity_excluding_rate_terms | 8 | 0.136 | 0.747 | -0.039 to 0.374 | mp_2079_80;mp_2080_81;mp_2081_82 | 0.070 | 0.869 | -0.069 to 0.305 | mp_2077_78;mp_2079_80;mp_2080_81;mp_2081_82 |  |
| repo_rate 2073/74 to 2082/83 | dovish_intensity_excluding_rate_terms | 8 | -0.055 | 0.898 | -0.296 to 0.118 | mp_2075_76;mp_2076_77;mp_2077_78;mp_2078_79;mp_2080_81 | -0.159 | 0.706 | -0.390 to 0.164 | mp_2078_79 |  |
| repo_rate 2073/74 to 2082/83 | net_stance_excluding_rate_terms | 8 | 0.207 | 0.623 | 0.060 to 0.482 | none | 0.164 | 0.699 | 0.048 to 0.457 | none |  |

## Exploratory, not a test of H1: mean stance by rate decision

| group | rate_direction | measure | n | mean | sd |
|---|---|---|---|---|---|
| all_documents **pooled** | hike | hawkish_intensity | 4 | 0.458 | 0.095 |
| all_documents **pooled** | hike | dovish_intensity | 4 | 0.628 | 0.229 |
| all_documents **pooled** | hike | net_stance | 4 | -0.271 | 0.123 |
| all_documents **pooled** | hike | hawkish_intensity_excluding_rate_terms | 4 | 0.415 | 0.172 |
| all_documents **pooled** | hike | dovish_intensity_excluding_rate_terms | 4 | 0.550 | 0.314 |
| all_documents **pooled** | hike | net_stance_excluding_rate_terms | 4 | -0.282 | 0.146 |
| all_documents **pooled** | cut | hawkish_intensity | 6 | 0.754 | 0.379 |
| all_documents **pooled** | cut | dovish_intensity | 6 | 1.056 | 0.546 |
| all_documents **pooled** | cut | net_stance | 6 | -0.182 | 0.426 |
| all_documents **pooled** | cut | hawkish_intensity_excluding_rate_terms | 6 | 0.639 | 0.380 |
| all_documents **pooled** | cut | dovish_intensity_excluding_rate_terms | 6 | 0.532 | 0.394 |
| all_documents **pooled** | cut | net_stance_excluding_rate_terms | 6 | 0.114 | 0.555 |
| all_documents **pooled** | hold | hawkish_intensity | 5 | 0.757 | 0.217 |
| all_documents **pooled** | hold | dovish_intensity | 5 | 0.841 | 0.263 |
| all_documents **pooled** | hold | net_stance | 5 | -0.030 | 0.254 |
| all_documents **pooled** | hold | hawkish_intensity_excluding_rate_terms | 5 | 0.709 | 0.227 |
| all_documents **pooled** | hold | dovish_intensity_excluding_rate_terms | 5 | 0.841 | 0.263 |
| all_documents **pooled** | hold | net_stance_excluding_rate_terms | 5 | -0.059 | 0.266 |
| bank_rate 2066/67 to 2072/73 | hike | hawkish_intensity | 2 | 0.459 | 0.024 |
| bank_rate 2066/67 to 2072/73 | hike | dovish_intensity | 2 | 0.799 | 0.120 |
| bank_rate 2066/67 to 2072/73 | hike | net_stance | 2 | -0.343 | 0.158 |
| bank_rate 2066/67 to 2072/73 | hike | hawkish_intensity_excluding_rate_terms | 2 | 0.459 | 0.024 |
| bank_rate 2066/67 to 2072/73 | hike | dovish_intensity_excluding_rate_terms | 2 | 0.799 | 0.120 |
| bank_rate 2066/67 to 2072/73 | hike | net_stance_excluding_rate_terms | 2 | -0.343 | 0.158 |
| bank_rate 2066/67 to 2072/73 | cut | hawkish_intensity | 1 | 0.862 | n/a |
| bank_rate 2066/67 to 2072/73 | cut | dovish_intensity | 1 | 0.345 | n/a |
| bank_rate 2066/67 to 2072/73 | cut | net_stance | 1 | 0.556 | n/a |
| bank_rate 2066/67 to 2072/73 | cut | hawkish_intensity_excluding_rate_terms | 1 | 0.862 | n/a |
| bank_rate 2066/67 to 2072/73 | cut | dovish_intensity_excluding_rate_terms | 1 | 0.345 | n/a |
| bank_rate 2066/67 to 2072/73 | cut | net_stance_excluding_rate_terms | 1 | 0.556 | n/a |
| bank_rate 2066/67 to 2072/73 | hold | hawkish_intensity | 4 | 0.679 | 0.149 |
| bank_rate 2066/67 to 2072/73 | hold | dovish_intensity | 4 | 0.851 | 0.303 |
| bank_rate 2066/67 to 2072/73 | hold | net_stance | 4 | -0.073 | 0.272 |
| bank_rate 2066/67 to 2072/73 | hold | hawkish_intensity_excluding_rate_terms | 4 | 0.619 | 0.120 |
| bank_rate 2066/67 to 2072/73 | hold | dovish_intensity_excluding_rate_terms | 4 | 0.851 | 0.303 |
| bank_rate 2066/67 to 2072/73 | hold | net_stance_excluding_rate_terms | 4 | -0.110 | 0.277 |
| repo_rate 2073/74 to 2082/83 | hike | hawkish_intensity | 2 | 0.457 | 0.163 |
| repo_rate 2073/74 to 2082/83 | hike | dovish_intensity | 2 | 0.457 | 0.163 |
| repo_rate 2073/74 to 2082/83 | hike | net_stance | 2 | -0.200 | 0.000 |
| repo_rate 2073/74 to 2082/83 | hike | hawkish_intensity_excluding_rate_terms | 2 | 0.372 | 0.284 |
| repo_rate 2073/74 to 2082/83 | hike | dovish_intensity_excluding_rate_terms | 2 | 0.300 | 0.183 |
| repo_rate 2073/74 to 2082/83 | hike | net_stance_excluding_rate_terms | 2 | -0.222 | 0.157 |
| repo_rate 2073/74 to 2082/83 | cut | hawkish_intensity | 5 | 0.733 | 0.419 |
| repo_rate 2073/74 to 2082/83 | cut | dovish_intensity | 5 | 1.198 | 0.470 |
| repo_rate 2073/74 to 2082/83 | cut | net_stance | 5 | -0.329 | 0.252 |
| repo_rate 2073/74 to 2082/83 | cut | hawkish_intensity_excluding_rate_terms | 5 | 0.594 | 0.407 |
| repo_rate 2073/74 to 2082/83 | cut | dovish_intensity_excluding_rate_terms | 5 | 0.569 | 0.429 |
| repo_rate 2073/74 to 2082/83 | cut | net_stance_excluding_rate_terms | 5 | 0.025 | 0.571 |
| repo_rate 2073/74 to 2082/83 | hold | hawkish_intensity | 1 | 1.070 | n/a |
| repo_rate 2073/74 to 2082/83 | hold | dovish_intensity | 1 | 0.802 | n/a |
| repo_rate 2073/74 to 2082/83 | hold | net_stance | 1 | 0.143 | n/a |
| repo_rate 2073/74 to 2082/83 | hold | hawkish_intensity_excluding_rate_terms | 1 | 1.070 | n/a |
| repo_rate 2073/74 to 2082/83 | hold | dovish_intensity_excluding_rate_terms | 1 | 0.802 | n/a |
| repo_rate 2073/74 to 2082/83 | hold | net_stance_excluding_rate_terms | 1 | 0.143 | n/a |

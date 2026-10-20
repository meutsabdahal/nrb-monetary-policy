# H1: stance and the policy rate

- Written 2026-10-20 08:56 +0545 by scripts/10_h1.py; config `5e80cc3a207a`, lexicon sha256 `40b1dd07b762` (frozen).
- 17 scored documents; not scored: none.
- Rate_type changes: bank_rate to repo_rate between 2072/73 and 2073/74.
- Next rate change: the rate_change_bp of the following fiscal year's statement, read from the registry; flagged when it crosses a rate_type change.
- Every measure is reported in two versions (S12): all terms, and excluding rate terms (names ending in _excluding_rate_terms), scored again without the rate_term entries (bank rate, policy rate).
- Scoring scope: body (nrbnlp.scope; scoring_scope in config).
- Figures: reports/figures/h1_stance_rate.png, reports/figures/h1_stance_rate_excluding_rate_terms.png.
- **Every p-value below is diagnostic only**, not a test: the samples are a handful of yearly statements, which are not independent of each other.
- Hawkish and dovish intensity are the measures; net stance is secondary (S9).
- Groups marked **pooled** mix bank_rate and repo_rate, two different instruments.
- *Flipped by* names each document whose removal reverses the correlation's sign.
- Figure: `reports/figures/h1_stance_rate.png`.

## Primary (H1): stance and the policy rate level

| group | measure | n | Spearman rho | p (diagnostic) | leave-one-out rho | flipped by | Pearson r | p (diagnostic) | leave-one-out r | flipped by | note |
|---|---|---|---|---|---|---|---|---|---|---|---|
| all_documents **pooled** | hawkish_intensity | 16 | 0.393 | 0.132 | 0.314 to 0.615 | none | 0.380 | 0.146 | 0.276 to 0.522 | none |  |
| all_documents **pooled** | dovish_intensity | 16 | -0.170 | 0.528 | -0.359 to -0.027 | none | -0.027 | 0.922 | -0.198 to 0.164 | mp_2071_72;mp_2076_77;mp_2077_78 |  |
| all_documents **pooled** | net_stance | 16 | 0.446 | 0.083 | 0.343 to 0.639 | none | 0.492 | 0.053 | 0.385 to 0.616 | none |  |
| all_documents **pooled** | hawkish_intensity_excluding_rate_terms | 16 | 0.308 | 0.246 | 0.183 to 0.507 | none | 0.324 | 0.221 | 0.159 to 0.516 | none |  |
| all_documents **pooled** | dovish_intensity_excluding_rate_terms | 16 | 0.192 | 0.476 | 0.049 to 0.383 | none | 0.223 | 0.406 | 0.014 to 0.435 | none |  |
| all_documents **pooled** | net_stance_excluding_rate_terms | 16 | 0.189 | 0.483 | 0.053 to 0.355 | none | 0.206 | 0.445 | 0.019 to 0.431 | none |  |
| bank_rate 2066/67 to 2072/73 | hawkish_intensity | 7 | 0.231 | 0.618 | -0.062 to 0.679 | mp_2070_71;mp_2071_72 | 0.263 | 0.568 | -0.128 to 0.765 | mp_2071_72 |  |
| bank_rate 2066/67 to 2072/73 | dovish_intensity | 7 | 0.386 | 0.393 | 0.185 to 0.926 | none | 0.235 | 0.612 | -0.266 to 0.769 | mp_2070_71 |  |
| bank_rate 2066/67 to 2072/73 | net_stance | 7 | -0.272 | 0.554 | -0.751 to 0.000 | none | -0.013 | 0.978 | -0.764 to 0.312 | mp_2069_70;mp_2070_71;mp_2072_73 |  |
| bank_rate 2066/67 to 2072/73 | hawkish_intensity_excluding_rate_terms | 7 | 0.231 | 0.618 | -0.062 to 0.679 | mp_2070_71;mp_2071_72 | 0.263 | 0.568 | -0.128 to 0.765 | mp_2071_72 |  |
| bank_rate 2066/67 to 2072/73 | dovish_intensity_excluding_rate_terms | 7 | 0.386 | 0.393 | 0.185 to 0.926 | none | 0.235 | 0.612 | -0.266 to 0.769 | mp_2070_71 |  |
| bank_rate 2066/67 to 2072/73 | net_stance_excluding_rate_terms | 7 | -0.272 | 0.554 | -0.751 to 0.000 | none | -0.013 | 0.978 | -0.764 to 0.312 | mp_2069_70;mp_2070_71;mp_2072_73 |  |
| repo_rate 2073/74 to 2082/83 | hawkish_intensity | 9 | 0.451 | 0.223 | 0.233 to 0.627 | none | 0.479 | 0.193 | 0.231 to 0.676 | none |  |
| repo_rate 2073/74 to 2082/83 | dovish_intensity | 9 | 0.098 | 0.801 | -0.167 to 0.352 | mp_2078_79;mp_2080_81 | 0.402 | 0.283 | 0.019 to 0.613 | none |  |
| repo_rate 2073/74 to 2082/83 | net_stance | 9 | 0.288 | 0.453 | 0.056 to 0.599 | none | 0.293 | 0.445 | 0.106 to 0.553 | none |  |
| repo_rate 2073/74 to 2082/83 | hawkish_intensity_excluding_rate_terms | 9 | -0.218 | 0.573 | -0.636 to -0.043 | none | -0.234 | 0.544 | -0.367 to 0.099 | mp_2078_79 |  |
| repo_rate 2073/74 to 2082/83 | dovish_intensity_excluding_rate_terms | 9 | 0.196 | 0.614 | -0.012 to 0.417 | mp_2080_81 | 0.229 | 0.553 | -0.097 to 0.473 | mp_2080_81 |  |
| repo_rate 2073/74 to 2082/83 | net_stance_excluding_rate_terms | 9 | -0.191 | 0.622 | -0.621 to -0.033 | none | -0.079 | 0.841 | -0.249 to 0.057 | mp_2082_83 |  |

## Exploratory, not a test of H1: stance and the next statement's rate change

| group | measure | n | Spearman rho | p (diagnostic) | leave-one-out rho | flipped by | Pearson r | p (diagnostic) | leave-one-out r | flipped by | note |
|---|---|---|---|---|---|---|---|---|---|---|---|
| all_documents **pooled** | hawkish_intensity | 14 | -0.238 | 0.412 | -0.341 to -0.056 | none | -0.198 | 0.498 | -0.418 to -0.011 | none |  |
| all_documents **pooled** | dovish_intensity | 14 | -0.278 | 0.336 | -0.612 to -0.164 | none | -0.192 | 0.511 | -0.510 to -0.028 | none |  |
| all_documents **pooled** | net_stance | 14 | 0.016 | 0.957 | -0.143 to 0.283 | mp_2066_67;mp_2067_68;mp_2068_69;mp_2078_79 | -0.191 | 0.512 | -0.293 to 0.274 | mp_2071_72 |  |
| all_documents **pooled** | hawkish_intensity_excluding_rate_terms | 14 | 0.072 | 0.807 | -0.065 to 0.352 | mp_2066_67;mp_2068_69;mp_2078_79 | 0.017 | 0.955 | -0.261 to 0.414 | mp_2066_67;mp_2075_76;mp_2078_79;mp_2079_80;mp_2080_81 |  |
| all_documents **pooled** | dovish_intensity_excluding_rate_terms | 14 | -0.093 | 0.751 | -0.379 to 0.069 | mp_2066_67;mp_2078_79 | 0.005 | 0.985 | -0.276 to 0.194 | mp_2068_69;mp_2071_72;mp_2079_80;mp_2081_82 |  |
| all_documents **pooled** | net_stance_excluding_rate_terms | 14 | 0.057 | 0.846 | -0.098 to 0.342 | mp_2066_67;mp_2068_69;mp_2078_79 | -0.183 | 0.531 | -0.285 to 0.309 | mp_2071_72 |  |
| bank_rate 2066/67 to 2072/73 | hawkish_intensity | 6 | -0.334 | 0.518 | -0.564 to 0.224 | mp_2071_72 | -0.604 | 0.204 | -0.806 to 0.062 | mp_2071_72 |  |
| bank_rate 2066/67 to 2072/73 | dovish_intensity | 6 | 0.213 | 0.686 | -0.447 to 0.447 | mp_2071_72 | 0.346 | 0.501 | -0.383 to 0.714 | mp_2071_72 |  |
| bank_rate 2066/67 to 2072/73 | net_stance | 6 | 0.000 | 1.000 | -0.224 to 0.860 | none | -0.548 | 0.261 | -0.753 to 0.708 | mp_2071_72 |  |
| bank_rate 2066/67 to 2072/73 | hawkish_intensity_excluding_rate_terms | 6 | -0.334 | 0.518 | -0.564 to 0.224 | mp_2071_72 | -0.604 | 0.204 | -0.806 to 0.062 | mp_2071_72 |  |
| bank_rate 2066/67 to 2072/73 | dovish_intensity_excluding_rate_terms | 6 | 0.213 | 0.686 | -0.447 to 0.447 | mp_2071_72 | 0.346 | 0.501 | -0.383 to 0.714 | mp_2071_72 |  |
| bank_rate 2066/67 to 2072/73 | net_stance_excluding_rate_terms | 6 | 0.000 | 1.000 | -0.224 to 0.860 | none | -0.548 | 0.261 | -0.753 to 0.708 | mp_2071_72 |  |
| repo_rate 2073/74 to 2082/83 | hawkish_intensity | 8 | -0.355 | 0.389 | -0.757 to -0.217 | none | -0.009 | 0.983 | -0.494 to 0.230 | mp_2074_75;mp_2077_78;mp_2079_80;mp_2080_81 |  |
| repo_rate 2073/74 to 2082/83 | dovish_intensity | 8 | -0.518 | 0.188 | -0.802 to -0.223 | none | -0.538 | 0.169 | -0.613 to -0.248 | none |  |
| repo_rate 2073/74 to 2082/83 | net_stance | 8 | -0.151 | 0.721 | -0.757 to 0.045 | mp_2074_75;mp_2077_78 | 0.006 | 0.988 | -0.677 to 0.118 | mp_2078_79;mp_2081_82 |  |
| repo_rate 2073/74 to 2082/83 | hawkish_intensity_excluding_rate_terms | 8 | -0.082 | 0.847 | -0.757 to 0.134 | mp_2074_75;mp_2077_78 | 0.466 | 0.245 | -0.492 to 0.762 | mp_2078_79 |  |
| repo_rate 2073/74 to 2082/83 | dovish_intensity_excluding_rate_terms | 8 | -0.464 | 0.247 | -0.630 to -0.134 | none | -0.426 | 0.292 | -0.587 to -0.134 | none |  |
| repo_rate 2073/74 to 2082/83 | net_stance_excluding_rate_terms | 8 | -0.087 | 0.837 | -0.836 to 0.147 | mp_2074_75;mp_2077_78 | 0.045 | 0.915 | -0.645 to 0.169 | mp_2078_79 |  |

## Exploratory, not a test of H1: mean stance by rate decision

| group | rate_direction | measure | n | mean | sd |
|---|---|---|---|---|---|
| all_documents **pooled** | hike | hawkish_intensity | 4 | 0.531 | 0.249 |
| all_documents **pooled** | hike | dovish_intensity | 4 | 0.612 | 0.178 |
| all_documents **pooled** | hike | net_stance | 4 | -0.286 | 0.211 |
| all_documents **pooled** | hike | hawkish_intensity_excluding_rate_terms | 4 | 0.437 | 0.204 |
| all_documents **pooled** | hike | dovish_intensity_excluding_rate_terms | 4 | 0.518 | 0.177 |
| all_documents **pooled** | hike | net_stance_excluding_rate_terms | 4 | -0.319 | 0.204 |
| all_documents **pooled** | cut | hawkish_intensity | 6 | 0.534 | 0.288 |
| all_documents **pooled** | cut | dovish_intensity | 6 | 1.022 | 0.428 |
| all_documents **pooled** | cut | net_stance | 6 | -0.311 | 0.344 |
| all_documents **pooled** | cut | hawkish_intensity_excluding_rate_terms | 6 | 0.415 | 0.115 |
| all_documents **pooled** | cut | dovish_intensity_excluding_rate_terms | 6 | 0.591 | 0.368 |
| all_documents **pooled** | cut | net_stance_excluding_rate_terms | 6 | -0.060 | 0.609 |
| all_documents **pooled** | hold | hawkish_intensity | 5 | 0.622 | 0.241 |
| all_documents **pooled** | hold | dovish_intensity | 5 | 0.656 | 0.540 |
| all_documents **pooled** | hold | net_stance | 5 | 0.067 | 0.548 |
| all_documents **pooled** | hold | hawkish_intensity_excluding_rate_terms | 5 | 0.622 | 0.241 |
| all_documents **pooled** | hold | dovish_intensity_excluding_rate_terms | 5 | 0.656 | 0.540 |
| all_documents **pooled** | hold | net_stance_excluding_rate_terms | 5 | 0.067 | 0.548 |
| bank_rate 2066/67 to 2072/73 | hike | hawkish_intensity | 2 | 0.324 | 0.119 |
| bank_rate 2066/67 to 2072/73 | hike | dovish_intensity | 2 | 0.666 | 0.076 |
| bank_rate 2066/67 to 2072/73 | hike | net_stance | 2 | -0.371 | 0.323 |
| bank_rate 2066/67 to 2072/73 | hike | hawkish_intensity_excluding_rate_terms | 2 | 0.324 | 0.119 |
| bank_rate 2066/67 to 2072/73 | hike | dovish_intensity_excluding_rate_terms | 2 | 0.666 | 0.076 |
| bank_rate 2066/67 to 2072/73 | hike | net_stance_excluding_rate_terms | 2 | -0.371 | 0.323 |
| bank_rate 2066/67 to 2072/73 | cut | hawkish_intensity | 1 | 0.639 | n/a |
| bank_rate 2066/67 to 2072/73 | cut | dovish_intensity | 1 | 0.639 | n/a |
| bank_rate 2066/67 to 2072/73 | cut | net_stance | 1 | 0.333 | n/a |
| bank_rate 2066/67 to 2072/73 | cut | hawkish_intensity_excluding_rate_terms | 1 | 0.639 | n/a |
| bank_rate 2066/67 to 2072/73 | cut | dovish_intensity_excluding_rate_terms | 1 | 0.639 | n/a |
| bank_rate 2066/67 to 2072/73 | cut | net_stance_excluding_rate_terms | 1 | 0.333 | n/a |
| bank_rate 2066/67 to 2072/73 | hold | hawkish_intensity | 4 | 0.683 | 0.229 |
| bank_rate 2066/67 to 2072/73 | hold | dovish_intensity | 4 | 0.630 | 0.621 |
| bank_rate 2066/67 to 2072/73 | hold | net_stance | 4 | 0.167 | 0.577 |
| bank_rate 2066/67 to 2072/73 | hold | hawkish_intensity_excluding_rate_terms | 4 | 0.683 | 0.229 |
| bank_rate 2066/67 to 2072/73 | hold | dovish_intensity_excluding_rate_terms | 4 | 0.630 | 0.621 |
| bank_rate 2066/67 to 2072/73 | hold | net_stance_excluding_rate_terms | 4 | 0.167 | 0.577 |
| repo_rate 2073/74 to 2082/83 | hike | hawkish_intensity | 2 | 0.738 | 0.023 |
| repo_rate 2073/74 to 2082/83 | hike | dovish_intensity | 2 | 0.558 | 0.278 |
| repo_rate 2073/74 to 2082/83 | hike | net_stance | 2 | -0.200 | 0.000 |
| repo_rate 2073/74 to 2082/83 | hike | hawkish_intensity_excluding_rate_terms | 2 | 0.550 | 0.244 |
| repo_rate 2073/74 to 2082/83 | hike | dovish_intensity_excluding_rate_terms | 2 | 0.369 | 0.012 |
| repo_rate 2073/74 to 2082/83 | hike | net_stance_excluding_rate_terms | 2 | -0.267 | 0.094 |
| repo_rate 2073/74 to 2082/83 | cut | hawkish_intensity | 5 | 0.513 | 0.316 |
| repo_rate 2073/74 to 2082/83 | cut | dovish_intensity | 5 | 1.099 | 0.429 |
| repo_rate 2073/74 to 2082/83 | cut | net_stance | 5 | -0.440 | 0.154 |
| repo_rate 2073/74 to 2082/83 | cut | hawkish_intensity_excluding_rate_terms | 5 | 0.370 | 0.038 |
| repo_rate 2073/74 to 2082/83 | cut | dovish_intensity_excluding_rate_terms | 5 | 0.582 | 0.410 |
| repo_rate 2073/74 to 2082/83 | cut | net_stance_excluding_rate_terms | 5 | -0.139 | 0.646 |
| repo_rate 2073/74 to 2082/83 | hold | hawkish_intensity | 1 | 0.379 | n/a |
| repo_rate 2073/74 to 2082/83 | hold | dovish_intensity | 1 | 0.758 | n/a |
| repo_rate 2073/74 to 2082/83 | hold | net_stance | 1 | -0.333 | n/a |
| repo_rate 2073/74 to 2082/83 | hold | hawkish_intensity_excluding_rate_terms | 1 | 0.379 | n/a |
| repo_rate 2073/74 to 2082/83 | hold | dovish_intensity_excluding_rate_terms | 1 | 0.758 | n/a |
| repo_rate 2073/74 to 2082/83 | hold | net_stance_excluding_rate_terms | 1 | -0.333 | n/a |

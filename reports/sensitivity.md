# Sensitivity of the H1 primary result

- Written 2026-10-20 09:27 +0545 by scripts/14_sensitivity.py; config `3cc741e17e98`, frozen lexicon sha256 `40b1dd07b762`.
- 17 documents; 30 terms dropped one at a time, of which the 5 with the largest change are shown (all are in `reports/sensitivity.csv`).
- Variants (sensitivity.variants): window, drop_one, uncertainty_excluding_risk. Built here: window, drop_one; an H2 variant runs next to the H2 primary result instead. The variant that added the withheld_by_r1 terms back was dropped (decision 11).
- The window variants also move the anchor window, which shares R4's window_tokens.
- Scoring scope: body (nrbnlp.scope; scoring_scope in config).
- document scope: the H1 primary result on `data/processed/stance_scores_document.csv`, the frozen lexicon's scores of every prose segment (09 with scoring_scope document, the step 4.2 check), with its change from the body; rescoring reproduces them.
- Every measure is reported in two versions (S12): all terms, and excluding rate terms (names ending in _excluding_rate_terms), scored again without the rate_term entries (bank rate, policy rate).
- Each cell is Spearman's rho with the policy rate; the change from the frozen lexicon is in brackets. Pearson's r is in the CSV.
- Variants are built in memory and reported only; the frozen lexicon file is never edited, and no variant may replace it.
- Groups marked **pooled** mix bank_rate and repo_rate. Net stance is secondary.

## all_terms

| variant | all_documents **pooled**: hawkish_intensity | all_documents **pooled**: dovish_intensity | all_documents **pooled**: net_stance | bank_rate 2066/67 to 2072/73: hawkish_intensity | bank_rate 2066/67 to 2072/73: dovish_intensity | bank_rate 2066/67 to 2072/73: net_stance | repo_rate 2073/74 to 2082/83: hawkish_intensity | repo_rate 2073/74 to 2082/83: dovish_intensity | repo_rate 2073/74 to 2082/83: net_stance |
|---|---|---|---|---|---|---|---|---|---|
| frozen lexicon | 0.393 | -0.170 | 0.446 | 0.231 | 0.386 | -0.272 | 0.451 | 0.098 | 0.288 |
| document scope | -0.279 (-0.672) | -0.148 (+0.023) | 0.009 (-0.437) | -0.579 (-0.810) | 0.231 (-0.154) | -0.424 (-0.152) | -0.094 (-0.545) | 0.136 (+0.038) | -0.139 (-0.426) |
| window 8 | 0.297 (-0.095) | -0.187 (-0.016) | 0.327 (-0.119) | 0.231 (+0.000) | 0.386 (+0.000) | -0.231 (+0.041) | 0.090 (-0.361) | 0.098 (+0.000) | -0.270 (-0.557) |
| window 12 (frozen) | 0.393 (+0.000) | -0.170 (+0.000) | 0.446 (+0.000) | 0.231 (+0.000) | 0.386 (+0.000) | -0.272 (+0.000) | 0.451 (+0.000) | 0.098 (+0.000) | 0.288 (+0.000) |
| window 16 | 0.411 (+0.018) | -0.361 (-0.191) | 0.546 (+0.100) | 0.116 (-0.116) | 0.386 (+0.000) | -0.272 (+0.000) | 0.451 (+0.000) | 0.196 (+0.097) | 0.386 (+0.099) |
| without increase (direction) | 0.156 (-0.237) | -0.170 (+0.000) | 0.250 (-0.196) | 0.694 (+0.463) | 0.386 (+0.000) | 0.097 (+0.370) | -0.222 (-0.673) | 0.098 (+0.000) | -0.356 (-0.644) |
| without reduce (direction) | 0.423 (+0.030) | -0.119 (+0.051) | 0.540 (+0.094) | 0.231 (+0.000) | -0.270 (-0.656) | 0.350 (+0.623) | 0.451 (+0.000) | 0.426 (+0.327) | 0.192 (-0.095) |
| without outright sale (one_way) | 0.167 (-0.225) | -0.170 (+0.000) | 0.218 (-0.228) | -0.309 (-0.540) | 0.386 (+0.000) | -0.350 (-0.078) | 0.451 (+0.000) | 0.098 (+0.000) | 0.288 (+0.000) |
| without standing liquidity facility (one_way) | 0.393 (+0.000) | -0.133 (+0.037) | 0.297 (-0.149) | 0.231 (+0.000) | 0.270 (-0.116) | -0.309 (-0.036) | 0.451 (+0.000) | -0.030 (-0.128) | 0.249 (-0.039) |
| without reverse repo (one_way) | 0.553 (+0.160) | -0.179 (-0.009) | 0.570 (+0.123) | 0.386 (+0.154) | 0.154 (-0.231) | 0.021 (+0.294) | 0.684 (+0.233) | 0.030 (-0.068) | 0.588 (+0.300) |

## excluding_rate_terms

| variant | all_documents **pooled**: hawkish_intensity_excluding_rate_terms | all_documents **pooled**: dovish_intensity_excluding_rate_terms | all_documents **pooled**: net_stance_excluding_rate_terms | bank_rate 2066/67 to 2072/73: hawkish_intensity_excluding_rate_terms | bank_rate 2066/67 to 2072/73: dovish_intensity_excluding_rate_terms | bank_rate 2066/67 to 2072/73: net_stance_excluding_rate_terms | repo_rate 2073/74 to 2082/83: hawkish_intensity_excluding_rate_terms | repo_rate 2073/74 to 2082/83: dovish_intensity_excluding_rate_terms | repo_rate 2073/74 to 2082/83: net_stance_excluding_rate_terms |
|---|---|---|---|---|---|---|---|---|---|
| frozen lexicon | 0.308 | 0.192 | 0.189 | 0.231 | 0.386 | -0.272 | -0.218 | 0.196 | -0.191 |
| document scope | -0.310 (-0.618) | 0.267 (+0.075) | -0.333 (-0.522) | -0.501 (-0.733) | 0.231 (-0.154) | -0.428 (-0.156) | -0.494 (-0.276) | 0.136 (-0.060) | -0.601 (-0.410) |
| window 8 | 0.159 (-0.149) | 0.144 (-0.048) | 0.041 (-0.148) | 0.347 (+0.116) | 0.386 (+0.000) | -0.175 (+0.097) | -0.445 (-0.227) | 0.196 (+0.000) | -0.616 (-0.425) |
| window 12 (frozen) | 0.308 (+0.000) | 0.192 (+0.000) | 0.189 (+0.000) | 0.231 (+0.000) | 0.386 (+0.000) | -0.272 (+0.000) | -0.218 (+0.000) | 0.196 (+0.000) | -0.191 (+0.000) |
| window 16 | 0.326 (+0.018) | 0.148 (-0.044) | 0.221 (+0.031) | 0.116 (-0.116) | 0.386 (+0.000) | -0.272 (+0.000) | -0.218 (+0.000) | 0.289 (+0.094) | -0.107 (+0.084) |
| without increase (direction) | 0.129 (-0.179) | 0.192 (+0.000) | 0.058 (-0.131) | 0.694 (+0.463) | 0.386 (+0.000) | 0.097 (+0.370) | -0.445 (-0.227) | 0.196 (+0.000) | -0.470 (-0.278) |
| without reduce (direction) | 0.308 (+0.000) | -0.034 (-0.226) | 0.338 (+0.149) | 0.231 (+0.000) | -0.270 (-0.656) | 0.350 (+0.623) | -0.218 (+0.000) | 0.111 (-0.085) | -0.176 (+0.015) |
| without outright sale (one_way) | 0.072 (-0.236) | 0.192 (+0.000) | -0.018 (-0.207) | -0.309 (-0.540) | 0.386 (+0.000) | -0.350 (-0.078) | -0.218 (+0.000) | 0.196 (+0.000) | -0.191 (+0.000) |
| without standing liquidity facility (one_way) | 0.308 (+0.000) | 0.082 (-0.110) | -0.046 (-0.235) | 0.231 (+0.000) | 0.270 (-0.116) | -0.309 (-0.036) | -0.218 (+0.000) | -0.261 (-0.457) | -0.054 (+0.138) |
| without reverse repo (one_way) | 0.506 (+0.198) | 0.010 (-0.182) | 0.371 (+0.182) | 0.386 (+0.154) | 0.154 (-0.231) | 0.021 (+0.294) | 0.133 (+0.351) | -0.221 (-0.417) | 0.209 (+0.400) |

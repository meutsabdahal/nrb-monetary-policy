# Exploratory, not a test of H2: uncertainty over time and around shocks

- Written 2026-10-20 09:32 +0545 by scripts/11c_h2_exploratory.py; config `0e2bdcae00f8`.
- Measure: uncertainty_prop from `data/processed/lm_scores.csv`; scoring scope body.
- Shock statements (periods.shock, listed by the user): earthquake_2015 mp_2072_73; covid_2020_21 mp_2077_78, mp_2078_79.
- Neighbours: 2 before and 2 after (h2.exploratory.neighbours); the fiscal year is the first Bikram Sambat year of fy_bs.
- **Exploratory, conceived after the H2 result had been seen.** Neither analysis is a test of H2, and no p-value is computed or reported.

## Time trend

Spearman's rho of uncertainty_prop with the fiscal year, over 17 statements: -0.456.

## Each shock statement against its neighbours

difference = the statement's uncertainty_prop minus the mean of its neighbours (the statements before and after it in fiscal-year order, other shock statements skipped).

| shock | statement | value | before | mean before | after | mean after | mean of neighbours | difference | note |
|---|---|---|---|---|---|---|---|---|---|
| earthquake_2015 | mp_2072_73 | 0.00265 | mp_2070_71, mp_2071_72 | 0.00413 | mp_2073_74, mp_2074_75 | 0.00407 | 0.00410 | -0.00146 |  |
| covid_2020_21 | mp_2077_78 | 0.00284 | mp_2075_76, mp_2076_77 | 0.00143 | mp_2079_80, mp_2080_81 | 0.00438 | 0.00290 | -0.00006 |  |
| covid_2020_21 | mp_2078_79 | 0.00412 | mp_2075_76, mp_2076_77 | 0.00143 | mp_2079_80, mp_2080_81 | 0.00438 | 0.00290 | 0.00122 |  |

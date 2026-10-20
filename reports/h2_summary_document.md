# H2: uncertainty in shock and stable statements

- Written 2026-10-20 09:22 +0545 by scripts/11_h2.py; config `6882cef8081f`.
- Shock statements (periods.shock, listed by the user): earthquake_2015 mp_2072_73; covid_2020_21 mp_2077_78, mp_2078_79. Every other LM-scored statement is stable.
- Not LM-scored, left out: none.
- Bootstrap: 10000 draws, seed 20261018, 95% percentile interval.
- Scoring scope: document (nrbnlp.scope; scoring_scope in config).
- Measure roles (h2.modal_confidence): uncertainty_prop tested; modal_confidence descriptive.
- Tested in H2: uncertainty_prop. A measure marked descriptive is reported with each group's mean and SD only.
- Cohen's d is (mean shock - mean stable) / pooled SD. The interval is a percentile bootstrap, resampling each group within itself.
- *Flipped by* names each statement whose removal reverses the sign of d.
- Figure: `reports/figures/h2_uncertainty_document.png`.

## uncertainty_prop

| comparison | n shock | n stable | mean shock | mean stable | d | interval | leave-one-out d | flipped by | note |
|---|---|---|---|---|---|---|---|---|---|
| all_shocks | 3 | 14 | 0.00332 | 0.00398 | -0.62 | -1.65 to 0.02 | -0.89 to -0.46 | none |  |
| earthquake_2015 | 1 | 14 | 0.00320 | 0.00398 | -0.69 | -1.65 to -0.17 | -0.96 to -0.61 | none | one shock statement: its group has no spread of its own |
| covid_2020_21 | 2 | 14 | 0.00338 | 0.00398 | -0.54 | -1.61 to 0.16 | -0.85 to -0.20 | none |  |

## modal_confidence (descriptive, not tested)

| comparison | n shock | n stable | mean shock | mean stable | SD shock | SD stable |
|---|---|---|---|---|---|---|
| all_shocks | 3 | 14 | 0.977 | 0.940 | 0.005 | 0.039 |
| earthquake_2015 | 1 | 14 | 0.979 | 0.940 | n/a | 0.039 |
| covid_2020_21 | 2 | 14 | 0.977 | 0.940 | 0.007 | 0.039 |

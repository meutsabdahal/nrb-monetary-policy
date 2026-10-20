# H2: uncertainty in shock and stable statements

- Written 2026-10-20 08:57 +0545 by scripts/11_h2.py; config `5e80cc3a207a`.
- Shock statements (periods.shock, listed by the user): earthquake_2015 mp_2072_73; covid_2020_21 mp_2077_78, mp_2078_79. Every other LM-scored statement is stable.
- Not LM-scored, left out: none.
- Bootstrap: 10000 draws, seed 20261018, 95% percentile interval.
- Scoring scope: body (nrbnlp.scope; scoring_scope in config).
- Measure roles (h2.modal_confidence): uncertainty_prop tested; modal_confidence descriptive.
- Tested in H2: uncertainty_prop. A measure marked descriptive is reported with each group's mean and SD only.
- Cohen's d is (mean shock - mean stable) / pooled SD. The interval is a percentile bootstrap, resampling each group within itself.
- *Flipped by* names each statement whose removal reverses the sign of d.
- Figure: `reports/figures/h2_uncertainty.png`.

## uncertainty_prop

| comparison | n shock | n stable | mean shock | mean stable | d | interval | leave-one-out d | flipped by | note |
|---|---|---|---|---|---|---|---|---|---|
| all_shocks | 3 | 14 | 0.00320 | 0.00436 | -0.73 | -1.96 to -0.01 | -1.05 to -0.54 | none |  |
| earthquake_2015 | 1 | 14 | 0.00265 | 0.00436 | -1.03 | -2.24 to -0.49 | -1.39 to -0.96 | none | one shock statement: its group has no spread of its own |
| covid_2020_21 | 2 | 14 | 0.00348 | 0.00436 | -0.54 | -1.68 to 0.21 | -0.91 to -0.14 | none |  |

## modal_confidence (descriptive, not tested)

| comparison | n shock | n stable | mean shock | mean stable | SD shock | SD stable |
|---|---|---|---|---|---|---|
| all_shocks | 3 | 14 | 0.975 | 0.922 | 0.003 | 0.054 |
| earthquake_2015 | 1 | 14 | 0.977 | 0.922 | n/a | 0.054 |
| covid_2020_21 | 2 | 14 | 0.974 | 0.922 | 0.004 | 0.054 |

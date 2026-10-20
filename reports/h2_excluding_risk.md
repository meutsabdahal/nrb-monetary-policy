# H2 variant: uncertainty excluding the risk family

- Written 2026-10-20 09:27 +0545 by scripts/11b_h2_excluding_risk.py; config `3cc741e17e98`, dictionary sha256 `e2d1328682ba`.
- Variant uncertainty_excluding_risk: uncertainty_prop without RISK, RISKS, RISKY (sensitivity.risk_family). They are 182 of the 599 uncertainty words (0.304); per statement in `reports/h2_excluding_risk_scores.csv`.
- Recounted from the segments; the recount reproduces total_words, uncertainty_count of `data/processed/lm_scores.csv` for all 17 statements.
- Shock statements (periods.shock, listed by the user): earthquake_2015 mp_2072_73; covid_2020_21 mp_2077_78, mp_2078_79. Every other LM-scored statement is stable.
- Bootstrap: 10000 draws, seed 20261018, 95% percentile interval, as for the H2 primary result (`reports/h2_summary.md`).
- Scoring scope: body (nrbnlp.scope; scoring_scope in config).
- A sensitivity variant, declared before any H2 result (fifth amendment of the decision log). It is reported next to the H2 primary result and replaces nothing.
- Cohen's d is (mean shock - mean stable) / pooled SD. The interval is a percentile bootstrap, resampling each group within itself.
- *Flipped by* names each statement whose removal reverses the sign of d.

## uncertainty_excluding_risk_prop

| comparison | n shock | n stable | mean shock | mean stable | d | interval | leave-one-out d | flipped by | note |
|---|---|---|---|---|---|---|---|---|---|
| all_shocks | 3 | 14 | 0.00223 | 0.00299 | -0.63 | -1.54 to 0.20 | -0.98 to -0.38 | none |  |
| earthquake_2015 | 1 | 14 | 0.00195 | 0.00299 | -0.82 | -1.50 to -0.38 | -1.00 to -0.75 | none | one shock statement: its group has no spread of its own |
| covid_2020_21 | 2 | 14 | 0.00237 | 0.00299 | -0.50 | -1.55 to 0.51 | -1.06 to 0.08 | mp_2077_78 |  |

# Share of LM uncertainty hits that are risk words or REVISED

- **Date:** 2026-10-19. Run at 09:04:34 +0545, after commit `cfe58dd`.
- **Question:** per statement and in both scopes, what share of the LM uncertainty hits are RISK, RISKS, RISKY or REVISED? No shock grouping.
- **Config hash:** `d78e4d642f4d` (was `7b93d71396cc`).
  - **`lm.word_shares` (new):** `words: [RISK, RISKS, RISKY, REVISED]`, `path: reports/lm_word_shares.csv`.
  - **`sensitivity`:** `variants` gains `uncertainty_excluding_risk` and `risk_family` is added. That change belongs to the fifth amendment of the decision log, and nothing here reads it.
- **Why:** the agreement run's driver sentences (`2026-10-19_agreement-finbert-lm.md`), and diagnostic 4 of `2026-10-17_lm-scores.md`.
- **Data read:** the segment files of the 15 statements, the LM dictionary and the two LM score files (for the cross-check). No rate data. `11_h2.py` was not run.

## Command

```
uv run python scripts/06c_lm_word_shares.py
```

- **What 06c does:** the script is new and runs in `make all` after 06. It counts each statement's Uncertainty hits the way 06 counts them (positive years; the month rule as of `a79a071`) in both scopes, and gives the hits of each configured word and their combined share.
- **Cross-check:** each statement's hit count must equal `uncertainty_count` in the LM score file of that scope. It did in both, `lm_scores.csv` and `lm_scores_document.csv`.
- **Reported only:** no word is removed from any measure.

## Result: `reports/lm_word_shares.csv`

"Share" is the four words' hits over all uncertainty hits; "risk family" is RISK, RISKS and RISKY alone.

| doc_id | body hits | RISK | RISKS | RISKY | REVISED | share | risk family | document hits | RISK | RISKS | RISKY | REVISED | share | risk family |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| mp_2067_68 | 90 | 18 | 4 | 1 | 10 | 0.367 | 0.256 | 107 | 23 | 6 | 1 | 18 | 0.449 | 0.280 |
| mp_2069_70 | 66 | 17 | 4 | 2 | 1 | 0.364 | 0.348 | 81 | 20 | 5 | 2 | 5 | 0.395 | 0.333 |
| mp_2070_71 | 34 | 7 | 8 | 0 | 1 | 0.471 | 0.441 | 55 | 16 | 9 | 1 | 8 | 0.618 | 0.473 |
| mp_2071_72 | 24 | 8 | 2 | 0 | 1 | 0.458 | 0.417 | 39 | 11 | 5 | 0 | 4 | 0.513 | 0.410 |
| mp_2072_73 | 19 | 4 | 1 | 0 | 0 | 0.263 | 0.263 | 41 | 14 | 1 | 0 | 5 | 0.488 | 0.366 |
| mp_2073_74 | 27 | 12 | 0 | 0 | 2 | 0.519 | 0.444 | 42 | 14 | 1 | 0 | 7 | 0.524 | 0.357 |
| mp_2074_75 | 28 | 10 | 2 | 0 | 4 | 0.571 | 0.429 | 46 | 19 | 2 | 0 | 11 | 0.696 | 0.457 |
| mp_2075_76 | 10 | 1 | 0 | 0 | 3 | 0.400 | 0.100 | 15 | 1 | 0 | 0 | 7 | 0.533 | 0.067 |
| mp_2076_77 | 5 | 0 | 0 | 0 | 0 | 0.000 | 0.000 | 11 | 0 | 0 | 0 | 5 | 0.455 | 0.000 |
| mp_2077_78 | 19 | 7 | 1 | 0 | 4 | 0.632 | 0.421 | 25 | 7 | 1 | 0 | 9 | 0.680 | 0.320 |
| mp_2078_79 | 28 | 5 | 2 | 0 | 6 | 0.464 | 0.250 | 53 | 12 | 3 | 0 | 16 | 0.585 | 0.283 |
| mp_2079_80 | 21 | 4 | 1 | 0 | 0 | 0.238 | 0.238 | 41 | 9 | 3 | 0 | 9 | 0.512 | 0.293 |
| mp_2080_81 | 37 | 6 | 3 | 0 | 4 | 0.351 | 0.243 | 37 | 6 | 3 | 0 | 4 | 0.351 | 0.243 |
| mp_2081_82 | 31 | 4 | 4 | 0 | 6 | 0.452 | 0.258 | 41 | 9 | 5 | 0 | 9 | 0.561 | 0.341 |
| mp_2082_83 | 25 | 9 | 4 | 0 | 3 | 0.640 | 0.520 | 26 | 9 | 4 | 0 | 3 | 0.615 | 0.500 |

**All statements:**

| scope | uncertainty hits | RISK | RISKS | RISKY | REVISED | four words | share | risk family | share |
|---|---|---|---|---|---|---|---|---|---|
| body | 464 | 112 | 36 | 3 | 45 | 196 | 0.422 | 151 | 0.325 |
| document | 660 | 170 | 48 | 4 | 120 | 342 | 0.518 | 222 | 0.336 |

- **Body:** the four words' share runs from 0.000 (mp_2076_77, 5 hits) to 0.640 (mp_2082_83), median 0.452. The risk family's share runs from 0.000 to 0.520 (mp_2082_83), median 0.263.
- **Document:** the four words' share runs from 0.351 (mp_2080_81) to 0.696 (mp_2074_75), median 0.524.
- **REVISED and the scope:** REVISED is 45 of 464 body hits and 120 of 660 document hits. Most of it lies outside the body.

## Decision

Reported only. No word was removed from the primary measure, which stays as decision 8 left it (fifth amendment, E1, of the decision log). The risk-family variant is declared there (E2), and the limitation is stated in `notes/limitations.md` (15).

## Caveats

- **Forms, not senses.** The table counts word forms, not senses. Some risk hits are genuine uncertainty ("downside risks", "upward risks to prices"), so the share is an upper bound on domain and procedural uses. How many of the hits are domain senses was not measured.
- **Small counts.** Some statements have few hits (mp_2076_77 has 5 in the body, mp_2075_76 has 10), so their shares move a lot with one word.
- **Held-out statements included.** The table covers all 15 statements, lexicon_test included, with no shock grouping. LM is not derived from the split.

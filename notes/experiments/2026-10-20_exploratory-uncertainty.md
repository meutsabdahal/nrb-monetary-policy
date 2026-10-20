# Exploratory: LM uncertainty over time and around each shock (step 8.12, part D)

**Exploratory, not a test of H2.** Both analyses were conceived after the H2 result had been seen. The user asked for them on 2026-10-20, after reading `2026-10-20_h2.md`.

- **Date:** 2026-10-20. This plan was written at 09:31 +0545, before `scripts/11c_h2_exploratory.py` had ever run. The plan, the code and the config were committed together before the run. The results section was added after it.
- **Question:**
  1. Does LM uncertainty trend with time across the 17 statements?
  2. How does each shock statement compare with the statements around it?
- **Config hash:** `0e2bdcae00f8` (the plan commit `5abd51d` added `h2.exploratory`).
- **Command:** `uv run python scripts/11c_h2_exploratory.py`, once.

## Plan (written before running)

- **Measure:** `uncertainty_prop`, H2's primary measure, from `data/processed/lm_scores.csv`, in the body scope (the configured `scoring_scope`). All 17 statements are LM-scored.
- **1. Time trend:**
  - Spearman's rho between `uncertainty_prop` and the fiscal year, over all 17 statements.
  - The fiscal year is the first Bikram Sambat year of `fy_bs` (2066 for "2066/67").
  - Rho and n are reported, and nothing else.
- **2. Each shock statement against its neighbours:**
  - **Which statements:** each statement in `periods.shock`: mp_2072_73 (earthquake_2015); mp_2077_78 and mp_2078_79 (covid_2020_21).
  - **Its neighbours:** the 2 statements before it and the 2 after it in fiscal-year order (`h2.exploratory.neighbours: 2`), skipping other shock statements and any statement without a value.
  - **The difference:** the shock statement's value minus the mean of its four neighbours. The means of the two before and the two after are shown as well.
  - **The neighbours** follow from the fiscal-year order and the shock lists alone:
    - mp_2072_73: mp_2070_71 and mp_2071_72 before; mp_2073_74 and mp_2074_75 after;
    - mp_2077_78: mp_2075_76 and mp_2076_77 before; mp_2079_80 and mp_2080_81 after (mp_2078_79 skipped);
    - mp_2078_79: mp_2075_76 and mp_2076_77 before (mp_2077_78 skipped); mp_2079_80 and mp_2080_81 after.

    The two COVID statements therefore share their neighbours.
- **Reporting:** rho and differences only. No p-value, interval or test is computed or reported. Neither result is evidence for or against H2.
- **Not done:** the same analyses on the risk-free variant or in the document scope. They were not asked for, and adding them after this plan would multiply the looks.

## What had been seen before this plan

- **The H2 result:** d below zero in every comparison (`2026-10-20_h2.md`). Also the variant and the document scope (`2026-10-20_sensitivity-and-document-scope.md`).
- **Every per-statement value that both analyses use.**
  - They were printed by 06 on 2026-10-20, written to `reports/h2_excluding_risk_scores.csv`, and drawn in `reports/figures/h2_uncertainty.png`.
  - The H2 log already describes the time pattern: higher values from 2066/67 to 2070/71, the lowest in 2075/76 and 2076/77.
  - So the direction of both results could be read off the figure before running. The plan fixes only how they are computed and reported.

## Code (committed with this plan)

- **`nrbnlp.h2`:** `time_trend`, `neighbour_differences` and `exploratory_markdown`.
- **`scripts/11c_h2_exploratory.py`:** refuses, as 11 does, unless the shock lists are confirmed. It writes `reports/h2_exploratory.csv` and `reports/h2_exploratory.md`, and is in `make all` after 11b.
- **Config:** `h2.exploratory` (`neighbours: 2`, table, summary).
- **Tests:** synthetic and hand-computed:
  - a rising series gives rho 1 and a falling one -1;
  - the neighbours skip other shocks;
  - a short side is noted;
  - the summary is labelled and has no p-value;
  - the script writes its two files and refuses unconfirmed shock lists.

## Result (added after the run)

- **The run:** 11c ran once, from 09:32:41 to 09:32:43 +0545, after the plan commit `5abd51d`. It wrote `reports/h2_exploratory.csv` and `reports/h2_exploratory.md`.
- **Neighbours:** they are exactly the ones the plan lists.
- **Exploratory, not a test of H2; no p-value.**

### 1. Time trend

Spearman's rho of `uncertainty_prop` with the fiscal year, over 17 statements, is **-0.456**. LM uncertainty tends to fall over the period.

### 2. Each shock statement against its neighbours

In the table, value and means are `uncertainty_prop`. The difference is the value minus the mean of the four neighbours, also shown per 100 words.

| shock | statement | value | mean of the 2 before | mean of the 2 after | mean of the 4 | difference | per 100 words |
|---|---|---|---|---|---|---|---|
| earthquake_2015 | mp_2072_73 | 0.00265 | 0.00413 (mp_2070_71, mp_2071_72) | 0.00407 (mp_2073_74, mp_2074_75) | 0.00410 | -0.00146 | -0.146 |
| covid_2020_21 | mp_2077_78 | 0.00284 | 0.00143 (mp_2075_76, mp_2076_77) | 0.00438 (mp_2079_80, mp_2080_81) | 0.00290 | -0.00006 | -0.006 |
| covid_2020_21 | mp_2078_79 | 0.00412 | 0.00143 (mp_2075_76, mp_2076_77) | 0.00438 (mp_2079_80, mp_2080_81) | 0.00290 | +0.00122 | +0.122 |

- **mp_2072_73 (earthquake)** is below its neighbours on both sides, which are close to each other (0.00413 and 0.00407).
- **mp_2077_78 (COVID)** is about level with the mean of its four neighbours. It sits between a low pair before and a higher pair after.
- **mp_2078_79 (COVID)** is above the mean of its neighbours, well above the pair before and a little below the pair after.

## Decision

Both figures are recorded as exploratory description only, and nothing is changed because of them. The H2 result, its shock lists and its measure stand as in `2026-10-20_h2.md`.

## Caveats

- **Conceived after the H2 result,** with every input value already seen (see above). These are descriptions, not tests, and must not be read as confirming or explaining the H2 result.
- **The neighbour means are means of two statements on each side.** The two COVID statements share their neighbours, and the pair before them (mp_2075_76, mp_2076_77) holds the two lowest values in the series. So the difference depends heavily on which statements happen to sit beside a shock.
- **The trend is a rank correlation over 17 yearly statements,** whose structure and length change over the period (limitations 6 and 7).
- **Uncertainty_prop counts the risk family** (limitation 15). These analyses were not repeated on the risk-free variant or in the document scope, as the plan says.

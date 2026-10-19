# Documented rate blanks, two statements added, shock dates confirmed

- **Date:** 2026-10-19. Extraction and segmentation ran at 13:57:20 +0545. Everything here comes after the lexicon freeze (`fc8ca44`, tag `lexicon-v1-frozen`) and the registry facts (`5498c24`).
- **Question:**
  1. How does the registry document the two rate cells the sources leave undefined?
  2. Can mp_2068_69 and mp_2066_67 be added from NRB's site, and what are their segment counts?
  3. Were the shock statements released after their shocks?
- **Config hash:** `b90ea797656e` (was `b7b442d37fe6`). `registry.required` gains rate_status, and `periods.confirmed` is now true.
- **Command:**
  - `curl` downloads into `data/raw/en` and `data/raw/ne`;
  - `uv run python scripts/02_extract.py --doc mp_2066_67 --doc mp_2068_69`;
  - `uv run python scripts/03_segment.py --doc mp_2066_67 --doc mp_2068_69`;
  - `uv run python scripts/03b_headings.py`, `scripts/03c_body_scope.py`, `scripts/04_baseline.py` (not `--accept`), `scripts/01b_validate_registry.py`.
- **Not run:** 09 and every other analysis script. No stance, LM or FinBERT figure exists for either new statement.

## 1. rate_status (the user's decisions)

- **The columns:**
  - `rate_status` is one of:
    - fixed;
    - no_fixed_rate: level and change undefined, so policy_rate, rate_change_bp and rate_direction are blank;
    - change_undefined: level known, change undefined, so rate_change_bp and rate_direction are blank.
  - `rate_status_reason` is required for the latter two.
  - Both columns are rate data: they are in `RATE_COLUMNS`, so the leakage guard refuses them.
- **The validator** accepts a blank rate cell only when `rate_status` documents it. It also refuses a value entered in a cell the status leaves undefined. rate_status is in `registry.required`; an unavailable statement may leave it blank, as its other policy facts.
- **H1** (`nrbnlp.h1.registry_facts`):
  - a statement with no_fixed_rate has no level, so the level tests skip it (NaN, dropped from every correlation);
  - an undefined change is missing, never a problem, both as the statement's own change and as the previous statement's next change.
- **The out-of-sample check** (`nrbnlp.stance_oos.rate_table`, used by 09) applies the same rule to the level: a statement without one is no problem, no fit uses it, and its rows are noted "no fixed policy rate". Claude added this so that 09 does not stop on mp_2073_74; it was not run.
- **The entries:**
  - mp_2073_74: no_fixed_rate. "The statement names the two-week repo rate as its policy rate but sets it as the interbank rate plus 200 basis points, with no level (p. 11)."
  - mp_2074_75: change_undefined, policy_rate 5.0 kept. "No fixed policy rate was in force before it; the repo auction rate floated between 3.72 and 4.88 percent (p. 19)." The reason also records the timing conflict: NRB's bulletin shows 5.0 from mid-July 2017, while the 2018/19 statement (pdf p. 8) says the corridor came into operation in November 2017. The statement's own figure is used.
  - Every other statement with facts: fixed. mp_2066_67 has no facts yet, so its rate_status is blank.
- **Tests:**
  - registry: documented blanks for both statuses; undocumented blanks fail; a reason is required; an entered value fails; an unknown status fails; an unavailable statement may leave it blank; the leakage guard covers both columns;
  - H1: no problem and NaN for an undefined level or change, including as the previous statement's next change; entered values and unknown statuses are problems; the level test's n drops by one and the next-change test's by one;
  - stance_oos: no level, no problem, and an entered level is a problem.

  500 tests pass (485 before), and ruff is clean. One older pipeline test built a complete row without the new columns and was updated.

## 2. The two statements added

| doc_id | split | file | NRB URL | pages | sha256 |
|---|---|---|---|---|---|
| mp_2068_69 | lexicon_test | en | https://www.nrb.org.np/contents/uploads/2019/12/Monetary_Policy_in_English-2011-12_Report.pdf | 66 | `62547a29233c2056476f3a3a9e422400aab0918a78bf57fc027d9764d156a74a` |
| mp_2068_69 | lexicon_test | ne | https://www.nrb.org.np/contents/uploads/2019/12/Monetary_Policy_in_Nepali-2068-69_Full-Text.pdf | 74 | `eddaf822e693d73f6df500b3033c0f19126f0ac55954e9b3e0de36f7724da62d` |
| mp_2066_67 | lexicon_dev | en | https://www.nrb.org.np/contents/uploads/2019/12/Monetary_Policy_in_English-2009-10_Report.pdf | 73 | `17c98eadeba7173c40ebe16e5c443a507e955a245e7cd0194155e551833dc42f` |
| mp_2066_67 | lexicon_dev | ne | https://www.nrb.org.np/contents/uploads/2019/12/Monetary_Policy_in_Nepali-2066-67_Full_Text.pdf | 50 | `66e469232f60e40c13c9c2a4ecee2a1b949700378e57ce2726bacf813e9a7cd3` |

- **Where they are:** saved under the registry's expected names in `data/raw` (git-ignored), and both statements are now `available`.
- **Checks on the sources:**
  - NRB's Nepali 2069-70 PDF, from the same URL pattern, is byte for byte the Nepali PDF already in the corpus for mp_2069_70.
  - The English mp_2068_69 file is the same file whose pp. 2 and 20 sourced its registry facts.
  - The English mp_2066_67 cover (p. 2, the only page read) says "Fiscal Year 2009/10, Delivered by Governor Mr. Deependra Bahadur Kshetry on July 24, 2009". That falls in his NRB-listed term (January 15, 2009 to July 26, 2009). Its policy facts are not entered.
- **Extraction** (English only; the Nepali PDFs are not extracted, since that step belongs to the optional MT check):
  - mp_2066_67: 73 pages, 43 tables, no rotated or empty page, 180,740 characters;
  - mp_2068_69: 66 pages, 43 tables, no rotated or empty page, 169,968 characters.
- **Segmentation and body labels:**

| doc_id | segments | prose | debris | suspected splices | headings | prose outside any section | body segments | body share |
|---|---|---|---|---|---|---|---|---|
| mp_2066_67 | 2,526 | 907 | 1,619 | 0 | 19 | 365 | 537 | 0.592 |
| mp_2068_69 | 3,074 | 762 | 2,312 | 0 | 19 | 321 | 435 | 0.571 |

- **The rest of the corpus is untouched:** the headings and body-scope reports' rows for the 15 earlier statements are byte for byte unchanged.
- **Baseline (04, not accepted):**
  - Every earlier statement is within tolerance. The run fails only because mp_2066_67 and mp_2068_69 are "not in the baseline".
  - Words: 27,507 and 25,835. Token `c23c76bbc4`.
  - Acceptance is the user's (`scripts/04_baseline.py --accept c23c76bbc4`).

## What was read of the held-out mp_2068_69

- **In this step:** none of its text was shown. Extraction, segmentation and the reports printed counts only.
- **In the registry step:**
  - Its cover pages (pp. 1 to 3) were printed.
  - A keyword search over its whole text ("bank rate", "policy rate", "repo rate") printed short passages around each match, from pp. 12, 20, 30 and 57.
  - The values entered come from pp. 2 and 20 only. Pages 12, 30 and 57 were seen as search output and not used.
  - This is recorded as it happened, rather than "only pp. 2 and 20 were read", which would not be accurate.
- **Never:** no stance, LM or FinBERT figure was produced for it, and it was not scored.

## mp_2066_67 joined lexicon_dev after the freeze

- **It took no part in deriving the lexicon.** R1, the R6 worksheet and every judgement were made on the 7 other lexicon_dev statements while it was unavailable, and the lexicon was frozen before it was added (`40b1dd07b762`).
- **What this means for reruns:** 07, 07b, 07c and 06b read every available lexicon_dev statement, so a rerun would now read it.
  - It would give R1 counts and an R6 worksheet that differ from the frozen record.
  - 07 would stop if the withheld block changed, since the lexicon is frozen.
  - None of them was run. The frozen record stands as committed.

## 4. Validator

8 problems, all mp_2066_67's policy facts, which are not entered: release_date, governor, policy_rate, rate_type, rate_change_bp, rate_direction, rate_status and rate_source, each blank.

## 5. Shock periods

| shock | statement | release_date |
|---|---|---|
| earthquake, April 2015 | mp_2072_73 | 2015-07-23 |
| COVID, from early 2020 | mp_2077_78 | 2020-07-17 |
| COVID, from early 2020 | mp_2078_79 | 2021-08-13 |

Each was released after its shock, so `periods.confirmed` is true, as the user instructed. The shock dates are as the user gave them; no other date was used.

## Decision

- **rate_status** is in place.
- **Both statements are available,** extracted, segmented and body-labelled.
- **The baseline and mp_2066_67's facts wait for the user.** The baseline needs accepting with the token above, and mp_2066_67's policy facts need entering, which would clear the validator.
- **`periods.confirmed` is true.**

## Caveats

- **mp_2066_67 is a post-freeze lexicon_dev statement.** Any rerun of the derivation or audit scripts would read it, unless they are made to leave it out; that is the user's decision. Its stance scores, when 09 runs, come from the frozen lexicon like every other statement's.
- **mp_2068_69 is now an available held-out statement.** It enters 09's held-out scoring, which is run once.
- **H1's eras change.** With mp_2066_67 available and its rate_type blank, H1's registry check names its four blank rate facts. With mp_2073_74 typed repo_rate, the bank_rate era is 2067/68 to 2072/73 and the repo_rate era 2073/74 to 2082/83.

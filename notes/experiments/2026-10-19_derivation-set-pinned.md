# The lexicon derivation set is pinned

- **Date:** 2026-10-19. The reruns ran at 14:08:58 +0545, before any stance, H1 or H2 result.
- **Question:** mp_2066_67 joined lexicon_dev after the freeze. Can the derivation and audit scripts be held to the statements they actually read, so that a rerun (step 8.13) reproduces the frozen record?
- **Config hash:** `5e80cc3a207a` (was `b90ea797656e`).
- **Command:**
  - `uv run python scripts/07_derive_lexicon.py`
  - `uv run python scripts/07b_audit.py`
  - `uv run python scripts/07c_r6_purity.py`
  - `uv run python scripts/06b_lm_may_check.py`
  - then `git diff` of the frozen record. 09 and the analysis scripts were not run.

## What changed

- **Config:** `splits.lexicon_derivation_docs` lists the 7 statements R1, the R6 audit, R6 purity and the LM "may" check read before the freeze: mp_2067_68, mp_2069_70, mp_2070_71, mp_2071_72, mp_2072_73, mp_2073_74, mp_2075_76. It is not part of the drawn split, which is unchanged. `lm.may_check.split` now names this list instead of lexicon_dev.
- **Code:** `nrbnlp.splits.derivation_docs` returns the list. It refuses a statement outside lexicon_dev or a duplicate. 07 and `nrbnlp.lexicon_derivation.r6_audit` (used by 07b and 07c) read only it, and 06b reads it through `lm.may_check.split`. The leakage guard is still called first.
- **Decision log:** the thirteenth amendment (M1, M2).

## Result: the reruns reproduce the frozen record

- **07:**
  - "data/stance_lexicon/hawkish_dovish.yaml is frozen; R1 reproduces its withheld_by_r1 block".
  - Read 7 statements (mp_2067_68, mp_2069_70, mp_2070_71, mp_2071_72, mp_2072_73, mp_2073_74, mp_2075_76), 2,400 prose segments.
- **07b:** read 7 statements, 2,400 prose segments, 16 segments naming another central bank. "reports/r6_worksheet.csv holds judgements and its rows are unchanged: kept as it is"; 37 rows.
- **07c:** below min_purity: none; lexicon sha256 `40b1dd07b762`.
- **06b** (it never rewrites its file) printed the figures logged on 2026-10-19 at 08:56, line for line:
  - strata month 60 / 25, modal 20 / 18;
  - precision and recall 1.000 for both passes, all rows and body rows;
  - agreement 43 of 43, kappa 1.000.
- **`git diff`** of these files after the reruns is empty, so all of them are byte for byte as committed:
  - `reports/r1_counts.csv`, `reports/r6_worksheet.csv`, `reports/r6_summary.csv`, `reports/r6_purity.csv`, `reports/lm_may_check.csv`;
  - `data/stance_lexicon/`.
- **Tests:**
  - The 07 and audit projects now have a third lexicon_dev statement outside the derivation set, with the same text as the one inside. R1 counts and the worksheet still hold only the statement in the set.
  - With the old line (`splits["lexicon_dev"]`) put back in 07 and `r6_audit`, both tests fail; restored, both pass.
  - `test_splits` checks that the config's set is lexicon_dev without mp_2066_67, 7 statements, and that 06b reads it. It also checks that a set outside lexicon_dev, or with a duplicate, is refused.
  - 502 tests pass, and ruff is clean.

## Decision

The derivation set is pinned, and any rerun of 07, 07b, 07c or 06b reproduces the frozen record. mp_2066_67 stays lexicon_dev for the analysis: it joins the development fit in 09, but took no part in deriving the lexicon.

## Note for step 8.11

LM (06) and FinBERT (08) scores do not yet exist for mp_2066_67 and mp_2068_69. Both must be scored before H2 and the agreement run.

## Caveats

- **The scripts' own line still says "lexicon_dev documents read".** What they read is the pinned set inside lexicon_dev, as this log and the scripts' docstrings say.
- **Other scripts read all of lexicon_dev,** including 09's development fit. That is intended: the pin covers lexicon derivation and its checks only.

# The held-out stance test, run once (step 8.10)

- **Date:** 2026-10-20. The checks ran just before 09, which ran once, from 08:36:16 to 08:36:26 +0545.
- **Question:** Does each stance measure track the policy rate level? The measures are hawkish and dovish intensity, with net stance as a secondary figure, each in both versions (all terms, and excluding rate terms). Each is fitted on lexicon_dev, and every lexicon_test statement is then predicted once with the frozen lexicon. The run also gives all documents together, leave-one-out, and the results by rate_type.
- **Config hash:** `5e80cc3a207a`. Lexicon sha256 `40b1dd07b762` (frozen). scoring_scope `body`.
- **Command:** `uv run python scripts/09_stance_oos.py`, run once.
- **Outputs:**
  - `data/processed/stance_scores.csv` (local, git-ignored);
  - `reports/stance_oos.csv` (612 rows, not committed in this step);
  - `reports/stance_oos.md` (the script's own summary);
  - the step summary, `reports/stance_oos_heldout.md`, written by hand from these outputs.

## Checks before the run (all passed)

1. **The tag:** `lexicon-v1-frozen` exists, on `fc8ca44`.
2. **The digest:**
   - `nrbnlp.stance.load_lexicon` on the lexicon file and config's `stance` section gives `40b1dd07b762`, which equals `stance.frozen_lexicon_sha256`. `frozen: true`, 30 entries.
   - `git diff lexicon-v1-frozen -- data/stance_lexicon/` is empty.
   - The config diff since the tag touches only registry comments and `required`, `lm.may_check.split`, `periods.confirmed` and the new `splits.lexicon_derivation_docs`. Nothing in `stance` changed.
3. **The scope:** `scoring_scope: body`.
4. **The derivation set:** `splits.lexicon_derivation_docs` is unchanged. `git diff c1a4c61 HEAD -- config/config.yaml` is empty, and `c1a4c61` is the commit that pinned it.
5. **The registry:** `uv run python scripts/01b_validate_registry.py` printed "checked data/registry/corpus_registry.csv: 17 rows", OK (exit 0).

Before the run, `data/processed/stance_scores.csv` and every `reports/stance_oos*` file were absent, so no statement had been scored for stance. All 17 statements were segmented.

## Result

The full tables are in `reports/stance_oos_heldout.md`. **Every p-value is diagnostic only.**

### Groups

- **lexicon_dev fit (7):**
  - bank_rate: mp_2066_67, mp_2067_68, mp_2069_70, mp_2070_71, mp_2071_72, mp_2072_73;
  - repo_rate: mp_2075_76.
- **lexicon_test (9):**
  - bank_rate: mp_2068_69;
  - repo_rate: mp_2074_75, mp_2076_77, mp_2077_78, mp_2078_79, mp_2079_80, mp_2080_81, mp_2081_82, mp_2082_83.
- **Skipped: mp_2073_74 (lexicon_dev, repo_rate), because it has no level.**
  - rate_status is `no_fixed_rate`: the statement sets the repo rate as the interbank rate plus 200 basis points (registry, p. 11).
  - It was scored, but no fit uses it and it has no residual.
- **Nothing else** was skipped, unavailable or unsegmented.
- **By rate group:**
  - bank_rate: dev fit 6, held out 1, all 7, leave-one-out 7.
  - repo_rate: no dev fit (1 statement with a level), held out none of 8, all 9, leave-one-out 9.
  - pooled: dev fit 7, held out 9, all 16, leave-one-out 16.

### lexicon_dev fit (identical in both versions)

| rate group | measure | n | slope | r squared | rho | Spearman p (diagnostic) | slope p (diagnostic) | residual SD |
|---|---|---|---|---|---|---|---|---|
| bank_rate | hawkish | 6 | 0.087 | 0.050 | 0.278 | 0.594 | 0.672 | 0.282 |
| bank_rate | dovish | 6 | 0.185 | 0.065 | 0.370 | 0.470 | 0.625 | 0.521 |
| bank_rate | net (secondary) | 6 | -0.018 | 0.000 | -0.278 | 0.594 | 0.968 | 0.631 |
| repo_rate | all | 1 | no fit | | | | | |
| **pooled** | hawkish | 7 | 0.088 | 0.150 | 0.374 | 0.408 | 0.391 | 0.252 |
| **pooled** | dovish | 7 | 0.021 | 0.003 | 0.019 | 0.968 | 0.911 | 0.484 |
| **pooled** | net (secondary) | 7 | 0.102 | 0.044 | -0.057 | 0.904 | 0.651 | 0.572 |

### lexicon_test residuals (development SDs)

- **Within rate type:** only mp_2068_69 (bank_rate) has one. It is hawkish -0.35, dovish 0.26 and net -0.08, in both versions.
- **Pooled, all terms:**
  - beyond 1 SD: hawkish 3 of 9 (mp_2074_75 -1.51, mp_2078_79 1.88, mp_2080_81 2.24), dovish 2 (mp_2076_77 1.30, mp_2080_81 2.38), net 1 (mp_2074_75 -1.36);
  - beyond 2 SDs: mp_2080_81, on hawkish and on dovish.
- **Pooled, excluding rate terms:**
  - beyond 1 SD: hawkish 2 (mp_2074_75, mp_2078_79), dovish 1 (mp_2082_83 -1.23), net 2 (mp_2074_75 -1.36, mp_2082_83 2.23);
  - beyond 2 SDs: mp_2082_83 net.

### All documents

| rate group | version | hawkish slope (rho) | dovish slope (rho) | net slope (rho) |
|---|---|---|---|---|
| bank_rate, n 7 | both | 0.101 (0.231) | 0.165 (0.386) | -0.011 (-0.272) |
| repo_rate, n 9 | all terms | 0.118 (0.451) | 0.131 (0.098) | 0.060 (0.288) |
| repo_rate, n 9 | excluding | -0.034 (-0.218) | 0.057 (0.196) | -0.033 (-0.191) |
| **pooled**, n 16 | all terms | 0.065 (0.393) | -0.007 (-0.170) | 0.136 (0.446) |
| **pooled**, n 16 | excluding | 0.046 (0.308) | 0.050 (0.192) | 0.068 (0.189) |

- The smallest diagnostic p-values are both in the pooled all-terms net stance: slope p 0.053 (diagnostic) and Spearman p 0.083 (diagnostic).
- Every other diagnostic p-value is 0.132 or above.

### Leave-one-out

- **bank_rate:** every measure's slope changes sign depending on the statement left out:
  - hawkish -0.036 to 0.261;
  - dovish -0.120 to 0.464;
  - net -0.399 to 0.241.

  The largest residual is mp_2071_72's net stance, 6.17 SDs.
- **repo_rate, all terms:** every slope keeps its sign.
- **repo_rate, excluding rate terms:** no slope keeps its sign:
  - hawkish -0.063 to 0.011;
  - net -0.124 to 0.011, with mp_2082_83 at 5.35 SDs.
- **Pooled:** dovish with all terms is the only measure whose slope changes sign (-0.050 to 0.040).

### The two versions

- **Where they agree:** every statement from mp_2066_67 to mp_2075_76, and mp_2078_79, has the same figures in both versions. So the development fit and every bank_rate result are the same in both.
- **Where they differ:** in mp_2076_77, mp_2077_78, mp_2079_80, mp_2080_81, mp_2081_82 and mp_2082_83.
- **Why lexicon_dev agrees.** After the run, to find out, the engine's `segment_hits` was applied to the body prose of the lexicon_dev statements, with the frozen lexicon and its excluding-rate-terms copy. No lexicon_test text and no rate was read.
  - lexicon_dev has exactly one rate-term hit: "bank rate" in mp_2067_68, segment 367, hawkish. It is the R6 row judged y.
  - Without the rate terms, "refinance rate" in that segment takes the same "increased" and is scored hawkish. The hit counts are therefore equal.

## Decision

- The lexicon_test statements have now been scored, once, with the frozen lexicon `40b1dd07b762`, in the body scope. The results stand as recorded here and in `reports/stance_oos_heldout.md`.
- No threshold, split, lexicon term or setting was changed, before or after the run.
- These are the user's to start:
  - the step 4.2 document-scope run of 09;
  - 10_h1.py;
  - any held-out sensitivity variant (Decision 11; `sensitivity.allow_held_out_variants` is false).

## Caveats

- **Within type, the held-out test is one statement.** The repo_rate development set has one statement with a level, so the 8 repo_rate lexicon_test statements are predicted only by the flagged pooled fit. The log of 2026-10-18 named this risk before the registry existed.
- **The development fits are flat.** r squared is at most 0.150, and every diagnostic p-value is 0.391 or above. A small held-out residual therefore shows nearness to the development statements, not that stance follows the rate.
- **The rate terms and the repo_rate slopes.** In the repo_rate period, the positive hawkish slope (0.118) depends on the rate terms. It is -0.034 without them.
- **Very few scored segments:**
  - 0 to 3 hawkish and 0 to 5 dovish segments per statement;
  - one segment moves an intensity by 0.19 to 0.41 per 100 prose segments;
  - net stance rests on 3 to 11 hits, and on 1 hit for mp_2082_83 excluding rate terms.
- **The excluding-rate-terms version re-pairs direction words.**
  - In mp_2067_68 segment 367, "refinance rate" is scored hawkish with "increased", while segment 381 of the same statement says the refinance rate was reduced to 7 percent.
  - The re-paired hit has never been judged.
  - It is raised here for the user. Changing the engine or the lexicon after this result is not allowed without the user's decision (AGENTS.md section 1).
- **The generated summary's counts.** `reports/stance_oos.md` counts mp_2073_74 (no level) in "lexicon_dev repo_rate 2" and in its leave-one-out "documents" column: 10 repo_rate and 17 pooled, of which 9 and 16 have a residual. Fixing this in `summary_markdown` would need a rerun of 09 to take effect, so it is left for the user.
  - **Fixed on 2026-10-20 at 08:52, without rerunning 09:** the summary now counts only statements with a level, and was rewritten from the saved table by `scripts/09b_stance_oos_summary.py` (`2026-10-20_stance-oos-summary-counts.md`).
- **mp_2066_67** is in the development fit but took no part in deriving the lexicon.
- **Pooled rows** mix two instruments, bank_rate and repo_rate.

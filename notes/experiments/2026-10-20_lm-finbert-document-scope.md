# LM and FinBERT in the document scope for mp_2066_67 and mp_2068_69 (step 8.12, part B)

- **Date:** 2026-10-20, all times +0545:
  - 06 ran from 09:12:23;
  - 08 ran from 09:12:26 to 09:12:38.
- **Question:** Step 8.11.1 scored the two statements in the body scope only. Can they be scored in the document scope too, with every other statement's scores unchanged?
- **Config hash:**
  - `1b665c3890e8` during the runs, with `scoring_scope: document`, the documented way to run that scope;
  - `5e80cc3a207a` before and after. `scoring_scope` was set back to `body` right after the runs, and `git diff config/config.yaml` is empty.
- **Command:** with `scoring_scope: document`:
  - `uv run python scripts/06_score_lm.py`
  - `uv run python scripts/08_score_finbert.py`

## Result

| statement | LM total words | LM uncertainty_prop | strong / weak modal | modal confidence | FinBERT sentences | pos_minus_neg | share neutral |
|---|---|---|---|---|---|---|---|
| mp_2066_67 | 19,402 | 0.0042 | 162 / 11 | 0.9364 | 907 | 0.0994 | 0.6395 |
| mp_2068_69 | 17,721 | 0.0049 | 199 / 26 | 0.8844 | 762 | 0.1345 | 0.6339 |

- **LM:** dictionary sha256 `e2d1328682ba`; settings as in step 8.11.1.
- **FinBERT:** all 17 statements were read from the per-sentence cache (0 scored, 0.8 s). The cache serves both scopes, and step 8.11.1 had classified every prose segment of the two statements.

### Every other statement is unchanged

The five files below were copied to the scratchpad before the runs and compared, as text, afterwards.

| file | statements before / after | the other statements' rows | whole file |
|---|---|---|---|
| `data/processed/lm_scores_document.csv` | 15 / 17 | identical | 2 rows added |
| `data/processed/finbert_scores_document.csv` | 15 / 17 | identical | 2 rows added |
| `data/processed/finbert_sentences.csv` | 17 / 17 | identical | identical |
| `data/processed/lm_scores.csv` (body) | 17 / 17 | identical | identical |
| `data/processed/finbert_scores.csv` (body) | 17 / 17 | identical | identical |

## Decision

All 17 statements now have LM and FinBERT scores in both scopes, and no earlier score changed.

## Caveats

- **The tables are local** (`data/processed/` is git-ignored); this log is their record.
- **How the scope was set.** It was changed in config for the runs and put back; no other config key changed.

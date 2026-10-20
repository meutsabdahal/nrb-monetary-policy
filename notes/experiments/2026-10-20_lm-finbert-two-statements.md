# LM and FinBERT scores for mp_2066_67 and mp_2068_69 (step 8.11.1)

- **Date:** 2026-10-20, all times +0545:
  - the freeze checks ran at 08:54;
  - 06 ran from 08:55:08 to 08:55:09;
  - 08 ran from 08:55:14 to 08:56:18.
- **Question:** mp_2066_67 and mp_2068_69 were found after the LM and FinBERT runs and had neither score. Can both be scored in the body scope, with the other 15 statements' scores left exactly as they were? The new scores are needed before H2 and the agreement run (note in `2026-10-19_derivation-set-pinned.md`).
- **Config hash:** `5e80cc3a207a`. Lexicon sha256 `40b1dd07b762` (frozen). scoring_scope `body`.
- **Command:**
  - `uv run python scripts/06_score_lm.py`
  - `uv run python scripts/08_score_finbert.py`

  Neither script can score single statements. Each scores every segmented statement, and 08 reads the per-sentence cache for those it has already classified.

## Freeze checks, repeated from step 8.10 (all passed)

1. **The tag:** `lexicon-v1-frozen` is on `fc8ca44`.
2. **The digest:**
   - `nrbnlp.stance.load_lexicon` gives `40b1dd07b762`, equal to `stance.frozen_lexicon_sha256`. `frozen: true`, 30 entries.
   - `git diff lexicon-v1-frozen -- data/stance_lexicon/` is empty.
   - Parsed with yaml, config's `stance` section, `scoring_scope` and the drawn split are identical to the tag's.
3. **The scope:** `scoring_scope: body`.
4. **The derivation set:** `git diff c1a4c61 HEAD -- config/config.yaml` is empty, so `splits.lexicon_derivation_docs` is unchanged.
5. **The registry:** `scripts/01b_validate_registry.py` printed "checked data/registry/corpus_registry.csv: 17 rows", OK.

## Result

### LM (06)

- **Settings:** dictionary sha256 `e2d1328682ba`; positive_years_only true; the month rule as configured. Words per list: Uncertainty 297, Strong_Modal 19, Weak_Modal 27.
- **The two new statements:**

| statement | total words | uncertainty_prop | strong modal | weak modal | modal confidence |
|---|---|---|---|---|---|
| mp_2066_67 | 12,434 | 0.0055 | 107 | 11 | 0.9068 |
| mp_2068_69 | 10,977 | 0.0061 | 104 | 25 | 0.8062 |

### FinBERT (08)

- **The run:** model `ProsusAI/finbert` at `4556d1301521`, batch size 16, max length 512. 2 statements were scored and 15 read from the cache, in 58.4 s. No sentence was truncated.
- **The two new statements:**

| statement | body sentences | pos_minus_neg | share positive | share negative | share neutral |
|---|---|---|---|---|---|
| mp_2066_67 | 537 | 0.1195 | 0.3482 | 0.1993 | 0.4525 |
| mp_2068_69 | 435 | 0.1684 | 0.3586 | 0.1885 | 0.4529 |

The body sentence counts equal the body prose segments that 09 scored (537 and 435).

### The other 15 statements are unchanged

Before the runs, `lm_scores.csv`, `finbert_scores.csv` and `finbert_sentences.csv` were copied to the scratchpad. After the runs, the rows of the 15 earlier statements were compared with the copies, as text, column by column.

| file | before | after | other statements' rows identical |
|---|---|---|---|
| `data/processed/lm_scores.csv` | 15 rows | 17 rows (2 new) | yes |
| `data/processed/finbert_scores.csv` | 15 rows | 17 rows (2 new) | yes |
| `data/processed/finbert_sentences.csv` | 7,939 rows | 9,608 rows (1,669 new) | yes |

The 1,669 new sentence rows are every prose segment of the two statements, in either scope, as the file holds for every statement.

## Decision

All 17 statements now have LM and FinBERT scores in the body scope. The 15 earlier statements' scores are unchanged, so nothing scored before this step moved.

## Caveats

- **Local only.** The LM and FinBERT tables are in `data/processed/`, which is git-ignored. This log is their record.
- **Only the body scope was run.**
  - `lm_scores_document.csv` and `finbert_scores_document.csv` still hold 15 statements.
  - `finbert_sentences.csv`, which serves both scopes, now holds 17.
  - A document-scope run would add the two statements to the document-scope tables.
- **Four held-out "may" are still unjudged** (limitation 14). They count as modals, in Uncertainty and Weak_Modal. Limitation 14 deferred their reading until step 8.10 had run and been logged; that has now happened, so they can be read whenever the user decides.
- **`lm_scores.csv` stores no dictionary hash.** The hash, `e2d1328682ba`, is recorded here and in 06's output.

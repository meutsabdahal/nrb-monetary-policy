# The stance summary counts only statements with a level

- **Date:** 2026-10-20. The summary was rewritten at 08:52:09 +0545, after the step 8.10 run of 08:36.
- **Question:** `reports/stance_oos.md` counted mp_2073_74, which has no level (rate_status `no_fixed_rate`), among its documents, although no fit uses it. Can the summary writer leave such statements out of its counts, and can the summary be regenerated from the saved outputs without scoring the held-out statements again?
- **Config hash:** `5e80cc3a207a` (unchanged). Lexicon sha256 `40b1dd07b762` (frozen).
- **Command:** `uv run python scripts/09b_stance_oos_summary.py` (also `make oos-summary`). 09 was not run.

## What changed

- **Code (`src/nrbnlp/stance_oos.py`):**
  - `documents_line(table)` counts documents by split and rate_type only when policy_rate is defined. It names the others: "no level, so in no fit and without a residual".
  - `summary_context(...)` builds the lines that head the summary, the document counts among them. They were built inside 09 before; 09 now calls this function and 09b calls it too.
  - In `summary_markdown`, the leave-one-out column is now "documents with a level" and counts only those. mp_2073_74's leave-one-out rows stay in the table, with no residual.
  - `read_oos_table(path)` reads the saved table and restores its empty notes, so a summary of the saved table is the summary of the table.
- **Script:** the existing code could not regenerate the summary without rescoring, because 09 scores before it writes. So there is a new `scripts/09b_stance_oos_summary.py`:
  - It reads `stance.oos_report` and `stance.scores` and writes `stance.oos_summary` only.
  - It refuses unless the lexicon is frozen, every saved score has its digest and the configured scoring_scope, and the table and scores hold the same documents.
  - Of the registry it reads only the status columns (`read_unavailable`).
  - It has its own make target, `oos-summary`, and is not in `make all`, where 09 already writes the summary.
- **Tests:**
  - **Counts:** a document without a level is named and left out of the counts, and the leave-one-out column counts 5 of 6 rows.
  - **Round trip:** the saved table read back gives the same context and summary.
  - **End to end, on the temporary project:**
    - 09b rewrites the summary, the scores and table are byte for byte unchanged, and every line but the one naming the writer equals 09's summary;
    - 09b refuses before 09 has run, and refuses scores of another lexicon, leaving the summary as it was.
  - `test_pipeline_scripts` knows the new target.
  - 506 tests pass with warnings as errors, and ruff is clean.

## Result

- **Saved outputs unchanged:** `sha256sum -c` of `data/processed/stance_scores.csv` and `reports/stance_oos.csv`, taken before the run, passed after it.
- **The diff of `reports/stance_oos.md`** touches only these lines:
  - **The first line** now names 09b and says nothing was scored again. The time of the scoring run (2026-10-20 08:36 +0545) is no longer in the summary; it is in `2026-10-20_stance-oos-heldout.md`.
  - **The documents line** was "lexicon_dev bank_rate 6, lexicon_dev repo_rate 2, lexicon_test bank_rate 1, lexicon_test repo_rate 8". It is now "Documents with a level: lexicon_dev bank_rate 6, lexicon_dev repo_rate 1, lexicon_test bank_rate 1, lexicon_test repo_rate 8; no level, so in no fit and without a residual: mp_2073_74."
  - **The leave-one-out counts** went from 10 to 9 (repo_rate) and from 17 to 16 (pooled), under the header "documents with a level".
- **Every fit, residual, slope and p-value line is unchanged.**
- `reports/stance_oos.csv` is committed with this change.

## Decision

The summary writer counts only statements with a level. The summary of the one step 8.10 run was regenerated from its saved table, with no second scoring of any statement. The step 8.10 log and `reports/stance_oos_heldout.md` point here.

## Caveats

- **The documents line comes from the table now,** not from the scores merged with the rates. The two hold the same statements, because 09 builds the table from that merge, and a test checks that 09b's lines equal 09's.
- **09b trusts the saved table.** It checks the digest and scope of the scores, and that the table and scores hold the same documents. It does not recompute any figure.

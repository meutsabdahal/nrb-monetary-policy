# Clean rerun: make all in a fresh clone (step 8.13, part D)

- **Date:** 2026-10-20, all times +0545. `make all` ran in the clone from 10:01:40 to 10:23:09, exit 0.
- **Question:** From a fresh clone, with an environment built only from `uv.lock`, does `make all` reproduce every output in `reports/` byte for byte?
- **Config hash:** `0e2bdcae00f8`; `f54c7621edf8` for the document-scope copy written by `make document-scope`. Lexicon sha256 `40b1dd07b762` (frozen).
- **Commit reproduced:** `ff1120d`.
- **Command, in the clone:**
  - `uv sync --locked --all-groups`
  - `make all PY="uv run --locked python"`

## The 09 run in the clone is a reproduction, not a new held-out test

`make all` runs `09_stance_oos.py` in the body scope, and `make document-scope` runs it again in the document scope. Both score the held-out statements with the same frozen lexicon, `40b1dd07b762`. 09 refuses to replace held-out scores made with any other lexicon (G3), and these runs replace nothing: the clone had no scores, and the scores they wrote are byte identical to this checkout's.

**This reproduces the step 8.10 scoring (`2026-10-20_stance-oos-heldout.md`). It is not a new held-out test.**

## Before the run

1. **Packages:**
   - Every third-party module the code imports is declared in `pyproject.toml`: pandas, numpy, scipy, pyyaml, pdfplumber, matplotlib and pyarrow (core); torch and transformers (models); IndicTransToolkit (mt); pytest (dev).
   - `uv lock --check` passed.
   - No package was missing, so `pyproject.toml` and `uv.lock` did not change.
2. **Stale reports.**
   - `reports/comparability.csv` (05) and `reports/lm_word_shares.csv` (06c) still held 15 statements: they predated mp_2066_67 and mp_2068_69.
   - Both were rerun in this checkout and committed before the clone (`ff1120d`):
     - **comparability:** 2 rows added; the median moves from 16,656 to 16,847 words, so every share shifts; none is flagged.
     - **word shares:** 4 rows added; every existing row is unchanged.
   - No other report was stale.
3. **The document scope is part of `make all`.**
   - The document-scope outputs in `reports/`, and 14's document-scope row, came from runs with `scoring_scope: document`, which `make all` did not do.
   - **New target `make document-scope`:**
     - It writes `config/document_scope.yaml` (git-ignored), a copy of the config that differs only in `scoring_scope`; a test checks that.
     - It runs 06, 08, 09, 10 and 11 with `--config` on that copy.
   - **`make all` calls it after 12 and before 14.**
   - Tests: 532 pass.

## The clone

- **Clone:** `git clone --branch rewrite/english-primary` (the branch is `main` since the 2026-10-21 cutover; `2026-10-21_branch-cutover.md`) of this repository, into the scratchpad (`clean/`).
- **Copied in:** only the local inputs that git does not hold:
  - the 17 English and 17 Nepali PDFs (`data/raw/en/`, `data/raw/ne/`);
  - the Loughran-McDonald CSV.
- **Not copied:** no `data/interim/`, `data/processed/` or `.env`. Nothing in the code reads `.env`.
- **FinBERT** loaded its pinned revision from the user's Hugging Face cache.
- **The environment:**
  - `uv sync --locked --all-groups` installed 84 packages (torch 2.14.1+cpu, transformers 4.57.6, pandas 3.0.6, matplotlib 3.11.2), and `nrbnlp` editable from the clone's own `src/`.
  - This checkout's shared `.venv` has 32 more packages, left from the main branch (CUDA libraries, nltk, httpx, sentencepiece and others). The clean run needed none of them.

## Result

### reports/

- **Rewritten:** 70 of the 76 files in `reports/`.
- **Byte identical to this checkout** (`diff -rq` and `git status` in the clone), across every format:
  - every CSV;
  - every LaTeX table in `reports/tables/`;
  - every PNG and PDF in `reports/figures/`.
- **Different:** 10 Markdown summaries, each in exactly one line, its provenance line (the run time and the config hash):
  - `agreement_summary`, `h1_summary`, `h1_summary_document`, `h2_summary`, `h2_summary_document`, `h2_excluding_risk`, `h2_exploratory`, `sensitivity`, `stance_oos_document`, `stance_oos`.
  - In `stance_oos.md`, the committed line names the 09b rewrite and the clone's names 09.
- **Not rewritten (6), none a `make all` output:**
  - `lm_may_check.csv` and `r6_worksheet.csv`: judged inputs;
  - `r6_purity.csv` (07c) and `mt_audit.csv` (13): scripts outside `make all`;
  - `stance_oos_heldout.md`: hand-written;
  - `.gitkeep`.
- **Tracked inputs** (registry, baselines, lexicon): unchanged.

### Beyond reports/

- **`data/processed/`:** all 7 outputs (stance, LM and FinBERT scores, both scopes, and the FinBERT sentences) are byte identical to this checkout's.
  - FinBERT scored all 17 statements from scratch in the clone (420.5 s, with no cache), and its probabilities equal the cached ones.
  - The held-out stance scores are identical.
- **`data/interim/`:** the 17 extracted texts and 17 segment files are byte identical.

## Decision

The pipeline reproduces from a fresh clone and the lock. Every numeric output, table and figure is identical; the summaries differ only in their provenance line, by design.

## Caveats

- **One machine.** The clone ran on the same machine, CPU, OS, fonts and Hugging Face cache as the checkout. Byte identity on another machine (other BLAS or fonts) is not tested.
- **Not byte for byte, by design.** The summaries' provenance lines record the run, so they can never match across runs.
- **Two FinBERT sentences are truncated** at 512 word pieces: mp_2080_81 segment 2 and mp_2082_83 segment 3. Both are in the document scope only (front matter), are flagged in `truncated`, and match in both runs.
- **Leftover files.** This checkout's `data/processed/` also holds files from the archived pipeline, dated 2026-08-20, that this pipeline neither writes nor reads: `aligned_pairs.json`, `measures.csv` and seven `*.finbert.json`. They are git-ignored and were left as they are.
- **Limitation 6 quotes a 15-statement figure.** It gives mp_2080_81 as 0.498 of the median in prose segments, a figure from the 15-statement corpus. With 17 statements the median prose segment count is 585, so the share is 0.494. The entry was not changed.

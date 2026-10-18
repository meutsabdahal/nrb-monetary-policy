# Step 8.2: pipeline plumbing

- **Date:** 2026-10-18, after commit `e0da18b`. The scripts were run from 14:46:16 to 14:51:41 +0545, then `make mt-check`.
- **Question:** Can the pipeline record mp_2066_67 and mp_2068_69 as unavailable and skip them in every downstream script, take the translation check out of `make all`, and test that the tracked folders are never git-ignored, without changing any output?
- **Config hash:** `f7c8dafb56f9`, unchanged. The config edits are comments only (`registry.required`, `mt`).

## What changed

### Registry

- **Columns:** `pdf_status` (available or unavailable) and `pdf_status_reason`, after `ne_pdf`.
- **Values:** mp_2066_67 and mp_2068_69 are unavailable, with the reason "no English or Nepali PDF found". The other 15 statements are available. The CSV diff touches only the two new columns.
- **The generator** (`01_registry.py`) writes `available` by default. The validator then checks that the PDFs exist.
- **The validator** (`validate_registry`):
  - always requires `pdf_status`, and refuses any value but the two;
  - for an unavailable statement, requires `pdf_status_reason`;
  - allows `en_pdf`, `ne_pdf`, `en_pages` and every policy fact (release date, governor and the rate columns) to be blank for an unavailable statement, and skips its PDF file checks;
  - still checks any policy fact that is entered (`rate_type` values, direction against the sign of the change).
- **Helpers** in `nrbnlp.registry`:
  - `unavailable_statements` (doc_id to reason);
  - `read_unavailable`, which keeps only doc_id, pdf_status and pdf_status_reason, and optionally only some documents;
  - `unavailable_line`, the one line a script prints: `unavailable, skipped: mp_2066_67, mp_2068_69 (no English or Nepali PDF found)`.

### Downstream scripts

Every script that handles statements drops the unavailable ones from its document set and names them once on stdout.

| script | where it names them |
|---|---|
| 01b | after the row count |
| 02, 03 | after the config line; `--doc` naming one also skips it |
| 03b, 04, 05, 06, 08 | before the "not segmented" line; 04 also leaves them out of the baseline comparison |
| 07, 07b | lexicon_dev ones only, through `unavailable_dev`, which calls `guard_lexicon_inputs` with the status columns before reading |
| 09, 10, 14, 15 | right after they open the registry, which they do only once their gates pass ("no rates before the freeze") |
| 11 | right after it reads the registry |
| 12 | first, from the status columns only; also drops them from each instrument's values |
| 13 | after the config line |

- **09, 10 and 11** also name them in their summaries' context lines, apart from "not segmented" or "not scored".
- **02_splits is unchanged.** It only checks the fixed split, which includes both statements, and reads no document.

### H1 (`nrbnlp.h1`)

Allowing blank facts for an unavailable statement needed three changes, so that H1 neither refuses nor splits an era:

- **`registry_facts`:**
  - An unavailable statement's facts are never required, either as a document or as the statement after a scored one.
  - It has no era and does not end one. Eras are computed over the other statements.
  - If its `rate_change_bp` is entered, it is still the previous statement's next change, because it is the following fiscal year's statement (design choice 18). If not, that next change is missing.
  - `next_crosses_rate_type` is false when the next statement's `rate_type` is blank. Before this change it was true.
- **`rate_type_changes`** compares consecutive statements that have an era, so an unavailable statement between two others does not hide a change.
- **`plot_timeline`** draws each era over its whole span, so an unavailable statement inside an era is a gap and is never joined over.

### Makefile

- **`all`:** no longer runs `13_mt_check.py`.
- **`make mt-check`:** runs it on its own.
- **Docs:** README and the `mt` config comment updated.

### Tracked-folder test (step 0.2)

`tests/test_tracked_folders.py` runs `git check-ignore --no-index` for each tracked folder:

- data/stance_lexicon, data/registry, data/baselines and notes/experiments;
- for each: the folder itself, a new file in it, and every file it holds.

It skips outside a git checkout. In a scratch repository, the previous `.gitignore` (at `90bcdd7`, with `notes/`) ignores both `notes/experiments/` and a new file in it, so the test would have failed then. The current rules ignore neither, and still ignore `notes/meetings/`.

### Tests

**374 passed (was 356).** Ruff check and format are clean. The 18 new tests:

- **7 in `test_registry.py`:**
  - an unavailable statement passes with a reason, with blank facts and with no PDF;
  - the reason is required;
  - entered facts are still checked;
  - `pdf_status` is required even if config omits it;
  - an unknown status fails;
  - the one-line naming;
  - `read_unavailable` with and without a document list.

  Plus one more parameter of the blank-cell test (`pdf_status`).
- **3 in `test_h1.py`:**
  - an unavailable statement is never required and never ends an era;
  - its entered change is still the next change;
  - a rate_type change across it is found.
- **3 in `test_pipeline_scripts.py`:**
  - 01b accepts an unavailable statement and names it once;
  - 02 names it once and lists only the other statement as having no PDF;
  - `make all` runs every script except 13, and `mt-check` runs 13.

  The derivation fixture now has an unavailable lexicon_dev statement, and 07 names it once.
- **4 in `test_tracked_folders.py`.**

The agreement fixture now has a registry with an unavailable statement, and 12 names it once.

Existing fixtures were updated for the new columns: `make_row` in `test_registry.py`, and registries for the derivation and agreement projects.

## Run

```
env PYTHONPATH=src .venv/bin/python scripts/<script>.py   # 01 (--keep-existing) to 15, except 12
make mt-check PY="env PYTHONPATH=src .venv/bin/python"
```

Outputs went to the scratchpad, and checksums of every file in data/interim, data/processed, reports, data/stance_lexicon and data/baselines were taken before and after.

- **Exit codes:**
  - 0 for 01, 02, 02_splits, 03, 03b, 04, 05, 06, 07 and 08.
  - 1 for 01b (registry facts), 07b (no terms), 09 and 10 (lexicon not final), 11 (shock lists not confirmed), 14 (lexicon not final) and 15 (inputs missing).
  - `make mt-check`: 13 stops at the Devanagari audit as before (all 15 shares 0.0000), so make exits 2.
- **A slip:** the first loop passed `--keep-existing` inside 01's file name, so Python could not open the script (exit 2). Rerun correctly, 01 exited 0 and kept the registry unchanged.
- **The unavailable line:** printed exactly once by each of 01b, 02, 03, 03b, 04, 05, 06, 07 (mp_2066_67 only, as a lexicon_dev statement), 08, 11 and 13. 09, 10, 14 and 15 refused before opening the registry, so they printed nothing about it.
- **Validator:** 120 problems, down from 140. They are 8 blank cells (release_date, governor, policy_rate, rate_type, rate_change_bp, rate_direction, rate_source, en_pages) in each of the 15 available statements. None concerns an unavailable statement.
- **Outputs:**
  - The same 141 files exist before and after. 111 are byte-identical.
  - The other 30 are the 15 extraction reports and the 15 segmentation reports. Each differs only in its `config` field: the old reports carried `065ad2cc0fbb` and `543ced901ac1`, the new ones `f7c8dafb56f9`. This was checked by putting the old value back and matching the old checksum, for all 30.
- **Unchanged as a result:** the segments, the headings report, comparability, LM scores, FinBERT outputs (15 from the cache, model not loaded), the Nepali audit, the R1 report and the lexicon file.
- **Baseline:** token `d75692c7eb`, the accepted one, and OK.
- **R1:** 7 lexicon_dev statements, 4,244 prose segments; passed 62, withheld 18, dropped 4, failed R2 4.
- **Not run: `12_agreement.py`.** With no frozen lexicon, its only runnable comparison is FinBERT against LM, which is held back until the LM fixes (decision 9). Its change is covered by the agreement tests on synthetic documents.
- **H1 figure:** rendered from synthetic data with one unavailable statement inside the bank_rate era, and inspected. 2068/69 is a gap in all three panels, the era is not split, and the change line falls between 2070/71 and 2071/72. The render was a scratch file.

## Decision log edit (item 6)

The second amendment of `2026-10-18_decisions-before-freeze.md` now points reason 2 to its evidence:

- **The named log is not in the tag.** `notes/experiments/2026-08-15_stance-instrument-v02.md` is not in `archive/mt-primary`, because the tag's `.gitignore` ignores `notes/`. It is in no other ref either.
- **The figures are elsewhere in the tag.** The 14 firings (2 tightening, 3 easing counted backwards, 9 "kept unchanged" or glossary rows) are in the tag's `data/stance_lexicon/hawkish_dovish.yaml`, lines 102 to 106. They were read with `git show`, and the tag was not checked out.
- **The 9 are not all holds:** that file counts glossary rows among them.
- **Possible held-out source.** The file does not say which statements the 14 firings came from. The archived development set was mp_2076_77 to mp_2081_82, all lexicon_test here.

## Decision

- **Done:** the plumbing is in, with no change to any output except the config field in 30 reports.
- **Confirmed by the user before commit:** the H1 handling of an unavailable statement:
  - no era;
  - never required;
  - its entered rate change still counts as the previous statement's next change.
- **Decision 2, restated by the user before commit:**
  - **Primary reason:** the synthetic sentence that the engine scores hawkish.
  - **Disclosure:** the archived build's 14 CRR firings came from mp_2076_77 to mp_2081_82, all now lexicon_test. This is prior knowledge from held-out statements, covered by the limitation that the post-2019 statements were studied before this split.
  - **Why the rule is kept:** it can only prevent a hit.

  See the second amendment of `2026-10-18_decisions-before-freeze.md`. That limitation is not yet written in any log or in the README.

## Caveats

- **A PDF that later appears is still skipped.** The statement stays skipped until its `pdf_status` is changed. As specified, the validator skips PDF checks for an unavailable statement, so it does not flag that.
- **Gated scripts name the statements only on runs that pass their gates.** On a refused run, 09, 10, 14 and 15 print nothing about them.
- **`make all` still stops at 01b** (120 problems) until the registry facts are entered.
- **The tracked-folder test checks ignore rules only,** not that the files are committed.

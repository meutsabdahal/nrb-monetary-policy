# README rewrite and two small fixes

- **Date:** 2026-10-20.
- **Question:** Three tasks:
  1. Bring limitation 6 up to the 17-statement corpus.
  2. Set aside the archived pipeline's files in `data/processed/`.
  3. Rewrite the README as a concise research README, with the detail moved to `docs/`.
- **Config hash:** `0e2bdcae00f8` (unchanged; no pipeline script was run).
- **Command:** none for parts 1 and 3. Part 2 is listed below.

## 1. Limitation 6

- **Recomputed** from `reports/comparability.csv` (refreshed in `ff1120d`):
  - over 17 statements, the median prose-segment count is 585, and mp_2080_81 has 289: 0.494;
  - over the 15 statements available when the entry was written, the median was 580: 0.498, the old figure.
- **The entry** now gives 0.494 and says that it covers all 17 statements.
- **Decision:** the limitation stands. mp_2080_81 is still just under half the median in prose segments.

## 2. The archived pipeline's files set aside

- **What they are:** nine files in `data/processed/`, all dated 2026-08-20, left by the archived machine-translation pipeline (branch `archive/mt-primary`). For example, `measures.csv` has columns such as `uncertainty_mt` and `uncertainty_human`, and the `*.finbert.json` files hold FinBERT scores of machine-translated sentences.
- **Nothing reads them.** No script, module, test, config key or make target names them, and no code scans `data/processed/`.
- **Moved** with `mv -n` (no overwriting) into `data/processed/_archive_mt_primary/`:

| file | bytes |
|---|---|
| `aligned_pairs.json` | 477,451 |
| `measures.csv` | 2,312 |
| `mp_2076_77.finbert.json` | 224,278 |
| `mp_2077_78.finbert.json` | 401,571 |
| `mp_2078_79.finbert.json` | 561,247 |
| `mp_2079_80.finbert.json` | 503,962 |
| `mp_2080_81.finbert.json` | 391,795 |
| `mp_2081_82.finbert.json` | 377,566 |
| `mp_2082_83.finbert.json` | 387,391 |

- **Intact:** the sha256 of each file, taken before the move, matched afterwards.
- **Still local:** the folder is still git-ignored (`data/processed/`), so the move changes nothing in git.
- **Left in place:** `data/processed/` now holds this pipeline's seven outputs and the archive folder.
- **Decision:** the files are kept, set apart. Nothing was deleted.

## 3. The README rewritten

- **The user's answers** (asked because the repository does not hold them, AGENTS.md section 1):
  - no programme, university or supervisor line;
  - licence MIT, copyright Utsab Dahal;
  - citation year 2026.

  The citation is therefore a `@misc` entry: author, title, year and the repository's URL (the git remote).
- **`README.md`,** about 175 lines, holds:
  - the title, the author and a one-paragraph summary;
  - the hypotheses, as AGENTS.md states them;
  - the key findings, each with a link to its table or figure;
  - a ten-step method;
  - reproducibility: requirements, data to supply, commands, about 21 minutes, and what was verified on one machine;
  - the human decision points, as a record with dates;
  - the outputs, the limitations, the layout, the citation and the licence.
- **Where the findings come from.** Every figure was copied from the committed outputs and logs; none was recomputed:
  - **H1:** pooled rho 0.39 and -0.17 over 16 statements, with no diagnostic p-value below 0.05 (`table_h1_primary`); signs reversing in `table_robustness`.
  - **H2:** d -0.73, interval -1.96 to -0.01 (`table_h2`); the same sign in the document scope and the variant, both of whose intervals include zero; the trend rho -0.46 and the neighbour differences (`h2_exploratory.md`).
  - **Agreement:** -0.77, -0.28 and -0.01 (`table_agreement`).
- **The decision dates** come from the logs and the commits:
  - registry facts, `5a02d4d`, 2026-10-19;
  - the freeze, `fc8ca44`, 2026-10-19;
  - shocks listed 2026-10-18 and confirmed 2026-10-19;
  - held-out variants decided 2026-10-18 and set 2026-10-20;
  - the "may" sample, `d1230f6`, 2026-10-19;
  - the R6 worksheet, 2026-10-19.
- **New `docs/methods.md`:** the design choices, the step table, the make targets, the configuration keys by section, the guards each step enforces, reproduction, and where each thesis output comes from. Each guard statement was checked against the scripts; two were corrected while writing (which steps check the digest before reading rates, and 07's refusal).
- **New `docs/decisions.md`:**
  - a pointer to the decision log, with its 16 decisions and 13 amendments listed from the log's own headings;
  - the other logs that record a decision.
- **New `LICENSE`:** the MIT text.
- **`tests/test_tracked_folders.py`** now also checks that `docs/` is not git-ignored.
- **Checks:**
  - all 33 relative links in the three documents resolve;
  - no dashes;
  - 533 tests pass, and ruff is clean.
- **Decision:** the README is the concise entry point, and the detail is in `docs/`.
- **Caveat:** "about two screens" depends on the screen; the README is about 175 lines, most of them short.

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

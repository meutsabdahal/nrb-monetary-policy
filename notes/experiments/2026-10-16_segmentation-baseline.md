# Segmentation baseline: first run

- **Date:** 2026-10-16 (run at 11:14:22 +0545)
- **Question:** What are the per-document counts that the segmentation baseline would freeze, and does the check refuse to pass or accept anything unreviewed?
- **Config hash:** `41f689b38a47`. `baseline.tolerance: 0.02` on segments and prose segments.

## Command

```
uv run python scripts/04_baseline.py
```

## Result

No baseline existed, so the check failed (exit 1) and printed the counts below with token `d75692c7eb`. Words are whitespace tokens across all segments, prose and debris alike.

| doc_id | pages | rotated pages | words | segments | prose | debris | suspected splices |
|---|---|---|---|---|---|---|---|
| mp_2067_68 | 64 | 0 | 26389 | 2837 | 840 | 1997 | 0 |
| mp_2069_70 | 60 | 0 | 22654 | 2557 | 679 | 1878 | 0 |
| mp_2070_71 | 48 | 0 | 15506 | 2394 | 574 | 1820 | 0 |
| mp_2071_72 | 51 | 0 | 16656 | 2386 | 609 | 1777 | 0 |
| mp_2072_73 | 45 | 0 | 16592 | 2017 | 580 | 1437 | 0 |
| mp_2073_74 | 48 | 0 | 16847 | 2556 | 588 | 1968 | 0 |
| mp_2074_75 | 50 | 0 | 17439 | 2220 | 626 | 1594 | 0 |
| mp_2075_76 | 41 | 0 | 12222 | 2022 | 374 | 1648 | 0 |
| mp_2076_77 | 41 | 0 | 11422 | 1990 | 346 | 1644 | 0 |
| mp_2077_78 | 52 | 0 | 13869 | 2161 | 444 | 1717 | 0 |
| mp_2078_79 | 74 | 0 | 19793 | 2583 | 699 | 1884 | 0 |
| mp_2079_80 | 67 | 13 | 27073 | 2139 | 585 | 1554 | 0 |
| mp_2080_81 | 66 | 25 | 11907 | 497 | 289 | 208 | 1 |
| mp_2081_82 | 57 | 0 | 10202 | 656 | 376 | 280 | 0 |
| mp_2082_83 | 57 | 23 | 17185 | 1352 | 330 | 1022 | 24 |

A second run with a wrong token (`--accept 0000000000`) was refused (exit 1); `data/baselines/` still holds only `.gitkeep`.

## Decision

Not accepted at first: the baseline is written only after the user has reviewed these counts. The user reviewed them and asked for acceptance, and at 11:18:26 +0545 `uv run python scripts/04_baseline.py --accept d75692c7eb` wrote `data/baselines/segmentation_baseline.csv` (15 documents, the counts above). A check run right after passed: segments and prose within 2% of the baseline.

## Caveats

- The counts include the two known open issues: front matter and headings with 5 or more words count as prose (`2026-10-16_segmentation-fixes.md`), and mp_2066_67 and mp_2068_69 are absent (no PDF). Accepting the baseline freezes them as they are; adding those two documents later will fail the check until a new baseline is accepted.
- Only segments and prose are gated. Words, pages, debris, splices and rotated pages are shown but can change without failing.

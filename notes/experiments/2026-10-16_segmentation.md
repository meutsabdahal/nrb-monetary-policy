# Segmentation: sentences, paragraph ids, prose and debris

- **Date:** 2026-10-16 (run started 11:00:05 +0545)
- **Question:** After repairing paragraph numbers and splitting sentences, how many prose and debris segments does each statement yield, and how many segments look like table status phrases spliced into a sentence?
- **Config hash:** `484b0e157d4c`. Settings: the protected abbreviations as listed in config (Rs., No., Govt., e.g., i.e., etc. and month abbreviations), `min_prose_words: 5`, five status phrases (Implemented, Partially implemented, Being implemented, Not implemented, Under implementation).

## Command

```
uv run python scripts/03_segment.py
```

Input: the extraction rerun of 10:54 (blank lines around table cells; see the addendum in `2026-10-16_pdf-extraction.md`).

## Result

| doc_id | segments | prose | debris | suspected splices | prose from rotated pages |
|---|---|---|---|---|---|
| mp_2067_68 | 2800 | 849 | 1951 | 0 | 0 |
| mp_2069_70 | 2530 | 690 | 1840 | 0 | 0 |
| mp_2070_71 | 2347 | 587 | 1760 | 0 | 0 |
| mp_2071_72 | 2300 | 629 | 1671 | 0 | 0 |
| mp_2072_73 | 1984 | 587 | 1397 | 0 | 0 |
| mp_2073_74 | 2503 | 591 | 1912 | 0 | 0 |
| mp_2074_75 | 2169 | 631 | 1538 | 0 | 0 |
| mp_2075_76 | 1987 | 383 | 1604 | 0 | 0 |
| mp_2076_77 | 1946 | 348 | 1598 | 0 | 0 |
| mp_2077_78 | 2122 | 448 | 1674 | 0 | 0 |
| mp_2078_79 | 2560 | 700 | 1860 | 0 | 0 |
| mp_2079_80 | 2075 | 648 | 1427 | 0 | 62 |
| mp_2080_81 | 415 | 387 | 28 | 1 | 98 |
| mp_2081_82 | 559 | 378 | 181 | 0 | 0 |
| mp_2082_83 | 1293 | 427 | 866 | 24 | 91 |

- Skipped, no extracted text: mp_2066_67, mp_2068_69.
- All 25 suspected splices are on rotated pages (the sideways review tables).
- Distinct paragraph ids per document: 115 to 179.
- Output: `data/interim/<doc_id>.segments.parquet` (doc_id, seg_id, para_id, text, is_prose) and `<doc_id>.segmentation.json`.
- Tests: 140 passed (44 for segmentation).

## Decision

Segments are written as specified. The three problems below affect what gets scored and are raised with the user rather than fixed here; none was requested as a repair.

## Caveats

1. **Prose from rotated pages.** 62, 98 and 91 prose segments in 2079/80, 2080/81 and 2082/83 come from rotated pages: whole sideways table rows joined into long "sentences" (in 2080/81, a quarter of its prose). The parquet has no page column, so a later step cannot exclude them yet.
2. **Running headers inside prose.** A sentence that crosses a page break absorbs the page header ("9 Nepal Rastra Bank", "Monetary Policy for 2024/25"). Prose segments containing such a header: 3 to 47 per document (most in 2071/72).
3. **List markers.** When list items lack a final full stop, the next item's marker ends the previous segment ("... extended b." then "The interest rate ..."). Prose segments ending in a., b., c. or d.: 215 across the corpus. Text is not lost, but the marker sits on the wrong segment.
4. **Splice count is a lower bound.** It finds only the configured phrases. The 2080/81 review table states its status in descriptive sentences ("The Board of Directors of the NRB approved ..."), which no phrase matches.
5. **Paragraph numbers.** Numbered annex table rows ("1. Foreign Assets, Net ...") also set a para_id, and numbered lists inside a paragraph reset it.
6. 87 lines end in a hyphen after a letter; joining leaves "infla- tion". Not repaired.

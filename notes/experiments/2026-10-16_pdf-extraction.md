# PDF extraction: English statements

- **Date:** 2026-10-16 (final run started 10:37:01 +0545)
- **Question:** Does the extractor keep table rows in place with one line per cell, keep sideways pages out of table extraction, and neither lose nor duplicate text, across the 15 English PDFs on disk?
- **Config hash:** `065ad2cc0fbb` (both runs). `extraction.min_upright_share: 0.5` was written to config before the first run.

## Command

```
uv run python scripts/02_extract.py
```

## Result (final run)

| doc_id | pages | tables | rotated pages | empty pages | chars |
|---|---|---|---|---|---|
| mp_2067_68 | 64 | 38 | none | none | 175143 |
| mp_2069_70 | 60 | 36 | none | none | 149218 |
| mp_2070_71 | 48 | 27 | none | none | 103099 |
| mp_2071_72 | 51 | 25 | none | none | 109060 |
| mp_2072_73 | 45 | 24 | none | none | 108389 |
| mp_2073_74 | 48 | 28 | none | none | 115715 |
| mp_2074_75 | 50 | 37 | none | none | 114971 |
| mp_2075_76 | 41 | 38 | none | none | 85519 |
| mp_2076_77 | 41 | 23 | none | none | 86035 |
| mp_2077_78 | 52 | 22 | none | none | 101392 |
| mp_2078_79 | 74 | 46 | none | none | 140829 |
| mp_2079_80 | 67 | 29 | 13: 49, 50, 54 to 60, 63, 64, 66, 67 | none | 132519 |
| mp_2080_81 | 66 | 10 | 25: 28 to 40, 42 to 48, 52 to 54, 59, 63 | 2, 6, 64, 65 | 78748 |
| mp_2081_82 | 57 | 11 | none | none | 67876 |
| mp_2082_83 | 57 | 8 | 23: 25 to 37, 39 to 43, 47, 48, 52, 54, 56 | none | 119987 |

- Skipped, no PDF on disk: mp_2066_67, mp_2068_69.
- Sideways text runs down the page in 2079/80 and up the page in 2080/81 and 2082/83. Both read in the right order.
- Character check: on every page of all 15 documents, the non-space characters written equal those in the PDF, after removing doubled characters and counting ligatures as their letters. The only apparent gaps (2075/76 p. 5, 2076/77 p. 4) came from the check itself: NFKC turns each "…" of a contents page into three dots.
- Tests: 96 passed.

## Changes after the first run

The first run (10:30) showed two extraction bugs, both fixed before the final run. Neither touched `min_upright_share`.

- **Nested tables.** On 2070/71 p. 37 pdfplumber found four boxed header cells as tables inside a larger table, so 30 characters were written twice. Tables lying inside another table are now dropped (2070/71: 31 to 27 tables).
- **Doubled characters.** The sideways pages of 2082/83 draw each character twice to fake bold ("11445577555577..22"). Every page now goes through pdfplumber's `dedupe_chars` with its default tolerance: 3,737 characters removed in 2082/83, at most 11 in any other document.

## Decision

The outputs in `data/interim/` stand. Two questions go to the user rather than being decided here: how to treat the sideways review tables, and the borderline mixed pages in 2080/81 (caveats 1 and 2).

## Caveats

1. **Sideways review tables splice policy text and status.** 2080/81 pp. 29 to 40 and 2082/83 pp. 26 to 37 hold the policy review table ("Objectives/Programs", "Implementation Status") printed sideways. Plain extraction joins each table row, so a policy text and its status share a line, for example "a) The duration of the principal and interest repayment on a) Implemented by issuing circular on July 31, 2024." A search for status words following other text on a line found 33 such lines, all on sideways pages, none on upright pages. Later steps must exclude or handle rotated pages, using `rotated_pages` in the report and the form feed that ends each page.
2. **Mixed pages in 2080/81.** 14 pages have upright shares between 0.215 and 0.5. Page 50 is exactly 0.5, so it was treated as upright and one table was extracted from it. The threshold was set before the run and was not changed.
3. Pages 2, 6, 64 and 65 of 2080/81 have no text layer (images or blank). No OCR is done.
4. pdfplumber's default table finder detects ruled tables only. Borderless tables are read as text lines, row by row across columns.
5. The seven `.en.txt` files from the old `main` pipeline were moved to the Trash before the first run.

## Addendum: rerun with blank lines around table cells

- **Date:** 2026-10-16, run started 10:54:37 +0545. Config hash `065ad2cc0fbb` (unchanged).
- **Why:** segmentation joins wrapped lines into sentences, and without a marker it would join consecutive cell lines ("Raise CRR", "Implemented") back into one segment. `merge_page` now sets every table cell off with blank lines, and segmentation treats a blank line as a hard break.
- **Result:** all 15 documents are identical to the previous run apart from 22,811 added blank lines. Page counts, rotated pages, empty pages, tables and characters in the reports are unchanged.

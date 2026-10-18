# Segmentation fixes: rotated pages, running headers, list markers

- **Date:** 2026-10-16 (final run started 11:09:56 +0545)
- **Question:** Do three repairs remove the problems found in the first segmentation run (`2026-10-16_segmentation.md`, caveats 1 to 3) without losing text or touching the prose threshold?
- **Config hash:** `434c6feccae8` (both runs below). `min_prose_words` stays 5.

## Command

```
uv run python scripts/03_segment.py
```

## Changes

1. **Rotated pages.** New setting `debris_on_rotated_pages: true`. A segment touching a page listed in the extraction report's `rotated_pages` is debris, whatever its word count: plain extraction joins sideways table rows into long lines that are not sentences.
2. **Running headers and footers.** New settings `header_footer_lines: 2` and `min_running_pages: 3`, chosen after looking at where headers sit in the extracted text (first line: "9 Nepal Rastra Bank", "Monetary Policy for 2024/25"; last line: page numbers). A line among a page's first or last two non-blank lines that recurs, digits ignored, on at least 3 pages of the document is lifted out as its own debris segment. The sentence it interrupted joins up, and the lifted line follows that sentence in the output.
3. **List markers.** A lettered or roman marker ("b.", "ii.") now starts the next segment instead of ending the previous one.
4. **Bug found in the first run (11:08).** A paragraph number alone at the top of a page ("12.") recurs as "#." on many pages and was lifted as a running header, so 13 numbers in 2078/79 were lost from `para_id`. Paragraph numbers now take precedence over header detection. Fixed, with a test, before the final run.

## Result (final run)

| doc_id | prose before | prose after | header in prose, before > after | list marker ending prose, before > after | header/footer segments | rotated debris |
|---|---|---|---|---|---|---|
| mp_2067_68 | 849 | 840 | 16 > 2 | 6 > 0 | 71 | 0 |
| mp_2069_70 | 690 | 679 | 24 > 2 | 7 > 0 | 70 | 0 |
| mp_2070_71 | 587 | 574 | 24 > 2 | 10 > 0 | 82 | 0 |
| mp_2071_72 | 629 | 609 | 47 > 2 | 10 > 0 | 116 | 0 |
| mp_2072_73 | 587 | 580 | 28 > 5 | 12 > 0 | 62 | 0 |
| mp_2073_74 | 591 | 588 | 30 > 4 | 31 > 0 | 77 | 0 |
| mp_2074_75 | 631 | 626 | 30 > 4 | 28 > 0 | 85 | 0 |
| mp_2075_76 | 383 | 374 | 21 > 2 | 16 > 0 | 78 | 0 |
| mp_2076_77 | 348 | 346 | 25 > 3 | 26 > 0 | 69 | 0 |
| mp_2077_78 | 448 | 444 | 31 > 3 | 26 > 0 | 75 | 0 |
| mp_2078_79 | 700 | 699 | 3 > 3 | 32 > 0 | 52 | 0 |
| mp_2079_80 | 648 | 585 | 6 > 6 | 28 > 0 | 124 | 252 |
| mp_2080_81 | 387 | 289 | 22 > 4 | 0 > 0 | 97 | 153 |
| mp_2081_82 | 378 | 376 | 16 > 9 | 0 > 0 | 118 | 0 |
| mp_2082_83 | 427 | 330 | 25 > 3 | 17 > 0 | 78 | 167 |
| **total** | **8283** | **7939** | **348 > 54** | **249 > 0** | **1254** | **572** |

- Prose from rotated pages: 252 before (62 + 98 + 92), 0 after.
- "Header in prose" counts prose segments matching "N Nepal Rastra Bank" or "Monetary Policy for (Fiscal Year) YYYY/YY". None of the 54 left is a page header glued into a sentence: 33 are front matter (cover, title page, acronym list, contents) and 21 are appendix titles or table notes that mention the statement's title.
- Text conservation: in all 15 documents the non-space characters across all segments equal those of the previous run, so the repairs moved text between segments without losing or duplicating any. Distinct paragraph ids are unchanged (115 to 179).
- Tests: 150 passed.

## Decision

The three repairs stand. Front matter and headings with 5 or more alphabetic words still count as prose (54 segments that match a title pattern, probably more that do not); this is raised with the user rather than fixed, since it needs a new rule for what a prose segment is.

## Caveats

- `header_footer_lines` and `min_running_pages` were set after inspecting header positions in the corpus. They are repair settings, not thresholds for a hypothesis test, and the prose threshold was not changed.
- A header that appears on fewer than 3 pages of a document, or sits deeper than the second line from a page edge, is not lifted.
- Rotated pages also hold real policy text, such as the objectives column of the review tables. It is now never scored.
- A sentence that runs from an upright page onto a rotated page becomes debris as a whole.
- The list-marker rule covers lowercase letters and roman numerals followed by a full stop. Capital markers ("A.") and bracketed ones ("a)") are not split.

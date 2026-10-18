# Stated limitations

This is the single list of limitations the thesis states. Started on 2026-10-18 from section 6 of the project summary and the decision log (`notes/experiments/2026-10-18_decisions-before-freeze.md`). Each entry names where it is recorded. A limitation is added here when it is accepted, and removed only when it is fixed, with the fix logged.

## Measurement

1. **Past actions are scored with new ones (S10).** All prose is scored, whether it announces new measures or reviews past ones ("the CRR was raised last year"). No section choice corrects this. (Summary item 24; S10 in `data/stance_lexicon/hawkish_dovish.yaml`.)
2. **Intensity counts segments (S8).** Several hits in one sentence count once. (Summary item 25; S8.)

## Text and extraction

3. **Rotated pages are never scored.** They also hold real policy text, the objectives column of the review tables. (Summary item 26; `2026-10-16_pdf-extraction.md`, `2026-10-16_segmentation-fixes.md`.)
4. **Extraction gaps in 2080/81.** The statement mixes upright and sideways pages, and pages 2, 6, 64 and 65 have no text layer. There is no OCR. (Summary item 27; `2026-10-16_pdf-extraction.md`.)
5. **"COVID-19" mis-numbering.** Where "COVID-" wraps, it leaves "19." at a line start, which segmentation reads as paragraph 19, in three places (mp_2077_78, mp_2078_79, mp_2079_80). Section detection works around it, but the paragraph ids are left as they are. (Summary item 30; `2026-10-18_section-detection.md`.)

## Comparability across years

6. **Comparability depends on the length measure.** Measured in prose segments instead of words, mp_2080_81 is 0.498 of the median, just under half. (Summary item 28; `2026-10-16_comparability.md`.)
7. **The statements' structure changes over the years.** Outlook headings appear only from 2077/78, and the stance section shrinks after 2080/81. (Summary item 29; `2026-10-18_section-detection.md`.)

## Corpus and split

8. **The Nepali originals use the legacy Preeti font.** All 15 Nepali PDFs extract with a Devanagari share of 0.0000, so the translation check is dropped from the thesis. (Decision 10; `2026-10-18_mt-check.md`.)
9. **The post-2019 statements were studied before this split.** The archived build counted 14 CRR firings on its development set, mp_2076_77 to mp_2081_82, all now lexicon_test. That count is prior knowledge from held-out statements, disclosed with decision 2. (Decision log, second amendment.)
10. **One pre-2019 held-out statement.** mp_2066_67 and mp_2068_69 are unavailable, so before FY 2076/77 the held-out set is mp_2074_75 alone. There was no redraw. (Decision 13.)

## Sources

11. **The policy rate has a weak source.** None of the three NRB framework documents names a policy rate as an instrument in use. This stands until a source and page are found. (Open item 1 of `2026-10-17_open-before-step-3.3.md`.)

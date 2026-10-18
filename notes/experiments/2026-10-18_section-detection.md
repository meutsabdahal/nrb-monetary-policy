# Section detection from the statements' own headings

- **Date:** 2026-10-18 (segmentation rerun at 09:16:41 +0545)
- **Question:** Can each segment be labelled with the section it falls in, using the headings the statements print themselves? Which headings does each document have?
  - The user asked to see the headings per document before deciding which count as stance and outlook.
  - Only after that decision is the step 4.1 analysis (`scripts/09_stance_oos.py`) to be rerun on those sections, beside the whole-document result. The lexicon is not changed.
- **Config hash:** `543ced901ac1`. The `segmentation` section gained `headings` (`max_words` 12, `max_lines` 3, `max_paragraph_gap` 3) and `headings_report`.

## Status

- **Done:** detection, segment labels, the heading list.
- **Waiting on the user:** which headings count as stance and outlook. Nothing is decided.
- **Section-only rerun of step 4.1:** not done. It also cannot run until the lexicon is frozen and the registry rates are entered (`2026-10-18_stance-oos.md`).

## How the rules were reached (structure only; no score or rate was read)

The rules were developed by reading the extracted text of all 15 segmented statements, including lexicon_test documents. Segmentation as a whole was developed the same way. What was read was layout only: contents pages, heading lines and paragraph numbering. No stance score exists (the lexicon has no terms), FinBERT and LM scores were not looked at, and no rate exists in the registry.

Iterations, all in the scratchpad (`heading_probe.py`, `toc_probe.py`, `heading_proto.py`, `heading_proto2.py`, `para_drops.py`, `backmatter_probe.py`, `heading_check.py`):

1. **Contents pages.** 14 of 15 statements have a table of contents; mp_2081_82 has none. Contents and body wording differ in places: mp_2067_68's contents has "Programme" where its body has "Program", and "Microfinance" is sometimes "Micro Finance". So the body is the authority, and the contents page is used only to join wrapped headings and as a flag.
2. **First rule.** A title-case line before a numbered paragraph, with the line before it ending a sentence. Two problems:
   - It missed "Monetary Policy Stance" in mp_2067_68, where the previous line has no full stop.
   - It also missed sentence-case "Review of monetary and financial situation" in mp_2074_75.

   It also caught contents-page lines and table cells ("Percent", "Objectives/Programs").
3. **Second rule.**
   - **Kept:** headings start with a capital.
   - **Dropped:** the title-case and previous-line tests.
   - **Added:**
     - everything up to the end of the contents page is skipped;
     - the paragraph after a heading must continue the numbering;
     - wrapped headings are joined.
   - **What it fixed:** a first version stopped at the first backwards number. That cut mp_2077_78 off at paragraph 19: "COVID-" wrapping leaves "19." at a line start, three times in the corpus (mp_2077_78, mp_2078_79, mp_2079_80). Requiring the next number within `max_paragraph_gap` of the last one fixed it.
   - **Also allowed:**
     - a trailing comma, since "Lastly," is a heading that mp_2067_68's contents lists;
     - colon lines are excluded, which drops "Website: www.nrb.org.np".
4. **End of body.** The last heading ("Lastly" or "Finally") took in all the appendices. In every statement the back matter starts on the page after the one holding the last numbered paragraph (checked page by page). So sections end with that page.

## Rules as implemented (`nrbnlp.segmentation.outline`)

- **Heading line:**
  - at most `max_words` words;
  - starts with a capital, and has letters;
  - no colon and no dot leaders;
  - does not end in `. ; ! ?` (closing quotes ignored); a trailing comma is dropped.
- **A heading:** up to `max_lines` such lines standing right before a numbered paragraph whose number is at most `max_paragraph_gap` past the last accepted one.
- **Skipped:** running headers and footers and blank lines, and everything up to the end of the contents page.
- **Joining:** consecutive heading lines are one heading when together they are a contents entry, or when the first ends in a small word ("of", "for", and so on).
- **Body end:** the body ends with the page that holds the last accepted paragraph.
- **Sections:** a section runs from its heading's first line to the next heading of any level. Front matter before the first heading and back matter after the body have no section.
- **Labels only.** `section_id` and `section` are new columns in the segment parquet files. A segment's text, boundaries and prose flag are the same with or without them. A test checks this, and so does the real run below.

## Code

- **`src/nrbnlp/segmentation.py`:**
  - `HeadingRules`, `Heading`, `Outline` and `outline()`;
  - `Segment` gained `section_id` and `section`;
  - `segment_text(..., sections=None)` labels segments when given an outline, and is unchanged without one.
- **`scripts/03_segment.py`:** computes the outline and writes the labels. Its JSON report gains `body_end_page`, `prose_outside_sections` and the `headings` list.
- **`scripts/03b_headings.py`:** writes `reports/headings.csv`. It has one row per heading, with page, the paragraph it stands before, `in_contents` (blank without a contents page), segments and prose segments, plus a `(no section)` row per document.
- **Tests:** 6 new tests in `tests/test_segmentation.py`, on a synthetic four-page statement. It has:
  - a contents page, running headers, and a heading wrapped over two lines (joined by the contents);
  - a heading ending in "for" (joined by the small word);
  - a "COVID-" / "19." wrap, a colon line and "Lastly,";
  - back matter whose table rows restart at 1.

  The tests check the headings, their contents flags, the lines that are not headings, the limits on words and lines, and that labels change nothing else. The full suite has 259 tests, all passing with warnings as errors, and ruff is clean.

## Commands

```
uv run python scripts/03_segment.py
uv run python scripts/04_baseline.py          # check only, no --accept
uv run python scripts/03b_headings.py
uv run python scripts/08_score_finbert.py     # cache check
```

## Result

- **Segmentation unchanged:** segments and prose are exactly equal to the accepted baseline for all 15 documents. The `04_baseline.py` exit code was 0 and the token `d75692c7eb`.
- **Prose text unchanged:** FinBERT read all 15 documents from its cache. The cache key includes the sha256 of each document's prose text.
- **Headings:** 361 across 15 documents. Of these, 242 are in the document's contents, 91 are not, and 28 come from mp_2081_82, which has no contents page.

| doc_id | headings | prose segments | prose outside any section |
|---|---|---|---|
| mp_2067_68 | 18 | 840 | 345 |
| mp_2069_70 | 19 | 679 | 258 |
| mp_2070_71 | 15 | 574 | 296 |
| mp_2071_72 | 16 | 609 | 299 |
| mp_2072_73 | 15 | 580 | 264 |
| mp_2073_74 | 20 | 588 | 243 |
| mp_2074_75 | 19 | 626 | 278 |
| mp_2075_76 | 17 | 374 | 108 |
| mp_2076_77 | 22 | 346 | 99 |
| mp_2077_78 | 39 | 444 | 109 |
| mp_2078_79 | 49 | 699 | 408 |
| mp_2079_80 | 30 | 585 | 310 |
| mp_2080_81 | 25 | 289 | 2 |
| mp_2081_82 | 28 | 376 | 113 |
| mp_2082_83 | 29 | 330 | 55 |

The full list is in `reports/headings.csv`. The code, config, tests and that list were committed after the run, unchanged, as `4f4db16` (09:19:28 +0545).

## Observations (nothing changed because of them)

1. **Back matter is a large share of "prose."** Up to 58% of a document's prose segments lie outside the body, as in mp_2078_79 (408 of 699). These are mostly progress-matrix rows of 5 or more words in the appendices. mp_2080_81 has only 2 because its appendix pages are rotated and already debris. This is the known open item 3, now measured. It sits in the denominator of every whole-document intensity (S8) and LM proportion, and it varies widely between documents.
2. **"COVID-" / "19." also affects segmentation itself.** The three lines take para_id 19 and break a sentence at that point. This was not changed, since a fix would change segment counts and need a new baseline, which only the user can accept.
3. **Heading levels are not detected.** The extraction is plain text, without font sizes. A part title followed at once by a section title, such as "Monetary Policy Framework for 2023/24" then "Situation of Monetary Policy Stance", gets a section of 0 or 1 prose segments (just the heading line). Each section runs to the next heading of any level.
4. **Structure changes over the corpus.**
   - From mp_2067_68 to mp_2076_77 there is a "Monetary Policy Stance" (or "Stance of Monetary Policy") heading, but no outlook-for-the-year heading. "International", "World" or "Global Economic Outlook" headings cover the world economy. In mp_2067_68 and mp_2069_70, "Domestic Economic Outlook" is a part title over the review of the domestic economy ("Domestic Product", "Price", and so on), with 1 prose segment of its own.
   - From mp_2077_78 to mp_2079_80 there is a separate "Economic Outlook for 20xx/yy".
   - From mp_2080_81 on there are "Macroeconomic Situation and Outlook" with sub-sections, a "Situation of" or "Context and Challenges of" or "Basis for the" Monetary Policy Stance section, and a short "Monetary Policy Stance" section of 3 or 4 prose segments.

   This bears on the user's choice and on comparability across years.

## Decision

The labels are written. Which headings count as stance and outlook is the user's decision and has not been made. It should be fixed in config before `09_stance_oos.py` first runs, because that run is the one scoring of the held-out documents. Choosing sections after seeing it would be a change after a result.

## Caveats

- **What the sections mean.** A section is defined by the next heading of any level, so a section chosen by its heading does not include its sub-sections.
- **Possible false headings.** A heading-like line could still be a paragraph's last line if that line starts with a capital and has no full stop. The list should be read with that in mind. Every heading in `reports/headings.csv` stands right before an in-sequence paragraph.
- **The lexicon file's S10** says that no section detection corrects the scoring of past actions. The lexicon is unchanged, so S10 still describes the main whole-document measure. A section-only result would be a secondary analysis beside it.

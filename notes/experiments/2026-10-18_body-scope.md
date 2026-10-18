# Step 8.4: body-only scoring scope

- **Date:** 2026-10-18, after commit `7639a08`. The corpus runs were from 16:53 to 16:56 +0545.
- **Question:** Can LM, the stance lexicon and FinBERT score only the statement body (decision 7), defined from the section labels of commit `4f4db16`, with whole-document scoring kept as the step 4.2 check, without changing any segment or the baseline?
- **Config hash:** `8c809511d6f9` (was `671aa4396bef`).
  - `scoring_scope: body` is now read by every scoring script, and its comment describes both scopes.
  - `scoring_scope_sensitivity` is removed: step 4.2 is run by switching `scoring_scope`.
  - `segmentation.body_scope_report` is added.
- **Lexicon digest:** `1765170295ba`, unchanged. The lexicon is not changed, and the scope is not part of the digest (see "Outputs per scope").
- **Data read:** the segment files of the 15 statements (layout labels and text) and the extraction outputs, as before. No rate data. LM and FinBERT values were regenerated but not examined, beyond the byte check below.

## The body

`nrbnlp.scope.in_scope(segments, scope)` is the one function, driven by `scoring_scope` (`body` or `document`). In the body scope a segment counts when it is:

1. **prose;**
2. **in a section:** sections start at the first heading after the contents page and end with the page that holds the last numbered paragraph, so front matter, the contents and back matter have none;
3. **in a numbered paragraph:** it has a paragraph id;
4. **not a heading.**

### Finding headings

A heading line carries the previous paragraph's id, so the paragraph id alone does not exclude headings. A heading segment is one whose text is its own section's heading, or that heading followed by the next ones. Whitespace is collapsed and trailing punctuation dropped before comparing.

Checked on the corpus before writing the function:

- **Stacked headings:** a part title over a section title forms one segment, for example "Review of Monetary and Financial Situation Monetary Situation" in mp_2073_74. Matching only a segment's own heading missed 2 to 19 headings per statement. Matching runs of consecutive headings leaves three kinds unmatched, none of which reaches the body:
  - **Sections 1 and 2** (the title and the first heading) are glued into a front-matter segment, which has no section.
  - **The last heading,** "Lastly," or "Finally,", is a 1-word debris segment.
  - **In mp_2067_68,** "Monetary Policy Stance" is glued onto the end of the last sentence of paragraph 60 (seg 289). Those three heading words stay inside one body segment.

### Body shares (`reports/body_scope.csv`)

| doc_id | prose | body | share |
|---|---|---|---|
| mp_2067_68 | 840 | 490 | 0.583 |
| mp_2069_70 | 679 | 417 | 0.614 |
| mp_2070_71 | 574 | 274 | 0.477 |
| mp_2071_72 | 609 | 305 | 0.501 |
| mp_2072_73 | 580 | 313 | 0.540 |
| mp_2073_74 | 588 | 337 | 0.573 |
| mp_2074_75 | 626 | 341 | 0.545 |
| mp_2075_76 | 374 | 264 | 0.706 |
| mp_2076_77 | 346 | 245 | 0.708 |
| mp_2077_78 | 444 | 322 | 0.725 |
| mp_2078_79 | 699 | 277 | 0.396 |
| mp_2079_80 | 585 | 265 | 0.453 |
| mp_2080_81 | 289 | 279 | 0.965 |
| mp_2081_82 | 376 | 253 | 0.673 |
| mp_2082_83 | 330 | 265 | 0.803 |

**All statements:** 4,647 of 7,939 prose segments are in the body (0.585). The share runs from 0.396 (mp_2078_79) to 0.965 (mp_2080_81). mp_2080_81's appendix pages are rotated and already debris, so nearly all of its prose is body.

## Segments and baseline unchanged

- **Segmentation untouched:** every segment file and segmentation report is byte-identical before and after.
- **Baseline:** `04_baseline.py` gives token `d75692c7eb`, the accepted one, and OK.
- **Prose segments:** 7,939, as in the baseline.

## Scoring in the scope

- **LM (06):** scores the prose segments in scope. The table gains `scoring_scope`, and `prose_segments` becomes `scored_segments`.
- **Stance (09):** scores with `document_scores` over the segments in scope, so the intensity denominator is body segments in the body scope. The scores gain `scoring_scope`.
- **FinBERT (08):**
  - The per-sentence cache already holds every prose sentence's probabilities, not document totals. So 08 still classifies every prose segment, which is a cache hit, and aggregates the document figures over the segments in scope.
  - Body run: "0 documents scored, 15 read from the cache". `finbert_sentences.csv` keeps every prose sentence in either scope and was byte-identical after the runs.
- **Agreement (12):** recomputes each document value from the sentences in scope, and still requires an exact match.
- **Sensitivity (14):** rescoring uses the segments in scope.
- **Translation check (13):** its translations have no section labels, so the comparison is of whole documents and needs `scoring_scope: document`. In the body scope it stops with that reason after the audit.

## Outputs per scope (step 4.2)

- **Primary outputs:** the body is the primary scope (`PRIMARY_SCOPE`). Its outputs keep their configured paths.
- **Document outputs:** a document-scope run writes every scope-dependent output with `_document` in its name, so it never replaces a body output. This covers LM and FinBERT scores, stance scores, the step 4.1 report and summary, the H1 and H2 outputs and figures, agreement, sensitivity, the translation-check outputs, and the thesis figure and table folders.
- **Order of runs:** 09 in the document scope refuses unless the body scores exist and were made with the same lexicon. The held-out statements' one primary scoring therefore comes first, and the document scoring is the step 4.2 check.
- **No code waited for a stance-and-outlook section choice.** Only `2026-10-18_section-detection.md` described that plan, so no code path was removed. The plan's config key, `scoring_scope_sensitivity`, is gone.

**Regression check.** With `scoring_scope` set to `document` for one run of 06 and 08 (then set back to `body`), `lm_scores_document.csv` and `finbert_scores_document.csv` reproduce the previous whole-document `lm_scores.csv` and `finbert_scores.csv` byte for byte. That holds once the new `scoring_scope` column is dropped and `scored_segments` is renamed back to `prose_segments`. FinBERT read all 15 statements from the cache. A first comparison differed only because the check parsed floats without round-trip precision.

## Files changed by the runs

- **Changed:** `data/processed/lm_scores.csv` and `finbert_scores.csv`, now the body scope's.
- **New:** `lm_scores_document.csv`, `finbert_scores_document.csv` and `reports/body_scope.csv`.
- **Everything else** under data/interim, data/processed, reports, data/stance_lexicon and data/baselines is byte-identical.

## Code

- **New:** `src/nrbnlp/scope.py` (`in_scope`, `headings`, `scope_of`, `scoped`, `scoped_path`) and `scripts/03c_body_scope.py`, which is in `make all` after 03b.
- **Changed:** 06, 08, 09, 10, 11, 12, 13, 14 and 15 read the scope and the scope's inputs and outputs. The README describes the scope and step 4.2.

## Tests

**411 passed (was 401).** Ruff check and format are clean.

- **`tests/test_scope.py` (8):**
  - On synthetic segments: the body leaves out front matter, the contents, a heading, a stacked heading, a heading with a colon, debris and numbered back matter. It keeps a sentence that only starts with its heading's words.
  - The document scope is every prose segment; an unknown scope is refused; output names.
  - 03c reports prose, body and share and changes no segment file.
  - 06 scores each scope and never replaces the body file.
  - 08 aggregates both scopes from its cache with the model never loaded.
- **`test_stance_oos.py` (1):** the document scope refuses before the body scoring, then writes `_document` outputs and leaves the body's untouched.
- **`test_translation.py` (1):** the comparison refuses in the body scope.
- **Fixtures updated:**
  - test configs gain `scoring_scope`;
  - synthetic segments gain a paragraph and a section, so their body is every prose segment;
  - the translation fixture uses the document scope's file names.

## Gated scripts

09, 10, 11, 14 and 15 refuse as before (exit 1): no terms, not final, shock periods not ready, inputs missing. 12 was not run (decision 9).

## Decision

The body is the primary scoring scope for LM, stance and FinBERT. Whole-document scoring is the step 4.2 check, run by switching `scoring_scope`.

## Still open

- **R1 and the audit still read every development prose segment.** Decision 7 says R1 is rerun on body-only development prose. That run rewrites the lexicon file's `withheld_by_r1` block, and this step changes no lexicon, so it is left for its own step. The audit (07b) should use the same scope as scoring.
- **Possible limitations, for the user to accept into `notes/limitations.md`:**
  - the body ends with the page that holds the last numbered paragraph, not at that paragraph;
  - one heading in mp_2067_68 sits inside a body sentence (three words).
- **The corpus table's column.** `15_thesis_outputs.py`'s corpus table shows the stance scores' `prose_segments`, which in the body scope counts body segments.

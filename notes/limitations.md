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

6. **Comparability depends on the length measure.** Measured in prose segments instead of words, mp_2080_81 is 0.494 of the median, just under half (289 of 585 segments). This covers all 17 statements; the first figure, 0.498, covered the 15 available before mp_2066_67 and mp_2068_69 were added. (Summary item 28; `2026-10-16_comparability.md`, `reports/comparability.csv`.)
7. **The statements' structure changes over the years.** Outlook headings appear only from 2077/78, and the stance section shrinks after 2080/81. (Summary item 29; `2026-10-18_section-detection.md`.)

## Corpus and split

8. **The Nepali originals use the legacy Preeti font.** All 15 Nepali PDFs extract with a Devanagari share of 0.0000, so the translation check is dropped from the thesis. (Decision 10; `2026-10-18_mt-check.md`.)
9. **The post-2019 statements were studied before this split.** The archived build counted 14 CRR firings on its development set, mp_2076_77 to mp_2081_82, all now lexicon_test. That count is prior knowledge from held-out statements, disclosed with decision 2. (Decision log, second amendment.)
10. **Two pre-2019 held-out statements.** Before FY 2076/77 the held-out set is mp_2068_69 and mp_2074_75. (Decision 13; `2026-10-19_registry-status-and-two-statements.md`, `2026-10-19_derivation-set-pinned.md`.)
    - **Before the freeze,** mp_2066_67 and mp_2068_69 had no PDF, and decision 13 accepted mp_2074_75 alone, with no redraw.
    - **Both PDFs were found on NRB's site on 2026-10-19,** after the freeze. Each kept its drawn split:
      - mp_2068_69 is lexicon_test;
      - mp_2066_67 is lexicon_dev, in the development fit but not in the derivation set.
    - **There was still no redraw.**

## Sources

11. **The policy rate has a weak source.** None of the three NRB framework documents names a policy rate as an instrument in use. This stands until a source and page are found. (Open item 1 of `2026-10-17_open-before-step-3.3.md`.)

## Scoring scope

12. **The body ends at a page, not at a paragraph.** A section runs to the end of the page that holds the last numbered paragraph, so prose that follows that paragraph on the same page can be scored as body. How many segments this admits has not been counted. (`2026-10-18_body-scope.md`.)
13. **One heading is scored as body text.** In mp_2067_68 the heading "Monetary Policy Stance" is glued onto the last sentence of paragraph 60 (segment 289), so its three words are in a body segment. (`2026-10-18_body-scope.md`.)
    - **Checked mechanically on 2026-10-19** (`2026-10-19_lm-fixes.md`):
      - No LM list holds MONETARY, POLICY or STANCE, under the positive-year rule or the non-zero one. The heading adds no LM hit, only three words to the 12,772 words of mp_2067_68's body.
      - "Monetary Policy" matches the form "monetary policy" of the candidate "monetary policy", which passed R1 and had no role. Since 2026-10-19 that candidate is excluded as a condition noun (decision 1; `2026-10-19_r1-body-and-exclusions.md`), so the heading adds no stance hit.
      - "Stance" matches no form, and no other form overlaps the three words. The forms checked are those of the 88 candidates, the R1-withheld terms, and the hold words, negators and rate terms in config; the lexicon has no terms yet. "policy rate" would need "rate" after "Policy".

## LM uncertainty

14. **Four held-out "may": resolved on 2026-10-20, each counted correctly.** Four lower-case "may" with a digit within two tokens are in lexicon_test statements, all in the body: 2 in mp_2077_78, 1 in mp_2080_81 and 1 in mp_2081_82. (`2026-10-19_lm-fixes.md`, `2026-10-20_held-out-may.md`.)
    - **Under the rule of `dad3a83`** they were months, in no LM list.
    - **Since 2026-10-19 (08:38)** a lower-case "may" is a month only after "mid-", so they count as modals, in Uncertainty and Weak_Modal.
    - **The user's judgement.** After step 8.10 was logged, the user read all four, on 2026-10-20, and judged each the modal verb. The current rule counts each correctly, so no count is too high.
    - **The new statements.** mp_2066_67 and mp_2068_69 hold no such "may".
    - **The rule was not changed.** The entry stays, marked resolved, because logs refer to it by number.
15. **LM counts domain and procedural words as uncertainty.** The Uncertainty list counts risk words in their regulatory senses ("risk weight", "risk-based supervision", "risk management") and the procedural REVISED ("will be revised") as uncertainty. (`2026-10-19_lm-risk-shares.md`, `reports/lm_word_shares.csv`.)
    - **Body:** RISK, RISKS, RISKY and REVISED are 196 of the 464 uncertainty hits (0.422), from 0.000 (mp_2076_77) to 0.640 (mp_2082_83) per statement. The risk family alone is 151 (0.325).
    - **Document:** the four words are 342 of 660 (0.518).
    - **Upper bound:** these are word forms, not senses. Some are genuine uncertainty ("downside risks"), so the shares bound the domain uses from above.
    - **The primary H2 measure keeps every word.** The variant without the risk family runs next to it in step 8.12 (decision log, fifth amendment).

## Stance lexicon

16. **"cut" and "downward" are withheld by R1.** Each has 1 occurrence in the body of the lexicon_dev prose, below R1's minimum of 2, so neither is a direction word: "the policy rate was cut" scores nothing. (`2026-10-19_r1-body-and-exclusions.md`; decision log, seventh amendment, G5.)
17. **Most instrument occurrences score nothing, and instrument purities rest on few hits.** On the body of the lexicon_dev prose, 89 of the 111 instrument occurrences (80%) score nothing, because no direction word or hold word falls within the 12-token window. The five two-way instruments have 1 to 7 scored hits each, so each purity rests on 1 to 7 judged rows. (`2026-10-19_r6-worksheet.md`, `reports/r6_summary.csv`.)
18. **The excluding-rate-terms version re-pairs freed direction words.** Removing the rate terms (S12) lets other instruments take the direction words they held. One development hit is wrong because of this:
    - In mp_2067_68, segment 367, "refinance rate" takes "increased" and scores hawkish.
    - The refinance rate was in fact reduced (segment 381 of the same statement).
    - In the all-terms version the same direction word goes to "bank rate", a correct hit (R6 row judged y). (`2026-10-20_stance-oos-heldout.md`.)

## Held-out stance test

19. **The held-out test is informative for the bank_rate era only.** The development set holds only one repo_rate statement with a level (mp_2075_76). So 8 of the 9 held-out statements have no within-era prediction; only the flagged pooled fit predicts them. (`2026-10-20_stance-oos-heldout.md`, `reports/stance_oos_heldout.md`.)

## H1 and H2 results

20. **The H1 primary correlations are not robust.** Their sign reverses with the scoring scope, with the R4 window and with single direction words. Spearman's rho with the policy rate (`reports/sensitivity.md`, `reports/sensitivity.csv`; `2026-10-20_sensitivity-and-document-scope.md`):
    - **Document scope instead of body:**
      - pooled hawkish 0.393 to -0.279;
      - bank_rate hawkish 0.231 to -0.579;
      - repo_rate hawkish 0.451 to -0.094;
      - repo_rate net stance 0.288 to -0.139.
    - **Window 8 instead of 12:** repo_rate net stance 0.288 to -0.270, and repo_rate hawkish 0.451 to 0.090.
    - **One direction word or term dropped:**
      - without "increase", repo_rate hawkish 0.451 to -0.222;
      - without "reduce", bank_rate dovish 0.386 to -0.270;
      - without "outright sale", bank_rate hawkish 0.231 to -0.309.
21. **The H2 contrast is confounded with a downward time trend in LM uncertainty.** Uncertainty falls over the period: Spearman's rho with the fiscal year is -0.456 over the 17 statements. The shock statements show no consistent rise against their neighbours (the two statements before and the two after, other shocks skipped): mp_2072_73 -0.00146, mp_2077_78 -0.00006, mp_2078_79 +0.00122. These figures are exploratory, conceived after the H2 result, with no p-value. (`2026-10-20_exploratory-uncertainty.md`, `reports/h2_exploratory.md`.)

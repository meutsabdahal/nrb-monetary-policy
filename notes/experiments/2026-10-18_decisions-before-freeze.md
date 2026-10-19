# Decisions before the freeze

- **Date:** 2026-10-18, after commit `17f7180` (10:35:44 +0545), recorded at about 14:19 +0545.
- **Question:** Which open decisions does the user settle before any further lexicon derivation, audit or scoring, and which open item does each close?
- **Config hash:** `c3e0161a7f41` (was `62bc617f2d18`). New keys, which no code reads yet:
  - `stance.hold_words`, `stance.tie_rule`, `stance.negators`, `stance.negation_window`, `stance.rate_terms`, `stance.versions`;
  - `scoring_scope`, `scoring_scope_sensitivity`;
  - `lm.positive_years_only`, `lm.exclude_may_month`, `h2.modal_confidence`;
  - `sensitivity.variants`.

  Comments only on `sensitivity.allow_held_out_variants` (still false) and on `mt`.

## Command

None. No code was changed. The config was loaded once to check that the new keys parse (the negator "no" stays a string) and to compute its hash, and the test suite was run against it: 356 passed. No test reads a new key.

## What existed when these decisions were made

Recorded so that a reader can tell what could have influenced them.

- **Computed and seen:**
  - R1 counts on whole-document lexicon_dev prose (`reports/r1_counts.csv`: 62 passed, 18 withheld);
  - LM scores on whole-document prose (uncertainty 0.31% to 0.66% of words) and the LM validity diagnostics;
  - FinBERT scores;
  - headings and back-matter shares (`reports/headings.csv`);
  - the Nepali Devanagari audit.
- **Not computed:** no stance score (no term has a role), no R6 audit, no H1, H2, agreement or sensitivity result, no held-out scoring.
- **Not entered:** every registry policy fact, the rates included.

## How entries refer to open items

- "Open item N" is the list in `2026-10-17_open-before-step-3.3.md`.
- "Summary item N" is section 6 of `notes/2026-10-18_project-summary.md`.
- Where the user's instruction gave no reason, the entry says so and names only the problem the decision addresses, taken from the logs.

## Result: the decisions

### 1. Condition nouns are excluded

- **Decision:** condition nouns (inflation, growth, price and similar) are not lexicon terms. R3 and R4 stay about instruments and direction words.
- **Reason (the user's):** stance means NRB's policy orientation. In NRB's long review sections these words describe past conditions.
- **Closes:** open item 2 (summary item 3).
- **Affected:** the candidates that open item 2 lists. Whether any other candidate counts as "similar" is settled at the roles step and logged there.

### 2. Hold words

- **Decision:** the hold words are unchanged, maintained, kept, retained, remain, remains and remained. An instrument whose nearest word in the R4 window is a hold word scores nothing.
- **Reason:** not stated. Problem addressed (open item 10): "The CRR was kept unchanged though other rates were raised" scores the CRR hawkish, because "raised" is within 12 tokens.
- **Closes:** open item 10 (summary item 4).
- **Config:** `stance.hold_words`.

### 3. Tie rule

- **Decision:** when an up word and a down word are equally near an instrument, the word before the instrument wins. The audit counts ties.
- **Reason:** not stated. Problem addressed (open item 11): under S5, "The NRB raised the CRR and cut the SLR" scores only the SLR, because the CRR is 2 tokens from both direction words and cancels.
- **Closes:** open item 11 (summary item 5).
- **Config:** `stance.tie_rule: preceding`.

### 4. Negation

- **Decision:** the negators are those of Loughran and McDonald (2011): no, not, none, neither, never and nobody. One within three tokens before a direction word or one-way term voids the hit. This replaces the Shah et al. (2023) panel C list (weren't, were not, wasn't, was not, did not, didn't, do not, don't, will not, won't).
- **Reason:** not stated beyond the source. Problem addressed (open item 5): panel C has no "not" on its own, so "has not been raised" is not voided.
- **Closes:** open item 5 (summary item 9, first point).
- **Config:** `stance.negators`, `stance.negation_window: 3` (the same window as S7's `negation_tokens`).

### 5. Direction words without a source

- **Decision:** each direction word without a source (such as extend and withdraw) gets a source and page from the three NRB framework documents, or is dropped. The three are *NRB in Fifty Years* Part III (2005), Thapa (2015), and Dhakal and Timsina (2020), WP 49.
- **Reason:** not stated. Problem addressed (open item 6): these words serve the refinancing facility with no cited source, which R2 requires.
- **Closes:** open item 6 (summary item 9, second point).
- **Still to do:** list every direction word without a source at the roles step, and log a source and page, or the drop, for each.

### 6. Rate-setting terms are flagged rate_term

- **Decision:** rate-setting terms are flagged `rate_term`. Every stance result is reported twice, with all terms and excluding rate terms. Both versions are declared now, before any stance result exists.
- **Which terms (the user's answer when asked):** policy rate and bank rate. No candidate has a repo rate form. One added later with a source gets the flag.
- **Reason (the user's answer when asked):** hits on rate-setting terms move with the policy rate that H1 tests stance against, so a result driven by them would be partly circular.
- **Closes:** no earlier item; it is a new decision. Open item 1 (summary item 8), the policy rate's weak source, stays open.
- **Config:** `stance.rate_terms`, `stance.versions: [all_terms, excluding_rate_terms]`.
- **Logged as open (the user's answer when asked):** the forms of the one-way terms "repo" and "reverse repo" also match inside "repo rate" and "reverse repo rate", so a sentence about either rate would score as a liquidity operation.

### 7. Scoring scope is the body

- **Decision:** the primary scope is the body: prose segments in numbered paragraphs, with no headings, contents or back matter.
  - Whole-document scoring is the step 4.2 sensitivity check. It replaces the plan to score stance and outlook sections.
  - The scope applies to stance, LM and FinBERT.
  - R1 is rerun on body-only development prose.
- **Reason:** not stated. Problem addressed (open item 3; `2026-10-18_section-detection.md`): up to 58% of a statement's prose segments lie outside the body (mp_2078_79, 408 of 699). They are mostly appendix table rows, the share varies widely between statements, and they sit in the denominator of every intensity and LM proportion.
- **Closes:** summary item 13 (sections for step 4.2). For the primary results it supersedes the acceptance of open item 3 (summary item 23) as a stated limitation before R1.
- **Config:** `scoring_scope: body`, `scoring_scope_sensitivity: whole_document`.

### 8. LM fixes

- **Decision:**
  - count a word only when its dictionary year is positive;
  - do not count "may" when it is the month;
  - modal confidence is descriptive and is not tested in H2.
- **Reason:** not stated. Problems addressed (open item 8, from `2026-10-17_lm-scores.md`):
  - 110 of the 145 MAY hits are the month, about half of all weak-modal hits and 14% of uncertainty hits;
  - words LM marks as dropped (`-2020`) count under the non-zero rule, and EFFECTIVE alone is 12.1% of Positive hits;
  - WILL is 98.9% of strong-modal hits, so modal confidence mostly counts announcements.
- **Closes:** open item 8 (summary item 10). It replaces the non-zero rule the user set on 2026-10-17.
- **Config:** `lm.positive_years_only`, `lm.exclude_may_month`, `h2.modal_confidence: descriptive`.

### 9. FinBERT against LM agreement after the LM fixes

- **Decision:** the FinBERT-against-LM comparison runs only after the decision 8 fixes are in and LM is rescored.
- **Reason:** not stated. Problem addressed (`2026-10-18_agreement.md`): run now, it would give a result from LM scores that decision 8 changes.
- **Closes:** summary item 11.

### 10. Translation check dropped

- **Decision:** the translation check is dropped from the thesis. The Preeti font is a stated limitation, and `13_mt_check.py` leaves `make all`.
- **Reason:** not stated beyond the font. Problem addressed (`2026-10-18_mt-check.md`): all 15 Nepali PDFs use the legacy Preeti font and extract with a Devanagari share of 0.0000, so the check cannot run without a font conversion.
- **Closes:** summary items 15 and 16 (`sentencepiece` no longer matters).
- **Not changed in this step:** the Makefile, `13_mt_check.py` and the `mt` config, apart from a comment.

### 11. Sensitivity

- **Decision:** held-out variants are allowed only after `09_stance_oos.py` has run and been logged. The withheld add-back variant is dropped.
- **Reason:** not stated. Context (`2026-10-18_sensitivity.md`): rescoring held-out documents with variant lexicons is an exception to AGENTS.md section 6, and the add-back variant needed a role and polarity for each of the 18 withheld terms.
- **Closes:**
  - summary item 14;
  - the two items the sensitivity script added to the open-items log (roles for withheld terms, held-out variants);
  - the withheld-term part of summary item 6.
- **Config:** `sensitivity.variants: [window, drop_one]`. `allow_held_out_variants` stays false. The user sets it to true once 09's run is logged.

### 12. Design choices 17 to 22 confirmed

- **Decision:** confirmed as written in the summary:
  - **17, step 4.1:** each measure is fitted on the policy rate, not the reverse; leave-one-out runs over all documents; Spearman is computed on each fit's own documents.
  - **18, H1:** "next rate change" is the following year's `rate_change_bp`; hike, cut and hold group each statement by its own decision; both Spearman and Pearson are reported; all documents are used, with no held-out-only version.
  - **19, agreement:** rank gaps are aligned to the sign of the observed Spearman's rho.
  - **20, sensitivity:** the window variant also moves the anchor distance; "largest change" is measured on the two intensities only.
  - **21, FinBERT:** the length-weighted mean is weighted by words, not word pieces.
  - **22, `make all`:** numeric script order.
- **Reason:** not stated.
- **Closes:** summary items 17 to 22.

### 13. Missing PDFs

- **Decision:** mp_2066_67 and mp_2068_69 are unavailable. The pre-2019 held-out set is mp_2074_75 alone, with no redraw.
- **Reason (the user's):** every other pre-2019 statement already fed R1. In the split's terms, every other statement before FY 2076/77 that has a PDF is in lexicon_dev (mp_2066_67 is in lexicon_dev but has no PDF).
- **Closes:** open item 4 (already accepted before R1), and summary item 2 in part.
- **Still open:** the validator requires a PDF for both statements, so `make all` still stops at step 1.1 even with every fact entered. How the validator treats an unavailable statement needs a decision and a code change.

### 14. The three drops with no recorded reason

- **Decision:** none yet. The instruction held a placeholder. Asked, the user chose to leave the reasons missing for now.
- **Closes:** nothing. Open item 7 (summary item 9, third point) stays open for credit ceilings (`7b5742a`), and for open market operations and the interest rate corridor (`8788a2a`).

### 15. Order of registry entry

- **Decision:** the registry's rate columns (`policy_rate`, `rate_type`, `rate_change_bp`, `rate_direction`, `rate_source`) are entered after the freeze.
- **Reason:** not stated. Effect: no rate value exists in the repository while terms are chosen and audited. Release dates, governors and the other columns are not rate columns.
- **Closes:** the order of entry in summary item 1. The facts themselves are still to be entered.

### 16. Shock statements

- **Decision:** none yet. The instruction held a placeholder. Asked, the user chose to leave the lists empty for now.
- **Config:** `periods.shock` stays empty and `periods.confirmed` stays false. Every `release_date` in the registry is blank, so nothing can be confirmed by release date yet.
- **Closes:** nothing. Summary item 12 stays open.

## Decision

- **Recorded:** 16 items. Fourteen are decided; items 14 and 16 were left open by the user.
- **Config:** the keys above, with their values. No code reads them.
- **Not changed:** code, the lexicon file, `candidates.yaml`, the Makefile, the registry.
- **Not committed:** this log. `notes/` is git-ignored and the user said not to commit it. Only the config is committed.

## Left for the implementation steps

Points the decisions leave open. Each is to be settled with the user in the spec amendment or before the code that uses it.

- **Hold words:** whether a hold word is consumed like a direction word. Open item 10 also said a hold role needs a source; none is given.
- **Negation scope:** S7 now also voids a hit whose negator comes before a two_way term. Decision 4 names only direction words and one-way terms.
- **Contractions:** the Loughran and McDonald list has none, while panel C had didn't, won't and others. Whether "n't" counts as "not" depends on tokenization.
- **The body:** exactly which segments it holds, including heading segments and the "COVID-19" mis-numbering in three places.
- **"May":** how the month is told apart from the modal.
- **Two homes for one setting:** `stance.negation_window` and the lexicon file's S7 `negation_tokens` both exist. Only one may be read once the keys are wired.
- **The validator:** how it treats the two unavailable statements (decision 13).

## Caveats

- **R1 was seen before the scope changed.** R1 has run and its counts were seen on whole-document prose. The rerun on body-only prose (decision 7) is the user's decision, made before any stance score. R1's threshold of 2 is unchanged. Changes in which terms pass are to be logged term by term.
- **The body boundary was developed on all 15 statements.** It comes from section detection, whose rules were developed by reading the layout of every statement, lexicon_test included (layout only; `2026-10-18_section-detection.md`).
- **Decision 5 is narrower than R2.** R2 also admits Apel and Blix Grimaldi (2012) and Shah et al. (2023) as sources for directional words. Decision 5 names only the three NRB framework documents.
- **Loughran and McDonald (2011)** is not yet in the repository's source lists; its full reference and page are to be added when the negators are wired.
- **One pre-2076/77 held-out statement.** Held-out evidence from before FY 2076/77 rests on mp_2074_75 alone.
- **No timestamp in git for this text.** The config commit timestamps the keys, not this log, which stays local.

## Amendment, 2026-10-18 (14:20 +0545)

The entries above are left as written. On the user's instruction, three points are now closed.

- **Config hash:** `b57a0aaeb439` (was `c3e0161a7f41`). `periods.shock` is set; `periods.confirmed` is still false.
- **Commits:** the keys from the entries above are in `2541082`. The shock lists are committed separately, after it.
- **Command:** `.venv/bin/python scripts/11_h2.py`, run only to check that it still refuses. It exits 1 with four problems: `periods.confirmed` is not true, and mp_2072_73, mp_2077_78 and mp_2078_79 have no release_date in the registry. It wrote nothing. The test suite passes against the amended config (356 passed).

### A1. Open item 7, the three drops: closed

Decision 14 left these reasons missing. The user has now given them.

- **Timing:** the reasons were written on 2026-10-18 from the rules. The drops were made on 2026-10-17 before R1: `7b5742a` at 15:57:44 and `8788a2a` at 15:58:57 (+0545), while R1 was applied at 16:25:55 in `6c56df8`. No count or result could have driven them.
- **Credit ceilings (`7b5742a`):** fails R2 for the study period. *NRB in Fifty Years* lists ceilings among the direct controls replaced by indirect instruments in the 1990s, and neither Thapa (2015) nor WP 49 lists them as an instrument in use.
- **Open market operations (`8788a2a`):** fails R3 and R5. It covers both injection and absorption, and has no direction of its own and no setting that can be raised. Its operations (repo, reverse repo, outright purchase, outright sale) are listed separately.
- **Interest rate corridor (`8788a2a`):** fails R3. It is the framework, not an instrument, and widening or narrowing it does not map one way to tightening. Its rates are listed separately.
- **Closes:** open item 7 (summary item 9, third point), and decision 14 above. Open item 7's remark that amended R3 would admit credit ceilings is answered by the R2 reason.
- **Caveats:**
  - The *NRB in Fifty Years* point carries no chapter or page here. `candidates.yaml` cites Khatiwada, Monetary Policy, p. 280, for ceilings as an instrument ("credit limits / ceilings"); where the book describes their replacement is not recorded. The page is needed for the methods chapter.
  - R2's text asks for "a monetary policy action, instrument or condition, with a cited source". The credit-ceilings reason reads that as an instrument in use during the study period, which R2 does not state in those words.

### A2. Shock statements (decision 16): set

- **Lists (the user's):** `earthquake_2015: [mp_2072_73]`, `covid_2020_21: [mp_2077_78, mp_2078_79]`, now in `periods.shock`.
- **Timing:** the lists are fixed now, before the LM rescoring in step 8.5. Per-document LM scores under the old rule, on whole-document prose, were computed and logged on 2026-10-17. No H2 statistic has been computed.
- **Confirmation:** `periods.confirmed` stays false. The user switches it to true only after entering and checking the release dates in the registry, so `11_h2.py` still refuses.
- **Closes:** summary item 12 and decision 16, apart from the release-date confirmation.

### A3. The repo substring problem: decided

- **Problem:** the forms of the repo and reverse repo terms match inside "repo rate" and "reverse repo rate", so "the repo rate was raised" would score as a liquidity injection, which is dovish. The R6 audit cannot catch this, because those sentences are monetary, only given the wrong role.
- **Decision:** in step 8.6, add "repo rate" and "reverse repo rate" as blocked collocations for the repo and reverse repo terms. A repo rate form added later with a source gets `rate_term: true`.
- **Scope:** an instruction for step 8.6 only. The lexicon and `candidates.yaml` are not edited now.
- **Closes:** the repo point logged as open under decision 6.
- **For step 8.6 (not decided here):** whether the blocked forms also need their plurals ("repo rates", "reverse repo rates"). Forms are matched as listed. The engine already applies blocked forms before overlaps are resolved (S4).

### Open items that remain after this amendment

**User decisions and facts:**

1. **Registry facts** (summary item 1): release dates, governors and the other facts for all 17 statements. The rate columns come after the freeze (decision 15).
2. **Shock confirmation** (A2): enter and check the release dates, then set `periods.confirmed: true`.
3. **Unavailable statements in the validator** (summary item 2, decision 13): how it treats mp_2066_67 and mp_2068_69, so that `make all` can pass step 1.1.
4. **Policy rate's weak source** (open item 1, summary item 8): find a source, or state the weakness in the methods chapter.
5. **The *NRB in Fifty Years* page** for the credit-ceilings reason (A1).
6. **Held-out variants** (decision 11): set `allow_held_out_variants: true` once 09's run is logged.
7. **The spec amendment's open points**, listed under "Left for the implementation steps".

**Work, before the freeze:**

8. Amend the scoring spec for decisions 2 to 4, and wire the new config keys.
9. Body scope for stance, LM and FinBERT (decision 7), and the R1 rerun on body-only development prose.
10. LM fixes and rescoring, step 8.5 (decision 8).
11. Roles and polarity for the R1 survivors (summary item 6), with the rate_term flags (decision 6).
12. Sources and pages, or drops, for unsourced direction words (decision 5).
13. Blocked collocations for repo and reverse repo, step 8.6 (A3).
14. Audit and R6, then freeze and tag the lexicon (summary item 7).

**Work, after the freeze:** enter the rates, then run 09 once, then H1, H2, the agreement (the FinBERT-against-LM half only after step 8.5, decision 9), sensitivity, and the step 4.2 whole-document check. Take `13_mt_check.py` out of `make all` (decision 10).

**Limitations to state** (summary items 24 to 30, plus the Preeti font from decision 10). Summary item 23 now applies only to the whole-document sensitivity check.

**Housekeeping** (summary items 31 to 33): no tracked-folder test, a fresh environment untested, and the cutover to main.

## Second amendment, 2026-10-18 (14:30 +0545)

The user's instruction calls this amendment A3. The first amendment already has a point headed A3 (the repo substring problem), so this one is called the second amendment, with points B1 to B4. The original entries and the first amendment are left as written.

- **Config hash:** `f7c8dafb56f9` (was `b57a0aaeb439`). "cannot" is added to `stance.negators`, and the comments on `stance.hold_words` and `stance.negators` are updated. The LM and H2 keys from `2541082` are kept.
- **Lexicon files:** `candidates.yaml` gains the source `loughran_mcdonald_2011` (B2). `hawkish_dovish.yaml` is unchanged (B2, negation).
- **Tracking:** `notes/experiments/` is no longer git-ignored (`.gitignore` now has `notes/*` and `!notes/experiments/`). Every experiment log, this one included, is committed with this amendment. The rest of `notes/` (the project summary, meetings) stays ignored. This supersedes the "Not committed" line under "Decision" and the caveat "No timestamp in git for this text".
- **Command:**
  - a contraction count over the extracted English text of all 15 statements (`data/interim/*.en.txt`), with a scratchpad script that prints forms and counts only;
  - the "cannot" count split by prose and debris segments, from the segment files.

  No context was printed or read. The test suite passes (356).

### B1. Reasons for the entries marked "not stated" (the user's)

- **2, hold words:** the engine scores the synthetic sentence "kept unchanged though other rates were raised" as hawkish, so an unchanged instrument borrows a nearby direction word. The archived build's CRR counts are a disclosure, not the reason (see below). This was restated on the user's instruction in step 8.2. It replaces "in the archived build most CRR mentions carried no stance ('kept unchanged'), and the engine scores ... as hawkish".
- **3, tie rule:** NRB states instrument changes mostly in active order ("raised the CRR"), so the preceding word is the likelier one. Cancelling drops a real hit ("raised the CRR and cut the SLR").
- **5, direction-word sources:** R2 requires a cited source for every term.
- **7, scope:** headings, front matter and back matter are up to 58% of a statement's prose segments (mp_2078_79), and the share varies by year, which moves every intensity and LM proportion. Outlook headings exist only from 2077/78, so a stance-and-outlook cut cannot apply to all years.
- **8, LM:**
  - "May" the month is about half the weak-modal hits and 14% of the uncertainty hits;
  - a negative year marks a word LM removed;
  - WILL is 98.9% of strong modals, so modal confidence mostly counts announcements.
- **9, agreement timing:** before the LM fixes it would compare FinBERT against an LM measure about to change.
- **10, translation check:** all 15 Nepali PDFs use the legacy Preeti font (Devanagari share 0.0000). Converting adds an unvalidated step to an optional check.
- **11, sensitivity:** the held-out result must be fixed before any variant rescores held-out statements. The add-back variant would need roles for 18 withheld terms.
- **12, design choices 17 to 22:** none depends on a result, and none has been computed.
- **15, order:** no policy rate is in view while terms are judged, matching the scripts' own rule.

**Disclosure for decision 2: prior knowledge from held-out statements** (step 8.2, 2026-10-18, on the user's instruction).

- **What was known:** the archived build counted 14 CRR firings: 2 tightening, 3 easing counted backwards, and 9 with no stance, some "kept unchanged" and some glossary rows.
- **Citation:** tag `archive/mt-primary` (commit `23ee2dc`, 2026-08-20), `data/stance_lexicon/hawkish_dovish.yaml`, lines 102 to 106. It was read with `git show`, and the tag was not checked out. The log first named for this, `notes/experiments/2026-08-15_stance-instrument-v02.md`, is in neither the tag (whose `.gitignore` ignores `notes/`) nor any other ref.
- **Which statements:** the archived development set, mp_2076_77 to mp_2081_82, all now lexicon_test.
  - That they came from this set is the user's statement. The cited lines do not name the statements; lines 11 and 12 of the same file list the development set.
  - This is prior knowledge from held-out statements.
- **How it is covered (the user's):** by the stated limitation that the post-2019 statements were studied before this split. That limitation is not yet written in any log or in the README of this repository; it is to be stated with the other limitations.
- **Why the rule is kept (the user's):** it rests on the synthetic case, and it is a scoring mechanism that can only prevent a hit, not a term chosen to fit.

### B2. Corrections

- **Decision 5:** a direction word may take its source and page from any R2 source: the three NRB framework documents, Apel and Blix Grimaldi (2012), or Shah et al. (2023). This replaces "from the three NRB framework documents" and closes the caveat "Decision 5 is narrower than R2".
- **Credit ceilings (A1):** restated as a scope judgement made before R1, not an R2 failure.
  - Thapa (2015) and WP 49, which describe the framework in the study period, do not list credit ceilings among NRB's instruments.
  - *NRB in Fifty Years* places them among the earlier direct controls. The page is open for the user to add.

  This replaces A1's "fails R2 for the study period" and closes A1's second caveat, on R2's wording.
- **Negation:** a negator within the window before an instrument, its direction word, or a one-way term voids the hit. S7's instrument clause is kept and decision 4's clauses are added. S7's current text already covers these three positions (the hit's term, or for a two_way hit its direction word), so only its negator list and the window's home change. The window stays 3 tokens, within one segment.
  - **The window's home:** config only (`stance.negation_window`). S7's `negation_tokens` stays in `hawkish_dovish.yaml` until the wiring step, and is removed there together with the engine change and its test (the user's choice when asked). Removed now with no code change, it would fail `tests/test_stance.py:219` (the committed lexicon loads with negation 3), and 07b, 09, 10, 12, 13, 14 and 15 would raise a KeyError on loading the lexicon (`src/nrbnlp/stance.py:118` reads it).
  - **Contractions,** counted without reading context:
    - n't forms (letters followed by n't, with a straight or curly apostrophe): 0.
    - "cannot": 10 in 5 statements, all in prose segments. mp_2067_68 has 4, mp_2069_70 1, mp_2071_72 2, mp_2072_73 2 and mp_2080_81 1.
  - **"cannot" (the user's decision, from the counts only, without reading context):** added to `stance.negators`. It is the written one-word form of "can not", and "not" is on the Loughran and McDonald list, so this extends their list by form, not by meaning.
- **Hold words:** a hold word is never consumed, so one hold word can block every instrument in its window. It needs no R2 source, because it can only prevent a hit, never add one.
- **Reference added:** Loughran, T. and McDonald, B. (2011). When is a liability not a liability? Textual analysis, dictionaries, and 10-Ks. *Journal of Finance*, 66(1), 35-65. It is in `candidates.yaml` under `sources` as `loughran_mcdonald_2011`, with no page recorded. This closes the caveat that it was not in the repository's source lists.
- **Config:** the LM and H2 keys added in `2541082` are kept.

Caveat: the contraction count covers the whole corpus, as instructed, so it includes lexicon_test statements (mp_2080_81). It counts a word form, not a stance hit, and no context was read.

### B3. Settled by the step 8.4 and 8.5 specifications

On the user's instruction, the body definition (step 8.4) and the "may" rule (step 8.5) are settled by those specifications and leave the open-items list. Neither specification is in `notes/experiments/` as of this amendment.

### B4. Status of "Left for the implementation steps"

| point | status |
|---|---|
| Hold words: consumed, and a source | closed (B2) |
| Negation scope | closed (B2) |
| Contractions | closed (B2): no n't forms; "cannot" added |
| The body | settled by the step 8.4 specification (B3) |
| "May" | settled by the step 8.5 specification (B3) |
| Two homes for the window | decided (B2); the lexicon key goes in the wiring step |
| The validator | open |

### Open items that remain after the second amendment

**User decisions and facts:**

1. **Registry facts** (summary item 1): the rate columns come after the freeze (decision 15).
2. **Shock confirmation** (A2): enter and check the release dates, then set `periods.confirmed: true`.
3. **Unavailable statements in the validator** (decision 13): how it treats mp_2066_67 and mp_2068_69.
4. **Policy rate's weak source** (open item 1, summary item 8): a source, or the weakness stated in the methods chapter.
5. **Pages to add:** *NRB in Fifty Years* for credit ceilings (B2), and Loughran and McDonald (2011) for the negation list.
6. **Held-out variants** (decision 11): set `allow_held_out_variants: true` once 09's run is logged.

**Work, before the freeze:**

7. Amend the scoring spec for decisions 2 to 4 (hold words, tie rule, negator list and source) and wire the new config keys into the engine. Remove S7's `negation_tokens` from the lexicon file in the same change, with its test.
8. Body scope for stance, LM and FinBERT (step 8.4), and the R1 rerun on body-only development prose.
9. LM fixes and rescoring (step 8.5).
10. Roles and polarity for the R1 survivors, with the rate_term flags (decision 6). Decision 4 replaces the Shah panel C negators, which are still candidates in `candidates.yaml`; the roles step records what becomes of them.
11. A source and page from any R2 source, or a drop, for each unsourced direction word (decision 5, B2).
12. Blocked collocations for repo and reverse repo (step 8.6, A3).
13. Audit and R6, then freeze and tag the lexicon.

**Work, after the freeze:**

- Enter the rates, then run 09 once.
- H1, and H2 once the shock lists are confirmed.
- The agreement, with FinBERT against LM only after step 8.5.
- Sensitivity, after 09 is logged, and the step 4.2 whole-document check.
- Take `13_mt_check.py` out of `make all` (decision 10).

**Limitations to state:** summary items 24 to 30, and the Preeti font (decision 10). Summary item 23 applies only to the whole-document check.

**Housekeeping:** summary items 31 to 33.

## Third amendment, 2026-10-18 (16:20 +0545)

Recorded on the user's instruction before the R6 audit runs. The lexicon has no terms yet, so the audit has never produced a row. The entries and amendments above are left as written.

### C1. How held occurrences are judged in the R6 audit

- **What the audit shows.**
  - `reports/stance_occurrences.csv` has a row for every two_way occurrence that a hold word kept from pairing (S11). `held_by` gives the hold word, and `hold_correct` is left empty for the user. Both sit next to `monetary`, also left empty, for the R6 judgement of every occurrence.
  - `reports/stance_term_summary.csv` counts the held occurrences per term (`held`).
  - `07b_audit.py` prints the number held by each hold word.
- **When a hold is correct:** when the hold word says that the instrument itself is unchanged.
- **Threshold:** R6's 0.9, applied per hold word: the share of that hold word's holds judged correct.
- **Remedy:** the only remedy is a blocked collocation for that hold word, inside which the word does not hold, for example "kept rising" or "remained high".
- **File names.** The instruction named "the existing monetary column" and `r6_summary.csv`, but neither existed: the audit had no judgement column, and its per-term summary is `stance.term_summary` (`reports/stance_term_summary.csv`). So the `monetary` column was added, empty, and the held count went into that summary.

### Not settled by C1

- **The remedy has no mechanism yet.** A hold word cannot carry blocked collocations: S11 and config have no place for them, and the engine has no such check. A spec clause, a config key and engine support are needed before any remedy is applied.
- **A hold word still below 0.9 after its remedies:** what happens to it is not decided. It could leave `stance.hold_words`, or stay as a stated limitation.

## Fourth amendment, 2026-10-18 (16:42 +0545)

Recorded on the user's instruction before the R6 audit runs. The entries and amendments above are left as written.

### D1. A hold word that stays impure is dropped

- **Rule:** a hold word still below 0.9 after its remedies is dropped from `stance.hold_words`.
- **Closes:** the second open point under C1.
- **Remedies:** the only ones are blocked collocations. The engine now applies them (`stance.hold_word_blocked`, S11; commits `8411bd5` and `86af9ff`), which closes the first open point under C1.
- **Not changed:** the 0.9 threshold per hold word is R6's `min_purity`.

### D2. One list of stated limitations

`notes/limitations.md`, tracked from now on, is the single list of the limitations the thesis states. It starts with:

- summary items 24 to 30;
- the Preeti font (decision 10);
- the post-2019 statements studied before this split (second amendment);
- the one pre-2019 held-out statement (decision 13);
- the policy rate's weak source, until a source and page are found (open item 1).

## Fifth amendment, 2026-10-19 (09:05 +0545)

Recorded on the user's instruction before H2 runs. The entries and amendments above are left as written.

### E1. H2's primary measure

H2's primary measure stays the standard Loughran-McDonald Uncertainty list with the two mechanical fixes of decision 8:

- only positive dictionary years count;
- the month "may" is not counted, under `lm.may_month` as of `a79a071`.

### E2. A sensitivity variant: uncertainty excluding the risk family

- **The variant:** LM uncertainty without RISK, RISKS and RISKY (`sensitivity.risk_family`). REVISED is not part of it.
- **When it runs:** declared now. It runs in step 8.12 next to the primary H2 result.
- **Config:** it is listed in `sensitivity.variants` as `uncertainty_excluding_risk`.
- **Code:** it is not a lexicon variant, so `14_sensitivity.py` knows the name but does not build it (`nrbnlp.sensitivity.VARIANT_KINDS`). The code that computes it comes with step 8.12.

### E3. What prompted it, and what had been seen

- **Prompted by:** the driver sentences of the FinBERT-against-LM agreement run on 2026-10-19 (`2026-10-19_agreement-finbert-lm.md`). Among them, RISK and REVISED often name a regulatory instrument or a procedure ("risk weight", "will be reviewed and revised"). That is the domain-sense problem first noted on 2026-10-17 (diagnostic 4 of `2026-10-17_lm-scores.md`).
- **No H2 result has been seen.** `11_h2.py` has never run on the corpus, and no shock-against-stable grouping, mean or effect size has been computed.
- **What had been seen:**
  - per-statement LM scores in both scopes, logged without shock grouping;
  - the FinBERT-against-LM agreement;
  - the share of uncertainty hits that are risk words or REVISED (`2026-10-19_lm-risk-shares.md`), computed in the same step, just before this record.

  The shock statements are listed in config and the per-statement values are in the logs, so the two could be compared by eye. No such comparison was made or computed.
- **Config hash:** `d78e4d642f4d` (was `7b93d71396cc`).

## Sixth amendment, 2026-10-19 (09:22 +0545)

Recorded on the user's instruction in step 8.6, before any role is approved and before the R6 audit. The entries and amendments above are left as written.

### F1. "extend" and "withdraw" are dropped

- **Decision:** both are dropped. This closes decision 5's open point and open item 6.
- **Reason:** neither had a source, as decision 5 requires. Their only pairing, the refinancing facility (two-way reverse), is withheld by R1 on body-only lexicon_dev prose: 1 occurrence in 1 statement, against 4 in 3 on the whole document (`2026-10-19_r1-body-and-exclusions.md`).
- **Files:** neither was a candidate, so no file changes.

### F2. Blocked collocations for repo and reverse repo

- **The forms:** following A3, the repo entry blocks "repo rate" and "repo rates", and the reverse repo entry blocks "reverse repo rate" and "reverse repo rates". Each blocked form contains its entry's term, as S4 requires.
- **Effect:** a "repo" inside "reverse repo rate" is already taken by "reverse repo" (S3) and is also inside a blocked "repo rate", so it never scores.
- **The plurals:**
  - "repo rates", "reverse repo rate" and "reverse repo rates" occur 0 times in lexicon_dev prose, in both the body and the whole document; "repo rate" occurs 7 times in the body and 8 on the whole document (counts only, no sentence read).
  - The plurals are blocked for held-out text only; on the development statements they change nothing.

### F3. The role convention

- **Direction words:** they take polarity up or down, as the entry schema defines.
- **Direction and stance:** only direct two-way instruments survive R1 on the body, so up means tightening and down means easing for every two-way hit.
- **The user's role names:** "tightening direction" is direction/up, and "easing direction" is direction/down. "Hawkish" and "dovish" are one_way with that polarity, and "two-way instrument" is two_way.

## Seventh amendment, 2026-10-19 (09:27 +0545)

The user's decisions on the draft roles of `2026-10-19_draft-roles.md`, recorded before any role is approved and before the R6 audit. Each reason is the user's. The entries and amendments above are left as written.

### G1. Rate collocations of the SLF and deposit collection are blocked

- **Decision:**
  - The standing liquidity facility entry blocks "SLF rate", "SLF rates", "standing liquidity facility rate" and "standing liquidity facility rates".
  - The deposit collection entry blocks "deposit collection rate" and "deposit collection rates".
- **Reason (the user's):** the same as the repo rate (A3): a rate named after an operation is not the operation.
- **Counts behind it** (draft log, flag 5; counts only, no sentence read): "SLF rate" occurs 5 times in the body of the lexicon_dev prose and 15 on the whole document; "deposit collection rate" 2 and 3.

### G2. "tighten" and "ease" are dropped as direction words

- **Decision:** both are dropped. No one-way term is created for them. Both are marked excluded in `candidates.yaml`.
- **Reason (the user's):**
  - Shah's A2 and B2 panels pair with condition nouns, and applied to instruments these two score backwards: "tighten" as down, "ease" as up.
  - No source labels them one-way, and the one-way terms "tightening" and "easing" cover the meaning.

### G3. "easing" is one-way dovish only

- **Decision:** "easing" is one-way dovish, from Shah et al. (2023), section 3.3, p. 6667. Its Table 1 panel B2 role (a direction word, which would be up) is dropped.
- **Reason (the user's):** the B2 role would score easing backwards, as for "ease" (G2).

### G4. Six direction words are dropped

- **Decision:** "stable", "anchor", "improve", "rapid", "strong" and "weak" are dropped as direction words, and marked excluded in `candidates.yaml`.
- **Reason (the user's):** their direction role exists only to pair with condition nouns, which decision 1 excluded.

### G5. "cut" and "downward" are a stated limitation

- **What it says:** both are withheld by R1, with 1 body occurrence each in lexicon_dev prose, so "the policy rate was cut" scores nothing.
- **Where:** stated in `notes/limitations.md`. R1 is not changed.

## Eighth amendment, 2026-10-19 (09:35 +0545)

How the R6 worksheet's rows are defined and judged, recorded on the user's instruction (points A to D) before `07b_audit.py` runs on the approved roles. No audit row has been produced. The entries and amendments above are left as written.

### H1. Rows (A)

- **Where:** body-only lexicon_dev prose. `07b_audit.py` moves to the body scope in step 8.7, as R1 did in step 8.6, and calls `guard_lexicon_inputs` before reading anything.
- **Rows are scored hits only:**
  - one-way terms: each occurrence that scores;
  - two-way instruments: each instrument hit, showing the direction word it took;
  - held occurrences: one row each, as C1 specifies, with `held_by` and `hold_correct`.
- **No rows of their own:**
  - Direction words get none. A direction word's purity is computed from the instrument hits it took part in.
  - Unpaired direction words and forms inside blocked collocations are counted in the summary.
  - A hit voided by a negator does not score, so it is counted in the summary (negation-voided). The worksheet's negator column is therefore empty in every row.

### H2. The judgement (B)

- **`monetary` is y when both hold:**
  - the term is used in its monetary policy sense;
  - the hit's direction is right: the instrument was set, moved or held at the level in the direction scored.
- **Otherwise it is n.**
- **Purity:**
  - A term's purity is the share of y among its judged rows.
  - A direction word's purity is the share of y among every instrument hit it took part in.
  - The threshold is R6's 0.9.
- **Held rows (Claude's reading, for the user to confirm):**
  - No direction was scored, so `monetary` judges the sense only.
  - `hold_correct` judges the hold (C1: correct when the hold word says the instrument itself is unchanged).
  - Held rows do not count in the instrument's purity. They count in their hold word's, per C1.

### H3. Coverage (C)

The summary counts, per instrument, the occurrences that did not score: no direction word in the window, and not held. This is a coverage figure, with no rows.

### H4. Sampling (D)

- **The sample:** where a term has more than 40 rows, a seeded random sample of 40 is judged for that term's purity (`stance.r6.sample_size`, `stance.r6.seed`). The worksheet marks the sampled rows (`sampled`).
- **Instrument rows:** all of them stay in the worksheet. Direction-word purity uses every instrument hit, sampled or not.
- **One-way rows:** a one-way term with more than 40 rows keeps only its sampled rows, since no other purity uses them.
- **Held rows:** always all in the worksheet, judged per hold word. They are not part of the instrument's sample.
- **R6 text:** the `how` of R6 in the lexicon file says "Judgement on every development occurrence". For a term with more than 40 rows, this decision judges a sample instead. The file's text is left as it is, for the user to decide.

### H5. Outputs

- **`reports/r6_worksheet.csv`:** one row per scored hit or held occurrence, with these columns:
  - term, role, row_type (hit or held), doc_id, seg_id;
  - span (the matched form as printed), stance (the direction scored), direction_word (the word taken, or for a held row the word it would have taken) and direction_term;
  - held_by, negator, tie, sampled, sentence;
  - monetary and hold_correct, both empty for the user.
- **`reports/r6_summary.csv`, per term:**
  - occurrences, documents (with an occurrence), hits (scored), rows, sample_size;
  - ties, held (hold-blocked), negation_voided, in_blocked (occurrences inside blocked collocations);
  - unscored (instruments: no direction word, not held), and for direction words paired_hits and unpaired;
  - never_fires (no scored hit; for a direction word, no instrument hit).
- **No per-document score or total is computed or shown.**
- **Config:** these replace `stance.occurrences` and `stance.term_summary`, the file names in C1, which never held a row.

## Ninth amendment, 2026-10-19 (09:43 +0545)

Recorded on the user's instruction before any R6 judgement: the worksheet's `monetary` and `hold_correct` columns are empty in all 131 rows. The entries and amendments above are left as written.

### I1. "monetary" for one-way operation terms

- **The terms:** repo, reverse repo, standing liquidity facility, deposit collection, outright sale, outright purchase and NRB bonds.
- **When y:** only when the sentence reports or announces using the operation to inject or absorb liquidity.
- **When n:** a sentence that defines the instrument, describes the framework or lists instruments has no direction.
- **Relation to H2:** this applies H2's rule (the monetary sense and the direction right) to the operations.

### I2. Claude's three choices of the eighth amendment: confirmed

1. **Held rows:** `monetary` judges the sense only, and `hold_correct` judges the hold. The row counts toward its hold word's purity, not the instrument's.
2. **One-way terms over 40 rows** are judged on their 40 sampled rows (H4).
3. **R6's text** is amended to match what the audit does (I3).

### I3. R6's `how` is amended

- **The new text:** in `data/stance_lexicon/hawkish_dovish.yaml`, R6's `how` now says that judgement is on every scored hit of a term, or on a seeded random sample of 40 where it has more, and how direction words and hold words are judged.
- **Kept:** the threshold (`min_purity: 0.9`), the remedies and R6's `states` are unchanged.
- **Before any judgement:** no R6 judgement existed when the text changed.

### I4. The purity calculation is fixed before the judgements

`scripts/07c_r6_purity.py` is written, tested and committed before any judgement exists (`2026-10-19_r6-purity-code.md`). It computes, against R6's `min_purity`:

- **per term:** the share of y in `monetary` among the term's sampled hit rows;
- **per direction word:** the share among every instrument hit it took part in;
- **per hold word:** the share of y in `hold_correct` among its held rows.

It reports n beside every purity.

## Tenth amendment, 2026-10-19 (10:05 +0545)

Recorded on the user's instruction before any purity is computed. No judgement has been written to `reports/r6_worksheet.csv`, and `reports/r6_purity.csv` does not exist. The user's first batch of judgements was given in chat before this record and is not yet written in (J3). The entries and amendments above are left as written.

### J1. Only NRB's own action or stance is y

- **Decision:** `monetary` is y only when the action or stance is NRB's own. Actions of other central banks are n, for example the Reserve Bank of India's or the central bank of China's.
- **Relation to H2 and I1:** this adds a condition to both.

### J2. How the user judges

- **The user's statement:** "I judge with Claude's suggested readings in hand."
- **What Claude has given in this session:** no reading of any R6 row. With the full list of the 131 rows, it gave only facts about how four rows came to match:
  - "inter-bank rate" splits at the hyphen;
  - the source typo "revese repo";
  - two sentences joined at "6.5 percent .The";
  - words between that kept two blocked collocations from matching.

  Any other readings the user holds were not made in this session.

### J3. Numbering in the first batch

- **What went wrong:** the first batch of 30 rows, sorted by term, was posted as a Markdown numbered list using worksheet row numbers. The display renumbered the items consecutively from 58, so the numbers the user saw (58 to 87) were not worksheet rows.
- **What follows:** the user's reply for that batch is not written in until the user confirms which worksheet rows it means. Later batches label each row "Row N", which is not renumbered.

## Eleventh amendment, 2026-10-19 (13:00 +0545)

Step 8.8: the user's R6 remedies, decided as one package after the purities of `2026-10-19_r6-purity.md` and before any rerun. Where the engine changes, the spec (here and in the lexicon file's scoring clauses) is committed before the engine code. Each reason is the user's unless marked as Claude's. The remedies are R6's own (a term below min_purity is narrowed and checked again, or dropped), derived from the development judgements; no held-out text was read. The entries and amendments above are left as written.

### K1. A segment naming another central bank is not scored (new clause S13)

- **Decision:** stance scoring skips every segment that names another central bank. This enforces J1 in the engine.
- **The list,** fixed by the user from general knowledge, not from held-out text, as `stance.other_central_banks` in config: Reserve Bank of India, RBI, People's Bank of China, central bank of China, Federal Reserve, US Fed, the Fed, European Central Bank, ECB, Bank of England, Bank of Japan, State Bank of Pakistan, and the plural "central banks".
- **Stance only.** Loughran-McDonald and FinBERT scoring are unaffected, and so is R1's count (07), which is not scoring.
- **How a name matches (Claude's choice, as every form matches):** as a run of tokens (S2), ignoring case. So "the Fed" also matches "the fed", and never matches inside "the Federal ..." (FEDERAL is another token); a curly apostrophe in "People's" counts as a straight one.
- **What a skipped segment is (Claude's choice):**
  - It has no hit, no hold and no occurrence, so the R6 audit gives it no row and no count.
  - It is still a prose segment and stays in the S8 denominator, like any other prose segment without a hit. The alternative, removing it from the denominator, is open to the user.
- **The digest:** the list is a scoring setting and enters the lexicon digest (S9).

### K2. Blocked collocations (S4 for entries, S11 for the hold word)

| entry or hold word | blocked | the judged rows it addresses (`2026-10-19_r6-purity.md` numbering) |
|---|---|---|
| bank rate | "inter-bank rate", "inter bank rate" | 32, 51, 65 |
| high (direction word) | "whichever is higher" | 27, 45 |
| cash reserve ratio | "maintenance period for CRR" | 123 |
| maintained (hold word, config) | "to be maintained", "maintained by" | 59 (`hold_correct` n) |
| easing | "situation easing", "easing of liquidity management" | 94, 38 |
| tightening | "tightening in margin lending" | 8 |
| standing liquidity facility | "standing liquidity facility (SLF) rate" | 130 |

How the user's list was written in (Claude's, to fit S2 and S4):

- **"interbank rate" is not written.** Under S2 it is one token, INTERBANK, then RATE, so it never contains the form "bank rate" and would block nothing. "inter-bank rate" and "inter bank rate" are the same tokens (INTER BANK RATE); both are written as the user gave them.
- **The CRR's "maintenance period":** S4 needs a blocked form that contains the term, so the user's phrase is joined to the CRR as its one development occurrence joins them ("The maintenance period for CRR is increased ..."). Other joins ("CRR maintenance period", "maintenance period of CRR", the full name) have no development occurrence and are not written; the user can add them.
- **"SLF rate" with or without the parenthesis:** parentheses are not tokens, so "(SLF) rate" is SLF RATE, already blocked by "SLF rate" since G1. "standing liquidity facility (SLF) rate" is STANDING LIQUIDITY FACILITY SLF RATE and covers both the full name and the SLF inside it.
- **No plurals are added.** "inter-bank rates" and "standing liquidity facility (SLF) rates" occur 0 times in lexicon_dev body prose (counts only).
- **The engine now refuses a blocked form that contains none of its entry's forms,** as the entry schema already says ("multiword forms containing the term"); S4 says so too.

### K3. The operation terms need a rupee amount (anchor "Rs")

- **Decision:** repo, reverse repo, outright sale, outright purchase, deposit collection, NRB bonds and standing liquidity facility take `anchors: ["Rs"]`. Under S4 a term counts only when RS occurs within window_tokens (12), on either side, in the same segment. Numbers are not tokens, so in "Rs 10 billion" RS is next to BILLION.
- **Reason (the user's):** the judging rule (I1) counts reported use, and reported use carries an amount.
- **Derived from the development judgements,** as the user instructed to record.
- **Counts (lexicon_dev body prose, counts only):** "Rs" occurs in 292 of 2,400 segments; "NRs" and "NPR" in none; "rupees" in 2, and it is not an anchor.

### K4. "accommodative" is dropped

- **Reason (the user's):** no remedy separates its rows, and its purity is 0.5 (n 2).
- **Files:** its entry is removed from the lexicon, and it is marked excluded in `candidates.yaml`.

### K5. "policy rate" is kept, flagged "no development evidence"

- **Reason (the user's):** K1 leaves it no development rows (both named "the central banks"). It is a rate term, so the excluding_rate_terms version is unaffected.
- **Files:** its entry's `audit` records `r6: no development evidence`.

### K6. The rerun of 07b and 07c

- **07b:** existing judgements are kept on rows that still exist; new rows are left blank and listed for the user; nothing is judged by Claude.
  - **How a row "still exists" (Claude's choice):** its ROW_KEY (doc_id, seg_id, term, row_type, span, direction_word, held_by, sampled) matches a judged row. Where several judged rows share a key (repo, worksheet rows 21 and 22, both n), the judgements carry when the new worksheet has no more rows with that key, and either the counts match or the judgements agree; otherwise every row with that key is left blank.
  - This replaces 07b's refusal when the rows differ, which left the decision to the user; the user has now decided it.
- **07c:** an item with an unjudged row is reported as pending, with its judged n, its y and the number pending; its purity is over the judged rows only. An item whose rows are all judged is computed exactly as before (I4). This replaces 07c's refusal of a worksheet with blanks.

**Config hash:** `c8df4771cc76` (was `0efcc037c6ee`), from K1's list. The lexicon file's scoring clauses (S1, S4, S8, S9, S13, G1) were amended with this record; the remedies of K2 to K5 are written into the lexicon with the engine change.

## Twelfth amendment, 2026-10-19 (13:10 +0545)

The user's judgement of the one new row of `2026-10-19_r6-remedies.md` and the remedies that follow from it, derived from development rows and recorded before 07b and 07c rerun. No held-out text was read. The entries and amendments above are left as written.

### L1. Row 19 is n

- **The judgement (the user's):** `monetary` n. "'increase' refers to liquidity; the CRR itself is reduced." Written into `reports/r6_worksheet.csv` at about 13:10 +0545, changing only that cell.
- **What it gives (07c at 13:10:10):** the cash reserve ratio is 0.667 (n 3) and "increase" 0.500 (n 2), both below 0.9; easing stays 0.500 (n 2).

### L2. "increase", "increasing" and "reduce" are blocked before "liquidity"

- **Decision:** each form of the direction words increase and reduce is blocked when directly followed by "liquidity":
  - the increase entry: "increase liquidity", "increases liquidity", "increased liquidity";
  - the increasing entry: "increasing liquidity" ("increasing" is its own direction word, so the collocation goes on that entry, as S4 requires);
  - the reduce entry: "reduce liquidity", "reduces liquidity", "reduced liquidity", "reducing liquidity".
- **Reason (the user's):** a direction word applied to liquidity describes liquidity, not an instrument.
- **Derived from development rows:** row 19 of the worksheet.
- **Counts (lexicon_dev body prose, counts only):** "increase liquidity" occurs once, in row 19's sentence. The other seven occur 0 times, so they act on held-out text only.

### L3. "easing" is dropped

- **Reason (the user's):** its purity is 0.5 after the foreign filter, and the only remedy left would be a block naming specific countries ("monetary easing in India and China"), too narrow to generalise.
- **Files:** its entry is removed from the lexicon (with its blocked collocations of K2), and it is marked excluded in `candidates.yaml`.

### L4. Confirmed and closed

- **The denominator (K1):** a segment skipped under S13 stays in the intensity denominator, as Claude chose.
- **The CRR's maintenance period (K2):** no further wordings are added; "maintenance period for CRR" is the only one.

### L5. What happens after the rerun (the user's instruction)

- **Row 19's sentence:** if the only new or changed row is row 19's sentence with the CRR paired to "reduced", it is marked y. The user's judgement, given in advance: the CRR is reduced. If any other row is new or changed, Claude stops and shows it.
- **The freeze:** if every term, direction word and hold word then passes or has no rows, the lexicon is frozen:
  - `frozen: true`;
  - its digest (the lexicon file with the config settings of S9) recorded in config and in the log;
  - a commit, and the tag `lexicon-v1-frozen` pushed to origin.

  Otherwise Claude stops and shows the result.

## Thirteenth amendment, 2026-10-19 (14:10 +0545)

Recorded on the user's instruction before step 8.10, after the lexicon freeze (`fc8ca44`) and before any stance, H1 or H2 result exists. The entries and amendments above are left as written.

### M1. The derivation set is pinned

- **Decision:** `splits.lexicon_derivation_docs` lists the 7 statements that R1, the R6 audit, R6 purity and the LM "may" check actually read: mp_2067_68, mp_2069_70, mp_2070_71, mp_2071_72, mp_2072_73, mp_2073_74 and mp_2075_76.
- **What reads it:** 07, 07b, 07c and 06b read only this list, not every available lexicon_dev statement (`nrbnlp.splits.derivation_docs`; for 06b, `lm.may_check.split`).
- **Why:** mp_2066_67 became available on 2026-10-19, after the freeze, when its PDF was found on NRB's site. Unpinned, a rerun of any of these scripts (step 8.13 reruns everything) would read it and no longer reproduce the frozen record.
- **mp_2066_67** stays in lexicon_dev for the analysis: it joins the development fit in 09. It took no part in deriving the lexicon.
- **The drawn split** (lexicon_dev, lexicon_test, the seed) is unchanged.

### M2. Noted for step 8.11

LM (06) and FinBERT (08) scores do not yet exist for mp_2066_67 and mp_2068_69, which became available on 2026-10-19. Both must be scored before H2 and the agreement run.

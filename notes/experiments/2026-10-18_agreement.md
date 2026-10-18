# Agreement between instruments (code only; no run on the corpus)

- **Date:** 2026-10-18 (code written and tested; finished by 09:41 +0545)
- **Question:** Across documents, how do instruments relate?
  - FinBERT's document score against net stance, with Pearson and Spearman.
  - FinBERT's neutral share against LM uncertainty, the same way.
  - Which three documents disagree most in rank, and, for each, which ten sentences drive the gap on each instrument? FinBERT is not treated as ground truth.
- **Config hash:** `54dbc9d2ba8a`. The new `agreement` section has `top_documents` 3, `top_sentences` 10 and four output paths.

## Status

- **FinBERT score against net stance:** this cannot run. There are no stance scores, because the lexicon has no terms and is not frozen, and `09_stance_oos.py` has not run.
- **FinBERT neutral share against LM uncertainty:** this could run now, since both inputs exist. **It was not run**, on purpose:
  - It would be the first result bearing on the validity of LM uncertainty.
  - The user's decisions on the LM matching issues (open item 8: "May" the month, dropped words, WILL) are still open.
  - A change to LM matching made after this result would be a change after seeing a result (AGENTS.md section 1).
  - The user decides whether to run it now or after item 8.

## Code

- **`src/nrbnlp/agreement.py`.** Each instrument's document value is written as a ratio of sums over its sentences, `value = sum(numerator) / sum(weight)`:

  | instrument | numerator per sentence | weight per sentence |
  |---|---|---|
  | FinBERT score (P(positive) - P(negative), length-weighted) | words x (P(positive) - P(negative)) | words |
  | FinBERT neutral share | 1 if labelled neutral | 1 |
  | LM uncertainty | uncertainty words | words |
  | net stance | hawkish - dovish hits | hawkish + dovish hits |

  - **`document_value`** recomputes a document value from its sentences. The script requires it to reproduce the stored document value, which shows the sentences really are what the score was made of.
  - **`agreement(documents, a, b, top)`:**
    - Gives Pearson and Spearman with diagnostic p-values (from `nrbnlp.h1.correlate`).
    - Gives average ranks for each instrument.
    - Gives an alignment: the second instrument's ranks are reversed when the observed Spearman's rho is negative. FinBERT good or bad news has no built-in direction against hawkish or dovish, or against uncertainty, so no direction is assumed.
    - Gives each document's gap (first rank minus aligned second rank) and marks the `top` documents by absolute gap. A gap of 0 is never marked.
  - **`contributions(numerator, weight, reference)`:** `(numerator - reference x weight) / sum(weight)`, where the reference is the instrument's mean over the documents compared. It measures how far a sentence moves its document above or below the average document. A document's contributions add up to its value minus the reference.
  - **`drivers(sentences, instrument, direction, k, reference)`:** the k sentences that move the value furthest in the given direction, and only sentences that move it that way. Neutral-share ties, where every neutral sentence moves the share equally, are broken by P(neutral).
  - **Direction:** on each instrument, the sign of that document's value minus the reference, in the instrument's own raw terms. The gap chooses which documents to explain, and the drivers show what puts each instrument's value where it is.
  - **`summary_markdown`:** the correlations, the alignment used, the top documents' ranks, and each document's drivers on both instruments, treated the same way. It also gives the reasons for any comparison not run, and states that no instrument, FinBERT included, is ground truth.
- **`scripts/12_agreement.py`:**
  - **When a comparison runs:** only when both its instruments are available.
    - FinBERT outputs.
    - LM scores and the licensed LM dictionary, which is needed to count uncertainty words per segment.
    - Stance scores from the frozen lexicon, with the lexicon sha256 matching. Stance hits per segment are recomputed with that same frozen lexicon.
  - **Unavailable comparisons:** each is reported with its reason, and the script exits 1 only when nothing can run.
  - **Sentence data:** comes from the prose segments, with FinBERT sentences joined on seg_id (one to one). The section label is carried along, so drivers in back matter are visible.
  - **Outputs:** `reports/agreement.csv` (correlations, alignment, references), `reports/agreement_documents.csv` (every document's ranks, gap and directions), `reports/agreement_sentences.csv` (drivers with full text) and `reports/agreement_summary.md`.
- **Tests:** `tests/test_agreement.py` has 14 tests, all synthetic. They cover:
  - **Contributions and values:** contributions add up to the distance from the reference; document values are ratios of sums; an extreme value (net stance 1.0) still has drivers.
  - **Drivers:** each direction is honoured; sentences without weight are never drivers; neutral ties are broken by P(neutral).
  - **Gaps:** gaps under positive and negative alignment, with directions in raw terms; documents without a value or without a gap.
  - **Summary:** never calls an instrument right.
  - **The script on a four-document project:** both comparisons run and list drivers; the stance comparison is skipped while stance scores are missing; scores the sentences cannot reproduce are refused; the script refuses when nothing can run.

  The full suite has 309 tests, all passing with warnings as errors, and ruff is clean.

## How the driver definition was reached (synthetic data only)

1. **First version:** contributions were measured from the document's own level, and directions came from the sign of the gap. The synthetic summary showed two problems:
   - A document at net stance 1.0 had no drivers, because every hit segment equals the document's own level.
   - With a gap of 0.5 rank and both instruments placing the document at the same end, the gap's sign asked for sentences lowering a net stance of 1.0, and there were none.
2. **Final version:** contributions are measured from the cross-document mean, and directions come from the side of that mean each value is on. Every listed document then has drivers on both instruments, and a document's contributions add up to its distance from the average document.

No corpus text or score was used for any of this.

## Command

None on the corpus. `scripts/12_agreement.py` was run only on the synthetic test project (in the scratchpad, `agreement_demo/`) to read its summary. The code was committed as `e3c1e9a` (09:41:47 +0545), with no corpus run.

## Design choices (made before any result; the user may change any of them)

1. **Rank alignment** follows the sign of the observed Spearman's rho, because no direction between the instruments is assumed.
2. **Drivers** are measured from the cross-document mean, in the direction of each instrument's own placement.
3. **The user's "document tone"** is FinBERT's length-weighted P(positive) - P(negative) (`pos_minus_neg`). It is called the FinBERT score here, so that "tone" is never attached to a construct of the study.
4. **p-values** are given with the coefficients and labelled diagnostic, as in steps 4.1 and H1.

## Caveats

- **Small n.** About 15 documents, so the coefficients and the top-three list are fragile, and ranks with ties are averaged.
- **Back matter is included.** All instruments score every prose segment, including back matter: up to 58% of a document's prose segments are appendix rows (`2026-10-18_section-detection.md`). Drivers may come from there, and their section label shows it.
- **Where net stance has drivers.** It has them only in segments with hits; segments without hits never drive it.

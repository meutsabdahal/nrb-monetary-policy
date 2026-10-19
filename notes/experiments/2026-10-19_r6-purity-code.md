# The R6 purity calculation, fixed before any judgement

- **Date:** 2026-10-19, after commit `2a7048c`. The checks ran at 09:46:47 +0545.
- **Question:** how is R6 purity computed from the judged worksheet, fixed and tested before any judgement exists?
- **Config hash:** `0efcc037c6ee` (was `b963b445ffc6`): `stance.r6.purity: reports/r6_purity.csv` is added.
- **Lexicon digest:** `e551e820986b` (was `18f9434ff9f1`). R6's `how` is amended (ninth amendment, I3); no entry changed.
- **The worksheet at this commit:** 131 rows. `monetary` is empty in all 131, and `hold_correct` in the one held row.

## Recorded first (decision log, ninth amendment)

- **I1, one-way operation terms:** for repo, reverse repo, SLF, deposit collection, outright sale, outright purchase and NRB bonds, `monetary` is y only when the sentence reports or announces using the operation to inject or absorb liquidity. A definition, a framework description or a list of instruments is n.
- **I2, three choices confirmed:**
  - a held row's `monetary` judges the sense only;
  - `hold_correct` judges the hold, counting toward the hold word;
  - terms over 40 rows use their 40 sampled rows.
- **I3, R6's text:** R6's `how` now says that judgement is on every scored hit of a term, or a seeded sample of 40 where it has more. A direction word is judged over the instrument hits it took part in, and a hold word over its holds. The threshold, the remedies and `states` are unchanged.

## The calculation: `nrbnlp.lexicon_derivation.r6_purity` and `scripts/07c_r6_purity.py`

Purity is the share of y, against R6's `min_purity` (0.9, read from the lexicon file), with n beside it:

| kind | rows used | column |
|---|---|---|
| term (two_way and one_way) | its hit rows marked `sampled`; held rows are not used | `monetary` |
| direction word | every two_way hit row whose `direction_term` is the word, sampled or not | `monetary` |
| hold word | every held row whose `held_by` is the word | `hold_correct` |

- **Status:** pass at or above 0.9, below under it, and no rows when n is 0. Every one of the 32 entries and 7 hold words gets a row in `reports/r6_purity.csv`, with kind, name, role, polarity, n, y, purity, min_purity and status.
- **07c refuses:**
  - when any row's `monetary`, or any held row's `hold_correct`, is blank or not y or n;
  - when the worksheet is no longer what the audit gives with the current lexicon. It recomputes the rows from the lexicon_dev prose through the leakage guard, and compares doc_id, seg_id, term, row_type, span, direction_word, held_by and sampled.
- **How it runs:** `make r6-purity` only, not under `make all`, since it waits for the judgements.

## The worksheet is protected

`07b_audit.py` never replaces a worksheet that holds a judgement:

- when its rows are unchanged, the file is kept as it is and only the summary is rewritten;
- when the audit gives other rows, nothing is written, and the user decides what becomes of the judgements.

`r6_audit` now holds the audit that 07b and 07c share.

## Checks

- **07b rerun:** with the amended R6 text, 07b gives a byte-identical worksheet and summary (sha256 compared before and after).
- **07c refuses the unjudged worksheet:** "monetary is blank in 131 of 131 rows; hold_correct is blank in 1 of 1 rows" (exit 1).
- **Tests: 467 passed (was 460).** Ruff is clean.
  - **Purity:** per term, from sampled hit rows only (0.9 passes), with held rows left out; per direction word, unsampled hits included; per hold word, from `hold_correct`; "no rows" for a term that never fires.
  - **Judgements:** blank, unknown and missing `hold_correct` are refused.
  - **Row identity:** row keys survive a CSV round trip, and a judgement is detected.
  - **07b:** keeps a judged worksheet whose rows are unchanged, and refuses when the rows change.
  - **07c end to end:** refuses an unjudged worksheet; writes purity with n once judged; refuses a worksheet the lexicon no longer gives.

## Limitation added

Limitation 17 in `notes/limitations.md`: 89 of 111 instrument occurrences (80%) score nothing, and instrument purities rest on 1 to 7 hits each.

## Decision

The purity calculation is fixed and committed before any judgement exists. The worksheet waits for the user's judgements.

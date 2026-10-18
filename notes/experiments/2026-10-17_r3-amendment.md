# Rule amendment: R3 admits reverse two-way instruments; credit ceilings dropped

- **Date:** 2026-10-17, committed at 15:57:44 +0545 as `7b5742a`
- **Question:** How does the refinancing facility score when expanding it eases but R3 admits only instruments where raising tightens? And what happens to credit ceilings, the remaining unsorted instrument whose direction runs the other way?
- **Config hash:** `b279749c7768` (unchanged).

## Command

None. Edits to `data/stance_lexicon/hawkish_dovish.yaml` and `data/stance_lexicon/candidates.yaml`, made on the user's instruction ("drop credit ceilings and amend r3 for refinancing facility").

## Result

**R3, before:** A two-way instrument qualifies only if raising it always means tightening.

**R3, after:** A two-way instrument qualifies only if raising it always means tightening, or always means easing, as expanding a refinancing facility does.

The monotonicity requirement is unchanged. A two-way instrument must still map one direction to one stance in every use, and the amendment only allows that mapping to run either way. The new wording is mine, written on the user's instruction to amend R3 for the refinancing facility.

Follow-on edits in the same commit:

- **R3 `how`:** each term's R3 judgement is recorded as its polarity: direct (raising it tightens) or reverse (raising or expanding it eases).
- **Entry schema:** two_way terms carry that polarity.
- **S5:** for a reverse term, an up word scores dovish and a down word hawkish.
- **candidates.yaml:**
  - The refinancing facility is reclassified as "two-way, reverse".
  - Credit ceilings are marked "dropped by the user on 2026-10-17, before step 3.3". The entry stays in the file as a record, with its source (Part III, Khatiwada p. 280).
  - The class legend gains the "two-way, reverse" and "dropped" classes.

## Decision

R3 was amended and credit ceilings dropped before step 3.3. This comes before any result: R1 has not run, no development occurrence has been read, and no corpus document has been scored.

## Caveats

- **The R3 change also affects credit ceilings.** Amended R3 would admit them as a reverse instrument, since raising a ceiling loosens. They are out because the user dropped them, not because R3 excludes them. The methods chapter should give the user's reason; this log does not record one.
- **The refinancing facility needs matching up and down words.** It scores only with direction words that are entered in the lexicon. The sourced candidates include "expand", "increase", "raise" and "rise" (Shah panel B2) and "reduce", "cut" and "decrease" (Shah panel A2). Words such as "extend" or "withdraw" have no source yet.
- **Two senses of "refinance" stay separate.** The refinance rate stays a direct two-way term and the refinancing facility is a reverse one. With longest match (S3), "refinance rate" and "refinancing facility" are different token runs and do not collide. A bare "refinance" or "refinancing" matches neither unless listed as a form, and listing it would mix the two senses.

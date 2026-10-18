# Hold-word blocked collocations

- **Date:** 2026-10-18, after commit `60d94f4`. Before the R6 audit has run: the lexicon has no terms.
- **Question:** Can a hold word carry blocked collocations, so that an occurrence such as "kept rising" does not hold an instrument? This is the only remedy for a hold word in the R6 audit (third amendment of `2026-10-18_decisions-before-freeze.md`).
- **Config hash:** `f7c8dafb56f9` at the spec commit (config unchanged).
- **Data read:** no corpus text and no rate data.

## Part 1: the spec (committed before any code)

- **S11:**
  - a hold word may carry blocked collocations, `stance.hold_word_blocked` in config: each hold word mapped to multiword forms that contain it, empty until the audit adds one;
  - an occurrence of the hold word inside a match of one of its blocked collocations does not hold, as S4's blocked forms do for entries;
  - blocked collocations are the only remedy for a hold word in the R6 audit.
- **S9:** the digest's settings include `hold_word_blocked`.
- **G1:** a test is added in which a hold word inside one of its blocked collocations does not hold.

## Part 2: the engine

- **Config hash:** `671aa4396bef` (was `f7c8dafb56f9`). The new key is `stance.hold_word_blocked: {}`.
- **Lexicon digest:** `1765170295ba` (was `76d573d27e36`), since the new setting enters it (S9).

### Changes

- **`src/nrbnlp/stance.py`:**
  - `SETTINGS` includes `hold_word_blocked`, and the `Lexicon` holds each hold word with its collocations;
  - in each segment, a hold-word occurrence inside a match of one of that word's blocked collocations is dropped before the holds are compared (S11);
  - at load, the engine refuses a key that is not a hold word, and a collocation that does not contain its hold word.
- **Audit:** an occurrence that a blocked collocation frees is no longer held, so it gets no `held_by`.

### Tests

**401 passed (was 398).**

- "The CRR, as inflation kept rising, was later raised further." scores nothing, because "kept" is 3 tokens away and "raised" 7. With `kept: ["kept rising"]` it scores hawkish and has no hold.
- "The CRR was kept, though rates were raised." is still held: the block covers "kept rising" only.
- The two invalid settings are refused, and the digest changes with `hold_word_blocked`.

**The instruction's example** was "inflation kept rising and the CRR was raised". It scores hawkish with or without the block, because "raised" (2 tokens from the CRR) is nearer than "kept" (4 tokens). The test checks that, and uses the sentence above to show the block actually working.

## Decision

The mechanism is in place and `hold_word_blocked` is empty. The R6 audit adds collocations hold word by hold word.

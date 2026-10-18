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

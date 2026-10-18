# Step 8.3: stance engine amendments

- **Date:** 2026-10-18, after commit `0c4f744`.
- **Question:** Can the stance engine implement decisions 2, 3, 4 and 6 of `2026-10-18_decisions-before-freeze.md` (hold words, the tie rule, negators from config, rate terms) with a test per clause, and can 09, 10 and 14 report every stance result in both versions? The spec is committed before any code.
- **Config hash:** `f7c8dafb56f9` at the spec commit (config unchanged).
- **Data read:** no corpus text and no rate data. The lexicon has no terms and is not frozen.

## Part 1: the spec (committed before any code)

### Two points settled with the user before writing it

1. **Negation positions:** S7's instrument clause is kept, as the second amendment (B2) recorded. A negator within the window before the instrument, its direction word, or a one-way term voids the hit. This step's instruction named only the direction word and the one-way term; asked, the user chose to keep B2.
2. **The version excluding rate terms rescores without them.** The document is scored again with the rate_term entries removed from the lexicon, so a direction word they would have taken is free for other instruments. In "raised the policy rate and the CRR", the all-terms version gives the hit to the policy rate, and the excluding version gives it to the CRR. The alternative was to drop the rate-term hits from the all-terms scoring, which would leave that sentence with no hit.

### Changes to `data/stance_lexicon/hawkish_dovish.yaml`

- **Entry schema:**
  - the negator role is removed, because negators and hold words now come from config;
  - a new optional field, `rate_term`, must match `stance.rate_terms` in config.
- **S3:** negators and hold words are matched on their own, on every token. They never score, are never consumed, and may not also be an entry's form.
- **S5:**
  - an occurrence held by a hold word pairs with nothing;
  - tie rule: when an up and a down word are equally near and no hold word is as near, the word before the instrument wins, as the existing order (earlier direction word first) gives;
  - the hit is flagged as a tie for the audit;
  - this replaces the cancel rule.
- **S7:**
  - negators are `stance.negators` and the window is `stance.negation_window`;
  - the three positions are kept;
  - the `negation_tokens: 3` key stays, with a comment, until the code change removes it. Removing it in the spec commit would fail `tests/test_stance.py` and every script that loads the lexicon.
- **S9:**
  - every per-document figure is given in both versions, the excluding one with the suffix `_excluding_rate_terms`;
  - `prose_segments` and the digest are given once, since they do not depend on the terms;
  - the digest now covers this file and the scoring settings read from config, so a config change after the freeze cannot pass for the frozen lexicon (G3);
  - per hit, a tie flag.
- **S11 (new), hold words:**
  - the occurrence is compared with its nearest unused direction word, at the moment it would pair;
  - a hold word that is as near or nearer holds it, and the direction word stays available;
  - a hold word is never consumed and needs no R2 source.
- **S12 (new), rate terms:** the two versions (`stance.versions`), with excluding meaning scored again without the rate_term entries.
- **G1:** the cancel test is replaced by the step's tests, plus a hold-word test, a tie-flag test, a negator before the instrument, and a shared direction word going to the other instrument without the rate term.
- **G3:** it now speaks of the digest, which includes the config settings.

The suite passes against the amended file (374), since the engine still reads `negation_tokens`.

### A choice made in the spec, not in the instruction

**When the hold-word comparison happens.** S11 compares a hold word with the direction word the occurrence would actually pair with: its nearest unused one at that point of the nearest-first pairing, not its nearest one before any pairing. The two readings differ only when another instrument has already taken the nearer direction word. The chosen reading holds the instrument whenever its hold word is at least as near as anything it could still take, which is the purpose of decision 2.

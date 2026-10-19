# Final R6 check and the lexicon freeze

- **Date:** 2026-10-19, all times +0545:
  - row 19 judged n at about 13:10, and 07c ran at 13:10:10;
  - the twelfth amendment of the decision log was recorded at 13:10;
  - 07 ran at 13:10:58 and 07b at 13:11:12;
  - the new row was marked y, and 07c ran at 13:11:45;
  - the lexicon was frozen, and 07, 07b and 07c were rerun on it at 13:14:18.
- **Question:** after the user's judgement of row 19 and the remedies of the twelfth amendment (L1 to L3), does every term, direction word and hold word pass R6 or have no development rows? If so, freeze the lexicon (L5).
- **Config hash:** `b7b442d37fe6`. It was `c2e86c509b58` before the frozen digest was recorded.
- **Lexicon digest (frozen):** `40b1dd07b762`.
  - Full sha256: `40b1dd07b76286a3a0114095842fcf68ec4e7d23a94545dacd071d2c9ced95fb`.
  - This is `nrbnlp.stance.lexicon_digest`: the lexicon file together with the scoring settings S9 lists (stance.hold_words, hold_word_blocked, tie_rule, negators, negation_window, rate_terms and other_central_banks).
  - Earlier digests: `e7f86205ee7b` after the eleventh amendment, and `71a9b5398125` after the twelfth, before `frozen: true`.
- **Command:**
  - `uv run python scripts/07c_r6_purity.py` (after row 19's n)
  - `uv run python scripts/07_derive_lexicon.py`
  - `uv run python scripts/07b_audit.py`
  - `uv run python scripts/07c_r6_purity.py`
  - after the freeze, the same three again, then `git tag lexicon-v1-frozen && git push origin lexicon-v1-frozen`

## Result

### Row 19 and what it gave

- **Row 19, the user's judgement:** n (cash reserve ratio paired to "increase"). "'increase' refers to liquidity; the CRR itself is reduced."
- **07c then:** cash reserve ratio 0.667 (n 3), "increase" 0.500 (n 2) and easing 0.500 (n 2), all below 0.9.
- **The remedies (twelfth amendment):**
  - L2: increase, increasing and reduce are blocked when directly followed by "liquidity", in all their forms. Only "increase liquidity" occurs in lexicon_dev body prose, once, in row 19's sentence.
  - L3: easing is dropped.

### The rerun

- **07b:** 36 rows kept with their judgements, 3 rows no longer exist, and 1 row is new.
  - **Gone:** old rows 8 and 9 (easing, dropped) and old row 19 (the CRR with "increase", whose direction word is now blocked).
  - **New:** row 17, the same sentence (doc mp_2070_71, segment 194), with the CRR paired to "reduced" and stance dovish. It is the only new or changed row. Every cell of the 36 kept rows is unchanged.
  - **Row 17 marked y,** as the user instructed in advance: "the CRR is reduced" (L5).
- **07c:** below min_purity: none.
- **Rerun on the frozen file:** 07 reports that R1 reproduces the withheld_by_r1 block. 07b keeps the judged worksheet as it is (same rows), and 07c gives the same `reports/r6_purity.csv`, byte for byte.

### Final purity: `reports/r6_purity.csv`

n is the number of judged rows (37 worksheet rows in all; none pending), against R6's min_purity of 0.9.

**Terms:**

| term | role | polarity | n | y | purity | status |
|---|---|---|---|---|---|---|
| bank rate | two_way | direct | 1 | 1 | 1.000 | pass |
| cash reserve ratio | two_way | direct | 3 | 3 | 1.000 | pass |
| policy rate | two_way | direct | 0 | 0 | | no rows (K5: no development evidence) |
| refinance rate | two_way | direct | 5 | 5 | 1.000 | pass |
| statutory liquidity requirement | two_way | direct | 1 | 1 | 1.000 | pass |
| deposit collection | one_way | hawkish | 2 | 2 | 1.000 | pass |
| nrb bonds | one_way | hawkish | 1 | 1 | 1.000 | pass |
| outright purchase | one_way | dovish | 1 | 1 | 1.000 | pass |
| outright sale | one_way | hawkish | 7 | 7 | 1.000 | pass |
| repo | one_way | dovish | 3 | 3 | 1.000 | pass |
| reverse repo | one_way | hawkish | 5 | 5 | 1.000 | pass |
| standing liquidity facility | one_way | dovish | 7 | 7 | 1.000 | pass |
| tightening | one_way | hawkish | 1 | 1 | 1.000 | pass |

**Direction words:**

| direction word | polarity | n | y | purity | status |
|---|---|---|---|---|---|
| increase | up | 1 | 1 | 1.000 | pass |
| increasing | up | 2 | 2 | 1.000 | pass |
| decrease | down | 1 | 1 | 1.000 | pass |
| reduce | down | 6 | 6 | 1.000 | pass |
| expand, high, raise, rise, rising, upward | up | 0 | 0 | | no rows |
| decelerate, decline, decreasing, drop, fall, low, slow | down | 0 | 0 | | no rows |

**Hold words:** unchanged, maintained, kept, retained, remain, remains and remained: n 0, no rows.

**Summary:**

- **Terms:** 12 of 13 pass; policy rate has no rows.
- **Direction words:** 4 of 17 pass; 13 have no rows.
- **Hold words:** none of the 7 has a row.
- **Nothing is below 0.9.**

### The frozen lexicon

- **30 entries:**
  - 5 two_way, all direct: bank rate and policy rate (both rate terms), cash reserve ratio, refinance rate, statutory liquidity requirement;
  - 8 one_way: deposit collection, nrb bonds, outright sale and reverse repo (hawkish); outright purchase, repo and standing liquidity facility (dovish), each anchored to "Rs"; and tightening (hawkish);
  - 17 direction words: 8 up and 9 down.
- **Scoring settings in the digest:**
  - 7 hold words, with "maintained" blocked in "to be maintained" and "maintained by";
  - the tie rule `preceding`;
  - 7 negators, within 3 tokens;
  - 2 rate terms;
  - 13 names of other central banks.
- **The freeze:**
  - `frozen: true` in `data/stance_lexicon/hawkish_dovish.yaml`;
  - the digest recorded as `stance.frozen_lexicon_sha256` in `config/config.yaml`, and here;
  - a new test fails if the lexicon file or its scoring settings no longer give that digest.
- **Tests:** 485 pass, and ruff is clean.
- **The tag:** `lexicon-v1-frozen` is on the commit that adds this log, and is pushed to origin.

## Decision

The lexicon is frozen as `40b1dd07b762`. Held-out documents may now be scored, once, with this lexicon (G3); none has been scored in this step.

## Caveats

- **In-sample purities.** Every remedy was chosen from the development judgements that the final purities are computed on, so the purities of 1.000 mostly record that the rows judged n were removed. They are not an independent check of the frozen lexicon.
- **Small n.** Every purity rests on 1 to 7 rows.
- **No development evidence** for policy rate, 13 of 17 direction words, and all 7 hold words. They are in the frozen lexicon, but R6 says nothing about them.
- **Coverage on development prose** is narrow: 37 scored hits in the body prose of the 7 lexicon_dev statements read.
- **The entries' audit fields** hold their R1 counts only, plus policy rate's flag. The entry schema says audit holds the R6 purity too; the purities are in this log and in `reports/r6_purity.csv`, not in the frozen file.
- **After the freeze,** any change to the lexicon file or to a setting in its digest changes the digest. The digest test fails, and G3 refuses to replace held-out scores made with the frozen one.

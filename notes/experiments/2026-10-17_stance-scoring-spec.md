# Stance scoring spec, fixed before engine code

- **Date:** 2026-10-17, committed at 15:53:06 +0545 as `0816c62`
- **Question:** What does a lexicon entry hold, how are documents scored, and what must the engine refuse? All of this is fixed in writing before step 3.3 writes any engine code and before any document is scored.
- **Config hash:** `b279749c7768` (unchanged). No corpus document, development occurrence or rate data was read.

## Command

No script. The `entry`, `scoring` and `safeguards` sections and a `frozen: false` key were added to `data/stance_lexicon/hawkish_dovish.yaml`, between the rules and the empty term list. The user asked for this write-up (items 2 to 4 of the pre-3.3 suggestions) and said not to start step 3.3 until told.

## Result

### Entry schema (item 2)

| field | content |
|---|---|
| term | canonical name, as in candidates.yaml |
| forms | every matching surface form, listed explicitly; acronyms, full names and inflections are separate forms; no stemming; R1 counts all forms together |
| role | `two_way` (scores only through R4; R3 requires raising always means tightening), `one_way` (R5), `direction` (up or down word for R4, never scores alone), `negator` (voids a hit, never scores) |
| polarity | hawkish or dovish for one_way; up or down for direction; none otherwise |
| class | the candidates.yaml class, for reference |
| anchors | optional R6 remedy: one anchor form must occur within window_tokens (12), either side, same segment |
| blocked | optional R6 remedy: multiword forms inside which the term never counts |
| sources | candidates.yaml source keys supporting the term under R2 |
| audit | R1 count, R6 purity, any remedy; written in step 3.4 |

### Scoring clauses (item 3)

| id | name | rule |
|---|---|---|
| S1 | input | prose segments only; debris never scored |
| S2 | tokens and distance | tokens from `nrbnlp.lm_scoring.words` (letters, case ignored, inner apostrophe kept, hyphen splits); numbers and punctuation are not tokens; distance = start of later match minus end of earlier, adjacent = 1; "within n" = at most n |
| S3 | matching | exact token runs; all roles matched at once, left to right; longest overlap wins, then earlier start; a token belongs to one match ("reverse repo" never counts as "repo") |
| S4 | blocked and anchors | blocked forms matched first and suppress the term inside them; anchored terms need an anchor within 12 tokens in the same segment |
| S5 | two-way (R3, R4) | needs a direction word within 12 tokens, either side, same segment; nearest wins; up = hawkish, down = dovish; equidistant up and down cancel; one direction word may serve several occurrences |
| S6 | one-way (R5) | scores alone with its polarity; injecting liquidity = dovish, absorbing = hawkish; nearby direction words ignored |
| S7 | negation | a negator ending within 3 tokens before the term (or before the direction word of a two-way hit) voids the hit; voided hits counted separately; voids, never flips |
| S8 | intensity | a segment is hawkish with at least one hawkish hit, dovish with at least one dovish hit, possibly both; intensity = 100 x such segments / prose segments; hawkish and dovish computed and reported separately |
| S9 | output | per document: doc_id, prose_segments, hawkish and dovish segments, intensities, hits, negated hits, lexicon sha256; per hit: doc_id, seg_id, term, form, role, polarity, direction word and distance, voided |
| S10 | past actions | all prose scored, including reviews of past measures; a known limitation, not corrected |

### Safeguards (item 4)

| id | name | rule |
|---|---|---|
| G1 | synthetic development | engine built against synthetic sentences only, with a unit test per clause (R4 at 12 scores, 13 does not; nearest wins; cancel; no cross-segment direction; direction alone never scores; one-way alone scores; negator at 3 voids, at 4 does not; longest match; unlisted inflection misses; anchors; blocked forms; debris; segment counted once per polarity) |
| G2 | development documents only | no corpus scoring before step 3.4; step 3.4 scores only lexicon_dev documents and calls `guard_lexicon_inputs` first |
| G3 | freeze | lexicon_test documents refused unless `frozen: true`; held-out output records the lexicon sha256 and is logged; held-out scores from a different lexicon are never replaced |

## Decision

The spec is committed (`0816c62`) before any engine code or scoring, in the same way as the rules (`904ad60`, `8e867fe`). Step 3.3 waits for the user's go-ahead.

## Choices made in writing the spec (the user can still change them; nothing has been scored)

1. **Numbers are not tokens** (S2), because the spec reuses the LM tokenizer as proposed. In number-heavy sentences ("raised the CRR by 1 percentage point to 6 percent") the 12-token window therefore spans more text than a tokenizer that counts numbers would.
2. **Anchors use the R4 window** (12 tokens, same segment) rather than the whole segment. This favours precision, and no new parameter is needed.
3. **negation_tokens = 3** (S7) is a new parameter. It lives in the lexicon file next to the rules, as R4's window does, not in `config/config.yaml`; config will point to the lexicon file when the engine is written.
4. **The negator list is whatever the lexicon lists with role `negator`.** The only sourced candidates are Shah's panel C (weren't, were not, wasn't, was not, did not, didn't, do not, don't, will not, won't). "not", "no", "never" and "has not" are not in it, so "has not been raised" is not voided unless a source for such forms is added.
5. **Shared direction words** (S5): "raised the CRR and the SLR" gives two hits. Under S8 this makes no difference to intensity, which counts segments.
6. **Equidistant up and down words cancel** (S5) rather than defaulting to one side.

## Still open before step 3.3

The current, complete list is `2026-10-17_open-before-step-3.3.md`. The items below are kept as they were written.

- **Item 1 from the suggestions:**
  - Unsorted instruments: resolved. The user dropped credit ceilings (`7b5742a`), open market operations and the interest rate corridor (`8788a2a`).
  - The policy rate's source is weak. "fund rate" was dropped by the user (`a341177`).
  - The rules' `how` lines were confirmed by the user (`a341177`).
- **Reverse-direction terms: resolved in `7b5742a`.** R3 now admits reverse two-way instruments, the schema gives two_way terms a direct or reverse polarity, and S5 scores reverse terms the other way round. Details in `2026-10-17_r3-amendment.md`.
- **Condition nouns.** R1 to R6 do not say how condition nouns such as inflation and growth (Apel and Blix Grimaldi's "higher inflation" pairs) score. As two_way terms they would need R3, which speaks of instruments. This needs a decision before any such noun is entered.
- **Item 5:** the denominator. Prose segments include headings, front matter and month-name table rows. That has to be fixed or accepted before stance results exist.
- The LM questions ("May" as a month, words LM has dropped) block H2, not step 3.3.

## Caveats

- S10 accepts that reviews of past actions are scored together with new measures. This weakens the link to the level of the current stance (H1), and the methods chapter should say so.
- S8 counts segments, so a long sentence with several hawkish hits counts the same as a short one with one hit. Hit counts are kept in the output (S9) for a sensitivity check.

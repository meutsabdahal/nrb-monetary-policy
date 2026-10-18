# Open items before step 3.3 (stance scoring engine)

- **Date:** 2026-10-17, after commit `a341177` (16:00:21 +0545)
- **Question:** What is still unresolved before step 3.3 and the steps after it, and what does each item block?
- **Config hash:** `b279749c7768` (unchanged).

## Command

None. This note gathers the items left open in `2026-10-17_lm-scores.md`, `2026-10-17_stance-rules-and-candidates.md`, `2026-10-17_stance-scoring-spec.md` and `2026-10-17_r3-amendment.md` into one list. On the user's instruction, open items are logged instead of being dropped. The policy rate in particular stays a candidate.

## Result

| # | item | blocks | status |
|---|---|---|---|
| 1 | Policy rate has a weak source | entering it in the lexicon (R2) | open; kept as a two-way direct candidate |
| 2 | Condition nouns have no scoring rule | entering any condition noun; what the lexicon measures | open |
| 3 | Prose denominator includes headings and table rows | any stance result (S8); also the LM proportions | open |
| 4 | Development pool has 7 of 8 documents | R1 counts and the R6 audit (step 3.4) | open |
| 5 | Negators cover only Shah's panel C | negation (S7) | open |
| 6 | No source for some up and down words | the refinancing facility's coverage | open |
| 7 | No reason recorded for four drops | the methods chapter | open |
| 8 | LM: "May" as a month, dropped words, WILL | using LM scores for H2 | open |
| 9 | Registry policy facts are blank | H1 | open |

### 1. Policy rate has a weak source

None of the three NRB framework documents names a policy rate as an instrument NRB was using:

- Part III p. 424 (N. B. Thapa, 2005) says the penal SLF rate "is likely to be the monetary policy rate" if the bank rate is abolished.
- Thapa (2015) slide 18 lists "the policy rate/corridor/floor/ceiling approach" as a topic for discussion.
- WP 49 p. 3 mentions policy rates only for central banks in general.

The term stays in `candidates.yaml` as a two-way direct candidate (`7c49ef7`), with both of its current sources. It can be closed in two ways: a later NRB framework document that names the policy rate as an instrument in use, which the user supplies or approves fetching, or a decision to keep it with the weak source stated in the methods chapter.

### 2. Condition nouns have no scoring rule

R3 and R4 speak of instruments. The rules do not say how a condition scores, such as Apel and Blix Grimaldi's "higher inflation" (hawkish) or "lower growth" (dovish).

The candidates affected include inflation, price, wage, oil price, cyclical position, growth, development, recovery, cost (Apel and Blix Grimaldi); inflation expectation, economic activity, interest rate, productivity, deficit, demand, exchange rate, monetary policy (Shah Table 1); and price stability, sustained growth and inflationary pressure.

There are two ways to close it:

- Amend R3 and R4 so that a condition can be a two-way term with direct or reverse polarity, which is the Apel and Blix Grimaldi approach.
- Keep conditions out, so that stance is measured only from instruments and directional words.

The choice decides whether the lexicon measures policy actions or descriptions of economic conditions. That bears on H1, so it needs the user's (and possibly the supervisor's) decision before any such noun is entered.

### 3. Prose denominator includes headings and table rows

Segmentation counts headings, front matter and table rows of 5 or more words as prose (`2026-10-16_segmentation-fixes.md`), including month-name rows ("January February March April May June July"). S8 divides by prose segments, so these rows enter every stance intensity. They also add words to the LM denominators and produce most of the "May" problem in item 8.

There are two ways to close it:

- Fix segmentation. The baseline check would then fail, and only the user can accept a new baseline.
- Accept the issue and document it.

Either way it must be decided before any stance result exists. A fix made afterwards would be a change made after seeing results.

### 4. Development pool has 7 of 8 documents

lexicon_dev lists 8 statements, but mp_2066_67 has no PDF and is not segmented (`2026-10-16_segmentation-baseline.md`). mp_2068_69, a held-out lexicon_test statement, is missing for the same reason.

R1 ("at least twice across the pooled development documents") and the R6 audit will therefore run on 7 documents unless the two PDFs are found. The split itself is fixed and must not be redrawn (AGENTS.md section 6). Closing this means either obtaining the two statements or accepting a 7-document pool and stating it.

### 5. Negators cover only Shah's panel C

The only sourced negators are weren't, were not, wasn't, was not, did not, didn't, do not, don't, will not and won't. "not", "no", "never" and "has not" are not among them, so under S7 "has not been raised" is not voided. Closing this means either a source for further negators or accepting the gap as a stated limitation.

### 6. No source for some up and down words

The refinancing facility (two-way reverse, `7b5742a`) scores only with listed up and down words. The sourced candidates are "expand", "increase", "raise" and "rise" (Shah B2) and "reduce", "cut" and "decrease" (Shah A2). "extend" and "withdraw" have no source. This is a minor coverage limit, closed by a source or by accepting it.

### 7. No reason recorded for four drops

The user dropped credit ceilings (`7b5742a`), open market operations and the interest rate corridor (`8788a2a`), and fund rate (`a341177`).

- **Fund rate:** it was dropped after it was flagged as having no NRB framework source under R2.
- **The other three:** no reason is recorded. Amended R3 would technically admit credit ceilings as a reverse instrument.

The methods chapter needs the user's reasons.

### 8. LM scores: three validity issues (from `2026-10-17_lm-scores.md`)

- **"May" as a month:** 110 of the 145 MAY hits are the month. That is about half of all weak-modal hits and 14% of uncertainty hits.
- **Dropped words still count:** words LM marks as dropped (`-2020`) count under the non-zero rule the user specified. EFFECTIVE alone is 12.1% of Positive hits.
- **WILL:** it is 98.9% of strong-modal hits, so modal confidence mostly measures announcements.

Changing any of these is a change to how LM terms are matched and needs the user's decision. This does not block step 3.3, but it blocks using the LM scores for H2.

### 9. Registry policy facts are blank

`policy_rate`, `rate_type` and every other policy fact are blank in all 17 registry rows. They are entered by hand from NRB sources (registry README) and are needed for H1. They are never read by lexicon derivation. This does not block step 3.3.

### Status at the start of step 3.4 (`2026-10-17_lexicon-derivation.md`)

- **Items 3 and 4:** accepted by the user as stated limitations before R1. R1 runs on the current segmentation and on 7 lexicon_dev documents.
- **Forms for R1** (from the candidates log, open item 4; left out of this list by mistake): drafted by rule without reading corpus text, and awaiting the user's review before R1.

### Added after the engine was written (`2026-10-17_stance-engine.md`)

| # | item | blocks | status |
|---|---|---|---|
| 10 | No hold words | correct scores for unchanged instruments | open |
| 11 | Equidistant up and down words cancel | sentences that move two instruments in opposite directions | open |

**10. No hold words.** "The CRR was kept unchanged though other rates were raised" scores the CRR hawkish, because "raised" is within 12 tokens and the spec has no way to mark an instrument as held. There are two ways to close it:

- Add a hold role ("unchanged", "maintained", "kept") that stops an instrument from pairing. This needs a source and a spec amendment before step 3.4.
- Accept it as a limitation.

**11. Equidistant up and down words cancel (S5).** "The NRB raised the CRR and cut the SLR" scores only the SLR (dovish). The CRR sits 2 tokens from both "raised" and "cut", so it cancels. There are two ways to close it:

- Amend S5's tie rule, for example to prefer the direction word before the instrument. That would itself be a choice to justify.
- Accept it as a limitation.

Both are consequences of the spec, not engine bugs. A spec change before step 3.4 comes before any result.

## Decision

Nothing was dropped or changed. Items 1 to 3 should be settled before step 3.3 starts; item 2 at the latest before any condition noun is entered in step 3.4. Item 4 should be settled before step 3.4. Items 5 to 7 can be closed by stating them as limitations. Items 8 and 9 block H2 and H1 respectively, not step 3.3. Step 3.3 waits for the user's go-ahead.

## Caveats

- This list covers what is known on 2026-10-17. Running R1 and the R6 audit in step 3.4 will raise term-level questions that cannot be foreseen here.

### Added with the stance-against-rate script (`2026-10-18_stance-oos.md`)

`scripts/09_stance_oos.py` exists and refuses to run until two things are done:

- the lexicon has terms and is frozen (step 3.4, waiting on items 2, 10 and 11);
- item 9 is closed for every segmented document: policy_rate a number and rate_type `bank_rate` or `repo_rate`.

Its first real run is the one scoring of the held-out documents.

### Added with the sensitivity script (`2026-10-18_sensitivity.md`)

- **Roles for withheld terms.** The add-back variant needs a role and polarity for each withheld_by_r1 term, set at the roles step before the freeze. `07_derive_lexicon.py` rewrites the withheld block with term and count only, so it must not be rerun after such roles are written, or it must be changed to keep them.
- **Held-out variants.** `sensitivity.allow_held_out_variants` stays false until the user allows variant lexicons to score lexicon_test documents (an exception to AGENTS.md section 6).

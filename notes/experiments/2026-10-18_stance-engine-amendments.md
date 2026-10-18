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

## Part 2: the engine and the scripts

- **Config hash:** `f7c8dafb56f9`, unchanged. The config edits are comments only: the stance keys are now read by the engine.
- **Lexicon digest** of the committed file with the config settings: `76d573d27e36`.

### Engine (`src/nrbnlp/stance.py`)

- **Settings from config.** `load_lexicon(path, settings)` and `lexicon_from_values(values, settings, digest)` take config's stance section. The engine reads `hold_words`, `tie_rule`, `negators`, `negation_window` and `rate_terms`, and `negation_tokens` is gone from the lexicon file (S7).
- **Checks at load:** the engine refuses:
  - an unknown `tie_rule` (only `preceding` is implemented);
  - a `rate_term` flag that is not true or false, or that disagrees with `stance.rate_terms`;
  - a hold word or negator that has no tokens or is also an entry's form;
  - the removed `negator` role.
- **Digest:** the sha256 of the lexicon file plus the canonical JSON of those five settings (S9, G3). Changing a negator or a hold word therefore changes the digest, and `guard_replacement` refuses to replace held-out scores made under the old settings.
- **Hold words (S11):**
  - In the nearest-first pairing, when an occurrence's first available option is no nearer than its nearest hold word, the occurrence is resolved without a pair.
  - It consumes nothing, so the direction word stays free.
  - Hold words are matched on all tokens and never consumed.
- **Ties (S5):** the cancel branch is removed. The option order (distance, occurrence start, direction word start) already gives the earlier word. A pair is flagged `tie` when an unused direction word of the other polarity is equally near.
- **Negation (S7):**
  - negators come from config, matched on all tokens;
  - a hit is voided by a negator ending within the window before the instrument, its direction word, or a one-way term.
- **Rate terms (S12):**
  - `without_rate_terms` drops the rate_term entries;
  - `document_scores` scores each prose segment with both lexicons, reusing the hits when there is no rate term;
  - every figure is returned twice, the excluding one named by `versioned` (suffix `_excluding_rate_terms`);
  - `prose_segments` and the digest are returned once.

### Scripts and modules

- **Measures:** `nrbnlp.stance_oos.MEASURES` now holds six measures, the three in each version; `SECONDARY` holds net stance in both.
- **09:**
  - the scores file has both versions' columns;
  - `reports/stance_oos.csv` has a `version` column and both versions' measures;
  - the summary covers both and says how the excluding version is made.
- **10:**
  - the associations and direction means have a `version` column;
  - one figure per version: the configured `h1.figure`, and the same name with `_excluding_rate_terms`;
  - the figure titles name the version, and the summary lists both figures.
- **14:**
  - the rescoring check covers both versions' hit counts;
  - the table's rows carry `version`;
  - the summary has one table per version;
  - `add_back_variant` now takes the settings.
- **07b, 12, 13 and 15** pass the settings to `load_lexicon`. Their outputs are otherwise unchanged (see "Still open").
- **Audit:** occurrence rows have a `tie` column, and the term summary counts `ties` per term (decision 3).

### Tests

**396 passed (was 374).** Ruff check and format are clean.

- **`test_stance.py` (31 to 52):**
  - The step's four cases: "the CRR was kept unchanged though other rates were raised" scores nothing; "raised the CRR and cut the SLR" gives one hawkish and one dovish hit; "the policy rate has not been raised" scores nothing (voided, counted as negated); a rate_term hit counts in the all-terms figures only.
  - Hold words: a hold word as near as the direction word holds the instrument; a hold word farther does not; a held instrument leaves its direction word to another; one hold word holds two instruments.
  - Ties: the word before wins in both orders and is flagged.
  - Negators from config: "cannot", "never", and a negator before the instrument; changing the negator list and window changes the result.
  - Rate terms: without them, a shared direction word goes to the other instrument; every figure comes in both versions; rate_term flags must match config.
  - Load checks: invalid settings are refused; the digest covers the settings; config's `versions` and `tie_rule` match the engine; the committed lexicon loads with window 12 and negation 3.
- **`test_lexicon_derivation.py`:** the audit flags and counts a tie.
- **End-to-end script tests:** 09, 10 and 14 now also check that both versions are written and labelled, including the second H1 figure.
- **Fixtures updated:**
  - the toy lexicon has no negator entry and has "policy rate" as a rate term;
  - test projects take the scoring settings from `config/config.yaml`;
  - the stale `S7 negation_tokens` lines are removed;
  - the sensitivity add-back fixture uses a direction word instead of the removed negator role;
  - the translation test's own `SETTINGS` (for IndicTrans2) no longer shadows the stance settings.

### Runs

No corpus text or rate data was read. With the real config and lexicon, 07b, 09, 10, 14 and 15 load the lexicon and refuse as before:

- 07b: no terms;
- 09: no terms;
- 10 and 14: not final;
- 15: inputs missing.

All five exit 1, before any document or registry is read. 12 (held back by decision 9) and 13 (it reads the Nepali PDFs) were not run.

## Decision

- **Committed:** the spec (`2c4589e`), then the engine, the scripts and this log.
- **Lexicon:** still has no terms and is not frozen.

## Still open

- **12, 13 and 15 report the all-terms version only.**
  - 12 compares FinBERT with all-terms net stance.
  - 13 is dropped from the thesis.
  - 15's tables pass both versions' rows through, but its H1 figure is the all-terms one.
  - 15's robustness figure would now have twice the columns, up to 36; 18 already needed a wider layout.

  Decision 6 says every stance result is reported in both versions, so 12 and 15 are left to do.
- **`sensitivity.variants` is still not wired.** 14 still builds the add-back variant when the withheld terms have roles. They have none, so it is reported as not built. Decision 11 dropped it.
- **The audit does not say why an occurrence did not fire.** A held instrument appears as an occurrence that did not fire, with no reason given. A hold word in another sense ("inflation kept rising") also holds a nearby instrument. A `held` flag in the audit rows would let the R6 audit see this.

## Follow-up, 2026-10-18 (16:20 +0545)

- **Config hash:** `f7c8dafb56f9`, unchanged (only the comment on `sensitivity.variants` changed).
- **Lexicon:** the file is unchanged, so its digest is still `76d573d27e36`.
- **Data read:** no corpus text and no rate data.

### Additions beyond the step 8.3 instruction (recorded on the user's request)

1. **The lexicon digest now covers the scoring settings in config** (S9, G3; spec commit `2c4589e`).
   - **Before:** the digest was the sha256 of the lexicon file alone.
   - **Now:** it also covers `stance.hold_words`, `tie_rule`, `negators`, `negation_window` and `rate_terms`.
   - **Reason:** this step moved hold words, negators and the negation window out of the lexicon file into config.
     - Without them in the digest, a change to those settings after the freeze would leave the digest as it was.
     - `guard_replacement` (G3) refuses to replace held-out scores only when the digest differs. It could then not tell scores made under the old settings from new ones, and held-out statements could be scored again under different rules without the guard noticing.
     - With the settings in the digest, any change to them counts as a different lexicon, and the frozen digest protects them too.
2. **The negator role was removed from the entry schema,** since negators now come only from config (decision 4). This keeps one source for them.
3. **The audit counts ties per term** (`ties`), which decision 3 asked for but the step's instruction did not list.

### Changes

- **12, agreement:**
  - FinBERT's score is compared with net stance in both versions: `finbert_score_vs_net_stance` and `finbert_score_vs_net_stance_excluding_rate_terms`, beside FinBERT's neutral share against LM uncertainty.
  - Every row of the correlations, documents and sentences files carries `version`, empty for the LM comparison. The summary names each stance comparison's version.
  - Sentence-level hits for the excluding version are scored without the rate_term entries, so each document value is still recomputed from its sentences.
- **15, thesis outputs:**
  - **H1 figure:** one per version, the configured stem for all terms and the stem with `_excluding_rate_terms`.
  - **Robustness figure:** one per version, in the one-version layout. `robustness_table` takes a version and names measures without their suffix, so both versions share the columns. The variants shown are the frozen lexicon, the windows and the drops 14 ranks over both versions.
  - **Stance tables:** every one carries `version` (stance_oos, h1_primary, h1_exploratory, h1_direction_means, agreement). The robustness table stacks both versions, labelled.
- **14, sensitivity:**
  - it builds exactly the variants `sensitivity.variants` lists (`window`, `drop_one`), through `build_variants`;
  - it refuses an unknown name before reading anything;
  - the add-back variant is removed (decision 11): `add_back_variant`, its tests, its rows and its summary line.
- **Engine:** `segment_holds` returns each held occurrence as a `Hold`. A `Hold` gives the term, its start, the hold word and its distance, and the direction word the occurrence would have taken, with that word's distance. When two hold words are equally near, the earlier one is named.
- **07b, audit:**
  - the occurrence rows gain `monetary`, `held_by` and `hold_correct`, in that order before `sentence`;
  - the term summary gains `held`;
  - the script prints the number held by each hold word.

  How holds are judged is recorded in the decision log's third amendment, before the audit runs.
- **README** figure rows and the config comment are updated.

### Tests

**398 passed (was 396).** Ruff check and format are clean.

- **Added:**
  - the audit lists a held occurrence with its hold word, empty judgements in the right column order, and a `held` count;
  - `segment_holds` names the hold word and the direction word left free;
  - only the configured variants are built, and an unknown name is refused, both in the module and by the script;
  - the script builds only the variants config lists.
- **Extended:**
  - agreement: both stance comparisons are labelled in one report. A policy rate sentence in mp_d gives net stance -1/3 with all terms and -1 without.
  - thesis outputs: both H1 figures and both robustness figures exist, and every stance table and the agreement table carry both versions.
  - robustness: the excluding table has the same columns and rows as the all-terms one.
  - `unversioned` inverts `versioned`.
- **Removed:** the two add-back tests, and the add-back script test (replaced by the two variant tests).

### Runs

With the real config, 07b, 09, 10, 14 and 15 load the lexicon and refuse as before (exit 1), before reading any document or registry. 12 (decision 9) and 13 were not run.

### Still open after the follow-up

- **Hold-word remedy (third amendment, C1):** no blocked collocations for hold words yet, and no decision for a hold word below 0.9 after its remedies.
- **Config keys still not read by any code:**
  - `scoring_scope` (step 8.4);
  - `lm.positive_years_only` and `lm.exclude_may_month` (step 8.5);
  - `h2.modal_confidence`. 11 still computes Cohen's d for modal confidence, although decision 8 makes it descriptive only.

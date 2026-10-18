# Lexicon derivation (step 3.4): code, forms, R1 and the audit

- **Date:** 2026-10-17, from 16:15 +0545
- **Question:** Which candidates pass R1 (at least 2 occurrences across the pooled lexicon_dev prose)? Then, in the audit, how does each lexicon term behave on the development documents, as the basis for R6?
- **Config hash:** `16434e5f69ff` at the R1 run. The `stance` section gained the `candidates`, `r1_report`, `occurrences` and `term_summary` paths.

## Decisions before any corpus text was read

The step 3.4 prompt asked for R1 and the audit, but three things were missing. The user decided each one:

1. **Forms.** R1 counts each term's listed forms, and no candidate had any. Decision: I draft forms from one rule, without reading corpus text, and the user reviews them before they are committed and R1 runs.
2. **Order.** The audit needs each term's role and polarity to know what fires. Decision:
   - R1 runs once the forms are committed.
   - I then draft roles and polarity for the R1 survivors from the sources' own labels.
   - The user decides condition nouns (open item 2), hold words (item 10) and the tie rule (item 11).
   - These are committed, and only then does the audit run.
3. **Denominator and pool.** Decision: accept both and state them. R1 runs on the current segmentation, where headings and table rows of 5 or more words count as prose (open item 3), and on the 7 available lexicon_dev documents (item 4). Nothing about either changes after R1 has run.

The user also asked that, once the audit exists, I read it, apply R6 term by term, record each decision in this log and commit.

## Code (written and tested before any corpus run)

- **`src/nrbnlp/lexicon_derivation.py`:**
  - `read_dev_prose` calls `guard_lexicon_inputs` with the documents and the segment columns (`doc_id, seg_id, para_id, text, is_prose`) before reading anything. A lexicon_test document, a document outside lexicon_dev or a registry rate column raises first, and rate data is never read.
  - `load_candidates` requires forms for every candidate and refuses a form shared by two candidates.
  - `r1_counts` counts each candidate's forms across the pooled prose, resolving overlaps between candidates as S3 does (longest first, then earliest), so "repo" inside "reverse repo" counts only for "reverse repo".
  - `r1_status` gives each candidate passed, withheld_by_r1, or why it was already out (dropped or failed R2). Candidates already out keep their counts but are not withheld again.
  - `with_withheld` writes the `withheld_by_r1` block, with counts, into `hawkish_dovish.yaml` just before `terms`, replacing any earlier block; nothing is deleted.
  - `occurrence_rows` and `term_summary` produce the audit tables.
- **`scripts/07_derive_lexicon.py`:** writes R1 for every candidate to `reports/r1_counts.csv` and the withheld_by_r1 block to the lexicon.
- **`scripts/07b_audit.py`:**
  - Writes every occurrence of every lexicon term (two-way, one-way, direction) on the lexicon_dev prose to `reports/stance_occurrences.csv`, fired or not. Each row has doc_id, seg_id, para_id, term, role, form, matched span, fired, stance, voided, direction word, distance, paired instrument, anchor present, blocked, and the sentence.
  - Writes a per-term summary (occurrences, hits, voided, documents, never fired) to `reports/stance_term_summary.csv`.
  - Refuses to run while the lexicon has no terms.
- **Supporting changes:**
  - `lm_scoring.word_spans` gives character offsets, so the audit can show the original text of a match.
  - `stance.resolve_matches` resolves overlaps across several terms' forms.
  - `Hit.direction_start` records where a two-way hit's direction word is.
  - `stance._parameter` was renamed `clause_parameter`, so R1's min_occurrences is read the same way as the R4 and S7 windows.
- **Tests:** `tests/test_lexicon_derivation.py` has 15 tests on temporary files and synthetic text:
  - the guard runs before any read, shown with `read_parquet` patched to fail;
  - only segment columns are read;
  - candidates need forms, and each form belongs to one candidate;
  - R1 counts forms together, ignoring case, across documents, with longest match;
  - the R1 threshold at 2 and 1;
  - candidates already out are not withheld;
  - the withheld block is placed before terms and replaced, not duplicated;
  - audit rows show fired and unfired occurrences, paired direction words, the original text, anchors and blocked forms;
  - the term summary.

  The full suite has 216 tests, all passing; `ruff check` and `ruff format --check` are clean.
- **Section column:** the prompt asked for a "section" column. Segments carry no section labels, so seg_id and para_id locate each occurrence instead, and no section is invented.

## Forms (approved by the user; committed as `cc33d2b`, 16:24:59 +0545, before R1)

The rule is written into the `candidates.yaml` header and applied as an explicit table:

- **Nouns:** singular and plural, on the head word of a phrase.
- **Verbs:** base, -s, past and -ing, with irregulars written out.
- **Apel and Blix Grimaldi's wildcard adjectives** (high, low, strong, weak, fast, slow): comparative and superlative. Slow also takes verb forms, as a Shah direction word.
- **Everything else:** as printed.
- **NRB instruments:** the names and acronyms the framework documents print are added: CRR and "cash reserve requirement" (Part III p. 285), SLR, SLF, OMO/OMOs, "monetary policy rate" (Part III p. 424), "repurchase agreement" and "reverse repurchase agreement" (Part III p. 403), "deposit collection auction" (Thapa slide 4, WP 49 p. 5), "credit limit" (Part III p. 280).
- **Clashes:** a generated form that is itself another candidate stays with that candidate only. For example, "easing" stays with easing, not ease, and "fell" with fell, not fall.

The result is 206 forms for 88 candidates, 80 of them still in play. Every form tokenizes and belongs to exactly one candidate.

**Left out by the rule** (no source prints them; the user may add them before R1):

- "statutory liquidity ratio"
- "lowered", "lowering"
- "hike", "hiked"
- "extend", "withdraw"
- "inflationary" on its own
- compounds of Apel's wildcard nouns, unless they are candidates themselves

The rule also produces some plurals that may never occur ("inflations", "price stabilities"). A form that never occurs adds nothing to a count.

## R1 run

- **Order:** code committed as `a71f86b` and forms as `cc33d2b`, both at 16:24:59 +0545, before the run. The user approved the forms and asked for R1 to run.
- **Run:** started at 16:25:05 +0545.
- **Command:** `uv run python scripts/07_derive_lexicon.py` (exit 0).
- **Input:**
  - 7 lexicon_dev documents read: mp_2067_68, mp_2069_70, mp_2070_71, mp_2071_72, mp_2072_73, mp_2073_74, mp_2075_76.
  - mp_2066_67 left out, since it has no segments (accepted beforehand, open item 4).
  - 4,244 prose segments.
- **R1 min_occurrences:** 2, read from the lexicon file.
- **Outputs:** `reports/r1_counts.csv` (all 88 candidates with occurrences, documents and status) and the `withheld_by_r1` block in `hawkish_dovish.yaml`. The lexicon still loads (window 12, negation 3, not frozen, 0 terms), and all 216 tests pass. The results were committed as `6c56df8` (16:25:55 +0545).

### Result

| status | candidates |
|---|---|
| passed | 62 |
| withheld_by_r1 | 18 |
| dropped earlier (counted, not withheld) | 4 |
| failed R2 earlier (counted, not withheld) | 4 |

**Withheld by R1, with counts:** cut 1, cyclical position 0, didn't 0, don't 0, downward 1, fast 0, fell 0, inflation expectation 0, loosening 0, non-accelerating 0, pause 0, pausing 0, subdue 1, sustained growth 0, wasn't 0, were not 1, weren't 0, won't 0.

**Passed** (occurrences / documents):

- **NRB instruments, all 13 in play:** standing liquidity facility 77/7, cash reserve ratio 61/7, bank rate 47/7, repo 47/7, reverse repo 43/7, refinance rate 34/7, outright sale 32/7, statutory liquidity requirement 25/7, deposit collection 18/4, policy rate 15/7, outright purchase 11/5, nrb bonds 8/3, refinancing facility 4/3.
- **Nouns and conditions:** growth 322/7, development 311/7, monetary policy 285/7, price 182/7, inflation 156/7, interest rate 120/7, demand 70/7, deficit 58/6, exchange rate 23/6, recovery 16/4, economic activity 14/6, inflationary pressure 12/5, cost 11/6, wage 9/2, price stability 9/6, productivity 3/3, oil price 2/2.
- **Direction words and adjectives:** increase 390/7, high 132/7, low 99/7, expand 65/7, reduce 57/7, increasing 55/7, decline 43/7, rise 40/5, improve 38/6, decrease 18/5, weak 14/5, raise 12/4, fall 7/3, slow 7/5, strong 7/4, decelerate 6/2, upward 6/3, anchor 5/3, drop 5/2, ease 4/4, rising 4/4, tighten 4/2, decreasing 3/2, rapid 3/2, stable 3/2.
- **One-way directional words:** easing 4/2, tightening 4/2, accommodative 2/2.
- **Negators:** do not 6/4, will not 6/5, did not 3/2, was not 2/2.

**Counted but already out:** open market operations 91/7, credit ceilings 18/4, interest rate corridor 12/3, fund rate 2/2 (dropped); employment 46/7, job market 1/1, unemployment 1/1, maximum employment 0/0 (failed R2). All 8 were dropped or failed before any count was seen.

### Observations (nothing changed after seeing the counts)

- **"cut" is withheld** (1 occurrence). In these documents the down words that pass are "reduce" (57), "decrease" (18), "decline" (43), "low" (99, which includes the verb "lower") and "drop" (5).
- **"inflation expectation" has 0 occurrences**, while "inflationary pressure" has 12. Any other phrasing of expectations is not a form of this candidate.
- **The high counts of generic words are R6's concern**, not R1's: increase 390, growth 322, development 311, monetary policy 285. R1 only counts occurrences, and many of these will not be monetary-policy uses.
- **"policy rate" has 15 occurrences** in documents from before any NRB policy rate was cited as an instrument (open item 1). The audit will show which sense these are.
- **Contracted negators all have 0 occurrences.** "did not", "do not", "was not" and "will not" pass.

## Audit and R6

Pending R1, the roles, and the user's decisions on items 2, 10 and 11.

## Caveats

- R1 counts include headings and table rows of 5 or more words, and come from 7 of the 8 lexicon_dev documents. Both were accepted by the user before R1.
- "repo" will also match inside "repo rate", a rate rather than an operation. This is a sense question for R6, where a blocked collocation is the remedy; it is noted now so that it is not missed.

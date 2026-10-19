# Step 8.6, part 1: R1 on body-only development prose, and exclusions

- **Date:** 2026-10-19. R1 ran twice: at 09:10:06 +0545 before the exclusions, and at 09:10:49 after them. Both after commit `b9f5d8b`.
- **Question:**
  - Which candidates change their R1 status when R1 counts only the body of the lexicon_dev statements (decision 7), not every prose segment?
  - What remains once the condition nouns (decision 1) and the Shah panel C negators (decision 4) are marked excluded?
- **Config hash:** `d78e4d642f4d`, unchanged; `scoring_scope: body`.
- **Lexicon file:** only its `withheld_by_r1` block changes. `terms` is still empty, and no term was edited.

## The leakage guard

`07_derive_lexicon.py` reads documents only through `unavailable_dev` and `read_dev_prose`, and both call `nrbnlp.splits.guard_lexicon_inputs` before reading anything.

- **Documents:** the 8 lexicon_dev statements. mp_2066_67 is unavailable, so 7 were read: mp_2067_68, mp_2069_70, mp_2070_71, mp_2071_72, mp_2072_73, mp_2073_74, mp_2075_76.
- **Columns read:**
  - from the registry, its status columns only;
  - from the segment files, `SEGMENT_COLUMNS`: doc_id, seg_id, para_id, text, is_prose, and now section_id and section, which `nrbnlp.scope.in_scope` needs to tell the body.
- **Never read:** a lexicon_test document, or a rate column. A test checks that `SEGMENT_COLUMNS` holds no rate column.

## Code

- **`nrbnlp.lexicon_derivation.read_dev_prose`:** takes a scope (body or document) and returns the prose segments in that scope.
- **`07_derive_lexicon.py`:**
  - It counts in `scoring_scope`.
  - A run in a non-primary scope writes `r1_counts_document.csv` and never touches the lexicon file.
  - **Point 5:** the script writes only the `withheld_by_r1` block. It refuses (exit 1, nothing written) if the `terms` list would change. It also refuses if R1 would withhold a term that has an entry, approved or draft: the user decides that.
- **`07b_audit.py`:** still reads every lexicon_dev prose segment (`read_dev_prose(..., "document")`), as instructed. Step 8.7 moves it to the body.
- **`load_candidates`:** a candidate with an `excluded` field is out as `excluded`. R1 still counts it, but never passes or withholds it, as already for dropped and R2-failed candidates.

## Point 1: R1 on the body, against the whole-document run

```
uv run python scripts/07_derive_lexicon.py
```

- **The comparison:** the whole-document counts are the committed `reports/r1_counts.csv` of `6c56df8` (2026-10-17). The candidates' forms have not changed since; `e0da18b` only added a source.
- **What R1 read:** the first body run, before any exclusion, read 2,400 body prose segments. It found 2,496 occurrences of candidate forms, against 3,254 on the whole document.
- **Statuses, whole document:** passed 62, withheld 18, dropped 4, failed R2 4.
- **Statuses, body:** passed 61, withheld 19, dropped 4, failed R2 4.
- **The one term whose status differs:**

  | term | whole document | body |
  |---|---|---|
  | refinancing facility | 4 occurrences in 3 statements, passed | 1 occurrence in 1 statement, withheld |

  It was the only two-way reverse instrument. Decision 5's unsourced direction words (extend, withdraw) were meant to serve it.
- **Near the threshold:** 9 terms pass on the body with 3 occurrences or fewer: accommodative 2, oil price 2, was not 2, decreasing 3, did not 3, do not 3, productivity 3, rapid 3, stable 3. Five of them are excluded below.
- **No term was edited.**

## Points 2 and 7: exclusions in `candidates.yaml`

Each excluded candidate keeps its entry, forms and sources as a record, with an `excluded` field giving the decision.

- **Condition nouns, decision 1 (20):** the candidates listed in open item 2 of `2026-10-17_open-before-step-3.3.md`, the list decision 1 names. The reason recorded: "condition nouns are not lexicon terms; stance means NRB's policy orientation, and in NRB's long review sections these words describe past conditions".

  inflation, price, wage, oil price, cyclical position, growth, development, recovery, cost, inflation expectation, economic activity, interest rate, productivity, deficit, demand, exchange rate, monetary policy, price stability, sustained growth, inflationary pressure.

  "monetary policy" (205 body occurrences) and "interest rate" (87) are among them, and both had passed R1. Decision 1 leaves open whether any other candidate counts as "similar", for the roles step. None of the 40 survivors below is a noun naming an economic condition.
- **Shah et al. (2023) panel C negators, decision 4 (10):** did not, didn't, do not, don't, was not, wasn't, were not, weren't, will not, won't. The reason recorded: "negators come only from config (stance.negators, Loughran and McDonald 2011 plus cannot); the Shah et al. (2023) panel C list is replaced".

Body counts of the excluded candidates (whole document in brackets):

- **The most frequent:** growth 294 (322), monetary policy 205 (285), development 197 (311), inflation 143 (156), price 123 (182), interest rate 87 (120), deficit 57 (58), demand 56 (70).
- **The rest:** exchange rate 21 (23), recovery 14 (16), economic activity 14 (14), inflationary pressure 12 (12), cost 10 (11), wage 9, price stability 9, will not 5 (6), did not 3, do not 3 (6), productivity 3, oil price 2, was not 2, were not 1.
- **Zero occurrences:** cyclical position, inflation expectation, sustained growth, didn't, don't, wasn't, weren't, won't.

## R1 after the exclusions

- **Statuses:** passed 40, withheld 10, excluded 30, dropped 4, failed R2 4.
- **`withheld_by_r1` changes:**
  - "refinancing facility" (1) joins it.
  - Nine candidates leave it because they are now excluded: cyclical position, inflation expectation, sustained growth, didn't, don't, wasn't, were not, weren't, won't. Their counts stay in `reports/r1_counts.csv` with status `excluded`.
- **Withheld (10):** cut 1, downward 1, refinancing facility 1, subdue 1, fast 0, fell 0, loosening 0, non-accelerating 0, pause 0, pausing 0.

**The 40 R1 survivors,** body occurrences (whole document in brackets):

- **Instruments:**
  - bank rate 35 (47), cash reserve ratio 32 (61), policy rate 8 (15), refinance rate 23 (34), statutory liquidity requirement 13 (25);
  - repo 26 (47), reverse repo 20 (43), outright purchase 6 (11), outright sale 14 (32), standing liquidity facility 32 (77), deposit collection 10 (18), nrb bonds 6 (8).
- **Other terms:**
  - accommodative 2, anchor 5, decelerate 6, decline 43, decrease 18, decreasing 3, drop 5, ease 4, easing 4, expand 47 (65), fall 7, high 111 (132), improve 34 (38);
  - increase 316 (390), increasing 45 (55), low 85 (99), raise 12, rapid 3, reduce 45 (57), rise 40, rising 4, slow 7, stable 3, strong 5 (7), tighten 4, tightening 4, upward 6, weak 14.

## Point 6: "repo rate" and "reverse repo rate"

- **Decided (first amendment, A3):** both are blocked collocations of the repo and reverse repo terms. Lexicon entries hold blocked forms (S4), and no entry exists yet, so they are written with the repo and reverse repo entries when the roles are drafted.
- **Counts in lexicon_dev prose** (token runs, ignoring case; no sentence read):

  | form | body | document |
  |---|---|---|
  | repo rate | 7 | 8 |
  | repo rates | 0 | 0 |
  | reverse repo rate | 0 | 0 |
  | reverse repo rates | 0 | 0 |

- **R1 is not affected:** R1 counts candidate forms and applies no blocked collocation, so repo's 26 includes the 7 "repo rate". Repo passes either way.
- **Open:** whether the plurals are blocked too. That is for the user.

## Point 3: terms and direction words without a source and page

- **Candidates:** every one of the 88 candidates has at least one source with a page or slide, checked mechanically: each `sources` item has a `ref` and a page or slide number in `where`. No candidate term lacks a source and page.
- **Direction words without a source:** "extend" and "withdraw" (open item 6, decision 5). They are not candidates. Decision 5 asks for a source and page from any R2 source, or a drop. With the refinancing facility withheld on the body, no listed two-way reverse term remains for them to serve.
- **Source gaps that are not terms, for reference:**
  - no page for Loughran and McDonald (2011), the negator list in config;
  - no page in *NRB in Fifty Years* for credit ceilings, a dropped candidate;
  - the policy rate's weak source (limitation 11).

**Stopped here for the user's edits, as instructed.** The role table (point 4) is drafted after them, with policy rate and bank rate flagged as rate terms (point 8).

## Tests

**455 passed (was 451).** Ruff is clean.

- **`read_dev_prose`:** reads the body or every prose segment, and refuses an unknown scope.
- **Exclusions:** an excluded candidate is out as `excluded`, and is counted but never passed.
- **07 scope:** a body run counts body segments only. A document run writes `r1_document.csv` and leaves the lexicon file untouched.
- **07 and entries:** an entry is never changed, and withholding a term that has an entry is refused.
- **Fixtures:** the segment fixtures gain the section columns.

## Files changed

- **Changed:** `reports/r1_counts.csv` (now the body's), the `withheld_by_r1` block of `data/stance_lexicon/hawkish_dovish.yaml`, and `data/stance_lexicon/candidates.yaml` (30 `excluded` fields and a header line).
- **By hand:** `notes/limitations.md`, limitation 13: "monetary policy" is excluded, so the glued heading adds no stance hit.

## Caveats

- **The whole-document counts** come from the run of 2026-10-17. They are compared by term, and the forms have not changed since.
- **R1 counts form occurrences, not senses.** "repo" counts inside "repo rate".
- **Decision 1's "similar" question** is left to the roles step.

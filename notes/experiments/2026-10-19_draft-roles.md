# Step 8.6, part 2: draft roles for the 40 R1 survivors

- **Date:** 2026-10-19, after commit `68b94c6`. The draft was written at about 09:20 +0545.
- **Question:** what role, polarity and rate_term flag does each R1 survivor take from its sources' own labels? Drafted without reading any corpus sentence, for the user to approve.
- **Config hash:** `d78e4d642f4d`, unchanged.
- **Lexicon digest:** `fb814c914e70`. The lexicon file gains 40 entries with `status: draft`, and the entry schema gains a `status` field.
- **Data read:**
  - candidates.yaml and the body R1 report;
  - for point 4, the two source PDFs;
  - for the flags, counts of rate collocations in lexicon_dev prose, read through the leakage guard; no sentence was printed or read.
- **No rate data.** Nothing was scored.

## Decisions recorded first

The sixth amendment of the decision log records these:

- **F1:** "extend" and "withdraw" are dropped.
- **F2:** repo blocks "repo rate" and "repo rates", and reverse repo blocks "reverse repo rate" and "reverse repo rates". The plurals occur 0 times in lexicon_dev prose, so they are blocked for held-out text only.
- **F3:** the role convention: direction words up or down, so up means tightening for every surviving two-way instrument.

## Point 4: does Thapa (2015) or WP 49 name the repo rate?

- **The files:** both were fetched from the URLs in `candidates.yaml` into empty scratchpad folders. Their sha256 match the recorded ones (`cfaf0f50...` and `6c6a105c...`). Every page's text was searched for "repo rate", "reverse repo rate", "repurchase rate" and "repo".
- **Thapa (2015):**
  - Slide 9, "Framework in Neighboring Countries": "Repo rate" is the operating target of India and Pakistan.
  - Slide 4 names NRB's "repo and reverse repo auctions" (already cited for repo and reverse repo).
  - No NRB repo rate.
- **WP 49:**
  - Printed p. 2: the State Bank of Pakistan "currently implements monetary policy using overnight repo rate as the operational target".
  - P. 5 names NRB's "repo and reverse repo auctions" (already cited).
  - No NRB repo rate.
- **Answer:** neither source names a repo rate as an NRB instrument; both name the repo rates of other central banks. Nothing was added; the user decides.

## How labels become roles

- **Instruments:** their `class` in candidates.yaml, set by the user before step 3.3 from the NRB sources' labels.
  - "two-way: raising it tightens" gives two_way, direct.
  - "one-way: injects liquidity" (sources: "increases liquidity", "provided ... for short-term liquidity") gives one_way, dovish.
  - "one-way: absorbs liquidity" ("decreases liquidity", "used to mop up excess liquidity") gives one_way, hawkish.
- **Shah et al. (2023), Table 10 key words and section 3.3:** a word labelled dovish or hawkish is one_way with that polarity.
- **Shah et al. (2023), Table 1 panels A2 and B2:**
  - The source gives an A2 or B2 word no direction of its own. A sentence is dovish with A1 and A2 words and hawkish with A1 and B2 words (section 4.1, p. 6668, as recorded in candidates.yaml).
  - The A1 panel holds rate nouns ("interest rate", "fund rate", "bank rate"), and every surviving two-way instrument is direct like them.
  - So with these instruments an A2 word works as **down** and a B2 word as **up**.
- **Apel and Blix Grimaldi (2012), appendix p. 17:** an adjective labelled hawkish ("higher inflation") is **up**; one labelled dovish is **down**. No adjective's label conflicts with its Shah panel.
- **rate_term:** true for policy rate and bank rate, exactly `stance.rate_terms`; false for every other entry.

## The draft

| # | term | role | polarity | rate_term | from the label | flag |
|---|---|---|---|---|---|---|
| 1 | bank rate | two_way | direct | true | class; NRB sources: monetary policy instrument; Shah A1 noun | |
| 2 | cash reserve ratio | two_way | direct | false | class; NRB sources: instrument | |
| 3 | policy rate | two_way | direct | true | class; NRB 50 yrs p. 424 (prospective), Thapa slide 18 (topic) | weak source (limitation 11) |
| 4 | refinance rate | two_way | direct | false | class; NRB 50 yrs p. 280: instrument | |
| 5 | statutory liquidity requirement | two_way | direct | false | class; NRB sources: instrument | |
| 6 | deposit collection | one_way | hawkish | false | absorbs liquidity (WP 49 p. 5: "mop up") | "deposit collection rate": 2 body, 3 document |
| 7 | nrb bonds | one_way | hawkish | false | absorbs liquidity (WP 49 p. 5) | |
| 8 | outright purchase | one_way | dovish | false | injects (NRB 50 yrs p. 403: "increases liquidity") | |
| 9 | outright sale | one_way | hawkish | false | absorbs (p. 403: "decreases liquidity") | |
| 10 | repo | one_way | dovish | false | injects (p. 403); blocked: repo rate, repo rates | |
| 11 | reverse repo | one_way | hawkish | false | absorbs (p. 403); blocked: reverse repo rate(s) | |
| 12 | standing liquidity facility | one_way | dovish | false | injects (p. 404: short-term liquidity) | "SLF rate": 5 body, 15 document |
| 13 | accommodative | one_way | dovish | false | Shah Table 10: key word, dovish | |
| 14 | easing | one_way | dovish | false | Shah 3.3: dovish | also Shah Table 1: B2 direction word |
| 15 | tightening | one_way | hawkish | false | Shah 3.3 and Apel p. 8: hawkish | |
| 16 | ease | direction | up | false | Shah B2 | means easing, but B2 gives up |
| 17 | expand | direction | up | false | Shah B2 | |
| 18 | high | direction | up | false | Apel hawkish; Shah B2 | |
| 19 | improve | direction | up | false | Shah B2 | not a movement of an instrument |
| 20 | increase | direction | up | false | Apel hawkish; Shah B2 | |
| 21 | increasing | direction | up | false | Apel hawkish | |
| 22 | raise | direction | up | false | Shah B2 | |
| 23 | rapid | direction | up | false | Shah B2 | not a movement of an instrument |
| 24 | rise | direction | up | false | Shah B2 | |
| 25 | rising | direction | up | false | Shah B2 | |
| 26 | strong | direction | up | false | Apel hawkish; Shah B2 | not a movement of an instrument |
| 27 | upward | direction | up | false | Shah B2 | |
| 28 | anchor | direction | down | false | Shah A2 | not a downward movement |
| 29 | decelerate | direction | down | false | Shah A2 | |
| 30 | decline | direction | down | false | Shah A2 | |
| 31 | decrease | direction | down | false | Apel dovish; Shah A2 | |
| 32 | decreasing | direction | down | false | Apel dovish | |
| 33 | drop | direction | down | false | Shah A2 | |
| 34 | fall | direction | down | false | Shah A2 | |
| 35 | low | direction | down | false | Apel dovish; Shah A2 | |
| 36 | reduce | direction | down | false | Shah A2 | |
| 37 | slow | direction | down | false | Apel dovish; Shah A2 | |
| 38 | stable | direction | down | false | Shah A2 | means no change, but A2 gives down |
| 39 | tighten | direction | down | false | Shah A2 | means tightening, but A2 gives down |
| 40 | weak | direction | down | false | Apel dovish | not a movement of an instrument |

Totals: 5 two_way direct, 5 one_way hawkish, 5 one_way dovish, 12 direction up and 13 direction down.

## Flags for the user

1. **"tighten" and "ease" follow their panels against their meaning.** A2 gives "tighten" down, so "the Bank will tighten the CRR" would score dovish. B2 gives "ease" up, so easing an instrument would score hawkish. That is the source's rule applied to rate nouns. Options: keep, drop, or recast as one_way, which no source label gives them.
2. **"easing" has two labels from the same source.** Table 1 makes it a B2 direction word (up), and section 3.3 calls a sentence about future easing dovish. The draft takes 3.3 (one_way dovish). Under B2 it would be up, the same problem as "ease".
3. **"stable" and "anchor" are A2 words that name no downward move.** Paired with an instrument, "stable" would score as a cut. A hold word nearer the instrument blocks the pair ("remained stable": "remained" is a hold word).
4. **"improve", "rapid", "strong" and "weak"** describe conditions, not instrument settings. With condition nouns excluded they can only pair with instruments, where they rarely mean a change.
5. **"SLF rate" and "deposit collection rate"** are the same substring problem as "repo rate" (A3). "The SLF rate was raised" scores as a dovish SLF hit; a synthetic sentence confirmed it.
   - "SLF rate" occurs 5 times in the body of the lexicon_dev prose (15 on the whole document), and "deposit collection rate" 2 (3).
   - Nothing is blocked; the user decides.
6. **Withheld words leave gaps.** "cut" (1 body occurrence) and "downward" (1) are withheld by R1, so "the policy rate was cut" scores nothing.
7. **Decision 1's "similar" question.** None of the 40 is a noun naming an economic condition: they are instruments, direction words and key words.

## Checks

- **The draft lexicon loads in the engine:**
  - 40 entries;
  - forms unique per pass;
  - rate_term flags match `stance.rate_terms`;
  - no form is a hold word or a negator.
- **Synthetic sentences** (no corpus text):
  - "The repo rate was raised" and "The reverse repo rate was raised" score nothing.
  - "Repo auctions injected liquidity" scores repo, dovish. "Reverse repo auctions mopped up excess liquidity" scores reverse repo, hawkish.
  - "The CRR was raised" is hawkish, and "The policy rate was reduced" is dovish.
  - "The bank rate was kept unchanged" scores nothing.
- **07 and the entries:** `07_derive_lexicon.py` reran without touching the entries, and a second run leaves the file byte-identical.
  - The first rerun had moved the withheld block between the draft's comment and `terms:`; the entries themselves were unchanged.
  - `with_withheld` now keeps comment lines directly above `terms:` with them. A test covers this.
- **Tests:** 456 passed (was 455). Ruff is clean.

## Not run

`07b_audit.py`: step 8.7 moves it to the body. Now that the lexicon has entries, it would run on draft roles.

## Decision

The draft stands for the user's approval. No entry is approved, and the lexicon is not frozen.

## Caveats

- **The A2-down, B2-up reading is an inference.** It follows from the source's A1 rule; Shah's table has no up/down column.
- **Draft roles only.** No R6 purity has been judged.

## Revision after the user's decisions, 2026-10-19 (09:28 +0545)

The user's decisions on the flags above are recorded with their reasons in the seventh amendment of the decision log (G1 to G5). The draft is revised to match. No entry is approved.

- **G1, new blocked collocations:**
  - standing liquidity facility blocks "SLF rate", "SLF rates", "standing liquidity facility rate" and "standing liquidity facility rates";
  - deposit collection blocks "deposit collection rate" and "deposit collection rates".

  The reason is the repo rate's: a rate named after an operation is not the operation.
- **G2, "tighten" and "ease":** dropped as direction words, with no one-way term made for them.
- **G3, "easing":** one-way dovish only (Shah 3.3). Its B2 role is dropped; the draft already had it one-way.
- **G4, six direction words:** "stable", "anchor", "improve", "rapid", "strong" and "weak" are dropped.
- **`candidates.yaml`:** the eight dropped words are marked `excluded` with their reasons, as a record. 38 candidates are now excluded.
- **G5:** "cut" and "downward" are limitation 16 in `notes/limitations.md`.
- **R1 rerun** (`uv run python scripts/07_derive_lexicon.py`, 09:28:11): passed 32, withheld 10 (unchanged), excluded 38, dropped 4, failed R2 4. The eight words move from passed to excluded in `reports/r1_counts.csv`, with their counts kept. The 32 entries are exactly the 32 R1 survivors.
- **Lexicon digest:** `178acd0e6ead`.
- **Engine check:** the draft loads, with 5 two_way direct, 5 one_way hawkish, 5 one_way dovish, 8 direction up and 9 direction down. On synthetic sentences:
  - "The SLF rate was raised", "The standing liquidity facility rates were revised", "The deposit collection rate was raised" and "The Bank will tighten the CRR" score nothing;
  - "SLF was provided to banks" scores SLF, dovish;
  - "Deposit collection auctions absorbed excess liquidity" scores deposit collection, hawkish;
  - "Monetary easing continued" scores easing, dovish.

### The revised draft, with body occurrences in lexicon_dev prose

"Body occurrences" is the pooled R1 count on the body of the lexicon_dev prose. "In blocked forms" counts occurrences inside the entry's blocked collocations, counted as token runs; those never score. Pooled counts only, with no per-document figures.

| term | role | polarity | rate_term | body occurrences | in blocked forms |
|---|---|---|---|---|---|
| bank rate | two_way | direct | true | 35 | |
| cash reserve ratio | two_way | direct | false | 32 | |
| policy rate | two_way | direct | true | 8 | |
| refinance rate | two_way | direct | false | 23 | |
| statutory liquidity requirement | two_way | direct | false | 13 | |
| deposit collection | one_way | hawkish | false | 10 | 2 (deposit collection rate) |
| nrb bonds | one_way | hawkish | false | 6 | |
| outright sale | one_way | hawkish | false | 14 | |
| reverse repo | one_way | hawkish | false | 20 | 0 |
| tightening | one_way | hawkish | false | 4 | |
| outright purchase | one_way | dovish | false | 6 | |
| repo | one_way | dovish | false | 26 | 7 (repo rate) |
| standing liquidity facility | one_way | dovish | false | 32 | 5 (SLF rate) |
| accommodative | one_way | dovish | false | 2 | |
| easing | one_way | dovish | false | 4 | |
| expand | direction | up | false | 47 | |
| high | direction | up | false | 111 | |
| increase | direction | up | false | 316 | |
| increasing | direction | up | false | 45 | |
| raise | direction | up | false | 12 | |
| rise | direction | up | false | 40 | |
| rising | direction | up | false | 4 | |
| upward | direction | up | false | 6 | |
| decelerate | direction | down | false | 6 | |
| decline | direction | down | false | 43 | |
| decrease | direction | down | false | 18 | |
| decreasing | direction | down | false | 3 | |
| drop | direction | down | false | 5 | |
| fall | direction | down | false | 7 | |
| low | direction | down | false | 85 | |
| reduce | direction | down | false | 45 | |
| slow | direction | down | false | 7 | |

- **A direction word never scores alone.** Its count is how often it occurs, not how often it pairs with an instrument (R4); that is for the R6 audit.
- **Tests:** 456 passed. Ruff is clean.

## Approval, 2026-10-19 (09:30 +0545)

- **The user's decision:** all 32 entries of the revised table above are approved, in the user's words "Approve all 32 entries". Each entry's `status` is now `approved`, and the comment above `terms` says so. No role, polarity, rate_term, form or blocked collocation changed.
- **Lexicon digest:** `18f9434ff9f1`. `frozen` stays false: the R6 audit (step 8.7) and the freeze come next.
- **07 leaves the entries alone:** `07_derive_lexicon.py` reran at 09:30:19 and left every entry untouched; `reports/r1_counts.csv` is unchanged. The script writes only the withheld block, and refuses if the terms would change or if R1 would withhold a term that has an entry.

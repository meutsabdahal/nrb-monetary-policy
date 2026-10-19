# Step 8.7: the R6 worksheet on body-only lexicon_dev prose

- **Date:** 2026-10-19. Run at 09:39:51 +0545, after commit `13cdd97`.
- **Question:**
  - Which scored hits, and which held occurrences, do the 32 approved entries produce on the body of the lexicon_dev prose, for the user's R6 judgement?
  - What do the per-term counts show?
- **Config hash:** `b963b445ffc6` (was `d78e4d642f4d`). `stance.occurrences` and `stance.term_summary` are replaced by `stance.r6`: `worksheet`, `summary`, `sample_size: 40` and `seed: 2026101903`. The seed was set before the worksheet was first written.
- **Lexicon digest:** `18f9434ff9f1`, the approved entries, unchanged.
- **Rules:** rows and judgements as the eighth amendment of the decision log records them (H1 to H5), written before this run.
- **Data read:** the segment files of the lexicon_dev statements, through `guard_lexicon_inputs` (`unavailable_dev` and `read_dev_prose` call it first). 7 statements were read (mp_2066_67 is unavailable), with their 2,400 body prose segments.
  - No lexicon_test statement and no rate column were read.
  - No per-document score or total was computed or shown.

## Code

- **`nrbnlp.stance.segment_occurrences` (new, read-only):** the occurrences the engine resolved in a segment, after blocked forms, anchors and overlaps (S3, S4). Scoring does not use it. The audit counts from it, so "repo" inside "reverse repo" is not counted as an unscored repo occurrence.
- **`nrbnlp.lexicon_derivation`:** `r6_segment`, `r6_sample` and `r6_summary` replace `occurrence_rows` and `term_summary`.
  - `r6_sample` draws per term from a generator seeded with the seed and the term, so one term's draw never moves another's.
- **`07b_audit.py`:** reads the prose in `scoring_scope` (the body), writes the worksheet and the summary (named for the scope when it is not primary), and prints the summary, the terms that never fire, and the holds by hold word.
- **Tests:** 460 passed (was 456). Ruff is clean.
  - Rows are scored hits with the direction word taken. Held occurrences are rows; voided hits, unpaired direction words and blocked forms are counted, not listed.
  - A form inside a longer form is not an occurrence.
  - Ties are flagged.
  - The sample keeps every instrument row, trims one-way terms, and is seeded per term.
  - The summary counts per term, with a direction word's sample its paired hits.
  - The script, on a temporary project, reads the body only and never the lexicon_test statement.

## Command

```
uv run python scripts/07b_audit.py
```

## Result

### The worksheet: `reports/r6_worksheet.csv`, 131 rows

- **Composition:** 109 one-way hits, 21 instrument hits and 1 held occurrence, from all 7 statements.
- **Sampling:** no term has more than 40 rows, so every hit row is sampled (`sampled` is True) and every row is judged. The held row's `sampled` is empty: it is not part of a term's sample.
- **Ties and negators:** no hit was decided by the tie rule. The negator column is empty in every row, as H1 expects.
- **The held occurrence:** the cash reserve ratio, held by "maintained". It would have taken "increase".
- **Direction words in the 21 instrument hits:**

  | instrument | direction words taken |
  |---|---|
  | bank rate | decline 3, high 2, increase 1 |
  | cash reserve ratio | increase 4, increasing 2, reduce 2 |
  | policy rate | reduce 2 |
  | refinance rate | reduce 4, decrease 1 |
  | statutory liquidity requirement | reduce 1 |

### The summary: `reports/r6_summary.csv`

Counts per term, pooled over the 7 statements.

| term | role | occurrences | hits | held | voided | in blocked | unscored |
|---|---|---|---|---|---|---|---|
| bank rate | two_way | 35 | 6 | 0 | 0 | 0 | 29 |
| cash reserve ratio | two_way | 32 | 7 | 1 | 0 | 0 | 24 |
| policy rate | two_way | 8 | 2 | 0 | 0 | 0 | 6 |
| refinance rate | two_way | 23 | 5 | 0 | 0 | 0 | 18 |
| statutory liquidity requirement | two_way | 13 | 1 | 0 | 0 | 0 | 12 |
| deposit collection | one_way | 8 | 8 | | 0 | 2 | |
| nrb bonds | one_way | 6 | 6 | | 0 | 0 | |
| outright purchase | one_way | 6 | 6 | | 0 | 0 | |
| outright sale | one_way | 14 | 14 | | 0 | 0 | |
| repo | one_way | 19 | 19 | | 0 | 7 | |
| reverse repo | one_way | 20 | 20 | | 0 | 0 | |
| standing liquidity facility | one_way | 27 | 26 | | 1 | 5 | |
| accommodative | one_way | 2 | 2 | | 0 | 0 | |
| easing | one_way | 4 | 4 | | 0 | 0 | |
| tightening | one_way | 4 | 4 | | 0 | 0 | |

**Direction words**, occurrences and the instrument hits each took part in (its purity sample):

- **Took part in hits:** reduce 45 and 9; increase 316 and 4; decline 43 and 3; high 111 and 2; increasing 45 and 2; decrease 18 and 1.
- **Never fire (11):** expand (47 occurrences), raise (12), rise (40), rising (4), upward (6), decelerate (6), decreasing (3), drop (5), fall (7), low (85), slow (7).

**Coverage (H3):**

- Of the 111 instrument occurrences, 21 score, 1 is held and 89 do not score: no direction word within 12 tokens, and no hold word.
- Every one-way occurrence scores, except one negation-voided SLF.
- The occurrences inside blocked collocations are not counted as occurrences: 7 for repo, 5 for SLF and 2 for deposit collection.

## Decision

The worksheet waits for the user's judgements:

- `monetary` for every row;
- `hold_correct` for the held row.

Purity per term, per direction word (over the instrument hits it took part in) and per hold word comes after those judgements. Nothing was changed after these counts.

## Caveats

- **Thin samples.** Most purities will rest on few rows: instruments have 1 to 7 hits each, and the direction words that fire have 1 to 9 instrument hits each.
- **Coverage is low.** 89 of 111 instrument occurrences (80%) score nothing, and 11 of the 17 direction words never fire. This is a coverage figure, not purity, and is raised for the user.
- **The held row's `monetary` (H2)** judges the sense only, Claude's reading in the eighth amendment, for the user to confirm.
- **The R6 text.** Its `how` ("every development occurrence") and the sampling decision (H4) do not conflict in this run, since no term has more than 40 rows.

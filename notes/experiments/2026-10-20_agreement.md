# Agreement between FinBERT, net stance and LM uncertainty (step 8.11.2)

- **Date:** 2026-10-20, from 08:57:23 to 08:57:28 +0545.
- **Question:** How closely do the instruments order the 17 statements? There are two comparisons:
  - **FinBERT's document score against net stance.** The score is the length-weighted P(positive) - P(negative). Net stance is compared in both versions, all terms and excluding rate terms.
  - **FinBERT's neutral share against LM uncertainty.**

  For each comparison, the statements whose ranks disagree most, and the sentences behind each instrument's placement. No instrument is ground truth, FinBERT included.
- **Config hash:** `5e80cc3a207a`. Lexicon sha256 `40b1dd07b762` (frozen). scoring_scope `body`.
- **Command:** `uv run python scripts/12_agreement.py`
- **Outputs:** `reports/agreement_summary.md`, `reports/agreement.csv`, `reports/agreement_documents.csv`, `reports/agreement_sentences.csv`. These replace the 2026-10-19 run, which had only the LM comparison, on 15 statements.

## Result

**Every p-value is diagnostic only.**

| comparison | version | n | Spearman rho (p, diagnostic) | Pearson r (p, diagnostic) | statements whose ranks disagree most (gap) |
|---|---|---|---|---|---|
| FinBERT score against net stance | all terms | 17 | -0.279 (0.277) | -0.131 (0.617) | mp_2075_76 (-10), mp_2072_73 (+8.5), mp_2078_79 (+8.5) |
| FinBERT score against net stance | excluding rate terms | 17 | -0.006 (0.981) | 0.147 (0.573) | mp_2082_83 (+13.5), mp_2075_76 (-10), mp_2080_81 (-10) |
| FinBERT neutral share against LM uncertainty | (no stance version) | 17 | -0.767 (< 0.001) | -0.759 (< 0.001) | mp_2072_73 (-6), mp_2074_75 (+6), mp_2082_83 (-6) |

- **FinBERT's score and net stance barely agree in either version.** With all terms rho is -0.279, and without the rate terms it is -0.006.
- **FinBERT's neutral share and LM uncertainty move in opposite directions,** strongly and on all 17 statements: rho -0.767, r -0.759.
  - On the 2026-10-19 run they were -0.714 and -0.719, on 15 statements.
  - The two statements added in step 8.11.1 strengthen the relation; no earlier value changed.
- **The net stance drivers** in the top statements are mostly reviews of past liquidity operations:
  - mp_2075_76: "it has provided standing liquidity facility of Rs. 38.33 billion";
  - mp_2072_73: "the NRB absorbed liquidity ... through ... reverse repo auction and ... outright sale auction";
  - mp_2078_79: "Rs. 438.28 billion liquidity was injected, out of which ... through Repo and ... through Standing Liquidity Facility";
  - mp_2082_83 without the rate terms: "the NRB absorbed Rs.2,784.80 billion liquidity through 81 instances of deposit collection auctions".

  Limitation 1 (S10) covers this: past actions are scored with new ones.
- **mp_2082_83's excluding-rate-terms net stance of 1.000 rests on that one hawkish hit.** It has no dovish hit in that version, and this single hit gives it the largest gap (+13.5).

## Decision

Both comparisons ran, the stance one in both versions. The results stand as recorded here and in `reports/agreement_summary.md`.

## Caveats

- **No instrument is ground truth.** A gap means two instruments order a statement differently, not that either is wrong. FinBERT is a comparison instrument only (AGENTS.md section 4).
- **Net stance is secondary** (S9), and rests on 1 to 11 hits per statement (`reports/stance_oos_heldout.md`), so a single hit can move a statement across the ranking.
- **The excluding-rate-terms version re-pairs freed direction words** (limitation 18).
- **The LM comparison inherits the LM caveats:** risk words in their regulatory senses (limitation 15), and the four held-out "may" still unjudged (limitation 14).
- **p-values are diagnostic:** 17 yearly statements, not independent.

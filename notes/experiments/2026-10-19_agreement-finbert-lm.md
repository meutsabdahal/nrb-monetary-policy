# Agreement: FinBERT neutral share against LM uncertainty, body scope

- **Date:** 2026-10-19. Run from 08:57:28 to 08:57:30 +0545, after commit `a79a071`.
  - At the time the working tree also held the user's `user_judgement` column and its log section, committed just before this log.
  - 12 reads neither of them.
- **Question:** in the body scope, how does FinBERT's neutral share relate to LM uncertainty across the statements, and which statements do the two order most differently?
- **Config hash:** `7b93d71396cc`. `scoring_scope: body`; `agreement.top_documents` 3, `top_sentences` 10.
- **When it ran:**
  - **Decision 9:** the comparison runs only after the LM fixes and rescoring (`2026-10-18_decisions-before-freeze.md`). That step is done (`2026-10-19_lm-fixes.md`, rule as of `a79a071`).
  - **The user's conditions:** the user ran this after judging the "may" sample, with precision and recall logged (`2026-10-19_lm-fixes.md`, 08:56).
  - **Not run:** the FinBERT-against-stance comparisons wait for the freeze.
- **Inputs:**
  - **FinBERT:** `data/processed/finbert_scores.csv` and `finbert_sentences.csv` from the step 8.4 body run (2026-10-18, model revision pinned in config), unchanged since.
  - **LM:** `data/processed/lm_scores.csv` from 2026-10-19 08:38, plus the LM dictionary.
  - **Segments:** the segment files of the 15 statements.
  - No rate data.

## Command

```
uv run python scripts/12_agreement.py
```

- **Comparisons run:** only FinBERT against LM. The two FinBERT-against-net-stance comparisons skip themselves ("the stance lexicon is not final"), so no stance figure was computed.
- **Exit:** 0.
- **Sentence check:** each of the three top documents' values was recomputed from its sentences and matched the stored value.

## Result

**15 statements. Spearman's rho -0.714 (p 0.003, diagnostic); Pearson's r -0.719 (p 0.003, diagnostic).**

- **Direction:** statements with a larger share of LM uncertainty words have a smaller share of sentences FinBERT labels neutral.
- **Gaps:** the LM ranks are reversed for the gaps, following the sign of rho.
- **Reference means:** neutral share 0.556, uncertainty 0.0039.

| doc_id | FinBERT neutral share | rank | LM uncertainty | rank | aligned rank | gap |
|---|---|---|---|---|---|---|
| mp_2072_73 | 0.5176 | 7 | 0.0026 | 3 | 13 | -6 |
| mp_2074_75 | 0.6452 | 12 | 0.0042 | 10 | 6 | +6 |
| mp_2082_83 | 0.4792 | 3 | 0.0039 | 7 | 9 | -6 |
| mp_2073_74 | 0.6588 | 13 | 0.0040 | 8 | 8 | +5 |
| mp_2071_72 | 0.5344 | 8 | 0.0031 | 5 | 11 | -3 |
| mp_2069_70 | 0.4868 | 4 | 0.0058 | 14 | 2 | +2 |
| mp_2070_71 | 0.5146 | 6 | 0.0052 | 12 | 4 | +2 |
| mp_2078_79 | 0.5379 | 9 | 0.0041 | 9 | 7 | +2 |
| mp_2080_81 | 0.4373 | 1 | 0.0054 | 13 | 3 | -2 |
| mp_2067_68 | 0.4694 | 2 | 0.0070 | 15 | 1 | +1 |
| mp_2077_78 | 0.5590 | 11 | 0.0028 | 4 | 12 | -1 |
| mp_2075_76 | 0.7008 | 14 | 0.0018 | 2 | 14 | 0 |
| mp_2076_77 | 0.7347 | 15 | 0.0011 | 1 | 15 | 0 |
| mp_2079_80 | 0.5547 | 10 | 0.0033 | 6 | 10 | 0 |
| mp_2081_82 | 0.5138 | 5 | 0.0046 | 11 | 5 | 0 |

The three top documents are the three with a gap of 6: mp_2072_73, mp_2074_75 and mp_2082_83. mp_2073_74 follows at 5.

## Drivers (`reports/agreement_sentences.csv`)

The 10 sentences per instrument and document that move each value furthest toward where that instrument places the document.

- **FinBERT neutral share:** every sentence labelled neutral (or not) moves the share by the same amount, so the drivers tie, and the ties are broken by P(neutral).
  - **mp_2074_75 (raised):** neutral sentences are announcements and procedures ("Credit Information Bylaws 2059 has the provision...", "Guidelines will be formulated...").
  - **mp_2072_73 and mp_2082_83 (lowered):** non-neutral sentences report economic conditions ("Interest rates on deposits and loans have been declining...", "the trade deficit increased by 6.3 percent").
- **LM uncertainty, mp_2072_73 (lowered):** all 10 drivers are long sentences with no uncertainty word. They lower the proportion through their length.
- **LM uncertainty, mp_2074_75 and mp_2082_83 (raised):** the uncertainty words in the 20 driver sentences, counted with the configured rule, are:
  - RISK 9, REVISED 5, RISKS 3, FLUCTUATIONS 2, MAY 2;
  - COULD, POSSIBLY, VARIABLES, ANOMALY, VOLATILITY, APPROXIMATELY and ANTICIPATED, 1 each.
- **Regulatory and procedural senses:** in several driver sentences the hit word names a regulatory instrument or a procedure, not doubt about the outlook. Examples: "A directive on Environmental and Social Risk Management will be issued", "The risk weight for margin-type loans has been reduced", "foreign exchange risk", "will be made risk-based", "will be reviewed and revised". This is the domain-sense point of diagnostic 4 in `2026-10-17_lm-scores.md`, now among the drivers. Only these 20 sentences were looked at, so how much it weighs across the corpus has not been measured. No word list or matching rule was changed after this result (AGENTS.md section 1).

## Outputs

`reports/agreement.csv`, `reports/agreement_documents.csv`, `reports/agreement_sentences.csv` and `reports/agreement_summary.md`. All are new, and committed with this log. No other file under data/ or reports/ changed.

## Decision

The FinBERT-against-LM agreement stands as produced. No instrument is treated as ground truth: the correlation shows that the two order the statements alike, not that either measures uncertainty. The FinBERT-against-stance comparisons wait for the freeze.

## Caveats

- **Few statements.** n is 15 yearly statements, so the p-values are diagnostic only.
- **Held-out statements included.** The 15 include lexicon_test statements. Neither instrument is derived from the split, and no stance figure is involved.
- **Different units.** FinBERT's neutral share counts sentences, and LM uncertainty counts words.
- **A negative correlation is not a convergence check.** It does not show that both measure uncertainty. FinBERT labels sentences positive, negative or neutral, which is not uncertainty. One reading: statements with more uncertainty words also carry more sentences FinBERT finds non-neutral. That reading is not tested here.
- **Four unjudged words.** The 4 unjudged held-out lower-case "may" (limitation 14) count as modals in mp_2077_78, mp_2080_81 and mp_2081_82.
- **Regulatory senses.** The regulatory senses of RISK and REVISED among the LM drivers are a known validity question for LM in this corpus. They are raised for the user, not resolved.

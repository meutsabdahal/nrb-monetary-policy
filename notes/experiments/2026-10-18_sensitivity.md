# Sensitivity of the H1 primary result (code only)

- **Date:** 2026-10-18 (code written and tested; refused run at 10:01:58 +0545)
- **Question:** How does the step 5.1 primary result change under three kinds of variant? It is the association of each measure with the policy rate level, overall and within each rate_type era. The frozen lexicon file is not edited.
  - The R4 direction window at 8, 12 and 16 tokens.
  - Each term dropped one at a time, with the five largest changes reported.
  - The withheld_by_r1 terms added back.

  The primary correlation under each variant is reported in one table.
- **Config hash:** `dc6df5caf815`. The new `sensitivity` section has `windows` [8, 12, 16], `top_drops` 5, `allow_held_out_variants` false, `table` and `summary`.

## Status: no result exists yet

The script refuses, as it should. It needs five things:

1. A frozen lexicon with terms (step 3.4).
2. The stance scores from `09_stance_oos.py`.
3. The registry rates (open item 9).
4. **The user's permission for held-out variants** (see below).
5. **A role and polarity for each withheld term** (see below). This one is needed only for the add-back variant; the rest runs without it.

## Two conflicts raised with the user

1. **Held-out documents scored again with other lexicons.** AGENTS.md section 6 says held-out documents are scored once, with the frozen lexicon, and are not iterated on. Every variant rescores the lexicon_test documents with a lexicon that is not the frozen one.
   - **What I did:** the variants are built in memory, reported only, never written to `stance.scores`, and carry their own digests. `guard_replacement` therefore cannot be bypassed, and no variant can pass for the frozen lexicon.
   - **The gate:** the script still refuses until the user sets `sensitivity.allow_held_out_variants: true`, so the exception is the user's decision and is recorded in config.
   - **What stays forbidden:** AGENTS.md section 1 also means no window or term may be changed because of what the sensitivity table shows.
2. **The withheld terms have no role or polarity.** `withheld_by_r1` holds only term and count, because roles were to be drafted for the R1 survivors only. The add-back variant needs a role and polarity for each withheld term, with forms from `candidates.yaml`.
   - **When:** these have to be set at the roles step, before the freeze, from the same sources as the survivors.
   - **Until then:** the variant is not built, and its row in the table gives the reason.
   - **A trap for later:** `07_derive_lexicon.py` rewrites the withheld block with term and count only, so a rerun of R1 would drop any roles written there.

## Code

- **`src/nrbnlp/sensitivity.py`:**
  - **`window_variants`:** `dataclasses.replace(lexicon, window=w)` for each window. The engine uses one `window` for R4 pairing and for anchors (S4 shares R4's `window_tokens`), so the anchor distance moves too.
  - **`drop_variants`:** the lexicon without each entry in turn, whatever its role.
  - **`add_back_variant`:** the parsed lexicon file plus each withheld term with its recorded role and polarity, built with `lexicon_from_values`, so a form clash is caught. A missing role, a term missing from candidates.yaml or a clash gives a reason instead of a variant.
  - **Digests:** every variant gets the frozen digest plus its label (`<sha>+window8`, `<sha>-<term>`, `<sha>+withheld`).
  - **`score_documents`** and **`primary`:** the H1 primary rows (`target == policy_rate`) from `nrbnlp.h1.associations`.
  - **`with_changes`:** each correlation's change from the frozen lexicon's.
  - **`largest_drops`:** ranks drop variants by their largest absolute change in Spearman's rho, over the two intensities in any group. Net stance is secondary and does not count.
  - **`summary_markdown`:** one table, one row per variant. The columns are the group and measure pairs, each cell is Spearman's rho with its change in brackets, pooled groups are marked, and a variant that was not built gets a row giving the reason.
- **`scripts/14_sensitivity.py`:**
  1. Refuses unless the lexicon has terms and is frozen.
  2. Refuses unless held-out variants are allowed.
  3. Refuses unless the stance scores were made with this lexicon.
  4. Refuses unless rescoring with the frozen lexicon reproduces those scores exactly (prose segments, hawkish, dovish and negated hits per document).
  5. Only then reads the registry rates.
  6. Writes `reports/sensitivity.csv`, holding every variant (all drops, not only the top five) with Spearman, Pearson and their changes, and `reports/sensitivity.md`.
  7. Checks that the lexicon file's sha256 is the same after the run as before.
- **Tests:** `tests/test_sensitivity.py` has 14 tests, all synthetic. They cover:
  - **Window variants:** only the window changes, and the frozen lexicon is untouched. A direction word 10 tokens away pairs at 12 and 16 but not at 8.
  - **Drops:** each term is left out once, and dropping the CRR removes its hit.
  - **Add-back:** withheld terms come back with their recorded roles; every reason it cannot be built is reported (no roles, nothing withheld, not in candidates, a form clash).
  - **Ranking:** largest drops by the biggest intensity change, ignoring net stance and window variants.
  - **Tables:** primary rows and changes from the baseline; one summary table with a row per variant.
  - **The script on a six-document project:** it refuses an unfrozen lexicon or a missing permission with the registry reader patched to fail; it refuses scores its rescoring cannot reproduce and blank rates; a full run reports every variant and leaves the lexicon file byte-identical, with the frozen window showing zero change; and it says why add-back was not built.

  The full suite has 341 tests, all passing with warnings as errors, and ruff is clean.

## Command

```
uv run python scripts/14_sensitivity.py
```

Exit 1: `data/stance_lexicon/hawkish_dovish.yaml is not final: it needs terms and frozen: true`. Nothing was read or written. The synthetic project (scratchpad `sensitivity_demo/`) was run only to read its summary. The code was committed after this refused run as `ca38c25` (10:03:51 +0545).

## Design choices (made before any result; the user may change any of them)

1. **The primary correlation:** Spearman's rho of each measure with the policy rate in each H1 primary group. The table shows Spearman and the CSV also has Pearson.
2. **The five largest changes:** ranked by the largest absolute change in Spearman's rho over the two intensities in any group.
3. **The window variants** move the anchor window too. Varying only R4 would need a change to the engine.
4. **"Each term"** means every entry, including direction words and negators.

## Caveats

- **Few documents.** With about 15 documents, a single term can move a correlation a lot, and an era with fewer than 3 documents has none.
- **Undefined correlations.** A dropped term can leave a measure constant in a group, and the correlation is then undefined (n/a).

# Decisions

Every decision that shapes a result is the user's, made before the result it could bear
on and recorded in a tracked file. This page points to those records. The pipeline
stops at the human decision points listed in the [README](../README.md#human-decision-points)
until each is recorded.

## The decision log

[`notes/experiments/2026-10-18_decisions-before-freeze.md`](../notes/experiments/2026-10-18_decisions-before-freeze.md)
holds the decisions taken before the lexicon was frozen. They were recorded on
2026-10-18, with 13 dated amendments to 2026-10-19. Entries and amendments are never
rewritten; a later amendment changes an earlier one.

**The 16 decisions (2026-10-18):**

1. Condition nouns are excluded.
2. Hold words.
3. Tie rule.
4. Negation.
5. Direction words without a source.
6. Rate-setting terms are flagged `rate_term`.
7. Scoring scope is the body.
8. LM fixes.
9. FinBERT against LM agreement after the LM fixes.
10. Translation check dropped.
11. Sensitivity (held-out variants only after 09 has run and been logged).
12. Design choices 17 to 22 confirmed.
13. Missing PDFs.
14. The three drops with no recorded reason.
15. Order of registry entry.
16. Shock statements.

**The amendments:**

| amendment | recorded | what it settles |
|---|---|---|
| first | 2026-10-18 14:20 | the three drops closed; shock statements set; the repo substring problem |
| second | 2026-10-18 14:30 | the user's reasons for each entry; corrections; items settled by later specifications |
| third | 2026-10-18 16:20 | how held occurrences are judged in the R6 audit |
| fourth | 2026-10-18 16:42 | an impure hold word is dropped; one list of stated limitations |
| fifth | 2026-10-19 09:05 | H2's primary measure; the risk-family variant declared before any H2 result |
| sixth | 2026-10-19 09:22 | "extend" and "withdraw" dropped; blocked collocations for repo; the role convention |
| seventh | 2026-10-19 09:27 | rate collocations blocked; direction words dropped; "easing" one-way; "cut" and "downward" a limitation |
| eighth | 2026-10-19 09:35 | the R6 audit's rows, judgement, coverage, sampling and outputs |
| ninth | 2026-10-19 09:43 | "monetary" for operation terms; R6's purity calculation fixed before any judgement |
| tenth | 2026-10-19 10:05 | only NRB's own action or stance is judged y |
| eleventh | 2026-10-19 13:00 | other central banks not scored (S13); blocked collocations; the rupee anchor; "accommodative" dropped; "policy rate" kept |
| twelfth | 2026-10-19 13:10 | the last R6 remedies, then the freeze |
| thirteenth | 2026-10-19 14:10 | the derivation set pinned |

## Other decision records

| decision | record |
|---|---|
| The lexicon split, drawn once and never edited | [`2026-10-16_lexicon-split.md`](../notes/experiments/2026-10-16_lexicon-split.md) |
| Policy facts entered from NRB sources; `rate_status` for undefined rates; mp_2066_67 and mp_2068_69 added | [`2026-10-19_registry-facts.md`](../notes/experiments/2026-10-19_registry-facts.md), [`2026-10-19_registry-status-and-two-statements.md`](../notes/experiments/2026-10-19_registry-status-and-two-statements.md) |
| The "may" sample judged, and the month rule for lower-case "may" | [`2026-10-19_lm-fixes.md`](../notes/experiments/2026-10-19_lm-fixes.md) |
| The R6 worksheet judged | [`2026-10-19_r6-purity.md`](../notes/experiments/2026-10-19_r6-purity.md) |
| The lexicon frozen (`40b1dd07b762`, tag `lexicon-v1-frozen`) | [`2026-10-19_lexicon-freeze.md`](../notes/experiments/2026-10-19_lexicon-freeze.md) |
| The derivation set pinned to the seven statements read | [`2026-10-19_derivation-set-pinned.md`](../notes/experiments/2026-10-19_derivation-set-pinned.md) |
| The one held-out scoring | [`2026-10-20_stance-oos-heldout.md`](../notes/experiments/2026-10-20_stance-oos-heldout.md) |
| The four held-out "may" judged | [`2026-10-20_held-out-may.md`](../notes/experiments/2026-10-20_held-out-may.md) |
| Held-out variants allowed (decision 11), and the document scope run | [`2026-10-20_sensitivity-and-document-scope.md`](../notes/experiments/2026-10-20_sensitivity-and-document-scope.md) |
| Exploratory H2 analyses, planned before running and labelled as conceived after the H2 result | [`2026-10-20_exploratory-uncertainty.md`](../notes/experiments/2026-10-20_exploratory-uncertainty.md) |

The limitations that follow from these decisions are listed in
[`notes/limitations.md`](../notes/limitations.md).

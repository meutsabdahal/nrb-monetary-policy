# Stance scoring engine (step 3.3)

- **Date:** 2026-10-17. Spec amendment committed at 16:08:11 +0545 (`43a81d5`), before `src/nrbnlp/stance.py` existed; engine and tests written and run afterwards (tests run by 16:10 +0545).
- **Question:** Does `src/nrbnlp/stance.py` implement the scoring spec in `hawkish_dovish.yaml` (S1 to S10, with the G1 tests and the G3 guard), on synthetic sentences only?
- **Config hash:** `ad5b3fe7cb3f`. It changed from `b279749c7768` because a `stance` section was added, with `stance.lexicon` pointing to `data/stance_lexicon/hawkish_dovish.yaml`.

## Prompt versus committed spec

The step 3.3 prompt cited matching rules in "CLAUDE.md". There is no CLAUDE.md on this branch, and AGENTS.md has no matching rules. The user said to follow AGENTS.md when there is no CLAUDE.md, so the spec in `hawkish_dovish.yaml` is the only written matching rule.

The prompt conflicted with that spec on five points. The user chose "committed spec plus the prompt's additions":

| point | prompt | resolution |
|---|---|---|
| file layout | sections: hawkish, dovish, two_way_instruments, tightening_directions, easing_directions, anchors, blocked_collocations | committed `terms` list with role and polarity kept; the prompt's layout cannot express reverse two-way terms (amended R3) |
| direction words | consumed, fire once | adopted: S5 amended |
| matching order | two-way first, then one-way on remaining tokens | adopted: S3 amended; it also settles a form that is both a direction word and a one-way term |
| net stance | (h - d)/(h + d), secondary | adopted: S9 amended; computed from hit counts |
| negation, anchors | no negation; one shared monetary anchor list | committed S7 negation and per-term anchors kept |
| window | "12 tokens (config)" | read from R4 `window_tokens` in the lexicon file, which config names (`stance.lexicon`); S7 `negation_tokens` likewise |

The amendments (S3, S4, S5, S7, S9, G1) and the config pointer were committed as `43a81d5` before any engine code was written.

## Command

```
uv run pytest -q tests/test_stance.py
uv run pytest -q
make lint
```

## Result

- **`tests/test_stance.py`:** 30 tests, all pass, on synthetic sentences with a toy lexicon. They cover:
  - the prompt's five cases: "CRR decreased from 4 percent to 3 percent" scores dovish; "kept unchanged" scores nothing; "reduce risk" is blocked; "tightened" matches only if listed; a direction word never counts twice;
  - R4 at distance 12 scores and at 13 does not;
  - numbers are not tokens;
  - the nearest direction word wins;
  - equidistant up and down words cancel;
  - no direction word is taken across segments;
  - a direction word alone never scores;
  - a reverse two-way term scores the other way;
  - a one-way term scores alone;
  - "reverse repo" is not "repo";
  - a consumed direction word is not matched again as a one-way form;
  - anchors work within the window;
  - a negator at 3 tokens voids and at 4 does not;
  - negated hits are counted separately;
  - debris is never scored;
  - a segment counts once per polarity and can count for both;
  - net stance, and NaN without hits;
  - the committed lexicon loads with window 12, negation 3 and frozen false;
  - invalid entries are refused;
  - a form in two entries of one pass is refused;
  - held-out documents need a frozen lexicon (G3).
- **Full suite:** 201 tests pass. `ruff check` and `ruff format --check` are clean.
- **No corpus document was scored (G2).** The committed lexicon has no terms yet.

## What the module provides

- `load_lexicon(path)` / `lexicon_from_values(values)` read the terms, the R4 window, the S7 negation window, the freeze flag and a 12-character sha256 of the file. Every entry's role, polarity and forms are checked.
- `segment_hits(text, lexicon)` returns every hit in a segment, voided ones included, with term, form, role, stance, token position, direction word and distance.
- `document_scores(segments, lexicon)` takes `(text, is_prose)` pairs and returns:
  - prose_segments
  - hawkish and dovish segments, intensities and hits
  - negated_hits
  - net_stance
  - lexicon_sha256
- `guard_held_out(doc_ids, splits, lexicon)` raises `FreezeError` for lexicon_test documents unless the lexicon is frozen.

## Decision

The engine and its tests were committed at the user's request as `b67d70e` (16:11:31 +0545). The scoring script, which would write the per-document and per-hit tables (S9) and refuse to replace held-out scores made with a different lexicon (the rest of G3), is not written. Step 3.3 asked only for the module and its tests.

## Caveats (rule consequences shown on synthetic sentences; raised with the user, nothing changed)

1. **"The NRB raised the CRR and cut the SLR."** gives only one dovish hit, for the SLR. The CRR is equidistant (2 tokens) from "raised" and "cut", so under S5 it cancels, and the raise is lost.
2. **"The CRR was kept unchanged though other rates were raised."** scores the CRR hawkish ("raised", 8 tokens away). The spec has no hold words, so an unchanged instrument can pick up a direction word meant for something else within 12 tokens. The prompt's "kept unchanged" test passes only because that sentence has no direction word.
3. **"The CRR has not been raised."** is not voided. "has not" is not a sourced negator (open item 5), so it scores hawkish.
4. **Net stance and intensities use different bases.** Net stance is computed from hit counts, as the prompt's "(h - d)/(h + d)" reads, while the intensities count segments.
5. **Where the thresholds live.** AGENTS.md says to read thresholds from config. Here config holds the lexicon path, and the window values live in the rules file, as the user chose. Moving them into `config/config.yaml` would duplicate the 12 in R4's text.

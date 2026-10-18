# Lexicon split: seeded draw

- **Date:** 2026-10-16 (draw run at 10:18:53 +0545)
- **Question:** Which two statements from FY 2066/67 to 2075/76 join FY 2076/77 to 2082/83 in `lexicon_test`, and which remain in `lexicon_dev`?
- **Config hash:** `33e39826d77c` at the draw (seed and parameters written, lists not yet); `083956bb495a` after the lists were written.

## Command

```
uv run python scripts/02_splits.py
```

## Procedure

- `holdout_seed: 20261016` (the date of the draw), `test_from_fy: "2076/77"` and `holdout_draws: 2` were written to `config/config.yaml` before the draw ran. The draw ran once.
- Method: `random.Random(20261016).sample(pool, 2)`, where `pool` is `mp_2066_67` to `mp_2075_76` in chronological order (`nrbnlp.splits.draw_split`). Python 3.14.2.

## Result

- **Drawn into lexicon_test:** `mp_2068_69`, `mp_2074_75`
- **lexicon_dev (8):** mp_2066_67, mp_2067_68, mp_2069_70, mp_2070_71, mp_2071_72, mp_2072_73, mp_2073_74, mp_2075_76
- **lexicon_test (9):** mp_2068_69, mp_2074_75, mp_2076_77, mp_2077_78, mp_2078_79, mp_2079_80, mp_2080_81, mp_2081_82, mp_2082_83
- The lists were copied into `config/config.yaml`. Rerunning `scripts/02_splits.py` reports "config matches the seeded draw".
- Tests: 67 passed. On scratch copies of the config, adding a document to both sets failed both split tests, and swapping a drawn statement failed the seeded-draw test.

## Decision

The split is fixed and is not to be changed. Lexicon-derivation code calls `nrbnlp.splits.guard_lexicon_inputs` before reading anything.

## Caveats

- No PDF is on disk yet for `mp_2068_69` (drawn into lexicon_test) or `mp_2066_67` (lexicon_dev). Until they are obtained, lexicon_dev has 7 usable statements and lexicon_test 8. The split was not redrawn because of this.
- The split can only be reproduced with the same sampling code. A change to `draw_split` that alters its output makes `test_recorded_split_matches_its_seeded_draw` fail instead of silently changing the split.
- The guard checks document ids and column names only. It cannot see rate information written into other columns, such as the registry's `notes`, which `data/registry/README.md` asks to explain `rate_change_bp`. Lexicon derivation should not read `notes`.

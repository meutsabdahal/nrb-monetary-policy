# Corpus registry: generation and validation

- **Date:** 2026-10-16
- **Question:** Does the generated registry cover FY 2066/67 to 2082/83 with correct identifiers, fiscal years and PDF paths, and does the validator flag everything that must be fixed before later steps use it?
- **Config hash:** `3569202c9754` (first 12 hex characters of the SHA-256 of the parsed `config/config.yaml`; see `nrbnlp.config.Config.digest`)

## Command

```
uv run python scripts/01_registry.py
uv run python scripts/01b_validate_registry.py
uv run pytest
```

## Result

- `data/registry/corpus_registry.csv`: 17 rows, `mp_2066_67` to `mp_2082_83`, `fy_gregorian` 2009/10 to 2025/26. Only `doc_id`, `fy_bs`, `fy_gregorian`, `en_pdf` and `ne_pdf` are filled.
- PDFs: 15 of 17 present in each of `data/raw/en/` and `data/raw/ne/`. Missing in both languages:
  - 2066/67: `Monetary Policy for 09-10 (66-67).pdf`
  - 2068/69: `Monetary Policy for 11-12 (68-69).pdf`
- Validator: exit 1 with 140 problems, as expected for an unfilled registry. 136 are the 8 hand-entered columns (`release_date`, `governor`, `policy_rate`, `rate_type`, `rate_change_bp`, `rate_direction`, `rate_source`, `en_pages`) blank in all 17 rows. The other 4 are the missing PDFs.
- Rerunning the generator refused to replace the existing registry (exit 1).
- Tests: 53 passed.

## Decision

Registry is ready for hand entry of policy facts from NRB sources, each with its `rate_source`. The two missing statements need to be obtained. No later step reads the registry until `scripts/01b_validate_registry.py` exits 0.

## Caveats

- `fy_gregorian` uses a fixed offset of 57 years (the fiscal year starts on 1 Shrawan, in mid-July). It agrees with the BS and Gregorian years paired in all 15 raw file names. It has not been checked against an external calendar source.
- The validator checks completeness and internal consistency, not truth. It cannot tell whether a governor, date or rate is correct.
- `rate_change_bp` is ambiguous in a year whose `rate_type` differs from the previous year's. Record in `notes` how it was computed for such a year.
- Spreadsheet programs can turn `2066/67` or `2009/10` into dates on save. Edit those columns as text, and check the diff before committing.
- Run in a separate virtual environment synced from `uv.lock`, so the shared `.venv` was not modified.

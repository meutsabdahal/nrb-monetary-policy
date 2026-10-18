# Corpus registry

`corpus_registry.csv` has one row per annual monetary policy statement. `scripts/01_registry.py` generates it, policy facts are entered by hand from NRB sources, and `scripts/01b_validate_registry.py` must pass before any later step reads it.

## Note: rate_change_bp is ambiguous

`rate_change_bp` compares this statement's policy rate with an earlier rate, and that comparison is not always well defined:

- **`rate_type` changes.** If this year's `rate_type` differs from the previous year's (for example, `bank_rate` one year and `repo_rate` the next), the difference mixes two different instruments.
- **The rate moved between statements.** If the rate changed between two annual statements, the change can be measured from the previous statement or from the rate in force just before this one, and the two give different numbers.

In either case, write in `notes` what `rate_change_bp` was measured from, and cite the source in `rate_source`. Keep `rate_direction` consistent with the sign of the number entered; the validator checks that.

## Unavailable statements

`pdf_status` is `available`, the generator's default, or `unavailable`. A statement is unavailable when its PDFs cannot be found, and `pdf_status_reason` says why. mp_2066_67 and mp_2068_69 are unavailable: "no English or Nepali PDF found".

For an unavailable statement the validator:

- requires `pdf_status_reason`;
- allows `en_pdf`, `ne_pdf`, `en_pages` and every policy fact to be blank, and never checks the PDF paths;
- still checks any policy fact that is entered.

Every later script skips an unavailable statement and names it once in its output. If its `rate_change_bp` is entered, H1 still uses it as the previous statement's next rate change, because it is the following fiscal year's statement. Its blank `rate_type` never splits a rate_type era.

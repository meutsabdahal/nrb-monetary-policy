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

## How the policy facts were entered (2026-10-19)

- **Sources:** each value comes from the statement itself, in NRB's published English PDF, whose URL opens `rate_source`. The 15 PDFs in `data/raw/en/` are byte for byte the PDFs at those URLs (sha256 compared), so page numbers hold for both.
- **Pages:** `p.` is the PDF page (the viewer's page count), not the printed page number.
- **release_date:** the delivery date on the statement's cover, as printed there in Gregorian form, written YYYY-MM-DD.
- **governor:** the governor named on the cover as delivering it, without titles, checked against NRB's list of governors and their terms (https://www.nrb.org.np/about/, "NRB Governors over the years").
- **policy_rate and rate_type:** the rate the statement itself names as its policy rate, at its level right after the statement. Where the body says only "policy rate", the statement's own interest-rate table names it.
- **rate_change_bp:** measured from the rate in force just before the statement, including any mid-year change.
- **Cross-check:** each rate is compared with NRB's published "Structure of Interest Rates" table in the Quarterly Economic Bulletin for mid-July and the month after. The bulletin is cited at the end of `rate_source`.
- **en_pages:** the page count of the English PDF in `data/raw/en/` (pdfinfo).
- **notes:** the statement's own wording for the rate, and what the change was measured from where that needed a choice.

# Corpus registry

`corpus_registry.csv` has one row per annual monetary policy statement. `scripts/01_registry.py` generates it, policy facts are entered by hand from NRB sources, and `scripts/01b_validate_registry.py` must pass before any later step reads it.

## Note: rate_change_bp is ambiguous

`rate_change_bp` compares this statement's policy rate with an earlier rate, and that comparison is not always well defined:

- **`rate_type` changes.** If this year's `rate_type` differs from the previous year's (for example, `bank_rate` one year and `repo_rate` the next), the difference mixes two different instruments.
- **The rate moved between statements.** If the rate changed between two annual statements, the change can be measured from the previous statement or from the rate in force just before this one, and the two give different numbers.

In either case, write in `notes` what `rate_change_bp` was measured from, and cite the source in `rate_source`. Keep `rate_direction` consistent with the sign of the number entered; the validator checks that.

## rate_status: documented blanks

A rate cell may be blank only when `rate_status` documents why (decided by the user on 2026-10-19):

| rate_status | meaning | left blank |
|---|---|---|
| fixed | the statement sets a policy rate level, and its change is defined | nothing |
| no_fixed_rate | level and change undefined | policy_rate, rate_change_bp, rate_direction |
| change_undefined | level known, change undefined | rate_change_bp, rate_direction |

- `rate_status_reason` is required for no_fixed_rate and change_undefined.
- The validator refuses a blank that `rate_status` does not document. It also refuses a value entered in a cell that `rate_status` leaves undefined.
- H1 and the out-of-sample check skip a statement without a level in the level tests. H1 treats an undefined change as missing for the exploratory next-change test.
- **mp_2073_74** is no_fixed_rate: it names the two-week repo rate as its policy rate but sets it as the interbank rate plus 200 basis points, with no level (p. 11).
- **mp_2074_75** is change_undefined: its 5.0 is kept, but no fixed policy rate was in force before it. Its `rate_status_reason` notes the timing conflict between NRB's bulletin and the 2018/19 statement.

## Unavailable statements

`pdf_status` is `available`, the generator's default, or `unavailable`. A statement is unavailable when its PDFs cannot be found, and `pdf_status_reason` says why. mp_2066_67 and mp_2068_69 were unavailable ("no English or Nepali PDF found") until 2026-10-19, when their English and Nepali PDFs were downloaded from NRB's site (URLs in their `notes`). No statement is unavailable now; the rules below apply to any that is.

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

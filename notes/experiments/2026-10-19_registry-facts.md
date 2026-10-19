# Registry policy facts from the statements, cross-checked with NRB's rate data

- **Date:** 2026-10-19, after the lexicon freeze (`fc8ca44`, tag `lexicon-v1-frozen`).
- **Question:** for the 15 available statements, and mp_2068_69 if it can be sourced, what are the release date, the governor, the policy rate and its type, and the change and direction the statement announces? Each value is taken from the statement's own wording, with URL and page, and cross-checked against NRB's published interest-rate data and NRB's list of governors.
- **Config hash:** `b7b442d37fe6` (unchanged; the registry is not part of config).
- **Command:**
  - reading: `pdftotext` on the PDFs and `data/interim/*.en.txt`, page by page;
  - rendering two image tables with `pdftoppm`;
  - downloads of NRB's PDFs, bulletins and governors page with `curl`;
  - `uv run python scripts/01b_validate_registry.py`.

## Sources

- **The statements:**
  - Every one of the 15 local English PDFs has the same sha256 as NRB's PDF at the URL now in its `rate_source`, so their page numbers are NRB's.
  - NRB also publishes the English 2011/12 statement (`Monetary_Policy_in_English-2011-12_Report.pdf`, 66 pages), which is how mp_2068_69 is sourced.
  - That PDF is not in `data/raw`, and mp_2068_69 stays unavailable. It is a lexicon_test statement, so adding it to the corpus is the user's decision.
- **Governors:** NRB's "NRB Governors over the years" table at https://www.nrb.org.np/about/ gives these terms:
  - Yuba Raj Khatiwada, 22 March 2010 to 19 March 2015;
  - Chiranjibi Nepal, 22 March 2015 to 18 March 2020;
  - Maha Prasad Adhikari, 6 April 2020 to 5 April 2025;
  - Biswo Nath Poudel, from 20 May 2025.

  Every delivery date falls within the term of the governor the cover names.
- **NRB's rate data:** the "Structure of Interest Rates" table of NRB's Quarterly Economic Bulletin:
  - PDF issues for 2011 to 2018;
  - Excel issues, sheet 36, for 2020 to 2025.

  Each statement's rate was compared with the bulletin's values at mid-July and the following month(s).
- **Page check:** a script confirmed all 42 phrases cited from the statements on their stated PDF pages.

## Result

| doc_id | release_date | governor | policy_rate | rate_type | change_bp | direction | statement wording (pdf page) | NRB bulletin |
|---|---|---|---|---|---|---|---|---|
| mp_2067_68 | 2010-07-28 | Yuba Raj Khatiwada | 7.0 | bank_rate | 50 | hike | bank rate "increased to 7 percent from 6.5 percent" (p. 21) | 6.5 to 7.0 |
| mp_2068_69 | 2011-07-21 | Yuba Raj Khatiwada | 7.0 | bank_rate | 0 | hold | bank rate "kept unchanged at 7 percent" (p. 20) | 7.0, 7.0 |
| mp_2069_70 | 2012-07-25 | Yuba Raj Khatiwada | 8.0 | bank_rate | 100 | hike | "Bank rate is set at 8 percent for now" (p. 20); 7.0 before (Table 14, p. 52) | 7.0 to 8.0 |
| mp_2070_71 | 2013-07-21 | Yuba Raj Khatiwada | 8.0 | bank_rate | 0 | hold | "the bank rate, one of the policy rates, is kept unchanged at 8 percent" (p. 13) | 8.0, 8.0 |
| mp_2071_72 | 2014-07-18 | Yuba Raj Khatiwada | 8.0 | bank_rate | 0 | hold | bank rate for lender of last resort "kept unchanged at 8 percent" (p. 16) | 8.0, 8.0 |
| mp_2072_73 | 2015-07-23 | Chiranjibi Nepal | 7.0 | bank_rate | -100 | cut | "The bank rate, the policy rate for ... lender of last resort ..., is reduced ... to 7 percent" (p. 14) | 8.0 to 7.0 |
| mp_2073_74 | 2016-07-14 | Chiranjibi Nepal | open | repo_rate | open | open | "two weeks' repo rate will be taken as a policy rate", set at the interbank rate plus 200 basis points (p. 11) | no repo value |
| mp_2074_75 | 2017-07-09 | Chiranjibi Nepal | 5.0 | repo_rate | open | open | two-week repo rate as policy rate "fixed at 5 percent" (p. 11) | blank to 5.0 |
| mp_2075_76 | 2018-07-11 | Chiranjibi Nepal | 5.0 | repo_rate | 0 | hold | "two-week repo rate as the policy rate ... fixed at 5 percent" (p. 12) | 5.0, 5.0 |
| mp_2076_77 | 2019-07-24 | Chiranjibi Nepal | 4.5 | repo_rate | -50 | cut | "repo rate as the policy rate to 4.5 percent" (p. 13) | 5.0 to 4.5 |
| mp_2077_78 | 2020-07-17 | Maha Prasad Adhikari | 3.0 | repo_rate | -50 | cut | "Repo rate as the policy rate will be reduced from 3.5 percent to 3 percent" (p. 19) | 3.5 to 3.0 |
| mp_2078_79 | 2021-08-13 | Maha Prasad Adhikari | 3.5 | repo_rate | 50 | hike | "Repo rate as the policy rate will be revised from 3 percent to 3.5 percent" (p. 17) | 3.0 to 3.5 |
| mp_2079_80 | 2022-07-22 | Maha Prasad Adhikari | 7.0 | repo_rate | 150 | hike | "the policy rate to 7.0 percent" (p. 15); 5.5 since the mid-term review (pp. 24, 44) | 5.5 to 7.0 |
| mp_2080_81 | 2023-07-23 | Maha Prasad Adhikari | 6.5 | repo_rate | -50 | cut | "the policy rate has been reduced by 50 basis points to 6.5 percent" (p. 22); Table 7 "Fixed Repo Rate (Corridor)" (p. 48) | 7.0 to 6.5 |
| mp_2081_82 | 2024-07-26 | Maha Prasad Adhikari | 5.0 | repo_rate | -50 | cut | policy rate "reduced by 50 basis points ... to ... 5 percent" (p. 16); 5.5 since the first quarter review (p. 25); Table 7 "Fixed Repo Rate" (p. 42) | 5.5 to 5.0 |
| mp_2082_83 | 2025-07-11 | Biswo Nath Poudel | 4.5 | repo_rate | -50 | cut | "the policy rate has been reduced from 5.0 percent to 4.5 percent" (p. 17) | 5.0 to 4.5 |

- **Agreement with the bulletins:** NRB's bulletin agrees with the statement on every value entered.
- **Mid-year changes:** three changes are measured from a rate set mid-year, not from the previous statement's level:
  - mp_2077_78 from 3.5 (cut from 4.5 in spring 2020);
  - mp_2079_80 from 5.5 (mid-term review, February 2022);
  - mp_2081_82 from 5.5 (first quarter review, December 2023).
- **en_pages:** the PDF page counts, from 41 to 74.
- **The validator** (`01b`) reports 5 problems, all in the two open rows:
  - mp_2073_74: policy_rate, rate_change_bp and rate_direction;
  - mp_2074_75: rate_change_bp and rate_direction.

## Open: two statements the sources do not settle

1. **mp_2073_74 (2016/17).** The statement names the two-week repo rate as its policy rate (p. 11) but gives no level: the rate is "determine[d] ... by adding 200 basis points to the weighted average interbank rate". It keeps the bank rate, "applied for the purpose of lender of last resort", at 7 percent (p. 12). NRB's bulletin has no repo (corridor) value from mid-July 2016 to mid-June 2017, only the bank rate at 7.0.
2. **mp_2074_75 (2017/18).** The statement fixes the two-week repo rate, as the policy rate, at 5 percent (p. 11). Before it, no fixed policy rate was in force: the two-week repo auction rate stood "within the range of 4.8753 percent and 3.7223 percent" (p. 19). So there is no single rate in force just before to measure a change from.
   - NRB's bulletin shows 5.0 from mid-July 2017.
   - The 2018/19 statement (p. 8) says the revised corridor "came into opeartion in November 2017".

Nothing was entered for these cells; they wait for the user's decision.

## Decision

The sourced values are entered. The 5 open cells are left blank and raised with the user. No value was taken from memory or inferred from the year.

## Caveats

- **Pre-2016 rate_type is bank_rate in every case,** but the wording varies:
  - "one of the indicators of monetary policy stance" (2010/11);
  - "viewed as an indicator of ... monetary policy stance" (2011/12);
  - "one of the policy rates" (2013/14);
  - "the policy rate for the purpose of the lender of last resort" (2015/16).

  The 2012/13 and 2014/15 statements call no rate their policy rate. The bank rate is the only rate they set.
- **2023/24 and 2024/25** say only "policy rate" in the body. That it is the repo rate comes from each statement's own Table 7, which is an image, read from a rendered page.
- **The 2025/26 English cover** is dated August 2025 (the translation). The delivery date on p. 2, 11 July 2025, is entered.
- **The rate in force before mp_2069_70** (7.0) comes from the statement's Table 14 and the bulletin, since the text sets 8 percent without naming the previous rate.

## Addendum, 2026-10-19 (afternoon): mp_2066_67

mp_2066_67 became available after its English PDF was found on NRB's site (`2026-10-19_registry-status-and-two-statements.md`). Its facts were sourced the same way, shown to the user, and confirmed by the user as written.

| doc_id | release_date | governor | policy_rate | rate_type | change_bp | direction | rate_status | statement wording (pdf page) | NRB bulletin |
|---|---|---|---|---|---|---|---|---|---|
| mp_2066_67 | 2009-07-24 | Deependra Bahadur Kshetry | 6.5 | bank_rate | 0 | hold | fixed | the bank rate, "an ex ante indicator of the monetary policy", "kept unchanged at 6.5 percent for 2009/10" (p. 22); 6.5 since the circular of 3 October 2008 (p. 33); Table 14 lists it under "Policy Rates" (p. 63) | 6.5 at mid-July and mid-October 2009 (January 2011 issue, p. 48) |

- **Checks:**
  - The local PDF has the same sha256 as NRB's file.
  - The phrases cited on pp. 2, 22 and 33 were found on those pages.
  - NRB's governor list (https://www.nrb.org.np/about/, checked live) gives Kshetry January 15 to July 26, 2009.
  - The bulletin's bank rate, read with its columns aligned, is 6.5 from mid-October 2008 to mid-July 2010.
- **Governor overlap:** NRB's list also gives Bijaya Nath Bhattarai a term to January 30, 2010, which overlaps Kshetry's. The governor named on the cover is used, and the row's notes say so (the user's instruction).
- **Validator** (`scripts/01b_validate_registry.py`, config `5e80cc3a207a`): OK, no problem, 17 rows.

# Stance lexicon: inclusion rules, R2 amendment and candidate terms

- **Date:** 2026-10-17, 15:20 to 15:46 +0545
- **Question:** Which rules decide whether a term enters the hawkish-dovish lexicon, fixed before any term is chosen? Which candidate terms do sources outside the corpus give, each with a source and page?
- **Config hash:** `b279749c7768` (unchanged). No corpus document, development occurrence or rate data was read for any of this.

## Timeline and commits

| time (+0545) | commit | what |
|---|---|---|
| 15:26:27 | `904ad60` | Six inclusion rules in `data/stance_lexicon/hawkish_dovish.yaml`, empty term list. R6 threshold 0.9, set by the user before any term. |
| 15:27 to 15:35 | none | Apel and Blix Grimaldi (2012) and Shah et al. (2023) downloaded and transcribed into `candidates.yaml` (66 terms). Commit held at the user's request until the NRB source was in. |
| 15:39:25 | `8e867fe` | R2 restated by the user: NRB publishes no monetary policy glossary. Reason and new text in `2026-10-17_r2-amendment.md`. |
| 15:37 to 15:46 | none | NRB framework documents and the NRB Act downloaded; NRB instruments added and sorted; R2 mandate check. |
| 15:46:16 | `7c49ef7` | `candidates.yaml` committed: 88 terms, 123 source entries. |
| 15:53:06 | `0816c62` | Entry schema, scoring clauses S1 to S10 and safeguards G1 to G3 added to `hawkish_dovish.yaml` before any engine code. Details in `2026-10-17_stance-scoring-spec.md`. |
| 15:57:44 | `7b5742a` | R3 amended to admit reverse two-way instruments; refinancing facility reclassified as two-way reverse; credit ceilings dropped by the user. Details in `2026-10-17_r3-amendment.md`. |
| 15:58:57 | `8788a2a` | Open market operations and the interest rate corridor dropped by the user. Every NRB instrument now has a class; the "unsorted" class is removed from the legend. |
| 16:00:21 | `a341177` | "fund rate" dropped by the user (no NRB framework source under R2). The user's confirmation of every rule's `how` line recorded in `hawkish_dovish.yaml`. |
| 16:08:11 | `43a81d5` | Scoring spec amended with the step 3.3 prompt's additions (two passes, direction word used once, net stance secondary, the prompt's tests); `stance.lexicon` added to config. Before any engine code. |
| 16:11:31 | `b67d70e` | Stance engine `src/nrbnlp/stance.py` and 30 tests on synthetic sentences committed. No corpus document scored. Details in `2026-10-17_stance-engine.md`. |

## Command

No pipeline script. Downloads went to separate folders in the session scratchpad, text was extracted with `pdftotext` and pdfplumber, and `candidates.yaml` was written by a generator script from lists transcribed from the documents. The papers are not stored in the repository; `candidates.yaml` records each document's URL and sha256.

## Rules (`hawkish_dovish.yaml`)

R1 occurrence (at least 2 across the pooled development documents), R2 denotation (as amended in `8e867fe`), R3 monotonicity, R4 direction required (direction word within 12 tokens), R5 inherent direction, R6 sense purity (threshold 0.9). The rule statements are the user's own words. I added `how` lines that say how each rule is applied. The user confirmed all of them on 2026-10-17, before any term was chosen (recorded in the file, `a341177`):

- R1 counts whole-word matches, ignoring case, in the prose segments of all lexicon_dev documents together.
- The R4 window is on either side of the instrument, within the same segment.
- R6 purity is the share of a term's lexicon_dev prose occurrences read as the monetary sense, judged on every occurrence.

## Sources

| key | document | used for |
|---|---|---|
| `nrb_fifty_years_2005` | NRB (2005), *Nepal Rastra Bank in Fifty Years*, Part III: Macroeconomy. Chapters: Khatiwada, Monetary Policy (from p. 279); Shrestha, Open Market Operations (from p. 399); N. B. Thapa, Interest Rate (from p. 417). | NRB instruments to about 2005 (printed page numbers) |
| `thapa_2015` | Thapa, N. B. (2015), *Review of Nepalese Monetary Policy Framework*, presentation, NRB Research Department, 17 December 2015 | NRB instruments in 2015 (slide numbers) |
| `dhakal_timsina_2020` | Dhakal, N. K. and Timsina, M. P. (2020), NRB Working Paper No. 49, March 2020 | the same set, plus the interest rate corridor |
| `nrb_act_2002` | Nepal Rastra Bank Act, 2058 (2002), consolidated English version, section 4 | the R2 mandate test |
| `apel_blix_grimaldi_2012` | Sveriges Riksbank Working Paper No. 261, April 2012 | nouns and directional adjectives (appendix p. 17); loosening and tightening (p. 8) |
| `shah_et_al_2023` | ACL 2023 Long Papers, pp. 6664-6679 | Table 1 dictionary (p. 6665, after Gorodnichenko, Pham and Talavera 2021); hawkish and dovish definitions (section 3.3, p. 6667); key words (Table 10, p. 6676) |

## Result

### NRB instruments, sorted as the user set before step 3.3

| term | class | sources (printed form) |
|---|---|---|
| bank rate | two-way | Shah Table 1, p. 6665; Fifty Years III Khatiwada p. 280; WP 49 p. 1 "Bank Rate" |
| cash reserve ratio | two-way | Fifty Years III Khatiwada p. 280; Thapa 2015 slide 4 "CRR"; WP 49 p. 5 "CRR" |
| policy rate | two-way | Fifty Years III N. B. Thapa p. 424 "monetary policy rate"; Thapa 2015 slide 18 |
| refinance rate | two-way | Fifty Years III Khatiwada p. 280 |
| statutory liquidity requirement | two-way | Fifty Years III Khatiwada p. 285 "statutory liquidity requirement (SLR)"; Thapa 2015 slide 4 "SLR"; WP 49 p. 5 "SLR" |
| outright purchase | injects liquidity | Fifty Years III Shrestha p. 403 "outright purchases of treasury bills"; Thapa 2015 slide 4 "purchase"; WP 49 p. 5 "purchase of government/NRB securities" |
| repo | injects liquidity | Fifty Years III Shrestha p. 403 "repurchase agreements (repo)"; Thapa 2015 slide 4 "repo ... auctions"; WP 49 p. 5 "repo ... auctions" |
| standing liquidity facility | injects liquidity | Fifty Years III Shrestha p. 404; Thapa 2015 slide 4 "SLF"; WP 49 p. 5 "SLF" |
| deposit collection | absorbs liquidity | Thapa 2015 slide 4 "deposit collection auction"; WP 49 p. 5 "deposit collection auction" |
| nrb bonds | absorbs liquidity | Thapa 2015 slide 4 "NRB bonds"; WP 49 p. 5 "NRB bonds" |
| outright sale | absorbs liquidity | Fifty Years III Shrestha p. 403 "outright sale of the treasury bills"; Thapa 2015 slide 4 "sale"; WP 49 p. 5 "sale ... of government/NRB securities" |
| reverse repo | absorbs liquidity | Fifty Years III Shrestha p. 403 "reverse repurchase agreements (reverse repo)"; Thapa 2015 slide 4 "reverse repo auctions"; WP 49 p. 5 "reverse repo auctions" |
| refinancing facility | refinancing facility | Thapa 2015 slide 4 "refinancing facilities"; WP 49 p. 5 "refinancing facilities" |
| credit ceilings | unsorted | Fifty Years III Khatiwada p. 280 "credit limits / ceilings" |
| interest rate corridor | unsorted | WP 49 p. 5 "Interest Rate Corridor" |
| open market operations | unsorted | Fifty Years III Khatiwada p. 280; Thapa 2015 slide 4 "OMOs"; WP 49 p. 5 |

The documents also support the inject or absorb direction in their own words. Part III p. 403: liquidity is increased "through outright purchases of treasury bills or through repurchase agreements (repo)" and decreased "through outright sale of the treasury bills or through reverse repurchase agreements (reverse repo)". P. 404: the SLF is provided to commercial banks "to meet their short-term liquidity requirement". WP 49 p. 5: "deposit collection auction, NRB bonds are used to mop up excess liquidity".

### Directional words from the papers

- Word lists: Apel and Blix Grimaldi appendix (11 nouns, 10 adjectives, p. 17) and Shah Table 1 (56 words in panels A1, B1, A2, B2, C).
- Classifications beyond the lists, added because the user named "tightening, accommodative, inflationary pressure" as examples:
  - tightening (hawkish): Apel p. 8; Shah section 3.3, p. 6667.
  - loosening (dovish): Apel p. 8.
  - easing (dovish): Shah section 3.3, p. 6667. It is also in Table 1, panel B2.
  - inflationary pressure: Apel p. 8, note 11. It is given only as an example of a compound found by `inflation*`, and the paper states no direction for it.
  - accommodative and maximum employment (dovish), sustained growth (hawkish), and price stability (listed under both): Shah Table 10, p. 6676.
  - Table 10's neutral words (mixed, moderate, reaffirmed) are not candidates.

### R2 mandate check

NRB Act s. 4(1) sets three objectives: (a) monetary and foreign exchange policies to keep prices and the balance of payments stable, for economic stability and sustainable development of the economy; (b) access to financial services and stability of the banking and financial sectors; (c) a secure, healthy and efficient payment system. (d) and (e) are deleted.

**Fail R2:** employment, unemployment, job market, maximum employment. Their direction comes from the Fed's employment mandate, and the Act has no employment objective. The reason is recorded on each term in `candidates.yaml`.

The check was limited to employment wording, as the user asked. No other term has an R2 result yet.

### Counts and verification

- 88 terms and 123 source entries. By source: Shah 62, Apel and Blix Grimaldi 24, WP 49 13, Fifty Years III 12, Thapa 2015 12.
- 66 terms from the two papers' word lists were found in the extracted text of their source.
- All 37 NRB source entries were found on the page or slide they cite.
- The 9 added directional entries were found on their cited pages.

### Registry check (requested with the corridor correction)

- WP 49 p. 5 says "NRB has introduced Interest Rate Corridor in 2016". That matches the user's correction.
- The registry's `rate_type` is blank in all 17 rows, as are `policy_rate` and every other policy fact, so there is nothing to check it against yet.
- The earlier "around 2019" date is not recorded anywhere in this branch.

## Decision

- Rules committed first (`904ad60`). R2 was amended (`8e867fe`) before R1 had run and before any development occurrence was read.
- Candidates committed (`7c49ef7`). R1 and R6 have not been applied to any term. Step 3.4 has not started.

## Open items for the user

The current, complete list is `2026-10-17_open-before-step-3.3.md`.

1. **Unsorted instruments: resolved.** The user dropped all three instruments their sort did not cover: credit ceilings (`7b5742a`), open market operations and the interest rate corridor (`8788a2a`). All three stay in `candidates.yaml` as a record, marked "dropped by the user on 2026-10-17, before step 3.3". The directional parts of open market operations (repo, reverse repo, outright purchase and sale, standing liquidity facility) remain one-way candidates. No reason for the drops is recorded here; the methods chapter needs the user's reason.
2. **Policy rate has a weak source.** None of the three NRB documents names a policy rate as an instrument in use. Part III p. 424 says the penal SLF rate "is likely to be the monetary policy rate" if the bank rate is abolished. Thapa (2015) slide 18 lists "the policy rate/corridor/floor/ceiling approach" as a topic for discussion. WP 49 p. 3 mentions policy rates only for central banks in general. A later NRB framework source would be needed to cite it as an instrument.
3. **Fed instruments without an NRB source: resolved.** Shah's "fund rate" names no NRB instrument in any of the three documents, and under the new R2 an instrument needs an NRB framework source. After this was flagged, the user dropped it (`a341177`). It stays in `candidates.yaml` marked "dropped by the user on 2026-10-17, before step 3.3".
4. **Acronyms and variants.** CRR, SLR, SLF and OMO, and plurals, are kept under `printed`. Which forms R1 matches must be fixed before R1 runs.
5. **Term names.** "statutory liquidity requirement" follows Part III's spelling; the user calls it SLR (ratio). "outright purchase" and "outright sale" follow Part III; Thapa (2015) and WP 49 print only "purchase" and "sale".
6. **The `how` lines: resolved.** The user confirmed them on 2026-10-17 (`a341177`).

## Caveats

- Apel and Blix Grimaldi searched Swedish text; "cyclical position" (konjunktur) and "development" (utveckling) are approximate translations (their note 11).
- Shah's Table 1 is Gorodnichenko et al.'s dictionary, and its A2 and B2 words take their direction from the noun panel they meet. "tighten" is in A2, with the same panel as "cut".
- Shah's panel C (negations) is listed for completeness; it is not a stance term.
- Fifty Years Part III is an edited volume, so each entry names the chapter author.

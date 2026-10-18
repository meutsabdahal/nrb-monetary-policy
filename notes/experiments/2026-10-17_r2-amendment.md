# Rule amendment: R2 cites named sources instead of NRB's glossary

- **Date:** 2026-10-17
- **Question:** R2 checked each term against "NRB's glossary". Can that be cited, and if not, what replaces it?
- **Config hash:** `b279749c7768` (unchanged).

## Command

None. Edit to `data/stance_lexicon/hawkish_dovish.yaml`, committed as `8e867fe` (15:39:25 +0545).

## Result

NRB publishes no monetary policy glossary. A search of nrb.org.np found glossaries only inside IT, cheque and payment-system documents, and the user's own search found none. The user wrote "NRB's glossary" into R2 without checking that one existed, so R2 pointed at a source that cannot be cited.

New R2, as given by the user: a term must name a monetary policy action, instrument or condition, with a cited source: NRB's framework documents for instruments and operations, or Apel and Blix Grimaldi (2012) and Shah et al. (2023) for directional words. A term whose meaning comes from another central bank's mandate, such as Fed employment wording, fails unless the NRB Act's objectives support it. NRB's own usage is tested by R1 and R6.

The NRB framework documents:

- Khatiwada, Y. R. (2005), "Monetary Policy", in *Nepal Rastra Bank in Fifty Years*, Part III: Macroeconomy (from p. 279). Instruments to about 2005.
- Thapa, N. B. (2015), *Review of Nepalese Monetary Policy Framework*, presentation, NRB Research Department, 17 December 2015.
- Dhakal, N. K. and Timsina, M. P. (2020), *Assessing the Effectiveness of Operating Target of Monetary Policy in Nepal*, NRB Working Paper No. 49, March 2020.

## Decision

R2 amended and committed before step 3.4. This comes before any result: R1 has not run, no development occurrence has been read, and no corpus document has been opened for the lexicon. The only lexicon work so far is the rules commit (`904ad60`) and the uncommitted `candidates.yaml` with 66 terms from the two papers. No other rule changed; R6 stays at 0.9.

## Caveats

- The glossary wording stands in commit `904ad60`; the methods chapter should report the amendment and its date.
- Whether NRB uses a term, and in which sense, now rests entirely on R1 and R6 in the development documents.

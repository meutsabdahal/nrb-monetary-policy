# Agreement between instruments

- Written 2026-10-19 08:57 +0545 by scripts/12_agreement.py; config `7b93d71396cc`.
- Top 3 documents per comparison, 10 sentences per instrument; full text in `reports/agreement_sentences.csv`.
- Scoring scope: body (nrbnlp.scope; scoring_scope in config).
- **No instrument is ground truth, FinBERT included.** A disagreement means two instruments order a document differently, not that either is wrong.
- Every p-value is diagnostic only: a handful of yearly statements.
- Drivers are the sentences moving each instrument's value furthest toward where that instrument places the document, measured from the instrument's mean over the documents compared; a document's contributions sum to its distance from it.

## finbert_score_vs_net_stance

Not run: the stance lexicon is not final (terms and frozen: true).

## finbert_score_vs_net_stance_excluding_rate_terms

Not run: the stance lexicon is not final (terms and frozen: true).

## finbert_neutral_vs_lm_uncertainty

15 documents. Pearson r -0.719 (p 0.003, diagnostic); Spearman rho -0.714 (p 0.003, diagnostic). 

Ranks of lm_uncertainty are reversed for the gaps, following the sign of Spearman's rho.

| doc_id | finbert_neutral_share | rank | lm_uncertainty | rank | aligned rank | gap |
|---|---|---|---|---|---|---|
| mp_2072_73 | 0.5176 | 7 | 0.0026 | 3 | 13 | -6 |
| mp_2074_75 | 0.6452 | 12 | 0.0042 | 10 | 6 | +6 |
| mp_2082_83 | 0.4792 | 3 | 0.0039 | 7 | 9 | -6 |

Reference (mean over the documents): finbert_neutral_share 0.5563, lm_uncertainty 0.0039.

### mp_2072_73: finbert_neutral_share, sentences that lower it most

| # | seg_id | section | contribution | sentence |
|---|---|---|---|---|
| 1 | 197 | Stance of Monetary Policy | -0.00178 | However, there is a possibility of further widening trade deficit due to higher imports for reconstruction. |
| 2 | 133 | Financial Market | -0.00178 | The NEPSE index, on y-o-y basis, decreased by 7.2 percent to 961.2 points in mid-July 2015 from the level of 1036.1 points a year ago. |
| 3 | 87 | Domestic Economic Situation | -0.00178 | It had depreciated by 0.9 percent in the corresponding period of the previous year. |
| 4 | 15 | Background | -0.00178 | The growth contraction is attributed to the fall in the production of major crops owing to unfavorable weather, and a slowdown in the production and service sector activities in the aftermath of the earthquake. |
| 5 | 117 | Financial Market | -0.00178 | Likewise, NPL of finance companies decreased to 13.85 percent in mid-June 2015 from 14.33 percent in mid-July 2014. |
| 6 | 22 | Background | -0.00178 | The Nepalese currency remained slightly weaker against the USD and other convertible currencies in the later part of the year. |
| 7 | 156 | Monetary Situation | -0.00178 | Claims on the private sector increased by 18.5 percent (Rs. 212.41 billion) to Rs. 1363.24 billion in the review period compared to a growth of 16.5 percent (Rs. 160.53 billion) in the corresponding period of the prev... |
| 8 | 51 | Domestic Economic Situation | -0.00178 | The GDP growth remained lower in 2014/15 compared to the previous year because of the contraction in the growth rate of agriculture sector due to delayed monsoon and the negative impact of the April 25 earthquake and ... |
| 9 | 18 | Background | -0.00178 | Despite the widening trade deficit, the balance of payments (BOP) surplus stood at a higher level than expected. |
| 10 | 40 | World Economic Outlook | -0.00178 | Similarly, economic growth rate in low income countries is projected to contract in 2015. |

### mp_2072_73: lm_uncertainty, sentences that lower it most

| # | seg_id | section | contribution | sentence |
|---|---|---|---|---|
| 1 | 8 | Background | -0.00004 | A number of situation easing measures such as the simplified provision of computing the reserve requirement, interest free refinancing facility to banks and financial institutions (BFIs) aimed at promoting the housing... |
| 2 | 262 | Financial Sector Reform, Regulation and Supervision | -0.00003 | These areas include 114 Village Development Committees and 4 municipalities of Parsa, Bara, Rautahat, Sarlahi, Mahottari, Dhanusha, Siraha and Saptari districts adjoining the southern border having relatively high sev... |
| 3 | 323 | Foreign Exchange Management | -0.00003 | The tour operator can request up to USD 500 for such exchange facilities to make payment in Tibet by incorporating the VAT invoice of certain expenses made by the tourists in the Nepalese hotel and the proof of the tr... |
| 4 | 265 | Financial Sector Reform, Regulation and Supervision | -0.00002 | In order to assist the campaign of opening ‘at least one bank account for each household’ announced in the government’s budget and the provision of cash transfer by the state through the bank account, the mapping of t... |
| 5 | 311 | Micro Finance and Financial Literacy | -0.00002 | In context of the large number of illiterate people residing in rural areas and having low financial literacy, necessary coordination will be made with GoN and other stakeholders to gradually include the content of fi... |
| 6 | 31 | Background | -0.00002 | This policy is formulated on the basis of the analysis of the overall economic and financial situation, internal and external economic outlook, economic challenges emanating from the earthquake, implementation status ... |
| 7 | 220 | Operating Instruments | -0.00002 | Considering the adverse effects from prevailing excess liquidity and higher demand arising from post-disaster reconstruction efforts, the existing provision of mandatory cash reserve ratio of 6 percent for "A" class, ... |
| 8 | 264 | Financial Sector Reform, Regulation and Supervision | -0.00002 | The coverage of the productive sector loan has been expanded by including the loans granted to the organized institutions should they operate public city transport services in the major cities namely Biratnagar, Janak... |
| 9 | 307 | Micro Finance and Financial Literacy | -0.00002 | A draft of the Act for the establishment of a strong institution regulating and supervising the increasing number of saving and credit cooperatives, and micro credit institutions will be submitted to the government, a... |
| 10 | 226 | Operating Instruments | -0.00002 | Under this provision, a loan up to Rs. 2.5 million to inside Kathmandu valley residents and up to Rs. 1.5 million to outside valley residents at a 2 percent concessional interest rate for constructing or repairing hou... |

### mp_2074_75: finbert_neutral_share, sentences that raise it most

| # | seg_id | section | contribution | sentence |
|---|---|---|---|---|
| 1 | 312 | Regulation and Supervision | +0.00130 | Effective from 16 July 2017, transactions above Rs. 1 million and above should be carried out through account payee cheques. |
| 2 | 250 | Financial Sector Reform | +0.00130 | Various offices of this Bank outside the Kathmandu Valley will be made responsible for conducting central banking functions, unless other provisions are made, in the context of implementing federalism. |
| 3 | 249 | Financial Sector Reform | +0.00130 | The share investment of this Bank at various organized institutions will be gradually divested. |
| 4 | 315 | Regulation and Supervision | +0.00130 | Credit Information Bylaws 2059 has the provision to share credit information to BFIs with or without fee. |
| 5 | 251 | Financial Sector Reform | +0.00130 | Central banking functions for state number 1 will be carried out by Biratnagar Office, state number 2 by Janakpur and Birgunj Office considering the districts under the existing provision, state number 3 by Central Of... |
| 6 | 91 | Liquidity Management and Interest Rate | +0.00130 | The liquidity injection consists of various instruments of open market operation, standing liquidity facility (SLF) and foreign exchange intervention. |
| 7 | 337 | Microfinance and Financial Customer Protection | +0.00130 | Guidelines will be formulated for the valuation, acceptance and auctioning of the borrower's collateral, which banks usually ask for lending. |
| 8 | 328 | Microfinance and Financial Customer Protection | +0.00130 | Microfinance institutions (MFIs) will be required to consolidate various funds created for the protection of customers and utilize such funds only after developing a guideline. |
| 9 | 334 | Microfinance and Financial Customer Protection | +0.00130 | A provision will be made to designate at least the senior manager or higher level official at the 'Information and Grievance Hearing Desk' of the BFIs. |
| 10 | 202 | Economic and Monetary Targets | +0.00130 | This aligns with the budget of the GoN and considers the aggregate demand arising from the targeted economic growth and inflation. |

### mp_2074_75: lm_uncertainty, sentences that raise it most

| # | seg_id | section | contribution | sentence |
|---|---|---|---|---|
| 1 | 26 | Global Economic Outlook | +0.00043 | However, slow productivity growth and inward looking policies in advanced economies could possibly have downside risks to emerging market and least developed countries. |
| 2 | 257 | Macroprudential Regulation | +0.00042 | There has been continuity in the provision requiring banks to maintain an additional counter cyclical buffer (CCB) up to 2.5 percent of total risk weighted assets to minimize the adverse impact of pro-cyclicality and ... |
| 3 | 302 | Regulation and Supervision | +0.00028 | A directive on Environmental and Social Risk Management will be issued mentioning the procedures, which BFIs need to follow for risk management. |
| 4 | 311 | Regulation and Supervision | +0.00028 | The existing provision to conduct any transaction above Rs. 3 million through bank cheque in order to reduce the risk from cash transactions has been revised. |
| 5 | 254 | Macroprudential Regulation | +0.00028 | NRB has been implementing macro prudential measures in order to minimize the procyclical behavior of BFIs and the risks in the economy that may arise from their inter-linkages. |
| 6 | 120 | Implementation Status of the Financial Programs | +0.00014 | Macroprudential measures were used to correct such anomaly. |
| 7 | 305 | Regulation and Supervision | +0.00014 | In addition, early warning system will be improved for systemic risk analysis. |
| 8 | 331 | Microfinance and Financial Customer Protection | +0.00014 | The guideline relating to the service fee for the protection of financial customer will be revised. |
| 9 | 214 | Operating Target and Instrument of Monetary Policy | +0.00014 | It is expected that this revision in interest corridor arrangement will help in minimizing interest rate volatility. |
| 10 | 207 | Operating Target and Instrument of Monetary Policy | +0.00014 | The interest rate corridor system (IRC), which has been in operation since 2016/17, is revised in a timely manner. |

### mp_2082_83: finbert_neutral_share, sentences that lower it most

| # | seg_id | section | contribution | sentence |
|---|---|---|---|---|
| 1 | 17 | Background | -0.00210 | Economic growth has improved compared to the previous year, along with the expansion of sub-sectors which were in contraction over the last two years. |
| 2 | 170 | Monetary and Financial Sector | -0.00210 | Interest rates on deposits and loans have been declining as the BFIs have adequate liquidity. |
| 3 | 97 | Global Economic Situation and Outlook | -0.00210 | Although global inflation is declining, the IMF has cautioned upward risks to prices due to persistent geopolitical tensions and restrictive trade policies. |
| 4 | 132 | Inflation | -0.00210 | Inflation has notably improved due to increased domestic agricultural production, declining inflation in India, stabilized crude oil prices in the international market, and a smooth domestic supply chain. |
| 5 | 16 | Background | -0.00210 | Foreign exchange reserve has up surged due to elevated level of remittance inflows, increase in tourist arrivals, and an upsurge in exports. |
| 6 | 142 | External Sector | -0.00210 | During this period, the number of Nepalese going abroad for foreign employment (both new and renewal) increased by 11.4 percent to 760,391, compared to the same period of the previous year. |
| 7 | 12 | Background | -0.00210 | On the price front, the International Monetary Fund (IMF) analyses that global inflation is gradually improving and returning to the pre-COVID levels. |
| 8 | 190 | Basis for the Monetary Policy Stance | -0.00210 | However, despite abundant liquidity and low interest rates, credit flow has not increased as expected. |
| 9 | 134 | Inflation | -0.00210 | Indian inflation, which directly influences Nepal’s inflation, is projected to gradually decline to around 3.7 percent in the coming year. |
| 10 | 139 | External Sector | -0.00210 | As a result, the trade deficit increased by 6.3 percent to Rs. 1397.23 billion. |

### mp_2082_83: lm_uncertainty, sentences that raise it most

| # | seg_id | section | contribution | sentence |
|---|---|---|---|---|
| 1 | 195 | Basis for the Monetary Policy Stance | +0.00030 | Despite low inflation and adequate foreign exchange reserves, a continuous assessment of risks is necessary that arises from factors like geopolitical tensions, trade tensions and fluctuations in crude oil prices. |
| 2 | 66 | Implementation of Other Key Policy Measures | +0.00015 | The risk weight for margin-type loans has been reduced from 125 percent to 100 percent. |
| 3 | 76 | Implementation of Other Key Policy Measures | +0.00015 | To facilitate hedging against foreign exchange risk, “Nepal Rastra Bank Swap Transaction Regulation, 2024” has been issued. |
| 4 | 133 | Inflation | +0.00015 | Inflationary pressures subdued in recent months, and a favorable monsoon may contribute to lower food prices. |
| 5 | 265 | Regulation and Supervision | +0.00015 | The procedure to calculate the base rate of the BFIs will be revised to make it more realistic. |
| 6 | 275 | Microfinance | +0.00015 | The existing provision of directed lending, including deprived sector lending by the BFIs will be reviewed and revised. |
| 7 | 296 | Payment System | +0.00015 | The inspection and supervision process of institutions involved in the payment-related transactions will be made risk-based. |
| 8 | 150 | External Sector | +0.00015 | The foreign exchange reserve maintained during this period is sufficient to cover approximately 14.7 months of merchandise and services imports. |
| 9 | 116 | Real Sector | +0.00015 | The successful completion of these projects is anticipated to enhance industrial and service sector capacities, thereby fostering the economic activities. |
| 10 | 251 | Regulation and Supervision | +0.00015 | Guidelines on the Internal Liquidity Adequacy Assessment Process (ILAAP) will be issued to strengthen liquidity risk management of commercial banks. |

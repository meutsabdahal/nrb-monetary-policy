# Agreement between instruments

- Written 2026-10-20 08:57 +0545 by scripts/12_agreement.py; config `5e80cc3a207a`.
- Top 3 documents per comparison, 10 sentences per instrument; full text in `reports/agreement_sentences.csv`.
- Scoring scope: body (nrbnlp.scope; scoring_scope in config).
- **No instrument is ground truth, FinBERT included.** A disagreement means two instruments order a document differently, not that either is wrong.
- Every p-value is diagnostic only: a handful of yearly statements.
- Drivers are the sentences moving each instrument's value furthest toward where that instrument places the document, measured from the instrument's mean over the documents compared; a document's contributions sum to its distance from it.

## finbert_score_vs_net_stance

Stance version: all_terms.

17 documents. Pearson r -0.131 (p 0.617, diagnostic); Spearman rho -0.279 (p 0.277, diagnostic). 

Ranks of net_stance are reversed for the gaps, following the sign of Spearman's rho.

| doc_id | finbert_score | rank | net_stance | rank | aligned rank | gap |
|---|---|---|---|---|---|---|
| mp_2075_76 | 0.1152 | 1 | -0.3333 | 7 | 11 | -10 |
| mp_2072_73 | 0.2086 | 11 | 0.3333 | 15.5 | 2.5 | +8.5 |
| mp_2078_79 | 0.2572 | 16 | -0.2000 | 10.5 | 7.5 | +8.5 |

Reference (mean over the documents): finbert_score 0.1924, net_stance -0.1967.

### mp_2075_76: finbert_score, sentences that lower it most

| # | seg_id | section | contribution | sentence |
|---|---|---|---|---|
| 1 | 123 | Financial Sector Strengthening | -0.00682 | Though the number of development banks and finance companies has significantly come down after the introduction of paid-up capital increment plan, the number of commercial banks has not come down as expected. |
| 2 | 172 | Monetary Management | -0.00623 | A provision will be made for all the BFIs to maintain cash reserve ratio (CRR) at 4 percent from 2018/19, down from the existing 6 percent for commercial banks, 5 percent for development banks and 4 percent for financ... |
| 3 | 174 | Monetary Management | -0.00544 | Statutory Liquidity Ratio (SLR) will be reduced from 12 percent to 10 percent for commercial banks, from 9 percent to 8 percent for development banks, and from 8 percent to 7 percent for finance companies. |
| 4 | 121 | Financial Sector Strengthening | -0.00534 | There has been a marked decline in the number of BFIs since mid-July 2015 when the policy provision for significant paid-up capital hike was introduced. |
| 5 | 122 | Financial Sector Strengthening | -0.00494 | During the last three years, the number of commercial banks has come down to 28 from 30, development banks to 33 from 76 and finance companies to 25 from 48. |
| 6 | 56 | Review of Economic Situation | -0.00471 | The overall balance of payments that had remained in surplus in 2016/17 by Rs. 82.11 billion turned negative by Rs. 4.34 billion in eleven months of 2017/18. |
| 7 | 143 | Monetary Policy Stance | -0.00461 | The expansion of aggregate demand from the expenditure of local, state and federal governments in course of achieving the targeted growth rate and the increase in petroleum prices in the international market are likel... |
| 8 | 113 | Financial Sector Strengthening | -0.00447 | Under such provision, 25 out of 28 commercial banks have met the minimum paid up capital requirement of Rs.8 billion, 2 commercial banks are in the process of complying with the requirement and one commercial bank may... |
| 9 | 55 | Review of Economic Situation | -0.00409 | A modest growth in remittance inflow coupled with mounting trade deficit has resulted in an upsurge of current account deficit. |
| 10 | 175 | Monetary Management | -0.00404 | The bank rate, applied for the purpose of lender of last resort (LOLR) facility, has been reduced to 6.5 percent from 7 percent. |

### mp_2075_76: net_stance, sentences that lower it most

| # | seg_id | section | contribution | sentence |
|---|---|---|---|---|
| 1 | 84 | Review of 2017/18 Monetary Policy | -0.26776 | During the period, it has provided standing liquidity facility of Rs. 38.33 billion to the BFIs. |
| 2 | 174 | Monetary Management | -0.26776 | Statutory Liquidity Ratio (SLR) will be reduced from 12 percent to 10 percent for commercial banks, from 9 percent to 8 percent for development banks, and from 8 percent to 7 percent for finance companies. |

### mp_2072_73: finbert_score, sentences that raise it most

| # | seg_id | section | contribution | sentence |
|---|---|---|---|---|
| 1 | 16 | Background | +0.00398 | Inflation remained moderate in the review year due to the decline in the price of the petroleum products, improvement in the neighboring country’s price level, and the efforts of this bank to keep the monetary aggrega... |
| 2 | 94 | Financial Market | +0.00380 | Despite the decline in the number of BFIs due to merger and acquisition, financial access has been widened due to branch expansion as well as an expansion of some products such as mobile banking and branchless banking. |
| 3 | 302 | Micro Finance and Financial Literacy | +0.00373 | Group members who have been using deprived sector lending from the MFIs for the last two years and categorized as good borrowers will be entitled to borrow up to Rs. 300,000, up from the existing limit of Rs. 200,000. |
| 4 | 168 | Monetary Situation | +0.00371 | Likewise, credit to the wholesale and retail trade sector increased by Rs. 46.17 billion (18.9 percent); construction sector by Rs. 32.72 billion (27.4 percent) and the transportation, communication and public service... |
| 5 | 331 | Foreign Exchange Management | +0.00363 | The limit of the exchange facility in INR to the Indian transport companies, which transport goods from India to Nepal or from Nepal to India and third countries, will be increased to INR 75,000; from the existing INR... |
| 6 | 264 | Financial Sector Reform, Regulation and Supervision | +0.00362 | The coverage of the productive sector loan has been expanded by including the loans granted to the organized institutions should they operate public city transport services in the major cities namely Biratnagar, Janak... |
| 7 | 160 | Monetary Situation | +0.00351 | Loans and advances of BFIs increased by 15.3 percent (Rs. 200.78 billion) to Rs. 1514.11 billion in the eleven months of 2014/15 compared to a growth of 13.2 percent (Rs. 151.15 billion) in the corresponding period of... |
| 8 | 156 | Monetary Situation | +0.00338 | Claims on the private sector increased by 18.5 percent (Rs. 212.41 billion) to Rs. 1363.24 billion in the review period compared to a growth of 16.5 percent (Rs. 160.53 billion) in the corresponding period of the prev... |
| 9 | 162 | Monetary Situation | +0.00331 | Credit to the private sector from BFIs increased by 17.8 percent (Rs. 198.47 billion) in the review period compared to an increase of 15.7 percent (Rs. 147.42 billion) in the same period of the previous year. |
| 10 | 193 | Stance of Monetary Policy | +0.00325 | This is attributed to the decline in the price of the petroleum products, improvement in the neighboring country’s price level, and the efforts of this bank to keep the monetary aggregates at the desired level. |

### mp_2072_73: net_stance, sentences that raise it most

| # | seg_id | section | contribution | sentence |
|---|---|---|---|---|
| 1 | 172 | Liquidity Management | +0.39891 | In 2014/15, the NRB absorbed liquidity of Rs. 155.0 billion through deposit auction, Rs. 315.80 billion through reverse repo auction and Rs. 6.0 billion through outright sale auction on cumulative basis. |
| 2 | 173 | Liquidity Management | +0.39891 | In the previous year, Rs.602.50 billion was mopped up through reverse repo and Rs. 8.50 billion through outright sale auction. |

### mp_2078_79: finbert_score, sentences that raise it most

| # | seg_id | section | contribution | sentence |
|---|---|---|---|---|
| 1 | 136 | Agriculture and Energy Sector | +0.00442 | Commercial banks have extended Rs. 194.13 billion loans (6 percent of their total credit) in the energy sector as of mid-July 2021 compared to the minimum regulatory requirement of 6 percent by mid-July 2021, 7 percen... |
| 2 | 38 | Background | +0.00431 | As per the analysis of international organizations, the global economy seems to have started recovering after the COVID-19 shock with the use of the loose and extraordinary policy measures by the majority of countries... |
| 3 | 135 | Agriculture and Energy Sector | +0.00402 | Commercial banks have extended Rs. 425.83 billion loans (13.2 percent of their total credit) in the agriculture sector as of mid-July 2021 compared to the minimum regulatory requirement of 11 percent by mid-July 2021,... |
| 4 | 143 | Concessional Loans | +0.00366 | Under the concessional credit program, which aims to enhance production, employment, and entrepreneurship through credit facilitation in agriculture and SMEs, among others, a total of Rs. 161.44 billion credit has bee... |
| 5 | 171 | Economic Outlook for 2021/22 | +0.00363 | However, some pressure on prices seems to be expected owing to the expansion of aggregate demand along with the speed up economic recovery, increase in the price of crude oil in the international market, and volatilit... |
| 6 | 147 | Refinance | +0.00346 | Under the provision of refinance facility,provided by this bank at a subsidized rate to specified occupations, businesses, and industries in order to support the recovery of the economy affected by COVID-19, Rs. 148.7... |
| 7 | 221 | Business Continuity Loan | +0.00340 | The business continuity loan program will be implemented effectively for the recovery of businesses affected by the COVID-19 pandemic including tourism businesses, gyms, cinemas, party palaces, recreation businesses, ... |
| 8 | 32 | Background | +0.00332 | Refinancing and subsidized loan facilities, together with monetary and regulatory easing, aimed to support economic recovery by minimizing the impact of COVID- 19, have expanded the flows of credit in the economy. |
| 9 | 340 | Lastly | +0.00315 | NRB extends heartfelt gratitude to all the stakeholders including the GoN, BFIs, corporate houses, intellectuals, scholars, international development partners, and media houses for their invaluable suggestions in the ... |
| 10 | 158 | Extension of Loan Repayment Time | +0.00306 | Likewise, the repayment time has been extended by 2 years to the loans of Rs. 20.86 billion to 199 borrowers from hard-hit sectors from COVID-19 including tourism and other specified industries. |

### mp_2078_79: net_stance, sentences that lower it most

| # | seg_id | section | contribution | sentence |
|---|---|---|---|---|
| 1 | 125 | Monetary Management | -0.48197 | In 2020/21, Rs. 438.28 billion liquidity was injected, out of which Rs. 67.94 billion was injected through Repo and Rs. 370.34 billion through Standing Liquidity Facility (SLF). |

## finbert_score_vs_net_stance_excluding_rate_terms

Stance version: excluding_rate_terms.

17 documents. Pearson r 0.147 (p 0.573, diagnostic); Spearman rho -0.006 (p 0.981, diagnostic). 

Ranks of net_stance_excluding_rate_terms are reversed for the gaps, following the sign of Spearman's rho.

| doc_id | finbert_score | rank | net_stance_excluding_rate_terms | rank | aligned rank | gap |
|---|---|---|---|---|---|---|
| mp_2082_83 | 0.2566 | 15 | 1.0000 | 16.5 | 1.5 | +13.5 |
| mp_2075_76 | 0.1152 | 1 | -0.3333 | 7 | 11 | -10 |
| mp_2080_81 | 0.1518 | 4 | -0.4286 | 4 | 14 | -10 |

Reference (mean over the documents): finbert_score 0.1924, net_stance_excluding_rate_terms -0.1160.

### mp_2082_83: finbert_score, sentences that raise it most

| # | seg_id | section | contribution | sentence |
|---|---|---|---|---|
| 1 | 312 | Finally | +0.00462 | The implementation of this monetary policy is expected to promote overall macroeconomic stability by maintaining price and external sector stability; foster effective financial intermediation; enhance financial inclus... |
| 2 | 313 | Finally | +0.00414 | I would like to express my gratitude to all the stakeholders including the agencies of the GoN, institutions and associations of businesses and indus- tries, the BFIs, the Monetary Policy Advisory Committee, the Banki... |
| 3 | 204 | Monetary Policy Framework and Targets | +0.00402 | In 2025/26, monetary and foreign exchange reserve management focuses to keep inflation at around 5.0 percent, foreign exchange reserves to cover at least seven months’ merchandise and services import, and achieve econ... |
| 4 | 201 | Monetary Policy Stance | +0.00401 | The policy coordination between the monetary measures and macroprudential and other regulatory provisions has been maintained, by putting in place measures to enhance credit accessibility and quality, as well as reduc... |
| 5 | 81 | Implementation of Other Key Policy Measures | +0.00377 | A digital finance innovation hub has been established with the participation of relevant stakeholders and the private sector, with the objective of expanding regulatory access and awareness of policy and regulatory pr... |
| 6 | 126 | Real Sector | +0.00351 | Increased capital expenditure allocations across all three tiers of government, ample liquidity for investment with low interest rates, and reforms in investment-related laws have promised a conducive investment climate. |
| 7 | 142 | External Sector | +0.00338 | During this period, the number of Nepalese going abroad for foreign employment (both new and renewal) increased by 11.4 percent to 760,391, compared to the same period of the previous year. |
| 8 | 132 | Inflation | +0.00327 | Inflation has notably improved due to increased domestic agricultural production, declining inflation in India, stabilized crude oil prices in the international market, and a smooth domestic supply chain. |
| 9 | 199 | Monetary Policy Stance | +0.00312 | Given the situation of low inflation and comfortable level of foreign exchange reserves with favorable outlook, a cautiously accommodative monetary policy stance has been adopted to support economic momentum. |
| 10 | 226 | Financial Sector and Foreign Exchange Policy for 2025/26 | +0.00306 | It is also necessary to enhance the responsibility of the BFIs in credit-related decisions by implementing regulatory provisions aligned with international standards, gradually relaxing additional regulations, and pri... |

### mp_2082_83: net_stance_excluding_rate_terms, sentences that raise it most

| # | seg_id | section | contribution | sentence |
|---|---|---|---|---|
| 1 | 41 | Liquidity Management and Interest Rates | +1.11597 | In the first eleven months of 2024/25, the NRB absorbed Rs.2,784.80 billion liquidity through 81 instances of deposit collection auctions and Rs.18,558.70 billion liquidity through 135 instances of the SDF. |

### mp_2075_76: finbert_score, sentences that lower it most

| # | seg_id | section | contribution | sentence |
|---|---|---|---|---|
| 1 | 123 | Financial Sector Strengthening | -0.00682 | Though the number of development banks and finance companies has significantly come down after the introduction of paid-up capital increment plan, the number of commercial banks has not come down as expected. |
| 2 | 172 | Monetary Management | -0.00623 | A provision will be made for all the BFIs to maintain cash reserve ratio (CRR) at 4 percent from 2018/19, down from the existing 6 percent for commercial banks, 5 percent for development banks and 4 percent for financ... |
| 3 | 174 | Monetary Management | -0.00544 | Statutory Liquidity Ratio (SLR) will be reduced from 12 percent to 10 percent for commercial banks, from 9 percent to 8 percent for development banks, and from 8 percent to 7 percent for finance companies. |
| 4 | 121 | Financial Sector Strengthening | -0.00534 | There has been a marked decline in the number of BFIs since mid-July 2015 when the policy provision for significant paid-up capital hike was introduced. |
| 5 | 122 | Financial Sector Strengthening | -0.00494 | During the last three years, the number of commercial banks has come down to 28 from 30, development banks to 33 from 76 and finance companies to 25 from 48. |
| 6 | 56 | Review of Economic Situation | -0.00471 | The overall balance of payments that had remained in surplus in 2016/17 by Rs. 82.11 billion turned negative by Rs. 4.34 billion in eleven months of 2017/18. |
| 7 | 143 | Monetary Policy Stance | -0.00461 | The expansion of aggregate demand from the expenditure of local, state and federal governments in course of achieving the targeted growth rate and the increase in petroleum prices in the international market are likel... |
| 8 | 113 | Financial Sector Strengthening | -0.00447 | Under such provision, 25 out of 28 commercial banks have met the minimum paid up capital requirement of Rs.8 billion, 2 commercial banks are in the process of complying with the requirement and one commercial bank may... |
| 9 | 55 | Review of Economic Situation | -0.00409 | A modest growth in remittance inflow coupled with mounting trade deficit has resulted in an upsurge of current account deficit. |
| 10 | 175 | Monetary Management | -0.00404 | The bank rate, applied for the purpose of lender of last resort (LOLR) facility, has been reduced to 6.5 percent from 7 percent. |

### mp_2075_76: net_stance_excluding_rate_terms, sentences that lower it most

| # | seg_id | section | contribution | sentence |
|---|---|---|---|---|
| 1 | 84 | Review of 2017/18 Monetary Policy | -0.29468 | During the period, it has provided standing liquidity facility of Rs. 38.33 billion to the BFIs. |
| 2 | 174 | Monetary Management | -0.29468 | Statutory Liquidity Ratio (SLR) will be reduced from 12 percent to 10 percent for commercial banks, from 9 percent to 8 percent for development banks, and from 8 percent to 7 percent for finance companies. |

### mp_2080_81: finbert_score, sentences that lower it most

| # | seg_id | section | contribution | sentence |
|---|---|---|---|---|
| 1 | 208 | Situation of Monetary Policy Stance | -0.00767 | If the excessive expansion in the aggregate demand deteriorates the import capacity of the available foreign currency reserves, it also affects the domestic supply chain and the business environment, leading to a high... |
| 2 | 106 | Real Sector | -0.00760 | Internal liquidity absorption due to the higher balance of payments (BoP) deficit in the previous year and capital expenditure being less than the budget allocation contributed to lower domestic demand which severely ... |
| 3 | 225 | Situation of Monetary Policy Stance | -0.00616 | The non-performing loan has started to increase due to the private sector's over- indebtedness, the poor relationship between the credit and real sector, and some non-professional activities targeted against the finan... |
| 4 | 93 | Global Economic Situation and Outlook | -0.00607 | Inflation of the developed and developing economies is projected to be 4.7 percent and 8.6 percent respectively in 2023 and to decline to 2.6 percent and 6.5 percent respectively in 2024, compared to 7.3 percent for d... |
| 5 | 230 | Situation of Monetary Policy Stance | -0.00583 | When the financial sector expands but not the real sector, it not only affects the financial stability through poor financial asset quality but also deteriorates the real sector and government finance in the long run. |
| 6 | 10 | Background | -0.00572 | The growth of credit to the private sector has remained sluggish and the banking system has witnessed a rise in the ratio of their non-performing loan as a result of the slowdown in economic activities. |
| 7 | 181 | Monetary and Financial Sector | -0.00568 | The demand for credit remained subdued due to the lack of timely and planned turnout of the government's capital expenditure, sluggish economic growth and rise in interest rate in response to tighter liquidity condition. |
| 8 | 220 | Situation of Monetary Policy Stance | -0.00510 | International competitiveness has not increased due to the lower productivity of public and private sector investment while the investment multiplier and the domestic saving rate is also at very low level. |
| 9 | 103 | Global Economic Situation and Outlook | -0.00498 | However, most economies seem to continue their tighter monetary policy stance in 2023 given the current inflation being above their targeted level and the ongoing geopolitical tensions that pose risks to fuel and the ... |
| 10 | 137 | Inflation | -0.00470 | The increase in the prices of cereals, dairy products, spices, household consumables, imported goods, and fuel along with the depreciation of Nepalese Rupees against the US Dollar has generated pressure on inflation. |

### mp_2080_81: net_stance_excluding_rate_terms, sentences that lower it most

| # | seg_id | section | contribution | sentence |
|---|---|---|---|---|
| 1 | 32 | Monetary Management and Interest Rate | -0.25258 | Bank and Financial Institutions (BFIs), on transaction basis, have utilized liquidity facilities worth Rs.2727.11 billion through standing liquidity facility (SLF) and Rs.2286.90 billion through overnight liquidity fa... |
| 2 | 33 | Monetary Management and Interest Rate | -0.12629 | On transaction basis, the BFIs had utilized Rs.9170.10 billion through the SLF in the previous fiscal year. |

## finbert_neutral_vs_lm_uncertainty

17 documents. Pearson r -0.759 (p < 0.001, diagnostic); Spearman rho -0.767 (p < 0.001, diagnostic). 

Ranks of lm_uncertainty are reversed for the gaps, following the sign of Spearman's rho.

| doc_id | finbert_neutral_share | rank | lm_uncertainty | rank | aligned rank | gap |
|---|---|---|---|---|---|---|
| mp_2072_73 | 0.5176 | 9 | 0.0026 | 3 | 15 | -6 |
| mp_2074_75 | 0.6452 | 14 | 0.0042 | 10 | 8 | +6 |
| mp_2082_83 | 0.4792 | 5 | 0.0039 | 7 | 11 | -6 |

Reference (mean over the documents): finbert_neutral_share 0.5441, lm_uncertainty 0.0042.

### mp_2072_73: finbert_neutral_share, sentences that lower it most

| # | seg_id | section | contribution | sentence |
|---|---|---|---|---|
| 1 | 197 | Stance of Monetary Policy | -0.00174 | However, there is a possibility of further widening trade deficit due to higher imports for reconstruction. |
| 2 | 133 | Financial Market | -0.00174 | The NEPSE index, on y-o-y basis, decreased by 7.2 percent to 961.2 points in mid-July 2015 from the level of 1036.1 points a year ago. |
| 3 | 87 | Domestic Economic Situation | -0.00174 | It had depreciated by 0.9 percent in the corresponding period of the previous year. |
| 4 | 15 | Background | -0.00174 | The growth contraction is attributed to the fall in the production of major crops owing to unfavorable weather, and a slowdown in the production and service sector activities in the aftermath of the earthquake. |
| 5 | 117 | Financial Market | -0.00174 | Likewise, NPL of finance companies decreased to 13.85 percent in mid-June 2015 from 14.33 percent in mid-July 2014. |
| 6 | 22 | Background | -0.00174 | The Nepalese currency remained slightly weaker against the USD and other convertible currencies in the later part of the year. |
| 7 | 156 | Monetary Situation | -0.00174 | Claims on the private sector increased by 18.5 percent (Rs. 212.41 billion) to Rs. 1363.24 billion in the review period compared to a growth of 16.5 percent (Rs. 160.53 billion) in the corresponding period of the prev... |
| 8 | 51 | Domestic Economic Situation | -0.00174 | The GDP growth remained lower in 2014/15 compared to the previous year because of the contraction in the growth rate of agriculture sector due to delayed monsoon and the negative impact of the April 25 earthquake and ... |
| 9 | 18 | Background | -0.00174 | Despite the widening trade deficit, the balance of payments (BOP) surplus stood at a higher level than expected. |
| 10 | 40 | World Economic Outlook | -0.00174 | Similarly, economic growth rate in low income countries is projected to contract in 2015. |

### mp_2072_73: lm_uncertainty, sentences that lower it most

| # | seg_id | section | contribution | sentence |
|---|---|---|---|---|
| 1 | 8 | Background | -0.00004 | A number of situation easing measures such as the simplified provision of computing the reserve requirement, interest free refinancing facility to banks and financial institutions (BFIs) aimed at promoting the housing... |
| 2 | 262 | Financial Sector Reform, Regulation and Supervision | -0.00003 | These areas include 114 Village Development Committees and 4 municipalities of Parsa, Bara, Rautahat, Sarlahi, Mahottari, Dhanusha, Siraha and Saptari districts adjoining the southern border having relatively high sev... |
| 3 | 323 | Foreign Exchange Management | -0.00003 | The tour operator can request up to USD 500 for such exchange facilities to make payment in Tibet by incorporating the VAT invoice of certain expenses made by the tourists in the Nepalese hotel and the proof of the tr... |
| 4 | 265 | Financial Sector Reform, Regulation and Supervision | -0.00003 | In order to assist the campaign of opening ‘at least one bank account for each household’ announced in the government’s budget and the provision of cash transfer by the state through the bank account, the mapping of t... |
| 5 | 311 | Micro Finance and Financial Literacy | -0.00003 | In context of the large number of illiterate people residing in rural areas and having low financial literacy, necessary coordination will be made with GoN and other stakeholders to gradually include the content of fi... |
| 6 | 31 | Background | -0.00002 | This policy is formulated on the basis of the analysis of the overall economic and financial situation, internal and external economic outlook, economic challenges emanating from the earthquake, implementation status ... |
| 7 | 220 | Operating Instruments | -0.00002 | Considering the adverse effects from prevailing excess liquidity and higher demand arising from post-disaster reconstruction efforts, the existing provision of mandatory cash reserve ratio of 6 percent for "A" class, ... |
| 8 | 264 | Financial Sector Reform, Regulation and Supervision | -0.00002 | The coverage of the productive sector loan has been expanded by including the loans granted to the organized institutions should they operate public city transport services in the major cities namely Biratnagar, Janak... |
| 9 | 307 | Micro Finance and Financial Literacy | -0.00002 | A draft of the Act for the establishment of a strong institution regulating and supervising the increasing number of saving and credit cooperatives, and micro credit institutions will be submitted to the government, a... |
| 10 | 226 | Operating Instruments | -0.00002 | Under this provision, a loan up to Rs. 2.5 million to inside Kathmandu valley residents and up to Rs. 1.5 million to outside valley residents at a 2 percent concessional interest rate for constructing or repairing hou... |

### mp_2074_75: finbert_neutral_share, sentences that raise it most

| # | seg_id | section | contribution | sentence |
|---|---|---|---|---|
| 1 | 312 | Regulation and Supervision | +0.00134 | Effective from 16 July 2017, transactions above Rs. 1 million and above should be carried out through account payee cheques. |
| 2 | 250 | Financial Sector Reform | +0.00134 | Various offices of this Bank outside the Kathmandu Valley will be made responsible for conducting central banking functions, unless other provisions are made, in the context of implementing federalism. |
| 3 | 249 | Financial Sector Reform | +0.00134 | The share investment of this Bank at various organized institutions will be gradually divested. |
| 4 | 315 | Regulation and Supervision | +0.00134 | Credit Information Bylaws 2059 has the provision to share credit information to BFIs with or without fee. |
| 5 | 251 | Financial Sector Reform | +0.00134 | Central banking functions for state number 1 will be carried out by Biratnagar Office, state number 2 by Janakpur and Birgunj Office considering the districts under the existing provision, state number 3 by Central Of... |
| 6 | 91 | Liquidity Management and Interest Rate | +0.00134 | The liquidity injection consists of various instruments of open market operation, standing liquidity facility (SLF) and foreign exchange intervention. |
| 7 | 337 | Microfinance and Financial Customer Protection | +0.00134 | Guidelines will be formulated for the valuation, acceptance and auctioning of the borrower's collateral, which banks usually ask for lending. |
| 8 | 328 | Microfinance and Financial Customer Protection | +0.00134 | Microfinance institutions (MFIs) will be required to consolidate various funds created for the protection of customers and utilize such funds only after developing a guideline. |
| 9 | 334 | Microfinance and Financial Customer Protection | +0.00134 | A provision will be made to designate at least the senior manager or higher level official at the 'Information and Grievance Hearing Desk' of the BFIs. |
| 10 | 202 | Economic and Monetary Targets | +0.00134 | This aligns with the budget of the GoN and considers the aggregate demand arising from the targeted economic growth and inflation. |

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
| 1 | 17 | Background | -0.00205 | Economic growth has improved compared to the previous year, along with the expansion of sub-sectors which were in contraction over the last two years. |
| 2 | 170 | Monetary and Financial Sector | -0.00205 | Interest rates on deposits and loans have been declining as the BFIs have adequate liquidity. |
| 3 | 97 | Global Economic Situation and Outlook | -0.00205 | Although global inflation is declining, the IMF has cautioned upward risks to prices due to persistent geopolitical tensions and restrictive trade policies. |
| 4 | 132 | Inflation | -0.00205 | Inflation has notably improved due to increased domestic agricultural production, declining inflation in India, stabilized crude oil prices in the international market, and a smooth domestic supply chain. |
| 5 | 16 | Background | -0.00205 | Foreign exchange reserve has up surged due to elevated level of remittance inflows, increase in tourist arrivals, and an upsurge in exports. |
| 6 | 142 | External Sector | -0.00205 | During this period, the number of Nepalese going abroad for foreign employment (both new and renewal) increased by 11.4 percent to 760,391, compared to the same period of the previous year. |
| 7 | 12 | Background | -0.00205 | On the price front, the International Monetary Fund (IMF) analyses that global inflation is gradually improving and returning to the pre-COVID levels. |
| 8 | 190 | Basis for the Monetary Policy Stance | -0.00205 | However, despite abundant liquidity and low interest rates, credit flow has not increased as expected. |
| 9 | 134 | Inflation | -0.00205 | Indian inflation, which directly influences Nepal’s inflation, is projected to gradually decline to around 3.7 percent in the coming year. |
| 10 | 139 | External Sector | -0.00205 | As a result, the trade deficit increased by 6.3 percent to Rs. 1397.23 billion. |

### mp_2082_83: lm_uncertainty, sentences that lower it most

| # | seg_id | section | contribution | sentence |
|---|---|---|---|---|
| 1 | 238 | Regulation and Supervision | -0.00009 | The following arrangements will be made to support the improvement of living standards of low-and medium-income households by facilitating the credit extension to agriculture, as well as micro, cottage, small, and med... |
| 2 | 241 | Regulation and Supervision | -0.00006 | Following provisions will be made to promote industries and enterprises located nearby markets in the Postal Highway and Mid-Hill Highway routes as well as hotels and restaurants en route, those have received the Food... |
| 3 | 242 | Regulation and Supervision | -0.00004 | In case of business loan for the projects in earthquake-affected regions, including Jajarkot and Rukum, as well as loan extended to individuals residing in those regions, provision will be made to allow reschedule/ re... |
| 4 | 313 | Finally | -0.00003 | I would like to express my gratitude to all the stakeholders including the agencies of the GoN, institutions and associations of businesses and indus- tries, the BFIs, the Monetary Policy Advisory Committee, the Banki... |
| 5 | 89 | Global Economic Situation and Outlook | -0.00003 | According to the IMF, the global economy, which was gradually recovering post COVID-19 pandemic, is now facing renewed challenges due to rising geopolitical tensions and increasingly restrictive trade policies of majo... |
| 6 | 187 | Basis for the Monetary Policy Stance | -0.00003 | As capital formation has not been improved despite excess liquidity and low interest rate on credit, it is essential to focus on mobilizing financial resources toward sectors that have strong forward and backward link... |
| 7 | 196 | Basis for the Monetary Policy Stance | -0.00003 | Therefore, emphasis has to be given to monetary management in such a way that it allows credit expansion without exerting pressure on prices and the external sector, by regular and close monitoring of the key economic... |
| 8 | 268 | Regulation and Supervision | -0.00003 | In the context of establishment of the BFIs to address specific needs and challenges in the past and their inability to mobilize resources in the priority sectors as expected, a comprehensive study will be carried out... |
| 9 | 212 | Monetary Instruments | -0.00003 | The bank rate, which is considered as the upper bound of the interest rate corridor, has been reduced to 6.0 percent from 6.5 percent, while the deposit collection rate, which is considered as the lower bound of the i... |
| 10 | 312 | Finally | -0.00003 | The implementation of this monetary policy is expected to promote overall macroeconomic stability by maintaining price and external sector stability; foster effective financial intermediation; enhance financial inclus... |

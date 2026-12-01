# daca_recipients — Bronze Data Structure

## Overview

- Topic: `daca_recipients`
- Source: `uscis` — U.S. Citizenship and Immigration Services' **"Active DACA
  Recipients"** series: point-in-time counts of people holding Deferred Action for
  Childhood Arrivals, by state or territory of residence, core-based statistical area
  (CBSA), country of birth, sex, age, marital status and month of current DACA
  expiration. Published on USCIS's Immigration and Citizenship Data listing, one
  release per federal fiscal quarter since FY2020 (and at irregular month-ends before).
- Files: **50 files** (8.9 MB) covering **37 snapshot dates** from 2017-09-04 to
  2026-06-30: 29 PDF, 10 CSV, 11 xlsx. Several snapshots have two files (a PDF plus a
  CSV companion, or — in early 2019 — a one-page expiration table plus an eleven-page
  "Demographics" file).
- Unreadable files: none. Every PDF has a clean text layer (`pdftotext -layout`
  reads every table); no OCR anywhere.
- Year representation: **inside each file** — an `As of <Month D, YYYY>` line under
  every table title — and, from FY2022 on, also in the filename (`fy2026_q3`,
  `FY23_qtr2`). USCIS's fiscal quarters: Q1 ends Dec 31, Q2 Mar 31, Q3 Jun 30, Q4 Sep
  30; FY *N* runs Oct 1 of *N−1* to Sep 30 of *N*. Record both the fiscal quarter and
  the snapshot date (see "Year representation").
- Filename-to-data year offset: for FY-named files the fiscal year in the name is
  the fiscal year of the snapshot (`fy2026_q3` = 2026-06-30; `FY23_qtr1` =
  2022-12-31, i.e. **calendar year − 1 for Q1**). Date-named files carry the
  snapshot date itself. Two files are undated in the name (`daca_population_data.*`,
  the 2017-09-04 snapshot) and one is mislabeled `Receipts` (2020-03-31).
- Detail levels: **state/territory** (50 states + DC + Puerto Rico + Virgin Islands +
  Northern Mariana Islands + armed-forces codes + `Not available`), **CBSA** (the
  top ~60 metro areas nationally, `Atlanta-Sandy Springs-Roswell, GA` in every
  file, plus `Non-CBSA`/`Other CBSA`/`Not available`), **country of birth**, and a
  national total. Names only — no FIPS or CBSA codes anywhere.
- Percentage scale: the 2017-09-04 file carries a `Percent` column on a 0–100
  scale; no other file has percentages.
- Checksums generated: 2026-09-23

## Source Provenance

See [`_provenance.md`](_provenance.md) in this directory. In brief:

- **Source URL**: the USCIS listing
  `https://www.uscis.gov/tools/reports-and-studies/immigration-and-citizenship-data?ddt_mon=&ddt_yr=&query=Active%20DACA&items_per_page=100&page=0`
  (two result pages), scraped at run time; files live under
  `https://www.uscis.gov/sites/default/files/document/data/` and `…/document/reports/`.
  One file the listing omits — `Approximate_Active_DACA_Recipients_-_Apr_30_2019.pdf`
  — is pinned in the downloader (its `Demographics` companion is listed).
- **Retrieved**: 2026-09-23
- **Method**: scripted fetch, `src/etl/immigration/uscis/download.py`
  (`--topics daca_recipients`). Bronze names are USCIS's own basenames, URL-decoded
  (spaces, en dashes and commas kept); one basename collision
  (`Current_DACA_Pop_Rounded_FY22.csv`, served with different content from `/data/`
  and `/reports/`) is resolved by suffixing the `/reports/` copy `_reports`.
- **Excluded on purpose**: the listing's 118 other DACA/I-821D links — the Form
  I-821D performance and receipts series (`daca_performancedata_*`, `DACA_FY19_Q*`,
  `DACA_fy2014_qtr*`, `I821d_*`, 2012–2015 monthly reports, `DACA_Receipts_Since_
  Injunction_*`, `Approximate_DACA_Pending_*`, `DACA_Expiration_Data_*`, renewal,
  military, termination and FOIA files). Those count applications and adjudications,
  a different event from the population stock.

## File Checksums

Generated: 2026-09-23

| File | SHA-256 |
|------|---------|
| 1_Approximate_Active_DACA_Recipients_-_Feb_28_2019.pdf | d6f7266602be9d90afd1138b374fa81220ddf95d29e65404501d108c7cc6a2c5 |
| 2_Approximate_Active_DACA_Recipients_Demographics_-_Feb_28_2019.pdf | f19273ec8ac5f315ea8a82f0214ce6eeae403702d840c8c40b66a5851eb63fdb |
| 5._Approximate_Active_DACA_Recipients_-_Jan_31_2019.pdf | 93a1cb9a00259ceea13e0194682cf7baf32881f0b3596874924479f9caf02cb7 |
| 6._Approximate_Active_DACA_Recipients_Demographics_-_Jan_31_2019.pdf | fcde9db3ad1829647bd9373d1b32f6fc7459be1fd3f0efae99ba4ae7d1910690 |
| Active DACA Recipients – June 30, 2021.pdf | 6ec700542ca189ebdcd13622c7c3ccb3707b4c8796529f21dd93cea1961077a6 |
| Active DACA Recipients – September 30, 2021.pdf | 3b08b5e6c6562db45c14e4f561c25df027aefc697b6cfb33baba76cdbbd3beaf |
| Active DACA Recipients –March 31, 2021.pdf | c29f39bfe4a07b38581cfb2169fe92b404b4add00887f081b438f81be7befd24 |
| Active_DACA_Recipients_Dec_FY23_qtr1.pdf | 52f3729a582b9c543fa26f70bffcc6647ad9aa60e49482541af28417ee9b1527 |
| Active_DACA_Recipients_December_31_2021.pdf | 827d32e1f334de31ffb5a2ac5fd9bbb47537dc7d235a72d521b5e66985dde86f |
| Active_DACA_Recipients_June_30_2022.pdf | f823615d8328963815af57faedfb755c9ab0db31101e9b2f3c737bf61ca71c27 |
| Active_DACA_Recipients_March_31_2022.pdf | 87b0de2d949b3404b083dbd9e7a9e7a05c8888b64dc002bfa30e0bdcaefda36e |
| Active_DACA_Recipients_March_FY23_qtr2.pdf | ad03e352615cc5d6387b6466599d022c239a530851358c81fe03b7e52ba8a5a1 |
| Active_DACA_Recipients_Sept_FY22_qtr4.csv | a64827595f0fd649b64978da35d077e60fd025310ee1dc104ecdb858f91009aa |
| Active_DACA_Recipients_Sept_FY22_qtr4.pdf | db2b4a106483e3908e6eea0e3fd43ca751eac97e21ad890073c543499bf1f4b6 |
| Active_DACA_Recipients_September_30_2021.csv | ea1bab1c5f89a87f501010f511740fa7d0e7e0a5893ea06711f4301a26127fa3 |
| Active_DACA_Recipients–December31,2020.pdf | 3e7e4b632944acb4c528b2f3ebfed50b3b5b71cc0a201bd8952cce661d22e432 |
| Approximate Active DACA Receipts - March 31, 2020.pdf | ab77dcd98256cbac38edd7d87fc3e30297654d18b2b287d2759535c21106f7ec |
| Approximate_Active_DACA_Recipients_-_Apr_30_2019.pdf | cc70e4e86487adf84e05adb18ea9e4d5d4981b97ec0ce64fd4d683eadc7377ff |
| Approximate_Active_DACA_Recipients_Demographics_-_Apr_30_2019.pdf | e926c32a7544e08aa749419816cffda8eb96f5dbed3eb01db7698e28199e9984 |
| Current_DACA_Pop._Rounded_FY22_q2.csv | ed3dc288f5bb128146a067c14ece1dff8ae334906372ce3aa196495250afb58c |
| Current_DACA_Pop_Rounded_FY22.csv | 0a188b321834eafbb053e53fdaa75c1fbea94c6f82d97821149f2be17cad6c81 |
| Current_DACA_Pop_Rounded_FY22_reports.csv | e29e1fed5e9b9555277933e35c60cc1dd3dd118a1ff097ebc7295a90d76b7110 |
| Current_DACA_Pop_Rounded_FY23_qtr1.csv | 0c638ff2852590207d0021e51a5922eadd53ec70436823eaabc9615e4a9eae1a |
| Current_DACA_Pop_Rounded_FY23_qtr2.csv | 41c31cbea79d988aaf3d9cf96475e052e6a1ca2b4c50f4fd3c2cd49fee950033 |
| DACA_Population_Data_August_31_2018.csv | 588cd5b95524437518158079e46778d29e877704fd844b6335af87e131c3491a |
| DACA_Population_Data_August_31_2018.pdf | de04e6f66cbdf85c5a6d369aa0099635cebd9c78dbd3fecbaf4913ed63c9970c |
| DACA_Population_Data_Jan_31_2018.pdf | 83986434416f6d55fe08096d9ea81129d94ed92598fece2349cbe25852a1100e |
| DACA_Population_Data_Mar_31_2018.pdf | 4d95c70f1b6170fac19068e12ac8d11db467b9990adc1e4b155c0310555c6a16 |
| DACA_Population_Data_May_31_2018.pdf | 2bef466bd54779b3442090d8d8e1769ba7dae292778a62548e7b45577cd75a86 |
| DACA_Population_Data_Nov_30_2018.pdf | 1e016dc3954219c1700c22db9af59216c43c79965246f799fad0b2c472814a6a |
| DACA_Population_Receipts_since_Injunction_Dec_31_2019.pdf | 801352c2558986e32cd6133910242793e34ce1a189ca4121dd3633fc47971e1c |
| DACA_Population_Receipts_since_Injunction_Jun_30_2019.pdf | f274b5c64f97378742e2c9be4b61555e5147d69aa8059ea3a447f858306ecbe8 |
| DACA_Population_Receipts_since_Injunction_Jun_30_2020.pdf | b279e3969ddb4e4a2954a3f4df0a411a90a5cb397b8cec282d06d14c3dba9590 |
| DACA_Population_Receipts_since_Injunction_Sep_30_2019.pdf | 5265b2533c18d92522b7a779775bab0ae3f64cdefc32436071ca15038a84a6c4 |
| DACA_Population_Receipts_since_Injunction_Sep_30_2020.pdf | 5482c6afce783d290a2a91260388a4c5bee4af30f7129afc69a7d556dba2000a |
| active_daca_recipients_fy2024_q1.xlsx | 00cb6b0aa0b90e0c08e7f2634af9d858a7a9b50d5a32e8ed8ca5efe0f226a4af |
| active_daca_recipients_fy2024_q2.xlsx | 839c0cd12f3c870b3793556ff7083d78e6c53a9313d7a880edda13c9d97914d6 |
| active_daca_recipients_fy2024_q3.xlsx | 9c69af827bcb8438f57a534282795515c4fe46b65417e31c4a5d2f66dbd752bf |
| active_daca_recipients_fy2024_q4.xlsx | e9f57fbaf9a639451cf236000bd7638ad4765238f1ceda4ce2c7f72404440cd6 |
| active_daca_recipients_fy2025_q1.xlsx | 93f87a096d1946b41068f4813e3cddad19898e7f45a0881ff02a7ce1b29067cf |
| active_daca_recipients_fy2025_q2.xlsx | 214aae563e9e1d5fd76965201b90c5e46fb1150799b733306d027e982b20d891 |
| active_daca_recipients_fy2025_q3.xlsx | 878bd4c68e9d22fdda432344c031d436bdd0627ea3eb8824a758befc74d3f6eb |
| active_daca_recipients_fy2025_q4_v1.xlsx | cbd88eecbc149b5172ac6fa7f97fc643c1d4b75727ad24913b25b9ff8d51655d |
| active_daca_recipients_fy2026_q1_v1.xlsx | 21a3546bcec8c9fe412551a46cc53646dceb6ce6faa9f90b28c923c987be7eb9 |
| active_daca_recipients_fy2026_q2_v1.xlsx | e9b1a96c624de8c48d8461d5cdf05619c018f2991a8eb60757af018dcfb768eb |
| active_daca_recipients_fy2026_q3_v1.xlsx | db5dbabb3312129f19f291937c1c59bc877a9896f9fe56beb7ef025aef068190 |
| active_daca_recipients_fy23_q4.pdf | 3539a3111a3d4bf4c0b1e53de0b63b1be13308f0e8ac5788734d3c38e5b6632f |
| current_daca_pop_rounded_fy23_q4.csv | dca503ef7f3581bf41e5d56b1c5e0c93b62ed549758cecbd34a235e13186c4d8 |
| daca_population_data.csv | b0aeeb88f451b573339138d4504161d0482d4811eaefaf0a8b51a08ea2924900 |
| daca_population_data.pdf | 9ad6111041e5236cf2662a3883c4505d2ac5cf98690bcaaf1fd04224870df491 |

## Excel Sheet Structure

Eleven xlsx files (FY2024 Q1 → FY2026 Q3), each with the same **seven sheets** in
the same order; only the sheet *names* drift.

| File(s) | Sheets | Notes |
|---|---|---|
| `active_daca_recipients_fy2024_q1.xlsx` (2023-12-31) | `Current DACA Pop. Rounded FY23`, `Demographics - FY23 COB`, `Demographics - FY23 State`, `Demographics - FY23 CBSA`, `Demographics - FY23 Gender`, `Demographics - FY23 Age`, `Demographics - FY23 MaritalStat` | spaces and hyphens in names; still labelled FY23 although the snapshot is FY2024 Q1 |
| `active_daca_recipients_fy2024_q2.xlsx` (2024-03-31) | `Current_DACA_Pop_Rounded_FY23`, `Demographics_FY23_COB`, `Demographics_FY23_State`, `Demographics_FY24_CBSA`, `Demographics_FY24_Gender`, `Demographics_FY24_Age`, `Demographics_FY24_MaritalStat` | underscores; **mixed FY23/FY24** names in one workbook |
| `fy2024_q3`, `fy2024_q4` | `Current_DACA_Pop_Rounded_FY24`, `Demographics_FY24_{COB,State,CBSA,Gender,Age,MaritalStat}` | |
| `fy2025_q1` … `fy2025_q4_v1` | `Current_DACA_Pop_Rounded_FY25`, `Demographics_FY25_{COB,State,CBSA,Sex,Age,MaritalStat}` | `Gender` → **`Sex`** from FY2025 Q1 |
| `fy2026_q1_v1` … `fy2026_q3_v1` | `Current_DACA_Pop_Rounded_FY26`, `Demographics_FY26_{COB,State,CBSA,Sex,Age,MaritalStat}` | |

All seven are **Data** sheets (one table each); there is no legend sheet — the
`D Disclosure standards not met` key and the footnotes sit *below each table in
column A*. Select sheets by position or by the suffix (`_COB`, `_State`, `_CBSA`,
`Sex|Gender`, `_Age`, `_MaritalStat`, `Rounded`), never by the FY token. Every sheet
has the same header shape: title in A1 (`Count of Active DACA Recipients`), `By …` in
A2, `As of <date>` in A3, the column header in **row 4**, `TOTAL`/`Total` in row 5,
data from row 6, then `Reference:`/`Notes:`/`Source:` prose. The COB, State and CBSA
sheets are laid out in **two side-by-side label/count pairs** (columns A–B and C–D,
reading down then across); Sex, Age and MaritalStat are single pairs.

## Summary

A quarterly stock of **active DACA recipients** — nationally and for Georgia — with
the same six breakdowns in every release: state/territory of residence, CBSA, country
of birth, sex, age band (plus average and median age), marital status, and the month
in which each recipient's current DACA grant expires (a forward-looking renewal
calendar). Georgia's count falls from **22,180** (August 2018) to **14,070** (June
2026) while the Atlanta CBSA goes from 15,670 to 9,800; the national stock from
702,250 (May 2018) to 436,350. Values are rounded to the nearest 10 and cells under
10 are withheld (`D`).

## Measure-Family Assessment

- **Families found**: 1
- **Verdict**: SINGLE TOPIC

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | holding an active DACA grant on the snapshot date (a stock) | the total count; the same count by state, CBSA, country of birth, sex, age band, marital status, expiration month; average/median age | `num_active_daca_recipients` | — (single topic) |

Every table in every file is the **same headcount cut a different way** (§2a subset
hierarchy): each state row, CBSA row, country row, sex/age/marital row and
expiration-month row is a subset of the same `TOTAL`, and each table's rows sum to it
(within rounding). The average and median age are same-event statistics over the same
people. Two things inside some files are **not** this family and must be left out:

- the **I-821D receipts / renewals-pending / initials-pending tables** that the
  2019–2020 `DACA_Population_Receipts_since_Injunction_*` files carry ahead of the
  population tables (they count applications, the excluded performance series);
- the **`Number with Renewal Pending`** column of the 2019–2020 expiration tables
  (people with a renewal *application* pending — an application count, not a
  population).

No split is warranted; the proposed grain is one fact table at snapshot × geography
× one breakdown at a time (the source never crosses two breakdowns).

## Eras

Five eras by **format and table layout**; within each the tables are identical. The
snapshot inventory below lists every file with its era, snapshot date, fiscal
quarter, and the Georgia figures read from it during this analysis (state row,
Atlanta CBSA row, national total).

### Snapshot inventory (all 50 files)

| Era | File | Snapshot (as of) | Fiscal quarter | Format · pages/rows | Tables | Georgia | Atlanta CBSA | National total |
|---|---|---|---|---|---|---|---|---|
| 1 | `daca_population_data.pdf` | 2017-09-04 | FY2017 Q4 (not a quarter-end) | PDF · 12 pp | COB, State, CBSA, Sex+Age, Marital; `Number (rounded)` + `Percent` | 21,600 (3.1%) | 15,700 (2.3%) | 689,800 |
| 1 | `daca_population_data.csv` | 2017-09-04 | " | CSV · 399 rows × 3 cols, tables stacked | same five tables | 21,600 | 15,700 | 689,800 |
| 1 | `DACA_Population_Data_Jan_31_2018.pdf` | 2018-01-31 | FY2018 Q2 (month-end) | PDF · 9 pp | COB, State, CBSA, Gender, Age, Marital | 21,410 | 15,100 | 682,750 |
| 1 | `DACA_Population_Data_Mar_31_2018.pdf` | 2018-03-31 | FY2018 Q2 | PDF · 11 pp | " | 21,880 | 15,430 | 693,850 |
| 1 | `DACA_Population_Data_May_31_2018.pdf` | 2018-05-31 | FY2018 Q3 (month-end) | PDF · 11 pp | " | 22,150 | 15,620 | 702,250 |
| 1 | `DACA_Population_Data_August_31_2018.pdf` | 2018-08-31 | FY2018 Q4 (month-end) | PDF · 11 pp | " | 22,180 | 15,670 | 699,350 |
| 1 | `DACA_Population_Data_August_31_2018.csv` | 2018-08-31 | " | CSV · 428 rows × 16 cols, tables stacked | " | 22,180 | 15,670 | 699,350 |
| 1 | `DACA_Population_Data_Nov_30_2018.pdf` | 2018-11-30 | FY2019 Q1 (month-end) | PDF · 11 pp | " | 21,910 | 15,470 | 688,860 |
| 2 | `5._Approximate_Active_DACA_Recipients_-_Jan_31_2019.pdf` | 2019-01-31 | FY2019 Q2 (month-end) | PDF · 1 p | expiration month × `Number`, `Number with Renewal Pending` | — | — | 679,740 (38,600 pending) |
| 2 | `6._Approximate_Active_DACA_Recipients_Demographics_-_Jan_31_2019.pdf` | 2019-01-31 | " | PDF · 11 pp | COB, State, CBSA, Gender, Age, Marital | 21,650 | 15,290 | 679,740 |
| 2 | `1_Approximate_Active_DACA_Recipients_-_Feb_28_2019.pdf` | 2019-02-28 | FY2019 Q2 (month-end) | PDF · 1 p | expiration table | — | — | 673,340 (38,710) |
| 2 | `2_Approximate_Active_DACA_Recipients_Demographics_-_Feb_28_2019.pdf` | 2019-02-28 | " | PDF · 11 pp | COB, State, CBSA, Gender, Age, Marital | 21,480 | 15,190 | 673,340 |
| 2 | `Approximate_Active_DACA_Recipients_-_Apr_30_2019.pdf` | 2019-04-30 | FY2019 Q3 (month-end) | PDF · 1 p | expiration table | — | — | 669,080 (36,160) |
| 2 | `Approximate_Active_DACA_Recipients_Demographics_-_Apr_30_2019.pdf` | 2019-04-30 | " | PDF · 11 pp | COB, State, CBSA, Gender, Age, Marital | 21,360 | 15,100 | 669,080 |
| 3 | `DACA_Population_Receipts_since_Injunction_Jun_30_2019.pdf` | 2019-06-30 | FY2019 Q3 | PDF · 14 pp | expiration (+renewal pending); *renewals pending with expired DACA*; *initials pending*; *I-821D receipts since 2018-01-10* (excluded); then COB, State, CBSA, Gender, Age, Marital | 21,110 | 14,920 | 660,880 |
| 3 | `DACA_Population_Receipts_since_Injunction_Sep_30_2019.pdf` | 2019-09-30 | FY2019 Q4 | PDF · 14 pp | " | 20,900 | 14,770 | 652,880 |
| 3 | `DACA_Population_Receipts_since_Injunction_Dec_31_2019.pdf` | 2019-12-31 | FY2020 Q1 | PDF · 16 pp | " | 20,810 | 14,720 | 649,070 |
| 3 | `Approximate Active DACA Receipts - March 31, 2020.pdf` | 2020-03-31 | FY2020 Q2 | PDF · 15 pp | " (titled *Recipients* inside) | 20,610 | 14,570 | 643,560 |
| 3 | `DACA_Population_Receipts_since_Injunction_Jun_30_2020.pdf` | 2020-06-30 | FY2020 Q3 | PDF · 15 pp | " | 20,640 | 14,600 | 645,610 |
| 3 | `DACA_Population_Receipts_since_Injunction_Sep_30_2020.pdf` | 2020-09-30 | FY2020 Q4 | PDF · 15 pp | " | 20,480 | 14,490 | 640,760 |
| 4 | `Active_DACA_Recipients–December31,2020.pdf` | 2020-12-31 | FY2021 Q1 | PDF · 10 pp | expiration month; COB; State; CBSA; Gender; Marital; Age (two-column pairs; `D`) | 20,380 | 14,410 | 636,390 |
| 4 | `Active DACA Recipients –March 31, 2021.pdf` | 2021-03-31 | FY2021 Q2 | PDF · 9 pp | " | 19,790 | 13,970 | 616,030 |
| 4 | `Active DACA Recipients – June 30, 2021.pdf` | 2021-06-30 | FY2021 Q3 | PDF · 9 pp | " | 18,960 | 13,350 | 590,070 |
| 4 | `Active DACA Recipients – September 30, 2021.pdf` | 2021-09-30 | FY2021 Q4 | PDF · 9 pp | " | 19,630 | 13,850 | 611,030 |
| 4 | `Active_DACA_Recipients_September_30_2021.csv` | 2021-09-30 | " | CSV · 357 rows × 4 cols, **all seven tables** stacked | " | 19,630 | 13,850 | 611,030 |
| 4 | `Active_DACA_Recipients_December_31_2021.pdf` | 2021-12-31 | FY2022 Q1 | PDF · 9 pp | " | 19,700 | 13,890 | 611,470 |
| 4 | `Current_DACA_Pop_Rounded_FY22_reports.csv` | 2021-12-31 | " | CSV · 45 rows, expiration table only | expiration month | — | — | 611,470 |
| 4 | `Active_DACA_Recipients_March_31_2022.pdf` | 2022-03-31 | FY2022 Q2 | PDF · 9 pp | seven tables | 19,800 | 13,970 | 611,270 |
| 4 | `Current_DACA_Pop._Rounded_FY22_q2.csv` | 2022-03-31 | " | CSV · expiration only | | — | — | 611,270 |
| 4 | `Active_DACA_Recipients_June_30_2022.pdf` | 2022-06-30 | FY2022 Q3 | PDF · 9 pp | seven tables | 19,460 | 13,720 | 594,120 |
| 4 | `Current_DACA_Pop_Rounded_FY22.csv` | 2022-06-30 | " | CSV · expiration only | | — | — | 594,120 |
| 4 | `Active_DACA_Recipients_Sept_FY22_qtr4.pdf` | 2022-09-30 | FY2022 Q4 | PDF · 9 pp | seven tables | 19,310 | 13,610 | 589,660 |
| 4 | `Active_DACA_Recipients_Sept_FY22_qtr4.csv` | 2022-09-30 | " | CSV · expiration only | | — | — | 589,660 |
| 4 | `Active_DACA_Recipients_Dec_FY23_qtr1.pdf` | 2022-12-31 | FY2023 Q1 | PDF · 11 pp | seven tables | 19,040 | 13,420 | 580,310 |
| 4 | `Current_DACA_Pop_Rounded_FY23_qtr1.csv` | 2022-12-31 | " | CSV · expiration only | | — | — | 580,310 |
| 4 | `Active_DACA_Recipients_March_FY23_qtr2.pdf` | 2023-03-31 | FY2023 Q2 | PDF · 10 pp | seven tables | 19,050 | 13,400 | 578,680 |
| 4 | `Current_DACA_Pop_Rounded_FY23_qtr2.csv` | 2023-03-31 | " | CSV · expiration only | | — | — | 578,680 |
| — | *(no file)* | 2023-06-30 | FY2023 Q3 | — | **never published by USCIS** | — | — | — |
| 4 | `active_daca_recipients_fy23_q4.pdf` | 2023-09-30 | FY2023 Q4 | PDF · 11 pp | seven tables | 17,910 | 12,570 | 544,690 |
| 4 | `current_daca_pop_rounded_fy23_q4.csv` | 2023-09-30 | " | CSV · expiration only | | — | — | 544,690 |
| 5 | `active_daca_recipients_fy2024_q1.xlsx` | 2023-12-31 | FY2024 Q1 | xlsx · 7 sheets | seven tables | 17,430 | 12,240 | 530,110 |
| 5 | `active_daca_recipients_fy2024_q2.xlsx` | 2024-03-31 | FY2024 Q2 | xlsx | " | 16,970 | 12,340 | 528,300 |
| 5 | `active_daca_recipients_fy2024_q3.xlsx` | 2024-06-30 | FY2024 Q3 | xlsx | " | 17,590 | 12,790 | 535,030 |
| 5 | `active_daca_recipients_fy2024_q4.xlsx` | 2024-09-30 | FY2024 Q4 | xlsx | " (Age sheet total 537,726 — unrounded) | 17,680 | 12,430 | 537,730 |
| 5 | `active_daca_recipients_fy2025_q1.xlsx` | 2024-12-31 | FY2025 Q1 | xlsx | " (`Sex` sheet) | 17,540 | 12,310 | 533,280 |
| 5 | `active_daca_recipients_fy2025_q2.xlsx` | 2025-03-31 | FY2025 Q2 | xlsx | " | 17,290 | 12,140 | 525,210 |
| 5 | `active_daca_recipients_fy2025_q3.xlsx` | 2025-06-30 | FY2025 Q3 | xlsx | " (`Total` replaces `TOTAL`) | 17,120 | 11,990 | 515,570 |
| 5 | `active_daca_recipients_fy2025_q4_v1.xlsx` | 2025-09-30 | FY2025 Q4 | xlsx | " | 16,800 | 11,750 | 505,940 |
| 5 | `active_daca_recipients_fy2026_q1_v1.xlsx` | 2025-12-31 | FY2026 Q1 | xlsx | " | 16,470 | 11,540 | 495,320 |
| 5 | `active_daca_recipients_fy2026_q2_v1.xlsx` | 2026-03-31 | FY2026 Q2 | xlsx | " | 15,180 | 10,560 | 455,170 |
| 5 | `active_daca_recipients_fy2026_q3_v1.xlsx` | 2026-06-30 | FY2026 Q3 | xlsx | " | **14,070** | **9,800** | 436,350 |

**Check: FY2026 Q3 (as of 2026-06-30) Georgia 14,070; Atlanta CBSA 9,800** — both
confirmed (`Demographics_FY26_State` row `Georgia | 14070`; `Demographics_FY26_CBSA`
row `Atlanta-Sandy Springs-Roswell, GA | 9800`; total 436,350 on every sheet).

Gaps in the series: no snapshot for 2017-12-31 (the earliest is 2017-09-04), none
for 2018-12-31 (USCIS posted 2018-11-30), and **none for 2023-06-30 (FY2023 Q3)** —
the listing carries the FY2023 Q1, Q2 and Q4 files only, a web search found no
June 30, 2023 file, and every URL pattern USCIS has used 404s for that quarter.

### Era 1 — "DACA Population Data" (2017-09-04 → 2018-11-30; PDF, two CSV companions)

Single-column tables, one table per page group, headed
`Approximate Active DACA Recipients: <Table> / As of <date>`:

| Table | Label column | Value columns | Notes |
|---|---|---|---|
| Country of Birth | country (`Korea, South`, `China, People's Republic`, `Trinidad & Tobago` in 2017; `Trinidad And Tobago` from 2018) | `Number (rounded)` (+ `Percent` 2017 only) | 2017 footnote: countries with fewer than 10 recipients are omitted; 2018 uses `D` |
| State or Territory of Residence | state name | " | "State of residence at the time of most recent application" |
| Core Based Statistical Area | CBSA name | " | "Leading" CBSAs (2017) → all CBSAs with `Non-CBSA` (2018) |
| Sex (2017: "Sex and Age Group" on one page) / Gender (2018) | `Female`, `Male`, `Not available` | " | |
| Age as of <date> | `Under 16`, `16-20`, `21-25`, `26-30`, `31-35`, `36-37` (2019) … | " | the top band moves with the cohort's ageing |
| Marital Status | `Single`, `Married`, `Divorced`, `Widowed`, `Not available` | " | "at time of most recent application" |

The 2017 file rounds to the nearest 100 and carries percentages; from January 2018
values are rounded to the nearest 10 with `D` for cells under 10. `daca_population_
data.csv` (3 columns: label, `Number (rounded)`, `Percent`) and
`DACA_Population_Data_August_31_2018.csv` (the same tables, padded to 16 columns
with empty cells) are the whole PDF stacked vertically, each table starting with its
`Approximate Active DACA Recipients:` title row and a `Grand Total`/`Total` row.
Extraction test (Georgia state row, `pdftotext -layout` + regex on the *State* table):
`Georgia 22,180` from `DACA_Population_Data_August_31_2018.pdf`; the CSV gives the same
at line 225.

### Era 2 — split releases (2019-01-31, 2019-02-28, 2019-04-30; PDF pairs)

USCIS split each month into a **one-page** `Approximate Active DACA Recipients` file
holding only the expiration-month table (`Month/Year Current DACA Expires` ×
`Number (Rounded)` × `Number with Renewal Pending (Rounded)`, e.g. `Feb-19 | 16,050 |
7,900`, `Grand Total | 673,340 | 38,710`) and an eleven-page **`Demographics`** file
holding the COB, State, CBSA, Gender, Age and Marital tables in the era-1 layout.
The naming is the reverse of what a reader expects: **the state and CBSA rows are in
the `Demographics` file.** USCIS's listing numbered the January and February
attachments (`5._`, `6._`, `1_`, `2_`). Extraction test:
`Georgia 21,480` / `Atlanta-Sandy Springs-Roswell, GA 15,190` from
`2_Approximate_Active_DACA_Recipients_Demographics_-_Feb_28_2019.pdf`.

### Era 3 — "Population + Receipts since Injunction" (2019-06-30 → 2020-09-30; PDF)

One 14–16-page file per quarter that opens with **four application tables**
(expiration month with `Number with Renewal Pending`; *Approximate DACA Renewals
Pending with Expired DACA*; *Approximate DACA Initials Pending*; *Approximate Count
of DACA Receipts* — I-821D receipts since the 2018-01-10 injunction, `Approved /
Denied / Pending / Total` by month of previous expiration) **and then** the six
population tables (COB, State, CBSA, Gender, Age, Marital) in the era-1 single-column
layout. Only the expiration table's first column and the six population tables are
this topic. The 2020-03-31 file is named `…Receipts…` but titled *Recipients*
inside. Extraction test: `Georgia 20,900` / `Atlanta-Sandy Springs-Roswell, GA
14,770` / `Grand Total 652,880` from the 2019-09-30 file; the first `Georgia` hit in
the text is the *country* row (`Georgia 10`) in the COB table, which precedes the
State table.

### Era 4 — "Count of Active DACA Recipients" (2020-12-31 → 2023-09-30; PDF + CSV companions)

New template. Every table is headed `Count of Active DACA Recipients / By <breakdown>
/ As of <date>`, and the three long tables (COB, State, CBSA) are printed as **two
side-by-side label/count pairs** on the page (`North Carolina 21,980 Georgia 19,040`
on one text line), so a line-based parser must split each `-layout` line into two
pairs by column position (or use `pdfplumber` word x-positions). Columns are
`<Label> | Count (rounded)` (2020–2021) then `Count (Rounded)1` with a footnote
digit (2022 on); the total row is `Grand Total` (2020–2021) then `TOTAL` (2022 on).
Suppression `D` = "Counts less than 10 are notated with the letter D" (2020–2021
notes) / `D Disclosure standards not met` (table key, 2022 on). The Age table gains
`Average Age`, `Median Age` and `Interquartile Range` rows (e.g. `28.7`, `28.0`,
`25 to 32`). Note 3 defines the population: *"the number of individuals with DACA
expiration on or after <date> as of <date>"*; LPRs and citizens are excluded.

CSV companions: `Active_DACA_Recipients_September_30_2021.csv` carries all seven
tables (357 rows × 4 columns, the paired layout preserved as columns 1–2 and 3–4);
the seven `Current_DACA_Pop*_Rounded_*` / `…_qtr4.csv` files carry **only** the
expiration-month table (41–46 lines: title rows, `TOTAL 1`, one row per month
`Sep-22,10` / `23-Sep,550` — the month format flips between `Mon-YY` and `YY-Mon` —
then the notes). Extraction test: `Georgia 19,310` / `Atlanta-Sandy Springs-Roswell,
GA 13,610` / `TOTAL 589,660` from `Active_DACA_Recipients_Sept_FY22_qtr4.pdf`.

### Era 5 — xlsx workbooks (2023-12-31 → 2026-06-30)

The era-4 tables as seven sheets (see Excel Sheet Structure). Read with
`pl.read_excel(file, sheet_name=<sheet>, read_options={"header_row": 3})`:

`Demographics_FY26_State` (FY2026 Q3): shape (43, 4), columns
`State or Territory of Residence`, `Count (Rounded)1`, `State or Territory of
Residence_1`, `Count (Rounded)1_1` (polars suffixes the duplicated pair).

Sample (rows 0–3):

```
Total      | null   | null           | 436350
California | 123560 | Texas          | 72370
Illinois   | 23130  | North Carolina | 17090
Florida    | 16890  | New York       | 16700
```

Statistics: 29 label/count pairs in the left column and 30 in the right (56 state/
territory labels + `Total`; the remaining rows are footnotes in column A); counts are
strings because `D` appears (min `10`, max `123560` as text). Null counts: 14 / 14 /
13 nulls in the count and right-hand columns (footnote rows and the `Total` row's
empty cells). The other sheets have the same shape: COB (two pairs, 158 countries),
CBSA (two pairs, 65 areas), Sex (4 rows), Age (10 rows incl. `Average Age`, `Median
Age` and an `Interquartile Range` row whose count cell holds text like `28.0 to
36.0`), MaritalStat (6 rows). `Current_DACA_Pop_Rounded_FY26`: (37, 2), `Month of
Current DACA Expiration` (Excel dates, first of the month) × `Active DACA Recipients
(Rounded)` (int), `TOTAL 1` row first.

Categorical columns (FY2026 Q3, both pairs merged):

| Column | Distinct values |
|---|---|
| State or Territory of Residence (56) | Alabama … Wyoming (50), `District Of Columbia`, `Puerto Rico`, `Virgin Islands`, `Northern Marianas Island`, `Armed Forces In The Americas Excluding Canada`, `Not available` (+ `Total`) |
| Core Based Statistical Area (65) | `Los Angeles-Long Beach-Anaheim, CA`, `Non-CBSA`, `New York-Newark-Jersey City, NY-NJ`, `Dallas-Fort Worth-Arlington, TX`, `Houston-Pasadena-The Woodlands, TX`, `Chicago-Naperville-Elgin, IL-IN`, `Riverside-San Bernardino-Ontario, CA`, `Phoenix-Mesa-Chandler, AZ`, **`Atlanta-Sandy Springs-Roswell, GA`**, `San Francisco-Oakland-Fremont, CA`, … (62 named CBSAs), `Other CBSA`, `Non CBSA`, `Not available` |
| Country of Birth (158) | `Mexico`, `El Salvador`, `Guatemala`, `Honduras`, … including **`Georgia`** (the country, 10), historical names (`Soviet Union`/`USSR`, `Yugoslavia`, `Czechoslovakia`, `Netherlands Antilles`), a typo (`Czech Repubic`), and `Not available` |
| Sex | `Female`, `Male`, `Not Available` |
| Age | `19-20`, `21-25`, `26-30`, `31-35`, `36-40`, `41-45`, `Not available`, `Average Age`, `Median Age` (the bottom band was `Under 16`/`16-20` in 2020, `17-20` in FY2025 Q1, `18-20` in FY2025 Q3, `19-20` in FY2026 Q3 — the cohort ages out of the low bands) |
| Marital Status | `Single`, `Married`, `Divorced`, `Widowed`, `Not available` |

Suppression markers: `D` in the count columns of the COB and State sheets (and Age
in some quarters); none in CBSA/Sex/Marital/expiration in FY2026 Q3.

## Detail levels

| Level | Where | Identifier | Georgia rows |
|---|---|---|---|
| national | every table's `Total`/`TOTAL`/`Grand Total` row | — | — |
| state/territory | State table (all eras) | **name** (`Georgia`; also `District Of Columbia`, `Puerto Rico`, …) | 1 |
| CBSA | CBSA table (all eras) | **name** with state suffix (`Atlanta-Sandy Springs-Roswell, GA`); no CBSA code; the 2023 OMB delineation names persist through 2026 for Atlanta while others changed (`Phoenix-Mesa-Scottsdale` → `…-Chandler` in 2024) | 1 (Atlanta is the only Georgia CBSA published) |
| country of birth | COB table | name | n/a (a breakdown, not a geography) |

There is **no county** level. The domain's `county_fips` is NULL on every row; the
Atlanta CBSA is a 29-county metro whose value cannot be assigned to a county. A
future `cbsa` key (or a `geography_type` categorical with the CBSA name) would be
needed to publish the Atlanta row; the state row alone fits the current key shape.

## Year representation

- **Inside the file**: `As of <Month D, YYYY>` on every table (also `Age as of …`,
  which in some quarters lags the snapshot — `By Age on September 30, 2023` in the
  2023-12-31 and 2024-03-31 workbooks; `Age on March 31, 2025` in the FY2025 Q3 and
  Q4 workbooks).
- **Fiscal quarter**: in the filename from FY2022 on (`FY22_qtr4`, `fy2026_q3`),
  derivable for every snapshot: FY = calendar year of the snapshot, +1 for
  December snapshots. Record **both** — `year` as the federal fiscal year with a
  `quarter` (`q1`–`q4`), and the snapshot date (`as_of_date`) in the contract or
  as a column — per the domain rule for legal-status topics ("A point-in-time count
  (active DACA recipients) also names its snapshot date"). Gold does both: the
  contract's `limitations` lists every snapshot date, and since contract 1.1.0 each
  row carries it as the `as_of_date` column (a `date`, determined by `year` and
  `quarter`, so outside the grain). The domain's `month` key does not apply.
- Cadence: month-ends 2017-09-04, 2018-01-31, 03-31, 05-31, 08-31, 11-30,
  2019-01-31, 02-28, 04-30 (nine snapshots that are not all quarter-ends), then
  every fiscal quarter-end from 2019-06-30 through 2026-06-30 except 2023-06-30.
  Off-quarter snapshots should carry the quarter they fall in with a flag, or be
  dropped, so a quarterly series is not padded with month-ends.

## ETL Considerations

1. **Five layouts, one parser per era.** Eras 1–3 are single-column tables; eras 4–5
   print the long tables as two label/count pairs side by side. The PDFs have a real
   text layer: `pdftotext -layout` plus column-position splitting works for eras
   1–3, and `pdfplumber` word x-positions (or the CSV/xlsx companion where one exists)
   for era 4. Prefer the xlsx (era 5) and the full-table CSV (2021-09-30) over the
   PDF where both exist; the expiration-only CSVs do not carry the state row.
2. **"Georgia" appears twice** — as a *country of birth* (10 or `D`) and as a
   *state*. The COB table precedes the State table in every file, so the first text
   match for `Georgia` is the country. Scope every lookup to its table (by the
   `By State or Territory` / `State or Territory of Residence` heading).
3. **Suppression `D`** ("Disclosure standards not met"; 2020–21 notes say counts
   under 10) in COB, State and occasionally Age tables; cast counts with
   `strict=False` → NULL and set `null_meaning` ("fewer than 10; withheld by
   USCIS"). Georgia's state row is never `D`. The 2017 file instead *omits*
   countries under 10 (and rounds to 100 rather than 10).
4. **Rounding**: nearest 10 (nearest 100 in 2017); tables do not sum exactly to the
   total ("Totals may not sum due to rounding"). Do not derive the total from the
   parts. One cell is unrounded (`Demographics_FY24_Age` total 537,726).
5. **Total-row labels vary** — `Total`, `Grand Total`, `TOTAL`, `TOTAL 1`, `TOTAL1`
   (the `1` is a footnote reference). In the expiration-month CSVs the label
   `TOTAL 1` sits next to `"589,660"`, and a naive `(\d[\d,]*)` scan reads
   `1,589,660`. Strip footnote digits from labels before parsing.
6. **Column-header footnote digits** (`Count (Rounded)1`, `Country of Birth1`) and
   **sheet-name drift** (`FY23` sheets inside FY2024 workbooks; `Gender` → `Sex`;
   `Total` vs `TOTAL`) mean sheet and column selection must be by pattern, not exact
   string.
7. **Expiration-month table**: month strings flip between `Mon-YY` (`Sep-22`) and
   `YY-Mon` (`23-Sep`) across CSVs and are Excel dates in the xlsx; the 2019–2020
   version adds `Number with Renewal Pending` (an application count — exclude).
   It is a forward calendar of the *same* recipients, so its rows also sum to the
   total; publish it, if at all, as a separate breakdown (`expiration_month`), not
   as a time series.
8. **Era-3 files carry application tables first.** The I-821D receipts, renewals-
   pending and initials-pending tables (with `Approved / Denied / Pending` columns)
   are the excluded performance series; a parser must skip to the
   `Approximate Active DACA Recipients: Country of Birth` heading.
9. **Age bands are not stable** (`Under 16`/`16-20` … `36-37` in 2019; `36-39` in
   2021–22; `36-40` from 2023; `41-45` by 2026; the lowest band rises from `Under
   16` to `19-20`). An `age_group` categorical needs a harmonized vocabulary or should
   be dropped in favour of the average/median rows. The `Interquartile Range` row is
   text (`25 to 32`).
10. **CBSA names follow OMB delineations** and changed mid-series for several metros
    (Phoenix, Houston, San Francisco, Milwaukee); Atlanta's did not. If a CBSA key
    is added, map names to CBSA codes through a delineation file, by era.
11. **Federal fiscal year + snapshot date.** `year` is the fiscal year (a December
    snapshot belongs to the *next* FY: 2025-12-31 = FY2026 Q1). State this in the
    contract's `limitations`, the reverse of the enforcement topics' warning. Keep
    the snapshot date; a chart of "FY2026 Q1" needs the December 31 date to be read
    correctly.
12. **Missing quarter.** FY2023 Q3 (2023-06-30) was never published; the gold series
    must break there (year-partition present, quarter absent), and the contract's
    `value_coverage`/`limitations` should name it. Pre-FY2020 month-ends are not
    quarter-ends.
13. **Published aggregate, exempt from the platform's disclosure rule** — USCIS has
    already rounded and suppressed; list the topic in
    `IMMIGRATION_DOMAIN_CONFIG["disclosure_control"]["exempt_topics"]`.
14. **Georgia's series is nearly flat until 2025 and then falls fast** (22,180 in
    August 2018; 19,000–20,000 through 2022; 17,430 at end-2023; 14,070 by June
    2026). That is real (renewal lapses and the 2025 policy environment), not a
    parsing artefact — but confirm each quarter against the national total's
    trajectory before publishing.

## Gold Schema Classification

Bronze has no columns in the tabular sense; the table maps the document fields.

| Document field | Gold Role | Gold Name | Notes |
|---|---|---|---|
| `As of <date>` | fact_key | `year` (+ `quarter`, `as_of_date`) | federal fiscal year; `quarter` `q1`–`q4`; snapshot date kept |
| State table row `Georgia` | fact_key | (state detail level, `county_fips` NULL) | Georgia only; other states not published by this platform |
| CBSA table row `Atlanta-Sandy Springs-Roswell, GA` | fact_key (proposed) | `cbsa` / `geography_type` | requires a new key in `IMMIGRATION_DOMAIN_CONFIG`; otherwise not_in_gold |
| Count in State / CBSA rows | fact_metric | `num_active_daca_recipients` | `unit: count`, **`key_metric: True`**; rounded to 10; `D` → NULL |
| Country of Birth table | fact_categorical (optional) | `birth_country` | national only — no Georgia × country cross exists; likely not_in_gold for a Georgia platform |
| Sex / Age / Marital Status tables | fact_categorical (optional) | `demographic` (sex), `age_group`, `marital_status` | **national only** (no state cross) — not_in_gold for Georgia rows |
| Month of Current DACA Expiration table | fact_categorical (optional) | `expiration_month` | national only; forward calendar |
| `Average Age`, `Median Age`, `Interquartile Range` | not_in_gold | — | national only; text IQR |
| `Number with Renewal Pending` (2019–2020) | not_in_gold | — | application count (excluded series) |
| I-821D receipts / pending tables (era 3) | not_in_gold | — | performance series, excluded |
| `Percent` (2017) | not_in_gold | — | derivable |
| National `Total` rows | fact_metric (state-level context) | — | keep as a national comparison only if a `geography_type` design is adopted |
| Notes, table keys, source lines | not_in_gold | — | cite in `limitations` |

Because every breakdown other than state and CBSA is published **nationally only**,
the Georgia fact table reduces to `year` × `quarter` × geography (state, and Atlanta
CBSA if keyed) × `num_active_daca_recipients`, with the national total available as
context. The demographic and country tables are national and belong, if anywhere, to
a national context table rather than to Georgia rows.

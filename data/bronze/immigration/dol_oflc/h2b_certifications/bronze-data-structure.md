# h2b_certifications — Bronze Data Structure

## Overview

- Topic: h2b_certifications
- Source: dol_oflc — U.S. Department of Labor, Employment and Training
  Administration, Office of Foreign Labor Certification (OFLC) **H-2B temporary
  non-agricultural labor certification** program disclosure data (Form ETA-9142B),
  from the OFLC Performance Data page
- Files: **35 files, 289.3 MB**, spanning federal fiscal years **FY2020–FY2026 Q3**:
  - 7 main disclosure workbooks (one per fiscal year; 9,401–17,674 rows × 113–126
    columns; one row per application)
  - 7 Appendix A "additional worksites" workbooks (57,691–117,607 rows × 13 columns;
    one row per extra worksite)
  - 14 record-layout PDFs (one per workbook) and 7 selected-statistics PDFs (OFLC's
    one-page fiscal-year summary: national applications processed by outcome and
    positions requested / certified every year, plus the top 10 states of employment)
- Unreadable files: none. `H-2B_Disclosure_Data_FY2023_Q4.xlsx` and
  `H-2B_Disclosure_FY2024_Q4.xlsx` contain `#NAME?` formula-error cells in
  `ADDITIONAL_WAGE_CONDITIONS`; `polars.read_excel` (fastexcel) aborts on them unless
  that column is forced to string (ETL consideration 8). The repo's
  `read_bronze_file` (pandas/openpyxl) reads them without help.
- Year representation: **federal fiscal year (Oct 1 – Sep 30), in the filename only**
  (`FY2025_Q4`; FY2020 and FY2021 are annual files). No year column. The fiscal year
  is defined on **`DECISION_DATE`** (each file holds the applications whose final
  determination was issued in that year — record-layout "Reporting Period"),
  verified per file below. **FY2026_Q3 is a partial year** (decisions 2025-11-03 to
  2026-06-30, cumulative from October 1); DOL will supersede it with the Q4 file.
- Filename-to-data year offset: none. Note DOL's irregular basenames:
  `H2B_Disclosure_Data_FY2020.xlsx` (no hyphen — the FY2020 H-2B file **does** exist
  on the page under this name), `H-2B_Disclosure_FY2024_Q4.xlsx` (no `_Data`),
  `H2B_FY2020_Appendix_A.xlsx`.
- Detail levels: **state and county** of the first worksite (`WORKSITE_STATE`,
  `WORKSITE_COUNTY`, city, ZIP, MSA/OES area); Appendix A adds further worksites with
  city/state/MSA but **no ZIP and, from FY2022 to FY2025, no county** (100% NULL).
  County is a **name** (`FULTON`), never FIPS; FY2026 Q3 switches to `FULTON COUNTY`.
- Percentage scale: none. Counts of workers/positions, dollar wage rates
  (`BASIC_WAGE_RATE_FROM/TO` per `PER`, 99% `Hour`), hours.
- Checksums generated: 2026-09-23

## Source Provenance

Copied from `_provenance.md` (written by the downloader).

- **Source URL**: https://www.dol.gov/agencies/eta/foreign-labor/performance (every
  file link is read from the page at run time; finished years under
  `https://www.dol.gov/sites/dolgov/files/ETA/oflc/pdfs/`, the FY2026 Q3 disclosure
  workbook under `https://www.dol.gov/media/`, the FY2026 Q3 appendix and PDFs under
  `…/oflc/pdfs/FY26Q3/`). Per-file URLs are in `_provenance.md`.
- **Retrieved**: 2026-09-23 (UTC)
- **Method**: scripted fetch —
  `uv run python -m src.etl.immigration.dol_oflc.download --topics h2b_certifications`
  (re-runnable; existing files skipped; `--force` re-downloads). Files are selected by
  regex on program, kind, fiscal year and quarter; DOL's basenames are kept. Transport:
  the HTML page is served only over HTTP/2 (`_download.get_text` falls back to
  `curl --http2`); file URLs need the page's `Referer` + `Sec-Fetch-Site: same-origin`
  (a browser's click on the link; direct navigations and every `HEAD` get 403) and
  Akamai's bot-manager cookie, obtained from a one-byte `Range` request to a
  record-layout PDF before the first `.xlsx`.
- **Coverage**: federal fiscal years FY2020–FY2025 (October 1, 2019 through
  September 30, 2025), complete; plus FY2026 through Q3 (October 1, 2025 through
  June 30, 2026), a partial year that later releases will supersede.
- **Cumulative rule**: the page states each data set is cumulative for the fiscal
  year, so only the newest quarter listed per year is taken (Q4 for finished years).
- **Appendices** — what each holds (from the FY2025 record layouts) and the decision:
  - **Appendix A (collected)**: additional worksites — `CASE_NUMBER`, `WORKSITE_CITY`,
    `WORKSITE_STATE`, `WORKSITE_COUNTY`, `MSA_NAME_OES_AREA_TITLE`,
    `ADDITIONAL_EMPLOYMENT_INFORMATION`, `CREW_ID`, `TOTAL_WORKERS`, `BEGIN_DATE`,
    `END_DATE`, `BASIC_WAGE_RATE_FROM/TO`, `PER`. Worksite geography and per-crew
    worker counts → collected.
  - **Appendix C (not collected)**: foreign labor recruiters — recruiter name,
    employer name, city/state/postal code/country/province of the *recruiter*. No
    worksite or employment detail.
  - **Appendix D (not collected)**: employer-clients of job contractors — client legal
    and trade name, address, FEIN, NAICS, point-of-contact name/address/phone/email.
    The client's business address is not a worksite (the worksite is on the main file
    and Appendix A). Could be added later if a "who uses contractors" view is wanted.
- **Citation**: U.S. Department of Labor, Employment and Training Administration,
  Office of Foreign Labor Certification, H-2B program disclosure data and selected
  statistics (OFLC Performance Data); analyzed by Georgia Civic Data.

## File Checksums

Generated: 2026-09-23 (SHA-256; identical to the table in `_provenance.md`)

| File | SHA-256 |
|------|---------|
| H-2B_Appendix_A_FY2021.xlsx | 44707507b771a7eb9caaa7373197a5264e02239d059665863e54333ba8accc9f |
| H-2B_Appendix_A_FY2022_Q4.xlsx | 9a17be40cccc6fb69ad875d88effa99a253bc9916856cb6ca26ae5a10d2fc8cb |
| H-2B_Appendix_A_FY2023_Q4.xlsx | f8065b8e0d233b3f68e5338a374d681da573f6098f59ba83fabf957455c1f3f1 |
| H-2B_Appendix_A_FY2024_Q4.xlsx | 71b32d3b157f625a64dc6b7de27f3c80ff0a3fc3288caf7fd6e81662cda3912c |
| H-2B_Appendix_A_FY2025_Q4.xlsx | 652013eaccc8a7ef04e6a8472421b33349a905e789e3a383a74a9094fb665d57 |
| H-2B_Appendix_A_FY2026_Q3.xlsx | 364c1b52432742e91d7d0b6a01fd998d1efe66c7e00e3ceb2ecbf0dc4fbbc797 |
| H-2B_Appendix_A_Record_Layout_FY2020.pdf | e30db9bf5885dc59fa53b575ee3da0dcba7e7ac94ccd4c2993ab6a85c00daf98 |
| H-2B_Appendix_A_Record_Layout_FY2021.pdf | b3316c4d2cdd0b8ff3b29567b8de3a97d42f886e846c06920d8e6fbf00b240d4 |
| H-2B_Appendix_A_Record_Layout_FY2022_Q4.pdf | 3dd4c32f1e2c0b337ca0fe2409918b39577b3b21b29e12609e0720c7c0ab92b5 |
| H-2B_Appendix_A_Record_Layout_FY2023_Q4.pdf | e2fc20519146325f2c979ee9ae3d404c5ba1aba6a11b31c6eda0c2199d6ddb1d |
| H-2B_Appendix_A_Record_Layout_FY2024_Q4.pdf | ea0ce37d989a24f686528f2cf5d15053215b11dfdd6a93e50fc5ac379a825c62 |
| H-2B_Appendix_A_Record_Layout_FY2025_Q4.pdf | 8156af8b2a9f28e0e7c568e56e317ed354e9f8cd5f41d3fd3612cfc7a276c2f7 |
| H-2B_Appendix_A_Record_Layout_FY2026_Q3.pdf | b68097073e2ba9ce81c03a3afdffe6abf57a604e7da79992e7b19c1a3c738271 |
| H-2B_Disclosure_Data_FY2021.xlsx | 324ddfbc8d464d39f80b4c1baaf6f23f7e8d0b787f692e268dd6a4a02a0cfb8f |
| H-2B_Disclosure_Data_FY2022_Q4.xlsx | bdeda22e2c864420a4bc728858e83e36a1a4ad7c75dbf2e825c4de3703251f0f |
| H-2B_Disclosure_Data_FY2023_Q4.xlsx | 93b4c9390d62fb29f6c7132c0a0abf0e09670d7efe59c2ed08361eaff317fb10 |
| H-2B_Disclosure_Data_FY2025_Q4.xlsx | 505d8dd5c35623f86afde82f123891fd5030b568ddffdfc2d656d9f64351e436 |
| H-2B_Disclosure_Data_FY2026_Q3.xlsx | 66f8f95fcc4f04eca06c6f379636b20c13edd092ecef5ef59f7dd22fbc5e1d6d |
| H-2B_Disclosure_FY2024_Q4.xlsx | fbda2de31530ccf332a8af47afe02af0e0272beeed194f61262c320be35d0961 |
| H-2B_Record_Layout_FY2020.pdf | 2d98fe8cc9c7e37a50e8492e6bea1c93afe41aeb4ebb8058dd0f7783d91166e0 |
| H-2B_Record_Layout_FY2021.pdf | 5d518ee43d3170e18a72a6cebc0ed87b977792e8c84543fa1b058eefba995bf4 |
| H-2B_Record_Layout_FY2022_Q4.pdf | 8e66f1157efc3ebd9c125bfe578a33e370b98589d899fa11601764a8725612b9 |
| H-2B_Record_Layout_FY2023_Q4.pdf | a5660a3e75fce83e8c6a7f3c85d0170bc1457ae506eb28679578c1e93145aee5 |
| H-2B_Record_Layout_FY2024_Q4.pdf | fc598bcdb5d932f29abc4d75b5dfcdc41952d197a1a77c344dcf34b3a3910524 |
| H-2B_Record_Layout_FY2025_Q4.pdf | 4059e661e7703d72bbe366956f5455524a951c825527605593838328bd2dedbc |
| H-2B_Record_Layout_FY2026_Q3.pdf | 886342196054dead0239d32e0a2312512388b0f8266f6b5fbb71e985e61fa3e3 |
| H-2B_Selected_Statistics_FY2020_Q4.pdf | f9939fe4fef77aca7fe35be9e617180dfe8cdcc11764ab35dd1e1f6ae809a4d0 |
| H-2B_Selected_Statistics_FY2021.pdf | 0d5ea007325a28decaa91a6530aac1a8608a033f5e37b713e71248d913d36fc5 |
| H-2B_Selected_Statistics_FY2022_Q4.pdf | 51bba3865afeff9fc1606cb2ee69418e315508cde797957b90df9a319a2ecbe0 |
| H-2B_Selected_Statistics_FY2023_Q4.pdf | 3fd5daa45ff03cc6d55d3554d9d2498699d0f39ec81f403faf6e2000b1e201e5 |
| H-2B_Selected_Statistics_FY2024_Q4.pdf | a55e022147332c0daf5b7b3d6f5e9d16d3ce2835445c3b54fbead7a4db0b00d8 |
| H-2B_Selected_Statistics_FY2025_Q4.pdf | 5a179ea11bdf82f1f9d9fdc57838413687e7410c93f67eb8b9bd9fca7fa206ed |
| H-2B_Selected_Statistics_FY2026_Q3.pdf | 511146abcef2e5cefa38ee705145f3d3f4f6707f6f3685c40ece853b1d190de7 |
| H2B_Disclosure_Data_FY2020.xlsx | 72a484e084ae27bb8385850515f7e5419a8416585e1a096ef0d3883434b9c59d |
| H2B_FY2020_Appendix_A.xlsx | c613561a3ce87383c533667d2f1fcfc5bfd1876b6ba9dccaf869b40510c605db |
| census_geocoder_worksites.csv | 1311241579e93ab5d883e5ee1dc7858ca0d745d14abc1fbbb56acfd0792e2420 |
| tl_2020_13_county20.zip | e73f04b4b56abc2fe8b780994725524000c725ae486a0a7befb7fa087232aaee |

## Excel Sheet Structure

Every workbook has **one sheet** with a single header row (no banners, legends or
summaries). Sheet names vary and carry no extra information; read sheet 0 by position.

| File | Sheet | Notes |
|------|-------|-------|
| `H2B_Disclosure_Data_FY2020.xlsx` | `H-2B_FY2020Q4` (Data) | 9,401 × 113 |
| `H-2B_Disclosure_Data_FY2021.xlsx` | `H-2B_FY2021Q4` (Data) | 9,798 × 113 |
| `H-2B_Disclosure_Data_FY2022_Q4.xlsx` | `H-2B_Disclosure_Data_FY2022_Q4` (Data) | 14,401 × 113 |
| `H-2B_Disclosure_Data_FY2023_Q4.xlsx` | `H-2B_Disclosure_Data_FY2023_Q4` (Data) | 15,501 × 113 |
| `H-2B_Disclosure_FY2024_Q4.xlsx` | `H-2B_Disclosure_Data_FY2024_Q4` (Data) | 17,674 × 124 |
| `H-2B_Disclosure_Data_FY2025_Q4.xlsx` | `H-2B_Disclosure_Data_FY2025_Q4` (Data) | 17,553 × 126 |
| `H-2B_Disclosure_Data_FY2026_Q3.xlsx` | `H-2B_Disclosure_Data_FY2026_Q3` (Data) | 17,075 × 125 |
| `H2B_FY2020_Appendix_A.xlsx` | `H2B_AddendumA_FY2020Q4` (Data) | 62,491 × 13 |
| `H-2B_Appendix_A_FY2021.xlsx` | `H-2B_Addendum_A_FY2021Q4` (Data) | 63,959 × 13 |
| `H-2B_Appendix_A_FY2022_Q4.xlsx` | `H-2B_Addendum_A_FY2022_Q4` (Data) | 57,691 × 13 |
| `H-2B_Appendix_A_FY2023_Q4.xlsx` | `H-2B_Appendix_B_FY2023_Q4` (Data; DOL's sheet name says B, content is Appendix A) | 61,254 × 13 |
| `H-2B_Appendix_A_FY2024_Q4.xlsx` | `H-2B_App_A_FY2024_Q4` (Data) | 73,241 × 13 |
| `H-2B_Appendix_A_FY2025_Q4.xlsx` | `H-2B_App_A_FY2025_Q4` (Data) | 75,947 × 13 |
| `H-2B_Appendix_A_FY2026_Q3.xlsx` | `H-2B_Appendix_A_FY2026_Q3` (Data) | 117,607 × 13 |

No within-file concatenation. Fiscal years are stacked from the main files; Appendix A
joins on `CASE_NUMBER` when needed.

## Summary

One row per **H-2B application** (Form ETA-9142B): the employer, the non-agricultural
occupation (SOC — landscaping and groundskeeping is 33% of applications and 38% of
certified positions nationally; hotel housekeeping, restaurant cooks, construction
laborers, amusement attendants follow), the number of workers **requested** and
**certified**, the cap-subject/cap-exempt split of the request, the wage range, the
employment period, the nature of the temporary need (peakload/seasonal/one-time/
intermittent), and the first worksite (city/state/ZIP/county/MSA). The metric users
want is **positions certified**: DOL's "positions certified" total is the sum of
`TOTAL_WORKERS_CERTIFIED` (232,434 in FY2025, matching the PDF). Georgia is a mid-size
H-2B state — **6,289 positions certified in FY2025** (2.7% of the national total; below
the top-10 cut-off of 6,987, so DOL's PDFs never list Georgia) across 330
applications, concentrated in metro Atlanta (Fulton, Cobb, Gwinnett, DeKalb), Glynn
(coastal resorts) and Hall. Appendix A lists the additional worksites of multi-site
applications (60% of applications attach one); its `TOTAL_WORKERS` is per crew and is
not the certified count.

## Measure-Family Assessment

- **Families found**: 1 (plus the wage offer, split off on 2026-09-25 - below)
- **Verdict**: SINGLE TOPIC

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | An OFLC labor-certification determination on an H-2B application (the certified job slots) | `TOTAL_WORKERS_CERTIFIED` (key), `TOTAL_WORKERS_REQUESTED` (same event; denominator of the certification share), `CAP_SUBJECT_WORKERS` + `CAP_EXEMPT_WORKERS` (subset hierarchy of the requested count, FY2024+), count of applications (rows, same event) | `num_positions_certified` | `h2b_certifications` (this topic) |
| 2 | The wage offered on the certified positions (a price) | `BASIC_WAGE_RATE_FROM` where `PER = 'Hour'` (position-weighted average), its N (positions) and applications | `avg_hourly_wage_offer` | `h2b_wage_offers` (built 2026-09-25; doc-only bronze dir `../h2b_wage_offers/`) |

§2a membership: requested = component/denominator; cap-subject and cap-exempt are a
partition of requested (subset hierarchy); applications = count of the same event;
the wage was first classified here as a same-event statistic; on 2026-09-25 §2a was
applied strictly and it became its own topic: a wage is a price, not a count of job
slots - the key-metric choice between it and positions certified is arbitrary, the
summary needs "and", it covers only hourly-paid certified applications and does not
sum across a breakdown, and no serving surface could chart it inside this table.
`NATURE_OF_TEMPORARY_NEED` is an application attribute and is served as the
`nature_of_need` categorical (contract 1.1.0, 2026-09-25). Hours, employment
period, education and recruiter flags are attributes of the same event. Appendix A
adds no metric of its own (its `TOTAL_WORKERS` is a per-crew allocation of the same
positions). No second event noun exists in this source, unlike H-2A's housing.

## Cross-check against DOL's selected statistics

| Fiscal year | PDF national positions requested / certified | Bronze Σ `TOTAL_WORKERS_REQUESTED` / `TOTAL_WORKERS_CERTIFIED` | PDF applications processed | Bronze rows | Bronze Georgia Σ certified (`WORKSITE_STATE = 'GA'`) |
|---|---|---|---|---|---|
| FY2020 | 188,564 / 160,557 | 188,564 / 160,557 | 9,401 | 9,401 | 3,958 |
| FY2021 | 206,011 / 181,451 | 206,011 / 181,451 | 9,798 | 9,798 | 3,745 |
| FY2022 | 267,986 / 211,254 | 267,986 / 211,254 | 14,401 | 14,401 | 5,870 |
| FY2023 | 274,037 / 211,666 | 274,037 / 211,666 | 15,502 (outcome rows sum to 15,501) | 15,501 | 5,744 |
| FY2024 | 301,881 / 243,798 | 301,881 / 243,798 | 17,674 | 17,674 | 6,271 |
| FY2025 | 319,205 / 232,434 | **319,205 / 232,434** | 17,553 | **17,553** | **6,289** |
| FY2026 Q3 | 286,397 / 206,642 | 286,397 / 206,642 | 17,075 | 17,075 | 5,993 |

Every PDF prints the national positions requested and certified and the applications
processed by outcome (certified, denied, withdrawn, rejected), and every figure matches
the bronze exactly, with one exception: FY2023's PDF prints "Total Processed" as
15,502, one more than its own four outcome rows (12,054 + 1,340 + 2,000 + 107 =
15,501, the bronze row count). **No Georgia figure exists in any H-2B PDF** — the top-10 states of
employment end at South Carolina 6,987 (3.0%) in FY2025, above Georgia's 6,289. The
definition carried over from the H-2A cross-check (Σ certified workers by first
worksite state) is the same field family here.

## Eras

### Main disclosure file — per-file summary

| File | Rows (= unique `CASE_NUMBER`) | `DECISION_DATE` min → max | GA rows | GA Σ certified / requested | National Σ certified / requested | GA `WORKSITE_COUNTY` NULL |
|---|---|---|---|---|---|---|
| `H2B_Disclosure_Data_FY2020.xlsx` | 9,401 | 2019-10-01 → 2020-09-30 | 160 | 3,958 / 4,595 | 160,557 / 188,564 | 0 (one value `FULTON(ATLANTA)`) |
| `H-2B_Disclosure_Data_FY2021.xlsx` | 9,798 | 2020-10-01 → 2021-09-30 | 172 | 3,745 / 4,470 | 181,451 / 206,011 | 0 |
| `H-2B_Disclosure_Data_FY2022_Q4.xlsx` | 14,401 | 2021-10-01 → 2022-09-30 | 299 | 5,870 / 7,650 | 211,254 / 267,986 | 2 |
| `H-2B_Disclosure_Data_FY2023_Q4.xlsx` | 15,501 | 2022-10-03 → 2023-09-30 | 295 | 5,744 / 8,492 | 211,666 / 274,037 | 7 |
| `H-2B_Disclosure_FY2024_Q4.xlsx` | 17,674 | 2023-10-02 → 2024-09-30 | 338 | 6,271 / 8,360 | 243,798 / 301,881 | 0 |
| `H-2B_Disclosure_Data_FY2025_Q4.xlsx` | 17,553 | 2024-10-01 → 2025-09-30 | 330 | 6,289 / 8,484 | 232,434 / 319,205 | 7 |
| `H-2B_Disclosure_Data_FY2026_Q3.xlsx` | 17,075 | 2025-11-03 → 2026-06-30 | 328 | 5,993 / 8,178 | 206,642 / 286,397 | 1 (values carry a ` COUNTY` suffix) |

`CASE_STATUS` counts per file (values are exactly as written; note that `Withdrawn`
has **no** `Determination Issued - ` prefix, unlike H-2A):

| File | Certification | Certification (Returned) | Partial Certification | Partial Certification (Returned) | Withdrawn | Denied | Rejected |
|---|---|---|---|---|---|---|---|
| FY2020 | 6,759 | 976 | 282 | 39 | 849 | 442 | 54 |
| FY2021 | 8,227 | — | 252 | — | 690 | 499 | 130 |
| FY2022 | 11,055 | 254 | 254 | 4 | 1,177 | 1,440 | 217 |
| FY2023 | 11,441 | 379 | 227 | 7 | 2,000 | 1,340 | 107 |
| FY2024 | 13,462 | 428 | 244 | 5 | 1,883 | 1,571 | 81 |
| FY2025 | 13,199 | 351 | 294 | 6 | 2,396 | 1,221 | 86 |
| FY2026 Q3 | 10,978 | 1,273 | 240 | 21 | 3,555 | 946 | 62 |

"(Returned)" marks a certification the employer RETURNED TO OFLC unused (corrected
2026-09-25; the earlier gloss "returned to the employer for filing with USCIS" had no
source and is wrong). The record layout lists the status without defining it; DOL's
H-2B FAQs describe the procedure: an employer may return a certification it no longer
needs - most often because the H-2B visa cap was reached - by emailing the Chicago NPC
("H-2B Cert Return Notification"), and may then file a new application for the same
job with a later start date; the option exists only for unused certifications
(https://www.dol.gov/sites/dolgov/files/ETA/oflc/pdfs/H-2B_Visa-Cap_FAQs_03.06.2020.pdf;
also DOL's H-2B stakeholder webinar slides, December 2020-2025). DOL still counts a
returned certification as certified (the national outcome counts match its PDFs only
with the fold). Georgia: 14 FY2020 applications (399 positions), 5 FY2022 (52), 6
FY2023 (195), 7 FY2024 (88), 6 FY2025 (121), 37 FY2026 Q3 (1,198 - 20% of the partial
year's positions certified). `Rejected` is an incomplete filing bounced without a
determination on the merits.

### Era 1: FY2020–FY2023 (113 columns)

The FLAG-era base layout; identical column sets in all four files. Compared with
Era 3 (FY2025) it lacks: `CAP_SUBJECT_WORKERS`, `CAP_EXEMPT_WORKERS`, `EMPLOYER_FEIN`,
`AGENT_AGREEMENT_ATTACHED`, `AGENT_MSPA_ATTACHED`, `JOB_ORDER_TO_SWA`,
`APPENDIX_A_ATTACHED`, `EMP_MSPA_ATTACHED`, `JOB_CONTRACT_EXISTS`,
`AGREEMENTS_ATTACHED`, `APPENDIX_C_ATTACHED`, `PREPARER_MIDDLE_INITIAL`,
`LAWFIRM_BUSINESS_FEIN`, `PREPARER_FEIN`, and names the preparer's middle name
`PREPARER_MIDDLE_NAME`. `CAP_EXEMPT` is a real Y/N here (FY2023: `N` 13,551, `Y`
1,950) — the cap-exempt/subject worker *counts* only arrive in FY2024.
`TYPE_OF_EMPLOYER` values: `Individual Employer`, `Job Contractor - Joint Employer`.
FY2022–FY2023 carry `#NAME?` error cells in `ADDITIONAL_WAGE_CONDITIONS` (FY2023 only
of the two, plus FY2024). FY2020 has one Georgia county spelled `FULTON(ATLANTA)`.

<!-- H2B_Disclosure_Data_FY2020.xlsx: 9,401 rows x 113 cols -->
#### Sample Data (H2B_Disclosure_Data_FY2020.xlsx, 5 rows, key columns, transposed)

| column | row 1 | row 2 | row 3 | row 4 | row 5 |
|---|---|---|---|---|---|
| CASE_NUMBER | H-400-20002-223850 | H-400-19296-105257 | H-400-19309-126030 | H-400-19345-191299 | H-400-19317-144381 |
| CASE_STATUS | Determination Issued - Certificati | Determination Issued - Certificati | Withdrawn | Determination Issued - Certificati | Withdrawn |
| RECEIVED_DATE | 2020-01-02 00:22:45.370000 | 2019-10-23 17:13:50.720000 | 2019-11-04 21:15:34.440000 | 2019-12-10 21:08:58.730000 | 2019-11-13 15:01:51.740000 |
| DECISION_DATE | 2020-01-27 | 2019-11-26 | 2020-01-02 | 2020-01-30 | 2019-11-21 |
| CAP_EXEMPT | No | No | No | No | No |
| NATURE_OF_TEMPORARY_NEED | Peakload | Peakload | Peakload | Seasonal | Peakload |
| TYPE_OF_EMPLOYER | Individual Employer | Individual Employer | Individual Employer | Individual Employer | Individual Employer |
| EMPLOYER_STATE | NC | CA | TX | TX | VA |
| NAICS_CODE | 56173 | 56173 | 56173 | 444220 | 42332 |
| SOC_CODE | 37-3011.00 | 37-3011.00 | 37-3011.00 | 45-2092.01 | 47-2044.00 |
| SOC_TITLE | Landscaping and Groundskeeping Wor | Landscaping and Groundskeeping Wor | Landscaping and Groundskeeping Wor | Nursery Workers | Tile and Marble Setters |
| JOB_TITLE | Landscape Worker | Landscape Laborer  | Landscape Laborers | LABORER | Tile Setter |
| TOTAL_WORKERS_REQUESTED | 25 | 10 | 21 | 1 | 20 |
| TOTAL_WORKERS_CERTIFIED | 25 | 10 |  | 1 |  |
| REQUESTED_BEGIN_DATE | 2020-04-01 | 2020-01-20 | 2020-02-01 | 2020-03-01 | 2020-01-28 |
| REQUESTED_END_DATE | 2020-12-01 | 2020-09-30 | 2020-11-29 | 2020-11-30 | 2020-09-15 |
| EMPLOYMENT_BEGIN_DATE | 2020-04-01 | 2020-01-20 |  | 2020-03-01 |  |
| EMPLOYMENT_END_DATE | 2020-12-01 | 2020-09-30 |  | 2020-11-30 |  |
| BASIC_WAGE_RATE_FROM | 14.87 | 15.6 | 14.42 | 12.38 | 29.39 |
| BASIC_WAGE_RATE_TO | 19.0 | 15.6 |  | 12.38 | 29.39 |
| PER | Hour | Hour | Hour | Hour | Hour |
| WORKSITE_CITY | Greensboro | Escondido  | Austin | HARPER | New York |
| WORKSITE_STATE | NC | CA | TX | TX | NY |
| WORKSITE_POSTAL_CODE | 27409 | 92027 | 78733 | 78631 | 10019 |
| WORKSITE_COUNTY | GUILFORD | SAN DIEGO | TRAVIS | KERR | NEW YORK |
| MSA_NAME_OES_AREA_TITLE | GREENSBORO-HIGH POINT, NC MSA | SAN DIEGO-CARLSBAD, CA | AUSTIN-ROUND ROCK, TX | HILL COUNTRY REGION OF TEXAS NONME | NEW YORK-NEWARK-JERSEY CITY, NY-NJ |
| OTHER_WORKSITE_LOCATION | Y | Y | Y | Y | N |

#### Statistics (H2B_Disclosure_Data_FY2020.xlsx, metric and date columns)

| statistic | TOTAL_WORKERS_REQUESTED | TOTAL_WORKERS_CERTIFIED | BASIC_WAGE_RATE_FROM | BASIC_WAGE_RATE_TO | ANTICIPATED_NUMBER_OF_HOURS | RECEIVED_DATE | DECISION_DATE | EMPLOYMENT_BEGIN_DATE | EMPLOYMENT_END_DATE |
|---|---|---|---|---|---|---|---|---|---|
| count | 9401.0 | 8056.0 | 9401.0 | 5239.0 | 9393.0 | 9401 | 9401 | 8056 | 8056 |
| null_count | 0.0 | 1345.0 | 0.0 | 4162.0 | 8.0 | 0 | 0 | 1345 | 1345 |
| mean | 20.057866184448464 | 19.930114200595828 | 61.9180034038932 | 115.89412101546097 | 40.6281177472586 | 2020-01-23 18:14:05.66 | 2020-03-10 23:55:05.90 | 2020-04-20 15:34:29.91 | 2020-12-01 01:50:06.55 |
| std | 38.91419710407575 | 37.372534709681 | 1608.8731776907616 | 2413.8011523868677 | 31.363521513728276 |  |  |  |  |
| min | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 2019-07-03 00:04:32.88 | 2019-10-01 | 2019-10-01 | 2019-12-15 |
| 25% | 6.0 | 6.0 | 12.96 | 13.5 | 40.0 | 2020-01-02 00:10:10.63 | 2020-02-03 | 2020-04-01 | 2020-11-01 |
| 50% | 11.0 | 11.0 | 14.42 | 15.3 | 40.0 | 2020-01-02 08:02:17.88 | 2020-02-25 | 2020-04-01 | 2020-11-30 |
| 75% | 21.0 | 21.0 | 16.03 | 18.0 | 40.0 | 2020-01-04 18:08:35.59 | 2020-03-30 | 2020-04-01 | 2020-12-15 |
| max | 1850.0 | 1842.0 | 110822.0 | 110822.0 | 3040.0 | 2020-09-28 10:40:05.22 | 2020-09-30 | 2020-11-26 | 2023-09-30 |

#### Null Counts (H2B_Disclosure_Data_FY2020.xlsx, key columns)

| Column | Nulls | Share |
|---|---|---|
| CASE_NUMBER | 0 | 0.0% |
| CASE_STATUS | 0 | 0.0% |
| RECEIVED_DATE | 0 | 0.0% |
| DECISION_DATE | 0 | 0.0% |
| CAP_EXEMPT | 0 | 0.0% |
| NATURE_OF_TEMPORARY_NEED | 2 | 0.0% |
| TYPE_OF_EMPLOYER | 2 | 0.0% |
| EMPLOYER_STATE | 6 | 0.1% |
| NAICS_CODE | 4 | 0.0% |
| SOC_CODE | 0 | 0.0% |
| SOC_TITLE | 1 | 0.0% |
| JOB_TITLE | 0 | 0.0% |
| TOTAL_WORKERS_REQUESTED | 0 | 0.0% |
| TOTAL_WORKERS_CERTIFIED | 1,345 | 14.3% |
| REQUESTED_BEGIN_DATE | 0 | 0.0% |
| REQUESTED_END_DATE | 0 | 0.0% |
| EMPLOYMENT_BEGIN_DATE | 1,345 | 14.3% |
| EMPLOYMENT_END_DATE | 1,345 | 14.3% |
| BASIC_WAGE_RATE_FROM | 0 | 0.0% |
| BASIC_WAGE_RATE_TO | 4,162 | 44.3% |
| PER | 3 | 0.0% |
| WORKSITE_CITY | 2 | 0.0% |
| WORKSITE_STATE | 2 | 0.0% |
| WORKSITE_POSTAL_CODE | 0 | 0.0% |
| WORKSITE_COUNTY | 35 | 0.4% |
| MSA_NAME_OES_AREA_TITLE | 9 | 0.1% |
| OTHER_WORKSITE_LOCATION | 0 | 0.0% |
| ANTICIPATED_NUMBER_OF_HOURS | 8 | 0.1% |

Categorical values that differ from FY2025 (measured): `CASE_STATUS` 7 values as
tabulated; **`CAP_EXEMPT` is spelled `No` 8,132 / `Yes` 1,269 in FY2020** and `N` /
`Y` (+ 1–2 `N/A`) in FY2021 (8,135 / 1,662), FY2022 (12,154 / 2,245) and FY2023
(13,551 / 1,950); `PER` FY2020: `Hour` 9,138, `Week` 213, `Piece Rate` 26,
`Bi-Weekly` 9, `Year` 7, `Month` 5, NULL 3; `TYPE_OF_EMPLOYER`: `Individual Employer`
9,380 / `Job Contractor - Joint Employer` 19 / NULL 2 (FY2021: 9,776 / 22; FY2022:
14,337 / 62 / NULL 2); `NATURE_OF_TEMPORARY_NEED` FY2020: `Seasonal` 4,826, `Peakload`
4,407, `One-Time Occurrence` 139, `Intermittent` 27, NULL 2; `WORKSITE_STATE` 54
values in FY2020 (55 in FY2025: 50 states + DC, PR, GU, VI, MP). FY2020's
`WORKSITE_POSTAL_CODE` is string-typed and `DECISION_DATE` a date.

### Era 2: FY2024 (124 columns)

Adds 12 columns — `CAP_SUBJECT_WORKERS`, `CAP_EXEMPT_WORKERS` (integer counts that
partition `TOTAL_WORKERS_REQUESTED`), `EMPLOYER_FEIN`, `AGENT_AGREEMENT_ATTACHED`,
`AGENT_MSPA_ATTACHED`, `JOB_ORDER_TO_SWA`, `APPENDIX_A_ATTACHED`, `EMP_MSPA_ATTACHED`,
`JOB_CONTRACT_EXISTS`, `AGREEMENTS_ATTACHED`, `APPENDIX_C_ATTACHED`,
`PREPARER_MIDDLE_INITIAL` — and drops `PREPARER_MIDDLE_NAME`; column order also
changes. `CAP_EXEMPT` becomes mostly `N/A` (16,598) with `N` 836 / `Y` 240.
`TYPE_OF_EMPLOYER` gains the spelling `Joint Employer (e.g., Job Contractor)` (74)
beside `Job Contractor - Joint Employer` (4). 17,674 rows; GA 338 / 6,271. `#NAME?`
cells in `ADDITIONAL_WAGE_CONDITIONS`.

### Era 3: FY2025 (126 columns)

Adds `LAWFIRM_BUSINESS_FEIN` and `PREPARER_FEIN`. Full layout:

| Column | Description |
|--------|-------------|
| `CASE_NUMBER` | OFLC application id (`H-400-25184-151533`); unique within a file |
| `CASE_STATUS` | `Determination Issued - Certification` / `… Certification (Returned)` / `… Partial Certification` / `… Partial Certification (Returned)` / `… Denied` / `… Rejected` / `Withdrawn` |
| `RECEIVED_DATE` | Datetime received |
| `DECISION_DATE` | Date of determination — **defines the fiscal year** |
| `CAP_EXEMPT` | `Y` / `N` / `N/A` — workers exempt from the statutory cap (a real flag only through FY2023) |
| `CAP_SUBJECT_WORKERS`, `CAP_EXEMPT_WORKERS` | Requested workers subject to / exempt from the H-2B cap (FY2024+; sum = requested) |
| `JOB_TITLE`, `SOC_CODE`, `SOC_TITLE` | Job title (free text), SOC code with `.00` suffix, SOC title |
| `TOTAL_WORKERS_REQUESTED` | Foreign workers requested |
| `TOTAL_WORKERS_CERTIFIED` | **Foreign workers certified by OFLC — the key metric**; NULL on withdrawn/denied/rejected rows (21%) |
| `REQUESTED_BEGIN_DATE`, `REQUESTED_END_DATE` | Requested employment period |
| `EMPLOYMENT_BEGIN_DATE`, `EMPLOYMENT_END_DATE` | Certified employment period (NULL when not certified) |
| `NATURE_OF_TEMPORARY_NEED` | `Peakload` / `Seasonal` / `One-Time Occurrence` / `Intermittent` |
| `EMPLOYER_NAME`, `TRADE_NAME_DBA`, `EMPLOYER_ADDRESS1/2`, `EMPLOYER_CITY`, `EMPLOYER_STATE`, `EMPLOYER_POSTAL_CODE`, `EMPLOYER_COUNTRY`, `EMPLOYER_PROVINCE`, `EMPLOYER_PHONE`, `EMPLOYER_PHONE_EXT`, `EMPLOYER_FEIN`, `NAICS_CODE` | Employer identity and business address (not the worksite; `EMPLOYER_COUNTRY = 'GEORGIA'` is the country) |
| `EMPLOYER_POC_*` (14 columns) | Point-of-contact name, title, address, phone, email |
| `TYPE_OF_REPRESENTATION`, `ATTORNEY_AGENT_*` (14), `LAWFIRM_NAME_BUSINESS_NAME`, `LAWFIRM_BUSINESS_FEIN`, `STATE_OF_HIGHEST_COURT`, `NAME_OF_HIGHEST_STATE_COURT`, `AGENT_AGREEMENT_ATTACHED`, `AGENT_MSPA_ATTACHED` | Representation |
| `JOB_ORDER_TO_SWA`, `SWA_STATE`, `JOB_ORDER_SUBMIT_DATE` | State Workforce Agency job order (`SWA_STATE` ≈ worksite state) |
| `ANTICIPATED_NUMBER_OF_HOURS`, `SUNDAY_HOURS` … `SATURDAY_HOURS`, `HOURLY_SCHEDULE_BEGIN`, `HOURLY_SCHEDULE_END` | Hours and schedule |
| `EDUCATION_LEVEL`, `TRAINING_MONTHS`, `WORK_EXPERIENCE_MONTHS`, `SUPERVISE_OTHER_EMP`, `SUPERVISE_HOW_MANY`, `SPECIAL_REQUIREMENTS` | Job requirements (last is free text) |
| `WORKSITE_ADDRESS1/2`, `WORKSITE_CITY`, `WORKSITE_STATE`, `WORKSITE_POSTAL_CODE`, `WORKSITE_COUNTY`, `MSA_NAME_OES_AREA_TITLE` | **First worksite** — the geography this topic uses; MSA/OES area title (`Atlanta-Sandy Springs-Roswell, GA`) |
| `BASIC_WAGE_RATE_FROM`, `BASIC_WAGE_RATE_TO`, `PER`, `OVERTIME_AVAILABLE`, `OVERTIME_RATE_FROM/TO`, `ADDITIONAL_WAGE_CONDITIONS` | Wage offer range and unit (`Hour` 99%), overtime; free text |
| `1st_PWD_CASE_NUMBER`, `2nd_PWD_CASE_NUMBER`, `3rd_PWD_CASE_NUMBER`, `EMERGENCY_FILING_PWD_ATTACHED` | Prevailing-wage determination ids |
| `OTHER_WORKSITE_LOCATION`, `APPENDIX_A_ATTACHED` | Y/N — work at additional worksites; Appendix A attached (→ Appendix A file) |
| `DAILY_TRANSPORTATION`, `OVERTIME_AVAILABLE`, `ON_THE_JOB_TRAINING_AVAILABLE`, `EMP_PROVIDED_TOOLS_EQUIPMENT`, `BOARD_LODGING_OTHER_FACILITIES`, `DEDUCTIONS_FROM_PAY` | Job terms (`Y` / `N/A` flags; free text) |
| `PHONE_TO_APPLY`, `EMAIL_TO_APPLY`, `WEBSITE_TO_APPLY` | How US workers apply |
| `TYPE_OF_EMPLOYER` | `Individual Employer` / `Joint Employer (e.g., Job Contractor)` / `Job Contractor - Joint Employer` |
| `APPENDIX_D_COMPLETED`, `EMP_MSPA_ATTACHED`, `JOB_CONTRACT_EXISTS`, `FOREIGN_LABOR_RECRUITER`, `AGREEMENTS_ATTACHED`, `APPENDIX_C_ATTACHED`, `EMPLOYER_APPENDIX_B_ATTACHED`, `EMP_CLIENT_APPENDIX_B_ATTACHED` | Y / N / N/A attachment and contractor flags |
| `PREPARER_LAST_NAME`, `PREPARER_FIRST_NAME`, `PREPARER_MIDDLE_INITIAL`, `PREPARER_FEIN`, `PREPARER_BUSINESS_NAME`, `PREPARER_EMAIL` | Preparer |

<!-- H-2B_Disclosure_Data_FY2025_Q4.xlsx: 17,553 rows x 126 cols -->
#### Sample Data (H-2B_Disclosure_Data_FY2025_Q4.xlsx, 5 rows, key columns, transposed)

| column | row 1 | row 2 | row 3 | row 4 | row 5 |
|---|---|---|---|---|---|
| CASE_NUMBER | H-400-25185-154362 | H-400-25186-154460 | H-400-25001-580939 | H-400-25001-583163 | H-400-24295-421251 |
| CASE_STATUS | Determination Issued - Certificati | Determination Issued - Certificati | Withdrawn | Determination Issued - Certificati | Determination Issued - Certificati |
| RECEIVED_DATE | 2025-07-04 17:23:10.920000 | 2025-07-04 21:59:24.700000 | 2025-01-01 00:09:20.140000 | 2025-01-01 02:27:09.230000 | 2024-10-21 15:25:46.290000 |
| DECISION_DATE | 2025-08-26 | 2025-07-29 | 2025-02-13 | 2025-04-01 | 2024-11-20 |
| CAP_EXEMPT | N/A | N/A | N/A | N/A | N/A |
| CAP_SUBJECT_WORKERS | 5 | 0 | 12 | 9 | 35 |
| CAP_EXEMPT_WORKERS | 0 | 30 | 0 | 0 | 0 |
| NATURE_OF_TEMPORARY_NEED | Peakload | Seasonal | Peakload | Peakload | Seasonal |
| TYPE_OF_EMPLOYER | Individual Employer | Individual Employer | Individual Employer | Individual Employer | Individual Employer |
| EMPLOYER_STATE | TN | FL | OH | MA | FL |
| NAICS_CODE | 56173 | 713910 | 23899 | 721110 | 71399 |
| SOC_CODE | 37-3011.00 | 35-3031.00 | 47-2061.00 | 35-9021.00 | 35-3023.00 |
| SOC_TITLE | Landscaping and Groundskeeping Wor | Waiters and Waitresses | Construction Laborers | Dishwashers | Fast Food and Counter Workers |
| JOB_TITLE | Groundskeeper | SERVER | Construction Laborers | Kitchen Stewards | Amusement and Recreation Attendant |
| TOTAL_WORKERS_REQUESTED | 5 | 30 | 12 | 9 | 35 |
| TOTAL_WORKERS_CERTIFIED | 5 | 30 |  | 9 | 35 |
| REQUESTED_BEGIN_DATE | 2025-10-01 | 2025-10-01 | 2025-04-01 | 2025-04-01 | 2025-01-16 |
| REQUESTED_END_DATE | 2025-12-23 | 2026-05-31 | 2025-12-17 | 2025-10-31 | 2025-11-15 |
| EMPLOYMENT_BEGIN_DATE | 2025-10-01 | 2025-10-01 |  | 2025-04-01 | 2025-01-16 |
| EMPLOYMENT_END_DATE | 2025-12-23 | 2026-05-31 |  | 2025-10-31 | 2025-11-15 |
| BASIC_WAGE_RATE_FROM | 16.05 | 17.34 | 26.9 | 17.68 | 11.93 |
| BASIC_WAGE_RATE_TO | 17.0 | 17.34 | 26.9 | 17.68 | 17.42 |
| PER | Hour | Hour | Hour | Hour | Hour |
| WORKSITE_CITY | Dyersburg | FORT MEYERS | Columbus | Brewster | Wimauma |
| WORKSITE_STATE | TN | FL | OH | MA | FL |
| WORKSITE_POSTAL_CODE | 38024 | 33966 | 43204 | 02631 | 33598 |
| WORKSITE_COUNTY | DYER | LEE | FRANKLIN | BREWSTER | HILLSBOROUGH |
| MSA_NAME_OES_AREA_TITLE | West Tennessee nonmetropolitan are | Cape Coral-Fort Myers, FL | Columbus, OH | Barnstable Town, MA | Tampa-St. Petersburg-Clearwater, F |
| OTHER_WORKSITE_LOCATION | Y | N | Y | N | Y |
| APPENDIX_A_ATTACHED | Y | N | Y | N | Y |

#### Statistics (H-2B_Disclosure_Data_FY2025_Q4.xlsx, metric and date columns)

| statistic | CAP_SUBJECT_WORKERS | CAP_EXEMPT_WORKERS | TOTAL_WORKERS_REQUESTED | TOTAL_WORKERS_CERTIFIED | BASIC_WAGE_RATE_FROM | BASIC_WAGE_RATE_TO | ANTICIPATED_NUMBER_OF_HOURS | RECEIVED_DATE | DECISION_DATE | EMPLOYMENT_BEGIN_DATE | EMPLOYMENT_END_DATE |
|---|---|---|---|---|---|---|---|---|---|---|---|
| count | 17546.0 | 17544.0 | 17552.0 | 13850.0 | 17553.0 | 13357.0 | 17551.0 | 17553 | 17553 | 13850 | 13850 |
| null_count | 7.0 | 9.0 | 1.0 | 3703.0 | 0.0 | 4196.0 | 2.0 | 0 | 0 | 3703 | 3703 |
| mean | 16.4269349139405 | 1.7637938896488827 | 18.186246581586143 | 16.782238267148013 | 27.559533982794964 | 28.301375308826834 | 39.82682012420944 | 2025-02-04 06:05:43.40 | 2025-03-31 07:01:05.83 | 2025-05-03 13:05:23.87 | 2026-01-15 21:09:41.71 |
| std | 26.462044020759375 | 8.350994398474407 | 27.159680305267948 | 25.717932108938633 | 409.92613645642365 | 175.83795164892453 | 4.7194691521071315 |  |  |  |  |
| min | 0.0 | 0.0 | 1.0 | 1.0 | 0.0 | 8.95 | 6.0 | 2023-01-02 18:12:42.71 | 2024-10-01 | 2024-10-01 | 2024-11-30 |
| 25% | 4.0 | 0.0 | 5.0 | 5.0 | 16.63 | 17.57 | 40.0 | 2025-01-01 00:10:19.64 | 2025-02-07 | 2025-04-01 | 2025-11-01 |
| 50% | 8.0 | 0.0 | 10.0 | 10.0 | 18.54 | 19.76 | 40.0 | 2025-01-01 14:54:51.95 | 2025-03-19 | 2025-04-01 | 2025-11-30 |
| 75% | 20.0 | 0.0 | 20.0 | 20.0 | 20.75 | 23.0 | 40.0 | 2025-02-14 09:43:54.09 | 2025-04-30 | 2025-05-15 | 2025-12-31 |
| max | 650.0 | 375.0 | 650.0 | 650.0 | 50650.0 | 7575.0 | 168.0 | 2025-09-22 17:52:12.77 | 2025-09-30 | 2025-12-03 | 3026-03-31 |

#### Null Counts (H-2B_Disclosure_Data_FY2025_Q4.xlsx, key columns)

| Column | Nulls | Share |
|---|---|---|
| CASE_NUMBER | 0 | 0.0% |
| CASE_STATUS | 0 | 0.0% |
| RECEIVED_DATE | 0 | 0.0% |
| DECISION_DATE | 0 | 0.0% |
| CAP_EXEMPT | 0 | 0.0% |
| CAP_SUBJECT_WORKERS | 7 | 0.0% |
| CAP_EXEMPT_WORKERS | 9 | 0.1% |
| NATURE_OF_TEMPORARY_NEED | 1 | 0.0% |
| TYPE_OF_EMPLOYER | 1 | 0.0% |
| EMPLOYER_STATE | 3 | 0.0% |
| NAICS_CODE | 1 | 0.0% |
| SOC_CODE | 0 | 0.0% |
| SOC_TITLE | 1 | 0.0% |
| JOB_TITLE | 0 | 0.0% |
| TOTAL_WORKERS_REQUESTED | 1 | 0.0% |
| TOTAL_WORKERS_CERTIFIED | 3,703 | 21.1% |
| REQUESTED_BEGIN_DATE | 0 | 0.0% |
| REQUESTED_END_DATE | 0 | 0.0% |
| EMPLOYMENT_BEGIN_DATE | 3,703 | 21.1% |
| EMPLOYMENT_END_DATE | 3,703 | 21.1% |
| BASIC_WAGE_RATE_FROM | 0 | 0.0% |
| BASIC_WAGE_RATE_TO | 4,196 | 23.9% |
| PER | 13 | 0.1% |
| WORKSITE_CITY | 0 | 0.0% |
| WORKSITE_STATE | 0 | 0.0% |
| WORKSITE_POSTAL_CODE | 0 | 0.0% |
| WORKSITE_COUNTY | 318 | 1.8% |
| MSA_NAME_OES_AREA_TITLE | 2 | 0.0% |
| OTHER_WORKSITE_LOCATION | 0 | 0.0% |
| APPENDIX_A_ATTACHED | 0 | 0.0% |
| ANTICIPATED_NUMBER_OF_HOURS | 2 | 0.0% |

Full-file null rates (FY2025): `TOTAL_WORKERS_CERTIFIED`, `EMPLOYMENT_BEGIN_DATE`,
`EMPLOYMENT_END_DATE` 21.1% (= the non-certified statuses), `WORKSITE_COUNTY` 1.8%,
`BASIC_WAGE_RATE_TO` 23.9%, `OVERTIME_RATE_TO` 30.8%, `ADDITIONAL_WAGE_CONDITIONS`
24.7%, `TYPE_OF_REPRESENTATION` and all `ATTORNEY_AGENT_*` 6.4% (unrepresented),
`AGENT_MSPA_ATTACHED` 51.2%, `STATE_OF_HIGHEST_COURT` 55%, `PREPARER_*` 86–96%,
`TRADE_NAME_DBA` 68%, `SUPERVISE_HOW_MANY` 98%, `2nd/3rd_PWD_CASE_NUMBER` >99%.
`WORKSITE_STATE`, `WORKSITE_CITY`, `WORKSITE_POSTAL_CODE`, `SOC_CODE`,
`TOTAL_WORKERS_REQUESTED` (1 NULL) are effectively complete.

#### Categorical Columns (FY2025; other eras noted)

| Column | Distinct values (count) |
|--------|-------------------------|
| `CASE_STATUS` | `Determination Issued - Certification` 13,199; `Withdrawn` 2,396; `Determination Issued - Denied` 1,221; `… Certification (Returned)` 351; `… Partial Certification` 294; `… Rejected` 86; `… Partial Certification (Returned)` 6 |
| `CAP_EXEMPT` | `N/A` 17,552; `N` 1 (FY2020: `No` 8,132 / `Yes` 1,269; FY2021–FY2023: `N` / `Y` with 1–2 `N/A`, e.g. FY2023 `N` 13,551 / `Y` 1,950; FY2024: `N/A` 16,598 / `N` 836 / `Y` 240; column absent in FY2026 Q3) |
| `NATURE_OF_TEMPORARY_NEED` | `Peakload` 9,089; `Seasonal` 8,069; `One-Time Occurrence` 331; `Intermittent` 63 |
| `TYPE_OF_EMPLOYER` | `Individual Employer` 17,477; `Joint Employer (e.g., Job Contractor)` 74; `Job Contractor - Joint Employer` 1 |
| `TYPE_OF_REPRESENTATION` | `Agent` 8,555; `Attorney` 7,868; `None` 1; NULL 1,129 |
| `SOC_CODE` | 321 values; `37-3011.00` Landscaping and Groundskeeping Workers 5,843; `35-2014.00` Cooks, Restaurant 1,169; `37-2012.00` Maids and Housekeeping Cleaners 1,124; `47-2061.00` Construction Laborers 1,064; `35-3031.00` Waiters and Waitresses 591; `39-3091.00` Amusement and Recreation Attendants 388; `35-3023.00` Fast Food and Counter Workers 360; `37-2011.00` Janitors 359; `53-7062.00` Laborers, Freight/Stock 290; `35-2021.00` Food Preparation Workers 278 |
| `PER` | `Hour` 17,391; `Week` 48; `Bi-Weekly` 38; `Month` 23; `Piece Rate` 22; `Year` 18 |
| `EDUCATION_LEVEL` | `None` 16,911; `High School/GED` 524; `Bachelor's` 38; `Associate's` 30; `Other degree (JD, MD, etc.)` 22; `Master's` 19; `Doctorate (PhD)` 8 |
| `EMPLOYER_STATE` | 55 values; `TX` 1,856, `FL` 1,563, `NY` 988, `PA` 841, `MA` 745 … |
| `EMPLOYER_COUNTRY` | `UNITED STATES OF AMERICA` 17,545; `GEORGIA` 2 (the country); `AFGHANISTAN` 1 |
| `WORKSITE_STATE` | 55 values (50 states + `DC`, `PR`, `GU`, `VI`, `MP`): `TX` 1,626, `FL` 1,553, `NY` 957, `MI` 804, `PA` 742, `OH` 728, `MA` 695, `NC` 600, `CO` 565, `ME` 563 … **`GA` 330** |
| `WORKSITE_COUNTY` | 1,291 values nationally (uppercase names, sometimes with a jurisdiction word — `BARNSTABLE CITY`, `YORK TOWN`, `ST LOUIS`); **Georgia FY2025: 66 values**, `FULTON` 43, `COBB` 30, `GLYNN` 27, `GWINNETT` 26, `HALL` 17, `GREENE` 15, `DEKALB` 12, `RICHMOND` 11, `CHATHAM` 9, `FAYETTE` 8, `BIBB` 7, `BARTOW` 7, `RABUN` 6, `FORSYTH` 6, `MUSCOGEE` 5, `COWETA` 5, `TROUP` 4, `PAULDING` 4, `BULLOCH` 4, `CLARKE` 4, `TAYLOR` 4, `JACKSON` 4, `ROCKDALE` 4, `LIBERTY` 3 … (7 NULL). FY2026 Q3: `COBB COUNTY` 45, `FULTON COUNTY` 43, `GWINNETT COUNTY` 30, `GLYNN COUNTY` 22, `HALL COUNTY` 17 … (326 of 327 with the suffix) |
| `MSA_NAME_OES_AREA_TITLE` | 531 values (`New York-Newark-Jersey City, NY-NJ-PA` 884 …) |
| `SWA_STATE` | 56 values |
| `OTHER_WORKSITE_LOCATION` / `APPENDIX_A_ATTACHED` | `Y` 11,066 / `N` 6,487; `Y` 11,049 / `N` 6,504 |
| `FOREIGN_LABOR_RECRUITER`, `AGREEMENTS_ATTACHED`, `APPENDIX_C_ATTACHED` | `N` 9,650 / `Y` 7,903; `N/A` 9,647 / `Y` 7,903 / `N` 2; same |
| `APPENDIX_D_COMPLETED`, `JOB_CONTRACT_EXISTS`, `EMP_CLIENT_APPENDIX_B_ATTACHED` | `N` 17,479 / `Y` 74; `N` 17,491 / `Y` 62; `N/A` 17,472 / `Y` 80 |
| `DAILY_TRANSPORTATION`, `ON_THE_JOB_TRAINING_AVAILABLE`, `EMP_PROVIDED_TOOLS_EQUIPMENT`, `BOARD_LODGING_OTHER_FACILITIES` | `Y` / `N/A` |
| `OVERTIME_AVAILABLE`, `SUPERVISE_OTHER_EMP`, `JOB_ORDER_TO_SWA`, `AGENT_AGREEMENT_ATTACHED`, `EMPLOYER_APPENDIX_B_ATTACHED` | `Y` / `N` |
| `EMP_MSPA_ATTACHED`, `AGENT_MSPA_ATTACHED`, `EMERGENCY_FILING_PWD_ATTACHED` | `Y` / `N` / `N/A` |
| `HOURLY_SCHEDULE_BEGIN` / `_END` | Clock strings (`7:00 AM` 6,365 …) |

#### Suppression Markers

None (administrative extract; missing = unanswered or inapplicable). Numeric-with-text
strings: `PHONE_TO_APPLY` (formatted phones), postal codes (ZIP+4 in a few rows; string
in FY2023+ and integer-typed in the earliest files).

### Era 4: FY2026 Q3 (125 columns)

FY2025's set **minus `CAP_EXEMPT`** (the Y/N flag is gone; the two worker counts
remain). `TYPE_OF_EMPLOYER` 2 values (`Individual Employer` 17,024, `Joint Employer
(e.g., Job Contractor)` 51). `WORKSITE_COUNTY` values end in ` COUNTY`. Decisions
2025-11-03 → 2026-06-30 (none in October 2025). 17,075 rows; GA 328 / 5,993.

### Appendix A — additional worksites (one era, 13 columns, FY2020–FY2026 Q3)

`CASE_NUMBER`, `WORKSITE_CITY`, `WORKSITE_STATE` (**full state name**, `GEORGIA`),
`WORKSITE_COUNTY`, `MSA_NAME_OES_AREA_TITLE`, `ADDITIONAL_EMPLOYMENT_INFORMATION`
(free text), `CREW_ID`, `TOTAL_WORKERS` (workers on that crew/itinerary row),
`BEGIN_DATE`, `END_DATE`, `BASIC_WAGE_RATE_FROM`, `BASIC_WAGE_RATE_TO`, `PER`.
Identical column names in every year. **No postal code.** Many rows are itinerary
stubs with only city/state/MSA (`Multiple Cities and Towns`), so `CREW_ID` (55%),
`TOTAL_WORKERS` (50%) and the dates/wages (26–39%) are NULL.

| File | Rows | Unique cases | GA rows | GA Σ `TOTAL_WORKERS` (per-crew, not certified) | `WORKSITE_COUNTY` on GA rows |
|---|---|---|---|---|---|
| `H2B_FY2020_Appendix_A.xlsx` | 62,491 | 6,404 | 2,610 | 22,461 | populated (1 NULL; 159 distinct names) |
| `H-2B_Appendix_A_FY2021.xlsx` | 63,959 | 6,276 | 2,697 | 31,582 | populated for rows with `BEGIN_DATE` before 2022-01, NULL after (870 NULL) |
| `H-2B_Appendix_A_FY2022_Q4.xlsx` | 57,691 | 7,875 | 2,418 | 30,271 | **100% NULL** |
| `H-2B_Appendix_A_FY2023_Q4.xlsx` | 61,254 | 9,075 | 2,318 | 29,916 | **100% NULL** |
| `H-2B_Appendix_A_FY2024_Q4.xlsx` | 73,241 | 10,294 | 3,075 | 41,795 | **100% NULL** |
| `H-2B_Appendix_A_FY2025_Q4.xlsx` | 75,947 | 11,051 | 3,296 | 44,071 | **100% NULL** (nationally too) |
| `H-2B_Appendix_A_FY2026_Q3.xlsx` | 117,607 | 12,028 | 4,227 | 54,119 | populated again, ` COUNTY` suffix (177 distinct — includes non-county strings) |

So `WORKSITE_COUNTY` *exists per the record layout in every year*, but is only
**populated in the main file**; in Appendix A it is empty from mid-FY2021 through
FY2025. Georgia Appendix A rows sum to 22,461–54,119 "workers" a year against
3,745–6,289 certified — the per-crew figures overlap and repeat and must not be added.

<!-- H2B_FY2020_Appendix_A.xlsx: 62,491 rows x 13 cols -->
#### Sample Data (H2B_FY2020_Appendix_A.xlsx, 5 rows, key columns, transposed)

| column | row 1 | row 2 | row 3 | row 4 | row 5 |
|---|---|---|---|---|---|
| CASE_NUMBER | H-400-19276-070586 | H-400-19318-145769 | H-400-20004-233004 | H-400-20002-226110 | H-400-20196-713980 |
| WORKSITE_CITY | Multiple Cities &amp; Towns |   multiple cities and towns within | multiple Cities/Towns | Multiple Cities and Towns |   MULTIPLE |
| WORKSITE_STATE | OREGON | INDIANA | ALABAMA | COLORADO | ALABAMA |
| WORKSITE_COUNTY | TILLAMOOK | BOONE | CONECUH | BROOMFIELD | TALLADEGA |
| MSA_NAME_OES_AREA_TITLE | NORTH COAST OREGON NONMETROPOLITAN | INDIANAPOLIS-CARMEL-ANDERSON, IN | SOUTHWEST ALABAMA NONMETROPOLITAN  | DENVER-AURORA-LAKEWOOD, CO | NORTHEAST ALABAMA NONMETROPOLITAN  |
| CREW_ID | 4 |  | 3 |  | 5 |
| TOTAL_WORKERS | 10 |  | 5 |  | 15 |
| BEGIN_DATE | 2020-03-01 |  | 2020-04-25 |  | 2020-11-03 |
| END_DATE | 2020-03-31 |  | 2020-05-15 |  | 2020-11-29 |
| BASIC_WAGE_RATE_FROM | 20.85 |  | 17.74 |  | 17.94 |
| BASIC_WAGE_RATE_TO | 23.46 |  | 17.94 |  | 17.94 |
| PER | Hour | Hour | Hour | Hour | Hour |

#### Statistics (H2B_FY2020_Appendix_A.xlsx, metric and date columns)

| statistic | CREW_ID | TOTAL_WORKERS | BASIC_WAGE_RATE_FROM | BASIC_WAGE_RATE_TO | BEGIN_DATE | END_DATE |
|---|---|---|---|---|---|---|
| count | 23292.0 | 26201.0 | 39509.0 | 32049.0 | 37280 | 37238 |
| null_count | 39199.0 | 36290.0 | 22982.0 | 30442.0 | 25211 | 25253 |
| mean | 7.950455091877039 | 17.51234685699019 | 16.307132045862968 | 19.89884083746763 | 2020-07-14 09:13:24.20 | 2020-09-08 08:16:38.46 |
| std | 67.46169746232083 | 18.843659973938877 | 33.695581434503794 | 44.733157372966396 |  |  |
| min | 0.0 | 0.0 | 0.0 | 0.0 | 2002-11-02 | 2010-11-27 |
| 25% | 1.0 | 10.0 | 12.19 | 12.2 | 2020-03-31 | 2020-06-15 |
| 50% | 3.0 | 14.0 | 14.32 | 15.73 | 2020-07-04 | 2020-09-26 |
| 75% | 6.0 | 18.0 | 16.4 | 21.5 | 2020-10-06 | 2020-11-29 |
| max | 1516.0 | 250.0 | 720.0 | 3535.0 | 2029-10-26 | 2050-06-05 |

#### Null Counts (H2B_FY2020_Appendix_A.xlsx, key columns)

| Column | Nulls | Share |
|---|---|---|
| CASE_NUMBER | 0 | 0.0% |
| WORKSITE_CITY | 12 | 0.0% |
| WORKSITE_STATE | 1 | 0.0% |
| WORKSITE_COUNTY | 85 | 0.1% |
| MSA_NAME_OES_AREA_TITLE | 2 | 0.0% |
| CREW_ID | 39,199 | 62.7% |
| TOTAL_WORKERS | 36,290 | 58.1% |
| BEGIN_DATE | 25,211 | 40.3% |
| END_DATE | 25,253 | 40.4% |
| BASIC_WAGE_RATE_FROM | 22,982 | 36.8% |
| BASIC_WAGE_RATE_TO | 30,442 | 48.7% |
| PER | 2,513 | 4.0% |

<!-- H-2B_Appendix_A_FY2025_Q4.xlsx: 75,947 rows x 13 cols -->
#### Sample Data (H-2B_Appendix_A_FY2025_Q4.xlsx, 5 rows, key columns, transposed)

| column | row 1 | row 2 | row 3 | row 4 | row 5 |
|---|---|---|---|---|---|
| CASE_NUMBER | H-400-25185-154155 | H-400-25184-149523 | H-400-24365-576436 | H-400-25001-585278 | H-400-24277-382981 |
| WORKSITE_CITY | Ooltewah | MULTIPLE CITIES & TOWNS | ACKERMAN | Multiple Cities and Towns | Multiple Cities and Towns |
| WORKSITE_STATE | TENNESSEE | LOUISIANA | MISSISSIPPI | WISCONSIN | IDAHO |
| WORKSITE_COUNTY |  |  |  |  |  |
| MSA_NAME_OES_AREA_TITLE | CHATTANOOGA, TN-GA | MONROE, LA | NORTHEAST MISSISSIPPI NONMETROPOLI | NORTHEASTERN WISCONSIN NONMETROPOL | LEWISTON, ID-WA |
| CREW_ID |  | 4 | 1 |  | 1 |
| TOTAL_WORKERS | 40 | 25 | 15 |  | 14 |
| BEGIN_DATE | 2025-09-30 | 2025-09-30 | 2025-03-29 | 2025-08-17 | 2025-04-21 |
| END_DATE | 2026-07-30 | 2026-03-30 | 2025-11-14 | 2025-08-23 | 2025-04-24 |
| BASIC_WAGE_RATE_FROM | 17.36 | 19.15 | 14.58 | 12.77 | 17.72 |
| BASIC_WAGE_RATE_TO | 17.36 |  |  | 12.77 | 27.8 |
| PER | Hour | Hour | Hour | Hour | Hour |

#### Statistics (H-2B_Appendix_A_FY2025_Q4.xlsx, metric and date columns)

| statistic | CREW_ID | TOTAL_WORKERS | BASIC_WAGE_RATE_FROM | BASIC_WAGE_RATE_TO | BEGIN_DATE | END_DATE |
|---|---|---|---|---|---|---|
| count | 33848.0 | 38295.0 | 56144.0 | 46431.0 | 55768 | 55781 |
| null_count | 42099.0 | 37652.0 | 19803.0 | 29516.0 | 20179 | 20166 |
| mean | 3.904366580004727 | 17.2057187622405 | 18.897227842690224 | 24.83867717688613 | 2025-08-01 02:14:05.38 | 2025-09-28 09:54:37.69 |
| std | 5.2006719699509745 | 18.04981945439968 | 41.15630684915834 | 43.43722533007203 |  |  |
| min | 0.0 | 0.0 | 0.0 | 9.42 | 2024-08-02 | 2024-10-15 |
| 25% | 1.0 | 8.0 | 15.53 | 16.37 | 2025-04-11 | 2025-06-29 |
| 50% | 2.0 | 14.0 | 17.72 | 21.58 | 2025-07-20 | 2025-10-04 |
| 75% | 5.0 | 20.0 | 19.15 | 27.8 | 2025-10-12 | 2025-11-30 |
| max | 80.0 | 800.0 | 2113.0 | 2727.15 | 2026-09-29 | 2028-08-31 |

#### Null Counts (H-2B_Appendix_A_FY2025_Q4.xlsx, key columns)

| Column | Nulls | Share |
|---|---|---|
| CASE_NUMBER | 0 | 0.0% |
| WORKSITE_CITY | 0 | 0.0% |
| WORKSITE_STATE | 0 | 0.0% |
| WORKSITE_COUNTY | 75,947 | 100.0% |
| MSA_NAME_OES_AREA_TITLE | 0 | 0.0% |
| CREW_ID | 42,099 | 55.4% |
| TOTAL_WORKERS | 37,652 | 49.6% |
| BEGIN_DATE | 20,179 | 26.6% |
| END_DATE | 20,166 | 26.6% |
| BASIC_WAGE_RATE_FROM | 19,803 | 26.1% |
| BASIC_WAGE_RATE_TO | 29,516 | 38.9% |
| PER | 374 | 0.5% |

### Record-layout and selected-statistics PDFs

All 21 PDFs are text-extractable (`pdftotext -layout`, 1–8 pages, no scans). The main
record layouts name 116 field tokens for FY2020–FY2023, 127 for FY2024, 129 for
FY2025 and 128 for FY2026 Q3, matching the workbook column counts; the Appendix A
layouts name the same 13 fields every year. The selected-statistics PDFs are one-page
dashboards (applications received/processed by quarter with certified / denied /
withdrawn / rejected, positions requested and certified by quarter, "processed
timely" share, top-10 states, occupations and employers; "Data as of September 30,
YYYY", June 30, 2026 for FY2026 Q3). They never list Georgia (outside the top 10).

<!-- geocode:begin -->
## Census Geocoder worksite addresses (`census_geocoder_worksites.csv`)

Added 2026-09-24. **Not a DOL file**: the Census Bureau Geocoder's answer for every
distinct Georgia first-worksite address in the disclosure workbooks above, written by
`uv run python -m src.etl.immigration.dol_oflc.geocode_worksites h2b_certifications` (batch
endpoint `https://geocoding.geo.census.gov/geocoder/geographies/addressbatch`, benchmark
`Public_AR_Current`, vintage `Census2020_Current`). Only the street, city, state (`GA`)
and 5-digit ZIP were sent - no case number, employer or person field; the request id is
a hash of the address. A rerun sends only addresses not yet in the file and never
re-asks or changes an existing row.

- Rows: **657** (0.2 MB), one per distinct address key `STREET|CITY|ZIP5`
  (upper-cased, delimiters removed, whitespace collapsed); geocoded on 2026-09-24.
  The 2026-09-26 street parser (`_oflc_shared.geocoder_street`, which sends a line
  from its house number on when DOL wrote a name or unit before it) rewrites none of
  this topic's lines, so the file is unchanged.
- Match results: Match/Exact 348, Match/Non_Exact 195, No_Match 106, Tie 8.
- Columns: `address_key`, `geocode_id` (the request id), `street`, `city`, `zip5` (the
  request); `match`, `match_type`, `matched_address`, `coordinates` (lon,lat),
  `tiger_line_id`, `tiger_side`, `state_fips`, `county_fips3`, `tract`, `block` (the
  geocoder's response verbatim, blank after a No_Match or Tie); `benchmark`, `vintage`,
  `geocoded_on`. All strings.
- Use (`_oflc_shared.place_by_certain_address`): a match is **certain** when it is
  `Match`, the matched address carries the request's ZIP, it is `Exact` or its house
  number and street equal the request's after USPS abbreviation folding (the line
  read from its house number on - `read_street_line`, past a leading name or unit
  block, never a range or list of house numbers such as `13824-14982 SR 112`; unit
  designators, `APARTMENT` among them, parenthetical notes and trailing directionals
  set aside; highways
  written one way - `GA-52`, `SR 52`, `Hwy 52` match `STATE RTE 52`), and it lies in
  Georgia. A certain address county fills a blank DOL county, and replaces a different
  DOL county only when a second sign agrees DOL is wrong: DOL's county holds under 5%
  of the worksite ZIP's 2020 population, or the geocoded point lies at least 500 m
  from DOL's county (measured against `tl_2020_13_county20.zip`, below). A match whose
  trailing quadrant conflicts (DOL's `NW` for the geocoder's `SE`) counts only with
  the ZIP test. Addresses whose geocode independent records contradict are excluded
  (`ADDRESS_GEOCODE_EXCLUSIONS`). Otherwise DOL's county is kept (disputed).
- Gold role: none directly. No column reaches gold; the address only decides
  `county_fips`. The transform fails if a Georgia address is missing from the file
  (new bronze must be geocoded first).

### County boundaries (`tl_2020_13_county20.zip`)

Added 2026-09-24. U.S. Census Bureau 2020 TIGER/Line county boundaries for Georgia
(the redistricting-data release, full resolution): a zipped ESRI shapefile, 159
polygons, `GEOID20` = 5-digit county FIPS, NAD83 (EPSG:4269). Source:
`https://www2.census.gov/geo/tiger/TIGER2020PL/STATE/13_GEORGIA/13/tl_2020_13_county20.zip`,
fetched once by `geocode_worksites.py`. The transform measures, with DuckDB spatial in
CONUS Albers (EPSG:5070), how far each geocoded point lies from DOL's stated county
(`_oflc_shared.geocode_county_distances`). Gold role: none.
<!-- geocode:end -->

## Detail levels

- **Georgia rows: `WORKSITE_STATE = 'GA'`** on the main file (2-letter); Appendix A
  spells the state out (`GEORGIA`) — a filter must accept both.
- **State** grain: `WORKSITE_STATE`. **County** grain: `WORKSITE_COUNTY` — uppercase
  county **name**, no FIPS, no state; FY2026 Q3 appends ` COUNTY`; FY2020 has one
  `FULTON(ATLANTA)`. Map through `src/utils/crosswalks.add_county_fips()` after
  normalising (strip the suffix and any parenthetical); 0–7 Georgia rows a year are
  NULL and can be recovered from `WORKSITE_POSTAL_CODE` / `WORKSITE_CITY`, both
  complete. `MSA_NAME_OES_AREA_TITLE` is a coarser fallback (metro/non-metro area).
- Multi-worksite applications (`OTHER_WORKSITE_LOCATION = 'Y'`, ~63%) list extra sites
  in Appendix A; each application is placed **once**, at its first worksite, so county
  rows never double-count. Appendix A can only flag additional presence, and for
  FY2022–FY2025 only at city/MSA level.
- No aggregate rows exist in any file.

## Year representation

- Federal fiscal year from the filename (`FY2020` … `FY2026_Q3`), defined on
  `DECISION_DATE` (verified per file). No month grain for work-visa topics; the
  contract must say `year` is a federal fiscal year.
- FY2026 Q3 = decisions 2025-10-01 → 2026-06-30 (first decision in the file
  2025-11-03), a partial year to be superseded.
- Certified employment periods regularly start in the following fiscal year (the H-2B
  cap has two half-year windows; many September/October certifications are for
  spring starts); the platform's year is the decision year, as DOL tabulates.

## ETL Considerations

1. **One file per fiscal year; never stack quarters.** Only Q4/annual files are in
   bronze; when FY2026 Q4 posts, retire the Q3 files deliberately (the downloader
   warns, never deletes). `CASE_NUMBER` is unique within every file; a case
   re-determined later appears in the later year's file too — publish by decision
   year, no cross-year dedup.
2. **Positions certified**: `num_positions_certified = Σ TOTAL_WORKERS_CERTIFIED` over
   `WORKSITE_STATE = 'GA'` (NULL → 0; the certified-status-only sum is identical every
   year). `num_positions_requested = Σ TOTAL_WORKERS_REQUESTED`; `num_applications` =
   rows; `share_certified` = certified / requested. `CAP_SUBJECT_WORKERS` +
   `CAP_EXEMPT_WORKERS` = requested (FY2024+; NULL earlier) — optional components.
3. **Case-status normalisation**: `Withdrawn` has no `Determination Issued - ` prefix;
   strip the prefix where present; fold `(Returned)` into the base status (a returned
   certification is a certification); recommended `case_status` ∈ {`certified`,
   `partially_certified`, `withdrawn`, `denied`, `rejected`}; enumerate all 7 raw values
   on the manifest. `TOTAL_WORKERS_CERTIFIED` is NULL, not 0, on non-certified rows.
4. **County names**: uppercase, no suffix through FY2025; ` COUNTY` suffix in FY2026 Q3;
   `FULTON(ATLANTA)` in FY2020; 0–7 Georgia NULLs a year (recover from ZIP/city and log).
   Unmatched Georgia names must fail loudly. Non-Georgia rows are dropped before any
   county mapping (names like `BARNSTABLE CITY` are not Georgia's problem).
5. **`EMPLOYER_COUNTRY = 'GEORGIA'` is the country** (2–11 employers a year). Only the
   `WORKSITE_*` fields place a row; `SWA_STATE` is the job-order state and usually but
   not always equals the worksite state.
6. **Era handling**: `CAP_EXEMPT` (flag) is meaningful only through FY2023 (spelled
   `No`/`Yes` in FY2020, `N`/`Y` in FY2021–FY2023 — map both spellings), mostly `N/A`
   in FY2024–FY2025 and absent in FY2026 Q3; `CAP_SUBJECT_WORKERS`/`CAP_EXEMPT_WORKERS`
   exist from FY2024;
   `PREPARER_MIDDLE_NAME` → `PREPARER_MIDDLE_INITIAL` in FY2024; `TYPE_OF_EMPLOYER`
   spellings `Job Contractor - Joint Employer` (FY2020–FY2024) and `Joint Employer
   (e.g., Job Contractor)` (FY2024+) mean the same thing. Use `detect_era_by_columns`
   and guard expected columns explicitly.
7. **Dates**: `RECEIVED_DATE` datetime; `DECISION_DATE` date; `EMPLOYMENT_*` NULL when
   not certified; `REQUESTED_*` always present. `JOB_ORDER_SUBMIT_DATE` datetime.
8. **Reader quirk**: `ADDITIONAL_WAGE_CONDITIONS` holds `#NAME?` Excel error cells in
   FY2023 and FY2024; `pl.read_excel` (fastexcel) raises `CalamineCellError` unless
   `read_options={"dtypes": {"ADDITIONAL_WAGE_CONDITIONS": "string"}}` is passed;
   `read_bronze_file` (pandas/openpyxl) reads them as the string `#NAME?` (slower on the
   47–73 MB FY2023–FY2026 files, whose size is Excel styling, not rows). Postal codes:
   string in FY2023+, integer-typed earlier — cast to string, zero-pad to 5.
9. **SOC codes** carry `.00`; normalise to `37-3011`. A `soc_occupation` categorical
   (top 5 codes + `other`) is the natural breakdown; titles from a lookup.
10. **Wages**: `BASIC_WAGE_RATE_FROM` is the offered rate; `PER` is `Hour` for 99% —
    average only over `PER = 'Hour'`, weighted by certified workers; `_TO` is 24% NULL.
11. **Appendix A** is optional input: per-crew `TOTAL_WORKERS` overlaps and repeats,
    state is spelled out, county is empty FY2022–FY2025, no ZIP. At most a
    `has_additional_worksites` flag (or use the main file's `OTHER_WORKSITE_LOCATION`).
12. **PII and free text stay in bronze** (employer, POC, attorney/agent, preparer names,
    emails, phones, addresses, FEINs; special requirements, wage conditions, deductions).
13. **Disclosure control**: rows are applications, not people — add
    `h2b_certifications` to `IMMIGRATION_DOMAIN_CONFIG["disclosure_control"]["exempt_topics"]`
    ("DOL certified positions; rows are applications").
14. **Georgia scale**: 160–338 applications and 3,745–6,289 certified positions a
    year across 42–71 counties; metro Atlanta dominates. A complete county × year grid
    with zeros is the right county shape; expect many small county counts (publishable).
15. **FY2026 Q3 partial year**: decisions from 2025-11-03 (no October 2025 decisions;
    the 2025-10-01 → 11-12 shutdown likely paused determinations). Publish only with the
    contract's partial-year limitation, or wait for Q4.
16. **Selected statistics** are audit inputs only; they carry no Georgia figure, so the
    review cross-checks national totals (positions requested/certified, applications
    processed by outcome) instead. All match exactly in every year; the only
    discrepancy is FY2023's printed "Total Processed" (15,502 against its outcome rows'
    15,501), so pin the outcome counts rather than that total.

## Gold Schema Classification

Grain: `year` (federal FY) × geography (`county_fips`; state rows NULL) × `case_status`
(optionally × `soc_occupation` or `nature_of_need`), with `all` totals.

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| (filename `FY####`) | fact_key | `year` | Federal fiscal year; equals the FY of `DECISION_DATE` |
| `WORKSITE_STATE` | fact_key (filter) | — | Rows kept where `= 'GA'`; state rows have NULL `county_fips` |
| `WORKSITE_COUNTY` (+ `WORKSITE_POSTAL_CODE`, `WORKSITE_CITY` fallback) | fact_key | `county_fips` | Name → FIPS via `add_county_fips`; strip ` COUNTY` and `(ATLANTA)` |
| `CASE_STATUS` | fact_categorical | `case_status` | `certified` / `partially_certified` / `withdrawn` / `denied` / `rejected` (+ `all`); `(Returned)` folded in |
| `SOC_CODE` | fact_categorical | `soc_occupation` | Top-N codes + `other` (+ `all`) |
| `NATURE_OF_TEMPORARY_NEED` | fact_categorical | `nature_of_need` | `one_time_occurrence` / `seasonal` / `peakload` / `intermittent` (+ `all`); served from contract 1.1.0 (2026-09-25); strict map, no Georgia blanks |
| `TOTAL_WORKERS_CERTIFIED` | fact_metric | `num_positions_certified` | **key metric**, `unit: count`; NULL → 0 |
| `TOTAL_WORKERS_REQUESTED` | fact_metric | `num_positions_requested` | `unit: count`; denominator of `share_certified` |
| (derived) | fact_metric | `share_certified` | `unit: proportion` |
| `CAP_SUBJECT_WORKERS`, `CAP_EXEMPT_WORKERS` | fact_metric (optional, FY2024+) | `num_positions_requested_cap_subject`, `…_cap_exempt` | Partition of requested; NULL before FY2024 |
| `CASE_NUMBER` | fact_metric (count) | `num_applications` | Count of rows; id itself not_in_gold |
| `BASIC_WAGE_RATE_FROM`, `PER` | not_in_gold here | — | A separate measure family (§2a): served by `h2b_wage_offers` as `avg_hourly_wage_offer` (projected by this topic's reader for that sibling; never aggregated here) |
| `DECISION_DATE` | not_in_gold | — | Defines the fiscal year |
| `RECEIVED_DATE`, `REQUESTED_*_DATE`, `EMPLOYMENT_*_DATE`, `JOB_ORDER_SUBMIT_DATE` | not_in_gold | — | Possible processing-time statistic later |
| `CAP_EXEMPT` | not_in_gold | — | Flag meaningful only FY2020–FY2023; superseded by the counts |
| `EMPLOYER_*`, `EMPLOYER_FEIN`, `NAICS_CODE`, `TRADE_NAME_DBA` | not_in_gold | — | Employer identity/address; `NAICS_CODE` a possible later categorical |
| `EMPLOYER_POC_*`, `ATTORNEY_AGENT_*`, `LAWFIRM_*`, `STATE_OF_HIGHEST_COURT`, `NAME_OF_HIGHEST_STATE_COURT`, `PREPARER_*`, `TYPE_OF_REPRESENTATION`, `AGENT_*_ATTACHED` | not_in_gold | — | Personal/contact data and representation |
| `JOB_TITLE`, `SOC_TITLE`, `MSA_NAME_OES_AREA_TITLE`, `WORKSITE_ADDRESS1/2` | not_in_gold | — | Labels and street address |
| `SWA_STATE`, `JOB_ORDER_TO_SWA`, `*_PWD_CASE_NUMBER`, `EMERGENCY_FILING_PWD_ATTACHED` | not_in_gold | — | Job-order and prevailing-wage bookkeeping |
| Hours and schedule columns, `EDUCATION_LEVEL`, `TRAINING_MONTHS`, `WORK_EXPERIENCE_MONTHS`, `SUPERVISE_*`, `SPECIAL_REQUIREMENTS` | not_in_gold | — | Job requirements |
| `BASIC_WAGE_RATE_TO`, `OVERTIME_*`, `ADDITIONAL_WAGE_CONDITIONS`, `DEDUCTIONS_FROM_PAY` | not_in_gold | — | Wage terms beyond the offered rate |
| `TYPE_OF_EMPLOYER`, `OTHER_WORKSITE_LOCATION`, `APPENDIX_*`, `FOREIGN_LABOR_RECRUITER`, `AGREEMENTS_ATTACHED`, `JOB_CONTRACT_EXISTS`, `EMP_MSPA_ATTACHED`, `DAILY_TRANSPORTATION`, `ON_THE_JOB_TRAINING_AVAILABLE`, `EMP_PROVIDED_TOOLS_EQUIPMENT`, `BOARD_LODGING_OTHER_FACILITIES`, `PHONE/EMAIL/WEBSITE_TO_APPLY` | not_in_gold | — | Application attributes; deferred, not lost |
| Appendix A file (all columns) | not_in_gold | — | Non-additive worksite list; at most a `has_additional_worksites` flag |
| Record-layout and selected-statistics PDFs | not_in_gold | — | Documentation and audit references |

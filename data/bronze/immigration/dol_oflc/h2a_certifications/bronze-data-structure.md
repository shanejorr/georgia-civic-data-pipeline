# h2a_certifications — Bronze Data Structure

## Overview

- Topic: h2a_certifications
- Source: dol_oflc — U.S. Department of Labor, Employment and Training
  Administration, Office of Foreign Labor Certification (OFLC) **H-2A temporary
  agricultural labor certification** program disclosure data (Forms ETA-9142A and
  ETA-790A), from the OFLC Performance Data page
- Files: **49 files, 382.3 MB**, spanning federal fiscal years **FY2020–FY2026 Q3**:
  - 7 main disclosure workbooks (one per fiscal year; 14,063–24,526 rows × 138–156
    columns; one row per application)
  - 7 Addendum B "additional place of employment" workbooks (83,095–240,094 rows ×
    12–13 columns; one row per extra worksite)
  - 7 Addendum B "additional housing" workbooks (15,191–29,689 rows × 15–18 columns;
    one row per extra housing site)
  - 21 record-layout PDFs (one per workbook) and 7 selected-statistics PDFs (OFLC's
    own one-page fiscal-year summary, incl. positions certified by state)
- Unreadable files: none. Two workbooks (`H-2A_Disclosure_Data_FY2020.xlsx`,
  `H-2A_Disclosure_Data_FY2022_Q4.xlsx`) contain `#NAME?` formula-error cells in
  `ADDITIONAL_JOB_REQUIREMENTS`; `polars.read_excel` (fastexcel) aborts dtype
  inference on them unless that column is forced to string (see ETL consideration 8).
  The repo's `read_bronze_file` (pandas/openpyxl) reads them without help.
- Year representation: **federal fiscal year (Oct 1 – Sep 30), in the filename only**
  (`FY2025_Q4`; FY2020 and FY2021 are annual files with no quarter token). There is no
  year column. The fiscal year is defined on **`DECISION_DATE`**: each file holds the
  applications whose final determination was issued in that fiscal year (record-layout
  "Reporting Period"), verified — every file's `DECISION_DATE` min/max lies inside its
  window (table below). `RECEIVED_DATE` and the employment dates straddle years.
- Filename-to-data year offset: none — `FY2025` means decisions dated 2024-10-01 to
  2025-09-30. **FY2026_Q3 is a partial year** (decisions 2025-10-31 to 2026-06-30,
  cumulative from October 1); DOL will supersede it with the Q4 file.
- Detail levels: **state and county** of the *first worksite* (`WORKSITE_STATE`,
  `WORKSITE_COUNTY`, plus city and ZIP) and of the *primary housing site*
  (`HOUSING_STATE`, `HOUSING_COUNTY`); the Addendum B files add further worksites and
  housing sites (state spelled out, ZIP, county in some eras). County is a **name**
  (`COLQUITT`), never a FIPS code; FY2026 Q3 switches to `COLQUITT COUNTY`.
- Percentage scale: no percentage columns. Counts of workers/positions, dollar wage
  offers (`WAGE_OFFER` per `PER` = Hour or Month), hours, housing units/occupancy.
- Checksums generated: 2026-09-23

## Source Provenance

Copied from `_provenance.md` (written by the downloader).

- **Source URL**: https://www.dol.gov/agencies/eta/foreign-labor/performance (the
  "Performance Data" page; every file link is read from it at run time — no URL is
  hardcoded). Finished years are served under
  `https://www.dol.gov/sites/dolgov/files/ETA/oflc/pdfs/`, the FY2026 Q3 workbooks
  under `https://www.dol.gov/media/` and the FY2026 Q3 PDFs under
  `…/oflc/pdfs/FY26Q3/`. Per-file URLs are in `_provenance.md`.
- **Retrieved**: 2026-09-23 (UTC)
- **Method**: scripted fetch —
  `uv run python -m src.etl.immigration.dol_oflc.download --topics h2a_certifications`
  (re-runnable; existing files are skipped; `--force` re-downloads). Files are selected
  by regex on program, file kind, fiscal year and quarter; DOL's own basenames are kept.
  Transport notes: dol.gov's HTML page answers only over HTTP/2 to a browser identity
  (`_download.get_text` falls back to `curl --http2` on the 403); file URLs need the
  page's `Referer` plus `Sec-Fetch-Site: same-origin` (what a browser sends when the
  link is clicked; a header-less direct navigation and every `HEAD` are refused), and
  Akamai's bot-manager cookie must first be obtained from a one-byte `Range` request to
  a record-layout PDF (a cookie-less session is refused on the `.xlsx` paths).
- **Coverage**: federal fiscal years FY2020–FY2025 (October 1, 2019 through
  September 30, 2025), complete; plus FY2026 through Q3 (October 1, 2025 through
  June 30, 2026), a partial year that later releases will supersede.
- **Cumulative rule**: the page states each data set is cumulative for the fiscal
  year, so only the newest quarter listed per fiscal year is taken (the Q4 file for
  finished years; FY2020/FY2021 are single annual files).
- **Not collected**: H-2A Addendum A (crop or agricultural activity and wage per job
  order; a work *state* only, no county) and its record layouts. FY2025's Addendum A is
  split into `old_form` (ETA-790A v2) and `New_Form` (v3) files after the Farmworker
  Protection Final Rule; **no such split exists in anything collected here** — the
  FY2025 main file carries both form versions in one sheet (v3-only columns are NULL
  for v2 cases), and the Addendum B files are single files per year.
- **Citation**: U.S. Department of Labor, Employment and Training Administration,
  Office of Foreign Labor Certification, H-2A program disclosure data and selected
  statistics (OFLC Performance Data); analyzed by Georgia Civic Data.

## File Checksums

Generated: 2026-09-23 (SHA-256; identical to the table in `_provenance.md`)

| File | SHA-256 |
|------|---------|
| H-2A_Addendum_B_Employ_FY2025_Q4.xlsx | 00d94a5a06ef67a13388af5e6d114f9fa98a694b9e977bf2b653885f82d05586 |
| H-2A_Addendum_B_Employment_FY2021.xlsx | 7337fc9138c565131df3b631fb95802f666f16a3e7f5ca9020ee0501bd240246 |
| H-2A_Addendum_B_Employment_FY2026_Q3.xlsx | bcf37bbc6d6ec359eb512ed8e487b973c957d3e67b16807d35067fb39d219961 |
| H-2A_Addendum_B_Employment_Record_FY2022_Q4.xlsx | ce937723049afe9a5782c7e13b06c2c637a2e23f45653764cb201bcd6bdcd910 |
| H-2A_Addendum_B_Employment_Record_FY2023_Q4.xlsx | 5f2da7cc7ba7d9ca137e660a15d7c76411ab4105aa21a8e303894b377eb6451c |
| H-2A_Addendum_B_Employment_Record_FY2024_Q4.xlsx | 6131abb513ede5416f359b3fdedf924130f95d5fe776f4c422efee0dcbeb9422 |
| H-2A_Addendum_B_Employment_Record_Layout_FY2020.pdf | 78e8fc23dff83e2975e0c34365b4a5eec02f980bd640ff3db2604cc99049dd2c |
| H-2A_Addendum_B_Employment_Record_Layout_FY2021.pdf | 7c4c8d6b43eabc9921a94d462d5045df154457fadc8948383cf6b0243c49dcb5 |
| H-2A_Addendum_B_Employment_Record_Layout_FY2022_Q4.pdf | b59cbbffd94a1c887901f73d4f308fb9bdb4ae6974286a885a8e6e828bdf95c2 |
| H-2A_Addendum_B_Employment_Record_Layout_FY2023_Q4.pdf | f2c2269b54ab111b99f16097c23804b9f3ad97089bbd5a0346770fa2a2be8179 |
| H-2A_Addendum_B_Employment_Record_Layout_FY2024_Q4.pdf | 74b58511e64ee0d1f44e9112d1148271fee4324f3bb0abde45f4e1a58e0bd43b |
| H-2A_Addendum_B_Employment_Record_Layout_FY2025_Q4.pdf | b2058be135134c27e22e45afd42659e4b85407275f7b89e096ee3354bc9b5622 |
| H-2A_Addendum_B_Employment_Record_Layout_FY2026_Q3.pdf | 3ec4bb53f299d9c0a418c256415b405279eb62b0ba5021177fa758fc9a2469b9 |
| H-2A_Addendum_B_Housing_FY2021.xlsx | b2bc605ebb0b535ee5e850354ceb340f73ec5e64fd154a451cd9c1c2f99c22ee |
| H-2A_Addendum_B_Housing_FY2022_Q4.xlsx | e59f607d679fa78894447d6dc5cf86d33eb60b26272cb4488a7e867b059bdd06 |
| H-2A_Addendum_B_Housing_FY2023_Q4.xlsx | 7db3ad99872e5494b51534fb9bdc923594fb234f830a88c712c6bd5c880bbcdb |
| H-2A_Addendum_B_Housing_FY2024_Q4.xlsx | 827a5a0e9a86944ff32391307361216c692504203b78c5b45eb29f0b557b9ab3 |
| H-2A_Addendum_B_Housing_FY2025_Q4.xlsx | 30fbc29c04d8b73bae56de1ebe3c3086482fc5bded63db8fc82eb1b6e4815df5 |
| H-2A_Addendum_B_Housing_FY2026_Q3.xlsx | 5fb32293614068dd8d10f12f54846b35bf472563535e03791f89081fd58b3473 |
| H-2A_Addendum_B_Housing_Record_Layout_FY2020.pdf | 5f25627ca0d1b1f28576bc41ea07de4ad89e8509175ec644ab56cde6b642712e |
| H-2A_Addendum_B_Housing_Record_Layout_FY2021.pdf | a4ecc341ad4d818a035dc9da90904e0cabd81030c9af409f30bf55e652289733 |
| H-2A_Addendum_B_Housing_Record_Layout_FY2022_Q4.pdf | 5d67c3a056b5e5b6aa91a7ab0c4c196ac74ff4a9e96ec99daad2cbb4f1ae1a9e |
| H-2A_Addendum_B_Housing_Record_Layout_FY2023_Q4.pdf | 52f06291a859a482eaf8910ba3a3ad80c25b2cc097a77555d7b15538918ab079 |
| H-2A_Addendum_B_Housing_Record_Layout_FY2024_Q4.pdf | d3bfe515ae87c439a67dce5d7078386e9eec7c7c19730a7cf7918ecf7cc50181 |
| H-2A_Addendum_B_Housing_Record_Layout_FY2025_Q4.pdf | 1674672333c971c696fb28cc86e894124b5221b5f975b1bc7596308bd5eab4bc |
| H-2A_Addendum_B_Housing_Record_Layout_FY2026_Q3.pdf | 7a2dfb54d66a05d2df38714a25199d222b2ac55c76418765536a64053fa2da4e |
| H-2A_Disclosure_Data_FY2020.xlsx | e6827dd0501e53273945d226af06bd00d643f83158bd8287709ca7425a207c31 |
| H-2A_Disclosure_Data_FY2021.xlsx | 1a5d9aa27dfb79130749d8e544399f4177ce7ea063733d70ec7d2fbdcf17c939 |
| H-2A_Disclosure_Data_FY2022_Q4.xlsx | 80460dca450e21fc32736c46594224c3bf718a970c294f38f95dff2df93fb166 |
| H-2A_Disclosure_Data_FY2023_Q4.xlsx | af7e9aff923fc347721e4e511bb0ff06080cefc7235273d1f85f30375b04cfbc |
| H-2A_Disclosure_Data_FY2024_Q4.xlsx | f4cd4871f2fad343bdebbc1389a7fc2c73132bd2f1f1ff142b25508d8d10d438 |
| H-2A_Disclosure_Data_FY2025_Q4.xlsx | 06cd52cb585b858d3c816506df483370f97e6edb2a254fe2735ced832d988dd8 |
| H-2A_Disclosure_Data_FY2026_Q3.xlsx | 1d65712d003b19ad6b6c0f83248c3e0af7887e648cf67ea461e12c8ce0169fdd |
| H-2A_FY2020_AddendumB_Employment.xlsx | 08a915d6b5665d5a3ae23775ada7c239104f32b3d34f27831ea546d09255967c |
| H-2A_FY2020_AddendumB_Housing.xlsx | 208b4d616b802fab75c211f65f69ce31b317323a6ef57f68d6b7cfda694d484b |
| H-2A_Record_Layout_FY2020.pdf | 43bcd95b4a9ca415fb8cd4f1f60d8668f3d998817d734ef37dfbc8a81c1a51cc |
| H-2A_Record_Layout_FY2021.pdf | 7925030d3a010e2e46349ef310123d36eb1f6c9355dea102bbde956c2499a24e |
| H-2A_Record_Layout_FY2022_Q4.pdf | d0cbd6a9b991c09f4b37cc8b4e79a93e3e0a4cf9af0f7669784e95a88d1df743 |
| H-2A_Record_Layout_FY2023_Q4.pdf | 0810674c9c1c911186de5295dec7d45871c8175548e06bc8a453d372dacbf215 |
| H-2A_Record_Layout_FY2024_Q4.pdf | b5b5540b0d77dd070cdbc0a36b316bb8bb8caf07239669c28b93ba01355d8d5c |
| H-2A_Record_Layout_FY2025_Q4.pdf | 1b87e23a0492a37ac434e6533aaf1674cf71c5496af2c507160e7b7d7f482f35 |
| H-2A_Record_Layout_FY2026_Q3.pdf | 4603f246f530c7cdeb2ff89c4a053eb50e510cf9410f03a095a8a654f0f9c2a3 |
| H-2A_Selected_Statistics_FY2020_Q4.pdf | 5e95885cec007de2afd15aae52c84676fa61753413a6fd802914b86a6488508b |
| H-2A_Selected_Statistics_FY2021.pdf | 9fd9b70c196f669a4b5aecf7d68bb29aa43a2e16b3e9e784060bb6533b596130 |
| H-2A_Selected_Statistics_FY2022_Q4.pdf | 2b96b7da5fd1663f63469e9357ecd4dc0c08a905e69f4d1e1237c3dbe7daba33 |
| H-2A_Selected_Statistics_FY2023_Q4.pdf | da2c853c763c44f3b297981b62e9fd553afd0f5a88628e5f4691d4502948fc3b |
| H-2A_Selected_Statistics_FY2024_Q4.pdf | 3d24ab88c88bd9b81eccd86f64c28b5fbc935c8ab14501456b29a368d9cbd3c6 |
| H-2A_Selected_Statistics_FY2025_Q4.pdf | e934bceb85e90fa86881a494a978ecc5f3da0c9965276b7c5f235346a420b91b |
| H-2A_Selected_Statistics_FY2026_Q3.pdf | 4caf7ef7db086fe9811beef1404dff89f9992400919cb2e0f1a4b6587d9f3b39 |
| census_geocoder_worksites.csv | 3f767936822550c023378fefefbcfe1d05f32bf2810de0dace92fa385c2200be |
| tl_2020_13_county20.zip | e73f04b4b56abc2fe8b780994725524000c725ae486a0a7befb7fa087232aaee |

## Excel Sheet Structure

Every workbook has **exactly one sheet**, holding the data with a single header row
(no banner rows, no legend or summary sheets). Sheet names vary by year and carry no
information the filename does not; read sheet 0 by position, never by name.

| File(s) | Sheet | Notes |
|---------|-------|-------|
| `H-2A_Disclosure_Data_FY2020.xlsx` | `H-2A_FY2020Q4` (Data) | 14,063 × 138 |
| `H-2A_Disclosure_Data_FY2021.xlsx` | `H-2A_Disclosure_FY2021Q4` (Data) | 16,334 × 139 |
| `H-2A_Disclosure_Data_FY2022_Q4.xlsx` | `H-2A_Disclosure_Data_FY2022_Q4` (Data) | 19,088 × 139 |
| `H-2A_Disclosure_Data_FY2023_Q4.xlsx` | `H-2A_Disclsosure_Data_FY2023_Q4` (Data; DOL's typo) | 20,881 × 139 |
| `H-2A_Disclosure_Data_FY2024_Q4.xlsx` | `H-2A_Disclosure_FY2024_Q4` (Data) | 22,621 × 154 |
| `H-2A_Disclosure_Data_FY2025_Q4.xlsx` | `H-2A_Disclosure_Data_FY2025_Q4` (Data) | 24,526 × 156 |
| `H-2A_Disclosure_Data_FY2026_Q3.xlsx` | `H-2A_Disclosure_Data_FY2026_Q3` (Data) | 20,638 × 156 |
| `H-2A_FY2020_AddendumB_Employment.xlsx` … `H-2A_Addendum_B_Employment_FY2026_Q3.xlsx` | one Data sheet each (`H-2A_FY2020Q4_Addend_Employment`, `H-2A_FY2021Q4_Add_B_Employment`, `H-2A_Add_B_Employment_FY2022_Q4`, `H-2A_Addendum_B_Employment_Reco`, `H-2A_Disclosure_Add_B_Employ_v2`, `H-2A_Add_B_Employ_FY2025_Q4`, `H-2A_Addendum_B_Employment`) | 83,095 / 123,373 / 156,114 / 180,362 / 216,444 / 240,094 / 188,580 rows |
| `H-2A_FY2020_AddendumB_Housing.xlsx` … `H-2A_Addendum_B_Housing_FY2026_Q3.xlsx` | one Data sheet each (`H-2A_FY2020Q4_AddendumB_Housing`, `H-2A_FY2021Q4_Addm_B_Housing`, `H-2A_Add_B_Housing_FY2022_Q4`, `H-2A_Addendum_B_Housing_FY2023_`, `H-2A_Disclosure_Add_B_Housing`, `H-2A_Add_B_Housing_FY2025_Q4`, `H-2A_Addendum_B_Housing`) | 15,191 / 19,212 / 22,299 / 22,716 / 26,998 / 29,689 / 24,200 rows |

No sheets need concatenating within a file. Across files, each fiscal year's main
workbook is read on its own and stacked; the two Addendum B families are joined to the
main file on `CASE_NUMBER` (or `JOB_ORDER_NUMBER`) when needed.

## Summary

The main file is **one row per H-2A application** (a Form ETA-9142A with its ETA-790A
agricultural clearance order — one job order per application): the employer, the
occupation (SOC), the number of workers needed, the number of **H-2A workers
requested** and the number **certified** by OFLC, the wage offer, the requested and
certified employment period, the first worksite (city/state/ZIP/county) and the
primary housing site (city/state/ZIP/county, units, occupancy), plus roughly a
hundred form attributes (application type, labor-contractor flag, representation,
job requirements, deductions, attachments). The metric users want is **positions
certified** — DOL's own "Review of Positions Certified" by state of employment is
exactly the sum of `TOTAL_WORKERS_H2A_CERTIFIED` over `WORKSITE_STATE` (verified
every year, see the cross-check table). Georgia is the **second-largest H-2A state**:
42,723 positions certified in FY2025 (10.7% of the national 398,258), behind Florida.

The Addendum B files enumerate the *additional* places of employment and housing
sites that an application lists beyond its first worksite/housing (about half of
applications attach one); they carry city/state/ZIP (and county in some years) but
their `TOTAL_WORKERS` is the application's total repeated per row, so they are **not
additive** and serve only to place an application's presence, never to count
positions.

## Measure-Family Assessment

- **Families found**: 3 (the wage offer counted as its own family from 2026-09-25)
- **Verdict**: SINGLE TOPIC — this topic (`h2a_certifications`) carries family 1
  only. Family 2 (worker housing capacity) is its own topic, `h2a_worker_housing`
  (built 2026-09-25 against this bronze through a documentation-only bronze dir,
  `../h2a_worker_housing/`). The wage offer, first classified below as a same-event
  statistic of family 1, was split off on 2026-09-25 when §2a was applied strictly: a
  wage is a price, not a count of job slots (arbitrary key-metric choice, "and" in the
  summary, hourly-only coverage, not additive, and no serving surface could chart it
  inside this table) - it is `h2a_wage_offers` (doc-only dir `../h2a_wage_offers/`).
  `TOTAL_WORKERS_NEEDED` stays in family 1 (subset hierarchy: certified <= requested
  H-2A <= all workers needed) and is served as `num_workers_needed` (contract 1.1.0).

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | An OFLC labor-certification determination on an H-2A job order (the certified job slots) | `TOTAL_WORKERS_H2A_CERTIFIED` (key), `TOTAL_WORKERS_H2A_REQUESTED` (same event, the requested count the certification rate is computed over), `TOTAL_WORKERS_NEEDED` (US + H-2A workers on the job order — same event, broader subset hierarchy), the count of applications (rows, same event) | `num_positions_certified` | `h2a_certifications` (this topic) |
| 2 | Employer-provided worker housing attached to the job order (beds, units) | `TOTAL_UNITS`, `TOTAL_OCCUPANCY` (main file) and the Addendum B housing file's `TOTAL_UNITS`/`TOTAL_OCCUPANCY` per site | `num_housing_beds` (occupancy) | `h2a_worker_housing` (built 2026-09-25) |
| 3 | The wage offered on the certified job orders (a price) | `WAGE_OFFER` where `PER = 'Hour'` (position-weighted average), its N (positions) and applications | `avg_hourly_wage_offer` | `h2a_wage_offers` (built 2026-09-25) |

§2a litmus: a one-sentence summary of the source needs "and" between "positions
certified" and "housing beds"; the headline choice between them would be arbitrary;
housing capacity has structurally different coverage (only employer-provided sites,
addendum rows per site, inspection fields that changed in FY2024). Family 1's
supporting columns are covered by §2a membership: requested count = denominator of
`share_certified`, applications = count of the same event (the wage, first listed here
as a same-event statistic, is family 3 since 2026-09-25 - see the verdict).
The per-day hours, the employment period, and the job-requirement flags are attributes
of the same event and may become categoricals or descriptive columns, not new families.

## Cross-check against DOL's selected statistics

"Review of Positions Certified — Top 10 States of Employment (% of total certified)"
in each `H-2A_Selected_Statistics_*.pdf`, versus this bronze:

| Fiscal year | PDF: Georgia positions certified | Bronze: Σ `TOTAL_WORKERS_H2A_CERTIFIED` where `WORKSITE_STATE = 'GA'` | Bronze: national Σ certified | PDF: national positions certified |
|---|---|---|---|---|
| FY2020 | 27,614 (10.0%) | **27,614** | 275,430 | (PDF lists positions requested 286,900; certified total not tabulated the same way) |
| FY2021 | 35,205 (11.1%) | **35,205** | 317,619 | 317,619 |
| FY2022 | 34,974 (9.4%) | **34,974** | 371,619 | 371,619 |
| FY2023 | 37,536 (9.9%) | **37,536** | 378,513 | 378,513 |
| FY2024 | 43,436 (11.3%) | **43,436** | 384,865 | 384,900 ("all figures are rounded") |
| FY2025 | **42,723 (10.7%)** | **42,723** | 398,059 | 398,258 (rounded) |
| FY2026 Q3 (Oct–Jun) | 39,586 (11.3%) | **39,586** | 349,867 | — |

**The FY2025 check value (42,723) matches exactly.** Definition established by the
match: DOL's "positions certified by state of employment" is the sum of
`TOTAL_WORKERS_H2A_CERTIFIED` over all rows whose **first worksite state**
(`WORKSITE_STATE`) is the state, across every case status (non-certified statuses
carry 0 or NULL certified workers, so restricting to certified statuses gives the same
sum — 42,723 both ways in FY2025; FY2022 gives 34,973 restricted vs 34,974 unrestricted
because one withdrawn/denied row carries a certified count of 1). The PDF's own text
defines the period as "Data as of September 30, 2025" and its Applications Processed
line (24,526 total in FY2025) equals this file's row count.

## Eras

Eras follow the skill's rule (identical column-name sets). The 156-column current
layout is described once in full (Era 5); earlier eras list their differences. For
each family the FY2020 and FY2025 files are profiled in full; intermediate eras give
the categorical values that changed plus row/Georgia totals.

### Main disclosure file — per-file summary

| File | Rows | Unique `CASE_NUMBER` | `DECISION_DATE` min → max | GA rows | GA Σ certified | National Σ certified / requested | GA `WORKSITE_COUNTY` NULL |
|---|---|---|---|---|---|---|---|
| `H-2A_Disclosure_Data_FY2020.xlsx` | 14,063 | 14,059 | 2019-10-01 → 2020-09-30 | 417 | 27,614 | 275,430 / 286,749 | 0 (housing county 18) |
| `H-2A_Disclosure_Data_FY2021.xlsx` | 16,334 | 16,332 | 2020-10-01 → 2021-09-30 | 563 | 35,205 | 317,619 / 330,486 | 0 |
| `H-2A_Disclosure_Data_FY2022_Q4.xlsx` | 19,088 | 19,088 | 2021-10-01 → 2022-09-30 | 614 | 34,974 | 371,619 / 382,354 | 0 |
| `H-2A_Disclosure_Data_FY2023_Q4.xlsx` | 20,881 | 20,881 | 2022-10-03 → 2023-09-29 | 723 | 37,536 | 378,513 / 389,908 | 0 |
| `H-2A_Disclosure_Data_FY2024_Q4.xlsx` | 22,621 | 22,621 | 2023-10-01 → 2024-09-30 | 851 | 43,436 | 384,865 / 391,555 | 0 |
| `H-2A_Disclosure_Data_FY2025_Q4.xlsx` | 24,526 | 24,526 | 2024-10-01 → 2025-09-30 | 867 | 42,723 | 398,059 / 415,496 | **132** (all decided 2025-07-17 → 09-30) |
| `H-2A_Disclosure_Data_FY2026_Q3.xlsx` | 20,638 | 20,638 | 2025-10-31 → 2026-06-30 | 752 | 39,586 | 349,867 / 361,405 | 0 (values carry a ` COUNTY` suffix) |

`CASE_STATUS` counts per file:

| File | Certification | Certification (Expired) | Partial Certification | Partial Certification (Expired) | Withdrawn | Denied |
|---|---|---|---|---|---|---|
| FY2020 | 11,663 | 1,762 | 96 | 31 | 264 | 247 |
| FY2021 | 15,501 | — | 118 | — | 342 | 373 |
| FY2022 | 18,492 | — | 68 | — | 272 | 256 |
| FY2023 | 16,498 | 3,829 | 41 | 11 | 305 | 197 |
| FY2024 | 22,118 | — | 54 | — | 291 | 158 |
| FY2025 | 12,886 (+2 with a trailing space) | 10,479 | 31 | 26 | 954 | 148 |
| FY2026 Q3 | 17,682 | 2,428 | 64 | 6 | 320 | 138 |

Every status value is prefixed `Determination Issued - ` (including Withdrawn and
Denied). "(Expired)" marks a certification whose validity period had passed when DOL
cut the file — it is still a certification and its positions were certified.

### Era 1: FY2020 (138 columns)

The FLAG-era base layout. Differences from Era 5 (FY2025): it lacks the 18 columns
added later (listed under Eras 4 and 5) and uses these names, renamed in later years:
`ATTORNEY_AGENT_EMAIL`, `JOINT_EMPLOYER_APPENDIX_A_ATTACHED`,
`HOURLY_WORK_SCHEDULE_START` / `HOURLY_WORK_SCHEDULE_END` (→ `HOURLY_SCHEDULE_BEGIN`
/ `_END`), `790A_ADDENDUM_A_ATTACHED`, `ADDITIONAL_JOB_REQUIREMENTS`,
`TOTAL_WORKSITE_RECORDS`, `MEALS_CHARGED`, and no `ADDENDUM_C_ATTACHED`.
`TYPE_OF_EMPLOYER_APPLICATION` holds 8 values here (association status is folded in:
`Individual Employer` 10,814, `Association - Agent` 1,879, `Association - Joint
Employer` 704, `Joint Employer` 307, `H-2A Labor Contractor or Job Contractor` 232,
`Association - Joint Employer (H-2A Only)` 62, `Association - Filing as Agent (H-2A
Only)` 49, `Association - Sole Employer` 16); from FY2024 the association status moves
to `AG_ASSN_OR_AGENCY_STATUS`. `TYPE_OF_HOUSING` is free text (3,529 distinct: `House`
1,190, `Frame` 584, `Mobile Home` 578 …); `PER` has 4 values (`Hour` 12,986, `Month`
1,074, `Bi-Weekly` 2, `Week` 1); `FREQUENCY_OF_PAY` includes `Monthly` (22).
`DECISION_DATE` is a **datetime with a time component** in this file only
(`2019-10-01 08:08:38`); every later file has a date. 4 duplicated `CASE_NUMBER`s
(14,059 unique of 14,063).

<!-- H-2A_Disclosure_Data_FY2020.xlsx: 14,063 rows x 138 cols -->
#### Sample Data (H-2A_Disclosure_Data_FY2020.xlsx, 5 rows, key columns, transposed)

| column | row 1 | row 2 | row 3 | row 4 | row 5 |
|---|---|---|---|---|---|
| CASE_NUMBER | H-300-20195-710907 | H-300-20139-580472 | H-300-19353-207102 | H-300-20041-310646 | H-300-19275-817062 |
| CASE_STATUS | Determination Issued - Certificati | Determination Issued - Certificati | Determination Issued - Certificati | Determination Issued - Certificati | Determination Issued - Certificati |
| RECEIVED_DATE | 2020-07-13 17:25:50 | 2020-05-29 09:19:21.980000 | 2020-01-07 12:10:10.690000 | 2020-02-12 22:44:54.920000 | 2019-10-02 00:00:00 |
| DECISION_DATE | 2020-07-24 00:00:00 | 2020-06-25 00:00:00 | 2020-01-27 00:00:00 | 2020-02-26 00:00:00 | 2019-10-16 14:46:34 |
| TYPE_OF_EMPLOYER_APPLICATION | Association - Joint Employer | Individual Employer | Individual Employer | Association - Agent | H-2A Labor Contractor or Job Contr |
| H2A_LABOR_CONTRACTOR | N | Y | N | N |  |
| NATURE_OF_TEMPORARY_NEED | Seasonal | Seasonal | Seasonal | Seasonal | Seasonal |
| EMPLOYER_STATE | ID | FL | LA | KY | IA |
| NAICS_CODE | 112410 | 115115 | 11193 | 1119 | 115115 |
| SOC_CODE | 45-2093.00 | 45-2092.02 | 45-2092.02 | 45-2092.02 | 47-2061 |
| SOC_TITLE | Farmworkers, Farm, Ranch, and Aqua | Farmworkers and Laborers, Crop | Farmworkers and Laborers, Crop | Farmworkers and Laborers, Crop | Construction Laborers |
| JOB_TITLE | RANGE LAMBER | Farm Workers and Laborers, Crop | Field Workers | Farm Workers and Laborers, Crop | Farm Construction Laborer |
| TOTAL_WORKERS_NEEDED | 2 | 48 | 5 | 7 |  |
| TOTAL_WORKERS_H2A_REQUESTED | 2 | 48 | 5 | 7 | 9 |
| TOTAL_WORKERS_H2A_CERTIFIED | 2 | 48 | 5 | 7 | 9 |
| REQUESTED_BEGIN_DATE | 2020-09-06 | 2020-07-19 | 2020-03-02 | 2020-04-20 | 2019-12-01 |
| REQUESTED_END_DATE | 2021-05-15 | 2020-09-05 | 2020-12-31 | 2020-12-20 | 2019-12-06 |
| EMPLOYMENT_BEGIN_DATE | 2020-09-06 | 2020-07-19 | 2020-03-02 | 2020-04-20 | 2019-12-01 |
| EMPLOYMENT_END_DATE | 2021-05-15 | 2020-09-05 | 2020-12-31 | 2020-12-20 | 2019-12-06 |
| WAGE_OFFER | 2133.52 | 13.34 | 11.83 | 12.4 | 14.38 |
| PER | Month | Hour | Hour | Hour | Hour |
| WORKSITE_CITY | MADERA | Millsboro | Edgard | Dover | Paris |
| WORKSITE_STATE | CA | DE | LA | KY | MO |
| WORKSITE_POSTAL_CODE | 93637 | 19966 | 70049 | 41034 | 65275 |
| WORKSITE_COUNTY | MADERA | SUSSEX | ST JOHN THE BAPTIST | MASON | Monroe |
| ADDENDUM_B_WORKSITE_ATTACHED | Y | Y | N | Y |  |
| TOTAL_WORKSITE_RECORDS | 2 | 9 | 1 | 9 |  |
| HOUSING_CITY | MADERA | Seaford | Edgard | Augusta |  |
| HOUSING_STATE | CA | DE | LA | KY |  |
| HOUSING_POSTAL_CODE | 93637 | 19973 | 70049 | 41002 |  |
| HOUSING_COUNTY | MADERA | SUSSEX | ST JOHN THE BAPTIST | BRACKEN |  |
| TYPE_OF_HOUSING | MOBILE RANGE UNITS | Wood Frame | house | Frame |  |
| TOTAL_UNITS | 3 | 1 | 1 | 1 |  |
| TOTAL_OCCUPANCY | 5 | 28 | 10 | 15 |  |
| ADDENDUM_B_HOUSING_ATTACHED | N | Y | N | N |  |
| TOTAL_HOUSING_RECORDS | 1 | 2 | 1 | 1 |  |

#### Statistics (H-2A_Disclosure_Data_FY2020.xlsx, metric and date columns)

| statistic | TOTAL_WORKERS_NEEDED | TOTAL_WORKERS_H2A_REQUESTED | TOTAL_WORKERS_H2A_CERTIFIED | WAGE_OFFER | TOTAL_UNITS | TOTAL_OCCUPANCY | ANTICIPATED_NUMBER_OF_HOURS | RECEIVED_DATE | DECISION_DATE | EMPLOYMENT_BEGIN_DATE | EMPLOYMENT_END_DATE |
|---|---|---|---|---|---|---|---|---|---|---|---|
| count | 13439.0 | 14063.0 | 13574.0 | 14063.0 | 13439.0 | 13439.0 | 13070.0 | 14063 | 14063 | 14063 | 14063 |
| null_count | 624.0 | 0.0 | 489.0 | 0.0 | 624.0 | 624.0 | 993.0 | 0 | 0 | 0 | 0 |
| mean | 23.366917181337897 | 20.39031501102183 | 20.290997495211435 | 147.21487733769465 | 3.861522434704963 | 29.86583823201131 | 42.40132892119357 | 2020-02-20 00:14:09.81 | 2020-03-17 16:28:48.71 | 2020-04-17 16:45:56.50 | 2020-11-16 05:57:09.51 |
| std | 64.39185074896379 | 55.10082079558407 | 55.001905862971626 | 475.9769504326479 | 11.170462391415382 | 113.9979297543031 | 6.314965227997582 |  |  |  |  |
| min | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 2019-05-01 00:00:00 | 2019-10-01 08:08:38 | 2002-07-15 | 2019-11-10 |
| 25% | 3.0 | 2.0 | 2.0 | 12.23 | 1.0 | 4.0 | 40.0 | 2019-12-24 11:15:49.47 | 2020-01-24 00:00:00 | 2020-02-24 | 2020-10-31 |
| 50% | 6.0 | 5.0 | 5.0 | 13.34 | 1.0 | 8.0 | 40.0 | 2020-02-04 12:07:32.74 | 2020-03-02 00:00:00 | 2020-04-01 | 2020-11-28 |
| 75% | 18.0 | 16.0 | 15.0 | 14.52 | 2.0 | 20.0 | 48.0 | 2020-04-15 14:27:01.98 | 2020-05-12 00:00:00 | 2020-06-15 | 2020-12-20 |
| max | 1955.0 | 1955.0 | 1955.0 | 6933.34 | 483.0 | 2115.0 | 96.0 | 2020-09-24 15:28:31.31 | 2020-09-30 00:00:00 | 2020-12-01 | 2025-02-21 |

#### Null Counts (H-2A_Disclosure_Data_FY2020.xlsx, key columns)

| Column | Nulls | Share |
|---|---|---|
| CASE_NUMBER | 0 | 0.0% |
| CASE_STATUS | 0 | 0.0% |
| RECEIVED_DATE | 0 | 0.0% |
| DECISION_DATE | 0 | 0.0% |
| TYPE_OF_EMPLOYER_APPLICATION | 0 | 0.0% |
| H2A_LABOR_CONTRACTOR | 624 | 4.4% |
| NATURE_OF_TEMPORARY_NEED | 0 | 0.0% |
| EMPLOYER_STATE | 16 | 0.1% |
| NAICS_CODE | 2 | 0.0% |
| SOC_CODE | 0 | 0.0% |
| SOC_TITLE | 0 | 0.0% |
| JOB_TITLE | 0 | 0.0% |
| TOTAL_WORKERS_NEEDED | 624 | 4.4% |
| TOTAL_WORKERS_H2A_REQUESTED | 0 | 0.0% |
| TOTAL_WORKERS_H2A_CERTIFIED | 489 | 3.5% |
| REQUESTED_BEGIN_DATE | 0 | 0.0% |
| REQUESTED_END_DATE | 0 | 0.0% |
| EMPLOYMENT_BEGIN_DATE | 0 | 0.0% |
| EMPLOYMENT_END_DATE | 0 | 0.0% |
| WAGE_OFFER | 0 | 0.0% |
| PER | 0 | 0.0% |
| WORKSITE_CITY | 0 | 0.0% |
| WORKSITE_STATE | 0 | 0.0% |
| WORKSITE_POSTAL_CODE | 0 | 0.0% |
| WORKSITE_COUNTY | 0 | 0.0% |
| ADDENDUM_B_WORKSITE_ATTACHED | 624 | 4.4% |
| TOTAL_WORKSITE_RECORDS | 624 | 4.4% |
| HOUSING_CITY | 624 | 4.4% |
| HOUSING_STATE | 624 | 4.4% |
| HOUSING_POSTAL_CODE | 624 | 4.4% |
| HOUSING_COUNTY | 624 | 4.4% |
| TYPE_OF_HOUSING | 624 | 4.4% |
| TOTAL_UNITS | 624 | 4.4% |
| TOTAL_OCCUPANCY | 624 | 4.4% |
| ADDENDUM_B_HOUSING_ATTACHED | 624 | 4.4% |
| TOTAL_HOUSING_RECORDS | 624 | 4.4% |
| ANTICIPATED_NUMBER_OF_HOURS | 993 | 7.1% |

### Era 2: FY2021 (139 columns)

FY2020's set with these renames: `ATTORNEY_AGENT_EMAIL` → `ATTORNEY_AGENT_EMAIL_ADDRESS`,
`JOINT_EMPLOYER_APPENDIX_A_ATTACHED` → `JNT_EMPLOYER_APPEND_A_ATTACHED`,
`HOURLY_WORK_SCHEDULE_START/END` → `HOURLY_SCHEDULE_BEGIN/END`,
`790A_ADDENDUM_A_ATTACHED` → `790A_addendum_a_attached` (lower case),
`ADDITIONAL_JOB_REQUIREMENTS` → `SPECIAL_REQUIREMENTS`, `TOTAL_WORKSITE_RECORDS` →
`TOTAL_WORKSITES_RECORDS`, `MEALS_CHARGED` → `MEALS_CHARGE`; plus one new column,
`ADDENDUM_C_ATTACHED`. Categorical values as FY2020 (`TYPE_OF_EMPLOYER_APPLICATION`
5 values: `Individual Employer` 12,956, `Association - Agent` 2,188, `Association -
Joint Employer` 799, `Joint Employer` 369, `Association - Sole Employer` 22;
`CASE_STATUS` 4 values, no "(Expired)"; `TYPE_OF_HOUSING` free text, 3,423 distinct).
2 duplicated `CASE_NUMBER`s. 16,334 rows; GA 563 rows / 35,205 certified.

### Era 3: FY2022–FY2023 (139 columns)

FY2021's set with five names reverted to the FY2020 spelling (`ATTORNEY_AGENT_EMAIL`,
`JOINT_EMPLOYER_APPENDIX_A_ATTACHED`, `790A_ADDENDUM_A_ATTACHED`,
`ADDITIONAL_JOB_REQUIREMENTS`, `MEALS_CHARGED`) while keeping
`HOURLY_SCHEDULE_BEGIN/END`, `TOTAL_WORKSITES_RECORDS` and `ADDENDUM_C_ATTACHED`.
FY2023 reintroduces the "(Expired)" statuses (3,829 + 11). `TYPE_OF_HOUSING` starts to
carry the controlled values (`Employer` 15,245, `Rental` 1,450) alongside free text
(1,213 distinct in FY2023). `EMPLOYER_COUNTRY` includes `GEORGIA` (the country — 3
employers; see ETL consideration 5). FY2022: 19,088 rows, GA 614 / 34,974; FY2023:
20,881 rows, GA 723 / 37,536. `ADDITIONAL_JOB_REQUIREMENTS` holds `#NAME?` error
cells in FY2022.

### Era 4: FY2024 (154 columns)

Adds the Farmworker Protection Final Rule (ETA-9142A/790A **v3**) fields:
`AG_ASSN_OR_AGENCY_STATUS`, `PREV_TRADE_NAME_DBA_1`, `PREV_TRADE_NAME_DBA_2`,
`EMPLOYER_FEIN`, `APPENDIX_C_ATTACHED`, `USING_AGENT_RECRUITER`,
`AGENT_RECRUITER_AGREEMENT_ATTACHED`, `APPENDIX_D_ATTACHED`,
`PIECE_RATE_ADDITIONAL_INFO`, `OVERTIME_PAY`, `MIN_STANDARDS`,
`HOUSING_COMPLIANCE_SWA`, `HOUSING_COMPLIANCE_OTHER`,
`HOUSING_COMPLIANCE_OTHER_SPECIFY`, `PHONE_EXT_TO_APPLY`; renames
`TOTAL_WORKSITES_RECORDS` back to `TOTAL_WORKSITE_RECORDS`.
`TYPE_OF_EMPLOYER_APPLICATION` collapses to 2 values (`Individual Employer` 22,421,
`Joint Employer` 200) with the association status now in `AG_ASSN_OR_AGENCY_STATUS`;
`TYPE_OF_HOUSING` becomes controlled (`Employer` 21,436, `Rental` 1,181, 4 stray
free-text values); `ADDENDUM_B_HOUSING_ATTACHED` changes its "no" token from `N` to
`N/A`; `FREQUENCY_OF_PAY` drops `Monthly`. 22,621 rows; GA 851 / 43,436.

### Era 5: FY2025–FY2026 Q3 (156 columns)

Adds `LAWFIRM_BUSINESS_FEIN` and `PREPARER_FEIN`. The record layout notes that from
2024-09-12 two form versions coexist (v2 for parties to the *Kansas v. DOL*
injunction, v3 otherwise); the v3-only columns (`APPENDIX_C_ATTACHED`,
`USING_AGENT_RECRUITER`, `AGENT_RECRUITER_AGREEMENT_ATTACHED`, `APPENDIX_D_ATTACHED`,
95.4% NULL in FY2025) identify v3 cases. FY2026 Q3 has the same columns; its county
values carry a ` COUNTY` suffix (`TATTNALL COUNTY`), which no earlier file has.

| Column | Description |
|--------|-------------|
| `CASE_NUMBER` | OFLC application id (`H-300-25184-151634`); unique within a file |
| `CASE_STATUS` | Final determination: `Determination Issued - Certification` / `… (Expired)` / `… Partial Certification` / `… Partial Certification (Expired)` / `… Withdrawn` / `… Denied` |
| `RECEIVED_DATE` | Datetime the application reached OFLC |
| `DECISION_DATE` | Date of the determination — **defines the fiscal year** |
| `TYPE_OF_EMPLOYER_APPLICATION` | `Individual Employer` / `Joint Employer` |
| `AG_ASSN_OR_AGENCY_STATUS` | `Association - Agent` / `Association - Joint Employer` / `Association - Sole Employer` (NULL when not an association filing; FY2024+) |
| `H2A_LABOR_CONTRACTOR` | Y/N — employer is an H-2A labor contractor (H-2ALC) |
| `NATURE_OF_TEMPORARY_NEED` | `Seasonal` / `Other Temporary Need` |
| `EMERGENCY_FILING` | Y/N |
| `EMPLOYER_NAME`, `TRADE_NAME_DBA`, `PREV_TRADE_NAME_DBA_1/2` | Employer legal and trade names |
| `EMPLOYER_ADDRESS_1/2`, `EMPLOYER_CITY`, `EMPLOYER_STATE`, `EMPLOYER_POSTAL_CODE`, `EMPLOYER_COUNTRY`, `EMPLOYER_PROVINCE`, `EMPLOYER_PHONE`, `EMPLOYER_PHONE_EXT` | Employer's business address (**not** the worksite; `EMPLOYER_COUNTRY = 'GEORGIA'` is the country) |
| `EMPLOYER_FEIN` | Employer's federal EIN (FY2024+) |
| `NAICS_CODE` | Employer's NAICS industry code (4–6 digits, integer-typed) |
| `EMPLOYER_POC_*` (13 columns) | Employer point-of-contact name, title, address, phone, email |
| `TYPE_OF_REPRESENTATION` | `Agent` / `Attorney` / `None` |
| `ATTORNEY_AGENT_*` (14 columns), `LAWFIRM_NAME_BUSINESS_NAME`, `LAWFIRM_BUSINESS_FEIN`, `STATE_OF_HIGHEST_COURT`, `NAME_OF_HIGHEST_STATE_COURT` | Representative's identity and contact details |
| `SOC_CODE`, `SOC_TITLE` | Occupation (`45-2092.00` Farmworkers and Laborers, Crop, Nursery, and Greenhouse; `45-2091.00` Agricultural Equipment Operators; `45-2093.00` Farmworkers, Farm, Ranch, and Aquacultural Animals; …) |
| `APPENDIX_C_ATTACHED`, `790A_ADDENDUM_B_ATTACHED`, `WORK_CONTRACTS_ATTACHED`, `EMPLOYER_MSPA_ATTACHED`, `SURETY_BOND_ATTACHED`, `HOUSING_TRANSPORTATION`, `USING_AGENT_RECRUITER`, `AGENT_RECRUITER_AGREEMENT_ATTACHED`, `APPENDIX_D_ATTACHED`, `APPENDIX_A_ATTACHED`, `JOINT_EMPLOYER_APPENDIX_A_ATTACHED` | Y / N / N/A attachment flags from the application |
| `PREPARER_*` (6 columns) | Preparer name, FEIN, business, email |
| `JOB_ORDER_NUMBER` | Form ETA-790A id (`JO-A-300-…`); one per application |
| `JOB_TITLE` | Free-text job title |
| `TOTAL_WORKERS_NEEDED` | US + H-2A full-time workers needed on the job order |
| `TOTAL_WORKERS_H2A_REQUESTED` | H-2A workers requested (the record layout spells it `TOTAL_WORKERS_H-2A_REQUESTED`; the header has no hyphen) |
| `TOTAL_WORKERS_H2A_CERTIFIED` | **H-2A workers certified by OFLC — the key metric**; NULL on withdrawn/denied rows |
| `REQUESTED_BEGIN_DATE`, `REQUESTED_END_DATE` | Requested employment period |
| `EMPLOYMENT_BEGIN_DATE`, `EMPLOYMENT_END_DATE` | Certified employment period |
| `ON_CALL_REQUIREMENT` | Y/N |
| `ANTICIPATED_NUMBER_OF_HOURS`, `SUNDAY_HOURS` … `SATURDAY_HOURS`, `HOURLY_SCHEDULE_BEGIN`, `HOURLY_SCHEDULE_END` | Weekly and daily hours, schedule times (`7:00 AM`) |
| `WAGE_OFFER`, `PER` | Wage offer and its unit: `Hour` (23,329) or `Month` (1,197 — range/livestock jobs) |
| `PIECE_RATE_OFFER`, `PIECE_RATE_UNIT`, `PIECE_RATE_ADDITIONAL_INFO`, `OVERTIME_PAY` | Piece-rate details (mostly free text), overtime flag |
| `790A_ADDENDUM_A_ATTACHED` | Y/N — crop/activity addendum attached |
| `FREQUENCY_OF_PAY`, `OTHER_FREQUENCY_OF_PAY` | `Weekly` / `Biweekly` / `Other` (+ free text) |
| `DEDUCTIONS_FROM_PAY`, `MIN_STANDARDS` | Free text; Y/N |
| `EDUCATION_LEVEL`, `WORK_EXPERIENCE_MONTHS`, `TRAINING_MONTHS` | Job requirements |
| `CERTIFICATION_REQUIREMENTS`, `DRIVER_REQUIREMENTS`, `CRIMINAL_BACKGROUND_CHECK`, `DRUG_SCREEN`, `LIFTING_REQUIREMENTS`, `LIFTING_AMOUNT`, `EXPOSURE_TO_TEMPERATURES`, `EXTENSIVE_PUSHING_PULLING`, `EXTENSIVE_SITTING_WALKING`, `FREQUENT_STOOPING_BENDING_OVER`, `REPETITIVE_MOVEMENTS`, `SUPERVISE_OTHER_EMP`, `SUPERVISE_HOW_MANY`, `ADDITIONAL_JOB_REQUIREMENTS` | Y/N job-condition flags, lifting pounds, free text |
| `WORKSITE_ADDRESS`, `WORKSITE_CITY`, `WORKSITE_STATE`, `WORKSITE_POSTAL_CODE`, `WORKSITE_COUNTY` | **First worksite** — the geography this topic uses (2-letter state; county name, uppercase) |
| `ADDENDUM_B_WORKSITE_ATTACHED`, `TOTAL_WORKSITE_RECORDS` | Y/N and count of additional places of employment (Addendum B employment file) |
| `HOUSING_ADDRESS_LOCATION`, `HOUSING_CITY`, `HOUSING_STATE`, `HOUSING_POSTAL_CODE`, `HOUSING_COUNTY` | Primary housing site |
| `TYPE_OF_HOUSING` | `Employer` / `Rental` (free text before FY2024) |
| `TOTAL_UNITS`, `TOTAL_OCCUPANCY` | Housing units and capacity (family 2) |
| `HOUSING_COMPLIANCE_LOCAL/SWA/STATE/FEDERAL/OTHER`, `HOUSING_COMPLIANCE_OTHER_SPECIFY` | Y/N inspection-standard flags |
| `ADDENDUM_B_HOUSING_ATTACHED`, `TOTAL_HOUSING_RECORDS` | `Y` / `N/A` and count of additional housing sites |
| `MEALS_PROVIDED`, `MEALS_CHARGED`, `MEAL_REIMBURSEMENT_MINIMUM`, `MEAL_REIMBURSEMENT_MAXIMUM` | Meals terms |
| `PHONE_TO_APPLY`, `PHONE_EXT_TO_APPLY`, `EMAIL_TO_APPLY`, `WEBSITE_TO_APPLY` | How US workers apply |
| `TOTAL_ADDENDUM_A_RECORDS`, `ADDENDUM_C_ATTACHED` | Addendum counts/flags |

<!-- H-2A_Disclosure_Data_FY2025_Q4.xlsx: 24,526 rows x 156 cols -->
#### Sample Data (H-2A_Disclosure_Data_FY2025_Q4.xlsx, 5 rows, key columns, transposed)

| column | row 1 | row 2 | row 3 | row 4 | row 5 |
|---|---|---|---|---|---|
| CASE_NUMBER | H-300-25184-151634 | H-300-25124-935227 | H-300-24345-529447 | H-300-25030-653201 | H-300-24267-357964 |
| CASE_STATUS | Determination Issued - Certificati | Determination Issued - Certificati | Determination Issued - Certificati | Determination Issued - Certificati | Determination Issued - Certificati |
| RECEIVED_DATE | 2025-07-14 17:31:37.750000 | 2025-05-14 08:42:45.470000 | 2024-12-10 18:08:21.380000 | 2025-02-07 15:37:11.990000 | 2024-10-04 12:03:40.260000 |
| DECISION_DATE | 2025-08-18 | 2025-06-11 | 2025-01-18 | 2025-02-28 | 2024-10-28 |
| TYPE_OF_EMPLOYER_APPLICATION | Individual Employer | Individual Employer | Individual Employer | Individual Employer | Individual Employer |
| H2A_LABOR_CONTRACTOR | N | N | N | N | N |
| NATURE_OF_TEMPORARY_NEED | Seasonal | Seasonal | Seasonal | Seasonal | Seasonal |
| EMPLOYER_STATE | NE | KY | SD | KS | FL |
| NAICS_CODE | 115115 | 1119 | 115112 | 111191 | 11121 |
| SOC_CODE | 45-2092.00 | 45-2092.00 | 45-2091.00 | 45-2091.00 | 45-2092.00 |
| SOC_TITLE | Farmworkers and Laborers, Crop, Nu | Farmworkers and Laborers, Crop, Nu | Agricultural Equipment Operators | Agricultural Equipment Operators | Farmworkers and Laborers, Crop, Nu |
| JOB_TITLE | Farmworkers/Laborers | Farmworkers and Laborers, Crop, Nu | Farm Worker General | Ag Equipment Operator | Farmworker |
| TOTAL_WORKERS_NEEDED | 2 | 8 | 1 | 2 | 92 |
| TOTAL_WORKERS_H2A_REQUESTED | 2 | 8 | 1 | 2 | 92 |
| TOTAL_WORKERS_H2A_CERTIFIED | 2 | 8 | 1 | 2 | 92 |
| REQUESTED_BEGIN_DATE | 2025-09-01 | 2025-07-15 | 2025-02-20 | 2025-04-15 | 2024-12-04 |
| REQUESTED_END_DATE | 2026-07-01 | 2026-01-15 | 2025-12-19 | 2026-02-15 | 2025-04-19 |
| EMPLOYMENT_BEGIN_DATE | 2025-09-01 | 2025-07-15 | 2025-02-20 | 2025-04-15 | 2024-12-04 |
| EMPLOYMENT_END_DATE | 2026-07-01 | 2026-01-15 | 2025-12-19 | 2026-02-15 | 2025-04-19 |
| WAGE_OFFER | 19.21 | 15.87 | 18.32 | 19.21 | 14.77 |
| PER | Hour | Hour | Hour | Hour | Hour |
| WORKSITE_CITY | Cook | Scottsville | Reliance | St John | Hastings |
| WORKSITE_STATE | NE | KY | SD | KS | FL |
| WORKSITE_POSTAL_CODE | 68329 | 42164 | 57569 | 67576 | 32145 |
| WORKSITE_COUNTY |  | ALLEN | LYMAN | STAFFORD | ST JOHNS |
| ADDENDUM_B_WORKSITE_ATTACHED | N | Y | N | Y | Y |
| TOTAL_WORKSITE_RECORDS | 1 | 4 | 1 | 3 | 8 |
| HOUSING_CITY | Cook | Scottsville | Reliance  | St John | Elkton |
| HOUSING_STATE | NE | KY | SD | KS | FL |
| HOUSING_POSTAL_CODE | 68329 | 42164 | 57569 | 67576 | 32033 |
| HOUSING_COUNTY |  | ALLEN | LYMAN | STAFFORD | ST JOHNS |
| TYPE_OF_HOUSING | Employer | Employer | Employer | Employer | Employer |
| TOTAL_UNITS | 1 | 1 | 1 | 1 | 21 |
| TOTAL_OCCUPANCY | 4 | 18 | 1 | 4 | 96 |
| ADDENDUM_B_HOUSING_ATTACHED | N/A | N/A | N/A | N/A | N/A |
| TOTAL_HOUSING_RECORDS | 1 | 1 | 1 | 1 | 1 |

#### Statistics (H-2A_Disclosure_Data_FY2025_Q4.xlsx, metric and date columns)

| statistic | TOTAL_WORKERS_NEEDED | TOTAL_WORKERS_H2A_REQUESTED | TOTAL_WORKERS_H2A_CERTIFIED | WAGE_OFFER | TOTAL_UNITS | TOTAL_OCCUPANCY | ANTICIPATED_NUMBER_OF_HOURS | RECEIVED_DATE | DECISION_DATE | EMPLOYMENT_BEGIN_DATE | EMPLOYMENT_END_DATE |
|---|---|---|---|---|---|---|---|---|---|---|---|
| count | 24526.0 | 24526.0 | 23414.0 | 24526.0 | 24526.0 | 24526.0 | 23464.0 | 24526 | 24523 | 24526 | 24526 |
| null_count | 0.0 | 0.0 | 1112.0 | 0.0 | 0.0 | 0.0 | 1062.0 | 0 | 3 | 0 | 0 |
| mean | 20.781252548316072 | 16.94104215934111 | 17.00089689929102 | 115.62451928565602 | 3.550477044768817 | 27.331688820027725 | 44.25127663654961 | 2025-02-11 03:02:35.75 | 2025-03-08 13:59:17.42 | 2025-04-11 21:37:44.27 | 2025-11-12 08:52:35.24 |
| std | 65.71485663117535 | 50.691096133297464 | 50.9533152577994 | 474.8980503723478 | 10.881373154597979 | 99.36419008686539 | 7.7052011585555285 |  |  |  |  |
| min | 1.0 | 1.0 | 1.0 | 9.94 | 1.0 | 0.0 | 0.0 | 2024-01-09 11:12:02.31 | 2024-10-01 | 2024-02-20 | 2024-08-01 |
| 25% | 2.0 | 2.0 | 2.0 | 15.87 | 1.0 | 4.0 | 40.0 | 2024-12-12 01:35:44.28 | 2025-01-14 | 2025-02-15 | 2025-10-31 |
| 50% | 5.0 | 4.0 | 4.0 | 17.79 | 1.0 | 6.0 | 40.0 | 2025-01-21 06:47:10.60 | 2025-02-18 | 2025-03-17 | 2025-11-29 |
| 75% | 14.0 | 12.0 | 12.0 | 19.21 | 2.0 | 16.0 | 48.0 | 2025-04-03 13:33:36.16 | 2025-04-28 | 2025-06-01 | 2025-12-15 |
| max | 2620.0 | 2341.0 | 2341.0 | 4820.42 | 320.0 | 3036.0 | 98.0 | 2025-09-26 10:20:38.92 | 2025-09-30 | 2026-03-15 | 2028-07-01 |

#### Null Counts (H-2A_Disclosure_Data_FY2025_Q4.xlsx, key columns)

| Column | Nulls | Share |
|---|---|---|
| CASE_NUMBER | 0 | 0.0% |
| CASE_STATUS | 0 | 0.0% |
| RECEIVED_DATE | 0 | 0.0% |
| DECISION_DATE | 3 | 0.0% |
| TYPE_OF_EMPLOYER_APPLICATION | 0 | 0.0% |
| H2A_LABOR_CONTRACTOR | 0 | 0.0% |
| NATURE_OF_TEMPORARY_NEED | 0 | 0.0% |
| EMPLOYER_STATE | 31 | 0.1% |
| NAICS_CODE | 0 | 0.0% |
| SOC_CODE | 0 | 0.0% |
| SOC_TITLE | 1 | 0.0% |
| JOB_TITLE | 0 | 0.0% |
| TOTAL_WORKERS_NEEDED | 0 | 0.0% |
| TOTAL_WORKERS_H2A_REQUESTED | 0 | 0.0% |
| TOTAL_WORKERS_H2A_CERTIFIED | 1,112 | 4.5% |
| REQUESTED_BEGIN_DATE | 0 | 0.0% |
| REQUESTED_END_DATE | 0 | 0.0% |
| EMPLOYMENT_BEGIN_DATE | 0 | 0.0% |
| EMPLOYMENT_END_DATE | 0 | 0.0% |
| WAGE_OFFER | 0 | 0.0% |
| PER | 0 | 0.0% |
| WORKSITE_CITY | 0 | 0.0% |
| WORKSITE_STATE | 0 | 0.0% |
| WORKSITE_POSTAL_CODE | 0 | 0.0% |
| WORKSITE_COUNTY | 2,069 | 8.4% |
| ADDENDUM_B_WORKSITE_ATTACHED | 0 | 0.0% |
| TOTAL_WORKSITE_RECORDS | 0 | 0.0% |
| HOUSING_CITY | 0 | 0.0% |
| HOUSING_STATE | 0 | 0.0% |
| HOUSING_POSTAL_CODE | 0 | 0.0% |
| HOUSING_COUNTY | 2,076 | 8.5% |
| TYPE_OF_HOUSING | 0 | 0.0% |
| TOTAL_UNITS | 0 | 0.0% |
| TOTAL_OCCUPANCY | 0 | 0.0% |
| ADDENDUM_B_HOUSING_ATTACHED | 0 | 0.0% |
| TOTAL_HOUSING_RECORDS | 0 | 0.0% |
| ANTICIPATED_NUMBER_OF_HOURS | 1,062 | 4.3% |

Full-file null rates worth knowing (FY2025): `TOTAL_WORKERS_H2A_CERTIFIED` 4.5%
(= withdrawn + denied rows), `WORKSITE_COUNTY` 8.4% and `HOUSING_COUNTY` 8.5% (every
null-county row was decided 2025-07-08 → 2025-09-30 — county capture stopped in the
last quarter and returns with a suffix in FY2026 Q3), `ANTICIPATED_NUMBER_OF_HOURS`
4.3%, `AG_ASSN_OR_AGENCY_STATUS` 85.9%, `TYPE_OF_REPRESENTATION` and all
`ATTORNEY_AGENT_*` 8.3% (unrepresented filers), `PREPARER_*` 82–95%, v3-only flags
95.4%, `PREV_TRADE_NAME_DBA_*` ~100%. `WORKSITE_STATE`, `WORKSITE_CITY`,
`WORKSITE_POSTAL_CODE`, `HOUSING_STATE`/`CITY`/`POSTAL_CODE` are never null.

#### Categorical Columns (FY2025; other eras noted)

| Column | Distinct values (count) |
|--------|-------------------------|
| `CASE_STATUS` | `Determination Issued - Certification` 12,886; `… Certification (Expired)` 10,479; `… Withdrawn` 954; `… Denied` 148; `… Partial Certification` 31; `… Partial Certification (Expired)` 26; `Determination Issued - Certification ` (trailing space) 2 |
| `TYPE_OF_EMPLOYER_APPLICATION` | `Individual Employer` 24,337; `Joint Employer` 189 (8 values in FY2020, 5 in FY2021–FY2023 — see Era 1) |
| `AG_ASSN_OR_AGENCY_STATUS` | `Association - Agent` 2,927; `Association - Joint Employer` 320; `Association - Sole Employer` 216; NULL 21,063 |
| `H2A_LABOR_CONTRACTOR` | `N` 20,576; `Y` 3,950 |
| `NATURE_OF_TEMPORARY_NEED` | `Seasonal` 24,479; `Other Temporary Need` 47 |
| `EMERGENCY_FILING` | `N` 20,753; `Y` 3,773 |
| `EMPLOYER_STATE` | 51 values; top `FL` 1,705, `TX` 1,554, `ND` 1,480, `LA` 1,474, `CA` 1,224, … `GA` 666 |
| `EMPLOYER_COUNTRY` | `UNITED STATES OF AMERICA` 24,495; `GEORGIA` 15; `CANADA` 10; `AFGHANISTAN` 2; `LAOS`, `UGANDA`, `MEXICO`, `ALBANIA` 1 each |
| `TYPE_OF_REPRESENTATION` | `Agent` 19,417; `Attorney` 3,081; `None` 3; NULL 2,025 |
| `SOC_CODE` | 87 values; `45-2092.00` 12,067; `45-2091.00` 6,209; `45-2093.00` 4,343; `53-3032.00` 437; `53-3053.00` 401; `47-2061.00` 218; `49-3041.00` 174; `45-1011.00` 115; `45-2041.00` 87; `53-3033.00` 44 (all carry a `.00` suffix) |
| `SOC_TITLE` | 131 values (titles vary in punctuation for the same code) |
| `PER` | `Hour` 23,329; `Month` 1,197 |
| `FREQUENCY_OF_PAY` | `Weekly` 13,734; `Biweekly` 8,107; `Other` 2,685 (`Monthly` also appears FY2020–FY2023) |
| `EDUCATION_LEVEL` | `None` 24,022; `High School/GED` 481; `Other degree (JD, MD, etc.)` 14; `Bachelor's` 5; `Associate's` 2; `Master's` 2 |
| `ON_CALL_REQUIREMENT`, `OVERTIME_PAY`, `MIN_STANDARDS`, `CERTIFICATION_REQUIREMENTS`, `DRIVER_REQUIREMENTS`, `CRIMINAL_BACKGROUND_CHECK`, `DRUG_SCREEN`, `LIFTING_REQUIREMENTS`, `EXPOSURE_TO_TEMPERATURES`, `EXTENSIVE_PUSHING_PULLING`, `EXTENSIVE_SITTING_WALKING`, `FREQUENT_STOOPING_BENDING_OVER`, `REPETITIVE_MOVEMENTS`, `SUPERVISE_OTHER_EMP`, `MEALS_PROVIDED`, `790A_ADDENDUM_A_ATTACHED`, `790A_ADDENDUM_B_ATTACHED`, `WORK_CONTRACTS_ATTACHED`, `SURETY_BOND_ATTACHED`, `HOUSING_TRANSPORTATION`, `ADDENDUM_B_WORKSITE_ATTACHED`, `ADDENDUM_C_ATTACHED`, `HOUSING_COMPLIANCE_*` | `Y` / `N` flags |
| `EMPLOYER_MSPA_ATTACHED`, `USING_AGENT_RECRUITER`, `AGENT_RECRUITER_AGREEMENT_ATTACHED`, `APPENDIX_D_ATTACHED`, `JOINT_EMPLOYER_APPENDIX_A_ATTACHED`, `ADDENDUM_B_HOUSING_ATTACHED` | `Y` / `N` / `N/A` |
| `APPENDIX_A_ATTACHED` | `Y` 24,526 (constant) |
| `WORKSITE_STATE` | 51 values (50 states + PR; no DC): `TX` 1,580, `LA` 1,503, `ND` 1,483, `KY` 1,189, `CA` 1,155, `FL` 1,119, `AR` 1,019, `ID` 938, `NY` 892, **`GA` 867**, `MS` 726, `MT` 724, `NC` 718, `MI` 634, `SD` 625 … |
| `WORKSITE_COUNTY` | 1,570 values nationally (uppercase names, no state qualifier — `WASHINGTON`, `JEFFERSON` recur across states); **Georgia FY2025: 110 values**, top `COLQUITT` 44, `COFFEE` 43, `TATTNALL` 36, `BACON` 36, `APPLING` 27, `DECATUR` 25, `CRISP` 24, `WARE` 21, `CLINCH` 21, `MITCHELL` 20, `TIFT` 17, `BERRIEN` 16, `PIERCE` 14, `BROOKS` 14, `TOOMBS` 13, `SUMTER` 13, `SCREVEN` 12, `ECHOLS` 12, `COOK` 12, `SEMINOLE` 10 (all valid Georgia county names once upper-cased; 132 NULL) |
| `HOUSING_STATE` | 51 values, `GA` 872 |
| `HOUSING_COUNTY` | Georgia FY2025: 110 values, top `COLQUITT` 46, `COFFEE` 42, `TATTNALL` 40, `APPLING` 34, `DECATUR` 33, `BACON` 28 … (133 NULL) |
| `TYPE_OF_HOUSING` | `Employer` 23,371; `Rental` 1,155 (free text, 3,400+ values, in FY2020–FY2022; mixed in FY2023) |
| `HOUSING_COMPLIANCE_OTHER_SPECIFY` | 27 free-text values (`Public Accommodations`, `GA Dept of Health`, …) |

#### Suppression Markers

None. These are administrative extracts with no suppressed cells: a missing value is
an unanswered or inapplicable form item. String columns that are numeric-with-text
are `PHONE_TO_APPLY` (formatted phone numbers) and the postal codes (ZIP+4 in some
rows; typed integer in FY2021, string elsewhere).

### Addendum B — additional places of employment

| File | Rows | Unique cases | GA rows (state spelled `GEORGIA`) | County column |
|---|---|---|---|---|
| `H-2A_FY2020_AddendumB_Employment.xlsx` | 83,095 | 6,430 | 2,139 | absent |
| `H-2A_Addendum_B_Employment_FY2021.xlsx` | 123,373 | 8,391 | 3,826 | absent |
| `H-2A_Addendum_B_Employment_Record_FY2022_Q4.xlsx` | 156,114 | 9,746 | 4,939 | absent |
| `H-2A_Addendum_B_Employment_Record_FY2023_Q4.xlsx` | 180,362 | 10,769 | 6,628 | absent |
| `H-2A_Addendum_B_Employment_Record_FY2024_Q4.xlsx` | 216,444 | 11,889 | 6,662 | absent |
| `H-2A_Addendum_B_Employ_FY2025_Q4.xlsx` | 240,094 | 12,844 | 8,151 | **present** (`PLACE_OF_EMPLOYMENT_COUNTY`; 14.0% NULL nationally, 1,694 of 8,151 GA rows NULL) |
| `H-2A_Addendum_B_Employment_FY2026_Q3.xlsx` | 188,580 | 10,364 | 5,812 | absent again |

**Era A** (12 columns; FY2020–FY2024 and FY2026 Q3): `CASE_NUMBER`, `JOB_ORDER_NUMBER`,
`NAME_OF_AGRICULTURAL_BUSINESS`, `PLACE_OF_EMPLOYMENT_ADDRESS1`, `…_ADDRESS2`,
`…_CITY`, `…_STATE` (full state name, `GEORGIA`), `…_POSTAL_CODE` (integer-typed; ~16–18%
NULL), `ADDITIONAL_PLACE_OF_EMPLOYMENT_INFORMATION` (free text, ~50% NULL),
`REQUESTED_BEGIN_DATE`, `REQUESTED_END_DATE`, `TOTAL_WORKERS`.
**Era B** (13 columns; FY2025 only) inserts `PLACE_OF_EMPLOYMENT_COUNTY` after the
postal code. The record layouts for FY2025/FY2026 list the county field; the FY2026 Q3
extract nevertheless omits it. So the prompt's note "Addendum B has city/state/ZIP
only" holds for every employment file except FY2025.

`TOTAL_WORKERS` is *not* per worksite: the layout defines it as the total H-2A workers
requested by the employer (v2 forms; "no values for v3"), repeated on each of the
application's rows — Georgia rows sum to 579,201 in FY2025 against 42,723 certified.
Never sum it.

<!-- H-2A_FY2020_AddendumB_Employment.xlsx: 83,095 rows x 12 cols -->
#### Sample Data (H-2A_FY2020_AddendumB_Employment.xlsx, 5 rows, key columns, transposed)

| column | row 1 | row 2 | row 3 | row 4 | row 5 |
|---|---|---|---|---|---|
| CASE_NUMBER | H-300-20030-288208 | H-300-20182-688238 | H-300-20185-695074 | H-300-20080-422901 | H-300-20182-686554 |
| JOB_ORDER_NUMBER | JO-A-300-20030-288208 | JO-A-300-20182-688238 | JO-A-300-20185-695074 | JO-A-300-20080-422901 | JO-A-300-20182-686554 |
| NAME_OF_AGRICULTURAL_BUSINESS | Duda Farm Fresh Foods, Inc | Mission Citrus and Pacific Avenue  | 4 Little Devils Farms, Inc. | Twin Gardens Inc | KRC Orchards, LLC   FEIN# 47-08936 |
| PLACE_OF_EMPLOYMENT_CITY | Chualar | YUMA | Wellton | Harvard | Brewster |
| PLACE_OF_EMPLOYMENT_STATE | CALIFORNIA | ARIZONA | ARIZONA | ILLINOIS | WASHINGTON |
| PLACE_OF_EMPLOYMENT_POSTAL_CODE | 93925 | 85365 | 85356 |  | 98812 |
| REQUESTED_BEGIN_DATE | 2020-03-30 | 2020-08-31 | 2020-09-01 | 2020-06-01 | 2020-09-12 |
| REQUESTED_END_DATE | 2020-11-14 | 2021-02-01 | 2021-03-31 | 2020-10-02 | 2020-11-13 |
| TOTAL_WORKERS | 72 | 350 | 9 | 19 | 85 |

#### Statistics (H-2A_FY2020_AddendumB_Employment.xlsx, metric and date columns)

| statistic | TOTAL_WORKERS | PLACE_OF_EMPLOYMENT_POSTAL_CODE | REQUESTED_BEGIN_DATE | REQUESTED_END_DATE |
|---|---|---|---|---|
| count | 81704.0 | 67330.0 | 82784 | 82784 |
| null_count | 1391.0 | 15765.0 | 311 | 311 |
| mean | 84.69931704690102 | 207767.5768602406 | 2020-05-18 07:59:06.07 | 2020-10-24 07:01:35.67 |
| std | 149.81900467090378 | 19856921.308967788 |  |  |
| min | 0.0 | 0.0 | 2019-02-15 | 2019-11-11 |
| 25% | 8.0 | 34219.0 | 2020-03-22 | 2020-08-15 |
| 50% | 25.0 | 59255.0 | 2020-05-11 | 2020-11-07 |
| 75% | 85.0 | 93454.0 | 2020-07-06 | 2020-12-10 |
| max | 2000.0 | 2974529817.0 | 2021-06-01 | 2021-12-31 |

#### Null Counts (H-2A_FY2020_AddendumB_Employment.xlsx, key columns)

| Column | Nulls | Share |
|---|---|---|
| CASE_NUMBER | 0 | 0.0% |
| JOB_ORDER_NUMBER | 0 | 0.0% |
| NAME_OF_AGRICULTURAL_BUSINESS | 4 | 0.0% |
| PLACE_OF_EMPLOYMENT_CITY | 9,790 | 11.8% |
| PLACE_OF_EMPLOYMENT_STATE | 103 | 0.1% |
| PLACE_OF_EMPLOYMENT_POSTAL_CODE | 15,765 | 19.0% |
| REQUESTED_BEGIN_DATE | 311 | 0.4% |
| REQUESTED_END_DATE | 311 | 0.4% |
| TOTAL_WORKERS | 1,391 | 1.7% |

<!-- H-2A_Addendum_B_Employ_FY2025_Q4.xlsx: 240,094 rows x 13 cols -->
#### Sample Data (H-2A_Addendum_B_Employ_FY2025_Q4.xlsx, 5 rows, key columns, transposed)

| column | row 1 | row 2 | row 3 | row 4 | row 5 |
|---|---|---|---|---|---|
| CASE_NUMBER | H-300-25220-229731 | H-300-25169-108804 | H-300-24363-574978 | H-300-25058-731289 | H-300-24261-343002 |
| JOB_ORDER_NUMBER | JO-A-300-25220-229731 | JO-A-300-25169-108804 | JO-A-300-24363-574978 | JO-A-300-25058-731289 | JO-A-300-24261-343002 |
| NAME_OF_AGRICULTURAL_BUSINESS | Bonham Properties, Inc., La Blanca | Sugar Farms | Symms Fruit Ranch | West Ag Services | Sweet Life Farms LLC |
| PLACE_OF_EMPLOYMENT_CITY | McAllen |  | Caldwell | Vernalis | Thonotosassa |
| PLACE_OF_EMPLOYMENT_STATE | TEXAS | FLORIDA | IDAHO | CALIFORNIA | FLORIDA |
| PLACE_OF_EMPLOYMENT_POSTAL_CODE | 78502 |  | 83607 | 95385 | 33592 |
| PLACE_OF_EMPLOYMENT_COUNTY |  | HENDRY | CANYON | SAN JOAQUIN | HILLSBOROUGH |
| REQUESTED_BEGIN_DATE | 2025-10-06 | 2025-08-28 | 2025-03-05 | 2025-05-01 | 2024-11-11 |
| REQUESTED_END_DATE | 2026-03-15 | 2025-12-31 | 2025-10-31 | 2025-11-30 | 2025-04-15 |
| TOTAL_WORKERS | 46 | 145 | 54 | 75 | 2 |

#### Statistics (H-2A_Addendum_B_Employ_FY2025_Q4.xlsx, metric and date columns)

| statistic | TOTAL_WORKERS | PLACE_OF_EMPLOYMENT_POSTAL_CODE | REQUESTED_BEGIN_DATE | REQUESTED_END_DATE |
|---|---|---|---|---|
| count | 231094.0 | 202263.0 | 230842 | 230841 |
| null_count | 9000.0 | 37831.0 | 9252 | 9253 |
| mean | 80.37127316157061 | 66359.22082140579 | 2025-05-06 07:18:51.11 | 2025-10-31 12:30:51.01 |
| std | 173.26875289381348 | 151154.17058537828 |  |  |
| min | 0.0 | 0.0 | 2001-03-03 | 1954-12-01 |
| 25% | 4.0 | 34786.0 | 2025-03-01 | 2025-08-31 |
| 50% | 18.0 | 61854.0 | 2025-04-16 | 2025-11-15 |
| 75% | 75.0 | 93033.0 | 2025-07-20 | 2025-12-15 |
| max | 2341.0 | 9393654.0 | 2026-07-12 | 2028-09-30 |

#### Null Counts (H-2A_Addendum_B_Employ_FY2025_Q4.xlsx, key columns)

| Column | Nulls | Share |
|---|---|---|
| CASE_NUMBER | 0 | 0.0% |
| JOB_ORDER_NUMBER | 0 | 0.0% |
| NAME_OF_AGRICULTURAL_BUSINESS | 8,925 | 3.7% |
| PLACE_OF_EMPLOYMENT_CITY | 19,800 | 8.2% |
| PLACE_OF_EMPLOYMENT_STATE | 35 | 0.0% |
| PLACE_OF_EMPLOYMENT_POSTAL_CODE | 37,831 | 15.8% |
| PLACE_OF_EMPLOYMENT_COUNTY | 33,541 | 14.0% |
| REQUESTED_BEGIN_DATE | 9,252 | 3.9% |
| REQUESTED_END_DATE | 9,253 | 3.9% |
| TOTAL_WORKERS | 9,000 | 3.7% |

Georgia `PLACE_OF_EMPLOYMENT_COUNTY` (FY2025, 140 distinct incl. non-county strings):
`COLQUITT` 909, `TATTNALL` 347, `DECATUR` 313, `APPLING` 282, `MITCHELL` 264, `COOK`
244, `BACON` 223, `LOWNDES` 216, `ECHOLS` 213, `TIFT` 143, `COFFEE` 138, `SUMTER` 136,
`CRISP` 130, `WARE` 129, `DOOLY` 128, `WAYNE` 124, … (1,694 NULL).

### Addendum B — additional housing

| File | Rows | Unique cases | GA rows | GA Σ `TOTAL_UNITS` / `TOTAL_OCCUPANCY` | GA county NULL |
|---|---|---|---|---|---|
| `H-2A_FY2020_AddendumB_Housing.xlsx` | 15,191 | 3,864 | 580 | 1,446 / 17,166 | (82 NULL nationally) |
| `H-2A_Addendum_B_Housing_FY2021.xlsx` | 19,212 | 5,291 | 859 | 2,506 / 25,019 | |
| `H-2A_Addendum_B_Housing_FY2022_Q4.xlsx` | 22,299 | 6,430 | 813 | 2,619 / 22,159 | |
| `H-2A_Addendum_B_Housing_FY2023_Q4.xlsx` | 22,716 | 7,037 | 797 | 2,382 / 21,294 | (121 NULL nationally) |
| `H-2A_Addendum_B_Housing_FY2024_Q4.xlsx` | 26,998 | 8,020 | 1,013 | 2,767 / 28,010 | |
| `H-2A_Addendum_B_Housing_FY2025_Q4.xlsx` | 29,689 | 8,914 | 1,046 | 3,440 / 29,550 | 196 |
| `H-2A_Addendum_B_Housing_FY2026_Q3.xlsx` | 24,200 | 7,468 | 875 | 3,039 / 26,375 | |

Unlike the employment addendum, **every housing file carries
`PHYSICAL_LOCATION_COUNTY`** (0.5–8.8% NULL). **FY2026 Q3 defect (found 2026-09-25 by
`h2a_worker_housing`):** in the FY2026 Q3 housing addendum the county is one value
per job order, copied onto every site row - no FY2026 job order anywhere lists two
counties (FY2020-FY2025: 16-25% of multi-ZIP job orders do), and 18% of Georgia
FY2026 rows name a county with no population in their ZIP (about 1.5% in other
years). Treat that year's addendum county as blank and place sites by ZIP. Three eras:
**Era A** (FY2020, 15 columns): `CASE_NUMBER`, `JOB_ORDER_NUMBER`, `TYPE_OF_HOUSING`,
`PHYSICAL_LOCATION_ADDRESS_1`, `_ADDRESS_2`, `_CITY`, `_STATE` (full name), `_POSTAL_CODE`,
`_COUNTY`, `ADDITIONAL_HOUSING_INFORMATION`, `TOTAL_UNITS`, `TOTAL_OCCUPANCY`,
`HOUSING_STANDARD_LOCAL` / `_STATE` / `_FEDERAL` (Y/N).
**Era B** (FY2021–FY2023, 15): renames to `PHYSICAL_LOCATION_ADDRESS1`/`ADDRESS2` and
`HOUSING_STANDARDS_LOCAL` / `_STATE` / `_FEDERAL`.
**Era C** (FY2024–FY2026 Q3, 18): drops the three `HOUSING_STANDARDS_*` flags for six
inspection-entity flags `INSP_ENTITY_LOCAL`, `INSP_ENTITY_SWA`,
`INSP_ENTITY_OTHER_STATE_AUTH`, `INSP_ENTITY_FED_AUTH`, `INSP_ENTITY_OTHER` (Y/N) and
`INSP_ENTITY_OTHER_SPECIFY` (free text, 99.7% NULL). `TYPE_OF_HOUSING` is free text in
Era A/B (2,078 distinct in FY2020) and controlled `Employer` / `Rental` in Era C
(FY2025: `Employer` 26,906, `Rental` 823, 3 stray strings).

<!-- H-2A_FY2020_AddendumB_Housing.xlsx: 15,191 rows x 15 cols -->
#### Sample Data (H-2A_FY2020_AddendumB_Housing.xlsx, 5 rows, key columns, transposed)

| column | row 1 | row 2 | row 3 | row 4 | row 5 |
|---|---|---|---|---|---|
| CASE_NUMBER | H-300-20062-365008 | H-300-20092-451366 | H-300-20087-440761 | H-300-20167-652918 | H-300-20049-329607 |
| JOB_ORDER_NUMBER | JO-A-300-20062-365008 | JO-A-300-20092-451366 | JO-A-300-20087-440761 | JO-A-300-20167-652918 | JO-A-300-20049-329607 |
| TYPE_OF_HOUSING | Frame | 4 Bedroom Trailer | HOUSE | Barracks | Block Apartment Style |
| PHYSICAL_LOCATION_CITY | Mayfield | Great Falls | ENNICE | Rocky Point | Lowell |
| PHYSICAL_LOCATION_STATE | KENTUCKY | MONTANA | NORTH CAROLINA | NORTH CAROLINA | OHIO |
| PHYSICAL_LOCATION_POSTAL_CODE | 42066 | 59405 | 28623 | 28457 | 45744 |
| PHYSICAL_LOCATION_COUNTY | GRAVES | CASCADE | ALLEGHANY | PENDER | WASHINGTON |
| TOTAL_UNITS | 1 | 1 | 1 | 1 | 1 |
| TOTAL_OCCUPANCY | 8 | 12 | 8 | 20 | 20 |
| HOUSING_STANDARD_LOCAL | Y | Y | Y | Y | Y |

#### Statistics (H-2A_FY2020_AddendumB_Housing.xlsx, metric and date columns)

| statistic | TOTAL_UNITS | TOTAL_OCCUPANCY | PHYSICAL_LOCATION_POSTAL_CODE |
|---|---|---|---|
| count | 14945.0 | 15189.0 | 14949.0 |
| null_count | 246.0 | 2.0 | 242.0 |
| mean | 3.047975911676146 | 24.95977352031075 | 1369572.9961201418 |
| std | 12.637134810124872 | 62.380841596726114 | 114127554.60426497 |
| min | 0.0 | 0.0 | 1360.0 |
| 25% | 1.0 | 6.0 | 27896.0 |
| 50% | 1.0 | 9.0 | 36567.0 |
| 75% | 1.0 | 20.0 | 71659.0 |
| max | 588.0 | 2788.0 | 9867298672.0 |

#### Null Counts (H-2A_FY2020_AddendumB_Housing.xlsx, key columns)

| Column | Nulls | Share |
|---|---|---|
| CASE_NUMBER | 0 | 0.0% |
| JOB_ORDER_NUMBER | 0 | 0.0% |
| TYPE_OF_HOUSING | 49 | 0.3% |
| PHYSICAL_LOCATION_CITY | 37 | 0.2% |
| PHYSICAL_LOCATION_STATE | 20 | 0.1% |
| PHYSICAL_LOCATION_POSTAL_CODE | 242 | 1.6% |
| PHYSICAL_LOCATION_COUNTY | 82 | 0.5% |
| TOTAL_UNITS | 246 | 1.6% |
| TOTAL_OCCUPANCY | 2 | 0.0% |
| HOUSING_STANDARD_LOCAL | 0 | 0.0% |

<!-- H-2A_Addendum_B_Housing_FY2025_Q4.xlsx: 29,689 rows x 18 cols -->
#### Sample Data (H-2A_Addendum_B_Housing_FY2025_Q4.xlsx, 5 rows, key columns, transposed)

| column | row 1 | row 2 | row 3 | row 4 | row 5 |
|---|---|---|---|---|---|
| CASE_NUMBER | H-300-25199-184813 | H-300-25149-031301 | H-300-24351-546643 | H-300-25042-684922 | H-300-24267-357090 |
| JOB_ORDER_NUMBER | JO-A-300-25199-184813 | JO-A-300-25149-031301 | JO-A-300-24351-546643 | JO-A-300-25042-684922 | JO-A-300-24267-357090 |
| TYPE_OF_HOUSING | Employer | Employer | Employer | Employer | Employer |
| PHYSICAL_LOCATION_CITY | Merrill | Yerington | Loxley | Dayton | Rocksprings |
| PHYSICAL_LOCATION_STATE | WISCONSIN | NEVADA | ALABAMA | TENNESSEE | TEXAS |
| PHYSICAL_LOCATION_POSTAL_CODE | 54452 | 89447 |  | 37321 | 78880 |
| PHYSICAL_LOCATION_COUNTY |  | LYON | BALDWIN | RHEA | EDWARDS |
| TOTAL_UNITS | 1 | 1 | 1 | 1 | 1 |
| TOTAL_OCCUPANCY | 7 | 3 | 10 | 12 | 2 |
| INSP_ENTITY_LOCAL | Y | Y | Y | Y | Y |
| INSP_ENTITY_SWA | Y | Y | Y | Y | Y |

#### Statistics (H-2A_Addendum_B_Housing_FY2025_Q4.xlsx, metric and date columns)

| statistic | TOTAL_UNITS | TOTAL_OCCUPANCY | PHYSICAL_LOCATION_POSTAL_CODE |
|---|---|---|---|
| count | 29686.0 | 29686.0 | 29179.0 |
| null_count | 3.0 | 3.0 | 510.0 |
| mean | 2.8848278649868626 | 22.384625749511553 | 54360.289489016075 |
| std | 8.137576573121894 | 56.08500380479137 | 30608.366870282705 |
| min | 0.0 | 0.0 | 0.0 |
| 25% | 1.0 | 4.0 | 30421.0 |
| 50% | 1.0 | 8.0 | 49459.0 |
| 75% | 1.0 | 18.0 | 79022.0 |
| max | 208.0 | 1059.0 | 989001.0 |

#### Null Counts (H-2A_Addendum_B_Housing_FY2025_Q4.xlsx, key columns)

| Column | Nulls | Share |
|---|---|---|
| CASE_NUMBER | 0 | 0.0% |
| JOB_ORDER_NUMBER | 0 | 0.0% |
| TYPE_OF_HOUSING | 1,957 | 6.6% |
| PHYSICAL_LOCATION_CITY | 55 | 0.2% |
| PHYSICAL_LOCATION_STATE | 7 | 0.0% |
| PHYSICAL_LOCATION_POSTAL_CODE | 510 | 1.7% |
| PHYSICAL_LOCATION_COUNTY | 2,626 | 8.8% |
| TOTAL_UNITS | 3 | 0.0% |
| TOTAL_OCCUPANCY | 3 | 0.0% |
| INSP_ENTITY_LOCAL | 0 | 0.0% |
| INSP_ENTITY_SWA | 0 | 0.0% |

Georgia `PHYSICAL_LOCATION_COUNTY` (FY2025, 72 distinct): `DECATUR` 72, `TOOMBS` 61,
`COFFEE` 59, `COLQUITT` 56, `COOK` 48, `PEACH` 41, `WARE` 39, `BACON` 34, `SUMTER` 31,
`TATTNALL` 30, `TIFT` 30, `LOWNDES` 29, `CLINCH` 28, `APPLING` 24, … (196 NULL).

### Record-layout and selected-statistics PDFs

All 28 PDFs are text-extractable (`pdftotext -layout`; 1–9 pages each, no scans).
Record layouts list every field with its form item and valid values; the FY2020 main
layout names 140 field tokens, FY2021–FY2023 141, FY2024 157, FY2025–FY2026 159,
matching the workbook column counts within the layout's own formatting (a few multi-line
names). The selected-statistics PDFs are one-page dashboards: applications received
and processed by quarter (certified / denied / withdrawn), positions requested and
certified by quarter, "processed timely" share, top-10 states of employment, top-10
occupations (SOC) and top-10 employers by positions certified, "Data as of
September 30, YYYY" (June 30, 2026 for FY2026 Q3). They are the audit source for the
Georgia totals above and are otherwise not ETL inputs.

<!-- geocode:begin -->
## Census Geocoder worksite addresses (`census_geocoder_worksites.csv`)

Added 2026-09-24. **Not a DOL file**: the Census Bureau Geocoder's answer for every
distinct Georgia first-worksite address in the disclosure workbooks above, written by
`uv run python -m src.etl.immigration.dol_oflc.geocode_worksites h2a_certifications` (batch
endpoint `https://geocoding.geo.census.gov/geocoder/geographies/addressbatch`, benchmark
`Public_AR_Current`, vintage `Census2020_Current`). Only the street, city, state (`GA`)
and 5-digit ZIP were sent - no case number, employer or person field; the request id is
a hash of the address. A rerun sends only addresses not yet in the file and never
re-asks or changes an existing row.

- Rows: **1,940** (0.4 MB), one per distinct address key `STREET|CITY|ZIP5`
  (upper-cased, delimiters removed, whitespace collapsed); 1,802 geocoded on
  2026-09-24, 136 on 2026-09-26, 2 on 2026-09-27.
  Since 2026-09-26 the street in the key, and in the request, is
  `_oflc_shared.geocoder_street`: a line DOL wrote with a name, a unit block, a list
  marker or a run-in number before the house number (`HOME OFFICE: 123 MAIN ST`,
  `SUITE 200 1105 LAKEWOOD PARKWAY`, `#400 1725 WINDWARD CONCOURSE`,
  `1001WINDWARD CONCOURSE`) is sent from its house number on; every other line is sent
  as written. The earlier spellings' rows stay in the file, unused (217 rows).
- Match results: Match/Exact 718, Match/Non_Exact 517, No_Match 699, Tie 6.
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

- **Georgia rows are identified by `WORKSITE_STATE = 'GA'`** on the main file (the
  first worksite; DOL's own state-of-employment statistic uses it). `HOUSING_STATE`
  differs on a handful of rows (872 vs 867 in FY2025). The Addendum B files spell the
  state out (`GEORGIA`), so a Georgia filter must accept both forms.
- **State** grain: `WORKSITE_STATE` (2-letter). **County** grain: `WORKSITE_COUNTY` —
  an uppercase county **name** with no FIPS, no state qualifier and, in FY2026 Q3, a
  ` COUNTY` suffix; `HOUSING_COUNTY` likewise. Map to `county_fips` through
  `src/utils/crosswalks.add_county_fips()` (`normalize_county_name_expr` already strips
  a trailing ` county`). `WORKSITE_POSTAL_CODE` and `WORKSITE_CITY` are never null and
  are the fallback for the FY2025 last-quarter rows whose county is NULL.
- Multi-worksite applications (`ADDENDUM_B_WORKSITE_ATTACHED = 'Y'`, ~50% of rows;
  `TOTAL_WORKSITE_RECORDS` gives the count) list further places of employment in the
  employment addendum; an application is placed **once**, at its first worksite, so
  county rows never double-count — the addendum can only say that an application also
  operates elsewhere.
- No aggregate/summary rows exist in any file; every row is one application or one
  addendum site.

## Year representation

- Federal fiscal year, from the filename token (`FY2020` … `FY2026_Q3`), defined on
  `DECISION_DATE` (verified per file above). No calendar-year or month grain is
  intended for this topic: the domain rule for work-visa topics is fiscal `year`, no
  `month`, and the contract must say `year` is a federal fiscal year.
- FY2026 Q3 = decisions dated 2025-10-01 → 2026-06-30 (first decision in the file is
  2025-10-31; none in October 2025). It is a partial year and will be superseded.
- `EMPLOYMENT_BEGIN_DATE` / `END_DATE` routinely fall in the following fiscal year (a
  certification issued in September 2025 for work starting in 2026); the platform's
  year is the decision year, which is what DOL tabulates.

## ETL Considerations

1. **One file per fiscal year; never stack quarters.** Only the Q4/annual file of a
   finished year is in bronze (cumulative rule). When DOL posts FY2026 Q4, the Q3
   files must be retired deliberately (the downloader warns about superseded files
   and never deletes) and the transform must read one file per year. A case number is
   unique within a file (except 4 duplicates in FY2020 and 2 in FY2021 — inspect and
   keep one, logging the drop on the manifest) but the same case can recur in a later
   year's file if re-determined; the fiscal year of each determination is what is
   published, so no cross-year dedup.
2. **Positions certified**: `num_positions_certified = Σ TOTAL_WORKERS_H2A_CERTIFIED`
   over Georgia rows (`WORKSITE_STATE = 'GA'`), all statuses (NULL → 0). Matches DOL's
   PDFs to the unit in every year. `num_positions_requested = Σ TOTAL_WORKERS_H2A_REQUESTED`;
   `num_applications` = rows; `num_applications_certified` = rows whose status contains
   `Certification` (full or partial, expired or not). A `share_certified` ratio =
   certified / requested (`metric_component` numerator/denominator).
3. **Case-status normalisation**: strip whitespace (2 FY2025 rows have a trailing
   space); strip the `Determination Issued - ` prefix; fold `(Expired)` into the base
   status (an expired certification was still certified) or keep it as a flag —
   recommended categorical `case_status` ∈ {`certified`, `partially_certified`,
   `withdrawn`, `denied`}; the manifest must enumerate all 7 raw values.
4. **County names**: uppercase, no suffix through FY2025; FY2026 Q3 appends ` COUNTY`.
   FY2020 housing county has 18 Georgia NULLs. **FY2025: every row decided
   2025-07-08 → 2025-09-30 (2,069 nationally, 132 in Georgia) has NULL `WORKSITE_COUNTY`
   and `HOUSING_COUNTY`** while ZIP and city are populated — recover the county from
   `WORKSITE_POSTAL_CODE` (a ZIP→county crosswalk is needed; not in the repo today) or
   from city, and log the recovery count. Unmatched names must fail loudly through
   `add_county_fips` (no silent NULLing of a Georgia county).
5. **`EMPLOYER_COUNTRY = 'GEORGIA'` is the country Georgia** (15 employers in FY2025).
   Never derive geography from `EMPLOYER_*`, `EMPLOYER_POC_*` or `ATTORNEY_AGENT_*`
   addresses; only the `WORKSITE_*` (and for family 2, `HOUSING_*`) fields place a row.
6. **Column renames across eras** (map to one gold name): `HOURLY_WORK_SCHEDULE_START/END`
   (FY2020) = `HOURLY_SCHEDULE_BEGIN/END`; `ADDITIONAL_JOB_REQUIREMENTS` (FY2020,
   FY2022+) = `SPECIAL_REQUIREMENTS` (FY2021); `TOTAL_WORKSITE_RECORDS` (FY2020,
   FY2024+) = `TOTAL_WORKSITES_RECORDS` (FY2021–FY2023); `MEALS_CHARGED` / `MEALS_CHARGE`;
   `ATTORNEY_AGENT_EMAIL` / `ATTORNEY_AGENT_EMAIL_ADDRESS`;
   `JOINT_EMPLOYER_APPENDIX_A_ATTACHED` / `JNT_EMPLOYER_APPEND_A_ATTACHED`;
   `790A_ADDENDUM_A_ATTACHED` / `790A_addendum_a_attached` (case differs — match
   case-insensitively). `TYPE_OF_EMPLOYER_APPLICATION` before FY2024 embeds the
   association status that FY2024+ puts in `AG_ASSN_OR_AGENCY_STATUS`; derive one
   `employer_type` from both. Use `detect_era_by_columns` and guard every expected
   column explicitly.
7. **Dates**: `RECEIVED_DATE` is a datetime; `DECISION_DATE` is a date except in FY2020
   (datetime with time — cast to date). `EMPLOYMENT_*` dates are NULL on non-certified
   rows in H-2B but populated here.
8. **Reader quirk**: `ADDITIONAL_JOB_REQUIREMENTS` holds `#NAME?` Excel error cells in
   FY2020 and FY2022. `pl.read_excel` (fastexcel/calamine) raises
   `CalamineCellError` unless the column is forced to string
   (`read_options={"dtypes": {"ADDITIONAL_JOB_REQUIREMENTS": "string"}}`); the repo's
   `read_bronze_file` (pandas + openpyxl) reads them as the string `#NAME?` but is slow
   on the 74–77 MB files (FY2023, FY2025, FY2026 Q3 — their size is Excel styling, not
   rows). Postal codes are integer-typed in some files (FY2021 worksite ZIP) and string
   in others; cast to string and zero-pad to 5 (Georgia ZIPs start with 3, so no
   Georgia value loses a leading zero).
9. **SOC codes** carry a `.00` suffix (`45-2092.00`); normalise to the 7-character
   `45-2092`. Titles for the same code vary by punctuation — take the title from a SOC
   lookup, not the file. A `soc_occupation` categorical (top 5 + `other`) is the
   natural breakdown for Data Explorer.
10. **Wages**: `WAGE_OFFER` is hourly for `PER = 'Hour'` (95%) and monthly for `Month`
    (range livestock). An average wage metric must filter `PER = 'Hour'` and weight by
    certified workers; piece-rate fields are free text.
11. **Addendum B files** are optional inputs: they are not additive (`TOTAL_WORKERS` is
    the application total repeated), their state is spelled out, county is absent
    (employment, except FY2025) or partly NULL (housing), and ZIP is 16–18% NULL. Use
    them, if at all, for a `has_additional_worksites` flag or a future housing topic.
12. **PII and free text stay in bronze**: employer, point-of-contact, attorney, agent
    and preparer names, emails, phones, addresses and FEINs; job duties/requirements;
    deductions text. None of it reaches gold (names/labels are forbidden fact columns).
13. **Disclosure control**: rows are applications, not people — the domain's
    person-level suppression does not apply. Add `h2a_certifications` to
    `IMMIGRATION_DOMAIN_CONFIG["disclosure_control"]["exempt_topics"]` with the reason
    "DOL certified positions; rows are job orders". Small county counts are publishable
    (a certification is a public federal determination naming the employer).
14. **Georgia scale**: 417–867 applications a year, 27,614–43,436 certified positions;
    110 of 159 counties appear in FY2025. A complete county × year grid with zeros is
    the right county shape.
15. **FY2026 Q3 partial year**: decisions from 2025-10-31 (the file has no October
    decisions; the 2025-10-01 → 11-12 federal shutdown likely paused determinations).
    Publish it only with the contract's partial-year limitation, or wait for Q4.
16. **Selected statistics are audit inputs only** (PDFs); the transform does not read
    them, but the data review should re-run the Georgia total against the PDF for every
    year, as done above.

## Gold Schema Classification

Family 1 only (`h2a_certifications`). Grain: `year` (federal FY) × geography
(`county_fips`; state rows NULL) × `case_status` (optionally × `soc_occupation`), with
`all` totals.

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| (filename `FY####`) | fact_key | `year` | Federal fiscal year from the filename; equals the FY of `DECISION_DATE` |
| `WORKSITE_STATE` | fact_key (filter) | — | Rows kept where `= 'GA'`; not stored (state rows have NULL `county_fips`) |
| `WORKSITE_COUNTY` (+ `WORKSITE_POSTAL_CODE`, `WORKSITE_CITY` as fallback) | fact_key | `county_fips` | Name → FIPS via `add_county_fips`; strip ` COUNTY`; ZIP fallback for FY2025 Q4 NULLs |
| `CASE_STATUS` | fact_categorical | `case_status` | `certified` / `partially_certified` / `withdrawn` / `denied` (+ `all`); `(Expired)` folded in |
| `SOC_CODE` | fact_categorical | `soc_occupation` | Top-N SOC codes + `other` (+ `all`); title from a lookup |
| `H2A_LABOR_CONTRACTOR` | fact_categorical (candidate) | `labor_contractor` | `yes` / `no` (+ `all`); within the categorical budget |
| `TOTAL_WORKERS_H2A_CERTIFIED` | fact_metric | `num_positions_certified` | **key metric**, `unit: count`; NULL → 0 |
| `TOTAL_WORKERS_H2A_REQUESTED` | fact_metric | `num_positions_requested` | `unit: count`; certified / requested is the share certified |
| (derived) | not_in_gold | — | `share_certified` is not published: under §4c its components would belong to a count key metric; it is the ratio of two published columns |
| `TOTAL_WORKERS_NEEDED` | fact_metric | `num_workers_needed` | US + H-2A full-time workers needed (Form ETA-790A item A.2a), `unit: count`; served from contract 1.1.0 (2026-09-25); blank on the 18 FY2020 older-form Georgia applications, so a cell holding one is NULL |
| `CASE_NUMBER` | fact_metric (count) | `num_applications` | Count of rows; the id itself is not_in_gold |
| `WAGE_OFFER`, `PER` | not_in_gold here | — | A separate measure family (§2a): served by `h2a_wage_offers` as `avg_hourly_wage_offer` (projected by this topic's reader for that sibling; never aggregated here) |
| `DECISION_DATE` | not_in_gold | — | Defines the fiscal year; no month grain for work-visa topics |
| `RECEIVED_DATE`, `REQUESTED_*_DATE`, `EMPLOYMENT_*_DATE` | not_in_gold | — | Could yield an average processing time later (same-event statistic) |
| `HOUSING_*`, `TYPE_OF_HOUSING`, `TOTAL_UNITS`, `TOTAL_OCCUPANCY`, `HOUSING_COMPLIANCE_*`, `MEALS_*`, `ADDENDUM_B_HOUSING_ATTACHED`, `TOTAL_HOUSING_RECORDS` | not_in_gold here (family 2) | — | Worker-housing capacity: the `h2a_worker_housing` topic |
| `EMPLOYER_NAME`, `TRADE_NAME_DBA`, `PREV_TRADE_NAME_DBA_*`, `EMPLOYER_ADDRESS_*`, `EMPLOYER_CITY/STATE/POSTAL_CODE/COUNTRY/PROVINCE/PHONE*`, `EMPLOYER_FEIN`, `NAICS_CODE` | not_in_gold | — | Employer identity/address (not a worksite); `NAICS_CODE` could become a categorical later |
| `EMPLOYER_POC_*`, `ATTORNEY_AGENT_*`, `LAWFIRM_*`, `STATE_OF_HIGHEST_COURT`, `NAME_OF_HIGHEST_STATE_COURT`, `PREPARER_*`, `TYPE_OF_REPRESENTATION` | not_in_gold | — | Personal/contact data and representation |
| `JOB_ORDER_NUMBER`, `JOB_TITLE`, `SOC_TITLE` | not_in_gold | — | Ids and labels |
| `TYPE_OF_EMPLOYER_APPLICATION`, `AG_ASSN_OR_AGENCY_STATUS`, `NATURE_OF_TEMPORARY_NEED`, `EMERGENCY_FILING`, attachment flags (`*_ATTACHED`, `HOUSING_TRANSPORTATION`, `USING_AGENT_RECRUITER`) | not_in_gold | — | Application form attributes; deferred, not lost (bronze kept) |
| Hours (`ANTICIPATED_NUMBER_OF_HOURS`, day columns, `HOURLY_SCHEDULE_*`), `ON_CALL_REQUIREMENT`, `FREQUENCY_OF_PAY`, `OTHER_FREQUENCY_OF_PAY`, `DEDUCTIONS_FROM_PAY`, `MIN_STANDARDS`, `PIECE_RATE_*`, `OVERTIME_PAY` | not_in_gold | — | Job terms; free text or low value at county grain |
| `EDUCATION_LEVEL`, `WORK_EXPERIENCE_MONTHS`, `TRAINING_MONTHS`, requirement flags (`CERTIFICATION_REQUIREMENTS` … `REPETITIVE_MOVEMENTS`), `SUPERVISE_*`, `ADDITIONAL_JOB_REQUIREMENTS` / `SPECIAL_REQUIREMENTS`, `LIFTING_AMOUNT` | not_in_gold | — | Job requirements |
| `WORKSITE_ADDRESS`, `ADDENDUM_B_WORKSITE_ATTACHED`, `TOTAL_WORKSITE_RECORDS`, `TOTAL_ADDENDUM_A_RECORDS`, `ADDENDUM_C_ATTACHED`, `PHONE*_TO_APPLY`, `EMAIL_TO_APPLY`, `WEBSITE_TO_APPLY` | not_in_gold | — | Street address, addendum bookkeeping, application contacts |
| Addendum B employment file (all columns) | not_in_gold | — | Non-additive worksite list; at most a `has_additional_worksites` flag |
| Addendum B housing file (all columns) | not_in_gold here (family 2) | — | Read by `h2a_worker_housing` |
| Record-layout and selected-statistics PDFs | not_in_gold | — | Documentation and audit references |

# financial_efficiency_star_rating — Bronze Data Structure

## Overview

This bronze directory **consolidates two formerly separate GOSA FESR download
families** into one multi-level topic:

- **District family** (`..._fesr_district_{YYYY}`): 10 files, 2016-2025, one row
  per district (180 traditional Georgia school systems, codes 601-793). Detail
  level **district** in gold (`school_code` NULL).
- **School family** (`..._fesr_school_{YYYY}`): 9 files, 2017-2025, one row per
  school. Detail level **school** in gold (both geography keys populated).

The two families are distinct GOSA downloads with overlapping metric vocabulary
(per-pupil expenditure inputs, CCRPI Single Score, FESR star rating). They are
kept distinguishable on disk by the `_fesr_district_` / `_fesr_school_` infix in
each filename; the merged transform routes each file to its family handler by
that infix (mirrors the `direct_certification` consolidation template).

- Topic: financial_efficiency_star_rating
- Source: gosa (publisher now the Governor's Office of Education and Workforce
  Strategy, GOEWS, formerly GOSA)
- Files: 19 total (10 district 2016-2025 + 9 school 2017-2025); fiscal years
  covered FY2014-FY2025 (district) and FY2017-FY2025 (school)
- Unreadable files: none
- File formats: `.xlsx` for district 2016-2018, school 2017-2018 and both
  FY2025 files; `.xls` (BIFF) for every 2019-2024 file. `read_bronze_file`
  detects the format from magic bytes and reads all cells as strings either way.
- Year representation: year is embedded in each filename (`..._{YYYY}.xlsx|xls`)
  and as 2- or 4-digit suffixes on per-fiscal-year metric columns. The
  rolling-window files (district 2016-2019/2024/2025; school 2019/2024/2025)
  carry multiple fiscal years per file. Year-suffixed column names make every
  file its own column-detected era, cross-checked against the filename year.
- Filename-to-data year offset: filename year = the publication's newest
  (report) fiscal year (FY2025 = school year 2024-25); back-window blocks carry
  earlier fiscal years, keyed in gold by their own suffix year.
- Detail levels: **district** (district family) and **school** (school family);
  no state rows in either family. In gold these unite into one fact table where
  detail is implicit in the geography-key NULL pattern (school ⟺ `school_code IS
  NOT NULL`; district ⟺ `school_code IS NULL`).
- Percentage scale: no percentage metrics. `PPE_PCTL`/`PPE_pctl` (district) is a
  1-100 integer percentile; `FESR` is a 1.0-5.0 (district) / 0.5-5.0 (school)
  star rating in 0.5 increments. The school family's `enroll_pct`/`weight`/
  `Sch_Weight` columns are already 0-1 decimal proportions (kept as-is, no
  division).
- Checksums generated: 2026-10-24

## Source Provenance

- **Source URL**: https://goews.georgia.gov/dashboards-data-report-card/downloadable-data
  (GOEWS, formerly GOSA, Downloadable Data page; `gosa.georgia.gov` redirects
  there). Files are served from `https://download.gosa.ga.gov/<year>/<file>`.
- **2016-2024 files** (17 files): retrieved unknown — predates provenance
  tracking; method manual download (assumed; not recorded at acquisition time).
  On 2026-10-24 the held 2024 district and school files were compared with the
  currently published FY24 files and match (no revisions).
- **FY2025 files** (2 files, added 2026-10-24):
  - `financial_efficiency_star_rating_fesr_district_2025.xlsx` from
    https://download.gosa.ga.gov/2025/District_FESR_FY25_for_Display.xlsx
  - `financial_efficiency_star_rating_fesr_school_2025.xlsx` from
    https://download.gosa.ga.gov/2025/School_FESR_FY25_for_Display.xlsx
  - **Retrieved**: 2026-10-24
  - **Method**: scripted fetch (curl) of the publisher's download links, read
    from the download page that day; renamed to this dir's naming pattern.

## File Checksums

Generated: 2026-10-24 (all 17 pre-existing files unchanged since 2026-05-22;
the two FY2025 files are new)

### District family

| File | SHA-256 |
|------|---------|
| financial_efficiency_star_rating_fesr_district_2016.xlsx | 11f287b494b7072f2ca6e28b8bf9b46180a56eeb7b4a40db7978698277e9b164 |
| financial_efficiency_star_rating_fesr_district_2017.xlsx | 82c47d65795dd1cefef6a9f00506a67ac4d6f529a84ea512bf41114414dfc348 |
| financial_efficiency_star_rating_fesr_district_2018.xlsx | 4da56b813e4e659c13c666c0a7523a9d8441762882a38db2be7d18a22b507264 |
| financial_efficiency_star_rating_fesr_district_2019.xls | 94776db22fc1331c13cd043a7033eeba33b7f63c57301322f931ae25acd7317a |
| financial_efficiency_star_rating_fesr_district_2020.xls | 2d9de15de2178a86baecdba06a663f7c9f903fb987fde8542fbfe2a0e0d838b8 |
| financial_efficiency_star_rating_fesr_district_2021.xls | 04038181bbd69272ad75b7f69c259fd7e7ad9a3ceb414522d927f6e4141e2925 |
| financial_efficiency_star_rating_fesr_district_2022.xls | 44a21d94f1da7fe509d91f7a4e4984ae3b894b1c0fb276ec9334666c274fd441 |
| financial_efficiency_star_rating_fesr_district_2023.xls | 95c1960226dbe6bd5f5a81419093d7055d4264cb00864075bd12b8b184a62a44 |
| financial_efficiency_star_rating_fesr_district_2024.xls | 4df41355f1eab15476b5d4704863c3a9c3b2b6afad44f1df40783a1842a11d3e |
| financial_efficiency_star_rating_fesr_district_2025.xlsx | 591ca875822e7d890aa7e4094332afd6db7781ffd0f69763ec7959684725f60b |

### School family

| File | SHA-256 |
|------|---------|
| financial_efficiency_star_rating_fesr_school_2017.xlsx | 624d9b42123d4460b71e805614aa46a582128fa5a007c2cab42126a8e17dfdf5 |
| financial_efficiency_star_rating_fesr_school_2018.xlsx | b05edf2346465e75aba2459d8f73a8ec66240855a1af054cdd8e25da7eefa71c |
| financial_efficiency_star_rating_fesr_school_2019.xls | 24d09a44beeb7e3fcdb2a64bf23864b4b5dbf25aeb0fd46bff069843a77d1ef4 |
| financial_efficiency_star_rating_fesr_school_2020.xls | c816eabbadb6c657296d29e707defe3a91722a9832878954492164473b34fdd2 |
| financial_efficiency_star_rating_fesr_school_2021.xls | 3adc5e2a219cf6da41b672cded1240af2b11c13452bf78a0c93e29b4bd33cfb0 |
| financial_efficiency_star_rating_fesr_school_2022.xls | d315f1dfca92a3786eb25ed6ade2905a260aaff4c9704f22a568b37aee6aaf27 |
| financial_efficiency_star_rating_fesr_school_2023.xls | 21f76f6911f777b8c361f55cd981418cf5a52aad7120932a8c668627aa459018 |
| financial_efficiency_star_rating_fesr_school_2024.xls | 708ac6760d19e46170b40c49f94abbdd86f3927277bdc0951825d320f6fd118b |
| financial_efficiency_star_rating_fesr_school_2025.xlsx | fbb951b60b350cba95a0d343d2ef38953dd78097ac107f4418dddb018a307557 |

## Excel Sheet Structure

The shared `read_bronze_file` reader takes the first sheet of each workbook,
which is the data sheet in every file of both families (verified); legend sheets
(`Key` / `Variable Key` / `Notes & Variable Key`) are never read. Sheet names
vary year-over-year (`Data`, `2019 FESR`, `{YYYY} PPE`, `Sheet1`).

| File(s) | Sheets | Notes |
|---------|--------|-------|
| district 2025 | `2025 District PPE` (Data, 180 rows x 33 cols), `2025 District Variable Key` (Metadata) | Header in row 1; the key sheet's row 2 gives a plain-language label per column (e.g. `District_Excluded_Amt_25` = "FY25 District Excluded Expenditures", `PPE_Avg` = "Three-Year (FY23, FY24, and FY25) District Per-Pupil Expenditure Average"). The key omits `PPE_pctl`, which the data sheet carries. |
| school 2025 | `2025 School FESR PPE` (Data, 2,276 rows x 80 cols), `2025 School Variable Key` (Metadata) | Header in row 1; key labels confirm `Sch_With_CC_{yy}` = included school expenditures + allocated central, CCA and alternative-program costs (the gold `total_expenditures`), and `Sch_Weight_{yy}` = "School as Proportion of FY{yy} District Enrollment". The key omits `note`. |

Both FY2025 workbooks keep the data sheet first, so no reader change is needed.

## Eras

Detected by column signature, never by filename year (the filename year is
cross-checked against the detected era).

### District family (6 structural patterns)

- Pattern A (3-year window, no federal breakdown): 2016
- Pattern B (3-year window, federal/state-local breakdown, 4-digit suffix): 2017, 2018
- Pattern C (3-year window, 2-digit suffix, `School_Amt_*`/`k12_enrollment_*`): 2019
- Pattern D (single-year PPE only, no rating — program pause): 2020, 2021, 2022, 2023
- Pattern E (3-year window revived, non-contiguous FY19/FY23/FY24, `system_id`): 2024
- **Pattern F (new 2026-10-24; contiguous FY23/FY24/FY25 window,
  `District_`-prefixed names, adds a district excluded-expenditure column):
  2025** — detailed below.

### School family (9 eras, one per file)

- era_2017 / era_2018: PascalCase ids, `Included_School_Amt_{yy}`, string FESR
  with sentinels `.` and `Non-Compliant[ in 20YY]`.
- era_2019: FY17+FY18+FY19 blocks, lowercase ids, `amount_{yy}`/`school_ppe_{yy}`,
  `singlescore_{yy}` scores, numeric FESR, `note` non-compliance column.
- era_2020 / era_2021: single fiscal year, mostly unsuffixed amounts + `_{yy}`
  PPE; 2021 stores literal `Non-Compliant` in PPE columns for one school.
- era_2022: snake_case rename with bronze typos preserved (`included_school_amnt_22`).
- era_2023: hybrid naming; `schoolid2` (zero-padded) is canonical.
- era_2024: FY19+FY23+FY24 blocks, `weight_{yy}` shares, numeric FESR.
- **era_2025 (new 2026-10-24)**: FY23+FY24+FY25 blocks (contiguous window),
  every 2024 column renamed to `Sch_`/`District_` CamelCase, numeric FESR,
  `note` column — detailed below.

### District Pattern F: 2025 (`..._fesr_district_2025.xlsx`)

180 rows x 33 columns, one row per traditional system (same 180 codes
601-793 as every other district file; `system_id` is a bare 3-digit integer
string). Three fiscal-year blocks (FY23, FY24, FY25) of nine columns each,
then the rating block. Every cell is populated (0 NULLs in all 33 columns);
no non-numeric value in any numeric column.

**Column diff vs Pattern E (2024), per fiscal-year block `{yy}`:**

| Pattern E (2024) | Pattern F (2025) | Gold column |
|------------------|------------------|-------------|
| `system_id` | `system_id` (unchanged) | `district_code` (zfill 3) |
| `SystemName` | `SystemName` (unchanged) | dimension attribute |
| `School_Amt_{yy}` | `District_Amt_{yy}` | `total_expenditures` |
| `Federal_Amt_{yy}` | `District_Federal_Amt_{yy}` | `federal_expenditures` |
| `State_Local_Amt_{yy}` | `District_State_Local_Amt_{yy}` | `state_local_expenditures` |
| — | **`District_Excluded_Amt_{yy}` (new)** | not mapped (see ETL considerations) |
| `k12_enrollment_{yy}` | `District_K12_Enrollment_{yy}` | `fte_enrollment` |
| `PPE_{yy}` | `District_PPE_{yy}` | `per_pupil_expenditure` |
| `Federal_PPE_{yy}` | `District_Federal_PPE_{yy}` | `federal_per_pupil_expenditure` |
| `State_Local_PPE_{yy}` | `District_State_Local_PPE_{yy}` | `state_local_per_pupil_expenditure` |
| `SingleScore_{yyyy}` (4-digit) | `District_SingleScore_{yy}` (2-digit) | `ccrpi_single_score` (dropped by both derived topics) |
| `PPE_Avg`, `SS_Avg`, `PPE_pctl`, `FESR` | unchanged | rolling metrics + `fesr_star_rating` |

The window changes from FY19/FY23/FY24 (2024) to the contiguous FY23/FY24/FY25.

**Per-column statistics** (all 180 non-null):

| Column | Min | Median | Max |
|--------|-----|--------|-----|
| District_Amt_25 | 4,688,538.08 | 45,829,583.78 | 2,475,484,584.83 |
| District_Federal_Amt_25 | 445,967.00 | 2,995,238.95 | 165,321,929.44 |
| District_State_Local_Amt_25 | 4,061,804.83 | 42,359,419.33 | 2,337,199,202.10 |
| District_Excluded_Amt_25 | 1,533,874.32 | 138,007,149.58 | 5,394,344,828.52 |
| District_K12_Enrollment_25 | 170 | 3,344 | 180,677 |
| District_PPE_25 | 9,953.47 | 14,051.57 | 35,121.83 |
| District_Federal_PPE_25 | 242.39 | 1,024.97 | 7,287.13 |
| District_State_Local_PPE_25 | 9,405.18 | 13,130.49 | 27,834.70 |
| District_SingleScore_25 | 57.40 | 72.25 | 94.40 |
| District_PPE_24 / _23 | 9,423.80 / 9,128.17 | 13,498.95 / 12,602.58 | 31,261.13 / 29,383.41 |
| District_SingleScore_24 / _23 | 46.80 / 48.00 | 73.95 / 70.65 | 95.30 / 91.70 |
| PPE_Avg | 9,501.81 | 13,374.97 | 31,922.12 |
| SS_Avg | 52.20 | 71.65 | 93.10 |
| PPE_pctl | 1 | 50.5 | 100 |
| FESR | 1.0 | 3.0 | 5.0 |

Sample (3 rows, first columns): Berrien County 610 (`District_Amt_23`
32,449,121.85, `District_K12_Enrollment_23` 2,935, `District_PPE_23`
11,055.92); Clayton County 631 (681,166,106.11 / 50,845 / 13,396.91); Talbot
County 730 (8,068,347.30 / 386 / 20,902.46).

**Categorical / rating values.** `FESR` is numeric in every row (no
`Non-Compliant` sentinel this year): 1.0 (4), 1.5 (19), 2.0 (26), 2.5 (27),
3.0 (39), 3.5 (29), 4.0 (21), 4.5 (14), 5.0 (1); all half-steps. `PPE_pctl`
takes 100 distinct integers 1-100 and is monotone in `PPE_Avg` (0
inversions). No suppression markers.

**Verified identities and republication check (2026-10-24):**

- `District_Federal_Amt + District_State_Local_Amt = District_Amt` (max gap
  $0.0000002) in all three blocks; `District_PPE = District_Amt /
  District_K12_Enrollment` within $0.007; federal + state-local PPE = PPE
  within $0.011.
- `PPE_Avg` = mean of the three PPEs (max gap $0.004); `SS_Avg` = mean of the
  three single scores (max gap 0.033, the source's one-decimal rounding).
- **The FY23 and FY24 blocks republish the held values exactly**: every
  FY24 column equals the 2024 file's FY24 column (max |diff| $0.000001 float
  noise, 0 NULL mismatches), every FY23 column equals both the 2023 file and
  the 2024 file's FY23 block. `District_Amt_{yy}` is therefore the same
  quantity as the earlier `School_Amt_{yy}`/`amount_23`.
- No negative values; FY25 federal PPE is lower than FY24 in most districts
  (median $1,025 vs $1,627), consistent with the end of pandemic relief funds.

### School era_2025: 2025 (`..._fesr_school_2025.xlsx`)

2,276 rows x 80 columns, one row per school; (`system_id`, `school_id`)
unique. 232 district codes (2,224 rows under 3-digit systems, 52 under 7-digit
charter systems such as `7820108`); `school_id` is a bare 3- or 4-digit
integer string (zfill 4 needed, as in every era). `sys_sch` is the string
concatenation `system_id || school_id` without padding (`601103`,
`7820108108`) — not used.

**Column diff vs era_2024, per fiscal-year block `{yy}` (FY23, FY24, FY25):**

| era_2024 | era_2025 | Gold column |
|----------|----------|-------------|
| `systemid` / `systemname` | `system_id` / `SystemName` | `district_code` / dimension attribute |
| `schoolid` / `schoolname` | `school_id` / `SchName` | `school_code` / dimension attribute |
| `amount_{yy}` | `Sch_Amt_{yy}` | `included_expenditures` |
| `Federal_Amt_{yy}` | `Sch_Federal_Amt_{yy}` | `included_federal_expenditures` |
| `State_Local_Amt_{yy}` | `Sch_State_Local_Amt_{yy}` | `included_state_local_expenditures` |
| `excluded_{yy}` | `Sch_Excluded_{yy}` | `excluded_expenditures` |
| `dist_enroll_{yy}` | `District_Enroll_{yy}` | not mapped (as before) |
| `weight_{yy}` | `Sch_Weight_{yy}` | `pct_of_district_enrollment` |
| `centralcost_{yy}`, `central_fed_amt_{yy}`, `central_state_amt_{yy}` | `Sch_Central_Amt_{yy}`, `Sch_Central_Fed_Amt_{yy}`, `Sch_Central_State_Amt_{yy}` | not mapped (as before) |
| `Charter_Dist_Allocation_{yy}` (+ `_Fed_` / `_State_`) | unchanged | not mapped (as before) |
| `total_weighted_cc_{yy}` (+ `_fed` / `_state`) | `Sch_Total_Weighted_CC_{yy}`, `Sch_Total_Weighted_Fed_CC_{yy}`, `Sch_Total_Weighted_State_CC_{yy}` | not mapped (as before) |
| `school_with_cc_{yy}` | `Sch_With_CC_{yy}` | `total_expenditures` |
| `school_with_cc_fed_{yy}` | `Sch_With_Fed_CC_{yy}` | `total_federal_expenditures` |
| `school_with_cc_state_{yy}` | `Sch_With_State_CC_{yy}` | `total_state_local_expenditures` |
| `k12_enrollment_{yy}` | `Sch_K12_Enrollment_{yy}` | `fte_enrollment` |
| `school_ppe_{yy}` | `Sch_PPE_{yy}` | `per_pupil_expenditure` |
| `school_ppe_fed_{yy}` | `Sch_Federal_PPE_{yy}` | `federal_per_pupil_expenditure` |
| `school_ppe_sl_{yy}` | `Sch_State_Local_PPE_{yy}` | `state_local_per_pupil_expenditure` |
| `single_score_24`, `single_score_23`, `singlescore_19` | `Sch_SingleScore_{yy}` (inside each block) | `ccrpi_single_score` (dropped by both derived topics) |
| `schoolyear` | — (dropped by publisher) | — |
| `PPE_Avg`, `SS_Avg`, `FESR`, `note` | unchanged | rolling averages / `fesr_star_rating` / not mapped |
| `State_Local_Exp_PPE_Avg`, `Federal_Exp_PPE_Avg` | unchanged (order swapped) | not carried (accepted loss, ledgered) |

The era_2024 signature columns (`schoolyear`, `single_score_24`,
`school_ppe_24`) are all absent, so the 2025 file matches no existing school
era signature; a new one is required (e.g. `Sch_PPE_25` + `Sch_With_CC_25` +
`Sch_SingleScore_25`).

**Per-column statistics (mapped columns):**

| Column | Non-null | Nulls | Min | Median | Max |
|--------|----------|-------|-----|--------|-----|
| Sch_Amt_25 | 2,276 | 0 | 126,104.14 | 7,470,355.09 | 116,791,578.73 |
| Sch_Federal_Amt_25 | 2,276 | 0 | -8,818.44 | 361,484.18 | 11,072,734.60 |
| Sch_State_Local_Amt_25 | 2,276 | 0 | 121,725.12 | 7,066,172.89 | 105,718,844.13 |
| Sch_Excluded_25 | 2,276 | 0 | -5,847,030.29 | 1,107,271.65 | 86,702,799.84 |
| Sch_Weight_25 | 2,276 | 0 | 0.0004 | 0.0332 | 1.0000 |
| Sch_With_CC_25 | 2,276 | 0 | 157,310.54 | 9,406,505.05 | 116,791,578.73 |
| Sch_With_Fed_CC_25 | 2,276 | 0 | 0.00 | 571,702.98 | 11,072,734.60 |
| Sch_With_State_CC_25 | 2,276 | 0 | 151,791.91 | 8,727,370.57 | 105,718,844.13 |
| Sch_K12_Enrollment_25 | 2,276 | 0 | 1 | 614 | 9,952 |
| Sch_PPE_25 | 2,276 | 0 | 2,673.36 | 14,893.91 | 243,148.59 |
| Sch_Federal_PPE_25 | 2,276 | 0 | 0.00 | 976.88 | 11,090.24 |
| Sch_State_Local_PPE_25 | 2,276 | 0 | 2,555.45 | 13,821.64 | 232,058.35 |
| Sch_SingleScore_25 | 2,254 | 22 | 15.4 | 73.6 | 99.9 |
| FY24 block (`Sch_*_24`) | 2,255 | 21 | — | — | — |
| FY23 block (`Sch_*_23`) | 2,239 | 37 | — | — | — |
| `District_Enroll_*`, `Sch_Weight_23/24`, central-cost columns (FY23/FY24) | 2,198 / 2,206 | 78 / 70 | — | — | — |
| `Sch_Central_Fed_Amt_25`, `Sch_Central_State_Amt_25`, `Charter_Fed_Dist_Allocation_25` | 2,224 | 52 | — | — | — |
| PPE_Avg | 2,239 | 37 | 3,057.06 | 14,089.56 | 237,664.29 |
| State_Local_Exp_PPE_Avg / Federal_Exp_PPE_Avg | 2,239 | 37 | 2,851.18 / 22.75 | 12,586.02 / 1,398.97 | 230,394.00 / 13,574.64 |
| SS_Avg | 2,213 | 63 | 12.9 | 72.9 | 99.9 |
| FESR | 2,213 | 63 | 0.5 | 3.0 | 5.0 |
| note | 63 | 2,213 | (text) | | |

The 52 NULL FY25 central-cost cells are the 52 charter-system rows (no
district central-cost pool); they are unmapped. Sample rows: Calhoun County
Middle 619/0213 (`Sch_Amt_23` 1,429,071.74, `Sch_Weight_23` 0.2173),
Stallings Island Middle 636/0108 (5,959,810.26, 0.0241), Johnnie Lay Burks
Elementary 629/5056 (6,571,333.66, 0.0373).

**Categorical / rating values.**

- `FESR` (numeric in every non-null row; no `Non-Compliant` or `.` sentinel):
  0.5 (10), 1.0 (43), 1.5 (214), 2.0 (321), 2.5 (367), 3.0 (392), 3.5 (377),
  4.0 (291), 4.5 (140), 5.0 (58), NULL (63). All half-steps.
- `note`: one value, `This school is missing one or more years of PPE or
  Single Score data` (63 rows) — exactly the 63 unrated rows; NULL elsewhere.
  The same text appears on the 106 unrated rows of the 2024 file. It is an
  explanation for a missing rating, **not** a non-compliance flag (unlike the
  2019 file's `note`), so it sets no `is_non_compliant` value.
- No suppression markers in any numeric column.

**Rating-family structure (FY25 report-year rows):** 2,213 rated rows (every
one has both `PPE_Avg` and `SS_Avg`); 26 unrated rows with a `PPE_Avg` but no
`SS_Avg` (a missing single-score year — kept by the rating topic, as the 22
such rows were in 2024); 37 rows with no FESR, no `PPE_Avg` and no `SS_Avg`
(schools new since FY23: their FY23 block is empty — dropped by the rating
topic, as the 84 such rows were in 2024). `SS_Avg` never exceeds 100 (max
99.9).

**Verified identities and republication check (2026-10-24):**

- FY25: included federal + state-local = included (max gap $0.00000001);
  `Sch_With_Fed_CC + Sch_With_State_CC = Sch_With_CC` within $0.01;
  `Sch_PPE = Sch_With_CC / Sch_K12_Enrollment` within $0.005; federal +
  state-local PPE = PPE within $0.01.
- `PPE_Avg` = mean of the three PPEs (max gap $0.004, all 2,239);
  `SS_Avg` = mean of the three single scores (max gap 0.033).
- The `State_Local_Exp_PPE_Avg` + `Federal_Exp_PPE_Avg` split reconciles to
  `PPE_Avg` within cent rounding this year (rounded to the cent: 1,549 rows
  differ by $0.00, 688 by $0.01, 2 by $0.02; a raw float `> 0.01` test counts
  317 or more depending on operand order) — unlike 2019 (max $2,493.83) and
  2024 (max $134.27).
- **The FY23 and FY24 blocks republish the held values exactly** on every
  key both files carry: the FY24 block equals the 2024 file's FY24 block,
  the FY23 block equals the 2023 file and the 2024 file's FY23 block (every
  mapped column: 0 cells differ by more than $0.01, 0 NULL mismatches, 0 base
  NULLs the 2025 file would fill). No key carries a FY23/FY24 fact in the 2025
  file without also being in that fiscal year's own publication; the keys only
  the 2025 file lists (21 in the FY24 block, 37 in the FY23 block) are
  entirely empty there (new schools). 20 schools of the 2024 file are absent
  from the 2025 file (closed).
- Every (`district_code`, `school_code`) key and every district code of both
  2025 files exists in the rebuilt education dimensions (0 FK misses).
- Sums against the district file (3-digit systems): school
  `Sch_K12_Enrollment_25` sums equal `District_K12_Enrollment_25` exactly in
  every district; school `Sch_With_CC_25` sums are within 0.3% of
  `District_Amt_25` in every district except **705 (+1.85%) and 755
  (-0.88%)** (the two levels are independent downloads);
  `Sch_Weight_25` sums exceed 1.005 in 8 districts (max 1.855, district 666;
  then 761 1.260, 625 1.059, 644 1.053, 660 1.049, 648 1.033, 610 1.021, 631
  1.019).
- Negative values (faithful, preserved per §4b in earlier eras): 6
  `Sch_Excluded_25` (district 638: 0101, 0203, 0295, 2056; charters
  7830610/0610 -$5.09M and 7830647/0647 -$5.85M) and 3 `Sch_Federal_Amt_25`
  (672/0290, 675/0108, 675/0408); FY23 block 625/0311 `Sch_Federal_Amt_23`
  -$381.02 (already in gold from the 2023/2024 files).

## Schema divergence (the merge)

Columns shared by both families (same name + verified-identical derivation,
populated for both levels): `year`, `district_code`, `school_code`,
`total_expenditures`, `fte_enrollment`, `per_pupil_expenditure`,
`federal_per_pupil_expenditure`, `state_local_per_pupil_expenditure`,
`ccrpi_single_score`, `fesr_star_rating`, `is_non_compliant`.

Verified identities (FY2018 gold, both families): `per_pupil_expenditure =
total_expenditures / fte_enrollment` (max gap $0.005 in both); the district's
`federal_expenditures + state_local_expenditures = total_expenditures` and the
school's `total_federal_expenditures + total_state_local_expenditures =
total_expenditures` (both split the same shared `total_expenditures`, gap
≈$0). The school's `included_*` columns instead split the **pre-allocation**
`included_expenditures` (`included/fte` does NOT equal PPE — gap ~$8,493),
confirming `included_*` has no district analog.

Level-specific columns kept separate and NULL on the level that lacks them:

- District-only: `federal_expenditures`, `state_local_expenditures`,
  `per_pupil_expenditure_three_year_avg` (C-1 rename of `ppe_three_year_avg`),
  `ccrpi_three_year_avg`, `per_pupil_expenditure_percentile` (C-1 rename of
  `ppe_percentile`) — NULL on school rows.
- School-only: `included_expenditures`, `included_federal_expenditures`,
  `included_state_local_expenditures`, `excluded_expenditures`,
  `total_federal_expenditures`, `total_state_local_expenditures`,
  `pct_of_district_enrollment` — NULL on district rows.

The district `federal_expenditures`/`state_local_expenditures` and the school
`total_federal_expenditures`/`total_state_local_expenditures` are the SAME
semantic quantity (federal/SL share of the shared `total_expenditures`), but
the two source downloads name them differently and the school family additionally
publishes the distinct `included_*` split. Per the merge's "keep separate when
names differ unless derivation is verified identical AND would not lose data"
rule, they are kept as level-specific columns rather than unified — a unification
would force a single column to carry two different bronze provenances and would
obscure that district rows have no `included_*` analog. The equivalence is
documented in each column's contract description.

The FY2025 district file adds `District_Excluded_Amt_{yy}` (FY23/FY24/FY25),
the first district-level excluded-expenditure figure in any district file
(key label "FY{yy} District Excluded Expenditures"). It is **not** the sum of
the school `Sch_Excluded_{yy}` amounts: in FY25 the district's schools'
excluded amounts cover a median of only ~7% of it, and it is a median 2.88x
`District_Amt_25` (it evidently includes district-level spending outside the
PPE base, such as non-school and capital costs; the key does not say). No
earlier district file publishes it, so it would populate only FY2023-FY2025
district rows, and the gold `excluded_expenditures` column is currently
school-only (NULL on district rows, enforced by a per_pupil_expenditure quality
check). Carrying it is a schema decision (see ETL considerations).

## Summary

FESR publishes two things for Georgia districts and schools: an annual
per-pupil spending panel (included, federal and state/local expenditures,
FTE K-12 enrollment, per-pupil expenditure, and for schools the included/
excluded split, allocated central costs and enrollment share) for every fiscal
year a workbook covers, and, in publication years, a 0.5-5.0 star efficiency
rating built from the three-year PPE average, the three-year CCRPI Single
Score average and (districts) the PPE percentile. FY2025 adds one more
rating year (window FY23-FY25) and one more spending year.

## Measure-Family Assessment

- **Families found**: 2 (unchanged by the FY2025 files)
- **Verdict**: SPLIT (already done, 2026-07): one bronze dir feeds two topics

| Family | Event measured | Metric columns | Key metric | Topic |
|--------|----------------|----------------|------------|-------|
| 1 | Annual school/district spending for one fiscal year | total/federal/state-local expenditures, included/excluded split, FTE enrollment (denominator), per-pupil expenditure and its federal/state-local components, enrollment share | `per_pupil_expenditure` | `per_pupil_expenditure` |
| 2 | An FESR publication's efficiency evaluation of a rolling window | three-year PPE average, three-year CCRPI average, PPE percentile (inputs), star rating, non-compliance flag | `fesr_star_rating` | `financial_efficiency_star_rating` |

The new `District_Excluded_Amt_{yy}` belongs to family 1 (a spending amount
for one fiscal year). The annual `Sch_SingleScore_{yy}` / `District_SingleScore_{yy}`
CCRPI scores belong to neither family and stay dropped (served by the ccrpi_*
topics), as before.

## ETL Considerations (FY2025 refresh, 2026-10-24)

1. **Two new era signatures and mappings are needed.** Neither 2025 file
   matches an existing signature. District: e.g. `["system_id",
   "District_Amt_25"]` (the 2024 signature `["system_id", "School_Amt_24"]`
   no longer matches because every amount column is renamed). School: e.g.
   `["Sch_PPE_25", "Sch_With_CC_25", "Sch_SingleScore_25"]`. Map per the two
   column-diff tables above; the district rolling headers use the existing
   mixed-case map (`PPE_Avg`, `SS_Avg`, `PPE_pctl`, `FESR`), and the school
   file's `PPE_Avg` / `SS_Avg` use the existing `SCHOOL_ROLLING_MAP`.
2. **2025 is a rating (report) year at both levels.** The report-year lists
   (district and school) gain 2025; the window is FY23/FY24/FY25. Every
   district row is rated (180, no non-compliance); 2,213 school rows are
   rated.
3. **Back-window blocks are exact republications.** FY23 and FY24 values in
   both 2025 files equal what gold already serves from the 2023/2024 files,
   with no NULL cells to fill and no new key carrying a fact. The existing
   overlap merges (district: report-year publication wins the financial
   block; school: the fiscal year's own publication defines the key universe
   and later files only fill NULLs) should therefore leave every pre-2025 gold
   value unchanged. The 2025 file's empty FY23/FY24 rows for new schools (21
   FY24 + 37 FY23 bronze rows) fall out as absent keys and are ledgered under
   the existing all-null reason.
4. **No compliance status is published in 2025.** `FESR` is numeric with no
   sentinel; `note` only explains missing ratings. So `is_non_compliant` is
   NULL on every 2025 school row (same as 2024) and FALSE on every 2025
   district row (the district reader derives FALSE from a non-NULL numeric
   FESR, as in 2016-2019/2024).
5. **New district column `District_Excluded_Amt_{yy}`.** Not mapped by the
   existing schema. Options: (a) leave it unmapped and ledger it as a dropped
   column on the manifest (no schema change), or (b) carry it on district rows
   FY2023-FY2025 — either in `excluded_expenditures` (changes that column from
   school-only to both levels, and the
   `school_only_columns_null_on_district_rows` check; but the district figure
   is a different, much larger quantity than the summed school excluded
   amounts, so this would mix two definitions in one column) or in a new
   district-only column (minor contract bump). This is an owner decision.
6. **The school PPE_Avg split reconciles in 2025** (to cent rounding), so the old
   "does not reconcile" rationale for not carrying
   `State_Local_Exp_PPE_Avg` / `Federal_Exp_PPE_Avg` does not hold for this
   file; the drop itself was an owner-accepted loss ("no rating input") and
   the per-file reconciliation note needs a 2025 entry.
7. **Prose claims that change with FY2025** (contracts, not data): school-to-
   district total_expenditures agreement is no longer within 0.3% (705
   +1.85%, 755 -0.88% in FY25); the within-district `pct_of_district_enrollment`
   maximum rises to 1.855 (666); negative `included_federal_expenditures` now
   also occur in FY2025 (3 rows); every year-range statement ending 2024
   (district FY2014-FY2024, school FY2017-FY2024, rating years
   2016-2019 + 2024) extends to 2025; rows-per-report-year counts (37 dropped,
   26 kept with only `PPE_Avg`) are new.
8. Tiny-enrollment schools give extreme PPE (max $243,148.59, FTE 1); these
   are as published and preserved, as in earlier years.
9. `District_Enroll_{yy}` (district enrollment on school rows),
   central-cost, charter-allocation and weighted-central-cost columns remain
   unmapped (same as the 2019-2024 school eras).

## Gold Schema Classification (FY2025 files)

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| `system_id` (both files) | fact_key | district_code | zfill(3); 7-digit charter codes on school rows |
| `school_id` (school) | fact_key | school_code | zfill(4) |
| `SystemName`, `SchName` | dimension_attribute | — | districts / schools dimension |
| `sys_sch` | not_in_gold | — | redundant concatenated id |
| `District_Amt_{yy}` | fact_metric | total_expenditures | currency, district rows |
| `District_Federal_Amt_{yy}` / `District_State_Local_Amt_{yy}` | fact_metric | federal_expenditures / state_local_expenditures | currency, district-only |
| `District_Excluded_Amt_{yy}` | not_in_gold (pending decision) | — | new; see ETL consideration 5 |
| `District_K12_Enrollment_{yy}` / `Sch_K12_Enrollment_{yy}` | fact_metric | fte_enrollment | count (denominator) |
| `District_PPE_{yy}` / `Sch_PPE_{yy}` | fact_metric | per_pupil_expenditure | currency, key metric of per_pupil_expenditure |
| `District_Federal_PPE_{yy}` / `Sch_Federal_PPE_{yy}` | fact_metric | federal_per_pupil_expenditure | currency |
| `District_State_Local_PPE_{yy}` / `Sch_State_Local_PPE_{yy}` | fact_metric | state_local_per_pupil_expenditure | currency |
| `District_SingleScore_{yy}` / `Sch_SingleScore_{yy}` | not_in_gold | (ccrpi_single_score on the shared frame) | dropped by both derived topics |
| `Sch_Amt_{yy}` / `Sch_Federal_Amt_{yy}` / `Sch_State_Local_Amt_{yy}` | fact_metric | included_expenditures / included_federal_expenditures / included_state_local_expenditures | currency, school-only |
| `Sch_Excluded_{yy}` | fact_metric | excluded_expenditures | currency, school-only; negatives preserved |
| `Sch_With_CC_{yy}` / `Sch_With_Fed_CC_{yy}` / `Sch_With_State_CC_{yy}` | fact_metric | total_expenditures / total_federal_expenditures / total_state_local_expenditures | currency, school rows |
| `Sch_Weight_{yy}` | fact_metric | pct_of_district_enrollment | proportion 0-1 |
| `District_Enroll_{yy}`, `Sch_Central_*`, `Charter_*_Dist_Allocation_*`, `Sch_Total_Weighted_*_CC_*` | not_in_gold | — | allocation workings, unmapped as in 2019-2024 |
| `PPE_Avg` | fact_metric | per_pupil_expenditure_three_year_avg | rating topic; both levels |
| `SS_Avg` | fact_metric | ccrpi_three_year_avg | rating topic; both levels |
| `PPE_pctl` (district) | fact_metric | per_pupil_expenditure_percentile | percentile, district-only |
| `FESR` | fact_metric | fesr_star_rating | rating 0.5-5.0, key metric of the rating topic |
| `State_Local_Exp_PPE_Avg`, `Federal_Exp_PPE_Avg` (school) | not_in_gold | — | accepted loss, ledgered as read_loss |
| `note` (school) | not_in_gold | — | explains the 63 unrated rows; not a compliance flag |

---

_Per-family detail (full per-era column inventories, value distributions, and
the original judgment-call write-ups) is preserved in git history under the two
predecessor topics' `bronze-data-structure.md` files
(`financial_efficiency_star_rating_fesr_district` and
`financial_efficiency_star_rating_fesr_school`)._

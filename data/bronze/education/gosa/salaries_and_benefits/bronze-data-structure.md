# salaries_and_benefits — Bronze Data Structure

## Overview

- Topic: salaries_and_benefits
- Source: gosa
- Files: 15 CSV files spanning school years 2010-11 through 2024-25 (filenames 2011–2025)
- Unreadable files: none
- Year representation: Present both in the filename (`salaries_and_benefits_YYYY.csv`, publication/ending calendar year) and in the `LONG_SCHOOL_YEAR` column as a two-year school-year string (e.g., `2021-22`, `2024-25`). Each file contains exactly one school year.
- Filename-to-data year offset: Filename year equals the *ending* calendar year of the school year (e.g., `salaries_and_benefits_2025.csv` contains `2024-25` data). Recommended gold `year` = filename year = trailing year of the school year. Verified for all 15 files.
- Detail levels: State (3 rows per year, `SCHOOL_DSTRCT_CD = 'ALL'`) and District (one row per district × CATEGORY). Files 2011–2024 include RESA (Regional Education Service Agency) aggregate rows with numeric district codes in the 8xx range (850, 852, 854, 856, ...): Era 1 (2011–2022) carries them as bare codes alongside traditional districts with no detail-level flag (e.g., `salaries_and_benefits_2011.csv` contains 48 RESA rows like `850 Northwest Georgia RESA`, `852 North Georgia RESA`, `854 Pioneer RESA`, `856 Metro RESA`, `858 Northeast Georgia RESA`, `860 West Georgia RESA`, `886 Coastal Plains RESA`, `888 Okefenokee RESA`), and Era 2 (2023–2024 files) adds an explicit `DETAIL_LVL_DESC = 'DOE OTHER'` flag for the same kind of rows. **The 2025 file (2024-25) has no RESA rows and no `DOE OTHER` level**, and 29 of 2024's 52 single-school charters have no row in it (see "2024-25 file" under Era 2).
- Percentage scale: 0–100 (percent values). All four percentage columns are already expressed as percentages (e.g., 54.21 means 54.21%, as seen in the state-level row in 2011).
- Checksums generated: 2026-10-25

## Source Provenance

- **Publisher**: Governor's Office of Education and Workforce Strategy (GOEWS, formerly GOSA). Download page: https://goews.georgia.gov/dashboards-data-report-card/downloadable-data (`gosa.georgia.gov` redirects there); files are served from `https://download.gosa.ga.gov/`.
- **2011–2023 files**: source page https://gosa.georgia.gov/dashboards-data-report-card/downloadable-data (GOSA Downloadable Data page, now the GOEWS page above). **Retrieved**: unknown — predates provenance tracking. **Method**: manual download (assumed; not recorded at acquisition time).
- **2024 file**: same origin and history as the older files. GOEWS re-issued the 2023-24 file on 2025-06-17; on 2026-10-24 the current published file was compared with our copy and the bytes match (SHA-256 `b56cb6b3…`, unchanged from the 2026-05-22 table), so no revision was needed.
- **2025 file (new)**: `https://download.gosa.ga.gov/2025/Salaries_and_Benefits2024-25_2026-02-19_00_32_04.csv` (143,150 bytes), renamed to `salaries_and_benefits_2025.csv`. **Retrieved**: 2026-10-24. **Method**: scripted fetch (curl) of the publisher's download link, read from the download page that day.

## File Checksums

Generated: 2026-10-25

| File | SHA-256 |
|------|---------|
| salaries_and_benefits_2011.csv | bb901a6a689b4162d901787d6c0b78609e6dcdb2a79f70d40c53dca186c01b67 |
| salaries_and_benefits_2012.csv | 43abb931dbacb27d9ea8c6dfd39cb67ff051abc853856b192a5cc97b35a13f4d |
| salaries_and_benefits_2013.csv | 14201dbe9662aee57420b3235526395d841c5d3da3d008b558c66b8980dde9ed |
| salaries_and_benefits_2014.csv | 13d87d9dba8684f2eb8ebd5501b2db6b9a699448328915d2b4f77a9be21640a5 |
| salaries_and_benefits_2015.csv | a74a6fa2f34f967088bf930fa1e76cb280c590f507ba93dcdaf867947ce0ff42 |
| salaries_and_benefits_2016.csv | 083157babcee4f9655b10341cc036ba16a1e10d4f9154c2f3a28f8c74198d2f4 |
| salaries_and_benefits_2017.csv | 3061b3193d880b69362d10a9ebc1615092739db27a606897f046e16f2843539d |
| salaries_and_benefits_2018.csv | f29b1c09d75bf507b1b20bec00443379f50076d1d6fcd8f1f18ac62461e40b60 |
| salaries_and_benefits_2019.csv | fbf96c8affa2f3381136a0b70f6a384c614ebec4837eb422336882a0d6729749 |
| salaries_and_benefits_2020.csv | 2bd9efd46538569ed4ae44e4b1dec86d3459a9f6152da12ef366b28b939ebab7 |
| salaries_and_benefits_2021.csv | 65bd242399adad61378894891c70899abbfe45dc747b160c22d73d70dd24e044 |
| salaries_and_benefits_2022.csv | 86bfaaaab585aa5a3fcd17babf1cbbf34d54b7f99cba7c78a1b4a768f3c698b4 |
| salaries_and_benefits_2023.csv | 9ec8e3013f3694137d4db6b74219d2d94270320ff0673fe24222b65920991bc2 |
| salaries_and_benefits_2024.csv | b56cb6b3a36d8669851b09c2cdd3915b3f3055843ded602fa14e41567bd244e9 |
| salaries_and_benefits_2025.csv | 6b971fdf4fa5abd892ed193afd986cba97408cbb018f9e61d264ef7b7795bdf5 |

## Summary

This topic reports **district-level salary and benefit expenditures** for three staff CATEGORY groups — `Teachers and Paraprofessionals`, `General Administration`, and `School Administration` — along with how those salary+benefit totals compare against district revenue and expenditure bases. Each district × category row contains:

- `SALARIES` (dollars) — total salary dollars for that category
- `BENEFITS` (dollars) — total benefits dollars for that category
- `SALARIES_AND_BENEFITS` (dollars) — `SALARIES + BENEFITS`
- Percent of district revenue from GF / Title / Lottery funds spent on the category
- Percent of district total K-12 revenue spent on the category
- Percent of district expenditures from GF / Title / Lottery funds spent on the category
- Percent of district total K-12 expenditures spent on the category

## Measure-Family Assessment

- **Families found**: 1
- **Verdict**: SINGLE TOPIC (unchanged by the 2025 file: same 7 metric columns, same 3 categories)

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | A district's salary and benefit spending on one staff category in a school year | SALARIES, BENEFITS, SALARIES_AND_BENEFITS, the four `% Rev-`/`% Exp-` (Era 2: `REV__`/`EXP_`) columns | SALARIES_AND_BENEFITS (`salaries_and_benefits`) | — (single topic, `salaries_and_benefits`) |

SALARIES and BENEFITS are the components of the key metric (SALARIES + BENEFITS = SALARIES_AND_BENEFITS within $1 in every row of all 15 files). The four percentage columns are same-event variants: the same salary+benefit spending expressed as a share of four revenue/expenditure bases. The bases themselves are not published here (they belong to the `k12_revenues` / `k12_expenditures` topics).

## Eras

### Era 1: 2011–2022 (school years 2010-11 through 2021-22)

13 columns; no explicit detail-level column (state rows flagged only by `SCHOOL_DSTRCT_CD = 'ALL'`). RESA aggregate rows are present in this era too — they appear as bare numeric codes in the 850–888 range (e.g., 48 RESA rows in `salaries_and_benefits_2011.csv` like `850 Northwest Georgia RESA`, `852 North Georgia RESA`, `854 Pioneer RESA`, `856 Metro RESA`, `858 Northeast Georgia RESA`, `860 West Georgia RESA`, `886 Coastal Plains RESA`, `888 Okefenokee RESA`) and are not distinguished from regular districts by any column. Era 2 later adds an explicit `DOE OTHER` flag for the same kind of rows.

| Column | Description |
|--------|-------------|
| LONG_SCHOOL_YEAR | School year as `YYYY-YY` (e.g., `2021-22`). Single value per file. |
| SCHOOL_DSTRCT_CD | District code as string; numeric for districts (including 8xx RESA codes), literal `'ALL'` for state-level rollup rows. |
| SCHOOL_DSTRCT_NM | District name (title case). For state rollup rows, value is `'All Column Values'`. |
| INSTN_NUMBER | Always `'ALL'` in this dataset (no school-level detail). |
| INSTN_NAME | Always `'All Column Values'` in this dataset. |
| CATEGORY | Staff category: `General Administration`, `School Administration`, `Teachers and Paraprofessionals`. |
| SALARIES | Total salary dollars for the district × category (float, dollars). |
| BENEFITS | Total benefit dollars for the district × category (float, dollars; can be slightly negative in rare refund cases). |
| SALARIES_AND_BENEFITS | Sum of SALARIES + BENEFITS (float, dollars). |
| % Rev- GF/Title/Lottery | Salaries+benefits as % of district revenue from General Fund / Title / Lottery sources (0–100). |
| % Rev- Total K-12 | Salaries+benefits as % of district total K-12 revenue (0–100). |
| % Exp- GF/Title/Lottery | Salaries+benefits as % of district expenditures from GF / Title / Lottery (0–100). |
| % Exp-Total K-12 | Salaries+benefits as % of district total K-12 expenditures (0–100). |

#### Sample Data (2021-22)

```
shape: (5, 13)
LONG_SCHOOL_YEAR  SCHOOL_DSTRCT_CD  SCHOOL_DSTRCT_NM                                        INSTN_NUMBER  INSTN_NAME         CATEGORY                         SALARIES     BENEFITS     SALARIES_AND_BENEFITS  % Rev- GF/Title/Lottery  % Rev- Total K-12  % Exp- GF/Title/Lottery  % Exp-Total K-12
2021-22           7830611           State Charter Schools II- Cirrus Charter Academy        ALL           All Column Values  General Administration           8000.00      50783.26     58783.26               0.66                     0.62               0.80                     0.75
2021-22           7820121           State Charter Schools- Utopian Academy for the Arts...  ALL           All Column Values  General Administration           0.00         114234.60    114234.60              1.90                     1.76               2.30                     2.15
2021-22           624               Charlton County                                         ALL           All Column Values  Teachers and Paraprofessionals   6,204,400    3,059,444    9,263,900              41.83                    37.27              45.58                    40.58
2021-22           7820121           State Charter Schools- Utopian Academy for the Arts...  ALL           All Column Values  School Administration            865728.35    12145.52     877873.87              14.60                    13.49              17.71                    16.53
2021-22           644               DeKalb County                                           ALL           All Column Values  Teachers and Paraprofessionals   448,150,000  193,100,000  641,250,000            41.08                    35.98              44.16                    40.15
```

#### Statistics (2021-22)

```
count        711 rows
SALARIES                     mean 2.33e7   min 0.00         max 7.37e9
BENEFITS                     mean 1.13e7   min -191,629.60  max 3.52e9   (rare negative values observed)
SALARIES_AND_BENEFITS        mean 3.46e7   min 0.00         max 1.09e10
% Rev- GF/Title/Lottery      mean 16.27    min 0.00         max 60.47
% Rev- Total K-12            mean 13.70    min 0.00         max 60.47
% Exp- GF/Title/Lottery      mean 17.55    min 0.00         max 62.44
% Exp-Total K-12             mean 14.95    min 0.00         max 59.74
```

#### Null Counts (2021-22)

All 13 columns: 0 nulls.

#### Categorical Columns

| Column | Distinct Values |
|--------|----------------|
| LONG_SCHOOL_YEAR | `2021-22` (single value per file; varies by file) |
| INSTN_NUMBER | `ALL` (711) — always constant |
| INSTN_NAME | `All Column Values` (711) — always constant |
| CATEGORY | `General Administration` (237), `School Administration` (237), `Teachers and Paraprofessionals` (237) |
| SCHOOL_DSTRCT_NM | 237 distinct district names (+ `All Column Values` for state rows) |

#### Suppression Markers

| Column | Non-Numeric Values |
|--------|-------------------|
| SCHOOL_DSTRCT_CD | `ALL` (3 rows — state rollup; all other rows are numeric district codes) |

No true suppression markers (no `*`, `TFS`, etc.) in any numeric column. All dollar and percent columns are fully numeric. BENEFITS occasionally has small negative values (refunds/adjustments) rather than suppression.

---

### Era 2: 2023–2025 (school years 2022-23 through 2024-25)

16 columns. Adds `#RPT_NAME`, `DETAIL_LVL_DESC`, and `GRADES_SERVED_DESC`; renames the four percent columns to underscore-based identifiers. The 2025 file (2024-25) has exactly the same 16 column names in the same order as 2023 and 2024, so it extends this era; its coverage differs (no RESA / `DOE OTHER` rows, fewer charters), see the "2024-25 file" subsection at the end of this era. The column table and the 2023-24 statistics below describe the 2023 and 2024 files.

| Column | Description |
|--------|-------------|
| #RPT_NAME | Literal `Salary_and_Benefits`. Constant across all rows. |
| LONG_SCHOOL_YEAR | School year as `YYYY-YY` (single value per file). |
| DETAIL_LVL_DESC | Detail level: `District`, `State`, or `DOE OTHER` (RESA aggregates; 2023 and 2024 files only). Explicitly flags row granularity — replaces the implicit `'ALL'` convention from Era 1, and gives RESA rows (which already existed in Era 1 as bare 8xx codes) their own distinguishing label. The 2025 file uses only `District` and `State`. |
| SCHOOL_DSTRCT_CD | District code as string; numeric for districts (including 8xx RESA codes), literal `'ALL'` for state rollup. |
| SCHOOL_DSTRCT_NM | District / entity name. `'All Column Values'` for state rows; RESA names (e.g., `Metro RESA`, `Coastal Plains RESA`) for `DOE OTHER` rows. |
| INSTN_NUMBER | Always `'ALL'`. |
| INSTN_NAME | Always `'All Column Values'`. |
| GRADES_SERVED_DESC | Comma-separated grade list, e.g., `PK,KK,01,02,...,12`. Null for all `DOE OTHER` rows. |
| CATEGORY | Staff category (same 3 values as Era 1). |
| SALARIES | Dollars. |
| BENEFITS | Dollars. |
| SALARIES_AND_BENEFITS | Dollars. |
| REV__GF/TITLE/LOTTERY | Renamed from Era 1 `% Rev- GF/Title/Lottery`. Same meaning, 0–100 scale. |
| REV__TOTAL_K_12 | Renamed from Era 1 `% Rev- Total K-12`. |
| EXP__GF/TITLE/LOTTERY | Renamed from Era 1 `% Exp- GF/Title/Lottery`. |
| EXP_TOTAL_K_12 | Renamed from Era 1 `% Exp-Total K-12`. |

#### Sample Data (2023-24)

```
shape: (5, 16)
#RPT_NAME            LONG_SCHOOL_YEAR  DETAIL_LVL_DESC  SCHOOL_DSTRCT_CD  SCHOOL_DSTRCT_NM                                     INSTN_NUMBER  INSTN_NAME         GRADES_SERVED_DESC                          CATEGORY                          SALARIES      BENEFITS      SALARIES_AND_BENEFITS  REV__GF/TITLE/LOTTERY  REV__TOTAL_K_12  EXP__GF/TITLE/LOTTERY  EXP_TOTAL_K_12
Salary_and_Benefits  2023-24           District         7830620           State Charter Schools II- International Charter ...  ALL           All Column Values  PK,KK,01,02,03,04,05,06,07,08,09,10,11,12   General Administration            189644.19     55719.32      245363.51              6.95                   6.95             8.02                   8.00
Salary_and_Benefits  2023-24           District         7820618           State Charter Schools- Coastal Plains High School    ALL           All Column Values  PK,KK,01,02,03,04,05,06,07,08,09,10,11,12   General Administration            1513902.30    218792.24     1732694.54             8.99                   8.99             11.39                  11.39
Salary_and_Benefits  2023-24           District         625               Savannah-Chatham County                              ALL           All Column Values  PK,KK,01,02,03,04,05,06,07,08,09,10,11,12   Teachers and Paraprofessionals    187,070,000   100,870,000   287,940,000            41.26                  33.00            46.77                  35.90
Salary_and_Benefits  2023-24           District         7820618           State Charter Schools- Coastal Plains High School    ALL           All Column Values  PK,KK,01,02,03,04,05,06,07,08,09,10,11,12   School Administration             1,507,300     250,875       1,758,200              9.13                   9.13             11.56                  11.56
Salary_and_Benefits  2023-24           District         646               Dooly County                                         ALL           All Column Values  PK,KK,01,02,03,04,05,06,07,08,09,10,11,12   Teachers and Paraprofessionals    4,576,700     2,529,200     7,105,900              33.68                  28.74            34.54                  27.10
```

#### Statistics (2023-24)

```
count        747 rows
SALARIES                 mean 2.50e7   min -2,000.00   max 8.30e9
BENEFITS                 mean 1.41e7   min 0.00        max 4.64e9
SALARIES_AND_BENEFITS    mean 3.91e7   min 0.00        max 1.29e10
REV__GF/TITLE/LOTTERY    mean 16.91    min 0.00        max 62.99
REV__TOTAL_K_12          mean 14.55    min 0.00        max 59.73
EXP__GF/TITLE/LOTTERY    mean 17.58    min 0.00        max 66.06
EXP_TOTAL_K_12           mean 14.76    min 0.00        max 66.06
```

#### Null Counts (2023-24)

All columns 0 nulls **except** `GRADES_SERVED_DESC` which has 48 nulls — corresponding exactly to the 48 `DOE OTHER` (RESA) rows.

#### Categorical Columns

| Column | Distinct Values |
|--------|----------------|
| #RPT_NAME | `Salary_and_Benefits` (747) — always constant |
| LONG_SCHOOL_YEAR | Single value per file |
| DETAIL_LVL_DESC | `District` (696), `DOE OTHER` (48), `State` (3) |
| INSTN_NUMBER | `ALL` (747) — always constant |
| INSTN_NAME | `All Column Values` (747) — always constant |
| GRADES_SERVED_DESC | `PK,KK,01,02,03,04,05,06,07,08,09,10,11,12` (681), null (48, all `DOE OTHER`), `KK,01,02,03,04,05,06,07,08,09,10,11,12` (18) |
| CATEGORY | `General Administration` (249), `School Administration` (249), `Teachers and Paraprofessionals` (249) |
| SCHOOL_DSTRCT_NM | 247 distinct names (districts + RESAs + `All Column Values`) |

#### Suppression Markers

| Column | Non-Numeric Values |
|--------|-------------------|
| SCHOOL_DSTRCT_CD | `ALL` (3 rows — state rollup) |

No suppression markers (no `*`, `TFS`, `N/A`). SALARIES has one small negative (-2000.00) in 2023-24 — a data quality oddity, not a suppression marker.

#### 2024-25 file (filename year 2025, added 2026-10-25)

Same 16 column names, same order, as the 2023 and 2024 files: no rename, no added or dropped column, so the era's column mapping (`REV__`/`EXP_` percent headers) applies unchanged. `#RPT_NAME` is `Salary_and_Benefits` and `LONG_SCHOOL_YEAR` is `2024-25` on every row (ending year 2025 = filename year). Every value is a quoted plain decimal (e.g. `"204384.9"`, `".86"`) with no thousands separators; 34–56 rows per percent column use a leading-dot form (`.86`), which casts to Float64 cleanly (the 2024 file uses the same form, e.g. 81 rows in `REV__TOTAL_K_12`).

Coverage changes vs 2023-24 (verified 2026-10-25):

1. **No RESA rows and no `DOE OTHER` level.** 2023-24 carried 48 `DOE OTHER` rows (16 RESAs, codes 850–888, × 3 categories). 2024-25 has none: `DETAIL_LVL_DESC` is `District` (609) or `State` (3). No 850–888 code appears anywhere in the file.
2. **29 of 2024's 52 single-school charters have no row.** 2024 had 52 seven-digit charter codes; 2025 has 23 (69 rows). The 29 missing codes are 12 `state_charter` and 17 `commission_charter` in the districts dimension: `7820108`, `7820110`, `7820120`, `7820121`, `7820212`, `7820412`, `7820612`, `7820613`, `7820614`, `7820615`, `7820616`, `7820618`, `7830103`, `7830210`, `7830310`, `7830410`, `7830610`, `7830612`, `7830613`, `7830614`, `7830617`, `7830618`, `7830619`, `7830621`, `7830624`, `7830625`, `7830627`, `7830628`, `7830636`. No new code appears (every 2025 code was in the 2024 file, and every one is in the districts dimension).
3. **District entities: 203** (180 standard districts + 23 charters: 21 `commission_charter`, 2 `state_charter`), each with exactly 3 CATEGORY rows; plus the 3 state rows = 612 rows (2023-24: 248 district entities = 180 + 52 + 16 RESAs, plus the state rollup, 249 × 3 = 747 rows). This is exactly the same district-entity set as the sibling `revenues_and_expenditures_2025.csv` district rows (checked 2026-10-25), so the change is a publisher-side coverage change for the whole 2024-25 finance release, not a file defect.
4. **`GRADES_SERVED_DESC` has one value** (`PK,KK,01,02,03,04,05,06,07,08,09,10,11,12`) on all 612 rows and no NULLs (2023-24: 48 NULLs on the RESA rows and 18 `KK,...,12` rows). Gold drops the column, so this has no gold effect.
5. **No negative values and no percentages above 100.** All dollar minimums are 0.00; percent maxima are 63.81 / 54.55 / 64.82 / 59.38. Eight rows have SALARIES_AND_BENEFITS = 0 (seven General Administration rows and one School Administration row, all charters: `7830632`, `7830633`, `7830634`, `7830638`, `7830639`, `7830641`, `7830642`, `7830646`).
6. **Invariants still hold.** SALARIES + BENEFITS = SALARIES_AND_BENEFITS within $0.09 on every row (0 rows off by more than $1). `REV__GF/TITLE/LOTTERY >= REV__TOTAL_K_12` and `EXP__GF/TITLE/LOTTERY >= EXP_TOTAL_K_12` on every row. The state row equals the sum of the 180 traditional 3-digit districts exactly (to floating point), the same composition as 2014–2024; the sum of all 203 district rows (charters included) overshoots the state row by 0.5–1.2% per category.

##### Sample Data (2024-25)

```
shape: (5, 16)
#RPT_NAME            LONG_SCHOOL_YEAR  DETAIL_LVL_DESC  SCHOOL_DSTRCT_CD  SCHOOL_DSTRCT_NM  INSTN_NUMBER  INSTN_NAME         GRADES_SERVED_DESC                         CATEGORY                        SALARIES   BENEFITS   SALARIES_AND_BENEFITS  REV__GF/TITLE/LOTTERY  REV__TOTAL_K_12  EXP__GF/TITLE/LOTTERY  EXP_TOTAL_K_12
Salary_and_Benefits  2024-25           District         612               Bleckley County   ALL           All Column Values  PK,KK,01,02,03,04,05,06,07,08,09,10,11,12  General Administration          298276.33  236674.11  534950.44              1.5                    1.33             1.64                   1.46
Salary_and_Benefits  2024-25           District         635               Colquitt County   ALL           All Column Values  PK,KK,01,02,03,04,05,06,07,08,09,10,11,12  Teachers and Paraprofessionals  4.2125e7   2.7417e7   6.9542e7               50.34                  44.49            53.36                  41.16
Salary_and_Benefits  2024-25           District         746               Walker County     ALL           All Column Values  PK,KK,01,02,03,04,05,06,07,08,09,10,11,12  Teachers and Paraprofessionals  4.4271e7   2.9341e7   7.3611e7               53.75                  47.7             57.63                  48.08
Salary_and_Benefits  2024-25           District         688               Lee County        ALL           All Column Values  PK,KK,01,02,03,04,05,06,07,08,09,10,11,12  General Administration          559351.57  278509.11  837860.68              1.06                   0.93             1.15                   1.03
Salary_and_Benefits  2024-25           District         784               Pelham City       ALL           All Column Values  PK,KK,01,02,03,04,05,06,07,08,09,10,11,12  School Administration           609477.91  373944.66  983422.57              5.23                   4.56             5.48                   4.85
```

##### Statistics (2024-25)

```
count        612 rows
SALARIES                 mean 3.22e7   min 0.00   max 8.84e9
BENEFITS                 mean 1.94e7   min 0.00   max 5.28e9
SALARIES_AND_BENEFITS    mean 5.16e7   min 0.00   max 1.41e10
REV__GF/TITLE/LOTTERY    mean 18.81    min 0.00   max 63.81
REV__TOTAL_K_12          mean 15.65    min 0.00   max 54.55
EXP__GF/TITLE/LOTTERY    mean 19.51    min 0.00   max 64.82
EXP_TOTAL_K_12           mean 15.92    min 0.00   max 59.38
```

The dollar means rise against 2023-24 for two reasons: the small RESA and charter entities left the file (mean district-row SALARIES_AND_BENEFITS 1.98e7 in 2023-24 → 2.60e7), and spending grew (mean over the 180 standard districts +9%, 2.67e7 → 2.92e7; state Teachers and Paraprofessionals 1.294e10 → 1.412e10).

##### Null Counts (2024-25)

All 16 columns: 0 nulls.

##### Categorical Columns (2024-25)

| Column | Distinct Values |
|--------|----------------|
| #RPT_NAME | `Salary_and_Benefits` (612) |
| LONG_SCHOOL_YEAR | `2024-25` (612) |
| DETAIL_LVL_DESC | `District` (609), `State` (3). No value new to this file; `DOE OTHER` is absent. |
| INSTN_NUMBER | `ALL` (612) |
| INSTN_NAME | `All Column Values` (612) |
| GRADES_SERVED_DESC | `PK,KK,01,02,03,04,05,06,07,08,09,10,11,12` (612) |
| CATEGORY | `General Administration` (204), `School Administration` (204), `Teachers and Paraprofessionals` (204). Same three labels as every earlier file. |
| SCHOOL_DSTRCT_NM | 203 distinct names for 204 codes (names are cut at 50 characters, so charters `7830615` and `7830616` share `State Charter Schools II- Genesis Innovation Acade`); names live in the districts dimension, not gold. |

##### Suppression Markers (2024-25)

| Column | Non-Numeric Values |
|--------|-------------------|
| SCHOOL_DSTRCT_CD | `ALL` (3 rows — state rollup) |

No suppression markers in any metric column; every value casts to Float64.

## ETL Considerations

- **Column renames across eras.** The four percent columns are the main schema change between eras:
  | Era 1 (2011–2022) | Era 2 (2023–2025) |
  | --- | --- |
  | `% Rev- GF/Title/Lottery` | `REV__GF/TITLE/LOTTERY` |
  | `% Rev- Total K-12` | `REV__TOTAL_K_12` |
  | `% Exp- GF/Title/Lottery` | `EXP__GF/TITLE/LOTTERY` |
  | `% Exp-Total K-12` | `EXP_TOTAL_K_12` |
  Map both to a single set of snake_case gold column names (e.g., `pct_revenue_gf_title_lottery`, `pct_revenue_total_k12`, `pct_expense_gf_title_lottery`, `pct_expense_total_k12`).
- **Percentages are already 0–100.** Do not multiply by 100; the state-level 2010-11 row showing 54.21 for Teachers & Paraprofessionals confirms the scale.
- **Year.** Use the trailing year of `LONG_SCHOOL_YEAR` as the gold `year` (e.g., `2023-24` → `2024`). This matches the filename year.
- **Detail levels.** In Era 1 the detail level is implicit (state rows have `SCHOOL_DSTRCT_CD = 'ALL'`; everything else — including RESA rows with 8xx codes — is district). Era 2 adds explicit `DETAIL_LVL_DESC` with a `DOE OTHER` level that distinguishes RESAs from traditional districts. Decide whether gold keeps RESA rows (the current transform routes them to `detail_level = 'district'` in both eras to keep their natural codes queryable) and state rows (either drop or encode with a `district_code` sentinel/`NULL`). Both eras contain RESA rows; Era 1 just doesn't flag them separately.
- **District code is string, not zero-padded.** Values are bare integers like `624`, `644`, `7830611`. Treat as string to preserve leading characters where present and to avoid losing the `ALL` sentinel. Note: codes in the 7xxx–8xxx range are charter/state special entities, not traditional county districts.
- **District name drift.** District / charter names change spelling and suffix across years (e.g., `State Charter Schools- Coastal Plains High School` appears in Era 2 but not Era 1). Store name in the districts dimension, not the fact table, and key joins on `district_code`.
- **Constant columns to drop.** `#RPT_NAME`, `INSTN_NUMBER`, `INSTN_NAME` are constant in every row and add no information to the fact table.
- **GRADES_SERVED_DESC** exists only in Era 2 and is null for all RESA rows. Not a useful fact; either drop entirely or move to a districts-dimension attribute if it turns out to vary meaningfully across districts.
- **BENEFITS can be slightly negative** (2021-22 min = -191,629.60). Treat as valid data (likely refunds/adjustments), not as errors to null out.
- **SALARIES has one small negative** (-2,000.00) in 2023-24 — same treatment.
- **Tidy format.** CATEGORY is already a long-format row grain (3 rows per district). Keep it as a `fact_categorical` (staff category) rather than pivoting wide.
- **Row count per year.** 2011–2024 files have 618–747 rows: 180 standard districts (179 in 2018) + 16 RESAs + 9–52 seven-digit charters, × 3 categories, + 3 state rows. The RESA rows (48/year) are in every file 2011–2024, flagged `DOE OTHER` only in 2023–2024. The 2025 file has 612 rows: 180 standard districts + 23 charters, × 3, + 3 state rows.
- **No suppression.** Unlike most GOSA topics, this dataset has no `*` / `TFS` / `N/A` suppression markers, so numeric casting is lossless (2025 included).
- **2025 coverage change (added 2026-10-25).** The 2024-25 file publishes no RESA rows and no row for 29 of 2024's 52 single-school charters (list under "2024-25 file"); it adds no new entity. The transform needs no reading change (same columns; `DETAIL_LVL_DESC` values `District` / `State` already map), but three things must be scoped:
  - Any quality check or prose that pins "16 RESA codes every year" must be scoped to 2011–2024 (and should pin 0 RESA codes in 2025, so a revised 2025 file that restores them surfaces).
  - A district-level time series for the 29 charters ends in 2024, and a 2025 sum over all district rows is not comparable with 2024. Faithful to bronze: do not carry 2024 values forward or synthesize rows.
  - Prose that says the data covers "2011–2024", "14 files", or that Era 2 is "2023–2024" needs the new year. The state-row composition rule (2014 onward: state = sum of traditional 3-digit districts only) still holds in 2025, exactly.
- **Same entity set as the sibling finance file.** The 203 district entities in the 2025 file are exactly the district-detail entities of `revenues_and_expenditures_2025.csv` (the `k12_revenues` / `k12_expenditures` bronze), which shows the same RESA and charter drop. The two topics' contracts should describe the change the same way.
- **2025 has no negatives and no values above 100 %.** Prose that lists negative-value rows (2011, 2012, 2022 BENEFITS; 2024 SALARIES) stays correct; nothing to add for 2025.

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| LONG_SCHOOL_YEAR | fact_key | year | Parse trailing two-digit year to 4-digit int (e.g., `2023-24` → `2024`). |
| SCHOOL_DSTRCT_CD | fact_key | district_code | String, `zfill(3)`. `'ALL'` (state rollups) becomes NULL on state-detail rows. RESA rows (850–888; Era 2 `DOE OTHER`) are kept at district detail, as the approved transform does (the districts dimension types them `resa`); none exist in 2025. |
| SCHOOL_DSTRCT_NM | dimension_attribute | — | `district_name` in districts dimension. |
| INSTN_NUMBER | not_in_gold | — | Constant `'ALL'`; no school-level data in this topic. |
| INSTN_NAME | not_in_gold | — | Constant `'All Column Values'`. |
| #RPT_NAME | not_in_gold | — | Constant `'Salary_and_Benefits'` (Era 2 only). |
| DETAIL_LVL_DESC | not_in_gold | — | Era 2 only; used during transform to filter/partition rows, not retained in fact table (detail level is implicit from which rows survive filtering). |
| GRADES_SERVED_DESC | not_in_gold | — | Era 2 only; null for RESAs (2023–2024), near-constant for districts (one value on every 2025 row). Not a metric. |
| CATEGORY | fact_categorical | staff_category | Values: `general_administration`, `school_administration`, `teachers_and_paraprofessionals` (snake_case). |
| SALARIES | fact_metric | salaries | Float (dollars, `unit: currency`). Negatives preserved as-is. |
| BENEFITS | fact_metric | benefits | Float (dollars, `unit: currency`). Negatives preserved as-is. |
| SALARIES_AND_BENEFITS | fact_metric | salaries_and_benefits | Float (dollars, `unit: currency`; the key metric). Equal to SALARIES + BENEFITS. |
| `% Rev- GF/Title/Lottery` / REV__GF/TITLE/LOTTERY | fact_metric | pct_revenue_gf_title_lottery | Float, 0–100. Salaries+benefits as % of district GF/Title/Lottery revenue. |
| `% Rev- Total K-12` / REV__TOTAL_K_12 | fact_metric | pct_revenue_total_k12 | Float, 0–100. % of total K-12 revenue. |
| `% Exp- GF/Title/Lottery` / EXP__GF/TITLE/LOTTERY | fact_metric | pct_expense_gf_title_lottery | Float, 0–100. % of GF/Title/Lottery expenditures. |
| `% Exp-Total K-12` / EXP_TOTAL_K_12 | fact_metric | pct_expense_total_k12 | Float, 0–100. % of total K-12 expenditures. |

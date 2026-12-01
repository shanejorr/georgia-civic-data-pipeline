# educator_qualifications_inexperienced_teachers_leaders — Bronze Data Structure

## Overview

- Topic: educator_qualifications_inexperienced_teachers_leaders
- Source: gosa
- Files: 8 CSV files spanning 2018–2025
- Unreadable files: none
- Year representation: `LONG_SCHOOL_YEAR` column in format `YYYY-YY` (e.g., `2024-25`); school year spanning two calendar years
- Filename-to-data year offset: filename year = ending year of school year (e.g., file `2025` → data year `2024-25`; holds for every file 2018–2025)
- Detail levels: state, district, school
- Percentage scale: 0–100 (the `*_FTE_PCT` columns are integer percents; observed range 0 in 2018–2020 and 10–100 in 2021+ when not suppressed; the 2025 file carries one impossible cell, `120`, see ETL Considerations)
- Checksums generated: 2026-10-24

## Source Provenance

- **Publisher**: Governor's Office of Education and Workforce Strategy (GOEWS, formerly GOSA). Download page: https://goews.georgia.gov/dashboards-data-report-card/downloadable-data (`gosa.georgia.gov` redirects there).
- **2018–2024 files**
  - **Source URL**: https://gosa.georgia.gov/dashboards-data-report-card/downloadable-data (the GOSA Downloadable Data page, now the GOEWS page above)
  - **Retrieved**: unknown — predates provenance tracking
  - **Method**: manual download (assumed; not recorded at acquisition time)
  - On 2026-10-24 the held 2024 file was compared with the currently published 2023-24 file and matched (no revision).
- **2025 file** (`educator_qualifications_inexperienced_teachers_leaders_2025.csv`, school year 2024-25)
  - **Source URL**: https://download.gosa.ga.gov/2025/EDUCATOR_2024-25_Inexperienced_2026-02-19_00_31_49.csv (linked from the GOEWS download page)
  - **Retrieved**: 2026-10-24
  - **Method**: scripted fetch (curl) of the publisher's download link, read from the download page that day; renamed to this directory's `<topic>_<ending year>.csv` pattern

## File Checksums

Generated: 2026-10-24

| File | SHA-256 |
|------|---------|
| educator_qualifications_inexperienced_teachers_leaders_2018.csv | a747fd546acaa3942c9c4a692e5cd6da162554e8aa310581a9018a8eaeb02131 |
| educator_qualifications_inexperienced_teachers_leaders_2019.csv | f939905dcf355690874c374cda08b31b07746f27564dc4ad0754587088303029 |
| educator_qualifications_inexperienced_teachers_leaders_2020.csv | 2fb1dde66bc712311c72b3fd5f07faf65a76b50935f102e260441708bc8517f7 |
| educator_qualifications_inexperienced_teachers_leaders_2021.csv | 29b0ea7e26ec9853857ac3c5272c0d0226bfb7734a2f0db38143e0ee7669fe0c |
| educator_qualifications_inexperienced_teachers_leaders_2022.csv | d5470e5fe6aae84db3f5edad82fe44909ca025c1cd6ad07917c17a0cb68bb219 |
| educator_qualifications_inexperienced_teachers_leaders_2023.csv | 170a70b9efec3751bd700d100bc885a5e9fa008daa006175d410e46d347e703f |
| educator_qualifications_inexperienced_teachers_leaders_2024.csv | b2491c87bf522233c008ee3288c0a54658543d4b755098ef79e346069b21e463 |
| educator_qualifications_inexperienced_teachers_leaders_2025.csv | 652b5955d215de65032f06daed11caa6fb753648c17ac869624196ef297c847d |

## Summary

Reports the count and percentage of educator full-time equivalents (FTE) classified as **Inexperienced** at each Georgia public school, district, and state-wide. Inexperienced educators are those within the first few years of their career (the exact GOSA threshold is not documented in the CSV payload, but typically <3 years of experience). This dataset differs from the sibling `educator_qualifications_emergency_and_provisional_credentials` and `educator_qualifications_out_of_field_teachers` topics in two important ways: (1) it reports both **Teachers** and **Leaders** (principals/assistant principals), where the sibling topics only report Teachers, and (2) the Leaders workforce introduces two extra poverty-subgroup values (`Not Applicable` and `Unknown`) that never appear for Teachers. Each row provides the total FTE at the entity (or aggregate), the FTE of those educators who are Inexperienced, and that count expressed as an integer percentage of total FTE. The dataset is school-year-based (2017–18 through 2024–25).

## Measure-Family Assessment

- **Families found**: 1
- **Verdict**: SINGLE TOPIC (unchanged by the 2025 file, which carries the same three metric columns)

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | Educator FTE staffing at a school/district/state in a school year, split by Inexperienced status | `FTE`, `INEXPERIENCED_FTE` / `CATEGORY_FTE`, `INEXPERIENCED_FTE_PCT` / `CATEGORY_FTE_PCT` | `inexperienced_fte_rate` | — (no split) |

`inexperienced_fte` is the rate's numerator and `total_fte` its denominator (§2a metric components); all three describe the same staffing snapshot.

## Eras

### Era 1: 2023–2025

**Columns**: `#CATEGORY_DESC`, `LONG_SCHOOL_YEAR`, `SCHOOL_DSTRCT_NM`, `INSTN_NAME`, `LABEL_LVL_3_DESC`, `LABEL_LVL_2_DESC`, `FTE`, `CATEGORY_FTE`, `CATEGORY_FTE_PCT`

| Column | Description |
|--------|-------------|
| #CATEGORY_DESC | Qualification category being measured; constant `Inexperienced` in this topic |
| LONG_SCHOOL_YEAR | School year in format `YYYY-YY` (`2022-23`, `2023-24`, `2024-25`) |
| SCHOOL_DSTRCT_NM | District name; `State of Georgia` for state-level rows |
| INSTN_NAME | Institution name; `<District>- All Schools` for district aggregates; `All Georgia Schools` for state aggregates |
| LABEL_LVL_3_DESC | Workforce role: `Teachers` or `Leaders` |
| LABEL_LVL_2_DESC | Poverty subgroup: `Total`, `High Poverty`, `Low Poverty`, plus `Not Applicable` and `Unknown` (Leaders only) |
| FTE | Total educator FTE in the entity for the given role and poverty subgroup (numeric, may be `TFS`) |
| CATEGORY_FTE | Educator FTE classified as Inexperienced (numeric, may be `TFS`) |
| CATEGORY_FTE_PCT | `CATEGORY_FTE` as a percentage of `FTE`, integer 10–100 (numeric, may be `TFS`; one 2025 cell is `120`) |

The 2025 file has exactly the 2023–2024 column set (same names, same order), so it extends Era 1 with no column diff. Header unquoted, values double-quoted — same layout as 2024.

#### Sample Data (2025)

```
shape: (5, 9)
┌────────────────┬──────────────────┬──────────────────┬───────────────────────────────────┬──────────────────┬──────────────────┬──────┬──────────────┬──────────────────┐
│ #CATEGORY_DESC ┆ LONG_SCHOOL_YEAR ┆ SCHOOL_DSTRCT_NM ┆ INSTN_NAME                        ┆ LABEL_LVL_3_DESC ┆ LABEL_LVL_2_DESC ┆ FTE  ┆ CATEGORY_FTE ┆ CATEGORY_FTE_PCT │
╞════════════════╪══════════════════╪══════════════════╪═══════════════════════════════════╪══════════════════╪══════════════════╪══════╪══════════════╪══════════════════╡
│ Inexperienced  ┆ 2024-25          ┆ Richmond County  ┆ Garrett Elementary School         ┆ Leaders          ┆ Not Applicable   ┆ TFS  ┆ TFS          ┆ 20               │
│ Inexperienced  ┆ 2024-25          ┆ Muscogee County  ┆ Rigdon Road Elementary School     ┆ Teachers         ┆ High Poverty     ┆ 28   ┆ 15.5         ┆ 55               │
│ Inexperienced  ┆ 2024-25          ┆ Bulloch County   ┆ Langston Chapel Elementary School ┆ Teachers         ┆ Total            ┆ 41.7 ┆ 20           ┆ 48               │
│ Inexperienced  ┆ 2024-25          ┆ Muscogee County  ┆ Reese Road Leadership Academy     ┆ Teachers         ┆ High Poverty     ┆ 24   ┆ TFS          ┆ 29               │
│ Inexperienced  ┆ 2024-25          ┆ Clayton County   ┆ Edmonds Elementary School         ┆ Leaders          ┆ Low Poverty      ┆ TFS  ┆ TFS          ┆ TFS              │
└────────────────┴──────────────────┴──────────────────┴───────────────────────────────────┴──────────────────┴──────────────────┴──────┴──────────────┴──────────────────┘
```

#### Statistics (2025)

```
shape: (9, 10)
┌────────────┬────────────────┬──────────────────┬──────────────────┬─────────────────┬──────────────────┬──────────────────┬──────┬──────────────┬──────────────────┐
│ statistic  ┆ #CATEGORY_DESC ┆ LONG_SCHOOL_YEAR ┆ SCHOOL_DSTRCT_NM ┆ INSTN_NAME      ┆ LABEL_LVL_3_DESC ┆ LABEL_LVL_2_DESC ┆ FTE  ┆ CATEGORY_FTE ┆ CATEGORY_FTE_PCT │
╞════════════╪════════════════╪══════════════════╪══════════════════╪═════════════════╪══════════════════╪══════════════════╪══════╪══════════════╪══════════════════╡
│ count      ┆ 6862           ┆ 6862             ┆ 6862             ┆ 6862            ┆ 6862             ┆ 6862             ┆ 6862 ┆ 6862         ┆ 6862             │
│ null_count ┆ 0              ┆ 0                ┆ 0                ┆ 0               ┆ 0                ┆ 0                ┆ 0    ┆ 0            ┆ 0                │
│ min        ┆ Inexperienced  ┆ 2024-25          ┆ Appling County   ┆ A.I.M. Program  ┆ Leaders          ┆ High Poverty     ┆ 10   ┆ 10           ┆ 10               │
│ max        ┆ Inexperienced  ┆ 2024-25          ┆ Worth County     ┆ z_Alpha Academy ┆ Teachers         ┆ Unknown          ┆ TFS  ┆ TFS          ┆ TFS              │
└────────────┴────────────────┴──────────────────┴──────────────────┴─────────────────┴──────────────────┴──────────────────┴──────┴──────────────┴──────────────────┘
```

(`mean`/`std`/quartiles are `null` because every column reads as `Utf8` due to `TFS`. Numeric ranges after casting: `FTE` 10–112,105; `CATEGORY_FTE` 10–28,556; `CATEGORY_FTE_PCT` 10–120.)

#### Null Counts (2025)

All columns: 0 nulls.

#### Categorical Columns (2025)

| Column | Distinct Values |
|--------|----------------|
| #CATEGORY_DESC | `Inexperienced` (6,862) — constant |
| LONG_SCHOOL_YEAR | `2024-25` (6,862) |
| SCHOOL_DSTRCT_NM | 185 values: `State of Georgia` (6 rows), `Department of Juvenile` (39 rows, up from 18 in 2024), the generic placeholders `State Charter Schools ` (169 rows) and `State Charter Schools-` (37 rows), **new** `State Specialty School` (9 rows: Discovery Regional High School, Excelsior Village Academies, Rocky Creek Charter Academy), and the county/city districts |
| INSTN_NAME | 2,523 values: 2,342 distinct school-row names plus the `- All Schools` aggregates and `All Georgia Schools`. 159 names are new versus 2024 — 20+ Regional Youth Detention Centers and other Department of Juvenile programs, GNETS / alternative / virtual / pre-K programs, and renames (`Royston Elementary School` → `South Franklin Elementary School`, `Greene County Primary School` → `Greene County Elementary School`, `Centennial Place Academy (Charter)` → `Centennial Academy (Charter)`, `Terrell High School` → `Terrell County High School`, `Bishop Hall Charter School` → `Thomas County Academy`, …), plus two `z_`-prefixed Rockdale names (`Z_Open Campus`, `z_Alpha Academy`); 53 names from 2024 are gone |
| LABEL_LVL_3_DESC | `Teachers` (4,008), `Leaders` (2,854) — no new values |
| LABEL_LVL_2_DESC | `Total` (2,704), `High Poverty` (1,584), `Low Poverty` (1,303), `Not Applicable` (1,146), `Unknown` (125) — no new values, but `Unknown` grows from 7 rows to 125 and is no longer confined to `Department of Juvenile` (29 DJJ rows plus 96 Leaders rows at alternative / virtual / program schools in ~50 districts). Still Leaders-only and school-level only |

#### Suppression Markers (2025)

| Column | Non-Numeric Values |
|--------|-------------------|
| FTE | `TFS` (2,537 rows) |
| CATEGORY_FTE | `TFS` (2,986 rows) |
| CATEGORY_FTE_PCT | `TFS` (647 rows) |

No new markers: `TFS` is the only non-numeric value, the numeric floor is still 10, and there are no `0` values.

#### Sample Data (2024)

```
shape: (5, 9)
┌────────────────┬──────────────────┬──────────────────┬───────────────────────────────┬──────────────────┬──────────────────┬──────┬──────────────┬──────────────────┐
│ #CATEGORY_DESC ┆ LONG_SCHOOL_YEAR ┆ SCHOOL_DSTRCT_NM ┆ INSTN_NAME                    ┆ LABEL_LVL_3_DESC ┆ LABEL_LVL_2_DESC ┆ FTE  ┆ CATEGORY_FTE ┆ CATEGORY_FTE_PCT │
╞════════════════╪══════════════════╪══════════════════╪═══════════════════════════════╪══════════════════╪══════════════════╪══════╪══════════════╪══════════════════╡
│ Inexperienced  ┆ 2023-24          ┆ Gwinnett County  ┆ Mason Elementary School       ┆ Teachers         ┆ Low Poverty      ┆ 65.5 ┆ 33           ┆ 50               │
│ Inexperienced  ┆ 2023-24          ┆ Barrow County    ┆ Holsenbeck Elementary School  ┆ Teachers         ┆ Total            ┆ 58.2 ┆ 28.1         ┆ 48               │
│ Inexperienced  ┆ 2023-24          ┆ Houston County   ┆ Morningside Elementary School ┆ Teachers         ┆ Total            ┆ 34   ┆ 13           ┆ 38               │
│ Inexperienced  ┆ 2023-24          ┆ Gwinnett County  ┆ Chesney Elementary School     ┆ Teachers         ┆ Total            ┆ 73   ┆ 44.5         ┆ 61               │
│ Inexperienced  ┆ 2023-24          ┆ Coweta County    ┆ Arnall Middle School          ┆ Teachers         ┆ Total            ┆ 48   ┆ 19           ┆ 40               │
└────────────────┴──────────────────┴──────────────────┴───────────────────────────────┴──────────────────┴──────────────────┴──────┴──────────────┴──────────────────┘
```

#### Statistics (2024)

```
shape: (9, 10)
┌────────────┬────────────────┬──────────────────┬──────────────────┬──────────────────────────────┬──────────────────┬──────────────────┬──────┬──────────────┬──────────────────┐
│ statistic  ┆ #CATEGORY_DESC ┆ LONG_SCHOOL_YEAR ┆ SCHOOL_DSTRCT_NM ┆ INSTN_NAME                   ┆ LABEL_LVL_3_DESC ┆ LABEL_LVL_2_DESC ┆ FTE  ┆ CATEGORY_FTE ┆ CATEGORY_FTE_PCT │
╞════════════╪════════════════╪══════════════════╪══════════════════╪══════════════════════════════╪══════════════════╪══════════════════╪══════╪══════════════╪══════════════════╡
│ count      ┆ 6462           ┆ 6462             ┆ 6462             ┆ 6462                         ┆ 6462             ┆ 6462             ┆ 6462 ┆ 6462         ┆ 6462             │
│ null_count ┆ 0              ┆ 0                ┆ 0                ┆ 0                            ┆ 0                ┆ 0                ┆ 0    ┆ 0            ┆ 0                │
│ min        ┆ Inexperienced  ┆ 2023-24          ┆ Appling County   ┆ 7 Pillars Career Academy     ┆ Leaders          ┆ High Poverty     ┆ 10   ┆ 10           ┆ 10               │
│ max        ┆ Inexperienced  ┆ 2023-24          ┆ Worth County     ┆ iGrad Virtual Academy School ┆ Teachers         ┆ Unknown          ┆ TFS  ┆ TFS          ┆ TFS              │
└────────────┴────────────────┴──────────────────┴──────────────────┴──────────────────────────────┴──────────────────┴──────────────────┴──────┴──────────────┴──────────────────┘
```

(`mean`, `std`, and quartile rows are all `null` because every column is read as `Utf8` due to `TFS` suppression markers.)

#### Null Counts (2024)

```
shape: (1, 9)
All columns: 0 nulls
```

#### Categorical Columns (2024)

| Column | Distinct Values |
|--------|----------------|
| #CATEGORY_DESC | `Inexperienced` (6,462) — constant for this topic |
| LONG_SCHOOL_YEAR | `2023-24` (6,462) |
| SCHOOL_DSTRCT_NM | 184 values including `State of Georgia` (6 rows), `Department of Juvenile` (18 rows), and 182 actual districts |
| INSTN_NAME | 2,417 values: 2,236 individual schools plus aggregate names `<District>- All Schools` (one per district) and `All Georgia Schools` (6 state-level rows) |
| LABEL_LVL_3_DESC | `Teachers` (3,708), `Leaders` (2,754) |
| LABEL_LVL_2_DESC | `Total` (2,645), `High Poverty` (1,362), `Low Poverty` (1,303), `Not Applicable` (1,145, Leaders only), `Unknown` (7, Leaders at Department of Juvenile facilities) |

#### Suppression Markers (2024)

| Column | Non-Numeric Values |
|--------|-------------------|
| FTE | `TFS` (2,649 rows) |
| CATEGORY_FTE | `TFS` (3,096 rows) |
| CATEGORY_FTE_PCT | `TFS` (690 rows) |

`TFS` = "Too Few Students/Staff to report." Numeric values in all three columns are bounded below by 10 (the GOSA reporting floor); the `CATEGORY_FTE_PCT` column is an integer percent on a 0–100 scale.

### Era 2: 2018–2022

**Columns**: `LONG_SCHOOL_YEAR`, `SCHOOL_DSTRCT_NM`, `INSTN_NAME`, `LABEL_LVL_3_DESC`, `LABEL_LVL_2_DESC`, `FTE`, `INEXPERIENCED_FTE`, `INEXPERIENCED_FTE_PCT`

Same fact data as Era 1, but the qualification category is encoded directly in the **column name** (`INEXPERIENCED_FTE` / `INEXPERIENCED_FTE_PCT`) instead of a `#CATEGORY_DESC` row dimension. The leading `#CATEGORY_DESC` column does not exist in this era.

| Column | Description |
|--------|-------------|
| LONG_SCHOOL_YEAR | School year (`2017-18` through `2021-22`) |
| SCHOOL_DSTRCT_NM | District name; `State of Georgia` for state-level rows |
| INSTN_NAME | Institution name; `<District>- All Schools` for district aggregates; `All Georgia Schools` for state aggregates |
| LABEL_LVL_3_DESC | Workforce role: `Teachers` or `Leaders` |
| LABEL_LVL_2_DESC | Poverty subgroup: `Total`, `High Poverty`, `Low Poverty`, plus `Not Applicable` and `Unknown` (Leaders only) |
| FTE | Total educator FTE in the entity for the given role and poverty subgroup (numeric; `TFS` only in 2021–2022, true zeros in 2018–2020) |
| INEXPERIENCED_FTE | Educator FTE classified as Inexperienced (numeric; `TFS` only in 2021–2022, true zeros in 2018–2020) |
| INEXPERIENCED_FTE_PCT | `INEXPERIENCED_FTE` as a percentage of total `FTE`, integer 0–100 (numeric; `TFS` only in 2021–2022, true zeros in 2018–2020) |

#### Sample Data (2022 — representative)

```
shape: (5, 8)
┌──────────────────┬─────────────────────────┬──────────────────────────────────┬──────────────────┬──────────────────┬──────┬───────────────────┬───────────────────────┐
│ LONG_SCHOOL_YEAR ┆ SCHOOL_DSTRCT_NM        ┆ INSTN_NAME                       ┆ LABEL_LVL_3_DESC ┆ LABEL_LVL_2_DESC ┆ FTE  ┆ INEXPERIENCED_FTE ┆ INEXPERIENCED_FTE_PCT │
╞══════════════════╪═════════════════════════╪══════════════════════════════════╪══════════════════╪══════════════════╪══════╪═══════════════════╪═══════════════════════╡
│ 2021-22          ┆ Paulding County         ┆ Paulding County High School      ┆ Leaders          ┆ Not Applicable   ┆ TFS  ┆ TFS               ┆ 17                    │
│ 2021-22          ┆ Decatur County          ┆ Jones-Wheat Elementary School    ┆ Teachers         ┆ Total            ┆ 39.6 ┆ 15.6              ┆ 39                    │
│ 2021-22          ┆ Elbert County           ┆ Elbert County- All Schools       ┆ Leaders          ┆ Low Poverty      ┆ TFS  ┆ TFS               ┆ TFS                   │
│ 2021-22          ┆ Clarke County           ┆ Cleveland Road Elementary School ┆ Teachers         ┆ Total            ┆ 23.8 ┆ 10.8              ┆ 45                    │
│ 2021-22          ┆ Savannah-Chatham County ┆ Johnson High School              ┆ Leaders          ┆ Not Applicable   ┆ TFS  ┆ TFS               ┆ 57                    │
└──────────────────┴─────────────────────────┴──────────────────────────────────┴──────────────────┴──────────────────┴──────┴───────────────────┴───────────────────────┘
```

#### Statistics (2022 — representative)

```
shape: (9, 9)
┌────────────┬──────────────────┬──────────────────┬──────────────────────────────┬──────────────────┬──────────────────┬──────┬───────────────────┬───────────────────────┐
│ statistic  ┆ LONG_SCHOOL_YEAR ┆ SCHOOL_DSTRCT_NM ┆ INSTN_NAME                   ┆ LABEL_LVL_3_DESC ┆ LABEL_LVL_2_DESC ┆ FTE  ┆ INEXPERIENCED_FTE ┆ INEXPERIENCED_FTE_PCT │
╞════════════╪══════════════════╪══════════════════╪══════════════════════════════╪══════════════════╪══════════════════╪══════╪═══════════════════╪═══════════════════════╡
│ count      ┆ 6460             ┆ 6460             ┆ 6460                         ┆ 6460             ┆ 6460             ┆ 6460 ┆ 6460              ┆ 6460                  │
│ null_count ┆ 0                ┆ 0                ┆ 0                            ┆ 0                ┆ 0                ┆ 0    ┆ 0                 ┆ 0                     │
│ min        ┆ 2021-22          ┆ Appling County   ┆ 7 Pillars Career Academy     ┆ Leaders          ┆ High Poverty     ┆ 10   ┆ 10                ┆ 10                    │
│ max        ┆ 2021-22          ┆ Worth County     ┆ iGrad Virtual Academy School ┆ Teachers         ┆ Unknown          ┆ TFS  ┆ TFS               ┆ TFS                   │
└────────────┴──────────────────┴──────────────────┴──────────────────────────────┴──────────────────┴──────────────────┴──────┴───────────────────┴───────────────────────┘
```

(`mean`, `std`, and quartile rows are all `null` because every column is read as `Utf8` due to `TFS` suppression markers in 2021–2022. Even in 2018–2020 files where no suppression tokens are present, Polars can still infer `Utf8` for the FTE columns depending on the mixture of integer and decimal values.)

#### Null Counts (2022 — representative)

```
shape: (1, 8)
All columns: 0 nulls
```

#### Categorical Columns (2022 — representative)

| Column | Distinct Values |
|--------|----------------|
| LONG_SCHOOL_YEAR | `2021-22` (6,460) |
| SCHOOL_DSTRCT_NM | 222 values including `State of Georgia` (6 rows), `Department of Juvenile` (19 rows), and 220 actual districts |
| INSTN_NAME | 2,412 values: individual schools plus `<District>- All Schools` and `All Georgia Schools` aggregates |
| LABEL_LVL_3_DESC | `Teachers` (3,789), `Leaders` (2,671) |
| LABEL_LVL_2_DESC | `Total` (2,722), `High Poverty` (1,307), `Low Poverty` (1,284), `Not Applicable` (1,140, Leaders only), `Unknown` (7, Leaders only) |

#### Suppression Markers — `TFS` only in 2021–2022; 2018–2020 has true zeros instead

| Year | `FTE` non-numeric | `INEXPERIENCED_FTE` non-numeric | `INEXPERIENCED_FTE_PCT` non-numeric | `INEXPERIENCED_FTE` true zeros | `INEXPERIENCED_FTE_PCT` true zeros |
|------|-------------------|----------------------------------|--------------------------------------|--------------------------------|------------------------------------|
| 2018 | none | none | none | 723 rows | 723 rows |
| 2019 | none | none | none | 757 rows | 756 rows |
| 2020 | none | none | none | 765 rows | 765 rows |
| 2021 | `TFS` (2,585) | `TFS` (3,178) | `TFS` (884) | 0 rows | 0 rows |
| 2022 | `TFS` (2,597) | `TFS` (3,415) | `TFS` (957) | 0 rows | 0 rows |

In 2018–2020 the data appears to have been published **without small-cell suppression**: every numeric value is reported, with `0` used when no Inexperienced educators were present. Beginning with 2021, the GOSA reporting policy started masking values below 10 with the `TFS` token and the minimum reported numeric value jumps from `0` to `10`. This affects how `0` should be interpreted: in 2018–2020 it is a true zero; a 2021+ `TFS` cell could have been a true zero or any value 1–9 (information loss).

Note: `INEXPERIENCED_FTE` was reported as `CATEGORICAL` by the column-classification script for 2022 because >50% of rows carry the `TFS` marker (3,415 of 6,460 ≈ 53%). The sole non-numeric value across all years is still `TFS`, so treat it as a suppression marker in the transform regardless of how the heuristic classifies it.

#### Year-by-year row counts

| Year | School rows | District rows | State rows | Total | Distinct districts | Distinct schools |
|------|-------------|---------------|------------|-------|--------------------|------------------|
| 2018 | 5,678 | 711 | 6 | 6,395 | 207 | 2,184 |
| 2019 | 5,677 | 744 | 6 | 6,427 | 211 | 2,186 |
| 2020 | 5,683 | 746 | 6 | 6,435 | 215 | 2,184 |
| 2021 | 5,695 | 747 | 6 | 6,448 | 221 | 2,189 |
| 2022 | 5,703 | 751 | 6 | 6,460 | 219 | 2,192 |
| 2023 | 5,842 | 637 | 6 | 6,485 | 181 | 2,236 |
| 2024 | 5,712 | 744 | 6 | 6,462 | 180 | 2,236 |
| 2025 | 6,112 | 744 | 6 | 6,862 | 180 | 2,342 |

(Detail level here is the naive suffix test — `- All Schools` present → district — so the 52-char-truncated charter aggregates count as school rows; see ETL Considerations.)

State rows are always 6 per year (2 roles × 3 poverty subgroups: `Total`, `High Poverty`, `Low Poverty`). For Leaders, additional rows exist at the school/district level under `Not Applicable` and `Unknown` poverty values.

## ETL Considerations

- **Two column-name eras to harmonize.** Per era, the metric pair is:
  - Era 1 (2023–2025): `CATEGORY_FTE`, `CATEGORY_FTE_PCT` with `#CATEGORY_DESC = Inexperienced`
  - Era 2 (2018–2022): `INEXPERIENCED_FTE`, `INEXPERIENCED_FTE_PCT`

  Map both to a single gold metric pair (gold: `inexperienced_fte` and `inexperienced_fte_rate`). Unlike the sibling `educator_qualifications_emergency_and_provisional_credentials` topic, there is **no mislabeled-column era** here — the Era 2 column names accurately describe the metric.

- **`#CATEGORY_DESC` is constant in this topic.** It always equals `Inexperienced` in the 2023–2025 files. Do not propagate it as a fact_categorical column — drop it after verifying the constant.

- **Two values in `LABEL_LVL_3_DESC` — keep as a fact_categorical.** Unlike the parallel emergency/out-of-field topics (which are Teachers-only), this topic reports both `Teachers` and `Leaders`. Retain the role as a fact_categorical column (e.g., `role`) with values `teachers` and `leaders` (snake_case). This is critical — the row count is ~6,400, which is ~70% larger than the ~3,800 in emergency/out-of-field topics precisely because Leaders rows are included.

- **`LABEL_LVL_2_DESC` has five values, not three — `Not Applicable` and `Unknown` apply to Leaders only.** Teachers rows carry only `Total`, `High Poverty`, or `Low Poverty`. Leaders rows additionally carry `Not Applicable` (the dominant value — 1,137–1,145 rows per year, roughly one per school/district with Leaders data) and `Unknown` (6–7 rows per year, always associated with the `Department of Juvenile` district's youth-development-campus schools). Do not filter these out — they represent real coverage, especially `Not Applicable` which is the most common poverty value for Leaders. Normalize to `total`, `high_poverty`, `low_poverty`, `not_applicable`, `unknown`.

- **`LABEL_LVL_2_DESC` is a poverty subgroup, not a demographic.** Values are about school-poverty strata, not student demographics. This is a fact_categorical column (e.g., `poverty_subgroup`) — it does **not** map to the global demographics dimension.

- **No district or school codes in source.** GOSA only provides district name (`SCHOOL_DSTRCT_NM`) and institution name (`INSTN_NAME`). The transform must look up `district_code` and `school_code` from the education dimensions (`data/gold/education/_dimensions/districts.parquet` and `schools.parquet`) by name. Plan for unmatched names — the dimension build script reads from other GOSA topics that include codes; expect occasional mismatches for renamed schools or for `Department of Juvenile` facilities.

- **District-aggregate detection: `INSTN_NAME` contains `- All Schools`.** When `INSTN_NAME == "<District>- All Schools"` the row is a district aggregate (set `school_code = NULL`). Beware: the suffix uses a regular hyphen with a space before it (`- All Schools`), not a long dash, and the prefix exactly matches `SCHOOL_DSTRCT_NM`. The `str.contains(r'- All Schools')` pattern is reliable **only through 2022**. *(Amended 2026-06-11 with run evidence:)* the 2023–2025 files truncate `INSTN_NAME` at exactly 52 characters and truncate the charter-container district label to a generic placeholder (`"State Charter Schools "` / `"State Charter Schools-"`). For state-charter district aggregates this cuts the `- All Schools` suffix partially (e.g. `"State Charter Schools II- Atlanta Unbound Academy- A"`; 38 rows in 2023, 20 in 2024) or entirely, mid-entity-name (e.g. `"State Charter Schools II- Atlanta Heights Charter Sc"`, exactly 52 chars; 100 rows in 2023, 40 in 2024). A transform must repair both truncation classes before suffix-based detail-level detection or those district aggregates are misclassified as school rows.

- **State-aggregate detection: `SCHOOL_DSTRCT_NM == "State of Georgia"` AND `INSTN_NAME == "All Georgia Schools"`.** Set both `district_code` and `school_code` to NULL. Always 6 state rows per year (2 roles × 3 poverty subgroups — no `Not Applicable` or `Unknown` at the state level).

- **`TFS` suppression marker (2021–2025 only).** Convert `TFS` → NULL via `pl.col(...).cast(pl.Float64, strict=False)`. The numeric reporting floor is 10 (any actual value <10 is masked). This affects all three metric columns (`FTE`, `INEXPERIENCED_FTE`/`CATEGORY_FTE`, `INEXPERIENCED_FTE_PCT`/`CATEGORY_FTE_PCT`).

- **2018–2020 has no suppression — true zeros are present.** In `2018.csv`–`2020.csv`, values of `0` (in `INEXPERIENCED_FTE`) and `0` (in `INEXPERIENCED_FTE_PCT`) are real measurements: 723–765 rows per year reported zero Inexperienced educators. Do not coerce these zeros to NULL.

- **Percentage scale is 0–100.** `*_FTE_PCT` columns are integer percents (observed range: 0–100 in 2018–2020, 10–100 in 2021+). Per `data-cleaning-standards`, convert to 0–1 in gold by dividing by 100.

- **`FTE` is the subgroup-specific denominator, not always total.** When `LABEL_LVL_2_DESC = Total`, `FTE` is the total role FTE at the entity; when it is `High Poverty` or `Low Poverty` (or `Not Applicable` / `Unknown` for Leaders), `FTE` is the FTE in just that subgroup of schools/positions. Carry `FTE` in gold so consumers can recompute weighted aggregates.

- **Duplicate rows exist in 2023, 2024 and 2025** (2025: the Genesis pairs only — see "New with the 2025 file"). In each of those two years, multiple rows share the same `(LONG_SCHOOL_YEAR, SCHOOL_DSTRCT_NM, INSTN_NAME, LABEL_LVL_3_DESC, LABEL_LVL_2_DESC)` key (`State Charter Schools II- Genesis Innovation Academy` in both years, and `State Charter Schools- Utopian Academy for the Arts ` in 2024). *(Amended 2026-06-11 with run evidence:)* these are NOT same-entity republications — each is a 52-char `INSTN_NAME` truncation that erases the distinguisher between two sister charter campuses (Genesis Boys/Girls; Utopian main/Trilith), collapsing two physical entities onto one bronze key. The affected groups are: 2023 Genesis Leaders/Total (`TFS/TFS/100` vs `TFS/TFS/TFS`) **and** 2023 Genesis Teachers/Total (`31.1/23.1/74` vs `29.6/17.6/60` — non-TFS, contradicting the earlier claim that all affected rows are Leaders with `FTE = TFS`); 2024 Genesis Leaders/Total (`TFS/TFS/100` vs `TFS/TFS/TFS`); 2024 Utopian Leaders/Total (`TFS/TFS/100` vs `TFS/TFS/100`, identical). Because each colliding pair belongs to two different campuses whose bare school-name rows carry the faithful per-campus values, preserving both under one arbitrarily-bound district key would double-count — the transform drops the distinguisher-erased Genesis aggregates and lets the identical Utopian pair collapse via dedup.

- **`Department of Juvenile` is a district.** 18–19 rows per year in 2018–2024 (39 in 2025, when the Regional Youth Detention Centers and other DJJ programs appear) come from the `Department of Juvenile` district (Georgia Department of Juvenile Justice schools). Through 2024 its Leaders rows were the near-sole source of `LABEL_LVL_2_DESC = Unknown`; in 2025 `Unknown` also appears on 96 Leaders rows in ~50 other districts. Ensure the district lookup handles this non-county-named district.

- **No nulls in any source column.** All cells are populated; suppression is encoded with the `TFS` string (2021+), and absence of the metric in pre-2021 is encoded with `0`.

### New with the 2025 file (school year 2024-25, added 2026-10-24)

- **Same era, no new categorical values.** Column set, `#CATEGORY_DESC`, role and poverty-subgroup vocabularies, and the `TFS` marker are unchanged; extend Era 1 to 2023–2025.
- **The placeholder charter labels are back on Teachers rows.** 2024 published no state-charter Teachers rows at all (only 112 Leaders rows under the generic placeholders; the sibling 2024 files have no charter rows, and the 2024 state Teachers total equals the district sum, so 2024 state Teachers figures exclude the ~2,000 charter teacher FTE that 2023 and 2025 include). 2025 returns to the 2023 pattern: 206 rows sit under `State Charter Schools ` / `State Charter Schools-` (87 Leaders, 119 Teachers), mixing bare school-name rows with 52-char-truncated district aggregates. Of the 75 truncated charter-prefixed aggregates, 32 have the cut inside `- All Schools` (suffix restoration) and 43 inside the entity name (hybrid rescue).
- **Dimension change that interacts with the placeholders.** Since the 2026-10-24 dim rebuild, district 782 (the 3-digit state-charter umbrella) is named `State Charter Schools`, so a placeholder label whose trailing space/dash is stripped would exact-match the umbrella and a `State Charter Schools- <entity>` truncation would reverse-prefix-match it. The shared resolver (`_educator_lookups.py`) must refuse both, otherwise bare charter school rows bind to the `(782, xxxx)` umbrella twins and the documented placeholder/source-gap drops stop firing (guards added 2026-10-24; earlier years re-verified identical).
- **Genesis truncation duplicates, 2025.** `State Charter Schools II- Genesis Innovation Academy` (52 chars, under `State Charter Schools `) appears twice each for Leaders/High Poverty (`30.4/20.2/66` vs `29.1/11.7/40`), Leaders/Total (same pairs) and Teachers/Total (`27.9/17.7/63` vs `26.4/TFS/37`) — the Boys and Girls campuses with the distinguisher cut off, as in 2023–2024. The bare `Genesis Innovation Academy for Boys` / `for Girls` rows carry the per-campus values; the existing force-drop handles the aggregates. Leaders/High Poverty is a new stratum for these collisions.
- **One impossible percent.** `Forsyth County / Gateway Academy / Leaders / Unknown` has `CATEGORY_FTE_PCT = 120` (FTEs `TFS`). The schools dimension and certified_personnel 2024-25 both carry two Forsyth "Gateway Academy" codes (6002, 6501), each with administrators, so the row cannot be attributed; it is a documented source gap (dropped before the percent matters). If it were ever kept, §4b requires NULLing the 120.
- **Unresolvable / ambiguous new names (2025).** `Clayton County / Charles R. Drew High School`: the dim has the name at 0110 (inactive) and 0115 (active); certified_personnel 2024-25 lists both, but 0110 has no grades, teachers or administrators, so the rows are 0115's (pinned in `MANUAL_SCHOOL_CODE_PINS`). `Jenkins County / Virtual Preparatory Academy of GA @ Jenkins` matches the dim's 35-char cut `Virtual Preparatory Academy Of Ga A` (682/0202) only through an alias (`@` vs `A`). `Department of Juvenile / Georgia Preparatory Academy Online` (one all-`TFS` Leaders row) has no dim entry: source gap.
- **New `State Specialty School` district label.** Its three schools resolve by school name to their own charter codes (7820620, 7830648, 7830649); no district-aggregate rows are published under the label.
- **Rate reconciliation still holds.** Where `FTE ≥ 10`, `|CATEGORY_FTE / FTE − PCT/100| ≤ 0.09` (max 0.09, Utopian Academy for the Arts High School 10/10/91); 33 rows deviate by more than 0.05 (all small charters/programs where FTE equals the category FTE but the percent is 91–98). Two rows have `CATEGORY_FTE > FTE` by ≤ 0.1 (rounding, within the existing 0.15 tolerance).
- **State totals 2025.** Teachers Total FTE 112,105 (28,556 inexperienced, 25%); Leaders Total 6,964.1 (2,800.4, 40%). The Teachers `FTE` matches the sibling emergency/out-of-field files exactly.
- **2025 district-level Leaders rows are not Leaders (publisher fault; found by the transform run, verified 2026-10-24).** Every district aggregate's Leaders `FTE` is 1.02–1.64× the same district's Teachers `FTE` (2018–2024: 0.002–0.27×): e.g. Gwinnett County Leaders/Total 12,974.4 vs Teachers 11,980.2 (2024: 742.1 vs 11,982.9), Appling 269.1 vs 233.9 (2024: 11.0 vs 259.6). District Leaders/Total rows sum to ~123,586 against the state Leaders/Total row of 6,964.1, and their percents track the Teachers percents. The 2025 state Leaders rows and the school-level Leaders rows (e.g. Gwinnett's 143 school Leaders rows sum to 127.2 FTE) look normal. The district Leaders cells appear to describe all educators, not leaders; the transform NULLs all three metrics on those rows (§4b, rows kept).

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| #CATEGORY_DESC | not_in_gold | — | Era 1 only; constant `Inexperienced`; verify and drop |
| LONG_SCHOOL_YEAR | fact_key | year | Convert `YYYY-YY` → ending calendar year as `pl.Int32` (e.g., `2023-24` → `2024`) |
| SCHOOL_DSTRCT_NM | fact_key (lookup source) | district_code | Lookup `district_code` in `districts.parquet` by `district_name`; NULL for state-level rows where `SCHOOL_DSTRCT_NM = "State of Georgia"` |
| SCHOOL_DSTRCT_NM | dimension_attribute | — | Already represented in `districts.district_name` |
| INSTN_NAME | fact_key (lookup source) | school_code | Lookup `school_code` in `schools.parquet` by `(district_code, school_name)`; NULL for district-aggregate rows (`<District>- All Schools`) and state-level rows (`All Georgia Schools`) |
| INSTN_NAME | dimension_attribute | — | Already represented in `schools.school_name` |
| LABEL_LVL_3_DESC | fact_categorical | role | Values `teachers`, `leaders` (snake_case the source labels); critical for this topic — unlike sibling emergency/out-of-field topics, Leaders data is included |
| LABEL_LVL_2_DESC | fact_categorical | poverty_subgroup | Values `total`, `high_poverty`, `low_poverty`, `not_applicable` (Leaders only), `unknown` (Leaders only); not a global demographic |
| FTE | fact_metric | total_fte | Total role FTE in the entity/subgroup; `TFS` → NULL; cast to `pl.Float64` |
| INEXPERIENCED_FTE / CATEGORY_FTE | fact_metric | inexperienced_fte | Unified Inexperienced-educator FTE count across both eras; `TFS` → NULL; cast to `pl.Float64`; preserve true `0` values from 2018–2020 |
| INEXPERIENCED_FTE_PCT / CATEGORY_FTE_PCT | fact_metric | inexperienced_fte_rate | Unified Inexperienced-educator percentage across both eras (key metric); `TFS` → NULL; cast to `pl.Float64`; divide by 100 to put on 0–1 scale per `data-cleaning-standards`; NULL any value > 100 (§4b; one 2025 cell) |

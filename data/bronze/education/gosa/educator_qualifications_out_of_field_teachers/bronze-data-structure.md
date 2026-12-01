# educator_qualifications_out_of_field_teachers — Bronze Data Structure

## Overview

- Topic: educator_qualifications_out_of_field_teachers
- Source: gosa
- Files: 8 CSV files spanning 2018–2025
- Unreadable files: none
- Year representation: `LONG_SCHOOL_YEAR` column in format `YYYY-YY` (e.g., `2024-25`); school year spanning two calendar years
- Filename-to-data year offset: filename year = ending calendar year of the school year (e.g., file `2025.csv` → school year `2024-25`, ending calendar year 2025; holds for every file 2018–2025)
- Detail levels: state, district, school
- Percentage scale: 0–100 (`OUTOFFIELD_FTE_PCT` / `CATEGORY_FTE_PCT`); values are stored as integers (rounded to whole percent)
- Checksums generated: 2026-10-24

## Source Provenance

- **Publisher**: Governor's Office of Education and Workforce Strategy (GOEWS, formerly GOSA). Download page: https://goews.georgia.gov/dashboards-data-report-card/downloadable-data (`gosa.georgia.gov` redirects there).
- **2018–2024 files**
  - **Source URL**: https://gosa.georgia.gov/dashboards-data-report-card/downloadable-data (the GOSA Downloadable Data page, now the GOEWS page above)
  - **Retrieved**: unknown — predates provenance tracking
  - **Method**: manual download (assumed; not recorded at acquisition time)
  - On 2026-10-24 the held 2024 file was compared with the currently published 2023-24 file and matched (no revision).
- **2025 file** (`educator_qualifications_out_of_field_teachers_2025.csv`, school year 2024-25)
  - **Source URL**: https://download.gosa.ga.gov/2025/EDUCATOR_2024-25_Out_of_Field_2026-02-19_00_31_49.csv (linked from the GOEWS download page)
  - **Retrieved**: 2026-10-24
  - **Method**: scripted fetch (curl) of the publisher's download link, read from the download page that day; renamed to this directory's `<topic>_<ending year>.csv` pattern

## File Checksums

Generated: 2026-10-24

| File | SHA-256 |
|------|---------|
| educator_qualifications_out_of_field_teachers_2018.csv | 985661ade2a1a732a18c2fd34bca2591f27e3bf00489a7d8c6f12b88afe62f93 |
| educator_qualifications_out_of_field_teachers_2019.csv | b0c2b309f65b826eb2515caf80507bd2ce939406cdc9351605485295e5847d09 |
| educator_qualifications_out_of_field_teachers_2020.csv | 630ebd98fc064987361d70a6274fafd46976b3ed5c9c1f4bee23a1e2671de2b5 |
| educator_qualifications_out_of_field_teachers_2021.csv | f07a21ba04c35ee697ddc68bd6834ec106c9698720c379302f7bae78ab34fdb5 |
| educator_qualifications_out_of_field_teachers_2022.csv | 638e07ac9e204a12d882fbcd71852918436356f27772690b253a9e9147face44 |
| educator_qualifications_out_of_field_teachers_2023.csv | 51bbf9379f74a487037f2b84a64567525c7304ba37d3181527c59538a7114c28 |
| educator_qualifications_out_of_field_teachers_2024.csv | 7f7f914e47d3a49e1ac978ce286f10ee8994a2438175f6a1b70f872cc8ba55f0 |
| educator_qualifications_out_of_field_teachers_2025.csv | 4af93303fdac005dc38306ec5b8dd07fd9dbd406cab02a4a92c7ce0795f54cfb |

## Summary

Tracks the count and percentage of teacher full-time equivalents (FTE) teaching **out of field** (i.e., assigned to a subject for which they are not certified) at each Georgia public school, district, and at the state level. Each row reports a total teacher FTE alongside an out-of-field FTE count and an integer 0–100 out-of-field percentage, broken down by school **poverty band** (Total, High Poverty, Low Poverty). The suppression marker `TFS` ("Too Few to Show") is used heavily — most school-level out-of-field counts and percentages are suppressed for privacy. School years 2017–18 through 2024–25.

## Measure-Family Assessment

- **Families found**: 1
- **Verdict**: SINGLE TOPIC (unchanged by the 2025 file, which carries the same three metric columns)

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | Teacher FTE staffing at a school/district/state in a school year, split by out-of-field assignment | `FTE`, `OUTOFFIELD_FTE` / `CATEGORY_FTE`, `OUTOFFIELD_FTE_PCT` / `CATEGORY_FTE_PCT` | `out_of_field_fte_rate` | — (no split) |

`out_of_field_fte` is the rate's numerator and `total_fte` its denominator (§2a metric components).

## Eras

### Era 1: 2023–2025

**Columns**: `#CATEGORY_DESC`, `LONG_SCHOOL_YEAR`, `SCHOOL_DSTRCT_NM`, `INSTN_NAME`, `LABEL_LVL_3_DESC`, `LABEL_LVL_2_DESC`, `FTE`, `CATEGORY_FTE`, `CATEGORY_FTE_PCT`

| Column | Description |
|--------|-------------|
| #CATEGORY_DESC | Category descriptor; constant value `Out_of_Field` for this topic. Leading `#` is part of the column name as published by GOSA. |
| LONG_SCHOOL_YEAR | School year in format `YYYY-YY` (`2022-23`, `2023-24`, `2024-25`) |
| SCHOOL_DSTRCT_NM | District name (e.g., `Fulton County`, `Atlanta Public Schools`); `State of Georgia` for state-level rows. The 2023 and 2025 files (not 2024) also carry truncated placeholder labels `State Charter Schools ` / `State Charter Schools-`, and 2023–2025 carry the 22-char truncation `Department of Juvenile` — see the year-over-year note below. |
| INSTN_NAME | Institution name; `All Georgia Schools` for state-level rows; `{District Name}- All Schools` for district-level aggregate rows |
| LABEL_LVL_3_DESC | Personnel level; constant value `Teachers` |
| LABEL_LVL_2_DESC | Poverty band: `Total`, `High Poverty`, `Low Poverty` |
| FTE | Total teacher FTE at the row's level/poverty band; numeric with `TFS` suppression |
| CATEGORY_FTE | Out-of-field teacher FTE (renamed from `OUTOFFIELD_FTE` in earlier eras); numeric with `TFS` suppression |
| CATEGORY_FTE_PCT | Out-of-field FTE as a percentage of total FTE (renamed from `OUTOFFIELD_FTE_PCT`); integer 0–100; numeric with `TFS` suppression |

The 2025 file has exactly the 2023–2024 column set (same names, same order), so it extends Era 1 with no column diff. Header unquoted, values double-quoted — same layout as 2024.

#### Sample Data (2025)

```
shape: (5, 9)
┌────────────────┬──────────────────┬──────────────────┬───────────────────────────────┬──────────────────┬──────────────────┬──────┬──────────────┬──────────────────┐
│ #CATEGORY_DESC ┆ LONG_SCHOOL_YEAR ┆ SCHOOL_DSTRCT_NM ┆ INSTN_NAME                    ┆ LABEL_LVL_3_DESC ┆ LABEL_LVL_2_DESC ┆ FTE  ┆ CATEGORY_FTE ┆ CATEGORY_FTE_PCT │
╞════════════════╪══════════════════╪══════════════════╪═══════════════════════════════╪══════════════════╪══════════════════╪══════╪══════════════╪══════════════════╡
│ Out_of_Field   ┆ 2024-25          ┆ Randolph County  ┆ Randolph County Middle School ┆ Teachers         ┆ Total            ┆ TFS  ┆ TFS          ┆ 14               │
│ Out_of_Field   ┆ 2024-25          ┆ Muscogee County  ┆ Key Elementary School         ┆ Teachers         ┆ High Poverty     ┆ 19.8 ┆ TFS          ┆ TFS              │
│ Out_of_Field   ┆ 2024-25          ┆ Bulloch County   ┆ Langston Chapel Middle School ┆ Teachers         ┆ Total            ┆ 51.5 ┆ 13.7         ┆ 27               │
│ Out_of_Field   ┆ 2024-25          ┆ Muscogee County  ┆ Kendrick High School          ┆ Teachers         ┆ High Poverty     ┆ 55.2 ┆ 23.8         ┆ 43               │
│ Out_of_Field   ┆ 2024-25          ┆ Clayton County   ┆ Edmonds Elementary School     ┆ Teachers         ┆ High Poverty     ┆ 30   ┆ TFS          ┆ 14               │
└────────────────┴──────────────────┴──────────────────┴───────────────────────────────┴──────────────────┴──────────────────┴──────┴──────────────┴──────────────────┘
```

#### Statistics (2025)

| Statistic | Value |
|-----------|-------|
| rows | 4,008 (0 nulls in every column) |
| `INSTN_NAME` min / max | `A.L. Burruss Elementary School` / `iGrad Virtual Academy School` |
| `FTE` (numeric cast) | 10 – 112,105 |
| `CATEGORY_FTE` (numeric cast) | 10 – 12,234.5 |
| `CATEGORY_FTE_PCT` (numeric cast) | 10 – 97 |

#### Categorical Columns (2025)

| Column | Distinct Values |
|--------|----------------|
| #CATEGORY_DESC | `Out_of_Field` (4,008) — constant |
| LONG_SCHOOL_YEAR | `2024-25` (4,008) |
| SCHOOL_DSTRCT_NM | 185 values: `State of Georgia` (3 rows), `Department of Juvenile` (10), the generic placeholders `State Charter Schools ` (97) and `State Charter Schools-` (22), **new** `State Specialty School` (6), plus the county/city districts |
| INSTN_NAME | 2,399 values (2,218 distinct school-row names); 113 new versus 2024 (mostly state-charter names now under the placeholder labels, plus school renames), 39 gone |
| LABEL_LVL_3_DESC | `Teachers` (4,008) — constant |
| LABEL_LVL_2_DESC | `Total` (2,500), `High Poverty` (865), `Low Poverty` (643) — no new values |

#### Suppression Markers (2025)

| Column | Non-Numeric Values |
|--------|-------------------|
| FTE | `TFS` (130 rows) |
| CATEGORY_FTE | `TFS` (3,230 rows) |
| CATEGORY_FTE_PCT | `TFS` (2,340 rows) |

No new markers; numeric floor still 10; no `0` values.

#### Sample Data (2024 representative)

```
shape: (5, 9)
┌────────────────┬──────────────────┬───────────────────────┬──────────────────────────────────────────────────────┬──────────────────┬──────────────────┬───────┬──────────────┬──────────────────┐
│ #CATEGORY_DESC ┆ LONG_SCHOOL_YEAR ┆ SCHOOL_DSTRCT_NM      ┆ INSTN_NAME                                           ┆ LABEL_LVL_3_DESC ┆ LABEL_LVL_2_DESC ┆ FTE   ┆ CATEGORY_FTE ┆ CATEGORY_FTE_PCT │
╞════════════════╪══════════════════╪═══════════════════════╪══════════════════════════════════════════════════════╪══════════════════╪══════════════════╪═══════╪══════════════╪══════════════════╡
│ Out_of_Field   ┆ 2023-24          ┆ Peach County          ┆ Hunt Elementary School                               ┆ Teachers         ┆ Total            ┆ 42.5  ┆ TFS          ┆ 11               │
│ Out_of_Field   ┆ 2023-24          ┆ Dalton Public Schools ┆ Dalton Public Schools- All Schools                   ┆ Teachers         ┆ High Poverty     ┆ 276.1 ┆ TFS          ┆ TFS              │
│ Out_of_Field   ┆ 2023-24          ┆ White County          ┆ Tesnatee Gap Elementary (Old White Co. Intermediate) ┆ Teachers         ┆ Total            ┆ 34.3  ┆ TFS          ┆ TFS              │
│ Out_of_Field   ┆ 2023-24          ┆ Jones County          ┆ Gray Station Middle School                           ┆ Teachers         ┆ Total            ┆ 48.6  ┆ TFS          ┆ TFS              │
│ Out_of_Field   ┆ 2023-24          ┆ Oconee County         ┆ Malcom Bridge Elementary School                      ┆ Teachers         ┆ Low Poverty      ┆ 45    ┆ TFS          ┆ TFS              │
└────────────────┴──────────────────┴───────────────────────┴──────────────────────────────────────────────────────┴──────────────────┴──────────────────┴───────┴──────────────┴──────────────────┘
```

#### Statistics (2024 representative, numeric cast)

```
shape: (9, 10)
┌────────────┬────────────────┬──────────────────┬──────────────────┬──────────────────────────────┬──────────────────┬──────────────────┬─────────────┬──────────────┬──────────────────┐
│ statistic  ┆ #CATEGORY_DESC ┆ LONG_SCHOOL_YEAR ┆ SCHOOL_DSTRCT_NM ┆ INSTN_NAME                   ┆ LABEL_LVL_3_DESC ┆ LABEL_LVL_2_DESC ┆ FTE         ┆ CATEGORY_FTE ┆ CATEGORY_FTE_PCT │
╞════════════╪════════════════╪══════════════════╪══════════════════╪══════════════════════════════╪══════════════════╪══════════════════╪═════════════╪══════════════╪══════════════════╡
│ count      ┆ 3708           ┆ 3708             ┆ 3708             ┆ 3708                         ┆ 3708             ┆ 3708             ┆ 3613.0      ┆ 836.0        ┆ 1627.0           │
│ null_count ┆ 0              ┆ 0                ┆ 0                ┆ 0                            ┆ 0                ┆ 0                ┆ 95.0        ┆ 2872.0       ┆ 2081.0           │
│ mean       ┆ null           ┆ null             ┆ null             ┆ null                         ┆ null             ┆ null             ┆ 142.296928  ┆ 59.735167    ┆ 22.906577        │
│ std        ┆ null           ┆ null             ┆ null             ┆ null                         ┆ null             ┆ null             ┆ 2044.687724 ┆ 494.450383   ┆ 14.328508        │
│ min        ┆ Out_of_Field   ┆ 2023-24          ┆ Appling County   ┆ 7 Pillars Career Academy     ┆ Teachers         ┆ High Poverty     ┆ 10.0        ┆ 10.0         ┆ 10.0             │
│ 25%        ┆ null           ┆ null             ┆ null             ┆ null                         ┆ null             ┆ null             ┆ 35.3        ┆ 12.9         ┆ 13.0             │
│ 50%        ┆ null           ┆ null             ┆ null             ┆ null                         ┆ null             ┆ null             ┆ 47.8        ┆ 17.0         ┆ 19.0             │
│ 75%        ┆ null           ┆ null             ┆ null             ┆ null                         ┆ null             ┆ null             ┆ 68.0        ┆ 24.5         ┆ 27.0             │
│ max        ┆ Out_of_Field   ┆ 2023-24          ┆ Worth County     ┆ iGrad Virtual Academy School ┆ Teachers         ┆ Total            ┆ 113554.9    ┆ 13214.8      ┆ 98.0             │
└────────────┴────────────────┴──────────────────┴──────────────────┴──────────────────────────────┴──────────────────┴──────────────────┴─────────────┴──────────────┴──────────────────┘
```

(Source CSV columns are all read as strings to preserve `TFS` markers; the above table is produced after casting `FTE`, `CATEGORY_FTE`, `CATEGORY_FTE_PCT` to `Float64` with `strict=False` so that `TFS` becomes null. The raw string-typed `describe()` shows min/max as `10` and `TFS` respectively with mean/std/quartiles null.)

#### Null Counts (2024 representative)

```
shape: (1, 9)
┌────────────────┬──────────────────┬──────────────────┬────────────┬──────────────────┬──────────────────┬─────┬──────────────┬──────────────────┐
│ #CATEGORY_DESC ┆ LONG_SCHOOL_YEAR ┆ SCHOOL_DSTRCT_NM ┆ INSTN_NAME ┆ LABEL_LVL_3_DESC ┆ LABEL_LVL_2_DESC ┆ FTE ┆ CATEGORY_FTE ┆ CATEGORY_FTE_PCT │
╞════════════════╪══════════════════╪══════════════════╪════════════╪══════════════════╪══════════════════╪═════╪══════════════╪══════════════════╡
│ 0              ┆ 0                ┆ 0                ┆ 0          ┆ 0                ┆ 0                ┆ 0   ┆ 0            ┆ 0                │
└────────────────┴──────────────────┴──────────────────┴────────────┴──────────────────┴──────────────────┴─────┴──────────────┴──────────────────┘
```

No nulls in any column; all missing values are encoded as the string `TFS` in the three numeric columns.

#### Categorical Columns (2024 representative)

| Column | Distinct Values |
|--------|----------------|
| #CATEGORY_DESC | `Out_of_Field` (3,708) |
| LONG_SCHOOL_YEAR | `2023-24` (3,708) |
| SCHOOL_DSTRCT_NM | 182 values — county/city districts plus `State of Georgia` for the state aggregate |
| INSTN_NAME | 2,325 values — school names plus `All Georgia Schools` (state) and `{District}- All Schools` (district aggregates) |
| LABEL_LVL_3_DESC | `Teachers` (3,708) |
| LABEL_LVL_2_DESC | `Total` (2,426), `High Poverty` (660), `Low Poverty` (622) |

#### Suppression Markers (2024 representative)

| Column | Non-Numeric Values |
|--------|-------------------|
| FTE | `TFS` (95 occurrences, ~2.6% of rows) |
| CATEGORY_FTE | `TFS` (2,872 occurrences, ~77% of rows) |
| CATEGORY_FTE_PCT | `TFS` (2,081 occurrences, ~56% of rows) |

### Era 2: 2018–2022

**Columns**: `LONG_SCHOOL_YEAR`, `SCHOOL_DSTRCT_NM`, `INSTN_NAME`, `LABEL_LVL_3_DESC`, `LABEL_LVL_2_DESC`, `FTE`, `OUTOFFIELD_FTE`, `OUTOFFIELD_FTE_PCT`

Same semantic content as Era 1, but **without** the `#CATEGORY_DESC` column and with the metric columns named `OUTOFFIELD_FTE` / `OUTOFFIELD_FTE_PCT` (rather than `CATEGORY_FTE` / `CATEGORY_FTE_PCT`). Same measures — only the column names changed.

| Column | Description |
|--------|-------------|
| LONG_SCHOOL_YEAR | School year in format `YYYY-YY` (e.g., `2021-22`) |
| SCHOOL_DSTRCT_NM | District name; `State of Georgia` for state-level rows. 2018–2022 files also include special charter/state-school aggregator categories (e.g., `State Charter Schools- Georgia Connections Academy`, `State Charter Schools II- Academy For Classical Education`) that do NOT appear in 2023–2024. |
| INSTN_NAME | Institution name; `All Georgia Schools` for state-level rows; `{District Name}- All Schools` for district-level aggregate rows |
| LABEL_LVL_3_DESC | Personnel level; constant value `Teachers` |
| LABEL_LVL_2_DESC | Poverty band: `Total`, `High Poverty`, `Low Poverty` |
| FTE | Total teacher FTE; numeric with `TFS` suppression (2018–2021 files contain **zero** `TFS` markers in any column — verified by direct count; `TFS` first appears in the 2022 file: FTE 119, OUTOFFIELD_FTE 3,343, OUTOFFIELD_FTE_PCT 2,805 occurrences) |
| OUTOFFIELD_FTE | Out-of-field teacher FTE; numeric with `TFS` suppression |
| OUTOFFIELD_FTE_PCT | Out-of-field FTE as percentage of total FTE; integer 0–100; numeric with `TFS` suppression |

#### Sample Data (2022 representative)

```
shape: (5, 8)
┌──────────────────┬──────────────────┬──────────────────────────────┬──────────────────┬──────────────────┬───────┬────────────────┬────────────────────┐
│ LONG_SCHOOL_YEAR ┆ SCHOOL_DSTRCT_NM ┆ INSTN_NAME                   ┆ LABEL_LVL_3_DESC ┆ LABEL_LVL_2_DESC ┆ FTE   ┆ OUTOFFIELD_FTE ┆ OUTOFFIELD_FTE_PCT │
╞══════════════════╪══════════════════╪══════════════════════════════╪══════════════════╪══════════════════╪═══════╪════════════════╪════════════════════╡
│ 2021-22          ┆ Richmond County  ┆ Josey High School            ┆ Teachers         ┆ Total            ┆ 34.8  ┆ 12.3           ┆ 35                 │
│ 2021-22          ┆ Dawson County    ┆ Dawson County- All Schools   ┆ Teachers         ┆ Total            ┆ 231.4 ┆ TFS            ┆ TFS                │
│ 2021-22          ┆ Whitfield County ┆ Cedar Ridge Elementary       ┆ Teachers         ┆ Total            ┆ 26    ┆ TFS            ┆ TFS                │
│ 2021-22          ┆ Marion County    ┆ L. K. Moss Elementary School ┆ Teachers         ┆ Total            ┆ 36.4  ┆ TFS            ┆ TFS                │
│ 2021-22          ┆ Putnam County    ┆ Putnam County Middle School  ┆ Teachers         ┆ High Poverty     ┆ 54    ┆ TFS            ┆ 16                 │
└──────────────────┴──────────────────┴──────────────────────────────┴──────────────────┴──────────────────┴───────┴────────────────┴────────────────────┘
```

#### Statistics (2022 representative, numeric cast)

```
shape: (9, 9)
┌────────────┬──────────────────┬──────────────────┬──────────────────────────────┬──────────────────┬──────────────────┬────────────┬────────────────┬────────────────────┐
│ statistic  ┆ LONG_SCHOOL_YEAR ┆ SCHOOL_DSTRCT_NM ┆ INSTN_NAME                   ┆ LABEL_LVL_3_DESC ┆ LABEL_LVL_2_DESC ┆ FTE        ┆ OUTOFFIELD_FTE ┆ OUTOFFIELD_FTE_PCT │
╞════════════╪══════════════════╪══════════════════╪══════════════════════════════╪══════════════════╪══════════════════╪════════════╪════════════════╪════════════════════╡
│ count      ┆ 3789             ┆ 3789             ┆ 3789                         ┆ 3789             ┆ 3789             ┆ 3670.0     ┆ 446.0          ┆ 984.0              │
│ null_count ┆ 0                ┆ 0                ┆ 0                            ┆ 0                ┆ 0                ┆ 119.0      ┆ 3343.0         ┆ 2805.0             │
│ mean       ┆ null             ┆ null             ┆ null                         ┆ null             ┆ null             ┆ 127.192153 ┆ 53.854709      ┆ 22.197154          │
│ std        ┆ null             ┆ null             ┆ null                         ┆ null             ┆ null             ┆ 1856.69803 ┆ 339.801459     ┆ 14.005004          │
│ min        ┆ 2021-22          ┆ Appling County   ┆ 7 Pillars Career Academy     ┆ Teachers         ┆ High Poverty     ┆ 10.0       ┆ 10.0           ┆ 10.0               │
│ 25%        ┆ null             ┆ null             ┆ null                         ┆ null             ┆ null             ┆ 31.3       ┆ 12.1           ┆ 12.0               │
│ 50%        ┆ null             ┆ null             ┆ null                         ┆ null             ┆ null             ┆ 42.4       ┆ 15.1           ┆ 17.0               │
│ 75%        ┆ null             ┆ null             ┆ null                         ┆ null             ┆ null             ┆ 60.5       ┆ 20.6           ┆ 27.0               │
│ max        ┆ 2021-22          ┆ Worth County     ┆ iGrad Virtual Academy School ┆ Teachers         ┆ Total            ┆ 104530.4   ┆ 6509.1         ┆ 94.0               │
└────────────┴──────────────────┴──────────────────┴──────────────────────────────┴──────────────────┴──────────────────┴────────────┴────────────────┴────────────────────┘
```

#### Null Counts (2022 representative)

```
shape: (1, 8)
┌──────────────────┬──────────────────┬────────────┬──────────────────┬──────────────────┬─────┬────────────────┬────────────────────┐
│ LONG_SCHOOL_YEAR ┆ SCHOOL_DSTRCT_NM ┆ INSTN_NAME ┆ LABEL_LVL_3_DESC ┆ LABEL_LVL_2_DESC ┆ FTE ┆ OUTOFFIELD_FTE ┆ OUTOFFIELD_FTE_PCT │
╞══════════════════╪══════════════════╪════════════╪══════════════════╪══════════════════╪═════╪════════════════╪════════════════════╡
│ 0                ┆ 0                ┆ 0          ┆ 0                ┆ 0                ┆ 0   ┆ 0              ┆ 0                  │
└──────────────────┴──────────────────┴────────────┴──────────────────┴──────────────────┴─────┴────────────────┴────────────────────┘
```

No nulls in any column; all missing values are encoded as the string `TFS` in the three numeric columns.

#### Categorical Columns (2022 representative)

| Column | Distinct Values |
|--------|----------------|
| LONG_SCHOOL_YEAR | `2021-22` (3,789) |
| SCHOOL_DSTRCT_NM | 222 values — county/city districts plus `State of Georgia` and special aggregator categories such as `State Charter Schools- Georgia Connections Academy`, `State Charter Schools II- Academy For Classical Education`, `State Schools- Georgia School for the Deaf`, `Department of Juvenile Justice` |
| INSTN_NAME | 2,403 values — school names plus `All Georgia Schools` and `{District}- All Schools` |
| LABEL_LVL_3_DESC | `Teachers` (3,789) |
| LABEL_LVL_2_DESC | `Total` (2,502), `High Poverty` (656), `Low Poverty` (631) |

#### Suppression Markers (2022 representative)

| Column | Non-Numeric Values |
|--------|-------------------|
| FTE | `TFS` (119 occurrences, ~3% of rows) |
| OUTOFFIELD_FTE | `TFS` (3,343 occurrences, ~88% of rows) |
| OUTOFFIELD_FTE_PCT | `TFS` (2,805 occurrences, ~74% of rows) |

#### Year-over-year row counts and district counts

| File | Rows | Distinct districts |
|------|------|--------------------|
| 2018 | 3,757 | (same pattern — county/city + aggregators + state) |
| 2019 | 3,759 | (same pattern) |
| 2020 | 3,779 | (same pattern) |
| 2021 | 3,790 | 222 |
| 2022 | 3,789 | 222 |
| 2023 | 3,800 | 184 |
| 2024 | 3,708 | 182 |
| 2025 | 4,008 | 185 |

Note the drop in distinct district count between 2022 and 2023: the **specific per-entity** charter/state-school aggregator labels (`State Charter Schools- {Entity}`, `State Charter Schools II- {Entity}`, `State Schools- Georgia School for the Deaf`) disappear from 2023 onward. They do **not** vanish entirely, however (correction 2026-06-11, verified by direct count): the 2023 file carries 152 charter/special rows under three **truncated** labels — `Department of Juvenile` (14 rows; 22-char truncation of `Department of Juvenile Justice`), `State Charter Schools ` (96 rows, trailing space), and `State Charter Schools-` (42 rows, trailing dash) — where the two generic `State Charter Schools` placeholders mix bare school names, container-prefixed 52-char-truncated school names, and truncated `...- All Sc` district-aggregate forms in `INSTN_NAME`. The 2024 file carries 12 rows under `Department of Juvenile` and no charter placeholders — in fact no state-charter rows at all, and its state Teachers total (113,554.9) equals the district sum (113,530.0) within rounding, so 2024 state figures exclude the ~2,000 charter teacher FTE (about 1.8%) that the 2023 and 2025 state rows include. The 2025 file returns to the 2023 pattern: 10 rows under `Department of Juvenile`, 97 under `State Charter Schools ` and 22 under `State Charter Schools-` (bare school names plus 37 52-char-truncated charter aggregates), and a new `State Specialty School` label (6 rows).

## ETL Considerations

- **NO DISTRICT OR SCHOOL ID COLUMNS IN BRONZE.** Unlike most GOSA files, this dataset has no `SCHOOL_DSTRCT_CD` or `INSTN_NUMBER` columns — only `SCHOOL_DSTRCT_NM` and `INSTN_NAME`. The transform must **join to the existing `data/gold/education/_dimensions/districts.parquet` and `schools.parquet` dimension tables by name** to recover the codes required for fact-table FK columns. Be aware that:
  - Some districts have name variants between bronze and the dimension table (e.g., punctuation, capitalization, or `City`/`County` suffixes). Build a normalized join key and/or maintain an override map.
  - The schools dimension is keyed by `(school_code, district_code)`; school names are not globally unique, so join on `(district_name → district_code)` first, then `(school_name + district_code → school_code)`.
  - Expect a small number of unmatched rows (especially special-program schools and charter aggregators in Era 2). Log unmatched names so they can be added to district/school name overrides.
- **Era column changes**:
  - Era 1 (2023–2025) adds a new constant `#CATEGORY_DESC` column (always `Out_of_Field`; safe to drop). The leading `#` is part of the column name — access it as `df["#CATEGORY_DESC"]`.
  - Era 1 renames `OUTOFFIELD_FTE` → `CATEGORY_FTE` and `OUTOFFIELD_FTE_PCT` → `CATEGORY_FTE_PCT`. **Same metric, just renamed.** The transform must standardize these to a single gold column name regardless of era.
- **Suppression handling**: All three numeric columns (`FTE`, `OUTOFFIELD_FTE`/`CATEGORY_FTE`, `OUTOFFIELD_FTE_PCT`/`CATEGORY_FTE_PCT`) use `TFS` ("Too Few to Show") as the only suppression marker. Cast with `pl.col(...).cast(pl.Float64, strict=False)` so `TFS` becomes null. The out-of-field metrics have very high suppression rates (60–90% of school-level rows) while `FTE` itself is rarely suppressed (~3%).
- **Detail-level detection**:
  - State rows: `SCHOOL_DSTRCT_NM == "State of Georgia"` AND `INSTN_NAME == "All Georgia Schools"`.
  - District rows: `INSTN_NAME` matches the pattern `"{district_name}- All Schools"` (note the `-` immediately followed by a space, no space before the `-`).
  - All other rows are school-level.
- **Charter / state-school aggregator rows in Era 2**: 2018–2022 files include synthetic district names like `State Charter Schools- Georgia Connections Academy`, `State Charter Schools II- Academy For Classical Education`, `State Schools- Georgia School for the Deaf`, and `Department of Juvenile Justice`. These act as "districts" for individual statewide charters or state schools. Decide whether to:
  1. Map them to their underlying district code in the dimension table (preferred for consistency), or
  2. Drop them (acceptable if the underlying schools also appear as standalone rows).
  The specific per-entity labels do NOT appear in 2023 or 2024 — but truncated successors DO (correction 2026-06-11): 2023 has `Department of Juvenile` (14 rows), `State Charter Schools ` (96 rows), and `State Charter Schools-` (42 rows); 2024 has `Department of Juvenile` (12 rows). `Department of Juvenile` expands to `Department of Juvenile Justice` (a real dimension district); the two generic `State Charter Schools` placeholders require per-school rescue by `INSTN_NAME` (bare school names resolve; truncated container-prefixed and `...- All Sc` aggregate forms that cannot be rescued are redundant republications of the bare school rows and are dropped).
- **Constant columns to drop**: `#CATEGORY_DESC` (always `Out_of_Field`) and `LABEL_LVL_3_DESC` (always `Teachers`) carry no information and should be dropped from gold.
- **`LABEL_LVL_2_DESC` is a poverty band, not a demographic**: This column splits data by school poverty level (`Total`, `High Poverty`, `Low Poverty`) — it is NOT a student demographic in the standard sense (race, gender, etc.). Map this to a topic-specific `poverty_band` fact categorical column rather than the global `demographic` FK. Note: school-level rows can appear with `High Poverty` and `Low Poverty`; district and state rows can also appear with all three bands (verify exact breakdowns per level during transform).
- **Year representation**: `LONG_SCHOOL_YEAR` is `YYYY-YY` (school year). Convert to `Int32` ending calendar year (e.g., `2023-24` → `2024`) per education domain conventions.
- **Percentage scale**: `OUTOFFIELD_FTE_PCT` / `CATEGORY_FTE_PCT` are integers on the 0–100 scale (rounded — e.g., an actual ratio of 11.3% is stored as `11`). Per data-cleaning standards, decide whether to convert to 0–1 scale during transform.
- **Header quoting and `#` prefix**: Era 2 files use double-quoted headers; Era 1 files use unquoted headers and the first column header literally starts with `#` (`#CATEGORY_DESC`). Polars reads both by default. When reading Era 1 files with `pl.read_csv`, pass `comment_prefix=None` (or any value other than `#`) so polars does not interpret the header row as a comment line. Use `infer_schema_length=0` (or explicit string overrides) to preserve the `TFS` markers.
- **No true nulls** — all "missing" values are the string `TFS` in numeric columns, never actual nulls.

### New with the 2025 file (school year 2024-25, added 2026-10-24)

- **Same era, no new categorical values or markers.** Extend Era 1 to 2023–2025.
- **Placeholder charter labels are back** (absent in 2024): 119 rows under `State Charter Schools ` / `State Charter Schools-`, mixing bare charter school names (bound by school name to the 7-digit campus code) and 37 52-char-truncated `State Charter Schools[ II]- <entity>- All Schools` aggregates (15 cut inside the suffix, 22 inside the entity name). One-school charter districts make each aggregate equal to its school row, so a truncated aggregate either collapses onto the campus key (identical metrics) or stays unresolved and is dropped as `state_charter_placeholder_district` — same handling as 2023. The Genesis Boys/Girls truncation repeats the key again in 2025 (Teachers/Total `27.9/17.2/62` vs `26.4/14.4/55`; the bare per-campus rows carry the same values).
- **Dimension change that interacts with the placeholders.** Since the 2026-10-24 dim rebuild, district 782 is named `State Charter Schools`; the shared resolver now refuses to bind a placeholder label to it and refuses bare container names as reverse-prefix targets. Without those guards, bare charter school rows would bind to the `(782, xxxx)` umbrella twins (guards added 2026-10-24; 2018–2024 gold re-verified unchanged).
- **New `State Specialty School` district label** (6 rows: Discovery Regional High School, Excelsior Village Academies, Rocky Creek Charter Academy), resolved by school name to 7820620, 7830648, 7830649.
- **Ambiguous / unmatched names.** `Clayton County / Charles R. Drew High School` (dim 0110 inactive + 0115 active; certified_personnel 2024-25 lists both, but 0110 has no grades, teachers or administrators → 0115, shared pin). `Jenkins County / Virtual Preparatory Academy of GA @ Jenkins` → alias to the dim's 35-char cut `Virtual Preparatory Academy Of Ga A` (682/0202).
- **Invariants hold.** Rate reconciliation (FTE ≥ 10) max deviation 0.007; school strata mirror the school Total row; district HP + LP ≤ Total; exactly 3 state rows. State Teachers Total 2025: FTE 112,105, out-of-field 12,234.5, 11%.

## Known Anomalies

- **2018–2021 `OUTOFFIELD_FTE = "0"` zero-spike (out-of-field counts only):** Bronze files for 2018–2021 contain unusually high concentrations of literal `"0"` in `OUTOFFIELD_FTE` at the school level — a pattern that vanishes from 2022 onward when explicit `TFS` suppression begins appearing on roughly 88% of school-level rows. Year-by-year breakdown (school-level rows; `OUTOFFIELD_FTE` only):

  | Year | School-level rows | exact `0` | values in `(0, 1)` | `TFS` |
  |------|------------------:|----------:|-------------------:|------:|
  | 2018 | 3,399             | 98 (2.9%) | 206                | 0     |
  | 2019 | 3,396             | 111 (3.3%)| 221                | 0     |
  | 2020 | 3,404             | 1,645 (48%) | 86               | 0     |
  | 2021 | 3,413             | 616 (18%) | 704                | 0     |
  | 2022+| —                 | 0         | —                  | ~88%  |

  GOSA did not publish a suppression-policy change at this transition. We cannot mechanically distinguish "true zero out-of-field teachers" from "suppression encoded as `0`": the 2018–2019 zero rates around 3% are plausibly real, but the 2020 48% rate is implausibly high and almost certainly reflects an undocumented suppression encoding. We preserve bronze fidelity — every `0` in `OUTOFFIELD_FTE` passes through to gold as a literal `0.0` (no override). **Downstream analysts should handle 2018–2021 `out_of_field_fte = 0` rows explicitly** (e.g., exclude or treat as suppressed) when interpreting school-level out-of-field counts in those years; aggregates that include 2020 will be biased toward zero unless this is addressed.

- **2023 duplicate bronze name key with divergent metrics (added 2026-06-11):** the 2023 file publishes TWO rows with the identical key (`SCHOOL_DSTRCT_NM='State Charter Schools '`, `INSTN_NAME='State Charter Schools II- Genesis Innovation Academy'`, `LABEL_LVL_2_DESC='Total'`) carrying different values — (FTE 31.1, OUTOFFIELD 20.3, 65%) vs (29.6, 23.3, 79%). These are the Genesis Innovation Academy **for Boys** (7830615) and **for Girls** (7830616) campuses whose distinguisher was erased by GOSA's 52-char `INSTN_NAME` truncation. No single dimension target can faithfully receive either row; the 2023 file separately publishes both campuses under their bare school names with the same metrics (Boys 7830615/0615 = 31.1/20.3/65; Girls 7830616/0616 = 29.6/23.3/79), and both bare-name rows reach gold — so the transform drops the redundant truncated pair under the placeholder-container predicate (manifest-recorded, lossless).

- **Rate vs FTE inconsistency at tiny programs, 2018–2021 (added 2026-06-11):** 26 rows with `FTE < 3` publish an integer percent that deviates from `OUTOFFIELD_FTE / FTE` by up to 0.57 (e.g. Evans County "Second Chance" 2020: 1.0 / 1.0 published as 50%; Bleckley County Success Academy 2020: 0.8 / 0.8 published as 43%). GOSA evidently computes the percent from unrounded FTE values, and at this scale the 0.1-FTE rounding dominates. For rows with `FTE >= 3` the worst deviation across all years is 0.0124. All published values pass through to gold unchanged.

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| #CATEGORY_DESC | not_in_gold | — | Constant `Out_of_Field`; carries no information |
| LONG_SCHOOL_YEAR | fact_key | year | Convert `YYYY-YY` → `Int32` ending calendar year (e.g., `2023-24` → `2024`) |
| SCHOOL_DSTRCT_NM | fact_key | district_code | Resolve via name-join to `data/gold/education/_dimensions/districts.parquet`; `State of Georgia` → NULL; zfill(3) on resolved code. In Era 2 also handle charter/state-school aggregator names. |
| INSTN_NAME | fact_key | school_code | Resolve via composite name-join to `data/gold/education/_dimensions/schools.parquet` (match on `(district_code, school_name)`); `All Georgia Schools` and `{District}- All Schools` indicate aggregate rows where `school_code` is NULL; zfill(4) on resolved code |
| LABEL_LVL_3_DESC | not_in_gold | — | Constant `Teachers`; carries no information |
| LABEL_LVL_2_DESC | fact_categorical | poverty_subgroup | Values: `Total`, `High Poverty`, `Low Poverty`; recode to `total`, `high_poverty`, `low_poverty` (snake_case) per data-cleaning standards. (Gold name corrected 2026-06-11 to match the published v1/v2 contract — was suggested as `poverty_band` here, never adopted.) |
| FTE | fact_metric | total_fte | Float64; total teacher FTE at the row's level/poverty subgroup; `TFS` → null. (Published gold name is `total_fte`, not `total_teacher_fte`.) |
| OUTOFFIELD_FTE / CATEGORY_FTE | fact_metric | out_of_field_fte | Float64; same metric across both eras (renamed in Era 1); `TFS` → null |
| OUTOFFIELD_FTE_PCT / CATEGORY_FTE_PCT | fact_metric | out_of_field_fte_rate | Float64; bronze 0–100 integer divided by 100 onto the 0–1 scale per §4. (Published gold name is `out_of_field_fte_rate`, not `out_of_field_pct`.) |

**Detail-level derivation** (no bronze column maps directly to detail level — derive in transform):

| Bronze pattern | detail_level |
|----------------|--------------|
| `SCHOOL_DSTRCT_NM == "State of Georgia"` AND `INSTN_NAME == "All Georgia Schools"` | `state` |
| `INSTN_NAME` ends with `"- All Schools"` (and not state-level) | `district` |
| Otherwise | `school` |

# attendance_dashboard - Bronze Data Structure

## Overview

- Topic: attendance_dashboard
- Source: georgiainsights
- Files: 9 files spanning 2018-2026 (one .xlsx per school year)
- Unreadable files: none
- Year representation: `School \nYear` column in every sheet (Int64, single value per file, e.g., 2026). Filename also embeds the same year in `Attendance Dashboard Data - YYYY.xlsx`. The integer is the spring (ending) year of the school year (e.g., 2026 = SY 2025-2026; the `Read Me` sheet title reads "Attendance Dashboard Data - School Year 2026").
- Filename-to-data year offset: same (filename year = data year; re-checked on the revised 2025 and new 2026 files)
- Detail levels: state (System ID = "All", School ID = "All"), district (System ID = code, School ID = "All"), school (System ID = code, School ID = code)
- Percentage scale: All three rate metrics (Chronically Absent, Average Daily Absenteeism Rate, Average Daily Attendance Rate) are stored on a 0-1 scale (verified min/max across every year and every sheet, including the revised 2025 and new 2026 files — max observed value is 1.0).
- Checksums generated: 2026-10-25

## Source Provenance

- **2018-2024 files** — **Source URL**: Georgia Insights (GaDOE) public data downloads — exact page URL not recorded at acquisition time. **Retrieved**: unknown — predates provenance tracking. **Method**: manual download (assumed; not recorded at acquisition time).
- **2025 (revised copy) and 2026 files** — **Source URL**: download page `https://georgiainsights.gadoe.org/data-downloads/`; files fetched from `https://stgadoegidatadownloads.blob.core.windows.net/datadownloads/Whole%20Child/Attendance%20Dashboard/Attendance%20Dashboard%20Data%20-%202025.xlsx` and `https://stgadoegidatadownloads.blob.core.windows.net/datadownloads/Whole%20Child/Attendance%20Dashboard/Attendance%20Dashboard%20Data%20-%202026.xlsx` (file names unchanged). **Retrieved**: 2026-10-24. **Method**: scripted fetch (curl) of the publisher's download links, read from the download page that day.
- **2025 revision**: GaDOE re-issued the 2025 workbook. The copy analyzed before (SHA-256 `137ef04609312c3cde88f8e9537d0659f38f5218868143252d89f14bb197b6f8`) was replaced on 2026-10-24 with the current one (`9e39f1bc…`, below). Every row of the earlier copy is kept unchanged in the new one (`All Students` identical, 2,536 rows; the 49,001 earlier rows match gold 2025 value-for-value on all four metrics); the revision only **adds** rows: 3,177 `Group = Grade Bands` rows to `Grade Level` (14,143 → 17,320) and 1,962 `Military Connected Students` rows to `Subgroups` (32,322 → 34,284). See "Row-content additions (2025 revised, 2026)" below.

## File Checksums

Generated: 2026-10-25

| File | SHA-256 |
|------|---------|
| Attendance Dashboard Data - 2018.xlsx | 35bbe5a9484e4a526b76d7e2313693d01dd370fbdf7307fc62cff12e317f71f3 |
| Attendance Dashboard Data - 2019.xlsx | 06778ee4225dec8016e44fd2832e6c054189b48508f1d8ef222f279a8edb7812 |
| Attendance Dashboard Data - 2020.xlsx | 21bd27779bdf65ab518efccea33e6c6726f88876bc5aabf7a355add4a49bd446 |
| Attendance Dashboard Data - 2021.xlsx | 5341edb7c63dcfd27a6c7761a33b06e76f52e50f2cf93f65fb8e9d280ef5f4df |
| Attendance Dashboard Data - 2022.xlsx | 64acbb6736fad5295e9334656bb4f822d0ee707a36461071a2ba008ad56d74b3 |
| Attendance Dashboard Data - 2023.xlsx | d51bb0a1c8a52cc2be59d139197cfa39919542c0d75f7c4c963d2fb4476e5cbf |
| Attendance Dashboard Data - 2024.xlsx | 72280d2f9e67615dcb5b24774fde6adb9b434fddcf21b4fef49e5223f806ebbb |
| Attendance Dashboard Data - 2025.xlsx | 9e39f1bcaa165eeb0123415df0dea18bfe1c1f07c7f4abd27ce92fa9df52f2b7 |
| Attendance Dashboard Data - 2026.xlsx | 0fa14286964ccbda7eaa5728016e66e25781da28f9ff2432c4920d8b2c85908b |

## Excel Sheet Structure

| File(s) | Sheets | Notes |
|---------|--------|-------|
| 2018-2026 (all 9 files) | `Read Me` (Metadata), `All Students` (Data), `Grade Level` (Data), `Subgroups` (Data) | Same 4-sheet layout in every year. The `Read Me` sheet defines the three absenteeism metrics and lists the only suppression marker (`TFS - Too Few Students`); its text is unchanged in the revised 2025 and the 2026 files apart from the school-year title. Data lives in three parallel sheets that must be concatenated during transform: `All Students` (no demographic breakdown), `Grade Level` (broken out by grade), `Subgroups` (broken out by gender, race/ethnicity, special populations). Each sheet has identical column headers; the `Group` and `Subgroup` columns disambiguate them after concatenation. |
| 2025 (revised), 2026 | same 4 sheets | `Grade Level` also carries `Group = Grade Bands` rows (`Grades K-5`, `Grades 6-8`, `Grades 9-12` — roll-ups of the single grades); `Subgroups` also carries a `Military Connected Students` group. Neither appears in 2018-2024 or in the earlier 2025 copy. |

The transform must read all three data sheets and union them — they share the same 11-column schema but cover different demographic dimensions of the same population. The `Read Me` sheet is documentation only and must not be ingested.

## Summary

GaDOE Attendance Dashboard reports three closely-related absenteeism metrics for every Georgia public school, district, and the state, broken down by grade level and by demographic subgroup:

- **Chronically Absent (10% or more)** — share of students absent ≥10% of their enrolled days (the federal chronic-absenteeism definition).
- **Average Daily Attendance Rate** — total present-days / total enrolled-days.
- **Average Daily Absenteeism Rate** — total absent-days / total enrolled-days. Mathematically the inverse of Average Daily Attendance Rate.

The dashboard also publishes the underlying `Total Students` enrollment used as the denominator. All three rates are emitted on a 0-1 scale (e.g., 0.935 = 93.5%).

## Measure-Family Assessment

- **Families found**: 1
- **Verdict**: SINGLE TOPIC (unchanged by the revised 2025 and new 2026 files: they add rows, not metric columns)

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | Student attendance/absence over the enrolled days of one school year | `Chronically Absent (10% or more)`, `Average Daily Absenteeism Rate`, `Average Daily Attendance Rate`, `Total Students` | `chronically_absent_rate` | `attendance_dashboard` (existing) |

Membership (§2a): `chronically_absent_rate` is the key metric; `Total Students` is its denominator (`metric_component: denominator`); the two average-daily rates are same-event variants (different statistics over the same enrolled-days/absent-days event — attendance is the complement of absenteeism). The new `Grade Bands` rows and the `Military Connected Students` group are new row slices of the same metrics, not new measures.

## Eras

### Era 1: 2018-2026 (single era)

Every file in the topic uses the exact same 11 columns in the exact same order across all three data sheets (re-checked on the revised 2025 and the new 2026 file: identical header strings, including the embedded `\n` line breaks, so Era 1 extends to 2026 with no column diff):

| Column | Description |
|--------|-------------|
| `School \nYear` | Int64. Single calendar year matching the filename (e.g., 2025). Represents the spring year of the school year. |
| `System \nID` | String. GOSA district code — 3-digit for traditional school districts (e.g., `"601"`) or 7-digit for state-charter / state-specialty systems (e.g., `"7820618"`). Literal string `"All"` for state-aggregate rows. Only `"All"` and digit-only strings appear. |
| `System Name` | String. District name in title case (e.g., `"Appling County"`), or `"State of Georgia"` for the state row. |
| `School \nID` | String. GOSA school code — 3- or 4-digit (e.g., `"618"` or `"2055"`), or the literal string `"All"` for state- and district-aggregate rows. Only `"All"` and digit-only strings appear. |
| `School Name` | String. School name in title case (e.g., `"Altamaha Elementary School"`), or `"All Schools"` for state- and district-aggregate rows. |
| `Group` | String. Demographic dimension being broken out: `"All"` (in `All Students` sheet), `"Grade Level"` (in `Grade Level` sheet), or one of seven category names in `Subgroups` (`Race/Ethnicity`, `Gender`, `Students with Disabilities`, `Socioeconomic Status`, `English Learners`, `Homeless`, `Migrant`). From the revised 2025 file on, also `"Grade Bands"` (in `Grade Level`) and `"Military Connected Students"` (in `Subgroups`). |
| `Subgroup` | String. Specific value within `Group` (e.g., `"All"`, `"Kindergarten"`, `"Grade 9"`, `"Black"`, `"Female"`, `"Student with Disabilities"`). 28 distinct values in 2018-2024; 32 in the revised 2025 and the 2026 files (adds `Grades K-5`, `Grades 6-8`, `Grades 9-12`, `Military Connected Students`). |
| `Total \nStudents` | Int64. Enrollment denominator. Never null/suppressed in any row. |
| `Chronically Absent \n(10% or more)` | Float64 in some file/sheet combinations, String (Utf8) in others depending on whether `TFS` appears (see dtype-drift table in ETL Considerations). Values are on a 0-1 scale. |
| `Average Daily Absenteeism Rate` | Same dtype-by-sheet pattern as Chronically Absent. 0-1 scale. |
| `Average Daily Attendance Rate` | Same dtype-by-sheet pattern. 0-1 scale. Equal to `1 - Average Daily Absenteeism Rate` row-by-row (within ≤ 0.001 rounding tolerance). |

#### Sample Data (2025 file)

```text
=== All Students sheet (sample) ===
School Year=2025  System ID=721  System Name=Richmond County    School ID=399   School Name=Richmond Hill Elementary School  Group=All  Subgroup=All  Total Students=913    Chronically Absent=0.284  ADAR=0.081  ADAttR=0.919
School Year=2025  System ID=644  System Name=DeKalb County      School ID=2055  School Name=Druid Hills High School          Group=All  Subgroup=All  Total Students=1568   Chronically Absent=0.393  ADAR=0.108  ADAttR=0.892
School Year=2025  System ID=755  System Name=Whitfield County   School ID=All   School Name=All Schools                      Group=All  Subgroup=All  Total Students=12108  Chronically Absent=0.158  ADAR=0.057  ADAttR=0.943

=== Grade Level sheet (sample) ===
School Year=2025  System ID=625  System Name=Savannah-Chatham County  School ID=101   School Name=Johnson High School         Group=Grade Level  Subgroup=Grade 12      Total Students=153  Chronically Absent=0.333  ADAR=0.101  ADAttR=0.899
School Year=2025  System ID=755  System Name=Whitfield County         School ID=All   School Name=All Schools                 Group=Grade Level  Subgroup=Grade 3       Total Students=960  Chronically Absent=0.107  ADAR=0.048  ADAttR=0.952

=== Subgroups sheet (sample) ===
School Year=2025  System ID=721  System Name=Richmond County    School ID=5566  School Name=Laney High School                 Group=Race/Ethnicity  Subgroup=Black                  Total Students=774  Chronically Absent=0.602  ADAR=0.165  ADAttR=0.835
School Year=2025  System ID=755  System Name=Whitfield County   School ID=206   School Name=Beaverdale Elementary School      Group=Race/Ethnicity  Subgroup=Black                  Total Students=5    Chronically Absent=TFS    ADAR=TFS    ADAttR=TFS
School Year=2025  System ID=781  System Name=Marietta City      School ID=101   School Name=Marietta High School              Group=Gender          Subgroup=Female                 Total Students=1330 Chronically Absent=0.379  ADAR=0.110  ADAttR=0.890
```

#### Sample Data (2026 file)

```text
School Year=2026  System ID=761  System Name=Atlanta Public Schools  School ID=213   School Name=KIPP Strive Primary Charter School      Group=Grade Level                 Subgroup=Kindergarten                  Total Students=112  Chronically Absent=0.223  ADAR=0.068  ADAttR=0.932
School Year=2026  System ID=655  System Name=Fannin County           School ID=293   School Name=West Fannin Elementary School           Group=Grade Level                 Subgroup=Grade 1                       Total Students=60   Chronically Absent=0.25   ADAR=0.069  ADAttR=0.931
School Year=2026  System ID=667  System Name=Gwinnett County         School ID=1215  School Name=North Metro Academy of Performing Arts  Group=Race/Ethnicity              Subgroup=Multi-Racial                  Total Students=17   Chronically Absent=0.412  ADAR=0.082  ADAttR=0.918
School Year=2026  System ID=764  System Name=Buford City             School ID=100   School Name=Buford Academy                          Group=Students with Disabilities  Subgroup=Student without Disabilities  Total Students=747  Chronically Absent=0.044  ADAR=0.035  ADAttR=0.965
School Year=2026  System ID=741  System Name=Troup County            School ID=187   School Name=West Point Elementary School            Group=Race/Ethnicity              Subgroup=Asian/Pacific Islander        Total Students=5    Chronically Absent=TFS    ADAR=TFS    ADAttR=TFS
State rows (2026): Subgroup=All 1,712,192 students, CA=0.177, ADAR=0.061, ADAttR=0.939 | Grades K-5 760,379 / 0.135 | Grades 6-8 398,692 / 0.160 | Grades 9-12 553,121 / 0.246 | Military Connected Students 34,740 / 0.123
State rows (2025 revised): Subgroup=All 1,749,935, CA=0.195 | Grades K-5 778,386 / 0.153 | Grades 6-8 406,002 / 0.177 | Grades 9-12 565,547 / 0.267 | Military Connected Students 36,299 / 0.137
```

#### Statistics (by sheet and row family; revised 2025 and 2026 files)

"(existing)" = the row families present in 2018-2024; the two new families are listed separately.

| Year | Sheet | Row family | Rows | State | District | School | `TFS` rows | Mean Chronically Absent | Mean ADAR | Mean ADAttR |
|-----:|-------|------------|-----:|------:|---------:|-------:|-----------:|------------------------:|----------:|------------:|
| 2025 | All Students | (existing) | 2,536 | 1 | 234 | 2,301 | 4 | 0.199 | 0.065 | 0.935 |
| 2025 | Grade Level | (existing) single grades | 14,143 | 13 | 2,755 | 11,375 | 309 | 0.193 | 0.063 | 0.937 |
| 2025 | Grade Level | **Grade Bands** | 3,177 | 3 | 643 | 2,531 | 33 | 0.197 | 0.064 | 0.936 |
| 2025 | Subgroups | (existing) | 32,322 | 14 | 3,036 | 29,272 | 6,437 | 0.212 | 0.067 | 0.933 |
| 2025 | Subgroups | **Military Connected Students** | 1,962 | 1 | 180 | 1,781 | 1,352 | 0.138 | 0.054 | 0.946 |
| 2026 | All Students | (existing) | 2,530 | 1 | 236 | 2,293 | 3 | 0.180 | 0.061 | 0.939 |
| 2026 | Grade Level | (existing) single grades | 14,139 | 13 | 2,784 | 11,342 | 285 | 0.175 | 0.059 | 0.941 |
| 2026 | Grade Level | **Grade Bands** | 3,159 | 3 | 648 | 2,508 | 26 | 0.179 | 0.060 | 0.940 |
| 2026 | Subgroups | (existing) | 32,231 | 14 | 3,057 | 29,160 | 6,437 | 0.193 | 0.063 | 0.937 |
| 2026 | Subgroups | **Military Connected Students** | 1,942 | 1 | 177 | 1,764 | 1,335 | 0.118 | 0.051 | 0.949 |

(Mean values are computed across all non-suppressed rows including state, district, and school rows, after `TFS` → null. Min/max for every year and sheet stay within the [0, 1] interval, confirming the 0-1 scale: 2026 max Chronically Absent 1.0 (`Subgroups`), max ADAR 0.58 (`Grade Level`) / 0.578 (`Subgroups`), min ADAttR 0.42; `Total Students` min 1, max 1,712,192. `Total Students` is an integer in every row.)

The 2018-2024 per-sheet means and the earlier 2025 copy's statistics are as recorded before this refresh (2025 `All Students` 0.199 / 0.065 / 0.935, `Grade Level` 0.193 / 0.063 / 0.937 — identical to the "(existing)" rows above, as the revision kept every earlier row).

#### Row Counts Per File and Sheet

| Year | All Students | Grade Level | Subgroups | Total |
|-----:|-------------:|------------:|----------:|------:|
| 2018 | 2,492 | 13,827 | 31,551 | 47,870 |
| 2019 | 2,493 | 13,866 | 31,594 | 47,953 |
| 2020 | 2,493 | 13,878 | 31,599 | 47,970 |
| 2021 | 2,505 | 13,943 | 31,625 | 48,073 |
| 2022 | 2,512 | 14,029 | 31,857 | 48,398 |
| 2023 | 2,518 | 14,082 | 32,023 | 48,623 |
| 2024 | 2,535 | 14,150 | 32,263 | 48,948 |
| 2025 (revised) | 2,536 | 17,320 (14,143 single grades + 3,177 Grade Bands) | 34,284 (32,322 + 1,962 Military Connected) | 54,140 |
| 2026 | 2,530 | 17,298 (14,139 single grades + 3,159 Grade Bands) | 34,173 (32,231 + 1,942 Military Connected) | 54,001 |

The earlier 2025 copy had 2,536 / 14,143 / 32,322 = 49,001 rows — exactly the revised file minus the two new row families.

#### Detail-Level Row Counts (per year, per sheet)

State / District / School row counts (no `(System ID = "All", School ID = digits)` rows appear in any year — that combination is structurally absent, re-checked on the revised 2025 and the 2026 files):

| Year | All Students (s/d/sch) | Grade Level (s/d/sch) | Subgroups (s/d/sch) |
|-----:|------------------------|-----------------------|---------------------|
| 2018 | 1 / 213 / 2,278  | 13 / 2,593 / 11,221 | 14 / 2,799 / 28,738 |
| 2019 | 1 / 213 / 2,279  | 13 / 2,598 / 11,255 | 14 / 2,799 / 28,781 |
| 2020 | 1 / 215 / 2,277  | 13 / 2,618 / 11,247 | 14 / 2,833 / 28,752 |
| 2021 | 1 / 221 / 2,283  | 13 / 2,657 / 11,273 | 14 / 2,881 / 28,730 |
| 2022 | 1 / 222 / 2,289  | 13 / 2,677 / 11,339 | 14 / 2,907 / 28,936 |
| 2023 | 1 / 226 / 2,291  | 13 / 2,701 / 11,368 | 14 / 2,963 / 29,046 |
| 2024 | 1 / 234 / 2,300  | 13 / 2,743 / 11,394 | 14 / 3,042 / 29,207 |
| 2025 (revised) | 1 / 234 / 2,301  | 16 / 3,398 / 13,906 (single grades 13 / 2,755 / 11,375; bands 3 / 643 / 2,531) | 15 / 3,216 / 31,053 (existing 14 / 3,036 / 29,272; military 1 / 180 / 1,781) |
| 2026 | 1 / 236 / 2,293  | 16 / 3,432 / 13,850 (single grades 13 / 2,784 / 11,342; bands 3 / 648 / 2,508) | 15 / 3,234 / 30,924 (existing 14 / 3,057 / 29,160; military 1 / 177 / 1,764) |

Note: `All Students` has 1 state row per year; `Grade Level` has 13 state rows (one per grade K-12) through 2024, 16 from the revised 2025 file (plus the three band rows); `Subgroups` has 14 state rows (one per demographic value, summed across the seven `Group` categories) through 2024, 15 from the revised 2025 file (plus `Military Connected Students`).

#### Null Counts (2025 revised and 2026 files)

| Year | Sheet | Total \nStudents | Chronically Absent (`TFS` cells) | Average Daily Absenteeism Rate (`TFS` cells) | Average Daily Attendance Rate (`TFS` cells) |
|-----:|-------|----:|----:|----:|----:|
| 2025 | All Students | 0 | 4 | 4 | 4 |
| 2025 | Grade Level | 0 | 342 (309 single grades + 33 bands) | 342 | 342 |
| 2025 | Subgroups | 0 | 7,789 (6,437 + 1,352 military) | 7,789 | 7,789 |
| 2026 | All Students | 0 | 3 | 3 | 3 |
| 2026 | Grade Level | 0 | 311 (285 single grades + 26 bands) | 311 | 311 |
| 2026 | Subgroups | 0 | 7,772 (6,437 + 1,335 military) | 7,772 | 7,772 |

Counts are literal `TFS` cells from a raw `dtype=str` read with no `na_values` (re-taken 2026-10-25 for 2025 and 2026; 2026-09-05 for the earlier files); no rate column holds a true empty cell in any sheet. The earlier 2025 copy's 4 + 309 + 6,437 = 6,750 `TFS` cells equalled gold 2025's NULL count of each rate column; the revised file's non-band `TFS` cells total 4 + 309 + 7,789 = 8,102 (2026: 3 + 285 + 7,772 = 8,060).

`Total \nStudents`, ID columns, name columns, `Group`, and `Subgroup` are never null in any file/sheet/year (re-checked on 2025 revised and 2026).

#### Categorical Columns

`Group` (across all three sheets — 9 distinct values in 2018-2024 and the earlier 2025 copy; 11 in the revised 2025 and the 2026 files):

| Sheet | Distinct values of `Group` |
|-------|----------------------------|
| All Students | `All` |
| Grade Level | `Grade Level`; **new from 2025 (revised)**: `Grade Bands` |
| Subgroups | `English Learners`, `Gender`, `Homeless`, `Migrant`, `Race/Ethnicity`, `Socioeconomic Status`, `Students with Disabilities`; **new from 2025 (revised)**: `Military Connected Students` |

`Subgroup` (union across all three sheets — 28 distinct values in 2018-2024; 32 in the revised 2025 and the 2026 files):

| Group (in `Subgroups` sheet) | Subgroup values |
|------------------------------|-----------------|
| (in `All Students`) | `All` |
| `Grade Level` (13 values) | `Kindergarten`, `Grade 1`, `Grade 2`, `Grade 3`, `Grade 4`, `Grade 5`, `Grade 6`, `Grade 7`, `Grade 8`, `Grade 9`, `Grade 10`, `Grade 11`, `Grade 12` |
| `Grade Bands` (3; **new**, 2025 revised + 2026) | `Grades K-5`, `Grades 6-8`, `Grades 9-12` |
| `Race/Ethnicity` (6) | `American Indian/Alaskan Native`, `Asian/Pacific Islander`, `Black`, `Hispanic`, `Multi-Racial`, `White` |
| `Gender` (2) | `Female`, `Male` |
| `Students with Disabilities` (2) | `Student with Disabilities`, `Student without Disabilities` |
| `Socioeconomic Status` (1) | `Economically Disadvantaged` |
| `English Learners` (1) | `English Learner` |
| `Homeless` (1) | `Homeless` |
| `Migrant` (1) | `Migrant` |
| `Military Connected Students` (1; **new**, 2025 revised + 2026) | `Military Connected Students` |

Value counts (rows) in the new files — `Grade Level` sheet: 2025 `Kindergarten` 1,476, `Grade 1` 1,478, `Grade 2` 1,482, `Grade 3` 1,479, `Grade 4` 1,482, `Grade 5` 1,473, `Grade 6` 838, `Grade 7` 831, `Grade 8` 833, `Grade 9` 700, `Grade 10` 699, `Grade 11` 689, `Grade 12` 683, `Grades K-5` 1,596, `Grades 6-8` 877, `Grades 9-12` 704; 2026 `Kindergarten` 1,475, `Grade 1` 1,476, `Grade 2` 1,478, `Grade 3` 1,476, `Grade 4` 1,479, `Grade 5` 1,478, `Grade 6` 844, `Grade 7` 831, `Grade 8` 830, `Grade 9` 696, `Grade 10` 696, `Grade 11` 695, `Grade 12` 685, `Grades K-5` 1,588, `Grades 6-8` 871, `Grades 9-12` 700. `Subgroups` sheet (2025 / 2026): `American Indian/Alaskan Native` 1,725 / 1,760, `Asian/Pacific Islander` 2,298 / 2,294, `Black` 2,530 / 2,524, `Hispanic` 2,522 / 2,517, `Multi-Racial` 2,516 / 2,511, `White` 2,501 / 2,483, `Female` 2,525 / 2,520, `Male` 2,528 / 2,524, `Student with Disabilities` 2,535 / 2,529, `Student without Disabilities` 2,530 / 2,524, `Economically Disadvantaged` 2,508 / 2,501, `English Learner` 2,462 / 2,448, `Homeless` 2,331 / 2,312, `Migrant` 811 / 784, `Military Connected Students` 1,962 / 1,942. `All Students`: `All` 2,536 / 2,530.

The `Group` and `Subgroup` lexicon is **identical across 2018-2024 and the earlier 2025 copy**. GaDOE's re-issued 2025 file and the 2026 file add the two new groups above (four new `Subgroup` labels); no label is retired or respelled, and the 28 earlier labels are unchanged.

**Asian / Pacific Islander check**: bronze publishes only a single combined `Asian/Pacific Islander` bucket for race (no separate `Asian` or `Pacific Islander` rows in any year, including the revised 2025 and the 2026 files). All six race buckets are present (American Indian/Alaskan Native, Asian/Pacific Islander, Black, Hispanic, Multi-Racial, White) — this is the pre-1997 OMB 6-bucket convention rather than the post-1997 7-bucket split. The transform must map this bronze value to the `asian_pacific_islander` code (already present in `data/gold/_dimensions/demographics.parquet`), not to `asian`. There is no separate-vs-combined collision risk — bronze never publishes both the split pair and the combined bucket in the same file.

`System ID` and `School ID` are technically Utf8 columns but contain only digit-strings (3 or 7 digits for System ID; 3 or 4 digits for School ID) and the literal `"All"`. The presence of `"All"` is what marks aggregate rows, not nulls.

#### Suppression Markers

| Column | Marker | Where it appears |
|--------|--------|------------------|
| `Chronically Absent \n(10% or more)` | `TFS` (text) — never an empty cell | `All Students` sheet (2018: 2, 2019: 0, 2020: 0, 2021: 1, 2022: 1, 2023: 2, 2024: 5, 2025: 4, 2026: 3 cells); `Grade Level` sheet (every year; single grades 285–327 cells — 309 in 2025, 285 in 2026 — plus 33 / 26 `Grade Bands` cells in 2025 / 2026); `Subgroups` sheet (every year; 6,437 cells in 2025 and again 6,437 in 2026 for the existing groups, plus 1,352 / 1,335 `Military Connected Students` cells) |
| `Average Daily Absenteeism Rate` | `TFS` (text) — never an empty cell | same cells as above |
| `Average Daily Attendance Rate` | `TFS` (text) — never an empty cell | same cells as above |

`TFS` = "Too Few Students" (per the `Read Me` sheet) — Georgia's standard small-cell suppression code. It is the **only** non-numeric value that appears in any of the three rate columns across all 27 file/sheet combinations, and suppression arrives **only** as that literal string — raw `dtype=str` reads with no `na_values` (re-taken 2026-09-05 for 2018-2024 and 2026-10-25 for the revised 2025 and the 2026 files) give empty-cell count 0 and other-non-numeric count 0 in all 27 combinations. No new suppression marker appears in the new files. Per-year `TFS` totals across the three sheets: 2018: 6,962; 2019: 6,850; 2020: 6,863; 2021: 7,121; 2022: 6,899; 2023: 6,772; 2024: 6,715; earlier 2025 copy: 6,750 — each equal to the gold NULL count of every rate column in that year. Revised 2025: 8,135 (8,102 outside `Grade Bands`); 2026: 8,086 (8,060 outside `Grade Bands`).

Observed threshold (all 9 files; first recorded for the revised 2025 and 2026 files, then confirmed on 2018-2024 by the 2026-10-25 review): every `TFS` row has `Total Students` ≤ 14 and every published row has `Total Students` ≥ 15, in all three sheets and both new row families. The contract enforces this as the quality check `rate_suppressed_iff_fewer_than_15_students`.

**Important**: In every file/sheet/year, suppression is **always all-or-nothing across the three metric columns** — when one is suppressed, all three are. There is no row anywhere in the bronze data with partial suppression. (Verified across all 27 file/sheet combinations, including the new row families: `partial_suppression = 0` everywhere.) `Total \nStudents` is always populated even on suppressed rows.

## ETL Considerations

### Row-content additions (2025 revised, 2026)

GaDOE's re-issued 2025 workbook and the new 2026 workbook keep the 11 columns and add two row families. The transform must decide each explicitly; neither may slip through as an unmapped or double-counting demographic.

**1. `Group = Grade Bands` rows in the `Grade Level` sheet** (`Grades K-5`, `Grades 6-8`, `Grades 9-12`; 2025: 3,177 rows, 2026: 3,159 rows). These are **roll-ups of the single-grade rows**, verified on both files:

- `Total Students` of each band equals the sum of its member grades' `Total Students` at every (system, school) entity — 0 mismatches for all three bands in both years (K-5 = Kindergarten + Grades 1-5; 6-8 = Grades 6-8; 9-12 = Grades 9-12; no Pre-K). A band row exists exactly where at least one member grade row exists (0 entities either way).
- Where every member grade is published, the band's Chronically Absent rate equals the enrollment-weighted mean of the member grades' rates within 0.0008 (3-decimal rounding; 0 of ~3,000 band rows per year off by more than 0.0015). The band's ADAR / ADAttR are days-weighted ratios, so a student-weighted mean of the grade rates only approximates them (max deviation 0.009 for 9-12; 98% within 0.0015).
- Summing the bands together with the single grades double-counts every student: the grade-partition invariant (13 single grades sum to `All`) still holds exactly on the single-grade rows of both files (0 of 2,536 / 2,530 entities differ), but fails at every entity if the band rows are included.
- The only information a band row adds is a published rate where one or more member grades are `TFS` (2025: 18 + 35 + 53 = 106 band rows; 2026: 17 + 33 + 53 = 103).

The global demographics dimension has no grade-band keys (its `grade` category holds `pre_kindergarten`, `kindergarten`, `grade_1`..`grade_12`), and putting a band in that category would break within-category mutual exclusivity (§5a). So the band rows cannot be mapped into the existing `demographic` vocabulary without a shared dimension change; a transform that keeps the existing schema must **exclude them and record the exclusion on the manifest** (per year, with the reason). Keeping them later would need new canonical keys (e.g. `grades_k_5`, `grades_6_8`, `grades_9_12` in their own category), a rebuilt demographics dimension, and a `non_additive` declaration on `demographic` for those values; they exist only from 2025.

**2. `Group = Military Connected Students` in the `Subgroups` sheet** (one `Subgroup` label, also `Military Connected Students`; 2025: 1,962 rows, 2026: 1,942). A special-population subgroup with no complement row (like `Homeless`): `Total Students` never exceeds the entity's `All` count (0 rows), every row has a matching `All` row, and it is outside the gender / race / disability / grade partitions (those still sum exactly to `All` in both files). State rows: 36,299 of 1,749,935 students (2025), 34,740 of 1,712,192 (2026). About 69% of its rows are `TFS` (1,352 / 1,962; 1,335 / 1,942). It maps to the existing demographics-dimension key `military_connected` (category `military`, the broad "any military-connected family" population — not `active_duty`). It maps through the shared alias `MILITARY CONNECTED STUDENTS` in `src/utils/demographics.py` (added for this label in 2026-10; the transform first used a topic-local spelling remap). This is a new `demographic` enum value (contract minor bump); it has no rows before 2025.

**3. Earlier 2025 rows unchanged.** With the two new families set aside, the revised 2025 file reproduces the earlier copy exactly: the same 49,001 (system, school, subgroup) keys and the same `Total Students` and three rates on every row (0 value differences against gold 2025 built from the earlier copy).

**4. 2026 entity churn.** 8 school codes are new in 2026 (e.g. `601/0277` Appling County Primary School, `669/0395` Everwood Elementary, `697/0295` Maxwell Elementary, which carries the name of `697/0179` — absent in 2026, so likely a renumbering) and 16 present in 2025 are absent (closures or renumberings, e.g. `697/0179`, `786/0100` Social Circle Primary); 4 state-charter system codes are new (`7820622`, `7830650`, `7830651`, `7830652`) and 2 are gone (`7830642`, `7830647`). Every 2025 and 2026 district code and (district, school) pair is present in the rebuilt education dimensions (0 missing). Every system with school rows also has its own district row in both years.

### Multi-Sheet Concatenation Required

Every file has three data sheets that must be concatenated. They share the exact same 11-column schema; the row-level disambiguation comes from the `Group` and `Subgroup` columns. Reading only one sheet would silently drop demographic breakdowns.

### Column Header Whitespace and Embedded Newlines

Five column headers contain literal `\n` line breaks in the source (`School \nYear`, `System \nID`, `School \nID`, `Total \nStudents`, `Chronically Absent \n(10% or more)`). The transform must rename these explicitly — partial substring matches will silently miss them. Recommended rename map:

```python
"School \nYear" -> "year"
"System \nID" -> "district_code"
"System Name" -> "district_name"
"School \nID" -> "school_code"
"School Name" -> "school_name"
"Total \nStudents" -> "num_students"
"Chronically Absent \n(10% or more)" -> "chronically_absent_rate"
"Average Daily Absenteeism Rate" -> "average_daily_absenteeism_rate"
"Average Daily Attendance Rate" -> "average_daily_attendance_rate"
```

### Suppression Marker Dtype Drift

`Chronically Absent`, `Average Daily Absenteeism Rate`, and `Average Daily Attendance Rate` are read by polars as `Float64` in some sheet/year combinations and as `String` (Utf8) in others, depending on whether `TFS` happens to appear where polars' schema inference samples that file/sheet. The dtype is an inference artifact — the cells themselves always hold the literal string `TFS` (never an empty cell; see Suppression Markers). When polars infers Float64 the `TFS` cells surface as nulls; when it infers String they surface as `TFS`:

| Sheet | Year-by-year dtype pattern |
|-------|-----------------------------|
| `All Students` | Float64 in **every** year (the few `TFS` cells — 2018: 2, 2021: 1, 2022: 1, 2023: 2, 2024: 5, 2025: 4, 2026: 3; none in 2019–2020 — surface as nulls after inference). |
| `Grade Level` | Float64 in 2018, 2019, 2020, 2022, 2025 (both copies), 2026; String (Utf8) in 2021, 2023, 2024. `TFS` is present in **every** year (285–342 cells) regardless of the inferred dtype. |
| `Subgroups` | String (Utf8) with `TFS` markers in **every** year (2025 revised and 2026 included). |

Use `cast(pl.Float64, strict=False)` after first reading — `strict=False` coerces `TFS` to null directly. Apply the cast unconditionally to all three rate columns regardless of which dtype polars infers for that file/sheet, so the transform stays robust if the dtype pattern shifts in a future year.

### Geography Sentinels

State and district aggregate rows use the literal string `"All"` in `System ID` / `School ID` (and the names `"State of Georgia"` / `"All Schools"`). Per `src/etl/education/CLAUDE.md`, these must become NULL in gold according to the detail-level rules:

| Detail Level | bronze pattern | district_code | school_code |
|-------------|----------------|---------------|-------------|
| state | System ID = "All" AND School ID = "All" | NULL | NULL |
| district | System ID = digits AND School ID = "All" | zfill(3) of bronze value | NULL |
| school | System ID = digits AND School ID = digits | zfill(3) of bronze value | zfill(4) of bronze value |

There are no `(System ID = "All", School ID != "All")` rows in any year — that "other" cell of the matrix is always 0.

### ID Width Variation

`System ID` is **not** uniformly 3 digits: 183 of the 244 distinct system codes are 3-digit traditional districts (601-799 etc.), but 61 are 7-digit state-charter / state-specialty system codes (e.g., `7820618` "State Specialty Schools I- Coastal Plains"). Per the education domain convention, apply `.str.zfill(3)` — this pads 1-3 digit values to 3 characters while leaving 7-digit codes untouched. **Do not truncate** with `.str.slice(0, 3)`. (Re-counted 2026-10-25 across all 9 files, every sheet: 247 distinct system codes — 182 3-digit, 65 7-digit; the 2026 file adds 4 new 7-digit codes. Only digit strings and `"All"` appear.)

`School ID` appears as either 3-digit (267 distinct codes) or 4-digit (219 distinct codes); GaDOE represents 4-digit codes with a stripped leading zero in some cases (e.g., `"618"` is stored, but the canonical form is `"0618"`). The education domain's `.str.zfill(4)` recommendation correctly handles this — 3-digit values pad to 4-digit, and existing 4-digit values are unchanged. There are no 1- or 2-digit school IDs. (Re-counted 2026-10-25 across all 9 files: 489 distinct school-ID strings — 270 3-digit, 219 4-digit; still no 1- or 2-digit IDs and no non-digit IDs.)

Four school-name groups switched school codes across years (e.g., Armuchee Elementary in district `657` appears as both `"402"` and `"195"` in different years — these are real GaDOE renumbering events, not zfill collisions). The dimension build should accept either code as valid; downstream joins should use `(district_code, school_code)` composite keys.

### Demographic Mapping to Global Dimension

The bronze `Subgroup` strings need to be mapped onto the global demographic codes in `data/gold/_dimensions/demographics.parquet`. All required codes are already present in the current global dimension. Mapping required (no unmapped values should remain):

| Bronze Subgroup | Gold `demographic` code |
|-----------------|--------------------------|
| `All` | `all` |
| `Female` | `female` |
| `Male` | `male` |
| `Kindergarten` | `kindergarten` |
| `Grade 1` ... `Grade 12` | `grade_1` ... `grade_12` |
| `American Indian/Alaskan Native` | `native_american` |
| `Asian/Pacific Islander` | `asian_pacific_islander` (combined bucket — see Asian/PI note in Categorical Columns) |
| `Black` | `black` |
| `Hispanic` | `hispanic` |
| `Multi-Racial` | `multiracial` |
| `White` | `white` |
| `Economically Disadvantaged` | `economically_disadvantaged` |
| `English Learner` | `english_learners` (bronze is singular, dimension is plural) |
| `Homeless` | `homeless` |
| `Migrant` | `migrant` |
| `Student with Disabilities` | `students_with_disabilities` (bronze is singular, dimension is plural) |
| `Student without Disabilities` | `students_without_disabilities` (bronze is singular, dimension is plural) |
| `Military Connected Students` (2025 revised +) | `military_connected` (existing dimension key, category `military`; through the shared alias `MILITARY CONNECTED STUDENTS`) |
| `Grades K-5`, `Grades 6-8`, `Grades 9-12` (2025 revised +) | — no dimension key; roll-ups of the single grades (see "Row-content additions") — exclude, recorded on the manifest |

The global demographics dimension currently has 40 codes including `asian_pacific_islander`, `asian`, and `pacific_islander` separately — confirmed at report-generation time. For this topic, use only `asian_pacific_islander` (the combined bucket); never emit `asian` or `pacific_islander` separately because bronze does not provide that split.

### Year Representation

`School \nYear` is already an `Int64` matching the filename (e.g., 2025 in `Attendance Dashboard Data - 2025.xlsx`). It represents the spring (ending) year of the school year (school year 2024-2025 → 2025). Cast to `pl.Int32` for gold per education domain conventions.

### Percentage Scale

All three rate columns are already on the 0-1 scale across every file and every sheet — verified by min/max statistics on every year (max observed value is exactly 1.0 in `Chronically Absent`; max ADAR is 0.763; max ADAttR is 1.0). **No scaling transformation is needed.** Do NOT divide by 100; do NOT multiply by 100. Just preserve the float values as-is.

### Mathematical Redundancy of Attendance vs. Absenteeism

`Average Daily Attendance Rate ≡ 1 - Average Daily Absenteeism Rate` row-by-row in every file, within rounding tolerance: maximum observed deviation `|adar + adattr - 1|` is **0.001** across every year and sheet (caused by independent rounding of each rate to 3 decimal places at publication). Both columns are still useful in gold (they answer slightly different questions and avoid forcing analysts to recompute), but the transform should author a contract `quality_checks=` invariant confirming `attendance + absenteeism ≈ 1.0` (within 0.005 tolerance, generous enough to swallow rounding) for non-suppressed rows. (There are no per-topic `validate.py` files — cross-column invariants live in the ODCS contract's quality SQL, executed on every validation run.)

### No Missing Years / Coverage

All 9 school years from 2018 through 2026 are present (no COVID gap — unlike CCRPI, attendance reporting continued through the pandemic). Row counts grew modestly year-over-year through 2024 as new schools opened; 2026 has slightly fewer entities than 2025 (2,530 vs 2,536 `All Students` rows) and a smaller state enrollment (1,712,192 vs 1,749,935, -2.2%), with state chronic absenteeism down from 0.195 to 0.177.

### Read Me Sheet — Skip

The `Read Me` sheet is documentation only (definitions, the `TFS` acronym). It must not be ingested into gold; the transform should explicitly target the three data sheets by name (`"All Students"`, `"Grade Level"`, `"Subgroups"`).

### `Group` Column Is Disposable After Demographic Mapping

The `Group` column is redundant once `Subgroup` has been mapped to a `demographic` code — every gold `demographic` value implies a unique category. Drop `Group` after the demographic mapping is applied (do not carry it into the fact table). From the revised 2025 file on, `Group = "Grade Bands"` is also the cleanest marker for the band rows to exclude (the band `Subgroup` labels `Grades K-5` etc. would serve too).

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| `School \nYear` | fact_key | `year` | Cast to `pl.Int32`. Already matches filename year. |
| `System \nID` | fact_key | `district_code` | Cast to `pl.Utf8`, then map `"All"` → NULL for state rows, then `.str.zfill(3)`. Pads 3-digit codes while preserving 7-digit charter/state-specialty codes. |
| `System Name` | dimension_attribute | — | Goes to `districts.parquet` dimension. Title case already. Drop from fact. |
| `School \nID` | fact_key | `school_code` | Cast to `pl.Utf8`, then map `"All"` → NULL for state/district rows, then `.str.zfill(4)`. Handles both 3-digit (leading-zero-stripped) and 4-digit codes. |
| `School Name` | dimension_attribute | — | Goes to `schools.parquet` dimension. Title case already. Drop from fact. |
| `Group` | not_in_gold | — | Used during transform to identify which sheet contributed the row (and, from 2025 revised, the `Grade Bands` rows to exclude), but redundant with `Subgroup` once `Subgroup` is mapped to a `demographic` code. Drop after the demographic mapping is applied. |
| `Subgroup` | fact_key | `demographic` | Map to global `demographics.parquet` codes per the table above (`Military Connected Students` → `military_connected` from 2025; `Grades K-5/6-8/9-12` excluded). FK to demographics dimension. |
| `Total \nStudents` | fact_metric | `num_students` | `pl.Int64`. Enrollment denominator; never null. Canonical name per data-cleaning-standards §16 (`num_students` for an enrollment/attendance denominator; `total_students` and `student_count` are explicitly forbidden variants — `src/utils/vocabulary.py` maps `student_count` → `num_students`) — matches the current contract and emitted gold. The v1 contract used `student_count` before commit `38f21e24` standardized on `num_students`. |
| `Chronically Absent \n(10% or more)` | fact_metric | `chronically_absent_rate` | `pl.Float64`, 0-1 scale (NOT a percentage). Cast `TFS` → null via `.cast(pl.Float64, strict=False)`. |
| `Average Daily Absenteeism Rate` | fact_metric | `average_daily_absenteeism_rate` | `pl.Float64`, 0-1 scale. Cast `TFS` → null. |
| `Average Daily Attendance Rate` | fact_metric | `average_daily_attendance_rate` | `pl.Float64`, 0-1 scale. Cast `TFS` → null. Equal to `1 - average_daily_absenteeism_rate` within ≤ 0.001 rounding tolerance for non-suppressed rows; preserve to avoid forcing analysts to recompute. |

The fact table will have one row per `(year, district_code, school_code, demographic)` tuple, partitioned per `data/gold/education/attendance_dashboard/year=YYYY/{schools,districts,states}.parquet` per the education gold output format.

## Corrections

- **2026-06-12 (transform authoring)**: The recommended gold name for `Total \nStudents` was originally `total_students`, which is an explicitly forbidden variant under data-cleaning-standards §16 — the canonical name for an enrollment/attendance denominator is **`student_count`** (also the name used by the v1 contract and gold). Corrected in the rename map and the Gold Schema Classification table. Also replaced the stale reference to a per-topic `validate.py` (no such files exist; the attendance/absenteeism complement invariant is authored as a contract `quality_checks=` entry, executed by the generic validator on every run).
- **2026-09-05 (data review)**: The 2026-06-12 entry above, the rename map, and the Gold Schema Classification row named the enrollment denominator `student_count`. That was the v1 contract name; commit `38f21e24` (2026-06-24) standardized on **`num_students`** — current §16 mandates `num_students` for an enrollment/attendance denominator and `src/utils/vocabulary.py` registers `student_count` as a forbidden variant. The transform, contract, and gold use `num_students`; the rename map and classification row are corrected in place.
- **2026-09-05 (data review)**: The Suppression Markers table, the 2025 Null Counts table, and the Suppression Marker Dtype Drift table said suppression arrives as numeric nulls in `All Students` (every year) and in `Grade Level` for 2018/2019/2020/2022/2025, with `TFS` strings only in `Subgroups` and `Grade Level` 2021/2023/2024. Raw reads (`dtype=str`, no `na_values`) of all 24 file/sheet combinations show suppression arrives **only** as the literal string `TFS` — empty-cell count 0 everywhere (`All Students` `TFS`: 2018: 2, 2021: 1, 2022: 1, 2023: 2, 2024: 5, 2025: 4; `Grade Level` `TFS`: 297–327 every year; `Subgroups` 2025: 6,437). The earlier counts were right; the form was a polars dtype-inference artifact. All three tables are corrected in place; per-year `TFS` totals equal gold NULL counts exactly.
- **2026-10-25 (refresh review)**: The Asian / Pacific Islander check said "Five of the six race buckets are present" and then listed six. All six are present in every file; corrected in place. The same refresh also recorded the suppression cut observed in all 9 files (rates `TFS` exactly when `Total Students` < 15), now a contract quality check.

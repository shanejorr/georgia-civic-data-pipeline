# state_charter_accountability_designations — Bronze Data Structure

## Overview

- Topic: state_charter_accountability_designations
- Source: scsc (State Charter Schools Commission of Georgia, Comprehensive Performance
  Framework summary results, via the Georgia Data Analytics Center)
- Files: 1 file (`scsc_school_summary_data.csv`, 240 rows) spanning school years 2019-20
  to 2024-25
- Unreadable files: none
- Year representation: column `school_year`, string `"YYYY-YYYY"`; gold `year` = ending
  year (2020–2025)
- Filename-to-data year offset: no year in the filename (one multi-year file)
- Detail levels: one row per state charter school (single-school charter district code
  `system_id`) × school year, with three designation columns (wide)
- Percentage scale: none (no numeric measures)
- Checksums generated: 2026-10-27

## Source Provenance

From `_provenance.md` (written by `src/etl/education/scsc/download.py`):

- **Source URL**: https://data.insights.georgia.gov/doe/scsc/scsc_data.zip, the "Data
  Download" of GDAC's SCSC Accountability Dashboard
  (https://prod.insights.georgia.gov/views/StateCharterSchoolsCommission/DB-AllSchools,
  linked from https://gdac.georgia.gov/education and from the SCSC CPF page,
  https://scsc.georgia.gov/state-charter-school-accountability-renewal/scsc-comprehensive-performance-framework).
  This file is the zip member `scsc_data/scsc_school_summary_data.csv`, extracted
  unchanged.
- **Zip**: `Last-Modified: Thu, 17 Sep 2026 15:58:40 GMT`, 153,519 bytes, SHA-256
  `494d5bad869c4622a1717d3f26848d4d9c49c8c14aaf245085b73d9ae805a6e4`; copy at
  `../_reference/scsc_data.zip`.
- **Retrieved**: 2026-10-27T15:40:54Z (UTC)
- **Method**: scripted fetch (`uv run python -m src.etl.education.scsc.download`)
- **Other zip members**: `scsc_academic_data.csv` and `scsc_financial_data.csv` feed the
  sibling topics `education/scsc/state_charter_academic_comparison` and
  `education/scsc/state_charter_financial_performance`. `scsc_operations_data.csv` (a
  later topic) and `scsc_enrollment_data.csv` (duplicates enrollment topics already
  served) exist in the zip and were **left out**.
- **Reference documents** (in `../_reference/`, cited by file and PDF page): the CPF
  frameworks 2019-20 to 2025-26, the all-schools CPF reports 2019-20 to 2024-25 (all
  found), and the 2024-25 accountability presentation.

## File Checksums

Generated: 2026-10-27

| File | SHA-256 |
|------|---------|
| scsc_school_summary_data.csv | 1e85761c08f33c82a0761052a39748d3a71fb82c1042f7e30644ebbe7f2a57bf |

## Summary

SCSC's overall CPF designation for each state charter school, year and area: did the
school meet the Commission's **academic** standard (outperforming the schools its students
would otherwise attend), its **financial** standard, and its **operations** standard? These
designations are the basis of SCSC's published headlines (2024-25: 28 of 48 schools
outperformed their comparison zone, 22 of 48 met financial standards, 42 of 48 met
operational standards; CPF page "2024-2025 Performance Highlights" and
`scsc_accountability_presentation_2024-25.pdf` p.40).

## Measure-Family Assessment

- **Families found**: 1 (a categorical outcome; no numeric measure)
- **Verdict**: SINGLE TOPIC, **metric-free**

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | SCSC's annual CPF designation of a school in one area | none (`designation` is a grain categorical) | none | this topic |

Shane's decisions: **no key metric and no metric columns at all**; do not invent a
numeric column. `designation` is a grain categorical, so every row is one school, year,
area and designation, and counting rows by `area` and `designation` answers "how many
schools met the standard".

## Eras

One column era: the same 13 columns every year. The designation **vocabulary** changed
for the academic area in 2023-24.

### Era 1: 2019-20 to 2024-25 (all years)

| Column | Description |
|--------|-------------|
| system_id | GOSA district code of the single-school charter district, 7 digits (unquoted in this file) |
| school_name | Current school name (one spelling per school, repeated on every year) |
| grades_served | Current grade span; Excel turned several spans into dates (`10-Jun` = 6–10, `12-Apr` = 4–12, `12-Jun` = 6–12, `8-Jun` = 6–8, `8-May` = 5–8) |
| address, city, zip | Current school address |
| grade_band | Current grade bands served (`E`, `E,M`, `E,M,H`, `M`, `M,H`) |
| charter_term | Current charter term (e.g. `July 2025 - June 2030`) |
| attendance_zone | Current attendance zone in words (`Statewide`, county lists, …) |
| school_year | `"YYYY-YYYY"` |
| academic_designation | Academic area designation (empty in 32 rows; `NA` in 1) |
| financial_designation | Financial area designation |
| ops_designation | Operations area designation |

The eight school-attribute columns (`school_name` through `attendance_zone`) hold **one
value per school, repeated on every year row** (checked: no school has two values in any
of them). They describe the school today, not the year.

#### Sample Data

```
shape: (5, 13)
│ system_id ┆ school_name                           ┆ grades_served ┆ address                          ┆ city         ┆ zip   ┆ grade_band ┆ charter_term          ┆ attendance_zone                                    ┆ school_year ┆ academic_designation ┆ financial_designation ┆ ops_designation │
│ 7830410   ┆ Atlanta Heights Charter School        ┆ KG - 08       ┆ 3712 Martin Luther King Jr Dr SW ┆ Atlanta      ┆ 30331 ┆ E,M        ┆ July 2022 - June 2027 ┆ APS                                                ┆ 2023-2024   ┆ Meets                ┆ Approaches            ┆ Approaches      │
│ 7820212   ┆ Cherokee Charter Academy              ┆ K-8           ┆ 2126 Sixes Road                  ┆ Canton       ┆ 30114 ┆ E,M        ┆ July 2018 - June 2024 ┆ Bartow County, Cherokee County, Cobb County, …     ┆ 2023-2024   ┆ Varied               ┆ Does Not Meet         ┆ Meets           │
│ 7830210   ┆ Pataula Charter Academy               ┆ KG - 12       ┆ 18637 Hartford St                ┆ Edison       ┆ 39846 ┆ E,M,H      ┆ July 2024 - June 2029 ┆ Baker, Clay, Calhoun, Early, Miller, Randolph, …  ┆ 2021-2022   ┆ Meets                ┆ Meets                 ┆ Meets           │
│ 7820412   ┆ Georgia Connections Academy           ┆ KG - 12       ┆ 2763 Meadow Church Rd            ┆ Duluth       ┆ 30097 ┆ E,M,H      ┆ July 2022 - June 2027 ┆ Statewide                                          ┆ 2022-2023   ┆ Meets                ┆ Meets                 ┆ Meets           │
│ 7820619   ┆ Utopian Academy for the Arts -Trilith ┆ 8-Jun         ┆ 255 Veterans Parkway             ┆ Fayetteville ┆ 30214 ┆ M          ┆ July 2023 - June 2028 ┆ Statewide                                          ┆ 2023-2024   ┆ Exceeds              ┆ Meets                 ┆ Meets           │
```

#### Statistics

No numeric measures. `system_id` (inferred Int64 by default; read as string): min
7820110, max 7830649. `zip` (inferred Int64): 30032–39886.

#### Null Counts

`academic_designation`: 32 empty (30 in 2019-20, 1 in 2022-23, 1 in 2023-24). Every other
column: 0.

#### Categorical Columns

| Column | Distinct Values (row counts) |
|--------|----------------|
| school_year | 2019-2020: 30, 2020-2021: 35, 2021-2022: 37, 2022-2023: 41, 2023-2024: 49, 2024-2025: 48 |
| academic_designation | Meets 117, Exceeds 36, Does Not Meet 21, Approaches 20, Varied 13, NA 1, (empty) 32 |
| financial_designation | Meets 163, Approaches 51, Does Not Meet 26 |
| ops_designation | Meets 164, Approaches 48, Does Not Meet 28 |
| grade_band | E 22, E,M 127, E,M,H 69, M 9, M,H 13 |
| grades_served | 14 values (see column table) |
| school_name | 51 values (one per school) |

By year:

| Year | academic_designation | financial_designation | ops_designation |
|---|---|---|---|
| 2019-20 | (empty) 30 | Meets 23, Approaches 3, Does Not Meet 4 | Meets 29, Approaches 1 |
| 2020-21 | Meets 31, Approaches 2, Does Not Meet 2 | Meets 32, Approaches 1, Does Not Meet 2 | Meets 26, Approaches 7, Does Not Meet 2 |
| 2021-22 | Meets 31, Approaches 2, Does Not Meet 4 | Meets 30, Approaches 2, Does Not Meet 5 | Meets 23, Approaches 11, Does Not Meet 3 |
| 2022-23 | Meets 35, Approaches 4, Does Not Meet 1, (empty) 1 | Meets 33, Approaches 2, Does Not Meet 6 | Meets 13, Approaches 16, Does Not Meet 12 |
| 2023-24 | Exceeds 17, Meets 11, Varied 9, Approaches 4, Does Not Meet 7, (empty) 1 | Meets 23, Approaches 22, Does Not Meet 4 | Meets 31, Approaches 9, Does Not Meet 9 |
| 2024-25 | Exceeds 19, Meets 9, Varied 4, Approaches 8, Does Not Meet 7, NA 1 | Meets 22, Approaches 21, Does Not Meet 5 | Meets 42, Approaches 4, Does Not Meet 2 |

"Exceeds" and "Varied" begin in 2023-24 with that year's framework
(`scsc_cpf_framework_2023-24.pdf` p.3: Exceeds = outperforms by 10 or more points; Varied
= "performance varies across grade bands"; the 2024-25 framework p.3: Varied = meets in
one grade band and does not meet in another). Financial and operations designations use
Meets / Approaches / Does Not Meet in every year.

#### Suppression Markers

None in the designation columns other than the empty and `NA` academic values below.

## Detail Levels

One level: the state charter school, keyed by `system_id`. All 51 ids are in the local
districts dimension (40 `commission_charter`, 11 `state_charter`), each with exactly one
school. No aggregate rows. Gold publishes **district-level rows only**: `district_code` =
`system_id` as a string (`zfill(3)` is a no-op), `school_code` NULL.

## Year Representation

`school_year` `"2024-2025"` → gold `year` 2025. Years 2020–2025.

## ETL Considerations

1. **Read all-string** (`infer_schema_length=0`): default inference reads `system_id` and
   `zip` as Int64.
2. **Reshape wide → long.** Unpivot the three designation columns into `area`:
   `academic_designation` → `academic`, `financial_designation` → `financial`,
   `ops_designation` → `operations`. 240 × 3 = **720 rows**; exactly one row per school,
   year and area.
3. **`designation`** (grain categorical): Exceeds → `exceeds`, Meets → `meets`,
   Approaches → `approaches`, Does Not Meet → `does_not_meet`, Varied → `varied`; empty
   and `NA` → **`not_rated`** (so counts keep their denominator). Record the map with
   `record_categorical` (the empty value under a visible label such as `(empty)`).
   Assert no other value; `exceeds`, `varied` and `not_rated` occur only for
   `academic`.
4. **The 33 `not_rated` academic rows** (reasons for the contract):
   - **2019-20, all 30 schools**: Georgia Milestones were not given (COVID), so no
     academic data exist (CPF page "Notes About Files 2019-2020";
     `scsc_cpf_report_all_schools_2022-23.pdf` p.27 note).
   - **DeKalb Brilliance Academy (7830637), 2022-23**: the report gives Academic
     Performance "Not Available": "All relevant data components to generate a Grade Band
     Score are not available (NA)" (`scsc_cpf_report_all_schools_2022-23.pdf` pp.99–100;
     year 2 of its first term).
   - **Sankofa Montessori (7830646), 2023-24**: the report gives Academic Performance
     "Not Available", every grade-band designation NA (`scsc_cpf_report_all_schools_2023-24.pdf`
     pp.306–307; its first rated year).
   - **Excelsior Village Academies (7830648), 2024-25**: the download says `NA`, and its
     academic rows in `scsc_academic_data.csv` have no charter score (Content Mastery
     `TFS`, Grade Band Score and Progress `NA`). **The CPF report disagrees**: its cover
     and academic page say "Does Not Meet Standards" while every grade-band designation
     reads NA (`scsc_cpf_report_all_schools_2024-25.pdf` pp.123–124). Gold follows the data
     download (`not_rated`); say in the contract that SCSC's report lists this school as
     Does Not Meet. This does not change the 2024-25 headline (it is neither Exceeds nor
     Meets either way). **Decision (Shane accepted the recommendation, 2026-10-27):** keep
     the download's value: the academic topic has no charter score for the school that
     year, so nothing in the data supports a rating.
5. **No metric columns, no key metric** (Shane's decision). The table is
   `year`, `district_code`, `school_code`, `area`, `designation`. The contract emitter
   allows a fact table with no metric columns (it raises only when metrics exist without a
   key metric), and the registry, REST, MCP and Data Talk tolerate an empty `key_metric`,
   but **no served fact topic has done this yet**: if the emitter, the generic validator,
   `scripts/check_contracts.py`, the FK sweep or the review skills fail on a metric-free
   table, make the smallest general fix in shared code (never a per-topic workaround) and
   add a test beside the existing ones.
6. **`explorer: false`** is set in `topic-status.yaml` (the Data Explorer charts a key
   metric; this table has none).
7. **Headline check (must hold in gold):** for 2025, `academic` `exceeds` 19 + `meets` 9 =
   **28** of 48; `financial` `meets` **22** of 48; `operations` `meets` **42** of 48.
8. **Cross-topic check:** every `financial` designation equals the one implied by the
   sibling topic `state_charter_financial_performance`'s indicator totals (through 2022-23:
   fiscal viability ≥ 80 Meets, 70–79 Approaches, < 70 Does Not Meet; from 2023-24: both
   indicators ≥ 80 Meets, both < 70 Does Not Meet, else Approaches). Verified for all 240
   school-years from bronze on 2026-10-27.
9. **Not in gold** (school attributes, not yearly outcomes): `school_name`,
   `grades_served` (Excel-mangled spans), `address`, `city`, `zip`, `grade_band`,
   `charter_term`, `attendance_zone`. They hold today's value on every year. Candidates
   for later districts-dimension attributes (charter term, attendance zone, grade bands);
   the dimensions are not changed in this run.
10. **No duplicates**: `(system_id, school_year)` is unique (0 duplicates).
11. Designations are SCSC's own judgments under each year's framework (see the sibling
    topics for the scores behind them); the academic designation compares the school with
    its comparison zone, not with a fixed bar. SCSC's 2024-25 presentation (p.16) restates
    the 2022-23 and 2023-24 academic designations under the 2024-25 rules; gold keeps each
    year's own (the original 2023-24 report agrees with gold for all 49 schools).
12. **Coverage gaps in the first two years** (found by the Claude data review,
    2026-10-27; stated in the contract): the data download omits schools that SCSC's CPF
    reports rate. Coastal Plains Charter High School, Foothills Education Charter High
    School and Mountain Education Charter High School are rated in 2019-20 and 2020-21,
    and Harriet Tubman School of Science and Tech in 2020-21
    (`scsc_cpf_report_all_schools_2019-20.pdf` pp.134, 218, 470;
    `…2020-21.pdf` pp.60, 90, 130, 160). Gold 2020 has 30 of 33 rated schools and 2021
    35 of 39. Harriet Tubman (7830629) is in the zip's enrollment CSV for 2020-21 but not
    in the summary CSV. From 2021-22 on, the report school counts equal the download's.
13. **Zest Preparatory Academy (7830645) and RISE Preparatory Charter School (7830647),
    2023-24 financial:** the download says Does Not Meet; the 2023-24 report covers
    (pp.377, 291) say financial "Not Available*", footnoted "No Financial scores are
    available because the school has failed to submit an independent financial audit for
    fiscal year 2024." Gold keeps the download's value (the points in the financial topic
    also give Does Not Meet) and the contract states the conflict. With Excelsior 2024-25
    (item 4), these are the only 3 of 240 school-years where gold differs from the report
    covers. **Decision (Shane accepted the recommendation, 2026-10-27):** keep the
    download's value; the financial topic's bronze doc (item 9a) has the full comparison.

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| system_id | fact_key | district_code | FK to districts dimension; string |
| — | fact_key | school_code | Always NULL (district-only topic) |
| school_year | fact_key | year | Int32 ending year |
| (column name of the three designation columns) | fact_categorical | area | `academic` / `financial` / `operations` (unpivot) |
| academic_designation, financial_designation, ops_designation | fact_categorical | designation | `exceeds`/`meets`/`approaches`/`does_not_meet`/`varied`/`not_rated`; grain column |
| school_name | dimension_attribute | — | In the districts/schools dimensions |
| grades_served, address, city, zip, grade_band, charter_term, attendance_zone | not_in_gold | — | Current school attributes repeated per year; candidate dimension attributes, not changed here |

### Gold table summary

- Grain: `year`, `district_code`, `school_code`, `area`, `designation` (exactly one row per
  `year`, `district_code`, `area`)
- Rows: 720 (2020: 90, 2021: 105, 2022: 111, 2023: 123, 2024: 147, 2025: 144); 51 schools
- Key metric: none; metric columns: none

### Quality checks to author (§15b)

1. `school_code_always_null`.
2. Exactly one row per `(year, district_code, area)`.
3. Every school-year has all three areas.
4. `exceeds`, `varied` and `not_rated` appear only for `area = 'academic'`.
5. `exceeds` and `varied` appear only from 2024.
6. Every 2020 `academic` row is `not_rated`.

# student_mobility_rate — Bronze Data Structure

## Overview

- Topic: student_mobility_rate
- Source: gosa (publisher now GOEWS, formerly GOSA)
- Files: 28 files spanning 2012–2025 — **two download families** in one bronze directory:
  - `student_mobility_rates_district_YYYY.xls` (14 files, 2012–2025) — the GOSA district-level mobility download.
  - `student_mobility_rates_school_YYYY.xls` (13 files, 2012–2024) plus `student_mobility_rates_school_2025.xlsx` (2025 is published as `.xlsx`, not `.xls`) — the GOSA school-level mobility download.
  The two families are distinct GOSA downloads with **identical metric semantics** (the same churn rate, percent scale 0–100); the only difference is detail level (one row per district vs one row per school). The transform routes each file by the `_district_` / `_school_` infix in its filename.
- Unreadable files: none.
- Year representation: Year is encoded in the filename only (`student_mobility_rates_{district,school}_YYYY.xls[x]`). There is **no year column inside any file** in either family, including the 2025 files.
- Filename-to-data year offset: No in-file year column to compare; the filename year is the **ending calendar year** of the school year (e.g., `..._2025.xls` = school year 2024–25), per GOSA convention shared with the `attendance` topic. The 2025 files were fetched from GOEWS's `/2025/` download folder, consistent with this.
- Detail levels: **school** (school family — one row per school) and **district** (district family — one row per district). In the merged gold fact table school rows carry both geography keys and district rows have a NULL `school_code` (detail level implicit in the parquet filename, dropped on export). No statewide rollup rows exist in either family.
- Percentage scale: 0–100 for the rate columns (`mobility_rate` / `mobility`, and from 2025 `entryrate` / `exitrate`). The transform divides the mobility rate by 100 onto the 0–1 scale (`unit: ratio` — values may legitimately exceed 1.0 at high-churn schools). The 2025 count columns (`sch_enter_churn`, `sch_exit_churn`, `sch_churn`, `fte_count`) are plain integer counts.
- Checksums generated: 2026-10-25

> **Note on the 2014 anomaly.** The `student_mobility_rates_district_2014.xls` file is byte-identical to `student_mobility_rates_school_2014.xls` (same SHA-256, `785e7ac…`): the district family's 2014 file is actually a **school-level** export (2,261 rows keyed by `sys_sch`/`school_name`), not a district export. It carries no enrollment counts, so GOSA's official district-level 2014 rate cannot be reconstructed from it. The merged transform detects this file as the school-level anomaly era and **drops the district-family 2014 file** (the school family's identical 2014 file supplies 2014's school-level rows). The merged fact table therefore has a 2014 district gap but full 2014 school coverage.

> **Note on the 2025 files (refresh 2026-10-24).** GOEWS's 2024–25 release adds the **components of the rate** to both families: the entry and exit rates, the entry/exit/total churn counts, and the fall FTE count denominator. `mobility` keeps its name and meaning. The school file also gains explicit `school_district_cd` and `school_id` columns beside the compound `sys_sch`. These are new eras (District Era 5, School Era D below). The held 2024 files match the files GOEWS currently publishes for 2023–24 (no revisions; checksums unchanged since 2026-05-22).

## Source Provenance

- **Source URL**: https://goews.georgia.gov/dashboards-data-report-card/downloadable-data (GOEWS, formerly GOSA, Downloadable Data page; `gosa.georgia.gov` redirects there). Files are served from `https://download.gosa.ga.gov/<year>/<file>`.
- **2012–2024 files**:
  - **Retrieved**: unknown — predates provenance tracking.
  - **Method**: manual download (assumed; not recorded at acquisition time).
  - The 2024 files were re-checked against the publisher's current 2023–24 files on 2026-10-24: identical, no revision.
- **2025 files** (school year 2024–25):
  - `student_mobility_rates_district_2025.xls` ← https://download.gosa.ga.gov/2025/2025_district_mobility_for_display.xls
  - `student_mobility_rates_school_2025.xlsx` ← https://download.gosa.ga.gov/2025/2025_school_mobility_for_display.xlsx
  - **Retrieved**: 2026-10-24.
  - **Method**: scripted fetch (curl) of the publisher's download links, read from the download page that day; renamed to this directory's naming pattern.

## File Checksums

Generated: 2026-10-25

### District family (`student_mobility_rates_district_YYYY.xls`)

| File | SHA-256 |
|------|---------|
| student_mobility_rates_district_2012.xls | 17df70b7fb048cdd195f0c327363aac4f0ec5ae31aa2d8ee385a676bbec56901 |
| student_mobility_rates_district_2013.xls | bf588d6a72503caac1c9b3004737c6bfcce2af46b4ecb0bcbc01edcefb9682e7 |
| student_mobility_rates_district_2014.xls | 785e7ac52f25d54732e1671f99c25d61e33311a51a9d8aba406756d8bd8b5eb6 |
| student_mobility_rates_district_2015.xls | d2d278c510b29112a5a1c6e6dc31193d377564819b7ede8135062af74c3d358b |
| student_mobility_rates_district_2016.xls | 44f4b0905f13c001bdd82c480a29610f562b658fa46fb92e938628ea9fd7aca9 |
| student_mobility_rates_district_2017.xls | e92f1801d6ec22faa5953a0a7a12f561ff11f6b2e14e8d156e48dd23d6e54d42 |
| student_mobility_rates_district_2018.xls | 88fe35315dc55885815270825b9de122cbf82c3045c23ed7b8084b698b439506 |
| student_mobility_rates_district_2019.xls | 0c48422acb79f9ed24904ce9d7b08f1e09644bb4592095230dfd1024e663511e |
| student_mobility_rates_district_2020.xls | d1b9a08cfeb124a795e6d5955b0c33bd60bd397ebf18dd8fce3cca82f4d224d1 |
| student_mobility_rates_district_2021.xls | 8ca1142afeeca5c937f85447ffe7831e5b0a4218a72815e1baef9bc68e9ac514 |
| student_mobility_rates_district_2022.xls | a650fc51e6d22ea45d00e04f23de347600a80972c39f0904d92f1063a3fa9e8f |
| student_mobility_rates_district_2023.xls | efd57a21b5218ca0a4e97c471bb04249bb544ecc96f280ee44e36df4c6c11be7 |
| student_mobility_rates_district_2024.xls | 5e7764bdd2122b6670a44fdc9a2bc011fc2971265ecc6ac87e0e61796bfc3fa2 |
| student_mobility_rates_district_2025.xls | f7ccaf2c6810b0af741d092fe588dcaeccee2ef983277ef91b33799cdb66f439 |

### School family (`student_mobility_rates_school_YYYY.xls`, 2025 `.xlsx`)

| File | SHA-256 |
|------|---------|
| student_mobility_rates_school_2012.xls | 9f9e09e293f560ac2d6e53b4598ee6927908e9d4ababf337ac9294e4e6ed2e70 |
| student_mobility_rates_school_2013.xls | 0fe058624cabecd4ac895c95b73489a300789eb12333adfc7b946b6c815d6da2 |
| student_mobility_rates_school_2014.xls | 785e7ac52f25d54732e1671f99c25d61e33311a51a9d8aba406756d8bd8b5eb6 |
| student_mobility_rates_school_2015.xls | 6fbb906bcc0131ec15f7231df02238740e91cbdb18bc10e0fddb429ba931a796 |
| student_mobility_rates_school_2016.xls | 087a96fe2c60b47eb11e58fafba549c5569802da5ad56461465d90a4f2140386 |
| student_mobility_rates_school_2017.xls | b3cfa41395e39f7cb4df8f42e51b126faf757fcd6efb854d32d487058f694bdb |
| student_mobility_rates_school_2018.xls | 075bbe1f28a8b1d7dd398a20f828da9f313fd0861dd93364d5f6d4d9ee7efe29 |
| student_mobility_rates_school_2019.xls | 6f1f043e9f6018fbd6a66568a9e6f1e38f6efdf8f51f4d438887aba7069984d7 |
| student_mobility_rates_school_2020.xls | 61c641ed4add4b2cb04916c06ab47441756bf91e2fd2198ffdccd007096f0409 |
| student_mobility_rates_school_2021.xls | a33e7396797f16c2c33fed8ffff5a67b2320df5ac6a31aef16f3f81edaaef030 |
| student_mobility_rates_school_2022.xls | ff4e5fb782e9b610c52835ee77d35892e449f82dd138f0c060903b6b75562bbd |
| student_mobility_rates_school_2023.xls | baef799b6960bfdc84111bc7238d77d1bbf9dac9ea0349f7655f08afb51b3df1 |
| student_mobility_rates_school_2024.xls | 975df48a61bb4e1df86411b40d1367e5a78b8c53c8dfc7dce42fda3c7a8733c8 |
| student_mobility_rates_school_2025.xlsx | e7c134d8d677acbfa00a8007bd9895a1cd33fd57c06ba7e256d5b3d85e687f8d |

## Excel Sheet Structure

| File(s) | Sheets | Notes |
|---------|--------|-------|
| both families, 2012–2024 (`.xls`) | `Sheet1` (Data) | Every `.xls` file contains a single data sheet named `Sheet1`. No metadata/legend or pivot sheets. |
| district 2025 (`.xls`) | `Sheet1` (Data) | Same layout: header in row 1, 180 data rows, no title or footnote rows. |
| school 2025 (`.xlsx`) | `Sheet1` (Data) | Same layout in the newer workbook format: header in row 1, 2,302 data rows, no title, footnote, legend, or pivot rows. Cells are typed (integers for codes and counts, floats for rates); the shared reader's all-string read gives `sys_sch` as plain digit strings (`601103`, `7830647647`), same as the `.xls` era. |

The transform reads the only sheet uniformly in every file; no concatenation across sheets is needed.

## Summary

Annual **student mobility rate** (churn rate) for Georgia public schools and districts, published by GOSA/GOEWS for school years 2011-12 through 2024-25. GOSA computes mobility as a churn rate — student entries plus withdrawals between the fall count date and May 1, divided by the fall FTE count — so it counts moves rather than movers and can legitimately exceed 100% at high-churn facilities (alternative schools, DJJ sites, residential treatment centers). From 2024-25 (filename 2025) the files also publish the rate's parts: entry rate and exit rate, the entry, exit and total churn counts, and the fall FTE count. No demographic breakdowns at either level. The two families are merged into one fact table at two detail levels: **school** (one row per school) and **district** (one row per district).

## Measure-Family Assessment

- **Families found**: 1
- **Verdict**: SINGLE TOPIC (unchanged by the 2025 files)

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | A student entering or withdrawing from a school (district) between the fall FTE count date and May 1, over the fall FTE count | `mobility_rate` / `mobility` (2012–2025); from 2025 also `sch_churn`, `fte_count`, `sch_enter_churn`, `sch_exit_churn`, `entryrate`, `exitrate` | `mobility_rate` (current gold key metric) | — (no split) |

Membership of the 2025 columns (§2a): `sch_churn` (numerator) and `fte_count` (denominator) are the key metric's components (criterion 2: `mobility` = `sch_churn` / `fte_count` × 100, verified on every 2025 row to within the published 0.1 rounding); `sch_enter_churn` + `sch_exit_churn` = `sch_churn` exactly on every row (a partition of the numerator, criterion 3); `entryrate` / `exitrate` are those two counts over `fte_count` (same-event variants, criterion 4; `entryrate` + `exitrate` = `mobility` within 0.1). One event, one family. The new columns exist only for 2025 (coverage-test difference, but it is a publication-era difference, not a different event).

## District family eras

The district family carries one rate column on a 0–100 scale through 2024; only column names change across Eras 1–4 (the metric is renamed `mobility` from 2021). Era 5 (2025) adds the rate's components.

### District Era 1: 2012–2013, 2015–2018 — standard district columns

Columns: `school_district_cd`, `school_district_nm`, `mobility_rate`.

| Column | Description |
|--------|-------------|
| school_district_cd | Three-digit GOSA district code (Int64 in the file; e.g., `601` = Appling County). Stringify + zero-pad to 3 chars. |
| school_district_nm | District name (dimension attribute — not in the fact table). |
| mobility_rate | District-level mobility rate, percent scale 0–100 (Float64). |

Every district-level file carries exactly **180 rows** (the identical 3-digit code set 601–793, zero nulls, no 7-digit charter codes). No `ALL`/`Total` summary rows.

### District Era 2: 2014 — school-level anomaly (dropped)

Columns: `sys_sch`, `school_district_nm`, `school_name`, `mobility_rate`. This file is school-level, not district-level (see the 2014 note above); the transform detects it by signature and drops it. It is byte-identical to the school family's 2014 file.

### District Era 3: 2019–2020 — renamed district-name column

Columns: `school_district_cd`, `school_district_nm_hs`, `mobility_rate`. The `_hs` suffix is a GOSA labeling artifact carrying the same semantics as `school_district_nm`. 180 rows/year, 0 nulls.

### District Era 4: 2021–2024 — renamed metric column

Columns: `school_district_cd`, `school_district_nm`, `mobility`. `mobility` is the renamed `mobility_rate` (semantically identical). 180 rows/year, 0 nulls.

### District Era 5: 2025 — rate components added

Columns: `school_district_cd`, `school_district_nm`, `mobility`, `entryrate`, `exitrate`, `sch_enter_churn`, `sch_exit_churn`, `sch_churn`, `fte_count`.

**Column diff vs Era 4:** added `entryrate`, `exitrate`, `sch_enter_churn`, `sch_exit_churn`, `sch_churn`, `fte_count`; nothing removed or renamed. The three Era 4 columns keep their names and meaning, so Era 4's signature columns are all present (an era detector that checks "signature ⊆ columns" will match Era 4 unless an Era 5 signature is listed first).

| Column | Description |
|--------|-------------|
| school_district_cd | Three-digit GOSA district code (Int64 in the file). Same 180 codes as every other district file (601–793; set identical to 2024). |
| school_district_nm | District name (dimension attribute). |
| mobility | District mobility (churn) rate, percent scale 0–100; = `sch_churn` / `fte_count` × 100, rounded to 0.1. |
| entryrate | Entry rate, percent scale 0–100; = `sch_enter_churn` / `fte_count` × 100. |
| exitrate | Exit (withdrawal) rate, percent scale 0–100; = `sch_exit_churn` / `fte_count` × 100. |
| sch_enter_churn | Count of student entries between the fall count date and May 1. |
| sch_exit_churn | Count of student withdrawals in the same window. |
| sch_churn | Total churn count (= `sch_enter_churn` + `sch_exit_churn` on every row) — the rate's numerator. |
| fte_count | Fall FTE count (enrollment) — the rate's denominator. Integer; min 170, max 180,400. |

#### Sample Data (5 rows)

| school_district_cd | school_district_nm | mobility | entryrate | exitrate | sch_enter_churn | sch_exit_churn | sch_churn | fte_count |
|---|---|---|---|---|---|---|---|---|
| 743 | Twiggs County | 15.0 | 6.5 | 8.5 | 45 | 59 | 104 | 695 |
| 733 | Taylor County | 8.3 | 4.0 | 4.3 | 44 | 48 | 92 | 1108 |
| 618 | Butts County | 18.1 | 8.6 | 9.5 | 288 | 317 | 605 | 3341 |
| 734 | Telfair County | 16.0 | 6.8 | 9.2 | 97 | 132 | 229 | 1435 |
| 634 | Coffee County | 15.2 | 7.2 | 8.0 | 520 | 577 | 1097 | 7235 |

#### Statistics

| statistic | school_district_cd | mobility | entryrate | exitrate | sch_enter_churn | sch_exit_churn | sch_churn | fte_count |
|---|---|---|---|---|---|---|---|---|
| count | 180 | 180 | 180 | 180 | 180 | 180 | 180 | 180 |
| null_count | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| mean | 691.2 | 13.48 | 6.33 | 7.16 | 714.6 | 754.8 | 1,469.4 | 9,165.0 |
| std | 53.3 | 5.14 | 2.74 | 2.57 | 1,798.8 | 1,803.7 | 3,601.8 | 19,447.3 |
| min | 601 | 3.7 | 1.8 | 1.6 | 10 | 10 | 23 | 170 |
| 50% | 691 | 12.4 | 5.8 | 6.7 | 184 | 218 | 403 | 3,344 |
| max | 793 | 44.6 (Jenkins County) | 25.0 | 19.6 | 16,206 | 16,152 | 32,358 | 180,400 |

#### Null Counts

All nine columns: 0 nulls.

#### Suppression Markers

None. Every value is numeric; no `*`/`TFS`/N-A markers.

#### Formula checks (2025)

- `mobility` vs `sch_churn` / `fte_count` × 100: max absolute difference 0.049 (published rounding to 0.1); 0 rows off by more.
- `sch_enter_churn` + `sch_exit_churn` = `sch_churn`: 180/180 rows exact.
- **District = sum of its schools in 2025.** For all 180 districts, `sch_churn` and `fte_count` equal the sums of the district's school rows in the 2025 school file exactly, so the 2025 district rate is the pooled rate of its schools (moves between two schools of the same district count at the district level as well). Whether earlier years were built the same way cannot be checked (no counts before 2025).

#### District suppression markers

None in any year. `mobility_rate`/`mobility` is pure Float64 with 0 nulls; no `*`/`TFS`/N-A markers. District-level values span 0.037–0.59 after the ÷100 scaling (bronze max 59.0 in 2016; 2025 range 3.7–44.6); no district value exceeds 1.0.

## School family eras

The school family carries a compound `sys_sch` system-school code split into `district_code` + `school_code`, plus the same 0–100 metric. ~2,261–2,302 rows/year.

### School Era A: 2012–2018 — original column names

Columns: `sys_sch`, `school_district_nm`, `school_name`, `mobility_rate`. `sys_sch` parses as Int64 for 2012–2015 and String for 2016–2018 — always cast to String.

### School Era B: 2019–2020 — `_hs`-suffixed name columns

Columns: `sys_sch`, `school_district_nm_hs`, `school_name_hs`, `mobility_rate`. The `_hs` suffix is cosmetic; the files still cover all grade bands.

### School Era C: 2021–2024 — metric renamed to `mobility`

Columns: `sys_sch`, `school_district_nm`, `school_name`, `mobility`.

### School Era D: 2025 — `.xlsx`, split code columns and rate components added

Columns: `sys_sch`, `school_district_cd`, `school_district_nm`, `school_id`, `school_name`, `mobility`, `entryrate`, `exitrate`, `sch_enter_churn`, `sch_exit_churn`, `sch_churn`, `fte_count`.

**Column diff vs Era C:** added `school_district_cd`, `school_id`, `entryrate`, `exitrate`, `sch_enter_churn`, `sch_exit_churn`, `sch_churn`, `fte_count`; nothing removed or renamed. Era C's four columns are all present, so Era C's signature matches this file too unless an Era D signature is listed first. File format changes from `.xls` to `.xlsx` (the shared reader detects it by magic bytes; same single `Sheet1`, header in row 1).

| Column | Description |
|--------|-------------|
| sys_sch | Compound system-school code (Int64 in the file; read as a digit string). Same shapes as earlier eras (see the split rules below). |
| school_district_cd | **New.** District part of `sys_sch` as its own column (Int64): 3-digit for regular districts, 799 and 890/891; 7-digit for 782/783 charters (`7830647`). 235 distinct codes. |
| school_district_nm | District name (dimension attribute). |
| school_id | **New.** School part of `sys_sch` as its own column (Int64, unpadded: `103`, `2058`, `647`). |
| school_name | School name (dimension attribute). One blank cell (`699207`, Meriwether County); not used in gold. |
| mobility | School mobility (churn) rate, percent scale 0–100; = `sch_churn` / `fte_count` × 100, rounded to 0.1. |
| entryrate | Entry rate, percent scale 0–100. |
| exitrate | Exit rate, percent scale 0–100. |
| sch_enter_churn | Entry count. |
| sch_exit_churn | Withdrawal count. |
| sch_churn | Total churn count (= entries + withdrawals on every row) — the rate's numerator. |
| fte_count | Fall FTE count — the rate's denominator. Integer; min 0 (one school), max 9,947. |

#### Sample Data (5 rows)

| sys_sch | school_district_cd | school_district_nm | school_id | school_name | mobility | entryrate | exitrate | sch_enter_churn | sch_exit_churn | sch_churn | fte_count |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 6602058 | 660 | Fulton County | 2058 | Bethune Elementary School | 29.4 | 14.7 | 14.7 | 83 | 83 | 166 | 564 |
| 7830648648 | 7830648 | State Specialty Schools II- Excelsior Village Academies | 648 | Excelsior Village Academies | 18.9 | 2.2 | 16.7 | 2 | 15 | 17 | 90 |
| 628213 | 628 | Cherokee County | 213 | Ball Ground Elementary School | 6.3 | 3.0 | 3.3 | 19 | 21 | 40 | 635 |
| 6352056 | 635 | Colquitt County | 2056 | Wright Elementary School | 4.7 | 2.7 | 2.0 | 13 | 10 | 23 | 490 |
| 638195 | 638 | Coweta County | 195 | Jefferson Parkway Elementary School | 25.2 | 14.0 | 11.2 | 59 | 47 | 106 | 420 |

#### Statistics

| statistic | mobility | entryrate | exitrate | sch_enter_churn | sch_exit_churn | sch_churn | fte_count |
|---|---|---|---|---|---|---|---|
| count | 2,301 | 2,301 | 2,301 | 2,302 | 2,302 | 2,302 | 2,302 |
| null_count | 1 | 1 | 1 | 0 | 0 | 0 | 0 |
| mean | 21.91 | 11.36 | 10.55 | 58.4 | 62.2 | 120.6 | 735.3 |
| std | 44.77 | 31.79 | 17.18 | 71.2 | 74.4 | 141.4 | 541.2 |
| min | 0.5 | 0.0 | 0.0 | 0 | 0 | 1 | 0 |
| 25% | 10.1 | 4.6 | 5.2 | 26 | 28 | 56 | 432 |
| 50% | 14.3 | 7.0 | 7.4 | 44 | 47 | 91 | 609 |
| 75% | 21.6 | 10.8 | 11.1 | 74 | 77 | 150 | 880 |
| max | 1,100.0 | 1,100.0 | 274.0 | 1,659 | 1,834 | 3,237 | 9,947 |

#### Null Counts

`mobility`, `entryrate`, `exitrate`: 1 null each (the same row). `school_name`: 1 blank (`699207`). Every other column: 0.

#### Suppression Markers

None. No string markers in any column.

#### 2025 checks

- `sys_sch` = `school_district_cd` ‖ `school_id` on all 2,302 rows; the existing split rules give `district_code` = `school_district_cd` and `school_code` = `school_id` zero-padded to 4 on every row (0 mismatches), including the 52 10-char 782/783 charter codes and the three 7-char 799 state-school codes.
- `sys_sch` lengths: 1,562 six-char, 688 seven-char, 52 ten-char. No 11-char 799 codes (the bare 7-char form continues). No duplicate `sys_sch`.
- All 2,302 split keys join the rebuilt schools and districts dimensions (0 anti-join misses).
- vs 2024: 22 school codes new in 2025, 21 present in 2024 and absent in 2025 (normal openings/closures; e.g. `714111` GA Baptist Children's Home – Meansville Campus is new).
- State agencies: `890` (Corrections) 1 row, `891` (Juvenile Justice) 5 rows.
- `mobility` vs `sch_churn` / `fte_count` × 100: max difference 0.05 (rounding); `sch_enter_churn` + `sch_exit_churn` = `sch_churn` on every row.

#### `sys_sch` shape and split rules

The first 3 characters are always the GOSA district code. Observed lengths:

- **6/7 chars** — regular district schools: district = first 3 chars, school = remainder zero-padded to 4 (`601103` → `601`/`0103`; `6011050` → `601`/`1050`).
- **10 chars**, prefix `782`/`783` — state/commission-charter schools: district = first 7 chars, school = last 3 zero-padded to 4 (`7820108108` → `7820108`/`0108`). The 3-char tail repeats the district tail (a GOSA publishing quirk).
- **7 or 11 chars**, prefix `799` — state schools (deaf/blind): district = first 3 chars, school = chars 4–7 zero-padded. The 11-char form with a duplicated school tail (`79918931893` → `799`/`1893`) runs 2012–2019; 2020–2025 publish the same schools as plain 7-char codes (`7991893` → `799`/`1893`). Both forms split to identical keys.

A shape guard hard-stops on any `sys_sch` that fits none of these patterns. All 29,625 school rows of 2012–2024 and all 2,302 rows of 2025 (31,927 in total) join the schools and districts dimensions with zero anti-join misses. In 2025 the split can also be cross-checked against the new `school_district_cd` / `school_id` columns (identical on every row).

#### School suppression markers and NULLs

No suppression markers (`*`/`TFS`/`N/A`) in any file. Exactly **five** genuinely blank mobility cells become true NULL — one each in 2019, 2020, 2021, 2024 and 2025. The 2025 blank is new: `714111` (Pike County, GA Baptist Children's Home – Meansville Campus) has `fte_count` = 0 with 8 churn moves, so the rate is undefined (division by zero) and GOEWS left `mobility`, `entryrate` and `exitrate` blank. It is a structural blank, not suppression.

#### Legitimate >100 values and outliers

Mobility above 100 (raw) is real at high-churn facilities (e.g., Lighthouse Care Center of Augusta 533.3 raw in 2024, 438.7 in 2025). Preserve — do not clip or drop. 33–59 school rows per year exceed 100 raw in 2012–2024; 47 in 2025.

- 2020 `701298` (Eagle's Landing Academy, Mitchell County) publishes raw 11500.0 (gold 115.0), ~17× the next 2020 extreme (657.9); the same school is NULL in 2019/2021 and absent from 2022+ bronze. A suspected source defect, preserved per data-cleaning-standards §4b (extreme-but-conceivable) and flagged by the transform's sanity-threshold warning on every run.
- 2025 `646205` (Dooly County Prep Academy) publishes raw 1100.0 (gold 11.0, above the transform's 10.0 sanity threshold): 11 entries and 0 exits over an `fte_count` of **1**. Unlike the 2020 outlier, it is arithmetically consistent with its published counts (11 / 1 × 100); it is a tiny-denominator artifact, not a typo. Preserve (§4b) and expect the sanity warning to list it. The next 2025 values are 536.0 (UHS of Laurel Heights, `644707`, fte 50) and 504.2 (EXCEL Academy, `675804`).

#### Anomalous district code 890

`890198` (Department of Corrections) appears 2022–2025 with intermittently blank name fields. The fact rows are preserved (district_code `890`, school_code `0198`) — names are dimension attributes, not fact columns.

## ETL Considerations

- **Per-family dispatch by filename infix.** `_district_` → district reader/eras; `_school_` → school reader/eras. Any other filename must stop the pipeline. The 2025 school file's `.xlsx` extension does not change the infix; `list_bronze_files` / `read_bronze_file` handle `.xlsx`.
- **2014 district file dropped.** Detected as the school-level anomaly era; recorded via `manifest.record_filtered` and omitted from the district detail (the school family supplies 2014 school rows). Documented year gap, not a silent absence.
- **Year derived from filename** (no in-file year column in either family); interpreted as the school-year ending calendar year. 2025 = 2024–25.
- **Column renames normalized.** District: `school_district_nm_hs` (2019–2020) and `mobility` (2021–2025); School: `school_district_nm_hs`/`school_name_hs` (2019–2020) and `mobility` (2021–2025). Name columns are dimension attributes and are not carried into the fact table.
- **New eras need their own signatures, listed first.** The 2025 files are supersets of Era 4 / Era C, so the existing "signature ⊆ columns" detection would silently file them under the older era. Add District Era 5 and School Era D signatures (keyed on the new columns, e.g. `sch_churn` + `fte_count`) ahead of the older ones so the manifest records the new eras; the metric source stays `mobility`.
- **Cross-check the split in 2025.** The school file now carries `school_district_cd` and `school_id`; asserting that the `sys_sch` split equals them (after zero-padding `school_id` to 4) is a free guard on the geography keys.
- **Rate components (2025 only) — a schema decision.** The 2025 files publish the key metric's numerator (`sch_churn`) and denominator (`fte_count`), plus the entry/exit partition. Carrying them into gold would add count columns (and possibly entry/exit rates) that are NULL for 2012–2024 — a contract minor bump and a change to how serving surfaces treat the topic (e.g., Data Talk's analysis model dispatch keys on the presence of `metric_component` counts). Not needed to ingest the 2025 rate; decide deliberately. If added, the natural names follow §16 conventions (counts `num_*`, rates `*_rate`), with `metric_component` numerator/denominator on the churn and FTE counts.
- **Percentage scale.** Both families publish rates on 0–100; divide by 100 onto the 0–1 scale per data-cleaning-standards §4. Keep `unit: ratio` (values may exceed 1.0 at high-churn schools; in 2025 one school reaches 11.0).
- **No demographics.** Every row is an implicit all-students aggregate in both families; the `demographic` column is omitted per §5.
- **No suppression.** No string markers anywhere; the only NULLs are five blank school cells (2019, 2020, 2021, 2024, 2025). Quality checks that pin the NULL years must add 2025 (key `714`/`0111`).
- **Float artifacts.** Rates read as strings like `11.200000000000001` (both `.xls` and `.xlsx`); the cast to Float64 handles them. No rounding needed.
- **2025 district rows reconcile with schools.** District `sch_churn` / `fte_count` equal the sums of their school rows in 2025, so the 2025 district rate equals the pooled school rate. This is not known for earlier years; do not assert a cross-level invariant across all years.

## Gold Schema Classification

One merged fact table at two detail levels (`detail_level` is implicit in the parquet filename and dropped on export):

| Detail level | district_code | school_code | Source family |
|--------------|---------------|-------------|---------------|
| school | value | value | `_school_` files (2012–2025) |
| district | value | NULL | `_district_` files (2012–2025, **no 2014**) |

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| (filename year) | fact_key | year | Ending calendar year of the school year. |
| school_district_cd (district family) | fact_key | district_code | Cast → zero-pad 3-char string; FK to districts dimension. |
| sys_sch[:3] / [:7] (school family) | fact_key | district_code | First 3 chars (or 7 for 782/783 charters); FK to districts dimension. |
| sys_sch tail (school family) | fact_key | school_code | Extracted + zero-padded to 4; composite FK to schools dimension. NULL on district rows. |
| school_district_cd, school_id (school family, 2025) | not_in_gold | — | Redundant with the `sys_sch` split (identical on every row); usable as a cross-check. |
| school_district_nm / _hs | dimension_attribute | — | District name; lives in the districts dimension. |
| school_name / _hs | dimension_attribute | — | School name; lives in the schools dimension. |
| mobility_rate / mobility | fact_metric | mobility_rate | Float, ÷100 onto 0–1 ratio scale; the single fact-table metric (`key_metric`). |
| sch_churn (2025) | not_in_gold (candidate fact_metric) | — | Numerator of `mobility`; candidate `metric_component: numerator` count if the schema is extended (see ETL Considerations). |
| fte_count (2025) | not_in_gold (candidate fact_metric) | — | Denominator of `mobility`; candidate `metric_component: denominator` count. |
| sch_enter_churn, sch_exit_churn (2025) | not_in_gold (candidate fact_metric) | — | Partition of `sch_churn` (entries / withdrawals). |
| entryrate, exitrate (2025) | not_in_gold (candidate fact_metric) | — | Entry/exit rates (0–100), same-event variants of `mobility`. |

Expected gold fact columns (current contract): `year`, `district_code`, `school_code`, `mobility_rate`. No demographic or categorical column beyond geography.

# ccrpi_climate_star_rating - Bronze Data Structure

## Overview

- Topic: ccrpi_climate_star_rating
- Source: georgiainsights
- Files: 8 files spanning 2014-2019 + 2024-2025 (large gap: no 2020-2023 files)
- Unreadable files: none
- Year representation: `Year` column (2014-2018) or `School Year` column (2019, 2024, 2025). Each file contains a single year. Stored as Int64 in most files (including 2025); stored as String in the 2014 and 2017 files. `year` is the ending calendar year of the school year (2025 = 2024-25).
- Filename-to-data year offset: usually same (2025 file: filename 2025 = in-file 2025). Exception: `CCRPI Score and School Climate Star Rating 04.14.15.xlsx` has a 2015 publication date in its filename but contains 2014 data (per its in-file `Year` column).
- Detail levels: school only (no state or district aggregate rows present, 2025 included)
- Percentage scale: not applicable. Metrics are CCRPI Single Score (nominally 0-100; the 2014-2017 bonus-point methodology produced values up to ~110, with the cap tightened in 2018+ — not a percentage; absent from 2024 and 2025) and School Climate Star Rating (1-5 ordinal star rating: whole stars 2014-2019 and 2024, **quarter-star steps (1.00, 1.25, ..., 5.00) in 2025** under GaDOE's revised calculation).
- Checksums generated: 2026-10-25

## Source Provenance

- **Source page**: Georgia Insights (GaDOE) data downloads, `https://georgiainsights.gadoe.org/data-downloads/` (Accountability > CCRPI > Climate Star Rating).
- **2014-2019 and 2024 files**:
  - **Source URL**: Georgia Insights (GaDOE) public data downloads — exact file URLs not recorded at acquisition time
  - **Retrieved**: unknown — predates provenance tracking
  - **Method**: manual download (assumed; not recorded at acquisition time)
- **2025 file** (`2025 School Climate Star Ratings.xlsx`, added 2026-10-24):
  - **Source URL**: `https://stgadoegidatadownloads.blob.core.windows.net/datadownloads/Accountability/CCRPI/Climate%20Star%20Rating/2025%20School%20Climate%20Star%20Ratings.xlsx`
  - **Retrieved**: 2026-10-24
  - **Method**: scripted fetch (curl) of the publisher's download link, read from the download page that day; file name unchanged.
- **Files GaDOE lists that we do not hold**: the download page (as read 2026-10-24) lists two variants for each of 2014-2019 (for example `2018 CCRPI School Climate Star Rating_10_29_18.xlsx` and `2018 School Climate Star Ratings.xlsx`); bronze holds one variant per year (the ones checksummed below). The other variants were deliberately not added in the 2026-10-24 refresh. Whether they differ in content from the held variants has not been checked.
- **Methodology context for 2025** (GaDOE CCRPI public reports, School Climate page, `https://ccrpireportspublic.gadoe.org/ccrpireportspublicweb/Views/Home/schoolClimate.html`, read 2026-10-25): GaDOE calls 2024-25 a statewide Hold Harmless year while it moves to updated School Climate Star Rating calculations, and says the results should not be used for accountability decisions, consequences, or comparisons to previous years. The page's legend defines `NA` as "Not Applicable – School is exempt". A district page (Richmond County) describes the revised rating as the average of four separately rated areas, reported on a five-star scale in quarter-star increments. No 2025 calculation guide was found.

## File Checksums

Generated: 2026-10-25

| File | SHA-256 |
|------|---------|
| 2015 School Climate Star Ratings and CCRPI scores.xlsx | 15527764851e191cf42c91e2b5fe9819de23ff6cff9947283570c337472e7b96 |
| 2016 Star Rating_CCRP 1.26.17I.xlsx | 5407066d8038ff2d2285b9f7760dbdf78aa8c985f512aaa8c07eb40b0c7091e2 |
| 2017 CCRPI School Climate Star Rating 11.2.17.xlsx | c68054ed49a5967917ba30f8dc4d4af60f96f9e5905d533faaa307968c8958a7 |
| 2018 CCRPI School Climate Star Rating_10_29_18.xlsx | 25f7d49f3623312f102d65d37036d9ed698013f778a6d6f136cd6f23c6385071 |
| 2019 School Climate Star Rating_11_26_19.xls | b59d7668da4cdbf9963804222bae0522d861657b2bec0d9d92ec515bdd7b7421 |
| 2024 School Climate Star Rating.xlsx | 49b6f65a99f5a36fcb77783337261ce3e4c9b654259064a3cee96740065feefa |
| 2025 School Climate Star Ratings.xlsx | fce57b5ca60ae655d406dbce6ce9aea02ce0370a85d6c6fefdee48f1f5f86971 |
| CCRPI Score and School Climate Star Rating 04.14.15.xlsx | fa2d244b71b016cc33a70af14a988b27038ae79130d61c0822a582becfa5c413 |

## Excel Sheet Structure

| File(s) | Sheets | Notes |
|---------|--------|-------|
| 2014 (`...04.14.15.xlsx`), 2015, 2016 | Sheet1 (Data) | Single data sheet with default name |
| 2017 | 2017_StarRatings (Data) | Single data sheet, custom name |
| 2018, 2019, 2024 | Star_Rating_Data_File (Data) | Single data sheet, consistent name |
| 2025 | Star Rating (Data) | Single data sheet, renamed again (header in row 1, data from row 2, no notes or trailing rows, no merged or hidden cells) |

All files have a single sheet — no metadata or summary sheets to skip, and no need to concatenate multiple sheets per file. The shared reader reads the first sheet, so the 2025 sheet rename needs no handling.

## Summary

This dataset reports two CCRPI (College and Career Ready Performance Index) metrics at the Georgia public school level: the **CCRPI Single Score** (a nominally 0-100 composite school accountability score combining content mastery, progress, closing gaps, readiness, and graduation rate components; the 2014-2017 bonus-point methodology produced values up to ~110, with the cap tightened in 2018+) and the **School Climate Star Rating** (a 1-5 ordinal rating reflecting school climate based on student/teacher/parent surveys, attendance, and discipline data). The 2024 and 2025 files drop the CCRPI Single Score column (climate star rating only), so post-2019 data is single-metric. The 2025 rating is reported in quarter-star steps under GaDOE's revised calculation, in a Hold Harmless year that GaDOE says is not for comparison with previous years.

## Measure-Family Assessment

- **Families found**: 2 in the bronze (1 carried to gold)
- **Verdict**: SINGLE TOPIC (the gold topic carries only the climate star rating; the CCRPI Single Score was removed in contract v2.0.0 because `ccrpi_scoring_by_component` carries it as a strict superset)

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | School climate rating (surveys, discipline, safe and substance-free environment, attendance) | School Climate Star Rating | school_climate_star_rating | ccrpi_climate_star_rating (this topic) |
| 2 | CCRPI accountability score | CCRPI Single Score (2014-2019 only) | — | not published here; lives in `ccrpi_scoring_by_component` |

The 2025 file does not change the verdict: it has one metric column (the star rating). Its new `Comparison Group` column is a per-school grade-band label (`Elem`, `Middle`, `High`, ... or `Exempt`), not a metric.

## Eras

### Era 1: 2014-2018

**Files**: `CCRPI Score and School Climate Star Rating 04.14.15.xlsx` (2014 data), `2015 School Climate Star Ratings and CCRPI scores.xlsx`, `2016 Star Rating_CCRP 1.26.17I.xlsx`, `2017 CCRPI School Climate Star Rating 11.2.17.xlsx`, `2018 CCRPI School Climate Star Rating_10_29_18.xlsx`

**Columns**: `Year`, `System ID`, `System Name`, `School ID`, `School Name`, `CCRPI Single Score`, `School Climate Star Rating`

| Column | Description |
|--------|-------------|
| Year | Single integer year (e.g., 2018). Stored as Int64 in 2015, 2016, 2018 files; stored as String in 2014 and 2017 files. |
| System ID | District code (e.g., "601" for Appling County, "7820108" for State Charter Schools). 7-digit codes are charter/state-school operators. Stored as Int64 in some files (2015, 2016, 2018) and String in others (2014, 2017). |
| System Name | District name (e.g., "Appling County", "DeKalb County", "State Charter Schools- ..."). |
| School ID | School code (e.g., "0103"). Always 4-digit zero-padded String in this era. |
| School Name | School name (e.g., "Appling County High School"). |
| CCRPI Single Score | Composite CCRPI score, nominally 0-100 but with 2014-2017 bonus-point methodology pushing some values up to ~110 (cap tightened in 2018+). Float64 in all Era 1 files. May contain true nulls (e.g., 89 nulls in 2017, 33 in 2018). |
| School Climate Star Rating | Star rating, integer 1-5. May contain nulls (e.g., 42 nulls in 2018) for schools that did not receive a rating. |

#### Sample Data (2018)

```
shape: (5, 7)
| Year | System ID | System Name                    | School ID | School Name                     | CCRPI Single Score | School Climate Star Rating |
| 2018 | 729       | Sumter County                  | 0190      | Sumter County Middle School     | 68.4               | 1                          |
| 2018 | 644       | DeKalb County                  | 2061      | McLendon Elementary School      | 80.9               | 3                          |
| 2018 | 891       | Department of Juvenile Justice | 0104      | Atlanta Youth Detention Center  | 28.4               | null                       |
| 2018 | 706       | Muscogee County                | 2064      | Key Elementary School           | 63.4               | 4                          |
| 2018 | 722       | Rockdale County                | 0378      | Edwards Middle School           | 64.9               | 5                          |
```

#### Statistics (2018)

```
| statistic  | Year   | System ID | CCRPI Single Score | School Climate Star Rating |
| count      | 2278   | 2278      | 2245               | 2236                       |
| null_count | 0      | 0         | 33                 | 42                         |
| mean       | 2018.0 | 110816    | 71.94              | 3.87                       |
| std        | 0.0    | 922944    | 12.38              | 0.93                       |
| min        | 2018   | 601       | 17.8               | 1                          |
| 25%        | 2018   | 636       | 64.3               | 3                          |
| 50%        | 2018   | 667       | 72.2               | 4                          |
| 75%        | 2018   | 714       | 80.5               | 5                          |
| max        | 2018   | 7,991,895 | 98.7               | 5                          |
```

#### Null Counts (2018)

| Year | System ID | System Name | School ID | School Name | CCRPI Single Score | School Climate Star Rating |
|------|-----------|-------------|-----------|-------------|--------------------|----------------------------|
| 0    | 0         | 0           | 0         | 0           | 33                 | 42                         |

#### Categorical Columns (2018)

| Column | Distinct Values |
|--------|----------------|
| System Name | 211 distinct district names (e.g., "Appling County", "Atkinson County", "Atlanta Public Schools", ...). Includes regular districts (3-digit codes) and state-charter operators with prefixes like `State Charter Schools- ...` and `State Schools` (7-digit codes). |
| School Name | 2,182 distinct school names. |
| School Climate Star Rating | 1 (45), 2 (127), 3 (474), 4 (1,013), 5 (577), null (42). |

#### Suppression Markers (2018)

None. CCRPI Single Score and School Climate Star Rating both use true nulls (blank cells) rather than text suppression markers in this era. (Superseded: see Corrections item 3 — every "null" is a literal `NA` marker.)

#### Era 1 cross-file notes

- 2014 file (`CCRPI Score and School Climate Star Rating 04.14.15.xlsx`) and 2017 file have all ID columns (`Year`, `System ID`, `School ID`) stored as String rather than Int64. Other Era 1 files have `Year` and `System ID` as Int64.
- `School ID` is consistently a 4-digit zero-padded String across all Era 1 files (e.g., "0103", "2065").
- Row counts per file: 2014 (2,261), 2015 (2,271), 2016 (2,269), 2017 (2,235), 2018 (2,278).

### Era 2: 2019

**File**: `2019 School Climate Star Rating_11_26_19.xls`

**Columns**: `School Year`, `System ID`, `System Name`, `School ID`, `School Name`, `CCRPI Single Score`, `School Climate Star Rating`

Same columns as Era 1 except `Year` is renamed to `School Year`. All ID columns are stored as String. CCRPI Single Score is also stored as String to accommodate the `NA` suppression marker.

| Column | Description |
|--------|-------------|
| School Year | Integer year (2019). |
| System ID | District code, String (e.g., "601", "891"). |
| System Name | District name. |
| School ID | School code, 4-digit zero-padded String (e.g., "0100"). |
| School Name | School name. |
| CCRPI Single Score | CCRPI composite score 0-100, **stored as String** with `NA` suppression marker for 35 rows. |
| School Climate Star Rating | Integer 1-5, with 42 nulls. |

#### Sample Data (2019)

```
shape: (5, 7)
| School Year | System ID | System Name     | School ID | School Name                     | CCRPI Single Score | School Climate Star Rating |
| 2019        | 729       | Sumter County   | 0100      | Sumter County Primary School    | 57.3               | 4                          |
| 2019        | 644       | DeKalb County   | 2065      | Cary Reynolds Elementary School | 69.9               | 3                          |
| 2019        | 785       | Rome City       | 0275      | East Central Elementary School  | 77.7               | 5                          |
| 2019        | 706       | Muscogee County | 1066      | Reese Road Leadership Academy   | 67.3               | 4                          |
| 2019        | 722       | Rockdale County | 0194      | Shoal Creek Elementary School   | 67.3               | 5                          |
```

#### Statistics (2019)

```
| statistic  | School Year | School Climate Star Rating |
| count      | 2279        | 2237                       |
| null_count | 0           | 42                         |
| mean       | 2019.0      | 3.93                       |
| std        | 0.0         | 0.92                       |
| min        | 2019        | 1                          |
| 25%        | 2019        | 3                          |
| 50%        | 2019        | 4                          |
| 75%        | 2019        | 5                          |
| max        | 2019        | 5                          |
```

CCRPI Single Score is stored as String, so `describe()` reports min "18.6" and max "NA" (alphabetical, not numeric).

#### Null Counts (2019)

| School Year | System ID | System Name | School ID | School Name | CCRPI Single Score | School Climate Star Rating |
|-------------|-----------|-------------|-----------|-------------|--------------------|----------------------------|
| 0           | 0         | 0           | 0         | 0           | 0 (35 are `NA`)    | 42                         |

#### Categorical Columns (2019)

| Column | Distinct Values |
|--------|----------------|
| System Name | 211 distinct district names. |
| School Name | 2,183 distinct school names. |
| School Climate Star Rating | 1 (32), 2 (137), 3 (423), 4 (1,019), 5 (626), null (42). |

#### Suppression Markers (2019)

| Column | Non-Numeric Values |
|--------|-------------------|
| CCRPI Single Score | `NA` (35 rows) |

### Era 3: 2024

**File**: `2024 School Climate Star Rating.xlsx`

**Columns**: `School Year`, `System ID`, `System Name`, `School ID`, `School Name`, `School Climate Star Rating`

CCRPI Single Score column is **dropped** in this era — only the School Climate Star Rating is reported. ID columns are stored as Int64 (not zero-padded strings).

| Column | Description |
|--------|-------------|
| School Year | Integer year (2024). |
| System ID | District code as Int64 (e.g., 601, 7820618). 7-digit codes are charter operators. |
| System Name | District name. |
| School ID | School code as Int64 (e.g., 201, 100, 5567). **Not zero-padded** in this file — must be padded to 4 digits during transform to align with Era 1/2 data. |
| School Name | School name. |
| School Climate Star Rating | Integer 1-5, with 60 nulls. |

#### Sample Data (2024)

```
shape: (5, 6)
| School Year | System ID | System Name                                       | School ID | School Name                   | School Climate Star Rating |
| 2024        | 734       | Telfair County                                    | 201       | Telfair County High School    | 4                          |
| 2024        | 644       | DeKalb County                                     | 3051      | Briarlake Elementary School   | 4                          |
| 2024        | 7820618   | State Charter Schools- Coastal Plains High School | 618       | Coastal Plains High School    | 1                          |
| 2024        | 706       | Muscogee County                                   | 3066      | Rigdon Road Elementary School | 3                          |
| 2024        | 726       | Griffin-Spalding County                           | 103       | Moreland Road Elementary      | null                       |
```

#### Statistics (2024)

```
| statistic  | School Year | System ID | School ID | School Climate Star Rating |
| count      | 2300        | 2300      | 2300      | 2240                       |
| null_count | 0           | 0         | 0         | 60                         |
| mean       | 2024.0      | 177639    | 1011.6    | 3.66                       |
| std        | 0.0         | 1,163,800 | 1,412.4   | 1.04                       |
| min        | 2024        | 601       | 100       | 1                          |
| 25%        | 2024        | 636       | 188       | 3                          |
| 50%        | 2024        | 667       | 294       | 4                          |
| 75%        | 2024        | 715       | 1,062     | 4                          |
| max        | 2024        | 7,830,647 | 5,567     | 5                          |
```

#### Null Counts (2024)

| School Year | System ID | System Name | School ID | School Name | School Climate Star Rating |
|-------------|-----------|-------------|-----------|-------------|----------------------------|
| 0           | 0         | 0           | 0         | 0           | 60                         |

#### Categorical Columns (2024)

| Column | Distinct Values |
|--------|----------------|
| System Name | 234 distinct district names (more than Era 1/2 due to charter expansion). |
| School Name | 2,200 distinct school names. |
| School Climate Star Rating | 1 (86), 2 (214), 3 (576), 4 (872), 5 (492), null (60). |

#### Suppression Markers (2024)

None. School Climate Star Rating uses true nulls (blank cells). (Superseded: see Corrections item 3 — the 60 "nulls" are literal `NA` markers.)

### Era 4: 2025

**File**: `2025 School Climate Star Ratings.xlsx` (sheet `Star Rating`, 2,302 data rows)

**Columns**: `School Year`, `District Code`, `District Name`, `School Code`, `School Name`, `Comparison Group`, `School Climate Star Rating`

Column diff against Era 3 (2024):

| Change | Era 3 (2024) | Era 4 (2025) |
|--------|--------------|--------------|
| Renamed | `System ID` | `District Code` |
| Renamed | `System Name` | `District Name` |
| Renamed | `School ID` | `School Code` |
| Added | — | `Comparison Group` |
| Unchanged | `School Year`, `School Name`, `School Climate Star Rating` | same |

| Column | Description |
|--------|-------------|
| School Year | Integer year (2025 = 2024-25). One distinct value. |
| District Code | District code, stored as text: 2,250 rows with a 3-digit code, 52 with a 7-digit charter code. No padding needed. |
| District Name | District name. Charter "districts" now carry the bare school name (e.g. `Furlow Charter School`); the 2024 file prefixed them `State Charter Schools- ` / `State Charter Schools II- `. Neither prefix, nor a `State Specialty Schools` prefix, appears in this file. |
| School Code | School code, stored as 4-digit zero-padded text (all 2,302 rows have 4 characters). Unlike 2024, no padding is needed. |
| School Name | School name. |
| Comparison Group | **New.** Grade-band label per school: `Elem`, `Elem-Middle`, `Middle`, `High`, `K12-Middle-High`, `Primary`, or `Exempt`. `Exempt` occurs exactly on the 89 rows whose rating is `NA`. |
| School Climate Star Rating | Star rating 1.00-5.00 in **quarter-star steps** (17 distinct values). Cell number format `0.00`. 89 literal `NA` text cells (no blank cells). |

#### Sample Data (2025)

```
| School Year | District Code | District Name           | School Code | School Name                    | Comparison Group | School Climate Star Rating |
| 2025        | 607           | Barrow County           | 0105        | County Line Elementary School  | Elem             | 4.75                       |
| 2025        | 773           | City Schools of Decatur | 0405        | Winnona Park Elementary School | Primary          | 5.0                        |
| 2025        | 691           | Long County             | 0288        | Long County Middle School      | Middle           | 3.5                        |
| 2025        | 656           | Fayette County          | 0491        | Flat Rock Middle School        | Middle           | 4.5                        |
| 2025        | 747           | Walton County           | 0291        | Loganville Middle School       | Middle           | 3.75                       |
```

#### Statistics (2025)

```
| statistic  | School Year | School Climate Star Rating |
| count      | 2302        | 2213                       |
| null_count | 0           | 89                         |
| mean       | 2025.0      | 3.98                       |
| std        | 0.0         | 0.86                       |
| min        | 2025        | 1.0                        |
| 25%        | 2025        | 3.5                        |
| 50%        | 2025        | 4.0                        |
| 75%        | 2025        | 4.75                       |
| max        | 2025        | 5.0                        |
```

(`District Code` and `School Code` are text; their min/max are `601`/`891` and `0100`/`5567` as strings.)

#### Null Counts (2025)

| School Year | District Code | District Name | School Code | School Name | Comparison Group | School Climate Star Rating |
|-------------|---------------|---------------|-------------|-------------|------------------|----------------------------|
| 0           | 0             | 0             | 0           | 0           | 0                | 89 (all `NA` text) |

#### Categorical Columns (2025)

| Column | Distinct Values |
|--------|----------------|
| District Name | 234 distinct (same count as 2024). |
| School Name | 2,201 distinct. |
| Comparison Group (new) | `Elem` (1,163), `Middle` (462), `High` (388), `Elem-Middle` (95), `Exempt` (89), `Primary` (66), `K12-Middle-High` (39). |
| School Climate Star Rating | 1.0 (1), 1.25 (8), 1.5 (12), 1.75 (23), 2.0 (33), 2.25 (37), 2.5 (59), 2.75 (94), 3.0 (113), 3.25 (135), 3.5 (173), 3.75 (187), 4.0 (237), 4.25 (221), 4.5 (256), 4.75 (235), 5.0 (389), `NA` (89). All values are new except the five whole stars. |

Mean rating by comparison group: Primary 4.30, Elem 4.22, Elem-Middle 4.06, K12-Middle-High 3.71, Middle 3.69, High 3.57.

#### Suppression Markers (2025)

| Column | Non-Numeric Values |
|--------|-------------------|
| School Climate Star Rating | `NA` (89 rows; GaDOE legend: "Not Applicable – School is exempt"; every one has `Comparison Group` = `Exempt`) |

#### Era 4 cross-file notes

- Keys are unique: 2,302 rows, 2,302 distinct `(District Code, School Code)` pairs.
- Against 2024: 2,280 keys in both years, 22 new in 2025 (e.g. Baker County Elementary 604/0102, Rocky Creek Charter Academy 7830649/0649; 10 of the 22 are `Exempt`), 20 present in 2024 but gone in 2025 (e.g. charters 7820121, 7820212, 7830310; likely closures, not checked).
- For the 2,193 schools rated in both years, the 2025 rating is on average 0.31 stars higher than 2024 (median +0.25; range -2.75 to +4.0), and the two years correlate at only 0.57. That fits GaDOE's statement that 2025 results are not comparable with previous years.
- Against the rebuilt dimensions (`data/gold/education/_dimensions/`, 2026-10-24): every 2025 district code (incl. all 52 seven-digit codes: 39 `commission_charter`, 13 `state_charter`) and every 2025 `(district_code, school_code)` pair is present. The 7-digit codes are the same as in 2024; only the names changed.

## ETL Considerations

- **Year column rename across eras**: `Year` (Era 1) vs `School Year` (Era 2-4). Standardize to a single `school_year` source column before extracting `year`.
- **2025 ID column renames (Era 4)**: `System ID` -> `District Code` and `School ID` -> `School Code` (`System Name` -> `District Name`, a dimension attribute). A rename map keyed on the old names would leave the 2025 IDs unmapped, so Era 4 needs its own rename map. Era 4 must also be detected before the 2024 signature (`School Year` + `School Climate Star Rating`), which the 2025 columns also satisfy.
- **2025 quarter-star ratings**: values are 1.00-5.00 in 0.25 steps. Keep them exactly (Float64; never round to whole stars). Any check that requires whole stars must be limited to 2014-2024; for 2025 check that `rating * 4` is a whole number.
- **2025 is not comparable with earlier years**: GaDOE calls 2024-25 a Hold Harmless year under updated calculations and says the results should not be compared with previous years. The contract should say so; a trend line across 2024-2025 mixes two methods.
- **2025 `Comparison Group` column**: a per-school label (`Elem`, `Elem-Middle`, `Middle`, `High`, `K12-Middle-High`, `Primary`, `Exempt`), 2025 only. It is not a metric and does not change the grain (one row per school). `Exempt` exactly marks the 89 `NA` ratings. Carrying it to gold would be a new column (contract minor bump) that is NULL for every earlier year; leaving it out loses only the label, since `Exempt` is recoverable as a NULL rating.
- **2025 `NA` meaning**: the 2025 markers mean "school is exempt" (GaDOE legend; `Comparison Group` = `Exempt`). Same handling as other years (NULL at read).
- **2025 IDs need no padding**: `District Code` is already 3- or 7-digit text and `School Code` 4-digit text; the existing `zfill(3)`/`zfill(4)` is a no-op for them.
- **ID column dtype variations**: `System ID` and `School ID` are stored as different dtypes across files (Int64 vs String). 2014 and 2017 store both as String; 2015/2016/2018 store `System ID` as Int64 and `School ID` as String; 2019 stores both as String; 2024 stores both as Int64. Always cast to String and apply `zfill(3)` to district codes and `zfill(4)` to school codes per the education domain CLAUDE.md. **2024 school IDs in particular are bare integers and must be padded** (e.g., `100` → `"0100"`).
- **Charter and state-school district codes**: 7-digit `System ID` values (e.g., `7820108`, `7991895`) belong to State Charter Schools and State Schools. Do **not** truncate — preserve as-is per the education domain rule "Never truncate with `.str.slice(0, 3)`".
- **2019 CCRPI Single Score is a String column with `NA` markers**: Must cast with `strict=False` (or replace `NA` with null first) to convert to Float. 35 rows in 2019 use `NA` to indicate suppressed/missing CCRPI scores.
- **2024 and 2025 have no CCRPI Single Score column**: This metric must be nullable in the gold schema. Rows from 2024 will have null `ccrpi_single_score` (or whatever the gold column is named). (Since contract v2.0.0 the gold topic does not publish this column at all; see the Measure-Family Assessment.)
- **Star Rating nulls are real data**: Schools without a star rating (42-60 per year, including new schools, special-purpose facilities like detention centers, and very small enrollments) have blank star ratings. Preserve as null — do not impute.
- **Year coverage gaps**: Bronze covers 2014-2019 and 2024-2025 only. Years 2020-2023 are absent (likely due to COVID disruption — Georgia paused CCRPI calculation in 2020 and 2021). Gold should reflect the actual year coverage; do not synthesize missing years.
- **Filename year vs data year**: The 2014 data is in a file named `CCRPI Score and School Climate Star Rating 04.14.15.xlsx` (April 14, 2015 publication). All other files have the data year in the filename. Always trust the in-file `Year`/`School Year` column over the filename.
- **Detail level**: All rows are school-level. There are no state/district aggregation rows in any file. The transform should set `detail_level = "school"` for every row, which means `district_code` and `school_code` are both populated (no nulling needed).
- **Star Rating type**: The gold schema keeps `school_climate_star_rating` as `pl.Float64` (the transform chose Float64 for cross-topic consistency with half-step FESR ratings; the 2025 quarter-star values now require a float). Values are 1-5. Do **not** scale to 0-1; this is an ordinal star rating, not a percentage (per "Percentage Scale Exceptions" in education CLAUDE.md).
- **CCRPI Single Score type**: The gold schema should keep `ccrpi_single_score` as `pl.Float64` (or `Float32`) on a 0-100 scale. Do **not** scale to 0-1; this is a composite score, not a percentage (per "Percentage Scale Exceptions" in education CLAUDE.md).

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| Year / School Year | not_in_gold | — | Used to derive `year` (Int32) per education domain conventions |
| System ID (2014-2024) / District Code (2025) | fact_key | district_code | Cast Utf8 + zfill(3); preserves 7-digit charter codes; FK to districts dimension |
| System Name (2014-2024) / District Name (2025) | dimension_attribute | — | district_name lives in `data/gold/education/_dimensions/districts.parquet` |
| School ID (2014-2024) / School Code (2025) | fact_key | school_code | Cast Utf8 + zfill(4); FK (composite with district_code) to schools dimension |
| School Name | dimension_attribute | — | school_name lives in `data/gold/education/_dimensions/schools.parquet` |
| CCRPI Single Score | not_in_gold | — | Removed in contract v2.0.0 (duplicated by `ccrpi_scoring_by_component`). Absent from 2024 and 2025 bronze. |
| Comparison Group (2025 only) | not_in_gold | — | Per-school grade-band label, 2025 only; `Exempt` equals a NULL rating. Not carried (adding it would be a new 2025-only column; see ETL Considerations). |
| School Climate Star Rating | fact_metric | school_climate_star_rating | Float64, ordinal 1-5 (NOT scaled): whole stars 2014-2024, quarter stars 2025. Null for schools without a rating. |

The fact table has no demographic dimension (the source is not broken out by subgroup) and no topic-specific categorical columns. Output: `data/gold/education/ccrpi_climate_star_rating/year=YYYY/schools.parquet` only — no `districts.parquet` or `states.parquet` since the source data has no aggregate rows.

## Corrections

Found during transform authoring (2026-06-12), each re-verified directly against the bronze files:

1. **The 2015 file contains one byte-identical duplicate row** — Murray County (`System ID` 705) / Spring Place Elementary School (`School ID` 1052) appears twice with identical values (CCRPI Single Score 68.6, Star Rating 5). This doc's per-file row count of 2,271 for 2015 is correct, but the duplicate is not mentioned anywhere. It is the only duplicate `(System ID, School ID)` key in any of the 7 files. Evidence: group-by count on zfilled IDs yields exactly one key with 2 rows, both rows identical on every column. Gold therefore has 2,270 rows for 2015 (one copy dropped by dedup).
2. **Star-rating null range is 11-60 per year, not "42-60 per year"** (ETL Considerations, "Star Rating nulls are real data" bullet). Actual per-year `School Climate Star Rating` null counts: 2014 = 17, 2015 = 28, 2016 = 35, 2017 = 11, 2018 = 42, 2019 = 42, 2024 = 60. The "42-60" claim only describes 2018-2024. The substance of the bullet (nulls are real, preserve them) is unchanged.
3. **All metric "nulls" are literal `NA` text markers — no file contains a blank metric cell** (found by the data review, 2026-06-12). The per-era "Suppression Markers" sections claim Era 1 and Era 3 use "true nulls (blank cells) rather than text suppression markers". Raw-cell inspection (pandas `dtype=str, keep_default_na=False`, confirmed at cell level with openpyxl) shows zero blank cells in either metric column in any of the 7 files: every missing value is the literal string `NA`. Per-file `NA` counts — CCRPI Single Score: 2014 = 25, 2015 = 123, 2016 = 127, 2017 = 89, 2018 = 33, 2019 = 35; School Climate Star Rating: 2014 = 17, 2015 = 28, 2016 = 35, 2017 = 11, 2018 = 42, 2019 = 42, 2024 = 60 — each exactly equals the null counts reported elsewhere in this doc. Earlier profiling read the numeric-typed columns through schema inference, which converted the `NA` strings to nulls silently, making them look like blank cells; only 2019's string-typed CCRPI column surfaced them as markers. There is no evidence the 2019 `NA`s differ in meaning from any other year's: `NA` marks "no score/rating published" (e.g., the 2018 DJJ Atlanta Youth Detention Center's star `NA` is a not-rated facility), not specifically privacy suppression. ETL impact: none — the shared reader nulls `NA` in all columns at read, so gold values are identical either way.

4. **2025 refresh (2026-10-25)**: with the 2025 file the per-year star-rating `NA` count range becomes 11-89 (2025 = 89, all `NA` text cells, all `Comparison Group` = `Exempt`). Raw-cell inspection with openpyxl: 1,440 float cells, 773 integer cells, 89 `NA` strings, 0 blank cells in the rating column.

Supplemental observed CCRPI score min/max per year: 2014 21.3-101.2, 2015 23.2-108.4, 2016 22.9-110.3, 2017 16.4-108.2, 2018 17.8-98.7, 2019 18.6-99.3 — consistent with the doc's bonus-point-era description (values above 100 through 2017, capped below 100 from 2018).

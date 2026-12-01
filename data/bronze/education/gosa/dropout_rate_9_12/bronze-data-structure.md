# dropout_rate_9_12 — Bronze Data Structure

## Overview

- Topic: dropout_rate_9_12
- Source: gosa
- Files: 15 files spanning 2011–2025 (school years 2010-11 through 2024-25)
- Unreadable files: none
- Year representation: present in both the filename (`dropout_rate_9_12_YYYY.csv`) and a `LONG_SCHOOL_YEAR` column (`YYYY-YY` format, e.g. `2024-25`)
- Filename-to-data year offset: same — filename year always equals the ending calendar year of the school year in `LONG_SCHOOL_YEAR` (e.g., `_2025.csv` contains `2024-25` rows; re-verified for the new 2025 file and the revised 2024 file)
- Detail levels: state, district, school
- Percentage scale: 0–100 (for `PROGRAM_PERCENT`)
- Checksums generated: 2026-10-24

## Source Provenance

- **Source URL**: https://goews.georgia.gov/dashboards-data-report-card/downloadable-data (Downloadable Data page of the Governor's Office of Education and Workforce Strategy, GOEWS, formerly GOSA; the old `gosa.georgia.gov` page redirects there). Files are served from `https://download.gosa.ga.gov/<year>/<file>`.
- **2011–2023 files**:
  - **Retrieved**: unknown — predates provenance tracking
  - **Method**: manual download (assumed; not recorded at acquisition time)
- **`dropout_rate_9_12_2025.csv`** (2024-25, new):
  - **File URL**: https://download.gosa.ga.gov/2025/9-12_Dropouts_2024-25_2026-02-19_00_32_26.csv (renamed to this dir's `dropout_rate_9_12_YYYY.csv` pattern)
  - **Retrieved**: 2026-10-24
  - **Method**: scripted fetch (curl) of the publisher's download link, read from the download page that day
- **`dropout_rate_9_12_2024.csv`** (2023-24, revised — replaced with the publisher's current file):
  - **File URL**: https://download.gosa.ga.gov/2024/9-12_Dropouts_2023-24_2025-01-14_16_53_10.csv (renamed to this dir's naming pattern)
  - **Retrieved**: 2026-10-24
  - **Method**: scripted fetch (curl), as above
  - **Change vs. the copy held before**: same 11,130 rows; ignoring `GRADES_SERVED_DESC` every row is identical (compared by the parent session before replacement). Only `GRADES_SERVED_DESC` values differ (now 40 distinct strings, was 31), and that column is not carried into gold, so 2024 gold is not expected to change.

## File Checksums

Generated: 2026-10-24

| File | SHA-256 |
|------|---------|
| dropout_rate_9_12_2011.csv | 2d12c62577e747bb690891d4d78430058405d225901955c68987d3422a860375 |
| dropout_rate_9_12_2012.csv | 39f061e90b4702fbc28aa00f44c2201f4f9200efa43382d17c4369b03de87744 |
| dropout_rate_9_12_2013.csv | 3f42f2ce5e76201e9566d60c4bbe4fa2f2ff2e37ffb55e371aa5ffa950489be0 |
| dropout_rate_9_12_2014.csv | 63ef3ebf8abb81a90a8bb9d26c5425ebfe211f4d514649af611b7851818b8841 |
| dropout_rate_9_12_2015.csv | 3cbc3b7fa66cd4ac840eadb3d9857345ddeb000d0b968e7c50bb2e186a172633 |
| dropout_rate_9_12_2016.csv | c8bda1283059ab726e9feb83e432cc6f2e72cb109860e1f58f0eec388dbef208 |
| dropout_rate_9_12_2017.csv | 87b255e4a42d7dafce2aea7ea76c7b93ebf4069808d3ffee19911f8b02d5803a |
| dropout_rate_9_12_2018.csv | 95193f21c90a6ec900ebd2f38f66ab8b5c5d13dcdea7013b2b525f82f55c6084 |
| dropout_rate_9_12_2019.csv | d7b3ab53a1282e7135fd122e26f729e71f0472be6b84fd73dce99e6560814a2c |
| dropout_rate_9_12_2020.csv | 477b1f26def07ae6e1e14025fe7b6ac1c12c0363377c5f0f4e5c5796ef686630 |
| dropout_rate_9_12_2021.csv | f4aa0f251a69c1267ef03508ecc4402cc83f07039b033f1a803c12c3d5ec5606 |
| dropout_rate_9_12_2022.csv | 82f98b9ebdefe9208bbc375bb444fa6cd32b334ed0d9de1232a308f77726db4d |
| dropout_rate_9_12_2023.csv | 811a932cda822ff2e094c7b2d295bbc8fd0e95d9c0c33e75d9057f8b19e8c4b1 |
| dropout_rate_9_12_2024.csv | b5344fe05747bd6d5244e523de7e69498041b9efd41b7dff4fbc24b3f40c4420 |
| dropout_rate_9_12_2025.csv | bc06980847a1503b8176f331cfb25d4dd7678b5a40e4a2bec69589d7d8b2bbe2 |

## Summary

This dataset reports the number of grade 9–12 dropouts (`PROGRAM_TOTAL`) and the dropout rate as a percentage (`PROGRAM_PERCENT`) for each Georgia public school, district, and the state, broken out by 15 demographic subgroups (race/ethnicity, gender, economic status, English proficiency, migrant status, disability status, plus an `ALL Students` total; 14 in 2020–2022 and 2025, which lack Limited English Proficient). Suppressed values (cells below the reporting threshold of 10) are explicit in every era — represented as nulls in 2011–2020 and as the literal string `TFS` ("too few students") in 2021–2025. Each file contains exactly one school-year of data.

## Measure-Family Assessment

- **Families found**: 1
- **Verdict**: SINGLE TOPIC (unchanged by the 2025 file, which carries the same two metric columns)

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | A grade 9–12 student dropping out during the school year | `PROGRAM_TOTAL` (dropout count; §2a component — the rate's numerator), `PROGRAM_PERCENT` (dropout rate; key metric) | `PROGRAM_PERCENT` → `dropout_rate` | — (single topic `dropout_rate_9_12`) |

## Eras

### Era 1: 2023–2025 (with `#RPT_NAME` header)

The 2023, 2024 and 2025 files carry a leading `#RPT_NAME` column whose only value is `9-12 Dropouts`. All other columns are identical to Era 2. The new 2025 file has exactly the same 11 column names as 2024, so it extends this era (no new era).

| Column | Description |
|--------|-------------|
| #RPT_NAME | Report name; constant `"9-12 Dropouts"`. Era 1 only. |
| LONG_SCHOOL_YEAR | School year as `YYYY-YY` (e.g., `2023-24`). One value per file. |
| DETAIL_LVL_DESC | Detail level: `State`, `District`, or `School` |
| SCHOOL_DSTRCT_CD | GOSA district code (3-digit standard or 7-digit charter); the literal `ALL` for state-level rows |
| SCHOOL_DSTRCT_NM | District name; the literal `All Column Values` for state-level rows |
| INSTN_NUMBER | GOSA school code (4-digit, zero-padded); the literal `ALL` for state and district rows |
| INSTN_NAME | School name; the literal `All Column Values` for state and district rows |
| GRADES_SERVED_DESC | Comma-separated grade levels served by the school (e.g., `09,10,11,12`); the broadest grade span of the district for district rows |
| LABEL_LVL_1_DESC | Demographic subgroup label, prefixed with `9-12 Drop Outs -` (15 distinct values in 2023–2024; 14 in 2025, without Limited English Proficient) |
| PROGRAM_TOTAL | Number of dropouts (integer ≥10) or the suppression marker `TFS` |
| PROGRAM_PERCENT | Dropout rate (0–100, one decimal place) or the suppression marker `TFS` |

#### Sample Data (2025)

| #RPT_NAME | LONG_SCHOOL_YEAR | DETAIL_LVL_DESC | SCHOOL_DSTRCT_CD | SCHOOL_DSTRCT_NM | INSTN_NUMBER | INSTN_NAME | GRADES_SERVED_DESC | LABEL_LVL_1_DESC | PROGRAM_TOTAL | PROGRAM_PERCENT |
|---|---|---|---|---|---|---|---|---|---|---|
| 9-12 Dropouts | 2024-25 | State | ALL | All Column Values | ALL | All Column Values | PK,KK,01,02,...,12 | 9-12 Drop Outs -ALL Students | 14129 | 2.4 |
| 9-12 Dropouts | 2024-25 | State | ALL | All Column Values | ALL | All Column Values | PK,KK,01,02,...,12 | 9-12 Drop Outs -American Indian/Alaskan | TFS | TFS |
| 9-12 Dropouts | 2024-25 | District | 601 | Appling County | ALL | All Column Values | PK,KK,01,02,...,12 | 9-12 Drop Outs -ALL Students | TFS | TFS |
| 9-12 Dropouts | 2024-25 | School | 761 | Atlanta Public Schools | 0182 | Benjamin E. Mays High School | 09,10,11,12 | 9-12 Drop Outs -Students Without Disability | 35 | 2.8 |
| 9-12 Dropouts | 2024-25 | School | 741 | Troup County | 1052 | LaGrange High School | 09,10,11,12 | 9-12 Drop Outs -Hispanic | TFS | TFS |
| 9-12 Dropouts | 2024-25 | School | 7820620 | State Specialty Schools I- Discovery Regional High School | 0620 | Discovery Regional High School | 09,10,11,12 | 9-12 Drop Outs -ALL Students | 22 | 9.6 |

#### Statistics (2025)

- Row count: 10,318 (2024: 11,130)
- All columns are stored as `Utf8` (string) on read
- 0 nulls in any column
- `PROGRAM_TOTAL` (numeric cells only, n = 2,412): min 10, median 23, mean 82.5, max 14,129 (the state `ALL Students` row); all integers
- `PROGRAM_PERCENT` (numeric cells only, n = 2,412): min 0.2, median 2.4, mean 4.39, max 45.5. Values below 1 are written without a leading zero (`.8`; 169 such cells) and whole numbers without a decimal (`2`); both cast cleanly to Float64. The same formatting appears in 2021–2024.

#### Null Counts (2025)

All 11 columns: 0 nulls. Suppressed metric values use the literal `TFS` string rather than null.

#### Categorical Columns (2025)

| Column | Distinct Count | Distinct Values (with row counts where useful) |
|--------|---------------|------------------------------------------------|
| #RPT_NAME | 1 | `9-12 Dropouts` (10,318) |
| LONG_SCHOOL_YEAR | 1 | `2024-25` (10,318) |
| DETAIL_LVL_DESC | 3 | `School` (7,070 = 505 schools × 14), `District` (3,234 = 231 districts × 14), `State` (14) |
| SCHOOL_DSTRCT_NM | 233 | District names (largest: Gwinnett County 434, DeKalb County 364, Fulton County 350, Cobb County 266, Atlanta Public Schools 252). Includes the sentinel `All Column Values` for the 14 state rows. |
| INSTN_NAME | 497 | School names. Includes the sentinel `All Column Values` (3,248 rows = 231 districts × 14 + 14 state). |
| GRADES_SERVED_DESC | 30 | Comma-separated grade strings; dominated by `09,10,11,12` (5,558) and `PK,KK,01,02,03,04,05,06,07,08,09,10,11,12` (3,318). Not carried into gold. |
| LABEL_LVL_1_DESC | 14 | The 2024 set minus `9-12 Drop Outs -Limited English Proficient` (each 737 rows). **No label is new in 2025**; Limited English Proficient is absent again, as in 2020–2022. |

#### Suppression Markers (2025)

| Column | Marker | Count | Meaning |
|--------|--------|-------|---------|
| SCHOOL_DSTRCT_CD | `ALL` | 14 | State-level rows (one per demographic) |
| INSTN_NUMBER | `ALL` | 3,248 | State and district aggregate rows |
| PROGRAM_TOTAL | `TFS` | 7,906 (School 5,375 = 76.0% of school rows; District 2,530 = 78.2%; **State 1**) | "Too few students" — cell suppressed |
| PROGRAM_PERCENT | `TFS` | 7,906 | Same rows as `PROGRAM_TOTAL` (always co-suppressed; verified: 0 rows with exactly one suppressed) |

No marker is new in 2025 (`TFS` and `ALL` only).

#### 2025 changes to watch (new relative to 2011–2024)

- **First suppressed state row in any year.** The state `American Indian/Alaskan` row is `TFS` / `TFS` in 2025. Every state row in 2011–2024 is published (state AI/AN: 47 in 2021, 70 in 2022, 52 in 2023, 51 in 2024). The other three state partitions still sum exactly to the `ALL Students` total (14,129): male + female = 14,129; economically disadvantaged + not = 14,129; with + without disability = 14,129. The six race buckets now sum to 14,084, 45 short of the total; the gap is the suppressed AI/AN count. A gap of 45 is above the n=10 cell threshold, so the suppression is not the usual count < 10 rule (cause not documented in the file; possibly a denominator rule). The sibling `dropout_rate_7_12` 2025 file suppresses its state AI/AN row too.
- **Limited English Proficient absent.** 14 labels, not 15; the subgroup returned in 2023–2024 and is gone again in 2025.
- **One school-only state charter with no district rows.** `7820620` (State Specialty Schools I- Discovery Regional High School, school `0620`) is new in 2024-25 and appears only as 14 School rows; the file has no District rows for it. Every other 7-digit charter with School rows (17 in 2025, all single-school) also has District rows that repeat the school's values, as in 2024. This is the only school-row district without district rows in 2025 (2024: none). The known GOSA 2024-25 issue of dropping district rows for single-school state charters affects only this one charter here. Full-history scan (2011–2025): the same pattern occurred once before, in 2018, for `7820618` (State Charter Schools- Coastal Plains Charter High School - Candler Campus, school `0618`, its first year); it already sits in approved gold that way. (2022's `7830627` / `7830636` are the mislabeled aggregates described under Era 2, not missing district rows.)
- **No parent-code keying.** No rows use a 3-digit `782` / `783` parent code; all state charters keep their 7-digit codes (50 distinct 7-digit codes in 2025; 52 in 2024).
- **District / school churn vs. 2024.** District codes present in 2024 but absent in 2025: `7820121` (Utopian Academy for the Arts Charter School) and `7820212` (Cherokee Charter Academy), both district-row-only in 2024; `7830310` (Fulton Leadership Academy), which also loses its school row. No district code is new in 2025 (7820620 has only school rows). Schools new in 2025: 660/1326 Promise Career Institute School, 675/0805 Impact Academy High School, 682/0202 Virtual Preparatory Academy of GA @ Jenkins, 714/0111 GA Baptist Children's Home - Meansville Campus, 776/0212 Horizon Academy School, 7820620/0620 Discovery Regional High School. Eight 2024 schools are absent (incl. 7830310/0310). All 2025 district codes and (district, school) pairs are present in the rebuilt education dimensions (checked 2026-10-24: 0 missing).
- **Grain unchanged.** Zero duplicate (detail level × district × school × label) groups; no School row carries `INSTN_NUMBER=ALL` (the 2022 mislabeling does not recur); no District row carries a school number.

#### Sample Data (2024)

| #RPT_NAME | LONG_SCHOOL_YEAR | DETAIL_LVL_DESC | SCHOOL_DSTRCT_CD | SCHOOL_DSTRCT_NM | INSTN_NUMBER | INSTN_NAME | GRADES_SERVED_DESC | LABEL_LVL_1_DESC | PROGRAM_TOTAL | PROGRAM_PERCENT |
|---|---|---|---|---|---|---|---|---|---|---|
| 9-12 Dropouts | 2023-24 | State | ALL | All Column Values | ALL | All Column Values | PK,KK,01,02,...,12 | 9-12 Drop Outs -ALL Students | 16616 | 2.8 |
| 9-12 Dropouts | 2023-24 | State | ALL | All Column Values | ALL | All Column Values | PK,KK,01,02,...,12 | 9-12 Drop Outs -American Indian/Alaskan | 51 | 4.1 |
| 9-12 Dropouts | 2023-24 | District | 601 | Appling County | ALL | All Column Values | PK,KK,01,02,...,12 | 9-12 Drop Outs -ALL Students | TFS | TFS |
| 9-12 Dropouts | 2023-24 | District | 793 | Vidalia City | ALL | All Column Values | PK,KK,01,02,...,12 | 9-12 Drop Outs -Students Without Disability | 11 | 1.6 |
| 9-12 Dropouts | 2023-24 | School | 761 | Atlanta Public Schools | 0212 | Kipp Atlanta Collegiate Charter School | 09,10,11,12 | 9-12 Drop Outs -White | TFS | TFS |

#### Statistics (2024)

- Row count: 11,130
- All columns are stored as `Utf8` (string) on read
- 0 nulls in any column

#### Null Counts (2024)

All 11 columns: 0 nulls. Suppressed metric values use the literal `TFS` string rather than null.

#### Categorical Columns (2024)

| Column | Distinct Count | Distinct Values (with row counts where useful) |
|--------|---------------|------------------------------------------------|
| #RPT_NAME | 1 | `9-12 Dropouts` (11,130) |
| LONG_SCHOOL_YEAR | 1 | `2023-24` (11,130) |
| DETAIL_LVL_DESC | 3 | `School` (7,605), `District` (3,510), `State` (15) |
| SCHOOL_DSTRCT_NM | 235 | District names (largest: Gwinnett County 465, DeKalb 420, Fulton 360, Cobb 285, APS 270). Includes the sentinel `All Column Values` for the 15 state rows. |
| INSTN_NAME | 499 | School names. Includes the sentinel `All Column Values` (3,525 rows = 234 districts × 15 demographics + 15 state). |
| GRADES_SERVED_DESC | 40 | Comma-separated grade strings; dominated by `09,10,11,12` (5,700) for high schools and `PK,KK,01,02,03,04,05,06,07,08,09,10,11,12` (3,510) for full-K-12 districts and the state aggregate. (Revised file, retrieved 2026-10-24; the copy held before had 31 distinct strings, `09,10,11,12` 5,790. This is the only column that changed, and it is not in gold.) |
| LABEL_LVL_1_DESC | 15 | `9-12 Drop Outs -ALL Students`, `9-12 Drop Outs -American Indian/Alaskan`, `9-12 Drop Outs -Asian/Pacific Islander`, `9-12 Drop Outs -Black`, `9-12 Drop Outs -Economically Disadvantaged`, `9-12 Drop Outs -Female`, `9-12 Drop Outs -Hispanic`, `9-12 Drop Outs -Limited English Proficient`, `9-12 Drop Outs -Male`, `9-12 Drop Outs -Migrant`, `9-12 Drop Outs -Multi-Racial`, `9-12 Drop Outs -Not Economically Disadvantaged`, `9-12 Drop Outs -Students With Disability`, `9-12 Drop Outs -Students Without Disability`, `9-12 Drop Outs -White` (each 742 rows in 2024) |

#### Suppression Markers (2024)

| Column | Marker | Count | Meaning |
|--------|--------|-------|---------|
| SCHOOL_DSTRCT_CD | `ALL` | 15 | State-level rows (one per demographic) |
| INSTN_NUMBER | `ALL` | 3,525 | State and district aggregate rows |
| PROGRAM_TOTAL | `TFS` | 8,322 | "Too few students" — cell suppressed for privacy (cohort <10) |
| PROGRAM_PERCENT | `TFS` | 8,322 | Same as `PROGRAM_TOTAL` (always co-suppressed) |

`PROGRAM_TOTAL` and `PROGRAM_PERCENT` are stored as strings because of the `TFS` marker; the underlying numeric values are integers (counts ≥10) and one-decimal-place floats (0.4–81.1) respectively.

### Era 2: 2011–2022 (no `#RPT_NAME` header)

10 columns, identical names and roles as Era 1 except for the missing `#RPT_NAME` column.

| Column | Description |
|--------|-------------|
| LONG_SCHOOL_YEAR | School year as `YYYY-YY` (e.g., `2021-22`). One value per file. |
| DETAIL_LVL_DESC | Detail level: `State`, `District`, or `School` |
| SCHOOL_DSTRCT_CD | GOSA district code; the literal `ALL` for state-level rows |
| SCHOOL_DSTRCT_NM | District name; the literal `All Column Values` for state-level rows |
| INSTN_NUMBER | GOSA school code; the literal `ALL` for state and district rows |
| INSTN_NAME | School name; the literal `All Column Values` for state and district rows |
| GRADES_SERVED_DESC | Comma-separated grade levels served (variable) |
| LABEL_LVL_1_DESC | Demographic subgroup label, prefixed with `9-12 Drop Outs -` (15 distinct values, identical set to Era 1) |
| PROGRAM_TOTAL | Number of dropouts (integer ≥10), `TFS` (in 2021–2022), or null (in 2011–2020) |
| PROGRAM_PERCENT | Dropout rate (0–100), `TFS` (in 2021–2022), or null (in 2011–2020) |

#### Sample Data (2022)

| LONG_SCHOOL_YEAR | DETAIL_LVL_DESC | SCHOOL_DSTRCT_CD | SCHOOL_DSTRCT_NM | INSTN_NUMBER | INSTN_NAME | GRADES_SERVED_DESC | LABEL_LVL_1_DESC | PROGRAM_TOTAL | PROGRAM_PERCENT |
|---|---|---|---|---|---|---|---|---|---|
| 2021-22 | School | 721 | Richmond County | 0213 | Richmond County Technical Career Magnet School | 06,07,08,09,10,11,12 | 9-12 Drop Outs -Not Economically Disadvantaged | TFS | TFS |
| 2021-22 | School | 608 | Bartow County | 0105 | Adairsville High School | 09,10,11,12 | 9-12 Drop Outs -Not Economically Disadvantaged | TFS | TFS |
| 2021-22 | School | 791 | Trion City | 0301 | Trion High School | 09,10,11,12 | 9-12 Drop Outs -Black | TFS | TFS |
| 2021-22 | School | 711 | Peach County | 2052 | Peach County High School | 09,10,11,12 | 9-12 Drop Outs -Economically Disadvantaged | 16 | 1.4 |

#### Sample Data (2011)

| LONG_SCHOOL_YEAR | DETAIL_LVL_DESC | SCHOOL_DSTRCT_CD | SCHOOL_DSTRCT_NM | INSTN_NUMBER | INSTN_NAME | GRADES_SERVED_DESC | LABEL_LVL_1_DESC | PROGRAM_TOTAL | PROGRAM_PERCENT |
|---|---|---|---|---|---|---|---|---|---|
| 2010-11 | School | 667 | Gwinnett County | 0189 | Phoenix High School | 09,10,11,12 | 9-12 Drop Outs -Economically Disadvantaged | 152 | 33 |
| 2010-11 | School | 613 | Brantley County | 1050 | Brantley County High School | 09,10,11,12 | 9-12 Drop Outs -Multi-Racial | null | null |
| 2010-11 | District | 668 | Habersham County | ALL | All Column Values | PK,KK,01,02,...,12 | 9-12 Drop Outs -Asian/Pacific Islander | null | null |

#### Statistics (Era 2 row counts and suppression representation)

| Year | Rows | PROGRAM_TOTAL nulls | PROGRAM_TOTAL suppression marker |
|------|------|---------------------|----------------------------------|
| 2011 | 9,885 | 6,270 | (none — uses null) |
| 2012 | 9,960 | 6,264 | (none — uses null) |
| 2013 | 9,900 | 6,390 | (none — uses null) |
| 2014 | 9,990 | 6,530 | (none — uses null) |
| 2015 | 10,230 | 6,703 | (none — uses null) |
| 2016 | 10,275 | 6,836 | (none — uses null) |
| 2017 | 10,155 | 6,759 | (none — uses null) |
| 2018 | 10,500 | 7,170 | (none — uses null) |
| 2019 | 10,575 | 7,554 | (none — uses null) |
| 2020 | 9,940 | 7,459 | (none — uses null) |
| 2021 | 10,052 | 0 | `TFS` (7,247 rows) |
| 2022 | 10,122 | 0 | `TFS` (7,089 rows) |

#### Null Counts (Era 2)

`LONG_SCHOOL_YEAR`, `DETAIL_LVL_DESC`, `SCHOOL_DSTRCT_CD`, `SCHOOL_DSTRCT_NM`, `INSTN_NUMBER`, `INSTN_NAME`, `GRADES_SERVED_DESC`, `LABEL_LVL_1_DESC`: always 0 nulls.

`PROGRAM_TOTAL` and `PROGRAM_PERCENT`: nulls in 2011–2020 (representing suppression); 0 nulls in 2021–2022 (suppression switched to the `TFS` literal).

#### Categorical Columns (2022)

| Column | Distinct Count | Notes |
|--------|---------------|-------|
| LONG_SCHOOL_YEAR | 1 | `2021-22` |
| DETAIL_LVL_DESC | 3 | `School` (7,028), `District` (3,080), `State` (14) |
| SCHOOL_DSTRCT_NM | 223 | Includes `All Column Values` sentinel |
| INSTN_NAME | 492 | Includes `All Column Values` sentinel (3,122 rows) |
| GRADES_SERVED_DESC | 40 | Dominated by `09,10,11,12` (5,292) and `PK,KK,01,02,03,04,05,06,07,08,09,10,11,12` (3,066) |
| LABEL_LVL_1_DESC | 14 in 2022 (15 in most years; identical set to Era 1, but a single demographic may have zero rows in a given year) |

#### Categorical Columns (2011)

| Column | Distinct Count | Notes |
|--------|---------------|-------|
| LONG_SCHOOL_YEAR | 1 | `2010-11` |
| DETAIL_LVL_DESC | 3 | `School` (7,095), `District` (2,775), `State` (15) |
| GRADES_SERVED_DESC | 39 | Same dominant patterns as 2022 |
| LABEL_LVL_1_DESC | 15 | Same set of 15 demographic labels as Era 1 |

#### Suppression Markers (Era 2)

| Column | Marker | Years | Notes |
|--------|--------|-------|-------|
| SCHOOL_DSTRCT_CD | `ALL` | all | State-level rows |
| INSTN_NUMBER | `ALL` | all | State and district rows |
| PROGRAM_TOTAL | empty/null | 2011–2020 | Privacy suppression |
| PROGRAM_TOTAL | `TFS` | 2021–2022 | Privacy suppression (cohort <10) |
| PROGRAM_PERCENT | empty/null | 2011–2020 | Privacy suppression (always co-suppressed with `PROGRAM_TOTAL`) |
| PROGRAM_PERCENT | `TFS` | 2021–2022 | Privacy suppression |

## ETL Considerations

- **`#RPT_NAME` is Era-1-only and constant.** Drop it during read for Era 1 files (or read both eras with `infer_schema_length=0` and select the common 10 columns) so the column-set is uniform before transforming.
- **Two distinct suppression representations.** 2011–2020 use empty/null cells; 2021–2025 use the literal string `TFS`. The transform must convert `TFS` to null before casting `PROGRAM_TOTAL` to integer and `PROGRAM_PERCENT` to float (e.g., `pl.col("PROGRAM_TOTAL").replace("TFS", None).cast(pl.Int64, strict=False)`).
- **Numeric columns are stored as strings.** `PROGRAM_TOTAL` and `PROGRAM_PERCENT` need explicit casts. `PROGRAM_TOTAL` is an integer (minimum is 10 because of the cell-size threshold). `PROGRAM_PERCENT` is a float on a 0–100 scale; per `src/etl/education/CLAUDE.md`, scoring/score-style metrics keep their natural scale, but a percentage like dropout rate is a standard percentage and should follow the project rule for percentages — confirm with `data-cleaning-standards` whether to keep 0–100 or rescale to 0–1.
- **Geography sentinels.** `SCHOOL_DSTRCT_CD = "ALL"`, `INSTN_NUMBER = "ALL"`, `SCHOOL_DSTRCT_NM = "All Column Values"`, and `INSTN_NAME = "All Column Values"` mark aggregate rows. Per the education domain conventions, derive `detail_level` from `DETAIL_LVL_DESC` (lower-case it: `State`/`District`/`School` → `state`/`district`/`school`) and null out `district_code` for state rows and `school_code` for state and district rows. The sentinel strings must NOT be carried into the gold fact table.
- **District code formatting.** District codes are 3-digit standard or 7-digit charter codes stored as strings (e.g., `601`, `7991894`). Apply `.str.zfill(3)` (per education CLAUDE.md) — never truncate. School codes are 4 digits and need `.str.zfill(4)`. Both columns must be read as `Utf8` (avoid Polars' integer inference dropping leading zeros).
- **Demographic mapping.** All 15 `LABEL_LVL_1_DESC` values share the prefix `9-12 Drop Outs -`. Strip the prefix and map to the global demographics dimension. Note `Multi-Racial` (vs `Multiracial`), `American Indian/Alaskan` (vs `American Indian/Alaska Native`), and `Asian/Pacific Islander` (which is a combined category — confirm it maps to a single demographic key, not split). `ALL Students` is the total row.
- **`GRADES_SERVED_DESC` is metadata, not a metric.** It describes which grades the institution serves and varies even within a single school (district aggregate rows use the broadest span of any school in the district). It is not needed in the gold fact table because the topic is already scoped to grades 9–12.
- **`LONG_SCHOOL_YEAR` derivation.** Convert `YYYY-YY` to a 4-digit ending year for the gold `year` column. The filename year matches the ending year, so either source produces the same value.
- **One row per (year × geography × demographic).** Confirmed that 2024 has 11,130 = 234 districts × 15 demographics + 1 state × 15 demographics + ~7,605 schools, etc. (counts vary year to year as schools open/close). No multi-row aggregation is required during transform.
- **2025: a state row is suppressed for the first time.** The state `American Indian/Alaskan` row is `TFS` in 2025 (both metrics). Any check that assumes every state row is published, or that the six state race buckets sum exactly to the `ALL Students` total, fails for 2025 (race sum 14,084 vs. total 14,129). Keep the row as NULL (bronze-real suppression; never impute the 45-student gap from the partition). The checks should exempt this row or year explicitly. The gender, economic and disability partitions still sum exactly to the total in 2025.
- **2025: Limited English Proficient absent again.** 14 labels; `english_learners` has no 2025 rows. Any check or prose that pins the LEP gap to 2020–2022, or says it "returns in 2023", must cover 2025 as well.
- **2025: one charter school without a district aggregate.** `7820620` (Discovery Regional High School, new in 2024-25) has School rows only. Do not synthesize District rows from the school row (even though every other single-school charter's District rows repeat its School rows exactly); the district aggregate is simply absent for that district in 2025. Both `7820620` and `7820620/0620` are in the rebuilt dimensions.
- **2025: no 782/783 parent-code keying.** All charter rows keep their 7-digit district codes; no remapping is needed.
- **Revised 2024 file.** Differs from the copy held before only in `GRADES_SERVED_DESC` (not in gold); 2024 gold should be unchanged by the replacement. Any 2024 change would come from the rebuilt dimensions (FK checks) only.
- **`SCHOOL_DSTRCT_NM` and `INSTN_NAME` belong in dimension tables, not the fact table.** Per the education domain conventions, names live in `data/gold/education/_dimensions/districts.parquet` and `schools.parquet` and should be excluded from the gold fact rows (only `district_code` and `school_code` survive into the fact table).

## Gold Schema Classification

For each bronze column (across all eras), classify its role in the gold star schema:

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| #RPT_NAME | not_in_gold | — | Era 1 only; constant `"9-12 Dropouts"` (no information) |
| LONG_SCHOOL_YEAR | fact_key | year | Convert `YYYY-YY` → ending 4-digit year as `pl.Int32` |
| DETAIL_LVL_DESC | not_in_gold | — | Used to drive geography nulling; implicit in output filename (`states.parquet` / `districts.parquet` / `schools.parquet`) |
| SCHOOL_DSTRCT_CD | fact_key | district_code | Cast to `pl.Utf8`, `.str.zfill(3)`; null out for state rows; sentinel `ALL` → null |
| SCHOOL_DSTRCT_NM | dimension_attribute | — | `district_name` in `districts.parquet` (title case); sentinel `All Column Values` excluded |
| INSTN_NUMBER | fact_key | school_code | Cast to `pl.Utf8`, `.str.zfill(4)`; null out for state/district rows; sentinel `ALL` → null |
| INSTN_NAME | dimension_attribute | — | `school_name` in `schools.parquet` (title case); sentinel `All Column Values` excluded |
| GRADES_SERVED_DESC | not_in_gold | — | Institution-level metadata; not relevant for a 9-12-scoped fact |
| LABEL_LVL_1_DESC | fact_key | demographic | FK to global demographics dimension. Strip the `"9-12 Drop Outs -"` prefix and map remaining label to the demographic key |
| PROGRAM_TOTAL | fact_metric | dropout_count | `pl.Int64`. Replace `TFS` with null, then cast (handles both Era 2 nulls and Era 1/late-Era-2 `TFS`) |
| PROGRAM_PERCENT | fact_metric | dropout_rate | `pl.Float64` on 0–100 scale. Replace `TFS` with null, then cast |

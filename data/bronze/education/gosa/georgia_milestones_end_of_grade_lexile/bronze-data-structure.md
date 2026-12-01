# georgia_milestones_end_of_grade_lexile — Bronze Data Structure

## Overview

- Topic: georgia_milestones_end_of_grade_lexile (files named `georgia_milestones_end_of_grade_eog_lexile_scores_YYYY.csv`)
- Source: gosa (publisher now GOEWS, formerly GOSA)
- Files: 10 files spanning 2015-2025 (2020 is missing — no testing due to COVID-19)
- Unreadable files: none
- Year representation: `SCHOOL_YEAR` column (integer, 4-digit, spring-year convention — e.g., `2025` means school year 2024-2025). Filename year (`..._YYYY.csv`) matches the `SCHOOL_YEAR` column value exactly in all 10 files (2025 re-verified 2026-10-25: one value, `2025`).
- Filename-to-data year offset: same (filename year = data year)
- Detail levels: state, district, school (identified via `DETAIL_LEVEL` column)
- Percentage scale: not applicable — all metrics are counts (integers) or raw Lexile scores (floats). No percentage columns in bronze.
- Checksums generated: 2026-10-25

## Source Provenance

- **Source URL**: the GOEWS (formerly GOSA) Downloadable Data page,
  https://goews.georgia.gov/dashboards-data-report-card/downloadable-data
  (`gosa.georgia.gov/dashboards-data-report-card/downloadable-data` redirects there).
  Files are served from `https://download.gosa.ga.gov/<year>/<file>`.
- **2015-2024 files**:
  - **Retrieved**: unknown — predates provenance tracking
  - **Method**: manual download (assumed; not recorded at acquisition time)
  - The held 2024 file was compared on 2026-10-24 with the 2023-24 file the publisher
    currently serves and is identical (no revision); its checksum is unchanged.
- **2025 file** (`georgia_milestones_end_of_grade_eog_lexile_scores_2025.csv`, school year 2024-25):
  - **Source URL**: https://download.gosa.ga.gov/2025/EOG_LEXILE_2025_FEB192026.csv
    (renamed on arrival to this directory's naming pattern)
  - **Retrieved**: 2026-10-24
  - **Method**: scripted fetch (curl) of the publisher's download link, read from the
    download page that day
  - The `FEB192026` in the publisher's filename suggests a 2026-02-19 publication date
    (inferred from the name only; not confirmed).

## File Checksums

Generated: 2026-10-25

| File | SHA-256 |
|------|---------|
| georgia_milestones_end_of_grade_eog_lexile_scores_2015.csv | dcab62fcfe16d591d25a50799ebcb5b6678d35f8b9dc98b438a7c64e0d6b6783 |
| georgia_milestones_end_of_grade_eog_lexile_scores_2016.csv | 0d94267df59f9d07e662d936094abf7f9f04be4abdadc43473a0942153ebe876 |
| georgia_milestones_end_of_grade_eog_lexile_scores_2017.csv | db072200ab32f031f4e0043605cb83a29fea2645c1c875147638743ee40a5cd7 |
| georgia_milestones_end_of_grade_eog_lexile_scores_2018.csv | 14caa6626a282d7a313a211cd9fab322f5eb56924fc42c8e2f51f70bb8b1cfc8 |
| georgia_milestones_end_of_grade_eog_lexile_scores_2019.csv | 5c8bcfbcde94fe10532e8accfcfda852c920013f85a302c7d57da60c17b5b5d3 |
| georgia_milestones_end_of_grade_eog_lexile_scores_2021.csv | 1b357ba87314f1153360aa4444443dd52f4f3b34667276c2f2d3a412ee13e306 |
| georgia_milestones_end_of_grade_eog_lexile_scores_2022.csv | 499d34b960a15782126dfefce033feaeada948015516907da8fc841bda9435fc |
| georgia_milestones_end_of_grade_eog_lexile_scores_2023.csv | b7062c0e7dbce77f09cbfcb264ce97e35f91aef25c8b578804cf0a3ffe4f336a |
| georgia_milestones_end_of_grade_eog_lexile_scores_2024.csv | 973e77461f2f07e660e253f58868df078e073807be09c032d05113fa9f4bb68d |
| georgia_milestones_end_of_grade_eog_lexile_scores_2025.csv | 7a93d634733705e2bc5b354b5931ae46b5b0448ad467ef0fd74c433ec21944b4 |

The 2015-2024 checksums are unchanged from the previous generation (2026-05-22).

## Summary

This dataset reports **Lexile reading score outcomes** for students taking the Georgia Milestones End-of-Grade (EOG) English Language Arts assessment in grades 3-8. Each row represents a single grade level at a specific geography (state / district / school). Metrics include:

- `TOTAL_STUDENTS_TESTED` — students who took the EOG ELA assessment
- `STUDENTS_WITH_LEXILE` — students who received a Lexile score
- `LEXILE_ON_OR_ABOVE_MIDPOINT` — students whose Lexile score met or exceeded the grade-band "stretch midpoint" (a national reading-level benchmark)
- `NO_LEXILE_SCORE` — students tested but who did not receive a Lexile score (e.g., because they did not meet the minimum scale-score threshold)
- `AVG_LEXILE_SCORE` — mean Lexile score for the grade/geography (typical range ~400-1400L)

No demographic breakouts are provided — this dataset is strictly grade-by-geography aggregates.

## Measure-Family Assessment

- **Families found**: 1
- **Verdict**: SINGLE TOPIC (unchanged by the 2025 file, which has the same five measures)

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | One sitting of the Georgia Milestones EOG ELA test and the Lexile measure it yields | TOTAL_STUDENTS_TESTED, STUDENTS_WITH_LEXILE, LEXILE_ON_OR_ABOVE_MIDPOINT, NO_LEXILE_SCORE, AVG_LEXILE_SCORE | AVG_LEXILE_SCORE (gold `avg_lexile_score`) | — (single topic) |

Membership: `STUDENTS_WITH_LEXILE` is the average's N (component, denominator);
`TOTAL_STUDENTS_TESTED`, `LEXILE_ON_OR_ABOVE_MIDPOINT` and `NO_LEXILE_SCORE` are counts in
the subset hierarchy of the same test sitting (tested ⊇ with Lexile ⊇ at/above midpoint;
tested ⊇ without Lexile).

## Eras

### Era 1: 2015-2025 (all years share identical column names)

| Column | Description |
|--------|-------------|
| SCHOOL_YEAR | Reporting school year (spring-year convention, e.g., `2024` = 2023-2024). Integer. |
| DETAIL_LEVEL | Geographic aggregation level: `State Level`, `District Level`, or `School Level`. |
| SCHOOL_DSTRCT_CD | District/LEA code. 3-digit for traditional systems (e.g., `601` = Appling County); 7-digit for state charter schools (e.g., `7830643`). Literal string `"All"` (2015-2024) or `"ALL"` (2025) at state-level rollup rows. Stored as string. |
| SCHOOL_DSTRCT_NM | District/LEA name. Literal string `"All"` (2015-2024) or `"ALL"` (2025) at state-level rollup rows. |
| INSTN_NUMBER | Institution number (4-digit zero-padded string, e.g., `0200`). Literal string `"All"` (2015-2024) or `"ALL"` (2025) at district-level and state-level rollup rows. |
| INSTN_NAME | School name. Literal string `"All"` (2015-2024) or `"ALL"` (2025) at district-level and state-level rollup rows. |
| ACDMC_LVL_CD | Academic level code = grade level. Stored in the raw CSV as a quoted, zero-padded 2-char string (`"03"`–`"08"`) in every year; schema inference parses it as integer 3–8. Read as string to preserve the padding. |
| TOTAL_STUDENTS_TESTED | Count of students who took the EOG ELA assessment. Integer in 2015-2019; string (with `TFS` suppression) in 2021-2025. |
| STUDENTS_WITH_LEXILE | Count of tested students who received a Lexile score. Integer in 2015-2019; string (with `TFS` suppression) in 2021-2025. |
| LEXILE_ON_OR_ABOVE_MIDPOINT | Count of students whose Lexile score met or exceeded the grade-band stretch midpoint. Integer in 2015-2019; string (with `TFS` suppression) in 2021-2025. |
| NO_LEXILE_SCORE | Count of tested students who did not receive a Lexile score. Integer in 2015-2019; string (with `TFS` suppression) in 2021-2025. |
| AVG_LEXILE_SCORE | Mean Lexile score for the grade/geography. Float in 2015-2019; string (with `TFS` suppression) in 2021-2025. |

> Column *names* are identical across all ten files (the 2025 header is byte-identical to 2024's: same 12 quoted names, same order), so this is a single era. However, the **dtype and null/suppression semantics change in 2021** (pre-COVID vs post-COVID suppression regime), and the **2025 file changes three things inside the same columns**: the rollup placeholder is uppercase `ALL`, `TOTAL_STUDENTS_TESTED` is counted on a new basis, and `STUDENTS_WITH_LEXILE` exceeds `TOTAL_STUDENTS_TESTED` in 18 cells — see ETL Considerations 12-16 below.

#### Sample Data (new file: 2025)

```
SCHOOL_YEAR  DETAIL_LEVEL    SCHOOL_DSTRCT_CD  SCHOOL_DSTRCT_NM                                  INSTN_NUMBER  INSTN_NAME                                  ACDMC_LVL_CD  TOTAL_STUDENTS_TESTED  STUDENTS_WITH_LEXILE  LEXILE_ON_OR_ABOVE_MIDPOINT  NO_LEXILE_SCORE  AVG_LEXILE_SCORE
2025         District Level  664               Gordon County                                     ALL           ALL                                         07            460                    460                   264                          TFS              1092.9
2025         District Level  7830626           State Charter Schools II- Furlow Charter School   ALL           ALL                                         08            43                     43                    26                           TFS              1176.5
2025         School Level    692               Lowndes County                                    1052          Lowndes Middle School                       07            258                    258                   146                          TFS              1112.4
2025         School Level    644               DeKalb County                                     0309          Wadsworth Magnet School for High Achievers  07            53                     53                    52                           TFS              1421.4
2025         School Level    7830611           State Charter Schools II- Cirrus Charter Academy  0611          Cirrus Charter Academy                      05            56                     56                    16                           TFS              841.5
```

2025 state rows (all six grades):

| ACDMC_LVL_CD | TOTAL_STUDENTS_TESTED | STUDENTS_WITH_LEXILE | LEXILE_ON_OR_ABOVE_MIDPOINT | NO_LEXILE_SCORE | AVG_LEXILE_SCORE |
|---|---:|---:|---:|---:|---:|
| 03 | 127,195 | 127,193 | 53,042 | 22 | 635.4 |
| 04 | 124,338 | 124,341 | 51,736 | 17 | 789.3 |
| 05 | 126,572 | 126,572 | 69,753 | TFS | 947.5 |
| 06 | 126,137 | 126,137 | 60,014 | TFS | 975.1 |
| 07 | 127,609 | 127,609 | 73,831 | TFS | 1111.9 |
| 08 | 129,546 | 129,547 | 73,112 | TFS | 1138.2 |

#### Statistics (2025, after `cast(Float64, strict=False)`; 6,910 rows)

```
statistic   SCHOOL_YEAR  ACDMC_LVL_CD  TOTAL_STUDENTS_TESTED  STUDENTS_WITH_LEXILE  LEXILE_ON_OR_ABOVE_MIDPOINT  NO_LEXILE_SCORE  AVG_LEXILE_SCORE
count       6910         6910          6796                   6796                  6473                         2                6796
null_count  0            0             114                    114                   437                          6908             114
mean        2025         5.08          336.03                 336.03                176.49                       19.5             877.79
std         0            1.65          3813.84                3813.85               1982.90                      3.54             192.92
min         2025         3             10                     10                    10                           17               364.6
50%         2025         5             109                    109                   54                           22               893.7
max         2025         8             129546                 129547                73831                        22               1432.3
```

(`null_count` here is the `TFS` count; the raw 2025 file has zero empty fields.)

#### Sample Data (2024)

```
shape: (5, 12)
SCHOOL_YEAR  DETAIL_LEVEL   SCHOOL_DSTRCT_CD  SCHOOL_DSTRCT_NM                                      INSTN_NUMBER  INSTN_NAME                          ACDMC_LVL_CD  TOTAL_STUDENTS_TESTED  STUDENTS_WITH_LEXILE  LEXILE_ON_OR_ABOVE_MIDPOINT  NO_LEXILE_SCORE  AVG_LEXILE_SCORE
2024         School Level   721               Richmond County                                       3050          Bayvale Elementary School           4             57                     57                    TFS                          TFS              611.3
2024         School Level   631               Clayton County                                        0200          Roberta T. Smith Elementary School  4             132                    132                   19                           TFS              607
2024         School Level   7830643           State Charter Schools II- Amana Academy West Atlanta  0643          Amana Academy West Atlanta          4             32                     32                    14                           TFS              844.8
2024         School Level   684               Jones County                                          0106          Gray Station Middle School          7             201                    201                   139                          TFS              1174.6
2024         School Level   715               Polk County                                           0274          Eastside Elementary School          5             109                    109                   50                           TFS              928.3
```

#### Statistics

**2024 file (6,917 rows — suppression era):** All measurement columns are stored as strings because of `TFS`. After `cast(Float64, strict=False)`, describe yields numeric statistics equivalent to the 2019 pattern but with more nulls (from `TFS` conversions).

**2019 file (6,758 rows — pre-suppression era):**

```
statistic    SCHOOL_YEAR  ACDMC_LVL_CD  TOTAL_STUDENTS_TESTED  STUDENTS_WITH_LEXILE  LEXILE_ON_OR_ABOVE_MIDPOINT  NO_LEXILE_SCORE  AVG_LEXILE_SCORE
count        6758         6758          6617                   6615                  6615                         6617             6615
null_count   0            0             141                    143                   143                          141              143
mean         2019         5.06          361.87                 358.57                199.21                       3.45             901.48
std          0            1.65          4053.93                4017.71               2252.32                      85.96            189.79
min          2019         3             10                     10                    0                            0                446.7
50%          2019         5             117                    117                   61                           0                909.5
max          2019         8             136443                 136209                82633                        6697             1430.2
```

(Max values reflect state-level rollup rows.)

**Row counts by year:**

| Year | Rows |
|-----:|-----:|
| 2015 | 6,641 |
| 2016 | 6,664 |
| 2017 | 6,692 |
| 2018 | 6,741 |
| 2019 | 6,758 |
| 2021 | 6,768 |
| 2022 | 6,846 |
| 2023 | 6,881 |
| 2024 | 6,917 |
| 2025 | 6,910 |

#### Null Counts

> Correction (2026-06-11, rebuild review): the 2015-2018 metric-column null counts below were originally recorded as 0 — raw-bronze grep counts (empty CSV fields) match the transform manifest exactly and are now shown. Empty metric fields exist in EVERY 2015-2019 file, not just 2019.

| Year | SCHOOL_YEAR | DETAIL_LEVEL | SCHOOL_DSTRCT_CD | SCHOOL_DSTRCT_NM | INSTN_NUMBER | INSTN_NAME | ACDMC_LVL_CD | TOTAL_STUDENTS_TESTED | STUDENTS_WITH_LEXILE | LEXILE_ON_OR_ABOVE_MIDPOINT | NO_LEXILE_SCORE | AVG_LEXILE_SCORE |
|------|------------:|-------------:|-----------------:|-----------------:|-------------:|-----------:|-------------:|----------------------:|---------------------:|----------------------------:|----------------:|-----------------:|
| 2015 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 129 | 131 | 131 | 129 | 131 |
| 2016 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 126 | 127 | 127 | 126 | 127 |
| 2017 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 128 | 128 | 128 | 128 | 128 |
| 2018 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 136 | 137 | 137 | 136 | 137 |
| 2019 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 141 | 143 | 143 | 141 | 143 |
| 2021 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2022 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2023 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2024 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2025 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

In 2021-2025, zero true nulls because suppressed values are encoded as the literal string `"TFS"` instead of null. Every 2015-2019 file carries empty metric fields (126-143 per metric column per year, table above). They are consistent with the same small-cell suppression written as a blank (checked 2026-10-26): no published 2015-2019 `TOTAL_STUDENTS_TESTED` or `STUDENTS_WITH_LEXILE` is below 10; each row with an empty field is either empty in every metric or empty only in `STUDENTS_WITH_LEXILE`, `LEXILE_ON_OR_ABOVE_MIDPOINT` and `AVG_LEXILE_SCORE`, where `TOTAL_STUDENTS_TESTED` minus `NO_LEXILE_SCORE` is 0-9 (6 rows); and where the EOG by-grade achievement file (`georgia_milestones_end_of_grade_by_grade_level`, English Language Arts, All Students) gives an all-empty cell's tested count (389 cells, 2016-2018; it has none for the 2015 and 2019 cells) it is 1-9. Unlike 2021-2025, counts below 10 inside a published row (`NO_LEXILE_SCORE`, `LEXILE_ON_OR_ABOVE_MIDPOINT`, down to 0) were printed.

#### Categorical Columns

**`DETAIL_LEVEL`** (no new values in 2025)

| Value | 2025 rows | 2024 rows | 2015 rows |
|-------|----------:|----------:|----------:|
| School Level | 5,601 | 5,613 | 5,471 |
| District Level | 1,303 | 1,298 | 1,164 |
| State Level | 6 | 6 | 6 |

The 6 state-level rows each correspond to one grade (3-8).

**`ACDMC_LVL_CD`** (grade level; raw values are the zero-padded strings `03`-`08`; no new values in 2025)

| ACDMC_LVL_CD | 2025 rows | 2024 rows | 2015 rows |
|-------------:|----------:|----------:|----------:|
| 03 | 1,477 | 1,480 | 1,440 |
| 04 | 1,479 | 1,477 | 1,442 |
| 05 | 1,471 | 1,471 | 1,438 |
| 06 | 832 | 839 | 788 |
| 07 | 826 | 822 | 769 |
| 08 | 825 | 828 | 764 |

Grades 3-5 are typically elementary; grades 6-8 are middle school. Middle-school row counts are lower because fewer institutions serve those grades.

Other columns that appear "categorical" to the naive classifier (`SCHOOL_DSTRCT_CD`, `SCHOOL_DSTRCT_NM`, `INSTN_NUMBER`, `INSTN_NAME`) are really identifiers with the literal `"All"` (2015-2024) or `"ALL"` (2025) inserted for rollup rows — see the Suppression Markers / aggregation value table below.

**Entities in 2025:** 230 districts with district rows (3 new: `7830646`, `7830648`, `7830649`; 3 from 2024 absent: `7820121`, `7820212`, `7830310`) and 1,816 schools (23 new, 25 from 2024 absent). Every 2025 district code and `(district, school)` pair is present in the rebuilt education dimensions (checked 2026-10-25: 0 missing). Every 2025 school-level (district, grade) has a district-level row.

#### Suppression Markers

Two distinct kinds of non-numeric tokens appear in this dataset:

**(a) Small-cell suppression in measurement columns (2021-2025 only):**

| Column | Non-Numeric Values (2015-2019) | Non-Numeric Values (2021-2025) |
|--------|--------------------------------|--------------------------------|
| TOTAL_STUDENTS_TESTED | none (pure integer) | `TFS` |
| STUDENTS_WITH_LEXILE | none (pure integer) | `TFS` |
| LEXILE_ON_OR_ABOVE_MIDPOINT | none (pure integer) | `TFS` |
| NO_LEXILE_SCORE | none (pure integer) | `TFS` |
| AVG_LEXILE_SCORE | none (pure float) | `TFS` |

`TFS` = "too few students" — GOSA's small-cell suppression marker, introduced in 2021. Cast with `strict=False` to convert `TFS` to null.

**Suppression snapshot, 2021-2025** — rows where the column value is `TFS` (exact counts, 2026-10-25):

| Year | Rows | TOTAL_STUDENTS_TESTED | STUDENTS_WITH_LEXILE | LEXILE_ON_OR_ABOVE_MIDPOINT | NO_LEXILE_SCORE | AVG_LEXILE_SCORE |
|-----:|-----:|----------------------:|---------------------:|----------------------------:|----------------:|-----------------:|
| 2021 | 6,768 | 227 | 240 | 1,169 | 6,387 (94.4%) | 240 |
| 2022 | 6,846 | 111 | 112 | 484 | 6,766 (98.8%) | 112 |
| 2023 | 6,881 | 110 | 114 | 425 | 6,837 (99.4%) | 114 |
| 2024 | 6,917 | 107 | 109 | 463 | 6,870 (99.3%) | 109 |
| 2025 | 6,910 | 114 | 114 | 437 | 6,908 (99.97%) | 114 |

No state-level cell was ever `TFS` before 2025; in 2025, 4 of the 6 state `NO_LEXILE_SCORE` cells (grades 05-08) are `TFS`. `AVG_LEXILE_SCORE` is `TFS` exactly where `STUDENTS_WITH_LEXILE` is (every year). In 2025, `TOTAL_STUDENTS_TESTED` and `STUDENTS_WITH_LEXILE` are `TFS` on the same 114 rows (2021-2024: 1-13 rows differ). The smallest published count is 10 in every column and year (2025 `NO_LEXILE_SCORE`: 17), so `TFS` covers counts below 10. No new suppression marker appears in 2025.

Nearly all `NO_LEXILE_SCORE` values are suppressed from 2021 onward — this column contributes minimal signal in the suppression era.

**(b) Aggregation placeholders in identifier columns (all years):**

| Column | Aggregation Value | Where it appears |
|--------|-------------------|------------------|
| SCHOOL_DSTRCT_CD | `"All"` (2015-2024), `"ALL"` (2025) | `State Level` rows only |
| SCHOOL_DSTRCT_NM | `"All"` (2015-2024), `"ALL"` (2025) | `State Level` rows only |
| INSTN_NUMBER | `"All"` (2015-2024), `"ALL"` (2025) | `State Level` and `District Level` rows |
| INSTN_NAME | `"All"` (2015-2024), `"ALL"` (2025) | `State Level` and `District Level` rows |

These are not true suppression markers — they indicate "this row is a rollup at a higher level than this identifier". **New in 2025:** the placeholder changed case from `All` to `ALL` (all 6 state rows and all 1,303 district rows). No 2025 row mixes the two spellings.

## ETL Considerations

1. **Dtype inconsistency across years (critical).** Even though column *names* are identical across 2015-2025, the *dtypes* differ:
   - 2015-2019: `TOTAL_STUDENTS_TESTED`, `STUDENTS_WITH_LEXILE`, `LEXILE_ON_OR_ABOVE_MIDPOINT`, `NO_LEXILE_SCORE` are pure `Int64`; `AVG_LEXILE_SCORE` is pure `Float64`.
   - 2021-2025: All five measurement columns are `Utf8` (String) because of `TFS` suppression markers.
   - Always read CSVs with `infer_schema_length=0` (or explicit schema=string for these columns) and cast with `pl.col(...).cast(Float64, strict=False)` so `TFS` becomes null without raising. This handles both eras uniformly.

2. **Missing 2020.** The 2020 file is absent because Georgia waived EOG testing that year due to COVID-19 (federal waiver from U.S. Department of Education). Do not interpolate. Downstream validation should accept a gap.

3. **`NO_LEXILE_SCORE` is nearly fully suppressed in 2021+.** 99.3% of 2024 rows and 99.97% of 2025 rows (6,908 of 6,910, including 4 of the 6 state rows) are `TFS`, so the column contributes minimal signal post-2020. Consider whether to include it in gold at all or only preserve it for the earlier era.

4. **Aggregation rows use the literal string `"All"` (2015-2024) or `"ALL"` (2025), not null.** Rows where `DETAIL_LEVEL = "State Level"` have `SCHOOL_DSTRCT_CD = "All"`, `SCHOOL_DSTRCT_NM = "All"`, `INSTN_NUMBER = "All"`, `INSTN_NAME = "All"`. Rows where `DETAIL_LEVEL = "District Level"` have `INSTN_NUMBER = "All"` and `INSTN_NAME = "All"`. Per data-cleaning-standards, split the bronze rows by `DETAIL_LEVEL` into separate gold files (state / district / school) — the `"All"`/`"ALL"` placeholders should not leak into FK columns. Match the placeholder case-insensitively (see item 12).

5. **District code format is variable-length.** `SCHOOL_DSTRCT_CD` is 3-digit for traditional LEAs (e.g., `601`) and 7-digit for state charter schools (e.g., `7830643`). Store as string — never cast to integer — to preserve the full code and any leading zeros. The distinct-code count (231 in 2024 and 2025) also includes the `"All"`/`"ALL"` placeholder.

6. **School institution number is 4-digit zero-padded in every year (no exceptions).** `INSTN_NUMBER` is a 4-character zero-padded string (e.g., `0200`, `0391`) on every school-level row in all 10 files — verified 2026-06-11 for 2015-2024 and 2026-10-25 for 2025 (5,601 school rows, all 4 chars) via raw field-length counts (`awk -F',' '{print length($5)}'`: only 4-char codes and the 3-char `"All"` placeholder appear). An earlier claim of "one 3-digit code in 2024" was the `"All"` placeholder itself, not a real code. Read as string — CSV parsing may otherwise strip leading zeros.

7. **`SCHOOL_YEAR` uses the spring-year convention.** `SCHOOL_YEAR = 2024` means the 2023-2024 academic year (administered spring 2024). This matches other GaDOE / GOSA datasets.

8. **Grade level lives in `ACDMC_LVL_CD`, not a name column.** Values 3-8 correspond directly to grades 3-8. There is no grade-label string; the transform may simply rename this to `grade_level`.

9. **No demographic dimension.** Unlike most Georgia Milestones outputs, this dataset is grade-by-geography only. Do not include a `demographic` FK; all rows are implicitly "All Students". This simplifies the gold schema.

10. **Arithmetic identity is only approximate — and badly violated on some aggregate rows.** In theory `STUDENTS_WITH_LEXILE + NO_LEXILE_SCORE = TOTAL_STUDENTS_TESTED`, but every year has violations (verified 2026-06-11 across all 9 files; counts where all three values are non-null: 403 in 2015 down to 20 in 2023). Defining diff = `(WITH + NO) - TESTED`: most deviations are small (±15), but a 2015 state-level row overshoots by +326, and 2023/2024 state- and district-level rows fall SHORT by up to 15,807 (e.g., 2023 state grade 05: TESTED=142,160, WITH=126,259, NO=94). The shortfall is grade-specific, not suppression-wide (corrected 2026-09-05 — an earlier draft attributed it to `NO_LEXILE_SCORE` summing only unsuppressed cells, which is refuted): it appears in grade 05 in 2023-2024 and in grade 08 in 2018, 2019, 2021, 2023 and 2024 (not 2022; corrected 2026-10-25), and it is a `TOTAL_STUDENTS_TESTED` **surplus** over the ELA tested count in GOSA's own EOG achievement file, while `STUDENTS_WITH_LEXILE` tracks that ELA tested count within 1% in every year. State cells (TESTED / WITH / NO / ELA tested in the achievement file): 2023 grade 05 142,160 / 126,259 / 94 / 126,614 (TESTED +15,546); 2023 grade 08 148,592 / 133,196 / 555 / 133,668 (+14,924); 2024 grade 05 139,030 / 126,197 / 109 / 126,752 (+12,278); 2024 grade 08 142,381 / 129,724 / 496 / 130,485 (+11,896). Grade 08 in 2018/2019/2021 also over-counts (+5,147 / +6,093 / +13,759) but there the surplus is published as `NO_LEXILE_SCORE` (5,107 / 6,697 / 14,245), so the identity holds. Every other 2022–2024 state cell has TESTED within −651..−62 of the ELA tested count. Do not enforce as a validation rule in any form; treat as an FYI diagnostic. The pairwise subset inequalities `LEXILE_ON_OR_ABOVE_MIDPOINT <= STUDENTS_WITH_LEXILE` and `NO_LEXILE_SCORE <= TOTAL_STUDENTS_TESTED` hold with zero violations in every year 2015-2025 and are safe to enforce. `STUDENTS_WITH_LEXILE <= TOTAL_STUDENTS_TESTED` held with zero violations 2015-2024 but **fails in 18 cells of the 2025 file** (item 14), so it can no longer be enforced strictly. (2026-10-25: the ELA tested counts quoted above appear to come from the subject-level `georgia_milestones_end_of_grade` achievement file; the by-grade file `georgia_milestones_end_of_grade_by_grade_level` gives slightly different 2024 state ELA counts — grade 05 126,179, grade 08 129,686 — which does not change the conclusion.)

11. **No percentage columns in bronze.** If a gold metric like `pct_on_or_above_midpoint` is desired, compute it in the transform as `LEXILE_ON_OR_ABOVE_MIDPOINT / STUDENTS_WITH_LEXILE * 100` (or `/ TOTAL_STUDENTS_TESTED`). Verify the denominator choice against a GaDOE publication before deriving.

### New with the 2025 file (2024-25; analyzed 2026-10-25)

12. **Rollup placeholder is uppercase `ALL` in 2025.** All 6 state rows carry `ALL` in `SCHOOL_DSTRCT_CD` / `SCHOOL_DSTRCT_NM` / `INSTN_NUMBER` / `INSTN_NAME`, and all 1,303 district rows carry `ALL` in `INSTN_NUMBER` / `INSTN_NAME` (2015-2024 use title-case `All`). An exact-match test against `"All"` misses it: `"ALL".zfill(3)` stays `"ALL"` and `"ALL".zfill(4)` becomes `"0ALL"`, which the detail-level geography nulling would later clear, but the sentinel must become NULL *before* padding. Compare case-insensitively (e.g. `str.to_uppercase() == "ALL"`). `DETAIL_LEVEL` still carries the level explicitly, so detail-level detection is unaffected. The sibling `georgia_milestones_end_of_course_lexile` 2025 file uses `ALL` too.

13. **`TOTAL_STUDENTS_TESTED` is counted on a new basis in 2025.** It now equals `NUM_TESTED_CNT` for English Language Arts, All Students, in GOSA's EOG by-grade achievement file (`georgia_milestones_end_of_grade_by_grade_level` bronze, 2025) in **every** cell where both are published (6,796 of 6,796; the other 114 are `TFS`). In 2024 it matched in only 4,600 of 6,808 cells and ran above it elsewhere, by up to 12,851 at state grade 05. The grade 05/08 surplus described in item 10 is gone: state grade 05 is 139,030 in 2024 and 126,572 in 2025, grade 08 142,381 and 129,546. This is a break in the `TOTAL_STUDENTS_TESTED` series between 2024 and 2025 that reflects counting, not enrollment: `STUDENTS_WITH_LEXILE`, which tracked the ELA count in every year, moves only from 126,197 to 126,572 (grade 05) and 129,724 to 129,547 (grade 08). A year-over-year comparison of the tested count across 2024→2025 at grades 05/08 is not valid; document it on the gold column.

14. **`STUDENTS_WITH_LEXILE` exceeds `TOTAL_STUDENTS_TESTED` in 18 cells of 2025** (0 cells in 2015-2024):

    | Level | District | School | Grade | TESTED | WITH | Excess |
    |---|---|---|---|---:|---:|---:|
    | School | 611 | 0104 | 05 | 62 | 63 | 1 |
    | School | 644 | 2050 | 04 | 94 | 95 | 1 |
    | School | 667 | 0380 | 08 | 617 | 618 | 1 |
    | School | 685 | 0105 | 04 | 217 | 218 | 1 |
    | School | 689 | 0102 | 03 | 125 | 126 | 1 |
    | School | 711 | 0191 | 06 | 135 | 136 | 1 |
    | School | 736 | 0205 | 08 | 405 | 406 | 1 |
    | School | 764 | 0292 | 04 | 442 | 443 | 1 |
    | District | 611 | — | 05 | 1,625 | 1,626 | 1 |
    | District | 644 | — | 04 | 6,608 | 6,609 | 1 |
    | District | 667 | — | 08 | 14,211 | 14,212 | 1 |
    | District | 685 | — | 04 | 217 | 218 | 1 |
    | District | 689 | — | 03 | 780 | 781 | 1 |
    | District | 711 | — | 06 | 274 | 275 | 1 |
    | District | 736 | — | 08 | 422 | 423 | 1 |
    | District | 764 | — | 04 | 442 | 443 | 1 |
    | State | — | — | 04 | 124,338 | 124,341 | 3 |
    | State | — | — | 08 | 129,546 | 129,547 | 1 |

    Each of the 8 district rows contains exactly one of the 8 school rows (same district and grade) and carries the same +1. The state excesses do not add up from them (grade 04 has three +1 schools and is +3, but grade 08 has two and is +1, and grade 05 has one and is 0), so the state rows are not a plain sum of the listed cells. In every one of these cells `TOTAL_STUDENTS_TESTED` equals the achievement file's ELA tested count, so the extra student is in `STUDENTS_WITH_LEXILE` — most likely a student who has a Lexile measure but is not counted as an ELA test-taker (for example an invalidated or non-participating score). By the column definitions ("tested students who received a Lexile") this is impossible; as a count produced by two different counting rules it is conceivable. The excess is at most 3 students. Options for the transform: (a) preserve both values and relax the `num_with_lexile <= num_tested` check for these cells (e.g. a small absolute tolerance), documenting the excess; (b) NULL one of the two values under §4b. NULLing `STUDENTS_WITH_LEXILE` would break the co-null rule with `AVG_LEXILE_SCORE` and drop the key metric's denominator; NULLing `TOTAL_STUDENTS_TESTED` would drop the one count that now matches the achievement file exactly. Recommendation: (a). This is a judgment call to surface for review.

15. **`NO_LEXILE_SCORE` in 2025 is published in only 2 cells** (state grades 03 = 22 and 04 = 17); everything else, including state grades 05-08, is `TFS` — the first `TFS` at state level in any year. 2024 state values were 109-496. With TESTED ≈ WITH almost everywhere in 2025, very few tested students lack a Lexile, which fits the near-total suppression. Both published cells fail the sum identity (grade 03: 127,193 + 22 = 127,215 vs TESTED 127,195; grade 04: 124,341 + 17 = 124,358 vs 124,338), so the identity stays unenforceable. `NO_LEXILE_SCORE <= TOTAL_STUDENTS_TESTED` still holds.

16. **Checks that pass unchanged in 2025:** one `SCHOOL_YEAR` (= filename year); no duplicate (detail level, district, school, grade) keys; no new `DETAIL_LEVEL` or grade values; `AVG_LEXILE_SCORE` is `TFS` exactly where `STUDENTS_WITH_LEXILE` is; `LEXILE_ON_OR_ABOVE_MIDPOINT <= STUDENTS_WITH_LEXILE` (0 violations); no negative or fractional counts; `AVG_LEXILE_SCORE` 364.6-1432.3 (inside the contract's 0-2000); district codes 3 or 7 digits; school codes 4 digits; all codes present in the rebuilt dimensions; CRLF line endings and no BOM, as in 2024.

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| SCHOOL_YEAR | fact_key | year | Integer (spring-year). Partition column for gold parquet. |
| DETAIL_LEVEL | not_in_gold | — | Used only to split bronze rows into state/district/school gold files. Discarded after the split. |
| SCHOOL_DSTRCT_CD | fact_key | district_code | FK to districts dimension. Keep as string; the `"All"`/`"ALL"` placeholder becomes NULL (handled via the DETAIL_LEVEL split). |
| SCHOOL_DSTRCT_NM | dimension_attribute | — | `district_name` in districts dimension; not in fact table. |
| INSTN_NUMBER | fact_key | school_code | FK to schools dimension. 4-digit zero-padded string. Only present in school-level gold file. |
| INSTN_NAME | dimension_attribute | — | `school_name` in schools dimension; not in fact table. |
| ACDMC_LVL_CD | fact_categorical | grade_level | Zero-padded string `03`-`08` (keep as string). Represents the grade the assessment was administered to. |
| TOTAL_STUDENTS_TESTED | fact_metric | num_tested | Integer count. Cast with `strict=False` to handle `TFS`. Counting basis changes in 2025 (item 13). |
| STUDENTS_WITH_LEXILE | fact_metric | num_with_lexile | Integer count. Cast with `strict=False`. Denominator of the average. Exceeds TESTED in 18 cells of 2025 (item 14). |
| LEXILE_ON_OR_ABOVE_MIDPOINT | fact_metric | num_at_or_above_lexile_midpoint | Integer count. Cast with `strict=False`. |
| NO_LEXILE_SCORE | fact_metric | num_without_lexile | Integer count. Cast with `strict=False`. Nearly fully suppressed 2021+; retain for pre-2020 comparability. |
| AVG_LEXILE_SCORE | fact_metric | avg_lexile_score | Float. Cast with `strict=False`. Typical range ~400-1400L (observed 300.0-1435.0 across 2015-2025; 2025: 364.6-1432.3). Key metric. |

**Notes on gold structure:**
- No `demographic` column — all rows are implicitly "All Students" (no subgroup breakouts in bronze).
- Geography identifiers: `district_code` (and `school_code` for school-level files) are the only FKs; no FIPS/GEOID in bronze, so county linkage happens via the districts dimension.
- Optional derived percentage metrics (e.g., `pct_on_or_above_midpoint`) can be computed in the transform; document the denominator.

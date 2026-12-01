# state_charter_academic_comparison — Bronze Data Structure

## Overview

- Topic: state_charter_academic_comparison
- Source: scsc (State Charter Schools Commission of Georgia, Comprehensive Performance
  Framework academic results, via the Georgia Data Analytics Center)
- Files: 1 file (`scsc_academic_data.csv`, 1,920 rows) spanning school years 2020-21 to
  2024-25
- Unreadable files: none
- Year representation: column `school_year`, string `"YYYY-YYYY"` (e.g. `"2024-2025"`);
  gold `year` = the ending year (2025)
- Filename-to-data year offset: no year in the filename (one multi-year file)
- Detail levels: one row per state charter school (identified by its single-school charter
  district code `system_id`) × grade band × measure. No state or aggregate rows.
- Percentage scale: every score except Value-Add is on the 0–100 CCRPI point scale
  (`score_type = "percentage"`); Value-Add is a signed decimal effect size
  (`score_type = "decimal"`, about −0.5 to +0.3). Both stay on their natural scale
  (scores are exempt from the 0–1 rule).
- Checksums generated: 2026-10-27

## Source Provenance

From `_provenance.md` (written by `src/etl/education/scsc/download.py`):

- **Source URL**: https://data.insights.georgia.gov/doe/scsc/scsc_data.zip, the "Data
  Download" of GDAC's SCSC Accountability Dashboard
  (https://prod.insights.georgia.gov/views/StateCharterSchoolsCommission/DB-AllSchools,
  linked from https://gdac.georgia.gov/education and from the SCSC CPF page,
  https://scsc.georgia.gov/state-charter-school-accountability-renewal/scsc-comprehensive-performance-framework).
  This file is the zip member `scsc_data/scsc_academic_data.csv`, extracted unchanged.
- **Zip**: `Last-Modified: Thu, 17 Sep 2026 15:58:40 GMT`, 153,519 bytes, SHA-256
  `494d5bad869c4622a1717d3f26848d4d9c49c8c14aaf245085b73d9ae805a6e4`. A copy is kept at
  `../_reference/scsc_data.zip`.
- **Retrieved**: 2026-10-27T15:40:54Z (UTC)
- **Method**: scripted fetch (`uv run python -m src.etl.education.scsc.download`)
- **Other zip members**: `scsc_financial_data.csv` and `scsc_school_summary_data.csv` feed
  the sibling topics `education/scsc/state_charter_financial_performance` and
  `education/scsc/state_charter_accountability_designations`.
  `scsc_operations_data.csv` (a later topic) and `scsc_enrollment_data.csv` (duplicates
  enrollment topics already served) exist in the zip and were **left out**: no topic
  ingests them yet.
- **Reference documents** (in `../_reference/`, cited below by file and PDF page): the CPF
  framework that governed each school year (`scsc_cpf_framework_<year>.pdf`, 2019-20 to
  2025-26), the all-schools CPF report for each year (`scsc_cpf_report_all_schools_<year>.pdf`,
  2019-20 to 2024-25), and the 2024-25 accountability presentation
  (`scsc_accountability_presentation_2024-25.pdf`). All were found on the CPF page; none is
  missing.

## File Checksums

Generated: 2026-10-27

| File | SHA-256 |
|------|---------|
| scsc_academic_data.csv | f3a6c09e756a95d2f131c6ae399207488df553b63aec67d0451a3c5b9a52e152 |

## Summary

SCSC answers one question for each state charter school: does it outperform the schools
its students would otherwise attend? Each row compares the charter's score on one academic
measure in one grade band (elementary, middle, high, or the enrollment-weighted whole
school) with two **comparison zone** scores: the *school comparison score* (the CCRPI
scores of the local schools the charter's students are zoned to attend, weighted by the
share of the charter's students zoned to each) and the *district comparison score* (the
same weighting at district level). Student zoning comes from the student-level address in
GaDOE's Student Record; SCSC computes both comparison scores and they cannot be rebuilt
from public data (`scsc_cpf_framework_2024-25.pdf` p.5; `scsc_cpf_framework_2023-24.pdf`
p.6). The measures are CCRPI Content Mastery, CCRPI Progress, the CCRPI Grade Band Score
(SCSC's combination of the CCRPI components with the 2019 CCRPI Calculation Guide weights),
and Value-Add (a statistical effect size, dropped here; see below).

## Measure-Family Assessment

- **Families found**: 1 after dropping Value-Add (Value-Add is its own family)
- **Verdict**: SINGLE TOPIC (the 0–100 score comparison); Value-Add rows are filtered and
  deferred to a later topic

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | One SCSC academic comparison: a charter's CCRPI-scale score on a measure and grade band against its comparison zones | `charter_score`, `school_comparison_score`, `district_comparison_score`, `margin_over_school_comparison`, `margin_over_district_comparison` | `margin_over_school_comparison` | this topic |
| 2 | Value-Added Model impact score (a statistical effect size, `score_type = "decimal"`, signed, about −0.5 to +0.3) | (the Value-Add rows' three score columns) | — | deferred: a later topic (not built in this run) |

Membership (§2a): the margin is the key metric; `charter_score` and
`school_comparison_score` are its two terms and `district_comparison_score` and its margin
are the same comparison against the second zone SCSC publishes (criterion 4, same-event
variants). All five are on one 0–100 point scale for one comparison event. Value-Add is a
different unit and a different statistic (an effect size from a predictive model, not a
CCRPI score), so the 435 Value-Add rows are **filtered** in this topic and recorded on the
manifest with that reason.

## Eras

One column era: the file has the same 10 columns for every year. The **measures** change
by year (they are rows, keyed by `measure_name`), so the table below is the measure era
map. Counts are rows.

| School year (gold `year`) | Measures (`measure_name`) | `grade` values | District comparison | Value precision |
|---|---|---|---|---|
| 2020-21 (2021) | Content Mastery Adjusted 70, Content Mastery Non-Adjusted 70, GaDOE Achievement 70 | E, M, H | none (all `nan`) | full floats |
| 2021-22 (2022) | Content Mastery 113, Progress 76, Value-Add 76 | E, M, H; Whole School Score (Content Mastery only) | partly filled (115 of 189 non-Value-Add rows `nan`; none for Progress) | full floats |
| 2022-23 (2023) | Content Mastery, Grade Band Score, Progress, Value-Add (122 each) | E, M, H, Whole School Score | filled | full floats |
| 2023-24 (2024) | Content Mastery, Grade Band Score, Progress, Value-Add (145 each) | E, M, H, Whole School Score | filled | whole numbers |
| 2024-25 (2025) | Content Mastery 95, Grade Band Score 95, Progress 95, Value-Add 92 | E, M, H | filled | whole numbers written as `93.00` |

Schools per year: 35, 37, 41, 49, 48. 2019-20 has **no rows**: Georgia Milestones were not
given that year (COVID), so SCSC had no academic data (CPF page, "Notes About Files
2019-2020"; `scsc_cpf_report_all_schools_2022-23.pdf` p.27 note).

Why the measures change:

- **2020-21** (`scsc_cpf_framework_2020-21.pdf` pp.4–6): CCRPI was waived, so SCSC used
  stopgap measures built from Georgia Milestones files: SCSC-calculated Content Mastery
  adjusted for participation (`Content Mastery Adjusted`), the same not adjusted for
  participation (`Content Mastery Non-Adjusted`; USED dropped the 95% participation rule),
  and GaDOE Achievement scores for Full Academic Year students (`GaDOE Achievement`). The
  only comparison was the School Comparison Score.
- **2021-22** (`scsc_cpf_framework_2021-22.pdf` p.4 and the CPF page notes): GaDOE reported
  CCRPI Content Mastery but no Progress, so **"Progress" in 2021-22 is SCSC's own Student
  Growth Percentile replication of CCRPI Progress** (calculated by Georgia Southern
  University), not GaDOE's published CCRPI Progress. Whole School Score rows exist for
  Content Mastery only.
- **2022-23 and 2023-24**: CCRPI Content Mastery, CCRPI Progress, CCRPI Grade Band Score,
  each by grade band and as a Whole School Score. 2023-24 adds "All scores are calculated
  to the nearest whole number" (`scsc_cpf_framework_2023-24.pdf` p.6).
- **2024-25**: the Whole School Score was removed (`scsc_accountability_presentation_2024-25.pdf`
  p.6).

### Era 1: 2020-21 to 2024-25 (all years)

| Column | Description |
|--------|-------------|
| school_name | School name as SCSC spells it that year (varies across years for one `system_id`, e.g. "Ivy Preparatory Academy" / "Ivy Preparatory Academy, Inc"; one value has a trailing space) |
| system_id | GOSA district code of the single-school charter district, 7 digits, quoted (`"7830623"`) |
| school_year | `"YYYY-YYYY"` school year |
| grade | Grade band: `E`, `M`, `H`, or `Whole School Score` |
| determination | SCSC's per-row letter code: `EX`, `Y`, `S`, `N`, `TFS`, `NA`, `nan` (see ETL Considerations: **not in gold**) |
| measure_name | Academic measure (see the measure era table) |
| score_type | `percentage` (0–100 points) or `decimal` (Value-Add only) |
| school_score | The charter's own score on the measure (string: numbers plus `TFS`, `NA`, `nan`) |
| school_comparison_score | School comparison zone score (string: numbers plus `nan`) |
| district_comparison_score | District comparison zone score (string: numbers plus `nan`) |

#### Sample Data

```
shape: (5, 10)
│ school_name                                 ┆ system_id ┆ school_year ┆ grade              ┆ determination ┆ measure_name     ┆ score_type ┆ school_score      ┆ school_comparison_score ┆ district_comparison_score │
│ Atlanta Heights Charter School              ┆ 7830410   ┆ 2022-2023   ┆ Whole School Score ┆ Y             ┆ Progress         ┆ percentage ┆ 87.00544554455449 ┆ 82.57920792079207       ┆ 87.07574257425746         │
│ Cherokee Charter Academy                    ┆ 7820212   ┆ 2022-2023   ┆ E                  ┆ N             ┆ Progress         ┆ percentage ┆ 82.6              ┆ 86.9584867075665        ┆ 87.71595092024542         │
│ Pataula Charter Academy                     ┆ 7830210   ┆ 2021-2022   ┆ M                  ┆ Y             ┆ Content Mastery  ┆ percentage ┆ 49.7              ┆ 31.4                    ┆ 31.5                      │
│ Georgia Connections Academy                 ┆ 7820412   ┆ 2022-2023   ┆ E                  ┆ N             ┆ Progress         ┆ percentage ┆ 64.9              ┆ 81.6068105256239        ┆ 84.9279975654291          │
│ Utopian Academy for the Arts Charter School ┆ 7820121   ┆ 2022-2023   ┆ M                  ┆ N             ┆ Grade Band Score ┆ percentage ┆ 57.22             ┆ 65.42393540669859       ┆ 68.39461722488038         │
```

#### Statistics

All score columns are strings (they carry `TFS`/`NA`/`nan`), so `describe()` has no numeric
statistics for them. Parsed as numbers, non-Value-Add rows only:

| Year | `school_score` min–max | `school_comparison_score` min–max | `district_comparison_score` min–max |
|---|---|---|---|
| 2021 | 4.64–97.73 | 1.76–67.97 | (none) |
| 2022 | 13.83–100.0 | 24.5–93.5 | 25.1–76.7 |
| 2023 | 16.51–100.0 | 28.75–93.14 | 33.55–94.58 |
| 2024 | 17.0–100.0 | 30.0–97.0 | 34.0–98.0 |
| 2025 | 28.0–100.0 | 31.0–92.0 | 37.0–94.0 |

Every parsed score of the 0–100 measures lies in [0, 100], so no range mask is needed. The
whole-school rows get a different §4b mask (item 14).
`system_id` (inferred Int64 by default; read it as a string): min 7820110, max 7830649.

#### Null Counts

No empty cells: every missing value is written as a literal string (`nan`, `TFS`, `NA`).
Polars null count is 0 for every column.

#### Categorical Columns

| Column | Distinct Values (row counts) |
|--------|----------------|
| school_year | 2020-2021: 210, 2021-2022: 265, 2022-2023: 488, 2023-2024: 580, 2024-2025: 377 |
| grade | E: 675, M: 606, H: 242, Whole School Score: 397 |
| measure_name | Content Mastery: 475, Progress: 438, Grade Band Score: 362, Value-Add: 435, Content Mastery Adjusted: 70, Content Mastery Non-Adjusted: 70, GaDOE Achievement: 70 |
| score_type | percentage: 1485, decimal: 435 |
| determination | Y: 767, N: 733, EX: 202, S: 94, nan: 118, TFS: 3, NA: 3 |
| school_name | 58 spellings of 51 schools |

#### Suppression Markers

| Column | Non-Numeric Values |
|--------|-------------------|
| school_score | `TFS`: 50 (43 in 2020-21, 4 in 2022-23, 3 in 2024-25), `NA`: 3 (2024-25), `nan`: 71 |
| school_comparison_score | `nan`: 118 |
| district_comparison_score | `nan`: 469 |

`TFS` is "too few students" (`scsc_cpf_report_all_schools_2020-21.pdf` p.36: "The school
had too few students to generate a score"). `NA` is "not available"
(`scsc_cpf_report_all_schools_2022-23.pdf` p.100: "All relevant data components ... are
not available (NA)"). `nan` is an empty cell written by the publisher's export.

**Non-Value-Add rows only** (what gold keeps), missing values by year:

| Year | rows | `school_score` nan / TFS / NA | `school_comparison_score` nan | `district_comparison_score` nan |
|---|---|---|---|---|
| 2021 | 210 | 0 / 43 / 0 | 43 | 210 |
| 2022 | 189 | 5 / 0 / 0 | 5 | 115 |
| 2023 | 366 | 25 / 4 / 0 | 29 | 29 |
| 2024 | 435 | 14 / 0 / 0 | 14 | 14 |
| 2025 | 285 | 0 / 3 / 3 | 0 | 0 |

## Detail Levels

One level: the state charter school, keyed by `system_id`, the GOSA district code of its
single-school charter district (7 digits: `782xxxx` state charter, `783xxxx` commission
charter). All 51 ids are in the local districts dimension
(`data/gold/education/_dimensions/districts.parquet`): 40 `commission_charter`,
11 `state_charter`, each with exactly one school in the schools dimension. There are no
state, district-aggregate or sentinel rows.

Gold publishes **district-level rows only**: `district_code` = `system_id` (`zfill(3)` is
a no-op on 7-digit codes) and `school_code` NULL (the education rule: a district-only
topic still carries the column). The school's own row is not repeated at school level.

## Year Representation

`school_year` `"2024-2025"` → gold `year` 2025 (ending calendar year). Years 2021–2025.
2020 (school year 2019-20) has no rows (testing cancelled).

## ETL Considerations

1. **Read all-string.** `read_bronze_file(..., infer_schema_length=0)`; cast explicitly.
   Default inference reads `system_id` as Int64.
2. **Missing values are strings.** Map `nan`, `TFS`, `NA` and empty to NULL **before**
   casting the three score columns to Float64. A plain `cast(pl.Float64, strict=False)`
   turns the string `nan` into a floating-point **NaN, not NULL**, which would leak NaN
   into gold. TFS (too few students) and NA (not available) are both
   suppressed/unavailable values: NULL, row kept.
3. **Drop the Value-Add rows** (435: 76 in 2021-22, 122 in 2022-23, 145 in 2023-24, 92 in
   2024-25). Filter on `measure_name == "Value-Add"` (equivalently `score_type ==
   "decimal"`; assert the two agree) and record them with
   `manifest.record_filtered(year, n, "value_add_rows_deferred_to_own_topic")` per year.
   Reason: a different unit and statistic (an effect size), deferred to its own topic.
   Rows kept: **1,485** (2021: 210, 2022: 189, 2023: 366, 2024: 435, 2025: 285).
4. **Keep rows whose scores are all NULL.** Some school-years have no scores at all
   (DeKalb Brilliance Academy 2022-23, Sankofa Montessori 2023-24: academic "Not Available"
   in the CPF reports; Amana Academy West Atlanta 2022-23 whole-school Grade Band Score and
   Progress). Keep them: the row says the school served that band and SCSC had no score.
5. **`grade` → `grade_cluster`** (CCRPI vocabulary, data-cleaning-standards §16):
   `E` → `elementary`, `M` → `middle`, `H` → `high`, `Whole School Score` → `all`.
   **`Whole School Score` is confirmed as the whole-school composite:** "the Whole School
   Score is 60% of the school's elementary school score plus 40% of the school's middle
   school score ... compared to the same weighting of the District Comparison Zone Score
   and the School Comparison Zone Score" (`scsc_cpf_framework_2023-24.pdf` p.6; the
   2021-22 framework p.4 calls it the "grade band enrollment-weighted whole school score";
   the 2020-21 framework p.6 the "Grade Band Enrollment Weighted Overall Score"). It is a
   weighted average of the band rows, **not a sum**. It exists for 2021-22 (Content
   Mastery only) through 2023-24 and was removed for 2024-25
   (`scsc_accountability_presentation_2024-25.pdf` p.6). It is not reconstructable from
   the band rows (the enrollment weights are not published). In 2023-24 SCSC capped the
   whole-school measures at a Meets designation (`scsc_cpf_framework_2023-24.pdf` p.5,
   "i.e. MEETS"); that affects SCSC's designation, not the scores.
6. **`measure_name` → `measure`** (snake_case): Content Mastery → `content_mastery`,
   Progress → `progress`, Grade Band Score → `grade_band_score`, Content Mastery Adjusted →
   `content_mastery_adjusted`, Content Mastery Non-Adjusted →
   `content_mastery_non_adjusted`, GaDOE Achievement → `gadoe_achievement`. Record both
   recodes with `record_categorical`. The values are era-bound (see Eras); the contract's
   `value_coverage` will show it. Neither `measure` nor (in 2021 and 2025) `grade_cluster`
   has a usable total, which is correct: measures are different scales of achievement and
   never combine.
7. **Metrics** (all `unit: score`, Float64):
   - `charter_score` = `school_score` (the charter's own score), `value_min` 0,
     `value_max` 100.
   - `school_comparison_score`, 0–100.
   - `district_comparison_score`, 0–100.
   - **Key metric:** `margin_over_school_comparison` = `charter_score −
     school_comparison_score`, `value_min` −100, `value_max` 100 (the emitter allows a
     negative `value_min` on `score`, and the Data Explorer then draws a −100 to 100 axis).
     NULL when either term is NULL. The school comparison is the one SCSC published for
     every year and grade band (framework 2024-25 p.5; the only comparison in 2020-21,
     and the district comparison covers only part of 2021-22). It is not SCSC's
     "primary" comparison: in 2021-22 to 2023-24 SCSC credited a charter for beating
     either comparison (`scsc_cpf_framework_2021-22.pdf` p.4, `…2022-23.pdf` p.6).
   - `margin_over_district_comparison` = `charter_score − district_comparison_score`,
     same unit and bounds, NULL when either term is NULL.
   - Do not round. Publish the values as given (full floats through 2022-23, whole numbers
     from 2023-24).
   - No `metric_component`: the key metric is a difference of scores, not a rate or an
     average over a published N.
8. **Additivity.** Scores and margins never sum (across measures, grade bands, schools or
   years). Nothing is additive. The whole-school (`all`) row is an enrollment-weighted
   average of the band rows, not their sum. Make sure no `example_queries` entry sums a
   score; an average across schools is unweighted and should say so if one appears.
9. **District comparison caveats.** In 2021-22 to 2023-24 SCSC credited a charter for
   outperforming either the school or the district comparison, in every grade band
   (`scsc_cpf_framework_2021-22.pdf` p.4; `…2022-23.pdf` p.6; the 2023-24 framework p.6
   puts no grade-band limit on the district comparison). The limit to middle and high
   first appears in the 2024-25 framework (p.5: "District Comparison scores are only used
   in the middle and high school grade bands"; the 2024-25 presentation p.6 lists
   "Removal of the District-Weighted Comparison Score for the elementary grade band"), yet
   the file still carries 2024-25 elementary district comparison scores. **Publish them as
   given** and say they were not used in 2024-25. 2020-21 has none at all; 2021-22 has
   them for part of Content Mastery only. (Corrected 2026-10-27 after the Claude data
   review, which found this doc had dated the limit to 2023-24.)
10. **`determination` is NOT published in gold.** SCSC's per-row letter codes could not be
    confirmed as a consistent per-row designation across years (see "Determination code
    evidence" below). The school-level designation is published in the sibling topic
    `state_charter_accountability_designations`; the margins carry the comparison itself.
11. **Cross-check with our CCRPI topics** (informational, for the contract prose and the
    reviews): the charter's Content Mastery matches `ccrpi_scoring_by_component.content_mastery`
    for the same district code, year and grade cluster within 0.5 points on 337 of 339
    comparable rows (2022–2025; an earlier draft of this doc said 360 of 362, a
    miscount); e.g. Academy for Classical Education (7830623) 2024-25
    elementary Content Mastery is 93 here and 93.4 in `ccrpi_scoring_by_component`. The two
    exceptions are International Charter School of Atlanta (7820614) 2021-22 elementary
    (84.7 here vs 89.7) and middle (78.7 vs 94.2): SCSC's figure, published as given.
    Progress matches within 0.5 on 256 of 256 comparable rows for 2023–2025; 2021-22
    Progress has no CCRPI counterpart (SCSC's own SGP measure).
12. **No duplicates.** `(system_id, school_year, grade, measure_name)` is unique in bronze
    (0 duplicate keys), so no dedup tie-break is needed beyond the collision guard.
13. **`school_name` varies by year** for one `system_id` (58 spellings of 51 schools). It
    is a dimension attribute: not in gold.
14. **Whole-school rows: two source quirks, masked** (found by the Claude data review,
    2026-10-27; masking recommended in the review and chosen by Shane, 2026-10-27):
    - When a band has no charter score (TFS or `nan`), SCSC's whole-school **charter**
      score counts that band's enrollment share as 0, while the whole-school comparison
      scores still include that band's zone. 15 rows (2022: 2, 2023: 11, 2024: 2): the
      `all` rows of a measure with a band whose charter score is NULL. Reproduced to 16
      digits (Atlanta Unbound Academy 7830632, 2023: whole ÷ middle = 0.37354 on all three
      measures). Example: Atlanta Unbound 2024 progress, whole 27 vs 82 (margin −55)
      while its only scored band, middle, is 79 vs 80. SCSC's 2023-24 report used these
      values in its schoolwide designations.
    - Georgia Fugees Academy (7830634) 2022 whole-school Content Mastery (charter 40.14,
      school comparison 47.74) lies outside its band range (charter 16.7–22.1, comparison
      39.2–42.6), consistent with a one-column shift.
    **Decision: §4b mask, 17 cells, before the margins are computed** (so the margins go
    NULL by propagation; recorded with `record_masked` per column, reason and year, and
    cell by cell with the published value in the manifest note
    `whole_school_masked_cells`):
    - Rule 1, `whole_school_counts_missing_band_as_zero`: on an `all` row, NULL
      `charter_score` when a band row of the same (year, district_code, measure) has a
      NULL charter score. 15 cells (2022: 2, 2023: 11, 2024: 2). The comparison scores on
      those rows are kept: they are valid weighted zone scores.
    - Rule 2, `whole_school_outside_band_range`: for each score column, NULL an `all`
      value that lies outside its bands' [min, max] when every band has a value
      (tolerance 1e-6 through 2023, 1.0 from 2024, when SCSC rounds to whole numbers;
      Yi Hwang Academy 2024's 76 against its band's 77 passes). 2 cells: Georgia Fugees
      2022 content mastery `charter_score` and `school_comparison_score`.
    Why mask rather than keep: a whole-school margin of −55 for a school whose only
    scored band is at −1 misstates the school (that row was the key metric's lowest
    2024 value). SCSC's own schoolwide designations used the published values; the
    designations topic carries those designations unchanged. Quality checks: no `all`
    row has a charter score beside a band without one, and every whole-school value lies
    within its band range.
15. **Other review notes (not changed in gold):** International Charter School of
    Atlanta (7820614) 2021-22 is the odd block in SCSC's file (content mastery differs
    from GaDOE's CCRPI; its Value-Add charter scores are the integers 62 and 81, worth
    flagging when the Value-Add topic is built). Some 2020-21 SCSC-calculated content
    mastery comparison scores run far below the same zone's GaDOE Achievement comparison
    (Furlow Charter School elementary 1.76 vs 22.28), inflating those 2021 margins.

### Determination code evidence

The prompt's planned mapping was `EX` → exceeds, `Y` → meets, `S` → approaches, `N` → does
not meet. The codes are not defined in the framework text. Evidence gathered 2026-10-27:

- **The letters' meaning.** The 2021-22 and 2022-23 reports print the legend "Outperforms
  → Meets; Performs the 'Same As' (not less than 3%) → Approaches; Performs Below → Does
  Not Meet" (`scsc_cpf_report_all_schools_2022-23.pdf` p.30;
  `scsc_cpf_report_all_schools_2021-22.pdf` p.27), which reads as Y(es) / S(ame as) /
  N(o).
- **2023-24 confirms the mapping per grade band.** The 2023-24 report prints a designation
  for every measure × grade band of every school. Matched to bronze for all 49 schools
  (384 rows): `EX` = Exceeds 78, `Y` = Meets 83, `S` = Approaches 19, `N` = DNM 186,
  `nan` = NA 13; 5 `EX` rows are "Meets" in the report, each at a margin of exactly 10–11
  rounded points (a rounding boundary). Examples: Academy for Classical Education
  (7830623) p.33 (CM E/M/H Exceeds = `EX`; Progress E DNM = `N`; Progress H Meets = `Y`);
  every code is covered across the 49 schools.
- **2024-25 does not.** The 2024-25 report (per grade band, 48 schools, 380 rows; e.g.
  Academy for Classical Education p.26) gives Approaches for **28 rows that bronze codes
  `N`**: the download has no `S` in 2024-25 and folds "no more than 2 points below" into
  `N` (e.g. Coweta Charter Academy Progress M: 79 vs 82 school / 81 district → report
  Approaches, bronze `N`; Pataula Charter Academy Grade Band Score E: 74 vs 75 / 75 →
  Approaches, `N`). Two `Y` rows are Exceeds in the report (Genesis Innovation Academy for
  Boys Progress E, 96 vs 82; Furlow Charter School Progress M, 87 vs 77).
- **2020-21 is not a determination.** Every scored 2020-21 row is `Y` (167 rows) and every
  TFS row `nan`, including the rows of the two schools whose academic designation was Does
  Not Meet (e.g. Cirrus Charter Academy elementary GaDOE Achievement 7.0 vs 18.7 → `Y`).
- **2021-22 and 2022-23 cannot be checked per row.** Those reports give one designation
  per measure, not per grade band, and the per-row margins of `S` and `N` overlap in
  2021-22 (`S` from −10.2 to −0.1, `N` from −58.8 to −1.2 on the better comparison).
- Determinations follow the **better** of the school and district comparisons, not the
  school comparison alone (2023-24: `Y` rows have a best margin of 1 to 9 while their
  school-comparison margin runs from −2 to 9).

Verdict: the mapping holds for 2023-24 only; in 2024-25 `N` means "approaches or does not
meet", in 2020-21 `Y` means "scored", and 2021-22/2022-23 cannot be verified per row. Per
the run's instruction ("If you cannot confirm it, leave the column out of gold and report
why"), **`determination` is not in gold**. Shane accepted the recommendation to keep it out
(2026-10-27). The alternative was to publish 2023-24 on with an era-specific value for
2024-25 `N`; SCSC's school-level designations are in the designations topic. Each code is
recorded here in case that is revisited.

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| system_id | fact_key | district_code | FK to the districts dimension; 7-digit single-school charter district code, string |
| — | fact_key | school_code | Always NULL (district-only topic; education key shape) |
| school_year | fact_key | year | Int32 ending year |
| grade | fact_categorical | grade_cluster | `elementary`/`middle`/`high`/`all` (Whole School Score) |
| measure_name | fact_categorical | measure | snake_case; Value-Add rows filtered |
| school_score | fact_metric | charter_score | Float64, `unit: score`, 0–100; `nan`/`TFS`/`NA` → NULL |
| school_comparison_score | fact_metric | school_comparison_score | Float64, `unit: score`, 0–100; `nan` → NULL |
| district_comparison_score | fact_metric | district_comparison_score | Float64, `unit: score`, 0–100; `nan` → NULL |
| (derived) | fact_metric | margin_over_school_comparison | **key metric**; `charter_score − school_comparison_score`, `unit: score`, −100..100 |
| (derived) | fact_metric | margin_over_district_comparison | `charter_score − district_comparison_score`, `unit: score`, −100..100 |
| determination | not_in_gold | — | Codes not confirmable as a per-row designation across years (see evidence above) |
| score_type | not_in_gold | — | Constant `percentage` on kept rows; `decimal` only on the filtered Value-Add rows |
| school_name | dimension_attribute | — | Name lives in the districts/schools dimensions |

### Gold table summary

- Grain: `year`, `district_code`, `school_code`, `grade_cluster`, `measure`
- Rows: 1,485 (2021: 210, 2022: 189, 2023: 366, 2024: 435, 2025: 285); 51 schools
- Key metric: `margin_over_school_comparison`

### Contract prose to carry

- The charter's own score is its CCRPI score as SCSC reports it; it matches our CCRPI
  topics after rounding (item 11).
- The comparison scores are SCSC's own, weighted by where the charter's students are zoned
  (from GaDOE Student Record addresses); they cannot be rebuilt from public data.
- 2019-20 has no academic data (testing cancelled). 2020-21 used three stopgap measures
  and only a school comparison. 2021-22 "progress" is SCSC's own SGP replication of CCRPI
  Progress. The whole-school (`all`) rows exist 2021-22 to 2023-24 only. Values are whole
  numbers from 2023-24 on.
- In 2021-22 to 2023-24 SCSC credited beating either comparison; from 2024-25 the
  district comparison applies only to middle and high, so the file's 2024-25 elementary
  district comparison scores were not used.
- Whole-school rows: the two quirks in item 14 and the 17 cells masked for them.
- NULL: `TFS` (too few students), `NA` (not available) and empty (`nan`) cells.

### Quality checks to author (§15b)

1. `school_code_always_null`.
2. `margin_over_school_comparison` equals `charter_score − school_comparison_score`
   (tolerance 1e-9) wherever all three are non-NULL, and is NULL exactly when either term
   is NULL.
3. The same two rules for `margin_over_district_comparison`.
4. 2021 rows carry no district comparison (`year = 2021 AND district_comparison_score IS
   NOT NULL` → 0).
5. The 2021 stopgap measures appear only in 2021, and 2021 has no other measure.
6. `grade_cluster = 'all'` appears only in 2022–2024.
7. From 2024 on, the three scores are whole numbers.
8. Added after the data reviews: `grade_band_score` only from 2023; 2022 whole-school
   rows are content mastery only; through 2024 a NULL school comparison occurs only
   without a charter score; no whole-school charter score beside a band with none; each
   whole-school score within its bands' range (item 14).

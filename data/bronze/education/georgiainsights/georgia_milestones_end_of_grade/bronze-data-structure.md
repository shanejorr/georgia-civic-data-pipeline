# georgia_milestones_end_of_grade - Bronze Data Structure

## Overview

- Topic: georgia_milestones_end_of_grade
- Source: georgiainsights
- Files: 33 files spanning 2015-2026 (no 2020 file - COVID year). Three files per year (state / system / school) except 2015 where state is a single `.xls` and system/school are zipped bundles of per-grade files. Each year publishes a separate file (or zip) for each detail level; beginning 2022 every Excel file carries all six grades (3-8) as separate worksheets within one workbook.
- Unreadable files: none
- Year representation: Year appears only in the filename / title row (`Spring YYYY Georgia Milestones End-of-Grade ...`); there is no `year` column inside the data. "Spring YYYY" refers to the school year ending in that calendar year (e.g., `Spring 2026` = the 2025-2026 school year).
- Filename-to-data year offset: same (filename year = data year; no `year` column to compare against). The 2026 title rows read `Spring 2026 Georgia Milestones End-of-Grade Assessment - Grade N - <Level> Level - August 6, 2026` (publication date suffix, as in 2025's `August 8, 2025`).
- Detail levels: state, district (system), school - each published in a separate file/zip.
- Percentage scale: All `%` columns are 0-100 across every year and every level (re-verified for 2026: no value outside [0, 100], none on a 0-1 scale). `Percent of Enrolled Students Tested` (2021 only) is also 0-100.
- **2026 English Language Arts results are withheld**: in all three Spring 2026 workbooks every cell of the `English Language Arts`, `Reading Status^`, and `SGP English Language Arts` blocks is `--`, at every grade and every level including the state rows (see Era 8).
- Checksums generated: 2026-10-24

## Source Provenance

- **2015-2025 files**
  - **Source URL**: Georgia Insights (GaDOE) public data downloads — exact page URL not recorded at acquisition time
  - **Retrieved**: unknown — predates provenance tracking
  - **Method**: manual download (assumed; not recorded at acquisition time). The Spring 2025 files were re-checked on 2026-10-24 and match the copies GaDOE publishes today (no revision).
- **2026 files** (`Spring-2026-EOG-{School,State,System}-Level-All-Grades.xlsx`)
  - **Source page**: https://georgiainsights.gadoe.org/data-downloads/
  - **File URLs** (file names unchanged from the publisher):
    - `https://stgadoegidatadownloads.blob.core.windows.net/datadownloads/Student%20Performance/Georgia%20Milestones/End%20of%20Grade/Spring-2026-EOG-School-Level-All-Grades.xlsx`
    - `https://stgadoegidatadownloads.blob.core.windows.net/datadownloads/Student%20Performance/Georgia%20Milestones/End%20of%20Grade/Spring-2026-EOG-State-Level-All-Grades.xlsx`
    - `https://stgadoegidatadownloads.blob.core.windows.net/datadownloads/Student%20Performance/Georgia%20Milestones/End%20of%20Grade/Spring-2026-EOG-System-Level-All-Grades.xlsx`
  - **Retrieved**: 2026-10-24
  - **Method**: scripted fetch (curl) of the publisher's download links, read from the download page that day.
  - **Expected re-issue**: GaDOE withheld the 2026 ELA results pending additional test development for the first ELA assessments aligned to the new K-12 ELA standards; its principals' update of July 2026 planned their release for early December 2026 (https://georgiainsights.gadoe.org/july-6-2026-principals/). Re-fetch these three files after that release; the checksums below will then flag them as changed.

## File Checksums

Generated: 2026-10-24

| File | SHA-256 |
|------|---------|
| Spring 2015 EOG All Grades_State.xls | 98e59c18fa221cb6084fcbf485d4ba00cf3ba209efe93383c824e065b1d19939 |
| Spring 2015 EOG School.zip | bc091e63fbfa5a6b1beeae8abdaf355cbf0f0e9817c5c2a9d3d837820f3a0031 |
| Spring 2015 EOG System.zip | 304d4adaf1406a4e32bd63467abe99e712f521b80a481adbe67bad27f9f28c5a |
| Spring 2021 EOG - School Level.zip | 123e5bd39be63a26ae5ee5c8f923bc78c6cfb4f2cd304d33b7be0ffc65870632 |
| Spring 2021 EOG - State Level - All Grades.xlsx | 9436195644398612e8e4327d11d6d50a596f023308bcd77b6f3cb19ea8432d5d |
| Spring 2021 EOG - System Level.zip | 35e775215c241af46a496c9114965a7f796604848ff7ef71b804c6211c63102a |
| Spring-2024-EOG-School-Level-All-Grades.xlsx | 0bd9d7391d94394cfbab8f8b43de1bf964c740aec975bdc7f469d3df2c3871b2 |
| Spring-2024-EOG-State-Level-All-Grades.xlsx | eefe0be7cc9a9e214e2117b7b700d37c23789d5f77787c454366136e2af532c5 |
| Spring-2024-EOG-System-Level-All-Grades.xlsx | ac4534d44a951c317053f8c421154e0e56c3852a2fd4f22db928e3e57107f888 |
| Spring-2025-EOG-School-Level-All-Grades.xlsx | 0b1374949aa07d92576c362cce039e785bc83e038fa9c06246179f977b81f712 |
| Spring-2025-EOG-State-Level-All-Grades.xlsx | 5e08bdffea7da87469301d8989c6bb5a6bc77ac458062525274641bacbe6452d |
| Spring-2025-EOG-System-Level-All-Grades.xlsx | b839570e52128fa31b62a88787049f040d07abfebd3f45356f6a6db887a1a91e |
| Spring-2026-EOG-School-Level-All-Grades.xlsx | 32b4ae8ed350c8a5b34b6c74b9fce4c64106e17fb2a416ea86a98240df536d68 |
| Spring-2026-EOG-State-Level-All-Grades.xlsx | d9eae831fb8eae2550003525db601023570b4f839d28c121ac4e05c90a828fcf |
| Spring-2026-EOG-System-Level-All-Grades.xlsx | a323b6398711ffcf8a0e8bbc63d5359326b41b0973052fe1d796a4e5f11c08d5 |
| Spring_2016_EOG-School_Level.zip | 1b86aeacd0f37532d2616087dc8b6293c76912b416777bb4695a6b3b74538d0f |
| Spring_2016_EOG-State_Level.xlsx | 473736392e5b76f746e37fc4e09ace86695b3c50618c8d0c3f7b29a108178d76 |
| Spring_2016_EOG-System_Level.zip | c34f56a79b293c72d937726162e0245e10530195a1f2d61324db6283dfe231b1 |
| Spring_2017_EOG-School_Level.zip | 8c51e808f4980e3fa1e8ecc897d4c2fa909c34ac39b69bc4a9f1251a227f6ac3 |
| Spring_2017_EOG-State_Level-All_Grades.xlsx | a6c0dff0f8d5db5df6573f783c73030d47b4df3c979eb74fc78136fbf48caab7 |
| Spring_2017_EOG-System_Level.zip | ddd6f691630f1ae31034aab95834b9318dc1556cc45449af5ba73d07c76757b8 |
| Spring_2018_EOG-State_Level.xlsx | 59507d080553f83c975b18bb65a567dac18029b2d5a78852a56560065b3cfa35 |
| Spring_2018_EOG_School.zip | 72a9507e21c9ab0d4a691bba1b45f8e36c45d25858da34bfa8064c1fa2b15ee9 |
| Spring_2018_EOG_System.zip | fb98513e825cbb60ae9b854f77492627cb8c0f6f26506d6942283812b695e8d3 |
| Spring_2019_EOG-State_Level-All_Grades.xlsx | d2f37634af384ef723ea3680bc916d25b31d48c3779056ba8be1bec0843d621b |
| Spring_2019_EOG_School.zip | 69cbdfa4dffc9063567268c6a07ad4372b023faccf30382284fb49c1fd622709 |
| Spring_2019_EOG_System.zip | c5213385f8793d51ecb2ebf860ef2c6ce51e11316086273d1227b84d82813d5c |
| Spring_2022_EOG-School_Level-All Grades.xlsx | 93557331f7cd3eff815573e06e303737f4cf763847b577bae9d0f5823294a453 |
| Spring_2022_EOG-State_Level-All Grades.xlsx | 4e908d327fe7b328a9935f20017e24ec8ca31065fdaf88f8ff64257ae41ea027 |
| Spring_2022_EOG-System_Level-All Grades.xlsx | 77b7d4a7a5c3cfacd97118c4d756d5e541efd47e1c9253d3e382458dcb357127 |
| Spring_2023_EOG-School_Level-All Grades.xlsx | e5293c53784ebc93623798e3ad1ca47721c8651008863b7eece763680c9e0bec |
| Spring_2023_EOG-State_Level-All Grades.xlsx | f647b4c1f405e16eee63a2a212537b47bd9df230017617d71f0ef6570fca9b54 |
| Spring_2023_EOG-System_Level-All Grades.xlsx | c216d95ecdf7724237662abfdc26817f05b0d0c05cd494db559b3270135f652b |

## Excel Sheet Structure

These files cannot be read with a normal `pl.read_excel()` call. Every sheet is a **two-row pivot header** - the first header row is a forward-fillable super-header naming each subject (e.g., `English Language Arts`, `Mathematics`, `Reading Status`), and the second header row names the metric within each subject (e.g., `Number Tested`, `Mean Scale Score`, `% Beginning Learner`). Row 0 is an ignorable title banner, rows 1-2 are the two header rows, rows 3+ are data, and the sheet ends with one or more blank rows followed by a `^` / `*` footnote describing the Lexile reading-status threshold. The transform must concatenate the two header rows into single composite column names such as `english_language_arts_mean_scale_score`.

All six grades (3-8) are published for every year. The distribution between files and sheets, however, changes across eras - some years ship one file per grade (zipped), others combine all grades into one workbook with one worksheet per grade:

| File(s) | Sheets | Notes |
|---------|--------|-------|
| 2015 State (`Spring 2015 EOG All Grades_State.xls`) | `State` (Data) | Legacy `.xls` format - must be read with `xlrd` or via calamine with `.xls` support. 6 data rows (one per grade 3-8). |
| 2015 System (`Spring 2015 EOG System.zip`) | One `.xls` per grade inside the zip (`Gr3_System.xls` through `Gr8_System.xls`), each with a single sheet named `Grade 3`, `Grade 4`, ... `Grade 8`. | Must unzip, read each per-grade file separately, then concatenate by grade. |
| 2015 School (`Spring 2015 EOG School.zip`) | One `.xls` per grade (`Gr3_School.xls` - `Gr8_School.xls`), one sheet each (`Grade 3`, ..., `Grade 8`). | Same pattern - unzip and concatenate by grade. |
| 2016 State | `State` (Data) | 6 data rows. `.xlsx`. |
| 2016 System (`Spring_2016_EOG-System_Level.zip`) | `Gr3_System.xlsx` - `Gr8_System.xlsx`, each with a single sheet `Grade 3` - `Grade 8`. | Unzip and concatenate. **System Name values are Title Case in 2016 only** (e.g., `Appling County` instead of the usual `APPLING COUNTY`). |
| 2016 School (`Spring_2016_EOG-School_Level.zip`) | `Gr3_School.xlsx` - `Gr8_School.xlsx`, one sheet each. | Unzip and concatenate. |
| 2017 State | `State - All Grades` (Data) | 6 data rows. |
| 2017 System (`Spring_2017_EOG-System_Level.zip`) | Per-grade `.xlsx` files with sheets named `System - Grade 3` ... `System - Grade 8`. | Unzip and concatenate. **2017 is the only year that drops Science & Social Studies** (covers only English Language Arts and Mathematics). |
| 2017 School (`Spring_2017_EOG-School_Level.zip`) | Per-grade `.xlsx` with sheets `School - Grade 3` ... `School - Grade 8`. | Unzip and concatenate. Same ELA/Math-only scope as 2017 system. |
| 2018 State | `State - All Grades` (Data) | 6 data rows + a Lexile threshold legend appended below (rows 13+) that must be dropped. |
| 2018 System (`Spring_2018_EOG_System.zip`) | Per-grade `.xlsx` with sheets `System - Grade N`. | Unzip and concatenate. 2018 is the first year `Reading Status` is published and the first year to split Math / ELA / Science / Social Studies into `EOG`, `EOC`, and `EOG and EOC Combined` variants (see Era 4 below). |
| 2018 School (`Spring_2018_EOG_School.zip`) | Per-grade `.xlsx` with sheets `School - Grade N`. | Unzip and concatenate. |
| 2019 State | `State - All Grades` (Data) | Same 6-row + Lexile-legend layout as 2018. |
| 2019 System / School | Per-grade `.xlsx` in zips (`Spring 2019 EOG - {System\|School} Level - Grade N.xlsx`), sheets named `{System\|School} - Grade N`. | Unzip and concatenate. |
| 2021 State | `State - All Grades` (Data) | 6 data rows + Lexile legend. **Adds a `Percent of Enrolled Students Tested` column in every subject block** (COVID-era participation tracking). |
| 2021 System / School | Per-grade `.xlsx` inside zips. | Unzip and concatenate. **Inside 2021 Grade 8 system files, the ELA super-header lists `Number Tested` twice with one empty metric cell between them** - a merged-cell artifact that transform code must tolerate (see ETL Considerations). |
| 2022 State / System / School | Single `.xlsx` per level with six sheets (`State - Grade 3` ... `State - Grade 8`, etc.). | First year in the "consolidated workbook" era. All six grades live side-by-side in one workbook; transform must iterate sheets within the file. 2022 also introduces a `Standard Deviation` column for each subject. |
| 2023 State / System / School | Same one-workbook-six-sheets layout as 2022. | Grade 8 files add `HS Physical Science` as an additional subject block (high-schoolers taking Physical Science early). |
| 2024 State / System / School | Same layout as 2023. | Grade 4-8 sheets add **SGP (Student Growth Percentile)** blocks for ELA and Mathematics (`Number Received SGP`, `SGP Median`, `% SGP Low Growth`, `% SGP Typical Growth`, `% SGP High Growth`). |
| 2025 State / System / School | Same layout as 2024 (same SGP columns). | No further schema changes from 2024. |
| 2026 State / System / School | Same layout as 2025: six sheets per workbook with the same names (`State - Grade 3` ... `School - Grade 8`), the same super-header blocks in the same order, the same metric sub-headers (incl. the `% SGPTypical Growth` typo under `SGP Mathematics` on `State - Grade 5`), the same per-sheet column counts, the same title-row / footnote layout. | No schema change (verified 2026-10-24 by a sheet-by-sheet header diff against 2025). **Content change:** every ELA, Reading Status and SGP ELA cell is `--` (results withheld; see Era 8). |

For every era, transform code must:

1. Open each file (unzipping 2015-2021 system/school bundles first).
2. Enumerate the one-or-more grade-level sheets inside.
3. Skip row 0 (title banner), read row 1 and row 2 as the two header rows, and skip the optional footnote / Lexile-legend rows that follow the data.
4. Build composite column names by forward-filling the super-header row and concatenating `super_header + ' - ' + metric_name`.
5. Tag every row with `grade = sheet_grade`, `year = filename_year`, and `detail_level = state | district | school`.
6. Unpivot the resulting wide frame so that `subject` and `metric_name` become key columns and the numeric score becomes a single `value` column (the typical tidy shape used by the gold star schema).

## Summary

Georgia Milestones End-of-Grade (EOG) scores: the results of Georgia's annual state assessment for students in Grades 3-8. The raw files publish, for every subject × grade × location (state / district / school), the **Number Tested**, **Mean Scale Score** (2022+ also **Standard Deviation**), and the percent of test-takers falling into each of four **achievement levels** (Beginning Learner / Developing Learner / Proficient Learner / Distinguished Learner) plus their cumulative variants (% Developing & Above, % Proficient & Above). For ELA specifically the files also publish **Reading Status** metrics - `% Below Grade Level` and `% Grade Level or Above` - using grade-specific Lexile thresholds (520L for grade 3, 740L for grade 4, 830L for grade 5, 925L for grade 6, 970L for grade 7, 1010L for grade 8). Beginning 2018 some subjects split into `EOG`, `EOC`, and `EOG and EOC Combined` variants (middle-schoolers taking end-of-course exams early); 2024+ adds Student Growth Percentile (SGP) blocks for grades 4-8.

## Measure-Family Assessment

- **Families found**: 1
- **Verdict**: SINGLE TOPIC (unchanged by the 2026 files, which add no block or metric)

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | A Georgia Milestones EOG test sitting (students tested in a grade × subject × location × year) | Number Tested (denominator), Mean Scale Score, Standard Deviation, the four achievement-level shares and two cumulative shares, Reading Status shares, Percent of Enrolled Students Tested (2021), and the SGP block (Number Received SGP, SGP Median, three growth-band shares) | Mean Scale Score (`avg_scale_score`) | — (single topic) |

Membership: Number Tested is the key metric's denominator component; the achievement-level shares, Lexile Reading Status shares and SGP statistics are same-event variants (different statistics computed on the same test sitting's takers; SGP on the SGP-scored subset of them); participation rate is a same-event variant of the sitting.

## Eras

### Era 1: 2015 (ELA, Math, Science, Social Studies; no Reading Status; no EOC variant)

**State file** (`Spring 2015 EOG All Grades_State.xls`, sheet `State`). Super-header row: `Grade | English Language Arts | Mathematics | Science | Social Studies`. Metric row repeats 8 columns per subject: `Number Tested, Mean Scale Score, % Beginning Learner, % Developing Learner, % Proficient Learner, % Distinguished Learner, % Developing Learner & Above, % Proficient Learner & Above`. 6 data rows (grades 3-8).

**System file** (per-grade `.xls` inside `Spring 2015 EOG System.zip`, 6 files). Super-header: `System Code | System Name | English Language Arts | Mathematics | Science | Social Studies | RESA`. Same 8 metrics per subject. ~195 districts per grade.

**School file** (per-grade `.xls` inside `Spring 2015 EOG School.zip`, 6 files). Super-header: `System Code | School Code | System Name | School Name | English Language Arts | Mathematics | Science | Social Studies | RESA`. Same 8 metrics per subject. ~1,256 schools per grade at Gr 3-5; ~630 per grade at Gr 6-8.

#### Sample data (2015 System Grade 3)

```text
Row 0 (title):  Spring 2015 Georgia Milestones End-of-Grade Assessment - Grade 3 - System Level
Row 1 (super):  System Code | System Name | English Language Arts | (blanks) | Mathematics | (blanks) | Science | (blanks) | Social Studies | (blanks) | RESA
Row 2 (metric): (blanks) | Number Tested | Mean Scale Score | % Beginning Learner | % Developing Learner | % Proficient Learner | % Distinguished Learner | % Developing Learner & Above | % Proficient Learner & Above | ... (8 metrics x 4 subjects)
Row 3 (data):   601 | APPLING COUNTY | 271 | 497.96 | 33.58 | 35.42 | 24.72 | 6.27 | 66.42 | 31.00 | 272 | 508.41 | 19.85 | ... | FIRST DISTRICT
```

#### Row counts

- State: 6 rows (one per grade).
- System: ~195 districts/grade × 6 grades = ~1,166 rows.
- School: ~5,680 rows total (~1,256 per grade at Gr 3-5, ~630 per grade at Gr 6-8).

#### Suppression markers

| Column | Non-numeric values observed |
|--------|-----------------------------|
| Every `%` and score column in school rows where fewer than a publishable number of students tested | `--` (1,200+ occurrences across all 2015 school files combined) |

Numeric columns are stored as genuine numbers (not strings) in `.xls`, except where suppressed (then `--`).

#### Categorical columns

| Column | Distinct values |
|--------|-----------------|
| System Code | 3-digit GOSA district codes (e.g., `601`-`799`, ~196 values) |
| School Code | 4-digit GOSA school codes (zero-padded in `.xls`) |
| RESA | 16 Regional Education Service Agency names in ALL CAPS (e.g., `FIRST DISTRICT`, `METRO`, `NORTHEAST GEORGIA`, `NORTHWEST GEORGIA`, `PIONEER`, ...) |

### Era 2: 2016 (same subjects as 2015; title-case system names)

Identical schema to 2015 (ELA, Math, Science, Social Studies; no Reading Status; no EOC variant). **The only difference**: `System Name` values are Title Case in 2016 (`Appling County`, `First District`) rather than ALL CAPS in every other year. Transform should normalize to ALL CAPS for consistency.

State: 6 rows. System: ~196 districts × 6 grades. School: same volumes as 2015. Grade 6-8 system files add placeholder `-` cells for `Mathematics - EOC`, `Science - EOC`, and `Social Studies - EOC` where a handful of students took EOCs early, but still at the per-subject 8-metric layout.

#### Suppression markers

| Column | Non-numeric values observed |
|--------|-----------------------------|
| Every `%` and score column | `--` (7,500+ occurrences across all 2016 school files, majority) |

### Era 3: 2017 (ELA and Mathematics only; no Science / Social Studies; no Reading Status)

2017 is an anomaly: Social Studies and Science were not included in the EOG release. Subject super-header is just `English Language Arts | Mathematics`, each still exposing the same 8 metrics. Detail levels and row volumes are the same as 2015/2016.

#### Suppression markers

| Column | Non-numeric values observed |
|--------|-----------------------------|
| Every `%` and score column | `--` (4,700+ occurrences across all 2017 school files) |

### Era 4: 2018-2019 (adds Reading Status and EOG / EOC / Combined variants)

Two new additions versus earlier eras:

1. A `Reading Status` super-header block that precedes `English Language Arts`, with metrics `Number Tested | % Below Grade Level | % Grade Level or Above` (Lexile thresholds are embedded in the metric header for per-grade sheets; in 2018-2021 state-level workbooks that stack all six grades in one sheet the Lexile cut-points are moved to a separate legend block below the data).
2. For middle-schoolers taking End-of-Course (EOC) tests early, the file publishes three parallel super-header blocks per subject: `English Language Arts - EOG`, `English Language Arts - EOC`, `English Language Arts - EOG and EOC Combined` - and the same trio for Mathematics, Science, and Social Studies. Grade 3-5 files still have all `--` in the EOC and Combined blocks because no elementary students take EOCs; the columns exist but are fully suppressed.

Row volumes very similar to Era 2 (~1,220 system rows / 6 grades, ~5,680 school rows total). State file has 6 data rows plus an appended Lexile-threshold legend that transform code must drop.

#### Suppression markers (2018-2019)

| Column | Non-numeric values observed |
|--------|-----------------------------|
| Every `%`, score, and Number-Tested column in `EOC` and `EOG and EOC Combined` blocks for elementary grades | `--` (8,800+ occurrences each year, dominant) |
| Suppressed rows in system/school files where fewer than publishable students tested | `--` |

### Era 5: 2021 (COVID-era participation; no 2020 file)

No EOG file was published for 2020 (the pandemic cancelled administration). The 2021 file retains the Era-4 schema but **adds a `Percent of Enrolled Students Tested` column in every subject super-block** (testing was optional in 2021, so participation rates are essential context). Reading Status also gains this column. Everything else - subject coverage, suppression marker (`--`), row layout - matches 2019. ~1,250 system rows / 6 grades, ~5,600 school rows total. State: 6 rows + Lexile legend.

Grade 8 2021 system files have a merged-cell artifact: the ELA-EOG super-header spans over two columns, so the second header row reads `Number Tested, (blank), Mean Scale Score, % Beginning Learner, ...` - the transform must tolerate an extra blank column inside the ELA block, or simply drop columns whose metric name is blank.

#### Suppression markers

| Column | Non-numeric values observed |
|--------|-----------------------------|
| Every `%`, score, and Number-Tested column where publication thresholds not met | `--` (1,900+ across all 2021 system files) |

### Era 6: 2022 (workbook consolidated, no more EOC split, adds Standard Deviation)

Starting 2022 the three levels each ship a single workbook containing six worksheets (one per grade: `State - Grade 3`, ..., `School - Grade 8`). The per-grade zipping disappears. Schema changes:

- Subject super-headers simplify to just `Reading Status`, `English Language Arts`, `Mathematics`. The `EOG / EOC / Combined` triples are gone (EOC moves to `georgia_milestones_end_of_course`).
- Each subject block gains a `Standard Deviation` metric (so 9 metrics per subject instead of 8).
- Grade 6-8 system and school files drop the `Science - EOC` / `Social Studies - EOC` / `Combined` blocks from prior eras; 2022 has no Science or Social Studies block at all for grade 6-8 (those subjects return in 2023).
- `Percent of Enrolled Students Tested` from 2021 is not included.

Row volumes: state 6 rows total (1 per grade sheet × 6 sheets); system ~1,260 rows total; school ~5,600 rows total.

#### Suppression markers (2022)

| Column | Non-numeric values observed |
|--------|-----------------------------|
| Every metric column | `--` (~1,474 across system file, thousands in school file; dominant string value in rate columns) |

### Era 7: 2023 (adds Science, Social Studies, and HS Physical Science for grade 8)

2023 restores Science and Social Studies across grades 3-8, retaining the Era-6 simplified layout. Grade 8 files additionally publish an **HS Physical Science** super-header block (for 8th-graders taking the high-school physical science course early). 9 metrics per subject (including Standard Deviation). Same file structure as 2022 (one workbook, six sheets).

Row volumes: state 6 rows, system ~1,279 rows, school ~5,600 rows.

#### Suppression markers

| Column | Non-numeric values observed |
|--------|-----------------------------|
| Every metric column | `--` (~1,480 across system file; dominant value in rate columns) |

### Era 8: 2024-2026 (adds Student Growth Percentile for grades 4-8)

Same as Era 7 with one schema addition: Grade 4-8 sheets add **SGP (Student Growth Percentile)** super-header blocks for ELA and Mathematics. The SGP block has 5 metrics: `Number Received SGP, SGP Median, % SGP Low Growth, % SGP Typical Growth, % SGP High Growth`. Grade 3 still has no SGP block.

Row volumes: state 6 rows, system ~1,300 rows, school ~5,600 rows. `--` remains the sole suppression marker.

#### 2026 files (added 2026-10-24)

The Spring 2026 workbooks have exactly the 2025 column set (sheet-by-sheet diff of every super-header and metric sub-header: identical), so 2026 extends Era 8 rather than opening a new era.

Data rows per sheet (grade 3 / 4 / 5 / 6 / 7 / 8):

| Level | 2026 | 2025 |
|-------|------|------|
| State | 1 each (6) | 1 each (6) |
| System | 224 / 224 / 225 / 223 / 218 / 215 (1,329) | 221 / 219 / 218 / 219 / 217 / 212 (1,306) |
| School | 1,251 / 1,255 / 1,255 / 629 / 630 / 630 (5,650) | 1,256 / 1,259 / 1,258 / 626 / 631 / 633 (5,663) |

**ELA results withheld (new to 2026).** Every cell of the `Reading Status^`, `English Language Arts` and `SGP English Language Arts` blocks is the suppression marker `--` in every sheet of all three workbooks, Number Tested included, and the state rows too (a state aggregate is never small-N suppressed, so this is a withheld release, not suppression). Mathematics, SGP Mathematics, Science, HS Physical Science and Social Studies are published normally. GaDOE's July 2026 principals' update says the ELA results would follow in early December 2026 because additional test development had to be completed first; 2025-26 was the first administration of ELA tests aligned to the new K-12 ELA standards (https://georgiainsights.gadoe.org/july-6-2026-principals/; https://ses.rockdaleschools.org/p/~board/district-news/post/georgia-milestones-2025-2026-results-released-rcps-math-rises-in-elementary-and-middle-and-high-school-algebra).

Sample (State - Grade 8, 2026, first cells after the Grade column): Reading Status and ELA `--` ×17; Mathematics `126997 | 528.30 | 62.55 | 20.70 | 32.94 | 23.22 | 23.13 | 79.30 | 46.35`; SGP Mathematics `120070 | 50 | 34.50 | 30.90 | 34.60`; Science `87626 | 493.61 | ...`; HS Physical Science `38726 | 545.94 | ...`.

Suppression markers (2026, metric columns): only `--` (System 23,123 cells, School 96,656 cells, State 97 cells - the state count is entirely the withheld ELA blocks). Outside ELA, fully suppressed rows are ordinary small-N cases (e.g. system grade 8 HS Physical Science 116 of 215 rows; school grade 8 Science 48 of 630).

Identifiers (2026 vs 2025):

- System file: 232 distinct System Codes (182 three-digit, 50 seven-digit campus codes), all present in the rebuilt districts dimension. New: `7820622` Cherokee Classical Academy School, `7830650` Four Points Preparatory Academy, `7830651` Movement School South Fulton Elemen(tary), `7830652` Simple Vue Academy Charter School. Gone: `7830642` Destinations Career Academy of Geor(gia), `7830647` Rise Preparatory Charter School. One spelling change: `7820412` `GEORGIA CONNECTIONS ACADEMY` -> `GEORGIA CONNECTIONS ACADEMY (VIRTUA` (35-character cut; code unchanged).
- School file: every (System Code, School Code) pair joins the rebuilt schools dimension (charter campuses are published directly under their 7-digit codes; no bare `782`/`783` school rows). 11 schools are new vs 2025 (incl. the four charter campuses, Appling County Primary, Kennesaw ES, Everwood ES, Maxwell ES, Muscogee `5052` Carver HS, Putnam County HS, Catoosa `0207` Barnhardt Academy); 20 are gone; 15 changed name with an unchanged code (e.g. Royston ES -> South Franklin ES, Pine Ridge ES -> Stephenson ES). Names are dimension attributes, so none of this changes the fact keys.
- State schools keep the 2021+ convention: one `799` `STATE SCHOOLS` system aggregate and school rows `(799, 1893/1894/1895)` (1894/1895 have no grade-3 row in 2026).
- No `State Specialty Schools` prefix appears anywhere in the EOG names (the EOC sibling's 2025-26 files rename charter networks that way; the EOG files do not).

## ETL Considerations

- **2026 ELA blocks are withheld, not suppressed (added 2026-10-24).** The 2026 `English Language Arts`, `Reading Status^` and `SGP English Language Arts` blocks are `--` in every cell at every level (state included), so after casting every 2026 ELA row is all-NULL. Publishing them would add ~7,000 all-NULL ELA rows that look like small-N suppression but are a release GaDOE has not made yet. The existing placeholder-block logic (state rows: drop all-NULL rows; district/school: drop a (year, level, grade, subject, assessment) group whose every row is all-NULL) removes them, which leaves 2026 with no `english_language_arts` rows and no Lexile / SGP-ELA values; the ledger reason for these rows should say they were withheld rather than "non-administered", and the contract prose should say that 2026 has no ELA results yet. Mathematics / Science / Social Studies / Physical Science and SGP Mathematics are unaffected. When GaDOE re-issues the 2026 files with ELA (planned early December 2026), the freshness gate will flag the three files as changed and a refresh will add the ELA rows; the fold of Reading Status / SGP ELA onto the ELA row then applies as in 2024-2025.
- **2026 identifiers need no new handling.** All 232 System Codes and every (System Code, School Code) pair in the 2026 files are in the rebuilt districts / schools dimensions; charter campuses already carry their 7-digit codes (the charter-promotion module is a no-op for 2026), and the state schools follow the 2021+ `799` convention. The `State Specialty Schools` renaming seen in the 2025-26 EOC files does not occur in the EOG files.
- **Header variant (verified 2026-06-10; still present in 2026):** grade 5 State sheets in the 2024, 2025 and 2026 workbooks contain a `% SGPTypical Growth` header (missing space) alongside the normal `% SGP Typical Growth` on other sheets — the transform's header normalization must tolerate both spellings.

- **Multi-row pivot header.** Every sheet has a banner row (row 0), a super-header row (row 1) naming subjects, and a metric row (row 2). Polars' `read_excel` will fold these into unusable names like `__UNNAMED__1`. The transform must read the first three rows explicitly (via openpyxl for `.xlsx` or xlrd for `.xls`), forward-fill the super-header row, and concatenate `subject + '_' + metric` to build working column names before parsing data rows.
- **Unzipping 2015-2021 system/school bundles.** 2015-2021 ship system and school files as `.zip` archives of six per-grade Excel files. The 2015 zips additionally double-nest the content inside a redundant outer directory (`Spring 2015 EOG - School Level/Spring 2015 EOG - School Level/Gr3_School.xls`) - when unzipping, flatten directory paths (e.g., use `unzip -j` or Python's `zipfile` with `os.path.basename`).
- **2015 `.xls` format.** The 2015 files are legacy `.xls` (BIFF format) and cannot be opened by `openpyxl`. Use `xlrd` or Polars' calamine backend with `.xls` support. School codes in 2015 are zero-padded strings (`'0177'`), but in 2016+ they sometimes appear as integers (`177`) - cast to zero-padded 4-character strings during transform so that downstream joins on `school_code` match the dimension table.
- **Title-cased 2016 system names.** Every year except 2016 stores `System Name` in ALL CAPS. 2016 uses Title Case (`Appling County` vs `APPLING COUNTY`). Normalize to Title Case at the gold layer (or ALL CAPS - whatever matches the districts dimension) before joining.
- **Footnote / legend rows at the bottom of each sheet.** Most sheets end with a blank row and then a footnote starting with `^` or `*` that describes the Lexile threshold. The 2018-2021 state files stack a multi-row Lexile-threshold legend beneath the data (rows 13+). Drop any row whose first cell is a long string (>50 chars) or starts with `^` / `*`, and drop rows that are entirely blank.
- **Suppression marker.** The universal suppression marker is the literal string `--` (two dashes). It appears in every numeric column whenever the cell population threshold is not met. There are no other suppression markers (no `*`, `TFS`, `N/A`, or `No Data` as used in other GaDOE topics). Convert `--` -> null before casting numerics.
- **Grade-specific Lexile thresholds.** The `% Below Grade Level` / `% Grade Level or Above` cut-points are grade-specific: 520L for Grade 3, 740L for Grade 4, 830L for Grade 5, 925L for Grade 6, 970L for Grade 7, 1010L for Grade 8. Gold schema should carry a single pair of columns (e.g., `reading_pct_below_grade_level`, `reading_pct_grade_level_or_above`); the threshold metadata should travel in documentation rather than in column names so that the gold schema is grade-agnostic.
- **EOG / EOC / Combined columns in 2018-2021 elementary grades.** The `EOC` and `EOG and EOC Combined` super-blocks exist for all grades in 2018-2021 but are fully `--` for Grades 3-5 (no elementary EOC testers). Transform can safely drop these blocks for elementary grades; for Grades 6-8 they should be kept and represented as variant subjects (or filtered out if the gold spec is EOG-only).
- **2017 Science and Social Studies missing.** 2017 is missing Science and Social Studies entirely. The gold fact table will have null/absent values for those subjects in the 2017 slice - this is expected, not a data error.
- **2021 merged-cell artifact (Grade 8 system).** The 2021 Grade 8 system file has a merged super-header cell that spreads over two columns within the ELA block, so one column in the metric header row comes out blank. Either drop columns where the metric name is blank, or test for the extra empty cell and compress it out.
- **Three-level partitioning.** State, district, and school-level data live in three separate files per year, not in different rows of the same file. Transform should read all three and tag each row with a `detail_level` column ('state' / 'district' / 'school') before concatenation. There is NO "All" / state-total row interleaved in the system or school files.
- **No demographic subgroup breakdown.** Unlike CCRPI Content Mastery or Attendance Dashboard, these EOG files publish aggregate results only - there is no `SUBGROUP_DESC` or `Reporting Category` column. The gold schema should either omit `demographic` (and rely on `all_students` being implicit) or hard-code `demographic = 'All Students'` to stay consistent with the star schema's demographic foreign key.
- **No year column in the data.** Year must be extracted from the filename / title row. Every grade/subject/location/year combination is unique without a year column, but the transform still needs to stamp `year` onto every row.
- **Subject-block column count varies by year/grade.** Not every file has the same subjects (2017 omits Science/SS; 2022 omits Science/SS for Gr 6-8; Gr 8 in 2023-2026 adds HS Physical Science; 2024-2026 Gr 4-8 adds SGP). Transform should handle a dynamic list of `(subject, metric)` tuples per sheet rather than assuming a fixed column layout.
- **Tidy unpivot before export.** The gold fact table should be fully melted: one row per `year × detail_level × system_code × school_code × grade × subject × metric_name = value`. This keeps the schema stable across the evolving set of subjects and avoids ever-changing wide column counts in the fact table.

## Gold Schema Classification

Classifications assume the melted / tidy gold fact table described in ETL Considerations.

| Bronze column | Gold role | Gold name | Notes |
|---------------|-----------|-----------|-------|
| (filename year) | fact_key | year | Integer, extracted from filename (e.g., 2025). |
| (detail level: state/system/school file) | fact_key | detail_level | String: `state` \| `district` \| `school`. |
| (sheet-embedded grade) | fact_key | grade | Integer 3-8, parsed from sheet name (`Grade 3` -> 3). |
| System Code | fact_key | district_code | 3-digit string. FK to districts dimension. Null for state-level rows. |
| School Code | fact_key | school_code | 4-digit zero-padded string. FK to schools dimension. Null for state- and district-level rows. |
| System Name | dimension_attribute | - | `district_name` lives in the districts dimension, not in the fact table. |
| School Name | dimension_attribute | - | `school_name` lives in the schools dimension. |
| RESA / RESAName_RPT | dimension_attribute | - | RESA belongs as an attribute on the districts dimension, not in the fact table. |
| Grade (state-file row label) | fact_key | grade | Same meaning as the sheet-derived grade - redundant, but confirms the row's grade. |
| (super-header: English Language Arts \| Mathematics \| Science \| Social Studies \| Reading Status \| HS Physical Science \| SGP English Language Arts \| SGP Mathematics; with "- EOG" / "- EOC" / "- EOG and EOC Combined" variants in 2018-2021) | fact_categorical | subject | Normalize to lowercase snake_case (e.g., `english_language_arts`, `mathematics`, `science`, `social_studies`, `reading_status`, `hs_physical_science`). Store any EOG/EOC variant in a parallel `assessment_type` column so that 2018-2021 Grade 6-8 EOC rows can be filtered out or split out cleanly. |
| (metric-header: Number Tested, Mean Scale Score, Standard Deviation, % Beginning Learner, % Developing Learner, % Proficient Learner, % Distinguished Learner, % Developing Learner & Above, % Proficient Learner & Above, % Below Grade Level, % Grade Level or Above, Percent of Enrolled Students Tested, Number Received SGP, SGP Median, % SGP Low Growth, % SGP Typical Growth, % SGP High Growth) | fact_categorical | metric_name | Normalize to snake_case (e.g., `num_tested`, `mean_scale_score`, `pct_beginning_learner`, `pct_proficient_learner_and_above`, `pct_below_grade_level`, `sgp_median`). |
| (the numeric value under each metric column) | fact_metric | value | Float64 (Int64 for counts like `num_tested`). `--` -> null. All `%` metrics remain on a 0-100 scale per data-cleaning standards. |
| (title banner row, row 0 of every sheet) | not_in_gold | - | Human-readable title / publication date, not data. |
| (Lexile-threshold legend rows at bottom of 2018-2021 state sheets) | not_in_gold | - | Legend, not data. Drop during transform. |
| (footnote rows beginning with `^` or `*`) | not_in_gold | - | Footnote text, not data. Drop during transform. |
| (blank spacer rows) | not_in_gold | - | Drop. |

## Corrections

- **2026-06-12 (transform authoring)** — claims re-verified against all 30 bronze files during the clean-start rebuild; evidence is from raw `header=None, dtype=str` / `header=[1,2], dtype=str` reads of the named files/sheets.
  - **The EOG / EOC / Combined split starts in 2016, not 2018 (Era 4 claim), and never applies to Social Studies.** `Spring_2016_EOG-State_Level.xlsx` and the 2016 grade 6-8 System/School members already carry `Mathematics - EOG / EOC / EOG and EOC Combined` and (grade 8) `Science - EOG / EOC / EOG and EOC Combined` super-headers with real data. The full 30-file super-header inventory contains no `Social Studies - EOC` or `Social Studies - EOG and EOC Combined` anywhere — the Era 2 note ("placeholder `-` cells for … `Social Studies - EOC`") and the Era 4 claim of "the same trio for Mathematics, Science, and Social Studies" are wrong on that point. English Language Arts gains the trio only in 2018-2019.
  - **Era 3 (2017) is NOT "ELA and Mathematics only".** Per-grade members: grades 3-4 are ELA+Math only; grade 5 carries `Science` and `Social Studies` (plain); grades 6-7 carry `Mathematics - EOG / EOC / Combined`; grade 8 carries the Mathematics and Science trios plus plain `Social Studies` (e.g. `Spring_2017_EOG-System_Level.zip :: … Grade 8` row 1). The 2017 state file likewise carries the Math/Science EOC and Combined columns.
  - **Per-grade 2018-2019 files carry EOC blocks only at grades 6-8.** The Era 4 claim that "Grade 3-5 files still have all `--` in the EOC and Combined blocks; the columns exist but are fully suppressed" is true only of the all-grades STATE files (where grade 3-5 rows are `--` under those columns). The per-grade System/School members at grades 3-5 have no EOC/Combined super-headers at all (e.g. `Spring 2018 EOG - School Level - Grade 3.xlsx` row 1: `System Code, School Code, …, Reading Status*, English Language Arts, Mathematics, RESA`).
  - **2021 drops the ELA/Math EOC variants entirely.** Era 5 says everything other than `Percent of Enrolled Students Tested` "matches 2019", but the 2021 files publish only `English Language Arts - EOG` / `Mathematics - EOG` (no EOC/Combined at any grade); the only surviving trio is grade-8 `Science - EOG / EOC / EOG and EOC Combined`.
  - **2022 grade 8 retains Science / Social Studies and already adds HS Physical Science.** Era 6 claims "2022 has no Science or Social Studies block at all for grade 6-8" and Era 7 claims grade-8 `HS Physical Science` is added in 2023. `Spring_2022_EOG-*-All Grades.xlsx :: * - Grade 8` row 1 reads `…, Reading Status^, English Language Arts, Mathematics, Science, HS Physical Science, Social Studies, …`, and grade 5 keeps `Science`. The 2023 change is therefore "no change to grade 8"; Science/Social Studies never left.
  - **The 2021 Grade-8 System merged-cell artifact hides `Percent of Enrolled Students Tested`, and "drop columns whose metric name is blank" would lose it.** In `Spring 2021 EOG - System Level - Grade 8.xlsx` the blank sub-header sits where every other block carries `Percent of Enrolled Students Tested`, and the values under it are participation rates (91.57, 89.92, 100 …), not a second `Number Tested`. The transform relabels the pandas-forward-filled `Number Tested.1` duplicate to the missing metric (the artifact occurs exactly once across all 30 files).
  - **2015 charter and state-school district codes were undocumented.** The 2015 System members list the State/Commission Charter campuses as district rows with hyphenated codes (`782-0110` … `783-0610`); stripping the hyphen yields the same 7-digit campus codes that 2016+ files publish directly. The 2015 School members instead key those campuses under the bare SYSTEM codes `782`/`783` (promoted to campus codes by the shared charter-promotion module). The 2015 files also reuse `System Code = 799` for three distinct state schools (Atlanta Area Schools / GA Academy for Blind / GA School for Deaf, school codes 1893/1894/1895), which 2016+ bronze keys as `7991893`/`7991894`/`7991895`.
  - **The `% SGPTypical Growth` header variant (ETL Considerations) sits under `SGP Mathematics` on the grade-5 State sheets** of both 2024 and 2025 workbooks (the doc says "alongside the normal spelling" without locating it); all other SGP blocks spell it `% SGP Typical Growth`.

# direct_certification — Bronze Data Structure

## Overview

- Topic: direct_certification
- Source: gosa (publisher now GOEWS, the Governor's Office of Education and
  Workforce Strategy, formerly GOSA)
- Files: 24 files — two GOSA download families covering the same fiscal years
  2014-2025:
  - **school family** (`direct_certification_school_YYYY.{csv,xls}`, 12 files):
    one row per school within a district; school detail level.
  - **district family** (`direct_certification_district_YYYY.{csv,xls}`, 12
    files): one row per district/system; district detail level, plus a
    statewide aggregate row (`SYSTEM_ID=999`) in 2022-2025.
- Unreadable files: none
- Provenance: this topic is the merge of the formerly separate
  `direct_certification_school` and `direct_certification_district` topics into
  one fact table with three detail levels (`schools`, `districts`, `states`).
  The two families are distinct GOSA downloads with identical metric semantics;
  the merged transform routes each file to the right per-family reader by the
  `_school_` / `_district_` infix in its filename.
- Year representation: a dedicated year column (`SCHOOL_YEAR` in 2014,
  `FISCAL_YEAR` in 2015-2025) in every file; one fiscal year per file matching
  the filename year. Georgia fiscal-year convention: FY2025 = the 2024-25
  school year.
- Filename-to-data year offset: same — each file's year column equals the
  filename year (verified again for the 2025 files: `FISCAL_YEAR` = 2025 on
  every row of both). The publisher's own file names
  (`2025_directly_certified_*.xls`) carry the same year.
- Detail levels: `school` (school family, both geography keys populated),
  `district` (district family standard/charter/agency rows, `school_code`
  NULL), `state` (district family `SYSTEM_ID=999` "State of Georgia" row,
  2022-2025 only; both geography keys NULL).
- Percentage scale: `direct_cert_perc` is on the 0-100 scale in every file and
  family (integer in 2014-2016, one-decimal float in 2017+). Divided by 100 to
  the 0-1 proportion scale in gold.
- Checksums generated: 2026-10-25 (all 24 files; the 22 files held before the
  refresh are byte-identical to the 2026-05-22 checksums).

## Source Provenance

- **Source URL**: https://goews.georgia.gov/dashboards-data-report-card/downloadable-data
  (GOEWS Downloadable Data page, "Directly Certified" district-level and
  school-level sections; formerly
  https://gosa.georgia.gov/dashboards-data-report-card/downloadable-data, which
  redirects there). Files are served from `https://download.gosa.ga.gov/`.
- **2014-2024 files**:
  - **Retrieved**: unknown — predates provenance tracking.
  - **Method**: manual download (assumed; not recorded at acquisition time).
  - On 2026-10-24 the held 2024 files were compared with the files the page
    currently links for 2023-24
    (`https://download.gosa.ga.gov/2024/2024_directly_certified_district.xls`,
    `https://download.gosa.ga.gov/2024/2024_directly_certified_school.xls`):
    they match (no revision).
- **2025 files** (FY2025 = 2024-25, added in the 2026-10 refresh):
  - `direct_certification_district_2025.xls` from
    `https://download.gosa.ga.gov/2025/2025_directly_certified_district.xls`
  - `direct_certification_school_2025.xls` from
    `https://download.gosa.ga.gov/2025/2025_directly_certified_school.xls`
  - **Retrieved**: 2026-10-24.
  - **Method**: scripted fetch (curl) of the publisher's download links, read
    from the download page that day; renamed to this directory's
    `direct_certification_{family}_YYYY` pattern.
- **Page footnote** (both the district and school sections flag 2023-24 and
  2024-25 with an asterisk; checked 2026-10-25): Medicaid income was added to
  the directly certified identification criteria from the 2023-24 school year
  onward, as part of Georgia's participation in the USDA Medicaid
  Demonstration Project.

## File Checksums

Generated: 2026-10-25

| File | SHA-256 |
|------|---------|
| direct_certification_school_2014.csv | f4a983631be3a9cd723991a64830dae63947317f70b545c87fbc6d3379f1099d |
| direct_certification_school_2015.csv | d1ec3866f8659dd811b9aa2094022f4fae43a1d22676060676a48e13dca72e24 |
| direct_certification_school_2016.csv | 99ab205619e38a987b6ac42d8a0321430bc2ec158ed6052b80092b0e6646f1c2 |
| direct_certification_school_2017.xls | b397417e4feff4d1e07d9e09bf841ecfe44e688f64fd6d5083fd18e1ebcf5f17 |
| direct_certification_school_2018.xls | 7a18708bd1aca5130c733c77db38db3776e7c8d0a838f665819c945ee0a5012f |
| direct_certification_school_2019.xls | 8d7e9a9c91577449b5ae2ebaa2de6d0a1d0381aab1fc6af6c566ce28a85c3b5c |
| direct_certification_school_2020.xls | 8ad1f53c3aae2fd71434562c40bf2cb3bf82a43d50eddcf0fe63cbb4dd0b9acc |
| direct_certification_school_2021.xls | 5bb45dd3335cc28508ae79b5de2ad33135e94195dbd297d8539cd59e89b2cbd7 |
| direct_certification_school_2022.xls | a9c171ad9f8fc2e7b914f6b9bd7b572d7d6a38061493a72689fc69a81ee4d7ff |
| direct_certification_school_2023.xls | be708c568d873c16cfd93f888ff6a5cda37c1d7093bb732784af6d15e5afab06 |
| direct_certification_school_2024.xls | f9cad58624309455ee77031a16cdd4ba97d0b66cb3e851da87d094006e5a739c |
| direct_certification_school_2025.xls | c2d638b5d96f92da351b402ef26d3b4ee7f023ae07998a2866e9c16512eb9daf |
| direct_certification_district_2014.csv | 7526dae8b7b6c8454c694c1c221b7cef406e7afc26a182488ae75ac2c3b6f381 |
| direct_certification_district_2015.csv | 8813c02b37a6ffc23af19b2a38031b1a4340064439a2a624e7e351ff8aed5e07 |
| direct_certification_district_2016.csv | 59dbf4890d37baa7f1ecb982d1ff6ef484717856c533746ae25910eff1f5fa01 |
| direct_certification_district_2017.xls | 687f83e3a477ef85ed1a923d5a01d8d59b2d4c751ec5bc5bde1ece78b3d806c6 |
| direct_certification_district_2018.xls | f787a4bd94de7a71a46077bb759dc261dcbffaf36f9ba09e800723fbf430528e |
| direct_certification_district_2019.xls | be90f0b53eb9475c25a74c3d3100d4fc5f93bcb2e4974abbb24458ab018da7c1 |
| direct_certification_district_2020.xls | 45eec719fedf64fb82d59f11da5d8ceebdff9a84bf8e59e30465b8164daa88fe |
| direct_certification_district_2021.xls | cf03dfee0b6570c51d4438f5077f2cc20922f55c357cb842b9866013342f64c3 |
| direct_certification_district_2022.xls | b519cb1ac71c83b7de444b16a0d63c2dea36cb38a6a37fd204c4d19ddc13c50c |
| direct_certification_district_2023.xls | 91c4609d0828c0ff0cb314a2b451722642695a9478577c3887ebb3dec322b391 |
| direct_certification_district_2024.xls | 3a662bb28fd249151d085b15eb708b967d5b4b14ab089768abdcec98c8adac2d |
| direct_certification_district_2025.xls | 33d09d55f55aeaf5d9a014ee22815207a8df788dfb424968c9f26e6e7ca08894 |

## Excel Sheet Structure

Both families share the same file-format timeline: 2014-2016 are CSV, 2017-2025
are legacy `.xls` (BIFF binary, single `Sheet1`, requiring the `xlrd` engine).
In both families the 2017 and 2018 `.xls` files carry a free-text methodology
note on row 0 with the real column headers on row 1; every other `.xls` file
has its header on row 0.

| File(s) | Sheets | Notes |
|---------|--------|-------|
| 2014-2016 (both families) | — (CSV) | Header on line 1 |
| 2017-2018 (both families) | Sheet1 (Data) | Methodology note on row 0, header on row 1 |
| 2019-2025 (both families) | Sheet1 (Data) | Header on row 0; no note row, no legend or summary sheet |

The 2025 files have the same layout as 2024: one `Sheet1`, header on row 0,
data from row 1, no trailing notes (district: 1 header + 235 data rows,
6 columns; school: 1 header + 2,319 data rows, 9 columns). Unlike 2024, whose
rate cells carry single-precision float artifacts (`53.900001525878906`), the
2025 rate cells hold clean one-decimal values (`47.5`); rounding to 3 decimals
on the 0-1 scale handles both.

Embedded methodology notes (identical wording in both families):
- 2017.xls row 0: "*Note: The 2017 direct certification counts do not include
  foster students, so these percentages are not comparable to previous years."
- 2018.xls row 0: "*Note: The 2018 direct certification counts include foster
  students, so these percentages are not comparable to percentages from 2017."

The 2024 and 2025 files carry no embedded note; the Medicaid methodology
change is stated only in the download page footnote (Source Provenance).

## Summary

Annual **direct certification rate** for Georgia public schools and districts.
Direct certification identifies K-12 students automatically eligible for free
school meals through enrollment in means-tested programs (SNAP, TANF, FDPIR)
or because the student is in foster care, homeless, migrant, runaway, or a
Head Start enrollee — without a household application. From FY2024 it also
includes students whose household Medicaid income is within the free or
reduced-price lunch limits, so some FY2024+ directly certified students are
eligible for reduced-price rather than free meals.
The core metric `direct_cert_perc` is the share of K-12 students directly
certified. From FY2020 both families also publish the underlying numerator
(`K12_POVERTY_STUDENT_CT`) and denominator (`K12_STUDENT_COUNT`).

Two methodology breaks affect comparability across years (documented, never
mutated):
1. **FY2017 vs FY2018** — 2017 counts exclude foster students; 2018+ include
   them (per GOSA's embedded file note).
2. **FY2024 onward** — Georgia joined the USDA Direct Certification with
   Medicaid (DC-M) Demonstration Project, adding students in families whose
   Medicaid income is within the free/reduced-price lunch limits. The GOEWS
   download page flags both 2023-24 (FY2024) and 2024-25 (FY2025) with this
   footnote, so FY2025 is in the same methodology as FY2024. Rates jump
   sharply at FY2024 (district mean ~0.38 → ~0.63). FY2025 is lower than
   FY2024 (district mean 0.63 → 0.56; statewide 0.539 → 0.475, certified
   students 916,859 → 805,571 against a nearly flat K-12 base of 1,699,631 →
   1,695,167) but stays far above the pre-DC-M level. GOEWS's 2024-25 Direct
   Certification Memo (linked from https://goews.georgia.gov/directcert,
   checked 2026-10-25) attributes the decline mainly to Medicaid
   disenrollment after Medicaid eligibility redeterminations resumed (April
   2023 to May 2024): the Medicaid component fell about 7 points while SNAP
   and the other components moved by about 0.3 points, and about 110,000
   fewer students were certified. The definition did not change, so FY2025
   is not a methodology break.

Statewide rate (the `SYSTEM_ID=999` row) by year: 2022 0.268; 2023 0.304;
2024 0.539; 2025 0.475.

## Measure-Family Assessment

- **Families found**: 1
- **Verdict**: SINGLE TOPIC (the 2025 files add no column and do not change
  the verdict)

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | A K-12 student being directly certified for free school meals in the fiscal year | direct_cert_perc, K12_POVERTY_STUDENT_CT, K12_STUDENT_COUNT | direct_cert_perc → `direct_cert_rate` | — (existing `direct_certification`) |

`K12_POVERTY_STUDENT_CT` is the key metric's numerator and
`K12_STUDENT_COUNT` its denominator (§2a "component" criterion); the rate
reconciles with their ratio to within one-decimal-percent rounding in every
counts year, 2025 included (max deviation 0.05 points on the 0-100 scale).

## Eras

Both families share the same four-era column evolution, detected by column
signature (never by year range). The school family carries an extra `sys_sch`
column (a redundant `str(SYSTEM_ID)+str(SCHOOL_ID)` concatenation) from 2017
that is dropped; the district family has no per-school columns.

| Era | Years | Year column | Counts published | Family-specific notes |
|-----|-------|-------------|------------------|-----------------------|
| 1 | 2014 | `SCHOOL_YEAR` | no | integer percentages |
| 2 | 2015-2016 | `FISCAL_YEAR` | no | CSV, integer percentages |
| 3 | 2017-2019 | `FISCAL_YEAR` | no | `.xls`; school family adds redundant `sys_sch`; 2017/2018 note-on-row-0 |
| 4 | 2020-2025 | `FISCAL_YEAR` | yes (`K12_POVERTY_STUDENT_CT`, `K12_STUDENT_COUNT`) | `.xls` |

The 2025 files extend Era 4: their column sets are identical to 2024's in both
families (same names, same order).
- district family: `FISCAL_YEAR, SYSTEM_ID, SYSTEM_NAME, direct_cert_perc,
  K12_POVERTY_STUDENT_CT, K12_STUDENT_COUNT`
- school family: `FISCAL_YEAR, sys_sch, SYSTEM_ID, SYSTEM_NAME, SCHOOL_ID,
  SCHOOL_NAME, direct_cert_perc, K12_POVERTY_STUDENT_CT, K12_STUDENT_COUNT`

Per-family per-year row counts (data rows; verified in the two source analyses
and, for 2025, in this refresh):
- **school family**: 2014 = 2,261; 2015 = 2,254; 2016 = 2,247; 2017 = 2,290;
  2018 = 2,297; 2019 = 2,299; 2020 = 2,296; 2021 = 2,302; 2022 = 2,308;
  2023 = 2,310; 2024 = 2,318; 2025 = 2,319.
- **district family**: 2014 = 198; 2015 = 198; 2016 = 203; 2017 = 207;
  2018 = 213; 2019 = 214; 2020 = 215; 2021 = 221; 2022 = 223 (incl. 1 state
  row); 2023 = 227 (incl. 1 state row); 2024 = 235 (incl. 1 state row);
  2025 = 235 (incl. 1 state row).

The two source structure docs
(`direct_certification_school/bronze-data-structure.md` and
`direct_certification_district/bronze-data-structure.md`, removed when those
topics were retired) hold the full per-era column tables, sample data, and
statistics for 2014-2024; nothing about the underlying files changed in the
merge.

### Era 4 extension: the 2025 files

#### Sample data (district family, 5 random rows)

| FISCAL_YEAR | SYSTEM_ID | SYSTEM_NAME | direct_cert_perc | K12_POVERTY_STUDENT_CT | K12_STUDENT_COUNT |
|---|---|---|---|---|---|
| 2025 | 613 | Brantley County | 59.9 | 1909 | 3185 |
| 2025 | 640 | Crisp County | 75.5 | 2336 | 3095 |
| 2025 | 772 | Dalton Public Schools | 53.8 | 3895 | 7245 |
| 2025 | 700 | Miller County | 61.7 | 451 | 731 |
| 2025 | 785 | Rome City | 62.9 | 3845 | 6116 |

#### Sample data (school family, 5 random rows)

| FISCAL_YEAR | sys_sch | SYSTEM_ID | SYSTEM_NAME | SCHOOL_ID | SCHOOL_NAME | direct_cert_perc | K12_POVERTY_STUDENT_CT | K12_STUDENT_COUNT |
|---|---|---|---|---|---|---|---|---|
| 2025 | 615286 | 615 | Bryan County | 286 | Bryan County Elementary School | 54.2 | 496 | 915 |
| 2025 | 6312058 | 631 | Clayton County | 2058 | Morrow Elementary School | 64.9 | 248 | 382 |
| 2025 | 709112 | 709 | Oglethorpe County | 112 | Oglethorpe County Middle School | 51.1 | 267 | 523 |
| 2025 | 660207 | 660 | Fulton County | 207 | Dunwoody Springs Elementary School | 48.7 | 245 | 503 |
| 2025 | 7830624624 | 7830624 | State Specialty Schools II- Spring Creek Charter Academy | 624 | Spring Creek Charter Academy | 57.4 | 272 | 474 |

#### Statistics

| File | Column | count | min | 25% | median | 75% | max | mean |
|---|---|---|---|---|---|---|---|---|
| district 2025 | direct_cert_perc | 235 | 13.5 | 45.6 | 57.6 | 68.5 | 90.3 | 56.39 |
| district 2025 | K12_POVERTY_STUDENT_CT | 235 | 33 | 464 | 1,333 | 3,136 | 805,571 (state) | 6,856 |
| district 2025 | K12_STUDENT_COUNT | 235 | 47 | 855 | 2,438 | 5,985 | 1,695,167 (state) | 14,427 |
| school 2025 | direct_cert_perc | 2,319 | 2.5 | 39.9 | 55.3 | 69.4 | 100.0 | 53.53 |
| school 2025 | K12_POVERTY_STUDENT_CT | 2,319 | 1 | 202 | 308 | 442 | 6,302 | 347.4 |
| school 2025 | K12_STUDENT_COUNT | 2,319 | 1 | 431 | 609 | 879 | 9,952 | 731.0 |

District-row (excluding state) rate mean by year in Era 4: 2020 36.28;
2021 40.44; 2022 33.23; 2023 37.61; 2024 62.85; 2025 56.43. School-row mean:
2020 34.26; 2021 38.63; 2022 32.02; 2023 36.03; 2024 59.76; 2025 53.53.

#### Null counts

Zero nulls in every column of both 2025 files.

#### Categorical columns

`SYSTEM_NAME` (district: 235 distinct; school: 234 distinct) and
`SCHOOL_NAME` (2,219 distinct) are free-text labels, dimension attributes
only. No other string columns. All numeric columns read as numbers.

#### Suppression markers

None. Every value in both 2025 files is numeric; no `*`, `TFS`, blank or
other marker appears.

#### 2025 entity changes vs 2024

- **District family**: 3 codes new in 2025 (`7820620` Discovery Regional High
  School, `7830648` Excelsior Village Academies, `7830649` Rocky Creek Charter
  Academy) and 3 codes absent from 2025 (`7820121` Utopian Academy for the
  Arts Charter, `7820212` Cherokee Charter Academy, `7830310` Fulton
  Leadership Academy). 49 state-charter system names changed from
  "State Charter Schools- …" / "State Charter Schools II- …" to
  "State Specialty Schools I- …" / "State Specialty Schools II- …" (label
  only; the codes are unchanged).
- **School family**: 22 `(SYSTEM_ID, SCHOOL_ID)` keys new in 2025 and 21
  absent from 2025 (openings and closures; e.g. charter system `7820121`'s
  Utopian Academy for the Arts school is absent and a Utopian Academy for the
  Arts school appears under Clayton County `631`/`0384`; whether that is a
  move is not stated by the source).
- **Dimension resolution**: every 2025 district code (234, excluding `999`)
  and every 2025 school key (2,319) resolves in the rebuilt education
  dimensions (`data/gold/education/_dimensions/`, 2026-10-24).
- No duplicate `SYSTEM_ID` (district) or `(SYSTEM_ID, SCHOOL_ID)` (school)
  keys; `sys_sch` equals `str(SYSTEM_ID)+str(SCHOOL_ID)` on every school row.
- 17 school rows publish 100.0 (numerator = denominator; small residential,
  treatment and youth-detention programs), comparable to 18 in 2024. No row
  publishes 0.

## ETL Considerations

- **Family routing by filename.** The merged transform lists all 24 files in
  this directory and routes each by its `_school_` / `_district_` infix to the
  matching per-family reader + era transform. The two readers differ only in
  the 2017/2018 header handling (the school reader promotes row 0 in-place; the
  district reader re-reads with pandas `header=1`) and the school family's
  `SCHOOL_ID`/`sys_sch` columns.
- **Year column rename across eras**: `SCHOOL_YEAR` (2014) → `FISCAL_YEAR`
  (2015+); coalesced to a single Int32 `year`, cross-checked against the
  filename year (a mismatch raises).
- **2025 needs no reader change.** Both 2025 files match the existing Era 4
  signatures exactly. The transform's Era 4 ids were relabeled to
  `era_4_2020_2025_xls_counts` / `era_1_2020_2025_with_counts` in the
  2026-10 refresh (manifest label only; gold is unaffected).
- **Counts are FY2020+ only**: `K12_POVERTY_STUDENT_CT` /`K12_STUDENT_COUNT`
  are NULL for 2014-2019 in both families (the source did not publish them);
  pinned by the `counts_*` quality checks in both directions. 2025 publishes
  both on every row.
- **ID formatting**: `SYSTEM_ID` → `district_code` via `.cast(Utf8).str.zfill(3)`
  (pads standard 3-digit codes, leaves 7-digit charter / 4-digit agency codes
  unchanged; never truncate). `SCHOOL_ID` → `school_code` via `.str.zfill(4)`
  (school family only). The school family's redundant `sys_sch` is dropped.
- **Rate scaling**: `direct_cert_perc` (0-100) → `direct_cert_rate` (0-1) by
  dividing by 100 and rounding to 3 decimals — lossless for the published
  one-decimal precision and collapses `.xls` binary-float artifacts
  (`82.400002` → `0.824`). The 2025 cells are already clean decimals.
- **No suppression anywhere**: every file in both families is 100% numeric with
  zero nulls and no suppression markers, 2025 included.
  `suppressed_to_null=False`; pinned by `direct_cert_rate_never_null`.
- **Detail-level geography nulling**: district family `SYSTEM_ID=999` rows →
  `state` detail (both geography keys NULL); other district family rows →
  `district` detail (`school_code` NULL); school family rows → `school` detail
  (both keys populated).
- **Non-standard district codes kept as district rows** (district family; all
  resolve in the districts dimension): `799` combined State Schools (2020+),
  `890` Dept. of Corrections (2019 only), `891` Dept. of Juvenile Justice
  (2017+), `7991893`-`7991895` individual State Schools (2014-2019), and 7-digit
  `782xxxx`/`783xxxx` charter codes. The State-Schools representation change
  (three individual rows → one combined `799` row at 2020) is passed through
  as-is. 2025 still publishes `799` and `891` (no `890`).
- **Statewide aggregate is partial**: the `State of Georgia` (`SYSTEM_ID=999`)
  row exists only 2022-2025; no state rows are synthesized for earlier years.
  The published state counts equal the district-row sums exactly in all four
  years (pinned by `state_counts_equal_district_sums`).
- **School sums equal district rows in 2025 too**: for all 234 district rows
  of 2025 the numerator and denominator equal the sums over that district's
  school rows exactly, so `district_counts_equal_school_sums` holds (the
  district-year count it cites grows by 234).
- **Year-bound prose**: the contract text spans 2014-2025, state rows
  2022-2025, counts years 2020-2025, and describes the DC-M break as
  "FY2024 onward" (both FY2024 and FY2025 are DC-M years per the GOEWS
  footnote; the FY2025 drop is not a methodology break).
- **FY2024 → FY2025 decline**: rates fall about 6 points at every level. This
  is source data, carried through verbatim; it is not a parse artifact (the
  rate reconciles with the published counts, and the counts reconcile across
  levels). GOEWS's 2024-25 memo attributes it mainly to Medicaid
  disenrollment (see Summary).
- **No demographic column**: no era of either family publishes any subgroup
  breakdown.

## Gold Schema Classification

One fact table, three detail levels, written as `schools.parquet`,
`districts.parquet`, and `states.parquet` under each `year=YYYY` partition.

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| SCHOOL_YEAR / FISCAL_YEAR | fact_key | year | Coalesced; Int32 year partition key. |
| SYSTEM_ID | fact_key | district_code | FK to districts dimension; `.str.zfill(3)`. NULL on state rows. |
| SCHOOL_ID (school family) | fact_key | school_code | FK to schools dimension; `.str.zfill(4)`. NULL on district/state rows. |
| SYSTEM_NAME | dimension_attribute | — | `district_name` in districts dimension; not in fact table. |
| SCHOOL_NAME (school family) | dimension_attribute | — | `school_name` in schools dimension; not in fact table. |
| direct_cert_perc | fact_metric | direct_cert_rate | 0-100 → 0-1 (÷100, round 3). `unit: proportion`. Key metric. |
| K12_POVERTY_STUDENT_CT | fact_metric | num_direct_cert_students | Numerator, Int64. FY2020+ only; NULL earlier. |
| K12_STUDENT_COUNT | fact_metric | num_k12_students | Denominator, Int64. FY2020+ only; NULL earlier. |
| sys_sch (school family) | not_in_gold | — | Redundant concatenation; dropped. |

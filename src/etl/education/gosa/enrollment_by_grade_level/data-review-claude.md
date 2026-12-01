# Data Review: enrollment_by_grade_level

**Date**: 2026-10-24
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The refreshed gold is accurate. I re-derived every one of the 859,470 gold cells from the 15
bronze files with my own parser (`csv` module plus my own grade/period/sentinel maps, not
the transform's code), and 0 values differ, 0 cells are missing and 0 cells are extra. The
regression check against the approved pre-refresh snapshot holds exactly. 2011-2023 are
byte-identical. In 2024 only `schools.parquet` changed: 162 rows removed and 116 added, with
0 value changes on shared keys. The removed rows hold 41 real counts (5,360 total) and the
added rows hold 58 (6,044 total). Every removed grade is missing from that school's revised
`GRADES_SERVED_DESC`, and every added grade is on it. v1 parity is **DIFFERS**, for reasons
that are explained: v1's `student_count` was renamed to `num_students`, the 2024 schools
file was revised, and the 2025 partition is new. The approved baseline `ff91a42f…` equals
the pre-refresh snapshot's hash exactly, so all drift comes from the refresh. Every piece of
contract prose added or changed for 2025 and the revised 2024 checks out against the data.
Two LOW fixes remain. Both are older claims in served prose that the data contradicts: the
2011-2022 reconciliation sentence in `limitations`, and the `district_code` description of
which entities use 7-character codes. Both fixes go in `transform.py`. The only item outside
this topic is re-approval (`topic-status.yaml`), which is a judgment call for Shane.

## Manifest Verification

### Categorical map table

| column | entries | bronze seen | unmapped | status |
|---|---|---|---|---|
| `enrollment_period` | 2 | `Fall`, `Spring` | 0 | PASS |
| `grade_level` | 13 | `K`, `1st`…`12th` | 0 | PASS |

**2a Completeness.** Bronze domains counted over **all 15 files** (859,522 rows,
`csv.reader`):

```
DETAIL_LVL_DESC   {'District': 80691, 'School': 778441, 'State': 390}
ENROLLMENT_PERIOD {'Fall': 429732, 'Spring': 429790}
GRADE_LEVEL       {'10th': 63863, '11th': 63817, '12th': 63778, '1st': 68404, '2nd': 68420,
                   '3rd': 68418, '4th': 68428, '5th': 68410, '6th': 64586, '7th': 64533,
                   '8th': 64584, '9th': 63891, 'K': 68390}
```

Both manifest `bronze_values_seen` lists match these sets exactly. The 2025 file adds no
new value in any of the three columns, which agrees with the bronze doc ("No new values").
`DETAIL_LVL_DESC` still holds only the three levels that dedup keys on.

**2b Correctness. I checked every map entry for meaning.**

`enrollment_period` (2/2): `Fall → fall` YES (the October count); `Spring → spring` YES (the
March count). Both are case folds only.

`grade_level` (13/13; the manifest keys are uppercased by `normalize_grade_column`):

| bronze → gold | correct? |
|---|---|
| `K` → `k` | YES: kindergarten, not `pk` |
| `1ST` → `01` … `9TH` → `09` | YES: no off-by-one (the per-entity traces below line each grade up, e.g. 2025 Discovery Regional HS `9th..12th` → `09..12`, matching its GSD `09,10,11,12`) |
| `10TH` → `10`, `11TH` → `11`, `12TH` → `12` | YES |

**2c Contract cross-check.** `gold_values_produced` equals the contract `enum` for both
columns. PASS.
**2d Unmapped.** `unmapped_count = 0` on both. PASS.

**2e Asian/PI conflation (Risk 1).** `N/A`: the source has no demographic breakdown in any
year, there is no `demographic` column, and the validator's `demographics` check reports "No
demographic column (skipped)".
**2f Demographic mutual exclusivity (Risk 6).** `N/A`: no `demographic` column.

### Row-count reconciliation

| year | bronze (my csv count) | manifest bronze | filtered | manifest gold | parquet schools / districts / states | factor |
|---|---|---|---|---|---|---|
| 2011 | 64,428 | 64,428 | 0 | 64,428 | 59,397 / 5,005 / 26 | 1.000 |
| 2012 | 64,610 | 64,610 | 0 | 64,610 | 59,488 / 5,096 / 26 | 1.000 |
| 2013 | 64,194 | 64,194 | 0 | 64,194 | 59,020 / 5,148 / 26 | 1.000 |
| 2014 | 63,947 | 63,947 | 0 | 63,947 | 58,773 / 5,148 / 26 | 1.000 |
| 2015 | 64,038 | 64,038 | 0 | 64,038 | 58,864 / 5,148 / 26 | 1.000 |
| 2016 | 64,311 | 64,311 | 0 | 64,311 | 58,981 / 5,304 / 26 | 1.000 |
| 2017 | 64,441 | 64,441 | 0 | 64,441 | 59,033 / 5,382 / 26 | 1.000 |
| 2018 | 64,636 | 64,636 | 0 | 64,636 | 59,228 / 5,382 / 26 | 1.000 |
| 2019 | 64,753 | 64,753 | 0 | 64,753 | 59,241 / 5,486 / 26 | 1.000 |
| 2020 | 64,818 | 64,818 | 0 | 64,818 | 59,202 / 5,590 / 26 | 1.000 |
| 2021 | 65,130 | 65,130 | 0 | 65,130 | 59,358 / 5,746 / 26 | 1.000 |
| 2022 | 65,312 | 65,312 | 52 | 65,260 | 59,514 / 5,720 / 26 | 0.9992 |
| 2023 | 28,250 | 28,250 | 0 | 28,250 | 22,764 / 5,460 / 26 | 1.000 |
| 2024 (revised) | 28,455 | 28,455 | 0 | 28,455 | 22,761 / 5,668 / 26 | 1.000 |
| **2025 (new)** | **28,199** | **28,199** | 0 | **28,199** | **22,765 / 5,408 / 26** | 1.000 |
| **total** | 859,522 | 859,522 | 52 | **859,470** | **859,470** | — |

PASS. The only outlier is the 52 documented 2022 twins, re-verified below. The per-level
counts match the bronze doc's 2024-revised and 2025 statistics exactly: 2025 is School
22,765, District 5,408, State 26, and 2024 is 22,761 / 5,668 / 26. The summed parquet equals
manifest `total_gold` (3b). All 15 years are present, and the contract has `year_gaps: []`.
**Read loss**: there is no `read_loss` section, and my raw `csv.reader` counts equal
`bronze_rows` for every file. The bronze SHA-256 of both new files matches the bronze doc:
2024 `99c9280a…0e66`, 2025 `aa4565ff…4416`.

## Column Coverage

| bronze column | gold column | status |
|---|---|---|
| `#RPT_NAME` (2023-2025) | — | CORRECTLY EXCLUDED: constant; the 2025 header is Era 1's exact 11 columns |
| `LONG_SCHOOL_YEAR` | `year` | MAPPED: one value per file; 2025 file `2024-25` → 2025 |
| `DETAIL_LVL_DESC` | — (`detail_level`, dropped at export) | CORRECTLY EXCLUDED: implicit in the file name |
| `SCHOOL_DSTRCT_CD` | `district_code` | MAPPED: `ALL` → NULL, else `zfill(3)`; bronze lengths only {3, 7} in all 15 files |
| `SCHOOL_DSTRCT_NM` | — | CORRECTLY EXCLUDED: districts dimension |
| `INSTN_NUMBER` | `school_code` | MAPPED: `ALL` → NULL, else `zfill(4)`; non-`ALL` always 4 chars |
| `INSTN_NAME` | — | CORRECTLY EXCLUDED: schools dimension |
| `GRADES_SERVED_DESC` | — | CORRECTLY EXCLUDED: institution metadata (used here only to verify the emission rule) |
| `ENROLLMENT_PERIOD` | `enrollment_period` | MAPPED |
| `GRADE_LEVEL` | `grade_level` | MAPPED |
| `ENROLLMENT_COUNT` | `num_students` | MAPPED: the bronze doc's classification now says `num_students` (the stale `student_count` cell flagged in the 2026-09-03 review is fixed) |

No column is fabricated. The transform's data logic is unchanged by the refresh. A diff of
the pre-refresh `transform.py` against the current one shows only docstring and contract
prose, the era label renamed to `era_1_2023_2025_rpt_name_sparse`, and one new quality
check.

## Value-Level Spot Checks

### Full re-derivation (covers every cell, all eras)

My script read every bronze file with the `csv` module and built the expected gold key
`(year, level, district_code, school_code, period, grade) → value` with my own maps: `TFS`
→ NULL, `ALL` → NULL, `zfill`, and `K/1st..12th` → `k/01..12`. It skipped only the 2022
School+`ALL` twins. It then compared the result to gold:

```
expected cells=859470 gold cells=859470 value mismatches=0 gold-only cells=0
expected by year: {..., 2022: 65260, 2023: 28250, 2024: 28455, 2025: 28199}
```

This covers suppression (NULL compared with NULL), true zeros, 7-character codes, and both
eras.

### 4a Extreme-row traces

- **Global max, unchanged**: gold `(2022, state, fall, '09') = 159,821`. The 2022 partition
  is byte-identical to the approved snapshot. The bronze line was quoted in the prior
  review.
- **2025 max**: bronze `State,ALL,ALL,…,Fall,9th,150047` → gold `(2025, NULL, NULL, fall,
  09) = 150047`. **MATCH.** All 26 2025 state rows were compared cell by cell (e.g. Fall K
  117,817; Spring 12th 124,971). All MATCH.
- **2025 max school row**: bronze `"School","7820120",…,"0120","Georgia Cyber Academy
  (Virtual)",…,"Fall","9th","1379"` → gold 1379. **MATCH.** The district row for 7820120 is
  also 1379. That code publishes District rows again in 2025 (26 rows; 0 in 2024).
- **2025 max district row**: bronze `"District","667","Gwinnett County",…,"Fall","10th",
  "16073"` → gold 16073. **MATCH.**
- **2025 min (10, 47 rows)**: bronze `School,611,1311,VIP Academy (Virtual),04,…,12,Spring,
  6th,10` → gold `(2025,'611','1311',spring,'06') = 10`. **MATCH.** The same entity's
  `4th`/`5th` are `TFS` → NULL. The global min (0, 2011-2020 only) sits in byte-identical
  partitions.

### 4b Ordinary traces (2025, plus one per shape)

- **School, 2025, 615/0503 McAllister ES** (GSD `PK,KK,01..05`): exactly 12 rows. Fall K
  122, 1st 162, 2nd 157, 3rd 171, 4th 167, 5th 188; Spring K 127, 1st 166 … 5th 191 → gold
  identical, with no `06-12` rows. **MATCH.**
- **District, 2025, 7830638 PEACE Academy**: 26 rows. Fall K 50, 1st 64, 2nd 35, 3rd 46,
  4th 46, 5th-12th `TFS`; Spring K 46 … 4th 37, 5th-12th `TFS` → gold identical, with
  NULLs for the 16 `TFS` cells. **MATCH.** This confirms that district rows stay dense.
- **District, 2025, 630 Clay County** (PK-8 district): 9th-12th `TFS` in both periods →
  NULL rows, not absent rows, as the new `null_meaning` says. **MATCH.**
- **New 7-character code, 2025, 7820620/0620 Discovery Regional HS**: Fall 9th 27, 10th 45,
  11th 44, 12th 20; Spring 32/62/57/31 → gold identical, with `district_code='7820620'`
  (7 chars, not truncated). **MATCH.**
- **One-period entity, 2025, 714/0111 GA Baptist Children's Home - Meansville**: 5 rows,
  Spring only, 7th-11th, all `TFS` → gold has 5 spring NULL rows and 0 fall rows.
  **MATCH.**

### 2025 school-row emission rule (basis for the new prose)

```
2023 emission rule: school-periods=4582 rows-not-in-GSD=0 GSD-grades-without-row=0
2024 emission rule: school-periods=4598 rows-not-in-GSD=0 GSD-grades-without-row=0
2025 emission rule: school-periods=4599 rows-not-in-GSD=0 GSD-grades-without-row=0
```

For each school and period present, the school's rows are exactly the non-PK grades on its
`GRADES_SERVED_DESC`. The bronze doc, the transform docstring, `null_meaning` and the
`num_students` description all say this, and it holds.

### Regression vs the approved pre-refresh snapshot

```
2011..2023: identical=True added=0 removed=0 changed=0   (and per-partition parquet bytes identical)
2024: added=116 removed=162 changed=0
   added by level {'schools': 116} removed by level {'schools': 162}
   added: real=58 sum=6044 TFS/NULL=58 by_period={'spring': 58, 'fall': 58}
   removed: real=41 sum=5360 TFS/NULL=121 by_period={'spring': 81, 'fall': 81}
schools with >1 GSD value in revised 2024: 0
added rows: grade listed in revised GSD: {True: 116}
removed rows: grade listed in revised GSD: {False: 162}
```

The 2024 `districts.parquet` and `states.parquet` are byte-identical to the snapshot
(`78a3b8ba…`, `f4682b48…`). Only `schools.parquet` changed. Every removed row's school is
still in the revised file, and the grade is missing from that school's revised list. The
earlier copy's GSD is no longer in bronze, so I can confirm "not listed now" but not "listed
before". The largest removed real counts are Carrollton Middle (766/1550) 6th grade (414
Fall, 420 Spring) and Georgia Connections Academy (7820412/0412) K-4 (184-295). These match
the bronze doc. Arithmetic check: the bronze 2024 `TFS` count is 1,178 − 121 + 58 = 1,115,
which equals the gold 2024 NULL count.

### 4c Sentinel year-attribution (Risk 3)

The transform parses year strings (`_parse_year_from_long_school_year`,
`_extract_year_from_filename`, hard-fail on mismatch). Each file has exactly one
`LONG_SCHOOL_YEAR`, and its ending year equals the file name year: `_2024.csv {'2023-24':
28455}`, `_2025.csv {'2024-25': 28199}`. My re-derivation asserted
`2000 + int(LSY[-2:]) == filename year` for every row. **PASS.**

### 4d Aggregate feasibility (Risk 4)

All aggregates come from bronze, so I ran the feasibility screen. Output:

```
district/school non-NULL pairs, distinct district cells, violations: [(700316, 78592, 0)]
state/district non-NULL pairs, violations: [(78643, 0)]
state < any school violations (all years): [(0,)]
```

No impossible aggregate exists in any year, 2025 included. These counts are also the ones
the two monotonicity quality-check descriptions state: 700,316 / 78,592 / 78,643. The
district-coverage figures quoted in the new limitations prose:

```
school-only entities: 2023 16, 2024 16 (identical set), 2025 26:
 ['7820108','7820412','7820613','7820614','7820615','7820616','7820617','7820620','7830103',
  '7830210','7830410','7830610','7830612','7830613','7830618','7830619','7830620','7830626',
  '7830627','7830628','7830630','7830636','7830648','7830649','799','891']
(year, period): state, sum(districts), sum(schools), dist-state, dist rel%, sch-state, sch rel%
(2023,'fall',  1702352,1677305,1698767,-25047,-1.4713,-3585,-0.2106)
(2023,'spring',1692481,1667138,1688933,-25343,-1.4974,-3548,-0.2096)
(2024,'fall',  1699690,1673556,1694293,-26134,-1.5376,-5397,-0.3175)
(2024,'spring',1693947,1669406,1688513,-24541,-1.4487,-5434,-0.3208)
(2025,'fall',  1696474,1673640,1695033,-22834,-1.346, -1441,-0.0849)
(2025,'spring',1684410,1662469,1682892,-21941,-1.3026,-1518,-0.0901)
per-cell state vs sum(districts): 2023 [-2.197,-0.96]  2024 [-2.129,-1.023]  2025 [-1.761,-1.061]
```

Each new limitations number is correct as stated: "16 entities in 2023 and 2024 … 1.45-1.54%
(about 24,500-26,100 students per period) and up to 2.2%"; "26 entities in 2025 (24
782x/783x …, 799, 891) … 1.35% Fall and 1.30% Spring (about 22,000 …) and 1.06-1.76% per
cell". 14 of the 17 newly school-only 2025 codes had 26 District rows in 2024; the other 3
(7820620, 7830648, 7830649) are codes new in 2025. The 7 codes that publish District rows
again in 2025 each carry 26. The Carrollton example also holds: gold 2024 `766` grade `06`
is district Fall 414 / Spring 420, and the only school row (766/0106) is NULL in both
periods. That fits "no unsuppressed school row".

Cross-source corroboration: the independently published georgiainsights `enrollment_by_grade`
2025 state rows agree with this topic's to within **0.129%** in all 26 cells (Spring K-5 are
exact). That topic's gold may be mid-refresh in this worktree, so I treat this only as
supporting evidence.

### 4e Dedup tie-break (Risk 5)

`N/A`: there are no overlap years (15 files, 15 distinct school years). The manifest records
no `duplicate_rows_deduped`, and `grain_uniqueness` passes.

**2022 twin drop, re-verified independently**: 52 School+`ALL` rows (26 for `7830627`, 26
for `7830636`). Each district has 1 school and 0 District rows. 0 twins lack an exact
school-coded match. 32 twins are `TFS`, and 37,917 − 32 = 37,885 equals the gold 2022 NULL
count. **PASS.**

### 4f Suppression semantics

There is one marker, `TFS`. In all 15 files, every `ENROLLMENT_COUNT` that is not a digit
string is `TFS`. Counts: 2021 37,904 / 2022 37,917 / 2023 1,040 / 2024 1,115 / 2025 942.
These equal the gold NULL counts (2022 after the twins are removed). 2021-2025 have 0 zeros
and 0 values of 1-9; the gold minimum is 10 in each of those years. Traces: 7830638 5th-12th
and 714/0111 (`TFS` → NULL); 2011-2020 zeros are kept (byte-identical partitions;
`num_students_never_null_before_2021` passes). **PASS.**

## Validation Cross-Read

**5a.** `_validation.json`: `passed: true`, **23 pass / 0 fail / 1 warning**.
`contract_parquet_schema` (45 files), `contract_quality_sql` (all 14), `grain_uniqueness`
and `foreign_keys` all pass. `foreign_keys` reads `district_code -> districts: all 248 keys
resolve` and `school_code -> schools: all 2625 keys resolve` against the dimensions rebuilt
today. The new 2025 codes 7820620, 7830648 and 7830649 are in the districts dim as
`state_charter` / `commission_charter`. `schema_hash`
`0a3f9211501ce48472feaa33d39f66a4b455fa176383ce0fc966e4da86e19b6b` is unchanged from the
pre-refresh contract, and `version: 1.1.0` is unchanged. This is correct: a new year and
prose changes do not bump the version.

The one warning is explained. `null_rate_spikes` flags only 2021 (58.2%) and 2022 (58.1%):
those years combine the dense 13-grade layout with `TFS` for every cell under 10.
2023-2025 (3.7% / 3.9% / 3.3%) are not flagged, because the sparse files leave out the
not-served school grades.

**5b §4b masking audit.** There are no `_null_*` helpers, and none are needed. Across all
859,522 bronze rows, the only non-digit value is `TFS`. The manifest correctly omits
`masked_values`. The `strict=False` cast changes nothing (0 value mismatches in the full
re-derivation). **PASS.**

**5c §15b coverage.** 14 checks: 4 emitter-derived and 10 authored. The new
`sparse_years_district_rows_full_grade_set` holds (2023: 210 districts / 5,460 rows; 2024:
218 / 5,668; 2025: 208 / 5,408; each district has 26 rows), and its description is accurate.
With it, the authored set pins the structure for both eras, both monotonicity directions,
the suppression floor, the no-NULL-before-2021 rule and the ID lengths. Nothing obvious is
missing. **PASS.**

**5d v1 parity** (executed as written):

```
DIFFERS from v1
  v1:  566b40353e515915188428935df75eb93f4c25a34e2869e211d7207c49188b22
  now: e4e09efde0d976114287d2e18606f1dd1d29420b445b9ecb44b25a4cee18fce6
```

**This DIFFERS is explained.** (1) As established in the 2026-09-03 review, v1 named the
metric `student_count`, a forbidden variant in `src/utils/vocabulary.py`; the rename to
`num_students` rewrote every parquet. (2) This refresh adds the `year=2025` partition and
rewrites `year=2024/schools.parquet` from the publisher's revised file. The pre-refresh
snapshot hashes to `ff91a42f4ba65ba1c6f115555c3988231082257e4769d47ae0bc9859e6fe6d92`, which
is exactly the `approved_gold_sha256` in `topic-status.yaml`. Every other partition is
byte-identical to it. So all drift since approval is the 2024 schools file plus 2025, both
verified above.

## Cross-Era Consistency

**Overlap years**: none.
**Era boundaries**: 2022 → 2023 (dense → sparse) is unchanged and was reviewed before. The
2025 file stays in Era 1: same 11-column header, routed to `era_1_2023_2025_rpt_name_sparse`.

**3d year-over-year continuity, all 14 adjacent pairs.** State totals:

```
year  spring   fall     fall_yoy spring_yoy
2023  1692481  1702352  1.0047   1.0041
2024  1693947  1699690  0.9984   1.0009
2025  1684410  1696474  0.9981   0.9944
state per-cell yoy ratio range, 2012..2025: worst 0.9075 (2021) .. 1.0821 (2022); 2025 0.9674..1.0448
```

There is no jump over 10x and no 1.5-2x shift that reverts. The 9th-grade Fall peak keeps
falling (159,821 in 2022 → 150,047 in 2025), but slowly and in step with the other grades'
small moves. That fits an unwinding post-2021 9th-grade bulge, not a scale problem. At the
district level the largest 2024 → 2025 move (districts over 1,000 students) is Jenkins County
682: Fall 1,076 → 1,708. Its 2025 school rows sum to 1,708 across 4 schools (3 in 2024), and
the new one is `0202 "Virtual Preparatory Academy of GA @ Jenkins"` in the 2025 bronze. This
is a real source change.

**3c cross-year NULL sweep** (executed): no output. No column is about 100% NULL in some
years and filled in others, and none is NULL in every year. **PASS.**

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| Silent column drops | PASS | `REQUIRED_BRONZE_COLUMNS` guard; only `#RPT_NAME` is dropped explicitly; the 2025 header carries all 7 working columns |
| Era routing correctness | PASS | 2023-2025 → `era_1_2023_2025_rpt_name_sparse`, 2011-2022 → `era_2_2011_2022_dense` (manifest); the more specific signature is checked first |
| Filter logic logged + justified | PASS | only the 52 twins in 2022; guarded, recorded, re-verified |
| Normalization map completeness | PASS | bronze domains over 15 files equal `bronze_values_seen`; `replace_strict` plus the unmapped guard |
| `strict=False` casts | PASS | changes nothing; 0 value mismatches over all cells |
| Dedup keys + tie-break | PASS (no-op) | collision guard first; 0 rows deduped |
| Year extraction | PASS | file name and `LONG_SCHOOL_YEAR` cross-checked; verified for all 15 files |
| §4b masking (5b) | PASS | no masks exist and none are needed |
| Refresh code delta | PASS | data logic unchanged; diff is prose, an era label and one new quality check |

## Required Fixes

Both fixes are LOW, both are in `transform.py`, and neither touches the data. Both claims
predate this refresh; the prose added for 2025 and the revised 2024 is accurate. The topic is
`serve: false`, so the risk is not live today, but this is the text `describe_dataset` and
Data Talk would serve if the topic were exposed.

### Fix 1: The 2011-2022 reconciliation sentence in `limitations` overstates how closely sums match

- **Severity**: LOW
- **Issue**: The served limitations say *"Component sums reconcile to ~0.02% at the
  year-period grand-total level (2011-2022), but per-grade cells drift more: in 2011-2022 a
  published aggregate differs from the sum of its component rows by at most ~0.25% (largest
  residuals are state-agency district 891 … up to 138 students)"*. Both bounds are wrong.
  The grand-total gap reaches about 0.1%. The "at most ~0.25%" bound holds only for state
  cells against summed district rows. A district row against its own school rows can differ
  by far more, and the sentence's own DJJ example is such a case.
- **Evidence** (executed against gold, which re-derives from bronze with 0 mismatches):
  - Grand totals: `(2018,'fall', state 1720412, sum(districts) 1718773, -0.0953%)`,
    `(2018,'spring', 1709996, 1708175, -0.1065%)`; state vs sum(schools)
    `(2022,'fall', 1694450, 1693297, -0.068%)`, `(2021,'spring', -0.0622%)`. That is up to
    about 5x the stated "~0.02%".
  - District vs its own schools, 2011-2020 (no suppression): `(2020,'891','fall','09',
    district 215, schools 77, diff 138, rel 0.6419)`, `(2019,'891','fall','09', 192, 81,
    111, 0.5781)`. That is a 64% gap against "at most ~0.25%". State vs summed districts per
    cell does stay within 0.233% (2018), which is the comparison the 0.25% figure fits.
- **Location**: `_emit_contract_and_readme()` in
  `src/etl/education/gosa/enrollment_by_grade_level/transform.py`, the `limitations=` kwarg
  (sentence starting "Component sums reconcile to ~0.02%").
- **Suggested fix**: Replace it with measured, comparison-specific bounds, e.g. *"In
  2011-2022, year-period grand totals of district rows and of school rows are within about
  0.1% of the state row (at most 0.11%, 2018), and each state (period, grade) cell is
  within about 0.25% of its summed district rows. A district row can differ much more from
  its own school rows: state-agency district 891 (Dept. of Juvenile Justice) publishes
  district rows up to 138 students above the sum of its facility rows (2020 Fall grade 9:
  215 vs 77)."* The rest of the paragraph (2023-2025) is accurate and should stay.

### Fix 2: The `district_code` description says state schools use 7-character 799 codes, which is true only through 2019

- **Severity**: LOW
- **Issue**: The served description says *"3-character zero-padded code for standard
  county/city districts, or 7-character code for state-charter (782 prefix),
  commission-charter (783 prefix), and state school (799 prefix) entities"*. From 2020 the
  state schools appear under one 3-character code, `799` ("State Schools"). The contract's
  own limitations, and the bronze doc's "District-row coverage in 2025" section, list it as
  `799`. The 3-character codes also include the state agency `891` (DJJ), which is not a
  county or city district. The code values are correct and resolve to the dimension; only
  the description of which entities use which code length is off.
- **Evidence**: gold `district_code LIKE '799%'`: `('799', 2020, 2025, 532 rows),
  ('7991893', 2011, 2019), ('7991894', 2011, 2019), ('7991895', 2011, 2019)`. Bronze 7-char
  prefixes per file: 2011-2019 include `'799'`; 2020-2025 only `{'782','783'}` (e.g. 2025
  `{'782': 338, '783': 1192}`). Districts dim: `('799','State Schools','state_school')`,
  `('891','Department Of Juvenile Justice','state_agency')`.
- **Location**: `_emit_contract_and_readme()` in
  `src/etl/education/gosa/enrollment_by_grade_level/transform.py`, the `district_code`
  column `description`.
- **Suggested fix**: e.g. *"GOSA district code (FK to districts dimension): 3-character
  code for standard county/city districts, state agencies (e.g. 891 DJJ) and, from 2020,
  the combined State Schools code 799; 7-character code for state-charter (782 prefix) and
  commission-charter (783 prefix) entities in every year 2011-2025, and for the individual
  state schools (7991893-7991895) in 2011-2019. NULL on state-level aggregate rows (bronze
  sentinel 'ALL')."* This is prose only; `schema_hash` and `version` stay the same.

## NEEDS_JUDGMENT

### Judgment Call 1: The approved gold baseline is now stale and the topic needs re-approval

- **Severity if confirmed**: LOW
- **Suspicion**: None about the data. This is the expected step after a refresh. Current gold
  (`e4e09efd…fce6`) no longer matches `approved_gold_sha256: ff91a42f…6fe6d92` in
  `topic-status.yaml`. `scripts/check_approved_topics.py` will report drift until Shane runs
  `/approve-topic education gosa enrollment_by_grade_level`.
- **Evidence available**: The pre-refresh snapshot hashes exactly to the approved baseline.
  Partitions 2011-2023 and the 2024 `districts`/`states` files are byte-identical to it. The
  only changes are `year=2024/schools.parquet` (−162 / +116 rows, 0 value changes on shared
  keys) and the new `year=2025/` (28,199 rows). Both match bronze cell for cell.
- **Why uncertain**: Approval is Shane's decision and lives in `topic-status.yaml`, which is
  outside this topic and outside a reviewer's scope.
- **Location**: `topic-status.yaml`, entry `education/gosa/enrollment_by_grade_level`
  (`serve: false` stays).
- **If confirmed, suggested fix**: After deciding on Fixes 1-2 (prose only; a re-run keeps
  the same gold bytes), run `/approve-topic education gosa enrollment_by_grade_level`.

## Notes

- **Contract identity**: `version: 1.1.0`;
  `schema_hash: 0a3f9211501ce48472feaa33d39f66a4b455fa176383ce0fc966e4da86e19b6b` (both
  unchanged); `year_range: 2011-2025`; `available_years` adds 2025; `year_gaps: []`.
  `value_coverage` totals are fall 390,215 + spring 390,369 = 780,584, which equals 859,470
  gold rows minus 78,886 NULLs.
- **Prose audit, refresh scope (all accurate)**: the purpose ("2010-11 through 2024-25");
  the 2023-2025 `num_students` description and `null_meaning` (emission rule 0 exceptions;
  district and state rows dense; a district's not-served grade is a NULL row, e.g. Clay
  County 9th-12th); the limitations paragraph for 2023 onward (school-only entity counts and
  lists, shortfall percentages and student counts, per-cell ranges, Carrollton example);
  the quality-check descriptions (700,316 / 78,592 / 78,643 pairs, 210 / 218 / 208
  districts, "minimum is 10 in every suppression-era year", "all 15 years"); `summary` and
  `example_queries` (2025). The only contradictions found are the two older claims in Fixes
  1-2.
- **Revised 2024 file, used as published**: I agree with the bronze-faithful choice. The
  publisher's current file is the authority, and the limitations warn that school rows can
  be missing a grade the district row counts. Some removed cells look like publisher
  omissions (Georgia Connections Academy K-4; the bronze doc gives Vanderlyn ES as an
  example). Restoring them from a superseded copy would mix two releases.
- **`notes=` reaches no served surface**: `write_data_dictionary` accepts `notes` but does not
  use it (`src/utils/metadata.py:313`). The "Year 2024 comes from the publisher's re-issued
  file" note appears only in the transform. This is informational, not a contradiction. If
  the revision should be visible to consumers, one sentence in `limitations` would carry it.
- **Earlier review's findings**: both 2026-09-03 Required Fixes landed. The limitations no
  longer claim "~0.02%" as the overall bound and now name the 2023-onward coverage gap. Both
  monotonicity checks are authored and pass. Judgment Call 1 there (stale `student_count` in
  the bronze doc) is fixed.
- **Fix ownership**: Fixes 1-2 are both in `transform.py` (`_emit_contract_and_readme`).
  Nothing needs a shared helper or a dimension change. The one item outside the topic is
  re-approval (`topic-status.yaml`, Judgment Call 1).
- **Scope**: I wrote only this report. My scratch scripts are in
  `<scratchpad>/ebgl/review/`
  (`bronze_profile.py`, `regress.py`, `recon.py`, `full_trace.py`). I did not re-run the
  transform, and I did not touch gold, the contract, the manifest, bronze, dimensions or R2.

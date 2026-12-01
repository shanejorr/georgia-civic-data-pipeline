# Data Review: attendance_dashboard

**Date**: 2026-10-25
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Refresh review (revised 2025 file + new 2026 file). Gold is a faithful projection of all 9 bronze workbooks: an independent rebuild from raw `dtype=str` reads (my own Subgroup map, geography and `TFS` handling, not the transform's) matches gold row-for-row and cell-for-cell in every year (0 rows only in bronze, 0 only in gold, 0 value differences on all four metrics). Against the pre-refresh snapshot (which hashes to the approved baseline `e775f9c6…`), 2018-2024 are byte-identical, 2025 keeps all 49,001 earlier rows value-identical and adds exactly 1,962 `military_connected` rows (50,963), and 2026 has 50,842 rows. Both refresh decisions are right: the `Grade Bands` rows are exact roll-ups with no dimension key and are correctly excluded and recorded on the manifest, and `Military Connected Students` → `military_connected` matches the label, the platform's alias convention and sibling GaDOE topics. v1 parity **DIFFERS** (`690a98e3…` → `13839f89…`); fully explained by the 2026-06 `student_count` → `num_students` rename and this refresh's additions. One MEDIUM fix (an exact suppression-threshold invariant, `TFS` ⇔ `num_students < 15` in all 9 years, is not authored), one LOW served-prose fix (`military_connected` "has rows from year 2025 only" reads as 2025-only), and one judgment call carried forward unresolved from the 2026-09 review (cross-geography non-additivity of `num_students`).

## Manifest Verification

Preconditions (executed): `transform mtime : 2026-10-25T14:49:31Z` / `manifest gen : 2026-10-25T15:08:56Z` / `validation ts : 2026-10-25T15:10:30Z` / `validation pass : True` / `FRESH` / `read_loss events: 0 (0 unacknowledged)`. `scripts/check_bronze_freshness.py education georgiainsights attendance_dashboard` → `PASS: all 9 bronze file checksums match; no unanalyzed files`. Manifest sections present: `files_processed`, `row_counts`, `categorical_mappings`, `metric_stats` (no `read_loss` / `masked_values` / `reclassified` = zero events).

### Categorical map table

| column | entries | bronze seen | unmapped | status |
|---|---:|---:|---:|---|
| `demographic` | 29 | 29 | 0 | PASS |

`gold_values_produced` (29) equals the contract `enum` (29) exactly (executed: `enum==gold_values_produced: True 29 29`). The three band labels (`Grades K-5`, `Grades 6-8`, `Grades 9-12`) documented in the bronze doc are absent from `bronze_values_seen` because they are filtered before `record_categorical`; they are fully accounted under `filtered_explicit_by_reason: {grade_band_rollup_of_single_grades: 6336}` (3,177 + 3,159). 2a completeness: PASS.

### Full map review (every entry)

| bronze (upper) | gold | correct? |
|---|---|---|
| `ALL` | `all` | yes — the `All Students` sheet total |
| `KINDERGARTEN` | `kindergarten` | yes |
| `GRADE 1` … `GRADE 12` (12 entries) | `grade_1` … `grade_12` | yes — each to its own grade, no off-by-one (the 13 grades sum exactly to `all` at every entity, enforced by `num_students_grade_partition_sums_to_all`) |
| `AMERICAN INDIAN/ALASKAN NATIVE` | `native_american` | yes |
| `ASIAN/PACIFIC ISLANDER` | `asian_pacific_islander` | yes — explicit combined label → combined key (2e) |
| `BLACK` | `black` | yes |
| `HISPANIC` | `hispanic` | yes |
| `MULTI-RACIAL` | `multiracial` | yes |
| `WHITE` | `white` | yes |
| `FEMALE` / `MALE` | `female` / `male` | yes |
| `STUDENT WITH DISABILITIES` | `students_with_disabilities` | yes (singular → plural key) |
| `STUDENT WITHOUT DISABILITIES` | `students_without_disabilities` | yes — the complement, not the flagged group |
| `ECONOMICALLY DISADVANTAGED` | `economically_disadvantaged` | yes — the flagged group |
| `ENGLISH LEARNER` | `english_learners` | yes |
| `HOMELESS` | `homeless` | yes |
| `MIGRANT` | `migrant` | yes |
| `MILITARY CONNECTED STUDENTS` (new) | `military_connected` | yes — see below |

**`military_connected` mapping (vs `military` / `active_duty`).** Correct. The bronze label is literally `Group=Military Connected Students`, `Subgroup=Military Connected Students` (only in `Subgroups`, executed: `military group labels: [('Subgroups', 'Military Connected Students')]`). `src/utils/demographics.py` defines `military_connected` as the broad any-DoD-connected population, `active_duty` as a subset, and `military` as the key for sources that publish one undifferentiated bucket, and already aliases `MILITARY CONNECTED` → `military_connected`. The shared map lacks the trailing-`Students` spelling (executed: `('Military Connected Students', '99999999')` unmatched sentinel without the remap; `('Military Connected', 'military_connected')` with it), so the topic-local `DEMOGRAPHIC_SPELLING_REMAP` is the right minimal fix and `demographic_raw` keeps the bronze label. Cross-topic consistency: GaDOE's Milestones EOG uses the same `Military Connected` label → `military_connected`; its 2025 state share is 38,771 / 1,906,139 = 2.03% of tested students, vs 36,299 / 1,749,935 = 2.07% here — the same identifier. Only one military key is published, so no same-category overlap.

**Grade-band exclusion (vs mapping).** Correct given the current vocabulary. Verified on both new files (executed):
- `Grades K-5: band_rows=1596 n_mismatch=0 band_without_member=0 member_without_band=0 ca_maxdev=0.0008 … band_published_with_member_TFS=18` (2025; 6-8: 877 rows, 35; 9-12: 704 rows, 53). 2026: K-5 1,588 / 17, 6-8 871 / 33, 9-12 700 / 53, all `n_mismatch=0`, `ca_maxdev=0.0008`.
- `grade partition (single grades) mismatches: 0 of 2536 | incl bands mismatches: 2536` (2026: `0 of 2530 | … 2530`) — keeping bands in the `grade` category would break §5a at every entity.
- The demographics dimension's `grade` category is `kindergarten, pre_kindergarten, grade_1..grade_12` — no band keys.
- Information given up: exact band ADAR/ADAttR (days-weighted; a student-weighted mean of grade rates is within 0.0015 on 99.5% / 99.7% of rows, max 0.0090 / 0.0092) and the 106 (2025) / 103 (2026) band rows whose rates are published while a member grade is `TFS`. Small, two years only, on a `serve: false` topic; mapping would need new canonical keys, a dimension rebuild and a `non_additive` declaration. Exclusion with a manifest record is the proportionate choice.

### 2e Asian / Pacific Islander (Risk 1)

PASS — combined convention from an explicit bronze label. `grep` finds only the combined `Asian/Pacific Islander` label in the bronze doc (no separate Asian, Pacific Islander or Native Hawaiian label). Math test (executed, positive evidence): `num_students: year=2026 total=1712192 race_sum=1712192 ratio=1.0000 -> CONFLATED` — the six buckets present are `['asian_pacific_islander', 'black', 'hispanic', 'multiracial', 'native_american', 'white']`, and gold already uses the combined key, so this is the expected outcome, not a fix.

### 2f Mutual exclusivity (Risk 6)

PASS — single convention. Gold categories (executed): race = 6 buckets with `asian_pacific_islander` only (no `asian` / `pacific_islander`); military = `['military_connected']` only; grade = 13 single grades, no bands.

### Row-count reconciliation

| year | bronze | filtered (grade bands) | gold | expansion | assessment |
|---|---:|---:|---:|---:|---|
| 2018 | 47,870 | 0 | 47,870 | 1.000 | 1:1 |
| 2019 | 47,953 | 0 | 47,953 | 1.000 | 1:1 |
| 2020 | 47,970 | 0 | 47,970 | 1.000 | 1:1 |
| 2021 | 48,073 | 0 | 48,073 | 1.000 | 1:1 |
| 2022 | 48,398 | 0 | 48,398 | 1.000 | 1:1 |
| 2023 | 48,623 | 0 | 48,623 | 1.000 | 1:1 |
| 2024 | 48,948 | 0 | 48,948 | 1.000 | 1:1 |
| 2025 | 54,140 | 3,177 | 50,963 | 0.941 | = 49,001 earlier rows + 1,962 military |
| 2026 | 54,001 | 3,159 | 50,842 | 0.942 | 2,530 + 14,139 + 34,173 |

My raw per-sheet reads reproduce the bronze doc's counts exactly (2025: `All Students` 2,536, `Grade Level` 17,320, `Subgroups` 34,284; 2026: 2,530 / 17,298 / 34,173). Actual parquet rows: 439,640 = manifest `total_gold`. The only drop is the documented band filter; no dedup losses.

## Column Coverage

| bronze column | gold column | status |
|---|---|---|
| `School \nYear` | `year` | MAPPED (sheet value == filename year, asserted in every year) |
| `System \nID` | `district_code` | MAPPED (`All` → NULL; zfill(3); 247 distinct codes: 182 3-digit, 65 7-digit, no non-digit) |
| `System Name` | — | CORRECTLY EXCLUDED (districts dimension) |
| `School \nID` | `school_code` | MAPPED (`All` → NULL; zfill(4); 489 distinct: 270 3-digit, 219 4-digit) |
| `School Name` | — | CORRECTLY EXCLUDED (schools dimension) |
| `Group` | — | CORRECTLY EXCLUDED (read only to find `Grade Bands`; implied by `demographic`) |
| `Subgroup` | `demographic` | MAPPED |
| `Total \nStudents` | `num_students` | MAPPED |
| `Chronically Absent \n(10% or more)` | `chronically_absent_rate` | MAPPED |
| `Average Daily Absenteeism Rate` | `average_daily_absenteeism_rate` | MAPPED |
| `Average Daily Attendance Rate` | `average_daily_attendance_rate` | MAPPED |

The new files keep the identical 11 headers (my reader asserts the exact header list per sheet in all 27 combinations). No fabricated gold column. `COLUMN_RENAME` has no typos (the full-compare would have shown a 100%-NULL column).

**Contract prose fidelity** (purpose, `limitations`, `null_semantics`, column descriptions vs the bronze doc): year range "2017-18 … through 2025-26 … 9 files, no gap years" — agrees; 0-1 scale — agrees; `TFS` only marker, all-or-nothing — agrees; combined race bucket — agrees; band exclusion "each is the sum of single grades … add the member grades' num_students for a band enrollment" — agrees (exact for enrollment). One ambiguity, `military_connected` "has rows from year 2025 only" — Fix 2.

## Value-Level Spot Checks

All traces quote the raw bronze cell strings (`dtype=str`, no `na_values`) with sheet and Excel row number. Every trace: **MATCH**.

### 4a Extreme-row traces (2025, 2026)

| trace | bronze (file, sheet, row: values) | gold | verdict |
|---|---|---|---|
| 2025 max `num_students` | 2025 `All Students` r2: `SysID=All SchID=All Subgroup=All Total=1749935 CA=0.195 ADAR=0.065 ADAttR=0.935` | `(NULL,NULL,all) 1749935, 0.195, 0.065, 0.935` | MATCH |
| 2025 min `num_students` | 2025 `Subgroups` r34230: `759 / 111 Worth County ES, American Indian/Alaskan Native, Total=1, CA=TFS ADAR=TFS ADAttR=TFS` | `(759,0111,native_american) 1, NULL, NULL, NULL` | MATCH |
| 2025 max CA (1.0, 4 rows) | `Subgroups` r29869: `7820108 / All, American Indian/Alaskan Native, Total=20 CA=1 ADAR=0.606 ADAttR=0.394` | `(7820108,NULL,native_american) 20, 1.0, 0.606, 0.394` | MATCH |
| 2025 min CA (0.0) | `Subgroups` r34180: `758 / 275, Hispanic, Total=17 CA=0 ADAR=0.024 ADAttR=0.976` | `(758,0275,hispanic) 17, 0.0, 0.024, 0.976` | MATCH |
| 2025 max ADAR / min ADAttR | `Grade Level` r14534: `7820613 / All, Grade 9, Total=209 CA=0.919 ADAR=0.651 ADAttR=0.349`; r14539 same at school `613` | `(7820613,NULL,grade_9)` and `(7820613,0613,grade_9)` both `209, 0.919, 0.651, 0.349` | MATCH |
| 2025 min ADAR / max ADAttR | `Subgroups` r32087: `741 / 207, White, Total=22 CA=0 ADAR=0 ADAttR=1`; `All Students` r205: `611 / 1311 VIP Academy, Total=468 CA=0 ADAR=0 ADAttR=1` | `(741,0207,white) 22, 0.0, 0.0, 1.0`; `(611,1311,all) 468, 0.0, 0.0, 1.0` | MATCH |
| 2026 max `num_students` | 2026 `All Students` r2: `All/All, All, Total=1712192 CA=0.177 ADAR=0.061 ADAttR=0.939` | `(NULL,NULL,all) 1712192, 0.177, 0.061, 0.939` | MATCH |
| 2026 min `num_students` | `Subgroups` r34173: `759 / 196, Homeless, Total=1, CA=TFS ×3` | `(759,0196,homeless) 1, NULL×3` | MATCH |
| 2026 max CA (1.0, 2 rows) | `Subgroups` r29771: `7820108 / All, Asian/Pacific Islander, Total=25 CA=1 ADAR=0.571 ADAttR=0.429` | `(7820108,NULL,asian_pacific_islander) 25, 1.0, 0.571, 0.429` | MATCH |
| 2026 min CA | `Subgroups` r34129: `759 / 111, English Learner, Total=15 CA=0 ADAR=0.024 ADAttR=0.976` | `(759,0111,english_learners) 15, 0.0, 0.024, 0.976` | MATCH |
| 2026 max ADAR / min ADAttR | `Grade Level` r14624: `7820108 / All, Grade 11, Total=859 CA=0.983 ADAR=0.58 ADAttR=0.42`; r14629 same at school `108` | `(7820108,NULL,grade_11)` / `(7820108,0108,grade_11)` `859, 0.983, 0.58, 0.42` | MATCH |
| 2026 min ADAR / max ADAttR | `Subgroups` r31997: `741 / 207, Student without Disabilities, Total=42 CA=0 ADAR=0 ADAttR=1`; `All Students` r318: `622 / 112 KidsPeace, Total=90, 0/0/1` | `(741,0207,students_without_disabilities) 42, 0.0, 0.0, 1.0`; `(622,0112,all) 90, 0.0, 0.0, 1.0` | MATCH |
| military max CA, 2025 | `Subgroups` r29647: `7820618 / All, Military Connected Students, Total=27 CA=0.815 ADAR=0.351 ADAttR=0.649` | `(7820618,NULL,military_connected) 27, 0.815, 0.351, 0.649` | MATCH |
| military max CA, 2026 | `Subgroups` r18126: `667 / 5550 Duluth HS, Military Connected Students, Total=33 CA=0.515 ADAR=0.112 ADAttR=0.888` | `(667,5550,military_connected) 33, 0.515, 0.112, 0.888` | MATCH |
| military state, 2025 / 2026 | `Subgroups` r16: `Total=36299 CA=0.137 ADAR=0.054 ADAttR=0.946` / r16: `Total=34740 CA=0.123 ADAR=0.052 ADAttR=0.948` | `(NULL,NULL,military_connected)` same values both years | MATCH |

These are a sample; the full independent rebuild (`rv_full_compare.py`) compared every row: `2025: expected=50963 gold=50963 only_bronze=0 only_gold=0 value_diffs={'num_students': 0, 'chronically_absent_rate': 0, 'average_daily_absenteeism_rate': 0, 'average_daily_attendance_rate': 0}`; `2026: expected=50842 gold=50842 only_bronze=0 only_gold=0 value_diffs={… all 0}`; the same zero-difference line for each of 2018-2024.

### 4b Ordinary traces (one district, one school, the state, one charter; both new years)

- **District 667 Gwinnett, 2026**: `All Students` r1304 `Total=185171 CA=0.15 ADAR=0.054 ADAttR=0.946` → `(667,NULL,all) 185171, 0.15, 0.054, 0.946`; `Grade Level` r8583 `Grade 5, 14196, 0.084, 0.04, 0.96` → `grade_5` identical; `Subgroups` r17572 `Hispanic, 66969, 0.195, 0.065, 0.935` → `hispanic` identical; r17581 `Military Connected Students, 2634, 0.129, 0.051, 0.949` → `military_connected` identical. 2025 equivalents (r1306, r8620, r17631, r17640) also MATCH.
- **School 781/101 Marietta HS, 2026**: `All` r1764 `2611, 0.334, 0.098, 0.902`; `Grade 12` r11555 `581, 0.399, 0.115, 0.885`; `Female` r24002 `1325, 0.342, 0.097, 0.903`; `Student with Disabilities` r24011 `315, 0.432, 0.121, 0.879`; `English Learner` r24013 `469, 0.394, 0.106, 0.894` → gold `(781,0101,…)` identical on every row (school code zero-padded `101` → `0101`). 2025 rows (incl. the bronze-doc sample `Female 1330 0.379 0.110 0.890`) MATCH.
- **State, 2026**: `Kindergarten` (`Grade Level` r5) `119227, 0.18, 0.062, 0.938`; `Asian/Pacific Islander` (`Subgroups` r5) `94684, 0.076, 0.039, 0.961`; `Economically Disadvantaged` (r10) `1249303, 0.207, 0.068, 0.932` → gold state rows identical.
- **New 7-digit charter + 3-digit school, 2026**: `All Students`: `7820622 / 622 Cherokee Classical Academy School, Total=576 CA=0.087 ADAR=0.043 ADAttR=0.957` → `(2026, '7820622', '0622', 'all', 576, 0.087, 0.043, 0.957)`.
- **Earlier years**: the full rebuild shows 0 differences in 2018-2024, and those partitions are byte-identical to the approved snapshot (regression check, below).

### Band exclusion traces

`2026 'Grade Level' rows 2-4: Group=Grade Bands Subgroup=Grades K-5 Total=760379 CA=0.135 …; Grades 6-8 398692 0.16; Grades 9-12 553121 0.246` — absent from gold (no band key), while the gold state single grades K..5 sum to `760379` with enrollment-weighted CA `0.1349` (published band 0.135). 2025: band `778386 / 0.153` vs gold K..5 sum `778386`, weighted CA `0.1525`.

### 4c Sentinel year-attribution (Risk 3)

N/A. The only year sources are the filename and the single-valued `School \nYear` column; no year is parsed from any other string (grep of transform.py finds only prose/config literals). My rebuild asserts `school_year == filename year` in all 9 files.

### 4d Aggregate rows (from bronze → feasibility screen)

- District vs its schools, `all` slice: Σ school / district `num_students` 2025 min 1.000, median 1.000, p99 1.062, max 1.077 (`891`: 237 vs 220); 2026 1.000 / 1.000 / 1.054 / 1.069 (`721`: 31,000 vs 29,004). District never below its largest school in the `all` slice in any year (executed: `[]`). |enrollment-weighted school CA − district CA|: 2026 median 0.0003, p99 0.0119, max 0.0193.
- All district × demographic rows: district below its largest school in 16 / 18 / 15 rows (2024 / 2025 / 2026), the same small-gap grade/subgroup pattern the 2026-09 review documented; no impossibly-low aggregates, no swaps.
- State vs Σ districts: 1.0063-1.0475 (2025), 1.0076-1.0488 (2026); `all` 2026: 1,712,192 vs 1,768,678 (1.033); `military_connected` 2026: 34,740 vs 35,005 (1.0076).
- Source-reproduced (full-compare 0 diffs), so not a transform defect; the unstated non-additivity stays open as Judgment Call 1.

### 4e Dedup tie-break (Risk 5)

N/A — one workbook per year, no overlapping years; the revised 2025 workbook replaced the earlier copy (one 2025 file in bronze; checksum gate PASS). The collision guard runs before the defensive dedup, and gold row counts equal the bronze counts minus the band filter exactly.

### 4f Suppression semantics

`TFS` is the only marker in all 27 file/sheet combinations, with 0 empty cells and 0 other non-numerics (executed per year/column, e.g. `2026 ca: TFS=8086 empty=0 other_nonnumeric=0`; `partial=0`). Traces, one per sheet: 2026 `All Students` r111 `604 / 183, Total=3, CA=TFS ADAR=TFS ADAttR=TFS` → `(604,0183,all) 3, NULL×3`; `Grade Level` r755 `604 / All, Grade 10, Total=14, TFS×3` → `(604,NULL,grade_10) 14, NULL×3`; `Subgroups` r19 `601 / All, American Indian/Alaskan Native, Total=2, TFS×3` → NULL×3; military `Subgroups` r31 `601 / All, Total=2, TFS×3` → `(601,NULL,military_connected) 2, NULL×3`. NULL counts: 2025 raw `TFS` 8,135 − 33 band cells = 8,102 = gold NULLs per rate column; 2026 8,086 − 26 = 8,060 = gold — confirming the claimed 8,102 / 8,060. Threshold: in every year, every NULL-rate row has `num_students` ≤ 14 and every published row ≥ 15 (Fix 1).

## Validation Cross-Read

`_validation.json`: `passed: true`, 24 pass / 0 fail / 0 warning, including `contract_parquet_schema` (27 files), `grain_uniqueness`, `contract_quality_sql` (`All 14 contract quality checks pass`), `foreign_keys` (`district_code -> districts: all 247 keys resolve`, `school_code -> schools: all 2416 keys resolve`, `demographic -> demographics: all 29 keys resolve`), and `null_rate_spikes` pass. The 2025 null-rate rise (0.137 → 0.159) is fully explained by the new `military_connected` rows (1,352 of 1,962 `TFS`): without them 6,750 / 49,001 = 0.138.

- **schema_hash**: `4b379ac610234c777b534ff24fbd947e5fdc4a1f89437d4e5cc555db38753f5c` (was `0f128503…`); version 1.0.0 → 1.1.0, correct for a new enum value (minor).
- **5b §4b masking audit**: N/A — no `_null_*` helpers, no `masked_values` section; every value is within its unit's scale.
- **5c §15b coverage**: the authored checks cover the four partitions, the new special-population subset bound, the complement, all-or-nothing suppression and never-null `num_students`. The new `num_students_special_population_within_all` SQL is right (MAX of the five no-complement populations vs the entity's `all`; also fails when no `all` row exists) and passes. Its "0 violations" claim is verified: bronze `military rows=1962 no_all_row=0 exceeds_all=0` (2026: 1,942, 0, 0). Missing: the exact suppression threshold — Fix 1.
- **Quality-check prose**: "0 of 22,614 entities differ" = 20,084 (2018-2025) + 2,530 (2026) entity-years — correct.
- **5d v1 parity** (executed verbatim):

```
DIFFERS from v1
  v1:  690a98e3133cf90eae81413ac781d8e9f719e5ddc2044aa074043f8c212be65c
  now: 13839f896ebec299df188a2c198ade7d8038acb18551c630bd7533e72fade884
```

  Explained in two steps: (1) commit `38f21e24` (2026-06-24, pure rename `student_count` → `num_students`) moved the hash to the approved baseline `e775f9c6…` (documented by the 2026-09 Claude and Kimi reviews); the pre-refresh snapshot hashes to exactly that value (executed: `snapshot hash: e775f9c6e19b35ce94864ebeea76649c705d86bdf2133169aa0c89eac6824390`). (2) This refresh: 2018-2024 partitions byte-identical to the snapshot; 2025 partitions differ only by the 1,962 added `military_connected` rows (all 49,001 earlier rows value-identical); the `year=2026` partition is new. No unexplained difference. Re-approval will need a new baseline.

### Regression vs the pre-refresh snapshot (executed)

SHA-256 per parquet file: the script prints a file only when its bytes differ; for 2018-2024 it printed none (all 21 files byte-identical), and for 2025 it printed `schools / districts / states bytes differ`. Row-level comparison:

```
2025 old=49001 new=50963 old_rows_missing_in_new=0 value_diffs={'num_students': 0, 'chronically_absent_rate': 0, 'average_daily_absenteeism_rate': 0, 'average_daily_attendance_rate': 0} added=1962 added_demographics=[('military_connected', 1962)]
```

Parquet schema identical before and after.

## Cross-Era Consistency

Single era (2018-2026, identical 11 headers in all 27 file/sheet combinations). No overlap years. 3c cross-year NULL sweep: no flags (no column ~100% NULL in any year). 3d state-level continuity: no >10x jump in any metric/demographic and no `num_students` shift outside 0.7-1.4x in any adjacent year pair; 2025 → 2026 `num_students` ratios range 0.915 (`homeless`) to 1.054 (`native_american`); state chronic absenteeism continues its post-2022 decline (0.213 → 0.195 → 0.177). Demographic count per year: 28 (2018-2024), 29 (2025-2026). 2026 entity churn verified as stated in the bronze doc: 8 new school codes (incl. `601/277`, `669/395`, `697/295`, four charter schools), 16 gone (incl. `697/179`, `786/100`), new systems `7820622, 7830650, 7830651, 7830652`, gone `7830642, 7830647`; every system with school rows has a district row in both years; all codes resolve in the dimensions (FK pass).

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| Silent column drops | PASS | `_require_columns` on all 8 renamed + 3 bronze-only columns; drops are dimension attributes / `Group` |
| Era routing | PASS | single era; identical headers verified in all 27 sheets |
| Filter logic logged + justified | PASS | `_drop_grade_band_rows`: logged, `record_filtered(…, "grade_band_rollup_of_single_grades")`, raises on any unknown label under `Grade Bands`; a band label under any other `Group` would hit the unmapped guard |
| Normalization map completeness | PASS | 29 kept labels + 3 excluded = the 32 documented `Subgroup` labels; remap is exact-match (a respelled label falls to the unmapped sentinel and raises) |
| `strict=False` casts | PASS (guard gap) | 0 non-`TFS` non-numerics anywhere today; a future marker on all three rates would NULL silently and pass `rate_suppression_all_or_nothing` — the Fix 1 threshold check closes this |
| Dedup keys + tie-break | PASS | collision guard first; no duplicates exist |
| Year extraction | PASS | filename year cross-checked against the sheet's single `School Year` value |
| §4b masking (5b) | N/A | no masks |

## Required Fixes

### Fix 1: Author the exact suppression threshold (`TFS` ⇔ `num_students < 15`) as a contract quality check
- **Severity**: MEDIUM
- **Issue**: In every one of the 9 files, the three rates are `TFS` (NULL in gold) on exactly the rows with fewer than 15 students and published on every row with 15 or more. This is an exact structural invariant the contract does not enforce, and the served `null_meaning` says only "Suppressed by GaDOE (`TFS` — Too Few Students)" without the cut. Unenforced, a future file in which a published cell arrives blank or with a new marker in all three rate columns would be NULLed silently by `na_values=SUPPRESSION_VALUES` / `strict=False` and pass every current check (all-or-nothing included).
- **Evidence**: Executed over gold (= bronze, per the full compare), per year 2018-2026: `max_n_null = 14`, `min_n_pub = 15`, `null_ge15 = 0`, `pub_lt15 = 0` in all 9 years. Bronze 2025/2026: `military … max_n_TFS=14 min_n_published=15`; `TFS threshold: max n among TFS 14 | min n among published 15`. The proposed SQL run with DuckDB over current gold returns `0`; the same query with threshold 14 returns `2265` (the cut is sharp). The bronze doc records the threshold only for the new files ("every `TFS` row has `Total Students` ≤ 14 and every published row has `Total Students` ≥ 15").
- **Location**: `_emit_contract_and_readme` (`quality_checks=` and the three rate columns' `null_meaning`) in transform.py
- **Suggested fix**: Add `{"name": "rate_suppressed_iff_fewer_than_15_students", "dimension": "consistency", "description": "The three rates are NULL (TFS) exactly when num_students is below 15 and populated whenever it is 15 or more. Verified on all 9 bronze files: 0 exceptions.", "query": "SELECT COUNT(*) FROM {object} WHERE (chronically_absent_rate IS NULL) <> (num_students < 15)", "mustBe": 0}`, and extend each rate's `null_meaning` with "In every file, exactly the rows with fewer than 15 students." Prose and quality checks are outside `schema_hash` (no version bump).

### Fix 2: Reword the `military_connected` coverage sentence in the `demographic` description
- **Severity**: LOW
- **Issue**: The served `demographic` description says "`military_connected` (bronze `Military Connected Students`) has rows from year 2025 only", which reads as "only in year 2025". The value has rows in 2025 and 2026 (and will continue), so a narrator grounding on this sentence could say military-connected data exists for 2025 alone.
- **Evidence**: Gold: `military rows by year: [(2025, 1962, 610), (2026, 1942, 607)]` (rows, published); contract `value_coverage`: `military_connected first_year: 2025 last_year: 2026`. The purpose field states it correctly ("and — from year 2025 — military-connected students").
- **Location**: `_emit_contract_and_readme`, `demographic` column `description`
- **Suggested fix**: "… has rows from year 2025 on (none in 2018-2024) and, like `homeless`, no complement row." Prose only, no version bump.

## NEEDS_JUDGMENT

### Judgment Call 1: `num_students` is not additive across geography levels — served prose still does not say so (carried forward, unresolved)
- **Severity if confirmed**: LOW
- **Suspicion**: Raised by the 2026-09 Claude and Kimi reviews and deferred by the fix loop (the contract's `num_students` description and `limitations` are unchanged). The source counts a mobile student at each school / district attended but once at the parent, so school rows sum to more than the district row and district rows to ~3-5% more than the state row. A consumer summing children will overstate enrollment. The refresh does not change the pattern; it holds on 2026 and on the new `military_connected` rows. Not introduced by the refresh.
- **Evidence available**: 2026 `all`: state 1,712,192 vs Σ districts 1,768,678 (1.033); Σ school / district up to 1.069 (`721`: 31,000 vs 29,004); district × demographic rows below the largest school: 15 (2026), 18 (2025), 16 (2024); `military_connected` 2026: state 34,740 vs Σ districts 35,005. All values reproduce bronze exactly (full compare: 0 diffs). The `Read Me` sheet (unchanged in 2024, 2025, 2026) defines the three rates but never `Total Students`, so the counting rule cannot be confirmed from the source.
- **Why uncertain**: It is a documentation choice on a `serve: false` topic, not a value error; the counting rule is inferred from the data, not documented by GaDOE.
- **Location**: `_emit_contract_and_readme` — `num_students` description / `limitations=` kwarg
- **If confirmed, suggested fix**: Add to the `num_students` description: "Counts are published per entity and are not additive across levels: school rows sum to slightly more than their district row and district rows to about 3-5% more than the state row (students enrolled at more than one school or district during the year appear at each). Use the published parent row rather than summing children." Optionally author the directional check that holds in all 9 years for the `all` slice: district `num_students` ≥ its largest school's.

## Notes

- **Scope**: refresh review; value traces and categorical checks focus on 2026 and the 2025 revision, with a full-population independent rebuild of every year and a byte-level regression check of 2018-2024 against the approved snapshot.
- **Claims in the bronze doc's "Row-content additions (2025 revised, 2026)" section — each verified independently**: band row counts 3,177 / 3,159 ✓; band `Total Students` = sum of member grades at every entity (0 mismatches) ✓; band ⇔ member existence (0 either way) ✓; chronic rate within 0.0008 ✓; ADAR max deviation 0.009 ✓ (0.0090 / 0.0092; "98% within 0.0015" is conservative — actual 99.5% / 99.7%); band-inclusive partition fails at every entity ✓; 106 / 103 informative band rows ✓; military 1,962 / 1,942 rows, 1,352 / 1,335 `TFS` (68.9% / 68.7%), never > `All`, always with an `All` row ✓; state rows 36,299 / 1,749,935 and 34,740 / 1,712,192 ✓; earlier 49,001 rows unchanged ✓; 2026 churn ✓; per-family means in the statistics table ✓; NULL counts 8,102 / 8,060 ✓.
- **Contract prose on the two decisions**: accurate apart from Fix 2. Optional improvement, not a finding: the purpose could add that a band's chronic rate is the enrollment-weighted mean of its grades' rates (within 0.001), while its daily rates are weighted by enrolled days, which the table does not publish.
- **Bronze doc nit (not edited; this skill writes only this report)**: Categorical Columns → "Asian / Pacific Islander check" says "Five of the six race buckets are present" and then lists six; all six are present.
- **Dimension side note (not this topic's defect)**: the 8 schools new in 2026 resolve in the schools dimension but carry `active = false`, because the NCES CCD snapshot is SY 2024-25.
- **Environment**: `scripts/check_contracts.py` fails locally for every contract (old datacontract-cli vs apiVersion v3.2.0); not counted.
- **Scratch scripts** (all read-only): `<scratchpad>/ad/rv_bronze_cache.py`, `rv_full_compare.py`, `rv_regression.py`, `rv_bands_military.py`, `rv_continuity.py`, `rv_traces.py`, `rv_entities.py`, `rv_misc.py`, `rv_readme.py` in the same directory.

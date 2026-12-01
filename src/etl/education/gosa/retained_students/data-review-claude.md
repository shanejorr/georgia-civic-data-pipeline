# Data Review: retained_students

**Date**: 2026-10-25
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Values are accurate. This is the 2026-10 refresh review (2025 file added, 2024 file
re-issued). An independent re-implementation of the tidy-era transform over
`retained_students_2025.csv` reproduces all 22,572 gold 2025 rows with **0** cell
mismatches in `num_retained`, `num_students` and `pct_of_retained_cohort`. The
regression check against the pre-refresh snapshot finds all 63 pre-existing parquet files
(2004-2024 × 3 detail levels) **byte-identical**, so the re-issued 2024 bronze changed
nothing in gold, as expected. **v1 parity: DIFFERS, fully explained**: the 2026-07 column
rename already moved gold off the v1 hash to the approved baseline `752dc382…`. The
pre-refresh snapshot hashes to exactly that baseline, and the only change since is the
three added `year=2025` files. All four known 2025 issues check out: the
missing-district-row limitation is accurate in every year it names, no rows are keyed
under 782/783, there are no School-labeled `ALL` rows, and the three 72-78% alternative
charter high schools match bronze. The two Required Fixes are LOW. Both ask for contract
quality checks that would make known-issue (b) and the parent-vs-child feasibility screen
enforceable at the next refresh. Neither is a value error.

## Manifest Verification

### Categorical map table

| Column | Entries | Bronze values seen | Unmapped | Status |
|---|---|---|---|---|
| `demographic` | 9 | 10 (`American Indian`, `Asian/Pacific Islander`, `Black`, `Female`, `Hispanic`, `Male`, `MultiRacial`, `Multiracial`, `White`, `all`) | 0 | PASS |
| `detail_level` | 3 | 3 (`District`, `School`, `State`) | 0 | PASS (not a gold column; drives the export split) |

`gold_values_produced` for `demographic` is exactly the contract `enum` (9 values:
`all, asian_pacific_islander, black, female, hispanic, male, multiracial,
native_american, white`) (2c PASS). `unmapped_count = 0` for both (2d PASS).
Completeness (2a): every demographic label in the structure doc (tidy `Asians`,
`American Indian`, `Black`, `Hispanic`, `MultiRacial`, `White`, `Male`, `Female`; wide
`Asian`/`Multiracial` spellings; wide_v1 letter codes via `WIDE_V1_DEMO_LABELS`) is
represented. `bronze_values_seen` records post-remap labels, so `Asians`/`Asian` show as
`Asian/Pacific Islander`. The 2025 file has the same 26 columns as 2023/2024 (manifest
`files_processed`, era `tidy_era1_2023_2025`), so no new label could appear.

### 2b: every map entry verified semantically

`demographic`:

| Bronze key → gold value | Correct? |
|---|---|
| `ALL` → `all` | YES. A synthetic row carrying `Total_Retained` and `Total_Enrolled`. 2025 state: bronze `Total_Retained=40740`, `Total_Enrolled=1695288.00` → gold `all` 40740 / 1695288. |
| `ASIAN/PACIFIC ISLANDER` → `asian_pacific_islander` | YES. `_raw_demographic_label()` rewrites bare `Asians`/`Asian` before normalization. The math test (2e) proves the bucket is the combined one. 2025 state: `Number_of_Asians=810`, `Percentage_of_Asians=2` → 810 / 0.02. |
| `BLACK` → `black` | YES. 2025 state `Number_of_Black=17264`, `Percentage_of_Black=42` → 17264 / 0.42. |
| `HISPANIC` → `hispanic` | YES. 2025 state `9842` / `24` → 9842 / 0.24. |
| `WHITE` → `white` | YES. 2025 state `10989` / `27` → 10989 / 0.27. |
| `MULTIRACIAL` → `multiracial` | YES. Both the `MultiRacial` (tidy) and `Multiracial` (wide) spellings land here. 2025 state `1724` / `4` → 1724 / 0.04. |
| `AMERICAN INDIAN` → `native_american` | YES. This is the global dimension's key. 2025 state `Number_of_American_Indian=111`, `Percentage_of_American_Indian=TFS` → 111 / NULL. |
| `MALE` → `male` | YES. 2025 state `23884` / `59` → 23884 / 0.59. |
| `FEMALE` → `female` | YES. 2025 state `16856` / `41` → 16856 / 0.41. |

`detail_level`: `State`→`state`, `District`→`district`, `School`→`school`. YES. 2025
bronze: `District` 208, `School` 2,299, `State` 1 → gold `districts.parquet` 1,872 rows
(208×9), `schools.parquet` 20,691 (2,299×9), `states.parquet` 9.

### 2e: Asian / Pacific Islander (Risk 1)

`grep` for a Pacific Islander / NHPI label in the structure doc matches only the
documentation of the combined convention ("NO era contains `Pacific Islander` as a
separate category"). Executed math test (latest year):

```
Race buckets present: ['asian_pacific_islander', 'black', 'hispanic', 'multiracial', 'native_american', 'white']
num_retained: year=2025 total=40740 race_sum=40740 ratio=1.0000 -> CONFLATED
```

Gold already emits `asian_pacific_islander` from the explicit remap, so this
"CONFLATED" ratio is the *positive* evidence for the combined-bucket convention. **PASS.**
(2025 bronze state row: 810 + 111 + 17,264 + 9,842 + 1,724 + 10,989 = 40,740.)

### 2f: Mutual exclusivity (Risk 6)

`asian` and `pacific_islander` are never produced. Only the combined key is emitted.
**PASS: single convention.**

### Row-count reconciliation

| Year | Bronze | Filtered (explicit) | Gold | Expansion |
|---|---|---|---|---|
| 2004-2009 | 1,996 / 2,254 / 2,285 / 2,346 / 2,392 / 2,415 | 0 | ×9 each | 9.0 |
| 2010 | 2,506 | 54 (1 malformed + 53 duplicate `SysSchoolid`) | 22,068 = 2,452×9 | 8.81 |
| 2011-2024 | 2,475 … 2,518 | 0 | ×9 each | 9.0 |
| **2025** | **2,508** | **0** | **22,572 = 2,508×9** | **9.0** |

Manifest `total_gold` = 481,131. That equals the summed parquet rows (481,131) (3b PASS).
The 2025 bronze count (2,508 = 2,299 School + 208 District + 1 State) matches the
structure doc exactly. 2025 gold by detail level: districts 1,872, schools 20,691, states 9.
`read_loss` is absent from the manifest (zero events).

## Column Coverage

The 2025 file's 26 columns are identical, in name and order, to the 2023/2024 era-1 files
(verified against manifest `files_processed`). Coverage is unchanged from the approved
review.

| Bronze column (era 1) | Gold column | Status |
|---|---|---|
| `School_Year` | `year` (cross-checked vs filename) | MAPPED |
| `Data_Reporting_Level` | drives `schools/districts/states.parquet` | CORRECTLY EXCLUDED (detail level) |
| `School_District_Code` | `district_code` (`ALL`→NULL, zfill(3)) | MAPPED |
| `School_Code` | `school_code` (`ALL`→NULL, zfill(4)) | MAPPED |
| `School_District_Name`, `School_Name` | dimension attributes | CORRECTLY EXCLUDED |
| `Grades_Served` | none | CORRECTLY EXCLUDED (not a metric; the only column that changed in the re-issued 2024 file) |
| `#RPT_NAME` | none | CORRECTLY EXCLUDED (constant `Retained K-12`, guarded: 2025 values `['Retained K-12']`) |
| `Total_Enrolled` | `num_students` on `all` | MAPPED |
| `Total_Retained` | `num_retained` on `all` | MAPPED |
| `Number_of_{8 demos}` | `num_retained` per demographic | MAPPED |
| `Percentage_of_{8 demos}` | `pct_of_retained_cohort` per demographic (÷100) | MAPPED |

No gold column lacks a bronze source. Rename-map check: the era-1 path renames
`_`→` ` and hits every `required` column. The guard `_require_columns` would raise on a
miss, and the 2025 run passed it. **Contract prose fidelity (2025-specific claims):** the
claims checked against bronze or gold were "2003-04 … through 2024-25 … 22 files",
"`TFS` (2021-2025)", "whole-percent precision in 2011-2025", "`num_students` … 2011 and
2013-2025", "1-10 schools a year [above 50%]; up to 87% in 2024, and 72-78% at three
alternative state-charter high schools in 2025", and the missing-district-row limitation
(see known issue (a) below). No contradictions.

## Value-Level Spot Checks

### Full 2025 reconciliation (independent re-implementation)

`trace_2025.py` (read with plain `pl.read_csv(infer_schema_length=0)`, no project code)
rebuilds the expected gold from bronze and joins on (detail, district_code, school_code,
demographic). Output:

```
anti exp-gold: 0 anti gold-exp: 0
cell mismatches num_retained: 0
cell mismatches num_students: 0
cell mismatches pct_of_retained_cohort: 0
gold states with non-null geo: 0
gold districts with non-null school_code: 0
gold schools with null keys: 0
```

Bronze facts from the same run: 0 null cells. The only non-numeric metric value is
`TFS`, found in 17 of 18 metric columns (`Total_Enrolled` has none). There are no
whitespace-padded keys and no duplicate (level, district, school) keys. District codes
are 3-digit (2,428 rows) or 7-digit (80 rows). The 2025 per-column `TFS` counts match the
structure doc exactly (e.g. `Total_Retained` 1,646; `Number_of_American_Indian` 2,506;
`Percentage_of_American_Indian` 2,507).

### 4a: extreme-row traces (2025)

| Metric / extreme | Bronze (quoted) | Gold | Verdict |
|---|---|---|---|
| `num_retained` max | `State | ALL | ALL | … | Total_Retained=40740` | states `all` 40,740 | MATCH |
| `num_retained` min | `District | 614 | ALL | … Number_of_Male=10` (threshold floor) | districts 614 `male` 10 | MATCH (via full reconciliation) |
| `num_students` max | `State | … | Total_Enrolled=1695288.00` | 1,695,288 | MATCH (float string → Int64) |
| `num_students` min | `School | 646 | 0205 | Dooly County Prep Academy | Total_Enrolled=1.00000000 | Total_Retained=TFS` | schools 646/0205 `all`: num_students 1, num_retained NULL | MATCH (tiny program, preserved) |
| `pct_of_retained_cohort` max | `District | 670 | ALL | … Total_Retained=16 | Number_of_Black=16 | Percentage_of_Black=100` | 670 `black` 16 / 1.0 | MATCH |
| `pct_of_retained_cohort` max | `School | 611 | 0104 | Burdell Elementary School | 408 | 17 | Number_of_Black=17 | Percentage_of_Black=100 | Number_of_Male=12 | Percentage_of_Male=71` | 611/0104 `black` 17 / 1.0, `male` 12 / 0.71 | MATCH |
| `pct_of_retained_cohort` min | `District | 644 | ALL | 88686.0000 | 2621 | Number_of_American_Indian=13 | Percentage_of_American_Indian=1` | 644 `native_american` 13 / 0.01 | MATCH (the only published American Indian share in 2025) |
| `pct_of_retained_cohort` min | `District | 625 | ALL | 34224.0000 | 1445 | Number_of_Asians=18 | Percentage_of_Asians=1` | 625 `asian_pacific_islander` 18 / 0.01 | MATCH |

### 4b: ordinary traces

| Entity | Bronze (quoted) | Gold | Verdict |
|---|---|---|---|
| 2025 district 601 (era 1) | `District | 601 | ALL | 3194.00000 | 55 | Asians TFS | AmInd TFS | Black 11/20 | Hispanic 13/24 | MultiRacial TFS | White 28/51 | Male 33/60 | Female 22/40` | `all` 55/3194; black 11/0.2; hispanic 13/0.24; white 28/0.51; male 33/0.6; female 22/0.4; API, multiracial, native_american NULL | MATCH |
| 2025 district 667 | `District | 667 | ALL | 180694.000 | 4326 | Asians 244/6 | AmInd TFS | Black 1477/34 | Hispanic 2085/48 | MultiRacial 133/3 | White 379/9 | Male 2506/58 | Female 1820/42` | identical counts, shares ÷100, native_american NULL | MATCH |
| 2025 school 607/3052 Winder-Barrow HS | `1869.00000 | 24 | … White 14/58 | Male 10/42 | Female 14/58`, rest TFS | `all` 24/1869; white 14/0.58; male 10/0.42; female 14/0.58; rest NULL | MATCH |
| 2025 school 709/2050 Oglethorpe County HS | `690.000000 | 21 | … White 12/57 | Male 15/71 | Female TFS` | `all` 21/690; white 12/0.57; male 15/0.71; female NULL | MATCH |
| 2016 district 601 (era 2) | `2015-16 | District | 601 | ALL | 3382 | 64 | Black 10/16 | Hispanic 16/25 | White 35/55 | Male 40/63 | Female 24/38`, rest `Too Few Students` | `all` (64, 3382); black (10, 0.16); … female (24, 0.38); rest NULL | MATCH |
| 2004 school 601:1050 Altamaha ES (wide_v2) | `Retained Total Students=12 | Total Black 2 / 16.7 | Total Hispanic 1 / 8.3 | Total Male 10 / 83.3 | Total Female 2 / 16.7 | Total White 9 / 75`, AmInd/Asian/Multiracial 0/0 | `all` 12, NULL students; black (2, 0.167); hispanic (1, 0.083); male (10, 0.833); white (9, 0.75); API/multiracial/native_american (0, 0.0) | MATCH |
| 2008 state ALL:ALL (wide_v1) | `Retained_NN=65776 | TN 86 / PN 0.1 | TA 952 / 1.4 | TB 33723 / 51.3 | TF 25404 / 38.6 | TH 7994 / 12.2 | TM 40372 / 61.4 | TU 1543 / 2.3 | TW 21478 / 32.7` | `all` 65,776; native_american (86, 0.001); API (952, 0.014); … multiracial (1543, 0.023); white (21478, 0.327) | MATCH |

The older-era traces confirm the byte-identity result below. Those years were traced in
full by the approved review.

### 4c: sentinel year attribution (Risk 3)

The only year-bearing parse is the `School_Year` column. 2025 bronze
`School_Year = ['2024-25']` is parsed as ending year 2025. That equals the filename year
(the transform raises on disagreement) and the gold partition `year=2025`. **PASS.**

### 4d: aggregate feasibility screen (Risk 4; aggregates come from bronze)

`feasibility.py`, 2025 (2024 alongside as a baseline):

```
===== 2025: district rows 208
district rows with no school rows: 0 []
district num_retained < max school (any demo): 0
district num_retained < visible school sum (any demo): 0
district rows whose every school is published: 23; != school sum: 0
enrollment: district == school sum: 207 district > sum: 1 district < sum: 0 max |diff|: 4
state all: num_retained=40740 | sum districts=37258 (+35 suppressed) + orphan-school published=3243
state enrolled: 1695288 | sum district enrolled: 1672482 + orphan-school enrolled: 22407
```

There are no impossibly-low parents. All 23 fully-published districts reconcile exactly.
Enrollment, which is never suppressed, reconciles exactly in 207 of 208 districts. The
exception is district 699 (2,112 vs 2,108 summed over 6 schools, +4). The state-level
enrollment residual of 399 students is not in any district or school row. It has the same
shape as 2024 (273), so it is a source property. Across **all** 22 years, the parent ≥
max-child form holds with 0 violations: 323,606 (parent, school) pairs for
`num_retained` and 63,724 for `num_students`, plus state ≥ district (0). **PASS.**

### 4e: dedup tie-break (Risk 5)

No year is covered by two files. The 2025 bronze has 0 duplicate keys, and the collision
guard passed. **N/A.**

### 4f: suppression semantics (2025 `TFS`)

- `District | 604 | ALL | 268.000000 | Total_Retained=TFS | …` all TFS → gold 604 `all`:
  num_retained NULL, num_students 268, and every demographic NULL. MATCH.
- State `Number_of_American_Indian=111 | Percentage_of_American_Indian=TFS` → gold
  `native_american` 111 / NULL. MATCH. This is the same count-published/share-suppressed
  pattern as 2023/2024, and the contract `value_coverage` correctly shows
  `native_american` `missing_years: [2024]`, because the 2024 share is `TFS` file-wide.
- Every `TFS` cell in 2025 maps to NULL (0 mismatches in the full reconciliation). No
  other marker occurs.

### Known 2025 issues

- **(a) Missing district rows. The documentation is accurate.** Gold, per year, lists
  districts with school rows but no district row. 2007: `770` (Scholars Academy,
  `state_charter`; its single school row 0502 is fully NULL). 2018: 6, 2019: 2, 2023: 14,
  2024: 14, 2025: **24**, all 7-digit and all single-school. 2023-2025 add `799` and `891`.
  Every other year has 0, including 2022, where the two mislabeled aggregates were
  reclassified to district rows. That is why the contract correctly omits 2022, although
  the structure doc's table counts it pre-reclassification. Bronze confirms 0 `District`
  rows for the 26 codes in 2025. The contract limitation ("770 in 2007 … 6 in 2018, 2 in
  2019, 14 in 2023 and 2024, 24 in 2025 … from 2023, districts `799` … and `891`") matches
  exactly. The consequence it states ("a sum over district rows leaves their students
  out") is real. In 2025 those schools hold 22,407 enrolled students and 3,243 published
  retained students, about 8% of the state's 40,740, because the three alternative
  charters are among them. Where a 7-digit single-school charter does publish a District
  row, bronze shows it equal to its school row on all 18 metric strings in 28 of 28 cases.
- **(b) No parent-code keying.** `rows keyed under 782/783: 0` in 2025 bronze. Gold over
  all years has 0 rows with `district_code IN ('782','783')`. All 80 charter rows in 2025
  carry their own 7-digit `782xxxx`/`783xxxx` code. **PASS.** It is unenforced, though:
  see Fix 1.
- **(c) No School-labeled `ALL` rows.** `School rows with School_Code=ALL: 0`;
  `District rows with real school code: 0`. The manifest `reclassified` section has only
  the 2009 and 2022 entries. **PASS.**
- **(d) Extreme retention.** Bronze: Coastal Plains HS `7820618/0618` 1161/910 (78.4%),
  Foothills Regional HS `7820613/0613` 1475/1152 (78.1%), Mountain Education HS
  `7820108/0108` 1692/1216 (71.9%). All are `09,10,11,12` schools, and gold matches. The
  same three schools ran 52-87% in 2019-2024 (e.g. Coastal Plains 0.52, 0.584, 0.649,
  0.571, 0.597, 0.873), and Phoenix HS (667/0189) ran 57-68% in every year 2018-2025. The number of
  schools above 50% per year with enrollment is 1-10 (2025: 6), with a maximum of 0.873
  (2024). `retained > enrolled`: 0 rows. Extreme but conceivable. Preserving them is
  correct, and the `num_students` description states it accurately.

## Validation Cross-Read

**5a.** `_validation.json`: `passed: true`, 24 pass / 0 fail / 0 warning, timestamp
`2026-10-25T12:46:00Z` (after manifest `generated_at` `12:44:55Z`; the transform mtime
is `04:19:09Z`, so FRESH). `contract_parquet_schema` (66 files), `contract_quality_sql`
(11/11), `grain_uniqueness` (`year, district_code, school_code, demographic`) and
`foreign_keys` (district_code 255, school_code 2,917, demographic 9, all resolving
against the 2026-10-24 rebuilt dims) all pass, and `geography_nulling` passes at all
three levels. There are no warnings to explain. Contract `schema_hash`:
`9a026e84857d0d0136be180ff026b8048541bc83f9f39b8af94c71c926420296`. It is unchanged from
the pre-refresh contract, and the version stays `1.1.0`, which is correct because only
prose and data-derived properties changed.

**5b: §4b masking audit.** There is one `_null_*` helper, `_null_corrupt_2012_num_students`.
It is recorded in the manifest (`num_students`, count 2,485 = the 2012 bronze row count,
`years: [2012]`), documented in the column description, `null_meaning` and
`limitations`, and enforced by `num_students_only_on_all_rows_in_published_years`
(`year = 2012 ⇒ NULL`). The 2009 percent repair is recorded (`reclassified`: 2009, 4,830 =
2,415×2). **PASS.** Nothing is masked in 2025, which is correct.

**5c: §15b coverage.** Eleven checks ship: the range checks, the
`pct_matches_count_over_total` identity, retained ≤ enrolled, pct-NULL-on-`all`, the
`num_students` structural rule, and the race and gender partition sums. In 2025 the
identity's max deviation is 0.0055 over 2,300 rows, inside the 0.011 tolerance. Gender
partition: 468 entities, 0 mismatches. Race partition: 2 entities, 0 mismatches. The
defining invariants are covered. Two structural checks that sibling topics in this same
refresh wave carry are absent, and nothing else enforces them here (Fixes 1-2).

**5d: v1 parity.** Executed output:

```
DIFFERS from v1
  v1:  a940200c125ed87d983252de02ce049e77fb0d599735eea94333df6ca5fc99c4
  now: bb32057c3c71e8a6a07fd19e543e81ab70efdcd1518c069351012e827c49daec
```

**Explained.** The approved review established that the rebuild matched v1
byte-for-byte until commit `38f21e24` renamed `retained_count`/`student_count` →
`num_retained`/`num_students`. That rename produced the approved baseline
`752dc382d8b1a2c6a14e1f8d391a30074a99799ab12c900edba3567e981c4fdb` in `topic-status.yaml`.
Hashing the pre-refresh snapshot with the same `_hash_paths` function gives exactly
`752dc382…`. The regression check finds all 63 of its files byte-identical in current gold.
The move from `752dc382…` to `bb32057c…` is therefore entirely the three added
`year=2025` files.

**Regression vs pre-refresh gold (2004-2024):**

```
parquet files byte-identical: 63, differing: 0
row-count mismatches by (year, detail): 0
keys only in old: 0 keys only in new: 0
matched keys: 458559
value diffs num_retained: 0
value diffs num_students: 0
value diffs pct_of_retained_cohort: 0
```

## Cross-Era Consistency

- **Overlap years**: none. There are 22 files and 22 distinct years. The manifest eras are
  `wide_v2` (2004-2006, 2009, 2010), `wide_v1` (2007-2008), `tidy_era2` (2011-2022) and
  `tidy_era1_2023_2025` (2023-2025).
- **Cross-year NULL sweep (3c)**: one expected flag,
  `FLAG num_students: ~100% NULL only in [2004, 2005, 2006, 2007, 2008, 2009, 2010, 2012]`.
  These are the wide eras, which publish no enrollment, plus the 2012 §4b mask, all
  documented. In 2025, `num_students` is populated on all 2,508 `all` rows (0 NULL),
  consistent with bronze `TFS Total_Enrolled: 0`.
- **Continuity (3d), state `all`**: `num_retained` YoY 2024→2025 is 0.916 (44,495 →
  40,740), and enrollment is 0.998 (1,699,254 → 1,695,288). The retention rate continues
  its decline: 2.86% (2023) → 2.62% → 2.40%. State demographic shares in 2025 are within
  ±1pp of 2024 (black 0.42 vs 0.43, hispanic 0.24 vs 0.23, white 0.27 vs 0.28). There is no
  >10x jump anywhere. The only large swings remain the approved 2021 dip (0.782) and the
  2022 rebound (1.490). The race-bucket and gender sums equal the total at the state row in
  all 22 years.
- **Era-1 boundary**: the era key was renamed from `tidy_era1_2023_2024` to
  `tidy_era1_2023_2025` consistently in `ERA_SIGNATURES` and in `_transform_tidy`'s
  `era ==` branch. A half-rename would skip the `_`→` ` rename and fail
  `_require_columns`. The 2023-2025 files all route there per the manifest.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Risk 1: Asian/PI conflation | PASS | 2025 race sum = total (ratio 1.0000); combined key emitted via the explicit remap. |
| Risk 2: column-rename typo | PASS | The only NULL-sweep flag is the documented structural `num_students` years; 2025 fully populated. |
| Risk 3: sentinel year attribution | PASS | `2024-25` → 2025 = filename = partition, with a hard raise on mismatch. |
| Risk 4: derived-aggregate error | PASS (no derived aggregates) | Feasibility screen: 0 impossible parents in 2025 and in all 22 years (max-child form). |
| Risk 5: dedup tie-break inversion | N/A | No overlap years; 0 duplicate bronze keys in 2025. |
| Risk 6: mutual-exclusivity violation | PASS | Only `asian_pacific_islander`. |
| Risk 7: semantically wrong mapping | PASS | All 9 demographic + 3 detail-level entries verified against quoted 2025 bronze. |
| Silent column drops | PASS | `_require_columns` passed on the 2025 file; the 26 columns are identical to era 1. |
| Era routing correctness | PASS | 2025 → `tidy_era1_2023_2025`; the rename was applied in both places. |
| Filter logic logged + justified | PASS | 0 rows filtered in 2025; the 2010 filters are unchanged (54, manifest-recorded). |
| Normalization-map completeness | PASS | `unmapped_count = 0`. |
| `strict=False` casts | PASS | In 2025 the only non-numeric metric value is `TFS`, so the lenient casts null nothing else. Float-formatted `Total_Enrolled` (`1.00000000` … `1695288.00`) casts exactly (0 mismatches). |
| Dedup keys + tie-break | PASS | Collision guard runs first; nothing to dedup. |
| Year extraction | PASS | See Risk 3. |
| §4b masks (5b) | PASS | 2012 mask and 2009 repair are both manifest-recorded; nothing new is masked in 2025. |

## Required Fixes

### Fix 1: no quality check pins the "never keyed under 782/783" structural fact
- **Severity**: LOW
- **Issue**: Known 2025 issue (b), charter rows keyed under the umbrella codes 782/783 in a sibling 2024-25 GOSA file, had to be checked by hand in this refresh. The validator cannot catch a regression: `782` (State Charter Schools, `state_charter`) and `783` (State Charter Schools II, `commission_charter`) are both valid rows in the districts dimension, so a mis-keyed row passes the FK check. A mis-keyed row would also collide with, or silently replace, the charter's own 7-digit district/school identity. The sibling refreshes `graduation_rate_4_year_cohort` and `hope_eligible_graduates` now carry exactly this guard.
- **Evidence**: 2025 bronze `rows keyed under 782/783: 0`. Gold, all 22 years: `SELECT COUNT(*) … WHERE district_code IN ('782','783')` → `(0,)`. Districts dim: `782 | State Charter Schools | state_charter`, `783 | State Charter Schools II | commission_charter`. `grep no_rows_keyed_under_charter_parent_codes contracts/education/*.odcs.yaml` → only `graduation_rate_4_year_cohort` and `hope_eligible_graduates`.
- **Location**: `quality_checks=[...]` in `_emit_contract_and_readme()`, `src/etl/education/gosa/retained_students/transform.py`.
- **Suggested fix**: Author `no_rows_keyed_under_charter_parent_codes` (dimension `consistency`): `SELECT COUNT(*) FROM {object} WHERE district_code IN ('782', '783')`, `mustBe: 0`. In the description, say it was verified 0 in all 22 files (2004-2025) and that a hit means a future file changed the charter keying. The check is outside `schema_hash`, so no version bump.

### Fix 2: no quality check enforces "an aggregate row is never below one of its children"
- **Severity**: LOW
- **Issue**: All district and state rows come from bronze, never computed, so the only defence against a garbled or swapped published aggregate is the hand-run feasibility screen (§4d). That screen found real shipped defects in other topics. The approved review rightly declined the composition-sensitive *sum* form (parent ≥ Σ children). The *max-child* form is not composition-sensitive: a district (state) total includes each of its schools (districts), so it can never be below any single one of them. This form is unenforced. `enrollment_program_participation` carries it as `aggregate_count_never_below_child_count`.
- **Evidence**: The executed check over all 22 years has 0 violations: `num_retained` 323,606 (district/state parent, school child) pairs, `num_students` 63,724 pairs, and state ≥ district 0. The combined query below returns `(0,)` on current gold, so it would pass today.
- **Location**: `quality_checks=[...]` in `_emit_contract_and_readme()`, `src/etl/education/gosa/retained_students/transform.py`.
- **Suggested fix**: Author `aggregate_count_never_below_child_count` (dimension `consistency`), NULL-guarded, for both counts: `SELECT COUNT(*) FROM {object} p JOIN {object} c ON p.year = c.year AND p.demographic = c.demographic AND ((p.district_code IS NULL AND c.district_code IS NOT NULL) OR (p.school_code IS NULL AND c.school_code IS NOT NULL AND p.district_code = c.district_code)) WHERE p.school_code IS NULL AND ((p.num_retained IS NOT NULL AND c.num_retained IS NOT NULL AND p.num_retained < c.num_retained) OR (p.num_students IS NOT NULL AND c.num_students IS NOT NULL AND p.num_students < c.num_students))`, `mustBe: 0`. In the description, state that only the max-child form is asserted. The sum form is not a reliable equality: a district can exceed the sum of its schools (2008 district 715, +4 retained; 2025 district 699, +4 enrolled), and districts lacking a published row leave the state above the district sum.

## Notes

- **Approval baseline**: current gold hashes to `bb32057c…`, not the `topic-status.yaml`
  `approved_gold_sha256` (`752dc382…`). Drift detection will flag the topic until
  `/approve-topic` re-captures the baseline. The diff is exactly the three new 2025 files.
- **Structure-doc wording, not an error**: the 2025 refresh notes (and the transform
  docstring) say "Where a single-school charter does have a District row, its metrics
  equal its one school row exactly (2025: 30 of 30)". Bronze has 28 such 7-digit charters.
  The 30 counts every single-school district with a District row, including Talbot `730`
  and Taliaferro `731` (bronze: 30 of 30 identical; charters only: 28 of 28). The
  conclusion holds either way. Only the "charter" label on the 30 is loose.
- The structure doc's "missing district rows" table lists 2022 as 2 (counted before the
  transform reclassifies the two mislabeled `School`/`ALL` aggregates). Gold has 0 for
  2022, and the contract correctly omits it.
- `num_retained.null_meaning` still reads "Suppressed by GOSA". The 2025 file was issued
  under GOEWS. The repo's GOSA→GOEWS rule keeps statements about past GOSA files as
  written, so this is not a contradiction, only a wording choice for the newest year.
- Consumer-visible discontinuity (documented, no action): Mountain Education
  (`7820108`) had a district row in 2024 (1,651 retained) but none in 2025 (school row
  1,216). Georgia Cyber Academy (`7820120`) is the reverse. A district-level time series
  for single-school charters will have holes exactly where the contract says.
- Scratch scripts (all reads of bronze via `uv run python -I`):
  `<scratchpad>/rs/review/`
  (`regression.py`, `trace_2025.py`, `quote_2025.py`, `missing_district_rows.py`,
  `charter_checks.py`, `feasibility.py`, `era_traces.py`).
- Bronze checksums re-verified: `retained_students_2024.csv` `daf71a1f…`,
  `retained_students_2025.csv` `6dfa5545…`, matching the structure doc.

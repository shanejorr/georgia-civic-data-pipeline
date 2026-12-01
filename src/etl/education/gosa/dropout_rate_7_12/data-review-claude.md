# Data Review: dropout_rate_7_12

**Date**: 2026-10-25
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

This review covers the refresh that added `dropout_rate_7_12_2025.csv` (2024-25, GOEWS) and the re-issued 2024 file. Gold matches bronze value for value in every year. An independent re-derivation of all 268,086 bronze rows joins 1:1 to gold with 0 count or rate mismatches (17,794 of them in 2025). The 2011-2024 gold is byte-identical to the pre-refresh snapshot: 42 of 42 partition files match, and their hash equals the approved baseline `1cde3ede…`. So the refresh only adds the `year=2025` partition. v1 parity **DIFFERS**, and the reason is known: the v1 hash predates the 2026-06-24 `dropout_count` → `num_dropouts` rename (commit 38f21e24), and the current gold without 2025 equals the approved post-rename baseline exactly.

There are two Required Fixes, both contract-only:
- **MEDIUM.** The served `null_meaning` and `limitations` say a NULL means "a cell below the n=10 reporting threshold". In 2025 that is false for native_american. Every 2025 native_american cell is suppressed, including the state cell (implied count 65) and DeKalb County's district cell (implied 12).
- **LOW.** The rescoped state race-partition check no longer catches a state race row that is missing entirely.

One judgment call remains: 7820620 has 2025 school rows but no district rows.

## Manifest Verification

### Categorical map table

| Column | Entries | Bronze seen | Unmapped | Status |
|--------|---------|-------------|----------|--------|
| demographic | 15 | 15. All 15 labels in the structure doc. The 2025 file has 14: `Limited English Proficient` is absent, confirmed by a bronze scan showing 0 LEP rows in 2025. | 0 | PASS |
| detail_level | 3 | 3 (`State`, `District`, `School`) | 0 | PASS |

**2c Contract cross-check:** `gold_values_produced` for `demographic` (15 keys) equals the contract `enum` exactly. **2d:** `unmapped_count` is 0 for both columns.

### Full map review: `demographic`

The constant prefix `7-12 Drop Outs -` is stripped first, then the label goes through `normalize_demographic_column`. A second, independent reviewer-written label map was applied to every bronze row in every year, including all 17,794 rows of 2025. It gave 0 mismatches against gold, so each year's mapping (not just the union in the manifest) is verified.

| Bronze label | Gold key | Correct? |
|---|---|---|
| ALL Students | all | YES. The unfiltered total. |
| American Indian/Alaskan | native_american | YES. The dimension label is "Native American", category race. |
| Asian/Pacific Islander | asian_pacific_islander | YES. An explicit combined label (see 2e). |
| Black | black | YES |
| Hispanic | hispanic | YES |
| White | white | YES |
| Multi-Racial | multiracial | YES |
| Male | male | YES |
| Female | female | YES |
| Economically Disadvantaged | economically_disadvantaged | YES |
| Not Economically Disadvantaged | not_economically_disadvantaged | YES. Not inverted. |
| Students With Disability | students_with_disabilities | YES |
| Students Without Disability | students_without_disabilities | YES. Not inverted. |
| Limited English Proficient | english_learners | YES. Category esol. Absent in 2020-2022 and 2025. |
| Migrant | migrant | YES |

### Full map review: `detail_level`

| Bronze | Gold | Correct? |
|---|---|---|
| State | state | YES |
| District | district | YES |
| School | school | YES |

- **Reclassification:** the manifest's `reclassified` section has exactly one event: `{year: 2022, count: 28, reason: school_labeled_aggregate_to_district}`. This is unchanged from before the refresh.
- **No recurrence in 2025.** The 2025 bronze has 0 `School` rows with `INSTN_NUMBER=ALL` and 0 `District` rows with `INSTN_NUMBER≠ALL`.
- **2022 gold:** 7830627 and 7830636 each carry 14 all-NULL district rows.

### 2e Asian / Pacific Islander: PASS (explicit combined label; math test as positive evidence)

The bronze label is the explicit `Asian/Pacific Islander`. No separate Pacific Islander or NHPI label exists in any era. The grep of the structure doc found only the combined label. The skill math test, run for every year:

```
num_dropouts: year=2011 total=21325 race_sum=21325 published_buckets=6 ratio=1.0000 -> CONFLATED
... (2012-2023 identical: ratio=1.0000, 6 buckets)
num_dropouts: year=2024 total=20203 race_sum=20203 published_buckets=6 ratio=1.0000 -> CONFLATED
Race buckets present: ['asian_pacific_islander', 'black', 'hispanic', 'multiracial', 'native_american', 'white']
num_dropouts: year=2025 total=17584 race_sum=17519 published_buckets=5 ratio=0.9963 -> CONFLATED
```

A ratio of 1.0000 with six buckets in 2011-2024 is the positive evidence that Pacific Islanders are folded into the combined bucket and gold correctly emits `asian_pacific_islander`. The 2025 shortfall of 65 is the suppressed native_american state cell, not a dropped group.

### 2f Mutual exclusivity: PASS (single convention)

`gold_values_produced` has `asian_pacific_islander` and neither `asian` nor `pacific_islander`. A gold scan found 0 rows with split keys in any year.

### Row-count reconciliation

The manifest has `total_bronze` = `total_gold` = 268,086, 0 filtered, and an expansion factor of 1.0 in every year. The sum of actual parquet rows also equals 268,086.

| Year | Bronze | Gold | Districts | Schools | States | Note |
|---|---|---|---|---|---|---|
| 2011-2019 | 17,310 to 18,330 | = bronze | 2,805 to 3,165 | 14,490 to 15,150 | 15 | 15 labels |
| 2020-2022 | 17,150 / 17,248 / 17,444 | = bronze | 3,010 / 3,094 / 3,108 | 14,126 / 14,140 / 14,322 | 14 | No LEP |
| 2023 | 18,840 | 18,840 | 3,390 | 15,435 | 15 | |
| 2024 | 19,020 | 19,020 | 3,510 | 15,495 | 15 | Re-issued file, same counts |
| **2025** | **17,794** | **17,794** | **3,234** | **14,546** | **14** | 231 districts × 14 and 1,039 schools × 14. No LEP. |

The 2025 bronze rows by detail level (`School` 14,546, `District` 3,234, `State` 14) match gold exactly. The drop of 1,226 rows from 2024 is explained: 1,271 rows for the lost LEP label at 2025 geography, plus net coverage change. Three charters are absent in 2025 (`7820121`, `7820212`, `7830310`) and one is new (`7820620`). 17 school keys are new and 11 are gone, all as the structure doc states and as executed.

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| #RPT_NAME | — | CORRECTLY EXCLUDED. Era 1 constant, guarded as `["7-12 Dropouts"]`; 2025 holds only that value. |
| LONG_SCHOOL_YEAR | year | MAPPED. `2024-25` → 2025, cross-checked against the filename year. |
| DETAIL_LVL_DESC | (file split: states/districts/schools) | MAPPED |
| SCHOOL_DSTRCT_CD | district_code | MAPPED. zfill(3); 7-digit codes pass through; `ALL` → NULL. |
| SCHOOL_DSTRCT_NM | — | CORRECTLY EXCLUDED (dimension attribute) |
| INSTN_NUMBER | school_code | MAPPED. zfill(4); `ALL` → NULL. |
| INSTN_NAME | — | CORRECTLY EXCLUDED (dimension attribute) |
| GRADES_SERVED_DESC | — | CORRECTLY EXCLUDED. Institution metadata. This is the only column the re-issued 2024 file changed. |
| LABEL_LVL_1_DESC | demographic | MAPPED |
| PROGRAM_TOTAL | num_dropouts | MAPPED. The structure doc's Gold Schema Classification still names it `dropout_count`, a stale pre-2026-06-24 name; see Notes. |
| PROGRAM_PERCENT | dropout_rate | MAPPED. Divided by 100. |

Every gold column traces to bronze; nothing is fabricated. The era rename handling is a pure column selection with a `_require_columns` guard; there is no per-era rename map in which a typo could hide.

**Contract prose fidelity.** The contract was audited against `bronze-data-structure.md` and executed data:
- Year range 2011-2025: OK.
- `TFS` vs blank suppression by era: OK.
- 0-100 → 0-1 scale, observed 0.2-93.6: OK.
- Combined race convention: OK.
- english_learners absent 2020-2022 and 2025: OK.
- The 7820620 limitation: OK.
- The "~80-85% of school rows / ~77-84% of all rows" bands: OK. Executed school-row shares are 80.2-85.3% and all-row shares 76.9-83.6%.
- **One contradiction:** the `null_meaning` and `limitations` claim that a NULL is a "cell below the n=10 reporting threshold". This is refuted for the 2025 native_american cells (Fix 1).

## Value-Level Spot Checks

### 4a Extreme rows (2025 first, then all years)

| Trace | Bronze (file:line, quoted) | Expected | Gold | Verdict |
|---|---|---|---|---|
| 2025 max `num_dropouts` (state all) | `_2025.csv:17782` `"State","ALL",…,"7-12 Drop Outs -ALL Students","17584","2"` | 17584 / 0.02 | 17584 / 0.02 | MATCH |
| 2025 max `dropout_rate` (school) | `_2025.csv:17757` `"School","891","Department of Juvenile Justice","4199","Millegeville ITU",…,"-Black","10","45.5"` | 10 / 0.455 | 10 / 0.455 | MATCH |
| 2025 same school, `all` | `_2025.csv:17754` `…"4199",…"-ALL Students","10","43.5"` | 10 / 0.435 | 10 / 0.435 | MATCH |
| 2025 min `dropout_rate` (district) | `_2025.csv:6316` `"District","657","Floyd County","ALL",…,"-ALL Students","10",".2"` | 10 / 0.002 (bare-dot format) | 10 / 0.002 | MATCH |
| 2025 min `num_dropouts` (187 rows at 10) | `_2025.csv:1534` `"District","622","Carroll County",…,"-Hispanic","10","1"` | 10 / 0.01 | 10 / 0.01 | MATCH |
| 2025 max school count | `_2025.csv:16088` `"School","7820108",…,"0108","Mountain Education High School",…,"-ALL Students","831","28.2"` | 831 / 0.282 | 831 / 0.282 | MATCH |
| 2025 max district rate (7-digit) | `_2025.csv:16245` `"District","7820613",…,"-Black","299","31.3"` | 299 / 0.313 | 299 / 0.313 | MATCH |
| 2025 max district rate | `_2025.csv:17780` `"District","891",…,"-Students Without Disability","46","31.5"` | 46 / 0.315 | 46 / 0.315 | MATCH |
| Global max `num_dropouts` | `_2017.csv:211` `"2016-17","State","ALL",…,"7-12 Drop Outs -ALL Students",24061,2.8` | 24061 / 0.028 | 24061 / 0.028 | MATCH |
| Global max `dropout_rate` | `_2012.csv:1547` `"2011-12","School","625","Chatham County","0209","Savannah Gateway to College",…,"-Black",44,93.6` | 44 / 0.936 | 44 / 0.936 | MATCH |
| Global min `dropout_rate` | `_2011.csv:5748` `"2010-11","District","633","Cobb County","ALL",…,"-Economically Disadvantaged",39,0.2` | 39 / 0.002 | 39 / 0.002 | MATCH |

### 4b Ordinary traces (one per era)

| Era | Bronze | Gold | Verdict |
|---|---|---|---|
| Era 1, 2025 | `_2025.csv:14440` `"District","751","Wayne County","ALL",…,"-Economically Disadvantaged","13",".5"` | (2025, 751, NULL, economically_disadvantaged) 13 / 0.005 | MATCH |
| Era 1, 2024 (re-issued file) | `_2024.csv:19008` `"State","ALL",…,"-American Indian/Alaskan","67","3.5"` | (2024, state, native_american) 67 / 0.035 | MATCH |
| Era 2, 2011 | `_2011.csv:3` `"2010-11","School","789","Thomasville City","4052","Thomasville High School",…,"-Students Without Disability",38,5.3` | (2011, 789, 4052, students_without_disabilities) 38 / 0.053 | MATCH |

**Full reconciliation.** The extreme and ordinary traces above sit inside a reviewer-written re-derivation of every bronze row in every year (`ALL` → NULL, zfill, prefix strip plus an independent label map, `TFS`/blank → NULL, ÷100). It was full-joined to gold on (level, district, school, demographic). Result: 0 bronze-only rows, 0 gold-only rows, 0 count mismatches and 0 rate mismatches in every year 2011-2025 (`TOTAL mismatches: 0`).

**2025 state block** (`_2025.csv:17782-17795`):
- all 17,584; asian_pacific_islander 338; black 8,067; hispanic 4,390; multiracial 755; white 3,969; native_american `"TFS","TFS"`.
- The other partitions: male 10,155 + female 7,429 = 17,584; econ 13,131 + 4,453 = 17,584; disability 3,312 + 14,272 = 17,584.
- Gold carries the same 14 rows, with native_american NULL/NULL. No imputation.

**Refresh claims verified against bronze and gold**, as the brief requested:
- **No 782/783 parent-code keying in 2025. CONFIRMED.**
  - 0 rows have `SCHOOL_DSTRCT_CD` in {782, 783, 0782, 0783}.
  - District-code lengths are only 3 (16,562 rows) and 7 (1,232 rows).
  - 2023 and 2024 also have 0 such rows.
- **7820620 has school rows and no district rows. CONFIRMED.**
  - It is the only district code with school rows but no district rows in 2025.
  - It has 14 `School` rows (`"School","7820620","State Specialty Schools I- Discovery Regional High School","0620"`, grades `09,10,11,12`; ALL Students `"22","9.6"`).
  - Gold has the same 14 rows (all 22 / 0.096, black 16 / 0.086, female 11 / 0.1, male 11 / 0.092, not_economically_disadvantaged 22 / 0.096, students_without_disabilities 21 / 0.105, the rest NULL) and no 2025 district row.
  - The code is absent from every 2011-2024 file. Both `7820620` and `(7820620, 0620)` exist in the dimensions (`state_charter`, active).
  - 2023 and 2024 have no school-without-district case.
  - The sibling 2025 files `dropout_rate_9_12` (14 school rows) and `retained_students` (1 school row) show the same school-only pattern for 7820620.
- **Re-issued 2024 file.** It did not change gold. The 2024 partitions are byte-identical to the pre-refresh snapshot, and the full bronze→gold join of the new file has 0 mismatches. The old copy is not on disk, so the "only `GRADES_SERVED_DESC` changed" claim is verified at the gold level, not by a byte diff of the two CSVs.

### Regression check of 2011-2024 against the pre-refresh snapshot

| Check | Result |
|---|---|
| Rows per year × detail level, 2011-2024 (42 cells) | Identical in all 42 |
| Keys only in old / only in new | 0 / 0 (250,292 matched keys) |
| `num_dropouts` value diffs on matched keys | 0 |
| `dropout_rate` value diffs on matched keys | 0 |
| Partition frames equal, including row order | True for all 42 files |
| Byte-identical partition files | 42 of 42 |
| `_hash_paths` over the snapshot | `1cde3edebef7d762840dfa5103b1439576bdd9b040f51b26ace1162a8c71c37e` |
| `_hash_paths` over current gold, excluding `year=2025` | `1cde3edebef7d762840dfa5103b1439576bdd9b040f51b26ace1162a8c71c37e`, equal to `topic-status.yaml` `approved_gold_sha256` |

### 4c Sentinel year-attribution: N/A

There are no year-bearing literals or parsing beyond `parse_school_year(LONG_SCHOOL_YEAR)` and its filename cross-check (grep hit only the docstring). Each 2025 row's `year` is 2025, from `2024-25`.

### 4d Aggregate-row reconciliation: PASS (aggregates come from bronze; feasibility screen)

- District published count below the sum of its published school counts (impossible-low): **0** in every year.
- Fully published (district, demographic, year) groups, where every school row is published: 1,024. In all 1,024 the district equals the school sum exactly, including 67 of 67 in 2025.
- A suppressed district row with a published school row: 0.
- State `all` vs the sum of published district `all` rows: share below 1 every year (2025: 17,196 / 17,584 = 0.978). The gap is explained by 116 suppressed districts plus 7820620's missing district row (22 dropouts).
- The 2025 single-school 7-digit charters with both levels: 38 charters, 532 joined rows, 0 district≠school mismatches.

### 4e Dedup tie-break: N/A

Each file holds one school year and no year overlaps. The per-file grain is unique, since bronze rows equal gold rows in every year.

### 4f Suppression semantics: PASS

| Marker | Bronze | Gold |
|---|---|---|
| Blank (2011-2020) | `_2011.csv:2` `"2010-11","School","789","Thomasville City","4052",…,"-Limited English Proficient",,` | (2011, 789, 4052, english_learners) NULL / NULL |
| `TFS` (2021-2025) | `_2025.csv:2` `"School","601","Appling County","0103",…,"-ALL Students","TFS","TFS"` | (2025, 601, 0103, all) NULL / NULL |
| `TFS` at state level (new in 2025) | `_2025.csv:17783` `"State","ALL",…,"-American Indian/Alaskan","TFS","TFS"` | (2025, state, native_american) NULL / NULL |

In 2025, `TFS` is the only non-numeric metric token in either column, at 14,870 rows each. Co-suppression holds.

## Validation Cross-Read

- **`_validation.json`:** `passed: true`, summary `{pass: 24, fail: 0, warning: 0}`, timestamp 2026-10-25T04:17:06Z. The manifest was generated at 04:15:24Z and transform.py last modified at 03:55:01Z, so the artifacts are FRESH. `contract_parquet_schema` (45 files), `grain_uniqueness`, `contract_quality_sql` (13 of 13), and `foreign_keys` all pass. `null_rate_spikes` passes with no warnings.
- **Bronze freshness:** `scripts/check_bronze_freshness.py education gosa dropout_rate_7_12` → `PASS: all 15 bronze file checksums match; no unanalyzed files`.
- **Contract:** `version: 1.0.0`; `schema_hash` is `c579db0c0fb89ce1b3438bfe3381aa7ed0de2af6f694e1cd84aedf59c3122c16`, unchanged versus the pre-refresh contract. The diff against the old contract touches only prose, `value_coverage`/`available_years`/`year_range`, `example_queries`, quality-check SQL and names, `source`/`source_url` (now GOEWS), and the derived tag. Keeping 1.0.0 is correct: a new year of rows with the same columns and enums is not a schema change, and quality checks and prose sit outside `schema_hash`.
- **§4b masking audit: PASS.** There is no `_null_*` helper and no `masked_values` section. The 2025 bronze ranges are `PROGRAM_TOTAL` [10, 17584] and `PROGRAM_PERCENT` [0.2, 45.5], inside the domains. Range guards come from `unit: count` (≥0) and `unit: proportion` ([0, 1]).
- **Judgment on the rescoped quality checks** (as the brief requested):
  - `state_rows_never_suppressed` adds `AND NOT (year = 2025 AND demographic = 'native_american')`. **Sound and honest.** The exemption is exactly the one cell bronze suppresses, it is year-pinned, and any other suppressed state cell, in any year including 2026, still fails. The description states the exception plainly.
  - `state_race_partition_sums_to_all` now requires an exact sum when all six buckets are published and published sum ≤ total otherwise. **The logic is sound** (counts are non-negative, so ≤ is a valid necessary condition) **and the prose is honest**. It has one gap: it counts published values, not rows. A state race row that is missing entirely (not suppressed) in any year now passes both this check and `state_rows_never_suppressed`, where the old `ELSE 0` check failed. Executed probe on in-memory mutations of gold:

```
scenario                                   old_race new_race never_supp tight_race simple_rows
actual gold                                       1        0          0          0           0
2015 state white row DROPPED                      2        0          0          1           1
2015 state white value NULLed                     2        0          1          1           0
2025 state black row DROPPED                      1        0          0          1           1
2025 state native_american imputed 65             0        0          0          0           0
```

    Adding a row-presence term (`simple_rows`) closes the gap and still passes on actual gold (Fix 2). A NULLed value is already caught by `state_rows_never_suppressed`. The gender, economic and disability checks keep `ELSE 0`, so a dropped row there still fails.
  - `english_learners_absent_2020_2022_2025`: correct, with 0 english_learners rows in 2025. The old check name survives only in the superseded review files.
- **§15b coverage:** the contract covers co-null, the published ≥10 threshold, school ≤ district (authored after the pre-refresh review), four state partitions, never-suppressed state rows, LEP absence, enum and unit ranges. The only gap is the race-check row presence above (Fix 2). Optionally, `state ≥ sum of published district rows` holds in every year, as shown above.
- **v1 parity (5d)**, skill script output verbatim:

```
DIFFERS from v1
  v1:  72ff49d5c76682317f33f4606efe97f8e48f9a2745d0e21a9b213ef1f74d1f0c
  now: d4da9ed01badb3df243d10d08cc716d7945d0b315ff4758c98a4427ecb94f26e
```

  **Explanation.** `git log -S dropout_count` on transform.py shows 9e85ea83 ("rebuilt, byte-identical with v1") followed by 38f21e24 ("refactor(naming): standardize dataset & column names"), which renamed `dropout_count` → `num_dropouts`. Column names are embedded in the parquet bytes, so the v1 hash can no longer match. The post-rename approved baseline is `1cde3ede…`. This review hashed current gold without `year=2025` and got exactly `1cde3ede…`. So the only differences from the approved state are the rename (pre-existing, already approved) and the new 2025 partition. `check_approved_topics.py` will report drift for this topic until `/approve-topic` re-captures the baseline. That is expected for a refresh.

## Cross-Era Consistency

- **Overlap years:** none.
- **Era 2 → Era 1 boundary (2022 → 2023):** state `all` 23,013 → 22,486 (ratio 0.977). Unchanged from before the refresh.
- **2024 → 2025 (new year, same era):** state `all` 20,203 → 17,584 (ratio 0.870), rate 0.023 → 0.020 (ratio 0.87). Count and rate fall together, so this is a single-year decline, not a scale error.
  - It is bronze-real: the quoted state row reads `"17584","2"`.
  - It is smaller than the 2019 → 2020 COVID dip (0.771).
  - Whether 2026 reverts cannot be judged yet.
  - All adjacent-pair ratios across 2011-2025 fall in 0.771-1.181. Nothing is near 10x, and there is no 1.5-2x shift that reverts.
- **Cross-year NULL sweep (3c):** no flags. NULL shares are uniform from 0.769 to 0.836 per year for both metrics, with 2025 the highest at 0.836. No column is ~100% NULL in any year.
- **Per-level suppression:** district shares rise steadily (0.594 in 2011 to 0.764 in 2025); school shares run 0.802-0.853. The state share is 0 in every year except 2025, where it is 0.071 (1 of 14 cells).
- **native_american publication by year** (non-NULL rows): 1-4 per year in 2011-2024, always including the state cell, and **0 in 2025 at every level**. This feeds Fix 1.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | `_require_columns` guards the 7 needed bronze columns. The 2025 file has the same 11 columns as 2023-2024. |
| Era routing | PASS | The manifest routes `dropout_rate_7_12_2025.csv` to `era_1` (`#RPT_NAME` present), and the `#RPT_NAME` constant guard holds (`['7-12 Dropouts']`). |
| Filter logic | PASS | No filters: 0 filtered in every year. |
| Normalization map completeness | PASS | 15 labels, all mapped. 2025's 14 labels are a subset, with no new label. |
| `strict=False` casts | PASS | `_to_float_expr` could null an unknown token silently. In 2025 the only non-numeric token is `TFS`, and the full reconciliation has 0 mismatches. |
| Dedup keys and tie-break | N/A / PASS | No overlap years. Bronze rows equal gold rows in every year, so dedup removed nothing. |
| Year extraction | PASS | `LONG_SCHOOL_YEAR` (`2024-25` → 2025) is cross-checked against the filename year. |
| 2022 reclassification | PASS | 28 rows recorded in the manifest; it does not fire in 2025. |
| §4b masks (5b) | PASS | None needed; none present. |
| Contract prose: suppression meaning | MEDIUM | Fix 1 |
| Quality check: race partition row presence | LOW | Fix 2 |

## Required Fixes

### Fix 1: Served suppression prose says "below n=10", but 2025 native_american cells with implied counts ≥ 10 are suppressed
- **Severity**: MEDIUM
- **Issue**: The contract tells REST, MCP and Data Talk that a NULL `num_dropouts` or `dropout_rate` is a "cell below the n=10 reporting threshold". In 2025 that is false for native_american: the publisher suppressed **every** 2025 native_american cell at every level, including cells with implied counts of 65 and 12. A grounded answer to "how many American Indian/Alaska Native students dropped out statewide in 2025" would cite this contract and say "fewer than 10". The served `limitations` mentions the suppressed 2025 state cell but not its size, and not that the whole 2025 subgroup is suppressed. The 65 and its "undocumented cause" live only in the transform's unused `notes` kwarg and in the bronze doc.
- **Evidence**:
  - **Contract text.** num_dropouts `null_meaning`: "Suppressed by GOSA (cell below the n=10 reporting threshold; blank cells in 2011-2020 sources, TFS literals in 2021-2025)." dropout_rate `null_meaning`: "Suppressed by GOSA (cell below the n=10 reporting threshold; always co-suppressed with num_dropouts)." `limitations`: "GOSA suppresses any cell below the n=10 reporting threshold…".
  - **Bronze, state.** `_2025.csv:17782` all is `"17584","2"`. `:17783` American Indian/Alaskan is `"TFS","TFS"`. The other five race buckets sum to 17,519, so the implied value is 65. The race partition is exact in all 14 years 2011-2024.
  - **Bronze doc.** It says the same: "the suppressed AI/AN count is implied to be 65 … The cause is not documented in the file".
  - **Bronze, DeKalb (644) district.** ALL Students `"1911","4.2"`; American Indian/Alaskan `"TFS","TFS"`; Asian/Pacific Islander `"114"`; Black `"1069"`; Hispanic `"565"`; Multi-Racial `"47"`; White `"104"`. The implied value is 1,911 − 1,899 = 12. Every one of the 18 groups (14 state and 4 district) that publish all six race buckets sums exactly.
  - **Executed partition test.** Over 12,240 (year, geography, partition) groups with a published total and exactly one suppressed member, across all 15 years, only two suppressed cells have an implied value ≥ 10. Both are 2025 native_american (`states` 65, `districts` 644 12).
  - **native_american publication.** Non-NULL native_american rows numbered 1-4 per year in 2011-2024 and 0 in 2025.
  - **Sibling.** `dropout_rate_9_12_2025.csv` also has its state American Indian/Alaskan cell as `"TFS","TFS"`.
- **Location**: `_emit_contract_and_readme()` in transform.py: the `null_meaning` of `num_dropouts` and of `dropout_rate`, and the `limitations` string.
- **Suggested fix**:
  - Reword both `null_meaning` values, for example: "Suppressed by the publisher (GOSA, now GOEWS): blank cells in 2011-2020 sources, TFS literals in 2021-2025. Almost always a cell below the n=10 reporting threshold. Exception: in 2025 every native_american cell is suppressed, including cells well above 10 (the statewide cell's implied count is 65 and DeKalb County's is 12), so a 2025 native_american NULL does not mean fewer than 10."
  - In `limitations`, say the same about 2025 native_american, keeping the existing "not imputed" stance.
  - Optionally add the DeKalb case to the bronze doc's ETL Considerations.
  - This is prose only: no version bump, `schema_hash` unchanged. Re-run the transform so it re-emits and re-validates.

### Fix 2: The rescoped state race-partition check no longer catches a missing state race row
- **Severity**: LOW
- **Issue**: `state_race_partition_sums_to_all` now counts published *values* (`COUNT(CASE … THEN num_dropouts END)`). A state race row absent from gold therefore drops the check into the "≤ total" branch and passes. `state_rows_never_suppressed` only inspects rows that exist, so no check catches a dropped state race row in any year. The pre-refresh `ELSE 0` check did.
- **Evidence**: The executed probe (Validation Cross-Read) on in-memory copies of gold: dropping the 2015 state `white` row gives `new_race 0, never_supp 0`. Dropping the 2025 state `black` row gives the same. The suggested variant flags both (`simple_rows 1`) and passes on actual gold (`0`).
- **Location**: `_emit_contract_and_readme()`, quality check `state_race_partition_sums_to_all`.
- **Suggested fix**: Add `COUNT(CASE WHEN demographic IN (<race list>) THEN 1 END) AS race_rows` to the subquery and `race_rows <> 6 OR` to the outer `WHERE`. Keep the existing exact and ≤ branches. Mention row presence in the description. This sits outside `schema_hash`, so no version bump.

## NEEDS_JUDGMENT

### Judgment Call 1: 7820620 (Discovery Regional High School) has 2025 school rows but no district rows
- **Severity if confirmed**: LOW
- **Suspicion**: Gold has no 2025 district row for state charter 7820620, so a district-level view of it (Data Explorer district level, MCP or REST `district_code=7820620` on districts detail) returns nothing for its only year. Its 22 dropouts are in the state total but in no district row.
- **Evidence available**:
  - Bronze has exactly 14 `School` rows and 0 `District` rows for 7820620. It is the only school-without-district code in 2025; 2023 and 2024 have none.
  - The 38 single-school 7-digit charters that publish both levels in 2025 have identical district and school values on all 532 joined rows. A synthesized district row would almost certainly reproduce the publisher's convention.
  - The same school-only pattern appears for 7820620 in the sibling 2025 files `dropout_rate_9_12` and `retained_students`.
  - Nothing breaks. FK integrity passes because both keys are in the rebuilt dimensions. `school_count_never_exceeds_district_count` skips districts with no row. The served `limitations` names the case.
- **Why uncertain**: Synthesizing would create rows the publisher did not publish. The equality evidence is strong but indirect. The decision should be one rule across every 2024-25 GOEWS sibling file with the same pattern, not made topic by topic.
- **Location**: `main()` (no change today). If adopted, a step after dedup.
- **If confirmed, suggested fix**: Recommendation: keep as-is (school rows only, documented). If Shane prefers synthesis, copy the single school's 14 rows to district detail only when the district has exactly one school and no district rows. Record it in the manifest (`record_reclassified` or a dedicated event), document it in `limitations`, and apply the same rule in the sibling topics.

## Notes

- **schema_hash:** `c579db0c0fb89ce1b3438bfe3381aa7ed0de2af6f694e1cd84aedf59c3122c16` (unchanged); contract `version: 1.0.0`.
- **Validation:** 24 pass / 0 fail / 0 warning; 13 of 13 contract quality checks pass. Manifest: 15 files, 268,086 bronze = gold rows, 0 read-loss events, 1 reclassified event (2022, 28 rows), no `masked_values`.
- **Current full gold hash:** `d4da9ed01badb3df243d10d08cc716d7945d0b315ff4758c98a4427ecb94f26e`. Re-approval is needed to move the baseline off `1cde3ede…`.
- **Env:** `scripts/check_contracts.py` fails locally on every contract because the installed datacontract-cli predates apiVersion v3.2.0. This is a known environment issue, not this topic's, and is not counted as a fix.
- **Bronze doc nits (not served, not counted as fixes):**
  - The Gold Schema Classification still names `PROGRAM_TOTAL`'s gold column `dropout_count`; it has been `num_dropouts` since 38f21e24.
  - The 2025 ETL note says "39 single-school 7-digit charters with both … 532 joined rows". The executed count is 38 charters × 14 = 532.
- **Derived contract tag** changed from `gosa` to `governor's office of education and workforce strategy`, because the shared emitter derives it from `SOURCE_NAME`. This is cross-topic emitter behavior from the GOEWS rename, outside this topic's scope.
- **Positioning:** nothing in this refresh changes what the product does or claims publicly beyond adding a year. No wiki flag is needed.
- **Review scripts** (scratch, not part of the repo): `<scratchpad>/review_dr712/` (`regress.py`, `recon.py`, `bronze2025.py`, `extremes.py`, `traces.py`, `feas.py`, `implied.py`, `rescope.py`).

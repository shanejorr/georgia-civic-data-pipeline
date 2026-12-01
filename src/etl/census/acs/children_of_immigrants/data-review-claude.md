# Data Review: children_of_immigrants

**Date**: 2026-09-25
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Re-review of the approved topic after the additive 1.0.0 -> 1.1.0 change (new nested
`parent_nativity_detail` categorical, 81 rows per geography). The gold data is correct.
This review re-derived all 1,270,080 gold rows from bronze with its own code: the cell
layout was parsed from the **live** Census `groups/B05009.json` labels, the batches were
merged by its own code, and the zero-rule MOE was computed independently. **0 counts and 0
margins differ** (tolerance 1e-9), and no row is missing or extra on either side. The 12 new
detail cells match the **live Census API** (0 mismatches across 28,608 cell values:
2020 and 2024 state, county, and district rows, plus 2022 and 2024 tracts in two
counties). The 987,840 rows at `parent_nativity_detail = 'all'` are **exactly identical** to
the 1.0.0 gold still in R2. Counts and float margins compare equal, not just within
tolerance.

The new and extended quality checks are correct, cover what they claim, and catch real
errors. `every_derived_moe_is_one_step_zero_rule_sum` evaluates exactly 689,920 groups
(44 x 15,680). `total_rollup_moe_is_sqrt_sum_of_squares` evaluates exactly 47,040 (3 x
15,680). Twelve deliberate corruptions of the data each tripped the intended check. The
checks are also memory-safe: all 25 run in 2.2 s at 792 MB peak RSS, under the validator's
4 GB cap. The two dependent filters resolve exactly as intended against the real gold. This
closes the previous review's Judgment Calls 1 and 2 and its Fix 1.

One MEDIUM prose fix remains. A 1.0.0 sentence still in `limitations` now wrongly calls
every two-parent `any_foreign_born_parent` row "derived", and that includes the 12 published
detail cells. There is also one LOW judgment item: minor-vs-major versioning of a grain
change. v1 parity: **N/A - no v1 baseline** (the census domain postdates it).

## Manifest Verification

Preconditions: **FRESH**. transform mtime 2026-09-26T03:04:32Z < manifest `generated_at`
2026-09-26T03:04:45Z < validation timestamp 2026-09-26T03:04:46Z. `_validation.json`
`passed: true` (26 pass / 0 fail / 0 warning). `read_loss`: 0 events. No `masked_values` or
`reclassified` sections, meaning zero events. Bronze freshness gate:
`PASS: all 40 bronze file checksums match; no unanalyzed files`.

### Categorical map summary

The five categoricals share one key set: each served row's member cells joined with `+`.
There are 81 keys, and each column maps the same 81 keys to its own axis value.

| Column | Entries | Bronze seen | Unmapped | Gold values | Contract enum | Status |
|---|---|---|---|---|---|---|
| age_band | 81 | 81 | 0 | all, under_6, 6_17 | all, under_6, 6_17 | PASS |
| living_arrangement | 81 | 81 | 0 | all, two_parents, one_parent | same | PASS |
| parent_nativity | 81 | 81 | 0 | all, any_foreign_born_parent, no_foreign_born_parent | same | PASS |
| parent_nativity_detail (new) | 81 | 81 | 0 | all, both_foreign_born, one_native_one_foreign_born | same | PASS |
| child_nativity | 81 | 81 | 0 | all, native, foreign_born | same | PASS |

- **2a Completeness**: every one of the 37 pinned cells appears in at least one served key
  (`cells used: 37`). For all five columns, `bronze_values_seen` equals the `map_used`
  keys (81/81). The live 2024 and 2020 group metadata list exactly 37 estimate cells, and
  their parsed composition is identical in both vintages (`assert cells24 == cells20`
  passed).
- **2c Contract cross-check**: `gold_values_produced` equals the contract `enum` for all
  five columns.
- **2d Unmapped**: 0 for all five columns.

### 2b Full map review (every entry, all five columns)

**Method.** Each live Census label was parsed on its own, independent of `LABEL_BY_CELL`
and `_UNDER_6_LEAVES`. For example, `B05009_010` "Estimate!!Total:!!Under 6
years:!!Living with two parents:!!One native and one foreign-born parent:" becomes
(under_6, two_parents, one-of-each parents, child all). From those tuples, the served
design was rebuilt from first principles:

- An 'all' age band or arrangement is the union of the specific cells.
- `any_foreign_born_parent` covers {both-foreign-born, one-of-each, foreign-born lone parent}.
- `no_foreign_born_parent` covers {both-native, native lone parent} at child 'all' only.
- `parent_nativity_detail` has non-'all' values only under (two_parents,
  any_foreign_born_parent).
- The subtotals 001/002/020 are served as published.

Executed result: `rows per geography: 81 published: 37 derived: 44` and
`manifest design == independent design: True 81`. Every entry below is therefore
semantically right: each row's member cells are exactly the cells whose Census labels
carry that (age, arrangement, parents, detail, child) combination. The 18 new detail
entries are bolded. Key: `u6` under_6, `two`/`one` = two_parents/one_parent,
`any_fbp`/`no_fbp`, `both_fb` = both_foreign_born, `one_each` =
one_native_one_foreign_born, `fb` foreign_born, `pub` = one published cell (published
margin), `sum` = one-step sum (zero-rule margin).

| Cells | age_band | living_arrangement | parent_nativity | parent_nativity_detail | child_nativity | Kind |
|---|---|---|---|---|---|---|
| 001 | all | all | all | all | all | pub |
| 004+014+022+032 | all | all | all | all | native | sum |
| 005+015+023+033 | all | all | all | all | fb | sum |
| 007+010+017+025+028+035 | all | all | any_fbp | all | all | sum |
| 008+011+018+026+029+036 | all | all | any_fbp | all | native | sum |
| 009+012+019+027+030+037 | all | all | any_fbp | all | fb | sum |
| 006+016+024+034 | all | all | no_fbp | all | all | sum |
| 003+021 | all | two | all | all | all | sum |
| 004+022 | all | two | all | all | native | sum |
| 005+023 | all | two | all | all | fb | sum |
| 007+010+025+028 | all | two | any_fbp | all | all | sum |
| 008+011+026+029 | all | two | any_fbp | all | native | sum |
| 009+012+027+030 | all | two | any_fbp | all | fb | sum |
| 007+025 | all | two | any_fbp | **both_fb** | all | sum |
| 008+026 | all | two | any_fbp | **both_fb** | native | sum |
| 009+027 | all | two | any_fbp | **both_fb** | fb | sum |
| 010+028 | all | two | any_fbp | **one_each** | all | sum |
| 011+029 | all | two | any_fbp | **one_each** | native | sum |
| 012+030 | all | two | any_fbp | **one_each** | fb | sum |
| 006+024 | all | two | no_fbp | all | all | sum |
| 013+031 | all | one | all | all | all | sum |
| 014+032 | all | one | all | all | native | sum |
| 015+033 | all | one | all | all | fb | sum |
| 017+035 | all | one | any_fbp | all | all | sum |
| 018+036 | all | one | any_fbp | all | native | sum |
| 019+037 | all | one | any_fbp | all | fb | sum |
| 016+034 | all | one | no_fbp | all | all | sum |
| 002 | u6 | all | all | all | all | pub |
| 004+014 | u6 | all | all | all | native | sum |
| 005+015 | u6 | all | all | all | fb | sum |
| 007+010+017 | u6 | all | any_fbp | all | all | sum |
| 008+011+018 | u6 | all | any_fbp | all | native | sum |
| 009+012+019 | u6 | all | any_fbp | all | fb | sum |
| 006+016 | u6 | all | no_fbp | all | all | sum |
| 003 | u6 | two | all | all | all | pub |
| 004 | u6 | two | all | all | native | pub |
| 005 | u6 | two | all | all | fb | pub |
| 007+010 | u6 | two | any_fbp | all | all | sum |
| 008+011 | u6 | two | any_fbp | all | native | sum |
| 009+012 | u6 | two | any_fbp | all | fb | sum |
| 007 | u6 | two | any_fbp | **both_fb** | all | pub |
| 008 | u6 | two | any_fbp | **both_fb** | native | pub |
| 009 | u6 | two | any_fbp | **both_fb** | fb | pub |
| 010 | u6 | two | any_fbp | **one_each** | all | pub |
| 011 | u6 | two | any_fbp | **one_each** | native | pub |
| 012 | u6 | two | any_fbp | **one_each** | fb | pub |
| 006 | u6 | two | no_fbp | all | all | pub |
| 013 | u6 | one | all | all | all | pub |
| 014 | u6 | one | all | all | native | pub |
| 015 | u6 | one | all | all | fb | pub |
| 017 | u6 | one | any_fbp | all | all | pub |
| 018 | u6 | one | any_fbp | all | native | pub |
| 019 | u6 | one | any_fbp | all | fb | pub |
| 016 | u6 | one | no_fbp | all | all | pub |
| 020 | 6-17 | all | all | all | all | pub |
| 022+032 | 6-17 | all | all | all | native | sum |
| 023+033 | 6-17 | all | all | all | fb | sum |
| 025+028+035 | 6-17 | all | any_fbp | all | all | sum |
| 026+029+036 | 6-17 | all | any_fbp | all | native | sum |
| 027+030+037 | 6-17 | all | any_fbp | all | fb | sum |
| 024+034 | 6-17 | all | no_fbp | all | all | sum |
| 021 | 6-17 | two | all | all | all | pub |
| 022 | 6-17 | two | all | all | native | pub |
| 023 | 6-17 | two | all | all | fb | pub |
| 025+028 | 6-17 | two | any_fbp | all | all | sum |
| 026+029 | 6-17 | two | any_fbp | all | native | sum |
| 027+030 | 6-17 | two | any_fbp | all | fb | sum |
| 025 | 6-17 | two | any_fbp | **both_fb** | all | pub |
| 026 | 6-17 | two | any_fbp | **both_fb** | native | pub |
| 027 | 6-17 | two | any_fbp | **both_fb** | fb | pub |
| 028 | 6-17 | two | any_fbp | **one_each** | all | pub |
| 029 | 6-17 | two | any_fbp | **one_each** | native | pub |
| 030 | 6-17 | two | any_fbp | **one_each** | fb | pub |
| 024 | 6-17 | two | no_fbp | all | all | pub |
| 031 | 6-17 | one | all | all | all | pub |
| 032 | 6-17 | one | all | all | native | pub |
| 033 | 6-17 | one | all | all | fb | pub |
| 035 | 6-17 | one | any_fbp | all | all | pub |
| 036 | 6-17 | one | any_fbp | all | native | pub |
| 037 | 6-17 | one | any_fbp | all | fb | pub |
| 034 | 6-17 | one | no_fbp | all | all | pub |

All 81 entries were checked. The new detail mappings are semantically right, as the live
labels show:

- `007` "Both parents foreign-born:" maps to `both_foreign_born`, and `010` "One native
  and one foreign-born parent:" maps to `one_native_one_foreign_born`.
- Their children follow the same split: `008`/`011` "Child is native" map to `native`, and
  `009`/`012` "Child is foreign-born" map to `foreign_born`.
- The 6-17 cells `025`-`030` mirror this exactly.

No detail row appears under one_parent or at living_arrangement 'all'. None exists
under `no_foreign_born_parent` either, and none of the 18 unpublished child-nativity
combinations is fabricated.

### 2e Asian / Pacific Islander conflation (Risk 1)

**N/A**: there is no `demographic` column and no race axis. Every categorical is a B05009
cell axis (the validator's `demographics` check reads "No demographic column
(skipped)").

### 2f Demographic mutual exclusivity (Risk 6)

**N/A** for demographics. The analogous risk here is a subtotal sitting beside its parts.
The new axis is guarded two ways:

- `parent_nativity_detail` has a total (`all`) that is the only value outside
  (two_parents, any_foreign_born_parent).
- Inside that pair, `both_foreign_born + one_native_one_foreign_born = all` exactly. The
  check `parent_nativity_detail_partitions_two_parent_foreign_born` evaluates 141,120
  groups (9 per geography) and returns 0.

A consumer who leaves the detail axis unpinned under (two_parents, any_fbp) gets 3 rows
per cell, and summing them doubles the count. The contract says so, and the dependent
filters cover it (see Validation Cross-Read).

### Row-count reconciliation

| Year | Bronze geographies (merged) | Filtered (SDU) | Gold geographies | Rows/geo | Gold rows |
|---|---|---|---|---|---|
| 2020-2024 (each) | 3,138 (1 + 159 + 182 + 2,796) | 2 (`00003` Fort Stewart, `99999` Remainder of Georgia) | 3,136 | 81 | 254,016 |
| Total | 15,690 | 10 | 15,680 | 81 | **1,270,080** |

The manifest `total_gold` is 1,270,080, and the actual parquet row count is 1,270,080
(`gold rows: 1270080 expected rows: 1270080`). The expansion factor 80.948
(= 254,016 / 3,138) is identical in every year. Every expected vintage (2020-2024) is
present. Rows by member count:

`[(1, 580160), (2, 454720), (3, 94080), (4, 94080), (6, 47040)]`

That is 37 published and 44 derived rows per geography x 15,680 geography-years.

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| (filename vintage) | year | MAPPED (Int32, vintage end year) |
| state + county | county_fips | MAPPED (county rows only) |
| school district (unified) | district_code | MAPPED (180 of 182 SDUs; `00003` / `99999` dropped, recorded as `filtered_explicit`) |
| state + county + tract | tract_geoid | MAPPED (tract rows only) |
| B05009 cell id: age | age_band | MAPPED |
| B05009 cell id: living arrangement | living_arrangement | MAPPED |
| B05009 cell id: parents' nativity (collapsed pair) | parent_nativity | MAPPED |
| B05009 cell id: two-parent parents' nativity (007/010, 025/028 families) | parent_nativity_detail | MAPPED (new in 1.1.0) |
| B05009 cell id: child's nativity | child_nativity | MAPPED |
| B05009_0XXE | children_count | MAPPED (Int64, key metric) |
| B05009_0XXM | children_count_moe | MAPPED (Float64) |
| NAME | - | CORRECTLY EXCLUDED (dimension attribute) |
| state (alone) | - | CORRECTLY EXCLUDED (constant "13") |

The gold parquet schema is exactly those 11 columns (`year, county_fips, district_code,
tract_geoid, age_band, living_arrangement, parent_nativity, parent_nativity_detail,
child_nativity, children_count, children_count_moe`). Nothing is fabricated: every gold
value traces to the named cells, as the full re-derivation shows.

## Value-Level Spot Checks

### Full re-derivation (all rows, all geographies, all vintages)

The re-derivation used its own code throughout: a batch merge in plain Python keyed on the
geography components (asserting equal `NAME` in both batches), cell composition from the
live labels, the SDU -> `district_code` map from the districts dimension (`district_type
== 'standard'`), and a zero-rule MOE of `sqrt(sum of squared non-zero-member margins +
(max zero-member margin)^2)`. Executed:

`joined: 1270080; only in gold: 0; only in expected: 0; count mismatches: 0; moe
mismatches (>1e-9): 0`
`detail rows: 282240 count mism: 0 moe mism: 0`, `detail rows by member count: [(1,
188160), (2, 94080)]`
`published rows moe integer-valued: True`

**1.0.0 parity.** The 1.0.0 gold still in R2 (`r2:georgia-data-gold/census/
children_of_immigrants/`, objects dated 2026-09-23) was copied read-only to the scratchpad
and joined to the new gold at `parent_nativity_detail = 'all'` on the old 8-column key:
`old rows 987840 ... joined 987840 only old 0 only new 0; count diffs 0 moe exact diffs 0`.

### Live Census API cross-check of the new cells

Cells 007-012 and 025-030 (E and M) were fetched from `api.census.gov/data/{v}/acs/acs5`
with the project key (never printed) and compared value by value with bronze:

| Vintage | Level | Rows | Values compared | Mismatches |
|---|---|---|---|---|
| 2020 | state / counties / districts | 1 / 159 / 182 | 24 / 3,816 / 4,368 | 0 / 0 / 0 |
| 2024 | state / counties / districts | 1 / 159 / 182 | 24 / 3,816 / 4,368 | 0 / 0 / 0 |
| 2022, 2024 | tracts in Gwinnett (135) + Clarke (059) | 220 + 34 each | 6,096 each | 0 |

### 4a Extreme rows (first)

- **Global max `children_count`**: gold `(2024, state, all x5) = 2,391,853 / 4344.0`.
  Bronze `acs5_2024_states_b1.json` `B05009_001E = 2391853`, `B05009_001M = 4344`.
  **MATCH** (published total with its published margin).
- **Global max `children_count_moe`**: gold `(2024, state, all, all, all, all, native) =
  2,311,706 / 14699.119735548793`. Bronze 004/014/022/032 E/M = `(449799, 5814),
  (272362, 5682), (975816, 8695), (613729, 8624)`, which sum to 2,311,706. The
  sqrt-sum-of-squares is 14699.1197. **MATCH**.
- **Max count among the new detail rows**: gold `(2024, state, all, two_parents, any_fbp,
  both_foreign_born, all) = 267,672 / 6326.0671`. Live API 2024 state `007 = (73213,
  2986)`, `025 = (194459, 5577)`. 73,213 + 194,459 = 267,672, and sqrt(2986^2 + 5577^2) =
  6326.0671. **MATCH**. This is also the detail rows' max margin. The largest sub-state
  detail value is Gwinnett 2021 `(all, both_foreign_born, all) = 68,194 / 3171.3551`.
- **Global min `children_count`** = 0 on 540,980 rows. 177,853 of them are detail rows:
  tract 165,319 of 251,640, district 6,717 of 16,200, county 5,817 of 14,310, state 0 of
  90. Each is a published 0 or a sum of published zeros (full re-derivation: 0
  mismatches).
- **Global min `children_count_moe`** = 2.0 on 83 rows (37 of them detail rows). Traced
  detail row: gold `(2020, tract 13033950900, 6_17, two_parents, any_fbp,
  one_native_one_foreign_born, all) = 1 / 2.0`. Bronze `acs5_2020_tracts_b2.json`
  "Census Tract 9509, Burke County, Georgia" `B05009_028E = '1'`, `B05009_028M = '2'`.
  **MATCH** (an extreme but real published cell). Its age-'all' parent
  `(all, ..., one_native_one_foreign_born, all)` = 010 `(0, 14)` + 028 `(1, 2)`. The
  gold value is `1 / 14.1421`, which is sqrt(2^2 + 14^2). **MATCH**.

### 4b Ordinary traces (single era; the new cells first)

| Trace | Bronze / live evidence (E, M) | Gold | Verdict |
|---|---|---|---|
| State 2024, all 27 two_parents x any_fbp rows | 007 (73213, 2986), 008 (66194, 2728), 009 (7019, 920), 010 (48757, 2062), 011 (48396, 2026), 012 (361, 186), 025 (194459, 5577), 026 (151931, 5090), 027 (42528, 2053), 028 (94884, 4067), 029 (91247, 3904), 030 (3637, 654) | e.g. `(under_6, both_fb, fb) = 7019 / 920.0`; `(all, one_each, all) = 143,641 / 4559.8611` [= 48757 + 94884; sqrt(2062^2 + 4067^2)]; `(all, all, all) = 411,313 / 7798.1702` (4-cell sum, unchanged from 1.0.0) | MATCH |
| Gwinnett `13135` 2024, 18 detail rows | 007 (17607, 1642), 010 (8358, 958), 012 (70, 73), 025 (49975, 2391), 027 (10638, 1147), 028 (17929, 1929), 030 (886, 482) | `(all, both_fb, all) = 67,582 / 2900.5250` [sqrt(1642^2 + 2391^2)]; `(all, one_each, fb) = 956 / 487.4967` [sqrt(73^2 + 482^2)]; `(under_6, one_each, fb) = 70 / 73.0` | MATCH |
| Appling tract `13001950100` 2024 (zero rule) | 007 (0, 14), 009 (0, 14), 010 (0, 14), 012 (0, 14), 025 (0, 14), 027 (0, 14), 028 (42, 61), 030 (0, 14) | `(all, both_fb, all) = 0 / 14.0` (both members zero: the larger margin, not the plain quadrature 19.80); `(all, one_each, all) = 42 / 62.5859` [sqrt(61^2 + 14^2)] | MATCH |
| Burke tract `13033950900` 2020 | 025 (0, 14), 028 (1, 2), 029 (1, 2), 030 (0, 14); 010/011/012 (0, 14) | `(6_17, one_each, all) = 1 / 2.0`; `(all, both_fb, all) = 18 / 26.9258` [007 (18, 23) + 025 (0, 14)] | MATCH |
| State headline 2020-2024 (manifest `state_headline_*`) | 6-cell any_fbp sums | 501,742 / 516,346 / 511,481 / 531,779 / 544,777; 2024 equals the structure doc's "544,777 (22.8%)" | MATCH |

Every other served row (the 63 pre-existing rows per geography) is covered by the full
re-derivation and by exact parity with the 1.0.0 R2 gold.

### 4c Sentinel year-attribution (Risk 3)

**N/A**. `year` comes only from the filename vintage (`FILE_RE`), and the bronze has no
year column. Every `20[0-2][0-9]` literal in transform.py is prose (docstrings, contract
text, `source_url`).

### 4d Aggregate-row reconciliation (Risk 4)

Aggregates at every level come from bronze; no geography is derived.

- **Counties and tracts**: the contract checks `county_rows_sum_to_state` and
  `tract_rows_sum_to_state` (now grouped by `parent_nativity_detail` too) pass on all 81
  categories x 5 years.
- **Bronze, independently**: the county sum and the sum of all 182 SDUs equal the state on
  all 12 detail cells in every vintage (`mismatches ... on the 12 detail cells (all
  vintages): 0`).
- **Districts** (excluded from the contract additivity check): the 180-district gold sum
  plus the two dropped SDUs closes exactly. For example, 2024 state `007 = 73,213` = gold
  180-district 72,979 + Fort Stewart 210 + Remainder 24, and `028 = 94,884` = 94,723 + 49
  + 112. The same identity holds exactly in 2020-2023.

### 4e Dedup tie-break (Risk 5)

**N/A**: single era with one file pair per (vintage, level).
`assert_no_natural_key_collisions` runs before `deduplicate_by_levels`, and
`grain_uniqueness` passes on the 9-column grain.

### 4f Suppression semantics

**N/A**: B05009 publishes no sentinels. Gold has 0 NULL counts and 0 NULL margins, and the
full re-derivation parsed every bronze value as an int with no negatives reaching gold. The
contract correctly declares `suppressed_to_null: false` and `zero_is_real: true`.

### Dependent filters (task item)

The contract declares `parent_nativity -> parent_nativity_detail` and
`living_arrangement -> parent_nativity_detail`. Carriers probed from the real gold:
`both_foreign_born: ('any_foreign_born_parent',)`, `one_native_one_foreign_born:
('any_foreign_born_parent',)`, `all: ('all', 'any_foreign_born_parent',
'no_foreign_born_parent')`, and likewise `('two_parents',)` for the arrangement link. Both
declarations are true to the data. `src/mcp/hierarchy.resolve_pins` was run on the live
registry spec (`census/acs/children_of_immigrants`, schema_hash `196580c375ec`, not
skipped):

- Detail `both_foreign_born` with default pins resolves to `{'parent_nativity':
  ['any_foreign_born_parent'], 'living_arrangement': ['two_parents']}`.
- A grouped detail breakdown resolves to the same pins, with the note "so every
  parent_nativity_detail value is listed once (its 'all' subtotal rows are excluded)".
- An explicit contradictory `living_arrangement = one_parent` or `parent_nativity =
  no_foreign_born_parent` is overridden to the carrier, with a note naming it.
- `parent_nativity = any_foreign_born_parent` alone leaves the detail at its 'all' default,
  so no double count.

The two notes' prose is accurate.

## Validation Cross-Read

- `_validation.json` 2026-09-26T03:04:46Z: **26 pass / 0 fail / 0 warning**.
  - `contract_parquet_schema` (20 files), `contract_quality_sql` ("All 25 contract quality
    checks pass"), `grain_uniqueness` (9-column grain incl. `parent_nativity_detail`), and
    `foreign_keys` (180 districts / 159 counties / 2,796 tracts all resolve) all pass.
  - `geography_nulling` x4, `null_rate_spikes`, `id_formatting`, and
    `canonical_vocabulary` also pass.
- Contract `schema_hash`: `196580c375ec6fbdc35b0483bc8f61fd557e701ef86ecd4c51db3fb16cf8fbb2`;
  `version: 1.1.0`. The contract CI lint (`scripts/check_contracts.py`): `94 fact
  contracts + 5 dimension contracts | lint+type-guard PASS`.
- **New and updated checks: correctness and coverage (executed probes).** Each check's
  literal contract SQL was run with its final predicate removed, to count the groups it
  actually evaluates:

| Check | Groups evaluated | Expected | Verdict |
|---|---|---|---|
| every_derived_moe_is_one_step_zero_rule_sum | 689,920 [by member count (2, 454720), (3, 94080), (4, 94080), (6, 47040)] | 44 derived rows x 15,680 | covers every derived row, headline 6-cell sum included |
| total_rollup_moe_is_sqrt_sum_of_squares | 47,040 | 3 x 15,680 | as described |
| age_rollup_moe_is_sqrt_sum_of_squares | 266,560 | 17 x 15,680 (detail rows included) | as described |
| arrangement_rollup_moe_is_sqrt_sum_of_squares | 94,080 | 6 x 15,680 | as described |
| parent_nativity_detail_partitions_two_parent_foreign_born | 141,120 | 9 x 15,680 | as described |
| age_bands_partition_to_all | 423,360 | 27 x 15,680 | extended to the detail axis |
| living_arrangements_partition_to_all | 329,280 | 21 x 15,680 | read at detail 'all', correct |
| child_nativity_partitions_subtotal | 376,320 | 24 x 15,680 (incl. 6 detail groups) | extended |
| parent_nativity_partitions_subtotal | 141,120 | 9 x 15,680 | read at detail 'all', correct |

- **Non-vacuity (mutation tests on a 2024 copy; baseline: all 0).**

| Mutation | Checks that fired |
|---|---|
| Headline 6-cell `(all, all, any_fbp, all, all)` MOE +1 (Gwinnett) | `every_derived` 1 (the only check that can see this row) |
| `(all, two, any_fbp, both_fb, native)` MOE +1 | `every_derived` 1, `age_rollup` 1 |
| `(under_6, two, any_fbp, all, fb)` (= 009 + 012) MOE +1 | `every_derived` 1 |
| `(all, all, all, all, native)` MOE +1 | `every_derived` 1, `total_rollup` 1 |
| Zero rule broken: Appling tract detail and headline rows set to the plain quadrature | `every_derived` 1 each (+ `age_rollup` on the detail row) |
| Detail count +1 | detail partition, age partition, child partition, `county_rows_sum_to_state` |
| Fabricated detail row under one_parent | `parent_nativity_detail_only_under_two_parent_foreign_born` 1, `eighty_one_rows_per_geography` 1, `every_derived` 3 |
| District `667` dropped | `one_hundred_eighty_districts_per_year` 1 |
| One detail row deleted | `eighty_one_rows_per_geography` 1, `every_derived` 3, `county_rows_sum_to_state` 1 |
| both_fb <-> one_each labels swapped in one county | only `county_rows_sum_to_state` (18) |

  The last row is inherent: an internally consistent label swap keeps every
  within-geography identity intact. That is why the semantic map review (2b) is done here,
  against the live labels.
- DuckDB `GREATEST` skips NULLs (`GREATEST(NULL, 3, NULL) = 3`), so the
  `total_rollup` zero-member branch is sound.
- **Memory**: `check_contract_quality_sql` on the full gold took 2.2 s at 792 MB peak RSS,
  under the validator's `memory_limit='4GB'`. `every_derived` alone took 0.86 s.
  `every_derived` does no self-join: it scans `{object}` twice (self rows + one fan-out
  against the 7-row `VALUES` table), about 249 rows per geography, about 3.9M rows in
  total. It is safe on the box and on the nightly `datacontract test`.
- **5b §4b masking audit**: the only masking helper is `_acs.null_sentinels`, run on all 74
  raw variables before any sum. The manifest has no `masked_values` section (0 events),
  which agrees with bronze (0 sentinels, 0 NULL gold values). Both metric columns'
  `null_meaning` say what a NULL would mean, and `no_null_margins` plus the auto `>= 0`
  checks keep a future mask enforceable. **PASS**.
- **5c §15b coverage judgment**: every real invariant is now enforced:
  - partitions on all five axes (with the detail axis nested correctly);
  - the two structural sparse-cross facts;
  - the 81-row shape plus exactly one non-NULL total;
  - the 180-district completeness;
  - county/tract additivity;
  - co-null margins;
  - the zero-rule margin on every one of the 44 derived rows.

  The previous review's Judgment Call 1 (4-member margin check) and Judgment Call 2
  (district-count check) are **resolved** (`total_rollup_*`,
  `one_hundred_eighty_districts_per_year`; both verified non-vacuous above). No gap
  remains. **PASS**.
- **5d v1 parity**, verbatim: `DIFFERS from v1 / v1: None / now:
  876ba2f42b506e6cab92cf5caffe9217ca5bffa40bfccb4040150a4e9ca37ed4`;
  `census keys in v1 baseline: []`. Result: **N/A - no v1 baseline**.

## Cross-Era Consistency

- Single era (vintages 2020-2024). The live group metadata for 2020 and 2024 parse to
  the identical 37-cell composition. No overlap years and no era boundary.
- Cross-year NULL sweep (Risk 2): `3c sweep flags: 0`; 0 NULLs in every column in every
  year.
- **Year-over-year continuity** (state, all 81 rows, 4 adjacent pairs): the adjacent ratio
  runs from 0.788 to 2.063, and no 10x jump appears anywhere.
  - Only one row exceeds 1.5: `(under_6, two_parents, any_fbp, one_native_one_foreign_born,
    foreign_born)`, which is cell 012: 150 -> 224 -> 222 -> 175 -> **361**.
  - Bronze and the live API agree on it: the structure doc lists `B05009_012 | 150 | 224 |
    222 | 175 | 361 | 186`, and the live 2024 value is `('361', '186')`.
  - It is a tiny cell whose 2024 value sits inside its ±186 margin: sampling noise in an
    extreme-but-real published value, not a scale or cumulative-publication artifact.
  - Every other detail row moves within 0.91-1.14 per year. For example, `(all,
    both_foreign_born, all)` runs 263,461 -> 267,672 and `(all, one_native_one_foreign_born,
    all)` runs 122,274 -> 143,641.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | `_acs.require_columns` hard-fails on any of the 74 pinned variables. The module asserts every pinned cell lands in at least one served row and that `(PUBLISHED_ROWS, DERIVED_ROWS) == (37, 44)`. |
| Era routing | N/A / PASS | Single era. `FILE_RE` rejects unexpected names, and unknown levels raise. |
| Filter logic logged + justified | PASS | Only the SDU drop: 2 rows a year, recorded with the reason naming `['00003', '99999']`. The new `one_hundred_eighty_districts_per_year` now pins the result. |
| Normalization map completeness | PASS | 81/81 compositions reproduced from the live labels. The detail axis is present only where the source splits it. |
| `strict=False` casts | PASS | Metric casts are `strict=True`. |
| Dedup keys + tie-break | PASS | `DEDUP_KEYS` and `NATURAL_KEYS` include `parent_nativity_detail`. The collision guard runs before dedup, and no duplicates exist. |
| Year extraction | PASS | Filename vintage only. |
| §4b masking (5b) | PASS | See Validation Cross-Read. |
| One-step derived sums | PASS | `_build_row_cells` builds every rollup from its finest published cells, never from derived rows. This is verified in the data by `every_derived` and the full re-derivation. |
| Dependent filters | PASS | Both declarations match the gold carriers, and pin resolution is correct (above). |
| Contract prose | MEDIUM | The stale `limitations` sentence (Fix 1). |
| Contract version | LOW (judgment) | Minor bump for a grain change (Judgment Call 1). |

## Required Fixes

### Fix 1: `limitations` still calls every two-parent `any_foreign_born_parent` row "derived", including the 12 published detail cells
- **Severity**: MEDIUM
- **Issue**: The served `limitations` (REST schema endpoint and MCP `describe_dataset`;
  offset 942 of 2,684 characters, so outside Data Talk's 500-character digest prefix) keeps
  a 1.0.0 sentence. It was true when two-parent `any_foreign_born_parent` was always the
  sum 007 + 010, and it is false in 1.1.0: "every other age_band 'all' or
  living_arrangement 'all' row, **and every any_foreign_born_parent row under
  two_parents, is derived** as the exact sum of published B05009 cells with a Census
  sqrt-sum-of-squares margin under the zero-estimate rule (non-integer, served as a
  float)". The 12 detail rows at a specific age band, (under_6 / 6_17, two_parents,
  any_foreign_born_parent, both_foreign_born / one_native_one_foreign_born, *), are single
  published cells (007-012, 025-030) with published integer margins. A grounded answer
  would describe their margins as derived approximations. The same contract's
  `children_count` description already states it correctly: derived rows are "two-parent
  any_foreign_born_parent rows at parent_nativity_detail 'all'".
- **Evidence**: The bronze doc cell table lists `B05009_007 | Total:!!Under 6 years:!!Living
  with two parents:!!Both parents foreign-born: | 3` as a published cell. Its "As built"
  note says "`both_foreign_born` (007 / 025) vs `one_native_one_foreign_born` (010 /
  028), each with its child-nativity cells". Gold `(2024, state, under_6, two_parents,
  any_foreign_born_parent, both_foreign_born, all) = 73,213 / 2986.0` equals the published
  `B05009_007E/M = 73213 / 2986` (live API), not a sum. Executed: `detail rows by member
  count: [(1, 188160), (2, 94080)]`, so 12 of the 18 detail rows per geography are
  single-cell.
- **Location**: `LIMITATIONS` in `src/etl/census/acs/children_of_immigrants/transform.py`,
  the sentence beginning "The three published subtotals ...".
- **Suggested fix**: replace ", and every any_foreign_born_parent row under two_parents,"
  with ", and every two_parents x any_foreign_born_parent row at parent_nativity_detail
  'all' (007 + 010, 025 + 028),". Optionally add "(the parent_nativity_detail rows at a
  specific age band are the published cells 007-012 / 025-030 with published margins)".
  Re-run the transform to re-emit the contract. Prose sits outside `schema_hash`: no
  version bump, and the parquet does not change.

## NEEDS_JUDGMENT

### Judgment Call 1: minor (1.1.0) vs major version for a change that adds a column to the grain
- **Severity if confirmed**: LOW
- **Suspicion**: The written policy (root `CLAUDE.md`, and `data-cleaning-standards`
  "version / schema_hash policy") puts "changed grain" among breaking changes that need a
  **major** bump. 1.1.0 adds `parent_nativity_detail` to `primaryKey`, taking the grain
  from 8 to 9 columns and the rows per geography from 63 to 81.
  - The REST fact routes apply only explicit filters (no `total_value` default pin in
    `src/api`).
  - So a REST/MCP `query_dataset` consumer who filters `living_arrangement=two_parents &
    parent_nativity=any_foreign_born_parent` without pinning the new column now gets 3 rows
    per (age, child) where 1.0.0 returned 1.
  - Summing them doubles the count, and any client keyed on the old 8-column grain sees
    duplicate keys.
- **Evidence available**:
  - All 987,840 1.0.0 rows are byte-identical at `parent_nativity_detail = 'all'` (R2
    parity above).
  - Data Talk, the Data Explorer, and MCP `recommended_query` pin totals by default, and
    the dependent filters resolve correctly.
  - The same wave's sibling `foreign_born_population` made the identical call and
    documented it (transform.py:1158-1164: "'all' value carries every 1.0.0 row unchanged
    ... so it is served as an additive minor bump").
- **Why uncertain**: this is a policy interpretation. The project is consistently treating
  "a new total-bearing categorical whose total carries every prior row unchanged" as
  additive, while the written rule says grain changes are major. The data is correct
  either way.
- **Location**: `write_data_dictionary(..., version="1.1.0")` in transform.py;
  `data-cleaning-standards` SKILL.md "version / schema_hash policy"; the root `CLAUDE.md`
  "`version` / `schema_hash` policy".
- **If confirmed, suggested fix**: my recommendation is to keep 1.1.0 (consistent with
  `foreign_born_population`) and amend both policy texts. The amendment would say that
  adding a grain categorical with a `total_value` that carries every prior row unchanged
  is a minor bump, and that the contract must name the total to pin. The alternative is to
  bump both topics to 2.0.0.

## Notes

- `schema_hash` `196580c375ec6fbdc35b0483bc8f61fd557e701ef86ecd4c51db3fb16cf8fbb2`;
  contract `version 1.1.0`; validation 26 pass / 0 fail / 0 warning (25 contract quality
  checks).
- The current gold sha256 is
  `876ba2f42b506e6cab92cf5caffe9217ca5bffa40bfccb4040150a4e9ca37ed4`. It no longer
  matches the approved baseline `622731da1e06922507652e4cb5a1824de947d9656c33a0b9959afb77d6d9e70d`
  in `topic-status.yaml`, which is expected; the topic needs re-approval.
- **Deploy order.** R2 still holds the 1.0.0 parquet, which has no `parent_nativity_detail`
  column (objects dated 2026-09-23). The 1.1.0 contract must not reach production before
  `rclone copy data/gold/census/children_of_immigrants r2:georgia-data-gold/census/children_of_immigrants`,
  and Railway needs a restart after the copy, because parquet metadata is cached per
  process.
- **Resolved from the previous review**:
  - Fix 1 (the `age_band` description mislabeled 002/020): now reads "... the published
    B05009 total (cell 001); under_6 and 6_17 at that pin are the published subtotals 002
    and 020 ...".
  - Judgment Calls 1 and 2: resolved (above).
  - The "two-parent detail not served" item: resolved by `parent_nativity_detail`.
- **Optional prose polish (not fixes; the data and checks are right):**
  - The `living_arrangement` description's "two_parents + one_parent = all on every row
    combination" and `parent_nativity`'s "any + no = all at child_nativity 'all'" now hold
    only at `parent_nativity_detail = 'all'`. At a detail value only the two_parents /
    any_fbp row exists, so the claim is vacuous there, not false; the checks are
    correctly scoped.
  - The `children_count` description's "(age_band, living_arrangement, parent_nativity,
    child_nativity) cell" tuple omits the new axis. The same description does name the
    detail rows.
  - `every_derived`'s description says "one scan"; it is two scans (self rows + fan-out).
  - `total_rollup_*` is subsumed by `every_derived`. That is harmless; it is kept as the
    targeted 4-member check the previous review asked for.
- **Zero rule.** The "largest zero margin" branch is degenerate in this table: a
  geography's zero cells share one margin (14 at tract level in the traces). The rule
  still matters, since 14.0 is served, not 14*sqrt(k), and the mutation test shows
  `every_derived` rejects the plain quadrature.
- **Consumer note (not verified in a browser; headless box).** `web/src` does not read
  `dependent_filter`, so a Data Explorer breakdown by `parent_nativity_detail` under the
  default `parent_nativity` / `living_arrangement` = 'all' sentinels would likely show no
  non-'all' series. This is the same pre-existing pattern as `child_nativity` under
  `no_foreign_born_parent` and `foreign_born_population`'s detail axis. Data Talk and MCP
  resolve it through the dependent filters (verified above).
- **Code quality (out of scope here; for `/review-transform`).** transform.py keeps a
  local `merge_batches`. `src/etl/census/CLAUDE.md` says to use the shared
  `_acs.merge_batches` ("never a per-topic copy"). Its behavior was verified correct in
  the previous review's shuffle test, and it is independently reproduced here.

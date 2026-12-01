# Data Review: foreign_born_population

**Date**: 2026-09-25
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

This is a re-review after the additive 1.0.0 -> 1.1.0 change, which adds the `native_birthplace_detail` axis (B05002 cells 005-008 and 010-012). The gold values are accurate:

- An independent rebuild from the raw bronze JSON reproduces all **533,120** gold rows exactly, with 0 count and 0 margin mismatches. That includes all 109,760 new detail rows.
- The 423,360 rows served in 1.0.0 are identical, count and margin, to the live R2 gold. This was re-verified here by downloading the current R2 parquet.
- The seven new cells match the **live Census API**, estimate and margin, at state (2020, 2024), county (Gwinnett 2024, Appling 2022, Fannin 2023), tract (Cobb 302.45 2024, Chatham 107.04 2022) and district level (DeKalb 2021, Gwinnett 2021).
- The new quality checks were mutation-tested and each one fires. The new `place_of_birth -> native_birthplace_detail` dependent filter resolves correctly in both the MCP layer and the Data Talk executor.

v1 parity is N/A: there is no v1 baseline for the census domain.

There is one LOW fix: served prose still describes the 1.0.0 three-axis cell. There are two LOW judgment calls:
- whether a new grain column should bump the major version, since the written policy says "changed grain" means major;
- a `citizenship_status = 'native'` pin still returns "not available" for native place-of-birth rows. This carries forward from the last review, and the new axis widens it.

## Manifest Verification

| Column | Map entries | Bronze values seen | Unmapped | Contract enum match | Status |
|---|---|---|---|---|---|
| `citizenship_status` | 34 | 34 | 0 | `gold_values_produced` = enum {all, native, foreign_born, naturalized, noncitizen} | PASS |
| `place_of_birth` | 34 | 34 | 0 | = enum {all, born_in_state, born_other_state, native_born_abroad, foreign_born} | PASS |
| `region_of_birth` | 34 | 34 | 0 | = enum {all + 6 regions} | PASS |
| `native_birthplace_detail` | 34 | 34 | 0 | = enum {all, other_state_northeast, other_state_midwest, other_state_south, other_state_west, puerto_rico, us_island_areas, born_abroad_of_american_parents} (set-equal; manifest lists it sorted) | PASS |

The four maps share one key: the source cell(s) behind each served row. The previous review's key collision is fixed (its Fix 2): cell 013 now appears as two keys, `B05002_013@citizenship_status` and `B05002_013@place_of_birth`, so all four maps are 1:1 over the 34 served rows.

I checked every entry against the Census label. The labels were re-read from `groups/B05002.json` on the live API for 2020, 2021, 2022, 2023 and 2024, and are identical in every vintage for 005-012:

| Manifest key | citizenship | place_of_birth | region | native_birthplace_detail | Census label | Correct? |
|---|---|---|---|---|---|---|
| `B05002_001` | all | all | all | all | Total: | Yes |
| `B05002_002` | native | all | all | all | Total:!!Native: | Yes |
| `B05002_013@citizenship_status` | foreign_born | all | all | all | Total:!!Foreign-born: | Yes |
| `B05002_014` | naturalized | all | all | all | Foreign-born:!!Naturalized U.S. citizen | Yes |
| `B05002_021` | noncitizen | all | all | all | Foreign-born:!!Not a U.S. citizen | Yes |
| `B05002_003` | all | born_in_state | all | all | Native:!!Born in state of residence | Yes |
| `B05002_004` | all | born_other_state | all | all | Native:!!Born in other state in the United States: | Yes |
| `B05002_009` | all | native_born_abroad | all | all | Native:!!Born outside the United States: | Yes |
| `B05002_013@place_of_birth` | all | foreign_born | all | all | Total:!!Foreign-born: | Yes |
| `B05002_015..020` | naturalized | all | europe..northern_america | all | Naturalized U.S. citizen!!{Europe, Asia, Africa, Oceania, Latin America, Northern America} | Yes (table order) |
| `B05002_022..027` | noncitizen | all | europe..northern_america | all | Not a U.S. citizen!!{same six} | Yes |
| `B05002_0{15..20}+B05002_0{22..27}` | foreign_born | all | same region as its members | all | derived sum | Yes |
| **`B05002_005`** | all | born_other_state | all | **other_state_northeast** | ...Born in other state in the United States:!!Northeast | Yes |
| **`B05002_006`** | all | born_other_state | all | **other_state_midwest** | ...!!Midwest | Yes |
| **`B05002_007`** | all | born_other_state | all | **other_state_south** | ...!!South | Yes (Georgia itself is 003, so "South" means other Southern states, as the contract says) |
| **`B05002_008`** | all | born_other_state | all | **other_state_west** | ...!!West | Yes |
| **`B05002_010`** | all | native_born_abroad | all | **puerto_rico** | ...Born outside the United States:!!Puerto Rico | Yes |
| **`B05002_011`** | all | native_born_abroad | all | **us_island_areas** | ...!!U.S. Island Areas | Yes |
| **`B05002_012`** | all | native_born_abroad | all | **born_abroad_of_american_parents** | ...!!Born abroad of American parent(s) | Yes |

**2a completeness.** All 27 documented cells now enter a map. The 1.0.0 exclusion of 005-008 and 010-012 is gone, and the transform's `assert {c for cells in ROW_CELLS.values() for c in cells} == set(LABEL_BY_CELL)` guarantees no pinned cell goes unused. **2d:** the unmapped count is 0 on all four columns.

**2e Asian / Pacific Islander:** N/A. There is no `demographic` column (`demographic column present: False`). **2f mutual exclusivity:** N/A for `demographic`. The new axis follows the same nested design as `region_of_birth`: non-`all` values appear only under their own parent. That is enforced by `native_birthplace_detail_nests_under_its_place_of_birth` and exposed through the new `dependent_filter`. The partitions are exact (see 4d).

**Row-count reconciliation** (manifest `row_counts`; all five vintages are identical):

| Year | Bronze rows (1 + 159 + 182 + 2,796) | Filtered (SDU drop) | Geographies | x 34 rows | Gold | Status |
|---|---|---|---|---|---|---|
| 2020-2024 (each) | 3,138 | 2 (`00003` Fort Stewart, `99999` Remainder of Georgia) | 3,136 | 106,624 | 106,624 | PASS |
| Total | 15,690 | 10 | 15,680 | 533,120 | 533,120 | PASS |

- The expansion factor 33.978 = 34 x 3,136 / 3,138.
- Parquet row count 533,120 = manifest `total_gold` = the independent rebuild's expected count.
- Per-level gold rows each year: states 34, counties 5,406, districts 6,120, tracts 95,064.
- Each of the 7 detail values has exactly 3,136 rows per year.
- There is no `read_loss` section (zero events).

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| filename vintage | `year` | MAPPED |
| `state` + `county` | `county_fips` | MAPPED (159/159 resolve) |
| `school district (unified)` | `district_code` | MAPPED via the standard-district SDU map (180/180; e.g. SDU 02550 -> 667 Gwinnett County, standard, not its 5 charters) |
| `state` + `county` + `tract` | `tract_geoid` | MAPPED (2,796/2,796) |
| `B05002_001/002/013/014/021` ids | `citizenship_status` | MAPPED |
| `B05002_001/003/004/009/013` ids | `place_of_birth` | MAPPED |
| `B05002_015-020`, `022-027` ids | `region_of_birth` | MAPPED |
| **`B05002_005-008`, `010-012` ids** | **`native_birthplace_detail`** | **MAPPED (new in 1.1.0)** |
| `B05002_*E` | `population_count` | MAPPED (Int64, key metric) |
| `B05002_*M` | `population_count_moe` | MAPPED (Float64; the 7 new rows carry published margins cast unrounded) |
| `NAME` | - | CORRECTLY EXCLUDED (dimension attribute) |
| `state` (alone) | - | CORRECTLY EXCLUDED (constant "13") |

Every gold column traces back to bronze. The structure doc's Gold Schema Classification now lists `native_birthplace_detail` and a Float64 margin, and gold agrees with it.

**Contract prose fidelity (contradictions vs `bronze-data-structure.md`).**
- There are no contradictions with the bronze doc.
- The `limitations` sentence "The finer native birthplace cells ... are not served" was correctly removed.
- The new `native_birthplace_detail` description agrees with the doc's cell table and "Mutual exclusivity design" section. Its gloss on U.S. Island Areas (American Samoa, Guam, Northern Mariana Islands, U.S. Virgin Islands) and on born abroad of American parent(s) matches Census usage.
- `purpose` now describes the new breakdowns.

Three served strings are now **self-inconsistent with the 1.1.0 grain**; see Fix 1:
- `population_count.description` names "the (citizenship_status, place_of_birth, region_of_birth) cell";
- `population_count_moe.null_meaning` says "the all / all / all row";
- `sparse_axes_follow_the_cross_design` says "three-axis design".

## Value-Level Spot Checks

All bronze values below are quoted from the raw API JSON (`acs5_{vintage}_{level}_b1.json`; cells 005-012 are all in batch 1).

**Full-coverage reconciliation (supersedes sampling).** An independent script rebuilt the expected gold from the raw JSON (`recon.py` in the scratchpad). It used a plain dict merge of the batches, no `_acs` helpers, and the standard-district SDU map read directly from the districts dimension. The executed output:

```
raw bronze rows: 15690 expected gold rows: 533120 actual gold rows: 533120
only in expected: 0
only in gold: 0
count mismatches: 0  moe mismatches: 0
detail rows compared: 109760 count mismatches: 0 moe mismatches: 0 detail moe nulls: 0
```

**1.0.0 rows unchanged (vs served R2 gold).** `rclone copy r2:georgia-data-gold/census/foreign_born_population` (read-only, to the scratchpad), then joined on the 7-column 1.0.0 grain against the new gold at `native_birthplace_detail = 'all'`:

```
old rows 423360 ... new detail=all rows 423360
unmatched: 0   count diffs: 0   moe diffs: 0
```

The manifest `metric_stats` (per-year min, max and null count of both metrics) are also identical between the R2 1.0.0 manifest and the new one. None of the global extremes moved onto a new row.

**4a - Extreme-row traces.**
- **Global extremes** of both metrics are unchanged from 1.0.0 and sit on 1.0.0 rows, which are byte-identical to the previously reviewed gold. Examples: the state total 10,940,407 (2024) and margin max 19,226 = `B05002_004M` (2024).
- **Extremes within the new detail rows**, traced:

| Year | Which | Gold row | Bronze | Verdict |
|---|---|---|---|---|
| 2024 | detail MOE max | state other_state_south 1,851,306 +/- 14,763 | `Georgia` `B05002_007E=1851306 B05002_007M=14763` | MATCH (and live API: 1851306 +/- 14763) |
| 2020 | detail MOE max | state other_state_south 1,803,838 +/- 12,465 | `B05002_007E=1803838 B05002_007M=12465` (live API identical) | MATCH |
| 2022 | detail MOE min | tract 13051010704 us_island_areas 12 +/- 1.0 | `Census Tract 107.04; Chatham County; Georgia` `B05002_011E=12 B05002_011M=1` | MATCH. An unusual 12 +/- 1, confirmed as source-published on the live 2022 API (`'B05002_011E': '12', 'B05002_011M': '1'`) |
| 2024 | detail MOE min | tract 13015960802 puerto_rico 1 +/- 2.0 | `Census Tract 9608.02; Bartow County; Georgia` `B05002_009E=1 009M=2 010E=1 010M=2 011E=0 011M=14 012E=0 012M=14` | MATCH on all 4 native_born_abroad rows |
| 2020 | detail MOE min | county 13111 puerto_rico 1 +/- 2.0 | `Fannin County, Georgia` `B05002_009E=106 009M=70 010E=1 010M=2 011E=0 011M=26 012E=105 012M=70` | MATCH on all 4 rows |

**4b - Ordinary traces vs the live Census API** (estimate and margin, all 7 new cells; the executed script printed `MATCH` for each):
- **State 2024:** `B05002_005..008` = 751,738 / 724,780 / 1,851,306 / 369,014 (+/- 9,662 / 9,502 / 14,763 / 7,350); `010..012` = 40,025 / 11,369 / 122,687 (+/- 2,713 / 1,650 / 3,381). Gold is identical. These also equal the structure doc's state table.
- **State 2020:** 713,861 / 700,154 / 1,803,838 / 336,500 and 35,323 / 11,394 / 103,321. MATCH.
- **Gwinnett County 2024:** 78,887 / 63,704 / 139,254 / 30,592 and 7,073 / 1,674 / 13,792. MATCH.
- **Appling County 2022:** 262 / 324 / 1,866 / 324 and 0 +/- 23 / 8 +/- 11 / 34 +/- 44. MATCH.
- **Cobb tract 302.45, 2024:** 571 / 484 / 942 / 158 and 0 +/- 14 / 0 +/- 14 / 48 +/- 42. MATCH.
- **Fannin County 2023:** 2,454 / 2,321 / 7,290 / 557 and 167 / 12 / 0. MATCH.
- **District level:**
  - DeKalb County School District 2021 (SDU 01740 -> 644): 59,172 / 49,053 / 122,733 / 20,970 and 1,213 / 2,202 / 7,017. MATCH.
  - Gwinnett County School District 2021 (SDU 02550 -> 667): 79,899 / 65,843 / 144,426 / 30,463 and 5,832 / 1,238 / 12,793, with margins 4,233 / 3,396 / 5,196 / 2,753 and 1,498 / 458 / 1,287. MATCH.

**4c - Sentinel year-attribution:** N/A. The only year source is the filename (`FILE_RE`), and the files contain no year-bearing strings.

**4d - Aggregate reconciliation (Risk 4).**
- **The new partitions hold exactly across all of bronze**, including the two dropped SDUs: `bronze rows scanned 15690; partition violations (005-008=004, 010-012=009): 0; sentinels in 7 cells E/M: 0; other negatives: 0`.
- **Geographic tiling of the new rows:** for all 35 (year x detail value) groups, the county sum and the tract sum both equal the state row. The sum of the 180 district rows plus the two dropped SDUs (read from bronze) also equals the state row, so there are 0 failures. For example, 2024 other_state_south: districts 1,843,764 + Fort Stewart 2,652 + Remainder of Georgia 4,890 = 1,851,306 (state). The detail rows involve no derived arithmetic, since every row is a single published cell.
- **Existing derived rows:** the `foreign_born x region` rows are unchanged, as the R2 comparison above shows. Their margin identity is now authored and passes (`derived_region_moe_is_sqrt_sum_of_squares`), which was Fix 1 of the last review.

**4e - Dedup tie-break:** N/A. There is a single era and no overlap years. `assert_no_natural_key_collisions` runs on the 8-column key before `deduplicate_by_levels`, and gold has exactly 34 x 3,136 rows per year.

**4f - Suppression semantics.**
- The 7 new cells carry no sentinel in any file (see 4d), and the 109,760 detail rows have 0 NULL margins.
- The only mask is still `B05002_001M`. The manifest `masked_values` has 20 events totalling 1,455: 289 / 293 / 293 / 290 / 290 per year, which equals gold's NULL-margin count per year, and all of them are on the (all, all, all, all) row.

## Validation Cross-Read

`_validation.json` (2026-09-26T02:57:55Z) passed with **26 pass / 0 fail / 0 warning**.
- `contract_parquet_schema` passes on 20 files.
- `grain_uniqueness` passes on the 8-column grain, now including `native_birthplace_detail`.
- `contract_quality_sql` passes all 21 checks: 7 auto-derived (including the new `native_birthplace_detail_in_allowed_values`) and 14 authored.
- `foreign_keys` passes: 180 districts, 159 counties and 2,796 tracts resolve.
- `geography_nulling` passes at all 4 levels.

Freshness: transform mtime 02:57:47Z < manifest 02:57:55.808Z < validation 02:57:55.969Z, so the artifacts are fresh. `check_bronze_freshness.py` reports `PASS: all 40 bronze file checksums match; no unanalyzed files`. The contract `schema_hash` is `4cbef1370749d83d38a030933cf8136f133d121d03a7ad3e1b723c9ef53c6a6e` at version 1.1.0; in 1.0.0 it was `8e80b71b...`.

**New and updated checks, mutation-tested.** Each check was run against a DuckDB copy of gold with one defect injected; the 2024 Gwinnett row was the target:

| Injected defect | Checks that fired |
|---|---|
| puerto_rico count +1 | `native_birthplace_detail_partitions_its_parent`, `county_rows_sum_to_state` |
| puerto_rico row moved under born_other_state | `..._nests_under_its_place_of_birth`, `county_rows_sum_to_state` |
| detail row relabeled `citizenship_status = native` | `..._nests_...`, `sparse_axes_...`, `county_rows_sum_to_state` |
| detail row given place_of_birth `all` | `..._nests_...`, `county_rows_sum_to_state` |
| us_island_areas row deleted | `thirty_four_rows_per_geography`, `county_rows_sum_to_state` |
| other_state_south margin NULLed | `moe_null_only_on_controlled_total` |
| northeast / midwest counts swapped | `county_rows_sum_to_state` (only at county and tract level; the full bronze reconciliation above rules out any swap) |

- The rename `twenty_seven_rows_per_geography` -> `thirty_four_rows_per_geography` is correct: 5 + 4 + 18 + 7 = 34.
- The `native_birthplace_detail = 'all'` filter added to `place_of_birth_partition_sums_to_all` is needed. Without it, every group has 11 parts, fails the `n_parts = 4` guard, and is silently skipped. I checked that the check with the filter removed returns 0 violations on gold, meaning it would be vacuous. The filter keeps the check live.
- `native_birthplace_detail` was correctly added to the GROUP BY of `county_rows_sum_to_state` and `tract_rows_sum_to_state`. Without it the detail rows would be mixed into the per-cell sums.

**Dependent filter (`place_of_birth -> native_birthplace_detail`).** Exercised on the real contract and local gold:
- **Carriers probe:** each of the 7 values is carried by exactly one parent (`puerto_rico: ('native_born_abroad',)`, `other_state_midwest: ('born_other_state',)`, ...), and `all` is carried by all 5.
- **`resolve_pins`:** `native_birthplace_detail=puerto_rico` sets `place_of_birth=native_born_abroad`. A grouped listing of all 7 values sets `place_of_birth=[born_other_state, native_born_abroad]` with each value listed once.
- **Data Talk executor:** "puerto_rico" returns 40,025 +/- 2,713 with filters `{citizenship_status: all, place_of_birth: native_born_abroad, region_of_birth: all, native_birthplace_detail: puerto_rico}`. `group_by native_birthplace_detail` returns the 7 rows. `place_of_birth=born_other_state` default-pins the detail to `all` and returns 3,696,838 (one row, no double count). Gwinnett "other_state_midwest" returns 63,704.
- **Existing Data Talk dependent-filter tests** still pass: `tests/datatalk/test_dependent_filters_live.py` 7/7, including the FBP `region_of_birth=asia` case (368,869).
- **Known gap:** an explicit `citizenship_status=native` pin still returns nothing; see Judgment Call 2.

**5b - Masking audit.** There is one helper, `_acs.null_sentinels`, applied to the 54 raw cells before any sum. It is recorded (20 events, 1,455 total), documented in `population_count_moe.null_meaning` and `limitations`, and enforced by `moe_null_only_on_controlled_total`, now keyed on all four `all`s, plus the auto non-negative check. PASS.

**5c - §15b coverage judgment.** Every invariant of the new axis is authored: nesting, both exact partitions, the row count per geography, co-null, and county and tract additivity. Both of the last review's items are resolved: the derived-MOE check is authored, and the manifest keys are distinct. No missing invariant.

**5d - v1 parity:** `N/A — no v1 baseline`. The executed output:

```
baseline has key: False
DIFFERS from v1
  v1:  None
  now: 44a5d0f5dee2671bdc4261e539617e8a6e37c02769a39862bcb1c78ad0494c72
```

## Cross-Era Consistency

There is a single era; cell ids and labels for 005-012 are identical in all five vintages on the live API. There are no overlap years.

- **Cross-year NULL sweep (3c):** `3c flags: 0`.
- **State-level year-over-year continuity of the new cells (3d):** adjacent-vintage ratios run from 0.923 to 1.067:

| Value | Ratios |
|---|---|
| other_state_northeast | 1.023, 1.013, 1.007, 1.010 |
| other_state_midwest | 1.008, 1.016, 1.003, 1.007 |
| other_state_south | 1.003, 1.012, 1.006, 1.005 |
| other_state_west | 1.025, 1.032, 1.013, 1.023 |
| born_abroad_of_american_parents | 1.055, 1.025, 1.053, 1.042 |
| puerto_rico | 1.022, 1.053, 1.067, 0.987 |
| us_island_areas | 1.035, 1.066, 0.923, 0.980 |

There is no 10x jump and no reverting 1.5-2x shift. The 1.0.0 cells are unchanged, so their continuity result from the last review stands.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | `_row_frame` selects explicitly. The assert that every pinned cell appears in `ROW_CELLS` now covers all 27. `require_columns` hard-fails on a missing variable. |
| Era routing | N/A | Single era; `FILE_RE` routes by (vintage, level). |
| Filter logic logged and justified | PASS | The SDU drop (2 per year) is recorded through `record_filtered`. Tiling with the dropped SDUs re-added is exact for the new rows. |
| Normalization map completeness | PASS | 34 `ROW_CELLS` entries, asserted to draw only from the pinned vocabularies, and `assert ROWS_PER_GEOGRAPHY == 34`. Every entry was verified semantically. `_DETAIL_PARENT_SQL` and `_DETAIL_COUNT_BY_PARENT` are generated from the same pinned dict, so the checks cannot drift from the design. |
| `strict=False` casts | PASS | `strict=True` is deliberate. |
| Dedup keys and tie-break | PASS | `NATURAL_KEYS` and `DEDUP_KEYS` include `native_birthplace_detail`, and the collision guard runs before dedup. |
| Year extraction | PASS | Vintage from the filename. |
| Batch join | PASS | 1:1 join on geography components, with hard-fails on row count and NAME. |
| §4b masking (5b) | PASS | See above. |
| Served prose vs 1.1.0 grain | LOW | Three strings still describe a three-axis cell (Fix 1). |

## Required Fixes

### Fix 1: Refresh served prose that still describes the 1.0.0 three-axis cell
- **Severity**: LOW
- **Issue**: In 1.1.0 the grain has four categoricals. Three strings still describe a row by three axes. A consumer or Data Talk reading "(all, born_other_state, all) cell" now matches 5 rows: the parent plus 4 Census-region rows. The values are right; only the grounding text is out of date.
- **Evidence**: The contract has four `primaryKey` categoricals (positions 5-8, `native_birthplace_detail` at 8). The stale strings:
  - `population_count.description`: "ACS 5-year estimate of the number of residents in the (citizenship_status, place_of_birth, region_of_birth) cell: the published B05002 cell, except that foreign_born x region rows are ..."
  - `population_count.short_description`: "Estimated residents in the nativity / citizenship / region-of-birth category."
  - `population_count_moe.null_meaning`: "the total population (the all / all / all row)". The co-null check it describes is now keyed on four `all`s.
  - The `sparse_axes_follow_the_cross_design` description: "Structural fact of the three-axis design".
- **Location**: `_contract_columns()` (`population_count` and `population_count_moe` entries) and the `sparse_axes_follow_the_cross_design` entry of `QUALITY_CHECKS` in `transform.py`.
- **Suggested fix**:
  - Name all four axes in the key metric's description, e.g. "(citizenship_status, place_of_birth, region_of_birth, native_birthplace_detail) cell". Include place of birth in its short_description.
  - Change "all / all / all row" to "all / all / all / all row".
  - Change "three-axis design" to "the citizenship / place-of-birth / region axes (native_birthplace_detail nesting is checked separately)".
  - These are prose changes: `schema_hash` and `version` are unaffected. Re-run the transform.

## NEEDS_JUDGMENT

### Judgment Call 1: 1.1.0 vs the written "changed grain => major" policy
- **Severity if confirmed**: LOW
- **Suspicion**: The version policy reads "Bump the minor version for additive backward-compatible changes (new column/metric) and the major version for breaking changes (renamed/removed/retyped column, changed grain)". That wording appears in `data-cleaning-standards` §`version`/`schema_hash` and in the root CLAUDE.md. This change adds a column *to the grain*, so the 1.0.0 seven-column key is no longer unique. A REST or MCP consumer that filters `place_of_birth=native_born_abroad&citizenship_status=all&region_of_birth=all` and does not know the new column now gets 4 rows instead of 1, and summing them double-counts. Executed MCP `query_dataset`: `4 rows; [('all','native_born_abroad','all',174081), (... 'born_abroad_of_american_parents',122687), (... 'puerto_rico',40025), (... 'us_island_areas',11369)]`, with no advisory.
- **Evidence available**:
  - Every 1.0.0 row is preserved byte-identical under `native_birthplace_detail = 'all'` (verified against R2).
  - Data Talk's `recommended_query` default-pins the new column to `all`, so a `place_of_birth=born_other_state` ask still returns the single 3,696,838 row.
  - `version` is informational only: it is shown in `/datasets` and MCP, while caches and Data Explorer drift detection key on `schema_hash`.
  - The repo has no precedent for adding a grain categorical. Every other 1.1.0/1.2.0 bump is a metric, metadata, or value-semantics change.
- **Why uncertain**: The change is additive in content, and the repo already treats new enum values as minor, even though those also grow unpinned query results. It is breaking only for a raw-API consumer who both leaves the new column unpinned and relies on the old key being unique. The policy text says "changed grain" without separating widening a grain from restructuring it.
- **Location**: `version="1.1.0"` and its comment in `main()` of `transform.py`.
- **If confirmed, suggested fix**: Either bump to `2.0.0` (the literal policy reading), or keep `1.1.0` and state in the version comment why a grain column whose total carries every prior row counts as additive. Then add that clarification to the policy text so the next grain widening is decided the same way. My recommendation is to keep 1.1.0 and write down the rationale: every served surface either pins the total by default or shows the column. A strict reading of the policy favors 2.0.0.

### Judgment Call 2: A `citizenship_status = 'native'` pin still hides native place-of-birth rows (carried forward, now wider)
- **Severity if confirmed**: LOW
- **Suspicion**: The native place-of-birth rows (`born_in_state`, `born_other_state`, `native_born_abroad`, and now all 7 detail values) are published only at `citizenship_status = 'all'`, although every one of them is a subset of `native`. A natural question such as "How many native-born Georgians were born in Puerto Rico?" can plan `citizenship_status=native`. Data Talk then answers "not available" for data that exists: 40,025 in 2024. The previous review's Judgment Call 1 raised the same shape for `born_in_state`; the new axis adds seven more ways to reach it.
- **Evidence available**: The executed Data Talk executor output (real contract, local gold):
  - `citizenship_status=native` + `native_birthplace_detail=puerto_rico` gives `kind='not_available'`, `no_rows_for={'citizenship_status': ['native'], 'place_of_birth': ['native_born_abroad'], ...}`.
  - `citizenship_status=native` + `place_of_birth=born_in_state` also gives `not_available`.
  - MCP `query_dataset` returns 0 rows with only the generic `empty_result` advisory.
  - The contract declares no `citizenship_status -> place_of_birth` pair, so no `dependent_filter_mismatch` advisory is emitted.
- **Why uncertain**: This is not a data-accuracy defect; the gold is correct. The cleanest fix is probably at platform level: `resolve_pins` could treat a subset-valued explicit primary as "re-pin to the total". That design sits outside this topic. Declaring `{primary: citizenship_status, dependent: place_of_birth}` would, per the `resolve_pins` code, produce a *conflict note* rather than a corrected answer, because the only carrier of each place value is the total `all`. The declaration would improve the refusal message but would not make the question answerable.
- **Location**: `dependent_filters=` in `main()` of `transform.py`; `src/mcp/hierarchy.py::resolve_pins` for the platform option.
- **If confirmed, suggested fix**: Either (a) add the `citizenship_status -> place_of_birth` dependent-filter entry, so users get "leave citizenship_status at 'all' for place-of-birth breakdowns" instead of a bare "not available"; or (b) raise a platform follow-up so `resolve_pins` re-pins a primary to its total when the dependent value's only carrier is that total. I recommend (a) now and (b) as a tracked follow-up.

## Notes

- **Contract and validation:** `schema_hash` `4cbef1370749d83d38a030933cf8136f133d121d03a7ad3e1b723c9ef53c6a6e`, version 1.1.0, previously `8e80b71bb788f3542ef409c0dabee37d2ed4f7f45adeb6532aa7dfdcd7e4d5a3` at 1.0.0. Validation is 26 pass / 0 fail / 0 warning; contract quality SQL is 21/21.
- **Re-approval is needed.** Gold now hashes to `44a5d0f5dee2671bdc4261e539617e8a6e37c02769a39862bcb1c78ad0494c72`, but `topic-status.yaml` still holds the 1.0.0 baseline `b4f453811198c97640a04bfee8ae9f734e9e9d0fc3f72ba341738d5e66e71b74`. `check_approved_topics.py` will report drift until `/approve-topic` is re-run. After the R2 `copy`, restart Railway, because a new parquet column otherwise stays stale in prod: parquet metadata is cached per process.
- **Wiki flag:** the served coverage grows by a native-birthplace breakdown (other-state Census region; Puerto Rico / Island Areas / born abroad of American parents). Per CLAUDE.md, flag Shane so the wiki positioning note can be updated if it lists this topic's breakdowns.
- **Last review's items:**
  - Fix 1 (derived-MOE check): resolved.
  - Fix 2 (manifest key collision): resolved.
  - Judgment Call 1: carried forward as Judgment Call 2 above.
- **Not verified here (headless):** how the Data Explorer (`web/src/lib/dashboard`, which does not read `dependent_filter`) renders a `native_birthplace_detail` breakdown while `place_of_birth` is at its default `all`. It likely shows an empty or single-`all` series, the same as the existing `region_of_birth` behavior under `citizenship_status = all`. That is a platform-wide pattern, not a finding for this topic.
- `row_counts.by_year.filtered` reads 0 and `filtered_explicit` reads 2. The SDU drops go through the explicit counter, which is the figure the reconciliation uses.

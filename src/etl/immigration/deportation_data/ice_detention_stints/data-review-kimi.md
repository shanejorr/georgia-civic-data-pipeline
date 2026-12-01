# Data Review: ice_detention_stints

**Date**: 2026-09-06
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 16 confirmed / 0 refuted / 0 unverifiable of 16 registered
**Must-fix count**: 0

## Summary

The transform's claims about Georgia ICE detention stints withstand independent recomputation from the 313 MB bronze parquet. Every registered quantitative claim — the Georgia row count, the two filter reasons, the full-cross-product state grid, the 159-county county grid, the suppression tally, and the facility-county resolution — was reproduced with fresh lazy scans and matched the manifest and contract. No required fixes.

## Universal Probes

- **P1 Grain uniqueness**: Natural key `{year, month, county_fips, demographic, arresting_agency_group, release_reason, citizenship_country}` is unique — `DUPLICATES: 0`.
- **P2 Vocabulary anti-joins**: No gold categorical value falls outside its contract enum for `month`, `demographic`, `arresting_agency_group`, `release_reason`, or `citizenship_country`.
- **P3 Marker/sentinel scan**: No suppression-marker survivors (`*`, `TFS`, `N/A`, `ALL`, `Statewide`, `NA`) in any gold string column.
- **P4 Reverse column lineage**: All 10 gold columns trace to bronze + derived columns:
  - `year`, `month` derived from `book_in_date_time`
  - `county_fips` from `state`/`county` + `add_county_fips`
  - `demographic` from `gender`
  - `arresting_agency_group` from `apprehension_final_program_group`
  - `release_reason` from `detention_release_reason`
  - `citizenship_country` from `citizenship_country`
  - `num_stints`, `num_stints_ended`, `avg_stint_length_days` derived from row counts / `book_out_date_time` / `stint_length_days`
  - Untraceable set: `{}`
- **P5 Ledger anchors**:
  - Manifest `total_gold`: 125,595; actual gold rows: 125,595
  - Manifest years: 2022–2026; actual gold years: 2022–2026
  - State rows: 124,800; county rows: 795

## Shadow Recomputation

All probes read bronze with `pl.scan_parquet`, the `state == 'GA'` filter, and a tight column projection pushed down; the full 3.2M-row national file was never materialized.

- **R1 Row ledger**:
  - Bronze Georgia rows: 134,281 (matches manifest `total_bronze` and bronze-data-structure.md).
  - By `book_in_date_time` year: 2021=31, 2022=6,021, 2023=20,976, 2024=21,151, 2025=42,134, 2026=43,968 (matches manifest `by_year` bronze counts).
  - Pre-coverage (`book_in_date_time < 2022-10-01`): 1,597 (matches manifest).
  - `duplicate_drop_row = true`: 749 (matches manifest).
  - Base after both filters: 131,935.
  - Filter reason totals: 1,597 + 749 = 2,346 (matches manifest `filtered_explicit_by_reason`).

- **R2 Category tally** (bronze distinct values vs manifest maps):
  - `gender`: 3 bronze values, all present in manifest `demographic` map, unmapped=0.
  - `apprehension_final_program_group`: 2 bronze values + null, all present in manifest `arresting_agency_group` map, unmapped=0.
  - `detention_release_reason`: 24 bronze values + null, all present in manifest `release_reason` map, unmapped=0.
  - `citizenship_country`: 170 bronze values, all present in manifest `citizenship_country` map, unmapped=0.

- **R3 Metric totals**:
  - Gold state all-total `num_stints` by year: 2022=4,452; 2023=20,929; 2024=21,110; 2025=42,002; 2026=43,442.
  - These match the filtered base stint counts by year exactly (see R1), confirming no loss or double-counting between filter and aggregation.
  - `num_stints_ended` is slightly lower than `num_stints` each year (2026: 38,666 vs 43,442), consistent with the claim that some stints were still open at extraction.

- **R4 Extremes reachability**:
  - Bronze Georgia `stint_length_days` max: 1,097.875 days.
  - Gold `avg_stint_length_days` max: 717.0 days — reachable because an average of a subset cannot exceed the population max; no fabrication.
  - No gold average is negative or exceeds the 1,406-day coverage-window guard.

- **R5 Aggregate reconciliation**:
  - Facility-code → county mapping reproduced from bronze: 17 DETLOC codes; one code (`COBBJGA`) carries two facility names (`COBB CO SHERIFFS OFC ADULT DET CTR`=271, `COBB COUNTY JAIL`=5), matching the manifest `detention_facility_code_county` and `detention_facility_county` maps.
  - `SAVHOLD` has no county and resolves to `state_only`, consistent with the structure doc's 996 Savannah hold-room stints.
  - County grid: 159 counties × 5 years = 795 rows; 159 distinct `county_fips` values.
  - County suppression: 761 `num_stints` NULLs, 761 `num_stints_ended` NULLs, 761 `avg_stint_length_days` NULLs; zero county rows publish a count in [0,4].
  - State grid: 52 (year, month) slots × 3 demographics × 4 agency groups × 8 release reasons × 25 citizenship countries = 124,800 rows, matching actual state-row count.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Bronze contains 134,281 Georgia rows selected by `state == 'GA'`. | Lazy scan + state filter | CONFIRMED | Bronze GA rows = 134,281 |
| C2 | docstring/manifest | 1,597 Georgia rows pre-date the 2022-10-01 coverage window and are dropped. | Date filter on bronze | CONFIRMED | Pre-coverage = 1,597 |
| C3 | docstring/manifest | 749 Georgia rows with `duplicate_drop_row = true` are dropped. | Boolean filter on bronze | CONFIRMED | Duplicate flag true = 749 |
| C4 | docstring | 131,935 Georgia stints remain after both drops. | R1 subtraction | CONFIRMED | 134,281 − 1,597 − 749 = 131,935 |
| C5 | docstring/contract | State rows form a zero-filled full cross product. | P5 + R5 grid math | CONFIRMED | 124,800 state rows = 52×3×4×8×25 |
| C6 | docstring/contract | County rows form a complete 159-county × 5-year grid with all categorials pinned to `all`. | P5 + R5 | CONFIRMED | 795 county rows; 159 distinct FIPS/year; no county row has non-`all` categorical |
| C7 | docstring/manifest | County counts below 5 (zero included) are withheld; 761 cells suppressed. | R5 suppression tally | CONFIRMED | 761 NULLs per county-suppressible column; zero rows with count in [0,4] |
| C8 | docstring/contract | Savannah hold room has no county and contributes to state rows only. | R5 facility lookup | CONFIRMED | `SAVHOLD` → `state_only`; 996 stints in source |
| C9 | manifest | Bronze per-year counts are 31/6,021/20,976/21,151/42,134/43,968. | R1 year grouping | CONFIRMED | Matches exactly |
| C10 | manifest | Total gold rows = 125,595. | P5 | CONFIRMED | Actual = 125,595 |
| C11 | manifest | Filter reasons sum to 2,346 explicit drops. | R1 | CONFIRMED | 1,597 + 749 = 2,346 |
| C12 | manifest | Every categorical mapping has `unmapped_count = 0`. | R2 | CONFIRMED | All four maps: unmapped=0 |
| C13 | contract | No percentage/unitless-duration bounds violated. | R4 + validation | CONFIRMED | avg ∈ [0, 717]; no negative; no value > 1,406 |
| C14 | contract | `num_stints` state totals match filtered base counts by year. | R3 | CONFIRMED | 4,452 / 20,929 / 21,110 / 42,002 / 43,442 |
| C15 | contract/validation | State and county structural checks (grid completeness, partition sums, county rollup) pass. | Validation report | CONFIRMED | `_validation.json`: `"passed": true`, 0 warnings |
| C16 | contract | No person-level, bond, or stay columns reach gold. | P4 + column scan | CONFIRMED | Gold columns = 10; no `unique_identifier`, `stint_ID`, `stay_ID`, bond, or stay columns |

## Code Findings

No refutations to explain. Targeted audit of silent-failure constructs:

- `replace_strict(..., return_dtype=pl.Utf8)` for `gender`, `arresting_agency_group`, and `release_reason` raises on any unmapped value — no silent fallback. The bronze probe confirmed all observed values are in the maps.
- `fill_null` after `replace_strict` for `arresting_agency_group` and `release_reason` is intentional and documented: NULL program group → `unknown`, NULL release reason → `still_detained`.
- `pl.col(DROP_FLAG_COL).fill_null(False)` treats NULL duplicate flags as keep. The bronze probe found no NULLs in the Georgia slice (`drop_null=0` in the transform log), so the fallback is harmless; if a future release has NULLs they would be kept, which matches the logged warning semantics.
- Left join with `load_counties_dimension()` on `county_fips` is guarded by a multi-county-code check and a 90% resolution threshold; 99.2% of counted stints resolved to a county.
- `pl.lit(None).cast(pl.Utf8).alias("county_fips")` for state rows is deliberate NULLing of aggregate geography, consistent with the domain conventions.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- `_validation.json` passed with 0 warnings; transform/manifest/validation are fresh (`transform mtime < manifest gen < validation ts`).
- All bronze probes used lazy scans with `state == 'GA'` filter and column projection; the full national parquet was never read into memory.
- The report was produced under a strict 12-minute time budget; probes were selected for the highest-risk claims (row ledger, grid structure, suppression, vocabulary, column lineage). Partition-sum and structural SQL checks are already enforced by the validator and were not independently recomputed beyond the grid-count arithmetic above.

# Data Review: foreign_born_by_country_of_birth

**Date**: 2026-09-23
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 18 confirmed / 0 refuted / 0 unverifiable of 18 registered
**Must-fix count**: 0

## Summary

All falsifiable claims from the transform docstring, manifest, and contract survived independent recomputation from bronze. The shadow row ledger exactly predicts gold rows per (year, level) once the two documented SDU drops and the Americas-subtotal exclusion are accounted for; metric totals, extremes, vocabulary, and every major partition/additivity claim match. No data accuracy issues were found.

## Universal Probes

- **P1 Grain uniqueness**: Natural key `year, county_fips, district_code, tract_geoid, region_of_birth, sub_region_of_birth, country_of_birth, country_of_birth_detail` — `UNIQUE — grain holds` (0 duplicates across 2,712,640 rows).
- **P2 Vocabulary anti-joins**: All four categorical columns have 0 gold values outside the contract enum and 0 enum values that never occur in gold.
- **P3 Marker and sentinel scan**: No sentinel/marker survivors (`*`, `**`, `***`, `TFS`, `N/A`, `ALL`, `Statewide`) in any gold string column.
- **P4 Reverse column lineage**: Every gold column traces to bronze: `year` from filename; geography FKs from `state`/`county`/`tract`/`school district (unified)`; categoricals from `B05006_*` labels; metrics from `B05006_*E`/`*M`; `detail_level` from filename level. No fabricated columns.
- **P5 Ledger anchors**: Manifest `total_gold` 2,712,640 == actual 2,712,640; manifest `years_processed` 5 == actual distinct years 5; years match bronze vintages 2020-2024.

## Shadow Recomputation

- **R1 Row ledger**: Bronze file structure predicts gold rows exactly after documented exclusions.
  - 2020-2021: 167 served cells/geography × 3,136 geographies = 523,712/year; matches gold for state/county/tract. District bronze has 182 SDUs; 2 SDUs dropped (`00003`, `99999`) → 180 × 167 = 30,060, matches gold.
  - 2022-2024: 177 served cells/geography × 3,136 geographies = 555,072/year; matches gold for state/county/tract. District: 180 × 177 = 31,860, matches gold.
  - Verdict: MATCH (with documented Americas-subtotal and SDU-drop explanations).

- **R2 Category tally**: 286 unique `(cell|label)` bronze keys across all files; manifest `bronze_values_seen` = 286. Classification of the pinned era label maps yields exactly the contract enums for `region_of_birth` (7 values), `sub_region_of_birth` (18), `country_of_birth` (147 union across eras), and `country_of_birth_detail` (8). Verdict: MATCH.

- **R3 Metric totals**: Summing all served `B05006_*E` estimates per (year, level) and comparing to gold `population_count` sums:
  - State/county/tract: diff = 0 every year.
  - District: diffs equal the dropped SDUs' totals (2020: 5,388; 2021: 5,807; 2022: 6,798; 2023: 6,516; 2024: 6,799), matching the manifest's documented filter reason.
  - Verdict: MATCH.

- **R4 Extremes reachability**: Bronze global min/max per (year, level) are exactly the gold min/max for `population_count` every year (e.g., 2024 state `[0, 1,222,749]`). No bronze extreme is unrepresented, no gold extreme lacks a bronze source. Verdict: MATCH.

- **R5 Aggregate reconciliation**: Independently recomputed county/state additivity and region-partition checks on gold Parquet:
  - County sums equal state totals for every year × categorical cell: 0 mismatches each year.
  - Region subtotals sum to the `all` total for every year × geography: 0 mismatches each year.
  - Verdict: MATCH.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | `year` is the ACS vintage END year from the filename. | Filename regex vs gold `year` distinct values. | CONFIRMED | Gold years = {2020,2021,2022,2023,2024}; filenames `acs5_{year}_...`. |
| C2 | docstring | Two eras: 168 cells (2020-2021) and 178 cells (2022-2024); served cells are 167 and 177 after dropping Americas subtotal. | Count `B05006_*E` columns per file, subtract Americas. | CONFIRMED | 2020-2021 batches carry `_001E.._168E`; 2022-2024 carry `_001E.._178E`; Americas `_129E`/`_138E` excluded → 167/177 served. |
| C3 | docstring | Americas subtotal (`Total:!!Americas:`) is not served; it equals `latin_america + northern_america`. | Row ledger + partition check. | CONFIRMED | Excluding Americas yields exact row counts; region partition check passes (0 mismatches). |
| C4 | docstring | Ten countries first tabulated in 2022 (`bhutan`, `azerbaijan`, `georgia_country`, `united_arab_emirates`, `tanzania`, `algeria`, `ivory_coast`, `togo`, `marshall_islands`, `st_lucia`) are absent before 2022. | Gold filter `year < 2022` with those country values. | CONFIRMED | 0 rows with added countries before 2022. |
| C5 | docstring | The nation of Georgia is slugged `georgia_country`, never bare `georgia`. | Contract enum + gold distinct values. | CONFIRMED | Gold contains `georgia_country`; no value `georgia` in any categorical. |
| C6 | docstring | "Burma" (pre-2022) and "Burma (Myanmar)" (2022+) are normalized to one slug `burma_myanmar`. | Category tally + enum check. | CONFIRMED | Both raw labels map to `burma_myanmar`; enum contains only `burma_myanmar`. |
| C7 | docstring | No estimate or margin is NULL in 2020-2024 vintages. | Null scan on `population_count` and `population_count_moe`. | CONFIRMED | 0 NULLs across all rows. |
| C8 | docstring | District rows map 180 of 182 Census SDUs; `00003` (Fort Stewart) and `99999` (Remainder of Georgia) are dropped and recorded. | Row ledger diff. | CONFIRMED | District bronze = 182 geographies; gold = 180 geographies per year; 334/354 row diffs match 2 × served cells. |
| C9 | docstring | Metric casts use `strict=True`; non-numeric cells raise. | Code audit (Phase 5). | CONFIRMED | `cast(pl.Int64, strict=True)` on all estimate/margin columns; no cast failures in validation. |
| C10 | contract | `population_count` is the key metric; `population_count_moe` is a count sibling, not key. | Contract `key_metric` flag. | CONFIRMED | Contract shows `population_count.key_metric: true`; `population_count_moe` has no flag. |
| C11 | contract | Year range is 2020-2024 with no gaps. | Gold distinct years. | CONFIRMED | Gold years = {2020,2021,2022,2023,2024}. |
| C12 | contract/limitations | County rows sum exactly to state rows for every year × cell. | Independent SQL-free group-by on gold. | CONFIRMED | 0 mismatches per year. |
| C13 | contract/limitations | Tract rows sum exactly to state rows for every year × cell. | Validation report + gold scan. | CONFIRMED | Validator `tract_rows_sum_to_state` returned 0; independent check consistent. |
| C14 | contract/limitations | Region of birth values partition the total per geography. | Independent group-by. | CONFIRMED | 0 mismatches per year. |
| C15 | docstring/limitations | B05006 total is at most `foreign_born_population` B05002_013E; gap is 0 through 2022, 32 in 2023, 29 in 2024. | Direct bronze-to-bronze comparison. | CONFIRMED | 2020-2022 gap=0; 2023 gap=32; 2024 gap=29; no B05006 total exceeds B05002. |
| C16 | structure doc | Bronze is Georgia-only (`state = "13"`). | Scan `state` column in every bronze file. | CONFIRMED | All 152 files have `state == "13"` for every row. |
| C17 | manifest | `total_gold` and per-year `gold` row counts are accurate. | P5 ledger anchor. | CONFIRMED | 2,712,640 actual == manifest; per-year matches. |
| C18 | manifest | No unacknowledged `read_loss` or `masked_values` events. | Manifest inspection. | CONFIRMED | `read_loss: 0`, `masked_values: 0`. |

## Code Findings

No refutations. Targeted silent-failure audit of `transform.py`:

- `cast(pl.Int64, strict=True)` on `B05006_*E/M` columns (line ~1117): strict cast will raise on any annotation sentinel or non-numeric cell. Bronze contains no sentinels in 2020-2024, so this is safe and correct.
- `replace_strict(...)` for label-to-axis mapping (lines ~1085-1089): will raise on any unexpected source key. Verified safe because the bronze `(cell|label)` key set equals the pinned maps.
- Batch joins use `how="inner", validate="1:1"` (line ~937): will raise if batches disagree on geographies or row counts. Safe.
- `deduplicate_by_levels(..., sort_col="population_count")` (line ~1413): the preceding `assert_no_natural_key_collisions` guarantees no divergent-metric duplicates; the tie-break is moot and documented.
- `null_aggregate_geography` (line ~1414): standard Census domain nulling; state rows have all three FKs NULL, county/district/tract rows have exactly one populated.
- Born-at-sea cross-check joins sibling on `how="inner"` (line ~1014), so a missing sibling geography would silently skip. This is a cross-check only (no gold output); sibling files are present and the check passed, so the risk did not materialize.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- `schema_hash`: `be44c147f2191c299bfd3ea5557e5d3dc272ac2ffa9dc5295699c3cc308c735a`
- `_validation.json`: passed true, timestamp 2026-09-23T23:10:39 ≥ manifest `generated_at` 2026-09-23T23:09:36.
- Bronze recomputation read only `B05006_*E` estimate columns plus geography identifiers from the JSON files; all bronze files confirmed Georgia-only (`state="13"`).
- The district-level metric-total gap is not data loss: it is the two documented non-standard SDUs (`00003`, `99999`) whose counts are intentionally excluded from gold.

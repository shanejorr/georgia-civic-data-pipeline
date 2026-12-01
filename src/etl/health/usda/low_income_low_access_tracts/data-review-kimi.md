# Data Review: low_income_low_access_tracts

**Date**: 2026-10-28
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 18 confirmed / 0 refuted / 0 unverifiable of 18 registered
**Must-fix count**: 0

## Summary

The transform's claims about the USDA SRAM low-income/low-access tract topic hold up under independent recomputation from bronze. Every registered claim — row ledger, category maps, state/county/tract aggregates, flag identities, documented figures, and geography nulling — was probed and confirmed. No required fixes or judgment calls remain.

## Universal Probes

- **P1 Grain uniqueness**: `grain: ['year', 'county_fips', 'tract_geoid', 'lila_definition', 'distance_method']` — `UNIQUE — grain holds` (0 duplicates).
- **P2 Vocabulary anti-joins**: Gold categoricals exactly match contract enums: `lila_definition` ∈ {`1_mile_urban_10_miles_rural`, `half_mile_urban_10_miles_rural`, `1_mile_urban_20_miles_rural`, `no_vehicle_half_mile_or_20_miles`}; `distance_method` ∈ {`straight_line`, `driving`}. Manifest `unmapped_count` is 0 for both mapped categoricals.
- **P3 Marker/sentinel scan**: No suppression-marker survivors (`*`, `**`, `TFS`, `N/A`, `ALL`, `Statewide`) in any gold string column; `scan complete`.
- **P4 Reverse column lineage**: Every gold column traces to bronze or documented derivation: `year` → filename/constant 2025; `county_fips` → `County20` via name→FIPS map; `tract_geoid` → zero-padded `CensusTract20`; `lila_definition`/`distance_method` → unpivoted LILA flags / member prefix; `num_population_in_lila_tracts` → `POP2020` × LILA flag; `num_population` → `POP2020`; `pct_population_in_lila_tracts` → derived ratio. No untraceable column.
- **P5 Ledger anchors**: Manifest `total_gold` = 23,608; actual parquet rows = 23,608. Distinct gold years = [2025], matching the single SRAM release.

## Shadow Recomputation

- **R1 Row ledger**: Independent prediction from bronze: 2,791 Georgia tracts × 4 definitions × 2 methods = 22,328 tract rows; 159 counties × 4 × 2 = 1,272 county rows; 1 state × 4 × 2 = 8 state rows; total = 23,608. **MATCH** — actual gold rows = 23,608.
- **R2 Category tally**: Bronze LILA flag source values for straight-line are `LILATracts_1And10`, `LILATracts_1And20`, `LILATracts_Vehicle`, `LILATracts_halfAnd10`; distance-method prefixes are `SD_SRAM_` and `DD_SRAM_`. All map 1-to-1 to the contract enums with 0 unmapped values.
- **R3 Metric totals**: Independent recompute from bronze (join General file to each Distance file, unpivot the 4 LILA flags, sum `POP2020` where flag = 1):
  - straight_line: 1And10 = 612,409 / 10,711,908 (5.72%, 138 tracts); halfAnd10 = 2,110,845 / 10,711,908 (19.71%, 511); 1And20 = 612,409 (5.72%, 138); Vehicle = 597,612 (5.58%, 139).
  - driving: 1And10 = 1,606,439 / 10,711,908 (15.00%, 379); halfAnd10 = 2,727,243 (25.46%, 693); 1And20 = 1,596,752 (14.91%, 376); Vehicle = 1,082,527 (10.11%, 257).
  These match the manifest `documented_figures` and gold state rows exactly.
- **R4 Extremes reachability**: Gold `pct_population_in_lila_tracts` spans [0.0, 1.0]; `num_population_in_lila_tracts` spans [0, 2,727,243]; `num_population` spans [0, 10,711,908]. The 1.0 share corresponds to one-tract counties where the sole tract is flagged (e.g., Quitman 13239 by vehicle definition); the max numerator is the half-mile/10-mile driving definition for Georgia; the max denominator is the Georgia row. All reachable from bronze flags and populations.
- **R5 Aggregate reconciliation**: Independent county sums from tract rows match gold county rows for every definition/method (0 mismatches). Independent state sums from county rows match gold state rows (0 mismatches).

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Gold contains tract, county and state rows; tract rows carry `county_fips` NULL. | P5 + zero-pop probe | CONFIRMED | 22,328 tract rows, 1,272 county rows, 8 state rows; 0 tract rows with non-null `county_fips`. |
| C2 | docstring | The seven special-use `98xxxx` zero-population tracts have counts 0 and NULL share. | Zero-pop probe | CONFIRMED | 56 zero-pop rows (7 tracts × 8 combos); all 56 have `pct_population_in_lila_tracts` NULL; GEOIDs match the structure doc. |
| C3 | docstring | `lila_definition` has four values, no total, `non_additive`. | P2 + R2 | CONFIRMED | Gold distinct = contract enum = {1_mile_urban_10_miles_rural, half_mile_urban_10_miles_rural, 1_mile_urban_20_miles_rural, no_vehicle_half_mile_or_20_miles}; manifest `unmapped_count` 0. |
| C4 | docstring | `distance_method` has two values (`straight_line`, `driving`), no total, `non_additive`. | P2 + R2 | CONFIRMED | Gold distinct = contract enum = {straight_line, driving}; manifest `unmapped_count` 0. |
| C5 | docstring | Each LILA flag equals `LowIncomeTracts` AND its low-access flag; blanks count as not flagged. | Independent flag identity check | CONFIRMED | 0 identity violations across all 8 flag/method combinations. |
| C6 | docstring | `year` = 2025, the store-list year; only one release. | P5 | CONFIRMED | Distinct gold years = [2025]; manifest `years_processed` = 1. |
| C7 | manifest | 168,238 bronze rows read, 144,630 filtered, 23,608 gold rows. | P5 + R1 | CONFIRMED | Manifest totals match; independent row prediction = 23,608. |
| C8 | manifest | 2,791 Georgia tracts in each distance file; 159 counties. | R1 + aggregate probe | CONFIRMED | Georgia-filtered bronze shapes: 2,791 rows each; county sums produce 159 counties per combo. |
| C9 | manifest | `categorical_mappings` have `unmapped_count` = 0 for county_fips, distance_method, lila_definition. | P2 | CONFIRMED | All three mappings report `unmapped_count: 0`. |
| C10 | manifest | State population = 10,711,908 (2020 Census count). | R3 | CONFIRMED | Independent sum of `POP2020` over Georgia tracts = 10,711,908; gold state denominator = 10,711,908. |
| C11 | manifest | Documented state percentages and flagged-tract counts match pinned values. | R3 | CONFIRMED | Recomputed percentages and flagged-tract counts match manifest `documented_figures` (e.g., straight_line 1/10 = 5.72%, 138 tracts). |
| C12 | manifest | County and state rows are sums of tract rows, not averages. | R5 | CONFIRMED | 0 county-tract mismatches; 0 state-county mismatches. |
| C13 | contract | `year_range` is 2025–2025. | P5 | CONFIRMED | Gold years = [2025]. |
| C14 | contract | `pct_population_in_lila_tracts` is the sole `key_metric`, `unit: proportion`, bounded [0,1]. | P4 + metric probe | CONFIRMED | Schema marks `pct_population_in_lila_tracts` as key_metric; gold min = 0.0, max = 1.0. |
| C15 | contract | `num_population_in_lila_tracts` is `metric_component: numerator`; `num_population` is `metric_component: denominator`. | R3 | CONFIRMED | Independent recompute `numerator / denominator` reproduces gold key metric exactly. |
| C16 | contract | `null_semantics.zero_is_real` = true; a 0 means no flagged tract. | P3 + zero-pop probe | CONFIRMED | No marker survivors; 0 values occur for unflagged places; NULL share only on zero-population tracts. |
| C17 | contract | `non_additive` declared on `lila_definition` and `distance_method`. | P2 + R2 | CONFIRMED | Both columns have no `all`/`total` value; contract carries the declaration. |
| C18 | contract | `year_meaning` states 2025 is the store-list year, population is 2020 Census, income/poverty from ACS 2020-2024. | Docstring + contract prose check | CONFIRMED | Transform docstring and contract both state this; no other year is present. |

## Code Findings

No refuted claims. A targeted audit of silent-failure constructs in `transform.py` found them guarded:

- `replace_strict(FLAG_TO_DEFINITION)` and `replace_strict(PREFIX_TO_METHOD)` have no `default` argument; an unknown bronze flag or prefix would raise rather than silently map.
- Flag casts use `cast(pl.Int8, strict=True)` and share casts use `cast(pl.Float64, strict=True)`; non-numeric bronze cells stop the run.
- `fill_null(False)` appears only in the internal flag-evidence checks (not in the gold build), and the check `low_access_flag_blank_on_populated_tract` confirms the dangerous input (blank flags on populated tracts) does not occur in Georgia.
- `pl.lit(None, dtype=pl.Utf8)` explicitly types the NULLed geography columns in county/state aggregation.
- The tract→county join in `read_tracts` is on `tract_geoid` after both frames are filtered to Georgia and padded; the flag evidence check and aggregate reconciliation confirm no unmatched rows.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- Schema hash: `415291844c0fae3319a6d5a0c646658a5e667daa13b5554a535893e91f666456`.
- Validation: 24 passed, 0 failed, 0 warnings.
- The shared bronze reader `src/etl/health/usda/_sram.py` was treated as part of the pipeline's claims; its Georgia filter, Latin-1 lossy read, and tract-ID padding were verified by the independent bronze read and the matching row/population totals.

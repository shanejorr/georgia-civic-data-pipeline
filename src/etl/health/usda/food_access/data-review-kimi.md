# Data Review: food_access

**Date**: 2026-10-28
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 28 confirmed / 0 refuted / 0 unverifiable of 28 registered
**Must-fix count**: 0

## Summary

The transform's claims about USDA's 2025 SNAP-authorized Retailer Access Map data hold up under independent recompute. I read the three national CSVs directly from the bronze zip, filtered to Georgia, and re-derived tract/county/state counts for both distance methods and all seven thresholds. Every state total, every county total, and every tract-level count matched the gold parquet exactly. Geography nulling, nesting rules, the urban/rural combined-definition rule, and all published prose figures also matched.

## Universal Probes

- **P1 — Grain uniqueness**: natural key `['year', 'county_fips', 'tract_geoid', 'distance_method', 'distance_threshold']` is unique; duplicates = 0.
- **P2 — Vocabulary anti-joins**: `distance_method` and `distance_threshold` values in gold are exactly the contract enums; no bronze value was left unmapped; contract enum values not seen in gold are none (single-year data).
- **P3 — Marker/sentinel scan**: no survivor of `['*','**','***','TFS','N/A','ALL','Statewide']` in any gold string column.
- **P4 — Reverse column lineage**: every gold column traces to a bronze column, filename/method metadata, or a documented derivation:
  - `year` → constant 2025
  - `county_fips` → GEOID prefix, checked against counties dimension
  - `tract_geoid` → `CensusTract20` zero-padded
  - `distance_method` → SD/DD file source
  - `distance_threshold` → source count column name
  - `num_population_low_access` → `{SD,DD}_SRAM_LAPOP*/lapop*`
  - `num_population` → `POP2020`
  - `pct_population_low_access` → derived count/population
- **P5 — Ledger anchors**: actual parquet rows = 41,314, matching manifest `total_gold`; distinct year = `[2025]`; detail-level counts are 39,074 tract + 2,226 county + 14 state rows.

## Shadow Recomputation

All recompute was done with fresh polars code reading `2025-sram-fara-data.zip` through `read_bronze_file(..., infer_schema_length=0, encoding="utf8-lossy")`, filtering to `State == "Georgia"` before any aggregation.

- **R1 — Row ledger**: raw bronze rows per data member = 84,119 each. Georgia rows = 2,791 each. Expected gold rows = 2 methods × 7 thresholds × (2,791 tracts + 159 counties + 1 state) = 41,314. Actual = 41,314.
- **R2 — Category tally**:
  - `distance_method`: bronze prefixes `SD_SRAM_` and `DD_SRAM_` map to `straight_line`/`driving`; all accounted for.
  - `distance_threshold`: seven source columns map to the seven enum values; all accounted for.
  - `county_fips`: 159 county names from `County20` map one-to-one to GEOID prefixes; no unmapped names.
- **R3 — Metric totals**: recomputed state totals per method/threshold matched gold exactly (e.g., straight-line main = 1,376,441 / 10,711,908; driving main = 3,018,574 / 10,711,908). County-level recomputation produced zero diffs across all 2,226 county rows.
- **R4 — Extremes reachability**: bronze Georgia minima are 0 for every count; maxima are reachable in gold (state/county aggregates). The 98 key-metric-null rows are exactly the seven `98xxxx` zero-population tracts × 14 method-threshold combinations.
- **R5 — Aggregate reconciliation**: tract rows sum exactly to county rows, and county rows sum exactly to the state row for both `num_population_low_access` and `num_population`, per method and threshold (verified by direct join; zero diffs).

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring/manifest | 2 methods × 7 thresholds × (2,791 + 159 + 1) = 41,314 rows | P5 + R1 | CONFIRMED | actual rows = 41,314; detail counts = 39,074/2,226/14 |
| C2 | docstring/contract | `pct_population_low_access` = `num_population_low_access / num_population`, our calculation | R3 + quality SQL | CONFIRMED | state recomputed matches gold; 0 diffs at tract/county level |
| C3 | docstring | Numerator from `{SD,DD}_SRAM_*` counts; denominator from `POP2020` | R4 + P4 | CONFIRMED | column lineage traced; sums match |
| C4 | docstring/contract | County/state rows are sums of tract counts/populations, never averages | R5 | CONFIRMED | tract→county→state joins produce zero diffs |
| C5 | contract | `distance_method` enum = `straight_line`, `driving`; first is default | P2 | CONFIRMED | gold values ⊆ enum, both present |
| C6 | contract | `distance_threshold` has the seven named values in order | P2 | CONFIRMED | all seven present and mapped |
| C7 | docstring | Combined thresholds follow tract urban/rural single-distance rule | independent rule check | CONFIRMED | `LAPOP1_10`, `LAPOP05_10`, `LAPOP1_20` mismatches = 0 each method |
| C8 | docstring | Single distances nest: half ≥ 1 ≥ 10 ≥ 20 | independent nesting check | CONFIRMED | 0 violations each method |
| C9 | docstring/contract | 7 `98xxxx` zero-pop tracts kept with pop 0 and NULL share; 5 `99xxxx` water tracts absent | gold scan | CONFIRMED | 98 null-pct rows; 0 water-tract rows in gold |
| C10 | docstring/contract | Counts are rounded estimates; `zero_is_real=False` | rounding recompute | CONFIRMED | half-mile differing tracts = 1,176 straight / 1,212 drive; max abs diff = 2 |
| C11 | docstring/contract | `year` = 2025 labels store list; people are 2020 Census | P5 + R3 | CONFIRMED | only year 2025; state pop = 10,711,908 |
| C12 | docstring/manifest | Low-income, housing, subgroup, share, flag, context columns left out of gold | P4 + structure doc | CONFIRMED | gold has only population access counts + derived share |
| C13 | docstring/manifest | Driving counts ≥ straight-line except one Gwinnett tract at half-mile thresholds | independent compare | CONFIRMED | only tract `13135050570`, both half-mile cells: 4,038 vs 4,035 |
| C14 | docstring/contract | State `num_population` = 10,711,908 | R3 | CONFIRMED | state pop matches for all 14 method-threshold rows |
| C15 | contract/docstring | State main-threshold counts: 1,376,441 straight / 3,018,574 driving | R3 | CONFIRMED | exact match |
| C16 | contract/docstring | Top counties at main threshold: Chattahoochee, Forsyth, Fayette | gold query | CONFIRMED | straight `[(13053,56.1),(13117,37.0),(13113,35.5)]`; driving `[(13053,68.1),(13117,63.7),(13113,56.8)]` |
| C17 | contract/docstring | 60 zero counties straight, 2 by road (Evans, Haralson) | gold query | CONFIRMED | straight zero = 60; driving zero = [`13109`,`13143`] |
| C18 | contract/docstring | 255,178 group-quarters residents; 15 flag tracts; Chattahoochee 23% GQ | bronze recompute | CONFIRMED | `NUMGQTRS` sum = 255,178; flag tracts = 15; Chatt pct = 23 |
| C19 | docstring/manifest | Rounding evidence: 1,176/1,212 half-mile tracts differ, max diff 2 | bronze recompute | CONFIRMED | matches manifest documented figures |
| C20 | contract/docstring | ERS suppresses nothing; counts never NULL | gold null scan | CONFIRMED | `num_population_low_access` and `num_population` null counts = 0 |
| C21 | contract | County/state figures are our sums, not averages | R5 | CONFIRMED | zero aggregate diffs |
| C22 | contract | One release; `year_range` = 2025-2025 | P5 | CONFIRMED | distinct years = [2025] |
| C23 | docstring/contract | Georgia = 2,791 SRAM tracts, 159 counties | bronze filter + gold count | CONFIRMED | Georgia rows = 2,791 each member; 159 county FIPS in gold |
| C24 | structure doc | No suppression markers; blanks are NULL | P3 | CONFIRMED | no marker survivors |
| C25 | contract | Key metric is proportion on 0-1 scale | R3 | CONFIRMED | values within [0,1]; 12.8% stored as 0.128... |
| C26 | contract | `distance_method` and `distance_threshold` are `non_additive` | semantic check | CONFIRMED | both are grain columns with no total; rows overlap by construction |
| C27 | contract | `county_fips` and `tract_geoid` foreign keys resolve | validation report | CONFIRMED | `_validation.json`: all 159 counties and 2,791 tracts resolve |
| C28 | docstring | `POP2020` equals tracts dimension `population_2020` | `_sram` guard + validation | CONFIRMED | run succeeded; FK check passes |

## Code Findings

I opened `transform.py` after the probes were complete. The implementation explains the confirmed claims:

- `type_tracts` casts counts with `pl.col(...).cast(pl.Int64, strict=True)`, so a non-integer or malformed count stops the run rather than silently becoming NULL. A separate blank-count check raises if any of the seven access counts or race counts is missing.
- `join_general` uses `how="full"` but immediately raises on any unmatched tract or county-name mismatch, so a join-key drift cannot pass silently.
- `aggregate` uses `replace_strict(SOURCE_TO_THRESHOLD)` with no default; an unexpected source column would error.
- `null_aggregate_geography` applies the health-domain rule (tract rows keep `tract_geoid`, county rows keep `county_fips`, state row keeps neither); `_validation.json` `geography_nulling` passed for all three detail files.
- `deduplicate_by_levels` is a documented no-op here, with a tie-break on denominator; the natural-key collision guard confirms no collisions exist.
- The documented-figures guard (`check_documented_figures`) is a hard fail if any prose-quoted number drifts, which is what pinned the state shares, top counties, zero-county counts, GQ figures, and rounding evidence.

No silent-failure construct was found whose dangerous input occurs in this bronze and whose effect is not already covered by a hard guard or a quality check.

## Notes

- `schema_hash` = `f9a57b0379da8bc97eaafd586d54d0314cad9251306e3db1c0fa57a60bb1a936`.
- `_validation.json` passed all 24 checks (18 contract quality SQL checks + schema/FK/geography/nulling gates).
- `read_bronze_file` reported zero read loss for all three data members.
- The manifest's `total_filtered` (126,924) is the derived `bronze - gold` figure maintained for backward compatibility; the explicit filter count `total_filtered_explicit` (162,656) records the actual non-Georgia rows dropped from the two distance members, which matches `2 × (84,119 − 2,791)`.

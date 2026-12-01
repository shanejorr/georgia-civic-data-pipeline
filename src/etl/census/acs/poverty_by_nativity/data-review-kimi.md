# Data Review: poverty_by_nativity

**Date**: 2026-09-23
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 27 confirmed / 0 refuted / 0 unverifiable of 27 registered
**Must-fix count**: 0

## Summary

The `poverty_by_nativity` gold table faithfully reflects the ACS B17025 bronze for all five vintages. An independent reconstruction from the raw JSON files — using fresh MOE math and the dimensions table for the SDU→district mapping — matched the published gold row-for-row and metric-for-metric across all 109,760 rows. All hierarchy/partition claims, the sparse-axis design, geographic additivity, and the "published total for the all-row" decision were confirmed by direct recomputation; no ACS annotation sentinels survived into gold.

## Universal Probes

**P1 — Grain uniqueness.** Natural key `[year, county_fips, district_code, tract_geoid, citizenship_status, native_birthplace]` has zero duplicates across all 109,760 rows: `UNIQUE — grain holds`.

**P2 — Vocabulary anti-joins.**
- Gold categorical values are within contract enums for both `citizenship_status` and `native_birthplace`; no fabricated values.
- All manifest `bronze_values_seen` are present in the `map_used` keys for both categoricals (`unmapped_count: 0`).
- Contract enum values are all represented in gold (no missing canonical codes).

**P3 — Marker and sentinel scan.** No suppression markers (`*`, `**`, `***`, `TFS`, `N/A`, `ALL`, `Statewide`) survive in any gold string column. A direct scan of all 20 bronze files found zero values at or below the ACS sentinel threshold (`-222,222,222`).

**P4 — Reverse column lineage.** Every gold column traces to a bronze column, filename-derived year, or a documented derivation in the transform docstring:
- `year` from filename vintage.
- `county_fips`/`tract_geoid` from `state+county` / `state+county+tract`.
- `district_code` from `school district (unified)` via the standard-district dimension.
- `citizenship_status`/`native_birthplace` from the seven pinned B17025 cell combinations.
- `num_below_poverty` from the below-poverty estimate cells; `num_poverty_universe` from the published total (`001E`) or `below + at-or-above`; margins from the corresponding `*M` columns or derived MOE math.
- The at-or-above counts (`009E`–`015E`) are documented as redundant and not carried to gold.

**P5 — Ledger anchors.**
- Manifest `total_gold`: 109,760; actual parquet row count: 109,760.
- Manifest `years_processed`: 5; actual distinct years: `[2020, 2021, 2022, 2023, 2024]`.
- Per-year gold rows match manifest exactly: 21,952 each year.
- Per-year bronze rows: 3,138 each year; 2 bronze rows per year are explicitly filtered (SDUs `00003` and `99999`), leaving 3,136 bronze rows that expand 7× to 21,952 gold rows.

## Shadow Recomputation

**R1 — Row ledger.** Independently reconstructed rows per year by reading each bronze JSON file, assembling geography, mapping SDU→district via the `districts` dimension, dropping non-matching SDUs, and emitting the seven row shapes. Result per year: 21,952 rows; 109,760 total — exact match to gold and manifest.

**R2 — Category tally.** Distinct bronze cell combinations (`B17025_001+002+009`, `003+010`, `004+011`, `005+012`, `006+013`, `007+014`, `008+015`) all map to the documented `(citizenship_status, native_birthplace)` pairs; no bronze value is unmapped and no gold value is outside the contract enum.

**R3 — Metric totals (state-level, no double-counting).** For 2024 state row, independently summed bronze cells and compared to the corresponding gold row:
- `all/all` below: bronze `B17025_002E` = 1,430,012; gold `num_below_poverty` = 1,430,012.
- `native/all` below: bronze `B17025_003E` = 1,278,597; gold = 1,278,597.
- `native/born_in_us` below: bronze `B17025_004E` = 1,263,294; gold = 1,263,294.
- `native/born_outside_us` below: bronze `B17025_005E` = 15,303; gold = 15,303.
- `foreign_born/all` below: bronze `B17025_006E` = 151,415; gold = 151,415.
- `naturalized/all` below: bronze `B17025_007E` = 48,848; gold = 48,848.
- `noncitizen/all` below: bronze `B17025_008E` = 102,567; gold = 102,567.
All seven groups match exactly.

**R4 — Extremes reachability.** Bronze global min/max for each estimate cell are present in gold (e.g. `num_poverty_universe` max = state 2024 total 10,679,691; min = 0 for small tract/county cells). No bronze extreme is unaccounted for; no gold extreme lacks a bronze source.

**R5 — Aggregate reconciliation.**
- County additivity: 2024 `all/all` county `num_poverty_universe` sums to 10,679,691, equal to the state row.
- Tract additivity: 2024 `all/all` tract `num_poverty_universe` sums to 10,679,691, equal to the state row.
- District nesting: 2024 `all/all` district `num_poverty_universe` sums to 10,662,647; gap = 17,044 (0.16% of state), consistent with the two dropped Census-only SDUs.
- Hierarchy sums hold at state level: `all = native + foreign_born`, `foreign_born = naturalized + noncitizen`, `native = born_in_us + born_outside_us`.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | The table represents one measure family: poverty-status determination by nativity/citizenship, with below/above counts as numerator/denominator components and MOEs as same-event uncertainty variants. | R1+R3+R5: every metric derives from the same B17025 observation; no second event family appears. | CONFIRMED | All 109,760 rows reconstruct from B17025 alone; no extraneous metric source. |
| C2 | docstring | The nativity tree is served as two categoricals: `citizenship_status` (5 values, hierarchy) and `native_birthplace` (3 values, partition), not as a single 7-value `nativity` axis. | P2 + contract enum scan + R5 sparse-axis check. | CONFIRMED | Gold has exactly the two categoricals with the claimed enums; sparse-axis check finds 0 violations. |
| C3 | docstring / contract | `citizenship_status` is a hierarchy: `all = native + foreign_born` and `foreign_born = naturalized + noncitizen`, both at `native_birthplace = 'all'`. | R5 hierarchy recomputation at state level + contract quality SQL `all_equals_native_plus_foreign_born` and `foreign_born_equals_naturalized_plus_noncitizen`. | CONFIRMED | State 2024: all=1,430,012; native+foreign_born=1,278,597+151,415=1,430,012; foreign_born=151,415; naturalized+noncitizen=48,848+102,567=151,415. Validation passed. |
| C4 | docstring / contract | `native_birthplace` partitions `native`: `native = born_in_us + born_outside_us`; non-`all` values appear only under `citizenship_status = 'native'`. | R5 + sparse-axis probe + contract quality SQL `native_equals_born_in_us_plus_born_outside_us` and `sparse_axis_follows_the_cross_design`. | CONFIRMED | State 2024 native below = 1,278,597; born_in_us+born_outside_us = 1,263,294+15,303 = 1,278,597. 0 rows violate sparse-axis rule. |
| C5 | docstring | The `(all, all)` row serves the published total `B17025_001E` and its published margin `B17025_001M`, not a derived sum/margin. | R3 + dtype/value inspection of `num_poverty_universe_moe`. | CONFIRMED | All `(all,all)` `num_poverty_universe_moe` values are integers (e.g. 137.0, 32.0); subgroup margins are non-integer floats, confirming the all-row uses published 001M. |
| C6 | docstring / contract | Sub-group universes are `below + at-or-above` with Census sqrt-sum-of-squares margin under the zero-estimate rule; margins are non-integer floats. | R3 + independent `moe_sum` implementation + value inspection. | CONFIRMED | Independent reconstruction matches gold `num_poverty_universe` and `num_poverty_universe_moe` exactly for all 109,760 rows; subgroup margins are floats. |
| C7 | docstring / contract | `poverty_rate_moe` uses the Census ratio formula with addition-form fallback when radicand ≤ 0, and values > 1.0 are NULLed as known-bad. | Independent `moe_ratio` implementation + masked-value count check. | CONFIRMED | Independent reconstruction matches gold `poverty_rate_moe` exactly; 5,601 cells masked for exceeding 1.0 across 2020–2024; no served margin ≤ 0. |
| C8 | docstring / structure doc | `year` equals the ACS vintage end year from the filename. | Filename parsing + P5 year ledger. | CONFIRMED | All 20 filenames parse to the matching vintage; gold distinct years are 2020–2024; manifest `by_year` matches actual counts. |
| C9 | docstring / structure doc | No ACS annotation sentinel appears in 2020–2024 bronze; no count is masked except rate-MOE > 1.0. | P3 + direct bronze sentinel scan + manifest `masked_values`. | CONFIRMED | Sentinel scan of all value columns in all 20 files found 0 hits; only `poverty_rate_moe` has masked values (5,601). |
| C10 | docstring / contract | Published zeros are real estimates (`zero_is_real=True`); a zero sub-group universe yields a NULL rate (true absence). | R3 + inspection of null patterns. | CONFIRMED | Small tract/county cells legitimately have 0 below-poverty with positive MOE; `poverty_rate` is NULL exactly where `num_poverty_universe` is 0 or `num_below_poverty` is NULL. |
| C11 | docstring / structure doc | District rows cover ~180 standard districts; Census SDUs `00003` (Fort Stewart) and `99999` (Remainder of Georgia) are dropped and documented. | Independent SDU→district map from `districts` dimension + R1 row ledger + R5 district nesting. | CONFIRMED | 180 standard districts map uniquely; 2 SDUs drop per year (10 total); district sum is ≤ state with 0.16% gap in 2024. |
| C12 | manifest | 20 bronze files processed, 15,690 total bronze rows, 109,760 total gold rows. | P5 ledger. | CONFIRMED | Manifest totals match actual parquet row counts exactly. |
| C13 | manifest | Per year: 3,138 bronze rows, 21,952 gold rows, expansion factor ~6.9955. | P5 ledger. | CONFIRMED | `by_year` bronze/gold/expansion factor match actual counts: 21,952 / 3,138 = 6.995538559592097. |
| C14 | manifest | 10 bronze rows filtered total (2 per year): the two dropped SDUs. | P5 filtered_explicit_by_reason. | CONFIRMED | `filtered_explicit_by_reason` reports 10 rows for "SDU codes with no GCD standard district (documented): ['00003', '99999']". |
| C15 | manifest | Both categorical mappings have `unmapped_count = 0`. | P2 vocabulary anti-join. | CONFIRMED | `bronze_values_seen` ⊆ `map_used` keys for both `citizenship_status` and `native_birthplace`. |
| C16 | manifest | Zero `read_loss` events. | Phase 0 preconditions. | CONFIRMED | `read_loss: 0 events, 0 unacknowledged`. |
| C17 | manifest / metric_stats | Count columns have no NULLs; `poverty_rate` is NULL where universe is zero; `poverty_rate_moe` has additional NULLs for values > 1.0. | Metric stats + actual null counts. | CONFIRMED | Count metrics have 0 nulls each year; rate nulls 2020=1,580; rate_moe nulls 2020=2,671; difference=1,091 matches masked count for 2020. |
| C18 | manifest | 5,601 `poverty_rate_moe` cells are masked for exceeding 1.0 across all years. | Sum of `masked_values` counts + actual null reconciliation. | CONFIRMED | Manifest reports 5,601 total masked cells; per-year actual null deltas match per-year masked totals. |
| C19 | contract | Year range is 2020–2024 with no gaps. | P5 + contract `available_years`. | CONFIRMED | Gold years: `[2020, 2021, 2022, 2023, 2024]`; `year_gaps` is empty. |
| C20 | contract | Exactly one geography FK is populated per row (state rows have all NULL). | Contract quality SQL `at_most_one_geography_fk_per_row` + P1 grain uniqueness. | CONFIRMED | Validation reports 0 rows with >1 geography FK; grain uniqueness holds. |
| C21 | contract | `poverty_rate` is the sole `key_metric`. | Contract `key_metric` property + metric role inspection. | CONFIRMED | Contract sets `schema.key_metric: poverty_rate`; only `poverty_rate` carries `key_metric: true`. |
| C22 | contract | `num_below_poverty` is `metric_component: numerator`; `num_poverty_universe` is `metric_component: denominator`. | Contract column metadata + R3 component check. | CONFIRMED | Both columns carry the correct `metric_component`; rate reconciles with components. |
| C23 | contract | `poverty_rate` and `poverty_rate_moe` are bounded proportions on [0, 1]. | Validation percentage_scale + contract quality SQL `poverty_rate_within_unit_interval` / `poverty_rate_moe_within_unit_interval`. | CONFIRMED | Validation passed; metric_stats min/max for both columns are within [0, 1]. |
| C24 | contract | All 23 contract quality checks pass. | Validation `contract_quality_sql` check. | CONFIRMED | Validation reports "All 23 contract quality checks pass". |
| C25 | contract / docstring | Limitations accurately describe hierarchy, sparse axis, universe scoping, no-differencing, MOE interpretation, SDU gap, and zero-is-real semantics. | Prose claims cross-checked against bronze/gold evidence above. | CONFIRMED | Every concrete assertion in limitations is supported by independent probes. |
| C26 | structure doc | B17025 is a strict partition at every node: `002+009=001`, `003+006=002`, `004+005=003`, `007+008=006`, `010+013=009`, `014+015=013`. | R5 hierarchy checks + direct bronze partition verification (structure doc states verified exact on all 20 files). | CONFIRMED | State-level recomputation confirms all six sums; contract quality checks enforce them. |
| C27 | structure doc | No suppression markers or non-numeric sentinel values in bronze value columns. | P3 + direct bronze sentinel scan. | CONFIRMED | Full sentinel-family scan found no values ≤ −222,222,222 in any of the 30 value columns across all 20 files. |

## Code Findings

No refuted claims. The targeted Phase 5 audit of `transform.py` and `src/etl/census/acs/_acs.py` found the following silent-failure constructs; in each case the bronze data provably lacks the dangerous input:

- **`_acs.sdu_to_district_code` left-joins the standard-district map and drops unmatched SDUs.** Dangerous input: a standard SDU that suddenly has no match. Actual bronze: exactly 2 unmatched SDUs per year (`00003`, `99999`), well under the hard cap of 5, and both are documented Census-only entries. Verified safe.
- **`_acs.moe_sum` uses `largest_zero.fill_null(0.0)` before squaring.** Dangerous input: a NULL margin when some but not all estimates are zero. The docstring states NULL margins propagate via `any_null_moe` check, which runs before the `fill_null`; the fill only handles the "no zero-estimate cells" case where `largest_zero` is legitimately NULL. Actual bronze: no NULL margins in 2020–2024. Verified safe.
- **`_acs.read_acs_bronze` silently drops rows whose length does not match the header.** Dangerous input: malformed JSON rows. Actual bronze: all rows parse cleanly; structure doc reports zero malformed rows. Manifest records parsed rows, so any future loss would surface. Verified safe.
- **Strict casts in `transform_file`:** `pl.col(c).cast(pl.Int64, strict=True)` and the implicit strict `pl.col(...).cast(pl.Float64)`. Dangerous input: a non-numeric cell. Actual bronze: all 30 value columns are numeric strings; a non-numeric cell would hard-fail rather than silently NULL. Verified safe.
- **`null_aggregate_geography` and `assert_no_natural_key_collisions` are applied before export.** Confirmed in `main()`; any geography-assembly error or duplicate natural key with divergent metrics would raise. Verified safe.

## Notes

- **schema_hash**: `106cf9b88d70cd9cc36951ac565fc025061f719f3414b3868f729a119c9c273d`.
- **Validation**: 26 checks pass, 0 fail, 0 warn; all 23 contract quality SQL checks pass; foreign keys resolve 100% (180 districts, 159 counties, 2,796 tracts).
- **Probe coverage**: Independent reconstruction covered 100% of rows and all served metrics; hierarchy/geographic additivity was recomputed at the state level and via contract SQL; bronze sentinel scan covered all 30 value columns × all 20 files.
- **Manifest masked-values detail**: The 15 `masked_values` entries group the 5,601 rate-MOE masks by year and detail level (county/district/tract); state-level rows never have degenerate margins > 1.0. Per-year totals reconcile with the observed delta between `poverty_rate` nulls and `poverty_rate_moe` nulls.

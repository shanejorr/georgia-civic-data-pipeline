# Data Review: food_access_2019

**Date**: 2026-10-28
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 35 confirmed / 0 refuted / 0 unverifiable of 35 registered
**Must-fix count**: 0

## Summary

All registered claims survived independent probes. Shadow recomputation from the raw bronze CSV reproduced every state- and county-level count, population total, and share for all seven distance thresholds exactly. The NULL-as-0 decision is supported by the bronze flag/share pattern, and the nesting, county-sum, and one-population-per-place quality checks all hold. No silent-failure construct in the transform has a dangerous input in this bronze file.

## Universal Probes

**P1 — Grain uniqueness.** Natural key `[year, county_fips, tract_geoid, distance_threshold]` is unique in gold parquet: `UNIQUE — grain holds`, `rows: 1120`.

**P2 — Vocabulary anti-joins.**
- Gold `distance_threshold` values are exactly the 7 contract enums; no extras or missing.
- Gold `county_fips` values are 159 Georgia 5-digit FIPS codes plus NULL on the state row; no extra values.
- Manifest `bronze_values_seen` for `county_fips` (159 county names) and `distance_threshold` (7 source column names) are fully mapped (`unmapped_count: 0` for both).

**P3 — Marker and sentinel scan.** No marker survivors in gold string columns (`scan complete`). `tract_geoid` is NULL on all 1,120 rows; `county_fips` is NULL on the 7 state rows.

**P4 — Reverse column lineage.** Every gold column traces to bronze or a documented constant:
- `year` → constant 2019 (store-list year from filename/release label).
- `county_fips` → `CensusTract` zero-padded to 11 digits, first 5 digits.
- `tract_geoid` → constant NULL (documented structural decision).
- `distance_threshold` → source column names via unpivot + `replace_strict` map.
- `num_population_low_access` → sum of `LAPOP1_10`, `LAPOP05_10`, `LAPOP1_20`, `lapophalf`, `lapop1`, `lapop10`, `lapop20`.
- `num_population` → sum of `Pop2010`.
- `pct_population_low_access` → `num_population_low_access / num_population`.
The 137 bronze columns classified `not_in_gold` by the structure doc match the manifest's `source_columns_not_served` note.

**P5 — Ledger anchors.**
- Manifest `total_gold`: 1,120. Actual parquet row count: 1,120.
- Manifest `years_processed`: 1. Distinct gold `year`: `[2019]`.
- Bronze implied years: one release, 2019. Match.

## Shadow Recomputation

**R1 — Row ledger.** Read `2019_Food_Access_Research_Atlas_Data.zip:Food Access Research Atlas.csv` directly, filtered `State == "Georgia"` (1,957 rows), mapped `NULL` count strings to `0`, summed per county and state, and compared to gold for every threshold. All state-level low-access counts and populations match exactly; all 159 county-level sums match with zero mismatches per threshold.

Quoted comparison (bronze recomputed vs gold):
- `1_mile_urban_10_miles_rural`: state_low 2,992,914 = 2,992,914; state_pop 9,687,653 = 9,687,653; county mismatches 0.
- `half_mile_urban_10_miles_rural`: 5,404,018 = 5,404,018; pop match; 0 county mismatches.
- `1_mile_urban_20_miles_rural`: 2,889,302 = 2,889,302; pop match; 0 county mismatches.
- `all_tracts_half_mile`: 8,002,291 = 8,002,291; pop match; 0 county mismatches.
- `all_tracts_1_mile`: 5,306,219 = 5,306,219; pop match; 0 county mismatches.
- `all_tracts_10_miles`: 105,355 = 105,355; pop match; 0 county mismatches.
- `all_tracts_20_miles`: 452 = 452; pop match; 0 county mismatches.

**R2 — Category tally.**
- `county_fips`: 159 county names in bronze → 159 FIPS codes in gold. Anti-join against manifest map: 0 mismatches.
- `distance_threshold`: 7 source column names in bronze → 7 gold values. Anti-join against contract enum: 0 extras; contract enum values all present in gold.
- No unmapped bronze values in either categorical.

**R3 — Metric totals.** State-level totals from bronze (NULL→0) equal gold exactly for every threshold. County-level totals equal gold exactly for every threshold. The only "loss" is the explicit `state_not_georgia` filter of 70,574 non-Georgia rows, recorded in the manifest.

**R4 — Extremes reachability.**
- Bronze tract min count is 0 for every threshold; gold county/state min is ≥ 0 (0 appears where a county has no low-access residents at that threshold; half-mile and 1-mile county minima are the smallest county's whole population because every resident is beyond those distances).
- Bronze tract max counts are reachable: every tract max is ≤ the corresponding county/state max in gold.
- `Pop2010` tract min is 2; gold `num_population` min (county) is 1,717. Georgia 2010 population total 9,687,653 matches gold state max.

**R5 — Aggregate reconciliation.** County rows are sums of tracts, not averages. Independent recomputation confirms: for every threshold, the 159 county rows sum exactly to the state row for both `num_population_low_access` and `num_population` (`county sums to state: verified`).

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | County and state rows, not tracts: 2010 tracts summed to counties, state sums all 1,957 Georgia tracts. | R1, R5 | CONFIRMED | Recomputed county/state sums match gold exactly; `county sums to state: verified`. |
| C2 | docstring | State total equals Georgia's 2010 Census count, 9,687,653. | R1 | CONFIRMED | `bronze_state_pop=9687653, gold_state_pop=9687653, match=True`. |
| C3 | docstring | `distance_threshold` has seven values from ERS columns. | P2, contract | CONFIRMED | Gold distinct values exactly the 7 contract enums. |
| C4 | docstring | Urban/rural definitions sort first alphabetically and first in the enum. | contract enum order | CONFIRMED | Enum order starts `1_mile_urban_10_miles_rural`, `half_mile_urban_10_miles_rural`, `1_mile_urban_20_miles_rural`. |
| C5 | docstring | Thresholds nest; `num_population` repeats per place, so `non_additive`. | nesting probe, one_population probe | CONFIRMED | `nesting violations: 0`; `population differs across thresholds: 0`. |
| C6 | docstring | ERS `NULL` counts mean nobody beyond the distance and are summed as 0. | null evidence checks, R1 | CONFIRMED | Manifest `null_count_evidence.checks` all 0; recompute with NULL→0 matches gold exactly. |
| C7 | docstring | `year` = 2019, the store-list year. | P5 | CONFIRMED | Distinct gold years: `[2019]`; manifest `years_processed: 1`. |
| C8 | docstring | No subgroups served (low-income, children, seniors, race, Hispanic left out). | P4, contract schema | CONFIRMED | Gold has 7 columns; 137 bronze columns documented as `source_columns_not_served`. |
| C9 | docstring | Measure is low access, not "food desert". | contract limitations | CONFIRMED | Limitations explicitly distinguishes low access from USDA low-income/low-access designation. |
| C10 | docstring | Only filter is `State == "Georgia"`, recorded as `state_not_georgia`. | manifest, R1 | CONFIRMED | `filtered_explicit_by_reason.state_not_georgia: 70574`; 1,957 Georgia rows retained. |
| C11 | docstring | 1,957 Georgia tracts → 159 county rows + 1 state row per threshold = 1,120 gold rows. | P1, P5 | CONFIRMED | `rows: 1120`; each threshold has 159 county + 1 state row. |
| C12 | manifest | Bronze file has 72,531 rows × 147 columns. | direct read | CONFIRMED | `bronze rows: 72531`, `bronze columns: 147`. |
| C13 | manifest | `total_gold` = 1,120, `total_filtered` = 71,411, `years_processed` = 1. | P5 | CONFIRMED | Actual gold rows 1,120; manifest matches. |
| C14 | manifest | Filter reason `state_not_georgia` = 70,574. | direct read | CONFIRMED | 72,531 national − 1,957 Georgia = 70,574. |
| C15 | manifest | `county_fips` mapping has 159 counties, `unmapped_count` = 0. | R2 | CONFIRMED | 159 county name/FIPS pairs, 0 mapping mismatches. |
| C16 | manifest | `distance_threshold` mapping has 7 values, `unmapped_count` = 0. | P2 | CONFIRMED | 7 source columns mapped to 7 gold values. |
| C17 | manifest | Metric stats: `num_population` min/max 1,717/9,687,653; `num_population_low_access` 0/8,002,291; `pct` 0/1. | direct gold query | CONFIRMED | Gold values match manifest stats. |
| C18 | manifest | `null_count_evidence` checks all 0 and null counts by column as listed. | manifest | CONFIRMED | All 28 evidence checks = 0; per-column null tallies present. |
| C19 | manifest | Documented figures: state percentages, main count 2,992,914, 20-mile count 452, population 9,687,653, top county 13053 at 97.6%, 6 zero counties, 253,199 group quarters, 10 GQ flag tracts. | R1, bronze recomputation | CONFIRMED | All recomputed figures match manifest and contract prose. |
| C20 | manifest | `county_ranges_by_threshold` min/median/max/zero counts as listed. | direct gold query | CONFIRMED | Values match manifest. |
| C21 | contract | Description/purpose/usage/limitations accurately describe the data. | cross-read with bronze | CONFIRMED | Year meaning, distance definitions, exclusions, and caveats all align with bronze and reference guide. |
| C22 | contract | Grain is `[year, county_fips, tract_geoid, distance_threshold]`. | P1 | CONFIRMED | Grain unique; no duplicate keys. |
| C23 | contract | `key_metric` is `pct_population_low_access`. | contract, gold schema | CONFIRMED | `key_metric: pct_population_low_access`. |
| C24 | contract | `num_population_low_access` is numerator, `num_population` is denominator. | contract, R1 | CONFIRMED | `metric_component` set correctly; shares recomputed from these counts. |
| C25 | contract | `distance_threshold` enum has exactly 7 values. | P2 | CONFIRMED | 7 values, no extras. |
| C26 | contract | `year_range` is 2019–2019. | P5 | CONFIRMED | Only year 2019 present. |
| C27 | contract | `tract_geoid` always NULL. | P3 | CONFIRMED | `tract_geoid null count: 1120`. |
| C28 | contract | `county_fips` NULL on Georgia row. | P3 | CONFIRMED | 7 NULLs matching 7 state rows. |
| C29 | contract | `zero_is_real: true` (no suppression). | manifest + quality checks | CONFIRMED | `_validation.json`: `no_suppression_markers` pass; `metrics_never_null` pass. |
| C30 | contract | `non_additive` declared for `distance_threshold`. | contract, nesting probe | CONFIRMED | Non-additive block present; nesting violations 0. |
| C31 | contract | `year_meaning` describes store-list 2019, population 2010 Census. | cross-read | CONFIRMED | Matches docstring, limitations, and bronze provenance. |
| C32 | bronze-data-structure.md | Georgia has 1,957 tracts. | direct read | CONFIRMED | `Georgia rows: 1957`. |
| C33 | bronze-data-structure.md | Statewide shares: main 30.89%, half/10 55.78%, 1/20 29.82%, half-mile 82.60%, 1-mile 54.77%, 10-mile 1.09%, 20-mile 452 people. | R1 | CONFIRMED | Recomputed percentages and counts match exactly. |
| C34 | bronze-data-structure.md | Missing values are literal `NULL`, not blank. | direct read | CONFIRMED | `NULL` counts by column match structure doc; no blank-cell survivors. |
| C35 | bronze-data-structure.md | Asian / Pacific Islander are separate buckets; no combined bucket. | contract schema | CONFIRMED | No demographic FK; subgroups not served; structure doc note consistent. |

## Code Findings

Targeted audit of `src/etl/health/usda/food_access_2019/transform.py` after probe completion:

1. **`_to_int` NULL handling** (`cast(..., strict=True)` after mapping `NULL` → None): verified-safe. Any non-integer, non-NULL cell raises; the bronze file contains only integers and the literal `NULL`.
2. **`fill_null(0)` in `resolve_null_counts`**: intentional and guarded. The function first runs 28 evidence checks and raises if any fail; the manifest records the per-column NULL tallies.
3. **`add_county_fips` left join on counties dimension**: verified-safe. The join key `county_fips` is derived from the tract GEOID prefix; the code checks for unknown FIPS, name mismatches, and missing counties, raising on any.
4. **`replace_strict(SOURCE_TO_THRESHOLD)` in `aggregate`**: strict replacement; an unmapped source column would raise.
5. **`wide.unpivot(...)` then division for the key metric**: denominator `Pop2010` is checked ≥ 1 earlier, so no division-by-zero risk.
6. **`pl.concat([county, state], how="diagonal")`**: verified-safe. The county and state DataFrames share the same columns before concat.
7. **`deduplicate_by_levels(..., sort_col=DENOMINATOR)`**: no-op by construction; the preceding `assert_no_natural_key_collisions` already guarantees unique keys.
8. **`null_aggregate_geography`**: applies `HEALTH_DOMAIN_CONFIG["detail_level_geography_rules"]`, correctly NULLing `county_fips` and `tract_geoid` on state rows.

No silent-failure construct was found whose dangerous input occurs in this bronze and whose effect is not already covered by a hard-fail check.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- `schema_hash`: `7ec2e12494bc15b0c0fc6383971744a23b3d0544477b5e5aa30bfa0af5fc75a9`.
- `_validation.json`: passed with 22 pass / 0 fail / 0 warning, including all 14 contract quality SQL checks.
- Transform, manifest, and validation are fresh (`transform mtime <= manifest generated_at <= validation timestamp`).
- Probe coverage: full row ledger (state + all 159 counties × 7 thresholds), category tally for both grain categoricals, metric totals, extremes, nesting, county-to-state reconciliation, and reverse column lineage.

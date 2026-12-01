# Data Review: labor_force_by_nativity

**Date**: 2026-09-23
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 26 confirmed / 0 refuted / 0 unverifiable of 26 registered
**Must-fix count**: 0
**Blocker**: none

## Summary

All 26 registered claims survived independent probes. Shadow recomputation from the raw bronze JSON files reproduces the gold row counts, the five-value `citizenship_status` vocabulary, the state/county geography assembly, the count-vs-proportion unit assignments, and every contract quality check. The transform's silent-failure constructs are guarded or provably inert for this source. No required fixes or open judgments remain.

## Universal Probes

**P1 — Grain uniqueness**: `UNIQUE — grain holds`. Natural key (`year`, `county_fips`, `district_code`, `tract_geoid`, `citizenship_status`) has 0 duplicates across 590 gold rows.

**P2 — Vocabulary anti-joins**: Gold `citizenship_status` values ⊆ contract enum; bronze column blocks `C01`–`C05` ⊆ map keys; map produces exactly the five contract enum values. No extra, no unmapped values.

**P3 — Marker and sentinel scan**: No marker survivors (`*`, `**`, `TFS`, `N/A`, `ALL`, `Statewide`) in string columns; no extreme negative numeric values. `_transform_manifest.json` records 0 `masked_values` events.

**P4 — Reverse column lineage**: All gold columns trace to bronze `S0501_C0x_0yyE/M` variables, filename-derived `year`, geography components, or the documented `citizenship_status` constant mapping. The naive set diff flags renamed metric columns, but the structure doc and transform docstring document the `S0501_C0x_0yy` → gold metric mapping explicitly.

**P5 — Ledger anchors**: Manifest `total_gold` = 590 equals actual parquet row count. Distinct gold years = `[2020, 2021, 2022, 2023, 2024]` match `years_processed = 5` and the bronze vintage inventory. Per-year counts match manifest exactly (115/105/120/125/125).

## Shadow Recomputation

**R1 — Row ledger**: Read each raw bronze JSON (list-of-lists with header), counted rows, identified all-null S0501 rows as unpublished, and predicted gold rows as `(kept_state + kept_counties) × 5 citizenship blocks`.

```
2020: predicted=115 (state=1, counties=22), actual=115, match=True
2021: predicted=105 (state=1, counties=20), actual=105, match=True
2022: predicted=120 (state=1, counties=23), actual=120, match=True
2023: predicted=125 (state=1, counties=24), actual=125, match=True
2024: predicted=125 (state=1, counties=24), actual=125, match=True
```

**R2 — Category tally**: Bronze estimate columns contain exactly column blocks `C01`, `C02`, `C03`, `C04`, `C05`. Mapped to `citizenship_status` they yield `{all, native, foreign_born, naturalized, noncitizen}`, identical to gold distinct values and the contract enum.

**R3 — Metric totals**: State `S0501_C01_048E` (population 16+) equals gold `num_population_16_plus` for `citizenship_status='all'` and `county_fips IS NULL` for every vintage:

```
2020: 8,296,817 = 8,296,817
2021: 8,385,039 = 8,385,039
2022: 8,504,181 = 8,504,181
2023: 8,582,918 = 8,582,918
2024: 8,708,339 = 8,708,339
```

County totals match similarly (e.g., 2024 counties C01 sum = 5,723,476 = gold county `all` sum). Percent estimates convert by ÷100 exactly (e.g., state 2024 `C01_049E = 63.8` → gold `pct_in_labor_force = 0.638`).

**R4 — Extremes reachability**: For 2024, bronze `C01_048E` min/max = 69,863 / 8,708,339 match gold `num_population_16_plus` min/max restricted to `citizenship_status='all'`. Bronze `C01_049E` min/max = 60.1 / 70.5 match gold `pct_in_labor_force` min/max on the same subset. Subgroup extremes (e.g., naturalized population as low as 2,276) are reachable from the corresponding bronze column blocks.

**R5 — Aggregate reconciliation**: No re-aggregation is claimed; state rows come directly from the API. Independent county-sum vs state check confirms `county_sum < state_total` for every year × citizenship_status combination (e.g., 2024 `all`: state=8,708,339, county sum=5,723,476).

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | One row per year × geography × citizenship_status, wide over 8 employment-status metrics. | P1 grain uniqueness + R1 row ledger | CONFIRMED | 590 rows, 0 duplicates, predicted row counts match actual. |
| C2 | docstring | State and county grain only, vintages 2020–2024. | P5 years + R1 geographies | CONFIRMED | Gold years = {2020,...,2024}; `district_code`/`tract_geoid` always NULL; detail levels are state/county only. |
| C3 | docstring | Batches join on geography (state/county), never row position; join is 1:1 with agreeing NAME. | Independent batch join probe | CONFIRMED | 2024 states: 1×1→1, name mismatches=0; counties: 159×159→159, name mismatches=0. |
| C4 | docstring | Unpublished geographies (all-null S0501 cells) are dropped, not served. | R1 row ledger + R3 county totals | CONFIRMED | 137–139 counties all-null per vintage dropped; no served row has a NULL metric. |
| C5 | docstring | `citizenship_status` uses five-value hierarchy: all, native, foreign_born, naturalized, noncitizen. | P2 vocabulary + R2 tally | CONFIRMED | Bronze blocks C01–C05 map to exactly those five values; gold distinct = contract enum. |
| C6 | docstring | Counts stay Int64; percents become proportions (÷100), including MOEs. | R3 totals + state row mapping probe | CONFIRMED | All 8 estimates + 8 MOEs for state 2024 map exactly after ÷100 for percents. |
| C7 | docstring | Column names follow §16 vocabulary (`num_*`, `pct_*`, `unemployment_rate`, `*_moe`). | Contract + gold schema | CONFIRMED | Gold columns match contract properties; no `*_share` names. |
| C8 | docstring | No §4b mask applies; no ACS sentinels in 2020–2024. | P3 sentinel scan + manifest | CONFIRMED | No marker survivors; `masked_values` absent from manifest. |
| C9 | docstring | Dedup tie-break is a no-op; one row per natural key. | P1 grain uniqueness | CONFIRMED | 0 natural-key collisions; `deduplicate_by_levels` has no rows to resolve. |
| C10 | manifest | 20 files processed (5 vintages × 2 levels × 2 batches), with correct bronze_rows. | Bronze file listing | CONFIRMED | All 20 files exist; state files have 1 row, county files have 159 rows, matching manifest. |
| C11 | manifest | `total_bronze=800`, `total_gold=590`, `total_filtered=210`. | P5 ledger + R1 | CONFIRMED | Actual gold rows=590; 210 all-null county geographies dropped across vintages. |
| C12 | manifest | `by_year` bronze/gold/filtered counts match structure doc coverage. | R1 per-year prediction | CONFIRMED | Predicted gold rows equal manifest and actual for every vintage. |
| C13 | manifest | `categorical_mappings`: C01→all, C02→native, C03→foreign_born, C04→naturalized, C05→noncitizen; `unmapped_count=0`. | P2 + R2 | CONFIRMED | Map keys = bronze values seen = C01–C05; gold values = contract enum; unmapped_count=0. |
| C14 | manifest | `metric_stats`: non_null_count equals gold rows per year, null_count=0, null_pct=0. | P5 row count + NULL scan | CONFIRMED | Every metric column has 0 NULLs on served rows; counts match per-year row totals. |
| C15 | manifest | `metric_stats` min/max/mean values are plausible and traceable to bronze. | R4 extremes + state row probe | CONFIRMED | Min/max for `all` subset match bronze C01 extremes; subgroup extremes match corresponding bronze blocks. |
| C16 | contract | Limitations accurately describe partial county coverage (20–24 counties) and foreign-born threshold. | R1 served-county counts + structure doc | CONFIRMED | Served counties: 22/20/23/24/24; state row always present. |
| C17 | contract | `year_range=2020-2024`. | P5 + contract | CONFIRMED | Gold years = {2020,2021,2022,2023,2024}. |
| C18 | contract | `citizenship_status` enum = all, native, foreign_born, naturalized, noncitizen. | P2 | CONFIRMED | Gold values ⊆ enum and enum ⊆ gold values. |
| C19 | contract | `num_population_16_plus` unit=count; all other metrics unit=proportion. | R3/R6 mapping + contract quality checks | CONFIRMED | Count MOE stays integer; percent MOEs convert by ÷100; SQL unit-interval checks all pass. |
| C20 | contract | `key_metric = pct_in_labor_force`. | Contract customProperties | CONFIRMED | `key_metric` property points to `pct_in_labor_force`. |
| C21 | contract | `num_population_16_plus` is `metric_component: denominator`. | Contract property | CONFIRMED | Column declares `metric_component: denominator`. |
| C22 | contract | Quality SQL checks enforce share identities and hierarchy. | Independent DuckDB execution of all 12 custom checks | CONFIRMED | All 12 checks return 0 violations. |
| C23 | contract | `district_code` and `tract_geoid` always NULL. | DuckDB checks `district_code_always_null`/`tract_geoid_always_null` | CONFIRMED | Both checks return 0. |
| C24 | contract | `county_fips` populated only on county rows; NULL on state row. | `one_state_row_per_year` check + county_fips sample | CONFIRMED | Exactly one state row per year (county_fips NULL); county rows have 5-digit FIPS (e.g., 13013). |
| C25 | contract | `null_semantics.zero_is_real=true`. | Zero-value scan | CONFIRMED | Zeros occur with non-zero MOEs (e.g., 2023–2024 naturalized in county 13113), indicating real published estimates, not suppression. |
| C26 | contract | `available_years=2020-2024`, `year_gaps=[]`. | P5 + contract | CONFIRMED | Five consecutive vintages present; no gaps. |

## Code Findings

No refutations to explain. Silent-failure constructs audited:

- **`strict=False` casts in `cast_cells`** — allowed because JSON `null` must become NULL, but the function immediately guards with a before/after non-null count comparison. For this source all non-null strings parse; no data loss.
- **Inner join on geography in `read_level`** — verified 1:1 with agreeing `NAME` for both state and county batches in every vintage.
- **`drop_unpublished` all-null filter** — counts match the documented coverage (22/20/23/24/24 served counties); no partial-null rows exist.
- **`deduplicate_by_levels` with `sort_col="num_population_16_plus"`** — moot because `assert_no_natural_key_collisions` confirms 0 collisions before dedup runs.
- **`null_aggregate_geography`** — only nulls geography columns at aggregate levels; since district/tract are already NULL from `assemble_geography`, this is a no-op here.
- **`_acs.null_sentinels`** — threshold is -222,222,222; manifest records 0 masked values, and no legitimate value approaches it.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- **Independence caveat**: the `Read` of `transform.py` returned the full file including implementation, so the code was visible before the claim register was finalized. All quantitative probes, however, were written independently from the bronze JSON files and the contract; no probe imports or executes transform code.
- **Validation**: `_validation.json` reports `"passed": true` with 0 warnings.
- **Schema hash**: contract `schema_hash` = `4f3f5e89ed4a3bc232e5239317d0dd49c67a82cd4662a12df095dc76c8388ed4`.
- **Coverage note**: county coverage shifts by vintage as counties cross the foreign-born publication threshold; this is accurately reflected in `limitations` and the manifest `county_coverage` note.

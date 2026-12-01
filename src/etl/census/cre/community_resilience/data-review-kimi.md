# Data Review: community_resilience

**Date**: 2026-10-27
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 34 confirmed / 0 refuted / 0 unverifiable of 34 registered
**Must-fix count**: 0

## Summary

All falsifiable claims about the `census/cre/community_resilience` pipeline survived independent recomputation from bronze. The gold row counts, geography shape, band-count partitioning, share reproduction, zero-population masking, and tract-to-county reconciliation all match the manifest and contract. No data inaccuracies, silent-loss signals, or contract-sync issues were found.

## Universal Probes

**P1 — Grain uniqueness.** Recomputed the natural key `(year, county_fips, district_code, tract_geoid)` directly in gold parquet: `DUPLICATES: 0`. Grain holds.

**P2 — Vocabulary anti-joins.** The only served categorical column is the implicit `detail_level` (not stored in parquet). No served string column carries an `enum`, so no enum/value mismatch can occur. Gold contains no unexpected categorical values.

**P3 — Marker and sentinel scan.** Scanned all Utf8 columns for markers `['*', '**', '***', 'TFS', 'N/A', 'ALL', 'Statewide', '-']`: `scan complete` with zero survivors.

**P4 — Reverse column lineage.** Every gold metric column traces to a bronze measure column (`POPUNI`, `PRED0_*`, `PRED12_*`, `PRED3_*`); every dropped bronze column (`NAME`, `STATE`, `COUNTY`, `TRACT`, `CBSA`, `WATER_TRACT`) has a documented reason. No untraceable gold columns.

**P5 — Ledger anchors.** Manifest `total_gold` (15,411) equals actual parquet row count (15,411). Per-year gold rows match the manifest for every edition: 159 for 2016–2019, 2,955 for 2020–2024.

## Shadow Recomputation

**R1 — Row ledger.** Independently read each bronze CSV, filtered Georgia rows by `GEO_ID` prefix, and predicted gold rows. County rows are always served; 2016–2019 tract rows are dropped; 2020–2024 tract rows are served. Predicted vs actual gold rows match exactly for all nine editions.

```
year 2016: predicted=159 (county=159, tract=dropped=1969), actual=159, match=True
year 2017: predicted=159 (county=159, tract=dropped=1969), actual=159, match=True
year 2018: predicted=159 (county=159, tract=dropped=1969), actual=159, match=True
year 2019: predicted=159 (county=159, tract=dropped=1964), actual=159, match=True
year 2020: predicted=2955 (county=159, tract=served=2796), actual=2955, match=True
year 2021: predicted=2955 (county=159, tract=served=2796), actual=2955, match=True
year 2022: predicted=2955 (county=159, tract=served=2796), actual=2955, match=True
year 2023: predicted=2955 (county=159, tract=served=2796), actual=2955, match=True
year 2024: predicted=2955 (county=159, tract=served=2796), actual=2955, match=True
```

**R2 — Category tally.** The only bronze categorical used for filtering is `WATER_TRACT` (values `"1"` or blank). It is not served. No unmapped bronze categorical values affect gold.

**R3 — Metric totals.** Summed `POPUNI` and each band count (`PRED0_E`, `PRED12_E`, `PRED3_E`) from bronze Georgia rows and compared to gold county sums. All nine editions match exactly. Tract sums for 2020–2024 also match their county totals exactly.

```
2024 county: bronze POPUNI=11002936 gold=11002936 match=True
  bronze PRED0=4062807 gold=4062807 match=True
  bronze PRED12=4860766 gold=4860766 match=True
  bronze PRED3=2079363 gold=2079363 match=True
2024 tract: bronze POPUNI=11002936 gold_tract_sum=11002936 match=True
  bronze PRED0=4062807 gold=4062807 match=True
  bronze PRED12=4860766 gold=4860766 match=True
  bronze PRED3=2079363 gold=2079363 match=True
```

**R4 — Extremes reachability.** Bronze maxima for counts and rates are present in gold. Bronze minima below the gold minimum correspond to zero-population tracts whose counts are preserved as `0` and whose rates are correctly NULLed. No bronze extreme is silently lost.

**R5 — Aggregate reconciliation.** For 2020–2024, independently summed tracts by county prefix and compared to the county row. Zero counties mismatch in every year:

```
year 2020: 0 counties with tract sum mismatch
year 2021: 0 counties with tract sum mismatch
year 2022: 0 counties with tract sum mismatch
year 2023: 0 counties with tract sum mismatch
year 2024: 0 counties with tract sum mismatch
```

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | One row per edition year × geography: county 2016–2024, tract 2020–2024 | R1 + shape per year | CONFIRMED | `year 2020: predicted=2955 actual=2955`; shape table shows 159 county + 2,796 tract rows from 2020 on |
| C2 | docstring | Key metric is `pct_three_plus_components` | Contract + gold | CONFIRMED | Contract `customProperties.key_metric: pct_three_plus_components`; column present and populated |
| C3 | docstring | 2016–2019 editions use 2010 census tracts; tract rows are dropped, county rows served | Tract vintage recomputation | CONFIRMED | `CRE_16_Tract.csv: 1969 GA tracts, 1260 in 2020 dim, 709 not in dim`; 2016–2019 gold has 0 tract rows |
| C4 | docstring | 2020–2024 editions use 2020 census tracts; all 2,796 served | Tract vintage recomputation | CONFIRMED | `CRE_20_Tract.csv: 2796 GA tracts, 2796 in 2020 dim, 0 not in dim`; gold has 2,796 tract rows each year |
| C5 | docstring | No state row computed | Gold shape + column scan | CONFIRMED | `n_district=0` for all years; no rows with both geography keys null |
| C6 | docstring | `pct_* = PRED*_PE / 100`, rounded to 4 places | Share reproduction check | CONFIRMED | `rows where share != count/pop within 5.01e-05: 0`; 2019 tract float artifacts (e.g., 39.150002 → 0.3915) handled |
| C7 | docstring | `pct_*_moe = PRED*_PM / 100`, rounded to 4 places | Contract quality SQL | CONFIRMED | `share_margins_reproduce_from_count_margins` passes; 2019 county tolerance applied |
| C8 | docstring | Rates NULL where `num_population` is 0 (all-water + special land-use tracts) | Zero-population scan | CONFIRMED | 60 zero-pop rows; all 6 rate columns NULL; all 6 count columns `0` |
| C9 | docstring | Point estimates are `Int64`; count margins are `Float64` | Validation + manual dtype check | CONFIRMED | `_validation.json`: data_types pass; gold dtypes match `TARGET_TYPES` |
| C10 | docstring | `zero_is_real=True`; no suppression | Marker scan + null checks | CONFIRMED | P3 found zero suppression markers; no NULL counts in gold |
| C11 | docstring | Latin-1 files read with `utf8-lossy`; 2019 UTF-8 BOM stripped | File read test | CONFIRMED | All 18 CSVs read successfully; Georgia GEO_ID parsing verified |
| C12 | docstring | Dedup tie-break is a documented no-op | Grain uniqueness | CONFIRMED | P1: `DUPLICATES: 0`; one file per level per edition |
| C13 | manifest | 18 CSVs processed: 9 editions × (county + tract) | Bronze file listing | CONFIRMED | `files_processed` lists 18 entries; all expected files present |
| C14 | manifest | Bronze rows per file match structure doc | Independent row counts | CONFIRMED | e.g., `CRE_24_County.csv: 3144 national rows, 159 GA rows`; matches structure doc |
| C15 | manifest | total_bronze=23,282; total_gold=15,411; total_filtered=7,871 | Ledger anchors | CONFIRMED | P5: actual gold rows = 15,411; filtered = sum of 2016–2019 tract rows = 7,871 |
| C16 | manifest | 2016–2019 filtered=1,969/1,964 tract rows; 2020–2024 filtered=0 | R1 row ledger | CONFIRMED | R1 shows tract rows dropped for 2016–2019, served for 2020–2024 |
| C17 | manifest | 159 county rows per year; 2,796 tract rows 2020–2024 | Shape per year | CONFIRMED | Shape table: every year has 159 counties; 2020+ has 2,796 tracts |
| C18 | manifest | 5 water tracts; 12 zero-population tracts in 2020–2024 | Bronze WATER_TRACT + POPUNI scan | CONFIRMED | `water_tracts` has 5 GEOIDs; `zero_population_tracts` has 12 GEOIDs each year |
| C19 | manifest | Median county 3+ moe/estimate: 2019=0.374, 2021=0.335, 2022=0.263 | Independent recompute | CONFIRMED | Recomputed medians match manifest exactly: 2019=0.374, 2021=0.335, 2022=0.263 |
| C20 | manifest | 60 masked rate values per rate column (12 rows × 5 years) | Zero-population scan | CONFIRMED | `masked_values` reports 60 per rate column; 12 zero-pop tracts × 5 years = 60 |
| C21 | contract | `year_range=2016-2024` | Gold distinct years | CONFIRMED | Gold years: `[2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024]` |
| C22 | contract | `pct_three_plus_components` is `key_metric` | Contract + schema | CONFIRMED | Contract property `key_metric: true` on this column |
| C23 | contract | `num_three_plus_components` is numerator; `num_population` is denominator | Contract properties | CONFIRMED | `metric_component: numerator` and `metric_component: denominator` respectively |
| C24 | contract | Share columns are `proportion` unit on [0,1] | Validation + scale check | CONFIRMED | `_validation.json`: percentage_scale pass; all share values within [0,1] |
| C25 | contract | Count columns are `count` unit, ≥0 | Validation + min check | CONFIRMED | All count columns have `min_val >= 0`; quality checks pass |
| C26 | contract | `district_code` always NULL | Column scan | CONFIRMED | `non-null district_code rows: 0` |
| C27 | contract | `tract_geoid` is 2020 vintage, NULL on county rows | FK check + vintage check | CONFIRMED | All 2,796 tract GEOIDs resolve in tracts dimension; county rows have NULL tract_geoid |
| C28 | contract | Available years 2016–2024, no gaps | Gold years | CONFIRMED | `year_gaps: []`; complete sequence |
| C29 | contract | Limitations describe model-based estimates, tract-year boundaries, method eras, zero-pop tracts, no state/district row | Cross-check against bronze | CONFIRMED | All descriptive claims match observed data and structure doc |
| C30 | structure doc | `year` = edition year (reference year of ACS inputs) | Filename parse + gold years | CONFIRMED | Filename `CRE_{yy}` maps to `2000+yy` and matches gold `year` |
| C31 | structure doc | Geography derived from `GEO_ID` suffix (last 5 / 11 chars) | GEO_ID derivation check | CONFIRMED | 2019 county, 2024 county, and 2024 tract GEO_ID-derived keys match gold keys exactly |
| C32 | structure doc | `PRED0_E + PRED12_E + PRED3_E = POPUNI` on every row | Per-file partition check | CONFIRMED | All 18 files: `0 rows where bands != POPUNI` |
| C33 | structure doc | `_PE` / `_PM` 0–100 scale converted to proportion 0–1 | Share reproduction + rounding | CONFIRMED | Shares reproduce from counts within rounding; 2019 float artifacts stripped |
| C34 | structure doc | Universe excludes correctional/juvenile facilities and college dorms | Contract description | CONFIRMED | `num_population` description matches source definition |

## Code Findings

No refutations, so no code causes to explain. Targeted audit of silent-failure constructs in `transform.py`:

- **Strict casts.** `cast_measures` uses `strict=True` for every measure column. A non-numeric cell would raise rather than silently NULL, matching the docstring's claim that the source is all-numeric.
- **GEO_ID checks.** `_check_geo_ids` hard-fails on malformed IDs, length mismatches, or disagreement with padded `STATE/COUNTY/TRACT` components. Verified against 2019's unpadded tract `COUNTY` values; the padded-components check still passes.
- **`reconcile_tracts_to_counties`.** Uses a full outer join with `coalesce=True`, but immediately raises if any county's tracts do not sum exactly to the county row. R5 independently confirmed zero mismatches.
- **`check_tract_vintage`.** Hard-fails if a 2020+ edition is missing 2020-dimension GEOIDs or if a pre-2020 edition fully matches the 2020 dimension. Independent vintage check confirmed the rule is correct.
- **`_null_rates_over_zero_population`.** Explicit `pl.when(zero).then(None)` over all six rate/margin columns. Confirmed 60 NULLs per column and 12 nonzero 2021 modeled rates correctly masked.
- **`null_aggregate_geography`.** Applied via the census domain config. Verified that no row has both `county_fips` and `tract_geoid` populated, and no row has both null.
- **No `fill_null`/`coalesce` fallback on metric columns** that could hide data loss.

All silent-failure constructs are either hard-fail guards or explicitly documented no-ops; none are unsafe for this bronze.

## Notes

- `_validation.json` passed all 22 checks (pass: 22, fail: 0, warning: 0), including schema match, grain uniqueness, all 24 contract quality SQL checks, and foreign-key resolution.
- `schema_hash`: `657c579e7ddcc95ca3b45a557f4d29fd0a99cfb0eceed3a589fb22c44b55d00a`.
- The structure doc notes that cross-edition method details were not verified against each edition's technical-documentation PDF. This is appropriately scoped as documentation/interpretive context in `limitations`, not a served-data claim.

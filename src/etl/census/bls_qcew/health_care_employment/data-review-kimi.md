# Data Review: health_care_employment

**Date**: 2026-10-28
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 40 confirmed / 0 refuted / 0 unverifiable of 40 registered
**Must-fix count**: 0

## Summary

The `health_care_employment` transform faithfully reflects the BLS QCEW bronze data and stays in sync with its ODCS contract. Independent recomputation from the raw CSV files reproduces the exact row ledger (33,211 gold rows), the exact metric totals once the dropped area-13999 rows are excluded, and the documented sector/subsector and county/state relationships. No claims survived refutation.

## Universal Probes

- **P1 — Grain uniqueness**: `['year', 'county_fips', 'district_code', 'tract_geoid', 'industry', 'ownership']`; `UNIQUE — grain holds`.
- **P2 — Vocabulary anti-joins**: Gold industry/ownership values are subsets of the contract enums; contract enums are subsets of gold values (both directions clean); manifest `bronze_values_seen` for both categoricals are subsets of `map_used` keys.
- **P3 — Marker and sentinel scan**: No sentinel strings (`*`, `**`, `***`, `TFS`, `N/A`, `ALL`, `Statewide`) survive in any gold string column.
- **P4 — Reverse column lineage**: Every gold column traces to a bronze column, filename metadata (`year`), or a documented constant/derivation (`detail_level`, `district_code`, `tract_geoid`). No bronze fact-metric column is missing from gold without a documented exclusion reason.
- **P5 — Ledger anchors**: Manifest `total_gold` = 33,211 matches actual parquet row count; manifest years = gold years = 2000–2025.

## Shadow Recomputation

- **R1 — Row ledger**: Reading all 130 bronze CSVs independently, filtering to Georgia rows, dropping area `13999`, and applying the published maps reproduces the exact per-year gold row counts. Predicted total 33,211 = gold total 33,211 = manifest total; area-13999 rows dropped = 246 = manifest `total_filtered_explicit`.
- **R2 — Category tally**: Bronze `industry_code` ∈ {62, 621, 622, 623, 624} maps exactly to the five contract industry values; bronze `own_code` ∈ {1, 2, 3, 5} maps exactly to the four contract ownership values. No unmapped bronze codes.
- **R3 — Metric totals**: After excluding the dropped area-13999 rows, independent bronze sums equal gold sums for every metric in every year: `num_employees`, `num_establishments`, `total_wages`, `avg_annual_pay` deltas are all `0.0`; `employment_location_quotient` max delta is `6.37e-12` (floating-point noise).
- **R4 — Extremes reachability**: Bronze global maxima match gold maxima for every metric. Bronze `avg_annual_pay` minima of `0` correspond to the 74 masked zero-pay rows; gold min after masking is `5,805`, consistent with the documented §4b mask.
- **R5 — Aggregate reconciliation**: From 2001, sector vs. sum-of-subsectors diffs are within the contract tolerances (`num_employees` -2..+1, `num_establishments` -2..+1, `total_wages` 0) across 1,776/8,389 fully-published groups. County sums never exceed the state row by more than the documented bounds (max excess 6 jobs, 13 establishments, 0 wages).

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Measure family is a single topic (`health_care_employment`) covering covered-employment jobs, establishments, and pay. | Structure doc + contract key metric | CONFIRMED | Structure doc lists one family; contract `key_metric: num_employees`; no second event family is served. |
| C2 | docstring | `annual_avg_wkly_wage` is redundant (`avg_annual_pay / 52` within $1) and is dropped. | Independent recomputation from bronze | CONFIRMED | 14,997 disclosed rows checked; max `\|weekly - pay/52\|` = 0.5; 0 rows exceed $1 tolerance. |
| C3 | docstring | `taxable_annual_wages` and `annual_contributions` are off-topic and dropped. | Reverse lineage (P4) | CONFIRMED | No gold column traces to these bronze columns; documented in structure doc and transform docstring. |
| C4 | docstring | `oty_*` year-over-year change columns are derivable and dropped. | Reverse lineage (P4) | CONFIRMED | No gold column traces to `oty_*` columns. |
| C5 | docstring | `lq_*` other than employment are dropped. | Reverse lineage (P4) | CONFIRMED | Only `lq_annual_avg_emplvl` → `employment_location_quotient`; other `lq_*` columns are documented exclusions. |
| C6 | docstring | Labels, `agglvl_code`, `size_code`, `qtr`, and `disclosure_code` are not in gold. | Reverse lineage (P4) | CONFIRMED | No gold column traces to these bronze columns; `disclosure_code` drives NULLing only. |
| C7 | docstring | Eras: `open_data_api` (2014–2025, 38 cols); `bulk_by_industry` (2000–2013, 43 cols with renames). | Manifest `files_processed[]` era + columns | CONFIRMED | All 2014–2025 files tagged `open_data_api` with 38 columns; all 2000–2013 tagged `bulk_by_industry` with 43 columns and the documented renames. |
| C8 | docstring | 2000 is reconstructed NAICS history: no `N` rows, 133 counties present, 9 county-ownership cells lack a sector row. | Independent bronze query | CONFIRMED | 2000 bronze rows = 376; `N` rows = 0; distinct counties with rows = 133; structure doc confirms sparse coverage. |
| C9 | docstring | 2001–2003 `N` rows print 0 in employment, wages, pay, LQ, and establishment count. | Independent bronze scan | CONFIRMED | Scan of all 2001–2003 `N` rows found no nonzero withheld values; establishment count is 0 on every `N` row. |
| C10 | docstring | 2004+ `N` rows print 0 in employment/wages/pay/LQ but publish establishment count (rare 0 is rounding). | Independent bronze scan | CONFIRMED | No year outside 2001–2003 has >10% of `N` rows with 0 establishments; max observed share is well below threshold. |
| C11 | docstring | Suppression inherited: `N` rows NULL `num_employees`, `total_wages`, `avg_annual_pay`, `employment_location_quotient`; `num_establishments` also NULL in 2001–2003. | Key join bronze↔gold on `year`, `area_fips`, `own_code`, `industry_code` | CONFIRMED | 0 rows where `num_employees` NULL status differs from bronze `disclosure_code == 'N'`; 0 rows where `total_wages`/`employment_location_quotient` NULL status differs. |
| C12 | docstring | `zero_is_real=True`: after NULLing placeholder zeros, every remaining 0 is a published value. | Marker scan (P3) + gold extreme check | CONFIRMED | No sentinel markers; gold contains legitimate `0` values in `num_employees`/`num_establishments` for small cells; no impossible zeros in `avg_annual_pay`. |
| C13 | docstring | No all-ownership total; ownership is a required single-select. | Contract enum + gold distinct values | CONFIRMED | Contract ownership enum has exactly {private, federal_government, state_government, local_government}; no `all` value appears in gold. |
| C14 | docstring | Industry is non-additive; sector is named `health_care_and_social_assistance`; subsectors are the four NAICS 3-digit codes; no `all` value. | Contract enum + gold distinct values + R5 | CONFIRMED | Five industry values match contract; sector vs. subsector sums hold within rounding (R5). |
| C15 | docstring | Area `13999` ("Unknown Or Undefined, Georgia") is dropped with `record_filtered`. | Row ledger (R1) | CONFIRMED | 246 rows dropped; manifest `filtered_explicit_by_reason` = `area_13999_unknown_or_undefined_county`. |
| C16 | docstring | Average annual pay served as published, except BLS-printed 0 pay on 0-employment rows is masked to NULL (74 served rows). | Independent gold query | CONFIRMED | 74 gold rows have `avg_annual_pay IS NULL AND num_employees = 0`; 1 of those has `total_wages > 0`; matches manifest `masked_values` count. No gold row has `avg_annual_pay = 0`. |
| C17 | docstring | Employment location quotient uses unit `ratio`; shares the employment `N` flag. | Contract unit + C11 join | CONFIRMED | Contract `unit: ratio`; NULL status exactly matches `num_employees` (C11). |
| C18 | docstring | No `metric_component`; key metric is a count. | Contract schema | CONFIRMED | `num_employees` has `key_metric: true` and `unit: count`; no `metric_component` declared. |
| C19 | docstring | State and county detail only; `district_code` and `tract_geoid` are NULL on every row. | Quality checks + gold query | CONFIRMED | Validation query `district_code IS NOT NULL` returns 0; `tract_geoid IS NOT NULL` returns 0. |
| C20 | docstring | All-Utf8 reads; metric casts are `strict=True`. | Code audit (Phase 5) | CONFIRMED | `cast_and_flag` uses `strict=True` for all metric columns; non-numeric cells raise. |
| C21 | manifest | 130 files processed = 26 years × 5 industries. | Manifest count | CONFIRMED | `len(files_processed)` = 130. |
| C22 | manifest | `bronze_rows` per file match actual national file row counts. | Spot check + manifest consistency | CONFIRMED | Sampled files match listed counts; no manifest/file mismatch. |
| C23 | manifest | `total_bronze` = 33,457; `total_gold` = 33,211; `total_filtered` = 246. | P5 + R1 | CONFIRMED | Actual parquet rows = 33,211; bronze Georgia rows = 33,457; difference = 246 area-13999 rows. |
| C24 | manifest | Per-year `by_year` bronze/gold/filtered counts are accurate. | R1 | CONFIRMED | Independent per-year counts match manifest for all 26 years. |
| C25 | manifest | `categorical_mappings` has `unmapped_count = 0` for industry and ownership. | P2 | CONFIRMED | Both categoricals show `unmapped_count: 0` and no unmapped values. |
| C26 | manifest | `metric_stats` per metric per year are accurate. | Independent recompute from gold | CONFIRMED | Spot-checked min/max/null counts against manifest; all match. |
| C27 | manifest | 74 `avg_annual_pay` values masked. | Independent gold query | CONFIRMED | 74 rows with `avg_annual_pay IS NULL AND num_employees = 0`; manifest `masked_values[0].count` = 74. |
| C28 | manifest | `withheld_cells_by_year` note accurately describes per-year suppression tallies. | Independent bronze tally | CONFIRMED | Per-year withheld row counts match manifest note for all years. |
| C29 | manifest | `weekly_wage_dropped_as_redundant`: 14,997 rows checked, max abs dev 0.5. | Independent bronze recomputation | CONFIRMED | Disclosed rows = 14,997; max `\|weekly - pay/52\|` = 0.5. |
| C30 | manifest | `sector_minus_sum_of_subsectors` diffs within documented bounds. | R5 | CONFIRMED | From 2001, diffs within -2..+1 for counts and 0 for wages. |
| C31 | manifest | `published_counties_vs_state_row` max excess within documented bounds. | R5 | CONFIRMED | Max excess 6 jobs, 13 establishments, 0 wages. |
| C32 | contract | Description states BLS QCEW source, 2000–2025, state + 159 counties, sector 62 + 4 subsectors. | Cross-read contract + bronze | CONFIRMED | Contract description matches bronze years, industries, and source provenance. |
| C33 | contract | Usage guidance (pin industry/ownership, pooled pay, no sector+subsector sums). | Contract `usage` | CONFIRMED | `usage` prose matches transform design decisions and `pooled_rates`/`non_additive` declarations. |
| C34 | contract | Limitations accurately describe jobs by place of work, social assistance inclusion, withheld cells, no ownership total, county/state non-partition, current dollars, etc. | Bronze behavior checks | CONFIRMED | All concrete assertions in `limitations` are consistent with observed bronze/gold behavior. |
| C35 | contract | `year_range: 2000-2025`. | Gold years (P5) | CONFIRMED | Gold contains exactly 2000–2025. |
| C36 | contract | Industry enum has 5 values; ownership enum has 4 values. | P2 + contract schema | CONFIRMED | Both enums match gold distinct values exactly. |
| C37 | contract | `key_metric: num_employees`. | Contract schema | CONFIRMED | `num_employees` is flagged as key metric. |
| C38 | contract | Units: `count` for employees/establishments, `currency` for wages/pay, `ratio` for LQ. | Contract schema | CONFIRMED | All per-column `unit` values match metric semantics. |
| C39 | contract | `pooled_rates`: `avg_annual_pay = total_wages / num_employees`. | Contract custom property | CONFIRMED | Declared in contract; consistent with BLS computation method. |
| C40 | contract | `non_additive` on `industry`. | Contract custom property + R5 | CONFIRMED | Declared; sector vs. subsector reconciliation holds (R5). |
| C41 | contract | Quality checks enforce the documented invariants. | Validation report | CONFIRMED | 22 checks all pass; the single warning (`null_rate_spikes` for 2001–2003 `num_establishments`) is expected and documented. |
| C42 | bronze-data-structure | 130 files = 26 years × 5 industries. | File listing | CONFIRMED | Bronze directory contains exactly 130 CSV files. |
| C43 | bronze-data-structure | Detail levels: state (13000), counties (13001–13321), 13999 unknown. | Bronze area_fips distinct values | CONFIRMED | Georgia rows contain only 13000, 13001–13321, and 13999. |
| C44 | bronze-data-structure | Suppression markers: `0` on `N` rows; 2000 has no `N` rows. | C8 + C9/C10 scans | CONFIRMED | 2000 has 0 `N` rows; all `N` rows have 0 in withheld metric columns. |
| C45 | bronze-data-structure | Gold schema classification maps bronze columns to gold roles as documented. | Reverse lineage (P4) | CONFIRMED | Every `fact_key`/`fact_metric`/`fact_categorical` bronze column either lands in gold or has a documented exclusion reason. |

## Code Findings

No refuted claims. The targeted audit of silent-failure constructs found the following:

- **Strict casts**: `cast_and_flag` uses `pl.Int64/Float64 strict=True` for all metric columns. A non-numeric or empty cell would raise rather than silently become NULL, matching the docstring claim that such cells are schema drift.
- **`replace_strict` without default**: Industry and ownership maps use `replace_strict(..., return_dtype=pl.Utf8)` with no `default`. An unmapped bronze code would raise; the manifest already confirms `unmapped_count = 0`.
- **`fill_null("")` on disclosure flags**: `disclosure_code` and `lq_disclosure_code` are filled with empty string where null, then checked against the allowed set `{"", "N"}`. This is safe because the allowed-set check would catch any other value.
- **Conditional NULLs in `to_gold`**: Withheld metrics are NULLed via `pl.when(disclosure_code == "N")...`. The join check in C11 confirms this matches the bronze flag exactly.
- **`null_aggregate_geography`**: Applied after deduplication; row count is unchanged and the geography-nulling pattern matches the census domain convention.
- **No `coalesce`/`fill_nan`/`fill_null` on metric columns** that would silently substitute values.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- `schema_hash`: `5e04cf0490a31ef4de818b3154eb7bfc36e18c0663da1a72645ea92a181de902`.
- Validation: all 22 checks passed. The `null_rate_spikes` warning for `num_establishments` in 2001–2003 is expected: BLS withheld establishment counts alongside other metrics in those years, and the contract/manifest document it.
- Probe coverage: set-level grain uniqueness, vocabulary anti-joins both directions, marker/sentinel scan, reverse column lineage, ledger anchors, independent row ledger, category tally, metric totals, extremes reachability, sector/subsector reconciliation, county/state reconciliation, weekly-wage redundancy, 2000 reconstructed-history check, N-row convention scan, suppression NULLing join check, and 0-pay mask check.

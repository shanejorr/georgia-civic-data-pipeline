# Data Review: deaths

**Date**: 2026-10-27
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 26 confirmed / 0 refuted / 0 unverifiable of 26 registered
**Must-fix count**: 0

## Summary

The `census/pep/deaths` transform faithfully projects the shared PEP Vintage 2025 county-totals CSV into a tidy state+county fact table for 2021–2025. Independent recomputation from bronze (`data/bronze/census/pep/net_international_migration/co-est2025-alldata.csv`) confirms the row ledger, county-to-state partition, published-rate reproduction, and metric extremes all match the manifest, contract, and gold Parquet exactly. No silent-failure constructs in `transform.py` are dangerous for this bronze input.

## Universal Probes

- **P1 — Grain uniqueness**: `grain: ['year', 'county_fips', 'district_code', 'tract_geoid']` → `UNIQUE — grain holds`; 800 total rows.
- **P2 — Vocabulary anti-joins**: No categorical columns in this topic; contract enums are limited to detail-level metadata. N/A.
- **P3 — Marker and sentinel scan**: String columns are `county_fips`, `district_code`, `tract_geoid`. No survivors of `['*', '**', '***', 'TFS', 'N/A', 'ALL', 'Statewide']`; `scan complete`.
- **P4 — Reverse column lineage**: Every gold column traces to bronze: `year` from `DEATHS{Y}`/`RDEATH{Y}` suffixes; `county_fips` from `STATE`+`COUNTY`; `num_deaths` from `DEATHS{Y}`; `death_rate_per_1k` from `RDEATH{Y}`; `district_code`/`tract_geoid` are documented constants (NULL). `detail_level` is dropped before export as expected.
- **P5 — Ledger anchors**: Manifest `total_gold` 800 == actual 800; `years_processed` 5 == distinct gold years 5; per-year counts `2021–2025: 160 each` match manifest `by_year`.

## Shadow Recomputation

- **R1 — Row ledger**: Raw CSV Georgia rows (`STATE == '13'`) = 160 (1 state + 159 counties). Unpivoting `DEATHS2021`–`DEATHS2025` yields 800 rows; per-year counts are 160 each, matching manifest `by_year` and gold.
- **R3 — Metric totals**: County `num_deaths` sums equal the state row exactly for every year: 2021=109,407; 2022=110,519; 2023=98,375; 2024=97,476; 2025=97,815. Published rate `RDEATH{Y}` reproduces from `DEATHS{Y} * 1000 / mean(POPESTIMATE{Y-1}, POPESTIMATE{Y})` with max deviation ~5.47e-9 per year, well under the 1e-6 tolerance.
- **R4 — Extremes reachability**: Bronze min/max for `DEATHS{Y}` and `RDEATH{Y}` match the manifest `metric_stats` and gold exactly (e.g., 2021 deaths min=25, max=109,407; rate min=3.570848888, max=22.95552367).
- **R5 — Aggregate reconciliation**: County counts sum exactly to the state row; implied average population from `num_deaths * 1000 / death_rate_per_1k` partitions to the state row within 0.004 people each year.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | One row per estimate year × geography (state + county). | P1, R1 | CONFIRMED | Grain unique; 800 rows = 5 years × 160 Georgia geographies. |
| C2 | docstring | Gold carries death count `DEATHS{Y}` and crude rate `RDEATH{Y}` (key metric). | P4, R3 | CONFIRMED | `num_deaths` and `death_rate_per_1k` trace to `DEATHS*`/`RDEATH*`; contract marks `death_rate_per_1k` as `key_metric`. |
| C3 | docstring | Shared bronze: reads `co-est2025-alldata.csv` from `census/pep/net_international_migration`. | P4, file check | CONFIRMED | Manifest `files_processed[0].file` is `co-est2025-alldata.csv`; gold values match that file. |
| C4 | docstring | Measure family is deaths only; births/migration/population stay out. | P4, column check | CONFIRMED | Gold columns contain only death metrics; no births/migration/population columns exported. |
| C5 | docstring | Reads exactly one pinned vintage file, never a `co-est*` glob. | code audit (Phase 5) | CONFIRMED | `path = BRONZE_DIR / CSV_FILE` (line 649); no globbing. |
| C6 | docstring | `year` = estimate year July 1 Y−1 to June 30 Y; 2020 partial dropped; 2021–2025 served. | R1, P5 | CONFIRMED | 5 distinct years 2021–2025; 800 rows; no 2020 data in gold. |
| C7 | docstring | Detail levels state (`SUMLEV` 040, `COUNTY` 000) and county (`SUMLEV` 050) only; `district_code`/`tract_geoid` NULL. | P3, P5, code audit | CONFIRMED | 1 state + 159 county rows per year; `district_code` and `tract_geoid` null counts = 800 each. |
| C8 | docstring | All-Utf8 read (`infer_schema_length=0`); `utf8-lossy` for Latin-1 byte. | code audit | CONFIRMED | `read_bronze_file(..., infer_schema_length=0, encoding="utf8-lossy")` at line 454. |
| C9 | docstring | Metric casts use `strict=True`; non-numeric cells hard-fail. | code audit | CONFIRMED | `cast(pl.Int64, strict=True)` and `cast(pl.Float64, strict=True)` at lines 537, 539. |
| C10 | docstring | No categorical columns; no `record_categorical` calls. | P2, manifest | CONFIRMED | `categorical_mappings` is empty; no categorical enums in contract. |
| C11 | docstring / contract | `num_deaths` tagged `metric_component: numerator` alone; no denominator served. | contract, P4 | CONFIRMED | Contract shows `metric_component: numerator` on `num_deaths`; no denominator column in gold. |
| C12 | docstring / manifest | Published rate checked against `DEATHS * 1000 / mean(POPESTIMATE)`; max deviation ~5e-9; hard-fails above 1e-6. | R3 | CONFIRMED | Per-year max deviations 5.27e-9–5.49e-9; tolerance 1e-6; `nonpositive_population` 0. |
| C13 | docstring | Dedup tie-break is no-op; one row per natural key by vintage pin. | P1 | CONFIRMED | Grain uniqueness holds with no duplicates. |
| C14 | docstring / contract | No §4b mask; deaths non-negative; negative values would fail contract `>= 0` checks. | validation, R4 | CONFIRMED | Validation passed; min deaths 21; min rate 3.57; no negatives. |
| C15 | manifest | `files_processed`: `co-est2025-alldata.csv`, year 2025, era `vintage_2025`, 3,195 bronze rows, 99 bronze columns. | file check | CONFIRMED | Manifest matches; CSV has 3,195 rows and 99 columns per bronze structure doc. |
| C16 | manifest | `row_counts`: total_bronze 800, total_gold 800, total_filtered 0, years_processed 5. | P5 | CONFIRMED | Manifest matches actual gold rows and year count. |
| C17 | manifest | `by_year` for 2021–2025: bronze 160, gold 160, filtered 0, expansion_factor 1.0 each. | R1, P5 | CONFIRMED | Per-year counts match exactly. |
| C18 | manifest | `metric_stats.death_rate_per_1k` min/max/mean per year as recorded. | R4 | CONFIRMED | Bronze-derived min/max/mean match manifest to shown precision. |
| C19 | manifest | `metric_stats.num_deaths` min/max/mean per year as recorded. | R4 | CONFIRMED | Bronze-derived min/max/mean match manifest exactly. |
| C20 | manifest | `notes.georgia_filter`: state_fips 13, national_rows 3195, georgia_rows 160, dropped 3035. | R1 | CONFIRMED | Raw CSV has 3,195 rows; Georgia rows = 160; 3,035 dropped. |
| C21 | manifest | `notes.dropped_partial_period_columns`: year 2020, column `DEATHS2020` dropped. | P5 | CONFIRMED | No 2020 in gold; manifest note matches. |
| C22 | manifest | `notes.rate_reproduces...`: tolerance 1e-6, per-year max deviation ~5e-9, nonpositive_population 0. | R3 | CONFIRMED | Max deviations 5.27e-9–5.49e-9; no nonpositive populations. |
| C23 | manifest | `notes.county_sum_vs_state_row`: county sums equal state row, 159 counties each year. | R3 | CONFIRMED | All five years match exactly. |
| C24 | contract | Serves Georgia + 159 counties, estimate years 2021–2025, Vintage 2025. | P5, R1 | CONFIRMED | 160 rows/year × 5 years; contract `year_range` 2021–2025; source names Vintage 2025. |
| C25 | contract | `county_fips` populated only on county rows, NULL on state row; `district_code`/`tract_geoid` always NULL. | P3, P5 | CONFIRMED | 5 NULL `county_fips` per year (state rows); 800 NULLs each for district/tract. |
| C26 | contract / validation | All contract quality SQL checks pass (partition, shape, implied population, zero iff zero, metrics never null, geography NULLs). | `_validation.json` | CONFIRMED | Validation `passed: true`; 22 pass / 0 fail / 0 warning; contract quality SQL all pass. |

## Code Findings

No refuted claims. Silent-failure constructs audited in `src/etl/census/pep/deaths/transform.py`:

- **`read_bronze_file(..., infer_schema_length=0, encoding="utf8-lossy")`** (line 454): Utf8 read preserves zero-padded FIPS; lossy encoding is safe because the only Latin-1 byte is in New Mexico (`Doña Ana County`), outside Georgia. Verified safe.
- **`cast(..., strict=True)`** on `num_deaths` and `death_rate_per_1k` (lines 537, 539): Hard-fails on any non-numeric cell. The bronze structure doc confirms the source has no suppression markers or non-numeric values, so this is the correct strict behavior. Verified safe.
- **`pl.when(is_county).then(...).otherwise(null_str)`** for `county_fips` and `detail_level` (lines 504–514): Explicitly NULLs the state row; the state row is identified by `SUMLEV == '040'` / `COUNTY == '000'`, and the unknown-SUMLEV guard (line 493–497) hard-fails on any unexpected summary level. Verified safe.
- **`deduplicate_by_levels(combined, DEDUP_KEYS, sort_col="num_deaths")`** (line 682): Tie-break is a documented no-op; grain uniqueness already holds, so this cannot silently drop or alter rows. Verified safe.
- **`null_aggregate_geography(...)`** (line 683): Applies the census domain's standard geography-nulling rules; state rows already have NULL `county_fips`, and `district_code`/`tract_geoid` are NULL everywhere. Verified safe.
- **No `fill_null` / `coalesce` / `replace_strict(..., default=...)`** on metric or key columns. No inner joins that could silently drop rows. No conditional fallback columns that could fabricate values.

The only `with_columns` fallbacks are explicit `pl.lit(None, dtype=pl.Utf8)` for the always-NULL geography columns, which matches the contract and is correct.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- `schema_hash`: `4eff596e705a4ec0cdaf4d162faa5e2874814c9374b25adf6f8fd9ea0a9acc3a`.
- Validation summary: 22 pass / 0 fail / 0 warning; `passed: true`.
- Precondition check: transform mtime ≤ manifest `generated_at`, validation timestamp ≥ manifest `generated_at`, no unacknowledged `read_loss`.
- Probe coverage: This topic has no categorical columns, so P2 and the categorical parts of R2/R5 are N/A; the register reflects this.

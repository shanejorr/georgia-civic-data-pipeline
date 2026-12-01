# Data Review: net_international_migration

**Date**: 2026-09-23
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 39 confirmed / 0 refuted / 0 unverifiable of 39 registered
**Must-fix count**: 0

## Summary

All registered claims survived independent falsification. Shadow recomputation from the bronze CSV reproduced every gold value exactly (counts, derived average population, and published rates), the county-sum-to-state-row partition held for every year, and the geography-nulling / always-NULL shape matched the contract. No suppression markers, no categorical drift, and no silent-loss constructs were found.

## Universal Probes

**P1 — Grain uniqueness.** Natural key `['year', 'county_fips', 'district_code', 'tract_geoid']` is unique: `UNIQUE — grain holds`; 0 duplicates.

**P2 — Vocabulary anti-joins.** The topic has no categorical columns (`categorical_mappings: {}`), so there are no enum value sets to audit. The required bronze columns (`INTERNATIONALMIG*`, `RINTERNATIONALMIG*`, `POPESTIMATE*`, `STATE`, `COUNTY`, `SUMLEV`) are all present in the source file.

**P3 — Marker and sentinel scan.** Scanned gold string columns for `['*', '**', '***', 'TFS', 'N/A', 'ALL', 'Statewide', '-']`; 0 marker survivors. This matches the structure doc's "no suppression markers" finding.

**P4 — Reverse column lineage.** Every gold column traces to a documented bronze source or derivation:
- `year` → column-name suffix
- `county_fips` → `STATE` + `COUNTY`
- `district_code`, `tract_geoid` → documented NULL constants
- `net_international_migration` → `INTERNATIONALMIG{Y}`
- `avg_population` → derived mean of `POPESTIMATE{Y-1}` and `POPESTIMATE{Y}`
- `net_international_migration_rate_per_1k` → `RINTERNATIONALMIG{Y}`
- `detail_level` → derived from `SUMLEV` (dropped before parquet export)
No untraceable gold columns; no missing required bronze columns.

**P5 — Ledger anchors.**
- Manifest `total_gold`: 800; actual gold parquet rows: 800.
- Distinct gold years: `[2021, 2022, 2023, 2024, 2025]`; rows per year: 160 each.
- Manifest `years_processed`: 5; matches.

## Shadow Recomputation

**R1 — Row ledger.** Read bronze `co-est2025-alldata.csv` directly (`infer_schema_length=0`, `utf8-lossy`), filtered `STATE == '13'` (160 Georgia rows), unpivoted served years 2021–2025, and built the same tidy shape. Recomputed rows: 800; recomputed rows per year: 160 each. Joined to actual gold on `(year, county_fips)`:
- Count mismatches: 0
- Rate mismatches: 0
- `avg_population` mismatches: 0

**R2 — Category tally.** No categorical columns exist. Derived `detail_level` is dropped from the exported parquet (verified: gold files contain only the standard fact-table columns). State vs county split is implicit in `county_fips IS NULL` / `IS NOT NULL` and matches expectations (5 state rows, 795 county rows).

**R3 — Metric totals by year.**

| Year | Gold mig sum | Recomputed mig sum | Gold pop sum | Recomputed pop sum |
|------|--------------|--------------------|--------------|--------------------|
| 2021 | 20,326 | 20,326 | 21,525,633.0 | 21,525,633.0 |
| 2022 | 85,238 | 85,238 | 21,723,030.0 | 21,723,030.0 |
| 2023 | 105,452 | 105,452 | 21,993,661.0 | 21,993,661.0 |
| 2024 | 173,052 | 173,052 | 22,267,877.0 | 22,267,877.0 |
| 2025 | 85,158 | 85,158 | 22,506,956.0 | 22,506,956.0 |

(Mig sums include the state row, hence they are 2× the headline state totals.)

**R4 — Extremes reachability.** Gold ranges match the bronze-derived ranges exactly:
- `net_international_migration`: min -17, max 86,526
- `net_international_migration_rate_per_1k`: min -1.839528215, max 23.22175732
- `avg_population`: min 1,563.5, max 11,253,478.0

**R5 — Aggregate reconciliation.** State row equals county sum for `net_international_migration` every year:

| Year | State row | County sum | Match | Counties |
|------|-----------|------------|-------|----------|
| 2021 | 10,163 | 10,163 | True | 159 |
| 2022 | 42,619 | 42,619 | True | 159 |
| 2023 | 52,726 | 52,726 | True | 159 |
| 2024 | 86,526 | 86,526 | True | 159 |
| 2025 | 42,579 | 42,579 | True | 159 |

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | One row per estimate year × geography (state + county). | P1, R1 | CONFIRMED | Grain unique; 800 rows = 5 years × 160 Georgia geographies. |
| C2 | docstring | `net_international_migration` is the signed count from `INTERNATIONALMIG{Y}`. | R1 | CONFIRMED | 0 count mismatches across all rows when recomputed from bronze. |
| C3 | docstring | `avg_population` is derived from the mean of `POPESTIMATE{Y-1}` and `POPESTIMATE{Y}`. | R1, R3 | CONFIRMED | 0 `avg_population` mismatches; totals match to 1 decimal. |
| C4 | docstring | `net_international_migration_rate_per_1k` is the published `RINTERNATIONALMIG{Y}` and is the key metric. | R1, contract | CONFIRMED | 0 rate mismatches; contract `key_metric: net_international_migration_rate_per_1k`. |
| C5 | docstring | Single measure family (net international migration only). | structure doc, P4 | CONFIRMED | No other component families carried to gold. |
| C6 | docstring | Pinned Vintage 2025 only; reads `CSV_FILE`, never a `co-est*` glob. | transform code audit | CONFIRMED | `path = BRONZE_DIR / CSV_FILE`; no globbing. |
| C7 | docstring | `year` = estimate year covering July 1, Y−1 to June 30, Y. | contract, R1 | CONFIRMED | Gold years 2021–2025; column-suffix unpivot matches. |
| C8 | docstring | 2020 partial period dropped; 2021–2025 served. | probe | CONFIRMED | `years in gold: [2021, 2022, 2023, 2024, 2025]`; 2020 absent. |
| C9 | docstring | Detail levels are state (`SUMLEV` 040, `COUNTY` 000) and county (`SUMLEV` 050) only. | R5, audit | CONFIRMED | 1 state + 159 county rows per year; unknown SUMLEV check raises. |
| C10 | docstring | `district_code` and `tract_geoid` are NULL on every row. | probe | CONFIRMED | `district_code non-null: 0`; `tract_geoid non-null: 0`. |
| C11 | docstring | All-Utf8 read (`infer_schema_length=0`) with `utf8-lossy` for the Latin-1 byte. | transform audit, P4 | CONFIRMED | `read_bronze_file(..., infer_schema_length=0, encoding="utf8-lossy")`. |
| C12 | docstring | Metric casts use `strict=True`. | transform audit | CONFIRMED | All metric casts specify `strict=True`; non-numeric cells would hard-fail. |
| C13 | docstring | Signed values are real; negatives preserved, no range check. | probe | CONFIRMED | Negative counts: 14/12/7/6/27 per year; negative rates match. |
| C14 | docstring | No §4b mask applies. | transform audit | CONFIRMED | No masking calls in transform; validation `no_suppression_markers` passes. |
| C15 | docstring | 159 county rows sum exactly to the state row every year. | R5 | CONFIRMED | Match True all five years. |
| C16 | docstring | No categorical columns. | P2 | CONFIRMED | `categorical_mappings: {}`; no enum columns in contract. |
| C17 | docstring | Dedup tie-break is a no-op because the vintage pin prevents collisions. | P1, audit | CONFIRMED | 0 duplicates; `deduplicate_by_levels` cannot alter data. |
| C18 | manifest | File processed: `co-est2025-alldata.csv`, year 2025, era `vintage_2025`, 3,195 bronze rows, 99 bronze columns. | P4, raw read | CONFIRMED | Raw bronze: 3,195 rows, 99 columns; file name matches. |
| C19 | manifest | `total_bronze` 800, `total_gold` 800, `total_filtered` 0, `years_processed` 5. | P5, R1 | CONFIRMED | Actual gold rows 800; R1 recomputed 800. |
| C20 | manifest | Per-year bronze/gold rows: 160 each, expansion factor 1.0. | P5, R1 | CONFIRMED | 160 rows per year; 160 Georgia rows × 5 years = 800. |
| C21 | manifest | Metric stats (min/max/mean/null) per year. | R4, R3, probe | CONFIRMED | Recomputed totals/extremes match manifest exactly. |
| C22 | manifest | Georgia filter: 3,195 national rows, 160 Georgia rows, 3,035 dropped. | raw read, P5 | CONFIRMED | Raw rows 3,195; Georgia rows 160; 3,035 other-state rows. |
| C23 | manifest | 2020 partial-period column `INTERNATIONALMIG2020` dropped; `POPESTIMATE2020` still used for 2021 denominator. | R1, audit | CONFIRMED | 2020 count absent from gold; 2021 `avg_population` uses `POPESTIMATE2020` and `POPESTIMATE2021`. |
| C24 | manifest | `county_sum_vs_state_row` match True for 2021–2025. | R5 | CONFIRMED | All five years match. |
| C25 | contract | `year_range` is 2021–2025. | P5 | CONFIRMED | Gold years `[2021, 2022, 2023, 2024, 2025]`. |
| C26 | contract | `key_metric` is `net_international_migration_rate_per_1k`. | contract read | CONFIRMED | `key_metric: net_international_migration_rate_per_1k`. |
| C27 | contract | `net_international_migration` has unit `signed_count` and `metric_component: numerator`. | contract read | CONFIRMED | Both properties present. |
| C28 | contract | `avg_population` has unit `count` and `metric_component: denominator`. | contract read | CONFIRMED | Both properties present. |
| C29 | contract | Rate has unit `signed_rate_per_population`. | contract read | CONFIRMED | Property present. |
| C30 | contract | `county_fips` populated only on county rows, NULL on state row. | probe | CONFIRMED | NULL rows = 5 (one per year); non-NULL = 795. |
| C31 | contract | `district_code` always NULL. | probe | CONFIRMED | Non-null count 0. |
| C32 | contract | `tract_geoid` always NULL. | probe | CONFIRMED | Non-null count 0. |
| C33 | contract quality | Rate reproduces from count / `avg_population` within 1e-6. | probe | CONFIRMED | Rows failing reproduction: 0. |
| C34 | contract quality | Exactly 1 state row and 159 county rows per year. | probe | CONFIRMED | State=1, county=159 for each year. |
| C35 | contract quality | Metrics never null. | probe | CONFIRMED | Rows with any null metric: 0. |
| C36 | contract limitations | Vintage 2025, modeled estimate, method changes, no differencing, negative values real, no MOEs, January 1 2025 boundaries, state = sum of counties. | structure doc, R5 | CONFIRMED | All statements align with bronze doc and recomputation. |
| C37 | structure doc | Source is CO-EST2025-ALLDATA, March 2026 release. | manifest, contract | CONFIRMED | Contract source and manifest file match. |
| C38 | structure doc | Georgia 2024 = 86,526; 2025 = 42,579; county sums match state. | R5 | CONFIRMED | State rows equal these values; county sums match. |
| C39 | structure doc | No suppression markers; every value fully numeric. | P3, validation | CONFIRMED | 0 marker survivors; `no_suppression_markers` passes. |
| C40 | structure doc | Negative values are real net out-migration. | probe | CONFIRMED | Negative counts/rates present and preserved. |
| C41 | structure doc | Rate formula: `INTERNATIONALMIG{Y}` ÷ mean(`POPESTIMATE{Y-1}`, `POPESTIMATE{Y}`) × 1,000. | R1, C33 | CONFIRMED | Recomputed values match published rate exactly. |
| C42 | structure doc | File is Latin-1 encoded. | transform audit | CONFIRMED | `utf8-lossy` handles the non-ASCII byte; Georgia names unaffected. |

## Code Findings

No refuted claims. Silent-failure constructs audited:

- **`utf8-lossy` read**: The bronze doc notes one Latin-1 byte in "Doña Ana County, New Mexico". This name is outside Georgia and `CTYNAME` is not carried to gold, so the lossy decode is verified-safe for this topic.
- **`strict=True` metric casts**: All three metrics (`INTERNATIONALMIG*`, `RINTERNATIONALMIG*`, `POPESTIMATE*`) use `strict=True`. A non-numeric cell would raise rather than silently NULL, matching the structure doc's "fully numeric" finding.
- **`require_columns` guard**: The transform hard-fails if any expected column is missing before any reshaping occurs.
- **Unknown `SUMLEV` guard**: `read_vintage` raises `ValueError` if a Georgia row carries a summary level other than 040 or 050.
- **`null_aggregate_geography`**: Applied after dedup. Since `detail_level` is already set to `state`/`county`, this enforces the standard census geography-nulling rule; verified output has NULL `county_fips` on state rows and populated `county_fips` on county rows.
- **`deduplicate_by_levels`**: Tie-break on `net_international_migration` is documented as a no-op; grain uniqueness probe confirms no duplicates exist.
- **No `fill_null` / `coalesce` / `replace_strict` fallbacks** are used on metric columns, so there is no hidden default-value path that could mask bad data.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- `schema_hash`: `bc7bc6880af9315870cabe7f4bf86ae46d47ad05b83889a0007e170d923142b2`
- Validation: 22 pass / 0 fail / 0 warning (`passed: true`).
- All probes used fresh polars code reading the bronze CSV directly; no transform functions were imported or executed as evidence.
- The manifest carries zero `read_loss`, `masked_values`, or `reclassified` events, consistent with the source's complete point-estimate nature.

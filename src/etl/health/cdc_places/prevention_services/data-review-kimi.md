# Data Review: prevention_services

**Date**: 2026-10-28
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 20 confirmed / 0 refuted / 0 unverifiable of 20 registered
**Must-fix count**: 0

## Summary

The prevention_services transform faithfully carries CDC PLACES' 2025-release Prevention category rows into gold. Every shadow recomputation from bronze matched the manifest and gold parquet: row counts per year, the seven-measure vocabulary, crude and age-adjusted metric totals, extremes, and the county/tract geography split. No suppression markers survived, grain uniqueness held, and all gold columns trace to bronze source columns.

## Universal Probes

**P1 — Grain uniqueness.** Natural key `(year, county_fips, tract_geoid, measure)` has **0 duplicates** in gold parquet.

**P2 — Vocabulary anti-joins.** Gold distinct measures are exactly the seven contract enum values; bronze PREVENT `measureid`s are exactly the seven keys in the manifest mapping; `unmapped_count = 0`.

**P3 — Marker and sentinel scan.** No sentinel values (`*`, `**`, `TFS`, `N/A`, `ALL`, `Statewide`) survived in any gold string column.

**P4 — Reverse column lineage.** All ten gold columns trace to bronze columns or path/year metadata; no untraceable gold column. The bronze context columns (`totalpopulation`, `totalpop18plus`, `geolocation`, names/labels) are absent from gold as claimed.

**P5 — Ledger anchors.** Manifest `total_gold = 20,601` matches actual parquet rows; distinct gold years are `{2022, 2023}`; per-year filtered counts independently reconcile to bronze.

## Shadow Recomputation

All recomputations used lazy `pl.scan_csv` on the shared bronze files, projected only the needed columns, and pushed the `stateabbr='GA'` and `categoryid='PREVENT'` filters down.

**R1 — Row ledger.** Expected gold rows per year = tract `CrdPrv` PREVENT rows + county `CrdPrv` PREVENT rows (each county crude row pairs with one age-adjusted row, producing one gold row).

| year | expected | actual gold | match |
|------|----------|-------------|-------|
| 2022 | 8,352 + 477 = **8,829** | 8,829 | yes |
| 2023 | 11,136 + 636 = **11,772** | 11,772 | yes |

Total bronze rows = 124,079; total PREVENT rows = 21,714; total non-PREVENT rows = 102,365; PREVENT age-adjusted rows = 1,113. Therefore `gold + filtered = 20,601 + 102,365 + 1,113 = 124,079 = bronze`.

**R2 — Category tally.** Bronze PREVENT `measureid`s are exactly `ACCESS2, BPMED, CHECKUP, CHOLSCREEN, COLON_SCREEN, DENTAL, MAMMOUSE`; all map to the contract's `measure` enum; no unmapped values.

**R3 — Metric totals.** For crude prevalence, summing bronze `data_value` per `(year, measureid, level)` equals `100 × SUM(gold.pct_adults)` for the matching `(year, measure, detail_level)` in all 14 groups (7 measures × 2 levels). For age-adjusted prevalence, summing bronze age-adjusted `data_value` per `(year, measureid)` equals `100 × SUM(gold.pct_adults_age_adjusted)` for all 7 county measure groups.

**R4 — Extremes reachability.**

| metric | bronze min | bronze max | gold min | gold max |
|--------|------------|------------|----------|----------|
| crude data_value | 3.6 | 96.0 | 0.036 | 0.960 |
| age-adjusted data_value | 8.1 | 88.2 | 0.081 | 0.882 |
| crude CI lower | 3.1 | — | 0.031 | — |
| crude CI upper | — | 96.6 | — | 0.966 |
| age-adjusted CI lower | 6.4 | — | 0.064 | — |
| age-adjusted CI upper | — | 90.0 | — | 0.900 |

All gold extremes are exactly the bronze extremes divided by 100; no value was silently dropped or fabricated.

**R5 — Aggregate reconciliation.** Not applicable as a sum — the county age-adjusted statistic is pivoted into the same row, not aggregated. The pivot was verified by R3's age-adjusted totals and by the fact that every county has exactly one row per measure while every tract has no age-adjusted values.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring / manifest | PREVENT category contains exactly 7 measures with the stated gold names and BRFSS years. | R2 + year/measure cross-tab | CONFIRMED | Bronze PREVENT measureids = `{ACCESS2, BPMED, CHECKUP, CHOLSCREEN, COLON_SCREEN, DENTAL, MAMMOUSE}`; gold measures = the 7 contract enum values; each appears in its pinned year only. |
| C2 | docstring | ACCESS2 maps to `lack_of_health_insurance` and is the measure where higher is worse. | Definition + mapping check | CONFIRMED | Mapping shows `ACCESS2 → lack_of_health_insurance`; CDC definition is "adults aged 18-64 with no current health insurance coverage", so a higher share means more uninsured. |
| C3 | docstring / contract | Year is BRFSS survey year: 2023 for ACCESS2/BPMED/CHECKUP/CHOLSCREEN; 2022 for COLON_SCREEN/DENTAL/MAMMOUSE. | Gold year/measure counts | CONFIRMED | 2022 measures: colorectal_cancer_screening, dental_visit, mammography (2,943 rows each); 2023 measures: the other four (2,943 rows each). |
| C4 | docstring / contract | County rows keep `tract_geoid` NULL; tract rows keep `county_fips` NULL. | Geography nulling query | CONFIRMED | 1,113 county rows have `county_fips` set and `tract_geoid` NULL; 19,488 tract rows have `tract_geoid` set and `county_fips` NULL; 0 rows with both NULL or both set. |
| C5 | docstring / contract | No state row; exactly one geography key per row. | Geography nulling query | CONFIRMED | 0 rows with both keys NULL; 0 rows with both keys set. |
| C6 | docstring / contract | `pct_adults` is crude prevalence, a proportion equal to CDC percent / 100, and is the key metric. | Metric totals + extremes | CONFIRMED | Bronze crude sums equal `100 × gold` sums; gold values are in [0.036, 0.960], matching bronze [3.6, 96.0] / 100; contract marks `pct_adults` as `key_metric`. |
| C7 | docstring / contract | `pct_adults_age_adjusted` and its CI are present on every county row and NULL on every tract row. | Null-presence query | CONFIRMED | 0 tract rows with any age-adjusted column non-null; 0 county rows with any age-adjusted column null. |
| C8 | contract | Crude and age-adjusted estimates lie inside their 95% confidence intervals. | CI ordering query | CONFIRMED | 0 crude CI violations; 0 age-adjusted CI violations. |
| C9 | contract | No suppression; crude prevalence and both CI bounds are present on every row. | Marker scan + null counts | CONFIRMED | 0 marker survivors; `pct_adults`, `pct_adults_ci_lower`, `pct_adults_ci_upper` have 0 nulls across all 20,601 rows. |
| C10 | contract | `measure` enum has exactly the 7 canonical values and is non-additive. | Vocabulary anti-join + contract check | CONFIRMED | Gold measures exactly match the 7 contract enum values; `non_additive` declaration present. |
| C11 | manifest | Total bronze = 124,079; total gold = 20,601; total filtered = 103,478; years processed = 2. | Bronze/gold row counts | CONFIRMED | Bronze rows = 124,079; gold rows = 20,601; filtered reasons sum to 103,478; 124,079 − 103,478 = 20,601. |
| C12 | manifest | Filtered reasons: 102,365 `other_places_category`; 1,113 `age_adjusted_row_pivoted_into_crude_row`. | Independent bronze counts | CONFIRMED | Non-PREVENT rows = 102,365; PREVENT age-adjusted rows = 1,113. |
| C13 | manifest / contract | 159 counties × 7 measures = 1,113 county rows; 2,784 tracts × 7 measures = 19,488 tract rows. | Coverage counts | CONFIRMED | Distinct county FIPS = 159; distinct tract GEOIDs = 2,784; each measure has 159 county rows and 2,784 tract rows. |
| C14 | manifest | No unmapped `measureid` values. | Category tally | CONFIRMED | `unmapped_count = 0`; bronze PREVENT measureids are a subset of the mapping keys. |
| C15 | contract | 12 special-use/water tracts have no estimates and no rows. | Missing-tract membership query | CONFIRMED | 0 gold rows for the 12 listed tract GEOIDs. |
| C16 | contract | `year_range` is 2022–2023; each measure has exactly one year. | Year/measure cross-tab | CONFIRMED | Distinct years = {2022, 2023}; each of the 7 measures appears in exactly one of those years. |
| C17 | docstring | No §4b masks; every estimate and bound is in [0, 100] percent. | Validation + range check | CONFIRMED | Validation `percentage_scale` passed; gold proportions are within [0, 1]; no off-scale bronze values (the transform stops on them). |
| C18 | docstring | `totalpopulation`, `totalpop18plus`, `geolocation`, names and labels are not carried into gold. | Reverse lineage | CONFIRMED | Gold columns are only `year`, geography keys, `measure`, and the prevalence/CI metrics; none of the bronze context/label columns appear. |
| C19 | contract | Source is CDC PLACES 2025 release, modeled from BRFSS 2022/2023. | Bronze provenance + measure years | CONFIRMED | Bronze filenames contain `2025_release`; provenance points to data.cdc.gov; BRFSS years in data match the contract text. |
| C20 | contract | `zero_is_real=True`, `suppressed_to_null=False`; NULL only means age-adjusted is county-only. | Null-presence query | CONFIRMED | Only age-adjusted columns have nulls (19,488 tract rows); no other null metrics; no zeros that would require suppression interpretation. |

## Code Findings

The implementation was audited for silent-failure constructs after the independent recomputation was complete.

- **`_cast_values` in `_places.py` uses `.cast(pl.Float64, strict=False)`** but immediately filters for NULL or off-scale values and raises `_fail`. If a non-numeric marker existed in bronze it would stop the run rather than silently become NULL. Bronze value columns for PREVENT rows are fully numeric and in [0, 100], so this path is verified safe.
- **`to_gold` uses `replace_strict(mapping)` to recode `measureid` → `measure`.** No `default=` is supplied, so an unknown `measureid` raises. The bronze PREVENT set matches the mapping exactly.
- **County crude/age-adjusted pivot is a left join with an unpaired-row guard.** `unpaired` counts any county crude row lacking an age-adjusted twin (or vice versa) and fails. The guard passed.
- **`null_aggregate_geography` correctly nulls the non-matching geography key.** Verified by 0 rows with both `county_fips` and `tract_geoid` set, and 0 rows with both NULL.
- **`_check_geography` stops on duplicate `(locationid, measureid, datavaluetypeid, year)` keys.** Independent bronze scan found 0 duplicates in PREVENT rows.
- **The shared `read_release` reads both bronze files eagerly.** The source is ~35 MB total; the review itself used lazy scans with column projection and filter pushdown as requested. There is no data-accuracy impact.
- **`files_processed[].year` is recorded as `max(year)` in each file (2023 for both tract and county files).** This is metadata bookkeeping; the actual row-level `year` values are preserved from the `year` column.

## Notes

- Validation passed: 22 checks pass, 0 fail, 0 warn (`grain_uniqueness`, `contract_quality_sql`, `foreign_keys`, `geography_nulling`, `percentage_scale`, `no_suppression_markers`, etc.).
- `schema_hash`: `68d33ef8f31870670bba9480844b526360be19a0fc92a88bf02d01eddc3af537` (unchanged from the emitted contract).
- The shadow recomputation used lazy Polars scans with projected columns and pushed-down `stateabbr='GA'` / `categoryid='PREVENT'` filters, so the 31 MB tract CSV was never fully materialized with all columns.

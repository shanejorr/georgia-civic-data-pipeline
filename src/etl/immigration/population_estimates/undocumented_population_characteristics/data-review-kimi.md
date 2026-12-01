# Data Review: undocumented_population_characteristics

**Date**: 2026-09-25
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 24 confirmed / 0 refuted / 0 unverifiable of 24 registered
**Must-fix count**: 0

## Summary

The CMS 2024 undocumented-population characteristics topic passed an adversarial claims-first audit. Independent recomputation from the shared bronze files (`data/bronze/immigration/population_estimates/undocumented_population_estimates/`) reproduced the 55 gold rows, every breakdown total, and every country/region relationship. The transform's hard assertions (codebook labels, equal universe totals, expected-cell pinning, and country-region bounds on all 52 bronze rows) leave no silent-failure path that bronze input could exploit in the 2024 release.

## Universal Probes

- **P1 — Grain uniqueness**: `grain: ['year', 'county_fips', 'demographic', 'estimator', 'region_of_birth', 'country_of_birth', 'years_in_us', 'age_bracket']` → `UNIQUE — grain holds`
- **P2 — Vocabulary anti-joins**:
  - Gold categoricals are all within contract enums.
  - Manifest `bronze_values_seen` are all within `map_used` keys (all `unmapped_count == 0`).
  - Contract `enum` values `'all'` are intentionally not in `gold_values_produced` because they are constructed by the transform, not mapped from bronze.
- **P3 — Marker and sentinel scan**: No marker survivors in any string column; `estimated_population` has 0 nulls.
- **P4 — Reverse column lineage**: All 9 gold columns trace to filename metadata (`year`), the documented constant `cms` (`estimator`), the explicit NULLing of `county_fips`, or a bronze CSV column named in `files_processed[1].bronze_columns`. Every bronze column classified `fact_key` / `fact_metric` / `fact_categorical` in the structure doc is either represented in gold or documented as not read.
- **P5 — Ledger anchors**: Actual gold rows = 55, manifest `total_gold` = 55; distinct gold years = `[2024]`, manifest `years_processed` = 1.

## Shadow Recomputation

- **R1 — Row ledger**: Bronze CSV has 52 rows (51 states + `NATIONWIDE`). Filtering to Georgia (`statefips = 13`) leaves 1 row, which the structure doc says unpivots into 1 total + 2 sex + 8 age + 8 region + 31 country + 5 years-in-U.S. = 55 rows. Gold has 55 rows. **MATCH**.
- **R2 — Category tally**: Bronze labels from `cms_undoc_2024.json` for each used code match the manifest maps exactly (`age map matches manifest: True`, `yrs map matches manifest: True`, `sex map matches manifest: True`, `cont map matches manifest: True`, `ctry map matches manifest: True`). No bronze value is unmapped. **MATCH**.
- **R3 — Metric totals**: Independent sums from the Georgia bronze row equal gold sums per breakdown:
  - sex: bronze 502,000 = gold 502,000
  - age: bronze 501,000 = gold 501,000
  - years_in_us: bronze 502,000 = gold 502,000
  - region: bronze 502,000 = gold 502,000
  - country: bronze 472,000 = gold 472,000
  **MATCH**.
- **R4 — Extremes reachability**: Bronze global min/max for used count columns are 1,000 and 502,000; gold min = 1,000, gold max = 502,000. No withheld cells exist on Georgia's row. **MATCH**.
- **R5 — Aggregate reconciliation**: Countries summed by CMS region from bronze match gold region values and country sums:
  - Africa: region 28,000, countries 12,000
  - Asia: region 78,000, countries 75,000
  - Caribbean: region 24,000, countries 22,000
  - Central America: region 107,000, countries 105,000
  - Europe: region 8,000, countries 4,000
  - North America: region 169,000, countries 169,000
  - Oceania: region 1,000, countries 0
  - South America: region 87,000, countries 85,000
  **MATCH**.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Gold rows are state-only; `county_fips` is always NULL. | P4 + direct query | CONFIRMED | `county_fips` null count = 55 / 55 rows; non-null = 0. |
| C2 | docstring | `year` = 2024 from the filename. | P5 + direct query | CONFIRMED | Distinct gold years = `[2024]`; manifest `by_year` has only 2024. |
| C3 | docstring | `estimator` = `cms` with no `all` value. | P2a + direct query | CONFIRMED | Gold estimators = `['cms']`; contract enum has only `cms`. |
| C4 | docstring | Five margins (sex, age, region, country, years_in-U.S.) are never crossed; rows carry `all` in the other four columns. | Quality SQL + direct query | CONFIRMED | Crossed-breakdown count = 0; contract quality check `breakdowns_never_crossed` passes. |
| C5 | docstring | Total row count is 1 + 2 + 8 + 8 + 31 + 5 = 55. | R1 + direct query | CONFIRMED | All-breakdowns row = 1; `demographic` non-all = 2; `age_bracket` = 8; `region_of_birth` = 8; `country_of_birth` = 31; `years_in_us` = 5. |
| C6 | docstring | The `all` row value 502,000 is the same CMS headline cell (`yrsusa_tot`) served by the sibling topic. | Bronze query + gold query | CONFIRMED | Bronze `yrsusa_tot` for Georgia = 502,000; gold total row = 502,000. |
| C7 | docstring | Four universe totals (`yrsusa_tot`, `age_tot`, `sex_tot`, `bpl_tot`) are equal and become the single `all` row. | Bronze query + gold query | CONFIRMED | All four totals = 502,000; gold has one total row. |
| C8 | docstring | `entry_tot` is a different universe and is not read. | Reverse lineage + bronze inspection | CONFIRMED | `entry_tot` = 130,000 is absent from gold; structure doc classifies it `not_in_gold`. |
| C9 | docstring | CMS `--` becomes NULL and is allowed only in birthplace columns; Georgia has none. | P3 + bronze query | CONFIRMED | No `--` survivors in gold; Georgia row has no `--` in any used column. |
| C10 | docstring | Each partition's parts sum to the total within rounding (500 per rounded cell). | R3 + contract quality SQL | CONFIRMED | sex diff 0, age diff 1,000, region diff 0, years_in_us diff 0 — all within tolerances. |
| C11 | docstring | Listed countries sum to no more than the total. | R3 + contract quality SQL | CONFIRMED | Country sum = 472,000 ≤ total 502,000 + 16,000 rounding. |
| C12 | docstring | Every country lies inside its CMS region; mapping verified on all 52 rows. | R5 + manifest note | CONFIRMED | `country_region_check` ran on 52 rows with no violations; region/country sums match. |
| C13 | docstring | Every gold cell equals `EXPECTED_GEORGIA`. | Gold vs expected map | CONFIRMED | All 55 gold values match the structure doc's published Georgia values. |
| C14 | manifest | `cms_undoc_2024.json` processed as 153 rows, 0 columns; `cms_undoc_2024.csv` as 52 rows, 144 columns. | Bronze inspection | CONFIRMED | JSON has 153 keys; CSV shape = (52, 144). |
| C15 | manifest | `total_bronze` = 52, `total_gold` = 55, `filtered_explicit` = 51. | P5 + bronze query | CONFIRMED | CSV has 52 rows; gold has 55 rows; 51 non-Georgia rows filtered. |
| C16 | manifest | `categorical_mappings` have `unmapped_count == 0` for every column. | P2b | CONFIRMED | All `unmapped_count` = 0, all `bronze_values_seen` ⊂ map keys. |
| C17 | manifest | `metric_stats.estimated_population` 2024: non_null 55, null 0, min 1,000, max 502,000, mean 54,200. | Gold query | CONFIRMED | non_null=55, null=0, min=1,000, max=502,000, mean=54,200. |
| C18 | contract | Description states CMS modeled estimate, data year 2024, no margin of error, never-crossed margins, rounding to 1,000. | Bronze + gold probes | CONFIRMED | All values are multiples of 1,000; margins are uncrossed; only 2024 present. |
| C19 | contract | `county_fips` is always NULL. | P3/P4 + direct query | CONFIRMED | 55 nulls / 55 rows. |
| C20 | contract | Every breakdown is complete: 2 sexes, 8 age brackets, 8 regions, 31 countries, 5 years-in-U.S. bands. | Direct query + contract quality SQL | CONFIRMED | Counts match exactly; `every_breakdown_complete` passes. |
| C21 | contract | Quality checks reconcile parts to totals within rounding. | Contract quality SQL | CONFIRMED | All 20 contract quality checks pass; reconciliation checks pass. |
| C22 | structure doc | Data year comes from filename; CSV has no year column. | Bronze inspection | CONFIRMED | CSV columns contain no year column; filename contains `_2024`. |
| C23 | structure doc | Georgia is `statefips = 13`; only Georgia is kept. | Bronze query + manifest | CONFIRMED | One Georgia row; 51 rows filtered as "other states and the NATIONWIDE row (Georgia only)". |
| C24 | structure doc | Suppression marker `--` read as NULL, confined to birthplace columns. | P3 + code audit | CONFIRMED | No `--` in Georgia row; transform raises if `--` appears outside birthplace columns. |

## Code Findings

No refuted claims. Targeted audit of `transform.py` found the following silent-failure constructs; all are verified-safe for this bronze:

- `_cell(...)` casts via `float(text)` and rejects non-integers, negatives, and the documented suppression marker `--` outside birthplace columns. The 2024 Georgia row contains no `--` in used cells.
- `georgia_rows` filters with `pl.col("statefips").str.strip_chars() == GEORGIA_FIPS` and asserts exactly one Georgia row.
- The `demographic` mapping routes through `normalize_demographic_column` and asserts the normalized labels match the expected tokens before using `DEMOGRAPHIC_ALIASES`.
- `build_gold` uses `pl.when(breakdown == col).then(label).otherwise('all')` for each breakdown column; because `records` only contains known breakdown values from `BREAKDOWNS`, no value can silently fall through to `all`.
- `assert_expected` pins every emitted cell to the `EXPECTED_GEORGIA` table, preventing fabrication or drift in the published values.
- `deduplicate_by_levels` is required to remove 0 rows; the transform raises otherwise.
- No joins, `coalesce`, `fill_null` on metrics, or `replace_strict(..., default=...)` fallbacks are present.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- `schema_hash`: `8bef27a49d9fbd3708ec8dcf02d72163335f8e2c64cb2114fd347f5bd529d22d`
- `_validation.json`: 20 pass / 0 fail / 0 warning; `passed: true`.
- This topic reads shared bronze from `data/bronze/immigration/population_estimates/undocumented_population_estimates/`; its own bronze directory holds only `bronze-data-structure.md`, whose checksum table references those sibling files.
- All probes were run with fresh polars code directly against the bronze CSV/JSON and the gold Parquet, without importing or executing `transform.py`.

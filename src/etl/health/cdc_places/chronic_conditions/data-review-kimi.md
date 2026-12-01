# Data Review: chronic_conditions

**Date**: 2026-10-28
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: NEEDS FIXES
**Claims**: 24 data claims registered; 24 confirmed / 0 refuted / 0 unverifiable
**Must-fix count**: 1

## Summary

The `chronic_conditions` gold data is an exact, lossless transformation of the CDC PLACES bronze: every row count, measure map, prevalence total, extreme and confidence interval matches an independent recomputation from the shared bronze files, and the grain, vocabulary and geography-key rules hold. The single required fix is operational: the transform reads the 30 MB tract CSV eagerly with all columns and rows, filtering `HLTHOUT` in-memory after the read; it should use a lazy scan with column projection and the category filter pushed down.

## Universal Probes

**P1 — Grain uniqueness.** Grain `['year', 'county_fips', 'tract_geoid', 'measure']` holds: `DUPLICATES: 0`.

**P2 — Vocabulary anti-joins.** All sets match:
- `gold measure values not in contract enum: set()`
- `contract enum values not in gold: set()`
- `bronze_values_seen not in map_used keys: set()`
- `map_used values not in gold: set()`

**P3 — Marker and sentinel scan.** No string survivors of `['*', '**', '***', 'TFS', 'N/A', 'ALL', 'Statewide', 'NULL']`; `pct_adults == 0` rows: 0; `pct_adults_ci_lower == 0` rows: 0; `pct_adults_ci_upper == 0` rows: 0.

**P4 — Reverse column lineage.** Gold metric columns are renamed bronze columns (`data_value` → `pct_adults`, `low_confidence_limit` → `pct_adults_ci_lower`, etc.); `county_fips`/`tract_geoid` come from `locationid`; `measure` from `measureid`. No untraceable gold columns. `detail_level` is added transiently and dropped by `export_to_parquet`.

**P5 — Ledger anchors.** Manifest `total_gold` 35,315 equals actual parquet rows 35,315. Gold years `[2022, 2023]` match `years_processed: 2`. Per-year actual rows equal manifest: 2022 2,942; 2023 32,373.

## Shadow Recomputation

All recomputations used lazy `pl.scan_csv` on the shared bronze files with column projection (`year`, `locationid`, `categoryid`, `measureid`, `datavaluetypeid`, `data_value`, `low_confidence_limit`, `high_confidence_limit`) and `filter(categoryid == 'HLTHOUT')` pushed down before `.collect()`.

**R1 — Row ledger.** Combined HLTHOUT bronze rows: 37,223 (tract 33,407 + county 3,816). Expected gold = tract rows + county crude rows = 33,407 + 1,908 = 35,315. Manifest total_gold: 35,315. Per year: 2022 expected 2,942 = tract 2,783 + county crude 159, manifest 2,942; 2023 expected 32,373 = tract 30,624 + county crude 1,749, manifest 32,373. **MATCH.**

**R2 — Category tally.** Bronze HLTHOUT measureids: `['ARTHRITIS', 'BPHIGH', 'CANCER', 'CASTHMA', 'CHD', 'COPD', 'DEPRESSION', 'DIABETES', 'HIGHCHOL', 'OBESITY', 'STROKE', 'TEETHLOST']`. These equal the manifest `map_used` keys; the mapped values equal the 12 gold `measure` values and the contract enum. **MATCH.**

**R3 — Metric totals.**
- Crude prevalence: bronze sum 2022 = 46,755.5; gold `pct_adults * 100` sum 2022 = 46,755.5. Bronze 2023 = 598,642.4; gold 2023 = 598,642.4.
- Age-adjusted prevalence: bronze sum 2022 = 3,053.2; gold `pct_adults_age_adjusted * 100` sum 2022 = 3,053.2. Bronze 2023 = 32,468.7; gold 2023 = 32,468.7.

**MATCH.**

**R4 — Extremes reachability.**
- 2022 crude: bronze min/max 2.500 / 67.000; gold 2.500 / 67.000.
- 2023 crude: bronze min/max 0.500 / 72.800; gold 0.500 / 72.800.
- Age-adjusted: bronze min/max 2.2 / 46.7; gold min/max 2.2 / 46.7.

**MATCH.**

**R5 — Aggregate reconciliation.** County rows: 1,908; tract rows: 33,407. Maximum absolute difference between bronze and gold for crude prevalence, crude CI bounds, age-adjusted prevalence and age-adjusted CI bounds was 0.0 for all six county comparisons and all three tract comparisons. **MATCH.**

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | One row per year × geography × measure; crude trio on every row; age-adjusted trio folded into the same county row. | R5 pivot reconciliation | CONFIRMED | 1,908 county rows, 33,407 tract rows, all six value diffs max 0.0. |
| C2 | docstring / contract | Age-adjusted trio is NULL on tract rows and present on every county row. | Age-adjusted presence check | CONFIRMED | tract rows with any age-adjusted non-null: 0; county rows missing any age-adjusted: 0. |
| C3 | docstring / contract | `measure` is a snake_case recode of CDC measureids; values are mutually exclusive and non-additive. | R2 tally + P2 anti-join | CONFIRMED | 12 measureids map to 12 gold values; no extras; contract enum matches. |
| C4 | docstring / contract | `year` = BRFSS survey year: 2023 for 11 measures, 2022 for `all_teeth_lost`. | Quality SQL + year-per-measure check | CONFIRMED | `expected_brfss_year_per_measure` SQL passed; manual check of gold years per measure matches pins. |
| C5 | docstring / contract | No state row; exactly one geography key per row. | Geography key check | CONFIRMED | rows with both keys null: 0; rows with both keys non-null: 0. |
| C6 | docstring | The 2025 Georgia release has no suppressed/footnoted estimates; any footnote stops the run. | Footnote scan | CONFIRMED | HLTHOUT tract non-null footnote rows: 0; county: 0. |
| C7 | docstring / contract | Coverage: 159 counties × 12 measures; 2,784 tracts × 12 measures less documented gap at tract 13053020206 for `all_teeth_lost`. | Grid checks + gap check | CONFIRMED | `every_county_has_every_measure` and `every_tract_has_every_measure_but_documented_gaps` SQL passed; gap rows: 0. |
| C8 | docstring / manifest | Gold row counts: 1,908 county + 33,407 tract = 35,315; year 2022: 2,942, year 2023: 32,373. | R1 + P5 | CONFIRMED | Expected equals actual equals manifest. |
| C9 | docstring / contract | Every estimate and bound is numeric 0–100; every interval brackets its estimate. | R4 + validation | CONFIRMED | Extremes reachable; `crude_prevalence_inside_its_confidence_interval` and age-adjusted equivalent passed. |
| C10 | manifest | total_bronze = 124,079; total_gold = 35,315; total_filtered = 88,764. | R1 + manifest | CONFIRMED | 124,079 total bronze; 35,315 gold; 88,764 filtered (124,079 − 35,315). |
| C11 | manifest | by_year: 2022 bronze 15,509 gold 2,942 filtered 12,567; 2023 bronze 108,570 gold 32,373 filtered 76,197. | R1 + P5 | CONFIRMED | Per-year counts match. |
| C12 | manifest | Filtered reasons: `other_places_category` 86,856; `age_adjusted_row_pivoted_into_crude_row` 1,908. | Recompute | CONFIRMED | Non-HLTHOUT rows = 124,079 − 37,223 = 86,856; county age-adjusted rows = 1,908. |
| C13 | manifest | `measure` map has 12 entries with `unmapped_count = 0`. | R2 + P2 | CONFIRMED | All bronze measureids mapped; no unmapped values. |
| C14 | manifest | Metric stats min/max/mean/null_pct per metric per year. | R3 + R4 | CONFIRMED | Sums and extremes match; null rates consistent with age-adjusted being county-only. |
| C15 | manifest | No `read_loss` events. | Preconditions | CONFIRMED | `read_loss: 0 events, 0 unacknowledged`. |
| C16 | contract | `pct_adults` is the key metric, unit `proportion`. | Validation + schema | CONFIRMED | `key_metric: pct_adults`; unit checks pass. |
| C17 | contract | `pct_adults_age_adjusted` null_meaning is "Tract row: CDC publishes age-adjusted prevalence for counties only". | Age-adjusted presence check | CONFIRMED | All tract rows NULL for age-adjusted trio. |
| C18 | contract | `measure` enum has exactly 12 values. | P2 | CONFIRMED | Gold values == enum == 12 values. |
| C19 | contract | `year_range` 2022–2023; `available_years` [2022, 2023]. | P5 | CONFIRMED | Gold years [2022, 2023]. |
| C20 | contract | All 17 quality SQL checks pass. | `_validation.json` | CONFIRMED | `contract_quality_sql`: pass. |
| C21 | contract | `non_additive` on `measure`. | Contract + R3 | CONFIRMED | No total row; sums across measures are not meaningful. |
| C22 | contract | `year_meaning`: year is BRFSS survey year, release 2025; compare measures by filtering on `measure`, not `year`. | Year-per-measure check | CONFIRMED | `all_teeth_lost` is 2022; all others 2023. |
| C23 | contract / docstring | Limitations prose: modeled estimates, not survey counts; no state row; tract coverage details; measures never add. | Probes + coverage check | CONFIRMED | Coverage facts and gap match prose; no state row. |
| C24 | structure doc | Percent scale 0–100 → divide by 100 for gold proportions. | R5 | CONFIRMED | Bronze values divided by 100 land exactly in gold (max diff 0.0). |

## Code Findings

### Eager bronze read for a 30 MB tract file

`_places._read_level` reads each CSV eagerly through `read_bronze_file(path, infer_schema_length=0, return_loss=True)` (`src/etl/health/cdc_places/_places.py:657`), materializing all 24 tract columns and all 111,359 rows (including the 77,952 rows of the other five PLACES categories) before `_check_constants`, `_check_measure_pins`, `_check_geography`, `_cast_values` and `select_category` operate. The category filter `categoryid == 'HLTHOUT'` is applied in-memory in `select_category`, not pushed down to the scan. This contradicts the project direction for this source and will not scale as more PLACES categories/releases are added.

**Verified-safe silent-failure constructs audited:**
- `_cast_values` uses `strict=False` casts for `data_value`/`low_confidence_limit`/`high_confidence_limit`, but immediately raises on any resulting NULL or off-scale value, so a stray marker cannot slip through.
- `_check_geography` uses `fill_null("")` before the locationid regex; NULL locationids therefore fail the pattern check.
- `to_gold` uses `replace_strict(mapping)` with no default, so an unknown measureid raises.
- `to_gold` left-joins age-adjusted onto crude on `['level', 'geo_id', 'year', 'measureid']`; duplicate join keys are prevented by `_check_geography`'s duplicate check, so no row multiplication can occur.

## Required Fixes

### Fix 1: Read bronze with lazy scans, column projection and HLTHOUT filter pushdown
- **Severity**: MEDIUM
- **Issue**: The 30 MB tract CSV is read eagerly with all 24 columns and all 111,359 rows, even though only ~33,407 HLTHOUT rows and a handful of columns are needed for this topic. The current pipeline pays the full I/O and memory cost for the other five PLACES categories and for columns such as `geolocation`, `totalpopulation`, `short_question_text` that are not used in gold.
- **Evidence**: `src/etl/health/cdc_places/_places.py:657` calls `read_bronze_file(path, infer_schema_length=0, return_loss=True)`. The tract file has 111,359 rows; after the in-memory `categoryid == 'HLTHOUT'` filter only 33,407 rows remain (70 % of rows discarded after read). The structure doc classifies `totalpopulation`, `totalpop18plus`, `geolocation`, `short_question_text`, `category`, `categoryid`, `measure`, `stateabbr`, `statedesc`, `countyname`, `locationname`, `data_value_unit`, `data_value_type` and `data_value_footnote_*` as not-in-gold or constants; they do not need to be materialized.
- **Location**: `src/etl/health/cdc_places/_places.py`, function `_read_level` (and the downstream `_check_*` / `select_category` sequence).
- **Suggested fix**: Replace the eager `read_bronze_file` call in `_read_level` with `pl.scan_csv(path, infer_schema_length=10000, ...)`, select only the columns required for guards and gold (`year`, `locationid`, `categoryid`, `measureid`, `datavaluetypeid`, `data_value`, `low_confidence_limit`, `high_confidence_limit`, plus `stateabbr`, `statedesc`, `datasource`, `data_value_unit`, `data_value_footnote_symbol`, `data_value_footnote`, `locationname`, `countyname`, `countyfips` for the constant/footnote/geography checks), and push `filter(categoryid == category_id)` down before `.collect()`. Keep file-level read-loss accounting (raw vs parsed row counts) by collecting a cheap count from an unfiltered scan or by keeping the existing utility for metadata only. Apply the same pattern to the county file. This will cut tract memory use from ~30 MB to the HLTHOUT subset and align with the project expectation for the source.

## Notes

- `schema_hash`: `0ca1c7a7f7c03917998c40e24bb54474ddec90d8e2ee2aa5c00c3e1dbb6d9b14`.
- Validation: 22 pass / 0 fail / 0 warning.
- This review did not read `data-review-claude.md` or `data-review-codex.md` before finalizing claims and probes.
- The single required fix is operational/efficiency; no data inaccuracies were found.

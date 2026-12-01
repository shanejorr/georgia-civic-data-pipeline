# Data Review: prevention_services

**Date**: 2026-10-28
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Gold values are correct: all 20,601 gold rows match the 21,714 bronze PREVENT rows exactly on every one of the six metric columns (crude estimate and 95% bounds on all rows, age-adjusted estimate and bounds on the 1,113 county rows, each = bronze percent / 100), with no unmatched row on either side, the right geography column per level, and the right BRFSS `year` per measure. The two Required Fixes are LOW and only concern served prose: shared PLACES wording written for chronic conditions ("actual burden", "age-related conditions", "two conditions, or two needs", the "adults 65 and older" example), and an ambiguous "not covered" in the lack-of-insurance definition. v1 parity: N/A (no v1 baseline for the health domain).

## Manifest Verification

Preconditions: transform.py mtime 2026-10-28T08:15:08Z, manifest `generated_at` 08:15:09Z, `_validation.json` 08:16:41Z, `passed: true` (22 pass, 0 fail, 0 warning). FRESH. No `read_loss`, `masked_values` or `reclassified` section (zero events). The shared `_places.py` was modified at 08:18:55Z, after this gold was written; the change is a refactor only (functions split into `_key_column_specs`, `_interval_checks`, `_grid_checks`, `_tract_gaps`). Regenerating the column declaration, quality checks, `year_meaning`, `non_additive`, `limitations` and `usage` from the current module gives 0 differences from the committed contract.

| Column | Entries | Bronze seen | Unmapped | Status |
|--------|---------|-------------|----------|--------|
| measure | 7 | 7 | 0 | PASS |

Every `measure` map entry checked against CDC's `measure` label (bronze) and CDC's Prevention measure-definition page:

| Bronze `measureid` (CDC `measure`, verbatim) | Gold | Correct? |
|---|---|---|
| ACCESS2 ("Current lack of health insurance among adults aged 18-64 years") | lack_of_health_insurance | Yes |
| BPMED ("Taking medicine to control high blood pressure among adults with high blood pressure") | taking_blood_pressure_medication | Yes |
| CHECKUP ("Visits to doctor for routine checkup within the past year among adults") | annual_checkup | Yes |
| CHOLSCREEN ("Cholesterol screening among adults") | cholesterol_screening | Yes |
| COLON_SCREEN ("Colorectal cancer screening among adults aged 45–75 years") | colorectal_cancer_screening | Yes |
| DENTAL ("Visited dentist or dental clinic in the past year among adults") | dental_visit | Yes |
| MAMMOUSE ("Mammography use among women aged 50-74 years") | mammography | Yes |

- 2a completeness: the structure doc lists 7 PREVENT measureids (ACCESS2, BPMED, CHECKUP, CHOLSCREEN, COLON_SCREEN, DENTAL, MAMMOUSE); all 7 appear in `bronze_values_seen`. PASS.
- 2c: `gold_values_produced` equals the contract `measure` enum (7 values). PASS.
- 2d: `unmapped_count` 0. PASS.
- 2e Asian/PI conflation: `SKIP: no demographic column` (executed). N/A.
- 2f mutual exclusivity: no `demographic` column. N/A.
- `datavaluetypeid` is not a gold categorical: CrdPrv becomes the crude trio and AgeAdjPrv the age-adjusted trio (wide pivot). Verified by value reconciliation below. The structure doc proposed a `prevalence_type` grain column instead; the transform docstring explains the wide choice (tracts have crude only, so a type column would have no total and double every county row).

Row-count reconciliation (manifest `row_counts`):

| Year | Bronze (all 40 measures, both files) | Filtered: other categories | Filtered: age-adjusted pivoted | Gold | Check |
|------|------|------|------|------|------|
| 2022 | 15,509 | 6,203 | 477 (3 measures x 159) | 8,829 (3 x (2,784 + 159)) | 15,509 - 6,680 = 8,829 |
| 2023 | 108,570 | 96,162 | 636 (4 x 159) | 11,772 (4 x 2,943) | 108,570 - 96,798 = 11,772 |
| Total | 124,079 (= 111,359 tract + 12,720 county) | 102,365 | 1,113 | 20,601 | balanced |

Actual parquet rows (`year=2022` and `year=2023`, `counties.parquet` + `tracts.parquet`): 20,601 = manifest `total_gold`. Bronze PREVENT rows read directly (lazy scan, `categoryid == 'PREVENT'` pushed down): tract CrdPrv 19,488, county CrdPrv 1,113, county AgeAdjPrv 1,113 = 21,714; gold 20,601 = 21,714 - 1,113 pivoted rows. Per level: tracts 19,488 = 2,784 x 7, counties 1,113 = 159 x 7 (the transform's `EXPECTED_ROWS` guard also asserts this). PASS.

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| year | year | MAPPED (row-level BRFSS year) |
| locationid | county_fips (county file) / tract_geoid (tract file) | MAPPED (lengths 5 and 11 verified in gold) |
| measureid | measure | MAPPED |
| data_value (CrdPrv) | pct_adults | MAPPED (/100) |
| low_confidence_limit / high_confidence_limit (CrdPrv) | pct_adults_ci_lower / pct_adults_ci_upper | MAPPED (/100) |
| data_value, low/high_confidence_limit (AgeAdjPrv, county) | pct_adults_age_adjusted, _ci_lower, _ci_upper | MAPPED (/100, pivoted) |
| datavaluetypeid, data_value_type | (layout: crude vs age-adjusted columns) | MAPPED via pivot; labels pin-checked |
| stateabbr, statedesc, datasource, data_value_unit | none | CORRECTLY EXCLUDED (constants; guarded GA/Georgia/BRFSS/%) |
| countyname, countyfips (tract file) | none | CORRECTLY EXCLUDED (checked against the tracts dimension's county) |
| locationname | none | CORRECTLY EXCLUDED (= GEOID in tract file, county name in county file; both checked) |
| category, categoryid | none | CORRECTLY EXCLUDED (row routing) |
| measure, short_question_text | none | CORRECTLY EXCLUDED (pin-checked labels; carried in contract prose) |
| data_value_footnote_symbol, data_value_footnote | none | CORRECTLY EXCLUDED (0 non-null in PREVENT rows; any footnote stops the run) |
| totalpopulation, totalpop18plus | none | CORRECTLY EXCLUDED (tracts dimension `population_2020` carries it: tract 13061960300 = 2,848 in both) |
| geolocation | none | CORRECTLY EXCLUDED |

No gold column lacks a bronze source. Naming differs from the structure doc's proposal (`_ci_lower`/`_ci_upper` vs `_ci_low`/`_ci_high`; descriptive measure names vs snake_cased ids); both are improvements, not losses.

Contract prose fidelity (vs the structure doc and the Socrata metadata JSON): no contradiction found. Checked: BRFSS years per measure (metadata: "2023 BRFSS data for 35 measures and 2022 BRFSS data for 5 measures (all teeth lost, dental visits, mammograms, colorectal cancer screening, and short sleep duration) that the survey collects data on every other year"); model inputs (county metadata "Census Bureau 2023 county population estimate data", tract metadata "Census Bureau 2020 population data"); the program-evaluation caution ("users are cautioned against using these estimates for program or policy evaluations"); 2,784 of 2,796 tracts and the 12 special-use / water GEOIDs; no suppression; percent scale; no state row. The two CDC caveats quoted in `measure` were checked on CDC's Prevention measure-definitions page: insurance "this indicator might underestimate the prevalence of a lack of health insurance", cholesterol "The validity and reliability of this measure can be low"; BPMED "only measures those who recall being told they have high blood pressure". `limitations` and `usage` both say "estimate" (`limitations` opens "Model-based estimates, not survey counts"). The `year` description does not pair "N-year" with "overlap": executed against `src/mcp/planning.py` patterns, `_OVERLAP` False, `_N_YEAR` False on the year description, and no "N-Year Estimates" in `source`, so `overlapping_period_years` returns None.

## Value-Level Spot Checks

Full reconciliation first (all rows, not a sample): bronze PREVENT rows joined to gold on (geography, year, measure), full outer join.

```
unmatched gold: 0  unmatched bronze: 0
pct_adults <- data_value [(0 mismatches, 0 null mismatches, 20601 rows)]
pct_adults_ci_lower <- low_confidence_limit [(0, 0, 20601)]
pct_adults_ci_upper <- high_confidence_limit [(0, 0, 20601)]
pct_adults_age_adjusted <- data_value_aa [(0, 0, 1113)]
pct_adults_age_adjusted_ci_lower <- low_confidence_limit_aa [(0, 0, 1113)]
pct_adults_age_adjusted_ci_upper <- high_confidence_limit_aa [(0, 0, 1113)]
county rows w/ tract: 0
```

Extreme rows (global max/min of every metric), bronze quoted from the CSVs:

| Metric extreme | Bronze line (key fields) | Expected | Gold | Verdict |
|---|---|---|---|---|
| pct_adults, ci_lower, ci_upper MAX | tract file: `"2023",...,"Pickens","13227","13227050101",...,"Cholesterol screening among adults","%","Crude prevalence","96.0",,,"95.3","96.6",...,"CHOLSCREEN","CrdPrv"` | 0.960 / 0.953 / 0.966 | 0.96 / 0.953 / 0.966 | MATCH |
| pct_adults, ci_upper MIN | `"2023",...,"Fulton","13121","13121009804",...,"Current lack of health insurance among adults aged 18-64 years","%","Crude prevalence","3.6",,,"3.1","4.3",...,"ACCESS2","CrdPrv"` | 0.036 / 0.031 / 0.043 | 0.036 / 0.031 / 0.043 | MATCH |
| pct_adults_ci_lower MIN (tie) | `"2023",...,"13121009105",...,"Crude prevalence","4.0",,,"3.1","5.7",...,"ACCESS2"` | 0.040 / 0.031 / 0.057 | 0.04 / 0.031 / 0.057 | MATCH |
| age-adjusted trio MAX | county file: `"2023","GA","Georgia","Fayette",...,"Cholesterol screening among adults","%","Age-adjusted prevalence","88.2",,,"86.1","90.0",...,"13113","PREVENT","CHOLSCREEN","AgeAdjPrv"` (crude row `"90.4",,,"88.8","91.9"`) | aa 0.882 / 0.861 / 0.900; crude 0.904 / 0.888 / 0.919 on the same row | aa 0.882 / 0.861 / 0.9; crude 0.904 / 0.888 / 0.919 | MATCH |
| age-adjusted trio MIN | `"2023",...,"Oconee",...,"Current lack of health insurance among adults aged 18-64 years","%","Age-adjusted prevalence","8.1",,,"6.4","10.4",...,"13219",...,"AgeAdjPrv"` (crude `"7.5",,,"5.9","9.6"`) | aa 0.081 / 0.064 / 0.104; crude 0.075 / 0.059 / 0.096 | same | MATCH |

Per-measure tract extremes (the outliers most likely to hide a column swap):

| Trace | Bronze | Gold | Verdict |
|---|---|---|---|
| lack_of_health_insurance max | `"2023",...,"DeKalb","13089","13089021204",...,"Crude prevalence","59.0",,,"50.0","66.4","4205","2876",...,"ACCESS2"` | 0.59 / 0.5 / 0.664 | MATCH (real model output; wide CI) |
| taking_blood_pressure_medication min | `"2023",...,"Chattahoochee","13053","13053020206",...,"Crude prevalence","20.7",,,"17.4","24.7","235","228",...,"BPMED"` (Fort Moore; 235 residents) | 0.207 / 0.174 / 0.247 | MATCH |
| dental_visit min (2022 min) | `"2022",...,"13121006802",...,"Crude prevalence","22.8",,,"20.4","25.2","1384","663",...,"DENTAL"` | 0.228 / 0.204 / 0.252 | MATCH |
| mammography max (2022 max) | `"2022",...,"13121010312",...,"Crude prevalence","87.2",,,"83.0","90.7",...,"MAMMOUSE"` | 0.872 / 0.83 / 0.907 | MATCH |
| colorectal_cancer_screening min | `"2022",...,"13121006801",...,"Crude prevalence","31.1",,,"27.1","35.3","2297","2293",...,"COLON_SCREEN"` | 0.311 / 0.271 / 0.353 | MATCH |

Ordinary traces (all columns):

- County, Talbot (13263), all 14 bronze rows (7 measures x CrdPrv/AgeAdjPrv): e.g. ACCESS2 CrdPrv 15.1 (12.3, 18.2) / AgeAdjPrv 16.4 (13.5, 19.7) -> gold 0.151 (0.123, 0.182) / 0.164 (0.135, 0.197); BPMED CrdPrv 84.3 (82.0, 86.4) / AgeAdjPrv 64.9 (60.6, 69.1) -> 0.843 (0.82, 0.864) / 0.649 (0.606, 0.691); COLON_SCREEN (2022) 66.0 (60.6, 70.8) / 57.7 (52.3, 62.8) -> 0.66 (0.606, 0.708) / 0.577 (0.523, 0.628); MAMMOUSE (2022) 75.7 (67.8, 82.2) / 73.6 (65.5, 80.5) -> 0.757 (0.678, 0.822) / 0.736 (0.655, 0.805). All 7 rows MATCH, crude and age-adjusted never swapped, years 2023/2022 as bronze.
- Tract 13121000100 (Fulton), all 7 bronze rows: ACCESS2 "6.0",,,"4.9","7.5" -> 0.06 / 0.049 / 0.075; BPMED "73.3" (70.1, 76.4) -> 0.733 (0.701, 0.764); CHECKUP "75.9" (72.9, 79.0); CHOLSCREEN "89.6" (88.0, 91.0); COLON_SCREEN 2022 "67.4" (63.5, 71.0); DENTAL 2022 "73.5" (70.9, 76.0); MAMMOUSE 2022 "78.9" (72.8, 84.1) -> all matching gold proportions, age-adjusted trio NULL. MATCH.

4c sentinel year attribution: the only year literals in transform.py are the `EXPECTED_MEASURES` pins; gold `year` is the bronze row's `year` cast to Int32 (`read_release`), and the pins are compared to every bronze row (`_check_measure_pins`). The full join on year matched every row. Bronze measureid x year: ACCESS2/BPMED/CHECKUP/CHOLSCREEN 2023 (3,102 rows each), COLON_SCREEN/DENTAL/MAMMOUSE 2022 (3,102 each). PASS.

4d aggregate rows: nothing is derived (no state row; county rows come from the county file). Feasibility variant run as county estimate vs its tracts: county crude vs the 18+-population-weighted mean of its tracts, correlation 0.82 (mammography) to 0.99 (lack of insurance), median absolute difference 0.2-1.2 points. 103 of 1,113 county estimates lie outside their own tracts' min-max, all in counties with 1-8 tracts (66 in 1-2 tract counties), largest gap 5.0 points: Clay County (13061, one tract) dental visit, county file `"2022",...,"Clay",...,"Crude prevalence","54.4",,,"50.3","58.2",...,"13061"` vs its only tract `"2022",...,"13061960300",...,"Crude prevalence","49.4",,,"45.6","53.6"`. Gold reproduces bronze on both sides, so this is CDC's separate county and tract model runs (different population inputs), not a transform defect. No swap or garbling. See Judgment Call 1 for the prose question.

4e dedup tie-break: one release, no overlapping files; the reader stops on any duplicate geography x measure x value type, and `grain_uniqueness` passes. N/A.

4f suppression: 0 non-null footnotes in the PREVENT rows (and none in the file), no NULL or non-numeric value. N/A.

## Validation Cross-Read

- `_validation.json`: passed, summary `{'pass': 22, 'fail': 0, 'warning': 0}`; `contract_parquet_schema`, `contract_quality_sql`, `grain_uniqueness`, `foreign_keys` ("county_fips -> counties: all 159 keys resolve", "tract_geoid -> tracts: all 2784 keys resolve") all pass. `geography_nulling` and `disclosure_control` are each listed twice (validator quirk, both pass).
- `schema_hash`: `68d33ef8f31870670bba9480844b526360be19a0fc92a88bf02d01eddc3af537`.
- 5b §4b masking audit: no `_null_*` helper and no `masked_values` section; every bronze estimate and bound is in 0-100 and the reader stops otherwise. Nothing to audit. PASS.
- 5c §15b coverage: the contract carries both estimate-inside-interval checks, age-adjusted present on every county row and NULL on every tract row, crude trio non-NULL, exactly one geography key per row, BRFSS year per measure, the full county grid (159 x 7) and tract grid (2,784 x 7, none of the 12 special-use tracts), and year >= 2000. No prevention measure is a subset or complement of another, so there is no further cross-column invariant. PASS.
- 5d v1 parity: `docs/rebuild/v1-baseline.yaml` has no `health/` entry (`v1 entry: None`). N/A — no v1 baseline.

## Cross-Era Consistency

- One era (2025 release); no overlap years. The two `year` partitions hold different measures (2022: colorectal_cancer_screening, dental_visit, mammography; 2023: the other four), so year-over-year level continuity (3d) does not apply: each measure has one year, which `year_meaning` and `usage` state.
- Cross-year NULL sweep: no column is ~100% NULL in one year only. The three age-adjusted columns are 94.6% NULL in both years (8,352 of 8,829; 11,136 of 11,772) = exactly the tract rows; on county rows every column has 0 NULLs, on tract rows only `county_fips` and the three age-adjusted columns are NULL. Structural and documented by `null_meaning`. PASS.
- Crude vs age-adjusted by measure (county rows, median crude minus age-adjusted): taking_blood_pressure_medication +0.170 (crude below age-adjusted in 1 of 159 counties), colorectal_cancer_screening +0.053 (0 of 159), annual_checkup +0.020, cholesterol_screening +0.020, dental_visit +0.006, mammography +0.005, lack_of_health_insurance -0.006 (153 of 159). The pairs are bronze-exact (Talbot above), so no swap. See Judgment Call 2 for BPMED.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | Exact column set per file is asserted (`EXPECTED_COLUMNS`); a change stops the run |
| Era routing | PASS | One era; level comes from the file (tract file -> `tract_geoid`, county file -> `county_fips`), GEOID lengths 11/5 verified |
| Filter logic logged + justified | PASS | `other_places_category` 102,365 and `age_adjusted_row_pivoted_into_crude_row` 1,113 recorded per year; bronze = gold + filtered |
| Normalization map completeness | PASS | 7/7 measureids mapped with `replace_strict`; pins checked against every row |
| `strict=False` casts | PASS | `_cast_values` casts strict=False, then stops the run on any NULL, non-numeric or off-scale value |
| Dedup keys + tie-break | PASS | No-op by construction (duplicate guard); `assert_no_natural_key_collisions` + `grain_uniqueness` pass |
| Year extraction | PASS | Row-level bronze `year`; pins only checked |
| §4b masks (5b) | N/A | None needed |
| Crude/age-adjusted pivot | PASS | Anti-join guard on unpaired county rows; 1,113 pairs, 0 value mismatches |
| Shared prose fit for the category | FLAG | Chronic-condition wording in shared `_places.py` prose (Fix 1) |

## Required Fixes

### Fix 1: Shared PLACES prose describes chronic conditions, not preventive services
- **Severity**: LOW
- **Issue**: Served text built in the shared `_places.py` uses wording that is wrong or off-topic for this category, and Data Talk / MCP ground on it. (a) `pct_adults` description and `usage` call the crude share "the actual burden"; for six of the seven measures a higher share means more people got care, so it is not a burden. (b) `pct_adults` description: "among the adults the measure covers (18 and older unless its name gives a narrower group, such as adults 65 and older)": no prevention measure covers adults 65 and older, and the gold names (`mammography`, `taking_blood_pressure_medication`, `colorectal_cancer_screening`, `lack_of_health_insurance`) do not name their narrower groups (women 50-74, adults with high blood pressure, adults 45-75, adults 18-64), so a narrator can read "mammography 0.757" as a share of all adults. (c) `pct_adults_age_adjusted` description: "a county with more older adults shows a higher crude share of age-related conditions". (d) `non_additive` reason for `measure`: "(an adult can have two conditions, or two needs)".
- **Evidence**: Contract `pct_adults` description: "It estimates the actual burden among the area's adults"; `usage`: "pct_adults (crude prevalence) is the estimated share of the measure's adults in the area: the actual burden"; `pct_adults` description: "(18 and older unless its name gives a narrower group, such as adults 65 and older)"; `non_additive[0].reason`: "one adult can count in several (an adult can have two conditions, or two needs)". The correct populations are already computed by `_population_text('PREVENT')` ("lack_of_health_insurance: adults aged 18-64; taking_blood_pressure_medication: adults with high blood pressure; colorectal_cancer_screening: adults aged 45-75; mammography: women aged 50-74").
- **Location**: `src/etl/health/cdc_places/_places.py`: `_crude_column_specs` / `column_specs` (KEY_METRIC and AGE_ADJUSTED_METRIC descriptions), `usage`, `non_additive` (shared with `chronic_conditions`, so the fix must keep that topic's text unchanged or equally correct)
- **Suggested fix**: Make these phrases category-aware: drop "the actual burden" (say "the actual share"); replace the "adults 65 and older" example with the category's own narrower groups (`_population_text(category_id)`); use a neutral example for age adjustment ("a county with more older adults shows a different crude share"); and give `non_additive` a neutral clause ("one adult can count in several measures"). Re-run both PLACES transforms.

### Fix 2: "adults 65 and older ... are not covered" in the lack-of-insurance definition reads as "uninsured"
- **Severity**: LOW
- **Issue**: The `measure` definition says the measure is "of all adults aged 18-64 (adults 65 and older, nearly all on Medicare, are not covered)". In a health-insurance definition "not covered" reads as "have no coverage", which contradicts "nearly all on Medicare"; the intended meaning is that the measure leaves those adults out.
- **Evidence**: Contract `measure` description: "lack_of_health_insurance: adults aged 18-64 with no current health insurance coverage, of all adults aged 18-64 (adults 65 and older, nearly all on Medicare, are not covered)."
- **Location**: `src/etl/health/cdc_places/prevention_services/transform.py`, `MEASURE_DEFINITIONS["lack_of_health_insurance"]`
- **Suggested fix**: "(the measure leaves out adults 65 and older, nearly all of whom have Medicare)".

## NEEDS_JUDGMENT

### Judgment Call 1: County and tract estimates are separate model runs and can disagree, even for a one-tract county
- **Severity if confirmed**: LOW
- **Suspicion**: `usage` says crude prevalence "is the only statistic CDC publishes for tracts, so tract and county rows compare on it", and the pct_adults description says "tract and county rows compare on it". A user comparing a tract with its own county ("is this tract above its county?") will be partly comparing two models.
- **Evidence available**: 103 of 1,113 county estimates lie outside their tracts' min-max (all in counties with 1-8 tracts, gap up to 5.0 points). Clay County (13061) has one tract: county dental visit 54.4% (50.3-58.2) vs tract 13061960300 49.4% (45.6-53.6), both bronze-exact in gold. `limitations` already says the county model uses 2023 county estimates and the tract model the 2020 Census, but not that the figures need not agree.
- **Why uncertain**: Not a data error, and "never average tract figures into a county (use the county row)" already steers aggregation. Whether a sentence is worth the `limitations` budget (Data Talk reads about the first 500 characters) is an owner call, and it is shared PLACES prose.
- **Location**: `src/etl/health/cdc_places/_places.py` `limitations` / `usage`
- **If confirmed, suggested fix**: Add: "County and tract figures come from separate model runs (different population inputs), so a county's estimate need not match its tracts, even in a one-tract county (Clay County dental visits: county 54.4%, its tract 49.4%); compare a tract with its county only with both intervals in view."

### Judgment Call 2: BPMED's age-adjusted share is far below its crude share in almost every county
- **Severity if confirmed**: LOW
- **Suspicion**: For taking_blood_pressure_medication the age-adjusted value is a median 17 points below crude (Talbot: crude 84.3%, age-adjusted 64.9%; crude below age-adjusted in 1 of 159 counties). The likely cause is that CDC standardizes every measure to one U.S. adult standard population, while this measure's adults (people with high blood pressure) are much older than adults overall, so the standardized figure describes a much younger hypothetical population. A user who reads "pct_adults_age_adjusted 0.649" as the share of the county's hypertensive adults on medication would be badly off.
- **Evidence available**: Bronze-exact values (Talbot `"BPMED","AgeAdjPrv"` 64.9 vs `"BPMED","CrdPrv"` 84.3); per-measure gap table in Cross-Era Consistency. The age-adjusted description already says "use pct_adults for the actual share".
- **Why uncertain**: I did not confirm CDC's exact standardization method for subpopulation measures (inferred from the pattern, not quoted from CDC). The existing description may be enough.
- **Location**: `src/etl/health/cdc_places/prevention_services/transform.py` `MEASURE_DEFINITIONS["taking_blood_pressure_medication"]` (or `TOPIC_LIMITATIONS`)
- **If confirmed, suggested fix**: Add to the BPMED definition: "Its age-adjusted share runs far below the crude share (about 17 points in Georgia counties) because the standard population is all adults, much younger than adults with high blood pressure; use it only to compare counties, never as the share on medication."

### Judgment Call 3: The auto-derived "latest year" example query drops three measures
- **Severity if confirmed**: LOW
- **Suspicion**: The served example `SELECT * FROM prevention_services WHERE year = 2023 LIMIT 100` ("Latest year (2023), counties detail") silently leaves out colorectal_cancer_screening, dental_visit and mammography, which the topic's own `usage` and `year_meaning` warn against ("Filter by measure, not by year").
- **Evidence available**: Contract `example_queries`; `year_meaning`: "year=2023 leaves out colorectal_cancer_screening, dental_visit and mammography."
- **Why uncertain**: The example is auto-derived by the emitter for every topic and its `LIMIT 100` makes it illustrative; MCP and Data Talk pin by `value_coverage`, which is correct per measure. The sibling PLACES topics have the same pattern.
- **Location**: `write_data_dictionary(...)` call in `emit_contract` (`example_queries=` override), or the shared PLACES helpers
- **If confirmed, suggested fix**: Pass `example_queries=` with a by-measure example (e.g. `WHERE measure = 'mammography'` with no year filter) in place of the latest-year one.

## Notes

- `schema_hash` `68d33ef8f31870670bba9480844b526360be19a0fc92a88bf02d01eddc3af537`; contract `version` 1.0.0.
- Validation: 22 pass, 0 fail, 0 warning; manifest: 0 read-loss events, 0 masks, 0 unmapped.
- Bronze was read with lazy scans projected to the needed columns and filtered on `categoryid == 'PREVENT'`; working files in `data/_scratch/review_prevention_claude/`.
- The shared `_places.py` changed after this gold was generated (refactor); the current module regenerates this contract's prose and quality checks with 0 differences, so the reviewed gold and contract are what a re-run would emit (values come from bronze and are unaffected).
- Risk hypotheses: 1 Asian/PI N/A (no demographic); 2 rename typo PASS (NULL sweep, one era); 3 sentinel year PASS; 4 derived aggregates N/A (none derived; county-vs-tract screen clean of swaps); 5 dedup N/A; 6 mutual exclusivity N/A; 7 semantic mapping PASS (7/7 checked against CDC names and definitions).

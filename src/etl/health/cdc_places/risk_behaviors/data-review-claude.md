# Data Review: risk_behaviors

**Date**: 2026-10-28
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The gold values are correct. All 11,772 gold rows match the 12,408 bronze RISKBEH rows exactly on all six metric columns, with no unmatched row on either side. That is 11,136 tract crude rows, plus 636 county crude rows with their 636 age-adjusted twins pivoted in. Each value equals the bronze percent / 100. Every row has the right geography column and the right BRFSS `year` per measure. The two Required Fixes are about served prose only:
- **Fix 1 (MEDIUM).** The shared `_places.py` text says the four measures "cover different adults" and that "denominators differ by measure". This is false for this category: CDC lists "Population: All Adults" for every risk-behavior measure, and the contract's own parenthesis says "every measure counts adults 18 and older".
- **Fix 2 (LOW).** The RISKBEH age-adjustment sentence says smoking and short sleep are "more common among younger adults". CDC's figures show both are lowest among adults 18-24 and highest in middle age.

v1 parity: N/A (no v1 baseline for the health domain).

## Manifest Verification

Preconditions (executed):

```
transform mtime : 2026-10-28T09:17:07.385611+00:00
manifest gen    : 2026-10-28T09:17:12.758191+00:00
validation ts   : 2026-10-28T09:24:11.395447+00:00
validation pass : True
FRESH
read_loss events: 0 (0 unacknowledged)
```

- The shared `_places.py` was last modified at 08:43:03Z, before the manifest's 09:17:12Z, so the gold and contract reflect the current module.
- The manifest has no `read_loss`, `masked_values` or `reclassified` section, meaning zero events of each kind.
- This topic has no bronze directory of its own. `uv run python -m src.utils.bronze_dirs health cdc_places risk_behaviors` prints `data/bronze/health/cdc_places/places`, and this review covers only family 3 (RISKBEH) of that directory's structure doc.

| Column | Entries | Bronze seen | Unmapped | Status |
|--------|---------|-------------|----------|--------|
| measure | 4 | 4 | 0 | PASS |

Every `measure` map entry was checked against CDC's bronze `measure` and `short_question_text` labels (read from the RISKBEH rows of both files) and against CDC's Health Risk Behaviors measure-definitions page (https://www.cdc.gov/places/measure-definitions/health-risk-behaviors.html, fetched 2026-10-28):

| Bronze `measureid` (CDC `measure`; `short_question_text`, verbatim) | Gold | Correct? |
|---|---|---|
| BINGE ("Binge drinking among adults"; "Binge Drinking") | binge_drinking | Yes |
| CSMOKING ("Current cigarette smoking among adults"; "Current Cigarette Smoking") | current_cigarette_smoking | Yes |
| LPA ("No leisure-time physical activity among adults"; "Physical Inactivity") | no_leisure_time_physical_activity | Yes (the gold name keeps CDC's precise "leisure-time" rather than the looser short label) |
| SLEEP ("Short sleep duration among adults"; "Short Sleep Duration") | short_sleep_duration | Yes |

- **2a completeness: PASS.** The structure doc lists family 3 as "RISKBEH: BINGE, CSMOKING, LPA, SLEEP (4)", and all 4 appear in `bronze_values_seen`. The category label is "Health Risk Behaviors" on every row.
- **2b semantics: PASS.** The four contract definitions agree with CDC's page:
  - Binge drinking: "≥5 drinks (men) or ≥4 drinks (women) on ≥1 occasion during the previous 30 days". CDC's note: "does not convey the frequency or intensity".
  - Smoking: "smoked ≥ 100 cigarettes in their lifetime and currently smoke every day or some days". CDC's note: "does not convey the lifetime or current number of cigarettes smoked".
  - LPA: "other than your regular job ... running, calisthenics, golf, gardening, or walking for exercise". CDC's note: "only about non-occupational physical activity".
  - Sleep: "<7 hours, on average, during a 24-hour period". CDC's note: "does not convey variation in sleep duration ... or quality of sleep".
- **2c contract cross-check: PASS.** `gold_values_produced` equals the contract `measure` enum (4 values, in CDC measureid order).
- **2d unmapped: PASS.** `unmapped_count` is 0, and the recode uses `replace_strict`.
- **2e Asian/PI conflation: N/A.** The script printed `SKIP: no demographic column`.
- **2f mutual exclusivity: N/A.** There is no `demographic` column.
- **Pivot of `datavaluetypeid`.** It is not a gold categorical: CrdPrv becomes the crude trio and AgeAdjPrv the age-adjusted trio on the same county row. The value reconciliation below confirms this, and nothing was swapped. The structure doc had proposed a `prevalence_type` grain column. The shared PLACES design replaced it, and the transform docstring explains why: tracts carry crude prevalence only, so a type column would have no total and would double every county row.

Row-count reconciliation (manifest `row_counts`, with RISKBEH rows counted directly from bronze):

| Year | Bronze (all 40 measures, both files) | RISKBEH bronze rows | Filtered: `other_places_category` | Filtered: `age_adjusted_row_pivoted_into_crude_row` | Gold | Check |
|------|------|------|------|------|------|------|
| 2022 | 15,509 | 3,102 (SLEEP: 2,784 tract + 159 crude + 159 age-adj.) | 12,407 | 159 | 2,943 (2,784 + 159) | 15,509 − 12,566 = 2,943 |
| 2023 | 108,570 | 9,306 (3 measures × 3,102) | 99,264 | 477 | 8,829 (3 × 2,943) | 108,570 − 99,741 = 8,829 |
| Total | 124,079 (111,359 tract + 12,720 county) | 12,408 | 111,671 | 636 | 11,772 | balanced |

Bronze RISKBEH rows read directly: tract CrdPrv 11,136, county CrdPrv 636 and AgeAdjPrv 636. These match the structure doc's "RISKBEH Health Risk Behaviors (11,136 / 1,272)".

Actual parquet rows: `year=2022/counties.parquet` 159, `year=2022/tracts.parquet` 2,784, `year=2023/counties.parquet` 477, `year=2023/tracts.parquet` 8,352. Total 11,772, equal to the manifest's `total_gold`. **PASS.**

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| year | year | MAPPED (row-level BRFSS year; bronze measureid × year: BINGE/CSMOKING/LPA 2023, SLEEP 2022, in both files) |
| locationid | county_fips (county file) / tract_geoid (tract file) | MAPPED (gold lengths 5 and 11 verified; 0 rows with both set) |
| measureid | measure | MAPPED |
| data_value (CrdPrv) | pct_adults | MAPPED (/100) |
| low_confidence_limit / high_confidence_limit (CrdPrv) | pct_adults_ci_lower / pct_adults_ci_upper | MAPPED (/100) |
| data_value, low/high_confidence_limit (AgeAdjPrv, county) | pct_adults_age_adjusted, _ci_lower, _ci_upper | MAPPED (/100, pivoted onto the crude row) |
| datavaluetypeid, data_value_type | (layout: crude vs age-adjusted columns) | MAPPED via the pivot; labels checked against the pins on every row |
| stateabbr, statedesc, datasource, data_value_unit | none | CORRECTLY EXCLUDED (constants, guarded to GA / Georgia / BRFSS / %) |
| countyname, countyfips (tract file) | none | CORRECTLY EXCLUDED (checked against the tracts dimension's county) |
| locationname | none | CORRECTLY EXCLUDED (the GEOID in the tract file, the county name in the county file; both checked) |
| category, categoryid | none | CORRECTLY EXCLUDED (used only to route rows) |
| measure, short_question_text | none | CORRECTLY EXCLUDED (labels checked against the pins; carried in contract prose) |
| data_value_footnote_symbol, data_value_footnote | none | CORRECTLY EXCLUDED (0 non-null in RISKBEH rows of either file; any footnote stops the run) |
| totalpopulation, totalpop18plus | none | CORRECTLY EXCLUDED (context, not a denominator; the dimensions carry population) |
| geolocation | none | CORRECTLY EXCLUDED |

- No gold column lacks a bronze source.
- The names differ from the structure doc's proposal (`_ci_lower`/`_ci_upper` rather than `_ci_low`/`_ci_high`, and a wide layout rather than `prevalence_type`). Both are shared PLACES decisions already reviewed in `chronic_conditions` and `prevention_services`, not losses.

**Contract prose fidelity** (against the structure doc, the Socrata metadata JSON and CDC's measure page). Most claims check out:
- BRFSS years per measure. The metadata says "2023 BRFSS data for 35 measures and 2022 BRFSS data for 5 measures (... and short sleep duration)", and CDC's SLEEP note says "This measure is part of the rotating core and is administered in even years".
- The model inputs. County metadata: "Census Bureau 2023 county population estimate data".
- The program-evaluation caution: "users are cautioned against using these estimates for program or policy evaluations".
- 2,784 of 2,796 tracts, and the 12 special-use / water GEOIDs.
- No suppression, the percent scale, and no state row.
- "31 of 636 county figures" outside their tracts' range (reproduced below).
- `limitations` and `usage` both say "estimate".
- The `year` description does not trigger Data Talk's ACS period wording. Executed against `src/mcp/planning.py`: `_OVERLAP` False and `_N_YEAR` False on the year description, and no "N-Year Estimates" in `source`.

**One contradiction** (Fix 1): the "cover different adults" / "denominators differ by measure" text. The bronze doc gives each RISKBEH measure name as "... among adults" ("Binge drinking among adults", "Current cigarette smoking among adults", "No leisure-time physical activity among adults", "Short sleep duration among adults"), and CDC's page lists "Population: All Adults" for all four. A second, CDC-refuted clause in the age-adjusted description is Fix 2.

## Value-Level Spot Checks

**Full reconciliation** of all rows, not a sample. RISKBEH bronze rows were joined to gold on (geography, year, measure) with a full outer join:

```
unmatched gold: 0  unmatched bronze: 0
level mismatch: 0
pct_adults <- data_value: mismatches 0, rows 11772
pct_adults_ci_lower <- low_confidence_limit: mismatches 0, rows 11772
pct_adults_ci_upper <- high_confidence_limit: mismatches 0, rows 11772
age-adj unmatched gold: 0 unmatched bronze: 0
pct_adults_age_adjusted <- aa: mismatches 0, rows 636
pct_adults_age_adjusted_ci_lower <- aa_lo: mismatches 0, rows 636
pct_adults_age_adjusted_ci_upper <- aa_hi: mismatches 0, rows 636
tract rows with any age-adjusted: 0
county rows w/ tract: 0
geo lengths: [('county', [5]), ('tract', [11])]
```

**Extreme rows** (global max/min of every metric). Bronze is quoted from the CSVs: tract file columns `year,...,countyname,countyfips,locationname,...,data_value_type,data_value,fn_sym,fn,low,high,totalpopulation,totalpop18plus,...`.

| Metric extreme | Bronze line (key fields) | Expected | Gold | Verdict |
|---|---|---|---|---|
| pct_adults MAX, pct_adults_ci_upper MAX | `"2023","GA","Georgia","Bibb","13021","13021011500","BRFSS","Health Risk Behaviors","No leisure-time physical activity among adults","%","Crude prevalence","59.1",,,"53.4","65.0","1010","721",...,"LPA","CrdPrv"` | 0.591 / 0.534 / 0.650 | 0.591 / 0.534 / 0.65 | MATCH |
| pct_adults MIN, ci_lower MIN, ci_upper MIN (tie) | `"2023","GA","Georgia","Fulton","13121","13121009001",...,"Current cigarette smoking among adults","%","Crude prevalence","4.3",,,"3.4","5.5","2611","2271",...,"CSMOKING","CrdPrv"` | 0.043 / 0.034 / 0.055 | 0.043 / 0.034 / 0.055 | MATCH |
| ci_upper MIN (other tie) | `"2023",...,"13121009804",...,"Current cigarette smoking among adults","%","Crude prevalence","4.4",,,"3.6","5.5",...,"CSMOKING"` | 0.044 / 0.036 / 0.055 | 0.044 / 0.036 / 0.055 | MATCH |
| pct_adults_ci_lower MAX | `"2022","GA","Georgia","Fulton","13121","13121006802",...,"Short sleep duration among adults","%","Crude prevalence","58.2",,,"53.6","62.4","1384","663",...,"SLEEP","CrdPrv"` | 0.582 / 0.536 / 0.624, year 2022 | 0.582 / 0.536 / 0.624, year 2022 | MATCH |
| age-adjusted MAX, aa ci_upper MAX | county file: `"2022","GA","Georgia","Hancock",...,"Short sleep duration among adults","%","Age-adjusted prevalence","48.1",,,"40.4","55.7","8676","7419","13141",...,"AgeAdjPrv"` (crude row `"45.9",,,"38.3","53.5"`) | aa 0.481 / 0.404 / 0.557; crude 0.459 / 0.383 / 0.535 on the same row | same | MATCH |
| age-adjusted MIN, aa ci_lower MIN, aa ci_upper MIN | `"2023","GA","Georgia","Forsyth",...,"Current cigarette smoking among adults","%","Age-adjusted prevalence","8.8",,,"6.7","11.1","272887","203939","13117",...,"AgeAdjPrv"` (crude `"9.2",,,"7.0","11.6"`) | aa 0.088 / 0.067 / 0.111; crude 0.092 / 0.070 / 0.116 | same | MATCH |
| aa ci_lower MAX | `"2022","GA","Georgia","Muscogee",...,"Short sleep duration among adults","%","Age-adjusted prevalence","44.2",,,"41.8","46.5","201877","151740","13215",...` (crude `"43.9",,,"41.5","46.2"`) | aa 0.442 / 0.418 / 0.465; crude 0.439 / 0.415 / 0.462 | same | MATCH |

**Per-measure extremes**, the outliers most likely to hide a column swap. All are real model output, preserved as published:

| Trace | Bronze | Gold | Verdict |
|---|---|---|---|
| binge_drinking tract max | `"2023",...,"Chattahoochee","13053","13053020201",...,"Binge drinking among adults","%","Crude prevalence","27.5",,,"22.9","32.7","2183","2017",...,"BINGE"` (Fort Moore area, 92% adults) | 0.275 / 0.229 / 0.327 | MATCH |
| binge_drinking tract min | `"2023",...,"Fulton","13121","13121003700",...,"Crude prevalence","4.9",,,"4.1","5.9","191","178",...,"BINGE"` (a 191-resident tract) | 0.049 / 0.041 / 0.059 | MATCH |
| binge_drinking county max | `"2023","GA","Georgia","Chattahoochee",...,"Crude prevalence","20.6",,,"17.0","24.4","8661","6690","13053",...,"BINGE","CrdPrv"`; age-adj. `"16.0",,,"13.1","19.2"` | 0.206 / 0.17 / 0.244; aa 0.16 / 0.131 / 0.192 | MATCH (young military population: crude above age-adjusted, as expected) |
| binge_drinking county min / LPA county max | Randolph `"BINGE","CrdPrv"` `"9.5",,,"7.6","11.6"` (aa `"12.0",,,"9.6","14.6"`); `"LPA","CrdPrv"` `"42.6",,,"36.3","48.7"` (aa `"39.5",,,"33.4","45.4"`) | binge 0.095 / 0.076 / 0.116, aa 0.12 / 0.096 / 0.146; LPA 0.426 / 0.363 / 0.487, aa 0.395 / 0.334 / 0.454 | MATCH |
| current_cigarette_smoking tract max | `"2023",...,"Muscogee","13215","13215010606",...,"Crude prevalence","46.1",,,"41.3","51.3","1715","1643",...,"CSMOKING"` | 0.461 / 0.413 / 0.513 | MATCH |
| current_cigarette_smoking county max (tie) | Macon (13193) `"22.7",,,"19.1","26.4"` (aa `"23.2",,,"19.4","27.0"`); Telfair (13271) 0.227 | 0.227 / 0.191 / 0.264; aa 0.232 / 0.194 / 0.27 | MATCH |
| no_leisure_time_physical_activity county min | Oconee `"LPA","CrdPrv"` `"18.3",,,"15.6","21.1"` (aa `"17.3",,,"14.7","19.9"`) | 0.183 / 0.156 / 0.211; aa 0.173 / 0.147 / 0.199 | MATCH |
| short_sleep_duration tract min | `"2022",...,"DeKalb","13089","13089021213",...,"Short sleep duration among adults","%","Crude prevalence","25.3",,,"21.9","29.0",...,"SLEEP"` | 0.253 / 0.219 / 0.29, year 2022 | MATCH |

**Ordinary traces** (all columns, one county and one tract; there is one era):

- **County: Talbot (13263), all 8 bronze rows.** Each row lists crude, then age-adjusted, with intervals:

  | Measure | Bronze crude | Bronze age-adjusted | Gold crude | Gold age-adjusted |
  |---|---|---|---|---|
  | BINGE | 10.5 (8.4, 12.8) | 13.4 (10.7, 16.3) | 0.105 (0.084, 0.128) | 0.134 (0.107, 0.163) |
  | CSMOKING | 18.7 (15.7, 21.8) | 19.5 (16.6, 23.0) | 0.187 (0.157, 0.218) | 0.195 (0.166, 0.23) |
  | LPA | 37.7 (31.7, 43.7) | 34.5 (29.2, 40.5) | 0.377 (0.317, 0.437) | 0.345 (0.292, 0.405) |
  | SLEEP (2022) | 40.0 (32.8, 47.6) | 42.5 (35.0, 50.1) | 0.4 (0.328, 0.476) | 0.425 (0.35, 0.501) |

  All 4 gold rows MATCH. Crude and age-adjusted are never swapped, and the years are 2023/2023/2023/2022 as in bronze.
- **Tract: 13121000100 (Fulton), all 4 bronze rows.**
  - BINGE `"19.9",,,"17.1","23.1"` becomes 0.199 / 0.171 / 0.231.
  - CSMOKING `"6.8",,,"5.3","8.5"` becomes 0.068 / 0.053 / 0.085.
  - LPA `"12.6",,,"10.6","15.0"` becomes 0.126 / 0.106 / 0.15.
  - SLEEP (2022) `"33.9",,,"30.2","37.8"` becomes 0.339 / 0.302 / 0.378, year 2022.
  - The age-adjusted trio is NULL. MATCH.

**4c sentinel year attribution: PASS.** The only year literals in transform.py are the `EXPECTED_MEASURES` pins and the `EXPECTED_ROWS_BY_YEAR` keys. Gold `year` is the bronze row's `year` cast to Int32 (`read_release`), and the pins are compared to every bronze row (`_check_measure_pins`) and to the shared vocabulary (`check_measure_pins`). The full join on year matched every row.

**4d aggregate rows.** Nothing is derived: there is no state row, and county rows come from the county file. I ran the feasibility variant as each county estimate against its own tracts:
- County crude against the 2020-population-weighted mean of its tracts: correlation 0.98 (short sleep) to 0.996 (LPA), median absolute difference 0.2 to 0.5 points.
- 31 of 636 county estimates lie outside their tracts' min-max. All are in counties with 1 or 2 tracts (15 one-tract, 16 two-tract). By measure: binge 11, sleep 8, smoking 6, LPA 6.
- The largest gap is 2.2 points: Clay County (13061, one tract), short sleep. County file: `"2022","GA","Georgia","Clay",...,"Short sleep duration among adults","%","Crude prevalence","40.0",,,"32.7","48.1"`. Its only tract: `"2022",...,"13061960300",...,"Crude prevalence","42.2",,,"35.0","50.2"`.
- Gold reproduces bronze on both sides, so these gaps come from CDC's separate county and tract model runs, not from the transform. `limitations` and `usage` already state this ("compare a tract with its county only with both intervals in view"). There is no swap or garbling.

**4e dedup tie-break: N/A.** There is one release and no overlapping files. The reader stops on any duplicate geography × measure × value type, and `grain_uniqueness` passes.

**4f suppression: N/A.** There are 0 non-null footnotes in the RISKBEH rows of either file, and no NULL or non-numeric value.

## Validation Cross-Read

- **`_validation.json`:** passed, summary `{'pass': 22, 'fail': 0, 'warning': 0}`. `contract_parquet_schema` ("All 4 parquet file(s) match the contract"), `contract_quality_sql` ("All 17 contract quality checks pass"), `grain_uniqueness` and `foreign_keys` ("county_fips -> counties: all 159 keys resolve", "tract_geoid -> tracts: all 2784 keys resolve") all pass. `geography_nulling` and `disclosure_control` each appear twice, once per detail level, and both pass.
- **`schema_hash`:** `39cacbc1bc865d42a472e127378901e655a05a65677de41aa94715e2a2e022e5`, `version` 1.0.0.
- **5b §4b masking audit: PASS.** There is no `_null_*` helper and no `masked_values` section. Every bronze estimate and bound is in 0-100, and the reader stops otherwise (`_cast_values`). Nothing to audit.
- **5c §15b coverage: PASS.** The contract carries:
  - both estimate-inside-its-interval checks;
  - the age-adjusted trio present on every county row and NULL on every tract row;
  - the crude trio non-NULL on every row;
  - exactly one geography key per row (no state row);
  - the BRFSS year per measure;
  - the full county grid (159 × 4) and the full tract grid (2,784 × 4, none of the 12 special-use tracts);
  - year >= 2000.

  The four behaviors are independent events: none is a subset, complement or partition of another. So no further cross-column invariant exists.
- **5d v1 parity: N/A — no v1 baseline.** Output:

```
v1 entry: None
DIFFERS from v1
  v1:  None
  now: 77863183563f03e52ecf7423b1347973baa4cef41c2562843227598cac2d90be
```

  The "DIFFERS" line is an artifact of comparing against a missing entry. `docs/rebuild/v1-baseline.yaml` has no `health/` topic.
- **Data Talk period wording: does not fire.** `overlapping_period_years` returns None, because neither the `year` description nor `source` matches the N-year/overlap patterns. `example_queries` is overridden with by-measure queries, so the derived `year = 2023` example, which would drop short_sleep_duration, is not served. This was Judgment Call 3 in the prevention_services review, and it is resolved here.

## Cross-Era Consistency

- **Eras.** There is one era (the 2025 release) and no overlap years. The two `year` partitions hold different measures: 2022 has short_sleep_duration, 2023 the other three. So year-over-year level continuity (3d) does not apply: each measure has one year, as `year_meaning` and `usage` state.
- **Cross-year NULL sweep: PASS.** No column is ~100% NULL in one year only. The three age-adjusted columns are 94.6% NULL in both years (2,784 of 2,943 and 8,352 of 8,829), which is exactly the tract rows. On county rows the only NULL column is `tract_geoid` (636). On tract rows only `county_fips` and the three age-adjusted columns are NULL (11,136 each). This is structural and documented by `null_meaning`.
- **Crude against age-adjusted by measure** (manifest `age_adjustment_direction`, county rows, age-adjusted minus crude). The pairs are bronze-exact (Talbot above), so there is no swap:

  | Measure | Median age-adj. − crude | Counties above / below |
  |---|---|---|
  | binge_drinking | +0.014 | 149 / 9 |
  | short_sleep_duration | +0.010 | 149 / 8 |
  | current_cigarette_smoking | +0.004 | 128 / 19 |
  | no_leisure_time_physical_activity | −0.012 | 10 / 143 |

  The directions support the "older" sentence's claims (lower crude binge, smoking and short sleep, higher crude inactivity), but not its stated reason for smoking and sleep (Fix 2).

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | The exact column set per file is asserted (`EXPECTED_COLUMNS`); a change stops the run |
| Era routing | PASS | One era. The level comes from the file (tract file to `tract_geoid`, county file to `county_fips`); GEOID lengths 11/5 verified |
| Filter logic logged + justified | PASS | `other_places_category` 111,671 and `age_adjusted_row_pivoted_into_crude_row` 636 recorded per year; bronze = gold + filtered |
| Normalization map completeness | PASS | 4/4 measureids mapped with `replace_strict`; pins checked against every row and against the topic's `EXPECTED_MEASURES` |
| `strict=False` casts | PASS | `_cast_values` casts with strict=False, then stops the run on any NULL, non-numeric or off-scale value |
| Dedup keys + tie-break | PASS | A no-op by construction (duplicate guard); `assert_no_natural_key_collisions` and `grain_uniqueness` pass |
| Year extraction | PASS | The row-level bronze `year`; pins are only checked |
| §4b masks (5b) | N/A | None needed |
| Crude/age-adjusted pivot | PASS | Anti-join guard on unpaired county rows; 636 pairs, 0 value mismatches |
| Pinned row counts | PASS | `check_gold` asserts tract 11,136 / county 636 and 2,943 / 8,829 by year, matching the structure doc's RISKBEH counts |
| Shared prose fit for the category | FLAG | "cover different adults" in the shared `_places.py` prose (Fix 1); the RISKBEH age-adjustment reason (Fix 2) |

## Required Fixes

### Fix 1: Shared PLACES prose says the risk-behavior measures "cover different adults"; all four cover all adults 18+
- **Severity**: MEDIUM
- **Issue**: Three served texts say the measures cover different adults and that denominators differ by measure. Data Talk, MCP `describe_dataset` and the REST schema all ground on them. For RISKBEH this is false: every measure is a share of all adults 18 and older, so the denominators are the same. The text even contradicts itself, because the parenthesis `_population_text` inserts says the opposite. The three texts:
  - (a) `limitations`: "each covers its own adults (every measure counts adults 18 and older), so denominators differ by measure."
  - (b) `non_additive[0].reason` for `measure`: "the measures also cover different adults (every measure counts adults 18 and older)."
  - (c) `measure` description: "measures never add (one adult can count in several, and they cover different adults)."

  The measures still never add, but only because one adult can count in several measures and because each measure is a separate estimate.
- **Evidence**:
  - The bronze structure doc gives the RISKBEH measure names as "BINGE (Binge drinking among adults)", "CSMOKING (Current cigarette smoking among adults)", "LPA (No leisure-time physical activity among adults; Physical Inactivity)" and "SLEEP (Short sleep duration among adults)". The bronze rows carry the same labels (executed).
  - CDC's measure-definitions page lists "Population / All Adults" under each of the four measures.
  - Executed: `_population_text('RISKBEH')` returns `every measure counts adults 18 and older` (no narrower measure). The same holds for SOCLNEED, DISABLT and HLTHSTAT. Only HLTHOUT (high_cholesterol, all_teeth_lost) and PREVENT (four measures) have narrower groups, and for them the sentence is true.
  - The sibling `contracts/health/health_related_social_needs.odcs.yaml` carries the same "denominators differ by measure" / "cover different adults" text.
- **Location**: `src/etl/health/cdc_places/_places.py`: `limitations()` ("each covers its own adults ... so denominators differ by measure"), `non_additive()` ("the measures also cover different adults (...)"), `_measure_description()` ("and they cover different adults"). This module is shared with `chronic_conditions`, `prevention_services` and `health_related_social_needs`.
- **Suggested fix**: Make the three clauses depend on whether the category has a narrower-population measure, for example a helper `_has_narrow_population(category_id)` = `any(m.population != ADULTS for m in measures_in(category_id))`.
  - **When it has one,** keep today's text byte-identical, so the `chronic_conditions` and `prevention_services` contracts do not change.
  - **When it has none,** use these wordings:
    - (a) `limitations`: "Measures never add up: each is a different estimate and one adult can count in several (every measure is a share of all adults 18 and older)."
    - (b) `non_additive` reason: "Each measure is a different estimate, and one adult can count in several (an adult can both smoke and binge drink), so shares summed across measures count people more than once and are not the share with any of them. There is no total: pick one measure."
    - (c) `measure` description: "measures never add (one adult can count in several)."
  - **Verification:**
    - Prove that HLTHOUT and PREVENT are unchanged, by string-comparing `limitations` / `non_additive` / `column_specs` output before and after, or by regenerating their contracts in a shadow.
    - Then re-run this transform.
    - Re-run `health_related_social_needs` too: it has the same defect and is being built from the same module.
  - **Sequencing:** do not edit `_places.py` while the Codex or Kimi review of this topic or of the sibling is still running.

### Fix 2: RISKBEH age-adjustment sentence says smoking and short sleep are "more common among younger adults"
- **Severity**: LOW
- **Issue**: The `pct_adults_age_adjusted` description reads: "a county with more older adults shows a lower crude share of binge drinking, smoking and short sleep, which are more common among younger adults, and a higher one of physical inactivity". The directions are right (manifest `age_adjustment_direction`). The stated reason holds for binge drinking but not for smoking or short sleep. Both peak in middle age and are lowest among the youngest and the oldest adults, so the shared reason misstates how these behaviors vary with age. A narrator grounding on it could tell users that smoking is most common among young adults.
- **Evidence**:
  - Contract `pct_adults_age_adjusted` description, quoted above.
  - CDC, "Burden of Cigarette Use in the U.S.": current cigarette smoking by age "18–24 5.3%, 25–44 12.6%, 45–64 14.9%, ≥65 8.3%".
  - CDC Preventing Chronic Disease 2023 (BRFSS 2020), short sleep crude prevalence: "18–24 29.8, 25–44 36.4, 45–64 34.5, ≥65 26.0".
  - CDC's PLACES binge page: higher prevalence "among ... younger adults", so binge drinking is correct as written.
  - Gold directions: smoking age-adjusted above crude in 128 of 159 counties (median +0.004), sleep in 149 (+0.010).
- **Location**: `src/etl/health/cdc_places/_places.py`, `CATEGORY_PROSE["RISKBEH"].older` (used only by this topic)
- **Suggested fix**: "a lower crude share of binge drinking, smoking and short sleep, which are least common among adults 65 and older, and a higher one of physical inactivity". Re-run the transform. This is prose only: it sits outside `schema_hash`, so there is no version bump.

## Notes

- `schema_hash` `39cacbc1bc865d42a472e127378901e655a05a65677de41aa94715e2a2e022e5`; contract `version` 1.0.0; gold sha256 `77863183563f03e52ecf7423b1347973baa4cef41c2562843227598cac2d90be`.
- Validation: 22 pass, 0 fail, 0 warning. Manifest: 0 read-loss events, 0 masks, 0 unmapped.
- **Why Fix 1 is a Required Fix, not a judgment call.** The text is a factual contradiction that the structure doc's measure names and CDC's "Population: All Adults" both refute. It is served (`non_additive` reaches REST, MCP and the Data Talk narrator). The fix is mechanical and can leave the two reviewed siblings' text byte-identical. The only cost is sequencing: the shared module, and the concurrently built `health_related_social_needs`, which needs the same fix.
- No health topic is approved or served yet. Neither fix changes a gold value, and both sit outside `schema_hash`.
- **Not flagged.** The `purpose` opens "Model-based estimates of how many adults binge drink ..." but immediately defines the figure as "the crude share of adults"; `limitations` says "CDC publishes no counts of adults". I consider the wording clear enough and did not flag it.
- **Small tracts.** Some extreme tract values sit on very small tracts: binge min in tract 13121003700 (191 residents) and the short-sleep max in 13121006802 (1,384 residents, 663 adults). These are model output with intervals as published, and gold matches bronze.
- **Method.** Bronze was read with lazy scans filtered on `categoryid == 'RISKBEH'`. No project file other than this report was written.
- **Risk hypotheses:**
  1. Asian/PI conflation: N/A (no demographic column).
  2. Rename typo: PASS (NULL sweep, one era).
  3. Sentinel year: PASS (year comes from the bronze row; pins only checked).
  4. Derived aggregates: N/A (none derived; the county-against-tract screen shows no swaps).
  5. Dedup tie-break: N/A.
  6. Mutual exclusivity: N/A.
  7. Semantic mapping: PASS (4/4 checked against CDC's names and measure definitions).

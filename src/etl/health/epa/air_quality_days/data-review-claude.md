# Data Review: air_quality_days

**Date**: 2026-10-28
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Gold is accurate. All 822 Georgia county-year rows match bronze cell for cell on all 15 published columns, and the derived numerator and key metric match their recomputation exactly (max abs diff 0.0). All 36 county name -> FIPS mappings are correct, checked against sources independent of the counties dimension: 31 against EPA's own state + county codes and 5 against Census ACS bronze. The only Required Fix is LOW. The served `limitations` lists the years counties drop out as "2009, 2017-2018 and 2025", which leaves out 2003, when Cherokee dropped out. There are two LOW judgment calls: Data Talk's binomial comparisons treat unhealthy days as independent when they come in episodes, and Georgia's only hazardous day was a single PM10 reading at one monitor. v1 parity: N/A (no v1 baseline; the health domain postdates v1).

## Manifest Verification

Preconditions: transform mtime 2026-10-28T04:35:48Z, manifest `generated_at` 04:36:00Z, `_validation.json` 04:36:40Z. Artifacts are FRESH and validation `passed: true`. No `read_loss`, `masked_values` or `reclassified` section, so there are zero events. I confirmed independently that the raw CSV line count minus the header equals the parsed rows in all 26 files (for example, 2000 has 1104 = 1104 and 2025 has 985 = 985).

| column | entries | bronze seen | unmapped | status |
|---|---|---|---|---|
| county_fips | 36 | 36 | 0 | PASS |

`gold_values_produced` (36 FIPS) is the full FK domain. The contract declares no enum for it: it is an FK to `counties`, and the validator's `foreign_keys` check found "all 36 keys resolve".

**Full map review (county name -> FIPS). Every entry is correct:**

The independent check used EPA's `State Code` + `County Code` in its daily AQI files for 2017 and 2023, fetched for this review. Those files are not in bronze. Result: 31 names checked, `disagreements: {}`. The 5 names absent from those years (Cherokee, Fayette, Spalding, Walton, Wilkinson) and DeKalb were checked against `data/bronze/census/acs/children_of_immigrants/acs5_2020_counties_b1.json`. That file has "Cherokee County, Georgia 13057", "DeKalb County, Georgia 13089", "Fayette County, Georgia 13113", "Spalding County, Georgia 13255", "Walton County, Georgia 13297" and "Wilkinson County, Georgia 13319".

| bronze | gold | correct? |
|---|---|---|
| Bibb | 13021 | yes (EPA) |
| Charlton | 13049 | yes (EPA) |
| Chatham | 13051 | yes (EPA) |
| Chattooga | 13055 | yes (EPA) |
| Cherokee | 13057 | yes (ACS) |
| Clarke | 13059 | yes (EPA) |
| Clayton | 13063 | yes (EPA) |
| Cobb | 13067 | yes (EPA) |
| Coffee | 13069 | yes (EPA) |
| Columbia | 13073 | yes (EPA) |
| Coweta | 13077 | yes (EPA) |
| Dawson | 13085 | yes (EPA) |
| DeKalb | 13089 | yes (EPA, ACS) |
| Dougherty | 13095 | yes (EPA) |
| Douglas | 13097 | yes (EPA) |
| Fayette | 13113 | yes (ACS) |
| Floyd | 13115 | yes (EPA) |
| Fulton | 13121 | yes (EPA) |
| Glynn | 13127 | yes (EPA) |
| Gwinnett | 13135 | yes (EPA) |
| Hall | 13139 | yes (EPA) |
| Henry | 13151 | yes (EPA) |
| Houston | 13153 | yes (EPA) |
| Lowndes | 13185 | yes (EPA) |
| Murray | 13213 | yes (EPA) |
| Muscogee | 13215 | yes (EPA) |
| Paulding | 13223 | yes (EPA) |
| Pike | 13231 | yes (EPA) |
| Richmond | 13245 | yes (EPA) |
| Rockdale | 13247 | yes (EPA) |
| Spalding | 13255 | yes (ACS) |
| Sumter | 13261 | yes (EPA) |
| Walker | 13295 | yes (EPA) |
| Walton | 13297 | yes (ACS) |
| Washington | 13303 | yes (EPA) |
| Wilkinson | 13319 | yes (ACS) |

The same 36 names appear in `bronze_values_seen` and in the structure doc's county list. No county was documented but never encountered.

- **2e Asian/PI conflation**: N/A. There is no `demographic` column (validator: "No demographic column (skipped)").
- **2f Mutual exclusivity**: N/A. There is no demographic column.

**Row-count reconciliation** (manifest `row_counts`; filter reason `state_not_georgia`):

| year | bronze (national) | filtered | gold |
|---|---|---|---|
| 2000 | 1104 | 1071 | 33 |
| 2001 | 1121 | 1088 | 33 |
| 2002 | 1129 | 1095 | 34 |
| 2003 | 1136 | 1103 | 33 |
| 2004 | 1121 | 1088 | 33 |
| 2005-2008 | 1114 / 1091 / 1082 / 1077 | 1079 / 1056 / 1047 / 1042 | 35 each |
| 2009-2016 | 1077 ... 1030 | 1045 ... 998 | 32 each |
| 2017 | 1029 | 998 | 31 |
| 2018-2024 | 1021 ... 997 | 992 ... 968 | 29 each |
| 2025 | 985 | 959 | 26 |
| **total** | **27,464** | **26,642** | **822** |

bronze − filtered = gold in all 26 years (reconcile failures: `[]`). The per-year Georgia counts equal the structure doc's ("2000 33, 2001 33, 2002 34, 2003 33, 2004 33, 2005–2008 35, 2009–2016 32, 2017 31, 2018–2024 29, 2025 26"). The actual parquet row sum is 822, equal to manifest `total_gold`. All 26 expected years are present (`year_gaps: []`).

## Column Coverage

| bronze column | gold column | status |
|---|---|---|
| State | (filter `== "Georgia"`) | CORRECTLY EXCLUDED (not_in_gold) |
| County | county_fips | MAPPED (name -> FIPS) |
| Year | year | MAPPED (asserted equal to file year) |
| Days with AQI | num_days_with_aqi | MAPPED |
| Good Days | num_days_good | MAPPED |
| Moderate Days | num_days_moderate | MAPPED |
| Unhealthy for Sensitive Groups Days | num_days_unhealthy_for_sensitive_groups | MAPPED |
| Unhealthy Days | num_days_unhealthy | MAPPED |
| Very Unhealthy Days | num_days_very_unhealthy | MAPPED |
| Hazardous Days | num_days_hazardous | MAPPED |
| Max AQI | max_aqi | MAPPED |
| 90th Percentile AQI | aqi_90th_percentile | MAPPED |
| Median AQI | median_aqi | MAPPED |
| Days CO | num_days_main_pollutant_co | MAPPED |
| Days NO2 | num_days_main_pollutant_no2 | MAPPED |
| Days Ozone | num_days_main_pollutant_ozone | MAPPED |
| Days PM2.5 | num_days_main_pollutant_pm25 | MAPPED |
| Days PM10 | num_days_main_pollutant_pm10 | MAPPED |
| (derived) | num_days_unhealthy_for_sensitive_groups_or_above | DERIVED: USG + Unhealthy + Very Unhealthy + Hazardous |
| (derived) | pct_days_unhealthy_for_sensitive_groups_or_above | DERIVED: numerator / Days with AQI |
| (domain key) | tract_geoid | always NULL (822 of 822), health key shape |

`METRIC_RENAMES` has no typos: every pair was confirmed by the cell-level comparison below, with 0 mismatches in each column. `_check_header` requires the exact 18-column header and rejects unknown columns. Gold invents no data.

**Contract prose fidelity.** The served text agrees with bronze and with EPA's documentation on the following:
- Year range 2000-2025, 26-35 counties a year, 36 in total.
- `num_days_with_aqi` 11-366.
- The category ranges (0-50, 51-100, 101-150, 151-200, 201-300, 301+).
- Max AQI 357 at Richmond 2017 as the only hazardous day.
- No suppression and no NULLs.
- "as of 2026-06-25".
- The March-October ozone season. Six of the seven ozone-only counties in EPA's 2017 daily file run 2017-03-01 to 2017-10-31; Pike runs year-round.

The structure doc left one limitations claim unverified ("Whether earlier years' AQI values are recomputed with the current breakpoints ... unverified"): "EPA computes every year with the current AQI breakpoints". EPA's AirData FAQ confirms it: "Yes, every AQI summary from AirData is based on the current AQI breakpoints, regardless of year" (https://www.epa.gov/outdoor-air-quality-data/do-all-aqi-plots-use-most-current-aqi-breakpoints-regardless-which-year). That claim passes. One contradiction was found: the drop-out years (Fix 1).

## Value-Level Spot Checks

**Full coverage first.** Every Georgia row was re-read straight from the zips, keyed by (year, FIPS) and outer-joined to gold. Result: "only in bronze: 0, only in gold: 0". Cell mismatches were 0 in every one of the 15 columns. Numerator mismatches were 0. The key metric max abs diff was 0.0.

Header (all files): `"State","County","Year","Days with AQI","Good Days","Moderate Days","Unhealthy for Sensitive Groups Days","Unhealthy Days","Very Unhealthy Days","Hazardous Days","Max AQI","90th Percentile AQI","Median AQI","Days CO","Days NO2","Days Ozone","Days PM2.5","Days PM10"`

**4a Extreme-row traces (global max and min of every metric):**

| metric (extreme) | bronze file:line | bronze row | gold | verdict |
|---|---|---|---|---|
| key metric MAX 0.2414 | 2000.csv:224 | `"Georgia","Murray",2000,232,72,104,47,9,0,0,185,126,67,0,0,209,23,0` | num 56 = 47+9+0+0; 56/232 = 0.241379 | MATCH |
| key metric MIN 0.0 | 2000.csv:203 | `"Georgia","Charlton",2000,104,48,56,0,0,0,0,88,65,52,0,0,0,104,0` | 0/104 = 0.0, max 88 | MATCH |
| numerator MAX 79; USG MAX 57 | 2000.csv:217 | `"Georgia","Fulton",2000,366,36,251,57,16,6,0,228,136,70,0,35,95,235,1` | num 79 = 57+16+6+0, pct 0.215847 | MATCH |
| days with AQI MAX 366; very unhealthy MAX 6 | 2000.csv:212 | `"Georgia","DeKalb",2000,366,26,272,49,13,6,0,233,133,70,0,8,100,258,0` | 366, VU 6, num 68 | MATCH |
| days with AQI MIN 11 | 2017.csv:213 | `"Georgia","Paulding",2017,11,10,1,0,0,0,0,58,49,28,0,0,0,11,0` | 11 days, pct 0.0 | MATCH (EPA daily file: 2017-01-01 to 2017-02-03, monitor closed) |
| good MAX 351 | 2020.csv:210 | `"Georgia","Pike",2020,354,351,3,0,0,0,0,64,44,33,0,0,354,0,0` | good 351 | MATCH |
| good MIN 3 | 2000.csv:222 | `"Georgia","Houston",2000,21,3,17,1,0,0,0,150,89,71,0,0,0,21,0` | good 3, pct 1/21; median 71 is the global max median | MATCH |
| moderate MAX 347 | 2012.csv:205 | `"Georgia","Floyd",2012,365,18,347,0,0,0,0,99,83,68,0,0,0,365,0` | moderate 347 | MATCH |
| moderate MIN 0; median MIN 12 | 2001.csv:207 | `"Georgia","Chattooga",2001,56,56,0,0,0,0,0,49,30,12,0,0,0,0,56` | moderate 0, median 12.0 | MATCH |
| unhealthy MAX 16 | 2000.csv:202 | `"Georgia","Bibb",2000,285,79,152,36,16,2,0,229,129,64,0,0,198,87,0` | unhealthy 16 | MATCH |
| hazardous MAX 1; max AQI MAX 357 | 2017.csv:215 | `"Georgia","Richmond",2017,364,198,165,0,0,0,1,357,63,48,0,0,93,266,5` | hazardous 1, max 357.0, pct 1/364 | MATCH (see Judgment Call 2) |
| max AQI MIN 35 | 2004.csv:230 | `"Georgia","Spalding",2004,57,57,0,0,0,0,0,35,31,17,0,0,0,0,57` | max 35.0 | MATCH |
| 90th pct MAX 140 | 2000.csv:221 | `"Georgia","Henry",2000,243,127,66,29,16,5,0,235,140,49,0,0,243,0,0` | p90 140.0 | MATCH |
| 90th pct MIN 27 | 2002.csv:203 | `"Georgia","Chattooga",2002,51,51,0,0,0,0,0,38,27,15,0,0,0,0,51` | p90 27.0 | MATCH |
| CO MAX 6 | 2003.csv:226 | `"Georgia","Paulding",2003,365,152,195,18,0,0,0,150,87,53,6,42,97,220,0` | CO 6 | MATCH |
| NO2 MAX 128 | 2007.csv:220 | `"Georgia","Rockdale",2007,364,264,73,18,8,1,0,207,93,36,0,128,236,0,0` | NO2 128 | MATCH |
| ozone MAX 363 | 2004.csv:227 | `"Georgia","Pike",2004,363,286,66,10,1,0,0,161,67,38,0,0,363,0,0` | ozone 363 | MATCH |
| PM2.5 MAX 366 | 2020.csv:198 | `"Georgia","Dougherty",2020,366,194,170,2,0,0,0,114,65,49,0,0,0,366,0` | PM2.5 366 | MATCH |
| PM2.5 MIN 0 | 2000.csv:205 | `"Georgia","Chattooga",2000,40,39,1,0,0,0,0,69,37,19,0,0,0,0,40` | PM2.5 0, PM10 40 | MATCH |
| PM10 MAX 113 | 2001.csv:206 | `"Georgia","Chatham",2001,365,250,111,3,1,0,0,160,70,36,0,0,137,115,113` | PM10 113 | MATCH |

**4b Ordinary traces (single era 2000-2025, one early and one late):**
- 2017.csv:204 `"Georgia","Fulton",2017,365,123,236,6,0,0,0,136,71,55,0,7,71,287,0` gives gold 13121/2017: days 365, good 123, moderate 236, USG 6, max 136.0, p90 71.0, median 55.0, NO2 7, ozone 71, PM2.5 287, num 6, pct 0.016438. MATCH. EPA's daily file for Fulton 2017 reconciles independently: 365 days, max 136, 6 USG, NO2 7 days.
- 2025.csv:189 `"Georgia","Fulton",2025,365,198,163,4,0,0,0,129,64,49,0,15,111,239,0` gives gold: days 365, good 198, moderate 163, USG 4, max 129.0, p90 64.0, median 49.0, NO2 15, ozone 111, PM2.5 239, num 4, pct 0.010959. MATCH.
- Aggregate cross-check against EPA's 2023 daily file: 8,971 Georgia county-days with 91 above AQI 100. Gold 2023 sums are `num_days_with_aqi` 8,971 and numerator 91. Defining-parameter days are NO2 22, CO 1, ozone 3,000 and PM2.5 5,948, equal to the gold 2023 pollutant sums. MATCH.

**4c Sentinel year-attribution**: N/A. The year-bearing literals in transform.py are config and prose only. `year` comes from the `Year` column, asserted equal to the file year (`read_year`). The cell comparison confirms every row's year.

**4d Aggregate reconciliation**: N/A for derived geography rows (county rows only; the source has no state row and the transform builds none). The one derived figure, the numerator as the sum of four categories, reconciles on 822/822 rows.

**4e Dedup tie-break**: N/A. There are no overlap years (one national file per year), and bronze (Year, County) is unique among Georgia rows: 822 bronze rows join 1:1 to 822 gold rows.

**4f Suppression semantics**: N/A. A cast of all 27,464 national rows found "national non-int cells: {}", with no NULLs or markers in any metric or `Year` cell.

## Validation Cross-Read

`_validation.json`: passed, 20 pass / 0 fail / 0 warning. `contract_parquet_schema` ("All 26 parquet file(s) match the contract"), `contract_quality_sql` ("All 25 contract quality checks pass"), `grain_uniqueness` and `foreign_keys` ("county_fips -> counties: all 36 keys resolve") all pass. `null_rate_spikes` passes, so no warning work items.

- **schema_hash**: `a9ef0d9b29841d3d7561e0631a582c68b6cd0a71d53f5461a31879182619c177`
- **§4b masking audit**: PASS. There are no `_null_*` helpers in transform.py and no `masked_values` section. `note_source_invariants` hard-fails instead of masking, and its manifest note shows 0 violations on all five invariants. The documented extreme (Richmond 2017, 357) is guarded by `check_documented_extreme`. The AQI statistics carry `value_min: 0` and no max. Max AQI really does exceed 500 nationally (Inyo CA 2000: 11,880; El Paso TX 2025: 2,122), so the missing upper bound is correct.
- **§15b coverage judgment**: PASS. The authored checks cover:
  - both partitions of `num_days_with_aqi`;
  - the numerator as its four categories;
  - key metric = numerator / denominator;
  - days within the calendar year (leap-aware);
  - median <= p90 <= max;
  - max AQI against the highest non-empty category at all five breakpoints;
  - never-NULL, year >= 2000, county-only shape.

  I found no missing obvious invariant.
- **v1 parity**: N/A. No v1 baseline: `docs/rebuild/v1-baseline.yaml` has no `air_quality` entry (grep count 0), and the health domain postdates the v1 baseline.

## Cross-Era Consistency

There is a single era (identical 18-column header in all 26 files, enforced by `_check_header`). No overlap years.

**Cross-year NULL sweep**: no flags. No column is around 100% NULL in any year, and no column is NULL in every year except `tract_geoid`, which is excluded as an id column and always NULL by design.

**YoY continuity (Georgia aggregates)**: no jump above 10x anywhere.
- Total monitored county-days run smoothly from 6,771 to 9,856 (largest step 2007->2008, ×1.14, as continuous PM2.5 monitors arrive: median days 279->339).
- Mean max / p90 / median AQI move within ×0.78-1.22.
- The USG-or-worse county-day total swings (0.18x-3.79x) with known air-quality episodes: 2007 Georgia wildfires, 2011 drought summer, 2016 Southern Appalachian wildfires (×2.97), 2023 Canadian wildfire smoke (×3.79, 14 counties above 100 on 2023-07-18 in EPA's daily file). It falls with the long-run decline (pooled share 0.130 in 2000 to 0.0026 in 2025).

This is weather-driven, not publication artifacts: the denominators and AQI statistics stay steady in those same years.

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| Silent column drops | PASS | Exact header match plus unknown-column rejection per file |
| Era routing | PASS | One era; signature check guards the header |
| Filter logic logged + justified | PASS | `state_not_georgia` recorded per year; bronze = gold + filtered in all 26 years |
| Normalization map completeness | PASS | 36/36 names resolve; unresolved name raises before the guard |
| `strict=False` casts | PASS | None; all metric and Year casts are `strict=True`, plus an explicit no-NULL check |
| Dedup keys + tie-break | PASS | Collision guard then `(year, county_fips)` dedup; a no-op on this bronze |
| Year extraction | PASS | From `Year`, asserted equal to the file-name year |
| §4b masks (5b) | PASS | None needed; invariants hard-fail; extreme documented and guarded |

## Required Fixes

### Fix 1: Limitations lists the county drop-out years incompletely (omits 2003)
- **Severity**: LOW
- **Issue**: The served `limitations` says "monitors open and close (counties drop out in 2009, 2017-2018 and 2025)". Gold shows a fourth drop-out year, 2003: Cherokee's last year is 2002. Counties also join in 2002 and 2005, which the sentence leaves out. Data Talk and MCP serve this text as the description of the changing monitored set, so a user asking about 2002-2003 changes is told nothing changed then. Mitigation: only one county is affected, and the sentence is past the 500-character grounding prefix.
- **Evidence**: The structure doc's county list says "Cherokee (2000–2002)", "Coffee (2002–2025)" and "Columbia (2005–2024)" / "Walton (2005–2008)". From gold: drop-out years (last year + 1) are `[(2003, ['Cherokee']), (2009, ['Fayette', 'Spalding', 'Walton']), (2017, ['Wilkinson']), (2018, ['Paulding', 'Coweta']), (2025, ['Chattooga', 'Sumter', 'Columbia'])]`; join years are `[(2002, ['Coffee']), (2005, ['Walton', 'Columbia'])]`.
- **Location**: `LIMITATIONS` constant in transform.py (and the matching module-docstring line, which is not served).
- **Suggested fix**: Reword to "monitors open and close (counties join in 2002 and 2005 and drop out in 2003, 2009, 2017-2018 and 2025)". This is prose only, outside `schema_hash`, with no version bump. Re-run the transform to re-emit the contract.

## NEEDS_JUDGMENT

### Judgment Call 1: Data Talk's binomial group comparison treats unhealthy days as independent trials
- **Severity if confirmed**: LOW
- **Suspicion**: The key metric's `metric_component` numerator/denominator pair sends Data Talk's analysis to the binomial family. For group comparisons, `compare_binomial` uses Wilson intervals and Newcombe differences with no dispersion scale (`src/datatalk/analysis/stats.py` docstring: "per-group intervals are computed directly (Wilson score) and pairwise differences use the Newcombe score interval"). Only `trend_binomial` applies the quasi-binomial Pearson scale. AQI exceedance days are not independent: they come in multi-day episodes that hit several counties at once, so the comparison intervals are somewhat too narrow. This mirrors the health-domain YPLL precedent, where clumped units led Shane to drop `metric_component`.
- **Evidence available**: From EPA `daily_aqi_by_county_2023.zip` (fetched for this review; not in bronze):
  - 91 Georgia county-days above AQI 100 fall on only 32 distinct dates.
  - 44 of 91 have an adjacent exceedance day in the same county, against about 2% expected if days were independent at the 1.01% base rate.
  - 76 of 91 fall on dates when two or more counties exceeded.
  - Within-county lag-1 autocorrelation is 0.236, giving an approximate variance inflation (1+r)/(1-r) of 1.62, so intervals are about 1.27× too narrow.
  - In 2017 the effect is negligible (r = 0.052, inflation 1.11).

  The YPLL case was at least 5.6× too narrow, so this is far milder.
- **Why uncertain**: The effect is modest and varies by year. `metric_component` is the platform rule for a proportion key metric (§4c) and also drives MCP `aggregate(weighted_rate)` pooling, which is correct here. Dropping it would cost more than it buys. Whether a one-sentence caveat is wanted is Shane's call.
- **Location**: `LIMITATIONS` (and possibly the key metric `description`) in transform.py. No data change.
- **If confirmed, suggested fix**: Keep the `metric_component` pair. Add one limitations sentence such as "Unhealthy days come in episodes of consecutive days that often reach several counties at once, so they are not independent events; tests that treat each day separately overstate certainty." Recommendation: add the sentence; do not drop `metric_component`.

### Judgment Call 2: Georgia's only hazardous day is one PM10 reading at a single monitor
- **Severity if confirmed**: LOW
- **Suspicion**: The documented extreme (Richmond 2017, max AQI 357, the series' only hazardous day) is one 24-hour PM10 value at one monitor. Under the PM10 breakpoints (425-504 µg/m³ map to AQI 301-400), AQI 357 is about 470 µg/m³ on a January day in Augusta. The county's 90th percentile is 63 and its median 48. It is extreme but not provably impossible, and EPA still publishes it.
- **Evidence available**: Bronze 2017.csv:215 `"Georgia","Richmond",2017,364,198,165,0,0,0,1,357,63,48,0,0,93,266,5`. EPA daily file: `Richmond | 2017-01-25 | AQI 357 | Hazardous | Defining Parameter PM10 | Defining Site 13-245-0091 | Number of Sites Reporting 1`. The daily data reconciles with the annual row: 364 days, Good 198, Moderate 165, Hazardous 1, PM10 5 / PM2.5 266 / ozone 93 days.
- **Why uncertain**: §4b says to NULL only provably impossible values. A local dust or fire event at one monitor is conceivable, and AQS has not invalidated the value. The detail (pollutant, date, single monitor) comes from EPA's daily file, which is not in bronze.
- **Location**: `MAX_AQI_NOTE` and `check_documented_extreme` in transform.py.
- **If confirmed, suggested fix**: Recommendation: keep the value as published (the current treatment is correct). Optionally extend `MAX_AQI_NOTE` to say it was "a single 24-hour PM10 reading at one monitor on 25 January 2017 (EPA daily AQI file)", so a "worst air day" answer carries that context. Masking is not recommended.

## Notes

- Contract `schema_hash` `a9ef0d9b29841d3d7561e0631a582c68b6cd0a71d53f5461a31879182619c177`, version 1.0.0. Validation: 20 pass, 0 fail, 0 warning; 25 contract quality checks pass.
- Considered and not raised: a machine-readable `non_additive` metric entry (each pollutant count `with` the category counts; precedent: `health_insurance_by_citizenship`'s private/public coverage). The `usage` prose already says "never add a category count to a pollutant count". Because both column families come back on every full-row query, the declaration would attach a `non_additive_columns` advisory to nearly every MCP result. Adding a pollutant count to a category count gives a number nobody would compute by accident. Not recommended unless Shane wants it served.
- Minor, not a contradiction: "ozone-only monitors run in the March-October ozone season" holds for 6 of 7 ozone-only counties in 2017. Pike's ozone monitor runs year-round (2017-01-01 to 2017-12-30, 357 days).
- The low-coverage rows (Paulding 2017: 11 days, January-February only; Houston 2000: 21 days) are correct as published. The key metric `description` ("with few monitored days (as low as 11) it is noisy") and `limitations` cover them.
- EPA's median definition differs slightly from a plain sample median. For Richmond 2017, EPA publishes 48 where the daily values give 47.5. Gold correctly keeps EPA's published value.
- Evidence files used outside bronze, for verification only and not part of the pipeline: EPA `daily_aqi_by_county_2017.zip` and `daily_aqi_by_county_2023.zip` (AirData pre-generated files, "As of 2026-06-25"), downloaded to the review session's scratchpad.

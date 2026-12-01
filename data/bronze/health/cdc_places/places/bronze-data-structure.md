# places — Bronze Data Structure

## Overview

- Topic: places (shared bronze directory; `approved: false, retired: true` tombstone pattern)
- Source: cdc_places (CDC PLACES: Local Data for Better Health, 2025 release, data.cdc.gov Socrata)
- Feeds: the PLACES category topics `health/cdc_places/chronic_conditions`, `prevention_services`, `risk_behaviors`, `health_related_social_needs`, and (if wanted) `disability` and `health_status` (docs/health-data-sources.md B1). Gold topics read this directory; they have no bronze directory of their own.
- Files: 4 files (2 CSV data files + 2 Socrata metadata JSON), one release (2025), data years 2022 and 2023 (BRFSS survey year per measure)
- Unreadable files: none
- Year representation: `year` column, integer calendar year = BRFSS survey year the estimate is modeled from. 35 measures are 2023; 5 are 2022 (TEETHLOST, COLON_SCREEN, DENTAL, MAMMOUSE, SLEEP — the biennial BRFSS questions). File names carry the release (`2025_release`), not a data year.
- Filename-to-data year offset: release year 2025 = data year + 2 (most measures) or + 3 (the five 2022 measures)
- Detail levels: county (159 counties, `swc5-untb`) and census tract (2,784 tracts, 2020 vintage, `cwsq-ngmh`). No state row in either file.
- Percentage scale: 0–100 (`data_value`, `low_confidence_limit`, `high_confidence_limit`; `data_value_unit` is always `%`)
- Checksums generated: 2026-10-24

## Source Provenance

(copied from `_provenance.md`)

- **Source URL**:
  - tract: https://data.cdc.gov/resource/cwsq-ngmh.csv?$limit=112359&$order=:id&$where=stateabbr='GA' (metadata https://data.cdc.gov/api/views/cwsq-ngmh.json)
  - county: https://data.cdc.gov/resource/swc5-untb.csv?$limit=13720&$order=:id&$where=stateabbr='GA' (metadata https://data.cdc.gov/api/views/swc5-untb.json)
  - Listed on https://www.cdc.gov/places/
- **Retrieved**: 2026-10-24 (UTC)
- **Method**: scripted fetch, Socrata API (Georgia filter `stateabbr='GA'` in the query), `src/etl/health/cdc_places/download.py`. Row count checked against a `count(*)` query (tract 111,359; county 12,720).

## File Checksums

Generated: 2026-10-24

| File | SHA-256 |
|------|---------|
| places_county_2025_release_metadata_swc5-untb.json | 2cf601f28bcb9f724cfc1d27be318cd37e9015318daff548fe43ffadd6ed8f72 |
| places_county_2025_release_swc5-untb.csv | 833e4d83d51c35169fa30fbf2986d38503b9334770da6a846592466942536895 |
| places_tract_2025_release_cwsq-ngmh.csv | 8afdba933e20d452f054630b3d85267e0e53396a91eede66fd9b0464435d479c |
| places_tract_2025_release_metadata_cwsq-ngmh.json | 626ce6df66ea0c1b69b097ccbc0eee564fe59d4fb55f21d8dd820c3764308c6a |

## Summary

Model-based (multilevel regression and post-stratification on BRFSS) estimates of the share of adults with each of 40 health measures, with 95% confidence intervals: 12 health outcomes (diabetes, obesity, high blood pressure, COPD, depression, ...), 7 prevention measures (checkups, screenings, lack of insurance), 4 risk behaviors (smoking, binge drinking, inactivity, short sleep), 7 disability types, 3 health-status measures, and 7 health-related social needs (food and housing insecurity, loneliness, transportation, utility shut-off threat, food stamps, lack of emotional support). Tract rows carry crude prevalence only; county rows carry both crude and age-adjusted prevalence. Each row also carries the area's total and 18+ population: Census 2020 counts in the tract file, Census 2023 county population estimates in the county file (corrected 2026-10-28: this said Census 2020 for both; the county file's Socrata metadata describes `totalpopulation` as "Total population of census 2023 estimates", e.g. Fulton 1,079,105).

The two JSON files are the Socrata metadata as served (dataset description, column descriptions, release notes, `rowsUpdatedAt`): documentation, not data rows. Tract `rowsUpdatedAt` 2025-12-12, county 2025-12-04.

## Measure-Family Assessment

- **Families found**: 6 (one per PLACES category)
- **Verdict**: SPLIT REQUIRED into one topic per PLACES category (the doc's plan), each with `measure` as a grain categorical and tract + county detail levels.

Every row is one estimate: the prevalence of a single measure in one area. The 40 measures are different events (having diabetes vs. getting a mammogram vs. food insecurity), so a single table with one key metric would hide all but one. The doc groups them by CDC's own `category` into topics whose key metric is the modeled prevalence (`data_value`, unit proportion after /100), with `measure` as a non-additive categorical (prevalences of different measures never sum). Within a topic the CIs are same-event variants (criterion 4) of the key metric. `totalpopulation`/`totalpop18plus` are context, not components (the estimate is modeled, not cases/population), so they are not `metric_component` counts; they likely belong in no fact table (the tracts/counties dimensions already carry population).

| Family | Event measured | categoryid / measureids | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|------------------------|----------------|--------------------|--------------------|
| 1 | adult has a chronic condition or outcome | HLTHOUT: ARTHRITIS, BPHIGH, CANCER, CASTHMA, CHD, COPD, DEPRESSION, DIABETES, HIGHCHOL, OBESITY, STROKE, TEETHLOST (12) | data_value, low/high_confidence_limit | prevalence (data_value) | `chronic_conditions` |
| 2 | adult used a preventive service / has insurance | PREVENT: ACCESS2 (lack of insurance 18-64), BPMED, CHECKUP, CHOLSCREEN, COLON_SCREEN, DENTAL, MAMMOUSE (7) | same | prevalence | `prevention_services` |
| 3 | adult health-risk behavior | RISKBEH: BINGE, CSMOKING, LPA, SLEEP (4) | same | prevalence | `risk_behaviors` |
| 4 | adult health-related social need | SOCLNEED: EMOTIONSPT, FOODINSECU, FOODSTAMP, HOUSINSECU, LACKTRPT, LONELINESS, SHUTUTILITY (7) | same | prevalence | `health_related_social_needs` |
| 5 | adult disability | DISABLT: COGNITION, DISABILITY (any), HEARING, INDEPLIVE, MOBILITY, SELFCARE, VISION (7) | same | prevalence | `disability` (optional) |
| 6 | adult self-rated health status | HLTHSTAT: GHLTH, MHLTH, PHLTH (3) | same | prevalence | `health_status` (optional) |

Each proposed topic runs its own pipeline against this shared bronze, filtering on `categoryid`; sibling reports should cross-reference each other. Within `disability`, `DISABILITY` (any disability) overlaps the six type measures (non-additive). Note ACCESS2 (lack of health insurance) sits in CDC's Prevention category; the doc keeps CDC's categories.

## Eras

One era: both files share the 2025-release schema. The tract file has 24 columns, the county file 22 (the county file lacks `countyname`/`countyfips`; in it `locationname` is the county name and `locationid` the 5-digit county FIPS). Column order differs slightly (`geolocation` position).

### Era 1: 2025 release (both files)

| Column | Description |
|--------|-------------|
| year | BRFSS data year of the estimate (2022 or 2023) |
| stateabbr | State abbreviation (always `GA`) |
| statedesc | State name (always `Georgia`) |
| countyname | (tract file only) county name |
| countyfips | (tract file only) 5-digit county FIPS of the tract |
| locationname | tract file: 11-digit tract GEOID; county file: county name (e.g. `Talbot`) |
| datasource | Always `BRFSS` |
| category | Measure category, long label (6 values) |
| measure | Measure full name (40 values) |
| data_value_unit | Always `%` |
| data_value_type | `Crude prevalence` / `Age-adjusted prevalence` |
| data_value | Prevalence, percent (0–100) |
| data_value_footnote_symbol | Footnote symbol (all null in Georgia rows) |
| data_value_footnote | Footnote text (all null in Georgia rows) |
| low_confidence_limit | Lower 95% CI, percent |
| high_confidence_limit | Upper 95% CI, percent |
| totalpopulation | Area total population. Tract file: Census 2020 (metadata: "Total population of Census 2020"); county file: Census 2023 county population estimates (metadata: "Total population of census 2023 estimates"; corrected 2026-10-28) |
| totalpop18plus | Area population 18+. Tract file: Census 2020; county file: Census 2023 county population estimates (metadata: "Total population 18 and plus of census 2023 estimates"; corrected 2026-10-28) |
| geolocation | Centroid as WKT `POINT (lon lat)` |
| locationid | tract file: 11-digit tract GEOID (= `locationname`); county file: 5-digit county FIPS |
| categoryid | Category code (6 values) |
| measureid | Measure code (40 values) |
| datavaluetypeid | `CrdPrv` / `AgeAdjPrv` |
| short_question_text | Measure short name (40 values) |

#### Sample Data

Tract file (representative columns):

| year | countyfips | locationname | categoryid | measureid  | datavaluetypeid | data_value | low_confidence_limit | high_confidence_limit | totalpopulation | totalpop18plus |
|------|------------|--------------|------------|------------|-----------------|------------|----------------------|-----------------------|-----------------|----------------|
| 2023 | 13025      | 13025960101  | PREVENT    | CHOLSCREEN | CrdPrv          | 83.8       | 81.4                 | 86.0                  | 4169            | 3183           |
| 2023 | 13135      | 13135050622  | HLTHSTAT   | MHLTH      | CrdPrv          | 17.3       | 15.2                 | 19.5                  | 3425            | 2525           |
| 2022 | 13233      | 13233010500  | PREVENT    | MAMMOUSE   | CrdPrv          | 76.2       | 69.0                 | 82.7                  | 5993            | 4565           |
| 2022 | 13223      | 13223120108  | HLTHOUT    | TEETHLOST  | CrdPrv          | 12.6       | 10.2                 | 15.2                  | 8799            | 6262           |
| 2023 | 13135      | 13135050537  | PREVENT    | ACCESS2    | CrdPrv          | 19.8       | 16.7                 | 23.2                  | 5587            | 4237           |

County file:

| year | locationname | locationid | categoryid | measureid | datavaluetypeid | data_value | low_confidence_limit | high_confidence_limit | totalpopulation | totalpop18plus |
|------|--------------|------------|------------|-----------|-----------------|------------|----------------------|-----------------------|-----------------|----------------|
| 2023 | Ben Hill     | 13017      | HLTHOUT    | CHD       | CrdPrv          | 9.0        | 7.9                  | 10.1                  | 17128           | 12939          |
| 2023 | Montgomery   | 13209      | DISABLT    | VISION    | AgeAdjPrv       | 6.4        | 5.7                  | 7.3                   | 8761            | 6956           |
| 2023 | Toombs       | 13279      | HLTHSTAT   | PHLTH     | CrdPrv          | 16.6       | 14.5                 | 18.8                  | 27040           | 19850          |
| 2023 | Terrell      | 13273      | HLTHOUT    | COPD      | AgeAdjPrv       | 9.4        | 8.2                  | 10.7                  | 8718            | 6786           |
| 2023 | Miller       | 13201      | SOCLNEED   | LACKTRPT  | CrdPrv          | 11.3       | 9.6                  | 13.1                  | 5747            | 4410           |

#### Statistics

Tract file (111,359 rows):

| statistic  | year     | data_value | low_confidence_limit | high_confidence_limit | totalpopulation | totalpop18plus |
|------------|----------|------------|----------------------|-----------------------|-----------------|----------------|
| count      | 111359   | 111359     | 111359               | 111359                | 111359          | 111359         |
| null_count | 0        | 0          | 0                    | 0                     | 0               | 0              |
| mean       | 2022.875 | 26.01      | 23.37                | 28.76                 | 3847.7          | 2952.7         |
| min        | 2022     | 0.5        | 0.4                  | 0.6                   | 191             | 178            |
| 50%        | 2023     | 17.3       | 14.8                 | 20.0                  | 3720            | 2865           |
| max        | 2023     | 96.0       | 95.3                 | 96.6                  | 12356           | 8557           |

County file (12,720 rows):

| statistic  | year     | data_value | low_confidence_limit | high_confidence_limit | totalpopulation | totalpop18plus |
|------------|----------|------------|----------------------|-----------------------|-----------------|----------------|
| count      | 12720    | 12720      | 12720                | 12720                 | 12720           | 12720          |
| null_count | 0        | 0          | 0                    | 0                     | 0               | 0              |
| mean       | 2022.875 | 26.74      | 23.69                | 29.89                 | 69366           | 53400          |
| min        | 2022     | 2.0        | 1.8                  | 2.2                   | 1609            | 1312           |
| 50%        | 2023     | 19.0       | 16.2                 | 21.9                  | 24296           | 18686          |
| max        | 2023     | 90.9       | 89.5                 | 92.2                  | 1079105         | 856802         |

#### Null Counts

Both files: every column 0 nulls except `data_value_footnote_symbol` and `data_value_footnote`, which are 100% null (no footnoted/suppressed estimates in Georgia).

#### Categorical Columns

| Column | Distinct Values (tract rows / county rows) |
|--------|----------------|
| stateabbr | GA (all) |
| statedesc | Georgia (all) |
| datasource | BRFSS (all) |
| data_value_unit | % (all) |
| year | 2023 (tract 97,440 / county 11,130), 2022 (tract 13,919 / county 1,590) |
| categoryid / category | DISABLT Disability (19,488 / 2,226); HLTHOUT Health Outcomes (33,407 / 3,816); HLTHSTAT Health Status (8,352 / 954); PREVENT Prevention (19,488 / 2,226); RISKBEH Health Risk Behaviors (11,136 / 1,272); SOCLNEED Health-Related Social Needs (19,488 / 2,226) |
| datavaluetypeid / data_value_type | tract: CrdPrv Crude prevalence (111,359). county: CrdPrv Crude prevalence (6,360), AgeAdjPrv Age-adjusted prevalence (6,360) |
| measureid (measure; short_question_text) | 40 values, each 2,784 tract rows (TEETHLOST 2,783) and 318 county rows (159 × 2 types): ACCESS2 (Current lack of health insurance among adults aged 18-64 years; Health Insurance), ARTHRITIS (Arthritis among adults), BINGE (Binge drinking among adults), BPHIGH (High blood pressure among adults), BPMED (Taking medicine to control high blood pressure among adults with high blood pressure), CANCER (Cancer (non-skin) or melanoma among adults), CASTHMA (Current asthma among adults), CHD (Coronary heart disease among adults), CHECKUP (Visits to doctor for routine checkup within the past year among adults; Annual Checkup), CHOLSCREEN (Cholesterol screening among adults), COGNITION (Cognitive disability among adults), COLON_SCREEN (Colorectal cancer screening among adults aged 45–75 years), COPD (Chronic obstructive pulmonary disease among adults), CSMOKING (Current cigarette smoking among adults), DENTAL (Visited dentist or dental clinic in the past year among adults; Dental Visit), DEPRESSION (Depression among adults), DIABETES (Diagnosed diabetes among adults), DISABILITY (Any disability among adults), EMOTIONSPT (Lack of social and emotional support among adults), FOODINSECU (Food insecurity in the past 12 months among adults), FOODSTAMP (Received food stamps in the past 12 months among adults), GHLTH (Fair or poor self-rated health status among adults; General Health), HEARING (Hearing disability among adults), HIGHCHOL (High cholesterol among adults who have ever been screened), HOUSINSECU (Housing insecurity in the past 12 months among adults), INDEPLIVE (Independent living disability among adults), LACKTRPT (Lack of reliable transportation in the past 12 months among adults; Transportation Barriers), LONELINESS (Loneliness among adults), LPA (No leisure-time physical activity among adults; Physical Inactivity), MAMMOUSE (Mammography use among women aged 50-74 years), MHLTH (Frequent mental distress among adults), MOBILITY (Mobility disability among adults), OBESITY (Obesity among adults), PHLTH (Frequent physical distress among adults), SELFCARE (Self-care disability among adults), SHUTUTILITY (Utility services shut-off threat in the past 12 months among adults; Utility Services Threat), SLEEP (Short sleep duration among adults), STROKE (Stroke among adults), TEETHLOST (All teeth lost among adults aged >=65 years), VISION (Vision disability among adults) |
| countyname (tract) / locationname (county) | 159 Georgia county names |
| locationname / locationid (tract) | 2,784 distinct 11-digit tract GEOIDs |

#### Suppression Markers

None. All value columns are fully numeric; no footnotes or suppressed estimates in the Georgia rows.

## ETL Considerations

- Read with all-string or explicit dtypes: `locationname`/`locationid`/`countyfips` must stay zero-padded strings (Georgia codes start with 13, so no leading-zero loss here, but polars infers them as integers).
- `locationname` means different things in the two files (tract GEOID vs county name). Use `locationid` as the geography key in both (tract GEOID 11 digits; county FIPS 5 digits).
- Tract coverage: 2,784 of the 2,796 tracts in `_dimensions/tracts`. The 12 missing are the special-use / water tracts (`13029980000`, `13039990000`, `13051980000`, `13051990000`, `13063980000`, `13089980000`, `13121980000`, `13127990000`, `13179990000`, `13183980000`, `13191980000`, `13191990000`). All 2,784 PLACES GEOIDs are in the dimension (no FK misses).
- One tract (`13053020206`, Chattahoochee County, Fort Moore area) has no TEETHLOST row (111,359 = 2,784 × 40 − 1): a missing estimate, not a zero.
- `year` differs by measure (2022 for TEETHLOST, COLON_SCREEN, DENTAL, MAMMOUSE, SLEEP). The gold `year` should be the data year as served; a `year_meaning` note should say it is the BRFSS year and that the release is 2025. A topic mixing both years (prevention_services, risk_behaviors, chronic_conditions) has measures in different year partitions.
- Percent scale 0–100 → divide by 100 for gold proportion units (`data_value`, both CI limits).
- Tract rows have crude prevalence only; county rows have both crude and age-adjusted. `data_value_type` becomes a grain categorical (no `all` total; crude and age-adjusted are alternative statistics, never summed) or the topic pins one; the tract level has only crude.
- Measures are non-additive within a topic (different measures; `DISABILITY` overlaps the six disability types).
- No state row: if a state figure is wanted it is not in this source (do not aggregate modeled prevalences).
- Model-based estimates: label as modeled; CDC cautions against program evaluation and year-to-year comparison across releases. Future releases land as new files named for their release; transforms must pick the release explicitly.
- `geolocation`, `short_question_text`, `measure`, `category` labels are descriptive; codes (`measureid`, `categoryid`) are the stable keys.

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| year | fact_key | year | BRFSS data year (2022/2023); `year_meaning` to explain |
| stateabbr, statedesc | not_in_gold | — | constant |
| countyname | dimension_attribute | — | in counties dimension |
| countyfips | not_in_gold | — | derivable from tract GEOID (tracts dimension carries county_fips) |
| locationname | not_in_gold | — | duplicates `locationid` (tract) or a county name (county) |
| locationid | fact_key | tract_geoid (tract rows) / county_fips (county rows) | FK to tracts / counties dimensions |
| datasource | not_in_gold | — | constant `BRFSS` |
| category, categoryid | not_in_gold | — | used to route rows to the per-category topic |
| measureid | fact_categorical | measure | snake_case of the measure id (e.g. `diabetes`, `colon_screen`); non-additive |
| measure, short_question_text | not_in_gold | — | labels for the contract's enum descriptions |
| data_value_unit | not_in_gold | — | constant `%` |
| data_value_type, datavaluetypeid | fact_categorical | prevalence_type (e.g. `crude`, `age_adjusted`) | county only has both; tract crude only |
| data_value | fact_metric | pct_adults (key metric) | proportion 0–1 after /100 |
| low_confidence_limit | fact_metric | pct_adults_ci_low | proportion |
| high_confidence_limit | fact_metric | pct_adults_ci_high | proportion |
| data_value_footnote_symbol, data_value_footnote | not_in_gold | — | all null |
| totalpopulation, totalpop18plus | not_in_gold | — | context (tract file Census 2020, county file Census 2023 estimates; corrected 2026-10-28); populations already in dimensions |
| geolocation | not_in_gold | — | centroid; geography lives in dimensions |

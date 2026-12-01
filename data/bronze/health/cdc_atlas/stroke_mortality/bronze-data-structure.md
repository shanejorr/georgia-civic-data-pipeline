# stroke_mortality — Bronze Data Structure

## Overview

- Topic: stroke_mortality
- Source: cdc_atlas (CDC Division for Heart Disease and Stroke Prevention, Interactive Atlas of Heart Disease and Stroke; data.cdc.gov Socrata)
- Files: 14 files: 7 CSV (one per 3-year window, 2015–2017 through 2022–2024; data.cdc.gov has no 2020–2022 window) + each window's Socrata metadata JSON
- Related shared bronze: `health/cdc_atlas/heart_stroke_trends` (2000–2019 modeled annual series, which also carries `All stroke`); sibling topic `health/cdc_atlas/heart_disease_mortality` has the same file structure
- Unreadable files: none
- Year representation: `year` column = the CENTER year of the 3-year window ("Center of 3-year average"): 2016 (2015–2017), 2017, 2018, 2019 (2018–2020), 2020 (2019–2021), 2022 (2021–2023), 2023 (2022–2024)
- Filename-to-data year offset: `year` = first window year + 1
- Detail levels: state (Georgia, `locationid` `13`) and county (159, 5-digit FIPS)
- Percentage scale: none; `data_value` is deaths per 100,000 population (adults 35+)
- Checksums generated: 2026-10-24

## Source Provenance

(copied from `_provenance.md`)

- **Source URL**: `https://data.cdc.gov/resource/{id}.csv?$limit={rows+1000}&$order=:id&$where=locationabbr='GA'` per window, e.g. https://data.cdc.gov/resource/y5ii-knwc.csv?$limit=4840&$order=:id&$where=locationabbr='GA'; metadata `https://data.cdc.gov/api/views/{id}.json`. Ids: 2022–2024 `y5ii-knwc`, 2021–2023 `cpdh-8cna`, 2019–2021 `vutr-sfkh`, 2018–2020 `g5fg-bgtw`, 2017–2019 `ua33-yiiu`, 2016–2018 `tqwu-4a7k`, 2015–2017 `v246-z5tb`. Listed on https://www.cdc.gov/heart-disease-stroke-atlas/about/
- **Retrieved**: 2026-10-24 (UTC)
- **Method**: scripted fetch, Socrata API (Georgia filter `locationabbr='GA'` in the query), `src/etl/health/cdc_atlas/download.py`. Titles checked against windows; row counts checked.

## File Checksums

Generated: 2026-10-24

| File | SHA-256 |
|------|---------|
| stroke_2015_2017_metadata_v246-z5tb.json | e4043947159852f5b52d72c2c8f7d594888564fb6432a2256a18f5287a5dc830 |
| stroke_2015_2017_v246-z5tb.csv | c9565c816b34ef917f6ce2ab2abe01e65e97270b84305c07f38fc90787c427de |
| stroke_2016_2018_metadata_tqwu-4a7k.json | 2e82b4369f1868d353b2518356170669784d3ee239a794180f0bfa33bad3fdef |
| stroke_2016_2018_tqwu-4a7k.csv | 76161ef59865d598fd6c4794ee455e65a10b4f1ea72994af614d157a690a1786 |
| stroke_2017_2019_metadata_ua33-yiiu.json | 49b97a30af59dee8dcbdc34cb81d7c7b3f4eacbac904976a0f666b1e38ca279b |
| stroke_2017_2019_ua33-yiiu.csv | cfec971709943ddcb061eceb9dc6b349033a6f242cae54e17425d1fac023db66 |
| stroke_2018_2020_g5fg-bgtw.csv | eaa79a6ea5eee9d20be1495c107cf2a1ee746f0e9f1e0b7157e48be8a8a7cdb9 |
| stroke_2018_2020_metadata_g5fg-bgtw.json | 65b07e8934d8c7adb9c05a81b216b1f8d12aae840a01a11d13f3d4a8af15c429 |
| stroke_2019_2021_metadata_vutr-sfkh.json | 52150375f80c74974e683241f48be0cb3fa08a218431137632431a2c4b211af7 |
| stroke_2019_2021_vutr-sfkh.csv | 98be818ef3878b3151e095c5e001f0547d7ba9b545f6a24a01587b14d04fc571 |
| stroke_2021_2023_cpdh-8cna.csv | ebdd15a2624f51af9bbbf89615aae0fe5da9506eda3d9df18447217ca3c306aa |
| stroke_2021_2023_metadata_cpdh-8cna.json | 542023288af89cd8b83ab31a5c618e78ba31647a196dcf299f4dc1e5342c1956 |
| stroke_2022_2024_metadata_y5ii-knwc.json | a14f75066271c3aaf88ec235020915db18b8d2a0cc5f07070fcf0a825c0351f2 |
| stroke_2022_2024_y5ii-knwc.csv | dcdc3adc4fd64e173ebb8aba7193dd456b48adb881afee1357eceea455086936 |

## Summary

Stroke (cerebrovascular disease) death rates among adults 35+, 3-year averages, age-standardized; county rates spatially smoothed, state rate not. One condition only: `topic = Stroke Mortality` (`topicid T6`) — no ischemic/hemorrhagic subtypes in these files. Rows are county × sex × race/ethnicity, fully crossed; suppressed cells flagged `~ Insufficient Data`.

## Measure-Family Assessment

- **Families found**: 1
- **Verdict**: SINGLE TOPIC

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | stroke death (adults 35+), 3-year average | data_value | data_value → `deaths_per_100k` (rate_per_population) | `stroke_mortality` |

One metric column. Heart disease death is a different event (`heart_disease_mortality`, separate topic); both may draw on the shared `heart_stroke_trends` bronze. The doc's "subtypes and any-mention ... `non_additive`" caveat does not apply to these files (single condition).

## Eras

Two eras by race/ethnicity categories, identical to `heart_disease_mortality`.

### Era 1: windows 2015–2017, 2016–2018, 2017–2019, 2018–2020 (`year` 2016–2019)

Representative file: `stroke_2018_2020_g5fg-bgtw.csv` (2,880 rows = 160 locations × 3 sex × 6 race/ethnicity). Columns (20): `year, locationabbr, locationdesc, geographiclevel, datasource, class, topic, data_value, data_value_unit, data_value_type, data_value_footnote_symbol, data_value_footnote, stratificationcategory1, stratification1, stratificationcategory2, stratification2, topicid, locationid, y_lat, x_lon`; `stroke_2015_2017_v246-z5tb.csv` adds `geocoded_column`.

| Column | Description |
|--------|-------------|
| year | Center year of the 3-year window |
| locationabbr | `GA` |
| locationdesc | `Georgia` or county name with "County" |
| geographiclevel | `State` / `County` |
| datasource | `NVSS` |
| class | `Cardiovascular Diseases` |
| topic | `Stroke Mortality` |
| data_value | Rate per 100,000 (null when suppressed) |
| data_value_unit | `per 100,000 population` |
| data_value_type | `Age-adjusted, 3-year Average Rate` (state) / `Age-adjusted, Spatially Smoothed, 3-year Average Rate` (county) |
| data_value_footnote_symbol / data_value_footnote | `~` / `Insufficient Data` when suppressed, else null |
| stratificationcategory1 / stratification1 | `Sex` / `Overall`, `Male`, `Female` |
| stratificationcategory2 / stratification2 | `Race/Ethnicity` / 6 groups (era 1) |
| topicid | `T6` |
| locationid | `13` (state) or 5-digit county FIPS |
| y_lat, x_lon | centroid |

#### Sample Data

| locationid | locationdesc    | geographiclevel | stratification1 | stratification2                    | data_value | data_value_footnote_symbol |
|------------|-----------------|-----------------|-----------------|------------------------------------|------------|----------------------------|
| 13135      | Gwinnett County | County          | Male            | Hispanic                           | 42.2       | null                       |
| 13285      | Troup County    | County          | Overall         | American Indian and Alaskan Native | null       | ~                          |
| 13061      | Clay County     | County          | Overall         | Asian and Pacific Islander         | null       | ~                          |
| 13219      | Oconee County   | County          | Male            | White                              | 83.1       | null                       |
| 13135      | Gwinnett County | County          | Female          | American Indian and Alaskan Native | null       | ~                          |

#### Statistics

`data_value` (2018–2020): count 1,569 of 2,880; mean 90.3; std 28.1; min 0.0; 25% 74.3; median 86.3; 75% 102.5; max 342.4. Per window (non-null; min / median / max): 2015–2017 1,544, 0.0/89.0/260.8; 2016–2018 1,548, 0.0/88.2/230.3; 2017–2019 1,556, 0.7/86.8/262.4; 2018–2020 1,569, 0.0/86.3/342.4. Georgia (state) 2018–2020: Overall 83.0, Male 85.3, Female 79.8.

#### Null Counts

`data_value` null exactly where flagged `~`: 1,336 / 1,332 / 1,324 / 1,311 (2015–2017 … 2018–2020). Other columns 0 nulls.

#### Categorical Columns

| Column | Distinct Values (same in all era-1 files) |
|--------|----------------|
| geographiclevel | County (2,862), State (18) |
| stratification1 | Female, Male, Overall (960 each) |
| stratification2 | American Indian and Alaskan Native, Asian and Pacific Islander, Black, Hispanic, Overall, White (480 each) |
| constants | `GA`, `NVSS`, `Cardiovascular Diseases`, `Stroke Mortality`, `per 100,000 population`, `T6`, `Sex`, `Race/Ethnicity` |

Counties with a published rate, 2018–2020 (Overall / Male / Female): Overall 159/159/159; White 159/158/158; Black 153/144/145; Hispanic 44/28/27; Asian and Pacific Islander 25/16/20; AIAN 0/0/0.

#### Suppression Markers

| Column | Non-Numeric Values |
|--------|-------------------|
| data_value | none in the column; suppression = null value + `~` / `Insufficient Data` |

### Era 2: windows 2019–2021, 2021–2023, 2022–2024 (`year` 2020, 2022, 2023)

Representative file: `stroke_2022_2024_y5ii-knwc.csv` (3,840 rows = 160 × 3 × 8). Same 20 columns; `stroke_2019_2021_vutr-sfkh.csv` adds `georeference`.

#### Sample Data

| year | locationid | locationdesc   | stratification1 | stratification2                           | data_value | data_value_footnote_symbol |
|------|------------|----------------|-----------------|-------------------------------------------|------------|----------------------------|
| 2023 | 13241      | Rabun County   | Female          | Native Hawaiian or Other Pacific Islander | null       | ~                          |
| 2023 | 13149      | Heard County   | Male            | Native Hawaiian or Other Pacific Islander | null       | ~                          |
| 2023 | 13089      | DeKalb County  | Female          | More than one race                        | 25.2       | null                       |
| 2023 | 13181      | Lincoln County | Female          | American Indian or Alaska Native          | null       | ~                          |
| 2023 | 13109      | Evans County   | Overall         | Black                                     | 106.9      | null                       |

#### Statistics

`data_value` (2022–2024): count 1,599 of 3,840; mean 92.7; std 29.1; min 0.0; 25% 74.0; median 89.5; 75% 108.7; max 228.7. Per window: 2019–2021 1,582, 1.1/88.8/236.8; 2021–2023 1,585, 4.9/91.4/406.8; 2022–2024 1,599, 0.0/89.5/228.7. Georgia (state) 2022–2024: Overall 84.1 (Male 86.3, Female 80.9); White 79.2; Black 107.1.

Low/zero smoothed rates occur for small Hispanic and multiracial groups (2022–2024: Colquitt Male Hispanic 0, Houston Male Hispanic 0, Chatham Overall More than one race 0, Colquitt Overall Hispanic 1.8; 2018–2020: Houston Male Hispanic 0). Seven zero values across the seven windows. These are modeled estimates for tiny groups: extreme-but-conceivable as published, but a smoothed 0 next to a ~89 median deserves a review decision (keep with a limitation note, or NULL as implausible).

#### Null Counts

`data_value` null (= `~`): 2,258 / 2,255 / 2,241 (2019–2021, 2021–2023, 2022–2024). Other columns 0.

#### Categorical Columns

| Column | Distinct Values (same in all era-2 files) |
|--------|----------------|
| geographiclevel | County (3,816), State (24) |
| stratification1 | Female, Male, Overall (1,280 each) |
| stratification2 | American Indian or Alaska Native, Asian, Black, Hispanic, More than one race, Native Hawaiian or Other Pacific Islander, Overall, White (480 each) |

Counties with a published rate, 2022–2024 (Overall / Male / Female): Overall 159/159/159; White 159/158/158; Black 152/146/147; Hispanic 46/29/30; Asian 27/18/22; More than one race 6/4/4; AIAN 0; NHPI 0.

#### Suppression Markers

Null value + `~` / `Insufficient Data` (counts above).

## ETL Considerations

- Same as `heart_disease_mortality`: era-specific race categories (era 1 combined `Asian and Pacific Islander`; era 2 split `Asian` / NHPI plus `More than one race`) → §5a/5b mapping; AIAN and NHPI all suppressed; Hispanic-exclusivity of White/Black to confirm from atlas methodology.
- `year` = window center; overlapping windows; no `year = 2021`; `year_meaning` must name the window.
- State rows not smoothed, county rows smoothed.
- Zero rates exist (see Statistics): decide `zero_is_real` / review handling; heart files have none.
- `locationid` `13` for state rows (geography nulling); 5-digit FIPS for counties.
- Drop the Socrata-added `geocoded_column` / `georeference`.

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| year | fact_key | year | window center; `year_meaning` |
| locationabbr | not_in_gold | — | constant |
| locationdesc | dimension_attribute | — | counties dimension |
| geographiclevel | not_in_gold | — | detail level |
| datasource, class, topic, topicid | not_in_gold | — | constants |
| data_value | fact_metric | deaths_per_100k (key metric) | `rate_per_population` |
| data_value_unit, data_value_type | not_in_gold | — | constant / method prose |
| data_value_footnote_symbol, data_value_footnote | not_in_gold | — | suppression → NULL metric |
| stratificationcategory1, stratificationcategory2 | not_in_gold | — | constants |
| stratification1 | fact_key | sex (or demographic) | `all`/`male`/`female`; crossed with race |
| stratification2 | fact_key | demographic (race/ethnicity) | era-specific mapping |
| locationid | fact_key | county_fips | NULL on state rows |
| y_lat, x_lon, geocoded_column, georeference | not_in_gold | — | centroids |

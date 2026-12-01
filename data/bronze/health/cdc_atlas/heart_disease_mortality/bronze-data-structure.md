# heart_disease_mortality — Bronze Data Structure

## Overview

- Topic: heart_disease_mortality
- Source: cdc_atlas (CDC Division for Heart Disease and Stroke Prevention, Interactive Atlas of Heart Disease and Stroke; data.cdc.gov Socrata)
- Files: 14 files: 7 CSV (one per 3-year window, 2015–2017 through 2022–2024; data.cdc.gov has no 2020–2022 window) + each window's Socrata metadata JSON
- Related shared bronze: `health/cdc_atlas/heart_stroke_trends` (2000–2019 modeled annual series, which also carries `All heart disease`); sibling topic `health/cdc_atlas/stroke_mortality` has the same structure
- Unreadable files: none
- Year representation: `year` column = the CENTER year of the 3-year window (metadata: "Center of 3-year average"): 2016 (2015–2017), 2017, 2018, 2019 (2018–2020), 2020 (2019–2021), 2022 (2021–2023), 2023 (2022–2024). The window is in the file name and the dataset title.
- Filename-to-data year offset: `year` = first window year + 1 (file `heart_disease_2022_2024_*` has `year = 2023`)
- Detail levels: state (Georgia, `locationid` `13`, `geographiclevel = State`) and county (159, 5-digit FIPS)
- Percentage scale: none; `data_value` is deaths per 100,000 population (adults 35+)
- Checksums generated: 2026-10-24

## Source Provenance

(copied from `_provenance.md`)

- **Source URL**: `https://data.cdc.gov/resource/{id}.csv?$limit={rows+1000}&$order=:id&$where=locationabbr='GA'` per window, e.g. https://data.cdc.gov/resource/mri7-5jtw.csv?$limit=4840&$order=:id&$where=locationabbr='GA'; metadata `https://data.cdc.gov/api/views/{id}.json`. Ids: 2022–2024 `mri7-5jtw`, 2021–2023 `th8y-thx5`, 2019–2021 `55yu-xksw`, 2018–2020 `jiwm-ppbh`, 2017–2019 `s6p7-fvbw`, 2016–2018 `6x7h-usvx`, 2015–2017 `mfvi-hkb9`. Listed on https://www.cdc.gov/heart-disease-stroke-atlas/about/
- **Retrieved**: 2026-10-24 (UTC)
- **Method**: scripted fetch, Socrata API (Georgia filter `locationabbr='GA'` in the query), `src/etl/health/cdc_atlas/download.py`. Each dataset's title was checked against its window before saving; row counts checked.

## File Checksums

Generated: 2026-10-24

| File | SHA-256 |
|------|---------|
| heart_disease_2015_2017_metadata_mfvi-hkb9.json | 3b9271de6af8d8495e431aaa1066bac2aac17be54cf3640da333dc4d40df8bab |
| heart_disease_2015_2017_mfvi-hkb9.csv | 1a58509d6f46eb30aaa012e7935af5aa920205f10a983dba31b16b5ecc9481b8 |
| heart_disease_2016_2018_6x7h-usvx.csv | 260a41d401f028d1de3eca5cdadc1146ede49f19bc1e390ac216d2f58e4aa55f |
| heart_disease_2016_2018_metadata_6x7h-usvx.json | ca4869b4d358b7a7abac4e919246e56263588bad8e9ea6855203181932bbbb46 |
| heart_disease_2017_2019_metadata_s6p7-fvbw.json | 798bf9420bd92c403a3ce21b2aa4559babdcb9680f5a826c0b5e9a5770fb6e71 |
| heart_disease_2017_2019_s6p7-fvbw.csv | 2b758594fd21598b4f4f328ed4b36faeb1a8a6dcbefe9040597a179f8975d915 |
| heart_disease_2018_2020_jiwm-ppbh.csv | bfc291feeeabf3f95db884e3b14342b2bb3936ea5fecb7c141ecfcf4e2c34585 |
| heart_disease_2018_2020_metadata_jiwm-ppbh.json | 91d612761f4460e127f87cc502be63a1adf8842d6b3eb789be66b1fe0ed4ded8 |
| heart_disease_2019_2021_55yu-xksw.csv | f419e2d30b13c01e8d8308a0fd3ee417bb1ca712b3e57a82bd9272c283e7cc10 |
| heart_disease_2019_2021_metadata_55yu-xksw.json | 5aa68ec57db3d0b11918ffe8f5eb1705febbca0c6cb2b0ef7d0b5d4ee32e6c9e |
| heart_disease_2021_2023_metadata_th8y-thx5.json | 908969733b0603c5e182d5a59d76cd03e2b850aaed3004d1e7a06df9afcb1d3f |
| heart_disease_2021_2023_th8y-thx5.csv | 19af82949f3651618ad3f35928483c0b60d5bc7fb97a7f04f5e8a0d65b47a03a |
| heart_disease_2022_2024_metadata_mri7-5jtw.json | 32af59bdbeea35e7bdc8cf29f00f08e537a97d6c1b4de69e6f887b17feb7efea |
| heart_disease_2022_2024_mri7-5jtw.csv | be72cb94687014f6052950738f937c5670d2c37ddeb447132bd996195c9f276b |

## Summary

Heart disease death rates among adults 35+, 3-year averages, age-standardized; county rates are also spatially smoothed (borrowing strength from neighboring counties), the state rate is not. One condition only: `topic = Heart Disease Mortality` (all heart disease, `topicid T2`) — the window files carry NO subtype or any-mention measures. Rows are county × sex × race/ethnicity, fully crossed. Rates are suppressed (`~ Insufficient Data`) where too few events.

## Measure-Family Assessment

- **Families found**: 1
- **Verdict**: SINGLE TOPIC

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | heart disease death (adults 35+), 3-year average | data_value | data_value → `deaths_per_100k` (rate_per_population) | `heart_disease_mortality` |

Only one metric column (the rate); no counts, no CIs. The sibling topic `stroke_mortality` measures a different event (stroke death) and is a separate topic; both may draw on the shared `heart_stroke_trends` bronze. The doc's caveat "subtypes and any-mention measures overlap each other: declare the condition column `non_additive`" does not apply to these window files (one condition per file); those subtypes (CHD, heart failure, CVD) exist only in the 2000–2019 trends file.

## Eras

Two eras by race/ethnicity categories (the column set also differs slightly by Socrata-added columns, noted below).

### Era 1: windows 2015–2017, 2016–2018, 2017–2019, 2018–2020 (`year` 2016–2019)

Representative file: `heart_disease_2018_2020_jiwm-ppbh.csv` (2,880 rows = 160 locations × 3 sex × 6 race/ethnicity).

Columns: `year, locationabbr, locationdesc, geographiclevel, datasource, class, topic, data_value, data_value_unit, data_value_type, data_value_footnote_symbol, data_value_footnote, stratificationcategory1, stratification1, stratificationcategory2, stratification2, topicid, locationid, y_lat, x_lon` (20). The 2015–2017 file adds a 21st column `geocoded_column` (Socrata point, WKT).

| Column | Description |
|--------|-------------|
| year | Center year of the 3-year window |
| locationabbr | `GA` |
| locationdesc | `Georgia` or county name with "County" |
| geographiclevel | `State` / `County` |
| datasource | `NVSS` |
| class | `Cardiovascular Diseases` |
| topic | `Heart Disease Mortality` |
| data_value | Rate per 100,000 (string in CSV; null when suppressed) |
| data_value_unit | `per 100,000 population` |
| data_value_type | `Age-adjusted, 3-year Average Rate` (state rows) / `Age-adjusted, Spatially Smoothed, 3-year Average Rate` (county rows) |
| data_value_footnote_symbol | `~` when suppressed, else null |
| data_value_footnote | `Insufficient Data` when suppressed, else null |
| stratificationcategory1 | `Sex` |
| stratification1 | `Overall`, `Male`, `Female` |
| stratificationcategory2 | `Race/Ethnicity` |
| stratification2 | race/ethnicity group (6 values, era 1) |
| topicid | `T2` |
| locationid | `13` (state) or 5-digit county FIPS |
| y_lat, x_lon | County/state centroid |
| geocoded_column | (2015–2017 only) Socrata point |

#### Sample Data (representative columns)

| locationid | locationdesc   | geographiclevel | stratification1 | stratification2 | data_value | data_value_footnote_symbol |
|------------|----------------|-----------------|-----------------|-----------------|------------|----------------------------|
| 13091      | Dodge County   | County          | Female          | (various)       | 303.7      | null                       |
| 13021      | Bibb County    | County          | Female          | (various)       | null       | ~                          |
| 13249      | Schley County  | County          | Male            | (various)       | 492.1      | null                       |
| 13019      | Berrien County | County          | Male            | (various)       | 558        | null                       |
| 13          | Georgia        | State           | Overall         | Overall         | 345        | null                       |

#### Statistics

`data_value` (2018–2020): count 1,669 non-null of 2,880; mean 382.5; min 24.6; median 379.8; max 1,507.2. Per window (non-null / rows; min / median / max): 2015–2017 1,637/2,880, 34.9/375.0/1,035.0; 2016–2018 1,647/2,880, 47.1/373.0/1,016.8; 2017–2019 1,655/2,880, 31.9/372.3/883.8; 2018–2020 1,669/2,880, 24.6/379.8/1,507.2. Georgia (state, Overall/Overall) 2018–2020: 345.0.

#### Null Counts

`data_value`, `data_value_footnote_symbol`/`data_value_footnote` (complementary: null exactly when the other is set): 2018–2020: 1,211 null rates. All other columns 0 nulls.

#### Categorical Columns

| Column | Distinct Values (2018–2020; same in all era-1 files) |
|--------|----------------|
| geographiclevel | County (2,862), State (18) |
| stratification1 | Female (960), Male (960), Overall (960) |
| stratification2 | American Indian and Alaskan Native, Asian and Pacific Islander, Black, Hispanic, Overall, White (480 each) |
| data_value_type | as above, by level |
| constant columns | locationabbr `GA`, datasource `NVSS`, class `Cardiovascular Diseases`, topic `Heart Disease Mortality`, data_value_unit `per 100,000 population`, topicid `T2`, stratificationcategory1 `Sex`, stratificationcategory2 `Race/Ethnicity` |

Counties with a published rate, 2018–2020 (Overall / Male / Female sex): Overall race 159/159/159; White 159/159/159; Black 155/155/155; Hispanic 70/45/31; Asian and Pacific Islander 40/23/25; American Indian and Alaskan Native 0/0/0.

#### Suppression Markers

| Column | Non-Numeric Values |
|--------|-------------------|
| data_value | none in the column (suppressed cells are empty/null); flagged by `data_value_footnote_symbol = ~`, `data_value_footnote = Insufficient Data` (1,243 / 1,233 / 1,225 / 1,211 rows in the four era-1 windows) |

### Era 2: windows 2019–2021, 2021–2023, 2022–2024 (`year` 2020, 2022, 2023)

Representative file: `heart_disease_2022_2024_mri7-5jtw.csv` (3,840 rows = 160 locations × 3 sex × 8 race/ethnicity). Same 20 columns as era 1; the 2019–2021 file adds `georeference` (Socrata point).

#### Sample Data (representative columns)

| year | locationid | locationdesc   | geographiclevel | stratification1 | stratification2                           | data_value | data_value_footnote_symbol |
|------|------------|----------------|-----------------|-----------------|-------------------------------------------|------------|----------------------------|
| 2023 | 13241      | Rabun County   | County          | Female          | Native Hawaiian or Other Pacific Islander | null       | ~                          |
| 2023 | 13149      | Heard County   | County          | Male            | Native Hawaiian or Other Pacific Islander | null       | ~                          |
| 2023 | 13089      | DeKalb County  | County          | Female          | More than one race                        | 17         | null                       |
| 2023 | 13181      | Lincoln County | County          | Female          | American Indian or Alaska Native          | null       | ~                          |
| 2023 | 13109      | Evans County   | County          | Overall         | Black                                     | 471.1      | null                       |

#### Statistics

`data_value` (2022–2024): count 1,745 of 3,840; mean 384.2; std 157.8; min 3.3; 25% 289.9; median 387.1; 75% 486.5; max 1,551.3. Per window: 2019–2021 1,706/3,840, 15.5/392.5/1,813.6; 2021–2023 1,740/3,840, 13.6/398.05/1,581.9; 2022–2024 1,745/3,840, 3.3/387.1/1,551.3. Georgia (state) 2022–2024: Overall 346.4, Male 437.4, Female 273.4, White 363.2.

The lowest values are all `More than one race` (2022–2024: Cobb Female 3.3, Fulton Female 11.5, DeKalb Female 17.0): implausibly low against a ~387 median, but modeled small-group estimates — extreme-but-conceivable; flag for review rather than NULL.

#### Null Counts

2022–2024: `data_value` null 2,095 (= `~` rows). Other columns 0 nulls.

#### Categorical Columns

| Column | Distinct Values (2022–2024; same in all era-2 files) |
|--------|----------------|
| geographiclevel | County (3,816), State (24) |
| stratification1 | Female, Male, Overall (1,280 each) |
| stratification2 | American Indian or Alaska Native, Asian, Black, Hispanic, More than one race, Native Hawaiian or Other Pacific Islander, Overall, White (480 each) |
| data_value_type | `Age-adjusted, 3-year Average Rate` (State 24) / `Age-adjusted, Spatially Smoothed, 3-year Average Rate` (County 3,816) |
| constants | as era 1 |

Counties with a published rate, 2022–2024 (Overall / Male / Female): Overall 159/159/159; White 159/159/159; Black 156/154/155; Hispanic 93/59/41; Asian 46/25/26; More than one race 8/4/4; AIAN 0/0/0; NHPI 0/0/0.

#### Suppression Markers

`~` / `Insufficient Data`: 2,134 (2019–2021), 2,100 (2021–2023), 2,095 (2022–2024) rows.

## ETL Considerations

- **Race categories change between eras**: era 1 has 6 groups with a combined `Asian and Pacific Islander` and `American Indian and Alaskan Native`; era 2 has 8 with `Asian` and `Native Hawaiian or Other Pacific Islander` split, `American Indian or Alaska Native`, and `More than one race`. Per data-cleaning-standards §5a–5b, era-1 `Asian and Pacific Islander` → `asian_pacific_islander`, era-2 `Asian` → `asian`, NHPI → `pacific_islander`; the topic cannot publish both the combined and split groups for the same year (they are in different years here, which the demographics rule allows only if documented; decide whether to keep both eras). Whether "White"/"Black" exclude Hispanic is not stated in the window metadata (the trends file says non-Hispanic); confirm from the atlas methodology before mapping to `white`/`black` vs non-Hispanic variants.
- AIAN and NHPI are suppressed almost everywhere, but not all-null (checked 2026-10-28): Georgia's AIAN rate is published in every window (both sexes; women in 2015–2017 to 2017–2019, men in 2015–2017 and 2016–2018), Rabun County's AIAN rate (both sexes) in 2015–2017, 2016–2018 and 2019–2021, and Georgia's NHPI rate (both sexes) in 2019–2021, 2021–2023 and 2022–2024. Every other county AIAN or NHPI cell is suppressed. (Stroke's AIAN and NHPI cells are all suppressed.)
- `year` is the window CENTER year, and windows overlap: gold `year` should probably be the window's last year or center with a `year_meaning` naming the 3-year window (doc: `year_meaning` names the window); never trend as annual. The missing 2020–2022 window leaves no `year = 2021`.
- State rows are age-adjusted but NOT smoothed; county rows are smoothed. Different methods by detail level: record in the contract.
- Methods may differ between releases (the doc's caveat): the 2022–2024 and 2021–2023 releases (posted 2025–2026) vs the 2015–2017 to 2019–2021 windows (rows re-posted January–February 2025). Gold serves every window (2026-10-28).
- `locationid` is `13` for the state (2 digits) and 5-digit FIPS for counties; state rows need geography nulling.
- `data_value` is a string with nulls for suppression; numeric otherwise. `zero_is_real`: no zeros in heart files.
- Extra Socrata columns (`geocoded_column`, `georeference`) appear in two files only: drop.
- Not comparable with OASIS rates (adults 35+, smoothed, different standard).

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| year | fact_key | year | window center; `year_meaning` names the window |
| locationabbr | not_in_gold | — | constant |
| locationdesc | dimension_attribute | — | county name in counties dimension |
| geographiclevel | not_in_gold | — | drives detail level (state / county) |
| datasource, class, topic, topicid | not_in_gold | — | constants |
| data_value | fact_metric | deaths_per_100k (key metric) | `rate_per_population` |
| data_value_unit | not_in_gold | — | constant |
| data_value_type | not_in_gold | — | method by level; contract prose |
| data_value_footnote_symbol, data_value_footnote | not_in_gold | — | suppression flag → NULL metric |
| stratificationcategory1, stratificationcategory2 | not_in_gold | — | constants |
| stratification1 | fact_key | demographic (sex) | `all` / `male` / `female` |
| stratification2 | fact_key | demographic (race/ethnicity) | era-specific mapping; crossed with sex (sex × race rows exist) — the demographics model must handle the cross (e.g. a separate `sex` categorical plus race `demographic`) |
| locationid | fact_key | county_fips | NULL on state rows |
| y_lat, x_lon, geocoded_column, georeference | not_in_gold | — | centroids |

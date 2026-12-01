# air_quality_days — Bronze Data Structure

## Overview

- Topic: air_quality_days
- Source: epa (U.S. EPA AirData pre-generated files, "Annual Summary Data: AQI by County")
- Files: 26 files, `annual_aqi_by_county_{YYYY}.zip` for calendar years 2000–2025 (648 KB total), kept zipped as served. Each zip holds one CSV of the same stem (`annual_aqi_by_county_{YYYY}.csv`, 67–78 KB; members dated 2026-06-26, EPA's regeneration of the whole series). National files: 985–1,136 county rows per year across 54–55 "states" (50 states, DC, Puerto Rico, Virgin Islands, "Country Of Mexico"). Georgia: 822 rows (26–35 counties per year, 36 distinct counties).
- Unreadable files: none (UTF-8, no BOM, LF; every field double-quoted except the numbers)
- Year representation: `Year` column (4-digit calendar year), equal to the file-name year in every file.
- Filename-to-data year offset: same.
- Detail levels: county only (monitored counties). No state rows, no county codes: `State` and `County` are names.
- Percentage scale: no percentages. AQI values are index points (0–500 scale); day counts are counts of days.
- Checksums generated: 2026-10-24

## Source Provenance

From `_provenance.md` (written by `src/etl/health/epa/download.py`):

- **Source URL**: https://aqs.epa.gov/aqsweb/airdata/annual_aqi_by_county_{YYYY}.zip (`{YYYY}` = 2000–2025), listed on https://aqs.epa.gov/aqsweb/airdata/download_files.html
- **Retrieved**: 2026-10-24 (UTC). The download page showed every file "As of 2026-06-25".
- **Method**: scripted fetch (plain GET of the public zips), saved as served. The partial-year 2026 file (listed on the page, 827 rows "As of 2026-06-25") was deliberately not pulled.

## File Checksums

Generated: 2026-10-24

| File | SHA-256 |
|------|---------|
| annual_aqi_by_county_2000.zip | 231c9b9cbd7095b21f60ee2c9bc7073f4ca4ce34a9eecd5de09e87ae0f423f32 |
| annual_aqi_by_county_2001.zip | 043f188efaaf1f144d84a8b04ebf19af126787f2081b643a8b43610545ac04de |
| annual_aqi_by_county_2002.zip | 4cf1bab76b6ce48b4139349f339d63f130767d893fc272b555d1875312951741 |
| annual_aqi_by_county_2003.zip | 152f612b83eadfe8c35edcbdffda2a3dd745c9601a201ffb6e2e8a5f479433db |
| annual_aqi_by_county_2004.zip | 180823d5a5660fd61c905655a20b66f2ae29c1ed046a4f6c44bd64d604e47862 |
| annual_aqi_by_county_2005.zip | cc2f3795837491caa8e90f07671d6395fdea387e75c959067bacfb6a70498856 |
| annual_aqi_by_county_2006.zip | 46251d50be232939643d1d6a773830fc8b3468ef3af76cc4fdbfebebb3757b4d |
| annual_aqi_by_county_2007.zip | 43695ec023ac85d64f175bc107e1c9287c63308d433310550e5184e7c7eef291 |
| annual_aqi_by_county_2008.zip | 882d44e89af18a616ebc4691165e1274f7308b71ed569093bd9102b5d1603bb4 |
| annual_aqi_by_county_2009.zip | 27bcde58c1e4f0689e35eb423766b7736bd1263a2d0277033667bc8d86051f76 |
| annual_aqi_by_county_2010.zip | fc7cc8552bae520985373ea536c99b224dc8e61a61bf9ef8f673cbb1aa2491ae |
| annual_aqi_by_county_2011.zip | ef48fad0e3e5f5beca72d1e6cfdf45f1b26b166a692bb27d8444add758bab2c5 |
| annual_aqi_by_county_2012.zip | b61d6e5de5ab965f588bef2b49c7b321ec839c58204d2a73a78411ead523248f |
| annual_aqi_by_county_2013.zip | 300a81440a83370378a488bea1f35552c085900b0a8c30507c9074b2ee74b08b |
| annual_aqi_by_county_2014.zip | 98baea45064a53b0ce93b2f885760dba07e65c56579a2307b8b7beda283f357d |
| annual_aqi_by_county_2015.zip | e365a79b50a47a041ac1d07f9a5e491db4150c67fe1c4850a653536a20f57f43 |
| annual_aqi_by_county_2016.zip | a328be58d208e76c727b1e0d605f721180bb70172e6fb63f2349961d7438d05d |
| annual_aqi_by_county_2017.zip | e2cd7b7ae94d795160f27fea88c863aa4db757991e8d971db9cf61f3a31275ab |
| annual_aqi_by_county_2018.zip | 68bc9533279e75865df6dfe643da26d50b779ef481cf1aca46e6b00ab10c389e |
| annual_aqi_by_county_2019.zip | 9abf4a4b3d464ad775d69edd1420f3a87df9bc81ac3ff1f53924707207788055 |
| annual_aqi_by_county_2020.zip | 4dda07f969e3f4a344ab1e8313fc6e15261978b099813f383d6aec94ef4063b6 |
| annual_aqi_by_county_2021.zip | c5a42faf492fcb1f614f9f35b55a28aa91cf4316a75e836c81b00ba2dac272db |
| annual_aqi_by_county_2022.zip | 59150e89d2ecd2126c1e44e60a3324095112a0262250b260f1247f1685537dcf |
| annual_aqi_by_county_2023.zip | 63507c051ebdb62907129eeaccc8a3e9fbcba60c336a7598cf164ae916b4c221 |
| annual_aqi_by_county_2024.zip | f6bec6492d0d2a64c557a48ca7d54aa5ac39993051d1eea43d055d9b391d689b |
| annual_aqi_by_county_2025.zip | 72b022b3828c611007df5ededcb5933b0bce877077573dbd66a0c1c66d467130 |

Each zip has exactly one member, `annual_aqi_by_county_{YYYY}.csv`.

## Excel Sheet Structure

Not applicable (one CSV per zip).

## Summary

For every county with an AQI-reporting monitor, the year's distribution of daily Air Quality Index values: how many days had an AQI, how many of those fell in each AQI category (Good, Moderate, Unhealthy for Sensitive Groups, Unhealthy, Very Unhealthy, Hazardous), the maximum, 90th-percentile and median daily AQI, and how many days each pollutant (CO, NO2, ozone, PM2.5, PM10) set the day's AQI. The county's daily AQI is the highest of its monitors' pollutant AQIs that day (EPA AirData convention), so the counts describe one daily value per county.

Georgia, by year (counties with a row; days of USG-or-worse summed over those counties):

| Year | Counties | Median days with AQI | Counties < 300 days | USG days | Unhealthy days | Very unhealthy | Hazardous |
|------|---------:|---:|---:|---:|---:|---:|---:|
| 2000 | 33 | 243 | 27 | 685 | 159 | 38 | 0 |
| 2001 | 33 | 243 | 27 | 428 | 65 | 4 | 0 |
| 2002 | 34 | 245 | 28 | 440 | 133 | 15 | 0 |
| 2003 | 33 | 249 | 22 | 286 | 25 | 3 | 0 |
| 2004 | 33 | 264 | 20 | 240 | 37 | 2 | 0 |
| 2005 | 35 | 263 | 22 | 468 | 40 | 2 | 0 |
| 2006 | 35 | 265 | 21 | 431 | 87 | 9 | 0 |
| 2007 | 35 | 279 | 21 | 474 | 117 | 7 | 0 |
| 2008 | 35 | 339 | 15 | 239 | 22 | 2 | 0 |
| 2009 | 32 | 328.5 | 12 | 66 | 8 | 2 | 0 |
| 2010 | 32 | 349 | 12 | 118 | 16 | 1 | 0 |
| 2011 | 32 | 353 | 12 | 249 | 14 | 0 | 0 |
| 2012 | 32 | 342 | 12 | 103 | 19 | 1 | 0 |
| 2013 | 32 | 356 | 11 | 27 | 1 | 0 | 0 |
| 2014 | 32 | 343.5 | 11 | 43 | 1 | 0 | 0 |
| 2015 | 32 | 356 | 12 | 31 | 4 | 1 | 0 |
| 2016 | 32 | 341 | 13 | 92 | 15 | 0 | 0 |
| 2017 | 31 | 303 | 15 | 16 | 2 | 0 | 1 |
| 2018 | 29 | 315 | 14 | 22 | 0 | 0 | 0 |
| 2019 | 29 | 335 | 13 | 42 | 3 | 0 | 0 |
| 2020 | 29 | 327 | 14 | 15 | 0 | 0 | 0 |
| 2021 | 29 | 352 | 12 | 37 | 1 | 0 | 0 |
| 2022 | 29 | 352 | 11 | 22 | 2 | 0 | 0 |
| 2023 | 29 | 359 | 10 | 84 | 7 | 0 | 0 |
| 2024 | 29 | 361 | 9 | 47 | 3 | 0 | 0 |
| 2025 | 26 | 364 | 7 | 17 | 4 | 0 | 0 |

## Measure-Family Assessment

- **Families found**: 1
- **Verdict**: SINGLE TOPIC (`health/epa/air_quality_days`)

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | A county-day with a daily AQI value | Days with AQI; Good / Moderate / USG / Unhealthy / Very Unhealthy / Hazardous Days; Max AQI, 90th Percentile AQI, Median AQI; Days CO / NO2 / Ozone / PM2.5 / PM10 | `pct_days_unhealthy_for_sensitive_or_worse` = (USG + Unhealthy + Very Unhealthy + Hazardous days) / Days with AQI, with the summed count as numerator and `num_days_with_aqi` as denominator (both `metric_component`). Alternative: `median_aqi` (unit `score`, 0–500) | `health/epa/air_quality_days` |

Every column describes the same observed event, the county's daily AQI: the six category counts partition Days with AQI (subset hierarchy; they sum to it exactly on all 822 Georgia rows), the five pollutant counts are a second partition of the same days (they also sum to Days with AQI on all 822 rows), and Max / 90th percentile / Median are statistics over the same daily values (same-event variants). A share of days rather than a raw count is recommended as the key metric because coverage varies widely (see ETL Considerations): 403 of 822 Georgia rows have fewer than 300 AQI days. In gold the category counts are best long (`aqi_category` grain column with an `all` = Days with AQI total) or kept as wide counts; the pollutant partition would be a second categorical (`main_pollutant`) and cannot share a row with the category split (the file does not cross them), so either keep both wide or publish the pollutant days as wide count columns beside a long category. Decide at transform time; either way one family.

## Eras

### Era 1: 2000–2025 (one era; identical 18 columns in all 26 files, same order)

| Column | Description |
|--------|-------------|
| State | State name ("Georgia"); also "District Of Columbia", "Puerto Rico", "Virgin Islands", "Country Of Mexico" |
| County | County name, title case as EPA spells it ("DeKalb", "Muscogee") |
| Year | Calendar year (integer) |
| Days with AQI | Days in the year with a county daily AQI (1–366) |
| Good Days | Days with AQI 0–50 |
| Moderate Days | Days with AQI 51–100 |
| Unhealthy for Sensitive Groups Days | Days with AQI 101–150 |
| Unhealthy Days | Days with AQI 151–200 |
| Very Unhealthy Days | Days with AQI 201–300 |
| Hazardous Days | Days with AQI above 300 |
| Max AQI | Highest daily AQI of the year |
| 90th Percentile AQI | 90th percentile of the daily AQI values |
| Median AQI | Median daily AQI |
| Days CO | Days carbon monoxide was the main (highest-AQI) pollutant |
| Days NO2 | Days nitrogen dioxide was the main pollutant |
| Days Ozone | Days ozone was the main pollutant |
| Days PM2.5 | Days fine particulate matter was the main pollutant |
| Days PM10 | Days coarse particulate matter was the main pollutant |

There is no SO2 column in these files (the pollutant columns still sum to Days with AQI on every Georgia row).

#### Sample Data

Georgia rows (5 of 822, all years pooled):

| State   | County   | Year | Days with AQI | Good Days | Moderate Days | USG Days | Unhealthy Days | Very Unhealthy Days | Hazardous Days | Max AQI | 90th Percentile AQI | Median AQI | Days CO | Days NO2 | Days Ozone | Days PM2.5 | Days PM10 |
|---------|----------|------|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Georgia | Dawson   | 2001 | 241 | 160 | 66 | 14 | 1 | 0 | 0 | 156 | 87 | 46 | 0 | 0 | 241 | 0 | 0 |
| Georgia | Bibb     | 2016 | 366 | 184 | 177 | 5 | 0 | 0 | 0 | 147 | 66 | 50 | 0 | 0 | 77 | 289 | 0 |
| Georgia | Charlton | 2022 | 122 | 117 | 5 | 0 | 0 | 0 | 0 | 76 | 43 | 26 | 0 | 0 | 0 | 122 | 0 |
| Georgia | Floyd    | 2021 | 354 | 234 | 118 | 2 | 0 | 0 | 0 | 141 | 62 | 38 | 0 | 0 | 0 | 354 | 0 |
| Georgia | Gwinnett | 2015 | 365 | 215 | 146 | 3 | 1 | 0 | 0 | 154 | 64 | 45 | 0 | 0 | 119 | 246 | 0 |

#### Statistics

Georgia rows, 2000–2025 (822 rows):

| statistic | Days with AQI | Good | Moderate | USG | Unhealthy | Very Unhealthy | Hazardous | Max AQI | 90th Pct AQI | Median AQI | Days CO | Days NO2 | Days Ozone | Days PM2.5 | Days PM10 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| mean | 272.0 | 148.7 | 116.5 | 5.74 | 0.95 | 0.11 | 0.001 | 125.6 | 70.6 | 47.6 | 0.03 | 3.45 | 102.3 | 164.1 | 2.18 |
| min | 11 | 3 | 0 | 0 | 0 | 0 | 0 | 35 | 27 | 12 | 0 | 0 | 0 | 0 | 0 |
| median | 312 | 159 | 95 | 1 | 0 | 0 | 0 | 119 | 67 | 48 | 0 | 0 | 71 | 119 | 0 |
| max | 366 | 351 | 347 | 57 | 16 | 6 | 1 | 357 | 140 | 71 | 6 | 128 | 363 | 366 | 113 |

National files: 1,104 rows (2000) falling to 985 (2025).

#### Null Counts

No nulls in any column of any file (Georgia or national). No empty strings.

#### Categorical Columns

| Column | Distinct Values |
|--------|----------------|
| State | 54–55 values per year; 2025: Alabama … Wyoming (50 states), District Of Columbia, Puerto Rico, Virgin Islands, Country Of Mexico (2000–2006 have one more). Georgia = "Georgia" |
| County (Georgia) | 36 counties over 2000–2025, with years present: Bibb, Charlton, Chatham, Clarke, Clayton, Cobb, Dawson, DeKalb, Dougherty, Douglas, Floyd, Fulton, Glynn, Gwinnett, Hall, Henry, Houston, Lowndes, Murray, Muscogee, Pike, Richmond, Rockdale, Walker, Washington (all 26 years); Chattooga, Sumter (2000–2024); Coffee (2002–2025); Columbia (2005–2024); Coweta, Paulding (2000–2017); Wilkinson (2000–2016); Fayette, Spalding (2000–2008); Walton (2005–2008); Cherokee (2000–2002). No county has a gap inside its span. |

Georgia county rows per year: 2000 33, 2001 33, 2002 34, 2003 33, 2004 33, 2005–2008 35, 2009–2016 32, 2017 31, 2018–2024 29, 2025 26.

#### Suppression Markers

None. Every metric is an integer; there are no suppression or "no data" markers.

## ETL Considerations

- **Read from the zip in memory**; one member per zip. Filter `State == "Georgia"`.
- **County names, not codes.** `County` is a name ("DeKalb"), with no FIPS; map to `county_fips` with the shared county-name crosswalk (`add_county_fips`). All 36 Georgia names are standard county names; check "DeKalb" casing against the crosswalk.
- **Coverage is partial and uneven; this is the main accuracy risk.**
  - Only 26–35 of 159 counties have a row in any year (the doc's "25 Georgia counties have monitors" is low: 26 in 2025, 29 in 2018–2024, up to 35 in 2005–2008). Unmonitored counties have no row: absence is "not measured", never zero days.
  - `Days with AQI` ranges from 11 to 366. Half of Georgia rows (403 of 822) have fewer than 300 days and 175 fewer than 180, because many sites run seasonally (ozone season) or sample every third or sixth day (PM2.5), or start/stop mid-year (Paulding 2017: 11 days; Houston 2000: 21 days). Raw day counts (e.g. "Unhealthy Days") are therefore not comparable across counties or years; use shares of `Days with AQI`, and consider a minimum-coverage flag or note.
  - The monitor network changes over time (counties drop out in 2009, 2017–2018 and 2025), so a state-level sum across counties is a sum over a changing set of counties. Do not publish state sums of day counts; if a state row is wanted, it has to be defined (e.g. share of monitored county-days), and labeled.
- **Invariants to encode as quality checks** (hold on all 822 Georgia rows): the six category day counts sum to `Days with AQI`; the five pollutant day counts sum to `Days with AQI`; `Median AQI` ≤ `90th Percentile AQI` ≤ `Max AQI`; `Days with AQI` ≤ 366 (leap years 2000, 2004, …, 2024 reach 366).
- **AQI is a 0–500 index**, but Max AQI can exceed 500 in principle (not in Georgia; max 357, Richmond 2017). Unit for the AQI statistics: `score` with `value_min` 0 and no hard max, or `value_max` 500 with a note; decide before transform.
- **EPA regenerates the whole series** (members dated 2026-06-26, page "As of 2026-06-25"). Whether earlier years' AQI values are recomputed with the current breakpoints (EPA revised the PM2.5 AQI breakpoints in 2024 and the ozone breakpoints in 2015) is not stated in the file; unverified. Flag it in `limitations` until checked against EPA's AirData documentation, since a breakpoint change shifts category counts across years.
- `Year` matches the file name everywhere; derive `year` from the column and assert it equals the file year.
- Small cells: day counts are not about people; no suppression applies.

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| Year | fact_key | year | Calendar year |
| State | not_in_gold | — | Filter to "Georgia" |
| County | fact_key | county_fips | Name → FIPS via crosswalk; `county_name` is a dimension attribute |
| Days with AQI | fact_metric | num_days_with_aqi | `count`, denominator (`metric_component`) |
| Good Days … Hazardous Days | fact_metric (wide) or fact_categorical `aqi_category` + `num_days` (long) | num_days_good, num_days_moderate, num_days_unhealthy_sensitive, num_days_unhealthy, num_days_very_unhealthy, num_days_hazardous | `count`; partition of days with AQI |
| (derived) | fact_metric | pct_days_unhealthy_for_sensitive_or_worse | Proposed key metric, `proportion`; numerator = USG + Unhealthy + Very Unhealthy + Hazardous |
| Max AQI | fact_metric | max_aqi | `score` (0–500 index) |
| 90th Percentile AQI | fact_metric | aqi_90th_percentile | `score` |
| Median AQI | fact_metric | median_aqi | `score`; alternative key metric |
| Days CO, Days NO2, Days Ozone, Days PM2.5, Days PM10 | fact_metric | num_days_main_pollutant_co, …_no2, …_ozone, …_pm25, …_pm10 | `count`; a second partition of days with AQI |

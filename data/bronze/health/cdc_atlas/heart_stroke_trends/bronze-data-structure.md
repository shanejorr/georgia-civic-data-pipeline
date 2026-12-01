# heart_stroke_trends — Bronze Data Structure

## Overview

- Topic: heart_stroke_trends (shared bronze directory; `approved: false, retired: true` tombstone pattern)
- Source: cdc_atlas (CDC Division for Heart Disease and Stroke Prevention; Socrata `7b9s-s8ck`, "Rates and Trends in Heart Disease and Stroke Mortality Among US Adults (35+) by County, Age Group, Race/Ethnicity, and Sex – 2000-2019")
- Feeds: both atlas topics, `health/cdc_atlas/heart_disease_mortality` and `health/cdc_atlas/stroke_mortality` (docs/health-data-sources.md A3), if the gold design builds an annual series from it
- Files: 2 files (1 CSV + its Socrata metadata JSON)
- Unreadable files: none
- Year representation: `year` column, string. Annual rows `1999`–`2019` (21 single years: the file includes 1999 although titled 2000–2019); two trend rows per series labelled `1999 - 2010` and `2010 - 2019` (total percent change over the interval; the metadata text says "2000-2010, 2010-2019").
- Filename-to-data year offset: same (file named for the dataset title's 2000–2019)
- Detail levels: county only (159). No state row.
- Percentage scale: rates per 100,000 (`data_value_unit = per 100,000`); trend rows in percent, 0–100 scale, signed (`data_value_unit = %`)
- Checksums generated: 2026-10-24

## Source Provenance

(copied from `_provenance.md`)

- **Source URL**: https://data.cdc.gov/resource/7b9s-s8ck.csv?$limit=293560&$order=:id&$where=locationabbr='GA' (metadata: https://data.cdc.gov/api/views/7b9s-s8ck.json); listed on https://www.cdc.gov/heart-disease-stroke-atlas/about/
- **Retrieved**: 2026-10-24 (UTC)
- **Method**: scripted fetch, Socrata API (Georgia filter `locationabbr='GA'` in the query), `src/etl/health/cdc_atlas/download.py`; title checked; row count checked (292,560). Metadata `rowsUpdatedAt` 2022-02-18 (a fixed release).

## File Checksums

Generated: 2026-10-24

| File | SHA-256 |
|------|---------|
| heart_stroke_trends_2000_2019_7b9s-s8ck.csv | 9bfe9b5bd8c7586deb6cbb4836b08acfc1920f47071b7a939c06aca1560eeb1b |
| heart_stroke_trends_2000_2019_metadata_7b9s-s8ck.json | 63b3c8b73ddec67b738cbf4e1957e660a2a4fded3d36ba78520209db199385da |

## Summary

Annual county death rates among adults 35+, 1999–2019, from a Bayesian spatiotemporal model (smoothed over space, time and demographic group), age-standardized in 10-year age groups to the 2010 US population, with 95% credible intervals, for five conditions: all heart disease, coronary heart disease (CHD), heart failure, all stroke, and all cardiovascular disease (CVD). Each condition × county × age band × demographic series also has two total-percent-change rows (1999–2010, 2010–2019). Age is in two bands only (35–64, 65+; no all-ages-35+ row). Race and sex are NOT crossed: the race groups are given for both sexes combined, the sex groups for all races combined.

## Measure-Family Assessment

- **Families found**: 2 event families (heart disease death; stroke death), plus CVD which spans both, plus a trend statistic
- **Verdict**: SPLIT REQUIRED (this file is shared bronze; its rows divide between the two existing atlas topics; it should not become one topic on its own)

| Family | Event measured | topic values | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|--------------|----------------|--------------------|--------------------|
| 1 | heart disease death (adults 35+) | All heart disease ⊇ Coronary heart disease (CHD), Heart failure | data_value, confidence_limit_low/high | death rate per 100k | `heart_disease_mortality` (condition as a non-additive categorical: CHD and heart failure are subsets of all heart disease; criterion 3) |
| 2 | stroke death (adults 35+) | All stroke | same | death rate per 100k | `stroke_mortality` |
| 3 | cardiovascular death (heart disease + stroke + other CVD) | Cardiovascular disease (CVD) | same | death rate per 100k | none proposed in the doc: it overlaps both families; either add as a non-additive condition value in `heart_disease_mortality` (it is a superset, not a subset, so this is awkward) or a separate `cardiovascular_mortality` topic, or leave it in bronze |
| (stat) | change in the rate over an interval | the `1999 - 2010` / `2010 - 2019` rows | data_value (%), CIs | — | a different statistic with a different unit; if served, its own columns/topic (e.g. `pct_change`), not mixed into the rate column |

Note the methodological mismatch with the window files: this file is spatiotemporally smoothed annual rates in two age bands with credible intervals; the window files are 3-year age-adjusted, spatially smoothed, ages 35+ combined, no CIs. They are different estimates of the same event; the gold design must choose (doc A3: "the latest window, or a series built on the trends file"). Do not mix the two in one series.

## Eras

One era (single file).

### Era 1: 1999–2019

Columns (21):

| Column | Description |
|--------|-------------|
| year | `1999`…`2019`, or `1999 - 2010` / `2010 - 2019` (trend rows) |
| locationabbr | `GA` |
| locationdesc | County name WITHOUT "County" (e.g. `Berrien`) |
| geographiclevel | `County` |
| datasource | `NVSS` |
| class | `Cardiovascular Diseases` |
| topic | condition (5 values) |
| data_value | rate per 100,000 (annual) or total percent change (trend); `NA` when suppressed |
| data_value_unit | `per 100,000` / `%` |
| data_value_type | `Age-Standardized, Spatiotemporally Smoothed Rate` / `Total percent change` |
| data_value_footnote_symbol | `~` (suppressed) or the string `NA` |
| data_value_footnote | `Value suppressed` or `NA` |
| confidence_limit_low / confidence_limit_high | 95% credible interval; `NA` when suppressed |
| stratificationcategory1 / stratification1 | `Age group` / `Ages 35-64 years`, `Ages 65 years and older` |
| stratificationcategory2 / stratification2 | `Race` / race-ethnicity (6 values incl. Overall) |
| stratificationcategory3 / stratification3 | `Sex` / `Overall`, `Men`, `Women` |
| locationid | 5-digit county FIPS |

#### Sample Data (representative columns)

| year        | locationid | locationdesc | topic                        | data_value | data_value_type           | footnote | ci_low | ci_high | stratification1         | stratification2               | stratification3 |
|-------------|------------|--------------|------------------------------|------------|---------------------------|----------|--------|---------|-------------------------|-------------------------------|-----------------|
| 2002        | 13019      | Berrien      | All stroke                   | 506.9      | Age-Standardized, ... Rate | NA       | 400.3  | 612.8   | Ages 65 years and older | Overall                       | Women           |
| 2004        | 13061      | Clay         | Coronary heart disease (CHD) | NA         | Age-Standardized, ... Rate | ~        | NA     | NA      | Ages 65 years and older | White                         | Overall         |
| 2016        | 13151      | Henry        | All stroke                   | 8.7        | Age-Standardized, ... Rate | NA       | 7      | 11.4    | Ages 35-64 years        | Hispanic                      | Overall         |
| 1999 - 2010 | 13187      | Lumpkin      | Cardiovascular disease (CVD) | NA         | Total percent change      | ~        | NA     | NA      | Ages 65 years and older | American Indian/Alaska Native | Overall         |
| 1999        | 13165      | Jenkins      | Coronary heart disease (CHD) | 139.7      | Age-Standardized, ... Rate | NA       | 108.4  | 186.1   | Ages 35-64 years        | Overall                       | Overall         |

Fulton (13121), all races, both sexes, 2019: all heart disease 91.1 (35–64) / 887.9 (65+); all stroke 17.7 / 285.1; CHD 33.2 / 307.3; CVD 123.5 / 1,300.4; heart failure 19.6 / 383.5. 2010–2019 change, all heart disease 35–64: −18.2% (−24.8, −12.3).

#### Statistics

292,560 rows = 23 `year` values × 12,720 (159 counties × 5 conditions × 2 age bands × 8 race/sex series). No duplicate (year, locationid, topic, age, race, sex).

| statistic | rate rows (`per 100,000`, 267,120) | trend rows (`%`, 25,440) |
|-----------|-----------|----------|
| non-null  | 168,735   | 16,070   |
| null (`NA`) | 98,385  | 9,370    |
| mean      | 515.8     | −12.1    |
| min       | 2.5       | −74.8    |
| median    | 227.0     | −16.5    |
| max       | 3,943.4   | 218.1    |

No zero rates. `confidence_limit_low` min −87.1 and max 4,439.4 (trend CIs are signed).

#### Null Counts

No true nulls in any column (0 everywhere); suppression is the literal string `NA` in `data_value`, `confidence_limit_low`, `confidence_limit_high` (107,755 rows each), and `NA` also fills `data_value_footnote_symbol`/`data_value_footnote` on unsuppressed rows (184,805).

#### Categorical Columns

| Column | Distinct Values |
|--------|----------------|
| year | 1999, 2000, …, 2019 (12,720 each); `1999 - 2010` (12,720); `2010 - 2019` (12,720) |
| topic | All heart disease, All stroke, Cardiovascular disease (CVD), Coronary heart disease (CHD), Heart failure (58,512 each) |
| data_value_unit | `per 100,000` (267,120), `%` (25,440) |
| data_value_type | Age-Standardized, Spatiotemporally Smoothed Rate (267,120); Total percent change (25,440) |
| data_value_footnote_symbol | `NA` (184,805), `~` (107,755) |
| data_value_footnote | `NA` (184,805), `Value suppressed` (107,755) |
| stratification1 (Age group) | Ages 35-64 years (146,280), Ages 65 years and older (146,280) |
| stratification2 (Race) | American Indian/Alaska Native, Asian/Pacific Islander, Black (Non-Hispanic), Hispanic, White (36,570 each); Overall (109,710) |
| stratification3 (Sex) | Men (36,570), Women (36,570), Overall (219,420) |
| race × sex combinations | each race group only with sex Overall; Men/Women only with race Overall (8 series) |
| constants | locationabbr `GA`, geographiclevel `County`, datasource `NVSS`, class `Cardiovascular Diseases`, stratificationcategory1/2/3 `Age group`/`Race`/`Sex` |

County coverage in 2019 (non-suppressed of 318 = 159 × 2 age bands; same for every condition): AIAN 4, Asian/Pacific Islander 48, Black 237, Hispanic 85, White 305; Overall (3 sex series) 928 of 954.

#### Suppression Markers

| Column | Non-Numeric Values |
|--------|-------------------|
| data_value | `NA` (107,755) |
| confidence_limit_low | `NA` (107,755) |
| confidence_limit_high | `NA` (107,755) |

Suppression is identical across the five conditions (the same county × age × group cells are suppressed for every condition).

## ETL Considerations

- Read all columns as strings; `NA` is a suppression marker (and a filler in the footnote columns), not a value. polars' default inference would fail on `data_value` (mixed numeric / `NA`).
- `year` mixes single years and interval labels: split trend rows (`1999 - 2010`, `2010 - 2019`) from rate rows before casting `year`. 1999 is present though the doc's start is 2000; per the bronze rule it is kept as served, and the transform decides whether to drop it (the domain starts in 2000).
- Race categories: `Black (Non-Hispanic)`, and per the metadata White, AIAN and API are also non-Hispanic; `Asian/Pacific Islander` is a combined bucket → `asian_pacific_islander` (§5b).
- Age has two bands with no 35+ total: the bands cannot be summed (rates). A gold topic would carry an `age_group` categorical with no `all` value (a required single-select in the Data Explorer).
- Race and sex are not crossed; the demographic mapping is a single `demographic` per row (race group or sex group or all).
- `locationdesc` lacks the word "County" (unlike the window files): don't join on names.
- CIs are credible intervals from a Bayesian model; the trend rows' CIs are signed percents.
- Conditions overlap (CHD and heart failure ⊂ all heart disease; CVD ⊇ heart disease and stroke): never sum across `topic`.
- Not directly comparable with the 3-year window files (different model, age bands, standard population 2010 vs 2000).

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| year | fact_key | year | annual rows only; trend rows split off |
| locationabbr, geographiclevel, datasource, class | not_in_gold | — | constants |
| locationdesc | dimension_attribute | — | counties dimension |
| topic | fact_categorical | condition | non-additive; routes heart vs stroke rows |
| data_value | fact_metric | deaths_per_100k (key metric) | `rate_per_population`; `NA` → NULL |
| data_value_unit, data_value_type | not_in_gold | — | distinguish rate vs trend rows |
| data_value_footnote_symbol, data_value_footnote | not_in_gold | — | suppression flag |
| confidence_limit_low / confidence_limit_high | fact_metric | deaths_per_100k_ci_low / _ci_high | credible interval |
| stratificationcategory1/2/3 | not_in_gold | — | constants |
| stratification1 | fact_categorical | age_group | `35_64`, `65_plus`; no total |
| stratification2 | fact_key | demographic (race) | non-Hispanic groups; API combined |
| stratification3 | fact_key | demographic (sex) | `all`/`male`/`female` |
| locationid | fact_key | county_fips | FK to counties |
| (trend rows) | not_in_gold (or separate statistic) | pct_change_1999_2010 / pct_change_2010_2019 | design decision |

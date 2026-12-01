# miov_county — Bronze Data Structure

## Overview

- Topic: miov_county (shared bronze directory; `approved: false, retired: true` tombstone pattern)
- Source: cdc_miov (CDC Injury Center, Mapping Injury, Overdose, and Violence (MIOV), Socrata `psx4-wq38`)
- Feeds: `health/cdc_miov/overdose_deaths`, `suicide_deaths`, `homicide_deaths`, `firearm_deaths` (docs/health-data-sources.md F1)
- Files: 2 files (1 CSV snapshot + its Socrata metadata JSON), dated 2026-10-24; data periods 2019–2024 annual plus one trailing-12-month (TTM) period
- Unreadable files: none
- Year representation: `period` column, string: `2019` … `2024` (calendar year of death) or `TTM` (trailing 12 months; the window is in `ttm_date_range`: `June, 2025 to May, 2026` for five intents, `April, 2025 to March, 2026` for `Drug_OD`). File name carries the retrieval date (snapshot), not a data year.
- Filename-to-data year offset: not applicable (snapshot date in name; the dataset is edited in place monthly)
- Detail levels: county only (159 Georgia counties). No state row.
- Percentage scale: none; `rate` is deaths per 100,000 population (crude)
- Checksums generated: 2026-10-24

## Source Provenance

(copied from `_provenance.md`)

- **Source URL**: https://data.cdc.gov/resource/psx4-wq38.csv?$limit=7678&$order=:id&$where=st_geoid='13' (metadata: https://data.cdc.gov/api/views/psx4-wq38.json); listed on https://www.cdc.gov/injury-violence-data/data-vis/index.html
- **Retrieved**: 2026-10-24 (UTC)
- **Method**: scripted fetch, Socrata API (Georgia filter `st_geoid='13'` in the query), `src/etl/health/cdc_miov/download.py`; row count checked (6,678).
- **Data as of**: annual rows `data_as_of` 2026-05-14; TTM rows 2026-10-13 (metadata `rowsUpdatedAt` 2026-10-14). Update frequency per metadata: monthly.

## File Checksums

Generated: 2026-10-24

| File | SHA-256 |
|------|---------|
| miov_county_metadata_psx4-wq38_2026-10-24.json | 0e1c7eedd231eca4259e0735947652bf78cfb9d65000baeb6712a585f7ae8c1c |
| miov_county_psx4-wq38_2026-10-24.csv | 8e319472330714d89bf7ce7b71b05c22ad00d636ca185dee4b573f0bea29c20d |

## Summary

County deaths and crude death rates per 100,000 for six injury intents: unintentional or undetermined drug overdose (`Drug_OD`), all suicide, firearm suicide, all homicide, firearm homicide and all firearm deaths. Annual 2019–2024 (final) plus a provisional trailing 12 months. Where a county has 1–9 deaths, the count is published only as the string `1-9` and the rate comes from a Bayesian spatial model (`rate_m = 1`) with a 95% credible interval (`rate_m_ci`). The JSON file is the Socrata metadata as served (description, column descriptions, citation, update frequency).

## Measure-Family Assessment

- **Families found**: 4 (per the doc's intent families)
- **Verdict**: SPLIT REQUIRED into 4 topics, each reading this shared directory filtered on `intent`.

| Family | Event measured | intent values | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|---------------|----------------|--------------------|--------------------|
| 1 | unintentional or undetermined drug-overdose death | Drug_OD | count_sup, rate, rate_m, rate_m_ci | rate (deaths per 100k) | `overdose_deaths` |
| 2 | suicide death | All_Suicide ⊇ FA_Suicide | same | rate | `suicide_deaths` (firearm suicide as a subset value of a `method`-style categorical; criterion 3) |
| 3 | homicide death | All_Homicide ⊇ FA_Homicide | same | rate | `homicide_deaths` (firearm homicide as subset; criterion 3) |
| 4 | firearm death (any intent) | FA_Deaths | same | rate | `firearm_deaths` |

Within each family `count_sup` is the rate's numerator (but population is not served, so it cannot be a full `metric_component` pair without a population source), and `rate_m`/`rate_m_ci` are same-event variants (criterion 4) describing how the rate was produced. FA_Deaths overlaps FA_Suicide and FA_Homicide (it also includes unintentional, undetermined and legal-intervention firearm deaths), which is why it is its own topic rather than a sum. The sibling reports must cross-reference each other and `miov_tract_group`.

## Eras

One era (single snapshot file).

### Era 1: snapshot 2026-10-24

| Column | Description |
|--------|-------------|
| geoid | 5-digit county FIPS (string, e.g. `13121`) |
| name | County name with "County" (e.g. `Fulton County`) |
| st_geoid | State FIPS (`13`) |
| st_name | State name (`Georgia`) |
| intent | Indicator: All_Homicide, All_Suicide, Drug_OD, FA_Deaths, FA_Homicide, FA_Suicide |
| period | `2019`–`2024` or `TTM` |
| count_sup | Death count as a string: integer, `0`, or the range `1-9` (suppressed) |
| rate | Deaths per 100,000 (crude); modeled when `rate_m = 1`; `-999` when not available |
| rate_m | Modeled-rate flag, served as `0.000000000000000` / `1.000000000000000` |
| rate_m_ci | 95% credible interval `lo-hi` (e.g. `7.1-21.9`) for modeled rates; null for observed rates; `-999` when not available |
| data_as_of | Analysis date, ISO timestamp (`2026-05-14T00:00:00.000` annual; `2026-10-13T00:00:00.000` TTM) |
| ttm_date_range | TTM window label; null on annual rows |

#### Sample Data

| geoid | name             | st_geoid | st_name | intent       | period | count_sup | rate              | rate_m            | rate_m_ci | data_as_of              | ttm_date_range |
|-------|------------------|----------|---------|--------------|--------|-----------|-------------------|-------------------|-----------|-------------------------|----------------|
| 13257 | Stephens County  | 13       | Georgia | FA_Suicide   | 2023   | 1-9       | 12.40000000000000 | 1.000000000000000 | 7.1-21.9  | 2026-05-14T00:00:00.000 | null           |
| 13195 | Madison County   | 13       | Georgia | All_Suicide  | 2023   | 1-9       | 17.30000000000000 | 1.000000000000000 | 12.2-24.4 | 2026-05-14T00:00:00.000 | null           |
| 13095 | Dougherty County | 13       | Georgia | FA_Suicide   | 2020   | 1-9       | 10.20000000000000 | 1.000000000000000 | 6.5-16.0  | 2026-05-14T00:00:00.000 | null           |
| 13047 | Catoosa County   | 13       | Georgia | All_Homicide | 2024   | 1-9       | 5.500000000000000 | 1.000000000000000 | 2.4-12.3  | 2026-05-14T00:00:00.000 | null           |
| 13051 | Chatham County   | 13       | Georgia | FA_Deaths    | 2024   | 51        | 16.80000000000000 | 0.000000000000000 | null      | 2026-05-14T00:00:00.000 | null           |

Fulton (13121) 2024: All_Homicide 181 / 16.8; All_Suicide 157 / 14.5; FA_Deaths 250 / 23.2; FA_Homicide 148 / 13.7; FA_Suicide 95 / 8.8; Drug_OD 222 / 20.6.

#### Statistics

6,678 rows = 159 counties × 6 intents × 7 periods. No duplicate (geoid, intent, period).

| statistic  | count_sup (numeric rows only) | rate (incl. -999) | rate (excl. -999) |
|------------|-----------|------------|------------|
| count      | 2,487     | 6,678      | 6,436 |
| non-numeric| 4,191 (`1-9`) | 0      | — |
| min        | 0         | -999       | 0 |
| median     | 11        | 12.2 (incl.) | — |
| max        | 302       | 76.4       | 76.4 |

Per period × intent: 159 rows each; `1-9` rows per cell range 85–114 (e.g. 2024 Drug_OD 92, TTM FA_Suicide 114).

#### Null Counts

| Column | Nulls |
|--------|-------|
| rate_m_ci | 2,487 (every observed-rate row: count 0 or ≥10) |
| ttm_date_range | 5,724 (every annual row) |
| all other columns | 0 |

#### Categorical Columns

| Column | Distinct Values |
|--------|----------------|
| st_geoid / st_name | `13` / `Georgia` (6,678) |
| intent | All_Homicide, All_Suicide, Drug_OD, FA_Deaths, FA_Homicide, FA_Suicide (1,113 each) |
| period | 2019, 2020, 2021, 2022, 2023, 2024 (954 each), TTM (954) |
| rate_m | `0.000000000000000` (2,487), `1.000000000000000` (4,191) |
| data_as_of | `2026-05-14T00:00:00.000` (5,724), `2026-10-13T00:00:00.000` (954) |
| ttm_date_range | `June, 2025 to May, 2026` (795: five intents), `April, 2025 to March, 2026` (159: Drug_OD) |
| geoid / name | 159 counties (42 rows each) |

#### Suppression Markers

| Column | Non-Numeric / sentinel values |
|--------|-------------------|
| count_sup | `1-9` (4,191 rows; count suppressed, rate modeled) |
| rate | `-999` (242 rows, all `count_sup = 1-9`, `rate_m = 1`; modeled rate not available) |
| rate_m_ci | `-999` (242 rows, same rows); otherwise `lo-hi` strings (3,949 distinct) or null |

Pattern by row type: count `0` → rate 0, rate_m 0, CI null (1,113); count ≥10 → observed rate, rate_m 0, CI null (1,374); `1-9` → modeled rate, rate_m 1, CI `lo-hi` (3,949) or rate/CI `-999` (242).

## ETL Considerations

- `-999` in `rate` and `rate_m_ci` is a sentinel (no modeled rate available), not a value: NULL it (record on the manifest). It never appears as a count.
- `count_sup` is mixed: integer strings, `0` (real zero: rate also 0), and `1-9`. Gold: numeric count NULL for `1-9`, with a flag (e.g. `count_suppressed` or a `count_range` categorical); `zero_is_real=True` holds (zeros are true zeros).
- `rate_m` is served as a float string; cast to boolean/int.
- `rate_m_ci` must be split on the last `-` into low/high (values are positive, so a simple split works; guard against `-999`).
- `period = TTM` is not a calendar year. Options: separate `period_type` (annual / trailing_12_months) categorical plus a year label for the TTM end, or keep TTM out of the annual fact. The TTM window differs by intent (Drug_OD ends March 2026, others May 2026). TTM rows are provisional and change monthly: the snapshot date matters.
- Annual rows are final as of `data_as_of` 2026-05-14 but CDC may replace them; re-pull to a new dated file rather than overwrite.
- Rates are crude per 100,000 (not age-adjusted); unit `rate_per_population`. Population denominators are not served.
- `geoid` is a zero-padded 5-digit string; read as string. `name` is a dimension attribute.
- Intent overlaps: FA_Deaths ⊇ FA_Suicide ∪ FA_Homicide (plus other firearm intents); All_Suicide ⊇ FA_Suicide; All_Homicide ⊇ FA_Homicide. Never sum across intents.
- Drug_OD counts unintentional + undetermined overdoses only: label accordingly; not comparable with OASIS (E1) overdose counts.
- The intents' ICD-10 definitions are in CDC's data dictionary (linked from the landing page), not in this bronze.

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| geoid | fact_key | county_fips | FK to counties dimension |
| name | dimension_attribute | — | county_name |
| st_geoid, st_name | not_in_gold | — | constant |
| intent | fact_categorical | (per topic) e.g. `method` (`all`, `firearm`) in suicide/homicide topics; not needed in single-intent topics | routes rows to the 4 topics |
| period | fact_key | year (+ a `period_type` categorical for TTM) | TTM handling to decide |
| count_sup | fact_metric | num_deaths | NULL for `1-9`, plus a suppression flag |
| rate | fact_metric | deaths_per_100k (key metric) | `rate_per_population`; NULL `-999` |
| rate_m | fact_categorical / fact_metric flag | rate_modeled | boolean |
| rate_m_ci | fact_metric | deaths_per_100k_ci_low / _ci_high | split; NULL `-999` |
| data_as_of | not_in_gold | — | provenance (could feed a contract note) |
| ttm_date_range | not_in_gold or fact_categorical | — | needed if TTM rows are kept |

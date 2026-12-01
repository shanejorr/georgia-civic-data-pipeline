# miov_tract_group — Bronze Data Structure

## Overview

- Topic: miov_tract_group (shared bronze directory; `approved: false, retired: true` tombstone pattern)
- Source: cdc_miov (CDC Injury Center, Mapping Injury, Overdose, and Violence (MIOV), Socrata `4day-mt2f`, "Mapping Injury, Overdose, and Violence - Census Tract")
- Feeds: the later `..._tract_group` versions of `overdose_deaths`, `suicide_deaths`, `homicide_deaths`, `firearm_deaths` (docs/health-data-sources.md F1); they need a group -> tract crosswalk first
- Files: 2 files (1 CSV snapshot + its Socrata metadata JSON), dated 2026-10-24; data periods 2022–2024 annual plus one trailing-12-month (TTM) period
- Unreadable files: none
- Year representation: `period` column, string `2022`/`2023`/`2024` or `TTM` (window in `ttm_date_range`: `June, 2025 to May, 2026`, or `April, 2025 to March, 2026` for `Drug_OD`). File name carries the retrieval date.
- Filename-to-data year offset: not applicable (snapshot)
- Detail levels: census-tract group only (626 Georgia groups of merged 2020 tracts, each ≥10,000 people). No county or state rows.
- Percentage scale: none; `rate` is deaths per 100,000 (crude)
- Checksums generated: 2026-10-24

## Source Provenance

(copied from `_provenance.md`)

- **Source URL**: https://data.cdc.gov/resource/4day-mt2f.csv?$limit=16024&$order=:id&$where=st_geoid='13' (metadata: https://data.cdc.gov/api/views/4day-mt2f.json); listed on https://www.cdc.gov/injury-violence-data/data-vis/index.html
- **Retrieved**: 2026-10-24 (UTC)
- **Method**: scripted fetch, Socrata API (Georgia filter `st_geoid='13'` in the query), `src/etl/health/cdc_miov/download.py`; row count checked (15,024).
- **Data as of**: annual rows `data_as_of` 2026-06-22; TTM rows 2026-10-13. Metadata: update frequency monthly, temporal applicability 2022-01-01/present.

## File Checksums

Generated: 2026-10-24

| File | SHA-256 |
|------|---------|
| miov_tract_group_4day-mt2f_2026-10-24.csv | 5762070a3729ea3ac0e77ce09c79de78da0d6ea9642b77b98395a7e0b3057f1b |
| miov_tract_group_metadata_4day-mt2f_2026-10-24.json | 7417ee41119ce61d1f0227ca38153e2090202d6477ac4366c91a3ac954160b47 |

## Summary

Same six intents and columns as `miov_county` (unintentional/undetermined drug overdose, all and firearm suicide, all and firearm homicide, all firearm deaths; counts and crude rates per 100,000), at the level of CDC-defined groups of 2020 census tracts. Counts are almost all small: 78% of rows are `1-9` (modeled rate), and the largest published count is 22. This is the only federal sub-county source for suicide, homicide and firearm death rates.

## Measure-Family Assessment

- **Families found**: 4 (same as `miov_county`)
- **Verdict**: SPLIT REQUIRED into 4 topics (tract-group versions of overdose, suicide, homicide and firearm deaths), filtered on `intent`.

| Family | Event measured | intent values | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|---------------|----------------|--------------------|--------------------|
| 1 | unintentional/undetermined drug-overdose death | Drug_OD | count_sup, rate, rate_m, rate_m_ci | rate | `overdose_deaths_tract_group` |
| 2 | suicide death | All_Suicide ⊇ FA_Suicide | same | rate | `suicide_deaths_tract_group` |
| 3 | homicide death | All_Homicide ⊇ FA_Homicide | same | rate | `homicide_deaths_tract_group` |
| 4 | firearm death (any intent) | FA_Deaths | same | rate | `firearm_deaths_tract_group` |

Same membership reasoning as `miov_county` (rate key metric; count numerator without a served denominator; modeled flag and credible interval are same-event variants). Alternatively, the tract-group rows may become a second detail level of the four county topics, once a tract-group dimension exists; the doc's naming suggests separate `_tract_group` topics.

## Eras

One era (single snapshot file).

### Era 1: snapshot 2026-10-24

| Column | Description |
|--------|-------------|
| geoid | Tract-group id `GA-NNNN-NNNN` (12 characters, e.g. `GA-0076-0138`) |
| name | Comma-separated list of the member 2020 tract GEOIDs (1–12 tracts) |
| st_geoid / st_name | `13` / `Georgia` |
| intent | All_Homicide, All_Suicide, Drug_OD, FA_Deaths, FA_Homicide, FA_Suicide |
| period | `2022`, `2023`, `2024`, `TTM` |
| count_sup | Death count string: integer, `0`, `1-9`, or `10-15` |
| rate | Deaths per 100,000 (crude; modeled when `rate_m = 1`); `-999` when not available |
| rate_m | Modeled flag, `0.000000000000000` / `1.000000000000000` |
| rate_m_ci | 95% credible interval `lo-hi` for modeled rates; null for observed; `-999` when not available |
| data_as_of | `2026-06-22T00:00:00.000` (annual) / `2026-10-13T00:00:00.000` (TTM) |
| ttm_date_range | TTM window label; null on annual rows |

#### Sample Data

| geoid        | name (truncated)                                  | intent       | period | count_sup | rate              | rate_m            | rate_m_ci | data_as_of              | ttm_date_range          |
|--------------|----------------------------------------------------|--------------|--------|-----------|-------------------|-------------------|-----------|-------------------------|-------------------------|
| GA-0099-0119 | 13089021410, 13089021608, 13089021409              | Drug_OD      | 2024   | 1-9       | 27.70000000000000 | 1.000000000000000 | 13.5-56.9 | 2026-06-22T00:00:00.000 | null                    |
| GA-0084-0036 | 13139000206, 13139000203, 13139000601, ...         | All_Suicide  | 2024   | 1-9       | 16.70000000000000 | 1.000000000000000 | 11.4-24.5 | 2026-06-22T00:00:00.000 | null                    |
| GA-0076-0082 | 13135050584, 13135050630, 13135050629, 13135050614 | All_Homicide | 2023   | 0         | 0.000000000000000 | 0.000000000000000 | null      | 2026-06-22T00:00:00.000 | null                    |
| GA-0082-0024 | 13059140500, 13059140600, 13059150702, ...         | FA_Deaths    | 2024   | 1-9       | 17.30000000000000 | 1.000000000000000 | 8.9-33.4  | 2026-06-22T00:00:00.000 | null                    |
| GA-0126-0245 | 13121010538, 13121010537, 13121010531, ...         | All_Homicide | TTM    | 1-9       | 14.90000000000000 | 1.000000000000000 | 6.5-29.7  | 2026-10-13T00:00:00.000 | June, 2025 to May, 2026 |

#### Statistics

15,024 rows = 626 groups × 6 intents × 4 periods. No duplicate (geoid, intent, period).

| statistic | count_sup (numeric rows only) | rate (incl. -999) |
|-----------|-----------|------------|
| count     | 3,289     | 15,024     |
| non-numeric | 11,735 (`1-9` 11,730; `10-15` 5) | 0 |
| min       | 0         | -999       |
| median    | 0         | 11.8       |
| max       | 22        | 126.8      |

`1-9` rows per period × intent (626 rows each): 327 (2024 FA_Homicide) to 594 (TTM All_Suicide).

#### Null Counts

| Column | Nulls |
|--------|-------|
| rate_m_ci | 3,289 (observed-rate rows) |
| ttm_date_range | 11,268 (annual rows) |
| all other columns | 0 |

#### Categorical Columns

| Column | Distinct Values |
|--------|----------------|
| st_geoid / st_name | `13` / `Georgia` (15,024) |
| intent | All_Homicide, All_Suicide, Drug_OD, FA_Deaths, FA_Homicide, FA_Suicide (2,504 each) |
| period | 2022, 2023, 2024, TTM (3,756 each) |
| count_sup (all values) | `0` 3,081; `1-9` 11,730; `10` 84; `10-15` 5; `11` 39; `12` 28; `13` 14; `14` 15; `15` 10; `16` 6; `17` 5; `18` 2; `19` 2; `21` 2; `22` 1 |
| rate_m | `0.000000000000000` (3,289), `1.000000000000000` (11,735) |
| data_as_of | `2026-06-22T00:00:00.000` (11,268), `2026-10-13T00:00:00.000` (3,756) |
| ttm_date_range | `June, 2025 to May, 2026` (3,130), `April, 2025 to March, 2026` (626: Drug_OD) |
| geoid | 626 groups (24 rows each), `GA-0001-0004` … `GA-0136-0016` |

#### Suppression Markers

| Column | Non-Numeric / sentinel values |
|--------|-------------------|
| count_sup | `1-9` (11,730), `10-15` (5: a range, with a modeled rate; e.g. GA-0086-0005 Drug_OD 2022 and 2023) |
| rate | `-999` (1,042 rows, all `1-9`, modeled rate unavailable) |
| rate_m_ci | `-999` (same 1,042 rows) |

Pattern: `0` → rate 0, rate_m 0, CI null (3,081); count 10+ numeric → observed rate, rate_m 0 (208); `1-9`/`10-15` → modeled rate + CI (10,693) or `-999` (1,042).

## ETL Considerations

- Same sentinels as the county file: `-999` in `rate`/`rate_m_ci` → NULL; `count_sup` ranges `1-9` and `10-15` → NULL count with a range flag (note the second range value, absent at county level).
- Geography: `geoid` is a CDC group id, not a Census GEOID. `name` lists member tracts: 2,791 distinct 2020 tracts across 626 groups (sum of members = 2,791, so each tract is in exactly one group); all are in `_dimensions/tracts`. The 5 dimension tracts in no group are water/special tracts `13039990000`, `13051990000`, `13127990000`, `13179990000`, `13191990000`. 26 groups span two or more counties, so a group does not nest in a county.
- A group -> tract crosswalk (or a tract-group dimension) is needed before gold; it can be derived from `name` deterministically. Rates must not be pushed down to member tracts.
- `period = TTM` handling as for the county file; annual rows are 2022–2024 only (metadata temporal applicability starts 2022).
- Rates are crude per 100,000; population denominators not served; never sum across intents (overlaps as in `miov_county`).
- Very sparse: 78% modeled rates; small groups with wide credible intervals (e.g. `39.3-107.2`). Contract `limitations` should say so.

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| geoid | fact_key | tract_group_id | FK to a future tract-group dimension |
| name | dimension_attribute | — | member tract list → crosswalk/dimension |
| st_geoid, st_name | not_in_gold | — | constant |
| intent | fact_categorical | (per topic) e.g. `method` | routes rows to topics |
| period | fact_key | year (+ `period_type` for TTM) | |
| count_sup | fact_metric | num_deaths | NULL for ranges; suppression flag |
| rate | fact_metric | deaths_per_100k (key metric) | NULL `-999` |
| rate_m | fact_metric flag | rate_modeled | boolean |
| rate_m_ci | fact_metric | deaths_per_100k_ci_low / _ci_high | split; NULL `-999` |
| data_as_of | not_in_gold | — | provenance |
| ttm_date_range | not_in_gold or fact_categorical | — | if TTM rows are kept |

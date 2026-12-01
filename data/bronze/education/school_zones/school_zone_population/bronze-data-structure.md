# school_zone_population — Bronze Data Structure

## Overview

- Topic: school_zone_population (`education/school_zones/school_zone_population`)
- Source: U.S. Census Bureau, American Community Survey 5-year estimates
  (2020-2024 vintage), Census data API, table B01001 (Sex by Age)
- Files: 3 JSON files, the same 14 variables for three geographies:
  - `acs5_2024_block_groups_b1.json`: all 7,446 Georgia block groups (2020
    boundaries);
  - `acs5_2024_districts_b1.json`: Georgia's 182 ACS school districts (all
    unified: the 180 standard districts, Fort Stewart's DoDEA district
    `00003` and the "Remainder of Georgia" balance `99999`; 2024 boundaries);
  - `acs5_2024_counties_b1.json`: the 159 counties.
- Unreadable files: none
- Year representation: the ACS vintage end year, in the filename only. No year
  column. The gold `year` is the school year of the attendance zones
  (2027 = 2026-27), taken from the crosswalk, as `school_zone_income` does.
- Filename-to-data year offset: the vintage 2024 pools survey responses from
  2020-2024; no year column to compare
- Detail levels: block group, school district, county. Gold is at
  school-zone level (school rows): a zone that is its whole school district
  (or whole county) takes that geography's published figures; every other
  zone is built from block groups through the
  `school_attendance_zone_block_groups` crosswalk.
- Percentage scale: no percentages. Person counts and their 90% margins of
  error.
- Checksums generated: 2026-10-07

### Gold inputs (checksummed below by relative path)

The transform also reads three gold files. They are not copied here; they are
checksummed in the table below by their path relative to this folder, so the
freshness gate fails when any of them is rebuilt and this analysis must be
re-checked:

1. `../../../../gold/education/school_attendance_zone_block_groups/year=2027/schools.parquet`:
   the block-group crosswalk. One row per (school, grade, 2020 block group)
   with `pct_of_block_group_population` (the population weight) and
   `pct_of_block_group_area`, the share of the block group's 2020 **land**
   area in the zone (block `land_area_m2` times the block's zone weight, over
   the block group's summed block land; checked 2026-10-07 in the crosswalk
   transform's `district_rows` and `tract_totals`). 139,190 rows, 1,945 school
   zones in 175 districts, 7,257 block groups. Its own inputs and checksums
   are in `../school_attendance_zone_block_groups/bronze-data-structure.md`;
   the transform also refuses a crosswalk written after its last validation.
2. `../../../../gold/_dimensions/block_groups.parquet`: the global block-group
   dimension; `land_area_sq_mi` (2020 TIGER land, 3 decimals; matches the
   2020 blocks' summed `land_area_m2` within 0.0005 sq mi for every block
   group). 5 block groups have no land (water only).
3. `../../../../gold/education/school_attendance_zones/year=2027/zones.parquet`:
   the zone polygons; only `area_sq_mi` is read, for the check that a zone's
   land area does not exceed its polygon's area.

## Source Provenance

From `_provenance.md` (written by `download.py`):

- **Source URL**: `https://api.census.gov/data/2024/acs/acs5`
  (`for=block group:*&in=state:13&in=county:*&in=tract:*`;
  `for=school district (unified):*&in=state:13`; `for=county:*&in=state:13`)
- **Retrieved**: 2026-10-07 (UTC)
- **Method**: scripted fetch,
  `uv run python -m src.etl.education.school_zones.school_zone_population.download`
  (keyed with `CENSUS_API_KEY` from `.env`; existing files skipped unless
  `--force`). Before fetching, every pinned cell's estimate and margin label is
  checked against `https://api.census.gov/data/2024/acs/acs5/groups/B01001.json`;
  a mismatch stops the download.
- **License**: U.S. public domain (U.S. Census Bureau)

## File Checksums

Generated: 2026-10-07

| File | SHA-256 |
|------|---------|
| acs5_2024_block_groups_b1.json | df6ef2738ea229a38fa97a5c053675b5ff3cfb7f5cc2f498b403af698c5b54cb |
| acs5_2024_counties_b1.json | 174c3fb78183008b98173dbe65362cd933e04565de917d0d6ee960c81fb909a0 |
| acs5_2024_districts_b1.json | 42cd9a570a4237cb8103dfd2433204e07d96813cd6d2a76d5a65418cab221573 |
| ../../../../gold/education/school_attendance_zone_block_groups/year=2027/schools.parquet | 9d5c06bda2af8ae5fd272e9bad36d641bb9331990d41e99387860d3e787f44ae |
| ../../../../gold/_dimensions/block_groups.parquet | b18e23d810e3749482b3df2d480520c324aa4fc1a4ffe5f1180b88b02346329c |
| ../../../../gold/education/school_attendance_zones/year=2027/zones.parquet | 4bbf7ecfd6c3de3da5ac6367bcd8263012fcd8b53a2fe9c25a65ef3e70abc9cd |

## Summary

The resident population of Georgia's 2020 census block groups, school
districts and counties, all ages and ages 5-17 (school age), from ACS table
B01001: the total population (`B01001_001`) and the six sex-by-age cells that
make up 5-17 (male and female 5 to 9, 10 to 14, 15 to 17 years), each with a
90% margin of error. Block groups are the smallest areas the ACS publishes
age for; their counts are placed in school attendance zones by the
crosswalk's 2020 population shares. The district and county figures are
served as published for a zone that is its whole district or county.

## Measure-Family Assessment

- **Families found**: 1
- **Verdict**: SINGLE TOPIC

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | Residents living in a school's attendance zone (ACS 2020-2024 period estimate), by age bracket | num_population (+ moe), population_per_sq_mi (+ moe), land_area_sq_mi | num_population | school_zone_population |

`num_population` is the key metric (Shane, 2026-10-07). The 5-17 count is a
subset of the total (subset hierarchy: the `age_bracket` categorical, `all`
the total row), not a different event. Density is a same-event variant (the
same residents per square mile of the zone's land); land area is the density's
base, a plain metric column (Shane, 2026-10-07: no `metric_component`).

## Eras

Single era: one vintage, three geographies, the same pinned variables.

### Era 1: 2024 vintage (2020-2024 ACS 5-year)

`acs5_2024_block_groups_b1.json`: 7,446 rows, 19 columns (API JSON: row 0 is
the header; every value is a string).

| Column | Description |
|--------|-------------|
| NAME | e.g. `Block Group 1; Census Tract 9201.01; Bryan County; Georgia` |
| B01001_001E / M | Total population, estimate / 90% MOE (`all`) |
| B01001_004E / M | Male, 5 to 9 years |
| B01001_005E / M | Male, 10 to 14 years |
| B01001_006E / M | Male, 15 to 17 years |
| B01001_028E / M | Female, 5 to 9 years |
| B01001_029E / M | Female, 10 to 14 years |
| B01001_030E / M | Female, 15 to 17 years |
| state, county, tract, block group | GEOID parts; `block_group_geoid` = state + county + tract + block group (12 digits, zero-padded strings) |

The district file's geography columns are `state` + `school district
(unified)` (the 5-digit Census school district code, the districts
dimension's `district_census_id`); the county file's `state` + `county`.

#### Sample Data (selected columns)

```
NAME                                                        B01001_001E B01001_001M B01001_004E B01001_004M B01001_030E B01001_030M
Block Group 1; Census Tract 9201.01; Bryan County; Georgia  1746        424         59          101         70          73
Block Group 2; Census Tract 404.21; Clayton County; Georgia 1689        774         38          66          81          129
Block Group 2; Census Tract 201.10; Houston County; Georgia 1880        830         0           14          0           14
Block Group 1; Census Tract 2.02; Floyd County; Georgia     2058        504         28          34          24          32

Catoosa County School District, Georgia  68634  -555555555  1820  313  1460  107
Barrow County School District, Georgia   89751  204         3145  362  1955  49
Ben Hill County, Georgia                 17089  -555555555  386   223  384   125
```

#### Statistics

| | block groups | districts | counties |
|---|---|---|---|
| rows | 7,446 | 182 | 159 |
| B01001_001E sum | 10,940,407 | 10,940,407 | 10,940,407 |
| 5-17 (six cells) sum | 1,905,268 | 1,905,268 | 1,905,268 |
| B01001_001E median / max | 1,340 / 7,292 | 21,398 / 964,548 | 24,208 / 1,076,561 |
| rows with B01001_001E = 0 | 14 | 0 | 0 |
| B01001_001M median (real margins only) | 430 | 79 (53 districts) | 222 (2 counties) |

All three files add to the same state totals: block groups nest exactly in
tracts, counties and the state, and the ACS districts tile the state. The six
5-17 cells never exceed the total in any row.

#### Null Counts and Sentinels

No JSON nulls in any file.

| Column | block groups | districts | counties |
|--------|--------------|-----------|----------|
| B01001_001M | none | -555555555 on 129 of 182 | -555555555 on 157 of 159 |
| every other cell (E and M) | none | none | none |

`-555555555` means the estimate is **controlled**: fixed to the official
population estimates, so the Census publishes no sampling error for it. It
appears only on the total-population margin of districts and counties (the
two counties with a real margin are Taliaferro and Webster, 222 each; the 53
districts with one include Atlanta City, 154, and Fort Stewart, 713). Block
groups are not control areas: every block-group margin is a number (the
14 empty block groups carry the zero-estimate margin, 14).

#### Categorical Columns

Geography parts only: `state` is always `13`; 159 counties; 1,989 distinct
6-digit tract codes (2,796 tracts with county); `block group` 0-6 (block
group 0 is the water-only block group of a coastal or lake tract).

## ETL Considerations

- **Strict numeric casts.** Every value cell is a numeric string; the only
  missingness is the `-555555555` sentinel on district and county total
  margins. NULL it via `_acs.null_sentinels` (manifest mask), never coerce
  silently.
- **Controlled margins.** A whole-district or whole-county zone that takes
  its district's (county's) published total takes a controlled estimate in
  most cases (129 districts, 157 counties): its `all` margin is NULL, with a
  `null_meaning` saying why. The census `population_by_age` topic serves the
  same cells the same way (NULL margin, "controlled estimate").
- **5-17 margin.** Root sum of squares of the six cell margins (the census
  topic's `5_17` method, Census zero-estimate rule within the bracket), then
  rolled up across block groups like `school_zone_income`'s `_weighted_var`.
  B01001 publishes no 5-17 margin of its own.
- **Block-group weights.** Use `pct_of_block_group_population` (person data).
  A crosswalk block group with no 2020 population has a NULL population
  share; if the ACS reports people there, they need another basis (land
  share) or they are lost: count them and fail if any would be dropped.
- **District mapping.** ACS district codes map to `district_code` through the
  districts dimension's standard districts (`_acs.load_standard_district_map`);
  `00003` (Fort Stewart) and `99999` (Remainder of Georgia) have no standard
  district and are used by no zone.
- **Land area.** From the block-group dimension times the crosswalk's land
  share, the same method for every zone (including whole-district and
  whole-county zones, so densities are comparable). Water-only block groups
  carry a NULL area share and 0 land.
- **Checks available from the bronze.** Totals agree across the three files
  (10,940,407); district 5-17 totals can be compared with
  `census/population_by_age` gold for 2024 (same cells, same vintage).

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| state + county + tract + block group | not_in_gold | — | the block-group key joining bronze to the crosswalk; gold rows are school zones |
| school district (unified) | not_in_gold | — | joined to `district_code` via the districts dimension for whole-district zones |
| county (counties file) | not_in_gold | — | county FIPS of whole-county zones |
| NAME | not_in_gold | — | labels |
| B01001_001E / M | fact_metric | num_population (+ _moe), `age_bracket = all` | count; zone sum of weighted block groups, or the published figure |
| B01001_004/005/006/028/029/030 E / M | fact_metric | num_population (+ _moe), `age_bracket = 5_17` | the six cells summed; margins by root sum of squares |
| (derived) | fact_categorical | age_bracket | `all` (total row) and `5_17`, the census `population_by_age` vocabulary |
| (derived) | fact_metric | population_per_sq_mi (+ _moe) | `rate_per_area`; num_population / land_area_sq_mi |
| (gold dimension x crosswalk) | fact_metric | land_area_sq_mi | `area`; same on a zone's two rows |
| (crosswalk) | fact_key | district_code, school_code, zone_level | the zone grain, from the crosswalk |

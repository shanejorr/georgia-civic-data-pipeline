# school_zone_income — Bronze Data Structure

## Overview

- Topic: school_zone_income (`education/school_zones/school_zone_income`)
- Source: U.S. Census Bureau, American Community Survey 5-year estimates
  (2020-2024 vintage), Census data API
- Files: 3 JSON files, the same variables for three geographies, all
  households:
  - `acs5_2024_block_groups_b1.json`: all 7,446 Georgia block groups (2020
    boundaries);
  - `acs5_2024_districts_b1.json`: Georgia's 182 ACS school districts (all
    unified: the 180 standard districts, Fort Stewart's DoDEA district and
    the "Remainder of Georgia" balance; 2024 boundaries);
  - `acs5_2024_counties_b1.json`: the 159 counties.
- Unreadable files: none
- Year representation: the ACS vintage end year, in the filename only. No year
  column. Dollars are 2024 inflation-adjusted. The gold `year` is the school
  year of the attendance zones (2027 = 2026-27), taken from the crosswalk.
- Filename-to-data year offset: the vintage 2024 pools survey responses from
  2020-2024; no year column to compare
- Detail levels: block group, school district, county. Gold is at
  school-zone level (school rows): a zone that is its whole school district
  (or whole county) takes that geography's published figures; every other
  zone is built from block groups through the
  `school_attendance_zone_block_groups` crosswalk.
- Percentage scale: no percentages. Counts (households), dollars (aggregate and
  median income) and their 90% margins of error.
- Checksums generated: 2026-10-04

### Second input (gold, not bronze)

The block-group-to-zone weights come from the `school_attendance_zone_block_groups`
crosswalk gold (`data/gold/education/school_attendance_zone_block_groups/year=2027/schools.parquet`):
one row per (school, grade, 2020 block group) with
`pct_of_block_group_households`. It is read by the transform, not copied here;
its inputs and checksums are in `../school_attendance_zone_block_groups/bronze-data-structure.md`.
Every crosswalk block group is in this bronze (7,257 of the 7,446).

### History of this folder

Until 2026-10-03 this topic was built from tract files (B19001/B19025 and race
iterations B-I, S1901) and 2020 DHC block households by race. Shane chose
block groups and all households only after the tracts-vs-block-groups
comparison; those files were retired from this folder. On 2026-10-04 Shane
asked that zones covering a whole school district or county use that
geography's own figures; the district and county files were added.

## Source Provenance

From `_provenance.md` (written by `download.py`):

- **Source URL**: `https://api.census.gov/data/2024/acs/acs5`
  (`for=block group:*&in=state:13&in=county:*&in=tract:*`;
  `for=school district (unified):*&in=state:13`; `for=county:*&in=state:13`)
- **Retrieved**: block groups 2026-10-03, districts and counties 2026-10-04
  (UTC; `_provenance.md` was regenerated on 2026-10-04)
- **Method**: scripted fetch,
  `uv run python -m src.etl.education.school_zones.school_zone_income.download`
  (keyed with `CENSUS_API_KEY` from `.env`; existing files skipped unless `--force`)
- **License**: U.S. public domain (U.S. Census Bureau)

## File Checksums

Generated: 2026-10-04

| File | SHA-256 |
|------|---------|
| acs5_2024_block_groups_b1.json | 097534f11a1399306d68d4cfbeec588ab7e62c7eb8395cc66e9e8151d1074683 |
| acs5_2024_counties_b1.json | 9f30d1d196a68f34012ac99ff2b26022a345f3234912132c104a5cc4d3a6e78e |
| acs5_2024_districts_b1.json | 8dd4c64cc0d4f547d1f54ea583b2939659de8217e20dde24d0c7c5d3358050ad |

## Summary

Household income of Georgia's school districts and counties (served as
published for zones that are a whole district or county) and of its 2020
census block groups, the smallest areas the
ACS publishes income for, in the form needed to build it for other areas: the
number of households in each of 16 income brackets (B19001, under $10,000
through $200,000 or more) and the households' aggregate income (B19025), each
with a 90% margin of error, for all households. A median cannot be added across
areas, so the zone median is interpolated from the zone's bracket distribution
and the zone mean is aggregate income over households. The published block-group
median (B19013) is pulled to check the derivation only.

## Measure-Family Assessment

- **Families found**: 1
- **Verdict**: SINGLE TOPIC

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | Household income in the past 12 months of the households living in a school's attendance zone | median_household_income (+ moe), mean_household_income (+ moe), num_households (+ moe) | median_household_income | school_zone_income |

The median is the key metric; the mean is a same-event variant;
`num_households` is the base. Bracket counts and the aggregate are inputs, not
served columns.

## Eras

Single era: one vintage, three geographies, the same pinned variables.

### Era 1: 2024 vintage (2020-2024 ACS 5-year)

`acs5_2024_block_groups_b1.json`: 7,446 rows, 43 columns.

| Column | Description |
|--------|-------------|
| NAME | e.g. `Block Group 3; Census Tract 9701; ... County; Georgia` |
| B19001_001E / M | Households, estimate / 90% MOE |
| B19001_002E / M … _017E / M | Households by income bracket: _002 under $10,000; _003 $10,000-14,999; _004 $15,000-19,999; _005 $20,000-24,999; _006 $25,000-29,999; _007 $30,000-34,999; _008 $35,000-39,999; _009 $40,000-44,999; _010 $45,000-49,999; _011 $50,000-59,999; _012 $60,000-74,999; _013 $75,000-99,999; _014 $100,000-124,999; _015 $125,000-149,999; _016 $150,000-199,999; _017 $200,000 or more |
| B19025_001E / M | Aggregate household income (2024 dollars) |
| B19013_001E / M | Published median household income (check input only) |
| state, county, tract, block group | GEOID parts; `block_group_geoid` = state + county + tract + block group (12 digits, zero-padded strings) |

#### Sample Data (selected columns)

```
B19001_001E B19001_001M B19001_002E B19001_017E B19025_001E B19013_001E B19013_001M
482         111         41          6           24293900    38676       11713
694         230         19          19          56160300    74600       18512
954         189         0           152         109552700   93813       25137
583         222         33          0           38842700    49878       28195
```

#### Statistics

- Households: sum 4,074,366 (equals the tract files' total); median 507 per
  block group, max 2,584; 22 block groups with none.
- The 16 brackets add to B19001_001E in every block group (asserted by the
  transform).

#### Null Counts and Sentinels

| Column | JSON null | Sentinels |
|--------|-----------|-----------|
| B19001 (all cells) | 0 | none |
| B19025_001E / M | 16 / 16 (aggregate withheld with households present) | -666666666 / -222222222 on 22 (the 22 block groups with no households) |
| B19013_001E | 0 | -666666666 on 667 (median not computed); top-code 250001 on 86, bottom-code 2499 on 4 (real, kept) |
| B19013_001M | 0 | -222222222 on 667, -333333333 on 90 (margin not appropriate for a coded median) |

#### Categorical Columns

Geography parts only (state `13`; 159 counties; 2,796 tracts).

### `acs5_2024_districts_b1.json` and `acs5_2024_counties_b1.json`

Same 38 variables (+ NAME) as the block-group file; geography columns
`state` + `school district (unified)` (5-digit Census school district code,
the districts dimension's `district_census_id`) or `state` + `county`.

| File | Rows | Households (sum / median / min / max) | Published median range |
|------|------|----------------------------------------|------------------------|
| districts | 182 | 4,074,366 / 8,255 / 588 / 322,314 | 28,380-143,784 |
| counties | 159 | 4,074,366 / 8,941 / 588 / 462,481 | 28,380-143,784 |

```
NAME                                   B19001_001E B19001_001M B19025_001E B19013_001E B19013_001M
Troup County School District, Georgia  26904       475         2260216300  56776       2603
Appling County School District, Georgia 7178       297         462546700   46651       6244
Appling County, Georgia                7178        297         462546700   46651       6244
```

- No JSON nulls, no sentinels, no coded (2499 / 250001) medians in either
  file; the 16 brackets add to households in every row; both files'
  households add to the state total (the block groups' total).
- Two district rows have no standard district: `00003` Fort Stewart School
  District (DoDEA; 2,186 households) and `99999` Remainder of Georgia (2,827
  households). No zone uses them.

## ETL Considerations

- **Sentinels -> NULL** with `manifest.record_masked` (threshold -222,222,222);
  JSON null stays NULL.
- **Aggregates are withheld for 16 block groups with households** (JSON null): a
  zone holding them has no complete aggregate. The transform publishes the mean
  only where such block groups hold at most 1% of the zone's households.
- **The median is never needed from B19013** (8.7% of block groups have none); the
  brackets are complete everywhere.
- **Block groups add up to tracts** exactly for households and every bracket
  (verified 2026-10-03 against the tract files), so the block-group build
  reproduces any whole-tract figure.
- **The top bracket is open-ended**: a block-group zone median in it is
  top-coded 200001. Published district and county medians are served as
  published (the transform hard-fails on a coded one).
- **Whole districts and counties** take the district or county file's
  figures; the district file joins on `district_census_id` through the
  districts dimension's standard districts (all 180 present, asserted).
- **Zero-household block groups** (22) carry sentinel aggregates; they add
  nothing to a zone and are not "withheld".

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| state + county + tract + block group | not_in_gold | — | `block_group_geoid`; joins the crosswalk, then aggregated away (gold is per school zone) |
| NAME | not_in_gold | — | Label |
| B19001_001E / M | fact_metric | num_households / num_households_moe | District/county file: as published. Block groups: weighted sum over the zone's block groups (unit count) |
| B19001_002E-_017E / M | not_in_gold | — | Bracket inputs to the interpolated median and its margin |
| B19025_001E / M | not_in_gold | — | Numerator of the mean (mean_household_income / _moe) |
| B19013_001E / M (district, county files) | fact_metric | median_household_income / _moe | As published, for whole-district/county zones; key metric |
| (derived) | fact_metric | median_household_income / _moe | Block-group zones: interpolated from the zone's weighted bracket distribution; key metric |
| (derived) | fact_metric | mean_household_income / _moe | aggregate / households |
| B19013_001E / M (block-group file) | not_in_gold | — | Check only: interpolation accuracy and margin comparison |
| (derived) | fact_categorical | estimate_source | school_district / county / block_groups; not part of the grain |
| (crosswalk gold) district_code, school_code, zone_level, year | fact_key / fact_categorical | same | From the crosswalk |
| (crosswalk gold) per-grade block-group sets | fact_categorical | zone_differs_by_grade | Not part of the grain |

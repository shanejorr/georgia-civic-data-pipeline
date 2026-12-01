# population_by_race — Bronze Data Structure

## Overview

- Topic: population_by_race
- Source: acs (U.S. Census Bureau data API, ACS 5-year detailed table B03002)
- Files: 20 files spanning vintages 2020–2024 (5 vintages × 4 geography levels)
- Unreadable files: none
- Year representation: ACS vintage in the filename (`acs5_{vintage}_{level}_b1.json`);
  the vintage is the 5-year period's END year (2024 = 2020–2024 pooled). No
  year column inside the files.
- Filename-to-data year offset: same (filename vintage = gold `year`)
- Detail levels: state, county, district (Census unified school district),
  tract
- Percentage scale: n/a — all values are population counts (estimates + MOEs)
- Checksums generated: 2026-08-03

## Source Provenance

- **Source URL**: `https://api.census.gov/data/{vintage}/acs/acs5`
  (`get=NAME,B03002_001E,...&for={level}` per `_api.LEVEL_GEOGRAPHY`)
- **Retrieved**: 2026-08-03 (UTC)
- **Method**: scripted fetch — `uv run python -m
  src.etl.census.acs.population_by_race.download` (idempotent skip-existing;
  authenticated with `CENSUS_API_KEY` from the gitignored `.env`; see
  `_provenance.md`)
- **License**: U.S. public domain (U.S. Census Bureau)

## File Checksums

Generated: 2026-08-03

| File | SHA-256 |
|------|---------|
| acs5_2020_counties_b1.json | c901426c50341b2d5f0039524a9a3997f2fe21c34e5a581de4eb840b568b1284 |
| acs5_2020_districts_b1.json | 2e597668411e21602d900666be45c1f0631224eb3ed4fba10b2aca2b37de0f2c |
| acs5_2020_states_b1.json | a79e6fabc855541a19cebdf97bed7b0f2a5e37b213f3bd1c78393c518008d051 |
| acs5_2020_tracts_b1.json | a0ad4ee2ec11f96d91572ae22132bf3d690604147faa24c30b911ac0e169ac8d |
| acs5_2021_counties_b1.json | 8163235e19c5d03df8116ab2c629833394dc74aa120334de5c457ed5d259f8a8 |
| acs5_2021_districts_b1.json | 73e4aa2051cf5bce92d522355b6a509b68606a077be7639dfb2568d94a48c484 |
| acs5_2021_states_b1.json | 177938630341054286a36db995836d16975525260461fb660d16688873b9c43e |
| acs5_2021_tracts_b1.json | 7e0e29517aebead2e775ceddb11e2dea7ef67a3a47218950ae0bdc38e778e315 |
| acs5_2022_counties_b1.json | 65042f7b792d404b80d811b8a416ce426218a296e926ae7664e12329718e80f7 |
| acs5_2022_districts_b1.json | ee9b7a56de7b480c6392bab0695126c19f0f68a2d02c3cecb22ed2eb5da04b7a |
| acs5_2022_states_b1.json | bd1bb6cbf2f20b92e1d62913501b5558ed95e2671056f8212659ff358b61b6f7 |
| acs5_2022_tracts_b1.json | 5ed26c4e9cb970467f1d1312af121d3c10b93fded347d2de29b46e07bb1e9951 |
| acs5_2023_counties_b1.json | 1b3bd58a4a44a26a483d1a2b3954765e8288c1f8dd53c607f50a1f0d25d1a6c7 |
| acs5_2023_districts_b1.json | 8263023d8077876719d46b28941f7e97f8d1dbc213e98307ce7814b7858b32bd |
| acs5_2023_states_b1.json | 41de9830cc0477fd41d371d51ef359474c258ffad9d81d5f7ba7fc2bfabf4893 |
| acs5_2023_tracts_b1.json | dfe334d1f76a526bbf0b0967331af64617cd145f1a513f84cfb5a8ea3da99145 |
| acs5_2024_counties_b1.json | a43e1c382ed240e4a4295d7231811c1ab1782ef84400ce3d61cdcca92d9a55c4 |
| acs5_2024_districts_b1.json | 1cac7c8c7bf7dd21807b91e7ebe04337ce5ee80d0f560ad7e6e6f023128e4cd0 |
| acs5_2024_states_b1.json | 521f9788695c306384b5360ed0e5c3188a5ca1bb13d6ada2ecb9e0964748ec06 |
| acs5_2024_tracts_b1.json | 84c770d0353dcc97930d683c2cc3763d7f772cc5c3042f346a413efd1c9e7945 |

## Summary

Total population and its race/ethnicity composition from the ACS 5-year
detailed table **B03002 (Hispanic or Latino Origin by Race)** — the one
Census table whose "Hispanic or Latino" + "Not Hispanic, X alone" structure
maps 1:1 onto the platform's mutually exclusive race vocabulary. Nine pinned
estimate cells per geography (total + 8 mutually exclusive groups) with a
90% margin-of-error sibling for each. The eight non-total cells partition
the total **exactly** (verified: state 2024 sum = 10,940,407 = B03002_001E).

## Measure-Family Assessment

- **Families found**: 1
- **Verdict**: SINGLE TOPIC

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | Residing population (ACS 5-year estimate) | population_count, population_count_moe | population_count | — |

All metric columns describe the same observation: `population_count` is the
key metric (the topic IS a headcount — §4c allows a count key metric here);
`population_count_moe` is its same-event uncertainty variant (§2a criterion
4, per §7.3 every ACS estimate carries its MOE sibling and the MOE is never
the key metric). The race/ethnicity axis is the `demographic` breakdown
column, not a second family.

## Eras

### Era 1: vintages 2020–2024 (single era — pinned API pull, no drift)

All 20 files share one schema per level: `NAME`, 18 `B03002_*` value columns
(9 estimate `*E` + 9 MOE `*M`, all numeric strings), then the geography
component columns the API appends:

| Level | Rows/vintage | Geography columns |
|-------|--------------|-------------------|
| states | 1 | `state` ("13") |
| counties | 159 | `state`, `county` (3-digit) |
| districts | 182 | `state`, `school district (unified)` (5-digit SDU code) |
| tracts | 2,796 | `state`, `county`, `tract` (6-digit) |

| Column | Description |
|--------|-------------|
| NAME | Geography display name (e.g. "Appling County, Georgia") — not carried to gold |
| B03002_001E/M | Total population + MOE → demographic `all` |
| B03002_003E/M | Not Hispanic, White alone → `white` |
| B03002_004E/M | Not Hispanic, Black alone → `black` |
| B03002_005E/M | Not Hispanic, American Indian/Alaska Native alone → `native_american` |
| B03002_006E/M | Not Hispanic, Asian alone → `asian` |
| B03002_007E/M | Not Hispanic, Native Hawaiian/Other Pacific Islander alone → `pacific_islander` |
| B03002_008E/M | Not Hispanic, Some other race alone → `other` |
| B03002_009E/M | Not Hispanic, Two or more races → `multiracial` |
| B03002_012E/M | Hispanic or Latino (any race) → `hispanic` |
| state / county / tract / school district (unified) | Geography components (zero-padded strings) |

#### Sample Data

`acs5_2024_counties_b1.json`, first data row:
`Appling County, Georgia — total 18,493 (MOE -555555555 = controlled), white
12,492 ±53, black 3,351 ±266, native_american 17 ±19, asian 73 ±91,
pacific_islander 0 ±23, other 1 ±7, multiracial 567 ±230, hispanic 1,992
(MOE controlled), state=13, county=001.`

#### Statistics

State 2024 vintage: total 10,940,407; white 5,373,950; black 3,362,270;
hispanic 1,204,616; asian 491,422; multiracial 428,936; other 63,369;
native_american 9,940; pacific_islander 5,904. Sum of the 8 non-total cells
= 10,940,407 (exact partition).

#### Null Counts

Zero JSON nulls in any file; zero empty strings. Suppression is expressed
via annotation sentinels only (below).

#### Categorical Columns

The variable IDs themselves are the categorical axis (pinned map
`DEMOGRAPHIC_BY_VARIABLE` in `download.py` → canonical `demographic` keys:
`all, white, black, native_american, asian, pacific_islander, other,
multiracial, hispanic`). No in-file categorical label columns.

#### Suppression Markers

| Column | Non-numeric / sentinel values |
|--------|-------------------------------|
| B03002_001M, B03002_012M | `-555555555` — "controlled estimate" annotation: the total and Hispanic totals are controlled to official population estimates at state/county grain, so no sampling error is published. ~490–700 cells per vintage (nearly all county + district rows, the state row, and 2 tract rows). NULL in gold with `null_meaning` = controlled estimate. |
| all other columns | none observed (full sentinel family scan ≤ −222,222,222 found only −555555555) |

## ETL Considerations

1. **`year` = vintage end year** (from the filename), Int32; vintages
   2020–2024 only (design decision D9). Never difference overlapping
   vintages (documented in `limitations`).
2. **Geography assembly** per `_acs.assemble_geography`: `county_fips` =
   `state+county` (5-digit), `tract_geoid` = `state+county+tract`
   (11-digit); components are zero-padded strings — never cast to int.
3. **SDU → district_code**: 180 of 182 SDU codes map 1:1 to standard
   districts via the districts dim's `district_census_id`. The two
   unmatched entries are dropped + logged + documented: `00003` (Fort
   Stewart School District — Census-only DoD district) and `99999`
   ("Remainder of Georgia" pseudo-entry). Use `_acs.sdu_to_district_code`
   (uniqueness-asserted, drop cap 5).
4. **Sentinels**: only `-555555555` (controlled estimate) observed, only on
   `B03002_001M` / `B03002_012M`. NULL via `_acs.null_sentinels` (threshold
   ≤ −222,222,222 covers the whole annotation family defensively), count
   recorded via `manifest.record_masked`; the MOE columns' `null_meaning`
   must say "controlled estimate — no sampling error published".
5. **Unpivot** the 9 E/M pairs to tidy long format: one row per geography ×
   demographic with `population_count` + `population_count_moe` (Int64).
6. **Partition invariant**: the 8 non-`all` demographics sum exactly to
   `all` per geography × vintage (B03002 is a strict partition) — author it
   as a contract quality check (pivot-style SQL per standards §15b, never a
   self-join).
7. **Demographic mapping is variable-id → canonical key** (pinned table),
   not label normalization — `normalize_demographic_column()` does not
   apply; record the map via `manifest.record_categorical` so the data
   review gets 100% coverage. All 9 keys already exist in the demographics
   dimension (no dimension change).
8. **`NAME` is not carried to gold** (names live in dimensions); it stays in
   bronze for review cross-checks.

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| (filename vintage) | fact_key | year | Int32, vintage end year |
| state + county | fact_key | county_fips | 5-digit string; county level only, else NULL |
| school district (unified) | fact_key | district_code | via SDU→standard-district map; district level only, else NULL |
| state + county + tract | fact_key | tract_geoid | 11-digit string; tract level only, else NULL |
| B03002_00XE (variable id) | fact_key | demographic | pinned map → canonical keys (9 values) |
| B03002_00XE (value) | fact_metric | population_count | Int64, unit count, **key metric** |
| B03002_00XM (value) | fact_metric | population_count_moe | Int64, unit count, 90% MOE; never key metric; NULL = controlled estimate |
| NAME | dimension_attribute | — | display names live in the counties/districts/tracts dimensions |
| state (alone) | not_in_gold | — | constant "13" |

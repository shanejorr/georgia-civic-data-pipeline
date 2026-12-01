# median_household_income — Bronze Data Structure

## Overview

- Topic: median_household_income
- Source: acs (U.S. Census Bureau data API, ACS 5-year table B19013 + race
  iterations B19013B–I)
- Files: 20 files spanning vintages 2020–2024 (5 vintages × 4
  geography levels — states, counties, districts, tracts)
- Unreadable files: none
- Year representation: ACS vintage in the filename
  (`acs5_{vintage}_{level}_b1.json`); vintage = 5-year period END year.
- Filename-to-data year offset: same (filename vintage = gold `year`)
- Detail levels: state, county, district (Census unified school
  district), tract
- Percentage scale: n/a — inflation-adjusted dollar values (median + MOE)
- Checksums generated: 2026-08-03

## Source Provenance

- **Source URL**: `https://api.census.gov/data/{vintage}/acs/acs5`
  (`get=NAME,B19013_001E,...,B19013I_001M&for={level}`)
- **Retrieved**: 2026-08-03 (UTC)
- **Method**: scripted fetch — `uv run python -m
  src.etl.census.acs.median_household_income.download` (idempotent; see
  `_provenance.md`)
- **License**: U.S. public domain (U.S. Census Bureau)

## File Checksums

Generated: 2026-08-03

| File | SHA-256 |
|------|---------|
| acs5_2020_counties_b1.json | 601355cd037bd7cc5b14d923f85a5893dc01a209c0ed2ce13cec482e3f8a33df |
| acs5_2020_districts_b1.json | 8ee8c25a78c5a64cc31441f973154ffb95f5fc042ffdf51ffee3dc34bff019b8 |
| acs5_2020_states_b1.json | 0e41a840b398484590d6a10405b06e76f46ec0a229ceed4c76dadc19053c28d5 |
| acs5_2020_tracts_b1.json | ca9e35f0c827af8807d3edb247723d7be5be513a56342b6919725488ebcf6b8c |
| acs5_2021_counties_b1.json | e9d55154a9683cb1a578269f46a56b23b534f6cd3c48cf71c1d70368b13104e2 |
| acs5_2021_districts_b1.json | 3fca379bd525ad10cdddf2c75b7b0245594cf4ee589dd3045d4b8826227a3ac0 |
| acs5_2021_states_b1.json | 650d7c02fe62be033b5f23ab14f2b997f6920b367972ba3a29f42363ee167e75 |
| acs5_2021_tracts_b1.json | c797973d2a69ad46dd5b76372572efea609f8f6950ca44eab35124f134c765e7 |
| acs5_2022_counties_b1.json | 6b940a78c01dfa3301a7e1a171153a34af9a284e30e1e30edf5c1ea4c396dfe6 |
| acs5_2022_districts_b1.json | 2b141c6d6719df811706a52051d8caf0e96ddf0c5e2db10919733baa357b3405 |
| acs5_2022_states_b1.json | 758d3b19e019f64ada64006642f1a1a1c5f7f93785be25c1561244b14b6e4d0e |
| acs5_2022_tracts_b1.json | b48ccc5d8de8d3447bfb6090c03a115724157d4dbc56521be9c4385e56629a78 |
| acs5_2023_counties_b1.json | 06725232aba38cb12ec8ea9ee4e3a7b8bf4a950d483efaa6aa11fbda4c272f13 |
| acs5_2023_districts_b1.json | 66cd8d84fec101861b215beeb42b0e735d9f6656e721bda2b4418a823697a214 |
| acs5_2023_states_b1.json | c7695620cda130d51b47bf6981e4fd935edb9e941aafbf6605a4b51960902bb4 |
| acs5_2023_tracts_b1.json | 64ac487ecc99dd781cb381d67002fe99f2149961abccf8142083cffb632a3bbd |
| acs5_2024_counties_b1.json | 1f99c8b687649b85d0f35a7b9deff548dceaab38a32fb7dd13d4862bcb0908d0 |
| acs5_2024_districts_b1.json | f7d12eb170b5b51291711fa2d0f2f378443f85f9089f0396586baaddbf3ecd9e |
| acs5_2024_states_b1.json | 98a830273a95e572f02655836108cf10177420c778cfa293dcd2b47622f90a2b |
| acs5_2024_tracts_b1.json | 54a272265470c70a96a654307ae23f3746bd28aeb29a7dccce5689efe867eb11 |

## Summary

Median household income (inflation-adjusted to each vintage's end-year
dollars) from B19013 plus the race-of-householder iterations B19013B–I —
one dollar figure per geography × demographic per vintage, with 90% MOEs.
State 2024: all $77,353; asian $110,971; white $88,639; multiracial
$76,557; pacific_islander $71,551; hispanic $71,161; other $63,265;
native_american $62,516; black $60,205. Medians never sum.

## Measure-Family Assessment

- **Families found**: 1
- **Verdict**: SINGLE TOPIC

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | Household income (ACS 5-year median, by race of householder) | median_household_income, median_household_income_moe | median_household_income | — |

The MOE is the same-event uncertainty variant (§2a criterion 4); the
race-of-householder axis is the `demographic` breakdown, not a second
family. A currency key metric has no `metric_component` counts (§4c).

## Eras

### Era 1: vintages 2020–2024 (single era — pinned API pull, no drift)

| Column | Description |
|--------|-------------|
| NAME | Geography display name — not carried to gold |
| B19013_001E/M | All households → `all` |
| B19013B_001E/M | Black alone householder (incl. Hispanic members) → `black` |
| B19013C_001E/M | AIAN alone (incl. Hispanic members) → `native_american` |
| B19013D_001E/M | Asian alone (incl. Hispanic members) → `asian` |
| B19013E_001E/M | NHPI alone (incl. Hispanic members) → `pacific_islander` |
| B19013F_001E/M | Some other race alone (incl. Hispanic members) → `other` |
| B19013G_001E/M | Two or more races (incl. Hispanic members) → `multiracial` |
| B19013H_001E/M | White alone, NOT Hispanic → `white` |
| B19013I_001E/M | Hispanic or Latino householder (any race) → `hispanic` |
| state / county | Geography components (zero-padded strings) |

#### Sample Data

2024 state row: all=77353, black=60205, native_american=62516,
asian=110971, pacific_islander=71551, other=63265, multiracial=76557,
white=88639, hispanic=71161 (each with a published MOE).

#### Statistics

County `all` medians span roughly $30k–$130k. Iteration medians for
small-population groups are frequently unpublishable in small counties.

#### Null Counts

Zero JSON nulls. Sentinel counts across the 10 Pass A files:
−666666666 × 2,632 on estimate columns (median cannot be computed — thin
iterations: NHPI 764, AIAN 591, Asian 480, others smaller), matching
−222222222 × 2,632 on their MOE columns, plus −333333333 × 34 (margin not
appropriate).

#### Categorical Columns

The iteration-table ids are the categorical axis (pinned
`DEMOGRAPHIC_BY_TABLE` in `download.py` → canonical `demographic` keys:
all, black, native_american, asian, pacific_islander, other, multiracial,
white, hispanic).

#### Suppression Markers

| Column | Non-numeric / sentinel values |
|--------|-------------------------------|
| B19013*_001E | −666666666 (uncomputable medians) → NULL + record_masked; jam values preserved + documented at BOTH scale ends: 250001 ("$250,000 or more" top-code, 13 in Pass A) and 2499 ("$2,499 or less" bottom-code, 21 in Pass A — the metric's global minimum each year) |
| B19013*_001M | −222222222 (no margin for an uncomputable median) and −333333333 ("margin not appropriate" — paired with the jam-value medians: 13 top + 21 bottom = 34 in Pass A) → NULL + record_masked |

## ETL Considerations

1. `year` = vintage end year (filename), Int32.
2. **§6a vocabulary caveat (documented, never "fixed")**: `white` = H (White
   alone NOT Hispanic) and `hispanic` = I (any race) are consistent with
   population_by_race; B–G are race-ALONE iterations that INCLUDE Hispanic
   members — a small definitional drift from B03002, and rows overlap (a
   Hispanic Black householder appears in both `black` and `hispanic`).
   Medians never summed anyway.
3. Unpivot the 9 table pairs to tidy long: one row per geography ×
   demographic; record the table→demographic map via
   `manifest.record_categorical`.
4. Metrics Int64, `unit: currency` — author explicit positive +
   MOE-non-negative quality checks (currency derives no auto range check).
5. Sentinels → NULL via `_acs.null_sentinels` + record_masked; 250001
   top-codes preserved + documented.
6. Dollars are inflation-adjusted to each vintage's END year — cross-vintage
   comparisons are in different dollars (limitations).
7. Universe: households; race is the HOUSEHOLDER's.

## Corrections (2026-09-05)

1. **The race-of-householder axis is `race_iteration`, not the shared
   `demographic` FK.** The Summary, Measure-Family Assessment, ETL
   Considerations (items 2–3), and the Gold Schema Classification row for the
   B19013X table id described the nine iteration keys as the `demographic`
   breakdown (FK to the global demographics dimension). That dimension
   promises mutual exclusivity within a category, which the §6a iterations
   cannot honor: B19013B–G are race-ALONE householder tables that INCLUDE
   Hispanic householders and B19013I is Hispanic of any race, so the rows
   overlap (a Hispanic Black householder is in both `black` and `hispanic`).
   Codex flagged this HIGH (`data-review-codex.md`, Fix 1). The Census
   publishes no non-Hispanic iteration except White, so exclusivity cannot be
   built from source. Gold now publishes the same nine keys, unchanged, on a
   topic-specific `race_iteration` categorical (`enum`; `has_total` /
   `total_value = all`; no demographics FK; contract `version` 2.0.0; grain
   `year × geography × race_iteration`), with a quality check that every
   geography-year carries exactly one `all` row. The Gold Schema row below is
   corrected in place; read `demographic` as `race_iteration` in the earlier
   prose. No bronze file changed — the checksum table is untouched.

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| (filename vintage) | fact_key | year | Int32 |
| state + county | fact_key | county_fips | county level only |
| school district (unified) | fact_key | district_code | Pass B; SDU→standard-district map |
| state + county + tract | fact_key | tract_geoid | Pass B |
| B19013X table id | fact_categorical | race_iteration | pinned map → 9 keys (`all` = total); topic-specific categorical, NO demographics FK — see Corrections |
| B19013X_001E | fact_metric | median_household_income | Int64, unit currency, **key metric** |
| B19013X_001M | fact_metric | median_household_income_moe | Int64, unit currency, 90% MOE |
| NAME | dimension_attribute | — | names live in dimensions |
| state (alone) | not_in_gold | — | constant "13" |

# employment — Bronze Data Structure

## Overview

- Topic: employment
- Source: acs (U.S. Census Bureau data API, ACS 5-year detailed table B23025)
- Files: 20 files spanning vintages 2020–2024 (5 vintages × 4 geography
  levels — states, counties, districts, tracts)
- Unreadable files: none
- Year representation: ACS vintage in the filename
  (`acs5_{vintage}_{level}_b1.json`); vintage = 5-year period END year.
- Filename-to-data year offset: same (filename vintage = gold `year`)
- Detail levels: state, county, district (Census unified school
  district), tract
- Percentage scale: bronze carries counts only; the transform derives
  `unemployment_rate` on the 0–1 scale
- Checksums generated: 2026-08-03

## Source Provenance

- **Source URL**: `https://api.census.gov/data/{vintage}/acs/acs5`
  (`get=NAME,B23025_003E,B23025_003M,B23025_005E,B23025_005M&for={level}`)
- **Retrieved**: 2026-08-03 (UTC)
- **Method**: scripted fetch — `uv run python -m
  src.etl.census.acs.employment.download` (idempotent; see `_provenance.md`)
- **License**: U.S. public domain (U.S. Census Bureau)

## File Checksums

Generated: 2026-08-03

| File | SHA-256 |
|------|---------|
| acs5_2020_counties_b1.json | 2a6b926391f023d52bde6e337da2e6f3b0948567b0f3d6331c3075bc722324f7 |
| acs5_2020_districts_b1.json | 2bbe01582e126feba60fbb40da3749467862e96cf5ae9bfc98c8ea74fc478564 |
| acs5_2020_states_b1.json | 6abbdfda8d762feacc8a00fb9f8a3f1723bd45d7faef2006c5a8baf31ba5a2cb |
| acs5_2020_tracts_b1.json | 642a241b53b27efd4d70d44024b0eaa76bd40d66e6cde2bd81caf40283418a66 |
| acs5_2021_counties_b1.json | b09f7e1ff494113a8876deb693d0962ad25acb5d2e30e1cb375f245546f33a6f |
| acs5_2021_districts_b1.json | f433a4429266b013d282628a7981858a086c469083af65a7d8493877b34e7abf |
| acs5_2021_states_b1.json | 9534bf49ef10ecd7aa374d853887ed2349c2fe05fb0f36e3d32b1ce98fc5261a |
| acs5_2021_tracts_b1.json | 67045bd55ccbb6c719ed4974dbcd7588f589632abf578ad99668411a2706a740 |
| acs5_2022_counties_b1.json | 3e5e4583956829faf7860e7b39f1088df902533cfd4c2d9234626de735cae4d4 |
| acs5_2022_districts_b1.json | e02c975d5c8ceb343adea5e9d75791d923d183da62eb3722cc202a6125e7eadc |
| acs5_2022_states_b1.json | f81ab0f8462dc7b463c52f37b7528d28c83f9f11f2d300ef96678996c8ade753 |
| acs5_2022_tracts_b1.json | 08071193a20dce485ca59a1eada1ba3e77be89725774c0bbe333cec6ea484842 |
| acs5_2023_counties_b1.json | 1d0d91fad4d159cf8cbdc08b983a516784d6fca43cdf3c36bedf814bc98520c5 |
| acs5_2023_districts_b1.json | 11e4e907304ce6e47f3c76d30fcbae5b195b0ac69086fcd128bf5543576e0c46 |
| acs5_2023_states_b1.json | c2fce5258beca597f382714034f16c219453dd8c39e0ea1921883369cef8ad74 |
| acs5_2023_tracts_b1.json | fa8760d1e4bb6760e557bff958256814b7b050ed501183c1ac43358c5689c0a6 |
| acs5_2024_counties_b1.json | 6190e4af1e6efd764c08190c49bcf5ec92ae3724109054abdda83875e531fb5d |
| acs5_2024_districts_b1.json | 6a55041cb52397e2d282aab4b28333fafb2b650ae14011f749836aac1318445e |
| acs5_2024_states_b1.json | 25afe4cf5e73a1f3f0f29bca807c58f5f7ba0dec3d7df454eac5e96baf472642 |
| acs5_2024_tracts_b1.json | 88f2d8a6db5979873c9f136e758ab9d12ae40f0bd415acc905a7f41f134211e1 |

## Summary

Civilian labor force and unemployed counts from B23025 (Employment Status,
population 16+), from which the transform derives the **unemployment rate**
(unemployed ÷ civilian labor force). State 2024: 282,204 unemployed of
5,496,061 civilian labor force = 5.13%% (a pooled 2020–2024 average that
includes the COVID years — NOT comparable to a current-month BLS rate).

## Measure-Family Assessment

- **Families found**: 1
- **Verdict**: SINGLE TOPIC

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | Labor-force status (ACS 5-year) | unemployment_rate (+moe), num_unemployed (+moe), num_civilian_labor_force (+moe) | unemployment_rate | — |

The counts are the rate's `metric_component` numerator/denominator (§2a
criterion 2); the MOEs are same-event variants (criterion 4).

## Eras

### Era 1: vintages 2020–2024 (single era — pinned API pull, no drift)

| Column | Description |
|--------|-------------|
| NAME | Geography display name — not carried to gold |
| B23025_003E/M | Civilian labor force count + MOE (rate denominator) |
| B23025_005E/M | Unemployed count + MOE (rate numerator) |
| state / county | Geography components (zero-padded strings) |

#### Sample Data

2024 state: `Georgia — clf 5,496,061 ±12,815; unemployed 282,204 ±5,251`.
2024 county row 1: `Appling — clf 7,892 ±522; unemployed 248 ±144`.

#### Statistics

Derived state rate 2024: 0.0513. County rates typically 0.02–0.12.

#### Null Counts

Zero JSON nulls and zero annotation sentinels in ANY file at any level
(counts publish everywhere, unlike medians; verified across all 20 files).

#### Categorical Columns

None (no breakdown axis).

#### Suppression Markers

| Column | Non-numeric / sentinel values |
|--------|-------------------------------|
| all B23025 columns | none observed at any level (full ≤ −222,222,222 scan of all 20 files); the transform still routes values through the sentinel mask defensively |

## ETL Considerations

1. `year` = vintage end year (filename), Int32.
2. `unemployment_rate` = B23025_005E ÷ B23025_003E (Float64, 0–1,
   `unit: proportion`, key metric); NULL when the denominator is 0/NULL
   (uninhabited or group-quarters-only tracts).
3. `unemployment_rate_moe` derived via the Census ratio formula
   (`_acs.moe_ratio`, negative-radicand fallback); computed MOE > 1 →
   NULL + mask (§4b). Same `proportion` unit; never key metric.
4. Counts: `num_unemployed` (numerator component), `num_civilian_labor_force`
   (denominator component), Int64 `unit: count`, each with an Int64 MOE
   sibling.
5. Quality checks: rate reconciliation (rate ≈ num/den, null-guarded),
   numerator ≤ denominator (subset invariant), at-most-one-geography-FK.
6. Universe 16+; denominator is the CIVILIAN labor force (armed forces
   excluded); ACS ≠ BLS LAUS — all three go in limitations.

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| (filename vintage) | fact_key | year | Int32 |
| state + county | fact_key | county_fips | county level only |
| school district (unified) | fact_key | district_code | Pass B; SDU→standard-district map |
| state + county + tract | fact_key | tract_geoid | Pass B |
| B23025_005E ÷ B23025_003E | fact_metric | unemployment_rate | Float64, proportion, **key metric** (derived) |
| (derived MOE) | fact_metric | unemployment_rate_moe | Float64, proportion (Census ratio formula) |
| B23025_005E | fact_metric | num_unemployed | Int64, count, metric_component numerator |
| B23025_005M | fact_metric | num_unemployed_moe | Int64, count |
| B23025_003E | fact_metric | num_civilian_labor_force | Int64, count, metric_component denominator |
| B23025_003M | fact_metric | num_civilian_labor_force_moe | Int64, count |
| NAME | dimension_attribute | — | names live in dimensions |
| state (alone) | not_in_gold | — | constant "13" |

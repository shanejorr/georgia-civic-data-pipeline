# school_enrollment — Bronze Data Structure

## Overview

- Topic: school_enrollment
- Source: acs (U.S. Census Bureau data API, ACS 5-year detailed table B14003)
- Files: 20 files spanning vintages 2020–2024 (5 vintages × 4
  geography levels — states, counties, districts, tracts)
- Unreadable files: none
- Year representation: ACS vintage in the filename
  (`acs5_{vintage}_{level}_b1.json`); vintage = 5-year period END year.
- Filename-to-data year offset: same (filename vintage = gold `year`)
- Detail levels: state, county, district (Census unified school
  district), tract
- Percentage scale: bronze carries counts only; the transform derives
  `pct_of_school_age_population` on the 0–1 scale
- Checksums generated: 2026-08-03

## Source Provenance

- **Source URL**: `https://api.census.gov/data/{vintage}/acs/acs5`
  (`get=NAME,<48 B14003 age-3-17 cells>&for={level}`)
- **Retrieved**: 2026-08-03 (UTC)
- **Method**: scripted fetch — `uv run python -m
  src.etl.census.acs.school_enrollment.download` (idempotent; see
  `_provenance.md`)
- **License**: U.S. public domain (U.S. Census Bureau)

## File Checksums

Generated: 2026-08-03

| File | SHA-256 |
|------|---------|
| acs5_2020_counties_b1.json | 3d9a575b232cab9d7459f466358eb7dea9780dd2436913e4af1b34dbe9d9dedc |
| acs5_2020_districts_b1.json | 30734fc4e763a50eb6845f6633c0ad12828727f08abc91a6d7fb26c6b027403b |
| acs5_2020_states_b1.json | 4af8e4aadb5d2060584a71a3598b7542a7cef600a00d453a7be2176a9c4c0d15 |
| acs5_2020_tracts_b1.json | 33f0453eb3462a35163b366c71b97ce7bed01195fca8d05b908dc73a27139948 |
| acs5_2021_counties_b1.json | a2c4cd0bae965a92b141e6314ac0c14a9f4fe06334f8616b0b78833fae9291f9 |
| acs5_2021_districts_b1.json | 24529aa5b4710f6c5a98b1737f040f075601659916e3ea9a9ff070dc0c6afdcd |
| acs5_2021_states_b1.json | 68f13e99fd65e8ba69031c5e592976c6e3f4084312f5842ff198a79393bfb3bf |
| acs5_2021_tracts_b1.json | 8feee4b3926fba1fd91fb08f16c0c31267d93539f9d4f69d11637a79cfe4b47e |
| acs5_2022_counties_b1.json | 1f1fab7150f5d05e1ecfc810546c98f7e4294ff574d6cc547c107194c7dcfabd |
| acs5_2022_districts_b1.json | 7e75661fe5221b26bd4e6c4839b605b4bc0254f12365b79d0d2d130ebfa83a12 |
| acs5_2022_states_b1.json | 1104d134389632809b7a1c00aacab15461c2b07502e68b4e2074faf1c715e140 |
| acs5_2022_tracts_b1.json | ece03cd3e8dee59618fe6654ae5a70e34383ed27d8e8eb129c28801b15494505 |
| acs5_2023_counties_b1.json | d2d31c50dcbe2c197132c6e950feb202b074ee9f54afb62f3e6f6b8e2d915541 |
| acs5_2023_districts_b1.json | 9ccff842c49bc99eeb689c1f70f8f75841e229f2356731b5b89c8453453a9d7b |
| acs5_2023_states_b1.json | 0aabba4aa608d740464cc32a7f2d3d308da826a50d69b9b787e483aec9a27d32 |
| acs5_2023_tracts_b1.json | 2b48b1f0fe51e8b2b52f2a1aaec5fc7e23059c9783981388d73d299dc29b0d93 |
| acs5_2024_counties_b1.json | 635cb50db206752f34a0ad830002121bb25c21e068ab2667d3ef1858562695a4 |
| acs5_2024_districts_b1.json | 1f0e1943517cb1678ca4c688ee530b3ad4a265ca1aadacb368da2fa4ba26ad36 |
| acs5_2024_states_b1.json | 83bc3d14c84514756cc53e1f39561c43054425600d50cc1a82c14dcdb78d17a8 |
| acs5_2024_tracts_b1.json | 27be34e0ba33fabe936b40d4105c9863b4effb87df62a4dee9f8f5321eb26891 |

## Summary

School enrollment of **school-age children (3–17)** from B14003 (Sex by
School Enrollment by Type of School by Age), collapsed to three types:
public school, private school, not enrolled. State 2024: public 1,678,235
(77.3%), private 279,178 (12.9%), not enrolled 213,554 (9.8%) of a
2,170,967 school-age population. **Scoped to ages 3–17 by decision** — the
full B14003 universe is population 3+, where adult non-enrollment would
dominate the headline share.

## Measure-Family Assessment

- **Families found**: 1
- **Verdict**: SINGLE TOPIC

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | School-age enrollment status (ACS 5-year) | pct_of_school_age_population (+moe), num_in_school_type (+moe), num_school_age_population (+moe) | pct_of_school_age_population | — |

The counts are the share's `metric_component` numerator/denominator (§2a
criterion 2); MOEs are same-event variants (criterion 4); `school_type` is
the breakdown axis.

## Eras

### Era 1: vintages 2020–2024 (single era — pinned API pull, no drift)

48 value columns: the ages 3–4 / 5–9 / 10–14 / 15–17 cells of each
sex × type branch, each with its MOE sibling (pinned in `TYPE_CELLS` in
`download.py`):

| Cells | Type |
|-------|------|
| B14003_004–007 (M) + B14003_032–035 (F) | public |
| B14003_013–016 (M) + B14003_041–044 (F) | private |
| B14003_022–025 (M) + B14003_050–053 (F) | not_enrolled |

Cell structure verified against
`https://api.census.gov/data/2024/acs/acs5/groups/B14003.json` (2026-08).

#### Sample Data

2024 state sums: public 1,678,235; private 279,178; not_enrolled 213,554;
school-age total (sum of the three) 2,170,967.

#### Statistics

Public share typically 0.70–0.90 by county; not_enrolled is concentrated in
the 3–4-year-old band (pre-K non-attendance).

#### Null Counts

Zero JSON nulls and zero annotation sentinels in the Pass A files (full
≤ −222,222,222 scan).

#### Categorical Columns

`school_type` is derived from the pinned cell groups: public, private,
not_enrolled (no `all` row — the denominator column carries the school-age
total on every row).

#### Suppression Markers

| Column | Non-numeric / sentinel values |
|--------|-------------------------------|
| all B14003 columns | none observed at county/state grain; the annotation family may appear at tract grain in Pass B → NULL + record_masked (defensive mask always applied) |

## ETL Considerations

1. `year` = vintage end year (filename), Int32.
2. **Ages 3–17 scoping is a deliberate decision** (documented in
   limitations): shares describe school-age children, not the full 3+
   universe. 15–17-year-olds enrolled in college count in public/private
   per the Census type split (not K-12-specific).
3. `num_in_school_type` = sum of the type's 8 member cells (Int64, count,
   numerator); its MOE = `_acs.moe_sum` (Float64). Sentinel-null RAW cells
   before summing.
4. `num_school_age_population` = sum of ALL 24 cells (Int64, count,
   denominator; derived — B14003 publishes no 3–17 total); its MOE =
   `_acs.moe_sum` over all 24 (a stacked approximation — documented).
5. `pct_of_school_age_population` = type sum / school-age total (Float64, proportion,
   key metric; NULL when total 0); `pct_of_school_age_population_moe` via
   `_acs.moe_ratio` + `null_moe_over_one`.
6. Quality checks: shares sum to 1 (construction-guaranteed; regression
   guard, tolerance 1e-6), type counts sum to the denominator (exact),
   rate reconciliation, numerator ≤ denominator, one-geography-FK.
7. Record the cell-group → school_type map via
   `manifest.record_categorical` (`"+".join(cells)` → type).

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| (filename vintage) | fact_key | year | Int32 |
| state + county | fact_key | county_fips | county level only |
| school district (unified) | fact_key | district_code | Pass B; SDU→standard-district map |
| state + county + tract | fact_key | tract_geoid | Pass B |
| TYPE_CELLS group | fact_categorical | school_type | public / private / not_enrolled |
| (derived share) | fact_metric | pct_of_school_age_population | Float64, proportion, **key metric** |
| (derived MOE) | fact_metric | pct_of_school_age_population_moe | Float64, proportion (Census ratio formula) |
| sum of type cells (E) | fact_metric | num_in_school_type | Int64, count, metric_component numerator |
| moe_sum of type cells (M) | fact_metric | num_in_school_type_moe | Float64, count |
| sum of all 24 cells (E) | fact_metric | num_school_age_population | Int64, count, metric_component denominator |
| moe_sum of all 24 cells (M) | fact_metric | num_school_age_population_moe | Float64, count |
| NAME | dimension_attribute | — | names live in dimensions |
| state (alone) | not_in_gold | — | constant "13" |

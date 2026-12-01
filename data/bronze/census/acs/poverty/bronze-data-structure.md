# poverty — Bronze Data Structure

## Overview

- Topic: poverty
- Source: acs (U.S. Census Bureau data API, ACS 5-year table B17001 + race
  iterations B17001B–I)
- Files: 20 files spanning vintages 2020–2024 (5 vintages × 4
  geography levels — states, counties, districts, tracts)
- Unreadable files: none
- Year representation: ACS vintage in the filename
  (`acs5_{vintage}_{level}_b1.json`); vintage = 5-year period END year.
- Filename-to-data year offset: same (filename vintage = gold `year`)
- Detail levels: state, county, district (Census unified school
  district), tract
- Percentage scale: bronze carries counts only; the transform derives
  `poverty_rate` on the 0–1 scale
- Checksums generated: 2026-08-03

## Source Provenance

- **Source URL**: `https://api.census.gov/data/{vintage}/acs/acs5`
  (`get=NAME,B17001_001E,...,B17001I_002M&for={level}`)
- **Retrieved**: 2026-08-03 (UTC)
- **Method**: scripted fetch — `uv run python -m
  src.etl.census.acs.poverty.download` (idempotent; see `_provenance.md`)
- **License**: U.S. public domain (U.S. Census Bureau)

## File Checksums

Generated: 2026-08-03

| File | SHA-256 |
|------|---------|
| acs5_2020_counties_b1.json | 7792e59d5e6c0cac3a0639373b6d85ddaacde117e23b060e2b28d889b8214548 |
| acs5_2020_districts_b1.json | 3049e9eeac069bd33120ffe502a256e6c64aa2889f034e1dfeb2fc5dfb0fad2b |
| acs5_2020_states_b1.json | 41ee23679e311c0290c7ba4c57204b08acede47d2d64c11aca331878b52efdb4 |
| acs5_2020_tracts_b1.json | a6632dbb4df1f1f4084a93a19c69999f11861c3c1f87848b229f0a713a13f45e |
| acs5_2021_counties_b1.json | 499d7169f5960bd31d8527596e56a26fe679d4536097c470e34b30065a914656 |
| acs5_2021_districts_b1.json | 7653c11df1bf019194947084780cbd2279d4f57fc9411c693be3a6546a3473f4 |
| acs5_2021_states_b1.json | ce8d0017efb5dcede17659e27fbc89eca4c7df4756d9b65bca853a98eef26991 |
| acs5_2021_tracts_b1.json | 14f21dce942a5b99b62b03ccb5ef399eea8ef7024ef92fc2833580c957274e10 |
| acs5_2022_counties_b1.json | b8cb1e7644345b2a5b7a07c3a08d16a6b51471a9e95553440c8de1c7b1eca606 |
| acs5_2022_districts_b1.json | c00ab82676a73445a6c5ab7755877cfb84f0bb68d951ae14b5bfdc4d1a2cdb71 |
| acs5_2022_states_b1.json | 17175375933792f5a45fc499f3880344569b966f3a6989d82742436340ce14aa |
| acs5_2022_tracts_b1.json | f3af7b023ed82a6a85abce4ea7e179eac7f7afd211c187f02af24ff948e3d80f |
| acs5_2023_counties_b1.json | 4bc0799b296570ddb5a0dc378e84034e299b628e64bb63776ae294af0caff08f |
| acs5_2023_districts_b1.json | 6acd72079114e8c8e434e6d2cce3891d06d710b819a22fd5a5dc116f6f5417f1 |
| acs5_2023_states_b1.json | 49b3ee8733330078b681e98f12fca9f59141b3ef57c9d51de23164247f9fc40a |
| acs5_2023_tracts_b1.json | 81c501a538573cbb0047e6b2801ee4f910cc497e9eba92a26438b6ae5bcb5ba6 |
| acs5_2024_counties_b1.json | 7a5bbeec808935f7bc323317c78278c4c388cef18b917fd271583d7c385b1ed9 |
| acs5_2024_districts_b1.json | d92dafb40d9944af3960fc852aa0a8ee6f658677fb8274566198923337b7e593 |
| acs5_2024_states_b1.json | 59f2b2d93ed1690bea9f9b650434b93e8d1c3545852afc1cf5c605418b0268b3 |
| acs5_2024_tracts_b1.json | 1803de6dfb139390d7f747262324764311eed9b233903acade0f6c2f648110df |

## Summary

Poverty status from B17001 plus race iterations B17001B–I: per geography ×
demographic, the population for whom poverty status is determined (_001)
and the count below the federal poverty line (_002), from which the
transform derives the **poverty rate**. State 2024: 1,430,012 below poverty
of 10,679,691 determined = 13.39%. The poverty universe (10.68M) is smaller
than total population (10.94M) because most group quarters (dorms, prisons)
are excluded.

## Measure-Family Assessment

- **Families found**: 1
- **Verdict**: SINGLE TOPIC

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | Poverty status (ACS 5-year) | poverty_rate (+moe), num_below_poverty (+moe), num_poverty_universe (+moe) | poverty_rate | — |

The counts are the rate's `metric_component` numerator/denominator (§2a
criterion 2); MOEs are same-event variants (criterion 4); `demographic` is
the breakdown axis.

## Eras

### Era 1: vintages 2020–2024 (single era — pinned API pull, no drift)

Per iteration table (pinned `DEMOGRAPHIC_BY_TABLE` in `download.py`):

| Column | Description |
|--------|-------------|
| B17001X_001E/M | Universe: population for whom poverty status is determined |
| B17001X_002E/M | Income in the past 12 months below poverty level |

Iteration → demographic: B17001 → all; B → black; C → native_american;
D → asian; E → pacific_islander; F → other; G → multiracial; H → white
(alone, NOT Hispanic); I → hispanic (any race). B–G INCLUDE Hispanic
members (§6a — the Census publishes no other non-Hispanic poverty splits).

#### Sample Data

2024 state `all`: 1,430,012 below poverty of 10,679,691 determined
(rate 0.1339).

#### Statistics

County `all` rates typically 0.08–0.30. Split rows overlap: the sum of the
eight split below-poverty counts (1,604,736 in 2024) EXCEEDS the `all` row
(1,430,012) because Hispanic individuals appear in both `hispanic` and
their race-alone iteration — documented, source-forced, never "fixed".

#### Null Counts

Zero JSON nulls and zero annotation sentinels in the Pass A files (full
≤ −222,222,222 scan). Small-iteration cells at tract grain may carry
sentinels in Pass B.

#### Categorical Columns

The iteration-table ids are the categorical axis → canonical `demographic`
keys (9 values, all existing dimension members).

#### Suppression Markers

| Column | Non-numeric / sentinel values |
|--------|-------------------------------|
| all B17001* columns | none observed at county/state grain; annotation family possible at tract grain in Pass B → NULL + record_masked (defensive mask always applied) |

## ETL Considerations

1. `year` = vintage end year (filename), Int32.
2. **§6a overlap is a documented deviation**: split below-poverty counts do
   NOT sum to the `all` row (Hispanic members counted in both `hispanic`
   and their race-alone iteration). Do NOT author a sum-to-all check on the
   demographic axis; the honest invariant is per-row: numerator ≤
   denominator, rate = num/den.
3. `poverty_rate` = _002E / _001E per iteration (Float64, proportion, key
   metric; NULL when universe 0 — empty iterations in small geographies);
   `poverty_rate_moe` via `_acs.moe_ratio` + `null_moe_over_one`.
4. Counts: `num_below_poverty` (numerator), `num_poverty_universe`
   (denominator), Int64 count, each with an Int64 published MOE sibling.
5. Universe excludes most group quarters — material in counties with large
   prisons/campuses (limitations headline).
6. Not comparable to GOSA "economically disadvantaged" (program
   eligibility) — related, not equivalent (limitations).

## Corrections (2026-09-05)

1. **The race-iteration axis is `race_iteration`, not the shared `demographic` FK.**
   The Summary, Measure-Family Assessment, ETL Considerations (item 2), and the
   Gold Schema Classification row for the B17001X table id described the nine
   iteration keys as the `demographic` breakdown (FK to the global demographics
   dimension). That dimension promises mutual exclusivity within a category,
   which the §6a iterations cannot honor: B17001B–G are race-ALONE tables that
   INCLUDE Hispanic members and B17001I is Hispanic of any race, so the rows
   overlap — 2024 state: the eight non-`all` `num_below_poverty` values sum to
   1,604,736 against 1,430,012 for `all`. Codex flagged this HIGH
   (`data-review-codex.md`, Fix 1). The Census publishes no non-Hispanic
   iteration except White, so exclusivity cannot be built from source. Gold now
   publishes the same nine keys, unchanged, on a topic-specific
   `race_iteration` categorical (`enum`; `has_total` / `total_value = all`; no
   demographics FK; contract `version` 2.0.0; grain `year × geography ×
   race_iteration`), with a quality check that every geography-year carries
   exactly one `all` row. The Gold Schema row below is corrected in place;
   read `demographic` as `race_iteration` in the earlier prose. No bronze file
   changed — the checksum table is untouched.

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| (filename vintage) | fact_key | year | Int32 |
| state + county | fact_key | county_fips | county level only |
| school district (unified) | fact_key | district_code | Pass B; SDU→standard-district map |
| state + county + tract | fact_key | tract_geoid | Pass B |
| B17001X table id | fact_categorical | race_iteration | pinned map → 9 keys (`all` = total); topic-specific categorical, NO demographics FK — see Corrections |
| _002E / _001E | fact_metric | poverty_rate | Float64, proportion, **key metric** (derived) |
| (derived MOE) | fact_metric | poverty_rate_moe | Float64, proportion (Census ratio formula) |
| B17001X_002E | fact_metric | num_below_poverty | Int64, count, metric_component numerator |
| B17001X_002M | fact_metric | num_below_poverty_moe | Int64, count |
| B17001X_001E | fact_metric | num_poverty_universe | Int64, count, metric_component denominator |
| B17001X_001M | fact_metric | num_poverty_universe_moe | Int64, count |
| NAME | dimension_attribute | — | names live in dimensions |
| state (alone) | not_in_gold | — | constant "13" |

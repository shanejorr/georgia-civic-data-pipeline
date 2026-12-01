# educational_attainment — Bronze Data Structure

## Overview

- Topic: educational_attainment
- Source: acs (U.S. Census Bureau data API, ACS 5-year detailed table B15003)
- Files: 40 files spanning vintages 2020–2024 (5 vintages × 4
  geography levels × 2 request batches — states, counties, districts, tracts)
- Unreadable files: none
- Year representation: ACS vintage in the filename
  (`acs5_{vintage}_{level}_b{1,2}.json`); the vintage is the 5-year period's
  END year (2024 = 2020–2024 pooled). No year column inside the files.
- Filename-to-data year offset: same (filename vintage = gold `year`)
- Detail levels: state, county, district (Census unified school
  district), tract
- Percentage scale: n/a — all values are person counts (estimates + MOEs);
  the gold `attainment_rate` (0–1 proportion) is derived at transform time
- Checksums generated: 2026-08-03

## Source Provenance

- **Source URL**: `https://api.census.gov/data/{vintage}/acs/acs5`
  (`get=NAME,B15003_001E,...&for={level}` per `_api.LEVEL_GEOGRAPHY`; 50
  pinned value variables split across two ≤48-variable requests)
- **Retrieved**: 2026-08-03 (UTC)
- **Method**: scripted fetch — `uv run python -m
  src.etl.census.acs.educational_attainment.download` (idempotent
  skip-existing; authenticated with `CENSUS_API_KEY` from the gitignored
  `.env`; see `_provenance.md`)
- **License**: U.S. public domain (U.S. Census Bureau)

## File Checksums

Generated: 2026-08-03

| File | SHA-256 |
|------|---------|
| acs5_2020_counties_b1.json | 135f4535524ee2136364c319be86ae443af3279078327a761e19ade7b7f421e7 |
| acs5_2020_counties_b2.json | 4eeb8dbce100e473649f1734c7253cd0cbd8f0f4dc9447f7f549ab1f69e125fa |
| acs5_2020_districts_b1.json | e75026dbb9b7dbaa20da9c1061c82ddcedb5f104d1d585617bf8c453ab163285 |
| acs5_2020_districts_b2.json | 8c3759bba868fe83cfee543d32cb70c555b63485c550d0bcee7ced1cfebe9c4c |
| acs5_2020_states_b1.json | ea84c30e7ff6b8e3b3b832ff0989ced9e91070caa09f835e02fc0b8ab385d1ec |
| acs5_2020_states_b2.json | 8915f37d4feb09c44b42bc14fda2aa1a6db16855ce9e1bc34637d7399910d249 |
| acs5_2020_tracts_b1.json | 732588764daf6602de11917516c7b98f7bc280eda65be4250a26f2d512000dc9 |
| acs5_2020_tracts_b2.json | f0a42bbd1f9ac76dbdcb89c1f3bfadda415c82a329f01c448ced58883b39ee8f |
| acs5_2021_counties_b1.json | 9f4afd08129358030b24505af6ce32ffb35c5efff4d19e482ea70f75b29c5035 |
| acs5_2021_counties_b2.json | 07471a415a7f19896af90652a0428675efaa8e65f0beee92922604a22f1589d7 |
| acs5_2021_districts_b1.json | f5e9111a62687e00835b0ac322c8c728e602d8f56212a6101f01bbbd727daedc |
| acs5_2021_districts_b2.json | 25d6547db0f3a05a942c1d4f480a65aa305fb65fd55643750423bc0b30e605a7 |
| acs5_2021_states_b1.json | 02eb1c6103dfe29ea0f36d2df1301eefd5cdf1167d4416fce0fbfff9400ae4cf |
| acs5_2021_states_b2.json | 11ccfc641a49996d39a74c33430292725d81615b8eee92dc3cb45bd3ca45bc89 |
| acs5_2021_tracts_b1.json | a68e6bbbec760248ef85c3ed6e49f972cd764425b5334221c0ad399726af7087 |
| acs5_2021_tracts_b2.json | dbb7b94645bb2c3811a6f994a391dfee5a97e5ca032d7d6368575cbcc5f2a031 |
| acs5_2022_counties_b1.json | 5b8485c08e730f960af3688c065a1c4c9cb8590e84b11673f3884e1fef11cdaf |
| acs5_2022_counties_b2.json | 0e27d2b45eab43e03379153eeecb876a6b887e0bde484e96d2955d30b661f793 |
| acs5_2022_districts_b1.json | c2f751761a13cebf9f9caab67bba620203ab22902e76515921b3ddeace06a6ab |
| acs5_2022_districts_b2.json | 21a29c30eee526763a261a68c488ed0fcd82b258b4be7ffe431c89478cf00c1f |
| acs5_2022_states_b1.json | 76520b574e252af329991bd69ed1ef2b3dea8c4f986074d7a2a7464eece431b3 |
| acs5_2022_states_b2.json | 7608a09007d69c2ec50c313734b9532094527d71d76c26d51c624f73783e06f7 |
| acs5_2022_tracts_b1.json | b69b91f4b2b7c891d0ed75cb1c154828ab8c75b8e02e6e66b9ce356d7bf82547 |
| acs5_2022_tracts_b2.json | 920ac6008b19ecc4f708e483998d5ed0030071f826d2998aeaa703836d4b73ec |
| acs5_2023_counties_b1.json | 0e1afcdf64826a823c59b65a06d59a4375a5d3fd482795ced234fde18f09cdce |
| acs5_2023_counties_b2.json | fc9dd3c6aa7cb7a5b3771bb53cdb5ae7336e17e1b3e0a1ab7b1661de947dcd24 |
| acs5_2023_districts_b1.json | 79aae530ae396e28aadc8b06f27fcabf80c0de5718216e30fa16a043643035f9 |
| acs5_2023_districts_b2.json | ae6425a951e904c4faa190246b414a1af2cf10e71e64c2bd3dfef3dc86937594 |
| acs5_2023_states_b1.json | 5cfd37c1f8708a1fb7fa0288e2dcd969ae5a40daf914df13567c5b8ec12c9548 |
| acs5_2023_states_b2.json | c4fa6021552895092c9ca86141e7a4bdc60a8701226df92f7ca8176f79503114 |
| acs5_2023_tracts_b1.json | 00cedd3e84a72cf3557fa4485ff1b22c93ab6a0b758f9a0536d6061927b73f94 |
| acs5_2023_tracts_b2.json | ffe5c2c7b9df864c998d6fdb4bb1e41f9a31d52b6110ccd4080c635c8fbe420c |
| acs5_2024_counties_b1.json | 54f6a06d7488be13be103e4b01987f48f9ac57ee747ec2556dca67307c643d5c |
| acs5_2024_counties_b2.json | 71cdf3c83e893e54a2ef1a6cb4145e46f2d0c3a1f9d3bbc08a790eabdedc3a8b |
| acs5_2024_districts_b1.json | 46a476afbea1a9d5bc5b49b6c515cb968a72df15591f2d9943b9f4de214b9f51 |
| acs5_2024_districts_b2.json | 4f139a9a07252bb8f042ca2e39c145ae3b6df7ece26b88949a19375a5e205e9d |
| acs5_2024_states_b1.json | a67e03dcc4531b870610db844cc40bec9e8fab689f3b88d9a00d95e6132d3f15 |
| acs5_2024_states_b2.json | 8b9697dca59a5dea7f50abb8aef7d0866d991346d3db54a20afad0e885c588d3 |
| acs5_2024_tracts_b1.json | 8830e16529f8c5cc99b8e0922bf3c7ee0b856a610625c884332e4d8a69679c95 |
| acs5_2024_tracts_b2.json | aacd0458b8686732219c0af81151d54518a36f75398881b16916891dcc4eb684 |

## Summary

Educational attainment from the ACS 5-year detailed table **B15003
(Educational Attainment for the Population 25 Years and Over)**: the 25+
universe total (B15003_001) plus the 24 detailed attainment cells
(002–025, "no schooling completed" through "doctorate degree"), each with
its 90% MOE sibling — 50 pinned value variables per geography, pulled in
**two request batches** per (vintage, level) because the API caps requests
at 50 variables. At transform time the 24 detailed cells are collapsed into
six attainment buckets via the pinned `BUCKET_CELLS` map in `download.py`
(less_than_hs, hs_grad, some_college, associate, bachelors, graduate); each
bucket row carries its share of the 25+ universe (`attainment_rate`) as the
key metric. The six buckets partition the universe **exactly** (verified:
state 2024 bucket sum = 7,359,821 = B15003_001E; all 159 counties partition
exactly in every vintage). No `all` bucket is served — the universe total
rides every row as the denominator column instead.

## Measure-Family Assessment

- **Families found**: 1
- **Verdict**: SINGLE TOPIC

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | Highest education level attained by adults 25+ (ACS 5-year estimate) | attainment_rate, attainment_rate_moe, num_in_attainment_level, num_in_attainment_level_moe, num_adults_25_plus, num_adults_25_plus_moe | attainment_rate | — |

All metric columns describe the same observation: `attainment_rate` (share
of adults 25+ whose highest attainment falls in the bucket) is the key
metric per §4c (a proportion over a count); `num_in_attainment_level` is
its numerator and `num_adults_25_plus` its denominator
(`metric_component`); the three `*_moe` columns are same-event uncertainty
variants (§2a criterion 4; per §7.3 every ACS estimate carries its MOE
sibling and the MOE is never the key metric). The attainment axis is the
`attainment_level` breakdown column, not a second family.

## Eras

### Era 1: vintages 2020–2024 (single era — pinned API pull, no drift)

All 40 files share one schema per (level, batch): `NAME`, the batch's
`B15003_*` value columns (all numeric strings), then the geography component
columns the API appends. **The two batches per (vintage, level) cover the
same geography rows and must be merged by joining on the geography
components** (`NAME` repeats in both batches and is verified equal, then
dropped):

| Level | Rows/vintage | Geography columns (join keys) |
|-------|--------------|-------------------------------|
| states | 1 | `state` ("13") |
| counties | 159 | `state`, `county` (3-digit) |
| districts | ~182 | `state`, `school district (unified)` (5-digit SDU code) |
| tracts | ~2,796 | `state`, `county`, `tract` (6-digit) |

Batch layout (variable order follows the pinned list in `download.py`):

| Batch | Value columns | Cells covered |
|-------|---------------|---------------|
| b1 | 48 (24 E/M pairs) | B15003_001 (universe total) + 002–024 |
| b2 | 2 (1 E/M pair) | B15003_025 (doctorate) |

Unlike population_by_age, one bucket **spans the batch boundary**: graduate
= 023 + 024 (batch 1) + 025 (batch 2). The transform merges the batches by
geography join and treats the merged frame as the unit of work, so batch
boundaries are irrelevant downstream.

Bucket collapse map (pinned as `BUCKET_CELLS` + `TOTAL_CELL` in
`download.py`; bucket estimates sum over member cells, bucket MOE =
sqrt-sum-of-squares via `_acs.moe_sum`; the universe total is B15003_001
direct with its published MOE, repeated on every bucket row as the
denominator):

| Bucket | Member cells | Source attainment bands |
|--------|--------------|-------------------------|
| less_than_hs | B15003_002–016 | No schooling … 12th grade, no diploma (15 cells) |
| hs_grad | B15003_017–018 | Regular high school diploma; GED or alternative credential |
| some_college | B15003_019–020 | Some college <1 year; 1+ years, no degree |
| associate | B15003_021 | Associate's degree |
| bachelors | B15003_022 | Bachelor's degree |
| graduate | B15003_023–025 | Master's; professional school; doctorate |
| (universe) | B15003_001 | Total population 25 years and over |

#### Sample Data

`acs5_2024_counties_b1.json` + `_b2.json`, first data row (merged on
`state=13, county=001`): `Appling County, Georgia — universe 25+ 12,596
(MOE 206); collapsed buckets: less_than_hs 1,962 (rate 0.1558); hs_grad
5,450 (0.4327); some_college 2,824 (0.2242); associate 950 (0.0754);
bachelors 760 (0.0603); graduate 650 (0.0516). Bucket sum = 12,596, exact.`

#### Statistics

State 2024 vintage (collapsed buckets): universe 25+ (`B15003_001E`)
7,359,821 (MOE 2,039); less_than_hs 791,570 (rate 0.1076); hs_grad
1,958,948 (0.2662); some_college 1,416,248 (0.1924); associate 621,142
(0.0844); bachelors 1,549,944 (0.2106); graduate 1,021,969 (0.1389). Sum of
the 6 buckets = 7,359,821 (exact partition). Every vintage 2020–2024
partitions exactly at both state and county grain. State universe grows
6,996,425 (2020) → 7,359,821 (2024). Smallest county universe: 1,150
adults 25+; smallest county bucket sum: 19 (Wheeler County 2020, graduate)
— no county bucket sum is zero in any vintage, though 13 of the 25 detailed
estimate columns hit 0 in some county (small-county detailed cells).

#### Null Counts

Zero JSON nulls in any file; zero empty strings; every `B15003_*` cell is a
numeric string. Suppression is expressed via annotation sentinels only
(below).

#### Categorical Columns

No in-file categorical label columns. The gold `attainment_level` axis is
derived from the pinned `BUCKET_CELLS` collapse map in `download.py`
(member-cell sums → `less_than_hs, hs_grad, some_college, associate,
bachelors, graduate`; no `all` value — the B15003_001 universe total is
served as the `num_adults_25_plus` denominator column on every row).

#### Suppression Markers

| Column | Non-numeric / sentinel values |
|--------|-------------------------------|
| B15003_001M | `-555555555` — "controlled estimate" annotation (no sampling error published) on exactly two rows per vintage in 2022–2024: Clarke County (state 13, county 059) in `acs5_2022/2023/2024_counties_b1.json` **and** Clarke County School District (SDU 01170) in `acs5_2022/2023/2024_districts_b1.json` (6 cells total; the estimate column is a normal value; the county and district cells are the same controlled estimate because Athens-Clarke County's unified government is coterminous with the school district — corrected 2026-09-05, the earlier text counted only the 3 county cells). NULL in gold `num_adults_25_plus_moe` with `null_meaning` = controlled estimate; the derived `attainment_rate_moe` for those rows is NULL too (the ratio formula needs the denominator MOE). |
| all other columns | none — full sentinel-family scan (≤ −222,222,222) of all 40 files found the six `B15003_001M` cells above and nothing else; estimate (`*E`) columns are sentinel-free |

## ETL Considerations

1. **`year` = vintage end year** (from the filename), Int32; vintages
   2020–2024 only (design decision D9). Never difference overlapping
   vintages (documented in `limitations`).
2. **Two-batch merge**: the two `_b{1,2}` files per (vintage, level) must be
   joined 1:1 on the geography component columns (`state`, plus
   `county`/`tract`/`school district (unified)` as present). Row counts
   must match exactly and `NAME` must be equal across batches (verify, then
   drop the duplicate). The transform is level-agnostic — it processes
   whatever `acs5_*_{level}_b*.json` files exist, so Pass B
   (districts + tracts) attaches with no code change.
3. **Geography assembly** per `_acs.assemble_geography`: `county_fips` =
   `state+county` (5-digit); components are zero-padded strings — never
   cast to int. SDU → `district_code` via `_acs.sdu_to_district_code` when
   district files attach (Pass B).
4. **Sentinels before summation**: cast all 50 raw cell columns to Int64
   (`strict=True` — verified all-numeric source, a non-numeric cell is
   schema drift) and apply `_acs.null_sentinels` (threshold ≤ −222,222,222)
   to the RAW columns BEFORE collapsing buckets, so a sentinel can never
   leak into a sum. A NULL member cell then propagates NULL into its
   bucket sum (estimate and MOE alike) — the correct known-bad behavior.
   Masked counts recorded via `manifest.record_masked`.
5. **Bucket collapse**: per bucket, `num_in_attainment_level` = sum of
   member `*E` cells (NULL-propagating add, not a NULL-skipping horizontal
   sum); `num_in_attainment_level_moe` = `_acs.moe_sum` over member `*M`
   cells (sqrt-sum-of-squares → **Float64**, not rounded).
   `num_adults_25_plus` = B15003_001E repeated on each bucket row (Int64)
   with its published MOE as `num_adults_25_plus_moe` (Int64).
6. **Derived rate**: `attainment_rate` = num_in_attainment_level /
   num_adults_25_plus (Float64 0–1), NULL when the denominator is 0 or
   NULL; `attainment_rate_moe` via `_acs.moe_ratio` on the Float64 bucket
   MOE vs the total MOE, then `_acs.null_moe_over_one` (a derived margin
   above 1.0 is degenerate → NULL, masked).
7. **Partition invariant**: the 6 buckets sum exactly to B15003_001 per
   geography × vintage (B15003 detailed cells are a strict partition of
   the 25+ universe) — author it as a contract quality check (pivot-style
   SQL per standards §15b, never a self-join), NULL-guarded; plus a
   rates-sum-to-1 check (±0.001) and a rate-reconciles-with-components
   check.
8. **Bucket mapping recorded**: `manifest.record_categorical` with
   `map_dict = {"+".join(cells): bucket}` and a `_variable` literal of the
   joined member-cell list per bucket sub-frame — 100% review coverage of
   the collapse decision.
9. **`NAME` is not carried to gold** (names live in dimensions); it stays
   in bronze for review cross-checks.
10. **hs_grad includes GED/alternative credentials** (B15003_018) — note in
    `limitations`; universe is the population 25 years and over, so young
    adults are excluded by design.

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| (filename vintage) | fact_key | year | Int32, vintage end year |
| state + county | fact_key | county_fips | 5-digit string; county level only, else NULL |
| school district (unified) | fact_key | district_code | Pass B; SDU→standard-district map; district level only, else NULL |
| state + county + tract | fact_key | tract_geoid | Pass B; 11-digit string; tract level only, else NULL |
| B15003_0XXE (pinned member-cell sets) | fact_key | attainment_level | BUCKET_CELLS collapse map (6 values, no `all`) |
| B15003_0XXE / B15003_001E (derived ratio) | fact_metric | attainment_rate | Float64, unit proportion, **key metric**; NULL when denominator 0/NULL |
| B15003_0XXM / B15003_001M (ratio formula) | fact_metric | attainment_rate_moe | Float64, unit proportion, 90% MOE via `_acs.moe_ratio`; >1.0 NULLed; never key metric |
| B15003_0XXE (summed member cells) | fact_metric | num_in_attainment_level | Int64, unit count, metric_component numerator |
| B15003_0XXM (sqrt-sum-of-squares) | fact_metric | num_in_attainment_level_moe | Float64, unit count, 90% MOE via `_acs.moe_sum` |
| B15003_001E (repeated per bucket row) | fact_metric | num_adults_25_plus | Int64, unit count, metric_component denominator |
| B15003_001M | fact_metric | num_adults_25_plus_moe | Int64, unit count, published 90% MOE; NULL = controlled estimate (sentinel −555555555) |
| NAME | dimension_attribute | — | display names live in the counties/districts/tracts dimensions |
| state (alone) | not_in_gold | — | constant "13" |

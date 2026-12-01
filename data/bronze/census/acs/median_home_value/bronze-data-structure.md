# median_home_value — Bronze Data Structure

## Overview

- Topic: median_home_value
- Source: acs (U.S. Census Bureau data API, ACS 5-year detailed table B25077)
- Files: 20 files spanning vintages 2020–2024 (5 vintages × 4 geography
  levels — states, counties, districts, tracts)
- Unreadable files: none
- Year representation: ACS vintage in the filename
  (`acs5_{vintage}_{level}_b1.json`); vintage = 5-year period END year. No
  year column inside the files.
- Filename-to-data year offset: same (filename vintage = gold `year`)
- Detail levels: state, county, district (Census unified school
  district), tract
- Percentage scale: n/a — dollar values (median + MOE)
- Checksums generated: 2026-08-03

## Source Provenance

- **Source URL**: `https://api.census.gov/data/{vintage}/acs/acs5`
  (`get=NAME,B25077_001E,B25077_001M&for={level}`)
- **Retrieved**: 2026-08-03 (UTC)
- **Method**: scripted fetch — `uv run python -m
  src.etl.census.acs.median_home_value.download` (idempotent; see
  `_provenance.md`)
- **License**: U.S. public domain (U.S. Census Bureau)

## File Checksums

Generated: 2026-08-03

| File | SHA-256 |
|------|---------|
| acs5_2020_counties_b1.json | 174a3272f381fbca83f1ed2b9bee85da4cb1f391a4ce0277c43ec5eca7f6e16e |
| acs5_2020_districts_b1.json | 2dd97c8f048b38594f05838186ac729891041ce383fc06853bdbdbbb4266ad28 |
| acs5_2020_states_b1.json | 0a2e8756c1c0f734fa2916c2779a24562d8ab71b38c637b10904b44eee1c7417 |
| acs5_2020_tracts_b1.json | 204d8240c579a4364e78e81584b9eea625914ec0bd38e1f060f390a9ffb5deb4 |
| acs5_2021_counties_b1.json | c6fd897ab309d4fb58584e37ea0818941495b2d4e1080154abcf0cd03a77911c |
| acs5_2021_districts_b1.json | 6169234878587717d95595f123c4eb17dccce838381dfcfacbe5a5de81f55d61 |
| acs5_2021_states_b1.json | 5e9feabcd16d4e4767d3d6a619a019c94c65bbaa5a9ee794ee55d415e9a2d056 |
| acs5_2021_tracts_b1.json | 28eda00394435a3f4f0e15dd63daf2579556afac9ada9017d71b25dd55eeb885 |
| acs5_2022_counties_b1.json | 4041f2124f60488db67c4c0fec36f0db1f62339586b236da307f5403953dbdb6 |
| acs5_2022_districts_b1.json | e1a52f9979ab45e4bb3aa96e011b1aafa531e0652386ed6dd829800c86951ef8 |
| acs5_2022_states_b1.json | 4e3e69c077cea2aebcca4395362866753a68c3602298740c3e45a09f343fdb43 |
| acs5_2022_tracts_b1.json | 768360e0d3acb72edb098e3a356ca37adedf7c264041f7f91cddd4eb2b5c6e17 |
| acs5_2023_counties_b1.json | 05134f7b531f36f9e178b2cbf80b54509a8afbc02b1a03130dcf82c651ab18ac |
| acs5_2023_districts_b1.json | d036195409e0c858c9230ccd1d961d5f263c3059c6823def866953f7aacc35c8 |
| acs5_2023_states_b1.json | 2d2cfba4ed4b9daa06c2a0afaeae870e5036455af4e01385997f8eb461ede5a7 |
| acs5_2023_tracts_b1.json | e8921bbd868fd8bc9170d0c3c7ca303eaa3de2231a4065fede2a783eb6112705 |
| acs5_2024_counties_b1.json | cc9f8f76b5cead828ce4ffdc61323a3375f9de202aaaaaf12cff6afefe5dfbfc |
| acs5_2024_districts_b1.json | 140f53b73c7b763094de3f1a36d5a5a8023efb3a5f71c27145ea9100d12d8ad0 |
| acs5_2024_states_b1.json | 7cccddda3725ca256684ac265293e50ca84f1a4e549c02950f001f8524dfdcd6 |
| acs5_2024_tracts_b1.json | 3d8eb6e3a4cd7bf61f1f3e43e122410cecc91452c4d9369cb0d9931401dd799e |

## Summary

Median value of **owner-occupied housing units** (B25077) — a single dollar
figure per geography per vintage, with its 90% margin of error. State 2024:
$303,300 ±$1,171; county values range widely (e.g. Appling $76,700).
Medians never sum or average across geographies.

## Measure-Family Assessment

- **Families found**: 1
- **Verdict**: SINGLE TOPIC

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | Owner-occupied home value (ACS 5-year median) | median_home_value, median_home_value_moe | median_home_value | — |

The MOE is the same-event uncertainty variant (§2a criterion 4). A currency
key metric has no `metric_component` counts (§4c).

## Eras

### Era 1: vintages 2020–2024 (single era — pinned API pull, no drift)

| Column | Description |
|--------|-------------|
| NAME | Geography display name — not carried to gold |
| B25077_001E | Median home value, dollars (integer string) |
| B25077_001M | 90% MOE, dollars |
| state / county | Geography components (zero-padded strings) |

#### Sample Data

2024 state: `Georgia — 303300 ±1171`. 2024 county row 1:
`Appling County, Georgia — 76700 ±8626, state=13, county=001`.

#### Statistics

2024 state median $303,300. County medians span roughly $60k–$500k+.

#### Null Counts

Zero JSON nulls anywhere; zero sentinels at county/state grain. Sentinels
appear only at district/tract grain (observed counts below).

#### Categorical Columns

None (no breakdown axis).

#### Suppression Markers

Observed across the district + tract files (all vintages):

| Column | Non-numeric / sentinel values |
|--------|-------------------------------|
| B25077_001E | −666666666 × 443 (median cannot be computed — thin owner-occupied markets) |
| B25077_001M | −222222222 × 443 (no margin for an uncomputable median) and −333333333 × 7 (margin not appropriate) |
| B25077_001E jam values | 9999 × 7 ("$9,999 or less" bottom-code; 3 in 2020, 3 in 2021, 1 in 2023, all at tract grain); no 2000001 top-codes observed. Sentinels → NULL + record_masked; jam values are extreme-but-real ("at most" figures) → preserved + documented. |

## ETL Considerations

1. `year` = vintage end year (filename), Int32.
2. Geography assembly via `_acs.assemble_geography`; SDU mapping via
   `_acs.sdu_to_district_code` when district files attach (Pass B).
3. Metrics are dollar integers → Int64, `unit: currency` (no auto range
   check) — author an explicit `median_home_value_positive` quality check
   (> 0 when non-NULL; jam values 9999/2000001 still satisfy it).
4. Sentinels (≤ −222,222,222) → NULL via `_acs.null_sentinels` +
   `record_masked`; jam values preserved + documented in the contract
   column description and limitations.
5. Universe: owner-occupied units — renters invisible; must headline the
   limitations.
6. Medians must never be summed/averaged across geographies (no allocation).

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| (filename vintage) | fact_key | year | Int32 |
| state + county | fact_key | county_fips | county level only |
| school district (unified) | fact_key | district_code | Pass B; SDU→standard-district map |
| state + county + tract | fact_key | tract_geoid | Pass B |
| B25077_001E | fact_metric | median_home_value | Int64, unit currency, **key metric** |
| B25077_001M | fact_metric | median_home_value_moe | Int64, unit currency, 90% MOE |
| NAME | dimension_attribute | — | names live in dimensions |
| state (alone) | not_in_gold | — | constant "13" |

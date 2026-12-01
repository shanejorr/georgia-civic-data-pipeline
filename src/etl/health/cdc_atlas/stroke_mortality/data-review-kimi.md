# Data Review: stroke_mortality

**Date**: 2026-10-28
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 38 confirmed / 0 refuted / 0 unverifiable of 38 registered
**Must-fix count**: 0

## Summary

All 38 falsifiable claims survived independent probes. The shadow recomputation read the seven bronze CSVs directly and found bronze Georgia rows = gold rows per year (2,880 for 2017-2020 and 3,840 for 2021/2023/2024), metric sums matching to 0.0001, the same race/sex vocabulary, the same seven zero-rate cells, and the same highest rate (406.8, Black men in Turner County, 2023). The transform's hard-failure guards and strict maps leave no silent-loss path in this bronze.

## Universal Probes

**P1 — Grain uniqueness.** Natural key `[year, county_fips, tract_geoid, demographic, sex]` has **0 duplicate tuples** in gold.

**P2 — Vocabulary anti-joins.**
- `demographic` gold values ⊂ contract enum: yes (`set()`).
- `sex` gold values ⊂ contract enum: yes (`set()`).
- Bronze `stratification2` values ⊂ manifest `demographic` map keys: yes (`set()`).
- Bronze `stratification1` values ⊂ manifest `sex` map keys: yes (`set()`).

**P3 — Marker and sentinel scan.** No suppression markers (`*`, `~`, `TFS`, `N/A`, `ALL`, `Statewide`, `Insufficient Data`) survive in any gold string column. Bronze `data_value` has **0 non-numeric rows**.

**P4 — Reverse column lineage.** Every gold column traces to bronze, year, or an explicit constant: untraceable gold columns = `set()`; bronze fact columns with no gold target = `set()`.

**P5 — Ledger anchors.**
- Manifest `total_gold`: 23,040; actual gold rows: 23,040.
- Manifest `years_processed`: 7; gold distinct years: `[2017, 2018, 2019, 2020, 2021, 2023, 2024]`.

## Shadow Recomputation

**R1 — Row ledger.** Reading each bronze CSV directly and applying the Georgia filter gives:

| File | Bronze rows | Georgia rows | Gold year | Gold rows | Match |
|---|---|---|---|---|---|
| stroke_2015_2017_v246-z5tb.csv | 2,880 | 2,880 | 2017 | 2,880 | True |
| stroke_2016_2018_tqwu-4a7k.csv | 2,880 | 2,880 | 2018 | 2,880 | True |
| stroke_2017_2019_ua33-yiiu.csv | 2,880 | 2,880 | 2019 | 2,880 | True |
| stroke_2018_2020_g5fg-bgtw.csv | 2,880 | 2,880 | 2020 | 2,880 | True |
| stroke_2019_2021_vutr-sfkh.csv | 3,840 | 3,840 | 2021 | 3,840 | True |
| stroke_2021_2023_cpdh-8cna.csv | 3,840 | 3,840 | 2023 | 3,840 | True |
| stroke_2022_2024_y5ii-knwc.csv | 3,840 | 3,840 | 2024 | 3,840 | True |

The Georgia filter drops nothing, matching the manifest claim of zero filtered rows.

**R2 — Category tally.** Bronze distinct values:
- `stratification2`: `American Indian and Alaskan Native`, `American Indian or Alaska Native`, `Asian`, `Asian and Pacific Islander`, `Black`, `Hispanic`, `More than one race`, `Native Hawaiian or Other Pacific Islander`, `Overall`, `White`.
- `stratification1`: `Female`, `Male`, `Overall`.

Gold distinct values:
- `demographic`: `all`, `asian`, `asian_pacific_islander`, `black`, `hispanic`, `multiracial`, `native_american`, `pacific_islander`, `white`.
- `sex`: `all`, `female`, `male`.

Every bronze value has a disposition in the manifest maps; `unmapped_count = 0` for both categoricals.

**R3 — Metric totals.** Bronze `data_value` sum vs gold `age_adjusted_death_rate_per_100k` sum per year:

| Year | Bronze sum | Gold sum | Match |
|---|---|---|---|
| 2017 | 141,909.7000 | 141,909.7000 | True |
| 2018 | 141,516.2000 | 141,516.2000 | True |
| 2019 | 139,198.8000 | 139,198.8000 | True |
| 2020 | 141,644.1000 | 141,644.1000 | True |
| 2021 | 147,186.4000 | 147,186.4000 | True |
| 2023 | 151,824.7000 | 151,824.7000 | True |
| 2024 | 148,270.3000 | 148,270.3000 | True |

**R4 — Extremes reachability.**
- Bronze `data_value` min / max: **0.0 / 406.8**.
- Gold `age_adjusted_death_rate_per_100k` min / max: **0.0 / 406.8**.
- Seven gold cells have rate = 0.0; they match the manifest's `ZERO_RATE_CELLS` exactly.
- Highest gold rate: **406.8** at year 2023, county_fips `13287`, demographic `black`, sex `male`; matches manifest `HIGHEST_RATE`.

**R5 — Aggregate reconciliation.**
- State rows: 144 (7 years × 6 or 8 race groups × 3 sexes).
- County rows: 22,896.
- Every `year × demographic × sex` group has exactly **160 rows** (1 state + 159 counties).
- All-race/both-sexes rate is published for every state and county in every year: **0 missing**.
- Group rates are published only where the all-race rate is: **0 violations**.
- Male/female rates are published only where the both-sexes rate is: **0 violations**.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Seven windows served: 2015-2017 through 2022-2024 (no 2020-2022). | P5, R1 | CONFIRMED | 7 bronze files; gold years `[2017, 2018, 2019, 2020, 2021, 2023, 2024]`. |
| C2 | docstring | `year` is the window's END year, not CDC's center year. | R1 year mapping | CONFIRMED | `stroke_2015_2017_...` bronze year 2016 → gold year 2017; filename end year 2017 matches gold year. |
| C3 | docstring | 23,040 total rows, nothing filtered. | P5, R1 | CONFIRMED | Actual gold rows 23,040; every bronze file's Georgia rows equal gold rows; filtered 0. |
| C4 | docstring | Georgia row has `county_fips` NULL; `tract_geoid` always NULL. | R5 state/county split, validation | CONFIRMED | State rows 144, all with `county_fips` null; `tract_geoid` non-null count 0. |
| C5 | docstring | Race era changes at 2021: bridged (asian_pacific_islander) before, single-race (asian, pacific_islander, multiracial) from 2021. | R2, claim script | CONFIRMED | 2017-2020 demographics = 6 bridged values; 2021/2023/2024 = 8 single-race values. |
| C6 | docstring | `native_american` and `pacific_islander` rates withheld on every Georgia and county row. | claim script | CONFIRMED | `native_american` non-null = 0; `pacific_islander` non-null = 0. |
| C7 | docstring | Seven zero rates preserved and pinned. | R4, claim script | CONFIRMED | Exactly 7 zero cells; list matches manifest `ZERO_RATE_CELLS`. |
| C8 | docstring | Highest rate 406.8, Black men in Turner County, 2021-2023 (year 2023). | R4 | CONFIRMED | Gold max = 406.8 at `(2023, 13287, black, male)`. |
| C9 | docstring | `~ Insufficient Data` cells become NULL, never filled in. | P3, R3, suppression check | CONFIRMED | All nulls coincide with `~` footnote; no markers survive; metric sums match. |
| C10 | docstring | No `metric_component` or `pooled_rates` for the age-adjusted rate. | contract read | CONFIRMED | Contract shows only `key_metric: true` on `age_adjusted_death_rate_per_100k`; no `metric_component` or `pooled_rates`. |
| C11 | docstring | No rows filtered; bronze = gold. | R1 | CONFIRMED | Georgia rows per file = gold rows per year; filtered 0. |
| C12 | docstring | `sex` (all/male/female) crossed with every race group, full grid. | R5 row-count check | CONFIRMED | 160 rows per `year × demographic × sex`; 3 sexes every year. |
| C13 | docstring | State rate not smoothed, county rates smoothed (different `data_value_type`). | bronze structure, `_check_shape` | CONFIRMED | State `data_value_type` = "Age-adjusted, 3-year Average Rate"; county = "Age-adjusted, Spatially Smoothed, 3-year Average Rate". |
| C14 | manifest | File `stroke_2015_2017_v246-z5tb.csv` has 2,880 bronze rows, 21 columns. | R1 | CONFIRMED | Read 2,880 rows; columns include expected 20 + optional `geocoded_column`. |
| C15 | manifest | Each subsequent file's bronze rows and columns match manifest. | R1 | CONFIRMED | All 7 files match manifest row counts and column lists. |
| C16 | manifest | `total_gold` = 23,040. | P5 | CONFIRMED | Actual gold rows 23,040. |
| C17 | manifest | Per-year bronze/gold counts and expansion factor 1.0. | R1 | CONFIRMED | All years match; expansion factor 1.0. |
| C18 | manifest | `categorical_mappings` has `unmapped_count = 0`. | P2 | CONFIRMED | No bronze values outside `map_used` keys. |
| C19 | manifest | `metric_stats` per year match actual gold. | claim script | CONFIRMED | Non-null count, null count, min, max, mean match manifest for every year. |
| C20 | manifest | `documented_extremes` match gold zeros and highest rate. | R4 | CONFIRMED | 7 zero cells and max 406.8 match manifest exactly. |
| C21 | contract | `key_metric` = `age_adjusted_death_rate_per_100k`. | contract read | CONFIRMED | `schema[0].customProperties.key_metric = age_adjusted_death_rate_per_100k`. |
| C22 | contract | `demographic` enum has 9 canonical codes. | P2 | CONFIRMED | Gold values = exactly the 9 enum values. |
| C23 | contract | `sex` enum has 3 canonical codes. | P2 | CONFIRMED | Gold values = exactly `all`, `male`, `female`. |
| C24 | contract | Metric unit = `rate_per_population`. | contract read | CONFIRMED | `unit: rate_per_population` on the metric column. |
| C25 | contract | `zero_is_real = true`. | contract read | CONFIRMED | `null_semantics.zero_is_real: true`. |
| C26 | contract | Years are pinned end years only. | P5, quality check | CONFIRMED | Distinct gold years = `{2017, 2018, 2019, 2020, 2021, 2023, 2024}`; quality check passes. |
| C27 | contract | All-race both-sexes rate published everywhere. | R5 | CONFIRMED | 0 missing `(demographic='all', sex='all')` rates. |
| C28 | contract | Group rate published only where all-race rate is. | R5 | CONFIRMED | 0 violations. |
| C29 | contract | Sex rate published only where both-sexes rate is. | R5 | CONFIRMED | 0 violations. |
| C30 | contract | Rates published to 0.1. | claim script | CONFIRMED | 0 rates with more than one decimal. |
| C31 | contract | `native_american`/`pacific_islander` never published. | claim script | CONFIRMED | 0 non-null rates for either group. |
| C32 | contract | Zero rates only at 7 documented cells. | R4 | CONFIRMED | 7 zero cells, all in documented set. |
| C33 | contract | 160 rows per `year × demographic × sex`. | R5 | CONFIRMED | 0 groups with length ≠ 160. |
| C34 | contract | No year 2022. | P5 | CONFIRMED | 2022 absent from gold. |
| C35 | bronze structure | Era 1 (2015-2017 to 2018-2020) has 6 race groups. | R2 | CONFIRMED | 2017-2020 have 6 demographic values each. |
| C36 | bronze structure | Era 2 (2019-2021 to 2022-2024) has 8 race groups. | R2 | CONFIRMED | 2021/2023/2024 have 8 demographic values each. |
| C37 | bronze structure | Suppression marker is `~` / `Insufficient Data`. | suppression check | CONFIRMED | Every null `data_value` has `~` symbol and `Insufficient Data` footnote; no other footnotes. |
| C38 | bronze structure | `data_value` null exactly where footnote symbol is `~`. | suppression check | CONFIRMED | For each file: null count = `~` count = both count; neither count = non-null count. |

## Code Findings

No claims were refuted. The targeted silent-failure audit of `transform.py` and `src/etl/health/cdc_atlas/_atlas.py` found only strict, fail-fast constructs:

- `_parse_rate` casts `data_value` with `strict=True`; any non-numeric value would raise.
- Suppression is verified with hard failures: a footnote other than `~`/`Insufficient Data`, or a mismatch between the footnote and `data_value` nullity, stops the run.
- `_map_categoricals` uses `replace_strict` for both race and sex maps; an unmapped bronze label would raise.
- `_check_shape` uses `replace_strict(VALUE_TYPES)` for detail level and hard-checks constants, topic, topicid, year, geography codes, and level-specific method labels.
- `to_gold` explicitly builds `tract_geoid` as `pl.lit(None, dtype=pl.Utf8)` and passes through `null_aggregate_geography` for state-row nulling.
- `read_topic` hard-checks that every window contains Georgia plus exactly the 159 counties from the counties dimension and that names match.
- `main()` asserts `bronze_rows == raw.height == gold.height == EXPECTED_ROWS` and raises if any rows were filtered.

No `coalesce`, `fill_null`, `fill_nan`, or `replace_strict(..., default=...)` fallbacks are used in the data-transforming path. The only left join (`_check_geography`) is a validation cross-check, not a data source.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- `_validation.json`: passed with 22 pass / 0 fail / 0 warning.
- `schema_hash`: `062c7ddac7ac4ea43dc3bd32cb435f4fc128677f7985bf436a1e35224ae72d9e`.
- All probes used fresh polars code reading bronze CSVs and gold Parquet directly; no transform functions were imported or executed as evidence.
- The suppression-pattern check output `mismatch=1544` for each file is the count of rows where neither null nor `~` holds (i.e., published rows), confirming the value/footnote agreement rather than contradicting it.

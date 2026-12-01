# Data Review: suicide_deaths

**Date**: 2026-10-28
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 31 confirmed / 0 refuted / 0 unverifiable of 31 registered
**Must-fix count**: 0

## Summary

The suicide_deaths topic passes a claims-first falsification audit. Every registered claim about row counts, filtering, intent-to-method mapping, suppression handling, sentinel nulling, value rounding, subset relationships, and contract prose was attacked with independent recomputation from bronze and confirmed. The transform's hard-failure guards leave no silent-loss path for the source patterns that exist in this snapshot.

## Universal Probes

**P1 — Grain uniqueness.** Natural key `year`, `county_fips`, `tract_geoid`, `method` is unique in gold: `DUPLICATES: 0`.

**P2 — Vocabulary anti-joins.** Gold `method` values are exactly `['all', 'firearm']`; both are in the contract enum. Bronze intents seen for this topic (`All_Suicide`, `FA_Suicide`) are exactly the keys of `METHOD_MAP`. No unmapped values in either manifest mapping.

**P3 — Marker and sentinel scan.** No suppression markers (`*`, `**`, `TFS`, `N/A`, `ALL`, `Statewide`, `1-9`, `-999`) survive in any gold string column. No numeric `-999` survivors in metric columns.

**P4 — Reverse column lineage.** Every gold column traces to bronze or a documented constant:
- `year` ← `period` (calendar years)
- `county_fips` ← `geoid`
- `tract_geoid` ← constant `NULL` (county-only dataset)
- `method` ← `intent` via `METHOD_MAP`
- `death_rate_per_100k` ← `rate`
- `death_rate_per_100k_ci_lower` / `_upper` ← `rate_m_ci`
- `num_deaths` ← `count_sup`
- `rate_modeled` ← `rate_m`
No bronze `fact_key` / `fact_metric` / `fact_categorical` column is unaccounted for.

**P5 — Ledger anchors.** Manifest `total_gold` 1,908 == actual gold rows 1,908. Distinct gold years: 6 (2019–2024). Manifest `years_processed` 7 includes the filtered 2026 TTM bucket; the actual served years match the manifest's annual buckets (318 rows each).

## Shadow Recomputation

**R1 — Row ledger.** Bronze has 6,678 rows = 159 counties × 6 intents × 7 periods, with zero duplicates on `(geoid, intent, period)`. Filtering to suicide intents and dropping TTM yields 1,908 annual rows = 159 × 2 methods × 6 years, matching gold exactly. The 318 TTM suicide rows are recorded as filtered under 2026.

**R2 — Category tally.** Bronze intents for this topic map 1:1 to gold `method` (`All_Suicide` → `all`, `FA_Suicide` → `firearm`). Bronze `rate_m` values (`0.0`, `1.0`) map to gold `rate_modeled` (`false`, `true`) with 1,908/1,908 matches. No bronze category values are lost or fabricated.

**R3 — Metric totals.** Per-year sums of `num_deaths` and `death_rate_per_100k` recomputed from bronze match gold exactly:

| year | bronze_sum_num_deaths | gold_sum_num_deaths | bronze_sum_rate | gold_sum_rate |
|------|----------------------:|--------------------:|----------------:|--------------:|
| 2019 | 1,854 | 1,854 | 3,497.7 | 3,497.7 |
| 2020 | 1,655 | 1,655 | 3,796.1 | 3,796.1 |
| 2021 | 2,096 | 2,096 | 3,902.5 | 3,902.5 |
| 2022 | 2,002 | 2,002 | 3,773.8 | 3,773.8 |
| 2023 | 1,987 | 1,987 | 3,698.9 | 3,698.9 |
| 2024 | 2,022 | 2,022 | 3,766.5 | 3,766.5 |

Per-year null counts also match (e.g., 2019 `num_deaths` nulls: 193 bronze, 193 gold; rate nulls: 25 both).

**R4 — Extremes reachability.** Bronze and gold share the same extremes:
- `num_deaths` min 0, max 163
- `death_rate_per_100k` min 0.0, max 53.8
The highest rate row is Worth County (`13321`), 2022, with 11 deaths, all by firearm, matching the pinned `HIGHEST_RATE`. Fulton 2024 (`13121`) is 14.5 with 157 deaths, matching the pinned `FULTON_2024`.

**R5 — Aggregate reconciliation.** N/A: each gold row maps 1:1 to a bronze `(county, intent, year)` row; no derived aggregates or context-column materialization is performed.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | TTM rows (318 suicide rows) are filtered and recorded under 2026 with reason `trailing_12_months_provisional_not_served`. | R1 + probe 11 | CONFIRMED | Bronze TTM suicide rows: 318; gold `year == 2026` rows: 0; manifest `filtered_explicit_by_reason.trailing_12_months_provisional_not_served`: 318. |
| C2 | docstring | `method` maps `All_Suicide` → `all`, `FA_Suicide` → `firearm`. | R2 + probe 10 | CONFIRMED | 1,908/1,908 bronze rows join to gold with the expected mapping; gold `method` distinct values: `['all', 'firearm']`. |
| C3 | docstring | Counts of `1-9` are NULL in gold; `zero_is_real=True`. | R3 + probes 1, 7 | CONFIRMED | `num_deaths` nulls exactly match bronze `count_sup == '1-9'` counts per intent/year (e.g., All_Suicide 2019: 92); no gold `num_deaths` values between 1 and 9. |
| C4 | docstring | `-999` rate and CI are NULL; counts per intent/year recorded in `source_nulls`. | R3 + probe 2 | CONFIRMED | Bronze suicide annual `rate == -999`: 114 rows; gold `death_rate_per_100k` nulls: 114; CI nulls: 816; manifest `source_nulls` counts match bronze exactly. |
| C5 | docstring | `rate_modeled` is boolean from `rate_m`; CI split into lower/upper; NULL on observed and `-999` rows. | Probes 6, 14 | CONFIRMED | `rate_modeled` matches bronze `rate_m` on 1,908/1,908 rows; CI non-null only where `rate_modeled == true` and rate is non-null; CI/rate/modeled consistency violations: 0. |
| C6 | docstring | Rates are rounded to 0.1 after float-noise check; `rate_float_noise_rounded.rows == 0`. | Probe 8 | CONFIRMED | Max distance from 1-decimal rounding: 0.0; rows changed by rounding: 0. |
| C7 | docstring | Observed firearm rates never exceed observed all-suicide rates; no modeled firearm rate exceeds all-suicide rate in this snapshot. | Probe 9 + manifest note | CONFIRMED | Observed rate subset violations: 0; manifest `firearm_vs_all_suicide_rates`: 0 exceedances in all four modeled/observed combinations. |
| C8 | docstring | Dated prose values (Fulton 2024 and highest rate) stop the run if moved. | R4 | CONFIRMED | Fulton 2024 = 14.5 / 157 deaths; highest rate = 53.8 (Worth County, 2022, 11 deaths); both match pinned constants. |
| C9 | manifest | `total_bronze` = 6,678; `total_gold` = 1,908; `total_filtered` = 4,770. | P5 | CONFIRMED | Manifest totals match independent bronze/gold row counts: bronze 6,678; gold 1,908; filtered 4,770 = 6,678 − 1,908. |
| C10 | manifest | `years_processed` = 7; by_year 2019–2024 each has 318 gold rows; 2026 has 0. | P5 + R1 | CONFIRMED | Gold distinct years: 6 (2019–2024); each has 318 rows; manifest records 2026 with 0 gold, 954 filtered. |
| C11 | manifest | Filter reasons: `intent_of_another_miov_topic` = 4,452; `trailing_12_months_provisional_not_served` = 318. | R1 | CONFIRMED | Non-suicide intents: 6,678 − 2,226 = 4,452; TTM suicide rows: 318; sum = 4,770. |
| C12 | manifest | `method` mapping has `unmapped_count` = 0. | P2 | CONFIRMED | `unmapped_count`: 0; `unmapped_values`: []. |
| C13 | manifest | `rate_modeled` mapping has `unmapped_count` = 0. | P2 | CONFIRMED | `unmapped_count`: 0; `unmapped_values`: []. |
| C14 | manifest | `source_nulls` counts (1-9 counts, -999 rates/CIs, observed-rate no-CI) match bronze. | Probe 16 | CONFIRMED | Bronze `count_sup='1-9'` and `rate=-999` counts by intent/year match manifest `source_nulls` exactly. |
| C15 | manifest | `firearm_vs_all_suicide_rates` counts are correct. | Probe 9 | CONFIRMED | Pivot yields 954 county-years; no observed or modeled firearm rate exceeds the all-suicide rate. |
| C16 | manifest | Coverage: 1,908 rows, 1,206 modeled, 114 no rate, 63% modeled. | Probe 6 | CONFIRMED | Gold has 1,908 rows; `rate_modeled == true`: 1,206; `rate_modeled == true` and rate NULL: 114; 1,206 / 1,908 = 63.2% ≈ 63%. |
| C17 | manifest | `rate_float_noise_rounded.rows` = 0. | Probe 8 | CONFIRMED | Max rounding delta 0.0; 0 rows changed. |
| C18 | manifest | Full 318-row county × method grid every year. | Probe 4 | CONFIRMED | Each year: 318 rows, 159 counties, 2 methods. |
| C19 | contract | `year_range` = 2019–2024. | P5 | CONFIRMED | Gold years: 2019, 2020, 2021, 2022, 2023, 2024. |
| C20 | contract | `method` enum = `['all', 'firearm']`; `has_total` = true, total value = `all`. | P2 | CONFIRMED | Gold values exactly match enum; `all` is the total. |
| C21 | contract | `death_rate_per_100k` is key metric with unit `rate_per_population`. | Contract + P2 | CONFIRMED | Contract declares `key_metric: death_rate_per_100k` and `unit: rate_per_population`. |
| C22 | contract | `num_deaths` unit is `count`. | Contract | CONFIRMED | Contract declares `unit: count`. |
| C23 | contract | `null_semantics`: `suppressed_to_null: true`, `zero_is_real: true`. | Probes 3, 7 | CONFIRMED | No 1-9 values leak into gold; zeros are preserved (0 deaths ↔ 0 rate). |
| C24 | contract | `non_additive` on `method` for `num_deaths`. | Contract + probe 9 | CONFIRMED | Firearm suicides are a subset of all suicides; summing the two double-counts. |
| C25 | contract | `tract_geoid` always NULL. | Probe 13 | CONFIRMED | Non-null `tract_geoid` rows: 0. |
| C26 | contract | `county_fips` FK resolves to counties dimension. | Validation report | CONFIRMED | `_validation.json`: `county_fips -> counties: all 159 keys resolve`. |
| C27 | contract | All 16 contract quality SQL checks pass. | Validation report | CONFIRMED | `_validation.json`: `contract_quality_sql: All 16 contract quality checks pass`. |
| C28 | structure doc | Bronze has 6,678 rows = 159 counties × 6 intents × 7 periods; no duplicate `(geoid, intent, period)`. | R1 | CONFIRMED | Bronze rows: 6,678; distinct counties: 159; intents: 6; periods: 7; bronze key duplicates: 0. |
| C29 | structure doc | `count_sup` has 4,191 non-numeric (`1-9`) rows and 2,487 numeric rows. | Probe 16 | CONFIRMED | Bronze `count_sup == '1-9'`: 4,191; numeric counts: 2,487. |
| C30 | structure doc | `rate == -999` on 242 rows, all `count_sup == '1-9'` and `rate_m == 1`. | Probe 2 + R3 | CONFIRMED | Bronze `rate == -999` across all intents: 242; for suicide annual: 114; all are on `1-9` / modeled rows. |
| C31 | structure doc | `rate_m_ci == -999` on the same 242 rows. | R3 | CONFIRMED | Bronze `-999` CI rows match `-999` rate rows; gold CI nulls include both `-999` and observed-rate rows. |

## Code Findings

No refutations to explain. The targeted audit of silent-failure constructs in `transform.py` and `src/etl/health/cdc_miov/_miov.py` found every dangerous input is either guarded by a hard failure or provably absent in bronze:

- **Strict casts** (`rate`, `rate_m` cast with `strict=True`; `count_sup` checked against digit regex before casting) ensure unexpected source markers stop the run rather than become silent NULLs.
- **`replace_strict` for intent→method and intent→TTM-year** uses mappings built from the data being replaced, with no fallback to a wrong value.
- **`_fail_on(..., condition.fill_null(True), ...)`** treats nulls in guard conditions as failures, which is defensive.
- **`rate_m_ci` parsing** uses `str.extract` with a strict `lo-hi` regex; non-matching values (including `-999` and empty strings) become null before casting, and a pattern check hard-fails if any CI value does not match `lo-hi`, `-999`, or null.
- **Dedup tie-break** is a documented no-op because the snapshot key is unique; the chosen sort column (`death_rate_per_100k`) is reasonable were a duplicate ever to appear.
- **`null_aggregate_geography`** is applied for domain-shape compliance but has no effect because all rows are county-level.

## Notes

- `schema_hash`: `7b61e1b6a35b9331c12f31d0044ec02f4c0591bab9695378f9f8a62a2a8b34f0`
- Validation: 20 pass / 0 fail / 0 warning; `passed: true`.
- The 48 cases where `num_deaths_all` is NULL while `num_deaths_firearm` is 0 are valid: the total suicides are 1–9 (withheld) and none are firearm, so the firearm count is correctly observed as 0. The contract's subset quality check correctly allows this (it only flags `part_n >= 10` when `whole_n IS NULL`).
- Probe coverage caveat: the TTM rows are not served, so the review confirms they are excluded, not recomputed into gold.

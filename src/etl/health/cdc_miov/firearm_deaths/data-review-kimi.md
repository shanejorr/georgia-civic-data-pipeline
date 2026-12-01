# Data Review: firearm_deaths

**Date**: 2026-10-28
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 24 confirmed / 0 refuted / 0 unverifiable of 24 registered
**Must-fix count**: 0

## Summary

The `firearm_deaths` transform faithfully reflects the shared CDC MIOV county snapshot. Independent recomputation from bronze matches gold row counts, metric totals, extremes, and the cross-intent subset checks exactly. All quality checks pass, the grain is unique, and every gold column traces to a documented bronze source or constant.

## Universal Probes

**P1 — Grain uniqueness** — `DUPLICATES: 0`; grain `['year', 'county_fips', 'tract_geoid']` holds.

**P2 — Vocabulary anti-joins** — No gold string values outside contract expectations; manifest `rate_modeled` maps both bronze values (`0.000000000000000`, `1.000000000000000`) with `unmapped_count: 0`.

**P3 — Marker and sentinel scan** — No suppression markers (`*`, `**`, `TFS`, `N/A`, `ALL`, `Statewide`, `1-9`, `-999`) survive in gold string columns.

**P4 — Reverse column lineage** — Every gold column traces to bronze (`county_fips`←`geoid`, `death_rate_per_100k`←`rate`, CI←`rate_m_ci`, `num_deaths`←`count_sup`, `rate_modeled`←`rate_m`, `year`←`period`/TTM window), `tract_geoid` is the documented constant NULL, and `detail_level` is dropped at export as expected.

**P5 — Ledger anchors** — Manifest `total_gold` 954 == actual 954; per-year counts match 159 for 2019–2024 and 0 for the filtered 2026 TTM window.

## Shadow Recomputation

**R1 — Row ledger** — Bronze `FA_Deaths` calendar rows = 954; gold rows = 954 (`159 counties × 6 years`); MATCH.

**R2 — Category tally** — The only categorical is `rate_modeled`; bronze values map 1-to-1 to gold booleans with no unmapped values.

**R3 — Metric totals** — Published-count sums by year match exactly:

| year | bronze | gold |
|------|--------|------|
| 2019 | 1315 | 1315 |
| 2020 | 1532 | 1532 |
| 2021 | 1809 | 1809 |
| 2022 | 1798 | 1798 |
| 2023 | 1679 | 1679 |
| 2024 | 1599 | 1599 |

Withheld (1-9) counts per year also match the manifest (e.g., 2019: 101).

**R4 — Extremes reachability** — Bronze FA_Deaths rate range (excl. `-999`) is 0.0–65.4; gold range is 0.0–65.4. Bronze FA_Deaths count range is 0–258; gold range is 0–258. Top rate row matches: Jefferson County `13163`, 2022, 10 deaths, 65.4.

**R5 — Aggregate reconciliation** — No aggregate rows; every row is a county. N/A.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Trailing 12 months (TTM) are not served; 159 FA_Deaths TTM rows recorded as filtered under 2026. | C_TTM | CONFIRMED | `FA_Deaths TTM rows: 159`; window `June, 2025 to May, 2026`; manifest records under year 2026 with reason `trailing_12_months_provisional_not_served`. |
| C2 | docstring | Snapshot date, calendar years, and `data_as_of` are pinned to 2026-10-24, 2019–2024, and 2026-05-14. | C_PINS | CONFIRMED | File `miov_county_psx4-wq38_2026-10-24.csv`; calendar years `[2019, 2020, 2021, 2022, 2023, 2024]`; annual `data_as_of` = `['2026-05-14T00:00:00.000']`. |
| C3 | docstring | Counts of 1-9 become `num_deaths` NULL; `rate_modeled` is true exactly on those rows. | C_SUPP | CONFIRMED | 597 withheld bronze rows → 597 NULL counts and 597 `rate_modeled=True`; 357 observed rows → 357 non-NULL counts and 357 `rate_modeled=False`. |
| C4 | docstring | `-999` in rate and CI becomes NULL in gold. | C_SENTINEL | CONFIRMED | 43 bronze `-999` rate rows → 43 NULL `death_rate_per_100k`, 43 NULL `ci_lower`, 43 NULL `ci_upper`. |
| C5 | docstring | Rates are rounded to CDC's 0.1 after checking float noise only. | C_ROUND | CONFIRMED | `max |rate - round(rate,1)| = 0.0`; rows changed by rounding = 0. |
| C6 | docstring | Fulton County 2024: 250 deaths, 23.2 per 100k. | C_FULTON | CONFIRMED | Gold row: `{'county_fips': '13121', 'year': 2024, 'num_deaths': 250, 'death_rate_per_100k': 23.2}`. |
| C7 | docstring | Highest rate: Jefferson County 2022, 10 deaths, 65.4 per 100k. | C_TOP | CONFIRMED | Gold top row: `{'year': 2022, 'county_fips': '13163', 'num_deaths': 10, 'death_rate_per_100k': 65.4}`; bronze FA_Deaths top rate row matches. |
| C8 | docstring/manifest | Firearm deaths are never below firearm suicides + homicides; subset checks pass. | C_SUBSETS | CONFIRMED | Independent pivot: 172 county-years with all three published, 65 where FA_Deaths exceeds the sum, totals 6603 vs 6413; 0 subset violations; 0 subset counts ≥10 under a withheld total; 0 observed-rate violations. |
| C9 | docstring/manifest | Implied populations agree across intents for county-years with 10+ deaths and observed rates. | R_POP | CONFIRMED | 261 county-years with 2+ observed intents (10+ deaths); 0 cases where implied-population intervals (rate ± 0.05) fail to overlap. |
| C10 | manifest | Bronze total 6,678 rows; gold total 954; filtered total 5,724. | P5, R1 | CONFIRMED | `calendar FA_Deaths rows = 954`; manifest `total_bronze=6678`, `total_gold=954`, `total_filtered=5724`. |
| C11 | manifest | Each calendar year has 954 bronze rows (159 counties × 6 intents) and 159 gold rows. | P5, R1 | CONFIRMED | Per-year bronze=954 and gold=159 for 2019–2024. |
| C12 | manifest | Filter reasons: 5,565 rows for other MIOV topics; 159 TTM rows not served. | P5, manifest | CONFIRMED | `filtered_explicit_by_reason`: `intent_of_another_miov_topic=5565`, `trailing_12_months_provisional_not_served=159`. |
| C13 | manifest | `rate_modeled` mapping has 0 unmapped values. | P2 | CONFIRMED | Manifest `categorical_mappings.rate_modeled.unmapped_count=0`. |
| C14 | manifest | `source_nulls` counts match: 1-9 counts, -999 rates/CIs, no-interval observed rows. | C_SUPP, C_SENTINEL | CONFIRMED | Withheld counts and -999 rows per year match manifest `source_nulls` exactly. |
| C15 | manifest | Coverage: 63% modeled, 43 no-rate county-years. | gold query | CONFIRMED | `rate_modeled` = 597/954 (63%); `no_rate` = 43. |
| C16 | contract | `year` range is 2019–2024. | gold query | CONFIRMED | Gold `year` min=2019, max=2024. |
| C17 | contract | `tract_geoid` is always NULL. | P4, quality check | CONFIRMED | `county_rows_only` quality check passes; no populated `tract_geoid` values. |
| C18 | contract | `death_rate_per_100k` is the key metric, `rate_per_population`, non-negative. | contract + gold | CONFIRMED | Contract declares `key_metric: death_rate_per_100k`, `unit: rate_per_population`; no negative rates. |
| C19 | contract | `num_deaths` is 0 or ≥10; never 1–9. | quality check | CONFIRMED | `published_count_zero_or_at_least_10` passes; 0 rows between 1–9. |
| C20 | contract | Zero deaths exactly when rate is 0. | quality check | CONFIRMED | `zero_deaths_exactly_when_rate_zero` passes. |
| C21 | contract | Rate is inside its credible interval wherever interval is published. | quality check | CONFIRMED | `rate_inside_its_credible_interval` passes; 0 violations. |
| C22 | contract | Count withheld exactly when `rate_modeled` is true; interval present exactly on published modeled rates. | quality check | CONFIRMED | Both consistency quality checks pass. |
| C23 | contract | Full 159-county grid every year. | quality check | CONFIRMED | `full_county_grid_every_year` passes. |
| C24 | structure doc | Bronze has 6,678 rows = 159 counties × 6 intents × 7 periods with no duplicate `(geoid, intent, period)`. | bronze query | CONFIRMED | `bronze.height = 6678`; duplicate group-by returns 0 rows. |

## Code Findings

No refuted claims. Silent-failure constructs audited:

- **Strict casts** on `count_sup` and `rate` (after filtering out documented markers) are safe because `_stage_values` and `_check_value_pattern` hard-fail on any unexpected value.
- **`replace_strict(..., default=None)`** for TTM year assignment in `_add_years` falls back to NULL for unknown intents, but the subsequent `year < 2000` / NULL check hard-fails, so no silent loss.
- **`_intent_value(...).first()`** in `_firearm_county_years` would silently pick one row if duplicates existed, but `read_snapshot` already hard-fails on duplicate `(geoid, intent, period)`.
- **`deduplicate_by_levels`** with `sort_col=KEY_METRIC` is a documented no-op here; the snapshot uniqueness guarantee makes it unreachable.
- **`fill_null(1)`** in the subset check `no firearm deaths but a firearm suicide or homicide` correctly treats a withheld subset count under a zero total as a violation (a zero total cannot mask a positive subset). The dangerous input does not occur in bronze, and the check would fail if it did.
- **`null_aggregate_geography`** is applied with county-only rules; it is a no-op for this topic and safe.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- `_validation.json`: 20 pass / 0 fail / 0 warning.
- Contract `schema_hash`: `60815cc0b3fff72f6c09a94ecdd6e46c83e862ba271741fc3df4af38826bde22`.
- The manifest's `years_processed: 7` includes the filtered 2026 TTM window; actual gold years are 2019–2024 (6 years), which is the intended behavior.
- All probes used fresh polars code against bronze and gold; no transform functions were imported or executed as evidence.

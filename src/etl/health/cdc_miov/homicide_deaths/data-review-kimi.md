# Data Review: homicide_deaths

**Date**: 2026-10-28
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 22 confirmed / 0 refuted / 0 unverifiable of 22 registered
**Must-fix count**: 0

## Summary

The homicide_deaths transform faithfully reproduces CDC MIOV's homicide and firearm-homicide county rows for calendar years 2019–2024. Independent recomputation from the shared bronze snapshot confirms the row ledger, intent→method mapping, suppression markers, -999 sentinel handling, credible-interval split, pinned prose values, and subset constraints all match the manifest and contract. No silent-failure construct in the shared `_miov.py` reader or the topic transform was found to mis-handle the actual bronze inputs.

## Universal Probes

**P1 — Grain uniqueness.** Natural key `year`, `county_fips`, `tract_geoid`, `method` is unique in gold: `UNIQUE — grain holds` (0 duplicates across 1,908 rows).

**P2 — Vocabulary anti-joins.** Gold `method` values are exactly `['all', 'firearm']`; contract enum matches. Manifest `bronze_values_seen` for `method` (`All_Homicide`, `FA_Homicide`) and `rate_modeled` (`0.000000000000000`, `1.000000000000000`) are fully covered by their `map_used` keys; `unmapped_count` is 0 for both.

**P3 — Marker and sentinel scan.** No survivor markers (`*`, `**`, `TFS`, `N/A`, `ALL`, `Statewide`, `-999`, `1-9`) found in any gold string column. Numeric checks: 0 rows with `death_rate_per_100k == -999`, 0 rows with CI bounds == -999.

**P4 — Reverse column lineage.** Every gold column traces to bronze: `year` ← `period`, `county_fips` ← `geoid`, `tract_geoid` ← documented constant NULL, `method` ← `intent`, `death_rate_per_100k` ← `rate`, CI bounds ← `rate_m_ci` split, `num_deaths` ← `count_sup`, `rate_modeled` ← `rate_m`. Bronze columns not in gold (`name`, `st_geoid`, `st_name`, `data_as_of`, `ttm_date_range`) have documented exclusions in `bronze-data-structure.md` (dimension attribute, constants, provenance, TTM filtering).

**P5 — Ledger anchors.** Manifest `total_gold` (1,908) equals actual gold rows (1,908). `by_year` records 2019–2024 with 318 rows each and 2026 with 0 gold rows; distinct gold years are 2019–2024. `years_processed` = 7 counts the filtered TTM year as well, which the manifest transparently records.

## Shadow Recomputation

**R1 — Row ledger.** Reading bronze directly, filtering to `All_Homicide` + `FA_Homicide` and excluding `TTM` yields 1,908 rows, exactly matching gold. Per-year: 318 rows for each of 2019–2024 (159 counties × 2 methods). **MATCH**.

**R2 — Category tally.** Bronze homicide intents are exactly `All_Homicide` and `FA_Homicide`; after mapping gold produces exactly `all` and `firearm`. Bronze `rate_m` values are 0.0 and 1.0; gold `rate_modeled` is `False`/`True`. No unmapped bronze values. **MATCH**.

**R3 — Metric totals.** Summing only the published numeric counts in bronze (excluding `1-9`) by year and intent gives the same totals as gold `num_deaths` for every year/method cell (e.g., 2019 all: 592; 2019 firearm: 476; 2024 all: 696). Gold's 1,160 NULL counts correspond to bronze's 1,160 `1-9` rows. **MATCH**.

**R4 — Extremes reachability.** Bronze homicide rates (excluding `-999`) range 0.0–47.0; gold `death_rate_per_100k` ranges 0.0–47.0. The bronze maximum is Terrell County (13273) 2023 firearm, rate 47.0, count `1-9` — exactly the gold maximum and the contract's highest-rate example. Bronze published counts range 0–205; gold `num_deaths` ranges 0–205 (Fulton County 2022 all: 205). Bronze `-999` rates (18 rows) and `1-9` counts (1,160 rows) are fully accounted for by gold NULLs. **MATCH**.

**R5 — Aggregate reconciliation.** Not applicable: no derived aggregate rows; every gold row is a direct bronze county×intent×year row.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| D1 | docstring | TTM rows are not served and recorded as filtered under 2026 with reason `trailing_12_months_provisional_not_served`. | Bronze has 318 homicide TTM rows; gold has 0 year-2026 rows; manifest records 318 filtered under 2026 with that reason. | CONFIRMED | `Bronze homicide TTM rows: 318`; `Gold year 2026 rows: 0`; manifest `filtered_explicit_by_reason`: `trailing_12_months_provisional_not_served: 318`. |
| D2 | docstring | `method` maps `All_Homicide` → `all` and `FA_Homicide` → `firearm`. | Anti-join + distinct-value check. | CONFIRMED | Gold `method` values: `['all', 'firearm']`; manifest `map_used`: `{"All_Homicide": "all", "FA_Homicide": "firearm"}`; `unmapped_count: 0`. |
| D3 | docstring | Counts of `1-9` become NULL in `num_deaths`. | Count bronze `1-9` rows and gold NULL `num_deaths` rows. | CONFIRMED | Bronze homicide `1-9` rows: 1,160; gold `num_deaths` NULL rows: 1,160. |
| D4 | docstring | `-999` in rate and both CI bounds becomes NULL. | Count bronze `-999` rows and gold NULL rate/CI rows. | CONFIRMED | Bronze homicide `-999` rate rows: 18; `-999` CI rows: 18; gold `death_rate_per_100k` NULL: 18; gold `death_rate_per_100k_ci_lower` NULL on modeled-with-no-rate rows: 18. |
| D5 | docstring | `rate_modeled` is a boolean outside the grain. | Schema check + value check. | CONFIRMED | Gold `rate_modeled` dtype is `Boolean`; contract `exclude_from_grain: true`; grain uniqueness holds with `method` but not `rate_modeled`. |
| D6 | docstring | Rates are rounded to CDC's 0.1 after float-noise check. | Test every non-null rate is a 0.1 multiple; manifest note. | CONFIRMED | `Rates not at 0.1 increment: 0`; manifest `rate_float_noise_rounded.rows: 0`. |
| D7 | docstring | One modeled firearm rate exceeds its all-homicide rate: Terrell County 2023, firearm 47.0 vs all 45.5, firearm inside all interval. | Pivot gold by method and compare. | CONFIRMED | `Firearm above all: 1 row` — county_fips 13273, 2023, all 45.5, firearm 47.0, both modeled, firearm inside all interval. Matches `FIREARM_ABOVE_ALL`. |
| D8 | docstring | Data is by county of residence (`county_fips`). | Source provenance + column lineage. | CONFIRMED | `bronze-data-structure.md`: "County rows only"; contract `county_fips` description: "decedent's county of residence"; source is MIOV county file. |
| D9 | docstring | Dated prose values are pinned: Fulton 2024 (181, 16.8), highest rate (Terrell 2023, 47.0, CI 21.3-103.7), highest observed (Bibb 2022, 59, 37.8). | Query gold for each pinned value. | CONFIRMED | Fulton 2024 all: `num_deaths=181, death_rate_per_100k=16.8`; highest: Terrell 2023 firearm `47.0 (21.3-103.7)`; highest observed: Bibb 2022 all `59 deaths, 37.8`. |
| M1 | manifest | 6,678 bronze rows; 1,908 gold rows; 4,770 filtered. | Direct counts from bronze and gold. | CONFIRMED | Bronze file rows: 6,678; gold rows: 1,908; manifest `total_filtered`: 4,770. |
| M2 | manifest | 2019–2024 each have 318 gold rows; 2026 has 0 gold rows. | Group gold by year; compare to manifest `by_year`. | CONFIRMED | Gold by year: 318 for each 2019–2024; manifest `by_year` matches. |
| M3 | manifest | Filter reasons: 4,452 other-intent rows, 318 trailing-12-month rows. | Sum manifest `filtered_explicit_by_reason`. | CONFIRMED | `intent_of_another_miov_topic: 4452`; `trailing_12_months_provisional_not_served: 318`; total 4,770. |
| M4 | manifest | `source_nulls` counts match bronze markers exactly. | Recompute per-intent per-year counts from bronze. | CONFIRMED | 1-9 counts, -999 rate counts, -999 CI counts, and observed-no-interval counts match manifest values for every intent/year cell. |
| M5 | manifest | Coverage: 1,160 modeled rows, 18 no-rate rows, 61% modeled. | Recompute from gold. | CONFIRMED | `gold.filter(rate_modeled).height = 1160`; `gold.filter(rate_modeled & rate.is_null).height = 18`; `1160 / 1908 = 60.8%` → rounded 61%. |
| C1 | contract | Year range is 2019–2024 calendar years only. | Min/max year in gold. | CONFIRMED | Gold `year` min/max: 2019 / 2024. |
| C2 | contract | `county_fips` is populated; `tract_geoid` is always NULL. | Null checks. | CONFIRMED | `county_fips null: 0`; `tract_geoid not null: 0`. |
| C3 | contract | `method` enum is `all`/`firearm`; `all` is total; `firearm` is subset. | Vocabulary check + subset quality checks. | CONFIRMED | Enum values match gold; no firearm count/rate violations; `non_additive` declared. |
| C4 | contract | `death_rate_per_100k` is non-negative and is the key metric. | Range check + schema check. | CONFIRMED | No negative rates; contract `key_metric: death_rate_per_100k`, `unit: rate_per_population`. |
| C5 | contract | `num_deaths` is 0 or ≥10 when published; `1-9` is NULL. | Quality check + bronze cross-check. | CONFIRMED | `SELECT COUNT(*) WHERE num_deaths BETWEEN 1 AND 9` = 0; bronze has no homicide counts 1-9 as numbers. |
| C6 | contract | `rate_modeled` true exactly when `num_deaths` is NULL. | Direct filter. | CONFIRMED | `rate_modeled true AND num_deaths not null: 0`; `withheld-modeled violations: 0`. |
| C7 | contract | CI bounds present exactly for published modeled rates. | Null-pattern check. | CONFIRMED | `rate inside CI violations: 0`; 1,142 rows have both bounds (1,160 modeled − 18 no-rate); 766 rows have no bounds (observed rates). |
| C8 | contract | `zero_is_real` is true. | Check zero-death rows have rate 0.0. | CONFIRMED | `zero death/rate violations: 0`; 537 bronze/gold zero-count rows. |
| C9 | contract | `method` is non-additive for `num_deaths` because firearm is a subset of all. | Quality checks + pivot check. | CONFIRMED | `firearm count violation rows: 0`; `non_additive` block present in contract. |

## Code Findings

No refutations to explain. Silent-failure constructs audited in `src/etl/health/cdc_miov/_miov.py` and the topic `transform.py`:

- `read_bronze_file(..., infer_schema_length=0)` keeps `geoid` as string, preserving any leading zeros (not needed for Georgia 13000–13399, but correct). Verified from source code.
- `_stage_values` casts `rate` and `rate_m` with `strict=True`, so any new sentinel would stop the run rather than silently become NULL.
- `_stage_values` checks that `count_sup` is either `1-9` or all digits; any other marker stops the run.
- `_stage_values` checks that `rate_m_ci` is NULL, `-999`, or matches `lo-hi`; malformed intervals stop the run.
- `_check_value_pattern` enforces the source's row-type invariants (count withheld ↔ modeled, `-999` ↔ `-999`, interval present ↔ modeled, count 0 ↔ rate 0, etc.) as hard failures.
- `parse_values` uses `replace_strict` for intent→method mapping; an unexpected intent would fail. `select_intents` already restricts to known intents.
- `deduplicate_by_levels` is a documented no-op because the source has no duplicate keys; the tie-break on `KEY_METRIC` would keep a published rate over NULL if a duplicate ever appeared.
- `null_aggregate_geography` is applied for the domain's shape but has no effect because all rows are county rows.

All dangerous inputs checked above provably do not occur in this bronze snapshot, and the constructs that would mishandle them are guarded by hard failures.

## Notes

- `schema_hash`: `7b61e1b6a35b9331c12f31d0044ec02f4c0591bab9695378f9f8a62a2a8b34f0`.
- Validation: 20 pass / 0 fail / 0 warning (`_validation.json`).
- The contract's `value_coverage` for `method` reports `all: 943` and `firearm: 947` rows. This counts rows where the key metric is non-null (i.e., excludes the 11 all and 7 firearm `-999` no-rate rows), matching the emitter's definition. The actual per-method row counts are 954 each.
- Probe coverage: all universal probes and R1–R5 shadow recomputes ran against raw bronze and gold with fresh polars code; no transform code was reused.

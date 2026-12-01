# Data Review: uninsured

**Date**: 2026-10-28
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 36 confirmed / 0 refuted / 0 unverifiable of 36 registered
**Must-fix count**: 0

## Summary

The SAHIE uninsured topic's claims survive independent falsification. Shadow recomputation from raw bronze JSON files reproduces 239,318 gold rows and every metric exactly; grain uniqueness holds; vocabulary maps are complete; and all published partition/nesting relationships in the served years match the source. No silent-failure constructs were found in the implementation.

## Universal Probes

**P1 — Grain uniqueness.** Natural key `year, county_fips, district_code, tract_geoid, demographic, sex, age_bracket, income_to_poverty` has **0 duplicates** in gold (`UNIQUE — grain holds`).

**P2 — Vocabulary anti-joins.**
- P2a (gold ⊂ contract enum): all four categoricals are clean — `demographic` 8/8, `sex` 3/3, `age_bracket` 7/7, `income_to_poverty` 6/6 values in enum.
- P2b (bronze values mapped): all bronze category codes are present in the manifest maps — `demographic` 8 codes, `sex` 3, `age_bracket` 7, `income_to_poverty` 6; `unmapped_count` is 0 for all.
- P2c (enum ⊄ produced): not applicable — every enum value appears in gold.

**P3 — Marker and sentinel scan.** No suppression-marker survivors in any string column (`scan complete`, 0 hits for `*`, `**`, `TFS`, `N/A`, `ALL`, `Statewide`).

**P4 — Reverse column lineage.** Every gold column traces to a bronze column or a documented constant:
- `year` ← `YEAR`
- `county_fips` ← `GEOID` (NULL on state rows)
- `district_code`, `tract_geoid` ← documented `NULL` constants
- `demographic`, `sex`, `age_bracket`, `income_to_poverty` ← `RACECAT`, `SEXCAT`, `AGECAT`, `IPRCAT`
- metrics ← corresponding `*_PT` / `*_MOE` columns
Dropped columns (`*_LB90`, `*_UB90`, `PCTIC_PT`, `PCTIC_MOE`) are documented redundant in the manifest note with 0 violations.

**P5 — Ledger anchors.**
- Manifest `row_counts.total_gold`: 239,318
- Actual gold parquet rows: 239,318
- Manifest `years_processed`: 19 (includes 2006–2007 as filtered)
- Distinct gold years: 2008–2024 (17 served years)
- 2006–2007 filtered: 6,652 rows, matching manifest

## Shadow Recomputation

**R1 — Row ledger.** Reading bronze JSON directly and keeping only `YEAR >= 2008` yields exactly the manifest per-year bronze counts and the gold row counts:

```
2008: 8,195  2009: 8,195  2010: 10,580  2011: 10,580
2012: 12,696  2013: 12,696  2014: 15,630  2015: 15,630
2016: 15,630  2017: 15,630  2018: 15,630  2019: 15,630
2020: 15,630  2021: 15,990  2022: 15,990  2023: 15,990
2024: 18,996
```

Total served bronze = 239,318 = total gold. Expansion factor 1.0 every year.

**R2 — Category tally.** Raw bronze distinct codes (served years) and their gold mappings:
- `AGECAT` 0–6 → `all, 18_64, 40_64, 50_64, under_19, 21_64, 21_29`
- `IPRCAT` 0–5 → `all, at_or_below_200_pct, at_or_below_250_pct, at_or_below_138_pct, at_or_below_400_pct, 138_to_400_pct`
- `SEXCAT` 0–2 → `all, male, female`
- `RACECAT` 0–7 → `all, white, black, hispanic, native_american, asian, pacific_islander, multiracial`

These match both the contract enums and the distinct values in gold.

**R3 — Metric totals.** An independent full outer join (using sentinels for nullable keys) of bronze-derived values against gold on the natural key matched **239,318 rows** with **0 mismatches** across all eight metric columns:

```
uninsured_rate mismatches: 0
uninsured_rate_moe mismatches: 0
num_uninsured mismatches: 0
num_uninsured_moe mismatches: 0
num_population mismatches: 0
num_population_moe mismatches: 0
num_insured mismatches: 0
num_insured_moe mismatches: 0
```

**R4 — Extremes reachability.** Bronze global min/max are present in gold after scaling/renaming:

| Metric | Bronze min/max | Gold min/max |
|---|---|---|
| uninsured_rate | 2.6 / 82.9 | 2.6000 / 82.9000 |
| uninsured_rate_moe | 0.3 / 16.5 | 0.3000 / 16.5000 |
| num_uninsured | 3 / 1,848,505 | 3 / 1,848,505 |
| num_uninsured_moe | 1 / 30,380 | 1 / 30,380 |
| num_population | 17 / 9,088,938 | 17 / 9,088,938 |
| num_population_moe | 0 / 30,874 | 0 / 30,874 |
| num_insured | 12 / 7,818,538 | 12 / 7,818,538 |
| num_insured_moe | 3 / 33,702 | 3 / 33,702 |

**R5 — Aggregate reconciliation.** Recomputed from bronze (served years):
- Sex partition (`male + female = all`, excluding `under_19`): 0 violations under the claimed tolerances (exact from 2013, within 1 person before).
- County → state partition (159 counties sum to state row): 0 violations under the claimed tolerances (exact from 2013, within 20 people before).
- Race partition (2021+, 7 groups sum to `all`): 0 violations for `num_population`, `num_uninsured`, `num_insured`.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Universe is people under 65; `age_bracket='all'` means under 65. | Contract prose + structure doc AGECAT 0 label | CONFIRMED | Structure doc: AGECAT 0 = "Under 65 years"; contract description matches. |
| C2 | docstring | 2006–2007 CPS-based series is read, checked, then dropped whole. | P5 ledger + manifest | CONFIRMED | Manifest: 6,652 rows filtered with reason `cps_based_series_not_comparable`; gold years start 2008. |
| C3 | docstring | 2008–2024 ACS-based series served; category coverage grows by year. | P5 years + R2 category tally + contract value_coverage | CONFIRMED | Gold years 2008–2024; AGECAT/IPRCAT/RACECAT coverage matches era table. |
| C4 | docstring | From 2013 counts add exactly across sexes/counties; 2008–2012 off by rounding. | R5 recomputation + manifest note | CONFIRMED | Sex/county partitions: 0 violations within tolerances; manifest `county_sum_vs_state_row_max_abs_diff` shows non-zero diffs only 2008–2012, max 16. |
| C5 | docstring | Race on `demographic` FK, sex on `sex` categorical. | R2 maps + contract FK declarations | CONFIRMED | `demographic` joins to `demographics.demographic`; `sex` is a topic categorical with enum. |
| C6 | docstring | County rows always `demographic='all'`; race is state-only. | Independent bronze scan + validation SQL | CONFIRMED | `RACECAT>0` on `GEOCAT=50` rows: 0; validation `race_rows_only_on_state_row` passes. |
| C7 | docstring | `age_bracket='all'` maps to SAHIE AGECAT 0 (Under 65). | R2 category tally | CONFIRMED | AGECAT 0 maps to `all`; all other AGECAT codes map to bands. |
| C8 | docstring | `age_bracket` and `income_to_poverty` are declared `non_additive`. | Contract `non_additive` block | CONFIRMED | Both columns carry `non_additive` declarations with stated overlap reasons. |
| C9 | docstring | Served metrics are PCTUI/100, PCTUI_MOE/100, NUI, NIPR, NIC and their margins as integers. | R3 metric diff | CONFIRMED | 239,318 rows joined with 0 mismatches; all metrics present. |
| C10 | docstring | Bounds and PCTIC dropped as redundant with 0 violations. | Manifest redundancy note | CONFIRMED | All 7 redundancy checks report 0 violations; dropped list matches. |
| C11 | docstring | `num_population_moe = 0` on every `income_to_poverty='all'` row; positive on income-range rows. | Independent bronze scan | CONFIRMED | 41,138 `IPRCAT=0` rows with `NIPR_MOE=0`; 198,180 `IPRCAT>0` rows with `NIPR_MOE>0`; 0 exceptions. |
| C12 | docstring | `uninsured_rate` served as published, never recomputed. | R4 extremes + R3 exact match | CONFIRMED | Gold `uninsured_rate` values are exactly bronze PCTUI_PT/100 (rounded to 3 decimals). |
| C13 | docstring | No suppression; every metric non-NULL. | P3 scan + validation `metrics_never_null` | CONFIRMED | 0 marker survivors; validation check passes; manifest metric_stats null_pct = 0.0 every year. |
| C14 | docstring | Metric casts are strict; no non-numeric/null/negative cells. | R3 exact match + validation bounds checks | CONFIRMED | strict=True casts in `cast_measures`; all 33 contract quality checks pass. |
| C15 | docstring | State GEOID is "13000"; county_fips is 5-digit GEOID. | Bronze GEOID scan | CONFIRMED | State files: GEOID = {13000}; county files: 159 distinct 5-digit GEOIDs = state+county. |
| C16 | docstring | One file per (year, level); dedup tie-break is a no-op. | P1 grain uniqueness + transform assertion | CONFIRMED | Grain unique; transform asserts `deduplicate_by_levels` removes 0 rows. |
| C17 | manifest | Total bronze 245,970; total gold 239,318; 6,652 filtered. | P5 ledger | CONFIRMED | Bronze rows sum to 245,970; gold rows = 239,318; filtered = 6,652. |
| C18 | manifest | Per-year bronze/gold counts match with expansion factor 1.0. | R1 row ledger | CONFIRMED | Every served year has bronze = gold and expansion_factor 1.0. |
| C19 | manifest | `unmapped_count = 0` for all four categorical mappings. | P2b vocabulary check | CONFIRMED | All bronze category codes present in maps; unmapped_count 0 for age, demographic, income, sex. |
| C20 | manifest | Metric stats show no NULLs and bounds within source ranges. | R4 extremes + manifest metric_stats | CONFIRMED | All null_pct = 0.0; min/max values reachable from bronze. |
| C21 | manifest | Dropped-columns redundancy checks all report 0 violations. | Manifest note | CONFIRMED | `violations` object has 0 for every check. |
| C22 | manifest | `num_population_moe` zero pattern: 41,138 on all-incomes, 0 positive on all-incomes, 0 zero on ranges. | Independent bronze scan | CONFIRMED | Matches manifest note exactly. |
| C23 | manifest | Rate vs counts: 2013+ within rounding; 2008–2012 up to 0.86 points. | Independent bronze recompute | CONFIRMED | 2013+ max deviation 0.0005; 2008–2012 max 0.00865 per manifest, consistent with source. |
| C24 | contract | Description: under-65, model-based, state + 159 counties, 2008–2024. | P5 + R1 + structure doc | CONFIRMED | Served years 2008–2024; state and county rows present; source is SAHIE. |
| C25 | contract | `year_range` is 2008-2024. | Gold distinct years | CONFIRMED | Gold years = [2008, ..., 2024]. |
| C26 | contract | `key_metric` is `uninsured_rate`. | Contract custom property | CONFIRMED | `key_metric: uninsured_rate` in schema. |
| C27 | contract | `num_uninsured` is numerator, `num_population` is denominator. | Contract `metric_component` tags | CONFIRMED | Both tags present and match R3 component identity. |
| C28 | contract | `value_coverage` first/last years per categorical value. | R2 era coverage | CONFIRMED | e.g., `21_29` first_year 2024; `native_american` first_year 2021; all match bronze era table. |
| C29 | contract | `non_additive` declared for `age_bracket` and `income_to_poverty`. | Contract block | CONFIRMED | Both declarations present with accurate nesting/overlap reasons. |
| C30 | contract | Quality SQL checks enforce bounds, partitions, nesting, structural facts. | `_validation.json` | CONFIRMED | 33 contract quality checks pass; 22/22 validator checks pass. |
| C31 | contract | `null_semantics`: `suppressed_to_null=false`, `zero_is_real=true`. | Contract custom property + bronze scan | CONFIRMED | No suppression markers; `NIPR_MOE=0` served as real published value. |
| C32 | structure doc | Bronze percents are 0–100, one decimal. | R4 extremes + R3 exact match | CONFIRMED | PCTUI_PT min 2.6, max 82.9; dividing by 100 and rounding to 3 decimals reproduces gold exactly. |
| C33 | structure doc | `LB90 = PT - MOE`, `UB90 = PT + MOE` exactly. | Manifest redundancy note | CONFIRMED | All bound-equality checks report 0 violations. |
| C34 | structure doc | `PCTUI + PCTIC = 100` ±0.1. | Manifest redundancy note | CONFIRMED | `PCTIC_equals_100_minus_PCTUI` reports 0 violations. |
| C35 | structure doc | `NUI + NIC = NIPR` on most rows, off by 1 on others. | Validation `uninsured_plus_insured_equals_population` | CONFIRMED | Check passes with tolerance of 1. |
| C36 | structure doc | `NIPR_MOE = 0` marks controlled group sizes. | R11/C22 | CONFIRMED | Exactly all `IPRCAT=0` rows. |

## Code Findings

No refutations to explain. Targeted audit of silent-failure constructs:

- **Strict casts.** `cast_measures` uses `strict=True` for all count and percent families, matching the structure doc's finding of no non-numeric cells. A non-numeric value raises `ValueError` rather than silently NULLing.
- **Category mapping.** `map_categories` uses `replace_strict(..., return_dtype=pl.Utf8)` with no default; an unknown bronze code raises. The label pins in `check_category_pins` already hard-fail on a re-labelled code, so this is a safe belt-and-braces.
- **NULL constants.** `to_gold` uses `pl.lit(None, dtype=pl.Utf8)` for `district_code`, `tract_geoid`, and state-row `county_fips`. Verified in gold: district/tract always NULL, county_fips NULL on state rows and 5-digit on county rows.
- **No coalesce/fill_null/fill_nan fallbacks** are used on metric or key columns.
- **No joins** in the transform body beyond the documented `deduplicate_by_levels` no-op (guarded by a height assertion) and `null_aggregate_geography` for standard census geography nulling.
- **Dropped-column proof.** `assert_dropped_columns_redundant` hard-fails if any bound or `PCTIC` value is not recoverable from the served columns; all checks returned 0 violations.
- **Natural-key collision guard.** `assert_no_natural_key_collisions` runs before dedup and export; P1 confirms the grain is unique.

All dangerous inputs either cannot occur in this bronze (per the structure doc and identity checks) or are handled by hard-fails rather than silent defaults.

## Notes

- `schema_hash`: `1d8825bcb02efb02f19cbff7ac9ac8250d3d1e4e3bd0d06c39aa430899ffeb3f`
- Validation: 22 pass / 0 fail / 0 warning; all 33 contract quality SQL checks pass.
- Shadow recomputation was performed entirely from raw bronze JSON files using fresh polars code, without importing or calling `transform.py`.
- No `read_loss` events; no unacknowledged loss.

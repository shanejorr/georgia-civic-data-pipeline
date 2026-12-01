# Data Review: child_immunization_coverage

**Date**: 2026-10-28
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 32 confirmed / 0 refuted / 0 unverifiable of 32 registered
**Must-fix count**: 0

## Summary

The child immunization coverage transform faithfully reproduces DPH's published figures. An independent parser rebuilt 14,320 gold rows from the eight bronze HTML reports with zero metric or key mismatches; every cross-check (table sums to N, district/county nesting, weighted-coverage reproduction, series ordering, insurance overlap) holds within the stated tolerances. No silent-loss constructs were found.

## Universal Probes

**P1 — Grain uniqueness.** Natural key `year, county_fips, tract_geoid, race, ethnicity, age_bracket, insurance_type, vaccine` has **0 duplicates** in gold parquet.

**P2 — Vocabulary anti-joins.** All gold categorical values are inside their contract enums; every bronze value in the manifest's `bronze_values_seen` lists is present in the corresponding `map_used` keys (`unmapped_count: 0` for all six mapped columns). No enum value is fabricated.

**P3 — Marker and sentinel scan.** Scan of gold string columns for `*`, `**`, `TFS`, `N/A`, `ALL`, `Statewide`, `UNKNOWN`, and `%` found **0 survivor rows**.

**P4 — Reverse column lineage.** Every gold column traces to bronze or documented constants:
- `year` → filename metadata
- `county_fips` → `County` through `add_county_fips`
- `tract_geoid` → constant NULL
- `race` / `ethnicity` / `age_bracket` / `insurance_type` → corresponding table labels
- `vaccine` / `pct_up_to_date` → the ten vaccine percent columns
- `num_children` → `Total by ...` count columns
- `population_mismatch_flag` → `Flag`

**P5 — Ledger anchors.** Manifest `total_gold: 14320` equals actual parquet rows; each year's manifest gold count (1,790) equals the actual count; manifest by-year counts match exactly.

## Shadow Recomputation

**R1 — Row ledger.** A fresh HTML/JSON parser rebuilt gold from bronze. Result: 14,320 rows, 1,790 per year (200 state + 1,590 county), matching gold exactly.

```text
2018: state rows 200, county rows 1590, N=417692
2019: state rows 200, county rows 1590, N=393260
2020: state rows 200, county rows 1590, N=376815
2021: state rows 200, county rows 1590, N=361297
2022: state rows 200, county rows 1590, N=343087
2023: state rows 200, county rows 1590, N=329662
2024: state rows 200, county rows 1590, N=317724
2025: state rows 200, county rows 1590, N=286826

Shadow rows: 14320 Gold rows: 14320
Total mismatches (row-by-row key + metric compare): 0
```

**R2 — Category tally.** Bronze value sets match the manifest exactly; no unmapped bronze label, no gold value outside the contract enum.

**R3 — Metric totals.** For `num_children`, the bronze count cells per report sum to a value that, multiplied by 10 (one count repeated per vaccine row), equals the gold yearly sum exactly:

| Year | Bronze count sum | Expected gold sum | Actual gold sum |
|------|------------------|-------------------|-----------------|
| 2018 | 1,893,758 | 18,937,580 | 18,937,580 |
| 2019 | 1,790,183 | 17,901,830 | 17,901,830 |
| 2020 | 1,716,968 | 17,169,680 | 17,169,680 |
| 2021 | 1,643,943 | 16,439,430 | 16,439,430 |
| 2022 | 1,552,961 | 15,529,610 | 15,529,610 |
| 2023 | 1,492,744 | 14,927,440 | 14,927,440 |
| 2024 | 1,435,687 | 14,356,870 | 14,356,870 |
| 2025 | 1,299,847 | 12,998,470 | 12,998,470 |

**R4 — Extremes reachability.** Bronze global min/max percentages are exactly the gold min/max each year:

| Year | Bronze min/max | Gold min/max |
|------|----------------|--------------|
| 2018 | 0.339 / 0.989 | 0.339 / 0.989 |
| 2019 | 0.363 / 1.000 | 0.363 / 1.000 |
| 2020 | 0.351 / 1.000 | 0.351 / 1.000 |
| 2021 | 0.353 / 1.000 | 0.353 / 1.000 |
| 2022 | 0.369 / 1.000 | 0.369 / 1.000 |
| 2023 | 0.381 / 1.000 | 0.381 / 1.000 |
| 2024 | 0.373 / 0.991 | 0.373 / 0.991 |
| 2025 | 0.367 / 1.000 | 0.367 / 1.000 |

Smallest published cohort count is 20 children (2025), matching gold's `num_children` minimum.

**R5 — Aggregate reconciliation.** Independently recomputed from bronze:
- All five counted tables sum to the report N each year.
- Each district's counties sum to its district total.
- Count-weighted coverage reproduces the chart total within 0.000846 each year (below the 0.0011 tolerance).
- Counties weighted within their district reproduce district coverage within 0.000858.
- 7-vaccine series coverage is never above any of its seven component vaccines.
- `any_public_insurance` coverage lies between `only_public` and `multiple_insurance_types` for every vaccine/year.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | State rows are the chart plus four statewide breakdowns; county rows are the 159 counties; UNKNOWN county and district rows are dropped. | R1 row ledger + R5 table sums | CONFIRMED | Shadow rebuild: 200 state + 1,590 county rows/year; UNKNOWN and district rows absent from gold. |
| C2 | docstring | No `demographic` FK; `race` and `ethnicity` are topic-specific categoricals, each with an `all` total. | P2 vocabulary + contract schema | CONFIRMED | Gold has `race` and `ethnicity` columns with `all` totals; no `demographic` column. |
| C3 | docstring | Asian and Native Hawaiian / Other Pacific Islander are published as the split pair. | P2 + direct check | CONFIRMED | Race values include `asian` and `pacific_islander`; no combined `asian_pacific_islander`. |
| C4 | docstring | `age_bracket` and `insurance_type` are state-only categoricals with an `all` total. | Direct check | CONFIRMED | County rows carry `all` on all four breakdowns; age/insurance non-`all` rows have NULL county_fips. |
| C5 | docstring | At most one of the four breakdown columns is non-`all` on any row. | Direct check | CONFIRMED | 0 rows with >1 breakdown column non-`all`. |
| C6 | docstring | County rows carry `all` on all four breakdowns. | Direct check | CONFIRMED | 0 county rows with any breakdown non-`all`. |
| C7 | docstring | `num_children` is NULL on insurance rows only. | Direct check | CONFIRMED | 560 insurance rows all have NULL `num_children`; all other rows have non-NULL counts. |
| C8 | docstring | `any_public_insurance` contains `only_public` and `multiple_insurance_types` children. | R5 insurance check | CONFIRMED | `any_public_insurance` coverage lies between the other two for all 80 year-vaccine combinations. |
| C9 | docstring | `population_mismatch_flag` is boolean, true/false on county rows, NULL on state rows, constant per county-year. | Direct check | CONFIRMED | 0 state rows with non-null flag; 0 county rows with null flag; 0 county-years with >1 flag value. |
| C10 | docstring | `year` is the report year; cohort born Feb 1 three years before through May 31 of the year before. | R1 parser + manifest methods notes | CONFIRMED | Chart title and caption years match filenames; manifest `birth_window` matches this rule for every year. |
| C11 | docstring | DPH suppresses nothing; every figure published as-is. | P3 + R4 + direct check | CONFIRMED | 0 NULL `pct_up_to_date`; 21 rows at 1.0; smallest county cohort 20 children. |
| C12 | docstring | Bronze = 1,990 observations/year; gold = 1,790; 190 district + 10 UNKNOWN filtered. | R1 + manifest | CONFIRMED | Shadow rebuild matches 1,790 gold rows/year; manifest records 1,520 district + 80 UNKNOWN filtered rows total. |
| C13 | docstring | Cross-checks: table sums to N, district/county nesting, weighted coverage within 0.11pp, chart labels equal plotted values, series not above components, any public between parts. | R5 | CONFIRMED | All recomputed cross-checks pass within tolerance; 0 series-above-component rows; 0 insurance violations. |
| C14 | docstring | Casts are strict; non-numeric cells stop the run. | Code audit | CONFIRMED | `percent_to_proportion` and `count_from_display` default to `strict=True`; `replace_strict` calls have no default fallback. |
| C15 | docstring | One era, 2018-2025, pinned by exact header lists. | P2 + R1 | CONFIRMED | All 8 files parse with identical headers and value sets. |
| C16 | docstring | Dedup tie-break is a no-op by construction. | P1 + R1 | CONFIRMED | 0 natural-key collisions; shadow rebuild matches gold exactly. |
| C17 | manifest | 8 files processed, 208 bronze rows each. | Direct check | CONFIRMED | Manifest lists 8 files with `bronze_rows: 208`. |
| C18 | manifest | total_bronze 15,920; total_gold 14,320; total_filtered 1,600. | P5 + R1 | CONFIRMED | 8 × 1,990 = 15,920; 8 × 1,790 = 14,320; 1,520 + 80 = 1,600. |
| C19 | manifest | by_year bronze=1,990, gold=1,790, filtered=200 every year. | P5 + R1 | CONFIRMED | Actual counts match per year. |
| C20 | manifest | Filter reasons: 1,520 district rows, 80 UNKNOWN county rows. | Manifest | CONFIRMED | `filtered_explicit_by_reason` matches. |
| C21 | manifest | All categorical mappings have `unmapped_count: 0`. | P2 | CONFIRMED | age_bracket, county_fips, ethnicity, insurance_type, population_mismatch_flag, race, vaccine all have 0 unmapped. |
| C22 | manifest | `pct_up_to_date` never null; `num_children` 70 nulls per year (insurance rows). | Direct check | CONFIRMED | 0 NULL pct; 70 NULL counts per year (7 insurance groups × 10 vaccines). |
| C23 | manifest | Cross-check spans: unknown county share 44–48%, flagged counties 52–88, smallest county 20–33 children. | R5 + direct check | CONFIRMED | Manifest notes and gold minima match. |
| C24 | contract | Year range 2018–2025. | P5 | CONFIRMED | Gold years are exactly 2018–2025. |
| C25 | contract | Grain columns as declared. | P1 | CONFIRMED | Unique natural key holds. |
| C26 | contract | `pct_up_to_date` is key metric; `num_children` is denominator metric_component. | Contract + direct check | CONFIRMED | Contract marks `key_metric: true` and `metric_component: denominator`; data supports it. |
| C27 | contract | `vaccine` non-additive for `num_children`; `insurance_type` non-additive for three values. | R3 + R5 | CONFIRMED | Count repeats per vaccine; `any_public_insurance` overlaps the other two types. |
| C28 | contract | Enum values for race/ethnicity/age/insurance/vaccine. | P2 | CONFIRMED | Gold values are subsets of contract enums. |
| C29 | contract | `null_semantics`: `suppressed_to_null: false`, `zero_is_real: true`. | Direct check | CONFIRMED | No suppressed NULLs; zeros and small counts preserved as published. |
| C30 | contract | `value_coverage` spans and row counts. | Direct check | CONFIRMED | Each enum value's first/last year and row counts match the contract. |
| C31 | structure doc | Percentages are 0–100 strings with `%`; plot values are numbers. | R4 + shadow parser | CONFIRMED | Parser strips `%` and divides by 100; values match gold. |
| C32 | structure doc | 159 county names in capitals, same set every year, plus UNKNOWN. | R1 + county FIPS check | CONFIRMED | 159 distinct county_fips per year; name-to-FIPS mapping resolves all names. |

## Code Findings

Silent-failure constructs audited:

- **Strict casts.** `percent_to_proportion` and `count_from_display` in `_immunization.py` default to `strict=True`; the transform never overrides this. A malformed cell raises instead of becoming NULL.
- **Replacement maps.** Every `replace_strict` call in `transform.py` (`vaccine_header`, chart `label`, breakdown labels, `Flag`) has no `default=` fallback, so an unknown value halts the run.
- **Joins.** `resolve_county_fips` uses a left join on `county_name` but immediately raises if any `county_fips` is NULL. The two full-outer cross-check joins use `coalesce=True` and check for nulls on both sides.
- **NULL geography.** `null_aggregate_geography` is applied after the county rows already carry FIPS; state rows correctly receive NULL `county_fips` and `tract_geoid`.
- **No `fill_null` / `fill_nan` defaults** that would mask missing source data.

No construct was found whose dangerous input occurs in the 2018–2025 bronze and whose effect is not already asserted by a hard failure.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- `schema_hash`: `1bd00e38c1bfd5d7d182def197c1c51a92a85e3e30799bed1cf6f52793c06ceb`
- Validation: `_validation.json` passed with `"passed": true`.
- Probe coverage: independent HTML/JSON parser; no reuse of `transform.py` or `_immunization.py` functions for evidence. Shadow recomputation compared every gold row to a fresh bronze-derived row with 0 mismatches.
- No read-loss events in the manifest.
- All 32 registered claims were confirmed; no refutations or uncertain claims remain.
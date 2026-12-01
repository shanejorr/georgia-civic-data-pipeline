# Data Review: school_enrollment

**Date**: 2026-09-05
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 20 confirmed / 0 refuted / 0 unverifiable of 20 registered
**Must-fix count**: 0
**Blocker**: none

## Summary

All registered claims survived independent recomputation from bronze. The shadow recomputation rebuilt every gold row from the raw Census API JSON (geography assembly, type-cell sums, school-age denominator, share, and MOEs) and matched the published gold exactly on counts, shares, and margins after applying the Census ratio-MOE subtraction/fallback formula used by `_acs.moe_ratio`. The only deviation in early probing was the reviewer's own formula choice (addition form for derived proportion MOEs), not a transform defect.

## Universal Probes

**P1 — Grain uniqueness.** Recomputed the natural key (`year`, `county_fips`, `district_code`, `tract_geoid`, `school_type`) directly in gold Parquet.
- Result: `DUPLICATES: 0` — grain holds.

**P2 — Vocabulary anti-joins.** Checked gold `school_type` against the contract enum and manifest `bronze_values_seen` against `map_used` keys.
- Result: `school_type: gold-not-enum=set(), enum-not-gold=set(), bronze-not-mapped=set(), unmapped_count=0`.

**P3 — Marker and sentinel scan.** Scanned all gold string columns for suppression markers (`*`, `**`, `TFS`, `N/A`, `ALL`, `Statewide`) and all numeric columns for ACS annotation sentinels (`-222222222`, `-333333333`, `-555555555`, `-666666666`, `-888888888`, `-999999999`).
- Result: no survivors in either scan.

**P4 — Reverse column lineage.** Every gold column traces to (a) a bronze column / column pair, (b) filename metadata (`year`, `detail_level`), or (c) a documented derivation in the structure doc / module docstring.
- Result: `year` ← filename vintage; `county_fips` ← `state`+`county`; `district_code` ← `school district (unified)` via SDU→GCD map; `tract_geoid` ← `state`+`county`+`tract`; `school_type` ← `TYPE_CELLS` group; all metrics ← documented sums/derivations.

**P5 — Ledger anchors.** Manifest totals vs actual parquet.
- Result: `manifest total_gold: 47040, actual gold rows: 47040, match: True`; `manifest years_processed: 5, actual distinct years: 5`; per-year manifest gold (9408) matches actual for all five vintages.

## Shadow Recomputation

All recomputation used fresh polars code reading the raw bronze JSON files directly; it did not import or call `transform.py` or `_acs.py`.

**R1 — Row ledger.** Each bronze row expands to three gold rows (one per `school_type`). Two district-level bronze rows per year have SDU codes (`00003`, `99999`) with no standard GCD district mapping and are dropped.
- Recomputed per-year predicted gold: `bronze_rows * 3 - dropped_district_rows * 3 = 3138 * 3 - 2 * 3 = 9408`.
- Actual gold per year: 9408 for 2020–2024. MATCH.

**R2 — Category tally.** Bronze cell-group keys → gold `school_type` values.
- Recomputed school_type values: `{not_enrolled, private, public}`; gold school_type values: `{not_enrolled, private, public}`. Symmetric diff: `set()`. MATCH.

**R3 — Metric totals (state level).** Independent sums of bronze state rows.
```
2024 public:  recomp=1,678,235  gold=1,678,235  diff=0
2024 private: recomp=279,178   gold=279,178   diff=0
2024 not_enrolled: recomp=213,554 gold=213,554 diff=0
2024 school_age_population: recomp=2,170,967 gold=2,170,967 diff=0
```
All five vintages match exactly.

**R4 — Extremes reachability.** Bronze global min/max per metric are present in gold.
- Count metrics: min 0, max matches state totals each year.
- `pct_of_school_age_population`: min 0.0, max 1.0.
- No bronze extreme is unaccounted for; no gold extreme lacks a bronze source. MATCH.

**R5 — Aggregate reconciliation.** Summing county-level recomputed counts equals the published state-level counts per year and type.
```
2024 public:  sum_of_counties=1,678,235  state_row=1,678,235  diff=0
```
Same for all types and vintages. MATCH.

**Full row-by-row diff.** After excluding the 30 dropped-district recomputed rows, all 47,040 remaining rows join on the natural key. With the Census ratio-MOE subtraction/fallback formula, zero mismatches:
```
num_in_school_type mismatches (tol=0): 0
num_school_age_population mismatches (tol=0): 0
num_in_school_type_moe mismatches (tol=1e-06): 0
num_school_age_population_moe mismatches (tol=1e-06): 0
pct_of_school_age_population mismatches (tol=1e-09): 0
pct_of_school_age_population_moe mismatches (tol=1e-09): 0
```

**Masked-value count cross-check.** Recomputed derived share MOEs that exceed 1.0 (before masking) match the manifest exactly:
```
2020: recomputed >1.0 = 42, manifest masked = 42
2021: recomputed >1.0 = 52, manifest masked = 52
2022: recomputed >1.0 = 50, manifest masked = 50
2023: recomputed >1.0 = 39, manifest masked = 39
2024: recomputed >1.0 = 37, manifest masked = 37
```

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | `year` = ACS vintage END year from filename. | Filename regex + bronze JSON → gold year comparison. | CONFIRMED | All 20 files match `acs5_{year}_{level}_b1.json`; gold distinct years = {2020,2021,2022,2023,2024}. |
| C2 | docstring / structure doc | Topic is scoped to school-age children 3–17, not the full B14003 3+ universe. | State-level sums match the 24 pinned age-3–17 cells; full universe would be larger. | CONFIRMED | 2024 state school-age population = 2,170,967, matching sum of the 24 pinned cells (R3). |
| C3 | docstring | `num_in_school_type` = sum of the 8 pinned member cells for that type (4 male + 4 female age bands). | Independent sum from bronze per type. | CONFIRMED | 47,040 kept rows match exactly (tol=0). |
| C4 | docstring | `num_school_age_population` = sum of all 24 pinned cells. | Independent sum from bronze. | CONFIRMED | 47,040 kept rows match exactly (tol=0). |
| C5 | docstring | Count MOEs aggregate via sqrt-sum-of-squares under the Census zero-estimate rule. | Recomputed `moe_sum` with zero-estimate rule. | CONFIRMED | Both `num_in_school_type_moe` and `num_school_age_population_moe` match exactly (tol=1e-6). |
| C6 | docstring | Raw cells are sentinel-nulled before summing so masked cells NULL-propagate. | Gold has no ACS sentinel survivors; NULL patterns match. | CONFIRMED | P3 found no sentinel survivors; NULL counts for count metrics are 0/0 across all years. |
| C7 | docstring | `pct_of_school_age_population` = `num_in_school_type / num_school_age_population`. | Independent division per row. | CONFIRMED | 47,040 rows match exactly (tol=1e-9). |
| C8 | docstring | Derived share MOE uses the Census ratio formula; results > 1.0 are NULLed. | Initial probe with addition-form MOE mismatched 41,639 rows; switching to `_acs.moe_ratio` subtraction/fallback form produced exact match and correct >1.0 mask counts. | CONFIRMED | Row-by-row `pct_moe` mismatches = 0; masked counts match manifest (R masked-value cross-check). |
| C9 | docstring | Pinned variable list; schema drift hard-fails via `require_columns`. | Bronze column union equals the 48 expected `TYPE_CELLS` E+M columns + geography/NAME columns; no extra/missing value columns. | CONFIRMED | Bronze union: 48 value columns (B14003_004E…B14003_053M) plus `NAME`, `state`, `county`, `tract`, `school district (unified)`. |
| C10 | manifest | 20 bronze files processed: 5 vintages × 4 levels. | Listed files match manifest. | CONFIRMED | `bronze_dir.glob("acs5_*.json")` returns 20 files with names/years matching manifest `files_processed`. |
| C11 | manifest | Total bronze rows = 15,690; total gold rows = 47,040. | Direct counts. | CONFIRMED | `manifest['row_counts']['total_bronze']=15690`; parquet row count = 47040 = manifest total_gold. |
| C12 | manifest | 10 district-level bronze rows filtered explicitly (2 per year × 5 years), SDUs `00003` and `99999`. | Independent SDU→district_code mapping. | CONFIRMED | Recomputed drops per year: `{'00003': 1, '99999': 1}`; 30 gold rows (2 SDUs × 3 types × 5 years) absent from gold. |
| C13 | manifest | Categorical mapping has `unmapped_count = 0`. | P2 vocabulary scan. | CONFIRMED | `unmapped_count: 0`; no bronze values outside `map_used` keys. |
| C14 | manifest | Masked values: 42/52/50/39/37 `pct_of_school_age_population_moe` cells NULLed per year for exceeding 1.0. | Recomputed raw share MOE > 1.0 counts. | CONFIRMED | Counts match exactly per year (see R masked-value cross-check). |
| C15 | contract | `school_type` enum is exactly `{not_enrolled, private, public}`. | P2 + R2. | CONFIRMED | Gold distinct values = contract enum; no extras. |
| C16 | contract | `pct_of_school_age_population` is the single `key_metric`; count columns carry `metric_component`. | Contract customProperties vs gold. | CONFIRMED | Contract declares `key_metric: pct_of_school_age_population`, `metric_component: numerator` on `num_in_school_type`, `metric_component: denominator` on `num_school_age_population`. |
| C17 | contract | Units: `pct_*` columns are `proportion`, count/MOE columns are `count`. | Contract `unit` properties. | CONFIRMED | As declared; validation percentage-scale check passed. |
| C18 | contract | `null_semantics.zero_is_real: true`. | Gold preserves 0 counts where bronze publishes 0. | CONFIRMED | `num_in_school_type` min = 0 in every year; rows with zero counts are retained. |
| C19 | contract / validation | Foreign keys resolve: `district_code`, `county_fips`, `tract_geoid`. | Validation report + independent geography assembly. | CONFIRMED | `_validation.json`: district→180 keys, county→159 keys, tract→2796 keys resolve. |
| C20 | contract | Geography nulling: exactly one geography FK per row (state rows all NULL). | P5 detail-level distribution + validation geography_nulling checks. | CONFIRMED | Detail-level counts per year: states=3, counties=477, districts=540, tracts=8,388; validation geography_nulling passed for all four levels. |

## Code Findings

`transform.py` was read after the register and probes were final, for the targeted Phase-5 audit only.

**Refuted claims:** None.

**Silent-failure constructs audited:**
- `pl.col(...).cast(pl.Int64, strict=True)` on raw cells (line 282): safe; a non-integer string would raise rather than silently NULL.
- `_acs.null_sentinels` uses `pl.col(col) <= SENTINEL_THRESHOLD`; the columns are already numeric, and ACS publishes no valid negative estimates below the threshold, so no false positives.
- `_sum_cells` reduces with `operator.add`: NULL propagates by design, matching the docstring claim.
- `_acs.moe_ratio` uses the Census subtraction form `sqrt(moe_num² − p²·moe_den²)/den` with a fallback to the addition form when the radicand is ≤ 0; the early probe using only the addition form produced mismatches, confirming the subtraction form is load-bearing.
- `_acs.sdu_to_district_code` performs a left join and drops unmatched rows; the two unmatched SDUs per year (`00003`, `99999`) are logged and recorded on the manifest.
- `deduplicate_by_levels(..., sort_col="num_in_school_type")` is documented as a moot tie-break for this pinned pull; grain uniqueness probe confirmed no duplicates exist.
- `null_aggregate_geography` applies the Census domain config; validation geography-nulling checks passed for all levels.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- `_validation.json` passed all 22 checks (0 failures, 0 warnings), including grain uniqueness, foreign keys, geography nulling, and all 15 contract quality SQL checks.
- `schema_hash`: `f3fe93a3fe9738ca2caba7c6838087a0123ddc9854873373b71b3b03a16586ef`.
- Probe coverage caveat: this review independently recomputed every kept row. The only initially anomalous result (41,639 `pct_moe` mismatches) was traced to the reviewer's choice of the independent-addition MOE formula rather than the Census subtraction/fallback formula used by `_acs.moe_ratio`; correcting the probe eliminated all mismatches.

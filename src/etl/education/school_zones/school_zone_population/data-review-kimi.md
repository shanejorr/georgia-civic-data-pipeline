# Data Review: school_zone_population

**Date**: 2026-10-07
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 20 confirmed / 0 refuted / 0 unverifiable of 20 registered
**Must-fix count**: 0

## Summary

The transform faithfully rolls up ACS 2020-2024 B01001 population into school zones. Independent recomputation from bronze files and the crosswalk matches gold exactly for block-group zones (1,556 zones), matches published district/county figures for whole-area zones (389 zones), and land area matches all 1,945 zones to three decimal places. All contract quality checks pass, vocabulary is clean, and the only extreme value (Atlanta high school zones covering much of the district) traces directly to the crosswalk and is already covered by the documented `school_code` non-additivity.

## Universal Probes

**P1 — Grain uniqueness.** Recomputed natural key (`year`, `district_code`, `school_code`, `zone_level`, `age_bracket`) on gold parquet: `UNIQUE — grain holds` (3,890 rows, 0 duplicates).

**P2 — Vocabulary anti-joins.** Gold categoricals are subsets of contract enums for `zone_level`, `age_bracket`, and `estimate_source`; `age_bracket` mapping keys match bronze values seen; `unmapped_count` is 0. No extra enum values appear in gold.

**P3 — Marker and sentinel scan.** No suppression markers (`*`, `**`, `TFS`, `N/A`, `ALL`, `Statewide`) survive in gold string columns.

**P4 — Reverse column lineage.** All gold columns trace to documented derivations: `B01001_*E/M` → `num_population`/`num_population_moe`, geography parts → crosswalk grain → `district_code`/`school_code`/`zone_level`, block-group dimension + crosswalk → `land_area_sq_mi`, and filename/crosswalk → `year`.

**P5 — Ledger anchors.** Manifest `total_gold` = 3,890 matches actual parquet row count; `by_year.2027.gold` = 3,890; distinct gold years = [2027].

## Shadow Recomputation

**R1 — Row ledger / state totals.** Independent read of the three bronze JSON files and summation of `B01001_001E` and the six 5-17 cells gives identical state totals across all three geographies: `10,940,407` all ages and `1,905,268` ages 5-17. This matches the manifest `state_totals` note.

**R2 — Category tally.** `age_bracket` is the only mapped categorical. Bronze variables `B01001_001`, `B01001_004/005/006/028/029/030` map to `all` and `5_17` respectively; no unmapped values. Gold distinct values equal the contract enums.

**R3 — Metric totals / zone recomputation.** Independently recomputed every zone from the crosswalk + bronze block groups + block-group dimension land:

- Block-group source zones (1,556): population `all` and `5_17` match gold exactly (max diff 0); land area matches exactly (max diff 0.0).
- Whole-area source zones (389): populations differ from the block-group rollup because they are replaced by published district/county figures, as designed. The independent block-group rollup vs. published figure produces the same relative errors the manifest reports (e.g., zone `752/0104/elementary` rollup 2,296 vs. published 1,997, relative error 0.1495).
- County source zone `626/0206/high` matches published Chattahoochee County figures: `all` = 8,887 (NULL controlled margin), `5_17` = 727 (moe 154 vs. published 154.46).

**R4 — Extremes reachability.**

- Gold `num_population` max = 134,906 (Atlanta `761/4560/high`, block-groups source) traces to the crosswalk (128 block groups, 2020 weighted population 540,556).
- Gold `num_population` min = 176 (Webster `752/0104/elementary/middle/high`, whole-district source) matches the published district 5-17 figure.
- Gold `land_area_sq_mi` max = 899.24 (a block-group zone), min = 0.455; both trace to the crosswalk + dimension land shares.

**R5 — Aggregate reconciliation.** Whole-district zones (388) carry identical published district figures per district and bracket, verified by joining gold to the bronze district file: 0 population mismatches; the 3 apparent moe mismatches are rounding only (e.g., Webster 5-17 moe 116 vs. published 116.79). The county zone likewise matches.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Key metric is `num_population`. | Contract inspection | CONFIRMED | Contract `key_metric` = `num_population`. |
| C2 | docstring | Two rows per zone, one per `age_bracket` (`all`, `5_17`). | Grain + pivot | CONFIRMED | 1,945 zones × 2 brackets = 3,890 rows; pivot shows exactly one `all` and one `5_17` per zone. |
| C3 | docstring | Withholding when moe > estimate; land area never withheld. | Filter scan | CONFIRMED | 0 rows with `num_population_moe > num_population`; 295 NULL moe rows all retain land area and estimate_source. |
| C4 | docstring | Whole-district zones serve published district figures. | Bronze anti-join | CONFIRMED | 388 zones with `estimate_source = school_district`; 0 population mismatches vs. bronze district file. |
| C5 | docstring | Whole-county zones serve published county figures. | Bronze lookup | CONFIRMED | 1 zone (`626/0206/high`) matches Chattahoochee County (13053) figures. |
| C6 | docstring | Block-group zones are weighted sums from the crosswalk. | Independent rollup | CONFIRMED | 1,556 block-groups zones match exactly (diff 0). |
| C7 | docstring | Land area is built the same way for every zone. | Independent land rollup | CONFIRMED | All 1,945 zones land area matches to 0.001 sq mi. |
| C8 | manifest | State totals identical across bronze files: 10,940,407 all, 1,905,268 5-17. | Raw JSON sums | CONFIRMED | `block_groups total=10940407.0, 5_17=1905268.0`; `districts` and `counties` identical. |
| C9 | manifest | 129 district and 157 county controlled all-margins (`B01001_001M` = -555555555). | Sentinel count | CONFIRMED | District file: 129 controlled; county file: 157 controlled; block groups: 0. |
| C10 | manifest | 180 standard districts mapped; `00003` and `99999` excluded. | Dimension join | CONFIRMED | `acs_districts` note matches; no standard districts missing. |
| C11 | manifest | 389 whole-area zones: 388 school_district + 1 county. | Source tally | CONFIRMED | Gold `estimate_source` counts: `school_district` 776 rows (388 zones × 2), `county` 2 rows (1 zone × 2), `block_groups` 3,112 rows (1,556 × 2). |
| C12 | manifest | No uncertain estimates withheld. | Filter scan | CONFIRMED | `withheld_uncertain` counts all 0; no `num_population` is NULL. |
| C13 | contract | `population_per_sq_mi` = `num_population / land_area_sq_mi` to 0.1. | Recalculation | CONFIRMED | Recomputed density rounded to 1 decimal matches gold for all 3,890 rows. |
| C14 | contract | `5_17` population never exceeds `all`. | Pivot check | CONFIRMED | 0 violations across 1,945 zones. |
| C15 | contract | `land_area_sq_mi` > 0 everywhere. | Min scan | CONFIRMED | Min land area = 0.455; 0 NULL or non-positive rows. |
| C16 | contract | One `all` and one `5_17` row per zone. | Pivot check | CONFIRMED | 0 zones violate the one-each rule. |
| C17 | contract | `zone_level`, `age_bracket`, `estimate_source` match enums. | Anti-join | CONFIRMED | Gold values ⊆ contract enums for all three. |
| C18 | contract | Available year is 2027. | Year scan | CONFIRMED | Distinct gold years = [2027]. |
| C19 | contract | `year` is the school year (2027 = 2026-27), not ACS vintage. | Crosswalk check | CONFIRMED | Crosswalk `year` = 2027; ACS vintage is 2020-2024 per manifest. |
| C20 | contract | NULL `num_population_moe` occurs only on `all` rows of whole-area zones with controlled totals. | NULL pattern check | CONFIRMED | 295 NULL-moe rows: all `age_bracket = all`, all `estimate_source ∈ {school_district, county}`; no `5_17` and no `block_groups` rows. |

## Code Findings

No refuted claims. Silent-failure constructs inspected:

- `fill_null(0.0)` on `pct_of_block_group_area` (water-only block groups): verified safe — the `weight_basis` hard-fail confirms no ACS people live in those block groups, and 0 land contribution is correct.
- `fill_null("block_groups")` on `estimate_source` after left join: defensive; `classify_zones` produces a source for every zone in the crosswalk, so no row is actually filled.
- `replace_strict` maps (`age_bracket` cells, grade-to-level, grade-to-index): fixed, exhaustive maps with no unexpected bronze inputs.
- Inner/left/anti joins all guard missing rows with explicit `ZonePopulationError` or subsequent validation.

## Required Fixes

None.

## NEEDS_JUDGMENT

None. (The Atlanta high school zones are an extreme instance of the contract's documented `school_code` non-additivity, not an unverified claim about this transform.)

## Notes

- `_validation.json`: 20 pass / 0 fail / 0 warning; validation timestamp matches manifest `generated_at`.
- `schema_hash`: `a813c4d8d2df95baf656a317cd54f57182e6061e95be1e0af0abe5bd2f21f8b7`.
- The manifest reports 7 rows where 5-17 moe exceeds half the estimate; the contract limitations prose matches this count.
- Land area vs. polygon check: median ratio 0.9902, max ratio 1.0578, 157 zones slightly over polygon — within the documented 10% + 0.01 sq mi tolerance and consistent with whole-block assignment.

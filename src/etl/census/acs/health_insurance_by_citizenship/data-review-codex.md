# Data Review: health_insurance_by_citizenship

## Verdict

**Status**: NEEDS FIXES
**Must-fix count**: 1

Summary: all 78,400 gold rows reconcile exactly to the 20 bronze files, but the transform does not author a contract quality check for its derived coverage-count MOE formulas.

## Summary

- Review date: 2026-09-23
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all 20 bronze checksums pass; transform mtime `2026-09-23T22:10:12.246720+00:00` precedes manifest generation `2026-09-23T22:12:14.530049+00:00`, and validation timestamp `2026-09-23T22:15:01.102103+00:00` follows it.
- Independent reconciliation: all 78,400 expected grain keys were present, no extra keys existed, and all 12 metrics matched independently recomputed bronze values (integer metrics exactly; floating-point metrics within `1e-12`).

## Files Reviewed

- Transform: `src/etl/census/acs/health_insurance_by_citizenship/transform.py`
- Contract: `contracts/census/health_insurance_by_citizenship.odcs.yaml`
- Bronze files: 20 JSON files — one file for each 2020-2024 vintage and each of `states`, `counties`, `districts`, and `tracts`
- Gold files: 20 Parquet files — four detail-level files in each `year=2020` through `year=2024` partition
- Manifest: `data/gold/census/health_insurance_by_citizenship/_transform_manifest.json`
- Validation report: `data/gold/census/health_insurance_by_citizenship/_validation.json`
- Supporting docs/code: `data/bronze/census/acs/health_insurance_by_citizenship/bronze-data-structure.md`, `src/etl/census/CLAUDE.md`, `src/etl/census/acs/_acs.py`, `src/etl/census/acs/_nativity.py`, `src/etl/census/acs/health_insurance_by_citizenship/download.py`, `docs/contract-creation.md`, `docs/codex-review-contract.md`, and the required ETL workflow/standards skills

## Contract Verification

- Schema/parquet column match: PASS — all 20 Parquet files have the contract's exact 17-column names and order.
- Column roles and grain: PASS — `year`, the three Census geography FKs, `citizenship_status`, and 12 metrics have coherent roles; the natural grain is `year + county_fips + district_code + tract_geoid + citizenship_status`.
- Metric units and derived quality checks: FAIL — units, bounds, key metric, numerator, denominator, rate formula, count hierarchies, null rules, and geography checks are correct, but no quality SQL reconciles the four coverage-count MOEs derived for `all` and `foreign_born` with their leaf-row estimates and margins.
- Categorical enums: PASS — contract, manifest, and gold all contain exactly `all`, `native`, `foreign_born`, `naturalized`, and `noncitizen`.
- Detail levels and layout metadata: PASS — 2020-2024 each contain `states.parquet`, `counties.parquet`, `districts.parquet`, and `tracts.parquet`; default detail is `counties`, partitioning is by year, and the path template matches disk.
- Foreign-key descriptors: PASS — contract descriptors target global counties/tracts and domain districts as required; validator reports all 159 county, 2,796 tract, and 180 district keys resolve.
- Schema hash/version consistency: PASS — version is `1.0.0`; stored and independently recomputed schema hashes both equal `0fc2742c28bfe563f10c55357e67e778b23482dd0f9938d041788b6d67850ca5`.

## Validator Verification

- `_validation.json` fresh + passing: PASS — timestamp `2026-09-23T22:15:01.102103+00:00` is newer than manifest generation `2026-09-23T22:12:14.530049+00:00`; `passed: true` with 26 passes, 0 failures, and 0 warnings.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — schema/order/types, unique grain, all 31 current quality checks, all FKs, canonical vocabulary, and geography nulling passed.
- Validator warnings explained: N/A — the report contains no warnings, including no null-rate-spike or tidy-format warning.
- §15b quality-check coverage (cross-column invariants authored): FAIL — current values are correct, but the contract does not enforce the `moe_sum(..., estimates=...)` derivation for `num_uninsured_moe`, `num_insured_moe`, `num_private_coverage_moe`, and `num_public_coverage_moe` on derived `all` and `foreign_born` rows.

## Manifest Verification

- Files processed coverage: PASS — manifest lists exactly the current 20 JSON files; every file's header, row count, vintage, and level match the actual bronze file and the checksum profile.
- Categorical and recode coverage: PASS — the five implicit wide-table cell groups map semantically to the five citizenship statuses; `bronze_values_seen`, `map_used`, gold distinct values, and contract enum agree; `unmapped_count` is 0.
- Row-count reconciliation: PASS — each vintage has 3,138 bronze rows; two unmatched SDUs are explicitly filtered, leaving 3,136 source geographies; five citizenship rows per geography yield 15,680 gold rows/year and 78,400 total, exactly matching manifest and Parquet.
- Metric stats sanity: PASS — all counts and count MOEs are nonnegative and present; `uninsured_rate` spans `[0, 1]`; its 4,008 NULLs exactly correspond to zero universes; `uninsured_rate_moe` stays within `[0, 1]`, with 4,007 additional NULLs exactly matching the manifest's recorded `>1` masks.

## Row and Join Accounting

- Bronze file/year disposition: PASS — all 15,690 source geography rows are accounted for: 15,680 are served after the documented ten SDU exclusions, then expanded to 78,400 citizenship rows.
- Filter accounting: PASS — exactly two district rows per year are removed: Census SDUs `00003` (Fort Stewart) and `99999` (Remainder of Georgia). Manifest records 10 removals under one explicit reason; no other rows are filtered.
- Join accounting: PASS — the standard-district lookup contains 180 rows and is one-to-one on both `district_census_id` and `district_code`; each district bronze file has 182 unique SDUs, exactly 180 match, the same two are unmatched each year, and the left join neither drops matched rows nor multiplies rows.
- Deduplication accounting: PASS — every source file has unique geography keys, the pre-dedup combined frame has no natural-key collisions, final gold has zero duplicate grain groups, and dedup removes no rows.
- Aggregation/unpivot accounting: PASS — after the two district exclusions, each source geography expands deterministically to five citizenship rows. `native`, `naturalized`, and `noncitizen` use published coverage cells; `all` and `foreign_born` use within-source-row leaf sums. No multiple bronze geography rows collapse into one gold row.

## Reconciliation Checks

- Artifact freshness: PASS — checksum gate, file inventory, transform/manifest ordering, manifest/gold totals, and validation ordering all agree.
- Contract freshness: PASS — current Parquet schema/order and emitted contract agree; no `_metadata.json` dependency exists.
- Year coverage: PASS — exactly vintages 2020, 2021, 2022, 2023, and 2024 appear in bronze, manifest, contract, and gold.
- Row preservation: PASS — independent full reconciliation found 78,400 expected keys, 78,400 actual keys, 0 missing, 0 extra, and 0 metric mismatches.
- Column coverage: PASS — every profiled `fact_key`, `fact_categorical`, and `fact_metric` has lineage to gold; `NAME` and raw geography components are correctly excluded after FK construction; every gold value traces to source cells, filename vintage, a one-to-one SDU mapping, or a documented formula.
- Recode accuracy: PASS — the source tree is correctly served as `all`, `native`, `foreign_born`, `naturalized`, and `noncitizen`; the structure report's proposed `naturalized_citizen` is intentionally harmonized to the shared Census vocabulary `naturalized`.
- Asian-family demographic recodes (§5b): N/A — this table has no race or demographic axis.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — `citizenship_status` is a topic-specific hierarchy, explicitly documented as non-additive, not the shared demographic FK.
- Demographic collision aggregation before dedup (§5): N/A — no demographic column or alias normalization occurs.
- Fact-table column order (year -> geo -> demographic -> categoricals -> metrics, §1): PASS — actual order is year, three geography FKs, `citizenship_status`, then metrics.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — none are present in any Parquet file.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — all applicable count/rate names are canonical; validator agrees.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — no grade or subject column exists.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — citizenship is a row categorical, not a set of wide gold columns.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — all populated county, district, and tract keys resolve; no school or demographic FK applies.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — contract grain, key metric `uninsured_rate`, numerator/denominator markers, categorical enum/total, and FK join descriptors accurately describe the served table.
- Standards compliance (catch-all for §1-§16 items not enumerated above): FAIL — current data meets the standards, but §15b formula enforcement is incomplete for the four derived coverage-count MOEs (Fix 1).

## Spot Checks

### Check 1 — earliest vintage, published leaf row

- Bronze: `acs5_2020_states_b1.json`, first data row (`Georgia`), native cells: universe `B27020_002E/M = 9,265,020 / 12,479`; insured `8,223,025 / 19,074`; private `6,221,085 / 30,090`; public `3,047,150 / 18,754`; uninsured `B27020_006E/M = 1,041,995 / 14,454`.
- Transform path: `ROW_DESIGN` / `LEAF_CELLS` and `_row_frame` (`transform.py:221`, `transform.py:245`, `transform.py:753`), then `_add_rate` (`transform.py:776`).
- Gold: 2020 state/native has the same five counts and margins; `uninsured_rate = 0.11246548847169245` and `uninsured_rate_moe = 0.0015526898053654621`.
- Result: MATCH

### Check 2 — latest vintage, derived aggregate and formula

- Bronze: `acs5_2024_counties_b1.json`, first data row (Appling County, FIPS `13001`), uninsured leaf estimates are `2,520`, `63`, and `470`, with MOEs `419`, `72`, and `193`; published total universe is `18,154 +/- 51`.
- Transform path: `_coverage_exprs` sums the three leaf estimates and applies zero-aware quadrature (`transform.py:734-750`); `_add_rate` divides by the published universe and applies the ratio-MOE formula (`transform.py:776-798`).
- Gold: `citizenship_status=all` has `num_uninsured=3,053`, `num_uninsured_moe=466.89827585888554`, `uninsured_rate=0.16817230362454555`, and `uninsured_rate_moe=0.025714415150838662`, exactly matching independent recomputation. The other derived counts also match: insured `15,101`, private `8,973`, public `8,329`.
- Result: MATCH

### Check 3 — known-bad derived MOE mask

- Bronze: `acs5_2024_tracts_b1.json`, second data row, tract `13001950201`, `noncitizen`: universe `64 +/- 59`, uninsured `64 +/- 59`. The independently recomputed addition-form rate MOE is `1.303728127812697`.
- Transform path: `_add_rate` computes the margin and `_acs.null_moe_over_one` masks values above 1 while preserving the row (`transform.py:776-798`).
- Gold: the row remains with `uninsured_rate=1.0`, component counts/margins intact, and `uninsured_rate_moe=NULL`. Across all years, 712/815/821/855/804 rateable-row masks exactly match the manifest events.
- Result: MATCH

### Check 4 — intentional district exclusions

- Bronze: `acs5_2024_districts_b1.json` includes SDU `00003` (`Fort Stewart School District`, universe `6,079`) and SDU `99999` (`Remainder of Georgia`, universe `7,399`); neither has a standard GCD district mapping. The same two unmatched codes occur in every vintage.
- Transform path: `transform_file` invokes the one-to-one standard-district mapper before expansion (`transform.py:816-820`), which logs and records unmatched SDUs.
- Gold: each vintage has exactly 180 district keys x 5 statuses = 900 district rows; neither excluded SDU is fabricated under a GCD district code.
- Result: MATCH

## Notes

- No prior Claude, Codex, or Kimi review report was read before reaching these findings.
- There is no collapsed-row aggregation or overlapping-file deduplication case; the only derived aggregation is within one bronze geography row across citizenship leaves, covered by Check 2 and the exhaustive reconciliation.
- The current gold values are accurate. The required fix is an enforcement gap: 125,440 served coverage-MOE values are derived for `all`/`foreign_born`, and 55,129 of them exercise the special zero-estimate branch, but the contract cannot currently catch a future regression in that formula.

## Required Fixes

### Fix 1: Enforce derived coverage-count MOE reconciliation

- **Severity**: MEDIUM
- **Issue**: The transform derives `num_uninsured_moe`, `num_insured_moe`, `num_private_coverage_moe`, and `num_public_coverage_moe` for `all` and `foreign_born` with `moe_sum(..., estimates=...)`, but `QUALITY_CHECKS` verifies only the derived counts and MOE presence/non-negativity. A change that incorrectly sums all zero-cell margins, uses ordinary addition, swaps a margin cell, or otherwise corrupts a derived coverage MOE would still pass all current contract checks; `uninsured_rate_moe_reconciles_with_components` would also pass if it consumed the same corrupted `num_uninsured_moe`.
- **Evidence**: Bronze `acs5_2024_counties_b1.json` Appling County has uninsured leaf estimates/MOEs `(2520 +/- 419, 63 +/- 72, 470 +/- 193)`, whose correct quadrature is `466.89827585888554`; gold currently matches. Independent recomputation found 0 mismatches across all 125,440 served derived coverage-MOE cells, including 55,129 cells where at least one constituent estimate is zero and the special largest-zero-MOE rule matters. Transform `_coverage_exprs` performs the derivation at `transform.py:734-750`, while `_hierarchy_check` iterates only `COUNT_COLUMNS` at `transform.py:296-323` and the only general count-MOE invariant is presence at `transform.py:633-652`; the emitted contract's 31 quality checks contain no derived coverage-MOE reconciliation.
- **Location**: `src/etl/census/acs/health_insurance_by_citizenship/transform.py:296` and `src/etl/census/acs/health_insurance_by_citizenship/transform.py:411`
- **Suggested fix**: Add NULL-guarded, pivot-style `quality_checks` that recompute each of the four coverage-count MOEs from the leaf status rows for both `foreign_born = naturalized + noncitizen` and `all = native + naturalized + noncitizen`, including the same largest-zero-estimate rule used by `_acs.moe_sum`, and require the served derived margin to match within a small floating-point tolerance. Keep the checks to one grouped scan per hierarchy level (or one combined scan) rather than self-joining the fact table.

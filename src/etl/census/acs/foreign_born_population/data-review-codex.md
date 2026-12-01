# Data Review: foreign_born_population

## Verdict

**Status**: NEEDS FIXES
**Must-fix count**: 1

Summary: all 533,120 gold rows and both metrics reconcile exactly to bronze, including every new B05002 cell, but the emitted `population_count` prose still defines a row using the pre-1.1.0 three-categorical grain.

## Summary

- Review date: 2026-09-25
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all 40 documented bronze checksums pass; the manifest was generated at 2026-09-26T02:57:55.808289+00:00 and the passing validation followed at 2026-09-26T02:57:55.969170+00:00.
- Re-review focus: the additive contract 1.0.0 -> 1.1.0 change. The 423,360 prior rows remain in the `native_birthplace_detail = 'all'` lane, and 109,760 new detail rows produce 533,120 rows total.
- Independent value result: a projected lazy scan of gold was full-joined to an independently reconstructed expected table from all 40 bronze files. All 533,120 keys matched; gold-only 0, bronze-only 0, count mismatches 0, MOE mismatches 0.
- Live-source result: the Census 2024 ACS 5-year API state response for B05002 cells 004-012 matched the checked-in bronze and gold values and margins exactly.

## Files Reviewed

- Transform: `src/etl/census/acs/foreign_born_population/transform.py`
- Contract: `contracts/census/foreign_born_population.odcs.yaml`
- Bronze files: all 40 `acs5_{2020..2024}_{counties,districts,states,tracts}_b{1,2}.json` files
- Gold files: all 20 `{year=2020..2024}/{counties,districts,states,tracts}.parquet` files, scanned lazily with an explicit projection
- Manifest: `data/gold/census/foreign_born_population/_transform_manifest.json`
- Validation report: `data/gold/census/foreign_born_population/_validation.json`
- Supporting docs: `data/bronze/census/acs/foreign_born_population/bronze-data-structure.md`, `docs/contract-creation.md`, `docs/codex-review-contract.md`, the repository data-cleaning standards, and `src/etl/census/CLAUDE.md`

## Contract Verification

- Schema/parquet column match: PASS — all 20 Parquet files have the contract's ten columns in order; validator `contract_parquet_schema` passed.
- Column roles and grain: PASS — `year`, three nullable geography FKs, four required categoricals, and two metrics accurately describe the natural grain; all 533,120 grain keys are unique.
- Metric units and derived quality checks: PASS — both metrics are counts, nonnegative checks are emitted, and the published-versus-derived MOE behavior is correct.
- Categorical enums: PASS — the four contract enums match transform constants, manifest values, and actual gold. `native_birthplace_detail` has exactly `all` plus the seven new codes.
- Detail levels and layout metadata: PASS — state, county, district, and tract outputs exist for every vintage; default detail, year partitioning, local path, and path template are coherent.
- Foreign-key descriptors: PASS — district, county, and tract descriptors are correct; validator resolved all 180 district, 159 county, and 2,796 tract keys.
- Schema hash/version consistency: PASS — additive categorical/grain expansion is correctly versioned 1.1.0 and the contract carries schema hash `4cbef1370749d83d38a030933cf8136f133d121d03a7ad3e1b723c9ef53c6a6e`.
- Contract prose: FAIL — the new categorical itself, topic description, limitations, and dependent-filter note are accurate, but `population_count` still claims that the metric belongs to a `(citizenship_status, place_of_birth, region_of_birth)` cell instead of the four-categorical cell now actually served.

## Validator Verification

- `_validation.json` fresh + passing: PASS — timestamp follows the manifest and `passed` is true (26 pass, 0 fail, 0 warning).
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — schema, grain, all 21 quality checks, all FKs, and canonical vocabulary passed.
- Validator warnings explained: N/A — no warnings.
- §15b quality-check coverage (cross-column invariants authored): PASS — the new checks enforce allowed detail values, correct parent nesting, exact child-to-parent count partitions, 34 rows per geography, and updated geographic additivity. Existing hierarchy, sparse-axis, MOE, geography, and overlap invariants remain covered.

## Manifest Verification

- Files processed coverage: PASS — 40/40 bronze files appear, with 1/159/182/2,796 rows per vintage for state/county/district/tract batches.
- Categorical and recode coverage: PASS — all 34 source-cell keys have an explicit disposition on all four categorical axes; every `unmapped_count` is 0.
- Row-count reconciliation: PASS — 15,690 source geography rows expand to 533,120 gold rows after the documented exclusion of SDUs `00003` and `99999` in each vintage: `(15,690 - 10) * 34 = 533,120`.
- Metric stats sanity: PASS — counts are nonnegative and non-null; MOE nulls are confined to the controlled total cells and match the recorded B05002_001M sentinel behavior after the two unserved SDUs are excluded.

## Row and Join Accounting

- Bronze file/year disposition: PASS — every current bronze file is checksum-matched, represented in `files_processed`, and consumed; no unexpected gold partitions exist.
- Filter accounting: PASS — exactly two Census-only SDUs (`00003`, `99999`) are removed per year, ten source geographies total, explicitly recorded and documented.
- Join accounting: PASS — batch 1 and batch 2 key sets matched exactly in every year/level (0 unmatched); their 1:1 geography join cannot multiply rows. The standard-district map is 1:1, maps 180 SDUs, and leaves only the two documented exclusions per year.
- Deduplication accounting: PASS — no pre-dedup natural-key collision is allowed; actual gold has 0 duplicate natural keys, so the deterministic dedup safety pass removes no legitimate rows.
- Aggregation/unpivot accounting: PASS — each served geography expands to exactly 34 rows. Twenty-eight rows are direct published cells (including cell 013 on two axes); six foreign-born region rows are the only derived rows, each the exact naturalized + noncitizen count with the documented zero-aware quadrature MOE.

## Reconciliation Checks

- Artifact freshness: PASS — bronze inventory/checksums, transform, manifest, contract, validation, and gold are mutually current.
- Contract freshness: PASS — contract mtime follows the manifest and it matches Parquet; no `_metadata.json` dependency.
- Year coverage: PASS — vintages 2020-2024 appear at all four levels, with 106,624 rows per year.
- Row preservation: PASS — independent full-key reconciliation found 0 lost and 0 fabricated rows. Per year: 5,406 county + 6,120 district + 34 state + 95,064 tract = 106,624.
- Column coverage: PASS — every bronze fact key/metric/categorical has a disposition; all B05002 cells 001-027 and their MOEs are served directly or in the documented derived region rows.
- Recode accuracy: PASS — B05002 005-008 map to the four `other_state_*` codes under `born_other_state`; 010-012 map to Puerto Rico, U.S. Island Areas, and American-parent births under `native_born_abroad`; all use citizenship and world-region `all`.
- Asian-family demographic recodes (§5b): N/A — no demographic column.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — these are explicitly nested topic categoricals, not demographic categories.
- Demographic collision aggregation before dedup (§5): N/A — no demographic normalization.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — actual order is year, three geography FKs, four topic categoricals, then count and MOE.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — applicable names are canonical.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A.
- Tidy long format (§9 — no demographics/years/components as column names): PASS.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — all three geography FK sets validate.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — `native_birthplace_detail` is a grain-contributing categorical; the new `place_of_birth` -> `native_birthplace_detail` dependent filter correctly identifies both parents and also states the required citizenship/world-region pins.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — IDs remain strings, year/count/MOE types are correct, aggregate geography nulling is correct, sentinels are masked before derivation, files are year-partitioned, and zeros are preserved as real estimates.

## Spot Checks

### Check 1

- Bronze: live Census API and `acs5_2024_states_b1.json`, B05002_005-008 = 751,738 / 724,780 / 1,851,306 / 369,014 with MOEs 9,662 / 9,502 / 14,763 / 7,350; parent B05002_004 = 3,696,838 (MOE 19,226).
- Transform path: `NATIVE_BIRTHPLACE_DETAIL_CELLS` and `_row_frame()` direct-cell path.
- Gold: 2024 state `other_state_northeast/midwest/south/west` rows contain the same estimates and margins, at `citizenship_status = region_of_birth = 'all'`, `place_of_birth = 'born_other_state'`; children sum exactly to 3,696,838.
- Result: MATCH

### Check 2

- Bronze: live Census API and `acs5_2024_states_b1.json`, B05002_010-012 = 40,025 / 11,369 / 122,687 with MOEs 2,713 / 1,650 / 3,381; parent B05002_009 = 174,081 (MOE 4,337).
- Transform path: `NATIVE_BIRTHPLACE_DETAIL_CELLS` and `_row_frame()` direct-cell path.
- Gold: the 2024 state `puerto_rico`, `us_island_areas`, and `born_abroad_of_american_parents` rows preserve all six values and sum to 174,081 under `native_born_abroad`.
- Result: MATCH

### Check 3

- Bronze: `acs5_2024_counties_b1.json`, Gwinnett (`state=13`, `county=135`): B05002_005-008 estimates 78,887 / 63,704 / 139,254 / 30,592 and B05002_010-012 estimates 7,073 / 1,674 / 13,792, with published MOEs 3,660 / 2,747 / 4,052 / 2,341 and 1,413 / 507 / 1,394.
- Transform path: batch join -> geography assembly -> seven direct `_row_frame()` calls.
- Gold: county `13135`, year 2024 has the seven expected codes, parents, estimates, and margins exactly.
- Result: MATCH

### Check 4

- Bronze: `acs5_2024_states_b1.json`, Europe cells: naturalized 60,412 (MOE 2,712) plus noncitizen 33,693 (MOE 1,889).
- Transform path: the two-cell `_row_frame()` path sums counts and calls `_acs.moe_sum(..., estimates=...)`.
- Gold: 2024 state foreign-born/Europe = 94,105 with MOE 3,305.0363084238575, equal to `sqrt(2712^2 + 1889^2)`.
- Result: MATCH

### Check 5

- Bronze: all 15,690 source geography records across 2020-2024; cells 005-008 and 010-012 were independently tested against their respective parents before the SDU filter.
- Transform path: direct-cell expansion plus the documented standard-district filter.
- Gold: 0 partition failures across all source records; exhaustive comparison of 533,120 expected rows found 0 key, estimate, or margin differences.
- Result: MATCH

## Required Fixes

### Fix 1: Include `native_birthplace_detail` in metric cell prose

- **Severity**: LOW
- **Issue**: The contract's `population_count` description still defines the metric using the pre-1.1.0 three-categorical cell, even though `native_birthplace_detail` is now part of the natural grain. The description is false for the seven new rows because a single `(citizenship_status, place_of_birth, region_of_birth)` tuple can now identify both a parent total and multiple detail rows. The nearby short description and the MOE total-row wording are also still three-axis phrasing.
- **Evidence**: Gold contains five distinct 2024 state rows at `(all, born_other_state, all)` — the parent plus four detail values — and four at `(all, native_born_abroad, all)` — the parent plus three details. In contrast, emitted contract prose says `population_count` is the value in the `(citizenship_status, place_of_birth, region_of_birth) cell`, sourced from `transform.py:1051-1061`; `population_count_moe` identifies the controlled total as the `all / all / all` row at lines 1068-1072. Bronze cells 005-008 and 010-012 and the matching gold rows prove the fourth axis is semantically operative.
- **Location**: `src/etl/census/acs/foreign_born_population/transform.py:1051-1072`
- **Suggested fix**: Update the metric short/long descriptions to name `native_birthplace_detail` as the fourth categorical and describe the metric as a value at the full four-column cell; update the MOE `null_meaning` to call the controlled total the `all / all / all / all` row. Re-run the transform to re-emit the contract and validation artifacts.

## Notes

- The live Census API check used the configured local API key without printing or persisting it.
- The full comparison used lazy Parquet scans with explicit column projection. Bronze API JSON is an array-of-arrays format and was read directly with only the geography keys and pinned B05002 value columns used in reconstruction.
- No transform, contract, bronze, gold, manifest, validation, utility, or documentation file was changed by this review.

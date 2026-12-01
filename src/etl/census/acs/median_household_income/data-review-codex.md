# Data Review: median_household_income

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: All 20 ACS files reconcile exactly to 141,120 gold rows; race-iteration semantics, annotation sentinels, Census jam values, and geography mapping are accurate.

## Summary

- Review date: 2026-09-05
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all source hashes and generated artifact timestamps/inventories agree.

## Files Reviewed

- Transform: `src/etl/census/acs/median_household_income/transform.py`
- Shared ACS helpers: `src/etl/census/acs/_acs.py`
- Contract: `contracts/census/median_household_income.odcs.yaml`
- Bronze files: 20 ACS B19013/B-I state/county/district/tract JSON files, vintages 2020-2024
- Gold files: 20 parquet files across five years and four levels
- Manifest: `data/gold/census/median_household_income/_transform_manifest.json`
- Validation report: `data/gold/census/median_household_income/_validation.json`
- Supporting docs: topic `bronze-data-structure.md`, Census/project ETL instructions, and data-cleaning standards

## Contract Verification

- Schema/parquet column match: PASS — seven columns and all physical types match.
- Column roles and grain: PASS — unique `(year, county_fips, district_code, tract_geoid, race_iteration)` facts.
- Metric units and derived quality checks: PASS — median and MOE are currency; positive median, nonnegative MOE, co-null, geography, and total-row rules are enforced.
- Categorical enums: PASS — nine table iterations exactly match the enum and manifest.
- Detail levels and layout metadata: PASS — four levels in each 2020-2024 partition.
- Foreign-key descriptors: PASS — all 159 county, 180 district, and 2,796 tract keys resolve.
- Schema hash/version consistency: PASS — version 2.0.0 and hash `1a483ec739a861ad4952a9a0148b04c6e6150de3ddfaec38d156a8c0da600039` match the overlapping race-iteration schema and jam-value metadata.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest `2026-09-05T23:34:30.571832+00:00`; validation `2026-09-05T23:34:30.645515+00:00`; `passed: true`, 22 passes, 0 failures, 0 warnings.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS.
- Validator warnings explained: N/A — none.
- §15b quality-check coverage (cross-column invariants authored): PASS — positivity, MOE sentinel exclusion/co-null, exclusive geography shape, and total iteration presence are enforced.

## Manifest Verification

- Files processed coverage: PASS — all 20 documented inputs are processed.
- Categorical and recode coverage: PASS — B19013/B-I map explicitly to all nine `race_iteration` values; `unmapped_count: 0`.
- Row-count reconciliation: PASS — `(15,690 source rows - 10 pseudo-SDU rows) x 9 = 141,120` gold rows.
- Metric stats sanity: PASS — published medians range from bottom-code 2,499 to top-code 250,001; 80,845 estimate and 82,084 MOE annotation values are NULLed and fully ledgered.

## Row and Join Accounting

- Bronze file/year disposition: PASS — every vintage/detail file supplies the same pinned nine table pairs.
- Filter accounting: PASS — Fort Stewart `00003` and state remainder `99999` are the only dropped district rows, twice per vintage.
- Join accounting: PASS — 1:1 standard SDU mapping yields 180 resolved districts without multiplication.
- Deduplication accounting: PASS — collision guard finds unique keys; defensive dedup removes no valid observations.
- Aggregation/unpivot accounting: PASS — nine medians are reshaped independently; medians are never summed or averaged.

## Reconciliation Checks

- Artifact freshness: PASS — checksums, manifest, contract, validation, and parquet agree.
- Contract freshness: PASS — current contract and parquet schemas are identical.
- Year coverage: PASS — all four levels for vintages 2020-2024.
- Row preservation: PASS — a full current-bronze replay matched every row/value exactly.
- Column coverage: PASS — each B19013 estimate/MOE pair has direct lineage; NAME and raw geography components are appropriately excluded/projected.
- Recode accuracy: PASS — table mappings are explicit; sentinels NULL without altering legitimate jam values.
- Asian-family demographic recodes (§5b): PASS — Asian and Pacific Islander iterations remain separate.
- Demographic mutual exclusivity (§5a): N/A — source-overlapping householder groups are correctly modeled as `race_iteration`, not demographic FKs.
- Demographic collision aggregation before dedup (§5): N/A.
- Fact-table column order (§1): PASS — year, geography, race iteration, metrics.
- Forbidden columns absent (§11/§12): PASS — no NAME, raw IDs, topic, or detail level.
- Canonical column vocabulary (§16): PASS.
- Shared categorical utilities applied (§10a): N/A.
- Tidy long format (§9): PASS.
- FK keys present in dimension tables (§13): PASS — all populated geography keys resolve.
- Contract-driven API semantics: PASS — median is key metric and `all` is the safe non-combinable default.
- Standards compliance (catch-all): PASS — ID strings, Int64 currency, sentinel masking, jam preservation, partitioning, and overlapping-group disclosure are correct.

## Spot Checks

### Check 1 — state value

- Bronze: `acs5_2024_states_b1.json`, B19013 estimate 77,353 and MOE 407.
- Transform path: `transform_file`, B19013 long expansion, numeric cast, and state geography nulling.
- Gold: 2024 state/all median 77,353 and MOE 407.
- Result: MATCH

### Check 2 — top-code jam value

- Bronze: `acs5_2020_tracts_b1.json`, tract 13139001607, B19013G estimate 250,001 with MOE sentinel -333333333.
- Transform path: `B19013G -> multiracial`; `_acs.null_sentinels` on MOE while the declared top-code estimate remains data.
- Gold: median 250,001 and MOE NULL.
- Result: MATCH

### Check 3 — bottom-code jam value

- Bronze: `acs5_2020_tracts_b1.json`, tract 13059130500, B19013F estimate 2,499 with MOE sentinel -333333333.
- Transform path: `B19013F -> other`, preserving the declared bottom code and masking only its inappropriate MOE.
- Gold: median 2,499 and MOE NULL.
- Result: MATCH

### Check 4 — uncomputable median

- Bronze: `acs5_2020_tracts_b1.json`, tract 13059001200, B19013B estimate -666666666 and MOE -222222222.
- Transform path: sentinel masking after `B19013B -> black`.
- Gold: both median and MOE are NULL.
- Result: MATCH

### Check 5 — intentional district exclusion

- Bronze: each vintage's district file contains Fort Stewart `00003` and state remainder `99999` without standard GCD counterparts.
- Transform path: `_acs.sdu_to_district_code` logs and drops only those unmatched pseudo entities.
- Gold: exactly 180 mapped districts x nine iterations per vintage; no pseudo-district rows.
- Result: MATCH

## Notes

- Dollar values are inflation-adjusted to each vintage's end year; the contract limitation correctly warns that nominal values across vintages are not constant-dollar comparisons.
- No prior review report was consulted.

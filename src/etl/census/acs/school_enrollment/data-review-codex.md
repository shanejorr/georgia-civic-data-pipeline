# Data Review: school_enrollment

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: All 20 ACS files reconcile exactly to 47,040 gold rows; 24-cell age/type aggregation, Census zero-estimate MOEs, shares, and geography filters are accurate.

## Summary

- Review date: 2026-09-05
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — every current source checksum matches profiling and all downstream artifacts are current.

## Files Reviewed

- Transform: `src/etl/census/acs/school_enrollment/transform.py`
- Shared ACS helpers: `src/etl/census/acs/_acs.py`
- Contract: `contracts/census/school_enrollment.odcs.yaml`
- Bronze files: 20 ACS B14003 state/county/district/tract JSON files, 2020-2024
- Gold files: 20 parquet files across five vintages and four levels
- Manifest: `data/gold/census/school_enrollment/_transform_manifest.json`
- Validation report: `data/gold/census/school_enrollment/_validation.json`
- Supporting docs: topic `bronze-data-structure.md`, Census/project ETL instructions, and data-cleaning standards

## Contract Verification

- Schema/parquet column match: PASS — all 11 columns and physical types match.
- Column roles and grain: PASS — unique `(year, county_fips, district_code, tract_geoid, school_type)` rows.
- Metric units and derived quality checks: PASS — count/proportion roles and components are correct; partition sums, share formula, subset/MOE, denominator consistency, ranges, and geography are enforced.
- Categorical enums: PASS — exactly `public`, `private`, `not_enrolled`, with no fabricated all row.
- Detail levels and layout metadata: PASS — all four levels appear in every vintage.
- Foreign-key descriptors: PASS — 159 counties, 180 districts, and 2,796 tracts resolve.
- Schema hash/version consistency: PASS — version 1.0.0 and hash `f3fe93a3fe9738ca2caba7c6838087a0123ddc9854873373b71b3b03a16586ef` match current schema.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest `2026-09-05T23:34:32.419325+00:00`; validation `2026-09-05T23:34:32.501924+00:00`; `passed: true`, 22 passes, 0 failures, 0 warnings.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS.
- Validator warnings explained: N/A — none.
- §15b quality-check coverage (cross-column invariants authored): PASS — exact type partition, share closure/reconciliation, type subset, MOE subset, denominator constancy, and geography shape are enforced.

## Manifest Verification

- Files processed coverage: PASS — all 20 profiled JSON files are present once.
- Categorical and recode coverage: PASS — the three pinned eight-cell groups map explicitly to school types; `unmapped_count: 0`.
- Row-count reconciliation: PASS — `(15,690 source rows - 10 pseudo-SDU rows) x 3 = 47,040` gold rows.
- Metric stats sanity: PASS — shares span [0,1], counts/MOEs are nonnegative, and 220 derived MOEs above 1 are NULLed and ledgered.

## Row and Join Accounting

- Bronze file/year disposition: PASS — every source geography row uses the same 24 age-3-17 estimate cells and paired MOEs.
- Filter accounting: PASS — only Fort Stewart `00003` and state remainder `99999` are removed from each district vintage, with exact ledger counts.
- Join accounting: PASS — standard SDU map is 1:1 and yields 180 districts without row multiplication.
- Deduplication accounting: PASS — pinned pulls are natural-key unique; defensive dedup removes no valid row.
- Aggregation/unpivot accounting: PASS — 24 raw cells collapse to three school-type rows; concrete count, denominator, share, and MOE recomputations match gold.

## Reconciliation Checks

- Artifact freshness: PASS — source hashes, manifest, contract, validation, and gold agree.
- Contract freshness: PASS — emitted schema and parquet match.
- Year coverage: PASS — complete 2020-2024 coverage at all four levels.
- Row preservation: PASS — full current-bronze replay matched all 47,040 rows/values exactly.
- Column coverage: PASS — all 48 B14003 estimate/MOE fields feed the three groups; year/geography lineage is complete; NAME is excluded.
- Recode accuracy: PASS — cell groups are pinned and fully ledgered.
- Asian-family demographic recodes (§5b): N/A — no race/demographic field.
- Demographic mutual exclusivity (§5a): N/A.
- Demographic collision aggregation before dedup (§5): N/A.
- Fact-table column order (§1): PASS — year, geography, school type, metrics.
- Forbidden columns absent (§11/§12): PASS — no NAME, topic, detail level, or raw cell columns.
- Canonical column vocabulary (§16): PASS — percentage and count components are clear and consistent.
- Shared categorical utilities applied (§10a): N/A.
- Tidy long format (§9): PASS — school type is a row value.
- FK keys present in dimension tables (§13): PASS — every populated geography key resolves.
- Contract-driven API semantics: PASS — share is key metric; school type is the key grain contributor and must be selected because no all row exists.
- Standards compliance (catch-all): PASS — ages 3-17 scope, IDs, types, percentage scale, MOE masks, output layout, and filters are correctly documented and implemented.

## Spot Checks

### Check 1 — state aggregation and formula

- Bronze: `acs5_2024_states_b1.json`; eight-cell sums are public 1,678,235, private 279,178, not enrolled 213,554; their 24-cell denominator is 2,170,967.
- Transform path: `_sum_cells` for each pinned group and all cells, `_acs.moe_sum(estimates=...)`, then share and `_acs.moe_ratio`.
- Gold: counts match; shares are 0.7730357025, 0.1285961509, 0.0983681465 and sum to 1; aggregate count MOEs are 9,498.5689, 5,082.6127, 4,274.4672 and denominator MOE 11,589.9453.
- Result: MATCH

### Check 2 — county aggregation

- Bronze: `acs5_2020_counties_b1.json`, Fulton 121: public 144,396, private 34,014, not enrolled 14,220; total 192,630.
- Transform path: county GEOID assembly plus identical 24-cell aggregation and formulas.
- Gold: county 13121 has those counts and shares 0.7496028656, 0.1765768572, 0.0738202772; shares sum to 1.
- Result: MATCH

### Check 3 — tract zero-estimate MOE special case

- Bronze: `acs5_2024_tracts_b1.json`, tract 13001950100: public 591, private 0, not enrolled 152, total 743; several member cells are zero with published MOEs.
- Transform path: `_acs.moe_sum(..., estimates=...)` includes all nonzero-cell squared MOEs but only the largest zero-cell MOE, per Census guidance, before ratio MOE calculation.
- Gold: type counts are 591/0/152; type MOEs are 201.4423/14/124.0766; denominator MOE 236.1737; shares are 0.7954239569/0/0.2045760431.
- Result: MATCH

### Check 4 — intentional district exclusion

- Bronze: all five district files contain Fort Stewart SDU `00003` and `Remainder of Georgia` `99999`.
- Transform path: `_acs.sdu_to_district_code` filters the only two inputs without a standard GCD district and records them before three-way expansion.
- Gold: each year has 180 districts x three types = 540 district rows; no pseudo-district facts.
- Result: MATCH

## Notes

- The measure is intentionally ages 3-17, not K-12 enrollment alone; the contract discloses that enrolled 15-17-year-olds may include college enrollment.
- No prior review report was consulted.

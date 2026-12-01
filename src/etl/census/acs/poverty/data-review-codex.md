# Data Review: poverty

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: All 20 ACS files reconcile exactly to 141,120 gold rows; poverty rates/MOEs, overlapping race iterations, geography mapping, and explicit SDU exclusions are accurate.

## Summary

- Review date: 2026-09-05
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all 20 JSON checksums match profiling, and the manifest, contract, validation, and parquet are mutually current.

## Files Reviewed

- Transform: `src/etl/census/acs/poverty/transform.py`
- Shared ACS helpers: `src/etl/census/acs/_acs.py`
- Contract: `contracts/census/poverty.odcs.yaml`
- Bronze files: 2020-2024 state/county/district/tract ACS JSON files under `data/bronze/census/acs/poverty/`
- Gold files: 20 parquet files across five annual partitions and four detail levels
- Manifest: `data/gold/census/poverty/_transform_manifest.json`
- Validation report: `data/gold/census/poverty/_validation.json`
- Supporting docs: topic `bronze-data-structure.md`, Census/project ETL instructions, and data-cleaning standards

## Contract Verification

- Schema/parquet column match: PASS — 11 columns/types match all parquet files.
- Column roles and grain: PASS — unique `(year, county_fips, district_code, tract_geoid, race_iteration)` rows with at most one populated geography FK.
- Metric units and derived quality checks: PASS — proportions/counts and numerator/denominator roles are correct; range, subset, rate reconciliation, co-null, positive-MOE, geography, and total-row rules are enforced.
- Categorical enums: PASS — all nine B17001 table iterations map to the contract enum with `all` as the explicit total.
- Detail levels and layout metadata: PASS — states, counties, mapped districts, and 2020-vintage tracts for 2020-2024.
- Foreign-key descriptors: PASS — all 159 counties, 180 districts, and 2,796 tracts resolve.
- Schema hash/version consistency: PASS — version 2.0.0 and hash `d7561f3e6e26b58ae22da5fb4551931b9bb39655ded02794a2ed31a76bb626d9` match the race-iteration schema.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest `2026-09-05T23:34:29.158962+00:00`; validation `2026-09-05T23:34:29.248132+00:00`; `passed: true`, 22 passes, 0 failures, 0 warnings.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS.
- Validator warnings explained: N/A — none.
- §15b quality-check coverage (cross-column invariants authored): PASS — rate/components, numerator subset, total iteration, MOE validity, co-null semantics, and exclusive geography-key shape are enforced.

## Manifest Verification

- Files processed coverage: PASS — all 20 documented JSON files appear once.
- Categorical and recode coverage: PASS — B17001 plus B-I map one-to-one to nine `race_iteration` values; `unmapped_count: 0`.
- Row-count reconciliation: PASS — 15,690 source geography rows minus 10 documented pseudo-SDU rows, expanded by nine table iterations, equals 141,120 gold rows.
- Metric stats sanity: PASS — rates span [0,1], counts are nonnegative, and 8,476 derived MOEs above 1 are NULLed and ledgered as invalid small-sample uncertainty rather than retained.

## Row and Join Accounting

- Bronze file/year disposition: PASS — five vintages x four levels, each producing all nine source iterations.
- Filter accounting: PASS — exactly Fort Stewart SDU `00003` and state remainder `99999` are removed in each vintage because neither maps to a standard GCD district; 10 source rows total are logged.
- Join accounting: PASS — the standard-district crosswalk is asserted 1:1; 180 populated mapped keys resolve and the two unmatched pseudo entities are explicit.
- Deduplication accounting: PASS — pinned pulls contain unique natural keys; collision guard and defensive dedup remove no valid rows.
- Aggregation/unpivot accounting: PASS — each source geography row reshapes to nine iteration rows; poverty rate and MOE are derived per row, not across overlapping groups.

## Reconciliation Checks

- Artifact freshness: PASS — hashes, inputs, manifest, contract, validation, and output agree.
- Contract freshness: PASS — contract-emitted schema equals current parquet.
- Year coverage: PASS — complete ACS vintages 2020-2024 at all four levels.
- Row preservation: PASS — full current-bronze replay matched all 141,120 gold rows and values exactly.
- Column coverage: PASS — year/geography, nine count/MOE input pairs, and both derived proportion metrics have complete lineage; names are excluded.
- Recode accuracy: PASS — table-to-race iteration mapping is explicit with no fallback.
- Asian-family demographic recodes (§5b): PASS — separate Census Asian and Pacific Islander iterations remain distinct.
- Demographic mutual exclusivity (§5a): N/A — `race_iteration` intentionally is not the demographics FK because B-G include Hispanic people while I is Hispanic of any race; the groups overlap and are not summed.
- Demographic collision aggregation before dedup (§5): N/A — no demographic column or recode collision.
- Fact-table column order (§1): PASS — year, geography keys, race iteration, metrics.
- Forbidden columns absent (§11/§12): PASS — no NAME, raw table ID, topic, or detail level.
- Canonical column vocabulary (§16): PASS — rate/count/component names are consistent.
- Shared categorical utilities applied (§10a): N/A.
- Tidy long format (§9): PASS — race iterations are row values.
- FK keys present in dimension tables (§13): PASS — 159 county, 180 district, and 2,796 tract keys resolve.
- Contract-driven API semantics: PASS — `poverty_rate` is key metric and `race_iteration=all` is the safe default total.
- Standards compliance (catch-all): PASS — string GEOIDs, Int64 counts, Float64 proportions, sentinel/MOE handling, partitions, and overlap disclosure are sound.

## Spot Checks

### Check 1 — state rate and MOE formula

- Bronze: `acs5_2024_states_b1.json`, B17001: universe 10,679,691 (MOE 1,959), below poverty 1,430,012 (MOE 19,111).
- Transform path: `transform_file`, per-table long expansion, `_acs.moe_ratio`, and 0-1 rate construction.
- Gold: state/all rate `1430012 / 10679691 = 0.13390012875840696`; Census ratio MOE is `0.0017893026800965559`; all counts/MOEs match raw.
- Result: MATCH

### Check 2 — county race iteration

- Bronze: `acs5_2020_counties_b1.json`, Fulton 121, B17001B: black universe 443,257 (MOE 2,493), below poverty 91,940 (MOE 4,719).
- Transform path: county GEOID assembly plus `B17001B -> black` and ratio/MOE derivation.
- Gold: county `13121`, black rate `0.2074191721732539`, MOE `0.01058208536014453`, and source components unchanged.
- Result: MATCH

### Check 3 — zero denominator

- Bronze: `acs5_2020_tracts_b1.json`, tract 13059001200, B17001E: universe 0/MOE 14 and below poverty 0/MOE 14.
- Transform path: `B17001E -> pacific_islander`; zero-denominator guards in rate and MOE expressions.
- Gold: both counts remain 0, both count MOEs remain 14, while `poverty_rate` and `poverty_rate_moe` are NULL.
- Result: MATCH

### Check 4 — intentional district exclusion

- Bronze: every district JSON contains Fort Stewart `00003` and `Remainder of Georgia` `99999`.
- Transform path: `_acs.sdu_to_district_code` left-maps only 1:1 standard GCD districts and records unmatched source rows.
- Gold: neither pseudo entity is fabricated as a Georgia education district; the manifest records two filtered rows per vintage before nine-way expansion.
- Result: MATCH

## Notes

- No prior review report was consulted.

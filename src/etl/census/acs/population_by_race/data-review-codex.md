# Data Review: population_by_race

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: The nine-way B03002 unpivot, demographic meanings, controlled-estimate NULLs, geography mapping, and all 141,120 gold metric pairs reconcile exactly to current bronze.

## Summary

- Review date: 2026-09-04
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all 20 bronze checksums match; transform mtime `2026-08-04T13:31:56.127377+00:00` precedes manifest generation `2026-08-04T13:34:35.841091+00:00`, and validation follows at `2026-08-04T13:34:35.908560+00:00`.

## Files Reviewed

- Transform: `src/etl/census/acs/population_by_race/transform.py`
- Contract: `contracts/census/population_by_race.odcs.yaml`
- Bronze files: 20 JSON files covering four geography levels for each ACS vintage 2020-2024
- Gold files: 20 Parquet files covering `states`, `counties`, `districts`, and `tracts` in every year partition
- Manifest: `data/gold/census/population_by_race/_transform_manifest.json`
- Validation report: `data/gold/census/population_by_race/_validation.json`
- Supporting docs: `data/bronze/census/acs/population_by_race/bronze-data-structure.md`, `_provenance.md`, topic `download.py`, shared ACS helpers, Census domain conventions, and review/cleaning standards

## Contract Verification

- Schema/parquet column match: PASS — the seven contract properties exactly match every Parquet file in name, order, and type.
- Column roles and grain: PASS — the grain is year + one geography FK + demographic; `population_count` is correctly the count headline.
- Metric units and derived quality checks: PASS — estimate and MOE are nonnegative counts; range guards are emitted.
- Categorical enums: PASS — contract, manifest, pinned map, and gold all contain exactly `all`, `asian`, `black`, `hispanic`, `multiracial`, `native_american`, `other`, `pacific_islander`, and `white`.
- Detail levels and layout metadata: PASS — all four levels occur in all five vintages under the declared path; counties is the default.
- Foreign-key descriptors: PASS — all 180 district, 159 county, 2,796 tract, and nine demographic keys resolve.
- Schema hash/version consistency: PASS — version `1.0.0`, schema hash `b2023587a4bb27251d9d237ef764bd2ff1931d35e8c893252ed5345fe0f50efd`, and contract coverage `2020-2024` match gold.

## Validator Verification

- `_validation.json` fresh + passing: PASS — it postdates the manifest and records `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 22 passes, zero failures, and all six contract SQL checks pass.
- Validator warnings explained: N/A — zero warnings.
- §15b quality-check coverage (cross-column invariants authored): PASS — exact race-partition reconciliation and at-most-one-geography-FK are enforced, in addition to enum and count range checks.

## Manifest Verification

- Files processed coverage: PASS — all 20 current inputs appear once with the correct 2020-2024 vintage and ACS5 era.
- Categorical and recode coverage: PASS — all nine variable IDs are seen, every pinned semantic mapping is correct for B03002, and `unmapped_count=0`.
- Row-count reconciliation: PASS — per year, `(3,138 source geographies - 2 excluded SDUs) x 9 categories = 28,224`; five vintages yield 141,120 gold rows. The manifest separately records the 10 explicit SDU exclusions even though its derived `total_filtered` is zero under the wide-to-long expansion accounting.
- Metric stats sanity: PASS — population estimates are fully populated and nonnegative; the 2,691 MOE NULLs exactly equal the independently counted ACS annotation sentinels.

## Row and Join Accounting

- Bronze file/year disposition: PASS — all JSON inputs are processed; markdown profile/provenance files are correctly outside ingestion.
- Filter accounting: PASS — the only excluded source geographies are SDUs `00003` and `99999`, two per vintage; after nine-way unpivot this removes 18 candidate observations per year.
- Join accounting: PASS — the SDU map is restricted to standard districts and asserted one-to-one on both keys. It maps 180 of 182 source SDUs without row multiplication.
- Deduplication accounting: PASS — source batches do not overlap, the collision assertion passes, and gold contains zero duplicate natural-grain rows.
- Aggregation/unpivot accounting: PASS — every retained source geography expands deterministically to the nine pinned B03002 cells; no source rows collapse.

## Reconciliation Checks

- Artifact freshness: PASS — current inventory and all SHA-256 values match the profile; runtime artifacts are in order.
- Contract freshness: PASS — emitted contract agrees with current transform and Parquet; no legacy metadata dependency.
- Year coverage: PASS — all and only 2020-2024 vintages occur.
- Row preservation: PASS — independent reconstruction of all retained source geography/category cells yielded exactly 141,120 rows and zero mismatches in either estimate or MOE, including missing values.
- Column coverage: PASS — each of the nine pinned `B03002_*E/M` pairs becomes the two fact metrics; filename/geography components become keys; `NAME` is correctly excluded.
- Recode accuracy: PASS — every variable-ID mapping matches its Census meaning: total; seven non-Hispanic race-alone/two-or-more buckets; and Hispanic of any race.
- Asian-family demographic recodes (§5b): PASS — B03002 publishes separate `B03002_006` Asian-alone and `B03002_007` Native Hawaiian/Other Pacific Islander-alone cells; gold correctly uses the split convention.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): PASS — gold contains `asian` and `pacific_islander`, never `asian_pacific_islander`; the eight non-total groups partition `all` exactly in all 15,680 geography-year groups.
- Demographic collision aggregation before dedup (§5): N/A — nine distinct pinned IDs map one-to-one to nine distinct canonical keys.
- Fact-table column order (year -> geo -> demographic -> categoricals -> metrics, §1): PASS — actual Parquet follows the required order.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — count names are descriptive snake_case and no forbidden variant appears.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — the categorical is a pinned Census variable-ID mapping.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — race is a row value, not a column family.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — all geography and demographic keys resolve, including composite-aware cross-domain rules where applicable.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — demographic is the sole breakdown and all join descriptors reflect the stored natural keys.
- Standards compliance (catch-all for §1-§16 items not enumerated above): PASS — types, IDs, NULL semantics, detail-level geography, one-family scope, and year-partitioned output conform.

## Spot Checks

### Check 1

- Bronze: `acs5_2020_states_b1.json`, Georgia: B03002_001E = 10,516,579 with B03002_001M = -555555555; B03002_006E/M = 430,473/2,763; B03002_007E/M = 5,441/732.
- Transform path: `transform_file()` expands pinned variable pairs to `all`, `asian`, and `pacific_islander`; `_acs.null_sentinels()` masks only the controlled total MOE.
- Gold: the three 2020 state rows preserve those estimates and Asian/NHPI MOEs, while `all.population_count_moe` is NULL.
- Result: MATCH

### Check 2

- Bronze: `acs5_2024_counties_b1.json`, Appling County: total 18,493 with controlled MOE; Hispanic 1,992 with controlled MOE.
- Transform path: county FIPS is assembled as `13` + `001`; both pinned categories unpivot; -555555555 becomes NULL.
- Gold: county `13001` has `all=18,493` and `hispanic=1,992`, with both MOEs NULL.
- Result: MATCH

### Check 3

- Bronze: `acs5_2024_districts_b1.json`, Fulton County School District SDU maps through the dimension to GCD district `660`; its Black non-Hispanic cell is 234,752 +/-3,214.
- Transform path: `_acs.sdu_to_district_code()` attaches the unique standard district, then `B03002_004` maps to `black`.
- Gold: 2024 district `660`, demographic `black`, has `population_count=234752` and `population_count_moe=3214`.
- Result: MATCH

### Check 4

- Bronze: 2024 Georgia's eight non-total cells sum to 10,940,407, exactly B03002_001E.
- Transform path: all nine source cells are unpivoted without aggregation; the contract's conditional-aggregation quality SQL checks the partition.
- Gold: independent reconciliation found zero partition mismatches across all 15,680 geography-year groups.
- Result: MATCH

### Check 5

- Bronze: every district input contains the unmapped Census-only SDUs `00003` (Fort Stewart) and `99999` (Remainder of Georgia).
- Transform path: `_acs.sdu_to_district_code()` records and filters the unmatched left rows after the uniqueness-asserted mapping join.
- Gold: exactly 180 district geographies x nine categories remain in each year; no fake district keys are emitted.
- Result: MATCH

## Notes

- The source profile's Asian/NHPI conclusion is independently confirmed by the actual variable IDs and state rows; the separate buckets are genuine, not an aliasing artifact.
- The profile predates the provenance regeneration, but unchanged checksums prove the 20 data payloads are the same.

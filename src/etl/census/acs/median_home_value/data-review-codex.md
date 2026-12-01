# Data Review: median_home_value

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: All 20 current bronze files reconcile to the 20 current gold partitions; source values, ACS sentinel masking, geography construction, and the two explicitly excluded Census-only SDUs are accurately represented.

## Summary

- Review date: 2026-09-04
- Review mode: Contract-and-manifest-first
- Scope: bronze -> `transform.py` -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — transform mtime 2026-08-04T13:32:30Z; manifest 2026-08-04T13:34:40.559092Z; validation 2026-08-04T13:34:40.614523Z.
- Measure family: one family (owner-occupied home-value median plus its same-estimate 90% MOE).

## Files Reviewed

- Transform: `src/etl/census/acs/median_home_value/transform.py`
- Contract: `contracts/census/median_home_value.odcs.yaml`
- Bronze files: all 20 `acs5_{2020..2024}_{counties,districts,states,tracts}_b1.json` files; current SHA-256 values match all 20 entries in `bronze-data-structure.md`.
- Gold files: all 20 partitions under `data/gold/census/median_home_value/year=2020..2024/`.
- Manifest: `data/gold/census/median_home_value/_transform_manifest.json`
- Validation report: `data/gold/census/median_home_value/_validation.json`
- Supporting docs: `data/bronze/census/acs/median_home_value/bronze-data-structure.md`, Census domain conventions, contract-creation guide, and shared cleaning standards.

## Contract Verification

- Schema/parquet column match: PASS — every partition has exactly `year, county_fips, district_code, tract_geoid, median_home_value, median_home_value_moe` in contract order.
- Column roles and grain: PASS — four natural-key columns and two metrics; one and only one geography FK is populated below state level.
- Metric units and derived quality checks: PASS — both metrics are currency; explicit checks enforce positive published medians and non-negative MOEs while preserving documented jam values 9999 and 2000001.
- Categorical enums: N/A — no fact categorical.
- Detail levels and layout metadata: PASS — states, counties, districts, and tracts; county default; `year` partition and path template agree with disk.
- Foreign-key descriptors: PASS — county, district, and tract descriptors point to the correct dimensions.
- Schema hash/version consistency: PASS — version 1.0.0; schema hash `1fbc1229f45859a6a007279b512374aebc9b5b25432bfea407aa983243e75547` describes the current schema.

## Validator Verification

- `_validation.json` fresh + passing: PASS — timestamp follows the manifest by 0.055 seconds and `passed` is true.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 22 passes, 0 failures, 0 warnings; all 180 district, 159 county, and 2,796 tract keys resolve.
- Validator warnings explained: N/A — none.
- §15b quality-check coverage (cross-column invariants authored): PASS — positive median, non-negative MOE, and at-most-one-geography-FK checks cover the applicable topic invariants; medians and MOEs do not have an additive reconciliation formula.

## Manifest Verification

- Files processed coverage: PASS — manifest inventory exactly equals the 20-file bronze inventory, five vintages by four levels; checksums match the structure report.
- Categorical and recode coverage: PASS — no categorical recodes apply.
- Row-count reconciliation: PASS — each year has 3,138 bronze rows, 2 documented SDU exclusions, and 3,136 gold rows; total `15,690 - 10 = 15,680`, matching actual Parquet.
- Metric stats sanity: PASS — median values range 9,999–1,760,600 and MOEs 860–1,723,303 after sentinel masking; annual null counts match the manifest and show no spike.

## Row and Join Accounting

- Bronze file/year disposition: PASS — every current JSON file is processed exactly once with the filename vintage used as `year`.
- Filter accounting: PASS — `sdu_to_district_code` removes exactly SDUs `00003` and `99999` in each vintage (10 rows total), as the manifest records and the contract limitations disclose.
- Join accounting: PASS — only the SDU crosswalk join applies; the right-side standard-district map is asserted unique, 180 district rows survive per year, and the validator confirms every surviving key resolves.
- Deduplication accounting: PASS — the collision guard and level-specific natural keys find one row per key; no overlap or collapse occurs, and actual duplicate count is zero.
- Aggregation/unpivot accounting: N/A — the source is already one row per geography and no aggregate is derived from child rows.

## Reconciliation Checks

- Artifact freshness: PASS — manifest and validation postdate the current transform, and bronze checksums are unchanged.
- Contract freshness: PASS — contract columns, layout, and year range agree with current Parquet; no `_metadata.json` dependency.
- Year coverage: PASS — 2020–2024 are present with 3,136 rows each.
- Row preservation: PASS — actual level counts per year are 1 state + 159 counties + 180 mapped districts + 2,796 tracts.
- Column coverage: PASS — B25077_001E and B25077_001M feed the two metrics; `NAME` is correctly excluded as a dimension attribute; geography API fields feed the three mutually exclusive FKs.
- Recode accuracy: PASS — FIPS/GEOID concatenation and SDU-to-GCD mapping follow the domain rules.
- Asian-family demographic recodes (§5b): N/A — no demographics.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A.
- Demographic collision aggregation before dedup (§5): N/A.
- Fact-table column order (year -> geo -> demographic -> categoricals -> metrics, §1): PASS.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS.
- Canonical column vocabulary (§16): PASS.
- Shared categorical utilities applied (§10a): N/A.
- Tidy long format (§9 — no demographics/years/components as column names): PASS.
- FK keys present in dimension tables (§13): PASS — validator reports complete coverage of district, county, and tract keys.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — natural grain, key metric, default detail, and FK descriptors are coherent.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — Int32 year, zero-preserving string IDs, Int64 currency metrics, source sentinel NULLs, and year/detail partitioning conform.

## Spot Checks

### Check 1: Earliest-vintage bottom-code and suppressed MOE

- Bronze: `acs5_2020_tracts_b1.json`, Chatham tract 105.04 (`state=13, county=051, tract=010504`) publishes estimate `9999` and MOE `-333333333`.
- Transform path: `transform_file` lines 143–167 constructs GEOID `13051010504`, casts the values, and `_acs.null_sentinels` masks only the annotation sentinel.
- Gold: `year=2020/tracts.parquet` has `median_home_value=9999` and `median_home_value_moe=NULL` for GEOID `13051010504`.
- Result: MATCH

### Check 2: Latest-vintage ordinary county row

- Bronze: `acs5_2024_counties_b1.json`, Fulton County (`state=13, county=121`) publishes `458800` with MOE `6100`.
- Transform path: `transform_file` constructs county FIPS `13121`, preserves the dollar scale, and nulls the other geography keys.
- Gold: `year=2024/counties.parquet` has `county_fips=13121`, `median_home_value=458800`, and `median_home_value_moe=6100`.
- Result: MATCH

### Check 3: Global metric extremes

- Bronze: Fulton tract 94.10 publishes the global gold maximum median `1760600` with MOE `1488615` in 2024, and the same tract publishes the global maximum MOE `1723303` with median `1724100` in 2022; Georgia's 2020 state row publishes the global minimum MOE `860` with median `190200`.
- Transform path: direct strict integer casts plus geography assembly; none of these values is an ACS annotation sentinel.
- Gold: the corresponding 2024 and 2022 tract rows at GEOID `13121009410` and the 2020 state row preserve all quoted values exactly.
- Result: MATCH

### Check 4: Sentinel suppression

- Bronze: `acs5_2024_tracts_b1.json`, Appling tract 9502.02 publishes `-666666666` / `-222222222`.
- Transform path: `_acs.null_sentinels` masks both metrics and records the masks before manifest statistics and export.
- Gold: GEOID `13001950202` remains present with both metrics NULL; the 2024 manifest records 78 masks on each column.
- Result: MATCH

### Check 5: Intentional negative disposition

- Bronze: `acs5_2024_districts_b1.json` contains Fort Stewart SDU `00003` and remainder SDU `99999`, both without a GCD standard-district counterpart.
- Transform path: `_acs.sdu_to_district_code` drops unmatched Census-only SDUs and records the explicit reason.
- Gold: 180 mapped district rows remain in 2024; neither excluded observation is fabricated under a Georgia district code.
- Result: MATCH

## Notes

- No collapsed-row formula check applies: this transform neither aggregates nor computes a derived rate/average.
- All ten manifest mask entries have counts, reasons, and years, and the contract documents sentinel-to-NULL behavior and the preserved top/bottom codes.

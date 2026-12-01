# Data Review: enrollment_october_disability

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: All 13 documented bronze files reconcile exactly to 48,246 gold rows; the disability recodes, suppression handling, grain, contract, and dimension joins are accurate.

## Summary

- Review date: 2026-09-05
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all 13 current CSVs match the documented SHA-256 values, the manifest postdates the transform, and validation postdates the manifest.

## Files Reviewed

- Transform: `src/etl/education/georgiainsights/enrollment_october_disability/transform.py`
- Contract: `contracts/education/enrollment_october_disability.odcs.yaml`
- Bronze files: 13 district CSVs, fiscal years 2014-2026, under `data/bronze/education/georgiainsights/enrollment_october_disability/`
- Gold files: 13 `year=YYYY/districts.parquet` files under `data/gold/education/enrollment_october_disability/`
- Manifest: `data/gold/education/enrollment_october_disability/_transform_manifest.json`
- Validation report: `data/gold/education/enrollment_october_disability/_validation.json`
- Supporting docs: topic `bronze-data-structure.md`, project/domain ETL instructions, and data-cleaning standards

## Contract Verification

- Schema/parquet column match: PASS — all files have `year, district_code, school_code, demographic, num_students` in contract order and matching physical types.
- Column roles and grain: PASS — one row per `(year, district_code, school_code, demographic)`; `school_code` is structurally NULL.
- Metric units and derived quality checks: PASS — `num_students` is a count; the contract enforces non-negativity, the published-value floor of 10, complete 17-row district blocks, and district-only geography.
- Categorical enums: PASS — the 17 contract values exactly match manifest and parquet values.
- Detail levels and layout metadata: PASS — district-only, 13 year partitions, no empty state or school files.
- Foreign-key descriptors: PASS — all 252 district and all 17 demographic keys resolve; school keys are unpopulated.
- Schema hash/version consistency: PASS — contract version 3.0.0 and schema hash `12b4db534db42ba58a3efa248df57ac8c049ab7af5270b4fbc9691a4d1460195` match the current authored schema and BL/HH enum semantics.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest `2026-09-05T23:34:20.233319+00:00`; validation `2026-09-05T23:34:20.289792+00:00`; `passed: true` with 19 passes, 0 failures, 0 warnings.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all required checks passed.
- Validator warnings explained: N/A — none.
- §15b quality-check coverage (cross-column invariants authored): PASS — district-only nulling, exact 17-category blocks, enum closure, and suppression floor are enforced.

## Manifest Verification

- Files processed coverage: PASS — all and only the 13 documented CSVs appear once.
- Categorical and recode coverage: PASS — all raw columns `AUT, BL, D, DB, EBD, HH, MID, MoID, OHI, OI, PID, SDD, SI, SID, SLD, TBI, VI` map explicitly; `unmapped_count: 0`.
- Row-count reconciliation: PASS — 2,838 bronze district rows expand by exactly 17 to 48,246 gold rows; no rows are filtered or deduplicated.
- Metric stats sanity: PASS — `num_students` ranges 10-10,526 when published; 29,598 NULLs correspond to `*` cells, including every deaf-blind cell.

## Row and Join Accounting

- Bronze file/year disposition: PASS — each 2014-2026 file supplies its filename/preamble year and one district block.
- Filter accounting: N/A — no source rows are filtered.
- Join accounting: N/A — no transform join; post-write FK validation resolves all populated keys.
- Deduplication accounting: PASS — collision guard finds no duplicate natural keys; defensive dedup removes zero rows.
- Aggregation/unpivot accounting: PASS — each source district row is reshaped, not aggregated, into 17 category rows; raw and gold totals reconcile exactly.

## Reconciliation Checks

- Artifact freshness: PASS — current source inventory and checksums match profiling and manifest coverage.
- Contract freshness: PASS — current parquet schema and semantics match the transform-emitted ODCS contract; no legacy metadata dependency.
- Year coverage: PASS — continuous 2014-2026 coverage, with row counts from 3,417 to 4,029 as documented.
- Row preservation: PASS — a full in-memory replay from current bronze matched all 48,246 parquet rows and values exactly.
- Column coverage: PASS — filename year, district ID, all 17 disability columns, and count values have complete lineage; names and preamble fields are correctly excluded.
- Recode accuracy: PASS — notably `BL -> blind` and `HH -> hard_of_hearing`; no fallback values.
- Asian-family demographic recodes (§5b): N/A — this topic contains IDEA disability categories, not race categories.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): PASS — the source provides mutually exclusive primary exceptionality columns and no `all` rollup.
- Demographic collision aggregation before dedup (§5): N/A — the 17 source columns map one-to-one with no collisions.
- Fact-table column order (year -> geo -> demographic -> categoricals -> metrics, §1): PASS.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS.
- Canonical column vocabulary (§16): PASS — `num_students` and shared geography/demographic keys are canonical.
- Shared categorical utilities applied (§10a): N/A — no grade or subject column.
- Tidy long format (§9): PASS — disability categories are values, not metric columns.
- FK keys present in dimension tables (§13): PASS — 252/252 district keys and 17/17 demographic keys resolve.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — demographic is the sole key-metric grain contributor and joins to the disability category in the global dimension.
- Standards compliance (catch-all for §1-§16 items not enumerated above): PASS — IDs remain strings, counts are Int64, years Int32, suppressed values are NULL, and geography is correctly nulled.

## Spot Checks

### Check 1

- Bronze: 2014 district CSV, System ID 601, `AUT=14`, `BL=*`, `DB=*`.
- Transform path: `_read_bronze_csv` -> `_transform_file_frame` unpivot and explicit disability map.
- Gold: 2014/601 has `autism=14`, `blind=NULL`, `deaf_blind=NULL`.
- Result: MATCH

### Check 2

- Bronze: 2019 district CSV, System ID 7991893 (blank source name), `D=105`, `HH=39`, and other checked cells suppressed.
- Transform path: ID string preservation plus `D -> deaf`, `HH -> hard_of_hearing`; fact output drops the blank name without dropping the row.
- Gold: 2019/7991893 has `deaf=105`, `hard_of_hearing=39`, and suppressed checked categories NULL.
- Result: MATCH

### Check 3

- Bronze: 2026 district CSV, Gwinnett 667: `AUT=5384`, `BL=21`, `D=58`, `DB=*`, `HH=112`, `VI=37`.
- Transform path: 17-column unpivot, strict recode, numeric cast with `* -> NULL`.
- Gold: the six traced values are respectively 5,384, 21, 58, NULL, 112, and 37 under the correct canonical demographics.
- Result: MATCH

## Notes

- No prior Claude, Kimi, or Codex review report was consulted in forming these findings.

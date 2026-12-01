# Data Review: population_by_age

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: The complete 40-batch ACS inventory reconciles through verified 1:1 joins, two documented SDU exclusions per year, and a seven-row age-bracket reshape to 109,760 current gold rows; direct value, MOE, partition, and key checks found no transformation defect.

## Summary

- Review date: 2026-09-04
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all 40 profiled checksums pass; transform mtime `2026-08-04T13:31:33.622531+00:00` precedes manifest `2026-08-04T13:34:38.298900+00:00`, and passing validation at `2026-08-04T13:34:38.367710+00:00` is newer.

## Files Reviewed

- Transform: `src/etl/census/acs/population_by_age/transform.py`
- Contract: `contracts/census/population_by_age.odcs.yaml`
- Bronze files: all 40 `acs5_2020`–`acs5_2024` JSON batches, with direct earliest/latest and state/county/district/tract inspection
- Gold files: all 20 Parquet outputs for 2020–2024 and four detail levels
- Manifest: `data/gold/census/population_by_age/_transform_manifest.json`
- Validation report: `data/gold/census/population_by_age/_validation.json`
- Supporting docs: `data/bronze/census/acs/population_by_age/bronze-data-structure.md`, `src/etl/census/CLAUDE.md`, required ETL/review standards, `download.py`, and shared ACS helpers

## Contract Verification

- Schema/parquet column match: PASS — all 20 files match the seven contract columns in order and physical type.
- Column roles and grain: PASS — year, three mutually exclusive geography FKs, age bracket, count, and MOE are correctly classified; the natural key has zero duplicates across 109,760 rows.
- Metric units and derived quality checks: PASS — population estimate and its MOE use count semantics and non-negative guards; `population_count` is the single key metric.
- Categorical enums: PASS — manifest, contract, and actual gold agree on `18_24`, `25_44`, `45_64`, `5_17`, `65_plus`, `all`, and `under_5`.
- Detail levels and layout metadata: PASS — states/counties/districts/tracts, county default, year partitioning, and local/S3 path metadata match disk.
- Foreign-key descriptors: PASS — county, tract, and standard-district joins target the proper dimensions, and validator FK checks passed.
- Schema hash/version consistency: PASS — active version `1.0.0` and schema hash `44031e6060a33d4ed7c11c5bd524780c58d72ab1a39aa35fad4a12cfa2ffef31` describe the current Parquet shape.

## Validator Verification

- `_validation.json` fresh + passing: PASS — its timestamp follows the manifest and `passed` is true.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — schema, uniqueness, all six quality checks, canonical vocabulary, FK coverage, and geography nulling passed.
- Validator warnings explained: N/A — the null-spike check and every other validator check passed without warnings.
- §15b quality-check coverage (cross-column invariants authored): PASS — non-`all` brackets must sum exactly to `all`, and the one-geography-FK constraint protects cross-level shape.

## Manifest Verification

- Files processed coverage: PASS — actual and manifest inventories both contain the same 40 JSON files with correct per-file row counts.
- Categorical and recode coverage: PASS — all seven pinned source-cell lists are recorded with correct age semantics; `unmapped_count` is 0.
- Row-count reconciliation: PASS — per vintage, 3,138 merged geography observations minus two documented unmatched SDUs, multiplied by seven output brackets, equals 21,952; five years total 109,760, exactly matching Parquet.
- Metric stats sanity: PASS — population counts are non-negative (0–10,940,407); MOEs are non-negative where published, and all 1,495 gold MOE nulls trace to one or more of 1,521 controlled-estimate source sentinels.

## Row and Join Accounting

- Bronze file/year disposition: PASS — all five vintages and all four levels have both batches and a manifest disposition.
- Filter accounting: PASS — each year drops only Fort Stewart SDU `00003` and statewide remainder `99999`, which have no GCD standard-district key; all 10 exclusions are recorded.
- Join accounting: PASS — direct comparison of every b1/b2 key set and `NAME` found no mismatch; transform-side 1:1 validation and row-count assertions guard loss/multiplication. The standard SDU lookup is unique.
- Deduplication accounting: PASS — the natural-key collision guard passes and the explicit count tie-break removes no legitimate observations.
- Aggregation/unpivot accounting: PASS — each retained geography expands to seven rows. Six brackets are NULL-propagating sums of pinned male/female age cells; `all` is the published B01001 total. No cross-row aggregation is performed.

## Reconciliation Checks

- Artifact freshness: PASS — checksum, timestamp, inventory, manifest total, and Parquet layout checks agree.
- Contract freshness: PASS — current columns, types, enum, key metric, 2020–2024 availability, and quality rules match gold; no `_metadata.json` dependency.
- Year coverage: PASS — every 2020–2024 vintage has 21,952 rows: 7 state, 1,113 county, 1,260 district, and 19,572 tract rows.
- Row preservation: PASS — `(3,138 input geography rows - 2 documented SDUs) × 7 brackets × 5 years = 109,760`; actual and manifest totals match.
- Column coverage: PASS — all source fields classified as fact inputs have lineage; `NAME`, male/female subtotal cells, and raw geography components are valid exclusions, and every gold field derives from filename, geography components, pinned cells, or the SDU map.
- Recode accuracy: PASS — B01001 cell membership matches the stated age bounds and sums over sex without inventing a sex axis.
- Asian-family demographic recodes (§5b): N/A — no race/demographic field.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographic field.
- Demographic collision aggregation before dedup (§5): N/A — no demographic normalization.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — year, three geography FKs, age bracket, count, then MOE.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — all are absent from Parquet.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — the Census-specific count/MOE names are unambiguous and validator-approved.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — no grade, subject, or demographic column.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — one age bracket per row; the 94 raw estimate/MOE variables are collapsed, not retained as wide columns.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — all populated county, tract, and district FKs resolve according to validation.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — `population_count` is the headline metric, `age_bracket` is a filterable grain contributor with `all` total semantics, and each geography FK is correctly described.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — IDs preserve leading zeros, sentinel values become NULL before aggregation, MOE formulas remain Float64, and the table contains one count-estimate family.

## Spot Checks

### Check 1

- Bronze: `acs5_2024_counties_b1.json` + `_b2.json`, Appling County (`13/001`), `5_17` cells 661 + 763 + 450 + 711 + 480 + 329.
- Transform path: `merge_batches()` lines 188–221 and `transform_group()` lines 224–275; 1:1 merge then NULL-propagating cell sum/MOE calculation.
- Gold: `year=2024/counties.parquet`, `county_fips=13001`, `age_bracket=5_17`: `population_count=3394`, `population_count_moe=386.0310868310996`.
- Result: MATCH

### Check 2

- Bronze: `acs5_2020_states_b2.json`, Georgia, B01001_001E=`10516579`, B01001_001M=`-555555555`.
- Transform path: `_acs.null_sentinels()` masks the controlled MOE before the `all` row is selected directly at lines 242–266.
- Gold: `year=2020/states.parquet`, `age_bracket=all`: count 10,516,579, MOE NULL, and all geography FKs NULL.
- Result: MATCH

### Check 3

- Bronze: `acs5_2023_tracts_b1.json` + `_b2.json`, Fulton tract components `13/121/011100`, `65_plus` cells sum to 352.
- Transform path: shared geography assembly produces GEOID `13121011100`; `transform_group()` sums 12 pinned age cells and their squared MOEs.
- Gold: `year=2023/tracts.parquet`, `tract_geoid=13121011100`, `age_bracket=65_plus`: count 352, MOE `149.9333185119305`.
- Result: MATCH

### Check 4

- Bronze: `acs5_2024_counties_b2.json`, Appling County B01001_001E=`18493`, B01001_001M=`-555555555`.
- Transform path: sentinel masking preserves the estimate row and changes only the impossible annotation-coded MOE to NULL.
- Gold: `year=2024/counties.parquet`, `county_fips=13001`, `age_bracket=all`: count 18,493 and MOE NULL.
- Result: MATCH

## Notes

- Direct source scan found 1,521 sentinel cells: 1,455 published-total MOEs plus 66 controlled member-cell MOEs. Manifest masked-event counts total exactly 1,521; NULL propagation yields 1,495 output MOE nulls because multiple member sentinels can feed the same bracket.
- No prior Claude, Kimi, or Codex review was consulted.

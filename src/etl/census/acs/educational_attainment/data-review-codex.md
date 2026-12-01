# Data Review: educational_attainment

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: All 40 bronze batches reconcile through validated 1:1 joins and the six-bucket reshape to 94,080 current gold rows; direct row, formula, categorical, geography, and aggregate checks found no transformation defect.

## Summary

- Review date: 2026-09-04
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all 40 profiled bronze checksums pass; transform mtime `2026-08-04T13:31:39.903488+00:00` precedes manifest generation `2026-08-04T13:34:44.019577+00:00`, and validation at `2026-08-04T13:34:44.110134+00:00` is newer and passing.

## Files Reviewed

- Transform: `src/etl/census/acs/educational_attainment/transform.py`
- Contract: `contracts/census/educational_attainment.odcs.yaml`
- Bronze files: all 40 `acs5_2020`–`acs5_2024` JSON batches (four geography levels, two batches per level/year), including direct inspection of earliest/latest and state/county/district/tract examples
- Gold files: all 20 `year=2020`–`year=2024` Parquet files (`states`, `counties`, `districts`, `tracts`)
- Manifest: `data/gold/census/educational_attainment/_transform_manifest.json`
- Validation report: `data/gold/census/educational_attainment/_validation.json`
- Supporting docs: `data/bronze/census/acs/educational_attainment/bronze-data-structure.md`, `src/etl/census/CLAUDE.md`, the required ETL standards/review instructions, `download.py`, and shared ACS helpers in `src/etl/census/acs/_acs.py`

## Contract Verification

- Schema/parquet column match: PASS — every one of 20 files has the contract's 11 columns in order and the declared Int32/string/Float64/Int64 physical types.
- Column roles and grain: PASS — roles resolve to year, three mutually exclusive geography FKs, one categorical, and six metrics; the primary key is `year, county_fips, district_code, tract_geoid, attainment_level`, with zero duplicates in 94,080 rows.
- Metric units and derived quality checks: PASS — `attainment_rate` and its MOE are proportions; counts/MOEs use count semantics; the rate's numerator and denominator components are marked, and all unit-derived checks are present.
- Categorical enums: PASS — contract, manifest, and parquet all contain exactly `associate`, `bachelors`, `graduate`, `hs_grad`, `less_than_hs`, and `some_college`.
- Detail levels and layout metadata: PASS — four emitted file basenames, county default detail, `year` partition, local/S3 paths, and 2020–2024 availability agree with disk.
- Foreign-key descriptors: PASS — county, tract, and district descriptors target the correct dimensions; validation resolved all 159 counties, 2,796 tracts, and 180 standard districts.
- Schema hash/version consistency: PASS — active version `1.0.0`, schema hash `62385068845d564204537b99f2432acf35010365b1e06af23445d75da994826b`, and emitted schema agree with current gold.

## Validator Verification

- `_validation.json` fresh + passing: PASS — validation `2026-08-04T13:34:44.110134+00:00` follows manifest `2026-08-04T13:34:44.019577+00:00`; `passed` is true.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all checks passed, including 20-file schema equality, grain uniqueness, all 13 quality SQL checks, canonical vocabulary, and composite-aware FK checks.
- Validator warnings explained: N/A — no check has warning status and the null-spike check passed.
- §15b quality-check coverage (cross-column invariants authored): PASS — exact bucket-count partition, rates summing to one, rate/component reconciliation, subset bound, and one-geography-FK structural checks cover the material cross-column invariants.

## Manifest Verification

- Files processed coverage: PASS — the manifest inventory equals the actual 40 JSON files; each batch records its real 1/159/182/2,796 row count as appropriate.
- Categorical and recode coverage: PASS — all six pinned member-cell lists are recorded and map to the intended attainment buckets; `unmapped_count` is 0.
- Row-count reconciliation: PASS — each year reads 3,138 merged geography rows, explicitly drops the two documented Census-only SDUs (`00003`, `99999`), and produces `(3,138 - 2) × 6 = 18,816` rows; total gold is 94,080 and matches Parquet.
- Metric stats sanity: PASS — actual ranges and null counts match the manifest; rates are 0–0.88163, counts are non-negative, component-derived rates match exactly, and recorded ACS/derived-MOE masks explain nulls.

## Row and Join Accounting

- Bronze file/year disposition: PASS — every current batch participates in exactly one `(vintage, level)` group and all five vintages appear at all four levels.
- Filter accounting: PASS — only two district source rows per vintage are removed: Fort Stewart SDU `00003` and remainder code `99999`, both outside the GCD standard-district dimension and explicitly recorded (10 source rows total).
- Join accounting: PASS — each b1/b2 geography join validates 1:1 and asserts equal row counts and `NAME`; direct checks found equal side counts. The 180-row standard SDU lookup is unique, preserves 182 input rows before the documented two-row filter, and cannot multiply rows.
- Deduplication accounting: PASS — the collision guard reports a naturally unique input; dedup uses the explicit count tie-break but removes no legitimate observations.
- Aggregation/unpivot accounting: PASS — each retained geography row expands to exactly six bucket rows. Bucket count is a NULL-propagating sum of its pinned estimate cells, bucket MOE is square-root-sum-of-squares, and rate is bucket count/universe; no multiple bronze observations collapse except the documented within-row cell aggregation.

## Reconciliation Checks

- Artifact freshness: PASS — checksum inventory, transform/manifest timestamps, validation timestamp, manifest totals, and Parquet layout are mutually current.
- Contract freshness: PASS — contract columns, quality SQL, categorical enum, 2020–2024 year coverage, four detail levels, and gold schema agree; no `_metadata.json` dependency exists.
- Year coverage: PASS — 2020–2024 each has 18,816 rows: 6 state, 954 county, 1,080 district, and 16,776 tract rows.
- Row preservation: PASS — the complete ledger is 15,690 pre-filter merged geography observations across five years, 10 explicit SDU exclusions, then six output buckets per retained observation = 94,080 rows.
- Column coverage: PASS — every structure-doc `fact_key`, `fact_categorical`, and `fact_metric` has traced lineage; `NAME` and raw geography components are valid dimension/not-in-gold exclusions, and every gold value derives from pinned cells, filename vintage, geography components, or the documented SDU map.
- Recode accuracy: PASS — the six cell-group definitions match B15003 semantics, including GED/alternative credentials in `hs_grad` and master's/professional/doctorate in `graduate`.
- Asian-family demographic recodes (§5b): N/A — this table has no race/demographic axis.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographic column.
- Demographic collision aggregation before dedup (§5): N/A — no demographic normalization or collisions.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — `year`, three geography FKs, `attainment_level`, then six metrics.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — none is present in Parquet; `detail_level` is encoded by filename and `NAME` remains outside the fact table.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — names are canonical and descriptive for this Census measure family.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — no grade, subject, or demographic field.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — one attainment bucket per row; raw B15003 cells do not survive as wide gold columns.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — validation and direct lookup checks confirm all populated county, tract, and standard-district keys resolve.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — one headline proportion, `attainment_level` as the sole categorical disaggregation, and three mutually exclusive FK paths are correctly described.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — sentinel values are NULLed before sums, IDs retain leading zeros, estimates/MOEs retain proper types, and the table contains one coherent measure family.

## Spot Checks

### Check 1

- Bronze: `acs5_2024_counties_b1.json` + `_b2.json`, Appling County (`state=13`, `county=001`), `graduate` cells 504 + 93 + 53, universe 12,596.
- Transform path: `merge_batches()` and `transform_group()` lines 278–381; 1:1 merge, pinned bucket sum, MOE sum, and count/universe division.
- Gold: `year=2024/counties.parquet`, `county_fips=13001`, `graduate`: count 650, universe 12,596, rate `0.051603683709114`, MOE `0.017167585621374725`.
- Result: MATCH

### Check 2

- Bronze: `acs5_2020_states_b1.json` + `_b2.json`, Georgia, `less_than_hs` cells sum to 848,653; B15003_001E is 6,996,425.
- Transform path: `transform_group()` lines 322–373; numeric cast/sentinel gate, 15-cell aggregation, and derived rate/MOE.
- Gold: `year=2020/states.parquet`, `less_than_hs`: count 848,653, universe 6,996,425, rate `0.12129809152531472`, with all geography FKs NULL.
- Result: MATCH

### Check 3

- Bronze: `acs5_2023_tracts_b1.json` + `_b2.json`, Census Tract 111 in Fulton County (`13/121/011100`), graduate cells 255 + 54 + 77, universe 2,146.
- Transform path: `assemble_geography()` constructs GEOID `13121011100`; `transform_group()` sums the cells and divides by the universe.
- Gold: `year=2023/tracts.parquet`, `tract_geoid=13121011100`, `graduate`: count 386, universe 2,146, rate `0.1798695246971109`.
- Result: MATCH

### Check 4

- Bronze: 2022–2024 county and district b1 files each contain B15003_001M `-555555555` for Clarke; each paired estimate is valid.
- Transform path: `_acs.null_sentinels()` runs before bucket construction; the universe-MOE NULL propagates into derived rate MOE without removing the row.
- Gold: 36 repeated bucket cells have NULL `num_adults_25_plus_moe` (2 geographies × 3 years × 6 buckets), while their counts/rates and rows remain present.
- Result: MATCH

## Needs Follow-up

- The bronze structure report's suppression section says the controlled-estimate sentinel occurs only on one Clarke County row per vintage; the actual files also contain the same sentinel on the Clarke County School District row in 2022–2024. The transform and manifest handle all six source cells correctly, so this documentation discrepancy is not a transform fix.

## Notes

- The manifest records the six controlled-estimate masks as one county plus one district event in each of 2022–2024, and separately records one degenerate tract-level `attainment_rate_moe` mask in 2023; actual null counts and retained rows reconcile.
- No prior Claude, Kimi, or Codex review was consulted.

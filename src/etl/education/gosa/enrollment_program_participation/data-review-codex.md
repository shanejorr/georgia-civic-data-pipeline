# Data Review: enrollment_program_participation

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: The 2025 refresh preserves all 2,532 source entity rows as 22,788 program rows; independent source-to-gold comparisons found no missing keys or metric mismatches in 2025 or any earlier covered year.

## Summary

- Review date: 2026-10-24 (America/New_York)
- Review mode: Contract-and-manifest-first
- Scope: shared bronze -> `transform.py` and shared reader -> contract -> validator -> gold accuracy, prioritizing 2025
- Artifact freshness: FRESH — all 22 bronze files match source-profile SHA-256 values; source and transform code predate manifest generation (2026-10-25 01:51:09 UTC), and validation passed afterward (01:52:09 UTC).

## Files Reviewed

- Transform: `src/etl/education/gosa/enrollment_program_participation/transform.py`
- Shared reader: `src/etl/education/gosa/_enrollment_subgroup_programs_shared.py`
- Contract: `contracts/education/enrollment_program_participation.odcs.yaml`
- Bronze files: all 22 in `data/bronze/education/gosa/enrollment_by_subgroup_programs/` inventoried and checksum-verified; actual 2010, 2011, 2012, 2019, 2022, 2023, 2024, and 2025 files inspected; all 2011-2025 files independently reconciled
- Gold files: all 45 Parquet files under `data/gold/education/enrollment_program_participation/year=2011` through `year=2025`
- Manifest: `data/gold/education/enrollment_program_participation/_transform_manifest.json`
- Validation report: `data/gold/education/enrollment_program_participation/_validation.json`
- Supporting docs: shared bronze `bronze-data-structure.md`, contract creation and Codex report contracts, education and cleaning standards. Prior review reports were not consulted.

## Contract Verification

- Schema/parquet column match: PASS — all 45 files have `year, district_code, school_code, program, num_students, participation_rate` in contract order and matching types.
- Column roles and grain: PASS — year, district and composite school FKs, program categorical, two metrics; natural key `(year, district_code, school_code, program)` with NULL geography at aggregate levels. No duplicate gold key.
- Metric units and derived quality checks: PASS — `num_students` is a nonnegative count and `participation_rate` a proportion on `[0,1]`; both range checks and seven authored structural checks are present and pass. The count is marked as the rate numerator.
- Categorical enums: PASS — contract, manifest, and gold have the same nine program codes; `unmapped_count=0`.
- Detail levels and layout metadata: PASS — schools, districts, states; one file of each per year; partition and path template agree with disk.
- Foreign-key descriptors: PASS — district FK and school FK with `(district_code, school_code)` target; validator resolved both against current dimensions.
- Schema hash/version consistency: PASS — version `1.1.0`; schema hash `0c3a1c756de1011f75889dced2a657ce3a06e5f308d031414aa3674f1d31b4da` is unchanged from the pre-refresh contract. Year range and available years extend to 2025 without a schema change.

## Validator Verification

- `_validation.json` fresh + passing: PASS — `passed: true`; timestamp 2026-10-25 01:52:09 UTC follows manifest generation at 01:51:09 UTC.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 23 passes, no failures; all 11 contract SQL checks pass.
- Validator warnings explained: PASS — eight null-rate warnings reflect count suppression starting in 2021 and rate suppression starting in 2023. The 2025 source has 10,234 `TFS` program cells and 13,178 blank program cells across 18 program columns, matching 11,706 NULLs in each gold metric.
- §15b quality-check coverage (cross-column invariants authored): PASS — checks enforce nine programs per entity, count/rate co-null outside documented exceptions, historical masks, zero-publishing eras, and aggregate count not below a child count.

## Manifest Verification

- Files processed coverage: PASS — the 15 program-bearing 2011-2025 files appear. Seven 2004-2010 files are intentionally skipped; the actual 2010 file has no program columns. The 2025 file is recorded as `era_c_2023_2025`, 2,532 rows, 38 columns, matching source.
- Categorical and recode coverage: PASS — nine wide count-column names map one-to-one to nine program values, with no fallback. The source includes all nine count/rate pairs, including `ENROLL_PERCENT_EIP_K_5`.
- Row-count reconciliation: PASS — manifest and actual files contain 37,442 bronze and 336,978 gold rows, exactly 9:1 in every year, zero filtered and no read-loss events. In 2025, 2,323 school + 208 district + 1 state source rows become 20,907 + 1,872 + 9 gold rows. Two 2022 charter aggregates are recorded as reclassified.
- Metric stats sanity: PASS — 2025 has 11,082 non-NULL counts and rates each; counts range 10-313,088 and rates 0.002-1.0. No unexpected zero, negative count, out-of-range rate, or 2025 mask. Historical manifest masks record 5,012 pre-2013 special-ed-Pre-K rates and 4,938 2011/2019 alternative-program counts.

## Row and Join Accounting

- Bronze file/year disposition: PASS — every 2011-2025 entity row maps to nine program rows; 2004-2010 have no program observations. All 2025 source rows say `LONG_SCHOOL_YEAR=2024-25`.
- Filter accounting: PASS — no covered source row is filtered. Nineteen 2025 DJJ entities with every program cell unpublished still contribute 171 gold rows with both metrics NULL. Thirty-one 2025 entities total have nine all-NULL program rows after blank/TFS conversion.
- Join accounting: N/A — neither transform nor shared reader joins source rows. Separate FK validation confirms dimension membership, including composite school keys.
- Deduplication accounting: PASS — zero duplicate entity keys in every covered bronze year, including 2025; zero duplicate long keys; dedup removes no rows.
- Aggregation/unpivot accounting: PASS — nine one-to-one column-pair selections per entity are concatenated. No source rows collapse, so no aggregate or weighted-average formula exists to recompute. Rate arithmetic is only source percentage divided by 100. Full, independent source-to-gold joins found zero key, count, or rate mismatches in all 15 years after the documented masks and 2022 reclassification.

## Reconciliation Checks

- Artifact freshness: PASS — all 22 source checksums match the profile; source inventory, manifest, and output agree.
- Contract freshness: PASS — current contract matches gold and authored schema; no legacy metadata dependency.
- Year coverage: PASS — exactly 2011-2025 in gold and manifest.
- Row preservation: PASS — all 37,442 covered source entity rows appear nine times, including all 2025 state, district, and school rows.
- Column coverage: PASS — source year/geography feed keys; each of nine source count/rate pairs feeds its program row. Names, grades, demographic shares, and report name are outside this derived fact family.
- Recode accuracy: PASS — nine program labels are one-to-one with source pairs; 2025 `TFS` and blank cells become NULL, with no other unparseable nonnumeric program values.
- Asian-family demographic recodes (§5b): N/A — source race fields feed the sibling topic, not this program fact.
- Demographic mutual exclusivity (§5a): N/A — no demographic rows.
- Demographic collision aggregation before dedup (§5): N/A — no demographic recode.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — actual Parquet order is year, district, school, program, count, rate.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS.
- Canonical column vocabulary (§16): PASS — program participation uses `num_students`, `participation_rate`, and `program`.
- Shared categorical utilities applied (§10a): N/A — no `grade_level` or academic `subject` field.
- Tidy long format (§9): PASS — programs are row values, not nine gold column pairs.
- FK keys present in dimension tables (§13): PASS — validator found no unmatched district or composite school key.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — contract declares program enum, natural grain, and both FK descriptors consistently with served rows.
- Standards compliance (remaining §1–§16 items): PASS — IDs retain string padding, aggregate geography is NULLed, types and scale are correct, suppression markers do not survive, and only nonempty year/detail files are written.

## Spot Checks

### Check 1: 2025 state count and scale

- Bronze: `enrollment_by_subgroup_programs_2025.csv`, State/ALL/ALL, gifted count 224,038 and rate 13.2.
- Transform path: shared reader lines 700-725 and `_unpivot_program_pairs()` lines 207-219.
- Gold: `year=2025/states.parquet`, gifted count 224,038 and rate 0.132.
- Result: MATCH — preserved count and rate divided by 100.

### Check 2: 2025 school row

- Bronze: 2025 file, district 601/school 0103, gifted 63 and 6.2; ESOL 27 and 2.6.
- Transform path: shared key normalization and scaling, then nine-pair unpivot.
- Gold: `year=2025/schools.parquet`, 601/0103, gifted 63/0.062 and ESOL 27/0.026.
- Result: MATCH — separate long rows preserve both source pairs and the school key.

### Check 3: 2025 unpublished and suppressed cells

- Bronze: 2025 file, 891/1898 Aaron Cohn Regional Youth Detention Center has blank gifted cells and `GRADES_SERVED_DESC=N/A`; district 728/ALL has `TFS` in both gifted cells.
- Transform path: shared reader and numeric casts produce NULL; unpivot retains each entity/program row.
- Gold: 891/1898 in `schools.parquet` and 728 in `districts.parquet` each have a gifted row with both metrics NULL.
- Result: MATCH — neither row is dropped or fabricated as zero.

### Check 4: Historical count mask

- Bronze: 2011 state alternative-program count 1,533,435 and rate 1.1; 2019 count 1,602,163 and rate 0.8.
- Transform path: `_null_alt_programs_count_publishing_error()` lines 328-362.
- Gold: both state counts NULL; rates 0.011 and 0.008.
- Result: MATCH — documented publisher-error counts are masked while rates survive.

### Check 5: Historical rate mask

- Bronze: 2012 state special-ed-Pre-K count 9,185 and rate 20.3.
- Transform path: `_null_pre_2013_special_ed_pk_rates()` lines 252-276.
- Gold: `year=2012/states.parquet`, count 9,185 and rate NULL.
- Result: MATCH — documented denominator problem is isolated to the rate.

### Check 6: 2022 aggregate reclassification

- Bronze: 2022 file has two `School`-labeled `INSTN_NUMBER=ALL` rows for districts 7830627 and 7830636, with no corresponding `District`-labeled rows.
- Transform path: shared reader lines 676-705 reclassifies them before unpivot; manifest records two.
- Gold: district 7830627 has nine program rows, including gifted with both metrics NULL; no school row with NULL school code was added.
- Result: MATCH — source aggregate rows are retained at district level.

## Notes

- This read-only review changed no transform, bronze, gold, contract, or validation artifact.
- No pre-refresh Parquet snapshot is present to independently verify the claim that revised 2024 bronze yields byte-identical 2024 gold. The current 2024 source-to-gold key and value comparison found zero differences.
- `topic-status.yaml` still holds the pre-refresh approved gold hash. Refreshing that approval baseline is a separate workflow step after review, not a transform accuracy fix.

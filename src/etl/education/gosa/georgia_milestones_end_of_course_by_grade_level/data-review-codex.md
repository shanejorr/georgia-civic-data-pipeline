# Data Review: georgia_milestones_end_of_course_by_grade_level

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: The 2025 refresh preserves every source row and metric, including suppressed counts and the new `Unknown` subgroup; the contract and validation output match current gold data.

## Summary

- Review date: 2026-10-24 (America/New_York)
- Review mode: Contract-and-manifest-first, with an independent full-row reconciliation for all ten years and detailed 2025 checks.
- Scope: bronze -> `transform.py` -> contract -> validator -> gold accuracy.
- Artifact freshness: FRESH — all ten bronze SHA-256 checksums match `bronze-data-structure.md`. The 2025 source predates the current transform, manifest, contract, and validation output. Manifest: 2026-10-25 02:49:21 UTC; passing validation: 02:56:11 UTC.

## Files Reviewed

- Transform: `src/etl/education/gosa/georgia_milestones_end_of_course_by_grade_level/transform.py`
- Contract: `contracts/education/georgia_milestones_end_of_course_by_grade_level.odcs.yaml`
- Bronze files: all ten `georgia_milestones_end_of_course_eoc_assessment_by_grade_YYYY.csv` files in `data/bronze/education/gosa/georgia_milestones_end_of_course_by_grade_level/`, years 2015–2019 and 2021–2025.
- Gold files: all 30 Parquet files (schools, districts, states for each source year) under `data/gold/education/georgia_milestones_end_of_course_by_grade_level/`.
- Manifest: `data/gold/education/georgia_milestones_end_of_course_by_grade_level/_transform_manifest.json`
- Validation report: `data/gold/education/georgia_milestones_end_of_course_by_grade_level/_validation.json`
- Supporting docs: `docs/codex-review-contract.md`, `docs/contract-creation.md`, the data-cleaning and pipeline skills, `src/etl/education/CLAUDE.md`, and this topic's `bronze-data-structure.md`. Prior review reports were not consulted.

## Contract Verification

- Schema/parquet column match: PASS — the 17 contract properties match the ordered columns and types of all 30 Parquet files. The 2025 files use `Int32` year, string keys/categories, `Int64` counts, and `Float64` proportions.
- Column roles and grain: PASS — year, district and composite school FKs, demographic FK, grade and subject categoricals, and eleven metrics match the transform declaration. Natural key is year × nullable geography × demographic × grade × subject; no duplicate key exists in bronze or gold.
- Metric units and derived quality checks: PASS — five counts have `count`; six shares have `proportion`. Derived range checks and authored cross-column checks are SQL. `pct_proficient_learner_or_above` is the single key metric, with `num_tested` its denominator component.
- Categorical enums: PASS — actual gold values equal contract enums and manifest sets: 23 demographics (including 2025 `race_unknown`), six grades (`07`–`12`), and eleven courses across the full history. The 2025 source has four courses and 22 subgroup labels.
- Detail levels and layout metadata: PASS — ten year partitions each contain nonempty `schools.parquet`, `districts.parquet`, and `states.parquet`; 2020 is absent. Path template, partition column, detail levels, and 2015–2025 range agree.
- Foreign-key descriptors: PASS — district, composite `(district_code, school_code)`, and demographic targets agree with dimension contracts and observed keys.
- Schema hash/version consistency: PASS — contract version 1.2.0 follows committed 1.1.0 for the additive `race_unknown` enum; current `schema_hash` is `3dc8d61a284dbb7ec8b9910959b0c7860acfab1e87eeebd5a0e7475d1a503b2b`. Contract, current transform, and Parquet schema agree. No legacy metadata artifact is used.

## Validator Verification

- `_validation.json` fresh + passing: PASS — `passed: true`, 23 passes, zero failures, one warning; its timestamp follows the manifest by about seven minutes.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all pass, including `contract_parquet_schema` for 30 files, `grain_uniqueness`, `contract_quality_sql`, `foreign_keys`, and `canonical_vocabulary`.
- Validator warnings explained: PASS — the one `null_rate_spikes` warning covers count fields in 2024–2025. In 2025 bronze, `NUM_TESTED_CNT` has 67,480 `TFS` cells (52.0%); gold has exactly 67,480 `num_tested` NULLs. All four source shares have zero `TFS` cells and gold has zero share NULLs, matching the newer publisher suppression pattern.
- §15b quality-check coverage (cross-column invariants authored): PASS — contract checks published share/count ratios, suppression-era co-null behavior, count upper bounds, share-sum rounding upper bound, cumulative formulas, and course year ranges. Equality of four-band counts would incorrectly fail some source years, so the upper bound is appropriate.

## Manifest Verification

- Files processed coverage: PASS — exactly the ten current source CSV files occur in `files_processed`, including 2025 with 129,830 rows, 18 columns, and `era_2_2024_2025`. Each CSV has one header plus its manifest row count; no read-loss event appears. The 2025 `#ASSMT_CD` is uniformly `EOC_by_GRADE`, and `LONG_SCHOOL_YEAR` is uniformly `2024-25`.
- Categorical and recode coverage: PASS — actual source distinct values match manifest `bronze_values_seen`; every `unmapped_count` is zero. The 2025 `Unknown` label occurs 24 times and maps to 24 `race_unknown` gold rows. Every year has separate Asian and Native Hawaiian/Pacific Islander source rows and gold retains separate `asian` and `pacific_islander` values.
- Row-count reconciliation: PASS — 1,036,059 bronze rows equal 1,036,059 gold rows, with zero filtered rows and expansion factor 1.0 each year. Independent source-key/gold-key anti-joins found zero missing and zero extra rows each year.
- Metric stats sanity: PASS — 2025 `num_tested` has 62,350 nonnull and 67,480 NULL cells, matching bronze; all six 2025 shares lie in [0, 1]. Manifest 2025 min/max and NULL counts agree with gold. Independent comparison found zero mismatches in five counts and six shares across all ten years, using a 1e-10 floating tolerance.

## Row and Join Accounting

| Year | Bronze rows | Gold rows | State | District | School |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2015 | 107,393 | 107,393 | 651 | 34,145 | 72,597 |
| 2016 | 117,307 | 117,307 | 821 | 37,353 | 79,133 |
| 2017 | 118,950 | 118,950 | 837 | 37,602 | 80,511 |
| 2018 | 119,650 | 119,650 | 833 | 37,772 | 81,045 |
| 2019 | 119,611 | 119,611 | 836 | 37,580 | 81,195 |
| 2021 | 53,855 | 53,855 | 529 | 18,265 | 35,061 |
| 2022 | 64,443 | 64,443 | 460 | 20,198 | 43,785 |
| 2023 | 66,273 | 66,273 | 456 | 20,455 | 45,362 |
| 2024 | 138,747 | 138,747 | 570 | 40,651 | 97,526 |
| **2025** | **129,830** | **129,830** | **427** | **37,909** | **91,494** |

- Bronze file/year disposition: PASS — all CSV files feed one corresponding year; filename year agrees with source school-year value, and every source row is accounted for. The Era 2 assessment code and name columns are valid nonfact exclusions.
- Filter accounting: N/A — no row filter is applied; manifest `total_filtered` is zero. A negative disposition trace is not applicable.
- Join accounting: N/A for transformation — it performs no join. Independent 2025 checks found zero unmatched keys against districts, composite schools, and demographics dimensions; dimension keys are unique.
- Deduplication accounting: PASS — zero duplicate natural-key groups in every source and gold year. Collision guard and deduplication safety step remove zero rows.
- Aggregation/unpivot accounting: N/A — source is already one row per entity × grade × demographic × course. No rows collapse or expand. The two cumulative shares are column formulas checked below; no collapsed-row recomputation is applicable.

## Reconciliation Checks

- Artifact freshness: PASS — checksums, source inventory, manifest rows, output partitions, and artifact timestamps agree.
- Contract freshness: PASS — the 2025 enum, year range, 1.2.0 version, schema, and quality checks reflect current gold and transform output.
- Year coverage: PASS — 2015–2019 and 2021–2025; 2020 has no source or gold partition.
- Row preservation: PASS — exact source/gold row counts, detail-level counts, key sets, and zero duplicates in all ten years.
- Column coverage: PASS — `SCHOOL_DISTRCT_CD`/`INSTN_NUMBER` become geography FKs; `ACDMC_LVL`, `SUBGROUP_NAME`, and `TEST_CMPNT_TYP_NM` become grade, demographic, and subject; all nine published metrics become five counts and four base shares; two cumulative shares derive from those base shares. Source names, school-year text, and assessment code are valid nonfact exclusions.
- Recode accuracy: PASS — all 23 demographic aliases, nine observed grade spellings, and eleven course labels are mapped; 2025 contributes the existing four course labels plus `Unknown`.
- Asian-family demographic recodes (§5b): PASS — every source year publishes separate `Asian` and `Native Hawaiian or Other Pacific Islander` rows; gold preserves the split keys.
- Demographic mutual exclusivity (§5a): PASS — no `asian_pacific_islander` rollup is published beside the split values, and no other synthesized subgroup rollup is introduced. `all` is the sole total lane.
- Demographic collision aggregation before dedup (§5): N/A — observed source labels map to distinct canonical keys within each year; duplicate-key check found zero collisions.
- Fact-table column order (§1): PASS — year, district, school, demographic, grade, subject, then metrics in all Parquet files.
- Forbidden columns absent (§11/§12): PASS — no `topic`, `detail_level`, name, or Census crosswalk field appears in fact Parquet.
- Canonical column vocabulary (§16): PASS — `num_tested`, zero-padded `grade_level`, academic `subject`, learner-band `num_`/`pct_` columns, and `_or_above` cumulatives.
- Shared categorical utilities applied (§10a): PASS — transform uses `normalize_grade_column` and `apply_subject_normalization` and records effective recodes in manifest.
- Tidy long format (§9): PASS — grade, demographic, and course are row values, not pivoted column names.
- FK keys present in dimension tables (§13): PASS — 2025 has 208 distinct nonnull districts, 901 composite school keys, and 22 demographics; zero unmatched values in each, including composite school FK.
- Contract-driven API semantics: PASS — contract exposes grade/subject categorical filters, composite school join, year-specific available values, and correct key metric.
- Standards compliance: PASS — types, geography nulling, suppression to NULL, percentage scaling, and year-partitioned output agree with applicable standards.

## Spot Checks

### Check 1: 2025 state numeric row and cumulative formula

- Bronze: 2025 CSV, `(ALL, ALL, grade 07, All Students, Algebra: Concepts and Connections)` has `NUM_TESTED_CNT=1045`, band counts `14+18+111+902=1045`, and shares `1.3, 1.7, 10.6, 86.3` on the 0–100 scale.
- Transform path: `transform_file` verifies Era 2 constant; `_derive_keys` nulls aggregate geography; `_normalize_categoricals` maps subgroup, grade, and course; `_cast_metrics` scales shares and computes cumulatives.
- Gold: `year=2025/states.parquet` has tested 1045, same four counts, shares `0.013, 0.017, 0.106, 0.863`, developing-or-above `0.986`, and proficient-or-above `0.969` (`0.106+0.863`).
- Result: MATCH — one preserved row; formulas and scale agree.

### Check 2: 2025 new subgroup with suppressed counts

- Bronze: 2025 CSV, `(ALL, ALL, grade 09, Unknown, Biology)` has `TFS` in all five counts and shares `0, 0, 0, 100`.
- Transform path: shared demographic alias `UNKNOWN -> race_unknown`; count casts turn `TFS` into NULL; published shares are divided by 100 and retained.
- Gold: `year=2025/states.parquet` has `demographic=race_unknown`, NULL counts, shares `0, 0, 0, 1`, and both cumulative shares `1`. All 24 `Unknown` source rows have corresponding gold rows.
- Result: MATCH — source signal is preserved without inventing a tested count.

### Check 3: 2024 suppressed count with published shares

- Bronze: 2024 CSV, district `601`, school `ALL`, grade `09`, All Students, Biology: all five counts `TFS`; shares `40, 60, 0, 0`.
- Transform path: `_cast_metrics` nulls counts, scales four source percentages, and derives cumulatives; district aggregate geography nulls school key.
- Gold: `year=2024/districts.parquet` has all counts NULL, shares `0.4, 0.6, 0, 0`, developing-or-above `0.6`, and proficient-or-above `0`.
- Result: MATCH — verifies the newer source era's suppression behavior.

### Check 4: 2015 grade normalization and a suppressed band

- Bronze: 2015 CSV, `(ALL, ALL, grade 7, All Students, Biology)` has tested `37`, `BEGIN_CNT=TFS`, other counts `11, 22, 3`, and shares `2.7, 29.7, 59.5, 8.1`.
- Transform path: grade normalization maps `7 -> 07`; suppressed band becomes NULL; source percentages scale by 100.
- Gold: `year=2015/states.parquet` has grade `07`, tested `37`, beginning count NULL, other counts `11, 22, 3`, shares `0.027, 0.297, 0.595, 0.081`, and proficient-or-above `0.676`.
- Result: MATCH — confirms earlier schema era and suppression path.

## Needs Follow-up

- The 2025 CSV labels the 24 new rows only `Unknown`, without explicitly naming the demographic axis. Mapping to `race_unknown` is strongly supported by separate named race rows and the state-level race-count gap where `Unknown` appears (grade 09 Biology: 66,606 tested versus 66,604 reported in named race counts; gender and economic pairs both total 66,606), but a publisher data dictionary would remove the remaining semantic inference. Row and metric preservation do not depend on it.

## Notes

- The source publishes separate state, district, and school aggregates. They are preserved as separate rows and should not be summed together.
- No transformation join, filter, unpivot, or row aggregation is present. The independent reconciliation compared each year's source-derived key and all eleven source/derived metric values with current gold rows, not only sample rows.

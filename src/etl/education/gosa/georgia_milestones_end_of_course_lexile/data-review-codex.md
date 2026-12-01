# Data Review: georgia_milestones_end_of_course_lexile

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: The 2025 refresh preserves every source row, key, and published metric; the full 2015–2025 bronze-to-gold comparison found no mismatches.

## Summary

- Review date: 2026-10-25
- Review mode: Contract-and-manifest-first, prioritizing school year 2024-25 (`year=2025`).
- Scope: bronze → `transform.py` → contract → validator → gold accuracy review.
- Artifact freshness: FRESH — all 10 CSV checksums match the current bronze structure report. The manifest was generated at 2026-10-25 14:38:25 UTC and passing validation followed at 14:40:31 UTC. The contract and three 2025 parquet files were written with the manifest.

## Files Reviewed

- Transform: `src/etl/education/gosa/georgia_milestones_end_of_course_lexile/transform.py`
- Contract: `contracts/education/georgia_milestones_end_of_course_lexile.odcs.yaml`
- Bronze files: all 10 `georgia_milestones_end_of_course_eoc_lexile_scores_YYYY.csv` files for 2015–2019 and 2021–2025; 2025 inspected in detail.
- Gold files: all 30 `year=YYYY/{states,districts,schools}.parquet` files under `data/gold/education/georgia_milestones_end_of_course_lexile/`.
- Manifest: `data/gold/education/georgia_milestones_end_of_course_lexile/_transform_manifest.json`
- Validation report: `data/gold/education/georgia_milestones_end_of_course_lexile/_validation.json`
- Supporting docs/code: this topic's `bronze-data-structure.md`, `docs/codex-review-contract.md`, `docs/contract-creation.md`, education ETL guidance, data-cleaning standards, `src/utils/readers.py`, and `src/utils/transformers.py`.

## Contract Verification

- Schema/parquet column match: PASS — the same nine columns, in the same order and types, appear in the contract and every parquet file. `year` is Int32; counts are Int64; `avg_lexile_score` is Float64; codes and `subject` are strings.
- Column roles and grain: PASS — `(year, district_code, school_code, subject)` is unique; geography is null at aggregate levels. `avg_lexile_score` is the one key metric, and `num_with_lexile` is its denominator component.
- Metric units and derived quality checks: PASS — four counts and one bounded score, with nonnegative count and 0–2000 score checks. The authored cross-column/subject checks match the source relationships; there are 14 SQL checks in total. Published `NO_LEXILE_SCORE` is retained rather than forced to equal `TOTAL_STUDENTS_TESTED − STUDENTS_WITH_LEXILE`.
- Categorical enums: PASS — `subject` has exactly the two observed course values; only American Literature appears in 2025.
- Detail levels and layout metadata: PASS — `schools`, `districts`, and `states`, partitioned by year, with no 2020 partition. `year_range` is 2015–2025 and `available_years` lists the 10 source years.
- Foreign-key descriptors: PASS — district code joins to `districts`; school code joins to `schools` on the composite `(district_code, school_code)` key.
- Schema hash/version consistency: PASS — contract version 1.1.0 and schema hash `91988a21c74436d9a28b26a926ea0b21fb149ac023b7482cdca1d4d78790f691` are unchanged by this data-only year addition. The transform authors version 1.1.0 and the current contract reflects its 2025 coverage.

## Validator Verification

- `_validation.json` fresh + passing: PASS — timestamp 2026-10-25 14:40:31 UTC is after manifest generation; `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all reported checks pass, including all 30 parquet schemas, unique grain, 14 quality SQL checks, canonical vocabulary, and composite school FK. Validator reports 208 district keys and 770 school keys resolving across the topic.
- Validator warnings explained: N/A — no warning-status checks; null-rate spikes passed.
- §15b quality-check coverage (cross-column invariants authored): PASS — tested/with-Lexile, tested/without-Lexile, and with-Lexile/midpoint subset checks; average/with-Lexile co-reporting; one-way missingness checks; and retired ninth-grade course check are authored. A partition-sum check would be false for source data: 2025 state `134398 − 134355 = 43`, whereas `NO_LEXILE_SCORE = 84`.

## Manifest Verification

- Files processed coverage: PASS — all 10 actual CSVs, each with the correct year, 12 source columns, and row count. No `read_loss` events or ignored source files.
- Categorical and recode coverage: PASS — actual bronze distincts are the three declared detail labels and two declared subjects; manifest `unmapped_count` is zero for both, and produced subjects match the contract enum.
- Row-count reconciliation: PASS — manifest total bronze and gold both equal 10,764. The 2025 file has 682 bronze and 682 gold rows, with `filtered=0` and expansion factor 1.0.
- Metric stats sanity: PASS — all five 2025 gold non-null counts, null counts, minima, maxima, and means recompute to the manifest values. For example, `avg_lexile_score` has 651 numeric and 31 null rows, range 747.0–1648.3, mean 1270.2751. The 2024 statistics were also recomputed and match.

## Row and Join Accounting

| Year | Bronze | State | District | School | Gold | Missing/extra keys | Metric mismatches |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2015 | 1,422 | 2 | 386 | 1,034 | 1,422 | 0 / 0 | 0 |
| 2016 | 1,442 | 2 | 385 | 1,055 | 1,442 | 0 / 0 | 0 |
| 2017 | 1,467 | 2 | 385 | 1,080 | 1,467 | 0 / 0 | 0 |
| 2018 | 1,477 | 2 | 385 | 1,090 | 1,477 | 0 / 0 | 0 |
| 2019 | 1,489 | 2 | 385 | 1,102 | 1,489 | 0 / 0 | 0 |
| 2021 | 747 | 2 | 222 | 523 | 747 | 0 / 0 | 0 |
| 2022 | 678 | 1 | 194 | 483 | 678 | 0 / 0 | 0 |
| 2023 | 679 | 1 | 195 | 483 | 679 | 0 / 0 | 0 |
| 2024 | 681 | 1 | 195 | 485 | 681 | 0 / 0 | 0 |
| **2025** | **682** | **1** | **196** | **485** | **682** | **0 / 0** | **0** |

- Bronze file/year disposition: PASS — every CSV row has one gold row in the matching year and detail-level file. The accounting compared all five published metrics for every natural key, including null values; there were no bad year labels or detail/sentinel conflicts.
- Filter accounting: N/A — no rows are filtered. All 31 entirely `TFS` 2025 rows remain in gold with null metrics; three are district rows and 28 are school rows.
- Join accounting: N/A — the transform performs no merge or lookup. The generic validator separately confirms fact-to-dimension FKs.
- Deduplication accounting: PASS — no duplicate natural keys exist in any bronze year or gold file, so the pre-dedup collision guard and deduplication leave all 10,764 rows unchanged.
- Aggregation/unpivot accounting: N/A — the bronze source is already one row per entity and subject; the transform neither collapses rows nor calculates rollups. State and district rows are independently published, not sums of school rows.

## Reconciliation Checks

- Artifact freshness: PASS — every current CSV checksum matches the structure report, all 10 filenames appear in the manifest, and gold partition inventory matches them exactly.
- Contract freshness: PASS — contract column order, version, 2025 year coverage, subject value coverage, and layout match the transform and parquet; no `_metadata.json` dependency.
- Year coverage: PASS — 2015–2019 and 2021–2025 only. The 2020 gap is source-backed; 2022–2025 contain American Literature only. The 2025 source has 11 keys absent in 2024, while 10 2024 keys are absent in 2025; all 2025 keys are present in 2025 gold.
- Row preservation: PASS — zero source-only or gold-only keys across all 10 years; no duplicate source or gold keys.
- Column coverage: PASS — `SCHOOL_YEAR` is cross-checked against the filename; `DETAIL_LEVEL` routes files; `SCHOOL_DSTRCT_CD` and `INSTN_NUMBER` become geography keys; `SUBJECT_CODE` becomes `subject`; each of the five source metrics maps directly to its gold metric. The two name columns are dimension attributes and are validly excluded.
- Recode accuracy: PASS — `All`/`ALL` geography sentinels become null before code padding; 2015 three-character school codes gain a leading zero; 2025 four-character and seven-digit entity codes retain their form. Both subject labels map to the intended canonical course.
- Asian-family demographic recodes (§5b): N/A — no demographic field exists in this source.
- Demographic mutual exclusivity (§5a): N/A — no subgroup rows exist.
- Demographic collision aggregation before dedup (§5): N/A — no demographic column or collisions.
- Fact-table column order (§1): PASS — year, district, school, subject, then the five metrics.
- Forbidden columns absent (§11/§12): PASS — `topic`, `detail_level`, district/school names, and other dimension attributes are absent from parquet.
- Canonical column vocabulary (§16): PASS — `num_tested`, condition counts, `subject`, and `_or_above` suffix follow the standard.
- Shared categorical utilities applied (§10a): PASS — `apply_subject_normalization` runs after the explicit subject map; `grade_level` is not present or warranted for this course-based source.
- Tidy long format (§9): PASS — one subject value per row; no subject, year, or demographic axis is spread across metric columns.
- FK keys present in dimension tables (§13): PASS — validator found zero unmatched district or composite school keys, including the 2025 entities.
- Contract-driven API semantics: PASS — the contract exposes the actual natural grain, `subject` filter values, aggregate geography nulls, and composite school join.
- Standards compliance (§1–§16): PASS — IDs and metric types, suppression nulling, units, year partitioning, and pre-export checks agree with observed gold. No impossible negative count or out-of-range score was found.

## Spot Checks

### Check 1: 2025 state row and uppercase aggregate sentinel

- Bronze: `_2025.csv`, `State Level`, `ALL/ALL`, American Literature: tested 134,398; with Lexile 134,355; without Lexile 84; midpoint 71,725; average 1300.4.
- Transform path: `transform.py:294-301,304-331,371-428` validates the sentinel, nulls geography, and casts metrics.
- Gold: `year=2025/states.parquet` has `(2025, NULL, NULL, american_literature_and_composition)` with exactly those five values.
- Result: MATCH — published `num_without_lexile=84` is preserved even though the arithmetic complement is 43.

### Check 2: 2025 suppressed district row retained

- Bronze: `_2025.csv`, Evans County district `654`, school sentinel `ALL`, all five metrics `TFS`.
- Transform path: `transform.py:371-428,502-532` nulls the sentinel, casts suppression to null, and exports the row.
- Gold: `year=2025/districts.parquet` contains `(2025, 654, NULL, american_literature_and_composition)` with all five metrics null.
- Result: MATCH.

### Check 3: 2025 school row with partial suppression

- Bronze: `_2025.csv`, Quitman County `718` / school `0110`: 29 tested, 29 with Lexile, `TFS` without Lexile, `TFS` midpoint, average 1138.6.
- Transform path: `transform.py:371-428` preserves the padded key and maps `TFS` to null.
- Gold: `year=2025/schools.parquet` has `(2025, 718, 0110, american_literature_and_composition)` and `29, 29, NULL, NULL, 1138.6`.
- Result: MATCH.

### Check 4: Earlier-era school-code normalization

- Bronze: `_2015.csv`, Appling County `601` / institution `103`, 9th Grade Literature: `279, 279, TFS, 143, 1150.3` in gold metric order.
- Transform path: `transform.py:373-398,410-428` pads `103` to `0103`, normalizes the subject, and nulls `TFS`.
- Gold: `year=2015/schools.parquet` has key `(2015, 601, 0103, 9th_grade_literature_and_composition)` and `279, 279, NULL, 143, 1150.3`.
- Result: MATCH.

### Check 5: Last 9th-grade course year

- Bronze: `_2021.csv`, state 9th Grade Literature row, title-case `All/All`, with `81` tested, `81` with Lexile, `TFS` without, `59` midpoint, average `1299.4`.
- Transform path: `transform.py:294-301,371-428` maps the older sentinel and course label.
- Gold: `year=2021/states.parquet` has null geography and `81, 81, NULL, 59, 1299.4` for `9th_grade_literature_and_composition`.
- Result: MATCH.

## Notes

- No collapsed-row formula exists in this transform, so aggregate recomputation is not applicable. The source-published state count was checked directly; computing it from district or school rows would impose a relationship the source does not claim.
- The independent comparison used actual CSV cells and parquet values for all 10,764 rows and all five metrics, beyond the illustrative checks above. It did not rerun or modify the transform.

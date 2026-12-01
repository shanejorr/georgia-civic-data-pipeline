# Data Review: postsecondary_c11

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: The new 2023 cohort and all earlier cohorts reconcile exactly from the current bronze files to gold at the natural key and both metric values; no transform accuracy defect was found.

## Summary

- Review date: 2026-10-25
- Review mode: Contract-and-manifest-first, with an independent complete bronze-to-gold comparison
- Scope: bronze → `transform.py` → ODCS contract → generic validator → gold, prioritizing `postsecondary_c_11_report_2025.csv` (cohort 2023)
- Artifact freshness: FRESH — all 14 bronze SHA-256 values occur in the current bronze profile; the 2025 file's digest is `d2b248fe98c31f7784cd57b5391a0260cc3cb5ee115c9afd7398c2cfa245c0b3`. The transform modification precedes manifest generation, which precedes passing validation. The contract and gold include 2023.

## Files Reviewed

- Transform: `src/etl/education/gosa/postsecondary_c11/transform.py`
- Contract: `contracts/education/postsecondary_c11.odcs.yaml`
- Bronze files: all 14 `postsecondary_c_11_report_2012.xlsx` through `postsecondary_c_11_report_2025.csv` in `data/bronze/education/gosa/postsecondary_c11/`; the 2025 CSV received a separate full cell comparison
- Gold files: all 42 `year=2010` through `year=2023` district, school, and state parquet files in `data/gold/education/postsecondary_c11/`
- Manifest: `data/gold/education/postsecondary_c11/_transform_manifest.json`
- Validation report: `data/gold/education/postsecondary_c11/_validation.json`
- Supporting docs: `data/bronze/education/gosa/postsecondary_c11/bronze-data-structure.md`, `docs/contract-creation.md`, `docs/codex-review-contract.md`, data-cleaning standards and education ETL conventions

## Contract Verification

- Schema/parquet column match: PASS — all files have the contract's ordered six columns: `year`, `district_code`, `school_code`, `demographic`, `num_graduates`, `num_enrolled_in_college`; physical types are Int32, String, String, String, Int64, Int64.
- Column roles and grain: PASS — year, district and composite school geography, demographic, then two metrics. Natural keys are unique at each detail level; geography NULLs identify higher levels.
- Metric units and derived quality checks: PASS — both metrics are `count`; the contract includes nonnegative checks and eight authored topic checks, including enrollment ≤ graduates, suppression implications and threshold, state gender/race partitions, and Pacific Islander era coverage.
- Categorical enums: PASS — the demographic enum contains the 14 actual canonical values; 2010 intentionally has 13, omitting `pacific_islander`.
- Detail levels and layout metadata: PASS — `schools`, `districts`, `states`; `year` partitions; path template and local/S3 servers agree with files.
- Foreign-key descriptors: PASS — district, composite `(district_code, school_code)` school, and global demographic targets are declared.
- Schema hash/version consistency: PASS — version `1.0.0`, schema hash `fefe20f103fc68dec4568063837984ab90785e1fe39416526a59b20e4bc02d7e`, and year range `2010-2023` agree with the unchanged six-column shape and emitted coverage.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest generated `2026-10-25T14:11:08Z`; validation ran `2026-10-25T14:14:57Z`, reports `passed: true` and 24 passes.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — each named check passes, including all 12 contract SQL checks.
- Validator warnings explained: N/A — zero warnings.
- §15b quality-check coverage (cross-column invariants authored): PASS — the two counts, disclosure threshold, state partitions, and 2010/2011 Pacific Islander transition are pinned. The source has no derived rate or collapsed-row formula to check.

## Manifest Verification

- Files processed coverage: PASS — 14 source files, one each for cohorts 2010-2023; 2025 CSV records 651 raw rows, cohort 2023, and Era 4's 35 columns. No unprocessed data file, unexpected gold partition, or unacknowledged read-loss event was found.
- Categorical and recode coverage: PASS — all 27 distinct raw label spellings/tokens map to 14 canonical values, `unmapped_count: 0`; the 2025 file has all 14 expected tokens. Actual gold distinct values match the contract.
- Row-count reconciliation: PASS — manifest totals 8,807 wide bronze rows and 122,710 long gold rows. Every cohort's gold count equals source entities × 13 groups in 2010 or × 14 in 2011-2023; independent key-and-value comparison found zero missing, extra, or changed gold rows across all 14 files.
- Metric stats sanity: PASS — cohort 2023 has 9,114 rows; graduates: 5,011 published/4,103 NULL, min 10, max 115,065; college: 4,213 published/4,901 NULL, min 10, max 74,105. These null counts equal the 2025 CSV's per-cell `TFS` counts exactly.

## Row and Join Accounting

| Cohort | Bronze entities | Groups per entity | Expected and actual gold rows |
| --- | ---: | ---: | ---: |
| 2010 | 588 | 13 | 7,644 |
| 2011 | 592 | 14 | 8,288 |
| 2012 | 608 | 14 | 8,512 |
| 2013 | 612 | 14 | 8,568 |
| 2014 | 618 | 14 | 8,652 |
| 2015 | 628 | 14 | 8,792 |
| 2016 | 626 | 14 | 8,764 |
| 2017 | 634 | 14 | 8,876 |
| 2018 | 644 | 14 | 9,016 |
| 2019 | 646 | 14 | 9,044 |
| 2020 | 649 | 14 | 9,086 |
| 2021 | 652 | 14 | 9,128 |
| 2022 | 659 | 14 | 9,226 |
| **2023** | **651** | **14** | **9,114** |

- Bronze file/year disposition: PASS — every file's in-file cohort year, publication-year offset, expected demographic pairs, and reported row count agree with the manifest. Each of the 651 new entities is 1 state, 189 districts, or 461 schools; the gold split is 14, 2,646, and 6,454 rows respectively.
- Filter accounting: N/A — no data rows are filtered; the Excel header/note rows and the SQL reference sheets are source structure, and names plus CSV report fields are excluded dimension/metadata attributes.
- Join accounting: N/A — `transform.py` has no joins. Independent membership checks against the current dimension tables found zero unmatched district codes, composite school keys, or demographics across gold.
- Deduplication accounting: PASS — zero duplicate geography pairs in each bronze file and zero duplicate natural keys after unpivot across all years. The safety-net deduplication therefore removes zero rows.
- Aggregation/unpivot accounting: PASS — 1:13 or 1:14 wide-to-long expansion only, with no source-row collapse or metric recomputation. Every source demographic metric pair has one matching gold row; there is no collapsed-row formula to recompute.

## Reconciliation Checks

- Artifact freshness: PASS — bronze digests match the profile; manifest covers the current inventory; gold and validation follow the current transform.
- Contract freshness: PASS — year range, available years, schema, detail files, and quality checks describe current gold; there is no `_metadata.json` dependency.
- Year coverage: PASS — cohorts 2010-2023, including the new 2023 cohort, and no other year.
- Row preservation: PASS — exhaustive independent comparison of all 122,710 gold keys and both metric values to all 14 bronze files found zero bronze-only keys, gold-only keys, or metric differences.
- Column coverage: PASS — source cohort, two geography codes, demographic group and both counts have direct lineage; district/school names and report metadata are appropriately excluded.
- Recode accuracy: PASS — Excel labels and CSV tokens resolve to the observed canonical demographics; `TFS` becomes NULL, `ALL` becomes geography NULL, and school codes retain four-character padding.
- Asian-family demographic recodes (§5b): PASS — separate Asian and Pacific Islander source columns remain separate `asian` and `pacific_islander` values. The 2023 state's seven race counts sum exactly to its 115,065 graduates and 74,105 enrolled; no combined Asian/Pacific Islander row is made.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): PASS — the 2023 state has one row for each of seven race groups plus the permitted `all` total; male and female also sum to the state total for both metrics.
- Demographic collision aggregation before dedup (§5): PASS — all 13/14 source group names normalize distinctly within each file; no collision requires aggregation.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — confirmed in parquet and contract.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS.
- Canonical column vocabulary (§16): PASS — graduate and college-enrollment count names are consistent with the education vocabulary and sibling topic.
- Shared categorical utilities applied (§10a): N/A — no `grade_level` or `subject` column. Shared demographic normalization is used.
- Tidy long format (§9): PASS — one demographic row with two counts per source entity; no demographic-specific metric columns remain.
- FK keys present in dimension tables (§13): PASS — zero unmatched district, composite school, or demographic keys.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — contract grain and FK descriptors agree with actual keys and enum.
- Standards compliance (§1–§16): PASS — types, suppression, geography nulling, year partitions, metric scale, manifest coverage, and quality checks conform for this topic.

## Spot Checks

### Check 1 — new state rollup and race partition

- Bronze: `postsecondary_c_11_report_2025.csv`, data row 1, `ALL/ALL`, `SCHOOL_YEAR=2023`: TOTAL 115,065 graduates and 74,105 enrolled; male 56,569/32,305, female 58,496/41,800. The seven race pairs sum to 115,065/74,105.
- Transform path: `transform_file()` checks report/cohort years; `_csv_group_pairs()` and `_unpivot_to_long()` expand each pair and null the `ALL` codes.
- Gold: `year=2023/states.parquet`, `demographic=all` is 115,065/74,105; all 14 demographic rows and the state partitions match source values.
- Result: MATCH — source state row reshaped without aggregation.

### Check 2 — new suppressed cell and district geography

- Bronze: 2025 CSV, Appling district `601/ALL`, `MIGRANT_HS_GRADS=11`, `MIGRANT_IN_COLLEGE=TFS`.
- Transform path: `_unpivot_to_long()` normalizes MIGRANT, casts the published count, turns the suppressed cell to NULL, and removes the school sentinel.
- Gold: `year=2023/districts.parquet`, `601/NULL/migrant` is 11/NULL.
- Result: MATCH — one source cell preserved and one suppressed cell correctly NULLed.

### Check 3 — new school-level value and split subgroup

- Bronze: 2025 CSV, Fulton `660/0205` (Alpharetta High School), `FRL_HS_GRADS=45`, `FRL_IN_COLLEGE=32`, `BLACK_HS_GRADS=95`, `BLACK_IN_COLLEGE=76`.
- Transform path: `_csv_group_pairs()` and `_unpivot_to_long()` map FRL and BLACK to separate demographic rows.
- Gold: `year=2023/schools.parquet`, keys `660/0205/economically_disadvantaged` and `660/0205/black` are 45/32 and 95/76.
- Result: MATCH — both metric pairs and the padded school code are preserved.

### Check 4 — 2012 Excel header era

- Bronze: `postsecondary_c_11_report_2012.xlsx`, first data row after three header rows, `601/103`, Total All 200/133; Asian is `TFS/TFS`; no Pacific Islander source pair.
- Transform path: `_read_excel_stitched()` joins merged group and metric headers; `_unpivot_to_long()` pads `103` to `0103` and emits 13 groups.
- Gold: `year=2010/schools.parquet`, `601/0103/all` is 200/133, `asian` is NULL/NULL, and no `pacific_islander` row exists.
- Result: MATCH.

### Check 5 — 2013 Excel header era

- Bronze: `postsecondary_c_11_report_2013.xlsx`, first data row after two header rows, `601/0103`, Total All 162/100; Asian and Pacific Islander both `TFS/TFS`.
- Transform path: two-row stitch, shared demographic mapping, and 14-group unpivot.
- Gold: `year=2011/schools.parquet`, `all` is 162/100 and separate `asian` and `pacific_islander` rows are NULL/NULL.
- Result: MATCH.

### Check 6 — 2015 Excel header era

- Bronze: `postsecondary_c_11_report_2015.xlsx`, first data row after three header rows, `601/103`, Total All 174/109; Asian and Pacific Islander both `TFS/TFS`.
- Transform path: Era 3 three-row stitch and 14-group unpivot.
- Gold: `year=2013/schools.parquet`, `601/0103/all` is 174/109, with separate NULL/NULL Asian and Pacific Islander rows.
- Result: MATCH.

## Notes

- The 2025 source omits four single-school state charters that appear in the 2024 source (district codes `7820108`, `7830210`, `7830103`, `7830310`, totaling 502 prior-cohort graduates). They are absent from both 2025 bronze and 2023 gold. The contract states this source coverage limit. The 2023 district-level published graduate counts sum to 115,058 versus the source state total of 115,065; the seven-person difference is consistent with a suppressed district cell, not a transform filter.
- No source rows were intentionally filtered, no joins occurred, and no multiple bronze rows were collapsed into one gold row, so there is no negative-disposition or collapsed-formula example to trace.

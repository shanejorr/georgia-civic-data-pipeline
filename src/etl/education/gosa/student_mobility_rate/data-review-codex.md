# Data Review: student_mobility_rate

## Verdict

**Status**: NEEDS FIXES
**Must-fix count**: 2

Summary: The 2025 refresh preserves every published school and district rate and key. The emitted description misstates a churn ratio as a share of distinct students, and the district completeness check misses a wholly absent district year.

## Summary

- Review date: 2026-10-25
- Review mode: Contract-and-manifest-first; 2025 files prioritized
- Scope: bronze → transform.py → contract → validator → gold accuracy review
- Artifact freshness: FRESH — all 28 bronze SHA-256 values match the current bronze profile; all bronze files predate the gold/manifest/contract; validation at `2026-10-25T12:46:57.996439+00:00` follows manifest generation at `2026-10-25T12:44:52.451570+00:00`.
- Direct value reconciliation: independently read all 28 workbooks and derived the rate and geography keys for all 34,267 retained rows. The gold has exactly the same 34,267 keys and rates, with no missing, extra, or differing values. The 2,261 additional 2014 district-family rows are a byte-identical copy of the 2014 school file and are intentionally excluded.

## Files Reviewed

- Transform: `src/etl/education/gosa/student_mobility_rate/transform.py`
- Contract: `contracts/education/student_mobility_rate.odcs.yaml`
- Bronze files: all 14 district and 14 school workbooks, 2012–2025; direct row inspection of both 2025 files and representative 2012, 2019, 2021 files in each family
- Gold files: all 27 year/detail Parquet files under `data/gold/education/student_mobility_rate/`, including both 2025 files
- Manifest: `data/gold/education/student_mobility_rate/_transform_manifest.json`
- Validation report: `data/gold/education/student_mobility_rate/_validation.json`
- Supporting docs: `data/bronze/education/gosa/student_mobility_rate/bronze-data-structure.md`; `docs/codex-review-contract.md`; `docs/contract-creation.md`; repo ETL and data-cleaning standards; `src/utils/readers.py`, `src/utils/transformers.py`; district and school dimension Parquet and contracts
- Independence: neither existing review report was read to form these findings.

## Contract Verification

- Schema/parquet column match: PASS — all 27 files have exactly `year` Int32, `district_code` Utf8, `school_code` Utf8, `mobility_rate` Float64, in that order.
- Column roles and grain: PASS — year + district + school natural key; school code is NULL only at district detail. No duplicate natural keys in bronze or gold.
- Metric units and derived quality checks: PASS — `mobility_rate` is the sole key metric, `unit: ratio`, divided by 100; the nonnegative SQL check is appropriate because churn can exceed 1.
- Categorical enums: N/A — neither family has a fact categorical or demographic; the manifest's empty `categorical_mappings` is appropriate.
- Detail levels and layout metadata: PASS — `schools` and `districts`, default `schools`; year-partitioned files, with no district file in 2014 and no state files.
- Foreign-key descriptors: PASS — district code joins the district dimension; school code joins the composite `(district_code, school_code)` school key.
- Schema hash/version consistency: PASS — version remains 1.0.0 and schema hash `1881f49ef6adc087096645d77f71733135080b53052ab453e0d0c21d3ff4c07b` matches the pre-refresh contract; only year coverage and prose changed.
- Description semantics: FAIL — the contract emitted at transform.py:745 calls this a share of students who were not enrolled all year, which conflicts with the source's churn-count numerator and observed rates above 1. See Fix 1.

## Validator Verification

- `_validation.json` fresh + passing: PASS — `passed: true`; its timestamp follows the manifest.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all reported checks pass, including 11 contract SQL checks.
- Validator warnings explained: N/A — the validator reports no warnings. School NULL rates are one cell each in 2019, 2020, 2021, 2024, and 2025; high churn values are valid unbounded ratios or documented source outliers.
- §15b quality-check coverage (cross-column invariants authored): FAIL — `district_detail_180_per_year` groups only existing district rows, so omitting all 180 district rows for 2025 still returns zero violations. The other checks also pass on that in-memory omission. See Fix 2.

## Manifest Verification

- Files processed coverage: PASS — exactly the 28 current source files, including the 2025 `.xls` district and `.xlsx` school files, with correct era signatures and column lists. No unacknowledged read-loss event; 2025 reads are 180/180 and 2,302/2,302.
- Categorical and recode coverage: PASS — no categorical mapping applies. Geography recodes are independently checked against 2025's explicit district/school ID columns on all 2,302 school rows: zero mismatches.
- Row-count reconciliation: PASS — 36,528 bronze − 2,261 intentional 2014 duplicate-file rows = 34,267 gold. All other file/year rows are one-to-one; 2025 is 180 district + 2,302 school = 2,482 gold, with no deduplication.
- Metric stats sanity: PASS — 2025 has 2,481 non-NULL rates and one genuine NULL; maximum 11.0 is supported by 11 churn events / one fall FTE. Historical 2020 maximum 115.0 is a preserved, documented source outlier, not a scale conversion error.

## Row and Join Accounting

| Year | District bronze → gold | School bronze → gold | Disposition |
| --- | ---: | ---: | --- |
| 2012 | 180 → 180 | 2,288 → 2,288 | 1:1 |
| 2013 | 180 → 180 | 2,271 → 2,271 | 1:1 |
| 2014 | 2,261 → 0 | 2,261 → 2,261 | District file duplicates school file byte for byte; one school copy retained |
| 2015 | 180 → 180 | 2,263 → 2,263 | 1:1 |
| 2016 | 180 → 180 | 2,269 → 2,269 | 1:1 |
| 2017 | 180 → 180 | 2,271 → 2,271 | 1:1 |
| 2018 | 180 → 180 | 2,278 → 2,278 | 1:1 |
| 2019 | 180 → 180 | 2,280 → 2,280 | 1:1 |
| 2020 | 180 → 180 | 2,278 → 2,278 | 1:1 |
| 2021 | 180 → 180 | 2,283 → 2,283 | 1:1 |
| 2022 | 180 → 180 | 2,290 → 2,290 | 1:1 |
| 2023 | 180 → 180 | 2,292 → 2,292 | 1:1 |
| 2024 | 180 → 180 | 2,301 → 2,301 | 1:1 |
| 2025 | 180 → 180 | 2,302 → 2,302 | 1:1; new era columns and IDs checked |

- Bronze file/year disposition: PASS — all 28 files read, no skipped year; only the documented 2014 duplicate file is excluded.
- Filter accounting: PASS — 2,261 rows removed, entirely the 2014 school-shaped district file. Its SHA-256 equals the school 2014 file. No other row filter removes source observations.
- Join accounting: PASS — the transform makes no joins. For downstream FK joins, district and composite school dimension keys are unique; direct anti-joins show zero unmatched 2025 district or school rows and zero unmatched rows in representative 2012, 2019, and 2021 eras. Validator reports zero unmatched keys over all gold years.
- Deduplication accounting: PASS — zero duplicate source or normalized natural-key groups in every retained file/year, so the defensive deduplication removes zero rows.
- Aggregation/unpivot accounting: N/A — no gold rows are formed by collapsing or expanding bronze rows. The separate 2025 district figures are published source rows, not derived by the transform. As an independent formula check, all 180 district churn/FTE counts equal sums of their schools' 2025 counts, and their published rates agree with count/FTE to 0.1 percentage-point rounding.

## Reconciliation Checks

- Artifact freshness: PASS — source checksums match profile; manifest inventory and all 27 gold file counts match actual files; contract and validation follow the gold write.
- Contract freshness: PASS — current schema, 2012–2025 range, 2025 example queries, and detail layout match current gold; no `_metadata.json` dependency.
- Year coverage: PASS — 2012–2025 schools, 2012–2013 and 2015–2025 districts; 2014 district absence is source-backed.
- Row preservation: PASS — independent key/value comparison for all 34,267 retained bronze rows finds zero missing, extra, or changed gold observations.
- Column coverage: PASS for this refresh's declared rate-only schema — filename year, district code or `sys_sch`, and `mobility_rate`/`mobility` feed gold; names are dimension attributes. The 2025 explicit school ID fields cross-check the split. The new component counts and entry/exit rates are accurately described as omitted from the rate-only gold schema; their potential addition is a schema decision.
- Recode accuracy: PASS — all 2025 school IDs match the publisher's explicit pair after four-digit school padding; 2025 has 1,562 six-character, 688 seven-character, and 52 ten-character `sys_sch` codes. Rate division by 100 matches every source value.
- Asian-family demographic recodes (§5b): N/A — no demographic field.
- Demographic mutual exclusivity (§5a): N/A — no demographic field.
- Demographic collision aggregation before dedup (§5): N/A — no demographic field.
- Fact-table column order (§1): PASS — year, geography keys, metric.
- Forbidden columns absent (§11/§12): PASS — no names, `topic`, `detail_level`, or crosswalk IDs in Parquet.
- Canonical column vocabulary (§16): PASS — `mobility_rate` has no redundant `_pct` suffix.
- Shared categorical utilities (§10a): N/A — no grade or subject column.
- Tidy long format (§9): PASS — one rate metric; no category encoded in column names.
- FK keys present in dimension tables (§13): PASS — unique dimension keys, zero unmatched keys; school join is composite.
- Contract-driven API semantics: PASS for keys, types, scale, layout and filter shape; FAIL for the public metric description in Fix 1.
- Standards compliance: PASS for numeric scale, nulls, IDs, suppression, tidy format, and output structure; FAIL for the unenforced completeness invariant in Fix 2.

## Spot Checks

### Check 1 — 2025 school rate and component arithmetic

- Bronze: `student_mobility_rates_school_2025.xlsx`, `sys_sch=601103`, explicit IDs `601`/`103`, entry/exit counts 28+47=75, `fte_count=1012`, published `mobility=7.4`.
- Transform path: school Era D, `_split_sys_sch()` and `_transform_school_era()` at transform.py:509–545.
- Gold: `year=2025/schools.parquet`, `(601,0103)`, `mobility_rate=0.074`; 75/1012×100=7.41%, published to one decimal as 7.4%.
- Result: MATCH — preserved with key normalization and ÷100 scaling.

### Check 2 — 2025 high churn is a ratio

- Bronze: same school file, `sys_sch=646205`, explicit IDs `646`/`205`, 11 entries, zero exits, `sch_churn=11`, `fte_count=1`, published `mobility=1100`.
- Transform path: school Era D and unbounded-ratio conversion at transform.py:509–557.
- Gold: `(2025,646,0205)`, `mobility_rate=11.0`.
- Result: MATCH — the source count formula supports the value; this also demonstrates why the contract's “share of students” description is wrong.

### Check 3 — 2025 zero denominator and NULL

- Bronze: same school file, `sys_sch=714111`, 6 entries + 2 exits = 8 churn events, `fte_count=0`, blank `mobility`.
- Transform path: school Era D, `strict=False` rate cast at transform.py:539–545.
- Gold: `(2025,714,0111)`, `mobility_rate=NULL`.
- Result: MATCH — the published rate is undefined, not zero or suppressed.

### Check 4 — 2025 district row

- Bronze: `student_mobility_rates_district_2025.xls`, district `601`, 154 entries + 159 exits = 313 churn events, `fte_count=3192`, published `mobility=9.8`.
- Transform path: district Era 5 and rate conversion at transform.py:241–275.
- Gold: `year=2025/districts.parquet`, `(601,NULL)`, `mobility_rate=0.098`; 313/3192×100=9.81%, published as 9.8%.
- Result: MATCH.

### Check 5 — older schema eras and excluded duplicate

- Bronze: school `601103` has `mobility_rate=13.9` in 2012 and `10.8` in 2019, then `mobility=8.9` in 2021. District `601` has `mobility_rate=15.8` in 2012 and `mobility=12` in 2021. The 2014 district and school files have identical SHA-256 and 2,261 school rows.
- Transform path: era-routed metric columns at transform.py:199–240 and 351–391; 2014 exclusion at transform.py:307–324.
- Gold: school `(601,0103)` rates 0.139, 0.108, 0.089; district `601` rates 0.158 and 0.12; one 2014 school copy and no 2014 district file.
- Result: MATCH — older eras and the negative/disposition trace reconcile.

## Needs Follow-up

- The 2025 source adds valid churn/FTE component counts and entry/exit rates, deliberately omitted from this approved rate-only schema. Adding them would permit pooled rates and a component invariant but would add 2012–2024 NULLs and change the contract/serving model. This is a product schema decision, not evidence that the published rate or refresh is wrong.

## Required Fixes

### Fix 1: Describe churn as moves per fall enrollment

- **Severity**: MEDIUM
- **Issue**: The contract's opening description says mobility is the share of students enrolled during the year but not for the full year. A share of distinct students is bounded by 1, while the actual metric is entry plus exit events divided by fall FTE; one student may contribute more than one event. This misstates the API-visible metric even though its numeric values and `unit: ratio` are correct.
- **Evidence**: Bronze 2025 school `sys_sch=646205` reports 11 churn events, FTE 1, and mobility 1100%; gold `(2025,646,0205)` correctly reports 11.0. The transform emits the contradictory “share of students” claim into the contract description at lines 745–749.
- **Location**: `src/etl/education/gosa/student_mobility_rate/transform.py:745`
- **Suggested fix**: Replace the distinct-student share claim in the emitted description (and matching module prose) with a consistent definition: entry plus exit events divided by fall-count enrollment/FTE, with repeated moves possible. Re-emit the contract through the transform.

### Fix 2: Assert district rows exist for each expected year

- **Severity**: MEDIUM
- **Issue**: The authored `district_detail_180_per_year` SQL groups only years that already have district rows. It cannot detect a completely missing district file, including the newly added 2025 year; the other structural checks also allow that loss.
- **Evidence**: Bronze 2025 district has 180 distinct districts and gold has 180. In a read-only DuckDB view of actual gold with only the 180 district 2025 rows removed, `district_detail_180_per_year`, `school_detail_present_every_year`, and `no_district_rows_2014` all still return zero violations. The transform SQL at lines 1068–1071 filters to district rows before grouping.
- **Location**: `src/etl/education/gosa/student_mobility_rate/transform.py:1056`
- **Suggested fix**: Change the authored completeness SQL to group over the full set of expected gold years, left join or conditionally count district rows, require 180 unique district rows for every year except 2014, and explicitly check the current expected 2012–2025 coverage so an entirely absent refresh year is visible. Re-emit the contract and validate.

## Notes

- The two fixes concern served meaning and validation coverage. No current bronze-to-gold value, key, row-count, join, or formula discrepancy was found.
- No transform, bronze, gold, contract, validation, or other repository file was changed during this review.

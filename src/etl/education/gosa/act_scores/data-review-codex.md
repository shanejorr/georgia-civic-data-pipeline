# Data Review: act_scores

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: The 2025 refresh and all earlier years reconcile to the current bronze files at the natural-key and metric-value level; no required transform fix was found.

## Summary

- Review date: 2026-10-25
- Review mode: Contract-and-manifest-first, prioritizing the new 2025 file
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all 22 bronze checksums match the structure report. The transform and bronze predate the manifest, the contract was emitted after it, and passing validation ran afterward.
- Independent comparison: reconstructed every source school observation and published district/state context pair across 2004-2025, then compared keys and both metrics with all 74,234 gold rows. No missing, extra, or mismatched gold keys remained after documented exclusions and repairs.

## Files Reviewed

- Transform: `src/etl/education/gosa/act_scores/transform.py`
- Contract: `contracts/education/act_scores.odcs.yaml`
- Bronze files: all 22 `data/bronze/education/gosa/act_scores/act_scores_2004.csv` through `act_scores_2025.csv`, including `.xls` for 2006-2010; 2025 received detailed source-to-gold comparison.
- Gold files: all 66 `data/gold/education/act_scores/year=2004..2025/{schools,districts,states}.parquet` files.
- Manifest: `data/gold/education/act_scores/_transform_manifest.json`
- Validation report: `data/gold/education/act_scores/_validation.json`
- Supporting docs: `docs/codex-review-contract.md`, `docs/contract-creation.md`, the bronze structure report, the data-cleaning standards and checklist, education ETL conventions, and relevant pipeline skill instructions. Prior review reports were not consulted.

## Contract Verification

- Schema/parquet column match: PASS — every parquet file has exactly `year`, `district_code`, `school_code`, `test_component`, `num_tested`, `avg_score`, in contract order and with matching types.
- Column roles and grain: PASS — year, composite geography FKs, component categorical, count, and score are correctly declared; `avg_score` is the key metric. All 74,234 rows are unique on `(year, district_code, school_code, test_component)` with detail-specific geography nulling.
- Metric units and derived quality checks: PASS — `num_tested` is a nonnegative count and average denominator; `avg_score` is bounded to 1-36. The manifest records 10 invalid-score masks in 2006 and 5 in 2009. The contract has 11 SQL checks covering score bounds, count floor, count/score consistency, component years, and the writing-scale exception.
- Categorical enums: PASS — seven contract values equal manifest-produced and actual gold values. All six 2025 source component labels map; `unmapped_count` is zero.
- Detail levels and layout metadata: PASS — `schools`, `districts`, `states` exist for each 2004-2025 year; default detail, year partition, path template, range, and available years agree with the files.
- Foreign-key descriptors: PASS — district joins on `district_code`, school on `(district_code, school_code)`. All 401 distinct 2025 school keys and 169 district keys match unique dimension keys.
- Schema hash/version consistency: PASS — version 1.1.0 and schema hash `066aaae84c463e97cd65c1d94af2de8c7731ddbca060c1fd1c52acae38431bd1` are unchanged for the new year with unchanged columns and enum; year range and value coverage extend through 2025.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest generated `2026-10-25T13:41:14.314889+00:00`; validator timestamp `2026-10-25T13:42:23.940823+00:00`; `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all named checks have `status: pass`; no failures.
- Validator warnings explained: PASS — six null-rate warnings concern both metrics in 2021, 2024, and 2025. In 2025, 862 raw school `TFS` metric pairs become 862 null gold pairs; 419 distinct suppressed district/component context pairs make the remaining null pairs. State rows are populated. This follows source suppression, not a failed cast or join.
- §15b quality-check coverage (cross-column invariants authored): PASS — contract checks score bounds, count floor, average/count co-presence, historical single-count rule, state completeness, and component-year restrictions. Science count equality is correctly not required from 2025, when the source has optional Science.

## Manifest Verification

- Files processed coverage: PASS — 22 entries match the 22 current source files, years, and schemas. `scripts/check_bronze_freshness.py education gosa act_scores` reports matching checksums and no unanalyzed file. The manifest has no read-loss event; direct reader accounting found zero parsed-row loss in every file.
- Categorical and recode coverage: PASS — all 12 observed raw component labels, including five wide-era headers and `Combined English Writing`, map to seven canonical values. Raw distinct values match `bronze_values_seen`; produced values match gold and contract; no fallback value appears.
- Row-count reconciliation: PASS — manifest has 42,293 bronze and 74,234 gold rows. Its per-year counts match parquet. Explicit exclusions: one 2004 national benchmark row and 20 informationless duplicate school rows in 2022; none in 2025.
- Metric stats sanity: PASS — 2025 gold `avg_score` spans 5.2-30.1 and `num_tested` spans 10-12,390; both metrics have 1,281 nulls. These match final-frame manifest stats and raw suppression after district-context deduplication. Scores retain source one-decimal precision.

## Row and Join Accounting

The ledger shows source rows, explicit source-row removals, and actual gold rows by detail. In 2004-2010 each retained wide row expands to five components. From 2011, each retained source row supplies one school row; repeated official context values collapse to unique district/component and state/component rows.

| Year | Bronze | Removed | Schools | Districts | States | Gold |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2004 | 519 | 1 | 1,720 | 865 | 5 | 2,590 |
| 2005 | 523 | 0 | 1,745 | 865 | 5 | 2,615 |
| 2006 | 526 | 0 | 1,755 | 870 | 5 | 2,630 |
| 2007 | 540 | 0 | 1,820 | 875 | 5 | 2,700 |
| 2008 | 543 | 0 | 1,825 | 885 | 5 | 2,715 |
| 2009 | 556 | 0 | 1,890 | 885 | 5 | 2,780 |
| 2010 | 555 | 0 | 1,880 | 890 | 5 | 2,775 |
| 2011 | 2,785 | 0 | 2,785 | 1,245 | 7 | 4,037 |
| 2012 | 2,659 | 0 | 2,659 | 1,177 | 7 | 3,843 |
| 2013 | 2,853 | 0 | 2,853 | 1,252 | 7 | 4,112 |
| 2014 | 2,957 | 0 | 2,957 | 1,283 | 7 | 4,247 |
| 2015 | 3,022 | 0 | 3,022 | 1,289 | 7 | 4,318 |
| 2016 | 2,597 | 0 | 2,597 | 1,116 | 6 | 3,719 |
| 2017 | 2,513 | 0 | 2,513 | 1,106 | 6 | 3,625 |
| 2018 | 2,495 | 0 | 2,495 | 1,111 | 6 | 3,612 |
| 2019 | 2,451 | 0 | 2,451 | 1,083 | 6 | 3,540 |
| 2020 | 2,417 | 0 | 2,417 | 1,082 | 6 | 3,505 |
| 2021 | 2,199 | 0 | 2,199 | 958 | 6 | 3,163 |
| 2022 | 2,413 | 20 | 2,393 | 1,082 | 6 | 3,481 |
| 2023 | 2,443 | 0 | 2,443 | 1,056 | 6 | 3,505 |
| 2024 | 2,402 | 0 | 2,402 | 1,007 | 6 | 3,415 |
| **2025** | **2,325** | **0** | **2,325** | **976** | **6** | **3,307** |

- Bronze file/year disposition: PASS — all data files feed the corresponding year. The 2004 `NATIONAL` row and later national context columns are outside Georgia's detail levels. Era 1 demographic columns lack usable school/district coverage and are excluded by the documented topic rule. Descriptive names and constant `ACT`, `Highest`, and `All Students` fields are not fact fields. The 2025 file has 2024's 17-column schema and `LONG_SCHOOL_YEAR=2024-25` throughout.
- Filter accounting: PASS — the national row and 2022 null twins are counted above. No 2025 row is filtered. Score masking keeps the row and `num_tested`.
- Join accounting: N/A — the transform does no source or dimension join. It creates district/state rows from published context fields. Independent dimension anti-joins find no unmatched 2025 keys, and right-side dimension keys are unique.
- Deduplication accounting: PASS — no 2025 duplicate `(district, school, component)` key exists. In 2022, 20 groups each have an all-null renamed-school twin and a data row; only those 20 null twins are removed. No other source year or final output has a key collision; the later natural-key dedup safety net removes no further rows.
- Aggregation/unpivot accounting: PASS — early wide files expand exactly fivefold after the one national exclusion. Later school rows are one-to-one after the 2022 exception. For 2025 district 633 Composite, 17 school source rows all repeat official district context `(1,245, 23.0)`; `unique()` yields one matching district row. All 401 Composite school rows repeat state context `(12,390, 21.5)`; one matching state row results. Every 2011-2025 district/component and state/component context group is single-valued, so no conflicting value is selected. These are publisher aggregates, not recomputed averages of suppressed school rows.

## Reconciliation Checks

- Artifact freshness: PASS — bronze checksums/inventory match the structure report; bronze and transform mtimes precede manifest; gold counts/schemas agree with manifest and contract.
- Contract freshness: PASS — current transform emits the contract used by validation; it includes 2025 coverage and the enhanced-ACT/optional-Science caveat. No legacy metadata artifact is used.
- Year coverage: PASS — exactly 2004-2025 in source, manifest, contract, and gold.
- Row preservation: PASS — independent reconstruction of all natural keys and both metrics found zero missing, extra, or mismatched gold rows after the documented 2004 national exclusion and ID repair, 2007 district-row swap, 2022 null-twin exclusion, and 15 impossible-score masks.
- Column coverage: PASS — source year/filename, IDs, component labels or wide headers, and applicable school/district/state count/score fields all have observed lineage. Other source fields have explicit exclusion or constant-attribute status. No unexplained default creates a gold value.
- Recode accuracy: PASS — `Science Reasoning All Students` maps to `science`; school IDs are padded, seven-digit charter districts stay intact, and 2025 `SCHOOL_DSTRCT_CD` routes correctly. `TFS` becomes null, not zero.
- Asian-family demographic recodes (§5b): N/A — no demographic axis; early demographic columns are explicitly excluded for absent school/district coverage.
- Demographic mutual exclusivity (§5a): N/A — no demographic rows or synthesized rollups.
- Demographic collision aggregation before dedup (§5): N/A — no demographic column.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — every file uses year, district, school, component, tested count, score.
- Forbidden columns absent (`topic`, `detail_level`, names, census IDs, §11/§12): PASS — no such field appears in parquet.
- Canonical column vocabulary (§16): PASS — `num_tested` and `test_component` match ACT topic conventions.
- Shared categorical utilities applied (§10a): N/A — no `grade_level` or `subject`; `test_component` has an exact topic-local map.
- Tidy long format (§9): PASS — one row per component, including early wide-to-long conversion.
- FK keys present in dimension tables (§13): PASS — all 2025 district and composite school keys resolve, including new `7830103/0103`; full-history FK validation passed.
- Contract-driven API semantics: PASS — natural grain, categorical enum, key metric, and composite school FK agree with the rows. `num_tested` is declared non-additive across components because early years repeat a count on five rows.
- Standards compliance (remaining §1-§16): PASS — codes remain strings, metric types/ranges are correct, aggregate geography is null, suppression is null, invalid scores are masked without dropping rows, and final stats describe post-dedup gold.

## Spot Checks

### Check 1: 2004 wide source and ID repair

- Bronze: `act_scores_2004.csv`, `601:2050` Composite 18.1/tested 24; malformed `69::ALL9` district total Composite 15.7/tested 35.
- Transform path: `_split_compound_id()` pins the ID repair; `_transform_era12()` splits geography and unpivots five scores.
- Gold: school `2004/601/2050/composite` `(24, 18.1)`; district `2004/699/composite` `(35, 15.7)`.
- Result: MATCH — preserved/unpivoted and repaired. The 2004 national row is explicitly filtered.

### Check 2: 2008 Excel and Science label

- Bronze: `act_scores_2008.xls`, `601:103`, `Science Reasoning All Students=19.8`, tested 16.
- Transform path: `_transform_era12()` reads lowercase `SysSchoolid`, pads the school code, and maps the header to `science`.
- Gold: school `2008/601/0103/science` `(16, 19.8)`.
- Result: MATCH — reshaped and correctly recoded.

### Check 3: 2011 long source

- Bronze: `act_scores_2011.csv`, `LONG_SCHOOL_YEAR=2010-11`, district 633/school 101 Composite school `(194, 21.8)`, district context `(2,395, 22.0)`, state context `(28,789, 19.8)`.
- Transform path: `transform_file()` parses the ending school year; `_transform_era34()` pads the school code and materializes school, district, and state rows from their respective source fields.
- Gold: school `2011/633/0101/composite` `(194, 21.8)` and matching official district/state context rows.
- Result: MATCH — preserved school value and valid source-published context collapse.

### Check 4: 2022 duplicate disposition

- Bronze: `act_scores_2022.csv` has two Mathematics rows for district 774/school 211: `Dublin High SChool` with both metrics null, and `Dublin High School` with `(16, 14.7)`.
- Transform path: `_drop_placeholder_twins()` removes the all-null twin before key collision and dedup checks.
- Gold: one `2022/774/0211/mathematics` school row `(16, 14.7)`.
- Result: MATCH — informationless duplicate filtered; data row preserved. All 20 groups have the same null/data pattern.

### Check 5: 2025 normal, suppressed, and new-key rows

- Bronze: `act_scores_2025.csv`, district 633/school 0103 Composite `(50, 21.4)`; district 625/school 0108 Writing Subscore `TFS/TFS`; new district 7830103/school 0103 Composite `TFS/TFS`.
- Transform path: Era 4 constant/year guards, geography padding, exact component map, and numeric casts in `_transform_era34()`.
- Gold: `633/0103/composite` `(50, 21.4)`; the suppressed school rows `(NULL, NULL)`; new `7830103/0103` preserved and resolved in the school dimension.
- Result: MATCH — source values, suppression, and new geography key preserved.

### Check 6: 2025 optional Science and official state figures

- Bronze: Composite state context `(12,390, 21.5)` and Science `(12,190, 21.6)`. Four school keys (`611/0286`, `611/0386`, `669/0189`, `7820108/0108`) have Composite but no Science source row. Among schools with paired numeric counts, 121 have fewer Science than Composite testers.
- Transform path: `_transform_era34()` preserves present school rows and collapses each component's state context with `unique()`; no absent-component placeholder is made.
- Gold: matching state pairs, 401 school Composite rows, 397 school Science rows, and no Science row for those four keys. One district/component Science row is also absent because that district has no Science source row.
- Result: MATCH — new-year component coverage is faithfully represented.

### Check 7: invalid scores stay as null-valued rows

- Bronze: 2006 `633:1054` Composite is 38.4 at source precision with count 225; 2009 Atlanta `761:ALL` Composite is 35.1/count 949, documented as infeasible against its schools.
- Transform path: `_null_invalid_act_scores()` nulls these two defect classes while retaining counts and rows.
- Gold: `2006/633/1054/composite` `(225, NULL)` and `2009/761/composite` district row `(949, NULL)`.
- Result: MATCH — §4b masks without row loss.

## Notes

- This audit verifies source-to-gold accuracy. The publisher's external ACT methodology and benchmark figures were not independently re-researched; the transform preserves published 2025 values and the contract records the enhanced-ACT basis limitation.
- The anomalous 2025 national Writing count is in an excluded `NATIONAL_*` field and does not alter this gold topic.

# Data Review: georgia_student_growth_model_end_of_grade

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: All 18 multi-sheet workbooks and six schema eras reconcile exactly to 111,678 gold rows; era metrics, scaling, suppression, and geographic key promotions are correct.

## Summary

- Review date: 2026-09-05
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all 18 workbook hashes match the profile, manifest/gold cover the same inputs, and validation is newer than the manifest.

## Files Reviewed

- Transform: `src/etl/education/georgiainsights/georgia_student_growth_model_end_of_grade/transform.py`
- Contract: `contracts/education/georgia_student_growth_model_end_of_grade.odcs.yaml`
- Bronze files: 18 state/system/school workbooks for 2015-2019 and 2023 under the topic bronze directory
- Gold files: 18 state/district/school parquet files under six year partitions
- Manifest: `data/gold/education/georgia_student_growth_model_end_of_grade/_transform_manifest.json`
- Validation report: `data/gold/education/georgia_student_growth_model_end_of_grade/_validation.json`
- Supporting docs: topic `bronze-data-structure.md`, project/domain ETL instructions, and data-cleaning standards

## Contract Verification

- Schema/parquet column match: PASS — all 15 columns and physical types match contract order.
- Column roles and grain: PASS — unique `(year, district_code, school_code, grade_level, subject)` rows across state, district, and school files.
- Metric units and derived quality checks: PASS — counts, proportions, and 1-99 percentile semantics are correct; subset, rate/count, nested-achievement, and 2023 growth-band invariants are enforced.
- Categorical enums: PASS — six grades and four subjects match manifest/parquet; coverage metadata correctly limits science/social studies to 2015-2016.
- Detail levels and layout metadata: PASS — state/district/school output exists for each available year; published gaps 2020-2022 are explicit.
- Foreign-key descriptors: PASS — 225 district keys and 1,945 composite school keys resolve.
- Schema hash/version consistency: PASS — version 1.1.0 and hash `b96869f8e00ff393b0217be9b9e2b932b47f4c1b9d4ac90c24617d90fe5a912f` match the additive era-aware schema.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest `2026-09-05T23:50:06.058576+00:00`; validation `2026-09-05T23:50:06.237323+00:00`; `passed: true`, 20 passes, 0 failures, 1 warning.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all required checks passed.
- Validator warnings explained: PASS — five 2023 NULL-rate spikes are the documented publisher schema break: tested/received rate and achievement/combined-growth fields disappear when the three separate SGP bands arrive.
- §15b quality-check coverage (cross-column invariants authored): PASS — every obvious cross-column invariant is contract-enforced, including SGP count subset, rate reconciliation, nested achievement levels, and growth-band closure.

## Manifest Verification

- Files processed coverage: PASS — all 18 profiled workbooks appear, with every relevant sheet processed.
- Categorical and recode coverage: PASS — all raw grade and subject labels are explicitly mapped; both have `unmapped_count: 0`.
- Row-count reconciliation: PASS — manifest bronze/gold totals are both 111,678 with zero filters; per-year totals are 28,560, 28,692, 14,396, 14,526, 14,594, and 10,910.
- Metric stats sanity: PASS — proportions stay in [0,1], published SGP medians in [1,97], counts are nonnegative, and era-specific NULLs match source availability.

## Row and Join Accounting

- Bronze file/year disposition: PASS — 2015 flat headers; 2016 pivot headers; 2017 subject drop/mixed suppression; 2018 split IDs/newlines; 2019 decimal percentages/null suppression; 2023 band schema are all routed explicitly.
- Filter accounting: N/A — the defensive bad-grade filter removes zero rows.
- Join accounting: N/A — no transform join; dimension conformance is verified after export.
- Deduplication accounting: PASS — one source file per year/detail, no divergent natural-key collisions, and defensive dedup removes zero rows.
- Aggregation/unpivot accounting: PASS — subject blocks are reshaped without aggregation; every transformed source observation has one gold row.

## Reconciliation Checks

- Artifact freshness: PASS — source hashes, inventories, partitions, and manifests agree.
- Contract freshness: PASS — emitted contract and current parquet agree without `_metadata.json`.
- Year coverage: PASS — 2015-2019 and 2023 only; no fabricated gap years.
- Row preservation: PASS — full in-memory replay matched all 111,678 gold rows and values exactly.
- Column coverage: PASS — every era's keys and published metrics have lineage; banners, names, and RESA attributes are correctly excluded from the fact.
- Recode accuracy: PASS — grade/subject mappings and 0-100 to 0-1 percentage conversion are correct.
- Asian-family demographic recodes (§5b): N/A — no demographic field.
- Demographic mutual exclusivity (§5a): N/A.
- Demographic collision aggregation before dedup (§5): N/A.
- Fact-table column order (year -> geo -> demographic -> categoricals -> metrics, §1): PASS.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS.
- Canonical column vocabulary (§16): PASS — including `num_tested`, `num_sgp_received`, `grade_level`, `subject`, `_or_above`, and `sgp_received_rate`.
- Shared categorical utilities applied (§10a): PASS — both grade and subject shared normalizers run before export and are manifest-ledgered.
- Tidy long format (§9): PASS — subjects and grades are values; era variants are nullable metric columns.
- FK keys present in dimension tables (§13): PASS — all district and composite school keys resolve after promotions.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — the key metric is `sgp_median`; grade and subject correctly contribute to its grain.
- Standards compliance (catch-all for §1-§16 items not enumerated above): PASS — suppression, types, scales, geography nulling, partitions, and one-test-administration measure-family scope are sound.

## Spot Checks

### Check 1 — 2015 flat-header era

- Bronze: `GSGM_EOG_2015_School.xls`, AllGrades, key 6010177, ELA: tested 356, SGP received 343, received 96, median 43, proficient 22, developing 60, typical/high 59.
- Transform path: `_read_flat_sheet` -> `_finalize_sheet_frame`; compound key split and percentages divided by 100.
- Gold: 2015/601/0177/all/ELA = 356, 343, 0.96, 43, 0.22, 0.60, 0.59.
- Result: MATCH

### Check 2 — 2016 pivot-header era

- Bronze: `GSGM_EOG_2016_School_Level.xls`, AllGrades, key 6010177, ELA = 367 tested, 353 received, 96%, median 38, 24/58/53 percentages.
- Transform path: `_read_two_row_pivot_sheet` and shared finalizer.
- Gold: 2016/601/0177/all/ELA = 367, 353, 0.96, 38, 0.24, 0.58, 0.53.
- Result: MATCH

### Check 3 — 2017 reduced-subject era

- Bronze: `GSGM_EOG_2017_School_Level.xlsx`, AllGrades 6010177 ELA = 367, 359, 98%, median 51, 26/66/69 percentages.
- Transform path: pivot reader with ELA/math-only subject blocks and mixed-marker numeric casting.
- Gold: corresponding row = 367, 359, 0.98, 51, 0.26, 0.66, 0.69; no science/social-studies rows are fabricated.
- Result: MATCH

### Check 4 — 2018 split-key era

- Bronze: `GSGM_EOG_2018_School_Level.xlsx`, AllGrades System 601 / School 177, ELA = 395, 380, 96%, median 43, 25/65/56 percentages.
- Transform path: two-row header canonicalization, separate key formatting, suppression cast.
- Gold: 2018/601/0177/all/ELA = 395, 380, 0.96, 43, 0.25, 0.65, 0.56.
- Result: MATCH

### Check 5 — 2019 decimal-percentage era

- Bronze: `GSGM_EOG_2019_School_Level.xlsx`, AllGrades 601/0177 ELA = 374 tested, 366 received, 97.860963%, median 44, proficient 30.327869%, developing 69.398907%, typical/high 60.928962%.
- Transform path: sheet-inferred grade plus decimal percentage scaling.
- Gold: values = 374, 366, 0.97860963, 44, 0.30327869, 0.69398907, 0.60928962.
- Result: MATCH

### Check 6 — 2023 growth-band era

- Bronze: `SGP_EOG_Aggs_School_Level_2023.xlsx`, Grade4, 601/0177 ELA = 164 received, median 45.5, low/typical/high 39.024390/30.487805/30.487805.
- Transform path: pivot reader, sheet-derived grade, 2023 metric map, and percentage scaling.
- Gold: 164, 45.5, 0.3902439024, 0.3048780488, 0.3048780488; retired-era fields are NULL and bands sum to 1.
- Result: MATCH

### Check 7 — key promotion and empty cohort

- Bronze: early school keys encode bare charter/state systems (for example 2015 `7820110` and 2017 `7991893`); a 2016 cohort at 625/0107/grade 08 has zero tested, zero SGP received, and sentinel median 0.
- Transform path: `promote_charter_system_to_campus_district`, `_promote_state_school_rows`, then `_null_empty_cohort_sgp_median`.
- Gold: early rows use campus districts `7820110` and `7991893`; the zero cohort retains its zero counts but has `sgp_median=NULL`. Manifest accounts for 790 charter promotions, 174 state-school promotions, and 34 median masks.
- Result: MATCH

## Notes

- No prior review report was consulted. The bronze profile's broad claim that every state median is exactly 50 is not used as an invariant; current transform and contract correctly document published 49/51 exceptions.

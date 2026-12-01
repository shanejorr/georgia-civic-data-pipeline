# Data Review: dropout_rate_9_12

## Verdict

**Status**: NEEDS FIXES
**Must-fix count**: 1

Summary: Every bronze record matches gold by key and value; one source-backed exception makes the contract's suppression explanation inaccurate.

## Summary

- Review date: 2026-10-25
- Review mode: Contract-and-manifest-first, prioritizing the 2025 refresh
- Scope: bronze → transform.py → contract → validator → gold
- Artifact freshness: FRESH — all 15 current bronze SHA-256 checksums match the structure report; manifest, contract, and gold were emitted after the transform edit, and validation followed the manifest.

## Files Reviewed

- Transform: src/etl/education/gosa/dropout_rate_9_12/transform.py
- Contract: contracts/education/dropout_rate_9_12.odcs.yaml
- Bronze: all 15 CSV files under data/bronze/education/gosa/dropout_rate_9_12/, 2011–2025; especially 2024 and 2025
- Gold: all 45 Parquet files under data/gold/education/dropout_rate_9_12/year=2011 through year=2025
- Manifest: data/gold/education/dropout_rate_9_12/_transform_manifest.json
- Validation: data/gold/education/dropout_rate_9_12/_validation.json
- Supporting docs: bronze-data-structure.md, docs/codex-review-contract.md, docs/contract-creation.md, education domain conventions, data-cleaning standards, relevant shared utility conventions, and the three dimension tables. Prior review reports were not used.

## Contract Verification

- Schema/parquet column match: PASS — all 45 files have year, district_code, school_code, demographic, num_dropouts, dropout_rate in that order, with Int32/String/String/String/Int64/Float64 types.
- Column roles and grain: PASS — year plus geography and demographic form the natural key; aggregate geography is NULL at the appropriate detail level.
- Metric units and derived quality checks: PASS for stored values — num_dropouts is count, dropout_rate is proportion, and range SQL is present. FAIL for the universal suppression explanation in num_dropouts null_meaning.
- Categorical enums: PASS — 15 contract demographic values match manifest and gold; 2025 source has 14, without English learners.
- Detail levels and layout metadata: PASS — schools/districts/states, 2011–2025, year partitions, and path template match disk.
- Foreign-key descriptors: PASS — school uses the composite district_code/school_code key.
- Schema hash/version consistency: PASS — hash c579db0c0fb89ce1b3438bfe3381aa7ed0de2af6f694e1cd84aedf59c3122c16; version 1.0.0; year range 2011–2025. The refresh adds a year without changing fields.

## Validator Verification

- _validation.json fresh + passing: PASS — passed true; timestamp 2026-10-25T04:21:10Z follows manifest generated_at 2026-10-25T04:19:04Z.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all recorded checks have status pass.
- Validator warnings explained: N/A — no warnings recorded; heavy metric NULL rates match source suppression.
- §15b quality-check coverage: PASS — co-suppression, published count threshold, state partitions, the 2025 state exception, and the English-learner gap are covered by SQL.

## Manifest Verification

- Files processed coverage: PASS — exactly one current CSV per year, 2011–2025; 2011–2022 use era_2 and 2023–2025 use era_1. All 15 profile checksums match.
- Categorical and recode coverage: PASS — all 15 source demographic labels map one-to-one to canonical keys; State/District/School map exactly; both unmapped_count values are zero.
- Row-count reconciliation: PASS — 153,952 bronze rows = 153,952 gold rows; zero filtered and expansion factor 1 every year; 28 mislabeled 2022 rows reclassified and recorded.
- Metric stats sanity: PASS — 2025 has 2,412 published and 7,906 co-suppressed rows; published counts start at 10; rates range 0.002–0.455 after scaling. No nonnumeric unsuppressed values or count/rate co-suppression mismatch in any file.

## Row and Join Accounting

| Year | Bronze = gold | School | District | State | Duplicate keys |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2011 | 9,885 | 7,095 | 2,775 | 15 | 0 |
| 2012 | 9,960 | 7,170 | 2,775 | 15 | 0 |
| 2013 | 9,900 | 7,065 | 2,820 | 15 | 0 |
| 2014 | 9,990 | 7,095 | 2,880 | 15 | 0 |
| 2015 | 10,230 | 7,275 | 2,940 | 15 | 0 |
| 2016 | 10,275 | 7,335 | 2,925 | 15 | 0 |
| 2017 | 10,155 | 7,260 | 2,880 | 15 | 0 |
| 2018 | 10,500 | 7,380 | 3,105 | 15 | 0 |
| 2019 | 10,575 | 7,395 | 3,165 | 15 | 0 |
| 2020 | 9,940 | 6,916 | 3,010 | 14 | 0 |
| 2021 | 10,052 | 6,944 | 3,094 | 14 | 0 |
| 2022 | 10,122 | 7,000 | 3,108 | 14 | 0 |
| 2023 | 10,920 | 7,515 | 3,390 | 15 | 0 |
| 2024 | 11,130 | 7,605 | 3,510 | 15 | 0 |
| 2025 | 10,318 | 7,070 | 3,234 | 14 | 0 |

- Bronze file/year disposition: PASS — each file's school-year ending year agrees with its filename; all 2025 labels occur 737 times each. Source names, grades served, and report name are excluded as non-fact fields.
- Filter accounting: N/A — no source rows are filtered.
- Join accounting: N/A within transform — it performs no joins. Independent 2025 anti-joins found zero unmatched district, composite school, or demographic keys; dimension keys are unique.
- Deduplication accounting: PASS — zero duplicate natural keys before dedup in every year, including after 2022 reclassification; no row is collapsed.
- Aggregation/unpivot accounting: N/A — source already has one fact per row, with official district and state rows. No collapsed-row formula exists. The only metric calculation is PROGRAM_PERCENT / 100.
- Independent value ledger: PASS — independent multisets of (year, detail, district, school, demographic, count, rate) match all 153,952 rows at the source's one-decimal percentage precision; zero missing or extra rows. Binary floating point differences in the first comparison disappeared at that precision.

## Reconciliation Checks

- Artifact freshness: PASS — bronze profile, manifest file inventory, gold partitions, and validation chronology agree.
- Contract freshness: PASS — emitted schema matches Parquet and current transform; no legacy metadata dependency.
- Year coverage: PASS — 2011–2025, no missing or unexpected year.
- Row preservation: PASS — all rows preserved, including 2025 school-only charter 7820620; no district row synthesized.
- Column coverage: PASS — LONG_SCHOOL_YEAR → year; source codes → geography; source label → demographic; PROGRAM_TOTAL → count; PROGRAM_PERCENT → rate. Other source fields have justified exclusions.
- Recode accuracy: PASS — all map entries and actual source distinct values agree.
- Asian-family demographic recodes (§5b): PASS — explicit combined Asian/Pacific Islander source label and no separate Pacific Islander label; complete state race sums in 2011, 2022, and 2024.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): PASS — only the combined Asian/Pacific Islander bucket is emitted.
- Demographic collision aggregation before dedup (§5): N/A — one-to-one mapping and no duplicate natural keys.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS.
- Forbidden columns absent (topic, detail_level, names, census IDs, §11/§12): PASS.
- Canonical column vocabulary (§16): PASS — num_dropouts and dropout_rate.
- Shared categorical utilities applied (§10a): N/A — no grade_level or subject column.
- Tidy long format (§9): PASS — demographics are row values.
- FK keys present in dimension tables (§13): PASS — independently checked 2025, including composite school key; full-history validator passes.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS.
- Standards compliance: PASS for stored keys, values, types, scale, suppression NULLs, and layout; one authored null explanation needs correction.

## Spot Checks

### Check 1 — early-era blank suppression

- Bronze: 2011 CSV line 3, district 7991894, Not Economically Disadvantaged, blank count/percent.
- Transform path: lines 383–413 and 491–512; map label, cast blank metrics to NULL, null aggregate school key.
- Gold: 2011 districts.parquet, district 7991894, not_economically_disadvantaged, both metrics NULL.
- Result: MATCH — preserved.

### Check 2 — 2022 mislabeled aggregate

- Bronze: 2022 CSV line 9844, School / district 7830627 / school ALL, Female, TFS/TFS; 14 such rows here and 14 for district 7830636.
- Transform path: lines 310–342 and 481–486 reclassify sentinel-bearing rows to district; lines 547–561 retain and null geography.
- Gold: 2022 districts.parquet, 7830627 / female, school NULL, both metrics NULL. All 28 remain.
- Result: MATCH — reclassified without aggregation or loss.

### Check 3 — 2025 state total and suppression

- Bronze: 2025 CSV lines 10306–10307, state ALL Students = 14,129 / 2.4 and American Indian/Alaskan = TFS/TFS.
- Transform path: lines 383–413 and 491–512 map, null state geography, and scale the rate.
- Gold: 2025 states.parquet, all = 14,129 / 0.024 and native_american = NULL/NULL. Published race counts sum to 14,084; gender, economic, and disability partitions each sum to 14,129.
- Result: MATCH for values and suppression. The 45 race gap challenges the contract's below-10 explanation.

### Check 4 — 2025 school-only charter

- Bronze: 2025 CSV line 9284, district 7820620, school 0620, ALL Students = 22 / 9.6; no district row for this code.
- Transform path: lines 353–380 log the missing district aggregate without synthesizing one; lines 491–512 scale the rate.
- Gold: 2025 schools.parquet, 7820620 / 0620 / all = 22 / 0.096; no 2025 district row.
- Result: MATCH — preserved, no fabricated rollup.

### Check 5 — 2025 subgroup and TFS

- Bronze: 2025 CSV line 8372, 761 / 0182, Students Without Disability = 35 / 2.8; line 7708, 741 / 1052, Hispanic = TFS/TFS.
- Transform path: lines 383–413 and 491–512 normalize labels, preserve codes, scale rates, and null TFS.
- Gold: 2025 schools.parquet, 761 / 0182 / students_without_disabilities = 35 / 0.028; 741 / 1052 / hispanic = NULL/NULL.
- Result: MATCH — preserved.

## Required Fixes

### Fix 1: Remove the unsupported universal suppression reason

- **Severity**: MEDIUM
- **Issue**: The emitted num_dropouts null_meaning says every suppressed cell is below the n=10 threshold. The 2025 statewide native_american cell is suppressed for an undocumented reason; the published race counts leave a gap of 45. Telling API consumers that this NULL means fewer than 10 students is unsupported and likely false.
- **Evidence**: Bronze dropout_rate_9_12_2025.csv line 10307 reports state American Indian/Alaskan as TFS/TFS, while line 10306 reports 14,129 total dropouts; five published race counts sum to 14,084. Gold year=2025/states.parquet faithfully retains the NULL row and 45 gap. Transform lines 687–690 emit “cell below the n=10 reporting threshold” and lines 731–739 present that rule as the blanket suppression explanation, even though the transform's own 2025 exception notes the cause is undocumented.
- **Location**: src/etl/education/gosa/dropout_rate_9_12/transform.py:687
- **Suggested fix**: Revise the num_dropouts null_meaning and limitations text in write_data_dictionary() to say NULL means publisher suppression (blank or TFS), describe the n<10 threshold as the usual policy rather than an explanation for every cell, and state that the 2025 statewide Native American suppression has no documented cause. Keep both 2025 metrics NULL; do not infer or publish 45 as this subgroup's count.

## Notes

- The 45 difference is deduced from the publisher's race buckets and total; it is not a published value for the suppressed subgroup.
- The required fix changes authored contract prose in transform.py. Re-running the transform will re-emit the contract and validation; the numeric gold transformation already reconciles exactly.

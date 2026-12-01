# Data Review: graduation_rate_4_year_cohort

## Verdict

**Status**: NEEDS FIXES
**Must-fix count**: 1

Summary: The 2025 refresh reconciles exactly from bronze to gold. One pre-existing contract flag misstates how to interpret published zeros in 2004–2009.

## Summary

- Review date: 2026-10-24 (America/New_York)
- Review mode: Contract-and-manifest-first, prioritizing 2025 and the revised 2024 file
- Scope: bronze → transform.py → ODCS contract → generic validator → served gold
- Artifact freshness: FRESH — all 22 bronze SHA-256 hashes match the structure report. The transform predates manifest generation at 2026-10-25T03:37:45Z; the passing validation follows at 03:38:37Z.
- Independent full-key-and-value reconciliations found zero missing, extra, or mismatched rows in 2025 (12,494 rows), revised 2024 (13,256), and 2023 (13,075).

## Files Reviewed

- Transform: src/etl/education/gosa/graduation_rate_4_year_cohort/transform.py
- Contract: contracts/education/graduation_rate_4_year_cohort.odcs.yaml
- Bronze: all 22 graduation_rate_4_year_cohort_YYYY.csv/.xls files under data/bronze/education/gosa/graduation_rate_4_year_cohort/ (2004–2025); direct value inspection across the six source schema eras
- Gold: all 66 year=YYYY/{states,districts,schools}.parquet files under data/gold/education/graduation_rate_4_year_cohort/
- Manifest: data/gold/education/graduation_rate_4_year_cohort/_transform_manifest.json
- Validation report: data/gold/education/graduation_rate_4_year_cohort/_validation.json
- Supporting references: the topic bronze-data-structure.md; docs/codex-review-contract.md; docs/contract-creation.md; the data-cleaning-standards skill and code-review checklist; the bronze, transform, Claude-review, fix, and full-pipeline skill instructions; AGENTS.md, CLAUDE.md, and src/etl/education/CLAUDE.md. No previous review report was read.

## Contract Verification

- Schema/parquet column match: PASS — all 66 files have year, district_code, school_code, demographic, num_graduates, num_cohort, graduation_rate in contract order. The 2025 types are Int32, Utf8, Utf8, Utf8, Int64, Int64, Float64.
- Column roles and grain: PASS — the primary key is year plus two geography keys and demographic; the geography NULLs identify state and district aggregates.
- Metric units and derived quality checks: PASS — two count components and the 0–1 proportion key metric have derived range checks. Twelve authored topic checks cover count/rate reconciliation, co-suppression, state partitions, source threshold, era-specific subgroups, and charter parent codes.
- Categorical enums: PASS — the contract's 18 demographic values cover history; 2025 has 17, with no english_learners. Manifest unmapped counts are zero.
- Detail levels and layout metadata: PASS — schools, districts, states; partition year; year range 2004–2025; no gap; path template matches disk.
- Foreign-key descriptors: PASS — district_code, composite (district_code, school_code), and demographic target the correct dimensions. Their key sets have zero duplicates and zero unmatched 2025 fact keys.
- Schema hash/version consistency: PASS — version 1.0.0 and hash d58fde7781dfaec406fb52e58bc8fafc339d6eaac0cb222f1d580e3a1010e568 match the approved 2024 contract; the new year changes coverage, not the schema.
- Null semantics: FAIL — zero_is_real: true conflicts with the source and contract prose for 2004–2009. See Fix 1.

## Validator Verification

- _validation.json fresh + passing: PASS — passed=true at 2026-10-25T03:38:37Z, after the manifest.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 23 passed and zero failed, including all 17 contract SQL checks.
- Validator warnings explained: PASS — its one warning lists eight older-year NULL spikes: 2004 includes many schools without graduating cohorts; the 2012–2016 files lack TOTAL_COUNT and correctly produce all-NULL num_cohort. No 2025 warning.
- §15b quality-check coverage: PASS — rate/count, co-null, subgroup partition, and source shape invariants are authored. Official district and state rows are source observations, not computed school rollups.

## Manifest Verification

- Files processed coverage: PASS — each of 22 current source files is listed with its actual year, columns, and row count. The 2025 entry is tidy_2023_2025, 12,494 rows, 12 columns. All 22 source hashes agree with the bronze profile. Direct raw and parsed row counts match for every file; no read_loss event exists.
- Categorical and recode coverage: PASS — every observed detail-level and demographic label maps; no fallback/unmapped values. The 2025 source explicitly says Asian/Pacific Islander and lacks Limited English Proficient.
- Row-count reconciliation: PASS — every annual manifest gold count equals parquet. Wide files expand 15 demographic triplets per valid entity. The 2004 malformed entity and 50 identical twins account for 1 filtered source row and 750 deduplicated expanded rows; two 2009 twins account for 30 more. Every tidy row survives one for one.
- Metric stats sanity: PASS — 2025 has 6,295 published graduates/rates and 6,573 published cohorts, matching source TFS counts of 6,199/6,199/5,921. Published 2025 ranges: graduates 10–123,911, cohort 10–142,070, rate 0.0628–1.0.

## Row and Join Accounting

Each year has one source file. Gold detail counts below are state / district / school.

| Year | Bronze | Gold | Detail counts |
| --- | ---: | ---: | ---: |
| 2004 | 2,271 | 33,300 | 15 / 2,730 / 30,555 |
| 2005 | 522 | 7,830 | 15 / 2,655 / 5,160 |
| 2006 | 530 | 7,950 | 15 / 2,655 / 5,280 |
| 2007 | 535 | 8,025 | 15 / 2,655 / 5,355 |
| 2008 | 550 | 8,250 | 15 / 2,775 / 5,460 |
| 2009 | 561 | 8,385 | 15 / 2,805 / 5,565 |
| 2010 | 576 | 8,640 | 15 / 2,790 / 5,835 |
| 2011 | 9,675 | 9,675 | 15 / 2,760 / 6,900 |
| 2012 | 9,900 | 9,900 | 15 / 2,775 / 7,110 |
| 2013 | 9,873 | 9,873 | 15 / 2,805 / 7,053 |
| 2014 | 9,836 | 9,836 | 15 / 2,805 / 7,016 |
| 2015 | 9,960 | 9,960 | 15 / 2,835 / 7,110 |
| 2016 | 10,155 | 10,155 | 15 / 2,910 / 7,230 |
| 2017 | 10,190 | 10,190 | 15 / 2,925 / 7,250 |
| 2018 | 12,508 | 12,508 | 18 / 3,623 / 8,867 |
| 2019 | 12,963 | 12,963 | 18 / 3,687 / 9,258 |
| 2020 | 13,001 | 13,001 | 18 / 3,727 / 9,256 |
| 2021 | 12,176 | 12,176 | 17 / 3,535 / 8,624 |
| 2022 | 13,091 | 13,091 | 18 / 3,811 / 9,262 |
| 2023 | 13,075 | 13,075 | 18 / 3,807 / 9,250 |
| 2024 | 13,256 | 13,256 | 18 / 3,953 / 9,285 |
| 2025 | 12,494 | 12,494 | 17 / 3,719 / 8,758 |

- Bronze file/year disposition: PASS — no skipped source file, overlapping year, unexplained gold partition, or empty detail file.
- Filter accounting: PASS — the sole malformed 2004 source row has SysSchoolID='0"' and no delimiter, so it cannot yield geography; the transform records its removal. No 2025 row is filtered.
- Join accounting: PASS — the transform performs no data join. The three dimension validation joins have unique right keys; for 2025, zero unmatched district codes (235 distinct), school pairs (523), or demographics (17). No join can multiply the transform's rows.
- Deduplication accounting: PASS — 2004 has 50 duplicated SysSchoolID groups and 2009 has two, each a pair with all 45 metrics identical after numeric casts. Their 750 and 30 expanded extra rows are logged. The 2025 source and gold each have zero natural-key duplicates.
- Aggregation/unpivot accounting: PASS — 15 wide-era triplets yield 15 rows per valid entity. The transform computes no aggregate from several different source rows; district/state aggregates arrive from bronze. For a collapsed-row trace, both 2009 768:ALL twins contain all-students rate/graduates/cohort 0/0/0; the one gold district/all row is 0.0/0/0. Only the dimension name differs.
- 2025 category ledger: PASS — ten labels occur on 758 entities, seven on 702; 56 fully suppressed entities lack those seven labels in bronze and gain no fabricated gold rows. All 6,199 TFS graduate/rate pairs become NULL. Cohort survives on 278 of those rows: 213 school, 65 district.

## Reconciliation Checks

- Artifact freshness: PASS — source hashes, chronology, years, file columns, and partitions agree.
- Contract freshness: PASS — the current contract describes 2025 and matches parquet, apart from the historical zero flag in Fix 1.
- Year coverage: PASS — 2004–2025; the sole 2025 source LONG_SCHOOL_YEAR value 2024-25 resolves to 2025.
- Row preservation: PASS — exact full-row reconciliation for 2023–2025 and explained 22-year row ledger.
- Column coverage: PASS — source district/school IDs, subgroup label, graduate count, cohort, and percent feed the seven gold fields; year is filename-derived and checked against LONG_SCHOOL_YEAR in tidy files. Source name and grade-span fields are dimension attributes, and #RPT_NAME is a guarded constant. Missing TOTAL_COUNT in 2012–2016 correctly yields NULL, never an estimate.
- Recode accuracy: PASS — 2025 American Indian/Alaskan, Multi-Racial, Students With Disability, and all other labels map correctly; TFS becomes NULL and percent divides by 100.
- Asian-family demographic recodes (§5b): PASS — old bare Asian is mapped to combined asian_pacific_islander; 2025 gives the explicit combined label. The six 2025 state race buckets sum exactly to all-students 123,911 graduates and 142,070 cohort.
- Demographic mutual exclusivity (§5a): PASS — no synthesized combined row alongside Asian-only/Pacific-Islander-only values; all is the published total.
- Demographic collision aggregation before dedup (§5): N/A — no within-file raw-label collision shares a natural key; dedup only removes metric-identical source twins.
- Fact-table column order (§1): PASS — year, geography, demographic, metrics.
- Forbidden columns absent (§11/§12): PASS — no topic, detail_level, entity names, grade span, or census ID in fact parquet.
- Canonical column vocabulary (§16): PASS — num_graduates, num_cohort, graduation_rate.
- Shared categorical utilities (§10a): N/A — no grade_level or subject fact column.
- Tidy long format (§9): PASS — subgroup is a row value in gold.
- FK keys present in dimensions (§13): PASS — direct 2025 check and full-history validator; school FK is composite.
- Contract-driven API semantics: FAIL — the emitted zero_is_real flag tells the API to describe historical zeros as real; row grain, filters, and joins are otherwise correct.
- Standards compliance: FAIL — only era-specific machine-readable zero semantics need correction. Numeric data, suppression NULLs, key types, geography, and official rollups conform.

## Spot Checks

### Check 1 — 2025 state total

- Bronze: 2025.csv, State / ALL / ALL / Grad Rate -ALL Students, school year 2024-25: graduates 123,911; percent 87.22; cohort 142,070.
- Transform path: transform_file() verifies the year; _transform_tidy() nulls aggregate keys and divides the percent by 100.
- Gold: year=2025/states.parquet, all: 123,911; 0.8722; 142,070.
- Result: MATCH — preserved and scaled.

### Check 2 — 2025 partial suppression

- Bronze: 2025.csv, District / 616 / ALL / Grad Rate -Migrant: TFS / TFS / 11.
- Transform path: read_bronze_file() nulls TFS; _transform_tidy() retains the cohort and nulls district-level school_code.
- Gold: year=2025/districts.parquet, 616 / migrant: num_graduates=NULL, graduation_rate=NULL, num_cohort=11.
- Result: MATCH — partial information retained.

### Check 3 — 2025 new charter

- Bronze: 2025.csv, School / 7820620 / 0620 / Grad Rate -ALL Students: 20 / 28.57 / 70; no District / 7820620 record.
- Transform path: _transform_tidy() preserves the seven-digit code and creates no district rollup.
- Gold: year=2025/schools.parquet has 7820620 / 0620 / all = 20 / 0.2857 / 70 and 17 school subgroup rows; district parquet has zero rows for 7820620.
- Result: MATCH — no fabricated rollup.

### Check 4 — 2025 foster and low rate

- Bronze: state Foster = 221 / 50.11 / 441; Mountain Education 7820108/0108 Hispanic = 14 / 6.28 / 223.
- Transform path: _transform_tidy() normalizes demographics and scales rates.
- Gold: state foster_care = 221 / 0.5011 / 441; school 7820108/0108/hispanic = 14 / 0.0628 / 223.
- Result: MATCH — the published low rate is kept.

### Check 5 — old wide eras and Asian/PI

- Bronze: 2004.csv state ALL:ALL has all-students 65.4/65,124/99,535 and Asian 76.6/2,059/2,687; 2007.xls state has GradRate_Pa/Na/Sa = 86.2/2,671/3,100.
- Transform path: _transform_wide() unpivots triplets, relabels wide Asian to the combined bucket, scales rates, and nulls state geography.
- Gold: 2004 state/all = 0.654/65,124/99,535; 2004 state/asian_pacific_islander = 0.766/2,059/2,687; 2007 state/asian_pacific_islander = 0.862/2,671/3,100.
- Result: MATCH.

### Check 6 — missing cohort, dedup, and intentional filter

- Bronze: 2012.csv state/all = 87,133 graduates, 69.73 percent, with no TOTAL_COUNT column; two 2009.xls 768:ALL rows share 0/0/0 metrics; 2004.csv has one invalid ID 0" without a colon.
- Transform path: _transform_tidy() emits NULL cohort; _transform_wide() expands the twins and dedup retains one; its explicit malformed-ID filter records the 2004 removal.
- Gold: 2012 state/all = 87,133 / 0.6973 / NULL; one 2009 district 768/all at 0/0/0. The 2004 ledger is (2,271 - 1) × 15 - (50 × 15) = 33,300 rows.
- Result: MATCH — no estimated denominator or unexplained loss.

## Required Fixes

### Fix 1: Mark pre-2010 zeros as ambiguous in the contract

- **Severity**: MEDIUM
- **Issue**: The emitted machine-readable null_semantics.zero_is_real: true says a published zero is always real. The 2004–2009 source instead used literal zeros for cells that may be suppressed, as the transform and contract prose acknowledge. API consumers therefore receive an incorrect interpretation of historical gold zeros, although the stored numeric values faithfully match the source.
- **Evidence**: Bronze graduation_rate_4_year_cohort_2005.csv has SysSchoolID=644:177, all-students rate/graduates/cohort 0/0/11; gold year=2005/schools.parquet at 644/0177/all retains graduation_rate=0.0, num_graduates=0, num_cohort=11. Gold has 1,860 zero rates in 2005. The source/transform explicitly say some 2004–2009 zero cells may encode suppression, whereas the current contract says zero_is_real: true. src/api/router_factory.py renders that flag as “zero is a real value.”
- **Location**: src/etl/education/gosa/graduation_rate_4_year_cohort/transform.py:877 (write_data_dictionary() call)
- **Suggested fix**: Pass zero_is_real_from_year=2010 to write_data_dictionary(), regenerate the contract, and verify that earlier zeros are marked potentially suppressed while zeros from the marker/NULL era are real. Gold values and schema version need no change.

## Notes

- The 2025 source data itself passes. Fix 1 is a historical contract-semantics defect identified during the refresh audit.
- The 2004 CSV reader warns about a malformed chunk but records raw_rows=parsed_rows=2,271; its only in-band corrupt row is explicitly filtered.
- No numerical source-row aggregation formula exists; the 2009 identical-twin trace tests the only collapse.

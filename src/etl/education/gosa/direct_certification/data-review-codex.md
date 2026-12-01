# Data Review: direct_certification

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: Every FY2025 source row, key, and metric matches gold; no bronze-to-gold accuracy defect was found.

## Summary

- Review date: 2026-10-25
- Review mode: Contract-and-manifest-first, followed by an independent full row-and-value comparison across all 24 files, with extra FY2025 checks.
- Scope: bronze -> transform.py -> contract -> validator -> gold.
- Artifact freshness: FRESH — all 24 bronze SHA-256 hashes match the structure report. The manifest was generated at 2026-10-25T13:42:24.627997+00:00; passing validation followed at 2026-10-25T13:47:22.156389+00:00. The contract was emitted after the current transform file modification time.

## Files Reviewed

- Transform: src/etl/education/gosa/direct_certification/transform.py
- Contract: contracts/education/direct_certification.odcs.yaml
- Bronze files: all 12 district and 12 school CSV/XLS files for FY2014-FY2025 under data/bronze/education/gosa/direct_certification/.
- Gold files: all 28 Parquet files under data/gold/education/direct_certification/year=*/.
- Manifest: data/gold/education/direct_certification/_transform_manifest.json
- Validation report: data/gold/education/direct_certification/_validation.json
- Supporting docs: bronze-data-structure.md, docs/codex-review-contract.md, docs/contract-creation.md, data-cleaning standards, and education ETL conventions. Existing reviewer reports were not consulted.

## Contract Verification

- Schema/parquet column match: PASS — all 28 files have year, district_code, school_code, direct_cert_rate, num_direct_cert_students, num_k12_students in that order, typed Int32/String/String/Float64/Int64/Int64.
- Column roles and grain: PASS — year and the two geography keys define the grain. Geography keys are null at the published aggregate levels. direct_cert_rate is the key metric; the two counts are numerator and denominator components.
- Metric units and derived quality checks: PASS — the rate is a bounded 0-1 proportion; counts have count units. Derived range checks and authored count, geography, and cross-level checks are present.
- Categorical enums: N/A — no fact categorical or demographic field exists in either source family.
- Detail levels and layout metadata: PASS — schools and districts exist for FY2014-FY2025; states for FY2022-FY2025 only. Default detail, year partition, path template, local server, available years, and year_range 2014-2025 agree.
- Foreign-key descriptors: PASS — district uses district_code; school uses composite (district_code, school_code).
- Schema hash/version consistency: PASS — version 1.0.0 and hash 335e0faaae4e3eedca087da3c4a83fcc6a87ca2038581d1be65f7d453782ce4b are unchanged from the pre-refresh contract. The new year adds no schema field or value.

## Validator Verification

- _validation.json fresh + passing: PASS — passed true; its timestamp follows manifest generation by about five minutes.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 24 checks passed, zero failed; all 17 contract quality SQL checks passed.
- Validator warnings explained: N/A — zero warnings.
- §15b quality-check coverage (cross-column invariants authored): PASS — checks cover count presence and absence by era, positive denominator, numerator within denominator, rate/count agreement, state placement, state/district equality, and district/school equality.

## Manifest Verification

- Files processed coverage: PASS — exactly 24 current bronze files appear once each. FY2025 district and school files record 235 and 2,319 rows with their actual six- and nine-column count-bearing schemas.
- Categorical and recode coverage: PASS — categorical_mappings is empty appropriately. Year, code, rate, and count conversions were checked directly.
- Row-count reconciliation: PASS — total_bronze = total_gold = 30,090, total_filtered = 0, and expansion factor = 1.0 in each year. FY2025 has 2,554 rows: 234 districts, one published state, and 2,319 schools.
- Metric stats sanity: PASS — FY2025 rate range 0.025-1.000, zero metric nulls. Counts are null through FY2019 because those columns did not exist in the source. The FY2025 decline from FY2024 occurs in bronze and is documented in the contract.
- Read loss: PASS — no read-loss events appear in the manifest; direct source reads reproduce every file count. The 2017/2018 methodology note and real header are not observations.

## Row and Join Accounting

| Fiscal year | District source | School source | Gold district/state/school |
| --- | ---: | ---: | ---: |
| 2014 | 198 | 2,261 | 198 / 0 / 2,261 |
| 2015 | 198 | 2,254 | 198 / 0 / 2,254 |
| 2016 | 203 | 2,247 | 203 / 0 / 2,247 |
| 2017 | 207 | 2,290 | 207 / 0 / 2,290 |
| 2018 | 213 | 2,297 | 213 / 0 / 2,297 |
| 2019 | 214 | 2,299 | 214 / 0 / 2,299 |
| 2020 | 215 | 2,296 | 215 / 0 / 2,296 |
| 2021 | 221 | 2,302 | 221 / 0 / 2,302 |
| 2022 | 223 | 2,308 | 222 / 1 / 2,308 |
| 2023 | 227 | 2,310 | 226 / 1 / 2,310 |
| 2024 | 235 | 2,318 | 234 / 1 / 2,318 |
| 2025 | 235 | 2,319 | 234 / 1 / 2,319 |

- Bronze file/year disposition: PASS — all 30,090 source rows have distinct normalized natural keys; all occur once in gold. An independent comparison found zero missing or extra keys and zero discrepancies in any of the three metrics. SYSTEM_NAME and SCHOOL_NAME are dimension attributes. The redundant sys_sch equals concatenated source IDs in all 2,319 FY2025 school rows.
- Filter accounting: N/A — no source observation is filtered. The 2017/2018 note and header rows are sheet metadata.
- Join accounting: N/A within the transform — there are no joins or lookups. For serving, FY2025 has zero unmatched fact keys against the district dimension or composite school dimension; right-side keys are unique and left joins preserve all 234 district and 2,319 school rows.
- Deduplication accounting: PASS — no file has duplicate normalized keys, combined keys are unique before deduplication, and defensive deduplication removes zero rows.
- Aggregation/unpivot accounting: N/A — no rows are collapsed or unpivoted. The state row is published as SYSTEM_ID=999. Independently, FY2025's five Appling County schools sum to 2,014 certified of 3,194 K-12 students, matching the published district row; 2,014 / 3,194 = 0.630557, consistent with source 63.1% and gold 0.631. All 234 FY2025 districts match their school sums. The published state counts, 805,571 / 1,695,167, match the sums at both other levels.

## Reconciliation Checks

- Artifact freshness: PASS — 24 documented SHA-256 hashes, source inventory, manifest inventory, and gold partitions agree.
- Contract freshness: PASS — current transform declaration, ODCS contract, and Parquet schema agree; no _metadata.json dependency.
- Year coverage: PASS — FY2014-FY2025, with one state source/gold row per year in FY2022-FY2025.
- Row preservation: PASS — complete 30,090-row key-and-metric reconciliation, including all 2,554 FY2025 rows.
- Column coverage: PASS — SCHOOL_YEAR/FISCAL_YEAR feed year; SYSTEM_ID and SCHOOL_ID feed FKs; direct_cert_perc and both K12 count columns feed all three metrics. Names and redundant sys_sch are valid fact exclusions.
- Recode accuracy: PASS — all CSV/XLS eras, including shifted headers and FY2020 count introduction, reconcile. Rates divide by 100 and round to three decimals; leading zeros are retained or added correctly.
- Asian-family demographic recodes (§5b): N/A — no demographic breakdown.
- Demographic mutual exclusivity (§5a): N/A — no demographic breakdown.
- Demographic collision aggregation before dedup (§5): N/A — no demographic breakdown.
- Fact-table column order (§1): PASS — year, geography keys, metrics.
- Forbidden columns absent (§11/§12): PASS — no names, sys_sch, topic, detail_level, or crosswalk IDs in gold Parquet.
- Canonical column vocabulary (§16): PASS — descriptive count names and direct_cert_rate on the 0-1 scale.
- Shared categorical utilities applied (§10a): N/A — no grade or subject field.
- Tidy long format (§9): PASS — one observation per natural key, with no year or subgroup encoded as a metric column.
- FK keys present in dimension tables (§13): PASS — zero FY2025 unmatched district or composite school keys; dimension keys are unique.
- Contract-driven API semantics: PASS — FK descriptors, row grain, and implicit detail-level filenames agree with gold; no topic categorical filters.
- Standards compliance: PASS — types, geography nulling, metric scale, no suppression, partitioning, manifest, and validation agree.

## Spot Checks

### Check 1: Earliest CSV era

- Bronze: direct_certification_school_2014.csv, source row 2: SCHOOL_YEAR=2014, SYSTEM_ID=601, SCHOOL_ID=0103, direct_cert_perc=30; no count columns.
- Transform path: transform.py:280-345 selects SCHOOL_YEAR, preserves/pads keys, divides by 100, and emits null counts.
- Gold: year=2014/schools.parquet, (601,0103): rate 0.300, both counts null.
- Result: MATCH — preserved.

### Check 2: Shifted-header XLS era

- Bronze: direct_certification_school_2017.xls, first observation after note and header: SYSTEM_ID=601, SCHOOL_ID=103, direct_cert_perc=36.4.
- Transform path: transform.py:229-255 promotes the real header; transform.py:280-345 pads code and scales rate.
- Gold: year=2017/schools.parquet, (601,0103): rate 0.364, both counts null.
- Result: MATCH — preserved.

### Check 3: Count-bearing era

- Bronze: direct_certification_school_2020.xls, first observation: (601,103), direct_cert_perc=31, certified count 303, K-12 count 978.
- Transform path: transform.py:303-342 scales rate and copies both counts.
- Gold: year=2020/schools.parquet, (601,0103): 0.310, 303, 978.
- Result: MATCH — preserved.

### Check 4: FY2025 school and charter IDs

- Bronze: direct_certification_school_2025.xls: first row (601,103) has 56.6%, 573, 1,013; Spring Creek Charter Academy (7830624,624) has 57.4%, 272, 474.
- Transform path: transform.py:325-342 scales rates, pads school IDs, and retains seven-digit charter district codes.
- Gold: year=2025/schools.parquet: (601,0103) = 0.566, 573, 1,013; (7830624,0624) = 0.574, 272, 474.
- Result: MATCH — both preserved.

### Check 5: FY2025 district and published state

- Bronze: direct_certification_district_2025.xls, source row 2 Appling County (601): 63.1%, 2,014, 3,194; final row SYSTEM_ID=999, State of Georgia: 47.5%, 805,571, 1,695,167.
- Transform path: transform.py:465-520 maps metrics and tags 999 as state; transform.py:643-651 nulls its geography keys.
- Gold: year=2025/districts.parquet (601,NULL) = 0.631, 2,014, 3,194; year=2025/states.parquet (NULL,NULL) = 0.475, 805,571, 1,695,167.
- Result: MATCH — both published rows preserved, with no synthetic aggregate.

## Needs Follow-up

- The authored district_counts_equal_school_sums SQL uses an inner join, so it would not flag a future district-year with no school-side match. FY2025 has zero such cases and there is no current data error. A later transform maintenance pass could add a left-join coverage assertion.

## Notes

- No Required Fixes section appears because no must-fix issue was proved.
- This review verifies the local bronze, manifest, contract, validation report, dimensions, and gold. It does not independently authenticate the publisher's historical downloads or external methodology footnote.

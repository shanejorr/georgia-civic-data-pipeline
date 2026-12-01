# Data Review: k12_expenditures

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: The refreshed 2025 expenditure rows and both monetary values match the shared bronze source exactly; all 15 years reconcile without loss, duplication, or unexplained recoding.

## Summary

- Review date: 2026-10-24
- Review mode: Contract-and-manifest-first
- Scope: shared bronze -> shared builder and topic transform -> contract -> validator -> gold accuracy review, prioritizing school year 2024-25 (gold year 2025)
- Artifact freshness: FRESH — all 15 current bronze SHA-256 hashes match the 2026-10-24 bronze profile; the transform and shared builder predate the manifest (2026-10-25 01:49:50 UTC), and passing validation is later (01:55:17 UTC). The 2025 gold partition and contract were emitted with the manifest.
- The topic is derived from data/bronze/education/gosa/revenues_and_expenditures/, as BRONZE_DIR in the shared builder specifies. There is no topic-named bronze directory.

## Files Reviewed

- Transform: src/etl/education/gosa/k12_expenditures/transform.py
- Shared bronze logic: src/etl/education/gosa/_revenues_expenditures_shared.py
- Contract: contracts/education/k12_expenditures.odcs.yaml
- Bronze files: all 15 revenues_and_expenditures_YYYY.csv files, 2011-2025, in data/bronze/education/gosa/revenues_and_expenditures/
- Gold files: all 45 schools.parquet, districts.parquet, and states.parquet files under data/gold/education/k12_expenditures/year=2011 through year=2025
- Manifest: data/gold/education/k12_expenditures/_transform_manifest.json
- Validation report: data/gold/education/k12_expenditures/_validation.json
- Supporting docs: docs/codex-review-contract.md; docs/contract-creation.md; the shared bronze-data-structure.md; repo ETL standards and education domain conventions. Prior review reports were not read.

## Contract Verification

- Schema/parquet column match: PASS — all gold files have, in order, year Int32; district_code, school_code, expenditure_function String; expenditure_amount and expenditure_per_pupil Float64. The six contract properties agree.
- Column roles and grain: PASS — year, two geography FKs, and expenditure_function form the natural key. All 518,705 gold rows have unique keys, including at their implicit detail levels. State and district geography nulling is correct.
- Metric units and derived quality checks: PASS — both signed dollar fields have unit currency. Negative published adjustments remain intact. Nine authored SQL checks include 11-function completeness at each detail level, state/district reconciliation, and monetary null rules; all passed.
- Categorical enums: PASS — the 11 contract values equal the 11 explicit source label mappings, manifest values, and actual gold values. The source spelling School food Services correctly becomes school_food_services.
- Detail levels and layout metadata: PASS — schools, districts, states in every year, year partitions 2011-2025, default schools, and path template agree with disk.
- Foreign-key descriptors: PASS — district_code targets districts; school_code targets the composite (district_code, school_code) school key. Direct anti-joins found zero missing district or school keys in 2024 and 2025, and the validator passed foreign_keys for all years.
- Schema hash/version consistency: PASS — version 1.0.0 and schema_hash f87003f1c86b66a23d9bbff2d9be52e9cc0d51ab3dc8843636c6532f81ebee6c are unchanged from the pre-refresh contract. The change extends year_range from 2011-2024 to 2011-2025 without changing schema.

## Validator Verification

- _validation.json fresh + passing: PASS — timestamp 2026-10-25 01:55:17 UTC follows manifest generation at 01:49:50 UTC; passed is true.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all 24 checks passed, including contract_parquet_schema, grain_uniqueness, contract_quality_sql, foreign_keys, and canonical_vocabulary.
- Validator warnings explained: N/A — no warnings were reported.
- §15b quality-check coverage (cross-column invariants authored): PASS — all 11 functions are required for every published state, district, and school entity; the state-to-standard-district amount relation is checked by era; NULL and verbatim per-pupil artifacts are constrained.

## Manifest Verification

- Files processed coverage: PASS — the manifest lists each of the 15 current CSVs once with the correct source row count, year, column set, and schema era; 2025 is era_1 with 39,163 rows and 12 columns. No bronze CSV is omitted or unexpectedly included.
- Categorical and recode coverage: PASS — source distinct labels exhaust the 11-function map; detail-level mappings include both 2023-2024 DOE OTHER routes. Both categorical unmapped_count values are zero. The 2025 file itself has only State, District, School.
- Row-count reconciliation: PASS — 538,631 source rows = 19,926 explicitly filtered revenue-family rows + 518,705 expenditure gold rows. No deduplication removed a row. The table below reconciles every file and partition.
- Metric stats sanity: PASS — manifest 2025 amount range -$322,180.34 to $15,748,311,887.30 and per-pupil range -$188,471.08 to $150,859,690.87 equal the gold ranges; both have zero NULLs. The unusually large per-pupil values are source-published verbatim-amount artifacts documented in the contract, not manufactured by the transform.
- Read loss: PASS — independent CSV record counts equal parsed rows for all 15 files; the manifest has no read_loss events.

## Row and Join Accounting

- Bronze file/year disposition: PASS — every file has one ending-year value matching its filename, and every expenditure row maps one-to-one to gold. Non-fact report names, school/district names, and grades served are intentionally excluded. Era 3 FTE_COUNT is checked against the published per-FTE value before being dropped.
- Filter accounting: PASS — the only removed rows are the sibling K-12 Revenues family, recorded by year in the manifest. In 2025, 39,163 source rows split into 1,224 revenues filtered and 37,939 expenditures kept. The 2025 file contains exactly the two expected bucket labels.
- Join accounting: N/A — no join is used in the bronze-to-gold builder. Direct 2025 dimension anti-joins found zero missing keys; the contract-driven FK check passed for all years.
- Deduplication accounting: PASS — the collision guard precedes defensive deduplication. Independent source and gold natural-key groupings found zero duplicate groups in every year, so dedup removed zero rows.
- Aggregation/unpivot accounting: N/A — each source expenditure row is already one function observation; the transform neither collapses nor expands rows and synthesizes no state or district totals. The published 2025 instruction state amount is $15,748,311,887.30, matching the independently summed 180 standard-district instruction amounts to floating-point precision; this is a cross-level source consistency check, not a transform calculation.

| Year | Source rows | Revenue rows filtered | School gold | District gold | State gold | Total gold |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2011 | 40,187 | 1,236 | 36,685 | 2,255 | 11 | 38,951 |
| 2012 | 38,973 | 1,254 | 35,420 | 2,288 | 11 | 37,719 |
| 2013 | 28,541 | 1,272 | 24,937 | 2,321 | 11 | 27,269 |
| 2014 | 28,375 | 1,260 | 24,805 | 2,299 | 11 | 27,115 |
| 2015 | 28,391 | 1,254 | 24,838 | 2,288 | 11 | 27,137 |
| 2016 | 28,538 | 1,302 | 24,849 | 2,376 | 11 | 27,236 |
| 2017 | 40,221 | 1,314 | 36,498 | 2,398 | 11 | 38,907 |
| 2018 | 28,605 | 1,314 | 24,882 | 2,398 | 11 | 27,291 |
| 2019 | 40,757 | 1,344 | 36,949 | 2,453 | 11 | 39,413 |
| 2020 | 39,143 | 1,380 | 35,233 | 2,519 | 11 | 37,763 |
| 2021 | 39,283 | 1,410 | 35,288 | 2,574 | 11 | 37,873 |
| 2022 | 39,350 | 1,422 | 35,321 | 2,596 | 11 | 37,928 |
| 2023 | 39,473 | 1,446 | 35,376 | 2,640 | 11 | 38,027 |
| 2024 | 39,631 | 1,494 | 35,398 | 2,728 | 11 | 38,137 |
| **2025** | **39,163** | **1,224** | **35,695** | **2,233** | **11** | **37,939** |

For 2025, each of the 11 source functions and each gold function has 3,449 rows: 3,245 school entities + 203 district entities + one state entity. Compared with 2024, the 2025 source has no DOE OTHER label or RESA district rollups. Its district entities are 180 standard districts and 23 charters; 29 charter districts and 16 RESA codes appear through school rows without a district row. The transform preserves these published coverage differences without filling absent district observations.

## Reconciliation Checks

- Artifact freshness: PASS — source checksums match the bronze profile and the manifest, contract, gold, and validation timestamps are in run order.
- Contract freshness: PASS — current gold schema and 2025 year coverage match the emitted contract; there is no _metadata.json dependency.
- Year coverage: PASS — source, manifest, contract, and gold all cover 2011-2025 with no gap.
- Row preservation: PASS — independent full outer natural-key comparisons for every year found zero source-only rows, zero gold-only rows, and zero amount or per-pupil mismatches (including NULL equality), across all 518,705 expenditure rows.
- Column coverage: PASS — filename/source school year -> year; source district and school IDs -> nullable padded geography keys; Description/DESCRIPTION -> expenditure_function; REV_EXP_VALUE -> expenditure_amount; Dollars per FTE/DOLLARS_PER_FTE -> expenditure_per_pupil. Report metadata and name fields remain out of fact tables; Era 3 FTE_COUNT is redundant after the runtime formula check.
- Recode accuracy: PASS — all 11 observed function labels map one-to-one to their intended snake_case values; 2023-2024 DOE OTHER with a real institution number goes to school, and its ALL institution rollup goes to district.
- Asian-family demographic recodes (§5b): N/A — no demographic field.
- Demographic mutual exclusivity (§5a): N/A — no demographic field.
- Demographic collision aggregation before dedup (§5): N/A — no demographic field.
- Fact-table column order (§1): PASS — year, geography keys, function categorical, monetary metrics.
- Forbidden columns absent (§11/§12): PASS — no topic, detail_level, names, grade span, FTE_COUNT, or census IDs in Parquet.
- Canonical column vocabulary (§16): PASS — snake_case function and metric names agree with this topic's contract; no grade, subject, or proficiency vocabulary applies.
- Shared categorical utilities (§10a): N/A — no grade_level or subject field.
- Tidy long format (§9): PASS — function is a row value, not a separate measure column.
- FK keys present in dimension tables (§13): PASS — direct 2024-2025 anti-joins against district and composite school dimensions found zero unmatched keys; all-year validator FK check passed.
- Contract-driven API semantics: PASS — function is filterable, key metric is expenditure_amount, row grain is natural, and composite school joins have the correct pair.
- Standards compliance: PASS — all-string source reads preserve IDs, monetary casts retain signed values and published NULLs, geography sentinels become NULL, and gold is year-partitioned by detail level.

## Spot Checks

### Check 1: New-year ordinary school

- Bronze: 2025 CSV line 38, School / district 601 / institution 1050 / Instruction; REV_EXP_VALUE $3,074,264.36; DOLLARS_PER_FTE $9,095.46.
- Transform path: shared builder lines 466-560 maps explicit detail level and columns; topic transform lines 166-210 writes gold.
- Gold: 2025 schools.parquet, (601, 1050, instruction) = $3,074,264.36 and $9,095.46.
- Result: MATCH — preserved.

### Check 2: New-year formerly DOE OTHER entity

- Bronze: 2025 CSV line 82, School / 601 / 8010, Central Office, grades N/A, Instruction; $453,397.76 in both monetary source fields.
- Transform path: shared builder lines 466-560 uses the source School level directly; names and grades are dropped.
- Gold: 2025 schools.parquet, (601, 8010, instruction), both metrics $453,397.76.
- Result: MATCH — preserved, including the documented per-pupil artifact.

### Check 3: New-year state aggregate and source consistency

- Bronze: 2025 CSV line 4, State / ALL / ALL / Instruction; $15,748,311,887.30 and $9,026.89.
- Transform path: shared builder lines 466-560 converts ALL geography to NULL. The transform does not derive this row from district rows.
- Gold: 2025 states.parquet, (NULL, NULL, instruction), $15,748,311,887.30 and $9,026.89. Independent sum of the 180 standard districts' instruction amounts equals the state value to floating-point precision.
- Result: MATCH — preserved source aggregate.

### Check 4: Era 3 suppression-like NULL and zero-padding

- Bronze: 2012 CSV line 3206, 611 / school 111 / Instruction; $541,460.65, Dollars per FTE NULL, FTE_COUNT 0.
- Transform path: shared builder lines 428-463 checks per-FTE arithmetic where FTE is nonzero, then lines 390-425 pads school code and preserves the published NULL.
- Gold: 2012 schools.parquet, (611, 0111, instruction), $541,460.65 and NULL.
- Result: MATCH — preserved missing denominator, not invented zero.

### Check 5: DOE OTHER detail split

- Bronze: 2023 CSV line 81, DOE OTHER / 601 / 8010 / General Administration, $1,244,622.36 in both metrics; line 5793, DOE OTHER / 868 / ALL / General Administration, $395,235.30 in both.
- Transform path: shared builder lines 466-560 routes the real institution to school and the ALL-institution RESA rollup to district.
- Gold: 2023 schools.parquet (601, 8010, general_administration) = $1,244,622.36 in both fields; districts.parquet (868, NULL, general_administration) = $395,235.30 in both.
- Result: MATCH — both source rows preserved at the intended levels.

### Check 6: Earliest-era state row and deliberate filter

- Bronze: 2011 CSV line 2, ALL / ALL / Debt Services, $24,540,144.57 and $14.86; 2025 CSV line 13 is instead K-12 Revenues / Federal / $67,659,619.17.
- Transform path: shared builder lines 355-382 filters the revenue family, and lines 390-425 derives 2011 state detail from ALL sentinels.
- Gold: 2011 states.parquet (NULL, NULL, debt_services) = $24,540,144.57 and $14.86; the 2025 Federal revenue row correctly has no expenditure gold row.
- Result: MATCH — expenditure preserved; sibling-family row intentionally filtered.

## Notes

- This was a read-only review except for this report. No transform, shared builder, contract, bronze, gold, or validator artifact was changed.
- No source expenditure rows are aggregated or collapsed by the transform, so a transformed aggregate formula trace is inapplicable. The independent state-to-standard-district sum above checks the published aggregate's internal consistency.

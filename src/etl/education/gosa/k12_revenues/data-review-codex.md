# Data Review: k12_revenues

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: All 19,926 revenue rows across 2011–2025, including the new 2025 year, reconcile exactly to the shared bronze source at the natural key and both monetary values. No transformation accuracy defect was found.

## Summary

- Review date: 2026-10-24 (America/New_York)
- Review mode: Contract-and-manifest-first
- Scope: shared bronze → transform.py and shared helper → ODCS contract → generic validator → gold
- Artifact freshness: FRESH — all 15 CSV checksums match the bronze structure report; the transform and shared helper predate the manifest; the contract and manifest were emitted at 2026-10-25T01:18:11Z; passing validation followed at 2026-10-25T01:22:24Z.
- Refresh focus: 2025 is school year 2024-25. The source has 39,163 rows: 37,939 expenditure rows assigned to the sibling topic and 1,224 revenue rows. Gold has exactly those 1,224 revenue rows.

## Files Reviewed

- Transform: src/etl/education/gosa/k12_revenues/transform.py
- Shared bronze logic: src/etl/education/gosa/_revenues_expenditures_shared.py
- Contract: contracts/education/k12_revenues.odcs.yaml
- Bronze files: all 15 CSVs, revenues_and_expenditures_2011.csv through revenues_and_expenditures_2025.csv, under data/bronze/education/gosa/revenues_and_expenditures/
- Gold files: all 30 Parquet files, districts.parquet and states.parquet for each year 2011–2025, under data/gold/education/k12_revenues/
- Manifest: data/gold/education/k12_revenues/_transform_manifest.json
- Validation report: data/gold/education/k12_revenues/_validation.json
- Supporting docs: docs/codex-review-contract.md, docs/contract-creation.md, data/bronze/education/gosa/revenues_and_expenditures/bronze-data-structure.md, src/etl/education/CLAUDE.md, and the repo ETL/data-cleaning instructions. Prior review reports were not used.

## Contract Verification

- Schema/parquet column match: PASS — every Parquet file has exactly year, district_code, school_code, revenue_source, revenue_amount, revenue_per_pupil, in contract order. Types are Int32, String, String, String, Float64, Float64.
- Column roles and grain: PASS — year, two geography FKs, revenue_source, then two currency metrics; natural grain is year × geography × revenue_source. There are zero duplicate natural keys in bronze revenue rows or gold.
- Metric units and derived quality checks: PASS — both metrics have unit currency, preserving source-backed negative adjustments. revenue_amount is the key metric. Nine contract SQL checks include six-source completeness, amount non-null, school_code null, 2013–2014 per-FTE null window, and lottery-era conditions; all executed successfully.
- Categorical enums: PASS — six actual bronze Description labels map one-to-one to the six contract revenue_source values; all appear in gold. Both manifest categorical mappings have unmapped_count 0.
- Detail levels and layout metadata: PASS — only districts.parquet and states.parquet exist in each year partition, matching detail_levels, default_detail, partition_columns, path_template, local_gold, and 2011–2025 year_range. No empty or unexpected Parquet files.
- Foreign-key descriptors: PASS — district_code targets districts; the school descriptor names composite (district_code, school_code), though school_code is always null. All 254 populated district codes across gold resolve to the district dimension.
- Schema hash/version consistency: PASS — independently recomputed schema hash 4907a5512e84783b27496f5662c5871fde2c355be3931669f43f0d5d7355371c matches the contract. Version 1.0.0 is consistent with adding a year without changing the schema.

## Validator Verification

- _validation.json fresh + passing: PASS — timestamp 2026-10-25T01:22:24Z is after manifest generated_at 2026-10-25T01:18:11Z; passed is true.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all 22 checks pass, including contract_parquet_schema across 30 files, grain_uniqueness, all nine contract quality SQL checks, foreign_keys, and canonical_vocabulary.
- Validator warnings explained: N/A — no warning statuses.
- §15b quality-check coverage (cross-column invariants authored): PASS — six sources per published entity, district/state structure, amount and per-FTE null rules, and source-specific lottery behavior are checked. State amounts are independently published and are correctly not forced to equal the district sum.

## Manifest Verification

- Files processed coverage: PASS — manifest lists the same 15 CSVs and years as the current bronze inventory and checksum table. No read_loss events were recorded; direct CSV reads also reached every manifest row count.
- Categorical and recode coverage: PASS — Federal, Local, Other, State Lottery, State Other, and State QBE are the exhaustive revenue labels in actual bronze, manifest, and gold. The Era 1 detail mapping's observed DOE OTHER (INSTN_NUMBER=ALL) branch is limited to 96 revenue rows each in 2023 and 2024; no DOE OTHER revenue rows occur in 2025.
- Row-count reconciliation: PASS — 538,631 total bronze rows = 518,705 explicitly filtered expenditure-family rows + 19,926 gold revenue rows. Direct source-to-gold multiset comparison found zero missing and zero extra rows for every year, including both metrics and nulls.
- Metric stats sanity: PASS — 2025 revenue_amount has 1,224 non-null values, min -4,004,144.52 and max 12,424,520,504.46; revenue_per_pupil has 1,224 non-null values, min -889.42 and max 35,549.38. These match the manifest and source. Negative monetary adjustments are retained.

## Row and Join Accounting

| Year | Bronze rows | Expenditure rows filtered | Revenue rows and gold | Gold district / state |
| --- | ---: | ---: | ---: | ---: |
| 2011 | 40,187 | 38,951 | 1,236 | 1,230 / 6 |
| 2012 | 38,973 | 37,719 | 1,254 | 1,248 / 6 |
| 2013 | 28,541 | 27,269 | 1,272 | 1,266 / 6 |
| 2014 | 28,375 | 27,115 | 1,260 | 1,254 / 6 |
| 2015 | 28,391 | 27,137 | 1,254 | 1,248 / 6 |
| 2016 | 28,538 | 27,236 | 1,302 | 1,296 / 6 |
| 2017 | 40,221 | 38,907 | 1,314 | 1,308 / 6 |
| 2018 | 28,605 | 27,291 | 1,314 | 1,308 / 6 |
| 2019 | 40,757 | 39,413 | 1,344 | 1,338 / 6 |
| 2020 | 39,143 | 37,763 | 1,380 | 1,374 / 6 |
| 2021 | 39,283 | 37,873 | 1,410 | 1,404 / 6 |
| 2022 | 39,350 | 37,928 | 1,422 | 1,416 / 6 |
| 2023 | 39,473 | 38,027 | 1,446 | 1,440 / 6 |
| 2024 | 39,631 | 38,137 | 1,494 | 1,488 / 6 |
| 2025 | 39,163 | 37,939 | 1,224 | 1,218 / 6 |

- Bronze file/year disposition: PASS — each file has one school-year value agreeing with its filename; the 15 files span 2010-11 through 2024-25, yielding gold years 2011–2025. Every row belongs to one of the two explicit measure-family buckets.
- Filter accounting: PASS — _filter_to_bucket in the shared helper, lines 366–385, removes only K-12 Expenditures rows. In 2025, a School expenditure row for charter 7820120 / institution 0120 / General Administration (365,991.24; 36.52 per FTE) is correctly outside this topic; 2025 contains no School revenue rows.
- Join accounting: N/A — the transform performs no join or lookup. The validator's fact-to-district dimension check resolves every populated key; school FK has no populated keys.
- Deduplication accounting: PASS — the shared helper's collision guard and defensive dedup are at lines 653–679. Independently counted zero duplicate natural-key groups in each source year's revenue rows and zero removed rows. Each year appears in one CSV, so concatenation creates no overlapping-year duplicates.
- Aggregation/unpivot accounting: N/A — bronze revenue rows are already long format. The transform does not collapse or synthesize revenue rows; state rows are published separately by the source. No collapsed-row formula trace is applicable. For the Era 3 FTE_COUNT field that is verified then dropped, 2012 state Federal revenue 54,057,827 / 1,656,992 FTE = 32.62407, matching the published 32.62 after cent rounding. Across revenue rows with non-null, nonzero FTE, the maximum residual is below 0.0051 in 2012–2014.

## Reconciliation Checks

- Artifact freshness: PASS — all bronze checksums match the current structure report, and source/transform/helper modification times precede the manifest and validation.
- Contract freshness: PASS — contract year_range, 2025 value coverage, file layout, schema, and hash agree with current transform and gold; no legacy metadata artifact is used.
- Year coverage: PASS — exactly 2011–2025 in bronze filenames, manifest, contract, and gold partitions.
- Row preservation: PASS — independently normalized each bronze revenue row to the six gold fields and compared multisets to all Parquet rows: zero omissions, extras, or value changes in all 15 years.
- Column coverage: PASS — source year, district/institution codes, Description, REV_EXP_VALUE, and Dollars per FTE/DOLLARS_PER_FTE each have direct gold lineage. The bucket selects this topic; names and GRADES_SERVED_DESC are dimension attributes; #RPT_NAME is a constant; FTE_COUNT appears only in 2012–2014 and is checked against the published per-FTE value before exclusion.
- Recode accuracy: PASS — all six revenue mappings preserve meaning; source ALL geography sentinels become null, 3-digit/7-character district codes are preserved, and 2023–2024 DOE OTHER revenue rollups with INSTN_NUMBER=ALL become district rows.
- Asian-family demographic recodes (§5b): N/A — no demographics.
- Demographic mutual exclusivity (§5a): N/A — no demographics.
- Demographic collision aggregation before dedup (§5): N/A — no demographics.
- Fact-table column order (§1): PASS — year, geography FKs, revenue_source, then metrics in actual Parquet.
- Forbidden columns absent (§11/§12): PASS — no topic, detail_level, names, grades, or crosswalk IDs in the fact table.
- Canonical column vocabulary (§16): PASS — revenue-specific names have no forbidden vocabulary variant.
- Shared categorical utilities (§10a): N/A — no grade_level or academic subject column.
- Tidy long format (§9): PASS — revenue source is a row categorical, with one monetary event family.
- FK keys present in dimension tables (§13): PASS — all 254 populated district_code values resolve; school_code is always null, so no composite school lookup is needed.
- Contract-driven API semantics: PASS — district/state files, revenue_source enum, key metric, grain, and district FK agree with contract and served Parquet.
- Standards compliance: PASS — integer year, string IDs, float currency metrics, correct aggregate geography nulling, no suppression literals, and only data-backed values.

## Spot Checks

### Check 1 — new 2025 lottery value, district and state

- Bronze: revenues_and_expenditures_2025.csv, 2024-25 K-12 Revenues / State Lottery: Cherokee district 628, institution ALL, 115,609.07 and 2.68 per FTE; state ALL/ALL, 115,609.07 and 0.07.
- Transform path: shared helper _transform_file, _filter_to_bucket, _transform_era_1, and _recode_category, lines 564–625 and 466–556.
- Gold: year=2025/districts.parquet has (628, state_lottery, 115,609.07, 2.68); states.parquet has (null, state_lottery, 115,609.07, 0.07).
- Result: MATCH — both independently published rows are preserved. The other 2025 lottery rows remain zero.

### Check 2 — new 2025 negative adjustment

- Bronze: revenues_and_expenditures_2025.csv, district 663 / State Other, -4,004,144.52 and -315.26 per FTE.
- Transform path: _transform_era_1 casts the two source monetary strings to Float64 without a nonnegative clamp, shared helper lines 544–551.
- Gold: year=2025/districts.parquet, district 663 / state_other, -4,004,144.52 and -315.26.
- Result: MATCH — signed dollars are preserved.

### Check 3 — 2025 missing charter revenue is source coverage

- Bronze: charter 7820120 has 2024-25 School expenditure rows, including General Administration 365,991.24, but has no K-12 Revenues row or District row. The 2025 revenue bucket has 203 district entities, 29 fewer seven-character charter codes than 2024, no RESA district rows, and zero School revenue rows.
- Transform path: bucket filter and district/state routing in the shared helper, lines 366–385 and 466–556; revenue transform asserts zero School rows at lines 162–173.
- Gold: no 2025 revenue row for 7820120; 1,218 district rows = 203 entities × six sources, plus six state rows.
- Result: MATCH — no revenue value was fabricated from a school expenditure row. The 2025 charter coverage loss is disclosed in the contract limitations.

### Check 4 — older schema and aggregate geography

- Bronze: revenues_and_expenditures_2011.csv, 2010-11, ALL/ALL, Federal, 398,208,798.80 and 241.20 per FTE.
- Transform path: shared helper _transform_era_2_4, lines 392–425; ALL becomes null and the file/school year yields 2011.
- Gold: year=2011/states.parquet, null district_code and school_code, federal, 398,208,798.80 and 241.20.
- Result: MATCH.

### Check 5 — Era 3 FTE and legitimate null

- Bronze: revenues_and_expenditures_2012.csv, state Federal 54,057,827 / FTE_COUNT 1,656,992 = 32.62407, with published Dollars per FTE 32.62. In 2013, RESA 868 / Local has 591,518.24, null FTE_COUNT, and null Dollars per FTE.
- Transform path: shared helper _transform_era_3 verifies the ratio then drops partial-coverage FTE_COUNT, lines 428–463; _transform_era_2_4 preserves the per-FTE null.
- Gold: 2012 state federal is 54,057,827 and 32.62; 2013 district 868/local retains 591,518.24 and null revenue_per_pupil.
- Result: MATCH — 2013–2014 have 96 such null revenue rows each, and no other year has per-FTE nulls.

### Check 6 — 2024 DOE OTHER routing

- Bronze: revenues_and_expenditures_2024.csv, DOE OTHER / district 868 / institution ALL / Local, 1,003,720.61 for both amount and published per-FTE value.
- Transform path: shared helper _transform_era_1 routes DOE OTHER with institution ALL to district, lines 482–551.
- Gold: year=2024/districts.parquet, district 868/local, 1,003,720.61 for both metrics; the 96 revenue DOE OTHER rows are accounted for as reclassified in the manifest.
- Result: MATCH.

## Notes

- The 2025 district-row decrease is a source coverage change, not an ETL row loss: 2024 had 180 standard districts, 52 charter districts, and 16 RESA rollups; 2025 has 180 standard districts, 23 charter districts, and no RESA rollups. State rows are separate published observations, so their amounts were not recomputed from the incomplete district set.
- This audit assessed the local bronze, contract, validator, and gold artifacts. It did not independently verify the publisher's upstream accounting or the current live download.

# Data Review: enrollment_march_gender_race_ethnicity

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: The FY2026-3 District and School files reconcile cell for cell to 2026 gold, and the complete 2010–2026 source-to-gold reconciliation found no missing, extra, or changed fact cells.

## Summary

- Review date: 2026-10-25
- Review mode: Contract-and-manifest-first; the two new FY2026-3 files received full row and value accounting.
- Scope: bronze → `transform.py` → ODCS contract → validator → gold accuracy review.
- Artifact freshness: FRESH — all 34 bronze CSV SHA-256 values match the structure report; the source CSVs and transform predate the 2026-10-25 15:08:42 UTC manifest and contract, and validation passed at 15:09:20 UTC. The structure report was edited later to document this refresh; its current checksums match the source files.

## Files Reviewed

- Transform: `src/etl/education/georgiainsights/enrollment_march_gender_race_ethnicity/transform.py`; shared maps: `src/etl/education/georgiainsights/_enrollment_race_lookups.py`.
- Contract: `contracts/education/enrollment_march_gender_race_ethnicity.odcs.yaml`.
- Bronze files: all 34 `FTE Enrollment by Race_Ethnicity and Gender Fiscal YearYYYY-3 {District,School}.csv` files, FY2010–FY2026; both FY2026 files independently parsed and reconciled in full.
- Gold files: all 51 `year=YYYY/{districts,schools,states}.parquet` files, 2010–2026.
- Manifest: `data/gold/education/enrollment_march_gender_race_ethnicity/_transform_manifest.json`.
- Validation report: `data/gold/education/enrollment_march_gender_race_ethnicity/_validation.json`.
- Supporting docs: `data/bronze/education/georgiainsights/enrollment_march_gender_race_ethnicity/bronze-data-structure.md`, `docs/codex-review-contract.md`, repo ETL standards and education conventions. Prior review reports were not read.

## Contract Verification

- Schema/parquet column match: PASS — all 51 files have `year` Int32, `district_code`/`school_code`/`race`/`gender` String, `num_students` Int64, in contract order. Validator `contract_parquet_schema` passed.
- Column roles and grain: PASS — year, the district and composite school foreign keys, race, gender, and count metric have appropriate roles. Natural grain is `(year, district_code, school_code, race, gender)`; 2026 has zero duplicate keys.
- Metric units and derived quality checks: PASS — `num_students` is a count; the contract checks nonnegative values, the observed 15-student publication floor, complete 7 × 2 partitions, and nonsuppressed state cells. All eight quality SQL checks passed.
- Categorical enums: PASS — contract has precisely seven mutually exclusive race/ethnicity keys and `female`/`male`, matching the shared maps, manifest, and every gold file.
- Detail levels and layout metadata: PASS — schools, districts, states in every year partition; 2026 has 32,424, 3,318, and 14 rows respectively. The `year=YYYY/{detail}.parquet` path, default schools detail, and year partition metadata agree.
- Foreign-key descriptors: PASS — districts use `district_code`; schools use `(district_code, school_code)`. The 2026 dimension right sides have unique keys; all 237 district and 2,316 school keys match, including the four new charter districts.
- Schema hash/version consistency: PASS — contract version remains 1.1.0 and its schema hash `ed137f9d5a165e37f018c7a89234153a59494127b5d164105adc5cf4ce6628f2` is unchanged from the prior approved contract; only coverage and prose extend through 2026. `year_range` and `available_years` include 2026.

## Validator Verification

- `_validation.json` fresh + passing: PASS — timestamp 2026-10-25 15:09:20 UTC follows manifest generation at 15:08:42 UTC; `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 24 passes, zero failures. The eight quality checks all pass; the composite school FK resolves.
- Validator warnings explained: N/A — zero warnings. 2026 metric null rate is 53.32%, near 2025's 53.19%; all school-level Pacific Islander cells are source-suppressed in 2026.
- §15b quality-check coverage (cross-column invariants authored): PASS — the 14-row race × gender partition, state completeness, state nonsuppression, and source-observed count floor are checked. The source `Total` gender row is intentionally omitted; its equality to Female + Male was independently recomputed for all 123,830 fully published triples, with zero violations.

## Manifest Verification

- Files processed coverage: PASS — 34 manifest entries equal the 34 current CSVs, with District and School files for each 2010–2026 year. FY2026 entries record 714 and 6,951 bronze rows and the correct post-strip columns. No unprocessed CSV, unexpected gold partition, or unacknowledged read loss exists; physical data-line counts equal parsed rows for every file.
- Categorical and recode coverage: PASS — `Female → female`, `Male → male`; all seven wide race column names map one to one to the seven gold values. The actual headers and source `Gender` values agree with the maps. Both manifest `unmapped_count` values are zero.
- Row-count reconciliation: PASS — manifest total 128,001 bronze rows and 597,100 gold cells equal independent counts. `total_filtered_explicit = 42,905` comprises 42,667 redundant `Total` gender rows and 238 duplicate state cells. The separate `total_filtered = 0` tracker field does not include explicitly recorded drops.
- Metric stats sanity: PASS — FY2026 has 16,690 nonnull and 19,066 null gold counts, minimum 15, maximum 309,761, matching the manifest. Across all files, `*` is the only nonnumeric metric marker and no published value is below 15.

## Row and Join Accounting

- Bronze file/year disposition: PASS — every CSV is consumed. The only source fields excluded from facts are `System Name` and the name portion of `School ID`, both dimension attributes; filename/preamble supply `year`. The seven count columns each become `num_students` under a distinct `race` key.
- Filter accounting: PASS — per file, one of three gender rows per geography is `Total` and is removed before unpivot. In 2026, 714 + 6,951 source rows lose 238 + 2,317 `Total` rows, then the 5,110 remaining gender rows expand ×7 to 35,770 cells; 14 identical state twins are removed, yielding 35,756 gold cells. Source `Total` equals Female + Male for all 7,941 fully published 2026 triples. Across all years, 123,830 complete triples have zero arithmetic violations.
- Join accounting: N/A — the transform makes no joins or lookups. Independent 2026 anti-joins to dimension tables found zero unmatched keys and zero duplicate right-side keys.
- Deduplication accounting: PASS — each year's District and School CSV repeats the same 14 post-unpivot state race × gender cells. Both copies agree for every year (238 duplicate cells total), while nonstate source keys are unique. The collision guard precedes deduplication; the 2026 state Hispanic female value is 163,262 in both files and gold retains exactly one 163,262 row.
- Aggregation/unpivot accounting: PASS — there is no subgroup aggregation or computed metric. Each retained source gender row expands to seven source-backed race cells, including null suppressed cells. The only collapse is identical state-twin deduplication; the discarded gender total is arithmetically reproducible, e.g. 2026 state Hispanic 163,262 + 169,735 = source `Total` 332,997.

### Bronze-to-gold ledger

| Year | District CSV rows | School CSV rows | District gold | School gold | State gold |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2010 | 561 | 6,813 | 2,604 | 31,780 | 14 |
| 2011 | 585 | 6,873 | 2,716 | 32,060 | 14 |
| 2012 | 591 | 6,876 | 2,744 | 32,074 | 14 |
| 2013 | 597 | 6,822 | 2,772 | 31,822 | 14 |
| 2014 | 597 | 6,795 | 2,772 | 31,696 | 14 |
| 2015 | 597 | 6,804 | 2,772 | 31,738 | 14 |
| 2016 | 615 | 6,870 | 2,856 | 32,046 | 14 |
| 2017 | 624 | 6,876 | 2,898 | 32,074 | 14 |
| 2018 | 642 | 6,900 | 2,982 | 32,186 | 14 |
| 2019 | 642 | 6,909 | 2,982 | 32,228 | 14 |
| 2020 | 648 | 6,903 | 3,010 | 32,200 | 14 |
| 2021 | 666 | 6,921 | 3,094 | 32,284 | 14 |
| 2022 | 672 | 6,942 | 3,122 | 32,382 | 14 |
| 2023 | 684 | 6,948 | 3,178 | 32,410 | 14 |
| 2024 | 708 | 6,972 | 3,290 | 32,522 | 14 |
| 2025 | 708 | 6,975 | 3,290 | 32,536 | 14 |
| **2026** | **714** | **6,951** | **3,318** | **32,424** | **14** |

For each year, expected gold is `14 × (district geographies + school geographies + one state)`; independent source-key/value comparison to all 51 parquet files found zero missing keys, extra keys, or value differences. In 2026 each race has exactly 5,108 cells (237 districts + 2,316 schools + one state, times two genders). The 2026 School file's Pacific Islander cells are all `*`; none appears as a published school count in gold.

## Reconciliation Checks

- Artifact freshness: PASS — all 34 documented checksums match; transform and bronze files predate manifest, contract, and passing validation.
- Contract freshness: PASS — contract was emitted for this run, uses the current columns and 2010–2026 coverage, and has no `_metadata.json` dependency.
- Year coverage: PASS — exactly 2010–2026 in bronze, manifest, contract, and gold.
- Row preservation: PASS — all 597,100 gold keys and metric values independently reconstructed from bronze; no unexplained loss or multiplication.
- Column coverage: PASS — `System ID` and `School ID` supply natural geography keys; filename and preamble supply year; `Gender` and all seven count headers supply gender, race, and metric. Source names are dimension-only.
- Recode accuracy: PASS — one-to-one source label mappings, no fallback values in gold.
- Asian-family demographic recodes (§5b): PASS — every era publishes separate `Race Asian` and `Race Pacific Islander` columns, correctly mapped to separate `asian` and `pacific_islander` keys.
- Demographic mutual exclusivity (§5a): PASS — no combined Asian/Pacific Islander rollup or gender total survives; the seven race/ethnicity buckets are separate cells in each two-gender group. FY2026 state gold sums to 1,702,086, matching the source state total.
- Demographic collision aggregation before dedup (§5): N/A — one-to-one race and gender mappings; no source natural-key collision other than identical state copies.
- Fact-table column order (§1): PASS — `year`, district and school keys, then `race`, `gender`, `num_students`, appropriate for this cross-classified topic.
- Forbidden columns absent (§11/§12): PASS — no names, `topic`, `detail_level`, or crosswalk IDs in parquet.
- Canonical column vocabulary (§16): PASS — `num_students` and the race × gender axes follow education domain conventions.
- Shared categorical utilities (§10a): N/A — no grade or academic subject column.
- Tidy long format (§9): PASS — the seven wide source count columns are unpivoted to `race` and `num_students`.
- FK keys present in dimension tables (§13): PASS — 2026 anti-joins find zero unmatched district or composite school keys; all right-side keys unique.
- Contract-driven API semantics: PASS — the contract exposes both filterable axes and the proper grain/FK joins; the served file schema agrees.
- Standards compliance: PASS — IDs are strings with leading zeros, aggregates use null geography keys, years/counts have specified integer types, and source suppression becomes null without dropping the cell.

## Spot Checks

### Check 1 — new-year state total, gender filter, and duplicate collapse

- Bronze: FY2026 District CSV lines 6–8 and School CSV lines 6–8 contain identical state Hispanic Female 163,262, Male 169,735, Total 332,997; `System ID` is empty and School uses `State-Wide`.
- Transform path: `transform.py:319–329` drops Total; `:350–361` nulls state geography; `:377–399` unpivots/maps; `:465–498` checks and collapses identical state copies.
- Gold: `year=2026/states.parquet` contains one Hispanic female 163,262 and one Hispanic male 169,735, with both geography keys null. Their sum is 332,997.
- Result: MATCH — filtered Total is reproducible; duplicate state copy is correctly deduplicated.

### Check 2 — new-year charter and geography key

- Bronze: FY2026 District CSV line 567, `System ID=7820622`, Female, `Race White=179`.
- Transform path: `transform.py:350–375` preserves the seven-digit district key and count; `:377–402` maps `Race White` to `white`.
- Gold: `year=2026/districts.parquet` has `(7820622, NULL, white, female) → 179`; the district key resolves in the dimension.
- Result: MATCH.

### Check 3 — suppression and split Asian-family convention

- Bronze: FY2026 School CSV line 9, `System ID=601`, `School ID=0103-Appling County High School`, Female: `Race Pacific Islander=*` and `Race Asian=*`.
- Transform path: `transform.py:230–239` parses `*` as null; `:356–361` extracts school code `0103`; `:377–399` creates distinct `pacific_islander` and `asian` rows.
- Gold: `year=2026/schools.parquet` contains both `(601,0103,female)` race cells with `num_students=NULL`.
- Result: MATCH — suppression is retained at cell grain and the two races remain separate.

### Check 4 — earlier-era ordinary source row

- Bronze: FY2010 District CSV line 9, `System ID=601`, Female, `Race Black=382`.
- Transform path: `transform.py:337–402` maps gender and race, converts the count, and unpivots.
- Gold: `year=2010/districts.parquet` has `(601,NULL,black,female) → 382`.
- Result: MATCH.

### Check 5 — prior-year school source row

- Bronze: FY2025 School CSV line 10, `System ID=601`, `School ID=0103-Appling County High School`, Male, `Ethnic Hispanic=100`.
- Transform path: `transform.py:350–402` extracts the school key and maps the source ethnicity header to `hispanic`.
- Gold: `year=2025/schools.parquet` has `(601,0103,hispanic,male) → 100`.
- Result: MATCH.

## Notes

- This is a read-only accuracy review; the approved-topic hash in `topic-status.yaml` predates the FY2026 addition and should be refreshed by the topic approval workflow after the refresh is accepted. That approval-state change is outside this review and is not a transformation defect.

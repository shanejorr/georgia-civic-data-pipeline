# Data Review: dropout_rate_7_12

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: The 2025 refresh and the full 2011–2025 series preserve every source row, key, count, rate, and suppression cell under the documented recodes.

## Summary

- Review date: 2026-10-25
- Review mode: Contract-and-manifest-first; priority on the new 2025 file and partition
- Scope: bronze → transform.py → contract → validator → gold accuracy review
- Artifact freshness: FRESH — all 15 bronze SHA-256 values match the bronze structure report; the current transform predates manifest generation at 04:15:24 UTC, contract emission immediately after, and passing validation at 04:17:06 UTC.
- Independent reconciliation: all 268,086 bronze rows were projected to gold keys and values and compared as multisets with the 45 actual parquet files. Rates were rounded to 10 decimal places to ignore binary floating-point representation. Every year had zero missing and zero extra rows.

## Files Reviewed

- Transform: `src/etl/education/gosa/dropout_rate_7_12/transform.py`
- Contract: `contracts/education/dropout_rate_7_12.odcs.yaml`
- Bronze files: all 15 `data/bronze/education/gosa/dropout_rate_7_12/dropout_rate_7_12_2011.csv` through `_2025.csv`; 2024–2025 received detailed inspection
- Gold files: all 45 school, district, and state parquet files under `data/gold/education/dropout_rate_7_12/year=2011` through `year=2025`
- Manifest: `data/gold/education/dropout_rate_7_12/_transform_manifest.json`
- Validation report: `data/gold/education/dropout_rate_7_12/_validation.json`
- Supporting docs: the topic's `bronze-data-structure.md`, `docs/codex-review-contract.md`, `docs/contract-creation.md`, education domain conventions, and data-cleaning standards

## Contract Verification

- Schema/parquet column match: PASS — all 45 files have exactly `year`, `district_code`, `school_code`, `demographic`, `num_dropouts`, `dropout_rate` in that order, with the declared types.
- Column roles and grain: PASS — year, district and school FKs, demographic FK, two metrics; `(year, district_code, school_code, demographic)` is unique, with parent-level geography NULLs.
- Metric units and derived quality checks: PASS — count and proportion units; 13 quality checks cover range, reporting threshold, co-suppression, state partitions, missing subgroup years, and school ≤ district where both are published.
- Categorical enums: PASS — 15 contract values match manifest and gold; 2025 has 14 because the source omits Limited English Proficient.
- Detail levels and layout metadata: PASS — schools, districts, states at `year={year}/{detail}.parquet`, 2011–2025.
- Foreign-key descriptors: PASS — district, composite `(district_code, school_code)` school, and demographic descriptors agree with the dimensions.
- Schema hash/version consistency: PASS — version `1.0.0`, schema hash `c579db0c0fb89ce1b3438bfe3381aa7ed0de2af6f694e1cd84aedf59c3122c16`; the new year adds no column, type, grain, or enum value.

## Validator Verification

- `_validation.json` fresh + passing: PASS — 04:17:06 UTC follows manifest generation at 04:15:24 UTC; `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 24 passed, zero failed; all 13 contract quality SQL checks passed.
- Validator warnings explained: N/A — zero warnings. The high 2025 null share comes from 14,870 source `TFS` cells in each metric.
- §15b quality-check coverage (cross-column invariants authored): PASS — co-suppression, threshold, state race/gender/economic/disability partitions, absent English-learner years, the one state suppression exception, and school-versus-district bound are authored and pass.

## Manifest Verification

- Files processed coverage: PASS — exactly one file per year, 2011–2025; 2025 records 17,794 rows and all 11 expected headers. No unexpected parquet files or unacknowledged read-loss events.
- Categorical and recode coverage: PASS — all 15 distinct source labels map to 15 canonical demographics; three source detail labels map to three levels; both mappings have `unmapped_count: 0`. The 2022 sentinel repair records 28 reclassified rows.
- Row-count reconciliation: PASS — 268,086 bronze = 268,086 gold, with zero filtered and no expansion; all years independently matched row for row.
- Metric stats sanity: PASS — 2025 has 2,924 published and 14,870 suppressed cells per metric; counts range 10–17,584 and rates 0.002–0.455. No unexpected nonnumeric source token appeared.

## Row and Join Accounting

| Year | Bronze | Gold | Missing / extra | Note |
| --- | ---: | ---: | ---: | --- |
| 2011 | 17,310 | 17,310 | 0 / 0 | Earliest ten-column era |
| 2012 | 17,610 | 17,610 | 0 / 0 | |
| 2013 | 17,670 | 17,670 | 0 / 0 | |
| 2014 | 17,640 | 17,640 | 0 / 0 | |
| 2015 | 17,880 | 17,880 | 0 / 0 | |
| 2016 | 17,940 | 17,940 | 0 / 0 | |
| 2017 | 18,015 | 18,015 | 0 / 0 | |
| 2018 | 18,195 | 18,195 | 0 / 0 | |
| 2019 | 18,330 | 18,330 | 0 / 0 | |
| 2020 | 17,150 | 17,150 | 0 / 0 | English-learner rows absent in source |
| 2021 | 17,248 | 17,248 | 0 / 0 | `TFS` suppression era |
| 2022 | 17,444 | 17,444 | 0 / 0 | 28 aggregate rows reclassified |
| 2023 | 18,840 | 18,840 | 0 / 0 | First eleven-column era |
| 2024 | 19,020 | 19,020 | 0 / 0 | Revised current source file |
| 2025 | 17,794 | 17,794 | 0 / 0 | 14 state, 3,234 district, 14,546 school |

- Bronze file/year disposition: PASS — every CSV is processed once; each school's year label agrees with the filename's ending year.
- Filter accounting: N/A — no source-row filter. Names and grade spans are dimension/institution metadata excluded as fact columns; their rows remain.
- Join accounting: N/A in the transform — it performs no joins. Independent 2025 dimension anti-joins found zero unmatched among 232 district keys, 1,039 composite school keys, and 14 demographic keys; all dimension keys are unique.
- Deduplication accounting: PASS — zero source duplicate natural-key groups in every year, including 2025; dedup removes zero rows. The 2022 repair has no collision.
- Aggregation/unpivot accounting: N/A — the source directly supplies school, district, and state rows. No bronze rows collapse into one gold row, so there is no aggregate formula to recompute.

## Reconciliation Checks

- Artifact freshness: PASS — bronze hashes, manifest, contract, validator, and gold cover the same 2011–2025 inventory.
- Contract freshness: PASS — emitted after the current transform; its year range and layout agree with gold; no `_metadata.json` dependency.
- Year coverage: PASS — exactly 2011–2025.
- Row preservation: PASS — every source row matches one gold row after explicit conversions; no extra gold rows.
- Column coverage: PASS — source year, detail, district, school, label, count, and percentage feed the gold fields. Report name is a guarded constant; names and grade span belong outside the fact.
- Recode accuracy: PASS — all source labels and detail levels accounted for; `TFS` becomes NULL, never zero.
- Asian-family demographic recodes (§5b): PASS — one source `Asian/Pacific Islander` bucket maps to `asian_pacific_islander`; no split values are invented. The six state race counts partition the `all` total in 2011–2024; 2025 has a source-suppressed native-American state count.
- Demographic mutual exclusivity (§5a): PASS — no combined bucket alongside split Asian/Pacific Islander rows and no synthesized subgroup rollup.
- Demographic collision aggregation before dedup (§5): N/A — 15 observed labels map one-to-one to 15 keys; no duplicate natural keys.
- Fact-table column order (§1): PASS — year → geography → demographic → metrics.
- Forbidden columns absent (§11/§12): PASS — no `topic`, `detail_level`, names, grade spans, or census IDs in parquet.
- Canonical column vocabulary (§16): PASS — `num_dropouts` and `dropout_rate` use canonical count/rate names.
- Shared categorical utilities applied (§10a): N/A — no grade-level or subject column; shared demographic normalization is used.
- Tidy long format (§9): PASS — demographic values are rows, not columns.
- FK keys present in dimension tables (§13): PASS — zero unmatched 2025 district, composite school, or demographic keys; validator passes all-series FKs.
- Contract-driven API semantics: PASS — contract grain, enum, key metric, and composite school FK agree with gold.
- Standards compliance (§1–§16 catch-all): PASS — leading-zero IDs, types, rate scale, geography nulling, suppression, and numeric domains are correct.

## Spot Checks

### Check 1 — new 2025 school rate

- Bronze: `_2025.csv`, school `605/0189`, `ALL Students`: `PROGRAM_TOTAL=43`, `PROGRAM_PERCENT=3.2`.
- Transform path: `transform_file()` lines 372–465 strips the label, preserves the codes, and divides the percentage by 100.
- Gold: `year=2025/schools.parquet` has `(605, 0189, all, 43, 0.032)`.
- Result: MATCH — preserved with correct rate scaling.

### Check 2 — new 2025 state suppression

- Bronze: `_2025.csv`, State/ALL/ALL, `American Indian/Alaskan`: both metrics `TFS`; `ALL Students` state row: `17,584` and `2`.
- Transform path: suppression handling in `read_bronze_file()`, `transform_file()` lines 372–465, then geography nulling in `main()`.
- Gold: `year=2025/states.parquet` has `native_american` with both metrics NULL and `all` with `(17584, 0.02)`.
- Result: MATCH — suppressed value was not imputed.

### Check 3 — new 2025 school-only charter

- Bronze: `_2025.csv`, district `7820620`, school `0620`, `ALL Students`: count `22`, percentage `9.6`. All 14 rows for this district are school rows, with no district aggregate.
- Transform path: `transform_file()` lines 372–465 and export in `main()` lines 486–531.
- Gold: `year=2025/schools.parquet` has `(7820620, 0620, all, 22, 0.096)` and all 14 school rows; `districts.parquet` has no row for this district.
- Result: MATCH — no fabricated district aggregate.

### Check 4 — earlier ten-column era

- Bronze: `_2011.csv`, State/ALL/ALL, `ALL Students`: `21,325`, `2.7`, school year `2010-11`.
- Transform path: era detection, year parsing, geography sentinel nulling, and rate scaling.
- Gold: `year=2011/states.parquet` has `(2011, NULL, NULL, all, 21325, 0.027)`.
- Result: MATCH.

### Check 5 — first eleven-column era

- Bronze: `_2023.csv`, State/ALL/ALL, `ALL Students`: `22,486`, `2.5`, school year `2022-23`.
- Transform path: Era 1 report-name guard and common per-file mapping.
- Gold: `year=2023/states.parquet` has `(2023, NULL, NULL, all, 22486, 0.025)`.
- Result: MATCH.

### Check 6 — documented 2022 mislabel

- Bronze: `_2022.csv`, district `7830627`, `ALL Students`: one `School` row with `INSTN_NUMBER=ALL` and one actual school row with `INSTN_NUMBER=0627`, both suppressed.
- Transform path: `_reclassify_mislabeled_aggregates()` lines 297–332 sends the sentinel row to district detail and leaves the true school row at school detail.
- Gold: `year=2022/districts.parquet` has `(7830627, NULL, all, NULL, NULL)`; the school row stays in `schools.parquet`. Manifest records 28 such reclassifications.
- Result: MATCH — one-to-one repair, no collapse.

## Notes

- The prior, replaced 2024 source file was unavailable. All 19,020 rows of the current 2024 file reconcile with current gold; the profile's claim that the replacement only changed grade-span metadata could not be independently checked against the old file.
- Source percentages are rounded. Enrollment denominators are absent from this bronze topic, so the audit verifies the published percentage-to-proportion conversion rather than recomputing rates from counts.

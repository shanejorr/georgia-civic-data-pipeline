# Data Review: pathway_completion_fine_arts

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: The 2025 refresh and the full 2021–2025 Fine Arts series reconcile to the five shared bronze workbooks by natural key and value; no required transform fix was found.

## Summary

- Review date: 2026-10-24 (America/New_York)
- Review mode: Contract-and-manifest-first, then independent raw-workbook-to-gold reconciliation
- Scope: shared bronze -> shared reader -> topic transform -> contract -> validator -> gold
- Artifact freshness: FRESH — all five workbook hashes match the bronze structure report; shared reader and topic transform predate the manifest; contract and gold were written with it, and validation followed it.
- 2025 priority: its sole sheet is named `2023`, but all 703 `COHORT YEAR` cells are `2025`. The shared reader uses that column, not the sheet name.

## Files Reviewed

- Transform: `src/etl/education/georgiainsights/pathway_completion_fine_arts/transform.py`
- Shared reader: `src/etl/education/georgiainsights/_pathway_completion_shared.py`
- Contract: `contracts/education/pathway_completion_fine_arts.odcs.yaml`
- Bronze files: all five `2021`–`2025 Pathways Graduation Rates.xlsx` workbooks in `data/bronze/education/georgiainsights/pathway_graduation_rate/`; every row read independently with openpyxl and counts checked with the repo reader
- Gold files: all 15 `year=2021`–`year=2025` `states.parquet`, `districts.parquet`, and `schools.parquet` files in `data/gold/education/pathway_completion_fine_arts/`
- Manifest: `data/gold/education/pathway_completion_fine_arts/_transform_manifest.json`
- Validation report: `data/gold/education/pathway_completion_fine_arts/_validation.json`
- Supporting docs: shared bronze `bronze-data-structure.md`, `docs/codex-review-contract.md`, `docs/contract-creation.md`, education ETL conventions, and data-cleaning standards. Prior review reports were not read.

## Contract Verification

- Schema/parquet column match: PASS — all 15 files and ODCS properties have exactly `year`, `district_code`, `school_code`, `fine_arts_pathway_rate`, in that order; Int32, String, String, Float64.
- Column roles and grain: PASS — year, district FK, school FK, one key metric; `(year, district_code, school_code)` is unique across 3,476 rows. State keys are both NULL; district school keys are NULL.
- Metric units and derived quality checks: PASS — raw `FINE ARTS` is 0–100; gold divides by 100, declares `unit: proportion`, and enforces [0,1]. Four SQL checks cover nonempty output, range, one state row per year, and the no-zero regime from 2022. No multimetric co-null or partition invariant applies.
- Categorical enums: N/A — no fact categorical or demographic column; `categorical_mappings: {}` is appropriate.
- Detail levels and layout metadata: PASS — schools, districts, states; `year` partitions and `{detail}.parquet` match the contract. Coverage is 2021–2025.
- Foreign-key descriptors: PASS — district joins on `district_code`; school joins on `(district_code, school_code)`. Independent comparison found zero missing dimension keys, including 2025.
- Schema hash/version consistency: PASS — contract is version `1.1.0`, schema hash `4d599a4cc76197900eedc837659b4067e70ee08c5e007a62926a041b8edebd29`. The refresh adds rows and coverage prose, not a schema field or enum; contract creation followed the current transform and Parquet output.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest `generated_at` 2026-10-25 00:25:05 UTC; validation timestamp 00:30:01 UTC; `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 24 passed, 0 failed, 0 warnings. All 15 schemas and four quality SQL checks pass. The validator reports 199 district and 521 composite school keys resolving.
- Validator warnings explained: N/A — none.
- §15b quality-check coverage (cross-column invariants authored): PASS — no within-row multimetric invariant applies; source-specific structural checks are present, and 2021 shared-mask counts are asserted in the shared reader.

## Manifest Verification

- Files processed coverage: PASS — all five current workbooks appear, with 688, 690, 694, 701, and 703 rows, sharing the nine-column `era_1_2021_2025` route. SHA-256 hashes match the bronze report. No `read_loss` event; independently counted workbook rows equal parsed rows.
- Categorical and recode coverage: PASS — no substantive categorical. `ALL` ID sentinels become NULL, standard IDs are padded, and 7-digit network IDs survive; every raw and gold key matches. `NA` and `TFS` are the only nonnumeric Fine Arts tokens in 2022–2025 and become NULL.
- Row-count reconciliation: PASS — manifest has 3,476 bronze and 3,476 gold rows, zero filtered, expansion factor 1.0 each year; independent key sets match exactly. No row lost or fabricated.
- Metric stats sanity: PASS — 2025 has 530 numeric cells, 173 NULLs, minimum 0.1707, maximum 1.0, mean 0.9795 in gold, matching raw 17.07–100.00 divided by 100. The 173 markers are 67 `NA` and 106 `TFS`; no raw zero or out-of-range value.

## Row and Join Accounting

| Year | Bronze | State | District | School | Gold | Numeric Fine Arts | Gold NULL | Key/value mismatches |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2021 | 688 | 1 | 195 | 492 | 688 | 688 | 83 | 0 |
| 2022 | 690 | 1 | 194 | 495 | 690 | 495 | 195 | 0 |
| 2023 | 694 | 1 | 195 | 498 | 694 | 507 | 187 | 0 |
| 2024 | 701 | 1 | 197 | 503 | 701 | 522 | 179 | 0 |
| 2025 | 703 | 1 | 198 | 504 | 703 | 530 | 173 | 0 |

- Bronze file/year disposition: PASS — each file has one data sheet, one cohort year matching its filename, nine fields, and one state row. `COHORT YEAR`, `SYSTEM ID`, `SCHOOL ID`, and `FINE ARTS` feed the four gold fields. `SYSTEM NAME` and `SCHOOL NAME` are dimension attributes and excluded. Three other rates feed separate sibling topics. World-language sibling gold coverage is outside this audit.
- Filter accounting: N/A — no row filter. NULL rates retain their geography rows. The 2021 suppression steps replace cell values with NULL but remove no rows.
- Join accounting: PASS — the sole join is the 2022 lookback lookup for 2021 zeros. Its right side has 690 rows and 690 unique `(district_code, school_code)` keys; the left side has 3,476 rows. There are 52 unmatched left rows over all years, including 10 in 2021, retained by the left join with false marker flags. Twelve right keys are absent from 2021, harmless for the 2021-only mask. Shared code asserts equal row counts before/after; independent key checks show no multiplication.
- Deduplication accounting: PASS — before dedup, each workbook has unique normalized keys, and one file per year means no cross-file overlap. The combined frame has zero duplicate groups; the guard/dedup removes zero rows. Gold has zero duplicate natural keys.
- Aggregation/unpivot accounting: N/A — one source row becomes one gold row. State and district rates are published source aggregates, not computed from school rows; no collapsed-row formula case exists. The `/100` rescale was checked for every numeric cell.

## Reconciliation Checks

- Artifact freshness: PASS — bronze hashes, manifest inventory, contract, validation, and 15 expected gold partitions agree; no extra gold year or file.
- Contract freshness: PASS — current transform authored the served schema and 2021–2025 coverage; no `_metadata.json` dependency.
- Year coverage: PASS — 2021–2025 exactly, including all 703 new 2025 rows.
- Row preservation: PASS — equal raw/gold natural-key sets and zero Fine Arts value mismatches in each year after documented 2021 masks and 2022–2025 marker conversion.
- Column coverage: PASS — all source fact keys and Fine Arts metric have direct lineage; source names and the three other independent metrics have valid non-topic dispositions. Every gold field traces to a source field.
- Recode accuracy: PASS — all 2025 IDs, including `7820108/0108`, match gold. All 2025 `NA`/`TFS` cells match NULLs. In 2021, 47 jointly all-four-zero Fine Arts cells and 36 additional 2022-lookback Fine Arts cells become NULL; three zeros are retained. Manifest mask counts and gold agree.
- Asian-family demographic recodes (§5b): N/A — no demographics.
- Demographic mutual exclusivity (§5a): N/A — no demographics.
- Demographic collision aggregation before dedup (§5): N/A — no demographics.
- Fact-table column order (§1): PASS — year, geography keys, metric.
- Forbidden columns absent (§11/§12): PASS — no topic, detail level, names, or crosswalk IDs in Parquet.
- Canonical column vocabulary (§16): PASS — `fine_arts_pathway_rate` is the established sibling metric, a proportion with a rate suffix.
- Shared categorical utilities (§10a): N/A — no grade or subject field.
- Tidy long format (§9): PASS — Fine Arts is one metric in its own topic, with no years or demographics encoded as columns.
- FK keys present in dimension tables (§13): PASS — all 199 district and 521 composite school keys resolve; 2025 alone has 198 and 504 respectively, with zero missing.
- Contract-driven API semantics: PASS — grain, key metric, 0–1 unit, geographic FK joins, suppression meaning, and lack of additive components are coherent.
- Standards compliance (§1–§16): PASS — strings preserve ID padding, year is Int32, metric is Float64, aggregate geography has NULL keys, suppression markers are NULL, and the table has one measure family.

## Spot Checks

### Check 1 — 2025 state aggregate and sheet-name trap

- Bronze: 2025 workbook, sheet `2023`, Excel row 704: `COHORT YEAR=2025`, both IDs `ALL`, `FINE ARTS=98.29`.
- Transform path: shared reader lines 294–320 checks filename against `COHORT YEAR`; lines 229–270 null sentinels and assign state detail; lines 273–280 divide by 100; topic transform lines 145–149 selects Fine Arts.
- Gold: `year=2025/states.parquet`, `(2025, NULL, NULL)`, rate `0.9829`.
- Result: MATCH — separately published source aggregate preserved.

### Check 2 — 2025 school and composite key

- Bronze: 2025 Excel row 131, Cobb `633`, Hillgrove High `0707`, `FINE ARTS=97.52`.
- Transform path: shared ID normalization and `/100` conversion, then topic selection.
- Gold: `year=2025/schools.parquet`, `(2025, 633, 0707)`, rate `0.9752`; composite key resolves.
- Result: MATCH.

### Check 3 — 2025 extreme published value

- Bronze: 2025 Excel rows 645–646, network `7820108`, Mountain Education school `0108` and separate district row, both `FINE ARTS=17.07`.
- Transform path: 7-digit network ID passes through; published value is divided by 100, with no out-of-range mask.
- Gold: school and district files each carry `0.1707` on their respective keys.
- Result: MATCH — both detail levels remain distinct; no derived district averaging.

### Check 4 — 2025 suppression

- Bronze: 2025 Excel row 524, Taliaferro district `731`, `SCHOOL ID=ALL`, `FINE ARTS=NA`.
- Transform path: repo reader's suppression conversion, shared sentinel nulling, topic selection.
- Gold: `year=2025/districts.parquet`, `(2025, 731, NULL)`, Fine Arts NULL; all 173 2025 markers reconcile identically.
- Result: MATCH.

### Check 5 — 2021 joint zero mask

- Bronze: 2021 Excel row 60, KidsPeace `622/0112`, all four rates `0`; 2022 same key has Fine Arts `NA`.
- Transform path: shared `_apply_joint_mask` lines 390–433 NULLs all-four-zero 2021 cells before topic selection.
- Gold: 2021 `(622, 0112)` Fine Arts NULL, row retained.
- Result: MATCH.

### Check 6 — 2021 lookback and retained zero

- Bronze: 2021 row 22, Hurricane Transition Academy `609/0392`, Fine Arts `0` and CTAE `100`; 2022 row 23, same key, Fine Arts `NA`. By contrast, 2021 row 479, `721/0391`, Fine Arts `0`, has no 2022 key.
- Transform path: shared `_apply_lookback_mask` lines 436–485 NULLs the first cell and retains the unmatched identity's zero.
- Gold: 2021 `(609, 0392)` Fine Arts NULL; `(721, 0391)` Fine Arts `0.0`. Both rows remain.
- Result: MATCH.

## Notes

- Three retained 2021 Fine Arts zeros remain ambiguous as published because their identities are absent from 2022; the contract states this limitation. This is an inherited source limitation, not a proven 2025-refresh defect.
- The world-language sibling may still stop at 2024, as the user noted; it is not a prerequisite for this topic's review.

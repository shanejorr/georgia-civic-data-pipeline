# Data Review: pathway_completion_world_language

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: The 2025 refresh preserves all 703 source rows and maps every World Language value correctly; all five years reconcile to current gold.

## Summary

- Review date: 2026-10-24 (America/New_York)
- Review mode: Contract-and-manifest-first, with independent workbook-to-Parquet comparison of every row
- Scope: shared pathway bronze -> shared module and topic transform -> contract -> validator -> gold
- Artifact freshness: FRESH — all five workbook hashes match the bronze profile; the 2025 workbook predates gold and manifest, and validation follows them.
- No previous review report was used as evidence.

## Files Reviewed

- Transform: `src/etl/education/georgiainsights/pathway_completion_world_language/transform.py`
- Shared source logic: `src/etl/education/georgiainsights/_pathway_completion_shared.py`
- Contract: `contracts/education/pathway_completion_world_language.odcs.yaml`
- Bronze files: the five 2021–2025 `Pathways Graduation Rates.xlsx` workbooks in `data/bronze/education/georgiainsights/pathway_graduation_rate/` (all rows, headers, and sheets inspected)
- Gold files: 15 files under `data/gold/education/pathway_completion_world_language/year=2021/` through `year=2025/`, three detail files per year
- Manifest: `data/gold/education/pathway_completion_world_language/_transform_manifest.json`
- Validation report: `data/gold/education/pathway_completion_world_language/_validation.json`
- Supporting docs: `docs/codex-review-contract.md`, `docs/contract-creation.md`, shared bronze `bronze-data-structure.md`, education domain conventions, and data-cleaning standards/checklist

## Contract Verification

- Schema/parquet column match: PASS — all 15 files and the contract have `year, district_code, school_code, world_language_pathway_rate` in that order, with `Int32, Utf8, Utf8, Float64` types.
- Column roles and grain: PASS — year, composite education geography keys, and one key metric; `(year, district_code, school_code)` is unique in all 3,476 gold rows.
- Metric units and derived quality checks: PASS — source 0–100 becomes `unit: proportion` on 0–1; the range SQL passed. Authored checks enforce one state row per year and no 2022–2025 zero rate.
- Categorical enums: N/A — no fact categorical or demographic field. The four source pathway columns are separate metric families, split into sibling topics.
- Detail levels and layout metadata: PASS — states, districts, schools; five year partitions; path template, local gold path, and available years agree with files.
- Foreign-key descriptors: PASS — district key joins districts; school key joins schools on `(district_code, school_code)`.
- Schema hash/version consistency: PASS — recomputed hash equals contract value `c589880a52b9615a2f88412a18339815e4ae58f15ecf2a0eb1bc0afefd5e8be9`; version `1.1.0`, year range 2021–2025, and current declaration agree.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest `2026-10-25T00:40:49Z`; validation `2026-10-25T00:44:11Z`, `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 24 passes, zero failures; all four contract SQL checks passed.
- Validator warnings explained: N/A — zero warnings. The high World Language null share is source suppression.
- §15b quality-check coverage (cross-column invariants authored): PASS — this single-metric fact has no component sum, co-null flag, or partitioning percentage family. Source-backed state-row and post-2021 zero-regime invariants are authored; shared four-column 2021 masks have transform-time count assertions.

## Manifest Verification

- Files processed coverage: PASS — one workbook per year, 2021–2025; each has the same nine columns and appears once. The 2025 workbook's sole sheet is named `2023`, but all 703 `COHORT YEAR` cells are 2025 and the filename agrees.
- Categorical and recode coverage: N/A — no categorical mappings are needed; `categorical_mappings` is empty. Aggregate sentinels and suppression markers were checked against cells.
- Row-count reconciliation: PASS — source and gold counts are 688, 690, 694, 701, and 703; total 3,476 each, zero filters, zero duplicate natural keys, expansion factor 1 every year.
- Metric stats sanity: PASS — source/gold non-null counts are 540, 388, 407, 394, 410; 2025 has 169 `NA` and 124 `TFS`, exactly 293 gold nulls. Its numeric range 90.91–100.00 becomes 0.9091–1.0.

## Row and Join Accounting

| Year | Bronze rows | State | District | School | Gold rows | Numeric World Language | Null gold rates |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2021 | 688 | 1 | 195 | 492 | 688 | 540 | 148 |
| 2022 | 690 | 1 | 194 | 495 | 690 | 388 | 302 |
| 2023 | 694 | 1 | 195 | 498 | 694 | 407 | 287 |
| 2024 | 701 | 1 | 197 | 503 | 701 | 394 | 307 |
| 2025 | 703 | 1 | 198 | 504 | 703 | 410 | 293 |

- Bronze file/year disposition: PASS — independent openpyxl reads found one data sheet and no blank data row per file; all data rows have the filename year and a gold key.
- Filter accounting: N/A — no source observation is filtered. Name fields are dimension attributes; the three other pathway measures are sibling facts; null metric rows remain.
- Join accounting: PASS — the only transform join is the 2021 zero-suppression lookback. Right-side 2022 keys are unique (690/690); 10 of 688 2021 identities lack a 2022 match and 12 2022 identities are new. The left join preserves all rows. Independent dimension checks found 199/199 district keys and 521/521 composite school keys, with unique dimension keys.
- Deduplication accounting: PASS — every source year has zero duplicate normalized geography keys, including 2025 (703/703); different years are separate keys. The collision guard and defensive dedup remove no row.
- Aggregation/unpivot accounting: N/A — no bronze rows collapse or expand and no rate is recomputed from other rows. State and district rates are published source rows, retained as such.

## Reconciliation Checks

- Artifact freshness: PASS — bronze checksums match the 2026-10-24 profile; manifest, contract, and gold follow the 2025 file, and validation follows them.
- Contract freshness: PASS — current transform declaration, contract columns/order, metric unit, hash, year span, and parquet agree; no `_metadata.json` dependency.
- Year coverage: PASS — precisely 2021–2025 in source, manifest, contract, and gold.
- Row preservation: PASS — full key and value comparison across all 3,476 workbook rows found zero missing or extra gold keys and zero value mismatches after documented 2021 masking.
- Column coverage: PASS — `COHORT YEAR` -> `year`; `SYSTEM ID`/`SCHOOL ID` -> padded geography keys, with `ALL` -> null; `WORLD LANGUAGE` -> rate divided by 100; names are dimension attributes; the other three rates belong to sibling facts.
- Recode accuracy: PASS — `NA`/`TFS` -> null, numeric rates -> proportions, aggregate sentinels -> null. In 2025, school rows are 302 numeric/119 `NA`/83 `TFS`; district rows 107/50/41; the state row is numeric.
- Asian-family demographic recodes (§5b): N/A — no demographic column.
- Demographic mutual exclusivity (§5a): N/A — no demographic column.
- Demographic collision aggregation before dedup (§5): N/A — no demographic column.
- Fact-table column order (§1): PASS — year, district, school, then metric.
- Forbidden columns absent (§11/§12): PASS — no `topic`, `detail_level`, names, or dimension attributes in parquet.
- Canonical column vocabulary (§16): PASS — one descriptive rate name; no grade, subject, component, or proficiency fields apply.
- Shared categorical utilities applied (§10a): N/A — no grade or subject categorical.
- Tidy long format (§9): PASS — one metric family with no encoded year or demographic columns.
- FK keys present in dimension tables (§13): PASS — all district and composite school keys resolve; neither dimension contains duplicate keys.
- Contract-driven API semantics: PASS — natural grain and nullable aggregate geography agree with contract joins and three detail levels.
- Standards compliance: PASS — 2025 IDs retain 3- or 7-character district codes and 4-character school codes; metric range and null semantics agree with bronze and contract.

## Spot Checks

### Check 1: 2025 numeric school and source year

- Bronze: `2025 Pathways Graduation Rates.xlsx`, Excel row 131, Cobb `633`, Hillgrove High `0707`, `COHORT YEAR="2025"`, `WORLD LANGUAGE="98.73"`.
- Transform path: shared `_read_one_file` checks in-file year against filename (lines 294–325); `_transform_one_year` casts and divides rate by 100 (lines 217–284).
- Gold: `year=2025/schools.parquet`, key `(633,0707)`, rate `0.9873` (float representation `0.9873000000000001`).
- Result: MATCH — preserved one to one.

### Check 2: 2025 suppression and seven-character district key

- Bronze: 2025 Excel row 645, district `7820108`, school `0108`, `WORLD LANGUAGE="TFS"`.
- Transform path: shared reader nulls `TFS`; shared `_transform_one_year` preserves full district and school IDs.
- Gold: `year=2025/schools.parquet`, key `(7820108,0108)`, rate `NULL`.
- Result: MATCH — row retained.

### Check 3: 2025 aggregate row

- Bronze: 2025 Excel row 704, `SYSTEM ID=ALL`, `SCHOOL ID=ALL`, `WORLD LANGUAGE="99.39"`.
- Transform path: shared `_transform_one_year` nulls both IDs, derives state, and divides by 100.
- Gold: `year=2025/states.parquet`, one row with both keys null and rate `0.9939`.
- Result: MATCH — published rate retained, no fabricated rollup.

### Check 4: 2025 district suppression and numeric rate

- Bronze: 2025 Excel row 524, Taliaferro `731/ALL`, `WORLD LANGUAGE="TFS"`; row 569, Ware `748/ALL`, `WORLD LANGUAGE="100.00"`.
- Transform path: sentinel nulling, district-level derivation, suppression handling, and division by 100.
- Gold: `year=2025/districts.parquet`: `(731,NULL) -> NULL`, `(748,NULL) -> 1.0`.
- Result: MATCH — both rows preserved.

### Check 5: 2021 joint zero mask and 2022 lookback

- Bronze: 2021 row 60, KidsPeace `(622,0112)`, all four rates `0`; 2021 row 22, Hurricane Transition Academy `(609,0392)`, World Language `0` and CTAE `100`, followed by World Language `NA` on the same key in 2022.
- Transform path: shared `_apply_joint_mask` (lines 390–433) and `_apply_lookback_mask` (lines 436–515), after unique-key guard. Independent recomputation found exactly 47 jointly masked rows and 101 additional World Language lookback cells.
- Gold: both 2021 World Language cells are `NULL`; 2021 retains exactly four World Language zeros whose 2022 evidence does not trigger either mask.
- Result: MATCH — documented cell masks, no row loss or aggregation.

### Check 6: earlier numeric era

- Bronze: 2022 state row 691, `WORLD LANGUAGE=98.93`.
- Transform path: common single-era cast and 0–100 to 0–1 rescale; aggregate IDs become null.
- Gold: `year=2022/states.parquet`, rate `0.9893`.
- Result: MATCH — same schema and value rule as 2025.

## Notes

- The only judgment-dependent treatment is the existing, documented 2021 zero mask. Its affected counts and all resulting values reconcile; this refresh does not change that rule.
- An independent openpyxl workbook-to-Parquet comparison checked every source key and World Language cell, with float tolerance `1e-12`. The 2025 minimum is high (90.91%), but it appears in the publisher workbook and no source value was altered to cause it.

# Data Review: ccrpi_climate_star_rating

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: Every 2025 school key and rating matches the new workbook, including quarter stars and exempt `NA` rows; the only row reduction across all years is one identical 2015 duplicate.

## Summary

- Review date: 2026-10-25
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review, prioritizing 2025
- Artifact freshness: FRESH — all eight bronze checksums match the structure report; the manifest covers all files and the passing validation follows it. The older approval hash needs renewal after this refresh (see Needs Follow-up).

## Files Reviewed

- Transform: `src/etl/education/georgiainsights/ccrpi_climate_star_rating/transform.py`
- Contract: `contracts/education/ccrpi_climate_star_rating.odcs.yaml`
- Bronze files: all eight `.xlsx`/`.xls` files in `data/bronze/education/georgiainsights/ccrpi_climate_star_rating/`, covering 2014–2019 and 2024–2025; raw cells read independently with openpyxl/xlrd
- Gold files: all eight `data/gold/education/ccrpi_climate_star_rating/year=*/schools.parquet` files
- Manifest: `data/gold/education/ccrpi_climate_star_rating/_transform_manifest.json`
- Validation report: `data/gold/education/ccrpi_climate_star_rating/_validation.json`
- Supporting docs: the topic's `bronze-data-structure.md`, `docs/codex-review-contract.md`, `docs/contract-creation.md`, education ETL conventions, and data-cleaning standards. The official [GaDOE School Climate page](https://ccrpireportspublic.gadoe.org/ccrpireportspublicweb/Views/Home/schoolClimate.html) confirms the 2024–25 Hold Harmless/noncomparison warning and `NA` exempt meaning.

## Contract Verification

- Schema/parquet column match: PASS — all parquet files contain `year` Int32, `district_code` String, `school_code` String, `school_climate_star_rating` Float64, in contract order.
- Column roles and grain: PASS — year, district FK, composite school FK, one metric; `(year, district_code, school_code)` is unique in gold.
- Metric units and derived quality checks: PASS — rating unit and [1, 5] bounds; authored whole-star check through 2024 and quarter-star check from 2025 match source values.
- Categorical enums: N/A — no gold categorical or demographic. The 2025 source `Comparison Group` is explicitly omitted.
- Detail levels and layout metadata: PASS — only school files, year partitioning, correct path template, and exactly the eight source years.
- Foreign-key descriptors: PASS — district key and composite `(district_code, school_code)` school key match dimension contracts.
- Schema hash/version consistency: PASS — transform and contract both specify `2.0.0`. The schema hash `6688f79cce941b9180fa824ee3d2cccc4fba2c44eeb61e785b8dbd3549d5879` is unchanged from the pre-refresh contract because no gold schema field changed; available years and year range now include 2025.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest generated `2026-10-25T15:48:27Z`; validation ran `2026-10-25T15:49:26Z` with `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all 20 checks pass, including five contract SQL checks and composite school FK resolution.
- Validator warnings explained: N/A — no warning-status checks. The 89 null 2025 ratings exactly match source `NA`/`Exempt` rows.
- §15b quality-check coverage (cross-column invariants authored): PASS — range, year-specific rating steps, and school-only key population are checked; no component formula or partition total exists.

## Manifest Verification

- Files processed coverage: PASS — all eight source files occur once, with correct in-file years, eras, row counts, and columns. The 2025 sheet has 2,302 data rows, seven columns, and no formula cells.
- Categorical and recode coverage: PASS — empty `categorical_mappings` is appropriate without a gold categorical. The 2025 renamed IDs are key renames; all seven observed comparison-group labels are intentionally outside the gold schema.
- Row-count reconciliation: PASS — manifest totals 18,195 bronze and 18,194 gold, with one explicit 2015 duplicate filter. Independent raw-workbook versus parquet multiset comparison finds no other loss or fabrication.
- Metric stats sanity: PASS — independent gold scans reproduce per-year counts, nulls, min/max, and means. For 2025: 2,213 numeric ratings, 89 nulls, min 1, max 5, mean 3.9808.

## Row and Join Accounting

| Year | Bronze | Gold | Disposition |
| --- | ---: | ---: | --- |
| 2014 | 2,261 | 2,261 | All preserved; in-file 2014 overrides publication-date filename |
| 2015 | 2,271 | 2,270 | One byte-identical duplicate removed |
| 2016 | 2,269 | 2,269 | All preserved |
| 2017 | 2,235 | 2,235 | All preserved |
| 2018 | 2,278 | 2,278 | All preserved |
| 2019 | 2,279 | 2,279 | All preserved; `.xls` era |
| 2024 | 2,300 | 2,300 | All preserved; numeric school IDs padded |
| 2025 | 2,302 | 2,302 | All preserved; renamed IDs and quarter stars |

- Bronze file/year disposition: PASS — all files are single-sheet school data; 2020–2023 have no source or gold file. Name fields are dimension attributes; old CCRPI scores live in another topic; the 2025 comparison-group label is deliberately omitted.
- Filter accounting: PASS — transform lines 435–455 remove one source row. The 2015 workbook rows 1560–1561 are identical on every field: Murray County `705`, Spring Place Elementary `1052`, CCRPI 68.6, rating 5; gold has one such school row. No 2025 row is filtered.
- Join accounting: PASS — no join occurs in the transform. Independently joining 2025 gold to dimension keys finds zero unmatched district or composite school keys and zero duplicate right-side keys. The validator covers all years.
- Deduplication accounting: PASS — the 2015 pair is the sole duplicate natural key in all eight source files; 2025 has 2,302 distinct school keys. The retained 2015 rating matches both source copies.
- Aggregation/unpivot accounting: N/A — one source row becomes one gold row apart from the identical duplicate. There is no multirow metric formula to recompute; both inputs to the duplicate collapse and its single gold output were checked.

## Reconciliation Checks

- Artifact freshness: PASS — current source SHA-256 values match all eight checksums in the bronze structure report; the manifest and validation postdate the 2025 file.
- Contract freshness: PASS — 2025 coverage, quarter-step check, and null meaning match current transform and gold; no `_metadata.json` dependency.
- Year coverage: PASS — source, manifest, contract available years, and gold contain 2014–2019, 2024, and 2025 only.
- Row preservation: PASS — exhaustive tuple reconciliation finds only the documented second copy of the 2015 Spring Place row removed.
- Column coverage: PASS — `Year`/`School Year` supplies `year`; old/new ID fields supply the FKs; source star rating supplies the metric. Every excluded source field has an explicit disposition.
- Recode accuracy: PASS — 2025 district IDs remain three or seven digits, school IDs remain four digits, and all 89 source `NA` ratings become null. The `Exempt` label marks exactly those 89 source rows.
- Asian-family demographic recodes (§5b): N/A — no demographics.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographics.
- Demographic collision aggregation before dedup (§5): N/A — no demographics.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — year, district, school, rating.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — only the four contract columns appear in gold.
- Canonical column vocabulary (§16): PASS — rating field name and 1–5 scale are appropriate.
- Shared categorical utilities applied (§10a): N/A — no grade-level or academic-subject column.
- Tidy long format (§9): PASS — no wide categorical, demographic, or year columns.
- FK keys present in dimension tables (§13): PASS — all 2025 keys resolve; right-side dimension keys are unique. Validator reports all-years FK resolution for 245 district and 2,501 school keys.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — school-level grain and composite FK are coherent; no categorical filter is declared.
- Standards compliance (§1–§16): PASS — IDs, types, metric scale, geography, null treatment, measure family, manifest, and export layout agree with actual source and gold.

## Spot Checks

### Check 1: 2025 quarter star

- Bronze: `2025 School Climate Star Ratings.xlsx`, row 129: Barrow County `607`, County Line Elementary School `0105`, group `Elem`, rating 4.75.
- Transform path: era-4 signature/rename map (lines 130–188), Float64 cast (lines 282–298).
- Gold: `(2025, 607, 0105, 4.75)`.
- Result: MATCH — quarter star preserved exactly.

### Check 2: 2025 exemption

- Bronze: same workbook, row 47: Atlanta Public Schools `761`, Hank Aaron New Beginnings Academy `0403`, group `Exempt`, literal rating `NA`.
- Transform path: reader converts `NA` to null; `_check_exempt_matches_null_rating` checks all 2025 rows (lines 310–337).
- Gold: `(2025, 761, 0403, NULL)`.
- Result: MATCH — all 89 exempt labels match the 89 gold nulls by key.

### Check 3: 2025 charter key

- Bronze: same workbook, row 2: Academy For Classical Education, district `7830623`, school `0623`, rating 4.75.
- Transform path: era-4 IDs cast to strings and padded only to minimum width (lines 282–298).
- Gold: `(2025, 7830623, 0623, 4.75)`; school composite key resolves.
- Result: MATCH.

### Check 4: 2024 numeric school ID

- Bronze: `2024 School Climate Star Rating.xlsx`, row 17: Baldwin County system `605`, Oak Hill MS school ID numeric 100, rating 3.
- Transform path: prior-era rename and `zfill(4)` (lines 165–188, 282–298).
- Gold: `(2024, 605, 0100, 3.0)`.
- Result: MATCH.

### Check 5: 2014 year and 2015 duplicate

- Bronze: `CCRPI Score and School Climate Star Rating 04.14.15.xlsx`, row 2: in-file 2014, Appling County `601`, Appling County High School `0103`, rating 4; gold `(2014, 601, 0103, 4.0)`. The two 2015 Spring Place rows 1560–1561 are identical on all source fields.
- Transform path: in-file year wins (lines 364–389); collision guard and deduplication run at lines 423–455.
- Gold: one 2015 Spring Place row, rating 5.0.
- Result: MATCH — 2014 is correctly dated and the duplicate removal is valid.

## Needs Follow-up

- `topic-status.yaml` still records this topic's 2026-06-23 approved hash `a80a23278947b9432752a95e477bf1840a1250b62674ba3cb9c6381da8643489`. Current gold hashes to `713b39ef6f899a1dcead0968984fe04f4307b4840ec6d7126a01b6f1957f9b12`. This expected refresh drift needs the normal approval step to capture a new baseline.
- The 2025-only `Comparison Group` grade-band label is intentionally omitted. Ratings remain accurate, but users cannot filter by the publisher's 2025 group. A later product decision could add it as a categorical schema change.

## Notes

- This audit changed no transform, bronze, gold, contract, validator, or approval file. No prior review report informed the findings.
- GaDOE says 2025 ratings should not be compared with prior years; the contract states this limitation.

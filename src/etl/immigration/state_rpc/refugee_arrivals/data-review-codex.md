# Data Review: refugee_arrivals

## Verdict

**Status**: NEEDS FIXES
**Must-fix count**: 1

Summary: Bronze-to-gold counts, recodes, OCR-era Georgia rows, grid construction, contract schema, and validator results reconcile; one generated contract limitation understates the served categorical cardinality.

## Summary

- Review date: 2026-09-23
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py/_extract.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all 15 profiled bronze checksums match, there are no unanalyzed files, the manifest was generated at `2026-09-24T01:46:28.926807+00:00`, and the passing validation followed at `2026-09-24T01:49:45.065109+00:00`.
- OCR scope: no whole-file OCR was rerun. FY2022 was spot-checked on its Georgia page (page 4), and FY2024 on its Georgia pages (pages 5-6), using the checksum-keyed cached page images and cell rereads.

## Files Reviewed

- Transform: `src/etl/immigration/state_rpc/refugee_arrivals/transform.py`
- Extraction helper: `src/etl/immigration/state_rpc/refugee_arrivals/_extract.py`
- Contract: `contracts/immigration/refugee_arrivals.odcs.yaml`
- Bronze files: all 15 current reports — FY2012-FY2020 spreadsheets, FY2021-FY2025 PDFs, and the FY2026 through-August PDF; direct row checks covered every layout era (X1, X2, P1, P1-image, P2, P3, P4).
- Gold files: 15 `year=2012` through `year=2026` `states.parquet` partitions (1,035 rows total).
- Manifest: `data/gold/immigration/refugee_arrivals/_transform_manifest.json`
- Validation report: `data/gold/immigration/refugee_arrivals/_validation.json`
- Supporting docs: `data/bronze/immigration/state_rpc/refugee_arrivals/bronze-data-structure.md`, `docs/contract-creation.md`, `docs/codex-review-contract.md`, the ETL/domain instructions, and the data-cleaning/review workflow skills.

## Contract Verification

- Schema/parquet column match: PASS — every partition has exactly `year` Int32, `county_fips` String, `nationality` String, `num_arrivals` Int64, in contract order.
- Column roles and grain: PASS — natural grain is `year`, nullable statewide `county_fips`, and `nationality`; all 1,035 tuples are unique.
- Metric units and derived quality checks: PASS — `num_arrivals` is the sole key metric with `unit: count`; the non-negative derived check and five authored topic checks all pass.
- Categorical enums: FAIL — the 69-value enum and gold distinct values match exactly (68 nationalities plus `all`), but generated limitations text calls that set “68 values.” See Fix 1.
- Detail levels and layout metadata: PASS — `states` only, yearly partitions, and `immigration/refugee_arrivals/year={year}/{detail}.parquet` match disk.
- Foreign-key descriptors: PASS — `county_fips` correctly targets the global counties dimension and is NULL in every statewide row.
- Schema hash/version consistency: PASS — current gold and contract validate together at version `1.0.0`, schema hash `c88782239d7319c3ef448270d77ef052934fbbd4fc0ea1693f86545aed3d39d7`.

## Validator Verification

- `_validation.json` fresh + passing: PASS — `passed: true`, 20 pass / 0 fail / 0 warning, timestamp 3 minutes 16 seconds after the manifest.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all named checks pass, including all 8 contract quality checks.
- Validator warnings explained: N/A — no warnings.
- §15b quality-check coverage (cross-column invariants authored): PASS — checks enforce total = nationality sum, a complete 69-row grid per year, statewide geography nulling, no unexpected NULL metric, exact expected Georgia totals and year set, allowed vocabulary, and non-negative counts.

## Manifest Verification

- Files processed coverage: PASS — every one of the 15 checksum-matched bronze files appears once with the correct FY and era; gold covers FY2012-FY2026 with no gaps or extras.
- Categorical and recode coverage: PASS — every observed Georgia label is explicitly mapped, the five observed spelling/truncation variants resolve correctly, `unmapped_count` is 0, and manifest/gold/enum values agree.
- Row-count reconciliation: PASS — 10,439 report rows were read. The explicit Georgia filter removed 10,019 other-state/national rows; the retained printed Georgia rows were projected onto 15 × (68 nationalities + `all`) = 1,035 gold rows. The manifest's mechanical `total_filtered` (bronze minus gold) is 9,404 because zero-filled grid rows are created; its explicit filter ledger and `row_flow` note correctly account for the transformation.
- Metric stats sanity: PASS — 69 non-null, non-negative counts per year; each year's maximum is its `all` total, and actual totals are exactly 2,520, 2,710, 2,694, 2,889, 3,017, 1,872, 829, 1,189, 375, 385, 818, 2,227, 3,227, 1,442, and 286.

## Row and Join Accounting

- Bronze file/year disposition: PASS — every report supplies one fiscal year; later-report selection is a no-op with the current one-file-per-year inventory. FY2026 is explicitly partial through 2026-08-31.
- Filter accounting: PASS — only rows outside Georgia plus each national total are removed (10,019 explicitly recorded). PDF month columns are read for row reconciliation and deliberately deferred under the annual fiscal-year topic rule.
- Join accounting: PASS — the only data-shaping joins cross 15 unique years with 68 unique nationality tokens, then left-join unique printed `(year, nationality)` cells. The pre-join duplicate-token guard passes; the result is exactly 1,020 nationality cells plus 15 totals, with no row multiplication.
- Deduplication accounting: PASS — text-layer page-break duplicates are dropped only after identical `(state, nationality, values)` comparison (11 in FY2021, 20 in FY2023, 1 in FY2026; none in FY2025). Current file selection produces no cross-report collision, and final natural-key duplicate count is 0.
- Aggregation/unpivot accounting: PASS — no multi-row metric aggregation occurs except FY2025's documented total (31 nationality rows sum to 1,442). Missing year/nationality combinations are deliberately zero-filled only after every year's printed rows reconcile to the state total.

## Reconciliation Checks

- Artifact freshness: PASS — checksum gate reports all 15 files matched and no unanalyzed files.
- Contract freshness: PASS — current parquet matches the transform-emitted contract; there is no `_metadata.json` dependency.
- Year coverage: PASS — FY2012-FY2025 year-end plus FY2026 YTD, exactly as bronze and manifest specify.
- Row preservation: PASS — every printed Georgia nationality row survives with its count; absent vocabulary members become source-backed real zeros, and each `all` row is source total or documented FY2025 sum.
- Column coverage: PASS — state/year, nationality, and annual total have clear lineage; duplicate Excel cumulative columns, national/other-state rows, month detail, titles, and footers have documented dispositions.
- Recode accuracy: PASS — long/truncated Central African Republic, DRC, South Sudan, Sri Lanka, and Gambia labels map without semantic collapse; Congo/DRC and Sudan/South Sudan remain distinct.
- Asian-family demographic recodes (§5b): N/A — no demographic column.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — `nationality=all` is an explicitly marked total, not a demographic rollup.
- Demographic collision aggregation before dedup (§5): N/A.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — `year`, `county_fips`, `nationality`, `num_arrivals`.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — the single count uses `num_arrivals`.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A.
- Tidy long format (§9 — no demographics/years/components as column names): PASS.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): N/A — the only FK is intentionally NULL at statewide grain.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — the enum-backed nationality filter, `all` total semantics, key metric, and statewide geography are coherent.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — fiscal-year semantics, FY2026 partial coverage, exact unsuppressed counts, zero semantics, types, disclosure exemption, and one-measure-family scope are documented and enforced.

## Spot Checks

### Check 1 — Excel X1

- Bronze: FY2015 Georgia row 187 is total 2,889; Afghanistan is 32 and Burma is 963, with FY and cumulative cells equal.
- Transform path: `read_excel_report()` -> `georgia_rows()` -> `map_nationalities()` -> `build_grid()`.
- Gold: FY2015 `all=2889`, `afghanistan=32`, `burma=963`.
- Result: MATCH

### Check 2 — Excel X2

- Bronze: FY2020 Georgia has 20 nationality rows totaling 375; Burma is 128 and Dem. Rep. Congo is 94.
- Transform path: X2 header detection, explicit nationality map, and annual grid.
- Gold: FY2020 `all=375`, `burma=128`, `dem_rep_congo=94`.
- Result: MATCH

### Check 3 — text PDF P1 recode

- Bronze: FY2021 Georgia total is 385 and printed `Dem. Rep. Con..` is 180; the 21 nationality rows sum to 385.
- Transform path: header/footer band parse -> identical page-break dedup -> `LABEL_VARIANTS` -> total reconciliation.
- Gold: FY2021 `all=385`, `dem_rep_congo=180`.
- Result: MATCH

### Check 4 — OCR P1-image, Georgia page only

- Bronze: FY2022 page 4 visibly prints Georgia total monthly cells summing to 818, Afghanistan 44, and Syria 155. The cached digit-only reread resolves Afghanistan November to 5 and Syria's damaged total to 155 with one reconciling reading each.
- Transform path: Georgia-block OCR -> per-row month/total reconciliation -> state-total reconciliation -> explicit recode/grid.
- Gold: FY2022 `all=818`, `afghanistan=44`, `syria=155`.
- Result: MATCH

### Check 5 — OCR P2, Georgia pages only

- Bronze: FY2024 pages 5-6 visibly print Georgia total 3,227; Congo 17, Nicaragua 123, and Syria 287. Cached rereads resolve Congo February to 3 and Nicaragua March to 5 uniquely.
- Transform path: two-page Georgia block -> cell reread -> row/state reconciliation -> grid.
- Gold: FY2024 `all=3227`, `congo=17`, `nicaragua=123`, `syria=287`.
- Result: MATCH

### Check 6 — P3 aggregation and P4 partial year

- Bronze: FY2025 has no state-total row; its 31 Georgia nationality rows sum to 1,442 (Burma 204). FY2026 prints Georgia total 286 and South Africa 286 as its only Georgia nationality.
- Transform path: `georgia_totals()` coalesces the printed total with a row sum only when the total row is absent; FY2026 period is pinned through 2026-08-31.
- Gold: FY2025 `all=1442`, `burma=204`; FY2026 `all=286`, `south_africa=286`.
- Result: MATCH

### Check 7 — filtered and zero-filled disposition

- Bronze: non-Georgia and national rows are outside topic scope; Algeria is absent from Georgia FY2015 while the year's printed Georgia rows fully reconcile to 2,889.
- Transform path: `georgia_rows()` records/removes non-Georgia rows; `build_grid()` fills an absent vocabulary cell with 0 only after reconciliation.
- Gold: no non-Georgia geography is present and FY2015 `algeria=0`; the 68 nationality parts still sum to `all=2889`.
- Result: MATCH

## Required Fixes

### Fix 1: Correct the generated nationality cardinality text

- **Severity**: LOW
- **Issue**: The transform passes the number of nationality tokens (68) into prose that calls the served set “68 values” while also saying that set includes `all`. The served categorical actually has 69 values: 68 nationalities plus `all`.
- **Evidence**: Gold contains 69 distinct `nationality` values in every year and the contract enum/quality check correctly contains 69; `contracts/immigration/refugee_arrivals.odcs.yaml` nevertheless says “68 values: every nationality ... plus 'all'.” The manifest independently records 68 nationality tokens, excluding `all`.
- **Location**: `src/etl/immigration/state_rpc/refugee_arrivals/transform.py:979-981`
- **Suggested fix**: Change the limitations text to say “68 nationalities plus `all` (69 values)” or pass `vocab_size + 1` when describing total enum values, then rerun the transform so the contract is re-emitted and validation remains fresh.

## Notes

- No transform, bronze, gold, contract, manifest, validator, cache, or documentation file was modified during this review.
- The OCR checks were deliberately limited to Georgia's cached source-page renders; no whole-file OCR was rerun.

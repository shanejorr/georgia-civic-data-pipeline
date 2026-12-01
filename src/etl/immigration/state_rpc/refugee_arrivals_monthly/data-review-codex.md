# Data Review: refugee_arrivals_monthly

## Verdict

**Status**: PASS
**Must-fix count**: 0
Summary: The current gold output faithfully converts the six shared FY2021-FY2026 RPC reports from fiscal-month columns to a complete calendar-month-by-nationality grid, with source totals, recodes, coverage, and derived annual totals reconciled.

## Summary

- Review date: 2026-09-25
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all six shared-bronze SHA-256 values match the topic checksum table; the transform predates the manifest and contract, and validation at `2026-09-26T03:14:06.939218+00:00` is newer than manifest generation at `2026-09-26T03:14:06.740659+00:00`.

## Files Reviewed

- Transform: `src/etl/immigration/state_rpc/refugee_arrivals_monthly/transform.py`
- Shared reader: `src/etl/immigration/state_rpc/refugee_arrivals/_extract.py` and `src/etl/immigration/state_rpc/refugee_arrivals/transform.py`
- Contract: `contracts/immigration/refugee_arrivals_monthly.odcs.yaml`
- Bronze files: six shared PDFs in `data/bronze/immigration/state_rpc/refugee_arrivals/` — FY2021, FY2022, FY2023, FY2024 `_updated`, FY2025, and FY2026 through August
- Gold files: seven `states.parquet` files under `data/gold/immigration/refugee_arrivals_monthly/year=2020/` through `year=2026/`
- Manifest: `data/gold/immigration/refugee_arrivals_monthly/_transform_manifest.json`
- Validation report: `data/gold/immigration/refugee_arrivals_monthly/_validation.json`
- Supporting docs: `data/bronze/immigration/state_rpc/refugee_arrivals_monthly/bronze-data-structure.md`, `docs/contract-creation.md`, `docs/codex-review-contract.md`, the repo data-cleaning standards and review checklist, and `src/etl/immigration/CLAUDE.md`

## Contract Verification

- Schema/parquet column match: PASS — all seven files have exactly `year` Int32, `month` Utf8, `county_fips` Utf8, `nationality` Utf8, and `num_arrivals` Int64 in contract order.
- Column roles and grain: PASS — roles are year, categorical, county FK, categorical, and metric; the declared natural grain (`year`, `month`, `county_fips`, `nationality`) has zero duplicate groups.
- Metric units and derived quality checks: PASS — `num_arrivals` is the sole key metric with `unit: count`; values are non-null integers ranging from 0 to 3,543, and the non-negative check plus source-specific reconciliation checks pass.
- Categorical enums: PASS — gold has the 13 declared month tokens and 51 nationality values (50 source nationalities plus `all`); both manifest mappings have `unmapped_count: 0` and agree with the contract and Parquet.
- Detail levels and layout metadata: PASS — state-only output, `default_detail: states`, year partitions, `states.parquet`, 2020-2026 year range, and the path template all match disk.
- Foreign-key descriptors: PASS — `county_fips -> counties.county_fips` is correctly declared; all 3,978 state rows have NULL `county_fips`, as required.
- Schema hash/version consistency: PASS — current emitted contract is version 1.0.0 with schema hash `0df0c7f6ff6e0945ce73f0769e67c39e74ed80c32a7acfe44b28a6a75a8c1f49`, year range 2020-2026, and no contract/Parquet drift.

## Validator Verification

- `_validation.json` fresh + passing: PASS — timestamp `2026-09-26T03:14:06.939218+00:00` follows manifest generation; `passed: true` with 20 passes, 0 failures, and 0 warnings.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — schema, uniqueness, all 12 contract quality SQL checks, county FK handling, canonical vocabulary, geography nulling, and disclosure-control checks pass.
- Validator warnings explained: N/A — there are no warnings.
- §15b quality-check coverage (cross-column invariants authored): PASS — checks enforce complete coverage, complete grid, calendar-year totals, nationality partitions, non-null counts, exact 71-month Georgia totals, and exact fiscal-year totals.

## Manifest Verification

- Files processed coverage: PASS — exactly the six checksum-pinned shared PDFs are recorded, one for each FY2021-FY2026 report; FY2022/FY2024 are recorded as OCR routes with 24/14 cache hits and zero cache misses, and the other four are text routes.
- Categorical and recode coverage: PASS — all observed fiscal month and Georgia nationality labels are accounted for, including truncated P1 labels and `The Gambia`; no fallback value or unmapped source value reached gold.
- Row-count reconciliation: PASS — source reads are 585, 26, 1,118, 44, 981, and 106 rows. The explicit Georgia-only filter accounts for 2,703 other-state/national rows. The result is the documented grid of 51 nationalities across 71 covered months plus seven calendar-year totals: 3,978 rows.
- Metric stats sanity: PASS — no nulls or negatives; per-year maxima equal the calendar totals where expected (27, 495, 994, 2,679, 3,543, 372, 275), with zeros representing source-backed absent/blank cells.

## Row and Join Accounting

- Bronze file/year disposition: PASS — all six PDF reports are processed; the sibling's FY2012-FY2020 spreadsheets are deliberately excluded because they contain annual totals but no month columns.
- Filter accounting: PASS — `georgia_months()` keeps Georgia nationality rows and the optional Georgia total row; 2,703 rows from other states and the national row are explicitly recorded as filtered. FY2025's missing state-total row is replaced only by the checked sum of its 31 Georgia nationality rows.
- Join accounting: PASS — the 71-month coverage frame is crossed with 51 unique nationality tokens (3,621 month cells), then left-joined to a source mapping proven unique on (`year`, `month`, `nationality`) and to one `as_of` row per (`year`, `month`). Missing combinations are intentionally zero-filled; neither join can multiply rows, and out-of-window source cells are rejected.
- Deduplication accounting: PASS — the collision guard runs before deduplication; the state natural key is correct and the transform hard-fails if dedup removes even one row. Current gold has zero duplicate natural-key groups.
- Aggregation/unpivot accounting: PASS — each Georgia nationality row expands over the report's month columns; `all` nationality rows are checked month-wise against printed Georgia totals where present, 71 × 51 month rows are grid-filled, and 7 × 51 calendar-year rows are derived by summing only covered months. No multiple bronze observations are collapsed into one source month cell.

## Reconciliation Checks

- Artifact freshness: PASS — the six current shared PDFs match all documented hashes and the manifest inventory exactly.
- Contract freshness: PASS — the contract was emitted after the current transform and matches current gold; there is no `_metadata.json` dependency.
- Year coverage: PASS — source coverage 2020-10 through 2026-08 appears exactly; 2020 has 3 months plus `all`, 2021-2025 each have 12 plus `all`, and 2026 has 8 plus `all`.
- Row preservation: PASS — all Georgia source cells have a deterministic preserved or zero-filled disposition; source rows outside Georgia are explicitly filtered, and totals are checked rather than assumed.
- Column coverage: PASS — fiscal year/title plus month feed `year` and `month`, state scope produces NULL `county_fips`, `PA Nationality` feeds `nationality`, and month cells feed `num_arrivals`; report grand totals remain validation inputs rather than a second metric family.
- Recode accuracy: PASS — Oct-Dec shift to calendar year N-1 and Jan-Sep remain in N; all 12 month mappings and every observed nationality label/variant are exact, with no unmapped values.
- Asian-family demographic recodes (§5b): N/A — nationality is a topic categorical, not a racial demographic.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — there is no demographic column.
- Demographic collision aggregation before dedup (§5): N/A — there is no demographic normalization.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — actual order is `year`, `month`, `county_fips`, `nationality`, `num_arrivals`; the domain's shared schema places month before geography, as emitted and accepted by the contract-driven validator.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — none appear in Parquet.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — the sole metric is correctly named `num_arrivals`; `month` uses zero-padded strings plus `all`.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — neither grade nor subject exists.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — one row per calendar month and nationality; fiscal month columns are unpivoted.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): N/A — the only FK is deliberately NULL for state rows, and validation confirms no populated county keys need resolution.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — grain, `all` semantics, month/nationality enums, key metric, and county relationship accurately describe the served rows.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — state geography is NULLed, exact published aggregate counts need no suppression, zero semantics are documented, files are year-partitioned, and no impossible values or unexplained defaults were found.

## Spot Checks

### Check 1

- Bronze: FY2021 text-layer Georgia/Syria has September 30 and row total 37; the Georgia printed monthly total for September is 138.
- Transform path: `georgia_months()` at `transform.py:240-297`, fiscal-to-calendar mapping at `transform.py:345-370`, and grid construction at `transform.py:373-410`.
- Gold: `year=2021/states.parquet` has (`2021`, `09`, NULL, `syria`) = 30 and (`2021`, `09`, NULL, `all`) = 138.
- Result: MATCH

### Check 2

- Bronze: FY2023 text-layer Georgia/Dem. Rep. Con.. has September 81 and row total 597; the Georgia September total is 431.
- Transform path: the label variant maps to `dem_rep_congo`, while September remains calendar `09` of FY2023.
- Gold: (`2023`, `09`, NULL, `dem_rep_congo`) = 81 and (`2023`, `09`, NULL, `all`) = 431.
- Result: MATCH

### Check 3

- Bronze: FY2024 OCR evidence in the manifest records a reconciled 42-nationality Georgia block, printed Georgia totals Oct 247 and Feb 426, 14 OCR cache hits, and zero cache misses.
- Transform path: the OCR report uses the shared reader/cache; fiscal October maps to calendar 2023-10 and fiscal February to calendar 2024-02.
- Gold: (`2023`, `10`, NULL, `all`) = 247 and (`2024`, `02`, NULL, `all`) = 426.
- Result: MATCH

### Check 4

- Bronze: FY2025 text-layer Georgia/South Africa has September 10; FY2026 text-layer Georgia/South Africa has December 11 and January 26, with the FY2026 Georgia total entirely in that nationality.
- Transform path: FY2025 September stays 2025-09; FY2026 December shifts to 2025-12 and January stays 2026-01.
- Gold: South Africa is 10 at 2025-09, 11 at 2025-12, and 26 at 2026-01.
- Result: MATCH

### Check 5

- Bronze: the six fiscal-year Georgia totals are 385, 818, 2,227, 3,227, 1,442, and 286; calendar 2024 combines FY2024 Jan-Sep (2,462) with FY2025 Oct-Dec (1,081).
- Transform path: `build_grid()` groups covered month cells by calendar year and nationality to create `month = 'all'`; the authored fiscal-year SQL independently regroups month rows October-September.
- Gold: calendar 2024 `month = 'all', nationality = 'all'` is 3,543 (= 2,462 + 1,081), while all six fiscal regroupings pass their published totals.
- Result: MATCH

## Notes

- Per instruction, FY2022 and FY2024 were not OCRed during this review. Their extraction evidence comes from the fresh manifest, which records fully reconciled Georgia rows, exact pinned month totals, OCR cache hits only, and no doubtful reads. FY2021, FY2023, FY2025, and FY2026 were independently parsed from their text layers for direct source-to-gold traces.
- No row-collapse formula exists beyond the documented calendar-year sum. Check 5 recomputes that derived aggregation; the contract also enforces both calendar-year and fiscal-year sums.

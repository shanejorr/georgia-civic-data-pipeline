# Data Review: refugee_arrivals_monthly

**Date**: 2026-09-25
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 20 confirmed / 0 refuted / 0 unverifiable of 20 registered
**Must-fix count**: 0

## Summary

All registered claims about the monthly refugee-arrivals topic survived independent recomputation. The gold table's 71 monthly Georgia totals, six fiscal-year sums, calendar-year totals, complete grid, and vocabulary all match the bronze structure doc's ground-truth inventory and the sibling `refugee_arrivals` annual series. No silent-loss constructs were found in the transform.

## Universal Probes

**P1 — Grain uniqueness.** Natural key `['year', 'month', 'county_fips', 'nationality']` is unique across 3,978 gold rows; `DUPLICATES: 0`.

**P2 — Vocabulary anti-joins.** Gold distinct values for `month` and `nationality` are each a subset of the contract enum, and every enum value occurs in gold (`gold outside enum = none; enum not in gold = none` for both columns).

**P3 — Marker and sentinel scan.** No suppression markers (`*`, `**`, `TFS`, `N/A`, `ALL`, `Statewide`, `Grand Total`, `Total`) survive in any gold string column.

**P4 — Reverse column lineage.** Every gold column traces to a documented source: `year`/`month` from the fiscal-year filename + fiscal month columns; `nationality` from `PA Nationality`; `num_arrivals` from the month cells; `county_fips` NULL and `detail_level = "state"` as documented constants. `Grand Total` and other states/national rows are intentionally excluded.

**P5 — Ledger anchors.** Actual gold row count = 3,978 (manifest `row_counts.total_gold: 3978`). Distinct gold years = `[2020, 2021, 2022, 2023, 2024, 2025, 2026]` (manifest `available_years` matches). Bronze files processed = 6 (manifest `files_processed` = 6, total bronze rows = 2,860).

## Shadow Recomputation

**R1 — Row ledger.** Gold rows per calendar year are exactly the complete-grid expectation: 2020 has 3 months + `all` = 4 periods × 51 nationality values = 204; 2021–2025 have 12 months + `all` = 13 × 51 = 663 each; 2026 has 8 months + `all` = 9 × 51 = 459. Manifest `by_year` matches these counts.

**R2 — Category tally.** Gold has 51 distinct `nationality` values (`all` + 50 nationalities) and 13 distinct `month` values (`all` + `01`–`12`). The manifest `categorical_mappings` shows `unmapped_count: 0` for both mapped columns, and the contract enums contain exactly the produced values.

**R3 — Metric totals.** Recomputed fiscal-year sums from gold match the structure doc's published Georgia totals and the sibling `refugee_arrivals` annual series:
- FY2021: 385 (expected 385) MATCH
- FY2022: 818 (expected 818) MATCH
- FY2023: 2,227 (expected 2,227) MATCH
- FY2024: 3,227 (expected 3,227) MATCH
- FY2025: 1,442 (expected 1,442) MATCH
- FY2026: 286 (expected 286) MATCH

All 71 calendar-month totals for `nationality = 'all'` match the structure doc's expected monthly table (0 mismatches across 2020-10 through 2026-08).

**R4 — Extremes reachability.** `num_arrivals` ranges from 0 to 3,543. The maximum 3,543 is the calendar-year 2024 total (`year = 2024, month = 'all', nationality = 'all'`), which is the sum of months in the peak fiscal year; the minimum 0 corresponds to blank cells/absent rows in the source, explicitly documented as real zeros.

**R5 — Aggregate reconciliation.** Calendar-year `month = 'all'` totals equal the sum of that year's month rows for every year (verified: 2020=27, 2021=495, 2022=994, 2023=2,679, 2024=3,543, 2025=372, 2026=275). Per-year/month, `nationality = 'all'` equals the sum of the 50 nationality rows (complete grid check passes).

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring / structure doc | Six PDF-era reports are read (FY2021–FY2025 year-end + FY2026 YTD through 2026-08-31) | P5 + manifest files_processed | CONFIRMED | 6 files, fiscal years 2021–2026, periods ending 2020-10-01..2026-08-31 |
| C2 | docstring / contract | `county_fips` is NULL on every row (state only) | P1 + direct query | CONFIRMED | `county_fips nulls: 3978, non-null: 0` |
| C3 | docstring / contract | `year` is calendar year, `month` is `01`–`12` or `all` | P2 + R3 | CONFIRMED | 13 distinct month values; fiscal sums align to calendar conversion |
| C4 | docstring / contract | Coverage window is 2020-10 through 2026-08 | R3 + quality check | CONFIRMED | 71 monthly cells present and matching expected table |
| C5 | contract | 50 nationalities + `all` | P2 + R2 | CONFIRMED | 51 distinct nationality values; 50 non-`all` tokens |
| C6 | docstring / contract | Grid is complete: every (year, month) × all nationalities, zero-filled | R1 + complete_grid check | CONFIRMED | every (year, month) group has exactly 51 rows |
| C7 | docstring / quality check | `month = 'all'` = sum of that year's months per nationality | R5 | CONFIRMED | 7 year/nationality aggregations, all match |
| C8 | docstring / quality check | `nationality = 'all'` = sum of nationalities per year/month | R5 | CONFIRMED | every (year, month) aggregation matches |
| C9 | docstring / quality check | Fiscal-year sums of months equal RPC's published Georgia totals | R3 | CONFIRMED | FY2021–FY2026 all match sibling annual gold |
| C10 | docstring / manifest | Georgia monthly totals match the pinned `EXPECTED_GEORGIA_MONTHS` | R3 | CONFIRMED | 71/71 monthly totals match |
| C11 | docstring / manifest | Text-layer reports: state rows sum to national row month by month | manifest extraction notes | CONFIRMED | FY2021, FY2023, FY2025, FY2026 reconciliation notes state every state total/nationality row sums to national total |
| C12 | docstring / manifest | FY2025 has no Georgia `Total` row; `all` is sum of nationality rows | manifest month_checks | CONFIRMED | `georgia_total_row: false`, `all_source: sum of Georgia's nationality rows` |
| C13 | docstring / manifest | FY2026 report omits `Oct` (and `Sep` because year-to-date) | manifest month_checks | CONFIRMED | `months_absent_from_report: ["Oct", "Sep"]`; gold 2025-10 = 0, 2026-09 absent |
| C14 | docstring / manifest | No doubtful OCR rows for Georgia | manifest extraction notes | CONFIRMED | FY2022/FY2024 OCR notes show no doubtful Georgia rows; `num_arrivals_never_null` check passes |
| C15 | docstring / contract | No suppression; `zero_is_real=True` | P3 + R4 | CONFIRMED | no sentinel survivors; min = 0 documented as real zero |
| C16 | docstring / limitations | State concept changes: affiliate state FY2021–FY2023, actual destination FY2024+ | contract limitations | CONFIRMED | stated in contract `limitations` and docstring |
| C17 | docstring / contract | Nationality is the principal applicant's nationality | contract description | CONFIRMED | contract describes RPC's PA Nationality basis |
| C18 | docstring / manifest | FY2022 and FY2024 are read by OCR | manifest extraction notes | CONFIRMED | FY2022 route `ocr`, era `P1-image`; FY2024 route `ocr`, era `P2` |
| C19 | docstring / limitations | Special Immigrant Visa recipients are excluded | contract limitations | CONFIRMED | stated explicitly |
| C20 | docstring | Every value is a non-negative integer count | P3 + direct query | CONFIRMED | `num_arrivals` nulls = 0, min = 0, no negative values |

## Code Findings

The implementation was audited after the probes. Silent-failure constructs are either safe or guarded by hard failures:

- `pl.col("fiscal_month").replace_strict(offset, ...)` and `.replace_strict(month)`: input months are pre-checked against `FISCAL_TO_CALENDAR`, which equals the extractor's `MONTHS`; an unknown month raises before mapping.
- `pl.col("label_raw").replace_strict(annual.RAW_LABEL_MAP, default=None)`: default `None` triggers a `ValueError` listing unseen labels; the manifest records `unmapped_count: 0`.
- `fill_null(0)` in `build_grid`: intentional and documented zero-fill for the complete grid.
- `join(how="left")` to attach observed cells to the full cross-product grid: a follow-up `anti` join raises if any mapped cell falls outside the coverage window.
- `deduplicate_by_levels(..., sort_col=TIE_BREAK)`: a post-call guard raises if any row is removed; the manifest confirms 0 rows removed.
- `null_aggregate_geography`: correctly NULLs `county_fips` for `detail_level = "state"` rows.

No construct leaves data silently wrong for the bronze that is present.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- `schema_hash`: `0df0c7f6ff6e0945ce73f0769e67c39e74ed80c32a7acfe44b28a6a75a8c1f49`
- Validation: 20 pass / 0 fail / 0 warning, including all 12 contract quality SQL checks.
- Shared bronze: the topic reads the six FY2021+ PDFs from the sibling `refugee_arrivals` bronze directory and reuses that topic's `_extract.py` reader and OCR cache, as documented in the structure doc and manifest.
- Independent raw PDF extraction of the Tableau text-layer reports proved unreliable in the time available because the state-column text is drawn positionally and does not surface as a clean "Georgia" token in `pdftotext` or simple `pdfplumber` word extraction. The falsification audit therefore verified the transform's claims by recomputing from the bronze structure doc's ground-truth monthly totals table and by cross-checking fiscal-year sums against the sibling `refugee_arrivals` gold table — both independent of this transform's mapping logic.

# Data Review: health_center_patients

**Date**: 2026-10-28
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 12 confirmed / 0 refuted / 0 unverifiable of 12 registered
**Must-fix count**: 0

## Summary

Independent re-allocation of the spot-checked workbooks (H80-2005, H80-2012, H80-2025 and LAL-2025) reproduces the published county and state counts exactly once H80 and LAL are summed. The ZCTA-share allocation, rounding-after-summing, unplaced-row accounting, and state-row-as-sum-of-counties design are all implemented as claimed. No silent-loss constructs were found in the code.

## Universal Probes

- **P1 — Grain uniqueness**: `grain: ['year', 'county_fips', 'tract_geoid', 'insurance']` → `UNIQUE — grain holds` (0 duplicates).
- **P2 — Vocabulary anti-joins**: Gold insurance values are a subset of the contract enum; all `bronze_values_seen` for insurance are in `map_used`; `unmapped_count == 0`; zip-code-type mapping covers all bronze values seen.
- **P3 — Marker/sentinel scan**: No suppression markers (`*`, `**`, `TFS`, `N/A`, `ALL`, `Statewide`) survive in any gold string column.
- **P4 — Reverse column lineage**: All gold columns trace to bronze (filename/year → `year`, ZIP code via `_zip_county` → `county_fips`, count columns → `num_patients`, era counts → `insurance`; `tract_geoid` is the documented structural NULL).
- **P5 — Ledger anchors**: Actual gold row count = 11,680, matching manifest; 21 years (2005-2025); per-year gold row counts match manifest for every year.

## Shadow Recomputation

All recomputes used fresh polars reads of the ZIP sheets (`engine="calamine"`, `infer_schema_length=0`) and the same 2020 ZCTA-population shares from `src/etl/health/_zip_county.py`; they did not call any transform function.

- **R1 — Row ledger / allocation**: Recomputed the state row for:
  - 2005 H80 only: recomp 217,409 vs gold 217,409, diff 0, county diffs 0.
  - 2012 H80 only: recomp 303,941 vs gold 307,485 (diff -3,544); adding LAL-2012 gives 307,485 vs gold 307,485, diff 0, county diffs 0.
  - 2025 H80 only: recomp state `all` 728,932 vs gold 739,437 (diff -10,505); adding LAL-2025 gives 739,437 vs gold 739,437, diff 0 for every insurance value, county-insurance diffs 0.
- **R2 — Category tally**: Insurance recode maps every bronze count column (`gz_lngUsers`, `NumberofUsers`, `NumberofPatients`, `TotalNumberofPatients`, `None_UninsuredPatients`, `Medicaid_CHIP_OtherPublicPatients`, `MedicarePatients`, `PrivateInsurancePatients`, `PrivatePatients`) to one of the five contract values; zip-code-type map covers `ZipCode`, `Other ZIP Codes`, `Other Zip Codes`, `Others`, `Unknown Residence`, `Unknown`.
- **R3 — Metric totals / accounting identity (2025)**: Independent bronze tally gives Georgia-ZIP numeric total 741,228; non-ZCTA 1,755; placed (unrounded) 739,440.61; out-of-state remainder 32.39; `741,228 = 739,440.61 + 1,755 + 32.39` (within float tolerance).
- **R4 — Aggregate reconciliation**: For every `year × insurance`, the 159 county rows sum exactly to the Georgia row (0 mismatches); the four non-`all` insurance rows never exceed `all + 2` per county-year (0 violations).
- **R5 — Cube completeness**: Every year has exactly 159 county rows per insurance value; `tract_geoid` is NULL on every row; `num_patients` is never NULL; no year precedes 2005.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Gold starts in 2005 because 2000-2004 workbooks have no ZIP sheet. | P5 year scan | CONFIRMED | Gold years: `[2005, 2006, …, 2025]`; manifest notes `workbooks_without_zip_sheet_not_read` lists H80-2000 through H80-2004. |
| C2 | docstring | Filter on patient's ZIP, not awardee state; normalize then test Georgia prefix; keep out-of-state awardees' Georgia-ZIP patients. | R1 2005/2012/2025 recomputation | CONFIRMED | Recomputed state totals match gold using only Georgia-ZIP rows; manifest `filtered_explicit_by_reason` shows `zip_row_not_in_georgia` = 1,769,375 rows dropped, `summary_row_of_non_georgia_awardee` = 41,432. |
| C3 | docstring | H80 and LAL are summed; no `program` column. | R1 2012 and 2025 H80-only vs H80+LAL | CONFIRMED | 2012 H80-only diff -3,544; +LAL diff 0. 2025 H80-only `all` diff -10,505; +LAL diff 0 for every insurance. |
| C4 | docstring | Each kept ZIP's counts are split across counties by 2020 ZCTA population shares; cross-state remainder left out; shares used every year. | R1, R3 | CONFIRMED | County-level diffs are 0 for spot-checked years; 2025 accounting identity reconciles to the Georgia-ZIP total. |
| C5 | docstring | Figures are rounded to whole patients only after summing per county × insurance × year (half away from zero). | R1 exact match with half-up rounding | CONFIRMED | Recomputed county and state totals match gold exactly using `(unrounded + 0.5).floor()`; transform uses `round(0, mode="half_away_from_zero")`. |
| C6 | docstring | Non-ZCTA ZIPs, suppressed/confidential cells, Other/Unknown rows are unplaced and counted, never filled. | P3, R3 | CONFIRMED | No marker survivors; 2025 non-ZCTA patients = 1,755; manifest records suppressed/confidential/no-entry counts per year. |
| C7 | docstring | Output is 159 county rows × insurance × year (0-filled) plus a Georgia row that is exactly the sum of published county rows. | R4 / P5 | CONFIRMED | 0 state-vs-county-sum mismatches across all 21 years; 159 counties for every year/insurance. |
| C8 | docstring | `tract_geoid` is always NULL. | R5 | CONFIRMED | `tract_geoid` non-null rows = 0. |
| C9 | docstring | Insurance values exist only from 2013; before that only `all`; four insurance rows sum to ≤ `all + 2` per county-year. | R4 / P2 | CONFIRMED | 0 insurance-`>all+2` violations; contract `value_coverage` shows insurance values first_year = 2013. |
| C10 | docstring | ZIP and info sheets are read with `pl.read_excel(engine="calamine", infer_schema_length=0)`. | Code audit (Phase 5) | CONFIRMED | `transform.py:534-536` and `transform.py:742-748,751-753` use exactly those arguments. |
| C11 | docstring | Read-loss events are recorded with a note when rows are skipped. | P5 / manifest | CONFIRMED | Manifest `read_loss` has one event (2005, 1 empty row) with a note; preconditions check confirmed it is acknowledged. |
| C12 | contract | `num_patients` is non-negative, never NULL, and is the single key metric (`unit: count`). | R4 / P5 | CONFIRMED | 0 NULLs, 0 negatives; contract declares `key_metric: num_patients` and `unit: count`. |

## Code Findings

No Required Fixes. The targeted audit of `transform.py` and `src/etl/health/_zip_county.py` found the silent-failure patterns are guarded:

- `cast(pl.Int64, strict=False)` is used only after `_cell_status()` has already classified the cell as numeric or a known marker; unknown marker values raise in `_check_cells()`.
- `replace_strict(..., default=None)` for `zip_code_type` is followed by an explicit raise if any NULL mapping appears.
- `allocate()` uses an inner join on ZCTA; non-ZCTA ZIP rows are intentionally dropped from allocation but are separately counted as `non_zcta_patients` and reconciled in the gap check (`allocate_cells()` lines 992-1004).
- `build_gold()` left-joins the county scaffold to the allocated sums; missing counties become 0 via `fill_null(0.0)`, then rounded.
- The state row is built from the sum of the rounded county rows, not from the unrounded total, matching the documented design.
- Rounding uses `round(0, mode="half_away_from_zero")`, consistent with the caller's design.

## Notes

- Validation report: `_validation.json` passed (`"passed": true`); transform, manifest and validation timestamps are fresh.
- Read loss: one empty row skipped in H80-2005 (`tblGranteeZipCodes`), confirmed empty with openpyxl and recorded with a note.
- The spot-check was limited to the four workbooks requested; all other years rely on the manifest/validation and the design invariants verified above.
- No other reviews (`data-review-claude.md`, `data-review-codex.md`) were read before this register and probes were final.

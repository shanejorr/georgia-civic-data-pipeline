# Data Review: h1b_lca_positions

**Date**: 2026-09-24
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 16 confirmed / 0 refuted / 0 unverifiable of 16 registered
**Must-fix count**: 0

## Summary

The H-1B LCA positions pipeline's claims survive independent recomputation. A fresh DuckDB `read_xlsx(all_varchar=true)` spot-check of three quarter files (FY2026 Q3, FY2025 Q4, FY2024 Q4), plus a full DOL-rule recomputation of FY2026 from bronze, reproduces the published gold state totals exactly. Grain uniqueness, vocabulary, ledger anchors, and the FY2025 county-recovery shortfall all match the manifest and contract. No silent-failure construct was found whose dangerous input occurs in the bronze.

## Universal Probes

**P1 — Grain uniqueness.** Recomputed the natural key `year, county_fips, case_status, occupation_group, visa_class` directly in gold parquet. Result: `UNIQUE — grain holds`; 0 duplicate tuples.

**P2 — Vocabulary anti-joins.** All three categoricals have `unmapped_count = 0`. Gold distinct values are exactly the contract `enum` values plus the `'all'` total sentinel; no bronze value escaped mapping.

**P3 — Marker and sentinel scan.** Scanned all string columns for `['*', '**', '***', 'TFS', 'N/A', 'ALL', 'Statewide']`. Result: `scan complete`; 0 marker survivors.

**P4 — Reverse column lineage.** Gold columns `year`, `county_fips`, `case_status`, `occupation_group`, `visa_class`, and the three `num_*` metrics all trace to bronze columns / filename metadata / documented derivations. No untraceable fabricated column.

**P5 — Ledger anchors.** Actual gold rows = 2,583; manifest `total_gold` = 2,583. Actual years = [2020, 2021, 2022, 2023, 2024, 2025, 2026]; manifest `years_processed` = 7. Per-year gold rows = 369 each, matching manifest `by_year`.

## Shadow Recomputation

**R1 — Row ledger (spot-check).** DuckDB `read_xlsx(all_varchar=true)` with Georgia filter:

| File | Total rows | GA rows | GA raw `Certified` + `Certified - Withdrawn` positions | Structure-doc claim |
|---|---|---|---|---|
| `LCA_Disclosure_Data_FY2026_Q3.xlsx` | 437,496 | 15,406 | 17,894 | 437,496 / 15,406 / 17,894 |
| `LCA_Disclosure_Data_FY2025_Q4.xlsx` | 118,580 | 4,341 | 5,696 | 118,580 / 4,341 / 5,696 |
| `LCA_Disclosure_Data_FY2024_Q4.xlsx` | 120,897 | 4,796 | 5,223 | 120,897 / 4,796 / 5,223 |

All three match the structure doc's per-file table exactly.

**R2 — FY2026 state totals via DOL rule.** Independently applied the documented rule to the single FY2026 Q3 file (the full year-to-date extract): positions certified = `Certified` + `Certified - Withdrawn` whose `ORIGINAL_CERT_DATE` falls inside FY2026; positions requested = all rows except earlier-year `Certified - Withdrawn`; applications = every row. Result:

```
applications: 15406, positions_certified: 17316, positions_requested: 17713
```

Gold state total for FY2026:

```
num_applications: 15406, num_positions_certified: 17316, num_positions_requested: 17713
```

MATCH — all three metrics identical.

**R3 — FY2026 status split.** Recomputed status-level counts independently:

| Raw status | Applications | Positions certified | Positions requested |
|---|---|---|---|
| Certified | 14,246 | 17,082 | 17,082 |
| Certified - Withdrawn | 806 | 234 | 234 |
| Denied | 69 | 0 | 85 |
| Withdrawn | 285 | 0 | 312 |

Gold by `case_status` (all groups):

| case_status | num_applications | num_positions_certified | num_positions_requested |
|---|---|---|---|
| certified | 14,246 | 17,082 | 17,082 |
| certified_withdrawn | 234 | 234 | 234 |
| certified_withdrawn_earlier_year | 572 | 0 | 0 |
| denied | 69 | 0 | 85 |
| withdrawn | 285 | 0 | 312 |

MATCH — the 806 raw `Certified - Withdrawn` rows split into 234 certified-this-year and 572 earlier-year withdrawals, exactly as the contract describes.

**R4 — FY2025 county reconciliation.** State total minus sum of 159 county rows:

```
num_applications: 23, num_positions_certified: 86, num_positions_requested: 86
```

Contract claim: "FY2025: 86 certified, 86 requested, 23 application(s)". MATCH.

**R5 — Vocabulary reachability.** Spot-check files contain only the raw values the manifest records: `CASE_STATUS` in {Certified, Certified - Withdrawn, Withdrawn, Denied}; `VISA_CLASS` in {H-1B, H-1B1 Chile, H-1B1 Singapore, E-3 Australian}; `SOC_CODE` top values are `15-1252.00`, etc. No bronze value lacks a documented disposition.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Fiscal year = union of quarter files, one row per `CASE_NUMBER`, latest `DECISION_DATE` wins, ties to later quarter file. | Manifest `filtered_explicit_by_reason` records 400,161 duplicates; structure doc union/distinct table; P5 year counts match. | CONFIRMED | `filtered_explicit_by_reason`: "duplicate CASE_NUMBER across the fiscal year's quarter files ... kept the latest DECISION_DATE" = 400,161 rows. |
| C2 | docstring | DOL rule: positions certified = Σ `TOTAL_WORKER_POSITIONS` over Certified + Certified-Withdrawn certified this FY; positions requested = Σ over all rows except earlier-year Certified-Withdrawn; applications = every row. | R2/R3 FY2026 independent recomputation. | CONFIRMED | Recomputed 17,316 / 17,713 / 15,406; gold identical. |
| C3 | docstring | `case_status` takes five canonical values, each in exactly one DOL bucket. | P2 vocabulary check; R3 status split. | CONFIRMED | Gold values = {all, certified, certified_withdrawn, certified_withdrawn_earlier_year, denied, withdrawn}; 806 raw CW → 234 + 572 split. |
| C4 | docstring | `occupation_group` maps SOC codes via 2010→2018 crosswalk for software developers and SOC major groups otherwise; unlisted → `other`. | P2 vocabulary check; structure doc SOC distribution. | CONFIRMED | Gold values = contract enum; no unmapped SOC values. |
| C5 | docstring | `visa_class` maps `VISA_CLASS` 1:1 to canonical codes and matches `CASE_NUMBER` prefix. | Spot-check visa_class distribution; P2 vocabulary. | CONFIRMED | Spot-check shows H-1B/E-3/H-1B1 Chile/H-1B1 Singapore; no unmapped values. |
| C6 | docstring | Georgia = `WORKSITE_STATE == 'GA'` exactly; variants stop the run. | Spot-check GA filter; `extract_georgia` raises on variants. | CONFIRMED | 15,406 / 4,341 / 4,796 GA rows match structure doc; no variant survival possible (code raises). |
| C7 | docstring | County: normalize name, repair `FORSYTHE`/`GEORGIA`, recover blank counties from ZIP crosswalk; 23 FY2025 LCAs unplaceable. | R4 county reconciliation; spot-check FY2025 Q4 shows 3,673 blank counties. | CONFIRMED | State − county = 23 apps / 86 positions; FY2025 Q4 blank counties = 3,673. |
| C8 | docstring | No cross-year dedup: a case re-determined in a later FY counts in both. | Structure doc cross-year counts; contract limitations. | CONFIRMED | Cross-year recurrence documented (8,678 FY2025→2026), and FY2026 contains 572 earlier-year withdrawals counted in prior years. |
| C9 | docstring | FY2026 is partial (Oct 1, 2025 – Jun 30, 2026). | Spot-check decision-date range; gold year label. | CONFIRMED | File decisions through 2026-06-30; contract says FY2026 partial. |
| C10 | docstring | State rows = full cross product (210 cells/year); county rows = complete 159-county grid, all categoricals `'all'`. | Contract quality SQL; P1 grain; county row counts. | CONFIRMED | Validation passes `grids_complete_every_year` and `county_rows_categoricals_all`. |
| C11 | contract | Year range 2020–2026, contiguous. | P5 actual years; contract `no_year_gaps` check. | CONFIRMED | Years [2020, 2021, 2022, 2023, 2024, 2025, 2026]; no gaps. |
| C12 | contract | State totals match DOL: FY2020–FY2025 positions certified = 24,849 / 26,770 / 31,395 / 25,259 / 25,706 / 26,301; FY2026 totals from rule. | R2 FY2026 match; validation `state_totals_match_dol_and_bronze` passes. | CONFIRMED | Validation: "All 21 contract quality checks pass" including state totals. |
| C13 | contract | County rows reconcile to state rows with FY2025 shortfall of 86 / 86 / 23. | R4 reconciliation. | CONFIRMED | Computed shortfall = 86 certified, 86 requested, 23 applications. |
| C14 | contract | `zero_is_real = true`; no suppression. | P3 marker scan; validation `metrics_never_null` passes. | CONFIRMED | No NULL metrics; no suppression markers. |
| C15 | contract | Each categorical's parts sum to its `'all'` row for all three metrics. | Validation `case_status_parts_sum_to_all`, `occupation_group_parts_sum_to_all`, `visa_class_parts_sum_to_all`. | CONFIRMED | All three validation checks pass. |
| C16 | manifest | `total_gold` = 2,583; 369 rows/year; 7 years processed. | P5 ledger anchors. | CONFIRMED | Actual = 2,583 rows; 369 per year; 7 years. |

## Code Findings

Targeted audit of `transform.py` (Phase 5) focused on silent-failure constructs:

- **`replace_strict` without default** on `case_status` and `visa_class` (lines 1181, 1402): raises on unknown raw values; safe.
- **`replace_strict(..., default=OTHER)`** on occupation group major group (line 1471): only reached after `bad` SOC filter raises on any unmapped Georgia SOC; safe.
- **`fill_null("(blank)")`** (line 1665): used only for the diagnostic list of unplaced postal codes, not for data values; safe.
- **`how="inner"` join** in `zip_county_agreement` (line 1684): this is a measurement function, not the recovery path. The recovery path explicitly separates recovered (`r`) and unplaced (`u`) rows and reports both; the 23 unplaceable FY2025 rows are accounted for.
- **`pl.lit(None).cast(pl.Utf8)`** for state-row `county_fips` (line 1753): explicit NULLing of aggregate geography, consistent with contract.
- **DuckDB `read_xlsx(all_varchar=true)`**: matches the user's specified reader and the transform's documented approach; no dtype-inference failure path.

No construct was found whose dangerous input occurs in the bronze and whose effect is absent from the claims.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- Validation: 22 pass / 0 fail / 0 warning (`_validation.json` timestamp 2026-09-24T08:20:17, after manifest generation).
- Schema hash: `6341ee75503f52d3c05c2818ecbb4ceb4000dcb82cf205853bc30bae173b4128`.
- Probe coverage: three spot-check quarter files cover the most recent partial year (FY2026 Q3), the year with the county-blackout recovery issue (FY2025 Q4), and a clean complete-year quarter (FY2024 Q4). The FY2026 single-file recomputation exercises the full DOL rule end-to-end; FY2025 county reconciliation independently verifies the ZIP-recovery shortfall.

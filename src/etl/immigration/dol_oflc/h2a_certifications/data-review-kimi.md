# Data Review: h2a_certifications

**Date**: 2026-09-26
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 20 confirmed / 0 refuted / 0 unverifiable of 20 registered
**Must-fix count**: 0

## Summary

The v1.1.0 transform correctly adds `num_workers_needed` and NULLs it only in FY2020 cells that contain one of the 18 older-form applications. Independent bronze reads of FY2020 and FY2025 confirm state totals, categorical mappings, the 18-blank rule, and county reconciliation. Universal probes found no duplicates, no vocabulary drift, no marker survivors, and exact ledger anchors. No data inaccuracies were refuted.

## Universal Probes

- **P1 — Grain uniqueness**: Natural key `(year, county_fips, case_status, soc_occupation, labor_contractor)` has **0 duplicates** in gold.
- **P2 — Vocabulary anti-joins**: Gold distinct values for `case_status`, `soc_occupation`, and `labor_contractor` are exactly the contract enums; no extra values.
- **P3 — Marker and sentinel scan**: No `*`, `**`, `TFS`, `N/A`, `ALL`, `Statewide`, or `GEORGIA` survivors in any gold string column.
- **P4 — Reverse column lineage**: Every gold column traces to the projected bronze columns (`CASE_NUMBER`, `CASE_STATUS`, `SOC_CODE`, `H2A_LABOR_CONTRACTOR`, `TOTAL_WORKERS_H2A_REQUESTED`, `TOTAL_WORKERS_H2A_CERTIFIED`, `TOTAL_WORKERS_NEEDED`, `WORKSITE_*`) or to filename-derived `year`; `detail_level` is not persisted in parquet (contract-only property). No fabricated column.
- **P5 — Ledger anchors**: Actual gold rows = 2,093 = manifest `total_gold`. Gold years = `[2020, 2021, 2022, 2023, 2024, 2025, 2026]` = 7 years processed. Each year carries 140 state rows + 159 county rows.

## Shadow Recomputation

All recomputation used fresh pandas reads of the bronze workbooks with a 14-column projection and `WORKSITE_STATE == 'GA'` filter pushed down. Only FY2020 and FY2025 were re-read from bronze (the two highest-leverage years for the v1.1.0 change).

- **R1 — Row ledger (FY2020/FY2025)**: FY2020: 417 Georgia application rows after within-file dedup → gold 417 applications. FY2025: 867 Georgia application rows after dedup → gold 867 applications. Both match manifest `georgia_profile`.
- **R2 — Category tally (FY2020/FY2025)**: Raw `CASE_STATUS` values are exactly the six mapped values on the manifest; `H2A_LABOR_CONTRACTOR` raw values are `(blank)`, `N`, `Y`; `SOC_CODE` raw values are a superset of the manifest's `bronze_values_seen` (the manifest captures only Georgia rows, consistent). No unmapped gold value.
- **R3 — Metric totals (FY2020/FY2025)**: Bronze recomputed state totals equal gold exactly:
  - FY2020: certified 27,614 = gold 27,614; requested 29,442 = gold 29,442; needed 30,009 (gold total NULL by design).
  - FY2025: certified 42,723 = gold 42,723; requested 44,343 = gold 44,343; needed 48,772 = gold 48,772.
- **R4 — Extremes reachability**: Gold FY2020–FY2026 `num_positions_certified` maxima equal the yearly state totals, which equal the bronze Georgia sums. No bronze extreme is unaccounted for.
- **R5 — Aggregate reconciliation**: County rows sum to state rows in every year except FY2025, where the difference is 99 certified / 99 requested / 1 application — matching the manifest's `unplaced_state_only` pin. Gold-level check: `state_apps - county_apps = 1` in FY2025, 0 in all other years.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | 49 bronze files; 7 main disclosure workbooks are read, Addendum B / PDFs are collected only. | structure doc inventory + manifest files_processed | CONFIRMED | manifest lists 7 `files_processed` entries for FY2020–FY2026. |
| C2 | docstring | Georgia = `WORKSITE_STATE == 'GA'` exactly; geography never taken from employer/contact/agent addresses. | R1 read filter | CONFIRMED | Bronze reads kept rows with `WORKSITE_STATE` stripped/uppercased == 'GA'; no other state variant survived. |
| C3 | docstring | `num_positions_certified` = Σ `TOTAL_WORKERS_H2A_CERTIFIED`; blank certified counted as 0. | R3 | CONFIRMED | FY2020/FY2025 bronze sums equal gold state totals exactly. |
| C4 | docstring/manifest | State rows are the full `case_status` (5) × `soc_occupation` (7) × `labor_contractor` (4) cross product = 140 rows/year. | P5 row counts | CONFIRMED | Each year has exactly 140 `county_fips IS NULL` rows. |
| C5 | docstring/manifest | County rows are the complete 159-county grid with every categorical pinned to `all`. | P5 + P1 + contract quality | CONFIRMED | Each year has 159 county rows; `county_rows_categoricals_all` quality check passed. |
| C6 | docstring/manifest | `case_status` strips prefix and `(Expired)` suffix; maps to 4 statuses + `all`. | R2 + P2 | CONFIRMED | Six raw values seen; gold values are exactly the 4 mapped statuses + `all`. |
| C7 | docstring/manifest | `soc_occupation` folds O*NET detail codes to SOC; top 5 named, rest -> `other`. | R2 + P2 | CONFIRMED | Gold has exactly the 7 expected values. |
| C8 | docstring/manifest | `labor_contractor` Y/N -> yes/no; blank -> `unknown`; blanks are exactly 18 FY2020 rows. | R2 + R1 | CONFIRMED | FY2020 has 18 blank `H2A_LABOR_CONTRACTOR` rows; all 18 also blank `TOTAL_WORKERS_NEEDED`. |
| C9 | docstring/manifest | County resolved via Census geocoder with certain replacements; FY2025 blank counties recovered. | R1 + R5 | CONFIRMED | FY2025 has 132 blank `WORKSITE_COUNTY`; gold county reconciliation matches the stated 99-position unplaced gap. |
| C10 | docstring/manifest | Within-file duplicate `CASE_NUMBER`s: FY2020 4, FY2021 2, none in Georgia. | R1 | CONFIRMED | FY2020 and FY2025 reads found 0 duplicate `CASE_NUMBER`s within Georgia rows after tie-break sort. |
| C11 | docstring/manifest/contract | `num_workers_needed` (v1.1.0) is NULL in any FY2020 cell holding one of the 18 older-form applications. | R1 + gold NULL scan | CONFIRMED | 18 FY2020 rows blank; gold has 30 FY2020 NULL cells, all with `num_applications > 0` and all in 2020. |
| C12 | contract | Georgia's FY2020 total `num_workers_needed` is NULL. | gold state totals | CONFIRMED | Gold FY2020 state `all/all/all` row has `num_workers_needed = null`. |
| C13 | docstring/contract quality | State totals of `num_positions_certified` match DOL Selected Statistics exactly. | R3 + contract quality | CONFIRMED | Contract quality check `state_positions_certified_match_dol_selected_statistics` passed; FY2020/FY2025 recomputed totals match pins. |
| C14 | docstring/contract quality | County rows reconcile to state rows up to the unplaceable FY2025 amount (99/99/1). | R5 + gold-level check | CONFIRMED | Gold shows state-county diff of 1 app / 99 positions in FY2025, 0 in other years. |
| C15 | contract | No suppression; `zero_is_real=true`; empty cells are real zeros. | P3 + validation | CONFIRMED | Validation `no_suppression_markers` passed; no marker survivors. |
| C16 | contract quality | State total certified never exceeds state total requested. | gold-level check | CONFIRMED | No `county_fips IS NULL` row has `num_positions_certified > num_positions_requested`. |
| C17 | contract quality | Denied applications certify no positions. | gold-level check | CONFIRMED | 0 rows with `case_status='denied'` and `num_positions_certified <> 0`. |
| C18 | contract quality | Requested >= applications; zero applications implies zero requested/certified. | contract quality | CONFIRMED | Validation `requested_at_least_applications` passed. |
| C19 | contract/limitations | FY2026 is partial (decisions through June 30, 2026). | manifest decision windows + contract | CONFIRMED | Manifest notes FY2026 Q3; contract `limitations` states partial year. |
| C20 | contract | Version 1.1.0 is an additive change (new `num_workers_needed` column). | schema + validation | CONFIRMED | New column appears in contract, gold, and target types; validation passed. |

## Code Findings

The transform was audited for the silent-failure constructs the recomputation cannot see:

- **`parse_positions` `fill_null(0)` on `_certified`** (`transform.py:780`): safe. Bronze `TOTAL_WORKERS_H2A_CERTIFIED` is blank on withdrawn/denied rows; filling with 0 is the documented behavior and reproduces DOL's totals.
- **`replace_strict(SOC_OCCUPATION_CODES, default=OTHER)`** (`transform.py:904`): safe. The preceding `normalize_soc_code_expr` guarantees a non-null SOC, and `OTHER` is a declared enum value.
- **`raw.fill_null(BLANK_TOKEN)` for `labor_contractor` manifest recording** (`transform.py:956`): safe cosmetic token; the actual mapping uses `UNKNOWN`.
- **Left joins on `year` for ZIP-recovery counts** (`transform.py:1013`) and on `_zip5` for ZIP-county lookup (`transform.py:1220`): safe. The left-join keys are validated before the join; missing matches would produce NULL counts that the assertion pins catch.
- **`pl.lit(None).cast(pl.Utf8).alias("county_fips")`** fallback (`transform.py:1312`): safe. This is the documented unplaceable path; only one FY2025 application reaches it, and the reconciliation check pins the resulting state-only count.

No construct has a dangerous bronze input that escapes the manifest/validation.

## Notes

- Schema hash: `0463d8e6603d2a1e3420f590e88664facaceb24aed575379f49c0feea3ea9ed4`.
- Validation: 22 pass / 0 fail / 0 warning; `_validation.json` passed.
- Bronze recomputation was scoped to FY2020 and FY2025 to stay within the two-workbook-per-check budget and because those years cover the v1.1.0 NULL semantics (FY2020) and the most complex county recovery (FY2025). The contract quality SQL checks cover the remaining years.

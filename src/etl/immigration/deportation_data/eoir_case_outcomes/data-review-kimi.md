# Data Review: eoir_case_outcomes

**Date**: 2026-09-06
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 18 confirmed / 0 refuted / 0 unverifiable of 18 registered
**Must-fix count**: 0

## Summary

The transform's claims about the Georgia EOIR case-outcome topic survived independent recomputation. Bronze-to-gold row ledgers, category maps, state-level metric totals, and the structural completeness checks all match. The four §4b-masked negative durations, the 100,403 pending cases, and the detention-facility county shares are all present in bronze exactly as described.

## Universal Probes

**P1 — Grain uniqueness.** Recomputed the natural key `year, month, county_fips, demographic, custody, in_absentia, citizenship_country` directly against gold parquet: `DUPLICATES: 0`.

**P2 — Vocabulary anti-joins.** Gold distinct values for `month`, `demographic`, `custody`, `in_absentia`, and `citizenship_country` are all subsets of the contract enums; no extras, no fabrications.

**P3 — Marker and sentinel scan.** Structure doc reports **no suppression markers**. Scan of all Utf8 gold columns found zero survivors of `['*', '**', '***', 'TFS', 'N/A', 'ALL', 'Statewide']`.

**P4 — Reverse column lineage.** Every gold column traces to documented source: `year`/`month` from `nta_date`; `county_fips` from `county_fips_code`; `demographic` from `sex`; `custody`, `in_absentia`, `citizenship_country` from their bronze names; metrics derived from `case_outcome` and `nta_date_to_ij_or_bia_completion_date_last_days`. No untraceable column.

**P5 — Ledger anchors.** Manifest `total_gold` = 358,380; actual gold parquet rows = 358,380. Manifest `years_processed` = 30; distinct gold years = 30 (1997–2026).

## Shadow Recomputation

**R1 — Row ledger.** Bronze lazy scan with `state_fips_code == '13'` projection returned 384,027 rows, matching manifest `total_bronze`. Per-year bronze counts match manifest `by_year` exactly (e.g., 1997: 536; 2023: 61,971; 2026: 16,543). Coverage-window filter dropped 0 Georgia cases.

**R2 — Category tally.** Bronze distinct values:
- `custody`: `['Detained Throughout', 'Never Detained', 'Released']` + 3 NULLs → map covers all, `unmapped_count: 0`.
- `sex`: `['Female', 'Male']` + 152,278 NULLs → map covers all, NULLs route to `all`.
- `in_absentia`: `[False, True]` → map covers all.
- `case_outcome`: 27 non-null labels; the four `Remove*` labels are exactly the removal-order set.
- `nationality`: 155 distinct values in Georgia; all routed through the shared citizenship expression with `unmapped_count: 0`.

**R3 — Metric totals.** Independent state-level recomputation from bronze matches gold exactly for every year (sample):

| year | bronze num_cases | gold num_cases | bronze decided | gold decided | bronze removals | gold removals | bronze avg_days | gold avg_days |
|------|------------------|----------------|----------------|--------------|-----------------|---------------|-----------------|---------------|
| 1997 | 536 | 536 | 536 | 536 | 356 | 356 | 1191.037313 | 1191.037313 |
| 2019 | 23,954 | 23,954 | 20,724 | 20,724 | 14,979 | 14,979 | 1009.6045... | 1009.6045... |
| 2023 | 61,971 | 61,971 | 31,082 | 31,082 | 20,105 | 20,105 | 557.507271 | 557.507271 |
| 2026 | 16,543 | 16,543 | 6,904 | 6,904 | 2,621 | 2,621 | 43.196871 | 43.196871 |

**R4 — Extremes reachability.** Minimum bronze `nta_date_to_ij_or_bia_completion_date_last_days` in Georgia = -70.0; maximum = within coverage window. Exactly 4 Georgia cases carry negative durations (`min -70.0`, `max -1.0`), matching the manifest's `masked_values` claim. No state or county cell has `avg_days_to_decision` NULL while `num_cases_decided > 0` (verified: `state_cells_all_masked = 0`).

**R5 — Aggregate reconciliation.**
- County grid: 636 rows per year = 159 counties × 4 custody values, every year.
- State grid: 377 `(year, month)` slots, each with exactly 900 rows = full cross product of categoricals.
- State `month='all'` rows sum to monthly parts; `in_absentia='all'` sums to yes+no; `citizenship_country='all'` sums to parts; `custody`/`demographic` parts are within totals. Direct SQL-style pivots against gold found zero violations.
- `removal_order_rate` reconciles with `num_removal_orders / num_cases_decided` to within 1e-6 on every non-null row.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | `year` is the calendar year the case was filed (`nta_date`), not decided or fiscal. | Bronze `nta_date` year extraction vs gold `year`. | CONFIRMED | Bronze year counts equal gold `num_cases` state totals; 0 `nta_date` nulls in Georgia. |
| C2 | docstring | State rows are a complete zero-filled cross product of year × month × demographic × custody × in_absentia × citizenship_country. | P1 + state grid check. | CONFIRMED | 377 slots × 900 rows; 0 duplicates; state count columns have 0 NULLs. |
| C3 | docstring | County rows are a complete 159-county × custody grid; month/demographic/in_absentia/citizenship_country pinned to `all`. | County grid check. | CONFIRMED | 636 rows/year; 159 counties; 0 rows with non-`all` pinned columns. |
| C4 | docstring | Georgia subset contains 384,027 rows. | Bronze lazy scan with `state_fips_code == '13'`. | CONFIRMED | `Georgia bronze rows: 384027`. |
| C5 | docstring | `idncase` is unique per Georgia row. | Group-by count on Georgia slice. | CONFIRMED | `Duplicate idncase in Georgia: 0`. |
| C6 | docstring | NULL sets of `case_outcome` and `ij_or_bia_completion_date_last` are identical; 100,403 pending cases. | Compare null sets. | CONFIRMED | NULL outcome = 100,403; NULL date = 100,403; both NULL = 100,403. |
| C7 | docstring | Removal orders = `Remove` + `Remove-INA Withholding Granted` + `Remove-CAT Withholding Granted` + `Remove-CAT Deferral Granted`. | Distinct outcomes + recomputed removal count. | CONFIRMED | Four removal labels observed; recomputed state removal totals equal gold exactly. |
| C8 | docstring | 4 Georgia cases have negative filing-to-decision durations (-70 to -1 days) and are §4b-masked before averaging. | Bronze duration scan. | CONFIRMED | `count: 4`, `min_neg: -70.0`, `max_neg: -1.0`; gold averages match recomputation after masking. |
| C9 | docstring | No state or county cell has all durations masked; `avg_days_to_decision` is NULL exactly when `num_cases_decided` is 0. | Check for decided>0 & n_days=0. | CONFIRMED | `state_cells_all_masked = 0`; zero violations of the co-null quality check. |
| C10 | manifest | `total_bronze=384027`, `total_gold=358380`, `total_filtered=25647`. | P5 + bronze scan. | CONFIRMED | Bronze=384,027; gold=358,380; filtered total sums to 25,647 across years. |
| C11 | manifest | 30 years processed, 1997–2026. | Distinct gold years. | CONFIRMED | Gold years = `[1997, ..., 2026]` (30 distinct). |
| C12 | manifest | All categorical mappings have `unmapped_count=0`. | R2 category tally. | CONFIRMED | No bronze value outside any map; manifest reports 0 unmapped for every mapping. |
| C13 | manifest | `by_year` bronze/gold/filtered/expansion_factor counts are accurate. | R1 row ledger. | CONFIRMED | Bronze per-year counts match manifest exactly; gold per-year counts match (e.g., 2026: 8,736). |
| C14 | contract | `month` vocabulary is 13 canonical codes (`all` + `01`–`12`). | P2 vocabulary scan. | CONFIRMED | No gold `month` value outside the enum. |
| C15 | contract | `demographic`, `custody`, `in_absentia`, `citizenship_country` enums cover all produced values. | P2 vocabulary scan. | CONFIRMED | No gold extras in any enum column. |
| C16 | contract | `removal_order_rate` is the key metric, a proportion on [0,1]. | R5 rate reconciliation. | CONFIRMED | Rate null or in [0,1]; zero rows outside interval; matches components to 1e-6. |
| C17 | contract | `null_semantics.zero_is_real=true` for state rows (zeros are real, not suppression). | State NULL count check. | CONFIRMED | State count columns have 0 NULLs; county suppression withholds zeros (confirmed: 0 county zeros published). |
| C18 | contract/limitations | Stewart 99.3%, Charlton 98.6%, Irwin 98.3% detained shares. | Bronze facility-county custody tally. | CONFIRMED | Stewart 99.335%, Charlton 98.645%, Irwin 98.332%. |

## Code Findings

Phase-5 targeted audit of `transform.py` found no silent-loss bugs:

- **`nta_date.dt.year().fill_null(0)` (line 1074):** Defensive; verified Georgia `nta_date` has 0 nulls, so `fill_null(0)` is never triggered.
- **`replace_strict` for `custody`/`in_absentia` (lines 1148–1149):** No `default=` argument, so any new EOIR label would raise before aggregation. All observed bronze values are in the maps.
- **`replace_strict(..., default=None)` for `sex` (line 1147):** Correctly routes the 152,278 NULL sex cases to the `all` marginal only; no silent misclassification.
- **`outcome.is_in(REMOVAL_OUTCOMES).fill_null(False)` (line 1156):** Pending cases (NULL outcome) become non-removals, which is correct because they are not decided.
- **`demographic`/`custody` `fill_null(ALL)` for manifest recording (lines 1179, 1185):** Cosmetic for manifest tally only; the cube aggregation uses the original NULLs so parts sum to at most `all`.
- **`pl.lit(None).cast(pl.Utf8).alias("county_fips")` for state rows (line 1300):** Explicit NULL typing, safe.
- **§4b duration mask (`_null_impossible_durations`):** Masks negative or above-window durations on case rows before aggregation, preserving the case in decided counts. Matches bronze scan.
- **`all_masked` guard (lines 1289–1293):** Asserts no state cell has decided cases but zero valid durations; value is 0.

No required fixes. No unverifiable claims remain.

## Notes

- `schema_hash`: `40d07515cd534e6c5a1f6563c36a7a41e1b39af4e3c3057effb473bc77cd2c4e` (unchanged).
- `_validation.json`: `passed: true`, timestamp 2026-09-06T14:40:35Z ≥ manifest `generated_at` 2026-09-06T14:40:10Z.
- Bronze read used lazy scans with `state_fips_code == "13"` filter and column projection; only the 10 source columns were materialised.
- No other review files were read before this register was finalised.

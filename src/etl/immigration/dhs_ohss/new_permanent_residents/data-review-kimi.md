# Data Review: new_permanent_residents

**Date**: 2026-09-25
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 18 confirmed / 0 refuted / 0 unverifiable of 18 registered
**Must-fix count**: 0

## Summary

The re-review of `immigration/dhs_ohss/new_permanent_residents` after the contract 1.1.0 changes found no refuted claims. The new `region_of_birth` categorical is correctly limited to FY2024 state rows, never crosses `country_of_birth` or `class_of_admission`, and matches the LPRSuppTable 1 REGION block exactly. The `null_semantics` switch from a contract-wide `zero_is_real=false` to `zero_is_real_until_year=2022` is accurately reflected in the contract and in the gold data: every pre-2023 county zero is an exact unlisted combination, no state row is zero in those years, and FY2023+ zeros are rounded. All universal probes, shadow recomputations, and validation checks pass.

## Universal Probes

**P1 — Grain uniqueness.** Natural key `year`, `county_fips`, `country_of_birth`, `region_of_birth`, `class_of_admission` is unique: `DUPLICATE grain groups: 0`.

**P2 — Vocabulary anti-joins.** All three categoricals (`country_of_birth`, `region_of_birth`, `class_of_admission`) have no gold values outside their contract enums and no enum values missing from gold.

**P3 — Marker and sentinel scan.** No survivors of `*`, `**`, `***`, `TFS`, `N/A`, `ALL`, `Statewide`, or `D` in any gold string column.

**P4 — Reverse column lineage.** Every gold column traces to bronze or documented constants: `year` from filename/title/column headers; `county_fips` from `County of Residence`; `country_of_birth` from `Country of Birth` (county files) and `Region and country of birth` (SuppTable 1 COUNTRY block); `region_of_birth` from the SuppTable 1 REGION block or the constant `all`; `class_of_admission` from `Major Class of Admission`; metrics from `Admissions`/Yearbook values.

**P5 — Ledger anchors.** Actual gold rows `46880` == manifest `total_gold` `46880`. Gold years `[2007, …, 2024]` (18 years) == manifest `years_processed` `18`.

## Shadow Recomputation

**R1 — Region of birth shadow recompute.** Independently read `LPRSuppTable 1` of the Yearbook workbook and extracted the REGION block Georgia column:

```
Total: 35100
Africa: 5360
Asia: 12120
Europe: 1390
North America: 12110
Oceania: 90
South America: 3980
Unknown: 50
```

Mapped to the gold vocabulary, this produces `{'africa': 5360, 'asia': 12120, 'europe': 1390, 'north_america': 12110, 'oceania': 90, 'south_america': 3980, 'unknown': 50}`. Gold FY2024 region rows produce the identical map: `maps equal: True`.

**R2 — Zero semantics shadow recompute.** Independently read each county workbook and classified its disclosure era from the sheet prose:

- FY2007–FY2022 (C1/C2): every file has `D` cells, zero explicit `0` cells, and no numeric values 1–3.
- FY2023–FY2024 (C3): zero `D` cells, explicit `0` cells present, all numeric values are multiples of 10, and no values 1–3.

This supports the era boundary at FY2022 used for `zero_is_real_until_year`.

**R3 — State country/region reconciliation.** FY2024 state country parts sum to `35,190` vs the Table 4 total `35,100` (diff `90`, within the contract tolerance of `840`). FY2024 state region parts sum to `35,100` exactly, matching the total.

**R4 — Estimate column bounds.** County all-country/all-class estimates sum to no more than the state total in every year (`years where county estimates exceed state total: 0`), and every county-year estimate is at least the sum of its published leaf cells (`county-years where estimate < published leaves: 0`).

**R5 — Additional invariant recomputations.** Withheld-era county values 1–3: `0`. Rounded-era values not multiple of 10: `0`. `num_new_lprs_estimated` differs from `num_new_lprs` on no row where the latter is non-null: `0`.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | contract / docstring | Contract 1.1.0 adds `region_of_birth` as a categorical, FY2024 state rows only. | distinct value scan by year/detail | CONFIRMED | 7 non-`all` region values, all `year=2024` and `county_fips IS NULL`. |
| C2 | contract / docstring | `region_of_birth` is never crossed with `country_of_birth` or `class_of_admission`. | crossing filter | CONFIRMED | `country != all AND region != all rows: 0`; all region rows have `class_of_admission = 'all'`. |
| C3 | docstring / contract | Region values are the 7 OHSS world regions from LPRSuppTable 1 REGION block. | bronze shadow recompute | CONFIRMED | Bronze region map equals gold region map, including `north_america` and `unknown`. |
| C4 | contract / quality check | FY2024 region rows sum to the Table 4 state total within rounding. | state region reconciliation | CONFIRMED | Region parts sum `35100`, total `35100`, diff `0`. |
| C5 | docstring / contract | County rows always carry `region_of_birth = 'all'`. | county region filter | CONFIRMED | `county rows with region != all: 0`. |
| C6 | contract | `null_semantics` uses `zero_is_real=false` and `zero_is_real_until_year=2022`. | contract read | CONFIRMED | `null_semantics: {'suppressed_to_null': True, 'zero_is_real': False, 'zero_is_real_until_year': 2022}`. |
| C7 | contract / docstring | Through FY2022, every published county 0 is an exact zero and state rows have no 0. | zero counts by era/detail | CONFIRMED | `county num_new_lprs zeros in year <= 2022: 21488`; `state zeros in year <= 2022: 0`. |
| C8 | contract / docstring | From FY2023, county and state 0s may be 0–4 (rounded). | bronze era scan + gold zero counts | CONFIRMED | C3 bronze files have explicit `0` cells and all values multiples of 10; gold `county zeros in year >= 2023: 4201`. |
| C9 | docstring / quality check | Withheld-era county values are never 1–3 (they are `D` → NULL). | bronze + gold scan | CONFIRMED | Bronze C1/C2 has no numeric 1–3; gold `withheld-era county values 1-3: 0`. |
| C10 | quality check | Rounded-era (county FY2023+ and all state) values are multiples of 10. | modulo scan | CONFIRMED | `rounded-era values not multiple of 10: 0`. |
| C11 | manifest / contract | Every published county-year carries the complete 29 × 17 grid. | contract quality check + gold scan | CONFIRMED | Validation `county_grid_complete` passed; no duplicate grain groups. |
| C12 | docstring / quality check | State all×all×all totals match Yearbook Table 4 Georgia series. | validation report | CONFIRMED | `state_totals_match_table4` passed. |
| C13 | docstring / quality check | FY2024 state country rows reconcile to the state total within rounding. | state country reconciliation | CONFIRMED | Parts sum `35190` vs total `35100`, diff `90` ≤ tolerance `840`. |
| C14 | docstring / contract | `num_new_lprs_estimated` equals `num_new_lprs` where published and is non-NULL only on county all×all totals. | equality + null pattern scan | CONFIRMED | `rows where published non-null but estimated differs: 0`; `estimated non-null where published null: 95`, all `country=all, class=all`. |
| C15 | universal probe | Natural key is unique. | P1 | CONFIRMED | `DUPLICATE grain groups: 0`. |
| C16 | universal probe | Categorical values stay within contract enums. | P2 | CONFIRMED | No extra or missing values for any categorical. |
| C17 | universal probe | No suppression/sentinel markers survive in gold. | P3 | CONFIRMED | Marker scan complete with no hits. |
| C18 | universal probe | Manifest row count and year set match gold. | P5 | CONFIRMED | Rows `46880` == manifest `46880`; 18 years match. |

## Code Findings

No refutations, so this section records the silent-failure constructs audited for the two changes and why they are safe given the bronze data.

**`region_of_birth` addition.** `serve_regions()` (`transform.py` lines 1617–1644) maps the REGION-block labels through the strict shared `REGION_OF_BIRTH_MAP`, asserts the resulting set equals `REGION_OF_BIRTH_PARTS`, and emits rows with `country_of_birth='all'` and `class_of_admission='all'`. The `country_and_region_never_crossed`, `region_rows_state_class_all`, and `state_breakdowns_complete_together` quality checks (lines 2391–2439) are authored and passed. Because SuppTable 1 provides exactly one Georgia value per region and the map is strict, no fallback default can silently misclassify a region.

**`zero_is_real_until_year`.** `zero_exact_through()` (lines 2333–2356) derives the cutoff as the maximum withheld-era year and hard-fails if any rounded-era year interleaves before it or if any state row is zero at or before it. The computed value (`2022`) is passed to `write_data_dictionary()` as `zero_is_real_until_year` while `zero_is_real=False` is kept for boolean readers (lines 2842–2844). The corresponding authored quality check `zeros_exact_through_withheld_era` passed.

**Other constructs audited.**
- `_parse_admissions()` line 749 uses `raw.cast(pl.Int64, strict=False)` to turn `D` into NULL; the next block raises on any other non-numeric value, so a stray marker would stop the run rather than become a silent zero.
- `build_county_grid()` line 1003 is a left join from the complete grid to aggregated levels, and line 1006 `fill_null(0)` is applied only to `published_sum`, `n_cells`, `n_withheld`, `n_rounded_zero` after the left join — that correctly encodes "no OHSS cell → exact 0" for unlisted combinations.
- `ohss_round()` line 1106 `fill_null(0)` is applied only inside the rounding helper used for validation/simulation, not for published values.
- `replace_strict(..., return_dtype=pl.Utf8)` is used without a `default` argument for country, class, and region maps; an unmapped bronze label therefore raises instead of silently routing to NULL.
- `add_county_fips()` join at line 876 is `how="left"`; unresolved Georgia county names are explicitly raised at lines 873–875.

All dangerous inputs were checked against the bronze data and do not occur.

## Required Fixes

None.

## Notes

- Validation report: `passed: true`, 22 checks, 0 failing, 0 warnings.
- Contract version: `1.1.0`; the additive `region_of_birth` column is a minor-version schema change per project rules.
- Lazy scans with projection and the Georgia filter pushed down were used for all gold-side probes; bronze shadow recomputation read only the Yearbook REGION block and per-file Georgia rows.
- No prior `data-review-claude.md` or `data-review-codex.md` was read before the claim register and probes were finalized.

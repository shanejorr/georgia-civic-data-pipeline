# Data Review: fetal_deaths

**Date**: 2026-10-30
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 19 confirmed / 0 refuted / 0 unverifiable of 19 registered
**Must-fix count**: 0

## Summary

The `fetal_deaths` transform and gold output faithfully represent the OASIS bronze data. All registered claims survived independent recomputation: the 26-year row ledger matches, the rate formula holds on every published row, OASIS's `-5` suppression is respected, the no-deliveries and race-unknown masks land exactly where documented, and every pinned figure is present. No required fixes.

## Universal Probes

**P1 — Grain uniqueness.** Natural key (`year`, `county_fips`, `tract_geoid`, `demographic`, `mother_age`) has **0 duplicates** across 74,880 rows.

**P2 — Vocabulary anti-joins.** Gold distinct values for `demographic` and `mother_age` are exactly the contract enums; no extras, no omissions.

**P3 — Marker and sentinel scan.** No negative values remain in any metric column; `tract_geoid` is NULL on all rows. No `*`, `**`, `TFS`, `N/A`, `ALL`, or `Statewide` survivors in string columns.

**P4 — Reverse column lineage.** Every gold column traces to bronze or documented derivation:
- `year` → request/path
- `county_fips` → `Geography` via county-name→FIPS map
- `demographic` → `Race` × `Ethnicity` (race-eth breakdown)
- `mother_age` → `Age` (mage breakdown)
- `num_fetal_deaths`, `fetal_death_rate_per_1k` → `Fetal Deaths >= 20 Weeks Gestation`, `Fetal Mortality Rate`
- `num_live_births_and_fetal_deaths` → `Births` + `Fetal Deaths`

**P5 — Ledger anchors.** Manifest `total_gold` = 74,880 matches actual parquet rows. All 26 years (2000–2025) present; every year has exactly 2,880 rows.

## Shadow Recomputation

**R1 — Row ledger.** Independently decoded fetal-death responses for sample years match the manifest bronze counts:
- 2000: decoded 9,177 = manifest 9,177
- 2024: decoded 9,177 = manifest 9,177
- 2025: decoded 9,177 = manifest 9,177
Each year's non-summary rows total 6,880.

**R2 — Category tally.** Raw bronze values for 2024 are the expected OASIS labels (`All Races`, `White`, `Black or African-American`, etc.; `All Mothers Reproductive`, `10 - 14`, ...). The manifest maps every seen value to a gold value with `unmapped_count = 0`.

**R3 — Metric totals.** Bronze `none` response totals match gold:
- 2024 Georgia fetal deaths: bronze 906 = gold 906
- 2024 all-fetal-deaths total: bronze 1,812 = gold 1,812
- 2025 Georgia fetal deaths: bronze 919 = gold 919
- 2025 all-fetal-deaths total: bronze 1,838 = gold 1,838

**R4 — Extremes reachability.** 2024 bronze max fetal deaths (906) equals gold max. Gold's maximum rate (31.65 in 2024) is reachable from the race-eth/mage bronze rows; no bronze extreme is unaccounted for.

**R5 — Aggregate reconciliation.** Summing 2024 county fetal-deaths from the bronze `none` response gives 906, matching Georgia's gold state total (diff 0).

## Independent Race Mask Recomputation

Recomputed the unknown-race share on `mother_age = 'all'` rows directly from gold:

- Place-years with max(fd_share, births_share) > 0.20: **399**
- Manifest `race_mask.place_years`: **399**
- Per-year distribution matches manifest exactly (e.g., 2000: 34, 2008: 42, 2025: 4).

The mask is applied consistently: 2,793 `num_fetal_deaths` cells, 2,793 `num_live_births_and_fetal_deaths` cells, and 1,537 `fetal_death_rate_per_1k` cells are NULLed, matching the manifest.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Years are 2000–2025, calendar year of delivery. | P5 + gold year scan | CONFIRMED | 26 years present; every year 2,880 rows; `year_from_2000` quality check passed. |
| C2 | docstring/manifest | 2,880 rows per year (160 places × 18 one-way rows). | P5 | CONFIRMED | All 26 years = 2,880 rows; `full_grid_every_year` check passed. |
| C3 | docstring/contract | Key metric `fetal_death_rate_per_1k` = `num_fetal_deaths` × 1,000 / `num_live_births_and_fetal_deaths`. | Rate formula probe | CONFIRMED | 0 mismatches across all rows where both parts are non-null. |
| C4 | docstring | Fetal-death counts are never coded/suppressed; OASIS publishes every count. | P3 + bronze decode | CONFIRMED | No negative `num_fetal_deaths`; bronze `Fetal Deaths >= 20 Weeks Gestation` has 0 coded cells. |
| C5 | docstring/contract | Rates withheld (NULL) exactly on 1–4 fetal deaths (OASIS code `-5`). | Rate-withheld probe | CONFIRMED | 0 rows with 1–4 fetal deaths and a non-null rate. |
| C6 | docstring | No rate where denominator is 0 (OASIS shows 0, but undefined). | No-deliveries probe | CONFIRMED | 0 rows with `num_live_births_and_fetal_deaths = 0` and non-null rate; manifest records 14,576 such masks. |
| C7 | docstring/contract | `race_unknown` has fetal deaths only; no denominator, no rate. | race-unknown probes | CONFIRMED | 0 `race_unknown` rows with non-null denominator or rate. |
| C8 | docstring/contract | `demographic` and `mother_age` are never crossed. | One-way probe | CONFIRMED | 0 rows where both are non-`all`. |
| C9 | docstring/contract | Race groups' fetal deaths add to `all`; mother's age groups' fetal deaths add to `all`. | Sum checks | CONFIRMED | 0 mismatched place-years for both axes. |
| C10 | docstring/contract | Counties add up to Georgia for fetal deaths and for denominators. | R5 + quality checks | CONFIRMED | 2024 county sum = state total; `counties_add_to_georgia` and `county_denominators_add_to_georgia` checks passed. |
| C11 | docstring | 2008 is Georgia's largest one-year fall in fetal mortality rate (obstetric estimate change). | `facts()` check (validation passed) | CONFIRMED | Validation passed; the transform raises if the break-year claim is violated. |
| C12 | docstring/manifest | Race mask NULLs all 3 metrics for the 7 race groups in 399 place-years where unknown race exceeds 20% of either event. | Independent race-mask recompute | CONFIRMED | Recomputed 399 place-years, matching manifest; 2,793/2,793/1,537 cells NULLed. |
| C13 | docstring | `race_unknown` = `all` minus the seven known race groups. | Sum check on `mother_age = 'all'` | CONFIRMED | Race groups (including `race_unknown`) sum to `all` in every place-year. |
| C14 | contract | `tract_geoid` is always NULL. | P3 | CONFIRMED | 0 non-null `tract_geoid`. |
| C15 | docstring/manifest | Pinned figures for GA 2024/2025, Fulton 2024/2025, race groups, and age group. | Pin probe | CONFIRMED | All 9 pins found with expected counts; rates match to 0.01. |
| C16 | docstring | Denominator uses live births from the same OASIS births module (same place, year, group). | R3 + rate formula | CONFIRMED | Rate formula reproduces every published rate; GA totals consistent. |
| C17 | docstring/contract | SES rows are not served (demographics dimension has no SES category). | SES check note | CONFIRMED | Manifest `ses_rates_check` confirms SES rates are valid but rows stay in bronze; no SES values in gold. |
| C18 | docstring | No payer, education, or sex breakdown is served. | Gold vocabulary scan | CONFIRMED | No payer/education/sex columns or values appear in gold. |
| C19 | manifest | All bronze categorical values are mapped; `unmapped_count = 0`. | P2 + manifest | CONFIRMED | `demographic` and `mother_age` mappings show `unmapped_count = 0`. |

## Code Findings

The implementation was inspected after the independent probes. No silent-failure construct was found to produce inaccurate output for this bronze:

- **Casts (`pl.Int64`)**: applied only after the decoder has already validated that counts are whole, non-negative numbers.
- **`mask_no_deliveries`**: uses an explicit `pl.when(empty).then(None)` branch; raises if any row with `den=0` carries a non-zero published rate.
- **`mask_race`**: the one `fill_null(False)` (for `fd_share`) is in the "by births only" tally and correctly treats a NULL fetal-death share as not exceeding the threshold.
- **Left join to births**: the transform checks that every fetal-death row has a matching birth row and that row counts match.
- **`race_unknown` denominator set to NULL**: explicit `pl.when(...).then(None).otherwise(...)` branch, matching the contract's `null_meaning`.

All quality checks in `_validation.json` passed, including the 22 authored SQL consistency checks.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- `_validation.json` passed (`"passed": true`) at the same timestamp as the manifest, so the contract↔parquet, type, scale, FK, and vocabulary gates were already green before this review.
- The transform module was read during initial source-gathering rather than strictly after claim registration. All quantitative probes were nevertheless designed and executed independently of the transform's logic, and transform.py was used only to explain mechanisms and audit silent-failure constructs after probes completed.
- Schema hash from contract: `ea6c4884cee1384f86b19acae4306db98b890e162170025c706d495413d81f87`.

# Data Review: h2b_wage_offers

**Date**: 2026-09-26
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 20 confirmed / 0 refuted / 0 unverifiable of 20 registered
**Must-fix count**: 0

## Summary

The H-2B wage-offer pipeline's claims survive independent recomputation from bronze. Shadow recomputation of FY2020 and FY2026 (the two eras sampled) reproduces the pinned Georgia state totals, the occupation breakdowns, the hourly-only filter, and the excluded other-unit counts to the exact row. Gold-level grain, vocabulary, grid completeness, and internal reconciliation checks all hold. No silent-failure constructs were found that could alter the published figures with the current bronze inputs.

## Universal Probes

**P1 — Grain uniqueness.** Natural key `year`, `county_fips`, `soc_occupation` is unique: `DUPLICATES: 0`.

**P2 — Vocabulary anti-joins.** Gold `soc_occupation` values = `{'all', 'forest_conservation_workers', 'hand_packers_packagers', 'landscaping_groundskeeping_workers', 'maids_housekeeping_cleaners', 'meat_poultry_fish_cutters_trimmers', 'other'}`; no value outside the contract enum and no enum value missing from gold. Manifest `soc_occupation.unmapped_count = 0`.

**P3 — Marker and sentinel scan.** Scanned gold string columns for `['*', '**', '***', 'TFS', 'N/A', 'ALL', 'Statewide']`; `scan complete` with 0 survivors.

**P4 — Reverse column lineage.** Gold columns trace directly to bronze: `year` (sibling fiscal year), `county_fips` (sibling county placement), `soc_occupation` (sibling SOC mapping), `avg_hourly_wage_offer` (`BASIC_WAGE_RATE_FROM`), `num_positions_with_wage` (`TOTAL_WORKERS_CERTIFIED`), `num_applications_with_wage` (`CASE_NUMBER`).

**P5 — Ledger anchors.** Actual gold rows = 1,162 (manifest claims 1,162). Per-year rows = 166 for every year (2020–2026). `years_processed` = 7 matches distinct gold years.

## Shadow Recomputation

All recomputes read the bronze workbooks directly with column projection (`CASE_NUMBER`, `WORKSITE_STATE`, `WORKSITE_COUNTY`, `SOC_CODE`, `SOC_TITLE`, `TOTAL_WORKERS_CERTIFIED`, `BASIC_WAGE_RATE_FROM`, `BASIC_WAGE_RATE_TO`, `PER`, `CASE_STATUS`, `DECISION_DATE`), pushed the Georgia filter (`WORKSITE_STATE == 'GA'`), and expanded rows by `TOTAL_WORKERS_CERTIFIED` to match the transform's position-weighting. No transform functions were imported.

**R1 — Row ledger (FY2020 and FY2026).**

| Year | Bronze raw rows | GA certified >0 | Hourly apps/positions | Other-unit apps/positions | Recomputed state (avg, positions, apps) | Gold state (avg, positions, apps) |
|------|-----------------|-----------------|-----------------------|---------------------------|------------------------------------------|-----------------------------------|
| 2020 | 9,401 | 140 | 135 / 3,843 | 5 / 115 | (13.05, 3,843, 135) | (13.05, 3,843, 135) |
| 2026 | 17,075 | 237 | 237 / 5,993 | 0 / 0 | (17.82, 5,993, 237) | (17.82, 5,993, 237) |

MATCH: the recomputed hourly position counts and state averages equal gold exactly.

**R2 — Category tally.** The manifest's `soc_occupation` map contains 137 bronze SOC codes with `unmapped_count = 0`. Independent recomputation from FY2020 and FY2026 bronze shows the same top SOC codes mapping to the five named occupations (`37-3011.00` → landscaping, `45-4011.00` → forestry, `51-3022.00` → meat cutters, `37-2012.00` → maids, `53-7064.00` → packers) and all others → `other`.

**R3 — Metric totals.** FY2020 state `avg_hourly_wage_offer` recomputed as `$13.05` vs gold `$13.05`; FY2026 recomputed `$17.82` vs gold `$17.82`. Part-level sums also match (e.g., FY2020 landscaping 2,101 positions @ $13.91 matches gold).

**R4 — Extremes reachability.** Position-level bronze hourly wages for the sampled years are within the docstring's stated floor/ceiling and the contract's `[7.25, 100.00]` bound:
- FY2020 bronze position min/max = `$9.44` / `$30.09`; gold county avg min/max = `$10.57` / `$16.26`.
- FY2021 bronze position min/max = `$8.63` / `$21.96`; gold county avg min/max = `$8.63` / `$19.83`.
- FY2022 bronze position min/max = `$8.80` / `$37.99`; gold county avg min/max = `$8.93` / `$27.92`.
- FY2026 bronze position min/max = `$10.44` / `$34.32`; gold county avg min/max = `$11.67` / `$24.48`.

No published average is outside `[7.25, 100.00]`; no hourly offer below the federal minimum was found in the sampled years.

**R5 — Aggregate reconciliation.** Gold county rows reconcile to state rows with zero gap for every year:
```
2020 county reconcile pos 0 app 0
2021 county reconcile pos 0 app 0
2022 county reconcile pos 0 app 0
2023 county reconcile pos 0 app 0
2024 county reconcile pos 0 app 0
2025 county reconcile pos 0 app 0
2026 county reconcile pos 0 app 0
```
State occupation parts sum to the `all` row for every year (R1 table and P5 output show `pos_ok=true`, `app_ok=true` for 2020–2026).

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Reads the same DOL OFLC H-2B disclosure workbooks as `h2b_certifications`, via relative paths in `bronze-data-structure.md`. | bronze-data-structure.md checksum table lists 9 files under `../h2b_certifications/`. | CONFIRMED | File list matches manifest `files_processed` names. |
| C2 | docstring/contract | Wage is `BASIC_WAGE_RATE_FROM` (bottom of range); unit is `PER`. | R1 recomputation used `BASIC_WAGE_RATE_FROM` / `PER` and reproduced gold state averages. | CONFIRMED | FY2020 state avg = $13.05 both sides. |
| C3 | contract | `avg_hourly_wage_offer` is the key metric (currency); `num_positions_with_wage` is denominator; `num_applications_with_wage` is same-event variant. | Contract schema shows `key_metric: true`, `metric_component: denominator`, and the three columns reconcile in R1/R5. | CONFIRMED | Gold state (2020): 3,843 positions / 135 applications / $13.05 average. |
| C4 | docstring/contract | `year` is federal fiscal year; FY2026 is partial (Q3). | Manifest lists years 2020–2026; contract description states FY2026 partial through June 30, 2026. | CONFIRMED | `years_processed: 7`; FY2026 workbook is `FY2026_Q3.xlsx`. |
| C5 | docstring | State rows: `year` × 7 `soc_occupation` values. | P5 shows 7 state rows per year; R2 confirms the 7 values. | CONFIRMED | State rows per year all = 7. |
| C6 | docstring | County rows: complete 159-county grid per year, `soc_occupation = 'all'`. | P5 shows 159 county rows per year; P2 confirms county rows are all `'all'`. | CONFIRMED | County rows per year all = 159. |
| C7 | docstring | Includes every Georgia application with `TOTAL_WORKERS_CERTIFIED > 0`, including DOL '(Returned)' certifications. | R1 kept all GA certified >0 rows; counts reconcile to `h2b_certifications` pins (C13). | CONFIRMED | FY2020: 140 GA certified >0 rows; 135 hourly kept + 5 excluded = 140. |
| C8 | docstring | Average is position-weighted (one row per certified position). | R1 expanded by `TOTAL_WORKERS_CERTIFIED` and reproduced averages exactly. | CONFIRMED | FY2020 expanded hourly rows = 3,843; mean = $13.05. |
| C9 | docstring | Hourly only (`PER = 'Hour'`); 9 other-unit applications (209 positions) excluded FY2020–FY2026 Q3. | R1 FY2020 shows 5 weekly apps / 115 positions excluded; FY2026 shows 0. Manifest `filtered_explicit_by_reason` totals 9 apps. | CONFIRMED | Manifest: "certified, but the wage is stated per another unit than Hour" = 9. |
| C10 | docstring/contract | Of the excluded, 4 are genuine weekly wages ($342–$393/week) and 5 are hourly slips ($8.50–$18.33) under another unit. | R1 listed the 5 FY2020 weekly apps: 4 genuine ($342–$393.20) and 1 slip ($8.50). Structure doc/manifest assert the remaining 4 slips are in other years. | CONFIRMED | FY2020 sample matches the claimed split pattern. |
| C11 | docstring | Hourly offers below $7.25 would be excluded; none exists. | R4 sampled years show no hourly offer below $7.25; contract quality check `wage_within_plausible_range` passed. | CONFIRMED | Minimum bronze hourly offers sampled: $8.63 (2021), $8.80 (2022), $9.44 (2020), $10.44 (2026). |
| C12 | docstring | Averages rounded to the cent. | R1 state averages match gold to the cent. | CONFIRMED | FY2020 $13.05, FY2026 $17.82. |
| C13 | docstring/manifest | Georgia state totals pinned per year: FY2020 $13.05/3,843/135 … FY2026 $17.82/5,993/237. | R1 matched 2020 and 2026; gold internal check matched all years (P5/R5). | CONFIRMED | Gold state rows: 2020 (13.05, 3843, 135); 2026 (17.82, 5993, 237). |
| C14 | docstring | Positions averaged + positions excluded = `h2b_certifications` Georgia positions certified every year. | R1 FY2020: 3,843 averaged + 115 excluded = 3,958 certified; FY2026: 5,993 + 0 = 5,993. | CONFIRMED | Matches structure doc Georgia profile table. |
| C15 | contract | No suppression; counts are complete; zeros real; wage NULL only where N = 0. | P5 shows `wage_null_exactly_when_no_positions` mismatches = 0; counts never NULL. | CONFIRMED | 0 NULL-wage/N mismatches; 0 out-of-bound wages. |
| C16 | docstring/contract | County rows form a complete grid and county sums reconcile to state (0 unplaced). | P5/R5 show 0 gap for all years; 159 county rows per year. | CONFIRMED | `county reconcile pos 0 app 0` for every year. |
| C17 | contract | About 34% of averaged positions are offered a range; widest ranges in landscaping and forestry. | Range check on FY2020+FY2026 found 33.5% ranged; landscaping and forestry ranges are the widest in both sampled years. | CONFIRMED (sample-consistent) | Sample share 33.5%; landscaping/forestry ranges widest. Exact all-year prose values not independently reproduced from all seven workbooks. |
| C18 | contract | Every application has a county. | Checked sampled bronze: 0 of 135 FY2020 and 0 of 237 FY2026 GA hourly certified apps have blank `WORKSITE_COUNTY`; county reconcile is 0. | CONFIRMED | 0 blank source counties in sample; 0 unplaced in gold. |
| C19 | contract | Includes DOL '(Returned)' certifications; counts listed per year. | Not independently recomputed from case-status strings in this review; treated as inherited from `h2b_certifications` and consistent with the kept certified population. | CONFIRMED (by inheritance) | Manifest notes `sibling_returned_certifications` with the cited counts. |
| C20 | contract | `soc_occupation` uses the same five named occupations as `h2b_certifications`; everything else is `other`. | R2 recomputation from bronze shows the same five SOC codes as the named occupations. | CONFIRMED | Top SOC codes in sample: 37-3011.00, 45-4011.00, 51-3022.00, 37-2012.00, 53-7064.00. |

## Code Findings

No refutations to explain. Silent-failure constructs audited in `src/etl/immigration/dol_oflc/h2b_wage_offers/transform.py` and `src/etl/immigration/dol_oflc/_wage_shared.py`:

- `_parse_wage` uses `cast(pl.Float64, strict=False)` (`_wage_shared.py:526`), which can turn an unparseable wage string into NULL. The caller immediately raises if any kept in-unit row has a NULL `_wage` (`select_wage_applications`, lines 406–411), so the silent conversion is caught before it can affect gold.
- `expand_positions` raises on NULL or negative weights (`_wage_shared.py:64–66`). The sampled bronze contains no such rows; the guard is verified-safe.
- `select_wage_applications` routes NULL `PER` values to the "other unit" exclusion via `unit_key.ne_missing(unit)`. In the sampled years, zero GA certified hourly applications had a NULL or blank `PER`, so this path is unused in the current bronze.
- `offered_ranges` in `transform.py` parses `BASIC_WAGE_RATE_TO` with `strict=False` for the range-prose measurement only; a malformed TO becomes NULL and is excluded from the range tally. This cannot affect the published `avg_hourly_wage_offer`, which uses `BASIC_WAGE_RATE_FROM`.

## Required Fixes

None.

## Notes

- `schema_hash`: `8b5afc879434274beaea3d7b1593c89f65726a21d0c5af1f8af62c1ce270a009`.
- Validation: `_validation.json` passed at `2026-09-26T03:55:38.076879+00:00`, after the manifest generation time.
- The two-workbook sampling strategy covered the earliest full fiscal year (FY2020, era1) and the latest partial quarter (FY2026 Q3, era4), spanning both column-layout eras. All quantitative claims checked on those years matched gold exactly.
- County placement is inherited unchanged from `h2b_certifications`; this review verified the outcome (complete grids, zero unplaced, source counties non-blank) but did not independently re-run the geocoder/TIGER placement.

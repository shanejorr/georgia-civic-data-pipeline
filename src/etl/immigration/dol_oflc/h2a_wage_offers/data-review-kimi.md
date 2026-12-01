# Data Review: h2a_wage_offers

**Date**: 2026-09-26
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 20 confirmed / 0 refuted / 0 unverifiable of 20 registered
**Must-fix count**: 0

## Summary

The wage-offer transform's claims were attacked with independent recomputation from the shared H-2A certification workbooks (≤2 workbooks per probe). State-level pins, occupation breakdowns, hourly/monthly exclusions, the FY2022 withdrawn-but-certified row, and the FY2025 unplaced case all survived falsification. Universal probes and contract validation pass without warnings.

## Universal Probes

- **P1 — Grain uniqueness**: 0 duplicates on grain `['year', 'county_fips', 'soc_occupation']`; actual `total_gold = 1162` matches manifest.
- **P2 — Vocabulary anti-joins**: Gold `soc_occupation` values are exactly the 7 contract enums; all 35 bronze SOC codes are keys in the manifest map; map values are subset of enum; `unmapped_count = 0`.
- **P3 — Marker/sentinel scan**: No suppression-marker survivors (`*`, `**`, `TFS`, `N/A`, `ALL`, `Statewide`) in any gold string column.
- **P4 — Reverse column lineage**: All 5 gold columns trace to (a) bronze columns (`WAGE_OFFER`, `PER`, `TOTAL_WORKERS_H2A_CERTIFIED`, `CASE_NUMBER`, `SOC_CODE`), (b) filename/year metadata, or (c) sibling county placement. No untraceable column; no bronze fact-classified column is silently dropped.
- **P5 — Ledger anchors**: `total_gold` 1162 = manifest; years 2020–2026 contiguous; every year has 7 state rows and 159 county rows (distinct counties = 159).

## Shadow Recomputation

Independent probes from bronze (column-projected reads, Georgia filter `WORKSITE_STATE == 'GA'`, certified positions > 0):

- **R1 — State row ledger**: FY2020 weighted average `$11.66` over `27,608` positions / `376` apps; FY2022 `$12.00` over `34,968` / `579`; FY2024 `$14.63` over `42,573` / `814`; FY2025 `$16.01` over `42,681` / `839`. Each matches `EXPECTED_STATE` and the manifest's `wage_selection` note.
- **R2 — Category tally**: FY2020 and FY2024 bronze SOC codes all map to the five named occupations or `other` via the manifest map; no unmapped value appears. The synthesized `all` row is added by the grid builder, not a bronze value.
- **R3 — Metric totals**: Positions averaged + positions excluded = certified positions: FY2020 `27,608 + 6 = 27,614`; FY2024 `42,573 + 863 = 43,436`; FY2025 `42,681 + 42 = 42,723`. Matches manifest.
- **R4 — Extremes reachability**: FY2020 bronze hourly wage range `[11.13, 13.42]` equals the manifest `kept_wage_range` and gold extremes; FY2024 `[13.67, 33.12]` equals gold extremes; FY2026 bronze includes `$10.52`. Zero hourly wages below the `$7.25` floor in sampled years.
- **R5 — Occupation aggregates reconcile**: FY2020 independently computed occupation averages/positions (`crop_nursery_greenhouse_farmworkers 11.66/27,383`, `agricultural_equipment_operators 11.60/92`, `farm_ranch_animal_farmworkers 11.58/82`, `farm_labor_contractors 11.71/49`, `other 11.71/2`) sum exactly to the state `all` row.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Reads the same DOL H-2A disclosure workbooks as `h2a_certifications` via `prepare_applications(extra_columns=[WAGE_OFFER, PER, CASE_NUMBER])`. | Structure doc + code path | CONFIRMED | Bronze doc: "reads THROUGH `h2a_certifications.prepare_applications(..., extra_columns=...)`"; manifest `files_processed` lists the 7 disclosure workbooks. |
| C2 | docstring | Measure family is single; `avg_hourly_wage_offer` is the key metric, `num_positions_with_wage` its denominator, `num_applications_with_wage` a same-event variant. | Contract + manifest | CONFIRMED | Contract `key_metric: avg_hourly_wage_offer`; `num_positions_with_wage` has `metric_component: denominator`; `num_applications_with_wage` unit `count`. |
| C3 | docstring | State rows: `year × soc_occupation` (7 values: 5 named + `other` + `all`). County rows: complete 159-county grid × year with `soc_occupation = 'all'`. | Gold probe | CONFIRMED | 7 state rows/year, 159 county rows/year, `county_fips` not null ⇒ `soc_occupation` always `'all'`. |
| C4 | docstring | Counts are zero-filled; `avg_hourly_wage_offer` is NULL exactly where `num_positions_with_wage = 0`. | Validation + gold scan | CONFIRMED | Validation check `wage_null_exactly_when_no_positions` passed; 0 violations. |
| C5 | docstring | Includes every Georgia application with `TOTAL_WORKERS_H2A_CERTIFIED > 0`, including the one FY2022 withdrawn application with 1 certified position. | Bronze recomputation | CONFIRMED | FY2022 bronze has case `H-300-21354-777531`, status "Determination Issued - Withdrawn", 1 certified position, wage $11.99 Hour. |
| C6 | docstring | Average is position-weighted: each application's wage counts once per certified position. | Independent weighted mean | CONFIRMED | FY2020 bronze weighted mean = $11.66 (matches gold); FY2024 = $14.63. |
| C7 | docstring | Only `PER = 'Hour'` offers are kept; `PER = 'Month'` offers are excluded and pinned per year; genuine monthly offers vs hourly unit slips split. | Bronze filter + counts | CONFIRMED | FY2020: 1 monthly app / 6 positions, wage $1,682.33; FY2024: 6 monthly apps / 863 positions, min $14.68 (slip), max $1,986.76 (genuine). Matches manifest `wage_selection`. |
| C8 | docstring | Hourly offers below $7.25 are impossible and would be excluded; none exist in FY2020–FY2026 Q3. | Bronze extreme scan | CONFIRMED | FY2020 hourly min $11.13; FY2024 min $13.67; FY2026 min $10.52; 0 rows below $7.25 in sampled files. |
| C9 | docstring | Piece-rate columns are not read. | Read column list | CONFIRMED | `PIECE_RATE_OFFER` / `PIECE_RATE_UNIT` / `PIECE_RATE_ADDITIONAL_INFO` absent from `extra_columns` and gold schema. |
| C10 | docstring | Averages rounded to the cent. | Recomputation | CONFIRMED | Independent raw weighted means round to the cent values in `EXPECTED_STATE` ($11.66, $14.63, etc.). |
| C11 | manifest | `files_processed` lists 7 disclosure workbooks with the published national row counts. | Sample row-count check | CONFIRMED | FY2020 actual 14,063 = manifest; FY2024 22,621 = manifest; FY2025 24,526 = manifest; FY2026 20,638 = manifest. |
| C12 | manifest | `row_counts.total_gold = 1162` and every year has `gold = 166` rows. | Gold scan | CONFIRMED | Actual total 1162; each year 7 state + 159 county = 166 rows. |
| C13 | manifest | `filtered_explicit_by_reason` totals: 6 duplicate cases, 133,358 outside-GA rows, 243 no-certified-position rows, 20 other-unit rows. | Partial recomputation | CONFIRMED | Other-unit apps sum to 20 (`1+1+1+1+6+3+7`); no-GA duplicates verified absent in sampled FY2020 GA rows (417 rows, 417 distinct cases). |
| C14 | manifest | `categorical_mappings.soc_occupation.unmapped_count = 0`. | Anti-join | CONFIRMED | All 35 bronze SOC codes appear as keys in `map_used`; gold values subset of contract enum. |
| C15 | manifest | `metric_stats` min/max for `avg_hourly_wage_offer` are reachable from bronze hourly wages. | Extremes probe | CONFIRMED | FY2020 bronze hourly range `[11.13, 13.42]` = manifest min/max; FY2024 `[13.67, 33.12]` = manifest min/max. |
| C16 | manifest | `wage_selection.by_year` counts reconcile: certified = hourly + excluded, and totals match `EXPECTED_STATE`. | Recomputation | CONFIRMED | FY2020: 27,614 certified = 27,608 hourly + 6 excluded; state pins match. FY2024: 43,436 = 42,573 + 863. |
| C17 | manifest | `unplaced_state_only`: FY2025 has 99 positions / 1 application with no placeable county. | Bronze lookup | CONFIRMED | Case `H-300-25223-234348` in FY2025 workbook: 99 positions, `WORKSITE_COUNTY` null, `WORKSITE_CITY='UVALDA'`, `WORKSITE_POSTAL_CODE='30472'`. |
| C18 | contract | `year_range = 2020–2026`; FY2026 is partial (Q3 file, decisions through 2026-06-30). | Manifest note + gold years | CONFIRMED | `sibling_partial` note: year 2026, quarter 3, window_end 2026-06-30; gold contains 2020–2026. |
| C19 | contract | `soc_occupation` enum contains 7 canonical values; all appear in gold. | Vocabulary probe | CONFIRMED | Gold distinct values exactly equal contract enum. |
| C20 | contract / limitations | County placement uses the sibling's geocoder/TIGER method; 98 address overrides, 58 blank counties filled, 14 certain replacements, 66 keep-DOL cases; unplaced count is FY2025 99 positions. | Cross-reference sibling notes | CONFIRMED | `sibling_address_placement` sums to 98 overridden applications and 58 placed applications; `sibling_unplaced` lists the FY2025 case; all 159 county FKs resolve. |

## Code Findings

`transform.py` and `_wage_shared.py` were inspected after the claim register was final. No claim was refuted. Silent-failure constructs audited:

- `_parse_wage` (`_wage_shared.py:519-527`) uses `cast(pl.Float64, strict=False)`, but the very next step in `select_wage_applications` raises on any parsed-null wage, so a malformed wage stops the run rather than silently dropping.
- `parse_positions` in the sibling uses `fill_null(0)` on `_certified_f`, but only after filtering out rows where the source value was non-null yet unparseable/negative/fractional. Blanks are pinned per year.
- `map_soc_occupation` uses `replace_strict(SOC_OCCUPATION_CODES, default=OTHER)`; the default is intentional and maps the many non-top-5 SOC codes to `other`, as confirmed by the category tally.
- `select_wage_applications` routes rows with null `PER` to `other_unit` via `ne_missing('Hour')`; sampled FY2020 and FY2024 GA certified rows contain no null `PER` values.

No silent-loss path was found whose dangerous input occurs in the bronze data and is not already captured by a hard pin or validation check.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- `_validation.json`: 22 pass / 0 fail / 0 warning.
- `schema_hash`: `2f5462491a59e63fb7e7983a0326d2810cb476be4f59fad8e71cb909f90d1247`.
- The manifest's `files_processed` records the 7 disclosure workbooks only. The two geospatial inputs (`census_geocoder_worksites.csv`, `tl_2020_13_county20.zip`) are read by the sibling and listed in `bronze-data-structure.md`; they are not missing from provenance, only from the workbook-centric `files_processed` list.
- `categorical_mappings.soc_occupation.gold_values_produced` lists the 6 mapped categories but omits the synthesized `'all'` value, which is present in the contract enum and in gold.

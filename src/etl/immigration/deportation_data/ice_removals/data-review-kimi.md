# Data Review: ice_removals

**Date**: 2026-09-06
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 20 confirmed / 0 refuted / 0 unverifiable of 20 registered
**Must-fix count**: 0

## Summary

The `ice_removals` transform faithfully maps the four FOUO workbooks into the state-only gold cube. Independent recomputation from bronze (reading each workbook once, filtering immediately to `Apprehension State == GEORGIA`, deriving calendar years, and collapsing exact duplicates) reproduces the manifest's row ledger and year-totals exactly. All categoricals map cleanly, the complete grid has the expected 46,800 rows, and every partition sum (demographic, agency, criminality, citizenship, month) holds. No silent-failure constructs were found to be dangerous against this bronze.

## Universal Probes

**P1 — Grain uniqueness**: `UNIQUE — grain holds`. Natural key `year, month, county_fips, demographic, arresting_agency, criminality, citizenship_country` has 0 duplicates across 46,800 gold rows.

**P2 — Vocabulary anti-joins**: All gold distinct values for every categorical are subsets of the contract `enum`; the manifest's `bronze_values_seen` are fully covered by each `map_used`; no unmapped bronze labels exist. `citizenship_country` has 104 raw bronze values mapping to the 25 gold values (22 named + `other` + `unknown`).

**P3 — Marker and sentinel scan**: No survivors of `['*', '**', '***', 'TFS', 'N/A', 'ALL', 'Statewide']` in any gold string column.

**P4 — Reverse column lineage**: Every gold column traces to (a) a bronze column (`year`/`month` from `Departed Date`; `demographic` from `Gender`; `arresting_agency` from `Arresting Agency`; `criminality` from `Case Criminality`; `citizenship_country` from `Citizenship Country`), (b) a documented derivation (`county_fips` is the state-grain NULL, `num_removals` is the cube `len()`), or (c) the detail-level constant. No fabricated columns.

**P5 — Ledger anchors**: `manifest total_gold = 46,800` matches actual gold rows; `manifest years_processed = 5` matches distinct gold years `{2022,2023,2024,2025,2026}`; the bronze inventory implies the same five calendar years.

## Shadow Recomputation

**R1 — Row ledger**. Reading each workbook raw, filtering to Georgia, and counting per calendar year gives:

| Year | Bronze Georgia rows (probe) | Manifest `bronze` | Gold `all` total (probe) | Manifest `gold` rows |
|------|----------------------------:|------------------:|-------------------------:|---------------------:|
| 2022 | 262 | 262 | 262 | 3,600 |
| 2023 | 1,019 | 1,019 | 1,019 | 11,700 |
| 2024 | 1,173 | 1,173 | 1,173 | 11,700 |
| 2025 | 5,736 | 5,736 | 5,736 | 11,700 |
| 2026 | 5,733 | 5,733 | 5,733 | 8,100 |
| **Total** | **13,923** | **13,923** | **13,923** | **46,800** |

`MATCH` for every year and the total. National exact duplicates per workbook sum to 870 (manifest/docstring claim); Georgia duplicates are 0 (`unique()` before and after are both 13,923). Zero rows fall outside the coverage window `2022-10-01` to `2026-08-06`.

**R2 — Category tally**.

| Bronze column | Distinct raw values | Unmapped | Maps to contract enum |
|---------------|--------------------:|---------:|:---------------------|
| `Arresting Agency` | `CBP`, `ICE` | 0 | `all`, `cbp`, `ice` |
| `Case Criminality` | `1 Convicted Criminal`, `2 Pending Criminal Charges`, `3 Other Immigration Violator` | 0 | `all`, `convicted_criminal`, `pending_criminal_charges`, `other_immigration_violator` |
| `Gender` | `Female`, `Male`, `Unknown` | 0 | `all`, `female`, `male` |
| `Citizenship Country` | 104 values | 0 | 22 named + `other` + `unknown` |

`MATCH`. The effective country map from `_shared.citizenship_key_expr` agrees with the manifest's `map_used`; `STATELESS` is the only raw value routed to `unknown`.

**R3 — Metric totals**. Bronze-derived Georgia removals per calendar year equal the gold `num_removals` at the all-categoricals-total row for every year (see R1 table). `MATCH`.

**R4 — Extremes reachability**. Gold `num_removals` max per year is `{2022: 262, 2023: 1019, 2024: 1173, 2025: 5736, 2026: 5733}`, which is exactly the all-categoricals-total cell for that year and therefore reachable from the bronze. Min is 0, reachable from the zero-filled complete grid. `MATCH`.

**R5 — Aggregate reconciliation**. Not applicable: this is a state-only topic with no re-aggregation of context columns. The state cube is a pure marginal cross product over individual event rows; partition-sum checks below confirm it.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Keeps only rows where `Apprehension State == 'GEORGIA'` (13,923 rows). | R1 | CONFIRMED | Probe count = 13,923; manifest `total_bronze` = 13,923. |
| C2 | docstring | `year`/`month` derive from `Departed Date`, not the workbook FY label. | R1 | CONFIRMED | FY2023 workbook contributes to 2022–2023 calendar years; FY2026 workbook spans 2025–2026. |
| C3 | docstring/structure | 870 exact duplicate rows exist nationally across all four workbooks. | R1 | CONFIRMED | Per-file duplicate counts sum to 870; transform's cross-file hash tally agrees. |
| C4 | docstring/structure | Zero exact duplicate rows among the Georgia rows. | R1 | CONFIRMED | `unique()` before and after both = 13,923. |
| C5 | docstring/contract | This topic is state-only; `county_fips` is NULL on every row. | P4 / validation | CONFIRMED | `county_fips.null_count = 46,800`; contract quality check `county_fips_always_null` passes. |
| C6 | docstring | State grid is a complete cross product of year × month × demographic × arresting_agency × criminality × citizenship_country, zero-filled. | P1 / R1 / validation | CONFIRMED | 52 (year,month) slots × 900 categorical combos = 46,800 rows; grid-completeness quality check passes. |
| C7 | docstring/contract | `num_removals` is the sole metric and the key metric. | P4 / contract | CONFIRMED | Single metric column; contract `key_metric: num_removals`. |
| C8 | docstring/contract | `Gender = 'Unknown'` counts toward `demographic = 'all'` only. | R2 / validation | CONFIRMED | Raw `Unknown` maps to `all`; quality check `gender_parts_within_total` passes. |
| C9 | manifest/contract | `Arresting Agency` values are `CBP`/`ICE` mapped to `cbp`/`ice`. | R2 / validation | CONFIRMED | Two raw values, zero unmapped; enum matches. |
| C10 | manifest/contract | `Case Criminality` values are the three rank-prefixed labels mapped to three snake_case values. | R2 / validation | CONFIRMED | Three raw values, zero unmapped; enum matches. |
| C11 | manifest/contract | 104 raw citizenship countries map to 22 named + `other` + `unknown`. | R2 / validation | CONFIRMED | 104 bronze values seen, all in `map_used`; gold enum = 25 values. |
| C12 | docstring | Coverage window `2022-10-01` to `2026-08-06` is enforced; nothing is dropped today. | R1 | CONFIRMED | 0 Georgia rows outside the window. |
| C13 | docstring | No §4b value masks are needed; the only promoted date column is clean. | P3 / R1 | CONFIRMED | No marker survivors; `Departed Date` parses with zero nulls in Georgia. |
| C14 | contract | Limitations prose accurately describes the Georgia floor, ICE/CBP skew, fiscal-vs-calendar year, and reliability caveat. | R1 / contract | CONFIRMED | Georgia = 13,913 ICE + 10 CBP; national CBP share ≈ 66.6%; limitations text matches. |
| C15 | docstring | `Final Program` / `Final Program Code` headers are swapped; `_check_program_columns` verifies by content. | code audit | CONFIRMED | Function raises if sentinel label/code land in wrong column or if 1:1 pairing breaks. |
| C16 | docstring | Bare `287` code is jail-enforcement 287(g); `TFM` is task-force 287(g); pairing is 1:1. | code audit | CONFIRMED | `_check_program_columns` enforces 1:1 pairing; 287(g) labels only used for logging in this pass. |
| C17 | contract/validation | Grid has exactly 52 (year, month) slots holding 900 rows each. | P5 / validation | CONFIRMED | 52 distinct (year,month) combos; each slot has 900 rows; `state_grid_complete_for_coverage` passes. |
| C18 | contract | `male + female <= all` within each cell. | validation | CONFIRMED | Quality check `gender_parts_within_total` passes. |
| C19 | contract | Each categorical's parts sum exactly to its `all` total in every cell. | validation | CONFIRMED | Agency, criminality, and citizenship partition-sum checks pass. |
| C20 | contract | Monthly rows sum exactly to the `month = 'all'` row in every cell. | validation | CONFIRMED | Quality check `months_sum_to_annual_total` passes. |

## Code Findings

No refuted claims. Silent-failure constructs audited:

- **`parse_datetime(..., strict=False)`** in `_shared.py` (used on `Departed Date`): `strict=False` could silently NULL bad dates, but the bronze structure doc reports zero nulls in `Departed Date` and the probe confirmed zero unparseable Georgia rows. **Verified safe**.
- **`replace_strict` mappings** for `demographic`, `arresting_agency`, and `criminality`: all use strict lookup with no default, so an unmapped bronze value raises rather than silently NULL. **Verified safe**.
- **`citizenship_key_expr`** routes unlisted countries to `other` and unknown/stateless labels to `unknown` explicitly; the manifest records the effective per-value map so the bucket is auditable. **Verified safe**.
- **`fill_grid` left join**: raises if any aggregated cell falls outside the declared vocabulary/time-frame grid, preventing silent loss of a categorical value. **Verified safe**.
- **`fill_null` in `NationalTally` row hashing**: uses a null sentinel (`"\x00"`) before hashing so two rows differing only by NULLs are not collapsed into the same hash. **Verified safe**.
- **`deduplicate_by_levels`** and **`assert_no_natural_key_collisions`**: the complete grid guarantees no key collisions, so these are formalities, but both run and the collision guard would raise on a real conflict. **Verified safe**.
- **`null_aggregate_geography`**: state-only topic; ensures `county_fips` stays NULL. **Verified safe**.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- `schema_hash`: `6a92180d5b804edd170de3a0945625ece23aedb7e6ff982d402e2a11a9d99bdb`.
- Validation: 20 pass / 0 fail / 0 warning.
- The report's bronze recomputation read each workbook once, filtered to Georgia, and retained only the columns needed for verification; total Georgia rows across all four files = 13,923.
- Probe coverage: grain uniqueness, vocabulary (both directions), marker scan, column lineage, ledger anchors, row ledger, category tallies, metric totals, extremes, partition sums, and grid completeness.

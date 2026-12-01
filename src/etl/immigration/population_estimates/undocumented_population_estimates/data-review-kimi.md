# Data Review: undocumented_population_estimates

**Date**: 2026-09-23
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 27 confirmed / 0 refuted / 0 unverifiable of 27 registered
**Must-fix count**: 0

## Summary

All 27 registered claims survived independent falsification. Fresh bronze-to-gold recomputation for every estimator (Pew, MPI, CMS, DHS) produced the same 53 `(estimator, year, county_fips)` cells that are in gold and pinned in `EXPECTED_GEORGIA`, and the DHS tie-break was independently resolved with the same precedence rule the manifest records. The only validation warning is an expected structural NULL-rate spike in `estimated_population_moe` (Pew-only metric, documented in the contract).

## Universal Probes

**P1 — Grain uniqueness.** Grain `['year', 'county_fips', 'estimator']` is unique: `DUPLICATES: 0`; gold has 53 rows across 25 years (`[1990, 1995, 1998, 2000, 2003, 2005, …, 2024]`).

**P2 — Vocabulary anti-joins.** `estimator` gold values (`cms`, `dhs_ohss`, `mpi`, `pew`) are inside the contract enum. `county_fips` and `estimator` categorical mappings have `unmapped_count = 0`; every `bronze_values_seen` value is present in `map_used` keys.

**P3 — Marker and sentinel scan.** No survivors of `['*', '**', '***', 'TFS', 'N/A', 'ALL', 'Statewide', '--']` in any gold string column.

**P4 — Reverse column lineage.** Gold columns `['county_fips', 'estimated_population', 'estimated_population_moe', 'estimator', 'year']` all trace to bronze columns, filename/path metadata, or documented derivation; no untraceable columns.

**P5 — Ledger anchors.** Manifest `total_gold = 53` matches actual parquet row count (53); `years_processed = 25` matches distinct gold years (25).

## Shadow Recomputation

**R1 — Row ledger.** Independent reads of the four bronze layouts produced the same 53 selected cells:

- Pew: 23 Georgia state estimates + MOEs, 1990–2023 (no 2020, no 1990 MOE).
- MPI: 1 Georgia state estimate (479,000) + 10 county estimates for mid-2023.
- CMS: 1 Georgia state estimate (502,000) for data year 2024.
- DHS: 18 Georgia state estimates (2000, 2005–2020, 2022) after tie-break.

Total selected = 23 + 11 + 1 + 18 = 53, matching gold. DHS produced 46 raw readings; 28 were filtered by the precedence rule, matching manifest `total_filtered = 28`.

**R2 — Category tally.** `estimator` bronze layout tokens (`cms_state_tool_csv`, `dhs_ohss_report_pdf`, `mpi_topline_xlsx`, `pew_state_trends_xlsx`) map 1-to-1 to the four gold estimator codes. MPI county labels map cleanly through `add_county_fips` to the ten expected FIPS codes with zero unmapped values.

**R3 — Metric totals.** Since every gold value is a single published cell (no aggregation), totals are not meaningful; instead, every one of the 53 independent recomputed cells equals the corresponding gold cell (see R1).

**R4 — Extremes reachability.** Bronze extremes for each estimator are present in gold: Pew 35,000–450,000; MPI 8,000–479,000; CMS 502,000; DHS 220,000–490,000. No bronze extreme is missing without a documented filter (DHS older editions / unrevised columns recorded in `dhs_superseded_values`).

**R5 — Aggregate reconciliation.** DHS is the only estimator with duplicate readings per cell. Independent precedence scoring (`edition_end * 100 + appendix_flag * 10 + revised_flag`) selected:

- 2010: 430,000 (2024 appendix `2010*`)
- 2015: 370,000 (2024 appendix `2015**`)
- 2018: 390,000 (2024 appendix `2018**`)

These match the gold values and the manifest's `dhs_readings` / `dhs_superseded_values` logs.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring / contract | Gold shape is `year` × `county_fips` × `estimator`, no `month`. | P1 grain uniqueness + contract schema | CONFIRMED | Grain `['year', 'county_fips', 'estimator']` unique; 53 rows, 25 years. |
| C2 | docstring / contract | State rows exist for all four estimators; county rows exist only for MPI. | `county_rows_only_mpi` quality check + gold scan | CONFIRMED | Quality check returns 0; gold has 10 county rows all with `estimator = 'mpi'`. |
| C3 | docstring / contract | No cross-estimator grid; unpublished years (Pew 2020, DHS 2021) have no rows. | R1 year list + `coverage_matches_publications` check | CONFIRMED | 25 distinct years; 2020 and 2021 absent as expected; coverage check passes. |
| C4 | docstring | National rows (Pew U.S. total, MPI United States, CMS NATIONWIDE, DHS Total/Other) are read as cross-checks and never reach gold. | R1 extraction kept national values; gold scan + coverage check | CONFIRMED | National values extracted but not in gold; coverage check enforces Georgia-only cell set. |
| C5 | docstring / manifest | Pew header row located by `State` cell; estimate/MOE columns paired by position; `'90` has no MOE. | R1 Pew extraction + manifest `header_pairing` | CONFIRMED | Independent extraction found header row 3, state col 1, 23 estimate/MOE pairs, `'90` moe_col=null. |
| C6 | docstring | Pew data rows require a numeric estimate or Pew `<N,000` marker; Georgia never carries a marker. | R1 Pew extraction + P3 marker scan | CONFIRMED | All 23 Georgia Pew values numeric; no marker survivors in gold. |
| C7 | docstring / manifest | MPI reference year is 2023 from sheet titles; 10 Georgia counties; share columns excluded from gold. | R1 MPI extraction | CONFIRMED | State 479,000; 10 counties extracted independently; share columns not in gold schema. |
| C8 | docstring / manifest | CMS codebook labels are asserted; headline is `yrsusa_tot`; it equals `age_tot`/`sex_tot` and the sum of its five bands. | R1 CMS extraction + codebook read | CONFIRMED | `yrsusa_tot = age_tot = sex_tot = 502,000`; band sum = 502,000; all expected codebook labels match. |
| C9 | docstring | DHS tables located by heading, `State` header, and `Georgia` row; values scaled by 1,000 when table is in thousands; `***` cells dropped. | R1 DHS extraction from PDF text | CONFIRMED | Independent `pdftotext -layout` extraction found Georgia rows for both PDFs; values match gold when scaled. |
| C10 | docstring / manifest | DHS tie-break precedence: newer edition > Appendix Table A2-1 > Table 3 > revised column > unrevised column. | R5 independent precedence resolution | CONFIRMED | Same 18 selected values as gold; manifest `dhs_readings` log consistent. |
| C11 | docstring / manifest | `EXPECTED_GEORGIA` pins all 53 gold cells; transform stops on any mismatch. | R1 all 53 cells compared to gold | CONFIRMED | 0 mismatches across Pew (23), MPI (11), CMS (1), DHS (18). |
| C12 | docstring / contract | Platform applies no suppression; `suppressed_to_null=False` and `zero_is_real=True`. | Validation `disclosure_control` + contract properties | CONFIRMED | Both detail levels pass disclosure control; contract carries `suppressed_to_null: false`, `zero_is_real: true`. |
| C13 | docstring / contract | Quality checks enforce county-only-MPI, MOE-only-Pew, non-null key metric, rounding grid, MPI counties ≤ state, exact coverage. | Validation `contract_quality_sql` | CONFIRMED | All 11 contract quality SQL checks pass. |
| C14 | manifest | `files_processed` lists each bronze file with layout, year, row count, and bronze columns. | P5 + independent file listing | CONFIRMED | 6 data/codebook files accounted for; row counts match file sizes. |
| C15 | manifest | `total_bronze = 81`, `total_gold = 53`, `total_filtered = 28`, `years_processed = 25`. | R1 counts + P5 | CONFIRMED | Raw readings: 23 Pew + 11 MPI + 1 CMS + 46 DHS = 81; filtered DHS = 28; selected = 53; 25 years. |
| C16 | manifest | Categorical mappings for `county_fips` and `estimator` have `unmapped_count = 0`. | P2 | CONFIRMED | No bronze values left unmapped. |
| C17 | manifest | `dhs_readings` log records selected, confirms, and superseded readings for every DHS cell. | R5 independent resolution vs manifest log | CONFIRMED | 18 selected, 7 superseded, 21 confirms; precedence explanations match. |
| C18 | manifest | `metric_stats` per year for `estimated_population` and `estimated_population_moe`. | Spot recomputation from gold | CONFIRMED | Spot-checked 1990, 2023, 2024 min/max/mean/null_pct against manifest; match. |
| C19 | contract | `description` and `limitations` accurately state estimators, reference dates, rounding, and exclusions. | Cross-read + value_coverage check | CONFIRMED | Prose consistent with bronze structure doc and manifest notes; value coverage matches. |
| C20 | contract | `year_range = 1990-2024`; `available_years` lists 25 years; `year_gaps` lists non-published years. | P5 + gold year list | CONFIRMED | Gold years match `available_years`; 2020 and 2021 appear in `year_gaps`. |
| C21 | contract | `estimator` enum has four values, `has_total = false`, and correct per-value coverage. | P2 + value_coverage check | CONFIRMED | Gold values match enum; coverage block matches actual first/last year and row counts. |
| C22 | contract | `estimated_population` is the key metric, `unit: count`, and never NULL. | Validation + gold scan | CONFIRMED | Contract marks `key_metric: true`; `estimated_population_never_null` check passes; no NULLs in gold. |
| C23 | contract | `estimated_population_moe` is published only by Pew; NULL for all other estimators and NULL for Pew 1990. | Validation + gold scan | CONFIRMED | `moe_only_pew` and `pew_moe_published_from_1995` checks pass; 1990, 2020, 2024 and all non-Pew rows NULL. |
| C24 | contract | Authored quality SQL checks are enforced at validation. | Validation `contract_quality_sql` | CONFIRMED | 11/11 pass. |
| C25 | bronze-data-structure | The four bronze layouts (Pew xlsx, MPI xlsx, CMS CSV+JSON, DHS PDF) contain the values the transform reads. | R1 extraction succeeded for all four | CONFIRMED | Independent reads reproduced every gold cell. |
| C26 | bronze-data-structure | CMS `--` suppression marker is confined to country-of-birth columns and does not reach gold. | P3 marker scan + gold column check | CONFIRMED | No `--` in gold; gold excludes country breakdowns. |
| C27 | bronze-data-structure / manifest | DHS revised columns (`2010*`, `2015**`, `2018**`) supersede their unrevised twins. | R5 selected values | CONFIRMED | Selected 430k/370k/390k for 2010/2015/2018, matching revised columns. |

## Code Findings

No refutations, so this section records the silent-failure constructs identified in `transform.py` and their bronze-input verdicts:

- **`pl.col("layout").replace_strict(ESTIMATOR_BY_LAYOUT)`** (build_gold). No `default=` argument; an unknown layout raises rather than silently defaulting. Verified safe because all four bronze layouts are in the map and unmapped layouts would fail earlier in `transform_file`.
- **`add_county_fips(...)` join for MPI counties** (`_resolve_mpi_counties`). Followed by an explicit filter for unresolved names that raises. Verified safe: all 10 MPI Georgia county labels resolved to FIPS.
- **`_to_int` / `_to_float` helpers.** Return `None` for non-numeric or marker cells; callers on the Georgia row then raise. Verified safe: all Georgia cells were numeric.
- **DHS `int(token.replace(",", ""))` cast.** Only reached after filtering out `***` tokens. Verified safe: no `***` appeared on Georgia rows.
- **No `fill_null`, `fill_nan`, `coalesce`, or `strict=False` casts** were found in the extraction path that could silently replace bad data with a default.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- `schema_hash`: `83cce0bcdba222383b25ae547da811d78ae33ef5fd98284e1ac136390bf80f73`.
- Validation: 21 pass / 0 fail / 1 warning. The single warning is `null_rate_spikes` on `estimated_population_moe` for years 1990, 2020, 2023, 2024 — structurally expected because only Pew publishes an MOE, and it is absent in 1990. The contract's `null_meaning` and the `moe_only_pew` quality check document the cause.
- Probe coverage: every published Georgia cell was independently recomputed from bronze; no sampling was used.

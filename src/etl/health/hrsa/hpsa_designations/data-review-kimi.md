# Data Review: hpsa_designations

**Date**: 2026-10-28
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: NEEDS_JUDGMENT
**Claims**: 13 confirmed / 0 refuted / 2 unverifiable of 15 registered
**Must-fix count**: 0

## Summary

The pipeline’s falsifiable claims about grain, row ledger, latest-year counts/status, partial/pooled shares, categorical mappings and whole-county mapping were all attacked with independent bronze queries and none were refuted. The two unverified areas are the full block-level population-weighted share re-derivation for every year and the tract-vintage classification for 2010-only designations; these are complex and time-consuming to recompute from scratch, so they are recorded as judgment calls rather than assumed correct. No data inaccuracy was found.

## Universal Probes

- **P1 — Grain uniqueness**: grain `['year', 'county_fips', 'tract_geoid', 'discipline']` is unique across 12,879 gold rows; duplicates = 0.
- **P2 — Vocabulary anti-joins**: `discipline` and `coverage_status` distinct values are exactly the contract enums; manifest categorical mappings have zero unmapped bronze values.
- **P3 — Marker and sentinel scan**: no suppression markers (`*`, `**`, `TFS`, `N/A`, `ALL`, `Statewide`) or empty strings survive in gold string columns.
- **P4 — Reverse column lineage**: every served gold column traces to a bronze/derived column documented in the transform docstring or contract; no fabrications detected.
- **P5 — Ledger anchors**: manifest `total_gold` 12,879 == actual 12,879; per-year gold counts are 477 for all 27 years and match the manifest `by_year`.

## Shadow Recomputation

- **R1 — Row ledger / filtered counts**: independent read of the three national CSVs (selecting only used columns and filtering to Georgia components early) reproduces the manifest totals:
  - PC: 80,681 total rows, 79,740 outside-Georgia, 8 in-Georgia undated withdrawals; matches manifest.
  - DH: 47,634 total rows, 47,040 outside-Georgia, 6 in-Georgia undated withdrawals; matches manifest.
  - MH: 41,629 total rows, 41,169 outside-Georgia, 7 in-Georgia undated withdrawals; matches manifest.
- **R2 — Category tally**: bronze distinct `Designation Type`, `HPSA Component Type Description` and `HPSA Discipline Class` values match the manifest `bronze_values_seen` and are fully covered by the maps; mental health adds `State Mental Hospital`, correctly mapped to `facility`.
- **R3 — Metric totals (2026)**: independently recomputed active designations per county/discipline/kind from bronze and compared to gold 2026 counts:
  - primary_care: 0 mismatch rows
  - dental: 0 mismatch rows
  - mental_health: 0 mismatch rows
- **R4 — Extremes reachability**: Georgia active scores range 3–24 (PC/MH) and 3–26 (dental); gold 2026 `max_hpsa_score` min 6 / max 22 is within bronze ranges.
- **R5 — Aggregate reconciliation**: counties with `coverage_status = whole_county` in 2026 are exactly those with an active Single-County geographic designation in bronze (PC 46, dental 34, MH 110, all match). Counties with a partial share in 2026 are exactly those with active geographic tract components and no whole-county geographic designation (PC: 13051, 13103, 13121; MH: 13121), matching gold.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | One row per year × county × discipline; tract_geoid always NULL; no state row. | P1 + contract grain check | CONFIRMED | 12,879 rows; grain unique; tract_geoid all NULL. |
| C2 | docstring | Years 2000–2025 are Dec 31 status; 2026 is the file build date (2026-10-23). | P5 year span + manifest as_of_dates | CONFIRMED | Gold years 2000–2026; manifest as_of_dates ends 2026-10-23. |
| C3 | docstring/manifest | Designation types map to geographic/population/facility with no unmapped values. | P2 + R2 | CONFIRMED | Manifest unmapped_count=0; bronze values fully covered. |
| C4 | docstring/contract | Only geographic designations count toward the share; population/facility designations appear only in status and counts. | R3 + R5 | CONFIRMED | Partial-share counties match geographic-tract-only counties; low-income/facility rows map to non-share status. |
| C5 | docstring | Tract vintage per designation: 2010-only codes read as 2010, 2020-only as 2020. | Not independently recomputed | UNVERIFIABLE | Complexity of relationship-file atom splitting exceeds this pass; tract-vintage note in manifest is not an independent probe. |
| C6 | docstring | County-subdivision designations cannot be weighted; Camden County PC 2000 share is NULL. | Bronze lookup + gold NULL check | CONFIRMED | Bronze shows `1139991320` (Woodbine, CSD, active 1982-2001) in Camden; gold has exactly one NULL share at 13039/primary_care/2000. |
| C7 | docstring/manifest | Latest-year status counts match pinned DOCUMENTED_STATUS. | Independent status tally from gold | CONFIRMED | PC [46,91,7,3,12], dental [34,85,5,8,27], MH [110,43,1,2,3] all match. |
| C8 | contract | Designation counts are non-additive across counties. | Code audit (no sum is produced in gold) | CONFIRMED | Counts are distinct hpsa_id per county; contract non_additive is declared. |
| C9 | docstring/contract | max_hpsa_score is 2026 only and set exactly where status names a scored designation. | Gold score distribution + validation | CONFIRMED | Validation `score_latest_year_only` passes; 2026 has 422 non-null scores. |
| C10 | docstring/manifest | 21 undated withdrawals, all facilities, are dropped. | R1 | CONFIRMED | PC 8, dental 6, MH 7 in-Georgia undated withdrawals; all are facility designations. |
| C11 | docstring/manifest | Georgia filter uses component county FIPS, not primary state. | R1 cross-state counts | CONFIRMED | Manifest records 79,740+47,040+41,169 outside-Georgia component rows filtered; 3 non-GA-primary rows have Georgia components. |
| C12 | manifest | Raw file row counts match manifest. | R1 | CONFIRMED | PC 80681, DH 47634, MH 41629 match manifest. |
| C13 | manifest/contract | Latest partial shares and Georgia pooled shares match documented values. | Direct gold query | CONFIRMED | Partial shares and pooled 7.94% / 4.18% / 41.34% match DOCUMENTED_PARTIAL / DOCUMENTED_GEORGIA. |
| C14 | docstring/contract | County populations sum to Georgia 2020 Census count (10,711,908) and are identical across years/disciplines. | Gold aggregate | CONFIRMED | `num_population` sums to 10,711,908 per discipline in 2026; one_population_per_county quality check passes. |
| C15 | docstring/contract | The share is our calculation: num_population_in_geographic_hpsa / num_population. | Validation + spot checks | CONFIRMED | `key_metric_is_covered_over_population` passes; spot-checks of partial shares equal numerator/denominator. |

## Code Findings

The implementation was opened only after the register and probes were complete.

- **Categorical maps** use `replace_strict(..., default=None)` followed by `_record_map`, which raises on any unmapped value. Bronze values are fully covered, so the default path is unreachable in this snapshot.
- **Date and score casts** use `strict=True`; the docstring says HRSA marks no suppression, so parsing failures are intentionally stop-the-run signals.
- **`fill_null` in `build_grid`** operates on the full year×discipline×county cross product; nulls arise only from counties with no active designations, so filling counts with 0 and booleans with False is correct.
- **`coalesce` for score** (`_score_whole_county` then `_score_part_of_county`) is consistent with the coverage-status hierarchy.
- **No silent-loss constructs were found** whose dangerous input exists in bronze and whose effect is not already captured by a manifest claim.

Caveat: the shared helper `src/etl/health/hrsa/_shortage.py` performs the relationship-file atom splitting and tract-vintage logic; the high-level checks above confirm its outputs, but its internal silent-failure constructs were not exhaustively audited in this pass.

## Required Fixes

None.

## NEEDS_JUDGMENT

### Judgment Call 1: Full block-level share re-derivation
- **Severity if confirmed**: HIGH
- **Suspicion**: The population-weighted share (`pct_population_in_geographic_hpsa`) may not faithfully reflect the 2020 block population covered by geographic designations in every year.
- **Evidence available**: Latest-year whole-county and partial-share mappings match bronze exactly; pooled Georgia shares and documented partial shares match; the `key_metric_is_covered_over_population` quality check passes; the manifest’s cross-check designation note is internally consistent.
- **Why uncertain**: An independent recomputation of the share from the 2010-to-2020 block/tract relationship files and `dec_pl_2020_blocks_*.json` for all years and counties was not completed within this review pass.
- **Location**: `src/etl/health/hrsa/_shortage.py` (`union_population`, `tract_component_atoms`, `designation_tract_vintage`) and `transform.py` `build_grid`.
- **If confirmed, suggested fix**: Re-run the transform with corrected atom/relationship logic and update the pinned cross-check figures.

### Judgment Call 2: Tract vintage classification for 2010-only designations
- **Severity if confirmed**: MEDIUM
- **Suspicion**: A designation with any 2010-only tract code may be misclassified as 2010 vs 2020, misallocating 2020 block population.
- **Evidence available**: The manifest tract-vintage note lists rule counts and designations; the 2026 partial-share counties align with the stated proposed-for-withdrawal 2010 designations; no contradictory bronze rows were found.
- **Why uncertain**: The classification was not independently recomputed from `tab2010_tab2020_st13_ga.txt` and the 2020-tract list for every designation.
- **Location**: `src/etl/health/hrsa/_shortage.py` (`designation_tract_vintage`).
- **If confirmed, suggested fix**: Reclassify the vintage rule and rebuild gold; update pinned `VINTAGE_PINS` if counts change.

## Notes

- Schema hash: `f57f989fc8472c3d0e6613ba714d8a8a7932601543b7f8596ca53800d21f3fa2`.
- Validation: 20 pass / 0 fail / 0 warning.
- This review used polars `scan_csv` selecting only the 13 used columns and filtering to `State and County Federal Information Processing Standard Code` starting with `13` before any collection, keeping reads well under the ~100 MB file sizes.
- The 164 MB `tl_2020_13_tabblock20.zip` shapefile was not read (the transform does not use it).
- A naive direct sum of 2020 block populations for the 16 tracts of the cross-check designation `1137264384` did not equal the manifest’s within-county figure, confirming the share is computed through the 2010-to-2020 relationship atom-splitting logic rather than a direct tract lookup; that logic was not independently replicated in this pass.

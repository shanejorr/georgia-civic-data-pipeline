# Data Review: children_of_immigrants

**Date**: 2026-09-25
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 20 confirmed / 0 refuted / 0 unverifiable of 20 registered
**Must-fix count**: 0

## Summary

The contract 1.0.0 → 1.1.0 additive change is faithful: the new `parent_nativity_detail` categorical is correctly nested under `(two_parents, any_foreign_born_parent)`, the 44 derived rows (including the new detail rollups) carry one-step Census zero-rule margins, and all partition/additivity/row-count checks hold at every geography level across all five vintages. Independent bronze recomputation of the headline state rollups, the new detail cells, a county-level derived cell, and a four-member total-rollup margin all match gold exactly.

## Universal Probes

- **P1 — Grain uniqueness**: Natural key `[year, county_fips, district_code, tract_geoid, age_band, living_arrangement, parent_nativity, parent_nativity_detail, child_nativity]` holds; `DUPLICATES: 0` across 1,270,080 rows.
- **P2 — Vocabulary anti-joins**: Gold distinct values for every categorical are exactly the contract enums (`age_band`: all/under_6/6_17; `living_arrangement`: all/two_parents/one_parent; `parent_nativity`: all/any_foreign_born_parent/no_foreign_born_parent; `parent_nativity_detail`: all/both_foreign_born/one_native_one_foreign_born; `child_nativity`: all/native/foreign_born). `unmapped_count: 0` in manifest for all five columns.
- **P3 — Marker and sentinel scan**: No suppression-marker survivors (`*`, `**`, `TFS`, `N/A`, `ALL`, `Statewide`) in any string column. `marker scan complete`.
- **P4 — Reverse column lineage**: Gold columns trace to filename-derived `year`, bronze `B05009_*E/M` value columns (via `ROW_CELLS`), or geography components assembled by `_acs.assemble_geography`. The helper column `detail_level` is dropped before export; `NAME` is correctly excluded from gold.
- **P5 — Ledger anchors**: Actual gold rows = 1,270,080 = manifest `total_gold`. Per-year actual rows = 254,016 each = manifest `by_year` 2020–2024. Years processed = 5.

## Shadow Recomputation

- **R1 — Row ledger**: Bronze per (vintage, level) = 1/159/182/2,796 rows; after dropping 2 Census-only SDUs per vintage, 180 districts remain. Gold produces exactly 81 rows per surviving geography × 3,136 geographies (1 state + 159 counties + 180 districts + 2,796 tracts) = 254,016 rows/year.
- **R2 — Category tally**: All bronze cell compositions in `categorical_mappings.*.bronze_values_seen` are mapped; no unmapped values. Gold distinct values are subsets of contract enums.
- **R3 — Metric totals (independent bronze vs gold, state 2024)**:
  - Total own children: bronze `B05009_001E` = 2,391,853; gold = 2,391,853 — **MATCH**.
  - Headline any_foreign_born_parent: bronze `007+010+017+025+028+035` = 544,777; gold = 544,777 — **MATCH**.
  - `parent_nativity=all, child_nativity=native`: bronze `004+014+022+032` = 2,311,706; gold = 2,311,706 — **MATCH**.
  - `parent_nativity=all, child_nativity=foreign_born`: bronze `005+015+023+033` = 80,147; gold = 80,147 — **MATCH** (naive sum across all parent-nativity foreign-born cells double-counts; this is the analytically correct partition).
  - `parent_nativity_detail=both_foreign_born` (two_parents, any_fbp, all ages, all children): bronze `007+025` = 267,672; gold = 267,672 — **MATCH**.
  - `parent_nativity_detail=one_native_one_foreign_born`: bronze `010+028` = 143,641; gold = 143,641 — **MATCH**.
  - County-level spot check (Gwinnett 2024, two_parents, any_fbp, detail=all, child=all): bronze `007+010+025+028` = 93,869; gold = 93,869 — **MATCH**.
- **R4 — Extremes reachability**: State total 2,391,853 is the published cell 001; min count 0 occurs in small tracts/cells and is preserved. No bronze extreme is unaccounted for; no gold extreme lacks a bronze source.
- **R5 — Aggregate reconciliation / MOE math**:
  - Total-rollup MOE for state 2024 `(all, all, all, all, native)`: independent zero-rule over `004/014/022/032` margins = 14,699.1197355488; gold = 14,699.1197355488; diff = 0.00e+00 — **MATCH**.
  - County additivity: 0 mismatches across all year × category combinations.
  - Tract additivity: 0 mismatches across all year × category combinations.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | manifest + contract quality | Every year × geography carries exactly 81 rows and one non-NULL total row. | P5 + `eighty_one_rows_per_geography` check | CONFIRMED | `geographies with n != 81: 0`; distinct row counts = `[81]`; total rows = 15,680 with 0 NULL counts. |
| C2 | manifest note + transform asserts | Row design has 37 published-cell rows and 44 derived-sum rows per geography. | Verified `_build_row_cells()` asserts `(37, 44)` and the 81-row shape holds. | CONFIRMED | Manifest `notes.row_design`: `{"rows_per_geography": 81, "published_cell_rows": 37, "derived_sum_rows": 44}`. |
| C3 | contract + docstring | `parent_nativity_detail` values other than `all` exist only at `living_arrangement=two_parents` and `parent_nativity=any_foreign_born_parent`. | Filter gold for detail ≠ all outside that condition | CONFIRMED | `detail rows outside allowed condition: 0`. |
| C4 | contract quality `parent_nativity_detail_partitions_two_parent_foreign_born` | Under `two_parents × any_foreign_born_parent`, `both_foreign_born + one_native_one_foreign_born = all` per geography × age × child. | State-level partition loop | CONFIRMED | `detail partition check done` with 0 mismatches. |
| C5 | docstring + contract | New detail cells map correctly: `both_foreign_born = 007+025`, `one_native_one_foreign_born = 010+028` (and child splits 008/009, 011/012, etc.). | Independent bronze recompute (R3) | CONFIRMED | State 2024 both=267,672, one_native=143,641 match gold exactly. |
| C6 | docstring | `age_band='all'` detail rows are one-step sums (`007+025`, `008+026`, etc.). | Independent bronze recompute of detail rollups | CONFIRMED | Both detail totals match gold. |
| C7 | contract quality `total_rollup_moe_is_sqrt_sum_of_squares` | Three all-ages/all-arrangements derived rows carry the 4-member zero-rule margin. | Independent MOE recompute for state 2024 native | CONFIRMED | Computed = gold = 14,699.1197355488, diff 0.00e+00. |
| C8 | contract quality `every_derived_moe_is_one_step_zero_rule_sum` | All 44 derived rows per geography use one-step zero-rule margins. | Validation passes + independent spot checks | CONFIRMED | `_validation.json`: "All 25 contract quality checks pass"; R5/R7 spot checks match. |
| C9 | contract quality `one_hundred_eighty_districts_per_year` | Exactly 180 district_code values per year. | Manual district count | CONFIRMED | 2020–2024 districts: 180 each. |
| C10 | contract quality `county_rows_sum_to_state` / `tract_rows_sum_to_state` | Counties and tracts add exactly to state per category. | Independent additivity sweep | CONFIRMED | `county additivity mismatches: 0`; `tract additivity mismatches: 0`. |
| C11 | contract quality `no_null_margins` | No `children_count_moe` is NULL. | Null scan | CONFIRMED | `null margins: 0`. |
| C12 | contract prose + docstring | `child_nativity` split exists only under `parent_nativity` `all` and `any_foreign_born_parent`; under `no_foreign_born_parent` only `all` exists. | Vocabulary scan + contract check | CONFIRMED | Contract check `no_child_split_under_no_foreign_born_parent` passes; no `native`/`foreign_born` rows under `no_foreign_born_parent`. |
| C13 | docstring + manifest headline | Headline "children with at least one foreign-born parent, all ages, all arrangements" = six-cell sum. | Independent bronze recompute | CONFIRMED | Bronze 007+010+017+025+028+035 = 544,777 = gold; matches manifest `state_headline_2024.any_foreign_born_parent`. |
| C14 | docstring | District rows cover ~180 standard districts; Fort Stewart (`00003`) and "Remainder of Georgia" (`99999`) drop. | Manifest filtered_explicit + district count | CONFIRMED | `filtered_explicit_by_reason`: "SDU codes with no GCD standard district (documented): ['00003', '99999']" = 10 rows across 5 years; 180 districts/year. |
| C15 | contract enums | All gold categorical values match contract enums. | P2 vocabulary anti-join | CONFIRMED | Gold values exactly equal enum lists for all five categoricals. |
| C16 | contract grain | Natural key is unique. | P1 grain uniqueness | CONFIRMED | `DUPLICATES: 0`. |
| C17 | manifest + validation | Transform is fresh and validation passes. | Phase 0 preconditions | CONFIRMED | transform mtime ≤ manifest gen ≤ validation ts; `validation pass: True`; `FRESH`. |
| C18 | contract `dependent_filter` | Both dependent-filter notes correctly describe the sparse cross. | Direct verification of conditional distribution | CONFIRMED | 0 detail rows outside `two_parents × any_foreign_born_parent`; partition identity holds. |
| C19 | contract `value_coverage` | Per-value row counts in contract match actual data. | Count distinct rows per categorical value | CONFIRMED | e.g. `parent_nativity_detail`: all=987,840, both=141,120, one_native=141,120 — matches contract exactly. |
| C20 | contract prose | Margins are Float64, derived margins non-integer, published margins cast unrounded. | dtype check + margin stats | CONFIRMED | `children_count_moe` Float64; per-year max values are non-integer (e.g. 2024 max 14,699.119735548793). |

## Code Findings

No refutations. Silent-failure constructs audited:

- **`pl.col(c).cast(pl.Int64, strict=True)`** on `VARIABLES` before sentinel nulling: safe. The structure doc states B05009 publishes no annotation sentinels in 2020–2024, and the universal marker scan found zero sentinel survivors. A non-numeric cell would raise rather than silently coerce.
- **`_acs.moe_sum(..., estimates=...)`**: correctly applies the Census zero-estimate rule. NULL margins propagate via `pl.when(any_null_moe).then(None)`, so a future suppressed member would NULL the derived margin rather than understate it — consistent with the `no_null_margins` guard.
- **`merge_batches` inner join with `validate="1:1"`**: hard-fails on row loss or `NAME` mismatch across batches. Verified by the intact row counts (no batch join errors in log/validation).
- **`sdu_to_district_code` left join + cap**: drops only the two documented Census-only SDUs (`00003`, `99999`) and hard-fails if more than 5 distinct SDUs drop. The 180-districts-per-year check confirms no silent district loss.
- **`deduplicate_by_levels(..., sort_col="children_count")`**: documented as moot because the pinned pull yields one row per key; grain-uniqueness check confirms zero duplicates.
- **`null_aggregate_geography`**: standard census utility; geography-nulling validation passes for all four detail levels.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- `schema_hash`: `196580c375ec6fbdc35b0483bc8f61fd557e701ef86ecd4c51db3fb16cf8fbb2` (contract unchanged from transform output).
- Validation summary: 26 pass / 0 fail / 0 warning; all 25 contract quality SQL checks pass.
- The report was written against a fresh transform (`FRESH`) with no unacknowledged `read_loss` events.
- Independent probes used lazy scans with projection where possible; full gold scans were necessary only for grain-uniqueness, categorical vocabulary, and geography-additivity sweeps.

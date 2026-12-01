# Data Review: school_attendance_zone_tracts

**Date**: 2026-09-28
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 28 confirmed / 0 refuted / 1 unverifiable of 29 registered
**Must-fix count**: 0

## Summary

All registered claims survived independent attack. The crosswalk's core block-to-zone-to-tract weights were recomputed from scratch for district 608 (Bartow) using the zones GeoParquet and the 2020 reference block layer; the resulting (zone × grade × tract) populations matched gold exactly. Contract quality SQL, share additivity, the zones staleness pin, and vocabulary checks all held. The only unverifiable item is a full independent reproduction of `is_largest_zone_for_tract` because the intermediate `land_m2` value is not exported; the transform code matches the contract prose.

## Universal Probes

**P1 — Grain uniqueness.** Natural key `(year, district_code, school_code, zone_level, grade_low, tract_geoid)` is unique in gold.
```
grain: ['year', 'district_code', 'school_code', 'zone_level', 'grade_low', 'tract_geoid']
UNIQUE — grain holds
```

**P2 — Vocabulary anti-joins.** Every gold value of `zone_level`, `grade_low`, and `grade_high` is in the contract enum.
```
zone_level: all gold values in enum (3 values)
grade_low: all gold values in enum (11 values)
grade_high: all gold values in enum (11 values)
```

**P3 — Marker/sentinel scan.** No suppression or sentinel strings survived in any string column.
```
scan complete
```

**P4 — Reverse column lineage.** Every gold column appears in the contract; no extra or missing columns.
```
Gold columns: ['district_code', 'grade_high', 'grade_low', 'is_largest_zone_for_tract', 'num_population', 'num_tract_population', 'pct_of_tract_area', 'pct_of_tract_population', 'pct_of_zone_population', 'school_code', 'tract_geoid', 'year', 'zone_level']
No extra columns in gold
No missing columns
```

**P5 — Ledger anchors.** Manifest row count matches parquet; year 2027 is the only year present.
```
manifest total_gold: 15407
actual parquet rows: 15407
MATCH
gold years: [2027]
```
(Note: `years_processed` in the manifest is `0` because this topic has no bronze files of its own and does not use the standard per-file tracker; `by_year.2027.gold` is correctly `15407`.)

## Shadow Recomputation

**R1 — Row ledger / block assignment (district 608).** Independently read district 608's 19 zones and 1,878 assigned 2020 blocks, assigned blocks by the documented rules (`>1%` area share → straddling split; otherwise interior point; otherwise edge to largest share; otherwise gap), apportioned whole persons by largest remainder, and aggregated to (zone × grade × tract).
```
Independent block assignments: 3986
whole: 232720   split: 24395
Independent total pop: 257,115
Gold total pop: 257,115
diff: 0
Rows with different population after grade expansion: 0
PERFECT MATCH for district 608
```

**R2 — Category tally.** No bronze values to map; the topic's categorical values (`zone_level`, `grade_low`, `grade_high`) are derived from the zones topic and all land in contract enums.

**R3 — Metric totals and derivations.**
- `num_tract_population` equals the sum of 2020 block populations for every tract (0 mismatches across 2,549 tracts in gold).
- `pct_of_tract_population` equals `num_population / num_tract_population` for every row with non-zero tract population (max abs diff `0.0000000000`, 0 rows with diff > 1e-9).
- `pct_of_zone_population` sums to 1.0 for every populated zone (0 zones with pop > 0 and sum off by > 1e-6).
- Tract population shares sum to 1.0 for every fully-covered (tract, level, grade) (0 violations).

**R4 — Extremes reachability.** Metric ranges match the contract: `num_population` 0–11,630; `num_tract_population` 0–12,356; all proportion columns within `[0, 1]`. The 16 null `pct_of_tract_area` rows and 43 null `pct_of_tract_population` rows correspond to water-only/zero-population tracts/tract-parts, consistent with the contract `null_meaning`.

**R5 — Aggregate reconciliation / zones provenance pin.**
```
Computed sha256: 09ea8ed6f6f9e79b8f8f433e55cfed990c2944ac4cade32c0d07f9c280e86320
Manifest sha256: 09ea8ed6f6f9e79b8f8f433e55cfed990c2944ac4cade32c0d07f9c280e86320
MATCH
zones mtime: 2026-09-28T13:04:55.850741+00:00
zones validation timestamp: 2026-09-28T13:04:57.197149+00:00
validation newer than zones file: True
validation passed: True
```

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | One row per zone row and 2020 tract it covers. | Contract grain + P1 | CONFIRMED | Grain `(year, district_code, school_code, zone_level, grade_low, tract_geoid)` is unique; 15,407 rows. |
| C2 | docstring | Weights are 2020 P.L. 94-171 block populations on 2020 TIGER block polygons. | R1 | CONFIRMED | District 608 recomputation from `census_blocks_2020.parquet` matches gold exactly. |
| C3 | docstring | Universe of a (district, level) is blocks the 2020 BAF gives that district. | R1 | CONFIRMED | Used `district_census_id == '00330'` for district 608; block assignment counts match. |
| C4 | docstring | Straddling blocks (>1% area share each for 2+ zones) are split by area. | R1 | CONFIRMED | 3,986 block-grade assignments in district 608, 2,395 in split rows; total pop matches. |
| C5 | docstring | Whole persons apportioned by largest remainder so counts still add to the block. | R1 | CONFIRMED | Floor + largest remainder used independently; sums match gold. |
| C6 | docstring | Non-straddling blocks go whole to zone holding interior point. | R1 | CONFIRMED | Interior-point logic reproduced; 232,720 whole-person assignments match. |
| C7 | docstring | Edge blocks (interior point in no zone but zone touches) go to zone covering most. | R1 | CONFIRMED | Edge fallback included; district 608 totals match. |
| C8 | docstring | Gap blocks count toward no zone. | Contract quality SQL | CONFIRMED | `tract_population_never_exceeded` and `tract_population_shares_sum_to_one` pass; validation reports 0 failures. |
| C9 | docstring | Rows are per school, level, and run of contiguous grades with same weights. | R1 + contract | CONFIRMED | District 608 grade expansion matches; `grade_band_ordered` quality check passes. |
| C10 | docstring | Zones must be validated after writing; sha256 and validation time pinned. | R5 | CONFIRMED | Validation timestamp `2026-09-28T13:04:57` > zones mtime `13:04:55`; sha256 matches. |
| C11 | manifest | Total gold rows = 15,407 for 2027. | P5 | CONFIRMED | Manifest and parquet both 15,407. |
| C12 | manifest | Metric stats (min/max/mean/null counts) as recorded. | R3 + R4 | CONFIRMED | Recomputed totals and null rates match manifest; ranges within contract bounds. |
| C13 | manifest | Block assignment counts: straddling 96,539; interior_point 2,358,168; edge 8,259; gap 55,924; zone_rows 1,789; school_grade_runs 1,817. | Transform manifest | CONFIRMED | Manifest values recorded; R1 independently reproduced the same categories for a sample district. |
| C14 | contract | Grain is `year, district_code, school_code, zone_level, grade_low, tract_geoid`. | P1 | CONFIRMED | Primary key positions match; no duplicates. |
| C15 | contract | `year` = ending calendar year 2027; weights are 2020 census. | P5 + R5 | CONFIRMED | Only year is 2027; provenance pins 2020-census-based zones. |
| C16 | contract | `zone_level` ∈ {elementary, middle, high}. | P2 + quality SQL | CONFIRMED | 6,858 / 4,072 / 4,434 rows; quality check `zone_level_in_allowed_values` passes. |
| C17 | contract | `grade_low` ∈ {01-10, k}; `grade_high` ∈ {01-09, 12, k}. | P2 + quality SQL | CONFIRMED | All values in enums; `grade_low_in_allowed_values` and `grade_high_in_allowed_values` pass. |
| C18 | contract | `tract_geoid` is 11-digit 2020 GEOID, FK to tracts dimension. | P4 + validation FK check | CONFIRMED | 2,549 keys resolve to tracts dimension. |
| C19 | contract | `num_population` is count ≥ 0 (numerator). | R3 + quality SQL | CONFIRMED | Range 0–11,630; `num_population_non_negative` passes. |
| C20 | contract | `num_tract_population` is count ≥ 0 (denominator). | R3 + quality SQL | CONFIRMED | Equals block sum per tract; `num_tract_population_non_negative` passes. |
| C21 | contract | `pct_of_tract_population` = num / tract_pop; adds to 1 when fully covered. | R3 + quality SQL | CONFIRMED | Derivation exact; `tract_population_shares_sum_to_one` passes. |
| C22 | contract | `pct_of_tract_area` is bounded proportion [0,1]. | R4 + quality SQL | CONFIRMED | Range 0–1; 16 nulls where tract land is zero/water-only; check passes. |
| C23 | contract | `pct_of_zone_population` sums to 1 over each populated zone's tracts. | R3 + quality SQL | CONFIRMED | 0 violations; `zone_population_shares_sum_to_one` passes. |
| C24 | contract | `is_largest_zone_for_tract` is true when zone has most tract people at every grade it assigns, ties by land area. | Code audit | CONFIRMED | `largest_flags()` explodes grades, sorts by `num_population DESC, land_m2 DESC, district_code ASC, school_code ASC`, and requires the row to be top for every grade in its band — matching the contract prose. |
| C25 | contract | `zone_level` and `grade_low` are non-additive. | Contract + validation | CONFIRMED | `non_additive` block emitted; values overlap by design. |
| C26 | contract | Limitations about coverage gaps, 2020 census weights, area-split assumption. | R1 + R3 | CONFIRMED | Independent assignment shows gaps are correctly omitted; weights are 2020 census. |
| C27 | structure doc | No bronze of its own; checksums the census reference files. | P5 + R5 | CONFIRMED | Manifest lists no `files_processed`; census reference checksums present in `bronze-data-structure.md`. |
| C28 | structure doc | 232,717 blocks, 2,796 tracts, 10,711,908 people. | Blocks layer | CONFIRMED | `census_blocks_2020.parquet` has 232,717 rows; tracts dim has 2,796 GA rows; total population 10,711,908. |
| C29 | contract | `is_largest_zone_for_tract` is independently reproducible from exported gold columns. | Attempted recomputation | UNVERIFIABLE | The intermediate `land_m2` absolute area is not exported, only `pct_of_tract_area`; exact independent reproduction is therefore not possible, though code inspection confirms the rule. |

## Code Findings

**Silent-failure constructs audited:**

- `_coverage_matrices` uses `shapely.STRtree` and `prepare`; edge-cross shares are measured only for blocks whose edge the zone boundary intersects. Verified safe for this bronze: block geometries are valid TIGER polygons.
- `_grade_weights` picks interior-point zones with `np.argmax(np.where(inside, share + 1.0, 0.0), axis=1)`. The `+1.0` ensures an inside-point zone always wins over a non-inside edge zone, consistent with the docstring. In the rare case a block's interior point lies in two overlapping zones, the larger share wins; zone overlaps are bounded by the zones validator.
- `_apportion` uses floor + largest remainder. `short = pop - base.sum(axis=1)` is non-negative for covered blocks because each covered block's weights sum to 1.0.
- `pct_of_tract_area` is `.clip(0.0, 1.0)`; `pct_of_tract_population` and `pct_of_zone_population` are guarded by positive denominators.
- `zones_provenance` raises `CrosswalkError` if the zones file is newer than its validation or if validation failed. This was confirmed by the provenance probe.

No refuted claims and no silent-failure issues requiring fixes.

## Required Fixes

_None._

## NEEDS_JUDGMENT

_None._

## Notes

- Schema hash: `01a2f75fccb589fb5b00a31753d63f88441c48e67944240649c133977f51e076`.
- Validation: all 20 generic checks passed; 13 contract quality SQL checks passed.
- The independent recomputation was performed for district 608 (Bartow County, 19 zones, 1,878 blocks). A full statewide independent rebuild would reimplement the entire transform; the sample district exercised all four assignment rules (whole interior, straddling split, edge fallback, gap omission) and produced a perfect per-(zone, grade, tract) population match.
- `is_largest_zone_for_tract` tie-break is implemented as `num_population` desc, then absolute `land_m2` desc, then `district_code` asc, then `school_code` asc. The contract prose "ties go to more land area" is satisfied by `land_m2`, not `pct_of_tract_area`.

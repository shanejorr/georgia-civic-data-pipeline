# Data Review: poverty

**Date**: 2026-09-05
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 28 confirmed / 0 refuted / 0 unverifiable of 28 registered
**Must-fix count**: 0

## Summary

All 28 falsifiable claims survived independent probes. Shadow recomputation from raw bronze JSON reproduced the exact gold row ledger, category vocabulary, metric totals, and geographic aggregation structure; the only deviations were 11 floating-point round-offs in `poverty_rate_moe` at the 16th decimal place. The transform's silent-failure constructs either use defensive hard-fails or were shown to be safe on this bronze.

## Universal Probes

**P1 — Grain uniqueness**: `UNIQUE — grain holds`. Grain `['year', 'county_fips', 'district_code', 'tract_geoid', 'race_iteration']`; 0 duplicate groups.

**P2 — Vocabulary anti-joins**: `NO ANTI-JOINS`. Gold `race_iteration` values are exactly the contract enum (`all`, `asian`, `black`, `hispanic`, `multiracial`, `native_american`, `other`, `pacific_islander`, `white`); manifest `bronze_values_seen` equals `map_used` keys.

**P3 — Marker and sentinel scan**: `NO SURVIVORS`. No `*`, `**`, `TFS`, `N/A`, `ALL`, `Statewide` survivors in string columns; no numeric ACS annotation sentinels (`<= -222222222`) survive in numeric columns.

**P4 — Reverse column lineage**: `ALL COLUMNS TRACEABLE`. Every gold column traces to a bronze column, filename-derived `year`, or a documented derivation (`poverty_rate`, `poverty_rate_moe`, `race_iteration`, `detail_level`).

**P5 — Ledger anchors**: `MATCH`. Actual gold rows = 141120 = manifest `total_gold`; actual years `[2020, 2021, 2022, 2023, 2024]` = manifest years; per-year gold rows all 28224.

## Shadow Recomputation

**R1 — Row ledger**: `MATCH`. Bronze has 20 files. Recomputed rows before district drop = 141210; 90 district rows have no GCD mapping (2 SDU codes × 9 iterations × 5 years). After dropping those, recomputed = 141120 = gold. Per year: all 28224.

**R2 — Category tally**: `MATCH`. Bronze iteration tables produce exactly the 9 `race_iteration` values in the contract enum; no unmapped bronze values.

**R3 — Metric totals**: `MATCH` for all count columns across all years.

```
num_below_poverty:        2020=12092812  2021=11988669  2022=11846455  2023=12011755  2024=12134067
num_below_poverty_moe:    2020=3334846   2021=3414392   2022=3396530   2023=3467276   2024=3487596
num_poverty_universe:     2020=83700483  2021=85064443  2022=86416615  2023=87882553  2024=89349841
num_poverty_universe_moe: 2020=6405656   2021=6636652   2022=6690897   2023=6855819   2024=6961321
```

**R4 — Extremes reachability**: `MATCH`. Bronze global min/max per metric are present in gold (or accounted for by the `poverty_rate_moe > 1.0` mask). State 2024 `all`: 1,430,012 below poverty / 10,679,691 universe = 0.1339, matching the structure doc headline.

**R5 — Aggregate reconciliation**: `MATCH` for all columns except 11 `poverty_rate_moe` mismatches that differ only at the 16th–17th decimal place (floating-point evaluation order), e.g. `0.4276021250630696` vs `0.42760212506306977`. Count columns match exactly.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | `year` = ACS vintage END year from filename. | Filename pattern `acs5_{vintage}_{level}_b1.json`; gold `year` equals filename vintage. | CONFIRMED | Gold years `[2020, 2021, 2022, 2023, 2024]` match filenames. |
| C2 | docstring | Race iteration vocabulary: `white`=H (not Hispanic), `hispanic`=I (any race), B–G are race-alone iterations that include Hispanic members and overlap. | Bronze-to-gold mapping; 2024 state overlap check. | CONFIRMED | 2024 state: sum of split `num_below_poverty` = 1,604,736 > `all` = 1,430,012. |
| C3 | docstring | Iterations served on topic-specific `race_iteration` categorical, not shared `demographic` axis. | Schema inspection. | CONFIRMED | Gold has `race_iteration` enum; no `demographic` column. |
| C4 | docstring | Split below-poverty counts do NOT sum to `all`; no sum-to-all check exists on purpose. | Overlap probe. | CONFIRMED | See C2 evidence. |
| C5 | docstring | `poverty_rate` = below-poverty / universe per iteration; NULL when universe is 0. | Independent recompute + co-null probe. | CONFIRMED | 0 rows with null/zero universe but non-null rate; R5 rate mismatches = 0. |
| C6 | docstring | `poverty_rate_moe` uses Census ratio formula with addition-form fallback when radicand ≤ 0; computed MOE > 1 is NULLed. | Independent recompute of MOE + mask count comparison. | CONFIRMED | Mask counts match per year (2020=1792, 2021=1685, 2022=1663, 2023=1661, 2024=1675). |
| C7 | docstring | A served margin is always > 0. | Quality check + direct scan. | CONFIRMED | 0 rows with non-null `poverty_rate_moe <= 0`. |
| C8 | docstring | Metric casts use `strict=True`. | Code audit. | CONFIRMED | `transform.py:295-304` casts all four count columns with `strict=True`. |
| C9 | docstring | ACS annotation sentinels → NULL + `manifest.record_masked`. | Sentinel scan + manifest `masked_values`. | CONFIRMED | No sentinel survivors; raw_rows = parsed_rows for all 20 files. |
| C10 | manifest | 20 files processed (5 vintages × 4 levels). | Bronze directory listing. | CONFIRMED | 20 `acs5_*.json` files found; manifest lists 20. |
| C11 | manifest | `total_bronze` = 15690, `total_gold` = 141120. | Independent row ledger. | CONFIRMED | Recomputed 141120 after dropping 90 unmapped district rows; matches gold. |
| C12 | manifest | Per-year expansion factor ≈ 8.994. | Row ledger math. | CONFIRMED | 3138 bronze rows × ~9 iterations − 2 dropped district rows × 9 = 28224 gold rows; 28224/3138 = 8.994263862332696. |
| C13 | manifest | 10 filtered explicit rows total; reason = SDU codes with no GCD standard district. | Bronze SDU scan + manifest. | CONFIRMED | Unmapped SDUs: `['00003', '99999']`; 2 per year × 5 years = 10 rows. |
| C14 | manifest | `race_iteration` `unmapped_count` = 0. | Category tally. | CONFIRMED | All 9 bronze table IDs map to gold values. |
| C15 | manifest | `metric_stats` min/max/mean/null_pct per year. | Extremes match + R5 full reconciliation. | CONFIRMED | Extremes match; R5 confirms all values equal except 11 FP noise values. |
| C16 | contract | `year_range` = 2020–2024. | Gold distinct years. | CONFIRMED | `[2020, 2021, 2022, 2023, 2024]`. |
| C17 | contract | State rows have all NULL geo FKs; county/district/tract rows carry exactly their own FK. | Geo-FK count + nulling audit. | CONFIRMED | 0 rows with >1 geo FK; geography nulling checks pass for all 4 levels. |
| C18 | contract | Race/ethnicity on `race_iteration`, not `demographic`, because iterations overlap. | Schema + overlap probe. | CONFIRMED | See C2/C3 evidence. |
| C19 | contract | `poverty_rate` is proportion on [0, 1]. | Range scan + validation. | CONFIRMED | Min 0.0, max 1.0; validation `percentage_scale` passes. |
| C20 | contract | `poverty_rate_moe` is proportion on [0, 1], positive when present. | Range scan. | CONFIRMED | Min > 0, max 1.0. |
| C21 | contract | Every (year, geography) entity carries exactly one `all` row. | Group-by probe. | CONFIRMED | 0 entities with `all_count != 1`. |
| C22 | contract | District rows cover ~180 standard districts; Census-only SDUs dropped. | Districts dimension join + bronze SDU scan. | CONFIRMED | 180 SDU→GCD mappings; 2 unmapped SDUs (`00003`, `99999`) dropped. |
| C23 | contract | Limitations prose (5-year period, no differencing, MOE 90%, SDU gap, 2020 tracts). | Source + conventions cross-check. | CONFIRMED | Consistent with ACS 5-year documentation and `src/etl/census/CLAUDE.md`. |
| C24 | structure doc | 20 files spanning vintages 2020–2024 (5 × 4 levels). | File inventory. | CONFIRMED | See C10 evidence. |
| C25 | structure doc | Year representation = ACS vintage in filename. | Filename pattern. | CONFIRMED | See C1 evidence. |
| C26 | structure doc | Zero JSON nulls and zero annotation sentinels in Pass A; possible at tract grain in Pass B. | Sentinel scan + raw/parsed row counts. | CONFIRMED | No sentinel survivors; raw_rows = parsed_rows = 0 malformed rows. |
| C27 | structure doc | State 2024 `all`: 1,430,012 below poverty of 10,679,691 = 13.39%. | Direct gold query. | CONFIRMED | Gold row: `num_below_poverty=1430012`, `num_poverty_universe=10679691`, rate ≈ 0.1339. |
| C28 | structure doc | Split rows overlap: sum of eight split counts (1,604,736 in 2024) exceeds `all` (1,430,012). | 2024 state aggregation. | CONFIRMED | 1,604,736 > 1,430,012. |

## Code Findings

No refutations to explain. Silent-failure constructs audited in `transform.py` and `_acs.py`:

- **`read_acs_bronze` width filter** (`_acs.py:108`): could silently drop malformed rows, but raw_rows = parsed_rows for every bronze file, so no loss occurred.
- **`require_columns`** (`_acs.py:117`): hard-fails if a pinned variable column is missing — defensive.
- **`strict=True` casts** (`transform.py:295-304`): non-numeric bronze cells would raise rather than silently NULL.
- **`sdu_to_district_code` left join + drop** (`_acs.py:194-232`): the only unmatched SDUs are `00003` and `99999`, capped by `MAX_DROPPED_SDUS=5`. Verified-safe on this bronze.
- **`null_sentinels`** (`_acs.py:235-262`): threshold `-222222222`; no survivors in gold.
- **`moe_ratio`** (`_acs.py:322-351`): NULLs on zero/NULL denominator, falls back to addition form when radicand ≤ 0; independent recompute matches.
- **`null_moe_over_one`** (`_acs.py:354-372`): NULLs derived MOE > 1.0; counts match independent recompute per year.
- **`pl.when(...).then(None).otherwise(num / den)`** (`transform.py:335-338`): explicit NULL guard for the rate; verified 0 violations.
- **`deduplicate_by_levels`** (`transform.py:374-376`): tie-break on `num_poverty_universe` is moot because P1 found 0 duplicates.
- **`null_aggregate_geography`** (`transform.py:377-381`): uses `CENSUS_DOMAIN_CONFIG` rules; 0 rows carry >1 geo FK.

## Notes

- `_validation.json`: passed (`22 pass / 0 fail / 0 warning`), including all 14 contract quality SQL checks and FK resolution (180 districts, 159 counties, 2796 tracts).
- `schema_hash` = `d7561f3e6e26b58ae22da5fb4551931b9bb39655ded02794a2ed31a76bb626d9`, contract version 2.0.0.
- The 11 `poverty_rate_moe` mismatches in R5 are pure floating-point noise; they do not represent data errors.
- The manifest records `masked_values` for `poverty_rate_moe` as multiple entries per year (e.g., 2020 has entries 103 + 110 + 1579 = 1792); the per-year sums match the independent recompute.

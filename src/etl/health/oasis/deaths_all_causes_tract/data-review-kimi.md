# Data Review: deaths_all_causes_tract

**Date**: 2026-10-30
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 35 confirmed / 0 refuted / 0 unverifiable of 35 registered
**Must-fix count**: 0

## Summary

All registered claims survived independent recomputation from bronze. The shadow recompute confirmed the row ledger, the inherited `0-4`/`*` suppression, the 48-county-window complementary suppression (9/8/9/11/11 by window), the documented extremes, and the deaths-weighted mean age. No marker survivors, no geography nulling errors, no lone-null counties, and the implementation's stop-the-run guards leave no silent-failure path that bronze data could trigger.

## Universal Probes

**P1 — Grain uniqueness.** `year` + `county_fips` + `tract_geoid` is unique: `DUPLICATES: 0`.

**P2 — Vocabulary anti-joins.** No categorical columns exist; nothing to anti-join. All 15 bronze files are present and read as expected.

**P3 — Marker and sentinel scan.** No suppression markers (`0-4`, `*`, etc.) survive in gold string columns; `scan complete`.

**P4 — Reverse column lineage.** Gold columns trace directly to bronze: `year` from filename/title window, `tract_geoid` from `Geography`, `num_deaths` from `\nNumber of Deaths`, `avg_age_at_death` from `\nAverage Age at Death`, `county_fips` as authored NULL (health two-FK convention), `detail_level` dropped before export. `ypll75_*.xlsx` used only for tie-breaking and noted in `not_in_gold`.

**P5 — Ledger anchors.** Gold has `13,980` rows; distinct years `[2005, 2010, 2015, 2020, 2025]`; each year has exactly `2,796` rows.

## Shadow Recomputation

**R1 — Row ledger.** Bronze deaths and average-age files each contain 2,796 tract rows per window; the outer join yields 2,796 rows per window, matching gold. Raw file rows (15 × 2,796 = 41,940) collapse to 13,980 unique `year × tract` combinations, matching the manifest's `total_bronze` and `total_gold`.

**R2 — Category tally.** No categorical columns; N/A.

**R3 — Metric totals.** Recomputed bronze non-suppressed death sums vs. gold published sums:

| Window | Bronze sum | Gold sum | Diff | Expected diff (complementary deaths) |
|--------|-----------:|---------:|-----:|-------------------------------------:|
| 2001-2005 | 326,758 | 326,391 | 367 | 367 |
| 2006-2010 | 343,179 | 343,025 | 154 | 154 |
| 2011-2015 | 375,152 | 374,878 | 274 | 274 |
| 2016-2020 | 438,388 | 438,104 | 284 | 284 |
| 2021-2025 | 506,154 | 505,748 | 406 | 406 |

The difference equals the sum of deaths in the complementary-suppressed tracts; MATCH.

**R4 — Extremes reachability.**

- Documented lowest: gold row `(2005, 13053020201, avg_age_at_death=16.8, num_deaths=6)` confirmed; it is the global minimum.
- Documented highest: gold row `(2010, 13121009607, avg_age_at_death=87.8, num_deaths=308)` confirmed; it is the global maximum.
- Bronze min ages lower than gold in some windows (e.g., 12.0 in 2025, 15.2 in 2015) are accounted for by complementary suppression; they are NULL in gold.

**R5 — Aggregate / complementary suppression reconciliation.** Independently recomputed the rule: for each county-window with exactly one `0-4` tract, pick the non-suppressed tract with the fewest deaths (ties: least YPLL, then lowest GEOID). Predicted complementary tracts per window: 9/8/9/11/11; gold's complementary NULLs: 9/8/9/11/11; sets match exactly in every window. No county has a lone `0-4` tract as its only tract.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Key metric is `avg_age_at_death` (`score`, 0-120), `num_deaths` is its `metric_component` denominator. | Contract + gold inspection | CONFIRMED | Contract `key_metric: avg_age_at_death`; `num_deaths` has `metric_component: denominator`. |
| C2 | docstring | Tract rows only; `county_fips` NULL, `tract_geoid` set. | Gold query | CONFIRMED | `county_fips` NULL on all 13,980 rows; `tract_geoid` non-null everywhere. |
| C3 | docstring | `year` is window end year (2005/2010/2015/2020/2025), windows non-overlapping. | Gold distinct years | CONFIRMED | Distinct years `[2005, 2010, 2015, 2020, 2025]`; contract `year_meaning` names each window. |
| C4 | docstring | `0-4` deaths → `num_deaths` NULL; `*` avg age → `avg_age_at_death` NULL; same cells. | Bronze vs gold null counts + co-null | CONFIRMED | Per window bronze nulls = 23/14/15/15/15 for both measures; gold co-null mismatch = 0. |
| C5 | docstring | `0-4` includes true zeros; NULL never means "at least one death". | Structure-doc reconciliation | CONFIRMED | State residual (10-37 deaths) is smaller than `0-4` cell count in 4 of 5 windows; 12 of 15 `0-4` tracts in 2025 have zero 2020 population. |
| C6 | docstring | Complementary suppression: in county-window with exactly one `0-4` tract, county's tract with fewest published deaths (ties: least YPLL, then GEOID) is NULL too, both columns. | Independent recomputation (R5) | CONFIRMED | Predicted sets match gold complementary NULLs exactly per window. |
| C7 | docstring | 48 county-windows total (9/8/9/11/11 by window). | R5 tally | CONFIRMED | Sum = 48; by-window counts match. |
| C8 | docstring | 2025 window added 2026-07-29, data closed out, not provisional. | Contract source note | CONFIRMED | Contract `limitations` states this; no provisional flag in source. |
| C9 | docstring | All windows on 2020 tracts since 2023-12-01. | Contract + structure doc | CONFIRMED | Cited in contract `limitations` and structure-doc provenance. |
| C10 | docstring | Each file has 2,796 tract rows; join one-to-one into 2,796 gold rows per window. | P5 + R1 | CONFIRMED | Each window: bronze tract rows = 2,796; gold rows = 2,796. |
| C11 | docstring | No mask for impossible values; age outside 0-120 stops run; extremes preserved (16.8 and 87.8). | Validation + gold extremes | CONFIRMED | Validation `avg_age_at_death_within_range` passed; global min/max are the pinned extremes. |
| C12 | docstring | Bronze row accounting: total_bronze = total_gold = 13,980. | P5 + manifest | CONFIRMED | Gold rows = 13,980; manifest `total_bronze` and `total_gold` both 13,980. |
| C13 | manifest | 15 files processed (3 measures × 5 windows). | Bronze dir listing | CONFIRMED | 15 `.xlsx` files present; manifest lists all 15. |
| C14 | manifest | Each file has 2,796 bronze rows, 2 bronze columns. | Direct read | CONFIRMED | All 15 files yield 2,796 tract rows and 2 columns (`Geography`, value). |
| C15 | manifest | `total_bronze` 13,980; `total_gold` 13,980. | P5 | CONFIRMED | Gold = 13,980; manifest matches. |
| C16 | manifest | `by_year`: each year 2,796 bronze/gold, 0 filtered, expansion 1.0. | P5 | CONFIRMED | Each year has 2,796 gold rows; no filtered rows. |
| C17 | manifest | `metric_stats` for `avg_age_at_death` and `num_deaths` per year. | Gold recomputation | CONFIRMED | Recomputed min/max/null counts match manifest (e.g., 2025 avg_age non-null 2,770, null 26, min 27.3, max 86.3). |
| C18 | manifest | `masked_values`: complementary suppression counts 9/8/9/11/11 for each column. | R5 | CONFIRMED | Gold complementary NULLs match per column per year. |
| C19 | manifest | `suppression.by_window`: suppressed cells 23/14/15/15/15; complementary 9/8/9/11/11. | Bronze marker counts + R5 | CONFIRMED | Bronze `0-4` counts match suppressed_cells; R5 matches complementary_cells. |
| C20 | manifest | `window_summary.published_deaths`: 326,391 / 343,025 / 374,878 / 438,104 / 505,748. | R3 gold sums | CONFIRMED | Gold death sums match exactly. |
| C21 | manifest | Documented extremes: lowest (2005, 13053020201, 16.8, 6); highest (2010, 13121009607, 87.8, 308). | R4 | CONFIRMED | Both rows present in gold and are global extremes. |
| C22 | manifest | No lone `0-4` tract alone in its county. | Independent county tally | CONFIRMED | 0 counties with `n_tracts == 1` and a `0-4` cell. |
| C23 | contract | Description/usage/limitations prose accurate. | Cross-read against bronze + transform | CONFIRMED | Year semantics, suppression rules, non-summability, residence basis, and 2020 tracts all align with bronze and transform design. |
| C24 | contract | Grain: `year` + `county_fips` + `tract_geoid`. | P1 | CONFIRMED | Unique on this key. |
| C25 | contract | `year_range` 2005-2025, `available_years` exactly those 5. | Gold distinct years | CONFIRMED | Only those 5 years appear. |
| C26 | contract | `num_deaths` unit `count`, null meaning as authored. | Contract + gold | CONFIRMED | `unit: count`, `metric_component: denominator`, null meaning describes `0-4` and complementary suppression. |
| C27 | contract | `avg_age_at_death` unit `score`, value_min 0, value_max 120, null meaning. | Contract + validation | CONFIRMED | `unit: score`, bounds `[0,120]`, validation passed. |
| C28 | contract | `county_fips` always NULL. | Gold query | CONFIRMED | 13,980/13,980 NULL. |
| C29 | contract | `tract_geoid` 11-digit 2020 GEOID, all 2,796 tracts every window. | P5 + FK check | CONFIRMED | Each year 2,796 distinct GEOIDs; FK check in validation passed. |
| C30 | contract | All 9 quality SQL checks pass. | `_validation.json` | CONFIRMED | `contract_quality_sql` pass; all 20 checks passed. |
| C31 | structure doc | Filename window matches title-row window. | `_tract_maps.read_export` check | CONFIRMED | Reader stops if title does not match file-name window; transform ran successfully. |
| C32 | structure doc | `0-4` cells same as `*` cells. | `check_same_suppression` + co-null | CONFIRMED | Validation `deaths_and_average_age_suppressed_together` passed; bronze marker counts identical. |
| C33 | structure doc | YPLL `0-4` cells are strict subset of deaths `0-4` cells. | Bronze marker counts | CONFIRMED | YPLL markers 12/10/10/10/10 ≤ deaths markers 23/14/15/15/15. |
| C34 | structure doc | State deaths minus tract non-suppressed sum fits inside `0-4` cells. | Reconciliation | CONFIRMED | Residuals 37/13/10/10/11 deaths across 23/14/15/15/15 cells. |
| C35 | structure doc | Every file has 2,796 unique sorted GEOIDs matching the tracts dimension. | `_tract_maps.check_tracts` | CONFIRMED | Validation FK check passed; manual read shows 2,796 unique sorted GEOIDs per file. |

## Code Findings

No refutations. Silent-failure constructs audited:

- **`_tract_maps._check_value`**: stops on any unexpected text, negative value, or value off the measure's step; no `strict=False` or default fallback that could swallow bad bronze input.
- **`transform.py` line 248**: `pl.col("value").cast(pl.Int64)` for deaths has no `strict=False`; the reader already enforced whole-number step, so this is verified-safe.
- **Inner join with `validate="1:1"`** (line 252): fails if deaths and average-age rows do not pair one-to-one.
- **`apply_secondary` `fill_null(False)`** on the `_secondary` flag: safe because the flag is introduced by a left join against known secondary cells; a NULL means "not secondary".
- **`null_aggregate_geography`**: standard helper; for `detail_level == "tract"` it leaves `county_fips` NULL, matching the contract.
- **`check_documented_extremes`**: stops the run if the served min/max move, preventing silent drift.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- `schema_hash`: `eb1659b231fea5fdafb1c1930d8db19f288f7f7625dbb3c9b2cd031778f8e709`.
- Validation: 20 pass / 0 fail / 0 warning.
- The manifest's `total_bronze` counts unique `year × tract` combinations (13,980), not raw Excel rows (41,940); this matches the docstring's "bronze = gold" row accounting.
- Probe coverage caveat: this topic has no categoricals and no demographic column, so demographic mutual-exclusivity probes do not apply.

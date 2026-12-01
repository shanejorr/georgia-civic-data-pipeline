# Data Review: school_zone_population

**Date**: 2026-10-07
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The served values are correct. My own code, reading the bronze JSON, the crosswalk and the block-group dimension, reproduced every block-group zone's `num_population` and `num_population_moe` in both brackets exactly (1,556 of 1,556 zones, 4 columns, half-to-even rounding). It also reproduced every zone's `land_area_sq_mi` (1,945 of 1,945). Every whole-district zone carries its district's published B01001 figures (388 of 388, 5-17 margin included), and the Chattahoochee county zone carries county 13053's figures. Density equals population divided by land area on every served row (3,890 of 3,890, margins 3,595 of 3,595). The two Required Fixes are LOW and touch documentation only: the docstring overstates by 2 how many whole-area roll-ups equal the published figure, and the bronze doc misstates the district median. One LOW judgment call covers Webster, whose ACS district total appears to describe a smaller area than its zones. v1 parity: N/A, new topic with no v1 baseline.

## Manifest Verification

| column | entries | bronze seen | unmapped | status |
|---|---|---|---|---|
| age_bracket | 7 | 7 (B01001_001, _004, _005, _006, _028, _029, _030) | 0 | PASS |

Full map review (`age_bracket`). B01001 labels are pinned and checked against the groups JSON by `download.py` `CELL_LABELS`:

| bronze → gold | correct? |
|---|---|
| B01001_001 ("Estimate!!Total:") → all | YES (total row) |
| B01001_004 (Male, 5 to 9) → 5_17 | YES |
| B01001_005 (Male, 10 to 14) → 5_17 | YES |
| B01001_006 (Male, 15 to 17) → 5_17 | YES |
| B01001_028 (Female, 5 to 9) → 5_17 | YES |
| B01001_029 (Female, 10 to 14) → 5_17 | YES |
| B01001_030 (Female, 15 to 17) → 5_17 | YES |

- 2a: every cell the structure doc names was seen.
- 2c: `gold_values_produced` [5_17, all] equals the contract enum.
- 2d: `unmapped_count` is 0.
- `zone_level`, `estimate_source` and `zone_differs_by_grade` are not recodes; they come from the crosswalk or are derived.
- `zone_differs_by_grade`: I recomputed it from the crosswalk (do the block-group and 2020 population sets differ between grades?) and it matches 1,945 of 1,945 zones (16 true).
- `estimate_source`: every whole-area zone (389) is its district's only zone at every grade it serves. Every `block_groups` zone (1,556) shares some grade with another zone. This matches the imported rule; the only exception the manifest lists, 626/0206/high, has an extension and goes to the county.
- 2e Asian/PI: N/A, no demographic column (grep printed `NO_NHPI_LABEL_IN_BRONZE`, and the bronze holds no race data).
- 2f Mutual exclusivity: N/A for demographics. `age_bracket` is a declared subset hierarchy (`all` is the total, `has_total: true`), and `non_additive` covers it.

Row-count reconciliation:

| item | value |
|---|---|
| bronze rows | 7,446 block groups / 182 ACS districts / 159 counties (geographies, not gold rows; `row_ledger` note explains why there is no ledger) |
| zones in crosswalk | 1,945 (175 districts, 7,257 block groups, 139,190 rows) |
| gold rows (manifest `total_gold`) | 3,890 = 1,945 × 2 brackets |
| actual parquet rows | 3,890 (MATCH) |
| filtered | 0 |
| zones by source | block_groups 1,556 / school_district 388 (132 districts) / county 1 |

All three bronze files sum to 10,940,407 people (all ages) and 1,905,268 aged 5-17 (my sums agree with manifest `state_totals`). In no row does 5-17 exceed the total.

## Column Coverage

| bronze column | gold column | status |
|---|---|---|
| B01001_001E / M | num_population / num_population_moe (age_bracket = all) | MAPPED |
| B01001_004/005/006/028/029/030 E / M | num_population / num_population_moe (age_bracket = 5_17; cells summed, margins by root sum of squares with the zero-estimate rule) | MAPPED |
| state, county, tract, block group | (join key to crosswalk) | CORRECTLY EXCLUDED |
| school district (unified) | (joined to district_code via standard-district map; 00003 and 99999 unused) | CORRECTLY EXCLUDED |
| county (counties file) | (area_key for the county zone) | CORRECTLY EXCLUDED |
| NAME | — | CORRECTLY EXCLUDED (label) |
| (dimension × crosswalk) | land_area_sq_mi | MAPPED (derived) |
| (derived) | population_per_sq_mi (+ _moe) | MAPPED (derived) |
| (crosswalk) | district_code, school_code, zone_level | MAPPED |
| (derived) | estimate_source, zone_differs_by_grade | MAPPED. The Gold Schema Classification table in the structure doc omits these two, though its prose names `estimate_source`. Not a contradiction. |

Contract prose fidelity: I checked purpose, limitations, usage, null_semantics and every column description against the bronze doc and the data. No contradictions.
- "(295 zones)" for the controlled margin is right: 294 school_district all-ages rows plus 1 county row.
- "no rows for all ages and no rows for ages 5-17" withheld is right: 0 rows have margin > estimate.
- "no rows for all ages and 7 rows for ages 5-17 with a margin over half the estimate" is right: 7 rows (644/2061, 644/4059, 761/2569, 761/5562, and 752's three zones).
- The age_bracket description, the -555555555 annotation, "2027 = 2026-27" and "Land area ... Water is excluded" all hold.

## Value-Level Spot Checks

Independent recomputation in my scratch code, from bronze JSON plus the crosswalk plus `_dimensions/block_groups`:

| check | result |
|---|---|
| block-group zones `all` population | 1,556 / 1,556 exact (max unrounded diff 0.4999) |
| block-group zones `all` margin | 1,556 / 1,556 exact |
| block-group zones `5_17` population | 1,556 / 1,556 exact (a .5000 tie rounds half-to-even, as documented) |
| block-group zones `5_17` margin | 1,556 / 1,556 exact |
| land_area_sq_mi (all zones) | 1,945 / 1,945 exact after 0.001 rounding (max unrounded diff 0.0005) |
| whole-district zones vs published district | all 388 / 388; 5_17 388 / 388; all-ages margin 388 / 388 (294 NULL controlled); 5_17 margin 388 / 388 |
| density = round(pop / land, 1) | 3,890 / 3,890; margin 3,595 / 3,595 |

Extreme rows first:
- **Max population density.** 761/2062/elementary (Atlanta Public Schools), all = 22,722, land 2.002, density 11,349.7.
  - Bronze, e.g. "Block Group 1; Census Tract 12.03; Fulton County" B01001_001E=1467 M=733 (share 1.0); "Block Group 2; Census Tract 12.05" E=775 (share 0.3054); "Block Group 1; Census Tract 28.01" E=4087 (share 0.2504); ... 35 block groups.
  - My sum: 22,722.2, land 2.0025, so 22,722 / 2.002 = 11,349.7. MATCH.
- **Min land area.** 761/5066/elementary, land 0.455.
  - Bronze: "Block Group 2; Census Tract 55.01" E=1539 M=471 (share 0.9982); "Block Group 1; Census Tract 120" E=1800 M=834 (share 0.8525); "Block Group 1; Census Tract 55.01" E=1740 M=1326 (share 0.1719); plus 2 more.
  - Expected all = 3,420.35 and margin sqrt(Σ(w·M)²) = 882.4. Gold: 3,420 ± 882, density 7,516.5. MATCH.
- **Min population and min density.** 752/0104/elementary 5_17 (Webster, whole district).
  - Bronze district row "Webster County School District, Georgia": 004E=0 (M 14), 005E=0 (M 14), 006E=53 (M 44), 028E=82 (M 92), 029E=32 (M 52), 030E=9 (M 12).
  - Expected 176. The margin keeps the 44, 92, 52 and 12 terms plus only one zero-cell 14: sqrt(13,444) = 115.9 → 116. Counting both zeros would give 117, so the zero-estimate rule is applied.
  - Gold: 176 ± 116, density 176 / 209.61 = 0.8. MATCH.
- **Max land area.** 748/0195/high (Ware, whole district), land 899.24, all = 35,976 (published, margin NULL: controlled), density 40.0. MATCH.
- **Max population and max margin.** 761/4560/high (134,906) and 667/1814/high (± 6,184). Both are block-group zones inside the 1,556/1,556 exact match.
- **Min density margin.** Mitchell (701), all ages. Bronze "Mitchell County School District" B01001_001E=17625, M=16, giving 17,625 ± 16 on 508.079 sq mi. Density margin 16 / 508.079 = 0.03 → served 0.0. Correct at 0.1 precision (see Notes).

Ordinary and other traces:
- **Whole county.** 626/0206/high takes county 13053. Bronze "Chattahoochee County, Georgia": 001E=8887, 001M=-555555555; cells 162/158/43/103/213/48 = 727, margin sqrt(91²+79²+33²+67²+51²+34²) = 154.5.
  - Gold: all 8,887 with NULL margin; 5_17 727 ± 154; land 248.737. That land equals the 626 unified outline (59.565) plus the Fort Benning extension (189.172). MATCH.
- **4f suppression trace.** Bronze "Appling County School District" B01001_001M=-555555555 → gold 601 all-ages `num_population_moe` NULL and `population_per_sq_mi_moe` NULL, with 18,493 served. MATCH. Masked counts are 129 district rows and 157 county rows (my bronze count: 129 and 157). This matches manifest `masked_values` and `controlled_margins`.
- **4d aggregate reconciliation.** Zones are derived by weighted sums with no `.mean()` of a rate. The grade averaging in `zone_weights` divides summed shares by the school's grade count, as documented.
  - District totals: Dalton (772) grade 01 roll-up recomputed independently as 35,579.89 against published 34,538, raw gap +3.02%. The manifest says 35,580 / 34,538 / raw 0.0302.
  - Re-running `district_grade_gaps` read-only over the 736 tested grades (69 districts) gives a median |gap| of 0.00004 and a max of 0.0365 (Dalton).
  - All 389 whole-area zones' block-group roll-ups lie within the combined 90% margins of the published figures (94 all-ages rows with a published margin, 389 5_17 rows: 0 outside).
- **census_age_check.** I independently compared my published district figures with `census/population_by_age` 2024 gold: all 180 districts identical in both brackets. The unrounded 5-17 margins are also identical (max diff 0.0), so both topics use the same zero-estimate rule.
- **land_vs_polygon.** Recomputed independently from `zones.parquet` (largest per-grade summed `area_sq_mi`): median 0.9902, max 1.0578 (663/4052, Glynn), 157 zones above 1.0, all as in the manifest. The comment "its interior-point blocks hold 0.26 sq mi outside the line" checks out: the 196 blocks whose interior points fall in the polygon have 0.260 sq mi outside it (shapely, 2020 blocks layer).
- **Whole-district land.** Whole-district zones' land against the TIGER district land (`_geometries/school_district_boundaries`): median relative difference about 0.
  - Dalton's two whole-district middle zones are 11% below, because the zone omits unpopulated district land. That is fine: density is defined on the zone's own land.
- **Water-only block groups.** The 43 crosswalk rows with a NULL `pct_of_block_group_area` are all in the 4 water-only block groups (land 0), so no land is lost by `fill_null(0)`.
- **4c sentinel year attribution.** N/A. `year` (2027) comes from the crosswalk and the ACS vintage is in filenames only. No year-bearing strings are parsed (grep found only documentation literals).
- **4e dedup tie-break.** N/A: single era, no overlap. The dedup call is a no-op behind `assert_no_natural_key_collisions`, and grain uniqueness passes.

## Validation Cross-Read

`_validation.json`: passed. 20 pass, 0 fail, 0 warning; all 17 contract quality checks pass. `contract_parquet_schema`, `contract_quality_sql`, `grain_uniqueness` and `foreign_keys` all pass (175 districts, 1,907 schools resolve). Preconditions: FRESH (transform mtime 02:42:21Z < manifest 02:53:06Z ≤ validation 02:53:06Z); `read_loss` has no events.

`schema_hash`: a813c4d8d2df95baf656a317cd54f57182e6061e95be1e0af0abe5bd2f21f8b7

§4b masking audit:
- (a) `_acs.null_sentinels`. Recorded in the manifest's `masked_values` (B01001_001M 129 and 157, verified against bronze). Documented in the `num_population_moe` null_meaning (-555555555). Range guard: `num_population_moe_non_negative` and `margins_follow_estimates`.
- (b) `withhold_uncertain`. Recorded as manifest `withheld_uncertain` (0 and 0). Documented in the `num_population` null_meaning and in limitations. Guards: `served_estimates_exceed_margins` and `density_is_population_over_land` (NULL together). NULLs exactly the four columns; land is never withheld. Faithful to decision 3.
- No `_null_*` helpers in transform.py.

Settled decisions, implemented faithfully:
- (1) `key_metric: num_population`, exactly one.
- (2) Units `rate_per_area` (density and its margin) and `area` (land). The emitter and reader know both, and both get `>= 0` checks.
- (3) Withholding as above.
- (4) No column sets `metric_component`. `usage` states `SUM(num_population) / SUM(land_area_sq_mi)` at one zone_level and one age_bracket and says never to average density. `non_additive` covers zone_level, school_code and age_bracket for population, margin and land.

§15b coverage: the authored checks cover the topic's real invariants: 5-17 ≤ all; density equals population over land with NULLs aligned; one row per bracket; zone attributes equal across brackets; margin ≤ estimate; margin NULL only on controlled all-ages totals; published figures served whole. The land-vs-polygon and district-total invariants need other tables and are hard-failing run checks. No missing invariant found.

v1 parity output (verbatim):
```
DIFFERS from v1
  v1:  None
  now: b81895bb28819b16b5e379e02a3268c6a33152672dbf9ecb4e1a9abe1d389b3a
```
The key is absent from `docs/rebuild/v1-baseline.yaml`, so: N/A, no v1 baseline (new topic).

## Cross-Era Consistency

Single era (ACS 2020-2024, one gold year 2027), so there are no overlap years or era boundaries; 3d YoY continuity is N/A.

Cross-year NULL sweep: no column is about 100% NULL. `num_population_moe` and `population_per_sq_mi_moe` are 295/3,890 NULL, all of them controlled all-ages totals (294 school_district plus 1 county). Every other column is 0 NULL.

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| silent column drops | PASS | all 14 pinned variables are read (`require_columns`); `detail_level` is dropped by the export split, as the contract expects |
| era routing | N/A | one vintage, three geographies, each keyed by `ACS_KEYS` (district key drops the state, as intended) |
| filter logic | PASS | no rows filtered; the 00003 and 99999 ACS districts are excluded by the standard-district join and logged in the `acs_districts` note |
| normalization map completeness | PASS | age_bracket covers all 7 cells; bracket cells imported from `population_by_age` |
| `strict=False` casts | PASS | none; casts are `strict=True` |
| dedup keys and tie-break | PASS | no-op behind the collision guard |
| year extraction | PASS | year from the crosswalk (single year enforced by `load_crosswalk`) |
| §4b masks (Step 5b) | PASS | both masks recorded, documented and guarded |
| docstring figure (whole_area_check) | LOW | "equals the published figure for 294 of the 389" is 292 (Fix 1) |
| bronze doc statistic | LOW | district median 21,718 should be 21,398 (Fix 2) |

## Required Fixes

### Fix 1: Docstring overstates the whole-area roll-up equality count
- **Severity**: LOW
- **Issue**: The module docstring says "The all-ages roll-up equals the published figure for 294 of the 389". The data shows exact equality for 292 of the 389 zones (100 of 132 districts). The other two are close but not equal: Chattooga 627/1050/high, roll-up 23,006.8 vs published 23,003, and Tattnall 732/0194/high, 24,202.2 vs 24,208. The docstring is not served, so no data is wrong.
- **Evidence**: My roll-up for the 389 whole-area zones (which matches gold exactly for every block-group zone) gives `round(rollup) == published` 292 times. With |rel| ≤ 1e-4 it is still 292; it reaches 294 only at |rel| ≤ 5e-4. `rel rounded 4 == 0: 292`.
- **Location**: transform.py module docstring, "Method (whole districts and counties)", the paragraph about `whole_area_check`.
- **Suggested fix**: Change "294 of the 389" to "292 of the 389 (two more within 0.05%)". Optionally record the exact-equality count in `whole_area_check` so the prose can quote it.

### Fix 2: Bronze structure doc misstates the district median population
- **Severity**: LOW
- **Issue**: `bronze-data-structure.md`, Statistics table, gives "B01001_001E median / max ... districts 21,718 / 964,548". The true median over the file's 182 rows is 21,398, the mean of 21,078 and 21,718. 21,718 (McDuffie) is the upper middle value. Over the 180 standard districts the median is 22,286.5.
- **Evidence**: The sorted district totals around the middle are [20929, 21078, 21718, 22855], so `statistics.median` = 21398.0. All other figures in the table check out: block groups 1,340 / 7,292 with 14 zeros; counties 24,208 / 1,076,561; real-margin medians 430 / 79 (53 districts) / 222 (2 counties); 1,989 tract codes, 2,796 tracts, block group 0-6, 5 water-only block groups.
- **Location**: `data/bronze/education/school_zones/school_zone_population/bronze-data-structure.md`, Statistics table.
- **Suggested fix**: Replace 21,718 with 21,398 (or state "median of the 180 standard districts 22,287").

## NEEDS_JUDGMENT

### Judgment Call 1: Webster's published district total appears to describe a smaller area than its zones
- **Severity if confirmed**: LOW
- **Suspicion**: Webster's three whole-district zones (752/0104 elementary and middle, 752/0108 high) serve the ACS district figures: all ages 1,997 ± 345 and 5-17 176 ± 116. In the platform's own reference layer, though, district 05580 is the whole county.
  - TIGER 2025 district land is 209.48 sq mi against the county's 209.66.
  - Every Webster County 2020 block (2,348 people) carries `district_census_id` 05580, and 05580 contains no other block.
  - The zones' land is 209.61 sq mi.
  - The ACS county figure is 2,381 ± 222 and the zones' block-group roll-up is 2,296. The district and county rows share identical male 5-17 cells (0/0/53) but differ in female cells (82/32/9 against 154/69/9). That pattern suggests the ACS 2024 tabulated a smaller district area, perhaps a 2024 boundary that put part of the county in "Remainder of Georgia" 99999.
  - So for these 3 zones (6 rows), population and density sit about 13% (all ages) and 35% (5-17) below the zones' block-group estimate. Density, for example, is 9.5 instead of about 11 per sq mi.
- **Evidence available**:
  - Bronze lines: "Webster County School District, Georgia" B01001_001E=1997, M=345; "Webster County, Georgia" B01001_001E=2381, M=222.
  - Manifest `whole_area_check.largest_all_gaps` gives Webster +14.95% (2,296 vs 1,997).
  - 5-17 roll-up is 270 ± 109 against 176 ± 116 served (rel +0.534, the manifest max).
  - Both differences lie within the combined 90% margins.
  - The docstring explains Webster as "a district smaller than its county". The ACS numbers support that for the ACS vintage geography, but the platform's TIGER 2025 layer contradicts it.
- **Why uncertain**: I cannot check the TIGER 2024 boundary the ACS 2024 used. The differences are within sampling error. The whole-district rule comes from the approved `school_zone_income`, which serves Webster the same way.
- **Location**: `income.classify_zones` (imported), `area_estimates`.
- **If confirmed, suggested fix**: In both income and population, make Webster an exception that serves its block-group roll-up, or add a whole-area guard: when a district coterminous with one county in the reference layer has an ACS total different from the county's, fall back to block groups. At minimum, name Webster in the contract limitations as a case where the district figure's area differs from the zone.

## Notes

- schema_hash a813c4d8d2df95baf656a317cd54f57182e6061e95be1e0af0abe5bd2f21f8b7. Gold sha256 b81895bb28819b16b5e379e02a3268c6a33152672dbf9ecb4e1a9abe1d389b3a. Validation 20/0/0, 17/17 quality checks. Inputs: crosswalk sha256 b6659732… (validated 2026-10-04T15:30:57Z); block_groups dimension b18e23d8…; both match the bronze doc checksums.
- **Density margin of 0.0.** Four rows (Mitchell 701, all ages: 0111, 0197, 0198, 0282) carry `population_per_sq_mi_moe` = 0.0 because the published margin, 16, over 508.079 sq mi is 0.03. That is correct at the documented 0.1 precision, but a reader could take it for an exact figure. Optional: serve the density margin to 0.01, or add a sentence to the column description.
- Every number checked in the docstring is true of the data except the one in Fix 1:
  - 388 zones in 132 districts plus Chattahoochee 13053; p90 1.8%; Webster 2,296 vs 1,997 ± 345.
  - 736 tested grades, 69 districts, median 0, max +3.65% Dalton; Liberty grades 7-12 +17%.
  - 180 districts identical in census_age_check; land/polygon median 0.99, max 1.058, 157 over, Glynn 1.787 vs 1.689 with 0.26 sq mi outside.
  - 10 block groups with no 2020 people and 0 ACS people.
- The same holds for the contract's limitations and usage figures and for the "Zone population" section of `docs/school-attendance-zones.md`.
- The review wrote nothing to the repo, gold or bronze; recomputation code lives in the session scratchpad.

## Fixes applied (2026-10-07, after review)

- **Fix 1** applied: the docstring now says the all-ages roll-up equals the published figure for 292 of the 389 whole-area zones, two more within 0.05%.
- **Fix 2** applied: the bronze doc's district median is 21,398.
- **Judgment Call 1 (Webster)** resolved on evidence, no change: the crosswalk (current TIGER outlines) already puts a 0.05 sq mi piece of Webster County with 71 people (2020) in Stewart's district and in Stewart's elementary zone (0192, block group 133079602001, 6.3% of its people), and Webster's zones exclude it. The ACS 2024 geography agrees: Webster County minus Webster district equals Stewart district minus Stewart County in every B01001 cell (384 people; 0/0/0 male and 72/37/0 female 5-17). So each district's published figures describe exactly its zones' area; the 384 vs 71 gap is ACS sampling in a tiny area, within the margins. The `district_census_id` the review read on the 2020 blocks is the 2020 Block Assignment File's; the crosswalk assigns blocks by today's TIGER outlines and uses that file only where no standard district's outline holds a block. The docstring now explains this.
- Note on density margins of 0.0: the `population_per_sq_mi_moe` description now says a margin under 0.05 shows as 0.0.
- Also applied (Codex Fix 1): `zone_differs_by_grade` now also flags land differing between grades by at least 0.001 sq mi (3 more zones, 19 in all). No served number changed. Validation 20/0/0; gold sha256 cd80e585093430b74587cf43650cb2edb0efe1bd6f39067f9bd7f6525e866b3d.

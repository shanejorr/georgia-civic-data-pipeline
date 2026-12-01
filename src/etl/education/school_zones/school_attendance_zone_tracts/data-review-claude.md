# Data Review: school_attendance_zone_tracts

**Date**: 2026-09-28
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The crosswalk's arithmetic is right. Tract totals equal the P.L. 94-171 tract file for all 2,549 tracts. An independent recomputation (my own block mask, EPSG:5070 areas, rules and largest-remainder apportionment) of 10 (district, level) groups reproduced the exact set of (school, grade, tract) pairs in gold, with 99.3% of person counts identical and every difference but one at ±1-2 persons (rounding). The other difference was 10 persons, from a touch-only block covered in Fix 1.

Two defects need fixing:

- **Fix 1 (edge rule).** The rule for blocks whose interior point is in no zone ("edge" blocks) is documented as covering blocks that "run past today's district line". It also fires inside the district, so it fills deliberate zone gaps and withheld zones with whole blocks, including blocks a zone only touches. Examples: about 4,900 people in Clarke elementary and about 4,900 in Richmond middle.
- **Fix 2 (grade bands).** Two upstream zone grade bands are wrong, so the crosswalk publishes impossible grade runs: Juliette Low as an elementary zone for grades 06-12, and Pepperell Primary for grade 02.

v1 parity: N/A — no v1 baseline.

## Manifest Verification

| column | entries | bronze seen | unmapped | status |
|---|---|---|---|---|
| (none) | 0 | — | 0 | N/A |

`categorical_mappings` is empty, and that is correct. The topic has no bronze of its own and no recodes. `zone_level`, `grade_low` and `grade_high` pass through unchanged from the validated zones gold, and runs are cut from `GRADES`. Contract enums equal the gold values; the validator's `*_in_allowed_values` quality SQL passed. Step 2e (Asian/PI conflation) and 2f (mutual exclusivity) are **N/A: no demographic column**.

Row counts:

| year | bronze | filtered | gold (manifest) | gold (parquet) |
|---|---|---|---|---|
| 2027 | 0 (derived topic) | 0 | 15,407 | 15,407 |

- 1,789 zone rows become 1,817 (school, level, grade run) row-keys, which matches the manifest's `zone_rows: 1789` and `school_grade_runs: 1817`.
- Every zones (district, school, level) has gold rows, and gold has no (district, school, level) that is absent from the zones.
- 27 school-levels split into more than one run, all in 625 (11), 657 (10), 708 (4) and 687 (2). Each split traces to a zone set that differs by grade: Savannah's k-only Formey zone and 7-8 phase-in areas, Floyd's grade-centre bands, and the Oconee/Laurens K-2 + 3-5 pairs. Two of them are caused by wrong upstream bands (Fix 2).
- `read_loss` is absent (0 events).

## Column Coverage

| input | gold column | status |
|---|---|---|
| zones `year` | `year` | MAPPED (2027) |
| zones `district_code`, `school_code`, `zone_level` | same | MAPPED |
| zones `grade_low`/`grade_high` | `grade_low`/`grade_high` (per grade run) | MAPPED (runs; see Fix 2) |
| blocks `tract_geoid` | `tract_geoid` | MAPPED; all 2,549 keys resolve to the tracts dim |
| blocks `population` (P1_001N) | `num_population`, `num_tract_population` | MAPPED |
| blocks `land_area_m2` | `pct_of_tract_area` | MAPPED (derived) |
| derived | `pct_of_tract_population`, `pct_of_zone_population`, `is_largest_zone_for_tract` | recomputed from the stored columns: 0 mismatches (tolerance 1e-12) |
| zones provenance columns, geometry | — | CORRECTLY EXCLUDED (on the zones topic) |

Contract prose fidelity has one contradiction, handled in Fix 1. The `purpose` says "each 2020 block counts toward the zone holding its interior point", and `num_population` says "whole blocks by interior point, plus the zone's area-weighted part of blocks a zone line crosses". Neither mentions the edge rule, but edge blocks (8,259 block-grades in the manifest) count toward a zone that does **not** hold their interior point.

## Value-Level Spot Checks

**Extreme rows first**

- **Global max `num_population` row** (the same row holds the per-tract max 11,630): 636 (Columbia) / 0197 high 09-12, tract 13073030308.
  - Gold: `num_population` = `num_tract_population` = 11,630, share 1.0.
  - Point-in-polygon over the tract's 95 blocks: interior-point population in the zone = 11,630 of 11,630. The tracts dim `population_2020` = 11,630.
  - **MATCH.**
- **Min row** (`num_population` 0 in a populated tract, largest area share): 663 / 0198 elementary k-05, tract 13127000800.
  - Gold: 0 of 3,654 people, `pct_of_tract_area` 0.5554.
  - Recompute: 0 people by interior point, area-weighted land share 0.5552.
  - **MATCH** (a marsh portion of the tract).
- **Max `num_tract_population` 12,356** (tract 13073030403): block sum 12,356 = tracts dim 12,356. **MATCH.**
- **Tract totals, all tracts**:
  - Executed output: `{'gold_tracts': 2549, 'tracts_with_multiple_totals': 0, 'gold_ne_block_sum': 0, 'gold_ne_dim_pop2020': 0, 'block_state_total': 10711908, 'dim_state_total': 10711908}`.
  - The state total of 10,711,908 is Georgia's 2020 census count.
  - Block land vs gazetteer tract land: max relative difference 0.73%.

**Independent recomputation (10 district-levels)**

| district | level | (school, grade, tract) pairs | exact | ±1 | >1 | only mine / only gold | max area diff |
|---|---|---|---|---|---|---|---|
| 625 | elementary | 1,423 | 1,399 | 24 | 0 | 0 / 0 | 0.00008 |
| 625 | middle (7-8 phase-in) | 526 | 520 | 0 | 6 (±2) | 0 / 0 | 0.0001 |
| 626 | elementary (outline) | 6 | 6 | 0 | 0 | 0 / 0 | 0 |
| 629 | elementary (partial) | 552 | 552 | 0 | 0 | 0 / 0 | 0.000002 |
| 657 | elementary / middle (grade centres) | 227 / 105 | all | 0 | 0 | 0 / 0 | 0.00001 |
| 660 | high | 1,096 | 1,096 | 0 | 0 | 0 / 0 | 0.0023 |
| 667 | elementary (80 zones) | 3,462 | 3,432 | 24 | 6 (10) | 0 / 0 | 0.0063 |
| 708 | elementary (K-2/3-5 pairs) | 168 | 168 | 0 | 0 | 0 / 0 | 0.00001 |
| 721 | middle (withheld zone) | 240 | 240 | 0 | 0 | 0 / 0 | 0.00001 |

- The ±1/±2 differences are largest-remainder ties, caused by area ratios in lon/lat (the transform) vs EPSG:5070 (mine).
- The 10-person difference (667/5056, tract 13135050315) is block 131350503152011: 10 people, 5056's share 9.7e-14, interior point inside Fulton (660) zone 0207. The transform gives it to 5056 as an "edge" block; I left it as a gap. See Fix 1.

**Ordinary traces**

- 667/1205 elementary, tract 13135050617: gold 9,207 = recompute 9,207 = P.L. total 9,207. Area share 0.947218 in both.
- 625/0199 middle 07-08, tract 13051010811: gold 6,914 of 7,026 (0.984059) = recompute 6,914. This confirms that the phase-in 7-8 zone and the 06-08 zone are combined for grades 07-08.
- 626/0101 elementary (district outline), tract 13053020100: 2,578 = 2,578, area 0.997769 in both.

**4c/4d/4e/4f:**

- 4c: N/A. `year` is a single constant (2027), not parsed from strings.
- 4d: N/A. No derived district/state rows; every row is a school row.
- 4e: N/A. No dedup and no overlapping eras.
- 4f: N/A. No suppression. `pct_of_tract_population` is NULL on exactly the 43 rows whose tract has 0 population, and `pct_of_tract_area` on the 16 zero-land rows, as the contract's `null_meaning` states.

## Validation Cross-Read

- `_validation.json`: passed, 20 pass / 0 fail / 0 warning, generated 2026-09-28T13:13:00Z. `contract_parquet_schema`, `contract_quality_sql` (13), `grain_uniqueness` and `foreign_keys` all pass: districts 150, schools 1,747, tracts 2,549. Artifacts are FRESH.
- `schema_hash`: `01a2f75fccb589fb5b00a31753d63f88441c48e67944240649c133977f51e076`.
- Zones pinned: sha256 `09ea8ed6…6320`, validated 2026-09-28T13:04:57Z.
- **§4b masking audit:** no `_null_*` helpers and no masks. N/A.
- **§15b coverage:** the authored checks are the right invariants: tract shares sum to 1 where fully covered, tract never over-assigned, zone shares sum to 1, grade order. My executed results:
  - 32,303 (tract, level, grade) groups; 0 with `num_population` above the tract total.
  - `pct_of_tract_population` = `num_population` / `num_tract_population` on every row.
  - Area shares never sum above 1 (max 1.0000000000000002).

  The checks have a blind spot. "Never exceeded" cannot see same-grade zone overlaps, because the straddle rule splits a block that two zones both fully cover by area (Judgment Call 1). It also cannot see gap filling (Fix 1). A manifest counter plus a gate would close both gaps (see the suggested fixes).
- **v1 parity:** `N/A — no v1 baseline` (new topic).

## Cross-Era Consistency

Single year (2027), single era: N/A. Cross-column NULL sweep: no column is entirely NULL. The only NULLs are the 43 + 16 explained above.

District-boundary tracts: 203 tracts span two or more districts. 2,516 (tract, level, grade) groups mix districts; 2,199 of them add exactly to the tract total and none exceed it. Each district's universe is its own 2020 block-assignment blocks, so no block is counted by two districts.

The 247 tracts without rows (925,415 people) are all in the 30 `not_available` districts or in unzoned levels. No `not_available` district has rows. Every zoned district appears in gold.

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| Silent column drops | PASS | all 13 contract columns present and populated as expected |
| Era routing | N/A | single input vintage |
| Filter logic | PASS | none; gap blocks are counted in the manifest (55,924 block-grades) |
| Normalization map completeness | N/A | no recodes |
| `strict=False` casts | PASS | none |
| Dedup keys / tie-break | N/A | none; grain unique by construction (validator passes) |
| Year extraction | PASS | constant `YEAR` from the zones transform |
| Edge-block rule (`_grade_weights`) | FLAG → Fix 1 | assigns in-district gap blocks and touch-only blocks whole to a zone |
| Straddle normalization | FLAG (in Fix 1) | shares are renormalised over candidate zones, so a straddling block's gap part is also assigned: about 420 people in 625 elementary, 390 in 629 elementary |
| Same-grade overlaps become 50/50 splits | JUDGMENT 1 | see below |
| Area in lon/lat degrees | PASS | matches the EPSG:5070 recompute to ±1-2 persons; area share within 0.0063 |
| Staleness guard | PASS | refuses zones written after their validation; pins the sha256 |

## Required Fixes

### Fix 1: The edge rule fills in-district zone gaps and assigns touch-only blocks
- **Severity**: HIGH
- **Issue**: `_grade_weights` gives a block whose interior point is in no zone, and which fewer than two zones cover by more than 1%, whole to the zone with the largest share. That share only has to be greater than 0. The documented purpose is 2020 blocks that "run past today's district line". The code never checks where the interior point is, so the rule also fires for:
  - (a) blocks whose interior point lies **inside** the district in a deliberate gap. These are Clarke's placement areas "left as gaps rather than single-school zones", Richmond's withheld Langford-Tutt MS zone and Dougherty's former Morningside zone. Filling them contradicts the zones' "Gaps are never filled" rule.
  - (b) blocks a zone only **touches**, with a numerical share around 1e-13.

  These people are counted in the wrong school's `num_population` and `pct_of_tract_population`, and they can flip `is_largest_zone_for_tract`.
- **Evidence** (all executed):
  - **721 middle:**
    - Executed line: `edge blocks 68 edge pop 4881 edge pt inside district 68 4881`, split by the edge zone's share as `<1% 1957, 1-50% 2146, >=50% 778`.
    - The crosswalk's middle coverage is 77.1% of district population; the zones' `_coverage` interior-point figure is 74.8%.
    - Tract 13245001604 shows 0398 holding 3,422 of 3,431 (0.997377). That includes blocks 132450016042002 (721 people, 0398 share 0.129) and 132450016044009 (319 people, share 0.144), whose interior points are in the withheld zone.
  - **629 elementary:**
    - Executed line: `edge pt inside district 37 4899`, split by share as `<1% 3182, 1-50% 1717`.
    - Block 130591303003003 (1,014 people) goes whole to 5056 at share **0.001**. It is 70% of the gold row 629/5056/tract 13059130300: `num_population` 1,439 of 5,532, share 0.260123, `is_largest_zone_for_tract` true.
    - Crosswalk coverage is 94.6% vs 90.4% by interior point.
  - **Other partial districts:** 647 elementary shows +1.3 pp vs interior-point coverage, 631 elementary +0.8 pp.
  - **667 elementary:** block 131350503152011 (10 people) goes to Gwinnett 5056 with share `9.742208262484983e-14`. Its interior point is outside Gwinnett's outline, inside Fulton zones 660/0207 (elementary), 0603 and 4062.
- **Location**: `_grade_weights` (the `edge` mask) and `_coverage_matrices` in `transform.py`. Contract prose: `emit_contract` (`description`, `num_population` description).
- **Suggested fix**:
  - Apply the edge rule only when the block's interior point lies **outside** the level's container (`ref.container(district, level)`, for which you need the interior points and the container in `district_level_rows`), **and** the zone covers at least `STRADDLE_MIN_SHARE` of the block. Every other point-less block is a gap.
  - Optionally, give a straddling block only the covered part of its population, leaving the uncovered remainder as a gap when the interior point is inside the district. Or keep the renormalisation and document it.
  - Record in the manifest the edge blocks whose interior point is inside the district. Fail if that count is above zero, so the rule cannot drift back.
  - Update `description` and the `num_population` description to name the edge rule, and bring `docs/school-attendance-zones.md` in line. Its crosswalk section also still says "the build fails if its weights differ across them", which is stale: runs now split.
  - Re-run the transform and confirm that crosswalk coverage per partial (district, level) is back near the `_coverage` interior-point figures: 629 elementary about 90.4%, 721 middle about 74.8%.

### Fix 2: Wrong upstream grade bands publish impossible grade runs (625/0514, 657/4054)
- **Severity**: MEDIUM
- **Issue**: Zone grades come from each school's NCES span when the source gives none, and two of those spans are wrong:
  - 625/0514 (School of Humanities at Juliette Gordon Low, an elementary school) has an elementary zone for **k-12**. The crosswalk emits an elementary run 06-12 for it, which counts 23,934 people as zoned to an elementary school for grades 06-12, on top of their middle/high zones.
  - 657/4054 Pepperell Primary has a zone for k-02, but the school stops at grade 01. Pepperell Elementary (0199, 02-04) covers the same 282.7 km² at grade 02. The straddle rule therefore splits every grade-02 block 50/50: 0199 gets 9,727 and 4054 gets 9,540, where all of them belong to 0199.
- **Evidence**:
  - CCD bronze for 625-0514: `"lowest_grade_offered": -1, "highest_grade_offered": 12`. GOSA fall enrollment (`enrollment_by_grade`, year 2026) for 625/0514: grades 01-05 are 116/118/139/121/128 and grades 06-12 are all 0.
  - 657 fall 2026 enrollment: 4054 has k 176, 01 189, **02 0**; 0199 has 02 165, 03 183, 04 192.
  - Zones overlap: `657 elementary 0199 02-04 × 4054 k-02, common 02, 282.705 km², 100% of smaller`.
  - Gold runs: 4054 `k-01` and `02-02`, 0199 `02-02` and `03-04`. Tract 13115001800 at grade 02: 0199 has 2,156 and 4054 has 2,102 of 4,709.
- **Location**: upstream in `school_attendance_zones/sources.yaml` `grade_corrections`, the same mechanism already used for Dalton's Hammond Creek MS. Not `transform.py` for this topic.
- **Suggested fix**:
  - Add `grade_corrections` for 625/0514 (pk-05) and 657/4054 (pk-01).
  - Re-run the zones transform, then this transform (it refuses stale zones).
  - Confirm that 0514's 06-12 run and 4054's 02 run disappear, and that 0199 holds all grade-02 people.
  - Screening the crosswalk runs against GOSA fall 2026 enrollment by grade also flags 705 (Murray, k-06 zones with no 6th graders in 2025-26), 727 (Stephens, k-05 zones over grade-centre enrollment), 605/0303 and 786/0103. They may be 2026-27 reorganisations. They are for the zones review to confirm or correct, not changes to this transform.

## NEEDS_JUDGMENT

### Judgment Call 1: The straddle rule turns same-grade zone overlaps into silent 50/50 splits
- **Severity if confirmed**: MEDIUM
- **Suspicion**: When two zones at one level and grade both cover the whole block, both clear 1%, so the block is "straddling" and split by area, 50/50. The transform's comment assumes overlaps are small ("<= 0.1% of a district"). The invariant `tract_population_never_exceeded` cannot detect overlaps because the split always adds to the block.
- **Evidence available**: a geometry scan found 362 same-district, same-level, same-grade zone pairs overlapping by more than 0.1 ha. The larger ones:
  - 657 0199 × 4054, 282.7 km² (Fix 2);
  - **631 5052 Edmonds ES × 5054 Huie ES, 10.2 km², 74% of the smaller**, both real K-5 schools;
  - 647 0102 × 0299, 2.9 km²;
  - 625 0199 07-08 (phase-in) × 0211 06-08, 0.47 km²: the phase-in area should override, not split.

  Most of the rest are thin (under 1% of the smaller zone).
- **Why uncertain**: the overlaps belong to the zones topic, which has its own validator. The crosswalk may reasonably take the zones as given.
- **Location**: `_grade_weights` (straddle branch); zones `validate.py`.
- **If confirmed, suggested fix**: in the manifest, count blocks where two or more zones each cover at least 50% (true overlap, not a line crossing), with their population. Fail above a small threshold, or route the case back to the zones review, so an overlap like Clayton's cannot publish as a 50/50 split.

### Judgment Call 2: Cross-level double assignment for one grade
- **Severity if confirmed**: LOW
- **Suspicion**: per grade, a person can be assigned at two levels:
  - Bloomingdale 4052's elementary zone is k-06 while the middle-level zones also cover grade 06.
  - Floyd's grade-5/grade-8 level boundaries overlap at zone edges.
- **Evidence available**: per (tract, grade), summed across levels: 625 has 12-17 over-assigned tracts at each of grades 06-12 (mostly Fix 2's 0514). 657 has 2 at grade 05 and 1 at grade 08. Example: tract 13115000202 at grade 05 has elementary 0402 3,956 + middle 0203 115, against a total of 3,956.
- **Why uncertain**: the contract declares `zone_level` non-additive, and the checks are per level by design. The Bloomingdale overlap may be how the source models the 2026-27 6th grade.
- **Location**: zones registry (625 sets 6/7); the edge rule contributes at Floyd.
- **If confirmed, suggested fix**: after Fixes 1-2, re-measure. If Bloomingdale remains, decide in the zones registry which level owns grade 06 in the K-6 area.

### Judgment Call 3: `is_largest_zone_for_tract` "at every grade" leaves tracts with no largest zone
- **Severity if confirmed**: LOW
- **Suspicion**: 35 of 32,303 (tract, level, grade) groups have no true flag. Example: 657/0103 middle 06-07 is the only middle zone in its tract at grade 06, but loses at grade 07. Separately, 25 true flags sit on rows holding 0 people of a populated tract, where the only zone at that level and grade holds nobody.
- **Evidence available**: executed `n_true dist: [{0: 35}, {1: 32268}]`. The true row is always the max-population row where one exists (0 violations).
- **Why uncertain**: the contract states the "every grade" semantics exactly, so this is documented behaviour. A consumer filtering `is_largest_zone_for_tract = true` would drop those tracts at those grades.
- **Location**: `largest_flags`.
- **If confirmed, suggested fix**: flag per run rather than per zone across all its grades, or require `num_population > 0`. Say so in the description.

## Notes

- **Contract and freshness:** `schema_hash` is `01a2f75fccb589fb5b00a31753d63f88441c48e67944240649c133977f51e076`. Transform mtime 13:11:50Z; manifest 13:13:00Z; validation 13:13:00Z (FRESH, passed 20/0/0).
- **Manifest block assignment** (block × grade): straddling 96,539; interior point 2,358,168; edge 8,259; gap 55,924.
- **Out of scope for this review:** the 2020 blocks vs 2025 TIGER line mismatch. It legitimately makes crosswalk coverage exceed the zones' interior-point coverage in complete districts: 765 +2.5 pp, 622 +0.9 pp, 611 +0.9 pp. Those are real "past today's line" edge blocks, which Fix 1 keeps.
- **Docs:** `docs/school-attendance-zones.md` ("One row per zone row", "the build fails if its weights differ across them") predates run splitting. Update it with Fix 1 (docs are not gold, so no separate fix is filed).
- **Scratch work:** the review used a scratch copy of the block layer loaded once per process. No repo file other than this report was written.

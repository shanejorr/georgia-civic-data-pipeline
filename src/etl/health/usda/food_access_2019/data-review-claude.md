# Data Review: food_access_2019

**Date**: 2026-10-28
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The gold is accurate. I rebuilt all 1,120 rows straight from the bronze zip with my own code, outside the transform: every count and population matches exactly, and every share matches to within 1e-12. I also checked the main design choice (ERS's literal `NULL` tract counts summed as 0) against ERS's own 2019 county roll-up in the Food Environment Atlas. All 159 counties agree to within 3.66 people and 0.021 percentage points. Dropping the `NULL` tracts instead would put county shares up to 60.4 points off, and 4 counties would have no tracts left. There is one LOW required fix: a few null-meaning and wording lines in the served contract text don't match bronze. There is one LOW judgment call about how the Chattahoochee caution is framed. v1 parity: N/A (health has no v1 baseline).

## Manifest Verification

Preconditions: FRESH (transform mtime 2026-10-28T07:20:36Z <= manifest 07:20:44Z <= validation 07:27:16Z). `_validation.json` `passed: true`. read_loss: 0 events. My own read of the zip member gives 72,531 rows from 72,532 lines (header + rows), 0 empty cells and 4,330,227 literal `NULL` cells nationally.

| Column | Entries | Bronze seen | Unmapped | Status |
|--------|--------:|------------:|---------:|--------|
| county_fips | 159 | 159 | 0 | PASS |
| distance_threshold | 7 | 7 | 0 | PASS |

**county_fips (159 entries: ERS `County` name -> FIPS).** Checked independently against `data/gold/_dimensions/counties.parquet`. All 159 entries satisfy `dim.county_name + " County" == bronze name` (0 bad, 159 distinct FIPS, dimension 159 rows). Hard cases are correct: `DeKalb County -> 13089`, `McDuffie County -> 13189`, `McIntosh County -> 13191`, `Ben Hill County -> 13017`, `Jeff Davis County -> 13161`. The FIPS comes from the tract GEOID prefix, and the name only cross-checks it, so the map is right by construction.

**distance_threshold (7 entries), each checked against the `VariableLookup.csv` long name:**

| Bronze | Lookup long name | Gold | Correct? |
|--------|------------------|------|----------|
| LAPOP1_10 | "Low access, population at 1 mile for urban areas and 10 miles for rural areas, number" | 1_mile_urban_10_miles_rural | YES |
| LAPOP05_10 | "... at 1/2 mile for urban areas and 10 miles for rural areas, number" | half_mile_urban_10_miles_rural | YES |
| LAPOP1_20 | "... at 1 mile for urban areas and 20 miles for rural areas, number" | 1_mile_urban_20_miles_rural | YES |
| lapophalf | "Low access, population at 1/2 mile, number" | all_tracts_half_mile | YES |
| lapop1 | "Low access, population at 1 mile, number" | all_tracts_1_mile | YES |
| lapop10 | "Low access, population at 10 miles, number" | all_tracts_10_miles | YES |
| lapop20 | "Low access, population at 20 miles, number" | all_tracts_20_miles | YES |

- 2a Completeness: the structure doc lists 159 county names and the 7 count columns. All of them appear in `bronze_values_seen`. PASS.
- 2c Contract cross-check: the set of contract enum values equals `gold_values_produced` (7 = 7). Enum order puts `1_mile_urban_10_miles_rural` first, and the registry keeps enum order (`registry.py` `valid_values=tuple(enum)`). So the Data Explorer's `pickDefault` (first value) and MCP's `recommended_query` default to USDA's main definition. PASS.
- 2d Unmapped: 0 / 0. PASS.
- 2e Asian/PI conflation: N/A. There is no `demographic` column (the script printed `False`), and the subgroups are not served.
- 2f Demographic mutual exclusivity: N/A (no demographic column).

**Row counts**

| Stage | Rows |
|-------|-----:|
| Bronze (national file) | 72,531 |
| Filtered `state_not_georgia` (explicit) | 70,574 |
| Georgia 2010 tracts | 1,957 |
| Gold (159 counties + 1 state) x 7 thresholds | 1,120 |
| Actual parquet rows (`counties.parquet` + `states.parquet`) | 1,120 (= manifest `total_gold`) |

The manifest's `filtered` 71,411 is bronze − gold. It includes the 1,957 → 160 tract-to-place aggregation, which the `tract_aggregation` note records. The 72,531 − 70,574 = 1,957 Georgia tracts match the structure doc. Only one year (2019) is expected, and it is present.

## Column Coverage

| Bronze column | Gold column | Status |
|---------------|-------------|--------|
| CensusTract | county_fips (first 5 digits of the 11-digit GEOID) | MAPPED |
| State | — (Georgia filter only) | CORRECTLY EXCLUDED |
| County | — (cross-check of the FIPS against the dimension) | CORRECTLY EXCLUDED |
| (threshold in field name) | distance_threshold | MAPPED |
| LAPOP1_10, LAPOP05_10, LAPOP1_20, lapophalf, lapop1, lapop10, lapop20 | num_population_low_access | MAPPED |
| Pop2010 | num_population | MAPPED |
| (derived) | pct_population_low_access | MAPPED (our calculation) |
| la{lowi,kids,seniors,white,black,asian,nhopi,aian,omultir,hisp}*, LALOWI* | — | CORRECTLY EXCLUDED (structure doc marks them "fact_metric (optional)"; the transform's decision 5 leaves them out, and `limitations` says they are not served) |
| *share | — | CORRECTLY EXCLUDED (recomputed from counts) |
| la{hunv,snap}*, TractHUNV, TractSNAP, OHU2010 | — | CORRECTLY EXCLUDED (households) |
| LILATracts_*, LA*, LATracts*, HUNVFlag, LowIncomeTracts | — | CORRECTLY EXCLUDED (tract flags; the LA* flags are read for the NULL evidence only) |
| Urban, PovertyRate, MedianFamilyIncome, GroupQuartersFlag, NUMGQTRS, PCTGQTRS | — | CORRECTLY EXCLUDED (context; Urban, NUMGQTRS and GroupQuartersFlag are read for checks and documented figures only) |
| Tract* subgroup totals | — | CORRECTLY EXCLUDED (only needed with subgroup counts) |

Every gold column traces to bronze, and none is invented. `tract_geoid` is always NULL by design (2010 tracts), which the contract states and a quality check enforces.

**Contract prose fidelity** (checked against `bronze-data-structure.md` and the reference-guide snapshot). Year coverage, the percentage scale (0-1 proportion; the bronze `*share` columns are 0-100 and are not read), the absence of suppression, the demographic convention (none served) and the `not_in_gold` claims all agree with bronze. Two wording contradictions are folded into Fix 1. The rest is verified:
- year_meaning: the guide says the store list comes from "merging the 2019 STARS ... directory of stores authorized to accept SNAP benefits and the 2019 Trade Dimensions TDLinx directory" and "Population data are from the 2010 Census". Income comes from "the 2014-18 American Community Survey". ReadMe.csv says "Initial release: April 2021". All of this matches `year_meaning`, which says the figures rest on the 2010 Census population (the requirement is met).
- The rural definition in the guide reads: "A census tract is considered rural if the population-weighted centroid of that tract is in an area with a population of less than 2,500". The contract's paraphrase is equivalent.
- The limitations say SRAM is not comparable ("Not comparable with USDA's 2025 SNAP-authorized Retailer Access Map (SRAM) ... never splice the two or read a trend between them"). The requirement is met.
- "our calculation" appears in both `limitations` and `usage`. The requirement is met.
- The group-quarters figures match bronze: `NUMGQTRS` sums to 253,199 over the Georgia tracts, and `GroupQuartersFlag` = 1 on 10 tracts. The guide says "Tracts in which 67 percent of individuals or more live in group quarters are highlighted".
- "the 2010 tracts it leaves out have no residents": `Pop2010` over the 1,957 tracts sums to 9,687,653, Georgia's 2010 Census count. That settles the structure doc's "unverified" note.

## Value-Level Spot Checks

My independent full rebuild (scratch script, reading the zip with `zipfile` + polars, `NULL` → 0, grouping by GEOID prefix) matched gold on all 1,120 rows: **0 count/population mismatches, 0 share mismatches (>1e-12)**. The traces below quote bronze.

**Extremes first**

| Trace | Bronze (Food Access Research Atlas.csv) | Expected | Gold | Verdict |
|-------|------------------------------------------|----------|------|---------|
| Global max `num_population` / `num_population_low_access` (state row) | sum of 1,957 GA tracts: Pop2010 9,687,653; lapophalf 8,002,291 | state row = sums | 9,687,653; all_tracts_half_mile 8,002,291 (0.82603) | MATCH |
| Global min `num_population` (Taliaferro 13265) | `13265010200, Taliaferro County, Urban 0, Pop2010 1717, LAPOP1_10 1569, LAPOP05_10 1569, LAPOP1_20 NULL, lapophalf 1717, lapop1 1717, lapop10 1569, lapop20 NULL` (only tract) | 1717; main 1569; 1/20 → 0; half and 1 mile → 1717 | 1717; 1569 (0.913803); 0; 1717 (1.0) | MATCH |
| Max share = 1.0 (Chattahoochee 13053, all_tracts_1_mile) | 5 tracts with lapop1 2961 + 4042 + 1141 + 2919 + 204 = 11,267 = Pop2010 sum | 11267/11267 | 11267 / 11267 = 1.0 | MATCH |
| Highest main share (Chattahoochee 13053) | LAPOP1_10: 2900 (rural) + 4042 + 1141 + 2919 (urban) + 0 (rural 020206) = 11,002 | 11002/11267 = 0.97648 | 11002, 0.97648 | MATCH |
| Min = 0 at main (Dade 13083) | all 4 tracts rural, `LAPOP1_10 NULL`, `lapop10 NULL`, `LA1and10 0` (e.g. `13083040101 ... Pop2010 4992 ... LAPOP1_10 NULL ... lapophalf 4344 lapop1 3479 lapop10 NULL`) | 0 / 16633 | 0 / 16633; all_tracts_1_mile 13387 (0.804846) | MATCH |

**Ordinary trace (Fulton 13121, one release)**: 202 tracts, all `Urban 1`, 66 with `LAPOP1_10 NULL`. The sum of the non-NULL LAPOP1_10 values is 271,723, and Pop2010 sums to 920,581. Gold `1_mile_urban_10_miles_rural` = 271,723 / 920,581 = 0.295165. Because every Fulton tract is urban, the gold 1_mile_urban_10_miles_rural = 1_mile_urban_20_miles_rural = all_tracts_1_mile = 271,723, and half_mile_urban_10_miles_rural = all_tracts_half_mile = 631,138. That is exactly what the urban rule implies. MATCH. Sample tract `13121010209, Urban 1, Pop2010 5007, LAPOP1_10 714, lapop1 714, LAPOP05_10 4565, lapophalf 4565` follows the urban rule.

**Independent check of the NULL-as-0 decision** (requested; not using the transform's code):
1. **ERS's own county roll-up.** In `health/usda/food_environment_atlas` (`StateAndCountyData.csv`), `LACCESS_POP19` / `PCT_LACCESS_POP19` vs gold `1_mile_urban_10_miles_rural` county rows: 159 of 159 counties present, max |count diff| = 3.66 people (Richmond 13245: gold 95,418 vs ERS 95,414.34), max |share diff| = 0.021 percentage points. ERS's Georgia sum is 2,992,906.8 against gold 2,992,914. If the `NULL` tracts are dropped from the denominator instead, the max |share diff| against ERS is **60.4 points**, and 4 counties have no non-NULL tract at all. ERS itself treats these NULLs as 0.
2. **Flags, all states.** Across all 72,531 tracts, no `NULL` count has its own ERS low-access flag = 1 (all 7 count/flag pairs give 0). No `NULL` at a nearer distance is followed by a published value farther out.
3. **The NULL vs published-0 pattern** fits "no grid cells beyond" (an empty sum) as against "cells beyond holding 0 people". For example, Bibb `13021012600`: `lapophalf 1953, lapop1 0, lapop10 NULL, lapop1share 0`. Both mean nobody beyond.
4. **Caveat (outside Georgia).** The combined columns are not always NULL-means-zero: 4 tracts (Alaska `2158000100`; South Dakota `46102940500`, `46102940800`, `46102940900`; all rural) have `LAPOP1_10 NULL` while `lapop10` is 57-2,389. In Georgia the transform's check (c) shows every combined NULL equals the tract's single-distance NULL (0 exceptions). That check is therefore load-bearing and should stay a hard failure; it does. For the thresholds the Atlas doesn't cover (half mile, 20 miles), the residual exposure is bounded by the flags (each NULL tract has under 500 people and under 33% beyond, or it would be flagged), and the nesting holds.
Verdict: **PASS.** Summing ERS's `NULL` as 0 is right for Georgia.

- **4c Sentinel year-attribution:** N/A. `YEAR = 2019` is a constant (the store-list year, explained in `year_meaning`); no year is parsed from strings or file names.
- **4d Aggregate rows:** derived by group-by sums, with no `.mean()` anywhere (grep: none). Every county and state row is reproduced exactly (above). The contract check `counties_sum_to_state_row` passes. PASS.
- **4e Dedup tie-break:** N/A. One release, no overlap years, and dedup is a documented no-op (grain uniqueness passes).
- **4f Suppression semantics:** ERS uses no suppression marker. The only non-numeric token is `NULL`, handled as above (e.g. the all-NULL Dade → 0). The reader produced 0 empty/marker NULLs (my read: 0 empty cells nationally). PASS.

## Validation Cross-Read

`_validation.json`: 22 pass, 0 fail, 0 warning. `contract_parquet_schema`, `contract_quality_sql` (14 of 14), `grain_uniqueness`, `foreign_keys` (`county_fips -> counties: all 159 keys resolve`; `tract_geoid -> tracts: no populated keys`), `geography_nulling` (counties, states) all pass. No null-rate spike or tidy warnings to explain.

- schema_hash: `7ec2e12494bc15b0c0fc6383971744a23b3d0544477b5e5aa30bfa0af5fc75a9`
- **§4b masking audit:** no `_null_*` mask helpers (`_null_evidence_checks` is a guard, not a mask), and the manifest has no `masked_values` section. Range guards are `count >= 0` and `proportion [0,1]`, plus the transform's per-tract `0 <= count <= Pop2010` hard check. PASS.
- **§15b coverage:** the authored checks cover the topic's real invariants:
  - key metric = numerator / denominator;
  - all 11 nesting inequalities (I checked the combined-between-single bounds by hand: a combined count is the urban or the rural single distance per tract, so `d10 <= u1r10 <= d1`, `d10 <= uhr10 <= d_half`, `d20 <= u1r20 <= d1`);
  - one population per place;
  - counties sum to state;
  - completeness (159 + 1 rows per threshold, 7 thresholds);
  - the state population equals the 2010 Census count;
  - no NULL metrics;
  - a single year;
  - `tract_geoid` always NULL.
  NULL comparisons in the nesting pivot can't hide a missing threshold, because the completeness check pins 7 x 160. No obvious invariant is missing. PASS.
- **v1 parity** (script output verbatim):
  ```
  entry present: False
  DIFFERS from v1
    v1:  None
    now: c4cf791e54863a2a35241c175357f84f5dbb32149c288e5147829027d7abb24b
  ```
  → **N/A, no v1 baseline.** The health domain postdates the baseline, so `v1: None` is expected and is not a difference.

## Cross-Era Consistency

There is one release (era `lram_2019`) and one year, so overlap years, era boundaries and year-over-year continuity (3d) are N/A. Cross-year NULL sweep (3c): no FLAG or INVESTIGATE lines. Null counts: `county_fips` 7 (the 7 state rows), `tract_geoid` 1,120 (by design; excluded from the sweep as an id column), every metric 0.

## Transform Logic Risks

| Risk | Severity | Details |
|------|----------|---------|
| Silent column drops | PASS | `REQUIRED_COLUMNS` era signature + `NUM_DATA_COLUMNS == 147` + lookup documents every column; pinned long names for every used column |
| Era routing | N/A | One layout |
| Filter logic logged + justified | PASS | `state_not_georgia` 70,574 recorded; Georgia-by-name equals Georgia-by-GEOID-prefix (1,957 = 1,957) |
| Normalization map completeness | PASS | 7/7 thresholds, 159/159 counties |
| `strict=False` casts | PASS | None (the only `strict=False` is a `zip()` argument); every numeric cast is `strict=True`, so a non-integer, non-`NULL` cell stops the run (verified: 0 such cells in GA) |
| Dedup keys + tie-break | PASS | No-op by construction; collision guard + grain uniqueness |
| Year extraction | PASS | Constant 2019, explained in `year_meaning` |
| §4b masks (5b) | PASS | None needed; none applied |
| NULL-as-0 | PASS | Independently confirmed against ERS's county roll-up (above) |

## Required Fixes

### Fix 1: Served null_meaning and "blank" wording don't match bronze
- **Severity**: LOW
- **Issue**: Two pieces of served contract text (grounding for REST, MCP `describe_dataset` and Data Talk) contradict the bronze structure doc. Neither changes a number:
  (a) `num_population`'s `null_meaning` reuses the numerator's shared `_NEVER_NULL` text: "Never NULL: ERS suppresses nothing, and a tract ERS leaves blank (nobody beyond the distance) is summed as 0." For a population column the second clause is wrong: no Georgia tract has a missing `Pop2010`, and "nobody beyond the distance" has nothing to do with population.
  (b) `limitations`, the `num_population_low_access` description and all three `null_meaning`s say ERS "leaves a tract's count blank". The file writes the literal string `NULL`; it has no blank cells.
- **Evidence**: Structure doc, Null Counts: "No blank cells; missing values are the literal string **`NULL`** ... 36 Georgia columns are never NULL (ids, populations, all flags, ...)". My read: 0 empty cells nationally, 4,330,227 `NULL` literals, and `Pop2010` non-NULL and integer on all 1,957 Georgia tracts. Contract `num_population` `null_meaning`: "a tract ERS leaves blank (nobody beyond the distance) is summed as 0". I chose LOW rather than the usual MEDIUM for prose contradictions because neither statement changes a figure or a conclusion a reader would draw.
- **Location**: `transform.py`: the `_NEVER_NULL` constant (used by all three metric columns in `COLUMNS`), the `LIMITATIONS` sentence "ERS leaves a tract's count blank where nobody lives beyond the distance", and the `NUMERATOR` column description ("a tract left blank by ERS counted as 0").
- **Suggested fix**: Give `num_population` its own `null_meaning` (e.g. "Never NULL: every Georgia tract in ERS's file has a 2010 population."). Change "leaves ... blank" / "left blank" to "writes NULL (no value)" in `_NEVER_NULL`, `LIMITATIONS` and the numerator description. This is prose only, outside `schema_hash`, so no version bump. Re-run the transform.

## NEEDS_JUDGMENT

### Judgment Call 1: The Chattahoochee caution points at group quarters, which don't explain the 97.6%
- **Severity if confirmed**: LOW
- **Suspicion**: The key-metric description says: "Chattahoochee County's 97.6% at the main definition (the highest) is preserved as published: much of the county is an Army post, and residents of group quarters such as barracks may have food on site (ERS's own caution)". A grounded narrator could reasonably tell users the figure is inflated by barracks residents. Bronze shows it isn't.
- **Evidence available**: Chattahoochee's 5 tracts have `NUMGQTRS` 1 + 3,123 + 73 + 0 + 70 = 3,267 of 11,267 residents (29%). Only `13053020201` carries `GroupQuartersFlag 1` (3,123 of 4,042). The group-quarters residents of the three fully low-access tracts (3,196) plus at most 1 in `13053020100` are low access, and the 70 in `13053020206` (LAPOP1_10 0) are not. Leaving out every group-quarters resident still gives 7,805-7,806 of 8,000 = **97.6%** low access. The figure rests on household residents: three urban tracts with everyone beyond 1 mile, plus a rural tract with 2,900 of 2,961 beyond 10 miles.
- **Why uncertain**: The sentence is technically true (it says "may"), and it repeats ERS's general caution. Whether on-post food sources (e.g. a commissary) are missing from ERS's 2019 store list can't be decided from bronze.
- **Location**: `transform.py` `COLUMNS` → `KEY_METRIC` description; the transform docstring's §4b note has the same framing.
- **If confirmed, suggested fix**: Reword to state the facts, e.g. "Chattahoochee County's 97.6% (the highest) is preserved as published. Most of the county is Fort Moore; 29% of its residents live in group quarters (barracks), and the share is the same with them left out. On-post food sources may not be on ERS's store list." Prose only, no version bump.

## Notes

- schema_hash `7ec2e12494bc15b0c0fc6383971744a23b3d0544477b5e5aa30bfa0af5fc75a9`. Validation: 22 pass / 0 fail / 0 warn; 14 of 14 contract quality checks pass.
- The bronze freshness gate passes (2 checksums match, zip SHA-256 `6a56bb6a...e5465d`, no unanalyzed files).
- Every requirement from `src/etl/health/CLAUDE.md` and catalog G3 holds:
  - health keys `year`, `county_fips`, `tract_geoid` in order;
  - the publisher's (absent) suppression is inherited;
  - "our calculation" is in `limitations` and `usage`;
  - county and state rows are summed from 2010 tract counts, and the share is the summed count over the summed population (never averaged);
  - `year_meaning` names the 2010 Census population, the 2019 store list and ACS 2014-2018;
  - `limitations` says SRAM is not comparable and must not be spliced or trended.
- Optional, not a fix: `limitations` names SRAM but not the platform topic id (`health/usda/food_access`). Naming it would let a reader (or Data Talk) tie the warning to that dataset once it is served, since both topics share the key metric name `pct_population_low_access`.
- Leaving out the subgroups (low-income, age, race and Hispanic people) is a documented scope decision (transform decision 5; structure doc marks them optional). It is not a data defect.
- Scratch scripts are in `<scratchpad>/fa2019/`. I edited nothing except this report.

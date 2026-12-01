# Data Review: poverty

**Date**: 2026-09-05
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The bronze-to-gold journey is intact: all nine iteration-table mappings are semantically
correct (verified against the live Census variable labels), every `poverty_rate` and all
but two `poverty_rate_moe` values recompute exactly from the bronze integers across all
141,120 rows, county and tract rows sum to the state row for all 45 (year x iteration)
groups, and the two dropped SDUs (Fort Stewart, "Remainder of Georgia") account for the
district shortfall to the person. The `race_iteration` move is correctly executed (same
nine keys, one `all` row per entity, no demographics FK, contract 2.0.0). Two MEDIUM
fixes: the new `moe_ratio` zero-radicand fallback is defeated by floating-point rounding
on 2 tract cells, which still serve effectively-zero margins (5.7e-09 and 2.2e-08) - the
exact defect the fix targeted - and the geographic-additivity invariant that holds
exactly in the data is not authored as a quality check. v1 parity: N/A - no v1 baseline
(the baseline predates the census domain). The topic is `approved: false` (unserved);
the absent approved-hash baseline is expected, not a defect.

## Manifest Verification

**Preconditions**: transform mtime 2026-09-05T21:23:44Z < manifest `generated_at`
2026-09-05T23:34:29Z <= validation timestamp 2026-09-05T23:34:29Z -> FRESH.
`_validation.json` `passed: true` (22 pass / 0 fail / 0 warning). No `read_loss`
section (zero events; every bronze row parsed - confirmed by an independent width scan:
all 20 files have uniform row width). No `reclassified` section.

### Categorical map table

| Column | Entries | Bronze seen | Unmapped | Contract enum match | Status |
|--------|---------|-------------|----------|---------------------|--------|
| `race_iteration` | 9 | 9 / 9 | 0 | 9 = 9 (`all, asian, black, hispanic, multiracial, native_american, other, pacific_islander, white`) | PASS |

### Full map review - `race_iteration` (bronze table id -> gold key)

Labels fetched from `https://api.census.gov/data/2024/acs/acs5/variables/{var}.json`
(`concept` field), 2026-09-05:

| Bronze table | Census concept (verbatim) | Gold | Correct? |
|--------------|---------------------------|------|----------|
| `B17001` | Poverty Status in the Past 12 Months by Sex by Age | `all` | YES - the total population with poverty status determined |
| `B17001B` | ... (Black or African American Alone) | `black` | YES - race-alone, includes Hispanic members (documented) |
| `B17001C` | ... (American Indian and Alaska Native Alone) | `native_american` | YES |
| `B17001D` | ... (Asian Alone) | `asian` | YES - Asian ALONE, not the combined API bucket (see 2e) |
| `B17001E` | ... (Native Hawaiian and Other Pacific Islander Alone) | `pacific_islander` | YES |
| `B17001F` | ... (Some Other Race Alone) | `other` | YES |
| `B17001G` | ... (Two or More Races) | `multiracial` | YES |
| `B17001H` | ... (White Alone, Not Hispanic or Latino) | `white` | YES - the only non-Hispanic iteration; contract description states this explicitly |
| `B17001I` | ... (Hispanic or Latino) | `hispanic` | YES - any race |

Cell semantics also verified: `_001E` label `Estimate!!Total:` (the universe),
`_002E` label `Estimate!!Total:!!Income in the past 12 months below poverty level:`
(the numerator). The transform reads `_002` as `num_below_poverty` and `_001` as
`num_poverty_universe` - correct, not swapped (the traces below confirm numerically:
below-poverty <= universe on every row, `below_poverty_within_universe` passes).

**2a Completeness**: the structure doc lists exactly the nine tables B17001 + B-I; all
nine appear in `bronze_values_seen` for every file (the manifest's `bronze_columns` list
carries all 36 `B17001*` variables in all 20 files). No documented value unencountered.
**2c**: `gold_values_produced` == contract `enum` (9 = 9). **2d**: `unmapped_count` 0.

**2e Asian / Pacific Islander (Risk 1)**: `PASS - split convention`. Gold has a separate
`pacific_islander` bucket sourced from `B17001E` (NHPI alone) and `asian` from `B17001D`
(Asian alone), so bare "Asian" is Asian-only by construction. The skill's math test is
not applicable to a split convention; run anyway as evidence of the documented overlap:
`num_below_poverty: year=2024 total=1430012 race_sum=1604736 ratio=1.1222` (the eight
iterations exceed `all` by 12.2% because Hispanic members are in both `hispanic` and
their race-alone table - matches the structure doc's 1,604,736 exactly).

**2f Mutual exclusivity (Risk 6)**: `PASS - single convention` on the shared axis: gold
has NO `demographic` column (validator: "No demographic column (skipped)"), so nothing
joins the demographics dimension's exclusivity promise. No rollup key
(`asian_pacific_islander`) coexists with its split keys. The overlap among the nine
`race_iteration` values is source-forced, documented first in `limitations`, in the
column description, and in `short_description`, and there is deliberately no
sum-to-all check. Verified numerically above.

### Row-count reconciliation

| Year | Bronze rows (4 files) | x 9 iterations | SDU drops (2 SDUs x 9) | Gold (manifest) | Gold (parquet) |
|------|----------------------|----------------|------------------------|-----------------|----------------|
| 2020 | 3,138 (159 + 182 + 1 + 2,796) | 28,242 | -18 | 28,224 | 28,224 |
| 2021 | 3,138 | 28,242 | -18 | 28,224 | 28,224 |
| 2022 | 3,138 | 28,242 | -18 | 28,224 | 28,224 |
| 2023 | 3,138 | 28,242 | -18 | 28,224 | 28,224 |
| 2024 | 3,138 | 28,242 | -18 | 28,224 | 28,224 |

Total gold 141,120 = manifest `total_gold` (3b PASS). Expansion factor 8.9943 identical
every year (28,224 / 3,138). Per level per year: 1,431 county (159 x 9), 1,620 district
(180 x 9), 9 state, 25,164 tract (2,796 x 9). `filtered_explicit: 2` per year =
SDUs `00003` ("Fort Stewart School District, Georgia") and `99999` ("Remainder of
Georgia, Georgia") - quoted from `acs5_2020_districts_b1.json` NAME. All 180 standard
districts' `district_census_id`s are present in the bronze; the bronze's only extra SDUs
are those two. All five vintages present.

## Column Coverage

| Bronze column | Gold column | Status |
|---------------|-------------|--------|
| (filename vintage) | `year` | MAPPED (FILE_RE on `acs5_{vintage}_{level}_b1.json`) |
| `state` + `county` (counties file) | `county_fips` | MAPPED (`assemble_geography`) |
| `school district (unified)` (districts file) | `district_code` | MAPPED via `sdu_to_district_code` (dim `district_census_id`, standard only) |
| `state` + `county` + `tract` (tracts file) | `tract_geoid` | MAPPED |
| B17001X table id | `race_iteration` | MAPPED (pinned 9-entry map) |
| `B17001X_002E` | `num_below_poverty` | MAPPED |
| `B17001X_002M` | `num_below_poverty_moe` | MAPPED |
| `B17001X_001E` | `num_poverty_universe` | MAPPED |
| `B17001X_001M` | `num_poverty_universe_moe` | MAPPED |
| `_002E / _001E` | `poverty_rate` | DERIVED (key metric; NULL at zero universe) |
| (Census ratio formula) | `poverty_rate_moe` | DERIVED (`_acs.moe_ratio` + `null_moe_over_one`) |
| `NAME` | - | CORRECTLY EXCLUDED (dimension attribute; names live in dims) |
| `state` (alone) | - | CORRECTLY EXCLUDED (constant: scanned all 20 files, distinct values = `{'13'}`) |

No gold column lacks a bronze source. `require_columns` hard-fails if any of the 36
pinned variables is absent, so a silent NULL-through rename cannot occur.

**Contract prose fidelity** (audited for contradictions against `bronze-data-structure.md`
+ the bronze itself): year range 2020-2024 (matches VINTAGES + files); 2020 tract
boundaries (2,796 tracts = the 2020-vintage tracts dimension, FK check passes); "~180
standard districts" (exactly 180 served); "its few Census-only districts (e.g. the Fort
Stewart military district) ... are dropped" (the two dropped SDUs are Fort Stewart and
the "Remainder of Georgia" pseudo-entry); percentage scale 0-1 (`unit: proportion`,
bronze carries counts only); race convention (split Asian / NHPI; overlap disclosed);
`not_in_gold` claims (NAME, constant state) hold; examples `0.1339` / `1430012` /
`10679691` are the 2024 state `all` row verbatim; `district_code` example `660` and
`tract_geoid` example `13121011100` both exist in gold. **No contradictions found.**

## Value-Level Spot Checks

Every trace below quotes the bronze cell, applies the documented transform
(`rate = _002E/_001E`; `moe` = Census ratio formula with the addition-form fallback when
the exact radicand `a^2 d^2 - n^2 b^2 <= 0`, NULL when > 1.0), and compares to gold.
Notation: n = `_002E`, a = `_002M`, d = `_001E`, b = `_001M`.

### 4a Extreme rows (global max / min of every metric)

| Metric / extreme | Bronze (file, NAME, cells) | Gold | Verdict |
|---|---|---|---|
| `poverty_rate` MAX 1.0 | `acs5_2020_counties` "Atkinson County" `B17001C` n=56 a=19 d=56 b=19 | rate 1.0, moe 0.479822 (exact-zero radicand -> fallback sqrt(19^2+1*19^2)/56) | MATCH |
| `poverty_rate` MIN 0.0 | `acs5_2020_counties` "Bacon County" `B17001D` n=0 a=22 d=52 b=63 | rate 0.0, moe 22/52 = 0.423077 | MATCH |
| `poverty_rate_moe` MAX 1.0 | `acs5_2020_counties` "Dawson County" `B17001C` n=0 a=26 d=26 b=40 | moe 26/26 = 1.0 (served: mask is strictly > 1.0) | MATCH (see Judgment 1) |
| `poverty_rate_moe` MIN 5.68e-09 | `acs5_2022_tracts` "Census Tract 234.37; DeKalb County" `B17001H` n=9 a=9 d=21 b=21 (live API 2026-09-05 returns the same `21,21,9,9`) | moe **5.676632835751488e-09**; expected fallback sqrt(81 + (9/21)^2 * 441)/21 = **0.606092** | **MISMATCH -> Fix 1** |
| `poverty_rate_moe` 2.17e-08 (2024 min) | `acs5_2024_tracts` "Census Tract 1704.05; Coweta County" `B17001C` n=10 a=20 d=11 b=22 | moe **2.1674416281960228e-08**; expected fallback sqrt(400 + (10/11)^2 * 484)/11 = 2.571 > 1.0 -> **NULL** | **MISMATCH -> Fix 1** |
| `num_below_poverty` MAX | `acs5_2020_states` "Georgia" `B17001` n=1461572 a=17326 d=10238369 b=2300 | 1,461,572; rate 0.142754; moe 0.001692 | MATCH |
| `num_below_poverty` / `num_poverty_universe` MIN 0 | `acs5_2020_counties` "Appling County" `B17001D` n=0 a=22 d=0 b=22 | counts 0/22/0/22; rate NULL; moe NULL | MATCH |
| `num_below_poverty_moe` MAX 20,400 | `acs5_2021_states` "Georgia" `B17001` a=20400 | 20,400 | MATCH |
| `num_below_poverty_moe` MIN 1 | `acs5_2022_counties` "Polk County" `B17001C` n=2 a=1 d=7 b=13 | a=1; moe (negative radicand -> fallback) 0.549507 | MATCH |
| `num_poverty_universe` MAX | `acs5_2024_states` "Georgia" `B17001` d=10679691 | 10,679,691; rate 0.1339 | MATCH |
| `num_poverty_universe_moe` MAX 14,680 | `acs5_2024_states` "Georgia" `B17001G` n=128313 a=6497 d=892670 b=14680 | 14,680; moe 0.006884 | MATCH |
| `num_poverty_universe_moe` MIN 1 | `acs5_2020_counties` "Jeff Davis County" `B17001I` n=347 a=252 d=1848 b=1 | b=1; moe 0.136364 | MATCH |

Ties at the extremes are expected small-cell behaviour: `poverty_rate` == 1.0 on 3,263
rows and == 0.0 on 33,743; `num_poverty_universe` == 0 on 35,002 rows (all with NULL
rate + NULL moe, 0 violations); `poverty_rate_moe` == 1.0 on 372 rows (368 of them
n=0 with a == d, i.e. the published zero-cell margin equals the universe).

### 4b Ordinary traces (all columns; single era so one entity per level)

- **County** `13121` Fulton 2024 (`acs5_2024_counties_b1.json`, "Fulton County,
  Georgia") - all 9 iterations MATCH. e.g. `all` n=129199 a=5555 d=1046637 b=642 ->
  rate 0.123442, moe 0.005307; `pacific_islander` n=3 a=6 d=226 b=129 -> rate 0.013274,
  moe 0.025444; `hispanic` n=11905 a=1697 d=85507 b=400 -> 0.139228 / 0.019836.
- **District** SDU `02280` "Fulton County School District, Georgia" 2022 -> gold
  `district_code` `660` (dim `district_census_id` 02280, type standard) - all 9 MATCH.
  e.g. `all` n=50829 a=3840 d=603653 b=335 -> 0.084202 / 0.006361. Second district:
  SDU `00120` "Atlanta City School District" 2023 -> `761`: `all` n=83614 d=467932 ->
  0.178688 MATCH; `hispanic` 5191/28867 -> 0.179825 MATCH.
- **Tract** `13121011100` "Census Tract 111, Fulton County" 2020 - all 9 MATCH,
  including three zero-universe iterations (`native_american`, `pacific_islander`,
  `other`: n=0 a=14 d=0 b=14 -> rate NULL, moe NULL) and `hispanic` n=0 a=14 d=5 b=8 ->
  rate 0.0 with moe 14/5 = 2.8 > 1 -> NULL (masked, correct).
- **State** 2021 (`acs5_2021_states_b1.json`, "Georgia") - all 9 MATCH. e.g. `white`
  `B17001H` n=510938 a=10124 d=5346167 b=5133 -> 0.095571 / 0.001891.
- **Zero-universe entity** tract `13029980000` "Census Tract 9800; Bryan County" 2023
  (a special-use tract): `all` n=0 a=14 d=0 b=14 -> rate NULL, moe NULL MATCH. The 13
  such `all`-row tracts per year (65 rows) are exactly the manifest's per-year
  `poverty_rate` NULLs at the `all` level - a true absence, as `limitations` says.

### Exhaustive recomputation (beyond spot checks)

Exact integer arithmetic over all 141,120 rows: `poverty_rate` mismatches **0**;
den == 0 rows 35,002, all with NULL rate and NULL moe (**0** violations); exact radicand
classes: positive 102,038 (primary form, **0** moe mismatches), negative 787 (fallback,
**0** mismatches), zero 3,293 - of which 3,291 took the fallback (79 served, 3,212
NULLed as > 1.0) and **2 escaped** because the Float64 evaluation of
`a^2 - (n/d)^2 * b^2` rounded to a positive epsilon (Fix 1).

### 4c Sentinel year-attribution (Risk 3)

`N/A` - bronze rows carry no year string; `year` is the filename vintage. Independent
confirmation via the live Census API (2026-09-05, state 13): vintage 2020 returns
`10238369 / 1461572 / H=524902 / I=207705`, 2022 `10462430 / 1415573 / 501724 / 199706`,
2024 `10679691 / 1430012 / 489335 / 206672` - each equal to the gold state row of that
`year`. Attribution is correct.

### 4d Aggregate-row reconciliation (Risk 4)

Aggregates come from bronze (nothing is derived by summing), so the feasibility screen
applies: per (year, race_iteration), SUM(county rows) == state row and SUM(tract rows)
== state row for **both** `num_below_poverty` and `num_poverty_universe` in **45 / 45**
groups with zero difference. SUM(district rows) falls short of the state by exactly the
two dropped SDUs: 2020 `all` universe 10,238,369 - 10,217,880 = 20,489 = Fort Stewart
8,309 + Remainder 12,180; 2024: 17,044 = 7,545 + 9,499. No impossibly-low aggregate
anywhere.

### 4e Dedup tie-break (Risk 5)

`N/A` - single era, one file per (vintage, level); `assert_no_natural_key_collisions`
runs before dedup and passed; `grain_uniqueness` passes.

### 4f Suppression semantics

`N/A with evidence` - a full scan of all 20 files' 36 `B17001*` columns found 0
sentinels (<= -222,222,222), 0 JSON nulls, 0 non-numeric cells, 0 other negatives, so
the defensive `null_sentinels` mask never fired (consistent with the manifest: no
sentinel entries in `masked_values`). The count-MOE columns are 100% non-NULL in gold.

## Validation Cross-Read

`_validation.json` 2026-09-05T23:34:29Z: **22 pass / 0 fail / 0 warning**.
`contract_parquet_schema` (all 20 files), `contract_quality_sql` (14/14),
`grain_uniqueness` (`year, county_fips, district_code, tract_geoid, race_iteration`),
`foreign_keys` (district_code -> districts: all 180; county_fips -> counties: all 159;
tract_geoid -> tracts: all 2,796), `geography_nulling` (4 levels), `null_rate_spikes`,
`demographics` (skipped - no column) all pass.
`schema_hash`: `d7561f3e6e26b58ae22da5fb4551931b9bb39655ded02794a2ed31a76bb626d9`.

**5b Masking audit**

| Helper | Recorded in manifest | Count verified | Documented in contract | Range guard |
|---|---|---|---|---|
| `null_moe_over_one` (`poverty_rate_moe` > 1.0) | YES - 15 entries (one per file that masked: counties / districts / tracts x 5 years; states never) | YES - 8,476 total = rows with rate present and moe NULL (8,476); per-year 1,792 / 1,685 / 1,663 / 1,661 / 1,675 tie to the manifest entries, and the per-level split (e.g. 2020: 103 county, 110 district, 1,579 tract) matches gold exactly | YES - `null_meaning` + description ("above 1.0 is set to NULL") | YES - `unit: proportion` -> `[0,1]` check + `poverty_rate_moe_positive_when_present` |
| `null_sentinels` (counts + count MOEs) | Conditional - 0 events this run | YES - bronze scan found 0 sentinels | YES - count-MOE `null_meaning` ("annotation sentinel") | YES - `>= 0` checks |
| `poverty_rate` NULL at zero universe (derivation rule, not a mask) | n/a - 35,002 rows, all den == 0 | YES | YES - description + `limitations` | YES - `poverty_rate_null_without_valid_components` |

The manifest NULL accounting closes exactly: e.g. 2020 `poverty_rate_moe` nulls 9,364 =
7,572 zero-universe + 1,792 masked.

**5c Quality coverage judgment**: the six authored checks cover rate = n/d, co-null,
n <= d, moe > 0, one-FK-per-row, and exactly-one-`all`-row-per-entity. Two gaps:
(1) the `moe > 0` check cannot see a floating-point-epsilon margin (Fix 1 addresses the
cause); (2) geographic additivity - county rows and tract rows sum exactly to the state
row for every (year, race_iteration) - is a real, source-guaranteed, cross-row invariant
that is not authored (Fix 2). "MOE present implies rate present" also holds (0
violations) but adds little over the co-null check.

**5d v1 parity**: `N/A - no v1 baseline` (`docs/rebuild/v1-baseline.yaml` has no
`census/acs/poverty` entry; the baseline predates the census domain).

## Cross-Era Consistency

Single era (pinned API pull, vintages 2020-2024); no overlap years. Year-over-year
state `all`: rate 0.1428 -> 0.1392 -> 0.1353 -> 0.1348 -> 0.1339; universe 10.24M ->
10.36M -> 10.46M -> 10.56M -> 10.68M; below-poverty 1.46M -> 1.44M -> 1.42M -> 1.42M ->
1.43M - no >10x jumps, no revert-next-year level shifts. The `multiracial` (62,946 ->
128,313) and `other` (68,953 -> 96,099) below-poverty counts roughly double over the
five vintages while their universes grow proportionally (multiracial universe 382,231 ->
892,670, rate 0.165 -> 0.144) - the 2020 race-question redesign rolling through the
5-year pools, source-driven, not a scale artefact. `pacific_islander` is small
(888-1,480 below poverty statewide) and its rate is correspondingly noisy
(0.12-0.21). Cross-year NULL sweep: no column is ~100% NULL in any year; NULL rates
decline smoothly (rate 26.8% -> 22.5%, moe 33.2% -> 28.4%; counts 0%).

## Transform Logic Risks

| Risk | Severity | Details |
|------|----------|---------|
| Silent column drops | PASS | Only `NAME` (dimension attribute), constant `state`, and the internal `_table` / `_sdu_code` are dropped; `require_columns` hard-fails on any missing pinned variable |
| Era routing | PASS | Single era; `FILE_RE` + `LEVEL_TO_DETAIL` raise on any unexpected filename |
| Filter logic logged + justified | PASS | Only the 2 unmatched SDUs/year drop, recorded via `record_filtered` with codes; names verified (Fort Stewart, Remainder of Georgia); `MAX_DROPPED_SDUS` cap |
| Normalization map completeness | PASS | 9/9 pinned tables; labels verified against the Census API |
| `strict=False` casts | PASS | Casts are `strict=True` by design; bronze is 100% numeric (scan) |
| Dedup keys + tie-break | PASS / moot | Geo keys + `race_iteration` per level; collision guard precedes dedup; one row per key by construction |
| Year extraction | PASS | Filename vintage; live-API cross-check for 2020/2022/2024 matches |
| `moe_ratio` zero-radicand fallback (5b) | FLAG - MEDIUM | Float64 rounding lets 2 mathematically-zero radicands through as positive epsilons (Fix 1) |
| §15b un-authored invariant | FLAG - MEDIUM | Geographic additivity holds exactly but is unenforced (Fix 2) |

## Required Fixes

### Fix 1: `moe_ratio` zero-radicand fallback is defeated by floating-point rounding on 2 cells
- **Severity**: MEDIUM
- **Issue**: The 2026-09 fix routes a non-positive radicand to the addition form so that a
  numerator-equals-denominator cell never serves a 0.0 margin. The radicand is evaluated
  as `a^2 - (n/d)^2 * b^2` in Float64; when `n*b == a*d` exactly (true radicand 0) the
  rounding error can land on either side of zero. Two gold rows landed on the positive
  side, ran the subtraction form, and serve margins of ~1e-08 - an assertion of zero
  sampling uncertainty on 21- and 11-person tract cells, which is the defect the fix and
  the `poverty_rate_moe_positive_when_present` check were written to prevent (the check
  passes because 5.7e-09 > 0). The contract prose "so a served margin is never zero" is
  honored only in floating-point letter.
- **Evidence**: `acs5_2022_tracts_b1.json` "Census Tract 234.37; DeKalb County; Georgia"
  `B17001H_002E=9 _002M=9 _001E=21 _001M=21` -> gold `year=2022 tract_geoid=13089023437
  race_iteration=white poverty_rate=0.428571 poverty_rate_moe=5.676632835751488e-09`;
  expected (fallback, per the transform's own rule) `sqrt(81 + (9/21)^2*441)/21 =
  0.606092`. `acs5_2024_tracts_b1.json` "Census Tract 1704.05; Coweta County; Georgia"
  `B17001C_002E=10 _002M=20 _001E=11 _001M=22` -> gold `year=2024 tract_geoid=13077170405
  race_iteration=native_american poverty_rate_moe=2.1674416281960228e-08`; expected
  fallback `sqrt(400 + (10/11)^2*484)/11 = 2.571 > 1.0` -> NULL (masked). Exhaustive
  exact-integer recomputation: 3,293 rows have a true zero radicand; 3,291 took the
  fallback, these 2 did not; every other row (102,825) matches to 1e-9. The manifest's
  per-year `poverty_rate_moe` `min_val` (5.68e-09 for 2022, 2.17e-08 for 2024, vs
  2.5e-04 to 1.5e-03 in the other years) is the visible signature.
- **Location**: `transform_file()` -> `src/etl/census/acs/_acs.py::moe_ratio` (shared
  helper; the fix belongs there and also benefits `employment`, `school_enrollment`,
  and `median_household_income`, which call the same function).
- **Suggested fix**: decide the branch with an exact comparison instead of the rounded
  radicand: `radicand <= 0` is algebraically `a*d <= n*b` for non-negative inputs, and
  `a*d` / `n*b` are exact in Float64 for integer inputs whose product is below 2^53
  (max here 2.11e11 vs 9.0e15). i.e. in `moe_ratio`:
  `.when((moe_num * den) <= (num * moe_den)).then(fallback)`. Verified on gold: this
  condition disagrees with the current one on exactly the 2 rows above and nowhere else.
  Add a regression test with `(n, a, d, b) = (9, 9, 21, 21)` expecting `0.606092`, then
  re-run the transform; expected outcome: 13089023437/white/2022 serves 0.606092,
  13077170405/native_american/2024 becomes NULL (2024 tract mask count 1,473 -> 1,474),
  and the 2022/2024 `min_val` rises to the 1e-4 range.

### Fix 2: Author the geographic-additivity quality check (county and tract rows sum to the state row)
- **Severity**: MEDIUM
- **Issue**: ACS count estimates at nested geographies of the same vintage are additive
  (same weighted microdata), and gold satisfies this exactly, but no contract quality
  check enforces it. A dropped or duplicated county/tract, a mis-assembled FIPS/GEOID,
  or a level mix-up in a future vintage would pass every authored check today.
- **Evidence**: For every (year, race_iteration) - 45/45 groups - `SUM(num_below_poverty)`
  and `SUM(num_poverty_universe)` over county rows equal the state row with difference
  0, and likewise over tract rows (e.g. 2024 `all`: county sum 1,430,012 / 10,679,691 =
  tract sum = state). District rows are NOT additive (the two dropped SDUs) and must be
  excluded from the check.
- **Location**: `QUALITY_CHECKS` in `transform.py` (the validator substitutes every
  `{object}` occurrence - `validators.py` line 1020 `.replace("{object}", "obj")` - so a
  self-join is expressible).
- **Suggested fix**: add two checks (`county_rows_sum_to_state`, `tract_rows_sum_to_state`),
  dimension `consistency`, `mustBe: 0`, of the form:
  `SELECT COUNT(*) FROM {object} s JOIN (SELECT year, race_iteration,
  SUM(num_below_poverty) AS n, SUM(num_poverty_universe) AS u FROM {object} WHERE
  county_fips IS NOT NULL GROUP BY year, race_iteration) c ON c.year = s.year AND
  c.race_iteration = s.race_iteration WHERE s.county_fips IS NULL AND s.district_code IS
  NULL AND s.tract_geoid IS NULL AND (s.num_below_poverty <> c.n OR
  s.num_poverty_universe <> c.u)` (tract variant: `tract_geoid IS NOT NULL`). Document
  in the description that district rows are excluded because Census-only SDUs are
  dropped. Re-run the transform to re-emit the contract and validate (both checks pass on
  the current gold).

## NEEDS_JUDGMENT

### Judgment Call 1: A derived margin of exactly 1.0 is served (372 rows)
- **Severity if confirmed**: LOW
- **Suspicion**: `null_moe_over_one` masks strictly `> 1.0`, so 372 rows serve
  `poverty_rate_moe = 1.0` - a 90% half-width covering the entire [0,1] scale, which
  carries no more information than the 1.01 that is masked as "degenerate".
- **Evidence available**: 368 of the 372 are zero-numerator cells whose published
  zero-cell margin equals the universe (e.g. `acs5_2020_counties_b1.json` "Dawson
  County" `B17001C` n=0 a=26 d=26 b=40 -> 26/26 = 1.0); the remaining 4 land on 1.0
  through the fallback. All are faithful to bronze and to the documented rule.
- **Why uncertain**: the threshold is a documented policy choice ("above 1.0 is set to
  NULL"), and 1.0 is at least a truthful "we know nothing" bound rather than a wrong
  number; the review cannot say whether the boundary was chosen deliberately.
- **Location**: `null_moe_over_one` in `src/etl/census/acs/_acs.py` (called from
  `transform_file()`); contract `null_meaning` / `limitations` prose.
- **If confirmed, suggested fix**: mask `>= 1.0` and change the prose to "1.0 or
  above"; otherwise leave as is and note in `null_meaning` that a served 1.0 is the
  uninformative bound.

## Notes

- `schema_hash` `d7561f3e6e26b58ae22da5fb4551931b9bb39655ded02794a2ed31a76bb626d9`;
  contract `version` 2.0.0 (breaking: `demographic` FK -> `race_iteration`
  categorical; grain changed). Validation 22 pass / 0 fail / 0 warning.
- The topic is `approved: false` in `topic-status.yaml`, so there is no
  `approved_gold_sha256` baseline; expected for an unserved topic.
- Manifest `row_counts` shows `filtered: 0` alongside `filtered_explicit: 2` per year;
  the bronze-vs-gold delta is dominated by the 9x unpivot, so the explicit field is
  the one that carries the SDU drops (18 gold rows/year).
- `masked_values` holds 15 entries with the same reason (one per masking file - three
  levels x five years) rather than one consolidated entry per year; counts are correct
  as recorded and were verified per level against gold.
- The count-MOE columns' `null_meaning` ("The source published no margin (annotation
  sentinel)") does not mention the controlled-estimate case (`-555555555`) that the
  census domain guide asks MOE columns to name. Zero such NULLs exist in any vintage,
  so no served answer is affected; worth a wording touch when the contract is next
  re-emitted (LOW, prose only).
- Two other reviewers (Codex, Kimi) write their reports alongside this one; their
  findings were not consulted for this review.

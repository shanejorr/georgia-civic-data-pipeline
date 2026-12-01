# Data Review: poverty_by_nativity

**Date**: 2026-09-23
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Gold is a faithful, fully reproducible re-expression of bronze: an independent
re-implementation of the row design, the universe sum, the Census zero-cell MOE
rule, the ratio-MOE formula (subtraction form with the exact-product fallback
test) and the >1 mask reproduced **all six metric columns on every one of the
109,760 gold rows with zero mismatches**, and the 5,601 `poverty_rate_moe` masks
were recomputed exactly (per year and per level). County and tract rows sum to
the state on all 15 B17025 cells in every vintage (verified from bronze, not
from the gold checks), the district gap equals the two dropped SDUs to the
person, and every numeric claim in the contract prose checks out. v1 parity:
**N/A — no v1 baseline** (census domain, no entry in `docs/rebuild/v1-baseline.yaml`).
One Required Fix (MEDIUM, contract-only): the rate co-null rule is authored in
one direction only — nothing enforces that a valid universe yields a rate — so
a future silent NULLing of `poverty_rate` on valid rows would pass validation.

## Manifest Verification

### Categorical map table

| Column | Entries | Bronze seen | Unmapped | Status |
|--------|---------|-------------|----------|--------|
| `citizenship_status` | 7 (composite cell keys -> 5 values) | 7 / 7 | 0 | PASS |
| `native_birthplace` | 7 (composite cell keys -> 3 values) | 7 / 7 | 0 | PASS |

The manifest keys are the transform's self-describing composite cell ids
(`_variable_key`: universe + below + above cells, sorted). All 15 pinned cells
appear across the 7 keys, each exactly once (the transform asserts this at
import; re-verified by hand below). `gold_values_produced` equals the contract
enum for both columns (`all, native, foreign_born, naturalized, noncitizen` and
`all, born_in_us, born_outside_us`). `unmapped_count` is 0 on both.

### Full map review — every entry, semantically (Step 2b)

Labels verified **independently** against the live Census group metadata
(`https://api.census.gov/data/{2020,2024}/acs/acs5/groups/B17025.json`,
fetched 2026-09-23; identical in both vintages and identical to
`download.py`'s `B17025_CELLS` and the bronze doc's label table).

| Manifest key (cells) | Census labels | -> `citizenship_status` | -> `native_birthplace` | Correct? |
|---|---|---|---|---|
| `B17025_001+B17025_002+B17025_009` | 001 `Total:`; 002 `...below poverty level:`; 009 `...at or above poverty level:` | `all` | `all` | YES — universe = published total, numerator = all below |
| `B17025_003+B17025_010` | 003 `below...!!Native:`; 010 `at or above...!!Native:` | `native` | `all` | YES |
| `B17025_006+B17025_013` | 006 `below...!!Foreign born:`; 013 `at or above...!!Foreign born:` | `foreign_born` | `all` | YES |
| `B17025_007+B17025_014` | 007 `below...!!Foreign born:!!Naturalized citizen`; 014 same, at or above | `naturalized` | `all` | YES |
| `B17025_008+B17025_015` | 008 `below...!!Foreign born:!!Not a citizen`; 015 same, at or above | `noncitizen` | `all` | YES |
| `B17025_004+B17025_011` | 004 `below...!!Native:!!Born in the United States`; 011 same, at or above | `native` | `born_in_us` | YES |
| `B17025_005+B17025_012` | 005 `below...!!Native:!!Born outside the United States`; 012 same, at or above | `native` | `born_outside_us` | YES |

Each below/above pair is drawn from the same nativity node (never crossed), the
three `native` entries are the node and its two children as designed, and no
foreign-born cell receives a `native_birthplace` other than `all` (the source
publishes no such split). Semantics: `born_in_us` = the 50 states + DC;
`born_outside_us` = Puerto Rico, U.S. Island Areas, or abroad to a U.S.-citizen
parent — matches the Census nativity definitions and the contract description.

- **2a Completeness**: all 15 documented cells consumed; no documented value
  unencountered. PASS.
- **2c Contract cross-check**: PASS (both enums equal `gold_values_produced`).
- **2d Unmapped**: 0 / 0. PASS.
- **2e Asian/PI conflation (Risk 1)**: `N/A` — no `demographic` column; the
  skill script printed `SKIP: no demographic column`.
- **2f Mutual exclusivity (Risk 6)**: `PASS — single convention`. No
  demographics FK. `citizenship_status` is a documented hierarchy (shared
  `_nativity.py` vocabulary, `has_total`/`total_value: all`, "never sum across
  it" leads the served `limitations`), and `native_birthplace` is a true
  partition of `native`. Same pattern as the approved sibling `poverty` topic's
  overlapping `race_iteration` axis (domain CLAUDE.md).

### Row-count reconciliation

| Year | Bronze rows | Filtered (explicit) | Kept x 7 | Gold (manifest) | Gold (parquet) | Factor |
|------|-------------|---------------------|----------|-----------------|----------------|--------|
| 2020 | 3,138 (159+182+1+2,796) | 2 (SDU 00003, 99999) | 3,136 x 7 = 21,952 | 21,952 | 21,952 | 6.9955 |
| 2021 | 3,138 | 2 | 21,952 | 21,952 | 21,952 | 6.9955 |
| 2022 | 3,138 | 2 | 21,952 | 21,952 | 21,952 | 6.9955 |
| 2023 | 3,138 | 2 | 21,952 | 21,952 | 21,952 | 6.9955 |
| 2024 | 3,138 | 2 | 21,952 | 21,952 | 21,952 | 6.9955 |
| Total | 15,690 | 10 | 109,760 | 109,760 | **109,760** | |

Expansion factor identical in every year (one bronze geography -> 7 served rows,
minus the two Census-only SDUs). Parquet row count equals manifest `total_gold`
(3b). All five vintages present (2020-2024 per D9). The 10 filtered rows are the
two SDUs per year: `00003` "Fort Stewart School District, Georgia" and `99999`
"Remainder of Georgia, Georgia" (bronze 2024: 001E 7,545 and 9,499), neither of
which exists in the districts dimension (0 matches on `district_census_id`).

## Column Coverage

| Bronze column (structure doc role) | Gold column | Status |
|---|---|---|
| filename vintage (`fact_key` year) | `year` | MAPPED (Int32, filename vintage; verified on every row via the key join) |
| `state`+`county` (`fact_key`) | `county_fips` | MAPPED (159 keys resolve) |
| `school district (unified)` (`fact_key`) | `district_code` | MAPPED via dim `district_census_id`, standard only (180 keys resolve) |
| `state`+`county`+`tract` (`fact_key`) | `tract_geoid` | MAPPED (2,796 keys resolve) |
| B17025 cell position (`fact_categorical` proposed as one 7-value `nativity`) | `citizenship_status` + `native_birthplace` | MAPPED — re-expressed as the two-axis cross per the 2026-09-23 topic guidance (overrides the structure doc's single-axis proposal); every one of the 7 proposed groups is addressable: `all`=(all,all), `native`=(native,all), `native_born_in_us`=(native,born_in_us), `native_born_outside_us`=(native,born_outside_us), `foreign_born`, `naturalized_citizen`, `noncitizen` = (x, all) |
| B17025_002/003/004/005/006/007/008E (`fact_metric` below) | `num_below_poverty` (+`_moe` from the M siblings) | MAPPED, `metric_component: numerator` |
| B17025_001E / below+above sums (`fact_metric` universe) | `num_poverty_universe` (+`_moe`) | MAPPED, `metric_component: denominator` |
| derived (`fact_metric` rate) | `poverty_rate` (+`_moe`) | MAPPED, `key_metric` |
| B17025_009-015E (`fact_metric (optional)` above) | — | CORRECTLY EXCLUDED — structure doc: "may be dropped"; recoverable as universe - below; consumed into the six sub-group universes |
| `NAME` (`dimension_attribute`) | — | CORRECTLY EXCLUDED (names live in dimensions) |
| `state` alone (`not_in_gold`) | — | CORRECTLY EXCLUDED (constant "13") |

No gold column lacks a bronze origin. `require_columns` guards all 30 pinned
value columns per file, so a renamed source column hard-fails instead of
NULLing.

**Contract prose fidelity** — audited for contradictions against the bronze
doc; none found. Numeric claims re-derived from bronze: state 2024 `001E` =
10,679,691 (claim 10,679,691); `population_by_race` 2024 state `all` =
10,940,407 (claim 10,940,407); state 2024 `001M` = 1,959 vs derived
sqrt(19,111^2 + 19,263^2) = 27,135 (claim "1,959 vs ~27,100"); district
universe gap 0.160-0.200% of state 2020-2024 (claim "0.16-0.20 percent");
dropped-SDU share of the native/born_outside_us below cell 0.82-1.18%, 130-181
people (claim "0.8-1.2 percent ... ~180 people"). Contract examples
`district_code '660'` (Fulton County, SDU 02280), `poverty_rate 0.1339`,
`num_below_poverty 1430012`, `num_poverty_universe 10679691` all exist in gold
(state 2024). Suppression scheme ("no annotation sentinel in 2020-2024"):
minimum raw value across all 30 cells in all 20 files is 0 — confirmed.

## Value-Level Spot Checks

All traces quote the bronze cells (`{cell}E={estimate} {cell}M={moe}`) and
were produced by the independent recomputation, which matched gold on every
row; the rows below are the ones the skill requires to be shown.

### 4a Extreme rows (global max / min per metric)

| Metric | Extreme | Gold | Row | Bronze cells | Expected | Verdict |
|---|---|---|---|---|---|---|
| `num_below_poverty` | MAX | 1,461,572 | 2020 state (all, all) | `002E=1461572 002M=17326 009E=8776797 009M=17659 001E=10238369 001M=2300` | 1,461,572 | MATCH |
| `num_below_poverty` | MIN | 0 | 2020 Bacon County 13005 (naturalized, all) | `007E=0 007M=22 014E=66 014M=75` | 0 (real zero, MOE 22) | MATCH |
| `num_below_poverty_moe` | MAX | 20,400 | 2021 state (all, all) | `002E=1441351 002M=20400 ...` | 20,400 | MATCH |
| `num_below_poverty_moe` | MIN | 1 | 2022 tract 13001950400 Appling (noncitizen, all) | `008E=2 008M=1 015E=3 015M=3` | 1 | MATCH |
| `num_poverty_universe` | MAX | 10,679,691 | 2024 state (all, all) | `001E=10679691 001M=1959` (002E+009E = 1,430,012 + 9,249,679 = 10,679,691) | 10,679,691 | MATCH |
| `num_poverty_universe` | MIN | 0 | 2020 Jenkins County 13165 (native, born_outside_us) | `005E=0 005M=20 012E=0 012M=20` | 0 -> rate NULL; universe MOE = max zero-cell margin = 20 | MATCH |
| `num_poverty_universe_moe` | MAX | 28,901.308 | 2024 state (native, all) | `003E=1278597 003M=17560 010E=8191586 010M=22955` | sqrt(17560^2 + 22955^2) = 28,901.308 | MATCH |
| `num_poverty_universe_moe` | MIN | 1.0 | 2020 Schley County 13249 (all, all) | `001E=5215 001M=1` (published) | 1.0 | MATCH |
| `poverty_rate` | MAX | 1.0 | 2020 Atkinson County 13003 (native, born_outside_us) | `005E=4 005M=8 012E=0 012M=20` | 4/4 = 1.0; universe MOE sqrt(8^2+20^2)=21.54; ratio: 8*4=32 <= 4*21.54 -> addition form sqrt(64+464)/4 = 5.74 > 1 -> MOE NULL (masked) | MATCH (rate 1.0, MOE NULL) |
| `poverty_rate` | MIN | 0.0 | 2020 Bacon County (naturalized, all) | `007E=0 007M=22 014E=66 014M=75` | 0/66 = 0.0; MOE = 22/66 = 0.333 (subtraction form, radicand = 22^2) | MATCH |
| `poverty_rate_moe` | MAX | 1.0 | 2020 Lincoln County 13181 (native, born_outside_us) | `005E=0 005M=20 012E=20 012M=26` | 0/20 = 0; MOE = 20/20 = 1.0 exactly (not > 1, so served) | MATCH — boundary case, correctly not masked |
| `poverty_rate_moe` | MIN | 0.000251 | 2020 tract 13185010204 Lowndes (all, all) | `002E=5 002M=2 009E=7658 009M=833 001E=7663 001M=833` | sqrt(2^2 - (5/7663)^2 * 833^2)/7663 = 0.000251 | MATCH |

### 4b Ordinary traces (vintage 2022, one entity per level, all 7 rows)

Full 7-row tables were compared column by column; the (all, all) and one
sub-group row are quoted per entity.

- **State (Georgia)**: `002E=1415573 002M=19488 009E=9046857 009M=19689 001E=10462430 001M=2126` -> gold (all, all) below 1,415,573 / MOE 19,488; universe 10,462,430 / MOE 2126.0 (published); rate 0.135301; rate MOE 0.001862. (native, born_outside_us) `005E=15628 005M=1304 012E=143502 012M=4935` -> universe 159,130; MOE sqrt(1304^2+4935^2)=5,104.37; rate 0.098209; MOE 0.007565. MATCH on all 7 rows.
- **County 13121 (Fulton County)**: `002E=128777 002M=5610 009E=902781 009M=5605 001E=1031558 001M=592` -> (all, all) 128,777 / 1,031,558 / rate 0.124837 / rate MOE 0.005438 / universe MOE 592.0. (noncitizen, all) `008E=8835 008M=1611 015E=61295 015M=2864` -> 70,130; MOE 3,286.00; rate 0.12598; MOE 0.0222. MATCH on all 7 rows.
- **District 660 (Fulton County School District, SDU 02280)**: `002E=50829 002M=3840 009E=552824 009M=3799 001E=603653 001M=335` -> (all, all) 50,829 / 603,653 / rate 0.084202 / MOE 0.006361. (naturalized, all) `007E=2416 007M=484 014E=50702 014M=2732` -> 53,118; MOE 2,774.54; rate 0.045484; MOE 0.008797. MATCH on all 7 rows; SDU -> district_code join confirmed against the dimension.
- **Tract 13121011100 (Census Tract 111, Fulton)**: `002E=370 002M=153 009E=2071 009M=328 001E=2441 001M=356` -> (all, all) 370 / 2,441 / rate 0.151577 / MOE 0.058651. (naturalized, all) `007E=0 007M=14 014E=44 014M=38` -> universe 44; MOE sqrt(14^2+38^2)=40.50; rate 0.0; MOE 14/44 = 0.318182. MATCH on all 7 rows.

### 4c Sentinel year-attribution (Risk 3)

`N/A` — every `20[0-2][0-9]` literal in `transform.py` is in docstrings/prose;
the only year source is `FILE_RE`'s `vintage` group from the filename. The
full-coverage join (on `year` + geography + both categoricals) matched every
gold row to its filename-vintage bronze row, so `year` = filename vintage on
all 109,760 rows.

### 4d Aggregate-row reconciliation (Risk 4)

Aggregates COME FROM BRONZE (state, county, district and tract rows are each
published); the only derived values are horizontal (universe = below + above).
Feasibility screen run from bronze, independent of the gold quality checks:

| Vintage | County sum vs state (15 cells) | Tract sum vs state (15 cells) | District gap on 001 | Dropped-SDU 001 total |
|---|---|---|---|---|
| 2020 | exact on all 15 | exact on all 15 | 20,489 (0.200%) | 20,489 EQUAL |
| 2021 | exact | exact | 19,773 (0.191%) | 19,773 EQUAL |
| 2022 | exact | exact | 19,089 (0.182%) | 19,089 EQUAL |
| 2023 | exact | exact | 18,603 (0.176%) | 18,603 EQUAL |
| 2024 | exact | exact | 17,044 (0.160%) | 17,044 EQUAL |

So `county_rows_sum_to_state` / `tract_rows_sum_to_state` pass on substance,
not vacuously (no NULL counts exist to trip the guards), and the district
nesting gap is exactly Fort Stewart + Remainder of Georgia. No `.mean()` on any
percentage anywhere in the transform. PASS.

### 4e Dedup tie-break (Risk 5)

`N/A` — single era, one file per (vintage, level) (a second batch hard-fails),
`assert_no_natural_key_collisions` runs before `deduplicate_by_levels`; the
independent recompute produced exactly 109,760 distinct keys with no
duplicates.

### 4f Suppression semantics

Source suppression: `N/A` — minimum raw value across all 30 cells in all 20
files is 0; no annotation sentinel (<= -222,222,222) exists, matching the
bronze doc's scan. The topic's only mask is the §4b rate-MOE rule; traced
above (Atkinson 2020: computed 5.74 -> NULL; Lincoln 2020: computed exactly
1.0 -> served). Recomputed mask census: 5,601 = 2020 30+32+1029, 2021
30+38+1020, 2022 33+39+1094, 2023 40+44+1083, 2024 44+48+997 (counties /
districts / tracts; 0 at state) — identical to the manifest's 15 entries.
Every NULL `poverty_rate_moe` is either a NULL rate (zero universe) or one of
these masks: "rate present, MOE NULL, not a >1 mask" = 0 rows.

## Validation Cross-Read

- `_validation.json` (2026-09-23T21:12:56Z): **passed**, 26 pass / 0 fail /
  0 warning. `contract_parquet_schema` (20 files), `contract_quality_sql`
  (23 checks), `grain_uniqueness`, `foreign_keys` (180 / 159 / 2,796 keys
  resolve), `geography_nulling` x4, `null_rate_spikes` all pass.
- Contract `schema_hash`: `106cf9b88d70cd9cc36951ac565fc025061f719f3414b3868f729a119c9c273d`; `version: 1.0.0`.
- **§4b masking audit**: `_acs.null_moe_over_one` on `poverty_rate_moe` —
  recorded in `masked_values` (15 entries totalling 5,601, counts verified
  above), documented in the column `description` and `null_meaning`, range
  guard present via `unit: proportion` ->
  `poverty_rate_moe_within_unit_interval` [0, 1]. PASS. `_acs.null_sentinels`
  runs on all 30 raw cells before any sum; it recorded nothing because nothing
  qualifies (section correctly absent). PASS.
- **§15b coverage judgment**: 15 authored cross-column checks cover the three
  hierarchy identities (both counts), the sparse-axis structural fact, the
  7-rows-per-geography shape, rate reconciliation, below <= universe,
  MOE > 0 when present, count-MOE presence, county/tract exact additivity,
  district nesting with a gap bound, and one-FK-per-row. One obvious
  invariant is missing: the **completeness direction of the rate co-null
  rule** (valid universe => rate present). See Fix 1.
- **v1 parity (5d)**: `N/A — no v1 baseline`. Script output:
  `baseline entry present: False` / `DIFFERS from v1 / v1: None / now:
  7b6a678859b15d34b18b39a558ad5ddc3a032fcdc01fdfd41e342dcb766c9ed1` — the
  baseline predates every non-education domain, so this is "no entry", not a
  divergence.

## Cross-Era Consistency

- Single era (`acs5`, vintages 2020-2024); no overlap years.
- Cross-year NULL sweep (3c): no column ~100% NULL in any year; no column NULL
  in every year.
- State-level YoY continuity (3d): no adjacent-year ratio outside [0.67, 1.5]
  on any of the 7 rows for `num_below_poverty`, `num_poverty_universe` or
  `poverty_rate`. Series are smooth as expected for overlapping 5-year
  vintages (all-row rate 0.1428 -> 0.1392 -> 0.1353 -> 0.1348 -> 0.1339;
  noncitizen 0.1863 -> 0.1648; naturalized flat ~0.083).
- NULL-rate rows (zero universe): 7,153 total, all with `num_poverty_universe
  = 0` (0 exceptions); by level 0 state / 52 county / 77 district / 7,024
  tract; concentrated in `native/born_outside_us` (2,955), `noncitizen`
  (1,878), `naturalized` (1,493), `foreign_born` (632); 65 rows each on the
  three all-population rows = 13 tracts per year with an empty poverty
  universe. Consistent with the contract's "true absence" prose.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | `NAME`, bare `state`, and the 8 at-or-above cells are the only bronze columns not served; all documented, and the at-or-above cells are consumed into the universes. `require_columns` guards all 30 value columns. |
| Era routing | PASS | Single era; `FILE_RE` parses vintage + level; unknown level or second batch per (vintage, level) raises. |
| Filter logic logged + justified | PASS | Only filter is the SDU map (2 rows/year, `record_filtered` with the SDU ids; `SDU_LIMITATIONS` in prose; cap 5). |
| Normalization map completeness | PASS | 7-row design consumes all 15 pinned cells exactly once (import-time asserts; re-verified by hand). |
| `strict=False` casts | PASS | None — `cast(pl.Int64, strict=True)` on all 30 columns, justified (all-numeric source). |
| Dedup keys + tie-break | PASS | `DEDUP_KEYS` = geo keys + both categoricals; `sort_col="num_poverty_universe"` documented as moot; collision assert precedes it. |
| Year extraction | PASS | Filename vintage only. |
| §4b masking (5b) | PASS | Recorded, described, range-guarded (see Validation Cross-Read). |
| Co-null completeness (5c) | MEDIUM | Only "no rate without valid components" is authored; "valid components => rate" is not. Fix 1. |

## Required Fixes

### Fix 1: Author the completeness direction of the rate co-null rule
- **Severity**: MEDIUM
- **Issue**: The contract enforces `poverty_rate_null_without_valid_components` (rate present => universe > 0 and below non-NULL) but nothing enforces the converse: a row with `num_poverty_universe > 0` and `num_below_poverty` non-NULL must carry a non-NULL `poverty_rate`. A regression that silently NULLed the key metric on valid rows (a changed `pl.when` guard, a strict-cast surprise on a future vintage) would pass every authored check and the validator; `null_rate_spikes` only catches large shifts and `rate_reconciles_with_components` is gated on `poverty_rate IS NOT NULL`. Un-authored invariants are unenforced forever (§15b).
- **Evidence**: Current gold satisfies the invariant — `NULL rate with universe != 0` = 0 rows and `universe == 0 with rate NOT NULL` = 0 rows across 109,760 rows — so this is an enforcement gap, not a data defect. The contract's 23 quality checks contain no `WHERE ... num_poverty_universe > 0 ... AND poverty_rate IS NULL` predicate (verified by reading every authored query). The approved sibling `census/poverty` contract has the same gap, so this is not a regression relative to the domain, but this topic already authors the other half under a name (`poverty_rate_null_without_valid_components`, "Co-null rule") that reads as if it were the biconditional.
- **Location**: `QUALITY_CHECKS` in `src/etl/census/acs/poverty_by_nativity/transform.py` (next to `poverty_rate_null_without_valid_components`).
- **Suggested fix**: Add a `consistency` check, e.g. `poverty_rate_present_with_valid_components`: `SELECT COUNT(*) FROM {object} WHERE num_poverty_universe IS NOT NULL AND num_poverty_universe > 0 AND num_below_poverty IS NOT NULL AND poverty_rate IS NULL`, `mustBe: 0`, with a description stating the biconditional (rate is NULL iff the universe is zero/NULL or the below count is NULL). Authored checks sit outside `schema_hash` — no `version` bump. Re-run the transform (it re-emits the contract and re-validates).

## Notes

- `schema_hash` `106cf9b88d70cd9cc36951ac565fc025061f719f3414b3868f729a119c9c273d`; validation 26 pass / 0 fail / 0 warning; 23 contract quality checks pass; manifest `generated_at` 2026-09-23T21:10:15Z, transform mtime one second earlier — FRESH; `read_loss` section absent (zero events).
- **MOE derivation is Census-documented but internally asymmetric, by design and disclosed**: the (all, all) row serves the published total margin (state 2024: 1,959) while the six sub-group universes use quadrature (native 2024: 28,901 — wider than the total it is 89% of). The transform, column description and `limitations` all say so. The effect on the key metric's margin is small at state grain (all 0.001789 vs native 0.001808) but the overstated denominator margin pushes more small cells into the addition-form fallback: 1,875 of 102,607 rateable rows (1.8%) take it — 1,499 are rate = 1.0 cells (1,487 of those then masked), 376 have rate < 1 (357 served, e.g. Rockdale 2020 foreign_born 193/447: MOE 0.225 vs ~0.157 had the subtraction form applied). These are conservative (wider), not wrong, values under the handbook method, and B17025 publishes no per-nativity totals that would allow a tighter derivation. No action; recorded so the reviewers and the fix loop do not re-litigate it.
- 12 rows serve `poverty_rate = 1.0` with a non-NULL margin (0.49-0.999, all tract cells with universe 30-169 where the addition form stays <= 1.0), e.g. 2024 tract 13175951002 foreign_born 169/169 MOE 0.999. Legitimate under the mask rule (> 1 only); the contract's `null_meaning` and `limitations` describe the degenerate-cell behaviour accurately.
- `masked_values` carries 15 entries (one per year x level file) rather than 5 consolidated per-year entries; the counts sum correctly and the reason string is uniform — cosmetic only.
- The structure doc's Gold Schema Classification proposed a single 7-value `nativity` categorical; the transform's two-axis cross follows the later topic guidance (2026-09-23) and the shared `_nativity.py` vocabulary. Every proposed group remains addressable (see Column Coverage); the served `dependent_filter` custom property documents the sparse axis for the planner and the Data Explorer.
- No `demographic` column: Risk 1 and the demographics-dimension exclusivity promise do not apply. The `citizenship_status` hierarchy is a domain-level convention shared by 11 sibling topics, not this topic's decision.

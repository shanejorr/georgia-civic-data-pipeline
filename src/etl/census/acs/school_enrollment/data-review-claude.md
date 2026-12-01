# Data Review: school_enrollment

**Date**: 2026-09-05
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Every served value reproduces from bronze: an independent re-implementation of the
24-cell sums, the Census zero-estimate MOE rule, the ratio MOE with the addition
fallback at radicand <= 0, the > 1.0 mask, and the SDU map (written without importing
`_acs`) matched all 47,040 gold rows with **0 mismatches on all six metrics**, and
reproduced the manifest's `pct_of_school_age_population_moe` mask exactly (220 rows:
42/52/50/39/37 by year; 455 under plain quadrature, i.e. today's change is confirmed as
the cause of the mask shrinking). All 24 pinned B14003 cells were verified semantically
against the live 2020 and 2024 variable labels (no drift), the four-level rollups tie
out exactly (counties and tracts sum to the state; districts sum to the state minus the
two dropped SDUs to the child), and bronze holds no sentinels, nulls, or non-numeric
cells. v1 parity: **N/A - no v1 baseline** (census domain). One Required Fix (MEDIUM):
the contract's stated key-metric null semantics (`NULL when the geography has no
school-age children`) are not enforced by any quality check. One judgment call: the
418 tract rows with share = 1.0 serve (or NULL) a margin an order of magnitude wider
than the mathematically equivalent complement margin their own sibling rows carry.

## Manifest Verification

### Categorical maps

| Column | Entries | Bronze seen | Unmapped | Status |
|--------|---------|-------------|----------|--------|
| school_type | 3 | 3 (all 3 documented cell groups) | 0 | PASS |

Contract cross-check (2c): `gold_values_produced` = `[not_enrolled, private, public]` =
contract `enum` exactly. Completeness (2a): the structure doc's Era 1 table lists three
cell groups; all three appear in `bronze_values_seen`. Unmapped (2d): 0.

### Full map review - every entry, semantically (2b)

Verified against `https://api.census.gov/data/2024/acs/acs5/groups/B14003.json`
(fetched during this review) and the 2020 vintage group file; the 24 pinned cells have
**identical labels in 2020 and 2024** (drift check printed `NONE`).

| Bronze cell group | Gold | Census labels (each cell = Total!!{Sex}!!{branch}!!{age}) | Correct? |
|---|---|---|---|
| B14003_004+005+006+007 + B14003_032+033+034+035 | `public` | Male / Female, "Enrolled in public school", ages 3-4, 5-9, 10-14, 15-17 | YES |
| B14003_013+014+015+016 + B14003_041+042+043+044 | `private` | Male / Female, "Enrolled in private school", ages 3-4, 5-9, 10-14, 15-17 | YES |
| B14003_022+023+024+025 + B14003_050+051+052+053 | `not_enrolled` | Male / Female, "Not enrolled in school", ages 3-4, 5-9, 10-14, 15-17 | YES |

The three branches are the complete, mutually exclusive enrollment split of B14003 for
these ages (the adult cells 008-011, 017-020, 026-029 and their female twins are
deliberately excluded per the documented 3-17 scoping), so `school_type` partitions the
derived denominator by construction. Risk 7 (semantically wrong mapping): **PASS**.

### 2e Asian/PI conflation, 2f mutual exclusivity

`N/A` - no `demographic` column (the skill script printed `SKIP: no demographic
column`; the validator's `demographics` check was skipped for the same reason).

### Row-count reconciliation (3a, 3b)

| Year | Bronze rows | Filtered (explicit) | Expected gold (bronze - filtered) x 3 | Gold | Parquet | Match |
|------|-------------|---------------------|----------------------------------------|------|---------|-------|
| 2020 | 3,138 (159 co + 182 dist + 1 st + 2,796 tr) | 2 | 9,408 | 9,408 | 9,408 | YES |
| 2021 | 3,138 | 2 | 9,408 | 9,408 | 9,408 | YES |
| 2022 | 3,138 | 2 | 9,408 | 9,408 | 9,408 | YES |
| 2023 | 3,138 | 2 | 9,408 | 9,408 | 9,408 | YES |
| 2024 | 3,138 | 2 | 9,408 | 9,408 | 9,408 | YES |

Expansion factor 2.998 is constant across years (three `school_type` rows per bronze
geography row, minus the two dropped SDU rows). Parquet total 47,040 = manifest
`total_gold`. Per level per year: 477 county, 540 district, 3 state, 8,388 tract rows.
The two explicit drops per year are SDU `00003` = `'Fort Stewart School District,
Georgia'` and `99999` = `'Remainder of Georgia, Georgia'` (quoted from every
`acs5_{v}_districts_b1.json`), each carrying a school-age population of 2,301-2,469 and
3,110-4,016 respectively - matching the `SDU_LIMITATIONS` prose ("e.g. the Fort Stewart
military district"). All five vintages the structure doc lists are present.

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| filename vintage | `year` (Int32) | MAPPED |
| `state` + `county` (counties files) | `county_fips` | MAPPED |
| `school district (unified)` -> SDU map | `district_code` | MAPPED (180 of 182 SDUs; 2 documented drops) |
| `state` + `county` + `tract` (tracts files) | `tract_geoid` | MAPPED |
| TYPE_CELLS group | `school_type` | MAPPED |
| sum of the 8 type cells (E) | `num_in_school_type` | MAPPED |
| zero-rule quadrature of the 8 type cells (M) | `num_in_school_type_moe` | MAPPED |
| sum of all 24 cells (E) | `num_school_age_population` | MAPPED |
| zero-rule quadrature of all 24 cells (M) | `num_school_age_population_moe` | MAPPED |
| derived num/den | `pct_of_school_age_population` | MAPPED |
| derived ratio MOE | `pct_of_school_age_population_moe` | MAPPED |
| `NAME` | - | CORRECTLY EXCLUDED (names live in dimensions; FK check resolves all 180/159/2,796 keys) |
| `state` alone | - | CORRECTLY EXCLUDED (constant `13`) |
| (internal) `detail_level` | - | CORRECTLY EXCLUDED at export (contract_parquet_schema passes on all 20 files) |

No gold column lacks a bronze origin. `require_columns` hard-fails on any missing pinned
cell, so an unhandled rename cannot silently NULL a column.

**Contract prose fidelity** (contradictions only): none found. Year range 2020-2024,
0-1 share scale, the Fort Stewart drop, the 2020 tract boundaries, and every
`not_in_gold` claim agree with `bronze-data-structure.md`. `suppressed_to_null: true`
with "annotation sentinel" null_meanings is defensive prose for a mask that never fired
(bronze doc: "Zero JSON nulls and zero annotation sentinels"); not a contradiction. See
Notes for a LOW terminology nit ("ratio formula").

## Value-Level Spot Checks

All traces recompute from the quoted bronze cells with my own implementation. Every
trace is MATCH to full float precision.

**4a - global max `num_in_school_type` / `num_in_school_type_moe` (state 2021 public)**
`acs5_2021_states_b1.json`, NAME=`Georgia`: public cells (E,M) 004=(41780,1941)
005=(294956,3701) 006=(335181,4109) 007=(194414,1853) 032=(39063,1690)
033=(282637,4471) 034=(321363,4397) 035=(188852,1701). Expected sum 1,698,246; zero-rule
MOE (no zero cells) = sqrt(sum of squares) = 9102.489934. Gold: 1698246 /
9102.489934078478 / den 2164352 / den_moe 11161.915337432012 / pct 0.7846440874682122 /
pct_moe 0.0011458456965232136 -> **MATCH**.

**4a - global max `num_school_age_population` (state 2023)**: 2,173,746 with MOE
11790.17 - the state row, consistent with the state 2024 bronze quoted below.

**4a - global min `pct_of_school_age_population_moe` (county 13057, 2022, public)**
`acs5_2022_counties_b1.json`, NAME=`Cherokee County, Georgia`: 24 cells quoted in the
review run (e.g. 004=(747,236) 005=(6577,646) ... 053=(126,71)); expected den 54,885,
den_moe 1913.956635, public 42,369, num_moe 1477.608541, pct 0.7719595517901066,
pct_moe 0.0003306308872774122. Gold identical -> **MATCH**. The tiny margin is genuine:
the "-" radicand is small because p^2 * MOE_den^2 nearly equals MOE_num^2.

**4a - global max `pct_of_school_age_population` = 1.0 (tract 13021010100, 2020)**
`acs5_2020_tracts_b1.json`, NAME=`Census Tract 101, Bibb County, Georgia`: public
cells 004=(8,15) 005=(79,63) 006=(80,69) 007=(15,26) 032=(0,14) 033=(116,91)
034=(100,93) 035=(18,28); all 16 private/not-enrolled cells = (0,14). Expected den 416,
den_moe = sqrt(15^2+63^2+69^2+26^2+91^2+93^2+28^2 + 14^2) = 165.954813 (one 14 for all
seventeen zero cells - the zero rule), public num_moe identical (same non-zero cells,
one zero cell) -> radicand exactly 0 -> fallback sqrt(2)*165.95/416 = 0.5641719890990899;
private/not_enrolled: 0 of 416, MOE 14/416 = 0.03365384615384615. Gold identical ->
**MATCH** (and this row is the cleanest illustration of the Judgment Call below).

**4a - global max `pct_of_school_age_population_moe` = 1.0 exactly (tract 13121003600, 2022)**
`acs5_2022_tracts_b1.json`, NAME=`Census Tract 36; Fulton County; Georgia`: only
035=(14,22) is non-zero; the other 23 cells are (0,14). den 14, den_moe
sqrt(22^2+14^2) = 26.076810; private and not_enrolled 0/14 with MOE 14 -> 14/14 = 1.0
(served, since the mask is strictly > 1.0); public 14/14 -> radicand 0 -> fallback
2.6342 -> NULL. Gold: 1.0 / 1.0 / NULL -> **MATCH**.

**4a - global min `num_school_age_population` = 0 / min count MOE = 14 (tract 13017960501, 2020)**
`acs5_2020_tracts_b1.json`, NAME=`Census Tract 9605.01, Ben Hill County, Georgia`: all
24 cells (0,14). Expected den 0, den_moe 14 (largest zero margin, not sqrt(24)*14 =
68.6), all pct/pct_moe NULL. Gold: 0 / 14.0 / NULL / NULL -> **MATCH**.

**Largest masked cell (tract 13121011643, 2024, public)** - the boundary case of today's
change: `acs5_2024_tracts_b1.json`, NAME=`Census Tract 116.43; Fulton County; Georgia`:
005=(478,487) 007=(84,103) 033=(168,142), all other 21 cells (0,14). den 730, den_moe =
num_moe = sqrt(487^2+103^2+142^2+14^2) = 517.820432 -> radicand 0 -> fallback
sqrt(2)*517.82/730 = 1.0032 -> NULL; siblings 0/730 with MOE 14/730 = 0.0192. Gold: NULL
/ 0.019178082191780823 / 0.019178082191780823 -> **MATCH**.

**4b - ordinary traces, one per level**
- State 2024 (`acs5_2024_states_b1.json`, NAME=`Georgia`): public cells sum 1,678,235,
  private 279,178, not_enrolled 213,554, den 2,170,967 - identical to the structure
  doc's Summary figures and to gold (pct 0.773036) -> MATCH.
- County 13121 2023 (`acs5_2023_counties_b1.json`, NAME=`Fulton County, Georgia`):
  expected den 191,607 / den_moe 4122.153321; public 138,906 / 3271.027056 /
  0.724952637429739 / 0.0069420507858927935; private 37,477 / 2030.069703 /
  0.19559306288392386 / 0.00972351902173583; not_enrolled 15,224 / 1473.549117 /
  0.07945429968633713 / 0.0074981038490420536. Gold identical -> MATCH.
- District 628 2022 (`acs5_2022_districts_b1.json`, SDU `01110`, NAME=`Cherokee
  County School District, Georgia`; dim: 628 = Cherokee County, district_census_id
  01110, standard): all 24 cells identical to the Cherokee County county row (a
  county-coextensive district), gold identical to the county trace above -> MATCH, and
  the SDU map landed on the right district.
- Tract: the four tract traces above.

**4c - sentinel year-attribution**: `N/A`. The only year-bearing literals in
`transform.py` are prose (lines 403, 418-421, 449, 559: description text, an `example`,
and `source_url`); `year` is parsed from the filename by `FILE_RE`. No bronze `NAME`
contains a year string. The full-row join (year included in the key) matched 47,040 of
47,040 rows, so every gold `year` equals its file's vintage.

**4d - aggregate reconciliation (aggregates come from bronze; feasibility screen)**:
- Counties vs state: sum of the 159 county counts equals the state count **exactly**
  (ratio 1.000000) for every year x school_type.
- Tracts vs state: sum of the 2,796 tract counts equals the state **exactly** for every
  year x school_type.
- Districts vs state: ratio 0.9949-0.9978; the shortfall is exactly the two dropped
  SDUs - 2024: state den 2,170,967 - district sum 2,165,540 = 5,427 = Fort Stewart
  2,317 + Remainder 3,110; 2020: 2,128,190 - 2,121,705 = 6,485 = 2,469 + 4,016.
- No derived rows exist, so no `.mean()`-on-percentage risk. Risk 4: **N/A / PASS**.

**4e - dedup tie-break**: `N/A` - single era (one pinned pull per vintage x level);
`assert_no_natural_key_collisions` ran on the combined frame; `sort_col` is documented
as moot.

**4f - suppression semantics**: `N/A` with evidence: a full scan of all 20 bronze files
found 753,120 value cells, 0 JSON nulls, 0 non-numeric, 0 values <= -222,222,222, 0
malformed rows. The defensive `null_sentinels` mask never fired (no `masked_values`
entry for the raw cells, consistent).

## Validation Cross-Read

`_validation.json` (2026-09-05T23:34:32Z): **22 pass / 0 fail / 0 warning**;
`contract_parquet_schema` (20 files), `contract_quality_sql` (all 15 contract quality
checks), `grain_uniqueness`, and `foreign_keys` (180 districts, 159 counties, 2,796
tracts all resolve) all pass; `null_rate_spikes` pass; `demographics` skipped (no
column). Contract `schema_hash`:
`f3fe93a3fe9738ca2caba7c6838087a0123ddc9854873373b71b3b03a16586ef`.

**5b - section 4b masking audit**
| Helper | Manifest `masked_values` | Contract description | Range guard | Verdict |
|---|---|---|---|---|
| `_acs.null_moe_over_one` on `pct_of_school_age_population_moe` | 5 entries, 42+52+50+39+37 = 220, reason "derived proportion MOE exceeds 1.0 (degenerate small-sample cell)", one year each | `null_meaning` names all three NULL causes (masked component, zero population, margin > 1.0) and the column description + `limitations` say "a margin above 1.0 is NULLed" | `unit: proportion` -> `pct_of_school_age_population_moe_within_unit_interval` [0,1] check present | PASS - the count is independently reproduced (220) and equals the gold rows with a share but no margin (220, all tracts) |
| `_acs.null_sentinels` on the 48 raw cells | no entry (0 events - section omitted by design) | `null_meaning` on both count MOEs and the share MOE | count unit >= 0 checks | PASS (defensive; never fired) |

NULL-pattern audit: `pct` NULL on exactly the 333 rows (111 tract-years) with
`num_school_age_population == 0` - 0 rows NULL with a non-zero denominator and 0 rows
non-NULL with a zero denominator. `pct_moe` NULL = 333 (zero denominator) + 220 (mask)
= 553, i.e. 108/118/116/108/103 by year, all tracts.

**5c - section 15b coverage judgment**: the seven authored checks (partition of the
denominator, shares sum to 1, share = num/den, count <= denominator, margin <=
denominator margin, denominator constant per geography, at most one FK) plus the eight
auto-derived unit checks cover the partition, reconciliation, subset, and structural
invariants well. One documented invariant is unenforced: the key metric's null
semantics ("NULL when the geography has no school-age children"), which is exactly a
co-null invariant - `pct IS NULL <=> num_school_age_population = 0`. It holds today
(0/0 violations) but only `null_rate_spikes` (coarse) would notice a regression. -> Fix 1.

**5d - v1 parity**: `N/A - no v1 baseline`. Script output verbatim:
```
entry present in v1 baseline: False
DIFFERS from v1
  v1:  None
  now: 932facef024120273690db8736c6ba5468f87359983bb3266f26c17d1bf61e88
```
(`docs/rebuild/v1-baseline.yaml` predates the census domain; the "DIFFERS" line is the
script's rendering of an absent entry, not a divergence.) The topic is `approved: false`
with no `approved_gold_sha256`, so there is no drift baseline either - not a defect.

## Cross-Era Consistency

- **Overlap years / era boundaries**: none - single era, one file per (vintage, level).
- **3c cross-year NULL sweep**: 0 flags. Every count and count-MOE column is 0% NULL in
  every year; `pct` is 0.70-0.73% NULL and `pct_moe` 1.09-1.25% NULL uniformly across
  years (zero-population tracts + the mask). Risk 2 (era-localized rename): **PASS**.
- **3d state-level continuity, all adjacent pairs**: public 1.012 / 0.988 / 1.005 /
  0.995; private 1.035 / 1.019 / 1.048 / 1.025; not_enrolled 1.034 / 1.002 / 1.012 /
  0.998. No > 10x jumps, no 1.5-2x shift-and-revert. County-level YoY on the count
  metric: median 1.001, IQR 0.94-1.09; the 12 ratios outside [0.5, 2] are all tiny
  cells (max: county 13065 private 2 -> 30), i.e. ACS sampling noise in small counties,
  not scale drift. County public share 0.54-0.99 (mean 0.80) matches the structure
  doc's "typically 0.70-0.90".
- **Effect of today's zero-cell rule** (measured, for the record): it changed the
  denominator margin on 45,186 of 47,040 rows and the type margin on 35,620; mean
  shrink of the denominator margin is 4.8% at tracts (max 79.6% for near-empty tracts),
  1.1% at counties/districts, 0% at the state (no zero cells). Zero-estimate margins in
  bronze are 14/20/22-23 at tracts and 14/20/23/27/30/33-34 at counties and districts,
  so "largest zero margin" is a real selection, not a constant.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | `require_columns` hard-fails on any missing pinned E/M column; `harmonize_columns` to `STANDARD_COLUMNS` drops only `_cells` (explicit) and `detail_level` (export). |
| Era routing | PASS | Single era; `FILE_RE` rejects unknown names, unknown levels raise; 20 files, 5 vintages x 4 levels all processed (manifest `files_processed`). |
| Filter logic logged + justified | PASS | Only filter is `sdu_to_district_code` (2 SDUs/yr, recorded via `record_filtered` with the codes; capped at 5). Verified identities: Fort Stewart, Remainder of Georgia. |
| Normalization map completeness | PASS | `TYPE_CELLS` = the structure doc's three cell groups; verified against 2020 and 2024 Census labels. |
| `strict=False` casts | PASS | Raw cells cast `strict=True`; bronze has 0 non-numeric cells so nothing could be silently NULLed. |
| Dedup keys + tie-break | PASS | `DEDUP_KEYS` = geo keys + `school_type`; `assert_no_natural_key_collisions` precedes dedup; tie-break moot (documented). |
| Year extraction | PASS | Filename vintage -> `year`; verified for all 47,040 rows via the key join. |
| Section 4b masks (5b) | PASS | Single active mask recorded, reproduced, documented, range-guarded. |
| MOE math (`_acs.moe_sum` zero rule, `_acs.moe_ratio` fallback) | PASS (numerics) / see Judgment Call 1 (design) | Independent re-implementation matches every row; the rule matches the Census "largest MOE among zero estimates" guidance; `moe_ratio` takes the "-" form on 45,674 rows, the "+" fallback on 405 (radicand exactly 0, all p = 1 tracts) + 658 (radicand < 0, Census-documented case, e.g. Cook County 2020 public 3,020/3,673 with margins 243/302). |

## Required Fixes

### Fix 1: Author a quality check enforcing the key metric's documented NULL semantics
- **Severity**: MEDIUM
- **Issue**: The contract serves "`pct_of_school_age_population` ... NULL when the geography has no school-age children" (and the `null_meaning` of its margin repeats "the school-age population is zero"), but no quality check enforces the co-null invariant `pct IS NULL <=> num_school_age_population = 0`. `share_reconciles_with_components` is NULL-guarded (it only inspects non-NULL shares) and `type_counts_partition_school_age_population` inspects counts only, so a regression that NULLed a handful of shares with a positive denominator - or served 0.0 shares over a zero denominator - would pass validation. Section 15b: an un-authored invariant is unenforced forever.
- **Evidence**: Executed on current gold: `pct NULL & den != 0: 0`, `pct not NULL & den == 0: 0`, `pct NULL rows: 333, of which den == 0: 333` - the invariant holds today, so this is an enforcement gap, not a data defect. Contract `quality` list (15 checks) contains no check referencing the NULL state of `pct_of_school_age_population`.
- **Location**: `QUALITY_CHECKS` in `src/etl/census/acs/school_enrollment/transform.py`
- **Suggested fix**: Add `{"name": "share_null_iff_zero_school_age_population", "dimension": "consistency", "query": "SELECT COUNT(*) FROM {object} WHERE (pct_of_school_age_population IS NULL) <> (num_school_age_population IS NULL OR num_school_age_population = 0)", "mustBe": 0}` with a description quoting the null semantics; re-run the transform (contract re-emits; `schema_hash` is unaffected by quality checks).

## NEEDS_JUDGMENT

### Judgment Call 1: Share = 1.0 rows serve a margin an order of magnitude wider than the complement margin their sibling rows carry
- **Severity if confirmed**: MEDIUM (MOE column only, never the headline; 418 tract rows = 0.9% of gold; but the served values are internally inconsistent within a geography and Data Talk narrates margins)
- **Suspicion**: When a tract's whole school-age population sits in one `school_type` (p = 1.0; 418 rows, all tracts, 405 of them with `num_moe == den_moe` -> radicand exactly 0), today's `moe_ratio` fallback yields `sqrt(2) * MOE / den`: 246 rows serve a margin of median 0.61 (range 0.12-0.996) and 172 are masked to NULL. In the same geography the two sibling rows (0 of N children) serve `14 / N` - median 0.056. Mathematically MOE(p) = MOE(1 - p), and 1 - p is exactly the sum of those sibling shares, so the geography's own served numbers bound the p = 1 share within roughly +/- 0.03-0.06 while the p = 1 row says +/- 0.6 or "no margin derivable". The Census approximation is simply asymmetric (computing via the zero complement gives `sqrt(MOE_0^2 - 0) / N`; computing via the full numerator gives radicand 0), and the transform picks the wide side.
- **Evidence available**: Tract 13121011643 (2024): public 730/730, margins 517.82 = 517.82 -> fallback 1.0032 -> NULL; private and not_enrolled 0/730 -> 0.0192 each (bronze cells quoted in the spot checks). Tract 13021010100 (2020): public 416/416 -> 0.564 served; siblings 0/416 -> 0.0337 each. Across all 418 p = 1 rows the served (or would-be-served) margin divided by the complement-derived margin has median 13.7x, IQR 7.4x-21.9x, min 1.4x. Largest served p = 1 margins: Houston Co. tract 211.25 (2023) 1,374 children -> 0.419 vs complement 0.0146; Fulton tract 105.39 (2020) 1,332 -> 0.585 vs 0.0105. 172 of the 220 masked rows are p = 1 rows (den 6-730, median 71); the remaining 48 (38 at p = 0 with den 6-17, 10 with 0 < p < 1 and den 9-107) are genuinely degenerate.
- **Why uncertain**: The current behaviour is exactly what the shared helper now documents and what `src/etl/census/CLAUDE.md` prescribes ("falling back to the addition form whenever the radicand is <= 0"), the fallback is the Census-documented recourse, and today's change was a deliberate decision about this very case. Deriving the p = 1 margin from the complement is statistically better grounded (it is the same quantity the sibling rows already serve) but is a convention choice, not a Census-published formula, and it would apply to every ACS topic sharing `_acs.moe_ratio` (a fix here alone would make school_enrollment inconsistent with its siblings). It would also un-mask most of the 172 p = 1 rows (complement margin > 1 only when N < 14), changing the served mask again.
- **Location**: `_acs.moe_ratio` (shared, `src/etl/census/acs/_acs.py`) and its call in `transform_file` in `src/etl/census/acs/school_enrollment/transform.py`; `null_meaning` / description of `pct_of_school_age_population_moe`.
- **If confirmed, suggested fix**: Either (a) in `moe_ratio` (or the caller), when `num == den` derive the margin from the complement - `MOE_p = moe_sum(zero rule over the non-member cells) / den`, equivalently `min(fallback, MOE(1 - p))` - and document "share = 1 margins are derived from the zero complement" in the column description; or (b) keep the fallback and add one sentence to `pct_of_school_age_population_moe`'s description/null_meaning stating that a share of exactly 1.0 carries the addition-form margin (or NULL) and that the sibling rows' margins bound it more tightly. Option (b) is the zero-risk documentation route; option (a) is the accuracy route and should be decided at the `_acs` level for all ACS topics.

## Notes

- Contract `schema_hash`: `f3fe93a3fe9738ca2caba7c6838087a0123ddc9854873373b71b3b03a16586ef`; current gold sha256 `932facef024120273690db8736c6ba5468f87359983bb3266f26c17d1bf61e88` (no approved baseline - topic is `approved: false`).
- Validation: 22 pass / 0 fail / 0 warning; 15 contract quality checks pass; manifest `generated_at` 2026-09-05T23:34:32Z, transform mtime 21:23Z (FRESH); `read_loss` absent (0 events).
- Independent recomputation (scratchpad script, no `_acs` import): 47,040/47,040 rows matched; 0 mismatches on `num_in_school_type`, `num_school_age_population`, both count MOEs, the share, and the share MOE at 1e-9 tolerance. Mask reproduced: 220 (zero rule) vs 455 (plain quadrature, i.e. the pre-change figure).
- Contract `value_coverage` rows = 15,569 per `school_type` value = (47,040 - 333 NULL-share rows) / 3 - correct.
- Manifest `filtered: 0` vs `filtered_explicit: 2` per year reflects the manifest's field semantics (`record_filtered` events land in `filtered_explicit`); the reconciliation above uses the explicit count.
- LOW terminology nit (not bronze-refuted, so not a Required Fix): the served prose says the share margin uses "the Census ratio formula". In Census usage the "-" form is the *proportion* formula and the "+" form is the *ratio* formula; the primary path here is the proportion form with the ratio form as fallback. Consider "Census proportion-MOE formula (ratio-form fallback when the radicand is not positive)" in the `pct_of_school_age_population_moe` description and `limitations` - it would also close the gap noted in Judgment Call 1(b).
- Two other reviews (`data-review-codex.md`, `data-review-kimi.md`) are being written alongside this one; they were not read.

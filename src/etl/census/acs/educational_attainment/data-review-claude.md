# Data Review: educational_attainment

**Date**: 2026-09-03
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Gold is numerically faithful to bronze: every value-level trace I ran reproduced
the gold cell exactly from the raw B15003 API JSON, the six-bucket collapse map is
semantically correct against the Census Bureau's own published variable labels
(fetched live from `api.census.gov/data/2024/acs/acs5/groups/B15003.json`), and the
aggregate reconciliations are *exact* rather than approximate — the state row equals
the sum of the 159 counties for all 6 buckets × 5 years (0.0000% diff, 30/30), every
county equals the sum of its tracts (4,770/4,770 bucket-years and 795/795 universe-
years, max abs diff 0), and the state total minus the sum of gold district rows equals
the bronze totals of the two documented dropped SDUs to the person in all 18 sampled
bucket-years. **v1 parity: N/A — `docs/rebuild/v1-baseline.yaml` has no entry for
`census/acs/educational_attainment`** (the baseline predates every non-education domain).
The two fixes are prose/documentation defects, not value defects: the served contract
`limitations` and the `num_in_attainment_level_moe` description assert the margin is
"an approximation, not a published margin" when for the `associate` and `bachelors`
levels (single-cell buckets) it *is* the published margin carried through unchanged —
33.3% of gold rows — and `bronze-data-structure.md`'s suppression scan documents 3
sentinel cells across "all 20 files" when the bronze actually holds 40 files and 6
sentinel cells (the transform found and masked all 6 correctly).

## Manifest Verification

### Categorical map table

| column | entries | bronze seen | unmapped | status |
|--------|---------|-------------|----------|--------|
| attainment_level | 6 | 6 | 0 | PASS |

**2a Completeness.** `bronze-data-structure.md` § Era 1 documents exactly one
categorical axis — the derived bucket collapse — with six buckets and their member
cells. The manifest's `bronze_values_seen` contains all six joined member-cell keys
and nothing else. There is no in-file categorical label column in this source
(bronze doc: "No in-file categorical label columns"), so there is no documented
bronze value the transform failed to encounter. PASS.

**2b Correctness — every map entry verified semantically.** Ground truth is the
Census Bureau's own label for each variable, fetched live during this review:

```
B15003_001E | Estimate!!Total:                                        (concept: Educational
B15003_002E | Estimate!!Total:!!No schooling completed                 Attainment for the
B15003_003E | Estimate!!Total:!!Nursery school                         Population 25 Years
B15003_004E | Estimate!!Total:!!Kindergarten                           and Over)
B15003_005E | Estimate!!Total:!!1st grade
B15003_006E | Estimate!!Total:!!2nd grade
B15003_007E | Estimate!!Total:!!3rd grade
B15003_008E | Estimate!!Total:!!4th grade
B15003_009E | Estimate!!Total:!!5th grade
B15003_010E | Estimate!!Total:!!6th grade
B15003_011E | Estimate!!Total:!!7th grade
B15003_012E | Estimate!!Total:!!8th grade
B15003_013E | Estimate!!Total:!!9th grade
B15003_014E | Estimate!!Total:!!10th grade
B15003_015E | Estimate!!Total:!!11th grade
B15003_016E | Estimate!!Total:!!12th grade, no diploma
B15003_017E | Estimate!!Total:!!Regular high school diploma
B15003_018E | Estimate!!Total:!!GED or alternative credential
B15003_019E | Estimate!!Total:!!Some college, less than 1 year
B15003_020E | Estimate!!Total:!!Some college, 1 or more years, no degree
B15003_021E | Estimate!!Total:!!Associate's degree
B15003_022E | Estimate!!Total:!!Bachelor's degree
B15003_023E | Estimate!!Total:!!Master's degree
B15003_024E | Estimate!!Total:!!Professional school degree
B15003_025E | Estimate!!Total:!!Doctorate degree
```

| # | bronze key (joined member cells) | gold value | correct? |
|---|----------------------------------|------------|----------|
| 1 | `B15003_002+…+B15003_016` (15 cells: "No schooling completed" … "12th grade, no diploma") | `less_than_hs` | **YES** — every member label is a schooling level below a high-school credential; the band stops at 016 ("12th grade, no diploma") and does not reach 017 ("Regular high school diploma"). No off-by-one at either edge. |
| 2 | `B15003_017+B15003_018` ("Regular high school diploma", "GED or alternative credential") | `hs_grad` | **YES** — and the inclusion of 018 (GED) is disclosed in both the `attainment_level` column description and the served `limitations` ("hs_grad includes GED and other alternative credentials, not just regular diplomas"), which is the disclosure this merge requires. |
| 3 | `B15003_019+B15003_020` ("Some college, less than 1 year", "Some college, 1 or more years, no degree") | `some_college` | **YES** — both labels carry "no degree"; neither is a credential. Correctly excludes 021 (associate). |
| 4 | `B15003_021` ("Associate's degree") | `associate` | **YES** — 1:1, no aggregation. |
| 5 | `B15003_022` ("Bachelor's degree") | `bachelors` | **YES** — 1:1, no aggregation. |
| 6 | `B15003_023+B15003_024+B15003_025` ("Master's degree", "Professional school degree", "Doctorate degree") | `graduate` | **YES** — all three are post-baccalaureate; the contract description spells out the membership ("graduate (master's, professional, or doctorate)"). Note this bucket spans the b1/b2 request-batch boundary (025 is alone in b2); the merged frame is the unit of work, verified below. |

Partition audit of the map itself (executed): the 24 member cells cover
`B15003_002`–`B15003_025` **exactly once each** (`covers 002-025 exactly once: True`),
and `TOTAL_CELL = B15003_001` does not overlap any bucket (`overlaps a bucket: False`).
So the collapse is a true partition of the published table, with no dropped cell and
no double-counted cell.

**2c Contract cross-check.** `gold_values_produced` =
`['associate','bachelors','graduate','hs_grad','less_than_hs','some_college']`;
the contract's `attainment_level.enum` is the identical six-element sorted list.
PASS.

**2d Unmapped.** `unmapped_count: 0`, `unmapped_values: []`. PASS.

**2e Asian/PI conflation (Risk 1).** Executed:

```
$ uv run python -c "... 2e script, $0=census $2=educational_attainment ..."
SKIP: no demographic column
```

**N/A** — B15003 has no race iteration; the topic's only breakdown axis is
`attainment_level`. There is no `demographic` column and no `pct_asian`-style column
in the gold schema (`['year','county_fips','district_code','tract_geoid',
'attainment_level','attainment_rate','attainment_rate_moe','num_in_attainment_level',
'num_in_attainment_level_moe','num_adults_25_plus','num_adults_25_plus_moe']`).

**2f Demographic mutual exclusivity (Risk 6).** **N/A** — no demographic column.
The analogous check for this topic's own axis is the six-bucket partition, which is
exact: `bucket_counts_sum_to_universe` passes in validation, and I re-derived the
partition by hand from raw bronze at every level (see Value-Level Spot Checks).
There is no `all` rollup value in the enum (`has_total: false`), so no rollup/split
overlap is possible.

### Row-count reconciliation

| year | bronze rows | filtered (explicit) | geographies kept | × 6 buckets | gold rows | expansion |
|------|-------------|---------------------|------------------|-------------|-----------|-----------|
| 2020 | 3,138 | 2 | 3,136 | 18,816 | 18,816 | 5.996 |
| 2021 | 3,138 | 2 | 3,136 | 18,816 | 18,816 | 5.996 |
| 2022 | 3,138 | 2 | 3,136 | 18,816 | 18,816 | 5.996 |
| 2023 | 3,138 | 2 | 3,136 | 18,816 | 18,816 | 5.996 |
| 2024 | 3,138 | 2 | 3,136 | 18,816 | 18,816 | 5.996 |
| **total** | **15,690** | **10** | | | **94,080** | |

**3a Assessment: PASS.** Bronze 3,138/vintage decomposes exactly as the structure
doc's era table predicts: 1 state + 159 counties + 182 districts + 2,796 tracts.
Per-file row counts confirm the 1:1 batch pairing at every (vintage, level) —
`b1` and `b2` have identical heights in all 20 groups (counties 159/159, districts
182/182, states 1/1, tracts 2796/2796, in all five vintages), which is what makes
the `validate="1:1"` inner join in `merge_batches` safe. The only loss is the
documented SDU drop: `filtered_explicit_by_reason` = `{"SDU codes with no GCD
standard district (documented): ['00003', '99999']": 10}` = 2 rows/vintage × 5.
182 − 2 = 180 districts, which matches the districts dimension exactly
(`standard districts with census id: 180 | distinct census ids: 180`) and the
validator's `district_code -> districts: all 180 keys resolve`. The expansion
factor 5.9962 (rather than 6.0000) is fully explained by those 2 dropped rows and
is identical across all five years. All five expected vintages present.

**3b Actual parquet count: PASS.** `pl.read_parquet(... '**/*.parquet')` →
**94,080 rows**, equal to manifest `total_gold: 94080`. Per-level split
(recomputed from the geography FK pattern) is stable in every year:
state 6, county 954 (=159×6), district 1,080 (=180×6), tract 16,776 (=2,796×6);
sum 18,816/year.

**3c Cross-year column completeness (Risk 2): PASS.** Executed sweep printed no
`FLAG` and no `INVESTIGATE` lines for any of the six metric columns — no
era-localized ~100%-NULL column, and no column NULL in every year. NULL rates are
tiny and stable: `attainment_rate` 0.38%/year (the 72 zero-universe tract rows ×
6 buckets ÷ 18,816 — 12 tracts/year), `num_in_attainment_level` and
`num_adults_25_plus` 0.00% in every year.

## Column Coverage

Against `bronze-data-structure.md` § Gold Schema Classification:

| bronze column | gold column | status |
|---------------|-------------|--------|
| (filename vintage) | `year` | MAPPED — `FILE_RE` `(?P<vintage>\d{4})`; no offset (bronze doc: "filename vintage = gold `year`") |
| `state` + `county` | `county_fips` | MAPPED — `assemble_geography`, counties level only |
| `school district (unified)` | `district_code` | MAPPED — `_sdu_code` → `sdu_to_district_code`, districts level only |
| `state` + `county` + `tract` | `tract_geoid` | MAPPED — 11-digit concat, tracts level only |
| `B15003_002E`…`B15003_025E` (pinned sets) | `attainment_level` | MAPPED — `BUCKET_CELLS` collapse, 6 values, no `all` |
| derived `B15003_0XXE / B15003_001E` | `attainment_rate` | MAPPED — key metric, unit `proportion` |
| derived `B15003_0XXM / B15003_001M` | `attainment_rate_moe` | MAPPED — `moe_ratio`, `>1.0` NULLed |
| `B15003_0XXE` summed | `num_in_attainment_level` | MAPPED — `metric_component: numerator` |
| `B15003_0XXM` sqrt-sum-of-squares | `num_in_attainment_level_moe` | MAPPED — see Fix 1 (description overstates) |
| `B15003_001E` | `num_adults_25_plus` | MAPPED — `metric_component: denominator`, repeated per row |
| `B15003_001M` | `num_adults_25_plus_moe` | MAPPED — published Int64; sentinel → NULL |
| `NAME` | — | CORRECTLY EXCLUDED — `dimension_attribute`; names live in the counties/districts/tracts dims, and `star_schema_compliance` passes. Verified used in-transform for the cross-batch equality guard, then dropped. |
| `state` (alone) | — | CORRECTLY EXCLUDED — `not_in_gold`, constant. **Verified**: scanned all 40 bronze files, `files where state != {13}: []`. |

No gold column lacks a bronze origin (no fabrication). All 50 pinned value columns
are guarded by `_acs.require_columns(df, list(VARIABLES), ...)`, which hard-fails on
a missing column rather than silently NULLing — the blocking gate `src/etl/CLAUDE.md`
asks for. `n VARIABLES: 50` confirmed (25 cells × E/M).

**Contract prose fidelity (contradictions only).**

- Year range / coverage: contract `year_range: 2020-2024`, `available_years:
  [2020…2024]`, `year_gaps: []` — agrees with the bronze doc's "5 vintages" and the
  gold data. No contradiction.
- Percentage scale: contract `attainment_rate` unit `proportion` (0–1); bronze doc
  "Percentage scale: n/a — all values are person counts … the gold `attainment_rate`
  (0–1 proportion) is derived at transform time". Agrees.
- Suppression scheme + markers: contract `num_adults_25_plus_moe.null_meaning`
  ("Controlled estimate … annotation -555555555 in the source") agrees with the bronze
  doc's marker table. **No contract contradiction** — the count discrepancy is inside
  the bronze doc itself (Fix 2), and the contract states no count.
- Demographic convention: N/A (no race/sex iteration in B15003).
- `not_in_gold` claims: both hold (verified above).
- **CONTRADICTION** — `limitations` and `num_in_attainment_level_moe.description`
  claim the level margin is always a derived approximation. Refuted by the bronze
  doc's own bucket table for `associate` (`B15003_021`) and `bachelors`
  (`B15003_022`). See Fix 1.

## Value-Level Spot Checks

Placeholders resolved from the manifest's `files_processed`: single era `acs5`,
file → year is `acs5_{year}_{level}_b{1,2}.json`, all 40 files present, 0 read-loss
events.

### 4a Extreme-row traces (global max and min of every metric)

**`attainment_rate` MAX = 0.881633 — 2022, tract `13121001901`, `associate` (n=1 row)**
Bronze `acs5_2022_tracts_b1.json` + `_b2.json`, `state=13 county=121 tract=001901`,
`NAME = "Census Tract 19.01; Fulton County; Georgia"`:
`B15003_001E=245`, `B15003_021E=216`, `B15003_021M=12`, `B15003_020E=14`,
`B15003_023E=15`, all other cells `0`.
Expected: `num_in_attainment_level = 216`; `num_adults_25_plus = 245`;
`attainment_rate = 216/245 = 0.8816326530612245`; `num_in_attainment_level_moe =
sqrt(12²) = 12.0`; `attainment_rate_moe` — radicand `12² − 0.881633²·35² =
144 − 952.163 = −808.16 < 0` → Census fallback `sqrt(144+952.163)/245 = 0.1351365`.
Gold: `0.881633 | 0.135136 | 216 | 12.0 | 245 | 35`. **MATCH** — and this exercises
the negative-radicand fallback branch of `_acs.moe_ratio`. Extreme-but-real (a
245-adult tract whose bucket sum still partitions exactly: 0+0+14+216+0+15 = 245),
correctly preserved rather than masked.

**`attainment_rate` MIN = 0.0 (520 rows) — e.g. 2020, tract `13001950302`, `bachelors`**
Bronze `acs5_2020_tracts_b1.json` shows a zero estimate with a non-zero universe
(1,234). Gold: `attainment_rate = 0.0`, `num_in_attainment_level = 0`,
`num_in_attainment_level_moe = 14.0`. **MATCH** — `zero_is_real: true` in
`null_semantics`, so a real zero is preserved as 0, not NULLed.

**`attainment_rate_moe` MAX = 0.723834 — 2022, tract `13215000300`, `less_than_hs` (n=1)**
Bronze `acs5_2022_tracts_b1.json`, `state=13 county=215 tract=000300`,
`NAME = "Census Tract 3; Muscogee County; Georgia"`:
`B15003_001E=1020`, `B15003_001M=242`, and 002–016 =
`29,0,0,8,0,0,0,0,14,15,25,47,48,146,66` with MOEs
`655,14,14,12,14,14,14,14,21,23,38,91,81,317,77`.
Expected: `num = 29+8+14+15+25+47+48+146+66 = 398`;
`moe = sqrt(655²+…+77²) = sqrt(554019) = 744.324526`;
`rate = 398/1020 = 0.390196`; radicand `554019 − 0.390196²·242² = 545103 > 0` →
`sqrt(545103)/1020 = 0.723834`. Gold: `0.390196 | 0.723834 | 398 | 744.324526 |
1020 | 242`. **MATCH**. The driver is bronze `B15003_002M = 655` against an estimate
of 29 — a genuine published ACS margin, not a transform artifact.

**`attainment_rate_moe` MIN = 0.000845 — 2021, state row, `associate` (n=1)**
Bronze `acs5_2021_states_b1.json`: `associate` = `B15003_021E = 576689`,
`B15003_021M = 5980`, universe `7075856` / MOE `2439`. Gold: `0.081501 |
0.000845 | 576689 | 5980.0 | 7075856 | 2439`. **MATCH**.

**`num_in_attainment_level` MAX = 1,958,948 — 2024, state row, `hs_grad` (n=1)**
Bronze `acs5_2024_states_b1.json`: `B15003_017E = 1618661`, `B15003_018E = 340287`
→ `1958948`; MOEs `15429`, `4984` → `sqrt(15429²+4984²) = 16214.015450`.
Gold: `0.266168 | 0.002202 | 1958948 | 16214.01545 | 7359821 | 2039`. **MATCH**.

**`num_in_attainment_level` MIN = 0 (880 rows)** — same class as the rate-min trace;
verified above against `13001950302` 2020. **MATCH**.

**`num_in_attainment_level_moe` MAX = 17,067.502131 — 2020, state, `hs_grad` (n=1)**
Bronze `acs5_2020_states_b1.json` `hs_grad` cells → `1,925,374`, and the recomputed
sqrt-sum-of-squares is `17067.502131`. Gold identical. **MATCH**.

**`num_in_attainment_level_moe` MIN = 2.0 — 2020, tract `13121009407`, `associate` (n=1)**
Bronze `acs5_2020_tracts_b1.json`, `NAME = "Census Tract 94.07, Fulton County,
Georgia"`: `B15003_021E = 22`, **`B15003_021M = 2`**. Single-cell bucket, so
`moe_sum` = `sqrt(2²)` = `2.0`. Gold: `0.025761 | 0.00718 | 22 | 2.0 | 854 | 225`.
**MATCH** — an implausibly tight published margin, but it is the Census's own value
carried through verbatim, not a scaling error. (This row is also direct evidence for
Fix 1: the served text calls this an "approximation, not a published margin".)

**`num_adults_25_plus` MAX = 7,359,821 — 2024, state (n=6 rows)**
Bronze `acs5_2024_states_b1.json` `B15003_001E = 7359821`. **MATCH**; full
by-hand partition of that row below.

**`num_adults_25_plus` MIN = 0 (360 rows) — e.g. 2020, tract `13029980000`**
Bronze `acs5_2020_tracts_b1.json`, `NAME = "Census Tract 9800, Bryan County,
Georgia"`: every `B15003_*E = 0`, every `B15003_*M = 14`. Gold: six rows with
`num_adults_25_plus = 0`, `num_adults_25_plus_moe = 14`,
`num_in_attainment_level = 0`, and **`attainment_rate` NULL** (not `0/0` NaN).
**MATCH** — verified there are **no NaN float values anywhere in gold**
(`attainment_rate`: 0, `attainment_rate_moe`: 0, `num_in_attainment_level_moe`: 0),
which matters because a NaN would slip past the `IS NOT NULL` guards in the
contract quality SQL.

**`num_adults_25_plus_moe` MAX = 2,920 — 2021, district `761` (n=6)**; published
`B15003_001M`. **MATCH.**
**`num_adults_25_plus_moe` MIN = 7 — 2023, county `13071` (n=6)**
Bronze `acs5_2023_counties_b1.json`, `NAME = "Colquitt County, Georgia"`:
`B15003_001E = 30166`, **`B15003_001M = 7`**. Gold carries `7`. **MATCH** —
published verbatim; recomputed partition of that row also ties exactly
(6118+11122+5536+2655+2608+2127 = 30,166 = `B15003_001E`), and
`associate`: `2655/30166 = 0.088013` with ratio-MOE `0.012730`, both matching gold.

### 4b Ordinary traces — one entity per detail level (single era, four levels)

All four recomputed from raw bronze cell-by-cell; every estimate, every MOE, every
rate, and the exact partition matched gold with no rounding slack.

| level | entity | year | bronze `B15003_001E` | recomputed buckets (est / moe) | bucket sum = universe? | gold |
|-------|--------|------|----------------------|-------------------------------|------------------------|------|
| state | Georgia | 2024 | 7,359,821 (M 2,039) | less_than_hs 791,570 / 9,221.879093 · hs_grad 1,958,948 / 16,214.015450 · some_college 1,416,248 / 11,169.728108 · associate 621,142 / 7,519.0 · bachelors 1,549,944 / 12,998.0 · graduate 1,021,969 / 10,286.317806 | **True** (7,359,821) | **MATCH** (all 6 rows, all 6 columns) |
| county | Appling (`13001`) | 2024 | 12,596 (M 206) | less_than_hs 1,962 / 389.228725 · hs_grad 5,450 / 549.884533 · some_college 2,824 / 445.659063 · associate 950 / 217.0 · bachelors 760 / 210.0 · graduate 650 / 216.504042 | **True** (12,596) | **MATCH** — also identical to the bronze doc's own Sample Data line ("less_than_hs 1,962 (rate 0.1558); hs_grad 5,450 (0.4327); … Bucket sum = 12,596, exact") |
| district | Fulton (`660`, SDU `02280`) | 2024 | 419,064 (M 2,530) | less_than_hs 23,687 / 1,903.368855 · hs_grad 60,747 / 2,964.953963 · some_college 60,452 / 2,673.097454 · associate 28,361 / 1,752.0 · bachelors 145,604 / 3,213.0 · graduate 100,213 / 2,892.338500 | **True** (419,064) | **MATCH** — confirms the SDU `02280` → `district_code 660` hop lands on the right district |
| tract | `13121011100` | 2024 | 2,055 (M 331) | less_than_hs 153 / 121.272421 · hs_grad 397 / 231.365512 · some_college 291 / 138.513537 · associate 86 / 62.0 · bachelors 716 / 229.0 · graduate 412 / 166.291912 | **True** (2,055) | **MATCH** — `NAME = "Census Tract 111; Fulton County; Georgia"`, GEOID assembly `13`+`121`+`011100` correct |

State 2024 rates cross-checked by hand against the bronze doc's Statistics block:
`0.1076 / 0.2662 / 0.1924 / 0.0844 / 0.2106 / 0.1389` — gold gives
`0.107553 / 0.266168 / 0.192430 / 0.084396 / 0.210595 / 0.138858`. **MATCH.**
Graduate ratio-MOE re-derived by hand: `p = 0.1388583`, radicand
`10286.3178² − p²·2039² = 105,728,167`, `sqrt(·)/7,359,821 = 0.0013971` vs gold
`0.001397`. **MATCH.**

### 4c Sentinel year-attribution (Risk 3)

Grepped `20[0-2][0-9]|FY[0-2][0-9]` in `transform.py`: 8 hits, all in prose —
module docstring (lines 12, 30), the contract `description` (445), the `year`
column's `example`/`description` (463, 465–466), the `tract_geoid` description
(495), and `source_url` (602). **No year literal or year-parsing expression
participates in year attribution.** `year` comes solely from
`FILE_RE = ^acs5_(?P<vintage>\d{4})_…` on the filename and is stamped as
`pl.lit(vintage, dtype=pl.Int32)`; the bronze files contain no year column
(bronze doc: "No year column inside the files"; "Filename-to-data year offset:
same"). There is no year-bearing string inside any bronze cell to mis-attribute.
**N/A — no sentinel year strings exist in this source.**

### 4d Aggregate reconciliation / feasibility screen (Risk 4)

The transform **derives no aggregate rows** — state, county, district and tract are
four independent Census API pulls. So the feasibility screen applies, and here it
comes out stronger than "feasible": the ACS controls these levels, so the sums are
exact and any transform-side geography or mapping error would show immediately.

**State vs sum(counties)** — all 6 buckets × 5 years, both the bucket count and the
universe:

```
year  attainment_level  state_n   cty_n     pct_diff_bucket  pct_diff_universe
2020  associate          559719   559719    0.0              0.0
2020  bachelors         1377311  1377311    0.0              0.0
2020  graduate           875351   875351    0.0              0.0
2020  hs_grad           1925374  1925374    0.0              0.0
2020  less_than_hs       848653   848653    0.0              0.0
2020  some_college      1410017  1410017    0.0              0.0
…  (all 30 rows identical pattern; 2024 hs_grad 1958948 = 1958948) …
```
30/30 bucket-years at **0.0000%** difference. PASS.

**County vs sum(its tracts)** — this is the check that would catch a GEOID
assembly slip:
```
county rows: 4770  exact matches: 4770  missing tract sum: 0
abs diff: mean 0.0  std 0.0  min 0.0  max 0.0
universe: county rows 795  exact 795  max abs diff 0
```
4,770/4,770 bucket-years and 795/795 universe-years exact. PASS.

**District rollup vs state, reconciled through the documented SDU drops** — the one
place where a gap is *expected*, so the screen is whether the gap equals exactly the
dropped SDUs' bronze totals:
```
=== 2020 ===  dropped SDUs: {'00003': ('Fort Stewart School District, Georgia', 3374),
                             '99999': ('Remainder of Georgia, Georgia', 6892)}
  associate     state=   559719 sum(gold districts)=   558668 gap=  1051 dropped-SDU bronze sum=  1051 match=True
  bachelors     state=  1377311 sum(gold districts)=  1375048 gap=  2263 dropped-SDU bronze sum=  2263 match=True
  graduate      state=   875351 sum(gold districts)=   874575 gap=   776 dropped-SDU bronze sum=   776 match=True
  hs_grad       state=  1925374 sum(gold districts)=  1922911 gap=  2463 dropped-SDU bronze sum=  2463 match=True
  less_than_hs  state=   848653 sum(gold districts)=   848397 gap=   256 dropped-SDU bronze sum=   256 match=True
  some_college  state=  1410017 sum(gold districts)=  1406560 gap=  3457 dropped-SDU bronze sum=  3457 match=True
=== 2022 ===  (6/6 match=True)   === 2024 ===  (6/6 match=True)
```
18/18 sampled bucket-years reconcile **to the person**. This simultaneously proves:
the SDU→`district_code` map is injective (no district double-counted), no standard
district was lost, and the only omission is the two documented Census-only SDUs.
PASS. (Universe consequence quantified as Judgment Call 1.)

**No `.mean()` on a percentage** appears anywhere in the transform — the rate is
always recomputed from cleaned components (`num / den`), never averaged. PASS.

### 4e Dedup tie-break (Risk 5)

**N/A — no overlap years.** From `files_processed`, each (vintage, level) is covered
by exactly one file pair; there is no second era and no second source for any year.
`deduplicate_by_levels(combined, DEDUP_KEYS, sort_col="num_in_attainment_level")`
therefore removes nothing, which the counts confirm: 3,136 kept geographies × 6
buckets × 5 years = 94,080 = actual gold rows, i.e. **zero rows lost to dedup**.
`assert_no_natural_key_collisions` ran clean (the transform exited 0), and the
validator's `grain_uniqueness` passes on
`['year','county_fips','district_code','tract_geoid','attainment_level']`.
Independently verified: 15,680 (year × geography) groups, **0 with a row count ≠ 6**
and **0 with more than one distinct `num_adults_25_plus`**.

### 4f Suppression semantics

One marker type exists in this source: the ACS annotation sentinel `-555555555`
("controlled estimate"). I scanned **all 40 bronze files** for the whole sentinel
family (`≤ −222,222,222`) and found exactly 6 cells, all on `B15003_001M`:

```
acs5_2022_counties_b1.json   Clarke County, Georgia                  B15003_001M -555555555  {state 13, county 059}
acs5_2022_districts_b1.json  Clarke County School District, Georgia  B15003_001M -555555555  {state 13, sdu 01170}
acs5_2023_counties_b1.json   Clarke County, Georgia                  B15003_001M -555555555  {state 13, county 059}
acs5_2023_districts_b1.json  Clarke County School District, Georgia  B15003_001M -555555555  {state 13, sdu 01170}
acs5_2024_counties_b1.json   Clarke County, Georgia                  B15003_001M -555555555  {state 13, county 059}
acs5_2024_districts_b1.json  Clarke County School District, Georgia  B15003_001M -555555555  {state 13, sdu 01170}
```
The manifest records exactly 6 `record_masked` events on `B15003_001M`
(2 × 2022, 2 × 2023, 2 × 2024). **Counts tie exactly.** (The *bronze doc* claims 3 —
Fix 2.)

**Trace (county):** bronze `acs5_2022_counties_b1.json`, Clarke County,
`B15003_001E = 73265`, `B15003_001M = -555555555`. Gold `year=2022,
county_fips='13059'`, all six rows:
`num_adults_25_plus = 73265` (kept), `num_adults_25_plus_moe = NULL`,
`attainment_rate_moe = NULL`, and `num_in_attainment_level` /
`num_in_attainment_level_moe` fully populated (4,781/663.0 associate,
17,848/1,022.0 bachelors, …). **MATCH** — the sentinel is NULLed on the *raw* cell
before any bucket sum, so no `-555555555` leaked into an estimate, and the derived
ratio MOE correctly propagates NULL because its denominator margin is gone.
**Trace (district):** same vintage, SDU `01170` → `district_code 629` (Clarke
County), identical six-row pattern. (The county and district rows are numerically
identical because Athens-Clarke County's unified government is coterminous with the
school district — expected, not a duplication bug: they carry different FK columns
and different `detail_level` files.)

**Second mask type — derived MOE > 1.0 (§4b known-bad).** The manifest records one
event: `attainment_rate_moe`, count 1, year 2023. Located it in gold by
elimination (`rate_moe` NULL while `den > 0` and `den_moe` present): **2023, tract
`13215000300`, `less_than_hs`** — `num = 447`, `moe_num = 982.683062`,
`den = 1137`, `moe_den = 2786`. Radicand `982.683² − 0.39314²·2786² < 0` → fallback
`sqrt(965,666 + 1,199,655)/1137 = 1.2942 > 1.0` → NULLed and recorded. **MATCH** —
correct §4b handling (cell NULLed, row and all other columns preserved).

## Validation Cross-Read

**5a.** `_validation.json`: `"passed": true`, `summary: {pass: 22, fail: 0,
warning: 0}` — **zero warnings**, so there are no null-rate-spike or tidy-heuristic
work items to explain. Required checks all green:
`contract_parquet_schema` (all 20 parquet files match), `contract_quality_sql`
("All 13 contract quality checks pass"), `grain_uniqueness`
(`['year','county_fips','district_code','tract_geoid','attainment_level']`),
`foreign_keys` ("district_code -> districts: all 180 keys resolve;
county_fips -> counties: all 159 keys resolve; tract_geoid -> tracts: all 2796 keys
resolve"), plus four `geography_nulling` passes (one per detail level).
Contract `schema_hash`: `62385068845d564204537b99f2432acf35010365b1e06af23445d75da994826b`.

**5b §4b masking audit.** Two `_null_*` helpers are invoked:

| helper | manifest record | count verified independently? | contract documentation | range guard |
|--------|-----------------|-------------------------------|------------------------|-------------|
| `_acs.null_sentinels(df, VARIABLES, …)` | 6 events, column `B15003_001M`, reason "ACS annotation sentinel (suppressed/inapplicable/controlled)", years 2022/2022/2023/2023/2024/2024 | **YES** — my own 40-file sentinel scan found exactly 6 cells (listed in 4f); gold `num_adults_25_plus_moe` NULL count is 12/year in 2022–2024 = 2 geographies × 6 rows, and 0/year in 2020–2021 | `num_adults_25_plus_moe.null_meaning`: "Controlled estimate: the universe total is fixed to official population estimates, so the Census publishes no sampling error (annotation -555555555 in the source)." | `unit: count` → auto-derived `num_adults_25_plus_moe_non_negative` (`mustBe: 0`) would fire on any un-masked `-555555555`. Enforceable. |
| `_acs.null_moe_over_one(long, ['attainment_rate_moe'], …)` | 1 event, column `attainment_rate_moe`, count 1, year 2023 | **YES** — located the single affected row (2023 tract `13215000300` `less_than_hs`) and recomputed the pre-mask value as 1.2942 | `attainment_rate_moe.null_meaning` names "the derived margin exceeded 1.0 (degenerate small-sample cell)"; `limitations` repeats it | `unit: proportion` → auto-derived `attainment_rate_moe_within_unit_interval` (`mustBe: 0`) keeps the mask enforceable. |

Both masks are recorded **and** documented **and** range-guarded. **PASS** — no
MEDIUM fix here. Two cosmetic observations routed to Judgment Call 2.

**5c §15b coverage judgment — adequate, no missing invariant.** The contract authors
five topic invariants beyond the auto-derived range/enum checks:
`bucket_counts_sum_to_universe` (the partition — the single most important fact about
this table), `rates_sum_to_one` (±0.001), `rate_reconciles_with_components` (1e-6),
`level_count_within_universe` (subset), and `at_most_one_geography_fk_per_row`
(structural). I looked specifically for gaps and found none that matter:

- *"Exactly six rows per (year, geography)"* is **not** separately authored, and
  `rates_sum_to_one` is explicitly `n_rows = 6` guarded so it would skip a short
  group — but `bucket_counts_sum_to_universe` catches it anyway: a missing bucket
  row leaves `SUM(parts) < MAX(total)` with `null_parts = 0`, which trips
  `parts <> total`. Covered by composition. (Empirically: 15,680/15,680 groups have
  exactly 6 rows.)
- *"`num_adults_25_plus` identical across a geography's six rows"* is likewise
  covered by composition: a divergent denominator on any non-zero bucket breaks
  `rates_sum_to_one`. (Empirically: 0/15,680 groups have >1 distinct denominator.)
- *"MOE ≤ estimate"* is deliberately **not** an invariant and must not be added —
  bronze legitimately publishes `B15003_002E = 29` with `B15003_002M = 655`.
- *MOE co-nullity* is implied by the ratio formula rather than authorable as a
  cross-column rule without re-encoding the controlled-estimate case.

**5d v1 parity.** Executed verbatim:
```
N/A - no v1 baseline entry for census/acs/educational_attainment
current gold sha256: bb23563910b17c52b8be1de5347000097413e77a5cfb4a0bba30b54b782d8e2a
```
`docs/rebuild/v1-baseline.yaml` predates every non-education domain, so **N/A — no v1
baseline**, exactly as the skill prescribes for census topics.

## Cross-Era Consistency

**Overlap years: none.** This topic has a single era (`acs5`) — a pinned-variable API
pull with one schema per (level, batch) across all five vintages, so there is no era
boundary at which data-loss bugs cluster and no dedup winner to get backwards.
`detect_era_by_columns` is deliberately not used; schema drift instead hard-fails via
`_acs.require_columns`. What stands in for era boundaries here is the **four detail
levels**, and each was traced independently in §4b.

**Cross-year NULL sweep (3c):** no `FLAG`, no `INVESTIGATE`. NULL rates by year are
flat and fully explained:

| column | 2020 | 2021 | 2022 | 2023 | 2024 | explanation |
|--------|------|------|------|------|------|-------------|
| `attainment_rate` | 72 | 72 | 72 | 72 | 72 | 12 zero-universe tracts × 6 buckets, stable every year |
| `attainment_rate_moe` | 72 | 72 | 84 | 85 | 84 | +12 = Clarke county+district sentinel rows (2022–24); +1 in 2023 = the >1.0 mask |
| `num_adults_25_plus_moe` | 0 | 0 | 12 | 12 | 12 | the sentinel rows only |
| `num_in_attainment_level`, `num_adults_25_plus`, `num_in_attainment_level_moe` | 0 | 0 | 0 | 0 | 0 | never NULL |

**3d Year-over-year level continuity (all adjacent pairs, all metrics):**

```
attainment_rate         2020=0.16667 2021=0.16667 2022=0.16667 2023=0.16667 2024=0.16667 | max ratio 1.000
num_in_attainment_level 2020=1.1661e6 2021=1.1793e6 2022=1.1931e6 2023=1.2088e6 2024=1.2266e6 | max 1.015
num_adults_25_plus      2020=6.9964e6 2021=7.0759e6 2022=7.1586e6 2023=7.2531e6 2024=7.3598e6 | max 1.015
num_in_attainment_level_moe 2020=11224 2021=11124 2022=11679 2023=11219 2024=11235 | 0.961–1.050
num_adults_25_plus_moe  2020=2142 2021=2439 2022=2226 2023=2362 2024=2039 | 0.863–1.139
attainment_rate_moe     2020=0.0016034 … 2024=0.0015258 | 0.948–1.038
```
No >10x jump anywhere, and no ~1.5–2x single-year level shift that reverts (the
cumulative-publication signature). County level: **0** rows with a key-metric YoY
ratio >5x or <0.2x; **0** rows with a universe YoY ratio >2x or <0.5x. Tract level
(NaN/inf excluded): **0** with universe ratio >5x, **0** <0.2x, **0**
zero→nonzero universe transitions. The state universe rises monotonically
6,996,425 → 7,359,821 (+5.2% over five overlapping vintages), which is the expected
shape for a heavily-smoothed 5-year series. The `attainment_rate` state mean is
exactly 1/6 in every year — a tautology of the exact partition, not a bug.

## Transform Logic Risks

| risk | severity | details |
|------|----------|---------|
| Silent column drops | **PASS** | All 50 pinned `B15003_*` columns guarded by `_acs.require_columns` (hard-fail, not silent NULL). `NAME` is consumed by the cross-batch equality guard then dropped; `state`/`county`/`tract`/`school district (unified)` consumed by `assemble_geography`; `_sdu_code`, `_variable`, `detail_level` dropped after use. Every bronze column has an accounted-for fate. |
| Era routing correctness | **PASS** | Single era. `FILE_RE` raises `ValueError` on any unexpected bronze filename and `level not in _acs.LEVEL_TO_DETAIL` raises — no file can be silently skipped. 40/40 files appear in `files_processed`. |
| Batch merge (topic-specific) | **PASS** | `merge_batches` uses `how="inner", validate="1:1"`, then asserts `joined.height == merged.height == df.height` and `NAME` equality across batches, raising on either. Verified externally: b1/b2 heights are equal in all 20 (vintage, level) groups. The `graduate` bucket spanning the batch boundary (023+024 in b1, 025 in b2) is handled because the merged frame is the unit of work — confirmed by the 2024 state trace (728,284+175,617+118,068 = 1,021,969 = gold). |
| Filter logic logged + justified | **PASS** | The only filter is the SDU drop: logged at INFO, recorded via `manifest.record_filtered` with the SDU list in the reason string, and capped at `MAX_DROPPED_SDUS = 5` (hard-fail above). 2 SDUs/vintage, both non-districts (`00003` Fort Stewart, `99999` Remainder of Georgia). |
| Normalization / collapse map completeness | **PASS** | `BUCKET_CELLS` covers `B15003_002`–`025` exactly once each, no overlap with `TOTAL_CELL`; verified programmatically and against the Census's own labels. |
| `strict=False` casts | **PASS** | None. `pl.col(c).cast(pl.Int64, strict=True)` is used deliberately (§3's `strict=False` convention targets textual suppression markers; this source has none — verified: my 40-file scan hit zero non-numeric `B15003_*` cells). Schema drift therefore hard-fails. |
| Dedup keys + tie-break | **PASS (moot)** | `DEDUP_KEYS` = per-level geography keys + `attainment_level`; `sort_col` documented as moot. Zero rows removed (94,080 = expected). |
| Year extraction | **PASS** | Filename regex only; no offset; no in-file year string. |
| Sentinel-before-sum ordering | **PASS** | `null_sentinels` runs on the raw cells *before* `BUCKET_CELLS` collapse, and the collapse uses `functools.reduce(operator.add, …)` (NULL-propagating) rather than a NULL-skipping `sum_horizontal`. Confirmed no `-555555555` reached any bucket estimate. |
| §4b masking (Step 5b) | **PASS** | Both masks recorded, documented, and range-guarded — see the 5b table. |
| Rate derived from cleaned components | **PASS** | `attainment_rate` recomputed from post-mask `num`/`den` with an explicit `den.is_null() \| (den == 0) \| num.is_null()` → NULL guard; no NaN reached gold (verified 0 NaN in all float columns). |
| Contract prose fidelity | **FLAG** | MOE provenance claim is false for `associate`/`bachelors` — Fix 1. |
| Bronze doc fidelity | **FLAG** | Suppression scan stale/incomplete — Fix 2. |

## Required Fixes

### Fix 1: Contract prose claims the level margin is never a published margin — false for `associate` and `bachelors` (33.3% of rows)

- **Severity**: MEDIUM
- **Issue**: The served `limitations` state that `num_in_attainment_level_moe` "is the Census sqrt-sum-of-squares approximation over member-cell margins (**an approximation, not a published margin**)", and the column's own `description` says it is "the Census sqrt-sum-of-squares approximation over the level's member-cell MOEs (**non-integer float, not rounded**)". Both are false for the two single-cell levels. `associate` is `B15003_021` alone and `bachelors` is `B15003_022` alone, so `_acs.moe_sum` computes `sqrt(m²) = |m|` and gold carries the Census's **published, unaggregated** 90% margin exactly — and it is an integer, not a non-integer float. This text is grounding context for the REST schema endpoint, MCP `describe_dataset`, and Data Talk, so a user asking whether the bachelor's-degree margin is official is told "no, it's an approximation" with a citation attached.
- **Evidence**: `bronze-data-structure.md` § Era 1 bucket table refutes the blanket claim: "| associate | B15003_021 | Associate's degree |" and "| bachelors | B15003_022 | Bachelor's degree |" — one member cell each. Executed against gold: `rows in single-cell levels (associate+bachelors): 31360 of 94080 (33.3%)`, `of those, moe is integral: 31360` (all 31,360), while `multi-cell rows with non-integral moe: 62397 of 62720`. Value-level confirmation: bronze `acs5_2020_tracts_b1.json`, Census Tract 94.07 Fulton County, `B15003_021M = 2` → gold `num_in_attainment_level_moe = 2.0`; bronze `acs5_2024_counties_b1.json` Appling County `B15003_021M = 217`, `B15003_022M = 210` → gold `217.0`, `210.0` — published values, carried through untouched.
- **Location**: `transform.py` — the `LIMITATIONS = _acs.compose_limitations(...)` topic-specific string (the `num_in_attainment_level_moe is the Census sqrt-sum-of-squares approximation …` sentence), and the `num_in_attainment_level_moe` entry in the `columns=[...]` list passed to `write_data_dictionary()`.
- **Suggested fix**: Qualify both strings so the claim is scoped to the four multi-cell levels. E.g. limitations: "…for the four multi-cell levels `num_in_attainment_level_moe` is the Census sqrt-sum-of-squares approximation over member-cell margins, not a published margin; for `associate` and `bachelors` the level is a single B15003 cell, so the Census's published margin is carried through unchanged." And in the column description replace "(non-integer float, not rounded)" with "(stored as Float64 and never rounded; integral for the single-cell `associate` and `bachelors` levels, where it is the published margin)". Re-run the transform to re-emit the contract — this is prose only, so `schema_hash` is unaffected.

### Fix 2: `bronze-data-structure.md`'s sentinel scan covers 20 of the 40 bronze files and documents 3 of the 6 sentinel cells

- **Severity**: LOW
- **Issue**: The bronze doc's § Suppression Markers asserts the sentinel appears "on exactly one county row per vintage in 2022–2024: Clarke County (state 13, county 059) … (**3 cells total**)" and that a "full sentinel-family scan (≤ −222,222,222) of **all 20 files** found the three `B15003_001M` cells above and nothing else". The bronze directory holds **40** files (as the doc's own Overview and its 40-row checksum table state), and the full scan finds **6** sentinel cells — the three county cells plus three undocumented `Clarke County School District` cells in the `districts` files. Gold is unaffected (the transform masked all six correctly), but the doc is the reference the next reviewer, the freshness gate, and any future re-derivation work from, and it currently understates the suppression footprint by half and asserts a file-count that contradicts its own Overview. The same undercount appears in `transform.py`'s module docstring.
- **Evidence**: My scan of all 40 files (whole sentinel family, every `B15003_*` column) returned `sentinel cells found: 6`:
  ```
  acs5_2022_counties_b1.json   Clarke County, Georgia                  B15003_001M -555555555  {state 13, county 059}
  acs5_2022_districts_b1.json  Clarke County School District, Georgia  B15003_001M -555555555  {state 13, sdu 01170}
  acs5_2023_counties_b1.json   Clarke County, Georgia                  B15003_001M -555555555  {state 13, county 059}
  acs5_2023_districts_b1.json  Clarke County School District, Georgia  B15003_001M -555555555  {state 13, sdu 01170}
  acs5_2024_counties_b1.json   Clarke County, Georgia                  B15003_001M -555555555  {state 13, county 059}
  acs5_2024_districts_b1.json  Clarke County School District, Georgia  B15003_001M -555555555  {state 13, sdu 01170}
  ```
  The manifest agrees with the scan, not the doc: `masked_values` holds **6** `B15003_001M` events (2 per vintage, 2022–2024). Gold confirms it downstream — `num_adults_25_plus_moe` has 12 NULLs per year in 2022/2023/2024 (= 2 geographies × 6 attainment rows), landing on `county_fips='13059'` **and** `district_code='629'`.
- **Location**: `data/bronze/census/acs/educational_attainment/bronze-data-structure.md` § Suppression Markers (the `B15003_001M` row and the "all other columns" row), and § Eras Era 1 opening line "All 20 files share one schema per (level, batch)"; secondarily `src/etl/census/acs/educational_attainment/transform.py` module docstring line 30 ("only -555555555 … observed, on B15003_001M for Clarke County 2022-2024").
- **Suggested fix**: Update the marker row to "6 cells: Clarke County (state 13, county 059) in `acs5_2022/2023/2024_counties_b1.json` **and** Clarke County School District (SDU 01170) in `acs5_2022/2023/2024_districts_b1.json`", change "all 20 files" to "all 40 files" in both places, and extend the docstring to "for Clarke County and the coterminous Clarke County School District, 2022-2024 (6 cells)". No transform-logic change — the handling is already correct.

## NEEDS_JUDGMENT

### Judgment Call 1: Served `limitations` name only Fort Stewart among the dropped SDUs; the larger drop is the "Remainder of Georgia" pseudo-SDU

- **Severity if confirmed**: LOW
- **Suspicion**: `src/etl/census/CLAUDE.md` instructs "Document the dropped SDUs in the topic's `limitations`". The served text says the Census's "few Census-only districts (**e.g.** the Fort Stewart military district) have no GCD district code and are dropped". Two SDUs actually drop each vintage, and the unnamed one — `99999`, "Remainder of Georgia" — is the *larger* of the two (6,442–6,892 adults 25+ per vintage vs Fort Stewart's 3,374–3,460). A consumer who sums district rows lands 0.13–0.15% below the state total with no served explanation of where the residual went, and "Remainder of Georgia" is conceptually different from a military-base district: it is the state's unassigned-territory residual, not a district at all.
- **Evidence available**: Executed reconciliation, 2020: `dropped SDUs: {'00003': ('Fort Stewart School District, Georgia', 3374), '99999': ('Remainder of Georgia, Georgia', 6892)}`; sum(gold districts) + both dropped SDUs = state, exactly, for all 6 buckets in 2020, 2022 and 2024 (18/18). Universe shortfall: 10,266 of 6,996,425 (2020) ≈ 0.147%; 9,902 of 7,359,821 (2024) ≈ 0.135%. `_acs.sdu_to_district_code`'s own docstring already anticipates both ("the Census-only SDUs with no GCD standard district (e.g. Fort Stewart) **and any state-remainder pseudo-entries**") — only the served prose omits it.
- **Why uncertain**: The sentence uses "e.g.", so it is not strictly false, and the preceding clause ("District rows cover the ~180 standard (city/county) districts only") already tells a careful reader the district level is not a partition of the state. Whether to spend served-prose budget — `limitations` is what Data Talk truncates to 500 chars, and this text is shared across all eight census topics via `_acs.SDU_LIMITATIONS` — is a product call, not a data-correctness one.
- **Location**: `src/etl/census/acs/_acs.py` → `SDU_LIMITATIONS` (shared by all census topics), surfaced through `LIMITATIONS` in `transform.py`.
- **If confirmed, suggested fix**: Extend `SDU_LIMITATIONS` with one clause: "…are dropped, as is the Census's 'Remainder of Georgia' residual SDU; district rows therefore sum to roughly 0.15% below the state total." Because the constant is shared, verify the other seven census topics' reconciliations before changing it.

### Judgment Call 2: `masked_values` records the bronze column name and one event per (vintage, level) rather than per vintage

- **Severity if confirmed**: LOW
- **Suspicion**: The manifest's mask events name `"column": "B15003_001M"` — a bronze variable id that does not exist in gold — rather than the gold column the mask lands in (`num_adults_25_plus_moe`). And because `_acs.null_sentinels` is called once per (vintage, level) group, 2022 appears as two separate `count: 1` events instead of one `count: 2` event. A reviewer (or `/fix-from-reviews`) reading `masked_values` cannot map a mask to a served column without reading the transform, and the duplicated year entries read like a double-record until you check the level dimension. The aggregate is accurate — 6 events = 6 cells — so nothing is over- or under-counted.
- **Evidence available**: `masked_values` = six entries, all `{"column": "B15003_001M", "count": 1, "reason": "ACS annotation sentinel …", "years": [2022|2023|2024]}`. Gold has no `B15003_001M` column; the affected gold column is `num_adults_25_plus_moe` (12 NULLs/year in 2022–24). By contrast the second mask type records correctly against a gold name: `{"column": "attainment_rate_moe", "count": 1, …}`.
- **Why uncertain**: This is `_acs.null_sentinels`' shared behavior — it masks the raw cells deliberately (before bucket collapse, which is the *correct* ordering and the reason the bronze name is what's available at that point), and it is used identically by all eight census ACS topics. Fixing it in this topic alone would make the manifests inconsistent across the domain; fixing it in the shared helper is a cross-topic change outside this review's scope and would require re-running every census transform.
- **Location**: `src/etl/census/acs/_acs.py` → `null_sentinels` (the `manifest.record_masked(col, …)` call), invoked from `transform_group` in `transform.py`.
- **If confirmed, suggested fix**: Give `null_sentinels` an optional `gold_column_map` (or a `label=` suffix) so the recorded name is e.g. `num_adults_25_plus_moe (B15003_001M)`, and/or aggregate per vintage across levels before recording. Domain-wide change — decide at the `census/acs` level, not per topic.

### Judgment Call 3: Tract-level shares can be dominated by group-quarters populations, with no served caveat naming that mechanism

- **Severity if confirmed**: LOW
- **Suspicion**: The most extreme served value in this topic is a tract where 88% of adults 25+ report an associate degree as their highest attainment (2022, `13121001901`, 216 of 245 adults). It is faithful to bronze and I verified it cell-by-cell, but it is the signature of a small group-quarters tract rather than a residential community, and Data Talk/Data Explorer will happily narrate "88% of adults in this neighborhood hold an associate degree" from it. The served `limitations` warn that "tract-level margins can be large relative to the estimate" — a *precision* caveat — but say nothing about tract universes small enough that the composition itself is unrepresentative.
- **Evidence available**: Bronze `acs5_2022_tracts_b1.json`, `NAME = "Census Tract 19.01; Fulton County; Georgia"`: `B15003_001E = 245`, `B15003_021E = 216`, `B15003_020E = 14`, `B15003_023E = 15`, all other cells `0` — 25 of 25 detailed cells accounted for and the partition exact. Gold `attainment_rate = 0.881633` with `attainment_rate_moe = 0.135136`. Distribution context: `num_adults_25_plus` min is 0 (12 tracts/year) and 360 gold rows sit on a zero universe; the global max `attainment_rate` is 0.726–0.882 depending on vintage, always at tract grain, never at county/district/state grain.
- **Why uncertain**: Nothing is wrong with the data — masking or filtering these would violate §4b (extreme-but-conceivable values are preserved and documented, not NULLed), and the correct remedy is prose, not a transform change. Whether the existing "tract-level margins can be large" sentence is judged sufficient is Shane's call; the 500-char Data Talk truncation also means adding a sentence has a cost.
- **Location**: `transform.py` → the topic-specific string passed to `_acs.compose_limitations` (topic-specific caveats lead, so a new clause would land inside the truncation window).
- **If confirmed, suggested fix**: Add one clause to the topic-specific limitations, e.g. "Small tracts — dormitories, barracks, and other group-quarters tracts — can show extreme shares (one 2022 Fulton tract is 88% associate-degree among 245 adults); read tract shares alongside `num_adults_25_plus`."

## Notes

- **Freshness — mtime staleness is a checkout artifact, and it did not trigger here.**
  The skill's mtime gate printed `FRESH` on its own:
  `transform mtime : 2026-08-04T13:31:39.903488+00:00`,
  `manifest gen    : 2026-08-04T13:34:44.019577+00:00`,
  `validation ts   : 2026-08-04T13:34:44.110134+00:00`,
  `validation pass : True`, `read_loss events: 0 (0 unacknowledged)`.
  Content-based confirmation as instructed:
  ```
  $ git status --porcelain -- src/etl/census/acs/educational_attainment/
  ?? src/etl/census/acs/educational_attainment/data-review-kimi.md
  $ git log -1 --format='%cI %h %s' -- src/etl/census/acs/educational_attainment/transform.py
  2026-08-04T09:37:15-04:00 3d53ae5c feat(census): surface judgment-call caveats across all consumers (user feedback)
  ```
  The only non-clean entry is an untracked sibling review report, not a modification
  to `transform.py`; the last commit touching `transform.py` is
  2026-08-04T09:37:15-04:00 = 13:37:15Z, i.e. **2.5 minutes after** the manifest's
  `generated_at` of 13:34:44Z — the documented run-then-commit pattern, well inside
  the ~90-minute window. Artifacts treated as **FRESH**; full review performed.
- **Approval state.** `topic-status.yaml` lists `census/acs/educational_attainment:
  approved: false`, so this topic is **not** among the 56 approved topics whose
  `approved_gold_sha256` the orchestrator re-verified on 2026-09-03 — that run is not
  evidence about this gold. Instead, freshness rests on the mtime gate plus the
  git evidence above, and on `_validation.json` having been written by the same
  transform run that wrote the parquet (timestamps 91 ms apart). Current gold hash,
  for the record: `bb23563910b17c52b8be1de5347000097413e77a5cfb4a0bba30b54b782d8e2a`.
- **Contract `schema_hash`**:
  `62385068845d564204537b99f2432acf35010365b1e06af23445d75da994826b`; `version: 1.0.0`;
  `default_detail: counties` (correct per the census domain rule — tract-grain defaults
  would hand consumers ~2,796 rows/year). Neither fix in this report changes the schema,
  so `schema_hash` should be unchanged after they are applied.
- **Validation summary**: 22 checks, 22 pass, 0 fail, **0 warning**; 13 contract
  quality checks pass; 20/20 parquet files match the contract.
- **Manifest summary**: `total_bronze: 15690`, `total_gold: 94080`,
  `total_filtered_explicit: 10`, `years_processed: 5`, 40 files in `files_processed`,
  0 read-loss events, 7 `masked_values` entries (6 sentinel + 1 derived-MOE),
  1 categorical column with `unmapped_count: 0`. Note `row_counts.by_year[*].filtered`
  reads `0` while `filtered_explicit` reads `2` — these are two different trackers in
  `TransformManifest` (`filtered_by_year` vs `filtered_explicit_by_year`); the SDU
  drops are recorded on the explicit tracker, so this is expected bookkeeping, not a
  lost-row signal.
- **`value_coverage` sanity**: the contract reports 15,620 rows per `attainment_level`
  value (93,720 total) against 94,080 gold rows. The 360-row gap is exactly the
  zero-universe rows where the key metric is NULL (72/year × 5), which is how
  `value_coverage` is defined ("counted where the key metric is non-null"). Consistent.
- **External ground truth used**: B15003 variable labels and concept were fetched live
  from `https://api.census.gov/data/2024/acs/acs5/groups/B15003.json` during this review
  and are quoted verbatim in § Manifest Verification 2b, so the bucket-collapse verdict
  rests on the Census Bureau's own labels rather than on the bronze doc restating them.
- **Files read but not modified**: transform.py, download.py, `_acs.py`,
  bronze-data-structure.md, all 40 bronze JSON files, the contract, the manifest,
  `_validation.json`, `topic-status.yaml`, the districts dimension. The only file
  written by this review is this report. The pre-existing
  `data-review-claude.md` was overwritten without being read, as instructed.

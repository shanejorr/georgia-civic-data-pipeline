# Data Review: population_by_age

**Date**: 2026-09-03
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The bronze→gold arithmetic is exact. An independent re-implementation of the whole
pipeline (own JSON parse, own bracket map transcribed from the Census B01001 group
labels, own MOE math, own SDU join) reproduced **all 109,760 gold rows with zero
mismatches** on `population_count`, on `population_count_moe`, and on both NULL
patterns — and the seven-bracket collapse is semantically correct against the
authoritative Census variable labels fetched live from
`api.census.gov/data/2024/acs/acs5/groups/B01001.json`. v1 parity is **N/A — no v1
baseline entry** (`docs/rebuild/v1-baseline.yaml` has no `census/acs/population_by_age`
key; the baseline predates every non-education domain). The two Required Fixes are
both non-arithmetic: a §15b coverage gap (the exactly-holding geography-hierarchy
partition — state = Σ counties, county = Σ its tracts — is unenforced by any quality
check) and a stale `bronze-data-structure.md` suppression-marker section that still
reports Pass-A-only (counties+states) sentinel counts after districts and tracts
attached.

## Manifest Verification

### Categorical map table

| column | entries | bronze seen | unmapped | status |
|--------|---------|-------------|----------|--------|
| `age_bracket` | 7 | 7 | 0 | PASS |

`gold_values_produced` = `['18_24','25_44','45_64','5_17','65_plus','all','under_5']`
is **identical** to the contract `enum` for `age_bracket` (2c PASS). `unmapped_count`
is 0 with an empty `unmapped_values` (2d PASS). Every bronze key documented in
`bronze-data-structure.md` § "Bracket collapse map" appears in `bronze_values_seen`
(2a PASS) — the map is pinned, so the bronze "value" is the joined member-cell list.

### 2b Correctness — every map entry, verified semantically

Ground truth: the Census B01001 variable labels, fetched live this session
(`curl https://api.census.gov/data/2024/acs/acs5/groups/B01001.json`, HTTP 200).

| bronze key (joined member cells) | gold value | Census labels of the member cells | correct? |
|---|---|---|---|
| `B01001_003+B01001_027` | `under_5` | Male Under 5 years; Female Under 5 years | **YES** — ages 0–4 |
| `B01001_004+..._005+..._006+..._028+..._029+..._030` | `5_17` | M 5-9, 10-14, 15-17; F 5-9, 10-14, 15-17 | **YES** — ages 5–17, contiguous, the school-age span the name claims |
| `B01001_007+..._008+..._009+..._010+..._031+..._032+..._033+..._034` | `18_24` | M 18-19, 20, 21, 22-24; F 18-19, 20, 21, 22-24 | **YES** — ages 18–24 exactly (the singleton cells 20 and 21 are both included; dropping either would silently undercount) |
| `B01001_011+..._012+..._013+..._014+..._035+..._036+..._037+..._038` | `25_44` | M 25-29, 30-34, 35-39, 40-44; F same | **YES** — ages 25–44 |
| `B01001_015+..._016+..._017+..._018+..._019+..._039+..._040+..._041+..._042+..._043` | `45_64` | M 45-49, 50-54, 55-59, 60-61, 62-64; F same | **YES** — ages 45–64 (the 60-61 / 62-64 split cells are both present) |
| `B01001_020+..._021+..._022+..._023+..._024+..._025+..._044+..._045+..._046+..._047+..._048+..._049` | `65_plus` | M 65-66, 67-69, 70-74, 75-79, 80-84, 85+; F same | **YES** — ages 65 and over, open-ended top cell included |
| `B01001_001` | `all` | `Estimate!!Total:` | **YES** — the published total, not a derived sum |

Coverage/exclusivity of the collapse: 0–4, 5–17, 18–24, 25–44, 45–64, 65+ — **no gap,
no overlap, exhaustive over the age range**. The sex subtotals `B01001_002` (Male:)
and `B01001_026` (Female:) are deliberately not pulled; had either been swept into a
bracket the partition check would double-count, and it does not (see below).

**2e Asian/PI conflation (Risk 1): N/A.** Snippet output, verbatim:

```
SKIP: no demographic column
```

**2f Demographic mutual exclusivity (Risk 6): N/A** — this topic has no `demographic`
column (`_validation.json`: `demographics … "No demographic column (skipped)"`). The
analogous exclusivity question for the `age_bracket` axis is answered by the
`age_brackets_sum_to_all` contract check (passing) plus the independent recompute.

### Row-count reconciliation

| year | bronze | filtered | gold | expansion | expected |
|------|--------|----------|------|-----------|----------|
| 2020 | 3,138 | 2 (SDU) | 21,952 | 6.9955 | (1 + 159 + 180 + 2,796) × 7 = 21,952 |
| 2021 | 3,138 | 2 (SDU) | 21,952 | 6.9955 | 21,952 |
| 2022 | 3,138 | 2 (SDU) | 21,952 | 6.9955 | 21,952 |
| 2023 | 3,138 | 2 (SDU) | 21,952 | 6.9955 | 21,952 |
| 2024 | 3,138 | 2 (SDU) | 21,952 | 6.9955 | 21,952 |

Bronze 3,138/vintage = 1 state + 159 counties + 182 SDUs + 2,796 tracts, matching the
structure doc's per-level row table. The expansion factor is 6.9955 rather than 7.0
in every year because exactly two SDU rows drop per vintage; the factor is identical
across all five years (3a PASS). Actual parquet row count from disk = **109,760**,
equal to manifest `total_gold` (3b PASS). Per-level gold counts:
county 159×7=1,113, district 180×7=1,260, state 1×7=7, tract 2,796×7=19,572 per year.

`total_filtered_explicit` = 10 rows, one reason:
`"SDU codes with no GCD standard district (documented): ['00003', '99999']"`. Bronze
identifies these as `00003 = "Fort Stewart School District, Georgia"` and
`99999 = "Remainder of Georgia, Georgia"` — a DoD district and a residual
pseudo-geography, neither of which is a GCD district. Both drops are legitimate and
are quantified in the Value-Level section.

## Column Coverage

Against `bronze-data-structure.md` § "Gold Schema Classification":

| bronze column | gold column | status |
|---|---|---|
| (filename vintage) | `year` | MAPPED — `FILE_RE` → `pl.lit(vintage, Int32)` |
| `state` + `county` | `county_fips` | MAPPED — 5-digit concat, county rows only |
| `school district (unified)` | `district_code` | MAPPED — SDU → GCD via `sdu_to_district_code` |
| `state` + `county` + `tract` | `tract_geoid` | MAPPED — 11-digit concat, tract rows only |
| `B01001_0XXE` (pinned member-cell sets) | `age_bracket` | MAPPED — `BRACKET_CELLS` collapse, 7 values |
| `B01001_0XXE` (summed) | `population_count` | MAPPED — Int64, `unit: count`, key metric |
| `B01001_0XXM` (sqrt-sum-of-squares) | `population_count_moe` | MAPPED — Float64, `unit: count` |
| `NAME` | — | CORRECTLY EXCLUDED — dimension attribute; the reason holds: all three FK targets resolve (`_validation.json`: 180 district keys, 159 county keys, 2,796 tract keys) so every name is reachable by join |
| `state` (alone) | — | CORRECTLY EXCLUDED — constant `"13"` in all 15,690 bronze geography rows |

Every gold column traces back to bronze; nothing is fabricated. The male/female
subtotals `B01001_002`/`B01001_026` are not pulled at all (download.py), so no
unhandled conditional column exists. `require_columns(df, list(VARIABLES), …)` runs
per file group and hard-fails on any missing pinned variable, closing the
silent-NULL data-loss hole.

**Contract prose fidelity** (contradictions only): none found. The contract's year
range (2020–2024), suppression scheme (`-555555555` = controlled estimate, MOE columns
only), percentage scale (n/a — pure counts), demographic convention (n/a), the
`~180 standard districts` claim (exactly 180 distinct `district_code` values in gold),
and both `not_in_gold` claims all agree with `bronze-data-structure.md`. The
`age_bracket` description's assertion "The six brackets are mutually exclusive and sum
exactly to 'all'" is verified true, not just asserted.

## Value-Level Spot Checks

### Whole-table independent recomputation (strongest evidence)

Rather than sample, I re-derived the entire gold table from bronze without importing
`transform.py` or `_acs.py`: own `json.loads` of all 40 files, own 1:1 batch join on
the geography component columns, bracket membership transcribed from the Census group
labels above, `math.sqrt` MOE math, own SDU→`district_code` dict read straight from
`data/gold/education/_dimensions/districts.parquet`
(`district_type == 'standard' and district_census_id is not null`). Output, verbatim:

```
expected rows: 109760  gold rows: 109760
expected keys unique: 109760  gold keys unique: 109760
gold rows with no expected match: 0
expected rows with no gold match: 0
population_count MISMATCHES: 0
population_count_moe MISMATCHES: 0
```

and, from the batch-merge integrity pass:

```
geography rows compared: 15690  NAME mismatches: 0  key-set mismatches: 0
```

MOE comparison used `abs(gold - expected) > 1e-9` plus an exclusive-OR on NULL-ness, so
both the value and the NULL-propagation behavior are covered.

### 4a Extreme-row traces

**Global max, every year** — `population_count` max is the state `all` row in all five
vintages (2020: 10,516,579 → 2024: 10,940,407).

2024 trace, `data/bronze/census/acs/population_by_age/acs5_2024_states_b2.json`, row
`NAME="Georgia"`, `state="13"`:
`"B01001_001E": "10940407"`, `"B01001_001M": "-555555555"`.
Expected: `age_bracket='all'`, `population_count=10940407`, MOE NULLed (sentinel).
Gold: `{'year': 2024, county/district/tract NULL, 'age_bracket': 'all',
'population_count': 10940407, 'population_count_moe': None}` — **MATCH**.

**Global max MOE, 2024** — state `25_44`, MOE 9158.753626995323.
Bronze `acs5_2024_states_b1.json` (E cells) 367532, 374678, 360657, 353321, 373096,
390559, 380453, 375279 → sum **2,975,575** = gold. M cells 1416, 1446, 3806, 4067,
1293, 1091, 4810, 4771 → Σm² = 83,882,768 → √ = **9158.753626995323** = gold.
**MATCH**. Same shape verified for 2020 (`65_plus`, 8215.354587599977), 2021/2022
(`25_44`), 2023 (`5_17`) via the whole-table recompute.

**Global min MOE, 2024** — county `13113` (Fayette), `under_5`, MOE exactly 5.0.
Bronze `acs5_2024_counties_b1.json`, `NAME="Fayette County, Georgia"`:
`B01001_003E="2690"`, `B01001_003M="4"`, `B01001_027E="2536"`, `B01001_027M="3"`.
Expected 2690+2536 = **5226**, √(4²+3²) = **5.0**. Gold: `population_count=5226`,
`population_count_moe=5.0` — **MATCH**. (The tiny published MOE is a source property —
county age-sex cells are heavily controlled — not a transform artifact.)

**Global min `population_count` = 0** (854 rows, mostly tracts). Trace: 2020 tract
`13017960501`, bronze `acs5_2020_tracts_b1.json`,
`NAME="Census Tract 9605.01, Ben Hill County, Georgia"`:
`under_5` cells `B01001_003E="0"`, `B01001_027E="0"` with M `"14"`, `"14"` → count 0,
MOE √(14²+14²) = 19.79898987322333. `5_17` cells all `"0"` with six M `"14"` → count 0,
MOE √(6·196) = 34.292856398964496. Gold rows carry exactly those values — **MATCH**.
A true zero is preserved as 0, not NULLed (`zero_is_real: true` in the contract).

### 4b Ordinary traces — one entity per detail level (single era)

**County, 2024, `13001` Appling** (the structure doc's own sample row). Bronze
`acs5_2024_counties_b1.json` + `_b2.json`, `NAME="Appling County, Georgia"`:

| bracket | bronze E cells | expected | gold `population_count` | gold `population_count_moe` | verdict |
|---|---|---|---|---|---|
| `under_5` | 501 + 610 | 1,111 | 1,111 | 130.8166656049603 = √(93²+92²) | MATCH |
| `5_17` | 661+763+450+711+480+329 | 3,394 | 3,394 | 386.0310868310996 | MATCH |
| `18_24` | 89+28+108+552+103+61+151+300 | 1,392 | 1,392 | 287.11844245885703 | MATCH |
| `25_44` | 644+554+804+502+582+498+440+602 | 4,626 | 4,626 | 421.070065428546 | MATCH |
| `45_64` | 389+597+532+265+355+519+718+514+364+286 | 4,539 | 4,539 | 392.17470596661383 | MATCH |
| `65_plus` | 170+402+452+304+199+52+379+332+351+332+231+227 | 3,431 | 3,431 | 356.2583332358697 | MATCH |
| `all` | `B01001_001E="18493"` (`M="-555555555"`) | 18,493 | 18,493 | None | MATCH |

Six brackets sum to 1,111+3,394+1,392+4,626+4,539+3,431 = **18,493** = the published
total, exactly (matches the structure doc's stated sample).

**State, 2024** — every bracket traced cell-by-cell above; bracket sum
636,230+1,905,268+1,039,088+2,975,575+2,747,437+1,636,809 = **10,940,407** = published
`B01001_001E`, exactly, matching the structure doc's Statistics section verbatim.

**Tract, 2020, `13017960501`** — traced above (`all` = 869, MOE 256.0 published).

**District, 2024, `660`** — 7 rows present, keys resolve in the districts dimension.
All 180 standard districts carry all 7 brackets in all 5 years; recomputed values are
byte-equal to gold (whole-table pass).

### 4c Sentinel year-attribution (Risk 3): N/A

`grep -nE '20[0-2][0-9]|FY[0-2][0-9]' transform.py` returns only docstring prose
(lines 8, 336, 354–355, 384), a column `example` (line 352), and the `source_url`
(line 437) — no year is parsed out of a data string anywhere. `year` comes solely from
the filename via `FILE_RE` and is materialized as `pl.lit(vintage, dtype=pl.Int32)`.
There is no year-bearing data column in this source (structure doc: "No year column
inside the files"). Nothing to mis-attribute.

### 4d Aggregate reconciliation / feasibility screen (Risk 4)

The transform derives **no** aggregate rows — state, county, district and tract rows
are all published independently by the Census — so the feasibility screen applies.
Both nesting relations hold **exactly, with zero tolerance**:

```
=== state vs sum(counties) by year x bracket ===   35 combinations
max abs diff: 0

=== county vs sum(tracts) ===                      5,565 combinations
rows: 5565  non-zero diffs: 0
```

No `.mean()` is applied to anything during aggregation (there is no aggregation), so
the percentage-averaging failure mode is structurally impossible here.

District rows do **not** sum to the state, and the gap is fully explained by the two
dropped SDUs — bronze `B01001_001E` for `00003` + `99999` per vintage vs the observed
gap:

| year | Σ district `all` | state `all` | gap | Fort Stewart + Remainder (bronze) | residual |
|------|------------------|-------------|-----|-----------------------------------|----------|
| 2020 | 10,488,615 | 10,516,579 | 27,964 | 10,005 + 17,959 = 27,964 | **0** |
| 2021 | 10,599,008 | 10,625,615 | 26,607 | 9,692 + 16,915 = 26,607 | **0** |
| 2022 | 10,696,270 | 10,722,325 | 26,055 | 9,690 + 16,365 = 26,055 | **0** |
| 2023 | 10,796,423 | 10,822,590 | 26,167 | 10,355 + 15,812 = 26,167 | **0** |
| 2024 | 10,915,601 | 10,940,407 | 24,806 | 9,702 + 15,104 = 24,806 | **0** |

That zero residual is also proof the SDU→`district_code` map is injective onto
**disjoint** areas: if any charter or city district had inherited its host county's
SDU estimates, the district sum would exceed the state total. It does not, in any year.

### 4e Dedup tie-break (Risk 5): N/A

Single era, one pinned API pull per (vintage, level, batch); `files_processed` shows no
year covered by two eras or two sources. `assert_no_natural_key_collisions` ran clean
and `grain_uniqueness` passed; the independent recompute produced 109,760 **unique**
keys matching gold's 109,760 unique keys 1:1, so `deduplicate_by_levels` had nothing
to discard and no tie-break was exercised.

### 4f Suppression semantics

One marker type exists: the ACS annotation `-555555555` (controlled estimate). I
enumerated **every** sentinel cell in all 40 bronze files independently:

```
TOTAL sentinel cells: 1521
manifest masked entries: 70  sum of counts: 1521
manifest masked by column: {'B01001_001M': 1455, 'B01001_011M': 6, 'B01001_012M': 7,
 'B01001_016M': 17, 'B01001_035M': 6, 'B01001_036M': 8, 'B01001_039M': 3,
 'B01001_040M': 19}
```

Every sentinel is on an `*M` column — **zero** estimate (`*E`) cells are sentinels,
which is why `population_count` has `null_count: 0` in all five years.

Marker → gold trace. Bronze `acs5_2020_counties_b1/b2.json`,
`NAME="Gwinnett County, Georgia"` (`state=13, county=135`) carries
`B01001_012M = -555555555` (a `25_44` member) and
`B01001_016M/039M/040M = -555555555` (all `45_64` members), plus
`B01001_001M = -555555555`. Gold:

```
25_44   population_count=256185  population_count_moe=None
45_64   population_count=242970  population_count_moe=None
all     population_count=926414  population_count_moe=None
18_24   population_count=84663   population_count_moe=2064.356800555563
5_17    population_count=188846  population_count_moe=3053.3850068407687
65_plus population_count=92789   population_count_moe=2441.689988512055
under_5 population_count=60961   population_count_moe=128.2692480682724
```

Exactly the right behavior: the sentinel NULLs the MOE only for the brackets whose
member cells were annotated, the estimate is preserved, the row is preserved, and the
unaffected brackets keep real MOEs. This confirms the masking happens on the raw cells
**before** the bracket sum — a NULL-skipping horizontal sum would have produced an
understated 25_44/45_64 MOE instead of NULL.

Full arithmetic reconciliation of gold NULL MOEs, per year (`001M` sentinels on
retained rows + one NULL per (row, bracket) touched by ≥1 member-cell sentinel):

| year | `001M` sentinels (all levels) | bracket-NULLs from member cells | expected | gold `null_moe` |
|------|-------------------------------|---------------------------------|----------|-----------------|
| 2020 | 155 + 131 + 1 + 2 = 289 | 6 county + 4 district = 10 | 299 | **299** |
| 2021 | 157 + 133 + 1 + 2 = 293 | 2 + 2 = 4 | 297 | **297** |
| 2022 | 157 + 133 + 1 + 2 = 293 | 5 + 5 = 10 | 303 | **303** |
| 2023 | 157 + 130 + 1 + 2 = 290 | 5 + 5 = 10 | 300 | **300** |
| 2024 | 157 + 129 + 1 + 3 = 290 | 3 + 3 = 6 | 296 | **296** |

Exact in all five years — and the exactness also proves neither dropped SDU row
carried a `001M` sentinel, so no mask was double-counted against a discarded row.

## Validation Cross-Read

**5a.** `_validation.json` (`timestamp` 2026-08-04T13:34:38.367710+00:00):
`"passed": true`, **22 pass / 0 fail / 0 warning**. The four required checks are all
green: `contract_parquet_schema` ("All 20 parquet file(s) match the contract"),
`contract_quality_sql` ("All 6 contract quality checks pass"), `grain_uniqueness`
("One row per grain tuple `['year','county_fips','district_code','tract_geoid','age_bracket']`"),
and `foreign_keys` ("district_code -> districts: all 180 keys resolve; county_fips ->
counties: all 159 keys resolve; tract_geoid -> tracts: all 2796 keys resolve").
Contract `schema_hash`: `44031e6060a33d4ed7c11c5bd524780c58d72ab1a39aa35fad4a12cfa2ffef31`.
There are **no warnings to explain or escalate** — `null_rate_spikes` passed.

**5b §4b masking audit.** One masking helper is used: `_acs.null_sentinels(df,
list(VARIABLES), manifest, vintage)` in `transform_group`.

- *Recorded on the manifest?* YES — 70 `masked_values` entries, counts summing to 1,521,
  each with a `reason` ("ACS annotation sentinel (suppressed/inapplicable/controlled)")
  and a `years` list. Counts verified **against bronze**, not against logs: my
  independent sentinel enumeration also totals 1,521, with the identical per-column
  breakdown.
- *Documented in the column's contract `description`?* YES — `population_count_moe`
  carries a `null_meaning` naming the `-555555555` annotation and both routes to NULL
  ("either the 'all' row's own MOE or a bracket containing at least one controlled
  member cell"), and the topic `limitations` repeats it in served prose.
- *Range guard present so the mask stays enforceable?* YES — both metrics declare
  `unit: count`, which auto-derives `population_count_non_negative` and
  `population_count_moe_non_negative` quality checks; a sentinel that escaped masking
  would be `-555555555 < 0` and would fail the contract SQL rather than ship.

No unrecorded or undocumented mask. No `masked_values` entry lacks a reason.

**5c §15b coverage judgment.** The contract carries 6 quality checks: 4 auto-derived
(`non_empty`, `age_bracket_in_allowed_values`, and the two non-negativity checks) and
2 authored (`age_brackets_sum_to_all`, `at_most_one_geography_fk_per_row`). The
authored partition check is the right headline invariant and is NULL-guarded correctly.
**Gap:** the geography-hierarchy partition (state = Σ counties; county = Σ its tracts)
is a second, equally structural partition invariant that this review proved holds with
**zero** deviation across 35 + 5,565 groupings, and nothing enforces it — see Required
Fix 1. Bracket completeness is already implicitly covered (a missing bracket row makes
`parts <> total` fire), and there is no co-null or component-total invariant to author
(`population_count_moe` is an uncertainty sibling, not a `metric_component`).

**5d v1 parity.** Snippet output, verbatim:

```
key in baseline: False
DIFFERS from v1
  v1:  None
  now: 85704d9874f51c326dbefb60ec20ad0cdfe1a8312457e1fd6dc13d94b1260dd7
```

`DIFFERS` here is an artifact of there being **no baseline entry at all** (`v1: None`):
`docs/rebuild/v1-baseline.yaml` predates every non-education domain. Recorded as
**N/A — no v1 baseline**, not as an unexplained difference.

## Cross-Era Consistency

**Eras.** One era only (structure doc § Eras: "vintages 2020–2024 (single era — pinned
API pull, no drift)"). All 40 files share one schema per (level, batch); schema drift
would hard-fail through `require_columns` rather than silently NULL. There are
therefore **no overlap years and no era boundary** — but all five vintages and all four
detail levels were checked individually rather than sampled.

**3c cross-year column completeness (Risk 2).** Snippet output, verbatim (the script
prints one line per flagged column; it printed none):

```
census id_rules: ['county_fips', 'district_code', 'tract_geoid']
shape (109760, 7) cols ['year', 'county_fips', 'district_code', 'tract_geoid', 'age_bracket', 'population_count', 'population_count_moe']
3c sweep done (no output above = no flags)
```

No column is ~100% NULL in some years and populated in others, and none is 100% NULL
in every year. `population_count` is 0.00% NULL in all five years;
`population_count_moe` is 1.35–1.38% NULL in all five, a flat rate with no era
signature (the year-by-year reconciliation in 4f accounts for every one of them).

**3d year-over-year level continuity.** State-level `population_count`, all seven
brackets, all four adjacent year pairs:

| bracket | 2021/2020 | 2022/2021 | 2023/2022 | 2024/2023 |
|---|---|---|---|---|
| `18_24` | 1.0027 | 1.0330 | 0.9775 | 1.0113 |
| `25_44` | 1.0080 | 1.0085 | 1.0134 | 1.0141 |
| `45_64` | 1.0134 | 0.9991 | 1.0054 | 1.0036 |
| `5_17` | 1.0190 | 0.9941 | 1.0137 | 1.0012 |
| `65_plus` | 1.0140 | 1.0410 | 1.0265 | 1.0351 |
| `all` | 1.0104 | 1.0091 | 1.0094 | 1.0109 |
| `under_5` | 0.9872 | 0.9869 | 1.0060 | 0.9955 |

Every ratio sits in [0.977, 1.041] — no >10x jump anywhere, and no ~1.5–2x single-year
level shift that reverts (the cumulative-publication signature). The pattern is
demographically coherent (`65_plus` rising fastest, `under_5` drifting down) and is
exactly what overlapping 5-year vintages sharing ~80% of their sample should look like.
County-level mean `population_count` moves 18,897.7 → 19,659.3 monotonically. State
bracket MOEs stay in a narrow band (1,455–9,283) across all years with no scale break.

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| Silent column drops | PASS | `_acs.require_columns(df, list(VARIABLES), paths[0].name)` hard-fails on any missing pinned variable; `merge_batches` additionally hard-fails if the 1:1 batch join loses a row or if `NAME` differs across batches (independently verified: 15,690 rows compared, 0 NAME mismatches, 0 key-set mismatches) |
| Era routing correctness | PASS | Single era; `FILE_RE` raises on any unexpected bronze filename and on any unknown level, so a stray file cannot be silently skipped or mis-attributed. All 40 files appear in `files_processed` |
| Filter logic logged + justified | PASS | The only filter is the SDU drop, recorded via `manifest.record_filtered` with the SDU codes in the reason string and capped at `MAX_DROPPED_SDUS = 5`; both dropped codes identified in bronze and their populations reconciled to the district/state gap exactly (4d) |
| Normalization map completeness | PASS | `BRACKET_CELLS` consumes all 46 sex-by-age cells plus `B01001_001`; the only unused table cells are the sex subtotals 002/026, which are deliberately never downloaded |
| `strict=False` casts | PASS | None. Casts are `strict=True` on purpose (docstring: the §3 `strict=False` convention is for textual suppression markers; this source is verified all-numeric, so a non-numeric cell must hard-fail). Consistent with the structure doc's "every `B01001_*` cell is a numeric string" |
| Dedup keys + tie-break | PASS (moot) | `DEDUP_KEYS` = per-level geography keys + `age_bracket`, matching the grain; `assert_no_natural_key_collisions` runs before dedup; no duplicate keys exist so no tie-break was exercised |
| Year extraction | PASS | Filename-only (`FILE_RE`), materialized as `pl.lit(vintage, Int32)`; no data-embedded year exists to be mis-attributed (4c) |
| §4b masking (5b) | PASS | Sentinels NULLed on raw cells before bracket summation, NULL-propagating addition and `moe_sum`, all 1,521 masks recorded and reconciled against bronze, documented in `null_meaning` + `limitations`, guarded by non-negativity quality checks |
| Read loss (precondition 4) | PASS | No `read_loss` section in the manifest; `record_read_loss` is a documented no-op when nothing is lost, so the absent section means zero events, not "not recorded" |

## Required Fixes

### Fix 1: Author a geography-hierarchy partition quality check (§15b coverage gap)

- **Severity**: MEDIUM
- **Issue**: The contract enforces the *within-geography* partition
  (`age_brackets_sum_to_all`) but nothing enforces the *across-geography* partition,
  even though it holds exactly in the shipped data. A future vintage that mis-assembles
  a `tract_geoid`, drops a tract, mis-joins a batch for one level, or double-counts a
  county would leave `age_brackets_sum_to_all` green (it is per-row-group) and ship
  silently. Since state/county/tract rows are the same table, the invariant is directly
  expressible in contract SQL.
- **Evidence**: Executed this review, zero tolerance, zero violations:
  `=== state vs sum(counties) by year x bracket ===` → 35 combinations,
  `max abs diff: 0`; `=== county vs sum(tracts) ===` → `rows: 5565  non-zero diffs: 0`.
  So the invariant is not merely plausible, it is exact in all five vintages — an
  authored check would have zero false-positive cost today. The district level is
  deliberately excluded (its sum is state minus the two dropped SDUs: 27,964 / 26,607 /
  26,055 / 26,167 / 24,806, residual 0 every year).
- **Location**: `QUALITY_CHECKS` in `src/etl/census/acs/population_by_age/transform.py`
  (the same list that already holds `age_brackets_sum_to_all`); it flows into the
  contract through `write_data_dictionary(..., quality_checks=QUALITY_CHECKS)`.
- **Suggested fix**: Add two pivot-style checks (no self-join), e.g.
  `state_equals_county_sum` — group by `year, age_bracket`, compare
  `MAX(CASE WHEN county_fips IS NULL AND district_code IS NULL AND tract_geoid IS NULL
  THEN population_count END)` to
  `SUM(CASE WHEN county_fips IS NOT NULL THEN population_count END)`, `mustBe: 0`
  mismatching groups; and `county_equals_tract_sum` — group by
  `year, age_bracket, COALESCE(county_fips, SUBSTR(tract_geoid, 1, 5))`, comparing the
  county row to the sum of that county's tract rows. NULL-guard both the same way
  `age_brackets_sum_to_all` does. If the maintainer judges exact ACS additivity too
  fragile to pin at zero tolerance for future vintages, encode it with a small relative
  tolerance rather than dropping it — but it currently holds exactly.

### Fix 2: Refresh the stale Pass-A-only suppression-marker counts in `bronze-data-structure.md`

- **Severity**: LOW
- **Issue**: The structure doc's § "Suppression Markers" still reports the sentinel
  census taken when only counties + states were on disk (Pass A). Districts and tracts
  have since attached (all 40 files are checksummed in the same doc), so the stated
  counts now understate reality by roughly 2x for the totals column and by ~2x for the
  member cells. Since this table is the artifact a reviewer reconciles
  `manifest.masked_values` against, an understated count invites a future review to
  conclude the transform over-masked.
- **Evidence**: Doc says of `B01001_001M`: *"156–158 cells per vintage (155–157 of 159
  county rows + the state row)"* and of the member columns: *"1–4 cells per column per
  vintage, ~35 cells total across all vintages"*. Independently enumerated from bronze
  this session:
  `B01001_001M by (year,level): {(2020,'counties'):155, (2020,'districts'):131,
  (2020,'states'):1, (2020,'tracts'):2, (2021,…):157/133/1/2, (2022,…):157/133/1/2,
  (2023,…):157/130/1/2, (2024,…):157/129/1/3}` — i.e. **289–293 per vintage**, not
  156–158; and `member-cell sentinel TOTAL: 66` (35 county + 31 district), not ~35 —
  the doc's "~35" is exactly the county-only subtotal
  (`member-cell sentinels at COUNTY level only: 35`). Total across all 40 files:
  `TOTAL sentinel cells: 1521`, which equals the manifest's masked sum exactly.
- **Location**: `data/bronze/census/acs/population_by_age/bronze-data-structure.md`
  § "Suppression Markers" (documentation only — no `transform.py` change; the transform
  and gold are correct as shipped).
- **Suggested fix**: Restate both rows with the all-levels counts — `B01001_001M`:
  289–293 cells per vintage (155–157 of 159 counties, 129–133 of 182 SDUs, the state
  row, 2–3 of 2,796 tracts); member columns `011M/012M/016M/035M/036M/039M/040M`: 66
  cells total across all vintages (35 county-level, 31 district-level, none at state or
  tract level), and note that a district-level sentinel is the same controlled cell as
  its county twin for county-coterminous SDUs.

## NEEDS_JUDGMENT

### Judgment Call 1: District rows are resident population, not enrolled students — the served prose never says so

- **Severity if confirmed**: MEDIUM
- **Suspicion**: `district_code`-keyed rows are ACS estimates of **people living inside
  the district's geographic boundary**, not students enrolled in that district. This
  platform also serves district-grain enrollment topics, and the `5_17` bracket reads
  as "school-age children in the district". A Data Talk or MCP consumer asking "how
  many students are in Fulton County Schools" could be answered, with a citation, from
  this topic's `5_17` figure — which counts private-school, home-schooled, charter, and
  non-enrolled children alike, and excludes out-of-zone enrollees. The gap between the
  two is large and systematic, not noise.
- **Evidence available**: The served `limitations` covers the SDU universe gap (which
  districts are missing) but says nothing about what a district row *measures*; the
  `district_code` column description says only "Census unified-school-district estimates
  mapped onto the ~180 standard districts via the dimension's `district_census_id`". The
  only place "residents" appears is the `population_count` description
  ("Estimated residents in the age group") — which does not travel with the district
  column, and Data Talk grounds its narrator on a 500-char sentence-truncated prefix of
  `limitations`, where this caveat is absent entirely. Supporting fact from this review:
  Σ district rows = state − the two dropped SDUs exactly (residual 0 in all five years),
  confirming these are geographic residence estimates partitioning the state, with no
  enrollment semantics whatsoever.
- **Why uncertain**: Nothing in the data is wrong, and the topic title
  ("Population by Age Group (ACS)") plus the key metric's own description are arguably
  sufficient for a careful reader. Whether a conflation caveat belongs in `limitations`
  is a product/grounding judgment for the maintainer, not a data defect this review can
  prove.
- **Location**: `LIMITATIONS` (`_acs.compose_limitations(...)`, topic-specific leading
  sentence) in `src/etl/census/acs/population_by_age/transform.py`.
- **If confirmed, suggested fix**: Add one clause to the **topic-specific** (leading)
  portion of `LIMITATIONS`, so it survives the 500-char truncation — e.g. "District rows
  count residents living inside the school district's boundary, not enrolled students;
  do not read the 5_17 bracket as enrollment." Re-run the transform to re-emit the
  contract.

## Notes

- **Freshness (precondition 2) — FRESH, and mtime staleness is not even in play here.**
  `transform.py` mtime `2026-08-04T13:31:33+0000` is *earlier* than manifest
  `generated_at` `2026-08-04T13:34:38.298900+00:00`, and `_validation.json` `timestamp`
  `2026-08-04T13:34:38.367710+00:00` is later than `generated_at`, so the skill's own
  freshness test returns FRESH. Content-based corroboration, as run:
  - `git status --porcelain -- src/etl/census/acs/population_by_age/` →
    `?? src/etl/census/acs/population_by_age/data-review-kimi.md` (an untracked review
    artifact only; **no tracked file in the topic dir is modified**).
  - `git log -1 --format='%cI %h %s' -- src/etl/census/acs/population_by_age/transform.py`
    → `2026-08-04T09:37:15-04:00 3d53ae5c feat(census): surface judgment-call caveats
    across all consumers (user feedback)` = `2026-08-04T13:37:15Z`, i.e. **2 minutes
    after** the manifest was generated — the run-then-commit ordering, not a later edit.
- **Approval state.** `topic-status.yaml` has `census/acs/population_by_age:
  approved: false`, so this topic carries no `approved_gold_sha256` baseline and the
  orchestrator's 2026-09-03 `check_approved_topics.py` clean result does not cover it.
  Gold on disk is instead corroborated directly: it reproduces byte-for-byte from bronze
  under an independent re-implementation (109,760/109,760 rows, 0 mismatches).
- **Bronze integrity.** `uv run python scripts/check_bronze_freshness.py census acs
  population_by_age` → `PASS: all 40 bronze file checksums match; no unanalyzed files`.
  The 2026-09-02 re-download recorded in commit `66683eb0` was a skip-existing no-op —
  every checksum in `bronze-data-structure.md` and `_provenance.md` is unchanged, and
  the JSON files still carry their 2026-08-03 mtimes.
- **Validation summary counts**: 22 pass / 0 fail / 0 warning; `passed: true`;
  timestamp `2026-08-04T13:34:38.367710+00:00`.
- **Contract `schema_hash`**: `44031e6060a33d4ed7c11c5bd524780c58d72ab1a39aa35fad4a12cfa2ffef31`;
  `version: 1.0.0`; `available_years` 2020–2024 with `year_gaps: []`;
  `default_detail: counties` (per `src/etl/census/CLAUDE.md`, so consumers don't get
  ~2,800 tract rows/year by default).
- **Census B01001 labels were fetched live** from
  `https://api.census.gov/data/2024/acs/acs5/groups/B01001.json` (HTTP 200, 251,518
  bytes) to verify the bracket collapse semantically rather than trusting the pinned map
  in `download.py`. This is the authoritative source for the mapping and is what makes
  the 2b verdicts evidence rather than assertion.
- **Extreme-but-real values, preserved and not masked** (correct per §4b): 854 gold rows
  have `population_count = 0` (mostly small tracts; `zero_is_real: true`), and 2,973
  tract-level rows have an MOE larger than the estimate itself — both are genuine ACS
  behavior and the contract's `limitations` already warns that "tract-level margins can
  be large relative to the estimate". At the other end, 98 of 4,749 county bracket rows
  have a relative MOE under 1% (median county relative MOE is 8.8%, median tract 36.2%),
  concentrated in `under_5` — a consequence of the Census controlling county age-sex
  cells to population estimates, faithfully carried from bronze (e.g. Fayette 2024
  `under_5`: bronze M cells `"4"` and `"3"` → gold MOE 5.0). No transform involvement.
- **Scope caveat**: this review verified values, mappings and invariants; it did not
  re-run the transform, the validator, or `check_approved_topics.py`, and it modified no
  file other than this report.

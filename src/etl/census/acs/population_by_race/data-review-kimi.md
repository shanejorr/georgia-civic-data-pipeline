# Data Review: population_by_race

**Date**: 2026-09-04
**Reviewer**: Kimi (automated data review)
**Status**: PASS

## Summary

Independent third review of the B03002 bronze→gold pipeline: all seven risk hypotheses are ruled out with executed evidence — the 9-entry variable→demographic map is semantically correct (verified against the live Census `variables.json`), the Asian/PI convention is split (B03002_007 is a standalone NHPI cell), every spot check traced bronze→gold exactly, and the cross-level feasibility screen is exact in all 90 (year × demographic) combinations. v1 parity: N/A — no v1 baseline entry (baseline predates the census domain). Validation is fully green (22/22 checks pass) and artifacts are FRESH (transform mtime 2026-08-04T13:31:56Z ≤ manifest 13:34:35.84Z ≤ validation 13:34:35.91Z); `read_loss` section absent (zero events).

## Manifest Verification

Categorical map table (`demographic` — the only recoded column):

| column | entries | bronze seen | unmapped | status |
|--------|---------|-------------|----------|--------|
| demographic | 9 | 9 | 0 | PASS |

Full map review (2b — every entry verified semantically against the live Census dictionary
`https://api.census.gov/data/2024/acs/acs5/variables.json`, fetched this review):

| bronze → gold | Census API label (quoted) | correct? |
|---------------|---------------------------|----------|
| B03002_001 → all | "Estimate!!Total:" | ✓ |
| B03002_003 → white | "…Not Hispanic or Latino:!!White alone" | ✓ |
| B03002_004 → black | "…Not Hispanic or Latino:!!Black or African American alone" | ✓ |
| B03002_005 → native_american | "…Not Hispanic or Latino:!!American Indian and Alaska Native alone" | ✓ |
| B03002_006 → asian | "…Not Hispanic or Latino:!!Asian alone" | ✓ |
| B03002_007 → pacific_islander | "…Not Hispanic or Latino:!!Native Hawaiian and Other Pacific Islander alone" | ✓ |
| B03002_008 → other | "…Not Hispanic or Latino:!!Some other race alone" | ✓ |
| B03002_009 → multiracial | "…Not Hispanic or Latino:!!Two or more races:" | ✓ |
| B03002_012 → hispanic | "…Hispanic or Latino:" | ✓ |

- **2a Completeness** — PASS. The structure doc's categorical axis is the 9 pinned variable ids; all 9 appear in `bronze_values_seen`. No documented value was never encountered.
- **2c Contract cross-check** — PASS. `gold_values_produced` = {all, asian, black, hispanic, multiracial, native_american, other, pacific_islander, white} equals the contract `enum` exactly (and equals the distinct values in the gold parquet, verified by scan).
- **2d Unmapped** — PASS. `unmapped_count: 0`, `unmapped_values: []`.
- **2e Asian/PI (Risk 1)** — PASS — split convention. `grep -iE 'pacific[ _-]?islander|native[ _-]?hawaiian|nhpi' bronze-data-structure.md` hits the B03002_007 row ("Not Hispanic, Native Hawaiian/Other Pacific Islander alone → `pacific_islander`"); the math test printed `SPLIT: separate pacific_islander bucket -> bare Asian is Asian-only` (race buckets present at 2024 state level: asian, black, hispanic, multiracial, native_american, other, pacific_islander, white). The bronze publishes NHPI as its own variable, so bare `asian` is Asian-only by construction.
- **2f Mutual exclusivity (Risk 6)** — PASS — single convention. No `asian_pacific_islander` rollup exists anywhere in gold (distinct demographic scan: 9 keys, no rollup key); a per-natural-key overlap query for groups containing both a rollup and its split keys returned 0 groups. `all` is the only total (`has_total: true`, `total_value: 'all'`).

Row-count reconciliation (3a):

| year | bronze rows | filtered (explicit) | gold rows | expected | expansion |
|------|-------------|---------------------|-----------|----------|-----------|
| 2020 | 3,138 | 2 | 28,224 | (3,138−2)×9 = 28,224 | 8.994 |
| 2021 | 3,138 | 2 | 28,224 | 28,224 | 8.994 |
| 2022 | 3,138 | 2 | 28,224 | 28,224 | 8.994 |
| 2023 | 3,138 | 2 | 28,224 | 28,224 | 8.994 |
| 2024 | 3,138 | 2 | 28,224 | 28,224 | 8.994 |

Expansion factor ≈ 9 (unpivot of the 9 E/M pairs), identical across years. The 2 filtered
rows/vintage are the documented SDU drops `['00003', '99999']` (`filtered_explicit_by_reason`),
verified in bronze: `acs5_2024_districts_b1.json` has exactly 182 SDU rows including
"Fort Stewart School District, Georgia | SDU 00003 | B03002_001E = 9702" and
"Remainder of Georgia, Georgia | SDU 99999 | B03002_001E = 15104". All 5 expected vintages
present (2020–2024 per the structure doc).

## Column Coverage

From the structure doc's Gold Schema Classification:

| bronze column | gold column | verdict |
|---------------|-------------|---------|
| (filename vintage) | year | MAPPED — FILE_RE `acs5_(?P<vintage>\d{4})_...`; doc: "filename vintage = gold year" |
| state + county | county_fips | MAPPED — verified 13+001 → '13001' (Appling trace) |
| school district (unified) | district_code | MAPPED — SDU map verified: dim 660 Fulton County has `district_census_id='02280'`; bronze SDU 02280 "Fulton County School District" row → gold district_code='660' |
| state + county + tract | tract_geoid | MAPPED — verified 13+121+011100 → '13121011100' |
| B03002_00XE (variable id) | demographic | MAPPED — 9 values, map table above |
| B03002_00XE (value) | population_count | MAPPED — strict Int64 cast |
| B03002_00XM (value) | population_count_moe | MAPPED — strict Int64 cast + sentinel NULLing |
| NAME | — | CORRECTLY EXCLUDED — names live in the counties/districts/tracts dimensions; `star_schema_compliance` passes |
| state (alone) | — | CORRECTLY EXCLUDED — constant "13" |

Every gold column traces to bronze; no fabricated columns. `detail_level` is pipeline-only
(dropped at export, split into per-level files). All 20 bronze files have byte-identical
column lists (manifest `files_processed`), so no conditional-column handling is needed;
`_acs.require_columns` hard-fails on any missing pinned column.

**Contract prose fidelity** — no contradictions found: vintages 2020–2024 (doc: "vintages
2020–2024 only"), suppression scheme (-555555555 controlled-estimate → NULL `population_count_moe`
with `null_meaning` "Controlled estimate…" — matches the doc's Suppression Markers table),
percentage scale n/a (both metrics `unit: count`), split race convention (limitations: "every
other category is the not-Hispanic 'alone' group"), "~180 standard districts" (180 verified),
Fort Stewart drop documented ("its few Census-only districts (e.g. the Fort Stewart military
district)… are dropped" — the "e.g." non-exhaustively covers the 99999 remainder pseudo-entry,
which the transform docstring and structure doc ETL §3 both name explicitly).

## Value-Level Spot Checks

**4a Extreme-row traces** (manifest per-year max/min):

- `population_count` global MAX — 2024 state 'all' = 10,940,407. Bronze `acs5_2024_states_b1.json`,
  row "Georgia": `B03002_001E = 10940407` → gold 10,940,407. **MATCH.**
- `population_count_moe` global MAX — 2024 state 'multiracial' = 9,182. Same bronze row:
  `B03002_009M = 9182` → gold 9,182. **MATCH.**
- `population_count` global MIN (0; 42,571 rows) — traced 2020 county 13001: bronze
  `acs5_2020_counties_b1.json` "2020 Appling County, Georgia": `B03002_006E = 0`, `B03002_007E = 0`
  → gold asian = 0, pacific_islander = 0. **MATCH.** (Zeros are real estimates; contract
  `null_semantics.zero_is_real: true`.)
- `population_count_moe` global MIN (1; 10 rows) — traced 2022 county 13265: bronze
  `acs5_2022_counties_b1.json` "2022 Taliaferro County, Georgia": `B03002_006E = 1`,
  `B03002_006M = 1` → gold asian = 1, MOE = 1. **MATCH.**

**4b Ordinary traces** (single era → one entity per detail level, all 18 columns each):

- County, `acs5_2024_counties_b1.json` "Appling County, Georgia" → gold year=2024/counties,
  county_fips=13001: all 9 E/M pairs MATCH, e.g. `all 18493/-555555555 → 18493/None`,
  `white 12492/53 → 12492/53`, `hispanic 1992/-555555555 → 1992/None`. (Matches the structure
  doc's quoted sample row exactly.) **ALL MATCH.**
- District, `acs5_2023_districts_b1.json` "Fulton County School District, Georgia" (SDU 02280)
  → gold year=2023/districts, district_code='660': all 9 pairs MATCH, e.g.
  `all 609290/51 → 609290/51`, `black 234639/3456 → 234639/3456`. Also verifies the
  SDU→district_code join. **ALL MATCH.**
- Tract, `acs5_2022_tracts_b1.json` "Census Tract 111; Fulton County; Georgia"
  → gold year=2022/tracts, tract_geoid='13121011100': all 9 pairs MATCH, e.g.
  `all 2443/356 → 2443/356`, `hispanic 128/122 → 128/122`. **ALL MATCH.**
- State, `acs5_2021_states_b1.json` "Georgia" → gold year=2021/states: all 9 pairs MATCH, e.g.
  `all 10625615/-555555555 → 10625615/None`, `hispanic 1048474/604 → 1048474/604`. **ALL MATCH.**

**4c Sentinel year-attribution (Risk 3)** — N/A. `grep -nE '20[0-2][0-9]|FY[0-2][0-9]' transform.py`
hits only docstring/prose/example/source_url literals; no year is parsed from cell content
(structure doc: "No year column inside the files"). `year` comes solely from the filename vintage.

**4d Aggregate-row reconciliation (Risk 4)** — the transform derives no rows (state/county/
district/tract all come from bronze), so the feasibility screen was run:

- State row vs Σ(county rows): diff = 0 for all 9 demographics × all 5 years (max |diff| = 0).
- County row vs Σ(tract rows, county = `tract_geoid[0:5]`): exact in all 45 (year × demographic)
  combinations — "NONE — all 45 combos exact"; 0 counties unmatched either direction.
- District rollup gap is exactly the documented drops: 2024 Σ(district 'all') = 10,915,601 vs
  state 10,940,407, gap 24,806 = Fort Stewart 9,702 + Remainder of Georgia 15,104 (bronze-quoted
  above). Gold has 180 distinct district codes/vintage, all ⊆ the standard-district map (180
  entries). **No violation.**

**4e Dedup tie-break (Risk 5)** — N/A. Single era; `files_processed` shows exactly one file per
(year, level); no overlap years. `grain_uniqueness` passes; the `sort_col` tie-break is
documented as moot.

**4f Suppression semantics** — PASS. The only suppression is the ACS annotation family
(≤ −222,222,222; only −555555555 observed), only on MOE cells:

- State 2024 `B03002_001M = -555555555` → gold MOE NULL, estimate preserved (trace above);
  note `B03002_012M = 548` is a real value at state level and survives → gold 604/548-style
  per-year values (2021 hispanic MOE 604 traced, MATCH).
- County: Appling 2024 `B03002_001M`/`B03002_012M = -555555555` → both NULL in gold (trace above).
- Tract: 2021 gold NULL-MOE rows are tract 13061960300 'all' (2,883) and 13125010100 'all'
  (2,903); bronze "Census Tract 9603, Clay County" `B03002_001M = -555555555` and
  "Census Tract 101, Glascock County" `B03002_001M = -555555555`. **MATCH** — estimate kept,
  MOE NULL.
- Full bronze-side sentinel audit (every B03002 cell, all 20 files) equals the manifest
  `masked_values` counts exactly per level per year: 2020: 287/239/1/2 = 529; 2021: 295/247/1/2 = 545;
  2022: 297/249/1/2 = 549; 2023: 293/239/1/2 = 535; 2024: 292/237/1/3 = 533
  (counties/districts/states/tracts). Zero sentinels on any E (estimate) column — consistent
  with 0 NULLs in `population_count`.

## Validation Cross-Read

`_validation.json`: `passed: true`, timestamp 2026-08-04T13:34:35.908560+00:00; 22/22 checks
pass including `contract_parquet_schema`, `contract_quality_sql`, `grain_uniqueness`,
`foreign_keys` ("district_code -> districts: all 180 keys resolve", "county_fips -> counties:
all 159 keys resolve", tract + demographic FKs also pass), and `null_rate_spikes` ("No NULL
rate spikes above threshold" — no warnings to explain).
Contract `schema_hash`: `b2023587a4bb27251d9d237ef764bd2ff1931d35e8c893252ed5345fe0f50efd`.

- **5b §4b masking audit** — PASS. The mask mechanism is `_acs.null_sentinels` (there are no
  `_null_*` helpers in transform.py): every mask is recorded in `masked_values` with count,
  reason ("ACS annotation sentinel (suppressed/inapplicable/controlled)"), and year — counts
  re-verified against the bronze audit above (exact equality, all 20 level-years). Handling is
  documented in `population_count_moe`'s `null_meaning` ("Controlled estimate… annotation
  -555555555 in the source") and in `limitations`. Range guard present: `unit: count` auto-derives
  the `population_count_moe_non_negative` quality check, keeping the mask enforceable.
- **5c §15b coverage judgment** — PASS. The contract's `quality` list covers this topic's real
  invariants: the B03002 partition identity (`race_partition_sums_to_all`, NULL-guarded),
  the at-most-one-geography-FK structural fact, both non-negativity bounds, the demographic
  enum, and non-emptiness. Co-null invariants don't apply (estimates are never NULL); grain
  uniqueness and geography nulling are validator-enforced. A state-vs-county-sum check was
  considered and judged non-obvious: cross-level additivity is an empirical B03002 property
  (verified exact here), not a Census guarantee for detailed tables, so its absence is not a gap.
- **5d v1 parity** — N/A — no v1 baseline (script output: "v1 baseline entry present: False";
  the baseline predates every non-education domain).

## Cross-Era Consistency

Single era (2020–2024 pinned API pull; all 20 files share one schema per level) — there are no
overlap years and no era boundary. Cross-year NULL sweep (3c): no column is ~100% NULL in any
subset of years; `population_count` is 0% NULL in every year and `population_count_moe` NULL
share is flat at 1.87–1.95% per year (the controlled-estimate annotation), so no era-localized
rename signature. Year-over-year continuity (3d): state-level adjacent-year ratios are 0.97–1.07
for every demographic except multiracial (1.125–1.149 all four pairs — a sustained, directional
rise consistent with real ACS multiracial-identification growth, not a spike-and-revert) and
native_american (0.795–0.971, a sustained monotone decline, decelerating: 17,433 → 13,866 →
11,377 → 10,235 → 9,940 — not the cumulative-publication signature). No >10× jumps anywhere; no
~1.5–2× single-year shifts that revert.

## Transform Logic Risks

| risk | severity | details |
|------|----------|---------|
| silent column drops | PASS | `_acs.require_columns` hard-fails on any missing pinned column; all 20 files carry the identical 18 E/M + geography schema (`files_processed`) |
| era routing correctness | N/A | single era; `FILE_RE` + `LEVEL_TO_DETAIL` raise on unexpected names/levels |
| filter logic logged+justified | PASS | only filter is the SDU drop (2/vintage), recorded via `record_filtered` with reason, hard-capped at 5, documented in limitations + structure doc |
| normalization map completeness vs structure doc | PASS | 9/9 map entries match the doc's column table exactly |
| `strict=False` casts | PASS | none — `strict=True` is deliberate (docstring): the source is verified all-numeric (doc null-scan + successful strict casts), so a non-numeric cell must hard-fail |
| dedup keys + tie-break | PASS | per-level geography keys + `demographic`; `grain_uniqueness` passes; tie-break documented moot (one row per key by construction) |
| year extraction | PASS | filename vintage via `FILE_RE`; matches doc ("filename vintage = gold `year`"); no in-file year parsing |
| §4b mask recording (Step 5b) | PASS | masked counts re-verified cell-by-cell against bronze (see 4f audit); documented in `null_meaning` + `limitations`; ≥0 range guard present |

## Notes

- Preconditions: all artifacts present; FRESH (transform 13:31:56Z ≤ manifest 13:34:35.84Z ≤
  validation 13:34:35.91Z); `passed: true`; `read_loss` section absent = zero events (not
  "unrecorded"). Manifest `row_counts.total_filtered: 0` with `filtered_explicit: 2`/year is the
  tracker split between implicit and explicit filtering — the gold arithmetic closes
  ((3,138−2)×9 = 28,224), so there is no accounting discrepancy.
- Parquet actuals: 141,120 total rows == manifest `total_gold`; per-year per-level files exact:
  states 9, counties 1,431 (159×9), districts 1,620 (180×9), tracts 25,164 (2,796×9), all 5 years.
- `metric_stats` null counts equal the masked totals (529/545/549/535/533) — internal consistency
  between the mask record and the gold NULL profile.
- `schema_hash`: `b2023587a4bb27251d9d237ef764bd2ff1931d35e8c893252ed5345fe0f50efd`; contract
  `version: 1.0.0`, `available_years` 2020–2024, `year_gaps: []`.
- Caveat (informational, not a finding): the contract `limitations` names only Fort Stewart as
  the dropped SDU example; the 99999 "Remainder of Georgia" pseudo-entry is dropped too and is
  covered by the "e.g." phrasing and documented in the transform docstring + structure doc.

# Data Review: population_by_age

**Date**: 2026-09-04
**Reviewer**: Kimi (automated data review)
**Status**: PASS

## Summary

Bronze-to-gold accuracy verified end to end: every categorical map entry (the
B01001 cell-list → age-bracket collapse) matches the authoritative Census
variable labels, all extreme and ordinary spot traces tie out to the raw JSON
at full float precision, and every cross-level feasibility screen closes
exactly (state = Σ counties; county = Σ tracts; state − districts = the two
dropped SDUs). v1 parity: N/A — no v1 baseline entry for this topic
(`v1: None`; the baseline predates the census domain). Preconditions all green:
artifacts FRESH (transform mtime 2026-08-04T13:31:33Z ≤ manifest
2026-08-04T13:34:38Z ≤ validation 2026-08-04T13:34:38Z), validation
`passed: true` (22 pass / 0 fail / 0 warning), zero `read_loss` events.

## Manifest Verification

One categorical mapping: `age_bracket` (joined member-cell list → bracket).

| column | entries | bronze seen | unmapped | status |
|--------|---------|-------------|----------|--------|
| age_bracket | 7 | 7/7 | 0 | PASS |

Full map review (labels quoted from the live Census dictionary,
`https://api.census.gov/data/2024/acs/acs5/variables.json`, fetched this
review):

| bronze (member cells) → gold | correct? |
|------------------------------|----------|
| `B01001_003+B01001_027` → `under_5` | ✓ "Male/Female: Under 5 years" |
| `B01001_004+005+006+028+029+030` → `5_17` | ✓ M/F "5 to 9", "10 to 14", "15 to 17 years" |
| `B01001_007+008+009+010+031+032+033+034` → `18_24` | ✓ M/F "18 and 19", "20", "21", "22 to 24 years" |
| `B01001_011…014+035…038` → `25_44` | ✓ M/F "25 to 29", "30 to 34", "35 to 39", "40 to 44 years" |
| `B01001_015…019+039…043` → `45_64` | ✓ M/F "45 to 49", "50 to 54", "55 to 59", "60 and 61", "62 to 64 years" |
| `B01001_020…025+044…049` → `65_plus` | ✓ M/F "65 and 66", "67 to 69", "70 to 74", "75 to 79", "80 to 84", "85 years and over" |
| `B01001_001` → `all` | ✓ "Estimate!!Total:" |

Cell-union check (executed): the 7 lists cover exactly
`{B01001_001, 003–025, 027–049}` — 47 cells, 47 unique, no gaps/dupes;
`B01001_002/026` (sex subtotals) excluded, consistent with the documented
no-sex-split decision. The brackets form a gapless, non-overlapping age
partition (0–4, 5–17, 18–24, 25–44, 45–64, 65+). Contract cross-check:
`gold_values_produced` = {`18_24`, `25_44`, `45_64`, `5_17`, `65_plus`, `all`,
`under_5`} = the contract `enum` exactly. `unmapped_count` = 0.

Row-count reconciliation (per year, identical all 5 vintages):

| year | bronze rows | filtered_explicit | gold rows | expansion | assessment |
|------|------------|-------------------|-----------|-----------|------------|
| 2020–2024 (each) | 3,138 | 2 | 21,952 | 6.9955 | ✓ explained |

Assessment: bronze 3,138/year = 1 state + 159 counties + 182 districts +
2,796 tracts (matches the structure doc's per-level row counts). The 2
`filtered_explicit` rows/year are the documented SDU drops (`00003` = "Fort
Stewart School District, Georgia", `99999` = "Remainder of Georgia, Georgia"
— NAMEs quoted from `acs5_2024_districts_b2.json`). Gold 21,952/year =
(3,138 − 2) geographies × 7 brackets = 3,136 × 7, the documented unpivot.
(`filtered: 0` in the manifest is the derived `max(bronze − gold, 0)` figure,
which is 0 by construction for an expand transform; the explicit-filter
accounting is the additive channel — `RowCountTracker.record_filtered`.)
Actual parquet row count: 109,760 = manifest `total_gold` ✓. Per-level gold
breakdown per year: 7 state + 1,113 county (159×7) + 1,260 district (180×7) +
19,572 tract (2,796×7) rows ✓.

## Column Coverage

| bronze column | gold column | status |
|---------------|-------------|--------|
| filename vintage | `year` | MAPPED (FILE_RE → `pl.lit(vintage)`) |
| `state`+`county` | `county_fips` | MAPPED (string concat, zero-pad preserved) |
| `school district (unified)` | `district_code` | MAPPED via `sdu_to_district_code` (standard districts only) |
| `state`+`county`+`tract` | `tract_geoid` | MAPPED (11-digit concat) |
| B01001_0XXE pinned member sets | `age_bracket` | MAPPED (BRACKET_CELLS collapse) |
| B01001_0XXE summed / 001E direct | `population_count` | MAPPED |
| B01001_0XXM sqrt-sum / 001M direct | `population_count_moe` | MAPPED (Float64) |
| `NAME` | — | CORRECTLY EXCLUDED (batch-equality check then drop; names live in dimensions) |
| `state` (alone) | — | CORRECTLY EXCLUDED (constant `"13"` — verified: the only value across all 40 files) |

No gold column lacks a bronze source; no bronze value column is unaccounted
for (`require_columns` hard-fails on all 94 pinned variables). No era rename
maps exist (single pinned-schema era) — nothing to typo-check there.

Contract prose fidelity (contradiction audit vs the structure doc): year
range (2020–2024), suppression scheme (annotation `-555555555`, MOE columns
only), no-sex-split convention, "sum exactly to the total", "~180 standard
districts", and the Fort Stewart example all agree with the bronze evidence —
no contradictions found. `null_semantics` (`suppressed_to_null: true`,
`zero_is_real: true`) matches observed behavior (sentinels → NULL; 854
published zero-count rows preserved).

## Value-Level Spot Checks

Extreme rows first (bronze file + quoted values → expected → gold):

1. **population_count global MAX — state 2024 `all` = 10,940,407.**
   `acs5_2024_states_b2.json`: `NAME="Georgia"`, `B01001_001E="10940407"`,
   `B01001_001M="-555555555"`. → gold (all-FKs-NULL row, `all`): 10,940,407 /
   MOE NULL. **MATCH** (direct value + sentinel-to-NULL).
2. **population_count global MIN — 0.** 854 zero rows (155–190/year), e.g.
   tract `13029980000` 2024 (all 7 brackets 0). `acs5_2024_tracts_b2.json`
   row `county="029", tract="980000"`: `NAME="Census Tract 9800; Bryan
   County; Georgia"`, `001E="0"`, `001M="14"` → gold `all` = 0 / 14.0; b1
   member cells all `"0"` (under_5 MOEs 14,14) → gold `under_5` = 0 /
   19.79898987322333, `5_17` = 0 / 34.292856398964496. **MATCH**
   (zero-is-real, MOE still published — served, not NULLed).
3. **population_count_moe global MAX — 9,282.60286773058 (2023, state
   `5_17`).** `acs5_2023_states_b1.json`: E cells [351395, 384351, 235542,
   338808, 368035, 224830] sum = 1,902,961; M cells [4582, 4771, 1274, 4517,
   4331, 1275] → √ΣM² = 9,282.60286773058. Gold: 1,902,961 /
   9,282.60286773058. **MATCH** (exact float equality on the sqrt-sum).
4. **population_count_moe global MIN — 5.0 (2024).** `13113`
   `acs5_2024_counties_b1.json` county="113" (`Fayette County, Georgia`):
   `003E=2690`, `027E=2536` → 5,226; `003M=4`, `027M=3` → √(16+9) = 5.0.
   Gold `13113`/`under_5`: 5,226 / 5.0. **MATCH** (same value at district
   `656` = Fayette County, per the districts dim).
5. **2020 MOE max — state `65_plus` 8,215.354587599977.**
   `acs5_2020_states_b2.json`: 12 member E cells sum = 1,459,361; √ΣM² =
   8,215.354587599977. Gold identical. **MATCH**.

Ordinary traces (one entity, all columns, both ends of the era + one district
+ one tract):

6. **Appling County (`13001`) 2024, all 7 brackets.** Bronze (b1+b2 merged on
   state/county; NAME equal across batches: "Appling County, Georgia"):
   `001E=18493`, `001M=-555555555`; member sums — under_5 1,111, 5_17 3,394,
   18_24 1,392, 25_44 4,626, 45_64 4,539, 65_plus 3,431. Gold: identical
   counts, `all` MOE NULL, bracket MOEs equal to √ΣM² at full precision
   (e.g. `5_17` 386.0310868310996). **MATCH** — and identical to the
   structure doc's quoted sample row.
7. **Appling County 2020.** `001E=18428`, `001M=-555555555`; under_5 cells
   654+447=1,101, MOEs 146,95 → 174.1866814656046. Gold: 18,428 / NULL;
   1,101 / 174.1866814656046. **MATCH**.
8. **Fulton County School District (SDU `02280` → district_code `660`)
   2024.** `acs5_2024_districts_b2.json`: `NAME="Fulton County School
   District, Georgia"`, `001E=612069`, `001M=49`; `5_17` member cells sum =
   112,566, √ΣM² = 2,936.2343230743695. Gold `660`: `all` = 612,069 / 49.0;
   `5_17` = 112,566 / 2,936.2343230743695. **MATCH** (SDU→standard-district
   mapping via the dim's `district_census_id` confirmed: dim row `660` =
   "Fulton County", `district_census_id="02280"`, `district_type=standard`).

Sentinel year-attribution (Risk 3): **N/A** — the bronze has no year column
or year-bearing strings ("No year column inside the files" — structure doc);
`year` comes only from the filename regex. Grep of transform.py for
`20[0-2][0-9]|FY[0-2][0-9]` finds only docstring/prose/source-URL literals.

Aggregate-row reconciliation (Risk 4 — feasibility screen; aggregates COME
FROM BRONZE, nothing derived):

- state `all` vs Σ county `all`: **0 mismatches** across all 35
  year×bracket combinations (exact equality, not ≈).
- county vs Σ its tracts (tracts nest via geoid prefix): **0 mismatches**
  across all 5,565 year×county×bracket combinations (795 for `all`).
- state − Σ districts per year = 27,964 / 26,607 / 26,055 / 26,167 / 24,806
  (2020→2024) — exactly equals the sum of the two dropped SDUs' bronze
  `001E` per vintage (Fort Stewart + Remainder of Georgia). The
  `filtered_explicit=2/year` accounting reconciles at the value level.

Dedup tie-break (Risk 5): **N/A** — no overlap years; single era, 40 files =
5 vintages × 4 levels × 2 batches, and the two batches per group are
disjoint variable slices joined 1:1 (NAME-equality + row-count hard-fails),
not competing eras.

Suppression semantics (4f):

- Total-level: state 2024 `all` — bronze `001M="-555555555"` → gold MOE NULL,
  count preserved (trace 1). ✓
- Member-cell level: Clarke County (`13059`) 2024 — bronze
  `acs5_2024_counties_b1.json` county="059" has `011M/012M/035M/036M` =
  `-555555555` (E cells all present, sum 35,092) and b2 `039M/040M` =
  `-555555555` → gold `25_44` = 35,092 / MOE **NULL**, `45_64` = 23,322 /
  MOE **NULL**. Forsyth County (`13117`) `016M` sentinel → gold `45_64` MOE
  NULL while its `25_44` MOE (1,215.52) is unaffected. ✓ The mask is
  surgically scoped: sentinel NULLs the affected bracket's MOE only, count
  survives, sibling brackets untouched — exactly the documented
  known-bad-before-summation behavior.

## Validation Cross-Read

`_validation.json`: **passed: true — 22 pass / 0 fail / 0 warning**, incl.
`contract_parquet_schema` (all 20 parquet files), `contract_quality_sql`
(all 6), `grain_uniqueness` ([year, county_fips, district_code, tract_geoid,
age_bracket]), `foreign_keys` (180 district, 159 county, 2,796 tract keys
resolve), and 4× `geography_nulling`. Contract `schema_hash`:
`44031e6060a33d4ed7c11c5bd524780c58d72ab1a39aa35fad4a12cfa2ffef31`.

§4b masking audit: the only mask path is `_acs.null_sentinels` (ACS
annotation family ≤ −222,222,222 → NULL, row kept). Manifest `masked_values`
= 70 events / 1,521 cells. **Counts independently re-verified from raw
bronze** (full sentinel scan of all 40 files): 31 distinct (column, vintage)
groups, 0 mismatches vs the manifest, grand total 1,521 = 1,521; sentinels
occur on MOE columns only (zero on any `*E` column). Per-vintage `B01001_001M`
masks: 289 / 293 / 293 / 290 / 290 (2020–2024) = counties (155–157) +
districts (129–133) + state (1) + tracts (2–3). Handling is documented in
`population_count_moe`'s `null_meaning` (controlled estimate, quotes the
`-555555555` annotation); range guard present (`unit: count` auto-derives the
≥ 0 quality checks on both metric columns).

§15b coverage judgment: the contract's quality list covers this topic's real
invariants — the partition invariant (`age_brackets_sum_to_all`, NULL-guarded,
zero tolerance) and the structural one-geography-FK rule, plus enum, non-empty,
and non-negativity on both metrics. An estimate↔MOE co-null check would be
wrong here (controlled estimates legitimately pair a present count with a NULL
MOE). No missing obvious invariant.

v1 parity output (verbatim):

```
DIFFERS from v1
  v1:  None
  now: 85704d9874f51c326dbefb60ec20ad0cdfe1a8312457e1fd6dc13d94b1260dd7
```

`v1: None` = no baseline entry for `census/acs/population_by_age` — recorded
as **N/A — no v1 baseline** (the baseline predates every non-education
domain), not as a difference to explain.

## Cross-Era Consistency

Single era (pinned-variable API pull, one schema per (level, batch) for all
vintages) — no era routing, no overlap years. Cross-year NULL sweep (per
column × year): no ~100%-NULL years for any column; `population_count` is
0% NULL in every year; `population_count_moe` NULLs are 299 / 297 / 303 /
300 / 296 of 21,952 (≈1.35%, uniform) — the controlled-estimate population,
fully accounted for by the sentinel recount above. Year-over-year state
`all` totals: 10,516,579 → 10,625,615 → 10,722,325 → 10,822,590 →
10,940,407 (ratios 1.0104 / 1.0091 / 1.0094 / 1.0109 — smooth ~1% growth, no
>10x jumps, no reverting 1.5–2x shifts). Largest county-level `all` YoY move:
McIntosh (`13191`) 2020→2021 = 14,217 → 11,291 (ratio 0.794) — verified
source-faithful (bronze `001E` ties out for all 5 vintages: 14217, 11291,
11183, 11187, 11312), non-reverting (stays ≈11.2–11.3k), consistent with the
ACS population-control rebenchmarking between the 2020 and 2021 vintages —
not a transform defect, and the contract's no-differencing limitation covers
the interpretation hazard.

## Transform Logic Risks

| risk | severity | details |
|------|----------|---------|
| Silent column drops | PASS | `require_columns` hard-fails on any of the 94 pinned variables; batch join is 1:1-validated with row-count and NAME-equality hard-fails |
| Era routing correctness | N/A | single era by design; FILE_RE + unknown-level raise guard the file grammar |
| Filter logic logged+justified | PASS | sole filter = SDU drops (`00003`, `99999`), recorded via `record_filtered` with codes named; value-level reconciliation closes exactly |
| Normalization map completeness | PASS | BRACKET_CELLS union = exactly the 46 sex-by-age cells + total (executed); matches the structure doc's collapse table and Census labels |
| `strict=False` casts | PASS | none used — `strict=True` deliberate and justified (verified all-numeric source; any non-numeric cell is schema drift and must hard-fail) |
| Dedup keys + tie-break | PASS | keys = level geography + `age_bracket`; `assert_no_natural_key_collisions` precedes dedup; tie-break documented moot (pinned pull, one row per key); no overlap years |
| Year extraction | PASS | filename vintage only; no in-data year strings exist to misattribute |
| §4b mask recording | PASS | 1,521 masked cells recorded on the manifest; counts re-verified from bronze (31/31 groups match); `null_meaning` + range guard present |

## Notes

- Contract `schema_hash`: `44031e6060a33d4ed7c11c5bd524780c58d72ab1a39aa35fad4a12cfa2ffef31`; contract version 1.0.0; validation summary 22 pass / 0 fail / 0 warning.
- Documentation precision nit (not a data issue, no fix required): the structure doc's suppression table quotes `B01001_001M` sentinels as "156–158 cells per vintage (155–157 of 159 county rows + the state row)" — accurate for the county+state levels it parenthetically scopes to, but the same sentinel also appears on 129–133 district rows and 2–3 tract rows per vintage (manifest + independent recount: 289–293 total per vintage). The served contract prose (`null_meaning`) is complete and correct.
- Zero-population rows are real published estimates (e.g. Bryan County tract 9800, a zero-population tract with `001E=0, 001M=14`); the contract's `zero_is_real: true` semantics are correct and these rows are properly served with their MOEs.
- `population_count_moe` is Float64 by design (sqrt-sum-of-squares is non-integer; the `all` row's published integer MOE is cast to Float64 to match) — verified consistent across traces.
- This review is independent: all findings derive from transform.py, bronze-data-structure.md, the ODCS contract, `_transform_manifest.json`, `_validation.json`, the raw bronze JSON, the gold parquet, `src/etl/census/CLAUDE.md`, and the live Census variable dictionary.

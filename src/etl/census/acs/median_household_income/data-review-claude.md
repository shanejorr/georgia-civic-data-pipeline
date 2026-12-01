# Data Review: median_household_income

**Date**: 2026-09-05
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Values are faithful to bronze end to end. All 141,120 gold rows reconcile exactly
(15,690 bronze rows minus 10 documented SDU drops, times 9 iterations); all 27
value-level traces (global/per-year extremes, one entity per geography level, and
every sentinel marker type) MATCH; the 80,845 median / 82,084 MOE masks reconcile
file-by-file to a full bronze sentinel census; and the median-of-union feasibility
screen finds 0 violations across 885 parent/child comparisons. The 2.0.0 move of the
nine overlapping B19013 iterations onto the topic-specific `race_iteration`
categorical is implemented and documented correctly: no demographics FK, `all` is
the derived total pin, `entity_always_has_total_row` passes, the sibling `poverty`
contract uses the identical shape, `population_by_race` verifiably stays on
`demographic`, and the contract CI lint passes. v1 parity: N/A — no v1 baseline
(census domain). Two Required Fixes, both §15b coverage gaps rather than data
inaccuracies: the served MOE `null_meaning` asserts a co-null invariant (NULL MOE
iff jam-value median, "1,239 rows") that no quality check enforces (MEDIUM), and
the positivity check is looser than the source's censoring window [2499, 250001]
(LOW).

## Manifest Verification

| Column | Entries | Bronze seen | Unmapped | Status |
|--------|---------|-------------|----------|--------|
| race_iteration | 9 | 9 / 9 documented | 0 | PASS |

Full map review (`categorical_mappings.race_iteration.map_used`, pinned in
`download.py` `DEMOGRAPHIC_BY_TABLE`, imported as `ITERATION_BY_TABLE`):

| Bronze (table id) | Census table | Gold | Correct? |
|-------------------|--------------|------|----------|
| B19013 | Median household income, all households | `all` | Yes — the total (`total_value`) |
| B19013B | Black or African American alone householder | `black` | Yes — race-alone iteration; includes Hispanic members (documented, not "fixed") |
| B19013C | American Indian and Alaska Native alone householder | `native_american` | Yes |
| B19013D | Asian alone householder | `asian` | Yes — Asian-only; NHPI is its own table (E) |
| B19013E | Native Hawaiian and Other Pacific Islander alone householder | `pacific_islander` | Yes |
| B19013F | Some other race alone householder | `other` | Yes |
| B19013G | Two or more races householder | `multiracial` | Yes |
| B19013H | White alone, not Hispanic or Latino householder | `white` | Yes — the only not-Hispanic iteration the Census publishes |
| B19013I | Hispanic or Latino householder (any race) | `hispanic` | Yes |

- **2a completeness**: the bronze doc's Era table lists exactly these nine table
  ids; `bronze_values_seen` has all nine — no documented value the transform never
  encountered (`_acs.require_columns` hard-fails on a missing pinned column).
- **2b correctness**: every entry verified semantically above. The §6a overlap
  (B–G include Hispanic householders; H is not-Hispanic; I is any-race) is exactly
  what the column description and `limitations` state.
- **2c contract cross-check**: `gold_values_produced` (9, sorted) == contract `enum`
  (9). `has_total: true` / `total_value: 'all'` are derived by the emitter's
  `find_sentinel` over the enum (`src/utils/contract_emitter.py:741-753`).
- **2d unmapped**: 0.
- **2e Asian/PI (Risk 1)**: **PASS — split convention.** Executed: race buckets
  present at the 2024 state row = `['asian','black','hispanic','multiracial',
  'native_american','other','pacific_islander','white']` → script printed `SPLIT`.
  Bronze names NHPI explicitly (`| B19013E_001E/M | NHPI alone (incl. Hispanic
  members) → pacific_islander |`). Metric is a median, so the count math test does
  not apply. 2024 state: asian 110,971 (B19013D `'110971'`), pacific_islander
  71,551 (B19013E `'71551'`) — two distinct source cells.
- **2f mutual exclusivity (Risk 6)**: **PASS — single convention.** No rollup key
  (`asian_pacific_islander`) alongside its split keys. The §6a overlap between
  `hispanic` and B–G is the documented reason the axis moved OFF `demographic`;
  on `race_iteration` the rows are declared non-additive, and medians cannot
  double-count.

Row-count reconciliation (manifest `row_counts` vs parquet):

| Year | Bronze rows (4 files) | Filtered (SDU drops) | Gold | Expected (bronze − 2) × 9 | Parquet |
|------|----------------------:|---------------------:|-----:|--------------------------:|--------:|
| 2020 | 3,138 | 2 | 28,224 | 28,224 | 28,224 |
| 2021 | 3,138 | 2 | 28,224 | 28,224 | 28,224 |
| 2022 | 3,138 | 2 | 28,224 | 28,224 | 28,224 |
| 2023 | 3,138 | 2 | 28,224 | 28,224 | 28,224 |
| 2024 | 3,138 | 2 | 28,224 | 28,224 | 28,224 |
| **Total** | 15,690 | 10 | 141,120 | 141,120 | **141,120** |

Expansion factor 8.994 every year = 9 × 3,136 / 3,138 (constant, as a pinned
single-era pull should be). Per level per year: state 9 (1 × 9), county 1,431
(159 × 9), district 1,620 (180 × 9), tract 25,164 (2,796 × 9). Every one of the
15,680 (year, geography) entities has exactly 9 rows. The two filtered rows per
year are SDU `00003` = bronze NAME `'Fort Stewart School District, Georgia'` and
`99999` = `'Remainder of Georgia, Georgia'` — both absent from the standard-district
map, recorded under `filtered_explicit_by_reason`, and the 180 surviving
`district_code`s are all `district_type == 'standard'`. **3b**: parquet sum
141,120 == manifest `total_gold`.

## Column Coverage

| Bronze column | Gold column | Status |
|---------------|-------------|--------|
| (filename vintage) | `year` | MAPPED — `FILE_RE` on `acs5_{vintage}_{level}_b1.json` |
| `state` + `county` | `county_fips` | MAPPED — `_acs.assemble_geography` |
| `school district (unified)` | `district_code` | MAPPED — `_acs.sdu_to_district_code` via the districts dim `district_census_id`, standard only |
| `state` + `county` + `tract` | `tract_geoid` | MAPPED |
| B19013{,B..I} table id | `race_iteration` | MAPPED — unpivot of the 9 table pairs |
| `B19013*_001E` (9 cols) | `median_household_income` | MAPPED — Int64, strict cast |
| `B19013*_001M` (9 cols) | `median_household_income_moe` | MAPPED — Int64, strict cast |
| `NAME` | — | CORRECTLY EXCLUDED — names live in the dimensions |
| `state` (alone) | — | CORRECTLY EXCLUDED — constant `'13'`, consumed into FIPS/GEOID |

Every gold column traces to bronze (no fabrication). Single era — there is no
rename map to mistype; `require_columns` hard-fails on any missing pinned column.

**Contract prose fidelity** (served `purpose` / `limitations` / descriptions vs
`bronze-data-structure.md`): no contradictions. Verified against gold/bronze: year
range 2020–2024 (5 partitions, `year_gaps: []`); `white` = H / `hispanic` = I
(bronze Era table); jam values 250001 / 2499 preserved (traced below); "NULL
median ... rare for the `all` row (about 1 percent of tracts, never at
county/state grain)" → tract `all` NULL rate 1.07–1.29% per vintage, county /
district / state 0.00% in every vintage; "from about 10 percent of tract rows for
`white` to nearly all for `native_american` and `pacific_islander`" → white
9.4–10.3%, native_american 99.3–99.5%, pacific_islander 100.0%; "~180 standard
districts" → 180; "2020 boundaries" → 2,796 tracts, all resolve in the
2020-vintage tracts dim; MOE `null_meaning` "1,239 rows, all of them jam values" →
1,239 = 1,239 (see 5b); "population_by_race (B03002) IS mutually exclusive and
stays on demographic" → `contracts/census/population_by_race.odcs.yaml` (1.0.0)
still declares `demographic` with an FK to `demographics`.

## Value-Level Spot Checks

All bronze values quoted verbatim from the raw API JSON (strings). Legend: E =
`{table}_001E`, M = `{table}_001M`.

**4a — extreme-row traces (first):**

| # | Row | Bronze (file → NAME) | Bronze E / M | Gold median / MOE | Verdict |
|---|-----|----------------------|--------------|-------------------|---------|
| 1 | Global max median (jam), 2024 tract 13013180105 asian | `acs5_2024_tracts_b1.json` → `'Census Tract 1801.05; Barrow County; Georgia'` | `'250001'` / `'-333333333'` | 250001 / NULL | MATCH (top-code preserved, "not appropriate" margin masked) |
| 2 | Global min median (jam), 2024 tract 13001950302 multiracial | `'Census Tract 9503.02; Appling County; Georgia'` | `'2499'` / `'-333333333'` | 2499 / NULL | MATCH |
| 3 | County-grain jam, 2024 county 13085 black | `acs5_2024_counties_b1.json` → `'Dawson County, Georgia'` | `'250001'` / `'-333333333'` | 250001 / NULL | MATCH |
| 4 | Max non-jam median, 2023 tract 13215010301 black | `'Census Tract 103.01; Muscogee County; Georgia'` | `'249095'` / `'51866'` | 249095 / 51866 | MATCH |
| 5 | Min non-jam median, 2022 tract 13021010500 white | `'Census Tract 105; Bibb County; Georgia'` | `'3000'` / `'2568'` | 3000 / 2568 | MATCH |
| 6 | Global max MOE, 2024 tract 13227050602 multiracial | `'Census Tract 506.02; Pickens County; Georgia'` | `'248333'` / `'245677'` | 248333 / 245677 | MATCH (manifest 2024 `max_val` 245677) |
| 7 | Global min MOE, 2021 tract 13195020501 multiracial | `'Census Tract 205.01, Madison County, Georgia'` | `'41234'` / `'41'` | 41234 / 41 | MATCH (manifest 2021 `min_val` 41) |
| 8 | 2020 max MOE, tract 13089022700 multiracial | `'Census Tract 227, DeKalb County, Georgia'` | `'218167'` / `'216178'` | 218167 / 216178 | MATCH |
| 9 | 2020 min MOE, tract 13021012700 hispanic | `'Census Tract 127, Bibb County, Georgia'` | `'66222'` / `'79'` | 66222 / 79 | MATCH |
| 10 | 2021 max MOE, tract 13067030256 black | `'Census Tract 302.56, Cobb County, Georgia'` | `'247862'` / `'234705'` | 247862 / 234705 | MATCH |
| 11 | 2022 max MOE, tract 13121008909 black | `'Census Tract 89.09; Fulton County; Georgia'` | `'230460'` / `'230357'` | 230460 / 230357 | MATCH |
| 12 | 2022 min MOE, tract 13211010100 multiracial | `'Census Tract 101; Morgan County; Georgia'` | `'46250'` / `'64'` | 46250 / 64 | MATCH |
| 13 | 2023 max MOE, tract 13015960403 multiracial | `'Census Tract 9604.03; Bartow County; Georgia'` | `'245253'` / `'234040'` | 245253 / 234040 | MATCH |
| 14 | 2023 min MOE, tract 13211010100 multiracial | `'Census Tract 101; Morgan County; Georgia'` | `'48750'` / `'61'` | 48750 / 61 | MATCH |
| 15 | 2024 min MOE, tract 13059150600 multiracial | `'Census Tract 1506; Clarke County; Georgia'` | `'28775'` / `'64'` | 28775 / 64 | MATCH |
| 16 | Lowest published county-grain median, 13065 hispanic 2023 / 2024 | `'Clinch County, Georgia'` | `'6369'` / `'434'`; `'6307'` / `'209'` | 6369 / 434; 6307 / 209 | MATCH — extreme-but-real, preserved; 2020–2022 are `'-666666666'` / `'-222222222'` → NULL / NULL, MATCH |

The manifest's per-year `min_val` 2499 / `max_val` 250001 in every vintage are the
jam values: 894 top-coded + 345 bottom-coded = 1,239 gold rows; the Pass A (county)
subset is 13 top + 21 bottom = 34, exactly the counts the bronze doc states.

**4b — ordinary traces (single era; one entity per geography level, all 9
iterations × both metrics):**

- **State 2020** (`acs5_2020_states_b1.json`, NAME `'Georgia'`): bronze
  `B19013 '61224'/'306'`, `B '46964'/'478'`, `C '40577'/'2993'`,
  `D '83654'/'1934'`, `E '42019'/'4747'`, `F '46943'/'1643'`, `G '61785'/'1938'`,
  `H '70784'/'424'`, `I '52784'/'749'` → gold all 61224/306, black 46964/478,
  native_american 40577/2993, asian 83654/1934, pacific_islander 42019/4747,
  other 46943/1643, multiracial 61785/1938, white 70784/424, hispanic
  52784/749. **MATCH** (18/18).
- **County 13121 Fulton, 2024**: bronze `'95292'/'1748'`, B `'62851'/'1924'`,
  C `'57978'/'22245'`, D `'141463'/'6043'`, E `'106184'/'22837'`,
  F `'74764'/'9717'`, G `'85031'/'7129'`, H `'139048'/'2943'`,
  I `'86348'/'5877'` → gold identical on all nine. **MATCH** (18/18).
- **County 13121 Fulton, 2020**: bronze `'72741'/'1239'`, ..., E
  `'-666666666'/'-222222222'`, ..., H `'110783'/'2784'` → gold all 72741/1239,
  pacific_islander NULL/NULL, white 110783/2784 (all nine checked). **MATCH**.
- **District 660 Fulton County, 2024** (dim: `district_census_id '02280'`,
  `district_type 'standard'`; bronze NAME `'Fulton County School District,
  Georgia'`, `school district (unified) '02280'`): bronze `'105945'/'2833'`,
  B `'76197'/'3498'`, C `'36838'/'26568'`, D `'154960'/'3462'`,
  E `'-666666666'/'-222222222'`, F `'77020'/'10587'`, G `'87841'/'11040'`,
  H `'145278'/'5484'`, I `'88004'/'9091'` → gold identical (pacific_islander
  NULL/NULL). **MATCH** — the SDU → `district_code` join lands on the right
  district.
- **Tract 13121011100, 2024** (NAME `'Census Tract 111; Fulton County;
  Georgia'`, `state '13'`, `county '121'`, `tract '011100'`): bronze
  `'78967'/'20628'`, B `'70789'/'20960'`, C/D/E `'-666666666'/'-222222222'`,
  F `'93194'/'20844'`, G `'90677'/'12997'`, H `'111250'/'44593'`,
  I `'82250'/'26019'` → gold identical, three iterations NULL/NULL. **MATCH**.

**4c — sentinel year-attribution (Risk 3)**: **N/A.** `year` comes only from
`FILE_RE`'s `vintage` group; the year literals in `transform.py` (lines 321–340,
368, 441) are description prose and the `source_url`. No year-bearing string is
parsed. Bronze doc: "Filename-to-data year offset: same".

**4d — aggregate feasibility screen (Risk 4; aggregates COME FROM BRONZE, nothing
is derived)**: the median of a union lies within [min, max] of its parts' medians,
so each parent median must fall inside its children's published range.

| Comparison | Groups screened | Violations |
|------------|----------------:|-----------:|
| State median vs [min, max] of county medians, per iteration × year | 45 | 0 |
| State median vs [min, max] of district medians, per iteration × year | 45 | 0 |
| County `all` median vs [min, max] of its published tract `all` medians, per county × year | 795 (159 × 5; every county has tract rows) | 0 |

Example 2024 `all`: state 77,353 within county [28,380, 143,784]; 2024
`pacific_islander`: state 71,551 within county [43,623, 148,699] (8 published
counties). Iteration ordering is stable every year (asian > white > all >
multiracial > hispanic > black at the state row). PASS. No `.mean()` on any
metric anywhere in the transform.

**4e — dedup tie-break (Risk 5)**: **N/A.** Single era; `files_processed` has one
file per (vintage, level); `deduplicate_by_levels` removed 0 rows (gold count equals
the pre-dedup expectation exactly) and `assert_no_natural_key_collisions` precedes
it.

**4f — suppression semantics (one trace per marker type):**

| Marker | Bronze (2024 counties) | Gold | Verdict |
|--------|------------------------|------|---------|
| `-666666666` (median uncomputable) | `'Appling County, Georgia'` `B19013E_001E='-666666666'` | 13001 pacific_islander median NULL | MATCH |
| `-222222222` (no margin for an uncomputable median) | same row, `B19013E_001M='-222222222'` | MOE NULL | MATCH |
| `-333333333` (margin "not appropriate", jam-value median) | `'Dawson County, Georgia'` `B19013B_001E='250001'`, `B19013B_001M='-333333333'` | 13085 black median 250001, MOE NULL | MATCH |

No other negative values exist anywhere in the 20 bronze files (full census in 5b).

## Validation Cross-Read

- **5a** `_validation.json` (2026-09-05T23:34:30Z): **22 pass / 0 fail / 0
  warning**. `contract_parquet_schema` (20 files), `contract_quality_sql` (all 7,
  including `entity_always_has_total_row` and `race_iteration_in_allowed_values`),
  `grain_uniqueness` on `[year, county_fips, district_code, tract_geoid,
  race_iteration]`, `foreign_keys` (district_code → districts 180/180, county_fips →
  counties 159/159, tract_geoid → tracts 2796/2796), `geography_nulling` × 4 levels,
  `null_rate_spikes` — all pass. `demographics` check correctly skipped ("No
  demographic column"). Contract `schema_hash`:
  `1a483ec739a861ad4952a9a0148b04c6e6150de3ddfaec38d156a8c0da600039`.
  Additionally `uv run python scripts/check_contracts.py --all` → "64 fact
  contracts + 5 dimension contracts | lint+type-guard PASS".
- **5b §4b masking audit** — one helper, `_acs.null_sentinels` (threshold
  `<= -222_222_222`), applied per file. Manifest `masked_values`: 30 entries (one
  per file × column with ≥ 1 mask; the 5 states files never mask) — must be summed
  per year. Verified against a full bronze sentinel census, net of sentinels on the
  two dropped SDU rows (which are filtered before masking):

  | Year | Bronze E sentinels (4 files) | on dropped SDUs | Manifest median masks | Bronze M sentinels | on dropped SDUs | Manifest MOE masks |
  |------|----:|---:|------:|----:|---:|------:|
  | 2020 | 16,939 | 5 | **16,934** ✓ | 17,099 | 6 | **17,093** ✓ |
  | 2021 | 16,725 | 4 | **16,721** ✓ | 16,927 | 5 | **16,922** ✓ |
  | 2022 | 16,253 | 5 | **16,248** ✓ | 16,491 | 5 | **16,486** ✓ |
  | 2023 | 15,692 | 3 | **15,689** ✓ | 15,989 | 3 | **15,986** ✓ |
  | 2024 | 15,258 | 5 | **15,253** ✓ | 15,602 | 5 | **15,597** ✓ |

  Totals 80,845 median / 82,084 MOE; the difference 1,239 equals the
  `-333333333` count net of drops and equals the gold rows with a published median
  and NULL MOE — all 1,239 of which are 250001 or 2499. The bronze doc's Pass A
  figures (`-666666666 × 2,632`, `-333333333 × 34`) match the county-file column
  (564+543+525+504+496 = 2,632; 4+11+8+5+6 = 34). Masks are documented in the median
  `description` ("NULL when the source could not compute a median") and the MOE
  `null_meaning`. Range guard: `unit: currency` derives no auto range, so the
  explicit `median_household_income_positive` and
  `median_household_income_moe_non_negative` checks keep the all-negative sentinel
  family enforceable at rest. **PASS.**
- **5c §15b coverage judgment** — the 7 checks cover positivity, non-negative
  MOE, NULL-median ⇒ NULL-MOE, at-most-one-FK, and the per-entity `all` row. Two
  source invariants the served prose relies on are NOT authored: the reverse
  co-null direction (NULL MOE with a published median ⇔ jam-value median) and the
  censoring window. → **Fix 1 (MEDIUM), Fix 2 (LOW).**
- **5d v1 parity**: **N/A — no v1 baseline** (the baseline predates the census
  domain). Script output verbatim:
  ```
  has entry: False
  DIFFERS from v1
    v1:  None
    now: d8342013bec3626267a97d3a8b807bcc22be64eee6bc565134ce8c724eb0052f
  ```

## Cross-Era Consistency

Single era: a pinned API pull, one file per (vintage, level), vintages 2020–2024.
No overlap years, no era boundary.

- **Cross-year NULL sweep (3c, Risk 2)**: no flags — neither metric is ~100% NULL
  in any year (median NULL 54.0–60.0%, MOE 55.3–60.6%, declining monotonically as
  small-group medians become computable).
- **Year-over-year level continuity (3d)**: state `all` 61,224 → 65,030 (×1.062)
  → 71,355 (×1.097) → 74,664 (×1.046) → 77,353 (×1.036); all-row mean across all
  rows ×1.063 / ×1.109 / ×1.061 / ×1.039; MOE mean ×1.092 / ×1.109 / ×1.070 /
  ×1.028. No >10× jump, no 1.5–2× shift-and-revert. Largest state-iteration step:
  `pacific_islander` 2022 → 2023 ×1.257 (53,125 → 66,781) with MOEs of 10,802 /
  8,185 — within sampling noise for a tiny group. County `all` extremes: max ×1.365
  (13093 2022), min ×0.812 (13259 2023) — plausible for overlapping 5-year
  estimates in small counties.
- **NULL pattern is a source fact**: gold tract NULL rate per iteration equals the
  bronze `-666666666` share to three decimals in every vintage (e.g. 2024:
  all .011, black .286, native_american .994, asian .764, pacific_islander 1.000,
  other .839, multiracial .514, white .096, hispanic .565).

## Transform Logic Risks

| Risk | Severity | Details |
|------|----------|---------|
| Silent column drops | PASS | Only `NAME`, `state`, `county`, `tract`, `school district (unified)` leave the frame (via the explicit unpivot `select`) — all classified dimension/not_in_gold/FK-building in the structure doc. |
| Era routing correctness | PASS | Single era; `FILE_RE` raises on any unexpected filename; `LEVEL_TO_DETAIL` guard raises on an unknown level. |
| Filter logic logged + justified | PASS | Only `sdu_to_district_code` drops rows (2/year, logged, `record_filtered`, capped at 5 SDUs); `total_filtered: 0`, `filtered_explicit: 10`. |
| Normalization map completeness | PASS | 9/9 table ids; `require_columns` hard-fails on a missing pinned variable. |
| `strict=False` casts | PASS | None — metric casts are `strict=True` by design (all-numeric source verified); `harmonize_columns` uses polars' default strict cast. The only `strict=False` is a `drop()` in `_acs.sdu_to_district_code`, not a cast. |
| Dedup keys + tie-break | PASS | `DEDUP_KEYS` = geo keys + `race_iteration` per level (all four levels present, so nothing is silently dropped); `assert_no_natural_key_collisions` precedes it; 0 rows removed. |
| Year extraction | PASS | Filename `vintage` group → `pl.lit(vintage, Int32)`; matches the bronze doc's "same" offset. |
| §4b masks (5b) | PASS | Recorded, reconciled to bronze, documented, range-guarded. |
| §15b coverage (5c) | FLAG | Two prose-asserted invariants un-authored — Fixes 1–2. |

## Required Fixes

### Fix 1: Author the co-null invariant the MOE `null_meaning` asserts (NULL MOE iff jam-value median)
- **Severity**: MEDIUM
- **Issue**: The served `null_meaning` on `median_household_income_moe` states that a NULL margin beside a published median happens only when the median is censored at a scale end — "(250001 / 2499) ... 1,239 rows, all of them jam values" — and the bronze doc documents that the Census pairs every jam-value median with a `-333333333` margin. Neither direction is enforced: `moe_null_when_median_null` covers only NULL-median ⇒ NULL-MOE. If a future vintage published any other annotation on a real median's margin, or a real margin on a jam value, the served prose (which grounds Data Talk / MCP `describe_dataset`) would silently become wrong.
- **Evidence**: Gold: `MOE-null-with-median-present rows: 1239, of which jam: 1239`; `jam rows with non-null MOE: 0`; `non-jam median with NULL MOE: 0`. Bronze: `-333333333` count net of the dropped SDU rows = 82,084 − 80,845 = 1,239; e.g. `acs5_2024_counties_b1.json` `'Dawson County, Georgia'` `B19013B_001E='250001'`, `B19013B_001M='-333333333'` → gold 13085 black 250001 / NULL.
- **Location**: `QUALITY_CHECKS` module constant in `src/etl/census/acs/median_household_income/transform.py` (consumed by `write_data_dictionary(quality_checks=...)` in `main()`)
- **Suggested fix**: Append `{"name": "moe_null_iff_jam_value", "description": "A published median has a NULL margin exactly when it is a censored jam value (2499 / 250001), where the Census marks the margin not appropriate (-333333333); every other published median carries a margin.", "dimension": "consistency", "query": "SELECT COUNT(*) FROM {object} WHERE median_household_income IS NOT NULL AND ((median_household_income_moe IS NULL) <> (median_household_income IN (2499, 250001)))", "mustBe": 0}`. Optionally replace the literal "1,239 rows" in `null_meaning` with a non-numeric phrasing now that the invariant is enforced (the count will drift when the 2025 vintage appends). Re-run the transform.

### Fix 2: Tighten the median range check to the source's censoring window
- **Severity**: LOW
- **Issue**: `median_household_income_positive` rejects only `<= 0`. The source bottom-codes every median at 2499 ("$2,499 or less") and top-codes at 250001 ("$250,000 or more"), so a published value in (0, 2499) or above 250001 is impossible and would be the signature of a scale or column-swap error — yet it passes the current check. `unit: currency` cannot express this window; the contract's `jam_values` block already documents both bounds.
- **Evidence**: Gold has 0 non-NULL medians outside [2499, 250001]; non-jam extremes are 3000 (2022 tract 13021010500 white, bronze `'3000'`) and 249095 (2023 tract 13215010301 black, bronze `'249095'`); jam rows are exactly 2499 and 250001.
- **Location**: `QUALITY_CHECKS[0]` (`median_household_income_positive`) in `src/etl/census/acs/median_household_income/transform.py`
- **Suggested fix**: Rename to `median_household_income_within_censoring_window` and change the query to `SELECT COUNT(*) FROM {object} WHERE median_household_income IS NOT NULL AND median_household_income NOT BETWEEN 2499 AND 250001` (update the description to cite the bottom-/top-code). Re-run the transform.

## Notes

- Contract `schema_hash`
  `1a483ec739a861ad4952a9a0148b04c6e6150de3ddfaec38d156a8c0da600039`; version
  2.0.0 (breaking: `demographic` FK → topic-specific `race_iteration`; grain
  changed). Validation 22 pass / 0 fail / 0 warning. Manifest `generated_at`
  2026-09-05T23:34:30Z; transform mtime 21:23Z; `read_loss` absent (zero events).
- `topic-status.yaml`: `approved: false` — no `approved_gold_sha256` baseline
  exists, so drift detection does not apply yet. Not a defect. Current gold hash
  `d8342013bec3626267a97d3a8b807bcc22be64eee6bc565134ce8c724eb0052f`.
- The `race_iteration` pin claim in the `entity_always_has_total_row` description
  is grounded: the registry derives `has_total` / `total_value` for any enum
  categorical (`src/api/registry.py:553-560`), MCP `recommended_query` pins any
  such column (`src/mcp/planning.py:137-139`), and the Explorer types carry
  `has_total` (`web/src/lib/dashboard/types.ts:136`). The sibling `poverty`
  contract (2.0.0) declares the identical `race_iteration` block.
- The nine `race_iteration` keys coincide with canonical `demographic` keys by
  design, but `black` … `multiracial` here are race-ALONE-including-Hispanic
  iterations, unlike `population_by_race`'s not-Hispanic buckets. The column
  description and `limitations` say so explicitly; consumers comparing across the
  two topics must read them.
- `pacific_islander` at tract grain is 100% NULL in all five vintages (13,980
  rows): bronze `B19013E_001E` is `-666666666` for all 2,796 tracts every year.
  The contract's "nearly all" is exact for `native_american` (99.3–99.5%) and an
  understatement for NHPI. Rows are preserved per the known-bad-NULL standard;
  an Explorer/MCP selection of that cell returns only NULLs.
- The manifest records masks per (file, column) — 30 entries with one shared
  reason string — so per-year totals require summing; the states files never mask.
- The literal "1,239 rows" in the MOE `null_meaning` is data-derived prose that
  will be stale after the next vintage append; Fix 1's check makes the count
  unnecessary.

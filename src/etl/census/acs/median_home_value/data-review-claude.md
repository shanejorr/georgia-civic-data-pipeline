# Data Review: median_home_value

**Date**: 2026-09-03
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Value fidelity is clean: every extreme row, every ordinary-entity trace, and every
suppression trace reproduces its bronze cell byte-for-byte, and the SDU→`district_code`
map is confirmed correct by two independent adversarial tests (180/180 name matches, and
679 of 695 single-district county/district median pairs *identical* dollar-for-dollar).
The two findings are both contract-surface, not value-surface: the served `limitations`
prose tells consumers to expect NULL medians in **district**-level rows when gold has
**zero** across all 900 district rows (every district-grain sentinel sat on the two SDUs
that are dropped before export), and the contract's `quality` list never encodes the
topic's one real cross-column invariant — a NULL median must carry a NULL margin (holds
in all 15,680 rows, currently unenforced). v1 parity: **N/A — no v1 baseline entry**
(`docs/rebuild/v1-baseline.yaml` predates the census domain).

## Manifest Verification

### Categorical mappings

| Column | Entries | Bronze values seen | Unmapped | Status |
|--------|---------|--------------------|----------|--------|
| *(none)* | 0 | — | 0 | N/A — `"categorical_mappings": {}` |

`_transform_manifest.json` records `"categorical_mappings": {}`, matching
`bronze-data-structure.md` → "**Categorical Columns**: None (no breakdown axis)". Gold
carries no `demographic` and no categorical column (`['year', 'county_fips',
'district_code', 'tract_geoid', 'median_home_value', 'median_home_value_moe']`), so
Steps 2a–2f have nothing to verify semantically.

- **2a Completeness** — N/A (no documented categorical values to account for).
- **2b Correctness (every map entry)** — N/A. There are zero recode entries; the only
  bronze→gold key translation is the SDU mapping, which is verified exhaustively under
  *Value-Level Spot Checks* below (180/180 SDUs, zero name mismatches).
- **2c Contract cross-check** — N/A: no column in the contract declares an `enum`.
- **2d Unmapped** — `unmapped_count` is absent because no `record_categorical` call
  exists; the manifest's blocking gate is vacuously satisfied. PASS.
- **2e Asian/PI conflation (Risk 1)** — N/A. Snippet output, verbatim:
  ```
  SKIP: no demographic column
  ```
- **2f Demographic mutual exclusivity (Risk 6)** — N/A, no `demographic` column.

### Row-count reconciliation (3a)

Bronze per vintage = 1 state + 159 counties + 182 SDUs + 2,796 tracts = 3,138.

| Year | Bronze | Filtered | Gold (manifest) | Expansion | Gold (parquet: state/county/district/tract) |
|------|--------|----------|-----------------|-----------|---------------------------------------------|
| 2020 | 3,138 | 2 | 3,136 | 0.99936 | 1 / 159 / 180 / 2,796 = 3,136 |
| 2021 | 3,138 | 2 | 3,136 | 0.99936 | 1 / 159 / 180 / 2,796 = 3,136 |
| 2022 | 3,138 | 2 | 3,136 | 0.99936 | 1 / 159 / 180 / 2,796 = 3,136 |
| 2023 | 3,138 | 2 | 3,136 | 0.99936 | 1 / 159 / 180 / 2,796 = 3,136 |
| 2024 | 3,138 | 2 | 3,136 | 0.99936 | 1 / 159 / 180 / 2,796 = 3,136 |
| **Total** | **15,690** | **10** | **15,680** | — | **15,680** |

Assessment: PASS. The expansion factor is identical in every vintage (no unpivot, no
fold — one bronze row is one gold row). All five expected vintages 2020–2024 are present,
matching the structure doc ("20 files spanning vintages 2020–2024"). The only filtered
rows are the 10 recorded under
`"SDU codes with no GCD standard district (documented): ['00003', '99999']"`, 2 per
vintage — read out of bronze they are:

```
--- acs5_2020_districts_b1.json  header=['NAME','B25077_001E','B25077_001M','state','school district (unified)']
    ['Fort Stewart School District, Georgia', '-666666666', '-222222222', '13', '00003']
    ['Remainder of Georgia, Georgia',         '-666666666', '-222222222', '13', '99999']
--- acs5_2024_districts_b1.json  (identical pair)
```

Both carry only annotation sentinels in **every** vintage, so the drop loses zero
published data. 182 − 2 = 180 = exactly the standard districts with a `district_census_id`
in the districts dimension.

- **3b Actual parquet count** — `pl.read_parquet(...).height` = **15,680** = manifest
  `total_gold`. PASS.
- **3c Cross-year column completeness (Risk 2)** — snippet output, verbatim (empty result
  set; the trailing marker line is mine):
  ```
  3c sweep done
  ```
  No column is ~100% NULL in any subset of years, and none is 100% NULL in every year.
  PASS — no era-localized rename signature.

## Column Coverage

From `bronze-data-structure.md` → Gold Schema Classification:

| Bronze column | Gold column | Verdict |
|---------------|-------------|---------|
| (filename vintage `acs5_{vintage}_…`) | `year` (Int32) | MAPPED — `pl.lit(vintage, dtype=pl.Int32)` in `transform_file` |
| `state` + `county` | `county_fips` (Utf8) | MAPPED — `_acs.assemble_geography`, counties level; all 5 chars, e.g. `13`+`001` → `13001` |
| `school district (unified)` | `district_code` (Utf8) | MAPPED — `_acs.sdu_to_district_code` via the districts dim's `district_census_id`, `district_type == 'standard'` |
| `state` + `county` + `tract` | `tract_geoid` (Utf8) | MAPPED — all 11 chars, 2,796 distinct per year |
| `B25077_001E` | `median_home_value` (Int64, `unit: currency`, **key_metric**) | MAPPED |
| `B25077_001M` | `median_home_value_moe` (Int64, `unit: currency`) | MAPPED |
| `NAME` | — | CORRECTLY EXCLUDED — `dimension_attribute`; names live in the districts/counties/tracts dimensions (star-schema rule). `NAME` carries no year and no metric, so nothing is lost. |
| `state` (alone) | — | CORRECTLY EXCLUDED — `not_in_gold`, "constant 13". Verified: the distinct set of `state` values across all 20 bronze files is exactly `{'13'}`. |

No gold column lacks a bronze origin (no fabrication). `_acs.require_columns(df,
['B25077_001E','B25077_001M'], …)` hard-fails if either pinned variable is absent, so the
"silently NULLed missing column" failure mode is blocked at read time. There are no
per-era rename maps to inspect — a single era with one explicit `select`.

### Contract prose fidelity

Audited `purpose` / `limitations` / `null_semantics` and each column `description`
against `bronze-data-structure.md` and against gold itself, for contradictions only:

- Year range / coverage — contract "vintages 2020-2024", `year_range: 2020-2024`,
  `available_years: [2020…2024]`, `year_gaps: []`. Bronze doc agrees. No contradiction.
- Suppression scheme + markers — contract: median "NULL when the source could not compute
  a median"; MOE `null_meaning` "The source published no margin (annotation sentinel)".
  Bronze doc lists −666666666 / −222222222 / −333333333. Consistent.
- Percentage scale — N/A (dollars); bronze doc says "n/a — dollar values". Consistent.
- Demographic convention — N/A, no race/ethnicity axis in B25077.
- `not_in_gold` claims — both hold (verified above).
- **Contradiction found**: the `limitations` sentence "expect this in tract- **and
  district-level** rows … (roughly 3 percent of tract/district medians)". Gold has 0 NULL
  medians in 900 district rows. → **Required Fix 1**.

## Value-Level Spot Checks

Placeholders resolved from the manifest's `files_processed` (file → vintage/level; single
era `acs5` throughout). Sentinel note: bronze district rows carry the raw SDU code, not
`district_code`, so district lookups below filter on the SDU and compare to the mapped
gold row.

### 4a Extreme-row traces (global and per-year extremes of both metrics)

| # | What | Bronze file + row (verbatim) | Expected transform | Gold row | Verdict |
|---|------|------------------------------|--------------------|----------|---------|
| 1 | Global MAX `median_home_value` | `acs5_2024_tracts_b1.json`: `['Census Tract 94.10; Fulton County; Georgia', '1760600', '1488615', '13', '121', '009410']` | GEOID `13`+`121`+`009410`; Int64 cast, no sentinel | `year=2024, tract_geoid=13121009410, median_home_value=1760600, moe=1488615` | MATCH |
| 2 | Global MIN `median_home_value` (jam value) | `acs5_2020_tracts_b1.json`: `['Census Tract 105.04, Chatham County, Georgia', '9999', '-333333333', '13', '051', '010504']` | 9999 PRESERVED (bottom-code); MOE −333333333 ≤ −222,222,222 → NULL + masked | `year=2020, tract_geoid=13051010504, median_home_value=9999, moe=null` | MATCH |
| 3 | Global MAX `median_home_value_moe` | `acs5_2022_tracts_b1.json`: `['Census Tract 94.10; Fulton County; Georgia', '1724100', '1723303', '13', '121', '009410']` | both preserved as published (MOE ≈ estimate is a real, very-thin-market ACS result) | `year=2022, tract_geoid=13121009410, median_home_value=1724100, moe=1723303` | MATCH |
| 4 | Global MIN `median_home_value_moe` | `acs5_2020_states_b1.json`: `['Georgia', '190200', '860', '13']` | state row → all three geography FKs NULL | `year=2020, county_fips=null, district_code=null, tract_geoid=null, median_home_value=190200, moe=860` | MATCH |
| 5 | Per-year MAX 2020 | `acs5_2020_tracts_b1.json`: `['Census Tract 98.02, Fulton County, Georgia', '1276800', '373470', '13', '121', '009802']` | direct | `2020 / 13121009802 / 1276800 / 373470` | MATCH |
| 6 | Per-year MAX 2021 | `acs5_2021_tracts_b1.json`: `['Census Tract 95.01, Fulton County, Georgia', '1261900', '191337', '13', '121', '009501']` | direct | `2021 / 13121009501 / 1261900 / 191337` | MATCH |
| 7 | Per-year MAX 2023 | `acs5_2023_tracts_b1.json`: `['Census Tract 94.10; Fulton County; Georgia', '1651300', '1632621', '13', '121', '009410']` | direct | `2023 / 13121009410 / 1651300 / 1632621` | MATCH |
| 8 | Per-year MIN 2022 | `acs5_2022_tracts_b1.json`: `['Census Tract 406.17; Clayton County; Georgia', '10100', '4341', '13', '063', '040617']` | direct | `2022 / 13063040617 / 10100 / 4341` | MATCH |
| 9 | Per-year MIN 2023 | `acs5_2023_tracts_b1.json`: `['Census Tract 406.17; Clayton County; Georgia', '9999', '-333333333', '13', '063', '040617']` | 9999 preserved; MOE → NULL | `2023 / 13063040617 / 9999 / null` | MATCH |
| 10 | Per-year MIN 2024 | `acs5_2024_tracts_b1.json`: `['Census Tract 406.17; Clayton County; Georgia', '13500', '4476', '13', '063', '040617']` | direct | `2024 / 13063040617 / 13500 / 4476` | MATCH |
| 11 | Per-year MIN 2021 | `acs5_2021_tracts_b1.json`: `['Census Tract 105.04, Chatham County, Georgia', '9999', '-333333333', '13', '051', '010504']` | 9999 preserved; MOE → NULL | `2021 / 13051010504 / 9999 / null` | MATCH |

Every per-year min/max in `metric_stats` is reproduced. No unit, scale, or column-swap
error is possible on these rows: the gold integers are the bronze strings verbatim.

**Top-code check.** The contract documents 2000001 = "$2,000,000 or more". Gold contains
**0** rows at 2000001 and the global max is 1,760,600 — consistent with the bronze doc
("no 2000001 top-codes observed"). The jam value is documented for the scheme, not
claimed as observed. No finding.

**MOE > estimate check.** 0 rows where `median_home_value_moe > median_home_value`
(the 2022 Fulton tract 94.10 pair 1724100 / 1723303 is the closest). No finding.

### 4b Ordinary traces — one entity per level (single era `acs5`; all columns)

| Level / year | Bronze row (verbatim) | Gold row | Verdict |
|--------------|-----------------------|----------|---------|
| county 2024 | `acs5_2024_counties_b1.json`: `['Appling County, Georgia', '76700', '8626', '13', '001']` | `{year:2024, county_fips:'13001', district_code:None, tract_geoid:None, median_home_value:76700, moe:8626}` | MATCH (leading zero preserved: `001` → `13001`) |
| county 2020 | `acs5_2020_counties_b1.json`: `['Fulton County, Georgia', '326700', '6443', '13', '121']` | `{2020, '13121', None, None, 326700, 6443}` | MATCH |
| district 2024 | `acs5_2024_districts_b1.json`: `['Fulton County School District, Georgia', '482400', '7691', '13', '02280']` | `{2024, None, '660', None, 482400, 7691}` — dim: `660 / Fulton County / census_id 02280 / standard` | MATCH |
| district 2022 | `acs5_2022_districts_b1.json`: `['Atlanta City School District, Georgia', '395300', '9296', '13', '00120']` | `{2022, None, '761', None, 395300, 9296}` — dim: `761 / Atlanta Public Schools / census_id 00120 / standard` | MATCH |
| tract 2021 | `acs5_2021_tracts_b1.json`: `['Census Tract 111, Fulton County, Georgia', '198300', '25953', '13', '121', '011100']` | `{2021, None, None, '13121011100', 198300, 25953}` | MATCH |
| state 2023 | `acs5_2023_states_b1.json`: `['Georgia', '272900', '1058', '13']` | `{2023, None, None, None, 272900, 1058}` | MATCH |

**Exhaustive SDU→district_code audit (adversarial).** For `acs5_2024_districts_b1.json`,
every one of the 182 bronze SDUs was resolved against the districts dimension and its
bronze `NAME` compared to `district_name` after stripping the boilerplate tokens
(`county`/`city`/`school district`/`public schools`/`georgia`):

```
UNMAPPED SDU: 00003 Fort Stewart School District, Georgia
UNMAPPED SDU: 99999 Remainder of Georgia, Georgia
mapped SDUs: 180
name mismatches: 0
```

A transposed or shifted SDU map would surface here immediately; it does not.

### 4c Sentinel year-attribution (Risk 3)

`grep -nE '20[0-2][0-9]|FY[0-2][0-9]' transform.py` returns only prose and example
literals — the docstring jam-value note (L17), the `LIMITATIONS` text (L134, L138), the
contract `description`/`example`/column descriptions (L226, 240, 242–243, 271, 285, 292)
and `source_url` (L311). The single year-producing expression is
`pl.lit(vintage, dtype=pl.Int32).alias("year")` with `vintage` captured by
`FILE_RE = ^acs5_(?P<vintage>\d{4})_(?P<level>[a-z]+)_b\d+\.json$` from the filename.
There is no year inside any bronze value (`NAME` is a place name; the structure doc states
"No year column inside the files"), so no string-embedded year can be mis-attributed.
Verdict: **N/A** — no sentinel year to trace.

### 4d Aggregate reconciliation / feasibility screen (Risk 4)

Aggregates COME FROM BRONZE (the Census publishes state, county, SDU and tract medians
independently), and the transform never derives or averages any row — so the feasibility
screen applies, not the sum reconciliation. A median is never summed anywhere in
`transform.py` (no `.mean()`, no `group_by(...).sum()`).

**Screen 1 — containment.** The median of a pooled population lies within the range of
the medians of any partition of it. Tracts partition counties exactly, and counties
partition the state.

```
== state median vs county-median range ==
year state_med cty_min cty_max within
2020   190200    44100   362300  true
2021   206700    48400   385600  true
2022   245900    65300   451100  true
2023   272900    53000   493800  true
2024   303300    65100   550400  true

== state median vs tract-median range ==
year state_med tr_min  tr_max   within
2020   190200    9999  1276800  true
2021   206700    9999  1261900  true
2022   245900   10100  1724100  true
2023   272900    9999  1651300  true
2024   303300   13500  1760600  true

== county median within [min,max] of its tract medians ==
county-years checked: 795  violations: 1
2022  13141  93500  tr_min=87600  tr_max=87600  n_nonnull=1  n_tracts=2
unmatched county-years (no tracts): 0
```

The single flag is **not** a defect: Hancock County (13141) has two tracts in 2022 and one
is suppressed, so the partition is only half-covered and the bound does not apply. Bronze
confirms it directly:

```
county 2022 13141: ['Hancock County, Georgia', '93500', '7192', '13', '141']
tract  2022 13141: ['Census Tract 4803; Hancock County; Georgia', '-666666666', '-222222222', '13', '141', '480300']
tract  2022 13141: ['Census Tract 4804; Hancock County; Georgia', '87600', '31104', '13', '141', '480400']
```

**Screen 2 — county-wide-district identity (the sharper test).** In the 139 Georgia
counties served by a single standard district, the SDU boundary is the county boundary, so
the two published medians should be the same number:

```
paired county-district-years: 695
exact equal:                  679
abs diff > 5% of county:        0
max |pct diff|:               0.037  (Montgomery Co. 2022: county 105300 vs district 101400)
```

679/695 are dollar-identical and the 16 residuals are $100 rounding differences or
small-population estimation noise (Montgomery, Stewart, Webster). This is decisive
positive evidence that district rows are attached to the right districts and carry the
right dollars.

### 4e Dedup tie-break (Risk 5)

**N/A — no overlap years.** `files_processed` lists exactly one file per (vintage, level):
20 files = 5 vintages × 4 levels, no vintage covered twice. `deduplicate_by_levels`
(keys `_acs.GEO_KEYS_BY_DETAIL`, `sort_col="median_home_value"`) is a no-op here, which the
arithmetic proves: 15,690 bronze − 10 SDU drops = 15,680 = gold rows, so dedup removed
zero rows and no tie-break was ever exercised. `assert_no_natural_key_collisions` on
`['year','county_fips','district_code','tract_geoid']` passed at run time and
`grain_uniqueness` passes in `_validation.json`.

### 4f Suppression semantics — one trace per marker type

| Marker | Bronze row (verbatim) | Gold row | Verdict |
|--------|-----------------------|----------|---------|
| `-666666666` on `B25077_001E` ("median cannot be computed") | `acs5_2022_tracts_b1.json`: `['Census Tract 4803; Hancock County; Georgia', '-666666666', '-222222222', '13', '141', '480300']` | `{2022, tract_geoid:'13141480300', median_home_value:None, moe:None}` | MATCH — row preserved, both cells NULL |
| `-222222222` on `B25077_001M` ("no margin for an uncomputable median") | same row as above | MOE `None` | MATCH |
| `-333333333` on `B25077_001M` ("margin not appropriate", estimate still published) | `acs5_2020_tracts_b1.json`: `['Census Tract 105.04, Chatham County, Georgia', '9999', '-333333333', '13', '051', '010504']` | `{2020, '13051010504', median_home_value:9999, moe:None}` | MATCH — estimate preserved, only the margin NULLed |
| control (no marker) | `acs5_2022_tracts_b1.json`: `['Census Tract 4804; Hancock County; Georgia', '87600', '31104', '13', '141', '480400']` | `{2022, '13141480400', 87600, 31104}` | MATCH — neighbouring tract unaffected |

No suppression marker survives into a string column (`no_suppression_markers` passes), and
the counts reconcile exactly (see Validation Cross-Read → §4b masking audit).

## Validation Cross-Read

`_validation.json` (timestamp `2026-08-04T13:34:40.614523+00:00`): **passed: true**,
`{"pass": 22, "fail": 0, "warning": 0}`. Zero warnings — nothing for me to explain or
escalate from the validator side.

- **5a** Required checks all `pass`: `contract_parquet_schema` ("All 20 parquet file(s)
  match the contract"), `contract_quality_sql` ("All 4 contract quality checks pass"),
  `grain_uniqueness` ("One row per grain tuple (['year','county_fips','district_code',
  'tract_geoid'])"), `foreign_keys` ("district_code -> districts: all 180 keys resolve /
  county_fips -> counties: all 159 keys resolve / tract_geoid -> tracts: all 2796 keys
  resolve"). Four `geography_nulling` passes, one per detail level.
  Contract `schema_hash`: `1fbc1229f45859a6a007279b512374aebc9b5b25432bfea407aa983243e75547`.

- **5b §4b masking audit.** The topic's only mask is `_acs.null_sentinels` (the shared
  `_null_*`-equivalent helper) applied to both metric columns.
  - *Recorded on the manifest?* Yes — 10 `masked_values` entries (2 columns × 5 vintages),
    reason "ACS annotation sentinel (suppressed/inapplicable/controlled)".
  - *Counts verified against bronze, not logs.* Bronze sentinel counts per vintage
    (E / M), counted directly out of the JSON:
    ```
    2020 {'tracts': (89, 92), 'districts': (2, 2)}
    2021 {'tracts': (95, 98), 'districts': (2, 2)}
    2022 {'tracts': (88, 88), 'districts': (2, 2)}
    2023 {'tracts': (83, 84), 'districts': (2, 2)}
    2024 {'tracts': (78, 78), 'districts': (2, 2)}
    ```
    Manifest `masked_values` for `median_home_value`: 89 / 95 / 88 / 83 / 78; for
    `median_home_value_moe`: 92 / 98 / 88 / 84 / 78. Exact match to the *tract* column,
    which is correct: the SDU drop runs before `null_sentinels`, so the 2 district-grain
    sentinel rows per vintage never reach the mask. Gold NULL counts equal the mask counts
    row-for-row (433 median, 440 MOE). PASS.
  - *Documented in the column `description`?* Yes — `median_home_value`: "NULL when the
    source could not compute a median"; `median_home_value_moe` `null_meaning`: "The
    source published no margin (annotation sentinel)…". PASS.
  - *Range guard keeping the mask enforceable?* Yes — `unit: currency` derives no auto
    range, so the transform authors `median_home_value_positive` (`> 0`) and
    `median_home_value_moe_non_negative` (`>= 0`), which re-catch the entire all-negative
    sentinel family at rest. PASS.

- **5c §15b coverage judgment.** The `quality` list holds `non_empty`,
  `median_home_value_positive`, `median_home_value_moe_non_negative`, and
  `at_most_one_geography_fk_per_row` — the sign guards and the geography structural fact
  are well chosen. The one real cross-column invariant that is **missing** is the co-null
  rule: a NULL median must carry a NULL margin. It holds in all 15,680 rows today
  (0 rows with `median_home_value IS NULL AND median_home_value_moe IS NOT NULL`) and is
  semantically necessary, but nothing enforces it. → **Required Fix 2**.

- **5d v1 parity.** Executed output, verbatim:
  ```
  N/A — no v1 baseline entry for census/acs/median_home_value
  current gold sha256: d5588b332414d9f274b369f48ae92cfbb34769b814d6538824025fa0a3015770
  ```
  `docs/rebuild/v1-baseline.yaml` predates every non-education domain, so **N/A — no v1
  baseline** as the skill directs.

## Cross-Era Consistency

**Single era.** `bronze-data-structure.md` declares "Era 1: vintages 2020–2024 (single era
— pinned API pull, no drift)", and the manifest tags all 20 files `"era": "acs5"` with the
identical column set per level. There are therefore no era boundaries, no overlap years,
and no dedup winner to adjudicate. Column drift is blocked outright by
`_acs.require_columns`.

**3d Year-over-year level continuity** (all adjacent pairs, per detail level):

| Level | 2020 | 2021 | 2022 | 2023 | 2024 | YoY ratios | Max ratio |
|-------|------|------|------|------|------|-----------|-----------|
| state (the row itself) | 190,200 | 206,700 | 245,900 | 272,900 | 303,300 | 1.087 / 1.190 / 1.110 / 1.111 | 1.19 |
| county (mean) | 133,901 | 141,504 | 165,626 | 180,827 | 197,933 | 1.057 / 1.170 / 1.092 / 1.095 | 1.17 |
| district (mean) | 140,635 | 149,049 | 174,586 | 190,517 | 208,450 | 1.060 / 1.171 / 1.091 / 1.094 | 1.171 |
| tract (mean) | 205,575 | 218,953 | 258,106 | 283,947 | 310,398 | 1.065 / 1.179 / 1.100 / 1.093 | 1.179 |

No >10x jump anywhere (max 1.19x). No sustained ~1.5–2x single-year shift that reverts the
next year — the cumulative-publication signature is absent; the series is a smooth
monotone rise, and the largest step (2021→2022, ~+17–19% at every level simultaneously) is
the expected pooled-window effect as the 2020–2022 price run-up enters all four vintaged
levels at once. MOE means rise in lock-step (state 860→1,171; tract 35,696→50,661),
consistent with dollar-scaled margins on a rising dollar metric — no scale break.

**Cross-year NULL sweep (3c)**: no flags (see Manifest Verification). NULL rate falls
smoothly 3.18% → 3.40% → 3.15% → 2.97% → 2.79% at tract grain across 2020–2024; the
validator's `null_rate_spikes` check passes.

## Transform Logic Risks

| Risk | Severity | Details |
|------|----------|---------|
| Risk 1 — Asian/PI conflation | N/A | No `demographic` column (B25077 has no race iteration). Snippet printed `SKIP: no demographic column`. |
| Risk 2 — column-rename typo | PASS | 3c sweep produced zero FLAG/INVESTIGATE lines; single era, single explicit `select`, no rename maps. |
| Risk 3 — sentinel year-attribution | N/A | `year` comes only from the filename via `FILE_RE`; no year appears in any bronze value. |
| Risk 4 — derived-row aggregation error | PASS | Nothing is derived — state/county/district/tract rows are all published by the Census. Feasibility screen: 795/795 county-tract containment (1 flag fully explained by a suppressed tract), 679/695 county-vs-county-wide-district medians dollar-identical. |
| Risk 5 — dedup tie-break inversion | N/A | No vintage covered by two files; dedup removed 0 rows (15,690 − 10 = 15,680). |
| Risk 6 — demographic mutual exclusivity | N/A | No `demographic` column. |
| Risk 7 — semantically wrong mapping | PASS | Zero categorical recodes. The one key translation (SDU → `district_code`) is verified 180/180 with zero name mismatches and is corroborated by the county-wide-district identity test. |
| Step 7 — silent column drops | PASS | `_acs.require_columns(['B25077_001E','B25077_001M'])` hard-fails on absence; `NAME`/`state` dropped deliberately and documented as `dimension_attribute` / `not_in_gold`. |
| Step 7 — era routing correctness | PASS | `FILE_RE` raises `ValueError` on any unexpected filename; unknown level raises. All 20 files routed, all recorded in `files_processed`. |
| Step 7 — filter logic logged + justified | PASS | Sole filter is the SDU drop: logged, `manifest.record_filtered` with the reason string and the two codes, capped by `MAX_DROPPED_SDUS = 5`. Both dropped rows are sentinel-only in every vintage. |
| Step 7 — normalization map completeness | N/A | No categorical normalization in this topic. |
| Step 7 — `strict=False` casts | PASS | Both casts are `strict=True` **deliberately** (docstring: "verified all-numeric source; a non-numeric cell is schema drift, not suppression"). A stray marker string would raise, not silently NULL. |
| Step 7 — dedup keys + tie-break | PASS (moot) | `_acs.GEO_KEYS_BY_DETAIL` keys each level on `year` + its own FK; `sort_col` documented as moot. Zero rows removed. |
| Step 7 — year extraction | PASS | Filename vintage only; matches the structure doc's "filename vintage = gold `year`", offset "same". |
| Step 5b — §4b masking | PASS | Recorded, counted-against-bronze, documented, and range-guarded (see Validation Cross-Read). |

## Required Fixes

### Fix 1: `limitations` promises NULL district medians that gold does not contain
- **Severity**: MEDIUM
- **Issue**: The served contract prose tells consumers to expect uncomputable (NULL)
  medians in **district**-level rows and quantifies it over a "tract/district"
  denominator. In gold, all 900 district rows across 2020–2024 have a published median —
  the NULLs are exclusively tract-grain. The claim is inaccurate about the served data and
  is grounding context for the REST schema endpoint, MCP `describe_dataset`/`get_contract`,
  and Data Talk, so it can produce a grounded-but-wrong answer ("some districts have no
  value") with a citation attached.
- **Evidence**: Contract `description.limitations`: *"A NULL median means the source could
  not compute one - expect this in tract- and district-level rows with thin owner-occupied
  markets (roughly 3 percent of tract/district medians across 2020-2024), while county and
  state medians publish everywhere."* Measured on gold:
  ```
  tract rows 13980  null med 433  pct 3.097
  district rows 900 null med 0
  combined pct 2.91
  ```
  and by level-year, `null_med` is 0 for all five district years, all five county years,
  and all five state years; 89 / 95 / 88 / 83 / 78 at tract grain. The reason is structural
  and permanent, not incidental: the only district-grain sentinels in bronze are the 10
  rows on SDU `00003` (Fort Stewart) and `99999` (Remainder of Georgia) —
  `('E','districts','-666666666') 10` — and `sdu_to_district_code` drops both **before**
  `null_sentinels` runs, so no sentinel can ever reach a served district row.
- **Location**: `LIMITATIONS = _acs.compose_limitations(...)`, the topic-specific string in
  `src/etl/census/acs/median_home_value/transform.py` (the "A NULL median means…" sentence,
  around L136–140).
- **Suggested fix**: Reword to match the data — e.g. "A NULL median means the source could
  not compute one; this happens only at census-tract grain (about 3 percent of tract
  medians across 2020-2024, concentrated in tracts with very few owner-occupied units).
  State, county, and school-district medians publish everywhere." Re-run the transform to
  re-emit the contract.

### Fix 2: no quality check enforces the co-null invariant (NULL median ⇒ NULL margin)
- **Severity**: MEDIUM
- **Issue**: The topic's one genuine cross-column invariant — a margin of error cannot
  exist for a median the source could not compute — is documented in the column
  descriptions but authored into no `quality` check, so it is unenforced forever. Its
  absence is exactly what would let a future asymmetry in sentinel masking (e.g.
  `null_sentinels` invoked on `METRIC_COLUMNS` minus one column, or a new topic-local mask
  applied to only the estimate) ship a row with a NULL median carrying a live dollar
  margin, which no other check would catch: `median_home_value_moe_non_negative` only
  inspects non-NULL margins, and the schema/grain/FK checks are blind to it.
- **Evidence**: The invariant holds today in all 15,680 rows, so the check would be green
  on adoption:
  ```
  co-null: median NULL & moe NOT NULL -> 0
  median NULL total                   -> 433
  moe NULL & median NOT NULL          -> 7
  ```
  (The 7 asymmetric rows are the legitimate direction — the `-333333333` "margin not
  appropriate" cells beside a preserved 9999 bottom-code, e.g.
  `acs5_2020_tracts_b1.json` `['Census Tract 105.04, Chatham County, Georgia', '9999',
  '-333333333', '13', '051', '010504']` — so the check must be one-directional.) The
  contract's current `quality` list contains only `non_empty`,
  `median_home_value_positive`, `median_home_value_moe_non_negative`, and
  `at_most_one_geography_fk_per_row`.
- **Location**: `QUALITY_CHECKS` in `src/etl/census/acs/median_home_value/transform.py`.
- **Suggested fix**: Add a fourth authored check:
  ```python
  {
      "name": "moe_null_when_median_null",
      "description": (
          "A margin of error cannot exist for a median the source could not "
          "compute: median NULL implies MOE NULL. The converse is legitimate "
          "(annotation -333333333, 'margin not appropriate', beside a "
          "published bottom-coded 9999)."
      ),
      "dimension": "consistency",
      "query": (
          "SELECT COUNT(*) FROM {object} "
          "WHERE median_home_value IS NULL "
          "AND median_home_value_moe IS NOT NULL"
      ),
      "mustBe": 0,
  }
  ```
  Re-run the transform to re-emit the contract and re-validate.

## NEEDS_JUDGMENT

### Judgment Call 1: `bronze-data-structure.md` overstates the 9999 jam-value count (8 vs 7)
- **Severity if confirmed**: LOW
- **Suspicion**: The structure doc's suppression table claims `B25077_001E` jam values
  "9999 × 8 … all at tract grain". Bronze actually holds 7. Gold matches bronze (7), so no
  data is wrong — but the persistent bronze doc, which every future reviewer and the
  freshness gate read as ground truth, is off by one.
- **Evidence available**: Counting `B25077_001E == '9999'` across all 20 bronze JSON files:
  ```
  acs5_2020_tracts_b1.json: 9999 count = 3
  acs5_2021_tracts_b1.json: 9999 count = 3
  acs5_2023_tracts_b1.json: 9999 count = 1
  TOTAL 9999 in bronze: 7
  ```
  Gold agrees exactly — 7 rows at 9999 (2020: 13051010504, 13063040617, 13095000101;
  2021: 13051010504, 13063040617, 13121007603; 2023: 13063040617), each with a NULL margin.
- **Why uncertain**: This is a documentation defect in an input artifact, not a gold-data
  defect, and correcting it touches `bronze-data-structure.md` rather than `transform.py` —
  outside the normal fix-from-reviews surface, and it would not change a single byte of
  gold. Flagging rather than fixing so the choice is deliberate.
- **Location**: `data/bronze/census/acs/median_home_value/bronze-data-structure.md`,
  "Suppression Markers" table, `B25077_001E jam values` row.
- **If confirmed, suggested fix**: Change "9999 × 8" to "9999 × 7" (the checksum table and
  every other count in the doc reconcile exactly — 443 E sentinels and 450 M sentinels both
  verified — so only this cell is wrong).

### Judgment Call 2: no ceiling check anchors the documented $2,000,001 top-code
- **Severity if confirmed**: LOW
- **Suspicion**: `unit: currency` derives no auto range check, and the authored checks
  only guard the low side (`> 0`, `>= 0`). The Census top-codes B25077 at 2000001, so no
  published value can legitimately exceed it; a scale error (cents, a stray ×10, a mis-cast
  from a future era) would sail through today.
- **Evidence available**: Gold max is 1,760,600 (2024 tract 13121009410) and
  `df.filter(median_home_value == 2000001).height == 0` — the ceiling holds with room to
  spare and would be green on adoption. The contract already declares the ceiling
  semantically, in `jam_values`: `{value: 2000001, meaning: "$2,000,000 or more
  (top-coded)"}`.
- **Why uncertain**: I could not confirm from an artifact in this repo that 2000001 is the
  top code for *every* vintage and every geography level of B25077 (the bronze doc records
  "no 2000001 top-codes observed", which is an observation, not the published ceiling), and
  the same reasoning would apply to the whole census/acs median family (`median_household_income`
  uses 250001) — so this is a family-level convention decision, not a one-topic edit.
- **Location**: `QUALITY_CHECKS` in `src/etl/census/acs/median_home_value/transform.py`
  (or, if adopted family-wide, a shared helper in `src/etl/census/acs/_acs.py`).
- **If confirmed, suggested fix**: Add
  `SELECT COUNT(*) FROM {object} WHERE median_home_value > 2000001` `mustBe: 0` (and the
  analogous ceiling on `median_home_value_moe` if the family adopts the convention).

### Judgment Call 3: the SDU limitations prose names only one of the two dropped SDUs
- **Severity if confirmed**: LOW
- **Suspicion**: `src/etl/census/CLAUDE.md` instructs "Document the dropped SDUs in the
  topic's `limitations`." The served text names only Fort Stewart: "*its few Census-only
  districts (e.g. the Fort Stewart military district) have no GCD district code and are
  dropped*". Two SDUs are dropped every vintage, and the second — `99999` "Remainder of
  Georgia" — is a residual pseudo-geography rather than a district, which a consumer
  reconciling 182 published SDUs against 180 served districts would want named.
- **Evidence available**: Manifest `filtered_explicit_by_reason`:
  `"SDU codes with no GCD standard district (documented): ['00003', '99999']": 10`. Bronze
  rows, both sentinel-only in every vintage:
  `['Fort Stewart School District, Georgia', '-666666666', '-222222222', '13', '00003']`
  and `['Remainder of Georgia, Georgia', '-666666666', '-222222222', '13', '99999']`.
- **Why uncertain**: The prose says "e.g.", so it is not strictly a false statement, and
  nothing is lost analytically (both rows carry only sentinels — zero published data is
  dropped). The text lives in the shared `_acs.SDU_LIMITATIONS` constant, so editing it
  changes the contract of all eight census/acs topics at once and re-emits eight contracts;
  that is a domain-level call, not this topic's.
- **Location**: `SDU_LIMITATIONS` in `src/etl/census/acs/_acs.py` (composed into this
  topic's `limitations` via `_acs.compose_limitations`).
- **If confirmed, suggested fix**: Extend the shared sentence to name both classes — "…its
  few Census-only entries (the Fort Stewart military district and the 'Remainder of
  Georgia' residual) have no GCD district code and are dropped; both publish only
  annotation sentinels" — then re-run all census transforms to re-emit their contracts.

## Notes

**Freshness — mtime staleness is a checkout artifact (and did not even trigger here).**
The Precondition-2 script printed `FRESH` on its own:

```
transform mtime : 2026-08-04T13:32:30.022146+00:00
manifest gen    : 2026-08-04T13:34:40.559092+00:00
validation ts   : 2026-08-04T13:34:40.614523+00:00
validation pass : True
FRESH
read_loss events: 0 (0 unacknowledged)
```

Content-based corroboration, as instructed:

```
$ git status --porcelain -- src/etl/census/acs/median_home_value/
?? src/etl/census/acs/median_home_value/data-review-kimi.md

$ git log -1 --format='%cI %h %s' -- src/etl/census/acs/median_home_value/transform.py
2026-08-04T09:37:15-04:00 3d53ae5c feat(census): surface judgment-call caveats across all consumers (user feedback)
```

No tracked file in the topic directory is modified (the single `??` entry is an untracked
review artifact from another reviewer, not a transform edit). The last `transform.py`
commit is `2026-08-04T13:37:15Z`, i.e. **2 minutes 35 seconds after** the manifest's
`generated_at` — the documented run-then-commit ordering, well inside the ~90-minute
window. Artifacts are FRESH; the full review was performed.

**Approval / drift.** This topic is `approved: false` in `topic-status.yaml`
(`census/acs/median_home_value`), so it is not among the 56 approved topics the
orchestrator's `scripts/check_approved_topics.py` run covered on 2026-09-03 and there is
no `approved_gold_sha256` baseline to cite. The freshness evidence above is what
establishes that the gold on disk is the gold this transform produced. The four dimension
baselines that run reported as matching do back the FK results quoted here (districts,
counties, tracts).

**Read loss.** `_transform_manifest.json` has no `read_loss` section — zero events, zero
unacknowledged. Consistent with `_acs.read_acs_bronze`, which keeps only rows whose width
equals the header's: all 15,690 bronze rows parsed.

**Validation summary.** 22 pass / 0 fail / 0 warning; `passed: true`; timestamp
`2026-08-04T13:34:40.614523+00:00`.
Contract `schema_hash`: `1fbc1229f45859a6a007279b512374aebc9b5b25432bfea407aa983243e75547`.
Contract `version: 1.0.0`, `status: active`, `year_range: 2020-2024`, `year_gaps: []`,
`default_detail: counties` (per the census convention — tract defaults would hand
consumers ~2,800 rows/year).

**Current gold sha256** (recorded for reference, not compared to any baseline):
`d5588b332414d9f274b369f48ae92cfbb34769b814d6538824025fa0a3015770`.

**Caveats.**
- The county-vs-tract containment screen (4d) is a weak bound by construction: it can only
  detect a gross mis-attachment, and it is inapplicable wherever tracts are suppressed
  (795 county-years screened, 1 inapplicable). The county-vs-county-wide-district identity
  test is the stronger evidence and is what I lean on for the SDU mapping.
- The 9999 bottom-code is preserved as a real integer by design (documented in
  `jam_values` and in `limitations`), so any consumer that averages `median_home_value`
  across tracts pulls those 7 rows in at face value. That is the documented convention, not
  a defect; the "medians never sum or average across geographies" caveat leads the served
  `limitations` string.
- Per-column ranges, types, grain uniqueness, FK integrity, geography nulling, ID
  formatting and the contract quality SQL were read from `_validation.json` rather than
  re-implemented, per the skill.

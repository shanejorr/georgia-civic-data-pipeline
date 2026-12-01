# Data Review: population_by_race

**Date**: 2026-09-03
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Value fidelity is **exact**: a full cell-level reconciliation rebuilt all 141,120 expected
gold rows from the 20 bronze JSON files (applying the documented SDU drop and the sentinel
rule) and joined them to gold — **0 `population_count` mismatches, 0 `population_count_moe`
mismatches, 0 gold rows without a bronze cell, 0 bronze cells without a gold row**. All nine
categorical map entries were verified against the authoritative Census variable labels
(`api.census.gov/data/2024/acs/acs5/groups/B03002.json`), and the B03002 pin is provably
non-overlapping and exhaustive: the eight non-total cells sum exactly to the total in
**15,680 of 15,680** geography-year groups. Risk 1 (Asian/PI conflation) is definitively
ruled out — `B03002_006 = "Asian alone"` and `B03002_007 = "Native Hawaiian and Other
Pacific Islander alone"` are pulled and mapped separately. v1 parity: **N/A — no v1
baseline** (the baseline is education-only; `census/acs/population_by_race` has no entry).
The two Required Fixes are forward-looking hardening, not present inaccuracies: the only
substantive quality check silently disables itself on a NULL, and the §4b mask on
`population_count` has no served `null_meaning`. The load-bearing judgment call is the
race-coding discontinuity across the 2020→2024 vintages (state `native_american` −43.0%,
`multiracial` +66.3%), which the contract's `limitations` do not caveat while explicitly
permitting comparison of non-overlapping vintages.

## Manifest Verification

### Categorical map coverage

| Column | Entries | Bronze values seen | Unmapped | Contract enum match | Status |
|--------|---------|--------------------|----------|---------------------|--------|
| `demographic` | 9 | 9 (all documented values) | 0 | 9/9 identical | PASS |

**2a Completeness** — `bronze-data-structure.md` §Era 1 documents exactly nine estimate
cells (`B03002_001/003/004/005/006/007/008/009/012`); `bronze_values_seen` lists all nine.
No documented value went unencountered. `manifest.files_processed` has 20 entries and every
one lists all 18 `B03002_*E/M` columns, so no era/level was skipped. **PASS.**

**2b Correctness — every map entry, verified semantically.** Authoritative labels fetched
live from `https://api.census.gov/data/2024/acs/acs5/groups/B03002.json`:

| Bronze variable | Census label (authoritative) | Gold value | Correct? |
|-----------------|------------------------------|------------|----------|
| `B03002_001` | `Estimate!!Total:` | `all` | YES — the table total; the topic's `total_value` |
| `B03002_003` | `Estimate!!Total:!!Not Hispanic or Latino:!!White alone` | `white` | YES |
| `B03002_004` | `Estimate!!Total:!!Not Hispanic or Latino:!!Black or African American alone` | `black` | YES |
| `B03002_005` | `Estimate!!Total:!!Not Hispanic or Latino:!!American Indian and Alaska Native alone` | `native_american` | YES — canonical key for AIAN |
| `B03002_006` | `Estimate!!Total:!!Not Hispanic or Latino:!!Asian alone` | `asian` | YES — "Asian **alone**", NOT the combined Asian/PI bucket |
| `B03002_007` | `Estimate!!Total:!!Not Hispanic or Latino:!!Native Hawaiian and Other Pacific Islander alone` | `pacific_islander` | YES |
| `B03002_008` | `Estimate!!Total:!!Not Hispanic or Latino:!!Some other race alone` | `other` | YES — `limitations` states "'other' = some other race alone" |
| `B03002_009` | `Estimate!!Total:!!Not Hispanic or Latino:!!Two or more races:` | `multiracial` | YES — `limitations` states "'multiracial' = two or more races" |
| `B03002_012` | `Estimate!!Total:!!Hispanic or Latino:` | `hispanic` | YES — Hispanic of any race, as the contract description says |

**Pin correctness (what was deliberately NOT pulled).** The label hierarchy shows
`B03002_002` (`Not Hispanic or Latino:` subtotal), `B03002_010`/`_011` (sub-splits of
`_009`), and `B03002_013`–`_021` (Hispanic-by-race sub-splits of `_012`) are all *parents or
children* of pulled cells. Pulling any of them would double-count. The nine pinned cells are
exactly the leaf set that partitions `_001`: `003+004+005+006+007+008+009 = _002`, and
`_002 + _012 = _001`. **PASS.**

**2c Contract cross-check** — `gold_values_produced` =
`['all','asian','black','hispanic','multiracial','native_american','other','pacific_islander','white']`;
contract `demographic.enum` = the identical nine values in the same sorted order. **PASS.**

**2d Unmapped** — `unmapped_count: 0`, `unmapped_values: []`. **PASS.**

**2e Asian / Pacific Islander conflation (Risk 1)** — executed output:

```
Race buckets present: ['asian', 'black', 'hispanic', 'multiracial', 'native_american', 'other', 'pacific_islander', 'white']
SPLIT: separate pacific_islander bucket -> bare Asian is Asian-only;
math test not applicable (a ratio of 1.0 here just means the buckets
are exhaustive, e.g. via a race_unknown bucket).
```

`PASS — split convention`, and independently confirmed by the authoritative label
`B03002_006E = "...Asian alone"` vs `B03002_007E = "...Native Hawaiian and Other Pacific
Islander alone"`. NHPI *is* labelled in bronze
(`bronze-data-structure.md`: "B03002_007E/M | Not Hispanic, Native Hawaiian/Other Pacific
Islander alone → `pacific_islander`"), so the structural test also clears. Georgia 2024
state values are `asian = 491,422` (4.49% of 10,940,407) and `pacific_islander = 5,904`
(0.05%) — the correct order of magnitude for two separate buckets, not one conflated one.

**2f Demographic mutual exclusivity (Risk 6)** — `PASS — single convention`. The enum
contains `asian` and `pacific_islander` and does **not** contain `asian_pacific_islander`
(`DEMOGRAPHIC_CATEGORIES` has both conventions available; only the split one is published).
Positive proof of exclusivity: the eight non-`all` categories sum **exactly** to `all` in
15,680 of 15,680 geography-year groups (0 violations) — no category can be overlapping.

### Row-count reconciliation

| Year | Bronze rows | Filtered (explicit) | Expected gold | Actual gold | Expansion | Status |
|------|-------------|---------------------|---------------|-------------|-----------|--------|
| 2020 | 3,138 | 2 | (3,138−2)×9 = 28,224 | 28,224 | 8.9943 | OK |
| 2021 | 3,138 | 2 | 28,224 | 28,224 | 8.9943 | OK |
| 2022 | 3,138 | 2 | 28,224 | 28,224 | 8.9943 | OK |
| 2023 | 3,138 | 2 | 28,224 | 28,224 | 8.9943 | OK |
| 2024 | 3,138 | 2 | 28,224 | 28,224 | 8.9943 | OK |
| **Total** | **15,690** | **10** | **141,120** | **141,120** | — | **OK** |

Bronze per vintage = 1 state + 159 counties + 182 SDUs + 2,796 tracts = 3,138, matching the
structure doc's Era 1 table exactly. The expansion factor is 8.9943 rather than 9.0 precisely
because the two documented SDU drops occur *before* the unpivot. Per-level gold rows
(3a/3b): county 1,431 = 159×9, district 1,620 = 180×9, state 9 = 1×9, tract 25,164 = 2,796×9;
sum 28,224 per year. **3b actual parquet count 141,120 = manifest `total_gold` 141,120 —
MATCH.** All five expected vintages (2020–2024, decision D9) present; `year_gaps: []`.

## Column Coverage

| Bronze column | Gold column | Verdict |
|---------------|-------------|---------|
| (filename vintage `acs5_YYYY_…`) | `year` | MAPPED — Int32, from `FILE_RE` |
| `state` + `county` | `county_fips` | MAPPED — 5-digit concat, county rows only |
| `school district (unified)` | `district_code` | MAPPED — via `sdu_to_district_code()`, district rows only |
| `state` + `county` + `tract` | `tract_geoid` | MAPPED — 11-digit concat, tract rows only |
| `B03002_00XE` (variable id) | `demographic` | MAPPED — pinned 9-entry map |
| `B03002_00XE` (value) | `population_count` | MAPPED — Int64, `unit: count`, `key_metric` |
| `B03002_00XM` (value) | `population_count_moe` | MAPPED — Int64, `unit: count`, never key metric |
| `NAME` | — | CORRECTLY EXCLUDED — display names live in the counties/districts/tracts dims; the transform's `select` never references it (confirmed: no `NAME` in any gold column, and the 3,091 year-like tokens inside `NAME` strings therefore cannot influence year attribution) |
| `state` (alone) | — | CORRECTLY EXCLUDED — constant `"13"`, absorbed into `county_fips`/`tract_geoid` |
| `county` / `tract` (alone) | — | CORRECTLY EXCLUDED — components of the assembled GEOIDs |
| `detail_level` (in-pipeline only) | — | CORRECTLY EXCLUDED — dropped at `export_to_parquet`; confirmed absent from gold schema |

No fabricated columns: gold schema is exactly
`year, county_fips, district_code, tract_geoid, demographic, population_count,
population_count_moe`, all traceable to bronze. Rename maps: there are none (one era, pinned
variables, hard-failed by `_acs.require_columns(df, expected, path.name)` if any of the 18
`B03002_*` columns is absent) — the classic unmatched-column silent-NULL bug is structurally
prevented.

**Contract prose fidelity** (contradictions only — audited against `bronze-data-structure.md`):

- Year range/coverage: contract `year_range: 2020-2024`, `available_years [2020..2024]`,
  `year_gaps: []` — bronze doc "20 files spanning vintages 2020–2024". **Agrees.**
- Suppression scheme + markers: contract `null_meaning` = "annotation -555555555 in the
  source"; bronze doc "only `-555555555` (controlled estimate) observed, only on
  `B03002_001M` / `B03002_012M`". Independently re-scanned all 20 bronze files: the *only*
  value ≤ −222,222,222 anywhere is `-555555555` (2,691 cells), all in `B03002_001M`/`_012M`.
  **Agrees.**
- Percentage scale: n/a in both. **Agrees.**
- Demographic convention: contract "Mutually exclusive B03002 mapping … Categories sum
  exactly to 'all'"; bronze doc "the eight non-total cells partition the total **exactly**".
  **Agrees.**
- `not_in_gold` claims (`NAME`, `state` alone): both hold — verified above. **Agrees.**
- District universe: contract "the ~180 standard districts"; actual = exactly 180 distinct
  `district_code` values, all `district_type == 'standard'`, and all 180 standard districts
  in the dimension are present (0 missing). **Agrees.**

No contradiction found. One *omission* (not a contradiction) is routed to Judgment Call 2.

## Value-Level Spot Checks

### Full cell-level reconciliation (strongest evidence)

Rebuilt the expected gold frame directly from the 20 bronze JSON files — geography assembled
per `_acs.assemble_geography` semantics, SDU→`district_code` resolved from
`data/gold/education/_dimensions/districts.parquet` restricted to `district_type ==
'standard'`, values `≤ −222,222,222` set to NULL — then null-safe-joined to gold on the
5-column natural key. Executed output:

```
expected rows from bronze: 141120 | gold rows: 141120
duplicate keys in expected: 0 | in gold: 0
joined rows: 141120
population_count mismatches: 0
population_count_moe mismatches: 0
gold rows with no bronze counterpart: 0
bronze cells with no gold row: 0
```

All 282,240 metric cells match bronze exactly. Every trace below is therefore confirmatory
detail rather than a sample, but is reported as the skill requires.

### 4a Extreme-row traces

**Global max `population_count` = 10,940,407** — gold `(2024, NULL, NULL, NULL, all)`
`population_count=10940407, population_count_moe=NULL`.
Bronze `acs5_2024_states_b1.json`, row 1: `"NAME":"Georgia", "B03002_001E":"10940407",
"B03002_001M":"-555555555"`. Expected: estimate passes through; MOE ≤ −222,222,222 → NULL.
**MATCH.**

**Global max `population_count_moe` = 9,182** — gold `(2024, state, multiracial)`
`population_count=428936, moe=9182`. Bronze same row: `"B03002_009E":"428936",
"B03002_009M":"9182"`. **MATCH.** (This also proves the E/M pairing is not off by one cell:
the largest MOE in the whole table belongs to the fastest-moving category, not to the total.)

**Global min `population_count` = 0** (42,571 rows) — traced tract `13073030304`, 2024:
gold `pacific_islander = 0, moe = 23` and `other = 0, moe = 23`. Bronze
`acs5_2024_tracts_b1.json`, `"NAME":"Census Tract 303.04; Columbia County; Georgia",
"B03002_007E":"0","B03002_007M":"23","B03002_008E":"0","B03002_008M":"23"`. Real zeros with
published sampling error, preserved (contract `null_semantics.zero_is_real: true`).
**MATCH.**

**Global min `population_count_moe` = 1** — e.g. gold `(2022, county 13265, asian)`
`population_count=1, moe=1`; `(2022, district 731, asian)` `1 / 1`. Both are legitimate ACS
small-cell values, not sentinels. **MATCH.**

**Max tract row** — gold `(2024, tract 13073030304, all) = 13,456 / 1,219`; bronze
`"B03002_001E":"13456","B03002_001M":"1219"`. **MATCH.** All nine cells of this tract
verified (white 8,860/1,107; black 1,980/400; native_american 8/14; asian 595/269;
pacific_islander 0/23; other 0/23; multiracial 757/339; hispanic 1,256/489) — all MATCH.

**Max district row** — gold `(2024, district_code 667, all) = 964,548 / 454`. `667` maps to
`district_census_id = 02550` in the districts dim; bronze `acs5_2024_districts_b1.json`,
`"NAME":"Gwinnett County School District, Georgia", "school district (unified)":"02550",
"B03002_001E":"964548","B03002_001M":"454"`. All nine cells verified (white 293,632/1,605;
black 270,864/2,671; native_american 1,016/279; asian 128,230/1,411; pacific_islander
267/161; other 5,303/946; multiracial 38,476/3,002; hispanic 226,760/1,173). **MATCH.**

**Max county row per year** — `13121` (`Fulton County, Georgia`, FIPS 13 + 121) is the max in
every vintage: 1,051,550 / 1,054,286 / 1,061,944 / 1,068,507 / 1,076,561. 2024 bronze row:
`"NAME":"Fulton County, Georgia","B03002_001E":"1076561","B03002_001M":"-555555555",
"B03002_003E":"396329","B03002_003M":"1885","B03002_004E":"453703","B03002_004M":"2470",
"B03002_005E":"964","B03002_005M":"362","B03002_006E":"83505","B03002_006M":"1094",
"B03002_007E":"165","B03002_007M":"88","B03002_008E":"8850","B03002_008M":"1828",
"B03002_009E":"45078","B03002_009M":"2987","B03002_012E":"87967","B03002_012M":"-555555555",
"state":"13","county":"121"`. Gold: `all 1076561/None, white 396329/1885, black 453703/2470,
native_american 964/362, asian 83505/1094, pacific_islander 165/88, other 8850/1828,
multiracial 45078/2987, hispanic 87967/None`. **MATCH on all 18 cells**, including both
sentinel→NULL conversions.

### 4b Ordinary traces (one entity per vintage/level; single era)

All nine demographics × both metrics compared per entity; every cell MATCH:

| Entity | Vintage | Bronze file | Result |
|--------|---------|-------------|--------|
| County `13001` (Appling) | 2020 | `acs5_2020_counties_b1.json` | ALL MATCH — `all 18428` (MOE `-555555555`→NULL), white `12695/32`, black `3637/172`, native_american `121/167`, asian `0/22`, pacific_islander `0/22`, other `21/32`, multiracial `120/83`, hispanic `1834` (MOE `-555555555`→NULL) |
| County `13001` (Appling) | 2024 | `acs5_2024_counties_b1.json` | ALL MATCH — `all 18493`/NULL, white `12492/53`, black `3351/266`, native_american `17/19`, asian `73/91`, pacific_islander `0/23`, other `1/7`, multiracial `567/230`, hispanic `1992`/NULL — identical to the structure doc's published sample row |
| Tract `13001950100` | 2020 | `acs5_2020_tracts_b1.json` | ALL MATCH — `"Census Tract 9501, Appling County, Georgia"`, `all 3269/549`, white `2843/508`, black `165/144`, native_american `0/14`, asian `0/14`, pacific_islander `0/14`, other `0/14`, multiracial `3/5`, hispanic `258/215` |
| District `773` (SDU `01680`) | 2020 | `acs5_2020_districts_b1.json` | ALL MATCH — `"Decatur City School District, Georgia"`, `all 24814/70`, white `16917/830`, black `3999/560`, native_american `47/55`, asian `906/278`, pacific_islander `9/18`, other `31/31`, multiracial `1438/549`, hispanic `1467/574` |
| State | 2022 | `acs5_2022_states_b1.json` | ALL MATCH — `all 10722325`/NULL, white `5445155/4614`, black `3334095/6696`, native_american `11377/829`, asian `461195/2761`, pacific_islander `5637/875`, other `50126/3719`, multiracial `336283/7616`, hispanic `1078457/399` |

**SDU→district_code semantic verification (all 180, not a sample).** Normalized
bronze `NAME` against the districts dimension's `district_name` for every mapped SDU in the
2024 file: 174 exact matches; the 6 residuals are all correct known aliases —
`00120 Atlanta City School District → 761 Atlanta Public Schools`;
`01020 Chatham County School District → 625 Savannah-Chatham County`;
`01620 Dalton City School District → 772 Dalton Public Schools`;
`01680 Decatur City School District → 773 City Schools Of Decatur`;
`02520 Spalding County School District → 726 Griffin-Spalding County`;
`05280 Upson County School District → 745 Thomaston-Upson County`. **0 real mismatches.**

### 4c Sentinel year-attribution (Risk 3)

`grep -nE '20[0-2][0-9]|FY[0-2][0-9]' transform.py` returns only docstring/description prose
and the `source_url`; `_acs.py` returns only the `VINTAGES` tuple and limitations prose. No
year is parsed out of any data value: `year` comes solely from
`FILE_RE = ^acs5_(?P<vintage>\d{4})_(?P<level>[a-z]+)_b\d+\.json$` applied to the filename,
and `download.py` builds both the filename (`bronze_file_name(vintage, level)`) and the API
dataset (`f"{vintage}/acs/acs5"`) from the same `vintage` loop variable, so filename ≡
dataset vintage by construction. The 3,091 bronze cells containing a 4-digit year-like token
are all inside `NAME` (e.g. `"Census Tract 2001…"`), a column the transform never selects.
**N/A — no sentinel year attribution exists**; year attribution independently confirmed by
the state totals moving monotonically across vintages (10,516,579 → 10,625,615 → 10,722,325
→ 10,822,590 → 10,940,407), which matches the published ACS 5-year Georgia series and would
be scrambled by any file→year misassignment.

### 4d Aggregate reconciliation / feasibility screen (Risk 4)

The transform DERIVES nothing — all four levels come from bronze — so the feasibility screen
applies. Cross-level sums, all five vintages × all nine demographics (45 rows):

| Comparison | 2020 | 2021 | 2022 | 2023 | 2024 |
|------------|------|------|------|------|------|
| Σ(159 counties) − state, every demographic | **0** | **0** | **0** | **0** | **0** |
| Σ(2,796 tracts) − state, every demographic | **0** | **0** | **0** | **0** | **0** |
| state − Σ(180 districts), `all` | 27,964 | 26,607 | 26,055 | 26,167 | 24,806 |

County and tract rollups reproduce the state row **exactly** for all 45 (year, demographic)
cells — no aggregation, unit, or scale error is possible at those levels. The district
shortfall is fully explained: summing `B03002_001E` over the two dropped SDUs in bronze gives
**27,964 in 2020** (`00003 Fort Stewart School District, Georgia = 10,005`;
`99999 Remainder of Georgia, Georgia = 17,959`) and **24,806 in 2024** (`9,702` + `15,104`) —
identical to the observed gap to the digit. No `.mean()` appears anywhere in the transform.
**PASS.**

### 4e Dedup tie-break (Risk 5)

`N/A — no overlap years.` One era, one bronze file per (vintage, level), and the rebuilt
expectation frame confirmed **0 duplicate natural keys** before dedup (`duplicate keys in
expected: 0`), so `deduplicate_by_levels(..., sort_col="population_count")` is provably a
no-op and `assert_no_natural_key_collisions()` (which runs first and raises on divergent
metrics) had nothing to reject. Grain uniqueness in gold: 0 duplicates.

### 4f Suppression semantics

One marker type exists (`-555555555`, "controlled estimate"). Traced: bronze
`acs5_2024_counties_b1.json` Fulton `"B03002_001M":"-555555555"` and
`"B03002_012M":"-555555555"` → gold `(2024, 13121, all).population_count_moe = NULL` and
`(2024, 13121, hispanic).population_count_moe = NULL`, with both **estimates preserved**
(1,076,561 and 87,967) and the rows kept. That is exactly the documented semantics
(`null_meaning`: "Controlled estimate: the value is fixed to official population totals…").
Mask counts reconcile exactly against an independent bronze scan:

| Level | Bronze sentinel cells | Manifest masked events (sum over 5 years) |
|-------|-----------------------|-------------------------------------------|
| counties | 783 (`_001M`) + 681 (`_012M`) = 1,464 | 287+295+297+293+292 = **1,464** |
| districts | 656 + 555 = 1,211 | 239+247+249+239+237 = **1,211** |
| states | 5 (`_001M` only) | 1+1+1+1+1 = **5** |
| tracts | 11 (`_001M` only) | 2+2+2+2+3 = **11** |
| **total** | **2,691** | **2,691** |

The manifest total also equals the gold `population_count_moe` null count
(529+545+549+535+533 = 2,691). The two dropped SDU rows contributed **zero** sentinels, which
is why the district totals tie out despite the drop happening upstream of masking.
**PASS.**

## Validation Cross-Read

**5a** — `_validation.json` `passed: true`, timestamp `2026-08-04T13:34:35.908560+00:00`,
**22 checks, 22 pass, 0 warn, 0 fail**. The four required checks all pass:
`contract_parquet_schema` pass, `contract_quality_sql` pass, `grain_uniqueness` pass,
`foreign_keys` pass with details `['district_code -> districts: all 180 keys resolve',
'county_fips -> counties: all 159 keys resolve', 'tract_geoid -> tracts: all 2796 keys
resolve', 'demographic -> demographics: all 9 keys resolve']`. `null_rate_spikes` passes with
no warning, so there is no warning work item to escalate. Contract
`schema_hash: b2023587a4bb27251d9d237ef764bd2ff1931d35e8c893252ed5345fe0f50efd`, `version:
1.0.0`.

**5b §4b masking audit.** One masking helper is used: `_acs.null_sentinels(long,
METRIC_COLUMNS, manifest, vintage)` in `transform_file()`, applied to **both**
`population_count` and `population_count_moe`.

| Criterion | `population_count_moe` | `population_count` |
|-----------|------------------------|--------------------|
| Recorded in manifest `masked_values` (count + reason + years) | YES — 20 events, counts verified against an independent bronze scan (2,691 = 2,691) | No events (0 estimate cells are sentinels in any of the 20 files) |
| Documented in the column's contract text | YES — `null_meaning` names the `-555555555` annotation and distinguishes it from suppression; `limitations` repeats it | **NO** — description has no `null_meaning` and never mentions that an estimate can be masked → Required Fix 2 |
| Range guard keeps the mask enforceable | YES — `unit: count` derives `population_count_moe_non_negative` (`mustBe: 0`), which any unmasked `-555555555` would trip | YES — `population_count_non_negative` |

**5c §15b coverage judgment.** Two invariants are authored:
`race_partition_sums_to_all` (partition-sums — the right shape, written as pivot-style
conditional aggregation per §15b's no-self-join rule) and `at_most_one_geography_fk_per_row`
(structural fact). Both are the correct, high-value checks for this topic and both pass.
Component reconciliation and co-null shapes do not apply (no published totals across columns;
no status column). **One shape is missing**: nothing asserts that a geography-year is
*complete* — and because the partition check is (correctly) NULL-guarded, that omission
makes the invariant self-disabling on any masked cell. See Required Fix 1.

**5d v1 parity** — executed output, verbatim:

```
v1 entry present: False
DIFFERS from v1
  v1:  None
  now: 8bad3c3b18dad9656b4b603a89c64ee151f9b0db8ba3319286f85bfa254b6a53
```

`docs/rebuild/v1-baseline.yaml` has **no entry** for `census/acs/population_by_race` (the
baseline predates every non-education domain), so this is **N/A — no v1 baseline**, not a
DIFFERS finding. The printed `DIFFERS` is the script comparing against `None`.

## Cross-Era Consistency

**Eras.** One era only (`bronze-data-structure.md` §Eras: "Era 1: vintages 2020–2024 (single
era — pinned API pull, no drift)"). `manifest.files_processed` records `era: "acs5"` for all
20 files and identical `bronze_columns` per level across all five vintages, so there is no
era boundary to lose data at. **Overlap years: none** (one file per vintage×level).

**3c cross-year column completeness (Risk 2)** — sweep over every non-key column, per year:
no output, i.e. **no column is ~100% NULL in some years but not others, and no column is 100%
NULL in every year**. Actual null rates: `population_count` 0.0% in all five years;
`population_count_moe` 1.87% / 1.93% / 1.95% / 1.90% / 1.89% — flat, which is the signature
of a stable controlled-estimate rule rather than an era-localized rename.

**3d year-over-year level continuity** — state-level ratios for every adjacent pair, all nine
demographics (36 ratios). No ratio exceeds 1.17 or falls below 0.80; **no >10x jump anywhere**
and no 1.5–2x single-year shift that reverts (the cumulative-publication signature is
absent). Per-level means also move smoothly: county mean 14,698 → 15,291; district mean
12,949 → 13,476; tract mean 836 → 870 across 2020→2024. The only sustained directional
drifts are in the three smallest/most-recoded categories and are addressed in Judgment Call 1.

## Transform Logic Risks

| Risk | Severity | Details |
|------|----------|---------|
| Silent column drops | PASS | `_acs.require_columns(df, expected, path.name)` hard-fails on any missing pinned `B03002_*E/M`; `NAME` and geography components are dropped by an explicit `select`, never by an unmatched rename. Full cell reconciliation shows 0 lost cells. |
| Era routing correctness | PASS | Single era; `FILE_RE` raises `ValueError` on an unexpected filename and `LEVEL_TO_DETAIL` raises on an unknown level. All 20 files processed (manifest `files_processed` length 20); per-level gold counts 159/180/1/2,796 × 9 exactly as expected. |
| Filter logic logged + justified | PASS | The only filter is the SDU drop in `_acs.sdu_to_district_code`: 2 SDUs/year, logged, `manifest.record_filtered` with the reason `"SDU codes with no GCD standard district (documented): ['00003', '99999']"`, capped by `MAX_DROPPED_SDUS = 5`, and reconciled to the digit against the state−district population gap. |
| Normalization map completeness | PASS | 9/9 pinned variables mapped, `unmapped_count: 0`, gold values ≡ contract enum ≡ structure-doc table. `normalize_demographic_column()` correctly not applied (the categorical IS the variable id, per `src/etl/census/CLAUDE.md`); the validator's `canonical_vocabulary` check still passed. |
| `strict=False` casts | PASS (N/A) | Casts are `strict=True` by deliberate design (module docstring). Independently verified: scanning every `B03002_*` cell in all 20 files found **zero** non-numeric values, so nothing can silently NULL. |
| Dedup keys + tie-break | PASS | `DEDUP_KEYS` = per-level geography keys + `demographic`, built from `_acs.GEO_KEYS_BY_DETAIL` — the right keys. `assert_no_natural_key_collisions()` runs first; 0 duplicate keys exist, so dedup is a verified no-op and the `sort_col` tie-break is never exercised. |
| Year extraction | PASS | Filename regex only; `download.py` derives filename and API dataset from the same `vintage`. No data value is parsed for a year. |
| §4b masking (5b) | FLAG | `null_sentinels` covers `population_count` as well as the MOE, but only the MOE has served `null_meaning` text. See Required Fix 2. |
| §15b invariant coverage (5c) | FLAG | The partition invariant self-disables on any NULL cell and nothing asserts geography-year completeness. See Required Fix 1. |

## Required Fixes

### Fix 1: The partition invariant silently disables itself — author a geography-year completeness check
- **Severity**: MEDIUM
- **Issue**: `race_partition_sums_to_all` is the topic's only substantive cross-column
  invariant, and it is guarded by `WHERE total IS NOT NULL AND null_parts = 0`. The guard is
  correct per §15b, but nothing complements it: `_acs.null_sentinels()` is applied to
  `METRIC_COLUMNS`, which includes `population_count`, so the first vintage in which any
  B03002 **estimate** cell arrives as an annotation sentinel will not fail the partition
  check — it will *remove* that geography-year from the check entirely and pass. The same
  hole swallows a NULLed part (`null_parts = 0` fails). No check asserts that a geography-year
  carries all nine demographic rows or a usable `all` total, so a whole geography can lose its
  only integrity guarantee silently.
- **Evidence**: contract quality SQL, `contracts/census/population_by_race.odcs.yaml`:
  `") WHERE total IS NOT NULL AND null_parts = 0  AND parts IS NOT NULL AND parts <> total"`.
  The hole is latent today, verified in gold:
  `geography-year groups: 15680 | distinct row counts per group: [9]`;
  `groups missing an all row: 0`; `population_count nulls total: 0`;
  `groups where parts != total: 0 of 15680`. It is untested because the bronze sentinel scan
  found the annotation value only on MOE columns —
  `distinct sentinel/non-numeric values across ALL bronze: {-555555555: 2691}`, by column:
  `('counties','B03002_001M') 783, ('counties','B03002_012M') 681, ('districts','B03002_001M')
  656, ('districts','B03002_012M') 555, ('states','B03002_001M') 5, ('tracts','B03002_001M')
  11` — zero on any `*E` column. A future vintage that suppresses one tract estimate would
  drop that tract's partition check with no signal.
- **Location**: `QUALITY_CHECKS` in `src/etl/census/acs/population_by_race/transform.py`
- **Suggested fix**: add a third `quality_checks=` entry, e.g.
  `nine_demographic_rows_per_geography` (dimension `completeness`, `mustBe: 0`):
  `SELECT COUNT(*) FROM (SELECT year, county_fips, district_code, tract_geoid, COUNT(*) AS n,
  COUNT(CASE WHEN demographic = 'all' AND population_count IS NOT NULL THEN 1 END) AS n_total
  FROM {object} GROUP BY year, county_fips, district_code, tract_geoid) WHERE n <> 9 OR
  n_total <> 1`. This asserts the shape the partition check assumes, so a masked or missing
  total surfaces as a failure instead of as a skipped group.

### Fix 2: `population_count` carries a §4b sentinel mask with no served `null_meaning`
- **Severity**: LOW
- **Issue**: `_acs.null_sentinels(long, METRIC_COLUMNS, manifest, vintage)` masks annotation
  sentinels in **both** metric columns, but only `population_count_moe` declares a
  `null_meaning`. A NULL `population_count` would therefore ship to the schema endpoint, MCP
  `describe_dataset`, and Data Talk with no explanation, and the served prose actively points
  the reader the other way: `limitations` says a NULL MOE "is not suppression of the estimate
  itself", implying estimates are never NULL. Forward-looking only — no estimate is masked in
  any current vintage.
- **Evidence**: `transform.py` `METRIC_COLUMNS = ["population_count",
  "population_count_moe"]`, passed wholesale to `null_sentinels`. Manifest `masked_values`
  contains 20 events, **every one** `"column": "population_count_moe"`; zero for
  `population_count` (consistent with the bronze scan finding sentinels only on `*M`
  columns). Contract `population_count` `customProperties` list `column_role`, `label`,
  `short_description`, `unit`, `key_metric` — no `null_meaning`. Contract `limitations`:
  "A NULL population_count_moe next to a present estimate means a controlled estimate … it is
  not suppression of the estimate itself."
- **Location**: the `population_count` column dict in `write_data_dictionary(columns=[...])`,
  `src/etl/census/acs/population_by_race/transform.py`
- **Suggested fix**: add `"null_meaning"` to the `population_count` column dict, e.g.
  "NULL means the Census published an annotation code instead of an estimate for this cell
  (suppressed or inapplicable); no estimate is currently masked in vintages 2020-2024."
  Alternatively, restrict the `null_sentinels` call to `["population_count_moe"]` so an
  estimate sentinel hard-fails as schema drift instead of silently NULLing — but the
  documented mask is the safer choice for an annually appended source.

## NEEDS_JUDGMENT

### Judgment Call 1: Race-coding discontinuity across the 2020→2024 vintages is not caveated, and the existing caveat invites exactly the comparison it breaks
- **Severity if confirmed**: MEDIUM
- **Suspicion**: The small race categories move far more than population change can explain,
  in a pattern that matches the 2020 Census race/ethnicity question and coding redesign
  rolling through the ACS vintages — not real demographic change. Because the contract's
  `limitations` warn only against differencing *overlapping* vintages, a consumer comparing
  2020 (2016–2020 pooled) with 2024 (2020–2024 pooled) — non-overlapping, and therefore
  implicitly sanctioned — will be told, with a citation, that Georgia's Native American
  population fell 43% in five years.
- **Evidence available**: state-level 2020→2024, executed:
  `native_american 17,433 → 9,940 (−43.0%)`; `multiracial 257,880 → 428,936 (+66.3%)`;
  `other 38,425 → 63,369 (+64.9%)`; against `all +4.0%`, `black +2.6%`, `white −1.9%`.
  The shifts are broad, not local: of 159 counties, `native_american` falls in **91** and
  `multiracial` rises in **146**. The direction (single-race AIAN and some-other-race down or
  churning, two-or-more-races sharply up) is the documented signature of the redesigned race
  coding. A sibling topic's review reached the same reading independently —
  `src/etl/census/acs/poverty/data-review-claude.md:209`: "while `white` declines 6.8% (the
  2020 census race-question coding change rolling through". The values themselves are
  correct: every cell reconciles to bronze, so this is a *disclosure* question, not a
  transform defect.
- **Why uncertain**: I can confirm the magnitude and breadth of the shift from the data, but I
  cannot confirm the *cause* from any repo artifact — `bronze-data-structure.md` says nothing
  about a coding change, and attributing it requires external Census methodology
  documentation that is not checked in. Part of the movement is genuinely real (Georgia's
  multiracial and Hispanic populations are growing). Deciding how strongly to word a caveat,
  and whether it belongs on this topic alone or across the whole `census/acs` family, is
  Shane's call.
- **Location**: `LIMITATIONS = _acs.compose_limitations(...)` in
  `src/etl/census/acs/population_by_race/transform.py` (topic-specific prose, which
  `compose_limitations` puts first — inside Data Talk's 500-char grounded prefix); possibly
  `_acs.PERIOD_LIMITATIONS` if the caveat should cover every ACS topic.
- **If confirmed, suggested fix**: add one sentence to the topic-specific limitations, e.g.
  "Race categories are not strictly comparable across vintages: the small categories
  (native_american, multiracial, other) shift sharply between the 2020 and 2024 vintages as
  the redesigned 2020 Census race coding rolls through the pooled samples — treat multi-year
  changes in those categories as a mix of real change and measurement change."

### Judgment Call 2: District rows do not cover the full state population, and the second dropped SDU is not named
- **Severity if confirmed**: LOW
- **Suspicion**: `limitations` explains the district universe gap only as "its few Census-only
  districts (e.g. the Fort Stewart military district) have no GCD district code and are
  dropped." The second drop, `99999 "Remainder of Georgia"`, is not a Census-only *district* —
  it is the residual geography for people living outside any unified school district. The
  served text therefore does not tell a consumer that summing district rows understates the
  state total, so a Data Talk or Data Explorer answer that rolls district rows up to a
  statewide figure would be quietly low.
- **Evidence available**: executed cross-level reconciliation, `all` demographic:
  `state − Σ(180 districts)` = 27,964 (2020) / 26,607 / 26,055 / 26,167 / 24,806 (2024), i.e.
  0.23–0.27% of state population. Bronze rows behind it, `acs5_2024_districts_b1.json`:
  `('00003', 'Fort Stewart School District, Georgia', B03002_001E = 9,702)` and
  `('99999', 'Remainder of Georgia, Georgia', B03002_001E = 15,104)` — sum 24,806, matching
  the gap to the digit. `bronze-data-structure.md` §ETL Considerations 3 names both:
  "`00003` (Fort Stewart School District — Census-only DoD district) and `99999` ('Remainder
  of Georgia' pseudo-entry)". By contrast, county and tract rollups reproduce the state row
  exactly (difference 0 for all 45 year×demographic cells), so the gap is unique to the
  district level.
- **Why uncertain**: the contract's statement is not *false* — the "Remainder of Georgia"
  entry does lack a GCD district code and is dropped — so this is an omission, not a
  contradiction the bronze doc refutes, and it may be judged adequate as-is. Whether 0.25% of
  the state population warrants extra served prose is a product call.
- **Location**: `_acs.SDU_LIMITATIONS` in `src/etl/census/acs/_acs.py` (shared across the ACS
  family), or the topic-specific string in `transform.py`
- **If confirmed, suggested fix**: extend the SDU limitation to state the consequence rather
  than only the cause, e.g. "…are dropped, along with the Census 'Remainder of Georgia'
  residual geography; district rows therefore sum to about 99.75% of the state total and
  should not be rolled up as a statewide figure — use the state or county rows for that."

## Notes

- **Freshness — mtime staleness is a checkout artifact; artifacts are FRESH.** The
  precondition-2 script prints `FRESH` here anyway (`transform mtime
  2026-08-04T13:31:56+00:00` < `manifest gen 2026-08-04T13:34:35.841091+00:00` <
  `validation ts 2026-08-04T13:34:35.908560+00:00`). The content-based check the orchestrator
  requires:
  - `git status --porcelain -- src/etl/census/acs/population_by_race/` →
    `?? src/etl/census/acs/population_by_race/data-review-kimi.md` (an untracked review
    artifact only; **`transform.py` and `download.py` are clean, no uncommitted diff**)
  - `git log -1 --format='%cI %h %s' -- src/etl/census/acs/population_by_race/transform.py` →
    `2026-08-04T09:37:15-04:00 3d53ae5c feat(census): surface judgment-call caveats across all
    consumers (user feedback)` = `2026-08-04T13:37:15Z`, i.e. **1 min 39 s after** the manifest
    `generated_at` — the run-then-commit pattern, well inside the ~90-minute window. Gold,
    manifest, validation, and contract all describe the committed transform.
- **Approval state**: `topic-status.yaml` has `census/acs/population_by_race: approved:
  false`, so the orchestrator's `check_approved_topics.py` sweep does not cover this topic and
  there is no `approved_gold_sha256` baseline to cite. Gold-on-disk integrity was instead
  established directly: all 20 bronze SHA-256 checksums on disk match
  `bronze-data-structure.md`'s table (`checksum mismatches: NONE`), and every gold cell
  reconciles to that bronze.
- **Bronze re-download**: `_provenance.md` records a re-download on 2026-09-02, but the
  checksums it lists are byte-identical to the 2026-08-03 table in
  `bronze-data-structure.md`, so bronze content is unchanged since gold was produced. No
  re-run is implied.
- Contract `schema_hash`: `b2023587a4bb27251d9d237ef764bd2ff1931d35e8c893252ed5345fe0f50efd`;
  `version: 1.0.0`; `default_detail: counties` (correct per `src/etl/census/CLAUDE.md` —
  tract-grain defaults would return ~2,796 rows/year).
- Validation summary: **22 checks, 22 pass, 0 warn, 0 fail** (`passed: true`).
- Manifest bookkeeping nit (not a data issue): `row_counts.total_filtered = 0` while
  `total_filtered_explicit = 10`. The SDU drops are recorded through `record_filtered`
  (explicit) and so do not appear in the `filtered` tracker; the reconciliation above uses the
  explicit counts and closes exactly. Worth knowing when reading the manifest, no fix needed.
- `read_loss`, `reclassified` sections are absent from the manifest = zero events (the
  precondition script confirms `read_loss events: 0 (0 unacknowledged)`), which is expected:
  `_acs.read_acs_bronze` keeps every row whose width matches the header, and JSON either
  parses fully or raises.
- Contract `example_queries` verified live: `district_code = '660'` in 2024 returns 9 rows
  (660 = Fulton County, `district_census_id` 02280).
- External anchor: the state `all` series (10,516,579 / 10,625,615 / 10,722,325 / 10,822,590 /
  10,940,407) matches the published ACS 5-year Georgia totals for vintages 2020–2024.

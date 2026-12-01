# Data Review: student_mobility_rate

**Date**: 2026-10-25
**Reviewer**: Claude (automated data review)
**Status**: NEEDS_JUDGMENT

## Summary

Refresh review (adds year 2025 = school year 2024-25). Gold is correct: an independent
reconstruction written from `bronze-data-structure.md` (pandas/xlrd/openpyxl reads, not the
shared reader or `transform.py`) reproduces **all 34,267 gold rows, 0 missing, 0 extra, 0 value
differences above 8.9e-16** (float ulp noise), with the five NULLs on exactly the five blank
bronze cells. The 25 parquet files for 2012-2024 are **byte-identical** to the pre-refresh
snapshot, whose hash equals the approved `8425063a…`; the refresh only adds
`year=2025/{schools,districts}.parquet` (2,302 + 180 rows). New for 2025 and strong: GOEWS now
publishes the rate's counts, and pooling each district's school rows (as gold assigns them via
the `sys_sch` split) reproduces all 180 gold district rates to within 0.00049 (publication
rounding). **v1 parity: DIFFERS, explained** (the v1 baseline key is the old district-only
topic; unchanged reason from the approved review, plus the 2025 files). No Required Fixes. One
judgment call: the 2025-only rate components (`sch_churn`, `fte_count`, entry/exit) are left out
of gold. §2a/§4c say published components belong in the key metric's table, but adding them
for one year would break Data Talk's trend and comparison models for 2012-2024 and report
mobility per 100,000. I recommend keeping the deferral; Shane decides.

## Manifest Verification

### Categorical maps

`categorical_mappings` is `{}`: the topic has no categorical column (gold columns `year`,
`district_code`, `school_code`, `mobility_rate`). Unchanged by the 2025 files, which add only
numeric count/rate columns and two code columns (see Column Coverage).

| Column | Entries | Bronze values seen | Unmapped | Status |
|---|---|---|---|---|
| *(none: no categorical columns)* | 0 | n/a | 0 | N/A |

- **2a Completeness / 2b Correctness / 2c Contract enum / 2d Unmapped**: N/A, no maps and no
  `enum` on any contract property. The only recoding is the geography-key derivation, verified
  row by row below.
- **2e Asian/PI conflation (Risk 1)**: N/A. Skill snippet output: `SKIP: no demographic
  column`; the NHPI grep printed `NO_NHPI_LABEL_IN_BRONZE`. Neither family publishes any
  breakdown in any era, including 2025.
- **2f Mutual exclusivity (Risk 6)**: N/A, no demographic column.

### Row-count reconciliation (3a / 3b)

| Year | Bronze rows (both families) | Filtered | Manifest gold | Parquet school | Parquet district |
|---|---|---|---|---|---|
| 2012 | 2,468 | 0 | 2,468 | 2,288 | 180 |
| 2013 | 2,451 | 0 | 2,451 | 2,271 | 180 |
| 2014 | 4,522 | 2,261 | 2,261 | 2,261 | 0 |
| 2015 | 2,443 | 0 | 2,443 | 2,263 | 180 |
| 2016 | 2,449 | 0 | 2,449 | 2,269 | 180 |
| 2017 | 2,451 | 0 | 2,451 | 2,271 | 180 |
| 2018 | 2,458 | 0 | 2,458 | 2,278 | 180 |
| 2019 | 2,460 | 0 | 2,460 | 2,280 | 180 |
| 2020 | 2,458 | 0 | 2,458 | 2,278 | 180 |
| 2021 | 2,463 | 0 | 2,463 | 2,283 | 180 |
| 2022 | 2,470 | 0 | 2,470 | 2,290 | 180 |
| 2023 | 2,472 | 0 | 2,472 | 2,292 | 180 |
| 2024 | 2,481 | 0 | 2,481 | 2,301 | 180 |
| **2025** | **2,482** | **0** | **2,482** | **2,302** | **180** |

Manifest totals: bronze 36,528, filtered 2,261 (one reason only:
`district_2014_school_level_anomaly_dropped_school_family_carries_it`), gold 34,267. Summed
parquet rows = 34,267 = `total_gold`. Expansion factor 1.00 in every year but 2014 (0.50, the
documented drop of the byte-identical district copy). 2025 bronze rows match the structure doc
(district 180, school 2,302) and the manifest records the right eras:
`student_mobility_rates_district_2025.xls` -> `era_5_2025_components`,
`student_mobility_rates_school_2025.xlsx` -> `era_d_2025_components`. Dedup removed nothing
(no `duplicate_rows_deduped` reason). `read_loss`, `masked_values`, `reclassified` absent
(zero events).

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| (filename year, `_2025.xls` / `_2025.xlsx`) | `year` | MAPPED (no in-file year column in either 2025 file) |
| `school_district_cd` (district family) | `district_code` | MAPPED (`601` -> `'601'`) |
| `sys_sch` (school family) | `district_code` + `school_code` | MAPPED (split rules; 2025 lengths 6/7/10 only) |
| `school_district_cd`, `school_id` (school 2025, new) | (none) | CORRECTLY EXCLUDED: redundant with the `sys_sch` split; used as a hard cross-check. The guard logged `sys_sch split matches school_district_cd/school_id on all 2302 rows`, and my reconstruction asserted the same independently |
| `school_district_nm` / `_hs`, `school_name` / `_hs` | (none) | CORRECTLY EXCLUDED: dimension attributes |
| `mobility_rate` (2012-2020) / `mobility` (2021-2025) | `mobility_rate` | MAPPED (÷100) |
| `sch_churn` (2025, new) | (none) | EXCLUDED BY DECISION: the key metric's numerator. See Judgment Call 1 |
| `fte_count` (2025, new) | (none) | EXCLUDED BY DECISION: the key metric's denominator. See Judgment Call 1 |
| `sch_enter_churn`, `sch_exit_churn` (2025, new) | (none) | EXCLUDED BY DECISION: partition of the numerator |
| `entryrate`, `exitrate` (2025, new) | (none) | EXCLUDED BY DECISION: same-event variants |

Every gold column traces to bronze; nothing is fabricated. The two new era signatures are
listed ahead of the older ones (both 2025 files are column supersets of Era 4 / Era C), and the
manifest shows they matched. The metric source stays `mobility` for both new eras.

**Contract prose fidelity (2025 edits).** Every new or changed served claim checked against
bronze and gold. None is contradicted:

- "Exactly five such blanks ... 2019, 2020, 2021, 2024, and 2025. The 2025 blank (district 714
  / school 0111 ...) has a fall FTE count of zero": bronze `sys_sch=714111`, `mobility`,
  `entryrate`, `exitrate` blank, `sch_enter_churn=6`, `sch_exit_churn=2`, `sch_churn=8`,
  `fte_count=0`. True.
- "Dooly County Prep Academy publishes 11.0 (raw 1100), which matches its published counts (11
  entries over a fall FTE count of 1)": bronze `646205`, `mobility=1100.0`,
  `sch_enter_churn=11`, `sch_exit_churn=0`, `fte_count=1`. True.
- "890 (Department of Corrections, 4 school rows, 2022-2025) and 891 (Department of Juvenile
  Justice, 64 school rows, 2016-2025)": gold `890 rows 4 years [2022..2025]`, `891 rows 64
  years [2016..2025]`. True.
- "observed 2,261-2,302 per year across 2012-2025" (school rows), "all 13 district-level
  bronze files", "All 31,927 school rows (2012-2025) join": per-year school n min 2,261, max
  2,302; 13 district files used; 29,625 + 2,302 = 31,927, and the validator's FK check passes.
  True.
- "at the school level 33-59 rows per year exceed 1.0": per-year counts
  `[43, 41, 33, 37, 52, 51, 59, 55, 56, 47, 47, 49, 50, 47]`. 2025 = 47. True.
- "District-level values stay below 1.0 in all published years (max 0.59 in 2016)": 2025
  district max 0.446 (Jenkins County); all-years max still 2016 / 703 = 0.59. True.
- Limitations: "From 2024-25 GOEWS also publishes the rate's parts ...; this table carries the
  rate only". Matches the bronze doc's Era 5 / Era D column lists. True.

## Value-Level Spot Checks

### 0. Whole-table independent reconstruction (strongest evidence)

Rebuilt gold from bronze with my own code: pandas `read_excel` (`xlrd` for `.xls`, `openpyxl`
for the 2025 `.xlsx`), raw numeric cells, keys from the bronze doc's rules (782/783 ->
`[:7]` + `[7:]`.zfill(4), with `code[7:10] == code[4:7]` asserted; 799 -> `[:3]` +
`[3:7]`.zfill(4); else `[:3]` + `[3:]`.zfill(4)), the 2025 school split asserted against
`school_district_cd` and `school_id`, district 2014 dropped. Then a full join to gold on
`(year, level, district_code, school_code)`:

```
SHEETS student_mobility_rates_district_2025.xls ['Sheet1'] {'Sheet1': (180, 9)}
SHEETS student_mobility_rates_school_2025.xlsx ['Sheet1'] {'Sheet1': (2302, 12)}
gold rows 34267 recon rows 34267
rows only in recon: 0 rows only in gold: 0
value mismatches > 1e-12: 0
max abs diff: 8.881784197001252e-16
rows differing after round(9): 0
NULL rows both sides: 2019 701/0298, 2020 640/5050, 2021 701/0298, 2024 667/1821, 2025 714/0111
```

The nonzero sub-ulp differences on 2,601 rows (173 of them in 2025) come from the transform
reading cells as strings and mine as floats. They are not data differences.

### 4a Extreme-row traces (2025, both levels)

| Level | Kind | Bronze row (quoted) | Expected gold | Gold | Verdict |
|---|---|---|---|---|---|
| school | max (global 2025) | `sys_sch=646205` Dooly County Prep Academy, `mobility=1100.0`, churn 11 / fte 1 | 646 / 0205 / 11.0 | 646 / 0205 / 11.0 | MATCH |
| school | 2nd | `644707` UHS of Laurel Heights, `536.0`, 268 / 50 | 644 / 0707 / 5.36 | 5.36 | MATCH |
| school | 3rd | `675804` EXCEL Academy, `504.2`, 1069 / 212 | 675 / 0804 / 5.042 | 5.042 | MATCH |
| school | min | `761505` Atlanta Neighborhood Charter - Elementary, `0.5`, 2 / 394 | 761 / 0505 / 0.005 | 0.005 | MATCH |
| school | NULL | `714111` GA Baptist Children's Home - Meansville Campus, `mobility` blank, churn 8 / fte 0 | 714 / 0111 / NULL | NULL | MATCH |
| district | max | `682` Jenkins County, `44.6`, 753 / 1688 | 682 / NULL / 0.446 | 0.446 | MATCH |
| district | min (tie) | `769` Chickamauga City `3.7` (46 / 1252); `773` City Schools of Decatur `3.7` (195 / 5217) | 0.037 each | 0.037 each | MATCH |

The 2012-2024 extremes are unchanged: those parquet files are byte-identical to the approved
snapshot, and the approved review traced every per-year extreme to bronze.

**Rows above `SANITY_THRESHOLD` (10.0), all years**: 2012 774/0108 10.25, 2017 667/1817 22.0,
2020 701/0298 115.0, 2021 721/0107 10.286, 2022 644/0500 11.0, 2022 647/0400 18.909, 2022
761/0403 33.444, and new **2025 646/0205 11.0**. The transform's run log lists the 2025 row:
`... school_2025.xlsx: 1 row(s) with mobility_rate > 10.0 ... [{'district_code': '646',
'school_code': '0205', 'mobility_rate': 11.0}]`.

**Evaluation of the two flagged 2025 decisions.**

- **Dooly County Prep 11.0, preserved: AGREE.** §4b masks only *provably impossible* values. A
  churn ratio has no ceiling, and this one agrees with its own published counts (11 entries,
  0 exits, `fte_count=1`; 11/1×100 = 1100.0). It is a tiny-denominator value, not a typo. The
  school's history fits: 5.6 (2018), 3.75, 3.333, 1.0, 1.13, 1.571, 2.333 (2024). The 2020
  Eagle's Landing value differs in kind, because GOSA's own district row contradicts it.
- **714/0111 NULL: AGREE.** The bronze cell is blank (GOEWS left `mobility`, `entryrate` and
  `exitrate` blank because `fte_count=0`). NULL is the faithful carry. Imputing a value would
  be fabrication, and a division by zero is undefined.
- Dooly is not the only tiny-denominator value in 2025: `781207` George W. Hartmann Center 4.5
  (18 / 4), `699207` (Good Sheperd Therapeutic Center in the dims) 1.5 (6 / 4). Both are
  preserved correctly. Gold gives a consumer no way to see the small base. This feeds Judgment
  Call 1.

### 4b Ordinary traces: 2025, one row per code shape and family

All bronze values below are quoted as the shared reader returns them (all-String). Gold =
raw ÷ 100.

| Shape / family | Bronze (reader) | Expected gold | Gold | Verdict |
|---|---|---|---|---|
| district `era_5` | `school_district_cd='601'`, `mobility='9.8'` | 601 / NULL / 0.098 | 0.098 | MATCH |
| district `era_5` | `'761'`, `'21.700000000000003'` | 761 / NULL / 0.217 | 0.217 | MATCH |
| school 6-char | `sys_sch='601103'`, `school_district_cd='601'`, `school_id='103'`, `mobility='7.4'` | 601 / 0103 / 0.074 | 0.074 | MATCH |
| school 7-char | `'6011050'`, `'601'`, `'1050'`, `'9.600000000000001'` | 601 / 1050 / 0.096 | 0.096 | MATCH |
| school 10-char charter | `'7830648648'`, `'7830648'`, `'648'`, `'18.900000000000002'` | 7830648 / 0648 / 0.189 | 0.189 | MATCH |
| school 10-char charter | `'7820108108'`, `'7820108'`, `'108'`, `'180.4'` | 7820108 / 0108 / 1.804 | 1.804 | MATCH |
| school 799 (7-char) | `'7991893'`, `'799'`, `'1893'`, `'7.5'` | 799 / 1893 / 0.075 | 0.075 | MATCH |
| school 890 | `'890198'`, `'890'`, `'198'`, `'123.4'` | 890 / 0198 / 1.234 | 1.234 | MATCH |
| school 891 | `'891104'`, `'891'`, `'104'`, `'121.7'` | 891 / 0104 / 1.217 | 1.217 | MATCH |
| school 891 | `'891298'`, `'891'`, `'298'`, `'150'` | 891 / 0298 / 1.5 | 1.5 | MATCH |

2025 shape census (bronze): lengths 6 = 1,562, 7 = 688, 10 = 52 (all 782/783 charters). No
11-char 799 codes; the three 799 codes are `7991893`, `7991894`, `7991895`. 0 duplicate
`sys_sch`. The shared reader returns every 2025 `.xlsx` column as String with digit-only codes
(`'601103'`, not `'601103.0'`), so the `.xls` -> `.xlsx` format change is harmless.

### 4c Sentinel year-attribution (Risk 3): N/A, with a positive cross-check

No year is parsed from a data value; `year` comes only from the filename, and neither 2025 file
has a year column. Positive check that "2025" means 2024-25: the 2025 school `fte_count`
matched against `enrollment_by_grade` fall / `grade_level='all'` school counts:

```
enrollment year 2024 schools: joined 2278, exact equal 33,  median rel diff 0.0490
enrollment year 2025 schools: joined 2300, exact equal 564, median rel diff 0.0064
enrollment year 2026 schools: joined 2286, exact equal 30,  median rel diff 0.0469
```

The 2025 file's denominators match 2024-25 fall enrollment far better than either neighbor,
which confirms the attribution. The district-level version of this test is inconclusive
(median 4.6% vs 2.5% for 2026), because the district `fte_count` is the sum of the listed
schools, not the district's published enrollment.

### 4d Aggregate reconciliation (Risk 4): PASS, exact for 2025

District rows come from bronze (no derived aggregation; no `.mean()`/`.sum()` in the
transform). For 2025 the published counts allow an exact test instead of a feasibility screen:

```
districts churn != sum schools: 0 | fte != sum: 0 | enter != sum: 0 | exit != sum: 0   (180/180)
gold district vs pooled-from-school-counts: n= 180 max err 0.00049 rows err>0.0005: 0
2025 envelope violations: 0
school-file district codes with no district row: 55 (61 schools: 799, 890, 891 and the 782/783 charters)
```

The pooled test groups school rows by the district code *gold derives* from `sys_sch`, so it
checks the split, the ÷100 scale, and the level routing together for every district. The
bronze doc's claim ("For all 180 districts, `sch_churn` and `fte_count` equal the sums of the
district's school rows ... exactly") holds. The transform's decision not to assert a cross-level
invariant still holds too: gold carries no counts, and earlier years cannot be checked (the
approved review found residuals up to 0.23 in earlier years).

2025 formula checks on bronze: district `mobility` vs `sch_churn/fte_count×100` max |diff|
0.049; school max |diff| 0.050. The 7 school rows at exactly 0.05 are half-up rounding at the
0.1 published precision (e.g. `656491`: 86/800 = 10.75 -> `10.8`; `705108`: 124/64 = 193.75 ->
`193.8`). `sch_enter_churn + sch_exit_churn = sch_churn` on every row of both files;
`entryrate + exitrate` vs `mobility` within 0.1.

### 4e Dedup tie-break (Risk 5): N/A

No overlap years within a family. `detail_level` is part of `NATURAL_KEYS`, so school and
district rows never collide. The byte-identical 2014 pair (both SHA-256 `785e7ac5…`,
re-verified) is resolved by the signature drop, not by dedup. 2025 has one file per family and
0 duplicate keys.

### 4f Suppression semantics: PASS (no suppression exists)

The 2025 files hold no marker strings (pandas reads every rate column as Float64; the bronze
doc's statistics show 1 null in `mobility`/`entryrate`/`exitrate`, all the same row). The single
blank, `714111` (`fte_count=0`), lands as gold NULL (traced in 4a). The district 2025 file has 0
nulls in all nine columns. `suppressed_to_null: false` remains true.

## Validation Cross-Read

**5a**: `_validation.json` (timestamp `2026-10-25T12:46:57.996439+00:00`): `passed: true`,
**22 pass / 0 fail / 0 warning**. `contract_parquet_schema`: "All 27 parquet file(s) match the
contract"; `contract_quality_sql`: "All 11 contract quality checks pass"; `grain_uniqueness`:
"One row per grain tuple (['year', 'district_code', 'school_code'])"; `foreign_keys`:
"district_code -> districts: all 244 keys resolve", "school_code -> schools: all 2583 keys
resolve" (241 / 2,562 before; 2025 adds 22 school codes new versus 2024 and drops 21).
`null_rate_spikes` passes (max per-year null rate 0.0004). Contract `schema_hash` is
**`1881f49ef6adc087096645d77f71733135080b53052ab453e0d0c21d3ff4c07b`**, unchanged from the
pre-refresh contract, and `version: 1.0.0` is unchanged. Correct: no column, type, or enum
changed.

**Contract diff vs the pre-refresh snapshot**: prose year/count updates (2023-24 -> 2024-25,
four -> five blanks, 890/891 row counts, "12" -> "13" district files), the 2025 entries in the
two NULL-pinning quality checks, `example_queries` moved to 2025, `available_years` + 2025,
`year_range` 2012-2025, and the GOSA -> GOEWS attribution: `source` "Governor's Office of
Education and Workforce Strategy (GOEWS, formerly GOSA)", `source_url`
`https://goews.georgia.gov/...`, tag `gosa` -> `governor's office of education and workforce
strategy`. The attribution change comes from `SOURCE_NAME` / `SOURCE_URL` in
`src/etl/education/gosa/__init__.py` and matches the already-committed `dropout_rate_9_12`
contract (same tag line 33). Expected, as the orchestrator said.

**5b §4b masking audit**: no `_null_*` helpers, no `masked_values` in the manifest. The two
2025 edge rows (Dooly 11.0; 714/0111 blank) are preserved and documented in the column
`description` / `null_meaning`, not masked. `unit: ratio` still derives
`mobility_rate_non_negative`. PASS.

**5c §15b coverage**: 11 checks (2 derived + 9 authored). Both NULL pins were extended
consistently: `school_mobility_nulls_only_in_known_years` (`year NOT IN (2019, 2020, 2021,
2024, 2025)`) and `school_mobility_at_most_one_null_per_year` (exactly one NULL in those years,
zero elsewhere, keys listed including `714/0111`). `district_detail_180_per_year` holds for 2025
(180 rows, 180 distinct codes, code set identical to 2024). `school_detail_present_every_year`
holds (2,302). Gold has no counts, so no new cross-column invariant can be authored. The
invariants the 2025 counts would enable are listed in Judgment Call 1. PASS.

**5d v1 parity**: the skill snippet, executed verbatim:

```
DIFFERS from v1
  v1:  846e9d924ac615fb3027f514470fcff1b6ecad6b81e8821f67f0b04789178146
  now: 017d35b6478001b8dbf2e528986a1a10d35c475e40e4caa90c93ee59a22e3b74
```

**Explained (unchanged reason + the refresh).** The baseline key
`education/gosa/student_mobility_rate` is the renamed v1 `student_mobility_rates_district`
(district-only gold, 2,160 rows). Commit `38f21e24` renamed that key and deleted the school
family's separate key when the two families merged, so a byte match was structurally
impossible. The approved review documented this in full. The refresh adds two 2025 files on top.

**Regression vs the pre-refresh snapshot** (`gold_before/student_mobility_rate`):

```
snapshot hash : 8425063aff8e05432fbef90e69cf7b916a903eaf93461a24882cd6a0153dbbc6   (= approved_gold_sha256 in topic-status.yaml)
current hash  : 017d35b6478001b8dbf2e528986a1a10d35c475e40e4caa90c93ee59a22e3b74
snapshot rows: 31785 years 2012..2024 | current rows: 34267 years 2012..2025
schemas equal: True {'year': Int32, 'district_code': String, 'school_code': String, 'mobility_rate': Float64}
count mismatches: 0 / 25 year-level cells
rows only in snapshot: 0  rows only in current: 0  level changes: 0
value differences (exact, incl null flips) on year+district_code+school_code: 0
parquet files byte-identical: 25, differ: 0
```

## Cross-Era Consistency

**New era boundary 2024 -> 2025** (District Era 4 -> 5, School Era C -> D, `.xls` -> `.xlsx`):

| Year | School mean | ratio | School median | ratio | District mean | ratio | District median |
|---|---|---|---|---|---|---|---|
| 2022 | 0.2396 | 1.264 | 0.149 | 1.164 | 0.1380 | 1.094 | 0.131 |
| 2023 | 0.2130 | 0.889 | 0.146 | 0.980 | 0.1342 | 0.972 | 0.123 |
| 2024 | 0.2139 | 1.004 | 0.148 | 1.014 | 0.1349 | 1.005 | 0.125 |
| 2025 | 0.2191 | 1.024 | 0.143 | 0.966 | 0.1348 | 0.999 | 0.124 |

There is no scale break; a ÷100 or column-swap error would show as a 100x change. Per
entity: 2,279 schools present in both years correlate at r = 0.874 (median change -0.003).
District 2025/2024 ratios have a median of 0.992.

The one large district move is explained by composition, not by the transform: **Jenkins
County (682)** goes from 0.122 to **0.446** (3.66x, and the 2025 district max). Its 2012-2024
range was 0.092-0.15. In 2025 a new school, `682202` "Virtual Preparatory Academy of GA @
Jenkins" (gold 682/0202 = 1.051), reports 614 moves over an FTE of 584. The district's other
three schools are at their usual levels (0.154, 0.104, 0.125). Bronze district counts are
753 / 1688 = the sum of the four schools. It is a real source effect and needs no change.

**3c cross-year NULL sweep** (skill snippet): no FLAG / INVESTIGATE output. `mobility_rate` max
per-year null share is 0.0004. Risk 2 is ruled out for the new eras (both keep the `mobility`
column name).

**Earlier eras**: byte-identical to the approved gold (see Regression), so the approved
review's era-boundary analysis (2018 -> 2019 `_hs` rename, 2020 -> 2021 metric rename) still
applies unchanged.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | Both era transforms end in explicit selects and raise on a missing metric column. The 2025 count/rate columns are dropped by design and disclosed (limitations, notes, docstring). See Judgment Call 1. |
| Era routing correctness | PASS | New signatures `era_5_2025_components` / `era_d_2025_components` lead their lists, keyed on `sch_churn` + `fte_count` (+ `school_id` for schools). The manifest shows each 2025 file matched its new era, and dispatch is by filename infix, so a school-file superset can never hit a district signature. Without the reordering, both files would have matched Era 4 / Era C. Values would have been the same (same `mobility` source), but the manifest era would be wrong. The reorder is right. |
| New split cross-check guard | PASS | `_assert_split_matches_code_columns` uses `ne_missing` (a NULL on either side fails), zfills `school_id` to 4, and is a no-op for pre-2025 files. Logged a match on 2,302/2,302 rows; independently confirmed. |
| Filter logic logged + justified | PASS | Only the 2014 district drop; unchanged. |
| Normalization map completeness | PASS | No value maps. The `sys_sch` shape guard covers the 2025 shapes (6/7/10, 799 at 7). |
| `strict=False` casts | PASS (guarded) | The 2025 blank becomes NULL through this path, pinned by both NULL quality checks with the 2025 key. Any other cast failure would fail validation. |
| District metric cast lacks `.str.strip_chars()` | LOW (mitigated, pre-existing) | Unchanged from the approved review. The 2025 district values are clean digit strings (`'9.8'`, `'44.6'`), and `district_mobility_rate_never_null` would catch a padded cell. |
| Dedup keys + tie-break | PASS | 0 rows removed in any year (34,267 = 36,528 − 2,261). |
| Year extraction | PASS | Filename only. Confirmed against 2024-25 fall enrollment (4c). |
| §4b masking audit | PASS | No masks; the two 2025 edge rows are preserved and documented (4a). |
| Contract prose fidelity | PASS | Every 2025 claim verified (Column Coverage). |
| Quality-check coverage (§15b) | PASS | NULL pins extended; the 180/2,000-floor pins hold. |

## NEEDS_JUDGMENT

### Judgment Call 1: the 2025 rate components are published but not carried into gold

- **Severity if confirmed**: MEDIUM
- **Suspicion**: §2a criterion 2 says a key metric's `metric_component` counts "MUST stay in
  the key metric's table", and §4c says to "flag only the components the source actually
  publishes". From 2025 GOEWS publishes both parts of `mobility_rate`: `sch_churn` (numerator)
  and `fte_count` (denominator). It also publishes their partition (`sch_enter_churn` +
  `sch_exit_churn` = `sch_churn`, 0 exceptions) and the same-event rates `entryrate` /
  `exitrate`. By the letter of the standards, gold omits published components. The structure
  doc's own Measure-Family Assessment classifies all six as members of the one family.
- **Evidence available**:
  - Components are exact. `mobility` = `sch_churn/fte_count×100` to the 0.1 publication
    precision on every row of both files (half-up ties only). District counts equal the sums of
    their schools' counts for 180/180 districts. Gold district rates are reproduced by pooling
    within 0.00049.
  - The deferral is disclosed. Contract `limitations` says "this table carries the rate only, so
    it has no counts to pool rates across schools or districts"; a contract note, the transform
    docstring, and the structure doc's ETL Considerations say the same.
  - **The serving cost of adding them now is real, and worse than the gap.** Verified in
    `src/datatalk/analysis/`:
    `catalog.model_family` dispatches `unit: ratio` + both components to
    `FAMILY_POISSON_RATE`. The trend path then counts only years with non-NULL counts and
    returns `unavailable` "fewer than three years have published counts" (`MIN_TREND_YEARS =
    3`). Today the topic gets a 14-year WLS trend. `_pick_comparison_year` honors a requested
    year, so a 2012-2024 comparison would also become `unavailable`. And
    `stats.compare_poisson_rate` / `trend_poisson_rate` default to `per=100_000`, so mobility
    0.214 would be reported as about 21,400 per 100,000 (the catalog's own "SCALE CAVEAT"). No
    other `unit: ratio` key metric carries components today (`enrollment_demographic_shares`
    has none), so this topic would be the first to hit it. Adding only the denominator keeps
    WLS, but weights 2025 by FTE and earlier years at 1.0. That splices an FTE-weighted mean
    onto unweighted means and creates an artificial break in the trend at 2025.
  - Cost of the deferral: tiny bases are invisible in gold. Dooly County Prep 11.0 over FTE 1,
    `781/0207` 4.5 over FTE 4, and `699/0207` 1.5 over FTE 4 are indistinguishable from
    large-school rates. Only Dooly is named in the contract.
- **Why uncertain**: this is a schema and serving-policy choice, not a data error. The 2025
  rates in gold are exact. The standards rule exists to feed the count-weighted models, and with
  one year of counts those models get worse, not better. Coverage that differs by era is also a
  §2a coverage-test signal, but here it is a publication-era difference within one event, not a
  second family.
- **Location**: `STANDARD_COLUMNS` / `TARGET_TYPES` / `_transform_district_era` /
  `_transform_school_era` / the column list and `quality_checks` in
  `_emit_contract_and_readme()` in
  `src/etl/education/gosa/student_mobility_rate/transform.py`; serving side
  `src/datatalk/analysis/catalog.py` (`model_family`) and `engine.py` (trend / comparison
  paths).
- **If confirmed, suggested fix**: my recommendation is (a); (b) is the exact proposal if Shane
  wants the components now.
  - (a) **Keep the deferral (current gold, contract 1.0.0).** Revisit when GOEWS has published
    components for 3+ years (the trend minimum), or after the analysis engine (i) falls back to
    the rate-only WLS family for years whose components are NULL and (ii) threads `per=1` for
    `unit: ratio`. Optional prose-only interim, outside `schema_hash`: extend the
    `mobility_rate` description with one sentence: "A few small sites rest on tiny fall FTE
    counts in 2025 (Dooly County Prep Academy 1, George W. Hartmann Center 4, Good Shepherd
    Therapeutic Center 4), so their rates (11.0, 4.5, 1.5) are a handful of moves."
  - (b) **Add them (contract 1.0.0 -> 1.1.0, additive).** Five metric columns after
    `mobility_rate`, all Int64 / Float64, NULL for 2012-2024 with `null_meaning` "Not published
    before 2024-25 (year 2025)":
    `num_moves` <- `sch_churn` (`unit: count`, `metric_component: numerator`);
    `fte_enrollment` <- `fte_count` (`unit: count`, `metric_component: denominator`; the name
    reuses `per_pupil_expenditure`'s FTE denominator, and `*_count` is forbidden by §16);
    `num_entries` <- `sch_enter_churn`, `num_withdrawals` <- `sch_exit_churn` (`unit: count`);
    `entry_rate` <- `entryrate`/100, `exit_rate` <- `exitrate`/100 (`unit: ratio`). New quality
    checks: `num_entries + num_withdrawals = num_moves`; the five columns NULL iff
    `year < 2025`; `ABS(mobility_rate - num_moves / fte_enrollment) <= 0.0005` where
    `fte_enrollment > 0`; `fte_enrollment = 0` iff `mobility_rate IS NULL` in 2025; and
    (optionally) district `num_moves` / `fte_enrollment` = the sum of that district's school
    rows in 2025 (true 180/180). Expect the 3c sweep and a reviewer to see the five columns as
    "NULL only in 2012-2024", and document it. Ship (b) only together with the two engine changes
    above. Otherwise Data Talk loses its trend and every pre-2025 comparison for this topic and
    quotes mobility per 100,000.

## Notes

- **Preconditions**: all six artifacts exist. **FRESH**: transform mtime
  `2026-10-25T04:42:01Z` < manifest `generated_at 2026-10-25T12:44:52Z` < validation
  `2026-10-25T12:46:57Z`. `passed: true`. `read_loss` absent (0 events).
- **Bronze integrity**: `uv run python scripts/check_bronze_freshness.py education gosa
  student_mobility_rate` -> `PASS: all 28 bronze file checksums match; no unanalyzed files`.
  `shasum -a 256` of the new files: district 2025 `f7ccaf2c…f66f439`, school 2025
  `e7c134d8…e687f8d`, matching the structure doc's checksum table.
- **Contract identity**: `schema_hash 1881f49e…c07b` (unchanged), `version 1.0.0`,
  `key_metric: mobility_rate` (`unit: ratio`, no `metric_component`), grain `(year,
  district_code, school_code)`, `available_years` 2012-2025, `year_gaps: []` (the 2014 gap is
  detail-level only).
- **`scripts/check_contracts.py`**: confirmed an environment problem, not this topic's. The run
  reported `Fast checks: 107 fact contracts + 6 dimension contracts | lint+type-guard FAIL` with
  113 `LINT FAILED` lines, each saying `data.apiVersion must be one of ['v3.1.0', ...,
  'v2.2.0']`. The installed datacontract-cli predates v3.2.0, and the pre-refresh contract
  already declared `apiVersion: v3.2.0`.
- **Prior judgment calls** (approved review, 2026-09-03: the 2020 Eagle's Landing 115.0 and the
  2021 Mitchell County envelope): the 2025 files do not touch them. Eagle's Landing is absent
  from bronze 2022-2025, and those rows are byte-identical. Not re-raised.
- **Minor prose observations (not fixes; no bronze contradiction)**: (1) Present-tense methodology
  sentences still name GOSA ("GOSA computes it as a churn rate", "two independent GOSA
  downloads"). The domain rule (`src/etl/education/CLAUDE.md`) asks for GOEWS in present-tense
  prose. (2) The `limitations` sentence "school rows are NOT guaranteed to reconcile with their
  district row" is still true, but in 2025 they do reconcile exactly as a pooled rate. One
  clause could say so. (3) The `purpose` opens "Mobility is the share of students enrolled at
  any point ... but not for the full year" before saying it counts moves. The 2025 counts show
  it is moves over fall FTE (Dooly: 11 entries for 1 student), so "share of students" alone
  would mislead if quoted out of context.
- **Out of scope (dimension, not this topic)**: the schools dimension names 682/0202 "Virtual
  Preparatory Academy Of Ga A", a 35-character cut. The 2025 mobility bronze has the full
  "Virtual Preparatory Academy of GA @ Jenkins". The truncation repair cannot fix it, because
  the cut form is not a prefix of the full one ("A" vs "@"). The fact rows are unaffected
  (names are not stored).
- **Scratch evidence** (scripts + outputs):
  `<scratchpad>/smr_review/`
  (`reconstruct.py`, `regression.py`, `checks_2025.py`, `traces_2025.py`, `year_attr.py`,
  `continuity.py`, `jenkins.py`, `hashes.py`, `check_contracts.log`).

# Data Review: postsecondary_c11

**Date**: 2026-10-25
**Reviewer**: Claude (automated data review)
**Status**: NEEDS_JUDGMENT

## Summary

Refresh review for the new bronze file `postsecondary_c_11_report_2025.csv` (GOEWS,
formerly GOSA; `REPORTING_YEAR` 2025, `SCHOOL_YEAR` 2023 → gold `year=2023`). The new
partition is a faithful projection of bronze: an independent stdlib-`csv`
reconstruction of the 2025 file reproduces all 9,114 gold keys for 2023 with
**0 keys on either side only and 0 cell mismatches**, and its 9,004 `TFS` cells land
as exactly 9,004 NULLs. The 2010-2022 partitions are untouched: all 39 pre-refresh
parquet files are **byte-identical**, and current gold minus `year=2023` hashes to the
approved baseline `20fcf70a…` exactly. Every new limitation claim checks out against
bronze (the four missing state charters and their 502 graduates, the state total that
leaves them out, the FRL shares 38.1% / 26.2% / 37.0%, the 49.4-53.7% suppression
range), and neither sibling known issue (dropped single-charter district rows, charters
keyed under 782/783) occurs in this file. Contract `version` stays 1.0.0 and
`schema_hash` is unchanged. v1 parity: **DIFFERS, explained**: the 2026-06-24 column
rename (`graduate_count` → `num_graduates`), plus the new 2023 partition. There are **no
Required Fixes**. The status is NEEDS_JUDGMENT only because two LOW judgment calls from
the 2026-09-03 review are still open; the refresh did not cause them, and 2023 adds no
new instances.

## Manifest Verification

### Categorical map table

| column | map entries | bronze values seen | gold values | unmapped | status |
|---|---|---|---|---|---|
| `demographic` | 20 | 27 (14 Excel labels + 14 CSV tokens, `LEP` shared) | 14 | 0 | **PASS** |

**2a Completeness.** The 2025 file adds no new group token. Its header is
byte-identical to the 2024 file's (`diff` of the two header lines: `HEADERS
IDENTICAL`), and the manifest's 2025 `bronze_columns` lists exactly the 7
identifiers plus the 28 metric columns `TOTAL_HS_GRADS` … `PACIFIC_IN_COLLEGE`.
`_csv_group_pairs` would warn on any extra column, and the run log shows no
warning. All 27 documented labels (14 Excel, 14 CSV, `LEP` shared) appear in
`bronze_values_seen`, which is unchanged from the pre-refresh manifest.

**2b Correctness: every map entry verified semantically (20/20).**

| # | bronze key | gold value | correct? |
|---|---|---|---|
| 1 | `TOTAL ALL` | `all` | ✅ unfiltered cohort total |
| 2 | `TOTAL` (Era 4) | `all` | ✅ same group in CSV form (`TOTAL_HS_GRADS` / `TOTAL_ENROLLED_IN_COLLEGE`) |
| 3 | `MALE` | `male` | ✅ |
| 4 | `FEMALE` | `female` | ✅ |
| 5 | `FREE REDUCED LUNCH` | `economically_disadvantaged` | ✅ FRL is the economic-status subgroup |
| 6 | `FRL` (Era 4) | `economically_disadvantaged` | ✅ doc: "`FRL` maps to `Free Reduced Lunch`" |
| 7 | `MIGRANT` | `migrant` | ✅ |
| 8 | `LEP` | `english_learners` | ✅ Limited English Proficiency = EL subgroup |
| 9 | `DISABILITY` | `students_with_disabilities` | ✅ |
| 10 | `SWD` (Era 4) | `students_with_disabilities` | ✅ doc: "`SWD` maps to `Disability`" |
| 11 | `HISPANIC` | `hispanic` | ✅ |
| 12 | `TWO OR MORE RACE(S)` | `multiracial` | ✅ |
| 13 | `TWOORMORE` (Era 4) | `multiracial` | ✅ |
| 14 | `AMERICAN INDIAN OR ALASKAN NATIVE` | `native_american` | ✅ |
| 15 | `NATIVE` (Era 4) | `native_american` | ✅ AI/AN, not Native Hawaiian (that is `PACIFIC`) |
| 16 | `ASIAN` | `asian` | ✅ Asian-only (split convention, see 2e) |
| 17 | `BLACK` | `black` | ✅ |
| 18 | `WHITE` | `white` | ✅ |
| 19 | `PACIFIC ISLANDER` | `pacific_islander` | ✅ |
| 20 | `PACIFIC` (Era 4) | `pacific_islander` | ✅ |

The 2025 file was also checked in place: the 2023 traces below run every one of the
14 CSV tokens through to gold, e.g. state `SWD=(12321,4497)` →
`students_with_disabilities (12321, 4497)`, `TWOORMORE=(4048,2601)` →
`multiracial`, `NATIVE=(233,140)` → `native_american`, `PACIFIC=(144,86)` →
`pacific_islander`.

**2c Contract cross-check.** `gold_values_produced` (14 values) equals the contract
`enum` (14 values). The validator reports "demographic -> demographics: all 14 keys
resolve". The contract `value_coverage` now shows `last_year: 2023` for all 14
values, and `pacific_islander` keeps `first_year: 2011`.

**2d Unmapped.** `unmapped_count: 0`, `unmapped_values: []`.

### 2e Asian / Pacific Islander conflation (Risk 1): **PASS, split convention**

Script output (verbatim):

```
Race buckets present: ['asian', 'black', 'hispanic', 'multiracial', 'native_american', 'pacific_islander', 'white']
SPLIT: separate pacific_islander bucket -> bare Asian is Asian-only;
math test not applicable (a ratio of 1.0 here just means the buckets
are exhaustive, e.g. via a race_unknown bucket).
```

The 2025 file publishes `PACIFIC_HS_GRADS` / `PACIFIC_IN_COLLEGE` as its own group
(state row `"144","86"`), and at state level the seven race buckets sum exactly to
`all` for both metrics in 2023: 18943+4048+233+5926+41185+44586+144 = **115,065**,
and 10040+2601+140+5337+25291+30610+86 = **74,105** (gold residue `race_dg 0`,
`race_de 0`). Earlier years are unchanged (2010 −957 with no PI bucket, 2019 −8,
2021 −1, 0 elsewhere). The 2010 question is carried forward as Judgment Call 2.

### 2f Demographic mutual exclusivity (Risk 6): **PASS, single convention**

There is no `asian_pacific_islander` rollup key in `gold_values_produced`. The gender
partition is exact at state level in all 14 years, 2023 included (`mf_dg 0`,
`mf_de 0`: 56,569 + 58,496 = 115,065 and 32,305 + 41,800 = 74,105).

### 3a/3b Row-count reconciliation

`total_bronze` 8,807 (was 8,156; +651), `total_gold` 122,710 (was 113,596; +9,114),
`total_filtered` 0. The parquet rows read back total **122,710**, which equals
`total_gold`.

| year | bronze rows | groups | bronze × groups | gold rows | expansion | verdict |
|---|---|---|---|---|---|---|
| 2010 | 588 | 13 | 7,644 | 7,644 | 13.0 | exact (unchanged) |
| 2011-2022 | 592 … 659 | 14 | — | 8,288 … 9,226 | 14.0 | exact (byte-identical to pre-refresh) |
| **2023** | **651** | **14** | **9,114** | **9,114** | **14.0** | **exact** |

The 2023 split by level, from the independent reconstruction and from gold: states
**14** (1 × 14), districts **2,646** (189 × 14), schools **6,454** (461 × 14). This
matches the structure doc's per-file row "2025.csv | 651 | 1 | 189 | 461 | 2023".
Dedup dropped nothing (the expansion is exact), and bronze has `duplicate (district,
school) pairs: NONE`.

**Regression of 2010-2022 against the pre-refresh snapshot** (verbatim):

```
file byte identity: 39 identical, 0 differ (old files: 39)
files only in new: ['year=2023/districts.parquet', 'year=2023/schools.parquet', 'year=2023/states.parquet']
year/level cells where old != new (excluding 2023): shape: (0, 4)
joined rows 113596 old 113596 new<=2022 113596
num_graduates mismatches on natural key: 0
num_enrolled_in_college mismatches on natural key: 0
totals: old 113596 new 122710 new-old 9114
pre-refresh snapshot hash: 20fcf70a53fdc991cf00169a68adeddf49634104194da41d963e25ae4fff0fce
current gold minus year=2023: 20fcf70a53fdc991cf00169a68adeddf49634104194da41d963e25ae4fff0fce
```

The second hash is computed with `approve_topic._hash_paths` over all parquet except
`year=2023`. It equals `approved_gold_sha256` in `topic-status.yaml`, so the approved
cohorts are bit-for-bit what was approved. The transform agent's "byte-identical"
claim is confirmed.

## Column Coverage

| Bronze column (2025 CSV) | Doc role | Gold column | Verdict |
|---|---|---|---|
| `#RPT_NAME` | not_in_gold | — | **CORRECTLY EXCLUDED**: guarded constant; the 2025 file has one value, `'C11 Report Metrics': 651` |
| `REPORTING_YEAR` | not_in_gold | — | **CORRECTLY EXCLUDED**: `'2025': 651`, equal to the filename year (cross-check enforced) |
| `SCHOOL_YEAR` | fact_key | `year` | **MAPPED**: `'2023': 651`; gold partition `year=2023`, filename 2025 = 2023 + 2 |
| `SCHOOL_DISTRCT_CD` | fact_key | `district_code` | **MAPPED**: 2023 code lengths `[(None, 14), (3, 8848), (7, 252)]`. All 9 state charters keep 7 digits (`7820120`, `7820412`, `7820613`, `7820616`, `7820618`, `7830623`, `7830626`, `7830630`, `7830634`) |
| `SCHOOL_DSTRCT_NM` | dimension_attribute | — | **CORRECTLY EXCLUDED** |
| `INSTN_NUMBER` | fact_key | `school_code` | **MAPPED**: already 4-digit strings; `ALL` → NULL |
| `INSTN_NAME` | dimension_attribute | — | **CORRECTLY EXCLUDED** |
| `{GROUP}_HS_GRADS` (14) | fact_metric | `num_graduates` | **MAPPED** |
| `{GROUP}_IN_COLLEGE` / `TOTAL_ENROLLED_IN_COLLEGE` (14) | fact_metric | `num_enrolled_in_college` | **MAPPED** (key metric) |
| group token in column prefix | fact_key | `demographic` | **MAPPED** (2b) |

No fabrication and no silent drops. The 2023 FK keys all resolve ("district_code ->
districts: all 199 keys resolve", "school_code -> schools: all 571 keys resolve").
That is 565 composite school keys up to 2022 plus 6 that are new to the topic in
2023: 607-0300, 609-0392, 658-0704, 660-1323, 660-1325 and 667-1820. All six are in the
schools dimension (e.g. `('658', '0704', 'East Forsyth High School')`).

### Contract prose fidelity (contradictions only)

The changed served text was audited against `bronze-data-structure.md` and against
bronze directly. **No contradiction found.**

| Claim (contract) | Bronze evidence | Verdict |
|---|---|---|
| `purpose`: "cohorts 2010-2023 (published 2012-2025)" | 14 files; the 2025 file has `SCHOOL_YEAR` 2023 | ✅ |
| `limitations` / `num_graduates`: "blanks 49.4-53.7% of metric cells per file" | Per-file TFS share from bronze, lowest to highest: **49.40%** (2025.csv, 9,004/18,228) … **53.74%** (2016.xlsx, 9,299/17,304); the full table is under Cross-Era Consistency | ✅ |
| "economically_disadvantaged falls from 50% … (cohort 2019) to 26% (cohort 2022) … rebounds to 37% in cohort 2023 while the total graduate count rises only 0.8%" | State `FRL_HS_GRADS` / `TOTAL_HS_GRADS`: 2021.xlsx 56454/112935 = **50.0%**; 2023.csv 42216/110804 = **38.1%**; 2024.csv 29931/114148 = **26.2%**; 2025.csv 42601/115065 = **37.0%**; total 114,148 → 115,065 = **+0.8%** | ✅ |
| "omits four single-school state charters that reported for 2022 (7820108 …, 7830210 …, 7830103 …, 7830310 …; 502 graduates combined in the 2022 cohort)" | 2024.csv: `7820108 … grads=433`, `7830210 … grads=42`, `7830103 … grads=16`, `7830310 … grads=11` (sum **502**); each has exactly `district rows=1 school rows=1` | ✅ |
| "the source file has no district or school rows for them" | 2025.csv: `7820108: 0 rows`, `7830210: 0 rows`, `7830103: 0 rows`, `7830310: 0 rows`. A name search (`Mountain Education`, `Pataula`, `Statesboro STEAM`, `Fulton Leadership`) also finds nothing, so they were not re-keyed | ✅ |
| "its state total leaves their graduates out too" | 2025.csv `TOTAL_HS_GRADS`: state = 115065, sum of published district rows = 115058, gap = **7**, one TFS district (`7830634`, < 10). If the four (329 four-year graduates in the 2022-23 grad-rate file) were included, the gap would be ≥ 329 | ✅ |
| "They still appear in other 2024-25 GOEWS reports" | `graduation_rate_4_year_cohort_2025.csv` (`LONG_SCHOOL_YEAR` "2024-25") has `"7820108","State Charter Schools- Mountain Education Center School"…`; 122 matching lines. `high_school_completers_2025.csv` has 162 | ✅ (see Notes: the 2025 C12 and HOPE files omit them too) |
| quality-check text "exact in 2011-2018, 2020, 2022 and 2023" and the male + female note "every cohort year 2010-2023" | 2023 state residues 0 / 0 (2e, 2f) | ✅ |

## Value-Level Spot Checks

### Whole-partition reconstruction for 2023 (strongest single check)

This is an independent reconstruction of the 2025 file using stdlib `csv.DictReader`,
an own 14-token map, and own `ALL` → NULL and `rjust` padding rules. It does not use
the shared reader or alias map. It was joined NULL-safely to `year=2023` gold
(verbatim):

```
bronze data rows: 651
SCHOOL_YEAR values: Counter({'2023': 651})
REPORTING_YEAR values: Counter({'2025': 651})
#RPT_NAME values: Counter({'C11 Report Metrics': 651})
TFS cells: 9004 of 18228 = 49.3965%
non-numeric non-TFS metric values: NONE
published values < 10: 0
duplicate (district, school) pairs: NONE
recon rows: 9114 [('districts', 2646), ('schools', 6454), ('states', 14)]
gold rows: 9114 [('districts', 2646), ('schools', 6454), ('states', 14)]
gold year values: [2023]
keys only in bronze recon: 0 keys only in gold: 0
cell mismatches: 0
gold NULL cells: 9004 recon NULL cells: 9004
```

### 4a Extreme-row traces

| # | gold row | gold value | bronze (2025.csv) | verdict |
|---|---|---|---|---|
| **NEW GLOBAL MAX `num_graduates`** | `year=2023, district=NULL, school=NULL, all` | 115,065 / 74,105 | `"C11 Report Metrics","2025","2023","ALL","All Systems","ALL","All Schools","115065","74105",…` | **MATCH** (the sentinels become NULL; year comes from `SCHOOL_YEAR`, not the 2025 filename). This supersedes the 2022 max of 114,148 |
| GLOBAL MAX `num_enrolled_in_college` | `year=2018, state, all` | 74,876 | unchanged 2020.xlsx state row (byte-identical partition) | **MATCH** (2023's 74,105 is below it) |
| 2023 school MAX (both metrics) | `667/0182, all` | 824 / 718 | `667/0182 'Gwinnett County' / 'Brookwood High School'`, `TOTAL=(824,718)` | **MATCH**; equals the doc's "max 824" / "max 718" |
| 2023 MIN `num_graduates` = 10 (101 rows) | `604/NULL, male` → (10, NULL) | 10 / NULL | `604/ALL 'Baker County'`, `MALE=(10,TFS)` | **MATCH** |
| 2023 MIN school `num_graduates` | `608/0114, asian` → (10, NULL) | 10 / NULL | `608/0114 'Cass High School'`, `ASIAN=(10,TFS)` | **MATCH** |
| 2023 MIN `num_enrolled_in_college` = 10 (89 rows) | `607/3052, students_with_disabilities` → (44, 10) | 44 / 10 | `607/3052 'Winder-Barrow High School'`, `SWD=(44,10)` | **MATCH** |

The per-year minimum is 10 for both metrics in 2023 (manifest `metric_stats`
`min_val: 10.0`). That is the publisher's floor, and bronze has `published values < 10:
0`.

### 4b Ordinary traces for 2023, all 14 demographics each

Each line below is bronze `(HS_GRADS, IN_COLLEGE)` → gold `(num_graduates,
num_enrolled_in_college)`. Every one of the 12 entities compared **14/14 match**.

| entity | kind | representative cells (bronze → gold) | verdict |
|---|---|---|---|
| `ALL/ALL` state | state | `FRL=(42601,22563)` → `economically_disadvantaged (42601, 22563)`; `MIGRANT=(214,93)` → `migrant (214, 93)`; `PACIFIC=(144,86)` → `pacific_islander (144, 86)` | 14/14 |
| `660/ALL` Fulton County | district | `TOTAL=(6858,5196)` → `all (6858, 5196)`; `MIGRANT=(TFS,TFS)` → `(None, None)`; `ASIAN=(918,875)` → `asian (918, 875)` | 14/14 |
| `660/0205` Alpharetta HS | school | `TOTAL=(543,486)`; `LEP=(TFS,TFS)` → `english_learners (None, None)`; `TWOORMORE=(20,20)` → `multiracial (20, 20)` | 14/14 |
| `7820120/ALL` Georgia Cyber Academy | 7-digit charter, district | `TOTAL=(470,257)` → `all (470, 257)`; `SWD=(77,24)` → `students_with_disabilities (77, 24)` | 14/14 |
| `7820120/0120` Georgia Cyber Academy (Virtual) | 7-digit charter, school | identical to its district row (single school), e.g. `BLACK=(191,114)` → `black (191, 114)` | 14/14 |
| `7830634/0634` Georgia Fugees Academy | fully suppressed charter | all 28 cells `TFS` → all 28 gold cells NULL | 14/14 |
| `601/0103` Appling County HS | school, mixed TFS | `MIGRANT=(11,TFS)` → `migrant (11, None)`; `SWD=(12,TFS)` → `(12, None)` | 14/14 |
| `604/ALL` Baker County | district, `all` enrolled suppressed | `TOTAL=(17,TFS)` → `all (17, None)`; `BLACK=(14,TFS)` → `black (14, None)` | 14/14 |
| `607/3052` Winder-Barrow HS | school | `LEP=(18,TFS)` → `(18, None)`; `HISPANIC=(109,56)` → `hispanic (109, 56)` | 14/14 |
| `608/0114` Cass HS | school | `TWOORMORE=(21,10)` → `multiracial (21, 10)` | 14/14 |
| `628/0606` iGrad Virtual Academy | school | `MALE=(23,TFS)` → `male (23, None)`; `WHITE=(51,19)` → `white (51, 19)` | 14/14 |
| `667/0182` Brookwood HS | school (max) | `LEP=(15,10)` → `english_learners (15, 10)` | 14/14 |

The earlier eras were not re-traced: their gold is byte-identical to the approved,
previously traced partitions (regression above). The 2026-09-03 review's
per-era traces and its whole-topic reconstruction (0 mismatches over 227,192 cells) still
apply to them unchanged.

### 4c Sentinel year-attribution (Risk 3): **PASS**

`grep -nE '20[0-2][0-9]|FY[0-2][0-9]' transform.py` returns only docstring text and
era-name literals (`"era_4_2023_2025_csv"`, …). No year is parsed out of a data
string. For the new file, `SCHOOL_YEAR` is `'2023': 651`, `REPORTING_YEAR` is
`'2025': 651`, and gold writes only `year=2023` (`gold year values: [2023]`). It is
neither the filename year 2025 nor the download-page label "2024-25". The run log
confirms the routing: `Processing postsecondary_c_11_report_2025.csv as
era_4_2023_2025_csv (cohort year 2023, 651 rows x 14 groups)`.

### 4d Aggregate feasibility screen (Risk 4), 2023

Aggregates come from bronze; the transform derives none (no `.mean()`, no rollup
`group_by().sum()`). Screen results for 2023 (verbatim):

```
num_graduates: district<max_child=0 district<visible_sum=0 fully-visible eq=1169/1169 suppressed-parent-with-published-child=0
  district rows with no school rows: []
num_enrolled_in_college: district<max_child=0 district<visible_sum=0 fully-visible eq=914/914 suppressed-parent-with-published-child=0
  district rows with no school rows: []
```

The 2023 hierarchy is **exact**. Every fully visible district group equals the sum of
its schools, and no parent sits below a child. State versus district rows: every
2023 gap is non-negative and covered by suppressed district cells (e.g. `('all',
115065, 115058, 7, 1)`, `('pacific_islander', 144, 20, 124, 187)`). The pre-existing
off-by-one artifacts in 2014/2016/2018/2019/2021 are unchanged (Judgment Call 1).

**Sibling known issues: both absent in this file** (verbatim):

```
== Sibling known issue A: district code with school rows but no district ALL row ==
  2024: codes with school rows but no district row: NONE; district rows with no school rows: NONE
  2025: codes with school rows but no district row: NONE; district rows with no school rows: NONE
== Sibling known issue B: 3-digit parent codes 782/783 ==
  2024: NONE
  2025: NONE
```

All 9 state charters in the 2025 file carry both an `ALL` district row and their
school row, e.g. `7830623 0623 … grads=114 enr=97` and `7830623 ALL … grads=114
enr=97`.

**Four charters missing: verified** (verbatim excerpt):

```
State charters per file
  2024: 13 -> ['7820108', '7820120', '7820412', '7820613', '7820616', '7820618', '7830103', '7830210', '7830310', '7830623', '7830626', '7830630', '7830634']
  2025: 9 -> ['7820120', '7820412', '7820613', '7820616', '7820618', '7830623', '7830626', '7830630', '7830634']
gold 2022 four-charter district grads sum: 502
gold 2023 rows for the four: 0
```

The 2022-23 four-year graduation-rate file (`graduation_rate_4_year_cohort_2023.csv`,
`LONG_SCHOOL_YEAR` "2022-23") gives them `247`, `43`, `19` and `20` graduates
(Mountain Education, Pataula, Statesboro STEAM, Fulton Leadership), as the structure
doc says. Gold has 2012-2022 rows for these codes and none for 2023, which is exactly
what bronze publishes.

### 4e Dedup tie-break (Risk 5): **N/A**

There are 14 files for 14 distinct cohort years (2010…2023), so no year overlaps. The
2025 file has no duplicate `(district, school)` pair, and gold = bronze × 14 exactly.

### 4f Suppression semantics: **PASS (exact)**

`TFS` is the only non-numeric metric value in the 2025 file (`non-numeric non-TFS
metric values: NONE`), and **9,004 TFS = 9,004 gold NULLs**. Per-metric suppression
is preserved: `601/0103 MIGRANT=(11,TFS)` → `(11, None)`, and `604/ALL
TOTAL=(17,TFS)` → `all (17, None)`. A fully suppressed school (`7830634/0634`, all
`TFS`) becomes 14 rows of `(None, None)`. The rows are kept, not dropped. The state
row has no `TFS` (all 28 cells published).

## Validation Cross-Read

**5a.** `_validation.json` (timestamp `2026-10-25T14:14:57.540577+00:00`):
`"passed": true`, **24 pass / 0 fail / 0 warning**. `contract_parquet_schema`
"All 42 parquet file(s) match the contract" (14 years × 3 levels).
`contract_quality_sql` "All 12 contract quality checks pass". `grain_uniqueness`
"One row per grain tuple (['year', 'district_code', 'school_code', 'demographic'])".
`foreign_keys`: districts 199, schools 571, demographics 14, all resolving.
`null_rate_spikes` passes. Contract `schema_hash`:
**`fefe20f103fc68dec4568063837984ab90785e1fe39416526a59b20e4bc02d7e`**, identical
to the pre-refresh contract. `version: 1.0.0` is unchanged. The contract diff against
the pre-refresh copy contains only prose, the year range, example queries,
`value_coverage` / `total_row_years` / `available_years`, and the GOEWS
source/tag change (shared, from `gosa/__init__.py`).

**5b §4b masking audit: N/A, correctly.** There is no `_null_*` helper (the grep hits
only docstring text and `check_null_rate_spikes`), and the manifest has no
`masked_values` section. The 2025 file has no impossible value (`published values <
10: 0`, no non-integer residue), so the `strict=False` cast nulled nothing beyond
`TFS`.

**5c §15b coverage judgment.** The 12 checks (4 auto-derived, 8 authored) cover
the real invariants, and the 2025 file satisfies all of them in bronze, not just in
gold: enrolled ≤ graduates, graduates `TFS` ⇒ enrolled `TFS`, the ≥ 10 floor, the
unsuppressed state row, and the exact gender and race partitions. The one unauthored
invariant (the geography hierarchy) still cannot be a `mustBe: 0` check because of the
10 bronze off-by-one cases in 2014-2021. It holds exactly in 2023 (Judgment Call 1).

**5d v1 parity (verbatim script output):**

```
key in baseline: True ['education/gosa/postsecondary_c11']
DIFFERS from v1
  v1:  96225bc5ca34243c880dc40a7366b6b9ed4862ba2015c3ff8bfb6e8eab312657
  now: 8b109a9dd5952938ecd1d654bae6c01832acdf8f71ead0da1ee98394324ac7c4
```

**DIFFERS, fully explained.** There are two causes, and neither is a regression:
(1) As established in the 2026-09-03 review, v1's gold (`96225bc5…`, topic id
`postsecondary_c11_report`) named the first metric `graduate_count`. Commit
`38f21e24` (2026-06-24) renamed it `num_graduates` and moved `detail_level`, which
produced the approved hash `20fcf70a…` over the same 113,596 rows. (2) This refresh
adds the `year=2023` partition. Current gold minus that partition hashes to
`20fcf70a…` exactly, so nothing else changed. The new overall hash `8b109a9d…` is
expected to differ from the approved baseline until the topic is re-approved.

## Cross-Era Consistency

**Overlap years:** none.

**Era routing:** the 2025 file routes to `era_4_2023_2025_csv` (14 groups),
continuing Era 4. Its header is identical to the 2024 CSV's, so there is no era
boundary at 2022 → 2023.

**Cross-year NULL sweep (3c, Risk 2):** `no flags`. Per-year NULL rates:
`num_graduates` 0.518 … 0.47 → **0.45** (2023), `num_enrolled_in_college` 0.552 …
0.558 → **0.538** (2023). 2023 is the lowest year but within the band, with no
era-localized spike.

**Suppression share per file, from bronze (verifies the 49.4-53.7% prose):**

```
file                                   cohort    TFS  cells   share  state: all  frl  frl%  lep%  swd%  all_enr
postsecondary_c_11_report_2012.xlsx      2010   8174  15288  53.47%  89284 17806 19.9% 0.4% 1.3% 67479
postsecondary_c_11_report_2013.xlsx      2011   8774  16576  52.93%  88017 36019 40.9% 1.4% 4.9% 64893 (-1.4% vs prior)
postsecondary_c_11_report_2014.xlsx      2012   9134  17024  53.65%  88004 37247 42.3% 1.2% 5.3% 65326 (-0.0% vs prior)
postsecondary_c_11_report_2015.xlsx      2013   9128  17136  53.27%  90283 40107 44.4% 1.2% 5.1% 64182 (+2.6% vs prior)
postsecondary_c_11_report_2016.xlsx      2014   9299  17304  53.74%  90576 34965 38.6% 1.1% 5.4% 66579 (+0.3% vs prior)
postsecondary_c_11_report_2017.xlsx      2015   8986  17584  51.10%  101327 49615 49.0% 1.4% 7.8% 70279 (+11.9% vs prior)
postsecondary_c_11_report_2018.xlsx      2016   8876  17528  50.64%  103947 52007 50.0% 1.4% 8.0% 71095 (+2.6% vs prior)
postsecondary_c_11_report_2019.xlsx      2017   8983  17752  50.60%  106934 53396 49.9% 1.7% 8.3% 72472 (+2.9% vs prior)
postsecondary_c_11_report_2020.xlsx      2018   9162  18032  50.81%  111296 55927 50.3% 1.3% 8.6% 74876 (+4.1% vs prior)
postsecondary_c_11_report_2021.xlsx      2019   9076  18088  50.18%  112935 56454 50.0% 1.9% 8.9% 74413 (+1.5% vs prior)
postsecondary_c_11_report_2022.xlsx      2020   9347  18172  51.44%  113181 40081 35.4% 2.5% 9.6% 71463 (+0.2% vs prior)
postsecondary_c_11_report_2023.csv       2021   9317  18256  51.04%  110804 42216 38.1% 2.6% 9.7% 71791 (-2.1% vs prior)
postsecondary_c_11_report_2024.csv       2022   9482  18452  51.39%  114148 29931 26.2% 3.0% 10.5% 72156 (+3.0% vs prior)
postsecondary_c_11_report_2025.csv       2023   9004  18228  49.40%  115065 42601 37.0% 3.1% 10.7% 74105 (+0.8% vs prior)
```

**Year-over-year continuity (3d).** State `all` 2022 → 2023: graduates ×1.008,
enrolled ×1.027. School-row means ×1.011 and ×1.017. The derived state college-going
rate is 0.632 (2022) → **0.644** (2023). There is no ≥ 10× jump and no reverting
1.5-2× level shift in the totals. The one large 2022 → 2023 subgroup move is
`economically_disadvantaged` ×1.423 (29,931 → 42,601). It reverses the ×0.709 drop of
2021 → 2022. Both are bronze-published, and the contract now documents them. The
mechanism is visible in the district rows: districts with ≥ 100 graduates whose FRL
count is suppressed (< 10), i.e. that reported almost no FRL graduates, number 1 in
2019, 31 in 2020, 6 in 2021, **32 in 2022**, and **5 in 2023** (2023: `607` with
972 graduates, `665`, `679`, `685`, `7830623`). The state FRL college-going rate is
steadier than the FRL level: 0.552, 0.525, 0.579, 0.532, 0.530 for 2019-2023. This
supports the contract's advice to compare the rate rather than the level.
`pacific_islander` ×1.19 (121 → 144) is small-number noise. Every other subgroup moves
by 0.97-1.06.

## Transform Logic Risks

| Risk / Step-7 item | Severity | Verdict + details |
|---|---|---|
| **R1** Asian/PI conflation | — | **PASS**: split; the script printed `SPLIT`; 2023 race buckets partition `all` exactly |
| **R2** Column-rename typo | — | **PASS**: 3c `no flags`; the 2025 header is identical to 2024's |
| **R3** Sentinel year-attribution | — | **PASS**: `SCHOOL_YEAR` 2023 → `year=2023`; filename +2 and `REPORTING_YEAR` cross-checks enforced |
| **R4** Derived-row aggregation error | — | **N/A**: no aggregate derived; the 2023 feasibility screen is exact (0 violations) |
| **R5** Dedup tie-break inversion | — | **N/A**: no overlap year; 0 duplicate pairs in 2025; dedup removed 0 rows |
| **R6** Demographic mutual exclusivity | — | **PASS**: single convention; gender and race partitions exact in 2023 |
| **R7** Semantically wrong mapping | — | **PASS**: 20/20 entries; the 2025 tokens land on the same keys (traced in situ) |
| Silent column drops | — | **PASS**: all 35 columns consumed; no extras warning |
| Era routing correctness | — | **PASS**: 2025 → `era_4_2023_2025_csv`, 14 groups |
| Filter logic logged + justified | — | **PASS**: `total_filtered: 0`. The four missing charters are a source omission (0 bronze rows, absent from the state total), not a filter |
| Normalization map completeness | — | **PASS**: `unmapped_count: 0` |
| `strict=False` casts | — | **PASS**: TFS count = NULL count (9,004); no other non-numeric value |
| Dedup keys + tie-break | — | **PASS (unexercised)** |
| Year extraction | — | **PASS** (R3) |
| 7-digit charter codes | — | **PASS**: 9 charters, 252 rows, all 7 characters, none truncated |
| §4b masking (Step 5b) | — | **N/A**: no masks, correctly |
| Regression of approved cohorts 2010-2022 | — | **PASS**: 39/39 files byte-identical; hash minus 2023 = approved `20fcf70a…` |

## NEEDS_JUDGMENT

Both items are carried forward unchanged from the 2026-09-03 review. They concern
the pre-refresh cohorts, the refresh did not cause them, and the 2025 file adds no
new instance. The 2026-09-05 batch fix run applied that review's Required Fix (the
subgroup-comparability prose is now in `limitations`) and left these two open.

### Judgment Call 1: Published aggregate rows can sit 1 student below the sum of their own children (2014-2021 only)

- **Severity if confirmed**: LOW
- **Suspicion**: This is a source artifact, not a transform defect. The contract does
  not warn about it, so a consumer may read a district total that does not equal the
  sum of its schools as a bug.
- **Evidence available**: The 2026-09-03 screen over 2010-2022 found 9 `(year,
  district, demographic)` groups exactly 1 below the sum of their visible school rows
  (2014/`761` `all`, `black`, `economically_disadvantaged`; 2018/`633` `black` both
  metrics; 2019/`667` `all` + `economically_disadvantaged` enrolled; 2021/`667`
  `all` + `male` enrolled), plus one state-year (cohort 2016 `all` graduates: state
  103,947 vs a district sum of 103,948). An example quoted from bronze:
  `..._2016.xlsx` district `761` `Total All|hs_grads` **1791** vs its 21 school rows
  summing to **1792**. Those partitions are byte-identical now. **2023 is exact**:
  `fully-visible eq=1169/1169` (graduates) and `914/914` (enrolled), with
  `district<visible_sum=0`.
- **Why uncertain**: These are the published values. Repairing them would fabricate
  data, and masking them would delete real counts. The open question is only whether
  10 cases out of ~72,900 district metric cells justify a caveat and a
  tolerance-bearing check.
- **Location**: `_emit_contract_and_readme()`, the `limitations=` and
  `quality_checks=` arguments in `src/etl/education/gosa/postsecondary_c11/transform.py`.
- **If confirmed, suggested fix**: Add one sentence to `limitations`: "Published
  district and state rows come from the source; in 10 cases across cohorts
  2014-2021 the published aggregate is 1 below the sum of its own child rows. Use
  the published aggregate." Optionally add a `hierarchy_within_one` quality check
  (no district row more than 1 below the sum of its non-NULL school rows; no state
  row more than 1 below the sum of its non-NULL district rows).

### Judgment Call 2: The 2010 cohort's `asian` rows may silently include the ~65 Pacific Islander graduates the source did not break out that year

- **Severity if confirmed**: LOW
- **Suspicion**: The 2012 file (cohort 2010) has no Pacific Islander group. Keeping
  bare `Asian` → `asian` is right for the bulk of the 957-graduate race shortfall.
  However, nothing shows whether the ~65 NHPI graduates sat inside `Asian` or outside
  every race bucket.
- **Evidence available**: State 2010 `asian` = 3,267, with the six buckets 957 short
  of `all`. In 2011, `asian` = 3,136 and `pacific_islander` = 67, an exact partition.
  The shortfall is about 14× the PI group, but an inclusion of about 65 students inside
  `asian` would not be visible at that scale. The data are unchanged by the refresh.
- **Why uncertain**: The source gives no NHPI column and no methodology note for that
  year, so only GOEWS could confirm.
- **Location**: the `demographic` column `description` in
  `_emit_contract_and_readme()`, `src/etl/education/gosa/postsecondary_c11/transform.py`.
- **If confirmed, suggested fix**: Extend the existing 2010 sentence: "…and it is not
  known whether the small Pacific Islander population (~65 graduates, by the 2011
  level) was counted in that year's `asian` or left unbucketed. Do not compare 2010
  `asian` with later years at single-percent precision." No data change.

## Notes

- **Preconditions.** `transform mtime 2026-10-25T14:10:50Z` ≤ `manifest gen
  2026-10-25T14:11:08Z` ≤ `validation ts 2026-10-25T14:14:57Z`, so the artifacts are
  **FRESH**. `read_loss events: 0 (0 unacknowledged)`; there are no `masked_values` or
  `reclassified` sections. Bronze freshness:
  `scripts/check_bronze_freshness.py education gosa postsecondary_c11` → `PASS: all
  14 bronze file checksums match; no unanalyzed files`. The 2025 file's SHA-256
  `d2b248fe…c0b3` matches the structure doc.
- **Re-approval needed.** The current gold hash is `8b109a9d…`. `topic-status.yaml`
  still carries `20fcf70a…`, which now hashes exactly the 2010-2022 subset. Drift
  detection will report this topic until `/approve-topic` recaptures the baseline.
- **Same omission in sibling 2025 files (informational, not a defect here).** The four
  charters are also absent from `postsecondary_c_12_report_2025.csv` (0 lines; 8 in
  the 2024 file) and `hope_eligible_graduates_2025.csv` (0 lines; 8 in the 2024
  file). They remain in the graduation-rate, HS-completers, Milestones and other 2025
  files. The pattern looks GOEWS-wide for the graduate-outcome reports. The C11
  limitation ("They still appear in other 2024-25 GOEWS reports") is true as written.
  If C12 and HOPE get the same caveat, the three could cross-reference each other.
- **Structure-doc wording (doc-only; no gold or served-prose impact).**
  (a) `bronze-data-structure.md` lists "10 school keys new to this topic" for 2025.
  Only 6 are new to the topic. Four are returning keys absent in 2022: 604-0183
  (seen 2018), 625-0514 (2021), 648-0507 (2019), 688-0209 (2018).
  (b) The Era 1 statistics say "588 (1 state + 180 districts + 407 schools)". The 2012
  file actually has 179 district rows and 408 school rows (179 distinct district
  codes; no orphan codes), which is what gold carries (2,327 = 179 × 13; 5,304 =
  408 × 13). This is pre-existing, and the total of 588 is right.
- **Contract CI lint.** `scripts/check_contracts.py` fails locally on all 113
  contracts, including this one, with `data.apiVersion must be one of ['v3.1.0', …]`.
  The installed datacontract-cli predates ODCS v3.2.0. This is an environment
  problem, not this topic's defect. The generic validator's 12 contract quality SQL
  checks pass.
- **Scale of the value check.** 2023: 9,114 rows × 2 metrics = 18,228 cells
  independently reconstructed, 9,004 suppressed and 9,224 published, with 0
  mismatches. 2010-2022: 113,596 rows, byte-identical to approved gold.
- **Schema.** `schema_hash fefe20f1…2d7e` and `version 1.0.0` are both unchanged.
  `year_range 2010-2023`, `year_gaps []`.

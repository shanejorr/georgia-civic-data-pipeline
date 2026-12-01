# Data Review: postsecondary_c12

**Date**: 2026-10-25
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

This is a refresh review: the new cohort year 2021 (from
`postsecondary_c_12_report_2025.csv`, `#REPORTING_YEAR` 2025, `SCHOOL_YEAR`
`2021.00000`) is **value-exact**. An independent re-derivation of all 9,016
year=2021 gold rows from the raw CSV matches every cell (0 missing rows, 0 extra
rows, 0 mismatched cells across the 3 metrics), and the 15,231 `TFS` cells in the
file equal the 15,231 NULL metric cells in gold. Gold `year` is the cohort year
(2021), never the reporting year 2025. Earlier years are untouched: all 39
parquet files for 2008-2020 are byte-identical to the pre-refresh snapshot, and
gold minus `year=2021` hashes to the approved baseline `cf2f7975…`. Contract
`version` stays `1.0.0` and `schema_hash` is unchanged. v1 parity: **DIFFERS,
explained** (the 2026-06 rename already moved the hash before this refresh, and
this refresh only adds the `year=2021` partition).

The two Required Fixes are both contract wording. (1) The contract does not
warn that `economically_disadvantaged` counts break in cohorts 2020-2021. In
2021 the break is within the year: Cobb County reports all 7,868 graduates as
economically disadvantaged, while Bibb, Muscogee, Clarke and Richmond report 1-6%.
This is the same kind of break the sibling C11 contract already warns about.
(2) The new limitations sentence about Mountain Education is true, but three
other active charters are missing from cohort 2021 too, and it doesn't mention them.

## Manifest Verification

### Categorical map summary

| column | entries | bronze seen | unmapped | status |
|---|---|---|---|---|
| `demographic` | 20 (`map_used`) | 27 distinct labels (14 XLSX + 14 CSV − shared `LEP`) | 0 | PASS |

The 2025 file brings no new label: its header is byte-identical to the 2024
file's (`diff` of the two header lines: no output, `HEADERS IDENTICAL`), so it
uses the same 14 Era-3 prefixes.

### Full map review (`bronze → gold`)

| bronze key | gold value | correct? |
|---|---|---|
| `TOTAL ALL` / `TOTAL` | `all` | ✔ the cohort total |
| `MALE` / `FEMALE` | `male` / `female` | ✔ |
| `FREE REDUCED LUNCH` / `FRL` | `economically_disadvantaged` | ✔ FRL is the canonical economic-status proxy (but see Fix 1 on its 2020-2021 comparability) |
| `MIGRANT` | `migrant` | ✔ |
| `LEP` | `english_learners` | ✔ Limited English Proficient |
| `DISABILITY` / `SWD` | `students_with_disabilities` | ✔ |
| `HISPANIC` | `hispanic` | ✔ |
| `TWO OR MORE RACE(S)` / `TWOORMORE` | `multiracial` | ✔ |
| `AMERICAN INDIAN OR ALASKAN NATIVE` / `NATIVE` | `native_american` | ✔ |
| `ASIAN` | `asian` | ✔ Asian-only (split convention, 2e) |
| `BLACK` / `WHITE` | `black` / `white` | ✔ |
| `PACIFIC ISLANDER` / `PACIFIC` | `pacific_islander` | ✔ |

- **2a Completeness**: every documented label appears in `bronze_values_seen`.
  The 2021 re-derivation used its own prefix map and matched every gold row, so
  the 2025 file was routed through the same map.
- **2c Contract cross-check**: `gold_values_produced` (14 values) equals the
  contract `demographic` enum.
- **2d Unmapped**: `unmapped_count: 0`.

### 2e Asian / Pacific Islander conflation (Risk 1): PASS, split convention

Script output: `Race buckets present: ['asian', 'black', 'hispanic',
'multiracial', 'native_american', 'pacific_islander', 'white']` → `SPLIT`. The
2025 state row publishes Pacific Islander as a separate block (`PACIFIC` 108 /
47 / 27, beside `ASIAN` 5586 / 4163 / 3626). The seven buckets sum exactly to
the total in 2021 (`num_graduates 2021 total 110347 race_sum 110347`, and the
same for enrolled 58,810 and earned 36,546). Because Pacific Islander is its own
bucket, a ratio of 1.0 means the buckets cover everyone, not that two groups were
merged. State race gap by year: 2008 1,433, 2009 1,779, 2010-2016 0, 2017 8, 2018
1, 2019-2021 0. This matches the updated notes ("exact 2010-2016 and 2019-2021").

### 2f Demographic mutual exclusivity (Risk 6): PASS, single convention

`asian_pacific_islander present: False`.

### 3a/3b Row-count reconciliation

| year | bronze rows | gold rows | factor | detail split (district / school / state) |
|---|---|---|---|---|
| 2008 | 574 | 7,462 | 13 | unchanged vs snapshot |
| 2009-2020 | 577-649 | 8,078-9,086 | 14 | unchanged vs snapshot (all 36 cells diff 0) |
| **2021** | **644** | **9,016** | **14** | **2,632 / 6,370 / 14** = 188 / 455 / 1 entities × 14 |

The 2025 file has 188 district-total rows, 455 school rows and 1 state row
(executed: `district 188, school 455, state 1`). That matches the bronze doc.
`total_filtered: 0`. Parquet total = 120,386 = manifest `total_gold` = 111,370
(pre-refresh) + 9,016.

## Column Coverage

| bronze column (Era 3) | gold column | status |
|---|---|---|
| `SCHOOL_YEAR` (`2021.00000`) | `year` (2021) | MAPPED |
| `SCHOOL_DISTRCT_CD` | `district_code` (`ALL` → NULL) | MAPPED |
| `INSTN_NUMBER` | `school_code` (`ALL` → NULL) | MAPPED |
| `{PREFIX}_HS_GRADS` (14) | `num_graduates` | MAPPED |
| `{PREFIX}_IN_COLLEGE` / `TOTAL_ENROLLED_IN_COLLEGE` (14) | `num_enrolled_in_college` | MAPPED |
| `{PREFIX}_EARNED_24CREDITS` (14) | `num_earned_24_credits` | MAPPED |
| demographic prefix | `demographic` | MAPPED |
| `SCHOOL_DSTRCT_NM`, `INSTN_NAME` | — | CORRECTLY EXCLUDED (dimension attributes) |
| `#REPORTING_YEAR` | — | CORRECTLY EXCLUDED (publication year = cohort + 4) |

There is no fabricated column. 2025 code lengths: district codes are 3 characters
(627 rows, plus the one `ALL` state row) or 7 characters (16 rows = 8 charter
districts × 2). School codes are 4 characters (455 rows) or `ALL`. No padding was needed.

**Contract prose fidelity (refresh deltas).** The checked statements hold:
"Covers HS graduating cohorts 2008-2021"; race sums exact in "2019-2021"; gender
partition "diff 0 in 14/14 years" (the 2021 state gap is male+female − all = 0
for all three metrics); published values ≥ 10 (2021 min 10, at Georgia Fugees);
max 110,347 ≤ 113,189. The Mountain Education sentence is true to bronze (see
4g), but incomplete (Fix 2). The `economically_disadvantaged` description has no
comparability caveat (Fix 1).

## Value-Level Spot Checks

### 4a Extreme-row traces (year 2021; 2008-2020 extremes are unchanged bytes, traced in the prior review)

| metric | extreme | bronze (2025 CSV) | gold | verdict |
|---|---|---|---|---|
| all three | 2021 max = state row | `"ALL","All Systems","ALL"…"110347","58810","36546"` | `(NULL, NULL, all)` 110347 / 58810 / 36546 | MATCH |
| `num_graduates` | max district | `"667","ALL","All Schools","12021","7093","5089"` | `(667, NULL, all)` 12021 / 7093 / 5089 | MATCH |
| `num_graduates` | max school | `"667","0182","Brookwood High School","797","549","414"` | `(667, 0182, all)` 797 / 549 / 414 | MATCH |
| `num_enrolled_in_college` | max school | `"667","0105","Mill Creek High School","795","568","436"` | `(667, 0105, all)` 795 / 568 / 436 | MATCH |
| `num_earned_24_credits` | max school | `"658","0214","Lambert High School","754","526","449"` | `(658, 0214, all)` 754 / 526 / 449 | MATCH |
| all | min = 10 (84 / 105 / 141 rows) | `7830634 … "ALL" … "10","TFS","TFS"` | `(7830634, NULL, all)` 10 / NULL / NULL | MATCH |
| go-rate | highest (grads ≥ 100) | `7830623/0623` `"103","91","68"` | 0.883 | MATCH, plausible |
| go-rate | lowest (grads ≥ 100) | `644/0810` all 102 / 12 | 0.118 | MATCH |

A suppressed-enrollment row that looks odd: `631/0378` (Perry Career Academy), male
118 graduates, enrolled NULL. Bronze: `"247","33","TFS","118","TFS","TFS","129","24","TFS"`.
All enrolled 33 minus female 24 = 9, which is below 10, so `TFS` is the right
result. Faithful.

### 4b Ordinary traces (year 2021: state, standard district, school, subgroups, charters)

Every cell below is quoted from `postsecondary_c_12_report_2025.csv` as
(grads, enrolled, earned) → gold:

```
ALL/ALL  ASIAN     ('5586','4163','3626')   -> (NULL,NULL,asian)            (5586, 4163, 3626)   MATCH
ALL/ALL  PACIFIC   ('108','47','27')        -> (NULL,NULL,pacific_islander) (108, 47, 27)        MATCH
ALL/ALL  FRL       ('42110','20061','11120')-> (NULL,NULL,econ_disadv)      (42110, 20061, 11120) MATCH
ALL/ALL  MALE      ('53407','25141','14764')-> (NULL,NULL,male)             (53407, 25141, 14764) MATCH
ALL/ALL  FEMALE    ('56940','33669','21782')-> (NULL,NULL,female)           (56940, 33669, 21782) MATCH
601/ALL  TOTAL     ('215','112','58')       -> (601,NULL,all)               (215, 112, 58)       MATCH
601/ALL  FRL       ('13','TFS','TFS')       -> (601,NULL,econ_disadv)       (13, NULL, NULL)     MATCH
601/ALL  BLACK     ('57','25','TFS')        -> (601,NULL,black)             (57, 25, NULL)       MATCH
667/1410 TOTAL     ('593','380','277')      -> (667,1410,all)               (593, 380, 277)      MATCH  Mountain View HS
667/1410 HISPANIC  ('128','77','55')        -> (667,1410,hispanic)          (128, 77, 55)        MATCH
667/1410 SWD       ('51','23','10')         -> (667,1410,students_w_disab)  (51, 23, 10)         MATCH
667/1410 TWOORMORE ('26','14','11')         -> (667,1410,multiracial)       (26, 14, 11)         MATCH
667/1410 NATIVE    ('TFS','TFS','TFS')      -> (667,1410,native_american)   (NULL, NULL, NULL)   MATCH
712/0198 WHITE     ('264','127','66')       -> (712,0198,white)             (264, 127, 66)       MATCH  Pickens County HS
658/0701 TOTAL     ('140','105','86')       -> (658,0701,all)               (140, 105, 86)       MATCH  Alliance Academy (new in 2021)
7820120/ALL  TOTAL ('638','292','165')      -> (7820120,NULL,all)           (638, 292, 165)      MATCH  Georgia Cyber Academy (state charter)
7820120/ALL  FRL   ('173','81','41')        -> (7820120,NULL,econ_disadv)   (173, 81, 41)        MATCH
7820120/0120 TOTAL ('638','292','165')      -> (7820120,0120,all)           (638, 292, 165)      MATCH
7820613/0613 TOTAL ('241','60','16')        -> (7820613,0613,all)           (241, 60, 16)        MATCH  Foothills Charter HS
7830626/0626 TOTAL ('17','11','TFS')        -> (7830626,0626,all)           (17, 11, NULL)       MATCH  Furlow (commission charter, new code)
7830626/0626 FEMALE('TFS','TFS','TFS')      -> (7830626,0626,female)        (NULL, NULL, NULL)   MATCH
7830634/0634 TOTAL ('10','TFS','TFS')       -> (7830634,0634,all)           (10, NULL, NULL)     MATCH  Georgia Fugees (new)
633/ALL  TOTAL     ('7868','4506','3118')   -> (633,NULL,all)               (7868, 4506, 3118)   MATCH
633/ALL  FRL       ('7868','4506','3118')   -> (633,NULL,econ_disadv)       (7868, 4506, 3118)   MATCH (faithful; see Fix 1)
```

**Full-year proof.** Re-deriving year 2021 independently from the raw CSV gives
`expected rows 9016`, `gold rows 9016`, `exp-only: 0 gold-only: 0`,
`cell mismatches: 0`. The file has `REPORTING_YEAR ['2025']`, `SCHOOL_YEAR
['2021.00000']`, non-numeric metric values `{'TFS'}` only, no decimals, 0 null
cells and 0 duplicate `(district, school)` keys.

### 4c Sentinel year attribution (Risk 3): PASS

`SCHOOL_YEAR = "2021.00000"` becomes gold `year = 2021` (the column value is
`[2021]` and the partition is `year=2021`, with column = partition on every row).
Filename year 2025 = 2021 + 4, so the guard in `_resolve_cohort_year` passes. The
GOEWS "2024-25" label and `#REPORTING_YEAR` 2025 are correctly not used.

### 4d Aggregate feasibility screen (Risk 4): PASS for 2021

Aggregates come from bronze. In 2021 no district is below its largest school or
below the sum of its visible school rows, for any metric. Earlier exceptions
(2010: 7, 2014: 3, 2018: 1) are unchanged approved bytes and were covered by the
prior review's Judgment Call 1. Every 2021 district row has school rows. State
row minus sum of district rows: 2021 = −11 / +34 / +69 (state is larger for
enrolled and earned). The bronze doc says "within 11 / 34 / 69". This is
consistent with 2008-2020, where the same difference (state row minus district
sum) ranges −2…+17 / 0…+43 / +24…+70.

### 4e Dedup tie-break (Risk 5): N/A

There are 14 files for 14 distinct cohort years, so no years overlap, and
entities × 14 = gold rows for 2021.

### 4f Suppression semantics: PASS

`TFS` is the only marker. `TFS cells in bronze: 15231`, `NULL metric cells in
gold 2021: 15231`, which also matches the bronze doc's "2025 file: 15,231".
Partially suppressed rows keep their published cells (`601/ALL FRL` → 13, NULL, NULL).

### 4g Refresh-specific checks (charter coding, Mountain Education)

- **(a) District rows dropped for single-school state charters: does not occur.**
  All 8 charter districts in the file have both a district row (`ALL`) and a
  school row (16 rows; listed under the `grep` of `78[23]xxxx|799xxxx`: 7830623,
  7830630, 7830626, 7830634, 7820618, 7820613, 7820412, 7820120).
- **(b) Charters keyed under parent codes 782/783: does not occur.** A `grep` for
  district code `"782"` or `"783"` returns `0`. Every charter uses its 7-digit
  code, and all keys resolve in the rebuilt dimensions (`foreign_keys`: 201
  district keys, 586 school keys).
- **Mountain Education sentence: true to bronze.**
  `high_school_completers_2021.csv`: `"2020-21","7820108","State Charter
  Schools- Mountain Education Center School","0108",…,"Graduates","General
  Education Diplomas","Total",375,100`. There are no 7820108 rows in gold for
  2021 (2020: 253 graduates). On "the state row likely excludes them": the
  completers state total is `ALL / ALL 110818` against C12's state 110,347, a
  shortfall of 471, while C12's district rows sum to 110,358, within 11 of its
  state row. For 166 of 188 districts, C12 district graduates equal the completers
  count exactly (median absolute difference 0). The claim is supported, but it is
  incomplete (Fix 2).
- **Entity churn** matches the bronze doc exactly. New in 2021: `625/0514`,
  `658/0701`, `663/0107`, `701/0298`, `715/0207`, `721/0391`, `741/0207`,
  `7830626` (district and `0626`), `7830634` (district and `0634`). Gone:
  `622/0112`, `676/0116`, `721/0395`, `721/0396`, `729/0396`, `761/0403`,
  `761/2664`, `891/5001`, and four charter districts with their schools,
  `7820108`, `7830103`, `7830210`, `7830310`.

## Validation Cross-Read

- **5a**: `_validation.json` (2026-10-25T14:14:31Z): `passed: true`, **24 pass / 0
  fail / 0 warning**. `contract_parquet_schema`: "All 42 parquet file(s) match the
  contract". `contract_quality_sql`: "All 13 contract quality checks pass".
  `grain_uniqueness` passes. `foreign_keys`: "district_code -> districts: all 201
  keys resolve; school_code -> schools: all 586 keys resolve; demographic ->
  demographics: all 14 keys resolve". No warnings.
- **Contract**: `version: 1.0.0` and `schema_hash:
  afe2abc74f9ed5efae21d79e7d6fe5443c7cde363ede99c1633b95483a81971b`, both
  identical to the pre-refresh contract. The contract `diff` shows only prose,
  `year_range`/`available_years`/`example_queries`/`value_coverage` (2021 added),
  the GOEWS `source`/`source_url`, and a tag. `git diff` of `transform.py` is
  docstring and served text only, with no logic change.
- **5b §4b masking audit: N/A.** There is no `_null_*` helper and no
  `masked_values` section. The 2021 values are in [10, 110,347] with 0 ordering
  violations (the quality checks pass).
- **5c §15b coverage: PASS.** The existing 8 authored invariants (orderings, the
  ≥ 10 floor, state core rows never suppressed, the exact gender partition, the
  directional race-sum check, Pacific Islander absent in 2008) all hold for 2021.
  No new invariant is needed.
- **5d v1 parity, verbatim:**

  ```
  DIFFERS from v1
    v1:  b2d8487637b6738eb9069df988def31b359ceab25cc486cda91959746996d7f0
    now: cd5e58d88eca918dd8d497485eb53073e91bd8729e92285a1b776978a0e9f546
  ```

  Explained in two steps. (1) v1 `b2d8…` → approved `cf2f…`: the 2026-06 rename
  (`postsecondary_c12_report` → `postsecondary_c12`, `graduate_count` →
  `num_graduates`), established in the prior review with 0/39 row-count
  differences. (2) `cf2f…` → `cd5e…`: only the new `year=2021` partition. The
  executed check is `pre-refresh snapshot hash: cf2f7975…1824` and `current gold
  minus year=2021: cf2f7975…1824`, which is identical.
- **Bronze freshness**: `PASS: all 14 bronze file checksums match; no unanalyzed
  files`. The only change to the bronze doc's checksum table is the added 2025
  row (`55039c57…`). No earlier file was revised.
- `scripts/check_contracts.py` was not run: the local datacontract-cli does not
  support `apiVersion v3.2.0`, an environment problem unrelated to this topic.

## Cross-Era Consistency

- **Regression of 2008-2020 against the pre-refresh snapshot.** Row counts per
  (year, detail level) differ by 0 in all 39 cells. On natural keys there are
  `only in old: 0`, `only in new: 0`, `matched: 111370` and `value diffs on
  matched keys: 0`. `byte-identical parquet files 2008-2020: 39/39`. The rebuilt
  education dimensions do not feed this topic's gold, so they cannot move it.
- **2020 → 2021 continuity (state, `all`)**: graduates 113,189 → 110,347 (×0.975),
  enrolled 60,460 → 58,810 (×0.973), earned 36,315 → 36,546 (×1.006). The
  college-going rate is 0.534 → 0.533 and the 24-credit rate 0.321 → 0.331. About
  447 of the graduate drop is the four missing charters (Fix 2). Most subgroups
  move ×0.96-1.07. Pacific Islander (×0.766) and Native American (×0.843) are tiny
  groups.
- **`economically_disadvantaged` break (Fix 1)**: the state share is 0.500 in 2019,
  0.354 in 2020 and 0.382 in 2021, and in 2021 the district coding contradicts
  itself (see Fix 1).
- **Cross-year NULL sweep**: no flags.
- **Era boundary**: the 2025 file extends Era 3 with an identical header and needs
  no new handling.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | `_blocks_to_long` raises on a missing column. The 2025 header is identical to 2024's, and all 42 metric columns are consumed (0 cell mismatches in the re-derivation). |
| Era routing correctness | PASS | The manifest assigns `era_3_csv` to the 2025 file (48 columns). |
| Filter logic logged + justified | PASS | `total_filtered: 0`. There is no row filter. |
| Normalization map completeness | PASS | Same 14 prefixes; `unmapped_count: 0`. |
| `strict=False` casts | PASS | 2021 TFS cells = gold NULLs = 15,231, and there are no decimals or other non-numeric strings. |
| Dedup keys + tie-break | N/A | No overlap years; 0 duplicate keys in the 2025 file. |
| Year extraction | PASS | Year comes from the in-file `SCHOOL_YEAR` with the cohort + 4 guard. Gold 2021 is never 2025 or "2024-25". |
| §4b masking (5b) | N/A | No masks; none warranted. Cobb's ED = all is not impossible, so masking would be wrong (see Fix 1). |

## Required Fixes

### Fix 1: Contract does not disclose the cohort 2020-2021 break in `economically_disadvantaged` counts (Cobb reports 100% ED in 2021)

- **Severity**: MEDIUM
- **Issue**: Gold matches bronze exactly. Do **not** change or mask any data. The
  defect is in the served text. `limitations` and the `demographic` description
  say nothing about the source's free/reduced-lunch (FRL) coding breaking in
  cohorts 2020-2021. In 2021, districts code it in opposite ways: Cobb County
  marks **every** graduate as economically disadvantaged, while several districts
  that serve all students free meals district-wide (CEP districts) report almost
  none. Data Talk, MCP and REST ground on this text. A question like "college-going
  rate of economically disadvantaged graduates in Cobb, 2021" returns the
  all-student rate (4,506 / 7,868 = 57.3%) as if it described ED students, and
  "how did ED college-going change 2019 → 2021" compares figures defined
  differently. The sibling `postsecondary_c11` contract (the same GOEWS graduate
  records; its 2021 Cobb row is also 7,868 / 7,868) already carries this kind of
  caveat ("economically_disadvantaged falls from 50% of graduates (cohort 2019) to
  26% (cohort 2022) because Georgia's free/reduced-lunch identification changed").
  C12 has none.
- **Evidence**: Bronze `postsecondary_c_12_report_2025.csv` district rows, as
  (TOTAL_HS_GRADS … FRL_HS_GRADS…):
  `"633","Cobb County","ALL",…,"7868","4506","3118",…,"7868","4506","3118"`.
  FRL equals TOTAL for all three metrics, and executed: `cobb schools 17 ED grads
  == all grads: 17`. Opposite cases: `"611","Bibb County"` all 1,059 → FRL 34;
  `"706","Muscogee County"` 1,714 → 25; `"629","Clarke County"` 633 → 20;
  `"721","Richmond County"` 1,517 → 89; `"631","Clayton County"` 2,922 → 366;
  `"647","Dougherty County"` 719 → 43; `"601","Appling County"` 215 → 13. Gold
  district ED graduate shares compared with the same district's 2020-21
  enrollment ED share (`enrollment_demographic_shares`, year 2021): Cobb 1.00 vs
  0.39, Bibb 0.03 vs 1.00, Dougherty 0.06 vs 1.00, Richmond 0.06 vs 0.92, Clayton
  0.13 vs 0.93, Muscogee 0.01 vs 0.78, Clarke 0.03 vs 0.77, Floyd 1.00 vs 0.59,
  Liberty 1.00 vs 0.66. For Cobb's own series, ED graduates are 2,695 / 2,706 /
  2,754 in 2018-2020, then 7,868 in 2021. Count of districts (≥ 100 graduates)
  whose graduate ED share differs from their enrollment ED share by more than 30
  points: 3-10 per year in 2015-2019, then **43 in 2020 and 48 in 2021**. State ED
  share: 2019 0.500 (56,442 / 112,919), 2020 0.354 (40,087 / 113,189), 2021 0.382
  (42,110 / 110,347). Other subgroups are continuous: SWD 0.089 / 0.096 / 0.097,
  EL 0.019 / 0.025 / 0.026.
- **Location**: `_emit_contract_and_readme()` in
  `src/etl/education/gosa/postsecondary_c12/transform.py`: the `limitations=`
  string, plus optionally the `demographic` column `description` / a `notes` entry.
- **Suggested fix**: Add a limitations sentence along these lines:
  "economically_disadvantaged (free/reduced lunch) counts are not comparable
  across cohorts 2019-2021 or across districts within them: the statewide share
  falls from 50% of graduates (2019) to 35% (2020) and 38% (2021) because FRL
  identification changed (pandemic-era meal waivers / community eligibility), and
  in 2021 districts coded it inconsistently — Cobb County reports all 7,868
  graduates as economically disadvantaged, while community-eligibility districts
  such as Bibb, Muscogee, Clarke and Richmond report 1-6%. Compare ED within a
  district only for years before 2020, and do not compare ED across districts in
  2020-2021." Re-run the transform to re-emit the contract. This is prose only:
  no data change and no `schema_hash` change. Do not mask Cobb's 2021 ED rows. A
  100% share is not impossible under §4b, and the source publishes it.

### Fix 2: The cohort-2021 coverage-gap sentence names only Mountain Education; three other active charters are also missing

- **Severity**: LOW
- **Issue**: The new `limitations` sentence ("Year 2021 has no rows for Mountain
  Education (district 7820108, school 0108)…") is accurate. But it presents
  Mountain Education as the only gap, and three other charters that reported every
  year through 2020 are also missing from the 2025 file, district and school rows
  alike. The GOEWS completers file shows they graduated students in 2020-21, and
  the districts dimension marks all of them `active = true`. A trend query for
  any of them ends at 2020 with no explanation. The statewide total is short by
  their graduates as well. The contract `description` also still says the topic
  covers "every Georgia public high school".
- **Evidence**: `high_school_completers_2021.csv`, `General Education Diplomas`,
  `Total`: `7830103 Statesboro STEAM Academy 21`, `7830210 Pataula Charter
  Academy 40`, `7830310 Fulton Leadership Academy 11` (each ≥ 10, so C12 would
  publish them unsuppressed). In gold for 2020: 7830103 = 22, 7830210 = 33,
  7830310 = 15 graduates. In 2021 there are no rows (executed churn list: "gone in
  2021: … ('7830103', None), ('7830103', '0103'), ('7830210', None), ('7830210',
  '0210'), ('7830310', None), ('7830310', '0310')"). With Mountain Education's 375,
  the four charters had 447 graduates, which accounts for most of the 471-graduate
  gap between the completers state total (110,818) and C12's state row (110,347).
  The bronze doc already lists all four as absent, and the C11 contract's
  equivalent sentence names all four.
- **Location**: `_emit_contract_and_readme()` in
  `src/etl/education/gosa/postsecondary_c12/transform.py`, the `limitations=`
  string (and the matching docstring bullet "Cohort 2021 coverage gap").
- **Suggested fix**: Widen the sentence to: "Year 2021 omits four charters that
  reported through 2020: 7820108 Mountain Education (375 graduates in 2020-21 per
  GOEWS's high school completers file), 7830210 Pataula Charter Academy (40),
  7830103 Statesboro STEAM Academy (21) and 7830310 Fulton Leadership Academy (11).
  The source file has no district or school rows for them, and the 2021 state row
  (110,347) is 471 below the completers file's statewide 110,818, so it leaves
  their graduates out too — a coverage gap, not zero graduates." This is prose only.

## Notes

- Freshness: transform mtime 2026-10-25T14:09:10Z < manifest 14:09:32Z < validation
  14:14:31Z → `FRESH`; `read_loss events: 0`.
- `schema_hash` `afe2abc74f9ed5efae21d79e7d6fe5443c7cde363ede99c1633b95483a81971b`
  (unchanged); `version` 1.0.0 (unchanged); validation 24 pass / 0 fail / 0 warning.
- Gold hash after the refresh: `cd5e58d88eca918dd8d497485eb53073e91bd8729e92285a1b776978a0e9f546`.
  `/approve-topic` will need to capture this new baseline (expected drift from the
  added year).
- Not re-raised: the prior review's two LOW judgment calls (parents 1-2 below the
  child sum in 2010/2011/2014/2016; cohort 2009 Pacific Islander fully suppressed)
  cover unchanged bytes and were left as they were at approval. Cohort 2021 adds
  no new case of either (0 parent < child-sum groups; 2021 state Pacific Islander
  is published, 108 / 47 / 27).
- Furlow Charter School changes key across years (`729/0396` in 2020 →
  `7830626/0626` in 2021). This comes from the source and is documented in the
  bronze doc. Both keys resolve in the dimensions; consumers following Furlow
  over time must join the two keys.
- Review scripts (scratch, not part of the repo):
  `<scratchpad>/c12_review/`.

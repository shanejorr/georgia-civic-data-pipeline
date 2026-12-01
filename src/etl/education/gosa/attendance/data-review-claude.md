# Data Review: attendance

**Date**: 2026-10-24
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The 2024-25 refresh (`year = 2025`, `attendance_2025.csv`) is correct. An independent re-derivation of all 37,995 gold rows for 2025 from the raw file, written from the structure doc's rules without the transform's code, matches gold on every key and every cell of all five metrics (0 null-pattern mismatches, 0 value mismatches). Every 2025 claim in `bronze-data-structure.md` that I tested holds against bronze. There are two small imprecisions, neither served. The transform's code is unchanged from the approved version. Only the `write_data_dictionary()` prose changed, plus one quality check's year bound (2024 → 2025). Earlier years did not regress. 60 of 63 pre-refresh parquet files are byte-identical. The three that differ (2016, 2019 and 2020 `states.parquet`) differ in **6** rate cells by at most 1.1e-16 (the transform agent counted 5). I traced that noise to polars' float-division kernel giving 1-ULP-different results depending on chunk layout, which depends on the thread count. It does not affect accuracy.

v1 parity: **DIFFERS**, explained below. The pre-refresh snapshot hashes exactly to the `topic-status.yaml` baseline (`65e06e26…`); current gold adds the 2025 files plus the 1-ULP noise, so re-approval is needed. Contract `version` stays 1.2.0 and `schema_hash` is unchanged.

One MEDIUM Required Fix concerns served prose and predates the refresh, which carries it into 2025. The `limitations` sentence "Small-population subgroups (notably native_american and migrant) are therefore mostly NULL from 2011 on" is false for 2023-2025. There, `native_american` rates are published on 68% of rows, and `migrant` counts are real zeros (not NULL) on 68% of rows.

## Manifest Verification

### Categorical map summary

| Column | Entries | Bronze seen | Unmapped | Contract enum match | Status |
|---|---|---|---|---|---|
| `demographic` | 23 | 30 (15 wide labels + 15 tidy suffixes; the 2025 header is identical to 2024's, so no new label) | 0 | 15 produced = 15 enum values (checked against the contract YAML) | PASS |
| `detail_level` (partition key, dropped at export) | 3 | 3 (`State`, `District`, `School`; 2025: 1 / 231 / 2,301) | 0 | n/a | PASS |

### Full map review: `demographic` (every entry)

| Bronze key (upper-cased) | Covers | Gold | Correct? |
|---|---|---|---|
| `ALL` | wide `All`, tidy `ALL` | `all` | Yes |
| `ASIAN` | `Asian` / `ASIAN` | `asian_pacific_islander` | Yes. This is the topic-local §5b override, re-proven for 2025 below |
| `BLACK` | `Black` / `BLACK` | `black` | Yes |
| `HISPANIC` | wide `Hispanic` | `hispanic` | Yes |
| `HISPANI` | tidy `HISPANI` (sic) | `hispanic` | Yes. A literal truncation |
| `WHITE` | `White` / `WHITE` | `white` | Yes |
| `MULTIRACIAL` | wide `Multiracial` | `multiracial` | Yes |
| `MULTI` | tidy `MULTI` | `multiracial` | Yes |
| `NATIVE AMER/ALASKAN NATIVE` | wide label | `native_american` | Yes |
| `INDIAN` | tidy `INDIAN` | `native_american` | Yes. The tidy files' Native American/Alaskan suffix |
| `MALE` / `FEMALE` | both eras | `male` / `female` | Yes |
| `ECONOMICALLY DISADVANTAGED` / `ED` | both eras | `economically_disadvantaged` | Yes |
| `NOT ECONOMICALLY DISADVANTAGED` / `NOT_ED` | both eras | `not_economically_disadvantaged` | Yes. The complement, not the flag |
| `STUDENTS WITH DISABILITIES` / `SWD` | both eras | `students_with_disabilities` | Yes |
| `STUDENTS WITHOUT DISABILITIES` / `NOT_SWD` | both eras | `students_without_disabilities` | Yes. The complement |
| `LIMITED ENGLISH PROFICIENT` / `LEP` | both eras | `english_learners` | Yes |
| `MIGRANT` | both eras | `migrant` | Yes |

The map was also verified at 100% on 2025 cells. My independent decode declares its own semantic suffix-to-demographic map (`INDIAN→native_american`, `NOT_ED→not_economically_disadvantaged`, …). Its output equals gold on all 2,533 × 15 rows, so every 2025 cell landed on the right demographic. The 2025 state row is quoted under 4b.

### 2e: Asian / Pacific Islander (Risk 1): PASS, combined convention re-proven for 2025

The structure-doc grep returns only the doc's own §5b prose ("there is still no Pacific Islander bucket, and the bare `ASIAN` label is the combined one"). No NHPI label exists in any bronze era. Skill math test, verbatim:

```
Race buckets present: ['asian_pacific_islander', 'black', 'hispanic', 'multiracial', 'native_american', 'white']
num_students: year=2025 total=1850404 race_sum=1850404 ratio=1.0000 -> CONFLATED
```

"CONFLATED" means bare `ASIAN` is the combined bucket, which the transform already maps to `asian_pacific_islander` (never `asian`). In the raw 2025 state row, the six race counts sum to `STUDENT_COUNT_ALL` 1,850,404 exactly; MALE + FEMALE, ED + NOT_ED and SWD + NOT_SWD do too. The convention is correct.

### 2f: Mutual exclusivity (Risk 6): PASS, single convention

Gold produces `asian_pacific_islander` only; `asian` and `pacific_islander` never appear.

### Row-count reconciliation

| Year | Bronze rows | Filtered (explicit) | × 15 demographics | Gold (manifest) |
|---|---:|---:|---:|---:|
| 2004 | 2,243 | 23 (1 unkeyable + 22 re-paste duplicates) | 2,220 × 15 = 33,300 | 33,300 |
| 2009 | 2,417 | 30 gold rows (2 duplicated charter aggregates × 15) | 36,255 − 30 | 36,225 |
| every other year 2005-2024 | as manifest | 0 | exact × 15 | equal |
| **2025** | **2,533** (1 state / 231 district / 2,301 school) | 0 | 15 / 3,465 / 34,515 | **37,995** (parquet: states 15, districts 3,465, schools 34,515) |

The actual parquet total is 806,190, equal to the manifest's `total_gold`. The raw 2025 file has 2,534 lines (header + 2,533 rows). The shared reader, the raw re-read and the manifest all give 2,533 rows, and there are no `read_loss` events.

## Column Coverage

| Bronze column (2025 file, 83 columns) | Gold column | Status |
|---|---|---|
| `#RPT_NAME` (constant `Attendance`, 2,533 / 2,533) | — | CORRECTLY EXCLUDED (constant guard) |
| `LONG_SCHOOL_YEAR` (`2024-25`, single value) | `year` = 2025 | MAPPED (ending year = filename year) |
| `DETAIL_LVL_DESC` | partition file (`states` / `districts` / `schools`) | MAPPED |
| `SCHOOL_DSTRCT_CD` | `district_code` (3-digit on 2,431 rows, 7-digit on 101, `ALL` → NULL on the state row) | MAPPED |
| `INSTN_NUMBER` | `school_code` (4-digit on all 2,301 school rows; `ALL` → NULL on the others) | MAPPED |
| `SCHOOL_DSTRCT_NM`, `INSTN_NAME` | — | CORRECTLY EXCLUDED (dimension attributes) |
| `GRADES_SERVED_DESC` (68 distinct) | — | CORRECTLY EXCLUDED (institution metadata) |
| `STUDENT_COUNT_{15}` | `num_students` | MAPPED |
| `FIVE_OR_FEWER_PERCENT_{15}`, `SIX_TO_FIFTEEN_PERCENT_{15}`, `OVER_15_PERCENT_{15}` | the three tier rates (÷ 100) | MAPPED |
| `CHRONIC_ABSENT_PERC_{15}` | `chronically_absent_rate` (÷ 100) | MAPPED |

No gold column is fabricated. `_require_columns` asserts all 60 tier/count columns and all 15 chronic columns, and the 2025 `bronze_columns` in the manifest has the full 83.

**Contract prose fidelity**: one contradiction (Fix 1). Everything else in `purpose`, `limitations`, `null_meaning` and the column descriptions that names 2023-2025 agrees with bronze for 2025. That covers: the year range and "2003-04 through 2024-25"; the TFS = suppressed 1-9 count; TFS rate = 0.0; empty = zero-student subgroup; "Rate metrics are NULL on every num_students = 0 row"; "Real zeros in num_students exist in 2004-2010 and 2023-2025 only"; "15 rows (5 / 6 / 4)" impossible counts; and "8,707 / 8,848 / 9,238 zero rates" (2025: 1,265 + 1,561 + 3,333 + 3,079 = 9,238).

## Value-Level Spot Checks

All bronze values below were read raw (`pl.read_csv(..., infer_schema_length=0, null_values=None)`, so `TFS` and an empty cell stay distinct; `None` = empty cell). Gold values come from the parquet. Cells are quoted as count, five, six, over_15, chronic.

### Full independent re-derivation of 2025 (the strongest check)

This is a plain-Python decode written from the structure doc's rules (empty count → 0, `TFS` count → NULL, `TFS` rate → 0.0, empty rate → NULL, ÷100, count 0 with any rate > 0 → count NULL, `ALL` sentinels → NULL, zfill 3/4), joined to gold on (level, district, school, demographic):

```
expected rows 37995  impossible-mask rows 4
gold rows 37995 [('districts', 3465), ('schools', 34515), ('states', 15)]
expected-not-in-gold 0  gold-not-expected 0
num_students: null mismatch 0, value mismatch (>1e-12) 0, non-null 33546, zeros 4411
five_or_fewer_days_absent_rate: null mismatch 0, value mismatch (>1e-12) 0, non-null 33584, zeros 1265
six_to_fifteen_days_absent_rate: null mismatch 0, value mismatch (>1e-12) 0, non-null 33584, zeros 1561
over_15_days_absent_rate: null mismatch 0, value mismatch (>1e-12) 0, non-null 33584, zeros 3333
chronically_absent_rate: null mismatch 0, value mismatch (>1e-12) 0, non-null 33584, zeros 3079
```

The zero counts equal the manifest's `reclassified` ledger for 2025 exactly: `era8_empty_count_decoded_as_zero` 4,411, and `era8_tfs_rate_decoded_as_zero` 1,265 / 1,561 / 3,333 / 3,079. Residue scan: 0 tokens in any metric cell other than numeric, `TFS` or empty.

### 4a: Extreme-row traces, 2025 (all MATCH)

| Extreme (gold 2025) | Bronze row → cells | Gold | Verdict |
|---|---|---|---|
| `num_students` max 1,850,404 | State `ALL`: `'1850404','38.8','41.5','19.7','20.4'` | 1,850,404 / .388 / .415 / .197 / .204 | MATCH |
| `num_students` min 0 | District 601 Appling `INDIAN`: all five cells empty | 0 / NULL ×4 | MATCH (empty = zero-student subgroup) |
| `num_students` min non-zero 10 | District 609 Ben Hill `ASIAN`: `'10','70','30',TFS,'10'` | 10 / .70 / .30 / 0.0 / .10 | MATCH (70 + 30 = 100; chronic 10% = 1 student) |
| `five_or_fewer` max 1.0 / `six` min 0.0 | District 603 Bacon `ASIAN`: `TFS,'100',TFS,TFS,TFS` | NULL / 1.0 / 0.0 / 0.0 / 0.0 | MATCH |
| `five_or_fewer` min 0.0 / `six` max 1.0 | District 618 Butts `MIGRANT`: `TFS,TFS,'100',TFS,TFS` | NULL / 0.0 / 1.0 / 0.0 / 0.0 | MATCH |
| `five_or_fewer` min non-zero .017 | District 7820108 Mountain Education `ED`: `'1230','1.7','7.8','90.5','98.4'` | 1,230 / .017 / .078 / .905 / .984 | MATCH (alternative school; extreme but conceivable) |
| `six` min non-zero .006 | School 761/0207 Hillside Conant `NOT_SWD`: `'165','99.4','.6',TFS,'.6'` | 165 / .994 / .006 / 0.0 / .006 | MATCH |
| `over_15` / `chronic` max 1.0 | District 648 Douglas `MIGRANT`: `TFS,TFS,TFS,'100','100'` | NULL / 0.0 / 0.0 / 1.0 / 1.0 | MATCH |
| `over_15` / `chronic` min 0.0 | District 601 Appling `ASIAN`: `'21','71.4','28.6',TFS,TFS` | 21 / .714 / .286 / 0.0 / 0.0 | MATCH |
| `over_15` / `chronic` min non-zero .002 | District 611 Bibb `NOT_ED`: `'489','99.8',TFS,'.2','.2'` | 489 / .998 / 0.0 / .002 / .002 | MATCH (1 student of 489) |

### 4b: Ordinary traces

**2025, by level and demographic (all MATCH):**

| Entity | Bronze cells | Gold |
|---|---|---|
| State `ED` / `NOT_ED` | `'1346512','35.4','42','22.6','23.5'` / `'503892','48.1','39.9','11.9','12.1'` | 1,346,512 / .354 / .42 / .226 / .235; 503,892 / .481 / .399 / .119 / .121 |
| State `FEMALE` / `MALE` | `'905278','38.4','41.7','19.9','20.4'` / `'945126','39.2','41.2','19.5','20.3'` | identical ÷100 |
| State `ASIAN` / `INDIAN` / `MIGRANT` / `LEP` | `'96369','57.5','33.7','8.8','8.4'` / `'4497','37.2','41.8','21.1','24'` / `'6025','40.9','41.8','17.3','18.5'` / `'235837','41.6','40.4','18','19'` | `asian_pacific_islander` 96,369 / .575 …; `native_american` 4,497 / .372 …; `migrant` 6,025 …; `english_learners` 235,837 … |
| District 741 Troup `ALL` / `INDIAN` | `'12948','43.1','41','15.9','17.3'` / `'29','34.5','55.2','10.3','13.8'` | 12,948 / .431 / .41 / .159 / .173; 29 / .345 / .552 / .103 / .138 |
| **7-digit charter** District 7820108 and School 7820108/0108 `ALL`; District `LEP` | `'2948','2.9','9','88.1','98.3'` (both rows); `'229','1.7','6.1','92.1','99.1'` | (2025, `7820108`, NULL, all) and (…, `0108`, all) 2,948 / .029 / .09 / .881 / .983; LEP 229 / .017 / .061 / .921 / .991. The code is kept at 7 digits |
| School 623/1050 Boynton ES `ALL` | `'589','33.3','52.8','13.9','13.6'` | 589 / .333 / .528 / .139 / .136 |
| School 651/0297 South Effingham MS `HISPANI` | `'180','50.6','37.8','11.7','12.2'` | `hispanic` 180 / .506 / .378 / .117 / .122 |
| School 7820412/0412 Georgia Connections Academy (Virtual) `ALL` | `'7903','84.8','6.4','8.8','10'` | 7,903 / .848 / .064 / .088 / .10 |

**One entity per era, re-read from bronze against current gold (Appling County HS, `all`; all MATCH):** 2004 `601:2050` `'947','44.6','37.7','17.7'` → 947 / .446 / .377 / .177 / NULL. 2007 `'977','46.6','35.6','17.8'`. 2009 (`SchoolID`) `'1021','32.4','43.3','24.3'`. 2010 `'972','26.3','45.9','27.8'`. 2011 `'991','27.5','46.3','26.1'`, chronic empty → NULL. 2012 (xlsx) `'1019','36','43.8','20.2'`. 2018 `'1051','38','44.2','17.8','19'`. 2021 `'1049','29.4','42.9','27.7','25.5'`. 2024 `'1112','39.8','33.5','26.6','28.1'`. Each lands ÷100 in gold, and every earlier-era row is value-identical to the approved snapshot (see Cross-Era).

### 4f: Era 8 decode cases in 2025 (one per marker type; all MATCH)

| Case | Bronze | Gold |
|---|---|---|
| Empty count → real 0 (school) | 601/1050 Altamaha ES `NOT_ED`: five empty cells; `STUDENT_COUNT_ED='354'` = `STUDENT_COUNT_ALL='354'` | `not_economically_disadvantaged` 0 / NULL ×4 |
| Empty count → real 0 (district) | District 605 Baldwin `MIGRANT`: five empty cells | 0 / NULL ×4 |
| `TFS` count → NULL, rates published | 601/0177 Appling County ES `ASIAN`: `TFS,'42.9','57.1',TFS,TFS` | NULL / .429 / .571 / 0.0 / 0.0 |
| `TFS` rate → 0.0 on a published count | 611/1311 VIP Academy (Virtual) `ALL`: `'468','100',TFS,TFS,TFS`; 622/0112 KidsPeace `ALL`: `'95','100',TFS,TFS,TFS`; District 7820619 `SWD`: `'15','40','60',TFS,TFS` | 468 / 1.0 / 0 / 0 / 0; 95 / 1.0 / 0 / 0 / 0; 15 / .40 / .60 / 0 / 0 |
| `STUDENT_COUNT_ALL = TFS` (the only 2) | 699/0207 Good Sheperd Therapeutic Center and 714/0111 GA Baptist Children's Home - Meansville: `TFS,'100',TFS,TFS,TFS` | NULL / 1.0 / 0 / 0 / 0 |
| **Impossible FEMALE = 0** (all 4, §4b mask) | 604/0183 Baker County Learning Academy: ALL `'11'`, MALE `TFS`, FEMALE `'0',TFS,TFS,'100','100'`; 611/0307 Price Academy: ALL `'21'`, MALE `'16'`, FEMALE `'0','100',TFS,TFS,TFS`; 646/0205 Dooly County Prep Academy: ALL `'12'`, MALE `TFS`, FEMALE `'0','85.7','14.3',TFS,TFS`; 660/0307 Georgia Baptist Children's Home and Family Ministries: ALL `'17'`, MALE `TFS`, FEMALE `'0','100',TFS,TFS,TFS` | `female` NULL / 0 / 0 / 1.0 / 1.0; NULL / 1.0 / 0 / 0 / 0; NULL / .857 / .143 / 0 / 0; NULL / 1.0 / 0 / 0 / 0. Count NULLed, rates kept |

**Falsification test of the chronic `TFS` → 0.0 decode.** This is the weakest link: the tier columns are proven by tier sums, but the chronic column has no sum identity. In 2023-2025 the decode produces 117 rows where `over_15 = 1.0` (every student absent more than 15 days) beside `chronic = 0.0`. In 2021-2022, with explicit zeros printed, `chronic = 0` with `over_15 ≥ 50%` never occurs. I tested whether those 117 cells are hidden suppression rather than zeros. Every one whose group size can be derived from sibling arithmetic has **n = 1** (38 / 38). For n = 1 groups with `over_15 = 100`, the source publishes chronic `'100'` on 146 rows and `TFS` on 38. A single student's chronic rate can only be 0 or 100, and 38 / 184 = 21% of single students absent more than 15 days not being chronic is a plausible share. My reading (an inference, not proven) is that these students missed 16-17 days of a full year, below the roughly 18-day line of 10% of enrolled days. On groups of n ≥ 2 with `over_15 = 100`, chronic is always published (min 50). So `TFS` here behaves as a zero, and the decode holds. On published-count rows, chronic sits below over_15 on 48% of rows (the measures use different cutoffs), so `chronic = 0 < over_15` is not by itself a contradiction.

### 4c: Sentinel year-attribution (Risk 3): PASS

The code is unchanged (an AST diff against `HEAD` that ignores docstrings shows only the `write_data_dictionary()` call changed). Year literals live only in docstrings and quality SQL. The 2025 `LONG_SCHOOL_YEAR` is the single value `2024-25`, and its ending year (2025) equals the filename year, which the transform asserts.

### 4d: Aggregate feasibility screen (Risk 4): PASS

The aggregates come from bronze. For 2025 (2024 alongside): 3,465 district rows, every one with at least one school row; **0** district counts below the largest school count or the visible school sum; 2,224 fully covered (district, demographic) groups where the school counts sum exactly to the district count. On those groups the count-weighted school mean reproduces the published district rate with max |diff| 0.00082 / 0.00081 / 0.00085 / 0.00086 for the four rates (2,180 testable each; 0 off by more than 0.02). 2024 behaves the same (max 0.00092).

State vs Σ districts in 2025: never below. `all` is 1,850,404 vs 1,850,025: the gap is **379 students, exactly** the three 2025 school rows whose 7-digit district has no District row. These are 7820620 Discovery Regional HS (230), 7830648 Excelsior Village Academies (96) and 7830649 Rocky Creek Charter Academy (53). The source had the same first-year pattern in 2018 (6 codes) and 2019 (2 codes), so the gap reflects composition, not garbling. `native_american` (0.911) and `migrant` (0.960) ratios reflect suppressed district cells, as in 2024 (0.904 / 0.961).

### 4e: Dedup tie-break (Risk 5): N/A (no overlap years)

Each of the 22 files is one school year. 2025 has no duplicate keys (manifest `filtered_explicit` 0, grain uniqueness passes).

### Structure-doc 2025 claims tested against bronze

| Claim (bronze-data-structure.md) | Bronze result | Verdict |
|---|---|---|
| Header identical to 2024 (83 columns, same order) | `True 83` | HOLDS |
| District 231 / School 2,301 / State 1 | `[('District', 231), ('School', 2301), ('State', 1)]` | HOLDS |
| Empty count with a non-empty rate = 0; empty rate on a numeric/`TFS`-count row = 0; `TFS` rate on an empty-count row = 0 | 0 / 0 / 0 | HOLDS |
| Empty count: `ALL − sibling = 0` on 1,490 / 1,490 | 1490/1490 | HOLDS |
| Race partition closes on 239 / 239 | 239/239 | HOLDS |
| `TFS` count implies 1-9 on 37 / 40; the exceptions are MALE at 604/0183, 646/0205, 660/0307 (implied 11 / 12 / 17) | 37/40, same three rows and values | HOLDS |
| No explicit `0` in the 60 rate columns | 0 | HOLDS |
| 1-2 `TFS` tiers sum to 100 ± 0.15: 648 / 648 (published count), 3,560 / 3,560 (`TFS` count) | 648/648; 3560/3560 | HOLDS |
| Fully published triples sum to 100 within 0.1 | max \|sum − 100\| = 0.1 | HOLDS |
| Literal `0` counts: 4, all FEMALE | the 4 rows above | HOLDS |
| Empty count cells 4,411; empty cells per quintet (INDIAN 4,040 … NOT_ED 7,215 … MIGRANT 8,635) | identical for all 15 suffixes | HOLDS |
| `TFS` rate cells 1,265 / 1,561 / 3,333 / 3,079; `TFS` count cells 4,445 (INDIAN 1,624, ASIAN 1,058, MIGRANT 583, LEP 395, ALL 2 at 699/0207 and 714/0111, both `FIVE_ALL = 100`) | identical | HOLDS |
| NOT_ED empty on 1,443 rows (146 district / 1,297 school), `ED = ALL` on every one; state ED share 72.8% | 1,443 (146 / 1,297), all `ED = ALL`; 0.7277 | HOLDS |
| State row 1,850,404; 38.8 / 41.5 / 19.7; chronic 20.4; all four state partitions close | identical | HOLDS |
| Counts 0 – 1,850,404; school min non-zero count 10; rates 0.2 – 100.0 | identical | HOLDS |
| `_ALL` statistics table (count / `TFS` / mean / min / median / max for the five `_ALL` columns) | identical (e.g. SIX 2,515 / 18 / 42.6 / 1.2 / 43.4 / 59.6) | HOLDS |
| 3 state-charter districts dropped (7820121, 7820212, 7830310); 22 school keys new, 21 gone; every key in the rebuilt dims | identical; 0 missing from either dimension | HOLDS |
| "no new district codes" | No new **District rows**, but 3 new 7-digit codes appear on school rows (7820620, 7830648, 7830649) | IMPRECISE (Notes) |
| "3-digit (2,432 rows)" | 2,431 numeric 3-digit codes + the state row's `ALL` | IMPRECISE (counts `ALL`; Notes) |
| SHA-256 of all 22 files | all 22 match the checksum table | HOLDS |

## Validation Cross-Read

- `_validation.json` (2026-10-25T03:26:07Z, newer than the manifest's 03:21:32Z; transform mtime 03:20:50Z, so FRESH): **24 pass / 0 fail / 0 warning**. `contract_parquet_schema` (66 files), `contract_quality_sql` (17 checks), `grain_uniqueness` (`year, district_code, school_code, demographic`), `foreign_keys` (255 districts, 2,932 schools, 15 demographics) and `geography_nulling` ×3 all pass, as does `null_rate_spikes`.
- Contract: `version: 1.2.0` and `schema_hash` `9033e13d86bf30d8958b6deedc65f10eebc3bb5e4ce4547215e5726aa86ecd95`, both unchanged from `HEAD` and from the snapshot contract (which is identical to `HEAD`). The `git diff` touches only:
  - unversioned prose: 2023-2024 → 2023-2025; GOEWS naming; "11 rows" → "15 rows"; "21" → "22 bronze years"
  - derived fields: `example_queries` year 2025; `value_coverage` `last_year`/`rows`; `total_row_years` and `available_years` adding 2025
  - `source` / `source_url` (GOEWS)
  - the `gosa` tag → `governor's office of education and workforce strategy`, as in the 18 other education contracts already re-emitted with the GOEWS source
  - the `era8_published_count_rows_carry_all_rates` SQL bound `BETWEEN 2023 AND 2024` → `2025`, as ETL Consideration 21 requires

  None of these is a schema change, so the version stays correctly.
- **§4b masking audit (5b):**

| Helper | Manifest record | Verified | Contract | Guard |
|---|---|---|---|---|
| `_null_impossible_zero_num_students` | 15 · `impossible_zero_count_with_published_rates` · 2023-2025 | 5 + 6 unchanged from the snapshot (no `num_students` diff); the 2025 four re-derived independently (above) | `num_students` description and `null_meaning` say 5 / 6 / 4 and 15 | `unit: count` ≥ 0 |
| `_null_zero_population_placeholder_rates` (wide / tidy) and `_null_sub_threshold_zero_counts` | 22,228 ×3; 84,686 ×3 + 33,771; 84,686 (2005-2020 only) | No-ops on 2025 (Era 8 is excluded via `SUB_THRESHOLD_ZERO_ERAS`; 2025 has no count-0 row with a rate); earlier counts unchanged and value-identical in gold | unchanged | `zero_population_rates_null`, `tidy_era_no_zero_counts` (2011-2022), in-code order assertion |
| Era 8 decode (`reclassified`, not a mask) | 2025: 4,411 empty counts; 1,265 / 1,561 / 3,333 / 3,079 `TFS` rates | recounted from raw bronze, identical | `null_meaning` / descriptions / notes | residue + whole-row guards (`_guard_era8_cells`); `era8_published_count_rows_carry_all_rates` now spans 2023-2025 |

- **§15b coverage judgment (5c):** adequate for 2025. The checks that matter for the new year now cover it (`era8_published_count_rows_carry_all_rates` to 2025; `zero_population_rates_null` and the state race/gender partitions are unbounded and pass on 2025). Optional hardening, not required: in gold, 2023-2025 satisfy "rates NULL ⇔ `num_students = 0`" exactly. There are 0 rows with a NULL count and a NULL rate, and 0 rows with some rates NULL but not all. The authored check covers only `num_students > 0`. Writing it as `num_students IS DISTINCT FROM 0` would also pin the 13,369 suppressed-count rows (4,465 / 4,455 / 4,449). The in-transform `_guard_era8_cells` already enforces this at the raw-cell level.
- **v1 parity (5d)**, skill snippet output verbatim:

```
DIFFERS from v1
  v1:  de95a2d8f09e8af21bb83566b464682b9f686bdf9a5eda236b9e8ba0664db981
  now: ddf39e128740905f6064f4b68d75e80b09d04dc0876afa36eff9c42dd19f2dc4
```

  Explained. v1 predates the `student_count` → `num_students` rename, the three §4b masks, the explicit 2004 block drop and the Era 8 decode (all accounted for in the 2026-09-05 review). The pre-refresh snapshot hashes to `65e06e26a93660e00c5d5d97f3094b3c75fdde415c62fb1c5a279724dceba512`, exactly the `topic-status.yaml` baseline (`approved_at: 2026-09-05`). Today's hash differs from that baseline only through the three new `year=2025` files and the three 1-ULP-noise state files (next section). Re-approval is needed to re-baseline.

## Cross-Era Consistency

- **Regression vs the pre-refresh snapshot (2004-2024).** Rows per (year, detail level) are identical for every year. The only count differences are the new 2025 partitions (states 15, districts 3,465, schools 34,515). On natural keys there are 0 keys only in new and 0 only in old; 768,195 matched keys. `num_students` and `chronically_absent_rate` are identical. The NULL pattern is identical in all five metrics. By file: 60 of 63 parquet files are byte-identical; the 3 that differ hold **6** rate cells that differ by ≤ 1.1102e-16:
  - 2016 state `economically_disadvantaged` six (`'35'`)
  - 2019 state `white` five (`'48.6'`) and `students_with_disabilities` six (`'37.7'`)
  - 2020 state `all` five (`'60.7'`), `asian_pacific_islander` five (`'76.4'`) and over_15 (`'3.1'`)
- **Cause of the float noise, verified.** Each bronze string is a plain 1-decimal value. Polars' `/ 100.0` gives either the correctly rounded quotient or its 1-ULP neighbour, depending on where the row falls in the chunk layout. With the shared reader, the 2020 file arrives in 166 chunks at 10 threads and 17 at `POLARS_MAX_THREADS=1`. The state row (the file's last row, index 2,492) then decodes to `0.607` vs `0.6070000000000001`. Rechunking gives `0.6070000000000001` in both, matching the old gold. The transform agent's attribution (thread-count-dependent chunking in the shared reader path) is correct; its count (5) is one short.
- **Why the noise does not matter.** Both values round to the published 3 decimals; no consumer can see it; no quality check is near it. Its only effect is that gold is not byte-reproducible across machines or thread counts, so a re-run elsewhere would change `approved_gold_sha256`. Drift detection hashes files on disk and does not re-run transforms, so this changes nothing today (see Notes for a shared-code follow-up).
- **Era-boundary and year-over-year continuity (state `all` row).** 2024 → 2025: `num_students` 1,867,876 → 1,850,404 (×0.991); five .364 → .388; six .419 → .415; over_15 .217 → .197; chronic .218 → .204. These continue the post-2022 recovery. The only >1.5× adjacent moves anywhere are 2020 → 2021 (over_15 ×2.49, chronic ×2.32, the pandemic shift, persisting rather than reverting). No >10× jump. The state demographic counts move by at most 0.888× (`not_economically_disadvantaged`, consistent with the documented rise in the ED share to 72.8%) and 1.04× (`asian_pacific_islander`).
- **Cross-year NULL sweep (3c).** `FLAG chronically_absent_rate: ~100% NULL only in [2004 … 2017]`, which is expected and pinned (`chronically_absent_rate_null_through_2017`). No other column has a ~100%-NULL year. 2025 NULL shares: `num_students` 11.7% (4,445 `TFS` + 4 masked = 4,449); rates 11.6% (the 4,411 empty-count rows); 2023-2024 read 11.8 / 11.7% and 10.6 / 10.6%. The 2025 rate-NULL rise tracks the NOT_ED empty-cell rise.
- **Whole-entity `100 / 0 / 0` screen.** No 2025 district publishes 100/0/0 on every one of its rows (screen: districts with ≥ 30 populated rows); the only such case in any year remains DeKalb 2014. Seven 2025 `all` rows with ≥ 100 students read 1.0 / 0 / 0 / 0. These are residential treatment centers (625/0107, 633/0807, 644/0707, 648/0507, 721/0107; most recur from 2023-2024) and two virtual schools (611/1311 VIP Academy, 628/0606 iGrad Virtual Academy). That is in line with 4-20 such rows per year since 2004 and extreme but conceivable.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | `_require_columns` covers all 75 metric columns on the 2025 file; the manifest lists all 83 columns |
| Era routing | PASS | 2025 → `era_8_tidy_rpt` by column signature (`#RPT_NAME` present); same path as 2023-2024 |
| Filter logic logged + justified | PASS | Nothing filtered in 2025; 2004 / 2009 records unchanged |
| Normalization map completeness | PASS | 2025 adds no label; 0 unmapped; 100% cell-level verification via the independent decode |
| `strict=False` casts | PASS | 0 residue tokens in 2025; the Era 8 path uses `_era8_*_expr` behind a residue hard-stop |
| Dedup keys + tie-break | PASS | No 2025 duplicates; collision guard ran |
| Year extraction | PASS | `LONG_SCHOOL_YEAR` `2024-25` → 2025 = filename year (asserted) |
| Code change in this refresh | PASS | The AST diff vs `HEAD` that ignores docstrings shows only the `write_data_dictionary()` call changed (prose + the `BETWEEN 2023 AND 2025` bound) |
| §4b masks (Step 5b) | PASS | Impossible-count mask fires on exactly the 4 documented 2025 rows; the sub-threshold mask correctly excludes Era 8; ledger counts recompute exactly |
| Run-to-run float determinism | LOW (non-blocking, shared code) | 1-ULP noise from chunk-dependent division (see Cross-Era); not an accuracy issue |

## Required Fixes

### Fix 1: The served `limitations` says small-population subgroups are "mostly NULL from 2011 on", which is false for 2023-2025

- **Severity**: MEDIUM
- **Issue**: The contract's `limitations` (served on the REST schema endpoint, by MCP `describe_dataset` and to Data Talk) reads: "Small-population subgroups (notably native_american and migrant) are therefore mostly NULL from 2011 on." That holds for 2011-2022, where the count and every rate are suppressed together. Under the Era 8 encoding the transform itself decodes, it is wrong for 2023-2025:
  - `native_american` counts are mostly `TFS` (NULL), but its rates are published on about 68% of rows.
  - `migrant` is mostly a real zero-student subgroup (count 0, rates undefined), with suppressed counts on only about 23% of rows.

  A grounded answer that native_american attendance rates are "mostly suppressed" in 2025 would be wrong. The sentence predates the refresh (it came with the 1.2.0 Era 8 decode); the refresh extends it to 2025.
- **Evidence**: Bronze doc, Corrections §1: "**An empty count cell is a zero-student subgroup (real 0).**" and "**`TFS` in a count cell is the suppressed 1-9 count.**". The 2025 profile: MIGRANT empty cells "8,635" (1,727 rows), and "`STUDENT_COUNT_INDIAN` 1,624" `TFS` (rates published beside them, e.g. 601/0177 `ASIAN` `TFS,'42.9','57.1',TFS,TFS`). Gold, 2023 / 2024 / 2025:
  - `native_american`: `num_students` NULL 62.6 / 63.6 / 64.1%; `five_or_fewer` NULL 33.2 / 32.3 / **31.9%**
  - `migrant`: `num_students` NULL 24.1 / 22.3 / **23.0%**; count = 0 on ~68% of rows; rates NULL 68.0 / 68.8 / 68.2%
  - for comparison, 2018-2022 read 96.1-96.6% (native_american) and 91.4-92.3% (migrant) NULL in every column
- **Location**: `_emit_contract_and_readme()` → the `limitations=` string in `transform.py` (the "Small-population subgroups … mostly NULL from 2011 on." sentence).
- **Suggested fix**: Scope the sentence by era, for example: "Small-population subgroups (notably native_american and migrant) are mostly NULL in 2011-2022, where the count and every rate are suppressed together. In 2023-2025 they split: a suppressed (TFS) count sits under published rates (native_american: count NULL on about 64% of rows, rates published on about 68%), and a zero-student subgroup reads num_students = 0 with NULL rates (migrant: about 68% of rows)." Re-run the transform. The change is prose only, so no version bump and no gold change; the gold hash must still be re-baselined at re-approval for 2025.

## Notes

- Contract `version` 1.2.0; `schema_hash` `9033e13d86bf30d8958b6deedc65f10eebc3bb5e4ce4547215e5726aa86ecd95`; validation 24 pass / 0 fail / 0 warning; 66 parquet files; 806,190 gold rows.
- **Float noise, shared follow-up (not this topic's fix).** `src/utils/readers.py` / any transform dividing a multi-chunk frame by a scalar can produce 1-ULP results that depend on the thread count. If byte-reproducible gold across machines matters for drift baselines, the shared fix would be either to rechunk after `read_bronze_file`, or to round the ÷100 percentage conversion to a fixed number of decimals (12 is ample) in a shared helper.
- **Structure-doc imprecisions** (not served; for the next bronze-doc touch):
  1. "no new district codes" in the 2025 entity changes. There are no new District **rows**, but three new 7-digit codes appear on school rows with no district aggregate: 7820620 Discovery Regional High School, 7830648 Excelsior Village Academies and 7830649 Rocky Creek Charter Academy (379 students). They are all in the districts dimension.
  2. "3-digit (2,432 rows)" counts the state row's `ALL` sentinel; the numeric 3-digit codes number 2,431.
- **Optional contract sentence** (could ride along with Fix 1). In 2025, as in 2018 and 2019, a few first-year state-charter schools have school rows but no district row. A district-to-state roll-up of `all` therefore comes up 379 students (0.02%) short in 2025.
- **Prior judgment calls carried forward, not re-raised.** The 2026-09-05 review's Judgment Calls 2 and 3 were open when the topic was re-approved on 2026-09-05. Call 2 was DeKalb 2014 and district 639 in 2004 publishing 100 / 0 / 0 for the whole district. Call 3 was the 2004 `5 or Fewer Days Absent Female` column being blank in all 2,243 rows. Neither is in the contract prose, and neither year is touched by this refresh. Judgment Call 1 was resolved by option (a): the "structural zeros" sentence is in `limitations`. The 2026-09-05 Fixes 1-3 (Era 8 decode, `TFS`-rate decode, co-null checks) are all in place and verified on 2025.
- The contract `null_meaning` for `num_students` still opens "Suppressed by GOSA (fewer than 10 students)" while covering the 2025 file GOEWS published. That is publisher naming only, not a data contradiction.
- The Codex and Kimi reviews were not consulted.

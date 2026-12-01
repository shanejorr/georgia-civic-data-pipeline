# Data Review: ccrpi_progress

**Date**: 2026-09-03
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Gold is a value-exact projection of bronze: an independent full-join reconciliation of all 8 bronze files against gold (365,558 rows, every row matched, 0 rows only-in-bronze or only-in-gold) found **0 discrepancies across all 7 value columns** (`ccrpi_flag`, `indicator_score`, `indicator_target`, and the four Era B `pct_*` bands), every categorical map entry is semantically right, and every extreme-row, ordinary, and suppression trace matched. v1 parity: **DIFFERS**, fully explained — commit `38f21e24` (2026-06-24, "refactor(naming): standardize dataset & column names") renamed the gold column `target` → `indicator_target` and replaced the approved baseline hash in the same commit; `compute_gold_sha256` hashes parquet bytes, so the rename alone changes the hash, and the current hash equals today's approved baseline. One MEDIUM Required Fix: the topic's most obvious cross-column invariant — `ccrpi_flag = green` ⇔ `indicator_score >= indicator_target` (holds on all 7,258 flagged rows, 0 exceptions) — is asserted in the served contract prose but authored nowhere as a quality check.

## Manifest Verification

### Categorical map table

| Column | Entries | Bronze values seen | Unmapped | Status |
|---|---|---|---|---|
| `ccrpi_flag` | 3 | 3 (`G`, `R`, `Y`; `NA` nulled on read) | 0 | PASS |
| `demographic` | 13 (effective alias slice) | 14 raw labels = 13 distinct after strip+upper | 0 | PASS |
| `grade_cluster` | 3 | 3 (`E`, `H`, `M`) | 0 | PASS |
| `indicator` | 8 (7 Era A + 1 Era B implicit) | 8 | 0 | PASS |

**2a Completeness.** I re-listed every distinct value of `GRADE CLUSTER`, `REPORTING LABEL`, `INDICATOR`, and `FLAG` per bronze file (raw read, `keep_default_na=False`). Every value in every year appears in the manifest's `bronze_values_seen`; nothing documented in `bronze-data-structure.md` was missed. Per-year label sets match the structure doc exactly: 2018 `American Indian/Alaskan` / `Asian/Pacific Islander` / `Students With Disability`; 2019 `American Indian / Alaskan Native` / `Asian / Pacific Islander` / `Students with Disability`; 2023-2025 `American Indian/Alaskan Native` / `Asian/Pacific Islander` / `Students With Disability`; 2020-2022 `English Learners` only. Indicator labels per year match the doc's table (2018 `ELA Growth`/`Mathematics Growth`/`ELP Progress`; 2019-2020 `English Language Arts`/`Mathematics`/`Progress Towards Language Proficiency`; 2023-2025 `...English Language Proficiency`).

**2b Correctness — every map entry.**

`ccrpi_flag` (bronze `FLAG`):

| Bronze | Gold | Correct? |
|---|---|---|
| `G` | `green` | YES — semantic check: all 5,018 green rows have `indicator_score >= indicator_target` (min gap 0.00, max +72.75) |
| `Y` | `yellow` | YES — all 154 yellow rows have score < target (gap −0.04 … −42.36) |
| `R` | `red` | YES — all 2,086 red rows have score < target (gap −0.07 … −71.58) |

`demographic` (bronze `REPORTING LABEL`, strip+upper, via shared `DEMOGRAPHIC_ALIASES`):

| Bronze (upper) | Gold | Correct? |
|---|---|---|
| `ALL STUDENTS` | `all` | YES |
| `ASIAN/PACIFIC ISLANDER` | `asian_pacific_islander` | YES — combined bucket; no separate Asian or Pacific Islander label exists in any of the 8 files (2a listing) |
| `ASIAN / PACIFIC ISLANDER` (2019 spacing) | `asian_pacific_islander` | YES |
| `BLACK` | `black` | YES |
| `HISPANIC` | `hispanic` | YES |
| `WHITE` | `white` | YES |
| `MULTI-RACIAL` | `multiracial` | YES |
| `AMERICAN INDIAN/ALASKAN` (2018, no "Native") | `native_american` | YES |
| `AMERICAN INDIAN / ALASKAN NATIVE` (2019) | `native_american` | YES |
| `AMERICAN INDIAN/ALASKAN NATIVE` (2023-2025) | `native_american` | YES |
| `ECONOMICALLY DISADVANTAGED` | `economically_disadvantaged` | YES |
| `STUDENTS WITH DISABILITY` (covers both `With`/`with` casings) | `students_with_disabilities` | YES |
| `ENGLISH LEARNERS` | `english_learners` | YES |

`grade_cluster` (bronze `GRADE CLUSTER`):

| Bronze | Gold | Correct? |
|---|---|---|
| `E` | `elementary` | YES |
| `M` | `middle` | YES |
| `H` | `high` | YES |

`indicator` (bronze `INDICATOR`, Era A; constant for Era B):

| Bronze | Gold | Correct? |
|---|---|---|
| `ELA GROWTH` (2018) | `english_language_arts_growth` | YES |
| `MATHEMATICS GROWTH` (2018) | `mathematics_growth` | YES |
| `ELP PROGRESS` (2018) | `progress_towards_elp` | YES |
| `ENGLISH LANGUAGE ARTS` (2019, 2023-2025) | `english_language_arts_growth` | YES — the Progress component measures year-over-year growth; the structure doc confirms 2018 `ELA Growth` = 2019+ `English Language Arts`, and the state-level series is continuous (82.99 → 82.98 → 83.62 → 84.14 → 83.92) |
| `MATHEMATICS` (2019, 2023-2025) | `mathematics_growth` | YES — state series 83.0 → 82.89 → 83.84 → 85.38 → 85.91 |
| `PROGRESS TOWARDS LANGUAGE PROFICIENCY` (2019, 2020) | `progress_towards_elp` | YES |
| `PROGRESS TOWARDS ENGLISH LANGUAGE PROFICIENCY` (2023-2025) | `progress_towards_elp` | YES |
| `PROGRESS TOWARDS ELP RATE` (Era B implicit; sheet has no Indicator column) | `progress_towards_elp` | YES — and provably the same measure: on every Era B row the composite equals `100 × (0.5·moved_less_than_one + 1.0·moved_one + 1.5·moved_more_than_one)` capped at 100, within 0.01 (3,111/3,111 rows within 0.02; max |dev| 0.01), i.e. the CCRPI ELP-progress weighting |

**2c Contract cross-check.** `gold_values_produced` equals the contract `enum` for all four columns (`demographic` 10 keys; `grade_cluster` 3; `indicator` 3; `ccrpi_flag` 3 — `green_star` correctly absent, never in bronze).

**2d Unmapped.** `unmapped_count = 0` for all four columns.

**2e Asian / Pacific Islander (Risk 1): PASS — explicit combined bronze label.** Snippet output verbatim:

```
Race buckets present: ['asian_pacific_islander', 'black', 'hispanic', 'multiracial', 'native_american', 'white']
indicator_score: year=2025 total=509.5 race_sum=3149.82 ratio=6.1822 -> OK
```

The count math test is not meaningful here (the only summable metric is a score/average, not a count) — structural evidence instead: the bronze doc grep returns only the combined `Asian/Pacific Islander` / `Asian / Pacific Islander` labels (no NHPI/Native Hawaiian label anywhere), and my per-year raw listing shows exactly one Asian-family label in every file. Gold emits `asian_pacific_islander`, never `asian`. Convention correct.

**2f Mutual exclusivity (Risk 6): PASS — single convention.** Gold `demographic` contains neither `asian` nor `pacific_islander` (checked: `none`); only the rollup key is published.

### Row-count reconciliation

| Year | Era | Bronze (manifest) | Bronze (my raw read) | Gold | Filtered | Factor |
|---|---|---|---|---|---|---|
| 2018 | A | 87,480 | 87,480 | 87,480 | 0 | 1.0 |
| 2019 | A | 65,898 | 65,898 | 65,898 | 0 | 1.0 |
| 2020 | A (ELP-only) | 3,148 | 3,148 | 3,148 | 0 | 1.0 |
| 2021 | B | 2,674 | 2,674 | 2,674 | 0 | 1.0 |
| 2022 | B | 2,721 | 2,721 | 2,721 | 0 | 1.0 |
| 2023 | A | 67,452 | 67,452 | 67,452 | 0 | 1.0 |
| 2024 | A | 68,187 | 68,187 | 68,187 | 0 | 1.0 |
| 2025 | A | 67,998 | 67,998 | 67,998 | 0 | 1.0 |
| **Total** | | **365,558** | **365,558** | **365,558** | 0 | 1.0 |

Assessment: 1:1 row preservation in every year (no unpivot, no placeholder filtering — every bronze row is a gold row). 3b: sum of gold parquet rows = 365,558 = manifest `total_gold`. All 8 expected years present, matching the structure doc. Detail-level split per year (state/district/school): 2018 90/16,900/70,490; 2019 63/13,419/52,416; 2020 3/645/2,500; 2021 3/525/2,146; 2022 3/530/2,188; 2023 63/14,238/53,151; 2024 63/14,742/53,382; 2025 63/14,742/53,193 — the state counts equal the structure doc's per-year `All Systems` counts exactly.

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| `School Year` | `year` (cross-checked against filename year by `_check_sheet_year`; single value per file, verified all 8) | MAPPED |
| `System ID` | `district_code` (`ALL`/state → NULL, zfill(3); 7-digit charters untouched) | MAPPED |
| `System Name` | — (used only for state detection `All Systems`; name lives in districts dim) | CORRECTLY EXCLUDED |
| `School ID` | `school_code` (`ALL`/aggregate → NULL, zfill(4): 2020 `103`→`0103`, 2022 `194`→`0194` traced) | MAPPED |
| `School Name` | — (used only for `All Schools` detection; name in schools dim) | CORRECTLY EXCLUDED |
| `Grade Configuration` | — (school attribute; required by `_require_columns` then dropped by `select(STANDARD_COLUMNS)`) | CORRECTLY EXCLUDED |
| `Grade Cluster` | `grade_cluster` | MAPPED |
| `Reporting Label` | `demographic` | MAPPED |
| `Indicator` (Era A) | `indicator` (Era B: constant `progress_towards_elp`) | MAPPED |
| `Indicator Score` (A) / `Progress Towards ELP Rate` (B) | `indicator_score` | MAPPED |
| `Target` (A) | `indicator_target` (doc proposed `target`; canonical vocabulary maps `target` → `indicator_target`, consistent with `ccrpi_content_mastery` / `ccrpi_graduation_rate`) | MAPPED |
| `Flag` (A) | `ccrpi_flag` (doc proposed `flag`; §16 canonical `ccrpi_flag`) | MAPPED |
| `No Positive Movement` (B) | `pct_no_positive_movement` (÷100) | MAPPED |
| `Moved Less Than One Band` (B) | `pct_moved_less_than_one_band` (÷100) | MAPPED |
| `Moved One Band` (B) | `pct_moved_one_band` (÷100) | MAPPED |
| `Moved More Than One Band` (B) | `pct_moved_more_than_one_band` (÷100) | MAPPED |

Every gold column traces to a bronze column (no fabrication). Era-absent columns are typed NULLs (Era A: the four bands; Era B: `indicator_target`, `ccrpi_flag`). Both rename maps are guarded by `_require_columns` and cover all 12 (A) / 13 (B) headers — no typo (every header canonicalizes to the era signature and all 8 files routed to the correct era in `files_processed`).

**Contract prose fidelity (contradictions only).** Checked `purpose`, `limitations`, every column `description`/`null_meaning`, and every quality-check description against the bronze doc and my raw reads: year range 2018-2025/8 files; `100.00+` counts (2023: 4,131; 2021: 202; 2022: 466 — my sweep reproduces these exactly); suppression markers `NA`/`TFS`; 0-100 score scale vs 0-1 bands; combined Asian/PI convention; target/flag scope (EL × ELP × {2018, 2019, 2023-2025}); ELP demographic coverage (10 groups in 2018 only: 25,620 = 10 × 2,562 rows; 2019+ EL only); `indicator_target` observed range 5.74-90; Era A minimum 3.13; band partition max deviation 0.0002 (reproduced). **No contradictions.** One under-statement noted in NEEDS_JUDGMENT (Judgment Call 2).

## Value-Level Spot Checks

Bronze read independently with pandas `dtype=str, keep_default_na=False` (markers verbatim). All row identifiers are (file year, `SYSTEM ID`/`SCHOOL ID`, cluster, label, indicator).

**Residual non-numeric sweep (all 8 files, all metric columns).** The ONLY non-numeric strings anywhere are `NA`, `TFS`, and `100.00+`: 2018 score `NA` 46,541 / `TFS` 38, target `NA` 85,049 / `TFS` 1,197; 2019 score `NA` 11,024 / `TFS` 17,837, target `NA` 64,548; 2020 score `NA` 470 / `TFS` 1,185, target `NA` 3,148; 2021 all four bands `TFS` 1,136, rate `TFS` 1,136 + `100.00+` 202; 2022 bands `TFS` 1,148, rate `TFS` 1,148 + `100.00+` 466; 2023 score `100.00+` 4,131 / `NA` 17,705 / `TFS` 16,130, target `NA` 64,807 / `TFS` 1,073; 2024 score `NA` 17,984 / `TFS` 16,113, target `NA` 65,488 / `TFS` 1,022; 2025 score `NA` 12,089 / `TFS` 18,021, target `NA` 65,263 / `TFS` 1,029. So `strict=False` can NULL nothing except the intended markers. Every gold NULL count per year equals the corresponding `NA`+`TFS` count (e.g. 2024 `indicator_score` null 34,097 = 17,984 + 16,113; 2021 `indicator_score` null 1,136).

### 4a Extreme-row traces (global min / max per metric) — all MATCH

| Metric / extreme | Bronze (file, row, value) | Expected | Gold | Verdict |
|---|---|---|---|---|
| `indicator_score` MIN 0.0 | 2021, `761`/`0373` King Middle School, M, `PROGRESS TOWARDS ELP RATE` = `0.00`, bands `100.00`/`0.00`/`0.00`/`0.00` | 0.0; bands 1.0/0/0/0 | 0.0; 1.0/0.0/0.0/0.0 | MATCH (genuine: 100% no positive movement) |
| `indicator_score` MAX 100 (plain) | 2018, `601`/`0103` Appling County High, H, `ALL Students`, `Mathematics Growth`, `INDICATOR SCORE` = `100`, TARGET `NA`, FLAG `NA` | 100.0, NULL, NULL | 100.0, NULL, NULL | MATCH |
| `indicator_score` MAX via `100.00+` (2023) | 2023, `601`/`103` Appling County High, H, `ALL Students`, `Mathematics`, `100.00+` | 100.0 | 100.0 (`all` row) | MATCH |
| `indicator_score` MAX via `100.00+` (Era B) | 2022, `741`/`194` Hollis Hand Elementary, E, rate `100.00+`, bands `16.67`/`10`/`20`/`53.33` | 100.0; 0.1667/0.10/0.20/0.5333 | 100.0; 0.1667/0.1/0.2/0.5333 | MATCH |
| `indicator_score` Era A MIN 3.13 | 2023, `675`/`603` Luella Middle, M, English Learners, ELP, score `3.13`, TARGET `TFS`, FLAG `NA` | 3.13, NULL, NULL | 3.13, NULL, NULL | MATCH |
| `indicator_target` MIN 5.74 | 2024, `675`/`603` Luella Middle, M, English Learners, ELP, score `24`, TARGET `5.74`, FLAG `G` | 24.0, 5.74, green | 24.0, 5.74, green | MATCH |
| `indicator_target` MAX 90 | 2018, `602`/`0187` Willacoochee Elementary, E, English Learners, `ELP Progress`, score `100`, TARGET `90`, FLAG `G` | 100.0, 90.0, green | 100.0, 90.0, green | MATCH |
| `pct_no_positive_movement` MIN 0 | 2021, `634`/`0291` Nicholls Elementary, E, `0.00`/`6.67`/`40.00`/`53.33`, rate `100.00+` | 0/0.0667/0.40/0.5333; 100 | 0.0/0.0667/0.4/0.5333; 100.0 | MATCH |
| `pct_no_positive_movement` MAX 1.0 | same row as `indicator_score` MIN (King Middle 2021, `100.00`) | 1.0 | 1.0 | MATCH |
| `pct_moved_less_than_one_band` MIN 0 | 2021, `608`/`0104` Clear Creek Elementary, E, `31.25`/`0.00`/`25.00`/`43.75`, rate `90.63` | 0.3125/0/0.25/0.4375; 90.63 | 0.3125/0.0/0.25/0.4375; 90.63 | MATCH |
| `pct_moved_less_than_one_band` MAX 0.5294 | 2021, `721`/`2054` Glenn Hills Elementary, E, `29.41`/`52.94`/`0.00`/`17.65`, rate `52.95` | 0.2941/0.5294/0/0.1765; 52.95 | 0.2941/0.5294/0.0/0.1765; 52.95 | MATCH |
| `pct_moved_one_band` MIN 0 | 2021, `608`/`0105` Adairsville High, H, `80.00`/`6.67`/`0.00`/`13.33`, rate `23.34` | 0.80/0.0667/0/0.1333; 23.34 | 0.8/0.0667/0.0/0.1333; 23.34 | MATCH |
| `pct_moved_one_band` MAX 0.55 | 2021, `676`/`0102` C. B. Watson Primary, E, `20.00`/`10.00`/`55.00`/`15.00`, rate `82.50` | 0.20/0.10/0.55/0.15; 82.5 | 0.2/0.1/0.55/0.15; 82.5 | MATCH |
| `pct_moved_more_than_one_band` MIN 0 | 2021, `601`/`0103` Appling County High, H, `65.22`/`8.70`/`26.09`/`0.00`, rate `30.44` | 0.6522/0.087/0.2609/0; 30.44 | 0.6522/0.087/0.2609/0.0; 30.44 | MATCH |
| `pct_moved_more_than_one_band` MAX 0.9333 | 2021, `636`/`0398` Parkway Elementary, E, `6.67`/`0.00`/`0.00`/`93.33`, rate `100.00+` | 0.0667/0/0/0.9333; 100 | 0.0667/0.0/0.0/0.9333; 100.0 | MATCH |

Overage accounting: gold `indicator_score == 100` counts are 2021: 202, 2022: 466 (= exactly the `100.00+` counts; there are 0 plain `100` cells in Era B) and 2023: 4,382 = 4,131 `100.00+` + 251 plain `100` — the marker mapping neither loses nor invents ceiling values.

### 4b Ordinary traces (one entity per era, every year, all columns) — all MATCH

- **2018 (Era A, 10-group ELP year)** — STATE row (`SYSTEM ID` `ALL`, `All Systems`), E, `Hispanic`: bronze `ELA Growth` `84.26` / `Mathematics Growth` `85.83` / `ELP Progress` `100`, TARGET `NA`, FLAG `NA` → gold (district_code NULL, school_code NULL) `hispanic`/`elementary`: ELA growth 84.26, math growth 85.83, ELP 100.0, target NULL, flag NULL. MATCH.
- **2019 (Era A, drifted labels)** — SCHOOL `601`/`103` Appling County High, H: `Asian / Pacific Islander` ELA `TFS`, Math `TFS` → gold `0103` `asian_pacific_islander` both NULL; `Students with Disability` ELA `83.34`, Math `87.51` → gold `students_with_disabilities` 83.34 / 87.51; `English Learners` ELA/Math/ELP all `TFS`, TARGET `NA` → gold three NULL score rows, no target/flag. MATCH.
- **2020 (Era A, ELP-only)** — DISTRICT `644` DeKalb (`SCHOOL ID` `ALL`), E: `Progress Towards Language Proficiency` `100`, TARGET `NA`, FLAG `NA` → gold `644`/NULL `english_learners`/`elementary`/`progress_towards_elp` 100.0, target NULL, flag NULL. SCHOOL `601`/`103`, H: `52.94` → gold `0103` 52.94. MATCH.
- **2021 (Era B, all-String file)** — STATE row (`SYSTEM ID` literal `ALL`), M: `59.52`/`9.36`/`15.13`/`15.99`, rate `43.80` → gold NULL/NULL, 0.5952/0.0936/0.1513/0.1599, score 43.8, target NULL, flag NULL. Charter SCHOOL `7820108`/`0108` Mountain Education Charter High, H: `45.16`/`14.52`/`27.42`/`12.90`, rate `54.03` → gold `7820108` (7-digit preserved) `0108`: 0.4516/0.1452/0.2742/0.129, 54.03. MATCH.
- **2022 (Era B, unpadded ids)** — DISTRICT `644` DeKalb (`ALL`), E: `19.63`/`15.86`/`24.87`/`39.64`, rate `92.26` → gold 0.1963/0.1586/0.2487/0.3964, 92.26. SCHOOL `741`/`194` Hollis Hand, E → gold `0194` (see 4a). MATCH.
- **2023 (Era A)** — DISTRICT `660` Fulton, M, `ALL Students`: ELA `89.36`, Math `88.36` → gold 89.36 / 88.36; `English Learners` ELP `52.49`, TARGET `61.55`, FLAG `R` → gold 52.49, 61.55, `red`. MATCH.
- **2024 (Era A)** — SCHOOL `756`/`195` Wilcox County Elementary, E, `Students With Disability`, `Mathematics` `78.96` → gold `0195` `students_with_disabilities`/`mathematics_growth` 78.96. SCHOOL `601`/`195` Appling County Middle, M, EL ELP `37.85`, TARGET `39.56`, FLAG `R` → gold 37.85, 39.56, `red`. MATCH.
- **2025 (Era A)** — SCHOOL `7820120`/`120` Georgia Cyber Academy (charter), E, `Multi-Racial`, ELA `66.23` → gold `7820120`/`0120` `multiracial` 66.23. SCHOOL `608`/`190` Red Top Middle, M, EL ELP `70.24`, TARGET `70.93`, FLAG `Y` → gold 70.24, 70.93, `yellow`. MATCH.

### 4c Sentinel year-attribution (Risk 3): N/A

Year literals in transform.py are only the `SHEET_NAME_BY_YEAR` lookup keys and prose. `year` comes from the filename (`extract_year_from_filename` → 2018…2025 for all 8 names, verified) and is asserted equal to the sheet's single `School Year` value (`_check_sheet_year`); my raw read confirms each file carries exactly one `SCHOOL YEAR` value equal to its filename year (2021's is the string `'2021'`). No year-bearing strings are parsed from data cells.

### 4d Aggregate-row feasibility screen (aggregates come from bronze) — PASS

District rows vs their school rows, per (year, district, demographic, cluster, indicator): a district value can only be bounded by its visible schools when no school row is suppressed. Among **fully-visible groups** the district value lay inside `[min, max]` of its schools in **23,522/23,522** cases for `indicator_score` and **266/266** for each of the four Era B bands (0 violations). Among groups with suppressed schools, 8.3% (score) / ~18% (bands) fall outside — expected, since suppressed small-N schools are exactly where extreme values hide. State rows vs district rows: **331/331** `indicator_score` groups inside `[min, max]` of districts, 0 violations. Column-swap screen: in every Era A year the EL×ELP `indicator_target` distribution is distinct from the score (target means 77.67/83.34/75.89/75.00/77.24 vs score 87.79/84.91/78.50/79.51/79.55; 497–933 rows per year sit at the 90 target cap), so no score/target swap. The transform derives no aggregate rows and applies no `.mean()`.

### 4e Dedup tie-break (Risk 5): N/A

`files_processed` shows exactly one file per year (8 files, 8 years) — no overlap years. Bronze natural key `(year, district_code, school_code, demographic, grade_cluster, indicator)` is unique within every file (0 duplicate keys in all 8, my independent check), so `deduplicate_by_detail_level(sort_col="indicator_score")` is inert.

### 4f Suppression semantics — all MATCH

| Marker | Bronze | Gold |
|---|---|---|
| `TFS` in `Indicator Score` (Era A) | 2024, `601`/`103` Appling County High, H, `Asian/Pacific Islander`, `Mathematics`: `TFS`, TARGET `NA`, FLAG `NA` | score NULL, target NULL, flag NULL |
| `TFS` in `Indicator Score` (2018, only 38 cells) | 2018, `625`/`0512` Rice Creek School, E, `American Indian/Alaskan`, `ELA Growth`: `TFS` | `native_american` score NULL |
| `TFS` in `Target` with numeric score | 2023, `675`/`603` Luella Middle, EL ELP: score `3.13`, TARGET `TFS`, FLAG `NA` | 3.13, target NULL, flag NULL |
| `NA` in `Target`/`Flag` (not applicable) | every ELA/Math row, e.g. 2024 Wilcox `756`/`195` SWD Math `78.96`/`NA`/`NA` | 78.96, NULL, NULL |
| Era B all-`TFS` row | 2022, `7830613` State Charter Schools II- Brookhaven, M (`ALL`): all five cells `TFS` | all five metrics NULL (district row) |
| Era B all-`TFS` school row | 2021, `601`/`5050` Fourth District Elementary, E: all five `TFS` | all five NULL |

Suppression is all-or-nothing in Era B (contract check `band_movement_suppression_all_or_nothing` passes); rows are preserved (row counts 1:1).

## Validation Cross-Read

`_validation.json` (2026-07-17T01:06:58Z): **passed = true; 21 pass / 0 fail / 0 warning.** `contract_parquet_schema` (24 files), `contract_quality_sql` (20 checks), `grain_uniqueness`, `foreign_keys` (district_code → districts: 242 keys; school_code → schools: 2,411 keys; demographic → demographics: 10 keys — all resolve), geography nulling ×3, percentage_scale, id_formatting, null_rate_spikes — all pass. Contract `schema_hash`: `b319ac004bb30ea44d0fa6225397ebe585293af5eae3d8abaa5afd7e09d645e8` (contract `version: 1.1.0`).

**5b §4b masking audit.** transform.py defines no `_null_*` helper and the manifest has no `masked_values` / `read_loss` / `reclassified` section (absent = zero events). The only value rewrite is `100.00+` → 100 (documented in `indicator_score`'s description with exact counts, and bounded by `value_min 0` / `value_max 100`). The residual sweep above proves the `strict=False` casts NULL nothing beyond `NA`/`TFS`. No unrecorded masks. PASS.

**5c §15b coverage judgment.** The 20 authored checks cover the band partition (sum = 1), all-or-nothing Era B suppression, Era-B-only bands, target/flag scoping to ELP × EL × {2018, 2019, 2023-2025}, and ELP-only-year composition. **Missing:** the flag's defining invariant — `green` ⇔ `indicator_score >= indicator_target`, `yellow`/`red` ⇒ score < target, and a flag never appears without both score and target. This holds on 100% of the 7,258 flagged rows today (0 green below target; 0 yellow/red at-or-above; 0 flagged rows with a NULL score or target) and the contract prose asserts it ("`green` (met target)"), but nothing enforces it → **Required Fix 1 (MEDIUM)**.

**5d v1 parity** — snippet output verbatim:

```
DIFFERS from v1
  v1:  bca02cd31bbc80add50c77835a61c87feb9dcc08dae147d9d28b4348c9c6af6c
  now: 154538fd142065fd069f7ead44d279044ef3d31e08b23b38a0b608213dd8e8ed
```

Explanation (pinned in git): the v1 hash was the approved baseline through `a9142b51` (2026-06-12, "approve all 53 rebuilt education topics" — the clean-start rewrite `5a07ab6b` recorded "parity MATCH" for this topic). Commit **`38f21e24` (2026-06-24, "refactor(naming): standardize dataset & column names across all contracts")** renamed the gold column `target` → `indicator_target` (v1 `STANDARD_COLUMNS` line 206 `"target"`; HEAD `"indicator_target"`) and is the commit that replaced the baseline with `154538fd…`. `compute_gold_sha256` hashes parquet file bytes plus relative paths, so a column rename necessarily changes the digest. The stripped code diff between the v1 and HEAD transforms is otherwise refactoring (sheet lookup moved, era-signature formatting, local reader replaced by `_read_progress_sheet`, `BAND_MOVEMENT_COLUMNS`/`NATURAL_KEYS` constants) — and the full-join reconciliation above shows today's gold equals bronze value-for-value, with the same 365,558 rows v1's review recorded. The current hash equals the approved baseline in `topic-status.yaml`. DIFFERS is explained; not a finding.

## Cross-Era Consistency

- **Overlap years:** none (one file per year; Era A = 2018-2020 + 2023-2025, Era B = 2021-2022, routed by column signature per `files_processed`). Dedup N/A.
- **Era-boundary continuity** (state-level EL `progress_towards_elp` `indicator_score` by cluster, 2018→2025): elementary 100 / 100 / 100 / **81.05** / 96.95 / 98.99 / 96.91 / 96.38; high 78.26 / 70.29 / 65.86 / 60.07 / 60.61 / 56.55 / 63.6 / 59.62; middle 65.47 / 58.32 / 52.78 / 43.8 / 56.46 / 50.47 / 59.64 / 65.59. The Era B values sit on the same 0-100 scale and continue the trend; the 2021 dip is the pandemic year and traces directly to bronze (`43.80` etc.). School-level EL ELP mean: 88.47 / 84.97 / 83.48 / 70.96 / 80.75 / 79.12 / 80.55 / 80.8. ELA/Math state means (all students) 82.9-85.9 across all Era A years. **3d: no >10× jump and no revert-next-year level shift anywhere** (all metrics are bounded scores/proportions; no currency/count metrics).
- **Era B composite = Era A concept:** on every Era B row `indicator_score = min(100, 100·(0.5·less + 1.0·one + 1.5·more))` within 0.01 — the CCRPI ELP-progress weighting — so publishing the composite under `indicator_score` is the right continuity decision.
- **3c cross-year NULL sweep (Risk 2)** — snippet output: `INVESTIGATE ccrpi_flag: 100% NULL in every year`, `INVESTIGATE indicator_target: 100% NULL in every year`, `FLAG pct_* : ~100% NULL only in [2018, 2019, 2020, 2023, 2024, 2025]` (all four bands). Explained: the two INVESTIGATEs are a threshold artifact — flag/target are published only on EL × ELP cells (≈2% of rows), so their null share is ≥97.5% in every populated year; actual non-null counts are flag 1,201 / 1,293 / 0 / 0 / 0 / 1,516 / 1,599 / 1,649 and target 1,234 / 1,350 / 0 / 0 / 0 / 1,572 / 1,677 / 1,706 (2018→2025), i.e. populated in every year that carries them in bronze (2020 bronze has `NA` in all 3,148 target/flag cells; Era B has no such columns). The four band FLAGs are the documented Era-B-only structure, enforced by `band_movement_era_b_only`. No era-localized rename bug: every populated column is populated in exactly the years bronze publishes it.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | Only `System Name`, `School Name`, `Grade Configuration` are dropped (detail-level detection / dimension attributes); all guarded by `_require_columns` so a missing header fails loudly. |
| Era routing correctness | PASS | `detect_era_by_columns` on canonicalized headers; all 8 files landed in the documented era (manifest `files_processed`), unknown schema raises. |
| Filter logic logged + justified | PASS / N/A | No row filters exist; `total_filtered = 0`; bronze = gold rows in every year. |
| Normalization map completeness vs structure doc | PASS | Every documented label/indicator/flag value is in the maps (2a); `replace_strict(default=None)` + manifest unmapped guard would raise on drift. |
| `strict=False` casts | PASS | Three casts (score, target, bands). Residual sweep proves the only non-numeric strings are `NA`/`TFS` (already NULL via `na_values`) and `100.00+` (mapped to `100` before the cast). |
| Dedup keys + tie-break | PASS (inert) | Natural key unique within every file; `sort_col="indicator_score"` is a defensive no-op. `assert_no_natural_key_collisions` runs first. |
| Year extraction | PASS | Filename year cross-checked against the sheet's single `School Year` value; all 8 files agree. |
| Detail-level / ID sentinels | PASS | Name-based detection reproduces the doc's state counts (90/63/3/3/3/63/63/63); `ALL` → NULL before zfill; 7-digit charter codes preserved; all FKs resolve. |
| §4b masks (5b) | PASS | None needed; none applied; nothing unrecorded. |
| Quality-check coverage (5c) | MEDIUM | Flag ⇔ score-vs-target invariant unauthored — Fix 1. |

## Required Fixes

### Fix 1: Author a quality check enforcing the ccrpi_flag ⇔ score-vs-target invariant
- **Severity**: MEDIUM
- **Issue**: The served contract defines `green` as "met target", and the data satisfies the full invariant (`green` ⇔ `indicator_score >= indicator_target`; `yellow`/`red` ⇒ `indicator_score < indicator_target`; a flag never appears without both a score and a target), but no contract quality check enforces it. A future bronze release with swapped `Indicator Score`/`Target` columns, an inverted `G`/`R` code, or a flag published on a suppressed cell would pass all 20 current checks and ship a wrong flag with a citation on it (§15b: un-authored invariants are unenforced forever).
- **Evidence**: Executed on current gold: `flag rows: 7258 | flag rows with NULL score or target: 0`; `green with score < target: 0`; `yellow/red with score >= target: 0`; `rows with score AND target but NO flag: []`. Per-flag: green n=5,018 share(score ≥ target)=1.0 (min gap 0.0); red n=2,086 share=0.0 (max gap −0.07); yellow n=154 share=0.0 (max gap −0.04). Bronze confirms the semantics on traced rows: 2024 Luella MS `24`/`5.74`/`G`; 2023 Fulton district M `52.49`/`61.55`/`R`; 2025 Red Top MS `70.24`/`70.93`/`Y`.
- **Location**: `_emit_contract_and_readme()` → `quality_checks=[...]` in `src/etl/education/georgiainsights/ccrpi_progress/transform.py`
- **Suggested fix**: Add a `consistency` check, e.g. name `ccrpi_flag_consistent_with_score_and_target`, query `SELECT COUNT(*) FROM {object} WHERE ccrpi_flag IS NOT NULL AND (indicator_score IS NULL OR indicator_target IS NULL OR (ccrpi_flag = 'green' AND indicator_score < indicator_target) OR (ccrpi_flag IN ('yellow', 'red') AND indicator_score >= indicator_target))`, `mustBe: 0`, description stating that green = score met target and yellow/red = score below target (the yellow-vs-red distinction is not derivable from these columns and is deliberately not asserted). Additive contract change: bump `version` 1.1.0 → 1.2.0; `schema_hash` is unaffected (quality checks are outside it) and gold bytes do not change. Re-run the transform to re-emit and re-validate (expected 21 quality checks, 0 violations).

## NEEDS_JUDGMENT

### Judgment Call 1: Optionally enforce/document the Era B composite-rate derivation
- **Severity if confirmed**: LOW
- **Suspicion**: Not a defect — a discovered invariant the contract neither documents nor enforces. On every Era B row, `indicator_score = min(100, 100 × (0.5·pct_moved_less_than_one_band + 1.0·pct_moved_one_band + 1.5·pct_moved_more_than_one_band))` within 0.01. This is the evidence that the Era B composite is the same CCRPI ELP-progress measure as the Era A `Indicator Score`, which is the load-bearing claim behind publishing it under `indicator_score`.
- **Evidence available**: 2021: 1,538/1,538 rows within 0.02 (max |dev| 0.01; 188 rows where the uncapped formula exceeds 100, all published as `100.00+`); 2022: 1,573/1,573 (max 0.01; 437 > 100). Hand examples: Clear Creek Elementary 2021 `0/25/43.75` → 90.625 vs bronze `90.63`; C. B. Watson Primary 2021 `10/55/15` → 82.5 vs `82.50`; King Middle 2021 `0/0/0` → 0 vs `0.00`.
- **Why uncertain**: The weighting is inferred from the data (it matches GaDOE's published CCRPI ELP-progress scoring, but no bronze artifact in this topic states it), so whether to assert it as a contract invariant — versus only describing it in `indicator_score`'s description as grounding for Data Talk — is a product decision.
- **Location**: `_emit_contract_and_readme()` — `indicator_score` column `description` and/or `quality_checks`
- **If confirmed, suggested fix**: Either (a) add one sentence to `indicator_score`'s description ("In 2021-2022 the composite equals 100 × (0.5 × less-than-one-band + 1.0 × one-band + 1.5 × more-than-one-band), capped at 100"), or (b) additionally author a `consistency` check with tolerance 0.02: `... WHERE year IN (2021, 2022) AND indicator_score IS NOT NULL AND ABS(indicator_score - LEAST(100, 100 * (0.5 * pct_moved_less_than_one_band + pct_moved_one_band + 1.5 * pct_moved_more_than_one_band))) > 0.02`, `mustBe: 0`.

### Judgment Call 2: `district_code` description under-states where the `ALL` sentinel occurs
- **Severity if confirmed**: LOW
- **Suspicion**: The served `district_code` description says "The bronze `ALL` sentinel (2021 state rows) becomes NULL", implying only 2021 carries it. Reading every file with markers preserved (`keep_default_na=False`), the raw `SYSTEM ID` cell of state rows is the literal `ALL` in **all 8 years** (and `SCHOOL ID` is `ALL` for aggregate rows in all 8 years); the structure doc's "null System ID in 2019/2023-2025" reflects polars' Int64 inference coercing `ALL` to null, not the cell contents. Gold is correct either way (the transform reads `dtype=str` and its `== "ALL"` guard nulls it; state rows per year = 90/63/3/3/3/63/63/63, matching the doc), so this is prose precision only.
- **Evidence available**: Per-year raw listing: `SYSTEM ID sentinels: ['ALL']` and `SCHOOL ID sentinels: ['ALL']` for 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025; e.g. 2024 state row `{'SYSTEM ID': 'ALL', 'SYSTEM NAME': 'All Systems', 'SCHOOL ID': 'ALL', ...}`.
- **Why uncertain**: The bronze doc (the review's reference) states the polars-inferred view, so the contract is consistent with the doc and not "refuted" by it; whether to correct the doc and the description is a documentation-hygiene call with no data impact.
- **Location**: `_emit_contract_and_readme()` → `district_code` / `school_code` column descriptions; `bronze-data-structure.md` "School ID / System ID type and aggregate-marker inconsistencies" table
- **If confirmed, suggested fix**: Reword to "The bronze `ALL` sentinel in `System ID` (state rows, every year) becomes NULL" and note in the structure doc that the raw cells hold `ALL` in every year (polars type inference hides it in Int64 years).

## Notes

- **Freshness (Precondition 2):** the skill snippet prints `STALE` because `transform.py` mtime is 2026-07-18T17:12:06Z vs manifest `generated_at` 2026-07-17T01:06:58Z — this is a checkout artifact (bulk checkout 2026-07-18 bumped mtimes). Content-based check: `git status --porcelain -- src/etl/education/georgiainsights/ccrpi_progress/` → empty (tree clean); `git log -1 --format='%cI %h %s' -- …/transform.py` → `2026-07-16T21:19:19-04:00 aadf24f6 chore(contracts): regenerate 43 contracts with value_coverage`, i.e. 2026-07-17T01:19:19Z, **12 minutes after** `generated_at` (run-then-commit). Validation timestamp 01:06:58.370Z ≥ manifest. Treated as **FRESH**; mtime staleness is a checkout artifact.
- **Approved-gold evidence:** topic is `approved: true` (approved_at 2026-06-12) with `approved_gold_sha256 154538fd142065fd069f7ead44d279044ef3d31e08b23b38a0b608213dd8e8ed`; `compute_gold_sha256` on disk returns the same digest, and the orchestrator's read-only `scripts/check_approved_topics.py` run on 2026-09-03 reported all 56 approved topics and all 4 dimension baselines matching — gold on disk is the approved gold.
- **Precondition 4:** manifest has no `read_loss` section (0 events, 0 unacknowledged). Excel reads load whole sheets, raw == parsed by construction.
- **Validation summary:** 21 pass / 0 fail / 0 warning; 20 contract quality checks pass. `schema_hash` `b319ac004bb30ea44d0fa6225397ebe585293af5eae3d8abaa5afd7e09d645e8`; contract `version` 1.1.0.
- **Contract `value_coverage` re-derived:** `indicator` — ELA growth 82,017 / math growth 89,102 / ELP 17,018 rows with non-null key metric, each spanning 2018-2025; `grade_cluster` — elementary 95,478 / high 32,906 / middle 59,753. All equal the contract.
- **Review method:** bronze re-read independently with pandas `dtype=str, keep_default_na=False` (every marker verbatim), independently normalized (ids, detail level, aliases, indicator map, `NA`/`TFS` → NULL, `100.00+` → 100, bands ÷ 100), and full-outer-joined to gold on the natural key per year: 365,558 matched, 0 only-gold, 0 only-bronze, 0 value mismatches in any of the 7 value columns, 0 duplicate bronze keys. Nothing in the transform, gold, contract, manifest, or bronze was modified.
- **Repo-doc drift observed (outside this topic's scope):** `src/etl/education/CLAUDE.md`'s cross-topic naming table still lists the CCRPI improvement target as `target`, while `src/utils/vocabulary.py` maps `target` → `indicator_target` and all three CCRPI topics that carry it (`ccrpi_content_mastery`, `ccrpi_graduation_rate`, `ccrpi_progress`) use `indicator_target`. The gold column name here is the canonical one; the CLAUDE.md row is stale.

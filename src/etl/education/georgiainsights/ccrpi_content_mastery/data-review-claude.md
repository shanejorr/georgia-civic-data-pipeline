# Data Review: ccrpi_content_mastery

**Date**: 2026-09-03
**Reviewer**: Claude (automated data review)
**Status**: NEEDS_JUDGMENT

## Summary

Gold is a faithful, row-complete projection of the 13 bronze workbooks (1,707,230 bronze rows → 1,707,230 gold rows, zero filtered, zero read loss, zero unmapped categoricals): every one of the 37 categorical map entries is semantically correct, every extreme row and one ordinary entity per era traces bronze → gold exactly (including the `RTC` pseudo-district, the 7-digit charter codes, the 2017/2019/2022+ ID-type quirks, the 2024 disclaimer file, and both `100.00+` repairs), and the bronze suppression-marker counts equal the gold NULL counts for every metric column in every year (35/35 MATCH). v1 parity: **DIFFERS**, fully explained — v1 named the target column `target` (now `indicator_target`, canonical §16 prefix); v1's own review reports identical row totals and identical per-year maxima (150.0 / 1.084 / 1.7–95.0), so the byte difference is the schema rename, not the values. No Required Fixes. Three judgment calls remain, the load-bearing one being a cross-year comparability question the transform chose deliberately: the 2021 `100.00+` rows are reconstructed to 100.005–150.0 while the source itself silently caps the identical formula at 100.0 in 2022 (2,429 rows) and the transform caps 2023 — so 2021 is the only 2018+ year whose `indicator_score` exceeds 100.

## Manifest Verification

**Preconditions.** All seven artifacts exist. `_validation.json`: `passed: true`, 21 pass / 0 fail / 0 warning. No `read_loss` section (zero events). Freshness is FRESH by content (see Notes — the mtime flag is a checkout artifact).

| column | entries | bronze seen | unmapped | status |
|---|---|---|---|---|
| `demographic` | 11 (effective slice of shared `DEMOGRAPHIC_ALIASES`) | 12 raw labels → 10 gold keys | 0 | PASS |
| `grade_cluster` | 3 | E, H, M | 0 | PASS |
| `assessment_type` | 4 | CRCT, EOC, EOCT, EOG | 0 | PASS |
| `subject` | 16 | 16 (stripped/uppercased) | 0 | PASS |
| `ccrpi_flag` | 4 | G, G*, R, Y (`NA` → NULL at read) | 0 | PASS |

**2a Completeness** — every distinct value documented in `bronze-data-structure.md` appears in `bronze_values_seen`: the 12 demographic spellings (incl. `American Indian/Alaskan Native` 2019/2022+ and `Students with Disability` 2019), all four assessment programs, all 13 + 2 + 1 subject labels (`English` from 2021-2022), E/M/H, and G/G*/Y/R. Nothing documented was skipped.

**2b Correctness — every entry reviewed:**

`demographic` (shared alias map, effective slice recorded per file):
- `ALL STUDENTS` → `all` — correct (unfiltered total).
- `ASIAN/PACIFIC ISLANDER` → `asian_pacific_islander` — correct (§5b; bronze publishes only the combined label in every era, never a separate Asian or Pacific Islander row).
- `BLACK` → `black`; `HISPANIC` → `hispanic`; `WHITE` → `white` — correct.
- `MULTI-RACIAL` → `multiracial` — correct.
- `AMERICAN INDIAN/ALASKAN` → `native_american`; `AMERICAN INDIAN/ALASKAN NATIVE` → `native_american` — correct (same concept, cross-era spelling drift; the two spellings never co-occur in one file).
- `ECONOMICALLY DISADVANTAGED` → `economically_disadvantaged` — correct.
- `STUDENTS WITH DISABILITY` → `students_with_disabilities` — correct (covers both `With`/`with` via uppercase).
- `ENGLISH LEARNERS` → `english_learners` — correct.

`grade_cluster`: `E` → `elementary`, `M` → `middle`, `H` → `high` — correct (bronze doc: "E (Elementary), M (Middle), H (High)").

`assessment_type`: `CRCT` → `crct`, `EOCT` → `eoct`, `EOG` → `eog`, `EOC` → `eoc` — correct; these are the canonical program names per education CLAUDE.md. Gold confirms the programs partition by cluster exactly (`crct`/`eog` ↔ elementary+middle, `eoct`/`eoc` ↔ high; 0 `(year, grade_cluster, subject)` tuples carry two programs), which is what licenses excluding it from the grain.

`subject`:
- `ENGLISH LANGUAGE ARTS` → `english_language_arts`; `ENGLISH` → `english_language_arts` — correct (2021-2022 `Content Area` label for the same ELA indicator, per the bronze doc's reconciliation note).
- `MATHEMATICS` → `mathematics`; `SCIENCE` → `science` (trailing-space `Science       ` handled by strip); `SOCIAL STUDIES` → `social_studies` — correct.
- `READING` → `reading` — correct: CRCT Reading is a distinct tested subject (2012-2014 only), not an ELA alias.
- `9TH GRADE LITERATURE AND COMPOSITION` → `9th_grade_literature_and_composition`; `AMERICAN LITERATURE AND COMPOSITION` → `american_literature_and_composition`; `BIOLOGY` → `biology`; `PHYSICAL SCIENCE` → `physical_science`; `US HISTORY` → `us_history`; `ECONOMICS/BUSINESS/FREE ENTERPRISE` → `economics_business_free_enterprise` — correct and equal to the canonical targets in `src/utils/subjects.py` (`united_states_history` → `us_history`, `ninth_grade_literature…` → `9th_grade_literature_and_composition`, `economics` → `economics_business_free_enterprise`).
- `MATHEMATICS-1` → `mathematics_1`; `MATHEMATICS-2` → `mathematics_2` (EOCT Math I/II, 2012-2014) — correct.
- `ALGEBRA I/COORDINATE ALGEBRA` → `algebra_i_coordinate_algebra`; `GEOMETRY/ANALYTIC GEOMETRY` → `geometry_analytic_geometry` (2015-2017) — correct; §16 keeps curriculum-era course labels distinct.

`ccrpi_flag`: `G` → `green`, `G*` → `green_star`, `Y` → `yellow`, `R` → `red` — correct per §16 (`ccrpi_flag` vocabulary); bronze `NA` (60,612 / 59,970 / 53,287 / 72,935 / 53,172 cells in 2018/2019/2023/2024/2025) becomes NULL at read via `SUPPRESSION_VALUES`.

**2c Contract cross-check** — `gold_values_produced` equals the contract `enum` for all five columns (demographic 10, grade_cluster 3, assessment_type 4, subject 15, ccrpi_flag 4). Actual gold distinct values also equal the manifest for all five (checked because `subject` is recorded before the shared `apply_subject_normalization` pass — that pass was a no-op, as the transform claims).

**2d Unmapped** — 0 in every column.

**2e Asian / Pacific Islander (Risk 1)** — PASS, explicit combined label. `grep -iE 'pacific[ _-]?islander|native[ _-]?hawaiian|nhpi'` on the bronze doc hits only the combined `Asian/Pacific Islander` label in every era's categorical table; the doc's own "Asian / Pacific Islander Bucketing" section states there is no separate Asian and no separate Pacific Islander value. Gold emits `asian_pacific_islander` and never `asian`/`pacific_islander`. Snippet output (verbatim; this topic has no count metric, so the math line is not diagnostic):
```
Race buckets present: ['asian_pacific_islander', 'black', 'hispanic', 'multiracial', 'native_american', 'white']
indicator_score: year=2025 total=736.96 race_sum=4728.86 ratio=6.4167 -> OK
```

**2f Mutual exclusivity (Risk 6)** — PASS, single convention. `DEMOGRAPHIC_CATEGORIES` places the 6 race keys in `race` with no split pair alongside the rollup; `asian`/`pacific_islander` are absent from gold.

**Row-count reconciliation (3a/3b):**

| year | era | bronze | gold | filtered | states / districts / schools (parquet) | bronze doc (corrected) |
|---|---|---|---|---|---|---|
| 2012 | era_1 | 138,000 | 138,000 | 0 | – / – / 138,000 | school-only ✓ |
| 2013 | era_1 | 136,595 | 136,595 | 0 | – / – / 136,595 | school-only ✓ |
| 2014 | era_1 | 171,495 | 171,495 | 0 | 180 / 34,710 / 136,605 | 180 / 34,710 / 136,605 ✓ |
| 2015 | era_2 | 148,606 | 148,606 | 0 | 160 / 31,400 / 117,046 | 160 / 31,400 (incl. 160 RTC) / 117,046 ✓ |
| 2016 | era_2 | 149,312 | 149,312 | 0 | 160 / 31,520 / 117,632 | 160 / 31,520 / 117,632 ✓ |
| 2017 | era_2 | 150,402 | 150,402 | 0 | 160 / 33,240 / 117,002 | 160 / 33,240 / 117,002 (Correction 6) ✓ |
| 2018 | era_3 | 125,160 | 125,160 | 0 | 120 / 25,520 / 99,520 | 120 / 25,520 / 99,520 (Correction 6) ✓ |
| 2019 | era_3 | 125,520 | 125,520 | 0 | 120 / 25,560 / 99,840 | 120 / 25,560 / 99,840 ✓ |
| 2021 | era_4 | 110,900 | 110,900 | 0 | 110 / 24,310 / 86,480 | 110 / 24,310 / 86,480 ✓ |
| 2022 | era_5 | 111,590 | 111,590 | 0 | 110 / 24,420 / 87,060 | 110 / 24,420 / 87,060 ✓ |
| 2023 | era_3 | 112,430 | 112,430 | 0 | 110 / 24,860 / 87,460 | ALL counts 110 / 24,970 (Correction 2) ✓ |
| 2024 | era_3 | 113,750 | 113,750 | 0 | 110 / 25,740 / 87,900 | ~ ✓ |
| 2025 | era_3 | 113,470 | 113,470 | 0 | 110 / 25,740 / 87,620 | ALL counts 110 / 25,850 (Correction 2) ✓ |

Expansion factor 1.0 in every year (one bronze row = one gold row; no unpivot). Parquet total 1,707,230 = manifest `total_gold` = manifest `total_bronze` — so the defensive dedup dropped zero rows. `RTC` rows: exactly 160 in each of 2015/2016/2017, none elsewhere. All 13 expected years present; 2020 absent as documented.

## Column Coverage

| bronze column | gold column | status |
|---|---|---|
| `SCHOOL YEAR` / `School Year` | `year` | MAPPED (cross-checked = filename year, every file single-valued) |
| `SYSTEM ID` / `System ID` / `System Id` | `district_code` | MAPPED (`ALL` → NULL state; `RTC` kept; zfill(3)) |
| `SYSTEM NAME` / `System Name` | — | CORRECTLY EXCLUDED (districts dimension) |
| `SCHOOL ID` / `School ID` / `School Id` | `school_code` | MAPPED (`ALL` → NULL; zfill(4) restores `103` → `0103`, `288` → `0288`) |
| `SCHOOL NAME` / `School Name` | — | CORRECTLY EXCLUDED (schools dimension) |
| `GRADE CLUSTER` / `Grade Cluster` | `grade_cluster` | MAPPED |
| `Grade Configuration` (2018+) | — | CORRECTLY EXCLUDED (school grade-span attribute, constant per school; `not_in_gold` per doc) |
| `REPORTING CATEGORY` / `Reporting Label` | `demographic` | MAPPED |
| `ASSESSMENT TYPE` / `Assessment Type` (2012-2017) | `assessment_type` | MAPPED; NULL 2018+ (column dropped at source) |
| `ASSESSMENT SUBJECT` / `Indicator` / `Content Area` | `subject` | MAPPED (doc's proposed `content_area` superseded by canonical `subject`, Correction 7) |
| `PARTICIPATION RATE` / `Participation Rate` | `participation_rate` | MAPPED (÷100 in 2012-2017 & 2021-2022; pass-through 2018-2019 & 2023-2025) |
| `MEETS & EXCEEDS RATE` / `Meets Exceeds Rate` / `Weighted Proficiency Rate` / `Indicator Score` / `Achievement Rate` | `indicator_score` | MAPPED (0-100 score scale preserved) |
| `Beginning/Developing/Proficient/Distinguished Learner` (+ ` or Level N`) | `pct_*_learner` | MAPPED (÷100; 2021-2022 only) |
| — (derived) | `pct_developing_learner_or_above`, `pct_proficient_learner_or_above` | DERIVED from bands (documented; enforced by `or_above_cumulative_consistency`) |
| `Target` | `indicator_target` | MAPPED (doc's `target` superseded by §16 in-topic prefix) |
| `Flag` | `ccrpi_flag` | MAPPED (`NA` → NULL) |

Every gold column traces to bronze or to a documented derivation; nothing fabricated. Rename maps per era were read line-by-line: all five `ERA_CONFIGS` rename dicts are guarded by `_require_columns`, so a missing header raises rather than NULL-filling.

**Contract prose fidelity** — audited `purpose`, `limitations`, `null_semantics`, every column description and the notes against the bronze doc for contradictions: year coverage (2012-2019, 2021-2025), state rows from 2014, RTC 2015-2017 only, participation scale by era, the 94 >1.0 participation rows (21 + 73), suppression markers, the combined race bucket, the `100.00+` counts (1,772 / 2,683), the 146 defective 2021 band rows, and the `[1.7, 95.0]` target range all agree with bronze. No contradictions found.

## Value-Level Spot Checks

All bronze values below were read with string-typed pandas reads (`dtype=str`, no NA coercion) of the named workbook; gold values were queried from the year partition. Every trace is MATCH unless stated.

**4a Extreme-row traces (first):**

| # | metric / extreme | bronze (file, row) | expected | gold | verdict |
|---|---|---|---|---|---|
| 1 | `indicator_score` GLOBAL MAX (150.0) | 2021 file: sys 629, sch 0102, H, White, English — `PARTICIPATION RATE=0.00`, bands `0.00/0.00/0.00/100.00`, `ACHIEVEMENT RATE=100.00+` | reconstruct 0.5·0 + 0 + 1.5·100 = 150.0; participation 0.0 | 629/0102 white high english_language_arts: score 150.0, participation 0.0, bands 0/0/0/1.0, or_above 1.0/1.0 | MATCH (bronze-faithful; see Judgment Call 1) |
| 2 | `indicator_score` 2017 max (bronze-side max of `WEIGHTED PROFICIENCY RATE`) | 2017 file: sys 644, sch `288`, E, Asian/Pacific Islander, EOG, Social Studies — `100`, `146.154` | zfill → 0288; 1.0; 146.154 | 644/0288 asian_pacific_islander elementary eog social_studies: 1.0, 146.154 | MATCH |
| 2b | 2017 runner-up | sys 706, sch `3056`, E, API, EOG, Social Studies — `100`, `145.455` | | 706/3056: 1.0, 145.455 | MATCH |
| 3 | `indicator_score` 2015 max (140.0) | 2015 file: sys 644, sch 0288, M, Asian/Pacific Islander, EOG, Mathematics — `100`, `140` | 1.0, 140.0 | 644/0288 asian_pacific_islander middle eog mathematics: 1.0, 140.0 | MATCH |
| 4 | `indicator_score` 2016 max (142.308) | 2016 file: sys 667, sch 1019, H, White, EOC, Economics/Business/Free Enterprise — `100`, `142.308` | 1.0, 142.308 | 667/1019 white high eoc economics_business_free_enterprise: 1.0, 142.308 | MATCH |
| 5 | `participation_rate` GLOBAL MAX (1.084) | 2013 file (sheet `Gordon - Decatur City`): sys 667, sch 1112, M, White, CRCT, English Language Arts — `108.4`, `95.6` | ÷100 → 1.084; 95.6 | 667/1112 white middle crct english_language_arts: 1.084, 95.6 | MATCH |
| 6 | `participation_rate` 2012 max (1.059) | 2012 file: sys 625, sch 1070, E, Hispanic, CRCT, Reading — `105.9`, `93.3` | 1.059, 93.3 | 625/1070 hispanic elementary crct reading: 1.059, 93.3 | MATCH |
| 7 | `participation_rate` 2012 min (0.105) | 2012 file: sys 733, sch 0107, H, ALL Students, EOCT, 9th Grade Literature — `10.5`, `Too Few Students` | 0.105, NULL | 733/0107 all high eoct 9th_grade_literature_and_composition: 0.105, NULL | MATCH |
| 8 | `participation_rate` 2025 min (0.0476, 0-1 era pass-through) | 2025 file: sys 644, sch `707`, H, ALL Students, Social Studies — `0.0476`, `NA`, `NA`, `NA` | 0.0476 (no rescale), NULL, NULL, NULL | 644/0707 all high social_studies: 0.0476, NULL, NULL, NULL | MATCH |
| 9 | `participation_rate` 2021 min (0.0) | 2021 file: sys 629, sch ALL, H, English Learners, Social Studies — `0.00`, all bands & rate `Too Few Students` | 0.0, all NULL | 629/NULL english_learners high social_studies: 0.0, all NULL | MATCH |
| 10 | `participation_rate` 2013 min (0.0) | 2013 file: sys 647, sch 0114, H, Economically Disadvantaged, EOCT, US History — `0`, `No Data` | 0.0, NULL | 647/0114: 0.0, NULL | MATCH |
| 11 | `indicator_target` GLOBAL MAX (95.0) | 2019 file: sys 625, sch ALL, E, Asian/Pacific Islander, Mathematics — `0.9949`, `94.4`, `95`, `G` | district row; 0.9949, 94.4, 95.0, green | 625/NULL asian_pacific_islander elementary mathematics: 0.9949, 94.4, 95.0, green | MATCH |
| 12 | `indicator_target` GLOBAL MIN (1.7) | 2025 file: sys 667, sch 1114, H, Economically Disadvantaged, English Language Arts — `0.9333`, `9.82`, `1.7`, `G*` | 0.9333, 9.82, 1.7, green_star | 667/1114: 0.9333, 9.82, 1.7, green_star | MATCH |
| 13 | `indicator_target` 2018 min (3.0) with suppressed score | 2018 file: sys 665, sch ALL, H, English Learners, Science — `TFS`, `TFS`, `3`, `NA` | NULL, NULL, 3.0, NULL | 665/NULL english_learners high science: NULL, NULL, 3.0, NULL | MATCH |
| 14 | `pct_beginning_learner` 2022 max (1.0) / score min | 2022 file: sys 740, sch ALL, H, Students With Disability, Mathematics — `100`, `100/0/0/0`, `0` | 1.0; 1.0/0/0/0; or_above 0/0; 0.0 | 740/NULL students_with_disabilities high mathematics: 1.0, 1.0/0.0/0.0/0.0, 0.0/0.0, 0.0 | MATCH |
| 15 | `indicator_score` 2018 max (100) | 2018 file: sys 605, sch ALL, E, Asian/Pacific Islander, Mathematics — `1`, `100`, `90`, `G` | 1.0, 100.0, 90.0, green | 605/NULL: 1.0, 100.0, 90.0, green | MATCH |
| 16 | `indicator_score` 2013 min (0) | 2013 file: sys 611, sch 0198, H, Students With Disability, EOCT, Mathematics-1 — `91.3`, `0` | 0.913, 0.0 | 611/0198 students_with_disabilities high eoct mathematics_1: 0.913, 0.0 | MATCH (zero is real) |
| 17 | `indicator_score` 2012 min (0) | 2012 file: sys 611, sch 0386, H, Students With Disability, EOCT, 9th Grade Literature — `97`, `0` | 0.97, 0.0 | 611/0386: 0.97, 0.0 | MATCH |
| 18 | `indicator_score` 2019 min (0) | 2019 file: sys 753, sch ALL, H, Students with Disability, Mathematics — `1`, `0`, `8.49`, `R` | 1.0, 0.0, 8.49, red | 753/NULL: 1.0, 0.0, 8.49, red | MATCH |
| 19 | `indicator_score` 2024 max (100) on a math row | 2024 file (header row 1): sys 602, sch ALL, H, White, Mathematics — `1`, `100`, `NA`, `NA` | 1.0, 100.0, NULL, NULL | 602/NULL white high mathematics: 1.0, 100.0, NULL, NULL | MATCH |

**4b Ordinary traces, one entity per era (all columns):**

| era | bronze row | gold row | verdict |
|---|---|---|---|
| era_1 2013 | sys 644, sch 2068, E, English Learners, CRCT, English Language Arts — `95`, `52.6` (the doc's own sample row) | 644/2068 english_learners elementary crct english_language_arts: 0.95, 52.6; bands/target/flag NULL | MATCH |
| era_1 2014 district | sys 644, sch ALL, E, ALL Students, CRCT, Mathematics — `99.8`, `74.9` | 644/NULL all elementary crct mathematics: 0.998, 74.9 | MATCH |
| era_1 2014 state | sys ALL, sch ALL, E, ALL Students, CRCT, Mathematics — `99.9`, `85.4` | NULL/NULL all elementary crct mathematics: 0.999, 85.4 | MATCH |
| era_2 2015 RTC (lower-case `System Id`) | sys RTC, sch ALL, H, ALL Students, EOC, 9th Grade Literature — `66.867`, `20.139`; and Econ Disadv, EOC, Geometry/Analytic Geometry — `87.5`, `Too Few Students` | RTC/NULL all high eoc 9th_grade_literature_and_composition: 0.66867, 20.139; RTC/NULL economically_disadvantaged high eoc geometry_analytic_geometry: 0.875, NULL | MATCH |
| era_2 2016 (trailing-space subject) | sys 644, sch 2068, E, Black, EOG, `Science       ` — `100`, `24.128` | 644/2068 black elementary eog science: 1.0, 24.128 | MATCH |
| era_2 2017 RTC (Int64-quirk year, string read) | sys RTC, sch ALL, M, ALL Students, EOG, Mathematics — `97.949`, `29.31` | RTC/NULL all middle eog mathematics: 0.97949, 29.31 | MATCH |
| era_3 2018 | sys 644, sch 2068, E, ALL Students, English Language Arts — `0.9925`, `30.12`, `33.69`, `R` | 644/2068 all elementary english_language_arts: 0.9925, 30.12, 33.69, red; assessment_type NULL | MATCH |
| era_3 2019 (`Students with Disability`, lower-case w) | sys 644, sch 2068, E, Students with Disability, Mathematics — `1`, `8.62`, `18.58`, `R` | 644/2068 students_with_disabilities elementary mathematics: 1.0, 8.62, 18.58, red | MATCH |
| era_4 2021 | sys 644, sch 2068, E, ALL Students, English — `48.60`, `71.28/21.28/7.45/0.00`, `18.09` | 644/2068 all elementary english_language_arts: 0.486, 18.09, bands 0.7128/0.2128/0.0745/0.0, dev_or_above 0.2873, prof_or_above 0.0745 | MATCH (0.5·21.28+7.45+0 = 18.09 ✓ formula) |
| era_4 2021 sentinel | sys 605, sch ALL, E, Asian/Pacific Islander, Mathematics — `93.75`, `20.00/6.67/26.67/46.67`, `100.00+` | 605/NULL asian_pacific_islander elementary mathematics: 0.9375, **100.01**, bands 0.2/0.0667/0.2667/0.4667 | MATCH (0.5·6.67 + 26.67 + 1.5·46.67 = 100.010) |
| era_5 2022 (` or Level N` bands) | sys 644, sch 2068, E, Hispanic, Mathematics — `95`, `52.94/35.29/11.76/0`, `29.41` | 644/2068 hispanic elementary mathematics: 0.95, 29.41, bands 0.5294/0.3529/0.1176/0.0, or_above 0.4705/0.1176 | MATCH |
| era_3 2023 sentinel (cap) | sys 603, sch 3050, E, Multi-Racial, Mathematics — `1`, `100.00+`, `90`, `G` | 603/3050 multiracial elementary mathematics: 1.0, **100.0**, 90.0, green | MATCH (cap policy) |
| era_3 2024 (disclaimer header) | sys 644, sch 2068, E, ALL Students: ELA — `0.9895`, `40.77`, `35.48`, `G`; Mathematics — `0.9895`, `32.05`, `NA`, `NA` | 644/2068 all elementary: english_language_arts 0.9895, 40.77, 35.48, green; mathematics 0.9895, 32.05, NULL, NULL | MATCH |
| era_3 2025 state | sys ALL, sch ALL, H, ALL Students, Social Studies — `0.9842`, `77.93`, `77.79`, `G` | NULL/NULL all high social_studies: 0.9842, 77.93, 77.79, green | MATCH |
| era_3 2025 7-digit charter district | sys 7820108, sch ALL, E, ALL Students, English Language Arts — `NA`, `NA`, `NA`, `NA` | 7820108/NULL all elementary english_language_arts: all NULL | MATCH (7-digit code preserved, not truncated) |

**4c Sentinel year-attribution (Risk 3)** — N/A for embedded-year strings: the only year parsing in `transform.py` is `_derive_keys`' cross-check of the `School Year` column against the filename year (raises on disagreement). Verified every file is single-valued and equal to its filename year: 2012→['2012'] … 2025→['2025'] (13/13).

**4d Aggregate-row reconciliation (Risk 4)** — aggregates COME FROM BRONZE (2014+); no derived rows, no `.mean()`. Feasibility screen on gold: (i) district `indicator_score` vs its school rows where no school row is suppressed — 113,693 comparable groups, 2 outside `[min, max] ± 0.5` (2022 district 708 white/high/science 96.66 vs schools 94.54–95.49, n=2; 2023 district 687 multiracial/middle/mathematics 68.75 vs 66.67–68.01, n=2) — both <1.2 points on two-school districts, consistent with district rows covering students not attributable to a published school row; not a transform artifact. `participation_rate`: 117,668 comparable, 0 violations. (ii) state vs district rows restricted to groups with zero suppressed districts: 12 groups (score) / 17 (participation), 0 violations. The naive screen's 28/21 "violations" are all `native_american` groups where ≥97.9 % of district rows are suppressed (state row aggregates the suppressed mass) — expected, not garbling. No swaps.

**4e Dedup tie-break (Risk 5)** — N/A: 13 files ↔ 13 distinct years (`files_processed`), no overlap year; `total_gold == total_bronze`, so dedup removed nothing.

**4f Suppression semantics** — one cell per marker type traced to NULL: `Too Few Students` (2013 Telfair 734/0101 M Asian/Pacific Islander CRCT Mathematics, both cells → NULL/NULL), `No Data` (2014 601/0103 H American Indian/Alaskan EOCT American Literature → NULL/NULL; note `No Data` is not in `SUPPRESSION_VALUES` and is nulled by the `strict=False` cast — same outcome), `TFS` (2019 601/`103` H American Indian/Alaskan Native ELA `TFS/TFS/NA/NA` → all NULL), `NA` (2019 same school Science `NA/NA/NA/NA` → all NULL; 2019 `TARGET` non-numeric values are only `NA` ×57,686), `Too Few Students` 2022 (601/`103` H AI/AN Science, all six cells → NULL), flag `NA` (2024 602 H White Mathematics → NULL). Beyond single traces, the **full per-column reconciliation** — non-numeric bronze cells (excluding `100.00+`) vs gold `null_count` — matched in all 35 (year, column) combinations, e.g. `2013 PARTICIPATION RATE markers={'Too Few Students': 39461, 'No Data': 21314} sum=60775 gold_null=60775 MATCH`, `2021 ACHIEVEMENT RATE markers={'Too Few Students': 33563, 'NA': 22866} sentinel100+=1772 sum=56429 gold_null=56429 MATCH`, `2024 TARGET markers={'NA': 48628, 'TFS': 22762} sum=71390 gold_null=71390 MATCH`. No numeric value was lost to NULL and no marker leaked through.

## Validation Cross-Read

`_validation.json` @ 2026-07-17T01:06:15Z: passed=true, 21 pass / 0 fail / 0 warning — `contract_parquet_schema` (35 files), `contract_quality_sql` (all 26 checks), `grain_uniqueness` (`year, district_code, school_code, demographic, grade_cluster, subject`), `foreign_keys` (247 district keys, 2,584 school keys, 10 demographic keys all resolve), `geography_nulling` ×3, `null_rate_spikes` — all pass. Contract `schema_hash`: `f8e9597e6cc0a0dc077c31b89d6bd3916db8ce038727fce0d8b670b651a8134e`; contract `version: 2.1.0`.

**5b §4b masking audit** — no `_null_*` helpers in `transform.py`; manifest has no `masked_values` section (zero masks), consistent with the docstring's "No §4b NULL masks". The two value repairs are recorded under `reclassified` — `{year: 2021, count: 1772, reason: "... reconstructed from learner bands (0.5*developing + proficient + 1.5*distinguished)"}` and `{year: 2023, count: 2683, reason: "... capped at 100.0 (no learner bands available ...)"}` — and both counts equal the bronze `100.00+` counts I re-counted (1,772 / 2,683). Both are documented in the `indicator_score` description and the contract notes. Range guard: `indicator_score` `value_min: 0` with no max (deliberate; ceiling enforced by `indicator_score_structural_ceiling ≤ 150` and `indicator_score_bounded_years ≤ 100`); `indicator_target` `[0, 100]`. PASS.

**5c §15b coverage judgment** — 12 authored checks cover the real invariants: band partition (exact 2022 / budgeted 2021), `_or_above` derivation identity, band co-suppression, band era coverage, score↔band co-null, assessment_type era coverage, target/flag era coverage, 2024-math NULL, bounded-years ≤100, ≤150 ceiling, participation >1 only 2012-2013. Strong. One structural invariant of the same family is un-authored — the era-bound `subject` vocabulary — recorded as Judgment Call 3 (LOW) rather than a Required Fix because the existing checks already pin every metric-bearing era boundary.

**5d v1 parity** (snippet output verbatim):
```
DIFFERS from v1
  v1:  a14eac092eb92c4bb95129d294f4cc53008d699cf0ba8b91d71ac30b47d74740
  now: c86e5c76b237dd6028056f7bb5e9aae18002b86c389ab98d9feec06e402b6258
```
Explained: the v1 transform (`git show v1-pipeline:…/transform.py`, `STANDARD_COLUMNS` line 246) emitted the target column as `target`; the current gold carries `indicator_target` (education CLAUDE.md §16 "CCRPI improvement target: `target` inside CCRPI topics" was superseded by the `indicator_target` name the contract now declares). v1's own review reports identical totals (1,707,230 bronze/gold rows, 0 filtered) and identical per-year extremes (`indicator_score` 0.0–150.0, `participation_rate` 0.0–1.084, `target` 1.7–95.0), and v1 already used the same `CCRPI_FLAG_MAP` (green/green_star/…) and the same `100.00+` policies. The other v1→now change — dropping `assessment_type` from the contract grain (version 2.0.0) — does not alter parquet bytes. The current hash equals `topic-status.yaml`'s `approved_gold_sha256` (approved 2026-06-12).

## Cross-Era Consistency

- **Overlap years:** none (one file per year). **2020:** absent by design (COVID pause).
- **Era boundaries (state-level means, ALL rows):** `indicator_score` 77.18 (2014) → 54.45 (2015) is the documented metric change (Meets & Exceeds Rate → Weighted Proficiency Rate, a differently-weighted quantity), not a scale error: 2015-2017 maxima 140.0 / 142.308 / 146.154 all trace to bronze verbatim; 2018 → 61.42, 2019 → 63.67, 2021 → 55.79, 2022 → 58.89, 2023 → 59.34, 2024 → 61.95, 2025 → 63.52 — smooth. School-level means 2012-2014 ≈ 78-79, 2015+ ≈ 52-59. No >10× jump anywhere (jump scan clean).
- **`participation_rate`:** state means 0.979-0.992 in every year except 2021 (0.651; school-level 0.708) — the COVID-year testing collapse, bronze-faithful and documented in the contract. The per-era ÷100 vs pass-through routing is confirmed by the 0-1-era traces (2018 `0.9925` → 0.9925, 2025 `0.0476` → 0.0476) and 0-100-era traces (2013 `108.4` → 1.084, 2022 `95` → 0.95).
- **Cross-year NULL sweep (3c, snippet output):** `FLAG assessment_type: ~100% NULL only in [2018, 2019, 2021, 2022, 2023, 2024, 2025]`; `FLAG pct_beginning_learner / pct_developing_learner / pct_proficient_learner / pct_distinguished_learner / pct_developing_learner_or_above / pct_proficient_learner_or_above: ~100% NULL only in [2012 … 2019, 2023, 2024, 2025]`; `FLAG indicator_target / ccrpi_flag: ~100% NULL only in [2012 … 2017, 2021, 2022]`. Every flag is exactly the documented bronze publication gap (column absent at source) and each is pinned by an authored quality check; `participation_rate` and `indicator_score` are populated in all 13 years — no era-localized rename bug (Risk 2 ruled out).
- **Subject vocabulary by era (gold):** `reading`, `mathematics_1`, `mathematics_2` 2012-2014 only; `9th_grade_…`, `american_literature…`, `biology`, `economics…`, `physical_science`, `us_history` 2012-2017; `algebra_i_coordinate_algebra`, `geometry_analytic_geometry` 2015-2017; the 4 broad subjects span 2012-2025. Matches the bronze doc exactly.
- **2021 vs 2022 score semantics (see Judgment Calls 1-2):** on 2021 numeric rows `indicator_score = 0.5·developing + proficient + 1.5·distinguished` holds to |Δ| ≤ 0.005 on all 54,471 rows (41,970 of them with participation < 0.95), and the 1,772 reconstructed rows land in [100.005, 150.0] (median 108.47; 1,523 school / 245 district / 4 state rows). In 2022 the same bands give `min(formula, 100) × min(1, participation/0.95)` to |Δ| ≤ 0.02 on 61,142 of 61,158 rows (the 16 exceptions all have suppressed participation) — i.e. the source silently caps at 100 (2,429 rows where the formula exceeds 100 but the published score is exactly 100.0) and applies a participation penalty (5,767 rows). Both years are reproduced from bronze faithfully; the comparability question is routed to NEEDS_JUDGMENT.

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| Silent column drops | PASS | Only `SYSTEM NAME`, `SCHOOL NAME`, `GRADE CONFIGURATION` (and `_sheet`-free frames) are dropped by the final `.select(STANDARD_COLUMNS)`; all are documented dimension/not_in_gold exclusions. Every mapped column is guarded by `_require_columns`. |
| Era routing correctness | PASS | `detect_era_by_columns` over canonicalized headers; manifest `files_processed` routes 2012-2014 → era_1, 2015-2017 → era_2, 2018/2019/2023/2024/2025 → era_3, 2021 → era_4, 2022 → era_5 — exactly the bronze doc's eras; 2024 resolved via the header_row=1 retry (trace 4b 2024 MATCH). |
| Filter logic logged + justified | N/A | No row filters (`total_filtered = 0`); bronze rows == gold rows in every year. |
| Normalization map completeness vs structure doc | PASS | 2a/2b above — every documented label present and correctly mapped; the strip+uppercase pre-normalization absorbs the trailing-space `Science`/`Reading` and the `Id`/`ID` header drift. |
| `strict=False` casts | PASS | Used on the metric casts and the `year` cast; the only non-numeric strings they null are the catalogued markers (`No Data` in 2012-2017, and nothing else — proven by the 35/35 marker-count = NULL-count reconciliation). An unexpected `100.00+` in an era with no policy raises. |
| Dedup keys + tie-break | PASS (defensive) | Natural key unique per file (collision guard passed; dedup dropped 0 rows); `sort_col="indicator_score"` tie-break is never exercised. |
| Year extraction | PASS | Filename year cross-checked against the single-valued `School Year` column (raises on mismatch); 13/13 agree. |
| Geography sentinels | PASS | `ALL`/`ALL` → state, `code`/`ALL` → district, `RTC`/`ALL` → district `RTC` (allowlisted `state_special`); the impossible `ALL`/`<code>` quadrant raises. 7-digit charter codes and zero-padded school codes verified (7820108, `103` → `0103`, `288` → `0288`). |
| §4b masks (5b) | PASS | None applied; the two sentinel repairs are recorded in `reclassified` with counts matching bronze, and documented in the contract. |
| Cross-year comparability of `indicator_score` | JUDGMENT | 2021 reconstruction exceeds the cap the source itself applies in 2022 and the transform applies in 2023 — Judgment Call 1. |

## NEEDS_JUDGMENT

### Judgment Call 1: 2021 `100.00+` rows reconstructed above 100 while the source (2022) and the transform (2023) cap at 100
- **Severity if confirmed**: MEDIUM
- **Suspicion**: The 1,772 reconstructed 2021 `indicator_score` values (100.005–150.0, median 108.47, global table max 150.0) are on a different effective scale from every other 2018+ year. The source publishes the identical band-weighting formula in 2022 but silently caps it at 100.0 with no sentinel (2,429 rows where 0.5·developing + proficient + 1.5·distinguished > 100 yet the published `Indicator Score` is exactly 100.0), and the transform caps the 2,683 2023 sentinel rows at 100.0. So a 2021 → 2022 comparison of top-performing subgroups (e.g. 605/asian_pacific_islander/elementary/mathematics: 100.01 in 2021 vs a hard 100.0 ceiling in 2022) mixes an uncapped and a capped quantity, and 2021 is the only year in the `indicator_score_bounded_years` family of eras allowed to exceed 100. The reconstruction is arithmetically correct (max |score − formula| = 0.005 on all 54,471 numeric 2021 rows) and the bands themselves are published in gold, so capping 2021 at 100.0 would lose no information — the uncapped value remains derivable from `pct_*_learner`.
- **Evidence available**: Gold 2021: 1,772 rows with `indicator_score > 100` (1,523 school / 245 district / 4 state); global max row 629/0102 white high english_language_arts = 150.0 from bronze `PARTICIPATION RATE=0.00`, bands `0.00/0.00/0.00/100.00`, `ACHIEVEMENT RATE=100.00+`. Gold 2022: `rows where formula>100 but score==100 (silent source cap): 2429`; `2022 rows score==100.0 exactly: 2585`; 2022 max = 100.0. Gold 2023: 2,683 capped rows (e.g. 603/3050 multiracial elementary mathematics bronze `100.00+` → 100.0). Contract `indicator_score` description documents the reconstruction and its [100.005, 150.0] span but does not state that 2022+ scores are capped at source.
- **Why uncertain**: This is a deliberate, documented design decision (transform docstring, contract description, contract notes, and the `indicator_score_bounded_years` check explicitly exempting 2021), and the prior v1 review closed the same question once the bronze doc documented both behaviors. Whether fidelity-to-formula (current) or fidelity-to-the-source's-own-cap convention (2022 behavior, 2023 policy) should win is a product/comparability judgment, not a provable data error.
- **Location**: `_transform_scores` (`score_sentinel_policy == "reconstruct"` branch) in `transform.py`; `ERA_CONFIGS["era_4_achievement_rate_2021"]["score_sentinel_policy"]`; contract `indicator_score` description / notes; quality check `indicator_score_bounded_years`.
- **If confirmed, suggested fix**: Recommended — change the 2021 policy to `"cap"` (100.0, matching the source's 2022 convention and the 2023 policy), add 2021 to `indicator_score_bounded_years`, keep the `reclassified` record, and note in the `indicator_score` description that the uncapped 2021 value is recoverable as `0.5·pct_developing + pct_proficient + 1.5·pct_distinguished` (×100). Alternative if the reconstruction is kept — add an explicit contract `limitations`/note sentence: "2021 is the only 2018+ year whose indicator_score can exceed 100; 2022-2025 are capped at 100 by GaDOE — do not compare >100 values across years", so Data Talk / MCP consumers are grounded on the asymmetry. Either way bump the contract minor version.

### Judgment Call 2: 2022+ `indicator_score` embeds a participation-rate penalty that the contract prose does not mention
- **Severity if confirmed**: LOW
- **Suspicion**: Served descriptions say the 2021 score is the band formula (true) and describe 2022-2025 only as "Indicator Score". In 2022 the published score is `min(formula, 100) × min(1, participation_rate / 0.95)` — on 5,767 rows with participation < 0.95 the score is materially below the band formula (e.g. 708/0105 asian_pacific_islander high science: participation 0.6458, bands give 121.4 → capped 100 × 0.6458/0.95 = 67.98 = published; 7820618 white high science: 55.0 × 0.4296/0.95 = 24.87 = published). A consumer told that the learner bands compose the score (as they exactly do in 2021) would mis-derive 2022 values, and the same penalty presumably applies to 2018-2019 and 2023-2025 where no bands exist to reveal it.
- **Evidence available**: Gold 2022 numeric rows 61,158: rule holds to |Δ| ≤ 0.02 on 61,142; the 16 exceptions all have `participation_rate` NULL (penalty applied on an unpublished rate). Gold 2021: 41,970 numeric rows with participation < 0.95, max |score − formula| = 0.005 (no penalty in 2021).
- **Why uncertain**: Gold reproduces bronze exactly, the bronze doc says nothing about the CCRPI participation adjustment, and the contract makes no false claim — it is an omission in grounding prose, not a contradiction, so it does not meet the Step 6 "contradiction" bar for a Required Fix.
- **Location**: `_emit_contract_and_readme` — `indicator_score` column `description` and/or the contract `notes` in `transform.py`.
- **If confirmed, suggested fix**: Add one sentence to the `indicator_score` description: "From 2018 the CCRPI indicator score is reduced when participation falls below 95% (2022 verified: score = min(band-weighted rate, 100) × min(1, participation_rate/0.95)); the 2021 Achievement Rate carries no such adjustment, which is why the learner bands reproduce it exactly only in 2021." No gold change.

### Judgment Call 3: Un-authored structural invariant — `subject` vocabulary is era-bound
- **Severity if confirmed**: LOW
- **Suspicion**: The contract pins every metric-bearing era boundary with a quality check, but not the categorical one: `reading`/`mathematics_1`/`mathematics_2` exist only 2012-2014, `algebra_i_coordinate_algebra`/`geometry_analytic_geometry` only 2015-2017, the six EOCT/EOC course subjects only 2012-2017, and 2018+ carries only the four broad subjects. A future era mis-route (a 2026 file matching era_2's signature, say) would pass every current check.
- **Evidence available**: Gold `subject` first/last years: reading 2012-2014, mathematics_1/2 2012-2014, algebra/geometry 2015-2017, 9th-grade lit / american lit / biology / economics / physical_science / us_history 2012-2017, english_language_arts / mathematics / science / social_studies 2012-2025 — matching the bronze doc's subject reconciliation exactly today. (The same holds for `RTC` rows existing only 2015-2017 and state rows only 2014+.)
- **Why uncertain**: The contract's data-derived `value_coverage` property already exposes these ranges descriptively, and `/data-review` verified them; whether an enforced check is warranted is a §15b coverage judgment, not a present-day inaccuracy.
- **Location**: `quality_checks=[…]` in `_emit_contract_and_readme`, `transform.py`.
- **If confirmed, suggested fix**: Author `subject_era_coverage` — `SELECT COUNT(*) FROM {object} WHERE (year >= 2018 AND subject NOT IN ('english_language_arts','mathematics','science','social_studies')) OR (year <= 2017 AND subject IN (...) AND …)` split into the three era groups above, `mustBe: 0`; optionally `rtc_rows_only_2015_2017` (`district_code = 'RTC' AND year NOT IN (2015, 2016, 2017)`, `mustBe: 0`).

## Notes

- **Freshness (Precondition 2)** — snippet reported `STALE` on mtime alone (`transform mtime: 2026-07-18T17:12:06Z`, `manifest gen: 2026-07-17T01:06:15Z`, `validation ts: 2026-07-17T01:06:15Z`). mtime staleness is a checkout artifact: `git status --porcelain -- src/etl/education/georgiainsights/ccrpi_content_mastery/` → empty (clean tree); `git log -1 --format='%cI %h %s' -- …/transform.py` → `2026-07-16T21:19:19-04:00 aadf24f6 chore(contracts): regenerate 43 contracts with value_coverage`, i.e. committed 13 minutes after the manifest's `generated_at` (2026-07-16T21:06:15 EDT) — run-then-commit. Treated as FRESH. The topic is `approved: true` (2026-06-12) and the orchestrator's read-only `scripts/check_approved_topics.py` run on 2026-09-03 reported all 56 approved topics (this one included) matching their stored `approved_gold_sha256` and all 4 dimension baselines matching — the gold on disk is the approved gold (`c86e5c76…` recomputed here too).
- Contract `schema_hash`: `f8e9597e6cc0a0dc077c31b89d6bd3916db8ce038727fce0d8b670b651a8134e`; version 2.1.0; key metric `indicator_score`; grain `year, district_code, school_code, demographic, grade_cluster, subject` (`assessment_type` and `ccrpi_flag` excluded via `exclude_from_grain`).
- Validation summary: 21 pass / 0 fail / 0 warning; 26 contract quality checks pass; FK: 247 district keys, 2,584 school keys, 10 demographic keys.
- Manifest: `total_bronze` = `total_gold` = 1,707,230; `total_filtered` = 0; no `read_loss`, no `masked_values`; `reclassified` = 2021 ×1,772 (reconstruct) + 2023 ×2,683 (cap).
- Risk-hypothesis roll-up: 1 Asian/PI — PASS (explicit combined label); 2 rename typo — PASS (3c flags are all documented gaps); 3 sentinel year — N/A (filename = School Year, 13/13); 4 derived aggregates — N/A (aggregates from bronze; feasibility screen clean); 5 dedup inversion — N/A (no overlap years, 0 rows deduped); 6 mutual exclusivity — PASS; 7 semantically wrong mapping — PASS (37/37 entries verified).
- Caveats worth knowing, none a defect: bronze-faithful oddities include 2021 629/0102 white/high/ELA with participation 0.00 yet 100 % distinguished (the table's 150.0 maximum), 2013 647/0114 participation 0 with `No Data` score, and 21 + 73 participation rows above 1.0 in 2012-2013 (max 1.084) — all preserved verbatim and documented in the contract. `No Data` is nulled by the `strict=False` cast rather than by `SUPPRESSION_VALUES`; the outcome is identical and the marker counts reconcile exactly.
- Review method: bronze was re-read string-typed (pandas `dtype=str`, NA coercion disabled) into a scratchpad cache so every marker string was visible; gold was queried from the year partitions. No file other than this report was created or modified in the repository.

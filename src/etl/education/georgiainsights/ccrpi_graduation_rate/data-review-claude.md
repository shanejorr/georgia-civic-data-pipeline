# Data Review: ccrpi_graduation_rate

**Date**: 2026-09-05
**Reviewer**: Claude (automated data review)
**Status**: NEEDS_JUDGMENT

## Summary

No required fixes. This review covers the contract 1.2.0 state (5-year rows re-keyed to the cohort year) and independently confirms the re-key from gold alone: on school-level `all` pairs the impossible `5yr < 4yr - 0.5pp` share is 0.2-1.6% in every year 2017-2024 under cohort keying versus 21.1-38.0% under the old report-year keying, and the state-level 5-year-over-4-year gap is a uniform +1.7 to +2.2pp under cohort keying versus -0.06 to +1.9pp (2024 goes negative) under report-year keying. Every one of the 28 categorical map entries is semantically correct, per-year row counts reconcile exactly to bronze (filtered rows = All-Students-sheet rows joined for counts + cross-family overlap surplus, verified per year), an independent recomputation of the source-precedence merge reproduces gold with 0 mismatches on all five metrics, no 5-year key is published by two sources, and every extreme, ordinary, sentinel-year, dedup-winner, and suppression trace (37 traces across all six families) matches bronze. The combined `asian_pacific_islander` convention is positively confirmed (2023 state race buckets sum to exactly the 134,822 cohort). Validation is 21/21. v1 parity: DIFFERS, explained — the 2026-06-24 column rename (`cohort_size`/`graduate_count`/`target` -> `num_cohort`/`num_graduates`/`indicator_target`, commit 38f21e24) already broke byte parity, and today's 1.2.0 re-key moves every 2017-2020 `5_year` row one year earlier than v1 keyed it and keeps both the 2022 workbook's 2021-cohort slice (6,420 rows) and the standalone December 2021 release (6,683 rows, now the 2020 cohort) in full where v1 anti-joined one against the other. Two judgment calls remain, both documentation-level: source-published district aggregates that are infeasible against their own school rows (~1% of district-years; copied faithfully), and the contract's alignment sentence stated without its tolerance.

## Manifest Verification

| Column | Entries | Bronze seen | Unmapped | Status |
|--------|---------|-------------|----------|--------|
| demographic | 20 (effective slice of `DEMOGRAPHIC_ALIASES`) | 20 | 0 | PASS |
| rate_type | 5 (2 bronze `Graduation Rate Type` labels + 3 literal synthetic values) | 5 | 0 | PASS |
| ccrpi_flag | 3 | 3 (`G`, `R`, `Y`; `NA` nulled at read) | 0 | PASS |

**2a Completeness.** `bronze-data-structure.md` documents 20 distinct demographic labels (10 standard, the `American Indian/Alaskan Native` drift, and the 9 GOSA-CSV-only labels incl. `Limited English Proficient`); `bronze_values_seen` carries exactly those 20. `Graduation Rate Type` (`4-year graduation rate`/`5-year graduation rate`) and `Flag` (`G`/`Y`/`R`/`NA`) are fully seen. A full string-typed re-read of every sheet of every readable file (223,927 rows) found `Flag` in {G, Y, R, NA} only — no `G*` in any year, matching the contract's "never awards green_star" claim. 26 readable files -> 26 `files_processed` entries (7 A, 3 B, 10 C, 1 D, 4 E, 1 F); the 125-page PDF is excluded by extension as documented.

**2b Correctness — every entry reviewed (verified against `src/utils/demographics.py` `DEMOGRAPHIC_ALIASES` + `DEMOGRAPHIC_CATEGORIES`):**

| Bronze -> gold | Correct? |
|---|---|
| `ALL STUDENTS` -> `all` | Yes (category `aggregate`) |
| `ASIAN/PACIFIC ISLANDER` -> `asian_pacific_islander` | Yes — explicit combined label -> combined bucket (§5b) |
| `BLACK` -> `black` | Yes |
| `HISPANIC` -> `hispanic` | Yes |
| `WHITE` -> `white` | Yes |
| `MULTI-RACIAL` -> `multiracial` | Yes |
| `AMERICAN INDIAN/ALASKAN` -> `native_american` | Yes (pre-2022 label) |
| `AMERICAN INDIAN/ALASKAN NATIVE` -> `native_american` | Yes (2022+ label; same population, never both in one file) |
| `ECONOMICALLY DISADVANTAGED` -> `economically_disadvantaged` | Yes |
| `NOT ECONOMICALLY DISADVANTAGED` -> `not_economically_disadvantaged` | Yes (complement, not a rollup) |
| `STUDENTS WITH DISABILITY` -> `students_with_disabilities` | Yes |
| `STUDENTS WITHOUT DISABILITY` -> `students_without_disabilities` | Yes (complement) |
| `ENGLISH LEARNERS` -> `english_learners` | Yes |
| `LIMITED ENGLISH PROFICIENT` -> `english_learners` | Yes — GOSA's legacy name for the same EL population; the only EL label in Family F, never co-occurs with `English Learners` in a file |
| `MALE` -> `male` / `FEMALE` -> `female` | Yes |
| `MIGRANT` -> `migrant` | Yes |
| `HOMELESS` -> `homeless` | Yes |
| `FOSTER` -> `foster_care` | Yes |
| `ACTIVE DUTY` -> `active_duty` | Yes (active-duty dependents; correctly NOT aliased to `military_connected`) |
| `4-YEAR GRADUATION RATE` -> `4_year` / `5-YEAR GRADUATION RATE` -> `5_year` | Yes |
| literal `4_year` (B/C/F), `5_year` (D), `on_time` (E) | Yes — each family's methodology is fixed by its release (legacy + standalone 4-year + GOSA CSV are all federal 4-year cohort; the 12.08.21 5-Year file is 5-year; SB 431 files are on-time) |
| `G` -> `green` / `Y` -> `yellow` / `R` -> `red` | Yes (§16) |

**2c Contract cross-check.** `gold_values_produced` == contract `enum` for all three columns (demographic 18/18, rate_type 3/3, ccrpi_flag 3/3). **2d** `unmapped_count` = 0 everywhere.

**2e Asian / Pacific Islander (Risk 1): PASS — combined convention positively confirmed.** `grep` of the structure doc finds the explicit `Asian/Pacific Islander` label in every family and no separate Pacific Islander / Native Hawaiian label anywhere. Executed math test at the one year with race-level counts (2023 state `4_year`, via the GOSA CSV): `asian_pacific_islander` 6,390 + `black` 48,580 + `hispanic` 23,773 + `multiracial` 4,881 + `native_american` 276 + `white` 50,922 = 134,822 = the `all` cohort exactly (`2023 state num_cohort total=134822 race_sum=134822 ratio=1.0000`) — the six buckets are exhaustive, so the combined bucket is the right key. (The skill's default script hit `indicator_target` first in 2025 and printed `ratio=5.9535 -> OK`; that column is not a count, so the 2023 count test above is the evidence.)

**2f Mutual exclusivity (Risk 6): PASS — single convention.** Gold emits `asian_pacific_islander` only (no `asian`, no `pacific_islander`); the other same-category pairs present (`economically_disadvantaged`/`not_economically_disadvantaged`, `students_with_disabilities`/`students_without_disabilities`) are complements, not rollups.

**3a Row-count reconciliation** (manifest `by_year`; bronze counts are booked under each row's gold year, i.e. post re-key):

| Year | Bronze | Gold | Filtered | Filtered = All-Students-sheet rows (joined for counts) + overlap surplus |
|------|--------|------|----------|------|
| 2012 | 6,070 | 6,070 | 0 | — |
| 2013 | 6,090 | 6,090 | 0 | — |
| 2014 | 6,160 | 6,160 | 0 | — |
| 2015 | 6,875 | 6,250 | 625 | 625 + 0 |
| 2016 | 6,941 | 6,310 | 631 | 631 + 0 |
| 2017 | 13,782 | 13,150 | 632 | 632 (02.19.18) + 0; gold = 6,320 C + 6,830 re-keyed 2018-workbook 5-year |
| 2018 | 20,778 | 13,740 | 7,038 | 668 (09_19_18) + 6,370 A+C |
| 2019 | 20,748 | 13,400 | 7,348 | 668 + 6,680 A+C |
| 2020 | 20,847 | 13,443 | 7,404 | 674 + 6,730 A+C; 5_year = 6,683 = Family D exactly |
| 2021 | 18,247 | 17,570 | 677 | 677 (12.08.21) + 0; 5_year = 6,420 = 2022 workbook SY2021 slice exactly |
| 2022 | 24,940 | 17,720 | 7,220 | 680 + 6,540 A+C |
| 2023 | 30,875 | 24,275 | 6,600 | 0 + 6,600 A+F; 4_year = 13,075 = Family F exactly (A's 6,600 keys are a subset) |
| 2024 | 26,447 | 18,890 | 7,557 | 687 + 6,870 A+C |
| 2025 | 14,458 | 6,890 | 7,568 | 688 + 6,880 A+C |

Every row reconciles exactly (verified by rebuilding the pre-merge frame through the transform's own family functions: 216,628 pre-merge rows; 46,670 overlapping keys, all `4_year`, all exactly two sources; **0 `5_year` keys with >1 source**). The 10-row 4-year surplus in 2018 and 2020 (gold 7,070/6,760 vs A's 7,060/6,750) is the `RTC` pseudo-district, published only by Family C. The A+C overlap is smaller than C's subgroup sheet in 2018 (6,370 of 6,380) for the same reason. All 14 expected years present; `5_year` continuous 2017-2024; `on_time` 2021-2024.

**3b** Parquet rows 169,958 = manifest `total_gold` (per-year all equal). **3c** Cross-year NULL sweep flags: `num_cohort`/`num_graduates` >=95% NULL in 2012-2014 (legacy files publish no counts) and 2017-2020 (counts exist only on `all` rows in Family C years and never on 5-year rows: e.g. 2017 = 5,688 + 6,830 NULL of 13,150 = 95.2%); `indicator_target`/`ccrpi_flag` >=95% NULL in 2012-2016 (pre-CCRPI), 2020 (COVID `NA`), 2021 (2022 workbook omitted the columns; 2021 4-year is Family C). All four are documented bronze gaps, not rename bugs — the per-(year, rate_type) table confirms the populated slices are exactly the contract's: `4_year` targets in 2018/2019/2023/2024/2025, `5_year` in 2017/2018/2022/2023/2024, counts on 4_year 2015+ and every on_time row.

## Column Coverage

| Bronze column(s) | Gold column | Status |
|---|---|---|
| COHORT YEAR / Cohort Year (B), School Year (A), Year (E), LONG_SCHOOL_YEAR (F), filename (C/D) | `year` | MAPPED (cross-checked per file; A 5-year rows re-keyed; F `2022-23` -> 2023) |
| REPORTING LEVEL / Reporting Level / DETAIL_LVL_DESC | (pipeline `detail_level`) | CORRECTLY EXCLUDED — cross-checked against ALL-sentinel derivation (raises on disagreement), then encoded by geography NULL-ness |
| SYSTEM ID / System ID / SCHOOL_DSTRCT_CD | `district_code` | MAPPED (zfill(3); 3- and 7-char codes + `RTC` only) |
| SYSTEM NAME / System Name / SCHOOL_DSTRCT_NM | — | CORRECTLY EXCLUDED (districts dimension) |
| SCHOOL ID (incl. `SCHOOL ID ` trailing-space variant) / School ID / INSTN_NUMBER | `school_code` | MAPPED (zfill(4); all 4-char) |
| SCHOOL NAME / School Name / INSTN_NAME | — | CORRECTLY EXCLUDED (schools dimension) |
| Grade Configuration / GRADES_SERVED_DESC | — | CORRECTLY EXCLUDED (school attribute) |
| Grade Cluster | — | CORRECTLY EXCLUDED (constant `H`) |
| REPORTING CATEGORY / REPORTING LABEL / Reporting Category Code / Reporting Label / LABEL_LVL_1_DESC | `demographic` | MAPPED (`Grad Rate -` prefix stripped for F) |
| Graduation Rate Type | `rate_type` | MAPPED (+ literal per family) |
| GRADUATION RATE / Graduation Rate / PROGRAM_PERCENT | `graduation_rate` | MAPPED (÷100) |
| On-Time Graduation Rate | `graduation_rate` where `rate_type = on_time` | MAPPED — the structure doc proposed a separate `on_time_graduation_rate` column; the transform keeps it as a `rate_type` slice of the same graduation event (§2a same family), never blended into 4-year rows |
| GRADUATION CLASS SIZE / Graduation Class Size / TOTAL_COUNT | `num_cohort` | MAPPED (doc name `graduation_class_size`; canonical vocabulary) |
| Total Enrolled (E) | `num_cohort` on `on_time` rows | MAPPED (doc proposed `total_enrolled`; the on_time denominator semantics are documented in the column description) |
| TOTAL GRADUATED / Total Graduated / PROGRAM_TOTAL | `num_graduates` | MAPPED |
| Target | `indicator_target` | MAPPED (÷100; doc name `ccrpi_target` — `src/utils/vocabulary.py` maps `target`/`ccrpi_target` -> `indicator_target`, used by all three CCRPI contracts) |
| Flag | `ccrpi_flag` | MAPPED |
| `FAQs` / `Details` sheets; `...12.14.23.pdf` | — | CORRECTLY EXCLUDED (metadata; PDF superseded by the GOSA CSV) |

Every gold column traces to a bronze column; nothing is fabricated. The transform's data-loss claims for the two-sheet combine were re-verified against bronze: Family D's `ALL Student` sheet (669 rows) is a strict subset of its `Subgroup` ALL rows (671) with 0 rate mismatches; the 09_19_18 file's 30 All-Students-only entities all carry `Too Few Students` in class size, graduates, and rate; and in every Family C file the All-Students-sheet rate equals the Subgroup-sheet ALL rate (0 diffs in nine files; one 0.01pp diff in 12.08.21).

**Contract prose fidelity.** No contradictions with `bronze-data-structure.md` (as corrected by its Corrections §7). Checked and confirmed against data: `5_year` 2017-2024 keyed to the cohort year; `on_time` 2021-2024 school-level only (0 district/state on_time rows); `RTC` 2015-2018 only (10 rows each year, 4_year); `indicator_target` observed range [0.022, 0.9] (manifest min 0.022 in 2025, max 0.9); the target/flag coverage slices; "~200 small-cell 2023 keys carry the GOSA CSV rate" (exactly 210 keys where the CCRPI workbook is `TFS` and the CSV publishes); "reconciles only to ~0.4pp even within one release" (max within-release deviation 0.004 in 2017, <=0.0005 in the other single-release years); combined race bucket; suppression markers. One wording nit is routed to Judgment Call 2.

## Value-Level Spot Checks

All bronze values below were read string-typed from the cached full-sheet dump; gold from the parquet.

**4a Extreme rows (global max/min of every metric):**

| Metric | Gold row | Bronze | Verdict |
|---|---|---|---|
| `num_cohort` max 142,094 / `num_graduates` max 123,910 | 2025 state `all` 4_year: rate 0.8722, target 0.8562, green | `2025 4-Year Cohort ... by Student Group.xlsx` `ALL Student` State row: `Graduation Class Size` 142094, `Total Graduated` 123910, `Graduation Rate` 87.2; `2025 CCRPI ...` state 4-year: `Graduation Rate` 87.22, `Target` 85.62, `Flag` G (A's rate wins over C's 87.2) | MATCH |
| `num_cohort` min 10 (39 rows, all 2023) | 2023 district 613 `hispanic`: 1.0 / 10 / 10 | GOSA CSV District/613/ALL `Grad Rate -Hispanic`: PROGRAM_TOTAL 10, PROGRAM_PERCENT 100, TOTAL_COUNT 10 (also 635/ALL Asian/Pacific Islander 10/100/10 -> 1.0/10/10) | MATCH — the GOSA portal's suppression floor is 10 where the standalone releases' is 15 |
| `num_graduates` min 0 (74 rows: 57 4_year, 17 on_time) | 2017 733/0107 `all`: 15 / 0 | `...02.19.18.xlsx` All Students: Taylor County 733/0107 `Graduation Class Size` 15, `Total Graduated` 0 | MATCH |
| `indicator_target` max 0.9 | 2017 5_year district 602 `black`: 1.0 / 0.9 / green | `2018 CCRPI ...` 602/ALL Black 5-year: rate 100, `Target` 90, `Flag` G, `School Year` 2018 -> re-keyed to 2017; same file's 4-year row (88 / 90 / R) lands in 2018 4_year as 0.88 / 0.9 / red | MATCH |
| `indicator_target` min 0.022 | 2025 4_year district 891 (DJJ) `students_with_disabilities`: 0.0278 / 0.022 / green | `2025 CCRPI ...` 891/ALL SWD 4-year: rate 2.78, `Target` 2.2, `Flag` G; its SY2024 5-year row (11.54 / 19.58 / R) lands in 2024 5_year as 0.1154 / 0.1958 / red | MATCH |
| `graduation_rate` max 1.0 | 2012 district 781 `asian_pacific_islander` | `2012 ... .xls` System/781/ALL Marietta City `Asian/Pacific Islander` GRADUATION RATE 100 | MATCH |
| `graduation_rate` min 0.0 | 2024 on_time 667/1817 `all`: 0.0 / 70 / 0 | `2024 On Time Graduation Rate.xlsx` Gwinnett 667/1817: `Total Enrolled` 70, `Total Graduated` 0, rate 0 | MATCH |

**4b Ordinary traces — Appling County 601 / school 0103 / `Black`, every era:**

| Era / file | Bronze | Gold | Verdict |
|---|---|---|---|
| B1 2012 | GRADUATION RATE 66.1 | 2012 4_year 0.661 | MATCH |
| B2 2013 | 94.4 | 0.944 | MATCH |
| B3 2014 | 79.6 | 0.796 | MATCH |
| C1 2015 (Subgroups) | 83.929 | 0.83929 | MATCH |
| C2 2016 | 83.1 | 0.831 | MATCH |
| C3 02.19.18 | 83.019 | 2017 4_year 0.83019 | MATCH (filename 2018 -> data year 2017) |
| A1 2018 wb | 4-year Target 83.53 G; 5-year Target 83.59 G | 2018 4_year target 0.8353 green; **2017** 5_year target 0.8359 green | MATCH (re-key) |
| C3 09_19_18 | 97.5 | 2018 4_year 0.975 (= A's, exact) | MATCH |
| A1 2019 wb | 4-year Target 90 G; 5-year Target 85.13 G | 2019 4_year 0.9 green; **2018** 5_year 0.8513 green | MATCH |
| A1 2020 wb | Target NA / Flag NA both types | 2020 4_year + 2019 5_year: NULL/NULL | MATCH |
| C3 11_20_20 | 84.21 | 2020 4_year 0.8421 | MATCH |
| D 12.08.21 | 84.21 | **2020** 5_year 0.8421 | MATCH |
| C3 12.08.21 (disclaimer row) | 86.36 | 2021 4_year 0.8636 | MATCH |
| E 2021 | 53 / 47 / 88.68 | 2021 on_time 0.8868 / 53 / 47 | MATCH |
| A2 2022 wb | SY2022 4-year + SY2021 5-year rows | 2022 4_year 0.9787; 2021 5_year 0.8657 | MATCH |
| C3 10_06_22 | 97.87 | 2022 4_year 0.9787 (= A's) | MATCH |
| E 2022 | 44 / 43 / 97.73 | 0.9773 / 44 / 43 | MATCH |
| A1 2023 wb | 4-year Target 90 G; 5-year (SY2022) Target 86.67 G | 2023 4_year 0.9 green; 2022 5_year 0.8667 green | MATCH |
| F GOSA | 51 / 91.07 / 56 | 2023 4_year 0.9107 / 56 / 51 | MATCH |
| E 2023 | 46 / 44 / 95.65 | 0.9565 / 46 / 44 | MATCH |
| C3 2024 | 91.94 | 2024 4_year 0.9194 | MATCH |
| E 2024 | 54 / 50 / 92.59 | 0.9259 / 54 / 50 | MATCH |

Same entity, `all` demographic, 2017-2022: 02.19.18 All Students 231/191/82.684 -> 2017 4_year 0.82684/231/191; 2018 CCRPI 4-year 88.76 (Target 83.2 G) -> 2018 4_year 0.8876/0.832/green with counts 249/221 from 09_19_18; 2018 CCRPI 5-year 83.55 (Target 87.96 R) -> **2017** 5_year 0.8355/0.8796/red; 2019 CCRPI 4-year 90.16 (89.28 G) -> 2019 4_year; 2019 CCRPI 5-year 89.56 (83.92 G) -> **2018** 5_year 0.8956/0.8392/green; 5-Year 12.08.21 93.18 -> **2020** 5_year 0.9318; 2022 CCRPI SY2021 5-year 87.9 -> 2021 5_year 0.879; SY2022 4-year 91.98 -> 2022 4_year 0.9198. All MATCH. District row 601/ALL `all` counts trace to each Family C All-Students sheet (not reproduced here; the independent merge recomputation below covers every row).

**4c Sentinel year-attribution (Risk 3): PASS.** The transform carries year-bearing logic (`FILENAME_DATA_YEARS`, the `year - 1` re-key, `parse_school_year`). Traced: (i) `2018 CCRPI` state 5-year `82.8` / Target `82.81` / Flag `Y` with `School Year` 2018 -> gold **2017** 5_year 0.828 / 0.8281 / yellow; (ii) `5-Year Graduation Rate by Subgroup 12.08.21.xlsx` state `85.63` -> gold **2020** 5_year 0.8563; (iii) `...02.19.18.xlsx` -> 2017; (iv) GOSA `LONG_SCHOOL_YEAR = 2022-23` -> 2023; (v) 2022 workbook `School Year = 2021` 5-year rows -> 2021 (label kept, no re-key — the dual-year workbooks already carry the cohort year). Independent cohort-alignment evidence from gold (school-level `all` pairs, share with 5yr < 4yr - 0.005): current keying 2017 1.6%, 2018 1.6%, 2019 0.7%, 2020 0.2%, 2021 0.5%, 2022 0.2%, 2023 1.5%, 2024 1.1%; counterfactual report-year keying 34.2%, 27.0%, 36.5%, 24.6%, 21.1%, 28.0%, 30.7%, 38.0%. District level, all demographics: 0.7-3.4%. State-level 5yr - 4yr same-cohort gap: +2.24, +2.17, +2.20, +1.81, +2.16, +1.99, +1.91, +1.72pp (2017-2024); under report-year keying it would be +1.24, +1.71, +0.40, +1.94, +1.79, +1.69, +0.83, **-0.06**pp. The in-code guard (`_check_five_year_cohort_alignment`, 5% threshold) sits well between the two regimes.

**4d Aggregate-row reconciliation (Risk 4): aggregates COME FROM BRONZE; feasibility screen run.** State vs sum of district `num_cohort`: ratio 1.011-1.015 every year 2015-2025 for `all` (state > district sum, consistent with students not attributed to a district), and every 2023 state rate lies inside its district-implied bounds (27/27). District vs its own school rows on `4_year` rows with counts (3,771 district-years): 0 districts below their largest school's cohort; **39 (1.0%) below the sum of their visible school cohorts**, 54 with graduates below the visible school sum, and 4 published district rates outside the school-implied bounds. Traced the worst to bronze and each is copied byte-for-byte from the source: `2016 4-Year Cohort ...` Whitfield County 755 System row `Graduation Class Size` 956 / `Total Graduated` 709 (74.2%) against its four school rows 209/187, 272/255, 196/101, 302/267 (sum 979/810 = 82.7%); `...11_26_19.xlsx` Atlanta 761 System 3215/2506 vs 18 schools summing 3238/2505; `...09_19_18.xlsx` Douglas 648 System 2191/1896 vs 2216/1897; GOSA CSV 2023 Colquitt 635 `Students Without Disability` District 421/89.8/469 vs its only unsuppressed school 1554 426/90.8/469 (identical cohort, 5 fewer graduates at the district level). -> Judgment Call 1 (source pattern, not a transform defect).

**4e Dedup tie-break (Risk 5): PASS.** Overlap years: 2018/2019/2020/2022/2024/2025 (A vs C) and 2023 (A vs F), 46,670 keys. The full precedence merge was recomputed independently (sort by rank, first non-null per metric) and compared to gold on every key: `graduation_rate`, `num_cohort`, `num_graduates`, `indicator_target`, `ccrpi_flag` — **0 mismatches each**. Where A and C both publish a rate they agree exactly in 2018, 2022, 2024 (3,534 / 3,735 / 3,802 keys) and differ >0.5pp at only 5 keys in 2019 (all district 614) and 10 in 2025 (all DeKalb 644 / Dunwoody High 5055); A and F differ >0.5pp at 8 keys in 2023 (all Greene County 666). Traced: 2025 644/5055 `black` — `2025 CCRPI` 86.11 (Target 86.89 R) vs `2025 4-Year Cohort` 78.48 -> gold 0.8611 / 0.8689 / red (A wins); all 23 disagreeing keys carry A's value in gold. 2023 601/ALL `multiracial` — `2023 CCRPI` `TFS`/NA/NA vs GOSA 12/100/12 -> gold 1.0 / 12 / 12 (F's rate survives where A suppressed; 210 such keys). 2023 666/0401 `all` — `2023 CCRPI` 84.85 (Target 86.43 R) vs GOSA 79/79.8/99 -> gold 0.8485 / 99 / 79 / 0.8643 / red (A's rate + F's counts, the documented cross-cutoff mix; 79/99 = 0.798 is 5.05pp from the served rate — see Notes).

**4f Suppression semantics: PASS (10/10).** One bronze cell per marker traced to a NULL gold cell: `TFS` (2018 CCRPI rate, 601/0103 Asian/Pacific Islander -> NULL), `No Data` (2018 CCRPI rate, American Indian/Alaskan -> NULL), `Too Few Students` and `No Data Found` (2012 rate, 601/0103 and 602/0103 -> NULL), `NA` Target (2020 workbook, 601/0103 ALL Students -> NULL), `TFS` Target (2018 CCRPI -> NULL), `Too Few Students` `Total Enrolled` and `No Data` rate (2024 On Time -> NULL `num_cohort` / `graduation_rate`), `TFS` `TOTAL_COUNT` (GOSA 601/ALL Active Duty -> NULL), `Too Few Students` `Graduation Class Size` (2024 4-Year 604/0183 -> NULL). The bronze-wide scan found no non-numeric value outside {TFS, Too Few Students, NA, No Data, No Data Found} in any metric column, so the `strict=False` casts NULL nothing unexpected.

## Validation Cross-Read

`_validation.json` (2026-09-05T21:03:53Z): passed, 21 pass / 0 fail / 0 warning — `contract_parquet_schema` (40 files), `contract_quality_sql` (17/17), `grain_uniqueness` (year, district_code, school_code, demographic, rate_type), `foreign_keys` (230 district keys, 589 school keys, 18 demographic keys resolve), `geography_nulling` x3, `null_rate_spikes`, `percentage_scale`, `demographics`, `id_formatting` all pass. Contract `schema_hash`: `cf373e5d8659c44afb7259a01d4ee2a163cca28d3b0665bc3675780b73b39e37` (version 1.2.0).

**5b §4b masking audit: N/A — no masks.** `transform.py` has no `_null_*` masking helper (`_null_fill` only NULL-fills columns a family never publishes); the manifest has no `masked_values` section; every observed value is inside its unit bounds (contract range checks pass), consistent with the docstring's "No §4b masks".

**5c §15b coverage judgment: adequate.** The 17 quality checks cover the topic's real cross-column invariants: flag requires target+rate; 4_year count co-nullity; counts publication coverage (no counts on 5_year / 2012-2014 / non-`all` outside 2023); numerator <= denominator; on_time rate reconciles with its counts to 0.0001; on_time all-or-nothing suppression; on_time school-level only; 5_year never carries counts; target/flag publication slices (which also pins the re-key: 5_year targets only in 2017/2018/2022/2023/2024). The 5yr >= 4yr cohort invariant is intentionally an in-code threshold guard rather than a contract check because 0.2-1.6% of pairs legitimately violate it (publication cutoffs), so `mustBe: 0` cannot hold. `target present => rate present` is correctly NOT authored (bronze publishes `Target 59.16` with `Graduation Rate TFS`, e.g. 2018 State Schools Economically Disadvantaged 5-year).

**5d v1 parity:**

```
DIFFERS from v1
  v1:  c4ce73c682927a8b4fbecd342109ff59020404cc2a726427be6e70a3e43f0992
  now: aa92a5b3465660896c666176afa2d7db685857dd40defcbdfc1f825cca1ce14c
```

Explained. (1) The 2026-06-12 rebuild matched v1 byte-for-byte (commit ec76730a "parity MATCH x2"); the 2026-06-24 column rename (commit 38f21e24: `cohort_size`/`graduate_count`/`target` -> `num_cohort`/`num_graduates`/`indicator_target`) changed the hash without changing values. (2) Today's 1.2.0 (commit 8bb190b0) re-keys every `5_year` row of the 2018/2019/2020 workbooks to `School Year - 1` and pins the standalone 12.08.21 file to the 2020 cohort (v1 `FILENAME_DATA_YEARS` had it at 2021 and, per v1's docstring lines 1545-1567, anti-joined Family A's SY2021 5-year rows against it); gold now keeps the 2022 workbook's 2021 slice in full (6,420 rows at 2021) and Family D in full (6,683 rows at 2020) with zero overlap. The current hash equals `topic-status.yaml`'s `approved_gold_sha256` (approved 2026-09-05), so the served baseline is this state.

## Cross-Era Consistency

- **Overlap years** (4_year only): 2018, 2019, 2020, 2022, 2024, 2025 (A+C), 2023 (A+F) — resolved by precedence, recomputed and matched (4e). No 5_year overlaps after the re-key.
- **Era-boundary continuity (3d):** state `all` 4_year rate 0.726 (2014, legacy) -> 0.78953 (2015, standalone) is the documented real jump in Georgia's 4-year rate; every other adjacent-year ratio is 0.998-1.022 for the rate and 0.979-1.032 for the counts (no >10x jumps, no 1.5-2x reverting shifts). School-level mean `all` rate rises monotonically 0.69 (2012) -> 0.89 (2025) with 5_year always 2-3pp above 4_year for the same cohort and on_time ~5-7pp above 4_year. `indicator_target` means 0.79-0.84 across all flag-bearing slices.
- **Cross-year NULL sweep (3c):** four flags, all documented bronze gaps (see Manifest Verification); no era-localized rename signature.
- **Cross-source rate agreement:** A vs C exact at 3,534/3,534 (2018), 3,597/3,602 (2020), 3,735/3,735 (2022), 3,802/3,802 (2024), 3,576/3,583 (2019), 3,892/3,912 (2025); A vs F exact at 3,647/3,660 (2023). The disagreements cluster in three districts (614 in 2019, 666 in 2023, 644 in 2025) — later corrections between releases; A wins by precedence throughout.
- **Rate vs count reconciliation on 4_year rows:** within single-release years max |rate - grads/cohort| is 0.004 (2017) and <=0.0005 elsewhere; cross-release years reach 0.0128 (2019, 1 row), 0.0505 (2023, 8 rows) and 0.0397 (2025, 1 row) — 10 rows of 13,063 with both published.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | `_require_columns` guards every family's rename before `select`; drops are the documented dimension/constant columns only |
| Era routing correctness | PASS | `_classify_file` puts all 26 files in the manifest-recorded families (7 A incl. the un-prefixed 2020 file, 3 B, 10 C, 1 D, 4 E, 1 F); C vs D split by filename prefix because their schemas are identical |
| Filter logic logged + justified | PASS | No row filters; the only non-emitted rows are the All-Students-sheet rows (joined for counts) and Family D's `ALL Student` sheet — both re-verified lossless (Column Coverage) |
| Normalization map completeness | PASS | 20/20 documented demographic labels seen; `Grad Rate -` prefix stripped before the shared aliases |
| `strict=False` casts | PASS | Bronze-wide scan: no non-numeric value outside the five known markers in any rate/count/target column |
| Dedup keys + tie-break | PASS | Within-family collision guard + precedence merge; independent recompute = gold on all five metrics; 0 `5_year` overlaps |
| Year extraction | PASS | Per-file cross-checks (A: `{year-1, year}` subset test + post-re-key invariant; B/E: single value = filename; F: `2022-23`); sentinel traces (4c) |
| §4b masking (5b) | N/A | No masks; none warranted |
| Freshness precondition | NOTE | `transform.py` mtime (21:23:44Z) postdates the manifest (21:03:53Z) — see Notes; content is unchanged |

## NEEDS_JUDGMENT

### Judgment Call 1: Source-published district aggregates that are infeasible against their own school rows
- **Severity if confirmed**: LOW
- **Suspicion**: About 1% of district-year `all` rows (39 of 3,771 screened) publish a cohort smaller than the sum of their visible schools' cohorts, 54 publish fewer graduates than their visible schools sum to, and 4 published district rates fall outside the bounds their school rows imply. The largest: 2016 Whitfield County (755) district 956 cohort / 709 graduates (74.2%) vs four schools summing 979 / 810 (82.7%); 2019 Atlanta (761) 3,215 vs 3,238; 2023 Colquitt (635) `students_without_disabilities` district 421/469 vs its single unsuppressed school 426/469 in the same CSV.
- **Evidence available**: Every case traced is byte-identical to the bronze row (`2016 4-Year Cohort ... All Students` 755 System row `956` / `709`; `...11_26_19.xlsx` 761 System `3215` / `2506`; GOSA CSV 635 District `421` / `89.8` / `469` vs School 1554 `426` / `90.8` / `469`). The state rows are feasible against district rows in every year (27/27) and the state-over-district ratio is a stable 1.011-1.015. School codes are reused across districts within a year (872 rows), so a school row can legitimately belong to the district it is listed under; the gap is inside the source's own aggregation.
- **Why uncertain**: Both the district row and the school rows are published values; nothing identifies which side is wrong (within-district transfers, late corrections, or students assigned to a district but no school could each explain a shortfall), so neither a pinned repair nor a §4b mask is justified.
- **Location**: n/a (copied as published by every family transform; the contract `limitations` text is auto-derived)
- **If confirmed, suggested fix**: Add one sentence to the contract's `limitations` (via the `limitations=` kwarg of `write_data_dictionary` in `_emit_contract_and_readme`): "District and state rows are the source's published aggregates, not sums of the school rows; in ~1% of district-years the published district cohort or graduate count is smaller than the sum of its listed schools (largest gap 2016 Whitfield County, 101 graduates), and for `4_year` rows the CCRPI rate and the standalone-release counts on one row can disagree by up to 5pp (10 rows, districts 614/644/666)." Recommendation: add it — it costs nothing and Data Talk otherwise has no grounding for a "why don't the schools add up" question.

### Judgment Call 2: The contract's cohort-alignment sentence omits its tolerance
- **Severity if confirmed**: LOW
- **Suspicion**: The `year` description says the re-key "rests on a cohort-alignment test ... a 5-year rate cannot fall below its own cohort's 4-year rate." Stated absolutely, a grounded answer could assert that no `5_year` row is ever below its `4_year` row, but 33 school-level `all` pairs (0.9% of 3,556) sit more than 0.5pp below, and the transform's own test tolerates that (`COHORT_ALIGNMENT_TOLERANCE = 0.005`, threshold 5%).
- **Evidence available**: Per-year violation shares from gold: 7/440, 7/442, 3/440, 1/442, 2/440, 1/446, 7/454, 5/452 (2017-2024). The bronze doc's Corrections §7 states the same test *with* the 0.5pp tolerance.
- **Why uncertain**: It is a rationale sentence, not a data claim about every row; whether it needs the qualifier is a prose judgment.
- **Location**: `_emit_contract_and_readme`, `year` column `description`
- **If confirmed, suggested fix**: Reword to "...a 5-year rate should not fall below its own cohort's 4-year rate — fewer than 2% of school pairs do so by more than 0.5pp under this keying, versus 21-38% under the report-year keying it replaces."

## Notes

- **Freshness caveat.** The skill's freshness script reports `STALE` because `transform.py`'s mtime (2026-09-05T21:23:44.933Z) is 20 minutes newer than the manifest (21:03:53Z). The content is not: the working tree is byte-identical to HEAD, the file's last content commit is 8bb190b0 (21:06:29Z, 2.5 min after the manifest, the commit that introduced the re-key and contract 1.2.0), and the contract, `bronze-data-structure.md`, and `data-review-codex.md` share the identical millisecond mtime — a git checkout touch (the 21:51Z main/staging switch is in the reflog), not an edit. Review proceeded on that basis; re-running the transform would reproduce the same gold (the schema/quality state is what `_validation.json` validated at 21:03:53Z and the gold hash equals the approved baseline).
- Contract `schema_hash` `cf373e5d8659c44afb7259a01d4ee2a163cca28d3b0665bc3675780b73b39e37`; validation 21 pass / 0 fail / 0 warning; 169,958 gold rows in 40 parquet files across 14 years; manifest `read_loss` events 0, no `masked_values` / `reclassified` sections.
- `value_coverage` cross-check: `5_year` rows-with-rate 29,099 = sum of per-year non-null 5_year rates (3,491 + 3,512 + 3,572 + 3,665 + 3,664 + 3,662 + 3,737 + 3,796); `on_time` 8,548 = 2,057 + 2,126 + 2,170 + 2,195.
- 2023 `4_year` carries 13,075 rows = the GOSA CSV exactly: the CCRPI workbook's 6,600 keys are a subset; the other 6,475 keys are the 8 CSV-only demographics (5,552 rows) plus ~66 small entities the CCRPI workbook does not list (923 rows, e.g. 87 `black` / 87 `native_american` keys), all served with the CSV's own rate and counts.
- The GOSA CSV's suppression floor is 10 (39 rows with `num_cohort` = 10, all 2023) versus 15 in every standalone release — a source-side difference, not a transform artifact.
- Documentation drift outside this review's fix scope: `bronze-data-structure.md`'s Gold Schema Classification refers to `FILE_YEAR_OVERRIDES` and `SKIP_FILES` (the transform uses `FILENAME_DATA_YEARS` and extension filtering), and its Era D1 / "Year representation" bullets still carry the superseded 2021 inference that Corrections §7 retracts; `src/etl/education/CLAUDE.md`'s naming table lists the CCRPI target column as `target` while the canonical vocabulary (`src/utils/vocabulary.py`) and all three CCRPI contracts use `indicator_target`.
- Scratch artifacts (bronze cache, pre-merge frame, scripts) live in the session scratchpad only; nothing outside this report was written to the repo.

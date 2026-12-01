# Data Review: georgia_student_growth_model_end_of_grade

**Date**: 2026-09-05
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Gold is a faithful long-format projection of all 18 bronze workbooks: 111,678 rows
equal the independently recomputed sheet-rows x subject-blocks for every file, both
categorical maps are semantically correct with zero unmapped values, every extreme
and ordinary value trace (39 rows across all six eras, all three detail levels) matches
bronze after the documented /100 scaling, and the aggregate feasibility screen is clean
at every level (district vs school sums, state vs district sums, district medians
inside their school-median envelope). Today's state-school promotion is verified end
to end: the 174 promoted 2015-2017 rows (72/68/34) equal the bronze KEY counts, the
retained `799` umbrella district row sums exactly to the three promoted campus rows on
every (grade, subject), 2018-2019 campus district rows are identical to their school
rows, and Milestones EOG / attendance / enrollment-by-grade key the same schools the
same way. v1 parity: **DIFFERS** — fully explained by three intentional column renames
(commit 38f21e24: `num_received_sgp` -> `num_sgp_received`, `pct_received_sgp` ->
`sgp_received_rate`, `pct_typical_or_high_growth` -> `pct_sgp_typical_or_high_growth`)
and today's 174-row `district_code` promotion (9fbaeb00); the rebuild commit 03c10a1f
recorded a byte-identical MATCH before those changes. One LOW required fix: the served
`district_code` description claims the promotion matches "every sibling topic", but
SGM EOC and Milestones EOC gold still key these schools on bare `799` in 2015-2017.
Two judgment calls: 0.0 rates preserved on 34 empty-cohort rows (bronze's own 2019
files NULL the same cells), and a 2019-only internal inconsistency between
`sgp_median` and `pct_sgp_typical_or_high_growth` on 147 near-boundary rows.

**Freshness note.** The gate reported STALE by mtime only (`transform.py` mtime
21:23:44Z vs manifest `generated_at` 21:09:57Z). Content-level consistency was verified
instead: `transform.py` is clean in git and its last commit (9fbaeb00, 21:12Z) landed
three minutes after the run — the later mtime is a checkout touch; the contract's served
text (the `district_code` description, `version: 1.1.0`, every column description) is
verbatim identical to the transform's `write_data_dictionary` strings; and the computed
gold hash `2627fae6…906db` equals `approved_gold_sha256` in `topic-status.yaml`. The
review proceeds on that basis.

## Manifest Verification

| Column | Entries | Bronze seen | Unmapped | Status |
| --- | --- | --- | --- | --- |
| `grade_level` | 12 | 12 (all 12 map keys observed) | 0 | PASS |
| `subject` | 6 | 6 (all 6 map keys observed) | 0 | PASS |

**`grade_level` map — every entry reviewed:**

| Bronze | Gold | Correct? |
| --- | --- | --- |
| `4` / `5` / `6` / `7` / `8` (in-file `Grade`/`GRADE` column, 2015-2018 per-grade sheets, 2016-2019 + 2023 state sheets) | `04` / `05` / `06` / `07` / `08` | Yes — zero-padded canonical codes |
| `ALL` (2016-2019 state `GRADE` column) | `all` | Yes — the published across-grades aggregate |
| `ALLGRADES` (sheet-name token, sheets with no grade column) | `all` | Yes |
| `GRADE4` … `GRADE8` (sheet-name token, 2019 + 2023 system/school per-grade sheets) | `04` … `08` | Yes |

Completeness: the structure doc's grade representations (integer 4-8, string `ALL`/`4`-`8`,
`EOG_Grade4_2019_System` / `Grade4_System_2023` sheet tokens, 2015 AllGrades sheets with no
grade column) all appear in `bronze_values_seen`. Contract `enum` = `['all','04','05','06','07','08']`
= `gold_values_produced`. 2023 produces no `all` (verified: 2023 `grade_level` values are
`04`-`08` only), matching the doc ("no ALL row at state level", per-grade sheets only).

**`subject` map — every entry reviewed:**

| Bronze | Gold | Correct? |
| --- | --- | --- |
| `ELA` (flat-era prefix, 2015-2017) | `english_language_arts` | Yes |
| `ENGLISH LANGUAGE ARTS` (super-header, 2018+) | `english_language_arts` | Yes |
| `MATH` (flat-era prefix) | `mathematics` | Yes |
| `MATHEMATICS` (super-header) | `mathematics` | Yes |
| `SCIENCE` (flat-era prefix, 2015-2016 only) | `science` | Yes |
| `SOCIAL STUDIES` (flat-era prefix, 2015-2016 only) | `social_studies` | Yes |

Contract `enum` = `gold_values_produced` (4 values). Subjects by year in gold: 2015-2016 four
subjects, 2017-2023 ELA + Math only — matches the doc's Era 3 subject drop.

**Steps 2e / 2f (Asian-PI conflation, mutual exclusivity):** N/A — this bronze has no
demographic breakdown ("every row is All Students"); gold has no `demographic` column and
no `pct_asian`-style column. The 2e script printed `SKIP: no demographic column`;
`_validation.json` `demographics`: "No demographic column (skipped)". Risks 1 and 6 ruled out.

**Row-count reconciliation** (manifest vs independent recount of sheet rows x subject blocks):

| Year | Bronze (manifest) | Gold | Filtered | Expansion | Recomputed from sheets |
| --- | --- | --- | --- | --- | --- |
| 2015 | 28,560 | 28,560 | 0 | 1.0 | 23,920 + 24 + 4,616 = 28,560 |
| 2016 | 28,692 | 28,692 | 0 | 1.0 | 23,988 + 24 + 4,680 = 28,692 |
| 2017 | 14,396 | 14,396 | 0 | 1.0 | 12,012 + 12 + 2,372 = 14,396 |
| 2018 | 14,526 | 14,526 | 0 | 1.0 | 12,072 + 12 + 2,442 = 14,526 |
| 2019 | 14,594 | 14,594 | 0 | 1.0 | 12,134 + 12 + 2,448 = 14,594 |
| 2023 | 10,910 | 10,910 | 0 | 1.0 | 8,770 + 10 + 2,130 = 10,910 |

18/18 files reconcile exactly (e.g. `GSGM_EOG_2015_School.xls`: AllGrades 1,762 x 4 + G4
1,248 x 4 + G5 1,246 x 4 + G6 590 x 4 + G7 568 x 4 + G8 566 x 4 = 23,920). The manifest
`bronze_rows` are post-unpivot (one row per sheet row x subject block), so expansion 1.0 is
the expected value; no rows were filtered or lost. Actual parquet rows: 111,678 =
`total_gold`. No `read_loss` section (zero events, whole-sheet Excel reads).

## Column Coverage

| Bronze column(s) | Gold column | Status |
| --- | --- | --- |
| `State` (2015 state file, literal `Georgia`) | — | CORRECTLY EXCLUDED (`_state_or_district` dropped when detail = state) |
| `State` (2015 system file) / `System ID` (2016-17) / `System Code` (2018+) | `district_code` | MAPPED (traced: 2015 `State='601'` -> `601`) |
| `KEY` / `Key` (2015-2017 school, 7-digit) | `district_code` + `school_code` | MAPPED (split 3+4; 782/783/799 prefixes promoted to the 7-digit campus code) |
| `System Code` + `School Code` (2018-2019, 2023) | `district_code` + `school_code` | MAPPED (2018 `School Code='195'` -> `0195`) |
| `System Name`, `School Name` | — | CORRECTLY EXCLUDED (dimension attributes) |
| `Grade` / `GRADE` + sheet-name token | `grade_level` | MAPPED |
| `ELA: N Tested` … / `Number Tested` | `num_tested` | MAPPED |
| `N Received SGP` / `Number Received SGP` | `num_sgp_received` | MAPPED (doc name `number_received_sgp` superseded by the §16 registry) |
| `% Received SGP` | `sgp_received_rate` | MAPPED (/100) |
| `Median SGP` | `sgp_median` | MAPPED (verbatim 1-99; sentinel 0 masked) |
| `% Proficient Learner and above/Above` | `pct_proficient_learner_or_above` | MAPPED (/100) |
| `% Developing Learner and above/Above` | `pct_developing_learner_or_above` | MAPPED (/100) |
| `% Typical or High Growth` | `pct_sgp_typical_or_high_growth` | MAPPED (/100) |
| `% Low Growth` / `% Typical Growth` / `% High Growth` (2023) | `pct_sgp_low_growth` / `pct_sgp_typical_growth` / `pct_sgp_high_growth` | MAPPED (/100) |
| Subject prefix / super-header | `subject` | MAPPED |
| `RESAName_RPT` (2023 system/school) | — | CORRECTLY EXCLUDED as a dimension attribute (note: the districts dimension has no `resa_name` column today, so the value currently has no destination — a dimension-build item, not a fact-table defect) |
| File-name year / detail level | `year` / parquet split (`schools`/`districts`/`states`) | MAPPED |
| Title banner row, sheet tab string | — | CORRECTLY EXCLUDED |

No gold column lacks a bronze source. Rename maps: `_BRONZE_HEADER_MAP` raises on any
unknown canonical header, and all 18 files parsed without hitting it.

**Contract prose fidelity (served text vs bronze).** Checked `purpose`, `limitations`,
`null_semantics`, and every column `description`: year range and the 2020-2022 gap, subject
eras, the 2023 metric break, the 0-1 scaling, "suppressed cells are NULL (not zero)", the
geography-nulling statement, and the `sgp_median` "49 or 51 in 2015-2016" remark (verified:
bronze 2015 state grade 5 Social Studies `Median SGP='51'`; 2016 state grade 7 ELA `'49'`)
all agree with bronze. One contradiction found, against sibling gold rather than bronze
(Fix 1 below). Several claims in `bronze-data-structure.md` itself are refuted by bronze —
they are not served, so they are recorded in Notes rather than as fixes.

## Value-Level Spot Checks

Bronze read raw (`dtype=str`, no NA conversion) so markers are visible. All traces MATCH
unless stated.

**4a — extreme rows (global max / min of every metric):**

| Metric | Row | Bronze (file : sheet : cells) | Gold | Verdict |
| --- | --- | --- | --- | --- |
| `num_tested` max | 2019 state, all, ELA | `GSGM_EOG_2019_State_Level.xlsx : EOG_AllGrades_2019_State : Number Tested='664513'`, `Number Received SGP='624665'`, `% Received SGP='94.003428'`, `Median SGP='50'` | 664513 / 624665 / 0.94003428 / 50.0 | MATCH |
| `num_tested` min, `num_sgp_received` min, `sgp_received_rate` min, `pct_developing` min, `pct_typical_or_high` min | 2016 district 708, grade 8, Science | `GSGM_EOG_2016_System_Level.xls : EOG_Grade8_2016_System : Science: N Tested='0' … Median SGP='0' … all % = '0'` (Oconee County) | 0 / 0 / 0.0 / sgp_median NULL (masked) / 0.0 | MATCH (see Judgment Call 1) |
| `num_sgp_received` max | 2019 state, all, ELA | as above | 624665 | MATCH |
| `sgp_received_rate` max | 2015 district 601, grade 4, Science | `GSGM_EOG_2015_System.xls : EOG_Grade4_2015_System : State='601' … Science: N Tested='265', N Received SGP='264', % Received SGP='100', Median SGP='46'` | 265 / 264 / 1.0 / 46.0 | MATCH |
| `sgp_median` max | 2016 school 674/2050, grade 4, ELA | `GSGM_EOG_2016_School_Level.xls : EOG_Grade4_2016_School : KEY='6742050' (Ephesus Elementary) ELA: Median SGP='97', N Tested='15', % Typical or High='93'` | 97.0 / 15 / 0.93 | MATCH |
| `sgp_median` min | 2016 district 658, grade 8, Science | `EOG_Grade8_2016_System : System ID='658' Science: Median SGP='1', N Tested='21', N Received SGP='10', % Received SGP='48'` | 1.0 / 21 / 10 / 0.48 | MATCH |
| `pct_proficient` max, `pct_developing` (=1.0) | 2016 school 658/0219, grade 8, ELA | `KEY='6580219' (i-Achieve Academy) ELA: % Proficient='100', % Developing='100', Median SGP='46'` | 1.0 / 1.0 / 46.0 | MATCH |
| `pct_proficient` min | 2015 school 644/0291, grade 6, Social Studies | `GSGM_EOG_2015_School.xls : EOG_Grade6_2015_School : KEY='6440291' (Salem Middle) Social Studies: % Proficient='0', % Developing='37', Median SGP='33.5', N Tested='344'` | 0.0 / 0.37 / 33.5 / 344 | MATCH |
| `pct_developing` max | 2015 district 630, grade 5, Math | `EOG_Grade5_2015_System : State='630' Math: % Developing='100', % Proficient='17', Median SGP='56'` | 1.0 / 0.17 / 56.0 | MATCH |
| `pct_typical_or_high` max | 2015 district 604, grade 7, Math | `EOG_Grade7_2015_System : State='604' Math: % Typical or High Growth='100', Median SGP='71', N Received SGP='17'` | 1.0 / 71.0 / 17 | MATCH |
| `pct_sgp_low_growth` max | 2023 district 752, grade 6, ELA | `SGP_EOG_Aggs_System_Level_2023.xlsx : Grade6_System_2023 : System Code='752' ELA: % Low Growth='89.47368421052632', Median SGP='11', Number Received SGP='19'` | 0.8947368421052632 / 11.0 / 19 | MATCH |
| `pct_sgp_low_growth` min | 2023 district 7830616, grade 5, Math | `Grade5_System_2023 : System Code='7830616' Math: % Low Growth='0', % Typical='44.44444444444444', % High='55.55555555555556', Median SGP='72'` | 0.0 / 0.4444 / 0.5556 / 72.0 | MATCH |
| `pct_sgp_typical_growth` max | 2023 school 601/5050, grade 5, ELA | `Grade5_School_2023 : ELA: % Typical Growth='56.25', % Low='6.25', % High='37.5', Median SGP='63.5'` | 0.5625 / 0.0625 / 0.375 / 63.5 | MATCH |
| `pct_sgp_typical_growth` min | 2023 school 644/4059, grade 4, Math | `Grade4_School_2023 : Math: % Typical Growth='3.7037037037037037', % High='88.88888888888889', Median SGP='90'` | 0.037037 / 0.888889 / 90.0 | MATCH |
| `pct_sgp_high_growth` max | 2023 school 647/0103, grade 6, Math | `Grade6_School_2023 : Math: % High Growth='90.7103825136612', Median SGP='94', Number Received SGP='183'` | 0.907103825136612 / 94.0 / 183 | MATCH |
| `pct_sgp_high_growth` min | 2023 school 611/1311, grade 5, ELA | `Grade5_School_2023 : ELA: % High Growth='0', % Low='86.66666666666667', Median SGP='18'` | 0.0 / 0.866667 / 18.0 | MATCH |

**4b — ordinary rows, every era, all columns:**

| Era / row | Bronze | Gold | Verdict |
| --- | --- | --- | --- |
| 2015 school 601/0177 all ELA | `EOG_AllGrades_2015_School : KEY='6010177' ELA: N Tested='356', N Received SGP='343', % Received SGP='96', Median SGP='43', % Proficient='22', % Developing='60', % Typical or High='59'` | 356 / 343 / 0.96 / 43.0 / 0.22 / 0.60 / 0.59 | MATCH |
| 2015 district 601 grade 4 Social Studies | `EOG_Grade4_2015_System : State='601' Grade='4' SS: 264 / 263 / 100 / 44 / 19 / 59 / 61` | 264 / 263 / 1.0 / 44.0 / 0.19 / 0.59 / 0.61 | MATCH |
| 2015 state grade 5 Social Studies | `EOG_Grade5_2015_State : State='Georgia' GRADE='5' SS: 127838 / 120176 / 94 / 51 / 30 / 75 / 65` | 127838 / 120176 / 0.94 / 51.0 / 0.30 / 0.75 / 0.65 | MATCH |
| 2016 district 601 grade 6 Science | `EOG_Grade6_2016_System : System ID='601' Grade='6' Science: 255 / 246 / 96 / 62 / 34 / 68 / 76` | 255 / 246 / 0.96 / 62.0 / 0.34 / 0.68 / 0.76 | MATCH |
| 2016 state grade 7 ELA (mis-labeled sheet tab) | `GSGM_EOG_2016_State_Level.xls : EOG_AllGrades_2015_State : GRADE='7' ELA: 127512 / 118956 / 93 / 49 / 39 / 74 / 64` | year=2016: 127512 / 118956 / 0.93 / 49.0 / 0.39 / 0.74 / 0.64 | MATCH |
| 2016 state all Math | same file, `GRADE='ALL' Math: 628687 / 588418 / 94 / 50 / 39 / 77 / 64` | 628687 / 588418 / 0.94 / 50.0 / 0.39 / 0.77 / 0.64 | MATCH |
| 2017 school 601/1050 grade 5 Math | `GSGM_EOG_2017_School_Level.xlsx : EOG_Grade5_2017_School : KEY='6011050' Math: 45 / 45 / 100 / 38 / 33 / 80 / 58` | 45 / 45 / 1.0 / 38.0 / 0.33 / 0.80 / 0.58 | MATCH |
| 2017 state all ELA | `EOG_AllGrades_2017_State : GRADE='ALL' ELA: 654335 / 615930 / 94 / 50 / 40 / 74 / 66` | 654335 / 615930 / 0.94 / 50.0 / 0.40 / 0.74 / 0.66 | MATCH |
| 2018 school 601/0195 grade 7 ELA | `GSGM_EOG_2018_School_Level.xlsx : EOG_Grade7_2018_School : System Code='601' School Code='195' ELA: 255 / 246 / 96 / 51.5 / 31 / 67 / 63` | school_code `0195`: 255 / 246 / 0.96 / 51.5 / 0.31 / 0.67 / 0.63 | MATCH |
| 2018 district 644 all Math | `EOG_AllGrades_2018_System : System Code='644' Math: 35984 / 33397 / 93 / 47 / 28 / 65 / 62` | 35984 / 33397 / 0.93 / 47.0 / 0.28 / 0.65 / 0.62 | MATCH |
| 2019 district 601 grade 8 Math (decimal era) | `EOG_Grade8_2019_System : System Code='601' Math: 262 / 252 / 96.183206 / 44.5 / 46.428571 / 88.492063 / 61.507937` | 262 / 252 / 0.96183206 / 44.5 / 0.46428571 / 0.88492063 / 0.61507937 | MATCH |
| 2019 school 601/0177 all ELA | `EOG_AllGrades_2019_School : School Code='0177' ELA: 374 / 366 / 97.860963 / 44 / 30.327869 / 69.398907 / 60.928962` | 374 / 366 / 0.97860963 / 44.0 / 0.30327869 / 0.69398907 / 0.60928962 | MATCH |
| 2019 state grade 4 ELA | `EOG_AllGrades_2019_State : GRADE='4' ELA: 133538 / 125474 / 93.961269 / 50 / 42.945949 / 75.439533 / 65.34023` | 133538 / 125474 / 0.93961269 / 50.0 / 0.42945949 / 0.75439533 / 0.6534023 | MATCH |
| 2023 district 601 grade 6 ELA | `Grade6_System_2023 : System Code='601' ELA: Number Received SGP='197', Median SGP='47', % Low='39.59390862944162', % Typical='29.441624365482234', % High='30.96446700507614'` | 197 / 47.0 / 0.39593909 / 0.29441624 / 0.30964467; `num_tested` etc. NULL | MATCH |
| 2023 state grade 8 Math | `EOG_AllGrades_2023_State : GRADE='8' Math: 123463 / 50 / 34.57716076881333 / 30.818139847565668 / 34.604699383621` | 123463 / 50.0 / 0.34577161 / 0.30818140 / 0.34604699 | MATCH |

**State-school (799) promotion traces:**

| Row | Bronze | Gold | Verdict |
| --- | --- | --- | --- |
| 2015 school, promoted | `EOG_AllGrades_2015_School : KEY='7991893' System Name='State Schools- Atlanta Area School for the Deaf' ELA: N Tested='41', N Received SGP='8', rest '----'` | district_code `7991893`, school_code `1893`: 41 / 8 / NULLs | MATCH (promoted from `799`+`1893`) |
| 2016 school, promoted | `EOG_Grade6_2016_School : KEY='7991895' (Georgia School for the Deaf) Math: N Tested='4', N Received SGP='4', rest '----'` | `7991895`/`1895` grade 06: 4 / 4 / NULLs | MATCH |
| 2017 school, promoted | `EOG_AllGrades_2017_School : Key='7991894' (Georgia Academy for the Blind) Math: 14 / 14 / TFS…` | `7991894`/`1894` all: 14 / 14 / NULLs | MATCH |
| 2018 school, published as campus code | `EOG_AllGrades_2018_School : System Code='7991893' School Code='1893' ELA: 45 / 37 / 82 / 14 / 0 / 3 / 22` | `7991893`/`1893`: 45 / 37 / 0.82 / 14.0 / 0.0 / 0.03 / 0.22 | MATCH (no promotion needed) |
| 2019 district, per-campus | `EOG_AllGrades_2019_System : System Code='7991893' System Name='Atlanta Area School for the Deaf' ELA: 49 / 44 / 89.795918 / 30 / 0 / 2.272727 / 25` | `7991893` district row: 49 / 44 / 0.89795918 / 30.0 / 0.0 / 0.02272727 / 0.25 | MATCH |
| 2023 school, bare umbrella kept | `Grade5_School_2023 : System Code='799' School Code='1893' System Name='STATE SCHOOLS' ELA: Number Received SGP='2', rest '--'` | `799`/`1893` grade 05: 2 / NULLs | MATCH (2020+ convention) |
| 2023 district | `Grade5_System_2023 : System Code='799' ELA: Number Received SGP='9', rest '--'` | `799` district grade 05: 9 / NULLs | MATCH |
| 2015 district umbrella retained | `EOG_AllGrades_2015_System : State='799' System Name='State Schools' ELA: 82 / 28 / 34 / 31.5 / '----' / 29 / 46` | `799` district all: 82 / 28 / 0.34 / 31.5 / NULL / 0.29 / 0.46 | MATCH |
| Charter promotion (control) | `EOG_Grade4_2016_School : KEY='7820110' (Odyssey School) ELA: 47 / 44 / 94 / 55.5 / 34 / 70 / 70` | `7820110`/`0110`: 47 / 44 / 0.94 / 55.5 / 0.34 / 0.70 / 0.70 | MATCH |

Promotion bookkeeping: gold 2015-2017 school rows on `7991893`/`7991894`/`7991895` number
24+24+24 = 72, 24+20+24 = 68, 12+10+12 = 34 — equal to the manifest `reclassified` ledger
and to the bronze KEY counts (2015: 3 state-school rows on every sheet x 4 subjects = 72;
2016: grade-7 sheet has only 2 -> 68; 2017: grade-8 sheet has only 2 -> 34). No gold row
in 2015-2019 carries `district_code='799'` with a state-school `school_code`; 2023 keeps
bare `799` at both levels; both key forms resolve in the districts and schools dimensions
(validator FK check: all 225 district keys, 1,945 school keys resolve).

**4c — sentinel year attribution (Risk 3):** `year` comes only from the filename
(`_parse_filename`, regex `20\d{2}`); no year-bearing values exist inside the data. The one
sentinel is the 2016 state workbook whose sheet tab reads `EOG_AllGrades_2015_State`: gold
year 2016 state rows carry that file's values (grade 7 ELA `N Tested='127512'`, `Median
SGP='49'`), which differ from the 2015 state file (all-grades Math `N Tested='643261'` vs
2016's `'628687'`). Attribution correct. PASS.

**4d — aggregate feasibility (aggregates come from bronze):** district `num_tested` /
`num_sgp_received` < max school row: 0 cases in any year. School-sum / district ratio:
p01 = p50 = p99 = 1.000 in every year for both counts (the handful below 0.9 are districts
with suppressed school cells); no district where the school sum exceeds the district by
more than 2%. District `sgp_median` outside [min, max] of its school medians (fully-covered
districts with >= 2 schools): 0 of 7,555. State vs sum-of-districts: ratio 1.000 for both
counts in every year (2019 `num_sgp_received` min 0.9996 = suppressed district cells). The
retained 2015-2017 `799` umbrella district row equals the sum of the three promoted campus
rows on every (grade, subject) where no campus cell is suppressed (e.g. 2015 all ELA: 82 =
82 tested, 28 = 28 SGP; 2016 all ELA 81 = 81 / 72 = 72; 2017 all Math 80 = 80 / 76 = 76),
and the 2018-2019 per-campus district rows are identical to their single school row (0 of
36 mismatches each year). PASS.

**4e — dedup tie-break (Risk 5):** N/A — 18 files, exactly one per (year, detail level);
no overlap years. `assert_no_natural_key_collisions` ran before the (defensive) dedup.

**4f — suppression semantics, one cell per marker type:**

| Era / marker | Bronze cell | Gold | Verdict |
| --- | --- | --- | --- |
| 2015 `----` (271 cells in school AllGrades) | `KEY='6110407' (LakeBridge Behavioral Health) ELA: N Tested='7', N Received SGP='4', % Received SGP='----', Median SGP='----', …` | 7 / 4 / NULL / NULL / NULL / NULL / NULL | MATCH |
| 2016 `----` (330 cells) | `Key='6110407' ELA: 10 / 6 / '----' …` | 10 / 6 / NULLs | MATCH |
| 2017 `TFS` (240 cells) | `Key='6220112' (KidsPeace) ELA: 18 / 12 / 'TFS' x5` | 18 / 12 / NULLs | MATCH |
| 2017 `----` (16 cells, mixed) | `Key='6120115' Math: 19 / 16 / 84 / 35.5 / % Proficient='----' / 38 / 50` | 19 / 16 / 0.84 / 35.5 / NULL / 0.38 / 0.50 | MATCH |
| 2018 `TFS` (235 cells) | `System Code='614' School Code='394' ELA: 8 / 8 / 'TFS' x5` | 8 / 8 / NULLs | MATCH |
| 2019 `TFS` (294 cells; 0 blank cells) | `System Code='622' School Code='0112' ELA: Number Tested='25', Number Received SGP='TFS', … 'TFS'` | 25 / NULL x6 | MATCH |
| 2023 `--` (112 cells in Grade 4 school sheet) | `System Code='611' School Code='0307' (Price Academy) ELA: Number Received SGP='2', Median SGP='--', % Low/Typical/High='--'` | 2 / NULL x4 | MATCH |
| Count suppression 2015 (13 rows) | e.g. `EOG_Grade8_2015_School : KEY='6440707' (UHS of Laurel Heights) Math: N Tested='----', N Received SGP='----'`; `KEY='6270111' ELA: N Tested=''` (blank) | `num_tested` NULL, `num_sgp_received` NULL | MATCH — bronze suppresses the counts themselves on these alternative/treatment-facility rows |
| Count suppression 2017 (4 rows) / 2023 (2 rows) | `EOG_Grade8_2017_School : KEY='6310114' Math: N Tested='----'`; `Grade8_School_2023 : System Code='734' School Code='0202' Math: Number Received SGP='--'` | NULL | MATCH |

No residual marker strings, `sgp_received_rate > 1`, or `num_sgp_received > num_tested`
rows exist in gold.

## Validation Cross-Read

`_validation.json` (2026-09-05T21:09:57Z): **passed = true**, 20 pass / 0 fail / 1 warning.
`contract_parquet_schema` (18 files), `contract_quality_sql` (17 checks), `grain_uniqueness`
(`year, district_code, school_code, grade_level, subject`), `foreign_keys`
(225 district keys, 1,945 school keys), `geography_nulling` (x3), `percentage_scale`,
`id_formatting`, `canonical_vocabulary` all pass. The single warning is `null_rate_spikes`
on five columns at year=2023 (100% NULL) — the documented Era 6 metric break, not a defect.
Contract `schema_hash`: `b96869f8e00ff393b0217be9b9e2b932b47f4c1b9d4ac90c24617d90fe5a912f`.

**§4b masking audit.** One `_null_*` helper: `_null_empty_cohort_sgp_median`. Manifest
`masked_values`: `sgp_median`, count 34, years [2016, 2018], reason "bronze sentinel 0 on
empty-cohort rows (num_sgp_received == 0)". Verified in gold: rows with `num_tested == 0`
number 42 (2016 district 2, 2016 school 29, 2018 school 3, 2019 school 8); the 34 from
2016/2018 are bronze all-`'0'` blocks (traced above: Oconee County grade 8 Science, Elite
Scholars Academy grade 8 Math) with `sgp_median` NULL in gold, and the 8 from 2019 arrive as
`Number Tested='0'` + `TFS` and are NULL on read. Zero rows have `num_sgp_received == 0`
with a non-NULL `sgp_median`. The mask is documented in the `sgp_median` contract
description and the `[1, 99]` `value_min`/`value_max` guard is present, so it stays
enforceable. PASS.

**§15b coverage judgment.** Four authored checks cover the topic's real cross-column
invariants: `num_sgp_received <= num_tested`, `sgp_received_rate` = the count ratio
(+/-0.02), `proficient <= developing`, and the 2023 three-band partition summing to 1. I
tested one further candidate — the median must agree with the band share (`sgp_median >= 35`
implies `pct_sgp_typical_or_high_growth >= 0.5`; in 2023 `sgp_median > 65` implies
`pct_sgp_high_growth >= 0.5`, etc.). It holds exactly in 2015-2018 and 2023 (0 violations of
84,450 and 10,516 rows) but bronze itself breaks it in 2019 (147 rows — Judgment Call 2), so
it cannot be authored as a hard check without a year exclusion. Coverage is adequate; no
missing obvious invariant.

**v1 parity (5d):**

```
DIFFERS from v1
  v1:  96276b0b1eb4b15ac7750963cff50337893afeaa29a7d6b1ed06231c887a3de6
  now: 2627fae6ace708bb6031aa06ddb01d55ef3b8eccf304484e05a0ef3a887906db
```

Explained: the rebuild commit 03c10a1f (2026-06-12) records "111,678 rows = bronze exactly,
parity MATCH on first run … 34 sgp_median sentinel-0 empty-cohort values §4b-masked
(v1-identical)". Since then the gold bytes changed twice, both intentionally: commit
38f21e24 (2026-06-24, naming standardization) renamed `num_received_sgp` ->
`num_sgp_received`, `pct_received_sgp` -> `sgp_received_rate`, and
`pct_typical_or_high_growth` -> `pct_sgp_typical_or_high_growth` (the v1 `METRIC_COLUMNS`
list carries the old names), and commit 9fbaeb00 (today) rewrote `district_code` on 174
2015-2017 school rows. Row count (111,678) and every traced value are unchanged from the
parity-MATCH state. The remaining commits (4372fb2d, 4690954d, aadf24f6, 14107a84) touched
contract prose only.

## Cross-Era Consistency

- **Overlap years:** none (each year x detail level is one file).
- **Era boundaries (state-level ELA, grades 4-8 summed / averaged):** `num_tested` 640,448
  -> 646,189 -> 654,335 -> 661,633 -> 664,513 (2015-2019; not reported 2023);
  `num_sgp_received` 586,234 -> 605,068 -> 615,930 -> 619,660 -> 624,665 -> 595,276 (2023);
  `sgp_received_rate` mean 0.916 -> 0.936 -> 0.940 -> 0.940 -> 0.940; `pct_proficient` 0.398
  -> 0.402 -> 0.404 -> 0.414 -> 0.445; `pct_sgp_typical_or_high_growth` 0.640 -> 0.640 ->
  0.660 -> 0.658 -> 0.654; 2023 bands 0.345 / 0.310 / 0.345. No >10x jump and no
  1.5-2x revert anywhere; the 2019 integer-to-decimal switch and the 2015/2016-2017/2018+
  header-shape switches leave no level discontinuity.
- **State medians:** 50.0 in every year x subject x grade except five published 49/51 cells
  in 2015-2016 (all traced to bronze, described in the contract).
- **Cross-year NULL sweep (Risk 2):** the only ~100%-NULL columns are the five 2015-2019
  metrics in 2023 and the three 2023 bands in 2015-2019 — the documented Era 6 break.
  No era-localized rename bug: every 2015-2019 column is populated in all five years, and
  half-integer medians (`.5`) appear in every year including 2023 (2,038 rows).
- **State-school time series:** continuous on `7991893`/`7991894`/`7991895` for 2015-2019
  (2015-2017 promoted, 2018-2019 native), bare `799` in 2023 — the same shape as Milestones
  EOG (7-digit 2015-2019, `799` 2021+), attendance and enrollment-by-grade (7-digit
  2011-2019, `799` 2020+). See Fix 1 for the two siblings that do not yet match.

## Transform Logic Risks

| Risk | Severity | Details |
| --- | --- | --- |
| Silent column drops | PASS | `_rename_and_drop` raises on any header missing from `_BRONZE_HEADER_MAP`; only `System Name`, `School Name`, `RESANAME_RPT`, and the 2015 state-file `State` literal are dropped, all dimension attributes. |
| Era routing | PASS | Structural probe of header rows (`_detect_file_shape`), never the filename year; manifest `files_processed` shows 2015 -> `flat_header_row1`, 2016-2017 -> `flat_header_row2`, 2018/2019/2023 -> `two_row_pivot`, and every traced value in each era is correct. |
| Filter logic logged + justified | PASS | Only filter is the defensive unparseable-grade drop (0 rows fired; `filtered = 0` every year). |
| Normalization map completeness | PASS | Both maps cover every value documented in the structure doc and every value encountered (`bronze_values_seen`). |
| `strict=False` casts | PASS | Land only the documented markers (`----`, `TFS`, `--`, blank) as NULL: every NULL count cell in 2015/2017/2023 (19 rows) traced to a marker or blank in bronze; no numeric strings were lost. |
| Dedup keys + tie-break | PASS | Defensive only (no overlap); collision guard runs first; `sort_col="num_tested"`. |
| Year extraction | PASS | Filename only; the mis-labeled 2016 sheet tab verified not to leak. |
| State-school promotion (`_promote_state_school_rows`) | PASS | Eligibility = `year <= 2019 AND district_code == '799' AND school_code in {1893,1894,1895}`; only school rows can match (district rows have NULL `school_code`); 174 rows ledgered; umbrella-vs-campus sums reconcile exactly. |
| §4b mask (`_null_empty_cohort_sgp_median`) | PASS | Recorded, documented, range-guarded (see Validation Cross-Read). |
| Empty-cohort rates preserved as 0.0 | FLAG (LOW) | See Judgment Call 1 — a deliberate, documented decision, but the 2019 bronze convention for the identical situation is NULL. |
| Contract prose "every sibling topic" | FLAG (LOW) | See Fix 1. |

## Required Fixes

### Fix 1: `district_code` description overstates cross-topic agreement on the state-school campus keys
- **Severity**: LOW
- **Issue**: The served contract text says the 2015-2017 promotion matches "2018-2019 and every sibling topic". Two sibling topics' gold still keys the three state schools on the bare umbrella `799` in 2015-2017 (the exact defect this promotion fixed here), so a Data Talk / MCP answer citing this description would assert an agreement that does not hold.
- **Evidence**: School-level `district_code` for `school_code in {1893, 1894, 1895}` in sibling gold: `georgia_student_growth_model_end_of_course` — 2015: `['799']`, 2016: `['799']`, 2017: `['799']`, 2018-2019: `['7991893','7991894','7991895']`, 2023: `['799']`; `georgia_milestones_end_of_course` — 2015-2016: `['799']`, 2017: `['799','7991893','7991894','7991895']` (mixed), 2018-2019: 7-digit, 2020: `['7991893','7991895']`, 2021+: `['799']`. Topics that do match: `georgia_milestones_end_of_grade` (7-digit 2015-2019, `799` 2021+), `attendance` (7-digit 2011-2019, `799` 2020+), `enrollment_by_grade` (7-digit 2012-2019, `799` 2020+). Contract text: `contracts/education/georgia_student_growth_model_end_of_grade.odcs.yaml`, `district_code` description: "(the 2015-2017 rows are promoted from the bare umbrella code 799, matching 2018-2019 and every sibling topic)".
- **Location**: `main()` -> `write_data_dictionary(columns=[... {"name": "district_code", "description": ...}])`, and the module docstring's "State-school campus promotion" paragraph.
- **Suggested fix**: Either (a) narrow the claim to the siblings that agree — e.g. "matching 2018-2019 and the Milestones EOG, attendance, and enrollment-by-grade topics" — or (b) apply the same `_promote_state_school_rows` rewrite to `georgia_student_growth_model_end_of_course` (2015-2017 school rows) and `georgia_milestones_end_of_course` (2015-2017, and the 2020 campus-coded rows) so the claim becomes true. (b) is the better outcome for cross-topic joins; (a) is the in-scope fix for this contract. Re-run the transform to re-emit the contract (prose-only change; `schema_hash` unaffected).

## NEEDS_JUDGMENT

### Judgment Call 1: 0.0 rates preserved on 34 empty-cohort rows where bronze's own later convention is NULL
- **Severity if confirmed**: MEDIUM
- **Suspicion**: On the 34 rows where bronze publishes an all-zero block for a subject cohort with no test takers (`N Tested = 0`, `N Received SGP = 0`), gold keeps `sgp_received_rate = 0.0`, `pct_proficient_learner_or_above = 0.0`, `pct_developing_learner_or_above = 0.0`, and `pct_sgp_typical_or_high_growth = 0.0` while (correctly) NULLing `sgp_median`. A rate over a zero denominator is 0/0 — undefined, not zero — and 0.0 reads as "0% of students proficient / received an SGP", which will be averaged into any consumer's aggregation. The transform docstring records this as a deliberate choice ("companion zero counts and zero percentages on those rows are *possible* values (0 of 0 students) and are preserved per the §4b extreme-but-conceivable default"), so this is not a mechanical bug.
- **Evidence available**: New evidence beyond the prior review: the publisher itself NULLs these cells when the same situation recurs in 2019. The identical school and cohort appears in both eras: `GSGM_EOG_2018_School_Level.xlsx : EOG_Grade8_2018_School : System Code='631' School Code='114' (Elite Scholars Academy) Mathematics: Number Tested='0', Number Received SGP='0', % Received SGP='0', Median SGP='0', % Proficient='0', % Developing='0', % Typical or High='0'` -> gold 2018: `num_tested=0, num_sgp_received=0, sgp_received_rate=0.0, pct_proficient=0.0, pct_developing=0.0, pct_typical_or_high=0.0`; versus `GSGM_EOG_2019_School_Level.xlsx : EOG_Grade8_2019_School : System Code='631' School Code='0114' Mathematics: Number Tested='0', Number Received SGP='TFS', % Received SGP='TFS', Median SGP='TFS', …` -> gold 2019: `num_tested=0`, everything else NULL. Gold therefore represents "no students tested" two different ways depending on year. Counts: 42 gold rows have `num_tested == 0` (2016 district 2, 2016 school 29, 2018 school 3, 2019 school 8); the 34 from 2016/2018 carry the 0.0 rates, the 8 from 2019 carry NULLs. The contract's `sgp_received_rate_matches_counts` check excludes `num_tested = 0`, so nothing enforces either convention.
- **Why uncertain**: §4b's test is "physically possible" — 0.0 is inside `[0, 1]` and the decision to preserve was made and documented during the fix loop. Whether 0/0 counts as "impossible" (NULL) or "conceivable" (preserve) is a standards interpretation call, and the affected population is small (34 rows, all tiny alternative-school cohorts).
- **Location**: `_null_empty_cohort_sgp_median` in transform.py (currently masks only `sgp_median`); module docstring "§4b mask — empty-cohort sentinel medians".
- **If confirmed, suggested fix**: Extend the mask to NULL `sgp_received_rate`, `pct_proficient_learner_or_above`, `pct_developing_learner_or_above`, and `pct_sgp_typical_or_high_growth` on rows where `num_tested == 0` (keep the zero counts — those are real), record each column in `manifest.record_masked`, and extend the four column descriptions. This makes gold's empty-cohort representation identical across 2016/2018/2019 and matches the 2019 publisher convention. Recommendation: apply it.

### Judgment Call 2: 2019 bronze publishes `Median SGP` and `% Typical or High Growth` that contradict each other on 147 near-boundary rows
- **Severity if confirmed**: LOW
- **Suspicion**: If both metrics are computed over the same SGP-scored students, a median >= 35 forces at least half of them to have SGP >= 35, i.e. `pct_sgp_typical_or_high_growth >= 0.5`, and a median < 35 forces it <= 0.5. This holds without exception in 2015-2018 (84,450 rows, 1-point tolerance for integer rounding) and the analogous three-band relation holds in every 2023 row (10,516). In 2019 alone, 147 of 14,198 rows (130 school, 17 district) violate it, always within a few points of the boundary (gap from 0.5: min 0.011, median 0.021, max 0.167; medians 30-41).
- **Evidence available**: `GSGM_EOG_2019_System_Level.xlsx : EOG_Grade5_2019_System : System Code='730' Mathematics: Number Received SGP='37', Median SGP='41', % Typical or High Growth='48.6486…'` — 0.486486 x 37 = 18 students at or above 35, yet a median of 41 among 37 students requires the 19th-highest SGP to be 41, i.e. at least 19 students >= 35. Similarly `System Code='612' Grade 5 ELA: Number Received SGP='190', Median SGP='34.5', % Typical or High='51.5789…'` (98 of 190 at or above 35 but a median below 35). Gold equals bronze on every such row (2019 traces above). The denominator is not the explanation: across all 14,198 2019 rows, `pct_sgp_typical_or_high_growth x num_sgp_received` is an integer in 14,197 (vs 542 for `x num_tested`), and in all 147 violators, so the share is over SGP-scored students exactly as documented; state-level 2019 values (median 50, shares 0.654-0.656) show no denominator shift either.
- **Why uncertain**: Neither value is provably the wrong one — GaDOE may have computed the 2019 median with a different tie/interpolation rule or on a slightly different student set (e.g. full-academic-year filtering) than the band share. It is a source-side inconsistency affecting ~1% of 2019 rows, invisible to row counts and range checks, and not maskable without choosing which metric to disbelieve.
- **Location**: n/a for code — this is bronze-faithful; the candidate destination is the contract `description` of `sgp_median` and/or `pct_sgp_typical_or_high_growth` in `write_data_dictionary` (transform.py `main()`).
- **If confirmed, suggested fix**: Add a one-sentence caveat to the two column descriptions ("In 2019 only, the published median and the published Typical-or-High share are mutually inconsistent on ~1% of rows near the 35 / 50% boundary; both are carried verbatim") so Data Talk does not present the two as exactly consistent for 2019. Optionally author the median-vs-band relation as a contract quality check scoped to `year <> 2019` (and to 2023 for the three bands), where it holds exactly and would catch a future column swap.

## Notes

- `schema_hash`: `b96869f8e00ff393b0217be9b9e2b932b47f4c1b9d4ac90c24617d90fe5a912f`; contract
  `version: 1.1.0`; validation 20 pass / 0 fail / 1 warning (2023 null-rate spikes, expected).
- Gold: 111,678 rows (28,560 / 28,692 / 14,396 / 14,526 / 14,594 / 10,910); no
  demographic column; grain `year, district_code, school_code, grade_level, subject`.
- v1 parity DIFFERS for the two intentional reasons stated above; the parity-MATCH baseline
  at 03c10a1f covers everything except the column renames and today's key promotion.
- **Bronze-doc inaccuracies (not served, no fix required, for the next doc refresh):**
  (1) "2019: true null (no string marker)" — the 2019 school AllGrades sheet has 294 `TFS`
  strings and 0 blank cells (Grade 4 sheet: 168 `TFS`, 0 blank); the transform's own comment
  ("2019 uses the `TFS` string marker … 0 true blanks") is the accurate one. (2) "N Tested,
  N Received SGP: No suppression in 2015 — clean integers even when the % metrics are ----" —
  13 per-grade school rows have `N Tested='----'` or blank (e.g. `KEY='6440707'` grade 8 Math,
  `KEY='6270111'` grade 6 ELA); 4 more in 2017 and 2 `--` in 2023 `Number Received SGP`
  (grades 7-8, so the doc's Grade-4-only "0 nulls" statement is technically true). (3) The
  2023 Grade 4 sample row `602 / 0176 PEARMAN ELEMENTARY` is not in that sheet; system 602's
  Grade 4 rows are `0187 WILLACOOCHEE ELEMENTARY` and `0190 PEARSON ELEMENTARY`, which gold
  carries. (4) Correction 5 and the `src/etl/education/CLAUDE.md` naming table cite
  `num_received_sgp` as canonical, but `src/utils/vocabulary.py` canonicalizes to
  `num_sgp_received` and all four SGP-bearing contracts (this topic, SGM EOC, Milestones EOG
  and EOC) use `num_sgp_received` — the doc rows are stale, gold is consistent.
- `RESAName_RPT` (2023) is dropped as a dimension attribute but the districts dimension has
  no RESA column, so the 16-value grouping currently has no home; a dimension-build
  follow-up if RESA filtering is wanted.
- Sibling follow-up outside this topic's scope (see Fix 1): `georgia_student_growth_model_end_of_course`
  2015-2017 and `georgia_milestones_end_of_course` 2015-2017 (+2020) school rows carry the
  same umbrella-vs-campus split that this topic just resolved; the shared
  `_promote_state_school_rows` logic is directly reusable there.
- Traces were run against bronze read with `dtype=str` and no NA conversion; the helper
  and scripts live in the session scratchpad only and nothing under `data/`, `contracts/`,
  or `src/` other than this report was written.

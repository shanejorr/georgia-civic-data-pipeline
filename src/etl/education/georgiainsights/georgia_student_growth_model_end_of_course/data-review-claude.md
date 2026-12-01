# Data Review: georgia_student_growth_model_end_of_course

**Date**: 2026-09-03
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Value-level accuracy is clean: all 18 workbooks (6 years x 3 detail levels, 52 sheets) were read completely (bronze 23,861 = gold 23,861, 0 filtered), every one of the 100 subject-label recodings is semantically correct, every metric's global max and min row traces byte-for-byte to bronze, and every suppression marker type (`----`, `TFS`, `--`, the 33 stray `NULL` literals, the 11-row `9999` sentinel) lands as NULL with its row preserved. The bronze-published aggregates pass the feasibility screen with zero violations (district count >= max school count everywhere; 4,537 fully-covered district medians all inside the school-median envelope; 2,940 single-school districts with identical medians). v1 parity DIFFERS, fully explained: commit 38f21e24 (2026-06-24) renamed three gold columns (`num_received_sgp` -> `num_sgp_received`, `pct_received_sgp` -> `sgp_received_rate`, `pct_typical_or_high_growth` -> `pct_sgp_typical_or_high_growth`); row counts (23,861) and logic are unchanged and commit 03c10a1f recorded parity MATCH pre-rename. One MEDIUM fix: the §4b `9999` mask is documented in only 2 of the 5 masked columns' served descriptions, and the transform's `notes=` block that documents it (plus the era suppression-marker catalog) is silently discarded by the emitter.

## Manifest Verification

### Categorical map table

| column | entries | bronze seen | unmapped | status |
|---|---|---|---|---|
| `subject` | 100 (83 stem-layout sheet names + 11 Subject/Content Area column values + 6 2023 sheet labels) | 100 | 0 | PASS — `gold_values_produced` (10) == contract `enum` (10), verified programmatically (`equal: True`); the shared `apply_subject_normalization` backstop leaves all 10 values unchanged |

**2a Completeness.** Every stem the structure doc lists (`9LIT`, `AMLIT`, `CAL`, `AGE`, `ALG`, `GEO`, `BIO`, `PHY`, `USH`, `ECO`) and every documented column value (`Ninth Grade Literature & Composition`, `American Literature & Composition`, `Coordinate Algebra`, `Analytic Geometry`, `Algebra I`, `Geometry`, `Biology`, `Physical Science`, `United States History`, `Economics` [2015], `Economics/Business/Free Enterprise` [2016+]) and all six 2023 `<Level> - <Subject>` labels appear in `bronze_values_seen`. Sheet inventory (pandas `ExcelFile.sheet_names` on all 18 files): 52 sheets, every one present in the ledger; no documented value was skipped. `BIO`/`PHY`/`USH`/`ECO` appear only for 2015–2016 and `ALG`/`GEO` only from 2016 — exactly as the structure doc's stem table says.

**2b Correctness — every entry (bronze → gold | correct?).**

| gold value | bronze keys (verbatim from `map_used`) | correct? |
|---|---|---|
| `9th_grade_literature_and_composition` | `EOC_9LIT_2015_School`, `EOC_9LIT_2015_State`, `EOC_9LIT_2015_System`, `EOC_9LIT_2016_School`, `EOC_9LIT_2016_System`, `EOC_9LIT_2017_School`, `EOC_9LIT_2017_System`, `EOC_9LIT_2018_School`, `EOC_9LIT_2018_System`, `EOC_9LIT_2019_School`, `EOC_9LIT_2019_System`, `Ninth Grade Literature & Composition` | YES — 9LIT stem = Ninth Grade Literature & Composition (structure doc stem table); canonical §16 spelling |
| `american_literature_and_composition` | `EOC_AMLIT_2015_School`, `EOC_AMLIT_2015_State`, `EOC_AMLIT_2015_System`, `EOC_AMLIT_2016_School`, `EOC_AMLIT_2016_System`, `EOC_AMLIT_2017_School`, `EOC_AMLIT_2017_System`, `EOC_AMLIT_2018_School`, `EOC_AMLIT_2018_System`, `EOC_AMLIT_2019_School`, `EOC_AMLIT_2019_System`, `American Literature & Composition` | YES |
| `coordinate_algebra` | `EOC_CAL_2015_School`, `EOC_CAL_2015_State`, `EOC_CAL_2015_System`, `EOC_CAL_2016_School`, `EOC_CAL_2016_System`, `EOC_CAL_2017_School`, `EOC_CAL_2017_System`, `EOC_CAL_2018_School`, `EOC_CAL_2018_System`, `EOC_CAL_2019_School`, `EOC_CAL_2019_System`, `Coordinate Algebra`, `School - Coordinate Algebra`, `State - Coordinate Algebra`, `System - Coordinate Algebra` | YES — kept distinct from `algebra_i` (curriculum-era distinction, education CLAUDE.md) |
| `analytic_geometry` | `EOC_AGE_2015_School`, `EOC_AGE_2015_State`, `EOC_AGE_2015_System`, `EOC_AGE_2016_School`, `EOC_AGE_2016_System`, `EOC_AGE_2017_School`, `EOC_AGE_2017_System`, `EOC_AGE_2018_School`, `EOC_AGE_2018_System`, `EOC_AGE_2019_School`, `EOC_AGE_2019_System`, `Analytic Geometry` | YES — AGE = Analytic Geometry; distinct from `geometry` |
| `algebra_i` | `EOC_ALG_2016_School`, `EOC_ALG_2016_System`, `EOC_ALG_2017_School`, `EOC_ALG_2017_System`, `EOC_ALG_2018_School`, `EOC_ALG_2018_System`, `EOC_ALG_2019_School`, `EOC_ALG_2019_System`, `Algebra I`, `School - Algebra I`, `State - Algebra I`, `System - Algebra I` | YES |
| `geometry` | `EOC_GEO_2016_School`, `EOC_GEO_2016_System`, `EOC_GEO_2017_School`, `EOC_GEO_2017_System`, `EOC_GEO_2018_School`, `EOC_GEO_2018_System`, `EOC_GEO_2019_School`, `EOC_GEO_2019_System`, `Geometry` | YES |
| `biology` | `EOC_BIO_2015_School`, `EOC_BIO_2015_State`, `EOC_BIO_2015_System`, `EOC_BIO_2016_School`, `EOC_BIO_2016_System`, `Biology` | YES |
| `physical_science` | `EOC_PHY_2015_School`, `EOC_PHY_2015_State`, `EOC_PHY_2015_System`, `EOC_PHY_2016_School`, `EOC_PHY_2016_System`, `Physical Science` | YES |
| `us_history` | `EOC_USH_2015_School`, `EOC_USH_2015_State`, `EOC_USH_2015_System`, `EOC_USH_2016_School`, `EOC_USH_2016_System`, `United States History` | YES — `us_history` is the §16 canonical spelling of United States History |
| `economics_business_free_enterprise` | `EOC_ECO_2015_School`, `EOC_ECO_2015_State`, `EOC_ECO_2015_System`, `EOC_ECO_2016_School`, `EOC_ECO_2016_System`, `Economics`, `Economics/Business/Free Enterprise` | YES — structure doc ETL consideration 15: "`EOC_ECO_2015` was `Economics` (short) but `EOC_ECO_2016` was `Economics/Business/Free Enterprise` (long) — map both stems to the 2016 long form" |

No entry maps a label to a different subject; the stem-layout keys also embed the year and level, which the reader asserts against the filename (belt-and-suspenders), and the redundant 2015-State `Subject` / 2023-State `Content Area` columns were cross-checked against the sheet stem/label (a mismatch raises). **2c** contract enum equals `gold_values_produced`. **2d** `unmapped_count` = 0.

**2e Asian / Pacific Islander (Risk 1): N/A.** `grep -iE 'pacific[ _-]?islander|native[ _-]?hawaiian|nhpi' bronze-data-structure.md` → `NO_NHPI_LABEL_IN_BRONZE`. Snippet output verbatim:

```
gold columns: ['year', 'district_code', 'school_code', 'subject', 'num_tested', 'num_sgp_received', 'sgp_received_rate', 'sgp_median', 'pct_proficient_learner_or_above', 'pct_developing_learner_or_above', 'pct_sgp_typical_or_high_growth', 'pct_sgp_low_growth', 'pct_sgp_typical_growth', 'pct_sgp_high_growth']
SKIP: no demographic column
pct_asian in gold: False | any column containing asian: []
```

The topic has no demographic breakdowns at all (every bronze row is "All Students"; structure doc ETL consideration 10/14), so `demographic` is correctly omitted.

**2f Demographic mutual exclusivity (Risk 6): N/A** — no demographic column.

### Row-count reconciliation

| year | files (bronze rows: school / district / state) | bronze | filtered | gold | expansion |
|---|---|---|---|---|---|
| 2015 | `GSGM_EOC_2015_School.xls` 4,283 / `_System.xls` 1,506 / `_State.xls` 8 | 5,797 | 0 | 5,797 | 1.0 |
| 2016 | `GSGM_EOC_2016_School_Level.xls` 4,805 / `_System_Level.xls` 1,692 / `_State_Level.xls` 10 | 6,507 | 0 | 6,507 | 1.0 |
| 2017 | `GSGM_EOC_2017_School_Level.xlsx` 2,685 / `_System_Level.xlsx` 895 / `_State_Level.xlsx` 6 | 3,586 | 0 | 3,586 | 1.0 |
| 2018 | `GSGM_EOC_2018_School_Level.xlsx` 2,512 / `_System_Level.xlsx` 819 / `_State_Level.xlsx` 6 | 3,337 | 0 | 3,337 | 1.0 |
| 2019 | `GSGM_EOC_2019_School_Level.xlsx` 2,671 / `_System_Level.xlsx` 863 / `_State_Level.xlsx` 6 | 3,540 | 0 | 3,540 | 1.0 |
| 2023 | `SGP_EOC_Aggs_School_Level_2023.xlsx` 881 / `_System_Level_2023.xlsx` 211 / `_State_Level_2023.xlsx` 2 | 1,094 | 0 | 1,094 | 1.0 |
| **total** | 18 files | **23,861** | 0 | **23,861** | 1.0 |

Assessment: expansion factor is exactly 1.0 in every year (one bronze row → one gold row; no unpivots, no derived rows, no filtering). Independent recount with pandas (`header=1, dtype=str`, drop all-blank rows) reproduces every file's manifest `bronze_rows` exactly, with one expected exception: `GSGM_EOC_2019_System_Level.xlsx` recounts to 864 vs manifest 863 because my recount did not null `TFS` — the extra row is the documented orphan whose only content is a lone `TFS` in `% Received SGP` (structure doc Corrections); re-reading `EOC_AGE_2019_System` with the markers as NA gives 63 non-blank rows (= gold's 63 analytic_geometry district rows for 2019). The 2023 spacer rows (one per sheet) are likewise structural and dropped. **3b** actual parquet rows = 23,861 = manifest `total_gold` (per-partition: 2015 4283/1506/8, 2016 4805/1692/10, 2017 2685/895/6, 2018 2512/819/6, 2019 2671/863/6, 2023 881/211/2 for schools/districts/states). All years the structure doc lists (2015–2019, 2023) are present; 2020–2022 are absent in bronze (COVID gap), so no partitions are expected.

The per-file title row (row 0) carries the same year as the filename for all 18 files (2023 files read "Full Year 2022-2023", i.e. school-year-end 2023) — the filename-driven `year` is confirmed.

## Column Coverage

| bronze column | gold column | status |
|---|---|---|
| (filename year) | `year` | MAPPED — `_parse_filename` regex `20\d{2}`; sheet-name year asserted equal for stem layouts |
| `Key` (2015–2017 School) | `district_code` + `school_code` | MAPPED — `zfill(7)` → `slice(0,3)` + `slice(3,4)` (structure doc Corrections: no constant leading 6; `6010103` → `601`/`0103`, `7214562` → `721`/`4562`, verified in traces) |
| `System Code` (all non-state) | `district_code` | MAPPED — `cast Utf8`, strip `.0`, `zfill(3)`; 7-digit charter codes preserved (662 rows; lengths observed: 3 → 23,161 rows, 7 → 662 rows, nothing else) |
| `School Code` (2018–2019, 2023 School) | `school_code` | MAPPED — `zfill(4)` (2018 `103` → `0103` verified); all 17,837 school rows have 4-char codes |
| sheet stem / `Subject` / `Content Area` | `subject` | MAPPED (see 2b) |
| `State` (2015–2017 State) | — | CORRECTLY EXCLUDED — constant `Georgia`; state rows carry NULL geography |
| `System Name` | — | CORRECTLY EXCLUDED — `district_name` in districts dimension |
| `School Name` | — | CORRECTLY EXCLUDED — `school_name` in schools dimension |
| `N Tested` / `Number Tested` | `num_tested` | MAPPED (Int64; NULL in 2023 — not published) |
| `N Received SGP` / `Number Received SGP` (incl. `Number\nReceived SGP`) | `num_sgp_received` | MAPPED — canonical §16 name per `src/utils/vocabulary.py` (see Judgment Call 2 on the stale doc name `num_received_sgp`) |
| `% Received SGP` | `sgp_received_rate` | MAPPED, /100 |
| `Median SGP` / `Median \nSGP` / `SGP Median` | `sgp_median` | MAPPED, natural 1–99 scale (3,711 half-point values preserved, e.g. `63.5`) |
| `% Proficient Learner and above` / `and Above` | `pct_proficient_learner_or_above` | MAPPED, /100 (uppercase canonical header covers both spellings) |
| `% Developing Learner and above` / `and Above` | `pct_developing_learner_or_above` | MAPPED, /100 |
| `% Typical or High Growth` | `pct_sgp_typical_or_high_growth` | MAPPED, /100; NULL in 2023 by design |
| `% SGP Low Growth` / `% SGP Typical Growth` / `% SGP High Growth` | `pct_sgp_low_growth` / `pct_sgp_typical_growth` / `pct_sgp_high_growth` | MAPPED, /100; 2023 only |
| `RESA` / `RESA ` (2023) | — | CORRECTLY EXCLUDED — district attribute (structure doc consideration 8) |
| title row 0 | — | CORRECTLY EXCLUDED |

No gold column lacks a bronze source (no fabrication). `_rename_and_drop` raises on any header outside `_HEADER_MAP`, so a new/renamed bronze header cannot silently become NULL. Header canonicalization (`_canonical_header`: newline → space, whitespace collapse, uppercase) covers the documented `Median \nSGP`, `%\n Received SGP`, `Number\nReceived SGP`, `RESA ` variants — confirmed by the 2019/2023 traces below reading through those exact headers.

**Contract prose fidelity.** Audited `purpose`, `limitations`, `null_semantics`, and every column `description` against the structure doc for contradictions: year coverage (2015–2019 + 2023, no 2020–2022), subject coverage per era (8 / 10 / 6 / 2), percentage scale (bronze 0–100 → 0–1; `sgp_median` natural 1–99), `num_sgp_received` "suppressed in the 2019 files only" (structure doc: 2019 School `N Received SGP` and — per Corrections — 2019 System `Number Received SGP`, 112 `TFS` cells; 2018 count is never suppressed; gold null_count is 576 in 2019 and 0 in all other years), `num_tested` "never suppressed where published" (gold null_count 0 in 2015–2019), the 2023 band definitions (Low < 35, Typical 35–65, High > 65), and the `not_in_gold` claims. No contradictions found. The example query "District 601 in 2023" returns 2 rows (district + school 0103, algebra_i).

## Value-Level Spot Checks

All bronze values below were read directly from the named file/sheet with pandas (`header=1, dtype=str`); gold values were queried from the parquet partitions. Percent columns are expected as bronze/100; counts and `sgp_median` verbatim.

### 4a Extreme-row traces (global max / min of every metric)

| metric | extreme | bronze (file :: sheet :: row) | gold (year, district, school, subject) | verdict |
|---|---|---|---|---|
| `num_tested` | MAX 149,583 | `GSGM_EOC_2015_State.xls :: EOC_CAL_2015_State :: State=Georgia`: `N Tested=149583, N Received SGP=134577, % Received SGP=90, Median SGP=50, Prof=35, Dev=71, TOH=64` | (2015, NULL, NULL, coordinate_algebra): 149583, 134577, 0.9, 50.0, 0.35, 0.71, 0.64 | MATCH |
| `num_tested` | MIN 1 (539 rows) | `GSGM_EOC_2015_System.xls :: EOC_PHY_2015_System :: System Code=752`: `N Tested=1, N Received SGP=1, all five metrics ----` | (2015, 752, NULL, physical_science): 1, 1, NULL x5 | MATCH |
| `num_sgp_received` | MAX 134,577 | same 2015 state CAL row | same | MATCH |
| `num_sgp_received` | MIN 1 (648 rows) | `EOC_PHY_2015_System :: System Code=731`: `N Tested=2, N Received SGP=1, metrics ----` | (2015, 731, NULL, physical_science): 2, 1, NULL x5 | MATCH |
| `sgp_received_rate` | MAX 1.0 (1,441 rows) | `EOC_BIO_2015_System :: System Code=604`: `19, 19, 100, 60, 5, 21, 74` | (2015, 604, NULL, biology): 19, 19, 1.0, 60.0, 0.05, 0.21, 0.74 | MATCH |
| `sgp_received_rate` | MIN 0.03 | `EOC_BIO_2015_System :: System Code=664`: `459, 16, 3, 39.5, 38, 44, 56` | (2015, 664, NULL, biology): 459, 16, 0.03, 39.5, 0.38, 0.44, 0.56 | MATCH (a real 3% — 16 of 459 tested received an SGP; not a scale error) |
| `sgp_median` | MAX 97 | `GSGM_EOC_2015_School.xls :: EOC_PHY_2015_School :: Key=7214562`: `109, 106, 97, 97, 86, 100, 100` | (2015, 721, 4562, physical_science): 109, 106, 0.97, 97.0, 0.86, 1.0, 1.0 | MATCH — Key split 721/4562 correct |
| `sgp_median` | MIN 1 (2 rows) | `EOC_AGE_2015_School :: Key=6671010`: `17, 17, 100, 1, ----, 76, ----`; `EOC_CAL_2015_School :: Key=7070101`: `16, 16, 100, 1, ----, 25, ----` | (2015, 667, 1010, analytic_geometry): 17, 17, 1.0, 1.0, NULL, 0.76, NULL; (2015, 707, 0101, coordinate_algebra): 16, 16, 1.0, 1.0, NULL, 0.25, NULL | MATCH (bronze publishes median 1 with partial suppression) |
| `pct_proficient_learner_or_above` | MAX 1.0 (444 rows) | `EOC_9LIT_2015_System :: System Code=7820212`: `19, 18, 95, 55.5, 100, 100, 72` | (2015, 7820212, NULL, 9th_grade_lit): 19, 18, 0.95, 55.5, 1.0, 1.0, 0.72 | MATCH — 7-digit system-level charter code preserved |
| `pct_proficient_learner_or_above` | MIN 0.0 (281 rows) | `GSGM_EOC_2016_System_Level.xls :: EOC_CAL_2016_System :: System Code=608`: `17, 14, 82, 53.5, 0, 14, 79` | (2016, 608, NULL, coordinate_algebra): 17, 14, 0.82, 53.5, 0.0, 0.14, 0.79 | MATCH (real zero, kept per `zero_is_real`) |
| `pct_developing_learner_or_above` | MAX 1.0 (1,722 rows) | same 7820212 row | 1.0 | MATCH |
| `pct_developing_learner_or_above` | MIN 0.0 (22 rows) | `EOC_BIO_2016_System :: System Code=685`: `15, 13, 87, 34, 0, 0, 46` | (2016, 685, NULL, biology): 15, 13, 0.87, 34.0, 0.0, 0.0, 0.46 | MATCH |
| `pct_sgp_typical_or_high_growth` | MAX 1.0 (31 rows) | `EOC_9LIT_2015_System :: System Code=604`: `17, 15, 88, 74, 40, 87, 100` | (2015, 604, NULL, 9th_grade_lit): 17, 15, 0.88, 74.0, 0.4, 0.87, 1.0 | MATCH |
| `pct_sgp_typical_or_high_growth` | MIN 0.0 (3 rows) | `GSGM_EOC_2016_School_Level.xls :: EOC_AMLIT_2016_School :: Key=6270111`: `16, 14, 88, 6.5, 0, 14, 0`; `GSGM_EOC_2019_School_Level.xlsx :: EOC_ALG_2019_School :: 769/0111`: `40, 40, 100, 11, 60, 100, 0` | (2016, 627, 0111, am_lit): 16, 14, 0.88, 6.5, 0.0, 0.14, 0.0; (2019, 769, 0111, algebra_i): 40, 40, 1.0, 11.0, 0.6, 1.0, 0.0 | MATCH |
| `pct_sgp_low_growth` | MAX 0.95 | `SGP_EOC_Aggs_School_Level_2023.xlsx :: School - Algebra I :: 721/0394`: `Number Received SGP=20, SGP Median=10, Low=95, Typical=5, High=0` | (2023, 721, 0394, algebra_i): 20, 10.0, 0.95, 0.05, 0.0 | MATCH |
| `pct_sgp_low_growth` | MIN 0.0364 | `School - Algebra I :: 628/0297`: `55, 82, 3.6363636363636362, 25.454545454545453, 70.9090909090909` | (2023, 628, 0297): 55, 82.0, 0.03636…, 0.25454…, 0.70909… | MATCH |
| `pct_sgp_typical_growth` | MAX 0.6667 | `School - Algebra I :: 683/0201`: `18, 48.5, 16.666…, 66.666…, 16.666…` | (2023, 683, 0201): 18, 48.5, 0.1667, 0.6667, 0.1667 | MATCH |
| `pct_sgp_typical_growth` | MIN 0.0 | `School - Algebra I :: 706/2067`: `21, 13, 90.476…, 0, 9.523…` | (2023, 706, 2067): 21, 13.0, 0.9048, 0.0, 0.0952 | MATCH |
| `pct_sgp_high_growth` | MAX 0.7692 | `School - Algebra I :: 631/0215`: `39, 91, 7.692…, 15.384…, 76.923…` | (2023, 631, 0215): 39, 91.0, 0.0769, 0.1538, 0.7692 | MATCH |
| `pct_sgp_high_growth` | MIN 0.0 (18 rows) | `SGP_EOC_Aggs_System_Level_2023.xlsx :: System - Algebra I :: System Code=700`: `46, 12.5, 86.956…, 13.043…, 0` | (2023, 700, NULL, algebra_i): 46, 12.5, 0.8696, 0.1304, 0.0 | MATCH |

Manifest per-year max/min agree with these (e.g. `sgp_median` 2015 max 97 / min 1; 2018 min 7.5; `num_sgp_received` 2019 min 9 because 2019 suppresses the count itself). No unit, scale, or column-swap error at any extreme.

### 4b Ordinary traces — one entity per era and per sheet layout, all columns

| era / layout | bronze (file :: sheet :: row) | gold | verdict |
|---|---|---|---|
| Era 1, 2015 School (`per_subject_stem`, `.xls`, compound Key) | `GSGM_EOC_2015_School.xls :: EOC_9LIT_2015_School :: Key=6010103` (Appling County High School): `287, 259, 90, 40, 25, 72, 53` | (2015, 601, 0103, 9th_grade_lit): 287, 259, 0.9, 40.0, 0.25, 0.72, 0.53; bands NULL | MATCH |
| Era 1, 2015 State (`per_subject_stem`, redundant `Subject` column) | `GSGM_EOC_2015_State.xls :: EOC_BIO_2015_State :: State=Georgia, Subject=Biology`: `133743, 119501, 89, 49, 39, 64, 64` | (2015, NULL, NULL, biology): 133743, 119501, 0.89, 49.0, 0.39, 0.64, 0.64 | MATCH |
| Era 1, 2016 State (`state_combined`) | `GSGM_EOC_2016_State_Level.xls :: EOC_2016_State :: Subject=Algebra I`: `Number Tested=109378, N Received SGP=91244, 83, 50, 39, 74, 64` | (2016, NULL, NULL, algebra_i): 109378, 91244, 0.83, 50.0, 0.39, 0.74, 0.64 | MATCH |
| Era 1, 2016 System | `GSGM_EOC_2016_System_Level.xls :: EOC_ECO_2016_System :: System Code=601`: `239, 236, 99, 44, 48, 78, 61` | (2016, 601, NULL, economics_business_free_enterprise): 239, 236, 0.99, 44.0, 0.48, 0.78, 0.61 | MATCH |
| Era 1, 2017 School (`.xlsx`, Key) | `GSGM_EOC_2017_School_Level.xlsx :: EOC_9LIT_2017_School :: Key=6090291` (Fitzgerald High, structure-doc sample): `244, 232, 95, 36, 33, 69, 52` | (2017, 609, 0291, 9th_grade_lit): 244, 232, 0.95, 36.0, 0.33, 0.69, 0.52 | MATCH |
| Era 2, 2018 School (split int codes) | `GSGM_EOC_2018_School_Level.xlsx :: EOC_9LIT_2018_School :: System Code=601, School Code=103`: `279, 267, 96, 33, 31, 73, 49` | (2018, 601, **0103**, 9th_grade_lit): 279, 267, 0.96, 33.0, 0.31, 0.73, 0.49 | MATCH — `103` zero-padded to `0103` (same school as the 2015 Key `6010103`) |
| Era 2, 2019 System (string codes, float pcts, `Median  SGP` header) | `GSGM_EOC_2019_System_Level.xlsx :: EOC_ALG_2019_System :: System Code=601`: `338, 315, 93.195266, 61, 38.730159, 77.460317, 76.507937` | (2019, 601, NULL, algebra_i): 338, 315, 0.93195266, 61.0, 0.38730159, 0.77460317, 0.76507937 | MATCH |
| Era 2, 2019 State (`state_combined`, float) | `GSGM_EOC_2019_State_Level.xlsx :: EOC_2019_State :: Subject=Geometry`: `113342, 105029, 92.665561, 49, 45.016138, 73.513982, 64.323187` | (2019, NULL, NULL, geometry): 113342, 105029, 0.92665561, 49.0, 0.45016138, 0.73513982, 0.64323187 | MATCH |
| Era 3, 2023 School (`level_label`) | `SGP_EOC_Aggs_School_Level_2023.xlsx :: School - Algebra I :: 655/0193` (Fannin County MS, structure-doc sample): `Number Received SGP=27, SGP Median=28, 51.851…, 33.333…, 14.814…, RESA=PIONEER` | (2023, 655, 0193, algebra_i): num_tested NULL, 27, rate NULL, 28.0, prof/dev/toh NULL, 0.5185, 0.3333, 0.1481 | MATCH — RESA dropped; Era-1/2 metrics NULL by design |
| Era 3, 2023 School, half-point median | `School - Algebra I :: 636/0193` (Riverside MS): `80, 63.5, 21.25, 31.25, 47.5` | (2023, 636, 0193): 80, 63.5, 0.2125, 0.3125, 0.475 | MATCH |
| Era 3, 2023 System | `SGP_EOC_Aggs_System_Level_2023.xlsx :: System - Algebra I :: System Code=601`: `242, 61, 21.487…, 35.950…, 42.561…` | (2023, 601, NULL, algebra_i): 242, 61.0, 0.21488, 0.35950, 0.42562 | MATCH |
| Era 3, 2023 State (redundant `Content Area`) | `SGP_EOC_Aggs_State_Level_2023.xlsx :: State - Algebra I :: Content Area=Algebra I`: `112408, 49, 35.355…, 31.326…, 33.317…` | (2023, NULL, NULL, algebra_i): 112408, 49.0, 0.35355, 0.31327, 0.33318 | MATCH |

**Charter promotion trace (manifest `reclassified`, 191 rows).** `GSGM_EOC_2015_School.xls :: EOC_9LIT_2015_School :: Key=7820108` ("State Charter Schools- Mountain Education Charter High School"): `86, 28, 33, 59.5, 21, 82, 71` → gold (2015, **7820108**, 0108, 9th_grade_lit): 86, 28, 0.33, 59.5, 0.21, 0.82, 0.71 (bare `782` + `0108` promoted to the campus code). The same campus in `GSGM_EOC_2018_School_Level.xlsx :: EOC_9LIT_2018_School` is natively `System Code=7820108, School Code=108` → gold (2018, 7820108, 0108): 95, 64, 0.67, 64.0 — identical representation across eras, and `7820108` resolves in the districts dimension (`Mountain Education High School`, `state_charter`). Gold 7-digit school-row counts by year (2015: 69, 2016: 78, 2017: 44) equal the ledger exactly; zero bare `782`/`783` codes remain on school rows, and district-level 782/783 aggregate rows are untouched (0 exist in bronze at system level — the System files publish campus codes directly).

### 4c Sentinel year-attribution (Risk 3): N/A

`grep -nE '20[0-2][0-9]|FY[0-2][0-9]' transform.py` hits only docstrings/comments; the code's single year source is the filename regex `20\d{2}` (`_parse_filename`), asserted against the stem sheet-name year. No year-bearing value strings exist in the data; the row-0 title year matches the filename year in all 18 files (see row-count section).

### 4d Aggregate-row reconciliation (Risk 4) — feasibility screen (aggregates come from bronze)

The transform derives nothing; state and district rows are published. Screen results (gold, all years):

- 5,966 of 5,986 district rows join to at least one school row for the same (year, district, subject).
- District `num_tested` < max school `num_tested`: **0** rows. District `num_sgp_received` < max school `num_sgp_received`: **0** rows.
- School-sum / district `num_tested` ratio: median 1.0 in every year; q05 ≥ 0.998; max 1.0 (school sum never exceeds the district count; 0 rows over 1.02). Low tails (2016 min 0.33, 2018 min 0.18) are districts whose school rows do not cover all tested students — plausible (unlisted programs), not impossible.
- Median feasibility: for the 4,537 districts fully covered by school rows with no NULLs (e = 0), **0** district `sgp_median` values fall outside [min school median, max school median]; for the 2,940 single-school districts the district median equals the school median in every case (0 mismatches).
- State vs sum of districts: `num_tested` ratio 0.9872–1.0 (composition drift only); `num_sgp_received` sum equals the state count **exactly** in 2015–2018 and 2023 (ratio 1.0) and 0.9977–0.9998 in 2019, where 5–35 district cells per subject are suppressed. No swaps or garbling.

### 4e Dedup tie-break (Risk 5): N/A

`files_processed` shows exactly one file per (year, detail_level) — no year is covered by two eras. `assert_no_natural_key_collisions` runs before the defensive dedup and bronze = gold = 23,861, so dedup removed nothing.

### 4f Suppression semantics — one trace per marker type

| marker | bronze (file :: sheet :: row) | gold | verdict |
|---|---|---|---|
| `----` (2015–2016) | `GSGM_EOC_2015_School.xls :: EOC_9LIT_2015_School :: Key=6110407`: `N Tested=3, N Received SGP=1, % Received SGP=----, Median SGP=----, Prof=----, Dev=----, TOH=----` (51 `----` medians in that sheet) | (2015, 611, 0407): 3, 1, NULL x5 (row kept) | MATCH |
| `----` residue in 2017 `% Proficient…` (Corrections) | `GSGM_EOC_2017_School_Level.xlsx :: EOC_GEO_2017_School :: Key=7050108`: `106, 83, 78, 42, ----, 25, 52` (5 in School, 10 in System — counts reproduced) | prof NULL, dev 0.25 — see asymmetry reconciliation below | MATCH |
| `TFS` (2017–2019) | `EOC_9LIT_2017_School :: Key=6690105` (Lanier Career Academy, doc sample): `19, 9, TFS x5` | (2017, 669, 0105): 19, 9, NULL x5 | MATCH |
| `TFS` in the 2019 count column | `GSGM_EOC_2019_School_Level.xlsx :: EOC_9LIT_2019_School :: 712/0189` (Pickens County JH): `N Tested=1, N Received SGP=TFS, rest TFS`; `GSGM_EOC_2019_System_Level.xlsx :: EOC_9LIT_2019_System :: 731`: `14, TFS, …` (112 `TFS` in System `Number Received SGP`, = Corrections) | (2019, 712, 0189): 1, **NULL**, NULL x5 | MATCH — `num_sgp_received` correctly NULL, `num_tested` kept |
| `NULL` literal (2017 School) | counts by column reproduced: `% Proficient…` 31, `% Developing…` 1, `% Typical or High…` 1 (= 33). `EOC_AMLIT_2017_School :: Key=7991893`: `23, 19, 83, 27, NULL, NULL, 32`; `EOC_ALG_2017_School :: Key=7260107`: `21, 21, 100, 6, 10, 71, NULL`; `EOC_9LIT_2017_School :: Key=6340195`: `32, 24, 75, 41.5, NULL, 25, 54` | (2017, 726, 0107, algebra_i): sgp_median 6.0, dev 0.71, toh NULL (one of exactly 3 rows in 2015–2019 with median present and toh NULL — the other two are the `----` rows 667/1010 and 707/0101 above) | MATCH |
| `--` (2023) | `School - Algebra I :: 688/0193` (Lee County HS): `Number Received SGP=4, SGP Median=--, Low=--, Typical=--, High=--` | (2023, 688, 0193): 4, NULL x4 | MATCH — count kept |
| `9999` (2016 System PHY, §4b) | full scan of every column of every sheet in all 18 files: exactly **55** cells = 11 rows x 5 columns in `GSGM_EOC_2016_System_Level.xls :: EOC_PHY_2016_System` (System Codes 630, 664, 731, 747, 752, 764, 771, 779, 7830610, 786, 7991894; all with `N Tested` ≤ 10), none in any count column | all 11 district rows: `num_tested`/`num_sgp_received` preserved (9/8, 2/1, 8/8, 4/2, 1/1, 1/1, 2/2, 2/2, 10/9, 3/2, 8/5), the five metrics NULL; no `9999` or `99.99` survives in any gold metric (0 rows) | MATCH — manifest `masked_values` 5 x 11 (year 2016) exact |

Asymmetric suppression reconciliation (rows with `pct_proficient_learner_or_above` NULL but `pct_developing_learner_or_above` populated): gold 2015 = 137, 2016 = 3, 2017 = 45; bronze (Prof non-numeric & Dev numeric, per file) 2015 School 122 + System 15 = 137, 2016 System 3, 2017 School 35 + System 10 = 45 — every NULL is bronze-sourced (`----`, `NULL` literals), none transform-induced. Empirical suppression threshold: `num_sgp_received` ≤ 14 where `sgp_median` is NULL, ≥ 10 where present (2015–2019; 2023 is a clean 15 cut) — consistent with the structure doc's "< 15" note with publisher exceptions.

## Validation Cross-Read

- **5a** `_validation.json` (2026-07-17T01:12:52Z): `passed: true`, 20 pass / 0 fail / 1 warning. `contract_parquet_schema` (18 files) PASS, `contract_quality_sql` (17 checks) PASS, `grain_uniqueness` on (`year`, `district_code`, `school_code`, `subject`) PASS, `foreign_keys` PASS (`district_code` → districts: all 210 keys; `school_code` → schools: all 1,049 keys), geography nulling PASS for all three levels. The single warning (`null_rate_spikes`: `num_tested`, `sgp_received_rate`, `pct_proficient_learner_or_above`, `pct_developing_learner_or_above`, `pct_sgp_typical_or_high_growth` 100% NULL in 2023) is the documented 2023 metric redesign (structure doc Era 3: "`N Tested` and `% Received SGP` are not reported at all"; achievement percentages and typical-or-high "are gone") — legitimate, not a rename bug (2023 bronze has no such columns; the 2023 traces above confirm). Contract `schema_hash`: `b61cbc13276d29f15eb1165e51a0bae4fe514b4bb6dd4989f5be02a6433e4db1`.
- **5b §4b masking audit.** One `_null_*` helper: `_null_9999_sentinel` (sweeps the five percent/`sgp_median` columns for string `9999`, deliberately excluding count columns). Manifest `masked_values`: 5 events x count 11, year 2016, reason names the file — counts verified against bronze (55 cells) and gold (11 rows NULL). Range guards present (`sgp_median` `value_min`/`value_max` 1–99 → `sgp_median_within_range`; proportions → `[0,1]` checks), so a leaked 9999 (or 99.99 after /100) would fail validation. Contract description: documented on `sgp_median` and `pct_proficient_learner_or_above` only; **not** on `sgp_received_rate`, `pct_developing_learner_or_above`, `pct_sgp_typical_or_high_growth` → Fix 1. (`_null_residual_markers` is a defensive marker sweep for whitespace-wrapped suppression strings, not a §4b value mask; the nulling it can do is already covered by `na_values`.)
- **5c §15b coverage.** Authored checks: `num_sgp_received_le_num_tested` (subset), `sgp_received_rate_matches_counts` (rate = ratio ±0.02), `proficient_le_developing_or_above` (nesting), `sgp_growth_bands_sum_to_one` (partition), `era_growth_metrics_mutually_exclusive` (era design). These cover the topic's real cross-column invariants. Two further invariants hold in the data with 0 violations and are not authored (Judgment Call 1): "`sgp_median` present ⇒ `num_sgp_received` present" (the key metric's denominator) and 2023 "`sgp_median` NULL ⇔ all three bands NULL".
- **5d v1 parity** — output verbatim:

```
key present in baseline: True
DIFFERS from v1
  v1:  9deafb8c2a9753925c75c38adce94dc45b2f59ec958ecd8988de3cd15ef0a9de
  now: 8336c5bfc30f34d6d83c3b570ec3ddd06937671fd35d0426ce59503080b57d63
approved_gold_sha256 in topic-status: 8336c5bfc30f34d6d83c3b570ec3ddd06937671fd35d0426ce59503080b57d63 | equals current: True
```

  Explanation: `git log v1-pipeline..HEAD -- transform.py` lists six commits; 03c10a1f (2026-06-12, "Phase 4 batch 24 — SGM EOC + EOG (parity MATCH ×2)") records byte-identical parity with v1 at 23,861 rows; 38f21e24 (2026-06-24, "standardize dataset & column names") renamed `num_received_sgp` → `num_sgp_received`, `pct_received_sgp` → `sgp_received_rate`, `pct_typical_or_high_growth` → `pct_sgp_typical_or_high_growth` (diff is rename-only, plus adding `sgp_received_rate` to `_PCT_COLUMNS` so the /100 still applies) and replaced the topic-status baseline hash `9deafb8c…` in the same commit. The remaining commits (4372fb2d key metric, 4690954d docs tier, aadf24f6 value_coverage) touch contract prose only. The v1-era review reports the same 23,861 bronze = gold rows, and the v1 transform already contained the charter promotion and the 9999 sentinel handling (as an `na_values` entry rather than a ledgered mask). Parity-DIFFERS is therefore a schema rename with identical data.

## Cross-Era Consistency

- **Overlap years**: none (each year has exactly one State, one System, one School file). Dedup N/A.
- **Era boundaries**: 2015→2016 (State layout changes from 8 per-subject sheets to one combined sheet; `N Tested` → `Number Tested`; ALG/GEO added): state rows for both years trace to bronze. 2016→2017 (BIO/PHY/USH/ECO dropped; `TFS` replaces `----` except residual `----` in `% Proficient…`): gold has no biology/physical_science/us_history/economics rows after 2016 (contract `value_coverage` last_year 2016), and the 15 residual `----` cells are NULL. 2017→2018 (Key split into int `System Code`/`School Code`; `\n` headers): school 601/0103 identical entity across the boundary; 7-digit charter school rows 44 (2017, promoted) vs 56 (2018, native). 2018→2019 (string zero-padded codes, float percentages, `and Above`): 601 ALG 2019 trace reads `93.195266` → 0.93195266. 2019→2023 (redesign): the three band columns appear and the five Era-1/2 metrics vanish exactly at 2023, `era_growth_metrics_mutually_exclusive` enforced.
- **State-level continuity (3d)**: pooled state `sgp_median` mean 49.9 / 49.9 / 50.0 / 49.8 / 49.7 / 49.5 (2015–2019, 2023); `pct_sgp_typical_or_high_growth` 0.64–0.66 every year; `pct_proficient` 0.37 → 0.45 gradually. Per-subject `num_tested` shows no >10x jumps except the real curriculum shifts documented in bronze (coordinate_algebra 149,583 → 33,401 in 2016 when algebra_i (109,378) appears; analytic_geometry 102,605 → 28,912 in 2017 when geometry reaches 105,557) — the 2015 and 2016 state values were traced to bronze above. No cumulative-publication or scale signature.
- **Cross-year NULL sweep (3c)** — output verbatim:

```
FLAG num_tested: ~100% NULL only in [2023]
FLAG sgp_received_rate: ~100% NULL only in [2023]
FLAG pct_proficient_learner_or_above: ~100% NULL only in [2023]
FLAG pct_developing_learner_or_above: ~100% NULL only in [2023]
FLAG pct_sgp_typical_or_high_growth: ~100% NULL only in [2023]
FLAG pct_sgp_low_growth: ~100% NULL only in [2015, 2016, 2017, 2018, 2019]
FLAG pct_sgp_typical_growth: ~100% NULL only in [2015, 2016, 2017, 2018, 2019]
FLAG pct_sgp_high_growth: ~100% NULL only in [2015, 2016, 2017, 2018, 2019]
```

  All eight flags are the documented 2023 redesign (Era 3 publishes only `Number Received SGP`, `SGP Median`, and the three bands) — the 2023 bronze headers contain no `N Tested` / `% Received SGP` / achievement / typical-or-high columns, so nothing was lost to a rename miss (`_rename_and_drop` would have raised on an unknown header). No column is NULL in every year.

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| Silent column drops | PASS | `_rename_and_drop` raises on any header not in `_HEADER_MAP`; the only drops are the three documented `_drop_*` destinations (State, names, RESA) |
| Era / layout routing | PASS | Layout detected structurally from sheet-name shapes (`_detect_layout`), never from year ranges; stem sheets assert year + level against the filename; 52/52 sheets read (manifest rows = independent recount) |
| Filter logic logged + justified | PASS | Only fully-blank rows are dropped (2023 spacer rows; the 2019 AGE orphan `TFS` row) — logged, `filtered = 0` in the manifest is correct because they are not records |
| Normalization map completeness vs structure doc | PASS | All 10 stems and 11 column labels mapped; unmapped labels raise (`_canonical_subject_value`, `SHEET_STEM_TO_SUBJECT.get` guard) |
| `strict=False` casts | PASS | Applied only after `na_values` + `_null_residual_markers`; full scan shows no non-numeric residue other than the documented markers, so no value is silently lost (bronze `----`/`TFS`/`--`/`NULL`/`9999` counts reproduced) |
| Dedup keys + tie-break | PASS (N/A) | One file per (year, level); `assert_no_natural_key_collisions` guards divergent duplicates before dedup; 0 rows removed |
| Year extraction | PASS | Filename regex; title rows agree for all 18 files |
| Charter SYSTEM→CAMPUS promotion | PASS | 191 school rows (69/78/44) promoted, ledgered; traced 7820108; 0 bare 782/783 school rows remain; FK check passes |
| §4b mask (Step 5b) | FLAG — Fix 1 | Mask correctly ledgered and range-guarded; contract description missing on 3 of 5 masked columns; `notes=` content is discarded by the emitter |

## Required Fixes

### Fix 1: Document the 2016 PHY `9999` §4b mask on all five masked columns (and stop relying on the discarded `notes=` block)
- **Severity**: MEDIUM
- **Issue**: The manifest ledgers the `9999` sentinel mask on five columns (`sgp_received_rate`, `sgp_median`, `pct_proficient_learner_or_above`, `pct_developing_learner_or_above`, `pct_sgp_typical_or_high_growth`; 11 values each, year 2016), but the served contract documents it only in the `sgp_median` and `pct_proficient_learner_or_above` descriptions. The transform's `notes=[…]` list — which does describe the sentinel, the per-era suppression markers, and the charter promotion — never reaches the contract: `src/utils/metadata.py` line 299 says `notes: Accepted for backward compatibility; unused since the gold README was retired`. The contract's `limitations` is the generic auto-derived sentence, so a Data Talk / MCP consumer reading `pct_developing_learner_or_above` (or the other two) sees no explanation for 11 NULLed 2016 district values.
- **Evidence**: Contract `pct_developing_learner_or_above` description: "Share of tested students at the Developing Learner achievement level or higher on the EOC assessment (0-1 scale). Published 2015-2019 only; NULL in 2023." — no mention of the mask. Same for `sgp_received_rate` ("… NULL in 2023 (not reported).") and `pct_sgp_typical_or_high_growth`. Manifest `masked_values` lists all five columns with count 11. Bronze `GSGM_EOC_2016_System_Level.xls :: EOC_PHY_2016_System` rows 630, 664, 731, 747, 752, 764, 771, 779, 7830610, 786, 7991894 carry `9999` in all five columns; gold has NULL in all five for those rows.
- **Location**: `main()` → `write_data_dictionary(...)` column declarations for `sgp_received_rate`, `pct_developing_learner_or_above`, `pct_sgp_typical_or_high_growth`, and the `notes=[...]` kwarg.
- **Suggested fix**: Append to each of the three descriptions a sentence equivalent to the one on `pct_proficient_learner_or_above` ("The 9999 sentinel note on sgp_median also applies (11 NULLed values in 2016 Physical Science system rows)."). Move the durable content of `notes=` (era suppression markers `----`/`TFS`/`--`/`NULL`, the 9999 sentinel, the 2023 redesign, the charter promotion) into the `limitations=` override so it is actually served, then re-run the transform (contract-only change; gold bytes unchanged, so the approved hash should still match — verify with `scripts/check_approved_topics.py`).

## NEEDS_JUDGMENT

### Judgment Call 1: Two co-null invariants hold in the data but are not authored as quality checks
- **Severity if confirmed**: LOW
- **Suspicion**: The contract enforces subset/rate/nesting/partition/era invariants but not (a) "`sgp_median IS NOT NULL AND num_sgp_received IS NULL`" = 0 (a median implies a cohort count — the key metric's declared denominator) and (b) 2023 "`sgp_median IS NULL` ⇔ all three band shares NULL" (2023 suppression is row-uniform).
- **Evidence available**: Gold today: (a) 0 violations across 2015–2019 and 2023; (b) 0 rows where `sgp_median` NULL XOR `pct_sgp_low_growth` NULL, 0 partially-NULL band triples. The reverse of (a)-style row-uniformity does not hold in 2015–2019 (3 rows have a median but NULL `pct_sgp_typical_or_high_growth`, 185 have Dev but not Prof — all bronze-sourced), so only the two directions above are authorable.
- **Why uncertain**: §15b asks for "obvious" invariants; the five authored checks already cover the topic's core cross-column facts, and whether a future publication could legitimately break (b) is a publisher-policy question.
- **Location**: `quality_checks=[...]` in `main()`.
- **If confirmed, suggested fix**: Author `sgp_median_requires_num_sgp_received` (`… WHERE sgp_median IS NOT NULL AND num_sgp_received IS NULL`, mustBe 0) and `sgp_bands_conull_with_median` (`… WHERE (pct_sgp_low_growth IS NOT NULL OR pct_sgp_typical_growth IS NOT NULL OR pct_sgp_high_growth IS NOT NULL) AND sgp_median IS NULL`, mustBe 0).

### Judgment Call 2: Stale canonical name for the SGP count in two docs (`num_received_sgp` vs gold `num_sgp_received`)
- **Severity if confirmed**: LOW
- **Suspicion**: Gold/contract use `num_sgp_received`, which is what `src/utils/vocabulary.py` (lines 44–47 map `n_received_sgp`, `number_received_sgp`, `num_received_sgp` → `num_sgp_received`) and `data-cleaning-standards` §16 (line 1249: "use **`num_sgp_received`** … Do NOT use `num_received_sgp`") declare canonical, and the validator's `canonical_vocabulary` check passes. But `src/etl/education/CLAUDE.md` line 202 ("SGP count | `num_received_sgp`") and line 150 (`sgp_median` → `num_received_sgp`), and this topic's `bronze-data-structure.md` Corrections ("gold uses the canonical names `num_received_sgp`"), still name the pre-38f21e24 spelling.
- **Evidence available**: `grep -rn 'num_sgp_received\|num_received_sgp'` across `src/utils`, the standards skill, and the CLAUDE.md files (quoted above); all four SGP-bearing contracts use `num_sgp_received`, none use `num_received_sgp`.
- **Why uncertain**: Gold is correct per the code-level vocabulary; the inconsistency is documentation drift outside this transform, and a human should confirm which artifact is authoritative before a future transform author follows the CLAUDE.md table.
- **Location**: `src/etl/education/CLAUDE.md` lines 150 and 202; `data/bronze/education/georgiainsights/georgia_student_growth_model_end_of_course/bronze-data-structure.md` Corrections (last bullet). No transform.py change.
- **If confirmed, suggested fix**: Update both docs to `num_sgp_received` (no gold change).

## Notes

- **Freshness (Precondition 2).** Snippet output: `transform mtime : 2026-07-18T17:12:06.892889+00:00`, `manifest gen : 2026-07-17T01:12:52.100206+00:00`, `validation ts : 2026-07-17T01:12:52.203365+00:00`, `validation pass : True`, `STALE`, `read_loss events: 0 (0 unacknowledged)`. The mtime staleness is a checkout artifact: `git status --porcelain -- src/etl/education/georgiainsights/georgia_student_growth_model_end_of_course/` is empty (clean tree), and `git log -1 --format='%cI %h %s' -- …/transform.py` → `2026-07-16T21:19:19-04:00 aadf24f6 chore(contracts): regenerate 43 contracts with value_coverage` (a 1-line insertion) — i.e. 2026-07-17T01:19:19Z, 6.5 minutes AFTER the manifest's `generated_at` (run-then-commit). The transform.py mtime (2026-07-18) comes from the bulk checkout. Artifacts treated as FRESH.
- **Approved gold on disk.** `topic-status.yaml`: `approved: true`, `approved_at: 2026-06-12`, `approved_gold_sha256: 8336c5bf…57d63`; `compute_gold_sha256` on the current parquet returns the same hash (`equals current: True`). The orchestrator's read-only `scripts/check_approved_topics.py` run on 2026-09-03 reported all 56 approved topics (this one included) and all 4 dimension baselines matching — gold on disk is the approved gold.
- Contract `schema_hash`: `b61cbc13276d29f15eb1165e51a0bae4fe514b4bb6dd4989f5be02a6433e4db1`; contract `version` 1.1.0.
- Validation summary: 20 pass / 0 fail / 1 warning (null-rate spikes, all explained above). 17 contract quality checks pass; FK: 210 district keys, 1,049 school keys resolve.
- Read loss: `read_loss` section absent from the manifest (whole-sheet Excel reads cannot drop records; sheet recount confirms). `reclassified`: 69 / 78 / 44 (2015–2017) charter promotions. `masked_values`: 5 x 11 (2016).
- Manifest `files_processed` `era` values are the structural layout names (`per_subject_stem`, `state_combined`, `level_label`), not the structure doc's Era 1/2/3 — both frames were checked (Era 1 = 2015–2017, Era 2 = 2018–2019, Era 3 = 2023).
- Caveat on 4d: the school-sum coverage ratio's low tail (some districts' school rows cover only 18–33% of the district's tested students in 2016–2018) is a bronze publication property (unlisted programs/alternative schools), not something the transform can or should reconcile; district counts are never below the max school count, which is the impossibility test.
- No file other than this report was created or modified; the transform was not re-run.

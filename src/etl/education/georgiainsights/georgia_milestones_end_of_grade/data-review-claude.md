# Data Review: georgia_milestones_end_of_grade

**Date**: 2026-10-24
**Reviewer**: Claude (automated data review)
**Status**: PASS

## Summary

The 2026 refresh (Spring 2025-26, three new workbooks) is accurate. Every non-ELA bronze cell in the 2026 workbooks was reconciled to gold: 126,581 cells, 118,070 numeric values matched with a maximum absolute difference of 1.1e-16, no bronze value lost and no gold value invented. The withheld-ELA rule (`_detect_withheld_blocks`) fires on exactly the three 2026 blocks (English Language Arts, Reading Status, SGP English Language Arts) and on no block in 2015-2025. The 2015-2025 gold is byte-identical to the pre-refresh snapshot: 30/30 parquet files match, and the hash of gold without `year=2026` equals the approved baseline `a8fc2e52…`.

v1 parity **DIFFERS**, for two known reasons:
- the 2026-06-24 column renames (`pct_enrolled_tested` → `enrolled_tested_rate`, `num_received_sgp` → `num_sgp_received`), already folded into the approved baseline;
- the new `year=2026` partition.

The contract stays at version 1.1.0 with an unchanged `schema_hash`. Its new prose about the withheld release is true for the new gold. There are no Required Fixes and no judgment calls.

## Manifest Verification

### Categorical map table

| Column | Entries | Bronze seen | Unmapped | Status |
|--------|---------|-------------|----------|--------|
| `subject` | 19 | 19 | 0 | PASS: map identical to the pre-refresh manifest; 2026 adds no super-header |
| `assessment_type` | 19 | 19 | 0 | PASS: identical to pre-refresh |
| `grade_level` | 6 | 6 | 0 | PASS: identical to pre-refresh |

- **2a Completeness.** The 2026 workbooks carry the super-headers `Reading Status^`, `English Language Arts`, `SGP English Language Arts`, `Mathematics`, `SGP Mathematics`, `Science`, `HS Physical Science` and `Social Studies`. All of them were already in `bronze_values_seen`.
  - A sheet-by-sheet header diff of 2025 against 2026 (rows 1-2 of all 18 sheets) found the same sheet names and identical headers on every sheet: State 22/32/41/32/32/59 columns, System 24/34/43/34/34/61, School 26/36/45/36/36/63.
  - So the bronze doc's claim that the 2026 layout is identical to 2025 holds.
- **2b Correctness.** Every entry was re-read and is semantically right:
  - The 13 subject-block labels map to the academic subject; the variant suffix goes to `assessment_type`.
  - `HS Physical Science` → `physical_science` (grade 8, 2022+).
  - `Reading Status*`/`^` → `english_language_arts`; this is a Lexile metric family folded onto the ELA row.
  - `SGP English Language Arts` → `english_language_arts` and `SGP Mathematics` → `mathematics`; these are growth metric families folded onto their parent rows.
  - Every `- EOC` → `eoc`, every `- EOG and EOC Combined` → `eog_and_eoc_combined`, and bare or `- EOG` labels → `eog`.
  - Grades `3..8` → `03..08`.
  - No entry changed in this refresh. The 2026 ELA labels are ledgered as seen even though they produce no gold rows; this is correct bookkeeping, since the headers were read.
- **2c Contract cross-check.** `gold_values_produced` equals the contract enums:
  - subject: english_language_arts, mathematics, physical_science, science, social_studies;
  - assessment_type: eoc, eog, eog_and_eoc_combined;
  - grade_level: 03-08.
  - The three `*_in_allowed_values` checks pass.
- **2d Unmapped.** 0 for all three columns.
- **2e Asian/PI (Risk 1).** N/A. Executed triage output: `SKIP: no demographic column`. The bronze has no subgroup breakdown in any year, 2026 included.
- **2f Demographic mutual exclusivity (Risk 6).** N/A (no demographic column).

### Row-count reconciliation (manifest `row_counts`)

| Year | Bronze (post-reader) | Gold | Filtered (b−g) | Explicit ledger | Expansion |
|------|------|------|------|------|------|
| 2015-2025 | identical to the pre-refresh manifest, year by year (scripted comparison: `SAME` for all 10 years) | | | | |
| 2026 | 35,975 | 11,004 | 24,971 | 25,006 | 0.306 |
| **Total** | **343,919** | **246,252** | **97,667** | **97,991** | |

2026 decomposition, every number reconciled:
- **Bronze, after the reader.** School 28,893, District 7,067, State 15.
  - The school count equals the sum of blocks × rows per sheet: g3 3×1,251, g4 5×1,255, g5 6×1,255, g6 5×629, g7 5×630, g8 8×630.
  - The district count reconciles the same way, with 224/224/225/223/218/215 rows per sheet.
  - The State 15 rows are Mathematics ×6, SGP Mathematics ×5, Science ×2, Physical Science and Social Studies ×1 each.
- **Filtered (24,971)**, which breaks down as:
  - English Language Arts at district+school level: 6,979 (= 1,329 + 5,650);
  - Reading Status: 6,979;
  - SGP English Language Arts at district+school level: 5,504 (= 1,105 + 4,399);
  - SGP Mathematics folded onto Mathematics: 5,509.
  - These sum to 24,971.
- **Ledger − filtered = 35.** That is 18 footnote rows (one per sheet; the footnote total went from 183 to 201) plus the 17 withheld state rows (ELA 6, Reading Status 6, SGP ELA 5). Both are dropped inside the reader, before the bronze count.
- **Withheld ledger reasons.** `english_language_arts_results_withheld_block` 6,985 = 6 + 1,329 + 5,650. `reading_status_results_withheld_block` 6,985 (same rows). `sgp_english_language_arts_results_withheld_block` 5,509 = 5 + 1,105 + 4,399.
- **Placeholder reasons are unchanged.** `state_non_administered_placeholder_row` stays at 106 and `non_administered_placeholder_block` at 2,434. So no 2026 row was ledgered as a placeholder, and no 2015-2025 row moved to a withheld reason.
- **Totals.** `total_filtered_explicit − total_filtered` = 324 = 201 footnotes + 106 state placeholders + 17 state withheld rows, so dedup removed 0 rows.
- **No orphan folds in 2026.** The `reclassified` section is identical to the pre-refresh manifest: only the 2015 events (12 × 12 799 remaps and 256 charter promotions).
- **3b Actual parquet count.** 246,252 = manifest `total_gold`. 2026 by level: districts 2,199, schools 8,795, states 10.

## Column Coverage

| Bronze column | Gold column | Status |
|---------------|-------------|--------|
| (filename `Spring 2026`) | `year` = 2026 | MAPPED. All 18 sheet titles of 2026 read `Spring 2026 … - August 6, 2026` (0 mismatches). |
| (file detail level) | split into `states`/`districts`/`schools.parquet` | MAPPED |
| (sheet name `… - Grade N`) | `grade_level` | MAPPED |
| System Code / School Code | `district_code` / `school_code` | MAPPED (232 district codes: 182 three-digit + 50 seven-digit, matching the bronze doc) |
| System Name, School Name, RESA | — | CORRECTLY EXCLUDED (dimension attributes) |
| Mathematics, Science, HS Physical Science, Social Studies blocks: Number Tested … % Proficient Learner & Above (9 metrics, incl. Standard Deviation) | `num_tested` … `pct_proficient_learner_or_above` | MAPPED. Full-cell reconciliation: 0 lost, 0 invented. |
| SGP Mathematics: Number Received SGP, SGP Median, % SGP Low / Typical (incl. `% SGPTypical Growth`) / High Growth | `num_sgp_received`, `sgp_median`, `pct_sgp_*` on the mathematics row | MAPPED via fold |
| English Language Arts, Reading Status^, SGP English Language Arts blocks (2026) | — | CORRECTLY EXCLUDED: every cell is `--` at every level, so these are withheld rows, ledgered |
| title banner, `^` footnote | — | CORRECTLY EXCLUDED (ledgered) |

Every 2026 gold column traces to a bronze cell. For all of 2026, `pct_below_grade_level_lexile`, `pct_grade_level_or_above_lexile` and `enrolled_tested_rate` have 0 non-null values at every level. That is as expected: there is no Lexile source in 2026, and the participation column exists only in 2021.

**Contract prose fidelity** (served text against the bronze doc). No contradictions:

- **`description.purpose`.** The new sentences say three things, and each was verified against bronze:
  - 2026 has no english_language_arts rows and no Reading Status or SGP ELA values;
  - the three blocks are "every cell suppressed ('--') at every level, state rows included";
  - "the 2026 mathematics, physical_science, science and social_studies rows are published normally".
  - Bronze cell counts for the three ELA blocks, `--` against numeric, are below. Under the doc's tally, the suppressed-cell totals are System 23,123, School 96,656 and State 97, and these match the doc exactly.

  | Level | English Language Arts | Reading Status | SGP ELA |
  |-------|----------------------|----------------|---------|
  | State | 54 `--` / 0 numeric | 18 / 0 | 25 / 0 |
  | District | 11,961 / 0 | 3,987 / 0 | 5,525 / 0 |
  | School | 50,850 / 0 | 16,950 / 0 | 21,995 / 0 |

  - The parenthetical reason (test development for the new K-12 ELA standards; release planned for early December 2026) matches the bronze doc's Source Provenance and Era 8 text.
- **`summary`.** "2015-2026 (2026 English Language Arts withheld)" is true.
- **`subject` description and the Lexile / SGP column descriptions.** Each says 2026 has no values from the withheld block. This is true:
  - 2026 has 0 Lexile values;
  - the SGP values in 2026 come only from SGP Mathematics: 5,502 `num_sgp_received` values, all on mathematics rows.
- **`value_coverage`.** english_language_arts now reads `last_year: 2025` (66,122 rows); every other subject reads `last_year: 2026`. Coverage-aware pins in MCP and Data Talk therefore never default the latest year to ELA.
- **`num_sgp_received_le_num_tested`.** The description says "47 SGP-eligible rows … carry num_tested with a '--' SGP count". Gold has 47: 2024 ELA 9 + Math 9, 2025 ELA 11 + Math 12, 2026 Math 6.
  - The six 2026 rows are school rows 667/1821 g07 and g08; 891/1698, 891/1898 and 891/2798 g06; and 891/2098 g07.
  - Trace O7 shows one in bronze: `Number Received SGP='--'`.
  - In the raw scan, the per-grade count of all-`--` SGP Mathematics school rows (g6 3, g7 3, g8 1) is consistent with these.
- **`district_code` description.** The state-school convention it states (a 799 aggregate plus (799, 1893/1894/1895) school rows from 2021) still holds in 2026 (traces O6).
- **`assessment_type`** ("2022+ … always `eog`"): 2026 is eog only. The description's "SGP … 2024 onward … grades 4-8" and "physical_science grade 8 only, from 2022" also hold.
- **`notes=`.** The `notes=` text, including "(2026: Math only)", is not emitted into the contract, so it is not served text.

## Value-Level Spot Checks

All bronze values below were read directly from the named 2026 file and sheet with `pandas.read_excel(header=[1,2], dtype=str)`. Gold values come from the `year=2026` partition. Percent columns are 0-100 in bronze and divided by 100 in gold.

### 4a Extreme-row traces

The one global extreme that moved in this refresh is `avg_scale_score` MAX, now in 2026 (E1). Every other global max and min is still in 2015-2025, whose gold is byte-identical to the approved baseline. The 2026 per-metric max and min rows were all traced:

| # | Metric / extreme (2026) | Bronze | Gold | Verdict |
|---|---|---|---|---|
| E1 | `avg_scale_score` MAX (global) / `pct_distinguished_learner` MAX | School - Grade 8, 644/0309 WADSWORTH MAGNET, Mathematics `53 / 655.4150943396227 / SD 46.23162169665329 / 0 / 0 / 3.7735849056603774 / 96.22641509433963 / 100 / 100`; SGP Math `53 / 77 / 7.547… / 30.188… / 62.264…` | `num_tested=53, avg=655.4150943396227, std=46.23162169665329, pct_distinguished=0.9622641509433963, pct_prof_or_above=1.0, num_sgp_received=53, sgp_median=77.0, pct_sgp_high=0.6226415094339622` | MATCH |
| E2 | `avg_scale_score` MIN / `pct_beginning` MAX / `pct_dev_or_above` MIN | School - Grade 8, 667/0188 RICHARDS MIDDLE, Science `70 / 403.9714285714286 / SD 31.72… / 97.14285714285714 / 2.857142857142857 / 0 / 0 / 2.857… / 0` | `avg=403.9714285714286, pct_beginning=0.9714285714285714, pct_dev_or_above=0.028571428571428574` | MATCH |
| E3 | `num_tested` MAX / `num_sgp_received` MAX | State - Grade 8, Mathematics `126997 / 528.2986054788696 / SD 62.55024553007951 / 20.704… / 32.941… / 23.219… / 23.134… / 79.295… / 46.353…`; SGP Math `120070 / 50 / 34.504… / 30.899… / 34.596…` (= bronze doc sample) | state g08 math `num_tested=126997, avg=528.2986054788696, num_sgp_received=120070, sgp_median=50.0, pct_sgp_low=0.3450403931040226` | MATCH |
| E4 | `num_tested` MIN | System - Grade 8, 656 FAYETTE, Science `Number Tested=1`, other 8 cells `--` | `num_tested=1`, all other metrics NULL | MATCH (small-N suppression kept as NULL) |
| E5 | `scale_score_std_dev` MAX | School - Grade 5, 629/5056, Science `68 / 538.4558823529412 / SD 93.55171509767894` | `std=93.55171509767894, num_tested=68` | MATCH |
| E6 | `scale_score_std_dev` MIN | School - Grade 8, 643/0116, Mathematics `17 / 460.70588235294116 / SD 16.277917195860603`; SGP Math `15 / 16 / 73.33… / 20 / 6.666…` | `std=16.277917195860603, num_sgp_received=15, sgp_median=16.0, pct_sgp_typical=0.2` | MATCH |
| E7 | `pct_beginning` MIN / `pct_dev_or_above` MAX | System - Grade 8, 606 BANKS, HS Physical Science `29 / 587.7931034482758 / … / 0 / 6.896… / 62.068… / 31.034… / 100 / 93.103…` | district 606 g08 physical_science `pct_beginning=0.0, pct_dev_or_above=1.0, pct_prof_or_above=0.9310344827586207` | MATCH |
| E8 | `pct_developing` MAX | System - Grade 8, 7830641 RESURGENCE HALL (charter campus), Social Studies `53 / 495.509… / … / 79.24528301886792` | district 7830641 g08 social_studies `pct_developing=0.7924528301886793` | MATCH |
| E9 | `pct_developing` MIN / `pct_prof_or_above` MAX | System - Grade 8, 671 HARALSON, HS Physical Science `18 / 631 / … / 0 / 0 / 33.33… / 66.66… / 100 / 100` | `avg=631.0, pct_developing=0.0, pct_prof_or_above=1.0` | MATCH |
| E10 | `pct_proficient` MAX | System - Grade 8, 719 RABUN, HS Physical Science `% Proficient=87.09677419354838` | `pct_proficient=0.8709677419354839` | MATCH |
| E11 | `pct_proficient` MIN / `pct_prof_or_above` MIN | System - Grade 8, 728 STEWART, Science `18 / 450.222… / … / 72.22… / 27.77… / 0 / 0 / 27.77… / 0` | `pct_proficient=0.0, pct_prof_or_above=0.0` | MATCH |
| E12 | `pct_distinguished` MIN | System - Grade 4, 604 BAKER, Mathematics `21 / 483.333… / … / 0`; SGP Math `18 / 13.5 / 83.33… / 11.11… / 5.55…` | `pct_distinguished=0.0, num_sgp_received=18, sgp_median=13.5` | MATCH (half-integer median preserved) |
| E13 | `num_sgp_received` MIN | System - Grade 4, 891 DEPT OF JUVENILE JUSTICE, Mathematics `1 / -- …`; SGP Math `1 / -- / -- / -- / --` | `num_tested=1, num_sgp_received=1`, rest NULL | MATCH |
| E14 | `sgp_median` MAX | School - Grade 7, 625/4054, SGP Math `32 / 94 / 12.5 / 15.625 / 71.875` | `sgp_median=94.0, pct_sgp_high=0.71875` | MATCH |
| E15 | `sgp_median` MIN | School - Grade 8, 647/0400, SGP Math `20 / 8 / 75 / 25 / 0` | `sgp_median=8.0, pct_sgp_low=0.75, pct_sgp_high=0.0` | MATCH |
| E16 | `pct_sgp_low` MAX | School - Grade 4, 721/0301, SGP Math `30 / 13 / 90 / 6.666… / 3.333…` | `pct_sgp_low=0.9` | MATCH |
| E17 | `pct_sgp_low` MIN / `pct_sgp_high` MAX | System - Grade 6, 720 RANDOLPH, SGP Math `35 / 93 / 0 / 8.571… / 91.42857142857143` | `pct_sgp_low=0.0, pct_sgp_high=0.9142857142857144` | MATCH |
| E18 | `pct_sgp_typical` MAX | School - Grade 4, 602/0187, SGP Math `% SGP Typical Growth=57.89473684210526` | `pct_sgp_typical=0.5789473684210527` | MATCH |
| E19 | `pct_sgp_typical` MIN | System - Grade 4, 619 CALHOUN, SGP Math `16 / 20.5 / 68.75 / 6.25 / 25` | `pct_sgp_typical=0.0625` | MATCH |
| E20 | `pct_sgp_high` MIN | System - Grade 5, 752 WEBSTER, SGP Math `21 / 20 / 80.952… / 19.047… / 0` | `pct_sgp_high=0.0` | MATCH |

### 4b Ordinary traces (2026: all three levels, several grades and subjects)

| # | Bronze | Gold | Verdict |
|---|---|---|---|
| O1 | State - Grade 8: Science `87626 / 493.6076621094196 / SD 68.6014577783051 / 43.390… / 26.886… / 20.886… / 8.836… / 56.609… / 29.722…`; HS Physical Science `38726 / 545.9381552445385 / SD 78.0915982139092 …`; Social Studies `126346 / 514.2727193579535 / SD 52.114559628312485 …` | state g08 science / physical_science / social_studies: all nine values identical (e.g. physical_science `pct_prof_or_above=0.6092805866859474`) | MATCH |
| O2 | State - Grade 5: Mathematics `123748 / 519.4122248440378 …`; SGP Mathematics `117647 / 50 / 34.307… / **% SGPTypical Growth**=30.95786547893274 / 34.734…`; Science `123500 / 516.2186801619433 …` | state g05 math `pct_sgp_typical_growth=0.3095786547893274`, science identical | MATCH: the 2026 typo header is mapped |
| O2b | State - Grade 3: Mathematics `122159 / 525.3823459589552 / SD 49.863836826726136 …`; no SGP block at grade 3 | state g03 math identical; SGP columns NULL | MATCH |
| O3 | System - Grade 5, 601 APPLING: Math `232 / 528.8793103448276 / SD 52.386…`; SGP Math `221 / 53 / 32.126… / 32.579… / 35.294…`; Science `232 / 522.5387931034483 / SD 63.683…`. System - Grade 8, 601: Social Studies `268 / 529.1977611940298 …` | district 601 g05 math (incl. `num_sgp_received=221, sgp_median=53.0`), g05 science, g08 social_studies identical | MATCH |
| O4 | School - Grade 3, 601/0277 APPLING COUNTY PRIMARY (new in 2026): Mathematics `167 / 549.2035928143713 / SD 43.753… / 5.389… / 22.754… / 43.113… / 28.742… / 94.610… / 71.856…` | `(601, 0277)` g03 math identical; FK-valid | MATCH |
| O5 | New charter campuses, district file: 7820622 CHEROKEE CLASSICAL g5 Math `74 / 531.8513513513514`, SGP `53 / 45`; 7830650 FOUR POINTS g3 Math `52 / 528.1346153846154`; 7830651 MOVEMENT SCHOOL SOUTH FULTON g3 Math `20 / 521.4`; 7830652 SIMPLE VUE g6 Math `43 / 491.3488372093023`, SGP `30 / 34.5`. School file: 7820622/0622 g5 Science `74 / 537.2027027027027`; 7830652/0652 g6 Math `43 / 491.3488372093023`, SGP `30 / 34.5 / 50 / 30 / 20` | district rows under the 7-digit codes and school rows `(7820622, 0622)`, `(7830652, 0652)`: all values identical | MATCH |
| O6 | State schools. System - Grade 8 `799 STATE SCHOOLS` Math `13 / --…`, SGP `13 / --…`. School - Grade 8 `799/1893 ATLANTA AREA SCHOOL FOR THE DEAF` Math `5`, `799/1894 GEORGIA ACADEMY FOR THE BLIND` `4`, `799/1895 GEORGIA SCHOOL FOR THE DEAF` `4`. HS Physical Science `--` in every cell for 799 and 799/1893 | district 799 g08 math `num_tested=13, num_sgp_received=13`; the school rows have 5 / 4 / 4 (sum 13 = aggregate); physical_science rows all-NULL (small-N rows kept, since the group has data elsewhere) | MATCH |
| O7 | School - Grade 6, 891/1698: Math `Number Tested=1`, rest `--`; SGP Math all five `--` | `num_tested=1`, everything else NULL (one of the 47 NULL-tolerant rows) | MATCH |
| O8 | System - Grade 5, 601: `English Language Arts` 9 × `--`, `Reading Status^` 3 × `--`, `SGP English Language Arts` 5 × `--` | 0 gold rows | MATCH (withheld block left out) |

**Full-cell reconciliation (stronger than traces).** An independent parse of all 18 sheets of the 2026 workbooks covered the Mathematics, SGP Mathematics, Science, HS Physical Science and Social Studies blocks, with no transform code. Output: `bronze cells (non-ELA): 126581`; `bronze value with NULL/missing gold: 0`; `gold value with '--'/missing bronze: 0`; `matched non-null cells: 118070 max abs diff: 1.1102230246251565e-16 cells diff>1e-12: 0`. The 8,511 `--` cells all landed as NULL. Per (level, grade, block), the gold row count equals the bronze rows present: 0 mismatches over 54 cells. So no non-ELA 2026 data was dropped or mis-mapped.

### 4c Sentinel year-attribution (Risk 3)

PASS. The year comes from `Spring YYYY` in the filename. All 18 sheet titles of 2026 contain `Spring 2026` (scripted: `2026 sheets 18 title-year mismatches 0`). The year literals in transform.py are prose only (`_WITHHELD_CONTEXT[2026]`), the SGP-gap counter (`year >= 2024`) and the 2015 799 remap; none of them attributes data to a year.

### 4d Aggregate feasibility screen (Risk 4)

Aggregates come from bronze, so the feasibility screen applies, run on 2026:
- **State against the sum of districts.** 10/10 state cells match. `num_tested` ratio is 1.0000 in every cell (e.g. g08 math 126,997 = Σ 126,997), and `num_sgp_received` sums are equal (g04 119,388 … g08 120,070). The count-weighted district mean is within 0.031 scale points of the state mean.
- **District against schools.** 2,199 district cells joined:
  - `district n < max school n` in 0 cells;
  - school sum > district count (all school counts present) in 0 cells;
  - district mean outside `[(S+e·140)/n, (S+e·830)/n]` in 0 of 2,026 cells;
  - where every student is covered by scored school rows (e = 0, 1,860 cells), the maximum |district mean − weighted school mean| is 1.1e-13.

PASS.

### 4e Dedup tie-break (Risk 5)

N/A. There is exactly one file per (year, detail_level), and 2026 adds three new (2026, level) pairs. Dedup removed 0 rows (the ledger reconciles exactly).

### 4f Suppression semantics

`--` is the only marker in 2026: `other` = 0 in every block's cell-kind count. Traces E4, E13, O6 and O7 show `--` becoming NULL with the row kept, at district and school level. The withheld ELA blocks are not small-N suppression: they are `--` in the state rows too, and a state aggregate is never suppressed. They are left out and ledgered under their own reasons (Transform Logic Risks, below).

## Validation Cross-Read

- **`_validation.json`** (2026-10-25T03:30:40Z, after the manifest `generated_at` 03:29:44Z, so FRESH): **passed = true, 23 pass / 0 fail / 1 warning.**
  - `contract_parquet_schema`: 33 files.
  - `contract_quality_sql`: 35 checks.
  - `grain_uniqueness` on `year, district_code, school_code, grade_level, subject, assessment_type`.
  - `foreign_keys`: 244 district keys and 2,108 school keys resolve. The check ran against the dimensions rebuilt today (districts/schools parquet mtime 19:07 local, before the 23:29 transform run). A re-check today with an anti-join of 2026 gold against the current dimensions found 0 district misses and 0 school misses.
  - Geography nulling: pass at all three levels.
- **The warning.** `null_rate_spikes` (11 details): `avg_scale_score` 2017-2019 (the EOC/Combined triples carry no Mean column; unchanged from pre-refresh) and the Lexile pair at 100% NULL in 2015-2017 (published from 2018) **and 2026** (the withheld Reading Status block). The 2026 spike is the documented withheld release (contract purpose plus both Lexile column descriptions), not a fold failure.
- **Contract.** `version: 1.1.0` and `schema_hash` `809585caadc31c223e2d1014c4f7c664c242540eb5dbd005b88f02aad2a1c0c7`: both unchanged against the pre-refresh contract. The contract diff touches only prose, `value_coverage`, `example_queries`, `year_range` and `available_years`.
- **5b §4b masking audit.** transform.py has no `_null_*` helper, and the manifest has no `masked_values` section. The range guards are unchanged: `avg_scale_score` [140, 830], proportions [0, 1], counts ≥ 0, `sgp_median` [0, 100], `scale_score_std_dev` ≥ 0. PASS.
- **5c §15b coverage judgment.** 15 authored cross-column checks plus 20 auto-derived. The previously missing `num_sgp_received ≤ num_tested` is now authored and passes. 2026 adds no new structural invariant. A "no ELA rows in 2026" check would be wrong to author, because it must stop holding when GaDOE re-issues the files. PASS.
- **5d v1 parity**, executed output:

```
DIFFERS from v1
  v1:  51aebad2c9820edc7b9435ecfcf90a32f07384acc3165aee3d05f3b941a3b680
  now: 7db4075ebdc540d9489982a772871b7a1c9f2816431af39e3f898139dca70f87
snapshot (pre-refresh) hash: a8fc2e52c83ebe6a58f35622d253c7df241c22cb4b1678a68921e3f8cdade726
current gold minus year=2026: a8fc2e52c83ebe6a58f35622d253c7df241c22cb4b1678a68921e3f8cdade726
```

  Explanation:
  - `51aebad2…` is the 2026-06-04 v1 hash.
  - The 2026-06-24 renames (`pct_enrolled_tested` → `enrolled_tested_rate`, `num_received_sgp` → `num_sgp_received`) changed it to `a8fc2e52…`, which is the `approved_gold_sha256` in `topic-status.yaml`.
  - Today's gold without the new `year=2026` partition hashes to exactly that approved value.
  - So the only difference from approved gold is the added year, and the only difference from v1 is the renames plus that year. DIFFERS is fully explained.

## Cross-Era Consistency

- **Regression 2015-2025 against the pre-refresh snapshot.** `byte-identical files: 30 differing: []`; `new-only files: ['year=2026/districts.parquet', 'year=2026/schools.parquet', 'year=2026/states.parquet']`; `value-equal 2015-2025: True` (235,248 rows). Supporting facts:
  - The manifest per-year row counts are identical for all 10 years.
  - The categorical maps and the `reclassified` events are identical.
  - The bronze checksum table lists the same 30 hashes as before, with three 2026 rows added, and `scripts/check_bronze_freshness.py` reports `PASS: all 33 bronze file checksums match; no unanalyzed files`.
- **Era routing.** All three 2026 workbooks route to `consolidated_multi_sheet` (`files_processed`), the same shape as 2022-2025.
- **3c cross-year NULL sweep** (executed). Every flag is an era-scoped column documented in the contract:
  - `scale_score_std_dev` [2015-2021];
  - the Lexile pair [2015, 2016, 2017, **2026**];
  - `enrolled_tested_rate`: all years except 2021;
  - SGP columns [2015-2023].
  - The new 2026 Lexile flag is the withheld block. 2026 SGP columns are populated (5,502 values on mathematics rows), so they are not flagged. No core metric is NULL in a subset of years.
- **3d continuity 2025 → 2026**, state level, shared cells:
  - `num_tested` ratios are 0.951-1.013 (physical_science 40,702 → 38,726 is the largest move);
  - `avg_scale_score` ratios are 1.0006-1.0147;
  - state `sgp_median` is 50 in every grade both years, as a statewide median growth percentile should be.
  - No jump greater than 10x and no level shift.
- **Subject coverage in 2026, gold, all levels.** Mathematics g3-8; Science g5 and g8; Physical Science and Social Studies g8; no ELA. This is the 2025 matrix minus ELA (Social Studies has not been published at grade 5 since 2019, as the contract notes).
- **Identifiers 2026 against 2025**, matching the bronze doc:
  - district codes added: 7820622, 7830650, 7830651, 7830652; dropped: 7830642, 7830647;
  - 11 new school keys (incl. the four `(78xxxxx, 0xxx)` campuses), 20 gone;
  - no bare 782/783 school rows;
  - state schools keep the 2021+ `799` convention. 1894/1895 have no grade-3 row: their school rows cover grades 04-08 only.

## Transform Logic Risks

| Risk | Severity | Details |
|------|----------|---------|
| Withheld-block rule (`_detect_withheld_blocks`) | PASS | See the detail after this table. |
| Silent column drops | PASS | Raise-on-unknown classifier; the 2026 headers are identical to 2025; full-cell reconciliation finds 0 lost cells. |
| Era routing correctness | PASS | Structural; 33/33 files routed to the documented shape. |
| Filter logic logged and justified | PASS | Every 2026 drop is ledgered and reconciles exactly (Manifest Verification). |
| Normalization map completeness | PASS | 2026 adds no super-header or sub-header; the `% SGPTypical Growth` variant still occurs (State - Grade 5) and is mapped (O2). |
| `strict=False` casts | PASS | Only `--` exists as a non-numeric metric string in 2026 (`other` = 0); 8,511 `--` cells became NULL, 0 numeric cells were lost. |
| Dedup keys and tie-break | PASS / N/A | One file per (year, level); 0 rows removed; the collision guard runs first. |
| Year extraction | PASS | Filename year equals the title year in 18/18 sheets of 2026. |
| Metric-family folds | PASS | 5,509 SGP Mathematics rows folded onto mathematics; 0 orphans; `num_sgp_received ≤ num_tested` passes; E1/E3/E6/E12-E20/O3/O5 land on the right parent. |
| Charter / state-school keys | PASS | The four new campuses and the 799 rows are keyed as published and FK-valid against the rebuilt dimensions (O5, O6; 0 anti-join misses). |
| §4b masking (5b) | N/A | No masks. |

**Detail: the withheld-block rule.** It decides only the ledger reason and the contract prose. The rows it covers are dropped by the same two drops as before the refresh (state all-NULL rows in the reader; whole all-NULL (year, level, grade, subject, assessment) groups in `main()`), in the same order (drop, then fold), so the gold rows are what the pre-refresh logic would have produced.

- **Probe, executed with the transform's readers and no writes.** `WITHHELD: [(2026, 'english_language_arts', 'eog'), (2026, 'reading_status', 'eog'), (2026, 'sgp_english_language_arts', 'eog')]`.
- **Neither half of the rule is met by any 2015-2025 block.** The only blocks with no data at district+school level in any year are those three 2026 blocks. The 2015-2025 blocks with blank state rows (27 blocks, 106 rows: e.g. 2017 Science-EOC with 5 blank grades) all have state, district and school data at another grade.
- **Genuine small-N suppression cannot meet the rule.** The rule needs zero published values for a whole (year, subject, assessment_type) across every grade at all three levels, the state rows included. Small-N suppression always leaves unsuppressed entities, and usually the Number Tested cell: E4 and E13 are `Number Tested=1` with every other cell `--`.

## Notes

- **Preconditions.**
  - transform mtime 03:29:06Z < manifest `generated_at` 03:29:44Z < validation 03:30:40Z: FRESH.
  - `passed: true`.
  - No `read_loss` section (whole-sheet Excel reads), so 0 unacknowledged events.
- **Approval.** Adding `year=2026` changes the gold hash from the approved `a8fc2e52…` to `7db4075e…`, so `/approve-topic` must be re-run to capture the new baseline. 2026 is a partial year by source design: GaDOE plans to re-issue the files with ELA around early December 2026. When that happens:
  - the freshness gate will flag the three files;
  - a re-run will add the ELA rows;
  - the withheld prose will disappear on its own, because it is built from the detection.

  This topic is served, so a later `rclone copy` of the re-issued 2026 partition is a production change.
- **Future edge (not a current defect).** The rule decides at block level, (year, subject, assessment_type) across all grades. If a re-issue published ELA for some grades but not others, the still-blank grade groups would still be dropped, but they would be ledgered as `non_administered_placeholder_block` with no contract sentence about them. Re-check the ledger after the re-issue.
- **Stale comments.** Code comments in transform.py still say "30 files" ("Verified to fire exactly once across all 30 files", "full 30-file header inventory"); there are now 33 bronze files. These are comments only, not served text and not a data issue.
- **Dimension attributes.** The dimensions mark the four new charter campuses `active = false`, because the NCES CCD snapshot (SY 2024-25) predates them. They also still list the dropped 7830642 and 7830647 as active. Both are dimension attributes, not this topic's facts.
- **Validation summary.** 23 pass / 0 fail / 1 warning; 35 contract quality checks; schema_hash `809585caadc31c223e2d1014c4f7c664c242540eb5dbd005b88f02aad2a1c0c7`; contract version 1.1.0; `available_years` 2015-2019 and 2021-2026; `year_gaps: [2020]`.
- **Files and scripts.** The only file this review wrote is this report. The scratch scripts (raw 2026 scan, detection probe, full-cell reconciliation, traces, regression, parity) are in the session scratchpad and read only bronze and gold.

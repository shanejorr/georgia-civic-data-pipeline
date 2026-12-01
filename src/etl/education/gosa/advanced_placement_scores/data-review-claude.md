# Data Review: advanced_placement_scores

**Date**: 2026-10-25
**Reviewer**: Claude (automated data review)
**Status**: NEEDS_JUDGMENT

## Summary

Refresh review (adds 2025 = school year 2024-25). Gold is a faithful projection of bronze: a full-row comparison of all 8,822 rows of `advanced_placement_ap_scores_2025.csv` against gold year 2025 finds 0 missing rows, 0 extra rows and 0 value mismatches in all four metrics; all 41 2025 subject labels are the 2024 set and map correctly (no new or renamed College Board course); and the 2004-2024 partitions are byte-identical to the pre-refresh snapshot (sorted frames equal; partition hash `e971776c…` = the approved baseline in `topic-status.yaml`). v1 parity **DIFFERS**, explained: the two intentional v2 corrections already documented (2005 §4b rollup mask, 2008-2009 pinned partial-count summation) plus the new year=2025 partition. No required fixes; three judgment calls — the largest is that state per-subject pass rates jump 10-22 points in 2025 (and in 2023-2024 for other subjects) with stable test counts, consistent with College Board's score-setting changes, which the contract does not tell consumers about.

## Manifest Verification

### Categorical maps

| column | entries | bronze seen | unmapped | status |
|---|---|---|---|---|
| `subject` | 42 | 42 (== map keys) | 0 | PASS. `gold_values_produced` (42) == contract `enum` (42); `apply_subject_normalization` is a no-op on every mapped value (executed: `normalization changes: []`) |

**2a Completeness (2025 focus).** Executed against raw 2025 bronze: `n subjects 2025 41 2024 41`, `new in 2025: [] gone in 2025: []`, `not in SUBJECT_MAP: []`, no label with leading/trailing whitespace. This matches bronze doc ETL Consideration 20 ("No new subject labels"). The College Board courses expected later (AP Business Principles/Personal Finance, AP Cybersecurity) do not appear. `Physics B` (2011-2014) is the only map key not in the 2025 file, as expected. No `src/utils/subjects.py` change is needed.

**2b Correctness — every entry** (2025 bronze row count in brackets; `—` = not in 2025):

| bronze `TEST_CMPNT_TYP_NM` | gold `subject` | correct? |
|---|---|---|
| ALL Subjects [594] | all_subjects | yes. Cross-subject aggregate; 594 = 451 school + 142 district + 1 state `… ALL SUBJECTS` rows (suffix cross-check raised nothing) |
| African American Studies [60] | african_american_studies | yes |
| Art History [97] | art_history | yes |
| Art: Studio 2-D Design [238] | art_studio_2d_design | yes |
| Art: Studio 3-D Design [133] | art_studio_3d_design | yes |
| Art: Studio Drawing [165] | art_studio_drawing | yes |
| Biology [363] | biology | yes |
| Calculus A [344] | calculus_a | yes. GOSA's literal label for Calculus AB (pairs with BC), documented |
| Calculus BC [229] | calculus_bc | yes |
| Capstone [191] | capstone | yes (label as published) |
| Capstone Research [135] | capstone_research | yes |
| Chemistry [278] | chemistry | yes |
| Chinese Lang. & Culture [42] | chinese_language_and_culture | yes |
| Computer Science A [219] | computer_science_a | yes |
| Computer Science Principles [305] | computer_science_principles | yes |
| Economics: Macro [167] | economics_macro | yes |
| Economics: Micro [255] | economics_micro | yes |
| Eng. Language & Comp [459] | english_language_and_composition | yes |
| Eng. Literature & Comp [378] | english_literature_and_composition | yes |
| Environmental Science [355] | environmental_science | yes |
| European History [135] | european_history | yes |
| French Language [90] | french_language | yes |
| Geography: Human [349] | human_geography | yes |
| German Language [24] | german_language | yes |
| Gov. & Pol. Comp [71] | government_and_politics_comparative | yes |
| Gov. & Pol. U.S. [342] | government_and_politics_us | yes |
| Italian Lang. & Culture [5] | italian_language_and_culture | yes (5 rows, all TFS, as the bronze doc says) |
| Japanese Lang. & Culture [19] | japanese_language_and_culture | yes |
| Latin: Vergil [36] | latin_vergil | yes. GOSA's label for the AP Latin exam; contract `value_coverage` shows 2011-2025 with no `missing_years`, so the corrected contract text ("published every year 2011-2025") is accurate |
| Music Theory [109] | music_theory | yes |
| Physics 1 [253] | physics_1 | yes |
| Physics 2 [44] | physics_2 | yes |
| Physics B [—] | physics_b | yes. Legacy exam; `value_coverage` 2011-2014, matching the corrected contract text |
| Physics C: Elec & Magnetism [56] | physics_c_electricity_and_magnetism | yes |
| Physics C: Mechanics [141] | physics_c_mechanics | yes |
| Precalculus [401] | precalculus | yes |
| Psychology [309] | psychology | yes |
| Spanish Language [242] | spanish_language | yes |
| Spanish Literature [26] | spanish_literature | yes |
| Statistics [300] | statistics | yes |
| U.S. History [433] | us_history | yes |
| World History [430] | world_history | yes |

**2c** Contract `subject_in_allowed_values` lists the same 42 codes. **2d** `unmapped_count` 0.

**2e Asian/PI conflation:** N/A. No `demographic` column (`_validation.json`: "No demographic column (skipped)"); no era publishes demographics. **2f mutual exclusivity:** N/A for the same reason.

### Row-count reconciliation (manifest `row_counts`)

| year(s) | bronze | filtered | gold | note |
|---|---|---|---|---|
| 2004-2024 | unchanged | 8 (unchanged: junk row, 644:xxxx, 678:9999, 5 pinned dup collapses) | unchanged | per-year/per-level counts identical to the pre-refresh snapshot (0 deltas) |
| 2025 | 8,822 | 0 | 8,822 | expansion 1.0; levels: school 6,510 (6,059 + 451), district 2,271 (2,129 + 142), state 41 (40 + 1). Bronze `DETAIL_LVL_DESC` counts match the bronze doc table exactly |
| total | 114,651 | 8 | 114,643 | parquet total = 114,643 = manifest `total_gold` (105,821 pre-refresh + 8,822) |

## Column Coverage

| bronze column (Era E, 2025) | gold column | status |
|---|---|---|
| `#RPT_NAME` | — | CORRECTLY EXCLUDED (constant `AP COUNTS`, asserted; 2025 value set `['AP COUNTS']`) |
| `LONG_SCHOOL_YEAR` | `year` | MAPPED (`2024-25` → 2025, cross-checked against filename) |
| `DETAIL_LVL_DESC` | (`detail_level` → file split) | CORRECTLY EXCLUDED; drives `schools/districts/states.parquet` |
| `SCHOOL_DISTRCT_CD` | `district_code` | MAPPED (`ALL` → NULL; 7-digit `7820412`, `7830210` preserved) |
| `SCHOOL_DSTRCT_NM` | — | CORRECTLY EXCLUDED (dimension attribute) |
| `INSTN_NUMBER` | `school_code` | MAPPED (`ALL` → NULL; 4-digit) |
| `INSTN_NAME` | — | CORRECTLY EXCLUDED (dimension attribute) |
| `TEST_CMPNT_TYP_NM` | `subject` | MAPPED (42-entry map) |
| `NUMBER_OF_STUDENTS_TESTED` | `num_tested` | MAPPED |
| `NUMBER_TESTS_TAKEN` | `num_tests_taken` | MAPPED |
| `NUMBER_TESTS_3_OR_HIGHER` | `num_tests_3_or_higher` | MAPPED |
| (derived) | `tests_3_or_higher_rate` | MAPPED (t3 / tests) |

No gold column lacks a bronze origin. The 2025 file has the same 11 columns in the same order as 2024 (executed: `bronze 2024 columns equal: True`). Earlier eras are unchanged and were covered by the 2026-09-03 review.

**Contract prose fidelity (contradictions only).** Checked every served string changed by the refresh against the bronze doc and executed counts. None contradicts the source:
- `num_tests_3_or_higher.null_meaning` "about 1.5 times as often in 2023-2025": raw TFS ratios t3/tests are 4,010/2,557 = 1.57 (2023), 4,112/2,686 = 1.53 (2024), 4,006/2,762 = 1.45 (2025). The old "roughly twice" was the inaccurate one.
- `subject.description` latin_vergil / physics_b years: match `value_coverage`.
- `num_tested` / `num_tests_taken` suppression years "2019-2025" / "TFS in 2020-2025": 2025 metric cells are numeric or `TFS` only (executed: the non-numeric values are exclusively `TFS`, 2,762 / 2,762 / 4,006).
- `num_tested.description` "median gap 6 among the 208 district-years": recomputed through 2025, still 208 and median 6 (2025 adds no district whose school `num_tested` sum exceeds its rollup).
- `tests_3_or_higher_within_tests_taken` "zero violations 2004-2025": 2025 bronze has 0 rows with t3 > tests and 0 with students > tests.

## Value-Level Spot Checks

All 2025 traces below are part of a full-row comparison of all 8,822 bronze rows against gold (keys `detail_level/district_code/school_code/subject`), which found `bronze-only 0`, `gold-only 0`, and 0 mismatches for `num_tested`, `num_tests_taken`, `num_tests_3_or_higher`, `tests_3_or_higher_rate` (rate recomputed from bronze with tolerance 1e-12). Bronze lines are quoted verbatim from `advanced_placement_ap_scores_2025.csv` (line number in brackets).

### 4a Extreme rows (2025)

| metric / extreme | bronze line | gold | verdict |
|---|---|---|---|
| max of all three counts | [8783] `"STATE ALL SUBJECTS","ALL","All Systems","ALL","All Schools","ALL Subjects","103303","202757","149513"` | state, NULL/NULL, all_subjects, 103303 / 202757 / 149513 / 0.7374 | MATCH |
| 2nd-largest tests / t3 (non-state) | [5153] `"DISTRICT ALL SUBJECTS","667","Gwinnett County","ALL",…,"ALL Subjects","16767","38293","29568"` | 667/NULL, 16767 / 38293 / 29568 / 0.772152 | MATCH |
| min `num_tested` / `num_tests_taken` (10) | [571] `"DISTRICT","620","Camden County","ALL",…,"Physics C: Mechanics","10","10","TFS"` | 620/NULL, physics_c_mechanics, 10 / 10 / NULL / NULL | MATCH (t3 TFS → NULL, rate NULL) |
| min `num_tests_3_or_higher` (10) | district 605 Biology `72,72,10` | 72 / 72 / 10 / 0.138889 | MATCH |
| min rate | [6981] `"SCHOOL ALL SUBJECTS","721","Richmond County","2056","Hephzibah High School","ALL Subjects","155","202","13"` | 721/2056, 155 / 202 / 13 / 0.064356 (= 13/202) | MATCH |
| max rate (1.0) | [306] `"DISTRICT","611","Bibb County","ALL",…,"African American Studies","16","16","16"` | 611/NULL, african_american_studies, 16 / 16 / 16 / 1.0 | MATCH |

Manifest `metric_stats` 2025 agree: `num_tested` min 10 / max 103,303; `num_tests_taken` max 202,757; `num_tests_3_or_higher` min 10 / max 149,513; rate min 0.0644 / max 1.0.

### 4b Ordinary 2025 traces (spread of levels and subjects)

| entity | bronze | gold | verdict |
|---|---|---|---|
| 633:0192 Harrison HS, Gov. & Pol. U.S. | 102 / 102 / 101 | 633/0192 government_and_politics_us 102 / 102 / 101 / 0.990196 | MATCH |
| 617:0288 Burke County HS, Art: Studio 2-D | 14 / 14 / 13 | art_studio_2d_design 14 / 14 / 13 / 0.928571 | MATCH |
| 781:0101 Marietta HS, Eng. Language & Comp | 30 / 30 / 25 | english_language_and_composition 30 / 30 / 25 / 0.833333 | MATCH |
| 706:0203 Northside HS, Economics: Micro | 25 / 25 / 15 | economics_micro 25 / 25 / 15 / 0.6 | MATCH |
| 660:0191 Roswell HS, Physics C: Mechanics | 12 / 12 / 11 | physics_c_mechanics 12 / 12 / 11 / 0.916667 | MATCH |
| 601:0103 Appling County HS, ALL Subjects | `"SCHOOL ALL SUBJECTS","601",…,"0103",…,"ALL Subjects","51","57","35"` | all_subjects 51 / 57 / 35 / 0.614035 | MATCH |
| 660 Fulton district, ALL Subjects | 11283 / 22609 / 16959 | 660/NULL all_subjects 11283 / 22609 / 16959 / 0.7501 | MATCH |
| 667 Gwinnett district, Calculus A | 1539 / 1539 / 915 | calculus_a 1539 / 1539 / 915 / 0.594542 | MATCH |
| 625 Savannah-Chatham district, Spanish Language | 60 / 60 / 46 | spanish_language 60 / 60 / 46 / 0.766667 | MATCH |
| 7820412 Georgia Connections Academy (7-digit charter), ALL Subjects | [8562] `"DISTRICT ALL SUBJECTS","7820412",…,"ALL Subjects","136","216","139"` | 7820412/NULL all_subjects 136 / 216 / 139 / 0.643519 | MATCH |
| state Precalculus / Italian / Latin | 15005/15005/12529; TFS/TFS/TFS; 145/145/87 | 0.834988; NULL×4; 0.6 | MATCH |

**7830210 Pataula Charter Academy (first year in this topic).** Bronze [8581]-[8584]: four rows, `"SCHOOL ALL SUBJECTS" … "0210" … "ALL Subjects","TFS","TFS","TFS"`, `"SCHOOL" … "Capstone","TFS","TFS","TFS"`, and the matching `DISTRICT ALL SUBJECTS` / `DISTRICT` Capstone rows, all TFS. Gold: 4 rows, `district_code = '7830210'` (7 digits preserved by `zfill(3)`), school rows `school_code = '0210'`, all metrics NULL. Dimension: `{'district_code': '7830210', 'district_name': 'Pataula Charter Academy', 'district_type': 'commission_charter'}` and school `(7830210, 0210) Pataula Charter Academy`. Every 2025 district code and `(district, school)` pair resolves (0 missing; `foreign_keys` check passes against the 2026-10-24 rebuilt dimensions). MATCH.

### 4c Sentinel year-attribution (Risk 3)

The only year-bearing parse is `LONG_SCHOOL_YEAR`: 2025 value set `['2024-25']` → `parse_school_year` 2025, cross-checked against the filename year 2025 (a mismatch raises). PASS.

### 4d Aggregate-row reconciliation (Risk 4) — aggregates COME FROM BRONZE → feasibility screen

2025 results (executed):
- District `all_subjects` row below its visible school-row sum: 0 for all three counts. Any subject, any metric, 2025: 0 (earlier years' `num_tested` cases, 2011-2019/2022, are the documented distinct-student effect and unchanged).
- State vs district sums, `all_subjects`: state 103,303 / 202,757 / 149,513 ≥ district sums 103,285 / 202,731 / 149,461 (the suppressed-district remainder, as the bronze doc says). No 2025 state subject row is below its district sum on any metric.
- Per-subject ≤ the same entity's `all_subjects`: 0 violations for each count. Every 2025 entity with subject rows has an `all_subjects` row (0 missing; same for 2023, 2024).
- District ≥ own max school and state ≥ own max district: enforced by the contract checks, which pass.

No impossibly-low aggregate in 2025. PASS.

### 4e Dedup tie-break (Risk 5)

N/A. One file per year, no overlapping years; 2025 has 0 duplicate natural keys (8,822 bronze = 8,822 gold, `assert_no_natural_key_collisions` silent).

### 4f Suppression semantics (2025: `TFS` only)

| case | bronze | gold | verdict |
|---|---|---|---|
| all three TFS | [8583] Pataula district ALL Subjects `"TFS","TFS","TFS"` | NULL / NULL / NULL / NULL | MATCH |
| t3 TFS, tests published (1,251 such rows in 2025) | [14] `"DISTRICT","601","Appling County","ALL","All Schools","Gov. & Pol. U.S.","21","21","TFS"` | 601/NULL government_and_politics_us 21 / 21 / NULL / NULL | MATCH (rate NULL, co-null check passes) |
| students + tests TFS, t3 published (7 rows, new in 2025) | [163] `"SCHOOL ALL SUBJECTS","608","Bartow County","0195","Cass Middle School","ALL Subjects","TFS","TFS","10"` | 608/0195 all_subjects NULL / NULL / 10 / NULL | MATCH (see Judgment Call 2) |

2025 gold NULL counts equal the raw TFS counts: `num_tested` 2,762, `num_tests_taken` 2,762, `num_tests_3_or_higher` 4,006; rate 4,013 = 4,006 + the 7 rows whose t3 is published but tests are not.

### State subject pass-rate jumps (2024 → 2025), verified against bronze

| subject | 2024 bronze state row | 2025 bronze state row | gold rate 2024 → 2025 |
|---|---|---|---|
| Eng. Language & Comp | [8531 of 2024] `18657,18657,10227` | [8800] `"18555","18555","14159"` | 0.548159 → 0.763083 |
| Physics 1 | [8544 of 2024] `5484,5484,2390` | [8813] `"6008","6008","3596"` | 0.435813 → 0.598535 |
| Environmental Science | `9963,9963,5842` | [8802] `"10570","10570","7866"` | 0.586370 → 0.744182 |
| Psychology | `11227,11227,7228` | [8818] `"11067","11067","8429"` | 0.643805 → 0.761634 |
| Geography: Human | `11404,11404,7856` | [8805] `"12061","12061","9193"` | 0.688881 → 0.762209 |

All MATCH bronze. Test counts are stable, so this is not a row-mix artifact. The rise is broad: 97% of the 77 districts with an English Language rate in both years rose (median +22.4 points); Physics 1 94% of 16 (+15.5); Environmental Science 91% of 56 (+14.3); Psychology 85% of 46 (+11.5). A control subject moved the other way (Statistics: 25% of 40 districts rose, median −5.1). See Judgment Call 1.

## Validation Cross-Read

- `_validation.json`: **passed, 24 pass / 0 fail / 0 warning** (timestamp 2026-10-25T13:53:53Z, after manifest `generated_at` 13:52:49Z; transform mtime 13:44:24Z → FRESH). `contract_parquet_schema` (66 files), `contract_quality_sql` (14 checks), `grain_uniqueness`, `foreign_keys`, geography nulling ×3 all pass. `null_rate_spikes` pass. No `read_loss` section (0 events).
- Bronze freshness: `PASS: all 22 bronze file checksums match; no unanalyzed files`; 2025 SHA-256 `0b95f88c…6931` matches the bronze doc.
- `schema_hash` `99b14eb4841245881a8b45f0ee2c661900216655a6bb25f5c72e79a90e7563f3`, identical to the pre-refresh contract. `version: 1.0.0` unchanged. Correct: a new year is not a schema change and prose never bumps.
- **Contract diff vs pre-refresh snapshot** (the snapshot equals `HEAD`), all accounted for:
  1. Year-range prose 2024 → 2025 (purpose, summary, column descriptions/null_meanings, quality-check descriptions, "21 → 22 years").
  2. Publisher GOSA → GOEWS (expected): `source` "Governor's Office of Education and Workforce Strategy (GOEWS, formerly GOSA)", `source_url` `https://goews.georgia.gov/…`, tag, purpose wording. Matches `src/etl/education/gosa/__init__.py` and the bronze doc's provenance.
  3. Two prose corrections beyond year range, both verified above: `latin_vergil` is no longer called discontinued (it has rows every year 2011-2025), and the t3 suppression ratio is now "about 1.5 times" (measured 1.45-1.57).
  4. Data-derived fields: `value_coverage` (`last_year` 2025, row counts), `total_row_years` + `available_years` gain 2025, `example_queries` use 2025, `year_range` 2004-2025.
  No grain, column, enum, unit, key-metric, FK or quality-SQL change.
- **§4b masking audit:** the only mask is `_null_2005_misassigned_district_rollups` (unchanged): recorded in the manifest's `masked_values` (8 rows × 4 metrics, reason `2005_district_rollup_misassigned_at_source`, years [2005]); every metric `null_meaning` names it; range guards present (count ≥ 0, proportion [0,1]) plus `district_not_below_own_max_school`. 2025 adds no mask. PASS.
- **§15b coverage:** the authored checks (subject ≤ all_subjects, state ≥ max district, district ≥ max school, t3 ≤ tests, students ≤ tests with pinned exclusions, rate = ratio, rate co-null, legacy all_subjects only) cover the real invariants. All pass with 2025 included. No missing invariant.
- **v1 parity (5d), verbatim:**
  ```
  DIFFERS from v1
    v1:  364c6f9df3514dbd6f49ac7ce2c6107fd409c1bf2eb9f95a4971c79282bd0cd1
    now: 3fada97f1446a4e974eb8815143a43ac9ac4bf126273b4b83688b502787d006d
  ```
  Explained. (a) The 2026-09-03 review traced the v1 difference to two intentional v2 corrections: the 2005 §4b mask and the pinned 2008-2009 partial-count summation (v1 deduped those groups). (b) Executed: the current gold minus `year=2025` hashes to `e971776c1302d70dc0f396918ac2631f62d98ddcbe833c1ea29566c73c369176`, which equals both the pre-refresh snapshot and `approved_gold_sha256` in `topic-status.yaml` (approved 2026-06-24). So the only change since approval is the added 2025 partition. Approving the refresh will need a new baseline (expected).

## Cross-Era Consistency

- **Regression check 2004-2024 (vs `gold_before`):** per-year × detail-level row counts 0 deltas; natural-key sets identical (0 keys only in either side); 0 value diffs in each of the four metrics; sorted frames `equals` → True; partition hash identical. 2004-2024 gold is unchanged.
- **Era E boundary (2024 → 2025):** same 11 columns, sentinels, six `DETAIL_LVL_DESC` values and 41 labels. State `all_subjects` YoY: students ×1.053, tests ×1.062, t3 ×1.137, rate 0.689 → 0.737. These are in line with 2022-2024 (×1.09-1.25). No >10x jump and no one-year level shift that reverts, in any adjacent pair 2004-2025.
- **Cross-year NULL sweep (Risk 2):** no column is ~100% NULL in any year. 2025 NULL rates (31.3% / 31.3% / 45.4% / 45.5%) sit with 2023-2024 (32.2/32.2/50.5; 31.4/31.4/48.1). PASS.
- **Subject-rate discontinuities:** 2025's jumps (above) follow the same pattern already in approved gold for other subjects. 2024: U.S. History 0.507 → 0.741, Gov. & Pol. U.S. 0.534 → 0.762, European History 0.676 → 0.792. 2023: Chemistry 0.515 → 0.726, Economics: Macro 0.647 → 0.744, Economics: Micro 0.605 → 0.728. Data are faithful; see Judgment Call 1.

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| Silent column drops | PASS | `_require_columns` guards all Era E inputs; 2025 has the full set |
| Era routing | PASS | 2025 → `era_e` (manifest `files_processed`); `#RPT_NAME` assert and `DETAIL_LVL_DESC` ↔ sentinel cross-check ran without raising |
| Filter logic | PASS | 0 rows filtered in 2025; earlier drops unchanged and logged |
| Normalization map completeness | PASS | 41/41 2025 labels in `SUBJECT_MAP`; unmapped 0 |
| `strict=False` casts | PASS | 2025 non-numeric metric cells are exclusively `TFS`, so the casts null only suppression |
| Dedup keys + tie-break | PASS / N/A | no overlap years; 0 collisions in 2025 |
| Year extraction | PASS | `2024-25` → 2025 = filename year |
| Transform change since HEAD | PASS | `git diff` is prose/year-range only (docstrings, comments, contract strings); no logic change |
| §4b masks (5b) | PASS | single 2005 mask, recorded + documented + range-guarded |
| Served prose vs source | PASS (no contradiction) | refresh edits verified; a pre-existing dangling "see notes" is Judgment Call 3 |

## NEEDS_JUDGMENT

### Judgment Call 1: Subject pass rates are not comparable across College Board score-setting changes (2023-2025), and the contract does not say so
- **Severity if confirmed**: MEDIUM
- **Suspicion**: The key metric `tests_3_or_higher_rate` jumps 10-22 points for specific subjects in specific years while test counts hold steady. 2025: English Language 0.548 → 0.763, Physics 1 0.436 → 0.599, Environmental Science 0.586 → 0.744, Psychology 0.644 → 0.762, Human Geography 0.689 → 0.762. 2024: U.S. History, U.S. Government, European History. 2023: Chemistry, Macro/Microeconomics. The pattern fits College Board changing how it sets AP score cut-offs for those exams, not a change in Georgia students. Data Talk, the Data Explorer line chart and MCP would present these as real performance gains, and the overall `all_subjects` trend (0.646 → 0.689 → 0.737) is partly driven by them.
- **Evidence available**: Bronze state rows quoted above match gold exactly. The rise is broad across districts (English Language: 97% of 77 districts up, median +22.4 points), while Statistics moved down. College Board's 2025 scoring page appears to list national 3+ shares that moved the same way (English Language 55 → 74, Physics 1 47 → 66, Environmental Science 54 → 69, Psychology 62 → 72). My reading that those columns mean 2024 vs 2025 is an inference from the search snippet ([College Board: 2025 AP exams scoring standards](https://allaccess.collegeboard.org/2025-ap-exams-scoring-standards-and-security-new-digital-era); the [2025 score distributions PDF](https://apcentral.collegeboard.org/media/pdf/ap-score-distributions-by-subject-2025.pdf) gives English Language 3+ = 74.3%). Bronze doc ETL Consideration 20 already says the same.
- **Why uncertain**: Not a data defect: the values are GOSA's published counts. Whether to caveat, and which subject-years to name, is an editorial call. I have not verified College Board's documentation for the 2023 and 2024 subject list.
- **Location**: `transform.py` `_emit_contract_and_readme` → the `tests_3_or_higher_rate` column `description` (served by REST schema + MCP `describe_dataset` + Data Talk grounding)
- **If confirmed, suggested fix**: Append to the `tests_3_or_higher_rate` description (prose only; no `schema_hash` or version change), e.g.: "College Board changed how AP scores are set for several exams in recent years; the Georgia state rate jumps 10-22 points with stable test counts in 2023 (Chemistry, Macroeconomics, Microeconomics), 2024 (U.S. History, U.S. Government and Politics, European History) and 2025 (English Language, Environmental Science, Physics 1, Psychology, Human Geography). Compare a subject's rate across those years, and the all_subjects trend since 2023, with that in mind." Re-run the transform to re-emit the contract.

### Judgment Call 2: 2025 introduces rows whose qualifying count is published while students and tests are suppressed
- **Severity if confirmed**: LOW
- **Suspicion**: Seven 2025 `SCHOOL ALL SUBJECTS` rows, all middle schools, publish `NUMBER_TESTS_3_OR_HIGHER` (10-19) while `NUMBER_OF_STUDENTS_TESTED` and `NUMBER_TESTS_TAKEN` are `TFS`: 608:0195 Cass MS (10), 625:0311 Coastal MS (10), 633:0394 Hightower Trail MS (11), 667:0186 Pinckneyville MS (10), 667:0297 Hull MS (11), 667:1010 Bay Creek MS (15), 667:1210 Couch MS (19). Executed: 0 such rows in 2023 and 2024, and 0 gold rows with t3 non-null and tests NULL in any year 2004-2024. Gold carries them faithfully (t3 kept, tests and rate NULL).
- **Evidence available**: Bronze [163] `"SCHOOL ALL SUBJECTS","608","Bartow County","0195","Cass Middle School","ALL Subjects","TFS","TFS","10"`; the same schools' per-subject rows are all TFS. Bronze doc ETL 20 says t3 is "additionally TFS on 1,251 rows where the test count is published" but omits these 7 reverse rows (2,762 + 1,251 = 4,013 ≠ 4,006 t3 TFS). Side observation outside this topic: MCP `aggregate(agg='weighted_rate')` on a key metric's component pair sums each part over all rows (`src/mcp/tools.py` lines 1763-1771), unlike the `pooled_rates` path, which keeps only rows carrying both parts (1749-1761). A pooled school-level rate therefore mixes t3-only rows (86 tests here) and the far more common tests-only rows (1,193 tests for 2025 `all_subjects`, and present in every year 2011-2025). For 2025 school-level English Language: 0.747 unfiltered vs 0.795 both-parts vs 0.763 published state.
- **Why uncertain**: The rows are source-faithful and their effect on any total is tiny. The weighted-rate behavior is platform-wide, not this transform's, and the published district and state rows are the correct totals (MCP already prefers source-published aggregates).
- **Location**: `transform.py` `_emit_contract_and_readme` (`num_tests_3_or_higher` `null_meaning`); bronze doc ETL Consideration 20; `src/mcp/tools.py` `aggregate` (platform owner)
- **If confirmed, suggested fix**: Add to `num_tests_3_or_higher.null_meaning`: "In 2025, 7 middle-school all_subjects rows publish this count while num_tested and num_tests_taken are suppressed; pool rates only over rows that carry both counts, or use the published district/state rows." Correct the bronze doc sentence to mention the 7 rows. Separately consider whether the key-metric `weighted_rate` should apply the same `FILTER (WHERE num IS NOT NULL AND den IS NOT NULL)` the pooled-rates path uses.

### Judgment Call 3: Served `null_meaning` text says "see notes", but the notes are never served (pre-existing)
- **Severity if confirmed**: LOW
- **Suspicion**: All four metric `null_meaning` strings end "(misassigned at source — see notes)". The `notes=` list passed to `write_data_dictionary` is "Accepted for backward compatibility; unused" (`src/utils/metadata.py`), so the contract has no notes. Consumers cannot reach the 2005 misassignment proof, the five summed 2008-2009 duplicate groups, or the dropped-row explanations. Contract `limitations` is only the auto-derived "Suppressed cells are NULL…" line (executed: `grep -c "Five 2008-2009\|alphabetical-adjacency"` on the contract → 0).
- **Evidence available**: Contract lines 464-466, 484-486, 505-506, 533-534. The same dangling pattern exists in `contracts/education/graduation_rate_4_year_cohort.odcs.yaml`.
- **Why uncertain**: Not introduced by this refresh, and not a contradiction with bronze. Whether to serve those notes (the 2005 mask matters for anyone reading 2005 district rows) is a documentation choice.
- **Location**: `transform.py` `_emit_contract_and_readme` (`null_meaning` strings + `notes=`)
- **If confirmed, suggested fix**: Replace "see notes" with a self-contained clause, e.g. "(their published totals belong to other districts; sum the district's 2005 school rows instead)", and/or pass a `limitations=` override that keeps the derived sentence and adds the 2005 mask and 2008-2009 summation notes. Prose only; re-run the transform.

## Notes

- `schema_hash` 99b14eb4841245881a8b45f0ee2c661900216655a6bb25f5c72e79a90e7563f3; `version` 1.0.0; validation 24 pass / 0 fail / 0 warning; 14 contract quality checks pass.
- Gold total 114,643 rows (2025: 8,822); 2004-2024 partition hash e971776c… = approved baseline; full gold hash now 3fada97f….
- Risk hypotheses: 1 N/A (no demographic), 2 PASS (NULL sweep), 3 PASS (year cross-check), 4 PASS (feasibility screen), 5 N/A (no overlap), 6 N/A, 7 PASS (42/42 entries semantically correct, 41 present in 2025).
- 2025 small-district churn (bronze doc): new districts Early, Heard, Long, Montgomery and 7830210 Pataula; absent Bacon, Evans, Mitchell, Pulaski, Wheeler, Wilkinson. The absences are source coverage, not row loss (bronze = gold).
- Three 2025 state rows publish one more test than students (Economics: Micro 7,069/7,070, Gov. & Pol. U.S. 12,390/12,391, World History 19,265/19,266). Faithful and plausible.
- Cosmetic, not served: the bronze doc's Gold Schema Classification still names the derived rate `pct_tests_3_or_higher` and gives an illustrative subject code `eng_language_comp`; gold uses `tests_3_or_higher_rate` and `english_language_and_composition`. The contract `purpose` says "public high schools", but 2024 and 2025 also carry some middle-school rows (for example the 7 in Judgment Call 2). Neither contradicts the data.
- Scratch scripts used for this review are in the session scratchpad (not part of the repo).

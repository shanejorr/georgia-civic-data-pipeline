# Data Review: enrollment_by_grade

**Date**: 2026-11-10
**Reviewer**: Claude (automated data review)
**Status**: PASS

## Summary

This review covers the refresh that adds the FY2027 fall count (`Fiscal Year2027-1`, the October 6,
2026 count, platform `year = 2027`). Every one of the 38,430 new gold cells (15 state, 3,600
district, 34,815 school, all `enrollment_period = 'fall'`) matches an independent stdlib-csv parse
of the two new bronze files: 0 missing, 0 extra, 0 value mismatches. Every held year is unchanged.
All 51 parquet files for 2010-2026 are byte-identical to the pre-refresh copy, and that copy hashes
to `topic-status.yaml`'s `approved_gold_sha256` (`c7069fec…`), so the only gold change is the new
`year=2027` partition. v1 parity **DIFFERS**. That is expected: the v1 baseline is the old
spring-only `enrollment_march_grade` gold, and two refreshes have landed since. The fall-2027
state total of 1,672,651 is 2.47% below fall 2026, the largest fall-to-fall drop in the series.
I judge it a real publisher figure, not a defect. GaDOE's separately published October race x gender
file gives the same state total, the drop sits in schools that exist in both years (net entity churn
is +234 students), and every bronze invariant holds. No required fixes. The prior review's one
judgment call is closed: the `enrollment_period` recode is now recorded on the manifest.

## Manifest Verification

Preconditions:
- Freshness is OK. The transform mtime (`2026-11-11T02:48:15Z`) is earlier than the manifest
  `generated_at` (`2026-11-11T02:48:36Z`), which is earlier than the validation timestamp
  (`2026-11-11T02:48:38Z`).
- `_validation.json` shows `passed: true` (24 pass, 0 fail, 0 warning).
- The manifest has no `read_loss` section (0 events).
- `scripts/check_bronze_freshness.py education georgiainsights enrollment_by_grade` →
  `PASS: all 70 bronze file checksums match; no unanalyzed files`.
- The two FY2027-1 SHA-256s (`2b217092…`, `62adcb9e…`) match `bronze-data-structure.md` and
  `_provenance.md`.

| column | entries | bronze seen | unmapped | status |
|---|---|---|---|---|
| `grade_level` | 15 | 15 (14 stripped grade headers + literal `all`) | 0 | PASS |
| `enrollment_period` | 2 (`1` → `fall`, `3` → `spring`) | `1`, `3` | 0 | PASS |

**2a Completeness.** The bronze doc's "FY2027 fall files" section says the new headers are
byte-identical to every earlier file. I confirmed this: there is one distinct raw header line
across all 35 District files and one across all 35 School files. `files_processed` has 70
entries: 36 `era_1_single_layout_fte_fall_grade` and 34 `era_1_single_layout_fte_spring_grade`.
Among them are `FTE Enrollment by Grade Fiscal Year2027-1 District.csv` (241 rows) and
`…2027-1 School.csv` (2,562 rows). The era label changed from `era_1_2010_2026_…` to
`era_1_single_layout_…`. That is a manifest string only, and nothing tracked reads it (git grep:
only old review prose).

**2b Correctness. Every map entry was checked:**

| bronze → gold | correct? |
|---|---|
| `GRADE PK` → `pk` | yes, pre-kindergarten |
| `GRADE KK` → `k` | yes, GaDOE's kindergarten code |
| `GRADE 01` → `01` … `GRADE 12` → `12` (12 entries) | yes, each grade maps to its zero-padded code |
| `ALL` (bronze `Total` column) → `all` | yes. `Total` equals the row-wise sum of the 14 grades on every row of both FY2027-1 files (independent parse: 0 rows violate it) |
| cycle `1` → `fall` | yes. FY2027-1 preamble line 2 reads `FTE Enrollment by Grade Level(PK-12) - Fiscal Year 2027-1 Data Report`, and line 3 reads `" October 6, 2026 (FTE 2027-1)"`. October 6, 2026 is a Tuesday, the first Tuesday of October, like every earlier `-1` caption (e.g. `" October 7, 2025 (FTE 2026-1)"`) |
| cycle `3` → `spring` | yes (unchanged; no new `-3` file) |

**2c Contract cross-check.** `gold_values_produced` equals the contract enum for both columns.
`value_coverage` for `enrollment_period`:
- `fall`: `first_year 2010, last_year 2027, rows 677775` (= 639,345 before + 38,430 new).
- `spring`: `first_year 2010, last_year 2026, rows 639255` (unchanged). It correctly does not
  extend to 2027, and there is no `missing_years` hole.
- The two sum to 1,317,030 = `total_gold`.

Each `grade_level` value has 87,802 rows (= 85,240 + 2,562), and `total_row_years` now includes 2027.

**2d Unmapped.** 0 for both columns.

**2e Asian/PI conflation.** N/A: there is no demographic column (the validator reports "No
demographic column (skipped)").

**2f Mutual exclusivity.** N/A: there is no demographic column. `grade_level` uses one convention
(14 grades plus one `all` total).

**Row-count reconciliation, year 2027** (from the bronze files):

| year | period | district file rows (incl. state) + actual schools | expected gold (× 15) | gold rows | match |
|---|---|---|---|---|---|
| 2027 | fall | 241 + 2,321 | 38,430 | 38,430 (states 15, districts 3,600, schools 34,815) | OK |

Manifest year 2027:
- Bronze: 2,803 rows (241 + 2,562).
- Gold: 38,430 rows.
- `filtered_explicit`: 255 (240 `System Total` rows + 15 state-twin rows).
- Expansion factor: 13.71 (2026: 13.72).

Topic totals:
- `system_total_rows_dropped_redundant_with_district_file`: 7,430 (= 7,190 + 240).
- `duplicate_state_rows_…`: 525 (= 510 + 15).
- Total gold: 1,317,030 = 1,278,600 + 38,430. The actual parquet row count equals the manifest
  `total_gold`.

Held years 2010-2026: `row_counts.by_year`, `metric_stats` and every `files_processed` entry
(except the era label string) are identical to the pre-refresh manifest.

## Column Coverage

| bronze column / source | gold column | status |
|---|---|---|
| `System ID` | `district_code` | MAPPED. FY2027-1 district rows: 183 three-digit codes and 57 seven-digit codes in gold (2,745 / 15 and 855 / 15). The `" "` state sentinel becomes NULL. No other shapes and no duplicates |
| `' System Name'` | — | CORRECTLY EXCLUDED: a dimension attribute |
| `' SChool Name'` (`NNNN-Name`) | `school_code` | MAPPED via `^(\d{4})-`. All 2,321 FY2027-1 school rows conform, and every gold school code is 4 characters |
| `' Total'` | `grade_level='all'` / `num_students` | MAPPED |
| `Grade PK`, `Grade KK`, `Grade 01`..`Grade 12` | `grade_level` / `num_students` | MAPPED (unpivot) |
| filename `Fiscal Year2027` (cross-checked against the preamble) | `year` = 2027 | MAPPED |
| filename suffix `-1` (cross-checked against the preamble) | `enrollment_period = 'fall'` | MAPPED |
| School-file `' System Total'` rows | — | CORRECTLY EXCLUDED. The 240 FY2027-1 rows have exactly the District-file id set and equal their District-file rows on all 15 counts (independent check: 0 mismatches) |
| School-file `State-Wide Total` twin | — | CORRECTLY EXCLUDED: equal to the District-file state row on all 15 counts |

No gold column lacks a bronze source. The `transform.py` diff against HEAD is prose only: the
docstring, comments, "68 files" → "70 files", the contract purpose / summary / `year`
description, and the era label. No logic line changed.

**Contract prose fidelity.** I found no contradiction with `bronze-data-structure.md`. I checked
the changed served text:
- purpose: "The fall counts span fiscal years 2010-2027 and the spring counts 2010-2026, so 2027
  has fall rows only until GaDOE publishes the March 2027 count"
- summary: "fall 2010-2027, spring 2010-2026"
- `year`: "Both the fall (October) and spring (March) snapshots are present for every year
  2010-2026; 2027 has the fall snapshot only"

All three agree with the file inventory, the bronze doc ("fiscal year 2027 has the fall half
only") and `value_coverage`. The unchanged text still holds for the new files:
- `enrollment_period`: "first Tuesday of October" (October 6, 2026).
- No suppression: every FY2027-1 count cell parses as a non-negative integer, with 0 nulls.
- The state schools are together under `799` in years other than 2011-2019: gold 2027 has `799`
  with schools 1893/1894/1895 (420 students) and no `799189x` codes.
- `zero_is_real: true`.
- The derived `example_queries` now use 2027, and district `601` has 2027 rows.

## Value-Level Spot Checks

**Full-population check first.** I parsed `FTE Enrollment by Grade Fiscal Year2027-1
District.csv` and `…School.csv` independently with Python's `csv` module, not the transform's
reader. That built 38,430 expected cells. Joined to gold `year=2027` on (`district_code`,
`school_code`, `grade_level`): **only in bronze 0, only in gold 0, value mismatches 0.** Gold 2027
holds `enrollment_period = 'fall'` only.

In the bronze lines quoted below, the column order after `Total` is PK, KK, 01 … 12. Gold values
are listed in the order all, pk, k, 01 … 12.

**4a Extreme rows (fall 2027)**

1. **Global max (state).** District file last line:
   ` ,State-Wide Total,1672651,48289,108975,115995,118526,120546,124689,128654,125660,127748,128394,140511,134003,125911,124750`
   → gold (district and school NULL):
   `[1672651, 48289, 108975, 115995, 118526, 120546, 124689, 128654, 125660, 127748, 128394, 140511, 134003, 125911, 124750]`.
   **MATCH** (15/15). This equals the manifest 2027 `max_val` of 1,672,651.
2. **District max (Gwinnett).**
   `667,Gwinnett County,173757,1862,10228,11405,11819,12232,13057,13340,13521,13794,14009,14651,14984,14417,14438`
   → gold `[173757, 1862, 10228, 11405, 11819, 12232, 13057, 13340, 13521, 13794, 14009, 14651, 14984, 14417, 14438]`.
   **MATCH**. Its 142 school rows sum to the district row on all 15 cells (0 differing cells), and
   the largest school `all` is 3,739.
3. **School max.**
   `"7820120","State Specialty Schools I- Georgia Cyber Academy (Virtual)","0120-Georgia Cyber Academy (Virtual)","9360","0","323","430","452","535","604","733","871","1001","1145","1138","844","631","653"`
   → gold 7820120/0120
   `[9360, 0, 323, 430, 452, 535, 604, 733, 871, 1001, 1145, 1138, 844, 631, 653]`. **MATCH**.
   This row also carries the largest single-grade school cell (grade 08, 1,145).
4. **School min (all).**
   `"646","Dooly County","0205-Dooly County Prep Academy","3","0","0","0","0","0","0","0","1","0","0","0","0","1","1"`
   → gold 646/0205 `[3, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 1]`. **MATCH**. The two other
   3-student rows (891/1998, 891/4199, Department of Juvenile Justice sites) are also in gold at 3.
5. **District min (all), a new state charter.**
   `7820621,State Specialty Schools I- Southern Rivers Completion High School,13,0,0,0,0,0,0,0,0,0,0,3,7,1,2`
   (School file line 2406 is the same row under `0621-…`)
   → gold district 7820621 and school 7820621/0621 are both
   `[13, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3, 7, 1, 2]`. **MATCH**.
6. **Global min (0).** There are 20,278 zero cells in 2027. None is at state level and no `all`
   row is 0, so every zero is a grade an entity does not serve (row 4 above shows them).

**4b Ordinary traces (fall 2027)**

- **District 601 (Appling County).**
  `601,Appling County,3238,214,233,236,232,226,230,250,239,207,246,269,218,194,244`
  → gold `[3238, 214, 233, 236, 232, 226, 230, 250, 239, 207, 246, 269, 218, 194, 244]`. **MATCH**.
  School: `"601","Appling County","0103-Appling County High School","925","0",…,"0","269","218","194","244"`
  → gold 601/0103 `[925, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 269, 218, 194, 244]`. **MATCH**.
- **New commission charter 7830653.**
  `7830653,State Specialty Schools II- Academy for Innovation in Medicine School,143,0,0,0,0,0,0,0,60,0,0,83,0,0,0`
  → gold `[143, 0, 0, 0, 0, 0, 0, 0, 60, 0, 0, 83, 0, 0, 0]`. **MATCH**.
- **New school, 605/0304.**
  `"605","Baldwin County","0304-Baldwin Success Academy School","87","0","1","2","3","4","1","1","5","1","24","22","11","8","4"`
  → gold `[87, 0, 1, 2, 3, 4, 1, 1, 5, 1, 24, 22, 11, 8, 4]`. **MATCH**.
- **New school, 789/0199.**
  `"789","Thomasville City","0199-Georgia Digital School at Thomasville City","156","0","0","0","0","0","0","0","26","23","24","22","20","27","14"`
  → gold `[156, 0, 0, 0, 0, 0, 0, 0, 26, 23, 24, 22, 20, 27, 14]`. **MATCH**.
- **The largest single change, Jenkins County (682).**
  - FY2026-1: `682,Jenkins County,2789,64,174,…` and its school
    `"0202-Virtual Preparatory Academy of GA @ Jenkins","1637",…`.
  - FY2027-1: `682,Jenkins County,1120,60,80,96,78,96,80,89,86,85,80,74,86,73,57`, with no 0202 row.
  - Gold 682 for 2026 is 2,789 and for 2027 is
    `[1120, 60, 80, 96, 78, 96, 80, 89, 86, 85, 80, 74, 86, 73, 57]`. **MATCH**. The drop is the
    virtual school's closure, as the bronze doc says.

**Entity changes against fall 2026 (gold).** These match the bronze doc exactly:
- Districts: 237 → 240. Four are new (`7820621`, `7830653`, `7830654`, `7830655`) and one is gone
  (`7830645`).
- Schools: 18 keys are new (5,749 students) and 13 are gone (5,515 students in fall 2026).

**FK coverage.** In 2027 there are 240 district codes and 2,321 school keys, with 0 unresolved
against the rebuilt dimensions. The validator reports that all 258 district and 2,728 school keys
resolve across all years. The seven keys that were missing before the rebuild are now in the dims:
`7820621` (`state_charter`), 605/0304, 625/0521, 631/0386, 774/0413, 7820621/0621 and 789/0199.

**Earlier years.** I did not re-trace them cell by cell. Their 51 parquet files are byte-identical
to the pre-refresh copy, which equals the approved baseline. The 2026-09-03 and 2026-10-25 reviews
traced those years to bronze.

**4c Sentinel year-attribution (Risk 3).** The only year parsing is the filename
(`Fiscal Year(\d{4})-([13])`), cross-checked against the preamble title. The caption date is never
parsed. `Fiscal Year2027-1` (caption October 6, 2026) → gold `year = 2027`. That is the school year
ending in 2027, the education ending-year convention, matching `Fiscal Year2026-1` (October 7,
2025) → 2026. **PASS.**

**4d Aggregate reconciliation (Risk 4).** The aggregates come from bronze. On the independent
FY2027-1 parse:
- The state row equals the sum of the 240 district rows on all 15 counts.
- Every district's school rows sum to its District-file row on all 15 counts (0 mismatching
  districts).
- Gwinnett re-checked on gold: 0 differing cells.

There is no derived aggregation and no `.mean()`. The contract checks
`state_equals_sum_of_districts` and `schools_sum_to_district` pass on the whole table. **PASS.**

**4e Dedup tie-break (Risk 5).** N/A for eras: there is one layout and no era-overlap years. Only
the state twins dedup. FY2027-1 District ` ,State-Wide Total,1672651,48289,…,124750` and School
`" ","State-Wide Total","  ","1672651","48289",…,"124750"` are equal on all 15 counts, and gold
keeps 15 fall-2027 state rows. **PASS.**

**4f Suppression semantics.** There are no markers: every FY2027-1 count cell parsed as an
integer and none is negative. The gold `num_students` null count for 2027 is 0. There is no
suppressed cell to trace. **PASS.**

## Validation Cross-Read

- **`_validation.json`** (2026-11-11T02:48:38Z): **passed, 24 pass / 0 fail / 0 warning.**
  - `contract_parquet_schema`: all 54 parquet files match.
  - `contract_quality_sql`: all 11 checks pass.
  - `grain_uniqueness`: `year, district_code, school_code, enrollment_period, grade_level`.
  - `foreign_keys`: 258 district and 2,728 school keys resolve.
  - `geography_nulling` (× 3), `null_rate_spikes` and `no_suppression_markers` all pass.
- **Contract version and `schema_hash`.** I diffed the contract against the pre-refresh copy.
  Changed:
  - the purpose and summary sentences, the `year` description, and "68" → "70 files" in a check
    description
  - the data-derived `value_coverage` (fall `last_year` 2026 → 2027 and row counts),
    `total_row_years`, `available_years`, `year_range` and `example_queries`

  `version: 1.1.0` and `schema_hash`
  `78fcbea4c8f1e76a69318a2e5fa50e3cfbecd810b2122e50c025fe4a36f267fe` are unchanged. That is
  correct: a new year adds rows, not columns or enum values.
- **Served defaults with a fall-only latest year.** Built from the current registry, MCP
  `recommended_query` gives `filters {grade_level: ['all']}` and a required `enrollment_period`
  choice with `suggested_default: 'fall'`. This holds for target years None (latest = 2027), 2026
  and 2027, because the `fall` coverage runs 2010-2027. A default query for the latest year
  therefore returns data. A spring query for 2027 returns empty, as the contract says.
- **§4b masking audit.** There are no `_null_*` helpers or mask calls, and the manifest has no
  `masked_values` section. `unit: count` gives the `>= 0` check. **PASS.**
- **§15b coverage judgment.** These authored checks still cover every cross-row invariant:
  - `all_equals_sum_of_grades`
  - `entity_grade_block_complete`
  - `state_equals_sum_of_districts`
  - `schools_sum_to_district`
  - `num_students_never_null`
  - `enrollment_period_never_null`
  - `both_periods_present`

  All are grouped by `enrollment_period`, so the fall-2027 block is checked on its own.
  `both_periods_present` is table-wide, so a fall-only latest year correctly does not trip it, and
  a per-year version would wrongly fail 2027. No invariant is missing. **PASS.**
- **v1 parity (5d), output verbatim:**
  ```
  entry present: True
  DIFFERS from v1
    v1:  efb10f3e085c15d940c694b1fe1ceb0d3920deff5989854e28bdc9a36f75441c
    now: 0ff35052783342e099d43d52af05c464e53380f97f37e3f9d77cd08eeb2427f6
  ```
  **Explained.** The v1 baseline is the v1 `enrollment_march_grade` topic's spring-only gold, with
  metric `student_count`. This topic merged the October and March families under `num_students`
  with `enrollment_period` (established by the 2026-09-03 review), and the FY2026-3 refresh then
  added spring 2026. For this refresh, the pre-refresh copy hashes to `c7069fec…`, which is exactly
  `topic-status.yaml`'s `approved_gold_sha256` (approved 2026-10-29). The current gold differs from
  it only by the three new `year=2027` files (`ec155f10…` districts, `991e5ea9…` schools,
  `d10def61…` states).

## Cross-Era Consistency

- **Regression against the pre-refresh copy.** 51 of 51 parquet files are byte-identical
  (2010-2026, all three detail levels). The only new files are the three in `year=2027`. The held
  years' manifest entries are identical except the era label string.
- **Overlap years:** none. There is one layout, and periods are keys, not eras.
- **Cross-year NULL sweep (3c):** no flags. `enrollment_period`, `grade_level` and `num_students`
  are never NULL in any year.
- **Year-over-year continuity (3d), state `all`, fall:** no adjacent pair moves by more than 2.5%,
  and there is no >10x jump and no shift that reverts. Fall:

  | | 2024 | 2025 | 2026 | 2027 |
  |---|---|---|---|---|
  | fall state total | 1,749,623 | 1,744,541 | 1,715,031 | 1,672,651 |
  | change from prior year | -0.07% | -0.29% | -1.69% | -2.47% |

  Spring 2026 was -1.99% from spring 2025. The 2027 drop continues a decline that has sped up
  since 2025, and it is the largest fall drop in the series (2021 was -2.24%). Spring 2026 →
  fall 2027 is -1.73%, against -1.24% for spring 2025 → fall 2026.
- **Plausibility of the fall-2027 drop.** I assessed it. Conclusion: a publisher figure, not a
  defect, and nothing to fix. The evidence:
  1. **Independent corroboration.** GaDOE's separately published October race x gender file
     (`enrollment_october_gender_race_ethnicity` gold, refreshed in this branch) gives the same
     state total for 2027, 1,672,651, and for 2026, 1,715,031. Its district sums are lower only
     because that topic suppresses small cells (1,457 NULL district cells in 2027).
  2. **No coverage loss.** Entity churn is net +234 students (18 new school keys, 5,749 students;
     13 gone, 5,515 students). Schools present in both years fall 2.49% (-42,614). 182 of 236
     continuing districts fall.
  3. **The drop is spread out.**
     - Every grade falls except grade 5 (+1.38%).
     - Grade 5's rise is a large cohort moving up: fall-2026 grade 4 was 129,379, and fall-2027
       grade 5 is 128,654.
     - Cohort retention (grade g in 2027 over grade g-1 in 2026) is 0.3-0.8 points lower than a
       year earlier in every grade 1-8.
     - Kindergarten is -4.96% (108,975, a smaller entering class).
  4. **The data structure is intact.** Every bronze invariant holds (`Total` equals the sum of
     grades, the state equals the sum of districts, the schools sum to their district, the twins
     are equal). The headers and preamble are unchanged, and raw lines equal parsed rows.

  A sharp loss in one place has an entity cause: Jenkins County -1,669, from closing its virtual
  school (about 4% of the state drop).
- **State-school boundary.** In 2027 the state schools report under `799` with schools
  1893/1894/1895, matching 2020-2026.
- **Reused school codes in 2027.** Two codes not in fall 2026 were used by earlier schools in this
  topic. This is a dimension matter, and the fact values are correct:
  - **676/0116**: `0116-Houston County WIN Academy` in 2015-2020; bronze 2027 has
    `"676","Houston County","0116-Houston Connect","772",…`. Under the dimension's latest-name
    rule, joined output now labels the 2015-2020 rows "Houston Connect", with "Houston County Win
    Academy" kept in `former_names`.
  - **727/0295**: Eastanollee Elementary in 2010-2015, back in 2027 with 422 students.

  Both rows are verbatim from bronze. A series for either code jumps across the gap. The project
  convention covers this case ("an earlier name published under the code").

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| Silent column drops | PASS | Only `System Name` and the school-name suffix are dropped (both dimension attributes). The required-column guard is unchanged. |
| Era routing correctness | PASS | Single layout. 36 fall and 34 spring files were processed, and FY2027-1 was routed to `era_1_single_layout_fte_fall_grade`. |
| Filter logic logged + justified | PASS | The 240 + 15 new filtered rows are recorded under the existing reasons, and both were verified equal to the kept rows. |
| Normalization map completeness | PASS | 15/15 grade labels and 2/2 cycle suffixes are mapped, with `unmapped_count` 0. |
| `strict=False` casts | PASS | Guarded by `validate_output(required_non_null=[… "num_students"])` and `num_students_never_null`. FY2027-1 has 0 non-numeric cells. |
| Dedup keys + tie-break | PASS | Keys include `enrollment_period`, and the state twins are proven equal before dedup. |
| Year extraction | PASS | The filename year and cycle are cross-checked against the preamble. FY2027-1 → 2027 / `fall`. |
| §4b masks (Step 5b) | PASS | None exist or are needed. |
| Contract version / schema_hash | PASS | 1.1.0 and the hash are unchanged, which is correct for a change that only adds rows. |
| Manifest completeness | PASS | `enrollment_period` is now on `categorical_mappings` (closes the 2026-10-25 review's Judgment Call 1). |

## Notes

- Contract `schema_hash` is `78fcbea4c8f1e76a69318a2e5fa50e3cfbecd810b2122e50c025fe4a36f267fe` and
  the version is 1.1.0 (both unchanged). Validation: 24 pass / 0 fail / 0 warning.
- Manifest: 70 files, 95,267 bronze rows → 1,317,030 gold rows. The `read_loss` and
  `masked_values` sections are absent (zero events). `filtered_explicit` is 7,955.
- **Re-approval.** The gold hash now differs from `topic-status.yaml`'s `c7069fec…`, which is
  expected. `check_approved_topics.py` will report drift until `/approve-topic` captures the new
  baseline.
- **Search index (operational, not a data issue).** `tests/test_search_aliases.py::
  test_locked_index_matches_the_served_contracts` currently fails ("the served contracts' search
  text changed since the embedding index was built"). This topic's summary, description and year
  range are part of its search chunks. So is the sibling October race/gender contract, which this
  branch also changed. After approval, run `uv run python scripts/build_search_index.py --publish`
  and commit `src/search/index.lock.json` (root `CLAUDE.md`, approval step 4).
- **Optional wording (not a contradiction).** The `enrollment_period` description says "Both
  snapshots exist for nearly every entity". That is still true over the table, but no 2027 entity
  has a spring row yet. The purpose and `year` description already say 2027 is fall-only, so
  nothing is required. Scoping the sentence to "in 2010-2026" would remove any doubt.
- **Bronze doc nit (not served).** The "FY2027 fall files" section of `bronze-data-structure.md`
  says seven keys are missing from the dimensions and the FK check "fails on them until the
  dimensions are rebuilt". That was true when it was written. The dimensions have since been
  rebuilt and the check passes.
- **Pre-existing, not part of this refresh.** For 2024 and 2025, this topic's fall state totals
  differ from the October race x gender topic's by 78 and 121 students. For 2026 and 2027 they
  agree exactly. Not assessed further.
- **Dimension context, not this topic.** The 2027 newcomers carry `active = false` in the
  dimensions, because the NCES SY 2025-26 snapshot predates them. FK resolution is unaffected.
- Scratch scripts are in
  `<scratchpad>/`:
  `rv_ebg_2027.py` (independent bronze parse, invariants, full join, extremes) and
  `rv_before.txt` / `rv_after.txt` (parquet hashes before and after).

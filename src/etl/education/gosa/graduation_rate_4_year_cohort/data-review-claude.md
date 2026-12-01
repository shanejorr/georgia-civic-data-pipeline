# Data Review: graduation_rate_4_year_cohort

**Date**: 2026-10-24
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Refresh review (adds 2025 = school year 2024-25; the 2023-24 bronze file was
replaced with the publisher's revised copy). **The gold data is correct.** An
independent stdlib-`csv` re-derivation of all 12,494 rows of the 2025 file and all
13,256 rows of the revised 2024 file matches gold exactly: zero key differences and
zero value mismatches on all three metrics. All 63 parquet files for 2004-2024 are
**byte-identical** to the pre-refresh snapshot, and that snapshot hashes to the
approved baseline in `topic-status.yaml` (`7f9b45af…`). The 2025-specific claims all
hold: there are no 782/783 parent-coded rows; `english_learners` is absent; 7820620
has school rows only; the three low-rate charters are as published. v1 parity:
**DIFFERS**, fully explained. The approved baseline already differed from v1 (the
2026-06-24 column rename, value-identical), and the only change since that baseline
is the 3 new `year=2025` files.

There are three required fixes, all contract text (no gold change). (1) MEDIUM,
carried over and still open from the 2026-09-03 review: `null_semantics.zero_is_real:
true` is wrong for 2004-2009. (2) LOW: the `district_code` description understates
when code 799 rows exist and when school rows lack a district row. (3) LOW: the
low-rate charter range omits Mountain Education's 2010 row.

## Manifest Verification

### Categorical map summary

| column | map entries | bronze values seen | gold values produced | unmapped | status |
|---|---|---|---|---|---|
| `demographic` | 23 | 26 raw labels (same set as pre-refresh) | 18 | 0 | PASS |
| `detail_level` | 3 | 3 (`District`/`School`/`State`) | 3 | 0 | PASS (dropped at export) |

The `categorical_mappings` block is identical to the pre-refresh manifest. The 2025
file has no label that is new to this file (bronze doc: "17 (no value new to this
file; one value dropped)"). Executed: the raw labels of the 2025 file are exactly the
17 below, and every one landed on the expected gold key (the independent
re-derivation's label table reproduced gold row for row).

### 2b: every `demographic` map entry, checked for meaning

| bronze key (upper) | gold | correct? |
|---|---|---|
| ALL STUDENTS | all | yes (total row) |
| ASIAN/PACIFIC ISLANDER | asian_pacific_islander | yes (explicit combined bucket; the 2004-2010 bare "Asian" is relabeled into it in the triplet maps, proven by the 2e math test) |
| BLACK | black | yes |
| HISPANIC | hispanic | yes |
| WHITE | white | yes |
| MULTIRACIAL | multiracial | yes (wide era) |
| MULTI-RACIAL | multiracial | yes (tidy era) |
| NATIVE AMER/ALASKAN NATIVE | native_american | yes (wide era) |
| AMERICAN INDIAN/ALASKAN | native_american | yes (tidy era) |
| MALE | male | yes |
| FEMALE | female | yes |
| ECONOMICALLY DISADVANTAGED | economically_disadvantaged | yes |
| NOT ECONOMICALLY DISADV | not_economically_disadvantaged | yes (wide_v1 truncation) |
| NOT ECONOMICALLY DISADVANTAGED | not_economically_disadvantaged | yes |
| STUDENTS WITH DISABILITIES | students_with_disabilities | yes |
| STUDENTS WITH DISABILITY | students_with_disabilities | yes (tidy era) |
| STUDENTS WITHOUT DISABILITIES | students_without_disabilities | yes (wide; v2 suffix `RL` = regular learners) |
| STUDENTS WITHOUT DISABILITY | students_without_disabilities | yes (tidy era) |
| LIMITED ENGLISH PROFICIENT | english_learners | yes |
| MIGRANT | migrant | yes |
| HOMELESS | homeless | yes |
| FOSTER | foster_care | yes |
| ACTIVE DUTY | active_duty | yes (military-connected students) |

The 2025 file uses 17 labels, each with its row count: `ALL Students` 758, `Active
Duty` 702, `American Indian/Alaskan` 758, `Asian/Pacific Islander` 758, `Black` 758,
`Economically Disadvantaged` 758, `Female` 702, `Foster` 758, `Hispanic` 758,
`Homeless` 702, `Male` 702, `Migrant` 702, `Multi-Racial` 758, `Not Economically
Disadvantaged` 702, `Students With Disability` 758, `Students Without Disability`
702, `White` 758. These counts match the bronze doc exactly. The wide-era
pre-normalization maps (`WIDE_V1_DEMO_TRIPLETS`, `WIDE_V2_DEMO_SUFFIXES`) are
unchanged from the reviewed transform. Their output for 2004-2010 is byte-identical
to the approved snapshot, and the four state partition quality checks (race, gender,
disability, economic) would catch an inverted `RL`/`S` or `_ed`/`_ned` suffix.
**2c**: the 18 values in `gold_values_produced` equal the contract `enum` (18). PASS.
**2d**: `unmapped_count = 0` for both columns. PASS.

### 2e: Asian / Pacific Islander (Risk 1)

The skill's math test (executed): `Race buckets present: ['asian_pacific_islander',
'black', 'hispanic', 'multiracial', 'native_american', 'white']` →
`num_graduates: year=2025 total=123911 race_sum=123911 ratio=1.0000 -> CONFLATED`.
Gold already uses the combined key, built from bronze's explicit label (2025 state
line 12482: `"Grad Rate -Asian/Pacific Islander","6656","95.36","6980"`), and no
Pacific Islander label appears in any era. The ratio of 1.0000 is therefore
**positive evidence for the combined convention**: **PASS**. The 2025 state cohort
sums are exact too (race S 142,070 = all S 142,070).

### 2f: Mutual exclusivity (Risk 6)

Gold has `asian_pacific_islander` only (no `asian`/`pacific_islander`), so there is
one convention. **PASS.**

### 3a/3b: Row-count reconciliation

| year | bronze | gold | explicit filters | note |
|---|---|---|---|---|
| 2004 | 2,271 | 33,300 | 751 | (2,271 − 1 malformed) × 15 − 750 twin rows |
| 2005-2008 | 522 / 530 / 535 / 550 | ×15 exactly | 0 | wide unpivot |
| 2009 | 561 | 8,385 | 30 | 561 × 15 − 30 (2 twins × 15) |
| 2010 | 576 | 8,640 | 0 | ×15 |
| 2011-2024 | 9,675 … 13,256 | = bronze | 0 | tidy, 1:1 |
| **2025** | **12,494** | **12,494** | **0** | tidy, 1:1 (8,758 school / 3,719 district / 17 state) |

Gold parquet total = 254,533 = manifest `total_gold`, which is 242,039 pre-refresh
rows + 12,494 for 2025. Per-year bronze/gold/filtered counts for 2004-2024 are
identical to the pre-refresh manifest. The only `files_processed` change is the era
label `tidy_2023_2024` → `tidy_2023_2025` on the 2023/2024 entries. No `read_loss`,
`masked_values`, or `reclassified` section exists, which means zero events. 2025
non-null counts match the bronze numeric cells exactly: num_graduates 6,295 =
`PROGRAM_TOTAL` numeric n 6,295; num_cohort 6,573 = `TOTAL_COUNT` numeric n 6,573;
graduation_rate 6,295. No cell was lost to the `strict=False` casts.

## Column Coverage

| bronze column (Era 6, 2023-2025) | gold column | status |
|---|---|---|
| `#RPT_NAME` | — | CORRECTLY EXCLUDED (constant `Graduation Rate`, guarded by `_validate_era6_constants`) |
| `LONG_SCHOOL_YEAR` | `year` | MAPPED (`2024-25` → 2025, cross-checked with filename) |
| `DETAIL_LVL_DESC` | (`detail_level`, then the file split) | MAPPED |
| `SCHOOL_DSTRCT_CD` | `district_code` | MAPPED (`ALL` → NULL; 3- and 7-digit codes pass `zfill(3)` unchanged) |
| `SCHOOL_DSTRCT_NM` / `INSTN_NAME` / `GRADES_SERVED_DESC` | — | CORRECTLY EXCLUDED (dimension attributes) |
| `INSTN_NUMBER` | `school_code` | MAPPED (`ALL` → NULL; 4 characters) |
| `LABEL_LVL_1_DESC` | `demographic` | MAPPED |
| `PROGRAM_TOTAL` | `num_graduates` | MAPPED |
| `TOTAL_COUNT` | `num_cohort` | MAPPED |
| `PROGRAM_PERCENT` | `graduation_rate` | MAPPED (÷100) |

The 2025 file has the same 12 columns as 2023-2024 (manifest `bronze_columns`), so
the column map for earlier eras is unchanged. No gold column lacks a bronze source.
The `schema_hash` is unchanged (`d58fde77…`), so there is no new column or enum value
and no version bump is needed.

**Contract prose audit (contradictions only).** I checked the year range
(2004-2025), the suppression markers by era, the 0-1 scale, the combined race
convention, the 15/18/17 subgroup sets, and the partial-suppression counts
(369/339/278; 295/74, 271/68, 213/65). All agree with the bronze doc and with gold
(2025 executed: `partial suppression rows: 278 {'districts': 65, 'schools': 213}`).
One served assertion is refuted by the bronze doc: `null_semantics.zero_is_real:
true` (Fix 1). Two descriptions are incomplete against gold (Fixes 2 and 3).

## Value-Level Spot Checks

### Exhaustive 2025 reconciliation (all rows, all metrics)

The script parses the 2025 CSV with Python's stdlib `csv` module (not the project
reader), maps the 17 labels by hand, and treats `TFS` as NULL, rates ÷100. Executed:

```
bronze rows: 12494
gold rows: 12494 by lvl: {'schools': 8758, 'states': 17, 'districts': 3719}
gold year values: [2025]
expected-not-in-gold: 0 gold-not-expected: 0
num_graduates mismatches: 0
num_cohort mismatches: 0
graduation_rate mismatches: 0
dup gold keys: 0
```

The same script run on the **revised 2024 file** gives the same result: 13,256
bronze = 13,256 gold, 0 anti-join rows, and 0 mismatches on every metric. This also
independently confirms the bronze doc's claim that the revision changed only
`GRADES_SERVED_DESC`.

### 4a: Extreme-row traces (2025)

| metric / extreme | bronze (2025 file, line) | gold | verdict |
|---|---|---|---|
| num_graduates & num_cohort max (state all) | l.12479 `"State","ALL",…,"Grad Rate -ALL Students","123911","87.22","142070"` | 123911 / 142070 / 0.8722 | MATCH |
| graduation_rate min (file min 6.28%) | l.2944 `"District","7820108",…,"Grad Rate -Hispanic","14","6.28","223"` and l.11886 (school 0108, same values) | district + school rows 14 / 223 / 0.0628 | MATCH |
| graduation_rate max / num_graduates min (10) | l.14 `"District","601","Appling County",…,"Grad Rate -Multi-Racial","10","100","10"` | 10 / 10 / 1.0 | MATCH |
| num_cohort min (10), partial suppression | l.801 `"District","648","Douglas County",…,"Grad Rate -Foster","TFS","TFS","10"` | NULL / 10 / NULL | MATCH |

### 4b: Ordinary traces

- **2025** Henry County 675 all-students (bronze doc sample: `3773  89.77  4203`) → gold 3773 / 4203 / 0.8977. Appling 601 all (bronze l.2 `"235","99.16","237"`) → 235 / 237 / 0.9916. Discovery Regional 7820620/0620 all (l.11990 `"20","28.57","70"`) → 20 / 70 / 0.2857. State Foster (l.12486 `"221","50.11","441"`) → 221 / 441 / 0.5011. All MATCH.
- **Earlier eras** (confirmation only; their gold is byte-identical to the approved snapshot, which the 2026-09-03 review traced exhaustively). 2005 wide_v1 (an XLS file named .csv) `601:ALL` Black `56.9 / 37 / 65` → 37 / 65 / 0.569. 2010 wide_v2 state `GradRate_P_mig 65.5, N 110, S 110` → 110 / 110 / 0.655 (the documented defect, preserved); `PRL 84.7, NRL 86689, SRL 102386` → students_without_disabilities 86689 / 102386 / 0.847. 2014 Era 4, 601 all `206, 82.4` (no TOTAL_COUNT) → 206 / NULL / 0.824. 2020, 601 Black `32, 84.21, 38` → 32 / 38 / 0.8421. All MATCH.

### 2025 known-issue checks (requested)

- **782/783 parent codes.** Raw grep of the 2025 file for a 3-digit `782`/`783` district code returns `0` lines. The re-derivation printed `782/783 parent-coded rows in bronze: 0`; `782/783 in gold 2025: 0`. The three charters the 2025 HOPE file mis-keyed are under their own codes with district and school rows: `7820108 {'schools': 17, 'districts': 17}`, `7830103 {'districts': 17, 'schools': 17}`, `7830210 {'districts': 17, 'schools': 17}` (bronze names e.g. `"7820108","State Charter Schools- Mountain Education Center School"`). The quality check `no_rows_keyed_under_charter_parent_codes` passes over all 22 years. **No re-keying is needed. PASS.**
- **english_learners absent in 2025.** `grep -c 'Limited English'` on the 2025 file returns `0`. The file has no new label, so the subgroup was dropped, not renamed. Gold 2025 has 0 `english_learners` rows. Contract `value_coverage`: `english_learners first_year 2004, last_year 2024, missing_years [2021]`. The quality check `english_learners_absent_2021_2025` passes. The `demographic` description and the check's prose ("absent in 2021 and 2025") are accurate. **PASS.**
- **7820620 has no district row.** `grep -c '"7820620"'` returns `17` lines, all `"School"` (l.11990-12006). Gold: `7820620 gold rows by lvl: {'schools': 17}`, and `school districts with no district row: ['7820620']` for 2025. Nothing was synthesized. **PASS.** One context note feeds Fix 2: the pattern is not new to this topic. Gold also has school rows without a district row in 2013 (7830110), 2014 (630, 7820212, 7830110, 7830210, 7830310) and 2018 (7820618), all source-published. Example: 2014 bronze `"2013-14","School","630","Clay County","0114",…` (3 rows), with no `"District","630"` row. The bronze doc's "(new pattern)" label is accurate only relative to 2024. On the "state charter" label: bronze names 7820620's district `"State Specialty Schools I- Discovery Regional High School"`. That prefix is the NCES spelling for the 782 family (NCES CCD names 7820108 `State Specialty Schools I- Mountain Education High School`), and the districts dimension types it `state_charter`. The label is correct.
- **Low-rate state-charter alternative schools.** All-students rates per year (gold = bronze):
  - 7820108: 2011 0.2479 (district) / 0.2507 (school); 2012-2025 between 0.1243 (2021) and 0.2020 (2014); 2025 0.1350 (`"153","13.5","1133"`, l.2936).
  - 7820613: 2016-2025, 0.0700 (2022) to 0.1337 (2016); 2025 0.1143.
  - 7820618: school rows 2018-2025, district rows 2019-2025, 0.0756 (2020) to 0.1845 (2025).

  **Within 2011-2025 the claim "about 0.07-0.25" holds** (min 0.0700, max 0.2507). It does not cover every year 7820108 appears: the code also has a **2010 district row at 0.448** (2010.xls `7820108:ALL "Mountain Education Center" 44.8 / 209 / 466`, pre-ACGR method). See Fix 3. The 2025 file minimum (6.28%, Mountain Education Hispanic) is correctly identified in the transform docstring. The values are preserved and unmasked, which is right per §4b (extreme but possible, and stable across years).
- **Revised 2024 file.** Re-derivation of the replaced file gives 0 mismatches, and the 2024 gold files are byte-identical to the snapshot. **PASS.**

### 4c: Sentinel year-attribution (Risk 3)

The only year parsing is `LONG_SCHOOL_YEAR` (`2024-25` → 2025, checked against the
filename year) and the filename year for the wide eras. The 2025 gold holds only
`year` 2025. No data cell carries an embedded year. **PASS / N/A for sentinels.**

### 4d: Aggregate feasibility screen (Risk 4; aggregates come from bronze)

- **State vs district sum, 2025**: districts sum to 123,876 graduates / 140,045 cohort, against the state row's 123,911 / 142,070 (ratio 0.9997). This is the same small positive state remainder as 2020-2024 (0.9997-0.9999). Feasible.
- **District all-students vs visible school sum, 2025**: 0 of 201 district-years have a district row below the school sum. The ratio range is 1.0 to 1.64 (799 State Schools: 18 vs 11, which is feasible because it is ≥). The limitation "49 of ~4,040 district-years" still holds exactly. Executed: `low 49` of 4,039-4,044 district-years with a published district count and visible school rows. 2025 adds none.
- **All demographics, 2025**: 17 district rows fall below the visible school sum, all `students_without_disabilities`. In 2 of them the district row is below a single school: Colquitt 635 (l.588 `"485","90.5","536"` vs school 1554 l.5653 `"490","92.1","532"`) and Lee 688 (l.1489 `"377","94.3","400"` vs school 0193 l.9042 `"379","95.5","397"`). Both are source-published, and the district cohort is ≥ the school cohort in each. This is the same pattern as earlier years (Judgment Call 1). Cohort direction: 0 district rows have a cohort below a single school's cohort in 2025.
- No derived aggregation in the transform, so the `.mean()`-on-percent risk is N/A.

### 4e: Dedup tie-break (Risk 5)

There is one file per school year, so years never overlap. 2025 has zero duplicate
`(DETAIL_LVL_DESC, SCHOOL_DSTRCT_CD, INSTN_NUMBER, LABEL_LVL_1_DESC)` keys (bronze
doc, and `dup gold keys: 0` executed). The wide-era twins are unchanged
(2004 = 750, 2009 = 30). **N/A for 2025.**

### 4f: Suppression semantics (2025)

- `TFS` → NULL: Appling 601 Active Duty, bronze l.3 `"TFS","TFS","TFS"` → gold NULL / NULL / NULL.
- Partial suppression (`TOTAL_COUNT` published, others `TFS`): Douglas 648 Foster l.801 → NULL / 10 / NULL.
- Co-suppression: `co-suppression violations: 0`.
- Reverse case (graduates published, cohort NULL outside 2012-2016): 0 rows in any year.
- 2025 max |rate − N/S| is 0.0005.
- **PASS.**

## Validation Cross-Read

- `_validation.json`: `passed: true`, 23 pass / 0 fail / 1 warning. `contract_parquet_schema` (66 files), `contract_quality_sql` (all 17), `grain_uniqueness`, and `foreign_keys` all pass. FK detail: 249 district keys, 2,330 school keys, and 18 demographics all resolve in the rebuilt dimensions. The 5 new 2025 school entities (675/0805, 682/0202, 714/0111, 776/0212, 7820620/0620) and the district 7820620 are in the dims.
- The only warning is `null_rate_spikes`. It lists the same 8 known spikes as before (2004 num_graduates/graduation_rate 85.8%, 2004 num_cohort 76.7%, num_cohort 100% in 2012-2016) and none for 2025.
- `schema_hash`: `d58fde7781dfaec406fb52e58bc8fafc339d6eaac0cb222f1d580e3a1010e568`, unchanged by the refresh.
- `scripts/check_bronze_freshness.py education gosa graduation_rate_4_year_cohort`: `PASS: all 22 bronze file checksums match; no unanalyzed files`. The 2024/2025 SHA-256 values match the structure doc (`688f5634…`, `a9eeb661…`).
- **§4b masking audit (5b)**: there are no `_null_*` helpers and no `masked_values` section. The 2010 migrant defect stays preserved, with a 3-row carve-out from the reconciliation check. **PASS.**
- **§15b coverage (5c)**: the contract enforces four exact state partitions (race, gender, disability, economic), N ≤ S, rate reconciliation, co-suppression, the n ≥ 10 threshold from 2011, num_cohort NULL in 2012-2016, the subgroup-era checks (no new subgroups before 2018; LEP absent in 2021 and 2025), and the new no-782/783 check. The new 2025 facts are pinned. I see no missing obvious invariant. **PASS.**
- **v1 parity (5d)**, executed verbatim:

  ```
  DIFFERS from v1
    v1:  5cba9857deb7d5f43dbbbfe6ee9bb25bba17579cef721beee10d9e56d63fafac
    now: 6e3f3e5abd9b6331610a46a12bc9f1d1e03acd0adf1deeca4f6ffb55738573c5
  ```

  **Explained.** The pre-refresh snapshot hashes to `7f9b45af274d1f81f1b27eb39597885612981e8ad577e0dee8a019ac1db3ab9b`, which is exactly the `approved_gold_sha256` in `topic-status.yaml`. That baseline already differed from v1 because of the 2026-06-24 rename of `graduate_count`/`cohort_size` to `num_graduates`/`num_cohort` (commit 38f21e24; value-identical, per the 2026-09-03 review). The current hash differs from the approved baseline only by the 3 added `year=2025` files: the regression run gives `file byte-identical: 63 differ: 0`.

## Cross-Era Consistency

- **Earlier years (2004-2024) vs the pre-refresh snapshot.** All 63 parquet files are byte-identical. Value join: `rows old 242039 new<=2024 242039`, `keys only in old: 0 only in new: 0`, `num_graduates/num_cohort/graduation_rate mismatches: 0`. The manifest's categorical maps, per-year row counts and per-year metric stats for 2004-2024 are identical.
- **2024→2025 state continuity.** All-students graduates 117,661 → 123,911 (×1.053), cohort 137,710 → 142,070 (×1.032), rate 0.8544 → 0.8722. Every subgroup moves by 0.90-1.16×, with no >1.5× shift and no scale break. The largest moves continue the 2023-2024 trends: economically_disadvantaged ×1.16 and not_economically_disadvantaged ×0.90. `english_learners` drops out because it is not published. `foster_care` reappears at the state level (TFS in 2023-2024; 221 / 441 in 2025).
- **Cross-year NULL sweep.** The only flag is `FLAG num_cohort: ~100% NULL only in [2012, 2013, 2014, 2015, 2016]`. This is the documented Era 4 absence of `TOTAL_COUNT`, pinned by `num_cohort_unpublished_2012_2016`. Nothing new for 2025.
- **Methodology break.** 2010→2011 is unchanged and caveated.

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| Silent column drops | PASS | Only `#RPT_NAME` (guarded constant), names and `GRADES_SERVED_DESC` are dropped, all by design. `_require_columns` guards the 7 tidy columns. |
| Era routing | PASS | 2025 → `tidy_2023_2025` (manifest), `#RPT_NAME` constant validated, single `LONG_SCHOOL_YEAR` `2024-25`. |
| Filter logic | PASS | No 2025 filters (bronze = gold = 12,494). Wide-era filters are recorded with reasons. |
| Normalization map completeness | PASS | 17/17 of the 2025 labels map; `unmapped_count 0`. |
| `strict=False` casts | PASS | 2025 numeric-cell counts equal gold non-null counts exactly (6,295 / 6,573 / 6,295), so no hidden casualties. |
| Dedup keys + tie-break | PASS / N/A | No overlaps; 0 duplicate keys in 2025. |
| Year extraction | PASS | `2024-25` → 2025, filename cross-check enforced. |
| Geography keys | PASS | 7-digit charter codes pass through unchanged; no 782/783; 7820620 school rows are kept and no district row is invented. |
| §4b masking (5b) | PASS | No masks. The low-rate charters and the 2010 migrant rows are preserved and documented. |

## Required Fixes

### Fix 1: Served `null_semantics.zero_is_real: true` is false for 2004-2009 (still open from the 2026-09-03 review)

- **Severity**: MEDIUM
- **Issue**: The contract declares `null_semantics: {suppressed_to_null: true, zero_is_real: true}`. The REST schema description renders this as "zero is a real value" (`src/api/router_factory.py:219-220`). Data Talk's `zeros:` narrator line (`src/datatalk/answerer.py:113`) returns nothing when `zero_is_real` is true, so a grounded answer never warns that a 2004-2009 zero may be a suppressed cell. The contract's own `limitations` says the opposite ("2004-2009 sources use literal ZEROS for suppressed cells"), so the served surface contradicts itself. This was Fix 1 of the 2026-09-03 review. The fix loop of 2026-09-05 applied that review's other fixes; the emitter override (`zero_is_real_from_year`, commit ef8702a2) landed a minute after the fix loop and was never applied to this topic. The refresh carries the stale value forward.
- **Evidence**: The bronze doc, ETL consideration 8, says: "2004–2009 (Era 1 AND the first three Era-2 files): **zero values** — `Number Taken Asian = 0`, `Graduation Rate Asian = 0`. Indistinguishable from real zeros." Gold rows with a zero metric, executed per year: 2004 1,648; 2005 1,860; 2006 1,852; 2007 1,818; 2008 1,805; 2009 1,744; 2010 15 (all with cohort 10-33, real zeros under the `Too few Students` marker regime); 2011+ none (every count ≥ 10). Concrete row: 2007.xls `616:5052 "Southeast Bulloch High School"` Asian triplet `GradRate_Pa '0', GradRate_Na '0', GradRate_Sa '1'` → gold `2007 / 616 / 5052 / asian_pacific_islander / N=0, S=1, rate=0.0`. This is the suppression pattern the transform docstring itself describes ("rate 0.0 / 0 graduates / cohort 1").
- **Location**: the `write_data_dictionary(...)` call in `_emit_contract_and_readme()`, `src/etl/education/gosa/graduation_rate_4_year_cohort/transform.py`.
- **Suggested fix**: Pass `zero_is_real_from_year=2010` to `write_data_dictionary()`. The emitter then writes `zero_is_real: false, zero_is_real_from_year: 2010`, REST renders "zero is a real value from 2010 onward (earlier zeros may be suppressed cells)", and Data Talk gets its `zeros:` line for 2004-2009 rows. `null_semantics` is outside `schema_hash`, so there is no version bump and no gold change. Re-run the transform (it re-emits the contract and re-validates).

### Fix 2: `district_code` description understates two coverage facts (799 rows; school rows with no district row)

- **Severity**: LOW
- **Issue**: The served `district_code` description makes two statements that gold shows are incomplete. (a) "Code 799 is the state-school virtual district ('State Schools'), published as a district-level aggregate in 2004-2010." In fact 799 also has district (and school) rows in every year 2020-2025. (b) "In 2025 the state charter 7820620 (Discovery Regional High School) has school rows but no district-level row in the source; none is synthesized." This is true, but it reads as a one-off. The same source pattern occurs in 7 earlier district-years, so a consumer who assumes every school row has a district parent will be wrong there too.
- **Evidence**: Executed: 799 rows exist at the `districts` and `schools` levels in years `[2004 … 2010, 2020, 2021, 2022, 2023, 2024, 2025]`. 2025 bronze: `"District","799","State Schools","ALL",…,"Grad Rate -ALL Students","18","48.65","37"`. School rows without a district row: `(2013, '7830110')`, `(2014, '630')`, `(2014, '7820212')`, `(2014, '7830110')`, `(2014, '7830210')`, `(2014, '7830310')`, `(2018, '7820618')`, `(2025, '7820620')`. Bronze confirms, e.g. 2014: `"2013-14","School","630","Clay County","0114",…` ×3 with no `"District","630"` line; 2018: 18 lines for 7820618, all `"School"`. The bronze doc's 2025 bullet labels 7820620 a "new pattern", which holds only relative to 2024.
- **Location**: the `district_code` column `description` in `_emit_contract_and_readme()`, `src/etl/education/gosa/graduation_rate_4_year_cohort/transform.py`. Also correct the "(new pattern)" wording in `bronze-data-structure.md` → "2025 file" → "School row without a district row".
- **Suggested fix**: Reword to: "Code 799 is the state-school virtual district ('State Schools'), published as a district-level aggregate in 2004-2010 and 2020-2025. In 8 district-years the source publishes school rows with no district-level row (2013: 7830110; 2014: 630, 7820212, 7830110, 7830210, 7830310; 2018: 7820618; 2025: 7820620, Discovery Regional High School); none is synthesized." No gold change.

### Fix 3: Low-rate charter range in the `graduation_rate` description omits Mountain Education's 2010 row

- **Severity**: LOW
- **Issue**: The served `graduation_rate` description says the three alternative charters run "about 0.07-0.25 for all students in every year each appears, 2011-2025". Within 2011-2025 this is accurate. But 7820108 (Mountain Education) also appears in 2010, as a district row at 0.448. A reader can take "every year each appears" as complete and be surprised by the 2010 figure, or take it as a 2010 error. The transform docstring repeats the claim ("7-25%% all-students in every year they appear 2011-2025").
- **Evidence**: Executed, all-students rows: 7820108 district `y0 2010 … rmin 0.1243 rmax 0.448`, school `y0 2011 … rmax 0.2507`. 7820613 `0.07-0.1337` (2016-2025). 7820618 `0.0756-0.1845` (school 2018-2025, district 2019-2025). Bronze 2010.xls: `7820108:ALL "Mountain Education Center" GradRate_P0 44.8, N0 209, S0 466`.
- **Location**: the `graduation_rate` column `description` and the module docstring's "No §4b masks" bullet, `src/etl/education/gosa/graduation_rate_4_year_cohort/transform.py`.
- **Suggested fix**: Reword to: "about 0.07-0.25 for all students in every ACGR year each appears (7820108 from 2011, 7820613 from 2016, 7820618 from 2018, through 2025); Mountain Education's single pre-ACGR 2010 district row is 0.448". No gold change.

## NEEDS_JUDGMENT

### Judgment Call 1: district-below-school-sum caveat counts only the `all` row (carried from 2026-09-03, updated with 2025)

- **Severity if confirmed**: LOW
- **Suspicion**: The `limitations` sentence "49 of ~4,040 district-years publish a district num_graduates below the visible school sum" is correct for `demographic = 'all'`. The table is keyed on demographic, though, and the pattern is about 10× more common across all subgroups. 2025 adds 17 such rows, all `students_without_disabilities`, two of them below a single school.
- **Evidence available**: Executed across all demographics: `compared 42815`, `below sum 468 in 2025 17`, `below single school 31 in 2025 2`. By subgroup: students_without_disabilities 226, all 49, economically_disadvantaged 47, female 31, … The 31 below-a-single-school rows are 22 students_without_disabilities plus 9 economically_disadvantaged, all in 2014 (e.g. 725: 26 vs a school's 90). In 2025: Colquitt 635 SWOD district `"485","90.5","536"` vs school 1554 `"490","92.1","532"`, and Lee 688 district `"377","94.3","400"` vs school 0193 `"379","95.5","397"`. All are source-published.
- **Why uncertain**: "District-years" is a defensible reading that scopes the sentence to the `all` row. The operative advice ("use the official district/state rows for rollups") is already right. Broadening the numbers adds precision at the cost of length in the longest served field.
- **Location**: `limitations=` in `_emit_contract_and_readme()`, `src/etl/education/gosa/graduation_rate_4_year_cohort/transform.py`.
- **If confirmed, suggested fix**: Append: "across all subgroups 468 of ~42,800 district rows fall below the visible school sum (mostly students_without_disabilities); in 31 the district value is below a single school's (2025 example: Colquitt County students without disabilities, 485 vs 490)". No gold change.

## Notes

- **Contract**: `schema_hash` `d58fde7781dfaec406fb52e58bc8fafc339d6eaac0cb222f1d580e3a1010e568`; `version 1.0.0`; grain `(year, district_code, school_code, demographic)`; `key_metric = graduation_rate` (proportion), with `num_graduates` as numerator and `num_cohort` as denominator.
- **Validation**: passed; 23 pass / 0 fail / 1 warning (known null-rate spikes).
- **Precondition output**: `transform mtime 2026-10-25T03:35:31Z`, `manifest gen 2026-10-25T03:37:45Z`, `validation ts 2026-10-25T03:38:37Z`, `validation pass True`, `FRESH`, `read_loss events: 0 (0 unacknowledged)`.
- **Hashes**: approved baseline = pre-refresh snapshot = `7f9b45af…`; current `6e3f3e5a…`, which differs only by the 2025 files. `/approve-topic` will need to re-capture the baseline after the fixes.
- **Not re-raised**: Judgment Calls 2 and 3 of the 2026-09-03 review (the 2018 `homeless` first-year undercount signature, and the manifest never recording the literal wide-era token `Asian`). The refresh does not touch them; both remain open, unchanged, and LOW.
- **Out of scope, per the brief**: the GOEWS 5-year cohort file (a different topic). `scripts/check_contracts.py` fails locally on every contract because the installed datacontract-cli is too old for apiVersion v3.2.0; that is an environment issue and was not run here.
- **Scratch scripts** (re-runnable) are in `<scratchpad>/grad4cr/`: `indep2025.py` (2025 bronze→gold re-derivation and the known-issue checks), `indep2024.py` (revised 2024 file), `regress.py` (2004-2024 vs snapshot), `feas.py` (feasibility screen), `lowrate.py`, `eratrace.py`.

# Data Review: sat_scores_recent

**Date**: 2026-10-25
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The 2025 refresh (school year 2024-25, `sat_scores_recent_2025.csv`, publisher GOEWS,
formerly GOSA) is accurate. An independent rebuild of 2025 from bronze matches gold on every
row: 1,389/1,389 school rows, 587/587 district rows and 7/7 state rows, with 0 count or score
mismatches. Mapping the returning label `Evidence Based Reading and Writing - New` to the
existing `evidence_based_reading_and_writing` is correct: the label is the same as in
2016-2019, and so are the scale and arithmetic. Combined = Math + EBRW holds on 569 groups
(max deviation 0.1), counts are equal across the three components, and school ranges match
2016-2019. The 2004-2024 gold is byte-identical to the approved snapshot: 63/63 parquet files,
and the snapshot hash equals `approved_gold_sha256`. The contract stays at version 1.2.0 with
an unchanged `schema_hash`. v1 parity is **DIFFERS**, and the cause is known: the approved
2026-09-05 baseline already differed from v1 because of that day's §4b fix round (18 more
NULLed cells), and this refresh adds 1,983 rows for 2025. There are three LOW required fixes,
none of them in the data values: (1) the `num_tested` prose says the fractional
combined-score counts cover 2016-2024, but the data shows them only in 2020-2024; (2) the
manifest double-counts the §4b masks (34 recorded as "outside scale"; only 16 are); (3) the
contract's new 2025 count-equality claim has no quality check. One LOW judgment call: the
"fully digital" wording sits awkwardly with the nine 2025 essay records.

## Manifest Verification

**Preconditions.** All artifacts exist. Freshness: `transform mtime 2026-10-25T13:42:46Z` <
`manifest gen 2026-10-25T13:43:25Z` < `validation ts 2026-10-25T13:44:41Z` → **FRESH**.
`_validation.json` `passed: true`. Read loss: 1 event (2004, 2 rows), acknowledged with a
note → 0 unacknowledged. Bronze checksums: `sat_scores_recent_2025.csv` sha256
`90d3099e…327fea` and `sat_scores_recent_2024.csv` `f73e42cd…6fd138` both match the bronze
doc's table (2024 is unchanged).

### Categorical map summary

| Column | Map entries | Bronze values seen | Gold values produced | Unmapped | Contract enum match | Status |
|---|---|---|---|---|---|---|
| `demographic` | 10 | 10 | 10 | 0 | yes (10) | PASS |
| `test_component` | 19 | 18 | 15 | 0 | yes (15) | PASS |

The one unseen `test_component` key is `Verbal` (2011 actually publishes `Reading`). It is
harmless defensive coverage: the 2026-09-03 review raised it as a judgment item, and it was
carried through approval. **2a completeness for 2025:** the bronze doc lists 7
`TEST_CMPNT_TYP_CD` values for 2025 (`Combined Test Score` 451, `Evidence Based Reading and
Writing - New` 451, `Math Section Score - New` 451, four essay labels at 9 each). Profiling
the file gives exactly these counts, and all 7 are in `bronze_values_seen`. `#ASSMT_CD` =
`SAT`, `HIGHEST_RECENT_IND` = `Recent`, `LONG_SCHOOL_YEAR` = `2024-25` and `SUBGRP_DESC` =
`All Students` appear on all 1,389 rows.

### 2b — Every map entry, semantically

`test_component` (19 entries):

| Bronze key | Gold | Correct? |
|---|---|---|
| `Recent Total (V+M, suffixed)` | `verbal_math` | yes: suffixed wide V+M composite, 400-1600 |
| `Recent Verbal` | `reading` | yes: the pre-2016 Critical Reading section, 200-800 |
| `Recent Math` | `mathematics` | yes |
| `Recent Writing` | `writing` | yes (2008-2010) |
| `Recent Total (V+M+W, standalone)` | `verbal_math_writing` | yes: Era 3 standalone 600-2400 |
| `Combined` | `combined` | yes: 2011-2016 V+M+W, 600-2400 |
| `Mathematics` | `mathematics` | yes |
| `Verbal` | `reading` | yes (unseen key) |
| `Reading` | `reading` | yes |
| `Writing` | `writing` | yes |
| `Combined Test Score` | `combined_test_score` | yes: redesigned/digital total, 400-1600 |
| `Math Section Score - New` | `math_section_score` | yes, 200-800 |
| `Evidence Based Reading and Writing - New` | `evidence_based_reading_and_writing` | **yes, including 2025** (see below) |
| `Reading Test  Score - New` | `reading_test_score` | yes: double space preserved; GOSA-rescaled axis |
| `WritLang Test  Score - New` | `writlang_test_score` | yes, same |
| `Essay Reading Score - New` | `essay_reading_score` | yes, 2-8 |
| `Essay Analysis Score - New` | `essay_analysis_score` | yes, 2-8 |
| `Essay Writing Score - New` | `essay_writing_score` | yes, 2-8 |
| `Essay Total` | `essay_total` | yes: GOSA sum, 6-24 |

`demographic` (10 entries; unchanged, and 2025 adds only `All Students` → `all`):
`All Students`→`all`, `Asian`→`asian_pacific_islander` (§5b remap, see 2e),
`Black`→`black`, `Female`→`female`, `Hispanic`→`hispanic`, `Male`→`male`,
`American Indian`→`native_american`, `O`→`other`, `R`→`race_unknown`, `White`→`white`. All
correct.

**The 2025 EBRW mapping (the refresh's main interpretive decision). Verdict: correct.**
Evidence:

1. *Same label.* The 2025 bronze value is byte-identical to the 2016-2019 label, e.g. line 2:
   `"601","Appling County","0103",…,"Evidence Based Reading and Writing - New",…,"42","42",…,"508.8","508.8"`.
2. *Same scale and distribution.* EBRW school averages by year (min / median / max, n):
   2016 419 / 535 / 655 (352); 2017 400 / 518 / 661 (401); 2018 398 / 520 / 667 (399);
   2019 391 / 513 / 663 (390); **2025 393.8 / 527.3 / 667.3 (397)**. State: 2019 523 →
   2025 532.9.
3. *Same arithmetic.* Combined = Math + EBRW: 2016-2019 has 2,243 complete groups with max
   |dev| 1.0; **2025 has 569 complete groups (397 school, 171 district, 1 state) with max
   |dev| 0.1**. Example: Talbot County 730:0190 `786.3 = 393.8 + 392.5`.
4. *Same count structure.* In 2016-2019 every section count equals the Combined count
   (2,437 entity groups, 0 exceptions). In 2025 the Combined, Math and EBRW counts are equal
   in every group (0 exceptions) and are whole numbers. In 2020-2024 the Combined count was a
   mean of unequal section counts. So 2025 looks structurally like 2016-2019, not like
   2020-2024.
5. *Sibling consistency.* `sat_scores_highest/transform.py` line 241 maps the same label to
   the same canonical value, and its contract carries the same "2016-2019 and 2025 onward"
   window.

A new enum value would have split one 200-800 reading-and-writing series in two for no
measurable reason. One caveat, already in the contract: the 2019→2025 series crosses the
paper→digital change and a 2020-2024 gap (`value_coverage` now records `missing_years:
[2020…2024]` for EBRW, so the Data Explorer line breaks there).

### 2e — Asian / Pacific Islander conflation (Risk 1)

The skill's script SKIPs on the latest year (2025 is all-students only: "Race buckets
present: []"). Run instead on the last two demographic years:

```
grep NHPI/Pacific labels in bronze-data-structure.md -> 0 matches (NO_NHPI_LABEL_IN_BRONZE)
2004 state reading: race buckets [asian_pacific_islander, black, hispanic, native_american, other, race_unknown, white] total 46828 race_sum 46828 ratio 1.0
2010 state reading: race buckets [asian_pacific_islander, black, hispanic, native_american, other, white] total 52632 race_sum 52632 ratio 1.0
```

The race buckets are exhaustive and none of them is a separate Pacific Islander bucket, so
bare `Asian` is the combined bucket. Gold emits `asian_pacific_islander`. **PASS** (positive
evidence for the convention). Not affected by the refresh.

### 2f — Demographic mutual exclusivity (Risk 6)

Gold has `asian_pacific_islander` only (0 rows of `asian` or `pacific_islander`). **PASS —
single convention.**

### Row-count reconciliation

| Year | Bronze rows | School | District | State | Gold | Arithmetic |
|---|---|---|---|---|---|---|
| 2025 | 1,389 | 1,389 | 587 | 7 | 1,983 | schools 1:1; districts = 185 districts × 3 main components (555) + 8 essay-carrying districts × 4 essay components (32); state = 7 components ✓ |

Every other year is identical, per (year, detail level), to the approved snapshot (0
mismatches across 63 year × level cells). The expansion factor for 2025 (1.428) is in line
with Era 6 (2023 1.457, 2024 1.448). Parquet total **177,954** = manifest `total_gold`
177,954 (= 175,971 approved + 1,983 new). 2025 has 0 filtered rows. **PASS.**

## Column Coverage

The 2025 header is identical to 2023-2024 (17 columns, same order), so Era 6 coverage is
unchanged.

| Bronze column (Era 6) | Gold column | Status |
|---|---|---|
| `LONG_SCHOOL_YEAR` | `year` (ending year, cross-checked against filename) | MAPPED |
| `SCHOOL_DSTRCT_CD` | `district_code` (zfill 3; 7-digit charters pass through, e.g. `7820108`) | MAPPED |
| `INSTN_NUMBER` | `school_code` (zfill 4; all 2025 codes already 4 chars) | MAPPED |
| `SUBGRP_DESC` | `demographic` (`all`) | MAPPED |
| `TEST_CMPNT_TYP_CD` | `test_component` | MAPPED |
| `INSTN_NUM_TESTED_CNT` / `INSTN_AVG_SCORE_VAL` | `num_tested` / `avg_score` on school rows | MAPPED |
| `DSTRCT_*` / `STATE_*` | materialized district / state rows (official aggregates) | MAPPED (documented design) |
| `NATIONAL_*` | — | CORRECTLY EXCLUDED (out of scope; would collide with state rows) |
| `#ASSMT_CD`, `HIGHEST_RECENT_IND` | — | CORRECTLY EXCLUDED (constants, hard-checked by `_validate_long_constants`) |
| `SCHOOL_DSTRCT_NM`, `INSTN_NAME` | — | CORRECTLY EXCLUDED (dimension attributes) |

There is no fabricated column. Every 2025 school/district key resolves in the dimensions
(validator: 193 district and 596 school keys resolve).

**Contract prose fidelity (2025-related text audited against bronze and gold):**

- `limitations`: the 2024 numbers ("30,894 of the 37,140 statewide math testers"; Combined
  count is the mean of unequal counts) are correct. 2024 bronze state pairs: `Math Section
  Score - New 37140/505.4`, `Reading Test  Score - New 30894/272.2`, `WritLang Test  Score -
  New 30894/266`, `Combined Test Score 32976/1043.6`, and (37,140 + 30,894 + 30,894) / 3 =
  32,976. The "same 200-800 / 400-1600 scale; no test scores" part is correct. On "fully
  digital", see Judgment Call 1.
- `num_tested` 2025 sentence ("whole headcounts … equals … on every row"): correct (0
  fractional 2025 counts, 0 groups where the three differ). The *window* attached to the
  fractional claim is wrong: see Fix 1.
- `test_component` description and notes (EBRW 2016-2019 and 2025 onward; test scores
  2016-2024; 2025 essays state-only with n = 9, every school/district value TFS): correct.
  Gold has 36 school and 32 district essay rows, all (NULL, NULL), plus 4 populated state
  rows.
- `combined_test_score_reconciles_with_sections` description ("569 complete groups in 2025 …
  max observed deviation 0.1"; "2,243 … 2016-2019 … within 1.5"): correct (re-computed:
  569 / 0.1 and 2,243 / 1.0).

## Value-Level Spot Checks

### Full 2025 rebuild (independent of transform.py)

Expected gold was rebuilt straight from the bronze CSV: school rows 1:1, district rows as
unique `DSTRCT_*` pairs per (district, component), state rows as unique `STATE_*` pairs per
component. It was then compared on natural keys:

```
bronze dup (district, school, component): 0
school rows 1389 = expected 1389; anti-joins 0/0; num_tested mismatches 0; avg_score mismatches 0
district groups with >1 distinct (n,s) pair: 0      (no 2024-style alternate-scale rows)
district rows 587 = expected 587; anti-joins 0/0; mismatches 0/0; school_code all NULL
state distinct pairs per component: 1; state mismatches 0/0
```

**MATCH on all 1,983 rows.**

### 4a — 2025 extreme rows

| Metric / component | Bronze (line, values) | Gold | Verdict |
|---|---|---|---|
| `avg_score` max, school, `combined_test_score` | l.703 `667`,`1019` Gwinnett School of Mathematics, Science and Technology, `INSTN_NUM 193`, `INSTN_AVG 1342.5` (EBRW l.704 `667.3`, Math l.705 `675.2`) | 667/1019 combined 193 / 1342.5; EBRW 193 / 667.3; math 193 / 675.2 (1342.5 = 667.3 + 675.2) | MATCH |
| `avg_score` min, school, combined | l.429 `644`,`4069` Towers High School `144`,`777.1` | 144 / 777.1 | MATCH |
| `avg_score` min, school, math | l.1078 `721`,`3756` Josey High School `22`,`376.8` | 22 / 376.8 | MATCH |
| `avg_score` min, district (all three) | l.1130-1132 `730` Talbot County `DSTRCT 24` with `786.3` / `393.8` / `392.5` | district 730: 24 / 786.3, 24 / 393.8, 24 / 392.5 | MATCH |
| `avg_score` max, district, combined | l.1327 `773` City Schools of Decatur `DSTRCT 242`,`1155.2` | 242 / 1155.2 | MATCH |
| `avg_score` max, district, EBRW | l.1161 `739` Towns County `DSTRCT 15`,`606` | 15 / 606.0 | MATCH |
| `avg_score` min overall / `num_tested` min | l.324 Colquitt 635:1554 `Essay Analysis Score - New`, `STATE_NUM 9`, `STATE_AVG 3.2` | state essay_analysis 9 / 3.2 | MATCH |
| `num_tested` max | `STATE_NUM_TESTED_CNT 44720` on Combined / Math / EBRW rows | state 44,720 on all three | MATCH |

The global (all-years) extremes are unchanged by the refresh (2025 max 1342.5 < earlier
maxima; 44,720 < 85,153 in 2012). They sit in files byte-identical to the approved gold, and
earlier reviews traced them.

### 4b — Ordinary traces (2025)

- **601:0103 Appling County High School** (bronze l.2-4): Combined `42/982.6`, EBRW
  `42/508.8`, Math `42/473.8`; `DSTRCT_*` identical (one-school district). Gold school rows
  match, and district 601 rows = 42 / 982.6, 42 / 508.8, 42 / 473.8. **MATCH.**
- **7820108:0108 Mountain Education High School** (state charter, l.1346-1348): every
  `INSTN_*` / `DSTRCT_*` = `TFS`. Gold: 7-digit `district_code` kept, school and district
  rows (NULL, NULL). **MATCH.**
- Earlier eras: not re-traced. Their gold is byte-identical to the approved, previously
  reviewed gold (see Cross-Era Consistency).

### 4c — Sentinel year attribution (Risk 3)

The only year-bearing string is `LONG_SCHOOL_YEAR`: all 1,389 rows read `2024-25` →
`parse_school_year` → 2025, which agrees with the filename year (the transform hard-fails
otherwise). Gold `year` = 2025 on all 1,983 rows. Year literals elsewhere in transform.py
are pinned-mask and quality-window constants, not parsed data. **PASS.**

### 4d — Aggregate feasibility screen (Risk 4), 2025

Aggregates come from bronze context columns, so the feasibility screen applies:

```
district rows (3 main components): 555; with published count: 513
COUNT_LT_MAXSCHOOL: 0   COUNT_LT_SCHOOLSUM: 0   negative uncovered n: 0   MEAN_INFEASIBLE: 0
fully-covered district rows (district n == school sum): 441, max |published - weighted school mean| = 0.084
TFS district rows: 42, of which any school row has a published count: 0
```

State vs lower levels (math_section_score): state 44,720; district sum 44,245 (0.989); school
sum ratio 0.987. This is in line with every year 2016-2024 (0.985-0.997). **PASS.** There is
no derived aggregation (no `.mean()` on rates).

### 4e — Dedup tie-break (Risk 5)

2025 has no duplicate (district, school, component) rows, and no other file covers 2025.
**N/A** for the new year; the earlier-year dedup (the 2004 trailing block) is unchanged.

### 4f — Suppression semantics (2025)

| Marker | Bronze | Gold | Verdict |
|---|---|---|---|
| `TFS` on school metrics | l.324-327 Colquitt 635:1554 essay rows: `INSTN_NUM`/`INSTN_AVG` = `TFS` | 4 school rows (NULL, NULL), rows preserved | MATCH |
| `TFS` on a whole district | l.101-103 Calhoun County 619: `DSTRCT_*` = `TFS` | 3 district rows (NULL, NULL) | MATCH |
| state essay values published at n = 9 | l.324 `STATE 9 / 3.2`, l.326 Essay Total `13.1` | state rows 9 / 3.2, 4.9, 5.0, 13.1 (13.1 = 3.2 + 4.9 + 5.0) | MATCH |

Bronze 2025 non-numeric residue is `TFS` only (78 district cells, 198 school cells); there is
no `N/A` and no new marker. Gold 2025 `avg_score` nulls = 272 = 198 school + 74 district
groups (14 × 3 + 8 × 4). Exact.

## Validation Cross-Read

- `_validation.json`: **23 pass / 0 fail / 1 warning**. `contract_parquet_schema` (66
  files), `contract_quality_sql` (16 checks), `grain_uniqueness`, `foreign_keys` all pass.
  The warning is `null_rate_spikes` (6 details, all pre-2025 and present in the approved
  gold): `num_tested` 2021-2023 reflects TFS suppression on both metrics as SAT
  participation fell (656 suppressed school cells in 2023); `avg_score` 2008-2010 reflects
  Era 3 publishing counts (including 0 and `Too Few Students` cells) for every demographic
  cell, so (count, NULL) rows survive the both-NULL drop. 2025 is not flagged (13.7%
  `avg_score` nulls, fully accounted for in 4f).
- **Contract**: `version: 1.2.0` (unchanged); `schema_hash`
  `675005c92aa47a74bca9b4271362bb5d6105914ed5d308994fe51dd31d69efba` (identical to the
  snapshot contract). This is correct: 2025 adds no column and no enum value.
- **Contract diff vs the snapshot** (all expected): `source` → "Governor's Office of
  Education and Workforce Strategy (GOEWS, formerly GOSA)"; `source_url` →
  `goews.georgia.gov`; the tag `gosa` → `governor's office of education and workforce
  strategy` (same in other refreshed GOSA contracts, e.g. `act_scores`, `attendance`), all
  from the committed `src/etl/education/gosa/__init__.py` constants; 2025 in
  `year_range` / `available_years` / `summary` / example queries; `value_coverage`
  last_year/rows updated, EBRW `missing_years 2020-2024`; the new 2025 prose; the two widened
  quality queries. Nothing else changed.
- **§4b masking audit**: one helper, `_null_invalid_sat_scores`. 2025 triggers no mask (all
  2025 values are within their component scales, and the scale check returns 0 on real
  gold). The mask is documented in the `avg_score` description and guarded by
  `avg_score_within_component_scale`, which covers EBRW 200-800 and `combined_test_score`
  400-1600 in 2025 too. The composite co-null map already includes `combined_test_score ←
  [math_section_score, evidence_based_reading_and_writing]`, so it now covers 2025 as well.
  **Pre-existing accounting defect** in the manifest's `masked_values`: see Fix 2.
- **§15b coverage judgment, and the two widened checks.** A mutation test on a DuckDB copy
  of gold:

```
real gold: all 0
reading_test_score row injected in 2025  -> redesigned_components_within_year_windows = 1
EBRW row injected in 2022 (gap year)     -> redesigned_components_within_year_windows = 1
2025 school combined +2 points           -> combined_test_score_reconciles_with_sections = 1
2025 state EBRW = 850                    -> combined reconcile = 1, avg_score_within_component_scale = 1
2025 state math NULL                     -> state_all_students_rows_never_suppressed = 1
2025 groups inspected by the combined check: 569, max dev 0.1 (2016-2019: 2,243, max 1.0)
```

  Both widened checks are correct and not vacuous. The 1.5 tolerance is loose for 2025
  (published to 0.1) but tight enough to catch a 2-point error, and it stays right for
  2016-2019 (integers, max deviation 1.0). Missing invariant: the Combined = Math = EBRW
  **count** equality that the contract now asserts for 2025 has no check (Fix 3).
- **v1 parity (verbatim):**

```
DIFFERS from v1
  v1:  5ddbac310e36c9d6f3262722703e04d522e0d07eab7c74ffc0ecaca25ca6769f
  now: aec0ba38e756519517a8bfebfa2879f57e6e33a047a62bc2dfb9dafef02c6b92
```

  Cause: (a) The 2026-09-03 review recorded `MATCH` with v1 at `5ddbac…`. The 2026-09-05 fix
  round (commit `14107a84`) then NULLed 18 more `avg_score` cells: 9 on the pinned 2009
  761/0308 and 2010 676/3050 records, and 9 co-NULLed 2011-2015 `combined` composites. Those
  are recorded in the manifest's `masked_values`, and the result was approved as
  `db3bb7325603f5e9…` on 2026-09-05. (b) This refresh adds 1,983 rows for 2025 and leaves
  every 2004-2024 file byte-identical to `db3bb73…`. Fully explained, so it is not a judgment
  item.

## Cross-Era Consistency

**Regression vs the pre-refresh snapshot (2004-2024).** The snapshot's hash recomputes to
`db3bb7325603f5e9e7aade7d3a0883104ec9b7e5d7c2cd31c914dffe5e63cd06` = the approved
`approved_gold_sha256` in `topic-status.yaml`, so the snapshot is the approved gold.

```
per (year, level) count mismatches: 0      (63 year x level cells; new cells only 2025 x {districts, schools, states})
keys only in old: 0   keys only in new (<=2024): 0   joined rows: 175,971
num_tested value diffs: 0   avg_score value diffs: 0   year diffs: 0
parquet files byte-identical: 63   differ: 0
```

**Earlier years are identical.**

**2024 → 2025 continuity** (state, all students):

| Year | combined_test_score n / avg | math_section_score n / avg | EBRW n / avg |
|---|---|---|---|
| 2019 | 49,344 / 1027 | 49,344 / 504 | 49,344 / 523 |
| 2022 | 42,865 / 1032 | 42,864 / 505 | — |
| 2023 | 38,401 / 1035.4 | 38,510 / 505.5 | — |
| 2024 | 32,976 / 1043.6 | 37,140 / 505.4 | — |
| 2025 | 44,720 / 1037.0 | 44,720 / 504.1 | 44,720 / 532.9 |

The averages are smooth, with no scale break at the digital transition. Counts rise
1.20× on math (37,140 → 44,720) and 1.36× on combined, because 2024's combined count is a
mean that includes the 30,894 test-score counts. The rise is not a revert pattern, and it is
consistent across levels (district sum / state 0.989, school sum / state 0.987). It is also
within this series' history (65,788 in 2018, 26,246 in 2021). The contract's limitations
already warn that 2024 counts are not like-for-like with 2025.

**Cross-year NULL sweep (Risk 2)**: no column is ~100% NULL in any year ("sweep done", no
FLAG / INVESTIGATE lines). **PASS.**

**Fractional counts by year** (`combined_test_score` only; every other component is integer
in every year): 2016-2019: 0; 2020: 6; 2021: 3; 2022: 10; 2023: 65; 2024: 375; 2025: 0.
This feeds Fix 1.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | `_require_columns` on all Era 6 columns; the 2025 header is identical |
| Era routing | PASS | manifest: `sat_scores_recent_2025.csv` → `era_6`, year 2025, 1,389 rows |
| Filter logic | PASS | 0 rows filtered in 2025; earlier filters unchanged and recorded |
| Normalization map completeness | PASS | all 7 2025 labels mapped; `replace_strict(…, default=None)` + manifest unmapped 0 |
| `strict=False` casts | PASS | `_to_float_expr`: the only non-numeric 2025 residue is `TFS` (78 + 198 cells), so nothing silently NULLed |
| Dedup keys / tie-break | PASS | no 2025 duplicates; collision guard ran |
| Year extraction | PASS | `LONG_SCHOOL_YEAR` 2024-25 → 2025, filename cross-check |
| Modal-pair vote (2025) | PASS | 0 divergent groups at district or state level |
| §4b mask (5b) | LOW (Fix 2) | values correct; manifest bookkeeping double-counts |

## Required Fixes

### Fix 1: `num_tested` prose puts fractional combined-score counts in 2016-2024; the data has them only in 2020-2024

- **Severity**: LOW
- **Issue**: The refresh scoped the served `num_tested` `short_description` to "on the
  2016-2024 combined test score the source reports the average of the three section counts,
  so it can be fractional, not a headcount". The (pre-existing) `description` likewise says
  "2016-2024 sources publish fractional counts on the combined_test_score component … and
  2023-24 district counts are fractional throughout (e.g. 4159.3)". The data refutes both
  window claims. In 2016-2019 (as in 2025) the Combined count equals every section count, so
  it is a whole headcount. Fractional district counts in 2023-24 occur only on
  `combined_test_score`, and only on some rows. A grounded answer could wrongly call
  2016-2019 combined counts non-headcounts, or call 2024 math counts fractional.
- **Evidence**: Gold fractional `num_tested` by year, all on `combined_test_score`: 2016-2019
  **0**, 2020 6, 2021 3, 2022 10, 2023 65, 2024 375, 2025 0. In 2016-2019, 2,437 entity
  groups, 0 where any of math / EBRW / reading_test / writlang counts ≠ combined count
  (state 2017: 61,246 on every component). District rows: 2023 fractional 21 of 172
  `combined_test_score` rows and 0 on any other component; 2024 fractional 111 of 167
  combined rows and 0 elsewhere. The bronze doc's own 2025 line says "2024 had 264
  fractional school and 277 fractional district Combined counts". The `4159.3` example is a
  Combined row (2024 l.894: `667 … Combined Test Score … "4159.3"`). Minor: the precision
  wording "rounded to one decimal from ~2020" is off too. 2020-2022 values carry two decimals
  (`599.33`, `876.67`) with one full-precision value (`26245.333…`, 2021 state); one decimal
  starts in 2023.
- **Location**: `_emit_contract_and_readme()`, `num_tested` column `short_description` and
  `description` (transform.py lines ~1406-1440). The module docstring repeats "Era 5-6"
  (lines ~135-144).
- **Suggested fix**: Say "on the 2020-2024 combined test score…" in the short description. In
  the description: "2020-2024 sources publish fractional counts on the combined_test_score
  component only (the mean of unequal section counts; two decimals in 2020-2022, one decimal
  in 2023-2024, e.g. 4159.3 for Gwinnett's 2024 district row); 2016-2019 and 2025 combined
  counts equal the section counts and are whole headcounts". Prose only, outside
  `schema_hash`, no version bump.

### Fix 2: Manifest `masked_values` double-counts the §4b masks; `avg_score` `null_meaning` says 16

- **Severity**: LOW
- **Issue**: In `_null_invalid_sat_scores`, `bad = df.filter(invalid)` is evaluated *after*
  `invalid` has been OR-ed with the pinned-record and composite co-null masks. The
  `outside_sat_component_scale` entry therefore records all 34 masked cells, while the 9
  pinned and 9 co-null cells are also recorded under their own reasons. The manifest claims
  52 masks for 34 cells and attributes 18 in-range values to "outside scale". The served
  `avg_score` `null_meaning` says "one of 16 impossible source values NULLed by the
  transform", which omits the 18 in-range cells NULLed as contaminated / co-null. This is
  pre-existing (introduced by the 2026-09-05 fix round; the 2026-09-04 Kimi review saw the
  correct `count=16`), not a refresh regression. Gold values are right.
- **Evidence**: current and snapshot manifest:
  `{"reason": "contaminated_source_record_infeasible_against_district_rollup", "count": 9}`,
  `{"reason": "composite_built_on_masked_section", "count": 9}`,
  `{"reason": "outside_sat_component_scale", "count": 34, "years": [2009…2015]}`. The
  pinned and co-null predicates both exclude already-invalid cells (`& ~invalid`), so the
  sets are disjoint: 16 + 9 + 9 = 34. The transform docstring and contract name exactly 16
  out-of-scale values.
- **Location**: `_null_invalid_sat_scores()` (the final `bad = df.filter(invalid)` /
  `record_masked(..., "outside_sat_component_scale", ...)` block); `avg_score`
  `null_meaning` in `_emit_contract_and_readme()`.
- **Suggested fix**: Record `outside_sat_component_scale` from the scale-only predicate
  (keep it in a separate variable before OR-ing in `pinned` / `co_null`), so the manifest
  reads 16 / 9 / 9. Reword `null_meaning` to "… or one of 34 values NULLed by the transform
  (16 outside their component's scale, 9 on two contaminated records, 9 composites built on a
  masked section)". No gold change.

### Fix 3: No quality check enforces the 2025 Combined = Math = EBRW count equality the contract now states

- **Severity**: LOW
- **Issue**: The contract now says, as fact, "2025 (digital SAT) counts are whole headcounts:
  the combined_test_score count equals the math_section_score and
  evidence_based_reading_and_writing counts on every row". This is a real cross-column
  invariant wherever EBRW is published (2016-2019 and 2025), and no `quality` entry enforces
  it. LOW rather than MEDIUM: it is not a universal invariant (it fails by design in
  2020-2024), and bronze is frozen, so drift risk is small.
- **Evidence**: 0 exceptions over 2,437 entity groups in 2016-2019 and over every 2025 group
  (school, district, state). 0 fractional 2025 counts.
- **Location**: `quality_checks=` in `_emit_contract_and_readme()`.
- **Suggested fix**: Author `combined_test_score_count_equals_section_counts`: the same
  conditional-aggregation pivot as `combined_test_score_reconciles_with_sections`, but over
  `num_tested`, restricted to `(year BETWEEN 2016 AND 2019 OR year >= 2025)`, counting groups
  where all three counts are non-NULL and `combined <> math OR combined <> ebrw`;
  `mustBe: 0`.

## NEEDS_JUDGMENT

### Judgment Call 1: "2025 is the fully digital SAT" is stronger than the bronze shows

- **Severity if confirmed**: LOW
- **Suspicion**: The 2025 file *reports* in the digital SAT's structure (two sections, no
  test scores), but its population may not consist only of digital-SAT administrations. A
  grounded answer such as "every 2025 score is a digital-SAT score" could be wrong for some
  students.
- **Evidence available**: The 2025 file still carries four essay components (9 rows each;
  state n = 9, `Essay Total 13.1`), and the digital SAT has no essay. The bronze doc itself
  says these are "presumably older paper-SAT essay scores attached to a student's most recent
  record (not determinable from the bronze)". The national context on the 2025 essay rows is
  `NATIONAL_NUM_TESTED_CNT 251537.0` (l.324), against 2,004,965 national testers on the
  section rows. That looks like a graduating-class report that includes students tested
  before the March 2024 switch (my inference, not stated in bronze). The contract's notes
  describe the essay rows; the `limitations` sentence does not reconcile them with "fully
  digital".
- **Why uncertain**: GOEWS does not define the 2025 file's population (school-year testers
  vs. graduating class), and the section scores themselves can't separate paper from digital
  scores. Both readings fit the data. The bronze doc uses the same "fully digital" wording.
- **Location**: `limitations` in `_emit_contract_and_readme()` (and the bronze doc Summary,
  if Shane agrees).
- **If confirmed, suggested fix**: Reword to "2025 reports in the digital SAT's structure
  (Reading and Writing + Math on the same 200-800 / 400-1600 scale; no test scores); its few
  essay records (state n = 9) cannot come from the digital SAT, so some most-recent scores
  may predate it."

## Notes

- **Scope**: The review concentrated on the 2025 year and the refresh's contract changes, as
  briefed. Earlier years were covered by the byte-level regression diff, not re-traced.
  Judgment calls 1-5 of the 2026-09-03 review (2011-2015 `writing` level, 2011-2015
  `num_tested` level, the `Verbal` wording, the bronze doc's test-score scale claim, and the
  2004 Towns County rollup) were carried through the 2026-09-05 approval. The refresh does
  not touch them and they are not re-raised.
- **Validation summary**: 23 pass / 0 fail / 1 warning; contract quality SQL 16/16;
  `schema_hash 675005c92aa47a74bca9b4271362bb5d6105914ed5d308994fe51dd31d69efba`;
  `year_range 2004-2025`, `year_gaps []`.
- **Gold hash**: current `aec0ba38e756519517a8bfebfa2879f57e6e33a047a62bc2dfb9dafef02c6b92`
  (differs from the approved `db3bb73…` only by the added `year=2025` files). `/approve-topic`
  will need to capture the new baseline.
- **Bronze doc**: the 2025 statements checked here (7 component labels and their counts,
  1,389 rows, 451 schools in 185 districts, TFS 78 / 198, no `N/A`, constant context pairs,
  Combined = Math + EBRW to 0.1, statewide 44,720) all reproduce from the file.
- **Fixes 1-3** are prose, bookkeeping and a new quality check. None changes a gold value,
  so a fix round would leave the gold hash unchanged.
- Scratch scripts used for the traces:
  `<scratchpad>/satrev/`
  (`regress.py`, `trace2025.py`, `feas2025.py`, `qc_mutation.py`).

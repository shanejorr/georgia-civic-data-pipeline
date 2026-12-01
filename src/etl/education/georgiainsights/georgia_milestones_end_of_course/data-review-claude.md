# Data Review: georgia_milestones_end_of_course

**Date**: 2026-10-24
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Refresh review (year 2026 = school year 2025-26 added from `2025-2026-EOC-{School,System,State}-Level.xlsx`). The new year is value-exact: an independent openpyxl re-parse of all three files matches every one of the 2,559 gold 2026 rows cell for cell (0 null-pattern mismatches, max |bronze/100 − gold| = 1.1e-16), the `full_year` / 2026 mapping is right (every sheet title reads `Full Year 2025-2026 (Fall, Winter, Spring)`, counts are full-year sized), the 711 dropped `Lit & Comp II` rows carry nothing but codes and `'--'`, and gold 2015-2025 is byte-identical to the pre-refresh snapshot (its hash equals the 2026-10-09 approved baseline `dca4c0a0…`), so the reader change has no side effect. v1 parity **DIFFERS**, explained: the 2026-06-24 column renames (`38f21e24`), the 2026-10-08 two-sided residue snap (`9a1f8e8a`, re-approved 2026-10-09), and now the added `year=2026` partition. One MEDIUM fix that this refresh makes sharper: a `full_year` row is exactly the sum of that year's `winter` and `spring` rows (11,912 of 11,912 rows, 2022-2025), but the contract calls the three slices "distinct cohorts" and declares no `non_additive`, so a per-year sum across administrations double-counts through 2025 and roughly halves at 2026, where only `full_year` exists.

## Manifest Verification

| column | entries | bronze seen | unmapped | status |
|---|---|---|---|---|
| `administration` | 3 | 3 (`Full Year`, `Spring`, `Winter`) | 0 | PASS: `gold_values_produced` = contract enum `{winter, spring, full_year}` |
| `subject` | 121 raw labels → 12 targets (11 in gold) | 121 (= map keys, 0 symmetric difference) | 0 | PASS: `gold_values_produced` (11) = contract enum (11); `literature_and_composition_ii` is a map target with no gold row (by design, see below) |

**Delta vs the pre-refresh manifest** (scripted diff): `administration` unchanged; `subject` gained exactly three entries (`School - Lit & Comp II`, `State - Lit & Comp II`, `System - Lit & Comp II` → `literature_and_composition_ii`), none changed or removed; `gold_values_produced` unchanged for both columns; `reclassified` events identical.

**2a Completeness.** The bronze doc's new 2025-26 labels are the three `<Level> - Lit & Comp II` sheet names (all in `bronze_values_seen`) and the State `Content Area` value `Literature and Composition II`. The latter is not ledgered, which is correct: on multi-sheet state workbooks the `Content Area` column is dropped in favour of the sheet name (same as the unledgered `Algebra: Concepts and Connections` in 2024-2025). The 2026 `Algebra CC` / `Biology` / `US History` sheet names were already in the map.

**2b Correctness, every entry (bronze → gold):**

- `administration`: `Winter` → `winter`, `Spring` → `spring`, `Full Year` → `full_year`. Correct as labels (see Judgment Call 1 on the "retest" wording). The token-less 2025-26 files reach `Full Year` through the 5th filename pattern plus the title-row check; all three files' sheets read `Full Year 2025-2026 (Fall, Winter, Spring) Georgia Milestones End-of-Course Assessment - <course> - <Level> Level - August 6, 2026`. Correct.
- → `9th_grade_literature_and_composition` (13): `9th Grade Literature & Composition`, `9th Grade Literature & Composition_School.xlsx`, `9th Grade Literature & Composition_System.xlsx`, `Ninth Grade Literature & Composition`, `School - 9th Grade Literature`, `School - 9th Grade Literature and Composition.xls`, `School - 9th Grade Literature.xls`, `Spring 2017 EOC - School Level - 9th Grade Literature & Composition.xlsx`, `Spring 2017 EOC - System Level - 9th Grade Literature & Composition.xlsx`, `State - 9th Grade Literature`, `System - 9th Grade Literature`, `System - 9th Grade Literature & Composition.xls`, `System - 9th Grade Literature.xls`. All correct.
- → `algebra_concepts_and_connections` (3): `School - Algebra CC`, `State - Algebra CC`, `System - Algebra CC` (2026 title: "Algebra: Concepts and Connections"). Correct.
- → `algebra_i` (10): `Algebra I`, `Algebra I_School.xlsx`, `Algebra I_System.xlsx`, `School - Algebra I`, `School - Algebra I.xls`, `Spring 2017 EOC - School Level - Algebra I.xlsx`, `Spring 2017 EOC - System Level - Algebra I.xlsx`, `State - Algebra I`, `System - Algebra I`, `System - Algebra I.xls`. Correct.
- → `american_literature_and_composition` (13): `American Literature & Composition`, `American Literature & Composition_School.xlsx`, `American Literature & Composition_System.xlsx`, `School - American Literature`, `School - American Literature and Composition.xls`, `School - American Literature.xls`, `Spring 2017 EOC - School Level - American Literature & Composition.xlsx`, `Spring 2017 EOC - System Level - American Literature & Composition.xlsx`, `State - American Literature`, `System - American Literature`, `System - American Literature & Composition.xls`, `System - American Literature and Composition.xls`, `System - American Literature.xls`. Correct.
- → `analytic_geometry` (10): `Analytic Geometry`, `Analytic Geometry_School.xlsx`, `Analytic Geometry_System.xlsx`, `School - Analytic Geometry`, `School - Analytic Geometry.xls`, `Spring 2017 EOC - School Level - Analytic Geometry.xlsx`, `Spring 2017 EOC - System Level - Analytic Geometry.xlsx`, `State - Analytic Geometry`, `System - Analytic Geometry`, `System - Analytic Geometry.xls`. Correct, distinct from `geometry`.
- → `biology` (10): `Biology`, `Biology_School.xlsx`, `Biology_System.xlsx`, `School - Biology`, `School - Biology.xls`, `Spring 2017 EOC - School Level - Biology.xlsx`, `Spring 2017 EOC - System Level - Biology.xlsx`, `State - Biology`, `System - Biology`, `System - Biology.xls`. Correct.
- → `coordinate_algebra` (10): `Coordinate Algebra`, `Coordinate Algebra_School.xlsx`, `Coordinate Algebra_System.xlsx`, `School - Coordinate Algebra`, `School - Coordinate Algebra.xls`, `Spring 2017 EOC - School Level - Coordinate Algebra.xlsx`, `Spring 2017 EOC - System Level - Coordinate Algebra.xlsx`, `State - Coordinate Algebra`, `System - Coordinate Algebra`, `System - Coordinate Algebra.xls`. Correct, distinct from `algebra_i`.
- → `economics_business_free_enterprise` (10): `Economics/Business/Free Enterprise`, `Economics_School.xlsx`, `Economics_System.xlsx`, `School - Economics`, `School - Economics.xls`, `Spring 2017 EOC - School Level - Economics.xlsx`, `Spring 2017 EOC - System Level - Economics.xlsx`, `State - Economics`, `System - Economics`, `System - Economics.xls`. Correct.
- → `geometry` (10): `Geometry`, `Geometry_School.xlsx`, `Geometry_System.xlsx`, `School - Geometry`, `School - Geometry.xls`, `Spring 2017 EOC - School Level - Geometry.xlsx`, `Spring 2017 EOC - System Level - Geometry.xlsx`, `State - Geometry`, `System - Geometry`, `System - Geometry.xls`. Correct.
- → `literature_and_composition_ii` (3, NEW): `School - Lit & Comp II`, `State - Lit & Comp II`, `System - Lit & Comp II`. Correct: the sheet titles read "Literature & Composition II" and the State Content Area "Literature and Composition II"; it is its own course and is not folded into `american_literature_and_composition` (the curriculum-era-distinct convention). Corroboration: the current GMAS assessment catalog (Georgia standards MCP `list_assessments`) lists four EOCs, Algebra I, Biology, **Literature II** and US History, so Literature II is now the slate's literature test, consistent with "replaced American Literature". No gold row carries the value (all rows fully suppressed), so the contract enum correctly omits it.
- → `physical_science` (13): `Physical Science`, `Physical Science_School.xlsx`, `Physical Science_System.xlsx`, `School - Phys Science Gr8`, `School - Physical Science`, `School - Physical Science.xls`, `Spring 2017 EOC - School Level - Physical Science.xlsx`, `Spring 2017 EOC - System Level - Physical Science.xlsx`, `State - Physical Science`, `State - Physical Science Gr8`, `System - Phys Science Gr8`, `System - Physical Science`, `System - Physical Science.xls`. Correct (Gr8 fold documented in the contract).
- → `us_history` (16): `School - History.xls`, `School - U S History.xls`, `School - US History`, `School - US History.xls`, `Spring 2017 EOC - School Level - United States History.xlsx`, `Spring 2017 EOC - System Level - United States History.xlsx`, `State - US History`, `System - History.xls`, `System - U S History.xls`, `System - US History`, `System - US History.xls`, `U S History_System.xlsx`, `U. S. History`, `U.S. History`, `US History_School.xlsx`, `United States History`. Correct.

**2c / 2d.** Both `gold_values_produced` sets equal the contract enums; `unmapped_count` 0 for both.

**2e Asian/PI conflation:** N/A. Gold has no `demographic` column (`SKIP: no demographic column`; validator "No demographic column (skipped)"); the bronze doc has no NHPI label (`NO_NHPI_LABEL_IN_BRONZE`), and the topic publishes no race breakdown at all.

**2f Mutual exclusivity:** N/A, no demographic column.

**Row-count reconciliation (manifest `row_counts.by_year`):**

| year | bronze | filtered (counted) | gold | ledgered reasons |
|---|---|---|---|---|
| 2015-2025 | identical to the pre-refresh manifest for every year (scripted diff: 0 differences) | | | footnote 150, all_metric_null 9 (pre-refresh totals) |
| 2026 | 3,271 | 712 | 2,559 | `fully_suppressed_row` 711, `all_metric_columns_null` 1, `footnote_row` 3 |
| total | 98,033 | 721 | 97,312 | footnote 153, fully_suppressed 711, all_metric_null 10 |

2026 explained from an independent raw count: School 512 + 913 + 534 + 506 = 2,465; System 198 + 209 + 196 + 198 + 1 trailing spacer row (`[None, ' ', None, …]` ending `System - Lit & Comp II`) = 802; State 4 → 3,271. Dropped: 512 + 198 + 1 Lit & Comp II rows (711) and the spacer (1). The three `^To achieve a reading status designation…` rows (one per Lit & Comp II sheet) are ledgered as `footnote_row` and, as in every earlier year, not counted in bronze. Gold 2026: School 913 + 534 + 506, System 209 + 196 + 198, State 3 = 2,559. **3b:** summed parquet rows = 97,312 = manifest `total_gold`.

## Column Coverage

2025-26 columns (same names as Era 9; compared sheet by sheet from raw header rows 1-2):

| bronze column | gold column | status |
|---|---|---|
| (filename + title row) | `year`, `administration` | MAPPED (2026, `full_year`) |
| sheet name (`<Level> - <course>`) | `subject` | MAPPED |
| `Content Area` (State sheets) | — | CORRECTLY EXCLUDED (redundant with sheet name) |
| `System Code` | `district_code` | MAPPED (3-digit, or 7-digit charter campus code) |
| `School Code` | `school_code` | MAPPED |
| `System Name`, `School Name`, `RESA ` / `RESA` | — | CORRECTLY EXCLUDED (dimension attributes) |
| `Number\nTested` | `num_tested` | MAPPED |
| `Reading Status^` → `% Below Grade Level (Lexile < 1185L)`, `% Grade Level or Above (Lexile ≥ 1185L)` | `pct_below_grade_level_lexile`, `pct_grade_level_or_above_lexile` | MAPPED; present only on `Lit & Comp II`, every cell `'--'`, so 0 non-null in 2026 gold |
| `Mean Scale Score` | `avg_scale_score` | MAPPED |
| `Standard Deviation` | `scale_score_std_dev` | MAPPED |
| `% Beginning / Developing / Proficient / Distinguished Learner`, `% Developing Learner & Above`, `% Proficient Learner & Above` | the six `pct_*_learner*` columns | MAPPED (÷100) |
| `SGP ` → `Number Received SGP`, `SGP Median`, `% SGP Low / Typical / High Growth` | `num_sgp_received`, `sgp_median`, `pct_sgp_*_growth` | MAPPED (Algebra CC with data; Lit & Comp II all `'--'`) |
| — | `enrolled_tested_rate` | NULL in 2026 by design (Full-Year 2020-2021 only) |

No new bronze column; the `_ALLOWED_POST_RENAME` guard would have raised on one. No gold column lacks a bronze source.

**Contract prose fidelity (2026 additions), contradictions only.** Checked against the bronze doc and the data: the topic purpose (2026 covers Algebra CC, Biology, US History only), `administration` ("Year 2026 has full_year rows only…"), `subject` ("3 in 2026 …; Literature & Composition II … published … with every value suppressed (tested count included) at every level, so it has no gold rows"), `num_tested` (never suppressed through 2024-25; 2025-26 Lit & Comp II rows dropped), `num_sgp_received` / `sgp_median` (2026 SGP is Algebra CC only, confirmed: 1,112 SGP rows in 2026, all `algebra_concepts_and_connections`; 199 half-point medians in 2026), `scale_score_std_dev` scope, and the quality-check counts (`0 mixed rows of 97,312`, `474 rows`, `all 4,702 SGP-bearing rows`, each re-counted in gold). No contradiction of the bronze doc. One contradiction of the data, not of the bronze doc: the `administration` sentence "The three slices are distinct cohorts, not duplicates" (Fix 1).

## Value-Level Spot Checks

**Complete 2026 comparison.** Independent re-parse of the three 2025-26 workbooks with openpyxl and my own header and subject maps (scratchpad `full2026.py`), joined to gold `year=2026` on (level, district_code, school_code, subject): 2,559 bronze rows with any metric, 2,559 gold rows, 0 bronze-only, 0 gold-only; per metric 0 null-pattern mismatches; max |bronze − gold| = 0.0 for counts, scale score, std dev and SGP median, ≤1.1e-16 for percentages. Rows skipped as fully empty: `('state', lit&comp II) 1, ('district', …) 198, ('school', …) 512`. 0 percentage cells in 2026 bronze sit within 1e-9 of 0 or 1 without being exact (the residue snap did not fire), and none is outside 0-100.

**4a Extreme rows (2026; 2015-2025 extremes are unchanged because those partitions are byte-identical to the approved snapshot):**

| metric | 2026 max / min gold row | bronze cell quoted | all-years max / min | verdict |
|---|---|---|---|---|
| `num_tested` | max 141765, State Algebra CC | `State - Algebra CC` row 3: `Number Tested 141765` | 143619 | MATCH |
| `num_tested` | min 1, School 622/0112 US History | `KIDSPEACE`, `Number Tested 1`, all metrics `'--'` | 1 | MATCH (metrics NULL) |
| `avg_scale_score` | max 710.0689655172414, School 708/0198 Algebra CC | `Mean Scale Score 710.0689655172414`, `% Distinguished Learner 100` | 718.69 | MATCH |
| `avg_scale_score` | min 416.8125, School 633/0807 Biology | `Mean Scale Score 416.8125`, `% Beginning Learner 93.75` | 370.07 | MATCH |
| `scale_score_std_dev` | max 94.48022051621236, School 761/4560 Biology; min 15.51491681183502, School 643/0116 Algebra CC | `Standard Deviation 94.48022051621236` / `15.51491681183502` | 120.89 / 6.36 | MATCH |
| `pct_beginning_learner` | max 1.0 (633/0807 Algebra CC, bronze `100`); min 0.0 (606/0105 Algebra CC, bronze `0`) | as quoted | 1.0 / 0.0 | MATCH |
| `pct_developing_learner` | max 0.6875 (761/0288 Algebra CC, bronze `68.75`) | | 0.909 | MATCH |
| `pct_proficient_learner` | max 0.7333333333333333 (761/0180 Biology, bronze `73.33333333333333`); min 0.0 (612/0115 US History) | | 0.964 / 0.0 | MATCH |
| `pct_distinguished_learner` | max 1.0 (623/5052 Algebra CC, bronze `100`) | | 1.0 | MATCH |
| `pct_developing_learner_or_above` / `pct_proficient_learner_or_above` | max 1.0 (606/0105, bronze `100` / `100`); min 0.0 (633/0807, 612/0115) | | 1.0 / 0.0 | MATCH |
| `num_sgp_received` | max 117917 (State Algebra CC, bronze `Number Received SGP 117917`); min 1 (631/0117, bronze `1`, every other metric `'--'`) | | 118099 / 1 | MATCH |
| `sgp_median` | max 89.5 (625/0115, bronze `SGP Median 89.5`); min 5.0 (664/0292, bronze `5`) | | 92.5 / 4.0 | MATCH |
| `pct_sgp_low_growth` | max 1.0 (664/0292, bronze `100`) | | 1.0 | MATCH |
| `pct_sgp_typical_growth` | max 0.5555555555555556 (606/0105, bronze `55.55555555555556`) | | 0.652 | MATCH |
| `pct_sgp_high_growth` | max 0.9107142857142857 (660/1326, bronze `91.07142857142857`) | | 0.968 | MATCH |

No 2026 value sets a new all-years extreme; all lie inside the contract ranges.

**4b Ordinary traces (2026, all columns):**

- School 601/0103 Algebra CC (`School - Algebra CC`, Excel row 4): bronze `Number Tested 230, Mean 525.7521739130435, SD 59.998648962701914, %Beg 21.304347826086957, %Dev 28.26086956521739, %Prof 31.73913043478261, %Dist 18.695652173913043, %Dev&Above 78.69565217391305, %Prof&Above 50.43478260869565, #SGP 115, SGP Median 39, %Low 46.08695652173913, %Typical 30.434782608695652, %High 23.47826086956522`. Gold: `full_year`, 230, 525.7521739130435, 59.998648962701914, 0.21304347826086958, 0.2826086956521739, 0.3173913043478261, 0.18695652173913044, 0.7869565217391304, 0.5043478260869565, 115, 39.0, 0.4608695652173913, 0.30434782608695654, 0.23478260869565218. MATCH.
- Charter campus 7830644/0644 (The Anchor School) Algebra CC, school row 916 and system row 212: bronze `Number Tested 24, Mean 511.125, SGP Median 25.5, %Low 54.54545454545455`. Gold school and district rows: `district_code '7830644'`, 24, 511.125, 25.5, 0.5454545454545455. MATCH.
- District 601 Biology (`System - Biology` row 4): bronze `221, 507.04977375565613, SD 63.36540684032174, %Beg 30.316742081447963 … %Prof&Above 36.65158371040724`. Gold: 221, 507.04977375565613, 63.36540684032174, 0.3031674208144796 … 0.3665158371040724; SGP NULL (no SGP block on Biology). MATCH.
- State US History (`State - US History` row 4): bronze `United States History, 94080, 511.17917729591835, 59.21729281956827, 31.476403061224488 …`. Gold: geography NULL, 94080, 511.17917729591835, 59.21729281956827, 0.3147640306122449. MATCH.

**Lit & Comp II drop (the refresh's main judgment).** Raw inventory of the metric cells on the three sheets: School 8,192 cells (512 rows × 16 metric columns), System 3,168 (198 × 16), State 16 (1 × 16), and every one is `'--'`, `Number Tested` included. The only non-marker cells are codes, names and RESA. No school or system appears only on the Lit & Comp II sheet (0 of 512 schools, 0 of 198 systems), so every entity in the dropped rows still has 2026 rows on another subject. Verdict: **dropping is right.** Keeping them would publish 711 rows with every metric NULL, `num_tested` included (breaking `num_tested_never_null`), and add a `literature_and_composition_ii` enum value (a minor version bump) for a course with no data. Nothing else was lost; the fact of the suppression is stated in the purpose, `subject`, `num_tested` and quality-check prose.

**4c Year attribution:** the transform's `_parse_filename` run over all 75 bronze files (scratchpad `parse_all.py`): the bare-range pattern `^(\d{4})-(\d{4})-EOC` matches only the three 2025-2026 files. Every older file's first match is one of the four unchanged earlier patterns (all start with Winter / Spring / Full), so the new pattern cannot capture an older file. Every direct-xlsx title agrees with the parsed administration and year (e.g. `Winter 2024 Georgia Milestones…` → winter/2025; `Full Year 2024-2025 (Fall, Winter, Spring)` → full_year/2025). The 2025-26 titles all start with `Full Year 2025-2026`, which the reader asserts in code; a token-less file of any other shape raises.

**2026 administration and double counting.** Full-year-sized counts. State Algebra CC 2026 is 141,765 vs 2025 full_year 143,619 and spring 121,904; Biology 132,987 vs 137,860 / 102,604; US History 94,080 vs 100,192 / 72,682. Year 2026 holds only `full_year` rows (`administration` values in the 2026 partition: `['full_year']`), so no 2026 administration is double-counted inside the year. (Across administrations the topic does double-count; see Fix 1.)

**4d Aggregate feasibility (aggregates come from bronze):** 2026 state N = Σ district N = Σ school N exactly for all three subjects (141,765; 132,987; 94,080). For all 603 district rows, district N = Σ school N (0 differ, 0 below max school N). Mean feasibility screen (140-820 fill bounds): 589 checked, 0 violations. On the 497 fully covered districts, |district mean − N-weighted school mean| ≤ 1.1e-13. The same count reconciliation holds in every year (district = Σ school on every district row that has school rows; state = Σ district on every state row).

**4e Dedup tie-break:** N/A. Each (year, administration, detail level) comes from exactly one file, including 2026; the collision guard runs before the dedup.

**4f Suppression semantics (2026):** `'--'` is the only marker. Example: 622/0112 US History, bronze `Number Tested 1`, `Mean Scale Score '--'` … → gold `num_tested 1`, all metrics NULL, row kept. Partial SGP suppression: 643/0116 Algebra CC, bronze `Number Received SGP 4, SGP Median '--'`, bands `'--'` → gold `num_sgp_received 4`, median and bands NULL. Fully suppressed (`Number Tested '--'`): the Lit & Comp II rows, dropped and ledgered as above.

**FK / charter codes (2026 and all years, against the rebuilt dimensions):** 2026 has 209 district codes, 28 of them 7-digit campus codes (11 `state_charter`, 17 `commission_charter`) and 0 bare `782`/`783`. Every 7-digit school row's code tail equals its `school_code` (0 of 62 differ). All 917 2026 (district, school) pairs are in `schools.parquet`. Eight pairs first appear in 2026 (e.g. `7820619/0619` Utopian Academy for the Arts Trilith, `7830644/0644` The Anchor School, `623/0207` Barnhardt Academy); all eight were already in the pre-rebuild dimension, and their bronze names match the dimension names. All years: 224 district keys and 1,195 school keys, 0 missing against the rebuilt dims and 0 against the pre-rebuild dims; no `district_type` changed in the rebuild. The State Schools stay keyed `799` in 2026, as in 2024-2025.

## Validation Cross-Read

`_validation.json`: passed, 24 pass / 0 fail / 0 warning. `contract_parquet_schema` (36 files), `contract_quality_sql` (37 checks), `grain_uniqueness`, `foreign_keys` (`district_code -> districts: all 224 keys resolve`, `school_code -> schools: all 1195 keys resolve`) all pass; no null-rate-spike warning. Freshness: transform mtime 02:39:08Z < manifest 02:40:49Z < validation 02:43:26Z (2026-10-25 UTC); `read_loss` absent (0 events). `check_bronze_freshness.py`: `PASS: all 75 bronze file checksums match; no unanalyzed files`.

**Contract version / schema_hash.** `version: 1.1.0`; `schema_hash` `1b2606493498433fc1aec50e789777559ca5c3e707a30e160287239d3c18d243`, identical to the pre-refresh contract. The contract diff touches only prose, `example_queries`, `value_coverage`, `year_range`, `available_years` and the summary. No column, enum value or grain changed (`literature_and_composition_ii` never reaches gold, so the `subject` enum is unchanged), so the policy (minor bump for a new enum value or column) needed no bump. Correct.

**5b §4b masking audit.** No impossible-value mask exists. `_null_suppression_markers` and the new `_null_markers_drop_fully_suppressed` null suppression markers. The second also drops rows, and that drop is ledgered (`fully_suppressed_row` 711, year 2026) and documented in the contract (`num_tested` description, `num_tested_never_null` description, `subject` description, purpose). The two-sided residue snap did not fire on any 2026 cell.

**Reader change side effects.** Gold 2015-2025 vs the pre-refresh snapshot (scratchpad `regress.py`): frames equal (exact), 0 byte-different parquet files, per-year manifest row counts, per-file `bronze_rows` / `bronze_columns` and per-year `metric_stats` all identical, and the hash over the 2015-2025 files is `dca4c0a0…`, the 2026-10-09 approved baseline. The post-read mask (`pdf.isin(_TOPIC_SUPPRESSION_VALUES)` + `mask`) is equivalent to the old `na_values` for every earlier file. No side effect.

**5c §15b coverage.** The authored checks cover the within-row invariants (level partition, cumulative shares, Lexile complement, SGP bands and co-null, era scopes, atomic suppression, `num_tested` never NULL). Two cross-row invariants hold on 100% of gold and are not authored: `full_year` = `winter` + `spring` (Fix 1) and the geography rollups (Fix 2).

**5d v1 parity, snippet output verbatim:**

```
DIFFERS from v1
  v1:  8b4e9b2ac0943218d56ae2bfdec56bd7e97bec49f31c3e45eff556ea4c156823
  now: d75245c13aabcb0faf3b258be661b4876555ed80dc0cc2cc5266d9a6414ecd15
```

Explanation: `8b4e9b2a…` (v1, 2026-06-04) → `5838202f…` by `38f21e24` (2026-06-24, `num_received_sgp` → `num_sgp_received`, `pct_enrolled_tested` → `enrolled_tested_rate`; documented in the 2026-09-03 review). Then → `dca4c0a0…` by `9a1f8e8a` (2026-10-08, two-sided snap of percent residue to 0/1), re-approved in `6e9e8841` (2026-10-09). Now → `d75245c1…` only by the new `year=2026` partition: the hash over the current 2015-2025 files is exactly `dca4c0a0…`. Every step is intentional; nothing unexplained.

## Cross-Era Consistency

- **Overlap years:** none at the file level. The new 2026 files feed only (2026, full_year).
- **2025 → 2026 continuity (state, full_year):** Algebra CC N 143,619 → 141,765, mean 521.49 → 528.31; Biology 137,860 → 132,987, 520.90 → 526.66; US History 100,192 → 94,080, 509.81 → 511.18; SD and SGP median (50 → 50) stable. No >10× jump and no 1.5-2× shift. The adjacent-pair sweep's 10 flags are all pre-existing and explained (2016-2017 algebra/geometry curriculum transitions, the 2021 → 2022 post-COVID full-year rebound); none touches 2026.
- **Cross-year NULL sweep (3c snippet output verbatim):**

```
FLAG scale_score_std_dev: ~100% NULL only in [2016, 2017, 2018, 2019, 2020, 2021]
FLAG pct_below_grade_level_lexile: ~100% NULL only in [2015, 2016, 2017, 2026]
FLAG pct_grade_level_or_above_lexile: ~100% NULL only in [2015, 2016, 2017, 2026]
FLAG num_sgp_received: ~100% NULL only in [2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024]
FLAG sgp_median: ~100% NULL only in [2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024]
FLAG pct_sgp_low_growth: ~100% NULL only in [2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024]
FLAG pct_sgp_typical_growth: ~100% NULL only in [2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024]
FLAG pct_sgp_high_growth: ~100% NULL only in [2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024]
FLAG enrolled_tested_rate: ~100% NULL only in [2015, 2016, 2017, 2018, 2019, 2020, 2022, 2023, 2024, 2025, 2026]
```

  The one new flag is Lexile 2026, which has no literature rows: the only literature sheet (Lit & Comp II) is fully suppressed, and the Lexile columns exist only on literature sheets. Explained. The rest are unchanged documented era scopes (std dev: Spring-2015 System, then 2022+; SGP from 2025; enrolled rate Full-Year 2020-2021 only). The 2026 null shares are core metrics 8.1% (suppressed small cells), SGP 56.5-60.5% (Algebra CC only), Lexile and enrolled rate 100%.

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| Silent column drops | PASS | Unknown-header guard intact; 2026 headers identical to Era 9; all-marker columns are dropped then re-added NULL by `harmonize_columns`, as before. |
| Era routing | PASS | 2026 files → `xlsx_multi_sheet` (manifest); a token-less filename on any other shape raises. |
| Filter logic logged + justified | PASS | Three distinct ledger reasons; 2026 = 711 fully suppressed + 1 spacer + 3 footnotes, matching the raw scan. |
| Normalization map completeness | PASS | 121/121 labels mapped; `_canonical_subject` raises on unknowns. |
| `strict=False` casts | PASS | 2026 null pattern equals the bronze `'--'` pattern on every cell, so the cast nulled nothing else. |
| Dedup keys + tie-break | PASS / N/A | No overlapping files; collision guard first. |
| Year extraction | PASS | Verified on all 75 files; title-row assertion on the token-less files. |
| Multi-sheet reader change (post-read mask) | PASS | 2015-2025 gold byte-identical; equivalent to `na_values`. Minor robustness note: a fully suppressed row whose marker had stray whitespace (e.g. `' -- '`) would miss the exact-match `isin` and be dropped as `all_metric_columns_null` instead (same outcome, other ledger reason); no such cell exists. |
| §4b masks (5b) | PASS | None needed; the row drop is ledgered and documented. |
| Additivity across `administration` | FLAG | Fix 1. |

## Required Fixes

### Fix 1: Declare `administration` non-additive; `full_year` is the sum of `winter` + `spring`, not a distinct cohort
- **Severity**: MEDIUM
- **Issue**: In every year that has all three administrations (2022-2025), each `full_year` row is exactly the union of the same entity's `winter` and `spring` rows. Its `num_tested` equals winter + spring, and its mean scale score is their N-pooled mean. The served `administration` description says "The three slices are distinct cohorts, not duplicates", and the contract declares no `non_additive`. So MCP `aggregate` (and any consumer) summing `num_tested` / `num_sgp_received` across administrations gets about 2× totals through 2025 with no `non_additive_sum` advisory, and 1× in 2026, where only `full_year` exists. This refresh therefore adds an artifactual ~50% drop in any per-year sum from 2025 to 2026.
- **Evidence**: DuckDB over gold: `FY != W+S violations: (0,)` on `FY rows compared: (11912,)` (every `full_year` row of 2022-2025, all levels); `W/S rows lacking an FY row: []`; `rows, max |FY mean - pooled(W,S) mean|: (5717, 1.1368683772161603e-13)`. State 2025 Biology: full_year 137,860 = winter 35,256 + spring 102,604; Algebra CC 143,619 = 21,715 + 121,904; US History 100,192 = 27,510 + 72,682. Repo precedent for the same pattern: `enrollment_by_grade` declares `enrollment_period` non-additive, `act_scores` declares `test_component`.
- **Location**: `main()` → the `write_data_dictionary(...)` call (the `administration` column description; new `non_additive=` kwarg; `quality_checks=`).
- **Suggested fix**: (1) Add `non_additive=[{"column": "administration", "reason": "A full_year row is the year's winter and spring rows combined (its num_tested equals winter + spring on every 2022-2025 row), so adding full_year to winter or spring counts the same test sittings twice. Year 2026 has full_year rows only."}]`. The scoping (`values` / `metrics`) is the fixer's call, but every count column is affected. (2) Replace "The three slices are distinct cohorts, not duplicates" with something like "full_year is the combined total of that school year's winter and spring windows (its counts equal winter + spring), so the three rows are not separate cohorts: compare like with like, and never add full_year to the others." Make the same correction to the docstring bullet and the `notes` entry. (3) Author the invariant as a quality check (verified 0 on current gold): `SELECT COUNT(*) FROM {object} f LEFT JOIN {object} w ON w.administration = 'winter' AND w.year = f.year AND w.subject = f.subject AND w.district_code IS NOT DISTINCT FROM f.district_code AND w.school_code IS NOT DISTINCT FROM f.school_code LEFT JOIN {object} s ON s.administration = 'spring' AND s.year = f.year AND s.subject = f.subject AND s.district_code IS NOT DISTINCT FROM f.district_code AND s.school_code IS NOT DISTINCT FROM f.school_code WHERE f.administration = 'full_year' AND (w.num_tested IS NOT NULL OR s.num_tested IS NOT NULL) AND f.num_tested <> COALESCE(w.num_tested, 0) + COALESCE(s.num_tested, 0)`. All of this sits outside `schema_hash`: no version bump, no gold change.

### Fix 2: Author the geography count-rollup invariants
- **Severity**: LOW
- **Issue**: District `num_tested` equals the sum of its school rows on every district row that has school rows (all years), and state `num_tested` equals the sum of district rows on every state row. Neither is authored, so a future mis-keyed or duplicated school row would pass validation. The fixed 2017 `7991895/1894` mis-key is exactly this class of error.
- **Evidence**: DuckDB over gold: `district != sum(schools): (0,)`, `state != sum(districts): (0,)`; per year, district rows equal to their school sum: 2,593/2,593 comparable rows in 2015 … 603/603 in 2026 (the 23 / 27 / 11 district rows in 2015-2017 without school children are not comparable).
- **Location**: `main()` → `write_data_dictionary(quality_checks=...)`.
- **Suggested fix**: Add two checks. District: `SELECT COUNT(*) FROM {object} d JOIN (SELECT year, administration, subject, district_code, SUM(num_tested) n FROM {object} WHERE school_code IS NOT NULL GROUP BY ALL) s ON s.year = d.year AND s.administration = d.administration AND s.subject = d.subject AND s.district_code = d.district_code WHERE d.school_code IS NULL AND d.district_code IS NOT NULL AND d.num_tested <> s.n`. State: the same against the district sum. Both return 0 today. If a future source suppresses small school counts, relax the district check to `d.num_tested < s.n`.

## NEEDS_JUDGMENT

### Judgment Call 1: "winter = mid-year retest" may misdescribe the winter administration
- **Severity if confirmed**: LOW
- **Suspicion**: The served `administration` description, purpose and notes call winter a "mid-year retest" cohort. The data look more like a regular end-of-first-semester window (students finishing a course in the fall, plus retesters) than a retest-only group.
- **Evidence available**: Winter carries 10-45% of a year's sittings (e.g. US History 27-28% in 2023-2025, Economics 43-45% in 2015-2019). Winter state means run from about 26 points below spring to 38 above (Physical Science 2018 −25.7; US History 2025 +1.1; Geometry 2016-2019 +32 to +38). A retest-only cohort should score consistently and clearly lower. Winter also enters `full_year` as an ordinary component (Fix 1). A web search turned up only district testing pages (not authoritative), which describe the December window as the regular EOC window, with mid-month administrations for missed tests.
- **Why uncertain**: No GaDOE definition is in bronze (the titles say only "Winter YYYY"); the bronze doc itself states "retest", so this is not a bronze-doc contradiction. Pre-existing, not introduced by this refresh.
- **Location**: `write_data_dictionary` `description=`, the `administration` column description, `notes=`, the module docstring; `bronze-data-structure.md` Overview/Summary.
- **If confirmed, suggested fix**: Reword to "winter = the December (end of first semester) administration, including retests", in the contract prose and the bronze doc. Prose only, no version bump.

## Notes

- **Contract:** `version` 1.1.0, `schema_hash` `1b2606493498433fc1aec50e789777559ca5c3e707a30e160287239d3c18d243` (unchanged). Validation: 24 pass / 0 fail / 0 warning; 37 quality checks pass. Gold 97,312 rows (2026: 2,559, all `full_year`).
- **Not counted as a finding (per brief):** `scripts/check_contracts.py` fails locally on every contract (installed datacontract-cli too old for apiVersion v3.2.0); not run.
- **Bronze-doc drift (unserved, no fix required):** the Gold Schema Classification table still proposes `sgp_median` as "Int64" (gold is Float64 for half-point medians) and `Standard Deviation` as "Era 8+ only", and the Summary says Standard Deviation appears "from 2023-2024 onwards". The doc's own Corrections section (2026-06-12) and the contract give the correct scope.
- **Watch item:** if GaDOE re-issues `2025-2026-EOC-*` with Literature & Composition II results (e.g. after standard setting) or publishes a Winter-2025 / Spring-2026 file, the freshness gate will catch the new checksums. Lit & Comp II rows would then reach gold as `literature_and_composition_ii`, a new enum value and a minor version bump. They would also fail `lexile_metrics_only_on_literature_subjects` and `sgp_metrics_only_on_sgp_subjects`, which list only the two older literature courses; that failure is loud, which is the right default.
- **Assumption:** "GaDOE published no Winter 2025 or Spring 2026 file" rests on the bronze doc's 2026-10-24 provenance note; this review did not re-check the download page.
- **Scratch scripts** (all under `<scratchpad>/eoc_claude_review/`): `regress.py` (2015-2025 vs snapshot), `bronze2026.py` (raw titles, counts, Lit & Comp II inventory), `full2026.py` (cell-by-cell 2026 comparison), `extremes2026.py`, `trace.py`, `parse_all.py` (filename parser over 75 files), `litonly.py`, `snap2026.py`, `names2026.py`.

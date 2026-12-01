# Data Review: act_scores

**Date**: 2026-10-25
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Refresh review for school year 2024-25 (`year = 2025`). Gold is accurate. All 3,307 gold 2025 rows reconcile with `act_scores_2025.csv` (2,325 school + 976 district + 6 state rows, 0 mismatches on both metrics). The four schools with no Science row stay without one. `7830103` and the 10 new school keys resolve in the dimensions. 2004-2024 gold is **byte-identical** to the pre-refresh snapshot, and that snapshot's hash equals the approved baseline `6bc08901…`.

The enhanced ACT does not change the 2025 file's columns, component labels or score ranges. The contract's new prose about it is accurate. It is enough for consumers: the composite-basis mix moves the composite about −0.03, below the source's 0.1 precision, so I see no comparability break that the contract leaves unstated. v1 parity is **DIFFERS**, fully explained: v1 predates the 2004/2007/2009 repairs and the 2006 rounding, and the new 2025 partition adds three files. There are two LOW contract-prose fixes:

- One forecast clause names the wrong rollout mechanism.
- Two consumer caveats sit only in `notes=`, which `write_data_dictionary` ignores.

There is also one carried-over judgment call about 2012-2013, which has new supporting evidence.

## Manifest Verification

**Categorical map table**

| Column | Entries | Bronze seen | Unmapped | Status |
|--------|---------|-------------|----------|--------|
| `test_component` | 12 | 12 (all map keys observed) | 0 | PASS |

**2a Completeness.** The 2025 bronze `TEST_CMPNT_TYP_CD` values are `Composite` 401, `English` 401, `Mathematics` 401, `Reading` 401, `Science` 397 and `Writing Subscore` 324 (raw value counts). These are the six Era 4 labels the structure doc lists; no value is new in 2025. `bronze_values_seen` still lists the 12 documented labels across all eras. `files_processed` has 22 files: 4 era_1, 3 era_2, 13 era_3, 2 era_4 (2024, 2025).

**2b Full map review (every entry)** (unchanged map; the 2025 file uses six of these entries)

| Bronze label | Gold value | Correct? |
|--------------|-----------|----------|
| `Composite` | `composite` | Yes. In 2025 it can be EMRS (legacy) or EMR (enhanced). The label is still right; the basis is documented in the contract. |
| `English` | `english` | Yes |
| `Mathematics` | `mathematics` | Yes |
| `Reading` | `reading` | Yes |
| `Science` | `science` | Yes. Optional on the enhanced ACT from 2025 (see below). |
| `Writing Subscore` | `writing_subscore` | Yes. 2025 is on the 2-12 scale: school 5.2-8.0, district 5.5-7.7, state 6.7. |
| `Combined English Writing` | `combined_english_writing` | Yes. 2011-2015 only, not in 2025. |
| `Composite All Students` (Era 1/2 header) | `composite` | Yes |
| `English All Students` | `english` | Yes |
| `Mathematics All Students` | `mathematics` | Yes |
| `Reading All Students` | `reading` | Yes |
| `Science Reasoning All Students` | `science` | Yes. ACT's older name for the same section. |

**2c Contract cross-check.** `gold_values_produced` is {combined_english_writing, composite, english, mathematics, reading, science, writing_subscore}, the same as the contract `enum`. PASS.

**2d Unmapped.** `unmapped_count` = 0. PASS.

**2e Asian/PI conflation (Risk 1).** There is no `demographic` column in gold. The grep for NHPI labels finds only the Era 1 headers `Composite Asian-American/Pacific Islander` etc. Those belong to the 48 demographic columns that are dropped as unusable. **N/A.**

**2f Mutual exclusivity (Risk 6).** No `demographic` column. **N/A (single convention, all students).**

**Row-count reconciliation**

| Year | Era | Bronze rows | Explicit filters | Gold rows | Derivation |
|------|-----|-------------|------------------|-----------|------------|
| 2004 | 1 | 519 | 1 (`national_benchmark_row`) | 2,590 | (519 − 1) × 5 |
| 2005-2010 | 1-2 | 523 / 526 / 540 / 543 / 556 / 555 | 0 | 2,615 / 2,630 / 2,700 / 2,715 / 2,780 / 2,775 | bronze × 5 |
| 2011-2021, 2023 | 3 | 2,785 … 2,443 | 0 | 4,037 … 3,505 | school rows + district groups + state rows (7 to 2015, 6 from 2016) |
| 2022 | 3 | 2,413 | 20 (`all_null_duplicate_school_row`) | 3,481 | (2,413 − 20) + 1,082 + 6 |
| 2024 | 4 | 2,402 | 0 | 3,415 | 2,402 + 1,007 + 6 |
| **2025** | **4** | **2,325** | **0** | **3,307** | **2,325 school + 976 district + 6 state** |
| **Total** | | **42,293** | **21** | **74,234** | Parquet row sum is 74,234 (66 files), equal to manifest `total_gold`. |

Assessment:

- **2025.** The bronze has 976 distinct (district, component) groups and 0 divergent groups, and 6 state groups, so 2,325 + 976 + 6 = 3,307. The expansion factor is 1.422, the same as 2024 (1.422). The file covers 401 schools in 169 districts (2024: 413 / 175). 22 school keys from 2024 do not appear and 10 new ones do: 413 − 22 + 10 = 401.
- **2004-2024.** Per-year and per-level counts equal the pre-refresh snapshot (0 mismatches over 63 year × level groups).

## Column Coverage

| Bronze column (2025, Era 4) | Gold column | Status |
|---------------|-------------|--------|
| `#ASSMT_CD` | — | CORRECTLY EXCLUDED. A constant `ACT` (2,325 rows), and the existing hard-stop asserts it. |
| `HIGHEST_RECENT_IND` | — | CORRECTLY EXCLUDED. A constant `Highest` (2,325 rows), and the **new** hard-stop in `_validate_era34_constants` asserts it (passes for 2024 and 2025). |
| `LONG_SCHOOL_YEAR` | `year` | MAPPED. The single value `2024-25` → 2025, cross-checked against the filename. |
| `SCHOOL_DSTRCT_CD` | `district_code` | MAPPED. Lengths are 3 and 7. The six 7-digit codes (`7820108`, `7820412`, `7820613`, `7830103`, `7830210`, `7991893`) are kept unchanged. |
| `SCHOOL_DSTRCT_NM`, `INSTN_NAME` | — | CORRECTLY EXCLUDED (dimensions) |
| `INSTN_NUMBER` | `school_code` | MAPPED. Always 4 chars in raw 2025. The reader infers Int64, and `zfill(4)` restores the string; the full join on the raw strings matched every row. |
| `SUBGRP_DESC` | — | CORRECTLY EXCLUDED. `All Students` only, and the hard-stop asserts it. |
| `TEST_CMPNT_TYP_CD` | `test_component` | MAPPED |
| `INSTN_NUM_TESTED_CNT` / `INSTN_AVG_SCORE_VAL` | `num_tested` / `avg_score` (school rows) | MAPPED. `TFS` (862 each, always paired) → NULL. |
| `DSTRCT_NUM_TESTED_CNT` / `DSTRCT_AVG_SCORE_VAL` | district rows | MAPPED. `TFS` (451 rows each, always paired) → 419 NULL district groups. |
| `STATE_NUM_TESTED_CNT` / `STATE_AVG_SCORE_VAL` | state rows | MAPPED. One value per component. |
| `NATIONAL_NUM_TESTED_CNT` / `NATIONAL_AVG_SCORE_VAL` | — | CORRECTLY EXCLUDED. The gold schema has 6 columns and no national data. The 2025 publisher error (`1380130.` on every row including Writing Subscore) cannot reach gold. The gold 2025 state writing count is 1,711, which comes from `STATE_NUM_TESTED_CNT`. |

No fabrication: every gold column traces to bronze. The column layout is identical to 2024 (17 headers, same order).

**Contract prose fidelity.** I audited the refreshed prose against the bronze doc and ACT's own statements:

- Year range 2004-2025, no gaps; `available_years` includes 2025.
- "TFS marker in 2011-2025 sources".
- "a school can lack a science row": 4 schools.
- "science num_tested can be below the composite": 121 schools; state 12,190 vs 12,390.
- The enhanced composite is "English, mathematics and reading only".
- Science is optional.
- The equipercentile linking and interchangeability claim is ACT Research R2515, confirmed in ACT's summaries.
- Legacy composites keep science. ACT's counselor blog says composites "from tests taken prior to the rollout of the new Composite score will not change".
- The "Highest" basis matches `HIGHEST_RECENT_IND`.
- The `avg_score` description's writing range "4.2-8.5 in all other years" still holds: 2025 runs 5.2-8.0.

One clause disagrees with the bronze doc (Fix 1). The `schema_hash` is unchanged (`066aaae8…`) and `version` stays 1.1.0. That is correct, because adding a year is not a schema change.

## Value-Level Spot Checks

The 2025 file got a **100% reconciliation** in place of a sample. Every gold 2025 row was joined to the raw bronze strings (`pl.read_csv(..., infer_schema_length=0)`, with `TFS` → NULL):

- school rows: 2,325/2,325 matched, 0 bronze-only, 0 gold-only, **0 value mismatches**;
- district rows: 976/976 matched to the bronze `DSTRCT_*` groups, **0 mismatches**, `school_code` NULL on all 976;
- state rows: all 6 matched (table below), `district_code` and `school_code` NULL;
- co-null: 0 rows anywhere with only one metric NULL. In bronze, 0 rows with `TFS` in one INSTN or DSTRCT column but not the other.

The traces below quote individual bronze lines from `act_scores_2025.csv`.

**Extreme rows (4a)**

| # | Trace | Bronze (row · values) | Gold | Verdict |
|---|-------|-----------------------|------|---------|
| E1 | 2025 max `avg_score` | row 1180 · 667 / 1019 Gwinnett School of Mathematics, Science… · Reading `INSTN 45 / 30.1` (district 920 / 24) | 2025/667/1019/reading → 45 / 30.1 | MATCH |
| E2 | 2025 min `avg_score` | row 1644 · 706 / 1064 Kendrick High School · Writing Subscore `INSTN 13 / 5.2` (district 56 / 5.9) | 2025/706/1064/writing_subscore → 13 / 5.2 | MATCH |
| E3 | 2025 min non-writing `avg_score` | row 1849 · 721 / 5566 Laney High School · English `INSTN 17 / 11.7` | 2025/721/5566/english → 17 / 11.7 | MATCH |
| E4 | 2025 max `num_tested` | `STATE_NUM_TESTED_CNT` Composite = 12390, `STATE_AVG_SCORE_VAL` = 21.5 | 2025 state composite → 12,390 / 21.5 | MATCH |
| E5 | 2025 min `num_tested` (112 rows = 10: 86 school, 26 district) | rows 360-364 · 631 / 0114 Elite Scholars Academy · `INSTN 10` on all 5 sections, 22.3 / 23 / 19 / 25.6 / 21.7 | 631/0114 → 10 / 22.3, 23.0, 19.0, 25.6, 21.7 | MATCH. The n<10 floor holds (`suppression_floor_2011_onward` passes). |
| E6 | Global max / min, all years (regression) | 2023 667/1019 Reading `'76'`, `'30.6'` · 2011 730/190 Writing Subscore `'13'`, `'4.2'` · 2013 Composite `STATE_NUM_TESTED_CNT` `['62743']` · 2004 `732:ALL` Tattnall County, composite None, n `'1'` | 30.6 (2023) · 4.2 (2011) · 62,743 (2013) · 1 (305 rows, 2004 732 district first) | MATCH. 2025 sets no new global extreme. |

**2025 refresh-specific traces**

| # | Check | Bronze | Gold | Verdict |
|---|-------|--------|------|---------|
| R1 | State rows, all 6 components | Composite 12390/21.5 · English 12389/20.7 · Mathematics 12389/20.7 · Reading 12389/22.7 · Science **12190**/21.6 · Writing Subscore 1711/6.7 | identical | MATCH |
| R2 | Four schools with no Science row | 611/0286 Northeast HS, 611/0386 Southwest HS, 669/0189 West Hall HS, 7820108/0108 Mountain Education HS. 17 bronze rows (C/E/M/R, and Writing for West Hall), all `TFS` at school level. **0 bronze Science rows** for these keys. | 17 gold rows, NULL / NULL; **no science row** for any of the four | MATCH. Not fabricated. |
| R3 | Science n below Composite n | — | 121 schools with science < composite (gap 1: 82, 2: 26, 3: 7, 4: 4, 5: 2), 0 with science > composite. 64 districts with science < composite. (2022: 0 schools, 2023: 3, 2024: 0.) | MATCH with bronze doc §ETL-22 |
| R4 | New district `7830103` | 5 rows, `State Charter Schools II- Statesboro STEAM Ac…` / `0103` Statesboro STEAM Academy, all `TFS` | 5 school + 5 district rows NULL / NULL. The districts dim has `7830103` Statesboro STEAM Academy, `commission_charter`. | MATCH |
| R5 | 10 school keys new vs 2024 | 611/0286, 634/0114, 644/0315, 653/2050, 675/3050, 681/0196, 716/2050, 742/3050, 761/0306, 7830103/0103 | All 10 resolve in the schools dim (e.g. 644/0315 Tapestry Public Charter School). Only 644/0315 never appeared in 2004-2024. The FK check covers 547 school keys (546 before the refresh). | MATCH |

**Ordinary traces (4b): one entity per era.** 2004-2024 gold is byte-identical to the pre-refresh snapshot, and 2004-2024 bronze checksums are unchanged (`check_bronze_freshness.py`: "PASS: all 22 bronze file checksums match"). So the prior review's Era 1-4 traces (2004 Appling / `69::ALL9` repair, 2005, 2007 swaps, 2008, 2011, 2018, 2022 twins, 2024) still hold without re-running. New for 2025:

| # | Entity | Bronze | Gold | Verdict |
|---|--------|--------|------|---------|
| O1 | 601 / 0103 Appling County HS (all suppressed) | 5 rows (no Writing row), `TFS` in all four INSTN and DSTRCT cells | school and district rows × 5 → NULL / NULL; no writing row | MATCH |
| O2 | 633 / 0103 Kell HS + Cobb County | Composite INSTN 50/21.4, DSTRCT 1245/23 · English 50/20.3, 1245/22.4 · Mathematics 50/21, 1245/22.1 · Reading 50/22.1, 1245/24.2 · Science **48**/21.9, **1231**/22.9 · Writing 10/6.8, 159/6.7 | school 50/21.4, 50/20.3, 50/21.0, 50/22.1, 48/21.9, 10/6.8. District 1245/23.0, 1245/22.4, 1245/22.1, 1245/24.2, 1231/22.9, 159/6.7. | MATCH. The per-component counts (science 48 < 50) are kept. |
| O3 | 725 / 0196 Seminole County Middle/High (single-school district) | C/E/M/R 13 / 19.8, 18.8, 18.2, 21.5 · Science 12 / 19.8 · Writing `TFS` (school and district identical) | school = district: 13 / 19.8, 18.8, 18.2, 21.5; science 12 / 19.8; writing NULL / NULL | MATCH |
| O4 | 625 / 0108 Early College Program (school suppressed, district published) | INSTN `TFS` × 6; DSTRCT 114/19.6, 114/18.5, 114/18.8, 114/20.9, 113/19.8, 31/6.8 | school NULL × 6; district 114/19.6, 114/18.5, 114/18.8, 114/20.9, 113/19.8, 31/6.8 | MATCH |
| O5 | 7820412 / 0412 Georgia Connections Academy (7-digit) | 11/18.5, 11/17, 11/15.8, 11/21.8, Science 10/19.7, Writing `TFS` | school = district: 11/18.5, 11/17.0, 11/15.8, 11/21.8, 10/19.7, NULL | MATCH |

**4c Sentinel year-attribution (Risk 3).** The only year literals in `transform.py` are the pinned repairs. Era 4 `year` comes from `parse_school_year(LONG_SCHOOL_YEAR)`, with a hard-stop on filename disagreement. The 2025 file's single value `2024-25` → gold `year = 2025` (all 3 parquet files under `year=2025/`). **PASS.**

**4d Aggregate reconciliation (Risk 4): feasibility screen.** The 2025 district and state rows come from bronze (`DSTRCT_*` / `STATE_*`), so I ran the screen. A published district mean must lie in `[(S + e·min)/n, (S + e·max)/n]`, with tolerance 0.1; the count must be ≥ the max child and ≥ the child sum.

| Year | District rows (published) | Count < max child | Count < child sum | Mean infeasible | District suppressed but a school published |
|------|---------------------------|-------------------|-------------------|-----------------|------|
| 2023 | 1,056 (758) | 0 | 0 | 0 | 0 |
| 2024 | 1,007 (570) | 0 | 0 | 0 | 0 |
| **2025** | **976 (557)** | **0** | **0** | **0** | **0** |

State vs districts, composite 2025: the district count sum is 12,046 (0.972 of the state 12,390) and the school sum is 11,847 (0.956). This is in line with 2024 (0.979 / 0.964). The district-weighted composite is 21.58 vs the state's 21.5; for science, 21.68 vs 21.6. These gaps come from suppressed districts, not swaps. **PASS.**

**4e Dedup tie-break (Risk 5).** 22 files map to 22 distinct years, and there are no 2025 duplicate (district, school, component) keys in bronze. **N/A.**

**4f Suppression semantics.** 2025 uses `TFS` only. 601/0103 has `TFS` in all four columns → NULL / NULL (O1). 625/0108 has `TFS` at school level with published district values → school NULL, district values kept (O4). The counts agree: bronze 862 school `TFS` rows equal the 862 gold school NULLs; bronze 451 district `TFS` rows collapse to 419 NULL district groups. Gold 2025 `null_count` is 1,281 = 862 + 419, the manifest figure. The validator's `no_suppression_markers` passes. **PASS.**

## Validation Cross-Read

The `_validation.json` from 2026-10-25T13:42:23Z shows **passed = true**: 23 pass, 0 fail, 1 warning.

- **Passing checks:** `contract_parquet_schema` (66 files), `contract_quality_sql` (11 checks), `grain_uniqueness` on (year, district_code, school_code, test_component), `foreign_keys` (190 district keys and 547 school keys resolve), and the three `geography_nulling` checks.
- **The warning:** `null_rate_spikes` flags 2021, 2024 and 2025 (2025: 38.7% on both metrics vs a 10.4% / 13.4% median). It is bronze-real: 2025 school-row `TFS` is 862 / 2,325 = 37%, the same as 2024 (899 / 2,402). State composite testers fell from 14,727 to 12,390. Explained, not escalated.
- **Freshness:** precondition output `transform mtime 2026-10-25T12:45:13Z · manifest gen 13:41:14Z · validation ts 13:42:23Z · FRESH`; `read_loss` events: 0.

**Regression check, 2004-2024 vs the pre-refresh snapshot** (`gold_before/act_scores`):

```
before snapshot hash: 6bc0890158dc11b81272fa64bc3d6664c8a7d2c881cc4d32348d341b1229b35e
current full hash   : e9785c767e2d4489110654630f20645e116aaf9ce89b547682876867af3f9038
current w/o 2025    : 6bc0890158dc11b81272fa64bc3d6664c8a7d2c881cc4d32348d341b1229b35e
old files 63 new files 66
only in new: ['year=2025/districts.parquet', 'year=2025/schools.parquet', 'year=2025/states.parquet']
byte-differ: []
natural-key diff: rows old 70927 new<=2024 70927; only old 0, only new 0; num_tested diffs 0; avg_score diffs 0
```

`topic-status.yaml` `approved_gold_sha256` is `6bc08901…` (approved 2026-09-05), the same as the snapshot. The transform agent's claim of byte-identity is confirmed independently. The contract diff against the pre-refresh contract is prose only:

- the 2025 year range;
- the enhanced-ACT and "Highest" text;
- the GOEWS source name and URL;
- `value_coverage` and `example_queries` for 2025.

`schema_hash` is unchanged.

**§4b masking audit (5b).** There is one helper, `_null_invalid_act_scores`. The manifest `masked_values` has the same two entries as before: {avg_score, 10, `outside_act_1_36_scale`, [2006]} and {avg_score, 5, `infeasible_2009_atlanta_district_row`, [2009]}. 2025 adds no masked values: its range is 5.2-30.1, and the 2025 gold values equal bronze exactly. Both masks are documented in the `avg_score` description and `null_meaning`. The `value_min: 1` / `value_max: 36` guard is present. **PASS.** The hardcoded `years=[2006]` note from the prior review still applies (Transform Logic Risks), and it is still accurate.

**§15b coverage judgment (5c).** The 11 quality checks all pass with 2025 included. I looked for a new invariant to cover 2025. "science `num_tested` ≤ composite `num_tested`" is not one: section counts exceed composite counts in earlier years (science > composite on 120 rows across 2011-2017; mathematics > composite on 463). Writing rows are absent for 11-77 schools every year from 2011, so a component-completeness check would be wrong too. No missing invariant. **PASS.**

**v1 parity (5d), snippet output verbatim:**

```
DIFFERS from v1
  v1:  97f26e7fb0402e6786484b0b8b4569fa02bbcb46890fd81a5aee0ddb4a5c5bb4
  now: e9785c767e2d4489110654630f20645e116aaf9ce89b547682876867af3f9038
```

Explained in two parts:

1. **v1 → 2026-09-05 baseline** (`6bc08901…`). These are the changes recorded in the prior reviews:
   - v1 dropped the 2004 `69::ALL9` row; the transform now repairs it to `699:ALL`.
   - v1 had no 2007 county/city district-row swap repair and no 2009 Atlanta mask.
   - The later fix loop added `avg_score.round(1)`, which repairs 803 2006 xls float artifacts. That rounding produced the 2026-09-05 baseline, replacing the 2026-07-22 `4393c9ca…`.
2. **Baseline → now.** The only change is the three added `year=2025` files. 2004-2024 is byte-identical to the baseline.

The topic needs `/approve-topic` to capture the new hash `e9785c76…`.

## Cross-Era Consistency

- **Overlap years:** none (22 files ↔ 22 years).
- **Era 4 continuity, 2024 → 2025 (state):** composite 21.0 → 21.5, english 20.2 → 20.7, mathematics 20.1 → 20.7, reading 22.3 → 22.7, science 21.0 → 21.6, writing 6.5 → 6.7. Composite n fell from 14,727 to 12,390 (−16%). There is no >10× jump and no reverting level shift. Every section rose 0.4-0.6, so the composite rise is not caused by the basis change: the change pushes the composite *down* relative to its sections (next point). My guess is that the rise reflects falling, more selective participation; this is unverified.
- **Enhanced-ACT composite basis (the known issue).** Legacy ACT rounds each student's composite from 4 sections. On average that puts the composite about +0.125 above the mean of the four section averages. Enhanced EMR composites lack that offset and exclude Science. I measured composite minus the EMRS section mean on every school and district row with all five scores published:

  | Level | 2014-2024 range | 2025 |
  |-------|-----------------|------|
  | Districts | 0.114-0.127 (0.126 in 2024) | **0.095** |
  | Schools | 0.116-0.127 | **0.101** |

  This confirms the bronze doc's 0.126 → 0.095 and shows 2025 composites are a mix of the two bases. The effect on the composite is about −0.03, below the source's 0.1 precision. Section ranges are unchanged: non-writing 11.7-30.1 in 2025 vs 11.9-30.3 in 2024; writing 5.2-8.0 vs 5.4-7.5.

  At least 200 students (state science n 200 below composite) took the enhanced ACT and skipped Science. A rough mixture model suggests a minority share of EMR composites, perhaps 10-20%. This is speculative: it assumes uniform rounding and that each school's section means apply to its enhanced takers.

  Verdict: the 2025 composite is comparable with earlier years for practical use, and the contract states the mix. **No unstated comparability break.**
- **Cross-year NULL sweep (3c):** no `FLAG` / `INVESTIGATE` lines, including 2025.
- **Count-level continuity (3d):** state composite n from 2019 to 2025 is 32,389, 26,811, 12,574, 18,999, 26,623, 14,727, 12,390. The 2025 step (−16%) continues the documented decline and does not revert.

## Transform Logic Risks

| Risk | Severity | Details |
|------|----------|---------|
| Silent column drops | PASS | `_require_columns` passes for 2025. The 17 columns match 2024, and all are mapped or intentionally excluded. |
| Era routing | PASS | `act_scores_2025.csv` → `era_4` (manifest). It routes through `SCHOOL_DSTRCT_CD`. |
| Filter logic logged + justified | PASS | 2025 has 0 explicit filters. No duplicate keys means no placeholder twins. |
| Normalization map completeness | PASS | All six 2025 labels are in `TEST_COMPONENT_MAP`; unmapped = 0. |
| `strict=False` casts | PASS | The only 2025 non-numeric residue is `TFS` (raw scan: 862 INSTN and 451 DSTRCT in each pair). `NATIONAL_NUM_TESTED_CNT` `1380130.` casts cleanly and is then dropped. |
| Dedup keys + tie-break | PASS | 0 duplicate keys in 2025. Dedup is a no-op (3,307 = 2,325 + 976 + 6). |
| Year extraction | PASS | `2024-25` → 2025, cross-checked against the filename. |
| New `HIGHEST_RECENT_IND` hard-stop | PASS | `drop_nulls().unique() != ["Highest"]` raises. It passes for 2024 and 2025 (constant `Highest`, 2,325 / 2,325 rows in 2025). It guards a future "Most Recent" file. |
| Era 4 aggregate materialization | PASS | `unique()` on group keys + metrics gives 976 district groups, 0 divergent, and 6 state groups. |
| §4b mask year attribution (5b) | LOW (carry-over, no fix) | `record_masked(..., years=[2006])` is hardcoded. Accurate today; 2025 adds no out-of-scale values. |
| `notes=` ignored by `write_data_dictionary` | LOW | Confirmed in `src/utils/metadata.py:313`: notes are "Accepted for backward compatibility; unused". See Fix 2 for the caveats that are lost. |

## Required Fixes

### Fix 1: Correct the enhanced-ACT forecast clause in `limitations` (names only school-day testing)
- **Severity**: LOW
- **Issue**: The served `limitations` says "expect a larger shift from 2026, as the enhanced ACT reaches school-day testing". That clause leaves out the change that will drive most of the class-of-2026 shift. ACT moved paper national (Saturday) testing to the enhanced format in September 2025, before school-day testing in spring 2026. Data Talk and MCP will repeat the clause as the reason. It is also a prediction in a data contract, which goes stale.
- **Evidence**: The bronze doc §ETL-21 says "Expect a larger shift in 2025-26, when the enhanced ACT reaches school-day and paper testing", and its Summary says "online national test dates first; paper and school-day testing roll out through spring 2026". ACT's FAQ lists the rollout as online national April 2025, paper national September 2025, and state/district school-day spring 2026 (from February 2026). The contract drops "paper".
- **Location**: `_emit_contract_and_readme()` → `limitations=` (same clause in the enhanced-ACT entry of `notes=`) in `src/etl/education/gosa/act_scores/transform.py`
- **Suggested fix**: Replace the clause with a factual one, for example: "ACT moved online national tests to the enhanced format in April 2025, paper national tests in September 2025 and school-day testing in spring 2026, so later years will carry more English-mathematics-reading composites." This is contract-only; gold bytes are unchanged.

### Fix 2: Move the consumer-facing caveats stranded in `notes=` into `limitations`
- **Severity**: LOW
- **Issue**: `write_data_dictionary` ignores `notes=`, so none of the 12 notes reaches the served contract (REST schema, MCP `describe_dataset`, Data Talk). Most are already covered by `limitations` or column descriptions. Two are not, and consumers need them:
  - (a) **District and state rows are the official aggregates, not sums of school rows.** School rows are suppressed under n<10, so summing school rows undercounts the official totals. In 2025 the school-row composite count sum is 11,847 vs the state's 12,390 (0.956). An MCP `aggregate` SUM over a district's schools would not match the district row.
  - (b) **Pinned source repairs mean some served values differ from the published file.** These are the 2004 `69::ALL9` → `699:ALL` Meriwether County total and the 2007 re-attribution of six swapped district-total rows (Calhoun County/City, Decatur County/City Schools of Decatur, Jefferson County/City; 30 rows). The `avg_score` description discloses the §4b masks, but nothing served mentions these two repairs. A user who checks 2007 district 643 against GOSA's file will see different numbers with no explanation.
- **Evidence**: `src/utils/metadata.py:313`: "notes: Accepted for backward compatibility; unused since the gold README was retired". `grep -n -i "2007\|699\|re-aggregat\|official\|rollup" contracts/education/act_scores.odcs.yaml` returns only line 11 (`purpose`: "with official district and state rollups") and line 401 (the `available_years` entry). The enhanced-ACT note's extra detail (12,190 vs 12,390, the four school codes) is optional; `limitations` already states the claim.
- **Location**: `_emit_contract_and_readme()` → `limitations=` in `src/etl/education/gosa/act_scores/transform.py`
- **Suggested fix**: Append two short sentences to `limitations`:
  - "District and state rows are GOEWS's official aggregates and are not sums of the school rows: school rows are suppressed under n<10, so summing schools undercounts the official totals."
  - "Two source errors are repaired, so these values differ from the published files: the 2004 row '69::ALL9' is the 699 (Meriwether County) district total, and in 2007 the district-total rows of Calhoun County/Calhoun City, Decatur County/City Schools of Decatur and Jefferson County/Jefferson City were swapped at the source and are re-attributed."

  This is contract-only; gold bytes are unchanged.

## NEEDS_JUDGMENT

### Judgment Call 1: 2012-2013 reporting basis (carried over from the 2026-09-03 review, new evidence)
- **Severity if confirmed**: MEDIUM
- **Suspicion**: The 2012 and 2013 files seem to use a different score-selection or counting basis from every other Era 3/4 year, and the contract does not caveat it. This is not part of the 2025 refresh. The prior review raised it as Judgment Call 1, and the topic was approved 2026-09-05 without a caveat.
- **Evidence available**:
  - **Earlier evidence:** state composite n doubled (28,789 in 2011, 58,112 in 2012, 62,743 in 2013, 44,185 in 2014).
  - **New this review:** the composite-minus-EMRS-mean gap, which reflects ACT's per-student composite rounding and is 0.114-0.127 in every other year 2011-2024, falls to 0.040 / 0.032 (districts) and 0.038 / 0.029 (schools) in 2012 / 2013. Its max |gap| is 0.67 in 2012 and 0.40 in 2013, vs ≤ 0.37 in every other year.
  - A lower gap fits section averages taken from different attempts than the composite, for example the highest section scores. That would also inflate the 2012-2013 section averages relative to adjacent years.
- **Why uncertain**: The bronze files carry no methodology field for 2011-2023, and the gold reproduces the source faithfully. The explanation is inferred, not documented.
- **Location**: `_emit_contract_and_readme()` → `limitations=` in `src/etl/education/gosa/act_scores/transform.py`
- **If confirmed, suggested fix**: Add a caveat: "2012-2013 counts are about twice adjacent years and their section averages sit closer to the composite than in other years, which suggests a different reporting basis; compare 2012-2013 with other years with caution." Contract-only.

## Notes

- **Answers to the refresh questions.**
  - **Regression:** 2004-2024 is byte-identical to the approved snapshot.
  - **2025 values:** all 3,307 rows match bronze.
  - **Four no-Science schools:** absent in gold, as in bronze.
  - **`7830103` and the 10 new keys:** they resolve in the dimensions.
  - **Enhanced ACT:** components, labels and score ranges are unchanged. The composite basis mix is measurable (gap 0.126 → 0.095) but small, and the contract prose is accurate and sufficient apart from Fix 1.
  - **National Writing count:** it cannot reach gold; national columns are dropped.
  - **`notes=` ignored:** confirmed; see Fix 2 for the caveats to move.
- `schema_hash` `066aaae84c463e97cd65c1d94af2de8c7731ddbca060c1fd1c52acae38431bd1` (unchanged); contract version 1.1.0; 66 parquet files; 74,234 rows; validation 23 / 0 / 1.
- **Re-approval needed:** after the fixes (contract-only) run `/approve-topic` to capture the new gold hash `e9785c767e2d…` (2025 added). The current baseline `6bc08901…` covers 2004-2024 only.
- **Bronze doc nit (no gold impact):** `7830103` is "not present in the 2024 file", which is accurate. But it is not new to the topic: bronze 2012-2020 and 2022 carry it (5-7 rows each), and gold has 7830103/0103 rows for those years. The Era 3 list of 7-digit codes and §ETL-20's "2025 adds `7830103`" leave out that history. `7830310` (Pataula), present 2016-2024 except 2021, is absent in 2025.
- **Contract tag change (cross-topic, no action here):** the `tags` entry `gosa` became `governor's office of education and workforce strategy`, presumably from the shared `SOURCE_NAME` change. It is the same for every refreshed GOSA topic.
- **Missing optional-component rows are long-standing:** schools without a writing row: 11 (2011) to 77 (2025). The contract mentions missing rows only for science from 2025. That is not a contradiction, since writing is optional in every year.
- **Risk-hypothesis roll-up:**
  1. Asian/PI: N/A (no demographic column).
  2. Rename typo: PASS (3c clean; the 2025 columns are identical to 2024).
  3. Sentinel year: PASS.
  4. Derived-row aggregation: PASS (aggregates come from bronze; the 2025 feasibility screen is clean).
  5. Dedup inversion: N/A (no overlap).
  6. Mutual exclusivity: N/A.
  7. Semantically wrong mapping: PASS (12/12 entries verified; six used in 2025).
- **External sources checked for the enhanced-ACT prose:** ACT counselor blog, "The Enhanced ACT Explained" (counselorblog.act.org); ACT's test-enhancements FAQ, via search summaries; ACT Research R2515 abstract (ERIC ED673789). I did not open the full R2515 PDF.
- **Scratch scripts:** `<scratchpad>/act_review/` (`full2025.py`, `extremes2025.py`, `new2025.py`, `composite_basis.py`, `feasibility.py`, `ordinary2025.py`).

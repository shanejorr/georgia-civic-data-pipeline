# Data Review: georgia_milestones_end_of_course_lexile

**Date**: 2026-10-25
**Reviewer**: Claude (automated data review)
**Status**: NEEDS_JUDGMENT

## Summary

This is a refresh review. It adds the 2025 file (school year 2024-25, `…_2025.csv`, 682 rows). Gold is exact. I rebuilt the 2025 rows from bronze without importing the transform, and all 682 bronze rows match gold on every key and all 5 metrics (0 mismatches). Every earlier partition (27 parquet files, 2015-2024) is **byte-identical** to the pre-refresh snapshot. The new sentinel handling (`_is_all_sentinel`, case-insensitive) NULLs all 197 uppercase `ALL` sentinels in 2025 and lets no `ALL`/`All` string into `district_code` or `school_code`. **v1 parity: DIFFERS, fully explained.** The whole-topic hash changed only because the `year=2025` partition was added. Hashing the current gold without `year=2025` reproduces the v1 / `approved_gold_sha256` value `7e04a0d8…df6a` exactly. There are no Required Fixes. Two LOW judgment calls carry forward from the pre-refresh review, both about source or documentation and neither about the transform. One of them gains one new 2025 instance.

## Manifest Verification

Preconditions: transform mtime `2026-10-25T14:37:37Z` < manifest `generated_at` `14:38:25Z` < `_validation.json` `14:40:31Z` → **FRESH**. `passed: true` (24 pass / 0 fail / 0 warning). The manifest has no `read_loss`, `masked_values` or `reclassified` section, so there were zero events. `scripts/check_bronze_freshness.py` → `PASS: all 10 bronze file checksums match; no unanalyzed files`.

| column | entries | bronze seen | unmapped | status |
|---|---|---|---|---|
| `detail_level` | 3 | `District Level`, `School Level`, `State Level` | 0 | PASS |
| `subject` | 2 | `9th Grade Literature and Composition`, `American Literature and Composition` | 0 | PASS |

**2a completeness.** Every value the structure doc lists for `DETAIL_LEVEL` and `SUBJECT_CODE` appears in `bronze_values_seen`. 2025 adds no new values: `SUBJECT_CODE` = `American Literature and Composition` × 682, and `DETAIL_LEVEL` = 1 / 196 / 485.

**2b every map entry, semantically:**
- `State Level` → `state`: CORRECT. In 2025 the row carries `SCHOOL_DSTRCT_CD = "ALL"` and `INSTN_NUMBER = "ALL"`. Crosstab: State Level is `d_ALL=true, s_ALL=true` (1 row). Gold has `district_code` and `school_code` both NULL.
- `District Level` → `district`: CORRECT. 2025 crosstab: `d_ALL=false, s_ALL=true` (196 rows). Gold `school_code` is NULL on all 196 and `district_code` is NULL on 0.
- `School Level` → `school`: CORRECT. 2025 crosstab: neither column is a sentinel (485 rows). Gold has both keys populated on all 485.
- `9th Grade Literature and Composition` → `9th_grade_literature_and_composition`: CORRECT. This is the §16 canonical name. 2025 has no rows for it (retired after 2021).
- `American Literature and Composition` → `american_literature_and_composition`: CORRECT.

**2c contract cross-check.** The `subject` enum `{9th_grade_literature_and_composition, american_literature_and_composition}` equals `gold_values_produced`. `detail_level` is dropped from gold and correctly has no contract enum. **2d.** `unmapped_count` = 0 for both. **2e Asian/PI**: N/A, because the topic has no demographic column (bronze has none, and the 2025 file has the same 12 columns). The sibling EOC-by-grade topic's new `Unknown` subgroup does not reach this file. **2f mutual exclusivity**: N/A, no demographic column.

**Row-count reconciliation** (manifest `row_counts`; filtered = 0 every year):

| year | bronze | gold | factor | gold split (districts / schools / states) |
|---|---|---|---|---|
| 2015 | 1,422 | 1,422 | 1.0 | 386 / 1,034 / 2 |
| 2016 | 1,442 | 1,442 | 1.0 | 385 / 1,055 / 2 |
| 2017 | 1,467 | 1,467 | 1.0 | 385 / 1,080 / 2 |
| 2018 | 1,477 | 1,477 | 1.0 | 385 / 1,090 / 2 |
| 2019 | 1,489 | 1,489 | 1.0 | 385 / 1,102 / 2 |
| 2021 | 747 | 747 | 1.0 | 222 / 523 / 2 |
| 2022 | 678 | 678 | 1.0 | 194 / 483 / 1 |
| 2023 | 679 | 679 | 1.0 | 195 / 483 / 1 |
| 2024 | 681 | 681 | 1.0 | 195 / 485 / 1 |
| **2025** | **682** | **682** | 1.0 | **196 / 485 / 1** |

The 2025 bronze file has `wc -l` 683 (682 data rows plus the header), matching the structure doc's 1 / 196 / 485 split. **3b**: the summed parquet rows are 10,764 = manifest `total_gold` 10,764. **Regression of earlier years**: the rows per year and detail file equal the pre-refresh snapshot in all 27 cells (diff 0). A full outer join on `(year, district_code, school_code, subject, detail file)` gives 0 rows only-new, 0 only-old and 0 differing cells across all 5 metrics. `DataFrame.equals` is True, and the SHA-256 of every file's bytes is equal for all 27 files.

## Column Coverage

| bronze column | gold column | status |
|---|---|---|
| `SCHOOL_YEAR` | `year` | MAPPED: year comes from the filename and is cross-checked by `_assert_school_year_matches`. 2025 bronze `SCHOOL_YEAR` unique = `['2025']`, and gold `year` unique = `[2025]` |
| `DETAIL_LEVEL` | (detail file) | CORRECTLY EXCLUDED: encoded as `states`/`districts`/`schools.parquet` |
| `SCHOOL_DSTRCT_CD` | `district_code` | MAPPED: the sentinel becomes NULL, then zfill(3). 2025 lengths are 3 chars (651) and 7 chars (30); the 7-digit charter codes are not truncated |
| `SCHOOL_DSTRCT_NM` | — | CORRECTLY EXCLUDED (dimension attribute) |
| `INSTN_NUMBER` | `school_code` | MAPPED: the sentinel becomes NULL, then zfill(4). 2025 lengths are all 4 chars (485) |
| `INSTN_NAME` | — | CORRECTLY EXCLUDED (dimension attribute) |
| `SUBJECT_CODE` | `subject` | MAPPED |
| `TOTAL_STUDENTS_TESTED` | `num_tested` | MAPPED |
| `STUDENTS_WITH_LEXILE` | `num_with_lexile` | MAPPED |
| `NO_LEXILE_SCORE` | `num_without_lexile` | MAPPED (retained source count, not derived) |
| `LEXILE_ON_OR_ABOVE_MIDPOINT` | `num_at_or_above_lexile_midpoint` | MAPPED |
| `AVG_LEXILE_SCORE` | `avg_lexile_score` | MAPPED |

Gold has no fabricated columns. The `_require_columns` guard means a missing bronze column hard-stops the run.

**Contract prose fidelity (served text vs bronze).** I checked each claim against gold and bronze, and none is contradicted:
- Year range "2014-15 through 2024-25" / `year_range 2015-2025` / `available_years` include 2025, and `year_gaps [2020]` holds.
- `num_without_lexile` "143 rows … 48 disagree … by up to 99 students": recomputed **143 / 48 / max gap 99**. The three 2025 fully numeric rows are the state row (134,398 − 134,355 = 43 vs 84 published), district `631` (1 vs 10) and district `667` (8 vs 11).
- `num_with_lexile` "only 2 rows have num_tested reported with this column missing": recomputed as exactly `(2015,'715','0207')` and `(2016,'612','0115')`, with none in 2025.
- "observed range 707.0-1679.3": the 2025 range of 747.0-1648.3 sits inside it.
- `num_tested` "4-18% of rows" NULL: 2025 is 31 / 682 = 4.5%. `num_at_or_above_lexile_midpoint` "~9-29%": 2025 is 63 / 682 = 9.2%.
- "only 1-37 rows per year carry a numeric value" (`num_without_lexile`): 2025 has 3.
- The `subject` text ("sole subject from 2022") and `value_coverage` hold. American Literature: 5,707 + 651 non-null 2025 rows = 6,358, as published.
- The suppression scheme (blank cells only in 2015-2019, TFS in all years for `NO_LEXILE_SCORE` and the midpoint count) matches bronze.

The one contradiction I found is inside `bronze-data-structure.md` itself, not the contract. See Judgment Call 2.

## Value-Level Spot Checks

All bronze lines below are quoted from the named file and every trace is a **MATCH**. Gold tuple order: `(district_code, school_code, subject, num_tested, num_with_lexile, num_without_lexile, num_at_or_above_lexile_midpoint, avg_lexile_score)`.

**2025: 100% reconciliation.** I rebuilt all 682 rows from raw strings: `TFS` became NULL, the remaining cells were cast `strict=True`, `DETAIL_LEVEL` decided which keys are NULL, and codes were zfilled. Joined to gold on (detail file, district, school, subject): **0 only-expected, 0 only-gold, 0 mismatches** in each of the 5 metrics. The strict cast raised nothing, which proves `strict=False` lost no non-TFS residue in 2025.

**4a extremes, 2025** (manifest per-year max/min rows):

| metric | extreme | bronze line (`…_2025.csv`) | gold | verdict |
|---|---|---|---|---|
| `num_tested`, `num_with_lexile`, `num_without_lexile`, `num_at_or_above_lexile_midpoint` MAX | 134,398 / 134,355 / 84 / 71,725 | line 2 `2025,"State Level","ALL","ALL","ALL","ALL","American Literature and Composition","134398","134355","71725","84","1300.4"` | (NULL, NULL, amlit, 134398, 134355, 84, 71725, 1300.4) | MATCH. `ALL` → NULL geography |
| `num_tested` / `num_with_lexile` MIN | 10 | line 455 `…"669","Hall County","0392","The Foundry",…,"10","10","TFS","TFS","1025"` | ('669','0392', amlit, 10, 10, NULL, NULL, 1025.0) | MATCH. An integer-form average parses to Float64 |
| `num_without_lexile` MIN | 10 | line 32 `…"District Level","631","Clayton County","ALL","ALL",…,"4348","4347","1690","10","1207.9"` | ('631', NULL, amlit, 4348, 4347, 10, 1690, 1207.9) | MATCH |
| `num_at_or_above_lexile_midpoint` MIN | 10 | line 21 `…"District Level","619","Calhoun County","ALL","ALL",…,"35","35","10","TFS","1161.9"` | ('619', NULL, amlit, 35, 35, NULL, 10, 1161.9) | MATCH |
| `avg_lexile_score` MAX | 1648.3 | line 431 `…"667","Gwinnett County","1019","Gwinnett School of Mathematics, Science and Technology",…,"296","296","295","TFS","1648.3"` | ('667','1019', amlit, 296, 296, NULL, 295, 1648.3) | MATCH |
| `avg_lexile_score` MIN | 747.0 | line 677 `…"799","State Schools","1893","Atlanta Area School for the Deaf",…,"10","10","TFS","TFS","747"` | ('799','1893', amlit, 10, 10, NULL, NULL, 747.0) | MATCH |

**4a global extremes (all years).** These sit in pre-2025 partitions that are byte-identical to approved gold. I re-quoted them anyway:
- `avg_lexile_score` global MAX 1679.3: `…_2016.csv` line 884 `2016,School Level,667,Gwinnett County,1019,"Gwinnett School of Mathematics, Science and Technology",American Literature and Composition,205,205,201,TFS,1679.3`. Gold (2016,'667','1019', amlit) is 205, 205, NULL, 201, 1679.3. MATCH; the unpadded 2016 `1019` keys the same as the 2025 `1019`.
- `avg_lexile_score` global MIN 707.0: `…_2023.csv` line 672 `2023,"School Level","799","State Schools","1893","Atlanta Area School for the Deaf",…,"15","15","TFS","TFS","707"`. Gold is 15, 15, NULL, NULL, 707.0. MATCH.
- The count global maxima are state rows: `num_tested` 140,677 (2017, 9th), `num_without_lexile` 488 (2016, 9th) and `num_at_or_above_lexile_midpoint` 96,933 (2019, 9th). These are unchanged values that the pre-refresh review traced, and the byte-identical regression covers them.

**4b ordinary traces, 2025:**

| entity | bronze line | gold | verdict |
|---|---|---|---|
| school, 3-digit district | line 412 `…"663","Glynn County","3552","Brunswick High School",…,"382","382","249","TFS","1376.6"` | ('663','3552', amlit, 382, 382, NULL, 249, 1376.6) | MATCH |
| school, 7-digit state charter | line 657 `…"7820412","State Charter Schools- Georgia Connections Academy","0412",…,"630","629","412","TFS","1379.6"` | ('7820412','0412', amlit, 630, 629, NULL, 412, 1379.6) | MATCH. 7-digit code preserved |
| district, 7-digit charter | line 180 `…"District Level","7820618",…,"ALL","ALL",…,"239","239","78","TFS","1163.8"` | ('7820618', NULL, amlit, 239, 239, NULL, 78, 1163.8) | MATCH |
| new-in-2025 district + school (Discovery Regional HS) | lines 181 / 661 `…"7820620",…,"12","12","TFS","TFS","1063.3"` | district ('7820620', NULL, …, 12, 12, NULL, NULL, 1063.3); school ('7820620','0620', …, 12, 12, NULL, NULL, 1063.3) | MATCH. Both keys resolve in the rebuilt dims |
| Clayton County schools (13 rows) | e.g. `"0104","441","441","164","TFS","1200.4"` … `"4058","488","488","189","TFS","1215.3"`; tested sums to 4,348 | gold school rows equal bronze, and the district `num_tested` 4,348 equals the school sum | MATCH |

**4c sentinel year-attribution**: N/A. The transform parses no year out of a data string; the only year-bearing literals are in docstrings and the era key. Year attribution PASS: the filename year is cross-checked against `SCHOOL_YEAR` (2025 file: `['2025']`).

**4d aggregate feasibility screen.** Aggregates come from bronze; nothing is derived.
- District vs its school rows, all years: `num_tested` below the max school row: **0**; below the school sum: **0**. `avg_lexile_score` outside the bounds implied by the school rows (`[(S+e·0)/n, (S+e·2000)/n]`, 0.1 L tolerance): **0**. On the 2,497 fully covered districts (175 of them in 2025), the student-weighted school mean differs from the published district average by at most 0.089 L (2025: 0.089 L).
- 2025 school-sum / district `num_tested`: p01 0.966, median 1.000, max 1.000 (never above 1). The single low case is DJJ `891`: the district publishes 26, and all 5 of its school rows are TFS. That is suppression, not garbling.
- `num_at_or_above_lexile_midpoint` below the school sum: **15 rows**, by 1-3 students each. 14 are the pre-refresh cases, and one is new in 2025: Clayton `631`, where the district publishes `1690` (line 32) and the 13 school midpoint cells sum to 164+75+155+185+103+107+106+46+48+201+198+114+189 = **1,691**. Gold reproduces bronze, so this is source-side → **Judgment Call 1**.
- State vs the sum of district rows, 2025: tested 134,398 vs 134,385, with-Lexile 134,355 vs 134,342, midpoint 71,725 vs 71,686. The district-weighted average is 1300.41 vs the state's 1300.4. This matches the 2024 pattern (132,865 vs 132,858; 1287.7 vs 1287.67). No swaps.

**4e dedup tie-break**: N/A. There are 10 files for 10 distinct years and no overlap. No duplicate keys in 2025 (682 in, 682 out).

**4f suppression semantics, 2025:**

| case | bronze | gold | verdict |
|---|---|---|---|
| all-metric `TFS` district | line 55 `…"654","Evans County","ALL","ALL",…,"TFS","TFS","TFS","TFS","TFS"`; line 153 Webster `752` and line 189 `7830634` the same | all 5 metrics NULL, rows retained | MATCH. 31 all-NULL rows (3 districts `654`, `752`, `7830634` + 28 schools), as the structure doc lists |
| `TFS` midpoint + no-Lexile | line 455 The Foundry `…"TFS","TFS","1025"` | midpoint NULL, `num_without_lexile` NULL, others populated | MATCH |
| numeric `NO_LEXILE_SCORE` | line 32 Clayton `"10"`; line 68 Gwinnett `667` `"11"`; state `"84"` | 10 / 11 / 84 | MATCH. These are the only 3 numeric cells, so gold has 3 non-null |

Zero values in 2025 metrics: 0 in every column, consistent with `zero_is_real: true`.

## Validation Cross-Read

- `_validation.json` @ 2026-10-25T14:40:31Z: **passed = true, 24 pass / 0 fail / 0 warning.** `contract_parquet_schema` passes (all 30 files), as do `contract_quality_sql` (all 14 checks), `grain_uniqueness` (`['year','district_code','school_code','subject']`), `foreign_keys` (district_code → districts: all 208 keys resolve; school_code → schools: all 770 keys resolve) and geography nulling for states/districts/schools. There are no warnings to explain.
- **FK independent check against the dims rebuilt 2026-10-24 19:06-19:07:** 2025 has 196 distinct district codes (0 missing) and 485 school keys (0 missing). Across all years, 770 school keys have 0 missing. 2025 adds 11 keys: districts `7820620` and `7830624`, and schools `660/1326`, `667/1821`, `675/0805`, `714/0111`, `776/0212`, `781/0207`, `7820620/0620`, `7830624/0624`, `891/0104`. All 11 resolve, and their dimension names fit the bronze names (e.g. `7820620` → "Discovery Regional High School"). 10 keys from 2024 are gone, including `654/2050` (Claxton HS), `7830310` and `799/1895`, as the structure doc's entity-change paragraph says. A name-similarity sweep of the 485 bronze school names against the dim names finds only `644/0610`, where the dim has the 35-character cut "Arabia Mountain High School - Acade". `school_name_repairs.csv` line 135 already records it as `left_alone` ("no longer spelling is a full form"), so it is a dimension matter and not this topic's.
- **Contract version / schema_hash:** `version: 1.1.0` is unchanged, and `schema_hash 91988a21c74436d9a28b26a926ea0b21fb149ac023b7482cdca1d4d78790f691` is identical to the pre-refresh contract. The contract diff is prose only (2024→2025 ranges, the GOEWS publisher rename, 140/45→143/48, ~10-29%→~9-29%), plus derived fields (`example_queries`, `value_coverage`, `available_years`, `year_range`). That is correct: no schema change, and prose does not bump the version.
- **5b §4b masking audit:** there are no `_null_*` / mask helpers in `transform.py` (grep finds only `null_aggregate_geography` and `check_null_rate_spikes`), and no `masked_values` section. The range guard `avg_lexile_score_within_range` [0, 2000] is present, and 2025 sits well inside it at 747.0-1648.3. PASS.
- **5c §15b coverage:** the 7 authored checks cover the topic's real invariants: the three subset checks, the avg⇔with biconditional, midpoint⇒with, with⇒tested, and 9th-grade-retired-after-2021. I re-verified on 2025 that every one holds. The converse tested⇒with holds in 2025 but not in all years (the 2 known exceptions), so it is correctly not authored. With+without=tested is correctly not authored: 48 of 143 fully numeric rows violate it, including all 3 in 2025. District midpoint ≥ the sum of its school midpoints cannot be authored, because the source violates it (JC1). No missing invariant.
- **5d v1 parity** (snippet output verbatim):

```
DIFFERS from v1
  v1:  7e04a0d85636d43ddc06cae0cae30202a18c2a9cb1273c75ddfb9df2db76df6a
  now: 23e89bf7c9adf8c5fff23fd88c79eeb70b04d3bc5877cfce3e39055b5b1ff66b
```

  The difference is fully explained by the added `year=2025` partition. The same `_hash_paths` function from `scripts/approve_topic.py` gives these results:

```
pre-refresh snapshot hash:          7e04a0d85636d43ddc06cae0cae30202a18c2a9cb1273c75ddfb9df2db76df6a
current gold minus year=2025 hash:  7e04a0d85636d43ddc06cae0cae30202a18c2a9cb1273c75ddfb9df2db76df6a
```

  So 2015-2024 is still byte-identical to v1 and to `topic-status.yaml` `approved_gold_sha256` (`7e04a0d8…df6a`, approved 2026-06-24). Re-approval (`/approve-topic`) is needed to capture the new baseline `23e89bf7…f66b`; until then `check_approved_topics.py` will report this topic as drifted, which is expected.

## Cross-Era Consistency

- **One era (2015-2025).** All 10 files matched `era_1_2015_2025` by column signature. The 2025 file has the same 12 columns in the same order.
- **Sentinel case change.** 2015-2024 write `All` and 2025 writes `ALL`, in `SCHOOL_DSTRCT_CD` (1) and `INSTN_NUMBER` (197). The 2025 crosstab shows the sentinel agreeing with `DETAIL_LEVEL` on every row (0 `All` cells in 2025). The case-insensitive comparison produces 0 non-digit values in 2025 `district_code` and `school_code`. The case-sensitive 2015-2024 behavior did not regress: those partitions are byte-identical, which proves `"All".upper() == "ALL"` NULLs exactly as before.
- **State-level continuity (3d).** 2025 vs 2024, American Literature: tested ×1.012 (134,398 vs 132,865), average ×1.010 (1300.4 vs 1287.7), midpoint share 0.534 vs 0.524. Ordinary drift with no level shift. The only large adjacent-year ratios are the documented COVID years: 2021 AmLit tested ×0.539 and the 2022 rebound ×1.917, and 2021 9th grade at 81 tested (an 84-row partial year). No >10x jump in any metric.
- **3c cross-year NULL sweep.** No era-localized all-NULL column. `num_without_lexile` is ≥95% NULL in every year (97.4-99.9%). That is source suppression: the 2025 bronze `NO_LEXILE_SCORE` has 679 TFS cells and 3 numeric, and gold has 679 NULL and 3 non-null. The contract documents it. 2025 per-column NULL counts (31 / 31 / 679 / 63 / 31) equal the bronze TFS counts in the structure doc's 2025 table exactly.
- **Overlap years:** none.

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| Silent column drops | PASS | `_require_columns` hard-stops on a missing signature column. Only the two name columns are dropped, by design. |
| Era routing correctness | PASS | Column-signature detection; all 10 files matched `era_1_2015_2025`. |
| Filter logic logged + justified | PASS | No filters (filtered = 0 every year). The 31 all-TFS 2025 rows are kept as all-NULL rows. |
| Sentinel handling (refresh change) | PASS | `_is_all_sentinel` = `str.to_uppercase() == "ALL"` is used in both the consistency guard and the key nulling. 2025 has 0 sentinel leaks, and 2015-2024 output is unchanged (byte-identical). |
| Normalization map completeness | PASS | Both maps cover every bronze value. `replace_strict(default="99999999")` plus the manifest unmapped guard means a future value hard-stops; for example, the GaDOE "Literature & Composition II" subject expected in 2026 (ETL consideration 17) needs an explicit mapping and a minor version bump. |
| `strict=False` casts | PASS | The independent strict re-cast of 2025 (TFS→NULL, then `strict=True`) raised nothing and matched gold on all 682 rows. |
| Dedup keys + tie-break | PASS | The collision guard runs before dedup. Dedup is a no-op (682→682 in 2025; 10,764 overall). |
| Year extraction | PASS | Filename year is cross-checked against `SCHOOL_YEAR`. |
| §4b masking (5b) | N/A | No masks, and none needed. The [0, 2000] guard is present. |

## NEEDS_JUDGMENT

### Judgment Call 1: District `num_at_or_above_lexile_midpoint` is 1-3 students below the sum of its own school rows (15 rows; one new in 2025)
- **Severity if confirmed**: LOW
- **Suspicion**: This is carried forward from the pre-refresh review (14 rows then), and 2025 adds one more instance. In 15 district rows GOSA publishes a midpoint count below the visible sum of the district's school rows: 2015 `634` 9th (327 vs 328); 2016 `608` 9th (673 vs 674) and `644` 9th (4,209 vs 4,210); 2017 `667` AmLit (9,133 vs 9,136); 2018 `631` 9th (2,214 vs 2,215) and AmLit (1,475 vs 1,476); 2019 `607` 9th (745 vs 746), `631` 9th (2,328 vs 2,329) and AmLit (1,591 vs 1,592), `667` 9th (11,793 vs 11,794), `675` AmLit (2,070 vs 2,071); 2022 `633` AmLit (5,713 vs 5,716); 2023 `631` AmLit (1,426 vs 1,427); 2024 `631` AmLit (1,609 vs 1,612); **2025 `631` AmLit (1,690 vs 1,691)**. `num_tested` and `num_with_lexile` show zero such cases, so the pattern is specific to the midpoint count.
- **Evidence available**: `…_2025.csv` line 32 `2025,"District Level","631","Clayton County","ALL","ALL","American Literature and Composition","4348","4347","1690","10","1207.9"`. The 13 Clayton school rows have midpoint cells `164, 75, 155, 185, 103, 107, 106, 46, 48, 201, 198, 114, 189` (sum 1,691) and tested cells summing to exactly 4,348. Gold equals bronze on all 14 rows.
- **Why uncertain**: Bronze cannot show which level is "right". GOSA may de-duplicate students who tested at two schools, or apply a district-level attribution rule. The gap is ≤3 students (≤0.3%), and neither value is impossible on its own, so §4b masking does not apply. The topic was approved on 2026-06-24 with this item open.
- **Location**: source data. `_transform_era1` passes the column straight through, and the contract `description` of `num_at_or_above_lexile_midpoint` in `_emit_contract_and_readme` does not mention it.
- **If confirmed, suggested fix**: No change to gold. Optionally add one sentence to the `num_at_or_above_lexile_midpoint` description: "District and state counts are GOSA-published and can differ from the sum of their school rows by a few students; do not reconcile them arithmetically." This is prose only and does not change `schema_hash` or the version.

### Judgment Call 2: `bronze-data-structure.md` still says no file has blank cells; the 2015-2019 files have 82-89 all-blank metric rows each
- **Severity if confirmed**: LOW
- **Suspicion**: This is carried forward; this refresh edited the doc but did not change these lines. Line 140 says "No literal null values appear in any column of any file — every cell contains either a numeric string or the literal "All" / "TFS" sentinel", and line 151 says missing data "is encoded by "TFS" … not by null". Bronze contradicts both for 2015-2019. The contract, the transform docstring and the 2025 subsection ("No literal nulls or blank cells" for 2025) are all correct, so served text and gold are unaffected. The persistent structure doc is what is wrong.
- **Evidence available**: Polars on raw strings, per file: blank metric cells / all-blank rows are 2015 413 / 82, 2016 388 / 77, 2017 420 / 84, 2018 435 / 87, 2019 445 / 89, and 0 / 0 for 2021-2025. Example from the pre-refresh review: `…_2015.csv` line 261 `2015,District Level,731,Taliaferro County,All,All,9th Grade Literature and Composition,,,,,`.
- **Why uncertain**: This is not a gold or transform defect. The fix is in a bronze documentation artifact, outside `transform.py` and the fix loop's scope.
- **Location**: `data/bronze/education/gosa/georgia_milestones_end_of_course_lexile/bronze-data-structure.md`, "Null Counts" (line 140) and the sentence at line 151.
- **If confirmed, suggested fix**: Amend the doc to say: "The 2015-2019 files contain blank metric cells (all-blank metric rows 82/77/84/87/89, plus scattered blank cells) in addition to TFS; 2021-2025 contain no blanks."

## Notes

- `schema_hash`: `91988a21c74436d9a28b26a926ea0b21fb149ac023b7482cdca1d4d78790f691` (unchanged), contract `version: 1.1.0` (unchanged, correct).
- Validation: 24 pass / 0 fail / 0 warning. FK resolution: 208 district codes and 770 school keys, all resolving.
- New gold baseline (for `/approve-topic`): `23e89bf7c9adf8c5fff23fd88c79eeb70b04d3bc5877cfce3e39055b5b1ff66b`. Pre-2025 subset = `7e04a0d8…df6a` = v1 = the current `approved_gold_sha256`.
- Not run: `scripts/check_contracts.py`. It fails locally on every contract because the installed datacontract-cli is too old for apiVersion v3.2.0, a known environment issue unrelated to this topic. The generic validator's `contract_parquet_schema` and `contract_quality_sql` checks passed.
- Risk-hypothesis roll-up: 1 Asian/PI: N/A (no demographic). 2 rename-typo NULL column: PASS (the only ≥95%-NULL column, `num_without_lexile`, reconciles to source TFS in every year). 3 sentinel year: N/A, and year attribution PASS. 4 derived aggregation: N/A (aggregates come from bronze); the feasibility screen PASSes except the source-side JC1. 5 dedup inversion: N/A (no overlap years). 6 mutual exclusivity: N/A. 7 semantically wrong mapping: PASS (all 5 entries verified).
- Scratch scripts for this review (regression diff, 2025 reconciliation, feasibility screen, FK and name checks, hash split) are in `<scratchpad>/eoc_lexile_review/`.

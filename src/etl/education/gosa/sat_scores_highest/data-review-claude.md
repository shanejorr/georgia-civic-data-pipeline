# Data Review: sat_scores_highest

**Date**: 2026-10-25
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Refresh review (2025 file added; school year 2024-25, digital SAT). The 2025 gold is correct:
an independent re-derivation of all 1,983 year-2025 gold rows straight from
`sat_scores_highest_2025.csv` (Python `csv` module, not the transform's readers) matches gold
exactly — 0 missing, 0 extra, 0 value mismatches — and every 2004-2024 parquet file (63 files) is
byte-identical to the pre-refresh snapshot, whose hash equals the approved baseline
`b92dfcc1…a4f`. v1 parity: **DIFFERS** — explained: the approved 2026-09-05 gold already differed
from v1 (the fix loop NULLed the 3 in-range values of the contaminated 2009 South Atlanta
Leadership row, commit `14107a84`), and this refresh adds only the three `year=2025` files.
Contract stays `version: 1.2.0` with an unchanged `schema_hash` (`54310a68…a3e7`), which is
correct. Two fixes, neither touching 2025 data and both older than this refresh: (1) MEDIUM — the
essay-total component invariant (`essay_total = essay_reading + essay_analysis + essay_writing`)
holds within 1.0 on all 2,826 complete groups 2016-2025 but has no quality check; (2) LOW —
`masked_values` records the 3 contaminated-row masks twice (26 entries for 23 NULLed cells). Two
judgment calls about contract caveats.

## Manifest Verification

### Preconditions

```
transform mtime : 2026-10-25T13:42:54.194734+00:00
manifest gen    : 2026-10-25T13:43:25.832353+00:00
validation ts   : 2026-10-25T13:44:23.897563+00:00
validation pass : True
FRESH
read_loss events: 0 (0 unacknowledged)
```

Bronze gate: `scripts/check_bronze_freshness.py education gosa sat_scores_highest` →
`PASS: all 23 bronze file checksums match; no unanalyzed files`. The 2025 file's SHA-256
`7f516e75…775c` matches the bronze doc's checksum table.

### Categorical map coverage

| column | entries | bronze values seen | unmapped | gold values = contract enum? | status |
|---|---|---|---|---|---|
| `demographic` | 10 | 10 | 0 | yes (10 = 10) | PASS |
| `test_component` | 17 | 17 | 0 | yes (14 = 14) | PASS |

The `categorical_mappings` block is identical to the pre-refresh manifest's
(`a['categorical_mappings'] == b['categorical_mappings']` → `True`): 2025 adds no new bronze
label, as the bronze doc's ETL Consideration 18 says.

**2a Completeness (2025).** The 2025 `TEST_CMPNT_TYP_CD` values in bronze are exactly
`Combined Test Score` (451), `Evidence Based Reading and Writing - New` (451),
`Math Section Score - New` (451), `Essay Analysis Score - New` / `Essay Reading Score - New` /
`Essay Writing Score - New` / `Essay Total` (9 each), which matches the bronze doc's 2025
categorical table. All seven are in the map and in `bronze_values_seen`. The 2025 constants are
`#ASSMT_CD={'SAT'}`, `HIGHEST_RECENT_IND={'Highest'}`, `LONG_SCHOOL_YEAR={'2024-25'}`,
`SUBGRP_DESC={'All Students'}`, so `_validate_era45_constants` passes and every 2025 row is
`demographic='all'`.

**2b Correctness, every map entry.**

`demographic` (unchanged; reverified):

| bronze | gold | correct? |
|---|---|---|
| `All Students` | `all` | YES |
| `Asian` | `asian_pacific_islander` | YES. §2e: no Pacific Islander label anywhere in the bronze doc (`NO_NHPI_LABEL_IN_BRONZE`). The 2004 state race buckets sum exactly to the total (ratio 1.0000), so bare "Asian" has to include Pacific Islanders |
| `Black` | `black` | YES |
| `Female` / `Male` | `female` / `male` | YES (gender, not race) |
| `Hispanic` | `hispanic` | YES |
| `American Indian` | `native_american` | YES (canonical spelling) |
| `O` | `other` | YES ("Other") |
| `R` | `race_unknown` | YES ("No Response") |
| `White` | `white` | YES |

`test_component`:

| bronze | gold | correct? |
|---|---|---|
| `High Total` (2004-2010 prefix) | `verbal_math` | YES. V+M 400-1600, proven by the `verbal_math_equals_reading_plus_mathematics` check (passes) |
| `High Verbal` | `reading` | YES |
| `High Math` | `mathematics` | YES |
| `High Writing` | `writing` | YES (2008-2010) |
| `Combined` | `combined` | YES. Old-SAT V+M+W 600-2400 (2011 Appling: 1268 = 457 + 464 + 347) |
| `Mathematics` / `Reading` / `Writing` | `mathematics` / `reading` / `writing` | YES |
| `Combined Test Score` | `combined_test_score` | YES. 400-1600. In 2025 it equals Math + EBRW on every complete group (max abs diff 0.1) |
| `Math Section Score - New` | `math_section_score` | YES. 200-800; 2025 school range 376.8-675.2 |
| `Reading Test  Score - New` (double space) | `reading_test_score` | YES (2016-2024; not in 2025) |
| `WritLang Test  Score - New` (double space) | `writlang_test_score` | YES (2016-2024; not in 2025) |
| `Evidence Based Reading and Writing - New` | `evidence_based_reading_and_writing` | YES. Same label, same 200-800 scale and the same role (the non-math half of the 400-1600 total) on the paper redesigned SAT (2016-2019) and the digital SAT's Reading and Writing section (2025). Re-using the value is right; the contract states the 2020-2024 gap and the format change |
| `Essay Reading Score - New` / `Essay Analysis Score - New` / `Essay Writing Score - New` | `essay_reading_score` / `essay_analysis_score` / `essay_writing_score` | YES. 2-8 scales; 2025 state values 4.9 / 3.2 / 5.0 |
| `Essay Total` | `essay_total` | YES. 6-24; 2025 state 13.1 = 4.9 + 3.2 + 5.0 |

**2d** `unmapped_count` = 0 for both columns.

**2e Asian/PI (Risk 1): PASS.** Executed: `Race buckets present: []` at the latest year (2025 is
all-only), so the math test was run at 2004 state level instead: `2004 state verbal_math
num_tested all 46828.0 race sum 46828.0 ratio 1.0`. The partition is exhaustive and has no PI
bucket, which confirms the combined-bucket convention that gold already uses
(`asian_pacific_islander`).

**2f Mutual exclusivity (Risk 6): PASS, single convention.** Gold has no `asian` or
`pacific_islander` alongside `asian_pacific_islander`.

### Row-count reconciliation

Manifest `row_counts.by_year` for 2004-2024 is unchanged from the pre-refresh manifest (diffed
year by year: no year differs). `filtered_explicit_by_reason` is also identical
(`corrupted_partial_duplicate_fragments` 2, `empty_demographic_component_cells` 59,052,
`era3_sub_header_annotation_row` 3, `identical_duplicate_rows` 72).

| year(s) | era | bronze | gold | filtered_explicit | reconciles? |
|---|---|---|---|---|---|
| 2004 | 1 | 2,247 | 13,089 | 54,263 | unchanged from approved |
| 2005-2007 | 1-2 | 536 / 542 / 543 | 14,472 / 14,634 / 14,661 | 1,608 / 1,626 / 1,629 | unchanged |
| 2008-2010 | 3 | 562 / 567 / 582 | 20,196 / 20,376 / 20,916 | 1 each | unchanged |
| 2011-2022 | 4 | 1,724 … 2,980 | 2,460 … 4,332 | 0 | unchanged (expansion 1.43-1.45) |
| 2023-2024 | 5 | 2,204 / 1,866 | 3,212 / 2,702 | 0 | unchanged |
| **2025** | **5** | **1,389** | **1,983** | **0** | **YES**: 1,389 school rows + 587 district rows (185 districts × 3 core components + 8 districts × 4 essay components) + 7 state rows = 1,983. Expansion 1.428, slightly below 2023-2024 (1.448-1.457) because essays now reach only 8 districts |

Totals: `total_bronze` 45,813 (= 44,424 + 1,389), `total_gold` 176,246 (= 174,263 + 1,983).

**3b Actual parquet count:** `pl.read_parquet(...)` over 66 files → **176,246 rows**, equal to
manifest `total_gold`.

## Column Coverage

The 2025 header is byte-identical to the 2024 header (`cmp` of the two first lines → identical),
so Era 5 coverage carries over unchanged:

| bronze column (Era 5, incl. 2025) | gold column | status |
|---|---|---|
| `LONG_SCHOOL_YEAR` | `year` (ending year, cross-checked against the filename) | MAPPED (`2024-25` → 2025) |
| `SCHOOL_DSTRCT_CD` | `district_code` (zfill 3; 7-digit charters pass through) | MAPPED |
| `INSTN_NUMBER` | `school_code` (zfill 4) | MAPPED |
| `SUBGRP_DESC` | `demographic` (`all`) | MAPPED (constant asserted) |
| `TEST_CMPNT_TYP_CD` | `test_component` | MAPPED |
| `INSTN_NUM_TESTED_CNT` / `INSTN_AVG_SCORE_VAL` | `num_tested` / `avg_score` on school rows | MAPPED |
| `DSTRCT_NUM_TESTED_CNT` / `DSTRCT_AVG_SCORE_VAL` | district rows (modal pair) | MAPPED |
| `STATE_NUM_TESTED_CNT` / `STATE_AVG_SCORE_VAL` | state rows (modal pair) | MAPPED |
| `SCHOOL_DSTRCT_NM` / `INSTN_NAME` | — (dimension attributes) | CORRECTLY EXCLUDED |
| `NATIONAL_NUM_TESTED_CNT` / `NATIONAL_AVG_SCORE_VAL` | — (national level out of scope) | CORRECTLY EXCLUDED |
| `#ASSMT_CD` / `HIGHEST_RECENT_IND` | — (constants `SAT` / `Highest`, asserted) | CORRECTLY EXCLUDED |

Nothing in gold lacks a bronze source.

**Contract prose fidelity (2025 claims vs the bronze doc): no contradiction found.** Each new
claim was checked against bronze or gold:
- "essay … in 2025 only 9 students statewide, every school and district value suppressed": bronze
  essay rows carry `STATE_NUM_TESTED_CNT` "9" with `TFS` in the district and school columns, on 9
  schools in 8 districts.
- "evidence_based_reading_and_writing (200-800; 2016-2019 and 2025 onward, absent 2020-2024)":
  `value_coverage` lists `missing_years: [2020 … 2024]`.
- "reading_test_score / writlang_test_score … 2016-2024 only": 0 rows in 2025.
- num_tested "in 2025 the two digital-SAT sections … fractions are halves, e.g. (247+248)/2 ->
  247.5": bronze Woodstock 628/0197 has EBRW `"247"`, Math `"248"`, Combined `"247.5"`.
- Limitations "in 2024 they already cover only ~30,900 of ~37,100 statewide Math testers":
  2024 state counts are 30,895 / 30,900 vs 37,143.
- The quality-check descriptions' numbers were reproduced exactly: 397 school + 171 district
  complete groups plus the state row, max abs diff 0.1; 2016-2017 has 206 groups off by more than
  1 point (17 + 52 + 40 + 97), max 7.0; the count mean is exact at school and district level, and
  the state is off by 0.5 (44,722 vs 44,721.5).

## Value-Level Spot Checks

**Wholesale 2025 trace.** An independent script read the 2025 CSV with `csv.DictReader`, built
the expected school rows 1:1, built the district and state rows from the context columns, and
compared against `year=2025/*.parquet`:

```
bronze rows 1389
distinct non-numeric Counter({'TFS': 552})
non-constant rollup groups []
expected gold rows 1983
gold rows 1983
missing 0 extra 0 mismatch 0 []
TFS pairing violations 0 0
TFS counts inst cnt/avg, dist cnt 198 198 78
```

`non-constant rollup groups []` means every (district, component) and (state, component) context
pair is constant in 2025. The modal-pair vote is unanimous, and the manifest correctly records no
2025 `reclassified` event (only the two known 2024 entries).

### 4a Extreme-row traces (2025)

| entity | bronze (line: count, avg) | gold | verdict |
|---|---|---|---|
| global max avg: 667/1019 Gwinnett School of Math, Science and Technology, Combined | line 703: `"193","…","1342.5"` | (193.0, 1342.5) | MATCH |
| same school, Math / EBRW | lines 705 / 704: `"193","675.2"` / `"193","667.3"` | 675.2 / 667.3 (both component maxima) | MATCH |
| Combined school min: 644/4069 Towers HS | line 429: `"144","777.1"` (district context `"4213.5"`, `"922.6"`) | (144.0, 777.1) | MATCH |
| Math school min: 721/3756 Josey HS | line 1078: `"22","376.8"` | (22.0, 376.8) | MATCH |
| EBRW school min and all three district minima: 730 Talbot / 0190 Central Elem/High | lines 1130-1132: district `"24"`; Combined 786.3, EBRW 393.8, Math 392.5 | district (24.0, 786.3) / (24.0, 393.8) / (24.0, 392.5) | MATCH |
| Combined district max: 773 Decatur | line 1327: `"242","1155.2"` | (242.0, 1155.2) | MATCH |
| Math district max: 658 Forsyth | line 538: `"1922","565.5"` | (1922.0, 565.5) | MATCH |
| EBRW district max: 739 Towns | line 1161: `"15","606"` | (15.0, 606.0) | MATCH |
| min num_tested: 602 Atkinson district | `"10","10"` on all three components | 10.0 on all three | MATCH |
| max num_tested: state Math / Combined / EBRW | `"44722"` / `"44722"` / `"44721"` | 44,722 / 44,722 / 44,721 | MATCH |
| state essays | `"9","3.2"`, `"9","4.9"`, `"9","13.1"`, `"9","5"` | (9, 3.2) / (9, 4.9) / (9, 13.1) / (9, 5.0) | MATCH |

All 2025 averages lie within their scales (Combined school 777.1-1342.5, Math 376.8-675.2, EBRW
393.8-667.3), so no §4b mask fires in 2025. The wholesale trace confirms gold avg_score equals
bronze on every row.

**Fractional Combined counts (2025):** exactly 6 values, all on `combined_test_score`.
Schools: 628/0197 247.5 (EBRW 247, Math 248), 644/0276 180.5 (180, 181), 660/0191 248.5
(249, 248). Districts: 628 1428.5 (1428, 1429), 644 4213.5 (4213, 4214), 660 4167.5 (4168,
4167). Each is the exact two-section mean, as the bronze doc says.

### 4b Ordinary traces

- 2025 Appling County 601/0103 (bronze lines 2-4): Combined `"42","982.6"`, EBRW `"42","508.8"`,
  Math `"42","473.8"`, with district context identical. Gold school and district rows are
  (42, 982.6) / (42, 508.8) / (42, 473.8). MATCH; 473.8 + 508.8 = 982.6.
- 2024 same school (regression anchor; bronze lines 2-5): Combined `"40.3","997.5"`, Math
  `"47","485.3"`, RT `"37","260.5"`, WL `"37","251.6"`. Gold matches. MATCH.
- 2011 same school (Era 4 anchor): bronze `2010-11,601,…,103,…,Combined,…,85,85,1338,1268,1268`.
  Gold 0103 combined (85.0, 1268.0), reading 464, mathematics 457, writing 347. MATCH.
- Eras 1-3 and the rest of 2011-2024: byte-identical to the approved gold, which the 2026-09
  reviews traced (see Cross-Era Consistency).

### 4c Sentinel year-attribution (Risk 3): PASS

2025 takes its year from `LONG_SCHOOL_YEAR` `2024-25` → 2025 via `parse_school_year`, and
`transform_file` checks it against the filename year (both 2025). No year-bearing strings occur
in the 2025 values.

### 4d Aggregate feasibility screen (Risk 4), 2025: PASS

District and state rows come from bronze context, so the feasibility screen applies:

```
2025 min published school count 10.0 min published district count 10.0
district infeasibilities 0
state math_section_score n 44722.0 vis 44135.0 e 587.0 n_supp 54 avg 504.1 bounds 500.3 508.2
state evidence_based_reading_and_writing n 44721.0 vis 44134.0 e 587.0 avg 532.9 bounds 528.6 536.5
state combined_test_score n 44722.0 vis 44134.5 e 587.5 avg 1037.0 bounds 1028.9 1044.7
```

Every district count is ≥ its largest school count. Every district with no suppressed school
equals its school sum exactly. Hidden students per suppressed school are at most 9.0 in every
district (TFS means fewer than 10). District means lie inside their bounds.

One state-level observation, not 2025-specific: the 2025 state count exceeds the published
district sum by 475 across 14 suppressed districts, more than 14 × 9 = 126. The same gap appears
in 2022 (222 over 12) and 2023 (361 over 16). So the state count includes test-takers attributed
to no published district. It is consistent across years and the state mean is feasible, so this
is not a finding.

### 4e Dedup tie-break (Risk 5): N/A for 2025

One file per year and no within-file repeats: the re-derivation's key-uniqueness assert passed.
The 2016 two-file year and the 2004 duplicate block are unchanged (byte-identical).

### 4f Suppression semantics (2025): PASS

- `TFS` on a core component: line 101, `"619","Calhoun County","0113",…,"Combined Test
  Score",…,"TFS","TFS",…,"TFS","TFS"` → gold 619/0113 combined (NULL, NULL), and the row is kept.
- `TFS` on an essay: line 594, `"660","Fulton County","0205",…,"Essay Writing Score -
  New","251537.0","9","TFS","TFS","4","5","TFS","TFS"` → gold school 660/0205 and district 660
  `essay_writing_score` are (NULL, NULL); the state row is (9, 5.0).
- TFS always pairs in 2025 (0 count/average mismatches at school or district level). The only
  non-numeric token in any `_CNT`/`_VAL` column is `TFS` (552 cells), so the `strict=False` cast
  drops nothing else. The trailing-dot `"2004965."` and the `.0` forms appear only in the
  out-of-scope `NATIONAL_*` columns.

## Validation Cross-Read

`_validation.json` (2026-10-25T13:44:23Z): **passed = true**, 23 pass / 0 fail / 1 warning.
`contract_parquet_schema` (66 files), `contract_quality_sql` (**16** checks, up from 14), and
`grain_uniqueness` all pass. `foreign_keys` passes: districts 193 keys (unchanged; every 2025
district already existed), schools 596 (up from 578), demographics 10. A repo-wide re-run of
`scripts/check_referential_integrity.py` after validation also passes:
`education/sat_scores_highest … All foreign keys resolve`, 107/107 topics clean, 6/6 dimension
PKs unique. The 451 2025 bronze school names agree with the schools dimension; the one low
similarity score is a dimension-side 35-character cut, noted below.

The warning `null_rate_spikes` (9 spikes) is the same set as before the refresh. Its causes are
documented: 2005-2010 avg_score is count-only on subgroup rows, and 2021-2023 TFS suppression
rises. 2025 is not a spike (13.7% NULL).

**schema_hash:** `54310a68e15a2192a2cc29d30867e593e87667bc641b53c7e54127633abfa3e7`, identical
to the pre-refresh contract. **Version policy: correct.** `version: 1.2.0` is unchanged; the new
year, the two new quality checks, the widened `test_component_year_coverage` and the prose edits
all sit outside `schema_hash`, and the enum is unchanged (14 values).

**New quality checks are correct and not vacuous:**
- `combined_test_score_equals_math_plus_ebrw` covers 569 complete 2025 groups (397 school + 171
  district + 1 state), max diff 0.1. Its 2025-onward scope is justified: 2016-2017 has 206
  violators. 2018-2019 would also pass (0 groups off by more than 1.0, max 1.0), but those years
  are already enforced by the three-section check.
- `combined_test_score_num_tested_is_mean_of_math_and_ebrw`: max diff 0.0 at school and district
  level, 0.5 at state (passes because the test is a strict `> 0.5`).
- `test_component_year_coverage` (widened): admits EBRW in 2016-2019 and 2025+, rejects it in
  2020-2024, and rejects `reading_test_score` / `writlang_test_score` after 2024.

**§4b masking audit (5b).** No new mask; no 2025 value is out of scale. The existing masks are
documented in the avg_score description and `null_meaning` and are range-guarded by
`avg_score_within_component_scale`. But the `masked_values` counts are overstated: 26 recorded
for 23 NULLed cells. See Fix 2.

**§15b coverage (5c).** The 2025-specific invariants are authored (both composite checks and the
fractional-count rule). One component-total invariant is missing for every redesigned year: see
Fix 1.

**v1 parity (5d), verbatim:**

```
DIFFERS from v1
  v1:  64c73931ccbd4a49d7aa4baf6c7fcff32651072f6a58597194e12291b94a411b
  now: 720de1125cb9ee577c2e0c1fe4edc30986cf0db30eb9a27d4fc1252787dedc1c
```

Explained, not a defect:
1. The pre-refresh snapshot hashes to
   `b92dfcc110381ae686f50a0e035d86d3eadefca744d91113cb2a21de90225a4f`, which is exactly
   `topic-status.yaml`'s `approved_gold_sha256` (approved 2026-09-05).
2. The approved gold already differed from v1. The 2026-09-03 review recorded MATCH; commit
   `14107a84` (2026-09-05, "Apply data-review fixes") then NULLed the 3 in-range avg_score values
   of the contaminated 2009 South Atlanta Leadership row. Gold 2009 761/0308 now shows
   mathematics, reading, verbal_math and writing all `avg_score` null with `num_tested` 115.
3. All 63 approved parquet files are byte-identical now. The only addition is
   `year=2025/{schools,districts,states}.parquet`.

`check_approved_topics.py` will report drift for this topic until it is re-approved. That is
expected.

## Cross-Era Consistency

- **Regression vs the pre-refresh snapshot (2004-2024): PASS, byte-identical.** All 63 files have
  matching SHA-256. A natural-key value diff per detail level also gives 0 mismatches: schools
  118,909 = 118,909, districts 55,035 = 55,035, states 319 = 319.
- **Era 5 extension:** 2025 routes to `era_5` by its column signature (header identical to 2024).
  The Era 5 path needed only vocabulary-level handling, and every label was already mapped.
- **State continuity 2023 → 2024 → 2025:** Combined avg 1035.4 → 1043.6 → 1037.0; Math 505.6 →
  505.4 → 504.1; EBRW 523 (2019) → 532.9 (2025). Math count 38,511 → 37,143 → 44,722 (×1.20), a
  plausible level (2022: 42,864). No >10x jump and no shift that reverts the next year. The
  Combined count moves 38,401 → 32,979 → 44,722 (×1.36); the 2024 dip is a three-section-mean
  artifact (Judgment Call 1).
- **Cross-year NULL sweep:** no `FLAG` or `INVESTIGATE` output. The 2025 per-component school
  NULL rate is 12.0% on core components and 100% on essays (bronze TFS).
- **Highest vs recent basis (sibling bronze):** see Judgment Call 2.

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| Silent column drops | PASS | `_require_columns` guards all 10 Era 4/5 inputs; the 2025 header is identical to 2024 |
| Era routing | PASS | `detect_era_by_columns` → `era_5` for 2025 (manifest `files_processed`) |
| Filter logic logged and justified | PASS | No 2025 filter events; earlier filters unchanged and recorded |
| Normalization map completeness | PASS | 7/7 2025 labels mapped; `replace_strict(default=None)` plus 0 unmapped |
| `strict=False` casts | PASS | Only `TFS` is non-numeric in 2025 (552 cells, all intended NULLs) |
| Dedup keys / tie-break | PASS | No 2025 duplicates; dedup delta recorded per year |
| Year extraction | PASS | `LONG_SCHOOL_YEAR` → 2025, filename cross-check passes |
| Modal-pair rollup | PASS | 2025 vote unanimous (all groups constant); no 2025 `reclassified` event, as expected |
| §4b mask bookkeeping (5b) | FLAG | Contaminated-row masks double-recorded in `masked_values` (Fix 2) |
| §15b coverage (5c) | FLAG | `essay_total` component invariant un-authored (Fix 1) |

## Required Fixes

### Fix 1: Missing §15b invariant — essay_total is not checked against its three essay dimensions
- **Severity**: MEDIUM
- **Issue**: College Board defines the SAT Essay total as the sum of the three dimension scores
  (Reading + Analysis + Writing, each 2-8 → total 6-24). GOSA's published averages honor this on
  every complete group in every redesigned year, but no contract quality check enforces it. It
  is the essay twin of the three authored composite checks (`verbal_math`, `combined`,
  `combined_test_score`), and a component-swap or mis-labelled essay row would go unnoticed. The
  gap predates this refresh; 2025 adds one complete group (the state row).
- **Evidence**: Executed over gold, groups where all four essay components are non-NULL,
  as (year, groups, max abs diff, groups off by more than 0.5):
  `(2016, 434, 1.0, 182), (2017, 502, 1.0, 244), (2018, 506, 1.0, 135), (2019, 465, 1.0, 108),
  (2020, 426, 1.0, 123), (2021, 307, 1.0, 113), (2022, 178, 1.0, 67), (2023, 6, 0.1, 0),
  (2024, 1, 0.1, 0), (2025, 1, 0.0, 0)`. That is 2,826 groups, max abs diff 1.0 (integer rounding
  in 2016-2022). 2025 state: 4.9 + 3.2 + 5.0 = 13.1 = `essay_total`.
- **Location**: `_quality_checks()` in transform.py
- **Suggested fix**: Add a conditional-aggregation pivot check (same pattern as the existing
  composite checks, never a self-join) scoped to `year >= 2016`:
  `SELECT COUNT(*) FROM (SELECT year, district_code, school_code, demographic, MAX(CASE WHEN
  test_component='essay_total' THEN avg_score END) AS total, MAX(CASE WHEN
  test_component='essay_reading_score' THEN avg_score END) AS r, MAX(CASE WHEN
  test_component='essay_analysis_score' THEN avg_score END) AS a, MAX(CASE WHEN
  test_component='essay_writing_score' THEN avg_score END) AS w FROM {object} WHERE year >= 2016
  AND test_component LIKE 'essay%' GROUP BY year, district_code, school_code, demographic) WHERE
  total IS NOT NULL AND r IS NOT NULL AND a IS NOT NULL AND w IS NOT NULL AND ABS(total - r - a -
  w) > 1.0`, `mustBe: 0`. Quality checks sit outside `schema_hash`, so there is no version bump
  and no gold change.

### Fix 2: masked_values double-records the 3 contaminated-row masks (26 entries for 23 NULLed cells)
- **Severity**: LOW
- **Issue**: `_null_invalid_sat_scores` ORs `contaminated_expr` into `invalid_expr` before
  grouping `invalid` by component to record the `outside_sat_scale_{component}` events. The
  three in-range South Atlanta Leadership values (2009 761/0308 reading = 798, mathematics = 789,
  verbal_math = 1587) are therefore recorded twice: once as
  `contaminated_row_writing_out_of_scale_761_0308` and again as "outside SAT scale", which they
  are not. The manifest is the audit trail reviewers use to verify mask counts, and it no longer
  reconciles with the docstring and contract ("20 values" out of scale + 3 contaminated = 23).
  Gold data is unaffected. This predates the refresh: the pre-refresh manifest has the same five
  entries, and the 2026-09-04 Kimi review expected "`masked_values` count 23" after its fix.
- **Evidence**: The current manifest `masked_values` has `contaminated_row_writing_out_of_scale_761_0308`
  3 (2009), `outside_sat_scale_reading` 4, `outside_sat_scale_mathematics` 3,
  `outside_sat_scale_verbal_math` 3, `outside_sat_scale_writing` 13: sum 26. Genuinely out of
  scale per the docstring: reading 3 (Heritage 1022, Rockdale 1055, Elberta 822), mathematics 2,
  verbal_math 2, writing 13 = 20; plus 3 contaminated = 23. Code at transform.py:1161-1172:
  `invalid_expr = invalid_expr | contaminated_expr`, then
  `invalid = df.filter(invalid_expr)` → `for component, group in invalid.group_by("test_component"): manifest.record_masked(... f"outside_sat_scale_{component[0]}" ...)`.
- **Location**: `_null_invalid_sat_scores()` in transform.py
- **Suggested fix**: Keep the range-only expression separate. Record the per-component
  `outside_sat_scale_*` events from `df.filter(range_expr)`, and apply
  `range_expr | contaminated_expr` only in the final `pl.when(...)` NULLing. Expected manifest
  after re-run: reading 3, mathematics 2, verbal_math 2, writing 13, contaminated 3 (total 23).
  Gold is byte-identical.

## NEEDS_JUDGMENT

### Judgment Call 1: 2024 combined_test_score count (and average) mix populations, so the 2024→2025 Combined trend is distorted
- **Severity if confirmed**: LOW
- **Suspicion**: GOSA reports the Combined count as the mean of the section counts and the
  Combined average as the sum of the section averages. In 2024 the sections cover different
  students: Math 37,143 vs Reading Test 30,895 and WritLang 30,900, probably because digital-SAT
  takers have no test scores. So the 2024 Combined count (32,979 = mean of the three) understates
  Math testers by 11%, and the 2024 Combined average (1043.6 = 505.4 + 272.2 + 266.0) adds
  averages taken over different groups. In 2025 both sections cover the same students (44,722 /
  44,721). A consumer charting `combined_test_score` (the contract's example component) sees the
  count jump +35.6% from 2024 to 2025, against +20.4% on Math, and a Combined average that is not
  like-for-like across the two years.
- **Evidence available**: State rows: Combined (n, avg) 2023 (38,401, 1035.4), 2024 (32,979,
  1043.6), 2025 (44,722, 1037.0). Math 38,511 / 37,143 / 44,722. The ratio of Combined count to
  Math count is 0.997 / 0.888 / 1.000. The contract states the parts (the mean-of-sections count;
  the 2024 RT/WL coverage of ~30,900 of ~37,100) but never draws the consequence for
  `combined_test_score`.
- **Why uncertain**: The cause (digital-SAT takers lacking test scores) is inferred; the source
  does not say it, and the contract itself hedges it ("most likely"). Whether a caveat is worth
  adding is an editorial call.
- **Location**: `limitations` in `_emit_contract_and_readme()` (transform.py)
- **If confirmed, suggested fix**: Add one sentence to the limitations: "2024
  combined_test_score is computed over sections that cover different students (Math 37,143 vs
  Reading/Writing tests ~30,900), so its count (32,979) understates test-takers and its average
  is not like-for-like with 2023 or 2025; use math_section_score's count for 2024 headcounts."
  Prose only, no version bump.

### Judgment Call 2: since 2018 the "Highest" file is nearly identical to the "Recent" file
- **Severity if confirmed**: LOW
- **Suspicion**: The contract says scores "reflect each student's HIGHEST section score across
  SAT administrations", distinct from `sat_scores_recent`. In GOSA's Era 4/5 files the two bases
  stop differing in a meaningful way from 2018 on. A highest-score average should usually exceed a
  most-recent one, as it does in 2017 and in every 2004-2010 year. 2025 continues the 2018+
  pattern, so users comparing the two topics will find no real difference.
- **Evidence available**: School-average comparison of the two bronze files on matching keys
  (both published), as (pairs, identical, highest > recent, highest < recent): 2017 (3,393; 1,634;
  1,713; 46); 2018 (3,399; 3,386; 12; 1); 2019 (3,262; 3,241; 21; 0); 2020 (2,732; 2,732; 0; 0);
  2021 (2,240; 2,240; 0; 0); 2022 (2,020; 2,020; 0; 0); 2023 (1,548; 1,515; 33; 0); 2024 (1,516;
  1,468; 39; 9); 2025 (1,191; 1,166; 23; 2). State Combined (n, avg) highest vs recent: 2017
  (62,394.3, 1053) vs (61,246, 1048); 2025 (44,722, 1037) vs (44,720, 1037).
- **Why uncertain**: Gold faithfully mirrors the publisher, and the 2018 change is GOSA's (or
  College Board's) methodology, which the bronze does not document. It predates this refresh,
  and it affects the sibling topic equally.
- **Location**: `description` / `notes` in `_emit_contract_and_readme()` (and the sibling
  `sat_scores_recent` transform)
- **If confirmed, suggested fix**: A contract note in both topics: "From 2018 the source's
  Highest and Recent files are nearly identical (2020-2022 identical on every published school
  average), so the two bases differ materially only through 2017."

## Notes

- **schema_hash** `54310a68e15a2192a2cc29d30867e593e87667bc641b53c7e54127633abfa3e7` (unchanged);
  contract `version: 1.2.0` (unchanged, correct). Validation 23 pass / 0 fail / 1 warning; 16
  contract quality checks.
- **Pre-refresh artifacts** used for the regression: snapshot gold, manifest (generated
  2026-09-26T21:23:31Z) and contract in the session scratchpad `gold_before/`. The snapshot hash
  equals the approved baseline.
- **Bronze doc imprecision (not served; no fix required):** the 2025 "Internal consistency" bullet
  and ETL Consideration 20 say Combined = Math + EBRW does "not hold on the highest basis in
  2016–2019". Gold shows all 206 violators in 2016-2017; 2018 and 2019 hold within 1.0 on all
  582 + 570 complete groups. The contract's own wording ("2016-2017 files do not satisfy it") is
  correct. Worth correcting in the doc at the next bronze-doc edit.
- **Shared-constant side effects (not this topic's to fix):** the GOEWS `SOURCE_NAME` change
  re-emits the contract tag as `governor's office of education and workforce strategy` (was
  `gosa`), the same as in the already-committed refreshed topics (e.g. `student_mobility_rate`,
  `act_scores`). The prose still says "2004-2025 GOSA publications" and "Suppressed by GOSA (TFS
  marker, 2011-2025)" although the 2025 file is a GOEWS publication; that is a house-style nit,
  not a contradiction.
- **Dimension label (not this topic's to fix):** school 644/0610 is named "Arabia Mountain High
  School - Acade" in the schools dimension (35-character cut). The 2025 SAT bronze carries the
  longer "Arabia Mountain High School - Academy of Engi…", so the truncation repair could use this
  file if the dimension build scanned it.
- **Known environment issue:** `scripts/check_contracts.py` fails locally on every contract
  because the installed datacontract-cli predates apiVersion v3.2.0. Not run here and not a
  finding.
- Scratch scripts for this review (re-derivation, feasibility screen, highest-vs-recent
  comparison) are in the session scratchpad. No repo file other than this report was written.

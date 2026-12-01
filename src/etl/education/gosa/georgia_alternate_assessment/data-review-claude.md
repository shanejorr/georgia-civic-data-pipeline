# Data Review: georgia_alternate_assessment

**Date**: 2026-10-24
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The 2025 refresh (school year 2024-25) is accurate. I rebuilt 2025 gold directly from
`georgia_alternate_assessment_gaa_2025.csv` with a separate, hand-written mapping and a
strict cast, and compared it row by row. All 63,173 rows match on every key and all 11
metrics, with 0 mismatches and identical NULL counts. All 22 demographic labels and 4
subjects map correctly. The 2025 quirks hold exactly as documented. There is no
regression: all 36 pre-refresh parquet files are byte-identical to the snapshot, and the
snapshot hashes to the approved baseline `17cb191c…`. v1 parity **DIFFERS**. The July
2026 §2a restructure (commit `a2c7a95d`) explains this, together with the three new 2025
files. Two MEDIUM fixes remain:
- **Active Duty placeholder values (pre-existing, 422 rows added in 2025).** The source
  fills its Active Duty subgroup with placeholder achievement values: zero shares, plus
  zero counts in 2022-2023. Gold serves them as real zeros on all 875 `active_duty` rows
  from 2022-2025, and the zeros are provably impossible against the `military_connected`
  superset. The key metric is already NULL on these rows, so the headline is protected.
- **Unpoliced shares in 2024-2025.** No quality check covers the per-level shares from
  2024 on, where they are the only signal on 84% of rows. The share partition holds
  exactly for every non-Homeless row from 2022 on, but nothing asserts it.

## Manifest Verification

Preconditions: transform mtime `2026-10-25T02:49:57Z` ≤ manifest `generated_at`
`2026-10-25T02:50:29Z` ≤ validation `timestamp` `2026-10-25T02:53:49Z` → FRESH;
`_validation.json` `passed: true`; `read_loss` section absent (0 events).

| column | entries | bronze seen | gold produced | unmapped | contract enum | status |
|---|---|---|---|---|---|---|
| `demographic` | 22 | 22 | 22 | 0 | 22, set-equal | PASS |
| `subject` | 4 | 4 | 4 | 0 | 4, set-equal | PASS |

2a completeness: the 2025 bronze doc lists the same 22 `SUBGROUP_NAME` values and 4
`TEST_CMPNT_TYP_NM` values as 2024 ("No value is new and none is gone"). All appear in
`bronze_values_seen`. The 2025 file was routed to `era_6_2024_2025` (manifest
`files_processed`), and the pre-2025 categorical maps are unchanged from the snapshot
manifest.

**Demographic map, every entry, with 2025 bronze → gold row counts (executed group-by,
all equal):**

| bronze → gold | correct? | 2025 bronze / gold rows |
|---|---|---|
| All Students → `all` | YES, the total row | 6,288 / 6,288 |
| Economically Disadvantaged → `economically_disadvantaged` | YES | 6,138 / 6,138 |
| Not Economically Disadvantaged → `not_economically_disadvantaged` | YES, the complement (not collapsed into ED) | 1,901 / 1,901 |
| Limited English Proficient → `english_learners` | YES, LEP = EL | 1,499 / 1,499 |
| Not Limited English Proficient → `not_english_learners` | YES | 6,253 / 6,253 |
| Students with Disabilities → `students_with_disabilities` | YES | 6,284 / 6,284 |
| Students without Disabilities → `students_without_disabilities` | YES (polarity kept) | 6 / 6 |
| Female → `female` / Male → `male` | YES | 4,801 / 4,801; 5,905 / 5,905 |
| White → `white` | YES | 4,222 / 4,222 |
| Black or African American → `black` | YES | 4,776 / 4,776 |
| Hispanic → `hispanic` | YES | 2,984 / 2,984 |
| Asian → `asian` | YES, Asian-only (split convention, see 2e) | 1,132 / 1,132 |
| Native Hawaiian or Other Pacific Islander → `pacific_islander` | YES | 62 / 62 |
| American Indian or Alaskan Native → `native_american` | YES | 109 / 109 |
| Two or More Races → `multiracial` | YES | 1,587 / 1,587 |
| Migrant → `migrant` / Non-Migrant → `not_migrant` | YES | 100 / 100; 6,286 / 6,286 |
| Homeless → `homeless` | YES (label right; values carry the source anomaly) | 1,178 / 1,178 |
| Foster Care → `foster_care` | YES | 784 / 784 |
| Military Connected → `military_connected` | YES, the superset | 456 / 456 |
| Active Duty → `active_duty` | YES, the subset; distinct key, non-additive declared (the label is right, but the values are placeholders: Fix 1) | 422 / 422 |

**Subject map:** English Language Arts → `english_language_arts` (19,533 / 19,533),
Mathematics → `mathematics` (19,523 / 19,523), Science → `science` (14,933 / 14,933),
Social Studies → `social_studies` (9,184 / 9,184). All correct.

**2e Asian/PI (Risk 1):** script output `Race buckets present: ['asian', 'black',
'hispanic', 'multiracial', 'native_american', 'pacific_islander', 'white']` → `SPLIT`.
PASS: split convention. Bronze publishes a separate "Native Hawaiian or Other Pacific
Islander" row in 2025 (62 rows), and gold has no `asian_pacific_islander`.

**2f mutual exclusivity (Risk 6):** PASS: single convention. No rollup key sits alongside
its split keys. `active_duty` ⊂ `military_connected` is a declared `non_additive`
nesting, not a collision.

**Row-count reconciliation (3a / 3b):**

| year | bronze | filtered | gold | expansion | state / district / school (2025) |
|---|---|---|---|---|---|
| 2004-2007 | 9,186 | 9,186 (`pre_2011_participation_era`) | 0 | n/a | n/a |
| 2011-2023 | unchanged from snapshot | 0 | = bronze | 1.0 | n/a |
| 2024 | 63,689 | 0 | 63,689 | 1.0 | n/a |
| 2025 | 63,173 | 0 | 63,173 | 1.0 | 86 / 9,175 / 53,912 (bronze doc: 86 / 9,175 / 53,912) |

Summed gold parquet rows = 302,466 = manifest `total_gold` (239,293 before the refresh
+ 63,173). Every expected year is present: 2011-2019 and 2022-2025.

## Column Coverage

| bronze column (Era 6, 2025 file) | gold column | status |
|---|---|---|
| `#ASSMT_CD` | n/a | CORRECTLY EXCLUDED: constant `GAA` (verified, single value) |
| `LONG_SCHOOL_YEAR` | (`year` cross-check) | CORRECTLY EXCLUDED: asserted to be the single value `2024-25`, which matches filename year 2025 |
| `SCHOOL_DISTRCT_CD` | `district_code` | MAPPED: `ALL` → NULL; 3-digit (61,925 rows) and 7-digit (1,162 rows) kept as-is |
| `SCHOOL_DSTRCT_NM` | n/a | CORRECTLY EXCLUDED (dimension attribute) |
| `INSTN_NUMBER` | `school_code` | MAPPED: `ALL` → NULL; all 53,912 school codes are 4 characters |
| `INSTN_NAME` | n/a | CORRECTLY EXCLUDED (dimension attribute) |
| `ACDMC_LVL` | n/a | CORRECTLY EXCLUDED: constant `ALL GRADES` (verified) |
| `SUBGROUP_NAME` | `demographic` | MAPPED |
| `TEST_CMPNT_TYP_NM` | `subject` | MAPPED |
| `NUM_TESTED_CNT` | `num_tested` | MAPPED |
| `BEGIN_CNT` / `DEVELOPING_CNT` / `PROFICIENT_CNT` / `DISTINGUISHED_CNT` | `num_{beginning,developing,proficient,distinguished}_learner` | MAPPED |
| `BEGIN_PCT` / `DEVELOPING_PCT` / `PROFICIENT_PCT` / `DISTINGUISHED_PCT` | `pct_{…}_learner` (÷100) | MAPPED |
| n/a (derived) | `pct_developing_learner_or_above`, `pct_proficient_learner_or_above` | derived from the shares, capped at 1.0 within 0.005 |

No gold column is fabricated. The Era 6 maps (`ERA6_COUNT_MAP` / `ERA6_PCT_MAP`) contain
no typos. A transposition would have shown up as a mismatch in the full-row rebuild below.

**Contract prose fidelity (2025 edits):** coverage `2011-2019, 2022-2025`, summary
`2011-2025`, `year_range` 2011-2025, `available_years` + 2025, Homeless counts (1,178;
4 / 330 / 844), the num_tested ~84% claim (2025: 53,356 / 63,173 = 84.46%), the
active_duty distinguished-share NULL claim, the 2025 max 100.2 share sum, the
`_or_above` overshoot "up to 0.001" (2025 raw max 1.001) and "largest shortfall 422" all
agree with the bronze doc and with gold. Two descriptions contradict the data rather than
the bronze doc; both are folded into Fix 1:
- "Only the distinguished share is suppressed, on the active_duty rows"
  (`pcts_published_when_counts_suppressed_2024_on`), together with the description
  wording "while still publishing the level percentages". These present the active_duty
  zeros as real published shares.
- "2022+ can undershoot because some tested students receive no band"
  (`level_counts_sum_le_num_tested`). The executed attribution shows that every
  undershoot row is either an active_duty placeholder row or a Homeless 2x row.

## Value-Level Spot Checks

**Strongest evidence: a full-row independent rebuild of 2025.** The script is
`scratchpad/gaa_review/full2025.py`. It reads bronze with `infer_schema_length=0`, maps
values with a hand-written demographic and subject dict (not the shared alias table),
casts with `strict=True` after replacing `"TFS"`, and divides by 100. It then
full-joins against the three gold files on `(level, district_code, school_code,
demographic, subject)`. Output: `joined rows 63173 bronze-only 0 gold-only 0`. Per
column the mismatch count is 0:

| column | mismatches | gold NULLs | bronze NULLs |
|---|---|---|---|
| num_tested | 0 | 53,356 | 53,356 |
| num_beginning / developing / proficient / distinguished_learner | 0 / 0 / 0 / 0 | 62,921 / 60,757 / 59,843 / 61,791 | same |
| pct_beginning / developing / proficient_learner | 0 / 0 / 0 | 0 / 0 / 0 | 0 |
| pct_distinguished_learner | 0 | 422 | 422 |
| pct_developing_learner_or_above | 0 (1,712 rows capped, raw max 1.001) | 422 | n/a |
| pct_proficient_learner_or_above | 0 (31 rows capped, raw max 1.001) | 422 | n/a |

**4a extreme-row traces (2025).** Bronze line numbers are from the 2025 CSV; all fields
are quoted in the source.

| entity (extreme) | bronze (verbatim tail) | gold | verdict |
|---|---|---|---|
| state, All Students, ELA (2025 max num_tested, num_proficient, num_distinguished) | L63089 `"All Students","English Language Arts","12662","384","3782","5832","2664","3","29.9","46.1","21"` | 12662 / 384 / 3782 / 5832 / 2664; 0.03 / 0.299 / 0.461 / 0.21; dev+ 0.97; prof+ 0.671 | MATCH |
| state, All Students, Math (max num_beginning 460, num_developing 4953) | L63090 `"12606","460","4953","5479","1714","3.6","39.3","43.5","13.6"` | 12606 / 460 / 4953 / 5479 / 1714; 0.036 / 0.393 / 0.435 / 0.136; 0.964; 0.571 | MATCH |
| district 601, All Students, Social Studies (min num_tested 10) | L106 `"10","TFS","TFS","TFS","TFS","10","40","40","10"` | 10; counts NULL; 0.1 / 0.4 / 0.4 / 0.1; 0.9; 0.5 | MATCH |
| district 627, Foster Care, Science (max pct_beginning 1.0, min `_or_above` 0) | L7974 `"TFS","TFS","TFS","TFS","TFS","100","0","0","0"` | all counts NULL; 1.0 / 0 / 0 / 0; 0.0; 0.0 | MATCH |
| district 601, Male, ELA (rounding cap) | `0`, `25`, `56.3`, `18.8` (raw sum of the top 3 = 1.001) | 0.25 / 0.563 / 0.188; dev+ 1.0 (capped); prof+ 0.751 | MATCH |

**4b ordinary traces (2025, all levels and code formats).**

| entity | bronze | gold | verdict |
|---|---|---|---|
| school 601/0103 Appling County HS, All Students, ELA | L2 `"TFS","TFS","TFS","TFS","TFS","0","75","25","0"` | num_tested + counts NULL; 0 / 0.75 / 0.25 / 0; 1.0; 0.25 | MATCH |
| school 631/3050 Babb MS, Not LEP, ELA | L10874 `"13","TFS","TFS","TFS","TFS","0","23.1","46.2","30.8"` | 13; counts NULL; 0 / 0.231 / 0.462 / 0.308; dev+ 1.0 (raw 1.001 capped); prof+ 0.77 | MATCH |
| 7-digit state-charter district 7820615 (Scintilla), All Students, Science | L60879 `"7820615",…,"ALL","ALL",…,"TFS"×5,"0","0","100","0"` | `district_code='7820615'`, school NULL; 0 / 0 / 1.0 / 0; 1.0; 1.0 | MATCH |
| school 7830649/0649 Rocky Creek, Students without Disabilities, ELA | L61634 `…,"TFS"×5,"0","0","100","0"` | `students_without_disabilities`; 0 / 0 / 1.0 / 0 | MATCH |
| state Homeless ELA (quirk row) | L63163 `"844","13","93","180","136","1.5","11","21.3","16.1"` | 844 / 13 / 93 / 180 / 136; 0.015 / 0.11 / 0.213 / 0.161; 0.484; 0.374 | MATCH (as published) |
| state Homeless Science | L63165 `"320","TFS","51","79","21","2.8","15.9","24.7","6.6"` | beginning NULL; 51 / 79 / 21; shares match; 0.472; 0.313 | MATCH |
| state Active Duty ELA | L63159 `"134","TFS","TFS","TFS","TFS","0","0","0","TFS"` | 134; counts NULL; 0.0 / 0.0 / 0.0 / NULL; both `_or_above` NULL | MATCH to bronze (the values are placeholders: Fix 1) |

Earlier eras (2011-2024) were not traced again. Their parquet is byte-identical to the
approved snapshot (see Cross-Era Consistency), and the 2026-09-03 review traced it.

**2025-specific quirks (executed):**
- **Homeless:** 1,178 rows (4 state / 330 district / 844 school). Four-share sum min
  0.499, max 0.501, with 0 rows outside [0.499, 0.501] and 0 NULL sums. Every
  non-Homeless 2025 row sums to 0.999-1.002. The two state rows that report all four
  counts have num_tested exactly 2× the count sum: 844 = 2×422 and 834 = 2×417. Across
  2022-2025, all 130 Homeless rows with four counts are exactly 2× (50 / 77 / 1 / 2 by
  year), which confirms the transform docstring's "130 rows". The largest shortfall
  overall is 422 (2025 state Homeless ELA).
- **active_duty:** 422 rows. `pct_distinguished_learner`, `pct_developing_learner_or_above`
  and `pct_proficient_learner_or_above` are each NULL on 422/422 rows. The other three
  shares are non-NULL on all of them. 0 non-active_duty rows have NULL
  `pct_distinguished_learner` or a NULL key metric. 2024 is the same: NULL
  distinguished share only on `active_duty`, 430 rows.
- **num_tested NULL:** 2024: 53,791 / 63,689 = 84.46%; 2025: 53,356 / 63,173 = 84.46%.
  All 53,356 of the 2025 rows still carry shares.
- **`pcts_published_when_counts_suppressed_2024_on`:** the contract query now reads
  `WHERE year >= 2024 AND (pct_beginning_learner IS NULL OR …)`. Recomputed: 0
  violations across the 126,862 in-scope rows. The validator reports 28/28 quality
  checks passing.

**4c sentinel year-attribution (Risk 3):** N/A. No year-bearing strings are parsed;
`year` comes from the filename. `_assert_school_year_matches` passed: the 2025 file's
only `LONG_SCHOOL_YEAR` is `2024-25`. The stored `year` column is `[2025]` in all three
2025 files.

**4d aggregate feasibility (Risk 4, aggregates come from bronze), 2025:**
- 9,175 district rows. 0 have num_tested below the largest school num_tested, and 0 are
  below the visible school sum.
- 96 district groups have every school row visible. All 96 equal the school sum exactly
  (0 differ by more than 2%).
- 0 district rows suppress num_tested while one of their schools publishes it.
- 86 state rows. 0 are below the largest district and 0 below the visible district sum.
- The state All Students num_tested is 1.02-1.16× the visible district sum. That is
  consistent with 56-109 suppressed district cells.
- For All Students, the tested-weighted district `pct_proficient_learner` (ELA 0.4605,
  Math 0.4334, Sci 0.4614, SS 0.3758) is close to the state value (0.461 / 0.435 /
  0.465 / 0.38).
- PASS.

**4e dedup tie-break (Risk 5):** N/A. There is one file per year, with 0 duplicate
natural keys in the 2025 bronze and 0 in the 2025 gold.

**4f suppression semantics:** the `"TFS"` marker becomes NULL in both cases traced: the
Babb MS counts (L10874) and the Appling HS num_tested plus counts (L2). Both 2025 files
have no empty cells (bronze doc), so the empty-cell marker has no 2025 instance.

## Validation Cross-Read

`_validation.json`: passed, 23 pass / 0 fail / 1 warning.
`contract_parquet_schema`, `contract_quality_sql` (28 checks), `grain_uniqueness` and
`foreign_keys` all pass. Foreign keys: 217 district keys, 2,209 school keys and 22
demographic keys resolve. The 2025 data adds 28 school pairs first seen that year (for
example 7830638/0638 Peace Academy, 721/0115 W.S. Hornsby MS) and 3 new districts
(7830646, 7830649, 7830638). All of them are in the rebuilt dimensions.

The one warning is `null_rate_spikes`, with 8 spikes: num_tested and
num_beginning/developing/proficient_learner in 2024 and 2025. These are the documented
suppression policy (the 2024 four spikes were already present before the refresh, and
the 2025 four are their twins).

Contract `version: 2.0.0`, `schema_hash: 7bce7bd791672ea827cf6fad9e8ffe67b6fe9265854e2d16fc16823bcadbd619`.
Both are unchanged from the pre-refresh contract.

**§4b masking audit (5b):** the only `_null_*` helper is `_null_if_all`, which nulls the
`ALL` geography sentinel and is not a §4b mask. The manifest has no `masked_values`
section, which is consistent with no masks being applied. The gap is that a mask *is*
warranted for the active_duty placeholders (Fix 1).

**§15b coverage (5c):** the cross-column invariants are covered for 2011-2019: partition,
co-null and exact count sum. From 2022 they are covered only by an upper-bound sum,
`<=` for counts, the count/share pairing and the cumulative reconciliations. One gap is
material for 2024-2025. Counts are ≥ 94.6% NULL there, so `pct_matches_count_ratio`
reaches only 8,413 of 126,862 rows, and the shares are policed only by range, the
upper-bound sum and not-null. The partition lower bound holds exactly on every
non-Homeless row (Fix 2).

**v1 parity (5d), verbatim:**
```
DIFFERS from v1
  v1:  0240f508df436030aa90bf48051da5e24baf5359bae3b47e0e4469c398b11992
  now: 00e37c353a5d072dc3398fda460e823c2d2ee26382455034423ff06891516a74
```
Explained:
- The v1 baseline (2026-05-24) predates the §2a restructure (commit `a2c7a95d`,
  2026-07-17), which dropped the 2004-2007 participation era and `num_enrolled_ayp_grades`.
  The topic was then re-approved as `17cb191c1f3ada79681f20727f2fc3a51e89cb6dfa9be6062606a423e6143b00`
  (`topic-status.yaml`, 2026-07-18).
- The pre-refresh snapshot hashes to exactly that value.
- The current hash differs from it only because three `year=2025` files were added.

## Cross-Era Consistency

**Regression versus the pre-refresh snapshot (2011-2024):**
- Parquet: 36 files in the snapshot, 39 now. The 3 additions are
  `year=2025/{states,districts,schools}.parquet`; none are missing, and 0 of the shared
  files differ byte-wise.
- The snapshot's `_hash_paths` = `17cb191c…` = the approved `approved_gold_sha256`.
- Manifest: pre-2025 `row_counts.by_year` are identical, there are 0 per-year
  `metric_stats` differences, and the categorical maps are identical. The only label
  change is the file era `era_6_2024` → `era_6_2024_2025` for the 2024 file.
- Contract diff against the snapshot contract:
  - publisher prose (GOEWS, already in the working tree);
  - year ranges and lists, with 2025 added;
  - `value_coverage` `last_year` / `rows` counts;
  - example queries now pointing at 2025;
  - the 2025 prose additions;
  - the one query change, `pcts_published_when_counts_suppressed_2024` (`year = 2024`)
    → `pcts_published_when_counts_suppressed_2024_on` (`year >= 2024`).

  There are no schema, enum or grain changes, and `schema_hash` is unchanged.
- Transform diff: docstring and prose, the era label, and the widened check. No
  code-path change.
- Validation summary is unchanged (23 / 0 / 1).
- **No regression found.**

**Boundary 2024 → 2025 (same era, same handler):**
- State All Students tested is stable: ELA 12,589 → 12,662, Math 12,533 → 12,606, and
  the summed state All Students tested 34,001 → 34,095.
- The key metric falls 3-6 points: ELA 0.699 → 0.671, Math 0.636 → 0.571, Sci 0.621 →
  0.594, SS 0.718 → 0.684. This is driven by a lower distinguished share (ELA 0.237 →
  0.21, Math 0.163 → 0.136) and a higher developing share.
- No 10× or cumulative-publication signature: the change is gradual and continues the
  2023 → 2024 drift. It matches bronze to the digit, so it is the published result.

**Cross-year NULL sweep (3c)**, all explained:
- `num_beginning_learner` and `num_developing_learner` are ~100% NULL only in
  2024-2025 (suppression policy).
- `num_distinguished_learner` is ~100% NULL in 2011-2018 (3-tier era) and 2024-2025
  (suppression).
- `pct_distinguished_learner` is 100% NULL in 2011-2018 (3-tier era; asserted by
  `era3_distinguished_tier_absent`).
- No era-localized rename signature.

**Risk hypotheses:**

| # | risk | verdict |
|---|---|---|
| 1 | Asian/PI conflation | PASS: split convention (2e) |
| 2 | era rename typo | PASS: no unexplained ~100% NULL year; the 2025 rebuild matches |
| 3 | sentinel year attribution | N/A (4c) |
| 4 | derived-aggregate error | N/A, aggregates come from bronze; feasibility screen PASS (4d) |
| 5 | dedup inversion | N/A (4e) |
| 6 | mutual-exclusivity violation | PASS (2f) |
| 7 | semantically wrong mapping | PASS for all 26 map entries. One mapping is right while its source values are placeholders (Fix 1) |

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| Silent column drops | PASS | `required` column guard in `_transform_era36`; the Era 6 constants are verified, then dropped |
| Era routing | PASS | the 2025 file matched the `era_6_2024_2025` signature; the `LONG_SCHOOL_YEAR` assert passed |
| Filter logic logged + justified | PASS | only the `pre_2011_participation_era` filter, recorded with its reason (9,186 rows) |
| Normalization map completeness | PASS | 22/22 demographics and 4/4 subjects, `unmapped_count` 0 |
| `strict=False` casts | PASS | the strict independent rebuild found 0 mismatches, so no non-`TFS` string was silently nulled in 2025 |
| Dedup keys + tie-break | PASS | safety net only; 0 duplicates |
| Year extraction | PASS | filename year, cross-checked against `LONG_SCHOOL_YEAR` |
| §4b masking (5b) | FLAG (MEDIUM) | no mask for the provably impossible active_duty placeholder levels (Fix 1) |
| Quality coverage (5c) | FLAG (MEDIUM) | no partition lower bound from 2022 on, for non-Homeless rows (Fix 2) |

## Required Fixes

### Fix 1: Active Duty achievement levels are source placeholders, served as real zeros
- **Severity**: MEDIUM
- **Issue**: The source publishes no real achievement distribution for its "Active
  Duty" subgroup. On every `active_duty` row from 2022 to 2025 (875 rows: 11 / 12 / 430
  / 422), the beginning, developing and proficient shares are `0` and the distinguished
  share is `"TFS"`. In 2022-2023 all four level counts are also `"0"`, against
  num_tested values of 10-145. Gold serves these placeholders as real zeros, and the
  contract declares `zero_is_real: true`. The refresh added 422 such rows and new prose
  that presents them as published shares ("Only the distinguished share is suppressed,
  on the active_duty rows").

  The key metric is already NULL on these rows, so the Data Explorer headline is
  unaffected. But REST, MCP and Data Talk serve `pct_beginning_learner`,
  `pct_developing_learner` and `pct_proficient_learner` = 0.0 for active-duty students,
  and `num_*_learner` = 0 for 2022-2023. A question like "what share of active-duty
  students scored Developing or Proficient?" gets a grounded answer of 0%, with a
  citation. This is pre-existing (2022-2024 were approved with it), not a regression.
- **Evidence**:
  - 2025 bronze, state Active Duty against its superset Military Connected:
    - L63159 `"ALL","ALL","ALL","ALL","ALL GRADES","Active Duty","English Language Arts","134","TFS","TFS","TFS","TFS","0","0","0","TFS"`
    - L63167 `"ALL","ALL","ALL","ALL","ALL GRADES","Military Connected","English Language Arts","149","TFS","45","66","35","2","30.2","44.3","23.5"`

    Military Connected (149) has 45 + 66 = 111 students at Developing or Proficient.
    At most 149 − 134 = 15 of them are not active duty. So at least 96 of the 134
    active-duty students are Developing or Proficient, a share of 0.716 or more. Gold
    serves 0.0 + 0.0.
  - 2023 bronze L14835:
    `"2022-23","ALL","ALL","ALL","ALL","Active Duty","English Language Arts",145,"0","0","0","0","0","0","0","TFS"`.
    That is 145 tested and 0 at every level, while Military Connected L14843
    (`156,"5","41","70","40"`) bands all 156 of its students.
  - Executed checks:
    - `active_duty` rows with the three shares summing to 0: 2022 11/11, 2023 12/12,
      2024 430/430, 2025 422/422.
    - Among active_duty rows where both groups publish num_tested, 51 of 51 have a
      provable lower bound of at least 1 non-distinguished active-duty student but a
      published share of 0. Of these, 14 are in 2025 (4 state, 10 district).
    - No other subgroup has all three shares at 0 on a state row in 2024-2025.
    - The 23 active_duty rows from 2022-2023 are 23 of the 153 rows from 2022 on whose
      count sum falls below num_tested. The other 130 are the Homeless 2× rows. So
      "some tested students receive no band" (`level_counts_sum_le_num_tested`
      description) has no supporting row.
- **Location**: `main()` in `transform.py`, where no §4b mask step follows
  `null_aggregate_geography`. Contract prose in `_emit_contract_and_readme()`: the
  `pct_*_learner` and `num_*_learner` descriptions, the `demographic` description, and
  the quality-check descriptions of `pcts_published_when_counts_suppressed_2024_on` and
  `level_counts_sum_le_num_tested`.
- **Suggested fix**:
  - Add a §4b mask after concat. For `demographic == 'active_duty'` and
    `year >= 2022`, set the four `num_*_learner` and four `pct_*_learner` columns to
    NULL. The cumulatives are already NULL. Keep `num_tested`, which is plausible
    (134 ≤ 149).
  - Record the mask on the manifest (`masked_values`: count per column, years, reason).
  - Scope `pcts_published_when_counts_suppressed_2024_on` to
    `demographic <> 'active_duty'`.
  - Rewrite the served prose. active_duty rows carry only `num_tested`, because the
    source fills the level counts and shares with placeholder zeros, which are nulled.
    In the `level_counts_sum_le_num_tested` description, say that every undershoot from
    2022 on was an active_duty placeholder row or a Homeless 2× row.
  - Update bronze doc ETL consideration 18 to match.
  - No version bump is needed: values and prose sit outside `schema_hash`. The
    approval hash changes regardless, because of 2025.

### Fix 2: No share-partition check from 2022 on, where shares are most rows' only signal
- **Severity**: MEDIUM
- **Issue**: `pct_levels_partition_2011_2019` stops at 2019. From 2022 only an upper
  bound (`pct_levels_sum_at_most_one_2022_on`) is asserted, because Homeless rows sum
  to ~0.5. Yet every non-Homeless row from 2022 on partitions exactly. In 2024-2025 the
  counts are ≥ 94.6% NULL, so the count/share pairing check (`pct_matches_count_ratio`)
  reaches only 8,413 of 126,862 rows. A share read from the wrong column, or a dropped
  level, would pass every current check on ~93% of the newest rows.
- **Evidence**: executed on gold, `year >= 2022 AND demographic != 'homeless'`, rows with
  all four shares present:

  | year | rows | min sum | max sum | below 0.9975 |
  |---|---|---|---|---|
  | 2022 | 10,464 | 0.999 | 1.002 | 0 |
  | 2023 | 10,135 | 0.999 | 1.002 | 0 |
  | 2024 | 62,124 | 0.999 | 1.002 | 0 |
  | 2025 | 61,573 | 0.999 | 1.002 | 0 |

  Rows where `pct_matches_count_ratio` applies in 2024-2025: 8,413 of 126,862.
- **Location**: the `quality_checks=` list in `_emit_contract_and_readme()`.
- **Suggested fix**: author `pct_levels_partition_2022_on_excl_homeless`:
  `SELECT COUNT(*) FROM {object} WHERE year >= 2022 AND demographic <> 'homeless' AND
  pct_beginning_learner IS NOT NULL AND pct_developing_learner IS NOT NULL AND
  pct_proficient_learner IS NOT NULL AND pct_distinguished_learner IS NOT NULL AND
  ABS(pct_beginning_learner + pct_developing_learner + pct_proficient_learner +
  pct_distinguished_learner - 1.0) > 0.0025`, `mustBe: 0`. Active_duty rows are excluded
  automatically, because their distinguished share is NULL. Keep the existing upper-bound
  check for the Homeless rows.

## Notes

- `schema_hash` `7bce7bd791672ea827cf6fad9e8ffe67b6fe9265854e2d16fc16823bcadbd619`
  (unchanged); version 2.0.0; validation 23 pass / 0 fail / 1 warning; 28 contract
  quality checks pass.
- The two fixes from the 2026-09-03 review appear applied. The Homeless caveat now sits
  in the served column descriptions, and `pct_matches_count_ratio` exists.
  `write_data_dictionary(notes=…)` is still a no-op, so this refresh's edits to
  `notes=` (the active_duty and 2025 Homeless sentences) are not served. The column
  descriptions carry the same facts, so nothing is lost.
- The `_cap_or_above` snap adjusts 1,712 (`dev+`) and 31 (`prof+`) cells in 2025,
  still unrecorded on the manifest. This is the earlier judgment call (Judgment Call 1
  of 2026-09-03), not raised again.
- Bronze doc ETL consideration 18 says the 2025 four-share sum is "2,870 rows over
  100". An exact-decimal recount of the 2025 bronze gives 2,716 (max 100.2). The doc is
  not served, so this is not counted as a fix; correct it alongside Fix 1.
- Derived cumulatives carry float noise (e.g. `0.7509999999999999` for 0.563 + 0.188).
  This is pre-existing, harmless and within every tolerance.
- The source's own suppression is incomplete in places. For example, district 601
  All Students Social Studies publishes num_tested 10 with shares 10 / 40 / 40 / 10,
  which reveals the TFS'd counts 1 / 4 / 4 / 1. Education inherits publisher
  suppression (only immigration has a platform disclosure rule), so this is not a
  finding.
- `scripts/check_contracts.py` fails locally on every contract because of an outdated
  datacontract-cli (apiVersion v3.2.0). This is an environment problem and is not
  counted.
- Scratch scripts are in
  `<scratchpad>/gaa_review/`
  (`full2025.py`, `quirks2025.py`, `extremes.py`, `active_duty.py`, `undershoot.py`,
  `regression.py`, `std_checks.py`, `traces.py`).

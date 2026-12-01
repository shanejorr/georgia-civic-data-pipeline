# Data Review: k12_revenues

**Date**: 2026-10-24
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Refresh review (new year 2025 = school year 2024-25 from `revenues_and_expenditures_2025.csv`; revised 2023-24 file). Gold matches bronze exactly. I rebuilt all 19,926 gold rows from the 15 bronze CSVs without using the transform's code: 0 missing keys, 0 extra keys, 0 `revenue_amount` mismatches, 0 `revenue_per_pupil` mismatches (value or NULL). All 2025 facts named in the brief hold in bronze and in gold. The 2011-2024 gold is **byte-identical** to the pre-refresh snapshot, and its hash equals the approved `topic-status.yaml` baseline (`8bad190a…`). So the revised 2024 file changed nothing in this topic. The contract stays at `version: 1.0.0`, and `schema_hash` is unchanged (`4907a551…`). v1 parity is **N/A**: there is no v1 baseline entry for this post-v1 split topic.

Two Required Fixes, both cheap:
- **MEDIUM:** the served claim that per-pupil equals amount only on RESA rows, and that "Standard-district and state rows carry true per-FTE values", is not pinned by any quality check. The lottery claims got two checks.
- **LOW:** the `limitations` sentence says the RESA verbatim per-pupil rows occur "per year in 2011-2024". In 2013-2014 those rows are NULL.

Two judgment calls from the 2026-09-03 review are still open and are carried forward with 2025 evidence:
- The state row is the exact sum of the 180 standard districts (true again in 2025, to the cent).
- `federal` looks like general-fund-only scope.

## Manifest Verification

### Categorical map table

| column | entries | bronze seen | unmapped | status |
|---|---|---|---|---|
| `revenue_source` | 6 | 6 / 6 (`Federal`, `Local`, `Other`, `State Lottery`, `State Other`, `State QBE`) | 0 | PASS |
| `detail_level` (file split only, not a gold column) | 5 (4 base + synthetic `DOE OTHER (INSTN_NUMBER=ALL)`) | 3 (`State`, `District`, `DOE OTHER (INSTN_NUMBER=ALL)`) | 0 | PASS. `School` and a bare `DOE OTHER` never occur on revenue rows (every bronze revenue row has `INSTN_NUMBER`/`SCHOOL_CODE` = `ALL`; asserted in my rebuild for all 15 files). 2025 adds no new value. |

2c: `gold_values_produced` for `revenue_source` equals the contract `enum` (6 values). 2d: `unmapped_count` = 0 for both columns.

### Full map review: `revenue_source` (every entry)

| bronze `Description` / `DESCRIPTION` | gold | correct? |
|---|---|---|
| `Federal` | `federal` | YES. The scope caveat is Judgment Call 2. |
| `Local` | `local` | YES |
| `Other` | `other` | YES (residual bucket) |
| `State Lottery` | `state_lottery` | YES. 0.0 on every 2011-2024 row (3,117 rows). In 2025 only Cherokee `628` and the state row are nonzero (traced below). |
| `State Other` | `state_other` | YES |
| `State QBE` | `state_qbe` | YES (Quality Basic Education formula) |

### Full map review: `detail_level`

| bronze | gold | correct? |
|---|---|---|
| `State` | `state` | YES. All 6 state revenue rows per year; both IDs `ALL`. |
| `District` | `district` | YES |
| `School` | `school` | YES (never on revenue rows; the hard assert would raise) |
| `DOE OTHER` (real INSTN_NUMBER) | `school` | YES (never on revenue rows) |
| `DOE OTHER (INSTN_NUMBER=ALL)` | `district` | YES. These are the 16 RESA rollups in 2023-2024, 96 rows/year in the manifest `reclassified`. 2025 has no DOE OTHER level, and correctly records no 2025 event. |

2a completeness: all 6 documented revenue labels were seen. The 2025 file's `DETAIL_LVL_DESC` values are `District`/`School`/`State`, as the bronze doc says. 2e Asian/PI conflation: **N/A**, no demographic column (`SKIP: no demographic column`; `NO_NHPI_LABEL_IN_BRONZE`). 2f mutual exclusivity: **N/A**, no demographics.

### Row-count reconciliation

Filtered = the expenditure-family rows, sent to the sibling topic `k12_expenditures`. In every year `filtered == filtered_explicit`.

| year | bronze | filtered | gold | bronze − filtered = gold |
|---|---|---|---|---|
| 2011 | 40,187 | 38,951 | 1,236 | OK |
| 2012 | 38,973 | 37,719 | 1,254 | OK |
| 2013 | 28,541 | 27,269 | 1,272 | OK |
| 2014 | 28,375 | 27,115 | 1,260 | OK |
| 2015 | 28,391 | 27,137 | 1,254 | OK |
| 2016 | 28,538 | 27,236 | 1,302 | OK |
| 2017 | 40,221 | 38,907 | 1,314 | OK |
| 2018 | 28,605 | 27,291 | 1,314 | OK |
| 2019 | 40,757 | 39,413 | 1,344 | OK |
| 2020 | 39,143 | 37,763 | 1,380 | OK |
| 2021 | 39,283 | 37,873 | 1,410 | OK |
| 2022 | 39,350 | 37,928 | 1,422 | OK |
| 2023 | 39,473 | 38,027 | 1,446 | OK |
| 2024 | 39,631 | 38,137 | 1,494 | OK |
| 2025 | 39,163 | 37,939 | 1,224 | OK |

Totals: 538,631 bronze, 518,705 filtered, 19,926 gold. Actual parquet rows = 19,926 = manifest `total_gold` (3b).

The 2025 file has 37,939 expenditure rows and 1,224 revenue rows, matching the bronze doc's 2024-25 `REVENUES/EXPENDITURES` counts. 1,224 = 203 district entities × 6 + 6 state rows. Every 2025 entity has exactly 6 rows (`[(6, 204)]`, 203 districts + the state).

**Regression vs the pre-refresh snapshot (2011-2024):** rows per year and detail level are equal in all 28 year/level cells. A natural-key join finds 0 rows only before, 0 only now, 0 amount diffs and 0 per-pupil diffs. `DataFrame.equals` = True. No 2011-2024 parquet file differs at the byte level. Hash of current gold excluding `year=2025` = `8bad190ad815dc8c5f24c976f6b7a0a79bfba53f32efe12c1cd88374bac33054`. That equals the snapshot hash and the `topic-status.yaml` `approved_gold_sha256`.

## Column Coverage

| bronze column | gold column | status |
|---|---|---|
| `SCHOOL_YEAR` / `LONG_SCHOOL_YEAR` | `year` | MAPPED (spring year; `2024-25` → 2025, cross-checked against the filename) |
| `DISTRICT_CODE` / `SCHOOL_DSTRCT_CD` | `district_code` | MAPPED (`ALL` → NULL, then zfill(3); 7-character charter codes kept) |
| `SCHOOL_CODE` / `INSTN_NUMBER` | `school_code` | MAPPED (always NULL: every revenue row is `ALL`) |
| `DISTRICT_NAME` / `SCHOOL_DSTRCT_NM` | — | CORRECTLY EXCLUDED (dimension attribute) |
| `SCHOOL_NAME` / `INSTN_NAME` | — | CORRECTLY EXCLUDED (dimension attribute) |
| `Revenues/Expenditures` / `REVENUES/EXPENDITURES` | — | CORRECTLY EXCLUDED (the split axis; consumed by the bucket filter, which hard-stops on unknown values) |
| `Description` / `DESCRIPTION` | `revenue_source` | MAPPED |
| `REV_EXP_VALUE` | `revenue_amount` | MAPPED |
| `Dollars per FTE` / `DOLLARS_PER_FTE` | `revenue_per_pupil` | MAPPED |
| `FTE_COUNT` (2012-2014) | — | CORRECTLY EXCLUDED (verified, then dropped; per-FTE reconciliation at run time) |
| `DETAIL_LVL_DESC` | — (file split) | CORRECTLY EXCLUDED as a column; drives `districts`/`states` parquet |
| `GRADES_SERVED_DESC` | — | CORRECTLY EXCLUDED (school metadata; the 2025 `N/A` literal has no gold effect) |
| `#RPT_NAME` | — | CORRECTLY EXCLUDED (constant; hard-checked = `Revenue_and_Expenditures`, true for 2025) |

Every gold column traces to bronze. Era rename maps: the 2025 file has the same 12 column names as 2023-2024, so the `era_1` signature applies (manifest `era: era_1`). `_require_columns` guards every era.

**Contract prose fidelity (2025):** I checked every served statement against the bronze doc and the data:
- `purpose`, `summary`, `year_range` and the example queries now cover 2010-11 through 2024-25.
- `district_code`: "present 2011-2024 only, none in 2025". True: 16 RESA entities in every year 2011-2024, 0 in 2025.
- `revenue_source`: the lottery facts are correct (below).
- `revenue_per_pupil`: "2011-2012 and 2015-2024", "438 rows", "The 2025 file has no RESA rows and no verbatim rows" are all correct.
- `null_meaning` is correct.
- `limitations`: the RESA and charter coverage sentences are correct.
- The quality-check descriptions (15 files, 3,117 lottery rows = 3,321 − 204) are correct.

One contradiction: the `limitations` verbatim-per-pupil sentence (Fix 2).

## Value-Level Spot Checks

Bronze lines are quoted as published (Era 1 columns 3-7 and 9-12 shown). Every gold value was read from `data/gold/education/k12_revenues/`.

**Extreme rows first**

| trace | bronze (file, row) | expected | gold | verdict |
|---|---|---|---|---|
| Global max `revenue_amount` (2025 state QBE) | 2025: `"State","ALL","All Column Values","ALL","All Column Values",…,"K-12 Revenues","State QBE",12424520504.46,7121.70` | state row, NULL keys, values as published | `(2025, None, None, 'state_qbe', 12424520504.46, 7121.7)` | MATCH |
| 2025 min `revenue_amount` (Glynn `663` State Other) | 2025: `"District","663","Glynn County","ALL",…,"State Other",-4004144.52,-315.26` | negative kept (no mask) | `(2025, '663', None, 'state_other', -4004144.52, -315.26)` | MATCH. Implied FTE 12,701, the same as its Local row (110,192,202.86 / 8,675.87), so this is a real per-FTE value. |
| 2025 max `revenue_per_pupil` (Burke `617` Local) | 2025: `"District","617","Burke County","ALL",…,"Local",128902048.16,35549.38` | as published | `(2025, '617', None, 'local', 128902048.16, 35549.38)` | MATCH. Implied FTE 3,626; Burke's State Other row implies the same. |
| 2025 min `revenue_per_pupil` (Zest Prep `7830645` QBE) | 2025: `"District","7830645","State Charter Schools II- Zest Preparatory Academy","ALL",…,"State QBE",-184109.00,-889.42` | charter row; negative kept | `(2025, '7830645', None, 'state_qbe', -184109.0, -889.42)` | MATCH (implied FTE 207, the same as its Local row) |
| Global min `revenue_amount` (2013 DeKalb State Other) | 2013: `"2012-13","644","DeKalb County","ALL","All Column Values","K-12 Revenues","State Other",-48563362.27,-492.75,98555` | FTE_COUNT dropped | `(2013, '644', None, 'state_other', -48563362.27, -492.75)` | MATCH |
| Global max `revenue_per_pupil` (2024 RESA `858` Local, revised file) | 2024: `"DOE OTHER","858","Northeast Georgia RESA","ALL","All Column Values","K-12 Revenues","Local",8450660.99,8450660.99` | DOE OTHER + ALL → district; verbatim kept | `(2024, '858', None, 'local', 8450660.99, 8450660.99)` | MATCH |
| Global min `revenue_per_pupil` (2018 RESA `884` Other) | 2018: `"2017-18","884","Southwest Georgia RESA","ALL","All Column Values","K-12 Revenues","Other",-2420.15,-2420.15` | as published | `(2018, '884', None, 'other', -2420.15, -2420.15)` | MATCH |

**2025 traces requested by the brief**

All six 2025 state rows:

| source | bronze 2025 (`"State","ALL",…`) | gold `(2025, None, None, …)` | verdict |
|---|---|---|---|
| federal | `"Federal",67659619.17,38.78` | `67659619.17, 38.78` | MATCH |
| local | `"Local",12022781788.73,6891.43` | `12022781788.73, 6891.43` | MATCH |
| other | `"Other",15399670.54,8.83` | `15399670.54, 8.83` | MATCH |
| state_lottery | `"State Lottery",115609.07,0.07` | `115609.07, 0.07` | MATCH |
| state_other | `"State Other",506215960.29,290.16` | `506215960.29, 290.16` | MATCH |
| state_qbe | `"State QBE",12424520504.46,7121.70` | `12424520504.46, 7121.7` | MATCH |

- **Cherokee County `628`, a standard district holding the first nonzero lottery row.** Bronze 2025:
  - `"Federal",144573.36,3.36`
  - `"Local",312811039.54,7261.33`
  - `"Other",760349.62,17.65`
  - `"State Lottery",115609.07,2.68`
  - `"State Other",12812696.98,297.42`
  - `"State QBE",283123911.00,6572.20`

  Gold: `(2025,'628',None,'federal',144573.36,3.36)`, `('local',312811039.54,7261.33)`, `('other',760349.62,17.65)`, `('state_lottery',115609.07,2.68)`, `('state_other',12812696.98,297.42)`, `('state_qbe',283123911.0,6572.2)`. MATCH (all 6). Only two 2025 lottery rows are nonzero in gold: `628` (115,609.07 / 2.68) and the state row (115,609.07 / 0.07). District lottery sum = state = 115,609.07.
- **DeKalb `644`, a standard district.** Bronze 2025:
  - `"Federal",0.00,0.00`
  - `"Local",985306936.45,10536.58`
  - `"Other",328331.42,3.51`
  - `"State Lottery",0.00,0.00`
  - `"State Other",32527031.71,347.83`
  - `"State QBE",556223543.00,5948.09`

  The full-row join shows 0 mismatches, so gold matches. MATCH.
- **Charters that still have district rows.** Dubois Integrity Academy `7820617` (bronze `"State QBE",17929814.00,13501.37`; `"State Other",1676722.10,1262.59`) and RISE Prep `7830647` (bronze `"State QBE",7205758.13,22588.58`; `"Local",225831.27,707.94`; implied FTE 319 on both rows). Present in gold with identical values. MATCH.
- **2025 full-year comparison:** 1,224 bronze revenue rows vs 1,224 gold rows. 0 bronze-only, 0 gold-only, 0 amount mismatches, 0 per-pupil mismatches. `school_code` is never populated. Files are `districts.parquet` and `states.parquet` only.
- **2025 per-pupil is a true per-FTE value on every row.** Implied FTE (amount / per-pupil) is constant across an entity's sources: max spread 1.0029 across all 204 entities, and the state's 5 nonzero sources imply 1,744,017-1,744,704 FTE. 0 rows have per-pupil = amount and amount ≠ 0. No negative or NULL per-pupil artifacts.

**Ordinary traces, one per era** (all MATCH in the full rebuild)
- Era 4 (2011) Cherokee `628`: bronze `"2010-11","628","Cherokee County","ALL",…,"Federal",10577268.83,272.78` … `"State QBE",146352395,3774.3` → gold `(2011,'628',None,'federal',10577268.83,272.78)` … `('state_qbe',146352395.0,3774.3)`.
- Era 3 (2013) RESA `888`: bronze `"2012-13","888","Okefenokee RESA","ALL","All Column Values","K-12 Revenues","Local",444007.62,,` (per-FTE and FTE_COUNT empty) → gold `(2013,'888',None,'local',444007.62,None)`.
- Era 2 (2019) Cherokee `628`: bronze `"2018-19","628",…,"State QBE",211978581,4940.88` → gold `(2019,'628',None,'state_qbe',211978581.0,4940.88)`.
- Era 1 (2024, DOE OTHER routed): RESA `858`, traced above. Era 1 (2025): `628`, `644`, `7820617`, `7830647`, traced above.

**4c Sentinel year attribution:** N/A. The only year-bearing literals in `transform.py` and the shared module are in docstrings, comments and quality-check SQL. `year` comes from the single `SCHOOL_YEAR`/`LONG_SCHOOL_YEAR` value per file, cross-checked against the filename (2025 file: `['2024-25']`).

**4d Aggregate reconciliation (bronze-published state rows):**
- Σ all district rows / state for 2025: federal 1.0024, local 1.0010, other 1.0075, state_lottery 1.0000, state_other 1.0151, state_qbe 1.0105. That matches the bronze doc ("between 1.00 and 1.02 for every revenue source").
- Exact identity: `max |state − Σ standard districts|` = $0.00 in every source, every year 2014-2025 (2011-2013: state = Σ all districts). See Judgment Call 1.
- No swaps or garbling. The state rows are published, not derived by the transform, so there is no `.mean()` concern.

**4e Dedup tie-break:** N/A. Each file is one year with no overlap, and the manifest has no `duplicate_rows_deduped` events.

**4f Suppression:** N/A. There are no markers in any year: my rebuild cast `REV_EXP_VALUE` strictly with no error, and per-FTE has 0 non-numeric non-empty values. The only NULLs are the 192 RESA per-pupil cells in 2013-2014, empty in bronze.

## Validation Cross-Read

- `_validation.json`: `passed: true`, 22 pass / 0 fail / 0 warning. `contract_parquet_schema`, `contract_quality_sql`, `grain_uniqueness` and `foreign_keys` all pass (`district_code -> districts: all 254 keys resolve`; `school_code -> schools: no populated keys`). `geography_nulling` and `disclosure_control` each appear twice in the check list (a validator listing quirk, not a topic issue).
- Freshness: transform mtime 2026-10-25T01:06:51Z and shared module 01:07:34Z, both before manifest `generated_at` 01:18:11Z; validation 01:22:24Z. FRESH. `read_loss`: 0 events. `scripts/check_bronze_freshness.py education gosa revenues_and_expenditures`: `PASS: all 15 bronze file checksums match; no unanalyzed files`.
- `schema_hash`: `4907a5512e84783b27496f5662c5871fde2c355be3931669f43f0d5d7355371c`, the same as the pre-refresh contract. `version: 1.0.0` unchanged.
- **Contract diff vs the pre-refresh contract.** Changed:
  - prose: `purpose`, `limitations`, and the `district_code` / `revenue_source` / `revenue_per_pupil` descriptions
  - publisher rename to GOEWS: `source`, `source_url`, tag
  - `summary` year
  - derived fields: `year_range`, `available_years` (+2025), `example_queries` (2025), `value_coverage` (3,117 → 3,321 rows per value)
  - quality checks: "14" → "15 bronze files" in descriptions; `state_lottery_amount_always_zero` renamed to `state_lottery_zero_through_2024` and scoped to `year <= 2024`; new `state_lottery_2025_nonzero_only_cherokee_and_state`

  No column, type, enum, grain or FK change. The old check name is not referenced anywhere in the repo.
- **5b §4b masking audit:** no `_null_*` helpers and no masks (`masked_values` absent). `strict=False` in `_to_float_expr` is defensive only, and both never-NULL invariants (`revenue_amount_never_null`, `revenue_per_pupil_null_only_in_2013_2014`) would catch a future marker. PASS.
- **5c §15b coverage:** the 8 authored checks cover state completeness, 6 sources per entity, NULL windows, `school_code` NULL, and both lottery facts, and all hold on 2025. Missing: the served per-pupil verbatim-artifact scope claim (Fix 1). The exact state-row identity is still unpinned (Judgment Call 1).
- **5d v1 parity:** output verbatim: `DIFFERS from v1 / v1: None / now: 671a8d436704244a3cccc829d4e534a9146e3d126d8273ef0b34b701a402c1b2`. **Verdict: N/A, no v1 baseline.** `docs/rebuild/v1-baseline.yaml` has no `education/gosa/k12_revenues` key: the topic came from the 2026-07 §2a split, and v1 only knows the retired combined `education/gosa/revenues_and_expenditures` (`b464f247…`, a differently shaped table). The "DIFFERS" is the missing key, not a data change. The meaningful anchor is the approved baseline: 2011-2024 hashes exactly to `8bad190a…`. The new whole-topic hash `671a8d43…` differs only by the added `year=2025`; `/approve-topic` must re-baseline it.

## Cross-Era Consistency

- **Overlap years:** none (one school year per file).
- **2024 → 2025 (inside Era 1):**
  - State series: local 1.07×, QBE 1.10×, state_other 0.94×, federal 0.59×, other 0.57×, lottery 0 → 0.12M (known).
  - Per-entity total revenue for the 203 entities present in both years: 0.78× to 1.64×, median 1.08×. The three >1.5× entities are young charters ramping up (`7830640`, `7820619`, `7830641`). No scale or column-swap signature.
- **Coverage break (documented in served `limitations`):** district entities drop 248 → 203.
  - The 16 RESAs (850-888) have no 2025 district rows. They appear in 2025 bronze only as 374 school-level expenditure rows.
  - 29 of 2024's 52 charter entities have no 2025 revenue rows. Breakdown: 12 `state_charter` + 17 `commission_charter`. 26 of them appear in 2025 only at School detail (expenditures). 3 are absent from the 2025 file entirely: `7820121` Utopian Academy for the Arts, `7820212` Cherokee Charter Academy, `7830310` Fulton Leadership Academy.
  - Standard districts: 180 in both years, the same set.
- **3d YoY continuity (all adjacent pairs):** no >10× jump at state level. The 2011 → 2012 federal 0.14× was known and approved. Federal shows a 1.50× rise in 2024 (76.5M → 114.8M) and 0.59× in 2025 (67.7M). That is close to the one-year-spike-then-revert pattern, but:
  - 2024 is unchanged, approved, bronze-faithful gold, and the publisher's revised file has identical values.
  - The spike is spread across many districts, not one entity. Examples: Liberty `689` 8.06M → 14.95M → 5.17M; DeKalb `644` 0 → 6.15M → 0; Meriwether `699` 0 → 4.12M → 0.
  - It fits one-time federal flows through this ledger. Speculative; the data is faithful. Not a fix.
  - Local and QBE move 0.95-1.12× every year.
- **3c cross-year NULL sweep:** no column is ≥95% NULL in any year. The only NULLs are `revenue_per_pupil` 2013 (96) and 2014 (96). All 192 are RESA rows (16 entities × 6 per year).
- **Verbatim per-pupil artifact:** 438 nonzero rows. By year: 36, 36, —, —, 36, 35, 35, 36, 35, 36, 39, 40, 37, 37 (2011-2024; none in 2013-2014), and 0 in 2025. Every one is a RESA code 850-888; 0 are outside, and 0 are on state rows.

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| Silent column drops | PASS | `_require_columns` per era; 2025 has the identical 12-column Era 1 schema |
| Era routing | PASS | 2025 → `era_1` by signature (manifest); DOE OTHER split finds 0 rows in 2025 and records nothing |
| Filter logic logged and justified | PASS | Bucket filter recorded every year; 2025 drops exactly the 37,939 expenditure rows |
| Normalization map completeness | PASS | 6/6 revenue labels; no new 2025 value |
| `strict=False` casts | PASS | Defensive; 0 cast-induced NULLs in 15 files; guarded by the never-NULL checks |
| Dedup keys and tie-break | PASS | Collision guard runs before dedup; dedup removes 0 rows |
| Year extraction | PASS | `2024-25` → 2025, cross-checked against the filename |
| School-row hard assert | PASS | 0 school-detail revenue rows in 2025 |
| §4b masking (5b) | N/A | No masks; none needed (signed currency) |
| Served per-pupil scope claim unpinned (5c) | MEDIUM | Fix 1 |
| `limitations` verbatim-row year scope | LOW | Fix 2 |

## Required Fixes

### Fix 1: Pin the served "per-pupil = amount only on RESA rows" claim with a quality check
- **Severity**: MEDIUM
- **Issue**: The served text makes a load-bearing claim about which `revenue_per_pupil` values can be trusted:
  - `revenue_per_pupil` description: "all 438 nonzero verbatim rows across 2011-2024 are exactly those RESAs … The 2025 file has no RESA rows and no verbatim rows. Standard-district and state rows carry true per-FTE values."
  - `limitations`: "exactly the 16 RESA rollups … none in 2025".

  No quality check enforces it. This refresh pinned the two analogous lottery claims with checks, but not this one. The artifact's footprint is demonstrably unstable in this source. In the 2025 file's expenditure rows, the bronze doc records per-FTE = amount moving onto "65 entities with a grade span, e.g. Cass High School, Lovejoy Middle School", after covering "every nonzero `School` row" in 2023-24. A future file that does the same to revenue rows of standard districts would make the served "true per-FTE values" claim false while every current check still passes. That is a §15b un-authored invariant.
- **Evidence**:
  - Executed DuckDB check over current gold: `SELECT COUNT(*) FROM t WHERE revenue_amount <> 0 AND revenue_per_pupil = revenue_amount AND (district_code IS NULL OR length(district_code) <> 3 OR district_code NOT BETWEEN '850' AND '888')` → `(0,)`.
  - Verbatim rows by year: `[(2011, 36), (2012, 36), (2015, 36), (2016, 35), (2017, 35), (2018, 36), (2019, 35), (2020, 36), (2021, 39), (2022, 40), (2023, 37), (2024, 37)]`. All are RESAs; 2025 has 0.
  - The 2025 implied-FTE spread across sources is ≤ 1.0029 for all 204 entities.
- **Location**: `_quality_checks()` in `src/etl/education/gosa/k12_revenues/transform.py`.
- **Suggested fix**: Add a check, e.g. `revenue_per_pupil_verbatim_only_on_resa_rows` (dimension `consistency`): `SELECT COUNT(*) FROM {object} WHERE revenue_amount <> 0 AND revenue_per_pupil = revenue_amount AND (district_code IS NULL OR length(district_code) <> 3 OR district_code NOT BETWEEN '850' AND '888')`, `mustBe: 0`. Description: the served prose relies on it; a violation means the source moved the artifact onto standard-district or state rows, and the prose must be re-analyzed. Re-run the transform. Currently 0 violations, so gold is unchanged.

### Fix 2: `limitations` says the RESA verbatim per-pupil rows occur "per year in 2011-2024"; in 2013-2014 they are NULL
- **Severity**: LOW
- **Issue**: The served `limitations` sentence reads: "a few dozen district rows per year in 2011-2024 publish it equal to revenue_amount verbatim (exactly the 16 RESA rollups…)". This refresh added the explicit "2011-2024" range. In 2013 and 2014 no row is verbatim: the same 96 RESA rows per year have a NULL per-pupil. The column's own description already says this correctly ("in 2011-2012 and 2015-2024; in 2013-2014 those same 96 RESA rows per year are the NULL revenue_per_pupil rows"), so the two served texts disagree.

  I rate it LOW rather than the default MEDIUM for prose contradictions, because the affected gold cells are NULL: no consumer can read a wrong number from them. The prior review rated the identical defect LOW in the column description.
- **Evidence**:
  - Bronze doc, Era 3 sample: `| 2012-13 | 888 | Okefenokee RESA | ALL | All Column Values | K-12 Revenues | State Other | 510618.0 | null | null |`
  - Bronze 2013 file: `"2012-13","888","Okefenokee RESA","ALL","All Column Values","K-12 Revenues","Local",444007.62,,`
  - Gold verbatim rows by year has no 2013 or 2014 entry, and NULL per-pupil rows are `[(2013, True, 96, 16), (2014, True, 96, 16)]` (all RESA).
- **Location**: `_emit_contract()` → `limitations` in `src/etl/education/gosa/k12_revenues/transform.py`.
- **Suggested fix**: Replace "a few dozen district rows per year in 2011-2024" with "a few dozen district rows per year in 2011-2012 and 2015-2024 (in 2013-2014 the same RESA rows are NULL instead)". Re-run the transform. This is prose only: no version bump, no gold change.

## NEEDS_JUDGMENT

### Judgment Call 1: The state row is exactly the sum of the 180 standard districts; charters and RESAs are excluded (carried forward from 2026-09-03; holds again in 2025)
- **Severity if confirmed**: MEDIUM
- **Suspicion**: The served `limitations` still says only that state rows "do not always equal the sum of district values within a source". The precise rule:
  - 2011-2013: state = Σ all district rows.
  - 2014-2025: state = Σ 3-digit non-RESA districts, to the cent, in every source.

  In 2025 that leaves out $129.9M of charter QBE (plus $12.1M local and $7.6M state_other) from the 23 charters that do have rows. Meanwhile the state per-pupil denominator includes FTE beyond those districts. A consumer asking for statewide revenue "including charter schools" is handed a total that excludes them.
- **Evidence available**:
  - `max |state − Σ standard districts|` = 0.0 in every year 2014-2025.
  - 2025 state − Σall: federal −159,206.95; local −12,080,542.89; other −114,905.75; state_other −7,628,732.30; state_qbe −129,856,150.57; lottery 0.00.
  - Implied state FTE 2025 = 1,744,599 vs Σ standard 1,702,193 (ratio 1.0249). Adding the 23 charters' 9,214 gives 1.0194, so the denominator still counts about 33K FTE of entities with no 2025 district row (consistent with the 29 charters, which include the virtual academies). 2024 ratios were 1.026 and 1.005.
- **Why uncertain**: Gold is faithful to bronze, so this is a source-semantics caveat. The bronze doc does not describe how the state row is composed. The previous review raised this and the contract has not adopted it, so it may already have been considered and declined.
- **Location**: `_emit_contract()` `limitations` (optionally `_quality_checks()`) in `transform.py`.
- **If confirmed, suggested fix**: State the rule in `limitations`: "from 2014 the state row is the sum of the 180 standard districts only; charters and RESAs are excluded from the state amount, and the state per-pupil denominator includes their FTE; sum district rows for a total that includes charters". Optionally pin `state_row_equals_standard_district_sum_2014_onward` with a $1 tolerance.

### Judgment Call 2: `federal`, and the "total revenue" wording, look like general-fund scope (carried forward; 2025 evidence added)
- **Severity if confirmed**: MEDIUM
- **Suspicion**: The contract says "summing revenue_amount over the 6 sources gives the entity's total revenue" and gives `federal` no qualifier. Statewide federal is $67.7M in 2025 ($38.78/FTE), about 0.3% of the 6-source total of $25.0B. Georgia districts receive federal K-12 funds on the order of billions (Title I, IDEA, nutrition), normally booked outside the general fund. The sibling ledger is consistent with general-fund-only scope: state `school_food_services` is $18M and `debt_services` $8M in 2024 (`k12_expenditures`), both far below plausible all-funds totals.
- **Evidence available**:
  - 2025 bronze state row: `"Federal",67659619.17,38.78`.
  - DeKalb 2025: `"Federal",0.00,0.00`.
  - Cherokee federal over time: 10,577,268.83 (2011) → 1,093,330.39 (2019) → 144,573.36 (2025).
  - State federal by year (M): 398.2, 54.1, 53.1, 43.5, 52.2, 50.0, 42.7, 54.8, 50.9, 51.5, 48.8, 51.1, 76.5, 114.8, 67.7.
- **Why uncertain**: Bronze has no fund-scope metadata. Confirming needs the GOEWS/GaDOE report definition, which is external and not verified here. This was raised before and not adopted.
- **Location**: `_emit_contract()` `description`, the `revenue_source` description, and `limitations` in `transform.py`.
- **If confirmed, suggested fix**: Add a scope caveat: the 6-source sum is the revenue reported in this ledger (apparently general-fund), not an entity's revenue from all funds; `federal` is only the federal share that reaches this ledger.

## Notes

- **Charter count imprecision in unserved text.** The served `limitations` sentence on the 29 charters is accurate. The transform docstring, the unused `notes=` (the emitter ignores `notes`), and bronze-doc 2024-25 item 3 ("All 52 single-school charters … still appear at School detail") blur two different sets:
  - Of 2024's 52 charter entities: 23 keep district rows, 26 appear only at School detail, and 3 (`7820121`, `7820212`, `7830310`) are absent from the 2025 file. For those 3, "their school-level expenditure rows are in k12_expenditures" is false.
  - The 2025 file has 3 new charter codes at School detail only (`7820620` Discovery Regional High School, `7830648` Excelsior Village Academies, `7830649` Rocky Creek Charter Academy). That is why the 2025 file still has 52 seven-character codes.

  This does not affect gold or served prose. Worth tightening when those files are next edited. The sibling `k12_expenditures` contract should state the 3 absent charters correctly.
- **Not a topic issue (per the brief):** `scripts/check_contracts.py` fails locally on every contract because the installed datacontract-cli predates apiVersion v3.2.0.
- **Validation:** 22/22 pass. `schema_hash` `4907a551…` unchanged. Contract `version` 1.0.0 unchanged. Whole-topic gold hash is now `671a8d43…`, which needs re-baselining via `/approve-topic` after review. 2011-2024 still hashes to the approved `8bad190a…`.
- **2025 negatives:** 6 revenue rows, all preserved and implied-FTE-consistent. Examples: Glynn `663` State Other −4,004,144.52; Zest Prep `7830645` State QBE −184,109.00; Wilkinson County `758` Other −138,605.12. They are within the historical range (2013 minimum −48.6M).
- **Scratch scripts** (independent rebuild, regression diff, checks) are in `<scratchpad>/k12rev_review/`.

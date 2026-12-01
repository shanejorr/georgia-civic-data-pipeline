# Data Review: hope_eligible_graduates

**Date**: 2026-10-24
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The 2025 refresh is accurate. An independent rebuild of all 2025 gold rows from the raw bronze CSV
(660 rows, with the three parent-coded charters re-keyed by hand) matches the transform's 661 gold
rows exactly: same keys, same values, 0 mismatches. The 63 pre-refresh parquet files for 2004-2024
are byte-identical to the snapshot taken before the refresh, and that snapshot hashes to the
approved baseline (`c16658d2…`). So the earlier years did not move at all. v1 parity **DIFFERS**,
and the difference is fully explained: the v1 hash already differed at approval (commit `38f21e24`
renamed the count columns), and the only change since approval is the three new 2025 files. One
Required Fix, prose only (MEDIUM). The served `purpose` says the state rate fell to "~38% (2007+)".
The data and the bronze doc show it has climbed to about 50% since 2021 (2025: 50.05%).

## Manifest Verification

### Categorical map table

| Column | Entries | Bronze values seen | Unmapped | Status |
|---|---|---|---|---|
| `detail_level` | 3 | `DISTRICT`, `SCHOOL`, `STATE` | 0 | PASS (not a gold column; dropped by `export_to_parquet`) |

This is the only recoded categorical. `_transform_era1` (2023-2025) recodes it with
`replace_strict`, which raises on an unknown label. Every other era derives the level from the
`ALL` sentinels.

### Full map review (every entry, quoted from the 2025 file)

| Bronze key | Gold value | Correct? |
|---|---|---|
| `STATE` | `state` | YES. Line 661: `"HOPE Eligible","2024-25","STATE","ALL","All Systems","ALL","All Schools","124881","62509","50.05"`, the statewide rollup. |
| `DISTRICT` | `district` | YES. Line 3: `"HOPE Eligible","2024-25","DISTRICT","601","Appling County","ALL","All Schools","242","99","40.91"`, a district with the school code set to `ALL`. |
| `SCHOOL` | `school` | YES. Line 2: `"HOPE Eligible","2024-25","SCHOOL","601","Appling County","0103","Appling County High School","242","99","40.91"`, one named school. |

- **2a Completeness**: PASS. The bronze doc's Era 1 table lists `DETAIL_LVL_DESC` as `DISTRICT`,
  `SCHOOL`, `STATE` ("3 distinct, all three years; no new label in 2025"). That is exactly
  `bronze_values_seen`. The 2025 file has 1 STATE + 193 DISTRICT + 466 SCHOOL rows (measured).
- **2b Correctness**: PASS. All 3 entries are semantically right (table above).
- **2c Contract cross-check**: N/A by design. `detail_level` is implicit in the gold file name
  (`schools` / `districts` / `states.parquet`), and the contract correctly has no such column.
- **2d Unmapped**: PASS. `unmapped_count: 0`.

### 2e Asian / Pacific Islander conflation (Risk 1)

Snippet output, verbatim: `SKIP: no demographic column`. **N/A.** No era publishes any demographic
breakdown. The bronze doc says "There are no demographic breakdowns, test scores, or subject-level
splits". The 2025 file has the same 10 columns as 2023-2024.

### 2f Demographic mutual exclusivity (Risk 6)

**N/A.** There is no `demographic` column.

### Row-count reconciliation

Manifest: `total_bronze` 13,092, `total_gold` 13,432, `total_filtered_explicit` 11,
`years_processed` 22. The actual parquet row count is **13,432, a MATCH** (Step 3b).

| Year | Bronze | Filtered (explicit) | Reclassified | Gold | Assessment |
|---|---|---|---|---|---|
| 2004 | 348 | 9 | 0 | 513 | Unchanged from approved gold (byte-identical): 1 junk footer + 8 trailing-`x` sub-tallies merged; 174 districts derived |
| 2005-2007 | 528 / 528 / 544 | 0 | 0 | same | 1:1, unchanged |
| 2008 | 382 | 2 | 4 | 556 | Unchanged: 1 orphan + 1 Westside merge; 4 fold rows; 179 districts + 1 state derived |
| 2009-2024 | 580 … 667 | 0 | 0 | same | 1:1 every year, unchanged |
| **2025** | **660** | **0** | **3 + 2** | **661** | 660 − 2 parent DISTRICT rows (782, 783) + 3 per-charter DISTRICT rows (7820108, 7830103, 7830210) = 661. Gold split: 466 schools + 194 districts (193 − 2 + 3) + 1 state. |

The 2025 change of +1 row is entirely the re-keying. Both manifest `reclassified` events are
present and accurate:
- `2025, count 3`: "charter SCHOOL rows keyed under parent district code 782/783 re-keyed to their
  7-digit charter district code (782/0108 -> 7820108, 783/0103 -> 7830103, 783/0210 -> 7830210) …"
- `2025, count 2`: "parent DISTRICT rows 782, 783 (each verified equal to the sum of its re-keyed
  charter schools) replaced by 3 per-charter DISTRICT rows carrying each school's published figures"

The arithmetic closes: 12,771 pre-refresh gold rows + 661 rows for 2025 = 13,432. All 22 expected
years are present, and the contract has `year_gaps: []`.

## Column Coverage

| Bronze column (Era 1, 2025) | Gold column | Status |
|---|---|---|
| `#RPT_NAME` (constant `HOPE Eligible`) | — | CORRECTLY EXCLUDED (report label) |
| `LONG_SCHOOL_YEAR` (`2024-25`) | — | CORRECTLY EXCLUDED; checked against the filename year (2025) before it is dropped |
| `DETAIL_LVL_DESC` | (gold file split) | MAPPED to `detail_level`, then dropped at export by the education convention |
| `SCHOOL_DISTRCT_CD` | `district_code` | MAPPED (`ALL` → NULL, zfill(3), 7-digit codes kept, 782/783 school rows re-keyed) |
| `SCHOOL_DSTRCT_NM` | — | CORRECTLY EXCLUDED (dimension attribute) |
| `INSTN_NUMBER` | `school_code` | MAPPED (`ALL` → NULL, zfill(4); all 466 2025 school codes are already 4 digits) |
| `INSTN_NAME` | — | CORRECTLY EXCLUDED (dimension attribute) |
| `NUMBER_OF_GRADUATES` | `num_graduates` | MAPPED (Int64, `TFS` → NULL) |
| `HOPE_ELIGIBLE` | `num_hope_eligible` | MAPPED (Int64, `TFS` → NULL) |
| `HOPE_ELIGIBLE_PCT` | `hope_eligible_rate` | MAPPED (÷100 to the 0-1 scale, `TFS` → NULL) |

No gold column is fabricated. The earlier eras' column handling is unchanged, and their gold is
byte-identical to the approved files.

**Contract prose fidelity.** One contradiction: see Fix 1, the "~38% (2007+)" claim in `purpose`.
Everything else checked agrees with the bronze doc: the 2004-2025 coverage and 22 files; `TFS` in
`num_graduates` "only in 2009 and 2021-2025" (bronze doc: `TFS` in 2009, 2021, 2022 plus 22/21/22
cells in 2023/2024/2025); the 0-1 scale; no demographic column; and the new `district_code` text on
the 2025 re-key and the 799 flip.

## Value-Level Spot Checks

### 2025 full-file independent rebuild (all 661 rows)

I wrote my own script (scratchpad `hope_2025_trace.py`, independent of `transform.py`). It reads
the raw CSV with `infer_schema_length=0`, applies `ALL` → NULL, zfill, `TFS` → NULL and pct/100,
and re-keys the 782/783 school rows to parent + school code. It drops the two parent DISTRICT rows
and copies each re-keyed school row as a DISTRICT row. Output, verbatim:

```
expected gold rows 661
gold 2025 rows 661 {'schools': 466, 'districts': 194, 'states': 1}
keys in expected not in gold 0 []
keys in gold not in expected 0 []
joined 661 value mismatches 0 []
gold dup keys 0
gold null counts {'g': 22, 'e': 58, 'r': 58}
```

The bronze `TFS` counts are 22 / 58 / 58, with 0 other non-numeric cells. So the gold NULLs equal
the bronze `TFS` cells exactly, and the `strict=False` casts nulled nothing else. **MATCH.**

### Charter re-keying (the known 2025 issue, checked independently)

Bronze lines 614-615 and 628-630:

```
614:"SCHOOL","782","State Charter Schools","0108","Mountain Education Center School","334","57","17.07"
615:"DISTRICT","782","State Charter Schools","ALL","All Schools","334","57","17.07"
628:"SCHOOL","783","State Charter Schools II","0103","CCAT High School","27","16","59.26"
629:"SCHOOL","783","State Charter Schools II","0210","Pataula Charter Academy","38","28","73.68"
630:"DISTRICT","783","State Charter Schools II","ALL","All Schools","65","44","67.69"
```

- **Parent rows equal their schools.** 782 = 334/57 = its one school. 783 = 65/44 = 27 + 38 /
  16 + 28. So dropping the parent rows loses no one.
- **Gold rows:** `7820108/0108` and `7820108/NULL` = 334 / 57 / 0.1707; `7830103/0103` and
  `7830103/NULL` = 27 / 16 / 0.5926; `7830210/0210` and `7830210/NULL` = 38 / 28 / 0.7368.
  Each per-charter district row carries its school's published rate, not the parent's 0.6769.
  **MATCH.**
- **No double count.** Sum of the 2025 gold district rows = 124,877 graduates / 62,458 eligible.
  That is identical to the sum of the 193 bronze DISTRICT rows (124,877 / 62,458). School sums are
  unchanged too (124,813 / 62,384 in both). Gold has no `782` or `783` row in any year (0 rows),
  and the 2025 file has no pre-existing 7820108 / 7830103 / 7830210 row the re-key could collide
  with.
- **Same entities.** The other 2025 GOEWS files key all three schools under the 7-digit code. I
  grepped bronze, and every match is 7-digit: attendance (1 row each), 4-year graduation rate (17
  each), HS completers (54 each), ACT (4/5/5) and SAT highest (3 each), all as
  `"7820108","State Charter Schools- Mountain Education Center School","0108"`,
  `"7830103","State Charter Schools II- Statesboro STEAM Academy","0103"` and
  `"7830210","State Charter Schools II- Pataula Charter Academy","0210"`. The 2024 HOPE file keys
  them the same way (lines 615-630, e.g. `"SCHOOL","7820108",…,"0108","Mountain Education High
  School","319","62","19.44"`).
- **The series continues.** 7820108 graduates 2020-2025: 253, 375, 433, 518, 319, 334.
  7830103: 22, 21, 16, 19, 18, 27. 7830210: 33, 40, 42, 43, 39, 38. These are plausible, with no
  break at 2025.
- **Dimension keys.** `7820108`, `7830103`, `7830210` are in the districts dimension, and
  `(7820108,0108)`, `(7830103,0103)`, `(7830210,0210)` are in the schools dimension (all
  `active = true`, NCES ids present). All 2025 gold district and school keys resolve (0 missing).
  The validator's FK check also passes (204 district keys, 625 school keys).
- **Manifest** records the re-keying (both events quoted above).

### State schools (799), left as published (verified)

Bronze lines 653-656: `"SCHOOL","799",…,"1893",…,"TFS","TFS","TFS"`;
`"SCHOOL","799",…,"1894","Georgia Academy for the Blind","15","TFS","TFS"`;
`"SCHOOL","799",…,"1895",…,"TFS","TFS","TFS"`; `"DISTRICT","799",…,"ALL","All Schools","28","TFS","TFS"`.
Gold: `799/NULL` 28 / NULL / NULL; `799/1893` NULL×3; `799/1894` 15 / NULL / NULL; `799/1895`
NULL×3. **MATCH.** The 2025 file has no 799xxxx rows, so the 799 district row double counts no one.
Across all years, no state school is keyed under both 799 and 799xxxx in the same year (0 cases).
The flip pattern (e.g. 2024: `799/1893, 799/1895, 7991894/1894`; 2025: all three under 799)
matches ETL note 21.

### 4a Extreme-row traces

| Metric | Row | Bronze (2025 file) | Gold | Verdict |
|---|---|---|---|---|
| `num_graduates` 2025 max = **global max** | state | line 661 `…"STATE","ALL",…,"124881","62509","50.05"` | 124,881 / 62,509 / 0.5005 | MATCH |
| `num_hope_eligible` 2025 max = **global max** | state | same line | 62,509 | MATCH |
| `num_graduates` 2025 min | 645/0292 | line 191 `"SCHOOL","645","Dodge County","0292","DAC (Dodge County Achievement Center)","12","TFS","TFS"` | 12 / NULL / NULL | MATCH (partial suppression) |
| `num_hope_eligible` 2025 min | 667/0189 | line 291 `…"0189","Phoenix High School","282","10","3.55"` | 282 / 10 / 0.0355 | MATCH |
| `hope_eligible_rate` 2025 min | 631/0378 | line 111 `…"0378","Perry Career Academy - …","582","16","2.75"` | 582 / 16 / 0.0275 | MATCH (÷100) |
| `hope_eligible_rate` 2025 max | 644/0407 | line 173 `…"0407","Dekalb Early College Academy","69","67","97.1"` | 69 / 67 / 0.971 | MATCH |
| `hope_eligible_rate` global max | 2006 625/0499 | `('625:499', 'Savannah Arts Academy', '113', '113', '100')` | 113 / 113 / 1.0 | MATCH |
| `num_hope_eligible` / rate global min | 2007 676/0300 | `('676:300', 'Houston County Career and Technology Center', '56', '0', '0')` | 56 / 0 / 0.0 | MATCH (real zero) |
| `num_graduates` global min | 2008 678/0193 | `('678', '0193', 'REGIONAL EVENING SCHOOL', '0', '0', None)` | 0 / 0 / NULL | MATCH (blank pct on 0 graduates) |

The 2025 maximum rate deviation, |rate − eligible/graduates|, is 5.0e-05 (2-decimal bronze
rounding).

### 4b Ordinary traces (one entity per era)

| Era | Year | Bronze | Gold | Verdict |
|---|---|---|---|---|
| 7 | 2004 | `('601:2050', 'Appling County High School', '138', '72', '52.2')`; state `ALL:ALL … 68163, 42233, 62.0` | school 138 / 72 / 0.522; derived district 138 / 72 / 0.5217; state 68,163 / 42,233 / 0.62 | MATCH |
| 7 | 2005 | `('601:2050', …, '151', '90', '59.6')`, `('601:ALL', …, '151', '90', '59.6')` | 151 / 90 / 0.596 (both levels) | MATCH |
| 3 | 2010 | `('601:103', 'Appling County High School', '199', '68', '34.2')` | 601/0103: 199 / 68 / 0.342 | MATCH |
| 4 | 2008 | `('601', '103', 'APPLING COUNTY HIGH SCHOOL', '62', '145', '42.758620689655174')` (eligible before graduates) | 145 / 62 / 0.427586 | MATCH (no column swap) |
| 2 | 2009 / 2016 / 2022 | `('0103','202','66','32.67')` / `('103','231','112','48.48')` / `('0103','220','87','39.55')` | 202/66/0.3267 · 231/112/0.4848 · 220/87/0.3955 | MATCH (unpadded 2016 code zero-padded) |
| 1 | 2024 / 2025 | 748/0195 `('335','170','50.75')` / `('349','179','51.29')` | 335/170/0.5075 · 349/179/0.5129 | MATCH |

The pre-refresh years are also byte-identical to the approved gold (see Cross-Era Consistency), so
the approved review's earlier traces still hold.

### 4c Sentinel year attribution (Risk 3)

**N/A.** The only year-bearing parsing is `extract_year_from_filename` plus the
`LONG_SCHOOL_YEAR` check. 2025's single value is `2024-25`, which parses to 2025 and equals the
filename year. Row strings carry no other year.

### 4d Aggregate-row reconciliation (Risk 4)

The 2025 aggregates come from bronze, except the three per-charter district rows. Those are copies
of one school row each, with nothing summed or averaged; the `seven_digit_districts_mirror_their_single_school`
check pins them. Feasibility screen on all 194 2025 district rows:
- 160 equal the sum of their school rows exactly on both counts.
- The other 34 all have at least one suppressed school cell; 0 differ with every school published.
- 0 districts are below their largest school, and 0 are below their visible school sum.
- Where one school's graduate count is suppressed, the gap is always ≤ 9. Examples: 612 168 vs 159;
  774 153 vs 144; 666 73 vs 68; 669 2104 vs 2096. That matches the `TFS` rule of graduates ≤ 9.
- State vs. district sums: 124,877 / 124,881 = 0.99997 (graduates) and 62,458 / 62,509 = 0.99918
  (eligible), inside the documented 0.9979-1.0000 band.

No `.mean()` on a percentage anywhere.

### 4e Dedup tie-break (Risk 5)

**N/A.** Each file covers exactly one year, and there are no overlap years. Gold has 0 duplicate
keys in 2025, and `grain_uniqueness` passes.

### 4f Suppression semantics

`TFS` is the only marker in 2025. 2025 has no blank cells: 0 null and 0 empty-string cells in every
column, measured. Full suppression, line 653 `"1893",…,"TFS","TFS","TFS"`, becomes NULL / NULL /
NULL. Partial suppression, line 654 `"1894",…,"15","TFS","TFS"`, becomes 15 / NULL / NULL. The
co-null structure holds: 22 rows with all three suppressed and 36 with only eligible + pct
suppressed. No row has suppressed graduates with a published eligible count, and
`suppression_nulls_graduates_last` passes.

## Validation Cross-Read

- `_validation.json`: `passed: true`, 24 pass / 0 fail / 0 warning. `contract_parquet_schema` (66
  files), `contract_quality_sql` (13 checks), `grain_uniqueness`, `foreign_keys` (204 district / 625
  school keys) and `null_rate_spikes` all pass.
- Freshness: the transform's mtime (03:05:08Z) is before the manifest (03:06:00Z), which is before
  validation (03:06:59Z), so the artifacts are fresh. `read_loss`: 0 events.
  `scripts/check_bronze_freshness.py`: "PASS: all 22 bronze file checksums match; no unanalyzed
  files". The 2025 sha256 `99014fe8…` matches the bronze doc.
- `schema_hash` is `09bef34719e284141e0b1b30494b268f25cc91bf4d8295935c38624d7e371346`, the same as
  the pre-refresh contract. Adding a year is not a schema change, so `version: 1.0.0` stays correct.
- **§4b masking audit**: no `_null_*` helpers and no `masked_values` section. This holds: in 2025,
  eligible ≤ graduates (0 violations), the rate deviation is ≤ 5e-05, and there are no negatives.
- **§15b coverage judgment**: adequate. The refresh adds two checks that pin exactly the new
  behavior. `seven_digit_districts_mirror_their_single_school` holds on 150 7-digit district-years
  (137 + 13, measured 150), and `no_rows_keyed_under_charter_parent_codes` finds 0 rows. Together
  they would catch a regressed or half-applied re-key: an orphan school row, a missing per-charter
  district row, or a surviving 782/783 row. The authored counts in the check descriptions are
  right: 4,095 district-years (measured 4,095), 22 years, and "from bronze in 21 years".
- **v1 parity**, output verbatim:

```
DIFFERS from v1
  v1:  e56203637f6e1fd66a820b7bad5d29f228c5f191df0745e0e355ec7ba9794cb1
  now: c846311c99d44dd0710da8c046a97a0c6204c96b39deddbef3e8cf1491de07a6
```

  Explained. The approved baseline in `topic-status.yaml` is `c16658d2…`, and the pre-refresh
  snapshot hashes to exactly `c16658d2…` (computed with `approve_topic._hash_paths`). v1 → approved:
  commit `38f21e24` ("standardize dataset & column names") renamed `graduate_count` →
  `num_graduates` and `hope_eligible_count` → `num_hope_eligible`, as the approved review explained.
  Approved → now: only the 3 new `year=2025` files were added; the 63 older files are byte-identical.

## Cross-Era Consistency

- **Regression, 2004-2024 against the pre-refresh snapshot**: 63 of 63 parquet files are
  byte-identical, and the only new files are `year=2025/{districts,schools,states}.parquet`. The
  frame comparison of 2004-2024 is `True`, with 12,771 rows in both. The re-key is a no-op for 2023
  and 2024, as designed.
- **State series**: 2024 → 2025 graduates 119,530 → 124,881 (×1.045) and eligible 59,349 →
  62,509 (×1.053), rate 0.4965 → 0.5005. That is in line with every adjacent pair 2008-2024
  (graduates ×0.98-1.12). There is no >10x jump and no 1.5-2x level shift that reverts. The only
  break is the documented 2006 → 2007 drop in eligibility (eligible ×0.648).
- **Cross-year NULL sweep (Risk 2)**, output verbatim: `no flags`. No column is ~100% NULL in one
  year. The 2025 NULL shares are 3.3% (graduates) and 8.8% (eligible, rate), in line with 2023-2024.
- **Entity churn 2024 → 2025** (with the re-key applied): new schools are 631/0383, 734/0202,
  7820620/0620, 799/1894 (the state-school flip) and 891/0104; 9 schools dropped. This matches the
  bronze doc's list. Every 2025 school has its district row, and every district row has at least one
  school, in all 22 years.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | Era 1 drops only `#RPT_NAME`, `LONG_SCHOOL_YEAR` and the two name columns. Era detection requires all 8 signature columns. |
| Era routing | PASS | 2025 is routed to `era_1_2023_2025_detail_lvl_desc` (manifest `files_processed`). |
| Filter logic logged and justified | PASS | No 2025 filter. The 2 dropped parent rows are recorded as `reclassified`, are verified equal to their schools, and are replaced. |
| `_rekey_parent_coded_charters` correctness | PASS | It runs after zfill (so the code is parent + 4-digit school) and after the casts. `fill_null(False)` keeps the state row. It raises on an unreconciled parent row, on a collision with an existing 7-digit row, and on a non-7-digit result. It is limited to 782/783, so 799 is untouched. |
| Normalization map completeness | PASS | 3 of 3 `DETAIL_LVL_DESC` labels, via `replace_strict`. |
| `strict=False` casts | PASS | In 2025, gold NULLs equal the bronze `TFS` counts exactly (22 / 58 / 58), and 0 other non-numeric cells exist. |
| Dedup keys and tie-break | PASS / N/A | No duplicates. The collision guard runs before dedup. |
| Year extraction | PASS | Filename year 2025 equals the end of `LONG_SCHOOL_YEAR` `2024-25` (asserted). |
| §4b masks (Step 5b) | N/A | None needed (see Validation Cross-Read). |
| Served prose | MEDIUM | The `purpose` "~38% (2007+)" claim (Fix 1). |

## Required Fixes

### Fix 1: Served `purpose` says the post-2007 state rate is "~38%"; it is ~50% since 2021
- **Severity**: MEDIUM
- **Issue**: The contract `purpose`, which is served to REST, MCP `describe_dataset` and Data Talk,
  says: "state-level percent eligible drops from ~62% (2006) to ~38% (2007+)". That presents ~38%
  as the level for the whole 2007-2025 era. It was right for 2007-2010 but not since. With 2025
  added, a grounded answer could say "about 38% since 2007" when the latest figure is 50%. This is
  a prose problem only; no data is wrong.
- **Evidence**: The bronze doc, ETL consideration 13: "drops to ≈ 38% in 2007 and stays in the
  37–50% range through 2025 (2025 state: 50.05%)". Gold state `hope_eligible_rate`: 2007 0.381,
  2010 0.382, 2014 0.4611, 2020 0.4721, 2021 0.5019, 2022 0.4976, 2023 0.4981, 2024 0.4965,
  2025 0.5005.
- **Location**: `_emit_contract_and_readme`, the `description=` kwarg (emitted as `purpose`). The
  same "~38%% (2007+)" wording is in the first `notes=` entry (not served) and the module
  docstring's series-break bullet. Fix those too so they agree.
- **Suggested fix**: Replace with wording like "state-level percent eligible drops from ~62%
  (2004-2006) to ~38% in 2007; it has since risen to about 50% (2021-2025)". Keep "Treat 2004-2006
  and 2007-2025 as separate eras". This is prose outside `schema_hash`, so there is no version bump.
  Re-run the transform; the gold should come out byte-identical.

## Notes

- **schema_hash**: `09bef34719e284141e0b1b30494b268f25cc91bf4d8295935c38624d7e371346` (unchanged).
  Validation: 24 pass / 0 fail / 0 warning; 13 contract quality checks.
- **Out of scope, for the parent session (dimension build, not this topic).** The rebuilt schools
  dimension carries three keys that this topic's gold never uses: `(782, 0108)` "Mountain Education
  Center Scho…", `(783, 0103)` "Ccat High School" and `(783, 0210)` "Pataula Charter Academy". All
  three are `active = false` with no NCES id. They duplicate `(7820108, 0108)`, `(7830103, 0103)`
  and `(7830210, 0210)`, which are active. They were picked up from this 2025 bronze file. The
  districts dimension also lists `782` "State Charter Schools" and `783` "State Charter Schools II"
  (`active = false`). The FK check is unaffected, and no gold row is keyed 782/783. Note that the
  bronze doc's ETL note 20 names only the first two school keys; the dimension has all three.
- **Optional prose improvements (not contradictions, pre-existing):**
  - The `num_hope_eligible` description's real-zero example is Renaissance Academy 2008, which is
    excluded from gold. A real zero that users can find is 2007 `676/0300` (56 graduates / 0
    eligible).
  - The `num_hope_eligible` and `hope_eligible_rate` descriptions say "see the suppression note".
    But `write_data_dictionary` ignores `notes=` ("unused since the gold README was retired"), so
    no suppression note is served. The 2025 re-key note is in `notes=` too, but the served
    `district_code` description already covers it.
- **Bronze doc staleness (pre-existing, not served):** the Gold Schema Classification still names
  the gold columns `graduate_count` / `hope_eligible_count` / `hope_eligible_pct` (scale 0-100) /
  `instn_number`. Gold uses `num_graduates` / `num_hope_eligible` / `hope_eligible_rate` (0-1) /
  `school_code`, and the contract is right.
- **Optional quality check:** "every school row has a district row in the same year" holds in all
  22 years (measured 0 orphans). The new 7-digit mirror check already covers this for charters.
- The stated environment problem (`scripts/check_contracts.py` vs apiVersion v3.2.0) was not run
  and is not flagged.

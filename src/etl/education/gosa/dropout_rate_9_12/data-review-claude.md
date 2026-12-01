# Data Review: dropout_rate_9_12

**Date**: 2026-10-25
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Refresh review (new `dropout_rate_9_12_2025.csv`, school year 2024-25 -> gold year 2025; revised `dropout_rate_9_12_2024.csv`). Gold data is correct: an independent cell-by-cell rebuild of all 15 bronze files matches gold exactly (153,952 rows, 0 bronze-only, 0 gold-only, 0 count or rate mismatches; 2025: 10,318 of 10,318), every 2011-2024 partition is byte-identical to the pre-refresh snapshot, and current gold minus `year=2025` hashes to exactly the approved baseline `48d5e943...`. v1 parity DIFFERS, fully explained: the earlier `dropout_count` -> `num_dropouts` rename (already captured in the approved baseline) plus the new `year=2025` partitions. Two contract-only fixes: the served `null_meaning` says every NULL is a cell below n=10, which the bronze doc refutes for the new 2025 state `native_american` row (MEDIUM), and the reworded race-partition check no longer catches a missing state race row in any year (LOW). No gold value needs to change.

## Manifest Verification

### Categorical map table

| column | entries | bronze seen | unmapped | status |
|---|---|---|---|---|
| demographic | 15 (effective slice of shared `DEMOGRAPHIC_ALIASES`) | 15 (across all years; 14 in 2025) | 0 | PASS — gold values == contract enum (15) |
| detail_level | 3 | 3 | 0 | PASS — drives the file split, dropped at export |

**2a Completeness.** The structure doc lists 15 `LABEL_LVL_1_DESC` values; the manifest's `bronze_values_seen` holds exactly those 15. The 2025 file, read directly, has 14 labels at 737 rows each, with `9-12 Drop Outs -Limited English Proficient` absent. This matches the structure doc ("The 2024 set minus `9-12 Drop Outs -Limited English Proficient` (each 737 rows). No label is new in 2025"). `DETAIL_LVL_DESC` in 2025: `District` 3,234, `School` 7,070, `State` 14, which is the doc's full set and its exact counts. Gold has 14 distinct demographics in 2020, 2021, 2022 and 2025 and 15 in every other year; `english_learners` has 0 rows in those four years.

**2b Correctness — every map entry:**

| bronze (upper-cased, prefix stripped) | gold | correct? |
|---|---|---|
| `ALL STUDENTS` | `all` | YES — the unfiltered total |
| `ASIAN/PACIFIC ISLANDER` | `asian_pacific_islander` | YES — explicit combined label; §5b math test below |
| `BLACK` | `black` | YES |
| `HISPANIC` | `hispanic` | YES |
| `WHITE` | `white` | YES |
| `MULTI-RACIAL` | `multiracial` | YES |
| `AMERICAN INDIAN/ALASKAN` | `native_american` | YES |
| `MALE` | `male` | YES |
| `FEMALE` | `female` | YES |
| `ECONOMICALLY DISADVANTAGED` | `economically_disadvantaged` | YES. 2025 state 10,358 at 2.5% vs not-disadvantaged 3,771 at 2.0%; direction plausible, not flipped |
| `NOT ECONOMICALLY DISADVANTAGED` | `not_economically_disadvantaged` | YES |
| `STUDENTS WITH DISABILITY` | `students_with_disabilities` | YES. 2025 state 2,753 at 3.4% vs without 11,376 at 2.2%; not flipped |
| `STUDENTS WITHOUT DISABILITY` | `students_without_disabilities` | YES |
| `LIMITED ENGLISH PROFICIENT` | `english_learners` | YES (absent in 2025) |
| `MIGRANT` | `migrant` | YES |
| detail `State` / `District` / `School` | `state` / `district` / `school` | YES |

**2c Contract cross-check.** `gold_values_produced` (15) == the contract `demographic` enum (15). PASS.
**2d Unmapped.** `unmapped_count` = 0 for both columns. PASS.

**2e Asian / Pacific Islander (Risk 1).** PASS — the combined label is published explicitly. NHPI grep of the structure doc finds only the `Asian/Pacific Islander` label lines. Math test, executed for every year:

```
num_dropouts: year=2011 total=19139 race_sum=19139 ratio=1.0000 -> CONFLATED; n_buckets=6 null_buckets=[]
... (2012-2023 all ratio=1.0000)
num_dropouts: year=2024 total=16616 race_sum=16616 ratio=1.0000 -> CONFLATED; n_buckets=6 null_buckets=[]
num_dropouts: year=2025 total=14129 race_sum=14084 ratio=0.9968 -> CONFLATED; n_buckets=6 null_buckets=['native_american']
```

"CONFLATED" here is the positive evidence for the combined convention that gold already uses (`asian_pacific_islander`). 2025 is 45 short only because the state `native_american` cell is suppressed.

**2f Mutual exclusivity (Risk 6).** PASS — single convention. Gold has no `asian` and no `pacific_islander` rows.

### Row-count reconciliation

| year | bronze | filtered | gold | factor |
|---|---|---|---|---|
| 2011-2024 | 9,885 … 11,130 (unchanged from the pre-refresh manifest) | 0 | = bronze | 1.0 |
| 2025 | 10,318 | 0 | 10,318 | 1.0 |
| **total** | **153,952** | **0** | **153,952** | 1.0 |

The 2025 rows break down as 505 schools × 14 + 231 districts × 14 + 14 state rows, which matches the structure doc. The parquet row sum is 153,952, equal to the manifest's `total_gold` (3b). Reclassified rows: only 2022 (28 rows, `school_labeled_aggregate_to_district`, unchanged); none in 2025. No `read_loss`, `masked_values` or filtered events.

## Column Coverage

| bronze column | gold column | status |
|---|---|---|
| `LONG_SCHOOL_YEAR` | `year` | MAPPED (`2024-25` -> 2025, cross-checked against the filename) |
| `SCHOOL_DSTRCT_CD` | `district_code` | MAPPED (`ALL` -> NULL; zfill(3); 7-digit charters kept) |
| `INSTN_NUMBER` | `school_code` | MAPPED (`ALL` -> NULL; zfill(4)) |
| `LABEL_LVL_1_DESC` | `demographic` | MAPPED (prefix stripped, shared alias map) |
| `PROGRAM_TOTAL` | `num_dropouts` | MAPPED (structure doc's classification still says `dropout_count`; renamed 2026-06-24, a stale doc line) |
| `PROGRAM_PERCENT` | `dropout_rate` | MAPPED (/100 to the 0-1 `proportion` scale) |
| `DETAIL_LVL_DESC` | (`detail_level`, dropped at export) | CORRECTLY EXCLUDED — drives the file split and geography nulling |
| `#RPT_NAME` | — | CORRECTLY EXCLUDED — constant `9-12 Dropouts` in 2025 (guarded) |
| `SCHOOL_DSTRCT_NM`, `INSTN_NAME` | — | CORRECTLY EXCLUDED — dimension attributes |
| `GRADES_SERVED_DESC` | — | CORRECTLY EXCLUDED — metadata, and the only column that differs in the revised 2024 file |

No gold column lacks a bronze source.

**Contract prose fidelity (contradictions only).** I checked year range, suppression markers, scale, the race convention, the English-learner gap and the charter gaps; all agree with the structure doc except one claim, the `null_meaning` (Fix 1).

## Value-Level Spot Checks

Every trace below rests on one executed check: a full rebuild of each year's bronze, keyed on (level, district, school, demographic) and compared to gold. Every year 2011-2025 gave `bronze-only: 0 gold-only: 0` and `count mismatches: 0 rate mismatches: 0`; 2025 had 10,318 matched rows. The quoted rows are the evidence for each verdict.

**4a Extreme rows, 2025 (new year)**

| metric / extreme | bronze line (2025 file) | expected | gold | verdict |
|---|---|---|---|---|
| `num_dropouts` max (2025 + state) | L10306 `"State","ALL",…,"9-12 Drop Outs -ALL Students","14129","2.4"` | district/school NULL, all, 14129, 0.024 | `2025 null null all 14129 0.024` | MATCH |
| `num_dropouts` min (10; 143 rows) | L623 `"District","615","Bryan County","ALL",…,"-Female","10",".6"` | 615 / NULL / female / 10 / 0.006 | `2025 615 null female 10 0.006` | MATCH (`.6` with no leading zero parses correctly) |
| `num_dropouts` min (another) | L1290 `"District","627","Chattooga County","ALL",…,"-ALL Students","10","1.2"` | 627 / all / 10 / 0.012 | `2025 627 null all 10 0.012` | MATCH |
| `dropout_rate` max (0.455) | L10281 `"School","891","Department of Juvenile Justice","4199","Millegeville ITU",…,"-Black","10","45.5"` | 891 / 4199 / black / 10 / 0.455 | `2025 891 4199 black 10 0.455` | MATCH (plausible for a juvenile-justice facility) |
| `dropout_rate` min (0.002) | L3540 `"District","658","Forsyth County","ALL",…,"-Not Economically Disadvantaged","36",".2"` | 658 / not_econ / 36 / 0.002 | `2025 658 null not_economically_disadvantaged 36 0.002` | MATCH |

**Global extremes (unchanged, approved years).** Max count: 2017 state `all` 21,500. Max rate: 2012 625/0209 `black` 0.936. Min rate: 2012 706 `economically_disadvantaged` 0.002, tied with the 2025 Forsyth row. These partitions are byte-identical to the snapshot, and the full rebuild matched them.

**4b Ordinary entity, 2025 (Era 1).** Benjamin E. Mays HS (761/0182), all 14 rows. Bronze L8360-8373: `ALL Students 45 3`, `American Indian/Alaskan TFS TFS`, `Black 38 2.8`, `Economically Disadvantaged 45 3`, `Female 17 2.3`, `Male 28 3.8`, `Students With Disability 10 4.1`, `Students Without Disability 35 2.8`, and the rest `TFS`. Gold: `all 45 0.03`, `black 38 0.028`, `economically_disadvantaged 45 0.03`, `female 17 0.023`, `students_with_disabilities 10 0.041`, `students_without_disabilities 35 0.028`, with `native_american`, `asian_pacific_islander`, `white` and `not_economically_disadvantaged` NULL. MATCH.

**Ordinary entity, Era 2 (2011).** Brantley County HS (613/1050). Bronze L6922 `…,"9-12 Drop Outs -ALL Students",46,4.7` -> gold `all 46 0.047`. Bronze L3152 `…,"9-12 Drop Outs -Multi-Racial",,` -> gold `multiracial null null`. MATCH.

**2025 specifics from the refresh brief:**
- **State AI/AN suppressed.** Bronze L10307 `"State","ALL",…,"9-12 Drop Outs -American Indian/Alaskan","TFS","TFS"` -> gold `2025 null null native_american null null`. MATCH, and correctly NOT imputed. Across all years and levels, a suppressed cell recoverable from a published pair or race partition comes out at 10 or more only once: this row (recovered 45). Every recoverable suppressed gender, economic and disability cell, 601 of them in 2025, is below 10, so in every other case suppression follows the n<10 rule. Sibling `dropout_rate_7_12_2025.csv` also has the state row `"7-12 Drop Outs -American Indian/Alaskan","TFS","TFS"`.
- **7820620 school-only.** Bronze has 14 rows for `7820620`, all `School`, and 0 `District` rows (e.g. L9284 `"School","7820620",…,"0620","Discovery Regional High School",…,"-ALL Students","22","9.6"`). Gold has 14 school rows (`all 22 0.096`) and no district rows. Gold's school-only districts per year: `2018 ['7820618']`, `2025 ['7820620']`, exactly as documented. Not synthesized. PASS.
- **No 782/783 parent codes.** Gold rows with `district_code` in (782, 783): 0. The transform hard-stops on them. PASS.
- **LEP absent in 2025.** 0 `english_learners` rows in 2025. PASS.

**4c Sentinel year attribution (Risk 3).** N/A. Year comes from the file's single `LONG_SCHOOL_YEAR` (`2024-25` -> 2025) and is hard-checked against the filename year. Year literals in transform.py appear only in docstrings, prose and quality SQL.

**4d Aggregate feasibility (Risk 4; aggregates come from bronze).** District row vs its school rows, every year:
- `d_lt_school_max` = 0 every year, and in 2025.
- `d_lt_school_sum` = 0.
- `d_supp_school_pub` (district suppressed while a child school row is published) = 0.
- Where a district's school rows are fully published, the district count equals the school sum (2025: 301 of 301).

State vs sum of districts, 2025: `all` 14,129 vs 13,778 (ratio 0.975, 124 suppressed district cells); 2024 was 0.981 and 2023 0.984. Consistent suppression shortfall, never above 1. Race partition: where all six buckets are published, sum ≠ `all` in 0 of 17 entities; the published sum exceeds `all` in 0 entities. PASS.

**4e Dedup tie-break (Risk 5).** N/A. One school year per file, no overlap years, and grain uniqueness passes.

**4f Suppression semantics.** Each marker type traced to NULL:
- `TFS` (2025): L10307 and L8361 -> NULL in both metrics.
- Blank (2011): L3152 -> NULL.

Gold 2025 NULL count is 7,906, equal to the bronze `TFS` count of 7,906 (School 5,375, District 2,530, State 1, per the structure doc). Co-suppression holds (contract check passes).

## Validation Cross-Read

- `_validation.json`: `passed: true`, 24 pass / 0 fail / 0 warning. `contract_parquet_schema` (45 files), `contract_quality_sql` (13 checks), `grain_uniqueness` and `foreign_keys` (district 242, school 625, demographic 15 keys; all resolve, including `7820620` and `7820620/0620`) all pass.
- Freshness: transform mtime 04:16:27Z < manifest 04:19:04Z <= validation 04:21:10Z. FRESH. `check_bronze_freshness.py`: `PASS: all 15 bronze file checksums match; no unanalyzed files`.
- `schema_hash` `c579db0c0fb89ce1b3438bfe3381aa7ed0de2af6f694e1cd84aedf59c3122c16` is unchanged from the pre-refresh contract, and `version` stays 1.0.0. That is correct: no schema change, and prose and quality checks sit outside the hash.
- **§4b masking audit.** No `_null_*` helpers in transform.py, and the manifest has no `masked_values` section. 2025 values are within domain (count min 10, max 14,129; rate 0.002-0.455). PASS.
- **§15b coverage.** Co-suppression, the n>=10 threshold, state-row publication, the three binary-pair partitions (still exact in 2025: 8,282+5,847, 10,358+3,771, 2,753+11,376, each = 14,129), the race partition and the LEP gap are all authored. The two checks re-scoped for 2025 are judged below.
  - `state_rows_published_except_2025_native_american`: honest and correct. It exempts exactly one (year, demographic) pair, so any other suppressed state row still fails (mutation: a NULLed 2024 state `black` row -> 1).
  - `state_race_partition_sums_to_all` + `state_race_published_sum_within_all`: the descriptions accurately say what the SQL does, and the `within_all` check is a sound addition (mutation: 2025 state `white` +100 -> 1). However, the exact check now skips any year with fewer than six non-NULL state race rows, instead of pinning 2025. A deleted (not NULLed) state race row in any year now passes all three checks; the old query caught it. The transform docstring's claim that the race-partition check "pin[s] this single exception" is therefore inaccurate. See Fix 2.
- **v1 parity**, verbatim:

```
DIFFERS from v1
  v1:  30c9a3ba52b3130ee7501dd05c3d8213985abf234776bd0b08dc3e61b25268a8
  now: efd1205c403fe3c4a8d8c2b2109ba929b474a6ea3e2a5615035b03986395f52c
```

  **Explained.** The pre-refresh review already traced the v1 -> `48d5e943…` difference to the 2026-06-24 `dropout_count` -> `num_dropouts` rename (values identical). This refresh adds only the three `year=2025` partitions. Executed: `pre-refresh snapshot hash: 48d5e943d5bbf4fd4408a69c5d7f9dab4dd9297e72d2dd803537f1599c7f342e` and `current gold minus year=2025 hash: 48d5e943d5bbf4fd4408a69c5d7f9dab4dd9297e72d2dd803537f1599c7f342e`, which equals `approved_gold_sha256` in `topic-status.yaml`.

## Cross-Era Consistency

- **Regression vs pre-refresh snapshot.** `cmp` of all 42 partitions for 2011-2024 (states, districts and schools for each year) against the snapshot: 0 differences. The revised 2024 bronze (only `GRADES_SERVED_DESC` changed) yields byte-identical 2024 gold, and its full rebuild matches 11,130 of 11,130 rows.
- **Era boundary.** 2025 is detected as `era_1` (manifest `files_processed`), with the same 11 columns as 2023-2024 and the `#RPT_NAME` guard passing.
- **Continuity (3d).** State `all` count and rate: 2023 18,872 / 0.032 -> 2024 16,616 / 0.028 -> 2025 14,129 / 0.024. A steady decline, no >10x jump and no one-year revert. Implied 2025 denominator 14,129 / 0.024 ≈ 589k, in line with 2024's ≈ 593k. Mean published count 86.4 (2024) -> 82.5 (2025).
- **NULL sweep (3c).** `OK num_dropouts: max null share 0.7662 ([2025])` and the same for `dropout_rate`. No era-localized all-NULL column. School-row suppression runs 63.8% (2012) to 76.0% (2025), consistent with the contract's "~64-76%".

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| Silent column drops | PASS | `_require_columns` guards all 7 required bronze columns; full rebuild found no NULLed-by-rename column |
| Era routing | PASS | 2025 -> `era_1`; `#RPT_NAME` constant guard |
| Filter logic | PASS | No filters (0 filtered rows in every year) |
| Normalization map completeness | PASS | The 14 labels of 2025 are a subset of the 15 mapped; unmapped = 0 |
| `strict=False` casts | PASS | Gold NULLs in 2025 (7,906) equal the bronze `TFS` count exactly, so no other non-numeric residue was silently nulled |
| Dedup keys + tie-break | PASS | No duplicates; collision guard and grain check pass |
| Year extraction | PASS | `LONG_SCHOOL_YEAR` with a filename cross-check |
| New `_check_charter_district_rows` | PASS | Log-only for school-only districts; hard stop on 782/783; does not alter data |
| §4b masks (5b) | PASS | None needed, none present |
| Served `null_meaning` prose | MEDIUM | Fix 1 |
| Race-partition check scope | LOW | Fix 2 |

## Required Fixes

### Fix 1: `null_meaning` says every NULL is a below-n=10 cell; the 2025 state native_american row is not
- **Severity**: MEDIUM
- **Issue**: Both metrics' served `null_meaning` reads "Suppressed by GOSA (cell below the n=10 reporting threshold; …)". The new 2025 state `native_american` row is NULL, but its count is not below 10: the published race buckets fall 45 short of the total. MCP `describe_dataset`, query results, the REST schema and the Data Talk Excel About sheet all serve this `null_meaning`. A grounded answer to "how many American Indian students dropped out statewide in 2024-25?" would say "fewer than 10", which is wrong. The limitations and the `num_dropouts` description say the row is suppressed but not that the n<10 reading fails for it. The transform's `notes=[]` carry the 14,084/14,129 detail, but `write_data_dictionary` ignores `notes` (metadata.py: "Accepted for backward compatibility; unused"), so none of it is served.
- **Evidence**: Bronze doc: "A gap of 45 is above the n=10 cell threshold, so the suppression is not the usual count < 10 rule (cause not documented in the file; possibly a denominator rule)." Bronze L10307 `"9-12 Drop Outs -American Indian/Alaskan","TFS","TFS"`; state `all` 14,129 vs race sum 14,084. Executed scan: across all years and levels, the only suppressed cell recoverable as ≥ 10 is `2025 state null null all=14129 recovered=45`.
- **Location**: `_emit_contract_and_readme()` in transform.py: the `null_meaning` of `num_dropouts` and of `dropout_rate`, plus the `limitations` sentence "The 2025 state native_american row is suppressed too…".
- **Suggested fix**: Add the exception to both `null_meaning` strings, e.g. "…TFS literals in 2021-2025). One exception: the 2025 state native_american row is TFS although the published race buckets imply 45 dropouts (14,129 total − 14,084), so it was withheld by a rule the source does not document." Add the same clause to the `limitations` sentence. Keep the cell NULL (no imputation). Re-run the transform. This is contract prose only, outside `schema_hash`; gold is unchanged.

### Fix 2: Pin the 2025 exception in `state_race_partition_sums_to_all` instead of skipping any year with a missing race bucket
- **Severity**: LOW
- **Issue**: The re-scoped exact check runs only for years with exactly six non-NULL state race rows. A state race row that goes missing (deleted, not NULLed) in any year 2011-2024 now passes every check, which weakens an invariant the approved contract enforced. The transform docstring says "The state-row and race-partition quality checks pin this single exception", but only the state-row check does.
- **Evidence**: Mutation tests against gold in DuckDB with the current contract queries:
  - `2024 state black row deleted {'rows_published_except_2025_native_': 0, 'race_partition_sums_to_all': 0, 'race_published_sum_within_all': 0}`
  - Same for `2025 state hispanic row deleted` and `2024 state native_american deleted`.
  - The pre-refresh query on the same mutation: `old query (2011-2024 data): 1`.
  - A pinned alternative (`HAVING year <> 2025 AND SUM(race) <> MAX(all)`): `1` on the mutation, `0` on real gold.
- **Location**: `_emit_contract_and_readme()` in transform.py, quality check `state_race_partition_sums_to_all`.
- **Suggested fix**: Replace the `COUNT(CASE WHEN demographic IN (…) AND num_dropouts IS NOT NULL THEN 1 END) = 6 AND` condition with `year <> 2025 AND`. That requires the exact sum in every year except 2025, while 2025 stays covered by `state_race_published_sum_within_all`. Update the description to say 2025 is the single pinned exception. Re-run the transform; it is contract-only and gold is unchanged.

## NEEDS_JUDGMENT

### Judgment Call 1: "special population" mutual-exclusivity phrasing (carried forward, unchanged by the refresh)
- **Severity if confirmed**: LOW
- **Suspicion**: The `demographic` description still ends "subgroups are mutually exclusive only within their own category (race, gender, economic, special population)". The demographics dimension puts `english_learners` in `esol`, `migrant` in `migrant_status` and the disability pair in `sped`, which are three separate, overlapping categories.
- **Evidence available**: Dimension rows: `english_learners esol`, `migrant migrant_status`, `students_with_disabilities sped`, `students_without_disabilities sped`.
- **Why uncertain**: Prose only. It was raised in the pre-refresh review and the topic was approved as is.
- **Location**: `_emit_contract_and_readme()`, `demographic.description`.
- **If confirmed, suggested fix**: Name the dimension's categories, and state that EL and migrant are standalone flags that overlap other subgroups. Contract re-emit only.

### Judgment Call 2: `dropout_rate` denominator not specified (carried forward)
- **Severity if confirmed**: LOW
- **Suspicion**: The description says "the subgroup's grade 9-12 enrollment". The implied denominator (2025: 14,129 / 0.024 ≈ 589k; 2024 ≈ 593k) is larger than fall 9-12 enrollment snapshots, which suggests a cumulative enrollment count.
- **Evidence available**: The pre-refresh review compared 2024's implied 593k with `enrollment_by_grade` 9-12 counts of 550k (fall) and 538k (spring). 2025 continues the pattern.
- **Why uncertain**: GOEWS's methodology is not in bronze, and the published values are exactly what the source reports.
- **Location**: `_emit_contract_and_readme()`, `dropout_rate.description`.
- **If confirmed, suggested fix**: State the cumulative denominator, and warn against recomputing the rate from `enrollment_by_grade`. Contract only.

## Notes

- `schema_hash` `c579db0c0fb89ce1b3438bfe3381aa7ed0de2af6f694e1cd84aedf59c3122c16`; `version` 1.0.0; validation 24 pass / 0 fail / 0 warning; 13 contract quality checks.
- `scripts/check_contracts.py` was not run: the local datacontract-cli is too old for apiVersion v3.2.0 (a known environment issue affecting every contract), and it is not counted against this topic.
- The structure doc's Gold Schema Classification still says `dropout_count` and "0–100 scale" for the metrics. This is stale advisory text (gold is `num_dropouts` on the 0-1 scale) and was noted before; it is not a served-contract contradiction.
- Served `value_coverage` reflects 2025 correctly: `native_american` `last_year: 2024`, because no 2025 native_american row is published at any level; `english_learners` `last_year: 2024` with `missing_years` 2020-2022. Recommended-query pins therefore never offer 2025 for either.
- The contract `tags` entry changed from `gosa` to `governor's office of education and workforce strategy`, derived from the updated `SOURCE_NAME`. Not a data issue.
- Fixes 1 and 2 are contract-only; neither changes gold bytes, so the approved baseline for 2011-2024 stays intact. The new 2025 partitions will need `/approve-topic` to re-capture the hash.
- Risk hypotheses: 1 PASS (combined label; ratio 1.0000 in 2011-2024, 2025 short only by the suppressed cell); 2 PASS (no era-localized NULL column); 3 N/A (year from `LONG_SCHOOL_YEAR`, filename cross-checked); 4 PASS (0 feasibility violations, 2025 included); 5 N/A (no overlap years); 6 PASS (single convention); 7 PASS (all 18 map entries semantically verified).
- Scratch scripts used (not part of the repo): `<scratchpad>/dr912/`.

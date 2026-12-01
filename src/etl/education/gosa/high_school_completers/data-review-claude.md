# Data Review: high_school_completers

**Date**: 2026-10-25
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Refresh review for the new 2024-25 file (`high_school_completers_2025.csv`, GOEWS). Gold is
**value-exact against bronze for 2025**: an independent re-derivation of all 35,370 rows from
the raw CSV (own reader, own maps) matched gold on every key and both metrics with 0
mismatches, and the 42 earlier parquet files (2011-2024) are **byte-identical** to the
pre-refresh snapshot, whose hash equals the approved baseline `e99d74cd…`. Contract
`version` 1.1.0 and `schema_hash` `eaad9877…` are unchanged; the source/source_url move to
GOEWS is the intended shared change. The pass-through of missing district rows (10 of 13
single-school charters plus 799 and 891 in 2025) is the right call, and no row is keyed under
782/783 in any year. One LOW fix: the contract's limitation names the missing district rows
but not the consequence that a sum over district rows undercounts the state (2025 general
education diplomas: 123,865 summed vs 125,516 state). v1 parity: **DIFFERS**, fully explained
(v1's `completer_count` → `num_completers` rename, already explained at the 2026-06-12
re-approval, plus the three new 2025 parquet files).

## Manifest Verification

### Categorical map summary

| column | entries | bronze values seen | gold values produced | unmapped | contract enum match | status |
|---|---:|---:|---:|---:|---|---|
| `demographic` | 9 | 9 | 9 | 0 | yes (9) | PASS |
| `credential_type` | 6 | 6 | 6 | 0 | yes (6) | PASS |
| `completer_type` | 2 | 2 | 2 | 0 | yes (2) | PASS |

2a completeness: the 2025 file's distinct values (executed, raw CSV) are exactly the
documented sets, with no new value: `LABEL_LVL_5_CD` 9 labels × 3,930 rows; `LABEL_LVL_1_DESC`
6 labels × 5,895 rows; `COMPLETER_TYPE` `Graduates` 23,580 / `Other Completers` 11,790;
`#RPT_NAME` constant `HS Completer Credentials`; `LONG_SCHOOL_YEAR` constant `2024-25`.

### Full map review (2b)

`demographic` (topic-local `Asian` remap, then shared normalization):

| bronze | gold | correct? |
|---|---|---|
| `Total` | `all` | yes — the all-students row (its percent is always 100) |
| `Asian` | `asian_pacific_islander` | yes — combined bucket; see 2e |
| `Black` | `black` | yes |
| `Hispanic` | `hispanic` | yes |
| `White` | `white` | yes |
| `Multi` | `multiracial` | yes |
| `Native American/ Alaskan Native` | `native_american` | yes (irregular space after the slash handled) |
| `Male` | `male` | yes |
| `Female` | `female` | yes |

`credential_type`:

| bronze | gold | correct? |
|---|---|---|
| `General Education Diplomas` | `general_education_diplomas` | yes |
| `Diplomas with College Prep Endorsements` | `diplomas_college_prep` | yes |
| `Diplomas with Vocational Endorsements` | `diplomas_vocational` | yes |
| `Diplomas with Both College Prep. & Voc.` | `diplomas_college_prep_and_vocational` | yes |
| `Special Education Diplomas` | `special_education_diplomas` | yes |
| `Certificates Of Attendance` | `certificates_of_attendance` | yes |

`completer_type`: `Graduates` → `graduates`, `Other Completers` → `other_completers` — yes.
2025 pairing (executed): `General Education Diplomas`/`Both`/`College Prep`/`Vocational` →
`Graduates` (sort 0-3); `Special Education Diplomas`/`Certificates Of Attendance` →
`Other Completers` (sort 4-5), same as 2012-2024.

### 2e Asian / Pacific Islander conflation (Risk 1) — PASS (combined convention, positive evidence)

- NHPI grep of the bronze doc: the only hits are the doc's own statements that there is
  "never a separate Pacific Islander row"; no NHPI label exists in bronze.
- Math test, executed verbatim: `Race buckets present: ['asian_pacific_islander', 'black',
  'hispanic', 'multiracial', 'native_american', 'white']` and
  `num_completers: year=2025 total=125691 race_sum=125669 ratio=0.9998 -> CONFLATED`.
  The "CONFLATED" ratio is the positive evidence for the combined key gold already uses
  (the small gap is suppressed race cells in the small credentials). Exact case, 2025 state
  general education diplomas (bronze lines 35355-35363): 6,765 + 46,043 + 23,243 + 4,906 +
  246 + 44,313 = 125,516 = the `Total`. The `race_count_partition_exact` quality check passes
  over 6,376 complete groups.

### 2f Demographic mutual exclusivity (Risk 6) — PASS, single convention

Gold has `asian_pacific_islander` only; neither `asian` nor `pacific_islander` appears in
`gold_values_produced` or in any parquet.

### Row-count reconciliation

| year | bronze | filtered | gold | gold states / districts / schools |
|---|---:|---:|---:|---|
| 2011-2024 | 478,980 | 0 | 478,980 | identical to the pre-refresh snapshot per (year, level) — 42 of 42 groups match |
| 2025 | 35,370 | 0 | 35,370 | 54 / 9,828 / 25,488 |
| **total** | **514,350** | **0** | **514,350** | manifest `total_gold` = 514,350 = summed parquet rows |

Expansion factor 1.0 in every year (1:1 transform, no unpivot, no filtering, dedup a no-op).
The 2025 level split matches the bronze doc ("54 state, 9,828 district … 25,488 school").

## Column Coverage

| bronze column | gold column | status |
|---|---|---|
| `LONG_SCHOOL_YEAR` | `year` | MAPPED (`2024-25` → 2025, cross-checked vs filename) |
| `SCHOOL_DSTRCT_CD` | `district_code` | MAPPED (zfill 3; `ALL` → NULL; 7-digit charters kept) |
| `INSTN_NUMBER` | `school_code` | MAPPED (zfill 4; `ALL` → NULL) |
| `COMPLETER_TYPE` | `completer_type` | MAPPED |
| `LABEL_LVL_1_DESC` | `credential_type` | MAPPED |
| `LABEL_LVL_5_CD` | `demographic` | MAPPED |
| `PROGRAM_TOTAL` | `num_completers` | MAPPED (bronze doc's Gold Schema table still says `completer_count`; see Judgment Call 2) |
| `PROGRAM_PERCENT` | `pct_of_credential_type` | MAPPED (÷100) |
| `SCHOOL_DSTRCT_NM`, `INSTN_NAME` | — | CORRECTLY EXCLUDED (dimension attributes) |
| `LABEL_SORT_ORDER` | — | CORRECTLY EXCLUDED (2025: `0`-`5`, one-to-one with credential) |
| `#RPT_NAME` | — | CORRECTLY EXCLUDED (constant; guarded by `_validate_era2_constants`) |

No fabricated gold column. The 2025 file has the same 12 columns in the same order
(manifest `bronze_columns`); `_require_columns` and `_reject_unexpected_columns` would have
failed on any drift.

**Contract prose fidelity (served text vs bronze doc):** no contradiction found. Checked:
year range 2011-2025; "TFS … literals in 2011, 2018-2020, and 2022-2025" (2025 has 31,489
TFS counts, 0 blanks); "In 2023-2025 every published count is >= 10" (2025 min published
count 10); pct can be non-NULL with count NULL "in … 2023-2025" (2025: 1,851 such rows);
"blanking ~65-90% of num_completers" (2025: 89.0%); endorsement credentials suppressed even
at the state level (2025 state `Total` rows for all three endorsement credentials are
`TFS`/`TFS`); combined Asian/PI convention; quality-check counts (91,700 = 87,819 + 3,881
testable rows; 11,825 = 11,214 + 611 gender groups; 6,376 = 6,369 + 7 race groups); the
missing-district-row counts (verified below). Source is now GOEWS, matching
`src/etl/education/gosa/__init__.py` and sibling contracts (tag
`governor's office of education and workforce strategy` is the same in
`dropout_rate_9_12` and `graduation_rate_4_year_cohort`).

## Value-Level Spot Checks

**Exhaustive 2025 re-derivation** (`pl.read_csv(..., infer_schema_length=0)`, literal maps,
own level rule): `bronze rows 35370 gold rows 35370`, `bronze-only 0 gold-only 0`,
`num mismatches 0 pct mismatches 0`. Every `TFS` count → NULL (31,489 of 31,489); every `TFS`
percent → NULL (29,638 of 29,638); gold NULL counts are exactly (31,489, 29,638), so the
`strict=False` casts nulled nothing else. Published counts: 3,881, 10-125,516, 0 non-integer;
published percents: 5,732, 0.1-100.

Extreme rows first (4a):

| trace | bronze (2025 CSV line: values) | expected | gold | verdict |
|---|---|---|---|---|
| global max `num_completers` | line 35361: `ALL, ALL, Graduates, General Education Diplomas, Total, "125516", "100"` | state, all, 125516, 1.0 | `states, all, graduates, general_education_diplomas, 125516, 1.0` | MATCH |
| 2025 min count (10; 62 rows) | line 43: `601, ALL, Graduates, General Education Diplomas, Multi, "10", "4.1"` | district 601, multiracial, 10, 0.041 | `districts, 601, multiracial, …, 10, 0.041` | MATCH |
| 2025 min pct (0.001; 9 rows) | line 584: `611, ALL, Graduates, General Education Diplomas, Native American/ Alaskan Native, "TFS", ".1"` | 611, native_american, NULL, 0.001 | `districts, 611, native_american, …, None, 0.001` | MATCH |
| max pct 1.0 on a subgroup | line 49: `601, ALL, Other Completers, Special Education Diplomas, Female, "TFS", "100"` | 601, female, NULL, 1.0 | `districts, 601, female, other_completers, special_education_diplomas, None, 1.0` | MATCH |
| global min count (0, pre-2023) | 2022 CSV line 35855: `ALL, ALL, Other Completers, Certificates Of Attendance, Asian, "0", "0"` | state, asian_pacific_islander, 0, 0.0 | `asian_pacific_islander, certificates_of_attendance, 0, 0.0` | MATCH (and byte-identical to the approved gold) |

Ordinary traces (4b), all nine demographics:

- **District, Cobb 667, general education diplomas, 2025** (lines 3548-3556): Asian
  `1926`/`13.6`, Black `4890`/`34.6`, Female `7087`/`50.1`, Hispanic `4515`/`31.9`, Male
  `7048`/`49.9`, Multi `505`/`3.6`, Native Am. `26`/`.2`, Total `14135`/`100`, White
  `2273`/`16.1` → gold `asian_pacific_islander 1926 0.136`, `black 4890 0.346`,
  `female 7087 0.501`, `hispanic 4515 0.319`, `male 7048 0.499`, `multiracial 505 0.036`,
  `native_american 26 0.002`, `all 14135 1.0`, `white 2273 0.161`. MATCH (9/9).
- **School, Effingham County HS 651-0390, general education diplomas, 2025** (lines
  18614-18622): Asian `TFS`/`1.8`, Black `119`/`24`, Female `239`/`48.3`, Hispanic
  `57`/`11.5`, Male `256`/`51.7`, Multi `27`/`5.5`, Native Am. `TFS`/`.2`, Total `495`/`100`,
  White `282`/`57` → gold `asian_pacific_islander None 0.018`, `black 119 0.24`, …,
  `native_american None 0.002`, `all 495 1.0`, `white 282 0.57`. MATCH (9/9), including the
  two count-suppressed/percent-published cells.
- **Orphan charter school, Discovery Regional HS 7820620-0620 (new code in 2025)** (lines
  34221-34228): Black `44`/`91.7`, Female `22`/`45.8`, Hispanic `TFS`/`2.1`, Male `26`/`54.2`,
  Total `48`/`100`, White `TFS`/`6.3` → gold school rows with the same values; 0 district rows
  for 7820620 in gold, as in bronze. MATCH.
- **State Other Completers 2025** (lines 35325, 35370): Certificates `Total` `21`/`100`,
  Special Ed `Total` `154`/`100` → gold `21, 1.0` and `154, 1.0`. MATCH.
- **Earlier years (2011-2024)**: natural-key diff vs the pre-refresh snapshot —
  `only_now 0 only_before 0`, `inner-joined rows 478980`, `num_completers value diffs: 0`,
  `pct_of_credential_type value diffs: 0`; all 42 parquet files have the same SHA-256.

**4c Sentinel year-attribution (Risk 3):** N/A beyond the year parse. The only year-bearing
bronze value is `LONG_SCHOOL_YEAR` (one value per file); `2024-25` → 2025, and the transform
raises if it disagrees with the filename year. No other year-bearing strings exist in the rows.

**4d Aggregate rows (Risk 4) — aggregates come from bronze; feasibility screen PASS.** For
every year 2011-2025: published district count < max school count = 0 rows; published
district count < visible school sum = 0 rows; in fully published groups the district count
equals the school sum exactly (2025: 899 groups, 0 mismatches). State vs districts, 2025
general education diplomas: state 125,516; sum of the 182 district rows 123,865 (none
suppressed); orphan-district school rows add 1,627 with 6 of 17 cells `TFS`; 123,865 + 1,627
= 125,492, and the 24 gap fits within the 6 suppressed cells (each 1-9). So the state row
includes the districts that have no district row; no swaps or garbling. Same pattern in 2023
(114,742 + 941 vs 115,704) and 2024 (117,867 + 1,874 vs 119,764).

**Known issue (a), missing district rows — pass-through is right.** Executed over all 15
files: districts with school rows but no district row = 0 in 2011-2017 and 2019-2022, 1 in
2018 (7820618), 6 in 2023 (4 of 13 charter districts + 799, 891), 9 in 2024 (7 of 14 + 799,
891), 12 in 2025 (10 of 13 + 799, 891). The 2025 orphans: 7820108, 7820412, 7820613, 7820616,
7820620 (district_type `state_charter`), 7830103, 7830210, 7830612, 7830626, 7830630
(`commission_charter`), 799 (`state_school`, 3 schools), 891 (`state_agency`, 4 schools); the
three charters that keep district rows are 7820120, 7820618, 7830623, and each district row
equals its one school's rows (54 rows each, 0 differences). Across all years, 129
single-school charter district-years carry both levels and their 6,921 district rows equal
their school rows exactly. Reasons pass-through is correct: (1) bronze publishes no such row,
and nothing is lost — the state row already includes these completers (4d above); (2) 799 and
891 are multi-school, and under suppression their district rows cannot be rebuilt from
school rows; (3) copying school rows up would be value-safe only for the single-school
charters and would make this the only GOSA-family topic with synthesized district rows —
the 2025 siblings `retained_students`, `dropout_rate_7_12` and `dropout_rate_9_12` all pass
through. The contract documents the gap (counts verified correct) but omits the
sum-over-districts consequence — Fix 1.

**Known issue (b), 782/783 parent-code keying — verified absent.** `bare782/783=0` in every
one of the 15 files; every charter row uses its own 7-digit code (2025: 864 rows on 7-digit
codes). No re-keying needed.

**4e Dedup tie-break (Risk 5):** N/A — each file is one school year, no overlap; gold rows =
bronze rows in every year, so dedup removed nothing.

**4f Suppression semantics:** 2025 uses `TFS` only. Count `TFS` → NULL (line 584 above:
`"TFS"` → `None`); percent `TFS` → NULL (line 47: `601, ALL, Other Completers, Special
Education Diplomas, Asian, "TFS", "TFS"` → both NULL); count `TFS` with published percent →
NULL count + kept share (state line 35318: `Certificates Of Attendance, Asian, "TFS", "4.8"` →
`None, 0.048`). No blank cells in 2025.

## Validation Cross-Read

- `_validation.json`: `passed: true`, 24 pass / 0 fail / 0 warning, timestamp
  2026-10-25T04:18:56Z (after the manifest's 04:16:57Z; transform mtime 04:16:41Z — FRESH).
  `contract_parquet_schema`, `contract_quality_sql`, `grain_uniqueness`, `foreign_keys`
  (`district_code -> districts: all 202 keys resolve`, `school_code -> schools: all 580 keys
  resolve`, `demographic -> demographics: all 9 keys resolve`) all pass, so the new 2025
  entities (7820620-0620 and seven other new schools) join the dimensions.
- `schema_hash`: `eaad9877ebafbad56cb0001268d4a0ef14cea222bcc9270c439aae86f6ecc975` — identical
  to the pre-refresh contract. `version: 1.1.0` unchanged (no schema change, correct).
- Bronze gate: `check_bronze_freshness.py education gosa high_school_completers` →
  `PASS: all 15 bronze file checksums match; no unanalyzed files`.
- Contract diff vs pre-refresh: prose and data-derived fields only (year range, 2025 example
  queries, `value_coverage` rows/last_year, `total_row_years`, `available_years`, check
  counts, GOEWS source/source_url/tag, the new missing-district limitation). The
  `transform.py` diff is docstring/prose only.
- **5b §4b masking audit:** N/A — no `_null_*` helper; the manifest has no `masked_values`
  section. Confirmed no impossible values in 2025 (counts 10-125,516, percents 0.1-100).
- **5c §15b coverage:** adequate. Pinned: per-row denominator identity
  (`pct_matches_count_over_credential_total`, added after the 2026-09-03 review), credential →
  completer_type dependency, count-present ⇒ pct-present, `all` share = 1.0, exact gender and
  race count partitions, gender and race percent partitions. A cross-level "district count ≥
  max school count" check would also pass today (0 violations in all years) but is optional,
  not an obvious missing invariant.
- **5d v1 parity**, executed verbatim:
  ```
  DIFFERS from v1
    v1:  2804098d53c48555775a69fd327f103aac43b781ad6197d4ea1b5cd34a375d4c
    now: c5da599daa850b8e19282fe93b15abafa5e6e63f28c1e0b30017c1ed4dc36755
  ```
  Explained: (1) the pre-refresh gold already differed from v1 because v1's `completer_count`
  was renamed `num_completers` (explained and accepted at the 2026-06-12 re-approval; every
  value statistic matched v1); the pre-refresh snapshot hashes to
  `e99d74cdb6ac3c28414fbf9bad097e731c38a2f858d5a777bcbcde273c01eef6`, exactly the approved
  `approved_gold_sha256`; (2) this refresh adds three 2025 parquet files and changes none of
  the 42 earlier ones. No unexplained difference.

## Cross-Era Consistency

- No overlap years (one school year per file).
- Era 2 (2023-2025) is internally consistent: same 12 columns, `TFS`-only suppression,
  minimum published count 10, ~1.85-1.95k count-suppressed rows keeping a percent
  (1,953 / 1,860 / 1,851).
- State `all` totals across credentials, year-over-year ratios: … 2022 114,566 → 2023 115,938
  (1.012) → 2024 119,967 (1.035) → 2025 125,691 (1.048). No >10x jumps and no one-year
  shift that reverts. Plausibility cross-check: the sibling `graduation_rate_4_year_cohort`
  state graduates rise 113,735 → 117,661 → 123,911 over 2023-2025 (+5.3% into 2025), in step
  with this topic's general education diplomas 115,704 → 119,764 → 125,516 (+4.8%).
- Cross-year NULL sweep: no column is ~100% NULL in any year; max NULL share is 0.8946
  (`num_completers`, 2020) and 0.8403 (`pct_of_credential_type`, 2024), both suppression.
- The `pct_of_credential_type` mean shift at 2022→2023 (0.3375 → 0.4321) persists in 2025
  (0.4250); see Judgment Call 1.

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| Silent column drops | PASS | `_require_columns` + `_reject_unexpected_columns`; 2025 has exactly the known 12 columns |
| Era routing | PASS | 2025 → `era_2_with_rpt_name` (manifest); `#RPT_NAME` constant guard passed |
| Filter logic | PASS | no filters; 0 filtered rows in every year |
| Normalization map completeness | PASS | all 2025 values mapped; unmapped 0 |
| `strict=False` casts | PASS | 2025 gold NULLs equal the `TFS` counts exactly, so no other value was nulled |
| Dedup keys + tie-break | PASS | no-op (gold rows = bronze rows per year) |
| Year extraction | PASS | `2024-25` → 2025, matches filename |
| §4b masks (5b) | N/A | none needed; none present |
| Missing district rows | PASS (documentation gap → Fix 1) | passed through as published; state rows include them |
| 782/783 keying | PASS | 0 rows in all 15 files |

## Required Fixes

### Fix 1: State in the contract that a sum over district rows leaves out the districts with no district row

- **Severity**: LOW
- **Issue**: The new limitation says some districts "have school rows but no district rows …
  a district-level query returns nothing for these districts in those years; use their
  school rows instead." It does not say the consequence for totals: the state row includes
  these completers, so any sum over district rows (statewide, or across `district_type` in
  (`state_charter`, `commission_charter`) via MCP `aggregate`) undercounts. In 2025 a sum over
  charter district rows covers only 3 of the 13 charters that have completers. The sibling
  `retained_students` contract states this consequence ("a sum over district rows leaves
  their students out"); this one should too, so Data Talk and MCP users do not present a
  district-row sum as a total.
- **Evidence**: 2025 general education diplomas, `demographic='all'`: state row 125,516;
  sum of the 182 district rows 123,865 (0 suppressed); the 12 orphan districts' school rows add
  1,627 published + 6 `TFS` cells, reconciling to the state within the suppressed cells. Same
  gap in 2024 (117,867 summed vs 119,764 state) and 2023 (114,742 vs 115,704).
- **Location**: `_emit_contract_and_readme()` → `limitations=` in
  `src/etl/education/gosa/high_school_completers/transform.py` (the sentence that starts
  "Some districts have school rows but no district rows").
- **Suggested fix**: Extend that passage, for example: "… District rows are not synthesized,
  so a district-level query returns nothing for these districts in those years, and a sum
  over district rows leaves their completers out (the state row includes them; 2025 general
  education diplomas: 123,865 summed over district rows vs 125,516 statewide). Use their
  school rows, or the state row for statewide totals." Optionally say "single-school state
  and commission charters" (the districts dimension types five of the ten 2025 cases
  `commission_charter`). Prose only: outside `schema_hash`, no version bump. Re-run the
  transform to re-emit the contract.

## NEEDS_JUDGMENT

### Judgment Call 1: `pct_of_credential_type` is not comparable across the 2022/2023 boundary (carried over from the 2026-09-03 review; still unaddressed)

- **Severity if confirmed**: LOW
- **Suspicion**: The mean share jumps at 2023 (0.3375 in 2022 → 0.4321 / 0.4325 / 0.4250 in
  2023-2025) because GOSA/GOEWS changed which rows get a published percent, not because the
  metric changed. A cross-year "average share" reads a spurious ~28% rise. The contract's
  limitations still say nothing about it.
- **Evidence available** (executed, gold): among rows with a published count the mean is
  stable (0.4987-0.5071 in 2018-2020; 0.4888 / 0.4863 / 0.4785 in 2023-2025). The shift is the
  count-suppressed, percent-published subset: mean 0.0645-0.0852 in 2018-2020 vs 0.3211 /
  0.3214 / 0.3128 in 2023-2025, with 444 / 436 / 427 of those rows exactly 1.0. 2021-2022
  publish no such rows. Gold equals bronze, so this is a source characteristic.
- **Why uncertain**: Not a data error; whether it belongs in served `limitations` is an
  editorial call. The contract was not changed for it after the last review.
- **Location**: `_emit_contract_and_readme()` → `limitations=` (or the
  `pct_of_credential_type` description) in `transform.py`.
- **If confirmed, suggested fix**: Add one sentence: "Which rows publish
  pct_of_credential_type changed in 2023 (more count-suppressed rows keep their share, many
  at 1.0), so averages of this column are not comparable across 2022 and 2023; compare within
  a year, or restrict to rows with a published num_completers."

### Judgment Call 2: Bronze doc wording drift (carried over, plus one more stale line)

- **Severity if confirmed**: LOW
- **Suspicion**: `bronze-data-structure.md` still names the count `completer_count` (Gold
  Schema Classification, `PROGRAM_TOTAL | fact_metric | completer_count`) and ETL note 8 still
  suggests `diplomas_college_prep_vocational`, while gold ships `num_completers` and
  `diplomas_college_prep_and_vocational`. Also, the Era 1 column table still describes
  `PROGRAM_PERCENT` as "Percent share of the `COMPLETER_TYPE` total", which ETL note 11 in the
  same doc disproves (the denominator is the credential's `Total`). A future doc-vs-gold
  check could "fix" gold in the wrong direction.
- **Evidence available**: gold columns and contract use `num_completers` (key metric) and
  `diplomas_college_prep_and_vocational`; the `pct_matches_count_over_credential_total`
  check passes on 91,700 rows, confirming note 11 over the Era 1 table line.
- **Why uncertain**: Documentation only; no gold value is affected, and the remedy is in the
  bronze doc, which the fix loop does not normally edit.
- **Location**: `data/bronze/education/gosa/high_school_completers/bronze-data-structure.md`
  — Era 1 column table (`PROGRAM_PERCENT` row), ETL note 8, Gold Schema Classification
  (`PROGRAM_TOTAL` row).
- **If confirmed, suggested fix**: Amend those three lines to the shipped names and the
  amended denominator. Do not rename any gold column.

## Notes

- Preconditions: all artifacts present; FRESH (transform mtime 04:16:41Z < manifest
  04:16:57Z < validation 04:18:56Z); validation passed; `read_loss` events 0 (no
  `read_loss`, `masked_values` or `reclassified` section — zero events).
- `schema_hash`: `eaad9877ebafbad56cb0001268d4a0ef14cea222bcc9270c439aae86f6ecc975`;
  `version` 1.1.0; `year_range` 2011-2025; `year_gaps` [].
- The approved baseline in `topic-status.yaml` (`e99d74cd…`, 2026-06-12) will no longer match
  current gold (`c5da599d…`) until re-approval; that drift is the 2025 addition, by design.
- Observation, no action: the publisher's count-suppressed rows that keep a percent let a
  reader back out small counts (Discovery Regional HS 2025: Hispanic 2.1% of 48 ≈ 1, White
  6.3% ≈ 3). Same in 2011, 2018-2020 and 2023-2024. Education topics inherit the publisher's
  suppression (the platform-decided disclosure rule applies only to immigration), so gold
  correctly republishes what GOEWS published.
- Not counted as a finding: `scripts/check_contracts.py` fails locally on every contract
  because the installed datacontract-cli predates apiVersion v3.2.0 (environment issue).
- Method: the 2025 re-derivation and the regression diff used their own CSV/parquet reads and
  literal maps (scripts in the session scratchpad), not the transform's code path. Nothing in
  this review wrote to gold, bronze, the contract, the manifest, `_validation.json`,
  `transform.py` or `topic-status.yaml`.

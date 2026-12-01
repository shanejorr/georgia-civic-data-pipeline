# Data Review: english_learner_exit_rate

**Date**: 2026-10-25
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

FY2025 refresh review. Gold for the new year matches bronze exactly. I rebuilt all 235
FY2025 district rows and the FY2025 state row straight from bronze, without the transform
(TFS→NULL, `zfill(3)`, `/100`), and joined them 1:1 to gold: **0 count mismatches, 0 rate
mismatches, 0 unmatched codes**. The six earlier years are unchanged: all 12 FY2019-FY2024
parquet files are **byte-identical** to the pre-refresh snapshot, and the snapshot's hash
equals the approved baseline in `topic-status.yaml`
(`911955b5…`). The contract stays at `version: 1.0.0` with an unchanged `schema_hash`, and
its year and file-count prose now reads FY2019-FY2025 / seven / 14 correctly. v1 parity
**DIFFERS**, and the cause is known. Before this refresh the approved gold already differed
from v1 because of the 2026-06-24 rename (`english_learners_el_exit_rate` → this topic id;
`el_exit_count`/`el_student_count` → `num_el_exits`/`num_el_students`). This refresh adds
only the two FY2025 partitions. One LOW fix: the served `district_code` description lists
the non-standard LEAs but leaves out 891 (Dept. of Juvenile Justice), which has a row in all
seven years. This omission was there before the refresh.

## Manifest Verification

### Categorical mappings

| Column | Entries | Bronze seen | Unmapped | Status |
|---|---|---|---|---|
| — | 0 | — | 0 | PASS — `categorical_mappings: {}` by design |

The transform does no categorical recoding: no demographic, subject, grade or other
categorical column exists in any era (transform docstring: "applies **no categorical
recodings at all** … the manifest's categorical_mappings section is empty by design"). The
only value changes are mechanical, and I verified each one on every FY2025 cell (see the
spot checks):

| Bronze → gold | Correct? |
|---|---|
| `TFS` → NULL (the only non-numeric token in all three FY2025 district metric columns: `EL_EXIT_COUNT` 137, `EL_STUDENT_COUNT` 57, `EL_EXIT_RATE` 137) | YES |
| `SYSTEM_ID` → `str.zfill(3)` (FY2025: 183 three-digit codes, 52 seven-digit, 0 non-numeric) | YES — 7-digit codes preserved |
| `EL_EXIT_RATE` 0-100 → `/100` (FY2025 published range 5.4-41) | YES — 0.054-0.41 in gold |
| State `SYSTEM_ID`/`SYSTEM_NAME` = `"State of Georgia"` → dropped, `district_code` NULL | YES |

- **2a/2b/2c/2d**: N/A (no categoricals). `unmapped_count` is 0 because nothing is mapped.
- **2e Asian/PI conflation (Risk 1)**: N/A. The gold has no `demographic` column
  (`_validation.json`: "No demographic column (skipped)"), and the bronze doc says "Every row
  is 'All EL students'".
- **2f Mutual exclusivity (Risk 6)**: N/A (no demographic column).

### Row-count reconciliation (3a / 3b)

| Year | District era | State era | Bronze rows (dist + state) | Gold rows | Filtered | Expansion |
|---|---|---|---|---|---|---|
| 2019 | district_era_1_no_rpt_name | state_era_1_state_prefix | 213 + 1 | 214 | 0 | 1.0 |
| 2020 | district_era_1_no_rpt_name | state_era_1_state_prefix | 210 + 1 | 211 | 0 | 1.0 |
| 2021 | district_era_1_no_rpt_name | state_era_1_state_prefix | 222 + 1 | 223 | 0 | 1.0 |
| 2022 | district_era_1_no_rpt_name | state_era_2_no_prefix | 223 + 1 | 224 | 0 | 1.0 |
| 2023 | district_era_2_rpt_name | state_era_3_rpt_name | 227 + 1 | 228 | 0 | 1.0 |
| 2024 | district_era_1_no_rpt_name | state_era_2_no_prefix | 235 + 1 | 236 | 0 | 1.0 |
| **2025** | **district_era_2_rpt_name** | **state_era_3_rpt_name** | **235 + 1** | **236** | 0 | 1.0 |
| Total | | | 1,572 | 1,572 | 0 | |

The manifest's `files_processed` routes both FY2025 files to the existing FY2023 era
signatures (`district_era_2_rpt_name`, `state_era_3_rpt_name`), as the bronze doc expects
("The FY2025 files match the existing FY2023 signatures exactly; no new era"). I counted the
parquet rows myself and got 1,572, which equals the manifest's `total_gold` of 1,572.
Bronze freshness: `scripts/check_bronze_freshness.py` → "PASS: all 14 bronze file checksums
match; no unanalyzed files".

**FY2025 header check (the plural `EL_EXIT_RATES_*` publisher file names).** Header line
and line endings of every bronze file, read directly:

```
district_FY2023.csv    crlf=False #RPT_NAME,FISCAL_YEAR,SYSTEM_ID,SYSTEM_NAME,EL_EXIT_COUNT,EL_STUDENT_COUNT,EL_EXIT_RATE
district_FY2024.csv    crlf=True "FISCAL_YEAR","SYSTEM_ID","SYSTEM_NAME","EL_EXIT_COUNT","EL_STUDENT_COUNT","EL_EXIT_RATE"
district_FY2025.csv    crlf=False #RPT_NAME,FISCAL_YEAR,SYSTEM_ID,SYSTEM_NAME,EL_EXIT_COUNT,EL_STUDENT_COUNT,EL_EXIT_RATE
state_FY2023.csv       crlf=False #RPT_NAME,FISCAL_YEAR,SYSTEM_ID,SYSTEM_NAME,EL_EXIT_COUNT,EL_STUDENT_COUNT,EL_EXIT_RATE
state_FY2024.csv       crlf=True "FISCAL_YEAR","EL_EXIT_COUNT","EL_STUDENT_COUNT","EL_EXIT_RATE"
state_FY2025.csv       crlf=False #RPT_NAME,FISCAL_YEAR,SYSTEM_ID,SYSTEM_NAME,EL_EXIT_COUNT,EL_STUDENT_COUNT,EL_EXIT_RATE
```

Both FY2025 headers are byte-identical to FY2023 (LF line endings, `#RPT_NAME` first). The
plural file-name stem does not appear inside the files except as the `#RPT_NAME` value
(`EL_EXIT_RATES_DISTRICT_LEVEL` on 235/235 rows; `EL_EXIT_RATES_STATE_LEVEL`), and FY2023
carries the same values. Once the files are renamed into bronze, the file-name change has no
effect.

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| `#RPT_NAME` (district + state, FY2023/FY2025) | — | CORRECTLY EXCLUDED — constant `EL_EXIT_RATES_DISTRICT_LEVEL` / `EL_EXIT_RATES_STATE_LEVEL` |
| `FISCAL_YEAR` | `year` | MAPPED — FY2025 files each carry the single value `2025` |
| `SYSTEM_ID` (district) | `district_code` | MAPPED (`zfill(3)`) |
| `SYSTEM_ID` / `SYSTEM_NAME` (state, FY2023/FY2025) | — | CORRECTLY EXCLUDED — constant `"State of Georgia"`; state role = NULL keys |
| `SYSTEM_NAME` (district) | — | CORRECTLY EXCLUDED — dimension attribute |
| `EL_EXIT_COUNT` / `STATE_EL_EXIT_COUNT` | `num_el_exits` | MAPPED |
| `EL_STUDENT_COUNT` / `STATE_EL_STUDENT_COUNT` | `num_el_students` | MAPPED |
| `EL_EXIT_RATE` / `STATE_EL_EXIT_RATE` | `el_exit_rate` | MAPPED (`/100`) |
| — | `school_code` | Synthesized NULL (shared education key shape); 0 non-null in FY2025 |

Every gold column traces to bronze; nothing is fabricated. The FY2025 files add no column.
`_to_gold`'s known-column set (`EL_*` ×3, `SYSTEM_ID`, `FISCAL_YEAR`, `SYSTEM_NAME`) covers
the FY2025 district frame after `#RPT_NAME` is dropped, and the state frame after
`#RPT_NAME`/`SYSTEM_ID`/`SYSTEM_NAME` are dropped, so the "unexpected bronze columns" guard
has nothing to warn about.

**Contract prose fidelity (served text vs `bronze-data-structure.md`).** I checked every
contract field that names a year or a count:

| Contract text | Bronze evidence | Verdict |
|---|---|---|
| purpose: "Coverage is fiscal years 2019-2025 (FY2025 = the 2024-25 school year)" | "Files: 14 files spanning FY2019–FY2025" / "FY2025 = school year 2024-25" | OK |
| summary: "fiscal years 2019-2025"; `year_range: 2019-2025`; `available_years` 2019…2025 | same | OK |
| `el_exit_rate`: "in FY2019-2023 and FY2025 the bronze co-suppresses all three cells, while in FY2024 (the only such year) … 130 district rows" | "FY2025 returns to co-suppression: `EL_EXIT_RATE` is `TFS` on exactly the 137 rows whose `EL_EXIT_COUNT` is `TFS`" | OK (executed: 0 FY2025 rows with a numeric rate beside a TFS count) |
| quality `published_counts_meet_suppression_floor`: "zero rows below 10 in all seven years; observed minima 10, except num_el_exits 11 in FY2021" | FY2025 minima 10 / 10 (executed) | OK |
| `state_metrics_never_null`: "all seven state files"; `exit_count_within_student_count`, `student_count_null_implies_exit_count_null`: "all seven district files"; `el_exit_rate_present_when_counts_present`: "all 14 files" | 14 files, 7 per group | OK |
| `el_exit_rate_reconciles_with_counts`: "Verified max observed deviation: 0.0005" | FY2025 max 0.000487 (executed) | OK |
| limitations: State Schools "individual 7-digit rows (7991893-7991895) in FY2019 only, no State Schools rows at all in FY2020, one combined 799 row from FY2021" | 799 present 2021-2025, 7991893-5 in 2019 only (executed) | OK |
| `source` / `source_url` / tag → GOEWS | `src/etl/education/gosa/__init__.py` `SOURCE_NAME`/`SOURCE_URL` | OK (intended) |
| `district_code`: "Beyond the standard county/city districts the series includes 782xxxx/783xxxx charter LEAs, the combined State Schools row …, and the Dept. of Corrections (890)." | bronze doc: "FY2025 mix by dimension `district_type`: … 2 state_agency (`890`, `891`)"; 891 is in all seven district files | **Incomplete** → Fix 1 (LOW, predates the refresh) |

## Value-Level Spot Checks

### FY2025 re-derivation without the transform (all rows)

I built the expected gold straight from `district_FY2025.csv` (read all-Utf8; `TFS`→NULL;
`SYSTEM_ID.str.zfill(3)`; rate `/100`) and full-joined it to
`year=2025/districts.parquet` on `district_code`:

```
gold districts 2025: 235  Schema(year Int32, district_code String, school_code String,
                              num_el_exits Int64, num_el_students Int64, el_exit_rate Float64)
gold codes not in bronze: 0
bronze codes not in gold: 0
count mismatches: 0
rate mismatches: 0
school_code non-null: 0
```

Co-suppression patterns in FY2025 bronze (executed), which match the bronze doc exactly:

```
EL_EXIT_COUNT_tfs  EL_STUDENT_COUNT_tfs  EL_EXIT_RATE_tfs  rows
false              false                 false             98
true               false                 true              80
true               true                  true              57
```

### 4a — Extreme-row traces

| Extreme | Bronze (verbatim) | Expected | Gold | Verdict |
|---|---|---|---|---|
| Global max `num_el_exits` (FY2025 state) | `state_FY2025.csv`: `"EL_EXIT_RATES_STATE_LEVEL","2025","State of Georgia","State of Georgia","17027","154590","11.01"` | 2025 / NULL / NULL / 17027 / 154590 / 0.1101 | `{'year': 2025, 'district_code': None, 'school_code': None, 'num_el_exits': 17027, 'num_el_students': 154590, 'el_exit_rate': 0.1101}` | MATCH (17027/154590 = 0.110143, dev 4.3e-05 under two-decimal rounding) |
| FY2025 max district counts | `"…","2025","667","Gwinnett County","3712","37136","10"` | 667 / 3712 / 37136 / 0.10 | 3712 / 37136 / 0.1 | MATCH (whole-number rate `10` without decimal handled) |
| FY2025 max rate | `"…","2025","7820614","State Specialty Schools I- International Charter School of Atlanta","16","39","41"` | 7820614 / 16 / 39 / 0.41 | 16 / 39 / 0.41000000000000003 | MATCH (7-digit charter, published) |
| FY2025 min rate | `"…","2025","766","Carrollton City","32","596","5.4"` | 766 / 32 / 596 / 0.054 | 32 / 596 / 0.054000000000000006 | MATCH |
| FY2025 min `num_el_students` (partial suppression, 7-digit) | `"…","2025","7830616","State Charter Schools II- Genesis Innovation Academy for Girls- …","TFS","10","TFS"` | 7830616 / NULL / 10 / NULL | NULL / 10 / NULL | MATCH (at the suppression floor) |
| Global max `el_exit_rate` (FY2023) | `"…","2023","7830623","State Charter Schools II- Academy For Classical Education","14","30","46.7"` | 0.467 | 14 / 30 / 0.467 | MATCH (unchanged year) |
| Global min `el_exit_rate` (FY2021) | `2021,"631","Clayton County","79","5328","1.5"` | 0.015 | 79 / 5328 / 0.015 | MATCH (unchanged year) |
| Global max `num_el_students` (FY2024 state) | 155372 (bronze doc state table) | 155372 | 155372 | MATCH (unchanged, byte-identical file) |

Global minimum counts are 10 (33 rows tie for exits, 12 for students), which is exactly the
suppression floor. Per-year minima are 10/10/11/10/10/10/**10** for exits and 10 for students
in every year, so FY2025 respects the floor.

### 4b — Ordinary traces (the new year's eras)

| Entity | Bronze (verbatim) | Gold | Verdict |
|---|---|---|---|
| 601 Appling (published, standard) | `"…","2025","601","Appling County","41","271","15.1"` | 41 / 271 / 0.151 | MATCH |
| 710 Paulding | `"…","2025","710","Paulding County","154","1312","11.7"` | 154 / 1312 / 0.117 | MATCH |
| 785 Rome City | `"…","2025","785","Rome City","133","992","13.4"` | 133 / 992 / 0.134 | MATCH |
| 603 Bacon (exit + rate TFS, students published) | `"…","2025","603","Bacon County","TFS","161","TFS"` | NULL / 161 / NULL | MATCH (largest partially suppressed row) |
| 7830103 (suppressed 7-digit charter) | `"…","2025","7830103","Commission Charter Schools-CCAT School","TFS","TFS","TFS"` | NULL / NULL / NULL | MATCH |
| 7820620 (new in FY2025) | `"…","2025","7820620","State Specialty Schools I- Discovery Regional High School","TFS","TFS","TFS"` | NULL / NULL / NULL | MATCH |
| 799 State Schools | `"…","2025","799","State Schools","TFS","TFS","TFS"` | NULL / NULL / NULL | MATCH |
| 890 Dept. of Corrections | `"…","2025","890","Department of Corrections","TFS","TFS","TFS"` | NULL / NULL / NULL | MATCH (name now populated in bronze; dim already `Department of Corrections`, `state_agency`) |
| 891 Dept. of Juvenile Justice | `"…","2025","891","Department of Juvenile Justice","TFS","TFS","TFS"` | NULL / NULL / NULL | MATCH |
| State FY2025 | see 4a | see 4a | MATCH |

Roster (executed): new vs FY2024 = `7820620`, `7830648`, `7830649`; gone = `7820121`,
`7820212`, `7830310`, which matches the bronze doc. Bare 3-digit `782`/`783` parent rows:
**0 in every year** (grep count 0 in all seven district files). All 235 FY2025 codes resolve
in the rebuilt districts dimension, with mix commission_charter 39 / standard 180 /
state_agency 2 / state_charter 13 / state_school 1, matching the bronze doc. The validator
reports "district_code -> districts: all 244 keys resolve" (241 before the refresh, plus the
3 new codes). There are 21 FY2025 `State Specialty Schools I-/II-` names. These are
`SYSTEM_NAME` only, which is not in the fact table, so gold is unaffected.

**7830103 naming.** This topic's bronze names the code `Commission Charter Schools-CCAT
School` in all seven years. Other GOSA bronze publishes the same code as `State Charter
Schools II- Statesboro STEAM Academy` (3,162 lines), and the rebuilt dim's latest-name rule
picks that name. Joined output therefore shows "Statesboro STEAM Academy" for this topic's
7830103 rows in every year. That is the dimension's documented design, the code is
unchanged, and the topic's rows are all-TFS in FY2025. No fact-table impact.

### 4c — Sentinel year attribution (Risk 3)

N/A. The only year-bearing literal in a bronze string is `FISCAL_YEAR` itself, which is the
row's year. Both FY2025 files carry the single value `'2025'` (executed:
`FISCAL_YEAR values: ['2025']`), and the filename cross-check is non-vacuous:
`extract_year_from_filename` → `[2025, 2025, 2019]` for `district_FY2025.csv`,
`state_FY2025.csv`, `district_FY2019.csv`.

### 4d — Aggregate feasibility screen (Risk 4)

The transform derives no aggregates (state rows come from their own files), so I ran the
feasibility screen for FY2025:

```
2025 num_el_exits:    state=17027  dist_sum=16734  resid=293 n_supp=137 max_resid=1233 max_child=3712  -> OK
2025 num_el_students: state=154590 dist_sum=154413 resid=177 n_supp=57  max_resid=513  max_child=37136 -> OK
2025 state rate dev: 4.3e-05
```

Both residuals are non-negative and stay within 9 × suppressed cells, and the largest
district is far below the state total. No impossibly low parent and no swap signature. For
the earlier years, see the pre-refresh review's 4d table; their gold is byte-identical.

### 4e — Dedup tie-break (Risk 5)

N/A. There is one district file and one state file per year, FY2025 included, with 0
duplicate `SYSTEM_ID`s (executed `dup SYSTEM_ID: 0`). The collision guard and
`grain_uniqueness` pass, and bronze rows equal gold rows in every year (expansion 1.0), so
dedup never ran.

### 4f — Suppression semantics

`TFS` is the only marker in FY2025 (non-numeric token scan: `[{'…': 'TFS', …}]` only, 0 empty
cells). Traced cases: all-three-TFS (799, 890, 891, 7830103, 7820620) → all NULL;
exit + rate TFS with students published (603 Bacon, 7830616) → NULL / count / NULL. **The
FY2024 rate quirk did not recur**: 0 FY2025 rows publish a numeric rate beside a TFS count,
and 0 publish a TFS rate beside a published exit count. The mask therefore leaves FY2025
untouched, and the manifest still records exactly one mask event:
`{'column': 'el_exit_rate', 'count': 130, … 'years': [2024]}`. A recount from bronze gives
the same number: "FY2024 bronze rows with numeric rate beside a TFS count: 130".

## Validation Cross-Read

`_validation.json`: `"passed": true`, summary `{pass: 22, fail: 0, warning: 0}`, timestamp
`2026-10-25T14:18:17Z` (after manifest `generated_at` `14:17:49Z`; transform mtime
`14:17:29Z`, so the artifacts are fresh). `contract_parquet_schema` ("All 14 parquet file(s)
match the contract"), `contract_quality_sql` ("All 13 contract quality checks pass"),
`grain_uniqueness`, and `foreign_keys` all pass. `null_rate_spikes` passes, so there are no
warnings to explain.

**Contract version / schema_hash policy.** `version: 1.0.0`, the same as before the refresh,
and correct: adding a year is not a schema change. `schema_hash:
09953e17f7ba66a2dc6e9ad65f7f151fbc12a1dadc687360baf4367d394d135c` is unchanged (the diff
against the snapshot contract has no `schema_hash` hunk, and the value matches the
2026-09-03 review). The snapshot→current contract diff contains only purpose/summary prose,
the GOEWS source/source_url/tag, the 2025 example queries, the six→seven and 12→14 wording
in the quality-check prose, `year_range`, and `available_years` + 2025. Columns, types,
units, `key_metric`, `metric_component` and the quality SQL are unchanged.
`git diff transform.py` is prose-only (docstrings, comments, the routing error message,
contract strings). No logic line changed.

**5b — §4b masking audit.** One helper, `_null_unverifiable_rates`. It is recorded in the
manifest (130 cells, years [2024], reason stated). The `el_exit_rate` description and
`limitations` both document it. Enforcement comes from `unit: proportion` →
`el_exit_rate_within_unit_interval`, plus the co-null pair `el_exit_rate_requires_counts` /
`el_exit_rate_present_when_counts_present`. PASS.

**5c — §15b coverage.** The 13 checks cover the topic's real invariants: the suppression
floor, the exit ≤ students subset, the suppression hierarchy, rate↔counts co-null in both
directions, numerator/denominator reconciliation, one state row per year, state rows never
NULL, and `school_code` always NULL. FY2025 adds no invariant. PASS.

**5d — v1 parity (verbatim):**

```
baseline entry: {'approved_at': '2026-05-19', 'approved_gold_sha256': '70db9a3d017c0bf211a9652220e22b4941a1f986518702e95136baebf44ad769'}
DIFFERS from v1
  v1:  70db9a3d017c0bf211a9652220e22b4941a1f986518702e95136baebf44ad769
  now: 7861b94eec4853043dc32a76c276cbaf5a27c7a765c32abe8ef4aa26241dfe14
```

The difference has a known cause, in two layers. (1) The pre-refresh snapshot hashes to
`911955b58a7643af2d24ba2a061cd5c53f05fb8c450b7bf6e593c8a0735ce425`, which is exactly the
current `approved_gold_sha256` in `topic-status.yaml`. That approved gold already differed
from v1 because of the 2026-06-24 rename commit `38f21e24` (the v1 contract at tag
`v1-pipeline` is `english_learners_el_exit_rate` with columns `el_exit_count` /
`el_student_count`). The previous review recorded this, and v1's transform already had the
same FY2024 rate mask. (2) This refresh adds the `year=2025/` partitions and leaves the 12
existing files byte-identical. Re-approval will move the baseline from `911955b5…` to
`7861b94e…`.

## Cross-Era Consistency

**Regression check vs the pre-refresh snapshot (FY2019-FY2024)** (executed):

```
year=2019..2024 districts.parquet / states.parquet: identical (12 of 12 files, sha256)
joined: 1336  only-before: 0  only-after: 0
school_code / num_el_exits / num_el_students / el_exit_rate value diffs (null-aware): 0 / 0 / 0 / 0
rows per (year, detail): 2019 213+1, 2020 210+1, 2021 222+1, 2022 223+1, 2023 227+1, 2024 235+1 — before == after
manifest by_year row counts equal for 2019-2024: True; metric_stats 2019-2024 equal; masked_values equal
```

No earlier year changed, so no cause needs explaining.

**Era boundary FY2024 → FY2025** (district Era 1 → Era 2, state Era 2 → Era 3; the eras
alternate by year): routing by column signature handled the switch back (manifest eras
above). State-level continuity, year over year:

```
year  exits  students  rate     exits_yoy  students_yoy  rate_yoy
2024  15519  155372    0.0999   1.092      1.086         1.005
2025  17027  154590    0.1101   1.097      0.995         1.102
```

No >10x jump and no reverting level shift. The +1 point in the rate is real: the bronze doc
says "FY2025 is the first year the statewide EL count falls … while the exit count rises",
and the state row reconciles internally (dev 4.3e-05).

**Cross-year NULL sweep (3c, Risk 2)**: no FLAG and no INVESTIGATE. FY2025 NULL shares are
`num_el_exits` 0.581, `num_el_students` 0.242, `el_exit_rate` 0.581, inside the FY2019-24
bands (0.535-0.619 / 0.204-0.242 / 0.535-0.619). Manifest `metric_stats` for 2025 reproduce
from gold (all three metrics "manifest==gold").

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | Only the constant `#RPT_NAME` and the state-sentinel `SYSTEM_ID`/`SYSTEM_NAME` are dropped; the rename-coverage guard raises on a missing metric column |
| Era routing correctness | PASS | FY2025 → `district_era_2_rpt_name` / `state_era_3_rpt_name` (manifest); signatures ordered most-specific first |
| Filter logic | PASS | No filters (`total_filtered: 0`) |
| Normalization map completeness | N/A | No categorical maps |
| `strict=False` casts | PASS | The FY2025 token scan finds only `TFS` (NULLed upstream), so the casts mask nothing |
| Dedup keys + tie-break | PASS / dormant | No duplicate keys in any file; the collision guard runs before dedup |
| Year extraction | PASS | In-file `FISCAL_YEAR`, single-valued, cross-checked against the filename |
| §4b mask (`_null_unverifiable_rates`) | PASS | Recorded (130, [2024]), documented, range-guarded; a no-op in FY2025 |
| Transform diff since approval | PASS | Prose-only (docstrings, comments, error text, contract strings) |

## Required Fixes

### Fix 1: The served `district_code` description's list of non-standard LEAs omits 891 (Dept. of Juvenile Justice)

- **Severity**: LOW
- **Issue**: The `district_code` description lists the non-standard LEAs as if the list
  were complete ("Beyond the standard county/city districts the series includes …"), but it
  names only one state agency, 890, and gives no years for it. Code 891 (Department of
  Juvenile Justice) has a district row in all seven years. A grounded answer to "does this
  dataset include the Dept. of Juvenile Justice?" would wrongly say no. 890 also appears only
  from FY2021, which the description does not say. Impact is small: both agencies' rows are
  fully suppressed (NULL) in every year. The omission predates this refresh; it is not a
  regression.
- **Evidence**: Contract `district_code` description: "Beyond the standard county/city
  districts the series includes 782xxxx/783xxxx charter LEAs, the combined State Schools row
  (799, FY2021+; individual State Schools rows 7991893-7991895 in FY2019 only — none in
  FY2020), and the Dept. of Corrections (890)." Bronze doc: "FY2025 mix by dimension
  `district_type`: 180 standard, 13 state_charter, 39 commission_charter, 1 state_school
  (`799`), 2 state_agency (`890`, `891`)". Executed roster: `891 [(2019, 'Department of
  Juvenile Justice'), … (2025, 'Department of Juvenile Justice')]` (all seven years);
  `890 [(2021, ''), (2022, ''), (2023, None), (2024, ''), (2025, 'Department of
  Corrections')]`. Bronze `2025,"891"` line:
  `"EL_EXIT_RATES_DISTRICT_LEVEL","2025","891","Department of Juvenile Justice","TFS","TFS","TFS"`.
- **Location**: `_emit_contract_and_readme()` → the `district_code` column `description` in
  `src/etl/education/gosa/english_learner_exit_rate/transform.py`.
- **Suggested fix**: End the sentence with "…, and the state agencies Dept. of Corrections
  (890, FY2021+) and Dept. of Juvenile Justice (891, every year), whose rows are fully
  suppressed." This is prose only: it stays outside `schema_hash` and needs no version bump.
  Re-run the transform to re-emit the contract.

## Notes

- **Contract**: `version: 1.0.0`, `schema_hash:
  09953e17f7ba66a2dc6e9ad65f7f151fbc12a1dadc687360baf4367d394d135c` (unchanged).
- **Validation**: 22 pass / 0 fail / 0 warning; 13 contract quality checks pass;
  `foreign_keys` 244 district keys resolve.
- **Gold hash after refresh**:
  `7861b94eec4853043dc32a76c276cbaf5a27c7a765c32abe8ef4aa26241dfe14` (approved baseline
  `911955b5…` covers FY2019-FY2024 only; re-approval needed to serve FY2025 under drift
  detection).
- **Earlier judgment calls not re-raised.** The 2026-09-03 review raised two LOW judgment
  calls that were not adopted before the topic was approved: (1) `limitations` does not warn
  that summing district rows undercounts the statewide total; (2) the "unverifiable"
  wording for the FY2024 mask. FY2025 does not change either one. For the record, the
  FY2025 sum-of-districts gap is 293 exits (1.7% of 17,027) and 177 EL students, both
  feasible.
- **Out of scope / environment**: `scripts/check_contracts.py` fails locally on every
  contract because the installed datacontract-cli predates apiVersion v3.2.0. That is an
  environment problem, not counted here.
- Scratch scripts used for the executed checks are in
  `<scratchpad>/elexit/`.

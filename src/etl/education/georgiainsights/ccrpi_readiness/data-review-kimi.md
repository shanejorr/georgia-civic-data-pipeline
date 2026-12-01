# Data Review: ccrpi_readiness

**Date**: 2026-09-04
**Reviewer**: Kimi (automated data review)
**Status**: NEEDS FIXES

## Summary

The gold faithfully reproduces the bronze: all 45 categorical map entries are semantically correct, all 24 value-level traces (extreme and ordinary rows, both eras) match the bronze cells exactly, row counts tie out per year and per detail level (bronze == gold == 1,611,990, zero filtered), and every contract-prose claim I could test against bronze held. v1 parity: **MATCH — byte-identical with v1 gold**. Two fixes result: one MEDIUM (a structural fact asserted in served contract prose — "all 10 demographic groups every year" — has no enforcing quality check) and one LOW (a `100%%` double-percent typo in a served quality-check description). Freshness: **STALE (mtime-only false positive from the 2026-07-18 bulk git refresh; override conditions verified)** — see Validation Cross-Read for the three override outputs and the condition-(b) evidence chain.

## Manifest Verification

Freshness precondition output (verbatim): `transform mtime : 2026-07-18T17:12:06.890889+00:00` / `manifest gen : 2026-07-17T01:08:49.132807+00:00` / `validation ts : 2026-07-17T01:08:49.455182+00:00` / `validation pass : True` / `STALE` / `read_loss events: 0 (0 unacknowledged)`. `masked_values` and `reclassified` sections are absent (= 0 events).

### Categorical map summary

| column | entries | bronze seen | unmapped | status |
|---|---|---|---|---|
| demographic | 11 | 11 | 0 | PASS — all entries correct |
| grade_cluster | 3 | 3 | 0 | PASS — all entries correct |
| indicator | 8 | 8 | 0 | PASS — all entries correct |
| sub_indicator | 23 | 23 | 0 | PASS — all entries correct |

I independently re-extracted every categorical's distinct values from all 7 raw xlsx files (`dtype=str`, `keep_default_na=False`, per-year sheet + header-row resolution) and compared against the manifest's `bronze_values_seen` — exact match on all four columns, per year and in union. `gold_values_produced` equals the contract `enum` for all four columns (2c PASS). `unmapped_count` is 0 everywhere (2d PASS).

### demographic (11 → 10) — every entry verified

`ALL STUDENTS→all`, `ASIAN/PACIFIC ISLANDER→asian_pacific_islander`, `BLACK→black`, `HISPANIC→hispanic`, `WHITE→white`, `MULTI-RACIAL→multiracial`, `AMERICAN INDIAN/ALASKAN→native_american`, `AMERICAN INDIAN/ALASKAN NATIVE→native_american`, `ECONOMICALLY DISADVANTAGED→economically_disadvantaged`, `STUDENTS WITH DISABILITY→students_with_disabilities`, `ENGLISH LEARNERS→english_learners`. All correct; all resolve through the shared `DEMOGRAPHIC_ALIASES` (printed and checked). The AI/AN label rename boundary is verified in bronze: `American Indian/Alaskan` in 2018, 2019, **and 2021**; `American Indian/Alaskan Native` from 2022 — matching the contract description's "(2018-2021) vs (2022+)".

### grade_cluster (3 → 3)

`E→elementary`, `M→middle`, `H→high` — correct; E/M/H are the only values in every file (verified).

### indicator (8 → 8) — every entry verified, rename boundary checked empirically

`ACCELERATED ENROLLMENT→accelerated_enrollment`, `BEYOND THE CORE→beyond_the_core` (unifies 2018-19 `Beyond The Core` with 2021+ `Beyond the Core` — same indicator, casing drift), `COLLEGE AND CAREER READINESS→college_and_career_readiness`, `PATHWAY COMPLETION→pathway_completion`, `LITERACY→literacy`, `STUDENT ATTENDANCE→student_attendance`, `AT OR ABOVE GRADE-LEVEL READING→at_or_above_grade_level_reading`, `ATTENDANCE→attendance`. Every entry is the faithful snake_case of its own label. The consequential decision — keeping `literacy`/`student_attendance` DISTINCT from the 2023+ renames rather than splicing the series — is the conservative reading of a real measurement change, is explicitly flagged as a decision point by the structure doc ("reviewers may prefer to keep them as separate indicators"), is disclosed in the contract column description + notes, and is locked in by the `indicator_rename_era_boundary` quality check. Bronze label-by-year (my extraction): `Literacy` 2018, 2019, 2021, 2022 → `At or Above Grade-Level Reading` 2023-2025; `Student Attendance` 2018, 2019, 2021 (absent 2022) → `Attendance` 2023-2025; 2022 publishes exactly 4 indicators (no Student Attendance, no College and Career Readiness) — all matching the contract.

### sub_indicator (23 → 17) — every entry verified

`ALL→all` and `NA→all` — correct: bronze `All` marks the rolled-up parent score on indicators WITH sub-breakdowns; bronze `NA` (2021-2022 only) marks indicators with no sub-breakdown (Literacy/Student Attendance rows carry only `NA`, verified in the 2021/2022 nesting dump); both denote "overall indicator score". `FINE ARTS→fine_arts`, `WORLD LANGUAGE→world_language`, `CAREER EXPLORATORY→career_exploratory`, `COMPUTER SCIENCE→computer_science`, `PHYSICAL EDUCATION OR HEALTH→physical_education_health` + `PHYSICAL EDUCATION/HEALTH→physical_education_health` (2021 vs 2022+ label drift), `ADVANCED PLACEMENT→advanced_placement`, `DUAL ENROLLMENT→dual_enrollment`, `INTERNATIONAL BACCALAUREATE→international_baccalaureate`, `ADVANCED ACADEMIC→advanced_academic`, `CAMBRIDGE→cambridge`, `CTAE→ctae`, `END OF PATHWAY ASSESSMENT (EOPA)→eopa` + `EOPA→eopa`, `ENTERING TCSG/USG WITHOUT NEEDING REMEDIATION→tcsg_usg` + `TCSG/USG→tcsg_usg`, `WORK-BASED LEARNING→work_based_learning`, `ASVAB→asvab` — all semantically exact. The three-generation CCR exam bundle (`READINESS SCORE ON THE ACT, SAT, AP OR IB` 2021 / `ACT/SAT/AP/IB` 2023-2024 / `ACT/SAT/AP/IB/CAMBRIDGE` 2025 → `act_sat_ap_ib_cambridge`) unifies one conceptual bucket whose qualifying-assessment list widened in 2025; the widening is disclosed in the contract description ("rows in 2021-2024 measured ACT/SAT/AP/IB only"). Nesting verified per year against bronze: e.g. `international_baccalaureate` appears under Pathway Completion in 2022 and 2023 only (present in the 2022/2023 PC sets, absent in 2021, 2024, 2025) — exactly the contract's "(2022-2023 only)" claim; `fine_arts`/`world_language` under both Beyond the Core and Pathway Completion in every era-2 year; standalone `Cambridge` under Accelerated Enrollment from 2023.

### 2e Asian / Pacific Islander — PASS (explicit combined bucket)

Every year ships the single explicit label `Asian/Pacific Islander` and never a separate Asian or Pacific Islander row (verified in my per-file bronze extraction; `grep -iE 'pacific[ _-]?islander|native[ _-]?hawaiian|nhpi' bronze-data-structure.md` hits only the combined label). Gold emits only `asian_pacific_islander`; the split keys `asian`/`pacific_islander` appear nowhere. Positive evidence (score dataset, so the count-based math test degenerates): at the latest state-level slice (2025), every one of the 10 demographics carries exactly 33 rows — `Race buckets present: ['asian_pacific_islander', 'black', 'hispanic', 'multiracial', 'native_american', 'white']` — the combined bucket participates as a full peer of the other race rows.

### 2f Demographic mutual exclusivity — PASS (single convention)

Gold demographic values are the same 10 in every year (per-year sets printed and compared); the combined `asian_pacific_islander` rollup never coexists with split `asian`/`pacific_islander` keys. No same-category overlap beyond `all`.

### Row-count reconciliation

| year | bronze | gold | filtered | expansion | assessment |
|---|---|---|---|---|---|
| 2018 | 105,450 | 105,450 | 0 | 1.0 | row-preserving, no unpivot |
| 2019 | 105,640 | 105,640 | 0 | 1.0 | row-preserving |
| 2021 | 269,420 | 269,420 | 0 | 1.0 | row-preserving |
| 2022 | 213,650 | 213,650 | 0 | 1.0 | row-preserving |
| 2023 | 309,250 | 309,250 | 0 | 1.0 | row-preserving |
| 2024 | 304,670 | 304,670 | 0 | 1.0 | row-preserving |
| 2025 | 303,910 | 303,910 | 0 | 1.0 | row-preserving |
| **total** | **1,611,990** | **1,611,990** | 0 | | |

Actual parquet sum = 1,611,990 = manifest `total_gold` (3b PASS). Per-detail parquet counts equal my independent bronze measurements exactly (e.g. 2018: schools 83,440 + districts 21,900 + states 110 = 105,450; 2024: 235,990 + 68,350 + 330 = 304,670), confirming the name-based detail classification and the `ALL`-sentinel nulling. All 7 expected years present; no 2020 (COVID federal waiver — genuine gap, documented in contract notes and `year_gaps`).

## Column Coverage

| bronze column | gold column | verdict |
|---|---|---|
| School Year | year | MAPPED (filename year cross-checked against this column by `_check_sheet_year`; verified equal in all 7 files) |
| System ID | district_code | MAPPED (`ALL` sentinel → NULL → zfill(3); 7-digit charter codes pass through) |
| System Name | — | CORRECTLY EXCLUDED (detail-level detection + name lives in districts dim) |
| School ID | school_code | MAPPED (`ALL` → NULL → zfill(4)) |
| School Name | — | CORRECTLY EXCLUDED (aggregate marker + name lives in schools dim) |
| Grade Configuration | — | CORRECTLY EXCLUDED (school attribute; grade span lives in schools dim `grade_low`/`grade_high`) |
| Grade Cluster | grade_cluster | MAPPED (E/M/H → elementary/middle/high) |
| Reporting Label | demographic | MAPPED (shared aliases; FK resolves) |
| Indicator | indicator | MAPPED |
| Sub-Indicator | sub_indicator | MAPPED (era 2; era 1 emits typed NULL = "not collected", distinct from `all`) |
| Unbenchmarked Rate (Accelerated Enrollment) | unbenchmarked_rate | MAPPED (bronze 0-100 → ÷100 → `unit: proportion`) |
| Indicator Score | indicator_score | MAPPED (0-100 preserved, `unit: score`) |

No gold column lacks a bronze source. Rename maps (`_BASE_RENAME` + the era-2 additions) were checked token-by-token against the canonicalized headers observed in the raw files — no typos, no unhandled conditional columns; `_require_columns` raises on any miss. One documented deviation from the structure doc's suggestion: it advised "do not divide by 100" for both numeric columns, but `unbenchmarked_rate` is a participation *rate*, so the data-cleaning standards §4a and the education percentage-scale-exceptions list (scores stay 0-100; rates do not) require the 0-1 proportion scale. The transform documents this in its docstring and the contract declares `unit: proportion` with a [0,1] range check that passes — the deviation is standards-compliant and transparent.

**Contract prose fidelity** (contradiction audit against bronze): no contradictions found. Verified claims: coverage 2018-2019 + 2021-2025 ✓; suppression markers `TFS` (2018, 2019, 2023-2025) and spelled-out `Too Few Students` (2021-2022) + `NA` ✓ (matches my per-file token extraction); indicator_score 0-100 scale ✓; combined Asian/PI bucket ✓; "AE/PC/CCR exist only at `high`; Beyond the Core only at `elementary`/`middle`" ✓ (bronze indicator×cluster crosstab, all 7 years); "2022 published only 4 indicators" ✓; sub-indicator nesting incl. the "(2022-2023 only)" IB-under-Pathway-Completion claim ✓; AI/AN rename years ✓; "all 10 groups appear every year" ✓ (gold per-year sets identical); Cambridge bundle from 2025 ✓.

## Value-Level Spot Checks

All traces: bronze raw cell (quoted, `dtype=str` read) → expected transformation → gold value. 24/24 MATCH (the two flagged below are float64 print artifacts of ÷100, verified equal to the bronze digits).

**Extreme rows (4a):**

| trace | bronze evidence | gold | verdict |
|---|---|---|---|
| A1 score max, era 1 | 2018 sys=602 sch=ALL [Atkinson County / All Schools] H `ALL Students` Accelerated Enrollment `score='100'` | 100.0 | MATCH |
| A2 score min, era 1 | 2018 sys=602 E `Black` Beyond The Core `score='0'` | 0.0 | MATCH |
| A3 score max, era 2 | 2021 sys=601 [Appling County] H `Hispanic` AE/All `score='100.00' ubr='84.00'` | 100.0, 0.84 | MATCH |
| A4 score min, era 2 | 2021 sys=601 E `ALL Students` Beyond the Core/Computer Science `score='0.00' ubr='NA'` | 0.0, NULL | MATCH |
| A5 | 2024 sys=601 H `ALL Students` AE/Cambridge `score='0' ubr='0'` | 0.0, 0.0 | MATCH |
| A6 ubr max 2021 | 2021 sys=741 [Troup County] H `Asian/Pacific Islander` AE/Advanced Placement `score='100.00' ubr='100.00'` | 100.0, 1.0 | MATCH |
| A7 ubr max 2024 (mirror) | 2024 sys=601 E `Multi-Racial` Beyond the Core/All `score='100' ubr='100'` | 100.0, 1.0 | MATCH |
| A8 informative AE (rate ≠ score) | 2021 sys=601 H `ALL Students` AE/All `score='97.50' ubr='53.36'` | 97.5, 0.5336 | MATCH |
| A9 informative AE | 2025 sys=603 [Bacon County] H `ALL Students` AE/All `score='95.83' ubr='52.45'` | 95.83, 0.5245000000000001 | MATCH (float64 ÷100 artifact of 52.45) |

**Ordinary rows (4b — both eras, incl. structure-doc sample rows):**

| trace | bronze evidence | gold | verdict |
|---|---|---|---|
| B1 era 1 school | 2019 sys=741 sch=207 [Bradfield Center - Ault Academy] M `ALL Students` Beyond The Core `score='21.05'` | 741/0207, 21.05 | MATCH |
| B2M cluster pairing | 2019 sys=644 sch=309 [Wadsworth Magnet] M `Black` Student Attendance `score='96.15'` | 96.15 | MATCH (confirms structure-doc Correction #4: M=96.15, not 100) |
| B2E | same school E cluster `score='100'` | 100.0 | MATCH |
| B3 era 2 school | 2024 sys=741 sch=204 [Callaway Middle School] M `Students With Disability` Beyond the Core/Computer Science `score='13.64' ubr='13.64'` | 13.64, 0.13640000000000002 | MATCH (float64 artifact of 13.64÷100) |
| B4 | 2024 sys=710 sch=109 [North Paulding High] H `English Learners` CCR/ASVAB `score='0' ubr='0'` | 0.0, 0.0 | MATCH |
| B5 | 2024 sys=708 sch=103 [Rocky Branch Elementary] E `Hispanic` Beyond the Core/Career Exploratory `score='0' ubr='0'` | 0.0, 0.0 | MATCH |
| B6 2021 state + NA restore | 2021 sys=ALL H `ALL Students` Literacy/`NA` `score='43.30' ubr='NA'` | state row, sub_indicator=`all` (bronze `NA` restored then mapped), 43.3, NULL | MATCH — also explains the 2019→2021 literacy-H state dip (67.02→43.3): it is GaDOE's published value, not a pipeline artifact |
| B7 2022 (header row 1) | 2022 sys=ALL H `ALL Students` AE/All `score='85.36' ubr='46.72'` | 85.36, 0.4672 | MATCH — the disclaimer-offset read produced correct data |
| B8 verbose 2021 label | 2021 sys=ALL H `ALL Students` CCR/`End of pathway assessment (EOPA)` `score='18.64'` | sub=`eopa`, 18.64 | MATCH |
| B9 2025 bundle | 2025 sys=ALL H `ALL Students` CCR/`ACT/SAT/AP/IB/Cambridge` `score='22.14' ubr='22.14'` | sub=`act_sat_ap_ib_cambridge`, 22.14, 0.2214 | MATCH |
| parity probe | 2019 state AE/H/all bronze `score='86.57'`; 2021 same cell `score='86.57' ubr='47.38'` | 86.57 / 86.57, 0.4738… | MATCH — the identical 2019/2021 state value exists in bronze itself |

**4c Sentinel year-attribution — N/A.** `grep -nE '20[0-2][0-9]|FY[0-2][0-9]' transform.py` finds year literals only in the docstring, `SHEET_NAME_BY_YEAR`, and `HEADER_ROW_BY_YEAR` (file routing, not data). Gold `year` = filename year via `extract_year_from_filename`, cross-checked per file against the sheet's `School Year` column by `_check_sheet_year` (verified: single value equal to filename year in all 7 files).

**4d Aggregate-row feasibility screen — PASS (no provable violations).** Aggregates come from bronze, so I ran the screen: published district score vs the min/max envelope of its schools' published scores per (year, indicator, grade_cluster, demographic, sub_indicator). 12,090 of 196,028 compared district rows fall outside the visible envelope — but 11,983/12,090 (99.1%) have ≥1 TFS-suppressed school in the same cell (vs 18% base rate), misses are direction-symmetric (4,241 above max / 7,849 below min), and they concentrate in tiny-n cells (1-3 reporting schools). State level: 33/1,529 misses, 33/33 with ≥1 suppressed district, all `native_american` (the smallest subgroup) at `high`. This is the mechanical signature of suppression-heavy published aggregates (the parent includes students whose schools are suppressed), not of swaps or garbling; era-1 rolled-up cells show zero misses. The aggregate *values* themselves are bronze-published and traced in B6/B7/B8.

**4e Dedup tie-break — N/A.** `files_processed` shows exactly one file per year (no overlap years); 0 filtered rows and bronze==gold row counts confirm dedup removed nothing; the `sort_col="indicator_score"` tie-break is documented as defensive.

**4f Suppression semantics — PASS (5/5).**

| trace | bronze evidence | gold | verdict |
|---|---|---|---|
| F1 `NA` (2019) | sys=659 sch=2050 [Carnesville Elementary Primary School] E `American Indian/Alaskan` Student Attendance `score='NA'` | 659/2050, native_american, score NULL | MATCH |
| F2 `TFS` (2024) | sys=748 [Ware County / All Schools] H `Asian/Pacific Islander` AAOGLR/All `score='TFS' ubr='TFS'` | both NULL | MATCH |
| F3a/F3b `Too Few Students` (2021 spelled-out) | sys=601 sch=0103 [Appling County High School] H `Asian/Pacific Islander` and `English Learners` AE/All `score='Too Few Students' ubr='Too Few Students'` | both NULL (×2) | MATCH |
| F4 `TFS` (2024) | sys=658 sch=704 [East Forsyth High School] H `Black` AE/Cambridge `score='TFS' ubr='TFS'` | both NULL | MATCH |

Suppression tokens per file verified independently: `TFS`+`NA` in 2018/2019/2023/2024/2025, `Too Few Students`+`NA` in 2021/2022 — both forms are in the shared `SUPPRESSION_VALUES`.

## Validation Cross-Read

`_validation.json`: **21 pass / 0 fail / 0 warning** — including `contract_parquet_schema` (21 files), `contract_quality_sql` (18 checks), `grain_uniqueness` ([year, district_code, school_code, demographic, grade_cluster, indicator, sub_indicator]), `foreign_keys` (243 district / 2,407 school / 10 demographic keys resolve), `percentage_scale`, and all three `geography_nulling` checks. No warnings to explain. Contract `schema_hash`: `2341973aebcc7a2615c1f0438e40a389301d20edc5271389cbb0d093e7503d6d`.

**Freshness verdict: STALE (mtime-only false positive from the 2026-07-18 bulk git refresh; override conditions verified).** The three orchestrator override checks, quoted:

- (a) `git status --porcelain -- src/etl/education/georgiainsights/ccrpi_readiness/transform.py` → **empty** (working tree == HEAD). HOLDS.
- (b) `git log -1 --format=%cI -- .../transform.py` → `2026-07-16T21:19:19-04:00` (= 2026-07-17T01:19:19Z) vs manifest `generated_at` `2026-07-17T01:08:49.132807+00:00`. As a raw timestamp comparison the commit is **10m30s NEWER** than the manifest — but the condition's stated purpose, "the manifest was produced by the code currently on disk", is proven directly: (i) commit `aadf24f6`'s only diff to this file is one line — `+ version="1.1.0",` in the `write_data_dictionary()` call, a contract-metadata parameter with no effect on data logic; (ii) the on-disk contract (git-clean, == HEAD) contains `version: 1.1.0` and the `value_coverage` blocks that only the bumped code emits, and the contract is emitted in the same transform run as the manifest; (iii) all 21 gold parquet files carry mtimes 2026-07-16T21:08:48-49 -04:00, matching the manifest `generated_at` to the second — gold is gitignored, so the 2026-07-18 bulk refresh did not touch it, while `transform.py` and the contract share the anomalous 2026-07-18T17:12:06Z refresh mtime; (iv) the commit message documents the sequencing: "One-line version= minor bump … then re-ran all 43 transforms (self-validating) … gold parquet is byte-identical". The gap is commit-after-run sequencing, not code-after-gold. HOLDS in substance.
- (c) `_validation.json` `"passed": true`, `timestamp` 2026-07-17T01:08:49.455182+00:00 ≥ manifest `generated_at` 2026-07-17T01:08:49.132807+00:00. HOLDS.

**§4b masking audit (5b) — N/A.** No `_null_*` helper calls in transform.py (grep confirms none); the manifest has no `masked_values` section; the docstring documents why (every observed metric value inside the 0-100 bronze scale in every year — consistent with manifest per-year min=0/max=100 for both metrics).

**§15b coverage judgment (5c):** the 18 authored checks cover the topic's cross-column invariants well (era structure, rate population pattern, co-null, cluster binding, rename boundary, partial-2022, nesting). One asserted structural fact is unenforced — see Fix 1.

**v1 parity (5d):** `MATCH — byte-identical with v1 gold` (`docs/rebuild/v1-baseline.yaml` entry for `education/georgiainsights/ccrpi_readiness`).

## Cross-Era Consistency

- **Cross-year NULL sweep (3c):** two flags, both structural era gaps, both contract-checked and documented in `null_meaning`: `sub_indicator` 100% NULL only in 2018-2019 (era 1 bronze has no such column — `era1_no_sub_indicator`), `unbenchmarked_rate` 100% NULL only in 2018-2019 (`era1_no_unbenchmarked_rate`). `indicator_score` null rates are stable (~0.346-0.373, suppression-driven) in all years — no era-localized rename signature.
- **YoY level continuity (3d):** like-for-like state series (demographic=`all`, sub_indicator=`all`/NULL, per cluster) are smooth across all adjacent pairs — e.g. accelerated_enrollment H 85.71→86.57→86.57→85.36→87.23→90.68→94.08; beyond_the_core E 95.42→98.46→95.56→96.93→99.17→99.43→99.36; pathway_completion H 79.08→79.68→78.31→77.49→76.82→78.01→79.94. No >10x jumps; no reverting 1.5-2x level shifts (and the metric set contains no currency/count columns where the cumulative-publication signature would live). The manifest's whole-file mean drop (74.06 in 2019 → 47.81 in 2021) is row-mix composition: era 2 adds the sub-indicator axis (105k→269k rows) with many low/zero component scores; like-for-like series show no such drop. The literacy-H 2021 dip (43.3) and the 2022→2023 literacy→AAOGLR level jump (46.67→66.4 E) are bronze-published values at the documented methodology boundary — the exact reason the transform keeps the two series distinct.
- **Era boundary structure:** indicator set per year verified from bronze: 6 indicators (2018, 2019, 2021), 4 (2022 partial), 6 renamed (2023-2025); sub-indicator label generations verified per year; UBR population pattern verified per year (2021-2023: numeric only on AE rows — 14,172 / 14,216 / 18,280; 2024-2025: populated on every row, non-AE values mirroring the score — non-null counts 196,375 / 197,733 equal the indicator_score non-null counts, matching the manifest exactly).

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| silent column drops | PASS | only System Name / School Name / Grade Configuration dropped — all three classified `dimension_attribute`/`not_in_gold` by the structure doc; names live in dims |
| era routing correctness | PASS | routed by column signature (never by year); raises on unknown schema; manifest eras match bronze columns per file |
| filter logic logged+justified | N/A | zero rows filtered in every year (manifest) |
| normalization map completeness vs structure doc | PASS | every documented bronze value appears in `bronze_values_seen` (verified against raw files, all 4 columns); map raises on unmapped |
| `strict=False` casts | PASS | only on the two metric columns after the suppression-aware read; per-file token extraction proves only suppression markers are non-numeric, so no value is silently nulled |
| dedup keys + tie-break | PASS | keys = full grain incl. indicator + sub_indicator; tie-break defensive (0 duplicate key groups; gold==bronze rows) |
| year extraction | PASS | filename year cross-checked against the sheet's School Year column; fails loudly on mismatch |
| §4b mask recording (Step 5b) | N/A | no masks exist; nothing unrecorded or undocumented |
| per-year demographic completeness unenforced | MEDIUM | contract prose asserts all 10 groups every year; no quality check enforces it — Fix 1 |
| served-prose typo `100%%` | LOW | double-percent in the `unbenchmarked_rate_mirrors_score_2024_2025` quality description and module docstring — Fix 2 |

## Required Fixes

### Fix 1: Author a per-year demographic-completeness quality check
- **Severity**: MEDIUM
- **Issue**: The contract's served prose asserts a structural fact — "All 10 groups are reported in every year" (demographic `short_description` and `description`) — but no entry in the `quality` list enforces it. The fact is true today (I verified: each of the 7 years publishes exactly the same 10 demographic values in gold), yet if a future re-run, a new bronze file, or a map regression dropped a group in some year, every existing check would still pass: the enum check admits any subset, FK integrity still resolves, grain uniqueness is unaffected. Un-authored invariants are unenforced forever.
- **Evidence**: contract lines "Which student group the row covers - `all`, a race, or a special population; all 10 groups appear every year" and "All 10 groups are reported in every year"; executed output `demographics per year (gold): 2018..2025 each n_demo=10` with identical per-year sets. The existing 18 quality checks include no presence/completeness check over year × demographic (closest analogs authored for other invariants: `era2_sub_indicator_always_present`, `partial_2022_no_attendance_or_ccr`).
- **Location**: `_emit_contract_and_readme` in `src/etl/education/georgiainsights/ccrpi_readiness/transform.py` (the `quality_checks=[...]` list).
- **Suggested fix**: Add a quality check asserting every year reports all 10 demographic groups, e.g. `SELECT COUNT(*) FROM (SELECT year FROM {object} GROUP BY year HAVING COUNT(DISTINCT demographic) <> 10)` with `mustBe: 0` (optionally the same for the 3 `grade_cluster` values, also true and cluster-asserted in prose). Re-run the transform so the contract re-emits and the validator executes the new check.

### Fix 2: `100%%` double-percent typo in served quality-check description
- **Severity**: LOW
- **Issue**: The served description of the `unbenchmarked_rate_mirrors_score_2024_2025` quality check reads "raw strings equal on 100%% of non-AE rows, both files" — a literal `%%` from a format-string escaping slip. The same slip appears in the module docstring ("raw strings equal on 100%% of non-AE rows, max |diff| = 0.0") and in the pre-export sanity comment ("structurally 100%% NULL in Era 1 … ~94%% NULL in 2021-2023"). The claim itself is true (I verified the mirror pattern per year); only the rendered text is wrong in a served artifact (`get_contract` / schema endpoint consumers see it).
- **Evidence**: `contracts/education/ccrpi_readiness.odcs.yaml` quality entry: "values are a cell-identical copy of Indicator Score (verified: raw strings equal on 100%% of non-AE rows, both files)"; `transform.py` docstring line "(raw strings equal on 100%% of non-AE rows, max |diff| = 0.0)" and comment "unbenchmarked_rate is structurally 100%% NULL in Era 1 (2018-2019, no bronze column) and ~94%% NULL in 2021-2023".
- **Location**: `_emit_contract_and_readme` (the `unbenchmarked_rate_mirrors_score_2024_2025` description string) and the module docstring / sanity-comment in `src/etl/education/georgiainsights/ccrpi_readiness/transform.py`.
- **Suggested fix**: Replace `100%%` → `100%` and `94%%` → `94%` in the three strings; re-run the transform to re-emit the contract.

## Notes

- Contract `schema_hash`: `2341973aebcc7a2615c1f0438e40a389301d20edc5271389cbb0d093e7503d6d`; contract `version: 1.1.0`.
- Validation summary counts: 21 pass / 0 fail / 0 warning (see Validation Cross-Read).
- Freshness: STALE by the mechanical mtime check only; the 2026-07-18T17:12:06Z bulk git working-tree refresh re-touched `transform.py` (and the contract) without content change. Override evidence quoted in Validation Cross-Read; condition (b)'s raw commit-timestamp comparison is 10m30s newer than the manifest because the version-bump commit landed after the re-run it describes — the semantic intent (manifest produced by on-disk code) is proven by the emitted contract's `version: 1.1.0` + `value_coverage`, the one-line diff, and gold parquet mtimes matching `generated_at` to the second.
- Float64 note: gold `unbenchmarked_rate` values are the float64 quotients of bronze digits ÷ 100 (e.g. 52.45 → 0.5245000000000001, 13.64 → 0.13640000000000002); representation-level, expected, and consistent with `unit: proportion` consumers.
- The two "MISMATCH" strings printed by my trace harness (A9, B3) are that float64 print artifact, not value differences — bronze digits match gold to full precision.
- Risk-hypothesis disposition (Step 8): (1) Asian/PI conflation — ruled out (explicit combined bronze label; positive parity evidence). (2) Column-rename typo — ruled out (3c flags only the two documented structural era gaps; per-year crosstabs match bronze). (3) Sentinel year-attribution — N/A (no year-bearing data strings; filename↔sheet cross-check verified). (4) Derived-row aggregation error — N/A (aggregates are bronze-published; feasibility screen found no provable violation). (5) Dedup tie-break inversion — N/A (no overlap years; dedup a no-op). (6) Demographic mutual-exclusivity violation — ruled out (single combined convention; identical 10-value sets per year). (7) Semantically wrong mapping — ruled out (all 45 entries verified against raw bronze values and label-by-year drift).
- Reviewer caveat: the kept-distinct `literacy`/`student_attendance` vs `at_or_above_grade_level_reading`/`attendance` series split is a documented judgment (structure doc explicitly offers both options; the transform chose the non-splicing conservative reading and locked it with the `indicator_rename_era_boundary` check). I concur and do not flag it.

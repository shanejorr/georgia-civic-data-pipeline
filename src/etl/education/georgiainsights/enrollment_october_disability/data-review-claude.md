# Data Review: enrollment_october_disability

**Date**: 2026-09-05
**Reviewer**: Claude (automated data review)
**Status**: PASS

## Summary

Gold is a faithful, value-exact tidy unpivot of the 13 bronze District CSVs: every per-year maximum (13/13), three minimum rows, five full 17-cell district blocks (85 cells, including two of the blank-name state schools and an all-suppressed charter), and four rows of the *live* GaDOE report fetched today all match gold cell-for-cell, and the per-year suppressed-cell counts in bronze equal the manifest's per-year NULL counts exactly (13/13 years). All 17 `demographic` map entries were verified semantically against the GaDOE report's own LEGEND (retrieved 2026-09-05 from `fte_pack_swd_enroll_pub.display_allsystem?p_fiscal_year=20261`): `BL = Blind`, `HH = Hard of Hearing`, `VI = Visual Impairment`, `DB = Deafblind` — so today's two renames (`HH -> hard_of_hearing`, `BL -> blind`) are correct and the served contract prose (v3.0.0) contradicts nothing in the bronze doc. v1 parity **DIFFERS**, fully explained by three intentional served-name changes (column standardisation 2026-06-24, the `hard_of_hearing` rename and the `blind` rename today) with the row count (48,246) unchanged from v1. No Required Fixes and no judgment calls.

## Manifest Verification

**Freshness note.** The mtime gate printed `STALE` (transform.py 21:51:37Z vs manifest 21:45:40Z). This is a git artefact, not a content change: the reflog shows `checkout staging->main`, `merge staging`, `checkout main->staging` at 17:51:37 local, which rewrote transform.py and the contract with identical mtimes (5 ms apart); the transform's last content commit `7b754201` was at 17:48:53, *after* the 17:45:40 run; `git status` is clean; and the gold hash captured by `/approve-topic` at 17:48:53 (`4ac73b3b`, `7d4ea15c…`) equals the current gold hash, so the parquet on disk is the run that was approved. The contract on disk (== git HEAD) carries the transform's exact `limitations`/`description`/`version: 3.0.0` strings. Review proceeded on that basis; a no-op re-run would make the mtime gate green again. `_validation.json`: `passed: true`, 19 pass / 0 fail / 0 warning. Manifest has no `read_loss`, `masked_values`, or `reclassified` section (zero events).

### Categorical map table

| Column | Entries | Bronze seen | Unmapped | Status |
|---|---|---|---|---|
| `demographic` | 17 | 17 (`AUT, BL, D, DB, EBD, HH, MID, MoID, OHI, OI, PID, SDD, SI, SID, SLD, TBI, VI`) | 0 | PASS — `gold_values_produced` == contract `enum` (17 == 17) == demographics-dimension `disability` category (17 rows, labels "Blind", "Hard of Hearing", …) |

**2a Completeness.** The bronze doc's category table lists exactly the 17 codes above; `bronze_values_seen` has all 17 and nothing else. No documented value went unseen. PASS.

**2b Correctness — every entry, checked against the GaDOE LEGEND fetched today** (`AUT = Autism Spectrum Disorder, BL = Blind, D = Deaf, DB = Deafblind, EBD = Emotional and Behavioral Disorder, HH = Hard of Hearing, MID = Mild Intellectual Disability, MoID = Moderate Intellectual Disability, OHI = Other Health Impairment, OI = Orthopedic Impairment, PID = Profound Intellectual Disability, SDD = Significant Development Delay, SI = Speech-Language Impairment, SID = Severe Intellectual Disability, SLD = Specific Learning Disability, TBI = Traumatic Brain Injury, VI = Visual Impairment`; the legend also reads "Student count less than 10 students" for the blank/`*` cells):

| Bronze | Gold `demographic` | Dimension label | Correct? |
|---|---|---|---|
| AUT | `autism` | Autism | Yes — Autism Spectrum Disorder |
| BL | `blind` | Blind | Yes — legend `BL = Blind`; low vision is *not* here (it is VI). Renamed from `blind_low_vision` today (v3.0.0) — correct. |
| D | `deaf` | Deaf | Yes |
| DB | `deaf_blind` | Deaf-Blind | Yes — legend `DB = Deafblind` |
| EBD | `emotional_behavioral_disorder` | Emotional/Behavioral Disorder | Yes |
| HH | `hard_of_hearing` | Hard of Hearing | Yes — legend `HH = Hard of Hearing`. Renamed from `hospital_homebound` today (v2.0.0) — correct; corroborated in-data by the Deaf-school swaps (7991895: 2018 `D=55, HH=*` -> 2019 `D=*, HH=57`, traced below). |
| MID | `mild_intellectual_disability` | Mild Intellectual Disability | Yes |
| MoID | `moderate_intellectual_disability` | Moderate Intellectual Disability | Yes |
| OHI | `other_health_impairment` | Other Health Impairment | Yes |
| OI | `orthopedic_impairment` | Orthopedic Impairment | Yes |
| PID | `profound_intellectual_disability` | Profound Intellectual Disability | Yes |
| SDD | `significant_developmental_delay` | Significant Developmental Delay | Yes — legend spells it "Significant Development Delay"; GaDOE Rule 160-4-7-.05 uses "Developmental". Same category. |
| SI | `speech_language_impairment` | Speech-Language Impairment | Yes |
| SID | `severe_intellectual_disability` | Severe Intellectual Disability | Yes |
| SLD | `specific_learning_disability` | Specific Learning Disability | Yes |
| TBI | `traumatic_brain_injury` | Traumatic Brain Injury | Yes |
| VI | `visual_impairment` | Visual Impairment | Yes |

No collisions (17 in -> 17 out). **2c** contract enum identical to `gold_values_produced`. **2d** `unmapped_count: 0`.

**2e Asian/PI (Risk 1): N/A.** `demographic` carries only the 17 disability buckets — no `asian`, no `pct_asian` column, no race axis. Script output: `GUARD: no demographic==all state row` (expected: this topic has neither state rows nor an `all` row); `NO_NHPI_LABEL_IN_BRONZE`.

**2f Mutual exclusivity (Risk 6): PASS — single convention.** The 17 values are single-primary-exceptionality buckets (`deaf_blind` is its own IDEA/GaDOE category, not a rollup of `deaf` + `blind`); there is no `all` row and no rollup key. Sweep of every education gold file: zero rows still carry `hospital_homebound` or `blind_low_vision`.

### Row-count reconciliation

| Year | Bronze rows | Bronze rows (structure doc) | Filtered | Gold rows | Expansion | Bronze `*` cells | Gold NULL `num_students` |
|---|---|---|---|---|---|---|---|
| 2014 | 201 | 201 | 0 | 3,417 | 17.0 | 2,022 | 2,022 |
| 2015 | 201 | 201 | 0 | 3,417 | 17.0 | 2,018 | 2,018 |
| 2016 | 206 | 206 | 0 | 3,502 | 17.0 | 2,086 | 2,086 |
| 2017 | 209 | 209 | 0 | 3,553 | 17.0 | 2,125 | 2,125 |
| 2018 | 213 | 213 | 0 | 3,621 | 17.0 | 2,202 | 2,202 |
| 2019 | 213 | 213 | 0 | 3,621 | 17.0 | 2,209 | 2,209 |
| 2020 | 216 | 216 | 0 | 3,672 | 17.0 | 2,244 | 2,244 |
| 2021 | 222 | 222 | 0 | 3,774 | 17.0 | 2,336 | 2,336 |
| 2022 | 223 | 223 | 0 | 3,791 | 17.0 | 2,356 | 2,356 |
| 2023 | 227 | 227 | 0 | 3,859 | 17.0 | 2,390 | 2,390 |
| 2024 | 235 | 235 | 0 | 3,995 | 17.0 | 2,521 | 2,521 |
| 2025 | 235 | 235 | 0 | 3,995 | 17.0 | 2,522 | 2,522 |
| 2026 | 237 | 237 | 0 | 4,029 | 17.0 | 2,567 | 2,567 |
| **Total** | **2,838** | **2,838** | **0** | **48,246** | **17.0** | **29,598** | **29,598** |

Assessment: expansion is exactly 17.0 in every year (one row per district x 17 categories — the unpivot), nothing filtered, all 13 expected years present with no gaps, and the actual parquet row count (48,246, `districts.parquet` only — no `states`/`schools` files) equals manifest `total_gold`. The bronze `*`-cell count per year equals the gold NULL count per year in all 13 years, so suppression -> NULL is lossless and nothing else became NULL. Bronze also contains zero literal `0` cells in any year (48,246 cells scanned), confirming the contract's "the source never publishes a 0" claim.

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| filename `Year{YYYY}-1` (+ preamble line 2 cross-check) | `year` (Int32) | MAPPED — preamble year verified equal to filename year for every file (transform raises otherwise) |
| `System ID` | `district_code` (Utf8, zfill(3)) | MAPPED — lengths in gold are exactly {3, 7}; shape guarded by `^(\d{3}|\d{7})$` |
| — (none in bronze) | `school_code` | CORRECTLY ADDED as always-NULL per education key-column convention; contract check `school_code_always_null` |
| `System Name` | — | CORRECTLY EXCLUDED — dimension attribute (districts dim; the three blank-name IDs 7991893/4/5 resolve there: FK check "all 252 keys resolve") |
| `AUT` … `VI` (17 headers, whitespace-stripped) | `demographic` (unpivot variable, mapped 1:1) | MAPPED |
| `AUT` … `VI` (17 cell values) | `num_students` (Int64; `*` -> NULL) | MAPPED |

No gold column lacks a bronze origin. The bronze doc's Gold Schema Classification table still names the gold columns `disability_category` / `student_count` (the pre-2026-06-24 names); the doc's own Corrections section already uses `demographic`, so this is a stale table, not a coverage gap (see Notes).

**Contract prose fidelity (served text vs bronze doc) — no contradictions.** Checked: year range 2014-2026 and the "2026 = October 2025" gloss (bronze preamble: `"October 7, 2025 (FTE 2026-1)"`; 2014: `"October 1, 2013 (FTE 2014-1)"`); suppression scheme (`*` only, threshold "below 10, possibly zero" — matches the Corrections and the live legend "Student count less than 10 students"); no percentage scale (counts only); demographic convention (17 disability buckets, no race axis, no `all`); `not_in_gold` claims (no state/school rows — verified: every `System ID` is 3 or 7 digits, no sentinel); `deaf_blind` 100% suppressed every year (bronze: `DB` `*` in 201/201 … 237/237 rows, 13/13 years); the three state schools present only 2014-2019 (bronze rows for 7991893/4/5 exist 2014-2019 with blank names, absent 2020+). The `HH`/`BL` descriptions match the legend. The formerly un-served `notes=` caveats now ride the served `limitations` (verified in the emitted contract).

## Value-Level Spot Checks

All bronze quotes are the raw CSV lines (row 5 header, whitespace as in source: `System ID, System Name, AUT,  BL,  D,  DB,  EBD,  HH,  MID,  MoID, OHI,  OI,  PID,  SDD,  SI,  SID,  SLD,  TBI,  VI `).

### 4a Extreme rows (first)

Per-year maximum of `num_students` — all 13 are Gwinnett County (`System ID` 667), `SLD` column:

| Year | Bronze `SLD` | Gold `num_students` (667, `specific_learning_disability`) | Verdict |
|---|---|---|---|
| 2014 | `7480` | 7480 | MATCH |
| 2015 | `8071` | 8071 | MATCH |
| 2016 | `8611` | 8611 | MATCH |
| 2017 | `9148` | 9148 | MATCH |
| 2018 | `9631` | 9631 | MATCH |
| 2019 | `10095` | 10095 | MATCH |
| 2020 | `10526` (global max) | 10526 | MATCH |
| 2021 | `10378` | 10378 | MATCH |
| 2022 | `10479` | 10479 | MATCH |
| 2023 | `10358` | 10358 | MATCH |
| 2024 | `10162` | 10162 | MATCH |
| 2025 | `9977` | 9977 | MATCH |
| 2026 | `10040` | 10040 | MATCH |

Global minimum is 10 (579 gold rows; contract floor check passes). Traced three: 2014 Bacon County 603 `EBD='10'` -> gold 10 MATCH; 2020 Atkinson County 602 `AUT='10'` -> 10 MATCH; 2026 Appling County 601 `SID='10'` -> 10 MATCH. Gold `num_students` range 10..10526, `district_code` lengths {3, 7} — no unit/scale/column-swap signature.

### 4b Ordinary entity traces (single era; five entities, all 17 cells each)

- **2026, 601 Appling County** — bronze line `"601","Appling County","35","*","*","*","46","*","16","11","71","*","*","63","69","10","170","*","*"` -> gold (17 rows, `school_code` NULL): autism 35, blind NULL, deaf NULL, deaf_blind NULL, EBD 46, hard_of_hearing NULL, MID 16, MoID 11, OHI 71, OI NULL, PID NULL, SDD 63, SI 69, SID 10, SLD 170, TBI NULL, VI NULL. **All 17 MATCH.** The live GaDOE report row for 601 (fetched today) reads `35 | | | | 46 | | 16 | 11 | 71 | | | 63 | 69 | 10 | 170 | | ` — identical.
- **2026, 667 Gwinnett County** — `"667","Gwinnett County","5384","21","58","*","607","112","614","405","2287","79","23","3725","2667","182","10040","33","37"` -> gold autism 5384, blind 21, deaf 58, deaf_blind NULL, EBD 607, hard_of_hearing 112, MID 614, MoID 405, OHI 2287, OI 79, PID 23, SDD 3725, SI 2667, SID 182, SLD 10040, TBI 33, VI 37. **All 17 MATCH.** (BL 21 and VI 37 are the values the bronze doc quotes from the live report for Gwinnett.)
- **2014, 7991893 (blank name; Atlanta Area School for the Deaf per districts dim)** — `"7991893","","*","*","155","*","*","*","13","*","*","*","*","*","*","*","*","*","*"` -> gold deaf 155, MID 13, all other 15 NULL. **All 17 MATCH.** Row kept despite the blank name; FK resolves.
- **2019, 7991895 (blank name; Georgia School for the Deaf)** — `"7991895","","*","*","*","*","*","57","*","*","*","*","*","*","*","*","*","*","*"` -> gold hard_of_hearing 57, all other 16 NULL. **All 17 MATCH.** This is the `D`/`HH` flip (2018 `D=55, HH=*`) that corroborates HH = Hard of Hearing at a school for the deaf.
- **2026, 662 Glascock County** — `"662","Glascock County","*","*","*","*","*","*","*","*","25","*","*","12","13","*","21","*","*"` -> gold OHI 25, SDD 12, SI 13, SLD 21, other 13 NULL. **All 17 MATCH.**

Live-report cross-checks (2026, four more districts from the report fetched today): 755 Whitfield (`378, -, -, -, 30, 10, 64, 18, 374, -, -, 201, 220, -, 929, -, -`), 761 Atlanta Public Schools (`1,264 … 2,189, 11, 10`), 604 Baker (`OHI 14, SLD 22`, rest blank), 752 Webster (all blank) — **all MATCH gold** (blanks -> NULL).

### 4c Sentinel year-attribution (Risk 3): PASS

Year comes from the filename regex `Fiscal Year(\d{4})-1 District\.csv$` and the transform raises unless preamble line 2 carries the same year. Quoted preambles: 2014 `FTE Enrollment by Disability - Fiscal Year 2014-1 Data Report | "October 1, 2013 (FTE 2014-1)"`; 2020 `… Fiscal Year 2020-1 … "October 1, 2019 (FTE 2020-1)"`; 2026 `… Fiscal Year 2026-1 … " October 7, 2025 (FTE 2026-1)"`. Gold `year` for those files is 2014/2020/2026 — the FTE year inside the string, which is the documented convention (school year ending in that year). The only other year literals in transform.py are docstring/contract prose.

### 4d Aggregate-row reconciliation (Risk 4): N/A

Bronze publishes district rows only — no state row, no school rows — and the transform derives none (gold has only `districts.parquet`; `geography_nulling` and `school_code_always_null` pass). Neither the derived-sum test nor the feasibility screen has a parent row to test against. The state-total caveat (district sums undercount because suppressed cells contribute nothing) is served in `limitations`.

### 4e Dedup tie-break (Risk 5): N/A

One file per year, no overlap years (`files_processed`: 13 files, 13 distinct years). `assert_no_natural_key_collisions` runs before dedup and found zero duplicates (bronze has no duplicate `System ID` within any file).

### 4f Suppression semantics: PASS

Single marker `*` -> NULL, traced above (Glascock `AUT='*'` -> NULL; 7991893 fifteen `*` cells -> fifteen NULLs). Whole-population evidence: per-year bronze `*` counts equal gold NULL counts in all 13 years (table above), and the `no_suppression_markers` validator check passes. The transform's digits-or-`*` conformance guard (`^(\*|\d+)$`) guarantees `strict=False` can coerce nothing else.

## Validation Cross-Read

`_validation.json` 2026-09-05T21:45:40Z — **passed: true; 19 pass, 0 fail, 0 warning**. `contract_parquet_schema` (13/13 files), `contract_quality_sql` (6/6), `grain_uniqueness` (`year, district_code, school_code, demographic`), `foreign_keys` (district_code -> districts: all 252 keys; demographic -> demographics: all 17 keys; school_code: no populated keys) all pass. Contract `schema_hash`: `12b4db534db42ba58a3efa248df57ac8c049ab7af5270b4fbc9691a4d1460195`; version 3.0.0.

**5b §4b masking audit: PASS — no masks.** `grep '_null_|masked_values|record_mask'` in transform.py finds no masking helper; the manifest has no `masked_values` section; suppression -> NULL is §8 handling and is documented in `num_students.description`, `null_meaning`, and `null_semantics` (`suppressed_to_null: true, zero_is_real: true`). The `count` unit gives the `>= 0` range guard and the authored floor check gives `>= 10`.

**5c §15b coverage judgment: adequate.** Bronze has no total column, no hierarchy, and a single metric, so partition-sum / component-total / co-null invariants are inapplicable (the transform docstring records this). The three structural facts that do hold are authored: `school_code_always_null`, `district_block_complete_17_categories` (exact 17-row block per district-year), `num_students_respects_suppression_floor` (`< 10` count must be 0); plus the emitted `non_empty`, enum, and non-negative checks. `deaf_blind` being always-NULL is a data fact, not an invariant (a district could legitimately report 10+), so it is correctly documented in `limitations` rather than enforced.

**5d v1 parity — output verbatim:**

```
DIFFERS from v1
  v1:  da815d7e588c88112301982bc75bb5c6baa5d8c91d5f0319336b6f39e88da72a
  now: 7d4ea15c9fa209fc35ca22fb7efd8036e4ee141a0813bef6a2d876dee53c853d
```

Explained — three intentional served-name changes, no value change: (1) `38f21e24` 2026-06-24 "standardize dataset & column names" renamed `disability_category -> demographic` and `student_count -> num_students` (v1 transform at `v1-pipeline` declares `STANDARD_COLUMNS` with `disability_category`/`student_count`; hash `da815d7e -> 6ca3fa6b`); (2) `3599dad8` today 17:14 `hospital_homebound -> hard_of_hearing` (`6ca3fa6b -> 2d000bc7`); (3) `7b754201` today 17:48 `blind_low_vision -> blind` (`2d000bc7 -> 7d4ea15c`, the current approved hash). The v1 review's own table records 48,246 gold rows — identical to today's 48,246 — and v1's pipeline was the same unpivot with `strict=False` cast, so values are unchanged; only two enum strings and two column names differ.

## Cross-Era Consistency

Single era (2014-2026), byte-identical post-strip headers in all 13 files (`bronze_columns` identical in every `files_processed` entry) — no overlap years, no era boundary. Cross-year NULL sweep: `num_students` null share 0.592 -> 0.637, monotone-ish drift as small charters multiply (no ~100%-NULL year — Risk 2 ruled out); `school_code` 100% NULL in every year by design (contract-checked). Year-over-year district-sum continuity per category: no >10x jump anywhere; the one >1.5x shift is `blind` 2016 -> 2017 (87 -> 56, x0.64), which is in bronze itself — the number of districts publishing a non-suppressed `BL` fell from 5 to 2 that year (bronze `BL` published/sum: 2016 5/87, 2017 2/56, 2018 3/65), a suppression-composition effect on a category with only 2-5 publishing districts, not a transform artefact. Statewide district sums rise smoothly 187,100 (2014) -> 240,858 (2026) with a one-year dip in 2021 (221,999 -> 218,988, the pandemic October count); no cumulative-publication signature. Bronze `HH` sums (843 … 1,003) equal gold `hard_of_hearing` sums in every year.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | Only `System Name` is dropped (dimension attribute); a rename-coverage guard raises if any of the 19 expected bronze columns is missing, so a lost category cannot vanish silently. |
| Era routing correctness | PASS | Single era; `_read_bronze_csv` verifies preamble title and preamble-year == filename-year for every file. |
| Filter logic logged + justified | PASS | No filters; `filtered: 0` every year; empty-file guard only. |
| Normalization map completeness vs structure doc | PASS | 17/17 codes mapped; `replace_strict(default=None)` + manifest `unmapped_count: 0`; map verified against the live GaDOE legend. |
| `strict=False` casts | PASS | Preceded by the `^(\*|\d+)$` cell-conformance guard, so only `*` can coerce to NULL; bronze `*` counts == gold NULL counts, 13/13 years. |
| Dedup keys + tie-break | PASS | Collision guard on the full natural key runs before dedup (zero duplicates); `sort_col="num_students"` tie-break is explicit drift protection only. |
| Year extraction | PASS | Filename regex + preamble cross-check; gold year = FTE year (school year ending in that year), as documented. |
| §4b masks (5b) | PASS | None authored, none needed (no impossible values: min 10, max 10,526, all integers). |

## Notes

- Contract `schema_hash` `12b4db534db42ba58a3efa248df57ac8c049ab7af5270b4fbc9691a4d1460195`, version 3.0.0; validation 19/0/0; manifest 2026-09-05T21:45:40Z; gold 48,246 rows / 13 years / `districts.parquet` only; approved hash `7d4ea15c…` == current gold.
- Independent source evidence used in this review: the live GaDOE "Student Enrollment by Disability" all-systems view for FTE 2026-1 (fetched 2026-09-05 via Tavily), which supplied the LEGEND quoted in §2b and the 601/755/761/604/752 rows cross-checked in §4b. The demographics dimension (rebuilt 21:45:39Z today) carries exactly 17 `disability` rows with labels "Blind" and "Hard of Hearing"; the other 11 categories (race 10, grade 14, …) are intact.
- Freshness gate: `STALE` by mtime only — explained above (git checkout/merge cycle at 17:51:37 rewrote transform.py + contract after the 17:45 run and the 17:48 commit/approval). Content-level consistency (contract text == transform strings, approved gold hash == current gold, clean `git status`) was verified; a no-op re-run of the transform would restore a green mtime gate.
- Non-blocking documentation drift (not a data or served-prose defect): `bronze-data-structure.md`'s "Gold Schema Classification" table and its unpivot snippet still name the gold columns `disability_category` / `student_count`, superseded by `demographic` / `num_students` on 2026-06-24 (the doc's Corrections section already uses `demographic`). Worth refreshing on the next bronze-doc pass.
- Optional wording refinement (LOW, not a contradiction with the bronze doc, so not raised as a fix): the served `summary` says "the 17 IDEA disability categories". Georgia's 17 are GaDOE's state "areas of disability" (the live legend's heading) — an elaboration of IDEA's 13 federal categories (intellectual disability split four ways, blind split from visual impairment, SDD added). The `purpose` already hedges with "GaDOE/IDEA"; the summary could say "17 GaDOE (IDEA-aligned) disability categories" for precision.

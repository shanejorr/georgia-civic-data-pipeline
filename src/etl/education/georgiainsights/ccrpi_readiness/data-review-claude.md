# Data Review: ccrpi_readiness

**Date**: 2026-09-03
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Gold is value-exact against bronze: an independent re-implementation of the mapping reconciled all 1,611,990 rows across the 7 files (2018-2019, 2021-2025) with 0 missing rows, 0 extra rows, 0 `indicator_score` mismatches, and 0 `unbenchmarked_rate` mismatches; every extreme, ordinary, and suppression trace below matches its quoted bronze cell. v1 parity: **MATCH — byte-identical with v1 gold**, and the current gold hash equals the `approved_gold_sha256` in `topic-status.yaml`. All 23 sub-indicator, 8 indicator, 11 demographic, and 3 grade-cluster map entries are semantically correct (verified individually), and the Asian/Pacific Islander bucket is the explicit combined bronze label in every year. Two contract-only fixes are required, neither of which changes a gold byte: the served `purpose` text misattributes `Advanced Academic` to Accelerated Enrollment (bronze nests it only under Pathway Completion in all five Era 2 files, and the contract's own nesting check agrees), and the parent-`all` ≥ sub-component invariant that holds in 100% of Era 2 groups is not authored as a quality check.

## Manifest Verification

| column | entries | bronze seen | unmapped | status |
|---|---|---|---|---|
| demographic | 11 (effective alias slice) | 11 | 0 | PASS — enum (10) == gold_values_produced (10) |
| grade_cluster | 3 | 3 | 0 | PASS — enum (3) == produced (3) |
| indicator | 8 | 8 | 0 | PASS — enum (8) == produced (8) |
| sub_indicator | 23 | 23 | 0 | PASS — enum (17) == produced (17) |

**2a Completeness.** Every label documented in `bronze-data-structure.md` appears in `bronze_values_seen`, and the raw-cell scan of all 7 files found no undocumented label: Reporting Label = the 10 documented labels per year with only the `American Indian/Alaskan` (2018-2021) → `American Indian/Alaskan Native` (2022-2025) rename; Indicator = 6 labels in 2018/2019/2021/2023-2025 and exactly 4 in 2022 (`Accelerated Enrollment`, `Beyond the Core`, `Literacy`, `Pathway Completion`); Sub-Indicator raw sets per year: 2021 = 18 labels (incl. `Fine arts`, `World language`, `Advanced academic`, `Physical Education or Health`, the three verbose CCR labels, `NA`), 2022 = 13, 2023/2024 = 17 (adds `Cambridge`, `ASVAB`, `ACT/SAT/AP/IB`, `EOPA`, `TCSG/USG`, `Work-Based Learning`), 2025 = 17 (`ACT/SAT/AP/IB/Cambridge` replaces `ACT/SAT/AP/IB`). No documented value went unencountered.

**2b Correctness — every map entry (uppercase keys as recorded by the manifest):**

*demographic* (via `DEMOGRAPHIC_ALIASES`, dimension labels confirmed in `data/gold/_dimensions/demographics.parquet`):

| bronze → gold | correct? |
|---|---|
| ALL STUDENTS → all | Yes — the unfiltered total (dimension category `aggregate`) |
| ASIAN/PACIFIC ISLANDER → asian_pacific_islander | Yes — explicit combined label → combined bucket (dimension label "Asian/Pacific Islander") |
| BLACK → black | Yes |
| HISPANIC → hispanic | Yes |
| WHITE → white | Yes |
| MULTI-RACIAL → multiracial | Yes |
| AMERICAN INDIAN/ALASKAN → native_american | Yes — the 2018-2021 spelling of the same group |
| AMERICAN INDIAN/ALASKAN NATIVE → native_american | Yes — the 2022+ spelling; both collapse to one key (no collision: never both in one year) |
| ECONOMICALLY DISADVANTAGED → economically_disadvantaged | Yes |
| STUDENTS WITH DISABILITY → students_with_disabilities | Yes |
| ENGLISH LEARNERS → english_learners | Yes |

*grade_cluster*: E → elementary, M → middle, H → high — all correct (bronze doc: "One of `E` (elementary), `M` (middle), `H` (high)").

*indicator*:

| bronze → gold | correct? |
|---|---|
| ACCELERATED ENROLLMENT → accelerated_enrollment | Yes |
| BEYOND THE CORE → beyond_the_core | Yes — unifies `Beyond The Core` (2018-2019) and `Beyond the Core` (2021+), a casing-only difference of the same indicator |
| COLLEGE AND CAREER READINESS → college_and_career_readiness | Yes |
| PATHWAY COMPLETION → pathway_completion | Yes |
| LITERACY → literacy | Yes — kept distinct from the 2023 rename (structure doc: "the underlying methodology was revised in 2023") |
| STUDENT ATTENDANCE → student_attendance | Yes — kept distinct from `attendance` for the same reason |
| AT OR ABOVE GRADE-LEVEL READING → at_or_above_grade_level_reading | Yes |
| ATTENDANCE → attendance | Yes |

*sub_indicator*:

| bronze → gold | correct? |
|---|---|
| ALL → all | Yes — the rolled-up parent-indicator score |
| NA → all | Yes — bronze doc: "`NA` ... denotes indicators that have no sub-breakdown at all (Literacy, Student Attendance). Treat `NA` as semantically equivalent to `All`". Raw scan: `NA` appears only on Literacy (30,470) + Student Attendance (31,310) rows in 2021 and Literacy (31,010) in 2022; 0 empty Sub-Indicator cells in any file, so `fill_null("NA")` restores only the literal token |
| FINE ARTS → fine_arts | Yes (covers `Fine Arts` / `Fine arts`) |
| WORLD LANGUAGE → world_language | Yes (covers `World Language` / `World language`) |
| CAREER EXPLORATORY → career_exploratory | Yes |
| COMPUTER SCIENCE → computer_science | Yes |
| PHYSICAL EDUCATION OR HEALTH → physical_education_health | Yes — 2021 wording of the same BTC category |
| PHYSICAL EDUCATION/HEALTH → physical_education_health | Yes — 2022+ wording |
| ADVANCED PLACEMENT → advanced_placement | Yes |
| DUAL ENROLLMENT → dual_enrollment | Yes |
| INTERNATIONAL BACCALAUREATE → international_baccalaureate | Yes (under AE every Era 2 year; also under Pathway Completion 2022-2023 — confirmed in raw nesting) |
| ADVANCED ACADEMIC → advanced_academic | Yes (covers `Advanced academic` / `Advanced Academic`; a Pathway Completion pathway — see Fix 1) |
| CAMBRIDGE → cambridge | Yes (AE, 2023-2025) |
| CTAE → ctae | Yes |
| READINESS SCORE ON THE ACT, SAT, AP OR IB → act_sat_ap_ib_cambridge | Yes — 2021 verbose label of the CCR assessment-readiness bucket; the contract description explicitly caveats that Cambridge qualifies only from 2025 |
| ACT/SAT/AP/IB → act_sat_ap_ib_cambridge | Yes — 2023-2024 label, same bucket |
| ACT/SAT/AP/IB/CAMBRIDGE → act_sat_ap_ib_cambridge | Yes — 2025 label |
| END OF PATHWAY ASSESSMENT (EOPA) → eopa | Yes |
| EOPA → eopa | Yes |
| ENTERING TCSG/USG WITHOUT NEEDING REMEDIATION → tcsg_usg | Yes |
| TCSG/USG → tcsg_usg | Yes |
| WORK-BASED LEARNING → work_based_learning | Yes (covers `Work-based learning` / `Work-Based Learning`) |
| ASVAB → asvab | Yes |

**2c/2d.** Contract `enum` equals `gold_values_produced` for all four columns (programmatic check); `unmapped_count` = 0 for all four.

**2e Asian / Pacific Islander (Risk 1) — PASS.** `grep -iE 'pacific[ _-]?islander|native[ _-]?hawaiian|nhpi'` on the structure doc hits only the `Asian/Pacific Islander` label (no separate Asian or Pacific Islander row documented, and the raw scan of every file shows exactly that one label). Gold emits `asian_pacific_islander` from the explicit combined label; the split keys are never emitted. Executed snippet output:

```
Race buckets present: ['asian_pacific_islander', 'black', 'hispanic', 'multiracial', 'native_american', 'white']
indicator_score: year=2025 total=1616.27 race_sum=9887.999999999998 ratio=6.1178 -> OK
```

(The metric is a 0-100 score, not a count, so the ratio is not a conflation signal; the structural evidence above is the decision basis.)

**2f Mutual exclusivity (Risk 6) — PASS, single convention.** No rollup/split pair coexists in any category (race: 6 buckets, one Asian/PI convention; `native_american` is the only key for both American Indian spellings and never both in one year).

**Row-count reconciliation (3a/3b):**

| year | era | bronze | filtered | gold | expansion | parquet rows |
|---|---|---|---|---|---|---|
| 2018 | era_1_base | 105,450 | 0 | 105,450 | 1.0 | 105,450 |
| 2019 | era_1_base | 105,640 | 0 | 105,640 | 1.0 | 105,640 |
| 2021 | era_2_sub_indicator | 269,420 | 0 | 269,420 | 1.0 | 269,420 |
| 2022 | era_2_sub_indicator | 213,650 | 0 | 213,650 | 1.0 | 213,650 |
| 2023 | era_2_sub_indicator | 309,250 | 0 | 309,250 | 1.0 | 309,250 |
| 2024 | era_2_sub_indicator | 304,670 | 0 | 304,670 | 1.0 | 304,670 |
| 2025 | era_2_sub_indicator | 303,910 | 0 | 303,910 | 1.0 | 303,910 |

Parquet total 1,611,990 == manifest `total_gold` 1,611,990 (EQUAL). Expansion 1.0 everywhere: one bronze row → one gold row, no unpivot, no filtering; the Era 1→2 row-count jump is bronze's sub-indicator axis (e.g. 2021 AE = 4 sub rows + `All` per entity). All 7 expected years present; 2020 absent per the COVID waiver (structure doc). Raw-cell recount from the cache: 0 duplicate natural-key groups in every file, 0 empty cells in any column of any file.

## Column Coverage

| bronze column | gold column | status |
|---|---|---|
| School Year | year | MAPPED (filename year, cross-checked equal to the sheet's single value in all 7 files) |
| System ID | district_code | MAPPED (`ALL` → NULL, zfill(3); 7-digit charter codes pass through: 61 distinct, e.g. `7820110`) |
| System Name | — | CORRECTLY EXCLUDED (dimension attribute; used only to detect `All Systems` = state) |
| School ID | school_code | MAPPED (`ALL` → NULL, zfill(4); all gold codes are 4 chars) |
| School Name | — | CORRECTLY EXCLUDED (dimension attribute; used only to detect `All Schools` = aggregate) |
| Grade Configuration | — | CORRECTLY EXCLUDED (school attribute; the schools dim carries CCD `grade_low`/`grade_high`) |
| Grade Cluster | grade_cluster | MAPPED |
| Reporting Label | demographic | MAPPED |
| Indicator | indicator | MAPPED |
| Sub-Indicator (Era 2) | sub_indicator | MAPPED (NULL in Era 1 — column absent from bronze) |
| Unbenchmarked Rate (Accelerated Enrollment) (Era 2) | unbenchmarked_rate | MAPPED (÷100 → proportion; NULL in Era 1) |
| Indicator Score | indicator_score | MAPPED (0-100 score preserved) |

Every gold column traces to a bronze column; nothing is fabricated. Rename maps: `_BASE_RENAME` (10 keys) + Era 2's two additions cover all 12 canonicalized headers; `_require_columns` fails loudly on any absence (manifest `bronze_columns` shows exactly 10 / 12 headers per era).

**Contract prose fidelity — one contradiction found (Fix 1).** Checked and consistent: year range 2018-2025 with the 2020 gap; suppression scheme `TFS` / `Too Few Students` / `NA` → NULL (raw scan: those are the only non-numeric tokens in either metric column in any year); `indicator_score` 0-100 score scale and `unbenchmarked_rate` 0-1 proportion; combined Asian/PI convention; "All 10 groups are reported in every year" (10 distinct demographics in each of the 7 years); `international_baccalaureate` under `pathway_completion` "2022-2023 only" (gold first/last = 2022/2023); 2022 publishes only 4 indicators; the `Advanced Academic` misattribution in `purpose` is the one refuted claim.

## Value-Level Spot Checks

**Full reconciliation (all rows, all years).** Independent re-implementation from the raw-string cache (my own maps, `keep_default_na=False`), full-outer joined to gold on the 7-column grain: per year `bronze_rows_without_gold=0 gold_rows_without_bronze=0 score_mismatch=0 rate_mismatch=0` for 2018, 2019, 2021, 2022, 2023, 2024, 2025; `TOTAL discrepancies across all years: 0`. Casting the non-suppression cells with `strict=True` succeeded on every row, so no other non-numeric token is being silently nulled by `strict=False`.

**4a Extreme rows (all MATCH):**

| trace | bronze (file / excel row / cells) | gold |
|---|---|---|
| global max `indicator_score` | 2025 file row 2: `601 Appling County / 103 Appling County High School / H / ALL Students / Accelerated Enrollment / All / rate='63.75' / score='100'` | 2025, 601/0103, all, high, accelerated_enrollment/all: score 100.0, rate 0.6375 — MATCH |
| global min `indicator_score` | 2025 file row 22: same entity, `Sub-Indicator='Cambridge' / rate='0' / score='0'` | cambridge: score 0.0, rate 0.0 — MATCH |
| Era 1 max | 2018 file row 115: `601 / 277 Appling County Primary School / E / Black / Beyond The Core / score='100'` | 2018, 601/0277, black, elementary, beyond_the_core, sub NULL: 100.0, rate NULL — MATCH |
| Era 1 min | 2018 file row 172: `601 / 5050 Fourth District Elementary School / E / ALL Students / Beyond The Core / score='0'` | 2018, 601/5050, all, elementary, beyond_the_core: 0.0 — MATCH |
| max `unbenchmarked_rate` (2021) | 2021 file row 29992: `625 Savannah-Chatham / 0513 Savannah Early College High School / H / ALL Students / Accelerated Enrollment / All / rate='100.00' / score='100.00'` | 2021, 625/0513: score 100.0, rate 1.0 — MATCH (÷100) |
| max rate on a 2024-2025 mirror row, 7-digit district | 2025 file row 286866: `7820110 State Specialty Schools I- Odyssey Charter School / 110 / E / Economically Disadvantaged / Beyond the Core / All / rate='100' / score='100'` | 2025, 7820110/0110, economically_disadvantaged, elementary, beyond_the_core/all: 100.0, 1.0 — MATCH (district code untruncated) |
| min rate | 2025 row 22 above (`rate='0'`) | 0.0 — MATCH |
| AE row where rate ≠ score | 2023 file row 103508: `651 Effingham County / ALL / All Schools / H / Hispanic / Accelerated Enrollment / All / rate='42.17' / score='77.05'` | 2023, 651/NULL, hispanic, high, AE/all: score 77.05, rate 0.4217 — MATCH (district row; `ALL` → NULL) |

**4b Ordinary entities (one or more per era, all columns — all MATCH):**

| era | bronze | gold |
|---|---|---|
| Era 1 | 2019 row 39487: `658 Forsyth County / 199 Vickery Creek Middle School / M / English Learners / Literacy / '57.78'` | 2019, 658/0199, english_learners, middle, literacy, sub NULL, 57.78, rate NULL |
| Era 1 | 2019 row 28685: `644 DeKalb / 309 Wadsworth Magnet / M / Black / Student Attendance / '96.15'` (confirms structure-doc Correction #4: M = 96.15, not 100) | 96.15 |
| Era 1 district | 2018 row 32355: `644 DeKalb County / SCHOOL ID='ALL' / All Schools / M / Black / Student Attendance / '83.14'` | 2018, 644/NULL, black, middle, student_attendance, 83.14 |
| Era 1 state | 2018 row 105352: `SYSTEM ID='ALL' / All Systems / SCHOOL ID='ALL' / E / ALL Students / Literacy / '50.65'` | 2018, NULL/NULL, all, elementary, literacy, 50.65 |
| Era 2 (2021 label) | 2021 row 262: `601 / 0195 Appling County Middle / M / ALL Students / Beyond the Core / 'Physical Education or Health' / rate='NA' / '79.02'` | 601/0195, beyond_the_core/physical_education_health, 79.02, rate NULL |
| Era 2 (verbose CCR) | 2021 row 72: `601 / 0103 / H / ALL Students / College and Career Readiness / 'Readiness score on the ACT, SAT, AP or IB' / 'NA' / '12.26'` | college_and_career_readiness/act_sat_ap_ib_cambridge, 12.26, rate NULL |
| Era 2 (`NA` sub-indicator) | 2021 row 92: `601 / 0103 / H / ALL Students / Literacy / Sub-Indicator='NA' / 'NA' / '38.64'` | literacy/**all**, 38.64, rate NULL |
| Era 2 (2022 header offset) | 2022 first data row is excel row 3 (disclaimer in row 1, header row 2): `601 / 103 / H / ALL Students / Accelerated Enrollment / All / '53.28' / '97.35'` | 2022, 601/0103, AE/all, 97.35, 0.5328 |
| Era 2 (PC/IB 2022-2023 nesting) | 2022 row 93: `601 / 103 / H / ALL Students / Pathway Completion / International Baccalaureate / 'NA' / '0'` | pathway_completion/international_baccalaureate, 0.0, rate NULL |
| Era 2 (renamed AI/AN label) | 2022 row 9804: `611 Bibb County / ALL / All Schools / E / 'American Indian/Alaskan Native' / Beyond the Core / All / 'NA' / '100'` | 611/NULL, native_american, elementary, beyond_the_core/all, 100.0 |
| Era 2 | 2023 row 142: `601 / 103 / H / ALL Students / Pathway Completion / Advanced Academic / 'NA' / '34.43'` | pathway_completion/advanced_academic, 34.43 |
| Era 2 | 2024 row 237220: `741 Troup County / 204 Callaway Middle School / M / Students With Disability / Beyond the Core / Computer Science / '13.64' / '13.64'` | 741/0204, students_with_disabilities, middle, beyond_the_core/computer_science, 13.64, 0.1364 |
| Era 2 state | 2025 row 303812: `ALL / All Systems / ALL / H / ALL Students / College and Career Readiness / 'ACT/SAT/AP/IB/Cambridge' / '22.14' / '22.14'` | NULL/NULL, all, high, CCR/act_sat_ap_ib_cambridge, 22.14, 0.2214 |
| Era 2 district, 7-digit | 2025 row 286752: `7820108 State Specialty Schools I- Mountain Education High School / ALL / All Schools / H / ALL Students / CCR / ASVAB / '0.19' / '0.19'` | 7820108/NULL, CCR/asvab, 0.19, 0.0019 |

**4c Sentinel year-attribution (Risk 3) — N/A / PASS.** The only year literals in transform.py are the per-year sheet-name / header-row lookups; no year is parsed out of a data string. `School Year` is a single value per file equal to the filename year in all 7 files (`2018 ['2018'] … 2025 ['2025']`), and `_check_sheet_year` raises on disagreement.

**4d Aggregate feasibility screen (aggregates COME FROM BRONZE).** District `indicator_score` vs the `[min, max]` of its school rows on the same (year, cluster, indicator, sub_indicator, demographic): 224,249 district rows screened, 14,261 (6.36%) outside the range, but only 340 where no school row is suppressed and only 44 of those on `demographic = all`; the largest all-demographic gap is 3.76 points (2021 district 729, CCR/eopa: district 37.33 vs its single school 41.09; 2025 district 674 CCR/all 70.06 vs single school 72.85; 2018 district 774 student_attendance/high 79.80 vs schools [76.74, 79.04]). AE `unbenchmarked_rate`: 0 provable violations. State vs district range: 38 of 1,749 state rows outside, almost all `native_american` (small-n suppression at district level). Because gold reproduces bronze cell-for-cell (0 discrepancies), these are properties of GaDOE's published aggregates (district/state cohorts include students in schools with no published row) rather than transform defects — routed to Judgment Call 1 for a contract caveat, not a fix. No `.mean()` on percentages anywhere (the transform derives no aggregates).

**4e Dedup tie-break (Risk 5) — N/A.** `files_processed` maps 7 files to 7 distinct years; no year is covered by two eras; 0 duplicate natural-key groups within any file; `total_filtered = 0`.

**4f Suppression semantics (all MATCH → NULL):**

| marker | bronze | gold |
|---|---|---|
| `TFS` (Era 1) | 2019 row 4: `601 / 103 / H / Asian/Pacific Islander / Accelerated Enrollment / 'TFS'` | 601/0103, asian_pacific_islander, AE, sub NULL: score NULL |
| `NA` (Era 1) | 2019 row 40503: `659 Franklin / 2050 Carnesville Elementary Primary / E / American Indian/Alaskan / Student Attendance / 'NA'` | native_american, student_attendance: NULL |
| `Too Few Students` both columns (2021) | 2021 row 4: `601 / 0103 / H / Asian/Pacific Islander / AE / All / 'Too Few Students' / 'Too Few Students'` | score NULL, rate NULL |
| `Too Few Students` score + `NA` rate (2021 non-AE) | 2021 row 43: `601 / 0103 / H / American Indian/Alaskan / CCR / All / 'NA' / 'Too Few Students'` | NULL / NULL |
| numeric score + `NA` rate (2023 non-AE) | 2023 row 202: `601 / 177 Appling County Elementary / E / ALL Students / Beyond the Core / All / 'NA' / '99.9'` | score 99.9, rate NULL |
| `TFS`/`TFS` (2024 district) | 2024 row 246424: `748 Ware County / ALL / All Schools / H / Asian/Pacific Islander / At or Above Grade-Level Reading / All / 'TFS' / 'TFS'` | 748/NULL: NULL / NULL |
| `NA`/`NA` (2024) | 2024 row 3: `601 / 103 / H / American Indian/Alaskan Native / AE / All / 'NA' / 'NA'` | NULL / NULL |

Raw token census per file (only these appear in the metric columns): 2018 `TFS` 26,095 / `NA` 10,862; 2019 `TFS` 25,733 / `NA` 10,865; 2021 `Too Few Students` 69,563 / `NA` 30,912 (rate: `NA` 246,952 / `Too Few Students` 8,296); 2022 `Too Few Students` 54,554 / `NA` 23,432; 2023 `TFS` 78,729 / `NA` 33,183; 2024 `TFS` 75,797 / `NA` 32,498 (identical in both columns); 2025 `TFS` 75,414 / `NA` 30,763. Manifest per-year `null_count` equals the token sum in every year (e.g. 2024: 75,797 + 32,498 = 108,295). No status column is emitted (contract `null_meaning` documents the two causes).

## Validation Cross-Read

`_validation.json` (2026-07-17T01:08:49Z): passed=true, 21 pass / 0 fail / 0 warning — `contract_parquet_schema` (21 files), `contract_quality_sql` (18 checks), `grain_uniqueness` (7-column grain), `foreign_keys` (243 district / 2,407 school / 10 demographic keys resolve), `geography_nulling` ×3, `null_rate_spikes` all pass. Contract `schema_hash`: `2341973aebcc7a2615c1f0438e40a389301d20edc5271389cbb0d093e7503d6d` (contract version 1.1.0).

**5b §4b masking audit — N/A.** `grep -n '_null_' transform.py` finds no masking helper; the manifest has no `masked_values` section; the raw scan shows both metrics within [0, 100] in every file (min 0.0, max 100.0), so there is nothing to mask. Contract `value_min`/`value_max` = 0/100 on `indicator_score` and `unit: proportion` on `unbenchmarked_rate` keep the ranges enforceable.

**5c §15b coverage judgment.** 11 authored checks cover era structure (Era 1 NULL columns, Era 2 sub_indicator always present), the rate population shift (AE-only 2021-2023, cell-identical mirror 2024-2025, AE co-null), cluster binding, the 2023 rename boundary, the 2022 partial release, and sub-indicator nesting — thorough. One real component-total invariant is unauthored: in every Era 2 group (entity × cluster × demographic × indicator) the `all` row is ≥ the max of its sub-component rows — 0 violations in 18,285 AE / 87,596 BTC / 14,445 CCR / 17,992 PC groups for `indicator_score`, and 0 in 18,285 AE groups for `unbenchmarked_rate` (a student in ≥1 program is a superset of any single program). Also verified but already implied by `grain_uniqueness`: exactly one `all` row per Era 2 group (0 of 499,310 groups deviate). See Fix 2.

**5d v1 parity — executed output:**

```
MATCH — byte-identical with v1 gold
topic-status approved_gold_sha256 equals current? True
```

## Cross-Era Consistency

- **Overlap years:** none (one file per year; Era 1 = 2018-2019, Era 2 = 2021-2025).
- **Era-boundary continuity (state, `all` demographic, rolled-up rows):** AE/high 86.57 (2019) → 86.57 (2021); BTC/elementary 98.46 → 95.56; BTC/middle 97.71 → 93.72; Pathway Completion 79.68 → 78.31; CCR 56.84 → 54.09; Literacy/E 53.24 → 46.74, /M 61.12 → 53.56, /H 67.02 → 43.30 (pandemic-year dip, recovers to 56.73 in 2022); Student Attendance/E 91.18 → 84.46. Post-rename series start at plausible levels (At or Above Grade-Level Reading/E 66.40 in 2023; Attendance/E 81.34). No adjacent-year pair anywhere moves >10x; no 1.5-2x shift that reverts (2018-2025 state AE rolled-up: 85.71, 86.57, 86.57, 85.36, 87.23, 90.68, 94.08).
- **Composition-driven mean shift explained:** the manifest's all-row mean drops 75.67 (2019) → 47.81 (2021) only because Era 2 adds low-valued sub-component rows (state 2021 IB 4.06, Cambridge 0.13 in 2023); both eras keep min 0 / max 100 on the same scale. `unbenchmarked_rate` mean 0.18-0.23 (2021-2023) → 0.47 (2024-2025) is the documented population shift (non-AE mirror rows enter); on AE rows the state rolled-up rate is continuous: 0.4738, 0.4672, 0.4774, 0.4963, 0.5149.
- **Cross-year NULL sweep (3c):** `FLAG sub_indicator: ~100% NULL only in [2018, 2019]` and `FLAG unbenchmarked_rate: ~100% NULL only in [2018, 2019]` — both are the structurally absent Era 1 bronze columns (10-column files), enforced by the `era1_no_sub_indicator` / `era1_no_unbenchmarked_rate` checks, not rename bugs. 2021-2023 `unbenchmarked_rate` is 93-95% NULL by design (AE-only publication). No other column flags.

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| Silent column drops | PASS | `_require_columns` guards every rename key per era; `System Name`, `School Name`, `Grade Configuration` are the only dropped columns and are dimension attributes (detail level derived from the names first). |
| Era routing correctness | PASS | Signature-based (`SUB-INDICATOR` + rate column → Era 2); manifest shows 10-header files → era_1_base, 12-header → era_2_sub_indicator; unknown schema raises. |
| Filter logic logged + justified | N/A | 0 rows filtered in any year; bronze == gold row-for-row. |
| Normalization map completeness | PASS | 11/11 demographic, 8/8 indicator, 23/23 sub-indicator, 3/3 cluster labels covered; `replace_strict(default=None)` + manifest unmapped gate = 0. |
| `strict=False` casts | PASS | Only `TFS` / `Too Few Students` / `NA` are non-numeric in either metric column (raw census); re-casting all other cells `strict=True` succeeded, so nothing else is nulled silently. |
| Dedup keys + tie-break | PASS | 0 duplicate key groups in every file; `assert_no_natural_key_collisions` runs first; `sort_col="indicator_score"` is a no-op safety net. |
| Year extraction | PASS | Filename year == sheet `School Year` (single value) in all 7 files; `_check_sheet_year` raises otherwise. |
| `NA` sub-indicator restore (`fill_null("NA")`) | PASS | 0 empty Sub-Indicator cells in any Era 2 file (raw scan), so the fill only re-materializes the literal `NA` token (61,780 in 2021 = Literacy 30,470 + Student Attendance 31,310; 31,010 Literacy in 2022). A future genuinely blank cell would also become `all`, but a collision with the real `all` row would trip the natural-key collision guard / grain check. |
| pandas default `na_values` on name/label columns | PASS (latent) | The reader also nulls pandas' default NA strings (`None`, `NULL`, `''`, …); the raw scan found none of those tokens in any non-metric column of any file. |
| §4b masks (5b) | N/A | No masks; both metrics within [0, 100] in every file. |
| `ALL` sentinel → NULL | PASS | `ALL` appears in `System ID` only on the 110-340 `All Systems` rows per year and in `School ID` on exactly the `All Schools` rows; 0 `ALL` ids on school rows; 0 non-digit ids on school rows. |

## Required Fixes

### Fix 1: Contract `purpose` misattributes `Advanced Academic` to Accelerated Enrollment
- **Severity**: MEDIUM
- **Issue**: The served `purpose` text (REST schema endpoint, MCP `describe_dataset`, Data Talk grounding) says "Accelerated Enrollment (H college-level credit: AP, Dual Enrollment, IB, Advanced Academic, Cambridge), Pathway Completion (H)". In bronze, `Advanced Academic` is a Pathway Completion sub-indicator, never an Accelerated Enrollment one; the contract's own `sub_indicator_nests_under_parent` check and `sub_indicator` description already place `advanced_academic` under `pathway_completion` only, so the contract contradicts itself and a grounded answer about what counts as accelerated enrollment would be wrong.
- **Evidence**: Raw nesting census of every Era 2 file: 2021 `('Pathway Completion', 'Advanced academic', 6700)` and no `('Accelerated Enrollment', 'Advanced academic', …)`; 2022 `('Pathway Completion', 'Advanced academic', 6730)`; 2023 `('Pathway Completion', 'Advanced Academic', 6780)`; 2024 `('Pathway Completion', 'Advanced Academic', 6800)`; 2025 `('Pathway Completion', 'Advanced Academic', 6800)`. Accelerated Enrollment carries only `Advanced Placement`, `Dual Enrollment`, `International Baccalaureate`, `Cambridge` (2023+), `All` in every year. Gold: `(pathway_completion, advanced_academic)` 2021-2025, 33,810 rows; `(accelerated_enrollment, advanced_academic)` 0 rows. Bronze 2023 excel row 142: `601 Appling County / 103 Appling County High School / H / ALL Students / INDICATOR='Pathway Completion' / SUB-INDICATOR='Advanced Academic' / '34.43'`. The structure doc's own Pathway Completion line agrees ("completing a CTAE / Fine Arts / World Language / Advanced Academic pathway"); its Accelerated Enrollment line (which lists Advanced Academic) is the error the contract copied.
- **Location**: `_emit_contract_and_readme()` in transform.py — the `description=` string ("Accelerated Enrollment (H college-level credit: AP, Dual Enrollment, IB, Advanced Academic, Cambridge)").
- **Suggested fix**: Change to "Accelerated Enrollment (H college-level credit: AP, Dual Enrollment, IB, Cambridge from 2023), Pathway Completion (H: CTAE, Fine Arts, World Language, Advanced Academic, and IB in 2022-2023)". Re-run the transform to re-emit the contract (prose only — gold bytes and `schema_hash` unchanged). Optionally correct the same sentence in `bronze-data-structure.md`'s Summary.

### Fix 2: Author the parent-`all` ≥ sub-component quality check
- **Severity**: MEDIUM
- **Issue**: The rolled-up `all` row is, by construction, the share of students in at least one program, so it can never be below any single sub-component's share; this cross-row invariant holds in 100% of Era 2 groups but is not authored, so it is unenforced for future files (and it is the one check that would catch a mislabeled or mis-restored sub-indicator row that does not collide on the grain).
- **Evidence**: Executed on gold, Era 2 groups keyed on (year, district_code, school_code, demographic, grade_cluster, indicator): `accelerated_enrollment: groups=18285 all_score<max_sub_score: 0 (0.00%)`, `AE rate: groups=18285 all_rate<max_sub_rate: 0`, `beyond_the_core: groups=87596 … 0`, `college_and_career_readiness: groups=14445 … 0`, `pathway_completion: groups=17992 … 0`. Example: 2025 state AE rates all 0.5149 ≥ AP 0.3922 ≥ DE 0.2840 ≥ IB 0.0248 ≥ Cambridge 0.0018.
- **Location**: `quality_checks=` list in `_emit_contract_and_readme()` in transform.py.
- **Suggested fix**: Add a `consistency` check `sub_component_not_above_parent`: `SELECT COUNT(*) FROM {object} s JOIN {object} p ON p.year = s.year AND p.district_code IS NOT DISTINCT FROM s.district_code AND p.school_code IS NOT DISTINCT FROM s.school_code AND p.demographic = s.demographic AND p.grade_cluster = s.grade_cluster AND p.indicator = s.indicator AND p.sub_indicator = 'all' WHERE s.sub_indicator IS NOT NULL AND s.sub_indicator <> 'all' AND ((s.indicator_score IS NOT NULL AND p.indicator_score IS NOT NULL AND s.indicator_score > p.indicator_score + 0.005) OR (s.unbenchmarked_rate IS NOT NULL AND p.unbenchmarked_rate IS NOT NULL AND s.unbenchmarked_rate > p.unbenchmarked_rate + 0.00005))` with `mustBe: 0`. (If the validator's SQL runner cannot self-join `{object}`, restrict to the `unbenchmarked_rate` form on `accelerated_enrollment`, which is the strictly logical case.) Re-run the transform; gold is unchanged.

## NEEDS_JUDGMENT

### Judgment Call 1: District/state aggregates are not bounded by their published child rows — add a contract caveat?
- **Severity if confirmed**: LOW
- **Suspicion**: Consumers (and Data Talk) may assume a district row can be reproduced from, or at least lies within the range of, its school rows. It cannot: 340 district rows sit outside the `[min, max]` of school rows that are all non-suppressed (44 on `demographic = all`, largest gap 3.76 points), and 38 state rows sit outside the district range.
- **Evidence available**: 2021 district 729 CCR/eopa: district 37.33 vs its single published school 41.09; 2025 district 674 CCR/all: 70.06 vs single school 72.85; 2018 district 774 student_attendance/high: 79.80 vs schools [76.74, 79.04]; state 2024 AE/all native_american 75.08 vs districts [86.55, 100.00]. Gold equals bronze on every one of these cells (full reconciliation: 0 discrepancies), so the values are GaDOE's.
- **Why uncertain**: The pattern is consistent with CCRPI methodology (district and state cohorts include students in schools that receive no published row — alternative programs, new/closed schools, suppressed subgroups) but the source does not state the aggregation population, so it cannot be proven from the files; it is a source property, not a transform defect, and no gold cell should be masked.
- **Location**: contract `limitations` (auto-derived; overridable via the `limitations=` kwarg of `write_data_dictionary` in `_emit_contract_and_readme()`).
- **If confirmed, suggested fix**: Append to `limitations`: "District and state rows are GaDOE-published aggregates over the full district/state cohort (including students in schools without a published row); they are not derivable from, and may fall outside the range of, the school rows."

## Notes

- **Freshness (precondition 2):** the skill's mtime script prints `STALE` (transform mtime 2026-07-18T17:12:06Z > manifest generated_at 2026-07-17T01:08:49Z). This mtime staleness is a checkout artifact — content-based check: `git status --porcelain -- src/etl/education/georgiainsights/ccrpi_readiness/` is empty, and `git log -1 --format='%cI %h %s' -- …/transform.py` = `2026-07-16T21:19:19-04:00 aadf24f6 chore(contracts): regenerate 43 contracts with value_coverage`, i.e. 2026-07-17T01:19:19Z, ~10 minutes AFTER the manifest's `generated_at` (run-then-commit). Validation timestamp 2026-07-17T01:08:49.455Z ≥ manifest. Treated as FRESH.
- **Approved baseline:** `topic-status.yaml` has `approved: true` (2026-06-12) with `approved_gold_sha256: 984ecd37…`; the orchestrator's read-only `scripts/check_approved_topics.py` run on 2026-09-03 reported all 56 approved topics and all 4 dimension baselines matching, and this review's `compute_gold_sha256` equals that baseline — gold on disk is the approved gold. v1 baseline (`docs/rebuild/v1-baseline.yaml`): MATCH.
- **Read loss:** the manifest has no `read_loss` section (0 events; xlsx whole-sheet reads, raw == parsed by construction). No `masked_values` / `reclassified` sections (0 events).
- **schema_hash:** `2341973aebcc7a2615c1f0438e40a389301d20edc5271389cbb0d093e7503d6d`; validation 21 pass / 0 fail / 0 warning; 18 contract quality checks.
- **Structure-doc inaccuracy (not a gold issue):** the doc's "2022 partial reporting" section says the 2022 file omits "the Elementary/Middle Literacy reporting at high school" / "no Attendance/Literacy at HS", but the 2022 file carries 6,690 Literacy/H rows with 3,498 numeric scores (state `all` = 56.73); only Student Attendance and College and Career Readiness are absent, which is what the contract states. Worth correcting in the doc when Fix 1's Summary sentence is corrected.
- **Transform `notes=` do not reach the served contract:** phrases such as "partial release", "COVID federal accountability waiver", and "split keys are never emitted" are absent from `contracts/education/ccrpi_readiness.odcs.yaml` (the emitter appears not to project `notes`); the equivalent caveats are present in `purpose` and the column descriptions, so nothing served is missing — noted for the emitter maintainers only.
- Bronze cache used for traces: raw-string reads (`dtype=str`, `keep_default_na=False`, `na_values=[]`) of each file's data sheet; "excel row" numbers are 1-based sheet rows (2022 data starts at row 3 because of the disclaimer row).

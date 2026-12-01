# Data Review: state_charter_financial_performance

**Date**: 2026-10-27
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Gold is a faithful copy of bronze. An independent rebuild from the raw CSV (Python `csv`, no suppression handling) matches all 2,502 gold rows with no differences: 2,165 measure rows plus 337 derived indicator totals. The `points_possible` table matches every framework PDF from 2019-20 to 2024-25. The designation rule reproduces `financial_designation` for 240 of 240 school-years, and the `-` restore is airtight. There is one Required Fix (MEDIUM). The served contract says SCSC's published 2024-25 fiscal viability score is "5 to 15 points" above the total here. Parsing the 2024-25 report shows the gap is exactly 5 points for all 17 schools, and under the two frameworks it can never be more than 5. One judgment call (MEDIUM): for two schools that filed their audits late, the gold 2024 totals differ from SCSC's published 2023-24 scores. v1 parity: N/A, since there is no v1 baseline for this new sub_topic.

## Manifest Verification

Preconditions: transform mtime 2026-10-27T16:32:10Z <= manifest `generated_at` 16:32:48Z <= validation `timestamp` 16:37:24Z: FRESH. `_validation.json` `passed: true` (20 pass / 0 fail / 0 warning). `read_loss` 0 events (section absent). Bronze freshness: `PASS: all 1 bronze file checksums match; no unanalyzed files` (SHA-256 `e4ac68e4…23ee` equals the structure doc).

| column | entries | bronze seen | unmapped | status |
|---|---|---|---|---|
| indicator | 3 | 3 (`-`, `Near Term`, `Sustainability`) | 0 | PASS |
| measure | 12 (+ derived `all`) | 12 | 0 | PASS |

**indicator** (every entry checked against the framework PDFs):

| bronze → gold | correct? |
|---|---|
| `Near Term` → `fiscal_viability` | YES. 2023-24/2024-25 frameworks: "SECTION II, INDICATOR 1: FISCAL VIABILITY / NEAR-TERM MEASURES" (1a–1d). 2019-20 to 2022-23: Indicator 1 Near-Term Measures (70 pts), rated together with Sustainability as one 100-point financial score (2019-20 framework p.8: "80-100 pts. Meets Financial Performance Standards"). Carrying it as `fiscal_viability` is a documented decision, and it is stated in the contract. |
| `Sustainability` → `fiscal_viability` | YES. 2023-24+: "SUSTAINABILITY MEASURES" (1e, 1f) are under Indicator 1 Fiscal Viability. Pre-2024: Indicator 2 Sustainability (30 pts), part of the same combined score. |
| `-` → `fiscal_management_and_oversight` | YES. The 6 `-` texts are exactly the framework's "SECTION II, INDICATOR 2: FISCAL MANAGEMENT & OVERSIGHT" measures 2a–2f, and `-` appears only in 2023-24 (294) and 2024-25 (288). |

Near Term vs Sustainability is fully determined by the measure in every year (EM and DAR are always `Sustainability`, the other five are always `Near Term`; raw counter). Folding them loses nothing.

**measure** (every entry checked):

| bronze (apostrophe straightened, stripped) → gold | correct? |
|---|---|
| Current Ratio → `current_ratio` | YES (Measure 1a) |
| Unrestricted Days Cash → `unrestricted_days_cash` | YES (1b) |
| Annual Debt to Income (DTI) → `annual_debt_to_income` | YES (1d pre-2024, 1c 2024+) |
| Default → `default` | YES (1e / 1d) |
| Efficiency Margin → `efficiency_margin` | YES (2a / 1e) |
| Debt to Asset Ratio → `debt_to_asset_ratio` | YES (2b / 1f) |
| Enrollment Variance → `enrollment_variance` | YES (1c pre-2024, 2e 2024+) |
| Adherence to GAAP Standards → `adherence_to_gaap_standards` | YES (2a) |
| Adherence to Federal Financial Requirements → `adherence_to_federal_financial_requirements` | YES (2b) |
| Adherence to the Local Units of Administration Manual → `adherence_to_the_local_units_of_administration_manual` | YES (2c) |
| Adherence to the School's Own Financial Policies and Procedures → `adherence_to_the_schools_own_financial_policies_and_procedures` | YES (2d). Raw is `'Adherence to the School’s Own Financial Policies and Procedures '` (curly U+2019 plus a trailing space), 97 rows, all mapped. |
| Timely Audit Submission → `timely_audit_submission` | YES (2f) |

2a completeness: all 13 texts in the structure doc's inventory (12 distinct after cleaning, with Enrollment Variance under two categories) are in `bronze_values_seen`, and every category value is seen. 2c contract: the `indicator` enum equals `gold_values_produced`. The `measure` enum is `gold_values_produced` plus `all`, the derived total, which is recorded in the manifest `derived` section (337 rows). PASS. 2d: `unmapped_count` is 0 for both.

**2e Asian/PI conflation:** N/A, no `demographic` column (validator: "No demographic column (skipped)"). **2f mutual exclusivity:** N/A. The topic's analogous risk is `indicator` overlap, which is declared `non_additive`, plus measure rows vs the `all` total; the `has_total`/`all` convention is correct.

Row-count reconciliation (manifest `row_counts` + `derived`):

| year | bronze | derived totals | gold | bronze + derived = gold? |
|---|---|---|---|---|
| 2020 | 210 (30 schools × 7) | 30 | 240 | YES |
| 2021 | 245 (35 × 7) | 35 | 280 | YES |
| 2022 | 259 (37 × 7) | 37 | 296 | YES |
| 2023 | 287 (41 × 7) | 41 | 328 | YES |
| 2024 | 588 (49 × 12) | 98 (49 × 2) | 686 | YES |
| 2025 | 576 (48 × 12) | 96 (48 × 2) | 672 | YES |
| total | 2,165 | 337 | 2,502 | YES |

Expansion is 8/7 = 1.1429 for 2020–2023 (one total per 7 measures) and 14/12 = 1.1667 for 2024–2025 (two totals per 12 measures), consistent across years. Actual parquet rows = 2,502 = manifest `total_gold`. All six school years are present (the structure doc expects 2019-20 to 2024-25).

## Column Coverage

| bronze column | gold column | status |
|---|---|---|
| system_id | district_code | MAPPED (7-digit, 782 → `state_charter` ×11, 783 → `commission_charter` ×40 in the districts dim; each code has exactly 1 school in the schools dim) |
| — | school_code | MAPPED (always NULL by design; 0 non-null) |
| school_year | year | MAPPED (ending year, validated consecutive `YYYY-YYYY`) |
| fin_measure_category | indicator | MAPPED (folded; Near Term/Sustainability recoverable from `measure`) |
| fin_measure_text | measure | MAPPED (+ derived `all`) |
| measure_value | points_earned | MAPPED |
| (framework PDFs) | points_possible | MAPPED from `FRAMEWORK_POINTS`, verified against PDFs below |
| school_name | — | CORRECTLY EXCLUDED (dimension attribute; 75 spellings) |

No fabricated columns. Contract prose fidelity: one contradiction, Fix 1 ("5 to 15 points"). The rest agrees with the bronze doc and the PDFs, including year range, the no-suppression statement, the score scale and the not-in-gold claims ("Before 2024 the compliance measures … were scored in the CPF operations section". The 2019-20 framework Section III, Indicator 2 "Financial Oversight" holds 2a GAAP, 2b Federal, etc., and Measure 1d Data Reporting covers "On-time submission and completion of its annual independent audit").

## Value-Level Spot Checks

**Full independent rebuild (covers every row).** A script read the raw CSV with Python `csv` (no null coercion), mapped categories and texts independently, attached maxima typed by the reviewer from the PDFs, and summed indicator totals. The result: `expected rows 2502`, `only in expected 0 only in gold 0`, `value diffs 0`, `pp all rows !=100: 0`, `over max: 0`.

**points_possible vs the framework PDFs** (pdftotext; all six governing frameworks read):
- 2019-20 (`scsc_cpf_framework_2019-20.pdf` pp.7–8): 1a Current Ratio "15", 1b Days Cash "15", 1c Enrollment Variance "15", 1d DTI "15", 1e Default "10", "Total Points Available—Section II, Indicator 1: 70 points"; 2a Efficiency Margin "15", 2b Debt to Asset "15", "Total Points Available—Indicator 2: 30 points". Matches `_FISCAL_VIABILITY_2020_2023`.
- 2020-21, 2021-22, 2022-23: identical 15/15/15/15/10 + 15/15, "70 points" / "30 points". The 2020-21 text: "the SCSC granted all state charter schools the full 15 points for Measure 1c for the 2020-2021 school year" (gold 2021 `enrollment_variance` mean 15.0).
- 2023-24 (pp.7–11): Indicator 1 1a 15, 1b 20 ("Days Cash is greater than 60 days"), 1c DTI 20, 1d Default 10, 1e EM 15, 1f DAR 20, "Indicator 1: 100 points"; Indicator 2 2a GAAP 20, 2b Federal 15, 2c LUA 15, 2d Own 20, 2e Enrollment Variance 10 (Approaches 5), 2f Timely Audit 20 (Approaches 10), "Indicator 2: 100 points". Matches `_FISCAL_VIABILITY_2024` and `_FISCAL_MANAGEMENT_2024_2025`.
- 2024-25 (pp.6–10): 1a 15, 1b 20, 1c DTI 20 + "Does the school acquire the 'Building Related Debt'? If Yes (5 points)" = 25, 1d 10, 1e 15, 1f DAR "15", "Indicator 1: 100 points". Indicator 2 is the same as 2023-24 except 2f Approaches "5". Matches `_FISCAL_VIABILITY_2025`. Also confirmed by the 2024-25 report's "Points Available" column (GCA p.162 New Method `1(f) 15 15`; p.163 Old Method `1(f) 20 20`).

**4a Extreme rows:**
- Max measure value 25 (DTI, 2025, 8 schools). Bronze line 1463: `Odyssey Charter School,"7820110","2024-2025",Near Term,Annual Debt to Income (DTI),"25"`. Expected: `fiscal_viability`/`annual_debt_to_income`, 25 of 25. Gold: `2025 7820110 annual_debt_to_income 25 25`; that school's FV `all` = 100. MATCH.
- Min indicator total (FMO 15): bronze `The Rise School,"7830647","2023-2024",-,…` GAAP "0", Federal "0", LUA "15", Own "0", Enrollment Variance "0", Timely Audit "0". Expected 15/100. Gold `2024 7830647 fiscal_management_and_oversight all 15 100`. MATCH. See Judgment Call 1 for SCSC's differing published score.
- Min FV total (25): bronze lines 358–363, `Cherokee Charter Academy,"7820212","2023-2024"`: CR "0", Days Cash "0", DTI "0", Default "10", EM "15", DAR "0". Expected 25/100. Gold `2024 7820212 fiscal_viability all 25 100`; maxima 15/20/20/10/15/20. MATCH.
- Max total 100: 7820110 2025 FV (above) MATCH. Min measure 0: the rows above MATCH.

**4b Ordinary traces, one per framework era:**
- 2020–2023 era: bronze lines 2–8, `Academy For Classical Education,"7830623","2020-2021"`: CR "15", Days Cash "15", EV "15", DTI "10", Default "10", EM "15", DAR "15". Gold 2021: the same 7 values, each with `points_possible` 15/15/15/15/10/15/15, and `all` 95/100. The 2022-23 report summary shows 2020-21 FIN "95" for Academy for Classical Education. MATCH.
- 2024 era: bronze lines 113–124, `Atlanta Heights Charter School,"7830410","2023-2024"`: GAAP "20", Federal "0", LUA "10", Own "10", EV "10", Timely "20"; CR "15", Days Cash "20", DTI "20", Default "10", EM "15", DAR "0". Gold: FMO all 70/100; FV all 80/100, DAR 0/20. The 2023-24 report summary shows "80/70". MATCH.
- 2025 era: Georgia Cyber Academy 7820120. The report (p.162 "New Method") gives 1(f) 15, "Indicator 1 … 95", Indicator 2 "80" (2(b) "15 0", 2(c) "15 10"). Gold 2025: FV all 95, `debt_to_asset_ratio` 15/15, `adherence_to_federal_financial_requirements` 0/15, LUA 10/15, FMO all 80. MATCH.

**Designation cross-check (ETL Consideration 11, run independently).** Rule: through 2023, FV ≥ 80 → Meets, 70–79 → Approaches, else Does Not Meet; from 2024, both ≥ 80 → Meets, both < 70 → Does Not Meet, else Approaches. Applied to the gold `all` rows, it matches `financial_designation` in `scsc_school_summary_data.csv` for every key: `gold school-years 240 published 240 keys only in pub set()`, `mismatches 0`, per year `(2020,True) 30, (2021,True) 35, (2022,True) 37, (2023,True) 41, (2024,True) 49, (2025,True) 48`. Forty school-years sit at a cutoff (69/70/79/80).

**Published-score cross-check (beyond designation).** Gold `all` totals were parsed against SCSC's own report tables:
- The 2022-23 report "All School CPF Performance from 2020-2023" table: 120 FIN scores for 2020–2023 match. The 4 apparent mismatches were the reviewer's name-matching error: "International Academy of Smyrna" fuzzily matched 7830620, but the school is 7830619, whose gold totals are 50/70/75/50, equal to the report.
- The 2023-24 report summary: 135 match. Mismatches: Amana 7830643 2024 "90/65" vs gold 90/60. This is a summary-table typo: the report's own detail page shows "Indicator 2 Points Earned 60" (2(a) 20, 2(b) 0, 2(c) 10, 2(d) 10, 2(e) 0, 2(f) 20), and the 2024-25 report track record also shows "90/60". Gold is right. Zest and Rise: Judgment Call 1.
- The 2024-25 report track records: 147 match. The 19 mismatches are the 17 documented Old-Method schools in 2025, plus Zest and Rise in 2024.

**2024-25 New/Old Method (Consideration 9), verified by parsing all 48 schools' two financial pages:** `gold FV == New method: 48 of 48`, `equal 23 new higher 8 old higher 17`, and `old-higher gaps [5]`. Every one of the 17 is exactly 5 points below SCSC's published score. Evidence for Fix 1.

**4c Sentinel year attribution:** N/A. The only year literals are the framework-table keys and era constants. `year` comes from `school_year` alone, and the rebuild confirms the year attribution of all 2,502 rows.
**4d Derived aggregate rows:** the indicator totals are SUMs of whole-number points (no `.mean()`, no percentages), grouped by (year, district_code, school_code, detail_level, indicator). They never cross indicators. Quality SQL and the rebuild confirm all 337. PASS.
**4e Dedup tie-break:** N/A. There are no overlap years and 0 duplicate `(system_id, school_year, fin_measure_text)`; the transform raises if dedup removes anything.
**4f Suppression semantics / the `-` restore:** bronze has no suppression. Raw counter: `measure_value` is only `0,5,10,15,20,25`, and the only marker-like cells are the 582 `fin_measure_category` `-` cells (there are no empty cells). The restore is airtight:
1. The manifest `dash_category_restored` counts (2024: 294, 2025: 288) equal the raw `-` counts by year.
2. NULLs in every other used column raise before keying (`system_id`, `school_year`, `fin_measure_text`, `measure_value`).
3. Any restored row whose (year, measure) is not a fiscal management pair fails the `_add_points_possible` join and raises. No (year, measure) pair exists under both indicators (enrollment variance switches indicators exactly at 2024). So even a future empty cell could only be restored to the indicator its measure already implies.
4. The gold string columns carry no marker (`no_suppression_markers` pass).

## Validation Cross-Read

`_validation.json`: passed, 20 pass / 0 fail / 0 warning. `contract_parquet_schema`, `contract_quality_sql` ("All 14 contract quality checks pass"), `grain_uniqueness` and `foreign_keys` ("district_code -> districts: all 51 keys resolve") all pass. No null-rate-spike or tidy warnings to explain. Contract `schema_hash`: `ea6346bea5592cb67e4b7ba3598f306506c5ba6c82c9dab2fa7c9708e688f98b`.

§4b masking audit: there are no `_null_*` helpers and no `masked_values` section. This is correct: every value is a whole number within 0 and its framework maximum (`over max: 0`). PASS.

§15b coverage: the authored checks cover the topic's real invariants:
- total = sum of parts for both metrics, with exactly one total per indicator;
- `all` rows have `points_possible = 100`;
- `points_earned <= points_possible`;
- one `points_possible` per (year, indicator, measure);
- fiscal management and oversight only from 2024;
- enrollment variance on the right indicator by era;
- complete measure sets (7, or 6 + 6);
- `school_code` NULL.

No obvious invariant is missing. The exact per-measure maxima are pinned in code (`FRAMEWORK_POINTS`, sum-to-100 asserted) and were verified here against the PDFs. PASS.

v1 parity output (verbatim):
```
DIFFERS from v1
  v1:  None
  now: e63027b0f3e4a27d3f96cef02b9e696ff10cf87247120c6709a42f13e74a1965
baseline has entry: False
```
N/A: no v1 baseline. This is a new sub_topic (education/scsc), so "DIFFERS" here only means no entry exists.

## Cross-Era Consistency

- Column eras: one, with the full 6-column header as the era signature. No overlap years.
- Framework-era boundaries:
  - Mean FV total by year: 2020 81.17, 2021 91.71, 2022 86.22, 2023 86.10, 2024 83.06, 2025 83.23. The FMO mean is 74.29 (2024) and 77.50 (2025).
  - There are no >10× jumps. The 2021 rise is the documented COVID enrollment-variance grant (EV mean 15.0 in 2021 against 7.33 / 9.86 / 7.93 in the other pre-2024 years).
  - The 2024 and 2025 shifts in per-measure means follow the re-weighting (DTI mean 11–12.7 pre-2024, 15.31 in 2024, 18.75 in 2025 with the +5 bonus). The declared `series_breaks` 2024 and 2025 cover them.
- Cross-year NULL sweep (skill script): no FLAG or INVESTIGATE lines. `points_earned` and `points_possible` are 0% NULL in every year.
- Series breaks are scoped to `points_earned`, not by indicator. So the 2025 break also stops a 2024→2025 join for fiscal management and oversight, whose only change was the 2f "Approaches" points (10 → 5), and for unchanged measures such as current ratio. This is conservative, not wrong. Noted only.

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| Silent column drops | PASS | Era signature = full bronze header; `school_name` excluded by design; category folded but recoverable from `measure`. |
| Era routing | PASS | Single column era; framework era by `(year, indicator, measure)` join; an unknown year or off-framework pair raises. |
| Filter logic | N/A | No filters (`total_filtered` 0). |
| Normalization map completeness | PASS | 3 of 3 categories, 12 of 12 measure texts; strict map + manifest unmapped guard. |
| `strict=False` casts | PASS | One (`_cast_points`), immediately followed by a raise on any NULL/unparsed value. |
| Dedup keys + tie-break | PASS | Keys are unique in bronze; a dedup that removes rows raises; totals derived after dedup. |
| Year extraction | PASS | `school_year_map` requires two consecutive 4-digit years; ending year. |
| `-` category restore | PASS | Airtight (4f above). |
| §4b masks (5b) | PASS | None needed, none applied. |
| Contract prose: 2024-25 gap | MEDIUM | "5 to 15 points" is refuted; the gap is exactly 5 (Fix 1). |
| 2023-24 late-audit schools | MEDIUM (judgment) | Gold differs from SCSC's published scores for 2 school-years (Judgment Call 1). |

## Required Fixes

### Fix 1: Contract overstates the 2024-25 New/Old Method gap ("5 to 15 points"); it is exactly 5 points
- **Severity**: MEDIUM
- **Issue**: The served contract tells REST/MCP/Data Talk that for the 17 schools whose Old Method score was higher, SCSC's published fiscal viability score is "5 to 15 points" above the gold total. It is exactly 5 points above for every one of the 17. A consumer would get a grounded-but-wrong range.
- **Evidence**:
  - Parsing every school's "SECTION II: FINANCIAL PERFORMANCE- New Method" and "- Old Method" pages in `scsc_cpf_report_all_schools_2024-25.pdf` printed: `gold FV == New method: 48 of 48`, `equal 23 new higher 8 old higher 17`, `old-higher gaps [5]`.
  - All 17: 7820120 95→100, 7820412 95→100, 7820614 95→100, 7820616 95→100, 7830612 95→100, 7830614 95→100, 7830624 85→90, 7830625 95→100, 7830626 95→100, 7830633 95→100, 7830634 95→100, 7830640 95→100, 7830642 95→100, 7830643 85→90, 7830644 85→90, 7830648 60→65, 7830649 75→80.
  - Structurally, a gap above 5 is impossible. Old minus New differs only on 1f DAR (20 vs 15, `scsc_cpf_framework_2023-24.pdf` vs `…2024-25.pdf`: "Debt to Asset Ratio is less than 95 percent 20" / "15") and on the New-only DTI bonus ("If Yes (5 points)"). So Old − New ∈ {−5, 0, +5}.
  - The structure doc's own three examples are all 5-point gaps (95/100, 75/80, 85/90).
  - Contract text: purpose "SCSC's published fiscal viability score is 5 to 15 points above the total here"; `points_earned` description "5 to 15 points higher for the 17 of 48 schools"; limitations "is 5 to 15 points higher for 17 of 48 schools".
- **Location**: `transform.py` `_emit_contract()`: the `description=` string, the `points_earned` column `description`, and `limitations_extra=`. Also the module docstring ("5-15 points") and `bronze-data-structure.md` ETL Consideration 9 ("5 to 15 points").
- **Suggested fix**: Replace "5 to 15 points" with "5 points" in all three contract strings. Optionally add the reason: "the 2023-24 method gave debt to asset ratio 20 points rather than 15 and had no building-debt bonus". Correct the docstring and the structure doc in the same change. This is prose only, outside `schema_hash`: no version bump. Re-run the transform.

## NEEDS_JUDGMENT

### Judgment Call 1: Two 2023-24 school-years (late audits) differ from SCSC's published scores
- **Severity if confirmed**: MEDIUM
- **Suspicion**: For two schools that submitted their 2023-24 audits after December 1, the bronze points summed in gold 2024 disagree with the fiscal viability / fiscal management scores SCSC published for that year. SCSC published them twice: in the 2023-24 report and again in the 2024-25 report's track record.
- **Evidence available**:
  - Zest Preparatory Academy 7830645: gold 2024 FV 30 / FMO 35. Bronze: CR "0", Days Cash "0", DTI "10", Default "10", EM "0", DAR "10"; GAAP "0", Federal "0", LUA "15", Own "20", EV "0", Timely "0".
    - 2023-24 report summary: `Zest Preparatory Academy Charter School  DNM  65/55  73`.
    - 2024-25 report track record (p.356): `Financial Performance  NA  NA  65/55  25/35`.
  - RISE Preparatory 7830647: gold 2024 FV 35 / FMO 15. Bronze: CR "15", Days Cash "0", DTI "10", Default "10", EM "0", DAR "0"; GAAP "0", Federal "0", LUA "15", Own "0", EV "0", Timely "0".
    - 2023-24 report summary: `Rise Preparatory Charter School  Varied  65/35  51`.
    - 2024-25 track record (p.271): `65/35  65/55`.
  - The 2023-24 report's detail pages for both schools leave "Points Earned" blank and end with `Financial Designation Earned = No Score Available`. 2(f) reads "did not receive any points because it did submitted its audit late, after Decemeber 1".
  - Rise's detail page explains 2(a) GAAP as "The school received all possible points…" (20). Bronze has GAAP "0", and 20 + 15 (LUA) = 35, SCSC's published FMO. Zest's published FMO (55) is also bronze + 20.
  - Designation is unaffected: both versions are below 70 on both indicators, so Does Not Meet, which matches `financial_designation` "Does Not Meet" for both. That is why Consideration 11's check cannot see this.
  - All other published 2023-24 scores match gold, so this is not a systematic shift.
- **Why uncertain**: The data download (GDAC zip, Last-Modified 2026-09-17) is the stated source and is newer than both reports, so it could hold a later rescoring. But the 2024-25 report (2026-04-29) still prints 65/55 and 65/35, and the Rise GAAP explanation supports SCSC's figure. Which set is authoritative cannot be proved from the files.
- **Location**: `transform.py` (bronze published as-is); contract `points_earned` description and `limitations_extra`.
- **If confirmed, suggested fix**: Keep the bronze points (the data download is the source) and add a contract caveat. For example: "2024 (2023-24): for Zest Preparatory Academy (7830645) and RISE Preparatory (7830647), whose audits were late, these totals (30/35 and 35/15) differ from the scores SCSC's CPF reports publish (65/55 and 65/35); the financial designation (Does Not Meet) is the same." Alternatively, if Shane prefers SCSC's published figure, NULL those two school-years' 2024 rows through a recorded §4b-style mask with a reason. Record the finding in the structure doc either way.

## Notes

- schema_hash `ea6346bea5592cb67e4b7ba3598f306506c5ba6c82c9dab2fa7c9708e688f98b`; current gold sha256 `e63027b0f3e4a27d3f96cef02b9e696ff10cf87247120c6709a42f13e74a1965`.
- Validation: 20 pass / 0 fail / 0 warning; 14 contract quality checks pass; 51 of 51 district keys resolve (11 `state_charter`, 40 `commission_charter`, one school each).
- The recorded decisions were checked and confirmed, not just accepted:
  - grain with `indicator` and `measure`;
  - derived `all` totals;
  - per-framework `points_possible`;
  - pre-2024 near-term + sustainability carried as `fiscal_viability`;
  - `indicator` declared `non_additive`;
  - series breaks 2024 and 2025;
  - 2025 rows carrying the New Method points.

  The only correction is the size of the gap (Fix 1).
- The Amana 2023-24 "90/65" in the 2023-24 report's summary table is an SCSC typo. Its detail page and the 2024-25 track record both give 90/60, which equals gold.
- Not checked: the underlying ratios (measure values such as current ratio 5.451) are not in bronze, so the per-measure thresholds were verified only through points totals and the reports' per-measure points.

# Data Review: new_permanent_residents

**Date**: 2026-09-25
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Re-review of contract 1.1.0. It adds `region_of_birth` and replaces the contract-wide
`zero_is_real=false` with `zero_is_real_until_year = 2022`.

**The data is right, and both changes are correct against bronze.**

- **1.0.0 rows unchanged.** I downloaded the approved 1.0.0 gold from R2 (read-only). Its
  hash is `2e02c9cb…c19a27e`, equal to `approved_gold_sha256`. I joined it to the new gold
  on the old grain. All 46,873 old rows match the new gold's `region_of_birth = 'all'` rows
  in both metrics: 0 unmatched rows and 0 value differences.
- **The 7 added region rows** equal the Georgia column of the `LPRSuppTable 1` REGION block
  cell for cell. They sum to 35,100.
- **The FY2022 zero boundary is right.**
  - All 21,488 gold zeros in FY2007–FY2022 are county combinations OHSS does not list,
    so they are exact zeros.
  - In FY2023–FY2024, 1,022 of the 4,201 zeros are listed cells rounded to 0 (1–4 people).
  - No state row is 0 in any year.
- **Independent re-derivation.** I re-extracted all 43,126 Georgia bronze cells with my own
  reader. They reproduce every county row of `num_new_lprs` (46,835 rows, 0 mismatches),
  and my own calibration reproduces the pinned county-total estimates.

**One LOW fix.** A new `limitations` sentence dates state rounding to FY2023. Bronze and the
contract's own text say state figures are rounded in every year.

v1 parity: N/A — no v1 baseline for immigration.

## Manifest Verification

| Column | Map entries | Bronze values seen | Unmapped | Status |
|---|---:|---:|---:|---|
| `class_of_admission` | 17 (16 classes + the double-space `Parents` variant) | 17 | 0 | PASS |
| `country_of_birth` | 217 (county workbooks + Supp Table 1 COUNTRY block, merged) | 217 | 0 | PASS |
| `region_of_birth` (new) | 7 | 7 | 0 | PASS |
| `county_fips` | 7 | 7 | 0 | PASS |

**2a Completeness.**
- **Class:** all 16 documented classes were seen, plus the C1 double-space spelling
  `Immediate Relatives -  Parents`.
- **Region:** all 7 labels the structure doc documents for the REGION block were seen (Africa,
  Asia, Europe, North America, Oceania, South America, Unknown).
- **County:** all 7 documented Georgia counties were seen.
- **Country:** the Georgia rows use a subset of the 242 national names. `Non-quota immigrant`
  (national, FY2007) never occurs in a Georgia row (see Notes).

**2b Correctness. Every entry was checked.**

- **`region_of_birth`: all correct.**
  - Africa→`africa`, Asia→`asia`, Europe→`europe`, Oceania→`oceania`,
    South America→`south_america`, Unknown→`unknown`.
  - North America→`north_america` is also correct. OHSS's North America includes Mexico,
    Central America and the Caribbean. Proof from bronze: the Georgia COUNTRY cells of 22
    North American countries (Mexico 4,540, Jamaica 2,060, Cuba 1,490, …) sum to 12,070,
    against the REGION cell of 12,110. So it is correctly kept distinct from the ACS
    `northern_america`.
  - The map equals naturalizations' local copy (pinned in `tests/test_dhs_ohss_countries.py`,
    which passes). The contract enum is identical to naturalizations'.
- **`class_of_admission`: all 17 entries correct.**
  - The three `Immediate Relatives` labels map to spouse, parent and child. Both `Parents`
    spellings map to `immediate_relative_parent`.
  - `Family Preference 1st`–`4th` map to `family_preference_*`, and `Employment Preference
    1st`–`5th` to `employment_preference_*`. `3rd Skilled` and `3rd Unskilled` stay distinct.
  - `Diversity Program`→`diversity`; `Refugee and Asylee Adjustments`→`refugee_asylee_adjustment`;
    `Other`→`other` (OHSS's residual).
- **`country_of_birth`: all correct.**
  - The 26 served names map to their slugs, including `China, People's Republic`→`china`,
    `Korea, South`→`south_korea` and `Burma`→`burma`.
  - `Unknown` and `Stateless` map to `unknown`. Stateless people's country of birth is
    unrecorded, so this is a defensible reading, and the contract documents it.
  - The other 189 labels map to `other`. They include `Georgia` (the country, correctly not
    the state), `Other2` (the OHSS residual), `Hong Kong`, `Taiwan`, `Macau`, the dissolved
    states, `United States`, and every rename variant (`Swaziland`/`Eswatini…`,
    `Macedonia`/`North Macedonia…`).
- **`county_fips`: all 7 correct.** Chatham 13051, Clayton 13063, Cobb 13067, DeKalb 13089,
  Forsyth 13117, Fulton 13121, Gwinnett 13135.

**2c Contract cross-check.** For every column, `gold_values_produced` plus `all` equals the
contract enum: class 16+1, country 28+1, region 7+1.

**2d Unmapped.** 0 for every column.

**2e Asian/PI conflation: N/A.** There is no `demographic` column; the validator logs
"No demographic column (skipped)".

**2f Mutual exclusivity: PASS.** The topic has no demographic column. The analogous risk is
two partitions of the same total: `country_of_birth` and `region_of_birth`, both published
for FY2024 state rows. They sit on separate axes, each with its own `all`, and are never
crossed.
- Quality check `country_and_region_never_crossed` passes (count 0).
- Gold confirms it: the 7 region rows have `country_of_birth = 'all'` and the 28 country rows
  have `region_of_birth = 'all'`.
- This is the approved `naturalizations` convention.

**Row-count reconciliation.** GA listed cells are from my independent re-extraction. Expected
gold is 493 × counties + state rows. All years match the manifest and the parquet.

| FY | Bronze (manifest) | Explicit filtered (non-GA) | GA cells (independent) | GA counties | State rows | Expected gold | Gold |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2007 | 80,222 | 77,565 | 2,657 | 6 | 0 | 2,958 | 2,958 |
| 2008–2010 | 81,701 / 81,881 / 80,292 | 79,204 / 79,388 / 77,892 | 2,497 / 2,493 / 2,400 | 5 | 0 | 2,465 | 2,465 |
| 2011–2014 | 79,360 / 77,324 / 80,512 / 79,332 | 77,080 / 75,110 / 78,304 / 77,179 | 2,280 / 2,214 / 2,208 / 2,153 | 4 | 0 | 1,972 | 1,972 |
| 2015–2016 | 77,894 / 82,104 | 75,411 / 79,441 | 2,482 / 2,662 | 6 | 1 | 2,959 | 2,959 |
| 2017–2019 | 80,733 / 79,515 / 80,200 | 78,353 / 77,200 / 77,814 | 2,379 / 2,314 / 2,385 | 5 | 1 | 2,466 | 2,466 |
| 2020 | 70,184 | 68,001 | 2,182 | 6 | 1 | 2,959 | 2,959 |
| 2021 | 67,365 | 65,187 | 2,177 | 7 | 1 | 3,452 | 3,452 |
| 2022 | 82,459 | 79,959 | 2,499 | 6 | 1 | 2,959 | 2,959 |
| 2023 | 83,441 | 80,820 | 2,620 | 6 | 1 | 2,959 | 2,959 |
| 2024 | 78,960 | 76,261 | 2,524 | 6 | **36** | **2,994** | **2,994** |

- **FY2015–FY2023:** bronze minus filtered equals the GA cells plus 1 (the Table 4 row).
- **FY2024:** bronze minus filtered is 2,699 = 2,524 GA cells + 1 Table 4 row + 167 COUNTRY
  rows + 7 REGION rows.
- **FY2024 gold** is 6 × 493 + 1 total + 28 country rows + 7 region rows = 2,994.
- **Parquet total** is 46,880, equal to the manifest's `total_gold` (46,873 + 7).
- **Read loss:** the manifest has no `read_loss` section, so zero events.

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| `State of Residence` (county workbooks) | — (filter: `Georgia` rows kept, the rest logged by reason) | CORRECTLY EXCLUDED |
| `County of Residence` | `county_fips` | MAPPED |
| `Country of Birth` | `country_of_birth` | MAPPED |
| `Major Class of Admission` | `class_of_admission` | MAPPED |
| `Admissions` | `num_new_lprs` (and `num_new_lprs_estimated`) | MAPPED |
| Fiscal year (filename + title; Table 4 headers; Supp title) | `year` | MAPPED |
| Table 4 `Georgia` row, `2015`…`2024` | `num_new_lprs`, state rows | MAPPED |
| LPRSuppTable 1 Georgia column × COUNTRY block | `country_of_birth` state rows, FY2024 | MAPPED |
| **LPRSuppTable 1 Georgia column × REGION block** | **`region_of_birth` state rows, FY2024** | **MAPPED (new; matches the structure doc's updated classification row and ETL consideration 10)** |
| Table 4 `Total`, `Other1`, `Unknown`; both Supp `Total` rows | — (Total rows are pinned cross-checks only) | CORRECTLY EXCLUDED |
| Other yearbook sheets; title, blank and footnote rows | — | CORRECTLY EXCLUDED |
| — | `num_new_lprs_estimated` | DERIVED: a documented platform estimate (Shane, 2026-09-24); unchanged in this round |

**Contract prose fidelity.** I audited `purpose`, `usage`, `limitations`, `null_semantics`
and each column description against the structure doc. The new region text holds:
- "separate … never crossed";
- "FY2024 only";
- "sum to 35,100";
- "'unknown' … the same people" (Georgia 50 = 50, and nationally 2,430 = 2,430);
- the North America scope.

One contradiction is new in 1.1.0: the "Zeros:" sentence (Fix 1). Every other claim agrees
with bronze.

## Value-Level Spot Checks

**New region rows** (bronze: `LPRSuppTable 1`, Georgia column, REGION block, under the title
"…BY STATE OR TERRITORY OF RESIDENCE AND REGION AND COUNTRY OF BIRTH: FISCAL YEAR 2024").

| Bronze label | Bronze Georgia cell | Gold row (state, class `all`, country `all`) | Verdict |
|---|---:|---:|---|
| `Total` (REGION block) | 35100 | not emitted; the state total 35,100 comes from Table 4 | MATCH |
| `Africa` | 5360 | `africa` 5,360 | MATCH |
| `Asia` | 12120 | `asia` 12,120 | MATCH |
| `Europe` | 1390 | `europe` 1,390 | MATCH |
| `North America` | 12110 | `north_america` 12,110 | MATCH |
| `Oceania` | 90 | `oceania` 90 | MATCH |
| `South America` | 3980 | `south_america` 3,980 | MATCH |
| `Unknown` | 50 | `unknown` 50; COUNTRY-block `Unknown` is also 50, giving gold country `unknown` 50 | MATCH |

Region feasibility against the served state country rows, all consistent:
- North America 12,110 ≥ 8 served North American countries (11,140).
- Asia 12,120 ≥ 10 served Asian countries (10,320).
- Africa 5,360 ≥ 3,090.
- South America 3,980 ≥ 2,990.
- Europe 1,390 ≥ United Kingdom 310.

**Extreme rows**, traced bronze → gold:

| Row | Bronze | Expected | Gold | Verdict |
|---|---|---|---|---|
| Global max, `num_new_lprs` (state FY2024 total) | Table 4 `('Georgia', …, '29470', '35100')`; Supp `Total` row Georgia `35100` | 35,100 | 35,100 / 35,100 | MATCH |
| County max cell (C2) | FY2022 `plcy_lpr_counties_top_200_fy2022_d.xlsx`: Georgia / Forsyth / India / Employment Preference 2nd = `1151` | 1,151 | 1,151 / 1,151 | MATCH |
| Second county max (C1) | FY2012: DeKalb / Burma / Refugee and Asylee Adjustments = `890` | 890 | 890 / 890 | MATCH |
| Max county sum (C3) | FY2024 Gwinnett / Vietnam: 12 listed cells (110, 20, 140, 20, 40, 20, 80, 10, 10, 400, 10, 20); no rounded 0, no `D` | sum = 880 | 880 / 880 | MATCH |
| Max named cell (C3) | FY2024 DeKalb / Afghanistan / Other = `650` | 650 | 650 / 650 | MATCH |
| Max estimate | FY2024 Gwinnett: 616 listed cells, published sum 7,280, no `D` | sum of E[true \| r]. My calibration: mean_withheld 1.554, E0 1.813, E10 7.85, E20 18.717 → 7,575.6 | NULL / 7,576 | MATCH |
| Min estimate | FY2020 Forsyth: published 453, 105 `D` | 453 + 1.554 × 105 = 616.2 | NULL / 616 | MATCH |
| Global min (0), C3 listed | FY2023 Forsyth / Bangladesh / Immediate Relatives - Spouses = `0` (a listed rounded 0) | 0, meaning 1–4 people | 0 / 0 | MATCH |

**Ordinary rows, one per era.**
- **C1**, FY2015 Cobb / Jamaica. Bronze: spouses 26, children 5, parents 6, FP2 4, FP1 5,
  FP4 `D`, EP3 skilled `D`. Gold: the same five values, and NULL/NULL for both `D` cells.
  The all-class total is NULL/NULL because it contains a withheld cell. MATCH.
- **C2**, FY2022 Forsyth / India / EP2 = 1,151 (above).
- **C3**, FY2024 Gwinnett / Vietnam (above).
- **Y**, the Table 4 FY2015–FY2023 Georgia series: 25,920 / 29,570 / 26,240 / 26,730 /
  27,250 / 18,280 / 20,030 / 26,310 / 29,470. All 9 gold state totals match.
- **Supp COUNTRY**, FY2024: `other` = 7,290. I re-derived it from the 167 bronze rows with the
  shared map (other 7,290, unknown 50, total 35,190). MATCH.

**Full reproduction.** My own reader re-extracted all 43,126 Georgia cells and applied the
documented publish rule: no cell → 0; any `D` → NULL; 2+ cells including a rounded 0 → NULL;
else the sum. It reproduces all 46,835 county `num_new_lprs` values (0 mismatches), and no
bronze aggregate lacks a gold row.

**4c Sentinel year attribution: PASS.** Year comes from the filename and the title row, and
they must agree. For example, `2202_0405_…_fy2021_d.xlsx` → 2021 despite OHSS's `2202`
typo, and the manifest records year 2021. Table 4 year headers must equal the title span
"FISCAL YEARS 2015 TO 2024". Supp rows take 2024 from "…: FISCAL YEAR 2024".

**4d Aggregate reconciliation: PASS.**
- Per served country, the FY2024 county published cells are ≤ the state row. The highest
  share is Burma 120/140 = 0.857.
- County estimated totals are 60.8%–73.8% of the state total in every year with one
  (FY2015–FY2024). This matches the "61%-74%" in `limitations`.
- The region rows sum exactly to the total. The country rows sum to 35,190 (+0.26%).

**4e Dedup tie-break: N/A.** No two sources share a key.
- One workbook per fiscal year.
- Table 4 feeds only all × all × all rows.
- Supp COUNTRY rows carry region `all`, and REGION rows carry country `all`.
- The collision guard and "dedup removed 0" hold, and `grain_uniqueness` passes on the
  5-column grain.

**4f Suppression semantics: PASS.**
- A `D` cell (FY2021 Clayton / Brazil / Immediate Relatives - Parents) → NULL/NULL.
- A C3 sum that includes rounded 0s (FY2023 Forsyth / Bangladesh; all 5 listed classes are 0)
  → the all-class total is NULL/NULL.
- `null_tally` totals 11,348, equal to the gold `num_new_lprs` NULL count. The estimate
  column's NULLs are 11,253 = 11,348 − 95 estimated county totals.

## Validation Cross-Read

- **`_validation.json`:** passed. 22 pass / 0 fail / 0 warning, at 2026-09-26T03:06:54Z (after
  the manifest's `generated_at`).
  - `contract_parquet_schema`: all 28 files match.
  - `grain_uniqueness` on `['year', 'county_fips', 'country_of_birth', 'region_of_birth',
    'class_of_admission']`: pass.
  - `contract_quality_sql`: all 28 pass. That is 21 last round, plus
    `region_of_birth_in_allowed_values`, 5 region checks and `zeros_exact_through_withheld_era`.
  - `foreign_keys`: all 7 county keys resolve.
- **`schema_hash`:** `4e75525b8038922ad88f2b95a488125e1a79bfabc9aab37e63473f36a6eff092`
  (version 1.1.0).
  - A minor bump is correct for a new additive column whose `all` value carries every 1.0.0
    row unchanged.
- **§4b masking audit: PASS.** The transform has no `_null_*` helpers and the manifest has no
  `masked_values` section. Every NULL is OHSS withholding or an inexact sum. Both are tallied
  by reason and cell kind in `null_tally`, and documented in `null_meaning`.
- **§15b coverage: PASS.** The new invariants are all authored:
  - never crossed;
  - region rows are state rows with class `all`;
  - both breakdowns complete together (28 + 7) or absent;
  - region rows reconcile to the total within rounding (tolerance 40);
  - `unknown` is equal on both axes;
  - no state 0 through the zero-boundary year.
  Existing checks that select the state total now also pin `region_of_birth = 'all'`
  (`state_totals_match_table4`, `state_country_rows_reconcile`, `county_leaves_within_state_total`,
  `county_total_estimates_within_state_total`), so none of them picks up a region row. I found
  no missing invariant.
- **Zero boundary (`zero_is_real_until_year = 2022`): PASS.** Derived by `zero_exact_through`
  from content-confirmed eras (C1/C2 through FY2022, C3 from FY2023). It refuses interleaved
  eras and any state 0 at or before the boundary. My independent zero anatomy:

| Era | Gold zeros | Unlisted combination (exact 0) | Listed cell rounded to 0 (1–4 people) |
|---|---:|---:|---:|
| FY2007–FY2022 (C1/C2) | 21,488 | 21,488 | 0 |
| FY2023–FY2024 (C3) | 4,201 | 3,179 | 1,022 |
| State rows, any year | 0 | — | — |

  The smallest published Georgia withheld-era value is 4. Every rounded-era Georgia value is
  a multiple of 10. `zero_is_real: false` is kept for boolean-only readers.
  `tests/test_npr_region_zero.py` (7) and `tests/test_dhs_ohss_countries.py` (52) pass.
- **v1 parity** output, verbatim:
  ```
  DIFFERS from v1
    v1:  None
    now: fb5ed0655e7deff298b469f77fa5feb1540d1b3fa8e8102b1c5e7ddbc2f690c8
  entry present: False
  ```
  N/A: there is no v1 baseline for the immigration domain.

## Cross-Era Consistency

- **Overlap years:** none (one workbook per fiscal year; the state and county grains never
  share a key).
- **Era boundaries.** County estimated totals in FY2022 (C2) → FY2023 (C3):
  - Gwinnett 5,547 → 6,829; Fulton 4,549 → 4,441; DeKalb 2,900 → 3,500; Cobb 2,443 → 3,030;
    Chatham 1,489 → 1,116.
  - Forsyth 2,166 → 1,038. This drop is bronze-driven: published cells 1,955 → 810, and FY2022
    carries the 1,151-person India EP2 cell. FY2024 Forsyth is 1,074, so it is not a
    reverting spike.
  - C1 → C2 (FY2019 → FY2020) falls with the FY2020 national drop (Table 4 U.S. 1,031,770 →
    707,360; Georgia 27,250 → 18,280).
  - No >10x jump and no reverting 1.5–2x shift anywhere.
- **Cross-year NULL sweep:** no FLAG and no INVESTIGATE.
  - `country_of_birth`, `region_of_birth` and `class_of_admission` are 0% NULL.
  - The two metrics peak at 29.4% and 29.2% NULL (OHSS withholding), in every year.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | The five bronze columns are selected by name. `detect_era_by_columns` requires all five. |
| Era routing | PASS | The prose signature is confirmed by content (`D` present and min 4; or no `D` and all multiples of 10), and the per-file profile is pinned. |
| Filter logic | PASS | Non-Georgia rows are logged and recorded by reason (independent-city and `Unknown`/`Unknown` counts). |
| Normalization map completeness | PASS | All maps are strict (`replace_strict`; region and class raise on an unseen label; country via `country_slug`). |
| `strict=False` casts | PASS | Only on `Admissions`. Any non-`D` non-numeric value raises. |
| Region parse (`_supp_blocks` / `serve_regions`) | PASS | The block runs from its label row to the next label or the first empty Georgia cell, and must open with `Total`. The 7 values and the Total are pinned (`EXPECTED_SUPP_REGIONS`). The sum must equal the total, and the served set must equal `REGION_OF_BIRTH_PARTS`. |
| Dedup keys + tie-break | PASS | Collision guard, then `deduplicate_by_levels` must remove 0. `LEVEL_KEYS` include `region_of_birth`. |
| Year extraction | PASS | Filename and title must agree; Table 4 headers must match the title span. |
| Zero-boundary derivation | PASS | Derived from the eras, not hardcoded, in `null_semantics` and the quality check. It is hardcoded as "FY2022"/"FY2023" in the Zeros prose (Fix 1). |
| §4b masks (Step 5b) | PASS | None; not applicable. |

## Required Fixes

### Fix 1: The "Zeros" sentence dates state rounding to FY2023
- **Severity**: LOW
- **Issue**:
  - The new `limitations` sentence reads: "From FY2023, county and state, OHSS rounds to the
    nearest 10, so a 0 may be 0-4 people."
  - It implies that state rows became rounded at FY2023. In fact every state figure is
    OHSS-rounded in every year: the Yearbook 2024 Table 4 values for FY2015–FY2024 are all
    rounded.
  - What starts at FY2023 is county rounding. The first small state cells arrive with the
    FY2024 breakdowns.
  - The zero boundary itself (2022) is correct. Only the stated reason is wrong.
  - I grade this LOW, not MEDIUM:
    - The literal claim is true.
    - The correct fact is stated twice elsewhere in the same contract.
    - The sentence falls outside Data Talk's 500-character `limitations` lead.
    - No state 0 exists that could be misread.
- **Evidence**:
  - Structure doc, Eras table, row Y: "FY2015–FY2024 (Table 4) … | rounded to the nearest 10;
    no withheld cells". The Table 4 section adds: "All 560 values are integers, no nulls, all
    multiples of 10".
  - Bronze Table 4: `('Georgia', '25920', '29570', '26240', '26730', '27250', '18280',
    '20030', '26310', '29470', '35100')`. The FY2015–FY2022 values are all multiples of 10.
  - The contract contradicts itself. Its `zeros_exact_through_withheld_era` description says
    "State rows are OHSS-rounded in every year". The `num_new_lprs` description says "County
    rows FY2023-FY2024 and all state rows are rounded by OHSS". `limitations` also says "State
    figures are OHSS's own, rounded to the nearest 10".
- **Location**: `_disclosure_limitations` in `transform.py`, the "Zeros:" string (lines
  2059–2063).
- **Suggested fix**:
  - Reword it, deriving the years from `notes["zero_is_real_until_year"]`, which is already
    set before `emit_contract` runs. For example:
    > "Zeros: through FY{until} every published 0 is an exact zero: a county country x class
    > combination OHSS does not list (its smallest published cell is 4 and a withheld cell
    > is NULL). State figures are rounded to the nearest 10 in every year, but none is 0
    > through FY{until}. From FY{until+1} county cells are rounded to the nearest 10 too, so
    > a county or state 0 may be 0-4 people."
  - Re-run the transform. Gold stays byte-identical, and `schema_hash` is unchanged (prose sits
    outside the hash).

## Notes

- **Identifiers**
  - `schema_hash` `4e75525b8038922ad88f2b95a488125e1a79bfabc9aab37e63473f36a6eff092`, version
    1.1.0.
  - Local gold sha256 is `fb5ed0655e7deff298b469f77fa5feb1540d1b3fa8e8102b1c5e7ddbc2f690c8`.
    The approved baseline is `2e02c9cb…c19a27e`, which is the current R2 object set,
    confirmed by hash. Re-approval is needed.
- **Validation:** 22 / 0 / 0; 28/28 contract quality checks. The new tests pass (59 across
  the two files).
- **Last round's items are resolved.**
  - Fix 1 ("exactly"/"published figure" provenance wording): no such phrase remains in the
    contract.
  - Judgment Call 1 ("+/-10%"): the lead now reads "the truth may be about 6% lower to 14%
    higher", and the key-metric description says "the hard bounds are wider from FY2023".
- **Deploy ordering (for the caller).** This is an additive schema change to a served topic.
  - If the 1.1.0 gold reaches R2 while production still runs the 1.0.0 contract, an FY2024
    state query pinned only to `country_of_birth = 'all'` and `class_of_admission = 'all'`
    returns 8 rows (the total plus 7 region rows) instead of 1.
  - If the 1.1.0 contract deploys before the gold, it references a column the R2 parquet
    lacks.
  - Push the contract and `rclone copy` the gold together, then restart Railway (per the
    memory note on schema gold copies).
- **Minor, not findings**
  - The shared vocabulary text says `unknown` includes "the FY2007 'Non-quota immigrant' code".
    That label never occurs in a Georgia row (it is absent from the manifest's
    `bronze_values_seen`). This is harmless shared prose.
  - The generic REST description (`router_factory.py`) renders the until-year as "later zeros
    may be suppressed cells". For this topic "rounded 0-4" is more precise. Data Talk's
    `zeros:` line already says "withheld or rounded small counts".
- **FY2023+ zeros are flagged cautiously.** From FY2023, 76% of county zeros (3,179 of 4,201)
  are exact, unlisted combinations. Gold cannot tell them apart from listed rounded 0s, so
  "may be 0-4" for the whole era is the correct, cautious claim.

# Data Review: per_pupil_expenditure

**Date**: 2026-10-24
**Reviewer**: Claude (automated data review)
**Status**: NEEDS_JUDGMENT

## Summary

The FY2025 refresh is faithful to bronze. An independent openpyxl read of the two new
workbooks matches every FY2025 gold cell exactly: 1,260 of 1,260 district cells and
27,312 of 27,312 school cells, with no missing or extra keys. All 19 FY2014-FY2024
parquet files are byte-identical to the pre-refresh snapshot. The FY2023/FY2024
back-window blocks of the 2025 files fill no NULL cell and add no key; the empty
FY23/FY24 rows for new schools (37 + 21) are dropped under the existing all-null
reason. Every re-measured count, maximum and exception in the refreshed contract prose
is true of the gold. There are no required fixes. Three judgment items remain: the
unserved `District_Excluded_Amt_{yy}`, the FY2025 charter `pct_of_district_enrollment`
= 1.0 break, and the still-open tiny-FTE caveat from the 2026-09 review, which FY2025
makes more prominent. v1 parity: **N/A**. This derived topic has no v1 baseline entry.

## Manifest Verification

**Categorical maps.** `categorical_mappings` is `{}`. This topic has no categorical or
`demographic` column, so steps 2a-2d are N/A. The `_validation.json` `demographics`
check reports "No demographic column (skipped)".

- Risk 1 (Asian/PI conflation): **N/A**. There is no `demographic` and no `pct_asian`
  column, and the NHPI grep on the shared bronze doc printed `NO_NHPI_LABEL_IN_BRONZE`.
- Risk 6 (mutual exclusivity): **N/A**. There is no demographic column.

**Freshness and preconditions.**

- Transform mtime is 2026-10-25T02:15:20Z, `_fesr_shared.py` is 02:05Z and the bronze
  doc is 02:04Z. All are earlier than the manifest's `generated_at` (02:16:16Z), and
  `_validation.json` (02:18:25Z) is `passed: true`, so the artifacts are FRESH.
- `scripts/check_bronze_freshness.py education gosa financial_efficiency_star_rating`
  printed "PASS: all 19 bronze file checksums match; no unanalyzed files".
- `read_loss` has 4 events, all with `lost_rows: 0` and a `note` (0 unacknowledged):
  - 2025 district: `District_Excluded_Amt_23/24/25`, 180 non-null cells each (new).
  - 2025 school: `State_Local_Exp_PPE_Avg` / `Federal_Exp_PPE_Avg`, 2,239 each (new).
  - 2019 and 2024 school: the same two split columns (unchanged).

**Row-count reconciliation** (manifest `row_counts`, old snapshot vs new):

| Year | Bronze old→new | Gold old→new | Filtered old→new | Composition of the change | Assessment |
|------|----------------|--------------|------------------|---------------------------|------------|
| 2014-2022 | unchanged | unchanged | unchanged | — | OK (identical) |
| 2023 | 4,902 → 7,358 | 2,447 → 2,447 | 2,455 → 4,911 | +180 district FY23 rows from the 2025 file (merged) + 2,276 school FY23 rows (2,239 collapsed onto base keys + 37 all-null new-school rows) | OK |
| 2024 | 2,455 → 4,911 | 2,455 → 2,455 | 0 → 2,456 | +180 district FY24 rows from the 2025 file (merged onto the 2024 file's rows) + 2,276 school FY24 rows (2,255 collapsed + 21 all-null) | OK |
| 2025 | — → 2,456 | — → 2,456 | — → 0 | 180 district + 2,276 school; FY2025 appears only in the 2025 files | OK |

- **Filter-reason deltas** match the bronze arithmetic exactly. The three reasons
  affected:
  - `district_fiscal_year_overlap_merged` went from 1,440 to 1,800 (+360 = 2 × 180).
  - `school_fiscal_year_overlap_merged_first_non_null` went from 11,123 to 15,617
    (+4,494 = 2,239 + 2,255).
  - `all_null_fact_row_dropped_school_absent_from_fiscal_year` went from 167 to 225
    (+58 = 37 + 21).
- **Unchanged reasons**: `school_code_restated_in_later_publication` (22) and
  `no_expenditure_facts_row_kept_only_in_financial_efficiency_star_rating` (4).
- `filtered == filtered_explicit` holds in every year.
- **Empty-row count confirmed in bronze**: the 2025 file has 37 rows with an entirely
  empty FY23 `Sch_` block and 21 with an empty FY24 block. Examples are `604/0102`
  Baker County Elementary (`Sch_Amt_23=None`, `Sch_PPE_23=None`, `Sch_PPE_25=16426.11`)
  and `607/0301` Austin Road Elementary.
- **Gold rows per year**: 180 district rows every year FY2014-FY2025. School rows are
  2,245 / 2,252 / 2,253 / 2,251 / 2,258 / 2,265 / 2,267 / 2,275 / 2,276 for
  FY2017-FY2025, each equal to that year's own file (FY2018 is the 2018 file minus its
  4 no-fact rows).
- The parquet row sum is 22,502, which equals the manifest `total_gold`.
- `files_processed` routes `..._district_2025.xlsx` to `era_2025` (180 rows × 33 cols)
  and `..._school_2025.xlsx` to `era_2025` (2,276 × 80).
- `masked_values` is identical to the old manifest (23 events; FY2025 adds no mask).

## Column Coverage

Coverage below is for the two FY2025 workbooks. Earlier-era coverage is unchanged and
the earlier gold is byte-identical. All 33 district and 80 school bronze columns are
accounted for.

| Bronze column (2025 files) | Gold column | Status |
|---|---|---|
| `system_id` (both files) | `district_code` | MAPPED (zfill 3; 3-digit 601-793 district, 3/7-digit on school rows) |
| `school_id` | `school_code` | MAPPED (zfill 4; 1,594 3-digit + 682 4-digit ids) |
| `District_Amt_{yy}` / `Sch_With_CC_{yy}` | `total_expenditures` | MAPPED |
| `District_Federal_Amt_{yy}`, `District_State_Local_Amt_{yy}` | `federal_expenditures`, `state_local_expenditures` | MAPPED (district-only) |
| `District_K12_Enrollment_{yy}` / `Sch_K12_Enrollment_{yy}` | `fte_enrollment` | MAPPED |
| `District_PPE_{yy}` / `Sch_PPE_{yy}` | `per_pupil_expenditure` | MAPPED |
| `District_Federal_PPE_{yy}` / `Sch_Federal_PPE_{yy}` | `federal_per_pupil_expenditure` | MAPPED |
| `District_State_Local_PPE_{yy}` / `Sch_State_Local_PPE_{yy}` | `state_local_per_pupil_expenditure` | MAPPED |
| `Sch_Amt_{yy}`, `Sch_Federal_Amt_{yy}`, `Sch_State_Local_Amt_{yy}` | `included_expenditures`, `included_federal_expenditures`, `included_state_local_expenditures` | MAPPED (school-only; key label "FY25 School Included Expenditures") |
| `Sch_Excluded_{yy}` | `excluded_expenditures` | MAPPED (school-only) |
| `Sch_With_Fed_CC_{yy}`, `Sch_With_State_CC_{yy}` | `total_federal_expenditures`, `total_state_local_expenditures` | MAPPED |
| `Sch_Weight_{yy}` | `pct_of_district_enrollment` | MAPPED (already 0-1; key "School as Proportion of FY25 District Enrollment") |
| `District_Excluded_Amt_{yy}` | — | NOT CARRIED, ledgered `read_loss` (deferred owner decision; Judgment Call 1) |
| `District_SingleScore_{yy}` / `Sch_SingleScore_{yy}` | — | CORRECTLY EXCLUDED (`ccrpi_single_score` dropped from both derived topics) |
| `PPE_Avg`, `SS_Avg`, `PPE_pctl`, `FESR` | — | CORRECTLY EXCLUDED (rating family → `financial_efficiency_star_rating`) |
| `State_Local_Exp_PPE_Avg`, `Federal_Exp_PPE_Avg` | — | CORRECTLY EXCLUDED (accepted loss, ledgered) |
| `District_Enroll_{yy}`, `Sch_Central_*`, `Charter_*Dist_Allocation_*`, `Sch_Total_Weighted_*CC_*` | — | CORRECTLY EXCLUDED (allocation workings, as in 2019-2024) |
| `SystemName`, `SchName`, `sys_sch`, `note` | — | CORRECTLY EXCLUDED (dimension attributes / redundant id / missing-rating note) |

Every FY2025 gold column traces to a bronze column. The `_district_pattern_f_map` and
`_school_era_2025_map` rename maps match the bronze doc's column-diff tables line by
line, with no typos. The district reader also requires the ledgered
`District_Excluded_Amt_*` headers, so the ledger cannot name an absent column.

**Contract prose fidelity.** I checked the served `purpose`, `limitations`, column
descriptions and `null_meaning` against the bronze doc and gold. I found **no
contradictions**. The year ranges (district FY2014-FY2025, school FY2017-FY2025), the
suppression statement ("No suppression markers in any numeric column"), the 0-1 scale
of `Sch_Weight`, the no-demographic statement and every `not_in_gold` claim all agree.
The FY2022 CCA/alternative-program claim holds for FY2025: the 2025 school key labels
`Sch_With_CC_25` "FY25 Included School Expenditures + Allocated Central Costs +
Allocated CCA Costs for High Schools ... + Allocated Alternative Program Costs".
Re-measured figures are verified under Validation Cross-Read.

## Value-Level Spot Checks

**Full-cell trace (strongest evidence).** An independent reader (openpyxl,
`data_only`) built the expected gold from the bronze `_25` columns. Results:

- District FY2025: 180 keys, 1,260 cells, **1,260 exact**, 0 mismatches. All 8
  school-only columns are NULL on every district row.
- School FY2025: 2,276 keys, 27,312 cells, **27,312 exact**, 0 mismatches. The
  district-only columns are NULL on every school row.

**4a — Extreme rows** (FY2025 per-metric extremes; global extremes noted where FY2025
holds them). Bronze values come from the 2025 workbooks.

| Metric | Row | Bronze (2025 file → value) | Gold | Verdict |
|---|---|---|---|---|
| `total_expenditures`, `fte_enrollment`, `state_local_expenditures` MAX (new global max) | district `667` Gwinnett County | `District_Amt_25=2475484584.83`, `District_K12_Enrollment_25=180677`, `District_State_Local_Amt_25=2337199202.1`, `District_PPE_25=13701.16` | 2,475,484,584.83 / 180,677 / 2,337,199,202.10 / 13,701.16 | MATCH |
| `fte_enrollment` MIN (new global min), `per_pupil_expenditure` / `federal_ppe` / `state_local_ppe` FY25 MAX | `646/0205` Dooly County Prep Academy | `Sch_K12_Enrollment_25=1`, `Sch_PPE_25=243148.59`, `Sch_With_CC_25=243148.59`, `Sch_Federal_PPE_25=11090.24`, `Sch_State_Local_PPE_25=232058.35` | 1 / 243,148.59 / 243,148.59 / 11,090.24 / 232,058.35 | MATCH (faithful 1-FTE program; Judgment Call 3) |
| `per_pupil_expenditure` FY25 2nd | `667/0708` Oakland Meadow School (k12) | `Sch_K12_Enrollment_25=64`, `Sch_With_CC_25=13287589.75`, `Sch_PPE_25=207618.59` | 64 / 13,287,589.75 / 207,618.59 | MATCH (same school $182k-$266k every year FY2017-FY2024) |
| `per_pupil_expenditure`, `state_local_ppe` FY25 MIN | `625/0516` Savannah Classical Academy Charter HS | `Sch_PPE_25=2673.36`, `Sch_State_Local_PPE_25=2555.4500000000003`, `Sch_K12_Enrollment_25=68` | 2,673.36 / 2,555.45 / 68 | MATCH |
| `total_expenditures` / `included_*` / `total_state_local` FY25 school MIN | `604/0183` Baker County Learning Academy | `Sch_With_CC_25=157310.54`, `Sch_Amt_25=126104.14`, `Sch_State_Local_Amt_25=121725.12`, `Sch_With_State_CC_25=151791.91`, `Sch_K12_Enrollment_25=6` | identical | MATCH |
| `included_expenditures`, `included_state_local`, `total_state_local` MAX (new global max) | `7820120/0120` Georgia Cyber Academy | `Sch_Amt_25=116791578.73`, `Sch_State_Local_Amt_25=105718844.13`, `Sch_With_CC_25=116791578.73` (charter: no central cost), `Sch_Weight_25=1` | identical; `pct_of_district_enrollment`=1.0 | MATCH |
| `excluded_expenditures` MAX (new global max) | `628/5050` Cherokee High School | `Sch_Excluded_25=86702799.84` | 86,702,799.84 | MATCH |
| `excluded_expenditures` FY25 MIN | `7830647/0647` RISE Preparatory Charter | `Sch_Excluded_25=-5847030.29` | −5,847,030.29 | MATCH (negative preserved) |
| `included_federal_expenditures` FY25 MIN | `672/0290` New Mountain Hill ES | `Sch_Federal_Amt_25=-8818.44`, `Sch_With_Fed_CC_25=136004.22` | −8,818.44 / 136,004.22 | MATCH |
| `federal_ppe`, `total_federal` FY25 MIN | `648/0407` Brighten Academy | `Sch_Federal_Amt_25=0`, `Sch_With_Fed_CC_25=0`, `Sch_Federal_PPE_25=0`, FTE 812 | 0.0 (real zero, `zero_is_real: true`) | MATCH |
| `federal_expenditures` FY25 MAX / MIN | district `644` DeKalb / `752` Webster | `District_Federal_Amt_25=165321929.44` / `445967` | 165,321,929.44 / 445,967.0 | MATCH |
| `state_local_expenditures` FY25 MIN | district `731` Taliaferro | `District_State_Local_Amt_25=4061804.83`, `District_K12_Enrollment_25=178` | 4,061,804.83 / 178 | MATCH |
| `pct_of_district_enrollment` FY25 MIN | `667/0708` | `Sch_Weight_25=0.00039999998989515007` | identical | MATCH (64 / 180,677 = 0.00035, published to 4 dp) |

The global extremes outside FY2025 (`761/0403` FY2022 PPE $544,469.81; `660/0215` /
`660/0116` FY2021 negatives; `7820120/0120` FY2021 excluded −$11.87M; and others) sit
in byte-identical files and were traced in the 2026-09-05 review.

**4b — Ordinary traces (new era).**

- District `657` Floyd County FY2025: bronze `District_Amt_25=126347075.49000001`,
  `District_Federal_Amt_25=6798671.2700000005`,
  `District_State_Local_Amt_25=119548404.22`, `District_K12_Enrollment_25=8509`,
  `District_PPE_25=14848.64`, `District_Federal_PPE_25=799`,
  `District_State_Local_PPE_25=14049.64`. Gold carries identical values in all 7
  columns and NULL in the 7 school-only columns. MATCH.
- School `657/0103` Coosa Middle FY2025: bronze `Sch_Amt_25=6112309.13`,
  `Sch_Federal_Amt_25=346997.5`, `Sch_State_Local_Amt_25=5765311.63`,
  `Sch_Excluded_25=534854.24`, `Sch_Weight_25=0.05389999970793724`,
  `Sch_With_CC_25=7492022.36`, `Sch_With_Fed_CC_25=459234.05`,
  `Sch_With_State_CC_25=7032788.3100000005`, `Sch_K12_Enrollment_25=459`,
  `Sch_PPE_25=16322.49`, `Sch_Federal_PPE_25=1000.51`,
  `Sch_State_Local_PPE_25=15321.98`. Gold is identical in all 12 columns, and the
  `federal_expenditures` / `state_local_expenditures` cells are NULL. MATCH.
- Earlier eras are byte-identical to the reviewed pre-refresh gold.

**4c — Sentinel year-attribution (Risk 3).**

- The year-bearing literals are the `fiscal_years` tuples (the new `era_2025` is
  `(2023, 2024, 2025)` at both levels) and the 2018 `'Non-Compliant in 20YY'`
  sentinels, which are unchanged.
- The `_25` columns land in `year=2025`: the full-cell match above shows it.
- The `_23` / `_24` columns are keyed to FY2023 / FY2024: they equal gold
  FY2023 / FY2024 (4e).
- The 2025 files publish no year-bearing string: `FESR` is numeric in every row, and
  the only `note` text is "This school is missing one or more years of PPE or Single
  Score data" (63 rows). PASS.

**4d — Aggregate reconciliation (Risk 4).** District rows come from bronze, an
independent download, so the feasibility screen applies.

- **FTE**: across all 1,620 3-digit district-years FY2017-FY2025, `SUM(school
  fte_enrollment) == district fte_enrollment` holds exactly (0 mismatches; max ratio
  1.00).
- **Dollars**: `SUM(school total_expenditures)` is within 0.3% of the district total in
  every district-year except two, both in FY2025:
  - `705` Murray County: schools `Sch_With_CC_25` sum 79,177,578.17 vs
    `District_Amt_25=77740179.24` (+1.849%; FTE 6,314 = 6,314).
  - `755` Whitfield County: 160,874,687.30 vs 162,309,588.43 (−0.884%; FTE 11,561 =
    11,561).
- **Cause of the 705 gap**: the gap is in the publisher's allocation, not in the key
  assignment. `Sch_Amt_25` (63,203,831.05) plus the district central pool
  (`Sch_Central_Amt_25` 14,536,348.19) equals `District_Amt_25` exactly. The schools'
  allocated `Sch_Total_Weighted_CC_25` (15,973,747.12) exceeds that pool, presumably
  through the CCA / alternative-program allocations.
- **Earlier years**: the FY2017-FY2024 max |deviation| is 0.288% (FY2021). There are no
  impossibly-low parents, and no school group lacks a district row.
- Both FY2025 exceptions are stated in the contract. PASS.

**4e — Dedup tie-break (Risk 5), the new overlaps FY2023 (2023 + 2024 + 2025 files) and
FY2024 (2024 + 2025).**

- **District `610` Berrien FY2023**:
  - 2023 file `amount_23='32449121.85000001'`, `k12_enrollment_23='2935'`,
    `PPE_23='11055.919921875'`.
  - 2024 file `School_Amt_23='32449121.85000001'`.
  - 2025 file `District_Amt_23=32449121.85`, `District_PPE_23=11055.919921875`.
  - Gold 32,449,121.85000001 / 2,935 / 11,055.919921875: the report-year 2023 file
    wins (byte-identical to before).
- **District `610` FY2024**: 2024 file `School_Amt_24='35054443.67000002'` and gold
  35,054,443.67000002 (2024 file wins).
- **School `619/0213` Calhoun County Middle FY2023**:
  - 2023 file `included_school_amnt_23='1429071.7399999998'`,
    `school_enroll_pct_23='0.21729999780654907'`, `school_with_cc='1961390'`,
    `k12_enrollment_23='98'`.
  - 2025 file `Sch_Amt_23=1429071.74`, same weight / total / FTE.
  - Gold = the 2023 file (base publication wins).
- **Whole-block audit** (2025 back-window vs served gold):
  - Districts FY2023 and FY2024: 1,260 cells each, 0 diffs > $0.01 (max $0.000001),
    0 NULL cells the 2025 file could fill, 0 NULL mismatches.
  - Schools FY2023: 26,868 cells on 2,239 shared keys, 0 diffs > $0.01 (max $0.0078,
    float32 noise on `644/0510`), 0 fillable NULLs, 37 2025-only keys all empty,
    0 2025-only keys with a fact, 28 FY2023 keys absent from the 2025 file.
  - Schools FY2024: 27,060 cells on 2,255 keys, 0 diffs > $0.01, 0 fills, 21 empty
    2025-only keys, 0 with a fact, 20 keys absent from the 2025 file (closed).
- The documented winner survives in every case. PASS.

**4f — Suppression / §4b masks.**

- The 2025 files carry no suppression marker and no sentinel: 0 non-numeric cells in
  any district column (and 0 NULLs), and 0 non-numeric cells in any school `Sch_*` or
  rolling column.
- No FY2025 row meets the FY17/FY18 placeholder-$0 pattern (no NULL PPE).
- The FY2025 zeros are real published zeros, and `zero_is_real: true` covers them:
  3 federal-PPE / total-federal zeros, 49 included-federal zeros and 23 excluded
  zeros, e.g. `646/0205` `Sch_Excluded_25=0`.
- The earlier masks are unchanged (`masked_values` identical). PASS.

## Validation Cross-Read

`_validation.json` (2026-10-25T02:18:25Z): **passed**, with 21 pass, 0 fail and
1 warning.

- **Passing checks**:
  - `contract_parquet_schema`: 21 files.
  - `contract_quality_sql`: 15 checks.
  - `grain_uniqueness`: `year, district_code, school_code`.
  - `foreign_keys`: 238 district and 2,396 school keys resolve.
  - Also: `geography_nulling` (both levels), `id_formatting`, `percentage_scale`,
    `no_suppression_markers`.
- **The warning** (`null_rate_spikes`, 23 items) is the same structural set as before
  and is explained:
  - Federal/state-local per-pupil columns are 100% NULL in FY2014, which has no
    breakdown.
  - The seven school-only columns are 100% NULL in FY2014-FY2016, before any school
    rows exist.
- Contract `schema_hash` is `ea9016eba4caacdc00c5419c8999813a5aea53f943ac347a2478fe947519bb33`,
  **unchanged** from the pre-refresh contract. `version: 1.0.0` is unchanged, which is
  correct because a new year alone does not bump the version.
- **Contract diff vs the pre-refresh snapshot**: only prose, `year_range` 2014-2025,
  `available_years` + 2025, the auto-derived `example_queries` (2024 → 2025) and the
  GOEWS source rename changed. All 15 quality SQL queries and `mustBe` values are
  identical.

**Re-measured prose verified against gold** (all TRUE):

- "school rows sum to the district row's fte_enrollment exactly": 0 mismatches in
  1,620 district-years.
- "within 0.3% in every district-year except two in FY2025 (district 705 +1.85%,
  district 755 −0.88%)": +1.849% / −0.884% (4d).
- `included_federal_expenditures`: "24 across nine districts, FY2017-FY2025, none in
  FY2022 or FY2024".
  - Gold has 24 rows under 9 three-digit districts (625, 628, 651, 656, 658, 672, 675,
    721, 773).
  - By year: FY2017 7, FY2018 2, FY2019 5, FY2020 5, FY2021 1, FY2023 1, FY2025 3, and
    0 in FY2022 / FY2024.
  - The FY2025 rows are `672/0290`, `675/0108` and `675/0408`.
- `excluded_expenditures`: "52 rows under 19 district codes, charter systems included;
  one to ten in each of FY2017-FY2025".
  - Gold has 52 rows under 19 codes, 10 of them 7-digit.
  - By year: 1, 1, 5, 10, 10, 9, 5, 5, 6.
- "three district 660 (Fulton County) school rows in FY21-FY22". The negative PPE /
  total / included / state-local rows are exactly `(2021, 660, 0116)`,
  `(2021, 660, 0215)` and `(2022, 660, 0215)`. No FY2025 negative exists in those
  columns.
- `pct_of_district_enrollment` sums: "beyond float noise they exceed 1.0 in 615
  district-years (59 of them by more than 0.005, up to 1.855 for district 666 in
  FY2025; district 666 sums to 1.66-1.86 in every year FY2019-FY2025)".
  - Gold: 615 sums exceed 1 + 1e-9 (616 exceed exactly 1.0) and 59 exceed 1.005, all
    3-digit.
  - District 666 sums from 1.6612 (FY2019) to 1.8551 (FY2025), and is 1.0 in
    FY2017/FY2018.
  - The FY2025 sums above 1.005 match the bronze doc's 8 districts (666 1.855, 761
    1.260, 625 1.059, 644 1.053, 660 1.049, 648 1.033, 610 1.021, 631 1.019).
- `pct_of_district_enrollment` `null_meaning`:
  - Every NULL is on a 7-digit row.
  - FY2019-FY2024 charter rows are all NULL (29 / 33 / 39 / 40 / 44 / 52).
  - FY2017 and FY2018 each have 1 NULL charter row.
  - Every other charter row in FY2017 (22), FY2018 (28) and FY2025 (52 of 52) is 1.0.
  - No charter system has more than one school in any year, so "each charter system is
    a single school" is true.
- Identity maxima:
  - PPE identity: max $0.0208 (FY2022 `761/0403`), FY2025 max $0.005.
  - Per-pupil components: max $0.0156 (FY2022), FY2025 max $0.01.
  - School total components: max $7.00 (FY2020 `7820120/0120`), FY2025 max $0.01.
  - School included components: max 6e-8.
  - District components: max 1.4e-6.
  - These match "~$0.021 ... FY2025 max $0.005", "$0.016, FY2022; FY2025 max $0.01",
    "$7.00, FY20; FY2025 max $0.01" and "gold max gap $0.00".
- The `District_Excluded_Amt` claims ("median ~7%", "median 2.88x"), recomputed from
  bronze: summed school `Sch_Excluded_25` / `District_Excluded_Amt_25` has median 0.0701
  (range 0.010-0.986), and `District_Excluded_Amt_25 / District_Amt_25` has median
  2.878.
- "identical code universe in all 10 district bronze files": the 2025 district codes
  equal FY2024's 180 codes (601-793).
- The sibling-rating years quoted in `notes` (district FY2016-19 + FY2024-25, school
  FY2017-19 + FY2024-25) match the sibling's gold partitions.

**5b — §4b masking audit.** No new `_null_*` helper and no new mask came with FY2025.
The three existing mask families (placeholder-$0 FY17/FY18, the FY2021
`'Non-Compliant'` per-pupil sentinel, and the FESR sentinels as pass-through) are
recorded with counts, reasons and years, identical to the old manifest. They remain
documented in `limitations` and the column descriptions. Their enforceability through
the identity quality checks is unchanged. PASS.

**5c — §15b coverage.** The 15 authored checks still cover the real invariants: the PPE
identity at both levels, the per-pupil and dollar component sums, the level-specific
NULL patterns, the geography-key shape, the 180-district universe, and the
school-to-district FTE ratio. All pass on FY2025. FY2025 surfaces no new invariant that
would need a check. Within-district `pct_of_district_enrollment` ≈ 1 is still
deliberately unenforced because bronze violates it, and it is caveated. Adequate.

**5d — v1 parity.** Executed:

```
v1 keys w/ fesr: ['education/gosa/financial_efficiency_star_rating']
DIFFERS from v1
  v1:  None
  now: 8864ed3b8a16013882523b4e638f941903be76fb0606cf25f70a0fc7a7cef40d
```

**N/A — no v1 baseline.** The baseline predates the 2026-07 §2a split, and its only
FESR entry is the merged predecessor. Separately, the gold hash now differs from this
topic's approved baseline in `topic-status.yaml`
(`66961152d3736746d7b8b4487561ed89af4a63b4aa1bb9dfb5fee3e1c029ed93`, approved
2026-09-05). That is expected: the only difference is the added `year=2025` partition,
since every earlier file is byte-identical. Re-approval (`/approve-topic`) will be
needed to capture the new baseline.

## Cross-Era Consistency

**Regression (FY2014-FY2024).** The 19 earlier parquet files have the same SHA-256 as
the pre-refresh snapshot in `.../scratchpad/gold_before/per_pupil_expenditure`
(districts 2014-2024, schools 2017-2024). The old and new manifests agree on bronze,
gold and filtered counts for 2014-2022. For 2023/2024 only the additive 2025-file rows
changed (above). `masked_values` is identical. No earlier value changed, so nothing
needs a cause.

**Overlap years.** The refresh adds FY2023 (now 2023 + 2024 + 2025 files) and FY2024
(2024 + 2025) at both levels. The 2025 back-windows republish the held values to the
cent (4e), and the merges keep the base publication.

**Era boundary FY2024 → FY2025.**

- District sums: total expenditures ×1.053, FTE ×0.998, mean district PPE ×1.043
  ($14,377 → $14,998).
- School sums: total ×1.053, included ×1.059, excluded ×1.203 (continuing a
  ×1.15-×1.24/yr rise since FY2022).
- Federal dollars fall ×0.634 (district) and ×0.635 (school). This is the end of the
  ESSER relief that doubled federal dollars in FY2021 (×2.02). It is a sustained
  multi-year profile seen identically in both independent downloads, not a one-year
  shift that reverts (so not the cumulative-publication signature). The bronze doc
  notes it too: "FY25 federal PPE is lower than FY24 in most districts (median $1,025
  vs $1,627)".
- There are no >10× jumps anywhere.

**Cross-year NULL sweep (3c, Risk 2).** Executed. The flags are
`federal_*` / `state_local_*` ~100% NULL only in [2014] and the seven school-only
columns only in [2014, 2015, 2016]. Both are structural. FY2025 school-row NULL counts
are 0 in every school-populated column. FY2025 district-row NULL counts are 0 in every
district-populated column. No column is NULL in every year. PASS.

**Charter enrollment-share break.** Charter-system `pct_of_district_enrollment` is
NULL in FY2019-FY2024 and 1.0 in FY2025, faithful to bronze. Bronze has
`Sch_Weight_25=1` on all 52 charter rows, e.g. `7820120/0120` and `7820108/0108`.
This is documented in `null_meaning` (Judgment Call 2).

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | Every unmapped 2025 column is a dimension attribute, an allocation intermediate, a rating-family column, the dropped single score, or ledgered `read_loss` (`District_Excluded_Amt_*`: 180 cells × 3; school split: 2,239 × 2). |
| Era routing correctness | PASS | New signatures `["system_id","District_Amt_25"]` and `["Sch_PPE_25","Sch_With_CC_25","Sch_SingleScore_25"]` match only the 2025 files. The 2024 file still routes to `era_2024` because it lacks `District_Amt_25`. The filename-year cross-check raises on disagreement. |
| Filter logic logged + justified | PASS | The new removals fall under existing reasons with exact arithmetic. `filtered == filtered_explicit` holds in every year. |
| Normalization map completeness | N/A | No categorical columns. The `_school_era_2025` `note` guard raises on any text other than the one missing-rating sentence. |
| `strict=False` casts | PASS | 0 non-numeric cells in any mapped column of either 2025 file, so no silent NULLing. FY2025 FTE values are whole numbers (exact int match). |
| Dedup keys + tie-break | PASS | District: complete block, then report year, then newest; FY2023/FY2024 keep the 2023/2024 files. School: the base publication defines keys and later files fill NULLs only (0 fills from 2025). The safety-net dedup is a no-op. |
| Year extraction | PASS | The fiscal year comes from the era spec and column suffix, never the filename (4c). |
| §4b mask accounting (5b) | PASS | No new masks; existing ledger identical. |
| Contract prose fidelity | PASS | Every re-measured claim verified. Nit: "republish ... exactly" holds to the cent but not to float32 noise ($0.0078 on school cells); see Notes. |

## NEEDS_JUDGMENT

### Judgment Call 1: the 2025 district workbook's `District_Excluded_Amt_{yy}` (FY2023-FY2025) is not served
- **Severity if confirmed**: LOW
- **Suspicion**: The FY2025 district file publishes a new per-fiscal-year amount, "FY25 District Excluded Expenditures" (key label), for FY2023-FY2025. It is spending-family data (family 1 per the bronze doc), and this topic does not carry it.
- **Evidence available**:
  - All 540 cells are populated, e.g. `657` `District_Excluded_Amt_25=402694083.42` and `667` `5394344828.52`.
  - It is ledgered as an acknowledged `read_loss` event with 180 non-null cells per column.
  - The transform's reason is correct: the figure is not the sum of school `excluded_expenditures` (median coverage 7.0%, range 1.0%-98.6%) and is a median 2.878× `District_Amt_25`, so folding it into the school-only column would mix two definitions.
  - The contract `limitations` and the `excluded_expenditures` description both disclose the omission.
- **Why uncertain**: This is an owner schema decision, deferred knowingly. No served value is wrong; the cost is an unserved publisher figure with only 3 years of history and a definition the key does not explain (it evidently includes non-school and capital costs).
- **Location**: `_fesr_shared.DISTRICT_ERA_SPECS["era_2025"]["dropped_columns"]` / `DISTRICT_DROPPED_NOTE`; `per_pupil_expenditure/transform.py` column list.
- **If confirmed, suggested fix**: If the owner wants it served, add a district-only column (e.g. `district_excluded_expenditures`, `unit: currency`, NULL on school rows and on district FY2014-FY2022). That is a minor contract bump to 1.1.0, plus a `district_only_columns_null_on_school_rows` update. Otherwise leave it as is. Do not reuse `excluded_expenditures`.

### Judgment Call 2: charter-system `pct_of_district_enrollment` is NULL in FY2019-FY2024 but 1.0 in FY2025
- **Severity if confirmed**: LOW
- **Suspicion**: A time series of a charter school's enrollment share jumps from NULL (six years) to 1.0 in FY2025, so a consumer could read the change as new data rather than a publisher convention change.
- **Evidence available**:
  - Gold charter rows by year (NULL / 1.0): FY2017 1 / 22, FY2018 1 / 28, FY2019-FY2024 all NULL (29-52 rows), FY2025 0 / 52.
  - Bronze `Sch_Weight_25=1` on all 52 charter rows, e.g. `7820120/0120` Georgia Cyber Academy and `7830647/0647` RISE Preparatory.
  - No charter system has more than one school in any year, so 1.0 is arithmetically true.
  - The column's `null_meaning` states the pattern explicitly.
- **Why uncertain**: The value is faithful and true, and it is documented. Harmonizing would require either NULLing true FY2025 values (no §4b basis) or backfilling 1.0 into FY2019-FY2024 (values the source never published). I recommend keeping it as is; it is recorded here as the refresh brief asked.
- **Location**: `_fesr_shared._school_era_2025_map` (`Sch_Weight_{yy}`); the column `null_meaning` in `per_pupil_expenditure/transform.py`.
- **If confirmed, suggested fix**: None to the data. Optionally add "the FY2025 1.0 values are a publisher convention change, not new enrollment data" to the `null_meaning`.

### Judgment Call 3: extreme per-pupil values on tiny-FTE programs are still undocumented in the served prose (carried from the 2026-09-05 review; FY2025 sharpens it)
- **Severity if confirmed**: LOW
- **Suspicion**: The 2026-09 judgment call was not adopted, and FY2025 adds the most extreme denominator yet. A "highest per-pupil spending" question will surface these rows without context.
- **Evidence available**:
  - FY2025: `646/0205` Dooly County Prep Academy has `Sch_K12_Enrollment_25=1` and `Sch_PPE_25=243148.59`. That is now the global minimum `fte_enrollment`, below the previous minimum of 2.
  - FY2025: `667/0708` Oakland Meadow School (k12) has 64 FTE and $207,618.59 PPE, and has been $182k-$266k every year FY2017-FY2024.
  - The global maximum is still FY2022 `761/0403` at $544,469.81 on 9 FTE.
  - School rows with `fte_enrollment` < 20: 3 / 4 / 2 / 5 / 8 / 4 / 6 / 2 / 3 (FY2017-FY2025).
  - The bronze doc's ETL consideration 8 notes "Tiny-enrollment schools give extreme PPE (max $243,148.59, FTE 1)". The contract caveats only negatives and the FY2022 methodology change.
- **Why uncertain**: The values are faithful and §4b keeps extreme-but-conceivable values. Whether the served prose should warn about them is a product call.
- **Location**: `_emit_contract_and_readme` in `per_pupil_expenditure/transform.py` (the `per_pupil_expenditure` description / `limitations`).
- **If confirmed, suggested fix**: Add one sentence such as "Alternative and special-program schools with very small K-12 FTE (a few rows per year have fte_enrollment under 20, down to 1) publish per-pupil values far above regular schools (up to ~$544,000); these are faithful to GOEWS and reflect the FTE denominator, not comparable spending." Prose only, no version bump.

## Notes

- `schema_hash`: `ea9016eba4caacdc00c5419c8999813a5aea53f943ac347a2478fe947519bb33`
  (unchanged). Contract `version: 1.0.0`, `year_range` 2014-2025, no year gaps.
- Validation is 21 pass / 0 fail / 1 warning (structural NULL spikes). Gold has 22,502
  rows, equal to manifest `total_gold`. There are 4 `read_loss` events, all
  acknowledged.
- Precision nit (not a fix): the transform docstring and the contract `notes` say the
  2025 back-window blocks "republish the 2023/2024 files' values exactly". That is true
  to the cent and at district level (max diff $0.000001). At school level the two files
  carry different float32 roundings of the same cent values: max $0.0078, e.g.
  `644/0510` FY2023 `total_federal_expenditures` 130,177.40625 (2025 file) vs
  130,177.4140625 (served). Gold is unaffected because the base publication wins.
- FY2025 float32 provenance: some FY2025 cells arrive as single-precision-derived
  doubles (`Sch_Weight_25=0.05389999970793724`, `0.00039999998989515007`). They are
  stored verbatim, as in the 2019-2024 `.xls` eras. This is a display characteristic of
  the source.
- The 2025 school file's 20 FY2024 schools absent from it (closed) and 28 absent FY2023
  keys are correctly kept from their own publications. The FY2023-only 2025-file keys,
  e.g. Baker County `604/0102` and `604/0184`, have empty FY23 blocks and FY2025 rows
  only.
- `scripts/check_contracts.py` was not run; per the brief, it fails locally on every
  contract (datacontract-cli vs `apiVersion: v3.2.0`), which is an environment issue.
- Review scripts (independent openpyxl reader; read-only) are in
  `<scratchpad>/ppe_review/`.

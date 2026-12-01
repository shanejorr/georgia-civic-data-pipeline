# state_charter_financial_performance — Bronze Data Structure

## Overview

- Topic: state_charter_financial_performance
- Source: scsc (State Charter Schools Commission of Georgia, Comprehensive Performance
  Framework financial results, via the Georgia Data Analytics Center)
- Files: 1 file (`scsc_financial_data.csv`, 2,165 rows) spanning school years 2019-20 to
  2024-25
- Unreadable files: none
- Year representation: column `school_year`, string `"YYYY-YYYY"`; gold `year` = ending
  year (2020–2025)
- Filename-to-data year offset: no year in the filename (one multi-year file)
- Detail levels: one row per state charter school (its single-school charter district code
  `system_id`) × financial measure. No aggregate rows in bronze.
- Percentage scale: none. `measure_value` is CPF **points earned** (whole numbers 0–25),
  not a ratio or percentage.
- Checksums generated: 2026-10-27

## Source Provenance

From `_provenance.md` (written by `src/etl/education/scsc/download.py`):

- **Source URL**: https://data.insights.georgia.gov/doe/scsc/scsc_data.zip, the "Data
  Download" of GDAC's SCSC Accountability Dashboard
  (https://prod.insights.georgia.gov/views/StateCharterSchoolsCommission/DB-AllSchools,
  linked from https://gdac.georgia.gov/education and from the SCSC CPF page,
  https://scsc.georgia.gov/state-charter-school-accountability-renewal/scsc-comprehensive-performance-framework).
  This file is the zip member `scsc_data/scsc_financial_data.csv`, extracted unchanged.
- **Zip**: `Last-Modified: Thu, 17 Sep 2026 15:58:40 GMT`, 153,519 bytes, SHA-256
  `494d5bad869c4622a1717d3f26848d4d9c49c8c14aaf245085b73d9ae805a6e4`; copy at
  `../_reference/scsc_data.zip`.
- **Retrieved**: 2026-10-27T15:40:54Z (UTC)
- **Method**: scripted fetch (`uv run python -m src.etl.education.scsc.download`)
- **Other zip members**: `scsc_academic_data.csv` and `scsc_school_summary_data.csv` feed
  the sibling topics `education/scsc/state_charter_academic_comparison` and
  `education/scsc/state_charter_accountability_designations`. `scsc_operations_data.csv`
  (a later topic) and `scsc_enrollment_data.csv` (duplicates enrollment topics already
  served) exist in the zip and were **left out**.
- **Reference documents** (in `../_reference/`, cited by file and PDF page): the CPF
  framework that governed each school year 2019-20 to 2024-25 (all found; plus 2025-26),
  the all-schools CPF reports 2019-20 to 2024-25 (all found), and the 2024-25
  accountability presentation.

## File Checksums

Generated: 2026-10-27

| File | SHA-256 |
|------|---------|
| scsc_financial_data.csv | e4ac68e43783604794dc7406afb0d62e888f05a34d4016f396282b0ea50d23ee |

## Summary

SCSC's financial section asks whether a state charter school is fiscally viable and well
managed. Each row is the **CPF points** a school earned on one financial measure in one
year, scored from its independent audit and SCSC monitoring against fixed thresholds (a
current ratio above 1.0 earns 15 points, 0.9–1.0 earns 10, otherwise 0). **The file has
points only, not the underlying ratios or values** (the current ratio itself, days of
cash, the debt-to-income percentage); those appear only in the per-school PDF reports.

## Measure-Family Assessment

- **Families found**: 1
- **Verdict**: SINGLE TOPIC

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | One year's CPF financial scoring of a state charter school (points per measure, summed per indicator) | `points_earned`, `points_possible` | `points_earned` | this topic |

`points_earned` is the key metric; the indicator totals (`measure = 'all'`) are its
subset hierarchy (each measure's points are part of its indicator's total, criterion 3).
`points_possible` is the scale of the same scoring event (each measure's maximum under
the framework that governed the year): context for `points_earned`, not a different
event.

## Eras

One column era: the same 6 columns every year. The **framework** changed, which changes
the measure set and the points available (this is a row-level change).

### Framework eras

| Gold years (school years) | Framework | Financial structure | Rating |
|---|---|---|---|
| 2020–2023 (2019-20 to 2022-23) | `scsc_cpf_framework_2019-20.pdf` pp.7–8, `…2020-21.pdf` pp.7–8, `…2021-22.pdf` pp.7–8, `…2022-23.pdf` pp.7–8 | Section II, Indicator 1 "Near-Term Measures" (70 points: 1a current ratio 15, 1b unrestricted days cash 15, 1c enrollment variance 15, 1d annual debt to income 15, 1e default 10) and Indicator 2 "Sustainability Measures" (30 points: 2a efficiency margin 15, 2b debt to asset ratio 15) | One 100-point financial score: 80–100 Meets, 70–79 Approaches, 0–69 Does Not Meet |
| 2024 (2023-24) | `scsc_cpf_framework_2023-24.pdf` pp.7–11 | Indicator 1 "Fiscal Viability" (100 points: 1a current ratio 15, 1b unrestricted days cash 20, 1c annual debt to income 20, 1d default 10, 1e efficiency margin 15, 1f debt to asset ratio 20) and Indicator 2 "Fiscal Management & Oversight" (100 points: 2a GAAP 20, 2b federal financial requirements 15, 2c Local Units of Administration manual 15, 2d the school's own financial policies 20, 2e enrollment variance 10, 2f timely audit submission 20) | Each indicator 80–100 Meets / 70–79 Approaches / 0–69 Does Not Meet; overall Meets when both ≥ 80, Does Not Meet when both < 70, else Approaches |
| 2025 (2024-25) | `scsc_cpf_framework_2024-25.pdf` pp.6–10 | As 2023-24 except Indicator 1: 1c annual debt to income 25 (20 + 5 for acquiring "Building Related Debt") and 1f debt to asset ratio 15; 2f timely audit "Approaches" is 5 points (was 10) | Same as 2023-24 |

Through 2022-23 the compliance measures (GAAP, federal requirements, LUA manual, own
policies) sat in the **operations** section (Section III, Indicator 2 "Financial
Oversight"), which this topic does not ingest. Enrollment Variance moved from the
near-term measures (15 points) to Fiscal Management & Oversight (10 points) in 2023-24.

### Bronze measure inventory (points values seen, by year)

| `fin_measure_text` | `fin_measure_category` | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|---|---|
| Current Ratio | Near Term | 0/15 | 0/15 | 0/15 | 0/15 | 0/15 | 0/10/15 |
| Unrestricted Days Cash | Near Term | 10/15 | 0/15 | 0/10/15 | 0/10/15 | 0/10/20 | 0/10/20 |
| Enrollment Variance | Near Term | 0/10/15 | 15 | 0/10/15 | 0/10/15 | — | — |
| Annual Debt to Income (DTI) | Near Term | 0/10/15 | 0/10/15 | 0/10/15 | 0/10/15 | 0/10/20 | 10/15/20/25 |
| Default | Near Term | 0/10 | 10 | 10 | 10 | 0/10 | 10 |
| Efficiency Margin | Sustainability | 10/15 | 10/15 | 10/15 | 10/15 | 0/10/15 | 0/10/15 |
| Debt to Asset Ratio | Sustainability | 0/10/15 | 0/10/15 | 0/10/15 | 0/10/15 | 0/10/20 | 0/10/15 |
| Adherence to GAAP Standards | `-` | — | — | — | — | 0/20 | 0/20 |
| Adherence to Federal Financial Requirements | `-` | — | — | — | — | 0/10/15 | 0/10/15 |
| Adherence to the Local Units of Administration Manual | `-` | — | — | — | — | 0/10/15 | 0/10/15 |
| Adherence to the School’s Own Financial Policies and Procedures␠ | `-` | — | — | — | — | 0/10/20 | 0/10/20 |
| Enrollment Variance | `-` | — | — | — | — | 0/5/10 | 0/5/10 |
| Timely Audit Submission | `-` | — | — | — | — | 0/10/20 | 20 |

Every value is at or below the measure's maximum under that year's framework (checked
2026-10-27 for every measure and year). Schools per year: 30, 35, 37, 41, 49, 48. Rows per
school-year: exactly 7 (2020–2023) or 12 (2024–2025); no school-year is missing a measure.

### Era 1: 2019-20 to 2024-25 (all years)

| Column | Description |
|--------|-------------|
| school_name | School name as SCSC spells it that year (75 spellings of 51 schools) |
| system_id | GOSA district code of the single-school charter district, 7 digits, quoted |
| school_year | `"YYYY-YYYY"` |
| fin_measure_category | `Near Term`, `Sustainability`, or `-` (the Fiscal Management & Oversight measures, 2023-24 on) |
| fin_measure_text | Measure name (13 distinct texts; one ends in a trailing space and uses a curly apostrophe U+2019) |
| measure_value | CPF points earned, whole numbers 0–25 |

#### Sample Data

```
shape: (5, 6)
│ school_name                          ┆ system_id ┆ school_year ┆ fin_measure_category ┆ fin_measure_text                                      ┆ measure_value │
│ Atlanta Heights Charter School       ┆ 7830410   ┆ 2023-2024   ┆ Near Term            ┆ Annual Debt to Income (DTI)                           ┆ 20            │
│ Cirrus Charter Academy               ┆ 7830611   ┆ 2019-2020   ┆ Near Term            ┆ Annual Debt to Income (DTI)                           ┆ 15            │
│ Pataula Charter Academy              ┆ 7830210   ┆ 2024-2025   ┆ Sustainability       ┆ Debt to Asset Ratio                                   ┆ 15            │
│ Georgia Connections Academy          ┆ 7820412   ┆ 2024-2025   ┆ Near Term            ┆ Current Ratio                                         ┆ 15            │
│ Utopian Academy for the Arts Trilith ┆ 7820619   ┆ 2024-2025   ┆ -                    ┆ Adherence to the Local Units of Administration Manual ┆ 15            │
```

#### Statistics

`measure_value`: count 2,165, mean 12.84, std 5.85, min 0, 25% 10, median 15, 75% 15,
max 25. Distinct values: 0, 5, 10, 15, 20, 25 (all whole numbers). `system_id`: min
7820110, max 7830649.

#### Null Counts

0 in every column. No `nan`, `NA` or empty values anywhere in this file.

#### Categorical Columns

| Column | Distinct Values (row counts) |
|--------|----------------|
| school_year | 2019-2020: 210, 2020-2021: 245, 2021-2022: 259, 2022-2023: 287, 2023-2024: 588, 2024-2025: 576 |
| fin_measure_category | Near Term: 1,103, Sustainability: 480, `-`: 582 |
| fin_measure_text | Annual Debt to Income (DTI) 240, Current Ratio 240, Debt to Asset Ratio 240, Default 240, Efficiency Margin 240, Unrestricted Days Cash 240, Enrollment Variance 240 (143 Near Term + 97 `-`), and 97 each for the six `-` measures |

#### Suppression Markers

None. `measure_value` is numeric on every row.

## Detail Levels

One level: the state charter school, keyed by `system_id` (GOSA district code of its
single-school charter district). All 51 ids are in the local districts dimension (40
`commission_charter`, 11 `state_charter`), each with exactly one school in the schools
dimension. No state, aggregate or sentinel rows. Gold publishes **district-level rows
only**: `district_code` = `system_id` (`zfill(3)` is a no-op on 7-digit codes),
`school_code` NULL.

## Year Representation

`school_year` `"2024-2025"` → gold `year` 2025. Years 2020–2025.

## ETL Considerations

1. **Read all-string** (`infer_schema_length=0`); cast `measure_value` to Int64
   (`strict=True`: every value is a whole number; a failure means the file changed).
   Strip whitespace from `fin_measure_text` (one value ends in a space) and replace the
   curly apostrophe U+2019 with `'` before mapping.
2. **Indicator** (grain categorical, exact names from the frameworks):
   - `fiscal_viability`: `fin_measure_category` `Near Term` or `Sustainability`, every
     year. From 2023-24 this is the framework's "Indicator 1: Fiscal Viability" (near-term
     and sustainability measures, 100 points). **Through 2022-23** the frameworks split the
     same measures into "Indicator 1: Near-Term Measures" (70 points) and "Indicator 2:
     Sustainability Measures" (30 points) and rated their combined 100 points; gold carries
     that combined score as `fiscal_viability` (the 2023-24 name for the same measure set,
     then also holding Enrollment Variance). Say this in the contract.
   - `fiscal_management_and_oversight`: `fin_measure_category` `-` (2023-24 on), the
     framework's "Indicator 2: Fiscal Management & Oversight".
   Assert no other category value and that `-` occurs only from 2023-24.
3. **Measure** (grain categorical, snake_case of the cleaned `fin_measure_text`):
   Current Ratio → `current_ratio`; Unrestricted Days Cash → `unrestricted_days_cash`;
   Annual Debt to Income (DTI) → `annual_debt_to_income`; Default → `default`;
   Efficiency Margin → `efficiency_margin`; Debt to Asset Ratio → `debt_to_asset_ratio`;
   Enrollment Variance → `enrollment_variance`; Adherence to GAAP Standards →
   `adherence_to_gaap_standards`; Adherence to Federal Financial Requirements →
   `adherence_to_federal_financial_requirements`; Adherence to the Local Units of
   Administration Manual → `adherence_to_the_local_units_of_administration_manual`;
   Adherence to the School's Own Financial Policies and Procedures →
   `adherence_to_the_schools_own_financial_policies_and_procedures`; Timely Audit
   Submission → `timely_audit_submission`; plus the derived total `all`.
   `enrollment_variance` sits under `fiscal_viability` through 2023 and under
   `fiscal_management_and_oversight` from 2024 (its points also changed, 15 → 10).
4. **Indicator totals (derived rows).** Add one `measure = 'all'` row per school, year and
   indicator holding the sum of that indicator's measure points (`points_earned`) and the
   sum of their maxima (`points_possible`, always 100). 337 derived rows (240
   `fiscal_viability`, 97 `fiscal_management_and_oversight`); record them on the manifest
   with `record_derived`. Totals are **within an indicator only**: the two indicators are
   separate 100-point scores and never add together.
5. **`points_possible` is included.** Every year's framework is in `_reference/` and gives
   each measure's maximum (the Eras table above, with page numbers). Map it from
   `(year, measure)`; `all` rows carry 100. Every bronze value is at or below it.
6. **Metrics** (`unit: score`):
   - `points_earned` (Int64 if the validator accepts an integer `score`, else Float64),
     **key metric**, `value_min` 0, `value_max` 100.
   - `points_possible`, same type, `value_min` 0, `value_max` 100.
   - No `metric_component` (`points_possible` is a scale maximum, not a count).
7. **Additivity.** Declare `indicator` `non_additive` (metrics `points_earned`,
   `points_possible`): "Fiscal viability and fiscal management and oversight are separate
   100-point scores, each rated against the 80/70 cutoffs; SCSC never adds them." Since
   `indicator` has no total, the Data Explorer requires a single choice (correct).
   `measure` carries the `all` total; summing measure rows *with* the `all` row double
   counts (the usual total-row rule).
8. **Series breaks.** Declare `series_breaks` for `points_earned`:
   - **2024**: "The 2023-24 CPF split the financial section into two 100-point indicators,
     moved Enrollment Variance to the new fiscal management and oversight indicator and
     re-weighted the fiscal viability measures (days cash, debt to income and debt to
     asset ratio rose from 15 to 20 points, with stricter days-cash thresholds), so
     fiscal viability scores from 2024 on are not comparable with earlier years."
   - **2025**: "The 2024-25 CPF re-weighted fiscal viability again (debt to income 25
     points including 5 for building-related debt, debt to asset ratio 15), took days
     cash from the audit firm's calculation, and scored the 2023-24 method too, rating
     each school on whichever was higher; these points follow the 2024-25 method."
9. **2024-25 has two scoring methods; bronze carries the new one.** The 2024-25 report
   scores Fiscal Viability under the 2024-25 framework ("New Method") and the 2023-24
   framework ("Old Method"), and "the school's final Financial score is whichever is the
   highest" (`scsc_cpf_report_all_schools_2024-25.pdf`, e.g. pp.25, 28–29 for Academy for
   Classical Education). The bronze 2024-25 points equal the **New Method** for all 48
   schools (parsed from every school's two financial pages, re-counted 2026-10-27, Old
   minus New: 0 for 23 schools, +5 for 17, −5 for 6, −15 for 2). For the 17 schools whose
   Old Method score was higher, the published Fiscal Viability score is exactly 5 points
   above this table's total (e.g. Georgia Cyber Academy 7820120: 95 here, 100 published,
   p.159, method pages pp.162–163; Rocky Creek Charter Academy 7830649: 75 here, 80
   published, p.280; Amana Academy West Atlanta 7830643: 85 here, 90 published, p.32).
   For the other 31 schools the published score is this table's total.
   The methods differ in three ways (`scsc_cpf_framework_2023-24.pdf` pp.8–9 against
   `scsc_cpf_framework_2024-25.pdf` pp.7–8):
   - Debt to asset ratio under 95% earns 20 points under the Old Method and 15 under the
     New (95–100% earns 10 under both, over 100% earns 0).
   - The New Method adds 5 points to debt to income for acquiring "Building Related Debt"
     (25 available, against 20).
   - The New Method's unrestricted days cash is "data and calculation provided by the
     audit firm" (same thresholds), so a school's days-cash figure, and sometimes its
     band, differs between the methods (Georgia Cyber Academy: 72 days New, 63 Old, full
     points both ways).
   The 17 Old-higher schools are the 5 debt-to-asset points. The two schools 15 points
   higher under the New Method combine a days-cash band change (+10) with the
   building-related-debt item (+5): International Academy of Smyrna (New 70, days cash
   60 → 20 points; Old 55, 46 days → 10 points; pp.183–184) and Miles Ahead Charter
   School (New 75, 18 days → 10; Old 60, 4 days → 0; pp.225–226).
   (Corrections: an earlier draft of this doc said "5 to 15", corrected after the Claude
   data review; the next draft said the methods differ only on the two debt measures "so
   no larger gap is possible", which missed the days-cash change, corrected 2026-10-27.)
   No designation changes: the designation rule below holds on these points for all 48
   schools. The Old Method's measure points are not in the data download.
   **Decision (Shane accepted the recommendation, 2026-10-27):** publish the bronze (New
   Method) points and say this in the contract.
9a. **Zest and RISE 2023-24: the download and SCSC's report disagree** (found by the
   Claude data review, 2026-10-27). Three versions of the two indicator totals (fiscal
   viability / fiscal management and oversight):
   - Data download (this file): Zest Preparatory Academy (7830645) 30/35, RISE
     Preparatory Charter School (7830647) 35/15, every measure scored; Timely Audit
     Submission is 0 for both. The summary file gives both a financial designation of
     Does Not Meet.
   - Each school's own pages in `scsc_cpf_report_all_schools_2023-24.pdf` (PDF page
     numbers): the cover (Zest p.377, RISE p.291) gives Financial Performance "Not
     Available*", with the footnote "No Financial scores are available because the school
     has failed to submit an independent financial audit for fiscal year 2024." On the
     financial pages (Zest pp.380–381, RISE pp.294–295) the measure and indicator points
     are blank and the section ends "Financial Designation Earned = No Score Available";
     measure 2(f) says "The school did not receive any points because it did submitted
     its audit late, after Decemeber 1."
   - The report's summary table "CPF Performance Across the Term" (pp.29–30): Zest 65/55,
     RISE 65/35.
   **RISE GAAP (measure 2a) conflict** (found 2026-10-27): RISE's report page (p.294)
   says "The school received all possible points because it compiled with all applicable
   laws, rules, regulations, and provisions of the charter contract relating to financial
   management and oversight as evidenced by an annual independent audit" (20 points
   available), while the download gives Adherence to GAAP Standards 0. With 20 points,
   RISE's fiscal management and oversight total would be 35, the summary table's figure.
   Zest's report pages carry no explanation for measures 2(a)–2(d), so no measure-level
   comparison is possible for Zest.
   The designation is Does Not Meet under every version (both indicators below 70), so
   the designation check cannot see the conflict.
   **Decision (Shane accepted the recommendation, 2026-10-27):** publish the download's
   points as given and state all of this in the contract. The download is SCSC's
   machine-readable release and agrees with SCSC's summary file designation; the report
   itself gives two different answers, so no version is clearly the correct one to
   substitute, and masking would remove points SCSC did release.
10. **Other year notes for the contract.**
    - 2020-21: "the SCSC granted all state charter schools the full 15 points for Measure
      1c [Enrollment Variance]" because of COVID enrollment swings
      (`scsc_cpf_framework_2020-21.pdf` p.7); every 2020-21 row shows 15.
    - 2019-20: "operational and financial scores were still calculated, [but] will only be
      included in charter renewal considerations if they improve a school's renewal
      status" (CPF page, Notes About Files 2019-2020).
    - Points only: the underlying ratios are in the per-school PDF reports, not here.
11. **Designation cross-check (reviewers must test; Phase 6 runs it).** The indicator
    totals reproduce the published `financial_designation` in
    `../state_charter_accountability_designations/scsc_school_summary_data.csv` for
    **all 240 school-years** (checked 2026-10-27):
    - through 2022-23 (one score): `fiscal_viability` total ≥ 80 → Meets, 70–79 →
      Approaches, < 70 → Does Not Meet;
    - from 2023-24: both indicator totals ≥ 80 → Meets; both < 70 → Does Not Meet;
      anything else → Approaches (`scsc_cpf_framework_2024-25.pdf` pp.6–7).
12. **No duplicates**: `(system_id, school_year, fin_measure_text)` is unique (0 duplicate
    keys); after cleaning, `(year, district_code, indicator, measure)` is unique too.
13. **`school_name`** varies by year (75 spellings): a dimension attribute, not in gold.

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| system_id | fact_key | district_code | FK to districts dimension (7-digit charter district code) |
| — | fact_key | school_code | Always NULL (district-only topic) |
| school_year | fact_key | year | Int32 ending year |
| fin_measure_category | fact_categorical | indicator | `Near Term`/`Sustainability` → `fiscal_viability`; `-` → `fiscal_management_and_oversight` |
| fin_measure_text | fact_categorical | measure | snake_case (cleaned); plus derived `all` |
| measure_value | fact_metric | points_earned | **key metric**; `unit: score`, 0–100 |
| (framework) | fact_metric | points_possible | `unit: score`, 0–100; per `(year, measure)` from the governing framework; `all` = 100 |
| school_name | dimension_attribute | — | In the districts/schools dimensions |

### Gold table summary

- Grain: `year`, `district_code`, `school_code`, `indicator`, `measure`
- Rows: 2,502 = 2,165 bronze + 337 derived totals (2020: 240, 2021: 280, 2022: 296,
  2023: 328, 2024: 686, 2025: 672); 51 schools
- Key metric: `points_earned`

### Quality checks to author (§15b)

1. `school_code_always_null`.
2. Indicator total reconciliation: per `(year, district_code, indicator)`, the `all` row's
   `points_earned` equals the sum of the other measures' (one-scan pivot, no self-join).
3. The same for `points_possible`, and every `all` row has `points_possible = 100`.
4. `points_earned <= points_possible` on every row.
5. `fiscal_management_and_oversight` rows only from 2024.
6. `enrollment_variance` is under `fiscal_viability` through 2023 and under
   `fiscal_management_and_oversight` from 2024.
7. Complete measure sets: per school-year, `fiscal_viability` has 7 measures (2020–2023)
   or 6 (2024–2025) besides `all`, and `fiscal_management_and_oversight` has 6 (2024–2025).

# child_immunization_coverage — Bronze Data Structure

## Overview

- Topic: child_immunization_coverage
- Source: dph (Georgia Department of Public Health, Immunization Program; data from the GRITS registry)
- Files: 8 HTML reports, `Child Immunization Report {YYYY}.html`, report years 2018–2025 (15.4–15.5 MB each, 124 MB total). Each is a self-contained R flexdashboard page; its tables are embedded as htmlwidget JSON (`<script type="application/json" data-for="htmlwidget-…">`), and its maps are embedded images.
- Unreadable files: none (all 8 parse)
- Year representation: the report year in the file name and in the page title ("GA Immunization Report for Children 19-35 Months, 2025"). The cohort is children aged 19–35 months in that year (2025: born 2022-02-01 to 2024-05-31; 2018: born 2015-02-01 to 2017-05-31), up to date if all doses were given by 36 months. No year column in the tables.
- Filename-to-data year offset: same (the report year is the year the cohort was 19–35 months old).
- Detail levels: state (the "Georgia Totals" bar chart: state coverage by vaccine and N), public health district (18 districts + Unknown), county (159 counties + UNKNOWN). Also statewide breakdowns by race, ethnicity, age band and insurance type (state only; not crossed with geography).
- Percentage scale: 0–100, as strings with a `%` sign (`"75.2%"`); the plot data holds the state values as numbers 0–100.
- Checksums generated: 2026-10-24

## Source Provenance

From `_provenance.md` (written by `src/etl/health/dph/download.py`):

- **Source URL**: https://immunizationstudyreports.s3.us-east-1.amazonaws.com/Child+Report/Child+Immunization+Report+{YYYY}.html (YYYY = 2018 … 2025), linked from https://dph.georgia.gov/immunizations/immunization-data (the page's 8 child links checked 2026-10-24)
- **Retrieved**: 2026-10-24 (UTC)
- **Method**: scripted fetch, saved as served

## File Checksums

Generated: 2026-10-24

| File | SHA-256 |
|------|---------|
| Child Immunization Report 2018.html | eaaf208ceea7d9099da4a7cc1d02af126b726d4d83f88ec37773bac1e160a7ba |
| Child Immunization Report 2019.html | a8f40cced6706560ad7d96b97be3158e45b759f59e64bcebcb5e5d535fe7d166 |
| Child Immunization Report 2020.html | 9ff3c948129cd30013b15ad065e10ac423903b688be150ffaf3c627281e04559 |
| Child Immunization Report 2021.html | 62e7c1b89030ebf06a86e2e5cb1083cc1bc67f5b3f1f0cc6e961314a0848134a |
| Child Immunization Report 2022.html | 9fbb41f0abda6b579c4ccba58ca7ebbb675f4d1e77568d186bd5e198e02a624d |
| Child Immunization Report 2023.html | 820fb557a4a099178ae79001499c20e89b879428932682eca1de77585e901cdf |
| Child Immunization Report 2024.html | 10a68b5d98d4409b6cc5ccd36eeb64e0600cc322f7c82c72e612e03aa3e764da |
| Child Immunization Report 2025.html | 6a1c9ae7a2a63c11d1c16580c693b9500f9c1cc5a7a3bacff6270380c8554b54 |

## Excel Sheet Structure

Not applicable (HTML). The equivalent structure — the embedded tables in every report, identical in all 8 years:

| Section (h1) | Widget | Columns | Rows |
|---------|--------|-------|------|
| Georgia Totals | plotly bar chart | x = percent up to date (number), y = vaccine label, text = "75.2%"; layout title carries "N = 286,826" | 10 bars (7-vaccine series + 9 vaccines) |
| Data by Race | DT table | Race, Total by Race, 7-Vaccine Series, DTaP, IPV, MMR, HiB, HepB, Var, PCV, HepA, Rota | 7 |
| Data by Ethnicity | DT table | Ethnicity, Total by Ethnicity, + the 10 coverage columns | 3 |
| Data by Age | DT table | Age, Total by Age, + 10 | 2 |
| Data by Insurance Coverage | DT table | Insurance Type, + 10 (no total column) | 7 |
| Data by District | DT table | District, Total by District, Flag, + 10 | 19 |
| Data by County | DT table | District, County, Total by County, Flag, + 10 | 160 |
| 7-Vaccine Series, DTaP, … Varicella | images | county maps | — |

DT widget JSON: `x.data` is a list of columns (each a list of strings; values are display strings), `x.container` is the header HTML (`<th>` names). The section heading is the nearest preceding `<div class="section level1"><h1>`. A parser for the transform: find every `<script type="application/json" data-for="htmlwidget-…">`, `json.loads` it, take tables with `x.container`, read headers from the `<th>` tags and rows by zipping `x.data`; identify the table by the preceding h1. The county table has 160 rows in every year (verified for all 8 reports: 159 counties, the same names every year, plus UNKNOWN).

## Summary

The share of Georgia children aged 19–35 months who are up to date on each recommended vaccine — DTaP (4 doses), IPV (3), MMR (1), Hib (3), HepB (3), varicella (1), PCV (4), HepA (2), rotavirus (2–3) — and on the combined 7-vaccine series (4:3:1:3:3:1:4), by county, public health district, race, ethnicity, age band and insurance type, from all GRITS registry records of the birth cohort (286,826 children in 2025; 417,692 in 2018). County figures are counts of children assigned to the county by registry address and the share of them up to date.

## Measure-Family Assessment

- **Families found**: 1
- **Verdict**: SINGLE TOPIC (`health/dph/child_immunization_coverage`)

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | Being up to date on recommended vaccines by 36 months (cohort aged 19–35 months in the report year) | Total by County/District/Race/… (cohort count), 7-Vaccine Series %, and the 9 single-vaccine % columns | pct_up_to_date with a `vaccine` grain categorical (`seven_vaccine_series` the headline value), plus num_children (denominator) | `health/dph/child_immunization_coverage` |

The vaccine columns are same-event variants (coverage of the same cohort on different vaccines); long format with `vaccine` as a grain categorical keeps one key metric. The cohort count is the denominator (`metric_component`); the numerator is not published (derivable as count × percent, rounded).

## Eras

### Era 1: report years 2018–2025 (one structure)

All 8 reports have identical tables, columns, row sets and methods text (only the dates, N and figures change). Methods (all years): all GRITS records for the birth cohort, cleaned (no childhood vaccines, out-of-state, duplicates, test, birth placeholders, deceased removed); county from the first complete Georgia address; no address → county "unknown". Each report's "Differences from Past Studies" says the earlier studies (before this series) were retrospective cohort samples of children turning two in January.

| Column | Description |
|--------|-------------|
| District | Public health district, "District 1-1 Rome" … "District 9-2 Waycross" (18), or "Unknown" |
| County | County name in capitals ("BARTOW", "DEKALB", "MCDUFFIE"), or "UNKNOWN" |
| Race / Ethnicity / Age / Insurance Type | Breakdown label (state-level tables) |
| Total by County (District, Race, Ethnicity, Age) | Number of children in the cohort assigned to the group, with thousands commas ("1,897") |
| Flag | "*" when the county's (district's) GRITS count differs by at least 20% from the expected children aged 19–35 months (OASIS population); "" otherwise |
| 7-Vaccine Series | % up to date on 4 DTaP, 3 IPV, 1 MMR, 3 Hib, 3 HepB, 1 varicella, 4 PCV |
| DTaP, IPV, MMR, HiB, HepB, Var, PCV, HepA, Rota | % up to date on each vaccine |

#### Sample Data

2025, county table (first and last rows):

```
District            County    Total   Flag  7-Vac  DTaP   IPV    MMR    HiB    HepB   Var    PCV    HepA   Rota
District 1-1 Rome   BARTOW    1,897         76.6%  81.0%  92.4%  88.1%  85.6%  90.5%  87.6%  91.8%  69.0%  76.0%
District 1-1 Rome   CATOOSA   425     *     62.4%  68.5%  85.2%  80.7%  77.2%  82.4%  80.9%  85.4%  60.2%  60.7%
District 1-1 Rome   CHATTOOGA 405           82.7%  86.2%  96.0%  94.8%  91.4%  93.1%  94.8%  95.6%  75.8%  76.0%
District 9-2 Waycross WAYNE   506           76.9%  81.0%  93.7%  86.0%  87.4%  90.9%  87.5%  92.7%  74.3%  79.1%
Unknown             UNKNOWN   134,283       77.7%  82.8%  92.2%  89.8%  89.2%  90.0%  90.0%  92.6%  73.6%  74.5%
```

2025 state (plot): 7-vaccine series 75.2%, DTaP 79.8, IPV 91.3, MMR 88.0, Hib 86.7, HepB 89.4, Var 88.1, PCV 91.5, HepA 69.3, Rota 74.1; N = 286,826.

#### Statistics

Per report (sums verified: county totals = district totals = race totals = N):

| Report | N | UNKNOWN county | Unknown share | Flagged counties | Smallest county totals |
|--------|---|---|---|---|---|
| 2018 | 417,692 | 194,702 | 46.6% | 70 | 33, 48, 54 |
| 2019 | 393,260 | 176,117 | 44.8% | 58 | 26, 44, 50 |
| 2020 | 376,815 | 167,107 | 44.3% | 52 | 22, 42, 43 |
| 2021 | 361,297 | 162,542 | 45.0% | 54 | 21, 32, 34 |
| 2022 | 343,087 | 162,474 | 47.4% | 74 | 21, 27, 33 |
| 2023 | 329,662 | 155,566 | 47.2% | 71 | 21, 32, 40 |
| 2024 | 317,724 | 152,933 | 48.1% | 69 | 23, 24, 25 |
| 2025 | 286,826 | 134,283 | 46.8% | 88 | 20, 22, 24 |

County ranges (excluding UNKNOWN): 2018 7-vaccine series 53.1–87.9%, HepA 51.5–89.7%; 2025 7-vaccine series 55.6–90.2%, IPV/MMR/HepB/PCV up to 100.0% in small counties.

#### Null Counts

No missing cells: every county, district and breakdown row has a total and all 10 percentages in every year. Flag is "" when not flagged.

#### Categorical Columns

| Column | Distinct Values |
|--------|----------------|
| Race | American Indian or Alaska Native; Asian; Black or African-American; Native Hawaiian or Other Pacific Islander; Other Race; Unknown; White |
| Ethnicity | Hispanic or Latino; Not Hispanic or Latino; Unknown |
| Age | 19 through 24 months; 25 through 35 months |
| Insurance Type | Multiple Insurance Types; Only Insured without Vaccine Coverage; Only Private; Only Public; Uninsured; Unknown; Any Public Insurance (overlaps the others: at least one dose publicly covered) |
| District | District 1-1 Rome, 1-2 Dalton, 10 Athens, 2 Gainesville, 3-1 Marietta, 3-2 Atlanta, 3-3 Forest Park, 3-4 Lawrenceville, 3-5 Decatur, 4 La Grange, 5-1 Dublin, 5-2 Macon, 6 Augusta, 7 Columbus, 8-1 Valdosta, 8-2 Albany, 9-1 Savannah, 9-2 Waycross; Unknown |
| County | 159 Georgia county names in capitals (same set every year) + UNKNOWN |
| Flag | "*", "" |

Asian / Pacific Islander: published as the split pair (Asian; Native Hawaiian or Other Pacific Islander), no combined bucket. Race counts sum to N (Unknown and Other Race included). Race and ethnicity are separate one-way tables (not crossed).

#### Suppression Markers

None. No cell is suppressed; small counties (20–60 children) are published with their percentages, including 100.0%.

## ETL Considerations

- **Parse the embedded JSON**, not the visible HTML; values are display strings: strip `%` and divide by 100; strip thousands commas from totals. The 7-vaccine series and the state figures for the bar chart come from the plotly widget (`x.data[0].x` numbers, `y` labels; N in `layout.title`).
- **UNKNOWN county is 44–48% of children every year**: children with no Georgia address in GRITS. County coverage describes only children with an address; county totals are not comparable to population. This must go in `limitations`, and the UNKNOWN row cannot join the counties dimension (drop it, or keep the state total separately).
- **Flag "*"** (52–88 counties a year): the county's registry count is ≥20% off the expected population. Keep as a boolean categorical or a quality note; DPH says to interpret all county figures as estimates.
- **Small denominators** (20+ children): no suppression is applied by DPH, and `health` inherits each publisher's suppression (decided by Shane, 2026-10-27), so rates on small cohorts are published as DPH publishes them.
- **County names** are capitalized ("DEKALB", "MCDUFFIE"); map to FIPS with the shared county crosswalk (`add_county_fips`); the District column is redundant with the planned health-district attribute.
- **Doc correction**: the method is the same for all 8 reports (all registry records); the "sampled cohort" design was the pre-2018 studies, not 2018–2024. County tables exist for every year 2018–2025.
- **Insurance table** has no totals in the child report, and "Any Public Insurance" overlaps the other categories (`non_additive`).
- **Demographic breakdowns are state-only**; county rows are all-children only. A topic with both county rows and state-level race/ethnicity/age/insurance rows needs separate categoricals with `all` totals.
- The reports are regenerated in place on S3 (2018–2024 share one template and methods text); a later re-download could differ; checksums detect that.

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| (report year, file name) | fact_key | year | Cohort year; `year_meaning`: children aged 19–35 months in the year |
| County | fact_key | county_fips | Via county-name crosswalk; drop UNKNOWN |
| District | dimension_attribute / not_in_gold | — | Planned county → health-district attribute |
| Race / Ethnicity | fact_key | demographic | State-only rows; split Asian / NHPI |
| Age | fact_categorical | age_group | 19_24_months / 25_35_months; state-only |
| Insurance Type | fact_categorical | insurance_type | State-only; "Any Public" non-additive |
| (vaccine column names) | fact_categorical | vaccine | seven_vaccine_series, dtap, ipv, mmr, hib, hepb, varicella, pcv, hepa, rotavirus |
| 7-Vaccine Series … Rota | fact_metric | pct_up_to_date | key metric, proportion 0–1 |
| Total by County / District / Race / Ethnicity / Age | fact_metric | num_children | denominator (metric_component) |
| Flag | fact_categorical or not_in_gold | population_mismatch_flag | "*" → true |

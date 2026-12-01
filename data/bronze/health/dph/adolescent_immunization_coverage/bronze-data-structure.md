# adolescent_immunization_coverage — Bronze Data Structure

## Overview

- Topic: adolescent_immunization_coverage
- Source: dph (Georgia Department of Public Health, Immunization Program; data from the GRITS registry)
- Files: 8 HTML reports, `Adolescent Immunization Report {YYYY}.html`, report years 2018–2025 (14.9–15.0 MB each, 120 MB total). Self-contained R flexdashboard pages; tables embedded as htmlwidget JSON; maps embedded as images.
- Unreadable files: none (all 8 parse)
- Year representation: report year in the file name and page title ("… Adolescents Aged 13 through 17 Years …, Georgia 2025"). The cohort is adolescents aged 13–17 in that year: five birth years (2025: born 2008-01-01 to 2012-12-31; 2018: 2001–2005), up to date if all doses were given by 18 years. The "Data by Birth Year" table has a `Birth Year` column (integer).
- Filename-to-data year offset: same (report year = year the cohort was 13–17). Birth years = report year − 17 … − 13.
- Detail levels: state ("Georgia Totals" bar chart), public health district (18 + Unknown), county (159 + UNKNOWN). Statewide breakdowns by race, ethnicity, birth year and insurance type.
- Percentage scale: 0–100 strings with `%` ("65.0%"); plot values numeric 0–100.
- Checksums generated: 2026-10-24

## Source Provenance

From `_provenance.md` (written by `src/etl/health/dph/download.py`):

- **Source URL**: https://immunizationstudyreports.s3.us-east-1.amazonaws.com/Adolescent+Report/Adolescent+Immunization+Report+{YYYY}.html (YYYY = 2018 … 2025), linked from https://dph.georgia.gov/immunizations/immunization-data (the page's 8 adolescent links checked 2026-10-24)
- **Retrieved**: 2026-10-24 (UTC)
- **Method**: scripted fetch, saved as served

## File Checksums

Generated: 2026-10-24

| File | SHA-256 |
|------|---------|
| Adolescent Immunization Report 2018.html | 9830ee7c4f52b857024cf5aa5177f622a234b7d2831a97879b54fc6c311b3f7b |
| Adolescent Immunization Report 2019.html | 6888caac212517d7e6cda4fd50a9471d4f6f9ec7639e2e44e67abbe9548387a5 |
| Adolescent Immunization Report 2020.html | 99581259e904bad3d5daa3e5379a78f9335c904fe146a2e3b916ed428c164454 |
| Adolescent Immunization Report 2021.html | 4e99efe1838da1c4d88a2f465a93f21e1b31a31842cff10f23851d25e99c057f |
| Adolescent Immunization Report 2022.html | da1288be9ae885a652aed93a309c56ff7fa1c43c7aef4b8137da6cee03abfa1e |
| Adolescent Immunization Report 2023.html | 617ec7295495ba601feee28e92bcdfedf790f98b7f053494798a6cbd52d310c7 |
| Adolescent Immunization Report 2024.html | 375df1c7304c3df9ce291b11717c4585b64acc58885f80b87f3e2413b62e3eed |
| Adolescent Immunization Report 2025.html | 1d71f9b02bd5dc09eead6966270d1319a19a61c164bad4f640d51ef9ad45f8a5 |

## Excel Sheet Structure

Not applicable (HTML). Embedded tables, identical in all 8 years:

| Section (h1) | Widget | Columns | Rows |
|---------|--------|-------|------|
| Georgia Totals | plotly bar chart | x = percent (number), y = vaccine label; "N = 1,014,890" in layout title | 9 bars |
| Data by Race | DT table | Race, Total by Race, Adolescent Series, Tdap, IPV, MMR, HepB, Var, MenACWY, HPV, HepA | 7 |
| Data by Ethnicity | DT table | Ethnicity, Total by Ethnicity, + 9 coverage columns | 3 |
| Data by Birth Year | DT table | Birth Year, Total by Birth Year, + 9 | 5 |
| Data by Insurance Coverage | DT table | Insurance Type, Total by Insurance Type, + 9 | 7 |
| Data by District | DT table | District, Total by District, Flag, + 9 | 19 |
| Data by County | DT table | District, County, Total by County, Flag, + 9 | 160 |

Same parsing approach as `child_immunization_coverage` (DT widget: `x.data` columns, `x.container` `<th>` headers; table identified by the preceding h1). Verified for all 8 reports: 160 county rows (the same 159 names every year + UNKNOWN), constant label sets for race, ethnicity, insurance and district; birth years shift with the report year.

## Summary

The share of Georgia adolescents aged 13–17 up to date on each recommended vaccine — Tdap (1 dose), MenACWY (1), HPV (2–3 by age at first dose), IPV (3), MMR (2), HepB (3 in the vaccine list; 2 in the series definition), varicella (2), HepA (2) — and on the adolescent series (1 Tdap, 3 IPV, 2 MMR, 2 HepB, 2 Var, 1 MenACWY; HPV and HepA not included), by county, district, race, ethnicity, birth year and insurance type, from all GRITS registry records of the five birth years (1,014,890 adolescents in 2025; 1,094,882 in 2018).

## Measure-Family Assessment

- **Families found**: 1
- **Verdict**: SINGLE TOPIC (`health/dph/adolescent_immunization_coverage`)

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | Being up to date on recommended adolescent vaccines (cohort aged 13–17 in the report year) | Total by group (cohort count), Adolescent Series %, Tdap, IPV, MMR, HepB, Var, MenACWY, HPV, HepA % | pct_up_to_date with a `vaccine` grain categorical (`adolescent_series` the headline; HPV is the most-watched single vaccine), plus num_adolescents (denominator) | `health/dph/adolescent_immunization_coverage` |

Same-event variants across vaccines; long format by `vaccine`. Kept separate from the child topic (different cohort, vaccine set and series definition), as the doc proposes.

## Eras

### Era 1: report years 2018–2025 (one structure)

Methods identical in all years (all GRITS records for the five birth years, same cleaning rules as the child report; county from the first complete Georgia address, else "unknown"). "Differences from Past Studies": earlier (pre-series) studies sampled 7th graders in schools.

| Column | Description |
|--------|-------------|
| District | "District 1-1 Rome" … "District 9-2 Waycross" (18), or "Unknown" |
| County | County name in capitals, or "UNKNOWN" |
| Race / Ethnicity / Insurance Type | Breakdown label |
| Birth Year | Integer birth year (5 per report) |
| Total by … | Adolescents in the group, with thousands commas |
| Flag | "*" if the county's (district's) GRITS count differs by ≥20% from the expected population (the note text says "children aged 19 through 35 months", a template error carried from the child report); "" otherwise |
| Adolescent Series | % up to date on 1 Tdap, 3 IPV, 2 MMR, 2 HepB, 2 Var, 1 MenACWY |
| Tdap, IPV, MMR, HepB, Var, MenACWY, HPV, HepA | % up to date on each vaccine |

#### Sample Data

2025 state (plot): Adolescent Series 65.0%, Tdap 72.7, MenACWY 73.0, HPV 38.2, MMR 86.1, HepB 95.2, HepA 90.4, Var 83.3, IPV 88.0; N = 1,014,890.

2025 birth-year table:

```
Birth Year  Total     Series  Tdap   IPV    MMR    HepB   Var    MenACWY  HPV    HepA
2008        220,222   66.1%   74.6%  88.2%  85.7%  95.3%  83.4%  75.0%    44.3%  90.1%
2012        189,877   63.0%   70.3%  87.8%  86.5%  94.8%  83.2%  70.4%    28.8%  90.7%
```

2025 county table, UNKNOWN row: 558,988 adolescents; series 67.7%, HPV 39.7%.

#### Statistics

Per report (county totals = district totals = race totals = N):

| Report | N | UNKNOWN county | Unknown share | Flagged counties | Smallest county totals |
|--------|---|---|---|---|---|
| 2018 | 1,094,882 | 559,516 | 51.1% | 82 | 60, 108, 140 |
| 2019 | 1,111,064 | 552,915 | 49.8% | 75 | 59, 118, 125 |
| 2020 | 1,127,763 | 563,843 | 50.0% | 75 | 67, 111, 123 |
| 2021 | 1,133,110 | 575,638 | 50.8% | 82 | 64, 113, 129 |
| 2022 | 1,129,763 | 586,208 | 51.9% | 93 | 62, 111, 120 |
| 2023 | 1,121,935 | 599,115 | 53.4% | 105 | 58, 104, 110 |
| 2024 | 1,109,996 | 645,940 | 58.2% | 130 | 48, 67, 107 |
| 2025 | 1,014,890 | 558,988 | 55.1% | 135 | 44, 64, 105 |

County ranges (excluding UNKNOWN): 2018 series 42.9–80.2%, HPV 13.6–61.8%, HepA 20.5–85.6%; 2025 series 28.6–82.6%, HPV 10.9–63.1%, HepA 78.9–98.5%.

#### Null Counts

None: every row has a total and all 9 percentages in every year.

#### Categorical Columns

| Column | Distinct Values |
|--------|----------------|
| Race | American Indian or Alaska Native; Asian; Black or African-American; Native Hawaiian or Other Pacific Islander; Other Race; Unknown; White |
| Ethnicity | Hispanic or Latino; Not Hispanic or Latino; Unknown |
| Birth Year | 5 consecutive years ending report year − 13 (2025: 2008–2012) |
| Insurance Type | Multiple Insurance Types; Only Insured without Vaccine Coverage; Only Private; Only Public; Uninsured; Unknown; Any Public Insurance (overlaps the others) |
| District | the same 18 districts as the child report + Unknown |
| County | 159 county names in capitals + UNKNOWN |
| Flag | "*", "" |

Asian / Pacific Islander: split pair published (Asian; Native Hawaiian or Other Pacific Islander), no combined row.

#### Suppression Markers

None.

## ETL Considerations

- **Parse the embedded JSON** (as for the child report): strip `%` (÷100) and commas; Birth Year arrives as an integer, everything else as strings.
- **UNKNOWN county is 50–58% of adolescents** and rising (no Georgia address in GRITS); county coverage describes only adolescents with an address. The "Unknown" race and ethnicity groups have very low coverage (2025 race Unknown: series 16.4%), consistent with sparse records. Put both in `limitations`.
- **Flagged counties rise to 135 of 159 in 2025**: most county counts are ≥20% off the expected population; county figures are estimates (DPH's wording).
- **HepA jumps between 2018 and 2025** (county max 85.6% → 98.5%; state 2018 birth years 57.6–76.0%): likely a birth-cohort effect (universal childhood HepA vaccination was recommended from 2006, after the 2001–2005 cohorts were born), not a method change; worth a trend note (unverified against DPH text).
- **Adolescent series excludes HPV and HepA**; the HepB definition differs between the vaccine list ("3 doses") and the series ("2 doses"). Note both in column descriptions.
- **Insurance**: "Any Public Insurance" overlaps the other six (which sum to N): `non_additive`.
- **Demographic and birth-year breakdowns are state-only**; county rows are all-adolescents only.
- County names in capitals → FIPS via the shared county crosswalk.
- **Doc correction** (same as the child report): every report 2018–2025 uses all registry records with county tables; the sampled design predates the series.

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| (report year, file name) | fact_key | year | `year_meaning`: adolescents aged 13–17 in the year |
| County | fact_key | county_fips | Via crosswalk; drop UNKNOWN |
| District | dimension_attribute / not_in_gold | — | Health-district attribute |
| Race / Ethnicity | fact_key | demographic | State-only rows |
| Birth Year | fact_categorical | birth_year | State-only; or leave out |
| Insurance Type | fact_categorical | insurance_type | State-only; non-additive "Any Public" |
| (vaccine column names) | fact_categorical | vaccine | adolescent_series, tdap, ipv, mmr, hepb, varicella, menacwy, hpv, hepa |
| Adolescent Series … HepA | fact_metric | pct_up_to_date | key metric, proportion 0–1 |
| Total by … | fact_metric | num_adolescents | denominator (metric_component) |
| Flag | fact_categorical or not_in_gold | population_mismatch_flag | |

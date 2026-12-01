# hiv_surveillance — Bronze Data Structure

## Overview

- Topic: hiv_surveillance (shared bronze directory; feeds `health/dph/hiv_new_diagnoses` and `health/dph/people_living_with_hiv`)
- Source: dph (Georgia Department of Public Health, HIV Epidemiology Unit, annual "HIV Surveillance Summary Report, Georgia")
- Files: 6 PDFs, one per data year 2019–2024 (8.4 MB in total; 44, 44, 45, 46, 55 and 54 pages). Text PDFs exported from Microsoft Word; `pdftotext -layout` (poppler) extracts every table cleanly, no OCR needed. pdfplumber 0.11.10 is also installed.
- Unreadable files: none
- Year representation: the data year is in each file name (irregular names: `HIV_EPI_{YYYY}_…`, `HIV Surveillance Summary Report, Georgia, {YYYY}_…`) and in every table title ("…, Georgia, 2019", "…, GA, 2024"). No year column. Calendar year: new diagnoses are people diagnosed in that year; people with HIV (PLWH/PWH) are people living in Georgia with diagnosed HIV during or at the end of that year ("as of 12/31/YYYY" in 2019–2021).
- Filename-to-data year offset: same. Other dates in the names are issue dates (`12072023`, `20240318`, `202604`, "updated on 3.13.26"), not data years.
- Detail levels: state, public health district (18) and county (159) in the county table; the state row is printed only in 2023–2024 (2019–2022 state totals come from Table 1 / Table 5). Other tables are state-level by demographics, district-level by demographics, and the Atlanta MSA.
- Percentage scale: county table has no percentages; rates are per 100,000. Other tables show column % on 0–100.
- Checksums generated: 2026-10-24

## Source Provenance

From `_provenance.md` (written by `src/etl/health/dph/download.py`):

- **Source URL**: the six "HIV Surveillance Summary Report, Georgia, {YYYY}" links on https://dph.georgia.gov/epidemiology/hiv-epidemiology-unit/hiv-case-surveillance-and-care-continuum, each `https://dph.georgia.gov/document/document/{slug}/download` (slugs listed per file in `_provenance.md`)
- **Retrieved**: 2026-10-24 (UTC). Server Last-Modified: 2024 report 2026-04-28; 2023 report 2026-03-13 (a re-issue, "updated on 3.13.26"); 2022 report 2024-03-18; 2019–2021 reports 2023-12-08 ("fixed error" re-issues)
- **Method**: scripted fetch (plain GET), saved as served under the server's Content-Disposition file names

## File Checksums

Generated: 2026-10-24

| File | SHA-256 |
|------|---------|
| HIV Surveillance Summary Report, Georgia, 2023_updated on 3.13.26_ally.pdf | 4c980ce33b31689292fb0483b9da58bd761c9a0c2e40d2ad471b82f6db7c3073 |
| HIV_EPI_2019_GA_HIV_Surveillance_Summary_12072023_fixed error.pdf | e5ea1479c93d57d3e1b249517999c8651f33494059ca13da9f1d3a98791cee61 |
| HIV_EPI_2020_GA_HIV_Surveillance_Summary_120723_Fixed error.pdf | 8c654206b9a1bc08ee58afb6611a18acca308ecfa9119a644bfed26287b30adc |
| HIV_EPI_2021_GA_HIV_Surveillance_Summary_20231207_fixed error.pdf | e2e20ab6a94ca1625409541aade9946e0165b3a9dd6544dc57d480025bbd9f64 |
| HIV_EPI_2022_HIV_Surveillance_Summary_20240318.pdf | d387f3ddfd3714e6e4f7b1e4629fbbe6fefcd9cac5cf975d6e8e38ff057e4ca2 |
| HIV_EPI_2024_GA_HIV_Surveillance_Summary_202604.pdf | 7c4a4f51b5103dc62a3070d448e77f67c1e5afc91b894de65707b4a3e4f926aa |

## Excel Sheet Structure

Not applicable (PDF reports). Report contents by year (table numbers as printed):

| Report | Pages | State tables (demographics) | District tables | MSA / late-diagnosis tables | County table | Other |
|--------|------:|------------------------------|-----------------|------------------------------|--------------|-------|
| 2019 | 44 | T1–T4 new diagnoses, late diagnoses, stage 3 (all; males; females; transgender); T5–T8 PLWH and PLWH ever stage 3 (same splits) | T9–T26, one per district (diagnoses and PLWH by sex, race/ethnicity, age, transmission category) | T27 Atlanta MSA; T28 late diagnoses by district and MSA | **T29, pp. 39–42** | T30 general population by race/ethnicity |
| 2020 | 44 | T1–T8 as 2019 (cisgender male/female) | T9–T26 | T27, T28 | **T29, pp. 39–42** | T30; erratum note: Table 15 (East Metro) corrected |
| 2021 | 45 | T1–T8 (cisgender; transgender and additional gender identity) | T9–T26 | T27, T28 | **T29, pp. 39–43** | T30 |
| 2022 | 46 | T1–T8 | T9–T26 | T27, T28 | **T29, pp. 39–42** | T30 deaths among PWH; T31 population by race/ethnicity |
| 2023 | 55 | T1–T7 diagnoses (all; cisgender men; cisgender women; transgender/additional gender identity; Black NH; White NH; Hispanic); T8–T14 PWH (same splits) | T15–T32 | T33 Atlanta MSA; T34 diagnoses and late diagnoses by district and MSA | **T35, pp. 47–51** | T36 deaths (all cause) among PWH; T37 population by race and ethnicity |
| 2024 | 54 | T1–T14 as 2023 | T15–T32 | T33, T34 | **T35, pp. 46–50** | T36, T37 |

The county table is the only table at county grain, and the only one that carries population rates below the state. The district tables (T9–T26 / T15–T32) carry counts and column % by birth sex, gender identity, race and ethnicity, age group and transmission category (unadjusted and adjusted by multiple imputation), with the same `<5` / `---` censoring; they are district-only and, per the health domain rule (data-model decision 2), have no key in gold.

## Summary

Georgia DPH's annual HIV surveillance counts from eHARS: new HIV diagnoses (all stages) and people living with diagnosed HIV, with population rates per 100,000, by county and public health district, 2019–2024. The state-level tables add late diagnoses (stage 3 within 12 months of HIV diagnosis), stage 3 (AIDS) diagnoses and PWH ever stage 3, by gender identity, race and ethnicity, age and transmission category. State totals: new diagnoses 2,504 (2019), 2,016 (2020), 2,412 (2021), 2,575 (2022), 2,442 (2023), 2,485 (2024); PLWH/PWH 58,594, 59,949, 61,518, 63,984, 65,195, 66,898.

## Measure-Family Assessment

- **Families found**: 2 (county table); the state tables add further events (late diagnosis, stage 3 diagnosis, deaths among PWH) that are out of scope for the county topics
- **Verdict**: SPLIT REQUIRED into 2 topics, both read from this shared directory

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | A new HIV diagnosis (any stage) of a Georgia resident in the year | HIV Diagnoses N (count), HIV Diagnoses Rate/100,000 | `hiv_diagnoses_per_100k` (published rate, `rate_per_population`), with `num_hiv_diagnoses` beside it | `health/dph/hiv_new_diagnoses` |
| 2 | A person with diagnosed HIV living in Georgia in the year (prevalence) | PWH/PLWH N (count), PWH Rate/100,000 | `people_with_hiv_per_100k` (published rate), with `num_people_with_hiv` beside it | `health/dph/people_living_with_hiv` |

Incidence and prevalence are different events (the doc already says "different events, so separate topics"); the litmus test confirms it (a one-line summary needs "and"). Within each family the count is the rate's numerator. The denominator (population) is not printed, so it cannot be a `metric_component` from this bronze; the rate is published, not computable here (a transform could join OASIS population for the same year, but the published rate should be kept as served). Late diagnoses, stage 3 diagnoses and deaths exist only at state (and late diagnoses at district) level: possible later state-only topics, not part of these two. The two sibling reports must cross-reference each other.

## Eras

Layout eras of the county table (the only table either topic reads at county grain). All eras have the same four measures in the same order: diagnoses N, diagnoses rate, PWH N, PWH rate, one row per district followed by its counties (counties alphabetical within district).

### Era 1: 2019–2021 (Table 29, "County" names, no state row)

| Column (as printed) | Description |
|--------|-------------|
| (row label) | District ("1-1 Northwest (Rome)") or county ("Bartow County"); 3-4 printed on two lines ("3-4 East Metro" / "(Lawrenceville)") with the numbers on the second line in 2020–2021, on a middle line in 2019 |
| HIV Diagnoses (all stages) — N¹ | New diagnoses in the year; `<5` for 1–4 |
| HIV Diagnoses (all stages) — Rate/100,000²,³ | Per 100,000; `-` (2019) or `--` (2020–2021) when censored; `0.0` on zero counts |
| PLWH as of 12/31/YYYY (2021: "PWH as of 12/31/2021") — N¹ | People living with diagnosed HIV at year end |
| … — Rate/100,000²,³ | Per 100,000 |

Footnotes: "1. Values of 1-4 are censored 2. Rates are not calculated when numerator is <12. 3. Persons residing in correctional facilities are included in this report and may inflate rates in certain geographic regions where there are large numbers of HIV-positive inmates. 4. Most cases associated with a federal immigration detention facility located in this county." (Stewart, printed "Stewart County4"). 2020 adds: "Data for 2020 diagnoses should be interpreted with caution due to the impact of the COVID-19 pandemic on access to HIV testing".

#### Sample Data

```
2019  1-1 Northwest (Rome)        48     7.0    1162     170.0
2019  Bartow County                7     6.5     213     197.7
2019  Catoosa County              <5      -       70     103.6
2019  Fulton County              557    52.4   16120    1515.1
2020  Tattnall County             <5     --      102     402.1
2021  Jones County                 6    21.1      54     190.1
2021  Fulton County              537    50.4  16,667  1,564.5
```

#### Statistics (county rows only)

| Year | Rows (dist / county) | Dx N numeric (sum, max) | Dx `<5` | Dx rates shown | PWH N numeric (sum, max) | PWH `<5` | PWH rates shown |
|------|------|------|------:|------:|------|------:|------:|
| 2019 | 18 / 159 | 92 (2,351, 557 Fulton) | 67 | 92 | 158 (57,677, 16,120) | 1 | 158 |
| 2020 | 18 / 159 | 89 (1,877, 481) | 70 | 90 | 159 (59,074, 16,377) | 0 | 159 |
| 2021 | 18 / 159 | 78 (2,212, 537) | 81 | 78 | 157 (60,532, 16,667) | 2 | 157 |

Diagnosis rates 0.0–89.6 (2019), 0.0–44.6 (2020), 0.0–50.4 (2021); PWH rates 56.5–2,302.9.

#### Null Counts

No blank cells: every row has all four values; censoring is printed (`<5`, `-`/`--`). Zero diagnoses are printed `0` with rate `0.0` (33, 40 and 23 counties).

#### Categorical Columns

| Column | Distinct Values |
|--------|----------------|
| District rows (18) | 1-1 Northwest (Rome); 1-2 North Georgia (Dalton); 2 North (Gainesville); 3-1 Cobb/Douglas; 3-2 Fulton; 3-3 Clayton; 3-4 East Metro (Lawrenceville); 3-5 DeKalb; 4 LaGrange; 5-1 South Central (Dublin); 5-2 North Central (Macon); 6 East Central (Augusta); 7 West Central (Columbus); 8-1 South (Valdosta); 8-2 Southwest (Albany); 9-1 Coastal (Savannah); 9-2 Southeast (Waycross); 10 Northeast (Athens) |
| County rows (159) | "{Name} County", all 159 Georgia counties once each, same set every year; "Stewart County4" carries the footnote digit; "DeKalb", "McDuffie", "McIntosh", "Jeff Davis", "Ben Hill" spelled as usual |

#### Suppression Markers

| Column | Non-Numeric Values (2019 / 2020 / 2021) |
|--------|-------------------|
| Diagnoses N | `<5`: 67 / 70 / 81 |
| Diagnoses rate | `-` 67 (2019); `--` 69 (2020), 81 (2021) |
| PWH N | `<5`: 1 (Webster) / 0 / 2 (Quitman, Webster) |
| PWH rate | `-` 1 (2019); `--` 2 (2021) |

**The "<12" footnote is not applied in this era**: rates are printed on counts of 5–11 (diagnoses: 32, 23 and 31 counties; PWH: 6, 7 and 7), e.g. 2019 Union County 5 → 20.4. Two 2020 anomalies: Upson County diagnoses `<5` with a printed rate of 3.8 (which reveals the censored count, about 1), and Webster County PWH printed as `3` (a 1–4 count not censored).

### Era 2: 2022 (Table 29, "Co." names, no state row)

| Column (as printed) | Description |
|--------|-------------|
| (row label) | District ("3-1 Cobb-Douglas") or county ("Bartow Co.") |
| HIV Diagnoses — N¹ | New diagnoses (header no longer says "all stages") |
| HIV Diagnoses — Rate/100,000²,³ | `---` when censored |
| PWH — N¹ | People with HIV ("residence in the state of Georgia during the given year") |
| PWH — Rate/100,000²,³ | `---` when censored |

Footnotes now read "1. Counts of 1-4 are censored. 2. Rates are not calculated when the numerator is <12. …4. Many cases associated with a federal immigration detention facility are located in this county."

#### Sample Data

```
2022  Newton Co.      17    14.5    457    388.5
2022  Tattnall Co.     9     ---    114    473.7
2022  Banks Co.        0     0.0     15     77.6
2022  Fulton Co.     526    48.9  16,975  1,579.6
```

#### Statistics

Rows 18 districts / 159 counties. County diagnoses: 80 numeric (sum 2,403, max 526), 79 `<5`; rates shown on 52 counties (0.0–112.6). County PWH: 158 numeric (sum 63,073), 1 `<5` (Webster); rates shown on 152 (52.8–2,839.9).

#### Null Counts

None blank; 21 counties with 0 diagnoses (rate `0.0`).

#### Categorical Columns

| Column | Distinct Values |
|--------|----------------|
| District rows (18) | as Era 1, except "3-1 Cobb-Douglas" and "3-3 Clayton (Jonesboro)" |
| County rows (159) | "{Name} Co."; "Stewart Co.4" |

#### Suppression Markers

| Column | Non-Numeric Values |
|--------|-------------------|
| Diagnoses N | `<5`: 79 |
| Diagnoses rate | `---`: 107 (79 censored counts + 28 counts of 5–11) |
| PWH N | `<5`: 1 |
| PWH rate | `---`: 7 (Webster `<5`, plus Glascock 7, Taliaferro 10, Chattahoochee 11, Quitman 5, Schley 9, Baker 6) |

From 2022 the `<12` rule is applied consistently: no rate on any count of 1–11 (0 exceptions), and every count ≥ 12 has a rate.

### Era 3: 2023–2024 (Table 35, "Georgia (Total)" row added)

Same columns, markers and county labels as Era 2; the table is renumbered 35 and the title says "(Counts and rates per 100,000 population), GA, YYYY". A first row "Georgia (Total)" carries the state figures (2023: 2,442 / 22.1 / 65,195 / 591.1; 2024: 2,485 / 22.2 / 66,898 / 598.3). District 3-4 is "3-4 GNR". Header sample (2024, p. 46):

```
                             HIV Diagnoses                   PWH
                                N1    Rate/100,0002,3       N1  Rate/100,0002,3
Georgia (Total)              2,485              22.2    66,898           598.3
1-1 Northwest (Rome)            77              10.6     1,563           215.6
Bartow Co.                      19              16.2       304           258.7
Catoosa Co.                     <5                ---       99           143.6
Gordon Co.                       8                ---       91           149.8
Murray Co.                       0               0.0        43           104.1
Stewart Co.4                   <5                ---     140          2911.2
Webster Co.                     0               0.0       <5              ---
```

#### Statistics

| Year | Dx numeric (sum) | Dx `<5` | Dx rates shown | PWH numeric (sum) | PWH `<5` | PWH rates shown |
|------|------|------:|------:|------|------:|------:|
| 2023 | 90 (2,280) | 69 | 61 | 159 (63,957) | 0 | 152 |
| 2024 | 92 (2,335) | 67 | 62 | 158 (66,061) | 1 | 152 |

Diagnosis rates 0.0–78.1 (2023), 0.0–95.8 (2024, Butts); PWH rates up to 3,166.5 (2023) and 2,911.2 (2024, Stewart: immigration detention facility).

#### Null Counts

None blank; 29 (2023) and 32 (2024) counties with 0 diagnoses.

#### Categorical Columns

| Column | Distinct Values |
|--------|----------------|
| State row | "Georgia (Total)" |
| District rows (18) | as Era 2, except "3-4 GNR" |
| County rows (159) | "{Name} Co.", "Stewart Co.4" |

#### Suppression Markers

| Column | 2023 / 2024 |
|--------|-------------------|
| Diagnoses N | `<5`: 69 / 67 |
| Diagnoses rate | `---`: 98 / 97 |
| PWH N | `<5`: 0 / 1 (Webster) |
| PWH rate | `---`: 7 / 7 (the same small counties as 2022) |

## ETL Considerations

- **Parsing**: `pdftotext -layout` on the county-table pages, then one regex per row (`label  N  rate  N  rate`), recovers exactly 177 rows (2019–2022) or 178 (2023–2024) per report: 18 districts + 159 counties (+ state). Locate the pages by content, not number (39–42, 39–42, 39–43, 39–42, 47–51, 46–50). Handle: the wrapped "3-4 East Metro (Lawrenceville)" label (Era 1); repeated page headers and page numbers; footnote digit glued to "Stewart County4" / "Stewart Co.4"; thousands commas present in 2020–2024 counts but not 2019, and in 2021–2023 rates ("1,564.5") but not 2019, 2020 or 2024 ("1599.6"). Assert the row count and the 159-county set per year.
- **Rows**: district rows precede their counties; tell them apart by the leading district number. District and state rows are not gold rows (district-only has no key); keep the state row (2023–2024) or take state totals from Table 1 (diagnoses) and Table 5/8 (PWH) for all years: 2,504 / 58,594 (2019) … 2,485 / 66,898 (2024).
- **County sums do not reach the state total**: the 18 district rows sum to fewer than the state total every year (diagnoses 2,493 vs 2,504 in 2019 … 2,479 vs 2,485 in 2024; PWH 57,683 vs 58,594 … 66,064 vs 66,898, i.e. about 800–1,240 PWH and 1–19 diagnoses not assigned to any district). The reports do not explain it (probably unknown or unassignable county of residence; unverified). Never derive the state row from counties.
- **District vs its counties** (check, where no county is `<5`): exact in 2020–2024; in 2019 five districts' PWH exceed their county sum by 1 (e.g. 1-1 Northwest 1,162 vs 1,161), so county figures are internally rounded or adjusted slightly in 2019.
- **Censoring**: `<5` = 1–4 (never 0: zero is printed `0`). Rate markers `-`, `--`, `---` all mean "not calculated". Gold: NULL count and rate for `<5` (`zero_is_real=True`, a `null_meaning` "1-4 cases, censored by DPH"); NULL rate where DPH did not compute one. Never recompute a rate.
- **Rate suppression changed in 2022**: 2019–2021 print rates on counts of 5–11 despite the "<12" footnote; 2022–2024 suppress them. A transform that keeps published rates gets more small-county rates in 2019–2021 than later; to make years comparable, NULL every rate whose count is under 12 (and note it), or keep as served and say so in `limitations`. Two 2020 anomalies to handle: Upson diagnoses `<5` with rate 3.8 (NULL the rate: it reveals a censored count) and Webster PWH `3` (an uncensored 1–4 count: keep it, since `health` inherits each publisher's suppression, decided by Shane 2026-10-27).
- **Rate denominator**: "the {YYYY} estimates of the Georgia resident population retrieved from the Georgia Department of Public Health, Office of Health Indicators for Planning (OHIP)", same year as the data, per 100,000 (the OASIS population). Implied Fulton population (count / rate × 100,000): about 1.063 M (2019), 1.078 M (2020), 1.065 M (2021), 1.075 M (2022), 1.079 M (2023), 1.090 M (2024). The population is not printed.
- **Correctional facilities are included**: rates are inflated in counties with prisons and in Stewart County (federal immigration detention facility; PWH rate 2,911 per 100,000 in 2024). Say so in `limitations`; the footnote flags only Stewart.
- **PWH definition**: 2019–2020 "Persons living with HIV (PLWH) … as of 12/31/YYYY"; 2021 "Persons with HIV (PWH)"; 2022 on "People with HIV … with a residence in the state of Georgia during the given year … regardless of where they resided at the time of diagnosis". Treat as one measure with a wording change (unverified that the method changed).
- **Diagnoses**: "HIV Diagnoses (all stages)" in 2019–2021, "HIV Diagnoses" from 2022; same definition (residents of Georgia at the time of diagnosis, regardless of stage). 2020 diagnoses are depressed by COVID-19 testing disruption (state 2,016 vs 2,504 in 2019); DPH's caution belongs in `limitations`.
- **Reporting lag and re-issues**: 2022–2024 data are "reported through December 31" of the following year; each report is a snapshot (later reports do not revise earlier years' tables). DPH re-issues corrected reports under new names and URLs (2019–2021 "fixed error" on 2023-12-07; 2020's erratum fixed district Table 15; 2023 re-issued 2026-03-13): re-check the page and re-pull a year whose link changes. The 2019 report's intro reads "reported through December 31, 2019 for cases diagnosed through December 31, 2020" (apparently swapped).
- **County names** → FIPS via the shared county crosswalk after stripping " County" / " Co." and a trailing footnote digit.
- **District names change** (3-1 Cobb/Douglas → Cobb-Douglas; 3-3 Clayton → Clayton (Jonesboro); 3-4 East Metro (Lawrenceville) → GNR): irrelevant for county gold, relevant if district rows are ever used.

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| (data year, from file name / title) | fact_key | year | Calendar year |
| county row label | fact_key | county_fips | Via crosswalk; state rows have NULL geography |
| district row label | not_in_gold | — | District-only rows have no key (decision 2); district is a planned counties-dimension attribute |
| "Georgia (Total)" row (2023–24) / Table 1 & 5/8 totals | fact rows (state) | — | State rows with NULL `county_fips` and `tract_geoid` |
| HIV Diagnoses N | fact_metric | num_hiv_diagnoses | `hiv_new_diagnoses`; `count`; NULL for `<5` |
| HIV Diagnoses Rate/100,000 | fact_metric | hiv_diagnoses_per_100k | key metric of `hiv_new_diagnoses`; `rate_per_population`; NULL where not calculated |
| PWH/PLWH N | fact_metric | num_people_with_hiv | `people_living_with_hiv`; `count`; NULL for `<5` |
| PWH/PLWH Rate/100,000 | fact_metric | people_with_hiv_per_100k | key metric of `people_living_with_hiv`; `rate_per_population` |
| Footnote digit on Stewart | not_in_gold | — | Goes into `limitations` |
| State/district demographic tables (sex, gender identity, race/ethnicity, age, transmission category; late and stage 3 diagnoses; deaths) | not_in_gold (for these two topics) | — | State or district grain only; candidate later state-level topics |

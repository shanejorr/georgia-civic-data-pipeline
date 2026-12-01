# dialysis_facility_quality — Bronze Data Structure

## Overview

- Topic: dialysis_facility_quality (D6 in `docs/health-data-sources.md`)
- Source: cms (CMS Provider Data Catalog / Care Compare, dataset `23ew-n7w9` "Dialysis Facility - Listing by Facility")
- Files: `dialysis_facility_listing_ga_p001.json` (355 rows × 142 columns), its metastore record (`dialysis_facility_listing_metadata.json`) and CMS's `DF_Data_Dictionary.pdf` (April 2026, produced by the University of Michigan Kidney Epidemiology and Cost Center; pages 34–36 define the data availability codes). Release: modified 2026-06-16, released 2026-07-15.
- Unreadable files: none
- Year representation: no year column; each measure group has its own window column (`five_star_date` 01Jan2021-31Dec2024, `smr_date` 01Jan2021-31Dec2024, `shr_date`/`srr_date`/`strr_date`/`sedr_date`/`sir_date` 01Jan2024-31Dec2024, `ed30_date` 01Jan2023-31Dec2024, `fyswr_date` and `years_modality_switch_based_upon` 01Jan2021-31Dec2023, `claims_date`/`eqrs_date` 01Oct2024-30Sep2025, `hcp_vaccination_data_collection_dates` 01Jul2025-30Sep2025), format `DDMonYYYY-DDMonYYYY`.
- Filename-to-data year offset: no year in filenames
- Detail levels: facility (dialysis facility, keyed by CCN; 355 Georgia facilities, all in ESRD Network 6). `countyparish` gives the county name (91 counties); no FIPS.
- Percentage scale: percentages 0–100; mortality/hospitalization/readmission/transfusion rates per 100 patient-years or per 100 admissions (as CMS defines them); standardized ratios around 1; star rating 1–5.
- Checksums generated: see File Checksums

## Source Provenance

Copied from `_provenance.md`:

| File(s) | Source | URL | Retrieved (UTC) | Method |
|---------|--------|-----|-----------------|--------|
| dialysis_facility_listing_ga_p???.json | Dialysis Facility - Listing by Facility (`23ew-n7w9`), Georgia rows (`state` = GA), datastore query pages of up to 1500 rows in `record_number` order, as served | https://data.cms.gov/provider-data/api/1/datastore/query/23ew-n7w9/0?conditions[0][property]=state&conditions[0][value]=GA&conditions[0][operator]==&sorts[0][property]=record_number&sorts[0][order]=asc&rowIds=true&limit=1500&offset={0,1500,...}&count=true&schema={true on the first page, false after} | 2026-10-24 | scripted fetch, Provider Data Catalog datastore API (Georgia filter) |
| dialysis_facility_listing_metadata.json | Dialysis Facility - Listing by Facility: the dataset's metastore record (release dates, download URL, description), as served | https://data.cms.gov/provider-data/api/1/metastore/schemas/dataset/items/23ew-n7w9 | 2026-10-24 | scripted fetch |
| DF_Data_Dictionary.pdf | CMS data dictionary named by the metastore record (`describedBy`) of `23ew-n7w9` | https://data.cms.gov/provider-data/sites/default/files/data_dictionaries/dialysis/DF_Data_Dictionary.pdf | 2026-10-24 | scripted fetch |

- **Listed on**: https://data.cms.gov/provider-data/dataset/23ew-n7w9
- **Coverage**: Current release: Georgia rows
- **Re-runnable**: existing files are skipped; pass `--force` to re-download.
- **Citation**: Centers for Medicare & Medicaid Services, Provider Data Catalog (Care Compare), data.cms.gov/provider-data.
- `23ew-n7w9` Dialysis Facility - Listing by Facility: modified 2026-06-16, released 2026-07-15; the full national CSV of this release is https://data.cms.gov/provider-data/sites/default/files/resources/c04d84bc5c641284494bee4f20f17f9c_1781625941/DFC_FACILITY.csv
- Each dataset is a current snapshot (CMS replaces it at each refresh); a dataset is skipped when its `_metadata.json` (written last) exists, and `--force` replaces its pages with the then-current release. The page count was checked against the query's `count` and the distinct `record_number`s, and the release date before and after paging.

## File Checksums

Generated: 2026-10-24 (copied from `_provenance.md`, which hashes every data file)

| File | SHA-256 |
|------|---------|
| DF_Data_Dictionary.pdf | 64348a21e3c98b9cb5b915a2243fb3a54b452ca61943c8f9f1eadf7429176fa0 |
| dialysis_facility_listing_ga_p001.json | 252a5230cf9524b8611667c43f745801b314ab9bfd1cedb9d08158b397145bd3 |
| dialysis_facility_listing_metadata.json | c011234ed5418278ac177cbe6279480d17e8c465ce1789cfb779a86f0e1abec5 |

## Summary

Dialysis Facility Compare for Georgia's 355 Medicare-certified dialysis facilities, one wide row per facility: the quality-of-care star rating; standardized outcome measures (mortality SMR, hospitalization SHR, readmission SRR, transfusion STrR, ED visits SEDR, ED visits within 30 days of discharge ED30, transplant waitlisting FYSWR and PPPW, home-dialysis modality switch SMoSR, bloodstream infection SIR) each with facility rate, 95% limits, category text, patient count and data availability code; process/lab measures (fistula use, long-term catheter use, Kt/V adequacy for adult/pediatric HD/PD, hemoglobin, hypercalcemia, serum phosphorus bands, pediatric nPCR, staff COVID-19 vaccination); and facility attributes (chain, profit status, stations, services offered, late shift).

JSON shape: `{"results": [...], "count": 355, "schema": {...}, "query": {...}}`; every value is a string.

## Measure-Family Assessment

- **Families found**: 3 (plus facility attributes)
- **Verdict**: SPLIT REQUIRED (recommended); `dialysis_facility_quality` should hold the standardized outcome family or a long table of process measures, not both.

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | Overall star rating | five_star (+ five_star_data_availability_code) | five_star (rating 1–5) | `dialysis_facility_star_ratings` (or facility-dimension attribute) |
| 2 | Risk-standardized patient outcomes (deaths, hospitalizations, readmissions, transfusions, ED visits, waitlisting, modality switch, infections) | {measure}_rate_facility / standardized ratio, _upper/_lower confidence limits, number_of_patients_included…, category text, availability code — for SMR, SHR, SRR, STrR, FYSWR, PPPW, SEDR, ED30, SMoSR, SIR | standardized ratio or facility rate per measure (long form, `measure` categorical; units differ — ratio vs. percent vs. rate — so the key metric may need to be the category/ratio pair per measure) | `dialysis_facility_outcomes` |
| 3 | Clinical process and lab shares over patient-months (fistula, catheter, Kt/V, hemoglobin, calcium, phosphorus, nPCR) and staff vaccination | percent columns with their patient and patient-month counts and availability codes | percent (proportion ÷100), long form | `dialysis_facility_quality` |

## Eras

### Era 1: current release (2026-07-15), 355 rows × 142 columns

| Column(s) | Description |
|--------|-------------|
| record_number | Datastore row number (API) |
| cms_certification_number_ccn | CCN, 6 digits ("112314"–"852613") |
| network | ESRD Network ("6" for all Georgia rows) |
| facility_name, address_line_1, address_line_2, citytown, state, zip_code, countyparish, telephone_number | Name and address; county name in title case |
| profit_or_nonprofit, chain_owned, chain_organization | Ownership |
| late_shift, of_dialysis_stations, offers_incenter_hemodialysis, offers_peritoneal_dialysis, offers_home_hemodialysis_training, certification_date (YYYY-MM-DD) | Services and capacity |
| five_star_date, five_star, five_star_data_availability_code | Star rating window, rating, availability code |
| claims_date, eqrs_date | Data windows for claims and EQRS-based measures |
| {smr,shr,srr,strr,fyswr,sedr,ed30,sir}_date; years_modality_switch_based_upon | Window per standardized measure |
| patient_survival_*, mortality_rate_facility (+ _upper_confidence_limit_975, _lower_confidence_limit_25), number_of_patients_included_in_survival_summary | SMR family; same pattern for hospitalization (SHR), hospital readmission (SRR), transfusion (STrR), first-year waitlist (FYSWR), prevalent waitlist (PPPW), ED visits (SEDR), ED within 30 days (ED30), modality switch (SMoSR), infection (SIR) |
| fistula_*, long_term_catheter_*, *_ktv_*, hgb*, hypercalcemia_*, serum_phosphorus_* (5 bands), npcr_* | Process and lab measures: availability code, patients, patient-months, percent |
| hcp_vaccination_data_collection_dates, hcp_vaccination_data_availability_code, healthcare_worker_covid19_vaccination_adherence_percentage | Staff COVID-19 vaccination |

#### Sample Data

```
ccn=112545 | facility_name=DaVita Elberton Dialysis Center | countyparish=Elbert | chain_organization=DaVita | of_dialysis_stations=18 | five_star=4.0 | five_star_data_availability_code=001 | mortality_rate_facility=19.9 | patient_survival_category_text=As Expected | standard_infection_ratio=0.0 | percentage_of_adult_patients_with_long_term_catheter_in_use=22.0
ccn=112581 | facility_name=DaVita Cobb Dialysis | countyparish=Cobb | chain_organization=DaVita | of_dialysis_stations=25 | five_star=3.0 | mortality_rate_facility=17.2 | patient_survival_category_text=As Expected | standard_infection_ratio=0.0 | ..._long_term_catheter_in_use=19.0
ccn=112574 | facility_name=DCI FORT OGLETHORPE | countyparish=Catoosa | chain_organization=Dialysis Clinic, Inc. | of_dialysis_stations=17 | five_star=3.0 | mortality_rate_facility=20.5 | standard_infection_ratio=1.01 | ..._long_term_catheter_in_use=16.0
```

#### Statistics (selected)

| Column | n (non-empty) | Min | Max |
|--------|---|-----|-----|
| five_star | 328 | 1 | 5 |
| of_dialysis_stations | 355 | 0 | 43 |
| mortality_rate_facility | 347 | 4.2 | 54.0 |
| hospitalization_rate_facility | 347 | 69.6 | 352.4 |
| readmission_rate_facility | 340 | 6.6 | 48.2 |
| transfusion_rate_facility | 188 | 0.0 | 116.8 |
| first_year_standardized_kidney_transplant_waitlist_ratio | 218 | 0.0 | 3.01 |
| percentage_of_prevalent_patients_waitlisted_… | 350 | 0.0 | 41.7 |
| standardized_ed_visits_ratio_facility | 323 | 0.17 | 3.27 |
| standardized_ed_visits_within_30_days_… | 325 | 0.0 | 4.33 |
| smosr_standardized_modality_switch_ratio_facility | 308 | 0.0 | 4.49 |
| standard_infection_ratio | 288 | 0.0 | 1.97 |
| fistula_rate_facility | 330 | 1.4 | 82.8 |
| percentage_of_adult_patients_with_long_term_catheter_in_use | 330 | 1 | 92 |
| percent_of_adult_hd_patients_with_ktv__12 | 195 | 3 | 100 |
| healthcare_worker_covid19_vaccination_adherence_percentage | 194 | 0 | 100 |

#### Null Counts

No JSON nulls; missing values are empty strings. Empty counts: five_star 27; address_line_2 280; mortality (3 cols) 8; hospitalization 8; readmission 15; transfusion 167; FYSWR 137; PPPW 5; SEDR 32; ED30 30; SMoSR 47; SIR 67 (its lower limit 183); fistula 25; staff vaccination 161; adult HD Kt/V percent 160, patient-months 26; adult PD Kt/V percent 282, patient-months 167; pediatric HD/PD Kt/V 351–354; hemoglobin 133; hypercalcemia and phosphorus 142; catheter percent 25, patient-months 13; nPCR 350–354.

#### Categorical Columns

| Column | Distinct Values (count) |
|--------|----------------|
| state | GA (355) |
| network | 6 (355) |
| profit_or_nonprofit | Profit (331), Non-profit (24) |
| chain_owned | Yes (331), No (24) |
| chain_organization | DaVita (139), Fresenius Medical Care (105), US Renal Care, Inc. (28), Independent (24), American Renal Associates (20), Other (19), Dialysis Clinic, Inc. (18), Satellite Healthcare (2) |
| late_shift | No (337), Yes (18) |
| offers_incenter_hemodialysis | Yes (323), No (32) |
| offers_peritoneal_dialysis | Yes (209), No (146) |
| offers_home_hemodialysis_training | No (231), Yes (124) |
| patient_survival_category_text | As Expected (326), Worse than Expected (21), Not Available (8) |
| patient_hospitalization_category_text | As Expected (331), Worse than Expected (15), Not Available (8), Better than Expected (1) |
| patient_hospital_readmission_category | As Expected (323), Not Available (15), Worse than Expected (11), Better than Expected (6) |
| patient_transfusion_category_text | As Expected (180), Not Available (167), Worse than Expected (8) |
| fyswr_category_text | As Expected (208), Not Available (137), Worse than Expected (5), Better than Expected (5) |
| pppw_category_text | As Expected (338), Worse than Expected (9), Not Available (5), Better than Expected (3) |
| sedr_category_text | As Expected (295), Not Available (32), Worse than Expected (27), Better than Expected (1) |
| ed30_category_text | As Expected (311), Not Available (30), Better than Expected (8), Worse than Expected (6) |
| smosr_classification_category_facility | As Expected (278), Not Available (47), Better than Expected (20), Worse than Expected (10) |
| patient_infection_category_text | As Expected (156), Better than Expected (129), Not Available (67), Worse than Expected (3) |
| fistula_category_text | As Expected (317), Not Available (25), Worse than Expected (11), Better than Expected (2) |
| *_date window columns | one value each (listed under Overview) |
| all 27 *_data_availability_code columns (pooled) | "001" (5,357), "280" (973), "199" (698), "259" (615), "201" (326), "257" (79), "258" (75), "260" (24), "256" (18) |

Availability codes (dictionary p. 34–35): 001 data available; 199 not enough patients; 201 not reported; 255 Medicare found the percentage inaccurate; 256 no hemodialysis offered; 257 no peritoneal dialysis offered; 258 not open long enough; 259 no pediatric dialysis; 260 not enough data for a star rating; 261 a star-rating input inaccurate; 270 suppressed (natural disaster); 280 not available for factors outside the provider's control; 101–103 ICH CAHPS survey codes.

#### Suppression Markers

| Column | Non-Numeric Values |
|--------|-------------------|
| every metric column | empty string "" when not reported (the matching `*_data_availability_code` says why); no other markers |

## ETL Considerations

- Empty string → NULL; the reason is the measure's `*_data_availability_code` (keep as a categorical or `null_meaning`). Codes are zero-padded strings ("001"): keep as strings.
- Measure windows differ per measure (and are not calendar years); a facility table needs a per-measure reporting period, and the star rating covers four years.
- County is a name (title case); get FIPS via CCN → POS (ESRD facilities are in the QIES POS file) or a county-name crosswalk.
- Datastore column names are DKAN-truncated with hash suffixes (`…_ecca`, `…_6307`, `…_f8e3`); map via the page-1 `schema` descriptions.
- Snapshot only: history in the Care Compare dialysis archives (not pulled). The doc's ESRD QIP datasets (payment-year files) and ICH CAHPS (`59mq-zhts`) were not pulled.
- Facility grain needs the deferred `health_facilities` dimension (docs D1).

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| record_number, state, network | not_in_gold | — | API row id / constants |
| cms_certification_number_ccn | fact_key | ccn | FK to `health_facilities` |
| facility_name, address_*, citytown, zip_code, countyparish, telephone_number, profit_or_nonprofit, chain_owned, chain_organization, late_shift, of_dialysis_stations, offers_*, certification_date | dimension_attribute | — | facility dimension |
| five_star | fact_metric | star_rating | rating 1–5 (family 1) |
| standardized measure rate/ratio + limits | fact_metric | standardized_ratio / rate, _lower, _upper | family 2, long form by `measure` |
| number_of_patients_included_*, number_of_hospitalizations_* | fact_metric | num_patients / num_hospitalizations | counts |
| *_category_text, smosr_classification_category_facility | fact_categorical | comparison_category | Better / As / Worse than Expected |
| process/lab percentages | fact_metric | pct_patients | family 3, proportion ÷100 |
| number_of_patients_* / number_of_patientmonths_* | fact_metric | num_patients / num_patient_months | counts (denominators) |
| *_data_availability_code | fact_categorical | availability_code / null_meaning | codes above |
| *_date window columns | fact_categorical | reporting_period | per measure |

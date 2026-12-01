# nursing_home_compare — Bronze Data Structure

## Overview

- Topic: nursing_home_compare — **shared bronze** (D5 in `docs/health-data-sources.md`; feeds `nursing_home_star_ratings`, `nursing_home_deficiencies`, `nursing_home_penalties`, and quality-measure / ownership topics if wanted; `nursing_home_staffing` reads PBJ from its own directory)
- Source: cms (CMS Provider Data Catalog / Care Compare, "Nursing homes including rehab services")
- Files (21: 15 pages, 5 metadata records, 1 PDF): Georgia query pages of five datasets — `provider_information_ga_p001.json` (`4pq5-n9py`, 356 rows), `health_deficiencies_ga_p001…p004.json` (`r5ix-sfxw`, 5,985 rows), `penalties_ga_p001.json` (`g6vv-u9sr`, 255 rows), `mds_quality_measures_ga_p001…p005.json` (`djen-97ju`, 6,052 rows), `ownership_ga_p001…p004.json` (`y2hd-n93e`, 5,385 rows) — each with its metastore record (`{slug}_metadata.json`), plus CMS's `NH_Data_Dictionary.pdf` (updated September 2026; Table 15 = footnote codes, Table 16 = column changes by month). Release: all five modified 2026-09-30, released 2026-10-08 (CMS files `NH_*_Sep2026*.csv`); `processing_date` 2026-09-01 on every row.
- Unreadable files: none
- Year representation: no year column. Event dates are ISO strings: `survey_date` 2018-09-27 – 2026-07-30 and `correction_date` 2018-10-12 – 2026-09-12 (deficiencies, three inspection cycles); `penalty_date` 2023-09-17 – 2026-06-07 (penalties, last three years); MDS measures carry `measure_period` ("2025Q2-2026Q1" for 15 measures, "2024Q3-2025Q2" for the two flu-vaccine measures) and quarterly scores `q1`…`q4`; ownership `association_date` "since MM/DD/YYYY".
- Filename-to-data year offset: no year in filenames
- Detail levels: facility (nursing home, keyed by CCN; 356 Georgia facilities). Provider information carries `provider_ssa_county_code` (3-digit SSA county code, not FIPS) and `countyparish` (county name), plus latitude/longitude.
- Percentage scale: MDS scores 0–100; ratings 1–5; staffing in hours per resident per day; turnover 0–100.
- Checksums generated: see File Checksums

## Source Provenance

Copied from `_provenance.md`:

| File(s) | Source | URL | Retrieved (UTC) | Method |
|---------|--------|-----|-----------------|--------|
| provider_information_ga_p???.json | Provider Information (`4pq5-n9py`), Georgia rows (`state` = GA), datastore query pages of up to 1500 rows in `record_number` order, as served | https://data.cms.gov/provider-data/api/1/datastore/query/4pq5-n9py/0?conditions[0][property]=state&conditions[0][value]=GA&conditions[0][operator]==&sorts[0][property]=record_number&sorts[0][order]=asc&rowIds=true&limit=1500&offset={0,1500,...}&count=true&schema={true on the first page, false after} | 2026-10-24 | scripted fetch, Provider Data Catalog datastore API (Georgia filter) |
| provider_information_metadata.json | Provider Information: the dataset's metastore record (release dates, download URL, description), as served | https://data.cms.gov/provider-data/api/1/metastore/schemas/dataset/items/4pq5-n9py | 2026-10-24 | scripted fetch |
| health_deficiencies_ga_p???.json | Health Deficiencies (`r5ix-sfxw`), Georgia rows (`state` = GA), datastore query pages of up to 1500 rows in `record_number` order, as served | https://data.cms.gov/provider-data/api/1/datastore/query/r5ix-sfxw/0?conditions[0][property]=state&conditions[0][value]=GA&conditions[0][operator]==&sorts[0][property]=record_number&sorts[0][order]=asc&rowIds=true&limit=1500&offset={0,1500,...}&count=true&schema={true on the first page, false after} | 2026-10-24 | scripted fetch, Provider Data Catalog datastore API (Georgia filter) |
| health_deficiencies_metadata.json | Health Deficiencies: the dataset's metastore record (release dates, download URL, description), as served | https://data.cms.gov/provider-data/api/1/metastore/schemas/dataset/items/r5ix-sfxw | 2026-10-24 | scripted fetch |
| penalties_ga_p???.json | Penalties (`g6vv-u9sr`), Georgia rows (`state` = GA), datastore query pages of up to 1500 rows in `record_number` order, as served | https://data.cms.gov/provider-data/api/1/datastore/query/g6vv-u9sr/0?conditions[0][property]=state&conditions[0][value]=GA&conditions[0][operator]==&sorts[0][property]=record_number&sorts[0][order]=asc&rowIds=true&limit=1500&offset={0,1500,...}&count=true&schema={true on the first page, false after} | 2026-10-24 | scripted fetch, Provider Data Catalog datastore API (Georgia filter) |
| penalties_metadata.json | Penalties: the dataset's metastore record (release dates, download URL, description), as served | https://data.cms.gov/provider-data/api/1/metastore/schemas/dataset/items/g6vv-u9sr | 2026-10-24 | scripted fetch |
| mds_quality_measures_ga_p???.json | MDS Quality Measures (`djen-97ju`), Georgia rows (`state` = GA), datastore query pages of up to 1500 rows in `record_number` order, as served | https://data.cms.gov/provider-data/api/1/datastore/query/djen-97ju/0?conditions[0][property]=state&conditions[0][value]=GA&conditions[0][operator]==&sorts[0][property]=record_number&sorts[0][order]=asc&rowIds=true&limit=1500&offset={0,1500,...}&count=true&schema={true on the first page, false after} | 2026-10-24 | scripted fetch, Provider Data Catalog datastore API (Georgia filter) |
| mds_quality_measures_metadata.json | MDS Quality Measures: the dataset's metastore record (release dates, download URL, description), as served | https://data.cms.gov/provider-data/api/1/metastore/schemas/dataset/items/djen-97ju | 2026-10-24 | scripted fetch |
| ownership_ga_p???.json | Ownership (`y2hd-n93e`), Georgia rows (`state` = GA), datastore query pages of up to 1500 rows in `record_number` order, as served | https://data.cms.gov/provider-data/api/1/datastore/query/y2hd-n93e/0?conditions[0][property]=state&conditions[0][value]=GA&conditions[0][operator]==&sorts[0][property]=record_number&sorts[0][order]=asc&rowIds=true&limit=1500&offset={0,1500,...}&count=true&schema={true on the first page, false after} | 2026-10-24 | scripted fetch, Provider Data Catalog datastore API (Georgia filter) |
| ownership_metadata.json | Ownership: the dataset's metastore record (release dates, download URL, description), as served | https://data.cms.gov/provider-data/api/1/metastore/schemas/dataset/items/y2hd-n93e | 2026-10-24 | scripted fetch |
| NH_Data_Dictionary.pdf | CMS data dictionary named by the metastore record (`describedBy`) of `4pq5-n9py`, `r5ix-sfxw`, `g6vv-u9sr`, `djen-97ju`, `y2hd-n93e` | https://data.cms.gov/provider-data/sites/default/files/data_dictionaries/nursing_home/NH_Data_Dictionary.pdf | 2026-10-24 | scripted fetch |

- **Listed on**: https://data.cms.gov/provider-data/dataset/4pq5-n9py ; https://data.cms.gov/provider-data/dataset/r5ix-sfxw ; https://data.cms.gov/provider-data/dataset/g6vv-u9sr ; https://data.cms.gov/provider-data/dataset/djen-97ju ; https://data.cms.gov/provider-data/dataset/y2hd-n93e
- **Coverage**: Current release: Georgia nursing home rows of five datasets
- **Re-runnable**: existing files are skipped; pass `--force` to re-download.
- **Citation**: Centers for Medicare & Medicaid Services, Provider Data Catalog (Care Compare), data.cms.gov/provider-data.
- `4pq5-n9py` Provider Information: modified 2026-09-30, released 2026-10-08; the full national CSV of this release is https://data.cms.gov/provider-data/sites/default/files/resources/4b708f7ece9ed1ef3060686c5546ddf1_1790792149/NH_ProviderInfo_Sep2026_3.csv
- `r5ix-sfxw` Health Deficiencies: modified 2026-09-30, released 2026-10-08; the full national CSV of this release is https://data.cms.gov/provider-data/sites/default/files/resources/e7cd6855ef21902a6803f11dfa287fad_1790792147/NH_HealthCitations_Sep2026_2.csv
- `g6vv-u9sr` Penalties: modified 2026-09-30, released 2026-10-08; the full national CSV of this release is https://data.cms.gov/provider-data/sites/default/files/resources/c57d1c607447eab2d6e4073c953c9359_1790792149/NH_Penalties_Sep2026_2.csv
- `djen-97ju` MDS Quality Measures: modified 2026-09-30, released 2026-10-08; the full national CSV of this release is https://data.cms.gov/provider-data/sites/default/files/resources/17c511a56ed65615a426962d13e13070_1790792147/NH_QualityMsr_MDS_Sep2026_2.csv
- `y2hd-n93e` Ownership: modified 2026-09-30, released 2026-10-08; the full national CSV of this release is https://data.cms.gov/provider-data/sites/default/files/resources/7ed9b3e04f5da2fabf1b0ec13f423734_1790792148/NH_Ownership_Sep2026_2.csv
- Each dataset is a current snapshot (CMS replaces it at each refresh); a dataset is skipped when its `_metadata.json` (written last) exists, and `--force` replaces its pages with the then-current release. The page count was checked against the query's `count` and the distinct `record_number`s, and the release date before and after paging.

## File Checksums

Generated: 2026-10-24 (copied from `_provenance.md`, which hashes every data file)

| File | SHA-256 |
|------|---------|
| NH_Data_Dictionary.pdf | 61d11a619a2968b35bb5869be2286a560f1a163197bcf7003116ca9cd4ce9711 |
| health_deficiencies_ga_p001.json | dfcb5574aa32ef305ee66c861e5688a0baf720eb9bcc492f3d12cf6ca138b1d7 |
| health_deficiencies_ga_p002.json | 0d44b3864a72f894b9033ec4919d9da35089add9a7ac7751db48e8213062c68e |
| health_deficiencies_ga_p003.json | 090255bf58a78bcf39914fe5455dca961b34fb47884b7e642c7dce3117915dcb |
| health_deficiencies_ga_p004.json | 3b674b7e5c3f1b37829980b8b8557a64a649011b1759a771540bbe9ccdfa72e1 |
| health_deficiencies_metadata.json | 1ad7edb21143b18812777386a7640a517953e144d6a311e5a6d21f0efb96d4de |
| mds_quality_measures_ga_p001.json | 8d8fc93b5ff24cabce091720dc0e9cd3c596fcd67cdf023251b06ea19e53b99d |
| mds_quality_measures_ga_p002.json | 7b43725b15b8e5f45a342e2b4dea8aee1584cf53855d05cdbed1c8823fc1fa13 |
| mds_quality_measures_ga_p003.json | c34856bbcc7d8b4da84bae79ad2f46cec9f80d612149e115a59fa04ee2557d3c |
| mds_quality_measures_ga_p004.json | 38014e9b5deec3697cedb6fc3e43858e21bd679cf990c9ed57d1924c06187c39 |
| mds_quality_measures_ga_p005.json | f3e68659873ae19d55bbe849b12006756891d452f26a2f8c64d610b8ed8bf967 |
| mds_quality_measures_metadata.json | 376dbb3d8fbc2604f1a1548093a0fb1e01f227180a0a6a0aa4ff15133ee41d91 |
| ownership_ga_p001.json | 33c15686146d3c9f4f12d6be2c7dabcddc2904047f5572f9c02d91eaa6e8689e |
| ownership_ga_p002.json | 7be416fe64917e9fd4d48a197f8125e2d401f23f1060d92d5dadabdc3ba639fb |
| ownership_ga_p003.json | 05c82cedd0f8aa5b0b20db5abb3040d66dc3bdb2b531f190eb85af17083ff48a |
| ownership_ga_p004.json | 579bc81913dd0ea06723f28c55e4d5fbabfd56387b259cd4365a7f7570e62dc2 |
| ownership_metadata.json | 06763481c7cda6092ebcd979cbcb94430fcd391dceb850c70aaf2eb543f127b7 |
| penalties_ga_p001.json | 74f45236a3369a61bc7828f9f72c84b0b9bfc7a712d85bca0e63837a394c3097 |
| penalties_metadata.json | d08c28bd4c6eb5440551f8b805ba70b1c0c46595d05b72df698ef1a6312c3501 |
| provider_information_ga_p001.json | 17bbaa8e3ec072b33d8ee41c1afe803a493adccbf1d43eaf2beb058ef430b0c4 |
| provider_information_metadata.json | b67d8906c99ca05e61e18e5dde422f7cdb536712161577d2d6b6f56f80a9d5b5 |

## Summary

Nursing Home Care Compare for Georgia: the five-star ratings (overall, health inspection, quality measures overall/long-stay/short-stay, staffing) with staffing hours per resident day (reported, case-mix, adjusted), turnover, inspection scores by rating cycle, fines and payment-denial counts and amounts (Provider Information); every health-inspection citation over three inspection cycles with tag, category, scope/severity and correction status (Health Deficiencies); each fine and payment denial in the last three years (Penalties); 17 MDS quality measures by quarter and four-quarter average (MDS Quality Measures); and every owner, officer and managing employee (Ownership).

JSON shape per page: `{"results": [...], "count": N, "schema": {...} (page 1 only), "query": {...}}`; every value is a string; missing values are empty strings.

## Measure-Family Assessment

- **Families found**: 5 (one per dataset, plus attributes)
- **Verdict**: SPLIT REQUIRED — each dataset feeds its own topic; Provider Information itself holds two families.

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | CMS five-star ratings | overall_rating, health_inspection_rating, qm_rating, longstay_qm_rating, shortstay_qm_rating, staffing_rating (+ footnotes) | overall_rating (rating 1–5) | `nursing_home_star_ratings` |
| 2 | Nurse staffing level and turnover (PBJ-derived summary) | reported_/casemix_/adjusted_*_staffing_hours_per_resident_per_day, weekend hours, total_nursing_staff_turnover, registered_nurse_turnover, number_of_administrators_who_have_left…, nursing_casemix_index(_ratio) | — | covered better by `nursing_home_staffing` (PBJ daily); keep here only as attributes |
| 3 | Health-inspection citations (deficiencies) | one row per citation: scope_severity_code, deficiency_category, tag; provider-level counts/scores (rating_cycle_* , total_weighted_health_survey_score) | count of citations by facility × survey × category/severity | `nursing_home_deficiencies` |
| 4 | Enforcement penalties | penalties rows: fine_amount, payment_denial_length_in_days; provider-level number_of_fines, total_amount_of_fines_in_dollars, number_of_payment_denials, total_number_of_penalties | fine_amount (currency) / count of penalties | `nursing_home_penalties` |
| 5 | MDS resident quality measures | q1…q4_measure_score, four_quarter_average_score (+ footnotes) by measure_code | four_quarter_average_score (proportion ÷100) | `nursing_home_quality_measures` (not in the doc's list; add if wanted) |

Ownership is a facility–owner relationship table (no metric): a dimension-style source, not a fact topic. Each proposed topic runs its own pipeline against this shared directory.

## Eras

All five datasets are one current release (2026-10-08). Column changes over time are listed in dictionary Table 16 (e.g. July 2025 chain columns added, rating cycle 3 columns dropped; February 2026 two complaint columns deleted; September 2026 `survey_footnote` and `high_performing_icon` added).

### Provider Information (`provider_information_ga_p001.json`), 356 rows × 102 columns

| Column(s) | Description |
|--------|-------------|
| record_number | Datastore row number (API) |
| cms_certification_number_ccn | CCN, 6 characters ("115002"–"115778"; two Medicaid-only facilities "11A186", "11A200") |
| provider_name, provider_address, citytown, state, zip_code, telephone_number, location, latitude, longitude, geocoding_footnote | Name, address, coordinates (footnote 22 = geocoded by ZIP) |
| provider_ssa_county_code, countyparish, urban | SSA county code (3 digits, "000"–"980"), county name (143 distinct, e.g. "De Kalb"), urban Y/N |
| ownership_type, legal_business_name, chain_name, chain_id, number_of_facilities_in_chain, chain_average_* (4) | Ownership and chain |
| number_of_certified_beds, average_number_of_residents_per_day (+ footnote), provider_type, provider_resides_in_hospital, date_first_approved_to_provide_medicare_and_medicaid_services, continuing_care_retirement_community, special_focus_status, abuse_icon, high_performing_icon, most_recent_health_inspection_more_than_2_years_ago, provider_changed_ownership_in_last_12_months, with_a_resident_and_family_council, automatic_sprinkler_systems_in_all_required_areas | Facility attributes |
| overall_rating … staffing_rating (6) + footnotes | Star ratings 1–5 |
| reported_*/casemix_*/adjusted_* staffing hours per resident per day (nurse aide, LPN, RN, licensed, total, weekend, PT), nursing_casemix_index, nursing_casemix_index_ratio, reported_staffing_footnote, physical_therapist_staffing_footnote | Staffing |
| total_nursing_staff_turnover, registered_nurse_turnover, number_of_administrators_who_have_left_the_nursing_home (+ footnotes) | Turnover |
| rating_cycle_1_* , rating_cycle_2_standard_health_survey_date, rating_cycle_2_number_of_standard_health_deficiencies, rating_cycle_23_* , total_weighted_health_survey_score, number_of_citations_from_infection_control_inspections | Inspection results by cycle |
| number_of_fines, total_amount_of_fines_in_dollars, number_of_payment_denials, total_number_of_penalties | Penalty totals |
| processing_date | CMS processing date (2026-09-01) |

Sample:

```
ccn=115705 | provider_name=OAKS - BETHANY SKILLED NURSING, THE | provider_ssa_county_code=901 | countyparish=Toombs | ownership_type=For profit - Corporation | number_of_certified_beds=168 | overall_rating=3 | staffing_rating=2 | reported_total_nurse_staffing_hours_per_resident_per_day=3.48885 | total_amount_of_fines_in_dollars=0.00 | latitude=32.2105 | longitude=-82.377
ccn=115447 | provider_name=HERITAGE INN OF BARNESVILLE HEALTH AND REHAB | provider_ssa_county_code=651 | countyparish=Lamar | ownership_type=Non profit - Other | number_of_certified_beds=117 | overall_rating=3 | staffing_rating=1 | reported_total_nurse_staffing_hours_per_resident_per_day=2.94060 | total_amount_of_fines_in_dollars=0.00
```

Statistics (selected): certified beds 15–388; residents per day 6.5–303.7; ratings 1–5; reported total nurse HPRD 0.458–10.544; RN HPRD 0.074–2.922; total nursing turnover 16.7–100; fines $0–$282,268; number of fines 0–7; latitude 30.73–34.97, longitude −85.56 – −80.84.

Null counts (empty strings): chain_* 108; special_focus_status 344; shortstay_qm_rating 76; registered_nurse_turnover 39; administrators left 32; total_nursing_staff_turnover 17; staffing hours/case-mix columns 11 each; qm_rating 5, longstay_qm_rating 9, staffing_rating 3, overall/health inspection 2; certified beds 1; residents per day 2; number_of_citations_from_infection_control_inspections 301; footnote columns mostly empty (rating_cycle_1/2 survey footnotes empty on all 356).

Categorical columns:

| Column | Distinct Values (count) |
|--------|----------------|
| ownership_type | For profit - Limited Liability company (141), For profit - Corporation (89), Non profit - Other (50), Non profit - Corporation (41), For profit - Individual (13), Government - Hospital district (6), For profit - Partnership (5), Government - County (4), Government - City/county (2), Non profit - Church related (2), Government - State (2), Government - City (1) |
| urban | Y (226), N (130) |
| provider_type | Medicare and Medicaid (344), Medicare (10), Medicaid (2) |
| provider_resides_in_hospital | N (328), Y (28) |
| continuing_care_retirement_community | N (342), Y (14) |
| special_focus_status | "" (344), SFF Candidate (10), SFF (2) |
| abuse_icon | N (334), Y (22) |
| high_performing_icon | N (331), Y (25) |
| most_recent_health_inspection_more_than_2_years_ago | N (351), Y (5) |
| provider_changed_ownership_in_last_12_months | N (355), Y (1) |
| with_a_resident_and_family_council | Resident (304), Both (37), None (15) |
| automatic_sprinkler_systems_in_all_required_areas | Yes (356) |
| chain_name (28 + empty) | "" (108), PRUITTHEALTH (60), ETHICA HEALTH (50), JOURNEY HEALTHCARE (22), EMPIRE CARE CENTERS (21), HARBORVIEW HEALTH SYSTEMS (12), WELLINGTON HEALTH CARE SERVICES (10), BEACON HEALTH MANAGEMENT (10), RELIABLE HEALTH CARE MANAGEMENT (6), CROSSROADS MEDICAL MANAGEMENT (6), MAGNOLIA MANOR SENIOR LIVING (5), MICHAEL FEIST (5), C. ROSS MANAGEMENT (5), CYPRESS SKILLED NURSING (5), ELEVATION HEALTHCARE (4), BRIGHTON HEALTHCARE (4), THE ROSENBERG FAMILY (3), LIFE CARE CENTERS OF AMERICA (3), and 10 more with 1–2 |
| staffing_rating_footnote | "" (336), 24 (8), 25 (5), 23 (4), 18 (2), 2 (1) |
| qm_rating_footnote | "" (347), 20 (5), 18 (2), 2 (2) |
| reported_staffing_footnote | "" (345), 25 (5), 23 (4), 6 (2) |
| physical_therapist_staffing_footnote | "" (345), 6 (7), 23 (4) |
| overall/health_inspection_rating_footnote | "" (354), 18 (2) |
| turnover footnotes | 26, 27 |
| average_number_of_residents_per_day_footnote | "" (354), 10 (2) |
| geocoding_footnote | "" (324), 22 (32) |

### Health Deficiencies (`health_deficiencies_ga_p001…p004.json`), 5,985 rows × 24 columns

Columns: record_number; ccn; provider_name, provider_address, citytown, state, zip_code, location; survey_date (YYYY-MM-DD); survey_footnote (empty on all rows); survey_type ("Health" only); deficiency_prefix ("F" only); deficiency_category; deficiency_tag_number (4-character zero-padded tag, "0550"–"0949", 159 distinct); deficiency_description (159); scope_severity_code (A–L grid letter); deficiency_corrected; correction_date (empty on 11); inspection_cycle (1–3); standard_deficiency, complaint_deficiency, infection_control_inspection_deficiency, citation_under_idr, citation_under_iidr (Y/N); processing_date. 352 facilities have at least one citation.

Sample:

```
ccn=115508 | survey_date=2023-12-05 | deficiency_category=Infection Control Deficiencies | deficiency_tag_number=0880 | scope_severity_code=K | deficiency_corrected=Deficient, Provider has date of correction | correction_date=2024-01-10 | inspection_cycle=3 | standard_deficiency=Y | complaint_deficiency=Y
ccn=115717 | survey_date=2026-04-30 | deficiency_category=Quality of Life and Care Deficiencies | deficiency_tag_number=0690 | scope_severity_code=D | correction_date=2026-06-13 | inspection_cycle=1 | standard_deficiency=Y | complaint_deficiency=N
```

| Column | Distinct Values (count) |
|--------|----------------|
| deficiency_category | Quality of Life and Care (1,372), Resident Rights (1,036), Resident Assessment and Care Planning (986), Nutrition and Dietary (602), Infection Control (596), Pharmacy Service (515), Freedom from Abuse, Neglect, and Exploitation (455), Administration (176), Environmental (140), Nursing and Physician Services (107) — each "… Deficiencies" |
| scope_severity_code | D (4,030), F (816), E (717), G (166), J (155), K (41), C (32), L (19), B (8), H (1) |
| deficiency_corrected | Deficient, Provider has date of correction (5,920); Deficient, Provider has plan of correction (32); Past Non-Compliance (27); Deficient, Provider has no plan of correction (6) |
| inspection_cycle | 1, 2, 3 |
| standard_deficiency | Y (5,154), N (831) |
| complaint_deficiency | N (3,414), Y (2,571) |
| infection_control_inspection_deficiency | N (5,827), Y (158) |
| citation_under_idr / citation_under_iidr | N (5,985) |
| survey_type | Health (5,985) |
| deficiency_prefix | F (5,985) |

### Penalties (`penalties_ga_p001.json`), 255 rows × 14 columns

Columns: record_number; ccn (127 facilities); provider_name, provider_address, citytown, state, zip_code, location; penalty_date; penalty_type; fine_id; fine_amount (whole dollars); payment_denial_start_date; payment_denial_length_in_days; processing_date.

```
ccn=115730 | penalty_date=2026-06-07 | penalty_type=Payment Denial | fine_id= | fine_amount= | payment_denial_start_date=2026-06-11 | payment_denial_length_in_days=26
ccn=115684 | penalty_date=2024-03-14 | penalty_type=Fine | fine_id=36989 | fine_amount=4072
```

`penalty_type`: Fine (210), Payment Denial (45). Empty: fine_id/fine_amount on the 45 denials; denial columns on the 210 fines. fine_amount $1,748 – $267,426; denial length 1–74 days.

### MDS Quality Measures (`mds_quality_measures_ga_p001…p005.json`), 6,052 rows × 23 columns

Columns: record_number; ccn; provider_name, provider_address, citytown, state, zip_code, location; measure_code (3 digits); measure_description; resident_type; q1_measure_score … q4_measure_score and footnotes; four_quarter_average_score and footnote; used_in_quality_measure_five_star_rating (Y/N); measure_period; processing_date. 356 facilities × 17 measures.

```
ccn=115701 | measure_code=407 | resident_type=Long Stay | q1_measure_score=4.819277 | q4_measure_score=6.024096 | four_quarter_average_score=5.828221 | used_in_quality_measure_five_star_rating=Y | measure_period=2025Q2-2026Q1
ccn=115621 | measure_code=415 | resident_type=Long Stay | q1_measure_score=95.238095 | q4_measure_score=100.000000 | four_quarter_average_score=97.435897 | used_in_quality_measure_five_star_rating=N
```

Measure codes (356 rows each): 401 help with daily activities increased; 404 lose too much weight; 406 catheter left in bladder; 407 urinary tract infection; 408 depressive symptoms; 409 physically restrained; 410 falls with major injury; 415 pneumococcal vaccine (long stay); 430 pneumococcal vaccine (short stay); 434 newly received antipsychotic (short stay); 451 ability to walk worsened; 452 antianxiety or hypnotic medication; 454 seasonal flu vaccine (long stay; 2024Q3-2025Q2); 472 seasonal flu vaccine (short stay; 2024Q3-2025Q2); 479 pressure ulcers; 480 new or worsened incontinence; 481 antipsychotic medication (long stay). `resident_type`: Long Stay (4,984), Short Stay (1,068). `used_in_quality_measure_five_star_rating`: N (3,204), Y (2,848). Empty scores: q1 1,243, q2 1,235, q3 1,230, q4 1,218, four-quarter 187. Footnote codes (all score footnote columns pooled): "" (25,147), 28 (2,848, annual measure — no quarters), 9 (2,161, too few residents), 10 (79, missing), 21 (25, not validated).

### Ownership (`ownership_ga_p001…p004.json`), 5,385 rows × 13 columns

Columns: record_number; ccn (356); provider_name, provider_address, citytown, state, zip_code, location; role_played_by_owner_or_manager_in_facility; owner_type; owner_name (1,616 distinct; individuals as "LAST, FIRST"); ownership_percentage; association_date ("since MM/DD/YYYY"); processing_date.

| Column | Distinct Values (count) |
|--------|----------------|
| role_played_by_owner_or_manager_in_facility | ADP OF THE SNF (1,509), OPERATIONAL/MANAGERIAL CONTROL (1,448), MANAGING CONTROL - GOVERNING BODY (477), CORPORATE DIRECTOR (393), CORPORATE OFFICER (353), INDIRECT OWNERSHIP INTEREST (340), 5% OR GREATER INDIRECT OWNERSHIP INTEREST (175), W-2 MANAGING EMPLOYEE (172), DIRECT OWNERSHIP INTEREST (135), 5% OR GREATER DIRECT OWNERSHIP INTEREST (132), TRUSTEE OF THE SNF (76), INDIVIDUAL IS AN OWNER, PARTNER OR TRUSTEE OF ANY ADP OF THE SNF (73), 5% OR GREATER MORTGAGE INTEREST (33), 5% OR GREATER SECURITY INTEREST (24), Ownership Data Not Available (18), GENERAL PARTNERSHIP INTEREST (14), LIMITED PARTNERSHIP INTEREST (9), CONTRACTED MANAGING EMPLOYEE (4) |
| owner_type | Individual (4,127), Organization (1,240), "" (18) |
| ownership_percentage | NOT APPLICABLE (5,060), NO PERCENTAGE PROVIDED (117), 100% (101), 50% (22), 5% (10), 6% (8), 25% (7), 18% (6), 20% (6), 8% (4), 17% (3), and 18 more values with 1–2 |

#### Suppression Markers (all datasets)

| Column | Non-Numeric Values |
|--------|-------------------|
| all metric columns | empty string "" (reason in the matching `*_footnote` column, codes in dictionary Table 15: 1 new facility, 2 not enough data, 6 staffing data failed criteria, 7 inaccurate/suppressed, 9 too few residents, 10 missing, 13 shorter period, 14 not required (SNF QRP), 18 special focus facility not rated, 20/21 not validated, 22 geocoded by ZIP, 23 no staffing data, 24 many days without an RN, 25 staffing not validated, 26/27 turnover not computable, 28 annual measure, 29 risk-based survey) |
| ownership_percentage | "NOT APPLICABLE", "NO PERCENTAGE PROVIDED" (text in a percentage column) |
| deficiency_tag_number | zero-padded strings ("0880"): keep as strings |

## ETL Considerations

- **County:** Provider Information gives the SSA county code (`provider_ssa_county_code`, 3 digits) and county name; the other four datasets have no county at all. Get FIPS from POS (`FIPS_CNTY_CD` by CCN; SNFs are in the QIES POS file) or an SSA→FIPS crosswalk. County names use CMS spellings ("De Kalb").
- **Ownership holds individuals' names** (4,127 rows of owners, officers, directors, managing employees). Bronze keeps it as served; no individual's name reaches gold (decided by Shane 2026-10-27, data-model decision 9). Treat it as a relationship/dimension source, not a fact.
- Deficiencies: one row per citation; a facility × survey can have many; three inspection cycles cover about 2018–2026 here (older cycles for facilities not inspected recently). Severity letters A–L encode scope × severity (dictionary). Counting is non-additive across overlapping flags (`standard_deficiency` and `complaint_deficiency` can both be Y).
- Penalties cover only the last three years; Provider Information's totals are over the same window.
- MDS scores have 6 decimal places; quarterly columns are a wide quarter dimension (q1 = earliest quarter of `measure_period`); footnote 28 marks annual measures with no quarters.
- Snapshot only: monthly history is in the Care Compare nursing-home archives (not pulled). The star-rating method changes over time (doc D5 caveat).
- Facility grain needs the deferred `health_facilities` dimension (docs D1).

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| record_number, state, processing_date, location | not_in_gold | — | API row id / constants / redundant |
| cms_certification_number_ccn | fact_key | ccn | FK to `health_facilities` |
| provider_name, provider_address, citytown, zip_code, telephone_number, latitude, longitude, provider_ssa_county_code, countyparish, urban, ownership_type, legal_business_name, chain_*, number_of_certified_beds, provider_type, provider_resides_in_hospital, date_first_approved…, continuing_care_retirement_community, special_focus_status, abuse_icon, high_performing_icon, sprinkler, council | dimension_attribute | — | facility dimension (beds also a POS fact) |
| overall_rating … staffing_rating | fact_metric | overall_rating, health_inspection_rating, qm_rating, … | rating 1–5 (`nursing_home_star_ratings`) |
| *_rating_footnote and other footnotes | fact_categorical | footnote / null_meaning | Table 15 codes |
| staffing HPRD, turnover, case-mix | fact_metric | (attributes, or a staffing-summary topic) | prefer `nursing_home_staffing` (PBJ) |
| rating_cycle_* inspection scores, total_weighted_health_survey_score | fact_metric | health_survey_score etc. | deficiencies topic (facility summary) |
| number_of_fines, total_amount_of_fines_in_dollars, number_of_payment_denials, total_number_of_penalties | fact_metric | num_fines, fine_amount_total, … | penalties topic (facility summary) |
| survey_date, inspection_cycle | fact_key / fact_categorical | survey_date, inspection_cycle | deficiencies grain |
| deficiency_tag_number, deficiency_category, scope_severity_code, deficiency_corrected, standard/complaint/infection_control flags | fact_categorical | tag, category, scope_severity, correction_status, … | `nursing_home_deficiencies`; count of citations as key metric |
| deficiency_description | not_in_gold | — | tag label (lookup) |
| correction_date | fact_categorical | correction_date | |
| penalty_date, penalty_type | fact_key / fact_categorical | penalty_date, penalty_type | `nursing_home_penalties` |
| fine_amount, payment_denial_length_in_days | fact_metric | fine_amount (currency), denial_days (count) | |
| fine_id, payment_denial_start_date | not_in_gold / fact_categorical | — | id; start date |
| measure_code, resident_type, measure_period | fact_categorical | measure, resident_type, reporting_period | MDS topic |
| q1…q4_measure_score, four_quarter_average_score | fact_metric | pct_residents (by quarter / average) | proportion ÷100 |
| measure_description | not_in_gold | — | label |
| used_in_quality_measure_five_star_rating | fact_categorical | used_in_star_rating | |
| role_played…, owner_type, owner_name, ownership_percentage, association_date | dimension_attribute / not_in_gold | — | owner relationship table; individual names not in gold |

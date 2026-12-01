# hospital_care_compare — Bronze Data Structure

## Overview

- Topic: hospital_care_compare — **shared bronze** (D3 in `docs/health-data-sources.md`; feeds `hospital_star_ratings`, `hospital_patient_experience`, `hospital_readmissions`, `hospital_complications_and_deaths`, `hospital_infections`, and optionally timely-and-effective-care and Medicare-spending topics)
- Source: cms (CMS Provider Data Catalog / Care Compare, "Hospitals" theme)
- Files: (1) current release, Georgia rows of eight datasets as datastore query pages plus each metastore record: `hospital_general_information_ga_p001.json` (`xubh-q36u`, 149 rows), `hcahps_hospital_ga_p001…p007.json` (`dgck-syfz`, 9,248), `complications_and_deaths_hospital_ga_p001…p002.json` (`ynj2-r877`, 2,720), `unplanned_hospital_visits_hospital_ga_p001…p002.json` (`632h-zaca`, 1,904), `healthcare_associated_infections_hospital_ga_p001…p004.json` (`77hc-ibv8`, 4,896), `timely_and_effective_care_hospital_ga_p001…p003.json` (`yv7e-xc69`, 3,934), `medicare_spending_per_beneficiary_hospital_ga_p001.json` (`rrqw-56er`, 130), `hospital_readmissions_reduction_program_ga_p001.json` (`9n3s-kdb3`, 564); the national `footnote_crosswalk_all_p001.json` (`y9us-9xdf`, 32 rows); CMS's hospital data dictionary PDF. (2) History: `archives/hospitals_annual_2019.zip` … `hospitals_annual_2026.zip` (8 national zips, 522 MB), each bundling every hospital-theme release of that year.
- Releases (metastore): general information, HCAHPS, HAI, timely and effective care, MSPB modified 2026-07-22 (released 2026-08-13); complications and deaths, unplanned visits modified 2026-09-10 (released 2026-09-30); HRRP modified 2026-01-26 (FY 2026 file); footnote crosswalk 2025-09-18. Archive zips: listed dates 2019-12-31 … 2026-09-30 (the 2026 zip is a running collection).
- Unreadable files: none
- Year representation: no year column; every measure row carries `start_date` / `end_date` (MM/DD/YYYY) of its reporting window (1 to 3 years, ending 2024-06-30 … 2025-09-30 in the current release). Archive snapshots are named by release date (`hospitals_YYYY-MM-DD.zip`).
- Filename-to-data year offset: archive year = release year; the measured period ends 1–2 years earlier
- Detail levels: facility (hospital, keyed by `facility_id` = CCN). 149 Georgia hospitals in general information; 136 in the measure files (133 timely-and-effective, 130 MSPB, 94 HRRP). `countyparish` gives the county name (no FIPS).
- Percentage scale: percent measures 0–100 (HCAHPS answer percents, timely-and-effective percents); death/readmission rates in percent; ratios (SIR, excess readmission ratio, MSPB) around 1; star ratings 1–5; minutes for ED times.
- Checksums generated: see File Checksums

## Source Provenance

Copied from `_provenance.md`:

| File(s) | Source | URL | Retrieved (UTC) | Method |
|---------|--------|-----|-----------------|--------|
| hospital_general_information_ga_p???.json | Hospital General Information (`xubh-q36u`), Georgia rows (`state` = GA), datastore query pages of up to 1500 rows in `record_number` order, as served | https://data.cms.gov/provider-data/api/1/datastore/query/xubh-q36u/0?conditions[0][property]=state&conditions[0][value]=GA&conditions[0][operator]==&sorts[0][property]=record_number&sorts[0][order]=asc&rowIds=true&limit=1500&offset={0,1500,...}&count=true&schema={true on the first page, false after} | 2026-10-24 | scripted fetch, Provider Data Catalog datastore API (Georgia filter) |
| hospital_general_information_metadata.json | Hospital General Information: the dataset's metastore record (release dates, download URL, description), as served | https://data.cms.gov/provider-data/api/1/metastore/schemas/dataset/items/xubh-q36u | 2026-10-24 | scripted fetch |
| hcahps_hospital_ga_p???.json | Patient survey (HCAHPS) - Hospital (`dgck-syfz`), Georgia rows (`state` = GA), datastore query pages of up to 1500 rows in `record_number` order, as served | https://data.cms.gov/provider-data/api/1/datastore/query/dgck-syfz/0?conditions[0][property]=state&conditions[0][value]=GA&conditions[0][operator]==&sorts[0][property]=record_number&sorts[0][order]=asc&rowIds=true&limit=1500&offset={0,1500,...}&count=true&schema={true on the first page, false after} | 2026-10-24 | scripted fetch, Provider Data Catalog datastore API (Georgia filter) |
| hcahps_hospital_metadata.json | Patient survey (HCAHPS) - Hospital: the dataset's metastore record (release dates, download URL, description), as served | https://data.cms.gov/provider-data/api/1/metastore/schemas/dataset/items/dgck-syfz | 2026-10-24 | scripted fetch |
| complications_and_deaths_hospital_ga_p???.json | Complications and Deaths - Hospital (`ynj2-r877`), Georgia rows (`state` = GA), datastore query pages of up to 1500 rows in `record_number` order, as served | https://data.cms.gov/provider-data/api/1/datastore/query/ynj2-r877/0?conditions[0][property]=state&conditions[0][value]=GA&conditions[0][operator]==&sorts[0][property]=record_number&sorts[0][order]=asc&rowIds=true&limit=1500&offset={0,1500,...}&count=true&schema={true on the first page, false after} | 2026-10-24 | scripted fetch, Provider Data Catalog datastore API (Georgia filter) |
| complications_and_deaths_hospital_metadata.json | Complications and Deaths - Hospital: the dataset's metastore record (release dates, download URL, description), as served | https://data.cms.gov/provider-data/api/1/metastore/schemas/dataset/items/ynj2-r877 | 2026-10-24 | scripted fetch |
| unplanned_hospital_visits_hospital_ga_p???.json | Unplanned Hospital Visits - Hospital (`632h-zaca`), Georgia rows (`state` = GA), datastore query pages of up to 1500 rows in `record_number` order, as served | https://data.cms.gov/provider-data/api/1/datastore/query/632h-zaca/0?conditions[0][property]=state&conditions[0][value]=GA&conditions[0][operator]==&sorts[0][property]=record_number&sorts[0][order]=asc&rowIds=true&limit=1500&offset={0,1500,...}&count=true&schema={true on the first page, false after} | 2026-10-24 | scripted fetch, Provider Data Catalog datastore API (Georgia filter) |
| unplanned_hospital_visits_hospital_metadata.json | Unplanned Hospital Visits - Hospital: the dataset's metastore record (release dates, download URL, description), as served | https://data.cms.gov/provider-data/api/1/metastore/schemas/dataset/items/632h-zaca | 2026-10-24 | scripted fetch |
| healthcare_associated_infections_hospital_ga_p???.json | Healthcare Associated Infections - Hospital (`77hc-ibv8`), Georgia rows (`state` = GA), datastore query pages of up to 1500 rows in `record_number` order, as served | https://data.cms.gov/provider-data/api/1/datastore/query/77hc-ibv8/0?conditions[0][property]=state&conditions[0][value]=GA&conditions[0][operator]==&sorts[0][property]=record_number&sorts[0][order]=asc&rowIds=true&limit=1500&offset={0,1500,...}&count=true&schema={true on the first page, false after} | 2026-10-24 | scripted fetch, Provider Data Catalog datastore API (Georgia filter) |
| healthcare_associated_infections_hospital_metadata.json | Healthcare Associated Infections - Hospital: the dataset's metastore record (release dates, download URL, description), as served | https://data.cms.gov/provider-data/api/1/metastore/schemas/dataset/items/77hc-ibv8 | 2026-10-24 | scripted fetch |
| timely_and_effective_care_hospital_ga_p???.json | Timely and Effective Care - Hospital (`yv7e-xc69`), Georgia rows (`state` = GA), datastore query pages of up to 1500 rows in `record_number` order, as served | https://data.cms.gov/provider-data/api/1/datastore/query/yv7e-xc69/0?conditions[0][property]=state&conditions[0][value]=GA&conditions[0][operator]==&sorts[0][property]=record_number&sorts[0][order]=asc&rowIds=true&limit=1500&offset={0,1500,...}&count=true&schema={true on the first page, false after} | 2026-10-24 | scripted fetch, Provider Data Catalog datastore API (Georgia filter) |
| timely_and_effective_care_hospital_metadata.json | Timely and Effective Care - Hospital: the dataset's metastore record (release dates, download URL, description), as served | https://data.cms.gov/provider-data/api/1/metastore/schemas/dataset/items/yv7e-xc69 | 2026-10-24 | scripted fetch |
| medicare_spending_per_beneficiary_hospital_ga_p???.json | Medicare Spending Per Beneficiary - Hospital (`rrqw-56er`), Georgia rows (`state` = GA), datastore query pages of up to 1500 rows in `record_number` order, as served | https://data.cms.gov/provider-data/api/1/datastore/query/rrqw-56er/0?conditions[0][property]=state&conditions[0][value]=GA&conditions[0][operator]==&sorts[0][property]=record_number&sorts[0][order]=asc&rowIds=true&limit=1500&offset={0,1500,...}&count=true&schema={true on the first page, false after} | 2026-10-24 | scripted fetch, Provider Data Catalog datastore API (Georgia filter) |
| medicare_spending_per_beneficiary_hospital_metadata.json | Medicare Spending Per Beneficiary - Hospital: the dataset's metastore record (release dates, download URL, description), as served | https://data.cms.gov/provider-data/api/1/metastore/schemas/dataset/items/rrqw-56er | 2026-10-24 | scripted fetch |
| hospital_readmissions_reduction_program_ga_p???.json | Hospital Readmissions Reduction Program (`9n3s-kdb3`), Georgia rows (`state` = GA), datastore query pages of up to 1500 rows in `record_number` order, as served | https://data.cms.gov/provider-data/api/1/datastore/query/9n3s-kdb3/0?conditions[0][property]=state&conditions[0][value]=GA&conditions[0][operator]==&sorts[0][property]=record_number&sorts[0][order]=asc&rowIds=true&limit=1500&offset={0,1500,...}&count=true&schema={true on the first page, false after} | 2026-10-24 | scripted fetch, Provider Data Catalog datastore API (Georgia filter) |
| hospital_readmissions_reduction_program_metadata.json | Hospital Readmissions Reduction Program: the dataset's metastore record (release dates, download URL, description), as served | https://data.cms.gov/provider-data/api/1/metastore/schemas/dataset/items/9n3s-kdb3 | 2026-10-24 | scripted fetch |
| footnote_crosswalk_all_p???.json | Footnote Crosswalk (`y9us-9xdf`), every row (national), datastore query pages of up to 1500 rows in `record_number` order, as served | https://data.cms.gov/provider-data/api/1/datastore/query/y9us-9xdf/0?sorts[0][property]=record_number&sorts[0][order]=asc&rowIds=true&limit=1500&offset={0,1500,...}&count=true&schema={true on the first page, false after} | 2026-10-24 | scripted fetch, Provider Data Catalog datastore API |
| footnote_crosswalk_metadata.json | Footnote Crosswalk: the dataset's metastore record (release dates, download URL, description), as served | https://data.cms.gov/provider-data/api/1/metastore/schemas/dataset/items/y9us-9xdf | 2026-10-24 | scripted fetch |
| HOSPITAL_Data_Dictionary.pdf | CMS data dictionary named by the metastore record (`describedBy`) of `xubh-q36u`, `dgck-syfz`, `ynj2-r877`, `632h-zaca`, `77hc-ibv8`, `yv7e-xc69`, `rrqw-56er`, `9n3s-kdb3`, `y9us-9xdf` | https://data.cms.gov/provider-data/sites/default/files/data_dictionaries/hospital/HOSPITAL_Data_Dictionary.pdf | 2026-10-24 | scripted fetch |
| archives/hospitals_annual_2019.zip | Care Compare hospitals annual archive 2019 (Annual: Theme hospitals (2019); archive date 2019-12-31), national zip as served | https://data.cms.gov/provider-data/sites/default/files/dataset-archives/theme/hospitals/hospitals_annual_2019.zip | 2026-10-24 | scripted fetch |
| archives/hospitals_annual_2020.zip | Care Compare hospitals annual archive 2020 (Annual: Theme hospitals (2020); archive date 2020-12-31), national zip as served | https://data.cms.gov/provider-data/sites/default/files/dataset-archives/theme/hospitals/hospitals_annual_2020.zip | 2026-10-24 | scripted fetch |
| archives/hospitals_annual_2021.zip | Care Compare hospitals annual archive 2021 (Annual: Theme hospitals (2021); archive date 2021-12-31), national zip as served | https://data.cms.gov/provider-data/sites/default/files/dataset-archives/theme/hospitals/hospitals_annual_2021.zip | 2026-10-24 | scripted fetch |
| archives/hospitals_annual_2022.zip | Care Compare hospitals annual archive 2022 (Annual: Theme hospitals (2022); archive date 2022-12-31), national zip as served | https://data.cms.gov/provider-data/sites/default/files/dataset-archives/theme/hospitals/hospitals_annual_2022.zip | 2026-10-24 | scripted fetch |
| archives/hospitals_annual_2023.zip | Care Compare hospitals annual archive 2023 (Annual: Theme hospitals (2023); archive date 2023-12-31), national zip as served | https://data.cms.gov/provider-data/sites/default/files/dataset-archives/theme/hospitals/hospitals_annual_2023.zip | 2026-10-24 | scripted fetch |
| archives/hospitals_annual_2024.zip | Care Compare hospitals annual archive 2024 (Annual: Theme hospitals (2024); archive date 2024-12-31), national zip as served | https://data.cms.gov/provider-data/sites/default/files/dataset-archives/theme/hospitals/hospitals_annual_2024.zip | 2026-10-24 | scripted fetch |
| archives/hospitals_annual_2025.zip | Care Compare hospitals annual archive 2025 (Annual: Theme hospitals (2025); archive date 2025-12-31), national zip as served | https://data.cms.gov/provider-data/sites/default/files/dataset-archives/theme/hospitals/hospitals_annual_2025.zip | 2026-10-24 | scripted fetch |
| archives/hospitals_annual_2026.zip | Care Compare hospitals annual archive 2026 (Annual: Theme hospitals (2026); archive date 2026-09-30), national zip as served | https://data.cms.gov/provider-data/sites/default/files/dataset-archives/theme/hospitals/hospitals_annual_2026.zip | 2026-10-24 | scripted fetch |

- **Listed on**: https://data.cms.gov/provider-data/dataset/xubh-q36u ; https://data.cms.gov/provider-data/dataset/dgck-syfz ; https://data.cms.gov/provider-data/dataset/ynj2-r877 ; https://data.cms.gov/provider-data/dataset/632h-zaca ; https://data.cms.gov/provider-data/dataset/77hc-ibv8 ; https://data.cms.gov/provider-data/dataset/yv7e-xc69 ; https://data.cms.gov/provider-data/dataset/rrqw-56er ; https://data.cms.gov/provider-data/dataset/9n3s-kdb3 ; https://data.cms.gov/provider-data/dataset/y9us-9xdf
- **Coverage**: Current release: Georgia hospital rows of eight hospital datasets, plus the national footnote crosswalk. History: the national annual hospital archive zips 2019-2026
- **Re-runnable**: existing files are skipped; pass `--force` to re-download.
- **Citation**: Centers for Medicare & Medicaid Services, Provider Data Catalog (Care Compare), data.cms.gov/provider-data.
- `xubh-q36u` Hospital General Information: modified 2026-07-22, released 2026-08-13; the full national CSV of this release is https://data.cms.gov/provider-data/sites/default/files/resources/893c372430d9d71a1c52737d01239d47_1785189955/Hospital_General_Information.csv
- `dgck-syfz` Patient survey (HCAHPS) - Hospital: modified 2026-07-22, released 2026-08-13; the full national CSV of this release is https://data.cms.gov/provider-data/sites/default/files/resources/78a50346fbe828ea0ce2837847af6a7c_1785189950/HCAHPS-Hospital.csv
- `ynj2-r877` Complications and Deaths - Hospital: modified 2026-09-10, released 2026-09-30; the full national CSV of this release is https://data.cms.gov/provider-data/sites/default/files/resources/6af7c44d77436e5a1caac3ce39a83fe9_1790013956/Complications_and_Deaths-Hospital.csv
- `632h-zaca` Unplanned Hospital Visits - Hospital: modified 2026-09-10, released 2026-09-30; the full national CSV of this release is https://data.cms.gov/provider-data/sites/default/files/resources/30edc1d0417a34b58affcc2495a02b0a_1790013959/Unplanned_Hospital_Visits-Hospital.csv
- `77hc-ibv8` Healthcare Associated Infections - Hospital: modified 2026-07-22, released 2026-08-13; the full national CSV of this release is https://data.cms.gov/provider-data/sites/default/files/resources/43825e12dc0c923df9ba5cbdf473c9d5_1785189952/Healthcare_Associated_Infections-Hospital.csv
- `yv7e-xc69` Timely and Effective Care - Hospital: modified 2026-07-22, released 2026-08-13; the full national CSV of this release is https://data.cms.gov/provider-data/sites/default/files/resources/0437b5494ac61507ad90f2af6b8085a7_1785189967/Timely_and_Effective_Care-Hospital.csv
- `rrqw-56er` Medicare Spending Per Beneficiary - Hospital: modified 2026-07-22, released 2026-08-13; the full national CSV of this release is https://data.cms.gov/provider-data/sites/default/files/resources/69874ce604586980ac088283c1b35095_1785189964/Medicare_Hospital_Spending_Per_Patient-Hospital.csv
- `9n3s-kdb3` Hospital Readmissions Reduction Program: modified 2026-01-26, released 2026-08-13; the full national CSV of this release is https://data.cms.gov/provider-data/sites/default/files/resources/a171bc36c488d3e0dc33ec63abb469a6_1770163617/FY_2026_Hospital_Readmissions_Reduction_Program_Hospital.csv
- `y9us-9xdf` Footnote Crosswalk: modified 2025-09-18, released 2026-08-13; the full national CSV of this release is https://data.cms.gov/provider-data/sites/default/files/resources/f29bb7c812e242f6edfef0a4b7d0eaca_1760630713/Footnote_Crosswalk.csv
- Each dataset is a current snapshot (CMS replaces it at each refresh); a dataset is skipped when its `_metadata.json` (written last) exists, and `--force` replaces its pages with the then-current release. The page count was checked against the query's `count` and the distinct `record_number`s, and the release date before and after paging.
- Annual archive zips are listed by https://data.cms.gov/provider-data/api/1/archive/aggregate/theme/hospitals/relative (page: https://data.cms.gov/provider-data/archived-data/hospitals); each bundles every hospital-theme release CMS published that year. The current year's zip grows with each release (re-pull with `--force`).

## File Checksums

Generated: 2026-10-24 (copied from `_provenance.md`, which hashes every data file)

| File | SHA-256 |
|------|---------|
| HOSPITAL_Data_Dictionary.pdf | a304420163abc6c677afc248a93f38108009b17697aa1c681da8a18d18d8a04d |
| archives/hospitals_annual_2019.zip | de87fd83563407122d5f3564dfe944d0b76993188f56a554a8fa2d7750f71d05 |
| archives/hospitals_annual_2020.zip | b8a8423bb02acb8e1f0d0ce4d7bb5ccbc67db19ebfb59dc69241589ccb548c60 |
| archives/hospitals_annual_2021.zip | 4fb12ae818739dd19ace1089c65a559e2c4855baefd5bfa32b4e31af85014416 |
| archives/hospitals_annual_2022.zip | 0fdb20b083486e5b15069bcca332b1c88a1133f09bbf61cdf886072df5593e60 |
| archives/hospitals_annual_2023.zip | 39d4eba99c87829a14f9ec09dac7303622a2261bda7948f77933da9d37e8c7f9 |
| archives/hospitals_annual_2024.zip | fbe09ee790cd7101259a7eb5d754af638bc3953cb1bd85e5b33e8676ed259cf1 |
| archives/hospitals_annual_2025.zip | 1d32d555eac0ea3ea031a1e9dc69a7c2384889e1ad54c7e69bcafecc88b15a71 |
| archives/hospitals_annual_2026.zip | 9b1f6fc6c8630a7f47f01e341b8bd896907b828fc4210f1cf9c4941c59e01833 |
| complications_and_deaths_hospital_ga_p001.json | 4064206f5c260da2fd1aad9dce9ea7625e6fd30c8ac25b1706f661a99526d5d0 |
| complications_and_deaths_hospital_ga_p002.json | a28b53440937c4e41d0a6a1239e5ed89229a85d793b656fbaaa40dab1bedf947 |
| complications_and_deaths_hospital_metadata.json | 2dbce2857acbcdc7c03722d6aedd6f7a57928b70a091fa568d7571747570f4c8 |
| footnote_crosswalk_all_p001.json | 325c53f77e843f9b9e9322801ed636cf2f255438565c00d6b050963554e8ec87 |
| footnote_crosswalk_metadata.json | 3504046f6592b4aa4cce3045ead86b0c696060cee8a835891f3746b513e1bdd9 |
| hcahps_hospital_ga_p001.json | 0d6a9536eb82ade8df3c720ef428e761c5e54a0f1b10f8d66703629b8132eb22 |
| hcahps_hospital_ga_p002.json | d8135235fc2ba4bdada96d62630246db97a495f017aae6d4dc8c848b5c0f5c45 |
| hcahps_hospital_ga_p003.json | 8ea8828535973179598979119bf66d5f359197fc1d9747b9e29ed0c627122e45 |
| hcahps_hospital_ga_p004.json | 1a73050b55e85a7e1aba259599a05ec8a4590b8d9b6b8926b022d8676ac2ddb6 |
| hcahps_hospital_ga_p005.json | bf4e56d1d7bc9486e69153fbe86a52759bd3c543c2be6820a692d8dc958ed625 |
| hcahps_hospital_ga_p006.json | 2adf7baacbe9341ccfc1cb3350c6bad6c7161c985a89dfb3467fd4ac6b7c3a68 |
| hcahps_hospital_ga_p007.json | c651cdd328817079f9698de86ec670a02c4a8636f63f72435201784a80ec740d |
| hcahps_hospital_metadata.json | 070a02b7e2fcff0cef07a3ffd5d099f6f27fd3b0050139723cdbc9ecd220b042 |
| healthcare_associated_infections_hospital_ga_p001.json | 97fb273298c6f3d276707235209c1a9bb9780fe0bc74e26ffad9b98879482dc7 |
| healthcare_associated_infections_hospital_ga_p002.json | 273a5683c8818c27fcadcc12c62b924e5d321611ff213df8ca03f3246fea286e |
| healthcare_associated_infections_hospital_ga_p003.json | 02da136b9139e16c23f47b379e1eac778df5a92aa1a39f4346483abbf54affdc |
| healthcare_associated_infections_hospital_ga_p004.json | 234ec2a8fc150c79781cd0dd37836c78aae391d2cb8d7ee24a21604b69e6b8fd |
| healthcare_associated_infections_hospital_metadata.json | 33446aa543593b0bfb045ecdb742d9ec836c576b1bbfabf327f5cc8f7a8d85fa |
| hospital_general_information_ga_p001.json | c3e91280f68f0fd98d0e25aa214c070f982dc9213ac39e39c37b717ca6132e1d |
| hospital_general_information_metadata.json | 31eea397b8bfe8207168cefda23256eb9cb3d5e49158d221eda8465a2d8e5f8c |
| hospital_readmissions_reduction_program_ga_p001.json | fb07f50c6e17fe13a6bfc380a5f271755a85f1a1adb36fd7477008b57f136650 |
| hospital_readmissions_reduction_program_metadata.json | d5dd538630f79241f3ffbe110bca838b3b20a51d8ffd2251a3382e2c3b8b76bb |
| medicare_spending_per_beneficiary_hospital_ga_p001.json | 8fe67cdb2b139cd50658d0a1de06f7df4853f9589b3452198f218478dba60245 |
| medicare_spending_per_beneficiary_hospital_metadata.json | 4710d2873d3dfccf515923e5b91c43b9b3f37aed97415ef02ed872dfeebcedfc |
| timely_and_effective_care_hospital_ga_p001.json | 1263f10ca818bc54f92cf80acf4923588488ba3d8ea204c9af54a4959d4de0e2 |
| timely_and_effective_care_hospital_ga_p002.json | f7bb4ce196843b159e9fd90cd1d387d7fd7f861a1968a41b4257cd666fc27929 |
| timely_and_effective_care_hospital_ga_p003.json | 05930949107c8988300ae3b37d68586d6005d36c897802cd944d1950918cdcce |
| timely_and_effective_care_hospital_metadata.json | a0bdeeae7ddc463d3acb6e4eb92ab7bcada1b062649c392ca3c0bc29c5b23b8a |
| unplanned_hospital_visits_hospital_ga_p001.json | d237eb59d06388b38dd90c16ca73cab82a1e1620baaa125cf4a65612874315cb |
| unplanned_hospital_visits_hospital_ga_p002.json | a8212b8a2f88234cb8b76f9df250b6dd716fd6c749c627acfa57dd4b8295f822 |
| unplanned_hospital_visits_hospital_metadata.json | db705c0f067b2f8679abb9fdc19088fa71cb477bc50c9dc0e56eedf6b4241ea8 |

## Summary

Care Compare hospital quality for Georgia: the overall hospital star rating with its five measure-group summaries (General Information); HCAHPS patient-experience answer percents, linear mean scores and star ratings (68 measure ids); 30-day death rates, hybrid hospital-wide mortality, hip/knee complications and AHRQ patient-safety indicators (PSI 03–15, PSI 90) with risk-adjusted rates and interval estimates; 30-day readmission rates, excess days in acute care (EDAC) and outpatient return-visit measures (Unplanned Hospital Visits); NHSN healthcare-associated infections (CLABSI, CAUTI, SSI colon and hysterectomy, MRSA, C. diff) as standardized infection ratios with observed and predicted cases and device/patient days; timely and effective care process measures (sepsis bundles, ED times, stroke, VTE, eCQMs, staff flu vaccination, ED volume category); Medicare spending per beneficiary; and the Hospital Readmissions Reduction Program's excess readmission ratios for six conditions (fiscal-year program file). The annual archives hold the same national files for every release since March 2019 (plus all the other hospital datasets: HVBP, HAC, PSI-90, OAS CAHPS, VA, PCH, REH, …).

JSON shape per page: `{"results": [...], "count": N, "schema": {...} (page 1 only), "query": {...}}`; every value is a string; missing values are empty strings or "Not Available".

Readmissions sources (doc D3 asked to check): `632h-zaca` "Unplanned Hospital Visits - Hospital" carries the 30-day readmission rates (READM_30_*), the hybrid hospital-wide readmission measure and EDAC — this is the Care Compare readmissions source for `hospital_readmissions`. `9n3s-kdb3` "Hospital Readmissions Reduction Program" is the payment program's excess readmission ratios (same six conditions, a 3-year window, fiscal-year release); it is pulled too and could feed a separate `hospital_readmission_penalties` topic.

## Measure-Family Assessment

- **Families found**: 8 (one per dataset; General Information is ratings + attributes)
- **Verdict**: SPLIT REQUIRED — one topic per dataset family, as the doc proposes; each runs its own pipeline against this shared directory.

| Family | Event measured | Dataset / metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | Overall hospital star rating | `xubh-q36u` hospital_overall_rating (+ measure-group counts better/no different/worse) | hospital_overall_rating (rating 1–5) | `hospital_star_ratings` |
| 2 | Patient-experience survey responses | `dgck-syfz` hcahps_answer_percent, hcahps_linear_mean_value, patient_survey_star_rating, number_of_completed_surveys, survey_response_rate_percent | answer percent (proportion); star/linear score as same-survey variants | `hospital_patient_experience` |
| 3 | 30-day readmission and return visits | `632h-zaca` score (rate or days), denominator, lower/higher estimate, compared_to_national | score (READM_30 rates) | `hospital_readmissions` |
| 4 | Deaths, complications and patient-safety events | `ynj2-r877` score, denominator, lower/higher estimate, compared_to_national | score | `hospital_complications_and_deaths` |
| 5 | Healthcare-associated infections | `77hc-ibv8` SIR, observed/predicted cases, device days, confidence limits, compared_to_national | SIR (ratio) | `hospital_infections` |
| 6 | Process-of-care measures | `yv7e-xc69` score, sample | score (mixed units: percent, minutes, category) | `hospital_timely_effective_care` (not in the doc's list) |
| 7 | Medicare spending per beneficiary | `rrqw-56er` score | MSPB ratio | `hospital_medicare_spending` (optional) |
| 8 | Readmission penalty program | `9n3s-kdb3` excess_readmission_ratio, predicted/expected rates, discharges, readmissions | excess_readmission_ratio | `hospital_readmission_penalties` (optional) |

Within families 3, 4 and 6 the measures have different units (percent rates vs. days vs. per-1,000 vs. ratios vs. minutes): the transforms need a `unit` per measure (or one topic per unit group).

## Eras

### Current release — Hospital General Information (149 rows × 38 columns)

| Column(s) | Description |
|--------|-------------|
| record_number | Datastore row number (API) |
| facility_id | CCN, 6 characters ("110001"–"114037"; six "1103xF"-style ids for federal/DoD hospitals, e.g. "11029F") |
| facility_name, address, citytown, state, zip_code, countyparish, telephone_number | Name and address; county name upper case (104 counties) |
| hospital_type | Hospital type |
| hospital_ownership | Ownership |
| emergency_services | Yes/No |
| meets_criteria_for_birthing_friendly_designation | "Y" or empty |
| hospital_overall_rating (+ footnote) | Star rating 1–5 or "Not Available" |
| {mort,safety,readm,pt_exp,te}_group_measure_count, count_of_facility_*_measures, count_of_*_measures_better / _no_different / _worse, *_group_footnote | Measure-group summaries behind the star rating |

| Column | Distinct Values (count) |
|--------|----------------|
| hospital_type | Acute Care Hospitals (96), Critical Access Hospitals (31), Psychiatric (13), Acute Care - Veterans Administration (3), Acute Care - Department of Defense (3), Childrens (2), Rural Emergency Hospital (1) |
| hospital_ownership | Government - Hospital District or Authority (46), Voluntary non-profit - Private (39), Proprietary (33), Voluntary non-profit - Other (14), Government - Local (4), Government - State (4), Veterans Health Administration (3), Department of Defense (3), Government - Federal (2), Voluntary non-profit - Church (1) |
| emergency_services | Yes (103), No (46) |
| meets_criteria_for_birthing_friendly_designation | Y (61), "" (88) |
| hospital_overall_rating | Not Available (65), 3 (27), 2 (22), 4 (21), 1 (8), 5 (6) |
| hospital_overall_rating_footnote | "" (84), 16 (43), 19 (18), 22 (3), 5 (1) |

Group-count columns are "Not Available" on 22–51 rows (footnotes 5, 16, 19, 22).

### Current release — HCAHPS (9,248 rows × 23 columns; 136 hospitals × 68 ids)

Columns: record_number; facility_id … telephone_number; hcahps_measure_id; hcahps_question; hcahps_answer_description; patient_survey_star_rating (+ footnote); hcahps_answer_percent (+ footnote); hcahps_linear_mean_value; number_of_completed_surveys (+ footnote); survey_response_rate_percent (+ footnote); start_date 10/01/2024; end_date 09/30/2025.

Measure ids (68): H_STAR_RATING; for each composite H_COMP_1 (nurse communication), H_COMP_2 (doctor communication), H_COMP_5 (communication about medicines), H_CLEAN_HSP, H_QUIET_HSP: `_A_P` / `_U_P` / `_SN_P` (always / usually / sometimes-never percents), `_LINEAR_SCORE`, `_STAR_RATING`; H_COMP_6 (discharge information) `_Y_P` / `_N_P` / `_LINEAR_SCORE` / `_STAR_RATING`; H_HSP_RATING_0_6 / _7_8 / _9_10 / _LINEAR_SCORE / _STAR_RATING; H_RECMND_DY / _PY / _DN / _LINEAR_SCORE / _STAR_RATING; item-level H_NURSE_{EXPLAIN,LISTEN,RESPECT}, H_DOCTOR_{EXPLAIN,LISTEN,RESPECT}, H_MED_FOR, H_SIDE_EFFECTS × {_A_P,_U_P,_SN_P}; H_DISCH_HELP_Y_P / _N_P; H_SYMPTOMS_Y_P / _N_P.

| Column | Values (count) |
|--------|----------------|
| patient_survey_star_rating | Not Applicable (8,024), Not Available (387), 3 (311), 2 (207), 4 (202), 5 (101), 1 (16) |
| hcahps_answer_percent | 0–97; markers Not Applicable (2,312), Not Available (1,453) |
| hcahps_linear_mean_value | 70–97; Not Applicable (8,160), Not Available (344) |
| number_of_completed_surveys | 25–5,124; Not Available (1,564) |
| survey_response_rate_percent | 8–38; Not Available (1,564) |
| footnotes | star: 15 (279), 5 (63), 19 (45); answer: 1 (943), 6 (510), 19 (255), 5 (255), 10 (230); surveys/response rate: 1 (884), 6 (680), 10 (680), 19 (340), 5 (340) |

"Not Applicable" marks the cells a measure id does not use (e.g. a star-rating row has no answer percent).

### Current release — Complications and Deaths (2,720 rows × 19 columns; 136 hospitals × 20 measures)

Columns: … measure_id; measure_name; compared_to_national; denominator; score; lower_estimate; higher_estimate; footnote; start_date; end_date.

| measure_id | Measure | Window |
|---|---|---|
| MORT_30_AMI, _CABG, _COPD, _HF, _PN | 30-day death rate (heart attack, CABG, COPD, heart failure, pneumonia) | 07/2022–06/2025 |
| MORT_30_STK | 30-day death rate, stroke | 07/2023–06/2025 |
| Hybrid_HWM | Hybrid hospital-wide all-cause risk-standardized mortality | 07/2024–06/2025 |
| COMP_HIP_KNEE | Complications for hip/knee replacement | 04/2023–03/2025 |
| PSI_03, 04, 06, 08, 09, 10, 11, 12, 13, 14, 15, PSI_90 | AHRQ patient-safety indicators (pressure ulcer; deaths among surgical patients with serious complications; iatrogenic pneumothorax; fall fracture; hemorrhage/hematoma; AKI needing dialysis; respiratory failure; PE/DVT; sepsis; wound dehiscence; accidental puncture; PSI 90 composite) | 07/2022–06/2024 |

`compared_to_national`: Not Available (1,679), No Different Than the National Rate (831), Number of Cases Too Small (104), No Different Than the National Value (76), Worse Than the National Rate (20), Worse Than the National Value (9), Better Than the National Rate (1). `score` 0.09–243.18 (Not Available 1,217); `denominator` 25–17,188 (Not Available 1,166, Not Applicable 136). Footnotes: "" (1,503), 1 (393), 13 (360), 5 (272), 19 (100), 7 (92).

### Current release — Unplanned Hospital Visits (1,904 rows × 21 columns; 136 × 14)

Columns: … measure_id; measure_name; compared_to_national; denominator; score; lower_estimate; higher_estimate; number_of_patients; number_of_patients_returned; footnote; start_date; end_date.

| measure_id | Measure | Window |
|---|---|---|
| READM_30_AMI, _CABG, _COPD, _HF, _HIP_KNEE, _PN | 30-day readmission rate | 07/2023–06/2025 |
| Hybrid_HWR | Hybrid hospital-wide all-cause readmission | 07/2024–06/2025 |
| EDAC_30_AMI, _HF, _PN | Excess days in acute care (hospital return days) | 07/2022–06/2025 |
| OP_32 | Unplanned visits after colonoscopy (per 1,000) | 01/2022–12/2024 |
| OP_35_ADM, OP_35_ED | Admissions / ED visits for outpatient chemotherapy patients | 2024 |
| OP_36 | Ratio of unplanned visits after outpatient surgery | 2024 |

`compared_to_national`: Not Available (1,532), No Different Than the National Rate (177), Number of Cases Too Small (89), No Different than expected (80), Number of cases too small (18), Worse Than the National Rate (3), Better Than the National Rate (2), Better than expected (2), Worse than expected (1) — two spellings of the same categories. `denominator`, `score` Not Available on 1,007; `number_of_patients` Not Applicable (1,496) / Not Available (176); `number_of_patients_returned` only Not Applicable (1,496) / Not Available (408). Footnotes: "" (897), 1 (397), 5 (384), 4 (127), 19 (70), 7 (29).

### Current release — Healthcare Associated Infections (4,896 rows × 16 columns; 136 × 36)

Columns: … measure_id; measure_name; compared_to_national; score; footnote; start_date 10/01/2024; end_date 09/30/2025. Measure ids HAI_1 (CLABSI), HAI_2 (CAUTI), HAI_3 (SSI colon), HAI_4 (SSI abdominal hysterectomy), HAI_5 (MRSA bacteremia), HAI_6 (C. diff) × {_SIR, _NUMERATOR (observed cases), _ELIGCASES (predicted cases), _DOPC (device days / procedures / patient days), _CILOWER, _CIUPPER}. `compared_to_national`: Not Available (2,664), No Different than National Benchmark (1,488), Better than the National Benchmark (690), Worse than the National Benchmark (54). `score` 0–294,049 (Not Available 1,959). Footnotes: "" (2,872), 13 (764), 5 (624), 12 (294), 19 (180), 8 (78), 3 (65), "3, 13" (19).

### Current release — Timely and Effective Care (3,934 rows × 17 columns; 133 hospitals)

Columns: … _condition; measure_id; measure_name; score; sample; footnote; start_date; end_date. `_condition`: Electronic Clinical Quality Measure (1,939), Emergency Department (931), Sepsis Care (665), Healthcare Personnel Vaccination (133), Colonoscopy care (133), Cataract surgery outcome (133). 30 measure ids: EDV (ED volume category), GMCS and four components, HH_HYPER, HH_HYPO, HH_ORAE, IMM_3, OP_18a–d (median ED minutes), OP_22, OP_23, OP_29, OP_31, OP_40, SAFE_USE_OF_OPIOIDS, SEP_1, SEP_SH_3HR, SEP_SH_6HR, SEV_SEP_3HR, SEV_SEP_6HR, STK_02, STK_03, STK_05, VTE_1, VTE_2 (eCQMs: 125 hospitals). `score` non-numeric: Not Available (2,226), EDV categories low (35), high (27), medium (27), very high (27). `sample` empty on 133 rows. Footnotes (comma lists): 5 (1,668), "" (1,376), 2 (330), 1 (290), 19 (115), "1, 2, 3" (66), "1, 2" (29), "1, 3" (29), 4 (15), 7 (8), "3, 7" (2), "2, 7" (2), "2, 3, 7" (2), "2, 3" (1), 3 (1).

### Current release — Medicare Spending Per Beneficiary (130 rows × 15 columns)

One measure (MSPB-1, 2024): `score` 0.78–1.29 (Not Available 39); footnotes "" (91), 5 (32), 19 (5), 1 (2).

### Current release — Hospital Readmissions Reduction Program (564 rows × 13 columns; 94 hospitals × 6)

Columns: record_number; facility_name; facility_id; state; measure_name (READM-30-{AMI,CABG,COPD,HF,HIP-KNEE,PN}-HRRP); number_of_discharges ("N/A" 310); footnote; excess_readmission_ratio 0.8445–1.5095; predicted_readmission_rate 4.34–22.49; expected_readmission_rate 4.42–21.39 (all three "N/A" on 218); number_of_readmissions ("N/A" 218, "Too Few to Report" 102); start_date 07/01/2021; end_date 06/30/2024. Footnotes: "" (346), 1 (112), 5 (96), 7 (10). No county, address or ZIP columns.

### Footnote crosswalk (`footnote_crosswalk_all_p001.json`, 32 rows, national)

Columns: record_number, footnote, footnote_text. Codes 1–29 plus "a", "*", "**" (HVBP/HAC program notes). Key codes: 1 too few cases; 2 based on a sample; 3 shorter period; 4 suppressed by CMS; 5 not available for the period; 6 fewer than 100 CAHPS surveys; 7 no cases met the criteria; 8 CI lower limit not computable (zero infections); 10 fewer than 50 surveys; 12 measure does not apply; 13 cannot be calculated; 15 too few cases for a star rating; 16 too few measures for a star rating; 19 shown only for IQR/OQR participants; 22 DoD hospitals not rated.

Sample rows (current release):

```
complications_and_deaths: facility_id=110111 | facility_name=UNIVERSITY MCDUFFIE COUNTY REGIONAL MEDICAL CENTER | countyparish=MC DUFFIE | measure_id=MORT_30_PN | compared_to_national=Not Available | denominator=50 | score=14.6 | lower_estimate=Not Available | higher_estimate=Not Available | footnote= | start_date=07/01/2022 | end_date=06/30/2025
complications_and_deaths: facility_id=110165 | facility_name=SOUTHERN REGIONAL MEDICAL CENTER | countyparish=CLAYTON | measure_id=PSI_90 | compared_to_national=No Different Than the National Value | denominator=Not Applicable | score=0.98 | lower_estimate=0.55 | higher_estimate=1.42 | start_date=07/01/2022 | end_date=06/30/2024
unplanned_hospital_visits: facility_id=110230 | measure_id=EDAC_30_HF | denominator=346 | score=-20.5 | number_of_patients=287 | number_of_patients_returned=Not Available | start_date=07/01/2022 | end_date=06/30/2025
healthcare_associated_infections: facility_id=110146 | measure_id=HAI_3_NUMERATOR | compared_to_national=Not Available | score=1 | footnote=
hcahps: facility_id=111327 | hcahps_measure_id=H_DOCTOR_LISTEN_U_P | patient_survey_star_rating=Not Applicable | hcahps_answer_percent=20 | hcahps_linear_mean_value=Not Applicable | number_of_completed_surveys=186 | survey_response_rate_percent=33
timely_and_effective_care: facility_id=111330 | _condition=Emergency Department | measure_id=OP_18d | score=259 | sample=30 | start_date=10/01/2024 | end_date=09/30/2025
hrrp: facility_id=110143 | measure_name=READM-30-HF-HRRP | number_of_discharges=447 | excess_readmission_ratio=0.9935 | predicted_readmission_rate=20.9135 | expected_readmission_rate=21.0509 | number_of_readmissions=93
medicare_spending: facility_id=110001 | facility_name=HAMILTON MEDICAL CENTER | measure_id=MSPB-1 | score=0.94 | start_date=01/01/2024 | end_date=12/31/2024
```

### History — annual archive zips (`archives/`, national, 2019–2026)

Each `hospitals_annual_YYYY.zip` holds `manifest.json`, `HOSPITAL_Data_Dictionary.pdf` and one inner zip per release that year (4–5 a year; 2019: 03-04, 04-04, 07-31, 10-31; … 2026: 02-25, 05-13, 08-13, 09-30). An inner zip holds every hospital-theme CSV of that release (69–81 files: hospital, state and national versions of each dataset), except partial releases (2026-09-30 holds only the 10 files that changed: complications and deaths, unplanned visits, PCH). File naming eras inside the inner zips:

| Releases | File names |
|---|---|
| 2019-03 … 2020-05 | Title with spaces, e.g. `Hospital General Information.csv`, `HCAHPS - Hospital.csv`, plus `HOSPITAL_QUARTERLY_*` files |
| 2020-07, 2020-10 | `pdc_s3_hos_data_{dataset_id}.csv` (dataset id with underscores) |
| 2021-01 … 2021-10, 2024-01 … 2026-05 | `Hospital_General_Information.csv`, `HCAHPS-Hospital.csv`, … |
| 2022-01 … 2023-11 | same names inside a folder `hospitals_MM_YYYY/` |
| 2026-08 onward | `hospitals_YYYY-MM-DD/{dataset_id}_{modified}_{name}.csv` (plus `__MACOSX/` resource-fork entries to skip) |

Column names inside the archived CSVs are the publisher's headers (e.g. "Facility ID", "Measure ID"), not the datastore's snake case; they changed over time (dictionary revision history) and must be mapped per release.

## ETL Considerations

- Markers: "Not Available", "Not Applicable", "N/A", "Too Few to Report", empty strings → NULL with `null_meaning` from the footnote (crosswalk file). Footnote is sometimes a comma list ("1, 2, 3"). EDV's score is a category (low … very high), not a number.
- EDAC scores are signed (excess days can be negative, e.g. -20.5): use a signed unit.
- Two spellings of the comparison categories in Unplanned Hospital Visits ("Number of Cases Too Small" / "Number of cases too small"; "…National Rate" vs "…than expected") — normalize.
- Each measure has its own window; a facility × measure row needs its reporting period, and history from the archives must be keyed by release date and window, never by release year alone (the same window is republished in several releases).
- County is a name; FIPS via CCN → POS (hospitals are in the QIES POS file) or a county-name crosswalk. HRRP has no address at all (CCN only).
- `facility_id` values ending in "F" are federal hospitals (VA/DoD); VA hospitals report some measures differently (footnotes 20, 21, 24).
- Building history from the archives means unzipping two levels and mapping per-era file and column names; bronze keeps the zips whole as served (the transform reads them in place, or a later step extracts Georgia rows).
- The `__MACOSX/` entries in the 2026-08-13 archive are resource forks, not data.
- Facility grain needs the deferred `health_facilities` dimension (docs D1).

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| record_number, state | not_in_gold | — | API row id / constant |
| facility_id | fact_key | ccn | FK to `health_facilities` |
| facility_name, address, citytown, zip_code, countyparish, telephone_number, hospital_type, hospital_ownership, emergency_services, meets_criteria_for_birthing_friendly_designation | dimension_attribute | — | facility dimension |
| hospital_overall_rating | fact_metric | overall_rating | rating 1–5 (`hospital_star_ratings`) |
| *_group_measure_count, count_of_* | fact_metric | num_measures_* | same-event variants of the rating |
| measure_id / hcahps_measure_id | fact_categorical | measure | per topic |
| measure_name, hcahps_question, hcahps_answer_description, _condition | not_in_gold / fact_categorical | — / condition | labels; `_condition` may be a grouping categorical |
| score, hcahps_answer_percent, excess_readmission_ratio | fact_metric | rate / pct / sir / ratio | per-measure unit |
| denominator, sample, number_of_patients, number_of_completed_surveys, number_of_discharges, number_of_readmissions | fact_metric | num_* | counts (`metric_component` where they compose the key metric) |
| lower_estimate, higher_estimate | fact_metric | rate_lower, rate_upper | interval |
| compared_to_national | fact_categorical | comparison_to_national | normalized vocabulary |
| patient_survey_star_rating, hcahps_linear_mean_value, survey_response_rate_percent | fact_metric | star_rating, linear_mean_score, response_rate | HCAHPS |
| predicted_readmission_rate, expected_readmission_rate | fact_metric | predicted_rate, expected_rate | HRRP |
| footnote, *_footnote | fact_categorical | footnote / null_meaning | codes per crosswalk |
| start_date, end_date | fact_categorical | reporting_period_start / _end | per measure |
| footnote_crosswalk footnote_text | not_in_gold | — | code labels for contracts |
| archives/*.zip | — | — | history source for every topic above |

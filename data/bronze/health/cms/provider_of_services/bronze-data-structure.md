# provider_of_services — Bronze Data Structure

## Overview

- Topic: provider_of_services — **shared bronze** (D1 in `docs/health-data-sources.md`; feeds the `health_facilities` dimension and `certified_facilities_by_county`; also the CCN → county FIPS join for every CMS facility topic)
- Source: cms (data.cms.gov, Office of Enterprise Data and Analytics / CCSQ)
- Files (55 data + document files, 3.2 GB):
  - `qies/`: 27 quarterly national CSVs of "Provider of Services File - Quality Improvement and Evaluation System" (the hospital and non-hospital facilities file; series `8ba0f9b4-9493-4aa0-9f82-44ea9468d1b5`), 2020Q1–2026Q3, 473 columns, 2.3 GB; plus `P.QWB.POSQ.OTHER.LAYOUT.MAR23.pdf` (record layout, 733 pages), `QIES POS methodology.pdf`, and `Provider of Services File Methodology.pdf` (listed by CMS with older QIES releases, but its text is the **CLIA** laboratory POS methodology).
  - `iqies/`: 12 quarterly national CSVs of "Provider of Services File - Internet Quality Improvement and Evaluation System" (series `086e48c4-87a6-4be1-8823-29e8da8f225b`), every release CMS offers: 2023Q4–2026Q3, 102–186 columns, 0.9 GB; plus 6 data dictionaries (`*iQIES POS Data Dictionary*.xlsx` / `.zip`, month-prefixed where names repeat) and 4 methodology PDFs.
  - `hospital_enrollments/`: `Hospital_Enrollments_2026.09.29.csv` (current release only; 9,138 rows × 39 columns, national), `Hospital_Enrollments_Data_Dictionary.pdf`, `Hospital_Data_Guidance.pdf`.
- Unreadable files: none. **Encoding is mixed:** all 12 iQIES files are valid UTF-8, but 21 of the 27 QIES files and the Hospital Enrollments file contain Windows-1252 bytes (e.g. 0x96 en dash in "CAHABA MEDICAL CARE – GLEN OAK", 0xA0 no-break space, 0x98, 0xBF); analysis read them with `encoding="utf8-lossy"`. Decode QIES and Hospital Enrollments as Windows-1252 (check that non-ASCII names come out right).
- Year representation: no year column; the quarter is the release (file name differs every quarter, see the table below; quarter taken from each catalog version's temporal start date). Dates inside are `YYYYMMDD` strings in QIES (`CRTFCTN_DT`, `TRMNTN_EXPRTN_DT`, `CHOW_DT`) and in iQIES.
- Filename-to-data year offset: file names use publish month or quarter inconsistently (e.g. `ProviderOfService_iQIES_May2025.csv` is the 2025Q1 release, `..._Oct2025.csv` 2025Q3, `PQWB.POSQ.CLIA.DATA.MAR25.csv` is the 2025Q1 **QIES** release despite "CLIA" in its name — verified: 473 POS columns, 116,047 rows, CMS SHA-1 matched)
- Detail levels: facility (one row per CMS Certification Number, `PRVDR_NUM` / `prvdr_num`), national. Georgia = `STATE_CD` / `state_cd` "GA". County: `FIPS_STATE_CD` ("13") + `FIPS_CNTY_CD` (3 digits) and `SSA_CNTY_CD` (3 digits).
- Percentage scale: none (counts, codes, dates)
- Checksums generated: see File Checksums
- **Analyzed with polars `scan_csv` (lazy, all columns as strings) filtered to Georgia rows**, per file.

## Source Provenance

Copied from `_provenance.md`:

| File(s) | Source | URL | Retrieved (UTC) | Method |
|---------|--------|-----|-----------------|--------|
| qies/POS_OTHER_MAR20.csv | Provider of Services File - Quality Improvement and Evaluation System, 2020Q1 release (catalog version 2020-03-31, data-api id `8f6da2b1-f719-40c2-8f73-2b7ecb7fb42a`), national CSV as served | https://data.cms.gov/sites/default/files/2020-09/POS_OTHER_MAR20.csv | 2026-10-24 | scripted fetch |
| qies/Provider_of_Services_File_-_OTHER_-_June_2020.csv | Provider of Services File - Quality Improvement and Evaluation System, 2020Q2 release (catalog version 2020-06-30, data-api id `2b838529-336f-4204-99d0-49372db0b6b3`), national CSV as served | https://data.cms.gov/sites/default/files/2020-12/Provider_of_Services_File_-_OTHER_-_June_2020.csv | 2026-10-24 | scripted fetch |
| qies/pos_other_sep20.csv | Provider of Services File - Quality Improvement and Evaluation System, 2020Q3 release (catalog version 2020-09-30, data-api id `a68c674f-1edf-48e4-8aa0-94804b2766c2`), national CSV as served | https://data.cms.gov/sites/default/files/2020-12/pos_other_sep20.csv | 2026-10-24 | scripted fetch |
| qies/pos_other_Dec20.csv | Provider of Services File - Quality Improvement and Evaluation System, 2020Q4 release (catalog version 2020-12-30, data-api id `8a22778e-880b-484a-89fa-d24e1f2ab95e`), national CSV as served | https://data.cms.gov/sites/default/files/2021-01/pos_other_Dec20.csv | 2026-10-24 | scripted fetch |
| qies/provider_of_services_file_-_other_-_march_2021-2.csv | Provider of Services File - Quality Improvement and Evaluation System, 2021Q1 release (catalog version 2021-03-31, data-api id `50edc478-87ab-4741-ac65-b8f8720afa04`), national CSV as served | https://data.cms.gov/sites/default/files/2021-07/provider_of_services_file_-_other_-_march_2021-2.csv | 2026-10-24 | scripted fetch |
| qies/provider_of_services_file_hospital_non_hospital_facilities_2021_06_30.csv | Provider of Services File - Quality Improvement and Evaluation System, 2021Q2 release (catalog version 2021-06-30, data-api id `7744bb2f-5377-4bfe-9a6c-2ffd05f53038`), national CSV as served | https://data.cms.gov/sites/default/files/2021-07/provider_of_services_file_hospital_non_hospital_facilities_2021_06_30.csv | 2026-10-24 | scripted fetch |
| qies/POS_OTHER_SEP21.csv | Provider of Services File - Quality Improvement and Evaluation System, 2021Q3 release (catalog version 2021-09-30, data-api id `4cc3f12e-128a-45ed-b308-1629f5973ffe`), national CSV as served | https://data.cms.gov/sites/default/files/2021-10/316748e9-631b-4a66-8768-0b26f26e2a1f/POS_OTHER_SEP21.csv | 2026-10-24 | scripted fetch |
| qies/POS_OTHER_DEC21.csv | Provider of Services File - Quality Improvement and Evaluation System, 2021Q4 release (catalog version 2021-12-31, data-api id `3cc6ad89-5cc0-4071-91e1-2a91aff79975`), national CSV as served | https://data.cms.gov/sites/default/files/2022-01/7c42638e-cbe1-4b03-ada2-ab8d2879308d/POS_OTHER_DEC21.csv | 2026-10-24 | scripted fetch |
| qies/POS_OTHER_MAR22_0.csv | Provider of Services File - Quality Improvement and Evaluation System, 2022Q1 release (catalog version 2022-03-31, data-api id `729dc3af-2a2e-499d-aae7-52b52d426a9f`), national CSV as served | https://data.cms.gov/sites/default/files/2022-04/c8185a9d-9746-456b-a376-1cb093adaadd/POS_OTHER_MAR22_0.csv | 2026-10-24 | scripted fetch |
| qies/OTHER_Q2Y22.csv | Provider of Services File - Quality Improvement and Evaluation System, 2022Q2 release (catalog version 2022-06-30, data-api id `0cfbb461-c2b0-488c-9c3f-44ff05c7e842`), national CSV as served | https://data.cms.gov/sites/default/files/2022-07/cda4a332-4b06-4286-8fb8-09c05ca89002/OTHER_Q2Y22.csv | 2026-10-24 | scripted fetch |
| qies/OTHER_Q3Y22.csv | Provider of Services File - Quality Improvement and Evaluation System, 2022Q3 release (catalog version 2022-09-30, data-api id `48283c7d-337c-4f96-8099-59d364b73338`), national CSV as served | https://data.cms.gov/sites/default/files/2022-10/34be422b-af0d-4375-ae06-9faaaae1d2a9/OTHER_Q3Y22.csv | 2026-10-24 | scripted fetch |
| qies/POS_OTHER_DEC22.csv | Provider of Services File - Quality Improvement and Evaluation System, 2022Q4 release (catalog version 2022-12-31, data-api id `93a4e63f-23b0-4b1b-ab58-df813a0da582`), national CSV as served | https://data.cms.gov/sites/default/files/2023-01/77f97345-7163-4c5d-befd-f01935192b6d/POS_OTHER_DEC22.csv | 2026-10-24 | scripted fetch |
| qies/POS_OTHER_MAR23.csv | Provider of Services File - Quality Improvement and Evaluation System, 2023Q1 release (catalog version 2023-03-31, data-api id `204074e1-725e-477b-985a-e3191f4fa1a7`), national CSV as served | https://data.cms.gov/sites/default/files/2023-05/fc2836ec-8ef5-4a19-b0d5-d41465659723/POS_OTHER_MAR23.csv | 2026-10-24 | scripted fetch |
| qies/POS_OTHER_JUN23.csv | Provider of Services File - Quality Improvement and Evaluation System, 2023Q2 release (catalog version 2023-06-01, data-api id `7859bf89-7070-440c-811b-029ee1b0b610`), national CSV as served | https://data.cms.gov/sites/default/files/2023-07/5dd04a75-c10c-4fe9-a63b-ad8192d5c5b4/POS_OTHER_JUN23.csv | 2026-10-24 | scripted fetch |
| qies/POS_OTHER_Sep23.csv | Provider of Services File - Quality Improvement and Evaluation System, 2023Q3 release (catalog version 2023-09-01, data-api id `5a3121a9-9420-49e3-83c4-8f8b0970659b`), national CSV as served | https://data.cms.gov/sites/default/files/2023-10/d31888c4-2059-4283-9c6c-fd15a72c433a/POS_OTHER_Sep23.csv | 2026-10-24 | scripted fetch |
| qies/other_data_yr23.csv | Provider of Services File - Quality Improvement and Evaluation System, 2023Q4 release (catalog version 2023-12-31, data-api id `0208c2b3-d3c4-4009-a085-e91575e46ced`), national CSV as served | https://data.cms.gov/sites/default/files/2024-01/910b39e6-b254-4c60-821c-03e783764d94/other_data_yr23.csv | 2026-10-24 | scripted fetch |
| qies/other_data_mar24.csv | Provider of Services File - Quality Improvement and Evaluation System, 2024Q1 release (catalog version 2024-03-31, data-api id `1a4586e7-6ea8-427b-9eca-2aaf25f2fd12`), national CSV as served | https://data.cms.gov/sites/default/files/2024-04/771e0262-586e-44db-9364-fda207504088/other_data_mar24.csv | 2026-10-24 | scripted fetch |
| qies/other_data_Q2 2024.csv | Provider of Services File - Quality Improvement and Evaluation System, 2024Q2 release (catalog version 2024-04-01, data-api id `b3a134d0-6399-4809-9458-f02f3560e85a`), national CSV as served | https://data.cms.gov/sites/default/files/2024-07/33f48309-0441-48c1-81d2-b21e70090bcb/other_data_Q2%202024.csv | 2026-10-24 | scripted fetch |
| qies/other_data_Q3 2024.csv | Provider of Services File - Quality Improvement and Evaluation System, 2024Q3 release (catalog version 2024-09-01, data-api id `6b6a53a6-0020-4895-bdfe-c5a9f1733734`), national CSV as served | https://data.cms.gov/sites/default/files/2024-10/4f4eeaac-2766-4eec-a905-7ca6fe9866a3/other_data_Q3%202024.csv | 2026-10-24 | scripted fetch |
| qies/PQWB.POSQ.OTHER.DATA.DEC24.csv | Provider of Services File - Quality Improvement and Evaluation System, 2024Q4 release (catalog version 2024-12-02, data-api id `8143cbc7-484f-438b-9dfa-2e81d5d6a1ed`), national CSV as served | https://data.cms.gov/sites/default/files/2025-01/b5fb8b31-8e6e-41d0-8d73-8da1e2185ee2/PQWB.POSQ.OTHER.DATA.DEC24.csv | 2026-10-24 | scripted fetch |
| qies/PQWB.POSQ.CLIA.DATA.MAR25.csv | Provider of Services File - Quality Improvement and Evaluation System, 2025Q1 release (catalog version 2025-01-01, data-api id `315bbdac-3888-43d9-9012-a9a2e29ca179`), national CSV as served | https://data.cms.gov/sites/default/files/2025-04/52ac594d-c42d-4377-9c03-309d6a783dc4/PQWB.POSQ.CLIA.DATA.MAR25.csv | 2026-10-24 | scripted fetch |
| qies/Hospital_and_Other_data_Q2_2025.csv | Provider of Services File - Quality Improvement and Evaluation System, 2025Q2 release (catalog version 2025-04-02, data-api id `4bdd6342-510f-42fd-9a75-3068e84d80ec`), national CSV as served | https://data.cms.gov/sites/default/files/2025-08/ab6b6f06-c7e6-49f1-a93d-c4564dfa394f/Hospital_and_Other_data_Q2_2025.csv | 2026-10-24 | scripted fetch |
| qies/Hospital_and_other.DATA.Q3_2025.csv | Provider of Services File - Quality Improvement and Evaluation System, 2025Q3 release (catalog version 2025-07-01, data-api id `fcea79b8-8bf8-4181-a467-71436a60521c`), national CSV as served | https://data.cms.gov/sites/default/files/2025-12/bba35b60-e5ba-4660-8d0a-c9703192eca3/Hospital_and_other.DATA.Q3_2025.csv | 2026-10-24 | scripted fetch |
| qies/Hospital_and_other.DATA.Q4_2025.csv | Provider of Services File - Quality Improvement and Evaluation System, 2025Q4 release (catalog version 2025-10-01, data-api id `0769ae17-aee8-4a3d-975e-094c3c26785f`), national CSV as served | https://data.cms.gov/sites/default/files/2026-01/c500f848-83b3-4f29-a677-562243a2f23b/Hospital_and_other.DATA.Q4_2025.csv | 2026-10-24 | scripted fetch |
| qies/Hospital_and_other.DATA.Q1_2026.csv | Provider of Services File - Quality Improvement and Evaluation System, 2026Q1 release (catalog version 2026-01-01, data-api id `8495fd25-972c-470e-9f2f-94756cb2f8b3`), national CSV as served | https://data.cms.gov/sites/default/files/2026-04/8ff9bcf4-032e-4a6f-b1c1-d8f1c2e96885/Hospital_and_other.DATA.Q1_2026.csv | 2026-10-24 | scripted fetch |
| qies/Hospital_and_other.DATA.Q2_2026.csv | Provider of Services File - Quality Improvement and Evaluation System, 2026Q2 release (catalog version 2026-04-01, data-api id `bb342fae-b551-40fd-a738-e2e5878f3bbb`), national CSV as served | https://data.cms.gov/sites/default/files/2026-07/7780b4e3-4c4b-4811-8884-65ca23b7a4e8/Hospital_and_other.DATA.Q2_2026.csv | 2026-10-24 | scripted fetch |
| qies/Hospital_and_other.DATA.Q3_2026.csv | Provider of Services File - Quality Improvement and Evaluation System, 2026Q3 release (catalog version 2026-07-01, data-api id `b1e5b072-5e82-4e37-9bd6-de8708679935`), national CSV as served | https://data.cms.gov/sites/default/files/2026-10/e5a8afbb-a1f4-4d3b-bdb9-3968e194da0e/Hospital_and_other.DATA.Q3_2026.csv | 2026-10-24 | scripted fetch |
| qies/P.QWB.POSQ.OTHER.LAYOUT.MAR23.pdf | CMS document listed with the Provider of Services File - Quality Improvement and Evaluation System releases: POS File - QIES Data Dictionary | https://data.cms.gov/sites/default/files/2023-07/0ca58d5d-7914-4532-b22d-41741d3e6151/P.QWB.POSQ.OTHER.LAYOUT.MAR23.pdf | 2026-10-24 | scripted fetch |
| qies/Provider of Services File Methodology.pdf | CMS document listed with the Provider of Services File - Quality Improvement and Evaluation System releases: POS File - CLIA Methodology | https://data.cms.gov/sites/default/files/2020-12/Provider%20of%20Services%20File%20Methodology.pdf | 2026-10-24 | scripted fetch |
| qies/QIES POS methodology.pdf | CMS document listed with the Provider of Services File - Quality Improvement and Evaluation System releases: POS File - QIES Methodology (Current) | https://data.cms.gov/sites/default/files/2025-12/QIES%20POS%20methodology.pdf | 2026-10-24 | scripted fetch |
| iqies/Provider_of_Services_File_HHA_ASC_Hospices_iQiES_2023_Q4.csv | Provider of Services File - Internet Quality Improvement and Evaluation System, 2023Q4 release (catalog version 2023-12-31, data-api id `1540f41e-249d-4130-8da7-a2b488e8d165`), national CSV as served | https://data.cms.gov/sites/default/files/2024-03/dd671b87-e70b-47f2-86e1-efd5c372848f/Provider_of_Services_File_HHA_ASC_Hospices_iQiES_2023_Q4.csv | 2026-10-24 | scripted fetch |
| iqies/ProviderOfService_iQIES_Mar24.csv | Provider of Services File - Internet Quality Improvement and Evaluation System, 2024Q1 release (catalog version 2024-03-24, data-api id `5ebbce5b-fbc2-44c2-ab7d-e286ad4ae7d2`), national CSV as served | https://data.cms.gov/sites/default/files/2024-04/07df1751-1412-48a9-b912-d43d35a8b958/ProviderOfService_iQIES_Mar24.csv | 2026-10-24 | scripted fetch |
| iqies/iQIES HHA_HOSPICE_ASC_data Q2 2024.csv | Provider of Services File - Internet Quality Improvement and Evaluation System, 2024Q2 release (catalog version 2024-04-01, data-api id `3ba417c4-276c-4eda-aab0-f61d7f1d5062`), national CSV as served | https://data.cms.gov/sites/default/files/2024-07/b90d4c1c-f829-4a99-ae4d-9455ac737d73/iQIES%20HHA_HOSPICE_ASC_data%20Q2%202024.csv | 2026-10-24 | scripted fetch |
| iqies/iQIES HHA_HOSPICE_ASC_data Q3 2024.csv | Provider of Services File - Internet Quality Improvement and Evaluation System, 2024Q3 release (catalog version 2024-09-01, data-api id `6c56bf74-fc55-475b-89c1-4c9e11d7fac3`), national CSV as served | https://data.cms.gov/sites/default/files/2024-10/3dc6c654-92d0-43e9-af6c-71cc0ea871a4/iQIES%20HHA_HOSPICE_ASC_data%20Q3%202024.csv | 2026-10-24 | scripted fetch |
| iqies/iQIES HHA_HOSPICE_ASC_data Q4 2024.csv | Provider of Services File - Internet Quality Improvement and Evaluation System, 2024Q4 release (catalog version 2024-12-02, data-api id `8ee504fc-7e19-486e-937d-495ded2f7e62`), national CSV as served | https://data.cms.gov/sites/default/files/2025-01/bb6fa48f-a739-4655-b956-62c20d24cc34/iQIES%20HHA_HOSPICE_ASC_data%20Q4%202024.csv | 2026-10-24 | scripted fetch |
| iqies/ProviderOfService_iQIES_May2025.csv | Provider of Services File - Internet Quality Improvement and Evaluation System, 2025Q1 release (catalog version 2025-01-02, data-api id `591fe192-82fc-4a7c-b62f-3fe8598ed28d`), national CSV as served | https://data.cms.gov/sites/default/files/2025-05/39af6920-e19d-4a0d-94bf-9a56a0c8a565/ProviderOfService_iQIES_May2025.csv | 2026-10-24 | scripted fetch |
| iqies/POS_File_iQIES_HHA_ASC_and_Hospice_Providers_Q2_2025.csv | Provider of Services File - Internet Quality Improvement and Evaluation System, 2025Q2 release (catalog version 2025-04-01, data-api id `1ac9accd-5974-4fad-90eb-f3b8c093de34`), national CSV as served | https://data.cms.gov/sites/default/files/2025-07/960cbc13-d444-4227-9ff3-028a2a168999/POS_File_iQIES_HHA_ASC_and_Hospice_Providers_Q2_2025.csv | 2026-10-24 | scripted fetch |
| iqies/ProviderOfService_iQIES_Oct2025.csv | Provider of Services File - Internet Quality Improvement and Evaluation System, 2025Q3 release (catalog version 2025-07-01, data-api id `51a9fde4-cde5-4c60-b2e0-fb01faad34bc`), national CSV as served | https://data.cms.gov/sites/default/files/2025-12/4b384fb0-1682-4b17-b548-20257b15750d/ProviderOfService_iQIES_Oct2025.csv | 2026-10-24 | scripted fetch |
| iqies/POS_File_iQIES_Q4_2025.csv | Provider of Services File - Internet Quality Improvement and Evaluation System, 2025Q4 release (catalog version 2025-10-01, data-api id `b3f5bd56-a1a7-4e23-a3ae-214873a3fb1b`), national CSV as served | https://data.cms.gov/sites/default/files/2026-01/ae2f97b6-19d8-4d61-9f46-60c383369d64/POS_File_iQIES_Q4_2025.csv | 2026-10-24 | scripted fetch |
| iqies/POS_File_iQIES_Q1_2026.csv | Provider of Services File - Internet Quality Improvement and Evaluation System, 2026Q1 release (catalog version 2026-01-01, data-api id `1e749ee1-d04b-487c-b656-26d7759c76eb`), national CSV as served | https://data.cms.gov/sites/default/files/2026-04/90983850-6dfe-4886-9dfa-1a3890a655b3/POS_File_iQIES_Q1_2026.csv | 2026-10-24 | scripted fetch |
| iqies/POS_iQIES.DATA.Q2_2026.csv | Provider of Services File - Internet Quality Improvement and Evaluation System, 2026Q2 release (catalog version 2026-04-01, data-api id `00acb1d4-6832-4eae-bf28-93b902c3ac6c`), national CSV as served | https://data.cms.gov/sites/default/files/2026-08/9f345e2d-5199-4630-a08b-9b45581a9a2a/POS_iQIES.DATA.Q2_2026.csv | 2026-10-24 | scripted fetch |
| iqies/POS_iQIES.DATA.Q3_2026.csv | Provider of Services File - Internet Quality Improvement and Evaluation System, 2026Q3 release (catalog version 2026-07-01, data-api id `8b2c0a70-7e47-4b0f-a592-e51eb315cead`), national CSV as served | https://data.cms.gov/sites/default/files/2026-10/d7e32873-6bf0-4719-9048-376972900d5c/POS_iQIES.DATA.Q3_2026.csv | 2026-10-24 | scripted fetch |
| iqies/2025-01_iQIES POS Data Dictionary.zip | CMS document listed with the Provider of Services File - Internet Quality Improvement and Evaluation System releases: POS File iQIES for HHA, ASC, and Hospice Providers Data Dictionary Q3 2024-Q2 2025 | https://data.cms.gov/sites/default/files/2025-01/47cff7a0-5575-4a62-be85-ae72dcedf677/iQIES%20POS%20Data%20Dictionary.zip | 2026-10-24 | scripted fetch |
| iqies/IQIES POS File Methodology for HHA_ASC_Hospice Providers.pdf | CMS document listed with the Provider of Services File - Internet Quality Improvement and Evaluation System releases: POS File iQIES for HHA, ASC, and Hospice Providers Methodology Q4 2023-Q2 2025 | https://data.cms.gov/sites/default/files/2025-01/4a93c72d-e606-4fe9-add9-e1e7e24825a4/IQIES%20POS%20File%20Methodology%20for%20HHA_ASC_Hospice%20Providers.pdf | 2026-10-24 | scripted fetch |
| iqies/2025-07_iQIES POS Data Dictionary.zip | CMS document listed with the Provider of Services File - Internet Quality Improvement and Evaluation System releases: POS File iQIES for HHA, ASC, and Hospice Providers Data Dictionary Q3 2025 | https://data.cms.gov/sites/default/files/2025-07/b843f8fa-9883-4350-83d1-687daef85135/iQIES%20POS%20Data%20Dictionary.zip | 2026-10-24 | scripted fetch |
| iqies/2025-12_iQIES POS Data Dictionary.xlsx | CMS document listed with the Provider of Services File - Internet Quality Improvement and Evaluation System releases: POS File - iQIES Data Dictionary Q4 2025 | https://data.cms.gov/sites/default/files/2025-12/iQIES%20POS%20Data%20Dictionary.xlsx | 2026-10-24 | scripted fetch |
| iqies/2025-12_iQIES POS methodology.pdf | CMS document listed with the Provider of Services File - Internet Quality Improvement and Evaluation System releases: POS - iQIES Methodology Q3 2025 | https://data.cms.gov/sites/default/files/2025-12/ac7c5b51-857a-4abd-9f5b-53411638bf98/iQIES%20POS%20methodology.pdf | 2026-10-24 | scripted fetch |
| iqies/2026-01_iQIES POS methodology.pdf | CMS document listed with the Provider of Services File - Internet Quality Improvement and Evaluation System releases: POS - iQIES Methodology Q4 2025 | https://data.cms.gov/sites/default/files/2026-01/iQIES%20POS%20methodology.pdf | 2026-10-24 | scripted fetch |
| iqies/2026-04_iQIES POS Data Dictionary.xlsx | CMS document listed with the Provider of Services File - Internet Quality Improvement and Evaluation System releases: POS File - iQIES Data Dictionary Q1 2026 | https://data.cms.gov/sites/default/files/2026-04/d6257164-90fb-425e-a75e-3c6b75118ef5/iQIES%20POS%20Data%20Dictionary.xlsx | 2026-10-24 | scripted fetch |
| iqies/2026-03_iQIES POS methodology.pdf | CMS document listed with the Provider of Services File - Internet Quality Improvement and Evaluation System releases: POS - iQIES Methodology (Current) | https://data.cms.gov/sites/default/files/2026-03/iQIES%20POS%20methodology.pdf | 2026-10-24 | scripted fetch |
| iqies/iQIES POS Data Dictionary Jul2026.xlsx | CMS document listed with the Provider of Services File - Internet Quality Improvement and Evaluation System releases: POS File - iQIES Data Dictionary Q2 2026 | https://data.cms.gov/sites/default/files/2026-07/iQIES%20POS%20Data%20Dictionary%20Jul2026.xlsx | 2026-10-24 | scripted fetch |
| iqies/iQIES POS Data Dictionary Oct2026.xlsx | CMS document listed with the Provider of Services File - Internet Quality Improvement and Evaluation System releases: POS File - iQIES Data Dictionary (Current) | https://data.cms.gov/sites/default/files/2026-10/1fea27a3-7603-4fd2-bc2a-3e868934a9bf/iQIES%20POS%20Data%20Dictionary%20Oct2026.xlsx | 2026-10-24 | scripted fetch |
| hospital_enrollments/Hospital_Enrollments_2026.09.29.csv | Hospital Enrollments, current release (Hospital_Enrollments_2026.09.29.csv; series `f6f6505c-e8b0-4d57-b258-e2b94133aaf2`), national CSV as served | https://data.cms.gov/sites/default/files/2026-10/961708ac-2136-43cb-9587-ac64af23b6ab/Hospital_Enrollments_2026.09.29.csv | 2026-10-24 | scripted fetch |
| hospital_enrollments/Hospital_Enrollments_Data_Dictionary.pdf | CMS document listed with Hospital Enrollments: Hospital Enrollments Data Dictionary (Current) | https://data.cms.gov/sites/default/files/2026-07/Hospital_Enrollments_Data_Dictionary.pdf | 2026-10-24 | scripted fetch |
| hospital_enrollments/Hospital_Data_Guidance.pdf | CMS document listed with Hospital Enrollments: Hospital All Owners and Enrollments Data Guidance-6 | https://data.cms.gov/sites/default/files/2026-07/Hospital_Data_Guidance.pdf | 2026-10-24 | scripted fetch |

- **Listed on**: https://data.cms.gov/provider-characteristics/hospitals-and-other-facilities/provider-of-services-file-quality-improvement-and-evaluation-system ; https://data.cms.gov/provider-characteristics/hospitals-and-other-facilities/provider-of-services-file-internet-quality-improvement-and-evaluation-system ; https://data.cms.gov/provider-characteristics/hospitals-and-other-facilities/hospital-enrollments (release lists: https://data.cms.gov/data.json)
- **Coverage**: National facility rows. POS QIES and iQIES: every quarterly release from 2020 to the latest (iQIES starts with its first release); Hospital Enrollments: the current release only
- **Re-runnable**: existing files are skipped; pass `--force` to re-download.
- **Citation**: Centers for Medicare & Medicaid Services, Provider of Services File (QIES and iQIES) and Hospital Enrollments, data.cms.gov.
- `qies/`: Provider of Services File - Quality Improvement and Evaluation System (series `8ba0f9b4-9493-4aa0-9f82-44ea9468d1b5`), every quarterly release from 2020Q1 to 2026Q3 (27 files); each CSV was checked against the size and SHA-1 in its release's data-api `data-viewer` metadata.
- `iqies/`: Provider of Services File - Internet Quality Improvement and Evaluation System (series `086e48c4-87a6-4be1-8823-29e8da8f225b`), every quarterly release from 2023Q4 to 2026Q3 (12 files); each CSV was checked against the size and SHA-1 in its release's data-api `data-viewer` metadata.
- Release CSV URLs come from each release's `distribution` (`downloadURL`) in the data.cms.gov catalog https://data.cms.gov/data.json; the documents from each release's `https://data.cms.gov/data-api/v1/dataset-resources/{id}` list.
- Hospital Enrollments is a monthly snapshot without history in bronze: a re-run replaces the CSV with the then-current release.

## File Checksums

Generated: 2026-10-24 (copied from `_provenance.md`, which hashes every data file)

| File | SHA-256 |
|------|---------|
| hospital_enrollments/Hospital_Data_Guidance.pdf | e4dd56cdf75e8b0e506f73a93766d954c45f69be6830e25b99daa4d098b8d393 |
| hospital_enrollments/Hospital_Enrollments_2026.09.29.csv | 5f02975f05a043cc367c59fd1f8bee870264826173751ef81da61624e9e281a5 |
| hospital_enrollments/Hospital_Enrollments_Data_Dictionary.pdf | 51346e72ebe51a3273bd379fc02b2c195860975320321cfc9f1387ae3e9ad857 |
| iqies/2025-01_iQIES POS Data Dictionary.zip | 4944c3c3dd77b39aba5eabf3fa682dd629cf443d2a8564803e39dccdac324db0 |
| iqies/2025-07_iQIES POS Data Dictionary.zip | 3851ba197aa53f68bedde7ff3517e884c850163cbc5a8e35326d7fba8def6d84 |
| iqies/2025-12_iQIES POS Data Dictionary.xlsx | d2eac45000f2891cc4be35aba39014fdd06f32d56a3a760e61871bcb3a4e7d88 |
| iqies/2025-12_iQIES POS methodology.pdf | 4dfd8f8ab9f31c57760754f188f14a9da50a7e87a3a31366114ad78b945f319c |
| iqies/2026-01_iQIES POS methodology.pdf | ca88a476c91cdce20716a44b6439083b84c494e2acf1ecb94cac6663ad9bfb9e |
| iqies/2026-03_iQIES POS methodology.pdf | c60ce19e41638ff001b47593daf54881d718d6e974bbf544eadf3958d7c42d1c |
| iqies/2026-04_iQIES POS Data Dictionary.xlsx | 271be17e670003d001b2590f5fb541c977b85444926ba079da80d0b2b528c5fc |
| iqies/IQIES POS File Methodology for HHA_ASC_Hospice Providers.pdf | a06a77d9177a9cfc7e964f20c54573ea35bc56c8234eb7742e056f48e5e1581e |
| iqies/POS_File_iQIES_HHA_ASC_and_Hospice_Providers_Q2_2025.csv | 83ec95f81f638427f23b7aa275789a21317460bffb28900394cf32531cf7cb3e |
| iqies/POS_File_iQIES_Q1_2026.csv | 08bf2c75fe9a3793aa6ef93417ee04b2b2c4a72feb5dac0ade337b08c08f38b3 |
| iqies/POS_File_iQIES_Q4_2025.csv | 8bae9ae47f4f9095b0befcbf675873ca70929079314e0727027de0a56c1d2bc2 |
| iqies/POS_iQIES.DATA.Q2_2026.csv | 1ac790463c9d91ea4615ddfb76065184c3ad1878a766d0ecbe5aaa3be2410694 |
| iqies/POS_iQIES.DATA.Q3_2026.csv | 50b3fd74d88e08d2eaaf60e11a9230175acae0045b9fe9f803b91be8b8359dd2 |
| iqies/ProviderOfService_iQIES_Mar24.csv | 1b9f65ba3152dc8fc47dc85732fe23cd20b68ba53074b7fef40eed8a5e4aa8d1 |
| iqies/ProviderOfService_iQIES_May2025.csv | e6f23c4214b31b26cbf55cdfca5d92b2954a77f6b8047293109b1ed4f4b9a05d |
| iqies/ProviderOfService_iQIES_Oct2025.csv | ab90d76b8ffc5faf3dde7787226fb041851ba6dd44f741c69494adfb8e7324d6 |
| iqies/Provider_of_Services_File_HHA_ASC_Hospices_iQiES_2023_Q4.csv | c4b309e66c31c8e59bd7064e0e836240423b1025fc0c35d5aa803c10c018feda |
| iqies/iQIES HHA_HOSPICE_ASC_data Q2 2024.csv | bc9ba005606554cd3e56fceb9c997d4e1f4ea5d042c3337bc0e2bc224f8e69da |
| iqies/iQIES HHA_HOSPICE_ASC_data Q3 2024.csv | dc7d950c1d47029f914c9decf0b36bd084f960fefa76490b060d48d91370168f |
| iqies/iQIES HHA_HOSPICE_ASC_data Q4 2024.csv | afe8794b01fbfde913bfca9b3c71fd4853ea105f34bc87311ae14be0cb4dd04b |
| iqies/iQIES POS Data Dictionary Jul2026.xlsx | 73f3bd63ac1ab5b1c7ce96d55b105b8d5039452bb6c7c0ca9c87f29cc7b25fc0 |
| iqies/iQIES POS Data Dictionary Oct2026.xlsx | bf0fbff48927f8f7ab5cca6a346013b9bf1051ab6fdc08b9d00e391774b9605c |
| qies/Hospital_and_Other_data_Q2_2025.csv | 2a5908261f26fe9a1f7e583232ea7a40fa20d8cee90b469c2d8e890222dfe64b |
| qies/Hospital_and_other.DATA.Q1_2026.csv | dc6edee436a33d69771874fb2b2cf80d142343b653a4754f047cd33663608550 |
| qies/Hospital_and_other.DATA.Q2_2026.csv | bcfb9c680f02fdc05a4c82b90e434ad96bb52ea0a1f04eb424bb3dad5a9ffe3d |
| qies/Hospital_and_other.DATA.Q3_2025.csv | effc482c3be187f563bcb468434c09fc589b848bdb37cd238c77374daa414d75 |
| qies/Hospital_and_other.DATA.Q3_2026.csv | 8c83318826efc7de996811c22b67f5422ad639581e94830817645d5c0585bf7c |
| qies/Hospital_and_other.DATA.Q4_2025.csv | 32b84da5c1ec9737d9f62dc4e1d397e9c60b78051d971048d899a005c6b8841e |
| qies/OTHER_Q2Y22.csv | 4f00e31c9ef07d73a96fcb508e412012a8c932d4ec3230e886e4e120d9f0428e |
| qies/OTHER_Q3Y22.csv | e0af1cc9c25ba03d70253474eebc27f7b10167e518248db596e6df4259031058 |
| qies/P.QWB.POSQ.OTHER.LAYOUT.MAR23.pdf | 08291e4cd5d0221b1201d48be1d58a916af9ea4b608b90c4ebc5ae450ef1f4b7 |
| qies/POS_OTHER_DEC21.csv | 3e95662aad765481487441c9c5d4d079f6cba649064e3703b68f4bdda6f202c3 |
| qies/POS_OTHER_DEC22.csv | e8a5d43e0b138078b50a4b7469a9d5b2b6b2b109e6fe7c9009235cd9d09116c6 |
| qies/POS_OTHER_JUN23.csv | 7d2c8fc69a31fe412adea936928d4e8d42faab12c8286f387c0a0a5f2bc008fa |
| qies/POS_OTHER_MAR20.csv | eae7a21fdf6afde107a621b5dc390f1ec6cb99803d5a69db6d7505abe2b3406c |
| qies/POS_OTHER_MAR22_0.csv | abff6a97449d8096fa84407100cf53c75e769162712bb0f3c3d4bd456684e4b8 |
| qies/POS_OTHER_MAR23.csv | a25b5f7c463ed2e03e678755a150b280ab93d3270ded040a73123724abb7b30b |
| qies/POS_OTHER_SEP21.csv | 9b0d240f84c864f9a5d9a98802b314b4aa5feb9d9d364286b5fffb84f2b7b078 |
| qies/POS_OTHER_Sep23.csv | d72a0d0b5c1f892ae720bcd4af23e658cf1c1b40f878504776f2175989ee2ba5 |
| qies/PQWB.POSQ.CLIA.DATA.MAR25.csv | 075a412325f2995cb19eb39a3b0419b711bee8d1a03bc4834fe92056fdf89a7f |
| qies/PQWB.POSQ.OTHER.DATA.DEC24.csv | 25cbd95b347dfc92130d4a4a3bc7c79dc7bbd8fbd1a16fc294029f22e7bfcb09 |
| qies/Provider of Services File Methodology.pdf | a61f84fcf4f73e82b82fb39b45ff849c57546141a5cf8a628cd3fc9792e69786 |
| qies/Provider_of_Services_File_-_OTHER_-_June_2020.csv | 0f1089388953b222bc15417cecc1417531775fc90c471e7c87800de917922657 |
| qies/QIES POS methodology.pdf | 3f9c45bc360101b8ccb0d9107a912fd0f703e9ef7cf060028b35c29fee15705b |
| qies/other_data_Q2 2024.csv | e64078424ae00c35a226e73a341f7fbe99ea0c4e561012d65c3ac70765eaf9f8 |
| qies/other_data_Q3 2024.csv | d1ca73ef7e8757c621c5d3b3deef7d080f3c092d32a6897f5a5c6a90c38b2b64 |
| qies/other_data_mar24.csv | bb8096cf7d280b633ee6e30b42d40990e2d449e2c07164f08b6a466967377af4 |
| qies/other_data_yr23.csv | b284d7929be00b9418aeaa87fcee65c854231512784265a5bc95bf862963bb21 |
| qies/pos_other_Dec20.csv | 0095f8bab8498569b8465c7da5f2c419f1e437e49a0b8b6207b225c134006b05 |
| qies/pos_other_sep20.csv | bcbced614d6ba340d1c1e8b687e3e59e9fa770076f3a9bcc3739dac6cfa1103c |
| qies/provider_of_services_file_-_other_-_march_2021-2.csv | 6f55f4d144ee5f32cc5c992ebf697cfd4e471f8dbaa29ba5a586ca44bc922046 |
| qies/provider_of_services_file_hospital_non_hospital_facilities_2021_06_30.csv | 440127c3bb8d8ae087302c861b6dad293458164444948d4a43c3e0540f4cb666 |

## Summary

The CMS Provider of Services files: every Medicare/Medicaid-certified provider with CCN, name, address, county FIPS and SSA codes, provider category and subtype, certified beds (and bed counts by type), services, staffing counts, ownership type, accreditation, certification and termination dates and codes, change-of-ownership history, CBSA and urban/rural flag. Terminated providers stay in the files (with `PGM_TRMNTN_CD` ≠ 00). Quarterly snapshots allow counts of facilities and beds by county over time, including closures and conversions. Hospital Enrollments (PECOS) adds each hospital enrollment's NPI, organization type, practice location type, hospital subgroups and the **Rural Emergency Hospital conversion flag and date** with the prior CAH/hospital CCN.

### Which file carries which facility types (doc C6.5 / D1 asked to pin this down)

CMS has been moving provider types from the QIES file to the iQIES file quarter by quarter. A type appears in exactly one of the two files in a given quarter (checked on Georgia rows of every file):

| From quarter | In QIES (`qies/`, `PRVDR_CTGRY_CD`) | In iQIES (`iqies/`, `prvdr_type_id`) |
|---|---|---|
| 2020Q1–2023Q3 | all 18 categories: 01 Hospital, 02 SNF/NF dually certified, 03 SNF/NF distinct part, 04 SNF only, 05 Home Health Agency, 06 Psychiatric Residential Treatment Facility, 07 Portable X-Ray, 08 Outpatient PT/Speech Pathology, 09 ESRD facility, 10 Nursing Facility (Medicaid only), 11 ICF/IID, 12 Rural Health Clinic, 14 CORF, 15 Ambulatory Surgical Center, 16 Hospice, 17 Organ Procurement Organization, 19 Community Mental Health Center, 21 FQHC | (file does not exist yet) |
| 2023Q4 | HHA (05), ASC (15) and Hospice (16) leave QIES | 3 Home Health Agency, 11 Ambulatory Surgical Center, 12 Hospice |
| 2025Q3 | nursing homes (02, 03, 04, 10) leave QIES | + 20 Nursing Home (`prvdr_sbtyp_id` 16 SNF/NF dual, 17 SNF/NF distinct part, 18 SNF (Medicare) only, 19 NF (Medicaid) only) |
| 2026Q1 | 07, 08, 09, 11, 14, 17 leave QIES | + 5 Portable X-Ray, 6 Outpatient PT/SP, 7 ESRD facility, 8 ICF/IID, 10 CORF, 13 OPO |
| 2026Q3 (latest) | 06, 12, 19, 21 leave QIES; **only hospitals (01) remain** (355 GA rows, 180 active) | + 4, 9, 14, 15 — not yet in the Oct 2026 iQIES dictionary; by matching Georgia counts to the QIES categories they replaced: 4 PRTF (7/6 vs 7/6), 9 Rural Health Clinic (132/87 vs 375/91), 14 CMHC (13/10 vs 30/10), 15 FQHC (420/385 vs 444/381) — **inferred, confirm when CMS updates the dictionary** |

So Rural Health Clinics (doc C6.5: "87 active in 57 Georgia counties") are in QIES (category 12) through 2026Q2 and in iQIES (type 9 inferred, 87 active in GA) from 2026Q3; hospice and ASC are in iQIES from 2023Q4; dialysis (ESRD) moves to iQIES in 2026Q1. QIES category labels are from the QIES record layout (`P.QWB.POSQ.OTHER.LAYOUT.MAR23.pdf`: categories 01, 02, 04–12, 14–17, 19, 21 are named there; 03's label is inferred from the iQIES nursing-home subtypes); iQIES type labels from the Oct 2026 dictionary sheet M1, subtypes from sheet M12. Hospital subtypes (QIES `PRVDR_CTGRY_SBTYP_CD`, layout): 01 short term, 02 long term, 03 religious non-medical, 04 psychiatric, 05 rehabilitation, 06 children's, 07 distinct part psychiatric, 11 critical access, 20 transplant, 22–27 Medicaid-only hospital types, **28 Rural Emergency Hospital** (Georgia 2026Q3: Irwin County Hospital 110779 active, plus 110780 and 110781 with termination code 07).

Georgia rows / active rows (`PGM_TRMNTN_CD` = "00") per file:

QIES (`qies/`): Georgia rows / active (`PGM_TRMNTN_CD` = 00) by `PRVDR_CTGRY_CD`

| Quarter | national rows | GA rows | 01 | 02 | 03 | 04 | 05 | 06 | 07 | 08 | 09 | 10 | 11 | 12 | 14 | 15 | 16 | 17 | 19 | 21 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2020Q1 | 140,200 | 3,937 | 325/178 | 391/323 | 91/22 | 22/11 | 152/103 | 7/6 | 38/20 | 372/69 | 424/307 | 623/2 | 15/2 | 344/94 | 41/2 | 472/373 | 292/195 | 2/1 | 28/10 | 298/265 |
| 2020Q2 | 150,686 | 4,052 | 325/178 | 391/323 | 91/22 | 22/11 | 153/103 | 7/6 | 38/20 | 372/69 | 500/382 | 623/2 | 15/2 | 349/100 | 41/2 | 472/373 | 320/219 | 2/1 | 28/10 | 303/270 |
| 2020Q3 | 151,396 | 4,075 | 332/185 | 391/322 | 91/22 | 22/11 | 153/103 | 7/6 | 38/20 | 372/69 | 501/381 | 623/2 | 15/2 | 349/100 | 41/2 | 474/368 | 328/227 | 2/1 | 28/10 | 308/275 |
| 2020Q4 | 152,080 | 4,095 | 338/187 | 391/322 | 91/22 | 22/11 | 155/105 | 7/6 | 38/20 | 372/69 | 506/384 | 623/2 | 15/2 | 349/100 | 41/2 | 474/368 | 331/227 | 2/1 | 28/10 | 312/279 |
| 2021Q1 | 152,746 | 4,111 | 339/185 | 393/324 | 91/22 | 22/11 | 155/105 | 7/6 | 38/20 | 372/69 | 510/388 | 623/2 | 15/2 | 350/101 | 41/2 | 474/368 | 331/224 | 2/1 | 28/10 | 320/286 |
| 2021Q2 | 153,592 | 4,142 | 339/185 | 393/324 | 91/22 | 23/12 | 155/105 | 7/6 | 39/21 | 372/68 | 511/387 | 623/2 | 15/2 | 350/96 | 41/2 | 493/384 | 337/227 | 2/1 | 29/11 | 322/287 |
| 2021Q3 | 154,348 | 4,165 | 341/186 | 393/324 | 91/22 | 23/11 | 155/105 | 7/6 | 39/21 | 373/67 | 513/387 | 623/2 | 15/2 | 362/106 | 41/2 | 494/385 | 340/230 | 2/1 | 29/11 | 324/287 |
| 2021Q4 | 155,262 | 4,177 | 342/187 | 393/324 | 91/22 | 24/12 | 155/105 | 7/6 | 39/21 | 374/67 | 514/383 | 623/2 | 15/2 | 362/104 | 41/2 | 494/385 | 344/233 | 2/1 | 29/11 | 328/288 |
| 2022Q1 | 155,859 | 4,190 | 342/187 | 393/324 | 91/22 | 24/12 | 155/105 | 7/6 | 39/21 | 374/66 | 514/380 | 623/2 | 15/2 | 363/101 | 41/2 | 495/386 | 346/234 | 2/1 | 29/11 | 337/293 |
| 2022Q2 | 156,369 | 4,205 | 342/187 | 393/324 | 91/22 | 24/12 | 155/105 | 7/6 | 40/22 | 376/66 | 516/381 | 623/2 | 15/2 | 364/101 | 41/2 | 495/386 | 348/235 | 2/1 | 29/10 | 344/300 |
| 2022Q3 | 156,712 | 4,208 | 342/187 | 393/324 | 91/22 | 24/12 | 155/105 | 7/6 | 40/22 | 376/65 | 517/380 | 623/2 | 15/2 | 364/101 | 41/2 | 495/386 | 348/233 | 2/1 | 29/10 | 346/302 |
| 2022Q4 | 157,649 | 4,214 | 342/186 | 393/322 | 91/22 | 24/12 | 155/105 | 7/6 | 40/22 | 376/65 | 519/378 | 623/2 | 15/2 | 364/98 | 41/2 | 495/386 | 348/232 | 2/1 | 29/10 | 350/306 |
| 2023Q1 | 158,185 | 4,231 | 343/185 | 393/322 | 91/22 | 24/12 | 155/105 | 7/6 | 40/22 | 377/66 | 521/373 | 623/2 | 15/2 | 365/96 | 41/2 | 495/386 | 354/237 | 2/1 | 29/10 | 356/312 |
| 2023Q2 | 158,778 | 4,252 | 343/176 | 393/321 | 91/22 | 24/12 | 155/105 | 7/6 | 40/22 | 377/66 | 523/369 | 623/2 | 15/2 | 365/93 | 41/2 | 495/386 | 360/243 | 2/1 | 29/10 | 369/321 |
| 2023Q3 | 159,295 | 4,270 | 343/176 | 393/321 | 91/22 | 24/12 | 155/105 | 7/6 | 40/22 | 378/67 | 524/370 | 623/2 | 15/2 | 367/95 | 41/2 | 495/386 | 368/245 | 2/1 | 29/10 | 375/327 |
| 2023Q4 | 114,047 | 3,263 | 344/177 | 393/320 | 91/22 | 24/12 |  | 7/6 | 40/22 | 379/67 | 527/372 | 623/2 | 15/2 | 368/96 | 41/2 |  |  | 2/1 | 29/10 | 380/331 |
| 2024Q1 | 114,525 | 3,269 | 345/177 | 395/322 | 91/22 | 23/11 |  | 7/6 | 41/23 | 380/68 | 527/366 | 623/2 | 15/2 | 368/96 | 41/2 |  |  | 2/1 | 29/10 | 382/330 |
| 2024Q2 | 114,882 | 3,276 | 345/177 | 398/324 | 90/21 | 22/10 |  | 7/6 | 41/23 | 381/68 | 528/366 | 623/2 | 15/2 | 369/95 | 41/2 |  |  | 2/1 | 29/10 | 385/331 |
| 2024Q3 | 115,279 | 3,286 | 346/177 | 398/324 | 90/21 | 22/10 |  | 7/6 | 41/23 | 382/69 | 528/366 | 623/2 | 15/2 | 369/94 | 41/2 |  |  | 2/1 | 30/11 | 392/335 |
| 2024Q4 | 115,647 | 3,300 | 347/178 | 400/326 | 88/19 | 22/10 |  | 7/6 | 41/23 | 384/71 | 529/365 | 623/2 | 15/2 | 371/96 | 41/2 |  |  | 2/1 | 30/11 | 400/342 |
| 2025Q1 | 116,047 | 3,313 | 347/178 | 400/326 | 88/19 | 22/10 |  | 7/6 | 41/23 | 384/71 | 529/364 | 623/2 | 15/2 | 372/95 | 41/2 |  |  | 2/1 | 30/11 | 412/354 |
| 2025Q2 | 116,331 | 3,322 | 348/179 | 400/325 | 88/19 | 22/10 |  | 7/6 | 41/23 | 385/70 | 531/365 | 623/2 | 15/2 | 372/94 | 41/2 |  |  | 2/1 | 30/11 | 417/357 |
| 2025Q3 | 77,302 | 2,201 | 352/181 |  |  |  |  | 7/6 | 41/23 | 385/67 | 533/366 |  | 15/2 | 373/95 | 41/2 |  |  | 2/1 | 30/11 | 422/360 |
| 2025Q4 | 77,522 | 2,207 | 352/181 |  |  |  |  | 7/6 | 41/23 | 385/67 | 533/366 |  | 15/2 | 374/96 | 41/2 |  |  | 2/1 | 30/10 | 427/365 |
| 2026Q1 | 44,429 | 1,200 | 354/181 |  |  |  |  | 7/6 |  |  |  |  |  | 374/93 |  |  |  |  | 30/10 | 435/373 |
| 2026Q2 | 44,707 | 1,211 | 355/182 |  |  |  |  | 7/6 |  |  |  |  |  | 375/91 |  |  |  |  | 30/10 | 444/381 |
| 2026Q3 | 13,598 | 355 | 355/180 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |

iQIES (`iqies/`): Georgia rows / active (`pgm_trmntn_cd` = 00) by `prvdr_type_id`

| Quarter | national rows | GA rows | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 20 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2023Q4 | 38,415 | 938 | 146/0 |  |  |  |  |  |  |  | 463/0 | 329/0 |  |  |  |  |
| 2024Q1 | 38,822 | 953 | 147/103 |  |  |  |  |  |  |  | 473/411 | 333/250 |  |  |  |  |
| 2024Q2 | 39,017 | 964 | 147/103 |  |  |  |  |  |  |  | 480/418 | 337/253 |  |  |  |  |
| 2024Q3 | 39,359 | 970 | 147/103 |  |  |  |  |  |  |  | 483/419 | 340/254 |  |  |  |  |
| 2024Q4 | 39,612 | 979 | 147/103 |  |  |  |  |  |  |  | 488/421 | 344/255 |  |  |  |  |
| 2025Q1 | 40,014 | 989 | 149/105 |  |  |  |  |  |  |  | 493/423 | 347/256 |  |  |  |  |
| 2025Q2 | 40,259 | 994 | 149/104 |  |  |  |  |  |  |  | 495/423 | 350/257 |  |  |  |  |
| 2025Q3 | 57,671 | 1,383 | 150/104 |  |  |  |  |  |  |  | 497/422 | 355/260 |  |  |  | 381/356 |
| 2025Q4 | 58,001 | 1,389 | 150/105 |  |  |  |  |  |  |  | 497/422 | 360/264 | 1/1 |  |  | 381/356 |
| 2026Q1 | 77,283 | 1,945 | 150/105 |  | 25/23 | 88/66 | 433/366 | 2/2 |  | 2/2 | 502/424 | 360/261 | 1/1 |  |  | 382/356 |
| 2026Q2 | 77,564 | 1,951 | 150/105 |  | 25/23 | 88/65 | 434/362 | 2/2 |  | 2/2 | 505/424 | 362/261 | 1/1 |  |  | 382/356 |
| 2026Q3 | 100,334 | 2,532 | 150/104 | 7/6 | 25/23 | 88/61 | 435/363 | 2/2 | 132/87 | 2/2 | 508/414 | 367/262 | 1/1 | 13/10 | 420/385 | 382/356 |

Notes on the matrix: the iQIES file keeps only providers active or terminated after 2000-01-01 (methodology), while QIES keeps older terminations (e.g. 623 category-10 rows, 2 active), so row counts drop when a type moves even though active counts match. The 2023Q4 iQIES file has no "00" termination code (active providers have an empty `pgm_trmntn_cd`), so its active count shows 0: treat empty as active in that file. National QIES rows fall from ~159k (2023Q3) to 13,598 (2026Q3) as types move out.

## Measure-Family Assessment

- **Families found**: 1 fact family (plus the dimension)
- **Verdict**: SINGLE TOPIC for facts, plus the dimension (this directory is a dimension source first)

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | Certified facility in operation at the quarter's snapshot | derived: count of active CCNs; `CRTFD_BED_CNT` / `crtfd_bed_cnt` (and bed-type counts) | num_facilities (count), with certified beds as a same-event companion | `health/cms/certified_facilities_by_county` |
| — | (dimension) | CCN attributes: name, address, county FIPS, category/subtype, ownership, dates, termination code | — | `health_facilities` dimension (`data/gold/health/_dimensions/`) |

Hospital Enrollments feeds dimension attributes (REH conversion flag/date, prior CCN, organization type) only.

## Eras

### QIES (`qies/`): one era, 2020Q1–2026Q3, 473 columns (identical header in all 27 files)

Representative file: `Hospital_and_Other_data_Q2_2025.csv` (116,331 rows national; 3,322 Georgia). Key columns (layout PDF has all 473):

| Column | Description |
|--------|-------------|
| PRVDR_NUM | CCN (6 characters; e.g. "110001", federal "11035F") |
| FAC_NAME, ST_ADR, CITY_NAME, ZIP_CD, PHNE_NUM | Name, address, facility phone |
| STATE_CD, FIPS_STATE_CD, FIPS_CNTY_CD, SSA_STATE_CD, SSA_CNTY_CD, STATE_RGN_CD, RGN_CD | State and county codes (FIPS county 3 digits; combine with "13" for a 5-digit FIPS) |
| CBSA_CD, CBSA_URBN_RRL_IND | CBSA and urban/rural (U/R) |
| PRVDR_CTGRY_CD, PRVDR_CTGRY_SBTYP_CD | Provider category and subtype (codes above) |
| CRTFD_BED_CNT, BED_CNT and bed-type counts (e.g. ICFIID_BED_CNT, …), TOT_AFLTD_*_CNT | Beds and affiliated-provider counts |
| GNRL_CNTL_TYPE_CD | Ownership type (01 church, 02 private non-profit, 03 other, 04 private for-profit, 05 federal, 06 state, 07 local, 08 hospital district/authority, 09 physician ownership, 10 tribal) |
| PGM_TRMNTN_CD, TRMNTN_EXPRTN_DT | Termination code (00 active, 01 voluntary merger/closure, 02 voluntary reimbursement, 03 voluntary risk of involuntary, 04 voluntary other, 05 involuntary health/safety, 06 involuntary agreement, 07 other provider status change; 08+ CLIA only) and date |
| CRTFCTN_DT, ORGNL_PRTCPTN_DT, CHOW_CNT, CHOW_DT, CHOW_PRIOR_DT | Certification, original participation, change of ownership |
| CROSS_REF_PROVIDER_NUMBER | Linked CCN (e.g. a hospital-based unit's host) |
| ACRDTN_TYPE_CD, ACRDTN_EFCTV_DT, ACRDTN_EXPRTN_DT | Accreditation |
| service and staffing columns (…_SRVC_CD, …_CNT) | Services offered and staff counts (category-specific; 55 columns are empty for all Georgia rows in this file) |

Sample (Georgia hospitals, Q2 2025):

```
PRVDR_NUM=111328 | FAC_NAME=PHOEBE WORTH MEDICAL CENTER | PRVDR_CTGRY_CD=01 | PRVDR_CTGRY_SBTYP_CD=11 | FIPS_STATE_CD=13 | FIPS_CNTY_CD=321 | SSA_CNTY_CD=980 | CRTFD_BED_CNT=25 | PGM_TRMNTN_CD=00 | GNRL_CNTL_TYPE_CD=02 | CBSA_URBN_RRL_IND=U | CRTFCTN_DT=20030925
PRVDR_NUM=110220 | FAC_NAME=COLUMBUS SPECIALTY HOSPITAL INC | PRVDR_CTGRY_CD=01 | PRVDR_CTGRY_SBTYP_CD=01 | FIPS_CNTY_CD=215 | CRTFD_BED_CNT=30 | PGM_TRMNTN_CD=07 | TRMNTN_EXPRTN_DT=20031231
PRVDR_NUM=11035F | FAC_NAME=US ARMY HOSP | PRVDR_CTGRY_CD=01 | PRVDR_CTGRY_SBTYP_CD= | FIPS_CNTY_CD=179 | CRTFD_BED_CNT=40 | PGM_TRMNTN_CD=00 | CRTFCTN_DT=19910301
```

Statistics / nulls (Georgia, Q2 2025): `FIPS_STATE_CD` "13" on 3,318 rows, null on 4; `FIPS_CNTY_CD` 3 characters on 3,318 (159 distinct counties), null on 4; `SSA_CNTY_CD` null on 2. Active hospitals' certified beds 0–1,644. `PGM_TRMNTN_CD`: 00 (1,466), 01 (822), 07 (756), 04 (228), 05 (38), 03 (8), 02 (3), 06 (1). Active Georgia hospitals by subtype: 01 (95), 11 (30), 04 (13), 02 (11), 05 (11), empty (10, federal), 20 (4), 28 (3), 06 (2).

Categorical columns: `PRVDR_CTGRY_CD` and `PGM_TRMNTN_CD` as above (full per-quarter counts in the matrix); `CBSA_URBN_RRL_IND` U/R; `GNRL_CNTL_TYPE_CD` codes 01–10.

### iQIES (`iqies/`): six column eras

| Era | Releases | Columns | Change |
|---|---|---|---|
| 1 | 2023Q4 | 102 | first file (HHA, ASC, hospice); `gnrl_cntl_type_cd` |
| 2 | 2024Q1 | 102 | `gnrl_cntl_type_cd` replaced by `control_type` |
| 3 | 2024Q2–2025Q1 | 103 | + `hospice_type`; from 2024Q4 every non-applicable cell is the text "Not Applicable" and missing data "Not Available" (methodology) |
| 4 | 2025Q2 | 104 | + `procedure_room_cnt` |
| 5 | 2025Q3–2025Q4 | 130 | + 26 nursing-home columns (`bed_cnt`, `crtfd_bed_cnt`, `mdcr_snf_bed_cnt`, `mdcr_mdcd_snf_bed_cnt`, `alzhmr_bed_cnt`, `isCCRC`, `mlt_fac_org_name`, `fax_phne_num`, …) |
| 6 | 2026Q1–2026Q2 | 182 | + 52 ESRD/OPT/ICF/CORF columns (`esrd_ntwrk_num`, `dlys_stn_cnt`, `icfiid_bed_cnt`, staffing switches, …) |
| 7 | 2026Q3 | 186 | + `fed_fundd_fqhc_sw`, `fqhc_aprvd_rhc_sw`, `nrs_prctnr_cnt`, `physn_astnt_cnt` |

Column names are lower-case versions of the QIES names (`prvdr_num`, `fac_name`, `state_cd`, `fips_cnty_cd`, `ssa_cnty_cd`, `crtfd_bed_cnt`, `pgm_trmntn_cd`, …) except the category: iQIES uses `prvdr_type_id` / `prvdr_sbtyp_id` (different code lists) and adds `fed_crtfctn_stus_id` / `fed_crtfctn_stus_name` (Certified / Terminated), `processing_date`.

Representative file `POS_iQIES.DATA.Q3_2026.csv` (100,334 rows national; 2,532 Georgia): `fips_state_cd` "13" on 2,510 and "Not Available" on 22 (their `fips_cnty_cd` is the 13-character "Not Available"); 153 columns contain "Not Applicable" (338,076 Georgia cells), "Not Available" in 18,045 cells; `fed_crtfctn_stus_name`: Certified (2,076), Terminated (456); `pgm_trmntn_cd`: 00 (2,076), 01 (429), 05 (12), 04 (11), 07 (2), 06 (1), "Not Available" (1); nursing-home subtypes (type 20): 16 (344), 17 (19), 18 (14), 19 (5).

```
prvdr_num=11C0001073 | fac_name=MIDTOWN UROLOGY SURGICAL CENTER | prvdr_type_id=11 | prvdr_sbtyp_id=Not Applicable | fips_cnty_cd=121 | crtfd_bed_cnt=Not Applicable | pgm_trmntn_cd=00 | fed_crtfctn_stus_name=Certified
prvdr_num=851015 | fac_name=COASTAL COMMUNITY HEALTH-DARIEN | prvdr_type_id=15 | fips_cnty_cd=191 | pgm_trmntn_cd=00 | fed_crtfctn_stus_name=Certified
prvdr_num=11C0001427 | fac_name=SURGICARE GWINNETT | prvdr_type_id=11 | fips_cnty_cd=135 | pgm_trmntn_cd=01 | fed_crtfctn_stus_name=Terminated
```

ASC CCNs in iQIES are 10 characters ("11C0001073").

### Hospital Enrollments (`hospital_enrollments/`): current release 2026-09-29, 39 columns

Columns: ENROLLMENT ID, ENROLLMENT STATE, PROVIDER TYPE CODE, PROVIDER TYPE TEXT, NPI, MULTIPLE NPI FLAG, CCN, ASSOCIATE ID, ORGANIZATION NAME, DOING BUSINESS AS NAME, INCORPORATION DATE, INCORPORATION STATE, ORGANIZATION TYPE STRUCTURE, ORGANIZATION OTHER TYPE TEXT, PROPRIETARY NONPROFIT, ADDRESS LINE 1, ADDRESS LINE 2, CITY, STATE, ZIP CODE, PRACTICE LOCATION TYPE, LOCATION OTHER TYPE TEXT, 13 `SUBGROUP - …` Y/N flags (GENERAL, ACUTE CARE, ALCOHOL DRUG, CHILDRENS, LONG-TERM, PSYCHIATRIC, REHABILITATION, SHORT-TERM, SWING-BED APPROVED, PSYCHIATRIC UNIT, REHABILITATION UNIT, SPECIALTY HOSPITAL, OTHER) + SUBGROUP - OTHER TEXT, REH CONVERSION FLAG, REH CONVERSION DATE, CAH OR HOSPITAL CCN. Organization-level data only (no individuals' names or phones).

Georgia (264 rows, 264 CCNs): PROVIDER TYPE TEXT "PART A PROVIDER - HOSPITAL" (197, code 00-09), "…CRITICAL ACCESS HOSPITAL" (66, 00-85), "…RURAL EMERGENCY HOSPITAL (REH)" (1, 00-24); REH CONVERSION FLAG N (263), Y (1: Irwin County Hospital, CCN 110779, converted 03/23/2023 from CCN 110130); national Y = 57. PROPRIETARY NONPROFIT N (192), P (61), D (11); ORGANIZATION TYPE STRUCTURE CORPORATION (129), LLC (68), OTHER (54), GOVERNMENT (8), PARTNERSHIP (4), NOT SELECTED (1); PRACTICE LOCATION TYPE MAIN/PRIMARY HOSPITAL LOCATION (120), OTHER HOSPITAL PRACTICE LOCATION (53), HOSPITAL SWING-BED UNIT (36), HOSPITAL PSYCHIATRIC UNIT (24), HOSPITAL REHABILITATION UNIT (20), empty (10), OPT EXTENSION SITE (1). Hospital units carry their own CCNs: third character S psychiatric unit, T rehabilitation unit, U/Z swing-bed unit (e.g. "11T003", "11U129"). Nulls: DOING BUSINESS AS NAME 53, INCORPORATION DATE 86, INCORPORATION STATE 81, REH CONVERSION DATE / CAH OR HOSPITAL CCN 263.

#### Suppression Markers

| File | Values |
|------|--------|
| QIES | none (empty fields) |
| iQIES (2024Q4 on) | "Not Applicable" (field not used by the provider type), "Not Available" (no data) in any column, including FIPS codes |

## ETL Considerations

- **Read both files every quarter** and union them by CCN: a provider type is in QIES or iQIES depending on the quarter (table above). Map QIES `PRVDR_CTGRY_CD` and iQIES `prvdr_type_id` (+ subtypes) to one facility-type vocabulary; confirm iQIES codes 4, 9, 14, 15 when CMS documents them.
- Active = termination code "00" (QIES and iQIES; empty in the 2023Q4 iQIES file). Terminated providers stay in the files with their termination date — use them for closures.
- County FIPS = "13" + `FIPS_CNTY_CD`; a few rows lack FIPS (4 QIES GA rows in Q2 2025; 22 iQIES GA rows in 2026Q3 with "Not Available") — fall back to `SSA_CNTY_CD` (SSA→FIPS crosswalk) or ZIP.
- iQIES text markers ("Not Applicable"/"Not Available") must become NULL before casting; QIES uses empty fields.
- Decode QIES and Hospital Enrollments CSVs as Windows-1252 (see Overview); a strict UTF-8 read fails.
- CCN formats differ by type (6 characters; "F" federal hospitals; "T/S/U" hospital units; 10-character ASC numbers in iQIES).
- File names are irregular and not chronological; the downloader names each file's quarter in `_provenance.md` (catalog temporal start). Transforms should take the quarter from provenance or a fixed map, not parse names.
- Hospital Enrollments is a current snapshot only (no history in bronze): the REH flag history comes from the POS subtype 28 rows over the quarters.
- `qies/Provider of Services File Methodology.pdf` is CMS's CLIA methodology text mislisted with QIES releases; ignore it for this file.

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| PRVDR_NUM / prvdr_num | fact_key / dimension PK | ccn | `health_facilities` PK |
| (release quarter) | fact_key | year + quarter | from provenance |
| FIPS_STATE_CD + FIPS_CNTY_CD / fips_* | fact_key | county_fips | 5-digit |
| PRVDR_CTGRY_CD, PRVDR_CTGRY_SBTYP_CD / prvdr_type_id, prvdr_sbtyp_id | fact_categorical + dimension_attribute | facility_type, facility_subtype | harmonized vocabulary |
| CRTFD_BED_CNT / crtfd_bed_cnt | fact_metric | num_certified_beds | count |
| (derived) | fact_metric | num_facilities | key metric: active CCNs |
| PGM_TRMNTN_CD, TRMNTN_EXPRTN_DT / pgm_trmntn_cd, fed_crtfctn_stus_name | dimension_attribute / filter | termination_code, termination_date | active filter |
| FAC_NAME, ST_ADR, CITY_NAME, ZIP_CD, SSA_*, CBSA_*, GNRL_CNTL_TYPE_CD / control_type, CRTFCTN_DT, CHOW_*, CROSS_REF_PROVIDER_NUMBER, ACRDTN_* | dimension_attribute | — | facility dimension |
| PHNE_NUM, fax_phne_num | not_in_gold | — | facility phone/fax |
| service / staffing / bed-type columns | dimension_attribute or not_in_gold | — | case by case |
| Hospital Enrollments CCN, REH CONVERSION FLAG/DATE, CAH OR HOSPITAL CCN, ORGANIZATION TYPE STRUCTURE, PROPRIETARY NONPROFIT | dimension_attribute | reh_conversion_date, prior_ccn, … | dimension |
| Hospital Enrollments NPI, ENROLLMENT ID, ASSOCIATE ID, names, addresses | not_in_gold / dimension_attribute | — | ids |

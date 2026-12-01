# nursing_home_staffing — Bronze Data Structure

## Overview

- Topic: nursing_home_staffing (D5 in `docs/health-data-sources.md`)
- Source: cms (data.cms.gov, "Payroll Based Journal Daily Nurse Staffing", series `7e0d53ba-8f02-4c66-98a5-14a1c997c50d`; one dataset version per quarter)
- Files (295 data files, 771 MB): for each of 37 quarters 2017Q1–2026Q1, the Georgia rows as data-API pages of up to 5,000 rows (`pbj_daily_nurse_staffing_{YYYYQn}_ga_p001.json` …, 5–7 pages a quarter, 256 pages in all) and the release's `data-viewer` metadata (`pbj_daily_nurse_staffing_{YYYYQn}_meta.json`: national file name, columns, size, SHA-1); plus `Payroll Based Journal Daily Nursing Staffing Data Dictionary.pdf` (06/02/2023) and `PBJ_PUF_Documentation_July_2023.pdf` (methodology).
- Latest quarter: 2026Q1 (released 2026-06; the doc's "2017Q1–2026Q1" holds; no 2026Q2 release yet on 2026-10-24).
- Unreadable files: none. Each page is a JSON array of row objects, all values strings.
- Year representation: `CY_Qtr` / `cy_qtr` ("2026Q1") and `WorkDate` / `workdate` (`YYYYMMDD`) on every row; the quarter is also in the file name. Each quarter's dates match its label (checked).
- Filename-to-data year offset: same (file quarter = `CY_Qtr`)
- Detail levels: nursing home × day (keyed by `PROVNUM` = CCN, 6 digits). County: `COUNTY_FIPS` (3 digits, state part omitted) and `COUNTY_NAME`.
- Percentage scale: none (hours and resident counts)
- Checksums generated: see File Checksums

## Source Provenance

Copied from `_provenance.md`:

| File(s) | Source | URL | Retrieved (UTC) | Method |
|---------|--------|-----|-----------------|--------|
| pbj_daily_nurse_staffing_2017Q1_ga_p???.json | Payroll Based Journal Daily Nurse Staffing, 2017Q1 release (catalog version 2017-03-31; `PBJ_Nurse_2017_Q1_afnb-m6tn.csv`), Georgia rows, API pages of 5000 rows, as served | https://data.cms.gov/data-api/v1/dataset/9e445238-71ea-4101-a560-56b4b7871f8a/data?filter[state]=GA&size=5000&offset={0,5000,...} | 2026-10-24 | scripted fetch, data.cms.gov data API (Georgia filter) |
| pbj_daily_nurse_staffing_2017Q1_meta.json | The 2017Q1 release's data-viewer metadata (file name, columns, types, size and SHA-1 of the national CSV), as served | https://data.cms.gov/data-api/v1/dataset/9e445238-71ea-4101-a560-56b4b7871f8a/data-viewer?size=0 | 2026-10-24 | scripted fetch |
| pbj_daily_nurse_staffing_2017Q2_ga_p???.json | Payroll Based Journal Daily Nurse Staffing, 2017Q2 release (catalog version 2017-06-30; `PBJ_Nurse_2017_Q2_utrm-5phx.csv`), Georgia rows, API pages of 5000 rows, as served | https://data.cms.gov/data-api/v1/dataset/2d40353c-3ea1-4200-9e88-630b9a703a05/data?filter[state]=GA&size=5000&offset={0,5000,...} | 2026-10-24 | scripted fetch, data.cms.gov data API (Georgia filter) |
| pbj_daily_nurse_staffing_2017Q2_meta.json | The 2017Q2 release's data-viewer metadata (file name, columns, types, size and SHA-1 of the national CSV), as served | https://data.cms.gov/data-api/v1/dataset/2d40353c-3ea1-4200-9e88-630b9a703a05/data-viewer?size=0 | 2026-10-24 | scripted fetch |
| pbj_daily_nurse_staffing_2017Q3_ga_p???.json | Payroll Based Journal Daily Nurse Staffing, 2017Q3 release (catalog version 2017-09-30; `PBJ_Nurse_2017_Q3_bpnu-uej3.csv`), Georgia rows, API pages of 5000 rows, as served | https://data.cms.gov/data-api/v1/dataset/ef33699d-8891-4943-89e7-7db02b43613e/data?filter[state]=GA&size=5000&offset={0,5000,...} | 2026-10-24 | scripted fetch, data.cms.gov data API (Georgia filter) |
| pbj_daily_nurse_staffing_2017Q3_meta.json | The 2017Q3 release's data-viewer metadata (file name, columns, types, size and SHA-1 of the national CSV), as served | https://data.cms.gov/data-api/v1/dataset/ef33699d-8891-4943-89e7-7db02b43613e/data-viewer?size=0 | 2026-10-24 | scripted fetch |
| pbj_daily_nurse_staffing_2017Q4_ga_p???.json | Payroll Based Journal Daily Nurse Staffing, 2017Q4 release (catalog version 2017-12-31; `PBJ_Nurse_2017_Q4_4z4g-bf8w.csv`), Georgia rows, API pages of 5000 rows, as served | https://data.cms.gov/data-api/v1/dataset/88f0d985-21b8-4c07-899d-f0c7600d6aaa/data?filter[state]=GA&size=5000&offset={0,5000,...} | 2026-10-24 | scripted fetch, data.cms.gov data API (Georgia filter) |
| pbj_daily_nurse_staffing_2017Q4_meta.json | The 2017Q4 release's data-viewer metadata (file name, columns, types, size and SHA-1 of the national CSV), as served | https://data.cms.gov/data-api/v1/dataset/88f0d985-21b8-4c07-899d-f0c7600d6aaa/data-viewer?size=0 | 2026-10-24 | scripted fetch |
| pbj_daily_nurse_staffing_2018Q1_ga_p???.json | Payroll Based Journal Daily Nurse Staffing, 2018Q1 release (catalog version 2018-03-31; `PBJ_dailynursestaffing_CY2018Q1.csv`), Georgia rows, API pages of 5000 rows, as served | https://data.cms.gov/data-api/v1/dataset/e07ea294-06eb-4a9b-9d01-a6631cd1d630/data?filter[STATE]=GA&size=5000&offset={0,5000,...} | 2026-10-24 | scripted fetch, data.cms.gov data API (Georgia filter) |
| pbj_daily_nurse_staffing_2018Q1_meta.json | The 2018Q1 release's data-viewer metadata (file name, columns, types, size and SHA-1 of the national CSV), as served | https://data.cms.gov/data-api/v1/dataset/e07ea294-06eb-4a9b-9d01-a6631cd1d630/data-viewer?size=0 | 2026-10-24 | scripted fetch |
| pbj_daily_nurse_staffing_2018Q2_ga_p???.json | Payroll Based Journal Daily Nurse Staffing, 2018Q2 release (catalog version 2018-06-30; `PBJ_dailynursestaffing_CY2018Q2.csv`), Georgia rows, API pages of 5000 rows, as served | https://data.cms.gov/data-api/v1/dataset/77a7052f-e0b0-4735-bc38-912b79c67c5f/data?filter[STATE]=GA&size=5000&offset={0,5000,...} | 2026-10-24 | scripted fetch, data.cms.gov data API (Georgia filter) |
| pbj_daily_nurse_staffing_2018Q2_meta.json | The 2018Q2 release's data-viewer metadata (file name, columns, types, size and SHA-1 of the national CSV), as served | https://data.cms.gov/data-api/v1/dataset/77a7052f-e0b0-4735-bc38-912b79c67c5f/data-viewer?size=0 | 2026-10-24 | scripted fetch |
| pbj_daily_nurse_staffing_2018Q3_ga_p???.json | Payroll Based Journal Daily Nurse Staffing, 2018Q3 release (catalog version 2018-09-30; `PBJ_dailynursestaffing_CY2018Q3.csv`), Georgia rows, API pages of 5000 rows, as served | https://data.cms.gov/data-api/v1/dataset/ef50b53a-6f1a-4d0e-9322-ed05fd48adc4/data?filter[STATE]=GA&size=5000&offset={0,5000,...} | 2026-10-24 | scripted fetch, data.cms.gov data API (Georgia filter) |
| pbj_daily_nurse_staffing_2018Q3_meta.json | The 2018Q3 release's data-viewer metadata (file name, columns, types, size and SHA-1 of the national CSV), as served | https://data.cms.gov/data-api/v1/dataset/ef50b53a-6f1a-4d0e-9322-ed05fd48adc4/data-viewer?size=0 | 2026-10-24 | scripted fetch |
| pbj_daily_nurse_staffing_2018Q4_ga_p???.json | Payroll Based Journal Daily Nurse Staffing, 2018Q4 release (catalog version 2018-12-13; `PBJ_Nurse_2018_Q4_kiqr-gzba.csv`), Georgia rows, API pages of 5000 rows, as served | https://data.cms.gov/data-api/v1/dataset/b63f6abb-dc58-48ca-98a1-7081c485b39e/data?filter[state]=GA&size=5000&offset={0,5000,...} | 2026-10-24 | scripted fetch, data.cms.gov data API (Georgia filter) |
| pbj_daily_nurse_staffing_2018Q4_meta.json | The 2018Q4 release's data-viewer metadata (file name, columns, types, size and SHA-1 of the national CSV), as served | https://data.cms.gov/data-api/v1/dataset/b63f6abb-dc58-48ca-98a1-7081c485b39e/data-viewer?size=0 | 2026-10-24 | scripted fetch |
| pbj_daily_nurse_staffing_2019Q1_ga_p???.json | Payroll Based Journal Daily Nurse Staffing, 2019Q1 release (catalog version 2019-03-13; `PBJ_Nurse_2019_Q1_aayb-gfzp.csv`), Georgia rows, API pages of 5000 rows, as served | https://data.cms.gov/data-api/v1/dataset/a1ab6217-d261-4f3c-b1c7-d5ac29d2628f/data?filter[state]=GA&size=5000&offset={0,5000,...} | 2026-10-24 | scripted fetch, data.cms.gov data API (Georgia filter) |
| pbj_daily_nurse_staffing_2019Q1_meta.json | The 2019Q1 release's data-viewer metadata (file name, columns, types, size and SHA-1 of the national CSV), as served | https://data.cms.gov/data-api/v1/dataset/a1ab6217-d261-4f3c-b1c7-d5ac29d2628f/data-viewer?size=0 | 2026-10-24 | scripted fetch |
| pbj_daily_nurse_staffing_2019Q2_ga_p???.json | Payroll Based Journal Daily Nurse Staffing, 2019Q2 release (catalog version 2019-06-30; `PBJ_Nurse_2019_Q2_4juw-fxcf.csv`), Georgia rows, API pages of 5000 rows, as served | https://data.cms.gov/data-api/v1/dataset/f92c9237-d7d7-4747-b1c8-e8070d044bcc/data?filter[state]=GA&size=5000&offset={0,5000,...} | 2026-10-24 | scripted fetch, data.cms.gov data API (Georgia filter) |
| pbj_daily_nurse_staffing_2019Q2_meta.json | The 2019Q2 release's data-viewer metadata (file name, columns, types, size and SHA-1 of the national CSV), as served | https://data.cms.gov/data-api/v1/dataset/f92c9237-d7d7-4747-b1c8-e8070d044bcc/data-viewer?size=0 | 2026-10-24 | scripted fetch |
| pbj_daily_nurse_staffing_2019Q3_ga_p???.json | Payroll Based Journal Daily Nurse Staffing, 2019Q3 release (catalog version 2019-09-30; `PBJ_Nurse_2019_Q3_rqet-pmzi.csv`), Georgia rows, API pages of 5000 rows, as served | https://data.cms.gov/data-api/v1/dataset/d8e71c8a-19f2-484e-951b-deba329e7197/data?filter[state]=GA&size=5000&offset={0,5000,...} | 2026-10-24 | scripted fetch, data.cms.gov data API (Georgia filter) |
| pbj_daily_nurse_staffing_2019Q3_meta.json | The 2019Q3 release's data-viewer metadata (file name, columns, types, size and SHA-1 of the national CSV), as served | https://data.cms.gov/data-api/v1/dataset/d8e71c8a-19f2-484e-951b-deba329e7197/data-viewer?size=0 | 2026-10-24 | scripted fetch |
| pbj_daily_nurse_staffing_2019Q4_ga_p???.json | Payroll Based Journal Daily Nurse Staffing, 2019Q4 release (catalog version 2019-12-31; `PBJ_Nurse_2019_Q4_iwq5-t3v2.csv`), Georgia rows, API pages of 5000 rows, as served | https://data.cms.gov/data-api/v1/dataset/c90dd8a4-8f97-4b56-b756-4ec09c9bb034/data?filter[state]=GA&size=5000&offset={0,5000,...} | 2026-10-24 | scripted fetch, data.cms.gov data API (Georgia filter) |
| pbj_daily_nurse_staffing_2019Q4_meta.json | The 2019Q4 release's data-viewer metadata (file name, columns, types, size and SHA-1 of the national CSV), as served | https://data.cms.gov/data-api/v1/dataset/c90dd8a4-8f97-4b56-b756-4ec09c9bb034/data-viewer?size=0 | 2026-10-24 | scripted fetch |
| pbj_daily_nurse_staffing_2020Q1_ga_p???.json | Payroll Based Journal Daily Nurse Staffing, 2020Q1 release (catalog version 2020-03-31; `PBJ_dailynursestaffing_CY2020Q1.csv`), Georgia rows, API pages of 5000 rows, as served | https://data.cms.gov/data-api/v1/dataset/c58e3bc9-a27c-4540-aec7-24153fc5b115/data?filter[STATE]=GA&size=5000&offset={0,5000,...} | 2026-10-24 | scripted fetch, data.cms.gov data API (Georgia filter) |
| pbj_daily_nurse_staffing_2020Q1_meta.json | The 2020Q1 release's data-viewer metadata (file name, columns, types, size and SHA-1 of the national CSV), as served | https://data.cms.gov/data-api/v1/dataset/c58e3bc9-a27c-4540-aec7-24153fc5b115/data-viewer?size=0 | 2026-10-24 | scripted fetch |
| pbj_daily_nurse_staffing_2020Q2_ga_p???.json | Payroll Based Journal Daily Nurse Staffing, 2020Q2 release (catalog version 2020-06-30; `PBJ_Nurse_Q2_2020_ym5d-ceq8.csv`), Georgia rows, API pages of 5000 rows, as served | https://data.cms.gov/data-api/v1/dataset/1f6bc389-d388-4746-9b1a-f642803863e1/data?filter[state]=GA&size=5000&offset={0,5000,...} | 2026-10-24 | scripted fetch, data.cms.gov data API (Georgia filter) |
| pbj_daily_nurse_staffing_2020Q2_meta.json | The 2020Q2 release's data-viewer metadata (file name, columns, types, size and SHA-1 of the national CSV), as served | https://data.cms.gov/data-api/v1/dataset/1f6bc389-d388-4746-9b1a-f642803863e1/data-viewer?size=0 | 2026-10-24 | scripted fetch |
| pbj_daily_nurse_staffing_2020Q3_ga_p???.json | Payroll Based Journal Daily Nurse Staffing, 2020Q3 release (catalog version 2020-09-30; `2qky-49qq.csv`), Georgia rows, API pages of 5000 rows, as served | https://data.cms.gov/data-api/v1/dataset/30ffaf4e-a749-4bdb-bb3e-6c0b28fe649b/data?filter[state]=GA&size=5000&offset={0,5000,...} | 2026-10-24 | scripted fetch, data.cms.gov data API (Georgia filter) |
| pbj_daily_nurse_staffing_2020Q3_meta.json | The 2020Q3 release's data-viewer metadata (file name, columns, types, size and SHA-1 of the national CSV), as served | https://data.cms.gov/data-api/v1/dataset/30ffaf4e-a749-4bdb-bb3e-6c0b28fe649b/data-viewer?size=0 | 2026-10-24 | scripted fetch |
| pbj_daily_nurse_staffing_2020Q4_ga_p???.json | Payroll Based Journal Daily Nurse Staffing, 2020Q4 release (catalog version 2020-12-31; `pbj_daily_nurse_staffing_cy_2020q4.csv`), Georgia rows, API pages of 5000 rows, as served | https://data.cms.gov/data-api/v1/dataset/864a622a-733a-4199-a994-bc10ae071cb0/data?filter[STATE]=GA&size=5000&offset={0,5000,...} | 2026-10-24 | scripted fetch, data.cms.gov data API (Georgia filter) |
| pbj_daily_nurse_staffing_2020Q4_meta.json | The 2020Q4 release's data-viewer metadata (file name, columns, types, size and SHA-1 of the national CSV), as served | https://data.cms.gov/data-api/v1/dataset/864a622a-733a-4199-a994-bc10ae071cb0/data-viewer?size=0 | 2026-10-24 | scripted fetch |
| pbj_daily_nurse_staffing_2021Q1_ga_p???.json | Payroll Based Journal Daily Nurse Staffing, 2021Q1 release (catalog version 2021-03-31; `PBJ_dailynursestaffing_CY2021Q1.csv`), Georgia rows, API pages of 5000 rows, as served | https://data.cms.gov/data-api/v1/dataset/0a33dac8-73b2-4223-83e7-d709645c3549/data?filter[STATE]=GA&size=5000&offset={0,5000,...} | 2026-10-24 | scripted fetch, data.cms.gov data API (Georgia filter) |
| pbj_daily_nurse_staffing_2021Q1_meta.json | The 2021Q1 release's data-viewer metadata (file name, columns, types, size and SHA-1 of the national CSV), as served | https://data.cms.gov/data-api/v1/dataset/0a33dac8-73b2-4223-83e7-d709645c3549/data-viewer?size=0 | 2026-10-24 | scripted fetch |
| pbj_daily_nurse_staffing_2021Q2_ga_p???.json | Payroll Based Journal Daily Nurse Staffing, 2021Q2 release (catalog version 2021-06-30; `PBJ_dailynursestaffing_CY2021Q2.csv`), Georgia rows, API pages of 5000 rows, as served | https://data.cms.gov/data-api/v1/dataset/d10d792e-ea6e-4145-8512-34efbc1be04b/data?filter[STATE]=GA&size=5000&offset={0,5000,...} | 2026-10-24 | scripted fetch, data.cms.gov data API (Georgia filter) |
| pbj_daily_nurse_staffing_2021Q2_meta.json | The 2021Q2 release's data-viewer metadata (file name, columns, types, size and SHA-1 of the national CSV), as served | https://data.cms.gov/data-api/v1/dataset/d10d792e-ea6e-4145-8512-34efbc1be04b/data-viewer?size=0 | 2026-10-24 | scripted fetch |
| pbj_daily_nurse_staffing_2021Q3_ga_p???.json | Payroll Based Journal Daily Nurse Staffing, 2021Q3 release (catalog version 2021-09-30; `PBJ_dailynursestaffing_CY2021Q3.csv`), Georgia rows, API pages of 5000 rows, as served | https://data.cms.gov/data-api/v1/dataset/050ddc4f-9214-42d3-8c32-3446a746e8cd/data?filter[STATE]=GA&size=5000&offset={0,5000,...} | 2026-10-24 | scripted fetch, data.cms.gov data API (Georgia filter) |
| pbj_daily_nurse_staffing_2021Q3_meta.json | The 2021Q3 release's data-viewer metadata (file name, columns, types, size and SHA-1 of the national CSV), as served | https://data.cms.gov/data-api/v1/dataset/050ddc4f-9214-42d3-8c32-3446a746e8cd/data-viewer?size=0 | 2026-10-24 | scripted fetch |
| pbj_daily_nurse_staffing_2021Q4_ga_p???.json | Payroll Based Journal Daily Nurse Staffing, 2021Q4 release (catalog version 2021-12-31; `PBJ_dailynursestaffing_CY2021Q4.csv`), Georgia rows, API pages of 5000 rows, as served | https://data.cms.gov/data-api/v1/dataset/93881636-0cde-4118-a110-ba2fd8cc890a/data?filter[STATE]=GA&size=5000&offset={0,5000,...} | 2026-10-24 | scripted fetch, data.cms.gov data API (Georgia filter) |
| pbj_daily_nurse_staffing_2021Q4_meta.json | The 2021Q4 release's data-viewer metadata (file name, columns, types, size and SHA-1 of the national CSV), as served | https://data.cms.gov/data-api/v1/dataset/93881636-0cde-4118-a110-ba2fd8cc890a/data-viewer?size=0 | 2026-10-24 | scripted fetch |
| pbj_daily_nurse_staffing_2022Q1_ga_p???.json | Payroll Based Journal Daily Nurse Staffing, 2022Q1 release (catalog version 2022-01-01; `PBJ_dailynursestaffing_CY2022Q1.csv`), Georgia rows, API pages of 5000 rows, as served | https://data.cms.gov/data-api/v1/dataset/1fcb1016-612d-4605-8296-6b220d20e851/data?filter[STATE]=GA&size=5000&offset={0,5000,...} | 2026-10-24 | scripted fetch, data.cms.gov data API (Georgia filter) |
| pbj_daily_nurse_staffing_2022Q1_meta.json | The 2022Q1 release's data-viewer metadata (file name, columns, types, size and SHA-1 of the national CSV), as served | https://data.cms.gov/data-api/v1/dataset/1fcb1016-612d-4605-8296-6b220d20e851/data-viewer?size=0 | 2026-10-24 | scripted fetch |
| pbj_daily_nurse_staffing_2022Q2_ga_p???.json | Payroll Based Journal Daily Nurse Staffing, 2022Q2 release (catalog version 2022-06-30; `PBJ_dailynursestaffing_CY2022Q2.csv`), Georgia rows, API pages of 5000 rows, as served | https://data.cms.gov/data-api/v1/dataset/dd928f23-3bd4-46ec-99e2-7463db232b47/data?filter[STATE]=GA&size=5000&offset={0,5000,...} | 2026-10-24 | scripted fetch, data.cms.gov data API (Georgia filter) |
| pbj_daily_nurse_staffing_2022Q2_meta.json | The 2022Q2 release's data-viewer metadata (file name, columns, types, size and SHA-1 of the national CSV), as served | https://data.cms.gov/data-api/v1/dataset/dd928f23-3bd4-46ec-99e2-7463db232b47/data-viewer?size=0 | 2026-10-24 | scripted fetch |
| pbj_daily_nurse_staffing_2022Q3_ga_p???.json | Payroll Based Journal Daily Nurse Staffing, 2022Q3 release (catalog version 2022-09-30; `PBJ_dailynursestaffing_CY2022Q3.csv`), Georgia rows, API pages of 5000 rows, as served | https://data.cms.gov/data-api/v1/dataset/d6d70d6c-776c-43e6-82e3-e84637adf6e8/data?filter[STATE]=GA&size=5000&offset={0,5000,...} | 2026-10-24 | scripted fetch, data.cms.gov data API (Georgia filter) |
| pbj_daily_nurse_staffing_2022Q3_meta.json | The 2022Q3 release's data-viewer metadata (file name, columns, types, size and SHA-1 of the national CSV), as served | https://data.cms.gov/data-api/v1/dataset/d6d70d6c-776c-43e6-82e3-e84637adf6e8/data-viewer?size=0 | 2026-10-24 | scripted fetch |
| pbj_daily_nurse_staffing_2022Q4_ga_p???.json | Payroll Based Journal Daily Nurse Staffing, 2022Q4 release (catalog version 2022-12-31; `PBJ_dailynursestaffing_CY2022Q4.csv`), Georgia rows, API pages of 5000 rows, as served | https://data.cms.gov/data-api/v1/dataset/7a678e92-0418-44e0-9d72-043fd23f3959/data?filter[STATE]=GA&size=5000&offset={0,5000,...} | 2026-10-24 | scripted fetch, data.cms.gov data API (Georgia filter) |
| pbj_daily_nurse_staffing_2022Q4_meta.json | The 2022Q4 release's data-viewer metadata (file name, columns, types, size and SHA-1 of the national CSV), as served | https://data.cms.gov/data-api/v1/dataset/7a678e92-0418-44e0-9d72-043fd23f3959/data-viewer?size=0 | 2026-10-24 | scripted fetch |
| pbj_daily_nurse_staffing_2023Q1_ga_p???.json | Payroll Based Journal Daily Nurse Staffing, 2023Q1 release (catalog version 2023-01-01; `PBJ_dailynursestaffing_CY2023Q1.csv`), Georgia rows, API pages of 5000 rows, as served | https://data.cms.gov/data-api/v1/dataset/54712e78-5f6f-4b5f-a815-7f2cf24b6db6/data?filter[STATE]=GA&size=5000&offset={0,5000,...} | 2026-10-24 | scripted fetch, data.cms.gov data API (Georgia filter) |
| pbj_daily_nurse_staffing_2023Q1_meta.json | The 2023Q1 release's data-viewer metadata (file name, columns, types, size and SHA-1 of the national CSV), as served | https://data.cms.gov/data-api/v1/dataset/54712e78-5f6f-4b5f-a815-7f2cf24b6db6/data-viewer?size=0 | 2026-10-24 | scripted fetch |
| pbj_daily_nurse_staffing_2023Q2_ga_p???.json | Payroll Based Journal Daily Nurse Staffing, 2023Q2 release (catalog version 2023-06-01; `PBJ_dailynursestaffing_CY2023Q2.csv`), Georgia rows, API pages of 5000 rows, as served | https://data.cms.gov/data-api/v1/dataset/73f63730-8230-41f8-a33f-b740c7e79dde/data?filter[STATE]=GA&size=5000&offset={0,5000,...} | 2026-10-24 | scripted fetch, data.cms.gov data API (Georgia filter) |
| pbj_daily_nurse_staffing_2023Q2_meta.json | The 2023Q2 release's data-viewer metadata (file name, columns, types, size and SHA-1 of the national CSV), as served | https://data.cms.gov/data-api/v1/dataset/73f63730-8230-41f8-a33f-b740c7e79dde/data-viewer?size=0 | 2026-10-24 | scripted fetch |
| pbj_daily_nurse_staffing_2023Q3_ga_p???.json | Payroll Based Journal Daily Nurse Staffing, 2023Q3 release (catalog version 2023-09-01; `PBJ_dailynursestaffing_CY2023Q3.csv`), Georgia rows, API pages of 5000 rows, as served | https://data.cms.gov/data-api/v1/dataset/4fa21c39-1d12-4ed9-8d6b-b99d629217b2/data?filter[STATE]=GA&size=5000&offset={0,5000,...} | 2026-10-24 | scripted fetch, data.cms.gov data API (Georgia filter) |
| pbj_daily_nurse_staffing_2023Q3_meta.json | The 2023Q3 release's data-viewer metadata (file name, columns, types, size and SHA-1 of the national CSV), as served | https://data.cms.gov/data-api/v1/dataset/4fa21c39-1d12-4ed9-8d6b-b99d629217b2/data-viewer?size=0 | 2026-10-24 | scripted fetch |
| pbj_daily_nurse_staffing_2023Q4_ga_p???.json | Payroll Based Journal Daily Nurse Staffing, 2023Q4 release (catalog version 2023-12-01; `PBJ_dailynursestaffing_CY2023Q4.csv`), Georgia rows, API pages of 5000 rows, as served | https://data.cms.gov/data-api/v1/dataset/ef20ab44-833c-4611-9600-2862e460072c/data?filter[STATE]=GA&size=5000&offset={0,5000,...} | 2026-10-24 | scripted fetch, data.cms.gov data API (Georgia filter) |
| pbj_daily_nurse_staffing_2023Q4_meta.json | The 2023Q4 release's data-viewer metadata (file name, columns, types, size and SHA-1 of the national CSV), as served | https://data.cms.gov/data-api/v1/dataset/ef20ab44-833c-4611-9600-2862e460072c/data-viewer?size=0 | 2026-10-24 | scripted fetch |
| pbj_daily_nurse_staffing_2024Q1_ga_p???.json | Payroll Based Journal Daily Nurse Staffing, 2024Q1 release (catalog version 2024-01-01; `PBJ_dailynursestaffing_CY2024Q1.csv`), Georgia rows, API pages of 5000 rows, as served | https://data.cms.gov/data-api/v1/dataset/5b84bdf2-b246-4b3c-be1b-cf7c2bcb3391/data?filter[STATE]=GA&size=5000&offset={0,5000,...} | 2026-10-24 | scripted fetch, data.cms.gov data API (Georgia filter) |
| pbj_daily_nurse_staffing_2024Q1_meta.json | The 2024Q1 release's data-viewer metadata (file name, columns, types, size and SHA-1 of the national CSV), as served | https://data.cms.gov/data-api/v1/dataset/5b84bdf2-b246-4b3c-be1b-cf7c2bcb3391/data-viewer?size=0 | 2026-10-24 | scripted fetch |
| pbj_daily_nurse_staffing_2024Q2_ga_p???.json | Payroll Based Journal Daily Nurse Staffing, 2024Q2 release (catalog version 2024-04-01; `PBJ_dailynursestaffing_CY2024Q2.csv`), Georgia rows, API pages of 5000 rows, as served | https://data.cms.gov/data-api/v1/dataset/dcc467d8-5792-4e5d-95be-04bf9fc930a1/data?filter[STATE]=GA&size=5000&offset={0,5000,...} | 2026-10-24 | scripted fetch, data.cms.gov data API (Georgia filter) |
| pbj_daily_nurse_staffing_2024Q2_meta.json | The 2024Q2 release's data-viewer metadata (file name, columns, types, size and SHA-1 of the national CSV), as served | https://data.cms.gov/data-api/v1/dataset/dcc467d8-5792-4e5d-95be-04bf9fc930a1/data-viewer?size=0 | 2026-10-24 | scripted fetch |
| pbj_daily_nurse_staffing_2024Q3_ga_p???.json | Payroll Based Journal Daily Nurse Staffing, 2024Q3 release (catalog version 2024-09-01; `PBJ_dailynursestaffing_CY2024Q3.csv`), Georgia rows, API pages of 5000 rows, as served | https://data.cms.gov/data-api/v1/dataset/989fbc78-1655-487d-9f24-d68e9a0ab3af/data?filter[STATE]=GA&size=5000&offset={0,5000,...} | 2026-10-24 | scripted fetch, data.cms.gov data API (Georgia filter) |
| pbj_daily_nurse_staffing_2024Q3_meta.json | The 2024Q3 release's data-viewer metadata (file name, columns, types, size and SHA-1 of the national CSV), as served | https://data.cms.gov/data-api/v1/dataset/989fbc78-1655-487d-9f24-d68e9a0ab3af/data-viewer?size=0 | 2026-10-24 | scripted fetch |
| pbj_daily_nurse_staffing_2024Q4_ga_p???.json | Payroll Based Journal Daily Nurse Staffing, 2024Q4 release (catalog version 2024-12-31; `PBJ_dailynursestaffing_CY2024Q4.csv`), Georgia rows, API pages of 5000 rows, as served | https://data.cms.gov/data-api/v1/dataset/732744a3-12fb-4cf0-a91d-2acfc3591a3d/data?filter[STATE]=GA&size=5000&offset={0,5000,...} | 2026-10-24 | scripted fetch, data.cms.gov data API (Georgia filter) |
| pbj_daily_nurse_staffing_2024Q4_meta.json | The 2024Q4 release's data-viewer metadata (file name, columns, types, size and SHA-1 of the national CSV), as served | https://data.cms.gov/data-api/v1/dataset/732744a3-12fb-4cf0-a91d-2acfc3591a3d/data-viewer?size=0 | 2026-10-24 | scripted fetch |
| pbj_daily_nurse_staffing_2025Q1_ga_p???.json | Payroll Based Journal Daily Nurse Staffing, 2025Q1 release (catalog version 2025-01-01; `PBJ_dailynursestaffing_CY2025Q1.csv`), Georgia rows, API pages of 5000 rows, as served | https://data.cms.gov/data-api/v1/dataset/68c1e519-20b6-46f0-91af-407e35a4cf9d/data?filter[STATE]=GA&size=5000&offset={0,5000,...} | 2026-10-24 | scripted fetch, data.cms.gov data API (Georgia filter) |
| pbj_daily_nurse_staffing_2025Q1_meta.json | The 2025Q1 release's data-viewer metadata (file name, columns, types, size and SHA-1 of the national CSV), as served | https://data.cms.gov/data-api/v1/dataset/68c1e519-20b6-46f0-91af-407e35a4cf9d/data-viewer?size=0 | 2026-10-24 | scripted fetch |
| pbj_daily_nurse_staffing_2025Q2_ga_p???.json | Payroll Based Journal Daily Nurse Staffing, 2025Q2 release (catalog version 2025-04-01; `PBJ_dailynursestaffing_CY2025Q2.csv`), Georgia rows, API pages of 5000 rows, as served | https://data.cms.gov/data-api/v1/dataset/a4227149-1ed3-41a5-adca-eaa98ea694e5/data?filter[STATE]=GA&size=5000&offset={0,5000,...} | 2026-10-24 | scripted fetch, data.cms.gov data API (Georgia filter) |
| pbj_daily_nurse_staffing_2025Q2_meta.json | The 2025Q2 release's data-viewer metadata (file name, columns, types, size and SHA-1 of the national CSV), as served | https://data.cms.gov/data-api/v1/dataset/a4227149-1ed3-41a5-adca-eaa98ea694e5/data-viewer?size=0 | 2026-10-24 | scripted fetch |
| pbj_daily_nurse_staffing_2025Q3_ga_p???.json | Payroll Based Journal Daily Nurse Staffing, 2025Q3 release (catalog version 2025-07-01; `PBJ_dailynursestaffing_CY2025Q3.csv`), Georgia rows, API pages of 5000 rows, as served | https://data.cms.gov/data-api/v1/dataset/2a3e7c33-817d-49cb-8b24-2c26ba5fd520/data?filter[STATE]=GA&size=5000&offset={0,5000,...} | 2026-10-24 | scripted fetch, data.cms.gov data API (Georgia filter) |
| pbj_daily_nurse_staffing_2025Q3_meta.json | The 2025Q3 release's data-viewer metadata (file name, columns, types, size and SHA-1 of the national CSV), as served | https://data.cms.gov/data-api/v1/dataset/2a3e7c33-817d-49cb-8b24-2c26ba5fd520/data-viewer?size=0 | 2026-10-24 | scripted fetch |
| pbj_daily_nurse_staffing_2025Q4_ga_p???.json | Payroll Based Journal Daily Nurse Staffing, 2025Q4 release (catalog version 2025-10-01; `PBJ_dailynursestaffing_CY2025Q4.csv`), Georgia rows, API pages of 5000 rows, as served | https://data.cms.gov/data-api/v1/dataset/bde06106-736e-4ac3-9406-c153fd4bc414/data?filter[STATE]=GA&size=5000&offset={0,5000,...} | 2026-10-24 | scripted fetch, data.cms.gov data API (Georgia filter) |
| pbj_daily_nurse_staffing_2025Q4_meta.json | The 2025Q4 release's data-viewer metadata (file name, columns, types, size and SHA-1 of the national CSV), as served | https://data.cms.gov/data-api/v1/dataset/bde06106-736e-4ac3-9406-c153fd4bc414/data-viewer?size=0 | 2026-10-24 | scripted fetch |
| pbj_daily_nurse_staffing_2026Q1_ga_p???.json | Payroll Based Journal Daily Nurse Staffing, 2026Q1 release (catalog version 2026-01-01; `PBJ_dailynursestaffing_CY2026Q1.csv`), Georgia rows, API pages of 5000 rows, as served | https://data.cms.gov/data-api/v1/dataset/6e5d5e28-66fd-41bc-a36c-db54dcbffd3e/data?filter[STATE]=GA&size=5000&offset={0,5000,...} | 2026-10-24 | scripted fetch, data.cms.gov data API (Georgia filter) |
| pbj_daily_nurse_staffing_2026Q1_meta.json | The 2026Q1 release's data-viewer metadata (file name, columns, types, size and SHA-1 of the national CSV), as served | https://data.cms.gov/data-api/v1/dataset/6e5d5e28-66fd-41bc-a36c-db54dcbffd3e/data-viewer?size=0 | 2026-10-24 | scripted fetch |
| Payroll Based Journal Daily Nursing Staffing Data Dictionary.pdf | CMS document: PBJ Daily Nurse Staffing Data Dictionary (Current) | https://data.cms.gov/sites/default/files/2023-06/Payroll%20Based%20Journal%20Daily%20Nursing%20Staffing%20Data%20Dictionary.pdf | 2026-10-24 | scripted fetch |
| PBJ_PUF_Documentation_July_2023.pdf | CMS document: PBJ Daily Staffing Methodology-2 | https://data.cms.gov/sites/default/files/2023-06/PBJ_PUF_Documentation_July_2023.pdf | 2026-10-24 | scripted fetch |

- **Listed on**: https://data.cms.gov/quality-of-care/payroll-based-journal-daily-nurse-staffing (release list: https://data.cms.gov/data.json)
- **Coverage**: Georgia nursing home x day rows, 2017Q1 to 2026Q1 (one data.cms.gov release per quarter)
- **Re-runnable**: existing files are skipped; pass `--force` to re-download.
- **Citation**: Centers for Medicare & Medicaid Services, Payroll Based Journal Daily Nurse Staffing.
- Each quarter is its own data.cms.gov dataset version; the version ids come from the catalog https://data.cms.gov/data.json (series `7e0d53ba-8f02-4c66-98a5-14a1c997c50d`). Every quarter's pages were checked against `/data/stats` `found_rows` and for unique (PROVNUM, WorkDate) keys.
- The state column is `state` in some releases and `STATE` in others; each URL above uses the release's own spelling.

## File Checksums

Generated: 2026-10-24 (copied from `_provenance.md`, which hashes every data file)

| File | SHA-256 |
|------|---------|
| PBJ_PUF_Documentation_July_2023.pdf | 6a9691ceea35cd11725153fd6419db51f145eb06e20710fb39c3b949412fe9d5 |
| Payroll Based Journal Daily Nursing Staffing Data Dictionary.pdf | 055cbaa2a25febdc23010cc3e633476991017ebc483c41aec7f6fb5fae365b1b |
| pbj_daily_nurse_staffing_2017Q1_ga_p001.json | 3d3989caaef052b2897c663b380792357a26402bd2d4939a761eaa1a730275ea |
| pbj_daily_nurse_staffing_2017Q1_ga_p002.json | 615af38aae337cfa4c6282c0f1084db9cd33e519931985d5f63432f1c4a870b0 |
| pbj_daily_nurse_staffing_2017Q1_ga_p003.json | af0ef5f672d34f665669bc0da0b823139c45da4ebcede6674b783ab21335ae6e |
| pbj_daily_nurse_staffing_2017Q1_ga_p004.json | a95c40d4502aa50f4cbf795591b740e4d00d1b18fdf6ad9138c6ce45d19d6465 |
| pbj_daily_nurse_staffing_2017Q1_ga_p005.json | 1d3d0f029332762c66643c658fc1ac3c04dc577b50bac71f1e4e6e6be68500d9 |
| pbj_daily_nurse_staffing_2017Q1_ga_p006.json | 92007ead011d9e42ce8543733ae937a895733e41054f4ba1dbf10dd016e791bf |
| pbj_daily_nurse_staffing_2017Q1_meta.json | dc1d5eeb54a6a2f7f1ff97315e3616a4769af2ee63be890480d3f2ace0a4e36f |
| pbj_daily_nurse_staffing_2017Q2_ga_p001.json | 609486fba3af1aa13925e67a78036892ae731fc0c6e62377cadf140f21b76095 |
| pbj_daily_nurse_staffing_2017Q2_ga_p002.json | 7da7b4bb56e5e13aa75e57310a3f579d2d7fa91ea10caf4faee3b541fe59ea9b |
| pbj_daily_nurse_staffing_2017Q2_ga_p003.json | dfd5c25dd97dea4d97690c699676fe08dbe8503e2ecde6888a76e6bf4cd21e73 |
| pbj_daily_nurse_staffing_2017Q2_ga_p004.json | a7f0b7f65f3967fe9bee983bcecf8e4e8ecb43ac2291aab73da05a12bcc45566 |
| pbj_daily_nurse_staffing_2017Q2_ga_p005.json | 36412db12abc08ec754ef269f06a2f74958818e2fb95a34d2ff5b0eaa9d34368 |
| pbj_daily_nurse_staffing_2017Q2_ga_p006.json | 7ea8d298753eaad66cf1e81cb989199b23d4e4965256a1df1b4eb7e0062f0f88 |
| pbj_daily_nurse_staffing_2017Q2_ga_p007.json | 21a03f8671217691a678f25a621f4b6ac6a050502c22bdf15e6cf992eea009ed |
| pbj_daily_nurse_staffing_2017Q2_meta.json | 78680f718e2769eda00571e4058c85bf53d0b6149d7cea3bba537222cee4f3b3 |
| pbj_daily_nurse_staffing_2017Q3_ga_p001.json | 6ea890a5f54eac8c8c66daea3d7255933822cf4e067968806228e3a4a81b25a4 |
| pbj_daily_nurse_staffing_2017Q3_ga_p002.json | c34c85e5905083e017fa9b8d994e64ad642cb088e5efda5ff6cc1e929376e30d |
| pbj_daily_nurse_staffing_2017Q3_ga_p003.json | 8ba344fdc729e4d6cac23fc280bfcd191a9f9dbccb87d5e74048eb4493a592fc |
| pbj_daily_nurse_staffing_2017Q3_ga_p004.json | 9bfc2070c7b4b767af083ded6e2e42312f2db102d0c3df2a078101be881d6fb3 |
| pbj_daily_nurse_staffing_2017Q3_ga_p005.json | 36738532a53c9eacff9989dc5ec09cd3eb9815c411661426e628eae998194826 |
| pbj_daily_nurse_staffing_2017Q3_ga_p006.json | 835745b01480955eb6dd42b79b1b9f92ca7347d4ef051ef05d858ecba034b34f |
| pbj_daily_nurse_staffing_2017Q3_ga_p007.json | 41039a8cc0a30a84cb97651b5b1820ca09cc905308bd0f89e6f0e38bef58319c |
| pbj_daily_nurse_staffing_2017Q3_meta.json | 4a5584affd67210eccd20a827192340a4b7175f43bbc63f11cf130774a68f213 |
| pbj_daily_nurse_staffing_2017Q4_ga_p001.json | 6158e9cc85b9363d0220c7486d631335fc07608636d30307a4a39dbc88a05274 |
| pbj_daily_nurse_staffing_2017Q4_ga_p002.json | 0b497fcd882a1bbe1de683cdb5ccbf25b880eae5e34429b84f360d5684c6aa1f |
| pbj_daily_nurse_staffing_2017Q4_ga_p003.json | ce354d5722c2f5bcbeff997238bdafa2bfc02c0a48caabd03b6b56d6345188b8 |
| pbj_daily_nurse_staffing_2017Q4_ga_p004.json | de34c4a0640d4226494d89fdf1c3431bf0795c2b29c727196368195a4405f67d |
| pbj_daily_nurse_staffing_2017Q4_ga_p005.json | 15355bfa5018082934cb02164aa93609d8bfb9ecb6bb918a94b6227fb625cb2a |
| pbj_daily_nurse_staffing_2017Q4_ga_p006.json | 8ec62722cf6add21b1804c3cffebe2d6cfe74cea1952974a92660e704dd50a45 |
| pbj_daily_nurse_staffing_2017Q4_ga_p007.json | 6fd7d47b7c148c0b356f7b87aa0d7b50c95d35d5a88a23d53c7e255d1a689fa4 |
| pbj_daily_nurse_staffing_2017Q4_meta.json | 09f7587ca5f50c12fc332e65419c947d66b7660992e2608c28f8116338516f6a |
| pbj_daily_nurse_staffing_2018Q1_ga_p001.json | 5282cc1567c2866d04fdff9fb2a8ecbd07603a9b491ee6bd61802118323b83d6 |
| pbj_daily_nurse_staffing_2018Q1_ga_p002.json | 88f05b43a816fa12ec11b5d920bb92d579dfc7613b749d25d22c74925b974622 |
| pbj_daily_nurse_staffing_2018Q1_ga_p003.json | 8c7da6ec9785a8eab9b4700813be16284e22db9140d77ea60308f7947038c4ac |
| pbj_daily_nurse_staffing_2018Q1_ga_p004.json | 7832bd097971dc4c9eba9df690061377ad7cf4582e4c2e4a79c363ebc3b59f1f |
| pbj_daily_nurse_staffing_2018Q1_ga_p005.json | 2e7edb3bef17e4ff4ae74b6750fcb95c393e968d93d0f28523d4e1be43aba767 |
| pbj_daily_nurse_staffing_2018Q1_ga_p006.json | 4a2d03574a42a624396080a6df3580138aa19d482840728096081cc2326eb401 |
| pbj_daily_nurse_staffing_2018Q1_ga_p007.json | cf92ae99a29d61ff171e31a55e8edb63b5dd2330792b5ef455eee29d2693174b |
| pbj_daily_nurse_staffing_2018Q1_meta.json | 9a183b325a35e762746bb7f81b221ec327585f23791a640e512587a6f958d561 |
| pbj_daily_nurse_staffing_2018Q2_ga_p001.json | a050358f2720b84d886639c904d9c1d8a3824127e87dfa6ba7e6ad44d0692592 |
| pbj_daily_nurse_staffing_2018Q2_ga_p002.json | d52ea66a155e05a664836ffb37bd516a6569004d18f16aa56f5a391448eae45f |
| pbj_daily_nurse_staffing_2018Q2_ga_p003.json | efa74fbc93d4718c2d596fb430b360d046452b41890e0e3932075db24ae0db6d |
| pbj_daily_nurse_staffing_2018Q2_ga_p004.json | a0222947491bf8e3a9399efc58c9a18b48c5f065f6e52899d28453091cf80b34 |
| pbj_daily_nurse_staffing_2018Q2_ga_p005.json | d84a97b7e368ad1a79ad6a79cb751093816eabee7c8f9e6942da7c8f4c848fa7 |
| pbj_daily_nurse_staffing_2018Q2_ga_p006.json | 2e2c6ab207688602376e8695dd92601328167e9739bdba261898ad0bebff9e93 |
| pbj_daily_nurse_staffing_2018Q2_ga_p007.json | ac68effb4a5e26329f19968ad2cb1d0e3810f4645afefb7e7dbef7a699041ea7 |
| pbj_daily_nurse_staffing_2018Q2_meta.json | e2977484270b657db00f799c54b2b59f2cf0139c6435e3a415671da228574c26 |
| pbj_daily_nurse_staffing_2018Q3_ga_p001.json | b305b3ac28136e58e60d6794af3140f648464a429c8ec08ba9a13802c97722c1 |
| pbj_daily_nurse_staffing_2018Q3_ga_p002.json | caef207cbd524b9890543d1954572baf75482544d0a2194e60b67ab54b717909 |
| pbj_daily_nurse_staffing_2018Q3_ga_p003.json | 83cf28730cceee3fe16eeb3ce22028076f11764ead91d5f485cb9537b35d9a2d |
| pbj_daily_nurse_staffing_2018Q3_ga_p004.json | f091941f7f80755189201a4c3da151f796fc1c3bb05b12bacd2e7e14792c3495 |
| pbj_daily_nurse_staffing_2018Q3_ga_p005.json | 3e823dcc17c9d3182d157be62f6d27fbd5e282d2785b2beeab09240e0211d5f6 |
| pbj_daily_nurse_staffing_2018Q3_ga_p006.json | 7c3b667abab8a2bc20d5720d7cdcc386f3d011868b47b8cf3b6f2479c8aa182c |
| pbj_daily_nurse_staffing_2018Q3_ga_p007.json | 20c7df4de736618e3bc05f42326e3402c456d7298507df4c8762a359cf122d7d |
| pbj_daily_nurse_staffing_2018Q3_meta.json | dd1a2bd9f7f7af6f341c0e5ae68d350e4a781559081d99abd1c0f8ea71ff47d4 |
| pbj_daily_nurse_staffing_2018Q4_ga_p001.json | 8afb38ff7b7b1e8ddd9be7a71e290f2a471bad7ca1451274a444a501ded564f9 |
| pbj_daily_nurse_staffing_2018Q4_ga_p002.json | a953ccb88fef14d153dac00d553ea04352fdf0d401d04d95e861851f19143b3c |
| pbj_daily_nurse_staffing_2018Q4_ga_p003.json | c60a943e13035fa779565c7aaf4e781aaec06497fc01ed8cd29e3edccb336290 |
| pbj_daily_nurse_staffing_2018Q4_ga_p004.json | e6ad43cda7c341658e7d1be478ecde8accb654cdf94b5f68edb456fb6732fe41 |
| pbj_daily_nurse_staffing_2018Q4_ga_p005.json | 8341e04868685c8c3029b1e8646a444c8a00d02ff26e562c40df78461d983623 |
| pbj_daily_nurse_staffing_2018Q4_ga_p006.json | d9c422ee5e23db4bcb57ecf1eb58083d9533091acdb6a517b70be14bee12cb55 |
| pbj_daily_nurse_staffing_2018Q4_ga_p007.json | d7ab73f03a88de62fd579d62ae4e3ed472c66f8a5042eceb2fc88a2552a28788 |
| pbj_daily_nurse_staffing_2018Q4_meta.json | 0b8da542843880b6cb708eb46bcc67c535f9f555e53c601f5745eb1eb16d0a38 |
| pbj_daily_nurse_staffing_2019Q1_ga_p001.json | 6ad3f1bb73fa6687b0cb1aa35c234350e8aef98fa0fe97db812d1a409bd1f8fd |
| pbj_daily_nurse_staffing_2019Q1_ga_p002.json | 2438ba2d036444795e988f2580b93b7f13e57d501a782a452737d79790df0903 |
| pbj_daily_nurse_staffing_2019Q1_ga_p003.json | 25b460aa248be228ab863c32c8d832b360c5a58d45a5dccbc792a576a93d561f |
| pbj_daily_nurse_staffing_2019Q1_ga_p004.json | 89589056b6febf6e71efb39670757cc9feb28598264b123aa8ecf9ef61b18a79 |
| pbj_daily_nurse_staffing_2019Q1_ga_p005.json | 4e1f60bdb3f0171ddd964f6574afffdcaf89e0e1a36a12b434a915882175a523 |
| pbj_daily_nurse_staffing_2019Q1_ga_p006.json | e82b0112dabf5ff520f2b4b6fe107f0f4703291b94d3690c873b0b72944256a5 |
| pbj_daily_nurse_staffing_2019Q1_ga_p007.json | 72dd95e4c6a6e8f91d2623eb6a63ad4d6bc7b2e871df8890a6903fa0c1d993f4 |
| pbj_daily_nurse_staffing_2019Q1_meta.json | e6e286839a9b4bad027bf6245079ecee5303f2649125851a7630eab345086ff1 |
| pbj_daily_nurse_staffing_2019Q2_ga_p001.json | 6e9961f98dbae0c2986a5cb06b587fa4dd0e96174708325dce75b41b75b7e31c |
| pbj_daily_nurse_staffing_2019Q2_ga_p002.json | ff9f01beabfbb8d965cb3d736f8d275ff087ffa3813da7d23fa9ff35dd9fee99 |
| pbj_daily_nurse_staffing_2019Q2_ga_p003.json | 3c9e577c8772d3e6f69f8cb9c104d8e8b977fdce5ce47510cdeeef4c457b0a86 |
| pbj_daily_nurse_staffing_2019Q2_ga_p004.json | 4381c1a02a61aa19d7c621cd671410e981dca02ab02f733a9302b10419ebcc74 |
| pbj_daily_nurse_staffing_2019Q2_ga_p005.json | 69796f79efedbb296c7722e781d7507b31e4a86618d306e6346ad023df06b49f |
| pbj_daily_nurse_staffing_2019Q2_ga_p006.json | 37a3266c4e50d2977586f555fd481f9f82f90f33d5c225480413f4d75f63e707 |
| pbj_daily_nurse_staffing_2019Q2_ga_p007.json | 0c28e4796aee7f260a34e0901ff76dcbf40d49503773420d62f66feca4be1fd8 |
| pbj_daily_nurse_staffing_2019Q2_meta.json | 16df0fafc12006325904d40b72266fd556c239a8442bc3debbba7b2f3dd23c48 |
| pbj_daily_nurse_staffing_2019Q3_ga_p001.json | 566ce448e0a7ae992333b8b520e59c499121084b3d732578032ed567568bffa4 |
| pbj_daily_nurse_staffing_2019Q3_ga_p002.json | 60993dc6a58c684fc677b95428fcd1f532d40a9c8a261378e8aabb315e7bbca0 |
| pbj_daily_nurse_staffing_2019Q3_ga_p003.json | 40abf6e2da4757f5f49eae4824ba832b07480c2d20dbd39744aaf4d9c2a68406 |
| pbj_daily_nurse_staffing_2019Q3_ga_p004.json | 0ee382694c107ae202bdd606aedad998459555c56f0449143ba1dfd0c8b7f739 |
| pbj_daily_nurse_staffing_2019Q3_ga_p005.json | f7f098c5b760cfd69843ab5cad5b32b84d0670608ce198fc28f90191de49fbf5 |
| pbj_daily_nurse_staffing_2019Q3_ga_p006.json | f2c24017bf266955f2c22e8e0bd292573d5c11132542a263bac20b0ca4f95121 |
| pbj_daily_nurse_staffing_2019Q3_ga_p007.json | 1472a1987647dbc3fc10e43d8a554cea93d7085f3ce6f4d41024d2f0b9dc1fdd |
| pbj_daily_nurse_staffing_2019Q3_meta.json | cf42377975ac156f911200f53b345e3f74f45144a0eb20969e1ba0789d927ba0 |
| pbj_daily_nurse_staffing_2019Q4_ga_p001.json | 641863f602ade7dd78a9b6f07f978080030cad2830805bf47a62ddf4c43020ac |
| pbj_daily_nurse_staffing_2019Q4_ga_p002.json | 5c2e5ba30c25074069da2a9cbd4e7a13f6dfe909990dc64b080770c8bcde0c57 |
| pbj_daily_nurse_staffing_2019Q4_ga_p003.json | 5accfb8a850ab63712e756cb90c96cec4e1fcd7d08d5ba21f0aa16c10aef1b46 |
| pbj_daily_nurse_staffing_2019Q4_ga_p004.json | 3ee5046adae880143e9e30131336dad9bf7a32b2203db32e60d870b8118e5d1d |
| pbj_daily_nurse_staffing_2019Q4_ga_p005.json | 68ac6664d1f943125de173c299d8b37f01554d307878b93d5e9b554ad8f3dadf |
| pbj_daily_nurse_staffing_2019Q4_ga_p006.json | e1d533d9e42c9f148f29d231ceec5c39287f844321c8bea3a0ed06c74a9786bd |
| pbj_daily_nurse_staffing_2019Q4_ga_p007.json | c59ecec2c00104ddb38ea4c75f9d1319e1006d4518181a1ab5312ab45de0a8d8 |
| pbj_daily_nurse_staffing_2019Q4_meta.json | a103fb72b47dd98b5d9e95bfa159ec7e408c717763654f5d717e4834caea3e97 |
| pbj_daily_nurse_staffing_2020Q1_ga_p001.json | bacba0338cf10200ceeb86389e927f0acdd66855299be093205d4b7b6e99a734 |
| pbj_daily_nurse_staffing_2020Q1_ga_p002.json | 08a336564102c061326a65f29044db6b09a196479e3f2715e6a8f86cf5091f64 |
| pbj_daily_nurse_staffing_2020Q1_ga_p003.json | ae8e8feb591d4e06fd68f72eb90603f71cf89a813def42605c46d81b5f11b613 |
| pbj_daily_nurse_staffing_2020Q1_ga_p004.json | 7736594c9873a88fec5d5cb14c761014af39303df8635cce539d5b5218f5f564 |
| pbj_daily_nurse_staffing_2020Q1_ga_p005.json | 8b94f1ea67ee3711aab304966acdf922fc736bc067eb8ee1627a8845aff89395 |
| pbj_daily_nurse_staffing_2020Q1_meta.json | 4b44f19e559d5994234b4add644e177e76f4d49a6f2d5c6e8c5cb684e56c35fe |
| pbj_daily_nurse_staffing_2020Q2_ga_p001.json | 2419cf9b5ee31262f3e7db2125014e565202bec7f67f7573628ec3f1e936e166 |
| pbj_daily_nurse_staffing_2020Q2_ga_p002.json | c209e42413ba8a3bd8d10dd07bc251fcd4de5f5042b4b6e471e2a926b399ad8d |
| pbj_daily_nurse_staffing_2020Q2_ga_p003.json | 5e95d06f28e47a19779750029e9dc6cdf8bc1bb6b233d5def0406e9b06cc7945 |
| pbj_daily_nurse_staffing_2020Q2_ga_p004.json | cb7b3081eaf89ca2a5afd7ea01cd71091bf89656e8580749c7d3a5710adff6d4 |
| pbj_daily_nurse_staffing_2020Q2_ga_p005.json | 922c5c35fb401873c73ff43a83b851d09d9fc775a41a3ed5e20c721dfdab56cf |
| pbj_daily_nurse_staffing_2020Q2_ga_p006.json | e7da04cb1bf40ce97a2e9e54edecd759032bdea451756ddb867bd36af8b2e8c4 |
| pbj_daily_nurse_staffing_2020Q2_ga_p007.json | 519630aa823943aa813353e25396e1cbf2cd825a7cd05d77b8613f53dd01bb8e |
| pbj_daily_nurse_staffing_2020Q2_meta.json | 32e9440c13f8d8741239c55bb668651011a5801942d5363d51d296b5f9b8cf5a |
| pbj_daily_nurse_staffing_2020Q3_ga_p001.json | de11318d999ca0243d35b65cbf2d4ce5d355e2816c2440ac9132ba1d292802b1 |
| pbj_daily_nurse_staffing_2020Q3_ga_p002.json | 164c2cb24bda9097f2b55428f8bf161cad681a361e1d67607ce2b2baae596432 |
| pbj_daily_nurse_staffing_2020Q3_ga_p003.json | 272e5c38c3fc055ad73906bbee9b1c4ab53183d2e0289b5414d47396fec4a804 |
| pbj_daily_nurse_staffing_2020Q3_ga_p004.json | 15d6e6d3a45dfc68bb451e440f974ab523850c27eca95ef9580f5b1c7a092cd9 |
| pbj_daily_nurse_staffing_2020Q3_ga_p005.json | 293356e276fa5f99746ec33a32423810d8c6f6ad07aaae1b309de5b80026108d |
| pbj_daily_nurse_staffing_2020Q3_ga_p006.json | 9d4f681bccef3c2a40a931daaee4348cf8ae8e13411a161322f32a1babbbc5c3 |
| pbj_daily_nurse_staffing_2020Q3_ga_p007.json | 7886b99859be46f90f355d98d46ced751ceb3f515a0d6bc1047f2626f06a33af |
| pbj_daily_nurse_staffing_2020Q3_meta.json | 7fad933fe795d9866244b4d14bba1a56dc40d4079b0b57047a1e8f265a585329 |
| pbj_daily_nurse_staffing_2020Q4_ga_p001.json | 4ae6dc9cdcfa80b4d69b67359de2a6b10346e81f511633fef7e09a62e516e448 |
| pbj_daily_nurse_staffing_2020Q4_ga_p002.json | 011681eaec30f419c89bca0b3cce12a5e9ac60b2521831aaf801b9fd2b1e0545 |
| pbj_daily_nurse_staffing_2020Q4_ga_p003.json | a22ec230a5812b6ce910e4ca4d8a05b42336d9a0fa72f596eb7f952cac8e0470 |
| pbj_daily_nurse_staffing_2020Q4_ga_p004.json | f93f23e0dc6ea7286e7d41d51cf36b65b88df3f36cbcc9415f887c56735c6b9f |
| pbj_daily_nurse_staffing_2020Q4_ga_p005.json | c2bb05c65ed446f072275152163f198d4fd433665bfaee0dba389077fbe23414 |
| pbj_daily_nurse_staffing_2020Q4_ga_p006.json | 9fdd49434371044ae3f352edd3aa269dc7b34efee548e7772fe90a9d87c089ac |
| pbj_daily_nurse_staffing_2020Q4_ga_p007.json | a1f399ee45dbf5b5cc6c0fa5ad41d3eb1fde1eb97525e0aa9c23af6c221f7b7e |
| pbj_daily_nurse_staffing_2020Q4_meta.json | cbd74aad76a62863e2f0336715df82223dad3d4b6aca65397a077be60933bd34 |
| pbj_daily_nurse_staffing_2021Q1_ga_p001.json | d16b059dee8d5de09db4a36ce37be79a3bb43825ebb2715cbdc2d96ee9d6ef4f |
| pbj_daily_nurse_staffing_2021Q1_ga_p002.json | 28101f520b4689a9761b22a89b81a6519ea295639ced5d628f312e9524379b32 |
| pbj_daily_nurse_staffing_2021Q1_ga_p003.json | 66ead274ceaab89896245af49b123a63f8bde959f554331e5c8d888c2aa3e296 |
| pbj_daily_nurse_staffing_2021Q1_ga_p004.json | 35be42d13ffde7c7f4c1a136cc42b9377c8f71104b72d01f6d0d68b58e34c7ef |
| pbj_daily_nurse_staffing_2021Q1_ga_p005.json | 3d523e5bd63415ce8f3a4c7dce0a52b1e331cce4b93f86aed3539b86d7fc1ee8 |
| pbj_daily_nurse_staffing_2021Q1_ga_p006.json | 209b6c3cb3d67427a9e062b111de362249d38d5ecede794d51a7d0bad79bce8a |
| pbj_daily_nurse_staffing_2021Q1_ga_p007.json | e878c3ac98115623bfe92aa39bfb11b07aab23ae594a35aa121e9934e290bdf3 |
| pbj_daily_nurse_staffing_2021Q1_meta.json | 6fc3ba0d0584431e27417a0c606fbab6ad979ec24823fdd1d7f7426cc2ecdd20 |
| pbj_daily_nurse_staffing_2021Q2_ga_p001.json | 20d345af7a87abeefdb3872c018e56501645ae3d12638525f174f35000c174dd |
| pbj_daily_nurse_staffing_2021Q2_ga_p002.json | 407988f68afafb85357734d563ffb4e1c22ba7898596ab349fa96dba570d9d57 |
| pbj_daily_nurse_staffing_2021Q2_ga_p003.json | 7c12dda124d9e9b483e5318d3ba165347fc9dc473c3a89f9ab29f5a27b924587 |
| pbj_daily_nurse_staffing_2021Q2_ga_p004.json | a9e784842013f4f58e61c863f78993165c8691b969fc2199fdf2a278fc7fad46 |
| pbj_daily_nurse_staffing_2021Q2_ga_p005.json | 252440aed24917fe004f35287da017bca762e62ab262678aa78ad6f0833ef97e |
| pbj_daily_nurse_staffing_2021Q2_ga_p006.json | ce24bf692a48f3afaef9e922ec341f27b2a00cf118fd754ba80303424ab2c567 |
| pbj_daily_nurse_staffing_2021Q2_ga_p007.json | 3eed3c7ac2c49df3f8d57b99ec5841254a0103b23716be23b0729433bd67dbc9 |
| pbj_daily_nurse_staffing_2021Q2_meta.json | 5259e79dfef6bfa390941071ab4becb1b3c350885d193d3f3125d38b0517657e |
| pbj_daily_nurse_staffing_2021Q3_ga_p001.json | e6ff28135c51e87cb56b2cc5fffb4d8e06d4a65d7fdb4ca4ca63ee3484eec60a |
| pbj_daily_nurse_staffing_2021Q3_ga_p002.json | 6cd75f259dfefdaa0ab03c336100b5de160fb6cd2a89ecec9c3ebc08bf77e836 |
| pbj_daily_nurse_staffing_2021Q3_ga_p003.json | 54a9c1dacae96d6f6d13a67c4eb73b5422896abb283068a0c31f8470356697f4 |
| pbj_daily_nurse_staffing_2021Q3_ga_p004.json | 0348271c504d5049d6f1fe38effa8d2e7801a3c4278abfb4c1e5603c6dca6b5d |
| pbj_daily_nurse_staffing_2021Q3_ga_p005.json | 929b0b1e40f612b415e923e827930910ca49814430f3d6b08948e2a8f08d2150 |
| pbj_daily_nurse_staffing_2021Q3_ga_p006.json | c5231aee57121409451d58ed8b794cc25cb6935c837c0a58e5b3576ab232fab2 |
| pbj_daily_nurse_staffing_2021Q3_ga_p007.json | 04b5a353cebaf601678ccd344d3474f7ee57aca9c7b9750b9f59f71fb8e8fb86 |
| pbj_daily_nurse_staffing_2021Q3_meta.json | 665ddf3e46308296f2a02409947ffa7a2197c80a6a71a1122f8906b3194d807e |
| pbj_daily_nurse_staffing_2021Q4_ga_p001.json | b70d7f805b77e85baa54097246826e9011af4dd2b23cb72d6ca857ae124f9383 |
| pbj_daily_nurse_staffing_2021Q4_ga_p002.json | f185ffa22392fbb33b3de79f346176dac542caa18705415eeac1777f766d9834 |
| pbj_daily_nurse_staffing_2021Q4_ga_p003.json | 1ddefdd083d62f655031ba56aac998faad45e5a83d4346bdba79753345b18275 |
| pbj_daily_nurse_staffing_2021Q4_ga_p004.json | fe4a96244e17539ab4e4f40f4a7d9d9df2712be6552b47da503372d399f86803 |
| pbj_daily_nurse_staffing_2021Q4_ga_p005.json | 82e25afbcf1a075808da5f62a2de83549c26d3462b6a14fb6c0f4acc8a755536 |
| pbj_daily_nurse_staffing_2021Q4_ga_p006.json | 7ef3deeda2784465d8e0ab4efd43224eed5c755dbb3f9ac904599b57f4940738 |
| pbj_daily_nurse_staffing_2021Q4_ga_p007.json | 68ff1e148734af08165bfedef47c39b74fac97e88aed72e49a0ada0715931d79 |
| pbj_daily_nurse_staffing_2021Q4_meta.json | b1f2a91acbfe1661b3a65bb59c1ad0a9a1144285c6c3225b05f81db50b7e9efc |
| pbj_daily_nurse_staffing_2022Q1_ga_p001.json | c2f5d09397f08747642c87428cf9f76d92755d15cdf7c4f27effae887dc9065f |
| pbj_daily_nurse_staffing_2022Q1_ga_p002.json | 64af84dbea3158c7a9a20991612a9de01fd1e8c3cdde814f646c8196021f6133 |
| pbj_daily_nurse_staffing_2022Q1_ga_p003.json | d5a738d3269d80dc8a9444548df4ba2466e437e5b4764c5764ea64b763d35bee |
| pbj_daily_nurse_staffing_2022Q1_ga_p004.json | 34183b32b6136a4706d70404341ffab962ed3add670fe2e0e206a060f1c0f56f |
| pbj_daily_nurse_staffing_2022Q1_ga_p005.json | 66ed645ffebb8309cc6ef8c69ab3d1247295763a6fb5f4f443c5446cc0cc61d8 |
| pbj_daily_nurse_staffing_2022Q1_ga_p006.json | 80a6338c69f07bb5ccafb5267df8aee5de16044ec9517d7428e414950f23bc1a |
| pbj_daily_nurse_staffing_2022Q1_ga_p007.json | 901e4de7a1cffb40ee8cc2cb10c0dfb2d89ffdeb1c5f50801faaf7d6cbd857c0 |
| pbj_daily_nurse_staffing_2022Q1_meta.json | 2d3e35727ff743421cae2a42a4fd748ceafca86462e7f31893610852fdf62f86 |
| pbj_daily_nurse_staffing_2022Q2_ga_p001.json | 9d8278ded2e91f48f76b0609bdffb7eb427ddbfb7621d1c0cbc3b1217cca8b6f |
| pbj_daily_nurse_staffing_2022Q2_ga_p002.json | 4dca75356b4933fbbc86eeeef69d9e1c43b7cfa9a52491e30c07bc050709fadb |
| pbj_daily_nurse_staffing_2022Q2_ga_p003.json | 21252af5ae540f7292ff71e19918ec8f5f3771c0a57a040fbc57102c196abfd6 |
| pbj_daily_nurse_staffing_2022Q2_ga_p004.json | 6e00a3f1d699d774a251b1e5a1e747f31f24b808b4b602a737a96983fbeccced |
| pbj_daily_nurse_staffing_2022Q2_ga_p005.json | cac66f28b326fd7e76ff936b4efcb67d23c1416e4981e5ad434266ef520247f5 |
| pbj_daily_nurse_staffing_2022Q2_ga_p006.json | 05c6d8806cc27d6d4ee70171d521195e32fdc7b0401ce54c2a74d11f6f5191ba |
| pbj_daily_nurse_staffing_2022Q2_ga_p007.json | 21ba9cd91fa11f604e8952a8121215dc553160ae5c4757403d2265a21d5842a1 |
| pbj_daily_nurse_staffing_2022Q2_meta.json | 59a3f9c7b1b7ab594b17e95e7db194d8989e9e10aa3e6ab8de8e38f3091f64b2 |
| pbj_daily_nurse_staffing_2022Q3_ga_p001.json | 1276802ae20aa87a6a40c2a5e2c04add473d8bab61404fb61aec034a4a271e23 |
| pbj_daily_nurse_staffing_2022Q3_ga_p002.json | 64370824fce72edbbc3df85c14d0f1a7591ee430a3d219f67dcd9b60156f1ce2 |
| pbj_daily_nurse_staffing_2022Q3_ga_p003.json | 9aa37e5bf92fa02a146f3eb7e1a918ad9867276f86e57252829ecd9b6ce353c9 |
| pbj_daily_nurse_staffing_2022Q3_ga_p004.json | 525f6e80b33629c3d59416a5c3bf463f6c0a6be42c99ca79240a32937b9e541f |
| pbj_daily_nurse_staffing_2022Q3_ga_p005.json | d00102a66eef7c18f256ce507f2c7c7080230fe637abd609fe6d35eff1f9ba3f |
| pbj_daily_nurse_staffing_2022Q3_ga_p006.json | 1550c0a606899087a36b6a5ab41894d88186c7718f43dae185abc21b52958c5c |
| pbj_daily_nurse_staffing_2022Q3_ga_p007.json | 049bc1b7f340297d0b4c708ce945890f6e867fbef2838b0a854c853d0e47826c |
| pbj_daily_nurse_staffing_2022Q3_meta.json | 2b7914ae0ebc4a7af791ee8a03b26ca490eac74ba3be97fb6a2d89a8ac9047bb |
| pbj_daily_nurse_staffing_2022Q4_ga_p001.json | 768d448eea9fc81ed2c2426cc83d32c01bea4841dac025af7ea1ae5e1c09f731 |
| pbj_daily_nurse_staffing_2022Q4_ga_p002.json | 239075c8b099ee43c50377b2bbf33412cf5f2282d47cc157f89d17a969c3d4d3 |
| pbj_daily_nurse_staffing_2022Q4_ga_p003.json | b729796e66649f9c5c13c1d07aac39dc6b728348cf52e22733f98c2fc60114a7 |
| pbj_daily_nurse_staffing_2022Q4_ga_p004.json | a981ad26e1bea57e17644790686dc0bd16d41366e2294a7f9d4a86908dc55d10 |
| pbj_daily_nurse_staffing_2022Q4_ga_p005.json | 87866b6e388e8db5feb97a3c275d5a943e19b24646025f1bddba9387d21da4c7 |
| pbj_daily_nurse_staffing_2022Q4_ga_p006.json | 4f084354690d33140f509ab3e17b7517ee5815e1671220f224bc686c53186f28 |
| pbj_daily_nurse_staffing_2022Q4_ga_p007.json | f14778e2ee481e66ca4c227800635d48d47c3a39d1c16dc5c25c0c8175576d15 |
| pbj_daily_nurse_staffing_2022Q4_meta.json | 7379dcc2470e29e362fe114ff19b6f71270472b77a057dae2cb678549759c288 |
| pbj_daily_nurse_staffing_2023Q1_ga_p001.json | f2fd1a7c64d2b50b9bb4ce4ca5844e2b46419f942943156ec47e4958da026040 |
| pbj_daily_nurse_staffing_2023Q1_ga_p002.json | 2056edae14741d3139eab69cdade8afe873cd4f4dd19e78e2e1b4b330a43e0e0 |
| pbj_daily_nurse_staffing_2023Q1_ga_p003.json | 096007bf5b81afd089fd0ee72ce14b3c051992efeda6a1df357733a8f19bfe9e |
| pbj_daily_nurse_staffing_2023Q1_ga_p004.json | ed2385527fba614f749b1edef9115e8a1a63ce179a9cb1b3ec57d5a95c1f9694 |
| pbj_daily_nurse_staffing_2023Q1_ga_p005.json | 6b1cf39e9f14c4d40cb097206a9cfef14705aea6761d4f99baf2578ee46c80ba |
| pbj_daily_nurse_staffing_2023Q1_ga_p006.json | 39829ce8078bc68aad4285b92018966b6340b0c095630f6cd6aca1d1b0ac7ffc |
| pbj_daily_nurse_staffing_2023Q1_ga_p007.json | 8eb93396dad943fbaa5f0a49d9d3ceb8be9bcc603bb749a280e2aca44065e9f5 |
| pbj_daily_nurse_staffing_2023Q1_meta.json | cdb0cbd15bd1cb2701b618e8b1f3eb1394e7edb1f6599887f42943ad1d992c9e |
| pbj_daily_nurse_staffing_2023Q2_ga_p001.json | b26f8e57414b0516b9ff7532eb31ab4c43a0f59be0202fee2ec3fd868f5fefba |
| pbj_daily_nurse_staffing_2023Q2_ga_p002.json | 04bc8ae7206885486393a688ddf0772185576e50969bff6113122a9ddc856411 |
| pbj_daily_nurse_staffing_2023Q2_ga_p003.json | e6fe6dc204f89a0d7d6545093d59ff198a080faac52c9f266f1fd734839251b7 |
| pbj_daily_nurse_staffing_2023Q2_ga_p004.json | 54324dbbe741d753e45a9f865c202035181a741e20558ec29ccbac9a43c5b87b |
| pbj_daily_nurse_staffing_2023Q2_ga_p005.json | 7d7403720967376f01c520810ebf1f94f2ae6087a42e98eae51db115cdc22f5c |
| pbj_daily_nurse_staffing_2023Q2_ga_p006.json | 192f7a65e11f88773f0e4fb8f0c85410d5261230f43deaf943bce46ca38cdd65 |
| pbj_daily_nurse_staffing_2023Q2_ga_p007.json | a6a1bdd8be6b7c7a8eeca5d859d2cf6c38c82fa62208e223e40a72bb74015fa3 |
| pbj_daily_nurse_staffing_2023Q2_meta.json | b91a8ad21e8296796e79d3f5da233d0a30958afe489d38f672c0264728231aa0 |
| pbj_daily_nurse_staffing_2023Q3_ga_p001.json | 769201e436f4e9d9fc03f1969cff2dfe0cf606358db7e3cdc9f197eb24bac4fd |
| pbj_daily_nurse_staffing_2023Q3_ga_p002.json | a7fd2287505973f75d90a6b2d7f79782705ef946d0d59e2d442af41f84709fb9 |
| pbj_daily_nurse_staffing_2023Q3_ga_p003.json | 008b51e698c27276d954519b3cb331e5f8c7ec664f1cc66534ba2757742541f9 |
| pbj_daily_nurse_staffing_2023Q3_ga_p004.json | c45749917aa633cecc4e54278dd18a0b0182e420273aef56d7919cf58fdc5c7f |
| pbj_daily_nurse_staffing_2023Q3_ga_p005.json | f130fa5e38364c567c8cd1ae22b4239c819599ff41d39cab247ddf736a902d57 |
| pbj_daily_nurse_staffing_2023Q3_ga_p006.json | 16d48ae055b0aea2e8a2d2509d7ec637de8dd64e98c5276c20e3615a8d66e5c3 |
| pbj_daily_nurse_staffing_2023Q3_ga_p007.json | bde26e2b99229b0393cb70b52c76dca7a13cb9f22dd05d340a586fe34f34ec32 |
| pbj_daily_nurse_staffing_2023Q3_meta.json | 5259109f5d6c81b67197a8ece0153be923d8f4bea82639c9604b86b25d2c6af3 |
| pbj_daily_nurse_staffing_2023Q4_ga_p001.json | c411f62b4dfb254ec732dc9317f0de6b6e8c0c837893af014ebf9215979559de |
| pbj_daily_nurse_staffing_2023Q4_ga_p002.json | be0f9f2302baa82727682ed5cf73a9c677e72f6863d7a37107e232ec923db41b |
| pbj_daily_nurse_staffing_2023Q4_ga_p003.json | 5041adb5375ce00a2db6a7d8e90c7242f26c61a7750c8b0834c4b6a985b61cc3 |
| pbj_daily_nurse_staffing_2023Q4_ga_p004.json | 0d6a19caa980ce9141bf5ced63f15546c39065d2b6fc5018279d6fa30f87e62b |
| pbj_daily_nurse_staffing_2023Q4_ga_p005.json | e52bd7e71c801ff0c7ae3cd5aaa93f0c59fc7abed321e42b19255e8d22246660 |
| pbj_daily_nurse_staffing_2023Q4_ga_p006.json | d8405c77aebb848d89378f73793ebac9898010bd345b696934b7d9143b95aa73 |
| pbj_daily_nurse_staffing_2023Q4_ga_p007.json | d7965cc02c258b03e81b464fe3f6f067094a27f7fece686663c96f47906be7f4 |
| pbj_daily_nurse_staffing_2023Q4_meta.json | 49731a185fd96294cc61226d92b2a54d45f9786ac9620f0b9e3eaf2540d9c8ea |
| pbj_daily_nurse_staffing_2024Q1_ga_p001.json | 0cf0bd4e0fee3174a5b9d1f81b17c671b0f712cd74aa29adb25686a772906ae6 |
| pbj_daily_nurse_staffing_2024Q1_ga_p002.json | 8f8bf76ccb02a04cc68a21260824e95d64394f9fd7a4514a33ed59d478361bdc |
| pbj_daily_nurse_staffing_2024Q1_ga_p003.json | 017bff7f2bd6756e04fda15934ea95cd45b0635e1de804f26192e560f246fde0 |
| pbj_daily_nurse_staffing_2024Q1_ga_p004.json | faa3d08c846fe455d9c4bc6148e11929c943c1adc99edfa88852eb19ae54c5e0 |
| pbj_daily_nurse_staffing_2024Q1_ga_p005.json | 820a9fb349e5c10f1259d35d4739cd00814f6e699733567a49df9ffe2cd456b4 |
| pbj_daily_nurse_staffing_2024Q1_ga_p006.json | b8dfcbb14d1d61da31876170c092089bddf9de67c0125f2ea420a9438aa83c46 |
| pbj_daily_nurse_staffing_2024Q1_ga_p007.json | c7a922a7f7f8e8c10795dd558b6942c63018efd872951fa147082658b9ad3d1b |
| pbj_daily_nurse_staffing_2024Q1_meta.json | 4a1667086e744913540ace01cb29d186fc9bd37454c8c030e0b41607b0c904f0 |
| pbj_daily_nurse_staffing_2024Q2_ga_p001.json | 0105164325925a23a0e77282a37293f4b210d6d2730768ed0b11e4693e3ae3b5 |
| pbj_daily_nurse_staffing_2024Q2_ga_p002.json | 069524d0c3545af4151dae4aac10e9274f20e3071e5246976e9e077613186f9e |
| pbj_daily_nurse_staffing_2024Q2_ga_p003.json | dd69b8e7114bf19bf39468b24108e887effe07454b02e8d584dec0687c583d04 |
| pbj_daily_nurse_staffing_2024Q2_ga_p004.json | 33a722f20a0edacb0eac907539436458239f1aadbb7895d7f1100bffbf78e6de |
| pbj_daily_nurse_staffing_2024Q2_ga_p005.json | c525e44a9e2360a40211599dd0be423587ecd1d52b1b9150c39c9a6517271690 |
| pbj_daily_nurse_staffing_2024Q2_ga_p006.json | af21478d2f17649e556dd299b910402a9a0e0f6e23c17c5005257f6fe3818174 |
| pbj_daily_nurse_staffing_2024Q2_ga_p007.json | 0ea63003f2f1183a1a373c4d347af231fa0c6556d0739e422c1cefc3c9d626f1 |
| pbj_daily_nurse_staffing_2024Q2_meta.json | 972d874e8ec955c093db9dcba23f5737c5cc4fcc5a503b93e7aaaed8110bf61a |
| pbj_daily_nurse_staffing_2024Q3_ga_p001.json | 006caf68bd4974edd714a31fd474580f6d05fc183e854ba6d7a6080af71aaec8 |
| pbj_daily_nurse_staffing_2024Q3_ga_p002.json | 50f99ca73047c80ee93745024ef6dcdc5f1926c92d887e16820798d91e533c78 |
| pbj_daily_nurse_staffing_2024Q3_ga_p003.json | e58748645c795ad4f0a9f2bdee61ae9a7b129eb467ccfe18a4e7285ade3632fa |
| pbj_daily_nurse_staffing_2024Q3_ga_p004.json | 675af4d4b9e459d3ee4d38ccac9a654b26e8853c42be8d2e2a3c19f5fe17066c |
| pbj_daily_nurse_staffing_2024Q3_ga_p005.json | cb6eb54b054ce99a89949b8ffbc621500878a16a06bce6628a13516bdb9ed870 |
| pbj_daily_nurse_staffing_2024Q3_ga_p006.json | 66ed1568b9372194fbaddb80da850a6a3f56190d2e55fed2b95c41575378ea22 |
| pbj_daily_nurse_staffing_2024Q3_ga_p007.json | 6af2b8949e8f1eb4101d8bf5d1b34e10656bc9223eab731282a707ad45ac39e3 |
| pbj_daily_nurse_staffing_2024Q3_meta.json | 32998e6d1e94fbdbc48437233c772ec87002115f03a522253784c292ddcbd2f1 |
| pbj_daily_nurse_staffing_2024Q4_ga_p001.json | cc3aac0cdaa3c19232ee457bbd3b7da8f72ed31b57e2ed2413f36781c3d0c44e |
| pbj_daily_nurse_staffing_2024Q4_ga_p002.json | 5a42777c0c143da74bd894c7ab0fa3d6507a34a0d1136a0ca522cedd0dde4f6a |
| pbj_daily_nurse_staffing_2024Q4_ga_p003.json | a81f78df0841e40d01b491fc9b6917621b9f04429729ef1c21cb4517705135fd |
| pbj_daily_nurse_staffing_2024Q4_ga_p004.json | 565f5d584ad022b04d8ec5389a983d16a6e0c9e3a491bfd7b71595997f723124 |
| pbj_daily_nurse_staffing_2024Q4_ga_p005.json | febddf2bb7b5f99078a4cf0192d7cd184dbfd735518b7de99078d83cd010fda3 |
| pbj_daily_nurse_staffing_2024Q4_ga_p006.json | 89f4254dd8c1b4989aaee40abb61fd9815e2d2b302bd71220d8efe33f24d375e |
| pbj_daily_nurse_staffing_2024Q4_ga_p007.json | 1e59d8edbc6132dd3fa453974edac6062ee5df669aba5ff710bcbea41a5f24e8 |
| pbj_daily_nurse_staffing_2024Q4_meta.json | 73f96dc0c34321ed019da5891e2f37ef04a16abe8c1c01147bc7d4f9fbacea21 |
| pbj_daily_nurse_staffing_2025Q1_ga_p001.json | 4aca3d8e868fbebcd33ab0b1d851d4b1630d4d1fb33595b763f73bede07a4646 |
| pbj_daily_nurse_staffing_2025Q1_ga_p002.json | 5288a39ae0226458aef74ba1602b16bbeb1a1bb7aafd0305278882476b908149 |
| pbj_daily_nurse_staffing_2025Q1_ga_p003.json | bd783d24c466691069680d173167b2d2d3b7985f57c713962cf401625f51d2f1 |
| pbj_daily_nurse_staffing_2025Q1_ga_p004.json | 98a2dd7cf57f8abde148b21b8e73a07fc2f90b7196fb1e06afb8955184268561 |
| pbj_daily_nurse_staffing_2025Q1_ga_p005.json | 27563ce3478895cb353bc029abdd3d3d2a4fe008572383345fc2920602826152 |
| pbj_daily_nurse_staffing_2025Q1_ga_p006.json | a17947185da28d65d467439274057cc8ce9425b3f4e3962188ef3376d9743f3e |
| pbj_daily_nurse_staffing_2025Q1_ga_p007.json | 3d00c5da51c1ef350e73f253ec7f6b1ef04e021e5efbcf49d9c9e747a84efce6 |
| pbj_daily_nurse_staffing_2025Q1_meta.json | 7af1781913c280b781e5b0182f370cf22787afc4deded32a3976b9f47f91b365 |
| pbj_daily_nurse_staffing_2025Q2_ga_p001.json | 909ac5b2413a563554be6824bc857d9be982595099bb2c3e73824a41b651395a |
| pbj_daily_nurse_staffing_2025Q2_ga_p002.json | bb4876b7e7c1d72029a94b9405a8ba13dac03d89753f86db2597cf9314a5b64f |
| pbj_daily_nurse_staffing_2025Q2_ga_p003.json | ff2cea5b86e5598dc37c5c5cba35628fa0631ecafb5501ef78f4302d340131a8 |
| pbj_daily_nurse_staffing_2025Q2_ga_p004.json | c9864a4af54a390080c4f93700405dec1af9581cc450b9d1147dc0f25ebeb679 |
| pbj_daily_nurse_staffing_2025Q2_ga_p005.json | e3c36da10de045663a1c8c597c2b64f0b0730f1b0baebdfd93b8ecda660de322 |
| pbj_daily_nurse_staffing_2025Q2_ga_p006.json | 288c39ed0c9b599ea4fa753be15cb918a50269499265aa0e8da9ab4b863ae243 |
| pbj_daily_nurse_staffing_2025Q2_ga_p007.json | c0116a04eae1aff0b46b0f0a7c371af4f460d585675dddc73cf08e6d78b4e695 |
| pbj_daily_nurse_staffing_2025Q2_meta.json | 6bca9899c9bcc2c0cd02419c3f1478fd712489c0c0e4ff18d83ea55814021249 |
| pbj_daily_nurse_staffing_2025Q3_ga_p001.json | 27aea883d79dd964922f316bff91e88fe67ad87f5476e520cb3a5150352e46b2 |
| pbj_daily_nurse_staffing_2025Q3_ga_p002.json | 34771e390d1e3f24267aa6d5df4e1f0e5cffe4bad5626cbb6e4e3a06cf798db9 |
| pbj_daily_nurse_staffing_2025Q3_ga_p003.json | 3a660e3a6e5ddee7d9cf7abdce7db989798e541f40a9c8ac15affe592dea2402 |
| pbj_daily_nurse_staffing_2025Q3_ga_p004.json | 0053c93ec52c61fad9ec37be1200112934f7d6abc1b7eadae126ffd33c44fba6 |
| pbj_daily_nurse_staffing_2025Q3_ga_p005.json | e78e69dfae5e38c67b92c75e4ae399b90db50a39e7e636fbb3963911e2ee6811 |
| pbj_daily_nurse_staffing_2025Q3_ga_p006.json | 898932d9e6e853136f527a19c548d269463b8bd68c0b30a55821004fde1e3d09 |
| pbj_daily_nurse_staffing_2025Q3_ga_p007.json | 11b7a98ec3041327477b3644d032aea421f3966afa96eac35ea6b94bede6347e |
| pbj_daily_nurse_staffing_2025Q3_meta.json | 80f2091a2a7905d4383cc4c1be1195bca766d1197b5bc72249048f5a8f1d8416 |
| pbj_daily_nurse_staffing_2025Q4_ga_p001.json | e12aeb00574c4891a88204c85e6e9b006bcb342543e22cc9268f1474869eb242 |
| pbj_daily_nurse_staffing_2025Q4_ga_p002.json | 30853ebe2e97e5d8792db261b1524134d6e9a59ef44f7304ad2bb5dcebe2cf05 |
| pbj_daily_nurse_staffing_2025Q4_ga_p003.json | 923afedd7f71b9b8f87bc310f1e8802c1a4c09e928628f6cdd757d9192f9a736 |
| pbj_daily_nurse_staffing_2025Q4_ga_p004.json | dd51e3f286fd350319ed5e086116d1eaa303bda2b7bf2efc88c2e874007462e9 |
| pbj_daily_nurse_staffing_2025Q4_ga_p005.json | 78fef5ed6086cb140c4126309ced9e0bd7135afadfaac6d648b69f011fb7b5b4 |
| pbj_daily_nurse_staffing_2025Q4_ga_p006.json | a5449a1fab917a1d783bcb0766848bab7f61aa291904f867ddf6bf7a2d59bbb2 |
| pbj_daily_nurse_staffing_2025Q4_ga_p007.json | ac10b0beda59cacb4ccfca4898cae1775934ccbefcceda0a91ca3fbe31c005f1 |
| pbj_daily_nurse_staffing_2025Q4_meta.json | 5cab11d29dbdf6cc9a47b454d28ebf5feb80a6ec57a53b3d6f1de1673c9c2afe |
| pbj_daily_nurse_staffing_2026Q1_ga_p001.json | 18643fcbe4628a841b2a40d543063ad0db5415e4d38c3b829a83e848d9eeb156 |
| pbj_daily_nurse_staffing_2026Q1_ga_p002.json | d4d4765b5a55755bb62930505180b87c7285e10b48fa2223dfc9f800005a4281 |
| pbj_daily_nurse_staffing_2026Q1_ga_p003.json | e36274c6102429da6bfabd60d0abbd34d05634d628bea3d62631b26994764a9d |
| pbj_daily_nurse_staffing_2026Q1_ga_p004.json | 3eb2d1ff4d24b0733c9092c84f3d85c0704cb3443b6cc0c14cbb843798604058 |
| pbj_daily_nurse_staffing_2026Q1_ga_p005.json | 06957c9653a3ba4c5249fb06c8d2e4258f2f57e5279f25599279589f207c2c83 |
| pbj_daily_nurse_staffing_2026Q1_ga_p006.json | 7dd9af2830f8ee5b2263d7987addc4601e00d0514652616b4c07d64f9a5c385f |
| pbj_daily_nurse_staffing_2026Q1_ga_p007.json | 7ecccc54d9e98d18accb430600d02112f48a58c47e420e48614a95ca9d1a514a |
| pbj_daily_nurse_staffing_2026Q1_meta.json | 7477a0fcf262def6691db1c6f09551309e0749ccd5970ec43659e7032cba675f |

## Summary

Daily nurse staffing hours reported by every Georgia nursing home through the Payroll-Based Journal, with the day's MDS resident census: total, employee and contract hours for RN directors of nursing, RNs with administrative duties, RNs, LPNs with administrative duties, LPNs, certified nurse aides, nurse aides in training and medication aides. This is the source of CMS's staffing star rating and hours-per-resident-day measures.

Georgia rows and facilities per quarter:

| Quarter | Rows | Facilities | Quarter | Rows | Facilities |
|---|---|---|---|---|---|
| 2017Q1 | 29,790 | 331 | 2021Q4 | 31,254 | 342 |
| 2017Q2 | 30,121 | 331 | 2022Q1 | 30,690 | 341 |
| 2017Q3 | 31,464 | 342 | 2022Q2 | 31,395 | 345 |
| 2017Q4 | 31,740 | 345 | 2022Q3 | 31,556 | 343 |
| 2018Q1 | 31,140 | 346 | 2022Q4 | 32,292 | 351 |
| 2018Q2 | 31,304 | 344 | 2023Q1 | 31,770 | 353 |
| 2018Q3 | 32,016 | 348 | 2023Q2 | 32,123 | 353 |
| 2018Q4 | 31,924 | 347 | 2023Q3 | 32,292 | 351 |
| 2019Q1 | 31,680 | 352 | 2023Q4 | 32,016 | 348 |
| 2019Q2 | 31,941 | 351 | 2024Q1 | 31,941 | 351 |
| 2019Q3 | 32,016 | 348 | 2024Q2 | 32,032 | 352 |
| 2019Q4 | 32,476 | 353 | 2024Q3 | 32,292 | 351 |
| 2020Q1 | 24,570 | 270 | 2024Q4 | 32,476 | 353 |
| 2020Q2 | 31,759 | 349 | 2025Q1 | 31,500 | 350 |
| 2020Q3 | 32,476 | 353 | 2025Q2 | 31,850 | 350 |
| 2020Q4 | 32,384 | 352 | 2025Q3 | 32,292 | 351 |
| 2021Q1 | 31,590 | 351 | 2025Q4 | 32,108 | 349 |
| 2021Q2 | 31,759 | 349 | 2026Q1 | 31,410 | 349 |
| 2021Q3 | 32,384 | 352 | | | |

2020Q1 is short (270 facilities): CMS waived PBJ submission for that quarter during the COVID-19 emergency.

## Measure-Family Assessment

- **Families found**: 1
- **Verdict**: SINGLE TOPIC

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | Nurse staff hours worked per resident day | Hrs_* (8 staff types × total/employee/contract), MDScensus | total nurse staffing hours per resident day (sum of RN + LPN + CNA (+ NA in training, med aide) hours / MDScensus), rolled up to facility × quarter as the doc proposes | `health/cms/nursing_home_staffing` |

Staff-type hours are subsets of total nursing hours (subset hierarchy), employee/contract are subsets of each type's total, and MDScensus is the denominator (`metric_component`).

## Eras

All 37 quarters have 33 columns (34 in 2021Q4) with the same meaning; the **spellings** change. Representative file: 2026Q1.

| Era | Quarters | Column spelling |
|---|---|---|
| 1 | 2017Q1 | lower case; `hrs_rn_donadmin` in place of `hrs_rndon` (it equals `hrs_rndon_emp + hrs_rndon_ctr` on every row: the RN DON total), `hrs_lpn_admin`, `hrs_na_trn` |
| 2 | 2017Q2 | lower case; `hrs_rndon` present, and a column named `hrs_rn_donadmin` sits where `hrs_medaide_ctr` belongs (no `hrs_medaide_ctr`); it equals `hrs_medaide − hrs_medaide_emp` on 92.8% of rows — **unverified label; check against the national CSV before use** |
| 3 | 2017Q3–2017Q4 | lower case (`hrs_rndon`, `hrs_lpn_admin`, `hrs_na_trn`) |
| 4 | 2018Q1–2018Q3, 2020Q1, 2020Q4–2026Q1 | dictionary spelling: `PROVNUM, PROVNAME, CITY, STATE, COUNTY_NAME, COUNTY_FIPS, CY_Qtr, WorkDate, MDScensus, Hrs_RNDON(_emp/_ctr), Hrs_RNadmin(_emp/_ctr), Hrs_RN(_emp/_ctr), Hrs_LPNadmin(_emp/_ctr), Hrs_LPN(_emp/_ctr), Hrs_CNA(_emp/_ctr), Hrs_NAtrn(_emp/_ctr), Hrs_MedAide(_emp/_ctr)`; 2021Q4 adds `incomplete` |
| 5 | 2018Q4–2020Q3 (except 2020Q1) | lower case of the dictionary names (`hrs_lpnadmin`, `hrs_natrn`) |

| Column | Description |
|--------|-------------|
| PROVNUM | CCN (6 digits, e.g. "115668") |
| PROVNAME, CITY, STATE | Facility name, city, "GA" |
| COUNTY_NAME, COUNTY_FIPS | County name (title case); county FIPS without the state ("089"; 141 distinct in 2026Q1) |
| CY_Qtr | Calendar quarter "YYYYQn" |
| WorkDate | Day "YYYYMMDD" |
| MDScensus | Residents that day (MDS) |
| Hrs_RNDON, _emp, _ctr | RN director of nursing hours: total, employee, contract |
| Hrs_RNadmin, _emp, _ctr | RN with administrative duties |
| Hrs_RN, _emp, _ctr | RN |
| Hrs_LPNadmin, _emp, _ctr | LPN with administrative duties |
| Hrs_LPN, _emp, _ctr | LPN |
| Hrs_CNA, _emp, _ctr | Certified nurse aide |
| Hrs_NAtrn, _emp, _ctr | Nurse aide in training |
| Hrs_MedAide, _emp, _ctr | Medication aide / technician |
| incomplete (2021Q4 only) | "1" on 710 Georgia rows, "0" on 30,544 (CMS flag for incomplete submissions; not in the dictionary) |

#### Sample Data (2026Q1)

```
PROVNUM=115668 | PROVNAME=PRUITTHEALTH - SUNRISE | CITY=MOULTRIE | COUNTY_NAME=Colquitt | COUNTY_FIPS=071 | CY_Qtr=2026Q1 | WorkDate=20260122 | MDScensus=58 | Hrs_RNDON=8 | Hrs_RNadmin=21.5 | Hrs_RN=22.25 | Hrs_LPN=42.5 | Hrs_CNA=97.73 | Hrs_MedAide=12.25 (all _ctr = 0)
PROVNUM=115631 | PROVNAME=PRUITTHEALTH - GRANDVIEW | CITY=ATHENS | COUNTY_NAME=Clarke | COUNTY_FIPS=059 | WorkDate=20260307 | MDScensus=64 | Hrs_RNDON=0 | Hrs_RN=15 | Hrs_LPN=67.5 | Hrs_CNA=96.75
PROVNUM=115272 | PROVNAME=JOE-ANNE BURGIN HEALTH AND REH… | CITY=CUTHBERT | COUNTY_NAME=Randolph | COUNTY_FIPS=243 | WorkDate=20260327 | MDScensus=77 | Hrs_RNDON=8 | Hrs_RN=24.08 | Hrs_LPNadmin=8.62 | Hrs_LPN=38.59 | Hrs_CNA=167.45 | Hrs_MedAide=67.08
```

#### Statistics (2026Q1, 31,410 rows)

| Column | Mean | Min | Median | Max |
|--------|------|-----|--------|-----|
| MDScensus | 90.4 | 5 | 83 | 310 |
| Hrs_RNDON | 5.35 | 0 | 8 | 30.5 |
| Hrs_RNadmin | 9.84 | 0 | 8 | 92.18 |
| Hrs_RN | 26.79 | 0 | 21.75 | 264.56 |
| Hrs_LPNadmin | 5.90 | 0 | 0 | 88.75 |
| Hrs_LPN | 77.25 | 0 | 67.0 | 361.5 |
| Hrs_CNA | 172.62 | 0 | 152.75 | 710.96 |
| Hrs_NAtrn | 1.56 | 0 | 0 | 137.07 |
| Hrs_MedAide | 16.60 | 0 | 0 | 201.07 |
| contract hours (_ctr) | 0.006–4.68 | 0 | 0 | 268.27 (CNA) |

#### Null Counts

None: no nulls or empty strings in 2026Q1 (all 33 columns complete; no MDScensus of 0).

#### Categorical Columns

| Column | Distinct Values |
|--------|----------------|
| STATE | GA |
| CY_Qtr | one value per file (the quarter) |
| COUNTY_NAME / COUNTY_FIPS | 141 counties in 2026Q1 |
| incomplete (2021Q4) | 0 (30,544), 1 (710) |

#### Suppression Markers

None: every hours and census value is numeric text ("8", "21.5", "0.00" in 2017 files).

## ETL Considerations

- Map the five column spellings (and the 2017 `hrs_rn_donadmin` cases) to one set before concatenating; require every expected column per quarter. Resolve the 2017Q2 mislabeled column (compare with the national CSV `PBJ_Nurse_2017_Q2_utrm-5phx.csv` named in its `_meta.json`) or exclude med-aide contract hours for that quarter.
- `COUNTY_FIPS` is 3 digits: prefix "13" for the 5-digit county FIPS.
- Hours per resident day = sum of hours / sum of MDScensus over the facility's days (pooled ratio, not an average of daily ratios). Days with zero census do not occur in 2026Q1 but check older quarters.
- 2020Q1 is incomplete by design (COVID-19 waiver): flag it, do not read it as a staffing drop. The 2021Q4 `incomplete` flag marks partial submissions.
- Facility grain needs the deferred `health_facilities` dimension (docs D1); a county roll-up is possible from `COUNTY_FIPS` directly.
- The non-nurse staffing PBJ series (`b497431a-…`) and employee-detail series were not pulled.

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| PROVNUM | fact_key | ccn | FK to `health_facilities` |
| PROVNAME, CITY, COUNTY_NAME | dimension_attribute | — | facility dimension |
| STATE | not_in_gold | — | constant |
| COUNTY_FIPS | fact_key (or dimension attribute) | county_fips | "13" + 3 digits |
| CY_Qtr | fact_key | year + quarter | quarterly roll-up |
| WorkDate | not_in_gold | — | aggregated to quarter (or kept for a daily table) |
| MDScensus | fact_metric | num_resident_days | count, `metric_component` denominator |
| Hrs_* totals | fact_metric | hours_rn, hours_lpn, hours_cna, … | hours (count-like), subsets of total |
| Hrs_*_emp / _ctr | fact_metric | hours_*_employee / _contract | subsets |
| (derived) | fact_metric | total_nurse_hours_per_resident_day | key metric (ratio) |
| incomplete | fact_categorical / not_in_gold | — | 2021Q4 only |

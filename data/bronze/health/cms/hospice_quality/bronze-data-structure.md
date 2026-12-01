# hospice_quality — Bronze Data Structure

## Overview

- Topic: hospice_quality (D6 in `docs/health-data-sources.md`)
- Source: cms (CMS Provider Data Catalog / Care Compare): `yc9t-dgbk` "Hospice - General Information" and `252m-zfp9` "Hospice - Provider Data"
- Files: `hospice_general_information_ga_p001.json` (261 rows), `hospice_provider_data_ga_p001.json` … `_p012.json` (17,748 rows, 1,500 a page), the two metastore records (`*_metadata.json`) and CMS's `HOSPICE_Data_Dictionary.pdf` (v14.3, May 2026; Table 16 defines the footnote codes). Releases: general information modified 2026-08-19, provider data modified 2026-08-07, both released 2026-08-26.
- Unreadable files: none
- Year representation: no year column. Each provider-data row carries `measure_date_range` ("MM/DD/YYYY - MM/DD/YYYY"): 01/01/2023–12/31/2024 (Hospice Care Index, 8,874 rows), 10/01/2024–09/30/2025 (HIS quality measures, 4,176), 01/01/2024–12/31/2024 (patient and service characteristics, 4,176), 01/01/2022–12/31/2024 (levels-of-care flags, 522).
- Filename-to-data year offset: no year in filenames; windows end 9–20 months before the release
- Detail levels: facility (hospice, keyed by CCN). `countyparish` gives the hospice's county name (67 counties); no FIPS.
- Percentage scale: `score` 0–100 for percent measures; the Hospice Care Index overall score is 0–10; spending in dollars; minutes; census in patients; some measures Yes/No.
- Checksums generated: see File Checksums

## Source Provenance

Copied from `_provenance.md`:

| File(s) | Source | URL | Retrieved (UTC) | Method |
|---------|--------|-----|-----------------|--------|
| hospice_general_information_ga_p???.json | Hospice - General Information (`yc9t-dgbk`), Georgia rows (`state` = GA), datastore query pages of up to 1500 rows in `record_number` order, as served | https://data.cms.gov/provider-data/api/1/datastore/query/yc9t-dgbk/0?conditions[0][property]=state&conditions[0][value]=GA&conditions[0][operator]==&sorts[0][property]=record_number&sorts[0][order]=asc&rowIds=true&limit=1500&offset={0,1500,...}&count=true&schema={true on the first page, false after} | 2026-10-24 | scripted fetch, Provider Data Catalog datastore API (Georgia filter) |
| hospice_general_information_metadata.json | Hospice - General Information: the dataset's metastore record (release dates, download URL, description), as served | https://data.cms.gov/provider-data/api/1/metastore/schemas/dataset/items/yc9t-dgbk | 2026-10-24 | scripted fetch |
| hospice_provider_data_ga_p???.json | Hospice - Provider Data (`252m-zfp9`), Georgia rows (`state` = GA), datastore query pages of up to 1500 rows in `record_number` order, as served | https://data.cms.gov/provider-data/api/1/datastore/query/252m-zfp9/0?conditions[0][property]=state&conditions[0][value]=GA&conditions[0][operator]==&sorts[0][property]=record_number&sorts[0][order]=asc&rowIds=true&limit=1500&offset={0,1500,...}&count=true&schema={true on the first page, false after} | 2026-10-24 | scripted fetch, Provider Data Catalog datastore API (Georgia filter) |
| hospice_provider_data_metadata.json | Hospice - Provider Data: the dataset's metastore record (release dates, download URL, description), as served | https://data.cms.gov/provider-data/api/1/metastore/schemas/dataset/items/252m-zfp9 | 2026-10-24 | scripted fetch |
| HOSPICE_Data_Dictionary.pdf | CMS data dictionary named by the metastore record (`describedBy`) of `yc9t-dgbk`, `252m-zfp9` | https://data.cms.gov/provider-data/sites/default/files/data_dictionaries/hospice/HOSPICE_Data_Dictionary.pdf | 2026-10-24 | scripted fetch |

- **Listed on**: https://data.cms.gov/provider-data/dataset/yc9t-dgbk ; https://data.cms.gov/provider-data/dataset/252m-zfp9
- **Coverage**: Current release: Georgia rows
- **Re-runnable**: existing files are skipped; pass `--force` to re-download.
- **Citation**: Centers for Medicare & Medicaid Services, Provider Data Catalog (Care Compare), data.cms.gov/provider-data.
- `yc9t-dgbk` Hospice - General Information: modified 2026-08-19, released 2026-08-26; the full national CSV of this release is https://data.cms.gov/provider-data/sites/default/files/resources/18afea60c672e37d2f0d6e8ed984eaa6_1787169953/Hospice_General-Information_Aug2026_2.csv
- `252m-zfp9` Hospice - Provider Data: modified 2026-08-07, released 2026-08-26; the full national CSV of this release is https://data.cms.gov/provider-data/sites/default/files/resources/55feed84280900d392830eea2f2426de_1786385144/Hospice_Provider_Aug2026.csv
- Each dataset is a current snapshot (CMS replaces it at each refresh); a dataset is skipped when its `_metadata.json` (written last) exists, and `--force` replaces its pages with the then-current release. The page count was checked against the query's `count` and the distinct `record_number`s, and the release date before and after paging.

## File Checksums

Generated: 2026-10-24 (copied from `_provenance.md`, which hashes every data file)

| File | SHA-256 |
|------|---------|
| HOSPICE_Data_Dictionary.pdf | bd036e661a5a2f047fd8d7e01b63cbb99dbc127104245461d8425ca21c22fae9 |
| hospice_general_information_ga_p001.json | bf9d2f4f6d58cd3374096207aa2e758a4e990ca7673af8aa6e13ed1ec7f4a587 |
| hospice_general_information_metadata.json | 24234eff504930c9ab123737204ce1eea410c9335a7b4d6f2dafb62ac0cd2c2e |
| hospice_provider_data_ga_p001.json | dd9252f16254f2ba5b8acfc7b0061c6945d9aa9f1b1d272ca4e4da176875453a |
| hospice_provider_data_ga_p002.json | 23bcedaa6b373be8dd472508fc0de5fc6ab9d97facce15e268c85b5f4c8f3c5a |
| hospice_provider_data_ga_p003.json | 2eb8b0a28cf0e095dfadf15fb935d38513deb9432bdc1d7561c53b042f934fcb |
| hospice_provider_data_ga_p004.json | 010304659a4b7a88ecfc5284f5938dbc5ca16ea9e46425e51a92c9bb24e7de53 |
| hospice_provider_data_ga_p005.json | 4269fd3173cdb8091fa30ee8914997623cc518afdd2c45913382bec97b234d31 |
| hospice_provider_data_ga_p006.json | 2e5665a9cbd13375cd3431751cc021a4852c8c0829d0cdfaa0a96519da3f0e84 |
| hospice_provider_data_ga_p007.json | cef5d1cd01b5ce3e85b20e035a13db5d9f1e7b1b7c102855f867533007e364fd |
| hospice_provider_data_ga_p008.json | 0f6c3b22ff843427f53a7b69733cf7e58536bfa3a6b1f347ef5293205e62d745 |
| hospice_provider_data_ga_p009.json | fa831dee763761967e6d611c74a6289221c6227c8bbeef3e0b27aa09c3ac15e5 |
| hospice_provider_data_ga_p010.json | 98c922f216513f35b2da2f1b409b1f01cce6c50e821452aaa9eb252958438a55 |
| hospice_provider_data_ga_p011.json | a3bb6732e000d24656f66680588e2d1b9c3e4fff538d6d1c9d057455fa8f4abd |
| hospice_provider_data_ga_p012.json | bea903823865d1ebdff09e2da46fab4597220db94451d9c159262e2836d6fa90 |
| hospice_provider_data_metadata.json | a1ae389d5cb83ff9dd37453a6d713a68dde5c8108b2970a7775447bc9d67ca7c |

## Summary

Care Compare hospice measures for the 261 Medicare-certified hospices located in Georgia, in long form (one row per hospice × measure code, 68 codes, every hospice has all 68): Hospice Item Set quality measures (treatment preferences, beliefs and values, pain and dyspnea screening/assessment/treatment, bowel regimen for opioids, composite process measure, visits in the last days of life) as observed percent + denominator; the claims-based Hospice Care Index (overall score and ten indicators, each observed value + denominator + national percentile); and hospice PUF characteristics (average daily census, share of care by setting, share of patients by primary diagnosis, Medicare Advantage / dual-eligible flags, levels-of-care flags). The general-information file lists each hospice's address, county, ownership and certification date. CAHPS hospice survey results (`gxki-hrr8`) and ZIP service areas (`95rg-2usp`) were not pulled.

JSON shape per page: `{"results": [...], "count": N, "schema": {...} (page 1 only), "query": {...}}`; every value is a string.

## Measure-Family Assessment

- **Families found**: 3 (plus facility attributes)
- **Verdict**: SPLIT REQUIRED (recommended) into up to three topics; `hospice_quality` (the doc's id) should hold family 1.

| Family | Event measured | Metric columns (`measure_code`s) | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | Hospice Item Set quality process measures (share of a hospice's patient stays meeting the measure) | H_001_01 … H_008_01, H_011_01: `_OBSERVED` (percent) + `_DENOMINATOR` (stays) | observed percent (proportion, ÷100); denominator as `metric_component` | `hospice_quality` |
| 2 | Hospice Care Index (claims-based composite; 10 indicators of care patterns) | H_012_00_OBSERVED (overall 0–10) + H_012_00_NUMBEROFCLAIMS; H_012_01 … H_012_10 `_OBSERVED`, `_DENOMINATOR`, `_PERCENTILE` | H_012_00_OBSERVED (score); indicators as a `measure` categorical with mixed units (%, $, minutes) — a pivoted table would need a per-measure unit, so indicators may need their own wide columns | `hospice_care_index` |
| 3 | Hospice patient and service mix (PUF context, not quality) | Average_Daily_Census, Care_Provided_* (7), Pct_Pts_w_* (6), Bene_MA_Pct, Bene_Dual_Pct, Provided_Home_Care_only, Provided_Home_Care_and_other | — (descriptive; mixed units and Yes/No flags) | `hospice_patient_mix` (or facility-dimension attributes; low priority) |

Each proposed topic runs its own pipeline against this shared directory.

## Eras

### Era 1: hospice_general_information (current release), 261 rows × 13 columns

| Column | Description |
|--------|-------------|
| record_number | Datastore row number (API) |
| cms_certification_number_ccn | CCN, 6 characters (e.g. "111537", "851562"; Georgia hospice CCNs are `11` + `15xx`/`16xx` or `851xxx`) |
| facility_name, address_line_1, address_line_2, citytown, state, zip_code | Name and address ("-" = no line 2) |
| countyparish | County name, upper case (67 distinct) |
| telephone_number | Facility phone "(NNN) NNN-NNNN" |
| cms_region | CMS region number ("4" for all rows) |
| ownership_type | For-Profit / Non-Profit / Other / empty |
| certification_date | MM/DD/YYYY (1983–2025) |

Sample:

```
record_number=23231 | ccn=851562 | facility_name=ADORATION HOSPICE | citytown=DALTON | zip_code=30721 | countyparish=WHITFIELD | cms_region=4 | ownership_type= | certification_date=09/26/2022
record_number=23151 | ccn=851545 | facility_name=BLUE SUMMIT HOSPICE AND PALLIATIVE CARE,… | citytown=SNELLVILLE | countyparish=GWINNETT | ownership_type=For-Profit | certification_date=05/21/2021
record_number=3601  | ccn=111537 | facility_name=PHOEBE SUMTER HOSPICE | citytown=AMERICUS | countyparish=SUMTER | ownership_type=Non-Profit | certification_date=08/03/1994
```

Null counts: no JSON nulls; empty strings in `ownership_type` (56) and `address_line_2` (1).

Categorical columns: `state` GA (261); `cms_region` 4 (261); `ownership_type` For-Profit (160), Non-Profit (26), Other (19), "" (56); `address_line_2` "-" (258), "SUITE 127" (1), "SUITE 2F" (1), "" (1).

### Era 1b: hospice_provider_data (current release), 17,748 rows × 16 columns

| Column | Description |
|--------|-------------|
| record_number | Datastore row number |
| cms_certification_number_ccn … cms_region | Same facility columns as general information (repeated on each row) |
| measure_code | CMS measure code (68 values, below) |
| measure_name | Measure label (38 distinct; several codes share a name) |
| score | Value: number (thousands commas on 1,002 rows), "Yes"/"No", or a "Not Available" marker |
| footnote | Footnote code(s), comma-separated ("-" = none) |
| measure_date_range | Reporting window "MM/DD/YYYY - MM/DD/YYYY" |

Sample:

```
record_number=1580251 | ccn=851563 | facility_name=AGAPE HOSPICE CARE OF CLARKE COUNTY, LLC | countyparish=CLARKE | measure_code=Pct_Pts_w_Dementia | score=44 | footnote=- | measure_date_range=01/01/2024 - 12/31/2024
record_number=1574531 | ccn=851545 | measure_code=Bene_MA_Pct | measure_name=Hospice served at least 1 patient enrolled in Medicare Advantage… | score=Yes | footnote=-
record_number=244846  | ccn=111537 | measure_code=H_005_01_OBSERVED | measure_name=Hospice and Palliative Care Dyspnea Screening | score=99.32 | footnote=- | measure_date_range=10/01/2024 - 09/30/2025
```

Statistics: `score` numeric values 0 – 7,001,385 (the largest are H_012_07 per-beneficiary spending denominators / dollars); 2,641 distinct values. Null counts: no JSON nulls; `address_line_2` empty on 68 rows.

Measure codes (each 261 rows = one per hospice):

| Codes | Name | Window |
|-------|------|--------|
| Average_Daily_Census | Average Daily Census | 2024 |
| Bene_Dual_Pct, Bene_MA_Pct | Served ≥1 dual-eligible / Medicare Advantage patient (Yes/No) | 2024 |
| Care_Provided_Assisted_Living, _Home, _Inpatient_Hospice, _Inpatient_Hospital, _Nursing_Facility, _Skilled_Nursing, _other_locations | Care provided in each setting (% of days) | 2024 |
| Pct_Pts_w_Cancer, _Circ_Heart_Disease, _Dementia, _Resp_Disease, _Stroke, _other_conditions | Percent of patients by primary diagnosis | 2024 |
| Provided_Home_Care_only, Provided_Home_Care_and_other | Levels of care provided (Yes/No) | 2022–2024 |
| H_001_01 … H_008_01, H_011_01 × {_DENOMINATOR, _OBSERVED} | Treatment Preferences; Beliefs & Values Addressed; Pain Screening; Pain Assessment; Dyspnea Screening; Dyspnea Treatment; Opioid patients given a bowel regimen; Composite Process Measure; Visits in the Last Days of Life (H_011: 2023–2024) | 10/2024–09/2025 |
| H_012_00_NUMBEROFCLAIMS, H_012_00_OBSERVED | Hospice Care Index overall score (0–10) and claims count | 2023–2024 |
| H_012_01 … H_012_10 × {_DENOMINATOR, _OBSERVED, _PERCENTILE} | CHC/GIP provided (% days); Gaps in nursing visits (% elections); Early live discharges; Late live discharges; Burdensome transitions Type 1; Type 2 (% live discharges); Per-beneficiary spending ($); Nurse care minutes per routine home care day; Skilled nursing minutes on weekends (% minutes); Visits near death (% decedents) | 2023–2024 |

#### Categorical Columns

| Column | Distinct Values (count) |
|--------|----------------|
| footnote | "-" (13,574), 2 (1,366), 1 (999), 14 (897), 13 (454), 12 (382), "2,5" (48), "1,5" (16), "1,2" (12) |
| measure_date_range | 01/01/2023 - 12/31/2024 (8,874), 10/01/2024 - 09/30/2025 (4,176), 01/01/2024 - 12/31/2024 (4,176), 01/01/2022 - 12/31/2024 (522) |
| measure_code / measure_name | 68 / 38, listed above |

Footnote codes (dictionary Table 16): 1 too few eligible cases; 2 data not available for the period (new provider or no data); 5 shorter period than required; 12 no PUF data for the years; 13 1–10 patients (suppressed for privacy; also diagnosis shares above 75%); 14 value reflects only the refresh's data year.

#### Suppression Markers

| Column | Non-Numeric Values (count) |
|--------|-------------------|
| score | "Not Available" (3,277), "Yes" (667), "No" (223), "Not Available(12)" (38) |

## ETL Considerations

- `score` mixes numbers, Yes/No flags and "Not Available" markers; split by `measure_code` before casting, strip thousands commas, map "Not Available" / "Not Available(12)" to NULL with `null_meaning` from the footnote. Footnote 13 is CMS's privacy suppression (1–10 patients): `zero_is_real` questions do not arise, but suppressed cells must stay NULL.
- Footnote is a comma list ("2,5"); treat as a set, not one code.
- Units differ by code (percent, 0–10 index, dollars, minutes, patients, Yes/No): one `measure` categorical cannot carry one `unit` — this is why the families split (see above).
- County is a name (`countyparish`), not FIPS; get FIPS via CCN → POS (hospices are in the iQIES POS file) or a county-name crosswalk.
- A hospice serves patients in many counties (ZIP service areas in `95rg-2usp`); measures describe the hospice's patients, not county residents.
- Snapshot only: history lives in the Care Compare hospice archives (not pulled).
- Facility grain needs the deferred `health_facilities` dimension (docs D1).

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| record_number | not_in_gold | — | API row id |
| cms_certification_number_ccn | fact_key | ccn | FK to `health_facilities` |
| facility_name, address_line_1/2, citytown, state, zip_code, countyparish, telephone_number, cms_region, ownership_type, certification_date | dimension_attribute | — | facility dimension |
| measure_code (family 1 codes, suffix removed) | fact_categorical | measure | H_001 … H_011 |
| score where code ends `_OBSERVED` | fact_metric | pct_meeting (family 1) / hci_score, indicator value (family 2) | proportion ÷100 for percent measures |
| score where code ends `_DENOMINATOR` / `_NUMBEROFCLAIMS` | fact_metric | num_stays / num_claims | count, `metric_component` denominator |
| score where code ends `_PERCENTILE` | fact_metric | national_percentile | percentile |
| score for family 3 codes | fact_metric | (family 3 topic) | mixed units |
| measure_name | not_in_gold | — | label (contract description) |
| footnote | fact_categorical | footnote / null_meaning | comma list |
| measure_date_range | fact_categorical | reporting_period (or `year_meaning`) | window per measure |

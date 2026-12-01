# inpatient_rehab_quality — Bronze Data Structure

## Overview

- Topic: inpatient_rehab_quality (D6 in `docs/health-data-sources.md`; the doc gave no dataset id)
- Source: cms (CMS Provider Data Catalog / Care Compare): `7t8x-u3ir` "Inpatient Rehabilitation Facility - General Information" and `v9e4-nwhh` "Inpatient Rehabilitation Facility - Provider Data"
- Files: `irf_general_information_ga_p001.json` (34 rows), `irf_provider_data_ga_p001.json` + `_p002.json` (2,210 rows), the two metastore records (`*_metadata.json`) and CMS's `IRF_Data_Dictionary.pdf` (IRF QRP data dictionary, September 2026; Table 10 defines the footnotes). Releases: general information modified 2026-08-12, provider data modified 2026-09-11 (see `_provenance.md` notes for release dates).
- Unreadable files: none
- Year representation: no year column; provider-data rows carry `start_date` / `end_date` (MM/DD/YYYY) per measure: 10/01/2022–09/30/2024 (MSPB), 10/01/2023–09/30/2025 (claims-based PPR/DTC), 10/01/2024–09/30/2025 (NHSN infections), 10/01/2024–03/31/2025 (HCP flu vaccination), 01/01/2025–12/31/2025 (assessment-based measures). `measure_date_range` is "-" on every row.
- Filename-to-data year offset: no year in filenames
- Detail levels: facility (IRF, keyed by CCN). 34 Georgia IRFs: 12 freestanding rehabilitation hospitals (CCN `1130xx`) and 22 rehabilitation units inside acute hospitals (CCN `11Txxx`, the unit's own CCN). `countyparish` gives the county name (22 counties); no FIPS.
- Percentage scale: observed rates 0–100; SIRs ratios; MSPB score a ratio around 1; counts.
- Checksums generated: see File Checksums

## Source Provenance

Copied from `_provenance.md`:

| File(s) | Source | URL | Retrieved (UTC) | Method |
|---------|--------|-----|-----------------|--------|
| irf_general_information_ga_p???.json | Inpatient Rehabilitation Facility - General Information (`7t8x-u3ir`), Georgia rows (`state` = GA), datastore query pages of up to 1500 rows in `record_number` order, as served | https://data.cms.gov/provider-data/api/1/datastore/query/7t8x-u3ir/0?conditions[0][property]=state&conditions[0][value]=GA&conditions[0][operator]==&sorts[0][property]=record_number&sorts[0][order]=asc&rowIds=true&limit=1500&offset={0,1500,...}&count=true&schema={true on the first page, false after} | 2026-10-24 | scripted fetch, Provider Data Catalog datastore API (Georgia filter) |
| irf_general_information_metadata.json | Inpatient Rehabilitation Facility - General Information: the dataset's metastore record (release dates, download URL, description), as served | https://data.cms.gov/provider-data/api/1/metastore/schemas/dataset/items/7t8x-u3ir | 2026-10-24 | scripted fetch |
| irf_provider_data_ga_p???.json | Inpatient Rehabilitation Facility - Provider Data (`v9e4-nwhh`), Georgia rows (`state` = GA), datastore query pages of up to 1500 rows in `record_number` order, as served | https://data.cms.gov/provider-data/api/1/datastore/query/v9e4-nwhh/0?conditions[0][property]=state&conditions[0][value]=GA&conditions[0][operator]==&sorts[0][property]=record_number&sorts[0][order]=asc&rowIds=true&limit=1500&offset={0,1500,...}&count=true&schema={true on the first page, false after} | 2026-10-24 | scripted fetch, Provider Data Catalog datastore API (Georgia filter) |
| irf_provider_data_metadata.json | Inpatient Rehabilitation Facility - Provider Data: the dataset's metastore record (release dates, download URL, description), as served | https://data.cms.gov/provider-data/api/1/metastore/schemas/dataset/items/v9e4-nwhh | 2026-10-24 | scripted fetch |
| IRF_Data_Dictionary.pdf | CMS data dictionary named by the metastore record (`describedBy`) of `7t8x-u3ir`, `v9e4-nwhh` | https://data.cms.gov/provider-data/sites/default/files/data_dictionaries/inpatient/IRF_Data_Dictionary.pdf | 2026-10-24 | scripted fetch |

- **Listed on**: https://data.cms.gov/provider-data/dataset/7t8x-u3ir ; https://data.cms.gov/provider-data/dataset/v9e4-nwhh
- **Coverage**: Current release: Georgia rows
- **Re-runnable**: existing files are skipped; pass `--force` to re-download.
- **Citation**: Centers for Medicare & Medicaid Services, Provider Data Catalog (Care Compare), data.cms.gov/provider-data.
- `7t8x-u3ir` Inpatient Rehabilitation Facility - General Information: modified 2026-08-12, released 2026-09-23; the full national CSV of this release is https://data.cms.gov/provider-data/sites/default/files/resources/dfc1c2f6b3882096ee5eff28272b1028_1788977188/Inpatient_Rehabilitation_Facility-General_Information_Sep2026.csv
- `v9e4-nwhh` Inpatient Rehabilitation Facility - Provider Data: modified 2026-09-11, released 2026-09-23; the full national CSV of this release is https://data.cms.gov/provider-data/sites/default/files/resources/951b6ffd298db4857dd89edc81ee1364_1789157136/Inpatient_Rehabilitation_Facility-Provider_Data_Sep2026_2.csv
- Each dataset is a current snapshot (CMS replaces it at each refresh); a dataset is skipped when its `_metadata.json` (written last) exists, and `--force` replaces its pages with the then-current release. The page count was checked against the query's `count` and the distinct `record_number`s, and the release date before and after paging.

## File Checksums

Generated: 2026-10-24 (copied from `_provenance.md`, which hashes every data file)

| File | SHA-256 |
|------|---------|
| IRF_Data_Dictionary.pdf | 6c2d1c388a98f992455d1bef3bb8874e2c9e281aa9b573e9134ca887ff90867b |
| irf_general_information_ga_p001.json | 82ec2a8a2faf9885328eb965ee4b10df3163502dd2ba3e984e5bb7346a1d87f9 |
| irf_general_information_metadata.json | 5ef23bb2eaa67414c9a89afacb835f8597c00d71205514185dcb2804ad8808bc |
| irf_provider_data_ga_p001.json | 80d4748de690592b76261a534d029e3c0dc7bb0f6ce018579d14f7864e0722a5 |
| irf_provider_data_ga_p002.json | bd08ab7b9e6f7185e0419e67d8d6c4501c531df08b42506549728445b83a45b7 |
| irf_provider_data_metadata.json | 93b47ead8e4b501bac6404faf172143d9f70f8a7bfdbc70d63602155bc2ae47c |

## Summary

IRF Quality Reporting Program measures for Georgia's 34 inpatient rehabilitation facilities, long form (one row per facility × measure code; 65 codes, each facility has all 65): two NHSN infection measures (CAUTI, C. difficile) as standardized infection ratios with infections, predicted infections, device/patient days and confidence limits; assessment-based shares (self-care and mobility at discharge, falls with major injury, new or worsened pressure ulcers with an adjusted rate, medication review follow-up, medication list transfer to the next provider and to the patient, combined self-care and mobility); health care personnel flu vaccination; claims-based potentially preventable readmissions (30 days after discharge and within stay), discharge to community (risk-standardized rates, confidence limits, performance category) and Medicare spending per beneficiary. General information gives address, county, ownership and certification date.

JSON shape per page: `{"results": [...], "count": N, "schema": {...} (page 1 only), "query": {...}}`; every value is a string. The provider data has no measure name column: names are in the data dictionary (pages 19–23).

## Measure-Family Assessment

- **Families found**: 4
- **Verdict**: SPLIT REQUIRED (recommended); the doc's single `inpatient_rehab_quality` id should hold family 1.

| Family | Event measured | Metric columns (`measure_code`s) | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | Assessment-based patient-stay quality shares (share of stays meeting the measure) | I_011_05, I_012_06, I_013_01, I_021_01, I_022_01, I_024_01, I_025_02, I_026_01 × {_NUMERATOR, _DENOMINATOR, _OBS_RATE} (+ I_022_01_ADJ_RATE) | observed rate (proportion ÷100); numerator/denominator `metric_component` | `inpatient_rehab_quality` |
| 2 | Healthcare-associated infections (NHSN) | I_006_01, I_015_01 × {_SIR, _NUMERATOR, _ELIGCASES, _DOPC_DAYS, _CI_LOWER, _CI_UPPER, _COMP_PERF} | SIR (ratio) | `inpatient_rehab_infections` (or join the hospital infections topic's shape) |
| 3 | Claims-based outcomes after/within the stay | I_017_01_PPR_PD_*, I_018_01_PPR_WI_*, I_019_02_DTC_* (observed events, volume, observed rate, RSRR + 2.5/97.5 limits, comparative performance) | risk-standardized rate | `inpatient_rehab_claims_outcomes` |
| 4 | Staff flu vaccination; Medicare spending | I_016_01_* (HCP vaccinated / HCP / rate); I_020_01_MSPB_SCORE, _NUMB | — | leave out, or small separate topics |

## Eras

### Era 1: irf_general_information (current release), 34 rows × 13 columns

| Column | Description |
|--------|-------------|
| record_number | Datastore row number (API) |
| cms_certification_number_ccn | CCN, 6 characters ("113028"–"113039" freestanding; "11T003" … "11T252" hospital units) |
| provider_name, address_line_1, address_line_2, citytown, state, zip_code | Name and address ("-" = none) |
| countyparish | County name, title case (22 distinct: DeKalb, Fulton, Gwinnett 3 each; Bibb, Richmond, Chatham, Clarke, Cobb, Floyd 2; 13 others 1) |
| telephone_number | Facility phone "(NNN) NNN-NNNN" |
| cms_region | "4" for all |
| ownership_type | For profit (16), Non-profit (10), Government (8) |
| certification_date | MM/DD/YYYY (1984–2025) |

Sample:

```
record_number=1396 | ccn=113028 | provider_name=WELLSTAR ROOSEVELT REHAB CARE AT WARM SPRINGS | address_line_1=6135 ROOSEVELT HIGHWAY, P O BOX 280 | citytown=WARM SPRINGS | zip_code=31830 | countyparish=Meriwether | ownership_type=Government | certification_date=07/01/2006
record_number=1401 | ccn=113029 | provider_name=ATRIUM HEALTH NAVICENT REHABILITATION HOSPITAL | citytown=MACON | zip_code=31210 | countyparish=Bibb | ownership_type=For profit | certification_date=06/11/2007
```

Null counts: no JSON nulls or empty strings. Categorical columns: `state` GA (34); `cms_region` 4 (34); `ownership_type` as above; `address_line_2` "-" (31), "5 SOUTH - REHAB UNIT" (1), "P.O. BOX 1018" (1), "3950 AUSTELL RD" (1).

### Era 1b: irf_provider_data (current release), 2,210 rows × 17 columns

| Column | Description |
|--------|-------------|
| record_number … cms_region | Facility columns repeated on each row |
| measure_code | CMS variable name (65 values, below) |
| score | Value: number (thousands commas on 101 rows), a comparative-performance phrase, or "Not Available" |
| footnote | Footnote code(s), comma-separated ("-" = none) |
| start_date, end_date | Measure window, MM/DD/YYYY |
| measure_date_range | "-" on every row (unused) |

Sample:

```
ccn=11T007 | measure_code=I_026_01_OBS_RATE | score=51.59 | footnote=- | start_date=01/01/2025 | end_date=12/31/2025
ccn=113036 | measure_code=I_012_06_NUMERATOR | score=646 | footnote=- | start_date=01/01/2025 | end_date=12/31/2025
ccn=11T087 | measure_code=I_015_01_ELIGCASES | score=Not Available | footnote=5 | start_date=10/01/2024 | end_date=09/30/2025
```

Statistics: numeric `score` values 0 – 23,134 (the largest are `_DOPC_DAYS` patient/catheter days); 1,111 distinct values. Null counts: no JSON nulls or empty strings.

Measure codes (34 rows each):

| Code prefix | Measure (data dictionary) | Suffixes | Window |
|-------------|---------|----------|--------|
| I_006_01 | Catheter-associated urinary tract infections (CAUTI) | CI_LOWER, CI_UPPER, COMP_PERF, DOPC_DAYS (catheter days), ELIGCASES (predicted infections), NUMERATOR (infections), SIR | 10/2024–09/2025 |
| I_015_01 | Clostridium difficile infection (CDI) | same 7 (DOPC_DAYS = patient days) | 10/2024–09/2025 |
| I_011_05 | At or above expected self-care at discharge | NUMERATOR, DENOMINATOR, OBS_RATE | 2025 |
| I_012_06 | At or above expected mobility at discharge | same | 2025 |
| I_013_01 | Falls with major injury | same | 2025 |
| I_016_01 | Health care personnel flu vaccination | same (HCP vaccinated / HCP / rate) | 10/2024–03/2025 |
| I_017_01_PPR_PD | Potentially preventable readmissions 30 days after discharge | OBS_READM, VOLUME, OBS_RATE, RSRR, RSRR_2_5, RSRR_97_5, COMP_PERF | 10/2023–09/2025 |
| I_018_01_PPR_WI | Potentially preventable readmissions within the stay | same | 10/2023–09/2025 |
| I_019_02_DTC | Discharge to community | NUMBER, VOLUME, OBS_RATE, RS_RATE, RS_RATE_2_5, RS_RATE_97_5, COMP_PERF | 10/2023–09/2025 |
| I_020_01 | Medicare spending per beneficiary | MSPB_NUMB, MSPB_SCORE | 10/2022–09/2024 |
| I_021_01 | Medication review with follow-up | NUMERATOR, DENOMINATOR, OBS_RATE | 2025 |
| I_022_01 | New or worsened pressure ulcers/injuries | ADJ_RATE, NUMERATOR, DENOMINATOR, OBS_RATE | 2025 |
| I_024_01 | Medication list provided to the next setting | NUMERATOR, DENOMINATOR, OBS_RATE | 2025 |
| I_025_02 | Medication list provided to the patient/family | same | 2025 |
| I_026_01 | At or above expected self-care and mobility at discharge | same | 2025 |

#### Categorical Columns

| Column | Distinct Values (count) |
|--------|----------------|
| footnote | "-" (1,741), 2 (200), 5 (144), 7 (36), "6,7" (32), 6 (26), 3 (25), 1 (6) |
| start_date | 01/01/2025 (850), 10/01/2023 (714), 10/01/2024 (578), 10/01/2022 (68) |
| end_date | 09/30/2025 (1,190), 12/31/2025 (850), 03/31/2025 (102), 09/30/2024 (68) |
| measure_date_range | "-" (2,210) |

Footnotes (dictionary Table 10): 1 too few cases/stays (assessment and MSPB measures < 20; PPR/DTC < 25); 2 no data for the period (new provider, zero denominator, zero device days, no HCP); 3 shorter period than required; 4 suppressed by CMS; 5 not submitted (no patients); 6 CI lower limit not computable (zero infections); 7 SIR masked (predicted infections < 1); 8 Medicare waiver (not required to report).

#### Suppression Markers

| Column | Non-Numeric Values (count) |
|--------|-------------------|
| score | "Not Available" (405), "No Different than the National Rate" (68), "No Different than the National Benchmark" (20), "Better than the National Rate" (10), "Worse than the National Rate" (9), "Better than the National Benchmark" (5), "Worse than the National Benchmark" (1) |

## ETL Considerations

- `score` holds numbers and the `_COMP_PERF` category text; split by suffix before casting; strip thousands commas; "Not Available" → NULL with `null_meaning` from the footnote (comma list).
- The 22 `11T` CCNs are hospital-based units: their "facility" is a unit of a host hospital; the facility dimension must hold both CCNs (POS links them via `CROSS_REF_PROVIDER_NUMBER`).
- No measure names in the data; take labels from the dictionary into the contract.
- County is a name (title case here, upper case in the hospice/hospital files); get FIPS via CCN → POS or a county-name crosswalk.
- Snapshot only: history in the Care Compare IRF archives (not pulled).
- Facility grain needs the deferred `health_facilities` dimension (docs D1).

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| record_number | not_in_gold | — | API row id |
| cms_certification_number_ccn | fact_key | ccn | FK to `health_facilities` |
| provider_name, address_line_1/2, citytown, state, zip_code, countyparish, telephone_number, cms_region, ownership_type, certification_date | dimension_attribute | — | facility dimension |
| measure_code prefix | fact_categorical | measure | per family |
| score (_OBS_RATE / _ADJ_RATE) | fact_metric | pct_meeting / adjusted_rate | proportion ÷100 (family 1 key metric) |
| score (_NUMERATOR / _DENOMINATOR) | fact_metric | num_meeting / num_stays | counts, `metric_component` |
| score (_SIR, _ELIGCASES, _DOPC_DAYS, _CI_*) | fact_metric | sir, num_predicted_infections, num_device_days, sir_lower/upper | family 2 |
| score (PPR/DTC suffixes) | fact_metric | risk_standardized_rate, observed_rate, num_events, num_stays, limits | family 3 |
| score (_COMP_PERF) | fact_categorical | comparative_performance | |
| footnote | fact_categorical | footnote / null_meaning | comma list |
| start_date, end_date | fact_categorical | reporting_period | window per measure |
| measure_date_range | not_in_gold | — | always "-" |

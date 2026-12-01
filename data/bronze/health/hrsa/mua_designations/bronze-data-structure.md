# mua_designations — Bronze Data Structure

## Overview

- Topic: mua_designations
- Source: hrsa (HRSA Bureau of Health Workforce, data.hrsa.gov Data Downloads)
- Files: 2 files — `MUA_DET.csv` (national Medically Underserved Areas/Populations detail, 20,152 rows, 63 columns, 8.4 MB) and its data dictionary `MUA_DATAMART_METADATA.XLSX`. One snapshot (retrieved 2026-10-24); designation dates span 1977-03-11 to 2026-10-22 nationally.
- Unreadable files: none
- Year representation: no year column. `Designation Date`, `MUA/P Update Date` and `Medically Underserved Area/Population (MUA/P) Withdrawal Date` are ISO `YYYY-MM-DD` strings (each repeated in a `… String` / `… in Text Format` column). `Data Warehouse Record Create Date` (`2026-10-23 08:55:57.913`) is the build time.
- Filename-to-data year offset: no year in the file name (rebuilt daily in place).
- Detail levels: one row per designation component. Component types in Georgia: Census Tract (CT) 277, Single County (SCTY) 141, County Subdivision (CSD) 22. Every row carries the component's 5-digit county FIPS. No state rows.
- Percentage scale: `Percent of Population with Incomes at or Below 100 Percent of the U.S. Federal Poverty Level` and `Percentage of Population Age 65 and Over` are 0–100. `IMU Score` is 0–100 points (Georgia 0–62).
- Georgia rows (`State Abbreviation` = GA): 440 rows, 190 MUA/P IDs, 152 counties (plus 1 Alabama county component, below).
- Checksums generated: 2026-10-24

## Source Provenance

From `_provenance.md` (written by `src/etl/health/hrsa/download.py`):

- **Source URL**: https://data.hrsa.gov/DataDownload/DD_Files/MUA_DET.csv and https://data.hrsa.gov/DataDownload/DD_Files/MUA_DATAMART_METADATA.XLSX (listed on https://data.hrsa.gov/data/download)
- **Retrieved**: 2026-10-24 (UTC)
- **Method**: scripted fetch (as served; national file kept whole)

## File Checksums

Generated: 2026-10-24

| File | SHA-256 |
|------|---------|
| MUA_DATAMART_METADATA.XLSX | 3cd4a1ba9fc11fa6dbed1ddfd5a75e6d54fbae6729bb11e6e62dbc7f58d4bfe2 |
| MUA_DET.csv | 05a428cc69a26254960c3902fd6803208418f695d7144964284eacc7dc17308f |

## Excel Sheet Structure

| File(s) | Sheets | Notes |
|---------|--------|-------|
| MUA_DATAMART_METADATA.XLSX | MUA_DATAMART_METADATA (Metadata, 157 attribute rows) | Data dictionary: Attribute Name, Physical Column Name, User Friendly Names, Definition, Data Restriction, Organization. Covers the CSV and the shapefile attributes (e.g. `SHAPE`, `OBJECTID`). Skip in the transform. |

## Summary

Medically Underserved Area and Medically Underserved Population designations. Each carries the Index of Medical Underservice score (`IMU Score`, 0–100; 62.0 or less qualifies) and, for the newer designations, its four inputs and their component scores: share of population at or below poverty, share aged 65+, infant mortality rate, and primary care providers per 1,000 population. Also the designation population and resident civilian population, designation type (MUA, MUP, and the Governor's-exception variants), status, and designation, update and withdrawal dates. Unlike HPSAs, MUA/P designations have no expiry cycle: most Georgia designations date from 1978 or 1994.

## Measure-Family Assessment

- **Families found**: 1
- **Verdict**: SINGLE TOPIC (`health/hrsa/mua_designations`)

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | An area or population being designated medically underserved | IMU Score; its four inputs (poverty %, 65+ %, infant mortality rate, providers per 1,000) and their IMU component scores; Designation Population; Total Resident Civilian Population | A county-grain count of active MUA/P designations (or the population covered); IMU Score is a designation attribute | `health/hrsa/mua_designations` |

The IMU inputs and component scores decompose the IMU score (criterion 2/4: components and same-designation variants). As with HPSAs, the gold grain needs a decision: county × year with counts of active designations (by type) derived from the dates, versus designation-grain rows. The IMU inputs are null on 351 of 440 Georgia rows (older designations), so they cannot be the key metric.

**Gold layout (decided by Shane, 2026-10-27):** the same approach as `hpsa_designations` (see its report): one row per county x year, key metric the share of the county's residents in a geographic MUA (whole county = 1; tract and county-subdivision components weighted by 2020 Census population), with the coverage status beside it (whole county, population group only, part of the county, none) and designation counts as detail only. These county numbers have not been run for the MUA file yet: check them, and the tract vintages, at the transform.

## Eras

### Era 1: snapshot 2026-10-24

| Column | Description |
|--------|-------------|
| MUA/P ID | Designation id; 5 digits with leading zeros (`00651`) or 10 digits; repeats per component |
| MUA/P Area Code | Component geography: county FIPS (5), county subdivision (10) or tract GEOID (11) |
| MUA/P Service Area Name | Designation name ("Jefferson County", "Low Income - Southwest Atlanta") |
| Designation Type Code / Designation Type | MUA, MUP, MUA-GE, MUP-GE (GE = Governor's Exception) |
| MUA/P Status Code / MUA/P Status Description | D Designated, W Withdrawn, P Proposed For Withdrawal |
| Designation Date, MUA/P Designation Date String | Designation date (ISO) |
| MUA/P Update Date, MUA/P Update Date String | Last update date |
| Medically Underserved Area/Population (MUA/P) Withdrawal Date (+ in Text Format) | Withdrawal date; null unless withdrawn |
| Break in Designation | Y/N |
| IMU Score | Index of Medical Underservice score |
| MUA/P Population Type Code / Population Type | TRC (Medically Underserved Area), LI (MUP Low Income), Other (MUP Other Population) |
| … Metropolitan Indicator / Description | All `0` / Unknown in Georgia |
| … Component Geographic Name / Type Code / Type Description | Component name (county name, tract label, subdivision) and type (CT, SCTY, CSD) |
| HHS Region Code/Name, State FIPS Code, State Name, State Abbreviation | Component region/state |
| State and County Federal Information Processing Standard Code | Component county FIPS, 5-digit |
| County or County Equivalent FIPS Code, Complete County Name, County Equivalent Name, County Description | County labels and 3-digit code |
| County Subdivision Name, County Subdivision FIPS Code | CSD components only |
| Census Tract | 6-digit tract code (tract components) or "Not Applicable" |
| Rural Status Code / Description | N Non-Rural, R Rural, U Unknown, P Partially Rural |
| U.S. - Mexico Border indicators | N |
| Percent of Population with Incomes at or Below 100 Percent of the U.S. Federal Poverty Level (+ … IMU Score) | Poverty share 0–100 and its IMU points |
| Percentage of Population Age 65 and Over (+ … IMU Score) | 65+ share 0–100 and its IMU points |
| Infant Mortality Rate (+ … IMU Score) | Infant deaths per 1,000 births and its IMU points |
| Designation Population in a Medically Underserved Area/Population (MUA/P) | Population designated |
| Medically Underserved Area/Population (MUA/P) Total Resident Civilian Population | Resident civilian population of the area |
| Providers per 1000 Population, Ratio of Providers per 1000 Population (+ … IMU Score) | Primary care FTE per 1,000 (the two columns are identical in Georgia) and its IMU points |
| Primary HHS Region / Primary State FIPS / Abbreviation / Name | Designation's primary state |
| Common Region Code/Name, Common State Name/Abbreviation/FIPS Code, Common State County FIPS Code, Common County Name | Common geography labels ("Upson County, GA") |
| Data Warehouse Record Create Date | Build timestamp |

#### Sample Data

```
MUA/P ID  Area Code    Service Area Name               Type  Status  Designation Date  Update Date  Withdrawal  Break
07910     13121011000  Low Income - Southwest Atlanta  MUP   D       2013-03-29        2013-03-29   null        N
00651     13163        Jefferson County                MUA   D       1978-11-01        1978-11-01   null        N
00601     13011        Banks County                    MUA   D       1978-11-01        1978-11-01   null        N
00719     13121003800  Fulton Service Area             MUA   D       1994-05-11        1994-05-11   null        N
00669     13205        Mitchell County                 MUA   D       1978-11-01        2007-10-19   null        N
```

#### Statistics

Georgia rows:

| Column | min | max | non-null |
|--------|-----|-----|----------|
| IMU Score | 0.0 | 62.0 | 440 |
| Designation Population | 302 | 70,641 | 440 |
| Total Resident Civilian Population | 1,888 | 96,204 | 440 |
| Poverty % | 11.7 | 33.7 | 89 |
| Age 65+ % | 8.6 | 28.0 | 89 |
| Infant Mortality Rate | 0.000 | 15.9 | 89 |
| Providers per 1000 | 0.0000 | 0.4000 | 89 |

#### Null Counts

Georgia rows: Withdrawal Date (+ text) 411 (not withdrawn); County Subdivision Name / FIPS Code 418 (non-CSD components); the eight IMU input and component-score columns 351 each (designations without stored inputs). No other nulls.

#### Categorical Columns

| Column | Distinct Values (Georgia counts) |
|--------|----------------|
| Designation Type Code / Designation Type | MUA / Medically Underserved Area 317; MUP / Medically Underserved Population 110; MUA-GE / Medically Underserved Area-Governor's Exception 9; MUP-GE / Medically Underserved Population-Governor's Exception 4 |
| MUA/P Status Code / Description | D Designated 385; W Withdrawn 51; P Proposed For Withdrawal 4 |
| MUA/P Population Type Code / Population Type | TRC Medically Underserved Area 329; LI MUP Low Income 107; Other MUP Other Population 4 |
| Component Geographic Type Code / Description | CT Census Tract 277; SCTY Single County 141; CSD County Subdivision 22 |
| Rural Status Code / Description | N Non-Rural 226; R Rural 123; U Unknown 64; P Partially Rural 27 |
| Withdrawal Date | null 411; 2016-07-01 14; 2018-07-02 5; 2012-02-16 3; 2009-11-17, 2008-03-25, 2017-06-26, 2010-06-18, 2007-06-13, 2007-05-30, 2011-05-09 1 each |
| Metropolitan Indicator / Description | 0 / Unknown 440 |
| Break in Designation | N 440 |
| Constant in Georgia | HHS Region 04 / Region 4; State 13 / Georgia / GA; County Description "County"; border indicators N |

#### Suppression Markers

None. Values are numeric or null; `Census Tract` uses "Not Applicable" for non-tract components.

## ETL Considerations

- **National file**: filter to Georgia on the component county FIPS (`State and County Federal Information Processing Standard Code` starting `13`). One Georgia designation (`00714`, "South Columbus Service Area") has an Alabama component (Russell County, `01113`): drop that component row. No non-GA designation has a Georgia county.
- **One row per component**: dedupe on `MUA/P ID` for designation counts; designation fields repeat per component.
- **History from dates**: designations active on Dec 31 of each year from `Designation Date` and the withdrawal date. MUA/Ps do not expire, so the active set changes slowly (51 Georgia component rows withdrawn, mostly 2016–2018).
- **IDs and codes as strings**: `MUA/P ID` has leading zeros (`00651`); FIPS zero-padded; read all columns as strings first.
- **IMU inputs mostly null** (only 89 of 440 Georgia rows): do not build a topic on them.
- `Providers per 1000 Population` and `Ratio of Providers per 1000 Population` hold the same values in Georgia.
- Tract components (`MUA/P Area Code` 11 digits) may use pre-2020 tract vintages (designations from 1994); a tract-level product would need a vintage check. County roll-up avoids that.
- Overlap with HPSAs: different program and criteria; keep separate topics as the doc proposes.

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| (derived from dates) | fact_key | year | Active year |
| State and County Federal Information Processing Standard Code | fact_key | county_fips | 5-digit, FK to counties |
| Designation Type Code | fact_categorical | designation_type | mua / mup / mua_governors_exception / mup_governors_exception |
| MUA/P Population Type Code | fact_categorical | population_type | area / low_income / other |
| MUA/P Status Description | fact_categorical or filter | designation_status | designated / proposed_for_withdrawal / withdrawn |
| Rural Status Description | fact_categorical | rural_status | |
| MUA/P ID | fact_key (designation grain) or count basis | mua_id | String with leading zeros |
| IMU Score | fact_metric | imu_score | `score`, 0–100 |
| Designation Population in a … | fact_metric | designation_population | count |
| … Total Resident Civilian Population | fact_metric | resident_civilian_population | count |
| Poverty %, Age 65+ %, Infant Mortality Rate, Providers per 1000 (+ IMU component scores) | not_in_gold | — | Null on 80% of Georgia rows |
| MUA/P Area Code, Census Tract, County Subdivision Name/FIPS, Component Geographic Name/Type | not_in_gold | — | Component geography (used for the county roll-up) |
| MUA/P Service Area Name, county/state/region labels, Common * columns, Primary * columns | not_in_gold / dimension_attribute | — | Labels |
| Designation/Update/Withdrawal dates (+ string copies) | not_in_gold | — | Used to derive year/status |
| Metropolitan Indicator/Description, Break in Designation, border indicators, County Description, Data Warehouse Record Create Date, Ratio of Providers per 1000 Population | not_in_gold | — | Constant, duplicate or metadata |

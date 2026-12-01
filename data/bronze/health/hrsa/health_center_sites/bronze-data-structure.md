# health_center_sites — Bronze Data Structure

## Overview

- Topic: health_center_sites
- Source: hrsa (HRSA Bureau of Primary Health Care, data.hrsa.gov Data Downloads)
- Files: 2 files — one dated snapshot `Health_Center_Service_Delivery_and_LookAlike_Sites_2026-10-24.csv` (national, 19,476 rows, 55 columns, 11.8 MB) and the data dictionary `Health_Center_Service_Delivery_and_LookAlike_Sites_Data_Download_Metadata.xlsx`. Later snapshots will be added beside it, one per pull.
- Unreadable files: none
- Year representation: the snapshot date in the file name (`_YYYY-MM-DD`, UTC retrieval date). No year column; `Site Added to Scope this Date` (`MM/DD/YYYY`, 1966-01-01 to 2026-10-22 nationally) is when each site entered the health center's scope; `Data Warehouse Record Create Date` (`10/23/2026` on every row) is the build date.
- Filename-to-data year offset: the file name date is the retrieval date; the data is the file HRSA built the day before (build date `10/23/2026`).
- Detail levels: site rows (point locations), each with a 5-digit county FIPS (100% of rows) and coordinates (all but 72 national rows; all Georgia rows). No summary rows.
- Percentage scale: no percentages.
- Georgia (`Site State Abbreviation` = GA, equivalently county FIPS starting `13`): 467 sites, all Active (462 FQHC, 5 Look-Alike), under 38 health center numbers, in 137 of 159 counties.
- Checksums generated: 2026-10-24

## Source Provenance

From `_provenance.md` (written by `src/etl/health/hrsa/download.py`):

- **Source URL**: https://data.hrsa.gov/DataDownload/DD_Files/Health_Center_Service_Delivery_and_LookAlike_Sites.csv (data) and https://data.hrsa.gov/DataDownload/DD_Files/Health_Center_Service_Delivery_and_LookAlike_Sites_Data_Download_Metadata.xlsx (dictionary); listed on https://data.hrsa.gov/data/download
- **Retrieved**: 2026-10-24 (UTC)
- **Method**: scripted fetch; the CSV's `Site Telephone Number` column was removed before writing (personal data, data-model decision 9). Nothing else was changed. Because a column was removed, the CSV was re-written by Python's `csv` module: values are unchanged, quoting is minimal (the served file quotes every field) and line endings are LF (served: CRLF). Verified: the bronze file equals the served file minus the phone column, value for value (served `""` empty fields now read as null instead of empty string).

## File Checksums

Generated: 2026-10-24

| File | SHA-256 |
|------|---------|
| Health_Center_Service_Delivery_and_LookAlike_Sites_2026-10-24.csv | 9d1a6c342ee2121b6690e42dcedc7c4e779c0b7626eda362ffde73106000e0a9 |
| Health_Center_Service_Delivery_and_LookAlike_Sites_Data_Download_Metadata.xlsx | 46b2f638489b4058aa36a802ba16d5935f4d0961ed99b127e9185f18744cfa3f |

## Excel Sheet Structure

| File(s) | Sheets | Notes |
|---------|--------|-------|
| …_Data_Download_Metadata.xlsx | SITE_FQHC_FQHC_LAL_DD_META_VX (Metadata, 55 attribute rows), Data Dictionary (Metadata, 13 rows) | Column definitions (Attribute Name, Physical Column Name, User Friendly Names, Definition, Data Restriction, Organization). Skip in the transform. |

## Summary

Every service site of a federally funded health center (FQHC) or FQHC Look-Alike: site type (service delivery, administrative, or both), location type (permanent, mobile van, seasonal), setting (school, hospital, other clinic types, …), operator (the health center itself, a contractor or subrecipient), operating hours per week and schedule, the date the site was added to scope, and its county. The measure is the number of sites (by type, setting and location type) in a county on the snapshot date.

## Measure-Family Assessment

- **Families found**: 1
- **Verdict**: SINGLE TOPIC (`health/hrsa/health_center_sites`)

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | A health center site in scope on the snapshot date | (derived) site counts by county × site type × location type × setting; `Operating Hours per Week` | num_sites (count of active sites) | `health/hrsa/health_center_sites` |

`Operating Hours per Week` is a site attribute; a summed "site hours per week" per county would be a same-event variant (total weekly hours of the counted sites), optional. One family.

## Eras

### Era 1: snapshot 2026-10-24

| Column | Description |
|--------|-------------|
| Health Center Type | "Federally Qualified Health Center (FQHC)" or "… (FQHC) Look-Alike" |
| Health Center Number | Grant / Look-Alike number (`H80CS00179`) |
| BHCMIS Organization Identification Number | Organization id |
| BPHC Assigned Number | Site id (`BPS-H80-008326`), unique per site |
| Site Name, Site Address, Site City, Site State Abbreviation, Site Postal Code | Site name and address (ZIP+4) |
| Site Web Address | URL |
| Operating Hours per Week | Decimal string (`40.00`) |
| Health Center Location Setting Identification Number / Health Center Service Delivery Site Location Setting Description | Setting code and label |
| Health Center Status Identification Number / Site Status Description | Status (all Active) |
| FQHC Site Medicare Billing Number, FQHC Site NPI Number | Site billing ids |
| Health Center Location Identification Number / Health Center Location Type Description | Permanent / Mobile Van / Seasonal |
| Health Center Type Identification Number / Health Center Type Description | Service Delivery Site / Administrative/Service Delivery Site / Administrative |
| Health Center Operator Identification Number / Health Center Operator Description | Health Center/Applicant / Contractor / Subrecipient |
| Health Center Operating Schedule Identification Number / Health Center Operational Schedule Description | Full-Time / Part-Time / Unknown |
| Health Center Operating Calendar Surrogate Key / Health Center Operating Calendar | Year-Round / Seasonal / Unknown |
| Site Added to Scope this Date | `MM/DD/YYYY` |
| Health Center Name, Health Center Organization Street Address, … City, … State, … ZIP Code | Parent organization |
| Grantee Organization Type Description | Corporate Entity (tax exempt or not), U.S. Government Entity, NA (Look-Alikes), … |
| Geocoding Artifact Address Primary X Coordinate / Y Coordinate | Longitude / latitude |
| U.S. - Mexico Border 100 Kilometer Indicator, U.S. - Mexico Border County Indicator | Y/N |
| State and County Federal Information Processing Standard Code | 5-digit county FIPS |
| Complete County Name, County Equivalent Name, County Description | County labels |
| HHS Region Code / Name, State FIPS Code, State Name | Region and state |
| State FIPS and Congressional District Number Code, Congressional District Number, Congressional District Name, Congressional District Code | Congressional district |
| U.S. Congressional Representative Name, Name of U.S. Senator Number One, Name of U.S. Senator Number Two | Public officials (kept in bronze as served; leave out of gold) |
| Data Warehouse Record Create Date | Build date |
| (empty name) | Trailing comma in the served header; always empty |

(`Site Telephone Number`, column 10 of the served file, was removed at bronze.)

#### Sample Data

Georgia rows, representative columns:

```
Health Center Type  Health Center Number  Site Name                               City         ZIP         Hours  Status  Location Type  Type                   County FIPS  County          X              Added
FQHC                H80CS00179            MedCura Northlake                       Atlanta      30345-2822  40.00  Active  Permanent      Service Delivery Site  13089        DeKalb County   -84.24816063   12/15/2016
FQHC                H80CS00507            Community Health Care Systems-Laurens…  Dublin       31021-2501  41.00  Active  Permanent      Service Delivery Site  13175        Laurens County  -82.95242644   08/28/2014
FQHC                H80CS00427            MedLink Hawks School Based Health Ctr   Gainesville  30507-8339  40.00  Active  Permanent      Service Delivery Site  13139        Hall County     -83.82425188   07/24/2024
FQHC                H80CS00093            Georgia Mountains Health - Dahlonega    Dahlonega    30533-1641  40.00  Active  Permanent      Service Delivery Site  13187        Lumpkin County  -83.97915150   02/21/2019
FQHC                H80CS25708            Four Corners Primary Care Centers       Hoschton     30548-2222  40.00  Active  Permanent      Service Delivery Site  13157        Jackson County  -83.75780019   07/11/2016
```

#### Statistics

- Operating Hours per Week (Georgia): numeric strings, e.g. 41.00, 40.00, 8.00, 16.00, 42.00; null on 10 Georgia rows.
- Site Added to Scope this Date: parses for every row (`MM/DD/YYYY`).
- County FIPS: 5 characters on all 19,476 rows.

#### Null Counts

National: Site Address 70, Site City 70, Site Postal Code 77, Site Web Address 8,643, Operating Hours per Week 756, FQHC Site Medicare Billing Number 10,747, FQHC Site NPI Number 13,336, Health Center Organization ZIP Code 9, coordinates 72, Complete County Name 7, County Equivalent Name 78, County Description 78, HHS Region Name 69, U.S. Congressional Representative Name 25, senators 303 each, empty-named column 19,476.

Georgia: Site Web Address 143, Operating Hours per Week 10, FQHC Site Medicare Billing Number 234, FQHC Site NPI Number 264, empty-named column 467. No other nulls.

#### Categorical Columns

National counts, Georgia counts in brackets:

| Column | Distinct Values |
|--------|----------------|
| Health Center Type | Federally Qualified Health Center (FQHC) 18,514 [462]; Federally Qualified Health Center (FQHC) Look-Alike 962 [5] |
| Site Status Description | Active 19,476 [467] |
| Health Center Location Type Description | Permanent 15,582 [384]; Seasonal 2,475 [40]; Mobile Van 1,419 [43] |
| Health Center Type Description | Service Delivery Site 16,663 [418]; Administrative/Service Delivery Site 1,509 [30]; Administrative 1,304 [19] |
| Health Center Service Delivery Site Location Setting Description | All Other Clinic Types 13,968 [374]; School 4,831 [84]; Unknown 531 [9]; Hospital 100 [0]; Nursing Home 24; Domestic Violence 14; Transitional Care in Carceral Setting 5; Correctional Facility 3 |
| Health Center Operator Description | Health Center/Applicant 19,125 [451]; Subrecipient 198 [1]; Contractor 153 [15] |
| Health Center Operational Schedule Description | Unknown 13,878 [352]; Full-Time 4,853 [109]; Part-Time 745 [6] |
| Health Center Operating Calendar | Unknown 13,825 [359]; Year-Round 5,298 [106]; Seasonal 353 [2] |
| Grantee Organization Type Description | Corporate Entity, Federal Tax Exempt 17,174 [445]; U.S. Government Entity 1,010 [17]; NA 962 [5]; Other 201; Corporate Entity, Not Federal Tax Exempt 90; Foreign Government 24; International Organization 9; Partnership 6 |
| U.S. - Mexico Border 100 Kilometer Indicator | N 18,846 [467]; Y 627; U 3 |
| U.S. - Mexico Border County Indicator | N 18,773 [467]; Y 625; blank (space) 78 |

#### Suppression Markers

None.

## ETL Considerations

- **Snapshots**: the topic's history is the series of dated snapshots, one file per pull. `year` in gold should be the snapshot year (or snapshot date → year-month); if several snapshots fall in one year, pick a rule (the last of the year, or a fixed month). Say in `year_meaning` that the figures are sites in scope on the snapshot date. `Site Added to Scope this Date` alone cannot rebuild history: closed sites are not in the file.
- **Georgia filter**: `State and County Federal Information Processing Standard Code` starting `13` (same 467 rows as `Site State Abbreviation` = GA).
- **Site types**: decide whether purely Administrative sites count (the doc's figure "449 deliver services" = Service Delivery + Administrative/Service Delivery; 448 in this snapshot).
- **Every row is Active** in the served file; status is not a useful categorical.
- **Unknown-heavy categoricals**: schedule and calendar are "Unknown" for ~75% of rows; avoid them as grain.
- **County FIPS** is a zero-padded 5-digit string; read as string.
- **Empty strings vs nulls**: the bronze CSV is minimally quoted, so served empty fields (`""`) read as null.
- **Congressional names** stay in bronze only; not in gold.
- **Doc figure drift**: the doc's 468 Georgia sites (2026-10-19) is 467 in this snapshot; normal daily change.

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| (snapshot date in file name) | fact_key | year | Snapshot year (see ETL notes) |
| State and County Federal Information Processing Standard Code | fact_key | county_fips | FK to counties |
| Health Center Type | fact_categorical | program | fqhc / look_alike |
| Health Center Type Description | fact_categorical | site_type | service_delivery / administrative_service_delivery / administrative |
| Health Center Location Type Description | fact_categorical | location_type | permanent / mobile_van / seasonal |
| Health Center Service Delivery Site Location Setting Description | fact_categorical | setting | school / hospital / other_clinic / … / unknown |
| (row count) | fact_metric | num_sites | key metric, `count` |
| Operating Hours per Week | fact_metric (optional) | site_hours_per_week | Sum per group; nulls on 10 GA rows |
| Health Center Operator Description | fact_categorical (optional) or not_in_gold | operator | |
| BPHC Assigned Number, Health Center Number, BHCMIS Organization Identification Number, FQHC Site Medicare Billing Number, FQHC Site NPI Number | not_in_gold | — | Site/organization ids (a future facility dimension could use them) |
| Site Name, Site Address, Site City, Site State Abbreviation, Site Postal Code, Site Web Address, coordinates | not_in_gold | — | Location details |
| Health Center Name and organization address columns, Grantee Organization Type Description | not_in_gold | — | Parent organization |
| Complete County Name, County Equivalent Name, County Description, State FIPS Code, State Name, HHS Region * | dimension_attribute / not_in_gold | — | Labels |
| Congressional district columns, representative and senator names | not_in_gold | — | Public officials; kept in bronze only |
| *Identification Number / Surrogate Key columns, Site Status Description, schedule/calendar, border indicators, Site Added to Scope this Date, Data Warehouse Record Create Date, (empty-named column) | not_in_gold | — | Codes, constants, metadata |

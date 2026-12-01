# hpsa_designations — Bronze Data Structure

## Overview

- Topic: hpsa_designations
- Source: hrsa (HRSA Bureau of Health Workforce, data.hrsa.gov Data Downloads)
- Files: 4 files — three national HPSA detail CSVs (primary care `_PC`, dental `_DH`, mental health `_MH`) plus HRSA's data dictionary workbook. One snapshot (retrieved 2026-10-24); designation dates span 1978-04-03 to 2026-10-22 (Georgia primary care).
- Unreadable files: none
- Year representation: no year column. Each row carries `HPSA Designation Date`, `HPSA Designation Last Update Date` and (when withdrawn) `Withdrawn Date`, all `MM/DD/YYYY` strings (`HPSA Withdrawn Date String` repeats the withdrawal as `YYYY/MM/DD`). `Data Warehouse Record Create Date` (`10/23/2026` on every row) is the build date of the file.
- Filename-to-data year offset: no year in the file names (HRSA rebuilds the files daily in place).
- Detail levels: designation component rows. Component types in Georgia (`HPSA Component Type Description`): Census Tract, Single County, County Subdivision, and Unknown (facility designations, geography `POINT`). Every row also carries the 5-digit county FIPS of the component (`State and County Federal Information Processing Standard Code`, and `Common State County FIPS Code`). No state summary rows.
- Percentage scale: `% of Population Below 100% Poverty` is 0–100 (Georgia PC max 80). Scores are points (`HPSA Score` 0–24 PC, 0–26 dental, 0–24 mental health).
- Size: 101 MB (PC 49.1 MB / 80,681 rows; DH 29.0 MB / 47,634 rows; MH 25.3 MB / 41,629 rows). Georgia rows (`Primary State Abbreviation` = GA): PC 947 (443 HPSA IDs), DH 601 (310 IDs), MH 472 (178 IDs).
- Checksums generated: 2026-10-24

## Source Provenance

From `_provenance.md` (written by `src/etl/health/hrsa/download.py`):

- **Source URL**: https://data.hrsa.gov/DataDownload/DD_Files/BCD_HPSA_FCT_DET_PC.csv, …/BCD_HPSA_FCT_DET_DH.csv, …/BCD_HPSA_FCT_DET_MH.csv, …/HPSA_DATAMART_METADATA.XLSX (listed on https://data.hrsa.gov/data/download)
- **Retrieved**: 2026-10-24 (UTC)
- **Method**: scripted fetch (plain GET, as served; national files kept whole)

## File Checksums

Generated: 2026-10-24

| File | SHA-256 |
|------|---------|
| BCD_HPSA_FCT_DET_DH.csv | c44c01eaef98648303f61d6de8b669a2fdd022949b6834f970b1b007336afd79 |
| BCD_HPSA_FCT_DET_MH.csv | 167b8435d9613fc83ff0e167423e77be1e053d36e24714f054ccf5a982e809d6 |
| BCD_HPSA_FCT_DET_PC.csv | a6106ca4b0a947bf4d2939f161cebfd3f1e3ee3c8083778d8266941faadc1002 |
| HPSA_DATAMART_METADATA.XLSX | 105bf9852a2d544249957c6977bfbee469dae908193d7cac16732acbe33b55da |

## Excel Sheet Structure

| File(s) | Sheets | Notes |
|---------|--------|-------|
| HPSA_DATAMART_METADATA.XLSX | DD_HPSA_METADATA_VX (Metadata, 100 attribute rows), Data Dictionary (Metadata, 13 rows) | Not data. `DD_HPSA_METADATA_VX` lists each attribute: Attribute Name, Physical Column Name, User Friendly Names, Definition, Data Restriction, Organization. `Data Dictionary` defines those dictionary columns. Use it for column definitions; skip in the transform. |

The three CSVs are the data.

## Summary

Health Professional Shortage Area designations: for each designated area, population group or facility, HRSA's shortage score (`HPSA Score`, the priority score used to allocate National Health Service Corps clinicians), the FTE clinicians needed to remove the shortage (`HPSA Shortage`), the current FTE (`HPSA FTE`), the population-to-provider ratio (`HPSA Formal Ratio`), the designation population, poverty share, rural status and designation status (Designated / Proposed For Withdrawal / Withdrawn) with designation and withdrawal dates. One file per discipline (primary care, dental, mental health). Withdrawn designations stay in the files, so the designation history can be rebuilt from the dates.

## Measure-Family Assessment

- **Families found**: 1 per discipline (the same family, the HPSA designation, across three disciplines)
- **Verdict**: SINGLE TOPIC (`health/hrsa/hpsa_designations`), with `discipline` (primary care / dental / mental health) as a grain categorical. The three files have identical columns except `PC MCTA Score` (primary care only).

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | An area, population or facility being designated a shortage area for a discipline | HPSA Score (key metric), HPSA Shortage, HPSA FTE, HPSA Designation Population, HPSA Formal Ratio, % of Population Below 100% Poverty, HPSA Estimated Served / Underserved Population, HPSA Resident Civilian Population, PC MCTA Score | Likely a count of designated HPSAs (distinct `HPSA ID`) or the score, at county (or tract) × discipline × year | `health/hrsa/hpsa_designations` (doc's suggestion: tract or county × discipline, with score) |

Notes on membership: the score, shortage FTE, FTE, ratio and populations all describe the same designation (same-event variants and components of the score). They are designation-level attributes, not additive county measures. The gold grain needs a decision: (a) county × discipline × year with counts of active designations (by type) and population covered, derived from the dates; or (b) designation × component as a fact table keyed by HPSA ID. Option (a) fits the platform's county facts; tract components can be rolled to county. Choosing a single key metric between "number of HPSAs" and "score" is a real decision: if both are wanted, the score per designation is a designation-grain attribute, while the count is a county-grain measure; that would argue for one county-grain topic (count + population in shortage areas) and leaving the per-designation score as a non-additive attribute. Flag for `/transform-topic`.

**Gold layout (decided by Shane, 2026-10-27).** One row per county x discipline x year:

- **Key metric:** the share of the county's residents living in a geographic shortage area (`unit: proportion`). A whole-county geographic designation (Geographic or High Needs Geographic HPSA, Single County component) counts as 1; tract and county-subdivision designations are weighted by 2020 Census population (the tracts dimension's `population_2020`). Current primary care examples: Fulton 0.074, Chatham 0.215 from 2020-tract codes alone; the built gold, which also weights the 2010-tract designations, gives 0.095 and 0.270. The share is our calculation, which `limitations` says.
- **Beside it, the coverage status:** whole county; whole county, low-income residents only (population HPSAs); part of the county; facilities only; none. Current primary care counts: 46, 91, 7, 3, 12 of 159. Low-income-only designations appear in the status, not in the share.
- **Designation counts by type** are detail, never the headline: they mostly measure facilities (Fulton has the most, 10, six of them facility designations; health centers are designated automatically).
- **Scores only for the current snapshot:** the file holds today's score and component list only, so past years carry status and share, not scores. Past years are rebuilt from the designation and withdrawal dates; `Proposed For Withdrawal` counts as designated (45 of 249 active primary care designations).
- **Designation populations are not split by county:** a designation spanning two counties (3 active primary care ones) repeats its full population on each county's row, so it is not summed by county.
- **Older tract codes:** 56 of the 256 active primary care tract components are not 2020 tracts; the share needs a 2010-to-2020 tract crosswalk.
- Checked against the 2026-10-24 snapshot, primary care only; run the same counts for dental and mental health at the transform.

## Eras

### Era 1: snapshot 2026-10-24 (all three discipline files)

Columns (PC file, 66 columns including a trailing empty-named column from a trailing comma; DH and MH have the same minus `PC MCTA Score`, 65). Definitions from `HPSA_DATAMART_METADATA.XLSX`; representative columns described, the rest grouped:

| Column | Description |
|--------|-------------|
| HPSA Name | Designation name (e.g. "LI - Richmond County/South Columbia County") |
| HPSA ID | Designation id (10 chars, e.g. `1137971744`, `113999133B`); repeats on every component row |
| Designation Type | HPSA Population, Geographic HPSA, High Needs Geographic HPSA, Rural Health Clinic, Correctional Facility, Federally Qualified Health Center, FQHC Look A Like, Other Facility, State Mental Hospital (MH) |
| HPSA Discipline Class | Primary Care / Dental Health / Mental Health (constant per file); `Discipline Class Number` 1/5/7 |
| HPSA Score | Shortage priority score, integer points |
| PC MCTA Score | Primary care only: Maternity Care Target Area score (strings, incl. ` 0`, ` 8`, `NA`) |
| Primary State Abbreviation | State the designation belongs to |
| HPSA Status / HPSA Status Code | Designated (D), Proposed For Withdrawal (P), Withdrawn (W) |
| HPSA Designation Date, HPSA Designation Last Update Date, Withdrawn Date, HPSA Withdrawn Date String | Dates (`MM/DD/YYYY`; withdrawn string `YYYY/MM/DD`) |
| Metropolitan Indicator / HPSA Metropolitan Indicator Code | Metropolitan (M), Non-Metropolitan (N), Unknown (0) |
| HPSA Geography Identification Number | Component geography id: county FIPS (5), tract GEOID (11), county subdivision (10), or `POINT` for facilities |
| HPSA Degree of Shortage | Mostly "Not applicable"; numeric for some population HPSAs |
| HPSA FTE | Current FTE clinicians in the area |
| HPSA Designation Population | Population of the designation |
| % of Population Below 100% Poverty | Poverty share, 0–100 |
| HPSA Formal Ratio | Population:provider ratio as text (`10246:1`) |
| HPSA Population Type / Code | Geographic Population (TRC), Low Income Population HPSA (LI), migrant/homeless variants; empty for facilities |
| Rural Status / Rural Status Code | Rural (R), Non-Rural (N), Partially Rural (P), Unknown (U), empty |
| Longitude, Latitude | Point coordinates |
| BHCMIS Organization Identification Number | Health center id (facility HPSAs) |
| Break in Designation | Y/N |
| Common County Name, Common State County FIPS Code, Common State …, Common Region Name, Common Postal Code | The component's county and state (labels) |
| County Equivalent Name, County or County Equivalent FIPS Code, State and County Federal Information Processing Standard Code, State FIPS Code, State Name, State Abbreviation | Component county/state identifiers (5-digit county FIPS) |
| HPSA Component Name, HPSA Component Source Identification Number, HPSA Component State Abbreviation, HPSA Component Type Code / Description | Component identity and type (CT / SCTY / CSD / UNK) |
| HPSA Designation Population Type Description | Population type, or the facility type for facility HPSAs |
| HPSA Estimated Served Population, HPSA Estimated Underserved Population, HPSA Resident Civilian Population, HPSA Provider Ratio Goal, HPSA Shortage | Population and shortage figures (`HPSA Shortage` = FTE needed) |
| HPSA Address, HPSA City, HPSA Postal Code | Facility address (facility HPSAs) |
| HPSA Type Code | Hpsa Geo, Hpsa Geo HN, Hpsa Pop, RHC, PRSN, FQHC, FQHC LAL, OFAC |
| Primary State FIPS Code, Primary State Name | Designation state |
| Provider Type | "Not Applicable" or empty |
| U.S. - Mexico Border 100 Kilometer Indicator, U.S. - Mexico Border County Indicator | Y/N |
| Data Warehouse Record Create Date (+ Text) | File build date |
| (empty name) | Trailing comma; always empty |

#### Sample Data

Georgia primary care rows (polars, all columns read as strings; representative columns):

```
HPSA Name                       HPSA ID     Designation Type  Score Status     Desig. Date  Withdrawn   FTE      Desig. Pop  Component      Geography ID   County FIPS Rural
Low Income - Northeast Houston  1139991378  HPSA Population   0     Withdrawn  05/01/1995   12/05/2011  0.0000   8487.0      Census Tract   13153020300    13153
Palmetto                        113999133B  Geographic HPSA   0     Withdrawn  12/08/2000   11/03/2011  2.0000   43381.0     Census Tract   13121010510    13121
LI - Richmond County/South …    1137971744  HPSA Population   18    Designated 12/15/2020               13.3914  93163.0     Census Tract   13245001603    13245       Non-Rural
Low Income - South Decatur/…    113999135C  HPSA Population   13    Withdrawn  10/09/2008   10/09/2012  5.1000   32401.0     Census Tract   13089023801    13089       Non-Rural
Fort Valley                     1139991341  Geographic HPSA   0     Withdrawn  04/09/1993   06/03/1997  8.0000   12966.0     County Subdiv. 1322591242     13225
```

#### Statistics

Georgia primary care rows (numeric after casting; empty strings excluded):

| Column | min | max | non-numeric values |
|--------|-----|-----|--------------------|
| HPSA Score | 0 | 24 | none |
| PC MCTA Score | 10 | 23 | ` 0`, ` 8`, `NA` (strings; the space-padded values cast to 0 and 8 only after stripping) |
| HPSA FTE | 0 | 31.965 | empty |
| HPSA Designation Population | 0 | 400,788 | empty |
| % of Population Below 100% Poverty | 0 | 80 | empty |
| HPSA Estimated Served Population | 0 | 98,000 | empty |
| HPSA Estimated Underserved Population | -31,500 | 120,310 | empty (note the negative values) |
| HPSA Resident Civilian Population | 0 | 99,525 | empty |
| HPSA Shortage | 0 | 40.103 | empty |
| Longitude / Latitude | -85.499 / 30.844 | -81.101 / 34.947 | empty |

Dental and mental health score ranges in Georgia: 0–26 and 0–24.

#### Null Counts

Read as strings, missing values are empty strings, not nulls: only the trailing empty-named column is null (all rows). Empty-string counts in Georgia PC rows: `HPSA Component State Abbreviation` 144, `HPSA Population Type` 144, `Provider Type` 144 (facility rows); `Rural Status` 83; `HPSA Degree of Shortage` 109; `U.S. - Mexico Border 100 Kilometer Indicator` 1; `Withdrawn Date` empty for non-withdrawn rows.

#### Categorical Columns

Georgia primary care rows (counts):

| Column | Distinct Values |
|--------|----------------|
| Designation Type | HPSA Population 475; High Needs Geographic HPSA 221; Geographic HPSA 107; Rural Health Clinic 53; Correctional Facility 41; Federally Qualified Health Center 40; Other Facility 8; Federally Qualified Health Center Look A Like 2 |
| HPSA Status (Code) | Withdrawn (W) 449; Designated (D) 267; Proposed For Withdrawal (P) 231 |
| HPSA Component Type Description (Code) | Census Tract (CT) 523; Single County (SCTY) 267; Unknown (UNK) 144; County Subdivision (CSD) 13 |
| HPSA Population Type (Code) | Low Income Population HPSA (LI) 466; Geographic Population (TRC) 328; empty 144; Low Income Migrant Farmworker Population HPSA (LI-MFW) 3; Other Population HPSA (Other) 3; Migrant Farmworker Population HPSA (MFW) 2; Low Income Homeless Migrant Seasonal Worker Population HPSA (LI-H-MSFW) 1 |
| HPSA Designation Population Type Description | Low Income Population HPSA 466; Geographic Population 328; Rural Health Clinic 53; Correctional Facility 41; Federally Qualified Health Center 40; Other Facility 8; Low Income Migrant Farmworker Population HPSA 3; Other Population HPSA 3; Federally Qualified Health Center Look A Like 2; Migrant Farmworker Population HPSA 2; Low Income Homeless Migrant Seasonal Worker Population HPSA 1 |
| HPSA Type Code | Hpsa Pop 475; Hpsa Geo HN 221; Hpsa Geo 107; RHC 53; PRSN 41; FQHC 40; OFAC 8; FQHC LAL 2 |
| Metropolitan Indicator (Code) | Unknown (0) 668; Metropolitan (M) 191; Non-Metropolitan (N) 88 |
| Rural Status (Code) | Non-Rural (N) 545; Rural (R) 287; empty 83; Partially Rural (P) 23; Unknown (U) 9 |
| HPSA Degree of Shortage | Not applicable 803; empty 109; 12 15; 3 14; 6 5; 0.7000 1 |
| Provider Type | Not Applicable 803; empty 144 |
| HPSA Discipline Class / Discipline Class Number | Primary Care / 1 (all 947) |
| Break in Designation | N 947 |
| U.S. - Mexico Border 100 Kilometer Indicator | N 946; empty 1 |
| U.S. - Mexico Border County Indicator | N 947 |

Dental (Georgia, 601 rows): Designation Type: HPSA Population 317; Geographic HPSA 117; Rural Health Clinic 48; High Needs Geographic HPSA 46; Federally Qualified Health Center 40; Correctional Facility 24; Other Facility 7; Federally Qualified Health Center Look A Like 2. Status: Withdrawn 262; Designated 172; Proposed For Withdrawal 167. Component: Census Tract 301; Single County 178; Unknown 121; County Subdivision 1. Population type adds "Low Income Migrant Seasonal Worker Population HPSA" 1.

Mental health (Georgia, 472 rows): Designation Type: High Needs Geographic HPSA 161; Geographic HPSA 109; HPSA Population 69; Rural Health Clinic 47; Federally Qualified Health Center 41; Correctional Facility 22; State Mental Hospital 12; Other Facility 9; Federally Qualified Health Center Look A Like 2. Status: Designated 188; Withdrawn 184; Proposed For Withdrawal 100. Component: Single County 266; Unknown 133; Census Tract 73.

#### Suppression Markers

| Column | Non-Numeric Values |
|--------|-------------------|
| PC MCTA Score | `NA`, ` 0`, ` 8` (leading space) |
| HPSA Formal Ratio, HPSA Provider Ratio Goal | ratio strings (`3500:1`, `1000:0`); not suppression, a text format |
| HPSA FTE, populations, HPSA Shortage, coordinates | empty string |

No suppression: HRSA publishes all values.

## ETL Considerations

- **National files**: filter to Georgia. Filter on the component's county FIPS starting `13`, not only `Primary State Abbreviation`: 9 GA-primary PC rows have a non-Georgia county component and 3 non-GA-primary rows have Georgia counties (cross-state designations). Decide whether a cross-state designation counts for the Georgia county it covers (recommended: yes, by component county).
- **One row per component**: dedupe on `HPSA ID` for designation counts; the designation-level fields (score, FTE, population, dates) repeat on each component row.
- **Facility HPSAs** (Unknown component, geography `POINT`) still carry the facility's county FIPS; decide whether facility designations count toward a county (they are a different designation type; probably a separate categorical value).
- **History from dates**: status and dates allow "designations active on Dec 31 of year Y" (designated on or before, and not withdrawn by). `Proposed For Withdrawal` rows are still designated. Withdrawals go back to 1982 and designations to 1978; under the 2000 start, build years 2000+ from dates, noting that withdrawn records may have been purged historically (unverified: whether every withdrawal since 1978 is kept). `HPSA Designation Last Update Date` changes on rescoring; the file holds only the current score, so a historical series can carry only counts, not historical scores.
- **Strings**: read every column as string. FIPS codes are zero-padded 5-digit strings; tract GEOIDs 11 digits; HPSA IDs alphanumeric (`113999133B`), never cast. Missing values are empty strings (all fields quoted), not nulls.
- **Space-padded numbers** in `PC MCTA Score` (` 0`); strip before casting; `NA` → null.
- **Negative `HPSA Estimated Underserved Population`** (min -31,500 in GA PC): known-bad per §4b if published (NULL with count), or leave the column out.
- **Ratios as text** (`10246:1`): parse the left side if needed.
- **Trailing empty-named column**: drop.
- **Date formats** differ: `MM/DD/YYYY` vs the `YYYY/MM/DD` withdrawn string.
- **Tract vintage**: tract GEOIDs should be checked against the 2020 tracts dimension (older designations may use 2010 tracts).

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| (derived from dates) | fact_key | year | Year a designation is active (derived) |
| State and County Federal Information Processing Standard Code | fact_key | county_fips | FK to counties; 5-digit string |
| HPSA Geography Identification Number (tract rows) | fact_key | tract_geoid | Only if a tract-grain topic is built |
| HPSA Discipline Class | fact_categorical | discipline | primary_care / dental / mental_health (one per file) |
| Designation Type / HPSA Type Code | fact_categorical | designation_type | geographic / high_needs_geographic / population / facility types |
| HPSA Status | fact_categorical or filter | designation_status | designated / proposed_for_withdrawal / withdrawn (or used only to derive active years) |
| HPSA Population Type | fact_categorical | population_type | geographic / low_income / migrant… |
| Rural Status | fact_categorical | rural_status | rural / non_rural / partially_rural / unknown |
| HPSA ID | fact_key (if designation grain) or count basis | hpsa_id | Distinct count gives designations |
| HPSA Score | fact_metric | hpsa_score | `score`, value_min 0, value_max 26 (dental max) |
| HPSA Shortage | fact_metric | fte_shortage | FTE needed |
| HPSA FTE | fact_metric | fte_current | |
| HPSA Designation Population | fact_metric | designation_population | count |
| % of Population Below 100% Poverty | fact_metric | pct_below_poverty | rescale to 0–1 |
| HPSA Formal Ratio | fact_metric or not_in_gold | population_per_provider | parse left side |
| HPSA Estimated Served / Underserved / Resident Civilian Population, HPSA Provider Ratio Goal, HPSA Degree of Shortage, PC MCTA Score | not_in_gold (or fact_metric if wanted) | — | Secondary designation attributes |
| HPSA Name, HPSA Component Name, HPSA Address/City/Postal Code, Longitude, Latitude, BHCMIS Organization Identification Number | not_in_gold | — | Labels and locations |
| HPSA Designation Date, Last Update Date, Withdrawn Date (+ string) | not_in_gold | — | Used to derive year/status |
| Common *, County Equivalent Name, County or County Equivalent FIPS Code, State *, Primary State *, Common County Name, HPSA Component State Abbreviation | dimension_attribute / not_in_gold | — | Redundant geography labels |
| Metropolitan Indicator (+Code), Break in Designation, Provider Type, Discipline Class Number, HPSA Component Type Code/Description, HPSA Component Source Identification Number, HPSA Population Type Code, HPSA Status Code, HPSA Designation Population Type Description, Rural Status Code, border indicators, Data Warehouse Record Create Date (+ Text), (empty-named column) | not_in_gold | — | Codes duplicating descriptions, constants, or build metadata |

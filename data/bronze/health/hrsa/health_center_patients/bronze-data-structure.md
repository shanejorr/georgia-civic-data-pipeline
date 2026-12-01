# health_center_patients — Bronze Data Structure

## Overview

- Topic: health_center_patients
- Source: hrsa (HRSA Bureau of Primary Health Care, Uniform Data System, data.hrsa.gov Data Downloads)
- Files: 40 Excel workbooks, 278 MB saved (served: 338 MB): `H80-2000.xlsx` … `H80-2025.xlsx` (Health Center Program awardees, 26 years) and `LAL-2012.xlsx` … `LAL-2025.xlsx` (Look-Alikes, 14 years). National (every awardee in the U.S. and territories). The page also lists `H80-1999.xlsx`, not pulled (2000 start).
- Unreadable files: none
- Year representation: the filename year (`H80-YYYY`, `LAL-YYYY`) is the UDS reporting (calendar) year. A `ReportingYear` / `Reporting Year` / `ry_lngReportingYear` column carries the same year in most years' information and ZIP sheets (`ReportingYear` = 2025 on every 2025 ZIP row); the Coversheet gives `ReportingYear` and the refresh date (2025: `05/07/2026 12:00 AM EST`).
- Filename-to-data year offset: same (filename year = reporting year).
- Detail levels: awardee (health center organization, `BHCMISID`) for every UDS table; awardee × site for `HealthCenterSiteInfo`; awardee × patient ZIP code for the ZIP sheet. No state or county rows: county figures can only come from the ZIP sheet through a ZIP→county crosswalk.
- Percentage scale: the clinical-measure sheets (`Table6BClinicalmeasures`, `Table7Clinicalmeasures`) carry `%…` columns; out of scope for this topic. The ZIP sheet has counts only.
- Georgia awardees (information sheet state = GA): H80 2000 20, 2001 20, 2002 22, 2003 22, 2004 21, 2005 23, 2006 24, 2007 28, 2008 28, 2009 28, 2010 27, 2011 27, 2012 29, 2013 29, 2014 32, 2015–2025 35 each; LAL 2012 1, 2013 2, 2014 1, 2015–2018 0, 2019–2024 1, 2025 2. National awardees: H80 730 (2000) → 1,385 (2019) → 1,356 (2025); LAL 54–170.
- Checksums generated: 2026-10-24

## Source Provenance

From `_provenance.md` (written by `src/etl/health/hrsa/download.py`):

- **Source URL**: `https://data.hrsa.gov/DataDownload/StaticDocuments/H80-{YYYY}.xlsx` (2000–2025) and `https://data.hrsa.gov/DataDownload/StaticDocuments/LAL-{YYYY}.xlsx` (2012–2025), listed on https://data.hrsa.gov/data/download under "Health Center Program Uniform Data System (UDS) Awardees and Look-Alikes" (updated 7/30/2026, refreshed annually; 41 files listed).
- **Retrieved**: 2026-10-24 (UTC)
- **Method**: scripted fetch, personal data stripped before writing (data-model decision 9). **The bronze files are re-saved workbooks, not the served bytes**: each was loaded with openpyxl, the personal columns deleted, and saved. Every other sheet, column and value is kept; the script compared every cell of every sheet with the served workbook before writing (empty-string cells are written as empty cells) and confirmed no e-mail address or phone-number pattern remains in any sheet. Each workbook carries a custom document property `georgia_civic_data_provenance` (JSON) with the served URL, the served file's SHA-256 and size, and what was removed. Removed per file:
  - Awardee-information sheet (`tblGranteeInfo` 2000–2010, `GranteeInfo` 2011, `HealthCenterInfo` 2012–2025): the contact / executive director / project director name, phone, phone extension, fax and e-mail columns. 2000: `gi_txtContact`, `gi_txtContactPhone`, `gi_txtContactEmail`. 2001 and 2008–2010: `gi_txtExecutiveDirector`, `…Phone`, `…PhoneExt`, `…Email`. 2002–2007: `gi_txtContact`, `gi_txtContactPhone`, `gi_txtContactPhoneExt`, `gi_txtContactEmail`. 2011–2014 and 2021–2025 (and LAL 2012–2017, 2021–2025): `ProjectDirector`, `ProjectDirectorPhone`, `ProjectDirectorPhoneExt`, `ProjectDirectorFax`, `ProjectDirectorEmail`. 2015–2020 (LAL 2018–2020): the same five with spaces (`Project Director`, `Project Director Phone`, `Project DirectorPhone Ext`, `Project Director Fax`, `Project Director Email`). The contact's ZIP code (`gi_txtContactZipCode`, 2000 and 2002–2007) is kept. No year needed the whole-sheet fallback.
  - `Edits` sheet (H80 2014, 2024, 2025; LAL 2012–2015, 2021, 2024, 2025): `HealthCenterEditComment`, `ReviewerEditComment`, `QCReviewerEditComment`, free text that staff sign with names, titles and phone numbers (checked: 2014 comments include a signed name and direct phone). `EditNumber`, `Report`, `EditMessage`, `EditStatus` are kept.
  - Cells redacted to `[redacted]` (an e-mail or phone pattern outside those columns): H80-2011.xlsx: tblGranteeSiteInfo / MedicaidPharmNumber (2), tblGranteeSiteInfo / MedicaidNumber (1); H80-2012.xlsx: HealthCenterSiteInfo / MedicaidPharmNumber (3); H80-2013.xlsx: HealthCenterSiteInfo / MedicaidPharmNumber (3); H80-2014.xlsx: HealthCenterSiteInfo / MedicaidNumber (1), HealthCenterSiteInfo / MedicaidPharmNumber (1); H80-2015.xlsx: HealthCenterSiteInfo / Medicaid Number (1), HealthCenterSiteInfo / Medicaid Pharm Number (1); H80-2016.xlsx: HealthCenterSiteInfo / Medicaid Number (1), HealthCenterSiteInfo / Medicaid Pharm Number (1); H80-2017.xlsx: HealthCenterSiteInfo / Medicaid Number (1); H80-2018.xlsx: HealthCenterSiteInfo / Medicaid Number (1); H80-2019.xlsx: HealthCenterSiteInfo / Medicaid Number (1); H80-2020.xlsx: Workforce / Twfc_L5_Other (1), Workforce / Twfc_L6_Other (1). These are phone-number-shaped values in the sites' Medicaid-number fields (phone numbers typed into the field, or IDs such as `198-293-8213` that only look like one) and a survey tool's automated sender address in a free-text answer; none is a person's contact detail, but the rule is that no such pattern survives.
  - Served SHA-256 per file: in `_provenance.md`.

## File Checksums

Generated: 2026-10-24 (SHA-256 of the saved, stripped workbooks)

| File | SHA-256 |
|------|---------|
| H80-2000.xlsx | 155d1ef6df383ebf7e0e8b992edc2bda7ed017e17de721d0e52f0355c00cabcd |
| H80-2001.xlsx | 43b3a8290ccc48267531bc898a251ee08dbc934eff7fddfb653b2cdff90572ad |
| H80-2002.xlsx | 0e8195b2ad6f5080c144be60218f4fe91a2657b55771225d4810583119d6372a |
| H80-2003.xlsx | fc114f6ad74bb2b8ac65314d2cd9b68c90c7cea2d4e8701dabfa7afbf58ac8ac |
| H80-2004.xlsx | 63ef533b9906ef35cd9726e87379ca05cadd381c929aa6fdb7b301e8e5bf9a58 |
| H80-2005.xlsx | 9bb46c25ac0c6b4ec6e296333fcf0cff3cb640b07855e6536143e190726fb5c8 |
| H80-2006.xlsx | c215c84426b0d8a6bd7f8dd41fc7cb675cdc12f261bca405f41a52b20f46156f |
| H80-2007.xlsx | e97a4403540dd5f54a56e6bd1866ea150ecfe569e0413cb10770fa109aa3f49c |
| H80-2008.xlsx | 5fba8970191df0c2348ec7258d9e3fcb048697777d1765b66c018c63983359f1 |
| H80-2009.xlsx | a5befe7a81c346f8b495f10fe9ee465453b4090fecbeae8d7094773b54ed7aa7 |
| H80-2010.xlsx | 3f31faccde06e6aba3d6136d8d31ee1d67146a10e6cf75692a5c5292cbac7472 |
| H80-2011.xlsx | 4f71abc6ee69c7f1eb61634fef2ff2cd01c34f43c4692a5724cacd10c2465b2f |
| H80-2012.xlsx | b9ed1b771d9953f2e0b1623543119604a617e88554bd0d20c4157f5dac903f77 |
| H80-2013.xlsx | 5ae2b2dbede0a7ba4a80df80147718ab3e0b9b28101eaa97d4b177e813413157 |
| H80-2014.xlsx | ca449917d9f4ac82146d4671b66bc2bd94b6d10efff2d623f4663bee48e83a6c |
| H80-2015.xlsx | 8b8ed01e4e0a3f82d4a5d30477c8ca7b225b23c2bc85b1d6361a70b0416787f3 |
| H80-2016.xlsx | ba4ef11541092821851a796943f884307352b897eddc5400ea4fd7e37efcdfc4 |
| H80-2017.xlsx | f690a28ce0813c45cd8f0eb02ae5d50efca1fb70f9148770cbaa1671cb51aac9 |
| H80-2018.xlsx | c37482e882647dec09c6ec13b665521edd65243cc9c01b8d8903207a90062f6a |
| H80-2019.xlsx | 723c018e75cd73a8eff00129724dccbdf187b5a1b18121f5e2750b615c00c4aa |
| H80-2020.xlsx | 33db851ed41ae889f2a4cf3ffce304f3ed965b9e21b7a669cbc2b832f385cf85 |
| H80-2021.xlsx | cdab0281329b0aa3876b8cd27755448286e5c280c5a78cc593c14c5e4f330f1a |
| H80-2022.xlsx | f27cb6ae6d207396fc3a90c4c81f810e824d49083b1d4a7c80f6151a505924e0 |
| H80-2023.xlsx | bd40e9223b622eafb65c9d425ccb1212e48f3b0a931e0c795941a6643094f0af |
| H80-2024.xlsx | 3507586b54ad2ced43ff2eafa2441f0ef7fe1839beb8bf8e853fa1ddd927bded |
| H80-2025.xlsx | 1a6db8a1eff66bbe9734c001e48b00b91cf63b3187a8255d0c2348e19772e66c |
| LAL-2012.xlsx | 7b121504358df58052b5152adfa4a2bfbe6fc4622fbf1e15022f1d3bf98b11ae |
| LAL-2013.xlsx | 0f81788afb7879b028840ee3d1dea54ca1be3b27deaa8b51e7caf92d66c7824b |
| LAL-2014.xlsx | 4344c26ac69fa09a31c03e9c27ad4bc171732693963b764f19e919fe8df6b6b8 |
| LAL-2015.xlsx | e3afdc97537ae304bf6bc7823631d34af3c93117585239c87bcbab3144a0ea5d |
| LAL-2016.xlsx | 803ed1fdca7438a50b31b878fb6f1dc4ca0507d6a155b3264c7a20d9ce14e24f |
| LAL-2017.xlsx | b7756c5a9f2367b7688b90dac577d7c682a704e4704f8b122fec5da253b21593 |
| LAL-2018.xlsx | d68d0b728cde628a3ebc4230076d86d7e1e4834279410b2dcdae39e33de605a3 |
| LAL-2019.xlsx | f7427d6af184782cfe0e6a048b52c9eeda57277ab18084f024ecc3902b86b3b2 |
| LAL-2020.xlsx | 844881e4ca4b9611817fa42fe062268d8d9b4b99357d5aeb168010b1bb708a04 |
| LAL-2021.xlsx | 4e33cf990c522e0b17ba328f3e24200f631e4c401ddb56705edd142a5943de43 |
| LAL-2022.xlsx | fbac13511cdd9c44afe3d61495d34e2600593cb50a5cb69fa1630690a49aee17 |
| LAL-2023.xlsx | 5fa792a1dda422c897df50f68c2d79796da326dd1906cf2fa54667d2b683e415 |
| LAL-2024.xlsx | b6b9e23b18d52763dfc8841d132899059a78312988b514301292b878b2533a52 |
| LAL-2025.xlsx | 0e596af91ff6ef319a042e7fa259ce5b8628576e7de3cf4ecb8627b68ceba295 |

## Excel Sheet Structure

All sheets have one header row and no banner, except `Coversheet` (key/value header plus footnote rows) and the `Crosswalk YYYY-YYYY` sheets (two-column notes).

| File(s) | Sheets | Notes |
|---------|--------|-------|
| H80 2000–2004 | `Coversheet` (Metadata), `tblGranteeInfo` (awardee attributes), `tblGranteeSiteInfo` (sites), `tblTable2`…`tblTable9E` (Data, UDS tables; 2004 adds `tblSiteServiceArea`), special-population subsets `…HO` (homeless), `…PH` (public housing), `…HOC`/`…HSHC` (school-based) and from 2004 `…MHC` (migrant), lookups `tlkLocationCodes`, `tlkUrbanRural` (named `2001tlkUrbanRural` etc. in 2001–2004) | **No ZIP sheet.** Access-export table names (`tbl…`, `gi_…` column prefixes). |
| H80 2005–2010 | as above plus `tblGranteeZipCodes` (Data); 2005–2006 `tlkMasterGranteeInfo`; 2008–2010 drop `tblTable2`, add `tblTable6A/6B`, `tblClinicalDataMeasures` (2008) / `tblT6BClinicalmeasures`, `tblT7Clinicalmeasures` (2009–2010), `UDSCrosswalk`; 2009–2010 `tblInstructionSheet` | ZIP sheet: users per awardee × ZIP, total only. |
| H80 2011 | `Coversheet`, `GranteeInfo`, `tblGranteeSiteInfo`, `UIIDInfo` (column dictionary), `Table3A`…`Table9E` (+ HO/PH/MHC subsets), `Table6BClinicalmeasures`, `Table7_1`, `Table7_2`, `Table7Clinicalmeasures`, `EHRInformation`, `GranteeZipCodes`, `Crosswalk 2010-2011` | Coded column names (`T4_L7_Ca` …) decoded by `UIIDInfo`. |
| H80 2012–2025 | `Coversheet`, [`Edits` 2014, 2024, 2025], `HealthCenterInfo`, `HealthCenterSiteInfo`, `UIIDInfo`, `Table3A`, `Table3B`, `Table4`, `Table5`, [`Table5A` 2012–2018], `Table6A`, `Table6B`, `Table6BClinicalmeasures`, `Table7_1`, `Table7_2`, `Table7Clinicalmeasures`, `Table8A`, `Table9D`, `Table9E`, `EHRInformation` (2012–2015) / `HITInformation` (2016–), [`OtherDataElements` 2017–], [`Workforce` 2019–], `HealthCenterZipCodes`, `Crosswalk YYYY-YYYY`; subset tables `…HO`, `…PH`, `…MHC` (2025: renamed `…HP`, `…RPH`, `…MSAW`) | 36–38 sheets. |
| LAL 2012–2025 | Same layout as the H80 year, without the subset tables (21–23 sheets); `Edits` in 2012–2015, 2021, 2024, 2025 | Look-Alikes report the same UDS. |

**The sheet the topic needs is the ZIP sheet**: `tblGranteeZipCodes` (2005–2010), `GranteeZipCodes` (2011), `HealthCenterZipCodes` (2012–2025). Join the awardee-information sheet only for awardee attributes (state, urban/rural flag, funding streams). No concatenation across sheets is needed within a year; across years the ZIP sheet has four eras (below).

## Summary

The Uniform Data System: every federally funded health center's (and Look-Alike's) annual report: patients by age, sex, race and ethnicity, income and insurance (Tables 3A–4), staffing and visits (Table 5), diagnoses and services (6A), quality-of-care measures with numerators and denominators (6B, 7), costs and revenue (8A, 9D, 9E), health IT, workforce, sites, and **patients by ZIP code of residence**. This topic uses the ZIP sheet: the number of health center patients living in each ZIP code, per awardee, and from 2013 split by primary insurance (uninsured, Medicaid/CHIP/other public, Medicare, private). Georgia awardees' patients summed over the ZIP sheet (numeric cells only, all ZIPs): 219,745 (2005) → 366,695 (2014) → 620,413 (2020) → 761,417 (2025); patients living in Georgia ZIPs, any awardee: 218,368 (2005) → 730,703 (2025).

## Measure-Family Assessment

- **Families found**: 1 for this topic (the ZIP sheet). The rest of the workbook holds other families (staffing, visits, costs, clinical quality), out of scope: they are awardee-grain with no geography (doc C6.2).
- **Verdict**: SINGLE TOPIC (`health/hrsa/health_center_patients`)

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | A health center patient (person with ≥1 visit in the year) residing in a ZIP code | `TotalNumberofPatients` (2012–), `NumberofUsers` / `gz_lngUsers` (2005–2011); by insurance (2013–): `None_UninsuredPatients`, `Medicaid_CHIP_OtherPublicPatients`, `MedicarePatients`, `PrivatePatients` | num_patients (county × insurance, allocated from ZIPs) | `health/hrsa/health_center_patients` |

The four insurance columns are a partition of the total (checked 2025: on all 20,911 ZIP rows with no suppressed cell, total = sum of the four exactly), so insurance is a categorical with an `all` total, one family. A patient is counted by each awardee that served them, so summing across awardees can double-count a person who used two health centers (rare; HRSA's own state totals sum awardees).

## Eras (HealthCenterZipCodes / predecessor)

### Era A: 2005–2010 (`tblGranteeZipCodes`)

| Column | Description |
|--------|-------------|
| gz_lngZipID | Row ID (integer) |
| gi_lngGranteeID | Awardee ID (integer), joins `tblGranteeInfo.gi_lngGranteeID`; `tblGranteeInfo.gi_txtUDS` is the UDS number (later `BHCMISID`) |
| gz_txtZipCode | Patient ZIP code, string (2005: one 4-digit value; 2008: 27 and 2009: 9 values of 5 characters with a trailing space and a lost leading zero, e.g. `4103 `) |
| gz_lngUsers | Patients ("users") from that ZIP; integer, or `--` (suppressed 1–15; none in 2008) or `-` (no entry) |

Rows: 2005 71,107; 2006 74,202; 2007 76,166; 2008 70,797; 2009 74,467; 2010 70,975. No "other ZIPs" / "unknown residence" rows.

### Era B: 2011 (`GranteeZipCodes`)

`BHCMISID`, `GrantNumber`, `ZipCode`, `NumberofUsers`, `ZipCodeType` (`ZipCode` 72,873; `Unknown` 1,128; `Others` 1,128). 75,129 rows. All values are strings.

### Era C: 2012 (`HealthCenterZipCodes`, total only)

`BHCMISID`, `GrantNumber`, `ReportingYear`, `ZipCode`, `NumberofPatients`, `ZipCodeType` (`ZipCode` 80,203; `Other Zip Codes` 1,198; `Unknown Residence` 1,198). LAL 2012 same.

### Era D: 2013–2025 (`HealthCenterZipCodes`, by insurance)

| Column (2013–2014, 2021–2025 spelling) | 2015–2020 spelling | Description |
|--------|--------|-------------|
| BHCMISID | BHCMIS ID | Awardee UDS number (6–8 characters, e.g. `040390`, `04E01034`), joins the information sheet |
| GrantNumber | Grant Number | Grant number (`H80CS…`, `LALCS…`) |
| ReportingYear | Reporting Year | Reporting year (string) |
| ZipCode | Zip Code | Patient ZIP (5-digit string), or `-` on the two summary rows |
| ZipCodeType | Zip Code Type | `ZipCode`, `Other ZIP Codes` (patients from ZIPs too small to list), `Unknown Residence` |
| None_UninsuredPatients | None_Uninsured Patients | Uninsured patients |
| Medicaid_CHIP_OtherPublicPatients | Medicaid_CHIP_Other Public Patients | Medicaid, CHIP or other public insurance |
| MedicarePatients | Medicare Patients | Medicare |
| PrivatePatients | Private Patients | Private insurance (2013–2014: `PrivateInsurancePatients`) |
| TotalNumberofPatients | Total Number of Patients | All patients from the ZIP |

Rows (H80): 2013 79,572; 2014 81,718; 2015 87,043; 2016 90,130; 2017 88,955; 2018 89,830; 2019 92,694; 2020 91,862; 2021 95,328; 2022 97,142; 2023 97,155; 2024 97,785; 2025 99,299. LAL 2,828–9,903. One `Other ZIP Codes` and one `Unknown Residence` row per awardee.

#### Sample Data (2025, Georgia awardees)

| BHCMISID | GrantNumber | ReportingYear | ZipCode | ZipCodeType | None_Uninsured | Medicaid_CHIP_OtherPublic | Medicare | Private | Total |
|---|---|---|---|---|---|---|---|---|---|
| 040390 | H80CS00427 | 2025 | 30046 | ZipCode | 261 | 53 | 32 | 175 | 521 |
| 046900 | H80CS00179 | 2025 | 30519 | ZipCode | -- | -- | 0 | -- | 22 |
| 04E01034 | H80CS25708 | 2025 | 30043 | ZipCode | 183 | 69 | 34 | 264 | 550 |
| 04E00516 | H80CS24172 | 2025 | 30833 | ZipCode | -- | -- | -- | -- | 28 |
| 046900 | H80CS00179 | 2025 | 30309 | ZipCode | 27 | -- | 28 | 279 | 345 |

#### Statistics (2025 H80, `ZipCode` rows, numeric cells)

| statistic | Uninsured | Medicaid/CHIP/public | Medicare | Private | Total |
|---|---|---|---|---|---|
| count | 43,001 | 56,591 | 40,973 | 47,077 | 78,597 |
| null (suppressed or `-`) | 53,586 | 39,996 | 55,614 | 49,510 | 17,990 |
| mean | 120.8 | 269.7 | 84.6 | 149.6 | 405.7 |
| min | 0 | 0 | 0 | 0 | 16 |
| median | 36 | 59 | 28 | 45 | 78 |
| max | 12,979 | 45,017 | 4,540 | 19,058 | 72,153 |

#### Null Counts

No empty cells in the ZIP sheet (2025): every cell holds a value or a marker.

#### Categorical Columns

| Column | Distinct Values |
|--------|----------------|
| ZipCodeType (2013–2025) | `ZipCode`, `Other ZIP Codes`, `Unknown Residence` (2025: 96,587 / 1,356 / 1,356) |
| ZipCodeType (2012) | `ZipCode`, `Other Zip Codes`, `Unknown Residence` |
| ZipCodeType (2011) | `ZipCode`, `Others`, `Unknown` |
| HealthCenterState (info sheet) | two-letter state/territory codes; Georgia = `GA` |
| UrbanRuralFlag (info sheet, 2012–) | `Urban`, `Rural` (2025: 787 / 569 national; Georgia 25 / 10) |

#### Suppression Markers

| Column | Non-Numeric Values |
|--------|-------------------|
| all count columns (2005–2025) | `--` = suppressed patient count of 1–15 (Coversheet: "to protect patient privacy"); `-` = no data entry. 2025 H80: `--` in Total 18,354, Uninsured 51,695, Medicaid 38,953, Medicare 52,190, Private 47,605 cells; `-` 496–4,251. 2008 has no `--` (no suppression that year). |
| other sheets (Coversheet footnote) | `---` = suppressed health center confidential data |

## ETL Considerations

- **Filter on the patient's ZIP, not the awardee's state.** Georgia awardees serve patients in other states (2025: 761,417 patients on Georgia awardees' numeric rows, 728,148 of them in Georgia ZIPs), and out-of-state awardees serve Georgians (2025: 2,555 in Georgia ZIPs, e.g. Chattanooga's Erlanger). Georgia ZIPs are `30xxx`, `31xxx`, `398xx`, `399xx`; 61–146 awardees list Georgia ZIPs each year.
- **Normalize ZIPs**: strip whitespace and left-pad to 5 digits *before* filtering. 2020 lost leading zeros on 8,213 ZIP values (4-, 3- and 2-digit strings: New Hampshire `03101` appears as `3101`, which a naive `^3[01]` filter reads as Georgia: about 26,000 false "Georgia" patients in 2020); 2008–2009 have `4103 `-style values; 2005 one 4-digit value.
- **Suppressed cells (`--`, 1–15) and the `Other ZIP Codes` / `Unknown Residence` rows cannot be placed in a county.** Georgia 2025: 416 suppressed total cells in Georgia ZIPs. The insurance cells are suppressed far more often than totals (a ZIP total can be shown while its insurance split is hidden), so county × insurance cells will not sum to the county total; publish the total separately or label insurance as "known". `zero_is_real=False` is not needed for totals (minimum shown 16), but insurance zeros are real (0 is shown).
- `-` means no entry (treat as NULL, not 0).
- Insurance split exists only from 2013 (2012 and earlier: total only; 2005–2011 named "users"). Column spellings change 2015–2020 (spaces) and `PrivateInsurancePatients` (2013–2014) → `PrivatePatients`. Normalize headers by removing spaces.
- 2005–2010 join the ZIP sheet to awardees on `gi_lngGranteeID` (integer), not the UDS number; from 2011 on `BHCMISID` (string with leading zeros: read as string).
- 2000–2004 have no ZIP sheet: the county topic starts 2005 (total patients) / 2013 (by insurance).
- Values are strings from 2011 on (counts like `'17'`); 2005–2010 counts are integers or marker strings.
- ZIP→county is many-to-many. HUD's USPS crosswalk needs a token, so the transform (2026-10-28) splits by each ZCTA's 2020 population share per county (`census/reference/zcta`, `src/etl/health/_zip_county.py`); the result is an allocation (say so in `limitations`).
- H80 and LAL are separate programs; include both (Georgia Look-Alikes: 0–2 a year, ~2,000–11,400 patients) and keep a `program` categorical or sum them, decided in the transform.
- The re-saved workbooks are value-identical to the served ones except the removed columns and the redacted cells listed above; the served checksums are in `_provenance.md`.

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| (filename year) / ReportingYear | fact_key | year | Calendar reporting year |
| ZipCode / gz_txtZipCode (+ crosswalk) | fact_key | county_fips | Allocated from ZIP; normalize to 5 digits first |
| ZipCodeType | not_in_gold | — | Keep `ZipCode` rows; others unplaceable (count them in the manifest) |
| None_UninsuredPatients, Medicaid_CHIP_OtherPublicPatients, MedicarePatients, PrivatePatients (+ 2015–2020 / 2013–2014 spellings) | fact_categorical + fact_metric | insurance, num_patients | `insurance`: `uninsured`, `medicaid_chip_public`, `medicare`, `private`, `all` (from the total column) |
| TotalNumberofPatients / NumberofPatients / NumberofUsers / gz_lngUsers | fact_metric | num_patients (insurance = all) | Key metric |
| BHCMISID, GrantNumber, gi_lngGranteeID | not_in_gold | — | Awardee keys used to join and de-duplicate; awardee grain not published |
| (file prefix H80 / LAL) | fact_categorical (optional) | program | `health_center_program`, `look_alike`, or summed |
| Information sheet (name, address, state, funding flags, UrbanRuralFlag) | not_in_gold | — | Awardee attributes; a future facility layer |
| All other sheets (Tables 3A–9E, clinical measures, sites, HIT, workforce, Edits, UIIDInfo, Crosswalk) | not_in_gold | — | Other measure families at awardee grain, no geography (doc C6.2) |

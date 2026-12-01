# treatment_facilities — Bronze Data Structure

## Overview

- Topic: treatment_facilities
- Source: samhsa (SAMHSA Center for Behavioral Health Statistics and Quality, National Directories from the National Substance Use and Mental Health Services Survey, N-SUMHSS)
- Files: 8 Excel workbooks, 13.1 MB: one substance-use (SU) and one mental-health (MH) directory for each directory year 2022, 2023, 2024 and 2025. National (every state and territory); all rows of every file are kept as served.
- Unreadable files: none
- Year representation: filename only (`2025_…`, `… 2024_Final`, `…-2023`, `…_2022`). No year column. The directory year is the publication year; the facility data are the facility's answers to the N-SUMHSS of the year before (2025 directory = 2024 survey, published 2026-03-06).
- Filename-to-data year offset: filename (directory) year = survey year + 1.
- Detail levels: facility rows only (one row per listed facility; ZIP code, no county, no coordinates). No summary rows.
- Percentage scale: no percentages.
- Georgia (`state` = GA) rows per file: SU 2022 238, 2023 263, 2024 240, 2025 278; MH 2022 163, 2023 166, 2024 138, 2025 232.
- Checksums generated: 2026-10-24

## Source Provenance

From `_provenance.md` (written by `src/etl/health/samhsa/download.py`):

- **Source URL**: listed on https://www.samhsa.gov/data/data-we-collect/n-sumhss-national-substance-use-and-mental-health-services-survey/national-directories (and its per-year pages `/2022` … `/2025`). Files:
  - https://www.samhsa.gov/data/sites/default/files/reports/rpt57009/2025_SU_Facilities_for_All_City_All.xlsx
  - https://www.samhsa.gov/data/sites/default/files/reports/rpt57010/2025_MH_Facilities_for_All_City_All.xlsx
  - https://www.samhsa.gov/data/sites/default/files/reports/rpt53015/National%20Directory%20SU%202024_Final.xlsx
  - https://www.samhsa.gov/data/sites/default/files/reports/rpt53016/National%20Directory%20MH%202024_Final.xlsx
  - https://www.samhsa.gov/data/sites/default/files/reports/rpt41907/national-directory-su-facilities-2023.xlsx
  - https://www.samhsa.gov/data/sites/default/files/reports/rpt41908/national-directory-mh-facilities-2023.xlsx
  - https://www.samhsa.gov/data/sites/default/files/reports/rpt35993/SA%20facilites/SU%20Directory/National_Directory_SA_Facilities_2022.xlsx
  - https://www.samhsa.gov/data/sites/default/files/reports/rpt35992/MH%20facilities/MH%20Directory/National_Directory_MH_Facilities_2022.xlsx
- **Retrieved**: 2026-10-24 (UTC)
- **Method**: scripted fetch, byte for byte as served. The `phone` and intake columns are facilities' business numbers, kept (data-model decision 9 does not list SAMHSA). The PDF editions (same listings and code key) were not pulled. Public domain.

## File Checksums

Generated: 2026-10-24

| File | SHA-256 |
|------|---------|
| 2025_MH_Facilities_for_All_City_All.xlsx | f3c9d821db8d531b51b26cf63518c693013fa4daeaac91b3598adc96060fe03a |
| 2025_SU_Facilities_for_All_City_All.xlsx | 2ea20861c89dca299f8ee6b19f4dc9831ac2c3d8b67055cd69f71896a3f32a3e |
| National Directory MH 2024_Final.xlsx | 4206bb52db186d3e36d5de8b908cf4cd95dd7d00a608bd3e27803dbdfe1ce148 |
| National Directory SU 2024_Final.xlsx | 85f0b2f0a65d3a823b0ca0118c8979feaee6e8600c4dfa274346488c68ba5327 |
| National_Directory_MH_Facilities_2022.xlsx | 2f5f8e0342094986c6daafdadb7393fe22ea7a96e62d9d985b5f89c2e9b32b98 |
| National_Directory_SA_Facilities_2022.xlsx | e1df0a3d43f28c9410a45ab6bdb6250bfd19f5d176a97f893f15d63ff15c154b |
| national-directory-mh-facilities-2023.xlsx | 23eace9037557a0bc54648e2f714a21740ebe4df202acacc217ee2fe25e60d90 |
| national-directory-su-facilities-2023.xlsx | 550715b0e57b2eecd75c0cb937ecaafaf337e3cfc5e7c655d57f7a3c00493fa3 |

## Excel Sheet Structure

| File(s) | Sheets | Notes |
|---------|--------|-------|
| All 8 | `Facilities List` (Data), `Service Code Reference` (Metadata) | Same two sheets every year. Facilities List: 13 columns, one header row, no banner. Service Code Reference: `category_code`, `category_name`, `service_code`, `service_name`, `service_description` (SU 223–225 codes, MH 174–176). |

Rows (Facilities List, national): SU 2022 12,176 / 2023 12,744 / 2024 12,200 / 2025 13,460; MH 2022 9,037 / 2023 8,707 / 2024 8,319 / 2025 14,103. The 2025 MH directory is 70% larger than 2024 (Georgia 138 → 232): a change in who is listed, not necessarily in facilities; check SAMHSA's 2025 directory introduction before trending MH counts.

## Summary

A listing of every behavioral-health treatment facility that answered the N-SUMHSS and agreed to be listed (SU directory: facilities approved by their State Substance Use Agency; MH directory: mental health treatment facilities). For each facility: name, street address, city, state, ZIP, main and intake phones, and `service_code_info`, a space-separated string of service codes grouped by category (groups separated by ` * `), decoded by the `Service Code Reference` sheet: type of care (SU treatment, MH treatment, co-occurring), setting (outpatient, residential, hospital inpatient, intensive outpatient …), opioid treatment (federally certified OTP, buprenorphine, naltrexone, methadone), payment accepted (Medicaid `MD`, Medicare `MC`, private insurance `PI`, cash, sliding fee …), facility operator, licensing, special programs, ages and languages served, telehealth (`TELE`). The measure is a count of facilities (in a county, by type and by key service). Georgia 2025: SU 278 facilities (OTP 62, buprenorphine `BU` 146, naltrexone `NU` 122, Medicaid 168, telehealth 215); MH 232 (Medicaid 173, telehealth 185).

## Measure-Family Assessment

- **Families found**: 1
- **Verdict**: SINGLE TOPIC (`health/samhsa/treatment_facilities`, as the doc suggests)

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | A treatment facility listed in the directory (by county after ZIP→county) | (derived) facility counts by directory (SU / MH) × service flag (any, OTP, buprenorphine, naltrexone, accepts Medicaid, telehealth …) | num_facilities | `health/samhsa/treatment_facilities` |

All counts are subsets of the same event (a listed facility), so one family, but the service flags are non-additive: one facility carries many codes, and 137 of Georgia's 2025 SU facilities are also in the MH directory (matched on name1 + street1 + zip), so SU + MH must not be summed. Declare `non_additive` on the directory and service columns; the "any service" total comes from distinct facilities.

## Eras

### Era 1: 2022, 2024, 2025 (lower-case headers) and Era 2: 2023 (capitalized headers)

The 13 columns are identical in order and meaning in every file; only the capitalization differs (2023 SU and MH Facilities List: `Name1`, `Name2`, `Street1`, `Street2`, `City`, `State`, `Zip`, `Phone`, `Intake1`, `Intake2`, `Intake1a`, `Intake2a`, `Service_code_info`; 2023 MH reference sheet: `Category_code` …). Lower-case the headers on read and the files form one schema. Representative file: `2025_SU_Facilities_for_All_City_All.xlsx`.

| Column | Description |
|--------|-------------|
| name1 | Facility name |
| name2 | Second name line (program or parent organization), often null |
| street1 | Street address (null for a few facilities with no published address: 556 national / 7 GA in 2025 SU, 10 GA in 2025 MH; 0 before 2025) |
| street2 | Suite / second address line |
| city | City (mixed case; a few lower-case values, e.g. `warren`) |
| state | Two-letter state or territory code |
| zip | 5-digit ZIP, string with leading zeros (all rows 5 characters) |
| phone | Main phone, `NNN-NNN-NNNN`, sometimes with ` xNNNN` extension |
| intake1, intake2 | Intake phone numbers |
| intake1a, intake2a | Alternate intake numbers (almost always null) |
| service_code_info | Space-separated service codes, category groups separated by ` * ` |

#### Sample Data (Georgia, 2025 SU; service string omitted)

| name1 | name2 | street1 | street2 | city | state | zip | phone | intake1 | intake2 |
|---|---|---|---|---|---|---|---|---|---|
| Savannah Treatment Center | Metro Treatment of Georgia LP | 145 Southern Boulevard | Suite B | Savannah | GA | 31405 | 912-233-6430 x29405 | 912-233-6430 | 877-284-7074 |
| Edge Treatment LLC | null | 11205 Alpharetta Parkway | Suite H-4 | Roswell | GA | 30076 | 470-654-4686 | null | null |
| Empowerment Resource Center In… | null | 230 Peachtree Street NW | Suite 1800 | Atlanta | GA | 30303 | 404-526-1145 | null | 404-526-1148 |

Example `service_code_info` (2025 SU, Alabama): `SA DT SUMH * OP OD IOP OMB ORT * MU BU NU * ACMA PMAT * … * PVTP * SSA STMH CARF SOTP DEA * FSA MC MD PI CASH SAMHSA * …`

#### Statistics

All columns are strings. 2025 SU: 13,460 rows; `zip` min `00603`, max `99929`; every row has name1, city, state, zip, phone, service_code_info.

#### Null Counts (2025 SU / 2025 MH)

name1 0/0, name2 5,978/6,043, street1 556/773, street2 9,409/9,843, city 0/0, state 0/0, zip 0/0, phone 0/0, intake1 9,084/9,538, intake2 11,195/12,050, intake1a 13,443/14,091, intake2a 13,450/14,098, service_code_info 0/0. (Earlier years: `phone` null on 1 row in 2022 SU and 2023 SU; street1 never null.)

#### Categorical Columns

| Column | Distinct Values |
|--------|----------------|
| state (2025 SU, 54) | AK AL AR AZ CA CO CT DC DE FL GA GU HI IA ID IL IN KS KY LA MA MD ME MI MN MO MP MS MT NC ND NE NH NJ NM NV NY OH OK OR PA PR RI SC SD TN TX UT VA VT WA WI WV WY (MH 2025 adds VI; 2022–2023 files have 56 codes) |
| service codes, 2025 SU (223, by category) | TC: SA DT HH SUMH · SET: HI OP RES HID HIT OD ODT IOP OMB ORT RD RL RS · HOSP: GH PSYH · OM: MU BU NU · OMSC: INPE RPE PC · AUT: NAUT NMAUT ACMA PMAT · SMAT: AUINPE AURPE AUPC · OT: DB BUM OTP DM MM UB UN RPN PAIN MOA NMOA DLC MWS NOOP · PHR: ACM DSF METH BSDM BWN BWON BERI NXN VTRL MHIV MHCV LFXD CLND mPREP MMD NRT NSC · TAP: ANG BIA CBT CMI CRV MI MXM RELP SACA TELE TRC TWFA · FOP: LCCG DoD IHS PVTP PVTN STG TBG FED VAMC · LCA: SSA STMH STDH CARF COA HFAP HLA JC NCQA FQHC SOTP DEA · PAY: FSA ITU MC MD TRICARE NP PI CASH SI SAMHSA · PYAS: PA SS · SG: ADOL YA WN PW MN SEN VET ADMIL MILF CJ MHSU COPSU HIV SEXA DV TRMA · ASPT: CMHA CSAA ISC OPC MHPA STU SSU SMHD PIEC · SCR: BABA DAOF DAUT HIVT STDT TBS MST HBT HCT · TRSRV: ACC DP NOE OFD · RSS: SHG HS AOSS RC PEER EMP · OTHR: TGD TOD · DETOX: ADTX BDTX CDTX MDTX ODTX MDET · ECS: HAEC TAEC HEOH SAE TCC ICO GCO FCO MCO VOC · MSRV: HAV HBV · SMP: SMON SMOP SMPD · AGE: CH/AD YAD ADLT SNR · SN: FEM MALE · EXCL: DUI DUIO AUDO OUDO · SL: SP ASL NX OTH · OL: F4 F17 F19 F25 F28 F30 F31 F35 F36 F37 F42 F43 F47 F66 F67 F70 F81 F92 N24 N40 · FVP: VAPN VAPP VPPD · AS: ACU BEDS CM CCC DVFP EIS/HIV MHS SSD TA IPC SPS |
| service codes, 2025 MH (174, by category) | TC: SA MH SUMH · SET: HI OP PHP RES · FT: CMHC MSMH OMH ORES PH PSY RTCA RTCC IPSY SHP VAHC · PHR: CHLOR DROPE FLUPH HALOP LOXAP PERPH PIMOZ PROCH THIOT THIOR TRIFL ARIPI ASENA BREXP CARIP CLOZA ILOPE LURAS OLANZ OLANZ/FLUOX PALIP QUETI RISPE ZIPRA NRT NSC ANTPYCH · TAP: AT CBT CRT CFT DBT ECT EMDR GT IDD IPT KIT TMS TELE AIMS · EMS: CIT PEON PEOFF WI · FOP: DoD LCCG IHS PVTP PVTN STG TBG FED VAMC · LCA: FQHC MHC · PAY: CLF CMHG CSBG FG ITU MC MD TRICARE OSF PI PCF SCJJ SEF CASH SI SMHA SWFS VAF · PYAS: PA SS · SG: YA SEN VET ADMIL MILF CJ MHSU HIV DV TRMA TBI ALZ PED FEP PTSD SED SMI · ASPT: STU · SCR: HIVT STDT TBS MST HBT HCT LABT · RSS: HS PEER · ECS: TCC · SMP: SMON SMOP SMPD · AGE: CH/AD YAD ADLT SNR · SL: SP ASL NX OTH · OL: (same 20 language codes as SU) · FVP: VAPN VAPP VPPD · AS: ACT AOT CDM COOT DEC FPSY ICM IMR LAD PRS SUPEM SH TPC VRS CM IPC SPS ES |

Code changes between directories (read each year's own reference sheet; never decode one year with another's): SU 2025 vs 2024 renamed/added `ADMIL ADOL ASL BEDS CASH CH/AD DUI DUIO DoD EIS/HIV HIV IHS IOP MHSU MILF OTH SAMHSA SEN SEXA SSU TRICARE YA mPREP` and dropped `AD ADM AH BC CHLD CO DDF DU DUO EIH FX GL HV IH MF MOTI MPEP OIT SAMF SE SF STAG TAY XA` (largely renames, e.g. HV→HIV, SE→SEN, DU→DUI, MF→MILF, ADM→ADMIL, TAY→YA, CHLD→CH/AD); 2022 SU also had `BMW MMW ULC` and lacked `DLC MWS`. MH 2025 vs 2024 added `ADMIL AIMS ASL CASH CH/AD DoD FEP HIV IHS MHSU MILF OLANZ/FLUOX OTH PHP SEN SUPEM TRICARE YA`, dropped `ADM AH AIM CBHC CHLD CO DDF FX GL HV IH MF MI OLANZF PEFP PHDT SE SEMP SF TAY`. The codes the suggested topic needs (`SA`, `MH`, `OTP`, `BU`, `NU`, `MD`, `TELE`) are stable across all four years.

#### Suppression Markers

None. No numeric columns.

## ETL Considerations

- Lower-case the 2023 headers; otherwise one schema across all eight files.
- Filter `state == "GA"`; ZIP is the only geography. ZIP → county needs a crosswalk (HUD USPS ZIP-county, residential share) and a rule for ZIPs spanning counties; label the result an allocation. Georgia uses 164 distinct ZIPs (2025 SU) / 155 (2025 MH), all `3xxxx`.
- Parse `service_code_info` by splitting on whitespace and dropping `*`; decode with the same file's `Service Code Reference`. A facility counts once per code it lists.
- SU and MH directories overlap (137 Georgia facilities in both in 2025): count distinct facilities when combining, or keep `directory` as a non-additive categorical.
- There is no facility ID. Duplicate name1 + street1 + zip combinations exist (487 national rows in 2025 SU, 477 in 2025 MH), usually separate programs at one address (different `name2`); decide whether a facility is a row or a distinct address.
- The 2025 MH directory roughly doubles Georgia's listed MH facilities (138 → 232) while SU grows modestly (240 → 278): treat the year-over-year change as a listing change until confirmed.
- `year` should be the directory year with a `year_meaning` naming the survey year (directory 2025 = N-SUMHSS 2024), or the survey year itself; decide in the transform.
- Phone columns are business numbers; they have no place in gold (not needed for counts).

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| (file name) | fact_key | year | Directory year (or survey year = directory − 1), via `year_meaning` |
| zip (+ state) | fact_key | county_fips | After ZIP→county allocation; Georgia only |
| (file: SU / MH) | fact_categorical | directory | `substance_use`, `mental_health`; non-additive (overlap) |
| service_code_info | fact_categorical | service | Derived flags (all, opioid_treatment_program, buprenorphine, naltrexone, accepts_medicaid, telehealth …); non-additive |
| (derived) | fact_metric | num_facilities | Key metric; unit count |
| name1, name2 | not_in_gold | — | Facility names; a future facility layer only |
| street1, street2, city | not_in_gold | — | Address used only for de-duplication |
| state | not_in_gold | — | Filter to GA |
| phone, intake1, intake2, intake1a, intake2a | not_in_gold | — | Business phone numbers |
| Service Code Reference sheet | not_in_gold | — | Decoding table for `service` labels |

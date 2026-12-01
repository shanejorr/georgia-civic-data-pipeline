# hrsa_zip_zcta_crosswalk — Bronze Data Structure

> **Reference source, not a fact topic.** HRSA GeoCare Navigator's ZIP Code to
> ZCTA Crosswalk assigns every U.S. ZIP code, PO box and single-organization
> ZIPs included, to a ZIP Code Tabulation Area (ZCTA). Two health topics read it
> through `src/etl/health/_zip_county.py` (`read_zip_zcta_crosswalk`,
> `resolve_zcta`) to place Georgia ZIPs that are not 2020 ZCTAs, which have no
> area or population of their own: `health/hrsa/health_center_patients` (UDS
> patients by home ZIP) and `health/samhsa/treatment_facilities` (facility
> ZIPs). Decided by Shane on 2026-10-30, knowing the reuse terms are unclear
> (Source Provenance). **Never used for CMS clinician addresses**
> (`health/cms/medicare_clinicians`): a PO box on a billing address says where
> mail goes, not where care is given. `health/reference/hrsa_zip_zcta_crosswalk`
> is a `retired: true` bronze-only entry in `topic-status.yaml`, like the other
> `health/reference/*` directories, and both topics list it in their `bronze:`
> field beside `census/reference/zcta` and `census/reference/blocks`.

## Overview

- Topic: hrsa_zip_zcta_crosswalk
- Source: Health Resources and Services Administration (HRSA), GeoCare
  Navigator (formerly UDS Mapper), "ZIP Code to ZCTA Crosswalk", one workbook
  per edition. Every edition the Resources page offers is kept: 2021, 2022,
  2023, 2024 and 2025.
- Files: 5 workbooks (`ZIPCodetoZCTACrosswalk{YYYY}UDS.xlsx`), national, each
  with a ZIP sheet and a `Sources and Data Notes` sheet.
- Unreadable files: none.
- Year representation: the edition year in the file name only; no year column.
  Each edition names its ZCTA and ZIP vintages on its notes sheet (Excel Sheet
  Structure).
- Filename-to-data year offset: no year column to compare. The 2023-2025
  editions use ZIP boundaries of March 2023, June 2023 and June 2025, and
  TIGER ZCTAs of 2022, 2023 and 2024 (all 2020 Census ZCTAs). The 2021
  edition uses 2019 TIGER ZCTAs, which are the **2010** Census ZCTAs; the 2022
  edition uses the 2020 Census ZCTAs.
- Detail levels: ZIP code (national). No state, county or tract rows.
- Percentage scale: none (no numeric measure).
- Checksums generated: 2026-10-30

## Source Provenance

From `_provenance.md` in this directory:

- **Source URL**: https://data.hrsa.gov/DataDownload/GeoCareNavigator/ZIPCodetoZCTACrosswalk{YYYY}UDS.xlsx
  for YYYY = 2021-2025, listed on https://data.hrsa.gov/GeoCareNavigator/Resources
  (no login). Server `Last-Modified`: 2021, 2022 and 2023 editions 2025-07-18;
  2024 edition 2026-02-13; 2025 edition 2026-10-23.
- **Retrieved**: 2026-10-30 (UTC)
- **Method**: scripted fetch, `uv run python -m src.etl.health.reference.download
  --topics hrsa_zip_zcta_crosswalk` (paced one request per second per host,
  skip-existing, `.part` writes; files kept byte for byte as served). The 2025
  file's SHA-256 equals the copy checked on 2026-10-29.
- **Reuse terms: HRSA states none.** The Resources page attaches no terms to
  the crosswalk rows: its shared "Data Usage Terms & Conditions" dialog is an
  empty template, filled only by a per-file call that no crosswalk row makes.
  The workbooks carry no license statement either (checked 2026-10-29).
- **The ZIP points are Esri's.** Every edition's `Sources and Data Notes`
  sheet credits its ZIP Code points to the "U.S. ZIP Code Points Feature Layer
  by esri_dm" (https://www.arcgis.com/home/item.html?id=dc123f738bf846779c49db6472f82a4b,
  owner `esri_dm`, sources "Esri; TomTom North America, Inc.; United States
  Postal Service (USPS)", licensed under the Esri Master License Agreement),
  and its ZCTAs to Census TIGER/Line. The transform helper stops the run if a
  notes sheet stops naming `esri_dm` and that item id, so the attribution the
  topics state stays true.
- **Attribution used in gold contracts**: "ZIP points: Esri, via HRSA".

## File Checksums

Generated: 2026-10-30 (identical to `_provenance.md`)

| File | SHA-256 |
|------|---------|
| ZIPCodetoZCTACrosswalk2021UDS.xlsx | 5037104b634dc4f3d90b4c64408cc661842308db49ed9fa9c3f9e0dff1bce4ed |
| ZIPCodetoZCTACrosswalk2022UDS.xlsx | 6a9be13b6e3135d88ef297d1a4fb405f8c7e9d0099a25b9420644e0ca58f4221 |
| ZIPCodetoZCTACrosswalk2023UDS.xlsx | d3666b16f013ec940f6c14d97dc0ae9e2aba5edbf9bf63ac371e2dbb215b54b7 |
| ZIPCodetoZCTACrosswalk2024UDS.xlsx | 29e5a007c6825a17336dde863ea35ae35de8b142fe224279f2ec241bd69a249f |
| ZIPCodetoZCTACrosswalk2025UDS.xlsx | fcc980f90d13dbe66556748766044232f975e1afa63e43f62184165326dd4b10 |

Sizes (bytes): 2021 1,510,864; 2022 1,512,369; 2023 1,521,898; 2024
1,496,234; 2025 1,512,516 (each equal to the server's `Content-Length`).

## Excel Sheet Structure

| Edition | ZIP sheet (dimension) | Notes sheet | ZCTA and ZIP vintage (notes sheet, verbatim in substance) |
|---------|-----------------------|-------------|-----------------------------------------------------------|
| 2021 | `Zip to ZCTA` (A1:F41092) | `Sources and Data Notes` (A1:B5) | "uses 2019 ZCTA geographic boundaries. These are based on the Census 2010 ZCTA areas"; ACS 2016-2020 |
| 2022 | `ZiptoZCTA` (A1:F41062) | `Sources and Data Notes` (A1:B5) | "uses the Census 2020 geographic boundaries for ZCTAs and the ACS 2017-2022 estimates" |
| 2023 | `ZiptoZCTA` (A1:F41063) | `Sources and Data Notes` (A1:B5) | Census TIGER 2022 ZCTAs, March 2023 ZIP boundaries |
| 2024 | `ZiptoZCTA` (A1:F41062) | `Sources and Data Notes` (A1:C7) | Census TIGER 2023 ZCTAs, June 2023 ZIP boundaries |
| 2025 | `ZIPtoZCTA` (A1:G41045) | `Sources and Data Notes` (A1:C6) | Census TIGER 2024 ZCTAs, June 2025 ZIP boundaries |

- One data sheet per workbook (the first); its name changes spelling across
  editions, so the helper pins it per edition. The notes sheet is metadata:
  a three-row table (dataset, source, link) for the ZIP points (Esri) and the
  ZCTAs (Census TIGER/Line), plus the vintage note.
- The 2025 ZIP sheet's dimension reaches column G, but G has no header and no
  value in any row; readers see six columns.
- Headers: 2021 spells `zip_join_type` in lower case, 2022-2023 spell `zcta`
  and `zip_join_type` in lower case; 2024-2025 are all upper case. The helper
  upper-cases headers and pins the six names.

## Summary

ZIP codes are USPS delivery routes, not areas; the Census Bureau's ZCTAs are
their areal stand-ins, but a PO box ZIP, a single-organization ("large volume
customer") ZIP or a ZIP created or retired since the census has no ZCTA. HRSA
built this crosswalk for UDS service-area work: every ZIP that is itself a ZCTA
maps to itself ("Zip matches ZCTA"), and every other ZIP maps to the ZCTA that
contains its ZIP point ("Spatial join to ZCTA"). It does not split a ZCTA among
counties; `census/reference/zcta` does that. Together they place a non-ZCTA
ZIP: the crosswalk gives its ZCTA, the ZCTA's 2020 population shares give the
county (or its largest county, for a facility).

Georgia in the 2022-2025 editions: **951 ZIPs** (950 with a Georgia prefix plus
`36855`, the Alabama ZCTA with Georgia residents that `is_georgia_zip` counts):
752 that are Georgia 2020 ZCTAs, each mapped to itself, and **199 that are not
ZCTAs** (194 "Post Office or large volume customer", 5 "Zip Code Area"), every
one mapped to a Georgia 2020 ZCTA. The four editions' Georgia rows are
identical: the same 951 ZIPs, the same 199 assignments.

## Measure-Family Assessment

- **Families found**: 0 (reference only, no gold topic)
- **Verdict**: reference only, no gold topic. The files are a lookup for two
  ZIP-coded health transforms; nothing here is published as a fact table.

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| none | (a geographic assignment, not an event) | none (every column is a code or label) | none | none (reference only, no gold topic) |

## Eras

One layout in all five editions (six columns, upper-cased names). The editions
differ in ZCTA vintage, not in columns.

### Era 1: editions 2021-2025

| Column | Description |
|--------|-------------|
| ZIP_CODE | 5-digit ZIP code (text; leading zeros kept). Unique within an edition except a few repeated rows in other states (below). |
| PO_NAME | USPS post office (place) name, e.g. `Mansfield` |
| STATE | USPS state or territory code (59 values: states, DC and territories) |
| ZIP_TYPE | `Zip Code Area` (a delivery area), `Post Office or large volume customer` (a PO box or single-organization ZIP), or `populated ZCTA, missing zip` (a ZCTA with no current ZIP) |
| ZCTA | The 5-digit ZCTA the ZIP is assigned to. Empty (NULL in 2021-2023, empty string in 2024-2025) for the 8 Pacific territory ZIPs with no ZCTA. |
| ZIP_JOIN_TYPE | `Zip matches ZCTA` (ZIP = ZCTA), `Spatial join to ZCTA` (the ZCTA containing the ZIP point), `territory zip, no ZCTA available`, `populated ZCTA, missing zip` |

#### Sample Data (2025, Georgia)

```
ZIP_CODE  PO_NAME    STATE  ZIP_TYPE       ZCTA   ZIP_JOIN_TYPE
30055     Mansfield  GA     Zip Code Area  30055  Zip matches ZCTA
31069     Perry      GA     Zip Code Area  31069  Zip matches ZCTA
31716     Baconton   GA     Zip Code Area  31716  Zip matches ZCTA
31643     Quitman    GA     Zip Code Area  31643  Zip matches ZCTA
31049     Kite       GA     Zip Code Area  31049  Zip matches ZCTA
31010     Cordele    GA     Post Office or large volume customer  31015  Spatial join to ZCTA
```

#### Statistics

| Edition | Rows | Distinct ZIPs | Georgia ZIPs (`is_georgia_zip`) | Repeated rows |
|---------|-----:|--------------:|--------------------------------:|---------------|
| 2021 | 41,091 | 41,091 | 952 | none |
| 2022 | 41,061 | 41,061 | 951 | none |
| 2023 | 41,062 | 41,061 | 951 | `42223` (Fort Campbell, TN) twice, identical |
| 2024 | 41,061 | 41,061 | 951 | none |
| 2025 | 41,044 | 41,041 | 951 | `42223` (TN), `57638` (SD), `65761` (MO) twice each, identical |

No Georgia ZIP repeats in any edition. Every ZIP and ZCTA is 5 digits.

#### Null Counts

Only `ZCTA`: 8 NULLs in 2021-2023 and 8 empty strings in 2024-2025, all the
Pacific territory ZIPs (`96939`, `96940` PW; `96941`-`96944` FM; `96960`,
`96970` MH). No Georgia row has an empty field.

#### Categorical Columns

National, ZIP_TYPE x ZIP_JOIN_TYPE:

| ZIP_TYPE | ZIP_JOIN_TYPE | 2021 | 2022 | 2023 | 2024 | 2025 |
|----------|---------------|-----:|-----:|-----:|-----:|-----:|
| Zip Code Area | Zip matches ZCTA | 31,320 | 31,649 | 31,649 | 31,648 | 31,651 |
| Post Office or large volume customer | Spatial join to ZCTA | 7,395 | 7,043 | 7,043 | 7,043 | 7,022 |
| Post Office or large volume customer | Zip matches ZCTA | 1,803 | 2,139 | 2,140 | 2,140 | 2,139 |
| Zip Code Area | Spatial join to ZCTA | 549 | 220 | 220 | 220 | 221 |
| populated ZCTA, missing zip | populated ZCTA, missing zip | 16 | 2 | 2 | 2 | 3 |
| Post Office or large volume customer | territory zip, no ZCTA available | 7 | 7 | 7 | 7 | 7 |
| Zip Code Area | territory zip, no ZCTA available | 1 | 1 | 1 | 1 | 1 |

Georgia (`STATE == 'GA'`; `36855` is filed under AL, "Zip Code Area", "Zip
matches ZCTA" in every edition):

| ZIP_TYPE | ZIP_JOIN_TYPE | 2021 | 2022-2025 (each) |
|----------|---------------|-----:|-----------------:|
| Zip Code Area | Zip matches ZCTA | 696 | 700 |
| Post Office or large volume customer | Spatial join to ZCTA | 207 | 194 |
| Post Office or large volume customer | Zip matches ZCTA | 39 | 51 |
| Zip Code Area | Spatial join to ZCTA | 9 | 5 |

Every Georgia-prefix ZIP (`300`-`319`, `398`, `399`) is filed under `GA`, and
every Georgia row's ZCTA has a Georgia prefix.

#### Suppression Markers

None: no numeric columns.

## Checks against the 2020 ZCTAs (run 2026-10-30)

Against `census/reference/zcta` (752 Georgia 2020 ZCTAs; 33,774 national):

| Edition | Georgia ZIPs | Not a Georgia 2020 ZCTA | Of those, placed in a Georgia 2020 ZCTA | ZIP that is a 2020 ZCTA mapped elsewhere | Mapped outside Georgia's 2020 ZCTAs |
|---------|-------------:|------------------------:|----------------------------------------:|------------------------------------------:|------------------------------------:|
| 2021 | 952 | 200 | 195 | **21** | **5** |
| 2022 | 951 | 199 | 199 | 0 | 0 |
| 2023 | 951 | 199 | 199 | 0 | 0 |
| 2024 | 951 | 199 | 199 | 0 | 0 |
| 2025 | 951 | 199 | 199 | 0 | 0 |

- **2022-2025 agree with the 2020 ZCTAs completely:** every Georgia 2020 ZCTA
  is listed and maps to itself, and every other Georgia ZIP maps into
  Georgia's 2020 ZCTA set. The four editions' Georgia assignments are
  identical (no ZIP added, dropped or reassigned between them).
- **The 2021 edition fails both tests, because it is built on 2010 ZCTAs.**
  - 21 Georgia ZIPs that are 2020 ZCTAs are spatially joined to another
    (2010) ZCTA: `30018`, `30090`, `30111`, `30229`, `30272`, `30414`,
    `30539`, `30597`, `30598`, `30639`, `30724`, `31004`, `31034`, `31333`,
    `31421`, `31564`, `31599`, `31704`, `31727`, `31753`, `39832`.
  - 5 Georgia ZIPs map to 2010 ZCTAs retired in 2020: `30164` (Rome),
    `30438` (Manassas), `30475` (Vidalia), `30903` (Augusta), `31304`
    (Crescent), each "Zip matches ZCTA".
  - Against 2022 it also lists one more ZIP (`31144`) and assigns three ZIPs
    differently besides those five (`30146` -> `30115` not `30188`, `30447`
    -> `30401` not `31002`, `39829` -> `39828` not `39897`).
  - `30475`, `30903` and `31304` hold UDS patients in most years, so a run
    using the 2021 edition would stop on its own consistency rule whatever ZIPs
    it was limited to.
- **Hence the edition rule** (`_zip_county.ZipZctaCrosswalk.edition_for`):
  the data year's own edition where it is usable, else the nearest usable one
  (ties to the earlier). Usable = 2022-2025, so UDS 2005-2022 and SAMHSA survey
  years 2021-2022 use the 2022 edition, and later years their own. The 2021
  edition stays in bronze as served; every run re-checks that it still fails
  in exactly the pinned way (21 and 5), so a re-issued 2021 edition stops the
  run until it is looked at again.

## Coverage of the two topics' bronze (checked 2026-10-30)

"Non-ZCTA ZIP" below means a Georgia ZIP (`is_georgia_zip`) that is not a
Georgia 2020 ZCTA.

### `health/hrsa/health_center_patients` (UDS ZIP sheet, H80 + LAL, 2005-2025)

ZIP rows, insurance `all`. "ZIPs" counts distinct ZIPs with any cell
(numeric or suppressed); "patients" are numeric cells. Non-ZCTA columns are
the `census/reference/zcta` report's table; the edition is the one each year
uses.

| Year | Non-ZCTA ZIPs | Their patients | Edition | ZIPs placed | Patients placed | ZIPs left | Patients left |
|------|--------------:|---------------:|--------:|------------:|----------------:|----------:|--------------:|
| 2005 | 113 | 953 | 2022 | 85 | 883 | 28 | 70 |
| 2006 | 101 | 2,266 | 2022 | 70 | 1,316 | 31 | 950 |
| 2007 | 103 | 1,385 | 2022 | 83 | 1,385 | 20 | 0 |
| 2008 | 85 | 2,145 | 2022 | 73 | 2,084 | 12 | 61 |
| 2009 | 93 | 2,061 | 2022 | 69 | 1,692 | 24 | 369 |
| 2010 | 64 | 2,052 | 2022 | 64 | 2,052 | 0 | 0 |
| 2011 | 65 | 1,692 | 2022 | 65 | 1,692 | 0 | 0 |
| 2012 | 133 | 3,811 | 2022 | 106 | 2,169 | 27 | 1,642 |
| 2013 | 104 | 2,071 | 2022 | 97 | 2,040 | 7 | 31 |
| 2014 | 75 | 2,466 | 2022 | 63 | 2,448 | 12 | 18 |
| 2015 | 76 | 2,562 | 2022 | 63 | 2,504 | 13 | 58 |
| 2016 | 90 | 2,351 | 2022 | 79 | 2,351 | 11 | 0 |
| 2017 | 84 | 2,469 | 2022 | 82 | 2,469 | 2 | 0 |
| 2018 | 82 | 2,024 | 2022 | 78 | 1,987 | 4 | 37 |
| 2019 | 69 | 2,175 | 2022 | 66 | 2,148 | 3 | 27 |
| 2020 | 71 | 2,039 | 2022 | 70 | 2,039 | 1 | 0 |
| 2021 | 56 | 1,974 | 2022 | 48 | 1,974 | 8 | 0 |
| 2022 | 60 | 1,885 | 2022 | 52 | 1,638 | 8 | 247 |
| 2023 | 69 | 1,919 | 2023 | 66 | 1,919 | 3 | 0 |
| 2024 | 58 | 1,821 | 2024 | 56 | 1,722 | 2 | 99 |
| 2025 | 49 | 1,755 | 2025 | 48 | 1,755 | 1 | 0 |

The crosswalk places **40,267 of the 43,876 non-ZCTA patient-years (91.8%)**,
all of them in 2007, 2010, 2011, 2016, 2017, 2020, 2021, 2023 and 2025. The
3,609 left are in 26 ZIPs on no edition (retired or invalid): `31251` (2012,
1,642), `30393` (2006, 950), `30652` (2009, 369), `39847` (2022, 143), `31458`
(2022, 104), `39887` (2024, 99), then 58 or fewer each. ZIPs left with only
suppressed cells count as ZIPs, not patients. 20,079 of the placed
patient-years are in ZCTAs that cross a county line and are split by
population share like any ZIP there; none lands in a border ZCTA that crosses
the state line. 2025's largest: `31010` Cordele -> `31015` (Crisp, 295),
`30069` Marietta -> `30060` (Cobb, 208), `30916` Augusta -> `30906`
(Richmond, 83), `31706` Albany -> `31701` (Dougherty, 81), `30459` Statesboro
-> `30458` (Bulloch, 79).

These figures are pinned in the transform (`BRONZE_REPORT_PINS` and
`CROSSWALK_PINS`).

### `health/samhsa/treatment_facilities` (eight directories, survey years 2021-2024)

10 of the 1,718 Georgia listings (0.6%) have a non-ZCTA ZIP, three ZIPs in
all. The crosswalk places each where the transform used to pin it by hand
from the listing's own record:

| ZIP | Facility | Crosswalk ZCTA | County (largest) | Listings |
|-----|----------|---------------:|------------------|----------|
| `31799` | Archbold Northside, Thomasville (hospital ZIP) | `31792` | Thomas (13275) | 7: every directory but MH 2025 (survey 2024) |
| `30459` | Pineland BHDD Johns Place, Statesboro | `30458` | Bulloch (13031) | MH 2023 and 2024 (survey 2022, 2023) |
| `30061` | Extension Inc Womens Campus, a Marietta PO box | `30060` | Cobb (13067) | SU 2025 (survey 2024) |

No listing stays unplaced, and the crosswalk changed no facility count in gold (checked 2026-10-30 against the previous run).

## ETL Considerations

- **Read with the helper** (`_zip_county.read_zip_zcta_crosswalk(manifest,
  zip_county)`), never on its own: it needs the 2020 ZCTA table to check each
  edition. It reads each ZIP sheet by its pinned name with
  `pl.read_excel(engine="calamine", infer_schema_length=0)` (every value text,
  leading zeros kept), upper-cases the headers, strips whitespace, and checks:
  - the six columns, the pinned row count and the sheet dimension (read loss
    recorded on the manifest);
  - Georgia ZIPs unique, every Georgia ZCTA 5 digits, the join type equal to
    "ZIP = ZCTA", the ZIP type one of the two Georgia values, every
    Georgia-prefix ZIP filed under `GA`;
  - every Georgia ZIP mapped into Georgia's 2020 ZCTAs, and every ZIP that is a
    2020 ZCTA mapped to itself (**the run stops otherwise** for a usable
    edition);
  - the pinned Georgia counts (951, 199, 199);
  - the notes sheet still naming `esri_dm` and the item id.
- **Join on the normalized 5-digit ZIP** (`normalize_zip`) and the data year's
  edition (`resolve_zcta` adds `zcta`, `zcta_source` = `zcta` /
  `hrsa_crosswalk` / NULL, and `xwalk_edition`). A ZIP that is a Georgia 2020
  ZCTA never goes through the crosswalk.
- **Not for billing addresses.** `read_zip_county` and `largest_county` never
  read this directory; `medicare_clinicians` must not call
  `read_zip_zcta_crosswalk`.
- **Vintage.** The 2022-2025 editions use 2020 Census ZCTAs (TIGER 2022-2024
  redraws no ZCTA), matching `census/reference/zcta`. A new edition on 2030
  ZCTAs would fail the checks and stop the run.
- **Refresh.** HRSA re-posts editions in place (the 2025 file was modified
  2026-10-23). After a re-pull with `--force`, re-run this report and update
  `HRSA_XWALK_PINS` (and `CROSSWALK_PINS` in the patients transform) if the
  Georgia figures change; a new edition needs an entry in
  `HRSA_XWALK_EDITIONS`, its pins and the downloader's year list.

## Gold Schema Classification

Reference only: nothing here is a gold column.

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| ZIP_CODE | not_in_gold | — | Join key for a record's normalized 5-digit ZIP |
| ZCTA | not_in_gold | — | The ZCTA a non-ZCTA ZIP takes; then the ZCTA's county shares or largest county give `county_fips` |
| ZIP_TYPE | not_in_gold | — | Checked (two Georgia values); recorded per edition on the manifest |
| ZIP_JOIN_TYPE | not_in_gold | — | Checked against ZIP = ZCTA |
| PO_NAME, STATE | not_in_gold | — | Descriptive; STATE checked for Georgia-prefix ZIPs |

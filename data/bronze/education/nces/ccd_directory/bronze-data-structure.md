# ccd_directory — Bronze Data Structure

> **Dimension-enrichment source, not a fact topic.** This bronze feeds the
> education **dimension tables** (`schools.parquet` / `districts.parquet`
> directory attributes) via `src/etl/education/build_dimensions.py`. It never
> gets its own gold output — `education/nces/ccd_directory` is a
> `retired: true` bronze-only tombstone in `topic-status.yaml` (same pattern
> as `enrollment_by_subgroup_programs`), so `/next-topic` and the pipeline
> skills never pick it up.

## Overview

- Topic: ccd_directory (bronze-only; consumed by the dimension build and the
  school-zones inventory)
- Source: National Center for Education Statistics, three products, all
  downloaded from nces.ed.gov (no intermediary):
  - **CCD school and LEA directory files** (component 029), **SY 2025-26
    preliminary release (0a, NCES 2026-022)**: names, location addresses,
    phone, website, operational status, school type, charter flag, grade
    span, school level.
  - **EDGE public school and public LEA geocode files, 2024-25** (the newest
    posted; the 2025-26 files are announced but return 404 on 2026-10-26):
    latitude/longitude, county FIPS, urban-centric locale. The CCD directory
    files have carried none of these since SY 2014-15.
  - **CCD school characteristics file** (component 129), **SY 2024-25 (1a)**:
    the `VIRTUAL` flag, read by the school-zones inventory only. The 2025-26
    preliminary release has no characteristics component.
- **History, SY 2003-04 to 2024-25** (a lookup of last-known attributes for
  dimension rows the snapshot does not list as operating; see "History"
  below): every earlier year's school and LEA file, plus that year's EDGE
  geocodes from SY 2014-15 on.
- Files: 69 CSVs, each the Georgia rows of one national NCES file with every
  column kept verbatim as text (CCD: `FIPST == "13"`, the same rows as
  `ST == "GA"`; EDGE: `OPSTFIPS == "13"`, 2014-15 GEOIDS: `FIPST == "13"`).
- Year representation: one school year per file, in NCES notation in the
  filename (`_2526` = SY 2025-26 = repo-convention year 2026) and in the
  file's own `SCHOOL_YEAR` / `SCHOOLYEAR` column (`2025-2026`, `2024-2025`).
  The dimension build treats the SY 2025-26 directory as the **current-state
  snapshot** (it alone sets `active`) and the earlier years as a lookup.
- Detail levels: school and LEA (district). All Georgia.
- Percentage scale: n/a — directory attributes only (no metrics ingested).
- Checksums: table below (also in `_provenance.md`, with the national zips'
  checksums).

## Source Provenance

Full detail in `_provenance.md` (same directory). Scripted fetch —
`src/etl/education/nces/download.py` (re-runnable; filters each national
file to Georgia and records the national zip's sha256). Catalogs:
<https://nces.ed.gov/ccd/files.asp> (the page's file list comes from
`https://nces.ed.gov/ccd/datatables/api/File/...`) and
<https://nces.ed.gov/programs/edge/Geographic/SchoolLocations>.

## File Structure (snapshot)

| File | Rows | Grain / key | Columns |
|------|------|-------------|---------|
| `nces_ccd_school_directory_ga_2526.csv` | 2,345 | one per school; `NCESSCH` (12-digit, unique); `ST_SCHID` = `"GA-<district_code>-<school_code>"` (GOSA codes; 2,345/2,345 in that shape) | 65 (NCES CCD 029 school layout) |
| `nces_ccd_lea_directory_ga_2526.csv` | 260 | one per LEA; `LEAID` (7-digit); `ST_LEAID` = `"GA-<district_code>"` (260/260, incl. RESAs and 7-digit charters) | 58 (NCES CCD 029 LEA layout) |
| `nces_edge_geocode_school_ga_2425.csv` | 2,349 | one per school; `NCESSCH` | 23: `NCESSCH, LEAID, NAME, OPSTFIPS, STREET, CITY, STATE, ZIP, STFIP, CNTY, NMCNTY, LOCALE, LAT, LON, CBSA, NMCBSA, CBSATYPE, CSA, NMCSA, CD, SLDL, SLDU, SCHOOLYEAR` |
| `nces_edge_geocode_lea_ga_2425.csv` | 256 | one per LEA; `LEAID` | 34: as the school file without `NCESSCH`, plus `LOCALE` and the 12 `PCT_*` locale shares |
| `nces_ccd_school_characteristics_ga_2425.csv` | 2,329 | one per school; `NCESSCH` | 17 (NCES CCD 129 layout: `SHARED_TIME`, `NSLP_STATUS`, `VIRTUAL`, ...) |

The EDGE `.TXT` files are pipe-delimited with no header row (fields with a
`|` inside are double-quoted); the download script names the columns from the
header row of the `.xlsx` in the same zip, then writes a headed CSV.

### Join-key notes (verified 2026-10-26)

- **Districts join on `ST_LEAID`**, NOT on `LEAID == "13" + district_census_id`:
  the census id is a host-county mapping for charters, so that identity fails
  for charter districts; `ST_LEAID` is exact for all 260.
- **Schools join on `ST_SCHID`**, parsed into the composite
  `(district_code, school_code)` key (zfill 3/4).
- **EDGE joins on `NCESSCH` (schools) and `LEAID` (districts).** 2,329 of the
  2,345 directory schools and 253 of the 260 LEAs are in the 2024-25 EDGE
  files; the 16 schools and 7 LEAs missing are new in SY 2025-26 (status New
  or Future) and get NULL coordinates, county and locale.
- **Characteristics joins on `NCESSCH`**: 2,329 of 2,345 (the same 16 new
  schools are absent).

### Code values used (SY 2025-26 Georgia rows)

- `LEVEL` (text): Elementary 1,305, Middle 484, High 482, Other 43,
  Secondary 5, Prekindergarten 3, Not reported 23. NCES also uses Ungraded,
  Adult Education and Not applicable.
- `UPDATED_STATUS` (= `SY_STATUS` for every GA row): 1 Open 2,314, 2 Closed
  16, 3 New 8, 7 Future 7. Full code list: 1 Open, 2 Closed, 3 New, 4 Added,
  5 Changed Agency, 6 Inactive, 7 Future, 8 Reopened.
- `GSLO` / `GSHI`: `PK`, `KG`, `01`-`12`, `M` (missing; the 23 Not reported
  schools). NCES also uses `13`, `UG`, `AE` and `N`.
- `CHARTER_TEXT`: Yes 105, No 2,240 (NCES also uses Not applicable).
- `SCH_TYPE` / `SCH_TYPE_TEXT`: 1 Regular 2,306, 2 Special Education 12,
  4 Alternative 27 (3 = Career and Technical).
- `LSTREET1`-`LSTREET3`: NCES cuts `LSTREET1` at 30 characters and carries
  the rest in `LSTREET2` (12 schools, 5 LEAs), sometimes mid-word
  ("Summit Bui" + "lding 2"); `LSTREET3` is empty.
- `WEBSITE`: non-empty for 1,019 schools.
- EDGE `LOCALE`: two-digit urban-centric codes 11-13 city, 21-23 suburb,
  31-33 town, 41-43 rural (all 2,349 GA schools coded). EDGE `CNTY`: 5-digit
  county FIPS, all with the Georgia prefix 13.
- Characteristics `VIRTUAL`: NOTVIRTUAL 2,316, FULLVIRTUAL 13.
- LEA `UPDATED_STATUS_TEXT`: Open 251, New 4, Future 3, Closed 2.

Layouts and codes: each release's companion file on the CCD files page
(e.g. `SY_2025-26_School_Directory_Companion_2026-022.xlsx`) and the EDGE
geocode documentation.

### Parity with the earlier Urban Institute route (2026-10-26)

Until 2026-10-26 this bronze held the Urban Institute Education Data Portal's
SY 2024-25 CCD directory JSON. Built from the NCES SY 2024-25 directory files
(0a and 1a are identical for Georgia) plus the EDGE 2024-25 geocodes, both
dimensions came out identical to the Urban-built ones, cell for cell: Urban's
codes are NCES's (LEVEL text ↔ Urban `school_level`, `UPDATED_STATUS` ↔
`school_status`, `GSLO`/`GSHI` ↔ the grade codes, FULLVIRTUAL ↔ `virtual`),
Urban's coordinates, county and locale are EDGE 2024-25's, and Urban's street
is the three `LSTREET` lines joined by single spaces.

The two Urban files stay in this directory, checksummed below, as the record
behind that comparison: `urban_ccd_school_directory_2024.json` (2,349 schools,
<https://educationdata.urban.org/api/v1/schools/ccd/directory/2024/?fips=13>)
and `urban_ccd_lea_directory_2024.json` (256 LEAs,
<https://educationdata.urban.org/api/v1/school-districts/ccd/directory/2024/?fips=13>).
Nothing reads them: `build_dimensions` uses the NCES files only.

## History (SY 2003-04 to 2024-25)

Read only as a lookup by `build_dimensions.py`: a dimension row the snapshot
does not list as operating takes all its directory attributes from one earlier
year (the latest year listing it as operating; for a school, preferring a year
whose record has a level) and records it in `directory_year`. A historical row
with no GOSA match is ignored.

| Years | School file | LEA file | Geocodes | State IDs |
|-------|-------------|----------|----------|-----------|
| SY 2003-04 to 2006-07 | `nces_ccd_school_universe_ga_{yy}.csv` (573-578 columns) | `nces_ccd_lea_universe_ga_{yy}.csv` | in the file (`LATCOD`/`LONCOD`, `CONUM`; LEA coordinates from 2006-07 only) | `STID{yy}` (district), `SEASCH{yy}` (4-digit school) |
| SY 2007-08 to 2013-14 | `nces_ccd_school_universe_ga_{yy}.csv` (224-322 columns) | `nces_ccd_lea_universe_ga_{yy}.csv` | in the file | `STID[{yy}]`, `SEASCH[{yy}]` (3- or 7-digit district from 2009-10) |
| SY 2014-15 | `nces_ccd_school_directory_ga_1415.csv` | `nces_ccd_lea_directory_ga_1415.csv` | `nces_edge_geoids_{school,lea}_ga_1415.csv` (`LATCODE`/`LONGCODE`, `CONUM`, `LOCALE`) | `ST_LEAID`, `ST_SCHID` (4-digit school only) |
| SY 2015-16 | `nces_ccd_school_directory_ga_1516.csv` | `nces_ccd_lea_directory_ga_1516.csv` | `nces_edge_geocode_{school,lea}_ga_1516.csv` (`LAT1516`/`LON1516`, `CNTY15`, `LOCALE15`) | `ST_SCHID` = `"<district>-<school>"` |
| SY 2016-17 to 2024-25 | `nces_ccd_school_directory_ga_{yy}.csv` | `nces_ccd_lea_directory_ga_{yy}.csv` | `nces_edge_geocode_{school,lea}_ga_{yy}.csv` (`LAT`/`LON`, `CNTY`, `LOCALE`) | `ST_SCHID` = `"GA-<district>-<school>"`, `ST_LEAID` = `"GA-<district>"` |

Reading notes (verified 2026-10-26):

- **SY 2003-04 to 2006-07 are fixed-width** files with no header, split into
  the columns of NCES's record layout for the year (`psu031alay.txt` ...
  `pau061clay.txt`, URLs in `_provenance.md`) and each field's padding
  stripped; the school files come in three parts by state (Georgia is in the
  A-I part). Five misprinted layout positions are corrected (`LAYOUT_FIXES`
  in the download script): 2003-04 LEA `BOUND03` (printed at METMIC's column
  281; it is column 284) and `UG03`, and four 4-column enrollment counts in
  the 2004-05 and 2005-06 school layouts printed one column short.
- **Implied decimals.** SY 2003-04 to 2005-06 write coordinates as
  `032061379` / `-084232449` (= 32.061379 / -84.232449); later files carry
  the decimal point.
- **Codes.** `LEVEL` is numeric through SY 2016-17 (1 Primary, 2 Middle,
  3 High, 4 Other, N), text after, in mixed capitalization ("Not Reported" in
  2017-18). School status is `STATUS` (universe) / `UPDATED_STATUS`
  (directory), codes 1-8 as in the snapshot; the universe LEA files' status is
  `BOUND` (same codes). Universe `CHARTR`: 1 Yes, 2 No, N. `GSLO`/`GSHI` add
  `00` (no students reported) in 2003-04 and 2004-05. Missing markers in the
  universe files' text fields: `M`, `N`.
- **Locale.** The urban-centric `ULOCAL` starts in SY 2006-07; earlier files
  carry only the metro-centric `LOCALE` (1-8), which the build does not use.
- **Keys.** 14 SY 2005-06 schools carry placeholder `SEASCH` values such as
  `C0105` (schools under construction, status Closed) and are not GOSA codes.
  The SY 2011-12 national school file has two Arizona lines with a stray tab;
  the download keeps only Georgia lines before parsing.
- **Phones** are bare 10-digit strings before SY 2016-17; addresses and names
  are upper case before then.
- **2015-16 EDGE school geocodes** are published as `.xlsx` (and DBF/SAS/GDB)
  only, so they are read from the xlsx; numeric cells are written in their
  shortest round-trip form (`33.673661`).

Each year's GOSA match rate (GA rows, rows whose state IDs parse as GOSA
codes, matched rows, and the same for open rows) is written by every build to
the tracked `src/etl/education/nces_directory_matches.csv`. Open-school match
rates rise from 92.3% (SY 2003-04; the unmatched are mostly psychoeducational,
pre-K and technical-college programs NCES lists and GOSA does not) to 100%
from SY 2015-16; LEAs match 100% in every year.

## File Checksums

| File | SHA-256 |
|------|---------|
| nces_ccd_lea_directory_ga_1415.csv | ebd69da508bf421126bbd243698855cb4f5ac1e3c3c2af87dd86b170523129b9 |
| nces_ccd_lea_directory_ga_1516.csv | da1a8ca3c2bee1999a460132a8d5162030df95be609bbe58d5528975578eb00e |
| nces_ccd_lea_directory_ga_1617.csv | 8d4d7c77660392e74187516ac1f159578b7645198b112fe1f1ec26b207630e26 |
| nces_ccd_lea_directory_ga_1718.csv | ef35b100bc99b27048bf6141a620cfc4b1349f2e8a4d8d7a726ccf10e829732c |
| nces_ccd_lea_directory_ga_1819.csv | 1d75a766f0785899f4d9c4586eb41ef47406ccfa43348684d084a849b67b2c78 |
| nces_ccd_lea_directory_ga_1920.csv | c2eb4e284d32b01f242b265315b8a8c1bc74bf679313065541eccc244536094a |
| nces_ccd_lea_directory_ga_2021.csv | cda092e39c1784eb2c4e064891abfb9c297991ab05a6cf53d774cf8415b6f5f0 |
| nces_ccd_lea_directory_ga_2122.csv | 61b599d81b2ca17a91aebe8dbf80833fee6f098b0f662a84115b39ef533aaef0 |
| nces_ccd_lea_directory_ga_2223.csv | d49baaecf8ca389fc31b554d0164390772777c8a9aa39d78b7781509697c8d0c |
| nces_ccd_lea_directory_ga_2324.csv | c26228264c5ab59038a07d84ae65e53022180265be3593cf64d12169039892c6 |
| nces_ccd_lea_directory_ga_2425.csv | ee6669103518dfef7c429f17341d0df152d6e116436b0a8ea1b9a46a09190f03 |
| nces_ccd_lea_directory_ga_2526.csv | 0a53f7340145635683e4d251467f2fbadce7e08085a36a63f951a0ea7a32e671 |
| nces_ccd_lea_universe_ga_0304.csv | 273cb6f11cb598b79f357100fca19162ef3ed0de3cd53c16f3799ad5304c52be |
| nces_ccd_lea_universe_ga_0405.csv | 2992d745e4ffe2dc9d5e59bbb65c0b07b3a9a8152bd87ae7627d0a2e56873c7c |
| nces_ccd_lea_universe_ga_0506.csv | 06c3b6992a96f40d5a428ee244a2005128c6e9339db619f0a26173524159113f |
| nces_ccd_lea_universe_ga_0607.csv | 2763a79572d77684053300e2fa2151120b705d148429f9d84fa39f138a418d9c |
| nces_ccd_lea_universe_ga_0708.csv | 31635ea3440098ba2146816764c6e67098fd70348cda7d3fb0d650c73fa21ca0 |
| nces_ccd_lea_universe_ga_0809.csv | 419908833137ff0985ec66044c1a6455246cc424ba2f48d3c67fd31643eb7ec1 |
| nces_ccd_lea_universe_ga_0910.csv | c08b84ac6bf7d5e11c6e74494ffcac851e34330a35fc6820424aa2e8fd2c3b69 |
| nces_ccd_lea_universe_ga_1011.csv | 2d2024794b000edab303423ce20a87301bf1c803411e70191e1bc0a096269c6d |
| nces_ccd_lea_universe_ga_1112.csv | 7d7ac5ce42eb4f66ebbeb6252421e79e7d1f37c7a264e1ed458c28c9bc1e6c34 |
| nces_ccd_lea_universe_ga_1213.csv | acc4d3fd761d24e043d3fd4ce41bd50414f1360b03e71ee0c0567904a1071d6d |
| nces_ccd_lea_universe_ga_1314.csv | d3b2baa1ba3e39a2e35d6307d58bac4dff20e182516fc11177af841a493b437c |
| nces_ccd_school_characteristics_ga_2425.csv | 427c5cb57f150df545adfdd6348611e2bb0ce96a10be6ed4a20274f9fda90ebb |
| nces_ccd_school_directory_ga_1415.csv | 9787ea68186765dbd36a06f8545b030b48117990c26a044a0e7d178629fd6353 |
| nces_ccd_school_directory_ga_1516.csv | 4d003011a30cc7e8daf837d70d66595cd584904d8badaec0f2d0e82d1f7a754b |
| nces_ccd_school_directory_ga_1617.csv | 4ce4f9b217b56f7c882e837456144acd80d51002df7384cfc698d1b300b642f3 |
| nces_ccd_school_directory_ga_1718.csv | 504d1056137548221fc3313e8bf6b4bf8aaa5d2975f4c2ef2aeb7c4b84c73d2b |
| nces_ccd_school_directory_ga_1819.csv | 9b1e492c73ae623d10f3ef6146042b5b3f3ea53922459224d2aaeccf3b65c72f |
| nces_ccd_school_directory_ga_1920.csv | 261ab2647a357ded70096b50d3f1f9d8a02580710b42dbb66745a3acd4826e68 |
| nces_ccd_school_directory_ga_2021.csv | ce997ecdcf4647f4fe02e98a796b52638d2cb36e34a5cbe29704e3190e98e4a8 |
| nces_ccd_school_directory_ga_2122.csv | 9db1e23ad865c5b06f1db27775bdd7df842c22699e0aff2aaa00239cd5f0f111 |
| nces_ccd_school_directory_ga_2223.csv | 70589e2ceeb66f723030516badb1534f1a93cf64eaf37c9e5cd77781687e179e |
| nces_ccd_school_directory_ga_2324.csv | f13226703df5f37dfbecc5769143122dbc29374a679366da02b763d78635578c |
| nces_ccd_school_directory_ga_2425.csv | 110e5898941ee2216e042fa0b1381f6b7e7859873c9fc8df068d3b89c15c9746 |
| nces_ccd_school_directory_ga_2526.csv | 365bed313557bd61ce6ca15b2897f5a6b81980b18cafd831375bddb3a4411163 |
| nces_ccd_school_universe_ga_0304.csv | 5771b66aa5470e553b8b07931dbf0352441c7a91dbd2fd9d22c47b05ab9eea63 |
| nces_ccd_school_universe_ga_0405.csv | 1d91535e2a53db81032f13b78f46a19335836aaa831842654a0d5c6511c0aa08 |
| nces_ccd_school_universe_ga_0506.csv | 87e0946583d82b610df740303f8937bae0303d3ae0b9a2af6c21383a332ca0f0 |
| nces_ccd_school_universe_ga_0607.csv | 4f0996f7213b983c370dee7a42924d3f1e788cc012b4049c77ffa2542d71715b |
| nces_ccd_school_universe_ga_0708.csv | 0e17be8b7be3552cd92ecba7746269c2886e8aa367e7ba6521d136db2e1ce1b0 |
| nces_ccd_school_universe_ga_0809.csv | a5a6bd0bbe516cbad7deecfdd2f7df35870393d8f2a18fd15a83775bc74d0a4b |
| nces_ccd_school_universe_ga_0910.csv | 36e82c90638416c394f38f303d8f3ccbbb3eb78eb4a4d2ffc71165f70d33ce50 |
| nces_ccd_school_universe_ga_1011.csv | 97f9edda0af5a34785110cfe4eb110b7f4e345100e9e08eead23b931a7d5dbda |
| nces_ccd_school_universe_ga_1112.csv | 6a1c2c36d7f4734417086eb5d789c423976a545b0c8101f4a855bb5e1660e985 |
| nces_ccd_school_universe_ga_1213.csv | 3ac7d7b2b6f6cf7fe60ec6b8bc3399742b1761987ef16eac6159a3a413a82635 |
| nces_ccd_school_universe_ga_1314.csv | b4bafd2671237a834ca4175ecb22da7fdaeede16c374d88d66b050a2dd3b9702 |
| nces_edge_geocode_lea_ga_1516.csv | dff2d1a349f8ddbd60e889f9d1ca5b82b3029ca2be3fe286cad6cb87e87da5ec |
| nces_edge_geocode_lea_ga_1617.csv | 622cc8876302e20d9512ba6fd213abe3933a98574a14334d44c8e4e266e13a72 |
| nces_edge_geocode_lea_ga_1718.csv | 351aa73afbea4bf45509af9e2a1850f19f7f9651c5704e32c188f15d4f889871 |
| nces_edge_geocode_lea_ga_1819.csv | faed0a0ca0e98e35a319d0e7a5174f249b8e9a2ab3ad445c8fa6961293cfc505 |
| nces_edge_geocode_lea_ga_1920.csv | 64cc5edd8e3e107e9639428c2d8debc4bb8153f357a185011359f2ca9e3c324d |
| nces_edge_geocode_lea_ga_2021.csv | 365e49d1218aa692352d660252d1477376095654cfb3885d8b3b6171c3e5f9bc |
| nces_edge_geocode_lea_ga_2122.csv | 30324f7ff16f1923664d2eb706fd36e3223bf3319dae671ea06445f1946d0982 |
| nces_edge_geocode_lea_ga_2223.csv | 3447939b46e29a2d6194a49fd187835adb78204ee8d94c6288886092f8b8d9e2 |
| nces_edge_geocode_lea_ga_2324.csv | 3d1ae89d8cd5c4395421da0b6281972d16c871369408d74c285c7316c62d631b |
| nces_edge_geocode_lea_ga_2425.csv | e13da8f9f73302295122d554adc44cca8b0ced890833cca809b6dbd183c24f45 |
| nces_edge_geocode_school_ga_1516.csv | 6fa62b8a96df722502b71fe189b7493e8a0f7947e9204e0ee7af8f96fb21e874 |
| nces_edge_geocode_school_ga_1617.csv | 8d0cb6032c894a87f1da2e007489804a0090417c3adf9f0d79d6d4e1ccf6ee97 |
| nces_edge_geocode_school_ga_1718.csv | 9926829ad0763dd565edcaeaef0dd1e3418ee12daf480e37665a66e3c4dbb109 |
| nces_edge_geocode_school_ga_1819.csv | 687e81bfb047f7cce5ac5a824849c8afbd31395b30dd55b1fa0ab1cd5dd129e5 |
| nces_edge_geocode_school_ga_1920.csv | 06e729e52f111458803cf9409a9edac3f9dd0329f088a495a2103609068b6c88 |
| nces_edge_geocode_school_ga_2021.csv | 1f2c12bed1ece13fe874284e12e16679169433738fdf0ba697c4c489812d50f4 |
| nces_edge_geocode_school_ga_2122.csv | 78a1b7e16c733cd2791c83ca98355f99d6313f412925112019803294266c8c6e |
| nces_edge_geocode_school_ga_2223.csv | 1b181c4f5e095a99b6ff2228a863ecad7f215a3cd2427da925794fc1f8eb4ebf |
| nces_edge_geocode_school_ga_2324.csv | 344e29b4eb7a6f2af2aff72a5de941430249834c3caf494ccb90af2a10143784 |
| nces_edge_geocode_school_ga_2425.csv | ec4f2f1ef24566a30ec77d6e173b50d14fa4d2dab9e3840bdfbbff29d7b387ef |
| nces_edge_geoids_lea_ga_1415.csv | 1cce12c7f7f6756a7dadedccf2446b7129a6346ae872712977b52128af5cc72d |
| nces_edge_geoids_school_ga_1415.csv | cfe2a42780b1d30f88b67123910a68305603078cfb9b3ae18ff61502b30bf64c |
| urban_ccd_lea_directory_2024.json | 914ec45b972fc2e3dbfb98ac487ca2653477d8be26cd655cdc5420a5c647cd67 |
| urban_ccd_school_directory_2024.json | 0b528ed9d98122fdaf03d4d14c96bd32ba55f81f447658ff34cb3763db9408cf |

## Refreshing

```bash
uv run python -m src.etl.education.nces.download   # bump CCD_YEAR / EDGE_YEAR (and URLs) for a newer release; --zip-cache DIR reuses downloads
uv run python -m src.etl.education.build_dimensions
```

A refresh changes the checksums: re-profile the files and update this
document, or `scripts/check_bronze_freshness.py education nces ccd_directory`
fails.

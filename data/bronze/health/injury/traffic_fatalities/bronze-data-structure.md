# traffic_fatalities — Bronze Data Structure

## Overview

- Topic: traffic_fatalities
- Source: injury (NHTSA Fatality Analysis Reporting System, FARS, national CSV archives)
- Files: 25 files, `FARS{YYYY}NationalCSV.zip` for data years 2000–2024 (486 MB in total; 7.5 MB for 2000 rising to 30–35 MB from 2015), kept zipped and national as served. Each zip holds 6 (2000–2004) to 33 (2020–2024) CSV members; the topic reads only the crash file, `accident.csv` (member name and case vary, below). 2000–2023 are FARS **Final Files**; **2024 is the Annual Report File (ARF), preliminary**, to be replaced by the 2024 Final File (expected around spring 2027, inferred).
- Unreadable files: none. Two encoding quirks: `accident.csv` for 2019 and 2020 is not valid UTF-8 (23 and 34 lines with Latin-1 bytes 0x91 / 0xD1, all in other states' rows, e.g. Hawaii, California, Colorado; no Georgia row affected); 2021 and 2022 start with a UTF-8 BOM.
- Year representation: the data year is in the zip name (`FARS2024NationalCSV.zip`) and in the `YEAR` column, which is 4-digit and equal to the file year in every file (checked all 25).
- Filename-to-data year offset: same (file year = `YEAR` = crash year).
- Detail levels: crash records (one row per fatal crash, key `ST_CASE`) with `STATE` (FIPS, unpadded integer text; Georgia = 13) and `COUNTY` (3-digit county FIPS, unpadded: Fulton = `121`). No aggregate rows: state and county totals are computed. Gold: state + county.
- Percentage scale: no percentages (counts and codes only).
- Checksums generated: 2026-10-24

## Source Provenance

From `_provenance.md` (written by `src/etl/health/injury/download.py`):

- **Source URL**: https://static.nhtsa.gov/nhtsa/downloads/FARS/{YYYY}/National/FARS{YYYY}NationalCSV.zip (`{YYYY}` = data year), listed on https://www.nhtsa.gov/file-downloads?p=nhtsa/downloads/FARS/
- **Retrieved**: 2026-10-24 (UTC), all 25 files. Server Last-Modified 2026-02-04 for 2000–2020 (a re-post), 2026-06-24 for 2021, and 2026-04-01 for 2022–2024 (2024 is the ARF release); corrected 2026-10-28 from HEAD requests. The 2025 zip returned 404.
- **Method**: scripted fetch (plain GET of the static zips), saved as served. The FARS CrashAPI is not used (it blocks scripted requests).

## File Checksums

Generated: 2026-10-24

| File | SHA-256 |
|------|---------|
| FARS2000NationalCSV.zip | daf5cd5a883118c44a0b197ea706f8381c67e6286a35d644476fa428346d67f3 |
| FARS2001NationalCSV.zip | c9941820b5badf68ef70bc84e33d4ab810ac21f705b34ec599b88286d648dd61 |
| FARS2002NationalCSV.zip | 93ff09c7c36d703b39bd76c1cabe4a2b3afaa56e0d964ce4fdbb25362b388b16 |
| FARS2003NationalCSV.zip | 8938be605548310a0acc6362feb4a1d7f4a00434e2812bdeae788b9b55be8836 |
| FARS2004NationalCSV.zip | 04ac171a224b246de273f985827342ea4d3f56caffcaf66d3e0dcc0166f33b5b |
| FARS2005NationalCSV.zip | 3eba25e830d0a522faf6a334a43e9eb2c4822e8a54670d92e8fa729b5ecdfb71 |
| FARS2006NationalCSV.zip | b11b5347c3a19abbc48ae205da252c14b0e56c21360c22fbd8eeb8bc0f670be3 |
| FARS2007NationalCSV.zip | 22bdfc00dd6720b01aaa976d60ceb2372c4af62b49860bbc6fd95341585dc020 |
| FARS2008NationalCSV.zip | 4106f0cd8f5fdaf20e8063263e50b7f5f4373ede1ba3962ae22b4f92e7812fcc |
| FARS2009NationalCSV.zip | eaa349e8107f79856340c65036b3ef665f5aa01faa18b6b429a7953a245a58cf |
| FARS2010NationalCSV.zip | 4f86c198d48c4cc26e836b63fa9029b74980a5a436d85c5e26474ff51c613312 |
| FARS2011NationalCSV.zip | 7c73e6e20e1ff3f174362688a7255ead541f315066c85c0bea6d4549d5d0befb |
| FARS2012NationalCSV.zip | ff6f575de1a6157b1911188e1346f899f000860e4449b64fa3e81d44da11a702 |
| FARS2013NationalCSV.zip | 9c34182ff203b2dfc09afd1c8a54133ddac000ec16eee70cd7b810aa5e998b65 |
| FARS2014NationalCSV.zip | 9789f29ee8d23b1d3a1f474d54f76fee51a9238fd90e19c71beb82636b472380 |
| FARS2015NationalCSV.zip | 45f3aa0f03723c4d74c5f4b084530dd458c50354bcc5f9a8d165d36e24b12209 |
| FARS2016NationalCSV.zip | 44a452a25cb064bf680d4851ff3ad63d7e2d13704a58a1b287b4e02a7cebff0f |
| FARS2017NationalCSV.zip | 1a886757b7bf611c883cc9039e0f3cf1915142dcb0e31fcbaa14c96aab2385c4 |
| FARS2018NationalCSV.zip | bd0c5473e3f0eaf44c3236000225e5ca90070884684d1b69036062b2ddbdaf2e |
| FARS2019NationalCSV.zip | 0974abb92cfb04fa022631a838a3f46555025f2b011ee78ecad15bcf86c60f31 |
| FARS2020NationalCSV.zip | b2806902b3da9b45c632499f82e1c74fd108238ae7f67e108ebf40360ee4c9c3 |
| FARS2021NationalCSV.zip | 743c19a13884614430d295289e655c5ad32b0a025a11e5b2149dfb57acae389b |
| FARS2022NationalCSV.zip | 989448d7a2f3964264c96a3cdb220f6c413c782a33eb759781f520c5acb5f744 |
| FARS2023NationalCSV.zip | edde841eb493e55751961b36bac2d1ce8750f601cb8e6e183a525723bb62bab0 |
| FARS2024NationalCSV.zip | 5112727a8c0dc91ffee27ca05bddb073934f2d192ce4fae997da767dccdbe04f |

## Archive Structure

Not Excel. Zip members (read in memory, never extracted). The crash file's member path and case change across years, so the transform must find it by case-insensitive basename `accident.csv`:

| Years | accident member path | Other members |
|-------|---------------------|---------------|
| 2000–2004 | `ACCIDENT.CSV` (zip root) | MIACC, MIDRVACC, MIPER, PERSON, VEHICLE (6 members) |
| 2005 | `ACCIDENT.CSV` | + VEHNIT (7) |
| 2006–2009 | `FARS{YYYY}NationalCSV/ACCIDENT.CSV` | + vpicdecode.csv (8) |
| 2010–2011 | `FARS{YYYY}NationalCSV/ACCIDENT.CSV` | + CEVENT, DISTRACT, DRIMPAIR, FACTOR, MANEUVER, NMCRASH, NMIMPAIR, NMPRIOR, PARKWORK, SAFETYEQ, VEVENT, VIOLATN, VISION, VSOE; VEHNIT dropped (21) |
| 2012–2014 | `FARS{YYYY}NationalCSV/ACCIDENT.csv` | + DAMAGE (2012), VINDECODE (2013), PBTYPE (2014) (22–24) |
| 2015 | `FARS2015NationalCSV/accident.csv` | mixed-case names (`cevent.csv`, `Damage.csv`, …) (24) |
| 2016–2017 | `accident.CSV` (zip root) | + vpictrailerdecode; VINDECODE dropped (24) |
| 2018–2019 | `accident.csv` / `accident.CSV` (root) | + Drugs (2018), NMDistract, Race (2019) (25–27) |
| 2020–2024 | `FARS{YYYY}NationalCSV/accident.csv` | + crashrf, driverrf, personrf, pvehiclesf, vehiclesf, weather; a directory entry `FARS{YYYY}NationalCSV/` (34 entries, 33 files) |

Line endings: CRLF 2000–2020, LF 2021–2024. National `accident.csv` sizes 4.6–6.9 MB (2000–2014), 21–25 MB from 2015 (label columns added).

## Summary

FARS is the census of fatal motor-vehicle crashes on U.S. public roads: one record per crash in which someone died within 30 days. The crash file gives the county, the date and time, the number of people killed (`FATALS`) and crash circumstances. For Georgia the topic yields, per county and year, the number of fatal crashes and the number of people killed. Georgia, all 25 years (`STATE` = 13):

| Year | Fatal crashes (rows) | Deaths (sum FATALS) | Counties with a crash | Odd county codes (rows) |
|------|---------------------:|--------------------:|---------------------:|-------------------------|
| 2000 | 1,380 | 1,541 | 150 | — |
| 2001 | 1,471 | 1,647 | 148 | `0` (1) |
| 2002 | 1,362 | 1,524 | 148 | `999` (1) |
| 2003 | 1,463 | 1,603 | 155 | — |
| 2004 | 1,463 | 1,634 | 152 | `0` (1) |
| 2005 | 1,582 | 1,729 | 155 | `0` (1) |
| 2006 | 1,557 | 1,693 | 153 | `0` (1, 2 deaths) |
| 2007 | 1,492 | 1,641 | 155 | — |
| 2008 | 1,370 | 1,495 | 154 | — |
| 2009 | 1,180 | 1,292 | 148 | — |
| 2010 | 1,150 | 1,247 | 149 | — |
| 2011 | 1,119 | 1,226 | 150 | — |
| 2012 | 1,126 | 1,192 | 151 | — |
| 2013 | 1,085 | 1,180 | 147 | — |
| 2014 | 1,080 | 1,164 | 147 | — |
| 2015 | 1,329 | 1,432 | 151 | — |
| 2016 | 1,424 | 1,556 | 155 | — |
| 2017 | 1,440 | 1,540 | 146 | — |
| 2018 | 1,408 | 1,505 | 151 | — |
| 2019 | 1,378 | 1,492 | 154 | — |
| 2020 | 1,517 | 1,658 | 155 | — |
| 2021 | 1,681 | 1,809 | 151 | — |
| 2022 | 1,677 | 1,796 | 152 | — |
| 2023 | 1,486 | 1,610 | 149 | — |
| 2024 (ARF) | 1,312 | 1,403 | 151 | — |

"Counties with a crash" excludes codes 0 and 999. All 159 Georgia counties appear in at least one year; every other code is a valid Georgia county FIPS (checked against the global counties dimension). The 2024 figures match the doc (1,312 crashes, 1,403 deaths, 151 counties). The national 2023 total is 41,025 deaths, the doc's final figure. Georgia deaths range 1,164 (2014) to 1,809 (2021), wider than the doc's "about 1,500–1,800".

## Measure-Family Assessment

- **Families found**: 1
- **Verdict**: SINGLE TOPIC (`health/injury/traffic_fatalities`)

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | A fatal motor-vehicle crash and the deaths in it | count of crash rows (`ST_CASE`), sum of `FATALS` | `num_deaths` (sum of FATALS) | `health/injury/traffic_fatalities` |

Fatal crashes and deaths count the same real-world event (the fatal crash); deaths are a different statistic over the same crash records (§2a criterion 4, same-event variant), and the key-metric choice is not arbitrary: deaths is the headline public-health measure, fatal crashes the supporting count (every death belongs to exactly one crash; deaths ≥ crashes in every row). One-sentence summary: "traffic deaths by county, with the number of fatal crashes they occurred in." There is no population denominator in the bronze; a deaths-per-100,000 rate would need the platform's population data (a `rate_per_population` computed in the transform would be our calculation). Person-level splits (pedestrians, alcohol-involved drivers, person type) come from `person.csv` and other members and would be separate topics, as the doc says; `PEDS`, `DRUNK_DR`, `PERSONS` in the crash file are not deaths and do not belong in this table.

## Eras

Eras by exact `accident.csv` column set (13 sets). The columns the topic needs (`STATE`, `COUNTY`, `YEAR`, `ST_CASE`, `FATALS`) exist with the same names in every year; the changes are in circumstance columns.

| Era | Years | Columns | Change from previous era |
|-----|-------|--------:|--------------------------|
| 1 | 2000 | 51 | — (base set, below) |
| 2 | 2001–2003 | 51 | `LATITUDE`, `LONGITUD` renamed lower-case `latitude`, `longitud` |
| 3 | 2004 | 52 | + `TWAY_ID2` |
| 4 | 2005–2006 | 53 | + `VE_TOTAL` |
| 5 | 2007 | 55 | + `WEATHER1`, `WEATHER2` |
| 6 | 2008 | 55 | `latitude`, `longitud` back to upper-case |
| 7 | 2009 | 54 | + `WRK_ZONE`; − `C_M_ZONE`, `HIT_RUN` |
| 8 | 2010 | 47 | + `RELJCT1`, `RELJCT2`, `TYP_INT`; − `ALIGNMNT`, `NO_LANES`, `PAVE_TYP`, `PROFILE`, `REL_JUNC`, `SP_LIMIT`, `SUR_COND`, `TRAF_FLO`, `TRA_CONT`, `T_CONT_F` (moved to the vehicle file); column order changes (`ST_CASE` second) |
| 9 | 2011–2014 | 50 | + `PERMVIT`, `PERNOTMVIT`, `PVH_INVL` |
| 10 | 2015 | 89 | + 37 `*NAME` label columns (`STATENAME`, `MONTHNAME`, `HARM_EVNAME`, `LGT_CONDNAME`, `WEATHERNAME`, …) + `FUNC_SYS`, `RD_OWNER`, `RUR_URB` (with `NAME`s); − `ROAD_FNC` |
| 11 | 2016–2019 | 91 | + `COUNTYNAME`, `CITYNAME` |
| 12 | 2020 | 81 | − `CF1`, `CF2`, `CF3`, `WEATHER1`, `WEATHER2` and their `NAME`s |
| 13 | 2021–2024 | 80 | − `DRUNK_DR` |

Era 1 base columns (2000): STATE, COUNTY, MONTH, DAY, HOUR, MINUTE, VE_FORMS, PERSONS, PEDS, NHS, ROAD_FNC, ROUTE, SP_JUR, HARM_EV, MAN_COLL, REL_JUNC, REL_ROAD, TRAF_FLO, NO_LANES, SP_LIMIT, ALIGNMNT, PROFILE, PAVE_TYP, SUR_COND, TRA_CONT, T_CONT_F, HIT_RUN, LGT_COND, WEATHER, C_M_ZONE, NOT_HOUR, NOT_MIN, ARR_HOUR, ARR_MIN, HOSP_HR, HOSP_MN, SCH_BUS, CF1, CF2, CF3, FATALS, DAY_WEEK, DRUNK_DR, ST_CASE, CITY, MILEPT, YEAR, TWAY_ID, RAIL, LATITUDE, LONGITUD.

Era 13 columns (2021–2024): STATE, STATENAME, ST_CASE, PEDS, PERNOTMVIT, VE_TOTAL, VE_FORMS, PVH_INVL, PERSONS, PERMVIT, COUNTY, COUNTYNAME, CITY, CITYNAME, MONTH, MONTHNAME, DAY, DAYNAME, DAY_WEEK, DAY_WEEKNAME, YEAR, HOUR, HOURNAME, MINUTE, MINUTENAME, TWAY_ID, TWAY_ID2, ROUTE, ROUTENAME, RUR_URB, RUR_URBNAME, FUNC_SYS, FUNC_SYSNAME, RD_OWNER, RD_OWNERNAME, NHS, NHSNAME, SP_JUR, SP_JURNAME, MILEPT, MILEPTNAME, LATITUDE, LATITUDENAME, LONGITUD, LONGITUDNAME, HARM_EV, HARM_EVNAME, MAN_COLL, MAN_COLLNAME, RELJCT1, RELJCT1NAME, RELJCT2, RELJCT2NAME, TYP_INT, TYP_INTNAME, REL_ROAD, REL_ROADNAME, WRK_ZONE, WRK_ZONENAME, LGT_COND, LGT_CONDNAME, WEATHER, WEATHERNAME, SCH_BUS, SCH_BUSNAME, RAIL, RAILNAME, NOT_HOUR, NOT_HOURNAME, NOT_MIN, NOT_MINNAME, ARR_HOUR, ARR_HOURNAME, ARR_MIN, ARR_MINNAME, HOSP_HR, HOSP_HRNAME, HOSP_MN, HOSP_MNNAME, FATALS.

Columns the topic uses (all eras):

| Column | Description |
|--------|-------------|
| STATE | State FIPS, unpadded integer text (Georgia `13`) |
| ST_CASE | Crash case number, unique within a year (state FIPS × 10,000 + sequence: `131101`); no duplicates in any Georgia year |
| COUNTY | County FIPS within the state, 3-digit code written unpadded (`1`, `15`, `121`); `0` and `999` seen (below) |
| COUNTYNAME (2016+) | Label "NAME (code)", e.g. `FULTON (121)`; label only |
| YEAR | 4-digit crash year, equals the file year |
| MONTH | 1–12 (the doc's annual grain does not need it) |
| FATALS | Number of people killed in the crash (1–7 in Georgia) |
| PERSONS, PEDS, PERMVIT, PERNOTMVIT, VE_TOTAL, VE_FORMS, PVH_INVL | Persons / pedestrians / vehicles involved (not deaths) |
| DRUNK_DR (to 2020) | Number of drinking drivers (dropped from the crash file in 2021) |
| LATITUDE / LONGITUD | Crash location (decimal degrees, except 2000: below) |
| RUR_URB (2015+), ROAD_FNC (to 2014) / FUNC_SYS (2015+) | Rural/urban and road function class codes |

### Representative era samples (Georgia rows)

#### Sample Data

Era 4 (2005):

```
STATE  ST_CASE  COUNTY  YEAR  MONTH  FATALS  PERSONS  PEDS  VE_TOTAL  DRUNK_DR  latitude     longitud
13     131212   135     2005  10     1       2        0     2         0         33.95174167  -84.09223611
13     130852   211     2005  8      1       4        0     3         1         33.55540833  -83.44417778
13     131033   161     2005  9      2       7        0     2         0         31.88938056  -82.51557500
13     130467   153     2005  3      1       2        0     1         0         null         null
```

Era 9 (2012):

```
STATE  ST_CASE  COUNTY  YEAR  MONTH  FATALS  PERSONS  PEDS  VE_TOTAL  DRUNK_DR  LATITUDE     LONGITUD
13     130865   67      2012  10     1       1        1     1         0         34.02915833  -84.52790278
13     130608   121     2012  7      1       2        0     2         0         33.579675    -84.49561389
13     130332   165     2012  4      2       2        0     1         0         32.81655833  -81.87724167
```

Era 13 (2024, ARF):

```
STATE  STATENAME  ST_CASE  COUNTY  COUNTYNAME    CITY  CITYNAME      MONTH  YEAR  FATALS  PEDS  PERSONS  VE_TOTAL  RUR_URBNAME  LATITUDE     LONGITUD
13     Georgia    131101   15      BARTOW (15)   980   CARTERSVILLE  2      2024  1       0     3        2         Urban        34.15105833  -84.793583330
13     Georgia    131016   81      CRISP (81)    9898  Not Reported  10     2024  1       1     1        1         Urban        32.00549167  -83.739808330
13     Georgia    130136   291     UNION (291)   9898  Not Reported  2      2024  1       0     1        1         Rural        34.88935000  -84.087211110
```

#### Statistics

| Stat | 2005 COUNTY | 2005 FATALS | 2012 FATALS | 2024 COUNTY | 2024 FATALS | 2024 PERSONS | 2024 PEDS |
|------|------:|------:|------:|------:|------:|------:|------:|
| count | 1,582 | 1,582 | 1,126 | 1,312 | 1,312 | 1,312 | 1,312 |
| mean | 142.2 | 1.093 | 1.059 | 139.0 | 1.069 | 2.12 | 0.26 |
| min | 0 | 1 | 1 | 1 | 1 | 0 | 0 |
| max | 321 | 5 | 3 | 321 | 5 | 12 | 4 |

FATALS distribution (Georgia crashes): 1 death in 89–94% of crashes every year; the maximum is 7 (2007, 2019). Example 2024: 1 → 1,238; 2 → 62; 3 → 9; 4 → 1; 5 → 2.

#### Null Counts

`STATE`, `ST_CASE`, `COUNTY`, `YEAR`, `FATALS` are never empty in any Georgia row (all 25 years). Coordinates are empty for 68–337 Georgia crashes a year in 2001–2009 (lower-case `latitude`/`longitud` era and 2008–2009); from 2010 unknown coordinates are sentinel values instead (below).

#### Categorical Columns

Every column is a numeric code; label columns exist only from 2015. The ones relevant to the topic:

| Column | Distinct Values |
|--------|----------------|
| STATE (Georgia filter) | `13` |
| STATENAME (2015+) | Georgia |
| COUNTY (Georgia, all years) | 159 valid county codes (1–321, odd), plus `0` (2001, 2004, 2005, 2006: 1 row each) and `999` (2002: 1 row) |
| COUNTYNAME (2016+) | "NAME (code)", 151 values in 2024 (one per county with a crash) |
| RUR_URBNAME (2024 GA) | Urban 857; Rural 454; Trafficway Not in State Inventory 1 |
| FUNC_SYSNAME (2024 GA) | Minor Arterial 374; Other Principal Arterial 363; Major Collector 193; Interstate 189; Local 137; Minor Collector 41; Other Freeways and Expressways 13; Trafficway Not in State Inventory 1; Not Reported 1 |

#### Suppression Markers

None: FARS publishes every crash, no suppression. Unknowns are coded values:

| Column | Coded unknowns (Georgia) |
|--------|-------------------|
| COUNTY | `999` unknown (2002, 1 crash); `0` (4 crashes in 2001–2006; not a county; the FARS manual's meaning not checked here, treat as unknown county) |
| LATITUDE / LONGITUD | `99.9999` / `999.9999` not reported (2010–2019: 2–117 rows a year), `77.7777` not reported (2023: 1), `88888888` (2000) |
| HOUR | `99` unknown (1–15 a year) |
| CITY / CITYNAME | `9898` / "Not Reported"; `0` not in a city |

## ETL Considerations

- **Find the crash file by case-insensitive basename** `accident.csv`: its path (root or `FARS{YYYY}NationalCSV/`) and case (`ACCIDENT.CSV`, `ACCIDENT.csv`, `accident.CSV`, `accident.csv`) vary; the 2020–2024 zips also hold a directory entry.
- **Encoding**: decode 2019 and 2020 as cp1252/Latin-1 (or read bytes and filter Georgia lines before decoding); 2021–2022 start with a UTF-8 BOM (polars `read_csv` strips it; a raw `csv` reader would name the first column `﻿STATE`). Read every column as string first.
- **Filter `STATE == 13`** on the national file (a query, not a change; bronze stays national).
- **County FIPS**: `'13' + COUNTY.zfill(3)`. Codes `0` and `999` (5 crashes, 6 deaths over 2001–2006) are not counties: count them in the state total, not in any county row (record on the manifest).
- **Zero-crash counties**: a county with no fatal crash in a year has no row. 4–13 counties a year have none. Emitting explicit zeros for all 159 counties is a real zero (FARS is a census of fatal crashes), so `zero_is_real` stays true; decide whether to emit zero rows (recommended: yes, so county trends do not show gaps).
- **ARF flag**: the latest year (2024) is preliminary. Carry a categorical such as `file_status` (`final` / `annual_report_file`) or name it in `limitations` and `year_meaning`-style prose, and re-pull with `--force` when the 2024 Final File lands (the zip name does not change; the checksum will).
- **Final files are revised**: NHTSA re-posted 2000–2020 on 2026-02-04, 2022–2024 on 2026-04-01 and 2021 on 2026-06-24; future re-posts may shift counts slightly (2023 national moved from 40,901 to 41,025 at finalization).
- **Do not count persons from `PERSONS`/`PEDS`**: deaths are `FATALS` (sum). A cross-check against `person.csv` (`INJ_SEV` = 4, fatal) is possible but not needed.
- **2000 coordinates** are integers with implied decimals (`33295570` = 33.295570), unlike every later year; not needed for county aggregation.
- Doc correction: Georgia deaths ran 1,164–1,809 a year over 2000–2024 (doc: "about 1,500–1,800").

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| YEAR | fact_key | year | Crash year (= file year) |
| STATE | not_in_gold | — | Filter `13`; state rows have NULL `county_fips` |
| COUNTY | fact_key | county_fips | `'13' + zfill(3)`; `0`/`999` go to the state total only |
| ST_CASE | fact_metric (aggregated) | num_fatal_crashes | Count of crash rows; same-event variant, `count` |
| FATALS | fact_metric (aggregated) | num_deaths | Key metric, sum, `count` |
| (computed) | fact_categorical (optional) | file_status | `final` 2000–2023, `annual_report_file` 2024 |
| COUNTYNAME, STATENAME, CITYNAME, all `*NAME` | not_in_gold | — | Labels; county name is a counties-dimension attribute |
| MONTH, DAY, HOUR, MINUTE, DAY_WEEK | not_in_gold | — | Annual grain |
| PERSONS, PEDS, PERMVIT, PERNOTMVIT, VE_TOTAL, VE_FORMS, PVH_INVL, DRUNK_DR | not_in_gold | — | Not deaths; person-level topics would be separate |
| LATITUDE/LONGITUD, CITY, ROUTE, TWAY_ID(2), MILEPT, RUR_URB, FUNC_SYS/ROAD_FNC, RD_OWNER, NHS, SP_JUR, HARM_EV, MAN_COLL, REL_*, RELJCT*, TYP_INT, WRK_ZONE, LGT_COND, WEATHER*, SCH_BUS, RAIL, NOT_*, ARR_*, HOSP_*, CF1–3, and the era-1–7 road columns | not_in_gold | — | Crash circumstances, not used at county × year grain |

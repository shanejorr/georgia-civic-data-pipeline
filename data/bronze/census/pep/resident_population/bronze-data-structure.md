# resident_population — Bronze Data Structure

## Overview

- Topic: resident_population
- Source: pep (U.S. Census Bureau, Population Estimates Program)
- Files: 3 data files (CSV) spanning July 1, 2000 to July 1, 2025, plus 3 file-layout PDFs
- Unreadable files: none
- Year representation: wide columns, one per estimate date: `POPESTIMATE{YYYY}` is the July 1, YYYY estimate. Each file also carries April 1 columns (`ESTIMATESBASE{YYYY}`, `CENSUS{YYYY}POP`) and the 2000s file a second July 1, 2010 column (`POPESTIMATE2010`), none of which are served.
- Filename-to-data year offset: no year in the data rows; the filename names the series (`sub-est00int` = 2000-2010 intercensal, `sub-est2020int` = 2010-2020 intercensal, `sub-est2025_13` = Vintage 2025)
- Detail levels: state (SUMLEV 040), county (050), incorporated place (162). Also present and not served: place-in-county parts (157), consolidated cities (170) and their balances (172).
- Percentage scale: no percentages; every value is a whole-person count
- Checksums generated: 2026-11-13

## Source Provenance

Copied from `_provenance.md` (written by `src/etl/census/pep/resident_population/download.py`).

- **Source URL**:
  - `https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/cities/totals/sub-est2025_13.csv`
  - `https://www2.census.gov/programs-surveys/popest/datasets/2010-2020/intercensal/cities/sub-est2020int.csv`
  - `https://www2.census.gov/programs-surveys/popest/datasets/2000-2010/intercensal/cities/sub-est00int.csv`
  - Layouts: `SUB-EST2025.pdf`, `sub-est2020int.pdf`, `sub-est00int.pdf` under `technical-documentation/file-layouts/`.
- **Retrieved**: 2026-11-13
- **Method**: scripted fetch (keyless file pulls; files kept verbatim under the publisher's names)

## Summary

The Census Bureau's July 1 resident population estimates for Georgia, its 159
counties and its incorporated cities and towns. One number per geography and
date: the estimated number of people living there. The three files are three
estimate series. The two intercensal series (2000s, 2010s) are final; Vintage
2025 is postcensal and is restated every spring.

## Measure-Family Assessment

- **Families found**: 1
- **Verdict**: SINGLE TOPIC

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | Residents on July 1 of a year | `POPESTIMATE{YYYY}` | `population` (count) | `resident_population` |

The April 1 columns (`ESTIMATESBASE*`, `CENSUS*POP`) measure the same thing on
a different date and are not served (the topic is July 1 only). The sibling
topic `census/pep/resident_population_by_age_sex_race` serves the same July 1
population for the state and counties by age, sex and race; its `all` rows
equal this topic's state and county rows exactly (checked below).

## Detail Levels

Georgia rows by summary level (`SUMLEV`):

| SUMLEV | Meaning | 2000s file | 2010s file | V2025 file | Served |
|--------|---------|-----------:|-----------:|-----------:|--------|
| 040 | State | 1 | 1 | 1 | yes (state level) |
| 050 | County | 159 | 159 | 159 | yes (county level) |
| 162 | Incorporated place | 535 | 538 | 538 | yes (place level) |
| 157 | Part of a place in one county (PLACE ≠ 99990: 592 / 596 / 598 parts of 535 / 538 / 538 places), plus each county's unincorporated remainder (PLACE `99990`, "Balance of X County": 152 / 151 / 151) | 744 | 747 | 749 | no; the place parts feed the place-county bridge table, the county balances are dropped |
| 170 | Consolidated city | 0 | 2 | 2 | no |
| 172 | Place within a consolidated city (incl. the balance) | 0 | 6 | 6 | no |

Identifiers are zero-padded strings: `STATE` (2), `COUNTY` (3), `PLACE` (5),
`COUSUB` (5), `CONCIT` (5). The gold `county_fips` is `STATE + COUNTY` and
`place_fips` is `STATE + PLACE` (7 digits, e.g. `1304000` Atlanta).
`COUSUB` is always `00000` on Georgia rows (Georgia has no functioning minor
civil divisions in these files).

## Eras

Each file is its own era (column sets differ).

### Era 1: Vintage 2025 (`sub-est2025_13.csv`), July 1, 2020 to July 1, 2025

| Column | Description |
|--------|-------------|
| SUMLEV | Geographic summary level (040, 050, 157, 162, 170, 172) |
| STATE | State FIPS (`13` on every row; Georgia-only file) |
| COUNTY | County FIPS (3 digits; `000` on state, 162, 170 and 172 rows) |
| PLACE | Place FIPS (5 digits; `00000` on state, county and 170 rows) |
| COUSUB | County subdivision (always `00000` in Georgia) |
| CONCIT | Consolidated city code (`03436` Athens-Clarke, `04200` Augusta-Richmond on 170/172 rows, else `00000`) |
| PRIMGEO_FLAG | `1` on 157 rows (a place part), else `0` |
| FUNCSTAT | Functional status: `A` active government; `F` fictitious entity (the two consolidated-city balances as places); `C` (8 counties) consolidated with a city; `S` statistical (some 157 parts) |
| NAME | Area name with the Census legal suffix ("Atlanta city", "Lake Park town", "Fulton County") |
| STNAME | State name |
| ESTIMATESBASE2020 | April 1, 2020 estimates base (not served) |
| POPESTIMATE2020 … POPESTIMATE2025 | July 1 estimates (served) |

### Era 2: 2010s intercensal (`sub-est2020int.csv`), July 1, 2010 to July 1, 2019

Same columns as Era 1 (with `CONCIT`, `PRIMGEO_FLAG`, `FUNCSTAT`), years
`ESTIMATESBASE2010`, `POPESTIMATE2010` … `POPESTIMATE2019`, and
`CENSUS2020POP` (April 1, 2020 census count, not served). National file;
Georgia is `STATE == '13'`.

### Era 3: 2000s intercensal (`sub-est00int.csv`), July 1, 2000 to July 1, 2009

| Column | Description |
|--------|-------------|
| SUMLEV, STATE, COUNTY, PLACE, COUSUB, NAME, STNAME | as above |
| ESTIMATESBASE2000 | April 1, 2000 estimates base (not served) |
| POPESTIMATE2000 … POPESTIMATE2009 | July 1 estimates (served) |
| CENSUS2010POP | April 1, 2010 census count (not served) |
| POPESTIMATE2010 | July 1, 2010 estimate in this series (not served: 2010 comes from the 2010s series) |

No `CONCIT`, `PRIMGEO_FLAG` or `FUNCSTAT`, and no 170/172 rows. National
file; Georgia is `STATE == '13'`.

## Data Profile

## File Checksums

Generated: 2026-11-13

| File | SHA-256 |
|------|---------|
| SUB-EST2025.pdf | f1d57a5742df4b8c48acba69458c46ff72340c6504f8ba519ec3d0f50cdebbf9 |
| sub-est00int.csv | 401fe5599b9dbbba53baefad5b2e9736b87026e1756d40db72d747107e3fda6c |
| sub-est00int.pdf | f1393803c08735812ba3a6d4047e6bede9c1f3ae8f4230817b122fcc649e010f |
| sub-est2020int.csv | b2c63bc23d9a2de337b8c197d569b506fef10b372c8f6c46f7c23cba8284c09e |
| sub-est2020int.pdf | 2f88ef3f445ddb0815b72853184c2c60b70c5983aa648120d0585b269048157c |
| sub-est2025_13.csv | 55b20f811cc023177d556a6058029e516e9c5b79cd9ac39343fd29c6ac168972 |

#### `sub-est2025_13.csv`: sample (5 Georgia rows, selected columns)

| SUMLEV | COUNTY | PLACE | CONCIT | PRIMGEO_FLAG | FUNCSTAT | NAME               | ESTIMATESBASE2020 | POPESTIMATE2020 | POPESTIMATE2025 |
|--------|--------|-------|--------|--------------|----------|--------------------|-------------------|-----------------|-----------------|
| 157    | 217    | 58744 | 00000  | 1            | A        | Oxford city        | 2296              | 2292            | 2291            |
| 157    | 321    | 80676 | 00000  | 1            | A        | Warwick city       | 504               | 502             | 481             |
| 162    | 000    | 22024 | 00000  | 0            | A        | Dearing town       | 532               | 531             | 534             |
| 157    | 179    | 80256 | 00000  | 1            | A        | Walthourville city | 3678              | 3661            | 4003            |
| 162    | 000    | 43892 | 00000  | 0            | A        | Kite city          | 160               | 160             | 156             |

#### `sub-est2025_13.csv`: describe (Georgia rows; strings cast to numbers where numeric)

| statistic  | SUMLEV     | COUNTY     | PLACE        | CONCIT    | PRIMGEO_FLAG | FUNCSTAT | NAME           | ESTIMATESBASE2020 | POPESTIMATE2020 | POPESTIMATE2025 |
|------------|------------|------------|--------------|-----------|--------------|----------|----------------|-------------------|-----------------|-----------------|
| count      | 1455.0     | 1455.0     | 1455.0       | 1455.0    | 1455.0       | 1455     | 1455           | 1455.0            | 1455.0          | 1455.0          |
| null_count | 0.0        | 0.0        | 0.0          | 0.0       | 0.0          | 0        | 0              | 0.0               | 0.0             | 0.0             |
| mean       | 147.155326 | 98.938832  | 43951.843299 | 20.99244  | 0.514777     | null     | null           | 25915.642612      | 25959.817182    | 27315.964261    |
| std        | 34.275794  | 105.186327 | 32263.98782  | 283.84178 | 0.499953     | null     | null           | 287628.136965     | 288125.919732   | 303247.815186   |
| min        | 40.0       | 0.0        | 0.0          | 0.0       | 0.0          | A        | Abbeville city | 0.0               | 0.0             | 0.0             |
| 25%        | 157.0      | 0.0        | 13492.0      | 0.0       | 0.0          | null     | null           | 532.0             | 533.0           | 553.0           |
| 50%        | 157.0      | 67.0       | 43640.0      | 0.0       | 1.0          | null     | null           | 2708.0            | 2736.0          | 2866.0          |
| 75%        | 162.0      | 183.0      | 70428.0      | 0.0       | 1.0          | null     | null           | 14030.0           | 14009.0         | 14610.0         |
| max        | 172.0      | 321.0      | 99990.0      | 4200.0    | 1.0          | S        | Zebulon city   | 1.0713861e7       | 1.0732595e7     | 1.1302748e7     |

#### `sub-est2025_13.csv`: null counts (Georgia rows: 1,455)

| SUMLEV | COUNTY | PLACE | CONCIT | PRIMGEO_FLAG | FUNCSTAT | NAME | ESTIMATESBASE2020 | POPESTIMATE2020 | POPESTIMATE2025 |
|--------|--------|-------|--------|--------------|----------|------|-------------------|-----------------|-----------------|
| 0      | 0      | 0     | 0      | 0            | 0        | 0    | 0                 | 0               | 0               |

#### `sub-est2020int.csv`: sample (5 Georgia rows, selected columns)

| SUMLEV | COUNTY | PLACE | CONCIT | PRIMGEO_FLAG | FUNCSTAT | NAME         | ESTIMATESBASE2010 | POPESTIMATE2010 | POPESTIMATE2019 | CENSUS2020POP |
|--------|--------|-------|--------|--------------|----------|--------------|-------------------|-----------------|-----------------|---------------|
| 157    | 195    | 17552 | 00000  | 1            | A        | Colbert city | 561               | 562             | 623             | 631           |
| 157    | 321    | 80676 | 00000  | 1            | A        | Warwick city | 417               | 420             | 497             | 504           |
| 162    | 000    | 22024 | 00000  | 0            | A        | Dearing town | 549               | 548             | 533             | 531           |
| 157    | 151    | 36276 | 00000  | 1            | A        | Hampton city | 6960              | 7006            | 8255            | 8363          |
| 162    | 000    | 43892 | 00000  | 0            | A        | Kite city    | 241               | 239             | 167             | 161           |

#### `sub-est2020int.csv`: describe (Georgia rows; strings cast to numbers where numeric)

| statistic  | SUMLEV     | COUNTY    | PLACE        | CONCIT     | PRIMGEO_FLAG | FUNCSTAT | NAME           | ESTIMATESBASE2010 | POPESTIMATE2010 | POPESTIMATE2019 | CENSUS2020POP |
|------------|------------|-----------|--------------|------------|--------------|----------|----------------|-------------------|-----------------|-----------------|---------------|
| count      | 1453.0     | 1453.0    | 1453.0       | 1453.0     | 1453.0       | 1453     | 1453           | 1453.0            | 1453.0          | 1453.0          | 1453.0        |
| null_count | 0.0        | 0.0       | 0.0          | 0.0        | 0.0          | 0        | 0              | 0.0               | 0.0             | 0.0             | 0.0           |
| mean       | 147.141776 | 98.999312 | 44023.270475 | 21.021335  | 0.514109     | null     | null           | 23389.77426       | 23450.736407    | 25684.942877    | 25850.713008  |
| std        | 34.297443  | 105.31847 | 32306.128539 | 284.036126 | 0.499973     | null     | null           | 260022.748524     | 260675.513302   | 286097.93189    | 287937.798971 |
| min        | 40.0       | 0.0       | 0.0          | 0.0        | 0.0          | A        | Abbeville city | 0.0               | 0.0             | 0.0             | 0.0           |
| 25%        | 157.0      | 0.0       | 13352.0      | 0.0        | 0.0          | null     | null           | 549.0             | 545.0           | 529.0           | 527.0         |
| 50%        | 157.0      | 67.0      | 43668.0      | 0.0        | 1.0          | null     | null           | 2597.0            | 2582.0          | 2620.0          | 2666.0        |
| 75%        | 162.0      | 185.0     | 70932.0      | 0.0        | 1.0          | null     | null           | 12375.0           | 12409.0         | 13098.0         | 13408.0       |
| max        | 172.0      | 321.0     | 99990.0      | 4200.0     | 1.0          | S        | Zebulon city   | 9.688737e6        | 9.712616e6      | 1.0643103e7     | 1.0711972e7   |

#### `sub-est2020int.csv`: null counts (Georgia rows: 1,453)

| SUMLEV | COUNTY | PLACE | CONCIT | PRIMGEO_FLAG | FUNCSTAT | NAME | ESTIMATESBASE2010 | POPESTIMATE2010 | POPESTIMATE2019 | CENSUS2020POP |
|--------|--------|-------|--------|--------------|----------|------|-------------------|-----------------|-----------------|---------------|
| 0      | 0      | 0     | 0      | 0            | 0        | 0    | 0                 | 0               | 0               | 0             |

#### `sub-est00int.csv`: sample (5 Georgia rows, selected columns)

| SUMLEV | COUNTY | PLACE | COUSUB | NAME                   | ESTIMATESBASE2000 | POPESTIMATE2000 | POPESTIMATE2009 | CENSUS2010POP | POPESTIMATE2010 |
|--------|--------|-------|--------|------------------------|-------------------|-----------------|-----------------|---------------|-----------------|
| 157    | 219    | 08200 | 00000  | Bishop town            | 171               | 172             | 220             | 224           | 225             |
| 157    | 183    | 47784 | 00000  | Ludowici city          | 1439              | 1445            | 1642            | 1703          | 1723            |
| 162    | 000    | 21940 | 00000  | Dawsonville city       | 869               | 916             | 2496            | 2536          | 2537            |
| 157    | 183    | 99990 | 00000  | Balance of Long County | 8834              | 8925            | 12145           | 12761         | 12921           |
| 162    | 000    | 43640 | 00000  | Kingsland city         | 11364             | 11480           | 15605           | 15946         | 16006           |

#### `sub-est00int.csv`: describe (Georgia rows; strings cast to numbers where numeric)

| statistic  | SUMLEV    | COUNTY     | PLACE        | COUSUB | NAME           | ESTIMATESBASE2000 | POPESTIMATE2000 | POPESTIMATE2009 | CENSUS2010POP | POPESTIMATE2010 |
|------------|-----------|------------|--------------|--------|----------------|-------------------|-----------------|-----------------|---------------|-----------------|
| count      | 1439.0    | 1439.0     | 1439.0       | 1439.0 | 1439           | 1439.0            | 1439.0          | 1439.0          | 1439.0        | 1439.0          |
| null_count | 0.0       | 0.0        | 0.0          | 0.0    | 0              | 0.0               | 0.0             | 0.0             | 0.0           | 0.0             |
| mean       | 146.95483 | 99.799166  | 44132.639333 | 0.0    | null           | 19469.907575      | 19561.461432    | 22755.451008    | 22914.027797  | 22973.564976    |
| std        | 34.405866 | 105.608078 | 32289.18209  | 0.0    | null           | 221135.364537     | 222228.090073   | 259543.491725   | 261370.08942  | 262057.558517   |
| min        | 40.0      | 0.0        | 0.0          | 0.0    | Abbeville city | 0.0               | 0.0             | 0.0             | 0.0           | 0.0             |
| 25%        | 157.0     | 0.0        | 13688.0      | 0.0    | null           | 505.0             | 504.0           | 541.0           | 534.0         | 534.0           |
| 50%        | 157.0     | 67.0       | 43668.0      | 0.0    | null           | 2093.0            | 2093.0          | 2540.0          | 2536.0        | 2537.0          |
| 75%        | 162.0     | 185.0      | 70428.0      | 0.0    | null           | 10273.0           | 10312.0         | 11603.0         | 11544.0       | 11578.0         |
| max        | 162.0     | 321.0      | 99990.0      | 0.0    | Zebulon city   | 8.186653e6        | 8.227303e6      | 9.620846e6      | 9.687653e6    | 9.712587e6      |

#### `sub-est00int.csv`: null counts (Georgia rows: 1,439)

| SUMLEV | COUNTY | PLACE | COUSUB | NAME | ESTIMATESBASE2000 | POPESTIMATE2000 | POPESTIMATE2009 | CENSUS2010POP | POPESTIMATE2010 |
|--------|--------|-------|--------|------|-------------------|-----------------|-----------------|---------------|-----------------|
| 0      | 0      | 0     | 0      | 0    | 0                 | 0               | 0               | 0             | 0               |

## Categorical Columns

Georgia rows, all three files unless noted.

| Column | Distinct values (counts are V2025 Georgia rows) |
|--------|----------------|
| SUMLEV | `040` (1), `050` (159), `157` (749), `162` (538), `170` (2), `172` (6) |
| FUNCSTAT (2010s, V2025) | 162 rows: `A` (536), `F` (2: the Athens-Clarke and Augusta-Richmond balances). 050 rows: `A` (151), `C` (8). 157 rows: `A` (596), `F` (80), `S` (73) |
| CONCIT (2010s, V2025) | `00000` (all rows but 170/172), `03436` Athens-Clarke (1 + 3), `04200` Augusta-Richmond (1 + 3) |
| PRIMGEO_FLAG (2010s, V2025) | `1` on every 157 row, `0` elsewhere |
| COUSUB | `00000` on every Georgia row |

`NAME` on 162 rows ends in the legal suffix: "city" (most), "town",
"consolidated government" (Echols County), "unified government"
(Cusseta-Chattahoochee County, Georgetown-Quitman County), "unified government
(balance)" / "consolidated government (balance)" (Athens-Clarke,
Augusta-Richmond), or none ("Macon-Bibb County").

## Suppression Markers

None. Every served `POPESTIMATE*` cell on Georgia 040/050/162/157 rows is a
non-negative integer in all three files: no nulls, no non-numeric markers, no
zeros on 162 rows (smallest place: 6 people, 2010s file). Seven 157 rows have
0 people in V2025 (a sliver of a city in a second county).

## Consistency Checks (run 2026-11-13)

- **State = sum of counties**, every year, all three files (exact).
- **Counties = the characteristics files.** Each 050 row's `POPESTIMATE{YYYY}`
  equals the matching county's all-ages total in the sibling topic's
  characteristics file (`co-est00int-alldata-13.csv`,
  `cc-est2020int-alldata-13.csv`, `cc-est2025-alldata-13.csv`): 1,590 +
  1,590 + 954 county-years, 0 differences.
- **Place = sum of its 157 parts** (PLACE ≠ 99990), every year, every file
  (exact). Every 162 row has at least one 157 part; no part exceeds its
  county. 55 places (V2025) lie in more than one county.
- **Balances.** The 162 rows `03440` (Athens-Clarke balance) and `04204`
  (Augusta-Richmond balance) equal their 172 balance rows. The 170 rows equal
  Clarke and Richmond counties.

## Place Changes Across the Files

Places are keyed by `PLACE`. The set changes between series:

- **In the 2000s file only (dissolved or merged by 2020):** Helena city
  (`37816`) and McRae city (`49084`), which merged as McRae-Helena city
  (`49100`); Macon city (`49000`), consolidated with Bibb County as
  Macon-Bibb County (`49008`); Payne city (`59584`), which dissolved into
  Macon-Bibb; Riverside town (`65604`).
- **New in the 2010s file:** Brookhaven (`10944`), Echols County
  consolidated government (`26156`), Macon-Bibb County (`49008`), McRae-Helena
  (`49100`), Peachtree Corners (`59735`), South Fulton (`72122`), Stonecrest
  (`73784`), Tucker (`77652`).
- **In the 2010s file, not V2025:** Ranger town (`63560`), Sunny Side city
  (`74572`).
- **New in V2025:** Mableton city (`48288`), Mulberry city (`53706`).
- **Name change, same code:** Rincon town (2000s) → Rincon city (2010s on).

## Boundaries: Each Series Uses Its Own End-Date Boundaries

Each series estimates every year on the city boundaries in force near its
end (2000s: 2010 boundaries; 2010s: 2020; V2025: January 1, 2025). Within a
series, annexations do not appear as growth, and a city that incorporated
part way through has values for every year of the series, back to its start
(the area that became the city). Between series the boundaries change, so a
city that annexed or lost land steps at 2010 or 2020:

| Comparison (same date, two series) | Counties off >5% | Places off >5% | Places off >10% | Largest place step |
|---|---:|---:|---:|---|
| July 1, 2010: 2000s file vs 2010s file | 1 of 159 | 64 of 530 | 31 | Morgan city 240 → 1,858; Chamblee city 9,907 → 27,000 |
| April 1, 2020: 2010s census column vs V2025 base | 1 of 159 | 26 of 536 | 14 | Alamo town 773 → 3,152; Chester town 527 → 1,462 |

Counties keep their boundaries; their small differences are the two series'
own revisions of the same date.

## ETL Considerations

- **Read `STATE`, `COUNTY`, `PLACE` as strings** (`infer_schema_length=0`):
  they are zero-padded. Read the files as Latin-1 / `utf8-lossy`.
- **Filter Georgia** (`STATE == '13'`) in the two national files.
- **Keep SUMLEV 040, 050 and 162 only.** 157 parts, 170 consolidated
  cities and 172 balances would double-count. In 157, PLACE `99990` is a
  county's unincorporated remainder, not a place.
- **One series per July 1.** 2000-2009 from `sub-est00int.csv`, 2010-2019
  from `sub-est2020int.csv`, 2020-2025 from `sub-est2025_13.csv`. Drop the
  April 1 columns and the 2000s file's `POPESTIMATE2010`.
- **Consolidated balances are the city.** The 162 rows for Athens-Clarke and
  Augusta-Richmond are already the balances (they exclude Winterville, part of
  Bogart, Blythe and Hephzibah, which have their own 162 rows). The county
  rows are the whole consolidated government.
- **Places that change code** (Macon city → Macon-Bibb County; Helena and
  McRae → McRae-Helena) are separate places; the dimension links them with
  `successor_place_fips`.
- **Boundary steps at 2010 and 2020** (table above) must be stated in the
  contract: a city's change across 2009-2010 or 2019-2020 can be a boundary
  change, not growth.
- **Pre-incorporation years.** A city that incorporated during a series has
  values for that series' earlier years. These are published figures for
  the area, served as published and stated in the contract.

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| SUMLEV | not_in_gold | — | selects the detail level (040 state, 050 county, 162 place); 157/170/172 dropped |
| STATE | not_in_gold | — | always `13`; prefixes county_fips and place_fips |
| COUNTY | fact_key | county_fips | `13` + COUNTY on county rows; NULL elsewhere |
| PLACE | fact_key | place_fips | `13` + PLACE on place rows; NULL elsewhere. FK to the places dimension |
| COUSUB, CONCIT, PRIMGEO_FLAG | not_in_gold | — | constant or used only to identify dropped levels |
| FUNCSTAT | not_in_gold | — | used in this analysis only (balance rows are `F`); the places dimension takes the place type from NAME |
| NAME | dimension_attribute | — | place_name / place_type in the places dimension; county names are in the counties dimension |
| STNAME | not_in_gold | — | constant |
| POPESTIMATE{YYYY} | fact_metric | population | unpivoted to one row per year; `unit: count`, key metric |
| ESTIMATESBASE*, CENSUS*POP, 2000s POPESTIMATE2010 | not_in_gold | — | April 1 values and the superseded July 1, 2010 value |

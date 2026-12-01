# zcta — Bronze Data Structure

> **Reference source, not a fact topic.** This bronze holds the 2020 ZIP Code
> Tabulation Areas (ZCTAs) and their 2020 Census populations, so the health
> topics that carry only a ZIP code can place their records in Georgia
> counties: `health/hrsa/health_center_patients` (UDS patients per awardee x
> patient ZIP), `health/cms/medicare_clinicians` (practice ZIPs) and
> `health/samhsa/treatment_facilities` (facility ZIPs). Read through
> `src/etl/health/_zip_county.py` (since 2026-10-28; first used by
> `health_center_patients`); the recommended rules are under ETL
> Considerations. `census/reference/zcta` is a `retired: true` bronze-only
> tombstone in `topic-status.yaml`, like `census/reference/blocks` and
> `census/reference/county_subdivisions`.

## Overview

- Topic: zcta
- Source: U.S. Census Bureau, 2020 vintage, four files:
  1. `tl_2020_us_zcta520.zip`: TIGER/Line 2020 ZCTA5 polygons, **national**
     (the Bureau publishes no state file): 33,791 ZCTAs with land and water
     area and an interior point.
  2. `tab20_zcta520_county20_natl.txt`: the 2020 ZCTA to 2020 county
     relationship file, national: land and water area of every ZCTA x county
     overlap (no population).
  3. `dec_dhc_2020_zcta_ga_parts.json`: 2020 Census DHC `P1_001N` (total
     population) of every ZCTA's Georgia part (summary level 871), Census data
     API, one request.
  4. `dec_dhc_2020_zcta_national.json`: 2020 Census DHC `P1_001N` of every ZCTA
     in the nation (summary level 860), one request.
- Files: 4 data files, one vintage (2020 Census geography).
- Unreadable files: none. The zip is a shapefile, read with pyogrio, not with
  `read_bronze_file`.
- Year representation: none in the data. Static 2020 reference; no year grain.
- Filename-to-data year offset: no year column to compare (the `2020` in the
  names is the geography vintage).
- Detail levels: ZCTA (national), ZCTA x county (national), ZCTA Georgia part.
  No state or county rows.
- Percentage scale: none. Areas are square meters (integers); population is a
  count.
- Checksums generated: 2026-10-28

## Source Provenance

From `_provenance.md` in this directory:

- **Source URL**:
  - `tl_2020_us_zcta520.zip`: https://www2.census.gov/geo/tiger/TIGER2020/ZCTA520/tl_2020_us_zcta520.zip (server `Last-Modified` 2021-07-15)
  - `tab20_zcta520_county20_natl.txt`: https://www2.census.gov/geo/docs/maps-data/data/rel2020/zcta520/tab20_zcta520_county20_natl.txt (2021-12-09)
  - `dec_dhc_2020_zcta_ga_parts.json`: https://api.census.gov/data/2020/dec/dhc (`get=NAME,P1_001N&for=zip code tabulation area (or part):*&in=state:13`)
  - `dec_dhc_2020_zcta_national.json`: https://api.census.gov/data/2020/dec/dhc (`get=NAME,P1_001N&for=zip code tabulation area:*`)
  - The API key is never recorded.
- **Retrieved**: 2026-10-28 (UTC)
- **Method**: scripted fetch, `src/etl/census/reference/zcta/download.py`
  (re-runnable; skips existing files, `--force` re-downloads; paced 1
  request/second per host; the zip is streamed to disk and kept only when its
  byte count matches the server's `Content-Length`). Every file is kept as
  served. License: U.S. public domain (U.S. Census Bureau).

## File Checksums

Generated: 2026-10-28 (identical to the checksums in `_provenance.md`)

| File | SHA-256 |
|------|---------|
| dec_dhc_2020_zcta_ga_parts.json | 4b748696f99e8a905182b640af9e79e20ec55b8d5386e3047986b23b0c49254c |
| dec_dhc_2020_zcta_national.json | d58eb382b61c2598e6830f46efd299a74448f055d613f22d56567b8b0c076e34 |
| tab20_zcta520_county20_natl.txt | 3ed41278d637dc249e0323306f68be8a6c234e3090f4de88ef328dee71aeaaaf |
| tl_2020_us_zcta520.zip | fb91d692a3140a366aa0c188f081f44cc860cccd693859858f997cf14afead9b |

Sizes: `tl_2020_us_zcta520.zip` 527,995,578 bytes (504 MiB; the shapefile
inside is 819 MB), `tab20_zcta520_county20_natl.txt` 6,821,287,
`dec_dhc_2020_zcta_national.json` 1,483,111, `dec_dhc_2020_zcta_ga_parts.json`
46,089.

## Summary

ZIP codes are USPS delivery routes, not areas. The usual ZIP-to-county file,
HUD's USPS ZIP-county crosswalk, needs an API token (registration), so it is
not used. The Census Bureau's ZCTAs are the
areal stand-ins for ZIP codes, and **2020 ZCTAs are aggregations of 2020
tabulation blocks**: every Georgia block lies wholly in one ZCTA or in none.
So the block layer already in bronze (`census/reference/blocks`: each block's
TIGER interior point and 2020 population, `POP20`) gives each ZCTA's 2020
population in each county exactly, by placing every block's interior point in
the ZCTA polygons. The relationship file and the two DHC population files are
the checks, and the national DHC totals add what Georgia's blocks cannot: the
population of a ZCTA's part in another state (three Georgia ZCTAs cross the
state line).

Georgia: **752 ZCTAs** have Georgia blocks (749 wholly in Georgia), holding
10,711,891 of the state's 10,711,908 residents; the other 17 live in the 2,016
blocks (5,099 km² of land, in 23 counties, the largest parts in Ware, Clinch
and Charlton, around the Okefenokee, and in the Fort Stewart and Fort Benning
counties) that belong to no ZCTA. **403 ZCTAs cross a county line**
(401 with residents on more than one side), and 5,717,560 Georgians (53%)
live in them; 756,595 (7.1%) live outside their ZCTA's largest county.

### Why this source, and the alternatives checked

- **Proposed source verified.** The interior-point assignment reproduces every
  published figure exactly (Structural Checks below).
- **Census ZCTA-to-block relationship file** (`tab20_zcta520_tabblock20_natl.txt`,
  https://www2.census.gov/geo/docs/maps-data/data/rel2020/zcta520/tab20_zcta520_tabblock20_natl.txt):
  the Bureau's published block-to-ZCTA list, so no geometry step at all. It is
  1,057,697,144 bytes of national text (SHA-256 `7f077624d252fc1cc5a2d1100be07cfe038ffc152bfe193561d068b4def6bbbf`
  at retrieval). Streamed once on 2026-10-28 to check the interior-point
  assignment and **not kept** (its Georgia rows are about 30 MB): it agrees for
  all 232,717 Georgia blocks. A Georgia extract of it could replace the 528 MB
  zip (see ETL Considerations, decisions).
- **HUD USPS ZIP crosswalk**: needs a token; not used. It would also not cover
  PO box ZIPs (HUD's FAQ).
- **HRSA ZIP Code to ZCTA crosswalk** (GeoCare Navigator, successor of the UDS
  Mapper; https://data.hrsa.gov/GeoCareNavigator/Resources, editions
  2021-2025, no login): maps every ZIP, including PO box and single-organization
  ZIPs, to the ZCTA that contains its ZIP point. It does not split ZCTAs among
  counties, so it complements this directory rather than replacing it. Checked
  2026-10-28 (2021 and 2025 editions), not kept then: see ETL Considerations.
  **Kept since 2026-10-30** (Shane's decision, despite unclear terms) in
  `health/reference/hrsa_zip_zcta_crosswalk`, all five editions, and used for
  `health_center_patients` and `treatment_facilities` only, never for the CMS
  clinicians; see that directory's report.

## Measure-Family Assessment

- **Families found**: 0 (reference only, no gold topic)
- **Verdict**: reference only, no gold topic. These files are a lookup for the
  ZIP-coded health transforms; nothing here is published as a fact table.

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| none | (geography and a population control, not an event) | `ALAND20`, `AWATER20`, `AREALAND_PART`, `AREAWATER_PART` (areas); `P1_001N` (2020 population, the allocation denominator and a check) | none | none (reference only, no gold topic) |

## Eras

One era: 2020 Census geography. The four files have different layouts and are
documented separately below.

### File 1: `tl_2020_us_zcta520.zip` (TIGER/Line 2020 ZCTA5, national)

Shapefile members (archive dates 2021-07-03): `tl_2020_us_zcta520.shp`
(819 MB uncompressed), `.shx`, `.dbf`, `.prj`, `.cpg` (UTF-8), `.shp.iso.xml`,
`.shp.ea.iso.xml`. CRS EPSG:4269 (NAD83 longitude/latitude). 33,791 features
nationally (50 states, DC, Puerto Rico and the Island Areas). Grain: one row
per ZCTA; `GEOID20` unique. The 1,712 features whose envelope meets a box
around Georgia (`bbox=(-86.2, 29.8, -80.2, 35.5)`) include the 752 with
Georgia blocks: 722 Polygon, 30 MultiPolygon, none invalid or empty.

| Column | Description |
|--------|-------------|
| ZCTA5CE20 | 5-digit ZCTA code; equal to `GEOID20` on every row |
| GEOID20 | ZCTA code, the key (`00601` to `99929`, always 5 digits) |
| CLASSFP20 | FIPS class; `B5` on every row |
| MTFCC20 | MAF/TIGER feature class; `G6350` (ZCTA) on every row |
| FUNCSTAT20 | Functional status; `S` (statistical) on every row |
| ALAND20 | Land area, m² (Int64); never 0 |
| AWATER20 | Water area, m² (Int64); 0 on 5,092 ZCTAs |
| INTPTLAT20, INTPTLON20 | Interior point (signed text, e.g. `+33.3753078`, `-084.6491964`) |
| geometry | Polygon / MultiPolygon, NAD83 |

#### Sample Data

Georgia ZCTAs, `sample(5, seed=13)`:

| ZCTA5CE20 | GEOID20 | CLASSFP20 | MTFCC20 | FUNCSTAT20 | ALAND20 | AWATER20 | INTPTLAT20 | INTPTLON20 |
|---|---|---|---|---|---:|---:|---|---|
| 30277 | 30277 | B5 | G6350 | S | 118040165 | 1860793 | +33.3753078 | -084.6491964 |
| 39836 | 39836 | B5 | G6350 | S | 186931863 | 366547 | +31.6660074 | -084.8686329 |
| 30541 | 30541 | B5 | G6350 | S | 190953405 | 29644 | +34.9172580 | -084.5177439 |
| 39837 | 39837 | B5 | G6350 | S | 745922393 | 4114556 | +31.1521038 | -084.6777057 |
| 31816 | 31816 | B5 | G6350 | S | 97226104 | 932529 | +32.8789171 | -084.6013105 |

#### Statistics

| Scope | Column | Min | 25% | Median | Mean | 75% | Max |
|-------|--------|----:|----:|-------:|-----:|----:|----:|
| National (33,791) | ALAND20 (m²) | 3,551 | 21,043,113 | 90,358,643 | 216,476,790 | 225,423,971 | 35,426,845,132 |
| National | AWATER20 (m²) | 0 | 44,848 | 532,009 | 5,064,087 | 2,668,347 | 3,695,341,658 |
| Georgia (752) | ALAND20 (m²) | 24,643 | 48,432,667 | 138,560,711 | 192,254,847 | 272,898,896 | 1,411,032,993 |
| Georgia | AWATER20 (m²) | 0 | 312,718 | 1,376,234.5 | 3,902,906 | 3,589,014 | 100,170,818 |

Georgia ZCTA codes run `30002` to `39897`; by 3-digit prefix: 300 (62), 301
(57), 302 (56), 303 (40), 304 (43), 305 (63), 306 (44), 307 (32), 308 (22), 309
(7), 310 (84), 312 (10), 313 (24), 314 (12), 315 (47), 316 (31), 317 (52), 318
(27), 319 (7), 398 (31), and one Alabama ZCTA, 368 (`36855`, 13 Georgia
residents). No Georgia ZCTA starts 311 or 399.

#### Null Counts

0 in every column.

#### Categorical Columns

| Column | Distinct Values |
|--------|----------------|
| CLASSFP20 | `B5` (33,791) |
| MTFCC20 | `G6350` (33,791) |
| FUNCSTAT20 | `S` (33,791) |

#### Suppression Markers

None.

### File 2: `tab20_zcta520_county20_natl.txt` (2020 ZCTA to county relationship)

Pipe-delimited UTF-8 text **with a byte-order mark** on the first header
(`﻿OID_ZCTA5_20`); one header row, 47,863 data rows. Grain: one row per
ZCTA x county overlap, plus one row per county with area in no ZCTA (ZCTA
columns empty). Read every column as text (`infer_schema=False`), then cast the
areas.

| Column | Description |
|--------|-------------|
| OID_ZCTA5_20 | TIGER object id of the ZCTA (not needed) |
| GEOID_ZCTA5_20 | ZCTA code (5); empty on the 903 "no ZCTA" rows |
| NAMELSAD_ZCTA5_20 | `ZCTA5 <code>` |
| AREALAND_ZCTA5_20, AREAWATER_ZCTA5_20 | Whole ZCTA land / water, m² (equal to File 1's `ALAND20` / `AWATER20`) |
| MTFCC_ZCTA5_20, CLASSFP_ZCTA5_20, FUNCSTAT_ZCTA5_20 | `G6350`, `B5`, `S`; empty on no-ZCTA rows |
| OID_COUNTY_20 | TIGER object id of the county (not needed) |
| GEOID_COUNTY_20 | County FIPS (5) |
| NAMELSAD_COUNTY_20 | County name, e.g. `Charlton County` |
| AREALAND_COUNTY_20, AREAWATER_COUNTY_20 | Whole county land / water, m² |
| MTFCC_COUNTY_20, CLASSFP_COUNTY_20, FUNCSTAT_COUNTY_20 | `G4020`; county class and status codes |
| AREALAND_PART, AREAWATER_PART | Land / water of the overlap, m² |

#### Sample Data

`sample(5, seed=13)` (object ids dropped):

| GEOID_ZCTA5_20 | AREALAND_ZCTA5_20 | AREAWATER_ZCTA5_20 | GEOID_COUNTY_20 | NAMELSAD_COUNTY_20 | AREALAND_COUNTY_20 | AREAWATER_COUNTY_20 | CLASSFP_COUNTY_20 | FUNCSTAT_COUNTY_20 | AREALAND_PART | AREAWATER_PART |
|---|---:|---:|---|---|---:|---:|---|---|---:|---:|
| (none) | | | 48059 | Callahan County | 2329363242 | 4898783 | H1 | A | 63323927 | 0 |
| 12457 | 29633952 | 0 | 36111 | Ulster County | 2911757764 | 94596811 | H1 | A | 29633952 | 0 |
| 55767 | 146278735 | 3559862 | 27115 | Pine County | 3655344652 | 60270933 | H1 | A | 6211059 | 72468 |
| 94509 | 45178604 | 584869 | 06013 | Contra Costa County | 1856838508 | 225278783 | H1 | A | 45178604 | 584869 |
| 31631 | 614012220 | 5635543 | 13049 | Charlton County | 2020415648 | 5963237 | H1 | A | 53398944 | 362922 |

#### Statistics

National: 33,791 ZCTAs and 3,234 counties. `AREALAND_PART` min 0, median
55,671,311, max 254,104,080,132; `AREAWATER_PART` min 0, median 246,826. For
every ZCTA the parts' land sums to `AREALAND_ZCTA5_20`, and for every county
the parts' land and water (no-ZCTA rows included) sum to the county's.

Georgia (`GEOID_COUNTY_20` starting `13`): 1,356 rows in 159 counties: 1,333
ZCTA x county overlaps (752 ZCTAs; no overlap has zero land) and 23 counties
with land in no ZCTA (5,099,297,937 m² land, 1,489,675,727 m² water in all),
largest Ware (961 km² land), Clinch (954), Bryan (435), Liberty (411), Camden
(356), Echols (316), Chattahoochee (307), Chatham (278), Charlton (218).

#### Null Counts

The eight ZCTA columns are empty on the 903 no-ZCTA rows (23 in Georgia);
every county and part column is complete.

#### Categorical Columns

| Column | Distinct Values |
|--------|----------------|
| MTFCC_ZCTA5_20 | `G6350` (46,960), empty (903) |
| CLASSFP_ZCTA5_20 | `B5` (46,960), empty (903) |
| FUNCSTAT_ZCTA5_20 | `S` (46,960), empty (903) |
| MTFCC_COUNTY_20 | `G4020` (47,863) |
| CLASSFP_COUNTY_20 | `H1` (45,835), `H6` (840), `H4` (812), `C7` (229), `H5` (147) |
| FUNCSTAT_COUNTY_20 | `A` (45,887), `N` (802), `C` (686), `F` (294), `S` (147), `B` (45), `G` (2) |

#### Suppression Markers

None.

### Files 3 and 4: `dec_dhc_2020_zcta_ga_parts.json`, `dec_dhc_2020_zcta_national.json`

Verbatim Census data API responses: a JSON array whose first row is the
header, every value a string. 2020 Census Demographic and Housing
Characteristics File (DHC), table P1, total population.

| File | Header | Rows | Grain |
|------|--------|-----:|-------|
| ga_parts | `NAME, P1_001N, state, zip code tabulation area (or part)` | 752 | one row per ZCTA with a Georgia part; `NAME` = `ZCTA5 <code>, Georgia`, `state` = `13` |
| national | `NAME, P1_001N, zip code tabulation area` | 33,774 | one row per ZCTA; `NAME` = `ZCTA5 <code>` |

#### Sample Data

`sample(5, seed=13)`:

| File | NAME | P1_001N | state | ZCTA |
|------|------|--------:|-------|------|
| ga_parts | ZCTA5 31321, Georgia | 6974 | 13 | 31321 |
| ga_parts | ZCTA5 30506, Georgia | 45215 | 13 | 30506 |
| ga_parts | ZCTA5 31827, Georgia | 1734 | 13 | 31827 |
| national | ZCTA5 48036 | 22517 | | 48036 |
| national | ZCTA5 54463 | 714 | | 54463 |

#### Statistics

| File | Min | 25% | Median | Mean | 75% | Max | Sum | Zeros |
|------|----:|----:|-------:|-----:|----:|----:|----:|------:|
| ga_parts | 0 | 1,655 | 6,136 | 14,244.5 | 22,726 | 94,774 (`30044`) | 10,711,891 | 3 (`31062`, `30090`, `31213`) |
| national | 0 | 650 | 2,649.5 | 9,910.8 | 13,359 | 135,256 (`08701`) | 334,726,586 | 143 |

The national file has 17 fewer ZCTAs than File 1: the Island Areas' (USVI
`00802`-`00851`, American Samoa `96799`, Guam and the Northern Marianas
`96910`-`96952`), which the stateside DHC does not cover. None is near
Georgia.

#### Null Counts

0 in every column of both files.

#### Categorical Columns

| Column | Distinct Values |
|--------|----------------|
| state (ga_parts) | `13` (752) |

#### Suppression Markers

None. `P1_001N` is a whole number as text everywhere.

## Structural Checks (run 2026-10-28)

Run against the files as served and the 2020 TIGER block layer
(`census/reference/blocks/tl_2020_13_tabblock20.zip`, attributes only:
`GEOID20`, `ALAND20`, `AWATER20`, `INTPTLAT20`, `INTPTLON20`, `POP20`,
`HOUSING20`). ZCTA polygons read with `pyogrio.read_arrow(zip, bbox=...)`,
blocks placed with a shapely `STRtree` (`intersects`, then `within`). Run time
21 seconds, peak memory 0.63 GB.

| Check | Result |
|-------|--------|
| Every Georgia block's interior point lies in exactly one ZCTA or in none | Yes: 230,701 in exactly one, 2,016 in none, **0 in two or more**; the 230,701 lie strictly inside (no point on an edge) |
| The assignment matches the Census's published block-to-ZCTA file | Yes: all 232,717 blocks agree (the 2,016 with no ZCTA included); each block's land lies wholly in its ZCTA |
| Blocks with no ZCTA | 2,016 blocks: 377 water-only, 1,639 with land; 3 have residents (17 people, 47 housing units); 5,099,297,937 m² land and 1,489,675,727 m² water, in 23 counties: equal, county by county, to the relationship file's no-ZCTA rows |
| ZCTA x county land and water equal the sum of their blocks | Yes: the same 1,333 Georgia pairs on both sides, land and water equal to the square meter on all 1,333 |
| ZCTA land equals the sum of its blocks | Yes for all 749 ZCTAs wholly in Georgia (land and water equal File 1's `ALAND20` / `AWATER20`); the 3 cross-state ZCTAs match on their Georgia part (row above) |
| Each ZCTA's blocks add up to its published Georgia population | Yes: all 752 equal the DHC `P1_001N` of the Georgia part exactly; total 10,711,891 (Georgia 10,711,908 minus the 17 in no ZCTA). For the 749 wholly in Georgia the national total equals the Georgia part |
| Same ZCTA list everywhere | Yes: 752 Georgia ZCTAs from blocks, relationship file and DHC alike |

### ZCTAs that cross the state line

| ZCTA | States | Georgia residents (county) | Total residents | Georgia share |
|------|--------|-----------------------------|----------------:|--------------:|
| 30165 (Rome) | GA, AL | 41,879 (Floyd 13115) + 13 (Chattooga 13055) = 41,892 | 41,943 | 0.99878 |
| 30741 (Rossville) | GA, TN | 18,270 (Walker 13295) + 11,935 (Catoosa 13047) = 30,205 | 30,309 | 0.99657 |
| 36855 (Five Points, AL) | AL, GA | 13 (Troup 13285) | 1,384 | 0.00939 |

### ZCTAs that cross a county line, and how their people split

Counties per Georgia ZCTA (any block): 1 (349 ZCTAs), 2 (259), 3 (113), 4 (28),
5 (3). Counting only parts with residents: 0 (3 ZCTAs with no residents), 1
(348), 2 (257), 3 (114), 4 (27), 5 (3).

Among the 401 ZCTAs with residents in two or more counties, the share of the
ZCTA's Georgia residents in its largest county:

| Largest county's share | ZCTAs | Residents |
|------------------------|------:|----------:|
| 99% or more | 71 | 1,429,005 |
| 95% to 99% | 90 | 1,277,226 |
| 90% to 95% | 48 | 684,077 |
| 75% to 90% | 80 | 994,478 |
| 50% to 75% | 101 | 1,127,615 |
| under 50% | 13 | 205,159 |

5,717,560 Georgians (53%) live in a ZCTA that crosses a county line, and
756,595 (7.1% of the state) live outside its largest county. Most evenly split:
`31002` (largest county 42% of 2,819), `30548` (42% of 22,960), `30530`
(43%), `39867`, `31518`, `30517`, `30294` (44% of 43,552), `31798`, `30097`
(47% of 50,308), `30055`.

Three Georgia ZCTAs have **no residents**: `31062` (Milledgeville, 0.80 km²),
`30090` (Marietta, 0.03 km²) and `31213` (Macon, 0.03 km²), each in one county.

## Coverage of the three ZIP-coded topics' bronze (checked 2026-10-28)

"Georgia ZIP" below means a 5-digit ZIP with a Georgia prefix (`300`-`319`,
`398`, `399`), plus `36855`, the one other-state ZCTA with Georgia residents.
"Not a ZCTA" means the ZIP is in none of the 33,791 2020 ZCTAs: PO box ZIPs,
single-organization ZIPs, and ZIPs retired or created since 2020, which have no
area or population of their own.

### `health/hrsa/health_center_patients` (UDS ZIP sheet, H80 + LAL, 2005-2025)

`ZipCode` rows only (the `Other ZIP Codes` / `Unknown Residence` rows are
unplaceable anyway), ZIPs trimmed and left-padded to 5 digits; patients are the
numeric total cells (`--` is 1-15 suppressed).

| Year | Patients in Georgia ZIPs | Non-ZCTA ZIPs | Their patients | Share | Their suppressed cells |
|------|-------------------------:|--------------:|---------------:|------:|-----------------------:|
| 2005 | 218,415 | 113 | 953 | 0.44% | 122 |
| 2006 | 229,515 | 101 | 2,266 | 0.99% | 102 |
| 2007 | 243,466 | 103 | 1,385 | 0.57% | 92 |
| 2008 | 265,100 | 85 | 2,145 | 0.81% | 0 |
| 2009 | 283,997 | 93 | 2,061 | 0.73% | 72 |
| 2010 | 296,640 | 64 | 2,052 | 0.69% | 41 |
| 2011 | 304,201 | 65 | 1,692 | 0.56% | 39 |
| 2012 | 311,301 | 133 | 3,811 | 1.22% | 131 |
| 2013 | 330,722 | 104 | 2,071 | 0.63% | 86 |
| 2014 | 354,900 | 75 | 2,466 | 0.69% | 45 |
| 2015 | 385,953 | 76 | 2,562 | 0.66% | 39 |
| 2016 | 436,687 | 90 | 2,351 | 0.54% | 59 |
| 2017 | 471,196 | 84 | 2,469 | 0.52% | 45 |
| 2018 | 528,684 | 82 | 2,024 | 0.38% | 53 |
| 2019 | 566,501 | 69 | 2,175 | 0.38% | 33 |
| 2020 | 600,942 | 71 | 2,039 | 0.34% | 42 |
| 2021 | 636,835 | 56 | 1,974 | 0.31% | 17 |
| 2022 | 642,557 | 60 | 1,885 | 0.29% | 30 |
| 2023 | 685,230 | 69 | 1,919 | 0.28% | 33 |
| 2024 | 722,668 | 58 | 1,821 | 0.25% | 17 |
| 2025 | 741,228 | 49 | 1,755 | 0.24% | 17 |

318 distinct non-ZCTA ZIPs over 2005-2025 hold 43,876 patient-years. In
2025, 46 of the 49 are PO box or single-organization ZIPs by HRSA's crosswalk
("Post Office or large volume customer", 1,504 patients: `31010` Cordele 295,
`30916` Augusta 83, `31706` Albany 81, `30459` Statesboro 79, `31776` Moultrie
66, then Augusta, Albany, Savannah, Baxley and Dublin boxes); two are delivery
ZIPs with no 2020 ZCTA (`30069` Marietta 208, `31304` Crescent 43); one has
only suppressed cells. Two zero-resident ZCTAs appear only as
suppressed cells (`30090` 2005, 2011, 2012, 2019; `31062` 2010). `36855` (Alabama)
holds 0-104 patients a year (17-104 since 2014), of whom the allocation puts
under 1% in Georgia. One 2005 `ZipCode` row
has an empty ZIP.

Patients living in a ZCTA that crosses a county line: 2025 427,538 of 739,473
in Georgia ZCTAs (58%); placing each ZIP whole in its largest county would put
an expected 44,170 (6.0%) in the wrong county (2013: 18,842 of 328,651, 5.7%).

### `health/cms/medicare_clinicians` (`DAC_NationalDownloadableFile_2026-10-24.csv`)

`State` = `GA` rows: 100,548 rows, 48,854 clinicians (NPI), 13,699 addresses
(`adrs_id`), 535 distinct 5-digit ZIPs (first 5 of `ZIP Code`; 98,081 rows have
9 digits, 2,467 have 5).

| ZIP class | ZIPs | Rows | Clinicians | Addresses |
|-----------|-----:|-----:|-----------:|----------:|
| Georgia ZCTA | 477 | 99,078 | 47,686 | 13,539 |
| **Not a ZCTA** | 47 | 1,442 (1.4%) | 1,356 | 148 |
| Not a Georgia ZIP (e.g. `33026` FL, `71446` LA) | 11 | 28 | 27 | 12 |

The non-ZCTA addresses are billing addresses, not practices: nearly all are
`PO BOX`, lockbox or department lines in Atlanta's lockbox ZIPs (`30374` 668
rows / 626 clinicians, `30384` 256 / 243, `30368` 159 / 159, `31193` 100 / 95,
`30353` 31 / 30) and rural PO box ZIPs (`31776` Moultrie 29, `31010` Cordele
25). Their specialties are mostly nurse practitioners (344 rows), physician
assistants (119), mental health counselors (103) and pediatricians (96).
**1,168 clinicians (2.4%) have no Georgia address in a ZCTA.** Separately, 22
rows carry a Georgia ZIP under another state code (TN 15, FL 3, NJ, NY, KY, GU
1 each).

Placed addresses in a ZCTA that crosses a county line: 6,022 of 13,539; the
largest county holds under 75% of the ZCTA's residents for 1,109 of them and
under 50% for 238. If practices were spread like residents, a largest-county
rule would misplace about 695 addresses (5.1%).

### `health/samhsa/treatment_facilities` (eight directories, 2022-2025)

| Directory | Georgia facilities | Georgia ZIPs | Not a ZCTA | In a multi-county ZCTA | Largest county under 75% |
|-----------|-------------------:|-------------:|-----------:|-----------------------:|-------------------------:|
| SU 2025 | 278 | 164 | 2 (`30061` Extension Inc, Marietta; `31799` Archbold Northside, Thomasville) | 133 | 13 |
| MH 2025 | 232 | 155 | 0 | 113 | 12 |
| SU 2024 | 240 | 141 | 1 (`31799`) | 118 | 10 |
| MH 2024 | 138 | 103 | 2 (`30459` Pineland BHDD, Statesboro; `31799`) | 64 | 5 |
| SU 2023 | 263 | 156 | 1 (`31799`) | 123 | 11 |
| MH 2023 | 166 | 127 | 2 (`30459`, `31799`) | 75 | 7 |
| SA 2022 | 238 | 141 | 1 (`31799`) | 109 | 12 |
| MH 2022 | 163 | 115 | 1 (`31799`) | 75 | 10 |

No facility's ZCTA has its largest county under 50%. If facilities were spread
like residents, a largest-county rule would misplace about 4-10 facilities per
directory (3-4%); facilities sit in towns, so probably fewer.

## ETL Considerations

### Reading

- **Read the ZCTA zip with a bounding box**, never whole:
  `pyogrio.read_arrow(path, bbox=(-86.2, 29.8, -80.2, 35.5))` returns 1,712
  ZCTAs in about 4 seconds (the geometry column is `wkb_geometry`; pyogrio's
  `geometry_name` is empty for this shapefile). The box is Georgia's extent
  plus 0.5°; every ZCTA with a Georgia block meets it. Attributes only
  (`read_geometry=False`) is fast for the national code list.
- Place blocks by interior point (`INTPTLAT20`/`INTPTLON20`, signed text: cast
  to Float64), not by polygon overlap; both layers are NAD83, no reprojection.
  Assert the checks above on every run: no block in two ZCTAs, each ZCTA's
  block population equal to `dec_dhc_2020_zcta_ga_parts.json`, and the 2,016 /
  17-resident no-ZCTA remainder.
- The relationship file has a BOM on its first header and empty ZCTA columns
  on no-ZCTA rows: read as text, strip the BOM, cast the areas to Int64.
- `P1_001N` is text: cast strictly.

### The allocation table (to build once, shared by the three topics)

One helper (suggested: `src/etl/health/_zip_county.py`, like
`src/etl/health/hrsa/_shortage.py` for the shortage areas) builds, for every
ZCTA with Georgia residents, one row per Georgia county:
`share = county part's 2020 population / the ZCTA's national 2020 population`
(`dec_dhc_2020_zcta_national.json`). The national denominator keeps the
out-of-state people of `30165`, `30741` and `36855` out of Georgia: their
Georgia shares sum to 0.99878, 0.99657 and 0.00939, and every other ZCTA's to
exactly 1. The three zero-resident ZCTAs (`31062`, `30090`, `31213`) have no
population share; fall back to their single county (each lies in one county),
and say so. Join on the 5-digit code: trim, left-pad digits to 5, and take the
first 5 characters of a ZIP+4.

### Recommended rule: `health/hrsa/health_center_patients`

- **Split each ZIP row's patients across counties by the ZCTA's population
  share** (each insurance column by the same share). It is an allocation:
  patients are assumed to live like the ZCTA's residents. A one-county rule
  would move about 6% of patients (44,170 in 2025) out of their likeliest
  county. Sum the unrounded shares, round only the published county x
  insurance x year figures, and say "allocated by 2020 Census population" in
  `limitations`.
- Suppressed cells (`--`), `Other ZIP Codes` and `Unknown Residence` rows stay
  unplaced (already decided in the catalog); count them on the manifest.
- **ZIPs that are not ZCTAs** (0.24% of 2025 patients, 0.24-1.22% a year):
  either leave them unplaced and counted beside the suppressed cells (no new
  source), or place each in the ZCTA containing it through HRSA's ZIP-to-ZCTA
  crosswalk (below), which resolves all 1,755 such patients in 2025 and all but
  3,609 of the 43,876 patient-years since 2005 (the rest are retired or invalid
  ZIPs such as `31251` in 2012, 1,642, and `30393` in 2006-2009, 950).
  Recommended: the crosswalk, once Shane accepts it, because most of these
  are small-city post office boxes whose patients would otherwise vanish from
  their county (2025: Cordele's `31010` alone is 295 patients, which the
  crosswalk puts in ZCTA `31015`, 99.5% Crisp County).
- `36855` (Alabama) puts under 1% of its patients in Troup County; keep it in
  the Georgia ZIP filter so those are counted.

### Recommended rule: `health/cms/medicare_clinicians`

- **One practice address, one county: the ZCTA's largest population share.**
  Counts of distinct clinicians stay whole numbers; a clinician with addresses
  in several counties counts once in each (the catalog's rule). Splitting would
  give fractional clinicians and put one practice in up to five counties. The
  cost: about 5% of addresses (695 of 13,539) placed in a neighbouring county if
  practices were spread like residents; 1,109 addresses sit in ZCTAs whose
  largest county holds under 75% of residents. State it in `limitations`.
- **Better, if Shane accepts it:** geocode each practice street address with
  the Census Geocoder's batch service (free, no token; returns the county and
  2020 block) and use the ZCTA rule only for addresses it cannot match. 13,699
  addresses is two batches per monthly snapshot. This is a new route, so it is
  a decision, not done here.
- **ZIPs that are not ZCTAs** (1,442 rows, 1,356 clinicians, 148 addresses) are
  billing PO boxes and lockboxes, not where care is given: **leave them
  unplaced** whatever is decided for the other topics (the HRSA crosswalk would
  put Atlanta lockboxes in Fulton and Cobb), count them on the manifest, and say
  that 1,168 clinicians (2.4%) have only such addresses. Drop the 28 rows whose
  ZIP is not Georgia's and the 22 Georgia-ZIP rows with another state code, and
  count them.
- The ZIP+4 on 98% of rows cannot be used: no free ZIP+4-to-county file exists
  (HUD's is 5-digit and needs a token; USPS's ZIP+4 product is paid).

### Recommended rule: `health/samhsa/treatment_facilities`

- **One facility, one county: the ZCTA's largest population share** (same
  reasons as the clinicians; no Georgia facility's ZCTA has its largest county
  under 50%), or the Census Geocoder with this rule as fallback, if accepted
  for the clinicians.
- **ZIPs that are not ZCTAs** (0-2 facilities per directory, 10 facility-rows
  in all) are real facilities with a PO box or hospital ZIP: `31799` (Archbold
  Northside, Thomasville, in 7 of 8 directories), `30459` (Pineland BHDD,
  Statesboro, MH 2023 and 2024), `30061` (Extension Inc, Marietta, SU 2025).
  Place them through the HRSA crosswalk if accepted (`31799` -> `31792`, 97% Thomas
  County 13275; `30459` -> `30458`, Bulloch 13031; `30061` -> `30060`, Cobb 13067),
  or else through a three-row table pinned in the transform with that reason;
  a dropped facility would visibly lower a small county's count.

### Decisions for Shane

1. **Non-ZCTA ZIPs: add HRSA's ZIP-to-ZCTA crosswalk to bronze?** Decided 2026-10-30: yes, for patients and facilities only (`health/reference/hrsa_zip_zcta_crosswalk`).
   `https://data.hrsa.gov/DataDownload/GeoCareNavigator/ZIPCodetoZCTACrosswalk2025UDS.xlsx`
   (1,512,516 bytes, `Last-Modified` 2026-10-23; one sheet, 41,044 ZIPs:
   `ZIP_CODE`, `PO_NAME`, `STATE`, `ZIP_TYPE`, `ZCTA`, `ZIP_JOIN_TYPE`; 33,790
   "Zip matches ZCTA", 7,243 "Spatial join to ZCTA"). It is built for UDS ZIP
   data, but the page states no usage terms (its terms box is a placeholder),
   and its ZIP points come from Esri's "U.S. ZIP Code Points" layer; it uses
   TIGER 2024 ZCTAs (the same 2020 ZCTAs) and June 2025 ZIPs. Recommended: add
   it (patients and facilities; never for the CMS billing addresses), after a
   terms check.
2. **Geocode clinician and facility addresses** with the Census Geocoder
   instead of the ZCTA largest-share rule? Recommended for clinicians (exact
   county, about 5% of addresses at stake).
3. **One population vintage for every year.** The shares are 2020 Census; UDS
   runs 2005-2025. Recommended: use the 2020 shares for every year and say so
   (2010 ZCTAs differ, and the HRSA crosswalk already resolves most older PO box
   ZIPs to 2020 ZCTAs).
4. **Keep the 528 MB national zip, or replace it?** It is kept as served (it is
   smaller than the 866 MB CMS CSV already in bronze, and the bbox read keeps
   memory at 0.6 GB). The alternative is a Georgia extract of the Census
   block-to-ZCTA relationship file (232,717 rows, about 30 MB, 3.6 MB
   gzipped), which needs no geometry and matches the zip block for block; it
   would not be the file as served, so it was not done.

## Gold Schema Classification

Reference only: nothing here is a gold column. The three ZIP-coded health
topics use it to allocate their ZIP figures to `county_fips`.

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| GEOID20 / ZCTA5CE20 (File 1) | not_in_gold | — | Join key for a record's 5-digit ZIP |
| geometry (File 1) | not_in_gold | — | Holds each block's interior point (block-to-ZCTA assignment) |
| ALAND20, AWATER20 (File 1) | not_in_gold | — | Check: the assigned blocks tile each ZCTA |
| CLASSFP20, MTFCC20, FUNCSTAT20, INTPTLAT20, INTPTLON20 (File 1) | not_in_gold | — | Constant or descriptive |
| GEOID_ZCTA5_20, GEOID_COUNTY_20, AREALAND_PART, AREAWATER_PART (File 2) | not_in_gold | — | Check: ZCTA x county areas; no-ZCTA land per county |
| Other File 2 columns | not_in_gold | — | Object ids, names, whole-area and class codes |
| P1_001N, zip code tabulation area (or part) (File 3) | not_in_gold | — | Check: each ZCTA's blocks add up to its Georgia population |
| P1_001N, zip code tabulation area (File 4) | not_in_gold | — | Allocation denominator: the ZCTA's whole population, out-of-state part included |
| NAME, state (Files 3, 4) | not_in_gold | — | Label and constant |
| (derived) block POP20 by ZCTA x county | not_in_gold | — | The allocation shares; the topics' `county_fips` comes from them |

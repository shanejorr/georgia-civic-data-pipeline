# county_subdivisions — Bronze Data Structure

> **Reference source, not a fact topic.** This bronze holds Georgia's 2020
> county subdivisions (census county divisions, CCDs) and their published 2020
> Census populations. It feeds no gold topic of its own: the HRSA
> shortage-area transforms (`health/hrsa/hpsa_designations`,
> `health/hrsa/mua_designations`) read it, through
> `src/etl/health/hrsa/_shortage.py` (`read_block_county_subdivisions`,
> `csd_component_atoms`), to weight designations that name county
> subdivisions by 2020 Census population. `census/reference/county_subdivisions`
> is a `retired: true` bronze-only tombstone in `topic-status.yaml`, like
> `census/reference/blocks` and `census/reference/relationship_2010_2020`.

## Overview

- Topic: county_subdivisions
- Source: U.S. Census Bureau, 2020 vintage, two routes:
  1. `tl_2020_13_cousub.zip`: TIGER/Line 2020 county subdivisions, Georgia (shapefile: 586 polygons with land and water area and an interior point).
  2. `dec_pl_2020_county_subdivisions.json`: 2020 Decennial Census P.L. 94-171 from the Census data API (`2020/dec/pl`), `NAME` and `P1_001N` (total population) for every Georgia county subdivision, one request, saved verbatim.
- Files: 2 data files, one vintage (2020 Census geography).
- Unreadable files: none. The zip is a shapefile, read with pyogrio (`/vsizip/`), not with `read_bronze_file`.
- Year representation: none in the data. Static 2020 reference; no year grain.
- Filename-to-data year offset: no year column to compare (the `2020` in the zip name is the TIGER vintage).
- Detail levels: county subdivision only (586 CCDs in 159 counties). No state or county rows.
- Percentage scale: none. Areas are square meters (integers); population is a count.
- Checksums generated: 2026-10-28

## Source Provenance

From `_provenance.md` in this directory:

- **Source URL**:
  - `tl_2020_13_cousub.zip`: https://www2.census.gov/geo/tiger/TIGER2020/COUSUB/tl_2020_13_cousub.zip
  - `dec_pl_2020_county_subdivisions.json`: https://api.census.gov/data/2020/dec/pl (`get=NAME,P1_001N&for=county subdivision:*&in=state:13&in=county:*`; the API key is never recorded)
- **Retrieved**: 2026-10-28 (UTC)
- **Method**: scripted fetch, `src/etl/census/reference/county_subdivisions/download.py` (re-runnable; skips existing files, `--force` re-downloads; paced 1 request/second). License: U.S. public domain (U.S. Census Bureau).

## File Checksums

Generated: 2026-10-28 (identical to the checksums in `_provenance.md`)

| File | SHA-256 |
|------|---------|
| dec_pl_2020_county_subdivisions.json | 1bae9f24b7c57a6998a5ddc94b3599708ce8185ead911ba1a5d3bb76293cd181 |
| tl_2020_13_cousub.zip | 5665628182344d9489067e8db03c053f3861106f421f8f1e18da5e91132dd4f9 |

## Summary

The 586 census county divisions that make up Georgia's 159 counties, as
polygons, with each one's 2020 Census population. Georgia has no minor civil
divisions, so its county subdivisions are all CCDs (`CLASSFP` `Z5`), statistical
areas the Census Bureau draws with the state. HRSA's shortage-area files name
some designations by county subdivision (10-digit GEOID = state + county +
CCD code): 14 Georgia components in the HPSA files, 22 in `MUA_DET.csv`.

No Census file lists the CCD of each Georgia block: the 2020 Block Assignment
Files (`census/reference/blocks/BlockAssign_ST13_GA.zip`) carry county
subdivisions only for states with minor civil divisions, and the TIGER block
layer has no subdivision code. 2020 tabulation blocks nest within county
subdivisions, so a block's interior point (`INTPTLAT20`/`INTPTLON20` in
`census/reference/blocks/tl_2020_13_tabblock20.zip`) places it exactly. The
population file is the check: each CCD's blocks must add up to its published
count.

## Measure-Family Assessment

- **Families found**: 0 (reference only, no gold topic)
- **Verdict**: reference only, no gold topic. These files are a lookup consumed
  inside the HRSA shortage-area transforms; nothing here is published as a fact
  table.

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| none | (geography and a population control, not an event) | `ALAND`, `AWATER` (areas), `P1_001N` (2020 population, used only as a check) | none | none (reference only, no gold topic) |

## Eras

One era: 2020 Census geography. The two files have different layouts and are
documented separately below.

### File 1: `tl_2020_13_cousub.zip` (TIGER/Line 2020 county subdivisions)

Shapefile members (archive dates 2021-01-11): `tl_2020_13_cousub.shp`
(16.5 MB), `.shx`, `.dbf`, `.prj`, `.cpg` (UTF-8), `.shp.iso.xml`,
`.shp.ea.iso.xml`. CRS EPSG:4269 (NAD83 longitude/latitude). 586 features:
579 Polygon, 7 MultiPolygon; none invalid or empty. Grain: one row per county
subdivision; `GEOID` unique.

| Column | Description |
|--------|-------------|
| STATEFP | State FIPS, `13` on every row |
| COUNTYFP | County FIPS (3, zero-padded); 159 distinct, 2 to 9 CCDs per county (median 3; Cobb `067` has 9, 39 counties have 2) |
| COUSUBFP | County subdivision FIPS code (5); 90006 to 93480, unique statewide |
| COUSUBNS | ANSI feature code (8). Not needed |
| GEOID | `STATEFP + COUNTYFP + COUSUBFP` (10 digits), the key; HRSA's subdivision code form |
| NAME | Name, e.g. `Woodbine`. **Not unique**: 579 distinct names for 586 CCDs (below) |
| NAMELSAD | Name with its type, always `NAME + " CCD"` |
| LSAD | Legal/statistical area description code; `22` (CCD) on every row |
| CLASSFP | FIPS class; `Z5` (census county division) on every row |
| MTFCC | MAF/TIGER feature class; `G4040` (county subdivision) on every row |
| CNECTAFP, NECTAFP, NCTADVFP | New England city and town area codes; NULL on every row |
| FUNCSTAT | Functional status; `S` (statistical entity) on every row |
| ALAND | Land area, m² (Int64) |
| AWATER | Water area, m² (Int64) |
| INTPTLAT, INTPTLON | Interior point (signed text, e.g. `+30.9509090`, `-083.6820015`) |
| geometry | Polygon / MultiPolygon, NAD83 |

#### Sample Data

`df.sample(5, seed=13)` (attributes; the three all-NULL NECTA columns omitted):

| STATEFP | COUNTYFP | COUSUBFP | COUSUBNS | GEOID | NAME | NAMELSAD | LSAD | CLASSFP | MTFCC | FUNCSTAT | ALAND | AWATER | INTPTLAT | INTPTLON |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 13 | 225 | 90486 | 01936148 | 1322590486 | Byron | Byron CCD | 22 | Z5 | G4040 | S | 132402338 | 1039102 | +32.6281056 | -083.7618412 |
| 13 | 291 | 92874 | 01936560 | 1329192874 | Suches | Suches CCD | 22 | Z5 | G4040 | S | 193430402 | 523092 | +34.7201685 | -084.0209800 |
| 13 | 091 | 90630 | 01936173 | 1309190630 | Chauncey | Chauncey CCD | 22 | Z5 | G4040 | S | 243271901 | 1974007 | +32.1191157 | -083.0292660 |
| 13 | 027 | 90234 | 01936104 | 1302790234 | Barwick-Pavo | Barwick-Pavo CCD | 22 | Z5 | G4040 | S | 258036725 | 3106734 | +30.9509090 | -083.6820015 |
| 13 | 227 | 92139 | 01936429 | 1322792139 | Nelson-Tate-Marble Hill | Nelson-Tate-Marble Hill CCD | 22 | Z5 | G4040 | S | 202917349 | 1323383 | +34.4557552 | -084.3470754 |

#### Statistics

| Column | Min | Median | Mean | Max | Sum | Zero rows |
|--------|----:|-------:|-----:|----:|----:|----------:|
| ALAND (m²) | 17,391,440 | 226,872,597 | 255,095,964 | 1,336,369,245 | 149,486,234,922 | 0 |
| AWATER (m²) | 0 | 2,388,929 | 7,540,528 | 326,373,196 | 4,418,749,570 | 2 (Chattanooga Valley CCD, Sand Mountain CCD) |

Code columns: `GEOID` 1300190078 to 1332193270, always 10 digits; `INTPTLAT`
+30.5779012 to +34.9594403; `INTPTLON` -080.9190841 to -085.5570212.

#### Null Counts

`CNECTAFP`, `NECTAFP`, `NCTADVFP`: 586 (all; New England only). Every other
column: 0.

#### Categorical Columns

| Column | Distinct Values |
|--------|----------------|
| STATEFP | `13` (586) |
| LSAD | `22` (586) |
| CLASSFP | `Z5` (586) |
| MTFCC | `G4040` (586) |
| FUNCSTAT | `S` (586) |
| NAME | 579 distinct. Seven names repeat in two counties: Adrian (`1310790036`, `1316790042`), Bogart (`1305990318`, `1321990324`), College Park (`1306390726`, `1312190732`), Fort Benning (`1305391212`, `1321591213`), Lookout Mountain (`1308391809`, `1329591810`), Maysville (`1301191956`, `1315791962`), Royston (`1311992616`, `1314792622`) |

#### Suppression Markers

None. Every code and area is numeric.

### File 2: `dec_pl_2020_county_subdivisions.json` (2020 P.L. 94-171 counts)

The verbatim API response: a JSON array whose first row is the header
`["NAME", "P1_001N", "state", "county", "county subdivision"]`, then 586 data
rows, every value a string. Grain: one row per county subdivision; GEOID =
`state + county + county subdivision`.

| Column | Description |
|--------|-------------|
| NAME | `<NAMELSAD>, <County> County, Georgia`, e.g. `Woodbine CCD, Camden County, Georgia` |
| P1_001N | 2020 Census total population (P1, Race, total), whole number as text |
| state | `13` |
| county | County FIPS (3) |
| county subdivision | CCD code (5) |

#### Sample Data

`df.sample(5, seed=13)`:

| NAME | P1_001N | state | county | county subdivision |
|---|---|---|---|---|
| Alma CCD, Bacon County, Georgia | 8123 | 13 | 005 | 90072 |
| Statesboro CCD, Bulloch County, Georgia | 55641 | 13 | 031 | 92844 |
| Philema CCD, Lee County, Georgia | 6942 | 13 | 177 | 92358 |
| Sandersville CCD, Washington County, Georgia | 9656 | 13 | 303 | 92676 |
| Byromville CCD, Dooly County, Georgia | 1369 | 13 | 093 | 90480 |

#### Statistics

`P1_001N` cast to Int64: min 0 (Fort Stewart CCD, Bryan County, the only
CCD with no residents), 25% 2,475, median 5,554, mean 18,280, 75%
14,509, max 625,717 (Atlanta CCD, Fulton County); sum **10,711,908**, the 2020
Census count for Georgia. Smallest populated: Panhandle CCD (Warren) 151.

#### Null Counts

0 in every column.

#### Categorical Columns

| Column | Distinct Values |
|--------|----------------|
| state | `13` (586) |
| NAME | 586 distinct (the county name disambiguates the repeated CCD names) |

#### Suppression Markers

None.

## Structural Checks (run 2026-10-28)

Run against the files as served, the 2020 TIGER block layer
(`census/reference/blocks/tl_2020_13_tabblock20.zip`, attributes only) and the
P.L. 94-171 block populations (`census/reference/blocks`), by
`_shortage.read_block_county_subdivisions`, which repeats them on every
transform run.

| Check | Result |
|-------|--------|
| TIGER and API cover the same CCDs | Yes: 586 GEOIDs each, identical sets; every API `NAME` starts with the TIGER `NAMELSAD` |
| CCDs cover the 159 counties | Yes: every county of the counties dimension has 2 or more CCDs |
| Each 2020 block's interior point lies in exactly one CCD | Yes: 232,717 of 232,717 (shapely STRtree, `intersects`), none in two, none in none |
| The CCD is in the block's own county | Yes, all 232,717 |
| Blocks tile each CCD exactly | Yes: for all 586 CCDs the sum of the blocks' `ALAND20` and `AWATER20` equals the CCD's `ALAND` and `AWATER` to the square meter. Blocks per CCD: 41 to 7,007 (median 245.5) |
| Each CCD's blocks add up to its published population | Yes: all 586 equal `P1_001N` (the blocks' P1_001N from `census/reference/blocks`, split as in the HRSA atoms), total 10,711,908 |
| Every HRSA subdivision code is a 2020 CCD of its component's county | Yes: all 14 HPSA components (7 designations: primary care 6, dental 1; 13 distinct codes) and all 22 MUA components (15 designations), HRSA's names matching the CCD names |

Run time about 8 seconds; peak memory about 0.4 GB.

### Vintage check: HRSA's codes are 2010 and 2020 codes alike

HRSA's files do not state which census vintage their subdivision codes use, and
every Georgia subdivision designation dates from 1978-1999 (the MUA ones were
last updated in 1994, or withdrawn in 2016 and 2018). Checked against the
TIGER/Line 2010 county subdivisions
(https://www2.census.gov/geo/tiger/TIGER2010/COUSUB/2010/tl_2010_13_cousub10.zip)
and the Census Bureau's 2020-to-2010 county subdivision relationship file
(https://www2.census.gov/geo/docs/maps-data/data/rel2020/cousub/tab20_cousub20_cousub10_natl.txt),
both retrieved 2026-10-28 and **not kept in bronze** (nothing reads them):

- Georgia had the same 586 CCD GEOIDs in 2010 and 2020: none added, dropped or
  recoded. So every HRSA code (36 components, 35 distinct CCDs) is a valid code
  in both vintages, and the code alone cannot say which vintage HRSA meant.
- Lines moved a little (boundary corrections): each 2020 CCD shares at least
  96.9% of its land with the same-coded 2010 CCD, 538 of 586 at least 99.9%.
  Among HRSA's 35 CCDs the largest changes are Buchanan (Haralson; MUA, active),
  which gained 9.0 km² (3.1% of its land) from Tallapoosa, Eldorado / Omega /
  Ty Ty (Tift; one MUA, withdrawn 2018), which traded land among themselves and
  with Tifton and Chula, and Marietta (Cobb; an HPSA low-income designation,
  withdrawn 2011), which gained 1.2 km² from Fair Oaks.
- In 2020 residents, placing each 2020 block by its interior point in the 2010
  lines instead of the 2020 lines (an approximation: 2020 blocks do not nest in
  2010 CCDs) moves 4,134 residents in 442 blocks statewide. For HRSA's CCDs:
  Buchanan 7,731 (2020 lines) vs 7,603 (2010 lines, -128), Marietta 126,473 vs
  126,389 (-84), Eldorado 3,554 vs 3,485 (-69, which Omega gains, +69, in the
  same designation), Ball Ground 11,721 vs 11,664 (-57); the other 31 are
  identical, Woodbine (the one HPSA geographic subdivision designation in
  effect since 2000) included.
- So the 2020 CCDs are used for every designation: exact for 2020 blocks, and
  within 128 residents of the 2010 lines for any HRSA CCD. The 1978-1999 lines
  the designations were drawn on are in neither file.

## ETL Considerations

- **Join on the 10-digit GEOID, never on a name.** Seven CCD names repeat in
  two counties, and two of them are HRSA's: Maysville (MUA `00718` is Jackson's,
  `1315791962`, not Banks's) and Lookout Mountain (HPSA `1139991309` is
  Walker's, `1329591810`, not Dade's). HRSA's `HPSA Geography Identification
  Number` / `MUA/P Area Code` are already the GEOID.
- **Read the zip with pyogrio** (`pyogrio.read_arrow("/vsizip/<path>")`, as
  `src/etl/education/school_zones/build_geometry_layers.py` does); the block
  layer can be read without geometry (`read_geometry=False`,
  `columns=[GEOID20, ALAND20, AWATER20, INTPTLAT20, INTPTLON20]`), which takes
  under a second. Both layers are NAD83 longitude/latitude, so the points and
  polygons need no reprojection.
- **Place blocks by interior point, not by polygon overlap.** 2020 blocks nest
  in CCDs; the interior point lies inside its block, so it lies in exactly one
  CCD. Overlap tests on polygons would pick up slivers along shared edges.
- `ALAND`/`AWATER` arrive as Int64 from the `.dbf`; the block layer's
  `ALAND20`/`AWATER20` likewise. `INTPTLAT`/`INTPTLON` are signed text: cast to
  Float64.
- `P1_001N` is text in the JSON: cast strictly; the 586 sum to 10,711,908.
  Fort Stewart CCD (Bryan) is a real 0.
- A CCD is weighted whole: a designation naming a CCD covers every resident of
  its blocks. The HRSA helper attributes each block's residents to the block's
  county, which is always the CCD's county (checked).
- `CLASSFP` is `Z5` on every row; a re-pull with minor civil divisions (any
  other class) would stop the helper.

## Gold Schema Classification

Reference only: nothing here is a gold column. The HRSA shortage-area topics
use it to compute their covered-resident counts.

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| GEOID | not_in_gold | — | Join key for HRSA subdivision components (`csd_geoid` in the helper) |
| geometry | not_in_gold | — | Contains each block's interior point (block-to-CCD assignment) |
| ALAND, AWATER | not_in_gold | — | Checks that the assigned blocks tile each CCD |
| STATEFP, COUNTYFP, COUSUBFP | not_in_gold | — | Components of GEOID (checked) |
| CLASSFP | not_in_gold | — | `Z5` pinned |
| NAME, NAMELSAD, LSAD, MTFCC, FUNCSTAT, COUSUBNS, INTPTLAT, INTPTLON | not_in_gold | — | Descriptive; names repeat across counties |
| CNECTAFP, NECTAFP, NCTADVFP | not_in_gold | — | Always NULL |
| P1_001N (JSON) | not_in_gold | — | Check: each CCD's blocks add up to it |
| NAME, state, county, county subdivision (JSON) | not_in_gold | — | GEOID components and label |

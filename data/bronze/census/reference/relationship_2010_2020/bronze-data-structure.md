# relationship_2010_2020 — Bronze Data Structure

> **Reference source, not a fact topic.** This bronze holds the Census Bureau's
> 2010-to-2020 tract and block relationship files for Georgia. It feeds no gold
> topic of its own: the HRSA shortage-area transforms
> (`health/hrsa/hpsa_designations`, `health/hrsa/mua_designations`) read it to
> weight designations that name 2010 census tracts by 2020 Census population
> (`src/etl/health/CLAUDE.md`, "Shortage areas").
> `census/reference/relationship_2010_2020` is a `retired: true` bronze-only
> tombstone in `topic-status.yaml`, like `census/reference/blocks`.

## Overview

- Topic: relationship_2010_2020
- Source: U.S. Census Bureau, 2020 Census geographic relationship files (rel2020)
- Files: 2 data files, one vintage pair (2010 Census geography to 2020 Census geography):
  1. `tab20_tract20_tract10_st13.txt`: 2020 Census Tract to 2010 Census Tract Relationship File, Georgia. 3,719 rows.
  2. `TAB2010_TAB2020_ST13.zip`: 2010 Tabulation Block to 2020 Tabulation Block Relationship File, Georgia. One member, `tab2010_tab2020_st13_ga.txt` (24.1 MB, dated 2020-12-04 in the archive), 346,508 rows.
- Format: pipe-delimited (`|`) text, UTF-8 **with a byte-order mark**, LF line endings, one header row, no quoting, no trailer. Empty fields are empty strings.
- Unreadable files: none (but see ETL Considerations: `read_bronze_file` reads both as a single column).
- Year representation: none in the data. The two vintages are in the column names (`_10` / `_2010` and `_20` / `_2020`). Static reference; no year grain.
- Filename-to-data year offset: no year column to compare.
- Detail levels: tract-part (2020 tract x 2010 tract overlap) and block-part (2010 block x 2020 block overlap). Every 2020 geography is in Georgia; a few 2010 geographies are in North Carolina and South Carolina (boundary corrections).
- Percentage scale: none. All measures are areas in square meters (integers).
- Checksums generated: 2026-10-28

## Source Provenance

From `_provenance.md` in this directory:

- **Source URL**:
  - `tab20_tract20_tract10_st13.txt`: https://www2.census.gov/geo/docs/maps-data/data/rel2020/tract/tab20_tract20_tract10_st13.txt
  - `TAB2010_TAB2020_ST13.zip`: https://www2.census.gov/geo/docs/maps-data/data/rel2020/t10t20/TAB2010_TAB2020_ST13.zip
  - Landing page: https://www.census.gov/geographies/reference-files/time-series/geo/relationship-files.2020.html
- **Retrieved**: 2026-10-28 (UTC)
- **Method**: scripted fetch, `src/etl/census/reference/relationship_2010_2020/download.py` (re-runnable; skips existing files, `--force` re-downloads; paced 1 request/second). License: U.S. public domain (U.S. Census Bureau).

## File Checksums

Generated: 2026-10-28 (identical to the checksums in `_provenance.md`)

| File | SHA-256 |
|------|---------|
| TAB2010_TAB2020_ST13.zip | 51645dacd543ced66398e686d811bf9aa6ec1628ba02a358a54e0c5e11c6661f |
| tab20_tract20_tract10_st13.txt | 1de0de71b2915b5904c0ad35a674dd89c7a1e56d0bb1a40a635ae104136e7906 |

## Summary

Two crosswalks between 2010 and 2020 census geography for Georgia, each giving
the land and water area of every overlap:

- **Tract file**: one row per (2020 tract, 2010 tract) pair that overlaps, with
  each tract's full land and water area and the overlap's (`AREALAND_PART`,
  `AREAWATER_PART`). It answers "which 2020 tracts did this 2010 tract become,
  and how much of its area went to each".
- **Block file**: the same at tabulation-block level (`AREALAND_INT`,
  `AREAWATER_INT`). Because 2020 block populations are published
  (`census/reference/blocks`, built into
  `data/gold/education/_geometries/census_blocks_2020.parquet`), the block file
  turns area into population: it is what lets a 2010 tract carry a 2020 Census
  population.

Neither file carries population or any other measure; areas are the only numbers.

## Measure-Family Assessment

- **Families found**: 0 (reference only, no gold topic)
- **Verdict**: reference only, no gold topic. These files are a lookup consumed
  inside the HRSA shortage-area transforms; nothing here is published as a fact
  table.

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| none | (geographic relationship, not an event) | areas only: `AREALAND_*`, `AREAWATER_*` | none | none (reference only, no gold topic) |

## Eras

One era: the 2010-to-2020 relationship. The two files have different layouts
and are documented separately below. All columns are read as strings (see ETL
Considerations); areas are cast to integers for the statistics.

### File 1: `tab20_tract20_tract10_st13.txt` (tract relationship)

16 columns, 3,719 rows (3,720 lines including the header), sorted by
`GEOID_TRACT_20`. Grain: one row per (`GEOID_TRACT_20`, `GEOID_TRACT_10`); no
duplicate pairs.

| Column | Description |
|--------|-------------|
| OID_TRACT_20 | TIGER object id of the 2020 tract (13-16 digits). Internal to TIGER; not needed |
| GEOID_TRACT_20 | 2020 tract GEOID, 11 digits: state (2) + county (3) + tract (6). Always `13...` |
| NAMELSAD_TRACT_20 | 2020 tract name with legal/statistical area description, e.g. `Census Tract 9502.01` |
| AREALAND_TRACT_20 | Land area of the whole 2020 tract, m². Repeats on every row of that tract |
| AREAWATER_TRACT_20 | Water area of the whole 2020 tract, m² |
| MTFCC_TRACT_20 | MAF/TIGER feature class code; `G5020` (census tract) on every row |
| FUNCSTAT_TRACT_20 | Functional status; `S` (statistical entity) on every row |
| OID_TRACT_10 | TIGER object id of the 2010 tract. Not needed |
| GEOID_TRACT_10 | 2010 tract GEOID, 11 digits, same form as HRSA's pre-2020 tract codes. Three are out of state (`37...`, `45...`) |
| NAMELSAD_TRACT_10 | 2010 tract name, e.g. `Census Tract 9502` |
| AREALAND_TRACT_10 | Land area of the whole 2010 tract, m² |
| AREAWATER_TRACT_10 | Water area of the whole 2010 tract, m² |
| MTFCC_TRACT_10 | `G5020` on every row |
| FUNCSTAT_TRACT_10 | `S` on every row |
| AREALAND_PART | Land area of the overlap of this 2020 tract and this 2010 tract, m² |
| AREAWATER_PART | Water area of the overlap, m² |

#### Sample Data

`df.sample(5, seed=13)`:

| OID_TRACT_20 | GEOID_TRACT_20 | NAMELSAD_TRACT_20 | AREALAND_TRACT_20 | AREAWATER_TRACT_20 | MTFCC_TRACT_20 | FUNCSTAT_TRACT_20 | OID_TRACT_10 | GEOID_TRACT_10 | NAMELSAD_TRACT_10 | AREALAND_TRACT_10 | AREAWATER_TRACT_10 | MTFCC_TRACT_10 | FUNCSTAT_TRACT_10 | AREALAND_PART | AREAWATER_PART |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 207903262891813 | 13013180103 | Census Tract 1801.03 | 30505864 | 301769 | G5020 | S | 207403262883620 | 13013180105 | Census Tract 1801.05 | 16305387 | 64643 | G5020 | S | 56660 | 1875 |
| 20790361809640 | 13051001100 | Census Tract 11 | 1597180 | 0 | G5020 | S | 20740361809640 | 13051001100 | Census Tract 11 | 1583485 | 0 | G5020 | S | 1583485 | 0 |
| 2079015488082387 | 13127000104 | Census Tract 1.04 | 5871950 | 2339426 | G5020 | S | 20740374552525 | 13127000200 | Census Tract 2 | 12948443 | 679544 | G5020 | S | 96336 | 0 |
| 2079015482569306 | 13285960401 | Census Tract 9604.01 | 9755070 | 1394787 | G5020 | S | 207403718025280 | 13285960201 | Census Tract 9602.01 | 60539700 | 9859547 | G5020 | S | 0 | 59 |
| 2079091410588 | 13083040300 | Census Tract 403 | 104101182 | 220331 | G5020 | S | 2074091410588 | 13083040300 | Census Tract 403 | 103153188 | 220331 | G5020 | S | 103153188 | 220331 |

#### Statistics

Area columns cast to `Int64`; computed over rows, so a tract's own area counts
once per row it appears on.

| Column | Min | Median | Mean | Max | Zero rows |
|--------|----:|-------:|-----:|----:|----------:|
| AREALAND_TRACT_20 | 0 | 8,852,985 | 53,924,775 | 1,336,369,245 | 7 |
| AREAWATER_TRACT_20 | 0 | 89,156 | 1,697,987 | 276,442,175 | 588 |
| AREALAND_TRACT_10 | 0 | 15,369,256 | 71,939,756 | 1,336,061,220 | 9 |
| AREAWATER_TRACT_10 | 0 | 185,568 | 2,118,476 | 286,508,971 | 456 |
| AREALAND_PART | 0 | 4,610,038 | 40,195,276 | 1,335,931,025 | 146 |
| AREAWATER_PART | 0 | 29,099 | 1,188,155 | 274,625,271 | 1,148 |

Code columns: `GEOID_TRACT_20` 13001950100 to 13321950600 (always 11 digits);
`GEOID_TRACT_10` 13001950100 to 45053990100 (always 11 digits). No row has both
`AREALAND_PART` and `AREAWATER_PART` zero; 146 rows are water-only overlaps.

#### Null Counts

0 in every column (all 16).

#### Categorical Columns

| Column | Distinct Values |
|--------|----------------|
| MTFCC_TRACT_20 | `G5020` (3,719) |
| FUNCSTAT_TRACT_20 | `S` (3,719) |
| MTFCC_TRACT_10 | `G5020` (3,719) |
| FUNCSTAT_TRACT_10 | `S` (3,719) |
| NAMELSAD_TRACT_20 | 1,989 distinct names (`Census Tract N`); not unique statewide, the GEOID is the key |
| NAMELSAD_TRACT_10 | 1,263 distinct names |

#### Suppression Markers

None. Every area and code value is numeric text.

### File 2: `TAB2010_TAB2020_ST13.zip` member `tab2010_tab2020_st13_ga.txt` (block relationship)

18 columns, 346,508 rows (346,509 lines including the header). Grain: one row
per (2010 block, 2020 block) overlap; no duplicate pairs. The block GEOID is
`STATE + COUNTY + TRACT + BLK` (15 digits); the tract GEOID is the first 11.

| Column | Description |
|--------|-------------|
| STATE_2010 | 2010 state FIPS (2). `13` on 346,483 rows; `45` (SC) 18 and `37` (NC) 7 |
| COUNTY_2010 | 2010 county FIPS (3, zero-padded) |
| TRACT_2010 | 2010 tract code (6, zero-padded) |
| BLK_2010 | 2010 tabulation block number (4) |
| BLKSF_2010 | 2010 block suffix. Empty on every row |
| AREALAND_2010 | Land area of the whole 2010 block, m² |
| AREAWATER_2010 | Water area of the whole 2010 block, m² |
| BLOCK_PART_FLAG_O | `p` when the 2010 (originating) block is split, so this row is only part of it; empty otherwise |
| STATE_2020 | 2020 state FIPS; `13` on every row |
| COUNTY_2020 | 2020 county FIPS (3) |
| TRACT_2020 | 2020 tract code (6) |
| BLK_2020 | 2020 tabulation block number (4) |
| BLKSF_2020 | 2020 block suffix. Empty on every row |
| AREALAND_2020 | Land area of the whole 2020 block, m² |
| AREAWATER_2020 | Water area of the whole 2020 block, m² |
| BLOCK_PART_FLAG_R | `p` when the 2020 (relating) block is only partly within this 2010 block; empty otherwise |
| AREALAND_INT | Land area of the intersection of the two blocks, m² |
| AREAWATER_INT | Water area of the intersection, m² |

#### Sample Data

`df.sample(5, seed=13)` (empty fields shown as blank):

| STATE_2010 | COUNTY_2010 | TRACT_2010 | BLK_2010 | BLKSF_2010 | AREALAND_2010 | AREAWATER_2010 | BLOCK_PART_FLAG_O | STATE_2020 | COUNTY_2020 | TRACT_2020 | BLK_2020 | BLKSF_2020 | AREALAND_2020 | AREAWATER_2020 | BLOCK_PART_FLAG_R | AREALAND_INT | AREAWATER_INT |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 13 | 007 | 960100 | 1055 | | 251347 | 0 | | 13 | 007 | 960100 | 1036 | | 16012760 | 263986 | p | 251347 | 0 |
| 13 | 035 | 150200 | 3005 | | 11657 | 0 | | 13 | 035 | 150201 | 2010 | | 11657 | 0 | | 11657 | 0 |
| 13 | 147 | 960500 | 5003 | | 0 | 67106 | | 13 | 147 | 960501 | 1000 | | 6713 | 4648170 | p | 0 | 67106 |
| 13 | 299 | 950900 | 1008 | | 11169 | 0 | p | 13 | 299 | 950900 | 1000 | | 85497 | 0 | p | 4043 | 0 |
| 13 | 087 | 970200 | 1058 | | 2054936 | 0 | | 13 | 087 | 970200 | 1065 | | 2054936 | 0 | | 2054936 | 0 |

#### Statistics

| Column | Min | Median | Mean | Max | Zero rows |
|--------|----:|-------:|-----:|----:|----------:|
| AREALAND_2010 | 0 | 51,870 | 687,368 | 378,444,944 | 19,864 |
| AREAWATER_2010 | 0 | 0 | 23,138 | 148,166,105 | 278,549 |
| AREALAND_2020 | 0 | 122,944 | 1,127,531 | 605,794,725 | 9,767 |
| AREAWATER_2020 | 0 | 0 | 59,089 | 207,164,929 | 260,693 |
| AREALAND_INT | 0 | 33,672 | 431,407 | 378,366,055 | 20,807 |
| AREAWATER_INT | 0 | 0 | 12,752 | 148,166,105 | 291,795 |

Code columns: `COUNTY_2010` / `COUNTY_2020` 159 distinct each; `TRACT_2010`
000100 to 990100; `TRACT_2020` 000100 to 990000; `BLK_2010` 0001 to 8040;
`BLK_2020` 0001 to 6115. No row has both intersection areas zero.

#### Null Counts

| Column | Nulls (empty) |
|--------|--------------:|
| BLKSF_2010 | 346,508 (all) |
| BLKSF_2020 | 346,508 (all) |
| BLOCK_PART_FLAG_O | 254,214 |
| BLOCK_PART_FLAG_R | 172,757 |
| every other column | 0 |

#### Categorical Columns

| Column | Distinct Values |
|--------|----------------|
| BLOCK_PART_FLAG_O | `p` (92,294); empty (254,214) |
| BLOCK_PART_FLAG_R | `p` (173,751); empty (172,757) |
| STATE_2010 | `13` (346,483), `45` (18), `37` (7) |
| STATE_2020 | `13` (346,508) |

The flags agree with row multiplicity: `BLOCK_PART_FLAG_R` is `p` exactly when
the 2020 block appears on more than one row (173,751 rows). `BLOCK_PART_FLAG_O`
is `p` on all 92,279 rows of 2010 blocks that appear more than once, plus 15
single-row 2010 blocks whose areas do not sum back here: their remainder lies
in another state's 2020 block, so it is in that state's file.

#### Suppression Markers

None.

## Structural Checks (run 2026-10-28)

Run with polars against the files as served, the tracts dimension
(`data/gold/_dimensions/tracts.parquet`) and the 2020 block layer
(`data/gold/education/_geometries/census_blocks_2020.parquet`).

| Check | Result |
|-------|--------|
| Row counts | Tract file 3,719; block file 346,508 |
| Every 2020 tract in the tracts dimension appears in the tract file | Yes: 2,796 of 2,796, and the file has no 2020 tract outside the dimension. The block file's 2020 tracts are the same 2,796 |
| 2020 tract land area vs the dimension | `AREALAND_TRACT_20` / 2,589,988.11 matches `land_area_sq_mi` within 0.0005 sq mi (the dimension's 3-decimal rounding) for every tract |
| 2010 tracts in Georgia | **1,969** (159 counties), plus 3 out-of-state 2010 tracts that touch Georgia 2020 tracts: NC `37039930602` (14,731 m² of land in Fannin 2020 tracts 050100/050200) and SC `45053950300`, `45053990100` (water only, in Chatham) |
| 2010 tracts mapping to exactly one 2020 tract | **876** of 1,969 on any row; **910** counting only overlaps with land (`AREALAND_PART > 0`). Distribution of 2020 tracts per 2010 tract (any row): 1: 876, 2: 659, 3: 286, 4: 97, 5: 39, 6: 10, 8: 2 |
| 2020 tracts mapping to exactly one 2010 tract | 2,071 of 2,796 on any row; 2,156 counting land overlaps only |
| Codes valid in both vintages | 1,260 GEOIDs exist as both a 2010 and a 2020 tract. 662 are exactly 1:1 (one row each side, equal land area); 925 keep at least 99.9% of their land both ways; **335 kept the code but changed shape** |
| `AREALAND_PART` sums back to the tract's land area | **2020 side: yes, all 2,796 tracts, land and water exactly.** 2010 side: all 1,969 Georgia tracts except 3: `13111050100` (land 783 m² short) and `13051010605`, `13051990000` (water short); the missing parts lie in 2020 tracts of another state, so they are in that state's file. The out-of-state 2010 tracts sum only to their Georgia part, as expected |
| Block file vs tract file | Summing the block file's `AREALAND_INT` per (2010 tract, 2020 tract) reproduces the tract file's `AREALAND_PART` exactly for all 3,719 pairs; no pair is in one file and not the other |
| Block counts | 291,103 distinct 2010 blocks (291,086 in Georgia, the 2010 Census count; 17 NC/SC); 232,717 distinct 2020 blocks, exactly the 2020 block layer (none missing, none extra) |
| Block areas sum back | 2020 blocks: `AREALAND_INT` and `AREAWATER_INT` sum to `AREALAND_2020` / `AREAWATER_2020` for all 232,717. 2010 blocks: all but 20 (7 GA, 5 NC, 8 SC), each short by a part in another state's 2020 block. `AREALAND_2020` equals the block layer's `land_area_m2` for every block |
| 2020 population allocated to 2010 tracts by land share | Total 10,711,908 (the 2020 Census total): 10,711,907.4 in Georgia 2010 tracts, 0.6 in the NC tract, 0 in the SC tracts. 12 Georgia 2010 tracts get under one person, all `98xxxx` / `99xxxx` special-use and water tracts |
| Zero-land 2010 tracts | 5 (`13039990000`, `13051990000`, `13127990000`, `13179990000`, `13191990000`, all water); the same 5 codes are zero-land 2020 tracts |
| County lines | 94 tract-pair rows (82 with land) join a 2010 tract to a 2020 tract in another county: 2010-2020 county boundary corrections, the largest 2.0 km² (Hancock 2010 to Baldwin 2020). 933.5 residents (2020) live in 2010-tract parts that changed county |

## HRSA 2010 Tract Codes

The question this directory answers: HRSA's HPSA files
(`data/bronze/health/hrsa/hpsa_designations/BCD_HPSA_FCT_DET_{PC,DH,MH}.csv`,
snapshot 2026-10-24) list some tract components by codes that are not 2020
GEOIDs. Components counted: Georgia (`State and County Federal Information
Processing Standard Code` starting `13`), `HPSA Component Type Description` =
`Census Tract`, `HPSA Status` Designated or Proposed For Withdrawal. Codes are
`HPSA Geography Identification Number`, always 11 digits.

| File | Active GA tract components | Not a 2020 GEOID | In this file as a 2010 tract | Designations holding them |
|------|---------------------------:|-----------------:|-----------------------------:|--------------------------:|
| Primary care (PC) | 256 | 56 | 56 | 9 |
| Dental (DH) | 158 | 20 | 20 | 4 |
| Mental health (MH) | 48 | 12 | 12 | 1 |
| Distinct across the three | | **64** | **64 (all)** | |

**Every one of the 64 codes is a 2010 Georgia tract in this file.** None is
missing from the 2010 tract list.

**How much of each lies in a single 2020 tract** (largest share in one 2020
tract; land from `AREALAND_PART`, population from 2020 blocks allocated by land
share through the block file):

| Largest share in one 2020 tract | By land | By 2020 population |
|---------------------------------|--------:|-------------------:|
| 100% (wholly inside one 2020 tract) | 5 | 5 |
| 99% or more | 7 | 7 |
| 95% or more | 7 | 7 |
| under 50% (no 2020 tract holds half) | 3 | 5 |
| minimum | 35.2% (`13121010304`) | 32.9% (`13121010304`) |

The 5 whole ones: `13051000100`, `13051000900`, `13051001500`, `13051010605`
(merged into 2020 tracts `13051011700`, `13051011900`, `13051011800`) and
`13121008101` (into `13121008104`). The next two are `13051000300` (99.86% of
land, 99.999% of people in `13051011700`) and `13051010101` (99.1% / 99.8% in
`13051011800`). The other 57 were split. Number of 2020 tracts receiving land from
each of the 64 codes: 1 (5 codes), 2 (31), 3 (16), 4 (11), 5 (1). Land share is a poor stand-in for
population share in split tracts (e.g. `13103030202`: 86% of its land but 55% of
its people in one 2020 tract), so weight by blocks, not by `AREALAND_PART`.
Four of the 64 (`13089021814`, `13097080103`, `13135050304`,
`13135050431`) have land slivers (713 to 39,964 m²) in a neighboring county's
2020 tract, holding at most 7.7 residents each.

**The vintage is per designation, not per code.** Every active designation that
names a 2010-only code names no 2020-only code. Its other tract codes are ones
that exist in both vintages, so the whole designation is most likely a 2010
tract list (an inference from the codes; HRSA does not state the vintage):

| File | 2010-vintage designations | Their tract components | 2010-only codes | Codes valid in both vintages | of which changed shape |
|------|--------------------------:|-----------------------:|----------------:|-----------------------------:|-----------------------:|
| PC | 9 (counties 13051, 13089, 13103, 13121, 13135) | 194 of 256 | 56 | 138 | 59 |
| DH | 4 (13051, 13097, 13121) | 96 of 158 | 20 | 76 | 34 |
| MH | 1 (13121) | 48 of 48 | 12 | 36 | 14 |

The remaining tract designations (1 PC, 1 DH) carry 2020-only codes and no
2010-only ones. Reading each code by its own vintage (2020 GEOID as a 2020
tract, otherwise as a 2010 tract) instead of reading the whole designation as
2010 changes the population a designation covers by at most 148 residents
(PC `1137264384`: 76,793 as 2010 tracts, 76,941 by the per-code rule, with 84
residents counted twice when the parts are summed instead of unioned); most
designations differ by under 70. The effect on a county share is small, but the
per-designation rule is the one that matches the source and never double counts.

MUA (`data/bronze/health/hrsa/mua_designations/MUA_DET.csv`, same filter on
`MUA/P Area Code` and `MUA/P Status Description`): 240 active Georgia tract
components, 235 distinct codes, 50 not 2020 GEOIDs, all 50 in this file as 2010
tracts. 18 designations carry 2010-only codes (none with 2020-only codes), 1
carries 2020-only codes, and 7 carry only codes valid in both vintages (3 of
them include a code that changed shape), so their vintage cannot be told from
the codes. Some MUAs date from 1994; whether an older designation's codes were
re-issued as 2010 tracts is not something this file can show.

## ETL Considerations

1. **Do not read with `read_bronze_file` as-is.** It has no separator argument
   and calls `pl.read_csv` with the default comma, so both files come back as a
   single column whose name is the whole pipe-joined header (verified: 3,719 x 1
   and 346,508 x 1, with no read-loss warning). Read with polars directly:
   `pl.read_csv(path, separator="|", infer_schema=False)`, and for the zip,
   `zipfile.ZipFile(path).read("tab2010_tab2020_st13_ga.txt")` wrapped in
   `io.BytesIO` (or extract to `data/_scratch/` as `read_bronze_file` does). A
   `separator` pass-through in `src/utils/readers.py` is the alternative, not
   done here. Count raw lines for read-loss accounting: 3,719 and 346,508 data
   rows.
2. **BOM.** Both files start with `EF BB BF`. Polars strips it (first columns
   read as `OID_TRACT_20` and `STATE_2010`); Python's `csv` module with
   `encoding="utf-8"` does not (`﻿OID_TRACT_20`). Use `utf-8-sig` there.
3. **Read every column as a string.** `COUNTY_2010` (`001`), `TRACT_2010`
   (`000100`) and `BLK_2010` (`0001`) lose their leading zeros if inferred as
   integers. Cast only the area columns to `Int64`. Build GEOIDs by
   concatenation: tract = `STATE + COUNTY + TRACT` (11), block = tract + `BLK`
   (15), which matches `block_geoid` in the 2020 block layer and `tract_geoid`
   in the tracts dimension.
4. **Out-of-state 2010 geography.** 8 tract rows and 25 block rows have a NC or
   SC 2010 side. They carry at most 0.6 residents in total; a transform keyed on
   Georgia 2010 tracts can drop them, but should not assert that every 2010
   code starts with `13`.
5. **Area sums.** Use the 2020 side as the closed total: every 2020 tract and
   block sums exactly. A 2010 tract's parts can fall short of
   `AREALAND_TRACT_10` where land went to another state (3 Georgia tracts, at
   most 783 m² of land).
6. **How a shortage-area transform would use these files** (decided weighting:
   2020 Census population):
   - Per 2020 block part, the 2010 tract it lies in comes from the block file,
     and its 2020 population is `population` x `AREALAND_INT` /
     `AREALAND_2020` (population from `census/reference/blocks`, i.e. the
     block layer's `population`). Summed over a 2010 tract's parts, this is the
     2010 tract's 2020 population; over all parts it returns 10,711,908.
   - 16 populated 2020 blocks (139 residents) have zero land; each lies wholly
     in one 2010 tract, so give it the whole block (fall back to total area, or
     to the single matching part). 504 populated 2020 blocks (72,168 residents)
     have land in more than one 2010 tract; those are the only places the
     land-share split is an approximation.
   - Do not weight by the tract file's `AREALAND_PART` share; land and people
     are distributed differently inside split tracts (see the table above).
   - Decide the tract vintage per designation (`HPSA ID` / `MUA/P ID`): a
     designation with any code that is not a 2020 GEOID is read entirely as
     2010 tracts through the block file; otherwise its codes are 2020 tracts and
     need no crosswalk (population from the tracts dimension). For MUA
     designations whose codes all exist in both vintages, the vintage is a
     judgment call; reading them as 2020 matches the per-code rule.
   - Count a resident once per county, discipline and year: take the union of
     covered 2020 block parts across a county's designations (a resident in a
     2020 tract named by one designation and a 2010 tract named by another is
     still one resident). Summing designation populations double counts.
   - Attribute population to the county of the 2020 block (`COUNTY_2020`), the
     county whose 2020 population is the share's denominator, and keep only the
     parts in the designation component's county. County boundary corrections
     move 933.5 residents statewide between counties across vintages; for the
     64 HRSA codes, under 17.
7. **Static file.** The relationship is fixed for the 2010-2020 pair; it does
   not change with HRSA snapshots. Re-run the checks above only if the Census
   Bureau reissues the files (checksums would change).

## Gold Schema Classification

Reference only, no gold topic: no column is written to a gold fact or
dimension table. The roles below say how a consuming transform uses each
column.

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| GEOID_TRACT_20 | not_in_gold | — | Lookup key; joins `tract_geoid` in the tracts dimension |
| GEOID_TRACT_10 | not_in_gold | — | Lookup key; matches HRSA's pre-2020 tract codes |
| AREALAND_PART, AREAWATER_PART | not_in_gold | — | Overlap areas (m²); validation and a land-share fallback only |
| AREALAND_TRACT_20, AREAWATER_TRACT_20, AREALAND_TRACT_10, AREAWATER_TRACT_10 | not_in_gold | — | Whole-tract areas; checks |
| NAMELSAD_TRACT_20, NAMELSAD_TRACT_10 | not_in_gold | — | Labels; the tracts dimension holds `tract_name` |
| OID_TRACT_20, OID_TRACT_10, MTFCC_TRACT_20/10, FUNCSTAT_TRACT_20/10 | not_in_gold | — | TIGER internals / constants |
| STATE_2010, COUNTY_2010, TRACT_2010, BLK_2010 | not_in_gold | — | Concatenate to the 2010 block / tract GEOID |
| STATE_2020, COUNTY_2020, TRACT_2020, BLK_2020 | not_in_gold | — | Concatenate to the 2020 block / tract GEOID; `COUNTY_2020` assigns a part's county |
| AREALAND_INT, AREAWATER_INT | not_in_gold | — | Intersection areas (m²); `AREALAND_INT` / `AREALAND_2020` is the population weight |
| AREALAND_2010, AREAWATER_2010, AREALAND_2020, AREAWATER_2020 | not_in_gold | — | Whole-block areas; `AREALAND_2020` is the weight's denominator |
| BLOCK_PART_FLAG_O, BLOCK_PART_FLAG_R | not_in_gold | — | Split flags; redundant with row multiplicity |
| BLKSF_2010, BLKSF_2020 | not_in_gold | — | Empty on every row |

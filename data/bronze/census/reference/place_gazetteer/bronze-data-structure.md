# place_gazetteer — Bronze Data Structure

> Bronze-only reference source (`census/reference/place_gazetteer` is a `retired: true`
> tombstone in `topic-status.yaml`). It feeds the global `places` dimension
> (`data/gold/_dimensions/places.parquet`, built by
> `src/etl/build_places_dimension.py`), never a fact topic.

## Overview

- Topic: place_gazetteer (dimension source)
- Source: reference (U.S. Census Bureau, 2025 Gazetteer Files)
- Files: 1 file (`2025_gaz_place_13.txt`), pipe-delimited text
- Unreadable files: none
- Year representation: none in the rows; the 2025 Gazetteer is on January 1, 2025 boundaries, the boundaries PEP Vintage 2025 uses
- Detail levels: one row per Georgia place (incorporated places and census designated places)
- Percentage scale: none
- Checksums generated: 2026-11-13

## Source Provenance

Copied from `_provenance.md` (written by `src/etl/census/reference/place_gazetteer/download.py`).

- **Source URL**: `https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2025_Gazetteer/2025_gaz_place_13.txt` (record layout: https://www.census.gov/programs-surveys/geography/technical-documentation/records-layout/gaz-record-layouts.html)
- **Retrieved**: 2026-11-13
- **Method**: scripted fetch

## Summary

Land area, water area and an internal point (latitude, longitude) for each
Georgia place. The places dimension takes `ALAND_SQMI`, `INTPTLAT` and
`INTPTLONG` for the incorporated places PEP estimates; names, codes and
counties come from the PEP city and town files
(`data/bronze/census/pep/resident_population/`).

## Measure-Family Assessment

- **Families found**: 0 (reference attributes, not a fact table)
- **Verdict**: NOT A FACT TOPIC (dimension attributes only)

## Columns

| Column | Description |
|--------|-------------|
| USPS | State abbreviation (`GA`) |
| GEOID | 7-digit place code (state `13` + 5-digit place), the places dimension key |
| GEOIDFQ | Fully qualified GEOID (`1600000US` + GEOID) |
| ANSICODE | ANSI feature code |
| NAME | Name with legal/statistical suffix ("Atlanta city", "Evans CDP") |
| LSAD | Legal/statistical area description code: `25` city (429), `43` town (102), `57` CDP (138), `CG` consolidated government (1), `UG` unified government (3), `00` none (3: Macon-Bibb County and the two consolidated-city balances) |
| FUNCSTAT | `A` active government (536), `S` statistical (138 CDPs), `F` fictitious (2: the balances) |
| ALAND, AWATER | Land and water area, square meters |
| ALAND_SQMI, AWATER_SQMI | Land and water area, square miles |
| INTPTLAT, INTPTLONG | Internal point, decimal degrees (WGS84) |

## Data Profile

## File Checksums

Generated: 2026-11-13

| File | SHA-256 |
|------|---------|
| 2025_gaz_place_13.txt | 068f4f5b253764a0cb26c2985d3b07c8fb41831e0a9c08cede7de763ed27111e |

#### `2025_gaz_place_13.txt`: sample (5 Georgia rows, selected columns)

| GEOID   | NAME          | LSAD | FUNCSTAT | ALAND_SQMI | AWATER_SQMI | INTPTLAT  | INTPTLONG  |
|---------|---------------|------|----------|------------|-------------|-----------|------------|
| 1369728 | Seville CDP   | 57   | S        | 0.85       | 0.012       | 31.960953 | -83.600641 |
| 1364596 | Remerton city | 25   | A        | 0.204      | 0.          | 30.843788 | -83.308928 |
| 1309544 | Bowdon city   | 25   | A        | 3.399      | 0.          | 33.537837 | -85.253976 |
| 1364680 | Rentz city    | 25   | A        | 1.05       | 0.007       | 32.382887 | -82.991818 |
| 1316656 | Clayton city  | 25   | A        | 3.399      | 0.004       | 34.876633 | -83.403256 |

#### `2025_gaz_place_13.txt`: describe (Georgia rows; strings cast to numbers where numeric)

| statistic  | GEOID        | NAME           | LSAD | FUNCSTAT | ALAND_SQMI | AWATER_SQMI | INTPTLAT  | INTPTLONG  |
|------------|--------------|----------------|------|----------|------------|-------------|-----------|------------|
| count      | 676.0        | 676            | 676  | 676      | 676.0      | 676.0       | 676.0     | 676.0      |
| null_count | 0.0          | 0              | 0    | 0        | 0.0        | 0.0         | 0.0       | 0.0        |
| mean       | 1.3433e6     | null           | null | null     | 8.865095   | 0.192348    | 32.911688 | -83.561469 |
| std        | 24607.713265 | null           | null | null     | 28.890638  | 0.854492    | 1.170451  | 1.09033    |
| min        | 1.300184e6   | Abbeville city | 00   | A        | 0.12       | 0.0         | 30.681515 | -85.50965  |
| 25%        | 1.32194e6    | null           | null | null     | 1.501      | 0.005       | 31.95609  | -84.381047 |
| 50%        | 1.343892e6   | null           | null | null     | 3.091      | 0.02        | 33.016694 | -83.723554 |
| 75%        | 1.364876e6   | null           | null | null     | 6.602      | 0.074       | 33.860224 | -82.795436 |
| max        | 1.385128e6   | Zebulon city   | UG   | S        | 420.407    | 10.702      | 34.984996 | -80.855904 |

#### `2025_gaz_place_13.txt`: null counts (Georgia rows: 676)

| GEOID | NAME | LSAD | FUNCSTAT | ALAND_SQMI | AWATER_SQMI | INTPTLAT | INTPTLONG |
|-------|------|------|----------|------------|-------------|----------|-----------|
| 0     | 0    | 0    | 0        | 0          | 0           | 0        | 0         |

## Categorical Columns

| Column | Distinct values |
|--------|----------------|
| LSAD | `00` (3), `25` (429), `43` (102), `57` (138), `CG` (1), `UG` (3) |
| FUNCSTAT | `A` (536), `F` (2), `S` (138) |

## Suppression Markers

None. `AWATER_SQMI` prints `0.` for no water (casts to 0.0).

## ETL Considerations

- Pipe-delimited in 2025 (earlier Gazetteer years were tab-delimited); strip
  header names.
- Keep `GEOID` as a string. 676 places; the 538 with `FUNCSTAT` `A` or `F`
  and LSAD other than `57` are the incorporated places (plus balances) PEP
  estimates. Every Vintage 2025 PEP place (SUMLEV 162) must match a row
  here; the dimension build asserts it.
- Places that dissolved before 2025 (in the 2000s and 2010s PEP files only)
  have no Gazetteer row; their land area and point stay NULL.

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| GEOID | dimension_attribute | place_fips | join key to the PEP place rows |
| ALAND_SQMI | dimension_attribute | land_area_sq_mi | |
| INTPTLAT, INTPTLONG | dimension_attribute | latitude, longitude | |
| USPS, GEOIDFQ, ANSICODE, NAME, LSAD, FUNCSTAT, ALAND, AWATER, AWATER_SQMI | not_in_gold | — | names and types come from the PEP files; LSAD/FUNCSTAT used to check the match |

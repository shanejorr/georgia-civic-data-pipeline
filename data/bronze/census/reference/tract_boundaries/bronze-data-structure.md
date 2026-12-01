# census/reference/tract_boundaries — Bronze Data Structure

> **Reference source, not a fact topic.** This bronze feeds
> `data/gold/education/_geometries/census_tract_boundaries.parquet` via
> `src/etl/education/school_zones/build_geometry_layers.py` (the school
> attendance-zone lookup and zone x tract crosswalk). `census/reference/tract_boundaries`
> is a `retired: true` bronze-only tombstone in `topic-status.yaml`.

## Overview

- Source: U.S. Census Bureau TIGER/Line **2020** census tracts, Georgia — the
  same 2020 vintage as the tracts dimension (built from `census/reference/tracts`).
- Files: 1 zipped shapefile, 2,796 polygons.
- Coordinates: NAD83 (EPSG:4269) longitude/latitude.
- Checksums generated: 2026-09-28

## Source Provenance

Scripted fetch — `src/etl/census/reference/tract_boundaries/download.py`.
Full URL in `_provenance.md`. License: U.S. public domain (U.S. Census Bureau).

## File Structure

| File | Rows | Grain / key |
|------|-----:|-------------|
| `tl_2020_13_tract.zip` | 2,796 | one polygon per tract; `GEOID` (11-digit) = the tracts dimension's `tract_geoid` (the build asserts the two sets are identical) |

## File Checksums

Generated: 2026-09-28

| File | SHA-256 |
|------|---------|
| tl_2020_13_tract.zip | f792710a3e2955c6fb9a486e00df08a9761c57a9d5d2f418dcf1650ac1e71c87 |

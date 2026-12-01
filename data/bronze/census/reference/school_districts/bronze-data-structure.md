# census/reference/school_districts — Bronze Data Structure

> **Reference source, not a fact topic.** This bronze feeds the school
> attendance-zone geometry layers (`data/gold/education/_geometries/school_district_boundaries.parquet`)
> via `src/etl/education/school_zones/build_geometry_layers.py`. It never gets
> its own gold topic: `census/reference/school_districts` is a `retired: true`
> bronze-only tombstone in `topic-status.yaml` (same pattern as
> `census/reference/tracts`), so `/next-topic` and the pipeline skills never
> pick it up.

## Overview

- Source: U.S. Census Bureau TIGER/Line **2025** school district shapefiles for
  Georgia (state FIPS 13), the latest vintage published on 2026-09-27.
- Files: 3 zipped shapefiles (unified, elementary-only, secondary-only).
- Coordinates: NAD83 (EPSG:4269) longitude/latitude.
- Checksums generated: 2026-09-28

## Source Provenance

Scripted fetch — `src/etl/census/reference/school_districts/download.py`
(re-runnable; skips existing files, `--force` re-downloads). Full URLs in
`_provenance.md`. License: U.S. public domain (U.S. Census Bureau).

## File Structure

| File | Features | Notes |
|------|---------:|-------|
| `tl_2025_13_unsd.zip` | 181 | Unified districts, grades PK-12. 180 match the standard districts one-to-one through `GEOID[2:]` = districts dimension `district_census_id`; the 181st is Fort Stewart School District (`SDTYP = B`, a Department of Defense district). |
| `tl_2025_13_elsd.zip` | 1 | Fort Benning Schools (`GEOID 1300002`, grades KG-08, `SDTYP = B`, DoDEA). |
| `tl_2025_13_scsd.zip` | 2 | `1313053` Chattahoochee County for Fort Benning and `1313215` Muscogee County for Fort Benning (grades 09-12): territory where those two standard districts serve only high school. |

Key fields: `GEOID` (7-digit NCES LEA id = `13` + 5-digit LEA code), `NAME`,
`LOGRADE`/`HIGRADE`, `SDTYP` (`B` = DoDEA), `ALAND`/`AWATER` (m²).

## File Checksums

Generated: 2026-09-28

| File | SHA-256 |
|------|---------|
| tl_2025_13_elsd.zip | b2997cbd5335fcba7c1ee803e7285d9340c26ec15948c693a601263a03662425 |
| tl_2025_13_scsd.zip | 7cf6887506fd95bc569751d017bf921a4cbae491b226f2a6dc4ad4050c3c65ba |
| tl_2025_13_unsd.zip | 61b753e50c5f9fcab022014fc24833f40a51cf97e3a26e02e1f9a59ef9343f02 |

## ETL Considerations

1. `district_code` comes from the districts dimension (`district_census_id` = `GEOID[2:]`).
2. The two secondary-only pieces become `secondary_extension` rows of the serving
   district: a high-school zone may cover them, an elementary or middle zone may not.
3. DoDEA pieces become `dodea` rows with no `district_code`.
4. NAD83 is relabeled as OGC:CRS84 without a datum shift (about 1 m in Georgia).

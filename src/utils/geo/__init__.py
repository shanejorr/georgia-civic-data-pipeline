"""Shared geometry I/O, export, CRS, and check helpers.

Used by the school attendance-zone ETL (``src/etl/education/school_zones/``)
and by the API's geometry routes, so a zone file is written, exported, and
validated by exactly one code path. Keep this package light: it imports only
shapely, pyproj, pyarrow, and polars at module level. pyogrio (GDAL) is
imported lazily inside the functions that read or write shapefiles, and the
digitizing toolkit lives in the ETL tree, not here.

Modules:

- :mod:`src.utils.geo.geoparquet` — deterministic GeoParquet 1.1 read/write.
- :mod:`src.utils.geo.crs` — reprojection and equal-area measurements.
- :mod:`src.utils.geo.export` — GeoJSON / shapefile / GeoParquet exports and
  the documented 10-character shapefile field mapping.
- :mod:`src.utils.geo.checks` — validity and containment checks.
"""

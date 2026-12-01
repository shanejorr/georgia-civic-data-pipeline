"""Deterministic GeoParquet 1.1 reading and writing.

A geometry table is held in memory as a pair: a polars DataFrame of attribute
columns and a numpy array of shapely geometries, row-aligned. On disk it is a
Parquet file with one WKB ``geometry`` column (ISO WKB, little-endian, 2D) and
the GeoParquet ``geo`` file metadata:

    {"version": "1.1.0", "primary_column": "geometry",
     "columns": {"geometry": {"encoding": "WKB", "geometry_types": [...],
                              "crs": <OGC:CRS84 PROJJSON>, "bbox": [...],
                              "edges": "planar",
                              "orientation": "counterclockwise"}}}

The CRS is written as OGC:CRS84 so axis order is unambiguous (longitude
first). Writing is byte-deterministic for identical input: rows are sorted by
the caller-supplied keys, polygons are oriented counterclockwise, the metadata
JSON is serialized with sorted keys, and the Parquet writer settings are
fixed. The flat ``bbox_*`` columns some tables carry are ordinary columns, not
a GeoParquet ``covering`` (which requires a struct column).

DuckDB reads these files with ``read_parquet`` and needs no spatial extension:
the ``geometry`` column is a plain BLOB.
"""

from __future__ import annotations

import io
import json
from pathlib import Path

import numpy as np
import polars as pl
import pyarrow as pa
import pyarrow.parquet as pq
import shapely

from src.utils.geo.crs import crs84_projjson

GEOMETRY_COLUMN = "geometry"
GEO_METADATA_KEY = b"geo"
GEOPARQUET_VERSION = "1.1.0"

# Fixed writer settings: changing any of these changes every file's bytes.
_WRITE_OPTIONS = {
    "compression": "zstd",
    "compression_level": 9,
    "use_dictionary": True,
    "write_statistics": True,
    "row_group_size": 64_000,
}


class GeoParquetError(ValueError):
    """Raised for a malformed or unexpected GeoParquet file."""


def geometry_type_names(geoms: np.ndarray) -> list[str]:
    """Sorted distinct geometry type names present (``[]`` when empty)."""
    return sorted({g.geom_type for g in geoms if g is not None})


def _bbox(geoms: np.ndarray) -> list[float]:
    if len(geoms) == 0:
        return []
    xmin, ymin, xmax, ymax = shapely.total_bounds(geoms)
    return [float(xmin), float(ymin), float(xmax), float(ymax)]


def geo_metadata(geoms: np.ndarray, geometry_types: list[str] | None = None) -> dict:
    """Build the GeoParquet ``geo`` metadata dict for ``geoms``."""
    return {
        "version": GEOPARQUET_VERSION,
        "primary_column": GEOMETRY_COLUMN,
        "columns": {
            GEOMETRY_COLUMN: {
                "encoding": "WKB",
                "geometry_types": geometry_types or geometry_type_names(geoms),
                "crs": crs84_projjson(),
                "bbox": _bbox(geoms),
                "edges": "planar",
                "orientation": "counterclockwise",
            }
        },
    }


def _sorted(
    df: pl.DataFrame, geoms: np.ndarray, sort_by: list[str] | None
) -> tuple[pl.DataFrame, np.ndarray]:
    if not sort_by:
        return df, geoms
    order = (
        df.with_row_index("__row")
        .sort(sort_by, nulls_last=True, maintain_order=True)["__row"]
        .to_numpy()
    )
    return df[order.tolist()], geoms[order]


def to_arrow(
    df: pl.DataFrame,
    geoms: np.ndarray,
    *,
    sort_by: list[str] | None = None,
    geometry_types: list[str] | None = None,
    metadata: dict[str, str] | None = None,
) -> pa.Table:
    """Assemble the Arrow table (attributes + WKB geometry + ``geo`` metadata,
    plus any extra file ``metadata`` key/value strings, e.g. a ``note``)."""
    if df.height != len(geoms):
        raise GeoParquetError(
            f"attribute rows ({df.height}) and geometries ({len(geoms)}) differ"
        )
    if GEOMETRY_COLUMN in df.columns:
        raise GeoParquetError(
            f"attribute frame already has a {GEOMETRY_COLUMN!r} column"
        )
    geoms = np.asarray(geoms, dtype=object)
    df, geoms = _sorted(df, geoms, sort_by)
    oriented = shapely.orient_polygons(geoms, exterior_cw=False)
    wkb = shapely.to_wkb(oriented, output_dimension=2, byte_order=1, flavor="iso")
    table = df.to_arrow()
    # polars emits large_string; plain string keeps the files readable by
    # every GeoParquet consumer and does not change the stored Parquet type.
    table = table.cast(
        pa.schema(
            [
                pa.field(f.name, pa.string()) if pa.types.is_large_string(f.type) else f
                for f in table.schema
            ]
        )
    )
    table = table.append_column(GEOMETRY_COLUMN, pa.array(list(wkb), type=pa.binary()))
    meta = json.dumps(geo_metadata(oriented, geometry_types), sort_keys=True)
    extra = {k.encode(): v.encode() for k, v in sorted((metadata or {}).items())}
    if GEO_METADATA_KEY in extra:
        raise GeoParquetError("extra metadata may not replace the 'geo' key")
    return table.replace_schema_metadata({GEO_METADATA_KEY: meta.encode(), **extra})


def write_geoparquet(
    df: pl.DataFrame,
    geoms: np.ndarray,
    path: Path | io.BytesIO,
    *,
    sort_by: list[str] | None = None,
    geometry_types: list[str] | None = None,
    metadata: dict[str, str] | None = None,
) -> None:
    """Write attributes + geometries as a deterministic GeoParquet 1.1 file."""
    table = to_arrow(
        df, geoms, sort_by=sort_by, geometry_types=geometry_types, metadata=metadata
    )
    if isinstance(path, Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        pq.write_table(table, str(path), **_WRITE_OPTIONS)
    else:
        pq.write_table(table, path, **_WRITE_OPTIONS)


def geoparquet_bytes(
    df: pl.DataFrame,
    geoms: np.ndarray,
    *,
    sort_by: list[str] | None = None,
    metadata: dict[str, str] | None = None,
) -> bytes:
    """The GeoParquet file as bytes (for HTTP downloads)."""
    buf = io.BytesIO()
    write_geoparquet(df, geoms, buf, sort_by=sort_by, metadata=metadata)
    return buf.getvalue()


def read_geo_metadata(source) -> dict:
    """Return the parsed ``geo`` metadata of a GeoParquet file or buffer."""
    meta = pq.read_schema(source).metadata or {}
    raw = meta.get(GEO_METADATA_KEY)
    if raw is None:
        raise GeoParquetError("file has no GeoParquet 'geo' metadata")
    return json.loads(raw)


def check_geo_metadata(geo: dict) -> None:
    """Raise unless the metadata declares WKB lon/lat geometry we can trust."""
    col = geo.get("columns", {}).get(geo.get("primary_column", ""), {})
    if col.get("encoding") != "WKB":
        raise GeoParquetError(f"unexpected geometry encoding {col.get('encoding')!r}")
    crs = col.get("crs")
    # Absent CRS means OGC:CRS84 by the GeoParquet spec.
    if crs is not None:
        ident = crs.get("id", {}) if isinstance(crs, dict) else {}
        if (ident.get("authority"), str(ident.get("code"))) not in {
            ("OGC", "CRS84"),
            ("EPSG", "4326"),
        }:
            raise GeoParquetError(
                f"unexpected CRS {ident or crs!r}; expected OGC:CRS84"
            )


def from_arrow(table: pa.Table) -> tuple[pl.DataFrame, np.ndarray]:
    """Split an Arrow table with a WKB geometry column into (attributes, geoms)."""
    if GEOMETRY_COLUMN not in table.column_names:
        raise GeoParquetError(f"no {GEOMETRY_COLUMN!r} column")
    wkb = table.column(GEOMETRY_COLUMN).to_numpy(zero_copy_only=False)
    geoms = shapely.from_wkb(wkb)
    attrs = pl.from_arrow(table.drop_columns([GEOMETRY_COLUMN]))
    if isinstance(attrs, pl.Series):  # single attribute column
        attrs = attrs.to_frame()
    return attrs, geoms


def read_geoparquet(
    source, columns: list[str] | None = None
) -> tuple[pl.DataFrame, np.ndarray]:
    """Read a GeoParquet file (path, buffer, or file object) into (attrs, geoms)."""
    if isinstance(source, Path):
        source = str(source)
    check_geo_metadata(read_geo_metadata(source))
    if isinstance(source, io.BytesIO):
        source.seek(0)
    cols = None if columns is None else [*columns, GEOMETRY_COLUMN]
    # Read the one file as-is: a path under ``year=YYYY/`` must not be
    # rediscovered as a hive partition (it would add a second ``year``).
    table = pq.ParquetFile(source).read(columns=cols)
    return from_arrow(table)

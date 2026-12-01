"""GeoJSON, shapefile, and GeoParquet exports of a geometry table.

One export path serves both the API's download formats and the geometry
validator, which re-reads a shapefile written here to prove the writer keeps
coordinates in longitude/latitude order and the attributes intact.

Shapefile field names are limited to 10 characters by the dBASE format.
:data:`SHAPEFILE_FIELD_MAP` is the one documented mapping from column names
to shapefile field names; the API serves it on the zones ``/schema`` route.
A column of 10 characters or fewer that is not in the map keeps its name; a
longer column that is not in the map is an error, so the map cannot fall out
of date silently. dBASE text fields also hold at most 254 bytes, so a longer
value (a long ``boundary_vintage`` or source URL) is cut in the shapefile only:
at a UTF-8 character boundary, to at most 251 bytes followed by ``...``
(:data:`SHAPEFILE_TEXT_NOTE`, served on ``/schema``). GeoJSON and GeoParquet
carry the full text.

An export may carry a ``note`` (the zones' "not an official enrollment
determination" disclaimer): a top-level ``note`` member of the GeoJSON
FeatureCollection (a foreign member, which RFC 7946 allows), a ``note`` key in
the GeoParquet file metadata, and the head of the ``README.txt`` that every
shapefile zip carries (with the field-name map and the text limit).
"""

from __future__ import annotations

import datetime as dt
import io
import json
import math
import tempfile
import zipfile
from pathlib import Path

import numpy as np
import polars as pl
import shapely

from src.utils.geo.geoparquet import geoparquet_bytes

SHAPEFILE_FIELD_MAP: dict[str, str] = {
    "year": "year",
    "district_code": "dist_code",
    "school_code": "schl_code",
    "zone_level": "zone_lvl",
    "grade_low": "grade_lo",
    "grade_high": "grade_hi",
    "source_school_name": "src_name",
    "method": "method",
    "accuracy_class": "accuracy",
    "positional_rmse_m": "rmse_m",
    "boundary_vintage": "bnd_vntg",
    "currency_status": "currency",
    "source_url": "src_url",
    "source_publisher": "src_pub",
    "retrieved_on": "retrieved",
    "currency_note": "curr_note",
    "area_sq_mi": "area_sqmi",
    "bbox_xmin": "bbox_xmin",
    "bbox_ymin": "bbox_ymin",
    "bbox_xmax": "bbox_xmax",
    "bbox_ymax": "bbox_ymax",
    "school_name": "schl_name",
    "district_name": "dist_name",
    "nces_school_id": "nces_schid",
    "nces_lea_id": "nces_lea",
    "district_census_id": "dist_cenid",
    "tiger_geoid": "tgr_geoid",
    "tiger_vintage": "tgr_vntg",
    "boundary_type": "bnd_type",
    "tract_geoid": "tract_id",
    "county_fips": "cnty_fips",
    "land_area_sq_mi": "land_sqmi",
}

DBF_MAX_FIELD_NAME = 10
DBF_MAX_TEXT = 254  # bytes, in the UTF-8 the shapefiles are written in
TRUNCATION_MARK = "..."
_ZIP_EPOCH = (1980, 1, 1, 0, 0, 0)
README_NAME = "README.txt"

SHAPEFILE_TEXT_NOTE = (
    "dBASE text fields hold at most 254 bytes (UTF-8). A longer value (a long "
    "boundary_vintage or source_url) is cut in the shapefile only, at a "
    "character boundary, to at most 251 bytes followed by '...'. GeoJSON, "
    "GeoParquet and json carry the full text; currency_note always fits."
)


class ExportError(ValueError):
    """Raised when a table cannot be exported as requested."""


def shapefile_field_name(column: str) -> str:
    """The shapefile field name for ``column`` (see :data:`SHAPEFILE_FIELD_MAP`)."""
    if column in SHAPEFILE_FIELD_MAP:
        return SHAPEFILE_FIELD_MAP[column]
    if len(column) <= DBF_MAX_FIELD_NAME:
        return column
    raise ExportError(
        f"column {column!r} has no shapefile field name; add it to SHAPEFILE_FIELD_MAP"
    )


def dbf_text(value: str) -> str:
    """``value`` as a dBASE text field holds it: unchanged when it fits in
    :data:`DBF_MAX_TEXT` UTF-8 bytes, else cut at a character boundary and
    ended with :data:`TRUNCATION_MARK` (the whole within the limit)."""
    data = value.encode("utf-8")
    if len(data) <= DBF_MAX_TEXT:
        return value
    keep = DBF_MAX_TEXT - len(TRUNCATION_MARK.encode("utf-8"))
    return data[:keep].decode("utf-8", errors="ignore") + TRUNCATION_MARK


def _json_value(v):
    if isinstance(v, (dt.date, dt.datetime)):
        return v.isoformat()
    if isinstance(v, float) and not math.isfinite(v):
        return None
    return v


def geojson_bytes(
    df: pl.DataFrame, geoms: np.ndarray, *, note: str | None = None
) -> bytes:
    """An RFC 7946 FeatureCollection (lon/lat, counterclockwise exteriors).

    ``note``, when given, is a top-level ``note`` member (an RFC 7946 foreign
    member) ahead of the features."""
    if df.height != len(geoms):
        raise ExportError("attribute rows and geometries differ in length")
    oriented = shapely.orient_polygons(
        np.asarray(geoms, dtype=object), exterior_cw=False
    )
    geom_json = shapely.to_geojson(oriented)
    parts = []
    for props, gj in zip(df.iter_rows(named=True), geom_json, strict=True):
        props_json = json.dumps(
            {k: _json_value(v) for k, v in props.items()}, ensure_ascii=False
        )
        parts.append(
            '{"type":"Feature","properties":'
            + props_json
            + ',"geometry":'
            + (gj if gj is not None else "null")
            + "}"
        )
    head = '{"type":"FeatureCollection",'
    if note:
        head += '"note":' + json.dumps(note, ensure_ascii=False) + ","
    return (head + '"features":[' + ",".join(parts) + "]}").encode()


def _dbf_columns(df: pl.DataFrame) -> tuple[list[str], list[np.ndarray]]:
    names: list[str] = []
    arrays: list[np.ndarray] = []
    seen: dict[str, str] = {}
    for col in df.columns:
        field = shapefile_field_name(col)
        if field in seen:
            raise ExportError(
                f"shapefile field {field!r} used by {seen[field]!r} and {col!r}"
            )
        seen[field] = col
        s = df[col]
        if s.dtype == pl.Utf8:
            arr = np.array(
                [None if v is None else dbf_text(v) for v in s.to_list()],
                dtype=object,
            )
        elif s.dtype == pl.Date:
            arr = np.array(
                [None if v is None else v.isoformat() for v in s.to_list()],
                dtype=object,
            )
        elif s.dtype == pl.Boolean:
            arr = np.array(
                [None if v is None else int(v) for v in s.to_list()], dtype=object
            )
        elif s.dtype.is_integer():
            arr = s.cast(pl.Int64).to_numpy()
        elif s.dtype.is_float():
            arr = s.cast(pl.Float64).to_numpy()
        else:
            raise ExportError(f"column {col!r} has unsupported dtype {s.dtype}")
        names.append(field)
        arrays.append(arr)
    return names, arrays


def write_shapefile(
    path: Path, df: pl.DataFrame, geoms: np.ndarray, layer: str
) -> None:
    """Write one shapefile layer (``path`` is the ``.shp``) in EPSG:4326."""
    import pyogrio.raw  # lazy: GDAL is only needed for shapefile I/O

    names, arrays = _dbf_columns(df)
    wkb = shapely.to_wkb(
        shapely.orient_polygons(np.asarray(geoms, dtype=object), exterior_cw=False),
        output_dimension=2,
        byte_order=1,
        flavor="iso",
    )
    pyogrio.raw.write(
        str(path),
        geometry=wkb,
        field_data=arrays,
        fields=names,
        layer=layer,
        driver="ESRI Shapefile",
        geometry_type="MultiPolygon",
        crs="EPSG:4326",
        encoding="UTF-8",
        promote_to_multi=True,
    )


def shapefile_readme(
    df: pl.DataFrame, layers: list[str], *, note: str | None = None
) -> str:
    """The ``README.txt`` of a shapefile zip: the note, the layers, the
    field-name map for the columns present, and the text limit (with how many
    values of this export it cut)."""
    lines: list[str] = []
    if note:
        lines += [note, ""]
    lines += [
        "Shapefile export, EPSG:4326 (longitude, latitude; WGS 84). Text is "
        "UTF-8 (see each layer's .cpg file).",
        "",
        "Layers: " + ", ".join(layers) + ".",
        "",
        "Field names (dBASE allows 10 characters): shapefile field -> column",
    ]
    for col in df.columns:
        lines.append(f"  {shapefile_field_name(col):<10}  {col}")
    cut = {
        col: n
        for col in df.columns
        if df[col].dtype == pl.Utf8
        and (n := int((df[col].str.len_bytes() > DBF_MAX_TEXT).sum()))
    }
    lines += ["", "Text: " + SHAPEFILE_TEXT_NOTE]
    if cut:
        lines.append(
            "Cut in this export: "
            + ", ".join(f"{col} ({n} values)" for col, n in cut.items())
            + "."
        )
    else:
        lines.append("No value was cut in this export.")
    return "\n".join(lines) + "\n"


def shapefile_zip_bytes(
    df: pl.DataFrame,
    geoms: np.ndarray,
    *,
    layer_prefix: str,
    layer_by: str | None = None,
    tmp_dir: Path | None = None,
    note: str | None = None,
) -> bytes:
    """A zip of shapefiles: one layer, or one per distinct value of ``layer_by``,
    plus a ``README.txt`` (:func:`shapefile_readme`, headed by ``note``).

    The layers are written through a temporary directory (under ``tmp_dir``
    when given, e.g. to keep a large build off a small tmpfs).
    """
    if df.height != len(geoms):
        raise ExportError("attribute rows and geometries differ in length")
    geoms = np.asarray(geoms, dtype=object)
    groups: list[tuple[str, np.ndarray]] = []
    if layer_by is None:
        groups.append((layer_prefix, np.arange(df.height)))
    else:
        values = df[layer_by].to_list()
        for value in sorted({v for v in values if v is not None}):
            idx = np.array([i for i, v in enumerate(values) if v == value])
            groups.append((f"{layer_prefix}_{value}", idx))
    buf = io.BytesIO()
    with (
        tempfile.TemporaryDirectory(dir=tmp_dir) as tmp,
        zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf,
    ):
        for layer, idx in groups:
            write_shapefile(
                Path(tmp) / f"{layer}.shp", df[idx.tolist()], geoms[idx], layer
            )
        files = [(p.name, p.read_bytes()) for p in sorted(Path(tmp).iterdir())]
        readme = shapefile_readme(df, [layer for layer, _ in groups], note=note)
        files.insert(0, (README_NAME, readme.encode("utf-8")))
        for name, data in files:
            info = zipfile.ZipInfo(name, date_time=_ZIP_EPOCH)
            info.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(info, data)
    return buf.getvalue()


def read_shapefile_zip(
    data: bytes, tmp_dir: Path | None = None
) -> dict[str, tuple[pl.DataFrame, np.ndarray]]:
    """Read every layer of a shapefile zip back into (attributes, geometries).

    Field names are mapped back to column names through
    :data:`SHAPEFILE_FIELD_MAP`. Used by the geometry validator and the tests.
    """
    import pyogrio

    reverse = {v: k for k, v in SHAPEFILE_FIELD_MAP.items()}
    out: dict[str, tuple[pl.DataFrame, np.ndarray]] = {}
    with tempfile.TemporaryDirectory(dir=tmp_dir) as tmp:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            zf.extractall(tmp)
        for shp in sorted(Path(tmp).glob("*.shp")):
            _meta, table = pyogrio.read_arrow(str(shp))
            geom_col = (
                "wkb_geometry" if "wkb_geometry" in table.column_names else "geometry"
            )
            geoms = shapely.from_wkb(
                table.column(geom_col).to_numpy(zero_copy_only=False)
            )
            attrs = pl.from_arrow(table.drop_columns([geom_col]))
            attrs = attrs.rename({c: reverse.get(c, c) for c in attrs.columns})
            out[shp.stem] = (attrs, geoms)
    return out


def export_bytes(
    fmt: str,
    df: pl.DataFrame,
    geoms: np.ndarray,
    *,
    layer_prefix: str,
    layer_by: str | None = None,
    note: str | None = None,
) -> tuple[bytes, str, str]:
    """Serialize to ``fmt`` → (body, media type, file extension).

    ``note`` travels in every format: GeoJSON's top-level ``note`` member, the
    shapefile zip's ``README.txt``, the GeoParquet file metadata's ``note``."""
    if fmt == "geojson":
        return geojson_bytes(df, geoms, note=note), "application/geo+json", "geojson"
    if fmt == "shapefile":
        return (
            shapefile_zip_bytes(
                df, geoms, layer_prefix=layer_prefix, layer_by=layer_by, note=note
            ),
            "application/zip",
            "zip",
        )
    if fmt == "geoparquet":
        meta = {"note": note} if note else None
        return (
            geoparquet_bytes(df, geoms, metadata=meta),
            "application/vnd.apache.parquet",
            "parquet",
        )
    raise ExportError(f"unknown export format {fmt!r}")

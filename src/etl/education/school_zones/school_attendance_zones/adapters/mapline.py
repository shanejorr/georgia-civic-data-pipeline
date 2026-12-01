"""Mapline territory layers — a district's zones drawn in the Mapline web app.

The district embeds a public Mapline share link (``app.mapline.com/map/<MAP>/<share
token>``) on its own site. The public viewer loads the zones from::

    GET https://app.mapline.com/api/v1/maps/<MAP>/layers/<LAYER>?expand[]=Children

The API answers only the viewer running on app.mapline.com (it checks the
request's origin), so the build does not call it from a script: the layer
response is **captured from the public viewer in a browser session** and
imported with::

    uv run python -m \\
        src.etl.education.school_zones.school_attendance_zones.adapters.mapline \\
        <district_code> <captured_response.json>

The import redacts the ``CreatedBy`` / ``ModifiedBy`` fields (Mapline puts the
author's name there) before the file enters bronze, and logs the capture's
provenance. ``download.py`` only checks the capture is present.

Geometry: ``Children["1"]`` rows (columns named in ``Children["0"]``) carry
``Geo``, an array literal of Google encoded polylines at 1e5 precision, and
``DataSourceId``, the ``DataSource.Records`` row holding the zone's name.

``sources.yaml`` zone entry::

    - id: mapline
      adapter: mapline
      viewer_url: https://app.mapline.com/map/map_1f086a2d/<share token>
      map_id: map_1f086a2d
      layer_id: ter_10ccd4860bf800
      name_header: hdr_3f497a27          # the Records column with the zone name
      publisher: district
      currency_status: current_stated
      boundary_vintage: "..."
      levels: [elementary, middle]
      zones:                             # zone name -> the levels it answers
        "EAST ZONE": [elementary]
        "NORTH ZONE": [elementary, middle]   # a K-8 school's zone
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import shapely

from src.etl.education.school_zones.school_attendance_zones import _registry as reg
from src.etl.education.school_zones.school_attendance_zones._fetch import (
    Fetcher,
    FetchError,
    retrieved_on,
)
from src.etl.education.school_zones.school_attendance_zones._registry import (
    District,
    RegistryError,
    ZoneSource,
)
from src.etl.education.school_zones.school_attendance_zones.adapters.base import (
    RawZone,
)
from src.etl.education.school_zones.school_attendance_zones.adapters.infofinder import (
    _check_georgia,
    _encoded_rings,
    decode_polyline,
    rings_to_geometry,
)

name = "mapline"
API = "https://app.mapline.com/api/v1/maps"
PRECISION = 1e5
REDACT = {"CreatedBy", "ModifiedBy"}


def layer_url(params: dict) -> str:
    return f"{API}/{params['map_id']}/layers/{params['layer_id']}?expand%5B%5D=Children"


def _path(bronze_dir: Path, source: ZoneSource) -> Path:
    return bronze_dir / f"{source.id}__layer.json"


def download(district: District, source: ZoneSource, bronze_dir: Path, fetcher) -> None:
    path = _path(bronze_dir, source)
    if not path.exists():
        raise FetchError(
            f"{district.district_code} {source.id}: no capture in bronze. Open "
            f"{source.params['viewer_url']} in a browser, save the response of "
            f"{layer_url(source.params)}, and import it with "
            f"`python -m {__name__} {district.district_code} <file>`"
        )


def redact(doc):
    """Blank every CreatedBy/ModifiedBy value: keys, and table columns whose
    header row (``"0"``, comma-separated names) names them."""
    if isinstance(doc, dict):
        out = {}
        header = doc.get("0")
        cols = (
            {i for i, c in enumerate(header.split(",")) if c in REDACT}
            if isinstance(header, str)
            else set()
        )
        for k, v in doc.items():
            if k in REDACT:
                out[k] = ""
            elif k == "1" and cols and isinstance(v, list):
                out[k] = [
                    [("" if i in cols else x) for i, x in enumerate(row)]
                    if isinstance(row, list)
                    else redact(row)
                    for row in v
                ]
            else:
                out[k] = redact(v)
        return out
    if isinstance(doc, list):
        return [redact(v) for v in doc]
    return doc


def import_capture(code: str, capture: Path) -> Path:
    district = reg.load_sources()[code]
    source = next(s for s in district.zones if s.adapter == name)
    doc = json.loads(capture.read_text(encoding="utf-8-sig"))
    if doc.get("Id") != source.params["layer_id"]:
        raise FetchError(
            f"capture is layer {doc.get('Id')}, not {source.params['layer_id']}"
        )
    body = json.dumps(redact(doc), ensure_ascii=False, sort_keys=True, indent=1)
    for key in REDACT:
        if f'"{key}": "' in body and f'"{key}": ""' not in body:
            raise FetchError(f"{key} survived redaction")
    from src.etl.education.school_zones.school_attendance_zones.download import (
        BRONZE_DIR,
        write_checksums,
    )

    fetcher = Fetcher(BRONZE_DIR, force=True)
    dest = _path(BRONZE_DIR / code, source)
    fetcher.save(
        dest,
        body.encode("utf-8"),
        url=layer_url(source.params),
        method="GET",
        request_desc=(
            f"captured from the public viewer ({source.params['viewer_url']}) in a "
            "browser session; CreatedBy/ModifiedBy redacted"
        ),
        content_type="application/json",
    )
    fetcher.write_log()
    write_checksums()
    return dest


def _table(block: dict) -> list[dict]:
    cols = block["0"].split(",")
    return [dict(zip(cols, row, strict=False)) for row in block.get("1") or []]


def extract(
    district: District, source: ZoneSource, bronze_dir: Path, ctx
) -> list[RawZone]:
    params = source.params
    path = _path(bronze_dir, source)
    if not path.exists():
        raise RegistryError(
            f"{district.district_code} {source.id}: no capture — "
            "see the mapline adapter docstring"
        )
    doc = json.loads(path.read_text(encoding="utf-8"))
    names = {
        r["Id"]: " ".join(str(r.get(params["name_header"]) or "").split())
        for r in _table(doc["DataSource"]["Records"])
    }
    zones = params.get("zones") or {}
    rel = path.relative_to(bronze_dir.parent).as_posix()
    out: list[RawZone] = []
    seen: set[str] = set()
    for shape in _table(doc["Children"]):
        rec = str(shape.get("DataSourceId") or "").removeprefix("rec_")
        zone = names.get(rec)
        if not zone:
            raise RegistryError(
                f"{district.district_code}: shape {shape.get('Id')} has no record"
            )
        if zone not in zones:
            raise RegistryError(
                f"{district.district_code}: Mapline zone {zone!r} is not "
                "listed under zones"
            )
        seen.add(zone)
        rings = [
            decode_polyline(e, PRECISION) for e in _encoded_rings([shape.get("Geo")])
        ]
        _check_georgia(f"{district.district_code} {zone}", rings)
        geom = rings_to_geometry(rings)
        for level in zones[zone]:
            if level not in source.levels:
                continue
            out.append(
                RawZone(
                    source_id=source.id,
                    zone_level=level,
                    source_school_name=zone,
                    geometry=shapely.make_valid(geom),
                    method=params.get("method", "vendor_api"),
                    accuracy_class=params.get("accuracy_class", "authoritative_vector"),
                    boundary_vintage=params["boundary_vintage"],
                    currency_status=params["currency_status"],
                    source_url=params["viewer_url"],
                    source_publisher=params.get("publisher", "district"),
                    retrieved_on=retrieved_on(rel),
                )
            )
    missing = set(zones) - seen
    if missing:
        raise RegistryError(
            f"{district.district_code}: Mapline zones missing {sorted(missing)}"
        )
    return out


def main() -> None:
    ap = argparse.ArgumentParser(
        description="Import a Mapline layer capture into bronze"
    )
    ap.add_argument("district")
    ap.add_argument("capture", type=Path)
    args = ap.parse_args()
    print(import_capture(args.district, args.capture))


if __name__ == "__main__":
    main()

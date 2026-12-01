"""Transfinder Infofinder i — the district's public school-assignment lookup.

The lookup draws each school's attendance boundary from "redistrict" sets,
served anonymously by the same web service the public page calls::

    GET https://infofinderi.com/ifi/ws/ClientRequest.asmx/GetClientData?clientId=<CID>
    GET https://infofinderi.com/ifi/ws/RedistrictRequest.asmx/GetRedistricts?clientId=<CID>
    GET https://infofinderi.com/ifi/ws/RedistrictRequest.asmx/GetRedistrict?clientId=<CID>&redistrictId=<ID>

A set carries ``Schools[]``, each with ``SchoolCode`` and ``Polygons[]`` as
Google encoded polylines at **1e6** precision (not the usual 1e5: decoding at
1e5 lands every vertex ten times too close to 0,0). Decoded rings are checked
to fall in Georgia and to close.

**One entry, one drawing.** A ``Polygons[]`` entry is one ring, or an array
literal of rings for a multi-part polygon; its rings combine even-odd (a ring
inside another is a hole). The public viewer draws each entry as its own
polygon, and its pin search names every school whose entries contain the
point, so separate entries are never combined even-odd: two drawings of one
zone would cancel into slivers. Entries that are disjoint or only touch
(overlap within ``ENTRY_OVERLAP_M2`` / ``ENTRY_OVERLAP_SHARE``: digitizing
slop along a shared edge) are parts of one zone and are unioned. Entries that
overlap materially are something else — an old and a new version of the zone
kept side by side (Muscogee), or a hole drawn as its own entry — and the build
stops unless the set names the entries to read for that school (``entries``,
0-based positions in ``Polygons[]``, unioned as listed).

``sources.yaml`` zone entry::

    - id: infofinder
      adapter: infofinder
      client_id: RCS1G1DYUSP3
      publisher: vendor
      currency_status: current_stated
      boundary_vintage: "Infofinder i, last updated 2026-09-25"
      levels: [elementary, middle, high]
      sets:                       # which redistrict sets are attendance zones
        - {id: 1, level: elementary}
        - {id: 7, levels: [elementary, middle]}    # a K-8 set answers both
        - {id: 12, level: elementary, grades: [k, "03"]}  # optional band
        - id: 14
          level: elementary
          entries: {"0100": [0]}  # school code -> the entries that are current
      skip_codes:                 # school code -> why its drawings are not zones
        "1060": closed in 2013
      evidence_sets: [10, 13]     # fetched to settle currency, never built

The client document is saved without its office phone number and its
bulletin HTML (which repeats the number; ``redact_client``): the build reads
neither.
"""

from __future__ import annotations

import itertools
import json
from pathlib import Path

import numpy as np
import shapely

from src.etl.education.school_zones.school_attendance_zones._fetch import (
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
from src.utils.geo.crs import area_m2

name = "infofinder"
API = "https://infofinderi.com/ifi/ws"
PRECISION = 1e6
GEORGIA = (-85.7, 30.3, -80.7, 35.1)
# Two entries of one school sharing more than both of these are not parts of
# one zone (digitizing slop along a shared edge stays far below either).
ENTRY_OVERLAP_M2 = 1_000.0
ENTRY_OVERLAP_SHARE = 0.01


def _client_url(cid: str) -> str:
    return f"{API}/ClientRequest.asmx/GetClientData?clientId={cid}"


def _sets_url(cid: str) -> str:
    return f"{API}/RedistrictRequest.asmx/GetRedistricts?clientId={cid}"


def _set_url(cid: str, rid: int) -> str:
    return (
        f"{API}/RedistrictRequest.asmx/GetRedistrict?clientId={cid}&redistrictId={rid}"
    )


def _sets(source: ZoneSource) -> list[dict]:
    sets = source.params.get("sets") or []
    if not sets:
        raise RegistryError(f"{source.id}: infofinder needs its attendance-zone sets")
    return sets


def _set_path(bronze_dir: Path, source: ZoneSource, rid) -> Path:
    return bronze_dir / f"{source.id}__set{int(rid):03d}.json"


# Client-document fields never written to bronze: the office phone number and
# the bulletin HTML that repeats it.
REDACTED_CLIENT_KEYS = ("phone", "bulletinEnglish", "bulletinSpanish")


def redact_client(content: bytes) -> bytes:
    """The client document without ``REDACTED_CLIENT_KEYS``."""
    doc = json.loads(content)
    for key in REDACTED_CLIENT_KEYS:
        doc.pop(key, None)
    return json.dumps(doc, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def download(district: District, source: ZoneSource, bronze_dir: Path, fetcher) -> None:
    cid = source.params["client_id"]
    dest = bronze_dir / f"{source.id}__client.json"
    if fetcher.force or not dest.exists():
        url = _client_url(cid)
        resp = fetcher.request(url)
        fetcher.save(
            dest,
            redact_client(resp.content),
            url=url,
            request_desc="client document; "
            + ", ".join(REDACTED_CLIENT_KEYS)
            + " fields removed",
            content_type="application/json",
        )
    fetcher.fetch(_sets_url(cid), bronze_dir / f"{source.id}__redistricts.json")
    # ``evidence_sets`` are fetched to settle which set is current, never built.
    evidence = source.params.get("evidence_sets") or []
    ids = [s["id"] for s in _sets(source)] + list(evidence)
    for rid in ids:
        fetcher.fetch(_set_url(cid, rid), _set_path(bronze_dir, source, rid))


def decode_polyline(
    encoded: str, precision: float = PRECISION
) -> list[tuple[float, float]]:
    """Google encoded polyline → [(lon, lat), ...]."""
    coords, index, lat, lng = [], 0, 0, 0
    while index < len(encoded):
        for axis in (0, 1):
            shift = result = 0
            while True:
                b = ord(encoded[index]) - 63
                index += 1
                result |= (b & 0x1F) << shift
                shift += 5
                if b < 0x20:
                    break
            delta = ~(result >> 1) if result & 1 else result >> 1
            if axis == 0:
                lat += delta
            else:
                lng += delta
        coords.append((lng / precision, lat / precision))
    return coords


def _encoded_rings(polygons) -> list[str]:
    """Flatten ``Polygons[]``: an entry is one encoded ring, or — for a
    multi-part polygon — an array literal of encoded rings inside the string,
    ``["ring1","ring2"]``. The literal is not valid JSON (backslash is a legal
    polyline character and is not escaped), so it is split by hand: a polyline
    never contains a double quote or a comma."""
    out: list[str] = []
    for entry in polygons or []:
        if not entry:
            continue
        if entry.startswith('["') and entry.endswith('"]'):
            out.extend(e for e in entry[2:-2].split('","') if e)
        else:
            out.append(entry)
    return out


def rings_to_geometry(rings: list[list[tuple[float, float]]]):
    """One entry's decoded rings → a valid (Multi)Polygon; nested rings become
    holes. Only for the rings of ONE entry — see :func:`school_geometry`."""
    polys = []
    for ring in rings:
        if len(ring) < 3:
            continue
        if ring[0] != ring[-1]:
            ring = [*ring, ring[0]]
        polys.append(shapely.Polygon(ring))
    if not polys:
        return shapely.Polygon()
    # Even-odd union: a ring inside another is a hole.
    geom = polys[0]
    for p in polys[1:]:
        geom = shapely.symmetric_difference(geom, p)
    return shapely.make_valid(geom)


def _check_georgia(where: str, rings: list[list[tuple[float, float]]]) -> None:
    xmin, ymin, xmax, ymax = GEORGIA
    for ring in rings:
        for x, y in ring:
            if not (xmin <= x <= xmax and ymin <= y <= ymax):
                raise RegistryError(
                    f"{where}: decoded vertex ({x:.5f}, {y:.5f}) is outside Georgia "
                    "(wrong polyline precision?)"
                )


def school_geometry(
    polygons: list[str],
    where: str,
    pick: list[int] | None = None,
    precision: float = PRECISION,
):
    """A school's ``Polygons[]`` entries → its zone (see the module docstring).

    Each entry is decoded on its own (even-odd within the entry). ``pick``
    names the entries to read, unioned as listed; without it every entry is
    read and they are unioned only when no two overlap materially — two
    entries sharing more than ``ENTRY_OVERLAP_M2`` *and* more than
    ``ENTRY_OVERLAP_SHARE`` of the smaller one raise :class:`RegistryError`.
    """
    if pick is not None:
        bad = [i for i in pick if not 0 <= i < len(polygons) or not polygons[i]]
        if bad or not pick:
            raise RegistryError(
                f"{where}: entries {pick} name no drawing in its "
                f"{len(polygons)} Polygons[] entries"
            )
        chosen = list(pick)
    else:
        chosen = [i for i, e in enumerate(polygons or []) if e]
    pos, parts = [], []
    for i in chosen:
        rings = [decode_polyline(e, precision) for e in _encoded_rings([polygons[i]])]
        _check_georgia(where, rings)
        geom = rings_to_geometry(rings)
        if not geom.is_empty:
            pos.append(i)
            parts.append(geom)
    if not parts:
        return shapely.Polygon()
    if len(parts) == 1:
        return parts[0]
    if pick is None:
        areas = area_m2(np.array(parts, dtype=object))
        for a, b in itertools.combinations(range(len(parts)), 2):
            if not shapely.intersects(parts[a], parts[b]):
                continue
            shared = area_m2(
                np.array([shapely.intersection(parts[a], parts[b])], dtype=object)
            )[0]
            smaller = min(areas[a], areas[b])
            if shared > ENTRY_OVERLAP_M2 and shared > ENTRY_OVERLAP_SHARE * smaller:
                raise RegistryError(
                    f"{where}: Polygons[] entries {pos[a]} and {pos[b]} overlap by "
                    f"{shared:,.0f} m² ({shared / smaller:.0%} of the smaller) — two "
                    "drawings of one zone, or a hole drawn as its own entry; name "
                    "the current entries under the set's `entries`"
                )
    return shapely.make_valid(shapely.union_all(parts))


def school_names(bronze_dir: Path, source: ZoneSource) -> dict[int, str]:
    """Infofinder school id → school name, from the client data."""
    client = json.loads((bronze_dir / f"{source.id}__client.json").read_bytes())
    return {
        int(s["schoolId"]): " ".join(str(s.get("schoolName") or "").split())
        for s in client.get("schools") or []
        if s.get("schoolId") is not None
    }


def extract(
    district: District, source: ZoneSource, bronze_dir: Path, ctx
) -> list[RawZone]:
    params = source.params
    client_path = bronze_dir / f"{source.id}__client.json"
    if not client_path.exists():
        raise RegistryError(
            f"{district.district_code} {source.id}: no bronze — run download.py"
        )
    names = school_names(bronze_dir, source)
    skip = {str(k) for k in params.get("skip_codes") or {}}
    out: list[RawZone] = []
    for s in _sets(source):
        path = _set_path(bronze_dir, source, s["id"])
        doc = json.loads(path.read_bytes())
        if not isinstance(doc, dict) or "Schools" not in doc:
            raise FetchError(f"{path.name}: unexpected Infofinder response")
        levels = s.get("levels") or [s["level"]]
        grades = s.get("grades")
        picks = {str(k): list(v) for k, v in (s.get("entries") or {}).items()}
        rel = path.relative_to(bronze_dir.parent).as_posix()
        seen: set[str] = set()
        for school in doc["Schools"] or []:
            code = str(school.get("SchoolCode") or "").strip()
            seen.add(code)
            if code in skip:
                continue
            polygons = school.get("Polygons") or []
            if not any(polygons):
                continue
            where = f"{district.district_code} set {s['id']} school {code}"
            geom = school_geometry(polygons, where, picks.get(code))
            label = names.get(int(school.get("SchoolId") or -1)) or doc.get(
                "RedistrictName"
            )
            notes = {"infofinder_school_code": code, "set": s["id"]}
            if code in picks:
                notes["entries"] = picks[code]
            for level in levels:
                if level not in source.levels:
                    continue
                out.append(
                    RawZone(
                        source_id=source.id,
                        zone_level=level,
                        source_school_name=label,
                        geometry=geom,
                        method=params.get("method", "vendor_api"),
                        accuracy_class=params.get(
                            "accuracy_class", "authoritative_vector"
                        ),
                        # A set may carry its own vintage and currency.
                        boundary_vintage=s.get(
                            "boundary_vintage", params["boundary_vintage"]
                        ),
                        currency_status=s.get(
                            "currency_status", params["currency_status"]
                        ),
                        source_url=_set_url(params["client_id"], s["id"]),
                        source_publisher=params.get("publisher", "vendor"),
                        retrieved_on=retrieved_on(rel),
                        grade_low=grades[0] if grades else None,
                        grade_high=grades[1] if grades else None,
                        notes=notes,
                    )
                )
        stray = sorted(set(picks) - seen)
        if stray:
            raise RegistryError(
                f"{district.district_code} set {s['id']}: `entries` names "
                f"school code(s) {stray} the set does not draw"
            )
    return out

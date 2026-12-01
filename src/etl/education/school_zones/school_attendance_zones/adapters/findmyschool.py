"""Geo Data Intelligence "Find My School" (findmyschool.us/<client>).

The district links its public lookup page; the page's script posts to::

    POST https://findmyschool.us/api/district/locate {point: {lat, lng}, grade}
    POST https://findmyschool.us/api/schools/search
         {point: {lat, lng}, district: <NCES LEA id>, grade}

Requests and responses are wrapped in a client-side envelope (the page's
``Api.prepare`` / ``Api._parse``): a random 4-character passphrase followed by
``CryptoJS.AES.encrypt(json, passphrase)`` — OpenSSL-salted AES-256-CBC with
the key derived by EVP_BytesToKey (MD5). The passphrase travels with every
message: it is obfuscation, not access control. No login, token or CAPTCHA is
involved. Responses are saved to bronze **decrypted** (plain JSON, so bronze
stays inspectable); the fetch log says so. Their ``phone`` fields (school and
district office numbers) are dropped before saving (``redact``).

``schools/search`` returns every school of the district with its zone as a
GeoJSON ``feature`` (grade ``0`` = all grades). The vendor falls back to the
NCES SABS polygons for schools a client has not redrawn, so the NCES SABS
2015-16 and 2013-14 polygons for the district are fetched too, and any vendor
polygon that reproduces one (symmetric difference under 1%) blocks the build
unless listed under ``sabs_copies_allowed`` with evidence the line is unchanged.
An allowed copy is labelled as one: ``method: nces_sabs_copy`` and
``accuracy_class: derived_from_official_map`` (the survey compiled the
district's lines), with the survey year in its notes.

``sources.yaml`` zone entry::

    - id: findmyschool
      adapter: findmyschool
      client: oconeega
      point: [-83.41, 33.86]          # lon, lat inside the district
      grade: 0                        # the search's grade (0 = all)
      publisher: vendor
      currency_status: current_presumed
      boundary_vintage: "..."
      levels: [elementary, middle, high]
      skip: {"Some Academy": "choice school"}   # vendor names to ignore
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import secrets
import string
from pathlib import Path

import numpy as np
import shapely
from cryptography.hazmat.primitives import padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

from src.etl.education.school_zones.school_attendance_zones._fetch import (
    FetchError,
    retrieved_on,
)
from src.etl.education.school_zones.school_attendance_zones._levels import (
    split_span,
)
from src.etl.education.school_zones.school_attendance_zones._registry import (
    District,
    RegistryError,
    ZoneSource,
)
from src.etl.education.school_zones.school_attendance_zones.adapters import (
    arcgis_rest,
)
from src.etl.education.school_zones.school_attendance_zones.adapters.base import (
    RawZone,
)
from src.utils.geo.crs import area_m2

name = "findmyschool"
HOST = "https://findmyschool.us"
SABS_1516 = "https://nces.ed.gov/opengis/rest/services/K12_School_Locations/SABS_1516/MapServer/0"
SABS_1314 = "https://nces.ed.gov/opengis/rest/services/K12_School_Locations/SABS_1314/MapServer/0"
SABS_COPY_TOLERANCE = 0.01


def _evp_bytes_to_key(passphrase: bytes, salt: bytes) -> tuple[bytes, bytes]:
    derived, block = b"", b""
    while len(derived) < 48:
        block = hashlib.md5(block + passphrase + salt).digest()
        derived += block
    return derived[:32], derived[32:48]


def seal(obj) -> dict:
    """The page's ``Api.prepare``: passphrase + CryptoJS AES of the JSON."""
    code = "".join(
        secrets.choice(string.ascii_letters + string.digits) for _ in range(4)
    )
    salt = os.urandom(8)
    key, iv = _evp_bytes_to_key(code.encode(), salt)
    padder = padding.PKCS7(128).padder()
    plain = (
        padder.update(json.dumps(obj, separators=(",", ":")).encode())
        + padder.finalize()
    )
    enc = Cipher(algorithms.AES(key), modes.CBC(iv)).encryptor()
    blob = b"Salted__" + salt + enc.update(plain) + enc.finalize()
    return {"data": code + base64.b64encode(blob).decode()}


def unseal(text: str):
    """The page's ``Api._parse``: the first four characters are the passphrase."""
    code, blob = text[:4], base64.b64decode(text[4:])
    if blob[:8] != b"Salted__":
        raise FetchError("findmyschool: response is not an OpenSSL-salted envelope")
    key, iv = _evp_bytes_to_key(code.encode(), blob[8:16])
    dec = Cipher(algorithms.AES(key), modes.CBC(iv)).decryptor()
    plain = dec.update(blob[16:]) + dec.finalize()
    unpadder = padding.PKCS7(128).unpadder()
    return json.loads(unpadder.update(plain) + unpadder.finalize())


def _paths(bronze_dir: Path, source: ZoneSource) -> dict[str, Path]:
    grade = source.params.get("grade", 0)
    return {
        "district": bronze_dir / f"{source.id}__district.json",
        "schools": bronze_dir / f"{source.id}__schools_grade{grade}.json",
        "sabs": bronze_dir / f"{source.id}__sabs1516.geojson",
        "sabs1314": bronze_dir / f"{source.id}__sabs1314.geojson",
    }


# Fields never written to bronze: office phone numbers (the build reads none).
REDACTED_KEYS = frozenset({"phone", "fax"})


def redact(doc):
    """``doc`` without any ``REDACTED_KEYS`` field, at any depth."""
    if isinstance(doc, dict):
        return {k: redact(v) for k, v in doc.items() if k not in REDACTED_KEYS}
    if isinstance(doc, list):
        return [redact(v) for v in doc]
    return doc


def _dump(doc) -> bytes:
    return json.dumps(doc, ensure_ascii=False, sort_keys=True, indent=1).encode("utf-8")


def _post(fetcher, path: str, body: dict, dest: Path, desc: str):
    resp = fetcher.request(HOST + path, method="POST", json_body=seal(body))
    doc = (
        unseal(resp.text)
        if resp.headers.get("Encrypted") == "true"
        else json.loads(resp.text)
    )
    if isinstance(doc, dict) and doc.get("errcode"):
        raise FetchError(f"{path}: vendor error {doc.get('errcode')}")
    fetcher.save(
        dest,
        _dump(redact(doc)),
        url=HOST + path,
        method="POST",
        request_desc=f"{desc}; request and response envelopes (CryptoJS AES, "
        "passphrase in the message) sealed/decrypted as the public page does; "
        "phone fields removed",
        content_type="application/json",
    )
    return doc


def download(district: District, source: ZoneSource, bronze_dir: Path, fetcher) -> None:
    params = source.params
    paths = _paths(bronze_dir, source)
    lon, lat = params["point"]
    grade = params.get("grade", 0)
    if fetcher.force or not (paths["district"].exists() and paths["schools"].exists()):
        # The page sets the session cookie the API expects.
        fetcher.request(f"{HOST}/{params['client']}")
        dist = _post(
            fetcher,
            "/api/district/locate",
            {"point": {"lat": lat, "lng": lon}, "grade": grade},
            paths["district"],
            f"district/locate at ({lat}, {lon}), grade {grade}",
        )
        _post(
            fetcher,
            "/api/schools/search",
            {
                "point": {"lat": lat, "lng": lon},
                "district": dist["code"],
                "grade": grade,
            },
            paths["schools"],
            f"schools/search in district {dist['code']}, grade {grade}",
        )
    leaid = json.loads(paths["district"].read_bytes())["code"]
    for url, key in ((SABS_1516, "sabs"), (SABS_1314, "sabs1314")):
        fetcher.fetch(
            url + "/query",
            paths[key],
            params={
                "where": f"leaid='{leaid}'",
                "outFields": "leaid,schnam,ncessch,gslo,gshi",
                "outSR": "4326",
                "returnGeometry": "true",
                "f": "geojson",
            },
            validate=arcgis_rest._check_features,
        )


def _level_list(grade_from: str, grade_to: str) -> list[str]:
    def norm(g: str) -> str:
        g = (g or "").strip().upper()
        if g in ("KG", "KK", "K"):
            return "k"
        if g in ("PK", "PP"):
            return "pk"
        return g.zfill(2)

    if not (grade_from or "").strip() or not (grade_to or "").strip():
        return []  # no grades: not a school (e.g. a board election post)
    return [lv for lv, _, _ in split_span(norm(grade_from), norm(grade_to))]


def _sabs_geoms(path: Path) -> list:
    if not path.exists():
        return []
    doc = json.loads(path.read_bytes())
    return [
        shapely.make_valid(shapely.geometry.shape(f["geometry"]))
        for f in doc.get("features") or []
        if f.get("geometry")
    ]


def extract(
    district: District, source: ZoneSource, bronze_dir: Path, ctx
) -> list[RawZone]:
    params = source.params
    paths = _paths(bronze_dir, source)
    if not paths["schools"].exists():
        raise RegistryError(
            f"{district.district_code} {source.id}: no bronze — run download.py"
        )
    schools = json.loads(paths["schools"].read_bytes())
    sabs = [("2015-16", g) for g in _sabs_geoms(paths["sabs"])] + [
        ("2013-14", g) for g in _sabs_geoms(paths["sabs1314"])
    ]
    allowed = set(params.get("sabs_copies_allowed") or [])
    skip = params.get("skip") or {}
    overrides = params.get("levels_by_name") or {}
    rel = paths["schools"].relative_to(bronze_dir.parent).as_posix()
    out: list[RawZone] = []
    for s in schools:
        label = " ".join(str(s.get("name") or "").split())
        if s.get("hidden") or not label or label in skip:
            continue
        feat = s.get("feature") or {}
        if not feat.get("geometry"):
            continue
        geom = shapely.make_valid(shapely.geometry.shape(feat["geometry"]))
        if geom.is_empty:
            continue
        levels = [
            lv
            for lv in overrides.get(label)
            or _level_list(s.get("gradeFrom"), s.get("gradeTo"))
            if lv in source.levels
        ]
        if not levels:
            continue  # a level this source is not used for
        is_sabs_copy = False
        copy_of = None  # the survey year an allowed copy reproduces
        for survey, ref_geom in sabs:
            sym = area_m2(np.array([shapely.symmetric_difference(geom, ref_geom)]))[0]
            base = area_m2(np.array([ref_geom]))[0]
            if not (base and sym / base < SABS_COPY_TOLERANCE):
                continue
            if label in allowed:
                copy_of = survey
                break
            if params.get("skip_sabs_copies"):
                is_sabs_copy = True  # in a second copy it counts only as SABS
                break
            raise RegistryError(
                f"{district.district_code} {label!r}: the vendor polygon copies "
                "an NCES SABS polygon (2015-16 or 2013-14) — list it under "
                "sabs_copies_allowed "
                "only with evidence it is still current"
            )
        if is_sabs_copy:
            continue
        for level in levels:
            if level not in source.levels:
                continue
            out.append(
                RawZone(
                    source_id=source.id,
                    zone_level=level,
                    source_school_name=label,
                    geometry=geom,
                    method="nces_sabs_copy"
                    if copy_of
                    else params.get("method", "vendor_api"),
                    accuracy_class="derived_from_official_map"
                    if copy_of
                    else params.get("accuracy_class", "authoritative_vector"),
                    boundary_vintage=params["boundary_vintage"],
                    currency_status=params["currency_status"],
                    source_url=f"{HOST}/{params['client']}",
                    source_publisher=params.get("publisher", "vendor"),
                    retrieved_on=retrieved_on(rel),
                    notes={
                        "vendor_school_code": s.get("code"),
                        **({"nces_sabs_copy_of": copy_of} if copy_of else {}),
                    },
                )
            )
    return out

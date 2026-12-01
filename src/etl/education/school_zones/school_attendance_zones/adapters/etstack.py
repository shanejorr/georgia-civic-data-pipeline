"""Edulog/Karros ETStack "Web Query" — a district's public school-assignment lookup.

The public app (``webquery-<tenant>.etstack.io``) reads its API host and web
query key from its own ``assets/config.json`` and posts to::

    POST {apiHost}/geocode/webquery/schools/eligibleSchools
         {gradeCode: "", programCode: "", address: "",
          coordinate: {latitude, longitude}, configKey}
    POST {apiHost}/geocode/webquery/boundaries/bySGP
         {schoolCode, gradeCode, programCode, configKey}

``bySGP`` returns the school's ``attendance`` boundaries for that grade and
program (plus ``walk`` and ``hazard`` transportation polygons, which are never
used) as point lists (``x`` longitude, ``y`` latitude).

Download: the key is read from the public config at run time and never stored
(the config also names the vendor staff member who last edited it, so it is
not saved to bronze). ``eligibleSchools`` is asked once at each active school's
own NCES point — school buildings, never residential addresses — which yields
the tenant's school codes, names and grades; then ``bySGP`` is fetched for
every school and grade it lists (pre-K excluded). Each response is saved.

Extract: a school's grades are grouped by the attendance boundaries they
return, so a school whose boundary differs by grade gets one zone per band.
The vendor lists one grade below a secondary school's span (next year's rising
grade), so bands are cut to the matched school's own span
(``grades_within_school_span``).

``sources.yaml`` zone entry::

    - id: etstack
      adapter: etstack
      app_url: https://webquery-houston-county-ga.etstack.io/
      program: DFLT
      publisher: vendor
      currency_status: current_presumed
      boundary_vintage: "..."
      levels: [elementary, middle, high]
      skip_codes: {ALT: "alternative school, no attendance zone"}
"""

from __future__ import annotations

import json
import logging
import re
from collections import defaultdict
from pathlib import Path

import shapely

from src.etl.education.school_zones.school_attendance_zones._fetch import (
    FetchError,
    retrieved_on,
)
from src.etl.education.school_zones.school_attendance_zones._inventory import (
    district_schools,
)
from src.etl.education.school_zones.school_attendance_zones._levels import (
    GRADES,
    level_of_grade,
)
from src.etl.education.school_zones.school_attendance_zones._registry import (
    District,
    RegistryError,
    ZoneSource,
)
from src.etl.education.school_zones.school_attendance_zones.adapters.base import (
    RawZone,
)

name = "etstack"
logger = logging.getLogger(__name__)
GEORGIA = (-85.7, 30.3, -80.7, 35.1)


def _grade(code: str) -> str | None:
    """ETStack grade code → canonical grade; pre-K → None. Tenants spell
    kindergarten ``K`` (Houston), ``KK`` (Cobb) or ``KG`` (Henry)."""
    g = code.strip().lower()
    if g in ("pk", "p", "pre-k"):
        return None
    if g in ("k", "kk", "kg"):
        return "k"
    g = g.zfill(2) if g.isdigit() else g
    return g if g in GRADES else None


def _program(programs: set[str]) -> str:
    """The school's regular attendance program: Edulog's default program
    ``DFLT`` when listed (a school may also list magnet or career programs
    such as ``CITA``, whose boundary is the whole county), else its only one."""
    if "DFLT" in programs:
        return "DFLT"
    if len(programs) == 1:
        return next(iter(programs))
    raise RegistryError(f"no default program among {sorted(programs)}")


def _safe(code: str) -> str:
    return re.sub(r"[^A-Za-z0-9_-]+", "_", code)


def _config(fetcher, app_url: str) -> tuple[str, str]:
    cfg = fetcher.request(app_url.rstrip("/") + "/assets/config.json").json()
    if not cfg.get("apiHost") or not cfg.get("key"):
        raise FetchError(f"{app_url}: config has no apiHost/key")
    return cfg["apiHost"].rstrip("/"), cfg["key"]


def _check_list(content: bytes) -> None:
    if not isinstance(json.loads(content), list):
        raise FetchError(f"eligibleSchools: unexpected response {content[:200]!r}")


def _check_value(content: bytes) -> None:
    doc = json.loads(content)
    if not isinstance(doc, dict) or not isinstance(doc.get("value"), dict):
        raise FetchError(f"bySGP: unexpected response {content[:200]!r}")


def _dir(bronze_dir: Path, source: ZoneSource) -> Path:
    return bronze_dir / source.id


def tenant_schools(folder: Path) -> dict[str, dict]:
    """ETStack school code → {name, grades} from the saved eligibleSchools."""
    out: dict[str, dict] = {}
    for f in sorted(folder.glob("eligible__*.json")):
        for s in json.loads(f.read_bytes()):
            code = str(s.get("schoolCode") or "").strip()
            if not code:
                continue
            entry = out.setdefault(
                code,
                {
                    "name": " ".join(str(s.get("schoolName") or code).split()),
                    "grades": set(),
                    "programs": set(),
                },
            )
            entry["grades"] |= {str(g) for g in s.get("gradeCodes") or []}
            entry["programs"] |= {str(g) for g in s.get("programCodes") or []}
    return out


def download(district: District, source: ZoneSource, bronze_dir: Path, fetcher) -> None:
    params = source.params
    folder = _dir(bronze_dir, source)
    host, key = _config(fetcher, params["app_url"])
    for school in sorted(
        district_schools(district).values(), key=lambda s: s.school_code
    ):
        if school.latitude is None or school.longitude is None:
            continue
        fetcher.fetch(
            f"{host}/geocode/webquery/schools/eligibleSchools",
            folder / f"eligible__{school.school_code}.json",
            method="POST",
            json_body={
                "gradeCode": "",
                "programCode": "",
                "address": "",
                "coordinate": {
                    "latitude": school.latitude,
                    "longitude": school.longitude,
                },
                "configKey": key,
            },
            request_desc=(
                f"eligibleSchools at the NCES point of school {school.school_code} "
                "(all grades and programs); web query key from the app config"
            ),
            validate=_check_list,
        )
    skip = params.get("skip_codes") or {}
    for code, info in sorted(tenant_schools(folder).items()):
        if code in skip:
            continue
        program = params.get("program") or _program(info["programs"])
        for g in sorted(info["grades"]):
            if _grade(g) is None:
                continue
            try:
                fetcher.fetch(
                    f"{host}/geocode/webquery/boundaries/bySGP",
                    folder / f"sgp__{_safe(code)}__{_safe(g)}.json",
                    method="POST",
                    json_body={
                        "schoolCode": code,
                        "gradeCode": g,
                        "programCode": program,
                        "configKey": key,
                    },
                    request_desc=f"bySGP school {code} grade {g} program {program}",
                    validate=_check_value,
                )
            except FetchError as exc:
                # The vendor lists next year's rising grade, which has no
                # "school operation" yet: HTTP 400. Nothing to save.
                if "HTTP 400" not in str(exc):
                    raise
                logger.info(f"{district.district_code} {code} grade {g}: no boundary")


def _boundary_geometry(where: str, boundaries: list[dict]):
    xmin, ymin, xmax, ymax = GEORGIA
    polys = []
    for b in boundaries:
        pts = [(float(p["x"]), float(p["y"])) for p in b.get("points") or []]
        if len(pts) < 3:
            continue
        for x, y in pts:
            if not (xmin <= x <= xmax and ymin <= y <= ymax):
                raise RegistryError(f"{where}: vertex ({x}, {y}) outside Georgia")
        if pts[0] != pts[-1]:
            pts.append(pts[0])
        polys.append(shapely.make_valid(shapely.Polygon(pts)))
    return shapely.union_all(polys) if polys else None


def _runs(grades: list[str]) -> list[tuple[str, str, str]]:
    """Sorted grades → ``(level, low, high)`` runs, contiguous within a level."""
    out: list[tuple[str, str, str]] = []
    for g in grades:
        lv = level_of_grade(g)
        if out and out[-1][0] == lv and GRADES.index(out[-1][2]) + 1 == GRADES.index(g):
            out[-1] = (lv, out[-1][1], g)
        else:
            out.append((lv, g, g))
    return out


def extract(
    district: District, source: ZoneSource, bronze_dir: Path, ctx
) -> list[RawZone]:
    params = source.params
    folder = _dir(bronze_dir, source)
    schools = tenant_schools(folder)
    if not schools:
        raise RegistryError(
            f"{district.district_code} {source.id}: no bronze — run download.py"
        )
    skip = params.get("skip_codes") or {}
    names = {c: s["name"] for c, s in schools.items()}
    dup = {n for n in names.values() if list(names.values()).count(n) > 1}
    out: list[RawZone] = []
    for code, info in sorted(schools.items()):
        if code in skip:
            continue
        label = f"{info['name']} ({code})" if info["name"] in dup else info["name"]
        # grade -> (signature, geometry, file)
        by_sig: dict[tuple, list[str]] = defaultdict(list)
        geoms: dict[tuple, object] = {}
        files: dict[tuple, Path] = {}
        for g in info["grades"]:
            grade = _grade(g)
            if grade is None:
                continue
            f = folder / f"sgp__{_safe(code)}__{_safe(g)}.json"
            if not f.exists():
                continue  # no boundary for this grade (see download)
            att = json.loads(f.read_bytes())["value"].get("attendance") or []
            if not att:
                continue
            sig = tuple(sorted(str(b.get("uuid") or b.get("id")) for b in att))
            if sig not in geoms:
                geom = _boundary_geometry(f"{district.district_code} {code} {g}", att)
                if geom is None:
                    continue
                geoms[sig], files[sig] = geom, f
            by_sig[sig].append(grade)
        for sig, grades in by_sig.items():
            rel = files[sig].relative_to(bronze_dir.parent).as_posix()
            for level, lo, hi in _runs(sorted(grades, key=GRADES.index)):
                if level not in source.levels:
                    continue
                out.append(
                    RawZone(
                        source_id=source.id,
                        zone_level=level,
                        source_school_name=label,
                        geometry=geoms[sig],
                        method=params.get("method", "vendor_api"),
                        accuracy_class=params.get(
                            "accuracy_class", "authoritative_vector"
                        ),
                        boundary_vintage=params["boundary_vintage"],
                        currency_status=params["currency_status"],
                        source_url=params["app_url"],
                        source_publisher=params.get("publisher", "vendor"),
                        retrieved_on=retrieved_on(rel),
                        grade_low=lo,
                        grade_high=hi,
                        grades_within_school_span=True,
                        notes={"etstack_school_code": code},
                    )
                )
    return out

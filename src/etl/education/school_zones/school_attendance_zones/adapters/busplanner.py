"""BusPlanner Web "School Info" — a district's public school-boundary viewer.

``https://<tenant>.mybusplanner.com/SchoolInfo`` is an ASP.NET page: choosing
a school in its dropdown posts the form back, and the response fills hidden
fields with that school's attendance boundary (``hfSchoolBounary``: a JSON
list of boundaries, each with ``Points`` of latitude/longitude, the school's
state code and grade list), with ``"`` encoded as ``^``. Only this page is
used — never the Eligibility address form, which sits behind a CAPTCHA.

Download: one GET for the form state, then one postback per school in the
dropdown (minus ``skip``). Each response's four hidden fields are decoded and
saved as JSON; the school-position records' contact fields (a contact name and
phone) are dropped before saving.

``sources.yaml`` zone entry::

    - id: busplanner
      adapter: busplanner
      base_url: https://monroe.mybusplanner.com
      publisher: vendor
      currency_status: current_stated
      boundary_vintage: "..."
      levels: [elementary]
      skip: {"Monroe County Achievement Center": "alternative program"}
"""

from __future__ import annotations

import html
import json
import re
from pathlib import Path

import shapely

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
from src.etl.education.school_zones.school_attendance_zones.adapters.base import (
    RawZone,
)

name = "busplanner"
SELECT = "ctl00$MainContent$cbSchool"
FIELDS = ("hfSchoolBounaryInfo", "hfSchoolBounary", "hfSchoolPosition", "hfSchoolInfo")
DROP = {"ContactName", "ContactPhone", "ContactType", "ContactEmail", "Email"}
GEORGIA = (-85.7, 30.3, -80.7, 35.1)
_HIDDEN = re.compile(
    r'<input type="hidden" name="([^"]+)" id="[^"]*"(?: value="([^"]*)")? />'
)


def _url(params: dict) -> str:
    return params["base_url"].rstrip("/") + "/SchoolInfo"


def _hidden(page: str) -> dict[str, str]:
    return {m.group(1): html.unescape(m.group(2) or "") for m in _HIDDEN.finditer(page)}


def _options(page: str, select: str) -> list[tuple[str, str]]:
    m = re.search(rf'<select name="{re.escape(select)}".*?</select>', page, re.S)
    if not m:
        raise FetchError(f"SchoolInfo page has no {select} dropdown")
    return [
        (v, " ".join(html.unescape(label).split()))
        for v, label in re.findall(
            r'<option[^>]*value="([^"]+)"[^>]*>([^<]*)</option>', m.group(0)
        )
        if not v.startswith("00000000-")
    ]


def _form_state(page: str) -> dict[str, str]:
    """What a browser would post: every hidden input plus each dropdown's
    selected (else first) option — only controls the page rendered, so ASP.NET
    event validation accepts the postback."""
    form = _hidden(page)
    for m in re.finditer(r'<select name="([^"]+)".*?</select>', page, re.S):
        opts = re.findall(r'<option( selected="selected")? value="([^"]*)"', m.group(0))
        chosen = next((v for sel, v in opts if sel), opts[0][1] if opts else None)
        if chosen is not None:
            form[m.group(1)] = html.unescape(chosen)
    return form


def _strip(obj):
    if isinstance(obj, dict):
        return {k: _strip(v) for k, v in obj.items() if k not in DROP}
    if isinstance(obj, list):
        return [_strip(v) for v in obj]
    return obj


def decode(page: str) -> dict:
    """A postback's boundary hidden fields as JSON (the page writes ``"`` as
    ``^``), contact fields dropped."""
    fields = _hidden(page)
    out = {}
    for f in FIELDS:
        raw = fields.get(f"ctl00$MainContent${f}", "")
        out[f] = _strip(json.loads(raw.replace("^", '"'))) if raw else None
    return out


def _dest(bronze_dir: Path, source: ZoneSource, guid: str) -> Path:
    return bronze_dir / source.id / f"school__{guid}.json"


def download(district: District, source: ZoneSource, bronze_dir: Path, fetcher) -> None:
    params = source.params
    url = _url(params)
    skip = params.get("skip") or {}
    page = fetcher.request(url).text
    for guid, label in _options(page, SELECT):
        if label in skip:
            continue
        dest = _dest(bronze_dir, source, guid)
        if dest.exists() and not fetcher.force:
            continue
        form = {
            **_form_state(page),
            "__EVENTTARGET": SELECT,
            "__EVENTARGUMENT": "",
            SELECT: guid,
        }
        resp = fetcher.request(url, method="POST", data=form)
        page = resp.text  # the next postback carries this response's state
        doc = {"school_option": {"value": guid, "label": label}, **decode(page)}
        if not doc["hfSchoolBounary"]:
            raise FetchError(f"{url}: no boundary returned for {label!r}")
        fetcher.save(
            dest,
            json.dumps(doc, ensure_ascii=False, sort_keys=True, indent=1).encode(),
            url=url,
            method="POST",
            request_desc=(
                f"SchoolInfo postback selecting {label!r} ({guid}); the page's "
                "boundary hidden fields decoded, contact fields dropped"
            ),
            content_type="application/json",
        )


def _grade(code: str) -> str | None:
    g = code.strip().upper()
    if g in ("KK", "K", "KG"):
        return "k"
    if g.isdigit():
        return g.zfill(2)
    return None  # PK, 3K and other pre-kindergarten codes


def extract(
    district: District, source: ZoneSource, bronze_dir: Path, ctx
) -> list[RawZone]:
    params = source.params
    files = sorted((bronze_dir / source.id).glob("school__*.json"))
    if not files:
        raise RegistryError(
            f"{district.district_code} {source.id}: no bronze — run download.py"
        )
    skip = params.get("skip") or {}
    xmin, ymin, xmax, ymax = GEORGIA
    out: list[RawZone] = []
    for f in files:
        doc = json.loads(f.read_bytes())
        label = doc["school_option"]["label"]
        if label in skip:
            continue
        rel = f.relative_to(bronze_dir.parent).as_posix()
        polys, grades = [], set()
        for group in doc["hfSchoolBounary"] or []:
            for b in group:
                pts = [(p["Longitude"], p["Latitude"]) for p in b.get("Points") or []]
                for x, y in pts:
                    if not (xmin <= x <= xmax and ymin <= y <= ymax):
                        raise RegistryError(
                            f"{district.district_code} {label}: vertex outside Georgia"
                        )
                if len(pts) >= 3:
                    polys.append(shapely.make_valid(shapely.Polygon(pts)))
                grades |= {
                    g for g in (_grade(x["Name"]) for x in b.get("Grades") or []) if g
                }
        if not polys or not grades:
            continue
        order = ["k", *[f"{i:02d}" for i in range(1, 13)]]
        span = sorted(grades, key=order.index)
        levels = [lv for lv, _, _ in split_span(span[0], span[-1])]
        geom = shapely.union_all(polys)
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
                    accuracy_class=params.get("accuracy_class", "authoritative_vector"),
                    boundary_vintage=params["boundary_vintage"],
                    currency_status=params["currency_status"],
                    source_url=_url(params),
                    source_publisher=params.get("publisher", "vendor"),
                    retrieved_on=retrieved_on(rel),
                )
            )
    return out

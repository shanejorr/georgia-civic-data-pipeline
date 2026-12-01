"""Zone-by-zone comparison with other geometries of the same zones.

Two reported checks use it:

- **Test D** — each district's ``second_copies`` that carry an adapter (a
  county GIS layer when we built from a vendor lookup, a vendor lookup when we
  built from GIS, a planning department's copy). Every copy is fetched into
  bronze by ``download.py`` and read by the same adapter code as a zone source;
  its school names resolve through the copy's own ``aliases`` and then the
  district's alias table.
- **SABS 2015-16** — the NCES School Attendance Boundary Survey polygons,
  matched to the schools dimension by NCES school id. Historical: a large
  difference should match a known rezoning.

Two agreement measures per zone: **area IoU** (intersection over union,
EPSG:5070) and **population agreement** — the population-weighted IoU over 2020
block interior points: the people both geometries assign to the school, over
the people either assigns to it. Area is dominated by empty rural land; a small
shift in a dense suburb moves many more people.
"""

from __future__ import annotations

import json
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

import numpy as np
import polars as pl
import shapely

from src.etl.education.school_zones.school_attendance_zones import _reference as ref
from src.etl.education.school_zones.school_attendance_zones import _registry as reg
from src.etl.education.school_zones.school_attendance_zones._inventory import (
    district_schools,
)
from src.etl.education.school_zones.school_attendance_zones._levels import (
    GRADES,
    grades_between,
)
from src.etl.education.school_zones.school_attendance_zones.adapters import (
    get_adapter,
)
from src.utils.geo.crs import area_m2, to_equal_area

BRONZE_DIR = Path("data/bronze/education/school_zones/school_attendance_zones")
SABS_DIR = BRONZE_DIR / "_nces_sabs_1516"
SCHOOLS_DIM = Path("data/gold/education/_dimensions/schools.parquet")
IDENTICAL_M2 = 1.0
TEST_D_FLAG = 0.95
SABS_FLAG = 0.5


# Blocks whose interior point lies within this distance of both copies of a
# line count as agreeing (population agreement, test D and SABS).
SLIVER_TOLERANCE_M = 20.0


@lru_cache(maxsize=1)
def _blocks():
    bdf, _ = ref.blocks()
    return (
        bdf["intpt_lon"].to_numpy(),
        bdf["intpt_lat"].to_numpy(),
        bdf["population"].to_numpy(),
    )


def block_mask(geom) -> np.ndarray:
    """Blocks whose 2020 interior point lies in ``geom``."""
    x, y, _ = _blocks()
    xmin, ymin, xmax, ymax = geom.bounds
    m = (x >= xmin) & (x <= xmax) & (y >= ymin) & (y <= ymax)
    shapely.prepare(geom)
    out = np.zeros_like(m)
    out[m] = shapely.intersects_xy(geom, x[m], y[m])
    return out


def agreement(zone, zone_mask: np.ndarray, other) -> dict:
    """Area IoU and population agreement of ``zone`` against ``other``.

    Population agreement counts 2020 blocks by interior point. A block whose
    point falls on one side only but within ``SLIVER_TOLERANCE_M`` of both
    lines counts as agreeing: two copies of one line drawn a few metres apart
    otherwise hand a whole populous block to one side (one Cobb block of
    1,530 people 6.7 m inside a line flagged six zones).
    """
    x, y, pop = _blocks()
    other_mask = block_mask(other)
    near = np.zeros_like(zone_mask)
    diff = np.flatnonzero(zone_mask ^ other_mask)
    if len(diff):
        pts = to_equal_area(shapely.points(x[diff], y[diff]))
        lines = to_equal_area(
            np.array([shapely.boundary(zone), shapely.boundary(other)], dtype=object)
        )
        close = (shapely.distance(pts, lines[0]) <= SLIVER_TOLERANCE_M) & (
            shapely.distance(pts, lines[1]) <= SLIVER_TOLERANCE_M
        )
        near[diff[close]] = True
    union_pop = float(pop[zone_mask | other_mask].sum())
    # One overlay: union and symmetric-difference areas follow from the
    # intersection area and the two areas.
    inter, a_zone, a_other = area_m2(
        np.array([shapely.intersection(zone, other), zone, other], dtype=object)
    )
    union = a_zone + a_other - inter
    sym = union - inter
    return {
        "area_iou": round(float(inter / union), 4) if union else None,
        "population_agreement": round(
            float(pop[(zone_mask & other_mask) | near].sum()) / union_pop, 4
        )
        if union_pop
        else None,
        "population": round(float(pop[zone_mask].sum())),
        "identical": bool(sym <= IDENTICAL_M2),
    }


def _zone_index(df: pl.DataFrame) -> dict[tuple[str, str, str], list[int]]:
    out: dict[tuple[str, str, str], list[int]] = defaultdict(list)
    for i, (d, s, lv) in enumerate(
        df.select("district_code", "school_code", "zone_level").iter_rows()
    ):
        out[(d, s, lv)].append(i)
    return out


def _resolve(name: str, level: str, *tables: dict) -> tuple[str, ...]:
    for table in tables:
        for key in (f"{name}@{level}", name):
            if key in table:
                codes = table[key]
                return tuple(codes) if isinstance(codes, (list, tuple)) else (codes,)
    return ()


def _auto_match(name: str, level: str, schools: dict) -> tuple[str, ...]:
    """A copy's name matched to the district's schools for this report only:
    a school code itself, or a unique exact core-name match among the schools
    serving the level (never used for publication)."""
    from src.etl.education.school_zones.school_attendance_zones.propose_aliases import (
        core,
    )

    code = name.strip()
    if code.isdigit() and code.zfill(4) in schools:
        return (code.zfill(4),)
    serving = [s for s in schools.values() if any(lv == level for lv, _, _ in s.bands)]
    hits = [s.school_code for s in serving if core(s.name) == core(name) and core(name)]
    return tuple(hits) if len(hits) == 1 else ()


def cause_fields(cause: dict | None) -> dict:
    """A recorded cause as report fields: its text, its kind, and whether it
    covers every zone (``schools: '*'``) rather than naming this one."""
    if cause is None:
        return {"cause": None, "cause_kind": None, "cause_wildcard": False}
    return {
        "cause": cause["cause"],
        "cause_kind": cause["kind"],
        "cause_wildcard": cause["schools"] == "*",
    }


def _cause(copy: reg.ZoneSource, school: str, level: str) -> dict | None:
    return reg.match_cause(copy.params.get("causes"), school, level)


def compare_copies(
    df: pl.DataFrame,
    geoms: np.ndarray,
    masks: list[np.ndarray],
    districts: dict[str, reg.District],
) -> tuple[list[dict], list[str]]:
    """Test D: every zone that a second copy also draws.

    Returns ``(rows, flags)``; a flag is a zone below ``TEST_D_FLAG``
    population agreement with no recorded cause, an identical copy (which
    confirms nothing), or a copy name that matches no school.
    """
    aliases = reg.load_aliases()
    index = _zone_index(df)
    rows: list[dict] = []
    flags: list[str] = []
    for code, district in sorted(districts.items()):
        if not district.zoned or not district.copies:
            continue
        for copy in district.copies:
            try:
                raws = get_adapter(copy.adapter).extract(
                    district, copy, BRONZE_DIR / code, None
                )
            except (reg.RegistryError, FileNotFoundError, KeyError) as exc:
                flags.append(f"{code} copy {copy.id}: not readable ({exc})")
                continue
            own = copy.params.get("aliases") or {}
            schools = district_schools(district)
            groups: dict[tuple[str, str], list] = defaultdict(list)
            ignore = set(copy.params.get("ignore") or [])
            for raw in raws:
                if {
                    raw.source_school_name,
                    f"{raw.source_school_name}@{raw.zone_level}",
                } & ignore:
                    continue
                codes = _resolve(
                    raw.source_school_name, raw.zone_level, own, aliases.get(code, {})
                ) or _auto_match(raw.source_school_name, raw.zone_level, schools)
                if not codes:
                    flags.append(
                        f"{code} copy {copy.id}: {raw.source_school_name!r} "
                        f"({raw.zone_level}) matches no school"
                    )
                    continue
                for sc in codes:
                    groups[(sc, raw.zone_level)].append(raw.geometry)
            copy_rows_start = len(rows)
            for (school, level), parts in sorted(groups.items()):
                idx = index.get((code, school, level))
                if not idx:
                    continue  # the copy draws a school we do not publish
                other = shapely.intersection(
                    shapely.make_valid(shapely.union_all(parts)),
                    ref.container(code, level),
                )
                zone = shapely.union_all(geoms[idx])
                mask = np.logical_or.reduce([masks[i] for i in idx])
                a = agreement(zone, mask, other)
                cause = _cause(copy, school, level)
                row = {
                    "district_code": code,
                    "school_code": school,
                    "zone_level": level,
                    "copy": copy.id,
                    "copy_vintage": copy.params.get("boundary_vintage"),
                    **a,
                    **cause_fields(cause),
                }
                low = (
                    not a["identical"]  # identical: confirms nothing, flags nothing
                    and a["population_agreement"] is not None
                    and a["population_agreement"] < TEST_D_FLAG
                )
                row["flagged"] = low
                rows.append(row)
                if low and cause is None:
                    flags.append(
                        f"{code}/{school} {level} vs {copy.id}: population "
                        f"agreement {a['population_agreement']:.1%}, area IoU "
                        f"{a['area_iou']:.1%} — needs a cause"
                    )
                elif low and cause["kind"] == "unexplained":
                    flags.append(
                        f"{code}/{school} {level} vs {copy.id}: population "
                        f"agreement {a['population_agreement']:.1%} — recorded as "
                        "unexplained (an open question, not a cause)"
                    )
            mine = rows[copy_rows_start:]
            if mine and all(r["identical"] for r in mine):
                flags.append(
                    f"{code} copy {copy.id}: identical to the published zones "
                    "everywhere — our source copied, it confirms nothing"
                )
    return rows, flags


def _grade(code: str | None) -> str | None:
    g = (code or "").strip().upper()
    if g in ("KG", "K", "KK"):
        return "k"
    if g in ("PK", "PP"):
        return "pk"
    if g.isdigit():
        g = g.zfill(2)
        return g if g in GRADES else None
    return None


def _span(lo: str, hi: str) -> set[str]:
    try:
        return set(grades_between(lo, hi))
    except ValueError:
        return set()


@lru_cache(maxsize=1)
def sabs_polygons() -> list[tuple[str, str | None, str | None, object]]:
    """``(ncessch, grade_low, grade_high, geometry)`` for Georgia's SABS 2015-16."""
    out = []
    for page in sorted(SABS_DIR.glob("page*.geojson")):
        for f in json.loads(page.read_bytes()).get("features") or []:
            if not f.get("geometry"):
                continue
            p = f.get("properties") or {}
            out.append(
                (
                    str(p.get("ncessch") or ""),
                    _grade(p.get("gslo")),
                    _grade(p.get("gshi")),
                    shapely.make_valid(shapely.geometry.shape(f["geometry"])),
                )
            )
    return out


def compare_sabs(
    df: pl.DataFrame, geoms: np.ndarray, masks: list[np.ndarray]
) -> tuple[list[dict], dict]:
    """Every zone against its school's SABS 2015-16 polygon(s) for the same grades."""
    polys = sabs_polygons()
    if not polys:
        return [], {"status": "SABS bronze not downloaded"}
    nces = dict(
        zip(
            pl.read_parquet(SCHOOLS_DIM)
            .select(pl.concat_str("district_code", pl.lit("|"), "school_code"))
            .to_series(),
            pl.read_parquet(SCHOOLS_DIM)["nces_school_id"],
            strict=True,
        )
    )
    by_id: dict[str, list] = defaultdict(list)
    for sid, lo, hi, g in polys:
        by_id[sid].append((lo, hi, g))
    rows: list[dict] = []
    missing = 0
    for i, r in enumerate(
        df.select(
            "district_code",
            "school_code",
            "zone_level",
            "grade_low",
            "grade_high",
            "method",
        ).iter_rows(named=True)
    ):
        sid = nces.get(f"{r['district_code']}|{r['school_code']}")
        zone_grades = set(grades_between(r["grade_low"], r["grade_high"]))
        parts = [
            g
            for lo, hi, g in by_id.get(sid or "", [])
            if lo and hi and zone_grades & _span(lo, hi)
        ]
        if not parts:
            missing += 1
            continue
        other = shapely.intersection(
            shapely.make_valid(shapely.union_all(parts)),
            ref.container(r["district_code"], r["zone_level"]),
        )
        rows.append(
            {
                **{
                    k: r[k]
                    for k in (
                        "district_code",
                        "school_code",
                        "zone_level",
                        "grade_low",
                        "method",
                    )
                },
                **agreement(geoms[i], masks[i], other),
            }
        )
    _explain_sabs(rows, df, masks, by_id, nces)
    summary = {"zones_compared": len(rows), "zones_without_sabs_polygon": missing}
    return rows, summary


SABS_EXPLAINED_SHARE = 0.25


def _explain_sabs(rows, df, masks, by_id, nces) -> None:
    """Name the cause of a large change since 2015-16 where the data shows it:
    a school opened since (no SABS polygon) now holds part of the zone's 2015-16
    area, or the zone took over the area of a school closed since. Sets
    ``cause`` on each such row (flagged rows only)."""
    _, _, pop = _blocks()
    dim = pl.read_parquet(SCHOOLS_DIM)
    names = {
        f"{d}|{s}": n
        for d, s, n in dim.select(
            "district_code", "school_code", "school_name"
        ).iter_rows()
    }
    by_nces = {
        sid: (f"{d}|{s}", n, bool(a))
        for d, s, n, sid, a in dim.select(
            "district_code", "school_code", "school_name", "nces_school_id", "active"
        ).iter_rows()
        if sid
    }
    keys = list(
        zip(
            df["district_code"],
            df["school_code"],
            df["grade_low"],
            df["grade_high"],
            strict=True,
        )
    )
    row_of = {(d, s, lo): i for i, (d, s, lo, _) in enumerate(keys)}
    for r in rows:
        if (
            r["method"] == "district_outline"
            or (r["population_agreement"] or 1) >= SABS_FLAG
        ):
            continue
        code, school = r["district_code"], r["school_code"]
        i = row_of[(code, school, r["grade_low"])]
        grades = set(grades_between(keys[i][2], keys[i][3]))
        sid = nces.get(f"{code}|{school}") or ""
        leaid = sid[:7]
        own = [
            g
            for lo, hi, g in by_id.get(sid, [])
            if lo and hi and grades & _span(lo, hi)
        ]
        container = ref.container(code, r["zone_level"])
        own_area, district_area = area_m2(
            np.array(
                [shapely.intersection(shapely.union_all(own), container), container],
                dtype=object,
            )
        )
        if district_area and own_area / district_area >= 0.95:
            r["cause"] = (
                "SABS 2015-16 drew this school's zone as the whole district "
                "(it reported no attendance-zone split for this level)"
            )
            r["cause_kind"] = "source_scope"
            continue
        s_mask = block_mask(shapely.union_all(own))
        z_mask = masks[i]
        base = float(pop[s_mask | z_mask].sum()) or 1.0
        lost, gained = s_mask & ~z_mask, z_mask & ~s_mask
        new_parts, closed_parts = [], []
        for j, (d, s, lo, hi) in enumerate(keys):
            if d != code or s == school or not grades & set(grades_between(lo, hi)):
                continue
            if by_id.get(nces.get(f"{d}|{s}") or ""):
                continue  # had a 2015-16 polygon: not new
            share = float(pop[lost & masks[j]].sum()) / base
            if share >= 0.02:
                new_parts.append((share, names.get(f"{d}|{s}", s)))
        for other_sid, polys in by_id.items():
            if not other_sid.startswith(leaid) or other_sid == sid:
                continue
            key = by_nces.get(other_sid)
            if key is not None and key[2]:
                continue  # still an active school: not closed
            parts = [g for lo, hi, g in polys if lo and hi and grades & _span(lo, hi)]
            if not parts:
                continue
            share = (
                float(pop[gained & block_mask(shapely.union_all(parts))].sum()) / base
            )
            if share >= 0.02:
                label = (
                    key[1] if key else f"NCES {other_sid} (no longer in the dimension)"
                )
                closed_parts.append((share, label))
        explained = sum(s for s, _ in new_parts) + sum(s for s, _ in closed_parts)
        if explained >= SABS_EXPLAINED_SHARE:
            bits = []
            if new_parts:
                bits.append(
                    "part of its 2015-16 area now belongs to "
                    + ", ".join(
                        f"{n} ({s:.0%})" for s, n in sorted(new_parts, reverse=True)
                    )
                    + ", opened since"
                )
            if closed_parts:
                bits.append(
                    "it took over the 2015-16 area of "
                    + ", ".join(
                        f"{n} ({s:.0%})" for s, n in sorted(closed_parts, reverse=True)
                    )
                    + ", closed since"
                )
            r["cause"] = "; ".join(bits)
            opened = sum(s for s, _ in new_parts)
            r["cause_kind"] = (
                "school_opened"
                if opened >= sum(s for s, _ in closed_parts)
                else "school_closed"
            )

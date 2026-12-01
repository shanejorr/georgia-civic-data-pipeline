"""Transform: Georgia school attendance zones (geometry topic).

Builds one polygon per zoned school per level for every district in
``sources.yaml`` whose zones are collected, from bronze plus the git-tracked
parameters next to this module, and writes under
``data/gold/education/school_attendance_zones/year=2027/``:

- ``zones.parquet`` — full-resolution zones (GeoParquet 1.1, OGC:CRS84), the
  table the lookup and the contract describe.
- ``_zones_display.parquet`` — the same rows, simplified as a coverage for
  plotting (shared edges stay shared; lookups never use it).
- ``_coverage.parquet`` — one row per standard district (all 180): tier,
  status, per-level land and population coverage, methods, and why anything
  falls short.
- ``_school_status.parquet`` — one row per school of those districts (plain
  Parquet, no geometry): whether it has a zone here (``zoned``), has none by
  design (``no_zone``, with a category and a reason from ``exclusions.yaml``)
  or should have one that is not collected yet (``not_yet_collected``, with
  the district's coverage reason).

``year`` is the school year the zones are in effect for, as its ending
calendar year (2027 = 2026-27). The lines themselves may be older; that is
``boundary_vintage``. A ``stale_known_changes`` zone also carries its source's
short ``currency_note`` (what changed and when; it fits a shapefile field).

Pipeline per district: adapter ``extract`` → school matching (``aliases.yaml``,
or the adapter's own school code) → grades (source, else the school's span cut
to the level) → clip to the district (TIGER outline, plus any extension over a
Department of Defense district at the grades it serves) → merge pieces per
grain. Assignment gaps are not filled: an uncovered area is a lookup answer, and
the coverage row counts its residents (the digitizing adapters only fill
reconstruction noise such as road and label holes; docs/school-attendance-zones.md).

The last step validates the gold just written (``validate.py``) and exits
non-zero on any hard failure.

Usage:
    uv run python -m src.etl.education.school_zones.school_attendance_zones.transform
"""

from __future__ import annotations

import logging
from collections import defaultdict
from pathlib import Path

import numpy as np
import polars as pl
import shapely

from src.etl.education.school_zones.school_attendance_zones import _reference as ref
from src.etl.education.school_zones.school_attendance_zones import _registry as reg
from src.etl.education.school_zones.school_attendance_zones._copies import reassign
from src.etl.education.school_zones.school_attendance_zones._inventory import (
    district_schools,
    is_excluded,
    load_inventory,
)
from src.etl.education.school_zones.school_attendance_zones._levels import (
    LEVEL_BANDS,
    LEVELS,
    grade_index,
    grades_between,
    span_for_level,
    split_span,
)
from src.etl.education.school_zones.school_attendance_zones.adapters import (
    arcgis_rest,
    get_adapter,
)
from src.etl.education.school_zones.school_attendance_zones.adapters.base import (
    RawZone,
)
from src.utils.contract_emitter import write_geometry_contract
from src.utils.geo.crs import area_m2, area_sq_mi, from_equal_area, to_equal_area
from src.utils.geo.geoparquet import write_geoparquet
from src.utils.transformers import TransformManifest

logger = logging.getLogger(__name__)

TOPIC = "school_attendance_zones"
YEAR = 2027
BRONZE_DIR = Path("data/bronze/education/school_zones/school_attendance_zones")
GOLD_DIR = Path("data/gold/education/school_attendance_zones")
YEAR_DIR = GOLD_DIR / f"year={YEAR}"
ZONES_FILE = "zones.parquet"
DISPLAY_FILE = "_zones_display.parquet"
COVERAGE_FILE = "_coverage.parquet"
STATUS_FILE = "_school_status.parquet"

# Full-resolution coordinates are kept exactly as clipped (no grid snapping):
# snapping moves a long clipped edge a few millimetres past the district line,
# which adds up to square metres outside it along a county-length boundary.
# Display simplification tolerance (metres, applied in EPSG:5070).
DISPLAY_TOLERANCE_M = 7.0
DISPLAY_DECIMALS = 6
# Clip remnants smaller than this are dropped (boundary noise, not territory).
MIN_PIECE_M2 = 1.0
# A level is "covered" when its zones cover this share of the district's land.
COVERAGE_THRESHOLD = 0.98

GRAIN = ["year", "district_code", "school_code", "zone_level", "grade_low"]
ZONE_COLUMNS = [
    "year",
    "district_code",
    "school_code",
    "zone_level",
    "grade_low",
    "grade_high",
    "source_school_name",
    "method",
    "accuracy_class",
    "positional_rmse_m",
    "boundary_vintage",
    "currency_status",
    "currency_note",
    "source_url",
    "source_publisher",
    "retrieved_on",
    "area_sq_mi",
    "bbox_xmin",
    "bbox_ymin",
    "bbox_xmax",
    "bbox_ymax",
]


class ZoneBuildError(RuntimeError):
    """Raised when the zones cannot be built as declared (a blocking error)."""


# ── helpers ───────────────────────────────────────────────────────────────


def _as_multipolygon(g) -> shapely.MultiPolygon | None:
    if g is None or g.is_empty:
        return None
    polys = []
    for part in shapely.get_parts(g):
        if part.geom_type == "Polygon" and not part.is_empty:
            polys.append(part)
        elif part.geom_type == "MultiPolygon":
            polys.extend(p for p in part.geoms if not p.is_empty)
    return shapely.MultiPolygon(polys) if polys else None


def _drop_small_pieces(g, min_m2: float = MIN_PIECE_M2):
    parts = [p for p in shapely.get_parts(g) if p.geom_type == "Polygon"]
    if not parts:
        return None
    areas = area_m2(np.array(parts, dtype=object))
    kept = [p for p, a in zip(parts, areas, strict=True) if a >= min_m2]
    return shapely.MultiPolygon(kept) if kept else None


# A clipped zone may still measure a few square metres outside its district:
# where a source edge runs within centimetres of the TIGER line, the overlay can
# skip a TIGER vertex, leaving a long, centimetre-thin triangle. Snapping the
# zone to the district line (inserting those vertices) and re-clipping removes
# it; vertices move at most SNAP_TOLERANCE_DEG, and only along the district line.
CLIP_RESIDUAL_M2 = 0.5
SNAP_TOLERANCE_DEG = 5e-6  # about 0.5 m


def _clip_within(clipped, container):
    """``clipped`` (already intersected with ``container``) with any residual
    outside sliver removed by snapping to the container's boundary."""
    if clipped is None or clipped.is_empty:
        return clipped
    outside = area_m2(np.array([shapely.difference(clipped, container)]))[0]
    if outside <= CLIP_RESIDUAL_M2:
        return clipped
    snapped = shapely.make_valid(
        shapely.snap(clipped, shapely.boundary(container), SNAP_TOLERANCE_DEG)
    )
    return shapely.intersection(snapped, container)


def _clean(g):
    g = shapely.make_valid(g) if not g.is_valid else g
    return _as_multipolygon(g)


# Pre-clip outside pieces smaller than this are edge noise, not examined.
OUTSIDE_PIECE_MIN_M2 = 1_000.0


def _outside_pieces(outside, container) -> list[dict]:
    """Describe each sizeable piece of a source polygon outside its district:
    area, width (twice the largest inscribed circle's radius), how far it
    reaches from the district's TIGER line (the largest distance of any of its
    vertices from that line), and the districts it falls in — so a boundary
    disagreement, a city-district carve-out, and a wrong district or bad
    georeference can be told apart. Distances in metres (EPSG:5070)."""
    parts = [p for p in shapely.get_parts(outside) if p.geom_type == "Polygon"]
    if not parts:
        return []
    arr = np.array(parts, dtype=object)
    areas = area_m2(arr)
    pieces = []
    outlines = ref.district_outlines()
    line_ea = None
    for part, a in zip(parts, areas, strict=True):
        if a < OUTSIDE_PIECE_MIN_M2:
            continue
        if line_ea is None:
            line_ea = to_equal_area(shapely.boundary(container))
        ea = to_equal_area(part)
        radius = shapely.length(shapely.maximum_inscribed_circle(ea, tolerance=1.0))
        verts = shapely.points(shapely.get_coordinates(shapely.get_exterior_ring(ea)))
        reach = float(shapely.distance(verts, line_ea).max())
        inside = sorted(
            code
            for code, d in outlines.items()
            if d["unified"].intersects(part)
            and area_m2(np.array([shapely.intersection(d["unified"], part)]))[0]
            >= 0.5 * a
        )
        pieces.append(
            {
                "area_m2": round(float(a), 1),
                "width_m": round(2 * float(radius), 1),
                "reach_m": round(reach, 1),
                "in_districts": inside,
            }
        )
    return sorted(pieces, key=lambda p: -p["area_m2"])[:10]


def check_rule_exclusions(exclusions: dict[str, dict[str, dict]]) -> None:
    """Every rule-excluded active school must be listed in exclusions.yaml."""
    missing = [
        f"{s.district_code}/{s.school_code} {s.name} ({', '.join(s.rules())})"
        for schools in load_inventory().values()
        for s in schools
        if s.rules() and s.school_code not in exclusions.get(s.district_code, {})
    ]
    if missing:
        raise ZoneBuildError(
            "exclusions.yaml is out of step with the schools dimension; run "
            "seed_registry.py and review. Unlisted rule exclusions: "
            + "; ".join(missing[:20])
        )


# ── zone rows ─────────────────────────────────────────────────────────────


def _resolve_schools(
    raw: RawZone,
    district: reg.District,
    aliases: dict[str, dict[str, tuple[str, ...]]],
    alias_obs: dict[str, str],
    unmatched: list[str],
    withheld: list[dict],
) -> tuple[str, ...]:
    """School code(s) a source polygon belongs to.

    Usually one; a source that draws one polygon for a grade-banded pair
    (Cobb's "Acworth-McCall Primary": a K-2 primary and a 3-5 intermediate)
    aliases the name to both, and each gets its own row cut to its grades.
    An alias key ``"<name>@<level>"`` wins over ``"<name>"`` for a source that
    uses one name at several levels (Henry's "Dutchtown" layers). A name listed
    under the district's ``held_new_schools`` is withheld, not unmatched.
    """
    # Keyed with the level: one source name can map to different schools at
    # different levels (Lee's "West Zone"), and the manifest must keep both.
    key = f"{district.district_code}|{raw.source_school_name}@{raw.zone_level}"
    if raw.school_code is not None:
        codes: tuple[str, ...] = (raw.school_code,)
    elif raw.source_school_name in district.held_new_schools:
        withheld.append(
            {
                "district_code": district.district_code,
                "zone_level": raw.zone_level,
                "source_school_name": raw.source_school_name,
                **district.held_new_schools[raw.source_school_name],
            }
        )
        alias_obs[key] = f"{district.district_code}|HELD (not in schools dimension)"
        return ()
    else:
        table = aliases.get(district.district_code, {})
        codes = table.get(f"{raw.source_school_name}@{raw.zone_level}") or table.get(
            raw.source_school_name, ()
        )
        if not codes:
            unmatched.append(
                f"{district.district_code} {district.name}: "
                f"{raw.source_school_name!r} ({raw.zone_level}, source {raw.source_id})"
            )
            return ()
    alias_obs[key] = " + ".join(f"{district.district_code}|{c}" for c in codes)
    return codes


def _grades(
    raw: RawZone, school, multi_level: bool, problems: list[str]
) -> tuple[str, str] | None:
    """The grades a zone row assigns.

    The source's own grades when it gives them. Otherwise the school's zoned
    span (its span within k-12) — so a 5-7 middle school's zone assigns 05-07
    and a K-6 elementary school's zone assigns k-06 — cut to the level's
    default band only when the source draws the school at more than one level
    (a K-8 school with an elementary and a middle polygon).
    """
    if raw.grade_low and raw.grade_high:
        if grade_index(raw.grade_low) > grade_index(raw.grade_high):
            problems.append(f"{raw.source_school_name}: reversed grades")
            return None
        if raw.grades_within_school_span:
            zoned = {g for _, lo, hi in school.bands for g in grades_between(lo, hi)}
            kept = [
                g for g in grades_between(raw.grade_low, raw.grade_high) if g in zoned
            ]
            if not kept:
                return None  # a grade the school does not serve
            if kept != grades_between(kept[0], kept[-1]):
                problems.append(
                    f"{raw.source_school_name}: grades {kept} are not contiguous"
                )
                return None
            return kept[0], kept[-1]
        return raw.grade_low, raw.grade_high
    if multi_level:
        span = span_for_level(school.grade_low, school.grade_high, raw.zone_level)
    else:
        bands = split_span(school.grade_low, school.grade_high)
        span = (bands[0][1], bands[-1][2]) if bands else None
    if span is None:
        problems.append(
            f"{school.district_code}/{school.school_code} {school.name} "
            f"({school.grade_low}-{school.grade_high}) has a {raw.zone_level} zone "
            "but serves no grade in that band — set grades in sources.yaml"
        )
    return span


def _keep_uncovered(
    district: reg.District,
    prepared: list[tuple[RawZone, tuple[str, ...], object]],
    problems: list[str],
) -> list[tuple[RawZone, tuple[str, ...], object]]:
    """Cut the zones of any source marked ``only_uncovered: true`` to the part
    of their level that the district's other sources leave uncovered.

    For an older drawing of a school's zone that the current source leaves
    out (Clayton's Fountain ES: its 2014 lines, kept only where the district's
    2026-27 lookup draws no other school), so the current source wins wherever
    the two disagree and the older one adds no overlap.
    """
    marked = {s.id for s in district.zones if s.params.get("only_uncovered")}
    if not marked:
        return prepared
    covered: dict[str, list] = defaultdict(list)
    for raw, _, clipped in prepared:
        if raw.source_id not in marked:
            covered[raw.zone_level].append(clipped)
    out = []
    for raw, school_codes, clipped in prepared:
        if raw.source_id in marked and covered.get(raw.zone_level):
            clipped = _drop_small_pieces(
                shapely.difference(clipped, shapely.union_all(covered[raw.zone_level]))
            )
            if clipped is None:
                problems.append(
                    f"{district.district_code} {raw.source_school_name!r} "
                    f"{raw.zone_level}: nothing left outside the other sources' "
                    "zones (only_uncovered)"
                )
                continue
        out.append((raw, school_codes, clipped))
    return out


def build_zone_rows(
    districts: dict[str, reg.District],
    aliases: dict[str, dict[str, str]],
) -> tuple[list[dict], list, list[dict], dict[str, str], list[dict]]:
    """Run every collected district's adapters → merged, clipped zone rows.

    Returns ``(rows, geometries, clip_report, alias_observations, withheld)``.
    Raises :class:`ZoneBuildError` listing every unmatched school name or other
    blocking problem across all districts.
    """
    withheld: list[dict] = []
    unmatched: list[str] = []
    problems: list[str] = []
    alias_obs: dict[str, str] = {}
    clip_report: list[dict] = []
    merged: dict[tuple, dict] = {}

    for code, district in sorted(districts.items()):
        if not district.zoned:
            continue
        schools = district_schools(district)
        prepared: list[tuple[RawZone, tuple[str, ...], object]] = []
        for source in district.zones:
            adapter = get_adapter(source.adapter)
            extracted = adapter.extract(district, source, BRONZE_DIR / code, None)
            for raw in extracted:
                if raw.currency_note is None:
                    raw.currency_note = source.params.get("currency_note")
            raws = reassign(district, source, extracted, BRONZE_DIR / code)
            for raw in raws:
                school_codes = _resolve_schools(
                    raw, district, aliases, alias_obs, unmatched, withheld
                )
                if not school_codes:
                    continue
                container = ref.container(code, raw.zone_level)
                raw_geom = _as_multipolygon(shapely.make_valid(raw.geometry))
                if raw_geom is None:
                    problems.append(
                        f"{code} {raw.source_school_name!r}: empty source geometry"
                    )
                    continue
                outside = shapely.difference(raw_geom, container)
                raw_area, out_area = area_m2(
                    np.array([raw_geom, outside], dtype=object)
                )
                clip_report.append(
                    {
                        "district_code": code,
                        "school_code": " + ".join(school_codes),
                        "zone_level": raw.zone_level,
                        "source_id": raw.source_id,
                        "source_school_name": raw.source_school_name,
                        "raw_area_m2": float(raw_area),
                        "outside_district_m2": float(out_area),
                        "outside_share": float(out_area / raw_area)
                        if raw_area
                        else 0.0,
                        "outside_pieces": _outside_pieces(outside, container),
                        # Adapter diagnostics (snap statistics, georeference
                        # fit, feeder parts) travel to the manifest.
                        **({"source_notes": raw.notes} if raw.notes else {}),
                    }
                )
                clipped = _drop_small_pieces(
                    _clip_within(shapely.intersection(raw_geom, container), container)
                )
                if clipped is None:
                    problems.append(
                        f"{code} {raw.source_school_name!r} {raw.zone_level}: nothing "
                        "left after clipping to the district — wrong district or bad "
                        "source"
                    )
                    continue
                if raw.currency_status == reg.STALE and not raw.currency_note:
                    problems.append(
                        f"{code} {raw.source_id} {raw.source_school_name!r}: a "
                        f"{reg.STALE} zone needs a currency_note"
                    )
                    continue
                prepared.append((raw, school_codes, clipped))
        prepared = _keep_uncovered(district, prepared, problems)
        # A school drawn at more than one level (a K-8 school in both the
        # elementary and the middle layer) has its grades cut per level.
        levels_of: dict[str, set[str]] = defaultdict(set)
        for raw, school_codes, _ in prepared:
            for sc in school_codes:
                levels_of[sc].add(raw.zone_level)
        for raw, school_codes, clipped in prepared:
            for school_code in school_codes:
                school = schools.get(school_code)
                if school is None:
                    problems.append(
                        f"{code}/{school_code} ({raw.source_school_name!r}) is not "
                        "an active school in the schools dimension — list it "
                        "under schools_since_snapshot if it opened since"
                    )
                    continue
                grades = _grades(raw, school, len(levels_of[school_code]) > 1, problems)
                if grades is None:
                    continue
                # An extension serves only some grades (Fort Stewart: 07-12),
                # so the grades are cut where the container changes.
                runs = ref.grade_runs(code, raw.zone_level, *grades)
                for run in runs:
                    piece = clipped
                    if len(runs) > 1:
                        piece = _drop_small_pieces(
                            shapely.intersection(
                                clipped, ref.container(code, raw.zone_level, run[0])
                            )
                        )
                        if piece is None:
                            continue
                    key = (code, school_code, raw.zone_level, run[0])
                    row = merged.get(key)
                    if row is None:
                        merged[key] = {
                            "raw": raw,
                            "grades": run,
                            "run_of": grades if len(runs) > 1 else None,
                            "geoms": [piece],
                            "names": {raw.source_school_name},
                        }
                    else:
                        if row["grades"] != run:
                            problems.append(
                                f"{code}/{school_code} {raw.zone_level}: pieces "
                                f"disagree on grades {row['grades']} vs {run}"
                            )
                        row["geoms"].append(piece)
                        row["names"].add(raw.source_school_name)

    if unmatched or problems:
        raise ZoneBuildError(
            f"{len(unmatched)} unmatched school name(s) and {len(problems)} other "
            "problem(s) — resolve before publishing:\n  "
            + "\n  ".join(sorted(unmatched) + sorted(problems))
        )

    rows: list[dict] = []
    geoms: list = []
    for (code, school_code, level, grade_low), item in _rejoin_runs(merged):
        raw: RawZone = item["raw"]
        geom = item["geom"]
        rows.append(
            {
                "year": YEAR,
                "district_code": code,
                "school_code": school_code,
                "zone_level": level,
                "grade_low": grade_low,
                "grade_high": item["grades"][1],
                "source_school_name": " / ".join(sorted(item["names"])),
                "method": raw.method,
                "accuracy_class": raw.accuracy_class,
                "positional_rmse_m": raw.positional_rmse_m,
                "boundary_vintage": raw.boundary_vintage,
                "currency_status": raw.currency_status,
                "currency_note": raw.currency_note,
                "source_url": raw.source_url,
                "source_publisher": raw.source_publisher,
                "retrieved_on": raw.retrieved_on,
            }
        )
        geoms.append(geom)
    return rows, geoms, clip_report, alias_obs, withheld


def _rejoin_runs(merged: dict[tuple, dict]) -> list[tuple[tuple, dict]]:
    """Merged rows, cleaned (``item["geom"]``), with the grade runs an
    extension cut rejoined where they came out the same: a school whose zone
    does not reach the extension keeps one row for all its grades."""
    out: list[tuple[tuple, dict]] = []
    for key, item in sorted(
        merged.items(), key=lambda kv: (kv[0][:3], grade_index(kv[0][3]))
    ):
        code, school_code, level, _ = key
        geom = _clean(shapely.union_all(item["geoms"]))
        if geom is None:
            raise ZoneBuildError(f"{code}/{school_code} {level}: empty after cleaning")
        item = {**item, "geom": geom}
        if out and item["run_of"] is not None:
            (pcode, pschool, plevel, plow), prev = out[-1]
            if (
                (pcode, pschool, plevel) == (code, school_code, level)
                and prev["run_of"] == item["run_of"]
                and grade_index(prev["grades"][1]) + 1 == grade_index(item["grades"][0])
                and area_m2(
                    np.array([shapely.symmetric_difference(prev["geom"], geom)])
                )[0]
                < 1.0
            ):
                prev["grades"] = (prev["grades"][0], item["grades"][1])
                continue
        out.append((key, item))
    return out


def zones_frame(rows: list[dict], geoms: list) -> tuple[pl.DataFrame, np.ndarray]:
    """Rows + geometries → the typed zones frame (with area and bbox)."""
    geom_arr = np.array(geoms, dtype=object)
    b = shapely.bounds(geom_arr) if len(geom_arr) else np.empty((0, 4))
    df = pl.DataFrame(
        rows,
        schema={
            "year": pl.Int32,
            "district_code": pl.Utf8,
            "school_code": pl.Utf8,
            "zone_level": pl.Utf8,
            "grade_low": pl.Utf8,
            "grade_high": pl.Utf8,
            "source_school_name": pl.Utf8,
            "method": pl.Utf8,
            "accuracy_class": pl.Utf8,
            "positional_rmse_m": pl.Float64,
            "boundary_vintage": pl.Utf8,
            "currency_status": pl.Utf8,
            "currency_note": pl.Utf8,
            "source_url": pl.Utf8,
            "source_publisher": pl.Utf8,
            "retrieved_on": pl.Date,
        },
    ).with_columns(
        pl.Series(
            "area_sq_mi", area_sq_mi(geom_arr) if len(geom_arr) else [], pl.Float64
        ),
        pl.Series("bbox_xmin", b[:, 0], pl.Float64),
        pl.Series("bbox_ymin", b[:, 1], pl.Float64),
        pl.Series("bbox_xmax", b[:, 2], pl.Float64),
        pl.Series("bbox_ymax", b[:, 3], pl.Float64),
    )
    return df.select(ZONE_COLUMNS), geom_arr


# ── display geometry ──────────────────────────────────────────────────────


def _round_coords(geoms: np.ndarray, decimals: int) -> np.ndarray:
    """Round every coordinate: shared vertices of neighbours round identically,
    so a coverage stays a coverage (per-geometry snap rounding does not)."""
    return shapely.transform(geoms, lambda c: np.round(c, decimals))


def display_geometries(df: pl.DataFrame, geoms: np.ndarray) -> np.ndarray:
    """Simplify each (district, level, grade band) group as a coverage.

    ``shapely.coverage_simplify`` keeps shared edges shared, so neighbouring
    zones stay gap- and overlap-free where the full-resolution zones are.
    Coordinates are then rounded to 6 decimals (about 11 cm) unless that would
    make a group invalid, in which case the group keeps full precision. A
    group whose simplification is itself invalid (a pinch where two lines of
    a zone nearly meet, or a clean coverage no longer one) is not simplified.
    """
    out = np.empty(len(geoms), dtype=object)
    groups: dict[tuple, list[int]] = defaultdict(list)
    for i, r in enumerate(
        df.select("district_code", "zone_level", "grade_low", "grade_high").iter_rows()
    ):
        groups[r].append(i)
    for idx in groups.values():
        projected = to_equal_area(geoms[idx])
        simplified = shapely.coverage_simplify(projected, DISPLAY_TOLERANCE_M)
        back = from_equal_area(simplified)
        rounded = _round_coords(back, DISPLAY_DECIMALS)
        ok = bool(shapely.is_valid(rounded).all()) and (
            len(idx) < 2 or bool(shapely.coverage_is_valid(to_equal_area(rounded)))
        )
        # Simplifying must not break a coverage the source had (many
        # official layers are not clean coverages to begin with).
        back_ok = bool(shapely.is_valid(back).all()) and (
            len(idx) < 2
            or bool(shapely.coverage_is_valid(simplified))
            or not bool(shapely.coverage_is_valid(projected))
        )
        chosen = rounded if ok else back if back_ok else geoms[idx]
        for i, g in zip(idx, chosen, strict=True):
            cleaned = _as_multipolygon(g)
            out[i] = cleaned if cleaned is not None else geoms[i]
    return out


# ── coverage ──────────────────────────────────────────────────────────────


def coverage_outlines(codes: list[str]) -> np.ndarray:
    """District outlines for the coverage table, simplified for display.

    The 180 unified districts tile the state, so they are simplified together
    as one coverage (shared district edges stay shared).
    """
    outlines = ref.district_outlines()
    full = np.array([outlines[c]["unified"] for c in codes], dtype=object)
    simplified = from_equal_area(
        shapely.coverage_simplify(to_equal_area(full), DISPLAY_TOLERANCE_M)
    )
    rounded = _round_coords(simplified, DISPLAY_DECIMALS)
    if not shapely.is_valid(rounded).all():
        rounded = simplified
    return np.array(
        [_as_multipolygon(g) or f for g, f in zip(rounded, full, strict=True)],
        dtype=object,
    )


def _grade_union(df: pl.DataFrame, geoms: np.ndarray, code: str, grade: str):
    """Union of a district's zones (any level) that assign ``grade``."""
    gi = grade_index(grade)
    idx = [
        i
        for i, (d, lo, hi) in enumerate(
            df.select("district_code", "grade_low", "grade_high").iter_rows()
        )
        if d == code and grade_index(lo) <= gi <= grade_index(hi)
    ]
    return shapely.union_all(geoms[idx]) if idx else None


# A point this close to the district line (metres) is an edge gap: the source's
# outer line falls short of the TIGER outline there.
EDGE_GAP_M = 300.0


def level_coverage(
    df: pl.DataFrame, geoms: np.ndarray, code: str, level: str
) -> tuple[float, float, list[str], dict[str, int]]:
    """Worst-grade land and population coverage of ``level`` in ``code``.

    Returns ``(pct_land_area, pct_population, uncovered_grades, gaps)`` — the
    minimum over the grades of the level's default band, each grade covered by
    zones of any level that assign it (Floyd's 5-7 middle schools cover grade
    05; Rome's K-6 elementary schools cover grade 06), since grade-banded zones
    can cover some grades of a band and not others. ``gaps`` counts, at the
    worst grade, the 2020 residents (by block interior point) no zone covers:
    ``edge`` within ``EDGE_GAP_M`` of the district line, ``interior`` farther
    in, and ``outside`` in blocks the Block Assignment File gives the district
    but whose points lie outside its TIGER outline.
    """
    bdf, _ = ref.blocks()
    worst_land, worst_pop = 1.0, 1.0
    uncovered: list[str] = []
    gaps = {"edge": 0, "interior": 0, "outside": 0}
    for grade in grades_between(*LEVEL_BANDS[level]):
        # The district's land and people at this grade (an extension serves
        # only some grades: Fort Stewart's 07-12).
        land = ref.land(code, level, grade)
        land_area = area_m2(np.array([land], dtype=object))[0]
        mask = ref.district_block_mask(code, level, grade, outline=True)
        x = bdf["intpt_lon"].to_numpy()[mask]
        y = bdf["intpt_lat"].to_numpy()[mask]
        pop = bdf["population"].to_numpy()[mask]
        total_pop = pop.sum()
        union = _grade_union(df, geoms, code, grade)
        if union is None:
            uncovered.append(grade)
            worst_land = worst_pop = 0.0
            continue
        # Intersect in lon/lat (both inputs valid there) and measure only the
        # result: projecting first can make a large union invalid.
        if not union.is_valid:
            union = shapely.make_valid(union)
        covered = area_m2(np.array([shapely.intersection(union, land)], dtype=object))[
            0
        ]
        shapely.prepare(union)
        inside = shapely.contains_xy(union, x, y) | shapely.intersects_xy(union, x, y)
        worst_land = min(worst_land, float(covered / land_area) if land_area else 1.0)
        worst_pop = min(
            worst_pop, float(pop[inside].sum() / total_pop) if total_pop else 1.0
        )
        miss = ~inside & (pop > 0)
        if miss.any():
            box = ref.container(code, level, grade)
            within = shapely.intersects_xy(box, x[miss], y[miss])
            dist = shapely.distance(
                to_equal_area(shapely.points(x[miss], y[miss])),
                to_equal_area(shapely.boundary(box)),
            )
            p = pop[miss]
            here = {
                "edge": int(p[within & (dist < EDGE_GAP_M)].sum()),
                "interior": int(p[within & (dist >= EDGE_GAP_M)].sum()),
                "outside": int(p[~within].sum()),
            }
            if sum(here.values()) > sum(gaps.values()):
                gaps = here
    return worst_land, worst_pop, uncovered, gaps


# Residents in 2020 blocks the Block Assignment File gives a district but its
# TIGER outline no longer holds (an annexation since 2020) worth a sentence.
OUTSIDE_NOTE_MIN = 100

LEVEL_LABEL = {"elementary": "Elementary", "middle": "Middle", "high": "High"}


def _sentence(text: str) -> str:
    """``text`` whitespace-collapsed, starting with a capital and ending with a
    full stop (coverage text is served to the public as written)."""
    text = " ".join(str(text).split())
    if not text:
        return text
    text = text[0].upper() + text[1:]
    return text if text[-1] in ".!?" else text.rstrip(";,: ") + "."


def _level_text(level: str, *parts: str | None) -> str:
    """One level's sentences, led by the level's name: "Middle: ..."."""
    return f"{LEVEL_LABEL[level]}: " + " ".join(_sentence(p) for p in parts if p)


def _grade_words(grades: list[str]) -> str:
    """``["k", "01"]`` -> "kindergarten and grade 1"."""
    words = ["kindergarten" if g == "k" else "pre-K" if g == "pk" else str(int(g))
             for g in grades]  # fmt: skip
    named = [w for w in words if not w.isdigit()]
    nums = [w for w in words if w.isdigit()]
    if nums:
        named.append(
            ("grade " if len(nums) == 1 else "grades ")
            + (nums[0] if len(nums) == 1 else ", ".join(nums[:-1]) + " and " + nums[-1])
        )
    return " and ".join(named) if len(named) <= 2 else ", ".join(named)


def _gap_notes(level: str, gaps: dict[str, int]) -> list[str]:
    """Sentences for a level's populated gaps inside the district."""
    parts = []
    if gaps["interior"]:
        parts.append(
            f"{gaps['interior']:,} residents (2020 census) live in areas inside the "
            "district that no zone covers"
        )
    if gaps["edge"]:
        parts.append(
            f"{gaps['edge']:,} {'more ' if parts else 'residents (2020 census) '}"
            "live in slivers along the district line, where the source's outer "
            "edge stops short of the Census Bureau's district outline"
        )
    return [_level_text(level, *parts)] if parts else []


def _outside_note(outside: int) -> str:
    """The sentence for 2020 blocks the district's current outline leaves out."""
    return _sentence(
        f"The district line has moved since 2020, as by an annexation: {outside:,} "
        "residents (2020 census) live in blocks the census counted in this "
        "district that its current outline leaves out. A lookup there answers for "
        "the district the current outline places them in"
    )


COVERAGE_SCHEMA = {
    "year": pl.Int32,
    "district_code": pl.Utf8,
    "tier": pl.Utf8,
    "status": pl.Utf8,
    "levels_covered": pl.Utf8,
    "level_status_elementary": pl.Utf8,
    "level_status_middle": pl.Utf8,
    "level_status_high": pl.Utf8,
    "pct_land_area_elementary": pl.Float64,
    "pct_land_area_middle": pl.Float64,
    "pct_land_area_high": pl.Float64,
    "pct_population_elementary": pl.Float64,
    "pct_population_middle": pl.Float64,
    "pct_population_high": pl.Float64,
    "zone_count": pl.Int32,
    "methods": pl.Utf8,
    "accuracy_classes": pl.Utf8,
    "currency_statuses": pl.Utf8,
    "reason": pl.Utf8,
    "best_lead": pl.Utf8,
    "extension_note": pl.Utf8,
    "served_elsewhere": pl.List(
        pl.Struct(
            {
                "zone_level": pl.Utf8,
                "district_code": pl.Utf8,
                "school_code": pl.Utf8,
                "reason": pl.Utf8,
            }
        )
    ),
}


def build_coverage(
    districts: dict[str, reg.District],
    df: pl.DataFrame,
    geoms: np.ndarray,
    withheld: list[dict] | None = None,
) -> pl.DataFrame:
    """One row per standard district: status, per-level coverage, and why."""
    held: dict[tuple[str, str], list[str]] = defaultdict(list)
    for w in withheld or []:
        held[(w["district_code"], w["zone_level"])].append(w["source_school_name"])
    rows: list[dict] = []
    for code, d in sorted(districts.items()):
        sub = df.filter(pl.col("district_code") == code)
        not_offered = {lo.level: lo for lo in d.levels_not_offered}
        row: dict = {
            "year": YEAR,
            "district_code": code,
            "tier": d.tier,
            "zone_count": sub.height,
            "methods": ", ".join(sorted(set(sub["method"]))) or None,
            "accuracy_classes": ", ".join(sorted(set(sub["accuracy_class"]))) or None,
            "currency_statuses": ", ".join(sorted(set(sub["currency_status"]))) or None,
            "best_lead": _sentence(d.best_lead) if d.best_lead else None,
            "extension_note": d.extension_note,
            "served_elsewhere": [
                {
                    "zone_level": lo.level,
                    "district_code": lo.receiving_district_code,
                    "school_code": lo.receiving_school_code,
                    "reason": lo.reason,
                }
                for lo in d.levels_not_offered
            ],
        }
        reasons: list[str] = []
        gap_notes: list[str] = []
        outside = 0
        covered_levels: list[str] = []
        low_outline = False  # a one-school level under the population threshold
        short = False
        for level in LEVELS:
            if level in not_offered:
                row[f"level_status_{level}"] = "served_by_other_district"
                row[f"pct_land_area_{level}"] = None
                row[f"pct_population_{level}"] = None
                continue
            lsub = sub.filter(pl.col("zone_level") == level)
            if not d.zoned or lsub.height == 0:
                row[f"level_status_{level}"] = "not_available"
                row[f"pct_land_area_{level}"] = None
                row[f"pct_population_{level}"] = None
                if d.zoned:
                    short = True
                    reasons.append(
                        _level_text(
                            level,
                            d.level_notes.get(level)
                            or f"no {level} school zones are published here",
                        )
                    )
                continue
            pct_land, pct_pop, uncovered, gaps = level_coverage(df, geoms, code, level)
            outside = max(outside, gaps["outside"])
            row[f"pct_land_area_{level}"] = pct_land
            row[f"pct_population_{level}"] = pct_pop
            outline_only = set(lsub["method"]) == {"district_outline"}
            level_short = len(reasons)
            row[f"level_status_{level}"] = (
                "one_school_per_grade" if outline_only else "zoned"
            )
            covered_levels.append(level)
            if held.get((code, level)):
                short = True
                reasons.append(
                    _level_text(
                        level,
                        "a new school's zone ("
                        + ", ".join(sorted(set(held[(code, level)])))
                        + ") is not yet published here",
                    )
                )
            if uncovered:
                short = True
                reasons.append(
                    _level_text(
                        level,
                        f"no zone covers {_grade_words(uncovered)}",
                        d.level_notes.get(level),
                    )
                )
            elif pct_land < COVERAGE_THRESHOLD or (
                # A small, dense gap (a town-centre pocket) misses the land
                # test; a one-school level's shortfall is only 2020 blocks the
                # Block Assignment File gives the district outside its outline.
                not outline_only and pct_pop < COVERAGE_THRESHOLD
            ):
                short = True
                reasons.append(
                    _level_text(
                        level,
                        f"zones cover {pct_land:.1%} of the district's land and "
                        f"{pct_pop:.1%} of its 2020 population",
                        d.level_notes.get(level),
                    )
                )
            if len(reasons) > level_short:
                # Short of the threshold, a grade or a withheld zone: the
                # level is partial, whatever its zones' method (Brantley's
                # one middle school zones grades 7-8, and grade 6 has none).
                row[f"level_status_{level}"] = "partial"
            elif outline_only:
                low_outline |= pct_pop < COVERAGE_THRESHOLD
            else:
                # A level not short still says where its populated gaps are.
                gap_notes += _gap_notes(level, gaps)
        row["levels_covered"] = ", ".join(covered_levels) or None
        # Measured notes, after the registry's own words for the gaps.
        notes = [_sentence(d.gap_reason)] if d.gap_reason else []
        notes += gap_notes
        # Also whenever those blocks hold a one-school level under the
        # threshold: such a level is exempt from the population test because
        # its shortfall is these blocks, so the reason says so (Webster).
        if d.zoned and outside and (outside >= OUTSIDE_NOTE_MIN or low_outline):
            notes.append(_outside_note(outside))
        if not d.zoned:
            row["status"] = "not_available"
            row["reason"] = _sentence(d.blocker or d.pending or "") or None
        elif short:
            row["status"] = "partial"
            row["reason"] = " ".join(reasons + notes)
        elif d.tier == "N":
            row["status"] = "one_school_per_grade"
            row["reason"] = " ".join(notes) or None
        else:
            row["status"] = "complete"
            # A complete district's small known gaps (a lookup there returns it).
            row["reason"] = " ".join(notes) or None
        rows.append(row)
    return pl.DataFrame(rows, schema=COVERAGE_SCHEMA)


# ── school status ─────────────────────────────────────────────────────────

ZONE_STATUSES = ("zoned", "no_zone", "not_yet_collected")
STATUS_GRAIN = ["year", "district_code", "school_code"]
SCHOOL_STATUS_SCHEMA = {
    "year": pl.Int32,
    "district_code": pl.Utf8,
    "school_code": pl.Utf8,
    "zone_status": pl.Utf8,
    "zone_levels": pl.Utf8,
    "no_zone_category": pl.Utf8,
    "reason": pl.Utf8,
}
# For a school awaiting a zone in a district whose coverage row carries no
# reason (none today: the validator's expected-schools check fails first).
NOT_COLLECTED_REASON = "This school's attendance zone has not been collected yet."


def build_school_status(
    districts: dict[str, reg.District],
    df: pl.DataFrame,
    coverage: pl.DataFrame,
    exclusions: dict[str, dict[str, dict]],
) -> pl.DataFrame:
    """One row per school of the standard districts: has it a zone, and if
    not, why.

    The rows are each district's ``district_schools`` (its active schools plus
    those it declares as opened since the snapshot); a ``held_new_schools``
    entry has no key in the schools dimension and so no row. ``zone_status``:

    - ``zoned`` — the school has at least one row in ``df`` (the zones);
      ``zone_levels`` lists their levels in level order.
    - ``no_zone`` — ``is_excluded``: no zone by design. ``no_zone_category``
      and ``reason`` come from its ``exclusions.yaml`` entry (a rule's
      category and sentence, or a judgment entry's own; never ``evidence``).
    - ``not_yet_collected`` — everything else: it should have a zone and none
      is published. ``reason`` is the district's coverage reason.
    """
    levels_of: dict[tuple[str, str], set[str]] = defaultdict(set)
    for d, s, lv in df.select("district_code", "school_code", "zone_level").iter_rows():
        levels_of[(d, s)].add(lv)
    district_reason = dict(coverage.select("district_code", "reason").iter_rows())
    rows: list[dict] = []
    for code, district in sorted(districts.items()):
        for school_code, school in sorted(district_schools(district).items()):
            row: dict = {
                "year": YEAR,
                "district_code": code,
                "school_code": school_code,
                "zone_levels": None,
                "no_zone_category": None,
                "reason": None,
            }
            levels = levels_of.get((code, school_code))
            if levels:
                row["zone_status"] = "zoned"
                row["zone_levels"] = ", ".join(lv for lv in LEVELS if lv in levels)
            elif is_excluded(school, exclusions):
                # A rule-excluded school always has its entry
                # (check_rule_exclusions); its rules stand in if it has not.
                spec = exclusions.get(code, {}).get(school_code) or {
                    "rule": ", ".join(school.rules())
                }
                row["zone_status"] = "no_zone"
                row["no_zone_category"] = reg.no_zone_category(spec)
                row["reason"] = reg.no_zone_reason(spec)
            else:
                row["zone_status"] = "not_yet_collected"
                row["reason"] = district_reason.get(code) or NOT_COLLECTED_REASON
            rows.append(row)
    return pl.DataFrame(rows, schema=SCHOOL_STATUS_SCHEMA).sort(STATUS_GRAIN)


def school_status_counts(status: pl.DataFrame) -> dict[str, dict[str, int]]:
    """Row counts by ``zone_status`` and, for ``no_zone``, by category."""
    return {
        "by_zone_status": dict(
            status.group_by("zone_status").len().sort("zone_status").iter_rows()
        ),
        "by_no_zone_category": dict(
            status.filter(pl.col("zone_status") == "no_zone")
            .group_by("no_zone_category")
            .len()
            .sort("no_zone_category")
            .iter_rows()
        ),
    }


# ── contract ──────────────────────────────────────────────────────────────

ENUMS = {
    "zone_level": ["elementary", "middle", "high"],
    "method": sorted(reg.METHODS),
    "accuracy_class": sorted(reg.ACCURACY),
    "currency_status": sorted(reg.CURRENCY),
    "source_publisher": sorted(reg.PUBLISHERS),
    "grade_low": ["pk", "k", *(f"{i:02d}" for i in range(1, 13))],
    "grade_high": ["pk", "k", *(f"{i:02d}" for i in range(1, 13))],
}

COLUMNS: list[dict] = [
    {
        "name": "year",
        "type": "int32",
        "nullable": False,
        "description": (
            "School year the zones are in effect for, as its ending calendar year "
            "(2027 = 2026-27). The lines themselves may be older; see "
            "boundary_vintage."
        ),
    },
    {
        "name": "district_code",
        "type": "string",
        "nullable": False,
        "description": "GOSA district code (FK to the districts dimension).",
    },
    {
        "name": "school_code",
        "type": "string",
        "nullable": False,
        "description": (
            "GOSA school code; with district_code, FK to the schools dimension (which "
            "carries the school's name, level, NCES id and coordinates)."
        ),
    },
    {
        "name": "zone_level",
        "type": "string",
        "nullable": False,
        "validValues": ENUMS["zone_level"],
        "description": (
            "Assignment band the polygon answers: elementary, middle or high. "
            "Within a district, level and grade a point normally lies in one "
            "zone; a few documented overlaps (the source's own) return two "
            "schools, and a point in a gap returns none."
        ),
    },
    {
        "name": "grade_low",
        "type": "string",
        "nullable": False,
        "validValues": ENUMS["grade_low"],
        "description": (
            "Lowest grade this polygon assigns (pk, k, 01-12). Can be narrower than "
            "the school's own span: a K-8 school has an elementary k-05 row and a "
            "middle 06-08 row."
        ),
    },
    {
        "name": "grade_high",
        "type": "string",
        "nullable": False,
        "validValues": ENUMS["grade_high"],
        "description": "Highest grade this polygon assigns (pk, k, 01-12).",
    },
    {
        "name": "source_school_name",
        "type": "string",
        "nullable": False,
        "description": (
            "The school's name exactly as printed in the source (provenance). Use the "
            "schools dimension for the current name."
        ),
    },
    {
        "name": "method",
        "type": "string",
        "nullable": False,
        "validValues": ENUMS["method"],
        "description": (
            "How the polygon was obtained: official_gis (the district's, county's "
            "or city's own vector layer or drawing: a GIS service, KML or My "
            "Maps), vendor_api (a routing or planning vendor's lookup service "
            "or map layer), nces_sabs_copy (lines copied from the NCES School "
            "Attendance Boundary Survey 2015-16, used by owner decision where "
            "no newer map exists: read from the NCES layer, or re-served "
            "unchanged by the district's vendor; see boundary_vintage), "
            "geopdf_vector "
            "(vector paths of a georeferenced PDF), pdf_vector_georeferenced (a "
            "vector PDF with no georeferencing, registered to the district by its "
            "drawn outline, or by its road network where that fits better), "
            "raster_digitized (a map image registered by its outline, or by a "
            "GeoPDF's own control points, and traced), "
            "tile_digitized (georeferenced map tiles), street_list_reconstructed (a "
            "street/address-range list assigned to census blocks), feeder_union "
            "(a level no source draws, built as the union of another level's "
            "zones by a feeder pattern: the district's published feeder key, "
            "or for Polk County one inferred from enrollment cohorts; the "
            "lines, accuracy_class and positional_rmse_m are those of the "
            "zones it is built from), "
            "district_outline (a level with one zoned school: the zone is the "
            "district, or for a district in separate parts, the part holding the "
            "school)."
        ),
    },
    {
        "name": "accuracy_class",
        "type": "string",
        "nullable": False,
        "validValues": ENUMS["accuracy_class"],
        "description": (
            "authoritative_vector (the source's own geometry), "
            "derived_from_official_map (digitized from an official map: by this "
            "platform, see positional_rmse_m, or, for nces_sabs_copy, by the "
            "NCES survey from the lines the district reported for 2015-16), "
            "approximate_reconstruction (hand-drawn or low-resolution source, "
            "or rebuilt from a street list), district_outline "
            "(a level with one zoned school, or one school per separate part of the "
            "district)."
        ),
    },
    {
        "name": "positional_rmse_m",
        "type": "float64",
        "nullable": True,
        "description": (
            "How well a traced map was placed, in metres: the trimmed RMS distance "
            "between the traced map's outer edge and the TIGER district line (or, "
            "for a map registered by its roads, between its roads and TIGER "
            "roads). For geopdf_vector, the RMS residual of the PDF's own "
            "georeferencing control points (how consistently the file places "
            "its page, not how far the map maker's lines lie from the ground), "
            "or, for a map drawn as lines, the distance of its drawn county "
            "line from TIGER. A registration residual, not an independent "
            "accuracy measure of each zone line: on a coarse image the lines "
            "themselves can be off by more. A feeder_union row carries the "
            "largest figure of the zones it is built from. Null for vector "
            "sources, NCES survey copies, street-list reconstructions and "
            "district outlines."
        ),
        "null_meaning": (
            "Not a traced map: the geometry is the source's own vector geometry "
            "(or the NCES survey's), a street-list reconstruction on census "
            "blocks, or the district outline."
        ),
    },
    {
        "name": "boundary_vintage",
        "type": "string",
        "nullable": False,
        "description": (
            "When the lines were drawn or adopted, and how that is known (e.g. "
            "'adopted 2024-06-17', 'layer last edited 2026-07', 'unknown')."
        ),
    },
    {
        "name": "currency_status",
        "type": "string",
        "nullable": False,
        "validValues": ENUMS["currency_status"],
        "description": (
            "current_stated (the source says it is current), current_presumed (no "
            "evidence of a later change), stale_known_changes (a later adopted change "
            "could not be applied; the lookup warns)."
        ),
    },
    {
        "name": "currency_note",
        "type": "string",
        "nullable": True,
        "description": (
            "For a stale_known_changes zone, what changed and when, in one short "
            "sentence (for example the adopted change the source does not show, "
            "its board date and about how many students it moves); the lookup's "
            "currency_warning quotes it. At most 254 bytes, so it survives the "
            "shapefile export whole, unlike a long boundary_vintage."
        ),
        "null_meaning": (
            "No known later change: the zone is current_stated or current_presumed "
            "(a current zone may still carry a note)."
        ),
    },
    {
        "name": "source_url",
        "type": "string",
        "nullable": False,
        "description": "The source the polygon came from, verbatim.",
    },
    {
        "name": "source_publisher",
        "type": "string",
        "nullable": False,
        "validValues": ENUMS["source_publisher"],
        "description": (
            "Who publishes the source: district, county, city, regional_commission, "
            "vendor (a routing vendor serving the district), federal (Census "
            "TIGER/Line, or NCES SABS 2015-16)."
        ),
    },
    {
        "name": "retrieved_on",
        "type": "date",
        "nullable": False,
        "description": "Date the source was retrieved.",
    },
    {
        "name": "area_sq_mi",
        "type": "float64",
        "nullable": False,
        "description": (
            "Zone area in square miles, measured in the CONUS Albers equal-area "
            "projection (EPSG:5070)."
        ),
    },
    {
        "name": "bbox_xmin",
        "type": "float64",
        "nullable": False,
        "description": (
            "Bounding box west edge (longitude); lets a reader prefilter without a "
            "spatial extension."
        ),
    },
    {
        "name": "bbox_ymin",
        "type": "float64",
        "nullable": False,
        "description": "Bounding box south edge (latitude).",
    },
    {
        "name": "bbox_xmax",
        "type": "float64",
        "nullable": False,
        "description": "Bounding box east edge (longitude).",
    },
    {
        "name": "bbox_ymax",
        "type": "float64",
        "nullable": False,
        "description": "Bounding box north edge (latitude).",
    },
    {
        "name": "geometry",
        "type": "geometry",
        "nullable": False,
        "description": (
            "The zone: a MultiPolygon as ISO WKB, longitude/latitude (OGC:CRS84), "
            "counterclockwise exterior rings, clipped to the district's Census "
            "TIGER/Line boundary."
        ),
    },
]

GEOMETRY_SPEC = {
    "encoding": "WKB",
    "crs": "OGC:CRS84",
    "geometry_types": ["MultiPolygon"],
}

_GRADE_LIST_SQL = "[" + ",".join(f"'{g}'" for g in ENUMS["grade_low"]) + "]"

QUALITY_CHECKS = [
    {
        "name": "grade_range_ordered",
        "description": "grade_low is not above grade_high.",
        "dimension": "conformity",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE "
            f"list_position({_GRADE_LIST_SQL}, grade_low) > "
            f"list_position({_GRADE_LIST_SQL}, grade_high)"
        ),
        "mustBe": 0,
    },
    {
        "name": "digitized_rows_carry_rmse",
        "description": (
            "Every row digitized from a map image, tiles, a fitted vector PDF "
            "or a GeoPDF records its georeferencing residual."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE method IN "
            "('raster_digitized', 'tile_digitized', 'pdf_vector_georeferenced', "
            "'geopdf_vector') "
            "AND positional_rmse_m IS NULL"
        ),
        "mustBe": 0,
    },
    {
        "name": "outline_rows_are_outline_class",
        "description": "district_outline method and accuracy class always go together.",
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE "
            "(method = 'district_outline') <> (accuracy_class = 'district_outline')"
        ),
        "mustBe": 0,
    },
]


# The coverage table's columns, described in the contract's companion_files
# entry (the /coverage endpoint serves the table; its reason is what a lookup
# in a gap returns).
COVERAGE_COLUMNS = [
    {
        "name": "year",
        "description": "School year, as its ending year (2027 = 2026-27).",
    },
    {"name": "district_code", "description": "GOSA district code."},
    {
        "name": "tier",
        "description": (
            "Source tier: A (vector layer or polygon API), B (partial, recent or "
            "vendor vector), C (map images or PDFs, or street lists), N (one zoned "
            "school per grade: the district outline is each zone), D (address "
            "lookup only) or E (no current source; D and E publish only their "
            "single-school levels)."
        ),
    },
    {
        "name": "status",
        "description": (
            "complete (each level's zones cover at least 98% of the district's "
            "land at every grade of the level, and a multi-school level's at "
            "least 98% of its 2020 population; reason lists small known gaps), "
            "partial (some level falls short; reason says why), "
            "one_school_per_grade (Tier N), or not_available (no zones "
            "published)."
        ),
    },
    {"name": "levels_covered", "description": "Levels with zones, comma-separated."},
    {
        "name": "level_status_elementary",
        "description": (
            "Per level (also level_status_middle, level_status_high): zoned, "
            "one_school_per_grade (one school, the district outline), partial "
            "(zones that leave a grade of the level, or more than 2% of its land "
            "or, for a multi-school level, of its 2020 population, unassigned, "
            "or a new school's zone withheld), not_available (no zones "
            "published at this level), or served_by_other_district."
        ),
    },
    {
        "name": "pct_land_area_elementary",
        "description": (
            "Per level (also _middle, _high): share of the district's 2020 land "
            "blocks the level's zones cover, at the level's worst grade (k-05, "
            "06-08, 09-12; a grade counts as covered by a zone of any level that "
            "assigns it). Null when the level has no zones."
        ),
    },
    {
        "name": "pct_population_elementary",
        "description": (
            "Per level (also _middle, _high): share of the district's 2020 "
            "residents (blocks by interior point, including blocks the Census "
            "Block Assignment File gives the district outside its current TIGER "
            "outline) in a zone, at the level's worst grade."
        ),
    },
    {"name": "zone_count", "description": "Number of zone rows in the district."},
    {
        "name": "methods",
        "description": "The zones' method values, comma-separated.",
    },
    {
        "name": "accuracy_classes",
        "description": "The zones' accuracy_class values, comma-separated.",
    },
    {
        "name": "currency_statuses",
        "description": "The zones' currency_status values, comma-separated.",
    },
    {
        "name": "reason",
        "description": (
            "Why the district falls short of complete, and its known gaps: the "
            "residents (2020) no zone covers, slivers along the district line, "
            "and residents of Block Assignment File blocks outside its outline. "
            "A lookup in a gap returns it."
        ),
    },
    {
        "name": "best_lead",
        "description": "Tier D/E: the most promising way to obtain the zones.",
    },
    {
        "name": "extension_note",
        "description": (
            "What a lookup says in a Department of Defense area the district "
            "serves at some grades (Fort Benning's on-post high-school choice)."
        ),
    },
    {
        "name": "served_elsewhere",
        "description": (
            "Levels the district does not operate: zone_level, the receiving "
            "district_code and school_code, and the reason."
        ),
    },
    {
        "name": "geometry",
        "description": "The district's TIGER outline, simplified for display.",
    },
]


# The school status table's columns (served by /school_status).
SCHOOL_STATUS_COLUMNS = [
    {
        "name": "year",
        "description": "School year, as its ending year (2027 = 2026-27).",
    },
    {"name": "district_code", "description": "GOSA district code."},
    {
        "name": "school_code",
        "description": (
            "GOSA school code; with district_code, the key to the schools "
            "dimension (the school's name, grades, NCES id and coordinates)."
        ),
    },
    {
        "name": "zone_status",
        "description": (
            "zoned (the school has at least one zone in zones.parquet), no_zone "
            "(it has no attendance zone by design; no_zone_category and reason "
            "say why) or not_yet_collected (it should have a zone and none is "
            "published here yet; reason is the district's coverage reason). A "
            "zoned school can still lack a zone for some of its grades: this "
            "table does not show that (compare zones.parquet's grade_low and "
            "grade_high with the school's grades)."
        ),
    },
    {
        "name": "zone_levels",
        "description": (
            "The levels the school's zones carry (elementary, middle, high), "
            "comma-separated in that order. Null unless zoned."
        ),
    },
    {
        "name": "no_zone_category",
        "description": (
            "Why a no_zone school has no zone: charter, virtual, alternative, "
            "special_education, vocational (career and technical), pre_k_only, "
            "no_grades (no grade span on record), magnet_or_choice (a magnet, "
            "theme, career or other school students apply to or choose), "
            "residential_or_treatment (a school within a residential or "
            "treatment program), closed_or_consolidated (closed, or merged into "
            "another school, since the schools dimension's 2025-26 snapshot) or "
            "other. Null unless no_zone."
        ),
    },
    {
        "name": "reason",
        "description": (
            "One or more plain sentences: for no_zone, why this school has no "
            "attendance zone; for not_yet_collected, why its district's zones "
            "are missing or incomplete (the coverage table's reason). Null when "
            "zoned."
        ),
    },
]


def emit_contract() -> Path:
    return write_geometry_contract(
        GOLD_DIR,
        description=(
            "School attendance zones for Georgia's public school districts: the "
            "polygons that assign a home address to its zoned elementary, middle "
            "and high school. One row per zoned school, level and grade band, for "
            "the 2026-27 school year. Districts with one zoned school per grade "
            "carry the district outline as each school's zone. Built from each "
            "district's own GIS layers, routing-vendor lookup APIs, georeferenced "
            "PDF and image maps, and published street lists, and, by owner "
            "decision where no newer map exists, the NCES School Attendance "
            "Boundary Survey 2015-16 lines, then clipped to the "
            "district's Census TIGER/Line boundary. Join school_code (with "
            "district_code) to the schools dimension for names, NCES ids and "
            "coordinates."
        ),
        title="School Attendance Zones",
        summary=(
            "Polygons assigning an address to its zoned elementary, middle and "
            "high school, 2026-27, for the Georgia districts collected (see the "
            "coverage table)."
        ),
        columns=COLUMNS,
        grain=GRAIN,
        geometry=GEOMETRY_SPEC,
        file_name=ZONES_FILE,
        source=(
            "Georgia school districts, counties and regional commissions (GIS "
            "layers, maps, street lists); routing vendors' public lookups; NCES "
            "School Attendance Boundary Survey 2015-16 (where no newer map "
            "exists); U.S. Census Bureau TIGER/Line"
        ),
        source_url="https://georgiacivicdata.org",
        update_frequency="as zones change",
        year_range=(YEAR, YEAR),
        companion_files=[
            {
                "file": DISPLAY_FILE,
                "description": (
                    "The same rows simplified for plotting (about 7 m tolerance, "
                    "simplified as a coverage so neighbouring zones keep shared "
                    "edges). Never used for lookups."
                ),
            },
            {
                "file": COVERAGE_FILE,
                "description": (
                    "One row per standard district (all 180): tier, status, "
                    "per-level land and population coverage, methods, and the "
                    "reason for anything short of complete. Served by the "
                    "/coverage endpoint; columns below."
                ),
                "columns": COVERAGE_COLUMNS,
            },
            {
                "file": STATUS_FILE,
                "description": (
                    "One row per school of the 180 standard districts (their "
                    "active schools in the 2024-25 NCES directory, plus those "
                    "opened since that have a zone source): whether the school "
                    "has a zone here and, if not, why. Plain Parquet, no "
                    "geometry. Schools of other districts (state charter "
                    "schools, state schools, regional agencies) and schools no "
                    "longer active have no row. Served by the /school_status "
                    "endpoint; columns below."
                ),
                "columns": SCHOOL_STATUS_COLUMNS,
            },
        ],
        limitations=(
            "Not an official enrollment determination: confirm any assignment "
            "with the district. A zone is the default assignment, not the only "
            "option: students can attend another public school by transfer or "
            "at charter, magnet and other choice schools (see the "
            "attendance_rules route). Coverage varies by district (see the coverage "
            "table); a point inside a district but outside every zone of a level "
            "is a gap, never filled by guessing a school: usually the source "
            "assigns it to no school, sometimes a sliver where the source's line "
            "and the Census district line differ (the coverage table's reason "
            "counts the residents in both). Digitized maps do have their road "
            "and label holes, and unaddressed street-list blocks, given to the "
            "nearest zone. Some "
            "districts' choice or transfer areas (such as Social Circle's Zone 5) "
            "are not zones and are not modelled. Digitized zones carry "
            "georeferencing error (positional_rmse_m) and approximate "
            "reconstructions are coarser still. Some lines predate adopted "
            "changes (currency_status = stale_known_changes). Charter, magnet, "
            "alternative, virtual and special-program schools have no zones: "
            "the school status table (_school_status.parquet, served at "
            "/school_status) lists every school of the 180 standard districts "
            "with whether it has a zone here and, if not, why."
        ),
        usage=(
            "Point lookups: test a point against the full-resolution geometry "
            "(zones.parquet), filtered by zone_level and by grade_low <= grade <= "
            "grade_high. Plotting: use _zones_display.parquet. Never sum anything "
            "across zone_level: an address normally sits in one zone per level "
            "(a few documented overlaps return two schools)."
        ),
        quality_checks=QUALITY_CHECKS,
        search_aliases={
            "en": [
                "school boundaries",
                "school zoning",
                "zoned school",
                "catchment area",
                "attendance area",
                "boundary map",
                "school assignment",
                "school by address",
                "assigned school",
            ],
            "es": [
                "zonas escolares",
                "límites escolares",
                "escuela asignada",
                "mapa de zonas",
                "zona de asistencia",
                "escuela por dirección",
                "zonificación escolar",
                "a qué escuela corresponde",
            ],
        },
    )


# ── manifest ──────────────────────────────────────────────────────────────


def record_manifest(
    manifest: TransformManifest,
    df: pl.DataFrame,
    alias_obs: dict[str, str],
    clip_report: list[dict],
    coverage: pl.DataFrame,
    exclusions: dict[str, dict[str, dict]],
    sizes: dict[str, int],
) -> None:
    # The school-name map: source name → school code, keyed
    # "{district}|{source name}@{level}" so the same name in two districts, or
    # at two levels, stays distinct.
    manifest.record_categorical(
        "school_code",
        alias_obs,
        bronze_series=pl.Series(list(alias_obs)),
        gold_series=pl.Series(list(alias_obs.values())),
    )
    for col in (
        "zone_level",
        "method",
        "accuracy_class",
        "currency_status",
        "source_publisher",
    ):
        values = sorted(set(df[col]))
        manifest.record_categorical(
            col,
            {v: v for v in values},
            bronze_series=df[col],
            gold_series=df[col],
        )
    manifest.record_gold_from_dataframe(df)
    manifest.compute_metric_stats(df, ["area_sq_mi"])
    manifest.add_note(
        "exclusions",
        {
            d: {s: spec.get("reason") for s, spec in schools.items()}
            for d, schools in sorted(exclusions.items())
        },
    )
    manifest.add_note("clip_report", clip_report)
    manifest.add_note(
        "coverage_by_status",
        dict(coverage.group_by("status").len().sort("status").iter_rows()),
    )
    manifest.add_note("file_sizes_bytes", sizes)


# ── main ──────────────────────────────────────────────────────────────────


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    from src.etl.education.school_zones.school_attendance_zones import validate

    districts = reg.load_sources()
    aliases = reg.load_aliases()
    exclusions = reg.load_exclusions()
    check_rule_exclusions(exclusions)

    arcgis_rest.SKIPPED.clear()
    rows, geoms, clip_report, alias_obs, withheld = build_zone_rows(districts, aliases)
    # ArcGIS features read but not used: no geometry, or no school name.
    arcgis_skipped = [
        v
        for _, v in sorted(arcgis_rest.SKIPPED.items())
        if v["null_geometry"] or v["null_name"]
    ]
    df, geom_arr = zones_frame(rows, geoms)
    display = display_geometries(df, geom_arr)
    coverage = build_coverage(districts, df, geom_arr, withheld)
    school_status = build_school_status(districts, df, coverage, exclusions)
    logger.info(
        f"{df.height} zones across {df['district_code'].n_unique()} districts; "
        f"coverage status {dict(coverage.group_by('status').len().iter_rows())}"
    )

    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)
    YEAR_DIR.mkdir(parents=True, exist_ok=True)
    write_geoparquet(df, geom_arr, YEAR_DIR / ZONES_FILE, sort_by=GRAIN)
    write_geoparquet(df, display, YEAR_DIR / DISPLAY_FILE, sort_by=GRAIN)
    coverage_geoms = coverage_outlines(coverage["district_code"].to_list())
    write_geoparquet(
        coverage, coverage_geoms, YEAR_DIR / COVERAGE_FILE, sort_by=["district_code"]
    )
    # Plain Parquet (no geometry), already sorted by its grain.
    school_status.write_parquet(YEAR_DIR / STATUS_FILE)
    sizes = {
        f: (YEAR_DIR / f).stat().st_size
        for f in (ZONES_FILE, DISPLAY_FILE, COVERAGE_FILE, STATUS_FILE)
    }
    record_manifest(manifest, df, alias_obs, clip_report, coverage, exclusions, sizes)
    counts = school_status_counts(school_status)
    manifest.add_note("school_status_by_zone_status", counts["by_zone_status"])
    manifest.add_note(
        "school_status_by_no_zone_category", counts["by_no_zone_category"]
    )
    logger.info(f"{school_status.height} school status rows: {counts}")
    manifest.add_note("withheld_new_school_zones", withheld)
    manifest.add_note("arcgis_skipped_features", arcgis_skipped)
    manifest.write(GOLD_DIR)
    contract = emit_contract()
    logger.info(f"Emitted contract {contract}")

    validate.run(GOLD_DIR, raise_on_failure=True, year=YEAR)


if __name__ == "__main__":
    main()

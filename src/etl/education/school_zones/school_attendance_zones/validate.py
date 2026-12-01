"""Geometry validator for the school attendance-zone topic.

The generic contract-driven validator (``run_topic_validation``) checks fact
tables; this module checks the zone geometry, reading the files the transform
just wrote — the full-resolution GeoParquet, the display copy, and a shapefile
produced by the same export path the API serves — so a CRS or axis-order bug in
a writer cannot hide behind in-memory geometry. It writes a
``ValidationReport``-shaped ``_validation.json`` (what ``approve_topic.py``
gates on) and ``_validation_details.json`` with the per-zone test results.

Hard checks (the build fails on any):

1. ``valid_multipolygons`` — valid, non-empty MultiPolygons in lon/lat inside
   Georgia's bounding box; the GeoParquet metadata declares WKB + OGC:CRS84.
2. ``within_district`` (test B, after clipping) — each zone lies inside its
   TIGER district (plus the secondary-only extension for high school): at most
   1 m² outside, on the GeoParquet and on the shapefile.
3. ``foreign_keys`` — every ``(district_code, school_code)`` is in the schools
   dimension.
4. ``grain_unique`` and the contract's own quality SQL.
5. ``expected_schools_zoned`` — every active, non-excluded school serving a
   zoned grade has a zone at that level, and no excluded school has one.
6. ``no_overlaps_at_a_grade`` — within a district, two schools' zones that
   assign a shared grade (at the same level or not: a K-8 middle row against
   a K-6 elementary row at grade 6) overlap by at most 0.1% of the district's
   area and hold fewer than 25 2020 residents (block population apportioned by
   area share), and all of a district's undocumented overlaps at one level
   together hold at most 100 residents, unless the pair is documented in
   ``overlap_exceptions`` (a ``schools: '*'`` entry there documents a level's
   measured sliver total with its own ``max_residents``).
7. ``coverage_threshold`` — each zoned level covers at least 98% of the
   district's land (a multi-school level also 98% of its 2020 population), or
   the coverage table marks the district ``partial`` and the registry gives
   the reason (``level_notes``, ``gap_reason`` or ``held_new_schools``).
8. ``display_coverage_valid`` — the simplified display geometry is a valid
   coverage per (district, level, grade band) with the same rows.
10. ``schools_inside_own_zone`` (test A) — every zone contains its school's
    NCES point (``covers``: on the edge passes), on the GeoParquet and on the
    shapefile, except the documented exceptions in ``school_exceptions.yaml``
    (keyed with the grade band where a school has two rows at a level).
11. ``zone_grades_taught`` — a zone row assigns only grades its school taught
    in the latest GaDOE fall enrollment, and a zoned school's taught grades are
    zoned (where its district zones that grade), unless the district records a
    ``grade_corrections`` entry, a school opened since the snapshot, or a
    ``grade_causes`` entry for the school. NCES grade spans lag
    reorganizations; this is what catches a lookup naming the wrong school for
    whole grades.
12. ``school_status_*`` — the per-school status table
    (``_school_status.parquet``): its columns are the contract's; its grain
    (year, district, school) is unique and every key is in the schools
    dimension; its rows are exactly the standard districts' school
    inventories; a school is ``zoned`` if and only if it has a zone row (and
    ``zone_levels`` are those rows' levels), ``no_zone`` if and only if it is
    excluded (with a category from the enum, null otherwise); every school
    without a zone carries a reason that is a finished sentence and is the
    text its source publishes (the exclusion's rule sentence or ``reason``,
    never ``evidence``; the district's coverage reason), and a zoned school
    carries none.

Reported (never fail the build; every flag needs a cause in the report):

- ``pre_clip_outside_district`` (test B, before clipping)
- ``feeder_patterns`` (test E)
- ``zone_population_vs_enrollment`` (test F)
- ``second_copies_agree`` (test D) and ``sabs_1516_comparison`` — a low
  agreement needs a recorded cause with a ``kind``; one recorded as
  ``unexplained`` is reported as an open question, not counted explained,
  and causes covering every zone (``schools: '*'``) are listed.
- ``inferred_assignment`` — residents assigned on thin source evidence
  (digitized maps' untouched and under-half blocks, street lists' blocks by
  proximity), listing district levels above 5%; disclosure only.

Usage:
    uv run python -m src.etl.education.school_zones.school_attendance_zones.validate
"""

from __future__ import annotations

import json
import logging
from collections import defaultdict
from pathlib import Path

import numpy as np
import polars as pl
import shapely

from src.etl.education.school_zones.school_attendance_zones import _compare
from src.etl.education.school_zones.school_attendance_zones import _reference as ref
from src.etl.education.school_zones.school_attendance_zones import _registry as reg
from src.etl.education.school_zones.school_attendance_zones._inventory import (
    SCHOOLS_DIM,
    district_schools,
    is_excluded,
    school_lookup,
    standard_districts,
)
from src.etl.education.school_zones.school_attendance_zones._levels import (
    GRADES,
    LEVELS,
    grade_index,
    grades_between,
    level_of_grade,
)
from src.utils import contract_reader
from src.utils.contract_emitter import contract_path_for
from src.utils.geo import checks
from src.utils.geo.crs import area_m2, to_equal_area
from src.utils.geo.export import read_shapefile_zip, shapefile_zip_bytes
from src.utils.geo.geoparquet import (
    GeoParquetError,
    check_geo_metadata,
    read_geo_metadata,
    read_geoparquet,
)
from src.utils.validators import (
    CheckResult,
    GoldValidationError,
    ValidationReport,
    check_contract_quality_sql,
    check_foreign_keys,
)

logger = logging.getLogger(__name__)

GEORGIA_BBOX = (-85.7, 30.3, -80.7, 35.1)
MAX_OUTSIDE_M2 = 1.0
MAX_OVERLAP_SHARE = 0.001
# An undocumented overlap may hold fewer than this many 2020 residents
# (block population apportioned by the share of each block's area it covers):
# a small area share can still be a populated strip.
MAX_OVERLAP_RESIDENTS = 25.0
# All of a district's undocumented overlaps at one level together may hold at
# most this many 2020 residents: many slivers under the per-pair limit (two
# separately drawn layers) still give each of their residents two schools.
MAX_OVERLAP_RESIDENTS_TOTAL = 100.0
COVERAGE_THRESHOLD = 0.98
PRE_CLIP_SHARE_FLAG = 0.01
PRE_CLIP_WIDTH_FLAG_M = 100.0
EDGE_MAX_REACH_M = 400.0
EDGE_SMALL_MAX_REACH_M = 1000.0
FEEDER_EDGE_NOISE = 0.01
ENROLLMENT_RATIO_BAND = (0.5, 2.0)
ENROLLMENT_TOPIC = Path("data/gold/education/enrollment_by_grade")
# A grade counts as taught at a school when it has at least this many students
# and this share of the school's largest grade (stray records do not count).
GRADE_TAUGHT_MIN = 3
GRADE_TAUGHT_SHARE = 0.05

ZONES_FILE = "zones.parquet"
DISPLAY_FILE = "_zones_display.parquet"
COVERAGE_FILE = "_coverage.parquet"
STATUS_FILE = "_school_status.parquet"


def _result(
    name: str, failures: list[str], ok_msg: str, *, warn: bool = False
) -> CheckResult:
    if not failures:
        return CheckResult(name=name, status="pass", message=ok_msg)
    return CheckResult(
        name=name,
        status="warning" if warn else "fail",
        message=f"{len(failures)} issue(s)",
        details=failures[:200],
    )


def _row_keys(df: pl.DataFrame) -> list[str]:
    return [
        f"{d}/{s} {lv} {lo}-{hi}"
        for d, s, lv, lo, hi in df.select(
            "district_code", "school_code", "zone_level", "grade_low", "grade_high"
        ).iter_rows()
    ]


# ── hard checks ───────────────────────────────────────────────────────────


def check_valid_multipolygons(
    year_dir: Path, geoms: np.ndarray, df: pl.DataFrame
) -> CheckResult:
    failures: list[str] = []
    for f in (ZONES_FILE, DISPLAY_FILE, COVERAGE_FILE):
        try:
            check_geo_metadata(read_geo_metadata(str(year_dir / f)))
        except GeoParquetError as exc:
            failures.append(f"{f}: {exc}")
    keys = _row_keys(df)
    for i, reason in checks.invalid_reasons(geoms):
        failures.append(f"{keys[i]}: {reason}")
    not_multi = [
        keys[i]
        for i, g in enumerate(geoms)
        if g is not None and g.geom_type != "MultiPolygon"
    ]
    failures += [f"{k}: not a MultiPolygon" for k in not_multi]
    if len(geoms):
        inside = checks.in_lonlat_range(geoms, GEORGIA_BBOX)
        failures += [
            f"{keys[i]}: outside Georgia's bounding box (axis order?)"
            for i in np.flatnonzero(~inside)
        ]
    return _result(
        "valid_multipolygons", failures, f"{len(geoms)} valid MultiPolygons in lon/lat"
    )


def _containers(df: pl.DataFrame) -> np.ndarray:
    """Each row's container at its grades (a row's grades share one: the
    transform cuts them where an extension starts)."""
    return np.array(
        [
            ref.container(d, lv, lo)
            for d, lv, lo in df.select(
                "district_code", "zone_level", "grade_low"
            ).iter_rows()
        ],
        dtype=object,
    )


def check_within_district(
    df: pl.DataFrame, geoms: np.ndarray, label: str
) -> tuple[CheckResult, list[dict]]:
    if not len(geoms):
        return CheckResult(
            name=f"within_district_{label}", status="pass", message="no zones"
        ), []
    outside = checks.outside_area_m2(geoms, _containers(df))
    keys = _row_keys(df)
    failures = [
        f"{keys[i]}: {outside[i]:.1f} m² outside the district"
        for i in np.flatnonzero(outside > MAX_OUTSIDE_M2)
    ]
    detail = [
        {"zone": keys[i], "outside_m2": float(outside[i])}
        for i in np.argsort(-outside)[:25]
        if outside[i] > 0
    ]
    return (
        _result(
            f"within_district_{label}",
            failures,
            f"all {len(geoms)} zones inside their TIGER district (max "
            f"{outside.max():.3f} m² outside)",
        ),
        detail,
    )


def check_grain_unique(df: pl.DataFrame) -> CheckResult:
    grain = ["year", "district_code", "school_code", "zone_level", "grade_low"]
    dup = df.group_by(grain).len().filter(pl.col("len") > 1)
    return _result(
        "grain_unique",
        [str(r) for r in dup.iter_rows()],
        f"{df.height} rows unique on {grain}",
    )


def check_expected_schools(
    df: pl.DataFrame, districts: dict[str, reg.District], exclusions: dict
) -> CheckResult:
    """Hard check 5, by grade: every active, non-excluded school has zones for
    each of its grades the district publishes zones for at all; every expected
    school has a zone at its level; no excluded school has one."""
    failures: list[str] = []
    school_grades: dict[tuple[str, str], set[str]] = defaultdict(set)
    school_levels: dict[tuple[str, str], set[str]] = defaultdict(set)
    district_grades: dict[str, set[str]] = defaultdict(set)
    for d, s, lv, lo, hi in df.select(
        "district_code", "school_code", "zone_level", "grade_low", "grade_high"
    ).iter_rows():
        gs = set(grades_between(lo, hi))
        school_grades[(d, s)] |= gs
        school_levels[(d, s)].add(lv)
        district_grades[d] |= gs
    for code, district in districts.items():
        codes_here = {s for (d, s) in school_levels if d == code}
        if not district.zoned:
            if codes_here:
                failures.append(
                    f"{code}: zones published for a district not marked zoned"
                )
            continue
        excluded = {
            k for k, v in exclusions.get(code, {}).items() if not v.get("zoned")
        }
        for s in sorted(codes_here & excluded):
            failures.append(
                f"{code}/{s}: excluded school "
                f"({exclusions[code][s].get('reason')}) has a zone"
            )
        for level, codes in district.expected_schools.items():
            for s in codes:
                if level not in school_levels.get((code, s), set()):
                    failures.append(f"{code}/{s}: expected {level} school has no zone")
        for school in district_schools(district).values():
            if is_excluded(school, exclusions):
                continue
            zoned = {g for _, lo, hi in school.bands for g in grades_between(lo, hi)}
            needed = zoned & district_grades[code]
            missing = needed - school_grades.get((code, school.school_code), set())
            if missing:
                failures.append(
                    f"{code}/{school.school_code} {school.name} "
                    f"({school.grade_low}-{school.grade_high}): no zone for grade(s) "
                    f"{sorted(missing, key=grade_index)} although the district has "
                    "zones for them — add a zone or an exclusion"
                )
    return _result(
        "expected_schools_zoned", failures, "every zoned school has its zones"
    )


def _group_indices(df: pl.DataFrame, cols: list[str]) -> dict[tuple, list[int]]:
    groups: dict[tuple, list[int]] = defaultdict(list)
    for i, r in enumerate(df.select(cols).iter_rows()):
        groups[r].append(i)
    return groups


def _overlap_documented(
    entries: tuple[dict, ...], levels: set[str], pair: frozenset[str]
) -> bool:
    """A ``sources.yaml`` ``overlap_exceptions`` entry ({level, schools:
    [a, b], reason}) for this pair at the level of either row."""
    return any(
        e.get("schools") != "*"
        and frozenset(str(s) for s in e.get("schools") or ()) == pair
        and e.get("level") in levels
        for e in entries
    )


def _overlap_total_cap(entries: tuple[dict, ...], level: str) -> float:
    """The cap on a district level's undocumented overlap residents: the
    default, or a documented ``{level, schools: '*', max_residents, reason}``
    entry (many slivers between two separately drawn layers, measured and
    explained). Each pair stays under the per-pair limits either way."""
    caps = [
        float(e["max_residents"])
        for e in entries
        if e.get("schools") == "*" and e.get("level") == level
    ]
    return max([MAX_OVERLAP_RESIDENTS_TOTAL, *caps])


def check_overlaps(
    df: pl.DataFrame, geoms: np.ndarray, districts: dict[str, reg.District]
) -> tuple[CheckResult, dict]:
    """Hard check 6, by district and grade across levels: two schools' zones
    that assign a shared grade may overlap only within the per-pair limits
    (0.1% of the district's area, fewer than ``MAX_OVERLAP_RESIDENTS``), and
    all of a district's undocumented overlaps at a level together may hold at
    most ``MAX_OVERLAP_RESIDENTS_TOTAL`` residents — unless the pair is
    documented in ``overlap_exceptions``. Rows of different levels are
    compared where they share a grade (a K-8 middle row against a K-6
    elementary row at grade 6)."""
    failures: list[str] = []
    report: list[dict] = []
    keys = _row_keys(df)
    rows = list(
        df.select(
            "district_code", "school_code", "zone_level", "grade_low", "grade_high"
        ).iter_rows()
    )
    # Residents in undocumented overlaps, per (district, level of the shared
    # grade), and the number of pairs adding to it.
    totals: dict[tuple[str, str], float] = defaultdict(float)
    counts: dict[tuple[str, str], int] = defaultdict(int)
    for code, idx in _group_indices(df, ["district_code"]).items():
        code = code[0]
        if len(idx) < 2:
            continue
        entries = districts[code].overlap_exceptions if code in districts else ()
        ea = to_equal_area(geoms[idx])
        # A zone valid in lon/lat can pinch when projected: repair it for
        # measuring (its stored geometry is unchanged).
        bad = ~shapely.is_valid(ea)
        if bad.any():
            ea[bad] = shapely.make_valid(ea[bad])
        district_area: dict[str, float] = {}
        tree = shapely.STRtree(ea)
        pairs = tree.query(ea, predicate="intersects")
        for a, b in zip(*pairs, strict=True):
            if a >= b:
                continue
            ia, ib = idx[a], idx[b]
            _, sa, lv_a, lo_a, hi_a = rows[ia]
            _, sb, lv_b, lo_b, hi_b = rows[ib]
            if sa == sb:
                continue  # one school's grade-banded rows (Savannah's phase-in)
            shared = sorted(
                set(grades_between(lo_a, hi_a)) & set(grades_between(lo_b, hi_b)),
                key=grade_index,
            )
            if not shared:
                continue  # different grades: overlap is allowed (grade-banded sets)
            overlap = shapely.intersection(ea[a], ea[b])
            inter = shapely.area(overlap)
            if inter <= 0:
                continue
            if lv_a not in district_area:
                district_area[lv_a] = area_m2(
                    np.array([ref.container(code, lv_a)], dtype=object)
                )[0]
            share = inter / district_area[lv_a]
            residents = _overlap_residents(overlap)
            documented = _overlap_documented(entries, {lv_a, lv_b}, frozenset({sa, sb}))
            report.append(
                {
                    "a": keys[ia],
                    "b": keys[ib],
                    "shared_grades": f"{shared[0]}-{shared[-1]}",
                    "overlap_m2": float(inter),
                    "district_share": float(share),
                    "residents_2020": round(residents, 1),
                    "documented": documented,
                }
            )
            if documented:
                continue
            for level in {level_of_grade(g) or "elementary" for g in shared}:
                totals[(code, level)] += residents
                counts[(code, level)] += 1
            if share > MAX_OVERLAP_SHARE or residents >= MAX_OVERLAP_RESIDENTS:
                failures.append(
                    f"{keys[ia]} and {keys[ib]} overlap on grade(s) "
                    f"{shared[0]}-{shared[-1]}: {inter:,.0f} m² ({share:.3%} of the "
                    f"district, about {residents:,.0f} residents in 2020)"
                )
    caps = {
        (code, level): _overlap_total_cap(
            districts[code].overlap_exceptions if code in districts else (), level
        )
        for code, level in totals
    }
    for (code, level), total in sorted(totals.items()):
        if total > caps[(code, level)]:
            failures.append(
                f"{code} {level}: undocumented overlaps hold about {total:,.0f} "
                f"residents in 2020 across {counts[(code, level)]} pair(s) (cap "
                f"{caps[(code, level)]:.0f})"
            )
    by_level = [
        {
            "district_code": code,
            "level": level,
            "pairs": counts[(code, level)],
            "residents_2020": round(total, 1),
            "cap": caps[(code, level)],
        }
        for (code, level), total in sorted(totals.items(), key=lambda kv: -kv[1])
    ]
    largest = by_level[0]["residents_2020"] if by_level else 0
    return (
        _result(
            "no_overlaps_at_a_grade",
            failures,
            "no undocumented overlap at a shared grade above 0.1% of district area "
            f"or {MAX_OVERLAP_RESIDENTS:.0f} residents, and no district level whose "
            "undocumented overlaps together exceed its cap "
            f"({MAX_OVERLAP_RESIDENTS_TOTAL:.0f} residents, or a documented sliver "
            f"total; largest {largest:,.0f})",
        ),
        {
            # Every populated overlap, then the largest unpopulated ones.
            "pairs": sorted(
                report, key=lambda r: (-r["residents_2020"], -r["overlap_m2"])
            )[: max(50, sum(r["residents_2020"] > 0 for r in report))],
            "undocumented_by_level": by_level,
        },
    )


def _overlap_residents(overlap_ea) -> float:
    """2020 residents in an overlap (EPSG:5070), each block's population
    apportioned by the share of its area the overlap covers."""
    if overlap_ea.is_empty:
        return 0.0
    bdf, bgeoms = ref.blocks()
    tree, blocks_ea = _blocks_ea()
    hits = tree.query(overlap_ea, predicate="intersects")
    if not len(hits):
        return 0.0
    area = shapely.area(blocks_ea[hits])
    covered = shapely.area(shapely.intersection(blocks_ea[hits], overlap_ea))
    pop = bdf["population"].to_numpy()[hits]
    return float((pop * np.where(area > 0, covered / area, 0.0)).sum())


_BLOCKS_EA: tuple | None = None


def _blocks_ea():
    """The 2020 blocks in EPSG:5070 with an STRtree (built once)."""
    global _BLOCKS_EA
    if _BLOCKS_EA is None:
        _, bgeoms = ref.blocks()
        ea = to_equal_area(bgeoms)
        _BLOCKS_EA = (shapely.STRtree(ea), ea)
    return _BLOCKS_EA


def _level_reason(district: reg.District | None, level: str) -> str | None:
    """The registry's own reason a zoned level falls short: its
    ``level_notes`` entry, the district's ``gap_reason``, or a new school
    whose zone at that level is withheld (``held_new_schools``)."""
    if district is None:
        return None
    if level in district.level_notes:
        return "level_notes"
    if district.gap_reason:
        return "gap_reason"
    if any((h or {}).get("level") == level for h in district.held_new_schools.values()):
        return "held_new_schools"
    return None


def check_coverage(
    coverage: pl.DataFrame, districts: dict[str, reg.District] | None = None
) -> tuple[CheckResult, list[dict]]:
    """Hard check 7: a zoned level under ``COVERAGE_THRESHOLD`` of the
    district's land (or, for a multi-school level, of its 2020 population),
    or with no zones at all, must be marked ``partial`` and must carry a
    reason written in the registry (``level_notes``, ``gap_reason`` or
    ``held_new_schools``): the transform's measured reason alone ("zones
    cover 74.8% ...") says how short a level is, never why."""
    districts = districts if districts is not None else reg.load_sources()
    failures: list[str] = []
    short: list[dict] = []
    for r in coverage.iter_rows(named=True):
        code = r["district_code"]
        for level in LEVELS:
            status = r[f"level_status_{level}"]
            pct = r[f"pct_land_area_{level}"]
            pop = r[f"pct_population_{level}"]
            why: list[str] = []
            if r["status"] != "not_available" and status == "not_available":
                why.append("no zones")
            if pct is not None and pct < COVERAGE_THRESHOLD:
                why.append(f"{pct:.1%} of land")
            # A zoned level must also cover its population (a small, dense gap
            # passes the land test); one-school levels are exempt (their
            # shortfall is Block Assignment File blocks outside the outline).
            if status == "zoned" and pop is not None and pop < COVERAGE_THRESHOLD:
                why.append(f"{pop:.1%} of 2020 population")
            if not why:
                continue
            if r["status"] != "partial":
                failures.append(
                    f"{code} {level}: {', '.join(why)} covered but status {r['status']}"
                )
            source = _level_reason(districts.get(code), level)
            short.append(
                {
                    "district_code": code,
                    "level": level,
                    "shortfall": ", ".join(why),
                    "registry_reason": source,
                }
            )
            if source is None:
                failures.append(
                    f"{code} {level}: {', '.join(why)} covered and the registry "
                    "gives no reason (add level_notes, gap_reason or "
                    "held_new_schools)"
                )
        if r["status"] == "partial" and not r["reason"]:
            failures.append(f"{code}: partial without a reason")
    if coverage.height != len(ref.district_outlines()):
        failures.append(
            f"coverage has {coverage.height} rows, expected "
            f"{len(ref.district_outlines())}"
        )
    return (
        _result(
            "coverage_threshold",
            failures,
            "every zoned level covers >= 98% of district land (and a multi-school "
            "level >= 98% of its 2020 population), or is marked partial with a "
            f"registry reason ({len(short)} short levels, each with one)",
        ),
        short,
    )


def status_contract_columns(contract: dict) -> list[str] | None:
    """The column names the contract's ``companion_files`` entry declares for
    the school status table (``None`` when it declares none)."""
    schema = contract_reader.schema_object(contract)
    for prop in schema.get("customProperties") or []:
        if prop.get("property") != "companion_files":
            continue
        for f in prop.get("value") or []:
            if f.get("file") == STATUS_FILE and f.get("columns"):
                return [c["name"] for c in f["columns"]]
    return None


def check_school_status(
    status: pl.DataFrame,
    df: pl.DataFrame,
    coverage: pl.DataFrame,
    districts: dict[str, reg.District],
    exclusions: dict,
    *,
    year: int,
    contract_columns: list[str] | None,
    dimension_keys: frozenset[tuple[str, str]] | None = None,
) -> list[CheckResult]:
    """Hard check 12: the per-school status table against the zones, the
    registry and the schools dimension (one result per rule, each a gate)."""
    from src.etl.education.school_zones.school_attendance_zones.transform import (
        NOT_COLLECTED_REASON,
        SCHOOL_STATUS_SCHEMA,
        ZONE_STATUSES,
    )

    # Schema: the contract's columns, in order, with the build's types.
    failures: list[str] = []
    if contract_columns is None:
        failures.append("the contract's companion_files does not describe the table")
    elif status.columns != contract_columns:
        failures.append(f"contract {contract_columns} vs parquet {status.columns}")
    if dict(status.schema) != SCHOOL_STATUS_SCHEMA:
        failures.append(f"types {dict(status.schema)}, expected {SCHOOL_STATUS_SCHEMA}")
    schema = _result(
        "school_status_schema", failures, "status table columns match the contract"
    )
    if failures:
        return [schema]  # the checks below read the columns by name

    keys = ["district_code", "school_code"]
    rows = {(r["district_code"], r["school_code"]): r for r in status.to_dicts()}

    failures = [
        f"{n} null {c} value(s)"
        for c in ("year", *keys, "zone_status")
        if (n := status[c].null_count())
    ]
    failures += [
        f"{d}/{s}: year {y}, expected {year}"
        for d, s, y in status.select(*keys, "year").iter_rows()
        if y != year
    ]
    dup = status.group_by("year", *keys).len().filter(pl.col("len") > 1)
    failures += [f"duplicate {r}" for r in dup.iter_rows()]
    grain = _result(
        "school_status_grain_unique",
        failures,
        f"{status.height} rows unique on year, district_code, school_code",
    )

    if dimension_keys is None:
        dimension_keys = frozenset(
            pl.read_parquet(SCHOOLS_DIM, columns=keys).iter_rows()
        )
    fks = _result(
        "school_status_foreign_keys",
        [
            f"{d}/{s}: not in the schools dimension"
            for d, s in sorted(set(rows) - dimension_keys)
        ],
        "every status row's school is in the schools dimension",
    )

    # The row set: each standard district's inventory, no more and no fewer.
    inventory = {
        (code, s): school
        for code, district in districts.items()
        for s, school in district_schools(district).items()
    }
    failures = [
        f"{d}/{s}: in a district inventory, no row"
        for d, s in sorted(set(inventory) - set(rows))
    ]
    failures += [
        f"{d}/{s}: a row for a school in no district inventory"
        for d, s in sorted(set(rows) - set(inventory))
    ]
    row_set = _result(
        "school_status_row_set",
        failures,
        f"rows are the {len(inventory)} schools of the {len(districts)} district "
        "inventories",
    )

    # zoned <=> the school has a zone row; zone_levels are those rows' levels.
    levels_of: dict[tuple[str, str], set[str]] = defaultdict(set)
    for d, s, lv in df.select(*keys, "zone_level").iter_rows():
        levels_of[(d, s)].add(lv)
    failures = []
    for key, r in sorted(rows.items()):
        levels = levels_of.get(key)
        if r["zone_status"] not in ZONE_STATUSES:
            failures.append(f"{key[0]}/{key[1]}: zone_status {r['zone_status']!r}")
        if (r["zone_status"] == "zoned") != bool(levels):
            failures.append(
                f"{key[0]}/{key[1]}: zone_status {r['zone_status']} but "
                f"{'has' if levels else 'no'} zone rows"
            )
        expected = ", ".join(lv for lv in LEVELS if lv in levels) if levels else None
        if r["zone_levels"] != expected:
            failures.append(
                f"{key[0]}/{key[1]}: zone_levels {r['zone_levels']!r}, zones have "
                f"{expected!r}"
            )
    failures += [
        f"{d}/{s}: has zone rows, no status row"
        for d, s in sorted(set(levels_of) - set(rows))
    ]
    zoned = _result(
        "school_status_zoned_matches_zones",
        failures,
        "zoned if and only if the school has a zone; zone_levels match",
    )

    # no_zone <=> excluded; the category is the entry's, null otherwise.
    failures = []
    for key, r in sorted(rows.items()):
        where = f"{key[0]}/{key[1]}"
        school = inventory.get(key)
        excluded = school is not None and is_excluded(school, exclusions)
        if (r["zone_status"] == "no_zone") != excluded:
            failures.append(
                f"{where}: zone_status {r['zone_status']} but the school is "
                f"{'' if excluded else 'not '}excluded"
            )
        category = r["no_zone_category"]
        if r["zone_status"] != "no_zone":
            if category is not None:
                failures.append(
                    f"{where}: no_zone_category {category!r} on a "
                    f"{r['zone_status']} row"
                )
            continue
        if category not in reg.NO_ZONE_CATEGORIES:
            failures.append(f"{where}: no_zone_category {category!r} not in the enum")
        entry = exclusions.get(key[0], {}).get(key[1])
        if entry is not None and category != reg.no_zone_category(entry):
            failures.append(
                f"{where}: no_zone_category {category!r}, the exclusion gives "
                f"{reg.no_zone_category(entry)!r}"
            )
    no_zone = _result(
        "school_status_no_zone_matches_exclusions",
        failures,
        "no_zone if and only if the school is excluded; categories in the enum",
    )

    # Reasons: null when zoned; otherwise a finished sentence that is exactly
    # what its source publishes (so evidence and research notes cannot leak).
    district_reason = dict(coverage.select("district_code", "reason").iter_rows())
    failures = []
    for key, r in sorted(rows.items()):
        where, reason = f"{key[0]}/{key[1]}", r["reason"]
        if r["zone_status"] == "zoned":
            if reason is not None:
                failures.append(f"{where}: a zoned school carries a reason")
            continue
        if not reg.is_sentence(reason):
            failures.append(f"{where}: reason is not a finished sentence: {reason!r}")
            continue
        entry = exclusions.get(key[0], {}).get(key[1])
        if r["zone_status"] == "no_zone":
            if entry is not None and reason != reg.no_zone_reason(entry):
                failures.append(
                    f"{where}: reason is not the exclusion's published reason"
                )
        elif reason != (district_reason.get(key[0]) or NOT_COLLECTED_REASON):
            failures.append(f"{where}: reason is not the district's coverage reason")
    reasons = _result(
        "school_status_reasons",
        failures,
        "every school without a zone carries its published reason; zoned rows none",
    )
    return [schema, grain, fks, row_set, zoned, no_zone, reasons]


def check_display(
    df: pl.DataFrame, geoms: np.ndarray, disp_df: pl.DataFrame, disp: np.ndarray
) -> tuple[CheckResult, dict]:
    failures: list[str] = []
    if _row_keys(df) != _row_keys(disp_df):
        failures.append("display rows differ from the full-resolution rows")
        return _result("display_coverage_valid", failures, ""), {}
    keys = _row_keys(df)
    for i, reason in checks.invalid_reasons(disp):
        failures.append(f"display {keys[i]}: {reason}")
    groups = _group_indices(
        df, ["district_code", "zone_level", "grade_low", "grade_high"]
    )
    for grp, idx in groups.items():
        if len(idx) < 2:
            continue
        full_ok = bool(shapely.coverage_is_valid(to_equal_area(geoms[idx])))
        disp_ok = bool(shapely.coverage_is_valid(to_equal_area(disp[idx])))
        if full_ok and not disp_ok:
            failures.append(f"{grp}: simplification broke a valid coverage")
    full_v = sum(len(shapely.get_coordinates(g)) for g in geoms)
    disp_v = sum(len(shapely.get_coordinates(g)) for g in disp)
    stats = {"full_vertices": int(full_v), "display_vertices": int(disp_v)}
    return _result(
        "display_coverage_valid",
        failures,
        f"display coverage valid ({disp_v:,} of {full_v:,} vertices kept)",
    ), stats


def test_a_schools(
    df: pl.DataFrame, geoms: np.ndarray, exceptions: dict[str, dict], label: str
) -> tuple[CheckResult, dict]:
    """Test A: every zone contains its own school's NCES point."""
    # A district's own list wins: its schools_since_snapshot entries carry the
    # point of a school the snapshot lists as active but EDGE has not geocoded
    # yet (opened since the EDGE year), whose dimension row has none.
    lookup = school_lookup()
    for district in reg.load_sources().values():
        for code, school in district_schools(district).items():
            lookup[(district.district_code, code)] = school
    failures: list[str] = []
    documented: list[dict] = []
    tested = inside = 0
    pts, polys, idx_map = [], [], []
    keys = _row_keys(df)
    rows = list(
        df.select(
            "district_code", "school_code", "zone_level", "grade_low", "grade_high"
        ).iter_rows()
    )
    # A school with two rows at a level (grade-banded zones) needs its
    # exception keyed with the band: one band's evidence never excuses another.
    bands_at_level: dict[tuple[str, str, str], int] = defaultdict(int)
    for d, s, lv, _, _ in rows:
        bands_at_level[(d, s, lv)] += 1
    for i, (d, s, lv, _, _) in enumerate(rows):
        school = lookup.get((d, s))
        if school is None or school.latitude is None or school.longitude is None:
            failures.append(
                f"{keys[i]}: school has no coordinate in the schools dimension"
            )
            continue
        pts.append(shapely.Point(school.longitude, school.latitude))
        polys.append(geoms[i])
        idx_map.append(i)
    if pts:
        pts_a = np.array(pts, dtype=object)
        polys_a = np.array(polys, dtype=object)
        cov = checks.covers(polys_a, pts_a)
        dist = checks.point_distance_outside_m(pts_a, polys_a)
        tested = len(pts)
        inside = int(cov.sum())
        for j in np.flatnonzero(~cov):
            i = idx_map[j]
            d, s, lv, lo, hi = rows[i]
            ekey = f"{d}|{s}|{lv}|{lo}-{hi}"
            if ekey not in exceptions and bands_at_level[(d, s, lv)] == 1:
                ekey = f"{d}|{s}|{lv}"
            entry = {"zone": keys[i], "distance_outside_m": round(float(dist[j]), 1)}
            if ekey in exceptions:
                documented.append(
                    {
                        **entry,
                        "kind": exceptions[ekey].get("kind"),
                        "evidence": exceptions[ekey].get("evidence"),
                    }
                )
            else:
                failures.append(
                    f"{keys[i]}: school point {dist[j]:,.0f} m outside its own zone"
                    + (
                        f" (the school has {bands_at_level[(d, s, lv)]} {lv} rows: "
                        f'key an exception "{d}|{s}|{lv}|{lo}-{hi}")'
                        if bands_at_level[(d, s, lv)] > 1
                        else ""
                    )
                )
    stats = {"tested": tested, "inside": inside, "documented_exceptions": documented}
    msg = (
        f"{inside}/{tested} schools inside their own zone "
        f"({len(documented)} documented exceptions)"
    )
    return _result(f"schools_inside_own_zone_{label}", failures, msg), stats


# ── reported checks ───────────────────────────────────────────────────────


def _piece_cause(
    piece: dict, raw_area_m2: float, siblings: set[str], documented: str | None = None
) -> str:
    """Why a source polygon piece lies outside its TIGER district.

    - carve-out: the piece lies in a county-sibling city district.
    - edge disagreement: the zone's line and TIGER's disagree along the shared
      boundary (a different base map, a river drawn with other meanders) —
      the piece never reaches more than 400 m from the TIGER line, or reaches
      at most 1 km while holding under 1% of the zone's area. Includes pieces
      across the state line (in no Georgia district).
    - documented: the district's ``pre_clip_causes`` entry in sources.yaml
      names the cause of a piece investigated by hand.
    - unexplained: anything else — to investigate: wrong district, bad
      georeference, or a layer that is not attendance zones.
    """
    if piece["in_districts"] and set(piece["in_districts"]) <= siblings:
        return "carve-out (county-sibling district)"
    reach = piece.get("reach_m", 1e9)
    small = raw_area_m2 > 0 and piece["area_m2"] / raw_area_m2 <= PRE_CLIP_SHARE_FLAG
    if reach <= EDGE_MAX_REACH_M or (reach <= EDGE_SMALL_MAX_REACH_M and small):
        return (
            "edge disagreement with a neighbouring district's TIGER line"
            if piece["in_districts"]
            else "edge disagreement along the state line"
        )
    if documented:
        return f"documented: {documented}"
    return "unexplained"


def _documented_cause(district: reg.District | None, r: dict) -> str | None:
    """The sources.yaml ``pre_clip_causes`` text covering a clip-report row."""
    for entry in (district.pre_clip_causes if district else ()) or ():
        schools = entry.get("schools") or []
        if (
            set(r["school_code"].split(" + ")) & set(schools)
            and entry.get("level", r["zone_level"]) == r["zone_level"]
        ):
            return entry["cause"]
    return None


def report_pre_clip(
    manifest: dict, findings: dict, districts: dict[str, reg.District]
) -> tuple[CheckResult, list[dict]]:
    """Test B before clipping: source area outside the TIGER district.

    Every source polygon with more than 1% of its area outside, or an outside
    piece wider than 100 m, gets a cause per piece: a carve-out (the piece lies
    in a county-sibling city district, e.g. Buford City in Gwinnett's county
    layer), an edge disagreement (a thin piece in a neighbouring district while
    under 1% of the zone lies outside), or unexplained. Only unexplained pieces
    raise the warning; the details list every flagged polygon with its causes.
    """
    clip = (manifest.get("notes") or {}).get("clip_report") or []
    by_name = {name.lower(): code for code, name in standard_districts().items()}
    siblings = {
        code: {
            by_name.get(n.lower())
            for n in (r.get("county_siblings") or [])
            if by_name.get(n.lower())
        }
        for code, r in findings.items()
    }
    unexplained, detail = [], []
    for r in clip:
        pieces = r.get("outside_pieces") or []
        wide = [p for p in pieces if p["width_m"] > PRE_CLIP_WIDTH_FLAG_M]
        if r["outside_share"] <= PRE_CLIP_SHARE_FLAG and not wide:
            continue
        sib = siblings.get(r["district_code"], set())
        documented = _documented_cause(districts.get(r["district_code"]), r)
        causes = [
            {**p, "cause": _piece_cause(p, r["raw_area_m2"], sib, documented)}
            for p in pieces
        ]
        detail.append(
            {
                "zone": f"{r['district_code']}/{r['school_code']} {r['zone_level']}",
                "outside_share": round(r["outside_share"], 5),
                "outside_m2": round(r["outside_district_m2"]),
                "pieces": causes,
            }
        )
        bad = [c for c in causes if c["cause"] == "unexplained"]
        if bad or (r["outside_share"] > PRE_CLIP_SHARE_FLAG and not pieces):
            unexplained.append(
                f"{r['district_code']}/{r['school_code']} {r['zone_level']}: "
                f"{r['outside_share']:.1%} ({r['outside_district_m2']:,.0f} m²) "
                "outside the TIGER district before clipping; unexplained pieces: "
                + "; ".join(
                    f"{p['area_m2']:,.0f} m² wide {p['width_m']:,.0f} m in "
                    f"{p['in_districts'] or 'no district'}"
                    for p in bad[:3]
                )
            )
    return (
        _result(
            "pre_clip_outside_district",
            unexplained,
            f"{len(clip)} source polygons; {len(detail)} flagged, all with a cause "
            "(carve-out or edge disagreement)",
            warn=True,
        ),
        detail,
    )


def _zone_block_population(
    df: pl.DataFrame, geoms: np.ndarray
) -> list[dict[str, float]]:
    """Per zone: 2020 population and under-18 population by block interior point."""
    bdf, _ = ref.blocks()
    x = bdf["intpt_lon"].to_numpy()
    y = bdf["intpt_lat"].to_numpy()
    pop = bdf["population"].to_numpy()
    kids = bdf["population_under_18"].to_numpy()
    out = []
    for g in geoms:
        xmin, ymin, xmax, ymax = g.bounds
        m = (x >= xmin) & (x <= xmax) & (y >= ymin) & (y <= ymax)
        shapely.prepare(g)
        inside = np.zeros_like(m)
        inside[m] = shapely.intersects_xy(g, x[m], y[m])
        out.append(
            {
                "population": float(pop[inside].sum()),
                "under_18": float(kids[inside].sum()),
                "mask": inside,
            }
        )
    return out


def _next_grade_zones(rows: list[tuple]) -> dict[int, tuple[str, list[int]]]:
    """For each zone whose last grade ends a level band, the zones (same
    district) that serve the next grade — the zones it feeds."""
    by_district: dict[str, list[int]] = defaultdict(list)
    for i, r in enumerate(rows):
        by_district[r[0]].append(i)
    out: dict[int, tuple[str, list[int]]] = {}
    for i, (d, _s, lv, _lo, hi) in enumerate(rows):
        gi = grade_index(hi)
        if gi + 1 >= len(GRADES):
            continue
        nxt = GRADES[gi + 1]
        if level_of_grade(nxt) == level_of_grade(hi):
            continue  # feeds within its own band (a K-2 primary), not tested
        up = [
            j
            for j in by_district[d]
            if j != i and grade_index(rows[j][3]) <= gi + 1 <= grade_index(rows[j][4])
        ]
        out[i] = (nxt, up)
    return out


def report_feeders(
    df: pl.DataFrame,
    geoms: np.ndarray,
    districts: dict[str, reg.District],
    zone_pops: list[dict],
) -> tuple[CheckResult, list[dict]]:
    """Test E: each zone's population by the zones serving the next grade.

    Evaluated where a zone's last grade ends a level band (grade 05 → the
    zones serving 06; 08 → 09) and the district has two or more schools
    serving that next grade. A split under 1% of the zone's population is edge
    noise between separately drawn layers.
    """
    bdf, _ = ref.blocks()
    pop = bdf["population"].to_numpy()
    rows = list(
        df.select(
            "district_code", "school_code", "zone_level", "grade_low", "grade_high"
        ).iter_rows()
    )
    flags: list[str] = []
    splits = 0
    detail: list[dict] = []
    for i, (nxt, up) in _next_grade_zones(rows).items():
        code, school = rows[i][0], rows[i][1]
        if len({rows[j][1] for j in up}) < 2:
            continue  # one school serves the next grade: every zone feeds it
        total = zone_pops[i]["population"]
        if total <= 0:
            continue
        shares: dict[str, float] = {}
        for j in up:
            overlap = zone_pops[i]["mask"] & zone_pops[j]["mask"]
            share = float(pop[overlap].sum() / total)
            if share > 0:
                shares[rows[j][1]] = round(shares.get(rows[j][1], 0) + share, 4)
        real = {k: v for k, v in shares.items() if v >= FEEDER_EDGE_NOISE}
        uncovered = max(0.0, 1 - sum(shares.values()))
        detail.append(
            {
                "district_code": code,
                "school_code": school,
                "level": rows[i][2],
                "next_grade": nxt,
                "feeds": shares,
                "uncovered_share": round(uncovered, 4),
            }
        )
        pattern = (
            ((districts.get(code).feeders or {}).get("pattern") or {})
            if districts.get(code)
            else {}
        )
        expect = pattern.get(school)
        if expect is not None:
            expect = set(expect if isinstance(expect, list) else [expect])
            if set(real) != expect:
                flags.append(
                    f"{code}/{school} {rows[i][2]}: feeds {sorted(real)} but the "
                    f"published list says {sorted(expect)}"
                )
        elif len(real) > 1:
            # A zone splitting between next-level zones is normal; with no
            # published list to check against it is counted, not flagged.
            splits += 1
        if uncovered > FEEDER_EDGE_NOISE:
            district = districts.get(code)
            nxt_level = level_of_grade(nxt)
            cause = None
            if district is not None:
                cause = district.level_notes.get(nxt_level) or (
                    "a new school's zone is withheld (not yet in the schools "
                    "dimension): " + ", ".join(sorted(district.held_new_schools))
                    if district.held_new_schools
                    else None
                )
            detail[-1]["gap_cause"] = cause
            if not cause:
                flags.append(
                    f"{code}/{school} {rows[i][2]}: {uncovered:.1%} of its "
                    f"population has no zone for grade {nxt} — needs a cause"
                )
    return _result(
        "feeder_patterns",
        flags,
        f"feeder patterns consistent with every published list; {splits} "
        "zones split between next-level zones (normal; no list to confirm); "
        "every next-grade gap has a recorded cause",
        warn=True,
    ), detail


def _fall_enrollment() -> tuple[int | None, pl.DataFrame | None]:
    """The latest year's fall enrollment by school and grade (grade rows only)."""
    years = sorted(
        int(p.name.split("=")[1])
        for p in ENROLLMENT_TOPIC.glob("year=*")
        if (p / "schools.parquet").exists()
    )
    if not years:
        return None, None
    enr = pl.read_parquet(ENROLLMENT_TOPIC / f"year={years[-1]}" / "schools.parquet")
    if "enrollment_period" in enr.columns:
        periods = set(enr["enrollment_period"].unique())
        enr = enr.filter(
            pl.col("enrollment_period")
            == ("fall" if "fall" in periods else min(periods))
        )
    return years[-1], enr.filter(pl.col("grade_level") != "all")


def check_grades_taught(
    df: pl.DataFrame, districts: dict[str, reg.District]
) -> tuple[CheckResult, list[dict]]:
    """Hard check 11: zone grades against the grades each school teaches."""
    year, enr = _fall_enrollment()
    if enr is None:
        return (
            CheckResult(
                name="zone_grades_taught",
                status="warning",
                message="enrollment_by_grade gold not available locally",
            ),
            [],
        )
    counts: dict[tuple[str, str], dict[str, int]] = defaultdict(dict)
    for d, s, g, n in enr.select(
        "district_code", "school_code", "grade_level", "num_students"
    ).iter_rows():
        if n:
            counts[(d, s)][g] = counts[(d, s)].get(g, 0) + int(n)
    taught = {
        k: {
            g
            for g, n in v.items()
            if n >= max(GRADE_TAUGHT_MIN, GRADE_TAUGHT_SHARE * max(v.values()))
        }
        for k, v in counts.items()
    }
    zoned: dict[tuple[str, str], set[str]] = defaultdict(set)
    district_grades: dict[str, set[str]] = defaultdict(set)
    rows = list(
        df.select(
            "district_code", "school_code", "zone_level", "grade_low", "grade_high"
        ).iter_rows()
    )
    for d, s, _, lo, hi in rows:
        zoned[(d, s)] |= set(grades_between(lo, hi))
        district_grades[d] |= set(grades_between(lo, hi))

    def cause(d: str, s: str) -> str | None:
        district = districts.get(d)
        if district is None:
            return None
        if s in district.grade_corrections:
            return "grade_corrections: " + str(
                district.grade_corrections[s].get("evidence", "")
            )
        if s in district.schools_since_snapshot:
            return "opened since the snapshot"
        return district.grade_causes.get(s)

    details: list[dict] = []
    for d, s, lv, lo, hi in rows:
        span = set(grades_between(lo, hi)) - {"pk"}
        if (d, s) not in taught:
            issue = f"no {year} fall enrollment for a zoned school"
        else:
            extra = sorted(span - taught[(d, s)], key=grade_index)
            if not extra:
                continue
            issue = f"{lv} {lo}-{hi} zones grades not taught: {','.join(extra)}"
        details.append({"key": f"{d}/{s}", "issue": issue, "cause": cause(d, s)})
    for (d, s), grades in sorted(zoned.items()):
        missing = sorted(
            (taught.get((d, s), set()) & district_grades[d]) - grades - {"pk"},
            key=grade_index,
        )
        if missing:
            details.append(
                {
                    "key": f"{d}/{s}",
                    "issue": f"teaches zoned grades it has no zone for: "
                    f"{','.join(missing)}",
                    "cause": cause(d, s),
                }
            )
    open_ = [x for x in details if not x["cause"]]
    return (
        _result(
            "zone_grades_taught",
            [f"{x['key']}: {x['issue']}" for x in open_],
            f"zone grades match {year} fall enrollment "
            f"({len(details)} differences, each with a recorded cause)",
        ),
        details,
    )


def _enrollment_cause(district: reg.District, school: str) -> str | None:
    """A recorded reason a zone's population share can differ from its school's
    enrollment share: an explicit ``enrollment_causes`` entry, or a documented
    grade reorganization (the fall count predates the 2026-27 grades) or a
    school opened since the snapshot."""
    if school in district.enrollment_causes:
        return district.enrollment_causes[school]
    if school in district.grade_corrections:
        return "grade reorganization: " + str(
            district.grade_corrections[school].get("evidence", "")
        )
    if school in district.grade_causes:
        return "grade reorganization: " + district.grade_causes[school]
    if school in district.schools_since_snapshot:
        return "opened since the enrollment snapshot"
    return None


def report_enrollment(
    df: pl.DataFrame,
    zone_pops: list[dict],
    districts: dict[str, reg.District] | None = None,
) -> tuple[CheckResult, list[dict]]:
    """Test F: each school's share of under-18 zone population vs enrollment.

    Compared grade by grade among the zones serving that grade in a district
    (so grade-banded single-school levels drop out: one zone per grade has a
    ratio of 1 by construction); a zone's ratio is its median over its grades.
    """
    years = sorted(
        int(p.name.split("=")[1])
        for p in ENROLLMENT_TOPIC.glob("year=*")
        if (p / "schools.parquet").exists()
    )
    if not years:
        return (
            CheckResult(
                name="zone_population_vs_enrollment",
                status="warning",
                message="enrollment_by_grade gold not available locally",
            ),
            [],
        )
    latest = years[-1]
    enr = pl.read_parquet(ENROLLMENT_TOPIC / f"year={latest}" / "schools.parquet")
    if "enrollment_period" in enr.columns:
        periods = set(enr["enrollment_period"].unique())
        enr = enr.filter(
            pl.col("enrollment_period")
            == ("fall" if "fall" in periods else min(periods))
        )
    enr = enr.filter(pl.col("grade_level") != "all")
    by_school: dict[tuple[str, str], dict[str, int]] = defaultdict(dict)
    for d, s, g, n in enr.select(
        "district_code", "school_code", "grade_level", "num_students"
    ).iter_rows():
        if n is not None:
            by_school[(d, s)][g] = n
    rows = list(
        df.select(
            "district_code", "school_code", "zone_level", "grade_low", "grade_high"
        ).iter_rows()
    )
    per_grade: dict[tuple[str, str], list[int]] = defaultdict(list)
    for i, (d, _s, _lv, lo, hi) in enumerate(rows):
        for g in grades_between(lo, hi):
            per_grade[(d, g)].append(i)
    ratios: dict[int, list[float]] = defaultdict(list)
    for (code, grade), idx in per_grade.items():
        if len({rows[i][1] for i in idx}) < 2:
            continue
        kids = np.array([zone_pops[i]["under_18"] for i in idx])
        enrolled = np.array(
            [by_school[(code, rows[i][1])].get(grade, 0) for i in idx], dtype=float
        )
        if kids.sum() <= 0 or enrolled.sum() <= 0:
            continue
        for k, i in enumerate(idx):
            pshare = kids[k] / kids.sum()
            eshare = enrolled[k] / enrolled.sum()
            ratios[i].append(pshare / eshare if eshare > 0 else float("inf"))
    flags, detail = [], []
    lo_band, hi_band = ENROLLMENT_RATIO_BAND
    for i, rs in sorted(ratios.items()):
        ratio = float(np.median(rs))
        code, school, level = rows[i][0], rows[i][1], rows[i][2]
        detail.append(
            {
                "district_code": code,
                "school_code": school,
                "level": level,
                "grades_compared": len(rs),
                "median_ratio": round(ratio, 3),
            }
        )
        if not (lo_band <= ratio <= hi_band):
            district = (districts or {}).get(code)
            cause = _enrollment_cause(district, school) if district else None
            detail[-1]["cause"] = cause
            if not cause:
                flags.append(
                    f"{code}/{school} {level}: zone share of under-18 population is "
                    f"{ratio:.2f}x its share of enrollment (median over {len(rs)} "
                    "grades) — needs a cause"
                )
    return (
        _result(
            "zone_population_vs_enrollment",
            flags,
            f"zone population shares within 0.5-2x of enrollment shares, or the "
            f"district records why not (enrollment {latest})",
            warn=True,
        ),
        detail,
    )


# ── runner ────────────────────────────────────────────────────────────────


def _cause_summary(rows: list[dict]) -> dict:
    """Counts over the flagged rows of a comparison: explained by a cause
    naming the zone, by a ``'*'`` cause covering every zone, recorded as
    unexplained, or with no cause at all."""
    flagged = [r for r in rows if r.get("flagged")]
    kinds: dict[str, int] = defaultdict(int)
    for r in flagged:
        if r.get("cause_kind"):
            kinds[r["cause_kind"]] += 1
    return {
        "flagged": len(flagged),
        "explained_by_named_cause": sum(
            1
            for r in flagged
            if r.get("cause")
            and r.get("cause_kind") != "unexplained"
            and not r.get("cause_wildcard")
        ),
        "explained_by_wildcard_cause": [
            f"{r['district_code']}/{r['school_code']} {r['zone_level']}"
            + (f" vs {r['copy']}" if r.get("copy") else "")
            for r in flagged
            if r.get("cause_wildcard") and r.get("cause_kind") != "unexplained"
        ],
        "recorded_unexplained": sum(
            1 for r in flagged if r.get("cause_kind") == "unexplained"
        ),
        "no_cause": sum(1 for r in flagged if not r.get("cause")),
        "by_kind": dict(sorted(kinds.items())),
    }


def _summary_message(summary: dict) -> str:
    return (
        f"{summary['flagged']} below the flag: "
        f"{summary['explained_by_named_cause']} explained by a cause naming the "
        f"zone, {len(summary['explained_by_wildcard_cause'])} by a cause covering "
        f"every zone ('*'), {summary['recorded_unexplained']} recorded as "
        f"unexplained, {summary['no_cause']} with no cause"
    )


def report_sabs(
    df: pl.DataFrame,
    geoms: np.ndarray,
    masks: list[np.ndarray],
    districts: dict[str, reg.District],
) -> tuple[CheckResult, dict]:
    """Every zone against NCES SABS 2015-16 (historical). A zone of a
    multi-school level whose population agreement is under
    ``_compare.SABS_FLAG`` is a lead: it should match a known rezoning (a
    ``sabs_causes`` entry with its ``kind``). A cause of kind ``unexplained``
    is reported as such, never counted as explained."""
    rows, summary = _compare.compare_sabs(df, geoms, masks)
    flags: list[str] = []
    for r in rows:
        r["flagged"] = (
            r["method"] != "district_outline"
            and r["population_agreement"] is not None
            and r["population_agreement"] < _compare.SABS_FLAG
        )
        if r.get("cause") is None:
            district = districts.get(r["district_code"])
            r.update(
                _compare.cause_fields(
                    reg.match_cause(
                        district.sabs_causes if district else (),
                        r["school_code"],
                        r["zone_level"],
                    )
                )
            )
        else:
            r.setdefault("cause_wildcard", False)
        if not r["flagged"]:
            continue
        head = (
            f"{r['district_code']}/{r['school_code']} {r['zone_level']}: population "
            f"agreement with SABS 2015-16 {r['population_agreement']:.1%} "
            f"(area IoU {r['area_iou']:.1%})"
        )
        if not r.get("cause"):
            flags.append(f"{head} — needs a known rezoning")
        elif r.get("cause_kind") == "unexplained":
            flags.append(f"{head} — recorded as unexplained (an open question)")
    agree = [r["population_agreement"] for r in rows if r["population_agreement"]]
    summary["median_population_agreement"] = (
        round(float(np.median(agree)), 4) if agree else None
    )
    summary["causes"] = _cause_summary(rows)
    res = _result(
        "sabs_1516_comparison",
        flags,
        f"{len(rows)} zone(s) compared with SABS 2015-16",
        warn=True,
    )
    res.message = (
        f"{res.message}; {summary['zones_compared']} compared, median population "
        f"agreement {summary['median_population_agreement']}; "
        + _summary_message(summary["causes"])
    )
    return res, {"summary": summary, "zones": rows}


# A district level whose zones assign more than this share of its 2020
# residents on thin source evidence is listed by ``report_inferred``.
INFERRED_SHARE_REPORT = 0.05


def report_inferred(manifest: dict) -> tuple[CheckResult, list[dict]]:
    """Residents (2020) whose school is an inference, per district, level and
    source, from the adapters' notes in the clip report: digitized maps'
    blocks no traced colour touches and whole blocks whose winning colour
    covers under half (``snap_zone_population_*``), and street lists' blocks
    no listed street credits, given the nearest credited block's school
    (``population_by_proximity``). Disclosure only: it never fails or warns;
    the message lists the levels above ``INFERRED_SHARE_REPORT``."""
    agg: dict[tuple, dict] = {}
    for r in (manifest.get("notes") or {}).get("clip_report") or []:
        n = r.get("source_notes") or {}
        key = (r["district_code"], r["zone_level"], r["source_id"])
        if "snap_zone_population_untouched" in n:
            a = agg.setdefault(key, {"population": n.get("snap_population") or 0})
            for k in ("untouched", "under_half"):
                a[k] = a.get(k, 0) + n[f"snap_zone_population_{k}"]
        elif "population_by_proximity" in n:
            a = agg.setdefault(key, {"population": n.get("population") or 0})
            a["by_proximity"] = a.get("by_proximity", 0) + n["population_by_proximity"]
            a["max_proximity_distance_m"] = max(
                a.get("max_proximity_distance_m", 0.0), n["max_proximity_distance_m"]
            )
    rows = []
    for (code, level, source_id), a in sorted(agg.items()):
        inferred = a.get("untouched", 0) + a.get("under_half", 0)
        inferred += a.get("by_proximity", 0)
        share = inferred / a["population"] if a["population"] else 0.0
        rows.append(
            {"district_code": code, "zone_level": level, "source_id": source_id}
            | a
            | {"inferred": inferred, "share": round(share, 4)}
        )
    above = sorted(
        (r for r in rows if r["share"] > INFERRED_SHARE_REPORT),
        key=lambda r: -r["share"],
    )
    msg = (
        f"{len(rows)} digitized or street-list source level(s); "
        f"{len(above)} assign over {INFERRED_SHARE_REPORT:.0%} of their 2020 "
        "residents by inference"
        + (
            ": "
            + ", ".join(
                f"{r['district_code']} {r['zone_level']} {r['share']:.0%} "
                f"({r['inferred']:,})"
                for r in above
            )
            if above
            else ""
        )
    )
    logger.info(f"inferred_assignment: {msg}")
    return CheckResult(name="inferred_assignment", status="pass", message=msg), rows


def report_copies(
    df: pl.DataFrame,
    geoms: np.ndarray,
    masks: list[np.ndarray],
    districts: dict[str, reg.District],
) -> tuple[CheckResult, dict]:
    """Test D, reported: every zone against its second copies. A zone under
    ``_compare.TEST_D_FLAG`` needs a cause; one recorded as ``unexplained``
    is reported as such; causes covering every zone (``'*'``) are listed."""
    rows, flags = _compare.compare_copies(df, geoms, masks, districts)
    summary = _cause_summary(rows)
    res = _result(
        "second_copies_agree",
        flags,
        f"{len(rows)} zone(s) agree with their second copies or have a cause",
        warn=True,
    )
    res.message = f"{res.message}; " + _summary_message(summary)
    return res, {"summary": summary, "zones": rows}


def run(
    gold_dir: Path, *, raise_on_failure: bool = True, year: int | None = None
) -> ValidationReport:
    if year is None:
        # The partition the transform writes, so bumping its YEAR never
        # validates the previous year's folder.
        from src.etl.education.school_zones.school_attendance_zones.transform import (
            YEAR as year,
        )
    gold_dir = gold_dir.resolve()
    year_dir = gold_dir / f"year={year}"
    report = ValidationReport(topic=gold_dir.name, gold_dir=gold_dir)
    details: dict = {}

    contract = contract_reader.load_contract(
        contract_path_for("education", gold_dir.name)
    )
    df, geoms = read_geoparquet(year_dir / ZONES_FILE)
    disp_df, disp = read_geoparquet(year_dir / DISPLAY_FILE)
    coverage, _ = read_geoparquet(year_dir / COVERAGE_FILE)
    districts = reg.load_sources()
    exclusions = reg.load_exclusions()
    exceptions = reg.load_school_exceptions()
    manifest = json.loads((gold_dir / "_transform_manifest.json").read_text())

    # Schema: the parquet columns are exactly the contract's, in order.
    props = [p["name"] for p in contract_reader.schema_object(contract)["properties"]]
    cols = [*df.columns, "geometry"]
    report.checks.append(
        _result(
            "contract_schema",
            [] if props == cols else [f"contract {props} vs parquet {cols}"],
            "parquet columns match the contract",
        )
    )
    report.checks.append(check_valid_multipolygons(year_dir, geoms, df))
    res, details["within_district_geoparquet"] = check_within_district(
        df, geoms, "geoparquet"
    )
    report.checks.append(res)
    report.checks.append(
        check_foreign_keys(df, gold_dir, contract_reader.foreign_keys(contract))
    )
    report.checks.append(check_grain_unique(df))
    report.checks.append(check_contract_quality_sql(year_dir / ZONES_FILE, contract))
    report.checks.append(check_expected_schools(df, districts, exclusions))
    res, details["grades_taught"] = check_grades_taught(df, districts)
    report.checks.append(res)
    res, details["overlaps"] = check_overlaps(df, geoms, districts)
    report.checks.append(res)
    res, details["coverage"] = check_coverage(coverage, districts)
    report.checks.append(res)
    if (year_dir / STATUS_FILE).exists():
        report.checks += check_school_status(
            pl.read_parquet(year_dir / STATUS_FILE),
            df,
            coverage,
            districts,
            exclusions,
            year=year,
            contract_columns=status_contract_columns(contract),
        )
    else:
        report.checks.append(
            _result(
                "school_status_schema",
                [f"{STATUS_FILE} is missing from {year_dir.name}"],
                "",
            )
        )
    res, details["display"] = check_display(df, geoms, disp_df, disp)
    report.checks.append(res)
    res, details["test_a_geoparquet"] = test_a_schools(
        df, geoms, exceptions, "geoparquet"
    )
    report.checks.append(res)

    # The same tests on a shapefile written by the API's export path. Its
    # scratch files go under data/ (on disk), not the system temp dir: the
    # full-resolution layers run to hundreds of MB and /tmp may be a small tmpfs.
    scratch = gold_dir.parent.parent  # data/
    shp = read_shapefile_zip(
        shapefile_zip_bytes(
            df,
            geoms,
            layer_prefix="school_attendance_zones",
            layer_by="zone_level",
            tmp_dir=scratch,
        ),
        tmp_dir=scratch,
    )
    shp_df = pl.concat([a for a, _ in shp.values()], how="vertical_relaxed")
    shp_geoms = np.concatenate([g for _, g in shp.values()])
    order = np.lexsort(
        [
            shp_df["grade_low"].to_numpy(),
            shp_df["zone_level"].to_numpy(),
            shp_df["school_code"].to_numpy(),
            shp_df["district_code"].to_numpy(),
        ]
    )
    shp_df, shp_geoms = shp_df[order.tolist()], shp_geoms[order]
    report.checks.append(
        _result(
            "shapefile_rows_match",
            []
            if _row_keys(shp_df) == _row_keys(df)
            else ["shapefile rows differ from the GeoParquet rows"],
            f"shapefile carries the same {df.height} rows",
        )
    )
    if _row_keys(shp_df) == _row_keys(df):
        res, details["within_district_shapefile"] = check_within_district(
            shp_df, shp_geoms, "shapefile"
        )
        report.checks.append(res)
        res, details["test_a_shapefile"] = test_a_schools(
            shp_df, shp_geoms, exceptions, "shapefile"
        )
        report.checks.append(res)

    # Reported checks.
    findings = {
        r["district_code"]: r
        for r in (
            json.loads(line)
            for line in Path("school-zones/school-zone-findings.jsonl")
            .read_text()
            .splitlines()
            if line.strip()
        )
    }
    res, details["pre_clip"] = report_pre_clip(manifest, findings, districts)
    report.checks.append(res)
    zone_pops = _zone_block_population(df, geoms)
    res, details["feeders"] = report_feeders(df, geoms, districts, zone_pops)
    report.checks.append(res)
    res, details["enrollment"] = report_enrollment(df, zone_pops, districts)
    report.checks.append(res)
    masks = [z["mask"] for z in zone_pops]
    res, details["second_copies"] = report_copies(df, geoms, masks, districts)
    report.checks.append(res)
    res, details["sabs_1516"] = report_sabs(df, geoms, masks, districts)
    report.checks.append(res)
    res, details["inferred_assignment"] = report_inferred(manifest)
    report.checks.append(res)

    report.write_json()
    (gold_dir / "_validation_details.json").write_text(
        json.dumps(details, indent=1, default=str) + "\n"
    )
    counts = report.summary_counts
    logger.info(
        f"Geometry validation: {counts['pass']} pass, {counts['fail']} fail, "
        f"{counts['warning']} warning"
    )
    for c in report.checks:
        if c.status != "pass":
            logger.warning(f"{c.status.upper()} {c.name}: {c.message}")
            for d in (c.details or [])[:10]:
                logger.warning(f"    {d}")
    if not report.passed and raise_on_failure:
        failing = [c.name for c in report.checks if c.status == "fail"]
        raise GoldValidationError(
            f"{gold_dir.name}: geometry validation failed — {failing}"
        )
    return report


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    from src.etl.education.school_zones.school_attendance_zones.transform import (
        GOLD_DIR,
    )

    report = run(GOLD_DIR, raise_on_failure=False)
    return 0 if report.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())

"""The district outline as the zone of a single-school level.

Used by every Tier N district (one zoned school per grade), by any level of an
A/B/C district that has exactly one zoned school, and by the single-school
levels of Tier D/E districts (whose other levels have no source). The zone is
the TIGER/Line unified district boundary — plus, for the high-school level,
the secondary-only territory the district serves (Fort Benning) — and each
expected school gets one zone row per level it serves, cut to that level's
grades.

``parts: by_school`` is for a district made of separate pieces with one school
per level in each (Bryan County: North Bryan and South Bryan either side of
Fort Stewart, which TIGER leaves out of the district): each school's zone is
the piece containing its point.
"""

from __future__ import annotations

import shapely

from src.etl.education.school_zones.school_attendance_zones import _reference as ref
from src.etl.education.school_zones.school_attendance_zones._inventory import (
    district_schools,
)
from src.etl.education.school_zones.school_attendance_zones._levels import (
    grade_index,
    span_for_level,
)
from src.etl.education.school_zones.school_attendance_zones._registry import (
    District,
    RegistryError,
    ZoneSource,
)
from src.etl.education.school_zones.school_attendance_zones.adapters.base import (
    RawZone,
)

name = "district_outline"


def download(district: District, source: ZoneSource, bronze_dir, fetcher) -> None:
    """Nothing to fetch: the outline is the census reference layer."""


def extract(district: District, source: ZoneSource, bronze_dir, ctx) -> list[RawZone]:
    # The district's inventory with its registry corrections (grade spans,
    # schools opened since the snapshot), not the raw snapshot.
    schools = district_schools(district)
    by_school = source.params.get("parts") == "by_school"
    out: list[RawZone] = []
    for level in source.levels:
        codes = district.expected_schools.get(level, ())
        if not codes:
            raise RegistryError(
                f"{district.district_code}: district_outline for {level} but no "
                "expected school at that level"
            )
        geom = ref.container(district.district_code, level)
        for code in codes:
            school = schools.get(code)
            if school is None:
                raise RegistryError(
                    f"{district.district_code}/{code}: expected school is not an "
                    "active school in the schools dimension"
                )
            span = span_for_level(school.grade_low, school.grade_high, level)
            if span is None:
                raise RegistryError(
                    f"{district.district_code}/{code}: {school.name} "
                    f"({school.grade_low}-{school.grade_high}) serves no {level} grade"
                )
            # ``grades: {school_code: [low, high]}`` cuts a school's rows to the
            # grades it alone teaches (Charlton's Bethune MS shares grade 6
            # with St. George ES, so only its 07-08 is one school per grade).
            cut = (source.params.get("grades") or {}).get(code)
            if cut:
                lo = max(span[0], cut[0], key=grade_index)
                hi = min(span[1], cut[1], key=grade_index)
                if grade_index(lo) > grade_index(hi):
                    raise RegistryError(
                        f"{district.district_code}/{code}: grades {cut} leave no "
                        f"{level} grade"
                    )
                span = (lo, hi)
            zone = geom
            if by_school:
                at = shapely.Point(school.longitude or 0, school.latitude or 0)
                pieces = [g for g in shapely.get_parts(geom) if g.contains(at)]
                if not pieces:
                    raise RegistryError(
                        f"{district.district_code}/{code}: {school.name}'s point is "
                        "in no part of the district (parts: by_school)"
                    )
                zone = pieces[0]
            out.append(
                RawZone(
                    source_id=source.id,
                    zone_level=level,
                    source_school_name=school.name,
                    geometry=zone,
                    method="district_outline",
                    accuracy_class="district_outline",
                    boundary_vintage=(
                        f"TIGER/Line {ref.TIGER_VINTAGE} school district boundary"
                    ),
                    currency_status="current_presumed",
                    source_url=ref.TIGER_DISTRICTS_URL,
                    source_publisher="federal",
                    retrieved_on=ref.tiger_retrieved_on(),
                    grade_low=span[0],
                    grade_high=span[1],
                    school_code=code,
                )
            )
    return out

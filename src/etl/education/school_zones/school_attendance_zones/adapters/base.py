"""The adapter interface every zone source implements.

An adapter knows one kind of source (an ArcGIS layer, a vendor lookup API, a
GeoPDF, a raster map, a street list, the district outline). It has two jobs:

``download(district, source, bronze_dir, fetcher)``
    Fetch the raw source into ``bronze_dir`` exactly as served, through the
    shared, paced, cached :class:`Fetcher`. Never called by the transform.
``extract(district, source, bronze_dir, ctx)``
    Parse bronze (plus the git-tracked parameters) into :class:`RawZone`
    objects: one polygon per school per level as the source draws it, in
    longitude/latitude, before school matching and clipping.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field
from typing import Any, Protocol

from src.etl.education.school_zones.school_attendance_zones._registry import (
    District,
    ZoneSource,
)


@dataclass
class RawZone:
    """One source polygon, before alias matching and clipping."""

    source_id: str
    zone_level: str
    source_school_name: str
    geometry: Any  # shapely (Multi)Polygon, lon/lat
    method: str
    accuracy_class: str
    boundary_vintage: str
    currency_status: str
    source_url: str
    source_publisher: str
    retrieved_on: dt.date
    grade_low: str | None = None
    grade_high: str | None = None
    school_code: str | None = None  # set when the adapter knows it directly
    positional_rmse_m: float | None = None
    # What changed and when, for a stale_known_changes zone (sources.yaml
    # ``currency_note``); the transform fills it from the source when unset.
    currency_note: str | None = None
    # The source's grade band may list grades the school does not serve (a
    # vendor that lists next year's rising grade): cut it to the matched
    # school's zoned span, and drop the zone if nothing is left.
    grades_within_school_span: bool = False
    notes: dict[str, Any] = field(default_factory=dict)


class Adapter(Protocol):
    name: str

    def download(
        self, district: District, source: ZoneSource, bronze_dir, fetcher
    ) -> None: ...

    def extract(
        self, district: District, source: ZoneSource, bronze_dir, ctx
    ) -> list[RawZone]: ...

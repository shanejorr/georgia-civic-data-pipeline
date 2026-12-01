"""The school inventory each district's zones are checked against.

Active schools of the 180 standard districts come from the schools dimension
(NCES CCD directory snapshot). Each school is flagged with the rule-based
reasons it would get no attendance zone, using the dimension's ``charter``
flag, the NCES CCD directory's school type (``SCH_TYPE``, same year as the
dimension) and the NCES school characteristics file's virtual flag
(``VIRTUAL``, its latest year, which can trail the directory):

- ``charter`` — charter schools enroll by application, not by zone.
- ``nces_special_education`` / ``nces_vocational`` / ``nces_alternative`` —
  NCES school types 2, 3 and 4.
- ``virtual`` — NCES virtual flag.
- ``pre_k_only`` / ``no_grades`` — no zoned grade (k-12) in its span.

Rule-based exclusions are written explicitly into ``exclusions.yaml`` (with
their ``rule``) by ``seed_registry.py``; the transform re-derives them and fails
if the file has fallen out of step with the dimension. Judgment exclusions
(an alternative program NCES files as a regular school, a magnet or choice
school, a closed school still in the snapshot) are hand-entered there.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from functools import lru_cache
from pathlib import Path

import polars as pl

from src.etl.education.nces import download as nces_download
from src.etl.education.school_zones.school_attendance_zones._levels import split_span

SCHOOLS_DIM = Path("data/gold/education/_dimensions/schools.parquet")
DISTRICTS_DIM = Path("data/gold/education/_dimensions/districts.parquet")
NCES_DIRECTORY = nces_download.BRONZE_DIR / nces_download.school_directory_file(
    nces_download.CCD_YEAR
)
NCES_CHARACTERISTICS = (
    nces_download.BRONZE_DIR
    / nces_download.school_characteristics_file(nces_download.CHARACTERISTICS_YEAR)
)
NCES_TYPE_RULES = {
    2: "nces_special_education",
    3: "nces_vocational",
    4: "nces_alternative",
}


@dataclass(frozen=True)
class InventorySchool:
    district_code: str
    school_code: str
    name: str
    grade_low: str | None
    grade_high: str | None
    latitude: float | None
    longitude: float | None
    nces_school_id: str | None
    charter: bool
    nces_type: int | None
    virtual: bool
    magnet: bool

    @property
    def bands(self) -> list[tuple[str, str, str]]:
        """``(level, grade_low, grade_high)`` rows this school would zone."""
        return split_span(self.grade_low, self.grade_high)

    def rules(self) -> list[str]:
        """Rule-based exclusion reasons that apply (``[]`` = zoned candidate)."""
        out: list[str] = []
        if self.charter:
            out.append("charter")
        if self.nces_type in NCES_TYPE_RULES:
            out.append(NCES_TYPE_RULES[self.nces_type])
        if self.virtual:
            out.append("virtual")
        if self.grade_low is None or self.grade_high is None:
            out.append("no_grades")
        elif not self.bands:
            out.append("pre_k_only")
        return out


@lru_cache(maxsize=1)
def standard_districts() -> dict[str, str]:
    """``{district_code: district_name}`` for the 180 standard districts."""
    df = pl.read_parquet(DISTRICTS_DIM).filter(pl.col("district_type") == "standard")
    return dict(zip(df["district_code"], df["district_name"], strict=True))


@lru_cache(maxsize=1)
def _nces_flags() -> dict[str, dict]:
    """``{NCESSCH: {"school_type": int, "virtual": bool}}``. Virtual means
    NCES ``VIRTUAL == "FULLVIRTUAL"`` (exclusively virtual); a school the
    characteristics year does not list is not virtual."""
    types = pl.read_csv(NCES_DIRECTORY, infer_schema_length=0).select(
        "NCESSCH", pl.col("SCH_TYPE").cast(pl.Int64).alias("school_type")
    )
    virtual = pl.read_csv(NCES_CHARACTERISTICS, infer_schema_length=0).select(
        "NCESSCH", (pl.col("VIRTUAL") == "FULLVIRTUAL").alias("virtual")
    )
    df = types.join(virtual, on="NCESSCH", how="left")
    return {
        r["NCESSCH"]: {"school_type": r["school_type"], "virtual": bool(r["virtual"])}
        for r in df.iter_rows(named=True)
    }


@lru_cache(maxsize=1)
def load_inventory() -> dict[str, tuple[InventorySchool, ...]]:
    """Active schools of the standard districts, grouped by district."""
    districts = standard_districts()
    flags = _nces_flags()
    df = (
        pl.read_parquet(SCHOOLS_DIM)
        .filter(pl.col("active") & pl.col("district_code").is_in(list(districts)))
        .sort("district_code", "school_code")
    )
    out: dict[str, list[InventorySchool]] = {d: [] for d in districts}
    for r in df.iter_rows(named=True):
        n = flags.get(r["nces_school_id"] or "", {})
        out[r["district_code"]].append(
            InventorySchool(
                district_code=r["district_code"],
                school_code=r["school_code"],
                name=r["school_name"],
                grade_low=r["grade_low"],
                grade_high=r["grade_high"],
                latitude=r["latitude"],
                longitude=r["longitude"],
                nces_school_id=r["nces_school_id"],
                charter=bool(r["charter"]),
                nces_type=n.get("school_type"),
                virtual=n.get("virtual", False),
                # No NCES file in bronze carries a magnet flag (Urban's
                # directory, the earlier source, had none for Georgia).
                magnet=False,
            )
        )
    return {d: tuple(v) for d, v in out.items()}


def school_lookup() -> dict[tuple[str, str], InventorySchool]:
    """``{(district_code, school_code): school}`` over the active inventory."""
    return {
        (s.district_code, s.school_code): s
        for schools in load_inventory().values()
        for s in schools
    }


@lru_cache(maxsize=1)
def _all_dimension_keys() -> frozenset[tuple[str, str]]:
    df = pl.read_parquet(SCHOOLS_DIM, columns=["district_code", "school_code"])
    return frozenset(df.iter_rows())


def since_snapshot_school(
    district_code: str, school_code: str, spec: dict
) -> InventorySchool:
    """An InventorySchool for a school opened after the dimension's snapshot.

    The key must exist in the schools dimension (an inactive row); its grades
    and test-A point come from ``sources.yaml`` (``schools_since_snapshot``).
    """
    if (district_code, school_code) not in _all_dimension_keys():
        raise KeyError(
            f"{district_code}/{school_code} is not in the schools dimension at all — "
            "list it under held_new_schools instead"
        )
    grades = spec.get("grades") or [None, None]
    point = spec.get("point") or [None, None]
    return InventorySchool(
        district_code=district_code,
        school_code=school_code,
        name=spec.get("name") or school_code,
        grade_low=grades[0],
        grade_high=grades[1],
        latitude=point[1],
        longitude=point[0],
        nces_school_id=None,
        charter=False,
        nces_type=None,
        virtual=False,
        magnet=False,
    )


def district_schools(district) -> dict[str, InventorySchool]:
    """``{school_code: school}``: a district's active inventory plus the schools
    it declares as opened since the snapshot, with its ``grade_corrections``
    applied."""
    out = {s.school_code: s for s in load_inventory()[district.district_code]}
    for code, spec in district.schools_since_snapshot.items():
        out[code] = since_snapshot_school(district.district_code, code, spec)
    for code, spec in district.grade_corrections.items():
        if code not in out:
            raise KeyError(
                f"{district.district_code}/{code}: grade correction for a school "
                "not in the active inventory"
            )
        low, high = spec["grades"]
        out[code] = replace(out[code], grade_low=str(low), grade_high=str(high))
    return out


def is_excluded(
    school: InventorySchool, exclusions: dict[str, dict[str, dict]]
) -> bool:
    """Whether an active school gets no zone.

    An ``exclusions.yaml`` entry decides when present: it excludes the school
    unless it carries ``zoned: true`` — the override for a school a rule would
    exclude but which has an attendance zone (a conversion charter school such
    as Cobb's Walton High). Otherwise the rule-based reasons decide.
    """
    entry = exclusions.get(school.district_code, {}).get(school.school_code)
    if entry is not None:
        return not entry.get("zoned", False)
    return bool(school.rules())


def zoned_candidates(
    district_code: str, exclusions: dict[str, dict[str, dict]]
) -> list[InventorySchool]:
    """Active schools of a district that are expected to have a zone."""
    return [
        s for s in load_inventory()[district_code] if not is_excluded(s, exclusions)
    ]

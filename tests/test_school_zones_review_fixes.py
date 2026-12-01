"""Unit tests for the fixes to the 2026-09-29 independent review (synthetic, no
gold, no network; runs in CI).

- Tier D/E districts may publish the outline of their single-school levels,
  and ``district_outline`` cuts a school to the grades it alone teaches.
- Street listings: a workbook is kept in bronze as ``[sheet, *kept cells]``
  with house-number qualifiers stripped; the Gordon (worksheet per school) and
  Rockdale (street / house range) parsers; a segment's primary name wins over
  an alternate name; quadrant-free matching; reviewed street aliases.
- The overlap check fails an undocumented overlap on residents, not only on
  area, and skips one school's own grade-banded rows.
"""

from __future__ import annotations

import csv
import io

import numpy as np
import openpyxl
import polars as pl
import pytest
import shapely

from src.etl.education.school_zones._digitize import streets
from src.etl.education.school_zones.school_attendance_zones import _registry as reg
from src.etl.education.school_zones.school_attendance_zones import validate
from src.etl.education.school_zones.school_attendance_zones._inventory import (
    InventorySchool,
)
from src.etl.education.school_zones.school_attendance_zones.adapters import (
    district_outline,
    street_formats,
    street_list,
)


# ── Tier D/E single-school levels ──────────────────────────────────────────
def test_de_district_with_outline_zones_is_zoned(tmp_path):
    path = tmp_path / "sources.yaml"
    path.write_text(
        """
districts:
  "601":
    name: Appling County
    tier: E
    terms: {redistribution: allowed, summary: TIGER}
    zones:
    - {id: outline, adapter: district_outline, levels: [middle, high]}
    expected_schools: {middle: ["0195"], high: ["0103"]}
    level_notes: {elementary: no published elementary boundary}
    best_lead: ask the district
  "602":
    name: Atkinson County
    tier: E
    blocker: nothing published
    best_lead: ask the district
"""
    )
    d = reg.load_sources(path)
    assert d["601"].zoned and d["601"].zones[0].levels == ("middle", "high")
    assert not d["602"].zoned


def test_de_district_with_zones_needs_terms(tmp_path):
    path = tmp_path / "sources.yaml"
    path.write_text(
        'districts:\n  "601": {name: x, tier: E, '
        "zones: [{id: outline, adapter: district_outline, levels: [high]}]}\n"
    )
    with pytest.raises(reg.RegistryError):
        reg.load_sources(path)


def _school(code, low, high):
    return InventorySchool(
        district_code="624",
        school_code=code,
        name=f"School {code}",
        grade_low=low,
        grade_high=high,
        latitude=30.9,
        longitude=-82.0,
        nces_school_id=None,
        charter=False,
        nces_type=1,
        virtual=False,
        magnet=False,
    )


def test_district_outline_cuts_a_school_to_its_own_grades(monkeypatch):
    box = shapely.box(-82.2, 30.7, -81.9, 31.0)
    monkeypatch.setattr(district_outline.ref, "container", lambda *a, **k: box)
    monkeypatch.setattr(district_outline.ref, "tiger_retrieved_on", lambda: None)
    monkeypatch.setattr(
        district_outline,
        "district_schools",
        lambda d: {
            "0112": _school("0112", "05", "08"),
            "0287": _school("0287", "09", "12"),
        },
    )
    district = reg.District(
        district_code="624",
        name="Charlton County",
        tier="E",
        terms={"redistribution": "allowed"},
        zones=(),
        expected_schools={"middle": ("0112",), "high": ("0287",)},
    )
    source = reg.ZoneSource(
        id="outline",
        adapter="district_outline",
        levels=("middle", "high"),
        params={"grades": {"0112": ["07", "08"]}},
    )
    raws = district_outline.extract(district, source, None, None)
    spans = {(r.school_code, r.zone_level): (r.grade_low, r.grade_high) for r in raws}
    assert spans == {("0112", "middle"): ("07", "08"), ("0287", "high"): ("09", "12")}
    bad = reg.ZoneSource(
        id="outline",
        adapter="district_outline",
        levels=("middle",),
        params={"grades": {"0112": ["09", "12"]}},
    )
    with pytest.raises(reg.RegistryError):
        district_outline.extract(district, bad, None, None)


# ── street listings ────────────────────────────────────────────────────────
def _xlsx(sheets: dict[str, list[tuple]]) -> bytes:
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    for title, rows in sheets.items():
        ws = wb.create_sheet(title)
        for row in rows:
            ws.append(list(row))
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def test_workbook_projection_keeps_only_streets_and_strips_house_numbers():
    content = _xlsx(
        {
            "BES": [
                (None, "BELWOOD ELEMENTARY", None),
                ("PINE LN (#105 & #115)", "NOTE WITH A HOUSE #113", "BES-2"),
                ("AZALEA DR / OFF RIPS RD", "NOT TRAVELED", "BES-3"),
            ],
            "RBMS-SHS": [("ALEX COURT", "WILLOW GROVE SUBD", "RBE-3")],
        }
    )
    out = street_list._project_xlsx(content, [0], strip_numbers=True).decode()
    rows = list(csv.reader(io.StringIO(out)))
    assert rows == [
        ["BES", "PINE LN"],
        ["BES", "AZALEA DR / OFF RIPS RD"],
        ["RBMS-SHS", "ALEX COURT"],
    ]
    assert "#" not in out and "NOTE" not in out


def test_sheet_rows_parser_maps_worksheets_to_schools(tmp_path):
    path = tmp_path / "road_list.csv"
    path.write_text(
        "BES,PINE LN\nBES,AZALEA DR / OFF RIPS RD\nBES,=HYPERLINK(SES!A2)\n"
        "RBMS-SHS,ALEX COURT\nXYZ,UNKNOWN RD\n"
    )
    params = {
        "sheets": {
            "BES": {"elementary": "BES"},
            "RBMS-SHS": {"middle": "RBMS", "high": "SHS"},
        }
    }
    rows, stats = street_formats.sheet_rows_csv(path, params)
    assert [(r.street, r.schools) for r in rows] == [
        ("PINE LN", {"elementary": "BES"}),
        ("AZALEA DR", {"elementary": "BES"}),
        ("ALEX COURT", {"middle": "RBMS", "high": "SHS"}),
    ]
    assert stats == {"rows_skipped": 2}


def test_rockdale_parser_reads_both_sides_of_a_street(tmp_path):
    header = ("STREET NAME", None, "FROM", "TO", "ZIP", "ES", "MS", "HS")
    left = (
        "1st",
        "Ave",
        600,
        720,
        30012,
        "Shoal Creek Elementary",
        "Edwards Middle",
        "Rockdale High",
    )
    right = (
        "1st",
        "Ave",
        601,
        721,
        30012,
        "Shoal Creek Elementary",
        "Edwards Middle ",
        "Rockdale High",
    )
    null = ("Oak", "St", 1, 99, 30012, "Sims Elementary", "Davis Middle", "<Null>")
    path = tmp_path / "table.xlsx"
    path.write_bytes(
        _xlsx(
            {
                "Sheet1": [
                    (*header, None, *header),
                    (*left, None, *right),
                    (*null, None, *([None] * 8)),
                ]
            }
        )
    )
    rows, stats = street_formats.rockdale_xlsx(path, {})
    assert [(r.street, r.low, r.high, r.parity, r.zip) for r in rows] == [
        ("1st Ave", 600, 720, "even", "30012"),
        ("1st Ave", 601, 721, "odd", "30012"),
    ]
    assert rows[1].schools["middle"] == "Edwards Middle"
    assert stats == {"rows_dropped_unreadable": 1}


def test_normalize_can_drop_quadrants():
    assert streets.normalize("Abbott Rd SW", drop_directionals=True) == "ABBOTT RD"
    assert streets.normalize("ABBOTT RD", drop_directionals=True) == "ABBOTT RD"
    assert streets.normalize("Abbott Rd SW") != streets.normalize("Abbott Rd")
    assert streets.normalize("Allen Lp") == streets.normalize("Allen Loop")


def _one_street(fullname, altnames, rows, **kw):
    """One segment between two blocks; returns the list code per block."""
    line = shapely.LineString([(0.0, 0.0005), (0.002, 0.0005)])
    blocks = {
        "L": shapely.box(0.0, 0.0005, 0.002, 0.001),
        "R": shapely.box(0.0, 0.0, 0.002, 0.0005),
    }
    edge = {
        "FULLNAME": fullname,
        "ALTNAMES": altnames,
        "TFIDL": "1",
        "TFIDR": "2",
        "LFROMADD": "1128",
        "LTOADD": "1224",
        "RFROMADD": "1129",
        "RTOADD": "1225",
    }
    zones, _, _ = streets.assign_blocks(
        rows,
        [edge],
        np.array([line], dtype=object),
        {"1": "L", "2": "R"},
        {"1": None, "2": None},
        blocks,
        ["elementary"],
        **kw,
    )
    return {b: code for code, bl in zones["elementary"].items() for b in bl}


def test_primary_name_rows_win_over_alternate_name_rows():
    rows = [
        streets.Row(
            street="3rd Ave N", schools={"elementary": "ETON"}, low=1128, high=1224
        ),
        streets.Row(
            street="US Hwy 411", schools={"elementary": "CHAT"}, low=1000, high=1400
        ),
    ]
    got = _one_street("N 3rd Ave", ["US Hwy 411"], rows)
    assert got == {"L": "ETON", "R": "ETON"}


def test_alternate_name_used_when_the_primary_has_no_row():
    rows = [
        streets.Row(
            street="US Hwy 411", schools={"elementary": "CHAT"}, low=1000, high=1400
        )
    ]
    assert _one_street("N 3rd Ave", ["US Hwy 411"], rows) == {"L": "CHAT", "R": "CHAT"}


def test_street_aliases_and_quadrant_free_matching():
    rows = [streets.Row(street="CASALOMA TRL", schools={"elementary": "A"})]
    assert _one_street("Casa Loma Trl", [], rows) == {}  # unmatched: nearest-free
    got = _one_street(
        "Casa Loma Trl", [], rows, street_aliases={"CASALOMA TRL": "Casa Loma Trl"}
    )
    assert got == {"L": "A", "R": "A"}
    rows = [streets.Row(street="ABBOTT RD", schools={"elementary": "B"})]
    assert _one_street("Abbott Rd SW", [], rows) == {}
    assert _one_street("Abbott Rd SW", [], rows, drop_directionals=True) == {
        "L": "B",
        "R": "B",
    }


# ── overlaps counted in residents ──────────────────────────────────────────
@pytest.fixture
def one_block(monkeypatch):
    """A long district (1 degree wide) whose west edge is one narrow block of
    1,000 residents: an overlap covering the block is a tiny share of the
    district's area but holds many people."""
    district = shapely.box(-84.0, 33.0, -83.0, 33.009)
    block = shapely.box(-84.0, 33.0, -83.9999, 33.009)
    monkeypatch.setattr(validate.ref, "container", lambda *a, **k: district)
    monkeypatch.setattr(
        validate.ref,
        "blocks",
        lambda: (pl.DataFrame({"population": [1000]}), np.array([block], dtype=object)),
    )
    monkeypatch.setattr(validate, "_BLOCKS_EA", None)
    return district


def _zones(rows):
    df = pl.DataFrame(
        [r[:4] for r in rows],
        schema=["district_code", "school_code", "zone_level", "grade_low"],
        orient="row",
    ).with_columns(pl.lit("05").alias("grade_high"))
    return df, np.array([r[4] for r in rows], dtype=object)


def _district(overlaps=()):
    return {
        "601": reg.District(
            district_code="601",
            name="x",
            tier="A",
            terms={},
            zones=(),
            expected_schools={},
            overlap_exceptions=tuple(overlaps),
        )
    }


def test_small_populated_overlap_fails_unless_documented(one_block):
    west = shapely.box(-84.0, 33.0, -83.5, 33.009)
    east = shapely.box(-83.5, 33.0, -83.0, 33.009)

    def run(width, overlaps=()):
        strip = shapely.box(-84.0, 33.0, -84.0 + width, 33.009)
        df, geoms = _zones(
            [
                ("601", "0001", "elementary", "k", west),
                ("601", "0002", "elementary", "k", shapely.union(east, strip)),
            ]
        )
        res, detail = validate.check_overlaps(df, geoms, _district(overlaps))
        return res, detail["pairs"]

    # 1% of the block: 10 residents, a sliver — passes.
    res, report = run(0.000001)
    assert report[0]["residents_2020"] == pytest.approx(10.0, rel=0.05)
    assert res.status == "pass"
    # The whole block: 1,000 residents on 0.01% of the district's area.
    res, report = run(0.0001)
    assert report[0]["district_share"] < validate.MAX_OVERLAP_SHARE
    assert report[0]["residents_2020"] == pytest.approx(1000.0, rel=0.05)
    assert res.status == "fail"
    documented = [{"level": "elementary", "schools": ["0001", "0002"], "reason": "r"}]
    res, _ = run(0.0001, documented)
    assert res.status == "pass"


def test_one_schools_grade_banded_rows_never_conflict(one_block):
    whole = one_block
    df, geoms = _zones(
        [
            ("601", "0001", "elementary", "k", whole),
            ("601", "0001", "elementary", "03", whole),
        ]
    )
    res, report = validate.check_overlaps(df, geoms, _district())
    assert res.status == "pass" and report["pairs"] == []


def test_ranged_alternate_name_row_beats_unranged_primary_row():
    """Murray's State Rte 2 is also GA 52: the listing's ranged Hwy 52 rows
    win over its unranged Hwy 2 rows."""
    rows = [
        streets.Row(street="Hwy 2", schools={"elementary": "NW"}),
        streets.Row(
            street="Hwy 52 Fort Mtn.",
            schools={"elementary": "CHAT"},
            low=884,
            high=11590,
        ),
    ]
    got = _one_street("State Rte 2", ["State Rte 52"], rows)
    assert got == {"L": "CHAT", "R": "CHAT"}

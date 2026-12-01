"""Second-copy parsers and bronze redaction added for the round-2 accuracy
leads (Lee, Clarke, McDuffie street lists; Find My School and Infofinder phone
fields). Synthetic inputs; no bronze or gold."""

import json

import pytest

from src.etl.education.school_zones.school_attendance_zones._registry import (
    load_sources,
)
from src.etl.education.school_zones.school_attendance_zones.adapters import (
    findmyschool,
    infofinder,
    street_formats,
)


def _csv(tmp_path, text: str):
    path = tmp_path / "list.csv"
    path.write_text(text)
    return path


def test_zone_range_csv_reads_zone_street_and_range(tmp_path):
    path = _csv(
        tmp_path,
        "W,ACACIA CT,100,117\n"
        "E,ARMENA RD (N),525,100\n"
        "E,PHILEMA RD S (odd),1289,1709\n"
        "W,PHILEMA RD S-all ages,100,655\n"
        "X,NOT A ZONE,100,199\n",
    )
    rows, stats = street_formats.zone_range_csv(
        path, {"zones": {"W": "West Zone", "E": "East Zone"}}
    )
    assert [(r.street, r.low, r.high, r.parity) for r in rows] == [
        ("ACACIA CT", 100, 117, None),
        ("ARMENA RD", 100, 525, None),
        ("PHILEMA RD S", 1289, 1709, "odd"),
        ("PHILEMA RD S", 100, 655, None),
    ]
    assert rows[0].schools["elementary"] == "West Zone"
    assert rows[1].schools["middle"] == "East Zone"
    assert stats == {"rows_dropped_unreadable": 1}


CLARKE = {
    "codes": {
        "elementary": ["Barrow", "Bettye H. Holston", "Barnett Shoals", "Elementary C"],
        "middle": ["Clarke Middle", "Hilsman"],
        "high": ["Clarke Central", "Cedar Shoals"],
    }
}


def test_columns_csv_reads_ranges_zip_and_notes(tmp_path):
    path = _csv(
        tmp_path,
        "Street,Parameters,Elementary Zone,Middle Zone,High Zone\n"
        "BAXTER ST,1000 and above,Bettye H. Holston,Clarke Middle,Clarke Central\n"
        "BAXTER ST,Below 1000,Barrow,Clarke Middle,Clarke Central\n"
        "BAILEY ST,30605,Barnett Shoals,Hilsman,Cedar Shoals\n"
        "DEARING ST,458 and below,Barrow,Clarke Middle,Clarke Central\n"
        "AG DR,,Barrow,Clarke Middle,Clarke Central\n"
        "CORNELIA DR,Madison County,,,\n",
    )
    rows, stats = street_formats.columns_csv(path, CLARKE)
    got = {(r.street, r.low, r.high, r.zip): r.schools["elementary"] for r in rows}
    assert got == {
        ("BAXTER ST", 1000, 10**6, None): "Bettye H. Holston",
        ("BAXTER ST", 0, 999, None): "Barrow",
        ("BAILEY ST", None, None, "30605"): "Barnett Shoals",
        ("DEARING ST", 0, 458, None): "Barrow",
        ("AG DR", None, None, None): "Barrow",
    }
    assert stats == {"rows_dropped_unreadable": 1}  # the out-of-county row


def test_bus_columns_csv_credits_each_zone_with_a_bus(tmp_path):
    path = _csv(
        tmp_path,
        "2025-2026 Year,Road/Street,DES PM,MES PM,NES PM\n"
        "2025-2026 Year,Adair,27,,\n"
        "2025-2026 Year,Abbott Drive,,6,6\n"
        "2025-2026 Year,Adams Ave.,27,33,\n"
        "2025-2026 Year,Unserved Rd,,,\n",
    )
    rows, stats = street_formats.bus_columns_csv(
        path,
        {"bus_columns": {"Dearing Elementary": [0], "Thomson Area Schools": [1, 2]}},
    )
    assert [(r.street, r.schools["elementary"]) for r in rows] == [
        ("Adair", "Dearing Elementary"),
        ("Abbott Drive", "Thomson Area Schools"),
        ("Adams Ave", "Dearing Elementary"),
        ("Adams Ave", "Thomson Area Schools"),
    ]
    assert stats == {"rows_skipped": 2}  # the header and the unserved road


def test_findmyschool_redact_drops_phone_fields_at_any_depth():
    doc = {
        "code": "1300420",
        "phone": "(555)555-0100",
        "schools": [{"name": "A", "phone": "(555)555-0101", "feature": {"x": 1}}],
    }
    assert findmyschool.redact(doc) == {
        "code": "1300420",
        "schools": [{"name": "A", "feature": {"x": 1}}],
    }


def test_infofinder_redact_client_drops_phone_and_bulletins():
    raw = json.dumps(
        {
            "id": "X",
            "phone": "555-555-0100",
            "bulletinEnglish": "<p>Call 555-555-0100</p>",
            "bulletinSpanish": "<p>Llame al 555-555-0100</p>",
            "lastUpdatedStr": "09/22/2026",
            "schools": [{"schoolId": "1"}],
        }
    ).encode()
    doc = json.loads(infofinder.redact_client(raw))
    assert doc == {
        "id": "X",
        "lastUpdatedStr": "09/22/2026",
        "schools": [{"schoolId": "1"}],
    }


@pytest.mark.parametrize(
    ("code", "copy_id"),
    [
        ("688", "streets_2022_pk5"),
        ("688", "streets_2022_612"),
        ("629", "street_index"),
        ("697", "bus_roads_2026"),
        ("611", "planning_units"),
    ],
)
def test_new_second_copies_are_registered(code, copy_id):
    district = load_sources()[code]
    assert copy_id in {c.id for c in district.copies}


def test_reassigns_name_their_copies():
    """Every ``reassign`` of the round-2 leads names a registered copy."""
    sources = load_sources()
    for code, source_id in (("688", "zonemap_2005"), ("629", "county_gis")):
        district = sources[code]
        source = next(z for z in district.zones if z.id == source_id)
        copies = {c.id for c in district.copies}
        specs = source.params["reassign"]
        assert specs and all(s["copy"] in copies for s in specs)

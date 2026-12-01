"""Tests for the OASIS Data Table Tool payload builder and response decoder.

Fixtures are the live mortality page's script and option lists (2026-10-23)
plus a trimmed copy of its controls (``tests/fixtures/health_oasis/``). The
expected payload is the one that, sent to the live endpoint, reproduced the
doc's probe: Georgia 2024, NCHS "All NCHS Rankable Causes", 96,886 deaths.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from src.etl.health.oasis import _dtt

FIX = Path(__file__).parent / "fixtures" / "health_oasis"


@pytest.fixture(scope="module")
def page() -> _dtt.DttPage:
    script = _dtt.parse_page_script(
        (FIX / "wq.page.mortality.js").read_text("utf-8-sig")
    )
    html = _dtt.parse_page_html((FIX / "mortality.html").read_text())
    options = {
        key: json.loads((FIX / rel).read_text("utf-8-sig"))
        for key, rel in script.catalog.items()
    }
    return _dtt.DttPage(script, html, options)


def test_parse_script(page):
    s = page.script
    assert s.module == "mortality"
    assert s.endpoint == "Mortality/GetData"
    assert s.catalog["causes"] == "data/causes.json"
    kinds = {f.name: (f.kind, f.target) for f in s.payload}
    assert kinds["CauseSource"] == ("text", "drp1")
    assert kinds["CauseParentFirstItem"] == ("first", "lst1")
    assert kinds["CauseTypes"] == ("list", "lst1")
    assert kinds["stratifySES"] == ("checked", "chkStratifySES")
    assert kinds["stratifyCause"] == ("literal", True)
    assert [r.name for r in s.row_dims] == [
        "Race",
        "Cause",
        "Age",
        "Sex",
        "Ethnicity",
        "Education",
        "SES Vulnerability",
    ]
    assert page.html.anti_token == "TEST-TOKEN"


def test_payload_no_breakdown_matches_live_probe(page):
    payload = page.build_payload(
        geographies=["Georgia", "Cobb"],
        year="2024",
        measures=["Deaths", "Death Rate", "Age-Adjusted Death Rate"],
        cause_source="NCHS Rankable Causes",
        causes=["All NCHS Rankable Causes"],
    )
    # stratifyRace/Sex/Ethnicity are absent: the page has no such checkboxes,
    # so jQuery's undefined drops them from the JSON.
    assert payload == {
        "GeoType": "Counties",
        "Geographies": ["Georgia", "Cobb"],
        "Times": ["2024"],
        "Measure": ["Deaths", "Death Rate", "Age-Adjusted Death Rate"],
        "AgeType": "Detailed Age Groups",
        "Ages": ["All Detailed Ages"],
        "Race": ["All Races"],
        "Education": ["All Educations PPOR"],
        "Ethnicity": ["All Ethnicities"],
        "Sex": ["All Sexes"],
        "CauseTypes": ["All NCHS Rankable Causes"],
        "CauseParentFirstItem": "All NCHS Rankable Causes",
        "CauseSource": "NCHS Rankable Causes",
        "SES": ["All Social Vulnerability Indexes"],
        "stratifyCause": True,
        "stratifyAge": False,
        "stratifyEducation": False,
        "stratifySES": False,
    }
    assert page.row_dims(payload) == ["Geography"]


def test_payload_race_eth_and_ses(page):
    p = page.build_payload(
        geographies=["Georgia"], year="2024", measures=["Deaths"], breakdown="race-eth"
    )
    assert p["Race"] == page.list_values("lstRace") and len(p["Race"]) == 8
    assert p["Ethnicity"] == ["All Ethnicities", "Hispanic", "Not Hispanic", "Unknown"]
    assert p["Sex"] == ["All Sexes"] and p["SES"] == [
        "All Social Vulnerability Indexes"
    ]
    assert p["stratifySES"] is False
    # default cause grouping is the page's: OASIS Detailed Causes
    assert p["CauseSource"] == "OASIS Detailed Causes"
    assert p["CauseTypes"] == ["All Causes"] == [p["CauseParentFirstItem"]]
    assert page.row_dims(p) == ["Geography", "Race", "Ethnicity"]

    p = page.build_payload(
        geographies=["Georgia"], year="2024", measures=["Deaths"], breakdown="ses"
    )
    assert p["stratifySES"] is True and len(p["SES"]) == 6
    assert page.row_dims(p) == ["Geography", "SES Vulnerability"]


def test_breakdown_needs_control(page):
    assert not page.offers("payer")
    with pytest.raises(_dtt.PageConfigError):
        page.build_payload(
            geographies=["Georgia"], year="2024", measures=["Deaths"], breakdown="payer"
        )


def test_expected_rows_matches_measured_request(page):
    geos = [
        g
        for g in page.list_values("lstGeo", "Counties")
        if g not in ("Rural", "Nonrural")
    ]
    causes = page.list_values("lst1", "NCHS Rankable Causes")[:5]
    p = page.build_payload(
        geographies=geos,
        year="2024",
        measures=["Deaths"],
        breakdown="race-eth",
        cause_source="NCHS Rankable Causes",
        causes=causes,
    )
    dims = page.row_dims(p)
    assert dims == ["Geography", "Race", "Cause", "Ethnicity"]
    # measured live 2026-10-23: 43,470 rows = 161 x 9 x 6 x 5
    assert _dtt.expected_rows(p, dims, page.script.row_dims) == 43_470
    assert _dtt.allowed_row_counts(p, dims, page.script.row_dims) == {
        43_470,
        161 * 9 * 5 * 5,
    }


def test_flatten_causes_orders_all_first_and_dedupes():
    data = {
        "B": [{"value": "b1"}, {"value": "x"}],
        "All Causes": [{"value": "all"}],
        "C": [{"value": "x"}, {"value": "c1"}],
    }
    assert _dtt.flatten_causes(data) == ["all", "b1", "x", "c1"]


def _req(measures, **lists):
    base = {
        "Geographies": ["Georgia", "Cobb"],
        "Times": ["2024"],
        "Measure": measures,
        "Race": ["All Races"],
        "Sex": ["All Sexes"],
    }
    return {**base, **lists}


def test_decode_live_probe_and_summary_row(page):
    req = _req(["Deaths", "Death Rate", "Age-Adjusted Death Rate"])
    resp = {
        "rowHeaders": [["Georgia"], ["Cobb"], ["County Summary"]],
        "values": [
            96886,
            864.7286805100368,
            762.2059680000001,
            4952,
            627.7261785394212,
            595.4721267,
            4952,
            627.7261785394212,
            595.4721267,
        ],
    }
    rows = _dtt.decode(req, resp, page.script.row_dims)
    assert rows[0].headers == {"Geography": "Georgia"}
    assert rows[0].cells["Deaths"].value == 96886
    assert round(rows[0].cells["Death Rate"].value, 1) == 864.7
    assert round(rows[0].cells["Age-Adjusted Death Rate"].value, 1) == 762.2
    assert rows[1].cells["Deaths"].value == 4952
    assert [r.is_summary for r in rows] == [False, False, True]


def test_decode_null_is_zero_and_negative_codes(page):
    req = _req(
        ["Deaths", "Death Rate", "Deaths - SMR Significance"], Race=["White", "Unknown"]
    )
    resp = {
        "rowHeaders": [
            ["Cobb", "White"],
            ["Cobb", "Unknown"],
            ["Cobb", "Selected Races Total"],
        ],
        "values": [None, None, -99, 3, -5, -2147483648, 3, -2, 1073741824],
    }
    rows = _dtt.decode({**req, "Geographies": ["Cobb"]}, resp, page.script.row_dims)
    white, unknown, total = rows
    assert white.cells["Deaths"].value == 0 and white.cells["Death Rate"].value == 0
    assert white.cells["Deaths - SMR Significance"].code == -99
    assert unknown.cells["Death Rate"].value is None
    assert unknown.cells["Death Rate"].code == -5
    assert "1-4 events" in unknown.cells["Death Rate"].reason
    assert unknown.cells["Deaths - SMR Significance"].reason == "significance flag: Low"
    assert total.cells["Death Rate"].code == -2
    assert total.is_summary and not white.is_summary


def test_decode_negative_value_outside_flag_measure_is_code_not_flag(page):
    req = _req(["Death Rate"])
    resp = {
        "rowHeaders": [["Georgia"], ["Cobb"], ["County Summary"]],
        "values": [-99, 1.5, 1.5],
    }
    rows = _dtt.decode(req, resp, page.script.row_dims)
    assert rows[0].cells["Death Rate"].value == -99  # not a known code here


def test_decode_repeated_block_and_count_mismatch(page):
    req = _req(["Births", "Birth Rate"], Geographies=["Georgia"])
    rows = _dtt.decode(
        req,
        {
            "rowHeaders": [["Georgia"]],
            "values": [125143, 35.7989198219537, 125143, 35.79891982195371],
        },
        page.script.row_dims,
    )
    assert rows[0].cells["Births"].value == 125143
    # The repeat is a display copy: null as 0, a negative code as its marker.
    rows = _dtt.decode(
        req,
        {"rowHeaders": [["Georgia"]], "values": [None, -5, 0, "*"]},
        page.script.row_dims,
    )
    assert rows[0].cells["Births"].value == 0
    assert rows[0].cells["Birth Rate"].code == -5
    for values in ([1, 2, 1, "x"], [1, None, 1, 5]):
        with pytest.raises(ValueError):
            _dtt.decode(
                req,
                {"rowHeaders": [["Georgia"]], "values": values},
                page.script.row_dims,
            )
    with pytest.raises(ValueError):
        _dtt.decode(
            req,
            {"rowHeaders": [["Georgia"]], "values": [1, 2, 3]},
            page.script.row_dims,
        )
    with pytest.raises(ValueError):
        _dtt.decode(
            req,
            {"rowHeaders": [["Georgia"]], "values": [1, 2, 9, 2]},
            page.script.row_dims,
        )


def test_file_stem():
    assert _dtt.file_stem(
        "mortality", "2024", "race-eth", "NCHS Rankable Causes", 3
    ) == ("mortality_2024_nchs_c03_race-eth")
    assert _dtt.file_stem("birth", "2025", "none", None, None) == "birth_2025_none"

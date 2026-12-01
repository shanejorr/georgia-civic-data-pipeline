"""Pure-function tests for the Census Geocoder helper of medicare_clinicians.

No network and no bronze: request format, response parsing, the address ID
and the address-key normalization.
"""

from __future__ import annotations

import polars as pl
import pytest

from src.etl.health.cms import geocode_clinicians as g

RESPONSE = (
    b'"0013dc79d98d12bc","630 13TH ST, AUGUSTA, GA, 30901","No_Match"\n'
    b'"001063f041c0add7","2098 TERON TRACE, DACULA, GA, 30019","Match","Exact",'
    b'"2098 TERON TRCE, DACULA, GA, 30019","-83.903185389646,34.068369046908",'
    b'"650255877","R","13","135","050618","2000"\n'
    b'"00aa","1 MAIN ST, X, GA, 30000","Tie"\n'
)


def test_parse_response_matched_and_unmatched_rows():
    df = g.parse_response(RESPONSE)
    assert df.height == 3
    row = df.filter(pl.col("match") == g.MATCH).row(0, named=True)
    assert row["county_fips"] == "13135"
    assert row["tract_geoid"] == "13135050618"
    assert row["block_geoid"] == "131350506182000"
    assert row["lon"] == pytest.approx(-83.903185389646)
    assert row["lat"] == pytest.approx(34.068369046908)
    unmatched = df.filter(pl.col("match") != g.MATCH)
    assert unmatched["county_fips"].null_count() == 2
    assert set(unmatched["match"]) == {g.NO_MATCH, g.TIE}


def test_parse_response_rejects_a_short_match_row():
    with pytest.raises(ValueError, match="unexpected fields"):
        g.parse_response(b'"1","1 MAIN ST, X, GA, 30000","Match","Exact"\n')


def test_request_bytes_format():
    batch = pl.DataFrame(
        {
            "address_id": ["a1"],
            "street": ["1 MAIN ST, STE 2"],
            "city": ["ATLANTA"],
            "state": ["GA"],
            "zip5": ["30303"],
        }
    )
    assert g.request_bytes(batch) == b'a1,"1 MAIN ST, STE 2",ATLANTA,GA,30303\n'


def test_address_id_is_stable_and_short():
    a = g.address_id("1 MAIN ST", "ATLANTA", "GA", "30303")
    assert a == g.address_id("1 MAIN ST", "ATLANTA", "GA", "30303")
    assert len(a) == g.ID_HEX_DIGITS
    assert a != g.address_id("1 MAIN ST", "ATLANTA", "GA", None)


def test_address_key_normalization():
    raw = pl.DataFrame(
        {
            g.STREET_SRC: [" 1  Main St ", "1 MAIN ST", ""],
            g.CITY_SRC: ["Atlanta", "ATLANTA", "ATLANTA"],
            g.STATE_SRC: ["GA", "ga", "GA"],
            g.ZIP_SRC: ["303031234", "30303", "30303"],
        }
    )
    keys = raw.select(g.address_key_exprs())
    assert keys.row(0) == keys.row(1) == ("1 MAIN ST", "ATLANTA", "GA", "30303")
    assert keys["street"][2] is None

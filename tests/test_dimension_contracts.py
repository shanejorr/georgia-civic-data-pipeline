"""Tests for ``src.utils.dimension_contracts`` — the shared dimension-contract
discovery used by both the API registry and the referential-integrity check.

These read the real committed dimension contracts (no gold data needed), so they
also guard the invariant the integrity check depends on: the discovery must find
exactly the dimensions, PKs, and parquet paths the serving layer joins on.
"""

from __future__ import annotations

from pathlib import Path

from src.utils.dimension_contracts import (
    DimensionMeta,
    dimension_parquet_path,
    dimension_primary_key,
    dimension_source_dirs,
    is_dimension_contract,
    iter_dimension_metadata,
)

REPO = Path(__file__).resolve().parents[1]
CONTRACTS_DIR = REPO / "contracts"


def test_source_dirs_order_and_scope():
    """Education (domain) first, then global — the registry's discovery order."""
    dirs = dimension_source_dirs(CONTRACTS_DIR)
    assert dirs == [
        (CONTRACTS_DIR / "education" / "_dimensions", "education"),
        (CONTRACTS_DIR / "_dimensions", None),
    ]


def test_is_dimension_contract():
    assert is_dimension_contract(
        {
            "schema": [
                {
                    "customProperties": [
                        {"property": "entity_kind", "value": "dimension"}
                    ]
                }
            ]
        }
    )
    # A fact contract (no entity_kind marker) is not a dimension.
    assert not is_dimension_contract({"schema": [{"customProperties": []}]})
    assert not is_dimension_contract({"schema": []})
    assert not is_dimension_contract({})


def test_dimension_primary_key_orders_by_position():
    contract = {
        "schema": [
            {
                "properties": [
                    {
                        "name": "school_code",
                        "primaryKeyPosition": 2,
                        "customProperties": [
                            {"property": "column_role", "value": "key"}
                        ],
                    },
                    {
                        "name": "district_code",
                        "primaryKeyPosition": 1,
                        "customProperties": [
                            {"property": "column_role", "value": "key"}
                        ],
                    },
                    {
                        "name": "school_name",
                        "customProperties": [
                            {"property": "column_role", "value": "attribute"}
                        ],
                    },
                ]
            }
        ]
    }
    assert dimension_primary_key(contract) == ("district_code", "school_code")


def test_dimension_parquet_path_global_and_domain():
    gold = Path("/gold")
    glob_meta = DimensionMeta(
        name="counties",
        scope="global",
        main_topic=None,
        physical_basename="counties",
        primary_key=("county_fips",),
        source_path=Path("x"),
    )
    assert (
        dimension_parquet_path(gold, glob_meta)
        == gold / "_dimensions" / "counties.parquet"
    )

    dom_meta = DimensionMeta(
        name="districts",
        scope="domain",
        main_topic="education",
        physical_basename="districts",
        primary_key=("district_code",),
        source_path=Path("x"),
    )
    assert (
        dimension_parquet_path(gold, dom_meta)
        == gold / "education" / "_dimensions" / "districts.parquet"
    )
    # Domain dim with no main_topic falls back to "education" (matches the engine).
    dom_fallback = DimensionMeta(
        name="d",
        scope="domain",
        main_topic=None,
        physical_basename="d",
        primary_key=("k",),
        source_path=Path("x"),
    )
    assert (
        dimension_parquet_path(gold, dom_fallback)
        == gold / "education" / "_dimensions" / "d.parquet"
    )


def test_iter_real_contracts_matches_expected_dimensions():
    metas = iter_dimension_metadata(CONTRACTS_DIR)
    by_name = {m.name: m for m in metas}
    # The eight committed dimensions.
    assert set(by_name) == {
        "districts",
        "schools",
        "block_groups",
        "counties",
        "demographics",
        "place_counties",
        "places",
        "tracts",
    }
    # Discovery order: education-scoped dims first (sorted), then global (sorted).
    assert [m.name for m in metas] == [
        "districts",
        "schools",
        "block_groups",
        "counties",
        "demographics",
        "place_counties",
        "places",
        "tracts",
    ]

    assert by_name["districts"].scope == "domain"
    assert by_name["districts"].main_topic == "education"
    assert by_name["districts"].primary_key == ("district_code",)
    assert by_name["schools"].primary_key == ("district_code", "school_code")
    assert by_name["counties"].scope == "global"
    assert by_name["counties"].main_topic is None
    assert by_name["counties"].primary_key == ("county_fips",)
    assert by_name["demographics"].scope == "global"
    assert by_name["demographics"].primary_key == ("demographic",)
    assert by_name["tracts"].scope == "global"
    assert by_name["tracts"].main_topic is None
    assert by_name["tracts"].primary_key == ("tract_geoid",)
    assert by_name["block_groups"].scope == "global"
    assert by_name["block_groups"].main_topic is None
    assert by_name["block_groups"].primary_key == ("block_group_geoid",)
    assert by_name["places"].scope == "global"
    assert by_name["places"].primary_key == ("place_fips",)
    assert by_name["place_counties"].scope == "global"
    assert by_name["place_counties"].primary_key == ("place_fips", "county_fips")


def test_tracts_contract_shape():
    """The tracts dim projects only tract_name into fact-query join output.

    county_name would collide with the counties dim's projection on any topic
    joining both (the registry collision guard skips such topics); the fact
    tables carry their own county_fips; population_2020 is a decennial count
    that must not sit next to ACS estimates in fact output.
    """
    from src.utils.dimension_contract_emitter import build_tracts_contract

    contract = build_tracts_contract()
    schema = contract["schema"][0]
    props = {p["name"]: p for p in schema["properties"]}
    assert list(props) == [
        "tract_geoid",
        "tract_name",
        "county_fips",
        "county_name",
        "land_area_sq_mi",
        "population_2020",
    ]

    def custom(prop: dict) -> dict:
        return {cp["property"]: cp["value"] for cp in prop.get("customProperties", [])}

    # PK: tract_geoid alone.
    assert props["tract_geoid"]["primaryKey"] is True
    assert custom(props["tract_geoid"])["column_role"] == "key"
    # Only tract_name is join-projected (no join_projected custom prop).
    assert "join_projected" not in custom(props["tract_name"])
    for hidden in ("county_fips", "county_name", "land_area_sq_mi", "population_2020"):
        assert custom(props[hidden])["join_projected"] is False, hidden
    # county_fips declares its FK to the counties dimension.
    assert props["county_fips"]["relationships"] == [{"to": "counties.county_fips"}]

    # Quality gates: PK regex + exact row count + the population checksum.
    checks = {q["name"]: q for q in schema["quality"]}
    assert checks["tract_geoid_is_11_digit_ga"]["mustBe"] == 0
    assert checks["all_2796_tracts_present"]["mustBe"] == 2796
    assert checks["population_2020_sums_to_ga_total"]["mustBe"] == 10711908
    assert all("type" in q for q in schema["quality"] if "query" in q)


def test_block_groups_contract_shape():
    """The block groups dim projects only block_group_name into fact-query join
    output: tract_geoid / county_fips would collide with fact columns and the
    tracts and counties projections, and decennial counts must not sit next
    to ACS estimates in fact output."""
    from src.utils.dimension_contract_emitter import build_block_groups_contract

    schema = build_block_groups_contract()["schema"][0]
    props = {p["name"]: p for p in schema["properties"]}
    assert list(props) == [
        "block_group_geoid",
        "block_group_name",
        "tract_geoid",
        "county_fips",
        "land_area_sq_mi",
        "population_2020",
        "housing_units_2020",
        "households_2020",
    ]

    def custom(prop: dict) -> dict:
        return {cp["property"]: cp["value"] for cp in prop.get("customProperties", [])}

    assert props["block_group_geoid"]["primaryKey"] is True
    assert custom(props["block_group_geoid"])["column_role"] == "key"
    assert "join_projected" not in custom(props["block_group_name"])
    for hidden in list(props)[2:]:
        assert custom(props[hidden])["join_projected"] is False, hidden
    assert props["tract_geoid"]["relationships"] == [{"to": "tracts.tract_geoid"}]
    assert props["county_fips"]["relationships"] == [{"to": "counties.county_fips"}]
    checks = {q["name"]: q for q in schema["quality"]}
    assert checks["block_group_geoid_is_12_digit_ga"]["mustBe"] == 0
    assert checks["all_7446_block_groups_present"]["mustBe"] == 7446
    assert checks["population_2020_sums_to_ga_total"]["mustBe"] == 10711908
    assert all("type" in q for q in schema["quality"] if "query" in q)


def test_places_contracts_shape():
    """The places dim projects only place_name into fact-query join output.

    Its county codes would collide with a fact table's own county_fips (the
    registry collision guard skips such topics); place_type stays a filter
    (enum) without being projected. The place_counties bridge is a lookup
    table keyed by (place_fips, county_fips) that no fact table joins.
    """
    from src.utils.dimension_contract_emitter import (
        PLACE_TYPES,
        build_place_counties_contract,
        build_places_contract,
    )

    def custom(prop: dict) -> dict:
        return {cp["property"]: cp["value"] for cp in prop.get("customProperties", [])}

    schema = build_places_contract()["schema"][0]
    props = {p["name"]: p for p in schema["properties"]}
    assert list(props) == [
        "place_fips",
        "place_name",
        "place_type",
        "county_fips",
        "consolidated_county_fips",
        "active",
        "first_year",
        "last_year",
        "successor_place_fips",
        "land_area_sq_mi",
        "latitude",
        "longitude",
    ]
    assert props["place_fips"]["primaryKey"] is True
    assert "join_projected" not in custom(props["place_name"])
    for hidden in list(props)[2:]:
        assert custom(props[hidden])["join_projected"] is False, hidden
    assert [e["value"] for e in props["place_type"]["enum"]] == list(PLACE_TYPES)
    assert props["county_fips"]["relationships"] == [{"to": "counties.county_fips"}]
    checks = {q["name"]: q for q in schema["quality"]}
    assert checks["place_fips_is_7_digit_ga"]["mustBe"] == 0
    assert all("type" in q for q in schema["quality"] if "query" in q)

    bridge = build_place_counties_contract()["schema"][0]
    bprops = {p["name"]: p for p in bridge["properties"]}
    assert [n for n, p in bprops.items() if p.get("primaryKey")] == [
        "place_fips",
        "county_fips",
    ]
    assert bprops["place_fips"]["relationships"] == [{"to": "places.place_fips"}]
    assert {q["name"] for q in bridge["quality"]} >= {
        "shares_add_up_to_one",
        "population_share_in_range",
    }


def test_iter_matches_registry_dimensions(committed_registry_factory):
    """The shared helper must yield the SAME (name, pk) the serving registry does."""
    registry = committed_registry_factory()
    reg = sorted((d.name, tuple(d.primary_key)) for d in registry.dimensions)
    helper = sorted(
        (m.name, tuple(m.primary_key)) for m in iter_dimension_metadata(CONTRACTS_DIR)
    )
    assert reg == helper

"""Tests for src/utils/contract_emitter.py — the fact-contract emitter.

These call ``build_contract`` / ``build_properties`` directly with synthetic
column dicts (no real transforms are run). They cover the Phase-1 enrichments:
``unit`` (replacing ``pct_scale``) + derived range checks, grain / logical
primary key, accurate limitations + usage, null semantics, self-describing
layout, deterministic ``schema_hash``, auto-derived example queries, and the
``foreign_keys`` custom property (with the composite school join).
"""

from pathlib import Path

import pytest
import yaml

from src.utils.contract_emitter import (
    build_contract,
    build_properties,
    derive_label,
)
from src.utils.validators import ValidationRunner

# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------


def _col(name, type_="float64", **extra):
    """Build a synthetic column declaration dict (transform shape).

    ``type_`` is the polars/arrow logical type key the emitter's TYPE_MAP keys
    on (e.g. ``float64`` -> number, ``int64`` -> integer, ``string``).
    """
    col = {"name": name, "type": type_}
    col.update(extra)
    return col


def _schema_cp(contract: dict) -> dict:
    """Return the schema-object customProperties as a {property: value} dict."""
    cps = contract["schema"][0].get("customProperties") or []
    return {cp["property"]: cp["value"] for cp in cps}


def _top_cp(contract: dict) -> dict:
    """Return the top-level customProperties as a {property: value} dict."""
    return {cp["property"]: cp["value"] for cp in contract["customProperties"]}


def _prop_cp(prop: dict) -> dict:
    """Return a property's customProperties as a {property: value} dict."""
    return {cp["property"]: cp["value"] for cp in (prop.get("customProperties") or [])}


def _build(columns, **kwargs):
    """Build a contract with sensible defaults for the synthetic columns.

    To satisfy the emitter's exactly-one-key_metric requirement without every
    test declaring it, flag the first metric (``unit``-bearing) column as the
    key metric when none is flagged. Tests that exercise key_metric behaviour
    pass their own flag (or none, for the metric-less degenerate case).
    """
    columns = [dict(c) for c in columns]
    if not any(c.get("key_metric") for c in columns):
        for c in columns:
            if c.get("unit") is not None:
                c["key_metric"] = True
                break
    params = {
        "description": "Synthetic topic for tests.",
        "title": "Synthetic Topic",
        "summary": "A synthetic topic used by the emitter unit tests.",
        "columns": columns,
        "source": "Test Source (TS)",
        "source_url": "https://example.org/",
        "update_frequency": "annual",
        "year_range": (2020, 2024),
        "detail_levels": ["schools", "districts", "states"],
    }
    params.update(kwargs)
    return build_contract("education", "gosa", "synthetic_topic", **params)


# ---------------------------------------------------------------------------
# #3 — unit + derived range checks
# ---------------------------------------------------------------------------


def test_unit_proportion_emits_bounded_check_and_property():
    props, quality = build_properties([_col("rate", unit="proportion")])
    assert _prop_cp(props[0])["unit"] == "proportion"
    q = {c["name"]: c for c in quality}
    assert "rate_within_unit_interval" in q
    assert q["rate_within_unit_interval"]["query"].endswith(
        "WHERE rate IS NOT NULL AND (rate < 0 OR rate > 1)"
    )
    assert q["rate_within_unit_interval"]["mustBe"] == 0
    assert q["rate_within_unit_interval"]["dimension"] == "accuracy"


def test_unit_ratio_emits_non_negative_check():
    props, quality = build_properties([_col("mobility", unit="ratio")])
    assert _prop_cp(props[0])["unit"] == "ratio"
    q = {c["name"]: c for c in quality}
    assert "mobility_non_negative" in q
    assert q["mobility_non_negative"]["query"].endswith(
        "WHERE mobility IS NOT NULL AND mobility < 0"
    )


def test_unit_rate_per_population_emits_non_negative_check():
    props, quality = build_properties(
        [_col("death_rate_per_100k", unit="rate_per_population")]
    )
    assert _prop_cp(props[0])["unit"] == "rate_per_population"
    q = {c["name"]: c for c in quality}
    # Same >= 0 shape as ratio/count — and NO [0, 1] bound, which is the whole
    # point: a per-100k rate legitimately reaches into the tens.
    assert "death_rate_per_100k_non_negative" in q
    assert q["death_rate_per_100k_non_negative"]["query"].endswith(
        "WHERE death_rate_per_100k IS NOT NULL AND death_rate_per_100k < 0"
    )
    assert q["death_rate_per_100k_non_negative"]["mustBe"] == 0
    assert "death_rate_per_100k_within_unit_interval" not in q


def test_rate_per_population_is_not_a_percentage_unit():
    """It must stay out of the percentage-scale check: unlike `ratio`, a
    per-population rate is not a rescaled 0-100 fraction, and its median
    routinely exceeds the check's 1.5 threshold (real gold: 12.3, 8.8)."""
    from src.utils.contract_reader import PERCENTAGE_UNITS

    assert "rate_per_population" not in PERCENTAGE_UNITS


def test_unit_rate_per_area_emits_non_negative_check_only():
    """A density (people per square mile) runs into the thousands: it gets the
    `>= 0` check and no [0, 1] bound, and stays out of the percentage-scale
    check."""
    from src.utils.contract_reader import PERCENTAGE_UNITS

    props, quality = build_properties(
        [_col("population_per_sq_mi", unit="rate_per_area")]
    )
    assert _prop_cp(props[0])["unit"] == "rate_per_area"
    assert [c["name"] for c in quality] == ["population_per_sq_mi_non_negative"]
    assert quality[0]["query"].endswith(
        "WHERE population_per_sq_mi IS NOT NULL AND population_per_sq_mi < 0"
    )
    assert quality[0]["mustBe"] == 0
    assert "rate_per_area" not in PERCENTAGE_UNITS


def test_unit_area_emits_non_negative_check():
    from src.utils.contract_reader import PERCENTAGE_UNITS

    props, quality = build_properties([_col("land_area_sq_mi", unit="area")])
    assert _prop_cp(props[0])["unit"] == "area"
    assert [c["name"] for c in quality] == ["land_area_sq_mi_non_negative"]
    assert quality[0]["query"].endswith(
        "WHERE land_area_sq_mi IS NOT NULL AND land_area_sq_mi < 0"
    )
    assert "area" not in PERCENTAGE_UNITS


def test_per_area_units_are_exempt_from_the_percentage_scale_check():
    """The validator config lists both as exempt metrics: a density median of
    hundreds must not read as un-divided 0-100 values."""
    from src.utils.contract_reader import derive_topic_config

    contract = _build(
        [
            _col("year", "int32"),
            _col("county_fips", "string"),
            _col("num_population", "int64", unit="count", key_metric=True),
            _col("population_per_sq_mi", unit="rate_per_area"),
            _col("land_area_sq_mi", unit="area"),
        ]
    )
    config = derive_topic_config(contract)
    assert {"population_per_sq_mi", "land_area_sq_mi"} <= set(
        config["exempt_pct_columns"]
    )


@pytest.mark.parametrize("unit", ["area", "rate_per_area"])
def test_metric_component_rejects_per_area_units(unit):
    """Land area is not a count: a pooled density is stated in `usage`, never
    by flagging the area as a denominator."""
    with pytest.raises(ValueError, match="only valid on a count column"):
        build_properties(
            [
                _col(
                    "land_area_sq_mi",
                    "float64",
                    unit=unit,
                    metric_component="denominator",
                )
            ]
        )


def test_unit_count_emits_non_negative_check():
    props, quality = build_properties([_col("student_count", "int64", unit="count")])
    assert _prop_cp(props[0])["unit"] == "count"
    q = {c["name"]: c for c in quality}
    assert "student_count_non_negative" in q
    assert q["student_count_non_negative"]["query"].endswith(
        "WHERE student_count IS NOT NULL AND student_count < 0"
    )


def test_unit_signed_count_emits_no_range_check():
    """A net flow (net international migration) is legitimately negative:
    the `count` unit's `>= 0` check would reject 27 real Georgia county values
    in 2025, so the signed twin derives no range check at all."""
    props, quality = build_properties(
        [_col("net_international_migration", "int64", unit="signed_count")]
    )
    assert _prop_cp(props[0])["unit"] == "signed_count"
    assert quality == []


def test_unit_signed_rate_per_population_emits_no_range_check():
    props, quality = build_properties(
        [_col("net_migration_rate_per_1k", unit="signed_rate_per_population")]
    )
    assert _prop_cp(props[0])["unit"] == "signed_rate_per_population"
    assert quality == []


def test_signed_rate_per_population_is_not_a_percentage_unit():
    """The percentage-scale exemption that `rate_per_population` enjoys applies
    to its signed twin: neither is a rescaled 0-100 fraction."""
    from src.utils.contract_reader import PERCENTAGE_UNITS

    assert "signed_rate_per_population" not in PERCENTAGE_UNITS


def test_metric_component_accepts_signed_count():
    """The numerator of a signed rate is a signed count (net migration per
    1,000 residents over the net migration headcount)."""
    props, _ = build_properties(
        [
            _col(
                "net_migration_rate_per_1k",
                unit="signed_rate_per_population",
                key_metric=True,
            ),
            _col(
                "net_international_migration",
                "int64",
                unit="signed_count",
                metric_component="numerator",
            ),
            _col("population", "int64", unit="count", metric_component="denominator"),
        ]
    )
    cps = {p["name"]: _prop_cp(p) for p in props}
    assert cps["net_international_migration"]["metric_component"] == "numerator"
    assert cps["population"]["metric_component"] == "denominator"


def test_unit_score_with_bounds_emits_range_check():
    props, quality = build_properties(
        [_col("act_score", unit="score", value_min=1, value_max=36)]
    )
    cp = _prop_cp(props[0])
    assert cp["unit"] == "score"
    assert cp["value_min"] == 1
    assert cp["value_max"] == 36
    q = {c["name"]: c for c in quality}
    assert "act_score_within_range" in q
    assert q["act_score_within_range"]["query"].endswith(
        "WHERE act_score IS NOT NULL AND (act_score < 1 OR act_score > 36)"
    )


def test_unit_score_without_bounds_emits_no_range_check():
    props, quality = build_properties([_col("rating", unit="score")])
    assert _prop_cp(props[0])["unit"] == "score"
    assert quality == []


def test_unit_percentile_defaults_to_0_100():
    props, quality = build_properties([_col("pctile", unit="percentile")])
    q = {c["name"]: c for c in quality}
    assert "pctile_within_range" in q
    assert q["pctile_within_range"]["query"].endswith(
        "WHERE pctile IS NOT NULL AND (pctile < 0 OR pctile > 100)"
    )


def test_unit_currency_emits_no_range_check():
    props, quality = build_properties([_col("salary", "int64", unit="currency")])
    assert _prop_cp(props[0])["unit"] == "currency"
    assert quality == []


def test_exempt_column_has_no_unit_property():
    props, quality = build_properties([_col("plain_metric")])
    assert "unit" not in _prop_cp(props[0])
    assert quality == []


# ---------------------------------------------------------------------------
# #3 — _validate_unit error paths (via build_properties)
# ---------------------------------------------------------------------------


def test_unknown_unit_raises():
    with pytest.raises(ValueError, match="invalid unit"):
        build_properties([_col("x", unit="bogus")])


def test_value_min_greater_than_max_raises():
    with pytest.raises(ValueError, match="value_min"):
        build_properties([_col("x", unit="score", value_min=10, value_max=1)])


@pytest.mark.parametrize(
    ("name", "unit"),
    [
        # A per-population rate must spell its per-N factor: pooled figures
        # and the Poisson analysis read it from the name.
        ("death_rate", "rate_per_population"),
        ("net_migration_rate", "signed_rate_per_population"),
        # Two different factors: which one?
        ("rate_per_1k_per_100k", "rate_per_population"),
        # A share is on the 0-1 scale: a per-N factor contradicts it.
        ("share_per_100k", "proportion"),
        ("ratio_per_1k", "ratio"),
    ],
)
def test_untold_rate_scale_raises(name, unit):
    with pytest.raises(ValueError, match="per-N"):
        build_properties([_col(name, unit=unit)])


@pytest.mark.parametrize(
    "name",
    ["death_rate_per_100k", "birth_rate_per_1k", "er_visits_per_1000_beneficiaries"],
)
def test_a_rate_spelling_its_scale_is_accepted(name):
    props, _ = build_properties([_col(name, unit="rate_per_population")])
    assert _prop_cp(props[0])["unit"] == "rate_per_population"


def test_leftover_pct_scale_key_raises():
    with pytest.raises(ValueError, match="'pct_scale' was renamed to 'unit'"):
        build_properties([{"name": "x", "type": "number", "pct_scale": "bounded"}])


# ---------------------------------------------------------------------------
# #4 — grain / primary key
# ---------------------------------------------------------------------------


def test_grain_order_year_fks_categoricals():
    columns = [
        _col("year", "int32"),
        _col("district_code", "string"),
        _col("school_code", "string"),
        _col("demographic", "string"),
        _col("subject", "string"),
        _col("score", "float64", unit="proportion"),
    ]
    contract = _build(columns)
    assert _schema_cp(contract)["grain"] == [
        "year",
        "district_code",
        "school_code",
        "demographic",
        "subject",
    ]
    by_name = {p["name"]: p for p in contract["schema"][0]["properties"]}
    # primaryKey + 1-based position on each grain property, in grain order.
    assert by_name["year"]["primaryKey"] is True
    assert by_name["year"]["primaryKeyPosition"] == 1
    assert by_name["district_code"]["primaryKeyPosition"] == 2
    assert by_name["school_code"]["primaryKeyPosition"] == 3
    assert by_name["demographic"]["primaryKeyPosition"] == 4
    assert by_name["subject"]["primaryKeyPosition"] == 5
    # The metric is NOT part of the grain.
    assert "primaryKey" not in by_name["score"]
    # FK columns stay nullable despite being part of the logical PK.
    assert by_name["district_code"]["required"] is False


def test_data_granularity_description_text():
    columns = [_col("year", "int32"), _col("district_code", "string")]
    contract = _build(columns, detail_levels=["districts", "states"])
    grain_desc = contract["schema"][0]["dataGranularityDescription"]
    assert grain_desc == (
        "One row per year, district_code "
        "(geography columns are NULL at higher aggregation levels)."
    )


def test_grain_with_no_categoricals():
    columns = [
        _col("year", "int32"),
        _col("district_code", "string"),
        _col("metric", "float64", unit="count"),
    ]
    contract = _build(columns)
    assert _schema_cp(contract)["grain"] == ["year", "district_code"]


def test_grain_with_two_categoricals():
    columns = [
        _col("year", "int32"),
        _col("race", "string"),
        _col("gender", "string"),
        _col("metric", "float64", unit="count"),
    ]
    contract = _build(columns)
    # race + gender are categorical, both in the grain (after year).
    assert _schema_cp(contract)["grain"] == ["year", "race", "gender"]
    by_name = {p["name"]: p for p in contract["schema"][0]["properties"]}
    assert by_name["race"]["primaryKeyPosition"] == 2
    assert by_name["gender"]["primaryKeyPosition"] == 3


# ---------------------------------------------------------------------------
# #6 — limitations + usage + null semantics
# ---------------------------------------------------------------------------


def test_limitations_schools_districts_states():
    contract = _build(
        [_col("year", "int32")], detail_levels=["schools", "districts", "states"]
    )
    lim = contract["description"]["limitations"]
    assert "Suppressed cells are NULL (not zero)." in lim
    assert "State rows have NULL district_code and school_code." in lim
    assert "District rows have NULL school_code." in lim


def test_limitations_districts_only():
    # Education district-only tables still carry an always-NULL school_code
    # column (domain convention) — the derived prose names it because the
    # column is present, not because the level list implies it.
    contract = _build(
        [
            _col("year", "int32"),
            _col("district_code", "string"),
            _col("school_code", "string"),
        ],
        detail_levels=["districts"],
    )
    lim = contract["description"]["limitations"]
    assert "District rows have NULL school_code." in lim
    assert "State rows" not in lim


def test_default_detail_defaults_to_priority_finest():
    contract = _build([_col("year", "int32")])
    cp = _schema_cp(contract)
    assert cp["detail_levels"] == ["schools", "districts", "states"]
    assert cp["default_detail"] == "schools"


def test_default_detail_override():
    contract = _build(
        [_col("year", "int32")],
        detail_levels=["counties", "districts", "tracts", "states"],
        default_detail="counties",
    )
    cp = _schema_cp(contract)
    assert cp["default_detail"] == "counties"
    # detail_levels keep their DETAIL_PRIORITY ordering, unchanged.
    assert cp["detail_levels"] == ["counties", "districts", "tracts", "states"]


def test_default_detail_override_must_be_a_detected_level():
    with pytest.raises(ValueError, match="default_detail"):
        _build(
            [_col("year", "int32")],
            detail_levels=["counties", "states"],
            default_detail="tracts",
        )


def test_detect_detail_levels_recognizes_tracts(tmp_path: Path):
    from src.utils.contract_emitter import detect_detail_levels

    year_dir = tmp_path / "year=2024"
    year_dir.mkdir()
    for stem in ("tracts", "counties", "districts", "states", "ignored_extra"):
        (year_dir / f"{stem}.parquet").write_text("")
    levels = detect_detail_levels(tmp_path)
    # DETAIL_PRIORITY order; unknown stems dropped.
    assert levels == ["districts", "counties", "tracts", "states"]


def test_foreign_keys_block_includes_tract_descriptor():
    contract = _build(
        [
            _col("year", "int32"),
            _col("county_fips", "string"),
            _col("tract_geoid", "string"),
        ],
        detail_levels=["counties", "tracts", "states"],
    )
    fks = {fk["column"]: fk for fk in _schema_cp(contract)["foreign_keys"]}
    assert set(fks) == {"county_fips", "tract_geoid"}
    tract_fk = fks["tract_geoid"]
    assert tract_fk["target_object"] == "tracts"
    assert tract_fk["target_columns"] == ["tract_geoid"]
    assert tract_fk["attribute_columns"] == ["tract_name"]
    assert tract_fk["scope"] == "global"


def test_foreign_keys_block_includes_block_group_descriptor():
    contract = _build(
        [
            _col("year", "int32"),
            _col("district_code", "string"),
            _col("school_code", "string"),
            _col("block_group_geoid", "string"),
        ],
        detail_levels=["schools"],
    )
    fks = {fk["column"]: fk for fk in _schema_cp(contract)["foreign_keys"]}
    assert set(fks) == {"district_code", "school_code", "block_group_geoid"}
    bg_fk = fks["block_group_geoid"]
    assert bg_fk["target_object"] == "block_groups"
    assert bg_fk["target_columns"] == ["block_group_geoid"]
    assert bg_fk["attribute_columns"] == ["block_group_name"]
    assert bg_fk["scope"] == "global"
    by_name = {p["name"]: p for p in contract["schema"][0]["properties"]}
    assert _prop_cp(by_name["block_group_geoid"])["column_role"] == "fk_block_group"


def test_place_fips_is_an_fk_to_places_with_its_level():
    contract = _build(
        [
            _col("year", "int32"),
            _col("county_fips", "string"),
            _col("place_fips", "string"),
            _col("population", "int64", unit="count", key_metric=True),
        ],
        detail_levels=["counties", "places", "states"],
    )
    fks = {fk["column"]: fk for fk in _schema_cp(contract)["foreign_keys"]}
    assert set(fks) == {"county_fips", "place_fips"}
    assert fks["place_fips"]["target_object"] == "places"
    assert fks["place_fips"]["target_columns"] == ["place_fips"]
    assert fks["place_fips"]["attribute_columns"] == ["place_name"]
    by_name = {p["name"]: p for p in contract["schema"][0]["properties"]}
    assert _prop_cp(by_name["place_fips"])["column_role"] == "fk_place"
    # A geography column, never a key-metric disaggregation axis.
    assert "key_metric_grain_contributor" not in _prop_cp(by_name["place_fips"])
    lim = contract["description"]["limitations"]
    assert "County rows have NULL place_fips." in lim
    assert "Place rows have NULL county_fips." in lim


def test_detect_detail_levels_recognizes_places(tmp_path: Path):
    from src.utils.contract_emitter import detect_detail_levels

    year_dir = tmp_path / "year=2025"
    year_dir.mkdir()
    for stem in ("places", "counties", "states"):
        (year_dir / f"{stem}.parquet").write_text("")
    # DETAIL_PRIORITY order: places after counties, so counties stays the default.
    assert detect_detail_levels(tmp_path) == ["counties", "places", "states"]


def test_detect_detail_levels_recognizes_block_groups(tmp_path: Path):
    from src.utils.contract_emitter import detect_detail_levels

    year_dir = tmp_path / "year=2024"
    year_dir.mkdir()
    for stem in ("block_groups", "tracts", "states"):
        (year_dir / f"{stem}.parquet").write_text("")
    # DETAIL_PRIORITY order: block groups after tracts, before states.
    assert detect_detail_levels(tmp_path) == ["tracts", "block_groups", "states"]


def test_limitations_name_block_group_geography():
    contract = _build(
        [
            _col("year", "int32"),
            _col("tract_geoid", "string"),
            _col("block_group_geoid", "string"),
        ],
        detail_levels=["tracts", "block_groups", "states"],
    )
    lim = contract["description"]["limitations"]
    assert "State rows have NULL tract_geoid and block_group_geoid." in lim
    assert "Tract rows have NULL block_group_geoid." in lim
    assert "Block group rows have NULL tract_geoid." in lim


def test_jam_values_emitted_as_custom_property():
    contract = _build(
        [
            _col("year", "int32"),
            _col(
                "median_income",
                "int64",
                unit="currency",
                jam_values=[
                    {"value": 2499, "meaning": "$2,499 or less (bottom-coded)"},
                    {"value": 250001, "meaning": "$250,000 or more (top-coded)"},
                ],
            ),
        ]
    )
    prop = next(
        p for p in contract["schema"][0]["properties"] if p["name"] == "median_income"
    )
    jam = _prop_cp(prop)["jam_values"]
    assert jam == [
        {"value": 2499, "meaning": "$2,499 or less (bottom-coded)"},
        {"value": 250001, "meaning": "$250,000 or more (top-coded)"},
    ]
    # Documentation-like: jam_values must NOT move the schema hash.
    without = _build(
        [_col("year", "int32"), _col("median_income", "int64", unit="currency")]
    )
    assert _top_cp(contract)["schema_hash"] == _top_cp(without)["schema_hash"]


def test_jam_values_malformed_raises():
    with pytest.raises(ValueError, match="jam_values"):
        _build(
            [
                _col("year", "int32"),
                _col("m", "int64", unit="count", jam_values=[{"value": 1}]),
            ]
        )


def test_limitations_census_four_levels():
    """Mixed county+district+tract topics get accurate per-level prose."""
    contract = _build(
        [
            _col("year", "int32"),
            _col("county_fips", "string"),
            _col("district_code", "string"),
            _col("tract_geoid", "string"),
        ],
        detail_levels=["districts", "counties", "tracts", "states"],
    )
    lim = contract["description"]["limitations"]
    assert "State rows have NULL district_code, county_fips, and tract_geoid." in lim
    assert "County rows have NULL district_code and tract_geoid." in lim
    assert "District rows have NULL county_fips and tract_geoid." in lim
    assert "Tract rows have NULL district_code and county_fips." in lim


def test_limitations_schools_only():
    contract = _build([_col("year", "int32")], detail_levels=["schools"])
    lim = contract["description"]["limitations"]
    assert lim == "Suppressed cells are NULL (not zero)."


def test_limitations_no_detail():
    contract = _build([_col("year", "int32")], detail_levels=[])
    lim = contract["description"]["limitations"]
    assert "This table is not geography-partitioned." in lim


def test_limitations_override_wins():
    contract = _build([_col("year", "int32")], limitations="Custom limitation text.")
    assert contract["description"]["limitations"] == "Custom limitation text."


def test_usage_conditional_on_fk_presence():
    # schools + districts + demographic present.
    full = _build(
        [
            _col("year", "int32"),
            _col("district_code", "string"),
            _col("school_code", "string"),
            _col("demographic", "string"),
        ]
    )
    usage = full["description"]["usage"]
    assert "districts dimension on district_code" in usage
    assert "schools dimension on district_code + school_code" in usage
    assert "demographics dimension on demographic" in usage
    assert "Read directly with DuckDB over Parquet." in usage

    # No FK columns -> no join sentence, still mentions DuckDB.
    bare = _build([_col("year", "int32"), _col("metric", "float64", unit="count")])
    bare_usage = bare["description"]["usage"]
    assert "dimension" not in bare_usage
    assert "Read directly with DuckDB over Parquet." in bare_usage


def test_usage_override_wins():
    contract = _build([_col("year", "int32")], usage="Custom usage text.")
    assert contract["description"]["usage"] == "Custom usage text."


def test_null_semantics_present():
    contract = _build([_col("year", "int32")])
    assert _schema_cp(contract)["null_semantics"] == {
        "suppressed_to_null": True,
        "zero_is_real": True,
    }


def test_per_column_null_meaning_emitted():
    props, _ = build_properties(
        [_col("metric", "float64", unit="count", null_meaning="suppressed (n<10)")]
    )
    assert _prop_cp(props[0])["null_meaning"] == "suppressed (n<10)"


# ---------------------------------------------------------------------------
# #7 — self-describing layout
# ---------------------------------------------------------------------------


def test_layout_custom_properties():
    contract = _build([_col("year", "int32")])
    scp = _schema_cp(contract)
    assert scp["partition_columns"] == ["year"]
    assert (
        scp["path_template"] == "education/synthetic_topic/year={year}/{detail}.parquet"
    )


def test_local_gold_server_present():
    contract = _build([_col("year", "int32")])
    servers = {s["server"]: s for s in contract["servers"]}
    assert "s3_gold" in servers
    assert "local_gold" in servers
    assert servers["local_gold"]["type"] == "local"
    # ODCS `local`-type servers use `path` (not `location`, which is `s3`-only).
    assert (
        servers["local_gold"]["path"]
        == "data/gold/education/synthetic_topic/**/*.parquet"
    )


# ---------------------------------------------------------------------------
# #8 — deterministic schema_hash
# ---------------------------------------------------------------------------


def _hash(contract: dict) -> str:
    return _top_cp(contract)["schema_hash"]


def test_schema_hash_deterministic():
    columns = [
        _col("year", "int32"),
        _col("district_code", "string"),
        _col("rate", "float64", unit="proportion"),
    ]
    h1 = _hash(_build([dict(c) for c in columns]))
    h2 = _hash(_build([dict(c) for c in columns]))
    assert h1 == h2
    assert len(h1) == 64  # sha256 hex


def test_schema_hash_changes_on_rename():
    base = [_col("year", "int32"), _col("rate", "float64", unit="proportion")]
    renamed = [_col("year", "int32"), _col("ratio_val", "float64", unit="proportion")]
    assert _hash(_build(base)) != _hash(_build(renamed))


def test_schema_hash_changes_on_type_change():
    base = [_col("metric", "int64", unit="count")]
    changed = [_col("metric", "float64", unit="ratio")]
    assert _hash(_build(base)) != _hash(_build(changed))


def test_schema_hash_unchanged_on_description_only_change():
    base = [_col("rate", "float64", unit="proportion", description="Original.")]
    described = [
        _col(
            "rate", "float64", unit="proportion", description="Totally different prose."
        )
    ]
    assert _hash(_build(base)) == _hash(_build(described))


# ---------------------------------------------------------------------------
# #9 — example_queries
# ---------------------------------------------------------------------------


def test_example_queries_structure_and_determinism():
    columns = [
        _col("year", "int32"),
        _col("district_code", "string", example="601"),
        _col("subject", "string", example="mathematics"),
        _col("rate", "float64", unit="proportion"),
    ]
    contract = _build([dict(c) for c in columns])
    queries = _schema_cp(contract)["example_queries"]
    assert isinstance(queries, list)
    assert 2 <= len(queries) <= 3
    # First query is latest year + default detail.
    assert (
        queries[0]["query"]
        == "SELECT * FROM synthetic_topic WHERE year = 2024 LIMIT 100"
    )
    assert "2024" in queries[0]["description"]
    assert "schools detail" in queries[0]["description"]
    # FK sample query references the district example.
    assert any("district_code = '601'" in q["query"] for q in queries)
    # Categorical sample query references the subject example.
    assert any("subject = 'mathematics'" in q["query"] for q in queries)
    # Determinism: same inputs -> identical queries.
    again = _build([dict(c) for c in columns])
    assert _schema_cp(again)["example_queries"] == queries


def test_example_queries_skips_absent_inputs():
    # No FK example, categorical without example but with enum.
    columns = [
        _col("year", "int32"),
        _col("flag", "string", validValues=["green", "red"]),
        _col("metric", "float64", unit="count"),
    ]
    contract = _build(columns)
    queries = _schema_cp(contract)["example_queries"]
    # latest-year query + categorical-via-first-sorted-enum query.
    assert queries[0]["query"].startswith(
        "SELECT * FROM synthetic_topic WHERE year = 2024"
    )
    assert any("flag = 'green'" in q["query"] for q in queries)


def test_example_queries_override_wins():
    custom = [{"description": "custom", "query": "SELECT 1"}]
    contract = _build([_col("year", "int32")], example_queries=custom)
    assert _schema_cp(contract)["example_queries"] == custom


# ---------------------------------------------------------------------------
# #1-emit — foreign_keys (composite school key)
# ---------------------------------------------------------------------------


def test_foreign_keys_composite_school_key():
    columns = [
        _col("year", "int32"),
        _col("district_code", "string"),
        _col("school_code", "string"),
        _col("demographic", "string"),
    ]
    contract = _build(columns)
    fks = {fk["column"]: fk for fk in _schema_cp(contract)["foreign_keys"]}
    assert set(fks) == {"district_code", "school_code", "demographic"}
    # The accuracy fix: schools join is COMPOSITE.
    assert fks["school_code"]["target_columns"] == ["district_code", "school_code"]
    assert fks["school_code"]["target_object"] == "schools"
    assert fks["school_code"]["scope"] == "domain"
    assert fks["district_code"]["target_columns"] == ["district_code"]
    assert fks["demographic"]["scope"] == "global"


def test_foreign_keys_only_present_columns():
    # districts-only topic: no school_code, no demographic.
    columns = [_col("year", "int32"), _col("district_code", "string")]
    contract = _build(columns, detail_levels=["districts"])
    cols = [fk["column"] for fk in _schema_cp(contract)["foreign_keys"]]
    assert cols == ["district_code"]


# ---------------------------------------------------------------------------
# Validator integration — unit -> bounded/ratio split
# ---------------------------------------------------------------------------


def _write_contract_with_units(
    contract_path: Path, unit_by_col: dict[str, str]
) -> None:
    """Write a minimal ODCS contract with per-column `unit` custom properties."""
    properties = []
    for name, unit in unit_by_col.items():
        properties.append(
            {
                "name": name,
                "logicalType": "number",
                "customProperties": [
                    {"property": "column_role", "value": "metric"},
                    {"property": "unit", "value": unit},
                ],
            }
        )
    contract = {
        "apiVersion": "v3.2.0",
        "kind": "DataContract",
        "id": "education.unit_topic",
        "name": "unit_topic",
        "schema": [{"name": "unit_topic", "properties": properties}],
    }
    contract_path.parent.mkdir(parents=True, exist_ok=True)
    contract_path.write_text(yaml.safe_dump(contract, sort_keys=False))


def test_validator_reads_unit_split(tmp_path):
    """`_pct_classification_from_contract` maps proportion->bounded, ratio->ratio."""
    gold_dir = tmp_path / "education" / "unit_topic"
    gold_dir.mkdir(parents=True)
    contract_path = tmp_path / "contracts" / "education" / "unit_topic.odcs.yaml"
    _write_contract_with_units(
        contract_path,
        {
            "bounded_rate": "proportion",
            "ratio_rate": "ratio",
            "raw_count": "count",  # ignored (not a pct bucket)
        },
    )

    runner = ValidationRunner(gold_dir=gold_dir, domain_config={}, topic_config={})

    # Point the classification reader at our fixture contract.
    import src.utils.validators as validators_mod

    original = validators_mod.contract_path_for_gold_dir
    validators_mod.contract_path_for_gold_dir = lambda _gd: contract_path
    try:
        bounded, ratio = runner._pct_classification_from_contract()
    finally:
        validators_mod.contract_path_for_gold_dir = original

    assert bounded == ["bounded_rate"]
    assert ratio == ["ratio_rate"]


# ---------------------------------------------------------------------------
# key_metric / key_metric_grain_contributor / metric_component
# ---------------------------------------------------------------------------


def test_key_metric_property_and_object_pointer():
    # Mirrors the act_scores example: avg_score is the key metric, num_tested its
    # denominator, test_component a grain contributor.
    columns = [
        _col("year", "int32"),
        _col("test_component", "string"),
        _col("num_tested", "int64", unit="count", metric_component="denominator"),
        _col(
            "avg_score",
            "float64",
            unit="score",
            value_min=1,
            value_max=36,
            key_metric=True,
        ),
    ]
    contract = _build(columns)
    by_name = {p["name"]: p for p in contract["schema"][0]["properties"]}
    # Per-property marker on exactly the flagged column.
    assert _prop_cp(by_name["avg_score"])["key_metric"] is True
    assert "key_metric" not in _prop_cp(by_name["num_tested"])
    # Schema-object pointer resolves the headline metric in one lookup.
    assert _schema_cp(contract)["key_metric"] == "avg_score"
    # The denominator marker rides on the count column.
    assert _prop_cp(by_name["num_tested"])["metric_component"] == "denominator"


def test_exactly_one_key_metric_required_when_metrics_present():
    # build_contract directly (bypassing _build's auto-flag) with metrics but no
    # key_metric -> raises.
    with pytest.raises(ValueError, match="must declare exactly one key_metric"):
        build_contract(
            "education",
            "gosa",
            "synthetic_topic",
            description="d",
            title="Synthetic Topic",
            summary="Synthetic topic for tests.",
            columns=[_col("year", "int32"), _col("rate", "float64", unit="proportion")],
            source="TS",
            source_url=None,
            update_frequency="annual",
            year_range=(2020, 2024),
            detail_levels=["schools"],
        )


def test_metricless_table_needs_no_key_metric():
    # A degenerate table with no metric columns is allowed without a key_metric.
    contract = _build([_col("year", "int32"), _col("district_code", "string")])
    assert "key_metric" not in _schema_cp(contract)


def test_metricless_no_suppression_limitations_drop_the_zero_clause():
    # A metric-free fact table (its outcome is a grain categorical) has no
    # numbers, so the no-suppression sentence must not talk about zeros.
    contract = _build(
        [
            _col("year", "int32"),
            _col("district_code", "string"),
            _col("school_code", "string"),
            _col("designation", "string", validValues=["meets", "not_rated"]),
        ],
        detail_levels=["districts"],
        suppressed_to_null=False,
    )
    lim = contract["description"]["limitations"]
    assert lim == "This source has no suppression. District rows have NULL school_code."
    assert "key_metric" not in _schema_cp(contract)


def test_no_suppression_limitations_keep_the_zero_clause_with_metrics():
    # The metric-free wording above never applies to a table with metrics.
    contract = _build(
        [_col("year", "int32"), _col("num_students", "int64", unit="count")],
        detail_levels=["schools"],
        suppressed_to_null=False,
    )
    lim = contract["description"]["limitations"]
    assert lim == "This source has no suppression; a 0 is a real reported value."


def test_two_key_metrics_raises():
    with pytest.raises(ValueError, match="multiple key_metric"):
        build_properties(
            [
                _col("a", "float64", unit="score", key_metric=True),
                _col("b", "float64", unit="proportion", key_metric=True),
            ]
        )


def test_metric_component_numerator_and_denominator():
    props, _ = build_properties(
        [
            _col("graduate_count", "int64", unit="count", metric_component="numerator"),
            _col("cohort_size", "int64", unit="count", metric_component="denominator"),
        ]
    )
    cps = {p["name"]: _prop_cp(p) for p in props}
    assert cps["graduate_count"]["metric_component"] == "numerator"
    assert cps["cohort_size"]["metric_component"] == "denominator"


def test_metric_component_rejects_non_count():
    with pytest.raises(ValueError, match="only valid on a count column"):
        build_properties(
            [_col("rate", "float64", unit="proportion", metric_component="numerator")]
        )


def test_metric_component_invalid_value_raises():
    with pytest.raises(ValueError, match="invalid metric_component"):
        build_properties([_col("n", "int64", unit="count", metric_component="ratio")])


def test_grain_contributor_flags_demographic_and_categoricals_not_geo():
    # The load-bearing test: #2 == demographic + categoricals, NOT year/geography.
    columns = [
        _col("year", "int32"),
        _col("district_code", "string"),
        _col("school_code", "string"),
        _col("demographic", "string"),
        _col("subject", "string"),
        _col("score", "float64", unit="proportion", key_metric=True),
    ]
    contract = _build(columns)
    by_name = {p["name"]: p for p in contract["schema"][0]["properties"]}

    def is_contrib(name):
        return _prop_cp(by_name[name]).get("key_metric_grain_contributor") is True

    assert is_contrib("demographic")
    assert is_contrib("subject")
    assert not is_contrib("year")
    assert not is_contrib("district_code")
    assert not is_contrib("school_code")
    assert not is_contrib("score")  # the metric itself is never a contributor


def test_grain_contributor_excludes_exclude_from_grain():
    columns = [
        _col("year", "int32"),
        _col("ccrpi_flag", "string", exclude_from_grain=True),
        _col(
            "score",
            "float64",
            unit="score",
            value_min=0,
            value_max=100,
            key_metric=True,
        ),
    ]
    contract = _build(columns)
    by_name = {p["name"]: p for p in contract["schema"][0]["properties"]}
    # Not flagged, and not in the grain.
    assert _prop_cp(by_name["ccrpi_flag"]).get("key_metric_grain_contributor") is None
    assert "ccrpi_flag" not in _schema_cp(contract)["grain"]


def test_categorical_key_metric_requires_opt_in():
    # A string (categorical) key metric without the opt-in raises.
    with pytest.raises(ValueError, match="key_metric_categorical"):
        build_properties([_col("proficiency_level", "string", key_metric=True)])
    # With the opt-in it emits the marker.
    props, _ = build_properties(
        [
            _col(
                "proficiency_level",
                "string",
                key_metric=True,
                key_metric_categorical=True,
            )
        ]
    )
    assert _prop_cp(props[0])["key_metric"] is True


def test_schema_hash_unchanged_by_new_props():
    # key_metric / metric_component are NOT part of the schema hash, so enriching
    # a contract with them does not churn the hash (rollout-safety guarantee).
    base = [
        _col("year", "int32"),
        _col("graduate_count", "int64", unit="count"),
        _col("rate", "float64", unit="proportion", key_metric=True),
    ]
    enriched = [
        _col("year", "int32"),
        _col("graduate_count", "int64", unit="count", metric_component="numerator"),
        _col("rate", "float64", unit="proportion", key_metric=True),
    ]
    assert _hash(_build([dict(c) for c in base])) == _hash(
        _build([dict(c) for c in enriched])
    )


# ---------------------------------------------------------------------------
# value_coverage — per-enum-value year coverage on no-total grain contributors
# ---------------------------------------------------------------------------


def _write_vintage_gold(tmp_path: Path) -> Path:
    """A tmp gold tree with an era-split enum and metric-null placeholder rows.

    ``vintage`` = ``bridged`` (2020-2022) / ``single`` (2022-2024), and
    ``stale`` has rows in every year but a non-null ``rate`` only in 2020 —
    the case that distinguishes metric-basis coverage from row existence.
    """
    import polars as pl

    gold = tmp_path / "gold_topic"
    rows = []
    for year in (2020, 2021, 2022, 2023, 2024):
        for vintage in ("bridged", "single", "stale"):
            has_rows = (
                (vintage == "bridged" and year <= 2022)
                or (vintage == "single" and year >= 2022)
                or vintage == "stale"
            )
            if not has_rows:
                continue
            published = vintage != "stale" or year == 2020
            # Two rows per (year, vintage) so row counts differ from years.
            for i in range(2):
                rows.append(
                    {
                        "year": year,
                        "vintage": vintage,
                        "rate": (0.5 + i / 10) if published else None,
                    }
                )
    df = pl.DataFrame(rows)
    for year in sorted(df["year"].unique().to_list()):
        part = gold / f"year={year}"
        part.mkdir(parents=True)
        df.filter(pl.col("year") == year).write_parquet(part / "states.parquet")
    return gold


def _vintage_columns():
    return [
        _col("year", "int32"),
        _col("vintage", "string", validValues=["bridged", "single", "stale"]),
        _col("rate", "float64", unit="proportion", key_metric=True),
    ]


def test_value_coverage_metric_basis(tmp_path):
    gold = _write_vintage_gold(tmp_path)
    contract = _build(_vintage_columns(), output_dir=gold)
    by_name = {p["name"]: p for p in contract["schema"][0]["properties"]}
    coverage = _prop_cp(by_name["vintage"])["value_coverage"]
    # Enum order (sorted observed values), one entry per value.
    assert [e["value"] for e in coverage] == ["bridged", "single", "stale"]
    by_value = {e["value"]: e for e in coverage}
    assert by_value["bridged"] == {
        "value": "bridged",
        "first_year": 2020,
        "last_year": 2022,
        "rows": 6,
    }
    assert by_value["single"] == {
        "value": "single",
        "first_year": 2022,
        "last_year": 2024,
        "rows": 6,
    }
    # The metric basis: 'stale' has rows through 2024 but a published rate
    # only in 2020 — row existence would wrongly claim 2020-2024 coverage.
    assert by_value["stale"] == {
        "value": "stale",
        "first_year": 2020,
        "last_year": 2020,
        "rows": 2,
    }
    # Data-derived metadata is NOT in the schema hash.
    assert _hash(contract) == _hash(_build(_vintage_columns()))


def test_value_coverage_row_basis_without_metric_key_metric(tmp_path):
    # A categorical key metric cannot be null-counted -> row-existence basis.
    import polars as pl

    gold = tmp_path / "gold_topic"
    df = pl.DataFrame(
        {
            "year": [2020, 2021, 2021],
            "era": ["old", "old", "new"],
            "level": ["low", "high", "high"],
        }
    )
    for year in (2020, 2021):
        part = gold / f"year={year}"
        part.mkdir(parents=True)
        df.filter(pl.col("year") == year).write_parquet(part / "states.parquet")
    columns = [
        _col("year", "int32"),
        _col("era", "string", validValues=["new", "old"]),
        _col("level", "string", key_metric=True, key_metric_categorical=True),
    ]
    contract = _build(columns, output_dir=gold)
    by_name = {p["name"]: p for p in contract["schema"][0]["properties"]}
    coverage = {e["value"]: e for e in _prop_cp(by_name["era"])["value_coverage"]}
    assert coverage["old"] == {
        "value": "old",
        "first_year": 2020,
        "last_year": 2021,
        "rows": 2,
    }
    assert coverage["new"]["first_year"] == 2021


def test_value_coverage_omitted_without_gold():
    # No output_dir (contract-only builds) -> the property is absent entirely.
    contract = _build(_vintage_columns())
    by_name = {p["name"]: p for p in contract["schema"][0]["properties"]}
    assert "value_coverage" not in _prop_cp(by_name["vintage"])


def _write_gold(tmp_path: Path, rows: list[dict]) -> Path:
    import polars as pl

    gold = tmp_path / "gold_topic"
    df = pl.DataFrame(rows)
    for year in sorted(df["year"].unique().to_list()):
        part = gold / f"year={year}"
        part.mkdir(parents=True)
        df.filter(pl.col("year") == year).write_parquet(part / "states.parquet")
    return gold


def test_value_coverage_on_total_bearing_columns(tmp_path):
    # A has-total column is pinned to its total, and the total can be
    # era-bound (growth-model grade_level='all' exists only through 2019):
    # every value gets coverage on the key-metric basis, plus the years the
    # total has rows at all. A non-grain metric column never gets coverage.
    rows = []
    for year in (2018, 2019, 2023):
        for grade in ("all", "k"):
            if grade == "all" and year == 2023:
                continue
            rows.append({"year": year, "grade": grade, "rate": 0.5})
    gold = _write_gold(tmp_path, rows)
    columns = [
        _col("year", "int32"),
        _col("grade", "string", validValues=["all", "k"]),
        _col("rate", "float64", unit="proportion", key_metric=True),
    ]
    contract = _build(columns, output_dir=gold)
    by_name = {p["name"]: p for p in contract["schema"][0]["properties"]}
    grade = _prop_cp(by_name["grade"])
    assert grade["value_coverage"] == [
        {"value": "all", "first_year": 2018, "last_year": 2019, "rows": 2},
        {"value": "k", "first_year": 2018, "last_year": 2023, "rows": 3},
    ]
    assert grade["total_row_years"] == [2018, 2019]
    assert "value_coverage" not in _prop_cp(by_name["rate"])
    assert "total_row_years" not in _prop_cp(by_name["rate"])
    # Data-derived: outside the schema hash, like the no-total coverage.
    assert _hash(contract) == _hash(_build(columns))


def test_value_coverage_missing_years_inside_the_span(tmp_path):
    # CCRPI-progress shape: the demographic total is published 2018-2019 and
    # 2023 but not 2020-2022, while other groups carry every year. 2021 has
    # no gold at all (a topic-wide gap): it is never listed as missing.
    rows = []
    for year in (2018, 2019, 2020, 2022, 2023):
        rows.append({"year": year, "demographic": "english_learners", "rate": 0.4})
        if year in (2018, 2019, 2023):
            rows.append({"year": year, "demographic": "all", "rate": 0.5})
    gold = _write_gold(tmp_path, rows)
    columns = [
        _col("year", "int32"),
        _col("demographic", "string", validValues=["all", "english_learners"]),
        _col("rate", "float64", unit="proportion", key_metric=True),
    ]
    contract = _build(columns, output_dir=gold)
    by_name = {p["name"]: p for p in contract["schema"][0]["properties"]}
    demo = _prop_cp(by_name["demographic"])
    # The demographic FK is covered: it is pinned to its 'all' total.
    assert demo["column_role"] == "fk_demographic"
    coverage = {e["value"]: e for e in demo["value_coverage"]}
    assert coverage["all"] == {
        "value": "all",
        "first_year": 2018,
        "last_year": 2023,
        "rows": 3,
        "missing_years": [2020, 2022],
    }
    # A value with no hole carries no missing_years key at all.
    assert "missing_years" not in coverage["english_learners"]
    assert demo["total_row_years"] == [2018, 2019, 2023]


def test_total_row_years_tells_a_blank_total_from_a_missing_one(tmp_path):
    # retained_students shape: the 'all' rows exist but never carry the key
    # metric -> no coverage entry for 'all' (never published), yet its rows
    # are listed in total_row_years.
    rows = [
        {"year": 2023, "demographic": "all", "rate": None},
        {"year": 2023, "demographic": "black", "rate": 0.3},
        {"year": 2024, "demographic": "all", "rate": None},
        {"year": 2024, "demographic": "black", "rate": 0.4},
    ]
    gold = _write_gold(tmp_path, rows)
    columns = [
        _col("year", "int32"),
        _col("demographic", "string", validValues=["all", "black"]),
        _col("rate", "float64", unit="proportion", key_metric=True),
    ]
    contract = _build(columns, output_dir=gold)
    by_name = {p["name"]: p for p in contract["schema"][0]["properties"]}
    demo = _prop_cp(by_name["demographic"])
    assert [e["value"] for e in demo["value_coverage"]] == ["black"]
    assert demo["total_row_years"] == [2023, 2024]


# ---------------------------------------------------------------------------
# Human-facing fields — title / summary / label / short_description
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "name,expected",
    [
        ("graduation_rate", "Graduation Rate"),
        ("cohort_size", "Cohort Size"),
        ("el_exit_rate", "EL Exit Rate"),
        ("revenues_and_expenditures", "Revenues and Expenditures"),
        ("dollars_per_fte", "Dollars per FTE"),
        ("ccrpi_flag", "CCRPI Flag"),
        ("out_of_field_teachers", "Out of Field Teachers"),
        ("pct_of_enrollment", "Percent of Enrollment"),
        ("num_tested", "Number Tested"),
        ("district_census_id", "District Census ID"),
        ("dropout_rate_9_12", "Dropout Rate 9 12"),
        ("sat_scores_recent", "SAT Scores Recent"),
    ],
)
def test_derive_label(name, expected):
    assert derive_label(name) == expected


def test_label_auto_derived_and_overridable():
    props, _ = build_properties(
        [
            _col("graduation_rate", "float64", unit="proportion"),
            _col("rev_exp_type", "string", label="Revenue / expenditure type"),
        ]
    )
    cps = {p["name"]: _prop_cp(p) for p in props}
    # Auto-derived Title Case label on every column.
    assert cps["graduation_rate"]["label"] == "Graduation Rate"
    # Explicit override wins over the derived form.
    assert cps["rev_exp_type"]["label"] == "Revenue / expenditure type"


def test_short_description_emitted_when_authored_and_omitted_otherwise():
    props, _ = build_properties(
        [
            _col(
                "rate",
                "float64",
                unit="proportion",
                short_description="Share of the cohort that graduated.",
            ),
            _col("cohort_size", "int64", unit="count"),
        ]
    )
    cps = {p["name"]: _prop_cp(p) for p in props}
    assert cps["rate"]["short_description"] == "Share of the cohort that graduated."
    # A column with no authored short_description carries none.
    assert "short_description" not in cps["cohort_size"]


def test_title_and_summary_emitted_as_top_custom_properties():
    contract = _build(
        [_col("year", "int32"), _col("rate", "float64", unit="proportion")],
        title="High School Graduation Rates",
        summary="Graduation rates by school, district, and subgroup, 2012-2025.",
    )
    top = _top_cp(contract)
    assert top["title"] == "High School Graduation Rates"
    assert top["summary"] == (
        "Graduation rates by school, district, and subgroup, 2012-2025."
    )


def test_missing_title_raises():
    with pytest.raises(ValueError, match="'title' is required"):
        _build([_col("year", "int32")], title="")


def test_missing_summary_raises():
    with pytest.raises(ValueError, match="'summary' is required"):
        _build([_col("year", "int32")], summary="   ")


def test_human_fields_not_in_schema_hash():
    # label / short_description / title / summary must not churn the schema hash
    # (rollout-safety: enriching a contract with human fields needs no version
    # bump and triggers no gold re-approval).
    base = [_col("year", "int32"), _col("rate", "float64", unit="proportion")]
    enriched = [
        _col("year", "int32"),
        _col(
            "rate",
            "float64",
            unit="proportion",
            label="The Rate",
            short_description="A one-liner.",
        ),
    ]
    h_base = _top_cp(_build([dict(c) for c in base]))["schema_hash"]
    h_enriched = _top_cp(
        _build([dict(c) for c in enriched], title="Other", summary="Other summary.")
    )["schema_hash"]
    assert h_base == h_enriched


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v"]))


def test_null_semantics_zero_is_real_variants():
    """zero_is_real is served as-is; a from-year forces the boolean False."""
    from src.utils.contract_emitter import _null_semantics

    assert _null_semantics(True, True, None) == {
        "suppressed_to_null": True,
        "zero_is_real": True,
    }
    assert _null_semantics(True, False, None) == {
        "suppressed_to_null": True,
        "zero_is_real": False,
    }
    assert _null_semantics(False, True, 2010) == {
        "suppressed_to_null": False,
        "zero_is_real": False,
        "zero_is_real_from_year": 2010,
    }
    # The mirror: zeros real THROUGH a year (rounded/suppressed after it).
    assert _null_semantics(True, True, None, 2022) == {
        "suppressed_to_null": True,
        "zero_is_real": False,
        "zero_is_real_until_year": 2022,
    }
    with pytest.raises(ValueError, match="not both"):
        _null_semantics(True, True, 2010, 2022)


def test_until_year_reaches_the_contract_and_stays_out_of_the_hash():
    cols = [
        _col("year", "int32"),
        _col("n", "int64", unit="count", key_metric=True),
    ]
    contract = _build(cols, zero_is_real=False, zero_is_real_until_year=2022)
    assert _schema_cp(contract)["null_semantics"] == {
        "suppressed_to_null": True,
        "zero_is_real": False,
        "zero_is_real_until_year": 2022,
    }
    assert _hash(contract) == _hash(_build(cols))


def test_write_data_dictionary_accepts_until_year():
    import inspect

    from src.utils.metadata import write_data_dictionary

    params = inspect.signature(write_data_dictionary).parameters
    assert params["zero_is_real_until_year"].default is None


def test_clean_undoubles_percent_escapes():
    from src.utils.contract_emitter import clean

    assert clean("about 30%%  of rows") == "about 30% of rows"


# ---------------------------------------------------------------------------
# non_additive / value_implications — author-declared, outside schema_hash
# ---------------------------------------------------------------------------


def _additivity_cols():
    return [
        _col("year", "int64"),
        _col("district_code", "string"),
        _col("school_code", "string"),
        _col("subject", "string", validValues=["all", "math", "ela", "science"]),
        _col("status", "string", validValues=["all", "native", "noncitizen"]),
        _col("place", "string", validValues=["all", "puerto_rico", "abroad"]),
        _col("num_tested", "int64", unit="count"),
        _col("num_public", "int64", unit="count"),
        _col("num_private", "int64", unit="count"),
        _col("pass_rate", unit="proportion", key_metric=True),
    ]


def test_non_additive_row_and_metric_entries_emitted():
    contract = _build(
        _additivity_cols(),
        non_additive=[
            {
                "column": "subject",
                "metrics": ["num_tested"],
                "reason": "  A student   takes several subjects. ",
            },
            {"column": "school_code", "reason": "Movers count at two schools."},
            {
                "column": "num_private",
                "with": ["num_public"],
                "reason": "People hold both.",
            },
        ],
    )
    entries = _schema_cp(contract)["non_additive"]
    assert entries == [
        {
            "column": "subject",
            "reason": "A student takes several subjects.",
            "metrics": ["num_tested"],
        },
        {"column": "school_code", "reason": "Movers count at two schools."},
        {
            "column": "num_private",
            "reason": "People hold both.",
            "with": ["num_public"],
        },
    ]


def test_non_additive_values_subset_quoted_and_validated():
    contract = _build(
        _additivity_cols(),
        non_additive=[
            {"column": "subject", "values": ["math", "ela"], "reason": "overlap"}
        ],
    )
    (entry,) = _schema_cp(contract)["non_additive"]
    assert entry["values"] == ["math", "ela"]
    dumped = yaml.safe_dump(contract, sort_keys=False)
    assert "- 'math'" in dumped  # force-quoted like the enum
    with pytest.raises(ValueError, match="total"):
        _build(
            _additivity_cols(),
            non_additive=[
                {"column": "subject", "values": ["all", "math"], "reason": "x"}
            ],
        )
    with pytest.raises(ValueError, match="two or more"):
        _build(
            _additivity_cols(),
            non_additive=[{"column": "subject", "values": ["math"], "reason": "x"}],
        )
    with pytest.raises(ValueError, match="enum"):
        _build(
            _additivity_cols(),
            non_additive=[
                {"column": "subject", "values": ["math", "art"], "reason": "x"}
            ],
        )


@pytest.mark.parametrize(
    "decl, match",
    [
        ({"column": "nope", "reason": "x"}, "unknown column"),
        ({"column": "subject"}, "reason"),
        ({"column": "subject", "reason": "x", "with": ["num_public"]}, "metric"),
        ({"column": "subject", "reason": "x", "metrics": ["subject"]}, "non-metrics"),
        ({"column": "num_private", "reason": "x"}, "with"),
        ({"column": "num_private", "reason": "x", "with": ["subject"]}, "non-metric"),
        ({"column": "year", "reason": "x"}, "role"),
        ({"column": "subject", "reason": "x", "extra": 1}, "unknown key"),
    ],
)
def test_non_additive_rejects_bad_declarations(decl, match):
    with pytest.raises(ValueError, match=match):
        _build(_additivity_cols(), non_additive=[decl])


def test_non_additive_duplicate_column_raises():
    with pytest.raises(ValueError, match="twice"):
        _build(
            _additivity_cols(),
            non_additive=[
                {"column": "subject", "reason": "a"},
                {"column": "subject", "reason": "b"},
            ],
        )


def test_value_implications_emitted_and_validated():
    decl = {
        "when": {"place": ["puerto_rico", "abroad"]},
        "implies": {"status": "native"},
        "excludes": {"status": ["noncitizen"]},
        "reason": "Born a citizen.",
    }
    contract = _build(_additivity_cols(), value_implications=[decl])
    (entry,) = _schema_cp(contract)["value_implications"]
    assert entry == decl
    bad = [
        ({**decl, "when": {"place": ["all"]}}, "non-total"),
        ({**decl, "implies": {"status": "all"}}, "non-total"),
        ({**decl, "implies": {"place": "abroad"}}, "itself"),
        ({**decl, "excludes": {"status": ["native"]}}, "other than the implied"),
        ({**decl, "excludes": {"subject": ["math"]}}, "not implied"),
        ({**decl, "when": {"place": ["abroad"], "status": ["native"]}}, "exactly one"),
        ({**decl, "reason": ""}, "reason"),
        ({**decl, "when": {"num_tested": ["1"]}}, "not a categorical"),
    ]
    for bad_decl, match in bad:
        with pytest.raises(ValueError, match=match):
            _build(_additivity_cols(), value_implications=[bad_decl])


def test_additivity_declarations_are_outside_schema_hash():
    plain = _build(_additivity_cols())
    declared = _build(
        _additivity_cols(),
        non_additive=[{"column": "subject", "reason": "overlap"}],
        value_implications=[
            {
                "when": {"place": ["puerto_rico"]},
                "implies": {"status": "native"},
                "reason": "Born a citizen.",
            }
        ],
    )
    assert _top_cp(plain)["schema_hash"] == _top_cp(declared)["schema_hash"]
    assert "non_additive" not in _schema_cp(plain)
    assert "value_implications" not in _schema_cp(plain)
    assert declared["version"] == plain["version"]


def test_year_meaning_emitted_outside_schema_hash():
    """A topic whose year labels something other than when its figures were
    measured declares it in prose; omitted when undeclared, never hashed."""
    plain = _build(_additivity_cols())
    declared = _build(
        _additivity_cols(),
        year_meaning="  Year 2027 is the 2026-27 school year;\n the figures are "
        "the ACS 2020-2024 estimates. ",
    )
    assert _schema_cp(declared)["year_meaning"] == (
        "Year 2027 is the 2026-27 school year; the figures are the ACS "
        "2020-2024 estimates."
    )
    assert "year_meaning" not in _schema_cp(plain)
    assert _top_cp(plain)["schema_hash"] == _top_cp(declared)["schema_hash"]
    assert declared["version"] == plain["version"]
    with pytest.raises(ValueError, match="year_meaning"):
        _build(_additivity_cols(), year_meaning="   ")


def test_search_aliases_emitted_outside_schema_hash():
    """The everyday EN/ES search phrases are cleaned, de-duplicated in order
    and emitted last; omitted when undeclared, never hashed."""
    plain = _build(_additivity_cols())
    declared = _build(
        _additivity_cols(),
        search_aliases={
            "en": ["  kids  missing school ", "Kids missing school", "absences"],
            "es": ["ausentismo escolar"],
        },
    )
    assert _schema_cp(declared)["search_aliases"] == {
        "en": ["kids missing school", "absences"],
        "es": ["ausentismo escolar"],
    }
    assert declared["schema"][0]["customProperties"][-1]["property"] == "search_aliases"
    assert "search_aliases" not in _schema_cp(plain)
    assert _top_cp(plain)["schema_hash"] == _top_cp(declared)["schema_hash"]
    assert declared["version"] == plain["version"]


@pytest.mark.parametrize(
    "aliases, problem",
    [
        ({"en": ["absences"]}, "exactly the keys"),
        ({"en": ["absences"], "es": []}, "non-empty list"),
        ({"en": ["absences"], "es": ["  "]}, "empty or non-text"),
        ({"en": ["x" * 61], "es": ["ausencias"]}, "longer than 60"),
        ({"en": [f"word {i}" for i in range(21)], "es": ["a b"]}, "more than 20"),
    ],
)
def test_search_aliases_rejects_malformed_declarations(aliases, problem):
    with pytest.raises(ValueError, match=problem):
        _build(_additivity_cols(), search_aliases=aliases)


def _density_cols():
    return [
        _col("year", "int64"),
        _col("district_code", "string"),
        _col("school_code", "string"),
        _col("num_population", "int64", unit="count", key_metric=True),
        _col("num_population_moe", "int64", unit="count"),
        _col("population_per_sq_mi", unit="rate_per_area"),
        _col("population_per_sq_mi_moe", unit="rate_per_area"),
        _col("land_area_sq_mi", unit="area"),
    ]


_DENSITY = {
    "column": "population_per_sq_mi",
    "numerator": "num_population",
    "denominator": "land_area_sq_mi",
}


def test_pooled_rates_emitted_outside_schema_hash():
    """A rate that pools as a ratio of sums (a zone's density) is declared
    explicitly; omitted when undeclared, never hashed."""
    plain = _build(_density_cols())
    declared = _build(_density_cols(), pooled_rates=[dict(_DENSITY)])
    assert _schema_cp(declared)["pooled_rates"] == [_DENSITY]
    assert "pooled_rates" not in _schema_cp(plain)
    assert _top_cp(plain)["schema_hash"] == _top_cp(declared)["schema_hash"]
    assert declared["version"] == plain["version"]


@pytest.mark.parametrize(
    ("entry", "match"),
    [
        ({**_DENSITY, "column": "nope"}, "not metric columns"),
        ({**_DENSITY, "column": "num_population_moe"}, "is not a rate"),
        ({**_DENSITY, "numerator": "land_area_sq_mi"}, "numerator"),
        ({**_DENSITY, "denominator": "population_per_sq_mi_moe"}, "denominator"),
        ({**_DENSITY, "denominator": "num_population"}, "must differ"),
        ({"column": "population_per_sq_mi", "numerator": "num_population"}, "keys"),
        ({**_DENSITY, "reason": "x"}, "keys"),
    ],
)
def test_pooled_rates_validated(entry, match):
    with pytest.raises(ValueError, match=match):
        _build(_density_cols(), pooled_rates=[entry])


def test_pooled_rates_column_declared_once():
    with pytest.raises(ValueError, match="declared twice"):
        _build(_density_cols(), pooled_rates=[dict(_DENSITY), dict(_DENSITY)])


_MIN_COUNT = {
    "count": 5,
    "reason": "  The publisher withholds rates based on 1-4 deaths.\n ",
}


def _rate_cols(numerator_unit="count"):
    return [
        _col("year", "int64"),
        _col("county_fips", "string"),
        _col("death_rate_per_100k", unit="rate_per_population", key_metric=True),
        _col("num_deaths", "int64", unit=numerator_unit, metric_component="numerator"),
        _col("num_population", "int64", unit="count", metric_component="denominator"),
    ]


def test_pooled_min_count_emitted_outside_schema_hash():
    """The publisher's small-count rule for pooled figures: emitted cleaned on
    a topic with a component pair, omitted when undeclared, never hashed."""
    plain = _build(_rate_cols())
    declared = _build(_rate_cols(), pooled_min_count=dict(_MIN_COUNT))
    assert _schema_cp(declared)["pooled_min_count"] == {
        "count": 5,
        "reason": "The publisher withholds rates based on 1-4 deaths.",
    }
    assert "pooled_min_count" not in _schema_cp(plain)
    assert _top_cp(plain)["schema_hash"] == _top_cp(declared)["schema_hash"]
    assert declared["version"] == plain["version"]


def test_pooled_min_count_covers_pooled_rates():
    """A topic whose only pooled figure is a pooled_rates entry declares it
    too (the entry's numerator is a count)."""
    contract = _build(
        _density_cols(), pooled_rates=[dict(_DENSITY)], pooled_min_count=_MIN_COUNT
    )
    assert _schema_cp(contract)["pooled_min_count"]["count"] == 5


@pytest.mark.parametrize(
    ("value", "match"),
    [
        ({**_MIN_COUNT, "count": 0}, "positive int"),
        ({**_MIN_COUNT, "count": -5}, "positive int"),
        ({**_MIN_COUNT, "count": True}, "positive int"),
        ({**_MIN_COUNT, "count": "5"}, "positive int"),
        ({**_MIN_COUNT, "count": 4.5}, "positive int"),
        ({**_MIN_COUNT, "reason": "   "}, "reason must be text"),
        ({**_MIN_COUNT, "reason": None}, "reason must be text"),
        ({"count": 5}, "keys"),
        ({**_MIN_COUNT, "metrics": ["num_deaths"]}, "keys"),
        (5, "keys"),
    ],
)
def test_pooled_min_count_validated(value, match):
    with pytest.raises(ValueError, match=match):
        _build(_rate_cols(), pooled_min_count=value)


def test_pooled_min_count_needs_a_pooled_figure():
    """No pooled_rates entry and no full component pair: nothing to guard."""
    cols = [
        _col("year", "int64"),
        _col("county_fips", "string"),
        _col("death_rate_per_100k", unit="rate_per_population", key_metric=True),
        _col("num_deaths", "int64", unit="count", metric_component="numerator"),
    ]
    with pytest.raises(ValueError, match="no pooled figure"):
        _build(cols, pooled_min_count=_MIN_COUNT)


def test_pooled_min_count_needs_event_count_numerators():
    """A rule on events cannot cover a pooled figure whose numerator is not
    an event count (dollars per beneficiary)."""
    cols = [
        _col("year", "int64"),
        _col("county_fips", "string"),
        _col("payment_per_capita", unit="currency", key_metric=True),
        _col("payment_amount", unit="currency"),
        _col("num_beneficiaries", "int64", unit="count"),
    ]
    with pytest.raises(ValueError, match="not event counts"):
        _build(
            cols,
            pooled_rates=[
                {
                    "column": "payment_per_capita",
                    "numerator": "payment_amount",
                    "denominator": "num_beneficiaries",
                }
            ],
            pooled_min_count=_MIN_COUNT,
        )


def test_non_additive_conditional_flag():
    """A row overlap only some combinations show (split-grade schools' zones)
    is declared conditional; emitted only when true, row entries only."""
    contract = _build(
        _additivity_cols(),
        non_additive=[
            {"column": "school_code", "reason": "Split grades.", "conditional": True},
            {"column": "subject", "reason": "Several subjects.", "conditional": False},
        ],
    )
    decls = {d["column"]: d for d in _schema_cp(contract)["non_additive"]}
    assert decls["school_code"]["conditional"] is True
    assert "conditional" not in decls["subject"]
    with pytest.raises(ValueError, match="'conditional' must be true or false"):
        _build(
            _additivity_cols(),
            non_additive=[{"column": "school_code", "reason": "x", "conditional": 1}],
        )
    with pytest.raises(ValueError, match="row entries only"):
        _build(
            _additivity_cols(),
            non_additive=[
                {
                    "column": "num_public",
                    "reason": "x",
                    "with": ["num_private"],
                    "conditional": True,
                }
            ],
        )


def test_non_additive_overlap_share_names_a_proportion_metric():
    """A row overlap the data measures names its share column."""
    cols = [*_density_cols(), _col("pct_level_overcounted", unit="proportion")]
    contract = _build(
        cols,
        non_additive=[
            {
                "column": "school_code",
                "reason": "Split grades.",
                "overlap_share": "pct_level_overcounted",
            }
        ],
    )
    (decl,) = _schema_cp(contract)["non_additive"]
    assert decl["overlap_share"] == "pct_level_overcounted"
    for bad in ("land_area_sq_mi", "nope"):
        with pytest.raises(ValueError, match="'overlap_share' must name a proportion"):
            _build(
                cols,
                non_additive=[
                    {"column": "school_code", "reason": "x", "overlap_share": bad}
                ],
            )


# ---------------------------------------------------------------------------
# limitations_extra, extra tags, series_breaks
# ---------------------------------------------------------------------------


def test_limitations_extra_appends_after_derived_prose():
    base = _build([_col("year", "int32")])["description"]["limitations"]
    contract = _build([_col("year", "int32")], limitations_extra="One more caveat.")
    assert contract["description"]["limitations"] == f"{base} One more caveat."


def test_limitations_extra_with_custom_limitations_raises():
    with pytest.raises(ValueError, match="limitations_extra"):
        _build(
            [_col("year", "int32")],
            limitations="Custom.",
            limitations_extra="More.",
        )


def test_limitations_extra_empty_raises():
    with pytest.raises(ValueError, match="limitations_extra"):
        _build([_col("year", "int32")], limitations_extra="  ")


def test_extra_tags_follow_derived_tags_deduplicated():
    contract = _build([_col("year", "int32")], tags=["GOSA", "goews", "education"])
    assert contract["tags"] == [
        "education",
        "test source",
        "synthetic_topic",
        "gosa",
        "goews",
    ]


def test_default_tags_unchanged_without_extra_tags():
    contract = _build([_col("year", "int32")])
    assert contract["tags"] == ["education", "test source", "synthetic_topic"]


def _break_cols():
    return [
        _col("year", "int32"),
        _col("rating", unit="rating", value_min=1, value_max=5),
        _col("num_tested", "int64", unit="count"),
    ]


def test_series_breaks_emitted_sorted_and_scoped():
    contract = _build(
        _break_cols(),
        available_years=[2020, 2021, 2022, 2023, 2024],
        series_breaks=[
            {"year": 2024, "reason": "Revised method.", "metrics": ["rating"]},
            {"year": 2022, "reason": "New count basis."},
        ],
    )
    assert _schema_cp(contract)["series_breaks"] == [
        {"year": 2022, "reason": "New count basis."},
        {"year": 2024, "reason": "Revised method.", "metrics": ["rating"]},
    ]


def test_series_breaks_omitted_when_none():
    assert "series_breaks" not in _schema_cp(_build(_break_cols()))


def test_series_breaks_outside_schema_hash():
    plain = _build(_break_cols(), available_years=[2020, 2021])
    broken = _build(
        _break_cols(),
        available_years=[2020, 2021],
        series_breaks=[{"year": 2021, "reason": "Revised method."}],
    )
    assert _top_cp(plain)["schema_hash"] == _top_cp(broken)["schema_hash"]


@pytest.mark.parametrize(
    ("entry", "match"),
    [
        ({"year": 2020, "reason": "First year."}, "after the first"),
        ({"year": 2019, "reason": "Absent year."}, "after the first"),
        ({"year": "2021", "reason": "Text year."}, "int"),
        ({"year": 2021, "reason": " "}, "reason"),
        ({"year": 2021}, "needs 'year' and 'reason'"),
        ({"year": 2021, "reason": "x", "when": 1}, "unknown keys"),
        ({"year": 2021, "reason": "x", "metrics": ["year"]}, "not metric"),
        ({"year": 2021, "reason": "x", "metrics": []}, "non-empty"),
    ],
)
def test_series_breaks_malformed_raises(entry, match):
    with pytest.raises(ValueError, match=match):
        _build(
            _break_cols(),
            available_years=[2020, 2021, 2022],
            series_breaks=[entry],
        )


def test_series_breaks_duplicate_year_raises():
    with pytest.raises(ValueError, match="declared twice"):
        _build(
            _break_cols(),
            available_years=[2020, 2021],
            series_breaks=[
                {"year": 2021, "reason": "a"},
                {"year": 2021, "reason": "b"},
            ],
        )


# ---------------------------------------------------------------------------
# year_window (pooled multi-year windows)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("years", "n", "overlapping", "gaps"),
    [
        # CDC's rolling 3-year windows, no 2020-2022 window: overlapping,
        # and the missing window end year stays a gap.
        ([2017, 2018, 2019, 2020, 2021, 2023, 2024], 3, True, [2022]),
        # OASIS's back-to-back 5-year windows: the years inside a window
        # are covered, not gaps.
        ([2005, 2010, 2015, 2020, 2025], 5, False, []),
        # A missing back-to-back window is a gap at its end year only.
        ([2005, 2015, 2020], 5, False, [2010]),
        # One cancer release: a single window, not overlapping.
        ([2023], 5, False, []),
    ],
)
def test_year_window_reads_overlap_from_gold_years(years, n, overlapping, gaps):
    contract = _build(_break_cols(), available_years=years, year_window={"years": n})
    assert _schema_cp(contract)["year_window"] == {
        "years": n,
        "overlapping": overlapping,
    }
    assert _top_cp(contract)["available_years"] == years
    assert _top_cp(contract)["year_gaps"] == gaps


def test_year_window_omitted_when_none_and_gaps_unchanged():
    contract = _build(_break_cols(), available_years=[2005, 2010])
    assert "year_window" not in _schema_cp(contract)
    assert _top_cp(contract)["year_gaps"] == [2006, 2007, 2008, 2009]


def test_year_window_outside_schema_hash():
    plain = _build(_break_cols(), available_years=[2005, 2010])
    windowed = _build(
        _break_cols(), available_years=[2005, 2010], year_window={"years": 5}
    )
    assert _top_cp(plain)["schema_hash"] == _top_cp(windowed)["schema_hash"]


def test_year_window_declared_overlap_must_match_gold():
    _build(
        _break_cols(),
        available_years=[2017, 2018],
        year_window={"years": 3, "overlapping": True},
    )
    with pytest.raises(ValueError, match="declared overlapping=False"):
        _build(
            _break_cols(),
            available_years=[2017, 2018],
            year_window={"years": 3, "overlapping": False},
        )
    with pytest.raises(ValueError, match="declared overlapping=True"):
        _build(
            _break_cols(),
            available_years=[2005, 2010],
            year_window={"years": 5, "overlapping": True},
        )


def test_year_window_without_gold_years_keeps_the_declared_value():
    contract = _build(_break_cols(), year_window={"years": 3, "overlapping": True})
    assert _schema_cp(contract)["year_window"] == {"years": 3, "overlapping": True}


@pytest.mark.parametrize(
    ("decl", "years", "match"),
    [
        ([5], [2005], "must be a dict"),
        ({}, [2005], "needs 'years'"),
        ({"years": 5, "step": 5}, [2005], "unknown keys"),
        ({"years": 1}, [2005], "at least 2"),
        ({"years": "5"}, [2005], "at least 2"),
        ({"years": True}, [2005], "at least 2"),
        ({"years": 5, "overlapping": "no"}, [2005], "true or false"),
        # Back-to-back windows off the N-year step leave years uncovered.
        ({"years": 5}, [2005, 2012], "multiple of 5"),
    ],
)
def test_year_window_malformed_raises(decl, years, match):
    with pytest.raises(ValueError, match=match):
        _build(_break_cols(), available_years=years, year_window=decl)


# ---------------------------------------------------------------------------
# Column names that would collide with REST filter parameters
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("name", ["score_min", "score_max", "school"])
def test_a_column_named_like_a_rest_parameter_is_refused(name):
    """``{metric}_min`` / ``{metric}_max`` and ``school`` are REST filters."""
    with pytest.raises(ValueError, match="collide with REST filter parameters"):
        build_properties([_col(name, unit="count"), _col("year", "int64")])

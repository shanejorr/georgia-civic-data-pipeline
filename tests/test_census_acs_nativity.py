"""Tests for the shared census/acs nativity vocabulary (``_nativity.py``)."""

import pytest

from src.etl.census.acs import _nativity as nat


def test_citizenship_status_enum_is_pinned_in_served_order():
    assert nat.CITIZENSHIP_STATUS_VALUES == (
        "all",
        "native",
        "foreign_born",
        "naturalized",
        "noncitizen",
    )


def test_place_of_birth_enum_is_pinned_in_served_order():
    assert nat.PLACE_OF_BIRTH_VALUES == (
        "all",
        "born_in_state",
        "born_other_state",
        "native_born_abroad",
        "foreign_born",
    )


def test_prose_covers_every_value_in_order():
    assert tuple(nat.CITIZENSHIP_STATUS_PROSE) == nat.CITIZENSHIP_STATUS_VALUES
    assert tuple(nat.PLACE_OF_BIRTH_PROSE) == nat.PLACE_OF_BIRTH_VALUES
    for prose in (nat.CITIZENSHIP_STATUS_PROSE, nat.PLACE_OF_BIRTH_PROSE):
        assert all(v.strip() for v in prose.values())


def test_s0501_columns_map_bijectively_onto_citizenship_status():
    assert list(nat.S0501_COLUMN_TO_CITIZENSHIP_STATUS) == [
        "C01",
        "C02",
        "C03",
        "C04",
        "C05",
    ]
    assert tuple(nat.S0501_COLUMN_TO_CITIZENSHIP_STATUS.values()) == (
        nat.CITIZENSHIP_STATUS_VALUES
    )


def test_descriptions_state_the_hierarchy_and_partition_facts():
    assert "naturalized + noncitizen" in nat.CITIZENSHIP_STATUS_DESCRIPTION
    assert "never be summed" in nat.CITIZENSHIP_STATUS_DESCRIPTION
    assert "partition" in nat.PLACE_OF_BIRTH_DESCRIPTION


def test_check_vocabulary_rejects_drift():
    with pytest.raises(ValueError, match="drift"):
        nat.check_vocabulary(("all", "x"), {"all": "a", "y": "b"})
    with pytest.raises(ValueError, match="'all'"):
        nat.check_vocabulary(("native", "all"), {"native": "a", "all": "b"})

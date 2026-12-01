"""Unit tests for the total/"all" sentinel detector (``src.utils.sentinels``).

Mirrors the dashboard's ``sentinel.test.ts`` cases so the two implementations stay
in lockstep — in particular the whole-token rule (no substring matches).
"""

from __future__ import annotations

from src.utils.sentinels import enum_values, find_sentinel


def test_prefers_exact_all():
    assert find_sentinel(["black", "all", "hispanic"]) == "all"
    # Case-insensitive, original case preserved.
    assert find_sentinel(["Black", "All"]) == "All"


def test_other_sentinel_tokens():
    assert find_sentinel(["math", "english", "composite", "overall"]) == "overall"
    assert find_sentinel(["k12", "total"]) == "total"
    assert find_sentinel(["statewide", "region_a"]) == "statewide"


def test_no_sentinel_returns_none():
    assert find_sentinel(["composite", "english", "math"]) is None
    assert find_sentinel(["k", "1", "2", "3"]) is None


def test_whole_token_only_no_substring():
    # "combined_english_writing" must NOT match the "combined" token.
    assert find_sentinel(["combined_english_writing", "math"]) is None


def test_empty_and_none():
    assert find_sentinel(None) is None
    assert find_sentinel([]) is None


def test_enum_values_unwraps_odcs_3_2_objects():
    """The 3.2 EnumValue object form is what the emitters now write."""
    prop = {"enum": [{"value": "composite"}, {"value": "english"}]}
    assert enum_values(prop) == ["composite", "english"]
    # Extra EnumValue keys are ignored; only `value` is read.
    assert enum_values({"enum": [{"value": "a", "label": "A"}]}) == ["a"]


def test_enum_values_tolerates_pre_3_2_scalars():
    """A contract still in the scalar form reads correctly, so the accessor is
    safe against a contract emitted before the 3.2 migration."""
    assert enum_values({"enum": ["composite", "english"]}) == ["composite", "english"]


def test_enum_values_absent_or_empty():
    assert enum_values({}) == []
    assert enum_values({"enum": None}) == []
    assert enum_values({"enum": []}) == []


def test_enum_values_composes_with_find_sentinel():
    """The pair readers actually use: unwrap, then classify."""
    prop = {"enum": [{"value": "black"}, {"value": "all"}]}
    assert find_sentinel(enum_values(prop)) == "all"

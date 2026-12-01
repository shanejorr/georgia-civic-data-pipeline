"""The per-school status table (``_school_status.parquet``): its build and
the validator's gates on it. Synthetic and CI-safe: no gold, no network.

``build_school_status`` gives every school of the standard districts one row
saying whether it has a zone (``zoned``), has none by design (``no_zone``) or
should have one that is not collected (``not_yet_collected``). The validator
then holds the table to the zones, the registry and the schools dimension:
each rule is its own named check, and each is exercised here by breaking a
good table one way.
"""

from __future__ import annotations

import polars as pl
import pytest

from src.etl.education.school_zones.school_attendance_zones import (
    _inventory as inventory,
)
from src.etl.education.school_zones.school_attendance_zones import (
    _registry as reg,
)
from src.etl.education.school_zones.school_attendance_zones import (
    transform,
    validate,
)

YEAR = transform.YEAR
COLUMNS = [c["name"] for c in transform.SCHOOL_STATUS_COLUMNS]
EVIDENCE = "no zone in the district's layers (reviewer note 2026-09-27)"
MAGNET_REASON = "Magnet school: students enroll by application, not by attendance zone."
PARTIAL_REASON = "Middle: The district publishes no middle school map."


def _school(district: str, code: str, **over) -> inventory.InventorySchool:
    fields = {
        "district_code": district,
        "school_code": code,
        "name": f"School {code}",
        "grade_low": "k",
        "grade_high": "05",
        "latitude": 33.0,
        "longitude": -84.0,
        "nces_school_id": None,
        "charter": False,
        "nces_type": None,
        "virtual": False,
        "magnet": False,
    }
    return inventory.InventorySchool(**{**fields, **over})


def _district(code: str, **fields) -> reg.District:
    return reg.District(
        district_code=code,
        name=f"District {code}",
        tier="A",
        terms={},
        zones=(),
        expected_schools={},
        **fields,
    )


INVENTORY = {
    "601": (
        _school("601", "0101", grade_high="08"),  # zoned at two levels
        _school("601", "0102", charter=True, grade_low="09", grade_high="12"),
        _school("601", "0103", charter=True),  # rule entry
        _school("601", "0104"),  # judgment entry
        _school("601", "0105", grade_low="06", grade_high="08"),  # no zone yet
        _school("601", "0107", charter=True),  # zoned: true, zone not collected
        _school("601", "0108", virtual=True),  # a rule with no entry
    ),
    "602": (_school("602", "0101"),),
}
DISTRICTS = {
    "601": _district(
        "601",
        schools_since_snapshot={
            "0106": {"name": "New School", "grades": ["k", "05"], "evidence": "e"}
        },
    ),
    "602": _district("602", blocker="No source."),
}
EXCLUSIONS = {
    "601": {
        "0102": {
            "name": "x",
            "rule": "charter",
            "reason": "conversion charter with its own zone",
            "zoned": True,
            "evidence": EVIDENCE,
        },
        "0103": {"name": "x", "rule": "charter", "reason": "rule-based: charter"},
        "0104": {
            "name": "x",
            "category": "magnet_or_choice",
            "reason": MAGNET_REASON,
            "evidence": EVIDENCE,
        },
        "0107": {"name": "x", "rule": "charter", "reason": "r", "zoned": True},
    }
}
ZONES = pl.DataFrame(
    {
        "district_code": ["601"] * 4,
        "school_code": ["0101", "0101", "0102", "0106"],
        # Out of level order on purpose: zone_levels is sorted by level.
        "zone_level": ["middle", "elementary", "high", "elementary"],
    }
)
COVERAGE = pl.DataFrame(
    {"district_code": ["601", "602"], "reason": [PARTIAL_REASON, None]}
)
DIMENSION_KEYS = frozenset(
    {(d, s.school_code) for d, schools in INVENTORY.items() for s in schools}
    | {("601", "0106")}
)


@pytest.fixture(autouse=True)
def synthetic_inventory(monkeypatch):
    """The schools dimension, replaced: ``district_schools`` reads these."""
    monkeypatch.setattr(inventory, "load_inventory", lambda: INVENTORY)
    monkeypatch.setattr(inventory, "_all_dimension_keys", lambda: DIMENSION_KEYS)


@pytest.fixture
def status() -> pl.DataFrame:
    return transform.build_school_status(DISTRICTS, ZONES, COVERAGE, EXCLUSIONS)


def _row(status: pl.DataFrame, district: str, school: str) -> dict:
    return status.filter(
        (pl.col("district_code") == district) & (pl.col("school_code") == school)
    ).to_dicts()[0]


# ── the build ─────────────────────────────────────────────────────────────


def test_one_row_per_inventory_school_in_grain_order(status):
    assert status.columns == COLUMNS
    assert dict(status.schema) == transform.SCHOOL_STATUS_SCHEMA
    keys = list(status.select("district_code", "school_code").iter_rows())
    assert keys == sorted(DIMENSION_KEYS)
    assert set(status["year"]) == {YEAR}


def test_zoned_school_lists_its_levels_in_level_order(status):
    row = _row(status, "601", "0101")
    assert row["zone_status"] == "zoned"
    assert row["zone_levels"] == "elementary, middle"
    assert row["no_zone_category"] is None and row["reason"] is None


def test_zoned_true_override_is_zoned_not_excluded(status):
    # A charter the rule would exclude, with its own zone (Walton High).
    row = _row(status, "601", "0102")
    assert (row["zone_status"], row["zone_levels"]) == ("zoned", "high")
    assert row["reason"] is None


def test_zoned_true_override_without_a_zone_is_not_yet_collected(status):
    row = _row(status, "601", "0107")
    assert row["zone_status"] == "not_yet_collected"
    assert row["reason"] == PARTIAL_REASON


def test_school_opened_since_the_snapshot_has_a_row(status):
    row = _row(status, "601", "0106")
    assert (row["zone_status"], row["zone_levels"]) == ("zoned", "elementary")


def test_rule_entry_serves_the_rule_sentence_not_the_yaml_label(status):
    row = _row(status, "601", "0103")
    assert row["zone_status"] == "no_zone"
    assert row["no_zone_category"] == "charter"
    assert row["reason"] == reg.RULE_REASON["charter"]
    assert row["zone_levels"] is None


def test_judgment_entry_serves_its_category_and_reason_as_written(status):
    row = _row(status, "601", "0104")
    assert row["zone_status"] == "no_zone"
    assert row["no_zone_category"] == "magnet_or_choice"
    assert row["reason"] == MAGNET_REASON


def test_rule_excluded_school_without_an_entry_uses_its_rules(status):
    row = _row(status, "601", "0108")
    assert row["zone_status"] == "no_zone"
    assert row["no_zone_category"] == "virtual"
    assert row["reason"] == reg.RULE_REASON["virtual"]


def test_school_awaiting_a_zone_carries_the_district_reason(status):
    row = _row(status, "601", "0105")
    assert row["zone_status"] == "not_yet_collected"
    assert row["reason"] == PARTIAL_REASON
    assert row["no_zone_category"] is None and row["zone_levels"] is None


def test_district_without_a_coverage_reason_gets_the_generic_sentence(status):
    row = _row(status, "602", "0101")
    assert row["zone_status"] == "not_yet_collected"
    assert row["reason"] == transform.NOT_COLLECTED_REASON
    assert reg.is_sentence(transform.NOT_COLLECTED_REASON)


def test_evidence_never_reaches_the_table(status):
    text = " ".join(
        str(v) for row in status.iter_rows() for v in row if isinstance(v, str)
    )
    assert EVIDENCE not in text
    assert "reviewer note" not in text and "rule-based" not in text


def test_counts_by_status_and_category(status):
    counts = transform.school_status_counts(status)
    assert counts["by_zone_status"] == {
        "no_zone": 3,
        "not_yet_collected": 3,
        "zoned": 3,
    }
    assert counts["by_no_zone_category"] == {
        "charter": 1,
        "magnet_or_choice": 1,
        "virtual": 1,
    }


def test_statuses_and_columns_are_described_in_the_contract_entry():
    described = {c["name"]: c["description"] for c in transform.SCHOOL_STATUS_COLUMNS}
    assert list(described) == list(transform.SCHOOL_STATUS_SCHEMA)
    for value in transform.ZONE_STATUSES:
        assert value in described["zone_status"]
    for value in reg.NO_ZONE_CATEGORIES:
        assert value in described["no_zone_category"]


# ── the validator's gates ─────────────────────────────────────────────────


def _check(status: pl.DataFrame, **over) -> dict[str, validate.CheckResult]:
    kwargs = {
        "year": YEAR,
        "contract_columns": COLUMNS,
        "dimension_keys": DIMENSION_KEYS,
        **over,
    }
    results = validate.check_school_status(
        status, ZONES, COVERAGE, DISTRICTS, EXCLUSIONS, **kwargs
    )
    return {r.name: r for r in results}


def _set(status: pl.DataFrame, school: str, **values) -> pl.DataFrame:
    """``status`` with one 601 school's columns replaced."""
    hit = (pl.col("district_code") == "601") & (pl.col("school_code") == school)
    return status.with_columns(
        pl.when(hit)
        .then(pl.lit(v, dtype=status.schema[c]))
        .otherwise(pl.col(c))
        .alias(c)
        for c, v in values.items()
    )


def _failing(results: dict[str, validate.CheckResult]) -> set[str]:
    return {name for name, r in results.items() if r.status == "fail"}


def test_a_good_table_passes_every_gate(status):
    results = _check(status)
    assert set(results) == {
        "school_status_schema",
        "school_status_grain_unique",
        "school_status_foreign_keys",
        "school_status_row_set",
        "school_status_zoned_matches_zones",
        "school_status_no_zone_matches_exclusions",
        "school_status_reasons",
    }
    assert not _failing(results)


@pytest.mark.parametrize(
    "broken",
    [
        lambda s: s.drop("reason"),
        lambda s: s.select(
            ["school_code", *[c for c in s.columns if c != "school_code"]]
        ),
        lambda s: s.with_columns(pl.col("year").cast(pl.Int64)),
    ],
)
def test_schema_gate(status, broken):
    assert _failing(_check(broken(status))) == {"school_status_schema"}


def test_schema_gate_needs_the_contract_entry(status):
    assert _failing(_check(status, contract_columns=None)) == {"school_status_schema"}


def test_grain_gate_catches_a_duplicate_school(status):
    doubled = pl.concat([status, status.head(1)])
    assert "school_status_grain_unique" in _failing(_check(doubled))


def test_grain_gate_catches_another_year(status):
    other = _set(status, "0101", year=YEAR - 1)
    assert "school_status_grain_unique" in _failing(_check(other))


def test_foreign_key_gate(status):
    keys = DIMENSION_KEYS - {("601", "0105")}
    failing = _failing(_check(status, dimension_keys=keys))
    assert failing == {"school_status_foreign_keys"}


def test_row_set_gate_catches_a_missing_school(status):
    fewer = status.filter(pl.col("school_code") != "0105")
    assert _failing(_check(fewer)) == {"school_status_row_set"}


def test_row_set_gate_catches_a_school_outside_the_inventories(status):
    extra = status.head(1).with_columns(
        pl.lit("799").alias("district_code"),
        pl.lit("not_yet_collected").alias("zone_status"),
        pl.lit(None, dtype=pl.Utf8).alias("zone_levels"),
        pl.lit("No source.").alias("reason"),
    )
    failing = _failing(
        _check(
            pl.concat([status, extra]),
            dimension_keys=DIMENSION_KEYS | {("799", "0101")},
        )
    )
    assert "school_status_row_set" in failing


@pytest.mark.parametrize(
    "values",
    [
        # A school with zone rows not marked zoned.
        {
            "zone_status": "not_yet_collected",
            "zone_levels": None,
            "reason": PARTIAL_REASON,
        },
        # Marked zoned, with levels its zone rows do not carry.
        {"zone_levels": "elementary"},
        {"zone_levels": "middle, elementary"},
    ],
)
def test_zoned_gate(status, values):
    failing = _failing(_check(_set(status, "0101", **values)))
    assert failing == {"school_status_zoned_matches_zones"}


def test_zoned_gate_rejects_a_status_outside_the_vocabulary(status):
    failing = _failing(_check(_set(status, "0101", zone_status="collected")))
    assert "school_status_zoned_matches_zones" in failing


def test_zoned_gate_catches_a_school_marked_zoned_without_a_zone(status):
    wrong = _set(status, "0105", zone_status="zoned", zone_levels="middle", reason=None)
    assert _failing(_check(wrong)) == {"school_status_zoned_matches_zones"}


@pytest.mark.parametrize(
    ("school", "values"),
    [
        # An excluded school reported as awaiting a zone.
        (
            "0104",
            {
                "zone_status": "not_yet_collected",
                "no_zone_category": None,
                "reason": PARTIAL_REASON,
            },
        ),
        # A school awaiting a zone reported as having none by design.
        (
            "0105",
            {
                "zone_status": "no_zone",
                "no_zone_category": "other",
                "reason": PARTIAL_REASON,
            },
        ),
        ("0104", {"no_zone_category": None}),
        ("0104", {"no_zone_category": "boarding"}),
        ("0104", {"no_zone_category": "charter"}),  # not the entry's category
        ("0105", {"no_zone_category": "other"}),  # a category outside no_zone
    ],
)
def test_no_zone_gate(status, school, values):
    failing = _failing(_check(_set(status, school, **values)))
    assert failing == {"school_status_no_zone_matches_exclusions"}


@pytest.mark.parametrize(
    ("school", "reason"),
    [
        ("0104", None),
        ("0105", None),
        ("0104", "magnet school (application-based)"),  # a fragment
        ("0104", EVIDENCE + "."),  # not the exclusion's published reason
        ("0103", "rule-based: charter"),  # the seeder's label
        ("0105", "Some other sentence."),  # not the district's coverage reason
        ("0101", "A zoned school needs no reason."),
    ],
)
def test_reason_gate(status, school, reason):
    failing = _failing(_check(_set(status, school, reason=reason)))
    assert failing == {"school_status_reasons"}

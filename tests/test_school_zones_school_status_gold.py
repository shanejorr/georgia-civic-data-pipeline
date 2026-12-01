"""Real-gold consistency checks for the per-school status table.

``_school_status.parquet`` is recomputed here from first principles, not
through the transform's own builder: the schools dimension gives the row set,
``zones.parquet`` says who is zoned, ``exclusions.yaml`` says who has no zone
by design, and the coverage table gives the reason for the rest.

Skips cleanly when the file is absent (CI has no gold; a checkout whose gold
predates the table has no file). No network. Read-only.
"""

from __future__ import annotations

from pathlib import Path

import polars as pl
import pytest
import yaml

GOLD = Path("data/gold")
YEAR = 2027
YEAR_DIR = GOLD / f"education/school_attendance_zones/year={YEAR}"
STATUS = YEAR_DIR / "_school_status.parquet"
EXCLUSIONS = Path(
    "src/etl/education/school_zones/school_attendance_zones/exclusions.yaml"
)
SOURCES = EXCLUSIONS.with_name("sources.yaml")
KEYS = ["district_code", "school_code"]
STATUSES = {"zoned", "no_zone", "not_yet_collected"}
LEVEL_ORDER = ["elementary", "middle", "high"]

pytestmark = [
    pytest.mark.data,
    pytest.mark.skipif(not STATUS.exists(), reason="no local school status gold"),
]


@pytest.fixture(scope="module")
def status() -> pl.DataFrame:
    return pl.read_parquet(STATUS)


@pytest.fixture(scope="module")
def zones() -> pl.DataFrame:
    return pl.read_parquet(YEAR_DIR / "zones.parquet", columns=[*KEYS, "zone_level"])


@pytest.fixture(scope="module")
def coverage() -> pl.DataFrame:
    return pl.read_parquet(
        YEAR_DIR / "_coverage.parquet", columns=["district_code", "status", "reason"]
    )


@pytest.fixture(scope="module")
def exclusions() -> dict[tuple[str, str], dict]:
    raw = yaml.safe_load(EXCLUSIONS.read_text())
    return {
        (str(d), str(s)): spec
        for d, schools in raw.items()
        for s, spec in schools.items()
    }


def test_columns_and_vocabulary(status):
    assert status.columns == [
        "year",
        *KEYS,
        "zone_status",
        "zone_levels",
        "no_zone_category",
        "reason",
    ]
    assert set(status["year"]) == {YEAR}
    assert set(status["zone_status"]) <= STATUSES
    assert status.select(KEYS).is_duplicated().sum() == 0
    assert status.select(KEYS).rows() == sorted(status.select(KEYS).rows())


def test_rows_are_the_standard_districts_schools(status):
    """Active schools of the 180 standard districts, plus the schools their
    districts declare as opened since the NCES snapshot."""
    districts = pl.read_parquet(GOLD / "education/_dimensions/districts.parquet")
    standard = districts.filter(pl.col("district_type") == "standard")[
        "district_code"
    ].to_list()
    assert len(standard) == 180
    schools = pl.read_parquet(GOLD / "education/_dimensions/schools.parquet")
    expected = set(
        schools.filter(pl.col("active") & pl.col("district_code").is_in(standard))
        .select(KEYS)
        .rows()
    )
    sources = yaml.safe_load(SOURCES.read_text())["districts"]
    since = {
        (str(d), str(s))
        for d, entry in sources.items()
        for s in entry.get("schools_since_snapshot") or {}
    }
    assert since <= set(schools.select(KEYS).rows())
    assert set(status.select(KEYS).rows()) == expected | since
    assert set(status["district_code"]) <= set(standard)


def test_zoned_exactly_where_zones_exist(status, zones):
    zoned = set(status.filter(pl.col("zone_status") == "zoned").select(KEYS).rows())
    assert zoned == set(zones.select(KEYS).unique().rows())
    levels = {
        (d, s): ", ".join(lv for lv in LEVEL_ORDER if lv in set(lvs))
        for d, s, lvs in zones.group_by(KEYS).agg("zone_level").iter_rows()
    }
    got = {
        (d, s): lv
        for d, s, lv in status.filter(pl.col("zone_status") == "zoned")
        .select(*KEYS, "zone_levels")
        .iter_rows()
    }
    assert got == levels
    rest = status.filter(pl.col("zone_status") != "zoned")
    assert rest["zone_levels"].null_count() == rest.height


def test_no_zone_rows_are_the_exclusions(status, exclusions):
    no_zone = status.filter(pl.col("zone_status") == "no_zone")
    excluded = {k for k, spec in exclusions.items() if not spec.get("zoned")}
    assert set(no_zone.select(KEYS).rows()) == excluded
    assert no_zone["no_zone_category"].null_count() == 0
    # A judgment entry's category and reason are served as entered.
    for d, s, category, reason in no_zone.select(
        *KEYS, "no_zone_category", "reason"
    ).iter_rows():
        spec = exclusions[(d, s)]
        if not spec.get("rule"):
            assert (category, reason) == (spec["category"], spec["reason"]), (d, s)
        else:
            assert reason != spec["reason"], (d, s)  # never "rule-based: ..."
    others = status.filter(pl.col("zone_status") != "no_zone")
    assert others["no_zone_category"].null_count() == others.height


def test_not_yet_collected_rows_carry_their_districts_coverage_reason(status, coverage):
    waiting = status.filter(pl.col("zone_status") == "not_yet_collected").join(
        coverage.rename({"status": "district_status", "reason": "district_reason"}),
        on="district_code",
        how="left",
    )
    # A school awaiting a zone sits in a district that is short of complete.
    assert set(waiting["district_status"]) <= {"partial", "not_available"}
    assert waiting.filter(pl.col("reason") != pl.col("district_reason")).height == 0
    assert waiting["reason"].null_count() == 0


def test_reasons_are_finished_sentences_and_never_evidence(status, exclusions):
    zoned = status.filter(pl.col("zone_status") == "zoned")
    assert zoned["reason"].null_count() == zoned.height
    reasons = status.filter(pl.col("zone_status") != "zoned")["reason"].to_list()
    assert all(r and r[0].isupper() and r[-1] in ".?!" for r in reasons)
    evidence = {
        str(spec["evidence"]) for spec in exclusions.values() if spec.get("evidence")
    }
    served = set(reasons)
    assert not served & evidence
    assert not [e for e in evidence if any(e in r for r in served)]


def test_counts_add_up(status):
    by = dict(status.group_by("zone_status").len().iter_rows())
    assert sum(by.values()) == status.height
    assert set(by) == STATUSES

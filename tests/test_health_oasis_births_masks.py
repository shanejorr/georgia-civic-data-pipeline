"""The OASIS births-family masks (Shane, 2026-10-29): the payers served per
year (decisions 5c and 5a), OASIS's 20%-missing rule per row (decision 4)
and its bounded extension (2026-10-30), the race mask by the births share
(decision 3), the no-residents-aged-10-59 mask and the 0-of-0 bound.
Synthetic frames only: no bronze or gold is read."""

from __future__ import annotations

import dataclasses

import duckdb
import polars as pl
import pytest

from src.etl.health.oasis import _birth_pct as bp
from src.etl.health.oasis import _births as bh
from src.etl.health.oasis import _rate_topic as rt
from src.utils.transformers import TransformManifest

TOPIC = bp.BirthPctTopic(
    measures=(bp.PercentMeasure("x", "Births X", "Percent Births X", "x"),),
    category_col=None,
    pct_col="pct",
    count_col="n",
    payer=True,
    known_status="x status",
)
# The same topic with births as the denominator (no bound, no extension).
PLAIN = dataclasses.replace(TOPIC, known_status="")


def _manifest(tmp_path) -> TransformManifest:
    return TransformManifest(topic="t", bronze_dir=tmp_path, gold_dir=tmp_path)


def _row(demographic="all", payer="all", pct=0.5, n=10, births=20, fips="13001"):
    return {
        "year": 2015,
        "county_fips": fips,
        "tract_geoid": None,
        "demographic": demographic,
        "mother_age": "all",
        "payer": payer,
        "pct": pct,
        "n": n,
        "num_births": births,
    }


def test_payers_served_follow_the_recording_eras() -> None:
    assert bp.payers_served(2007) == ()
    assert set(bp.payers_served(2008)) == set(bp.CERTIFICATE_PAYERS)
    assert set(bp.payers_served(2013)) == {
        *bp.CERTIFICATE_PAYERS,
        "medicare",
        "peachcare",
    }
    assert set(bp.payers_served(2016)) == {*bp.CERTIFICATE_PAYERS, "peachcare"}
    assert TOPIC.rows_in(2007) < TOPIC.rows_in(2008) < TOPIC.rows_in(2013)


def test_missing_share_masks_rows_over_20_percent(tmp_path) -> None:
    gold = pl.DataFrame(
        [
            # 10 / 0.5 = 20 known of 20 births: nothing unknown, kept.
            _row(),
            # 10 / 0.5 = 20 known of 30 births: a third unknown, masked.
            _row("white", n=10, pct=0.5, births=30),
            # 16 known of 20: exactly 20% unknown, kept (above 20% only).
            _row("black", n=8, pct=0.5, births=20),
            # 0%: no denominator implied, untestable, kept.
            _row("hispanic", n=0, pct=0.0, births=5),
            # withheld (1-4 events): untestable, kept.
            _row("asian", n=2, pct=None, births=3),
            _row(rt.RACE_UNKNOWN, n=3, pct=None, births=12),
            # another county, all published.
            _row("white", n=4, pct=0.5, births=8, fips="13003"),
            _row(rt.RACE_UNKNOWN, n=1, pct=None, births=2, fips="13003"),
        ]
    )
    masked, facts = bp.mask_missing_share(gold, PLAIN, _manifest(tmp_path))
    by = {(r["county_fips"], r["demographic"]): r for r in masked.iter_rows(named=True)}
    assert by[("13001", "white")]["pct"] is None
    assert by[("13001", "white")]["n"] is None
    assert by[("13001", "white")]["num_births"] == 30
    assert by[("13001", "black")]["pct"] == 0.5
    assert by[("13001", "hispanic")]["pct"] == 0.0
    assert by[("13001", "asian")]["n"] == 2
    # race_unknown's count is all minus the groups: NULL once a group's is.
    assert by[("13001", rt.RACE_UNKNOWN)]["n"] is None
    assert by[("13003", rt.RACE_UNKNOWN)]["n"] == 1
    assert facts["rows"] == 1
    assert facts["race_unknown_counts_nulled"] == 1
    assert masked.height == gold.height


def test_missing_share_check_matches_the_mask() -> None:
    check = bp.missing_share_check(TOPIC)
    assert "* 5 > num_births" in check["query"]
    assert check["mustBe"] == 0


def test_no_residents_10_59_mask() -> None:
    frame = pl.DataFrame(
        {
            "demographic": ["all", "asian", "multiracial", rt.RACE_UNKNOWN],
            "num_births": [10, 0, 2, 1],
            "rate": [5.0, 0.0, None, None],
            bh.POP_10_59: [1000, 0, 0, None],
        }
    )
    out, masked, with_events = bh.mask_no_residents_10_59(
        frame, "num_births", ["rate"], "test"
    )
    assert out["rate"].to_list() == [5.0, None, None, None]
    assert masked == {"rate": 1}
    assert with_events == 1
    bad = frame.with_columns(pl.Series("rate", [5.0, 3.0, None, None]))
    with pytest.raises(ValueError, match="nobody aged 10-59"):
        bh.mask_no_residents_10_59(bad, "num_births", ["rate"], "test")


def test_zero_of_zero_bound(tmp_path) -> None:
    topic = bp.BirthPctTopic(
        measures=TOPIC.measures,
        category_col=None,
        pct_col="pct",
        count_col="n",
        payer=True,
        known_status="x status",
        zero_of_zero=True,
    )
    # The place has 10 known-status births (5 / 0.5), all in medicaid
    # (5 / 0.5 = 10): unknown payer's 0% rests on no known-status birth.
    gold = pl.DataFrame(
        [
            _row(pct=0.5, n=5, births=30),
            _row(payer="medicaid", pct=0.5, n=5, births=20),
            _row(payer="unknown", pct=0.0, n=0, births=10),
        ]
    )
    out, by_breakdown = bp.mask_no_known_status(gold, topic, _manifest(tmp_path))
    assert out.filter(pl.col("payer") == "unknown")["pct"].to_list() == [None]
    assert by_breakdown == {"payer": 1}


def _consistent_place(fips="13001") -> list[dict]:
    """A place whose race rows partition its births and known-status births:
    100 births, 80 of known status (8 / 0.1). white 60 births, 50 known
    (5 / 0.1); black 25 births, 25 known (2 / 0.08); hispanic 10 births, 0%
    (at most 80 - 50 - 25 - 0 - 1 = 4 known: at least 6 of 10 unknown);
    asian 4 births, withheld with 1 (at most 1 + 4 known); race_unknown 1
    birth with 0 events."""
    return [
        _row(pct=0.1, n=8, births=100, fips=fips),
        _row("white", pct=0.1, n=5, births=60, fips=fips),
        _row("black", pct=0.08, n=2, births=25, fips=fips),
        _row("hispanic", pct=0.0, n=0, births=10, fips=fips),
        _row("asian", pct=None, n=1, births=4, fips=fips),
        _row(rt.RACE_UNKNOWN, pct=None, n=0, births=1, fips=fips),
    ]


def test_bound_masks_zero_and_withheld_rows_surely_over_20_percent(tmp_path) -> None:
    gold = pl.DataFrame(_consistent_place())
    masked, facts = bp.mask_missing_share(gold, TOPIC, _manifest(tmp_path))
    by = {r["demographic"]: r for r in masked.iter_rows(named=True)}
    # white: 10 of 60 unknown (17%), tested and kept; black exact, kept.
    assert by["white"]["pct"] == 0.1 and by["white"]["n"] == 5
    assert by["black"]["n"] == 2
    # hispanic: at least 6 of 10 unknown -> percent and count NULL.
    assert by["hispanic"]["pct"] is None and by["hispanic"]["n"] is None
    assert by["hispanic"]["num_births"] == 10
    # asian: at most 5 of 4 known -> not provably over 20%, kept.
    assert by["asian"]["n"] == 1
    # race_unknown's count would rebuild hispanic's: NULL (residual rule).
    assert by[rt.RACE_UNKNOWN]["n"] is None
    assert facts["tested_rows"] == 0
    assert facts["bounded_rows"] == facts["bounded_zero_rows"] == 1
    assert facts["bounded_withheld_rows"] == 0
    assert facts["race_unknown_counts_nulled"] == 1
    # Without known-status mode nothing is bounded.
    _, plain = bp.mask_missing_share(gold, PLAIN, _manifest(tmp_path))
    assert plain["rows"] == 0


def test_bound_masks_a_withheld_row(tmp_path) -> None:
    rows = _consistent_place()
    # asian: 30 births, withheld with 1: at most 1 + 4 known, 25 unknown.
    rows[4] = _row("asian", pct=None, n=1, births=30)
    rows[0] = _row(pct=0.1, n=8, births=126)
    gold = pl.DataFrame(rows)
    masked, facts = bp.mask_missing_share(gold, TOPIC, _manifest(tmp_path))
    by = {r["demographic"]: r for r in masked.iter_rows(named=True)}
    assert by["asian"]["n"] is None and by["asian"]["num_births"] == 30
    assert facts["bounded_withheld_rows"] == 1


def test_zero_of_zero_rows_lose_their_count(tmp_path) -> None:
    rows = _consistent_place()
    # hispanic's percent already NULLed by the 0-of-0 mask: with that mask
    # its count is NULL too (all of its births are of unknown status; the
    # orchestrator's ruling of 2026-10-30), and race_unknown's with it.
    rows[3] = _row("hispanic", pct=None, n=0, births=10)
    gold = pl.DataFrame(rows)
    zero_topic = dataclasses.replace(TOPIC, zero_of_zero=True)
    masked, facts = bp.mask_missing_share(gold, zero_topic, _manifest(tmp_path))
    by = {r["demographic"]: r for r in masked.iter_rows(named=True)}
    assert by["hispanic"]["n"] is None and by["hispanic"]["num_births"] == 10
    assert by[rt.RACE_UNKNOWN]["n"] is None
    assert facts["rows"] == 0
    assert facts["zero_of_zero_rows"] == 1
    assert facts["zero_of_zero_rows_by_slice"] == {"hispanic": 1}
    assert facts["race_unknown_counts_nulled"] == 1
    # The count check pins them with the 20%-missing mask's rows.
    check = bp.count_null_check(zero_topic, facts, "FALSE")
    assert _run(masked, check["query"]) == 0
    # Without the 0-of-0 mask the row keeps its count.
    kept, plain = bp.mask_missing_share(gold, TOPIC, _manifest(tmp_path))
    assert kept.filter(pl.col("demographic") == "hispanic")["n"].to_list() == [0]
    assert plain["rows"] == plain["zero_of_zero_rows"] == 0


def _race_place(fips: str, unknown: int) -> list[dict]:
    """100 births, ``unknown`` of them race_unknown, the rest white."""
    return [
        _row(pct=0.1, n=10, births=100, fips=fips),
        _row("white", pct=0.1, n=9, births=100 - unknown, fips=fips),
        _row(rt.RACE_UNKNOWN, pct=None, n=1, births=unknown, fips=fips),
    ]


def test_race_mask_by_the_births_share(tmp_path) -> None:
    gold = pl.DataFrame(
        [
            *_race_place("13001", 21),  # 21% unknown: masked
            *_race_place("13003", 20),  # exactly 20%: kept
            # a payer row of the masked place is never touched
            _row(payer="medicaid", pct=0.1, n=5, births=50),
        ]
    )
    out, facts = bp.mask_unknown_race(gold, TOPIC, _manifest(tmp_path))
    by = {
        (r["county_fips"], r["demographic"], r["payer"]): r
        for r in out.iter_rows(named=True)
    }
    white = by[("13001", "white", "all")]
    assert white["pct"] is None and white["n"] is None
    assert white["num_births"] is None
    assert by[("13001", rt.RACE_UNKNOWN, "all")]["num_births"] == 21
    assert by[("13001", rt.RACE_UNKNOWN, "all")]["n"] == 1
    assert by[("13001", "all", "all")]["n"] == 10
    assert by[("13001", "all", "medicaid")]["num_births"] == 50
    assert by[("13003", "white", "all")]["num_births"] == 80
    assert facts["place_years"] == 1
    assert facts["cells"] == {"pct": 1, "n": 1, "num_births": 1}


def _run(frame: pl.DataFrame, query: str) -> int:
    con = duckdb.connect()
    con.register("obj", frame.to_arrow())
    return con.execute(query.replace("{object}", "obj")).fetchone()[0]


def test_race_mask_checks_both_ways(tmp_path) -> None:
    gold = pl.DataFrame([*_race_place("13001", 21), *_race_place("13003", 10)])
    out, _ = bp.mask_unknown_race(gold, TOPIC, _manifest(tmp_path))
    births_check = bp.births_null_check(TOPIC)
    mask_check = bp.race_mask_check(TOPIC)
    assert _run(out, births_check["query"]) == 0
    assert _run(out, mask_check["query"]) == 0
    # A NULL birth count where race is well recorded fails the converse.
    bad = out.with_columns(
        pl.when((pl.col("county_fips") == "13003") & (pl.col("demographic") == "white"))
        .then(None)
        .otherwise(pl.col("num_births"))
        .alias("num_births")
    )
    assert _run(bad, births_check["query"]) == 1
    # A race figure left where race is mostly unknown fails the mask check.
    assert _run(gold, mask_check["query"]) == 1


def test_count_null_check_pins_the_masks_tallies(tmp_path) -> None:
    gold = pl.DataFrame([*_consistent_place(), *_race_place("13003", 21)])
    out, race = bp.mask_unknown_race(gold, TOPIC, _manifest(tmp_path))
    out, missing = bp.mask_missing_share(out, TOPIC, _manifest(tmp_path))
    check = bp.count_null_check(TOPIC, missing, "FALSE")
    assert _run(out, check["query"]) == 0
    # One more NULL count (OASIS's published 1 of asian) fails it.
    bad = out.with_columns(
        pl.when(pl.col("demographic") == "asian")
        .then(None)
        .otherwise(pl.col("n"))
        .alias("n")
    )
    assert _run(bad, check["query"]) > 0


def test_payer_add_up_qualifies_either_wording() -> None:
    for subject in ("The seven payers", "The payers"):
        text = f"x. {subject} never overlap and add up to all. Definitions: y."
        out = bp.payer_add_up(text)
        assert f"{subject} never overlap; their counts add up to all where" in out
    with pytest.raises(ValueError, match="add-up sentence moved"):
        bp.payer_add_up("no such sentence")


def test_add_up_sentence_names_the_masks() -> None:
    missing = {"rows": 3, "county_total_rows": 1, "race_unknown_counts_nulled": 2}
    race = {"place_years": 4, "cells": {"n": 7}}
    text = bp.add_up_sentence(TOPIC, missing, race)
    assert "wherever every count is published" in text
    assert "the 20%-missing mask 3 counts" in text
    assert "the race mask 7 race-group counts" in text
    none = {"rows": 0, "county_total_rows": 0, "race_unknown_counts_nulled": 0}
    assert bp.add_up_sentence(TOPIC, none, {"place_years": 0}).endswith("counts.")


def test_partition_bounded_tests_sums_with_a_masked_part(tmp_path) -> None:
    gold = pl.DataFrame(_consistent_place())
    masked, _ = bp.mask_missing_share(gold, TOPIC, _manifest(tmp_path))
    check = bp._partition_bounded(
        TOPIC,
        "race_groups_bounded_by_all_n",
        "demographic",
        [*rt.KNOWN_RACE_GROUPS, rt.RACE_UNKNOWN],
        "n",
    )
    # hispanic and race_unknown are NULL: 8 - (5 + 2 + 1) = 0 lies in
    # [0, 10 + 1] (their births).
    assert _run(masked, check["query"]) == 0
    # A published part raised past the total fails it (the exact check skips
    # this sum: two of its parts are NULL).
    bad = masked.with_columns(
        pl.when(pl.col("demographic") == "white")
        .then(20)
        .otherwise(pl.col("n"))
        .alias("n")
    )
    assert _run(bad, check["query"]) == 1


def test_counties_bounded_where_the_race_mask_nulls_a_county() -> None:
    topic = dataclasses.replace(TOPIC, payer=False)

    def rows(fips, all_, white, unknown):
        """(count, births) of all, white and race_unknown."""
        return [
            {
                "year": 2005,
                "county_fips": fips,
                "demographic": d,
                "mother_age": "all",
                "n": n,
                "num_births": b,
            }
            for d, (n, b) in (
                ("all", all_),
                ("white", white),
                (rt.RACE_UNKNOWN, unknown),
            )
        ]

    # 13003 is race-masked: white's count and births NULL (its true white
    # births are its 8 of known race, 3 with the measure).
    frame = pl.DataFrame(
        rows("13001", (5, 10), (3, 8), (2, 2))
        + rows("13003", (4, 10), (None, None), (1, 2))
        + rows(None, (9, 20), (6, 16), (3, 4)),
        schema_overrides={"year": pl.Int32, "county_fips": pl.Utf8},
    )
    count = bp._counties_bounded(topic, "n")
    births = bp._counties_bounded(topic, "num_births")
    # white: 6 - 3 = 3 and 16 - 8 = 8, each within the masked county's 8
    # births of known race.
    assert _run(frame, count["query"]) == 0
    assert _run(frame, births["query"]) == 0
    bad = frame.with_columns(
        pl.when(pl.col("county_fips").is_null() & (pl.col("demographic") == "white"))
        .then(12)
        .otherwise(pl.col("n"))
        .alias("n")
    )
    assert _run(bad, count["query"]) == 1


def test_race_counties_bounded_check_and_listed_place_years() -> None:
    def rows(fips, white, unknown, total):
        return [
            {"year": 2005, "county_fips": fips, "demographic": d, "x": v}
            for d, v in (("all", total), ("white", white), (rt.RACE_UNKNOWN, unknown))
        ]

    frame = pl.DataFrame(
        rows("13001", 4, 1, 5) + rows("13003", None, 3, 6) + rows(None, 6, 4, 11),
        schema={
            "year": pl.Int32,
            "county_fips": pl.Utf8,
            "demographic": pl.Utf8,
            "x": pl.Int64,
        },
    )
    check = bh.race_counties_bounded_check(
        "x", name="b", description="d", num_counties=2
    )
    # Georgia 6 - published 4 = 2, within [0, 6 - 3 = 3].
    assert _run(frame, check["query"]) == 0
    bad = frame.with_columns(
        pl.when(pl.col("county_fips").is_null() & (pl.col("demographic") == "white"))
        .then(8)
        .otherwise(pl.col("x"))
        .alias("x")
    )
    assert _run(bad, check["query"]) == 1
    table = bh.masked_place_years_sql([[2005, "13003"]])
    hit = (
        f"SELECT COUNT(*) FROM {{object}} f LEFT JOIN {table} ON f.year = m.y "
        "AND f.county_fips IS NOT DISTINCT FROM m.c WHERE f.demographic = "
        "'white' AND ((f.x IS NULL) <> (m.y IS NOT NULL))"
    )
    assert _run(frame, hit) == 0
    assert _run(frame, hit.replace("13003", "13001")) == 2
    assert "WHERE FALSE" in bh.masked_place_years_sql([])


def test_prose_follows_the_masks() -> None:
    none = {"rows_by_slice": {}, "zero_of_zero_rows_by_slice": {}}
    ages = {"rows_by_slice": {"15_17": 2}, "zero_of_zero_rows_by_slice": {}}
    payers = {"rows_by_slice": {}, "zero_of_zero_rows_by_slice": {"unknown": 1}}
    assert "NULLs some" not in bp.mother_age_sentence(none)
    assert "NULLs some" in bp.mother_age_sentence(ages)
    assert "NULLs some" not in bp.mother_age_column(TOPIC, none)["description"]
    assert "NULLs some" in bp.payer_column(missing=payers)["description"]
    assert "NULLs some" not in bp.payer_column(missing=none)["description"]
    # Unknown facts: the cautious wording.
    assert "NULLs some" in bp.mother_age_column(TOPIC)["description"]


def test_race_break_prose_bridges_to_the_mask() -> None:
    f = {
        "multiracial_settled_min": 1,
        "multiracial_settled_max": 2,
        "race_unknown_share_max": 0.1,
        "race_unknown_share_max_year": 2010,
        "race_unknown_share_newest": 0.05,
        "newest_year": 2025,
        "county_unknown_flagged": 84,
        "county_unknown_first_year": 2000,
        "county_unknown_last_year": 2012,
        "county_unknown_counties": 17,
        "county_unknown_share_max": 0.78,
        "county_unknown_share_max_settled": 0.17,
    }
    text = bh.race_break_prose(f)
    assert "OASIS counts its black births as 16 in 2011" in text
    assert text.endswith(bh.RACE_MASKED_NOTE.strip())
    assert bh.RACE_MASKED_NOTE not in bh.race_break_prose(f, masked_note="")

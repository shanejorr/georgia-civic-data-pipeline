"""Decision 3 (2026-10-29) in the OASIS death topics: the race mask at 20%
unknown, its contract checks, and the YPLL topics' share measured on deaths."""

import importlib
import re

import duckdb
import polars as pl
import pytest

from src.etl.health.oasis import _rate_topic as rt
from src.etl.health.oasis import _ypll as yp
from src.etl.health.oasis.deaths_by_cause_nchs_rankable import transform as nchs
from src.utils.transformers import TransformManifest

COUNTIES = [f"13{i:03d}" for i in range(1, 160)]  # 159 counties
MASKED_COUNTY = COUNTIES[0]  # 30% unknown; every other county 5%


def _rows(count: str, rate: str, population: str) -> pl.DataFrame:
    """Georgia (the counties' sum) and 159 counties, two causes, 2020."""
    rows = []
    for county in COUNTIES:
        unknown = 30 if county == MASKED_COUNTY else 5
        for demo, n in (
            ("all", 100),
            ("white", 40),
            ("black", 60 - unknown),
            ("race_unknown", unknown),
            ("male", 50),
            ("female", 50),
        ):
            for cause in ("all", "flu"):
                rows.append((county, demo, cause, n))
    frame = pl.DataFrame(
        rows, schema=["county_fips", "demographic", "cause", count], orient="row"
    )
    state = (
        frame.group_by("demographic", "cause")
        .agg(pl.col(count).sum())
        .with_columns(pl.lit(None, dtype=pl.Utf8).alias("county_fips"))
    )
    frame = pl.concat([frame, state.select(frame.columns)])
    return frame.with_columns(
        pl.lit(2020, dtype=pl.Int32).alias("year"),
        pl.col(count).cast(pl.Float64 if count == yp.YPLL_COL else pl.Int64),
        pl.when(pl.col("demographic") == "race_unknown")
        .then(None)
        .otherwise(pl.lit(1.5))
        .alias(rate),
        pl.when(pl.col("demographic") == "race_unknown")
        .then(None)
        .otherwise(pl.lit(1000, dtype=pl.Int64))
        .alias(population),
    )


def _count(check: dict, frame: pl.DataFrame) -> int:
    con = duckdb.connect()
    con.register("g", frame.to_arrow())
    return con.sql(check["query"].replace("{object}", "g")).fetchone()[0]


def _death_gold() -> pl.DataFrame:
    gold = _rows(nchs.COUNT, nchs.CRUDE, nchs.POPULATION)
    return gold.with_columns(pl.col(nchs.CRUDE).alias(nchs.KEY_METRIC))


def _masked_death_gold() -> tuple[pl.DataFrame, dict]:
    manifest = TransformManifest("health", "oasis", "test_topic")
    return nchs.mask_race(_death_gold(), manifest)


def test_death_mask_hits_only_the_county_over_the_threshold():
    gold, facts = _masked_death_gold()
    assert facts["place_years"] == 1 and facts["place_years_by_year"] == {"2020": 1}
    county = gold.filter(pl.col("county_fips") == MASKED_COUNTY)
    known = county.filter(pl.col("demographic").is_in(rt.KNOWN_RACE_GROUPS))
    assert known[nchs.COUNT].null_count() == known.height == 4  # 2 groups x 2 causes
    assert known[nchs.POPULATION].null_count() == 0
    others = gold.filter(pl.col("county_fips") != MASKED_COUNTY)
    assert others[nchs.COUNT].null_count() == 0


def test_death_bounded_check_holds_and_catches_drift():
    check = nchs.race_counties_bounded_check()
    gold, _ = _masked_death_gold()
    assert _count(check, _death_gold()) == 0  # exact where nothing is masked
    assert _count(check, gold) == 0
    state_white = (
        pl.col("county_fips").is_null()
        & (pl.col("demographic") == "white")
        & (pl.col("cause") == "flu")
    )

    def shift(by: int) -> pl.DataFrame:
        return gold.with_columns(
            pl.when(state_white)
            .then(pl.col(nchs.COUNT) + by)
            .otherwise(pl.col(nchs.COUNT))
            .alias(nchs.COUNT)
        )

    # The masked county's known-race deaths are 70: Georgia may exceed the
    # unmasked counties by 0-70, never by more or less.
    assert _count(check, shift(-41)) == 1  # below the unmasked counties
    assert _count(check, shift(31)) == 1  # above the masked county's room
    assert _count(check, shift(30)) == 0


def test_death_exact_check_holds_and_catches_drift():
    # Summed over the seven groups, Georgia minus the unmasked counties is the
    # masked county's known-race deaths exactly (round-2 review).
    by_name = {c["name"]: c for c in nchs.quality_checks()}
    check = by_name["race_groups_masked_counties_exact"]
    gold, _ = _masked_death_gold()
    assert _count(check, _death_gold()) == 0
    assert _count(check, gold) == 0
    drifted = gold.with_columns(
        pl.when(
            pl.col("county_fips").is_null()
            & (pl.col("demographic") == "white")
            & (pl.col("cause") == "flu")
        )
        .then(pl.col(nchs.COUNT) + 1)
        .otherwise(pl.col(nchs.COUNT))
        .alias(nchs.COUNT)
    )
    assert _count(check, drifted) == 1  # within the bound, but not exact


def test_served_no_population_counts_after_the_mask():
    # A no-population race row in a masked county-year keeps no count of 0:
    # the served figure and the sentence say so (round-2 review).
    frame = pl.DataFrame(
        {
            "cause": ["all", "flu", "all", nchs.RESIDUAL],
            nchs.POPULATION: [0, 0, 0, 0],
            nchs.COUNT: [0, 0, None, 0],
        },
        schema_overrides={nchs.COUNT: pl.Int64, nchs.POPULATION: pl.Int64},
    )
    got = nchs.served_no_population(frame)
    assert got == {"no_population_rows": 2, "no_population_race_masked": 1}
    nchs.check_served_no_population({"no_population_masked": {"a": 3, "b": 3}, **got})
    with pytest.raises(ValueError, match="no-population rows"):
        nchs.check_served_no_population({"no_population_masked": {"a": 4}, **got})
    assert "unless the race mask NULLs it" in nchs.no_population_sentence(got)
    none = {**got, "no_population_race_masked": 0}
    assert nchs.no_population_sentence(none) == rt.NO_POPULATION_SENTENCE
    assert "small-cell suppression" in nchs.fitted(
        rt.SUPPRESSION_SENTENCE, nchs.SMALL_CELL
    )


DEATH_TOPICS = [
    "deaths_by_cause_nchs_rankable",
    "deaths_by_cause_georgia_rankable",
    "deaths_by_cause_detailed",
    "dementia_deaths",
    "drug_overdose_deaths",
]
YPLL_TOPICS = [
    "premature_death_ypll_nchs_rankable",
    "premature_death_ypll_georgia_rankable",
]


@pytest.mark.parametrize("topic", DEATH_TOPICS + YPLL_TOPICS)
def test_usage_fills_names_and_never_pools_one_row(topic):
    # drug_overdose_deaths served a literal {COUNT} once (an f prefix lost);
    # no topic says the pooled formula equals the rate on a single row.
    mod = importlib.import_module(f"src.etl.health.oasis.{topic}.transform")
    assert not re.search(r"\{[A-Za-z_]+\}", mod.USAGE)
    assert "on a single row" not in mod.USAGE
    assert "Never compute it for a single row" in mod.USAGE


def test_death_mask_checks_both_ways():
    gold, _ = _masked_death_gold()
    checks = nchs.quality_checks()
    by_name = {c["name"]: c for c in checks}
    for name in (
        "race_groups_masked_where_race_mostly_unknown",
        "counts_null_only_where_race_mostly_unknown",
        "counties_add_to_georgia",
    ):
        assert _count(by_name[name], gold) == 0, name
    hit = by_name["race_groups_masked_where_race_mostly_unknown"]
    assert _count(hit, _death_gold()) == 4  # the unmasked frame: 2 groups x 2 causes
    stray = gold.with_columns(
        pl.when(
            (pl.col("county_fips") == COUNTIES[1]) & (pl.col("demographic") == "white")
        )
        .then(None)
        .otherwise(pl.col(nchs.COUNT))
        .alias(nchs.COUNT)
    )
    assert _count(by_name["counts_null_only_where_race_mostly_unknown"], stray) == 2


@pytest.mark.parametrize(
    "topic",
    [
        "deaths_by_cause_nchs_rankable",
        "deaths_by_cause_georgia_rankable",
        "deaths_by_cause_detailed",
        "dementia_deaths",
        "drug_overdose_deaths",
    ],
)
def test_race_sentence_carries_the_mask_exception(topic):
    # The helper's race sentence says the race groups add up to all; each
    # death topic rewords that clause, and stops if the helper's wording moves.
    mod = importlib.import_module(f"src.etl.health.oasis.{topic}.transform")
    old, new = mod.RACE_ADD_UP
    assert rt.RACE_SENTENCE.count(old) == 1
    assert "race mask" in new and "race mask" in mod.COUNTIES_SENTENCE
    assert "Counties add up to Georgia." not in mod.COUNTIES_SENTENCE


def test_cut_guard_refuses_a_missing_needle():
    with pytest.raises(ValueError, match="outside Data Talk's cut"):
        nchs.check_limitations_cut("Too short. " * 3)


# -----------------------------------------------------------------------------
# YPLL: measured on deaths, masked on years lost
# -----------------------------------------------------------------------------


def test_death_unknown_shares():
    frame = pl.DataFrame(
        {
            yp.GEO: ["Georgia"] * 9 + ["Appling"] * 9,
            "cause": ["all"] * 18,
            "demographic": ["all", *rt.KNOWN_RACE_GROUPS, "male"] * 2,
            yp.DEATHS_CHECK_COL: [100, 10, 10, 10, 10, 10, 10, 30, 50]
            + [0, 0, 0, 0, 0, 0, 0, 0, 0],
        }
    )
    shares = yp.death_unknown_shares(frame, "test")
    got = {r[yp.GEO]: r for r in shares.iter_rows(named=True)}
    assert got["Georgia"]["deaths_race_unknown"] == 10
    assert got["Georgia"][yp.SHARE_COL] == pytest.approx(0.10)
    assert got["Appling"][yp.SHARE_COL] is None  # no deaths: never masked
    with pytest.raises(ValueError, match="incomplete"):
        yp.death_unknown_shares(frame.filter(pl.col("demographic") != "white"), "x")


def test_ypll_mask_and_checks():
    gold = _rows(yp.YPLL_COL, yp.YPLL_RATE_COL, yp.POPULATION_UNDER_75_COL)
    # The share comes from deaths, not years lost: mask the county whose
    # deaths say so even though its years lost are only 5% unknown.
    shares = pl.DataFrame(
        {
            "year": [2020] * 160,
            "county_fips": [None, *COUNTIES],
            "unknown_share": [0.05, 0.25, *[0.05] * 158],
        },
        schema_overrides={"year": pl.Int32, "county_fips": pl.Utf8},
    )
    manifest = TransformManifest("health", "oasis", "test_topic")
    masked, facts = yp.mask_unknown_race(gold, shares, manifest)
    assert facts["masked"] == [[2020, MASKED_COUNTY]]
    assert manifest.notes[rt.UNKNOWN_RACE_NOTE] == {"2020": 1}
    hit, nulls = yp.race_mask_checks(facts["masked"])
    assert _count(hit, gold) == 4 and _count(hit, masked) == 0
    assert _count(nulls, masked) == 0
    assert _count(yp.race_mask_checks([])[1], masked) == 4
    bounded = yp.race_counties_bounded_check()
    assert _count(bounded, gold) == 0 and _count(bounded, masked) == 0
    exact = yp.race_counties_exact_check()
    assert _count(exact, gold) == 0 and _count(exact, masked) == 0
    drifted = masked.with_columns(
        pl.when(pl.col("county_fips").is_null() & (pl.col("demographic") == "black"))
        .then(pl.col(yp.YPLL_COL) + 0.5)
        .otherwise(pl.col(yp.YPLL_COL))
        .alias(yp.YPLL_COL)
    )
    assert _count(exact, drifted) == 2  # two causes, each half a year off

    def race_sum(skip_null: bool) -> dict:
        return yp._sum_check(
            "race_groups_add_to_all",
            "test",
            group="year, county_fips, cause",
            total="demographic = 'all'",
            parts=yp._in(["white", "black", rt.RACE_UNKNOWN]),
            col=yp.YPLL_COL,
            skip_null=skip_null,
        )

    assert _count(race_sum(False), masked) == 2  # the masked county, two causes
    assert _count(race_sum(True), masked) == 0
    assert _count(race_sum(True), gold) == 0


def test_ypll_mask_refuses_georgia():
    gold = _rows(yp.YPLL_COL, yp.YPLL_RATE_COL, yp.POPULATION_UNDER_75_COL)
    shares = pl.DataFrame(
        {"year": [2020], "county_fips": [None], "unknown_share": [0.5]},
        schema_overrides={"year": pl.Int32, "county_fips": pl.Utf8},
    )
    with pytest.raises(ValueError, match="Georgia"):
        yp.mask_unknown_race(gold, shares, TransformManifest("h", "o", "t"))


def test_ypll_prose_carries_the_mask():
    facts = {
        "place_years": 52,
        "counties": 10,
        "place_years_by_year": {"2000": 7, "2001": 9, "2006": 8, "2013": 1},
    }
    assert yp.race_mask_lead(facts) == (
        "Race groups are NULL in 52 county-years (2000-2001, 2006 and 2013) with "
        "over 20% unknown race"
    )
    assert "measured" not in yp.race_mask_lead(facts)
    assert yp.race_mask_lead(facts, or_ethnicity=True).endswith(
        "over 20% unknown race or ethnicity"
    )
    served = {"no_population_rows": 5, "no_population_race_masked": 2}
    assert "unless the race mask NULLs them" in yp.no_population_sentence(served)
    yp.check_served_no_population({"no_population_masked": 7, **served})
    with pytest.raises(ValueError, match="no-population rows"):
        yp.check_served_no_population({"no_population_masked": 8, **served})
    assert "small-cell suppression" in yp.WITHHELD_SENTENCE
    assert "deaths (race_unknown / all, all causes" in yp.race_mask_sentence(facts)
    assert "population under 75 are kept" in yp.race_mask_null_meaning(facts)
    assert "race mask" in yp.COUNTIES_SENTENCE

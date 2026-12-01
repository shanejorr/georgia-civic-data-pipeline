"""``_tract_maps`` complementary suppression (Shane's decision of 2026-10-29,
extended 2026-10-30; the pick is a hash, not a tract's deaths)."""

import hashlib

import polars as pl
import pytest

from src.etl.health.oasis import _tract_maps as tm
from src.utils.transformers import TransformManifest


def _measure(values: dict[str, float | None]) -> pl.DataFrame:
    return pl.DataFrame(
        {
            "year": [2025] * len(values),
            "tract_geoid": list(values),
            "value": list(values.values()),
        },
        schema={"year": pl.Int32, "tract_geoid": pl.Utf8, "value": pl.Float64},
    ).with_columns(suppressed=pl.col("value").is_null())


@pytest.fixture
def dim(tmp_path):
    tracts = [
        "13001000100",
        "13001000200",
        "13001000300",
        "13001000400",
        "13003000100",
        "13003000200",
        "13003000300",
        "13005000100",
        "13005000200",
    ]
    path = tmp_path / "tracts.parquet"
    pl.DataFrame(
        {"tract_geoid": tracts, "county_fips": [t[:5] for t in tracts]}
    ).write_parquet(path)
    return path


# The true deaths and YPLL behind each '0-4' cell (for the county totals).
HIDDEN = {"13001000100": (3, 20.0), "13003000100": (0, 0.0)}


def _cells() -> tuple[pl.DataFrame, pl.DataFrame]:
    deaths = _measure(
        {
            # 13001: one '0-4' tract; two tracts have 20+ deaths, so the
            # smaller hash of those two wins and the 10-death tract never can.
            "13001000100": None,
            "13001000200": 10,
            "13001000300": 25,
            "13001000400": 30,
            # 13003: no tract has 20+ deaths: the fallback, 9+ (7 is too few).
            "13003000100": None,
            "13003000200": 7,
            "13003000300": 12,
            # 13005: none hidden.
            "13005000100": 7,
            "13005000200": 9,
        }
    )
    ypll = _measure(
        {
            "13001000100": None,
            "13001000200": 50,
            "13001000300": 40,
            "13001000400": 300,
            "13003000100": None,
            "13003000200": 3.5,
            "13003000300": 400,
            "13005000100": 70,
            "13005000200": 90,
        }
    )
    return deaths, ypll


def test_pick_hash_is_sha256_of_year_and_geoid():
    want = hashlib.sha256(b"2025:13001000300").hexdigest()
    assert tm.pick_hash(2025, "13001000300") == want


def test_secondary_picks_smallest_hash_of_twenty_or_more(dim):
    deaths, ypll = _cells()
    secondary, stats = tm.secondary_suppression(deaths, ypll, dim)
    twenty = min(["13001000300", "13001000400"], key=lambda g: tm.pick_hash(2025, g))
    assert secondary["tract_geoid"].to_list() == [twenty, "13003000300"]
    assert stats["county_windows_with_0_4_tract"] == 2
    assert stats["county_windows_one_0_4_tract"] == 2
    assert stats["fallback_county_windows"] == [[2025, "13003"]]
    assert stats["county_windows_without_a_9_plus_tract"] == 0

    gold = deaths.select("year", "tract_geoid", pl.col("value").alias("num_deaths"))
    manifest = TransformManifest(topic="t", bronze_dir=".", gold_dir=".")
    out = tm.apply_secondary(gold, secondary, ["num_deaths"], manifest)
    assert out.filter(pl.col("tract_geoid") == twenty)["num_deaths"].item() is None
    assert out.height == gold.height and out.columns == gold.columns
    assert sum(e["count"] for e in manifest.masked_values) == 2


def test_pick_ignores_deaths(dim):
    """Swapping the two 20+ tracts' deaths never changes the pick."""
    deaths, ypll = _cells()
    swapped = deaths.with_columns(
        pl.when(pl.col("tract_geoid") == "13001000300")
        .then(30.0)
        .when(pl.col("tract_geoid") == "13001000400")
        .then(25.0)
        .otherwise(pl.col("value"))
        .alias("value")
    )
    a, _ = tm.secondary_suppression(deaths, ypll, dim)
    b, _ = tm.secondary_suppression(swapped, ypll, dim)
    assert a["tract_geoid"].to_list() == b["tract_geoid"].to_list()


def test_two_0_4_tracts_get_a_complementary_tract(dim):
    deaths = _measure(
        {
            "13003000100": None,
            "13003000200": None,
            "13003000300": 12,
        }
    )
    ypll = _measure({"13003000100": None, "13003000200": 1.5, "13003000300": 80})
    secondary, stats = tm.secondary_suppression(deaths, ypll, dim)
    assert secondary["tract_geoid"].to_list() == ["13003000300"]
    assert stats["county_windows_two_or_more_0_4_tracts"] == 1


def test_no_published_tract_of_nine_deaths_stops(dim):
    deaths = _measure({"13005000100": None, "13005000200": 8})
    ypll = _measure({"13005000100": None, "13005000200": 90})
    with pytest.raises(tm.TractMapsError, match="9\\+ deaths"):
        tm.secondary_suppression(deaths, ypll, dim)


def _totals(deaths: pl.DataFrame, ypll: pl.DataFrame) -> pl.DataFrame:
    """OASIS's county totals: every tract's true deaths and YPLL summed."""
    hidden = pl.DataFrame(
        {
            "tract_geoid": list(HIDDEN),
            "d": [float(v[0]) for v in HIDDEN.values()],
            "y": [v[1] for v in HIDDEN.values()],
        }
    )
    true = (
        deaths.select("year", "tract_geoid", pl.col("value").alias("d0"))
        .join(ypll.select("tract_geoid", pl.col("value").alias("y0")), on="tract_geoid")
        .join(hidden, on="tract_geoid", how="left")
        .with_columns(
            county_fips=pl.col("tract_geoid").str.slice(0, 5),
            d=pl.coalesce("d0", "d"),
            y=pl.coalesce("y0", "y"),
        )
    )
    return true.group_by("year", "county_fips").agg(
        county_deaths=pl.col("d").sum(), county_ypll=pl.col("y").sum()
    )


def test_check_county_residuals(dim):
    deaths, ypll = _cells()
    secondary, _ = tm.secondary_suppression(deaths, ypll, dim)
    ok = _totals(deaths, ypll)
    got = tm.check_county_residuals(deaths, ypll, secondary, ok)
    assert got["county_windows_with_hidden_tracts"] == 2
    assert got["county_windows_no_hidden_tract_residual_0"] == 1
    # 13003's fallback tract (12 deaths) and its 0-death '0-4' tract.
    assert got["min_hidden_deaths_residual"] == 12

    # A county with no hidden tract whose total is not its tracts' sum.
    off = ok.with_columns(
        pl.when(pl.col("county_fips") == "13005")
        .then(pl.col("county_deaths") + 1)
        .otherwise(pl.col("county_deaths"))
        .alias("county_deaths")
    )
    with pytest.raises(tm.TractMapsError, match="no tract is hidden"):
        tm.check_county_residuals(deaths, ypll, secondary, off)
    # Without its complementary tract, 13003's residual (0) gives its '0-4'
    # tract away.
    first = secondary.filter(pl.col("county_fips") == "13001")
    with pytest.raises(tm.TractMapsError, match="does not hold"):
        tm.check_county_residuals(deaths, ypll, first, ok)
    # A county the tracts have and the totals lack.
    with pytest.raises(tm.TractMapsError, match="windows differ"):
        tm.check_county_residuals(
            deaths, ypll, secondary, ok.filter(pl.col("county_fips") != "13005")
        )


def test_county_window_totals(tmp_path):
    for name, col in (("deaths", "num_deaths"), ("ypll", "num_ypll_75")):
        for year in range(2001, 2026):
            part = tmp_path / name / f"year={year}"
            part.mkdir(parents=True)
            pl.DataFrame(
                {
                    "county_fips": ["13001", "13001", "13003"],
                    "cause": ["all", "other", "all"],
                    "demographic": ["all", "all", "all"],
                    col: [1.0, 100.0, 2.0],
                }
            ).write_parquet(part / "counties.parquet")
    got = tm.county_window_totals(tmp_path / "deaths", tmp_path / "ypll")
    assert got.height == 10
    row = got.filter((pl.col("year") == 2025) & (pl.col("county_fips") == "13003"))
    assert row.select("county_deaths", "county_ypll").row(0) == (10.0, 10.0)
    (tmp_path / "ypll" / "year=2003" / "counties.parquet").unlink()
    with pytest.raises(tm.TractMapsError, match="incomplete"):
        tm.county_window_totals(tmp_path / "deaths", tmp_path / "ypll")


def test_lone_tract_alone_in_its_county_stops(tmp_path):
    path = tmp_path / "tracts.parquet"
    pl.DataFrame(
        {"tract_geoid": ["13007000100"], "county_fips": ["13007"]}
    ).write_parquet(path)
    cells = _measure({"13007000100": None})
    with pytest.raises(tm.TractMapsError):
        tm.secondary_suppression(cells, cells, path)

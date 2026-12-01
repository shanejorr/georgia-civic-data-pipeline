"""Independent-review checks on the real school-zone gold (local only).

CI has no gold, so every test here skips cleanly without it. No network,
read-only. Checks that document a defect found in review, and fail on the
current gold, are marked ``xfail`` with the defect: fixing the defect makes
them pass (``strict=False``, so the suite stays green either way; remove the
marker once fixed).

- The display copy (the default map export) still contains every zone's own
  school point (test A at display resolution).
- No undocumented same-grade overlap between two schools holds 25 or more
  2020 residents (the validator's overlap check is area-only).
- Coverage reasons (served as lookup reasons) are complete sentences, not cut
  off mid-word by the registry seeder.
- No populated 2020 block interior point sits in a small enclosed hole of a
  zoned level that no zone of the level covers (vendor sliver holes).
- The shapefile export keeps the full currency evidence (``boundary_vintage``).
"""

from __future__ import annotations

import io
import re
import zipfile
from pathlib import Path

import numpy as np
import polars as pl
import pytest
import shapely
import yaml

from src.utils.geo.crs import to_equal_area
from src.utils.geo.export import (
    DBF_MAX_TEXT,
    dbf_text,
    read_shapefile_zip,
    shapefile_zip_bytes,
)
from src.utils.geo.geoparquet import read_geoparquet

GOLD = Path("data/gold")
YEAR_DIR = GOLD / "education/school_attendance_zones/year=2027"
BLOCKS = GOLD / "education/_geometries/census_blocks_2020.parquet"
SCHOOLS = GOLD / "education/_dimensions/schools.parquet"
REG_DIR = Path("src/etl/education/school_zones/school_attendance_zones")

pytestmark = [
    pytest.mark.data,
    pytest.mark.skipif(
        not (YEAR_DIR / "zones.parquet").exists() or not BLOCKS.exists(),
        reason="no local zones gold",
    ),
]

GRADES = ("pk", "k", *(f"{i:02d}" for i in range(1, 13)))
OVERLAP_MAX_RESIDENTS = 25
HOLE_MAX_M2 = 10_000.0


def _grades(lo: str, hi: str) -> set[str]:
    return set(GRADES[GRADES.index(lo) : GRADES.index(hi) + 1])


@pytest.fixture(scope="module")
def zones():
    return read_geoparquet(YEAR_DIR / "zones.parquet")


@pytest.fixture(scope="module")
def blocks():
    b = pl.read_parquet(BLOCKS, columns=["population", "intpt_lon", "intpt_lat"])
    b = b.filter(pl.col("population") > 0)
    pts = shapely.points(b["intpt_lon"].to_numpy(), b["intpt_lat"].to_numpy())
    return pts, b["population"].to_numpy(), shapely.STRtree(pts)


def test_display_copy_contains_every_schools_own_point(zones):
    """Test A on the display copy: the simplified default export must not
    move a school's own building out of its zone."""
    df, _ = zones
    disp_df, disp_g = read_geoparquet(YEAR_DIR / "_zones_display.parquet")
    exceptions = set(
        yaml.safe_load((REG_DIR / "school_exceptions.yaml").read_text()) or {}
    )
    schools = pl.read_parquet(
        SCHOOLS, columns=["district_code", "school_code", "latitude", "longitude"]
    )
    rows = disp_df.with_row_index("_i").join(
        schools, on=["district_code", "school_code"], how="left"
    )
    failures = []
    for r in rows.iter_rows(named=True):
        key = f"{r['district_code']}|{r['school_code']}|{r['zone_level']}"
        band = f"{key}|{r['grade_low']}-{r['grade_high']}"
        if key in exceptions or band in exceptions or r["latitude"] is None:
            continue
        pt = shapely.Point(r["longitude"], r["latitude"])
        if not shapely.intersects(disp_g[r["_i"]], pt):
            failures.append(key)
    assert not failures, (
        f"{len(failures)} display zones miss their school: {failures[:10]}"
    )


@pytest.fixture(scope="module")
def blocks_ea():
    bdf, bgeoms = read_geoparquet(BLOCKS)
    ea = to_equal_area(bgeoms)
    return bdf["population"].to_numpy(), ea, shapely.STRtree(ea)


def test_no_undocumented_populated_same_grade_overlaps(zones, blocks_ea):
    """As the validator counts them: block population apportioned by the share
    of each block's area the overlap covers."""
    df, geoms = zones
    bpop, bea, btree = blocks_ea
    zea = to_equal_area(geoms)
    bad = ~shapely.is_valid(zea)
    zea[bad] = shapely.make_valid(zea[bad])

    def _area_weighted_residents(inter) -> float:
        hits = btree.query(inter, predicate="intersects")
        if not len(hits):
            return 0.0
        area = shapely.area(bea[hits])
        cov = shapely.area(shapely.intersection(bea[hits], inter))
        return float((bpop[hits] * np.where(area > 0, cov / area, 0.0)).sum())

    sources = yaml.safe_load((REG_DIR / "sources.yaml").read_text())
    allowed = {
        (code, e.get("level"), frozenset(e["schools"]))
        for code, d in (sources.get("districts") or sources).items()
        if isinstance(d, dict)
        for e in d.get("overlap_exceptions") or []
    }
    found = []
    for (code, level), sub in df.with_row_index("_i").group_by(
        ["district_code", "zone_level"]
    ):
        idx = sub["_i"].to_numpy()
        if len(idx) < 2:
            continue
        t = shapely.STRtree(geoms[idx])
        for a, b in zip(*t.query(geoms[idx], predicate="intersects"), strict=True):
            if a >= b:
                continue
            ia, ib = int(idx[a]), int(idx[b])
            sa, sb = df["school_code"][ia], df["school_code"][ib]
            if sa == sb or (code, level, frozenset({sa, sb})) in allowed:
                continue
            if not _grades(df["grade_low"][ia], df["grade_high"][ia]) & _grades(
                df["grade_low"][ib], df["grade_high"][ib]
            ):
                continue
            inter = shapely.intersection(zea[ia], zea[ib])
            if inter.is_empty:
                continue
            residents = _area_weighted_residents(inter)
            if residents >= OVERLAP_MAX_RESIDENTS:
                found.append((code, level, sa, sb, residents))
    assert not found, f"undocumented populated overlaps: {sorted(found)}"


def test_coverage_reasons_are_complete_sentences():
    cov = pl.read_parquet(
        YEAR_DIR / "_coverage.parquet", columns=["district_code", "reason"]
    )
    cut = []
    for code, reason in cov.iter_rows():
        if not reason:
            continue
        text = reason.rstrip()
        # Truncation leaves an ellipsis, a dangling ";" or ",", an unclosed
        # parenthesis, or a bare abbreviation or initial ("vs St.", "Jack P.").
        if (
            text.endswith(("…", "...", ";", ","))
            or text.count("(") > text.count(")")
            or re.search(r"(?:\bSt|\b[A-Z][a-z]+ [A-Z])\.$", text)
        ):
            cut.append((code, text[-40:]))
    assert not cut, f"{len(cut)} coverage reasons look truncated: {cut}"


@pytest.mark.xfail(
    strict=False,
    reason="Review finding F-12: vendor sliver holes over populated block points "
    "(Cobb, Richmond, Bibb) count as uncovered residents",
)
def test_no_populated_block_point_in_small_uncovered_hole(zones, blocks):
    """A small gap piece (district outline minus every zone of a level, under
    ``HOLE_MAX_M2``) is almost always a vendor sliver between zones, yet a
    block interior point inside it counts all the block's residents as
    uncovered and a lookup there answers ``gap``."""
    df, geoms = zones
    pts, pop, tree = blocks
    outlines, outline_geoms = read_geoparquet(
        GOLD / "education/_geometries/school_district_boundaries.parquet"
    )
    unified = {
        code: g
        for code, kind, g in zip(
            outlines["district_code"].to_list(),
            outlines["boundary_type"].to_list(),
            outline_geoms,
            strict=True,
        )
        if kind == "unified"
    }
    found = []
    for (code, level), sub in df.with_row_index("_i").group_by(
        ["district_code", "zone_level"]
    ):
        if code not in unified:
            continue
        gap = shapely.difference(
            unified[code], shapely.union_all(geoms[sub["_i"].to_numpy()])
        )
        for piece in shapely.get_parts(gap):
            if shapely.area(to_equal_area(piece)) > HOLE_MAX_M2:
                continue
            for h in tree.query(piece, predicate="contains"):
                found.append(
                    (
                        code,
                        level,
                        round(float(pts[h].y), 5),
                        round(float(pts[h].x), 5),
                        int(pop[h]),
                    )
                )
    assert not found, f"populated points in small uncovered gaps: {sorted(found)}"


def test_shapefile_keeps_the_currency_evidence(zones):
    """Review finding F-13 / SZ-24: boundary_vintage (the currency evidence) can
    exceed the dBASE text limit. The shapefile cuts such a value by bytes at a
    character boundary and marks it ("..."; /schema and the zip's README.txt
    say so), and every stale_known_changes zone carries a short currency_note
    that fits whole."""
    df, geoms = zones
    assert "currency_note" in df.columns, "rebuild the zones: no currency_note"
    stale = df.filter(pl.col("currency_status") == "stale_known_changes")
    assert stale["currency_note"].null_count() == 0, "stale zone without a note"
    assert (df["currency_note"].drop_nulls().str.len_bytes() <= DBF_MAX_TEXT).all(), (
        "a currency_note longer than a shapefile field"
    )
    # Round trip: the long vintages (and every stale zone) through the writer.
    pick = (pl.col("boundary_vintage").str.len_bytes() > DBF_MAX_TEXT) | (
        pl.col("currency_status") == "stale_known_changes"
    )
    sub = df.with_row_index("_i").filter(pick)
    idx = sub["_i"].to_numpy()
    sub = sub.drop("_i")
    data = shapefile_zip_bytes(sub, geoms[idx], layer_prefix="z", layer_by=None)
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        assert "README.txt" in zf.namelist()
    ((attrs, _),) = read_shapefile_zip(data).values()
    key = ["district_code", "school_code", "zone_level", "grade_low"]
    back = {tuple(r[k] for k in key): r for r in attrs.iter_rows(named=True)}
    for r in sub.iter_rows(named=True):
        got = back[tuple(r[k] for k in key)]
        assert got["boundary_vintage"] == dbf_text(r["boundary_vintage"])
        assert (got["currency_note"] or None) == r["currency_note"]


def test_residents_with_two_schools_at_a_grade_stay_bounded(zones):
    """Guard: overlaps are the only way a point gets two schools at one grade;
    this pins the count of people so affected (documented or not) so a rebuild
    that doubles it is noticed. Measured at review: 6,129 residents."""
    df, geoms = zones
    b = pl.read_parquet(BLOCKS, columns=["population", "intpt_lon", "intpt_lat"])
    b = b.filter(pl.col("population") > 0)
    pts = shapely.points(b["intpt_lon"].to_numpy(), b["intpt_lat"].to_numpy())
    pop = b["population"].to_numpy()
    tree = shapely.STRtree(geoms)
    pi, zi = tree.query(pts, predicate="intersects")
    pairs = pl.DataFrame(
        {
            "p": pi,
            "level": df["zone_level"].to_numpy()[zi],
            "school": df["school_code"].to_numpy()[zi],
            "district": df["district_code"].to_numpy()[zi],
            "lo": df["grade_low"].to_numpy()[zi],
            "hi": df["grade_high"].to_numpy()[zi],
        }
    )
    gi = {g: i for i, g in enumerate(GRADES)}
    exploded = (
        pairs.with_columns(
            pl.int_ranges(
                pl.col("lo").replace_strict(gi, return_dtype=pl.Int32),
                pl.col("hi").replace_strict(gi, return_dtype=pl.Int32) + 1,
            ).alias("g")
        )
        .explode("g")
        .unique(["p", "g", "school", "district"])
    )
    multi = exploded.group_by("p", "g").len().filter(pl.col("len") > 1)
    affected = int(pop[np.unique(multi["p"].to_numpy())].sum())
    assert affected < 12_000, f"{affected:,} residents have two schools at a grade"


def test_complete_districts_cover_their_populated_block_points(zones, blocks):
    df, geoms = zones
    pts, pop, tree = blocks
    cov = pl.read_parquet(
        YEAR_DIR / "_coverage.parquet", columns=["district_code", "status", "reason"]
    )
    complete = set(
        cov.filter((pl.col("status") == "complete") & pl.col("reason").is_null())[
            "district_code"
        ]
    )
    outlines, outline_geoms = read_geoparquet(
        GOLD / "education/_geometries/school_district_boundaries.parquet"
    )
    found = []
    for code, kind, outline in zip(
        outlines["district_code"].to_list(),
        outlines["boundary_type"].to_list(),
        outline_geoms,
        strict=True,
    ):
        if kind != "unified" or code not in complete:
            continue
        inside = tree.query(outline, predicate="contains")
        rows = df.with_row_index("_i").filter(pl.col("district_code") == code)
        for (level,), sub in rows.group_by("zone_level"):
            union = shapely.union_all(geoms[sub["_i"].to_numpy()])
            missed = inside[~shapely.intersects(union, pts[inside])]
            residents = int(pop[missed].sum())
            if residents >= 25:
                found.append((code, level, residents))
    assert not found, f"'complete' districts with uncovered residents: {sorted(found)}"

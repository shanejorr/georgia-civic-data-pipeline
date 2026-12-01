"""Tests for the single-school charter district-row copy (gosa D-9 helper)."""

from pathlib import Path

import duckdb
import polars as pl
import pytest

from src.etl.education.gosa._charter_district_rows import (
    DERIVED_REASON,
    add_single_school_charter_district_rows,
    charter_district_quality_check,
)
from src.utils.transformers import TransformManifest

SCHEMA = {
    "year": pl.Int32,
    "district_code": pl.Utf8,
    "school_code": pl.Utf8,
    "demographic": pl.Utf8,
    "num_students": pl.Int64,
    "rate": pl.Float64,
    "detail_level": pl.Utf8,
}


def _frame(rows: list[tuple]) -> pl.DataFrame:
    return pl.DataFrame(rows, schema=SCHEMA, orient="row")


def _dim(pairs: list[tuple[str, str]]) -> pl.DataFrame:
    return pl.DataFrame(pairs, schema=["district_code", "school_code"], orient="row")


DIM = _dim(
    [
        ("7820620", "0620"),  # single-school state charter
        ("7830648", "0648"),  # single-school commission charter
        ("7830999", "0101"),  # charter with two schools in the dimension
        ("7830999", "0102"),
        ("7991895", "1895"),  # 7-digit state-school code, not a charter
        ("799", "1893"),  # state schools: several schools
        ("891", "0100"),
        ("601", "0101"),
    ]
)


@pytest.fixture
def manifest(tmp_path: Path) -> TransformManifest:
    return TransformManifest(topic="t", bronze_dir=tmp_path, gold_dir=tmp_path)


def test_single_school_charter_rows_copied(manifest: TransformManifest) -> None:
    df = _frame(
        [
            (2025, "7820620", "0620", "all", 100, 0.5, "school"),
            (2025, "7820620", "0620", "male", 40, None, "school"),
            (2025, None, None, "all", 999, 0.4, "state"),
        ]
    )
    out = add_single_school_charter_district_rows(
        df, schools_dim=DIM, manifest=manifest
    )
    assert out.height == 5
    assert out.head(3).equals(df)  # existing rows untouched and in order
    copies = out.tail(2)
    assert copies["detail_level"].to_list() == ["district", "district"]
    assert copies["school_code"].null_count() == 2
    assert copies["district_code"].to_list() == ["7820620", "7820620"]
    assert copies["demographic"].to_list() == ["all", "male"]
    assert copies["num_students"].to_list() == [100, 40]
    assert copies["rate"].to_list() == [0.5, None]
    assert out.schema == df.schema
    assert manifest.derived_events == [
        {"year": 2025, "count": 2, "reason": DERIVED_REASON, "codes": ["7820620"]}
    ]


def test_existing_district_row_untouched(manifest: TransformManifest) -> None:
    # A code-year with ANY district row is left alone: no overwrite, no
    # duplicate, no partial fill of the demographic it lacks.
    df = _frame(
        [
            (2025, "7820620", "0620", "all", 100, 0.5, "school"),
            (2025, "7820620", "0620", "male", 40, 0.3, "school"),
            (2025, "7820620", None, "all", 101, 0.6, "district"),
        ]
    )
    out = add_single_school_charter_district_rows(
        df, schools_dim=DIM, manifest=manifest
    )
    assert out.equals(df)
    assert manifest.derived_events == []


def test_multi_school_charter_skipped(manifest: TransformManifest) -> None:
    df = _frame(
        [
            # two schools in the dimension, one in the year's rows
            (2025, "7830999", "0101", "all", 10, 0.1, "school"),
            # one school in the dimension, two in the year's rows
            (2025, "7830648", "0648", "all", 20, 0.2, "school"),
            (2025, "7830648", "0649", "all", 21, 0.2, "school"),
        ]
    )
    out = add_single_school_charter_district_rows(
        df, schools_dim=DIM, manifest=manifest
    )
    assert out.equals(df)
    assert manifest.derived_events == []


def test_school_other_than_dimension_school_skipped() -> None:
    df = _frame([(2025, "7830648", "0700", "all", 20, 0.2, "school")])
    out = add_single_school_charter_district_rows(df, schools_dim=DIM)
    assert out.equals(df)


def test_non_charter_codes_skipped(manifest: TransformManifest) -> None:
    df = _frame(
        [
            (2025, "799", "1893", "all", 50, 0.1, "school"),
            (2025, "891", "0100", "all", 60, 0.1, "school"),
            (2025, "601", "0101", "all", 70, 0.1, "school"),
            (2025, "7991895", "1895", "all", 80, 0.1, "school"),
        ]
    )
    dim = DIM.vstack(_dim([("799", "1894")]))
    out = add_single_school_charter_district_rows(
        df, schools_dim=dim, manifest=manifest
    )
    assert out.equals(df)
    assert manifest.derived_events == []


def test_pre_2018_skipped(manifest: TransformManifest) -> None:
    df = _frame(
        [
            (2017, "7820620", "0620", "all", 100, 0.5, "school"),
            (2018, "7820620", "0620", "all", 110, 0.5, "school"),
        ]
    )
    out = add_single_school_charter_district_rows(
        df, schools_dim=DIM, manifest=manifest
    )
    assert out.height == 3
    assert out.tail(1)["year"].to_list() == [2018]
    assert out.tail(1)["detail_level"].to_list() == ["district"]
    assert [e["year"] for e in manifest.derived_events] == [2018]


def test_missing_column_raises() -> None:
    with pytest.raises(ValueError, match="detail_level"):
        add_single_school_charter_district_rows(
            _frame([]).drop("detail_level"), schools_dim=DIM
        )


def _run_check(df: pl.DataFrame, **kwargs) -> int:
    check = charter_district_quality_check(
        keys=["demographic"],
        metrics=["num_students", "rate"],
        float_metrics=["rate"],
        description="test",
        **kwargs,
    )
    con = duckdb.connect()
    con.register("obj", df.drop("detail_level").to_arrow())
    return con.execute(check["query"].replace("{object}", "obj")).fetchone()[0]


def test_quality_check_passes_on_copies_and_flags_mismatch() -> None:
    df = _frame(
        [
            (2025, "7820620", "0620", "all", 100, 0.5, "school"),
            (2025, "7820620", "0620", "male", 40, None, "school"),
        ]
    )
    out = add_single_school_charter_district_rows(df, schools_dim=DIM)
    assert _run_check(out) == 0
    # A district value that differs, and a school row with no district twin.
    bad = out.with_columns(
        pl.when(pl.col("school_code").is_null() & (pl.col("demographic") == "all"))
        .then(pl.lit(101, dtype=pl.Int64))
        .otherwise(pl.col("num_students"))
        .alias("num_students")
    )
    assert _run_check(bad) == 1
    extra = out.vstack(_frame([(2025, "7820620", "0620", "female", 60, 0.2, "school")]))
    assert _run_check(extra) == 1
    # NULL padding rows are allowed only when asked for.
    padded = out.vstack(
        _frame([(2025, "7820620", None, "female", None, None, "district")])
    )
    assert _run_check(padded) == 1
    assert _run_check(padded, allow_null_padding=True) == 0
    # Years outside years_sql are not checked.
    assert _run_check(bad, years_sql="year >= 2026") == 0

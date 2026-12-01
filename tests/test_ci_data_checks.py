"""Live checks must target staging safely and reject corrupt remote schemas."""

from __future__ import annotations

import duckdb
import numpy as np
import polars as pl
import pytest
import shapely

from scripts.check_contracts import (
    check_foreign_key_membership,
    check_physical_schema_and_grain,
    contract_for_bucket,
)
from scripts.check_live_geometry import check_file
from src.utils.geo.geoparquet import write_geoparquet


def test_contract_retarget_covers_quality_sql_without_changing_source(
    tmp_path, monkeypatch
):
    path = tmp_path / "topic.odcs.yaml"
    original = (
        "location: s3://georgia-data-gold/education/topic/*.parquet\n"
        "query: SELECT * FROM 's3://georgia-data-gold/_dimensions/counties.parquet'\n"
    )
    path.write_text(original)
    result = contract_for_bucket(path, "georgia-data-gold-staging")
    assert "s3://georgia-data-gold/" not in result
    assert result.count("s3://georgia-data-gold-staging/") == 2
    assert path.read_text() == original
    with pytest.raises(ValueError, match="bucket"):
        contract_for_bucket(path, "bucket/../../other")
    endpoint = "https://" + "a" * 32 + ".r2.cloudflarestorage.com"
    monkeypatch.setenv("DATACONTRACT_S3_ENDPOINT_URL", endpoint)
    path.write_text(original + "servers:\n- type: s3\n  server: s3_gold\n")
    configured = contract_for_bucket(path, "georgia-data-gold-staging")
    assert f"endpointUrl: {endpoint}" in configured
    assert "endpointUrl" not in path.read_text()
    monkeypatch.setenv("DATACONTRACT_S3_ENDPOINT_URL", "https://untrusted.example")
    with pytest.raises(ValueError, match="endpoint"):
        contract_for_bucket(path, "georgia-data-gold-staging")


@pytest.mark.parametrize("failure", [None, "schema", "duplicate", "bounds"])
def test_remote_geometry_contract_grain_and_location(tmp_path, failure):
    schema = {
        "properties": [{"name": "zone", "primaryKey": True}, {"name": "geometry"}]
    }
    frame = pl.DataFrame({"zone": [1, 1 if failure == "duplicate" else 2]})
    geom = shapely.box(-84.5, 33.5, -84.4, 33.6)
    if failure == "bounds":
        geom = shapely.box(0, 0, 1, 1)
    geoms = np.array([shapely.MultiPolygon([geom])] * 2)
    path = tmp_path / "zones.parquet"
    write_geoparquet(frame, geoms, path)
    if failure == "schema":
        schema["properties"][0]["name"] = "other_key"
    if failure:
        with pytest.raises(ValueError):
            check_file(path, schema)
    else:
        assert check_file(path, schema) == 2


@pytest.mark.parametrize("failure", [None, "type", "duplicate_null"])
def test_live_schema_checks_types_and_nullable_grain_across_files(tmp_path, failure):
    for part, key in enumerate([None, None if failure == "duplicate_null" else 2]):
        frame = pl.DataFrame(
            {
                "key": pl.Series([key], dtype=pl.Int32),
                "metric": pl.Series([0.5], dtype=pl.Float64),
            }
        )
        frame.write_parquet(tmp_path / f"part-{part}.parquet")
    doc = {
        "servers": [{"server": "s3_gold", "location": str(tmp_path / "*.parquet")}],
        "schema": [
            {
                "properties": [
                    {
                        "name": "key",
                        "physicalType": "string" if failure == "type" else "int",
                        "primaryKey": True,
                        "required": False,
                    },
                    {"name": "metric", "physicalType": "double"},
                ]
            }
        ],
    }
    with duckdb.connect() as cur:
        if failure:
            with pytest.raises(ValueError, match="schema|grain"):
                check_physical_schema_and_grain(cur, doc)
        else:
            assert check_physical_schema_and_grain(cur, doc) == 2


@pytest.mark.parametrize("failure", [None, "wrong_district", "unknown_school"])
def test_live_foreign_keys_use_composite_school_keys_and_allow_null_geography(
    tmp_path, failure
):
    dim = tmp_path / "schools.parquet"
    fact = tmp_path / "facts.parquet"
    pl.DataFrame(
        {"district_code": ["601", "602"], "school_code": ["0001", "0002"]}
    ).write_parquet(dim)
    school = "0002" if failure == "wrong_district" else "9999" if failure else "0001"
    pl.DataFrame(
        {"district_code": [None, "601", "601"], "school_code": [None, None, school]}
    ).write_parquet(fact)
    doc = {
        "servers": [{"server": "s3_gold", "location": str(fact)}],
        "schema": [
            {
                "customProperties": [
                    {
                        "property": "foreign_keys",
                        "value": [
                            {
                                "column": "school_code",
                                "target_object": "schools",
                                "target_columns": ["district_code", "school_code"],
                            }
                        ],
                    }
                ]
            }
        ],
    }
    with duckdb.connect() as cur:
        if failure:
            with pytest.raises(ValueError, match="Foreign key"):
                check_foreign_key_membership(cur, doc, {"schools": str(dim)})
        else:
            check_foreign_key_membership(cur, doc, {"schools": str(dim)})


@pytest.mark.parametrize("failure", [None, "orphan", "missing_target"])
def test_live_dimension_relationships_check_declared_target_columns(tmp_path, failure):
    parent = tmp_path / "parent.parquet"
    child = tmp_path / "child.parquet"
    pl.DataFrame({"parent_id": ["known"]}).write_parquet(parent)
    pl.DataFrame(
        {"parent_code": [None, "unknown" if failure == "orphan" else "known"]}
    ).write_parquet(child)
    doc = {
        "servers": [{"server": "s3_gold", "location": str(child)}],
        "schema": [
            {
                "customProperties": [{"property": "entity_kind", "value": "dimension"}],
                "properties": [
                    {
                        "name": "parent_code",
                        "relationships": [{"to": "parents.parent_id"}],
                    }
                ],
            }
        ],
    }
    dimensions = {} if failure == "missing_target" else {"parents": str(parent)}
    with duckdb.connect() as cur:
        if failure:
            with pytest.raises(ValueError, match="Foreign key"):
                check_foreign_key_membership(cur, doc, dimensions)
        else:
            check_foreign_key_membership(cur, doc, dimensions)

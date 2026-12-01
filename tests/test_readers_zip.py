"""Tests for reading a bronze file inside a ZIP archive (read_bronze_file)."""

from __future__ import annotations

import zipfile
from pathlib import Path

import polars as pl
import pytest

from src.utils import readers
from src.utils.readers import read_bronze_file


@pytest.fixture(autouse=True)
def _extract_in_tmp(tmp_path, monkeypatch):
    monkeypatch.setattr(readers, "_ZIP_EXTRACT_ROOT", tmp_path / "extract")


def _zip(path: Path, members: dict[str, bytes]) -> Path:
    with zipfile.ZipFile(path, "w") as zf:
        for name, data in members.items():
            zf.writestr(name, data)
    return path


def test_single_csv_member_reads_without_naming_it(tmp_path):
    z = _zip(tmp_path / "one.zip", {"folder/data.csv": b"a,b\n1,2\n3,4\n"})
    df, loss = read_bronze_file(z, return_loss=True)
    assert df.to_dicts() == [{"a": 1, "b": 2}, {"a": 3, "b": 4}]
    assert loss == {
        "raw_rows": 2,
        "parsed_rows": 2,
        "format": "zip:csv",
        "member": "folder/data.csv",
    }
    assert not any((tmp_path / "extract").rglob("*.csv"))  # extraction cleaned up


def test_multi_member_zip_needs_a_member(tmp_path):
    z = _zip(
        tmp_path / "fars.zip",
        {"ACCIDENT.CSV": b"ST_CASE,STATE\n1,13\n", "PERSON.CSV": b"ST_CASE\n1\n"},
    )
    with pytest.raises(ValueError, match="pass zip_member="):
        read_bronze_file(z)
    df = read_bronze_file(z, zip_member="accident.csv")  # case-insensitive name
    assert df.columns == ["ST_CASE", "STATE"]
    assert read_bronze_file(z, zip_member="PERSON.CSV").height == 1
    with pytest.raises(ValueError, match="no single member"):
        read_bronze_file(z, zip_member="vehicle.csv")


def test_null_values_apply_inside_the_zip(tmp_path):
    z = _zip(tmp_path / "s.zip", {"s.csv": b"n\n5\nTFS\n"})
    assert read_bronze_file(z)["n"].to_list() == [5, None]


def test_xlsx_is_still_read_as_a_workbook(tmp_path):
    x = tmp_path / "book.xlsx"
    pl.DataFrame({"a": [1, 2]}).write_excel(x)
    assert readers._detect_file_type(x) == "xlsx"
    # The workbook reader returns text columns, as before this change.
    assert read_bronze_file(x)["a"].to_list() == ["1", "2"]


def test_zip_member_on_a_plain_csv_is_refused(tmp_path):
    c = tmp_path / "plain.csv"
    c.write_text("a\n1\n")
    with pytest.raises(ValueError, match="not a ZIP archive"):
        read_bronze_file(c, zip_member="x.csv")

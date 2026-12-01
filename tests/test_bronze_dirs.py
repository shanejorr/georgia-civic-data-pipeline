"""Tests for the `bronze:` field: src/utils/bronze_dirs.py and the freshness gate."""

from __future__ import annotations

import hashlib
import importlib.util
from pathlib import Path

import pytest

from src.utils import bronze_dirs as bd

REPO = Path(__file__).resolve().parent.parent


def _load_freshness():
    spec = importlib.util.spec_from_file_location(
        "check_bronze_freshness", REPO / "scripts" / "check_bronze_freshness.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _write_bronze(directory: Path, files: dict[str, bytes], *, analyzed=None) -> None:
    """A bronze dir whose structure doc checksums ``analyzed`` (default: all)."""
    directory.mkdir(parents=True)
    for name, content in files.items():
        (directory / name).write_bytes(content)
    rows = "\n".join(
        f"| {name} | {hashlib.sha256(files[name]).hexdigest()} |"
        for name in (analyzed if analyzed is not None else files)
    )
    (directory / "bronze-data-structure.md").write_text(
        f"# x\n\n| File | SHA-256 |\n|---|---|\n{rows}\n"
    )


# --- src/utils/bronze_dirs.py ------------------------------------------------


def test_topic_without_field_reads_its_own_directory():
    status = {"education/gosa/act_scores": {"approved": True}}
    assert bd.bronze_keys("education", "gosa", "act_scores", status=status) == [
        "education/gosa/act_scores"
    ]
    assert bd.bronze_keys("health", "oasis", "unknown", status=status) == [
        "health/oasis/unknown"
    ]


def test_declared_field_is_the_complete_list_in_order():
    status = {
        "health/oasis/premature_death_ypll_nchs_rankable": {
            "approved": False,
            "bronze": ["health/oasis/dtt_mortality", "health/oasis/dtt_population/"],
        }
    }
    dirs = bd.bronze_dirs(
        "health",
        "oasis",
        "premature_death_ypll_nchs_rankable",
        status=status,
        bronze_root=Path("/b"),
    )
    assert dirs == [
        Path("/b/health/oasis/dtt_mortality"),
        Path("/b/health/oasis/dtt_population"),
    ]


@pytest.mark.parametrize(
    "value",
    [
        "health/oasis/dtt_mortality",  # a string, not a list
        [],
        ["health/oasis"],
        ["health/oasis/dtt_mortality/extra"],
        ["health//dtt_mortality"],
        [3],
        ["health/oasis/dtt_mortality", "health/oasis/dtt_mortality"],
    ],
)
def test_malformed_field_is_refused(value):
    status = {"health/oasis/t": {"bronze": value}}
    with pytest.raises(bd.BronzeFieldError):
        bd.bronze_keys("health", "oasis", "t", status=status)


def test_cli_prints_repo_relative_paths(capsys):
    assert bd.main(["education", "gosa", "act_scores"]) == 0
    assert capsys.readouterr().out.strip() == "data/bronze/education/gosa/act_scores"
    assert bd.main(["education", "gosa"]) == 2


def test_every_declared_field_in_topic_status_is_valid():
    """Each `bronze:` item is a tracked entry with a committed structure doc."""
    status = bd.load_status()
    declared = {k: e for k, e in status.items() if "bronze" in (e or {})}
    assert declared, "expected at least one topic with a `bronze:` field"
    for key, entry in declared.items():
        for item in bd.declared_bronze(entry, key):
            assert item in status, f"{key}: `bronze:` item {item} is not tracked"
            doc = REPO / "data" / "bronze" / item / "bronze-data-structure.md"
            assert doc.exists(), f"{key}: {item} has no bronze-data-structure.md"
        # A shared-bronze topic has no bronze directory of its own to analyze.
        own_doc = REPO / "data" / "bronze" / key / "bronze-data-structure.md"
        assert key in bd.declared_bronze(entry, key) or not own_doc.exists(), (
            f"{key} has its own bronze report but its `bronze:` field omits it"
        )


# --- scripts/check_bronze_freshness.py ----------------------------------------


def test_check_dir_passes_fresh_bronze(tmp_path, capsys):
    fresh = _load_freshness()
    _write_bronze(tmp_path / "m" / "s" / "t", {"a.csv": b"1,2\n"})
    assert fresh.check_dir(tmp_path / "m" / "s" / "t", allow_stale=False) == 0
    assert "PASS" in capsys.readouterr().out


def test_check_dir_fails_changed_and_unanalyzed(tmp_path):
    fresh = _load_freshness()
    d = tmp_path / "m" / "s" / "t"
    _write_bronze(d, {"a.csv": b"1\n", "b.csv": b"2\n"}, analyzed=["a.csv"])
    assert fresh.check_dir(d, allow_stale=False) == 1  # b.csv unanalyzed
    (d / "b.csv").unlink()
    (d / "a.csv").write_bytes(b"changed\n")
    assert fresh.check_dir(d, allow_stale=False) == 1
    assert fresh.check_dir(d, allow_stale=True) == 0


def test_check_dir_setup_errors(tmp_path):
    fresh = _load_freshness()
    assert fresh.check_dir(tmp_path / "missing", allow_stale=False) == 2
    (tmp_path / "nodoc").mkdir()
    assert fresh.check_dir(tmp_path / "nodoc", allow_stale=False) == 2


def test_main_checks_every_declared_directory(tmp_path, monkeypatch, capsys):
    fresh = _load_freshness()
    good = tmp_path / "data" / "bronze" / "health" / "oasis" / "dtt_a"
    stale = tmp_path / "data" / "bronze" / "health" / "oasis" / "dtt_b"
    _write_bronze(good, {"x.json": b"{}"})
    _write_bronze(stale, {"y.json": b"{}", "z.json": b"[]"}, analyzed=["y.json"])
    monkeypatch.setattr(fresh, "REPO", tmp_path)
    monkeypatch.setattr(fresh, "bronze_dirs", lambda *a: [good, stale])
    monkeypatch.setattr("sys.argv", ["x", "health", "oasis", "some_topic"])
    assert fresh.main() == 1
    out = capsys.readouterr().out
    assert "== data/bronze/health/oasis/dtt_a" in out
    assert "UNANALYZED: z.json" in out
    assert "FAIL: 2 bronze directories checked" in out


def test_main_hints_at_the_field_when_a_topic_has_no_directory(
    tmp_path, monkeypatch, capsys
):
    fresh = _load_freshness()
    own = tmp_path / "data" / "bronze" / "health" / "oasis" / "t"
    monkeypatch.setattr(fresh, "REPO", tmp_path)
    monkeypatch.setattr(fresh, "bronze_dirs", lambda *a: [own])
    monkeypatch.setattr("sys.argv", ["x", "health", "oasis", "t"])
    assert fresh.main() == 2
    assert "`bronze:` field" in capsys.readouterr().err

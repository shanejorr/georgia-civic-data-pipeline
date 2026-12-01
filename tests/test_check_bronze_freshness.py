"""Tests for scripts/check_bronze_freshness.py (the bronze freshness gate).

Covers the derived-topic mapping: a topic with no bronze dir of its own is
checked against the ``BRONZE_DIR`` its transform names, read statically from
the transform's source (never imported). A topic with its own bronze dir is
checked there, unchanged; an unresolvable ``BRONZE_DIR`` fails with exit 2
naming the transform.

The real-repo cases parse source files only, so they need no ``data/``.
"""

from __future__ import annotations

import hashlib
import importlib.util
import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent


def _gate_module():
    path = REPO / "scripts" / "check_bronze_freshness.py"
    spec = importlib.util.spec_from_file_location("check_bronze_freshness_test", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


gate = _gate_module()


# ── real repo: every derived topic maps to its shared bronze dir ──────────


@pytest.mark.parametrize(
    ("topic", "bronze"),
    [
        # module-attribute pattern: `from pkg import _fesr_shared as shared`
        (
            "education/gosa/per_pupil_expenditure",
            "education/gosa/financial_efficiency_star_rating",
        ),
        # imported-name pattern: `from ..._shared import BRONZE_DIR`
        ("education/gosa/k12_revenues", "education/gosa/revenues_and_expenditures"),
        (
            "education/gosa/k12_expenditures",
            "education/gosa/revenues_and_expenditures",
        ),
        (
            "education/georgiainsights/pathway_completion_ctae",
            "education/georgiainsights/pathway_graduation_rate",
        ),
        (
            "education/georgiainsights/pathway_completion_advanced_academic",
            "education/georgiainsights/pathway_graduation_rate",
        ),
        (
            "education/georgiainsights/pathway_completion_fine_arts",
            "education/georgiainsights/pathway_graduation_rate",
        ),
        (
            "education/georgiainsights/pathway_completion_world_language",
            "education/georgiainsights/pathway_graduation_rate",
        ),
        (
            "education/gosa/certified_personnel_compensation",
            "education/gosa/certified_personnel",
        ),
        (
            "education/gosa/certified_personnel_composition",
            "education/gosa/certified_personnel",
        ),
        (
            "education/gosa/certified_personnel_experience",
            "education/gosa/certified_personnel",
        ),
        (
            "education/gosa/enrollment_demographic_shares",
            "education/gosa/enrollment_by_subgroup_programs",
        ),
        (
            "education/gosa/enrollment_program_participation",
            "education/gosa/enrollment_by_subgroup_programs",
        ),
        # imported from a downloader module
        (
            "census/acs/median_income_by_nativity",
            "census/acs/median_household_income_by_nativity",
        ),
        # f-string over a module-level constant
        (
            "immigration/deportation_data/eoir_case_outcomes",
            "immigration/deportation_data/eoir_cases",
        ),
    ],
)
def test_real_derived_topic_resolves_to_shared_bronze(topic, bronze):
    transform = REPO / "src" / "etl" / topic / "transform.py"
    assert transform.is_file()
    resolved = gate.resolve_transform_bronze_dir(transform, REPO)
    assert resolved == REPO / "data" / "bronze" / bronze


def test_real_normal_transform_resolves_to_its_own_dir():
    transform = (
        REPO / "src" / "etl" / "education" / "gosa" / "act_scores" / "transform.py"
    )
    resolved = gate.resolve_transform_bronze_dir(transform, REPO)
    assert resolved == REPO / "data" / "bronze" / "education" / "gosa" / "act_scores"


def test_every_transform_bronze_dir_resolves():
    """No transform in the repo has a BRONZE_DIR the gate cannot read."""
    unresolved = {}
    for transform in sorted((REPO / "src" / "etl").rglob("transform.py")):
        try:
            gate.resolve_transform_bronze_dir(transform, REPO)
        except gate.BronzeDirUnresolved as exc:
            unresolved[str(transform.relative_to(REPO))] = str(exc)
    assert unresolved == {}


# ── synthetic repo: the gate end to end ───────────────────────────────────

# A transform/shared module whose BRONZE_DIR is the synthetic shared source.
SHARED_LITERAL = (
    'from pathlib import Path\nBRONZE_DIR = Path("data/bronze/edu/src/shared_source")\n'
)


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


def _bronze(repo: Path, rel: str, files: dict[str, bytes]) -> Path:
    """A bronze dir with data files and a structure doc that checksums them."""
    bronze_dir = repo / "data" / "bronze" / rel
    rows = []
    for name, data in files.items():
        (bronze_dir / name).parent.mkdir(parents=True, exist_ok=True)
        (bronze_dir / name).write_bytes(data)
        rows.append(f"| {name} | {hashlib.sha256(data).hexdigest()} |")
    _write(
        bronze_dir / "bronze-data-structure.md",
        "# doc\n\n| File | SHA-256 |\n|---|---|\n" + "\n".join(rows) + "\n",
    )
    return bronze_dir


def _transform(repo: Path, rel: str, source: str) -> Path:
    return _write(repo / "src" / "etl" / rel / "transform.py", source)


@pytest.fixture
def repo(tmp_path, monkeypatch):
    monkeypatch.setattr(gate, "REPO", tmp_path)
    return tmp_path


def test_normal_topic_unchanged(repo, capsys):
    _bronze(repo, "edu/src/own_topic", {"a.csv": b"x,y\n1,2\n"})
    # Even a transform pointing elsewhere does not move an own-dir topic.
    _transform(
        repo,
        "edu/src/own_topic",
        'from pathlib import Path\nBRONZE_DIR = Path("data/bronze/edu/src/other")\n',
    )
    bronze_dir, transform = gate.resolve_bronze_dir("edu", "src", "own_topic", repo)
    assert bronze_dir == repo / "data" / "bronze" / "edu" / "src" / "own_topic"
    assert transform is None

    assert gate.main(["edu", "src", "own_topic"]) == 0
    out = capsys.readouterr().out
    assert "DERIVED TOPIC" not in out
    assert "PASS: all 1 bronze file checksums match; no unanalyzed files" in out


def test_derived_topic_checks_shared_bronze(repo, capsys):
    _bronze(repo, "edu/src/shared_source", {"a.csv": b"1\n", "b.csv": b"2\n"})
    _write(
        repo / "src" / "etl" / "edu" / "src" / "_shared.py",
        SHARED_LITERAL,
    )
    _transform(
        repo,
        "edu/src/split_topic",
        "from src.etl.edu.src._shared import BRONZE_DIR\n",
    )

    assert gate.main(["edu", "src", "split_topic"]) == 0
    out = capsys.readouterr().out
    assert (
        "DERIVED TOPIC: edu/src/split_topic has no bronze dir of its own; checking "
        "data/bronze/edu/src/shared_source/ (the BRONZE_DIR of "
        "src/etl/edu/src/split_topic/transform.py)"
    ) in out
    assert (
        "PASS: all 2 bronze file checksums match in data/bronze/edu/src/shared_source/"
        in out
    )

    # The shared bronze is really what is checked: a changed byte fails.
    (repo / "data" / "bronze" / "edu" / "src" / "shared_source" / "b.csv").write_bytes(
        b"3\n"
    )
    assert gate.main(["edu", "src", "split_topic"]) == 1
    assert "CHANGED: b.csv" in capsys.readouterr().out


@pytest.mark.parametrize(
    "source",
    [
        # module-level literal
        SHARED_LITERAL,
        # implicit string concatenation across lines
        "from pathlib import Path\nBRONZE_DIR = Path(\n"
        '    "data/bronze/edu/src/"\n    "shared_source"\n)\n',
        # f-string over a module constant
        'from pathlib import Path\nSRC = "shared_source"\n'
        'BRONZE_DIR = Path(f"data/bronze/edu/src/{SRC}")\n',
        # <path> / "..." over a constant
        'from pathlib import Path\nROOT = Path("data/bronze")\n'
        'BRONZE_DIR = ROOT / "edu" / "src" / "shared_source"\n',
        # annotated assignment
        "from pathlib import Path\nBRONZE_DIR: Path = Path(\n"
        '    "data/bronze/edu/src/shared_source"\n)\n',
        # attribute of an imported module, as per_pupil_expenditure does
        "from src.etl.edu.src import _shared as shared\n"
        "def run():\n    return shared.BRONZE_DIR\n",
        # relative import of the name
        "from .._shared import BRONZE_DIR\n",
        # a constant imported, then used in an f-string
        "from pathlib import Path\nfrom src.etl.edu.src._shared import SRC\n"
        'BRONZE_DIR = Path(f"data/bronze/edu/src/{SRC}")\n',
    ],
)
def test_bronze_dir_shapes_resolve(repo, source):
    _write(
        repo / "src" / "etl" / "edu" / "src" / "_shared.py",
        'from pathlib import Path\nSRC = "shared_source"\n'
        "BRONZE_DIR = Path(f'data/bronze/edu/src/{SRC}')\n",
    )
    transform = _transform(repo, "edu/src/split_topic", source)
    assert gate.resolve_transform_bronze_dir(transform, repo) == (
        repo / "data" / "bronze" / "edu" / "src" / "shared_source"
    )


def test_transform_is_never_imported(repo):
    """Resolution reads source: module code that would fail on import never runs."""
    transform = _transform(
        repo,
        "edu/src/split_topic",
        "from pathlib import Path\nimport not_a_real_package_xyz\n"
        'raise RuntimeError("imported")\n'
        'BRONZE_DIR = Path("data/bronze/edu/src/shared_source")\n',
    )
    assert gate.resolve_transform_bronze_dir(transform, repo) == (
        repo / "data" / "bronze" / "edu" / "src" / "shared_source"
    )


@pytest.mark.parametrize(
    ("source", "reason"),
    [
        (
            'from pathlib import Path\nBRONZE_DIR = Path(__file__).parent / "bronze"\n',
            "__file__",
        ),
        (
            "from pathlib import Path\ndef main():\n"
            '    BRONZE_DIR = Path("data/bronze/edu/src/shared_source")\n',
            "no module-level or imported BRONZE_DIR",
        ),
        (
            'from pathlib import Path\nBRONZE_DIR = Path("data/gold/edu/x")\n',
            "outside data/bronze/",
        ),
        (
            "from src.etl.edu.src.missing_module import BRONZE_DIR\n",
            "module src.etl.edu.src.missing_module not found",
        ),
    ],
)
def test_unresolvable_bronze_dir_fails_clearly(repo, capsys, source, reason):
    transform = _transform(repo, "edu/src/split_topic", source)
    with pytest.raises(gate.BronzeDirUnresolved, match=re.escape(reason)):
        gate.resolve_transform_bronze_dir(transform, repo)

    assert gate.main(["edu", "src", "split_topic"]) == 2
    err = capsys.readouterr().err
    assert "edu/src/split_topic has no bronze dir of its own" in err
    assert "src/etl/edu/src/split_topic/transform.py" in err
    assert reason in err


def test_no_bronze_dir_and_no_transform_fails(repo, capsys):
    assert gate.main(["edu", "src", "nothing_here"]) == 2
    err = capsys.readouterr().err
    assert "bronze directory not found: data/bronze/edu/src/nothing_here" in err
    assert "src/etl/edu/src/nothing_here/transform.py" in err


def test_derived_topic_missing_doc_names_the_shared_dir(repo, capsys):
    shared = repo / "data" / "bronze" / "edu" / "src" / "shared_source"
    shared.mkdir(parents=True)
    _transform(
        repo,
        "edu/src/split_topic",
        SHARED_LITERAL,
    )
    assert gate.main(["edu", "src", "split_topic"]) == 2
    err = capsys.readouterr().err
    assert "run /bronze-data-structure edu src shared_source first" in err

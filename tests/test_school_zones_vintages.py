"""school_zones/_vintages: the zone fact topics print every year from its
named constants (no gold).

(a) No zone fact transform, download or the shared roll-up types a vintage
out: no 20xx year in code, and in docstrings and comments none but the
decennial census year (prose about the census blocks the zones are built on;
it changes only with a rebuild of every reference layer and dimension, which
these tests then flag). ISO dates (decision notes) are not vintages.
(b) The derived strings follow the constants, and everything the topics print
(contracts, download provenance, file and column names) moves to a
hypothetical next vintage when only the constants change.
"""

from __future__ import annotations

import ast
import io
import json
import re
import subprocess
import sys
import tokenize
from contextlib import ExitStack
from pathlib import Path
from unittest import mock

import pytest

from src.etl.education.school_zones import _vintages as v

REPO = Path(__file__).resolve().parents[1]
ZONES = REPO / "src" / "etl" / "education" / "school_zones"
TOPIC_DIRS = (
    "school_attendance_zone_tracts",
    "school_attendance_zone_block_groups",
    "school_zone_income",
    "school_zone_population",
)
SOURCES = sorted(
    [
        ZONES / "_zone_rollup.py",
        *(p for d in TOPIC_DIRS for p in (ZONES / d).glob("*.py")),
    ]
)
# A 20xx year, not part of an ISO date.
YEAR = re.compile(r"(?<!\d)20[0-3]\d(?!\d)(?!-\d\d-\d\d)")
STRING_TOKENS = {tokenize.STRING} | (
    {tokenize.FSTRING_MIDDLE} if hasattr(tokenize, "FSTRING_MIDDLE") else set()
)


# =============================================================================
# (a) No vintage typed out
# =============================================================================
def _docstring_starts(src: str) -> set[tuple[int, int]]:
    starts = set()
    for node in ast.walk(ast.parse(src)):
        if isinstance(
            node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
        ):
            first = node.body[0] if node.body else None
            if (
                isinstance(first, ast.Expr)
                and isinstance(first.value, ast.Constant)
                and isinstance(first.value.value, str)
            ):
                starts.add((first.lineno, first.col_offset))
    return starts


def vintage_literals(path: Path) -> list[str]:
    """``path:line: year`` for every year typed out in ``path``: any in code,
    any but ``CENSUS_YEAR`` in a docstring or comment."""
    src = path.read_text()
    docstrings = _docstring_starts(src)
    where = path.relative_to(REPO) if path.is_relative_to(REPO) else path
    found = []
    for tok in tokenize.generate_tokens(io.StringIO(src).readline):
        if tok.type == tokenize.COMMENT or (
            tok.type == tokenize.STRING and tok.start in docstrings
        ):
            allowed = {str(v.CENSUS_YEAR)}
        elif tok.type in STRING_TOKENS or tok.type == tokenize.NUMBER:
            allowed = set()
        else:
            continue
        for m in YEAR.finditer(tok.string):
            if m.group() not in allowed:
                line = tok.start[0] + tok.string[: m.start()].count("\n")
                found.append(f"{where}:{line}: {m.group()}")
    return found


def test_the_scan_covers_the_transforms_and_downloads():
    names = {p.relative_to(ZONES).as_posix() for p in SOURCES}
    for d in TOPIC_DIRS:
        assert f"{d}/transform.py" in names
    assert {
        "school_attendance_zone_block_groups/download.py",
        "school_zone_income/download.py",
        "school_zone_population/download.py",
        "_zone_rollup.py",
    } <= names


def test_the_scan_finds_a_typed_out_vintage(tmp_path):
    path = tmp_path / "sample.py"
    path.write_text(
        f'"""Built on the {v.CENSUS_YEAR} census (Shane, 2026-10-07)."""\n'
        "# 2027 = 2026-27\n"
        'NOTE = "ACS 2020-2024, decided 2026-10-04"\n'
        "YEAR = 2027\n"
        'OK = f"ACS {SPAN}"\n'
    )
    got = [s.rsplit(": ", 1)[1] for s in vintage_literals(path)]
    assert got == ["2027", "2026", "2020", "2024", "2027"]


@pytest.mark.parametrize("path", SOURCES, ids=lambda p: p.relative_to(ZONES).as_posix())
def test_no_vintage_typed_out(path):
    assert vintage_literals(path) == []


# =============================================================================
# (b) Derived strings
# =============================================================================
def test_acs_span():
    assert v.acs_span(2024) == "2020-2024"
    assert v.acs_span(2025) == "2021-2025"
    assert v.acs_span(2025, sep="_") == "2021_2025"


def test_school_year():
    assert v.school_year(2027) == "2026-27"
    assert v.school_year(2028) == "2027-28"
    assert v.school_year(2100) == "2099-00"


def test_derived_constants_follow_the_base_ones():
    from src.etl.education.school_zones.school_attendance_zones import transform

    assert v.ZONE_YEAR == transform.YEAR
    assert v.ACS_SPAN == v.acs_span(v.ACS_END_YEAR)
    assert v.ZONE_SCHOOL_YEAR == v.school_year(v.ZONE_YEAR)
    assert v.POPULATION_COLUMN == f"population_{v.CENSUS_YEAR}"
    assert v.HOUSEHOLDS_COLUMN == f"households_{v.CENSUS_YEAR}"


INCOME_FACTS = {
    "bg_p50": 0.03,
    "area_p50": 0.01,
    "area_p90": 0.04,
    "withheld_median": 1,
    "withheld_mean": 0,
    "uncertain_median": 8,
    "uncertain_mean": 3,
}
POPULATION_FACTS = {
    "withheld_all": 0,
    "withheld_5_17": 2,
    "uncertain_all": 0,
    "uncertain_5_17": 7,
    "controlled": 295,
}


def render(tmp_path: Path) -> dict:
    """Everything the zone topics print, with the constants loaded now: each
    contract's ``write_data_dictionary`` arguments, each download's
    provenance, and the derived file, column and path names. Nothing is
    fetched or written outside ``tmp_path``."""
    from src.etl.census import _api
    from src.etl.census.reference.blocks import download as blocks_dl
    from src.etl.education.school_zones.school_attendance_zone_block_groups import (
        download as bg_dl,
    )
    from src.etl.education.school_zones.school_attendance_zone_block_groups import (
        transform as bg,
    )
    from src.etl.education.school_zones.school_attendance_zone_tracts import (
        transform as tracts,
    )
    from src.etl.education.school_zones.school_zone_income import (
        download as income_dl,
    )
    from src.etl.education.school_zones.school_zone_income import transform as income
    from src.etl.education.school_zones.school_zone_population import (
        download as pop_dl,
    )
    from src.etl.education.school_zones.school_zone_population import (
        transform as pop,
    )

    contracts: dict = {}
    provenance: dict = {}
    labels = {}
    for cell, label in pop_dl.CELL_LABELS.items():
        labels[f"{cell}E"] = {"label": label}
        labels[f"{cell}M"] = {
            "label": label.replace("Estimate!!", "Margin of Error!!", 1)
        }
    groups = json.dumps({"variables": labels}).encode()
    year = v.ZONE_YEAR
    with ExitStack() as stack:
        patch = stack.enter_context
        for mod in (tracts, bg, income, pop):
            patch(
                mock.patch.object(
                    mod,
                    "write_data_dictionary",
                    lambda **kw: contracts.__setitem__(kw["name"], kw),
                )
            )
        patch(
            mock.patch.object(
                _api,
                "write_provenance",
                lambda _dir, **kw: provenance.__setitem__(kw["title"], kw),
            )
        )
        patch(mock.patch.object(_api, "download_json_if_missing", lambda *a, **k: 0))
        patch(mock.patch.object(_api, "http_get_bytes", lambda url: groups))
        patch(mock.patch.object(blocks_dl, "county_codes", lambda: ["001"]))
        for dl in (bg_dl, income_dl, pop_dl):
            patch(mock.patch.object(dl, "BRONZE_DIR", tmp_path / dl.__name__))
        tracts.emit_contract()
        bg.emit_contract()
        sy = v.school_year(year)
        income.emit_contract(year, {**INCOME_FACTS, "school_year": sy})
        pop.emit_contract(year, {**POPULATION_FACTS, "school_year": sy})
        for dl in (bg_dl, income_dl, pop_dl):
            dl.download()
    names = {
        "tracts_zones": tracts.ZONES_PATH,
        "bg_tracts": bg.TRACT_CROSSWALK,
        "bg_era": bg.ERA,
        "bg_dataset": bg_dl.DATASET,
        "bg_file": bg_dl.households_file("001"),
        "income_era": income.ERA,
        "income_files": income_dl.BRONZE_FILES,
        "pop_era": pop.ERA,
        "pop_files": pop_dl.BRONZE_FILES,
        "pop_census_age_gold": pop.CENSUS_AGE_GOLD,
        "pop_coverage": pop.COVERAGE,
    }
    out = {"contracts": contracts, "provenance": provenance, "names": names}
    return json.loads(json.dumps(out, default=str))


def test_rendered_with_the_current_constants(tmp_path):
    out = render(tmp_path)
    c = out["contracts"]
    assert set(c) == set(TOPIC_DIRS)
    school_year = f"({v.ZONE_YEAR} = {v.ZONE_SCHOOL_YEAR})"
    for topic, kw in c.items():
        assert school_year in kw["description"], topic
        assert kw["year_meaning"].startswith(
            f"Year {v.ZONE_YEAR} is the {v.ZONE_SCHOOL_YEAR} school year"
        )
        assert kw["year_range"] == [v.ZONE_YEAR, v.ZONE_YEAR]
    for topic in ("school_zone_income", "school_zone_population"):
        assert f"{v.ACS_SPAN} 5-year" in c[topic]["year_meaning"]
        assert f"ACSDT5Y{v.ACS_END_YEAR}." in c[topic]["source_url"]
    assert f"{v.ACS_END_YEAR} dollars" in c["school_zone_income"]["year_meaning"]
    assert (
        f"the {v.CENSUS_YEAR} Census"
        in c["school_attendance_zone_tracts"]["year_meaning"]
    )
    assert out["names"]["income_files"]["block_groups"] == (
        f"acs5_{v.ACS_END_YEAR}_block_groups_b1.json"
    )
    assert out["names"]["bg_dataset"] == f"{v.CENSUS_YEAR}/dec/pl"


def test_a_new_vintage_moves_everything_printed(tmp_path):
    """Rendered in a fresh interpreter with the 2030 census, the 2021-2025
    ACS and 2028-29 zones: every year printed is a new one, none is left
    from the current constants."""
    run = subprocess.run(
        [sys.executable, "-m", "tests.test_school_zones_vintages", str(tmp_path)]
        + ["2030", "2025", "2029"],
        cwd=REPO,
        capture_output=True,
        text=True,
        check=True,
    )
    out = json.loads(run.stdout)
    text = json.dumps(out)
    old = {str(y) for y in (v.CENSUS_YEAR, v.ACS_END_YEAR, v.ZONE_YEAR)}
    old |= {v.ACS_SPAN, v.ZONE_SCHOOL_YEAR}
    printed = set(YEAR.findall(text)) | set(re.findall(r"\d{4}-\d{2,4}", text))
    assert not printed & old
    assert {"2030", "2025", "2029", "2021-2025", "2028-29"} <= printed
    c = out["contracts"]
    assert "(2029 = 2028-29)" in c["school_attendance_zone_block_groups"]["description"]
    assert c["school_zone_income"]["year_meaning"] == (
        "Year 2029 is the 2028-29 school year these attendance zones are in "
        "effect for, not when the income was measured: the income figures are "
        "the American Community Survey 2021-2025 5-year estimates, in 2025 "
        "dollars."
    )
    assert out["names"] == {
        "tracts_zones": "data/gold/education/school_attendance_zones/year=2029/"
        "zones.parquet",
        "bg_tracts": "data/gold/education/school_attendance_zone_tracts/year=2029/"
        "schools.parquet",
        "bg_era": "dec_pl_2030",
        "bg_dataset": "2030/dec/pl",
        "bg_file": "dec_pl_2030_block_households_001.json",
        "income_era": "acs5_2021_2025",
        "income_files": {
            level: f"acs5_2025_{level}_b1.json"
            for level in ("block_groups", "districts", "counties")
        },
        "pop_era": "acs5_2021_2025",
        "pop_files": {
            level: f"acs5_2025_{level}_b1.json"
            for level in ("block_groups", "districts", "counties")
        },
        "pop_census_age_gold": "data/gold/census/population_by_age/year=2025",
        "pop_coverage": "coverage_2030",
    }


if __name__ == "__main__":
    # python -m tests.test_school_zones_vintages OUT_DIR CENSUS ACS_END ZONE:
    # render with these constants in place of the current ones, set before
    # any zone module that reads them is imported.
    out_dir, census, acs_end, zone = sys.argv[1], *map(int, sys.argv[2:])
    v.CENSUS_YEAR, v.ACS_END_YEAR, v.ZONE_YEAR = census, acs_end, zone
    v.ACS_SPAN, v.ZONE_SCHOOL_YEAR = v.acs_span(acs_end), v.school_year(zone)
    v.POPULATION_COLUMN = f"population_{census}"
    v.HOUSEHOLDS_COLUMN = f"households_{census}"
    print(json.dumps(render(Path(out_dir))))

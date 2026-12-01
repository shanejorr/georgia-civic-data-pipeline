"""Test configuration for the public pipeline mirror.

The private monorepo's ``tests/conftest.py`` also guards its serving layers,
which this mirror does not ship; ``scripts/publish_public_mirror.sh`` puts this
file in its place. It does three things:

- Checks marked ``data`` read hydrated local bronze/gold, so they run only
  with ``--run-data``.
- A few ETL checks confirm that text fits what the Data Talk chatbot reads,
  compare against the API's dataset registry, or read the school-zone research
  catalog. They reach code or files the mirror does not ship, so they are
  reported as skipped, with what they need named, instead of failing.
- Fixtures built by the monorepo's API test support skip the tests that use
  them.
"""

from __future__ import annotations

import pytest

# Serving packages present in the monorepo but not in this mirror.
_UNSHIPPED = ("src.api", "src.mcp", "src.datatalk", "src.search", "src.source_checks")
# Repo files the mirror withholds: the school-zone research catalog.
_UNSHIPPED_FILES = ("school-zones/",)


def pytest_addoption(parser):
    parser.addoption(
        "--run-data",
        action="store_true",
        help="Include checks against hydrated local bronze/gold (no model calls).",
    )


def pytest_collection_modifyitems(config, items):
    if config.getoption("--run-data"):
        return
    data_checks = [item for item in items if item.get_closest_marker("data")]
    if data_checks:
        items[:] = [item for item in items if not item.get_closest_marker("data")]
        config.hook.pytest_deselected(items=data_checks)


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    excinfo = call.excinfo
    if excinfo is None:
        return
    needs = ""
    if excinfo.errisinstance(ModuleNotFoundError):
        name = getattr(excinfo.value, "name", None) or ""
        if name.startswith(_UNSHIPPED):
            needs = name
    elif excinfo.errisinstance(FileNotFoundError):
        filename = str(getattr(excinfo.value, "filename", None) or "")
        if filename.startswith(_UNSHIPPED_FILES):
            needs = filename
    if needs:
        report.outcome = "skipped"
        report.longrepr = (
            str(item.path),
            item.location[1] or 0,
            f"Skipped: needs {needs}, which the public mirror does not ship",
        )


@pytest.fixture
def gold_root():
    pytest.skip("needs the fixture gold tree built by the monorepo's API test support")


@pytest.fixture
def committed_registry_factory():
    pytest.skip("compares against the monorepo's API dataset registry")

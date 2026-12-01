"""Shared paths for the discovery sweep.

The sweep's working files are large and disposable (a page cache, a document
staging area, extracted text), so they live outside the package in a
gitignored `.detainer-sweep/` at the repo root rather than beside the code.
"""

from pathlib import Path

REPO = Path(__file__).resolve().parents[5]
CACHE = REPO / ".detainer-sweep"
BRONZE = REPO / "data/bronze/immigration/ga_jails/quarterly_detainer_reports"
COUNTIES_PARQUET = REPO / "data/gold/_dimensions/counties.parquet"

CACHE.mkdir(parents=True, exist_ok=True)

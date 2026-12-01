"""Shared file-pull helpers for the PEP population downloaders.

The Population Estimates Program publishes flat files on ``www2.census.gov``.
Each downloader pins its files (URL and the publisher's own file name) as
module constants and keeps them verbatim in bronze. These helpers do the
pull, skip a file that is already held (``--force`` re-downloads), and check
that a CSV's header still carries the columns the transform reads.

Keyless: no Census API key is involved.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from pathlib import Path

from src.etl.census import _api

logger = logging.getLogger(__name__)

POPEST = "https://www2.census.gov/programs-surveys/popest"


@dataclass(frozen=True)
class PinnedFile:
    """One pinned source file: its bronze name, URL and description."""

    name: str
    url: str
    description: str
    required_columns: tuple[str, ...] = ()


def download_file(path: Path, url: str, *, force: bool) -> bool:
    """Fetch ``url`` to ``path`` unless it is already held."""
    if path.exists() and not force:
        logger.info(f"skip (exists): {path.name}")
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(_api.http_get_bytes(url))
    logger.info(f"wrote {path.name} ({path.stat().st_size:,} bytes)")
    return True


def check_header(path: Path, required: tuple[str, ...]) -> None:
    """Fail fast if a CSV's header lacks a column the transform reads."""
    if not required:
        return
    with path.open("rb") as fh:
        header = fh.readline().decode("latin-1").strip().split(",")
    missing = [c for c in required if c not in header]
    if missing:
        raise RuntimeError(f"{path.name}: expected columns missing: {missing}")
    logger.info(f"{path.name}: {len(header)} columns; required columns present")


def download_all(
    bronze_dir: Path, files: tuple[PinnedFile, ...], *, force: bool
) -> None:
    """Pull every pinned file (in order) and check each CSV header."""
    bronze_dir.mkdir(parents=True, exist_ok=True)
    for f in files:
        path = bronze_dir / f.name
        if download_file(path, f.url, force=force):
            time.sleep(1)  # one request a second per host
        check_header(path, f.required_columns)

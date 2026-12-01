"""Census-level bronze readers, shared by every census sub_topic.

Every sub_topic pulled from the Census data API (``acs``, ``nesd``) saves
the raw API JSON verbatim (row 0 = header, geography components as
trailing columns), so the reader and the missing-column guard live here
rather than in an ACS-only module. ``src/etl/census/acs/_acs.py``
re-exports both (``read_acs_bronze`` is this module's
``read_census_api_json``), so existing ACS imports keep working.
"""

from __future__ import annotations

import json
from pathlib import Path

import polars as pl


def read_census_api_json(path: Path) -> tuple[pl.DataFrame, dict]:
    """Read one raw Census API JSON file → (all-Utf8 DataFrame, read-loss dict).

    The API payload is a list of lists with row 0 the header. Every cell is
    read as a string (leading zeros in geography components matter); typing
    happens in the transform. The loss dict matches
    ``TransformManifest.record_read_loss``'s contract (JSON either parses
    fully or raises, so raw == parsed unless rows are malformed).
    """
    rows = json.loads(path.read_text())
    header, data = rows[0], rows[1:]
    width = len(header)
    good = [row for row in data if len(row) == width]
    df = pl.DataFrame(
        [dict(zip(header, row)) for row in good],
        schema=dict.fromkeys(header, pl.Utf8),
    )
    loss = {"raw_rows": len(data), "parsed_rows": df.height, "format": "json"}
    return df, loss


def require_columns(df: pl.DataFrame, expected: list[str], file_name: str) -> None:
    """Hard-fail when a pinned variable column is absent from the bronze.

    An unmatched source column would silently NULL in gold — the most common
    data-loss bug (src/etl/CLAUDE.md's blocking-gate list).
    """
    missing = [c for c in expected if c not in df.columns]
    if missing:
        raise ValueError(f"{file_name}: bronze missing expected columns {missing}")

"""Shared U.S. Census Bureau data API client for the census ETL family.

Every census downloader (the ACS topic pulls and the tracts-dimension
reference pull) goes through this module so the whole family shares one
retry policy, one key-loading path, one variable-batching rule, and one
provenance format. Style follows the rest of ``src/etl``: plain ``requests``
+ stdlib, no client libraries (census-merge.md [see git history] §8).

Key handling
    The API rejects keyless calls (verified 2026-08). ``CENSUS_API_KEY``
    lives in the gitignored ``.env`` (same handling as the ``R2_*`` creds)
    and is loaded here via ``python-dotenv`` — this module is the ETL
    layer's only ``.env`` loader. The key is appended to requests but is
    NEVER included in logs, exception messages, or provenance output.

Query shape (census-merge.md [see git history] §3.2)
    ``{API_ROOT}/{dataset}?get={vars}&for={geo}&in={parent}&key=…`` — the
    four Phase 1 geography clauses are pinned in :data:`LEVEL_GEOGRAPHY`,
    keyed by the gold detail-level names.

Batching
    The API caps ``get=`` at 50 variables. :func:`chunk_variables` splits
    pinned variable lists at :data:`MAX_VARS_PER_REQUEST` (48, leaving
    headroom for ``NAME``) so downloaders can save one raw JSON file per
    request batch.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import logging
import os
import time
from collections.abc import Iterable, Sequence
from pathlib import Path

import requests
from dotenv import load_dotenv

logger = logging.getLogger(__name__)

API_ROOT = "https://api.census.gov/data"
TIMEOUT_S = 120
MAX_ATTEMPTS = 5
BACKOFF_BASE_S = 1.0
RETRYABLE_STATUS = frozenset({429, 500, 502, 503, 504})

# API cap is 50 variables per request; 48 leaves headroom for NAME and the
# geography columns the API appends to every response.
MAX_VARS_PER_REQUEST = 48

# The four Phase 1 geography clauses (census-merge.md [see git history] §3.2), keyed by
# the gold detail-level names. Each value is (for_clause, in_clauses).
# Georgia's school districts are all *unified* — one geography type.
LEVEL_GEOGRAPHY: dict[str, tuple[str, tuple[str, ...]]] = {
    "states": ("state:13", ()),
    "counties": ("county:*", ("state:13",)),
    "districts": ("school district (unified):*", ("state:13",)),
    "tracts": ("tract:*", ("state:13", "county:*")),
}


class CensusAPIError(RuntimeError):
    """Raised when a Census API call fails after retries (key never included)."""


def census_api_key() -> str:
    """Load and return ``CENSUS_API_KEY`` from the environment / ``.env``.

    Fails fast with a clear message — the Census API redirects keyless
    requests to an HTML "Missing Key" page, which would otherwise surface
    as a confusing JSON decode error mid-download.
    """
    load_dotenv()
    key = (os.environ.get("CENSUS_API_KEY") or "").strip()
    if not key:
        raise CensusAPIError(
            "CENSUS_API_KEY is not set — add it to the gitignored .env "
            "(the Census API rejects keyless calls)."
        )
    return key


def chunk_variables(
    variables: Sequence[str], size: int = MAX_VARS_PER_REQUEST
) -> list[list[str]]:
    """Split a pinned variable list into ≤``size`` chunks (API cap headroom)."""
    if size < 1:
        raise ValueError(f"chunk size must be >= 1, got {size}")
    return [list(variables[i : i + size]) for i in range(0, len(variables), size)]


def _retrying_get(url: str, params: list[tuple[str, str]] | None, label: str):
    """GET with exponential backoff. ``label`` is the key-free log identity."""
    last_error: Exception | None = None
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            resp = requests.get(url, params=params, timeout=TIMEOUT_S)
            if resp.status_code in RETRYABLE_STATUS:
                raise CensusAPIError(f"HTTP {resp.status_code}")
            if resp.status_code != 200:
                # Non-retryable client error; resp.url would embed the key,
                # so report only the status + key-free label.
                raise CensusAPIError(f"HTTP {resp.status_code} for {label}")
            return resp
        except (
            requests.ConnectionError,
            requests.Timeout,
            CensusAPIError,
        ) as exc:
            last_error = exc
            if attempt == MAX_ATTEMPTS:
                break
            delay = BACKOFF_BASE_S * 2 ** (attempt - 1)
            logger.warning(
                f"{label}: attempt {attempt}/{MAX_ATTEMPTS} failed "
                f"({exc}); retrying in {delay:.0f}s"
            )
            time.sleep(delay)
    raise CensusAPIError(
        f"{label}: failed after {MAX_ATTEMPTS} attempts ({last_error})"
    )


def fetch(
    dataset: str,
    get_vars: Sequence[str],
    for_clause: str,
    in_clauses: Sequence[str] = (),
) -> list[list]:
    """One Census data API call → parsed JSON rows (row 0 = header).

    Args:
        dataset: Dataset path under the API root (e.g. ``2022/acs/acs5``,
            ``2020/dec/pl``).
        get_vars: Variables for ``get=`` (≤ 50; batch upstream via
            :func:`chunk_variables`).
        for_clause: ``for=`` geography clause (see :data:`LEVEL_GEOGRAPHY`).
        in_clauses: Zero or more ``in=`` parent-geography clauses.
    """
    if len(get_vars) > 50:
        raise ValueError(
            f"{len(get_vars)} variables exceeds the API's 50-per-request cap; "
            "split with chunk_variables() first"
        )
    label = f"{dataset}?get=<{len(get_vars)} vars>&for={for_clause}"
    params: list[tuple[str, str]] = [
        ("get", ",".join(get_vars)),
        ("for", for_clause),
    ]
    params.extend(("in", clause) for clause in in_clauses)
    params.append(("key", census_api_key()))

    resp = _retrying_get(f"{API_ROOT}/{dataset}", params, label)
    try:
        rows = resp.json()
    except ValueError as exc:  # HTML error page, truncated body, …
        raise CensusAPIError(f"{label}: response is not JSON ({exc})") from exc
    if not isinstance(rows, list) or len(rows) < 2 or not isinstance(rows[0], list):
        raise CensusAPIError(
            f"{label}: unexpected payload shape "
            f"(want [[header], [row], …], got {type(rows).__name__} "
            f"of length {len(rows) if isinstance(rows, list) else 'n/a'})"
        )
    return rows


def http_get_bytes(url: str) -> bytes:
    """Plain retried GET for non-API assets (e.g. Gazetteer files)."""
    return _retrying_get(url, None, url).content


def download_json_if_missing(path: Path, fetch_rows, *, force: bool = False) -> bool:
    """Save ``fetch_rows()`` (a rows list) as JSON unless ``path`` exists.

    Returns True when a download happened, False when skipped — every
    census downloader is resumable/idempotent this way.
    """
    if path.exists() and not force:
        logger.info(f"skip (exists): {path.name}")
        return False
    rows = fetch_rows()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rows, indent=1))
    logger.info(f"wrote {path.name} ({len(rows) - 1} data rows)")
    return True


def write_provenance(
    bronze_dir: Path,
    *,
    title: str,
    script: str,
    sources: Iterable[tuple[str, str, str]],
    notes: Iterable[str] = (),
) -> None:
    """Write ``_provenance.md`` (regenerated each run; NCES downloader pattern).

    Args:
        bronze_dir: Bronze directory holding the downloaded files.
        title: Heading identity (usually the topic id).
        script: The ``src/etl/...`` module that regenerates the directory.
        sources: ``(file_glob_or_name, source_description, url)`` rows —
            URLs must be key-free.
        notes: Extra bullet lines appended under the sources table.
    """
    today = dt.date.today().isoformat()
    checksum_rows = "\n".join(
        f"| {p.name} | {hashlib.sha256(p.read_bytes()).hexdigest()} |"
        for p in sorted(bronze_dir.iterdir())
        if p.is_file() and not p.name.endswith(".md")
    )
    source_rows = "\n".join(
        f"| {name} | {source} | {url} |" for name, source, url in sources
    )
    note_lines = "\n".join(f"- {note}" for note in notes)
    text = f"""# {title} — Source Provenance

Regenerated by `{script}` on {today}.

## Sources

| File(s) | Source | URL |
|---------|--------|-----|
{source_rows}

- **Retrieved**: {today} (UTC), scripted fetch (re-runnable; existing files
  are skipped, pass --force to re-download).
- **API key**: requests are authenticated with the `CENSUS_API_KEY` from the
  gitignored `.env`; the key is never embedded in files or URLs recorded here.
{note_lines}

## File Checksums

| File | SHA-256 |
|------|---------|
{checksum_rows}

Note: `_provenance.md` and `bronze-data-structure.md` are documentation
artifacts, excluded from ingestion.
"""
    (bronze_dir / "_provenance.md").write_text(text)

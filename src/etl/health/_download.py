"""Shared download + provenance helpers for the health bronze downloaders.

Every health sub_topic has one ``download.py`` (``--topics`` selects the
bronze directories it owns, ``--force`` re-downloads). They share this module
so the whole family has one pacing policy, one retrying request routine, one
streaming download, one personal-data stripping routine and one
``_provenance.md`` layout (the census PEP / immigration layout, plus a
per-file retrieval date and method).

Rules this module enforces (``src/etl/health/CLAUDE.md``):

- **Read-only and paced.** :func:`request` waits so that no host gets more
  than one request per :data:`MIN_INTERVAL_S` seconds, and requests are sent
  one at a time. It retries timeouts, connection errors, 429 and 5xx with
  backoff. It never works around a login, CAPTCHA, token or bot wall: a 401
  or 403 is raised, and the caller records a manual download instead.
- **Re-runnable.** :func:`download` skips a file already on disk unless
  ``force`` is set, and writes through a ``.part`` sibling so an interrupted
  run never leaves a truncated bronze file.
- **As served.** Files are written byte for byte, except where personal data
  must be stripped first (``docs/health-data-sources.md``, data-model
  decision 9): :func:`drop_csv_columns` and the JSON helpers do that and
  nothing else.
- **Retrieval date = file mtime.** :func:`write_provenance` reads each file's
  retrieval date from its modification time (UTC), so a re-run that skips
  existing files keeps their original dates. ``rclone copy`` preserves mtimes.
"""

from __future__ import annotations

import csv
import datetime as dt
import hashlib
import io
import logging
import time
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

import requests

logger = logging.getLogger(__name__)

BRONZE_ROOT = Path("data/bronze/health")

# An honest identity. Swap to BROWSER_HEADERS only for a publisher that
# rejects non-browser agents on a public file (never to pass a bot wall).
USER_AGENT = (
    "georgia-civic-data-bronze/1.0 (+https://georgiacivicdata.org; "
    "read-only public-data fetch, 1 request/second)"
)
BROWSER_HEADERS: dict[str, str] = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

MIN_INTERVAL_S = 1.0
TIMEOUT_S = 300
MAX_ATTEMPTS = 5
BACKOFF_BASE_S = 5.0
RETRYABLE_STATUS = frozenset({429, 500, 502, 503, 504})

_last_request_at: dict[str, float] = {}


def session(*, browser: bool = False) -> requests.Session:
    """A ``requests`` session with the health identity (or a browser one)."""
    s = requests.Session()
    s.headers.update(BROWSER_HEADERS if browser else {"User-Agent": USER_AGENT})
    return s


def _pace(url: str) -> None:
    host = urlparse(url).netloc
    wait = _last_request_at.get(host, 0.0) + MIN_INTERVAL_S - time.monotonic()
    if wait > 0:
        time.sleep(wait)
    _last_request_at[host] = time.monotonic()


def request(
    sess: requests.Session,
    method: str,
    url: str,
    *,
    timeout: float = TIMEOUT_S,
    attempts: int = MAX_ATTEMPTS,
    **kwargs,
) -> requests.Response:
    """Paced request with retries; raises on a final failure or any 4xx.

    ``stream=True`` may be passed through; the caller then owns the response.
    """
    last_exc: Exception | None = None
    for attempt in range(1, attempts + 1):
        _pace(url)
        try:
            resp = sess.request(method, url, timeout=timeout, **kwargs)
        except (requests.Timeout, requests.ConnectionError) as exc:
            last_exc = exc
            logger.warning(
                "%s %s: %s (attempt %d/%d)", method, url, exc, attempt, attempts
            )
        else:
            if resp.status_code in RETRYABLE_STATUS:
                last_exc = requests.HTTPError(f"HTTP {resp.status_code} for {url}")
                logger.warning(
                    "%s %s: HTTP %d (attempt %d/%d)",
                    method,
                    url,
                    resp.status_code,
                    attempt,
                    attempts,
                )
                resp.close()
            else:
                resp.raise_for_status()
                return resp
        if attempt < attempts:
            time.sleep(BACKOFF_BASE_S * 2 ** (attempt - 1))
    raise requests.HTTPError(
        f"{method} {url} failed after {attempts} attempts"
    ) from last_exc


def get(sess: requests.Session, url: str, **kwargs) -> requests.Response:
    """Paced, retrying GET."""
    return request(sess, "GET", url, **kwargs)


def download(
    sess: requests.Session,
    url: str,
    dest: Path,
    *,
    force: bool = False,
    params: dict | Sequence[tuple[str, str]] | None = None,
    transform: Callable[[bytes], bytes] | None = None,
    timeout: float = TIMEOUT_S,
) -> bool:
    """Download ``url`` to ``dest``; skip when it exists. Returns True if written.

    ``transform`` (personal-data stripping only) receives the whole body and
    returns the bytes to write; without it the body is streamed to disk.
    """
    if dest.exists() and dest.stat().st_size > 0 and not force:
        logger.info("exists, skipping: %s", dest)
        return False
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".part")
    try:
        with get(sess, url, params=params, stream=True, timeout=timeout) as resp:
            if transform is None:
                with tmp.open("wb") as fh:
                    for chunk in resp.iter_content(chunk_size=1 << 20):
                        fh.write(chunk)
            else:
                tmp.write_bytes(transform(resp.content))
        tmp.replace(dest)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise
    logger.info("downloaded %s (%.1f MB)", dest, dest.stat().st_size / 1024**2)
    return True


def write_bytes_atomic(dest: Path, data: bytes) -> None:
    """Write ``data`` to ``dest`` through a ``.part`` sibling."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".part")
    tmp.write_bytes(data)
    tmp.replace(dest)


# --- Socrata (data.cdc.gov) --------------------------------------------------

SOCRATA_ROOT = "https://data.cdc.gov"


def socrata_count(sess: requests.Session, dataset: str, where: str | None) -> int:
    """Row count of ``dataset`` matching ``where`` (SoQL)."""
    params = {"$select": "count(*) AS n"}
    if where:
        params["$where"] = where
    resp = get(sess, f"{SOCRATA_ROOT}/resource/{dataset}.json", params=params)
    return int(resp.json()[0]["n"])


def socrata_csv_url(dataset: str, where: str | None, limit: int) -> str:
    """The verbatim (unencoded) query URL recorded in provenance."""
    q = f"$limit={limit}&$order=:id"
    if where:
        q += f"&$where={where}"
    return f"{SOCRATA_ROOT}/resource/{dataset}.csv?{q}"


def socrata_csv(
    sess: requests.Session,
    dataset: str,
    dest: Path,
    *,
    where: str | None = None,
    force: bool = False,
) -> bool:
    """Save a Socrata dataset's matching rows as one CSV, as the API serves it.

    One request with ``$limit`` above the row count (checked first), ordered
    by ``:id`` so the file is stable; the row count is asserted afterwards.
    """
    if dest.exists() and dest.stat().st_size > 0 and not force:
        logger.info("exists, skipping: %s", dest)
        return False
    n = socrata_count(sess, dataset, where)
    limit = max(n + 1000, 1000)
    params = {"$limit": str(limit), "$order": ":id"}
    if where:
        params["$where"] = where
    written = download(
        sess, f"{SOCRATA_ROOT}/resource/{dataset}.csv", dest, force=True, params=params
    )
    with dest.open(encoding="utf-8", newline="") as fh:
        rows = sum(1 for _ in csv.reader(fh)) - 1
    if rows != n:
        dest.unlink()
        raise RuntimeError(f"{dataset}: expected {n} rows, got {rows}")
    logger.info("%s: %d rows", dataset, rows)
    return written


def socrata_csv_url_for(dest: Path, dataset: str, where: str | None) -> str:
    """The exact query URL :func:`socrata_csv` used for ``dest`` (from its rows)."""
    with dest.open(encoding="utf-8", newline="") as fh:
        rows = sum(1 for _ in csv.reader(fh)) - 1
    return socrata_csv_url(dataset, where, max(rows + 1000, 1000))


def socrata_metadata_url(dataset: str) -> str:
    """The Socrata view-metadata URL (columns, descriptions, update times)."""
    return f"{SOCRATA_ROOT}/api/views/{dataset}.json"


def socrata_metadata(
    sess: requests.Session, dataset: str, dest: Path, *, force: bool = False
) -> bool:
    """Save a dataset's Socrata metadata JSON as served (fails on non-JSON)."""
    if dest.exists() and dest.stat().st_size > 0 and not force:
        logger.info("exists, skipping: %s", dest)
        return False
    resp = get(sess, socrata_metadata_url(dataset))
    meta = resp.json()  # fail loudly on an HTML error page
    if meta.get("id") != dataset:
        raise RuntimeError(f"{dataset}: metadata id is {meta.get('id')!r}")
    write_bytes_atomic(dest, resp.content)
    return True


# --- personal-data stripping (data-model decision 9) -------------------------


def drop_csv_columns(
    src: Path | io.TextIOBase,
    dest: Path,
    columns: Iterable[str],
    *,
    encoding: str = "utf-8",
) -> list[str]:
    """Stream a CSV to ``dest`` without ``columns``; returns the columns dropped.

    Values are re-quoted minimally by the ``csv`` module; nothing else in a
    row changes. Raises if none of ``columns`` is present, so a renamed
    personal-data column is never silently kept.
    """
    drop = set(columns)
    fh = src.open(encoding=encoding, newline="") if isinstance(src, Path) else src
    tmp = dest.with_name(dest.name + ".part")
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        reader = csv.reader(fh)
        header = next(reader)
        keep = [i for i, name in enumerate(header) if name not in drop]
        dropped = [name for name in header if name in drop]
        if not dropped:
            raise ValueError(f"none of {sorted(drop)} found in header {header[:10]}...")
        with tmp.open("w", encoding=encoding, newline="") as out:
            writer = csv.writer(out, lineterminator="\n")
            writer.writerow([header[i] for i in keep])
            for row in reader:
                writer.writerow([row[i] for i in keep if i < len(row)])
        tmp.replace(dest)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise
    finally:
        if isinstance(src, Path):
            fh.close()
    return dropped


# --- checksums + provenance --------------------------------------------------


def sha256(path: Path) -> str:
    """Streaming SHA-256 of a file."""
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def data_files(bronze_dir: Path) -> list[Path]:
    """Every bronze data file under ``bronze_dir`` (recursive, no docs/partials)."""
    return sorted(
        p
        for p in bronze_dir.rglob("*")
        if p.is_file() and not p.name.endswith((".md", ".part"))
    )


def checksum_rows(bronze_dir: Path) -> str:
    """Markdown rows ``| relative/path | sha256 |`` for every data file."""
    return "\n".join(
        f"| {p.relative_to(bronze_dir).as_posix()} | {sha256(p)} |"
        for p in data_files(bronze_dir)
    )


def _mtime_date(path: Path) -> str:
    return dt.datetime.fromtimestamp(path.stat().st_mtime, dt.UTC).date().isoformat()


@dataclass(frozen=True)
class Source:
    """One row of the provenance sources table.

    ``files`` is a file name or a glob relative to the bronze directory;
    ``url`` must be key-free; ``method`` is e.g. "scripted fetch",
    "scripted fetch, Socrata API", or "manual download".
    """

    files: str
    description: str
    url: str
    method: str = "scripted fetch"


def write_provenance(
    bronze_dir: Path,
    *,
    topic: str,
    script: str,
    sources: Sequence[Source],
    landing_page: str,
    coverage: str,
    citation: str,
    notes: Iterable[str] = (),
) -> None:
    """Write ``_provenance.md`` (regenerated on every run).

    The Retrieved column gives the UTC modification date of the matching
    files (a range when a glob spans several dates).
    """
    rows = []
    for src in sources:
        matched = sorted(bronze_dir.glob(src.files))
        dates = sorted({_mtime_date(p) for p in matched})
        if not dates:
            retrieved = "not on disk"
        elif len(dates) == 1:
            retrieved = dates[0]
        else:
            retrieved = f"{dates[0]} to {dates[-1]}"
        rows.append(
            f"| {src.files} | {src.description} | {src.url} "
            f"| {retrieved} | {src.method} |"
        )
    note_lines = "".join(f"- {note}\n" for note in notes)
    text = f"""# {topic} — Source Provenance

Regenerated by `{script}` on {dt.datetime.now(dt.UTC).date().isoformat()}.

## Sources

| File(s) | Source | URL | Retrieved (UTC) | Method |
|---------|--------|-----|-----------------|--------|
{chr(10).join(rows)}

- **Listed on**: {landing_page}
- **Coverage**: {coverage}
- **Re-runnable**: existing files are skipped; pass `--force` to re-download.
- **Citation**: {citation}
{note_lines}
## File Checksums

| File | SHA-256 |
|------|---------|
{checksum_rows(bronze_dir)}

Note: `_provenance.md` and `bronze-data-structure.md` are documentation
artifacts, excluded from ingestion.
"""
    (bronze_dir / "_provenance.md").write_text(text)
    logger.info("wrote %s/_provenance.md", bronze_dir)


def parse_topics(arg: str | None, known: Sequence[str]) -> list[str]:
    """Resolve a ``--topics`` argument against the sub_topic's known ids."""
    if not arg:
        return list(known)
    wanted = [t.strip() for t in arg.split(",") if t.strip()]
    unknown = sorted(set(wanted) - set(known))
    if unknown:
        raise SystemExit(f"unknown topic(s): {unknown}; known: {list(known)}")
    return wanted


def today() -> str:
    """Today's UTC date, for dated snapshot file names."""
    return dt.datetime.now(dt.UTC).date().isoformat()

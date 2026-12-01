"""Shared download + provenance helpers for the immigration bronze downloaders.

Every immigration sub_topic has one ``download.py`` (``--topics`` selects the
bronze directories it owns). They share this module so the whole family has
one browser-identity policy, one streaming download routine, one checksum
routine, one Wayback Machine lookup, and one ``_provenance.md`` layout — the
layout ``src/etl/immigration/deportation_data/download.py`` established.

Publisher quirks handled here, so downloaders stay short:

- **Browser identity.** ice.gov, dol.gov, uscis.gov, and Box reject the
  default ``python-requests`` agent. :data:`BROWSER_HEADERS` is a full Chrome
  header set; :func:`session` applies it.
- **dol.gov's landing pages answer only over HTTP/2.** Its Akamai front end
  returns 403 to an HTTP/1.1 client for the HTML pages (the file URLs under
  ``/sites/dolgov/files/`` and ``/media/`` download normally). ``requests``
  cannot speak HTTP/2, so :func:`get_text` falls back to ``curl --http2`` for a
  page that 403s. That is the same public page with the same browser
  identity, not a CAPTCHA or rate-limit workaround.
- **Overwritten-in-place files.** Publishers that overwrite one URL each
  release (ICE's 287(g) sheet and detention workbook, the GDC monthly report,
  the FBI roster) get a **dated bronze filename** so a fixed checksum never
  covers changing content. The date is the file's own as-of/coverage date
  when the file states one, else the retrieval date; the downloader decides.
- **Wayback Machine.** :func:`wayback_captures` lists an URL's archived
  captures (one per distinct content digest) through the CDX API, and
  :func:`wayback_raw_url` builds the ``id_`` URL that returns the original
  bytes unmodified — the way to recover earlier releases of an overwritten
  file.

Every downloader stays idempotent: :func:`download` skips a file that already
exists unless ``force`` is set.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import logging
import shutil
import subprocess
import time
from collections.abc import Iterable, Sequence
from pathlib import Path

import requests

logger = logging.getLogger(__name__)

BRONZE_ROOT = Path("data/bronze/immigration")

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
)

# A complete Chrome navigation header set. dol.gov (Akamai) checks more than
# the User-Agent; the Sec-Fetch-* and sec-ch-ua headers are what let a plain
# client through on the file paths.
BROWSER_HEADERS: dict[str, str] = {
    "User-Agent": USER_AGENT,
    "Accept": (
        "text/html,application/xhtml+xml,application/xml;q=0.9,"
        "image/avif,image/webp,*/*;q=0.8"
    ),
    "Accept-Language": "en-US,en;q=0.9",
    "Upgrade-Insecure-Requests": "1",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
    "Sec-Fetch-User": "?1",
    "sec-ch-ua": '"Chromium";v="128", "Not;A=Brand";v="24", "Google Chrome";v="128"',
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": '"Windows"',
}

REQUEST_DELAY = 0.5  # politeness delay between downloads (seconds)
PAGE_TIMEOUT = 120
FILE_TIMEOUT = 900

WAYBACK_CDX = "https://web.archive.org/cdx/search/cdx"


def session() -> requests.Session:
    """A ``requests`` session carrying the browser header set."""
    s = requests.Session()
    s.headers.update(BROWSER_HEADERS)
    return s


def _curl_http2(url: str, timeout: int) -> str:
    """Fetch ``url`` over HTTP/2 with curl, same browser identity."""
    if shutil.which("curl") is None:
        raise RuntimeError("curl is not on PATH; cannot fall back to HTTP/2")
    cmd = ["curl", "-sS", "-L", "--http2", "--compressed", "--max-time", str(timeout)]
    for key, value in BROWSER_HEADERS.items():
        cmd += ["-H", f"{key}: {value}"]
    cmd += ["-w", "\n%{http_code}", url]
    out = subprocess.run(cmd, capture_output=True, text=True, check=True).stdout
    body, _, status = out.rpartition("\n")
    if status.strip() != "200":
        raise requests.HTTPError(f"HTTP {status.strip()} for {url} (curl --http2)")
    return body


def get_text(sess: requests.Session, url: str, *, timeout: int = PAGE_TIMEOUT) -> str:
    """GET a page's text; on a 403 retry once over HTTP/2 via curl.

    The retry exists for dol.gov's HTML pages (see the module docstring).
    Any other failure propagates.
    """
    resp = sess.get(url, timeout=timeout)
    if resp.status_code == 403:
        logger.info("403 from %s over HTTP/1.1; retrying over HTTP/2 via curl", url)
        return _curl_http2(url, timeout)
    resp.raise_for_status()
    return resp.text


def download(
    sess: requests.Session,
    url: str,
    dest: Path,
    *,
    force: bool = False,
    timeout: int = FILE_TIMEOUT,
) -> bool:
    """Stream ``url`` to ``dest``; skip when it exists. Returns True if in place.

    Writes to a ``.part`` sibling and renames on success so an interrupted
    download never leaves a truncated bronze file behind. Never raises on a
    transport failure: logs it and returns False so a multi-file downloader
    can finish the rest and report the failures together.
    """
    if dest.exists() and dest.stat().st_size > 0 and not force:
        logger.info("exists, skipping: %s", dest.name)
        return True
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    try:
        with sess.get(url, stream=True, timeout=timeout) as resp:
            resp.raise_for_status()
            with tmp.open("wb") as fh:
                for chunk in resp.iter_content(chunk_size=1 << 20):
                    fh.write(chunk)
        tmp.rename(dest)
    except requests.RequestException as exc:
        logger.error("download failed for %s: %s", url, exc)
        tmp.unlink(missing_ok=True)
        return False
    logger.info("downloaded %s (%.1f MB)", dest.name, dest.stat().st_size / 1024**2)
    time.sleep(REQUEST_DELAY)
    return True


def sha256(path: Path) -> str:
    """Streaming SHA-256 of a file (bronze files can be gigabytes)."""
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def checksum_rows(bronze_dir: Path) -> str:
    """Markdown table rows (``| file | sha256 |``) for every non-``.md`` file."""
    return "\n".join(
        f"| {p.name} | {sha256(p)} |"
        for p in sorted(bronze_dir.iterdir())
        if p.is_file() and not p.name.endswith(".md") and not p.name.endswith(".part")
    )


def wayback_captures(url: str, *, sess: requests.Session | None = None) -> list[dict]:
    """List Wayback Machine captures of ``url``, one per distinct content digest.

    Returns dicts with ``timestamp`` (``YYYYMMDDhhmmss``), ``statuscode``,
    ``mimetype``, ``digest``, ``length``, oldest first. Only 200 captures are
    returned; the CDX ``collapse=digest`` filter drops re-captures of
    identical bytes, so each row is a distinct release of the file.
    """
    sess = sess or session()
    params = {
        "url": url,
        "output": "json",
        "fl": "timestamp,statuscode,mimetype,digest,length",
        "filter": "statuscode:200",
        "collapse": "digest",
    }
    resp = sess.get(WAYBACK_CDX, params=params, timeout=PAGE_TIMEOUT)
    resp.raise_for_status()
    rows = resp.json() if resp.text.strip() else []
    if not rows:
        return []
    header, data = rows[0], rows[1:]
    return [dict(zip(header, row)) for row in data]


def wayback_raw_url(timestamp: str, url: str) -> str:
    """The ``id_`` form of a Wayback URL: the archived bytes, unmodified."""
    return f"https://web.archive.org/web/{timestamp}id_/{url}"


def write_provenance(
    bronze_dir: Path,
    *,
    topic: str,
    script: str,
    sources: Sequence[tuple[str, str, str]],
    landing_page: str,
    coverage: str,
    citation: str,
    release_stamp: str | None = None,
    notes: Iterable[str] = (),
) -> None:
    """Write ``_provenance.md`` in the DDP downloader's layout.

    Args:
        bronze_dir: The topic's bronze directory.
        topic: Topic id (heading identity).
        script: The ``src/etl/...`` module that regenerates the directory.
        sources: ``(file_or_glob, source_description, url)`` rows. URLs must
            be key-free — strip any API key before passing one here.
        landing_page: The page the files are listed on.
        coverage: The data's coverage window, in words.
        citation: One citation line.
        release_stamp: What the date in the bronze filenames means, when the
            publisher overwrites files in place. ``None`` when filenames are
            the publisher's own and stable.
        notes: Extra bullet lines appended under the sources block.
    """
    today = dt.date.today().isoformat()
    source_rows = "\n".join(
        f"| {name} | {source} | {url} |" for name, source, url in sources
    )
    stamp_line = f"- **Release stamp**: {release_stamp}\n" if release_stamp else ""
    note_lines = "".join(f"- {note}\n" for note in notes)
    text = f"""# {topic} — Source Provenance

Regenerated by `{script}` on {today}.

## Sources

| File(s) | Source | URL |
|---------|--------|-----|
{source_rows}

- **Listed on**: {landing_page}
- **Coverage**: {coverage}
- **Retrieved**: {today} (UTC), scripted fetch (re-runnable; existing files
  are skipped, pass `--force` to re-download).
{stamp_line}- **Citation**: {citation}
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

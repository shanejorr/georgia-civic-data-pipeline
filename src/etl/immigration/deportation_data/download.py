"""Download Deportation Data Project (DDP) bronze data for the immigration domain.

DDP obtains federal immigration data through FOIA litigation and publishes it in
two surfaces, both of which this script pulls:

1. **Processed data** — DDP's own lightly-processed tables, published as GitHub
   raw files and listed on the processed-data pages:

   - ICE arrests, detention *stints*, detention *stays*, and arrests joined
     with detention stays (``github.com/deportationdata/ice``), from
     https://deportationdata.org/data/processed/ice.html
   - EOIR immigration-court cases (``github.com/deportationdata/eoir``), from
     https://deportationdata.org/data/processed/eoir.html

   Parquet is chosen over the xlsx/dta/sav flavors DDP also offers.

2. **Original data** — the files exactly as ICE released them under FOIA, with
   no DDP processing, hosted as ZIP archives on UCLA Box and listed on
   https://deportationdata.org/data/ice.html. We pull detainers, encounters,
   and removals.

**URLs are never hardcoded.** DDP rewrites the download links on each release,
so every URL is read at run time from the JSON payload embedded in the page's
Quarto/reactable widgets. That payload also carries each dataset's coverage
window, record count, and column list, which land in ``_provenance.md``.

**Bronze filenames carry the release's data-end date** (e.g.
``ice_arrests_2026-08-06.parquet``). DDP overwrites its ``*-latest.parquet``
files in place on every release, so an undated bronze name would silently
change content under a fixed checksum. A dated name makes each release its own
immutable bronze artifact, and a new release lands as a new file that the
bronze-freshness gate flags as unanalyzed until ``/bronze-data-structure``
re-runs.

Individual-level caveat: the ICE and EOIR record-level tables are one row per
person-event, keyed by an anonymized A-number. They stay in bronze; gold must
aggregate before publishing.

3. **Direct-source topics** — DDP's smaller companion repositories, whose
   tables are not listed on a deportationdata.org page, plus the ICE
   publications they are built from. These are keyed in :data:`DIRECT_SOURCES`
   (topic id -> fetch function) rather than :data:`SOURCES`, because there is
   no page widget to read; the GitHub file's newest commit supplies the
   release stamp and the SHA recorded in ``_provenance.md``:

   - ``ice_287g_agreements`` — ``github.com/deportationdata/ice-287g``
     (``data/agencies.parquet``, ``data/agreements-sf.parquet``, the repo
     README) plus ICE's current 287(g) participating-agencies workbook, whose
     link is scraped from https://www.ice.gov/identify-and-arrest/287g (the
     file id changes on every update).
   - ``ice_facilities`` — ``github.com/deportationdata/ice-detention-facilities``
     ``data/facilities-augmented.parquet`` and
     ``github.com/deportationdata/ice-detention-management``
     ``data/facilities.parquet`` (both Git LFS, fetched through the
     ``media.githubusercontent.com`` mirror) plus ICE's newest fiscal-year
     detention-statistics workbook, scraped from
     https://www.ice.gov/detain/detention-management.

   - ``aclu_2012_2023`` — the 2012–2023 ACLU-linked ICE release (ACLU IRP v.
     ICE; coverage 2011-10-01 to 2023-09-30), listed on the original-data
     page under "Linked data from 2012-2023" as four rows — arrests,
     detentions, removals, and risk classification assessment decisions —
     each an original-file ZIP on UCLA Box. The rows are found by their
     coverage window (:data:`ACLU_WINDOW`), never by URL; each archive is
     fetched alone, flattened under a ``2023-09-30_{family}_`` prefix, and
     deleted, with its SHA-256 and member map recorded. **Staging only**: it
     is kept apart from the served ``ice_*`` topics (its identifiers do not
     link to the current release, and it overlaps it for Oct 2022 – Sep 2023).

   A future direct-source topic is added by writing one more ``fetch_*``
   function and registering it in :data:`DIRECT_SOURCES`; nothing in the
   page-driven path changes.

Bronze outputs (one directory per topic under
``data/bronze/immigration/deportation_data/``)::

    ice_arrests/                        ice_detainers/
    ice_detention_stints/               ice_encounters/
    ice_detention_stays/                ice_removals/
    ice_arrests_with_detention_stays/   eoir_cases/
    ice_287g_agreements/                ice_facilities/
    aclu_2012_2023/

Existing files are never re-downloaded. ``--force`` re-fetches; note that a
re-fetch invalidates the checksum table in ``bronze-data-structure.md``, so
re-run ``/bronze-data-structure`` for any topic touched that way.

Usage::

    uv run python -m src.etl.immigration.deportation_data.download
    uv run python -m src.etl.immigration.deportation_data.download \
        --topics ice_arrests,eoir_cases
    uv run python -m src.etl.immigration.deportation_data.download \
        --topics ice_287g_agreements,ice_facilities
    uv run python -m src.etl.immigration.deportation_data.download \
        --topics aclu_2012_2023          # 2.6 GB of archives; run alone
    uv run python -m src.etl.immigration.deportation_data.download --force
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import html as html_lib
import json
import logging
import re
import time
import zipfile
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

import requests

from src.etl.immigration import _download as shared

logger = logging.getLogger(__name__)

BRONZE_ROOT = Path("data/bronze/immigration/deportation_data")

PROCESSED_ICE_URL = "https://deportationdata.org/data/processed/ice.html"
PROCESSED_EOIR_URL = "https://deportationdata.org/data/processed/eoir.html"
ORIGINAL_ICE_URL = "https://deportationdata.org/data/ice.html"

ICE_CODEBOOK_URL = "https://deportationdata.org/docs/ice/codebook.html"
EOIR_CODEBOOK_URL = "https://deportationdata.org/docs/eoir/codebook-processed.html"

# Box and GitHub both reject the default python-requests agent on some paths.
USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126 Safari/537.36"
)
REQUEST_DELAY = 0.5  # politeness delay between downloads (seconds)

# Quarto embeds each reactable's data as a JSON <script> block.
_WIDGET_RE = re.compile(
    r'<script type="application/json" data-for="(htmlwidget-[a-f0-9]+)">(.*?)</script>',
    re.S,
)
_TAG_RE = re.compile(r"<[^>]+>")


@dataclass(frozen=True)
class Source:
    """One bronze topic and how to find its file on a DDP page.

    Attributes:
        topic: Bronze topic id (also the directory name).
        page_url: DDP page listing the dataset.
        row_type: The page table's "Type" label, tag-stripped and lowercased.
        link_column: Which page column holds the download — "Processed"
            (DDP's own tables) or "Original" (ICE's FOIA release as-is).
        file_format: Preferred format among those the row offers.
        codebook_url: Codebook page archived alongside the data.
        codebook_file: Filename for the archived codebook. DDP's own basenames
            (``codebook.html``) do not say which agency they document.
        unzip: Extract the archive and discard it (originals ship as ZIPs).
    """

    topic: str
    page_url: str
    row_type: str
    link_column: str
    file_format: str
    codebook_url: str
    codebook_file: str
    unzip: bool = False


SOURCES: tuple[Source, ...] = (
    # --- DDP-processed tables (parquet on GitHub) ---
    Source(
        topic="ice_arrests",
        page_url=PROCESSED_ICE_URL,
        row_type="arrests",
        link_column="Processed",
        file_format="parquet",
        codebook_url=ICE_CODEBOOK_URL,
        codebook_file="ddp_ice_codebook.html",
    ),
    Source(
        topic="ice_detention_stints",
        page_url=PROCESSED_ICE_URL,
        row_type="detention stints",
        link_column="Processed",
        file_format="parquet",
        codebook_url=ICE_CODEBOOK_URL,
        codebook_file="ddp_ice_codebook.html",
    ),
    Source(
        topic="ice_detention_stays",
        page_url=PROCESSED_ICE_URL,
        row_type="detention stays",
        link_column="Processed",
        file_format="parquet",
        codebook_url=ICE_CODEBOOK_URL,
        codebook_file="ddp_ice_codebook.html",
    ),
    Source(
        topic="ice_arrests_with_detention_stays",
        page_url=PROCESSED_ICE_URL,
        row_type="arrests joined with detention stays",
        link_column="Processed",
        file_format="parquet",
        codebook_url=ICE_CODEBOOK_URL,
        codebook_file="ddp_ice_codebook.html",
    ),
    Source(
        topic="eoir_cases",
        page_url=PROCESSED_EOIR_URL,
        row_type="cases",
        link_column="Processed",
        file_format="parquet",
        codebook_url=EOIR_CODEBOOK_URL,
        codebook_file="ddp_eoir_codebook.html",
    ),
    # --- Original ICE FOIA releases (ZIPs on UCLA Box) ---
    Source(
        topic="ice_detainers",
        page_url=ORIGINAL_ICE_URL,
        row_type="detainers",
        link_column="Original",
        file_format="zip",
        codebook_url=ICE_CODEBOOK_URL,
        codebook_file="ddp_ice_codebook.html",
        unzip=True,
    ),
    Source(
        topic="ice_encounters",
        page_url=ORIGINAL_ICE_URL,
        row_type="encounters",
        link_column="Original",
        file_format="zip",
        codebook_url=ICE_CODEBOOK_URL,
        codebook_file="ddp_ice_codebook.html",
        unzip=True,
    ),
    Source(
        topic="ice_removals",
        page_url=ORIGINAL_ICE_URL,
        row_type="removals",
        link_column="Original",
        file_format="zip",
        codebook_url=ICE_CODEBOOK_URL,
        codebook_file="ddp_ice_codebook.html",
        unzip=True,
    ),
)


@dataclass
class Release:
    """The page row describing the newest release of one dataset."""

    url: str
    start: str
    end: str
    records: str
    columns: list[str] = field(default_factory=list)
    size_hint: str = ""


def _session() -> requests.Session:
    s = requests.Session()
    s.headers["User-Agent"] = USER_AGENT
    return s


def _strip_tags(value: str) -> str:
    """Normalize a page label: drop markup, collapse whitespace, lowercase.

    DDP marks up the labels (``Detention <b>stints</b>``), so tag removal
    leaves double spaces that must be collapsed before comparing.
    """
    return " ".join(_TAG_RE.sub(" ", value).replace("\xa0", " ").split()).lower()


def _widget_tables(html: str) -> list[dict[str, list]]:
    """Return every reactable payload on the page as a column->values dict."""
    tables = []
    for match in _WIDGET_RE.finditer(html):
        try:
            payload = json.loads(match.group(2))
        except json.JSONDecodeError:
            continue
        data = payload.get("x", {}).get("tag", {}).get("attribs", {}).get("data")
        if isinstance(data, dict) and data:
            tables.append(data)
    return tables


def _pick_link(cell: object, file_format: str) -> tuple[str, str] | None:
    """Pull (url, size_hint) for ``file_format`` out of a page link cell.

    A cell is either a single ``[url, size, ext]`` triple or a list of them.
    """
    if not isinstance(cell, list) or not cell:
        return None
    entries = cell if isinstance(cell[0], list) else [cell]
    for entry in entries:
        if not isinstance(entry, list) or len(entry) < 3:
            continue
        url, size, ext = entry[0], entry[1], entry[2]
        if isinstance(url, str) and str(ext).lower() == file_format:
            return url, str(size or "")
    return None


def find_release(html: str, source: Source) -> Release:
    """Find the newest release row for ``source`` anywhere on its page.

    DDP's pages carry several tables — the current release, superseded
    historical releases, and a full release archive — all with the same shape.
    Rather than pinning a widget id (they change on every site rebuild), scan
    every table and keep the matching row with the latest coverage end date.
    """
    best: Release | None = None
    for table in _widget_tables(html):
        types = table.get("Type")
        links = table.get(source.link_column)
        if not isinstance(types, list) or not isinstance(links, list):
            continue
        for i, raw_type in enumerate(types):
            if _strip_tags(str(raw_type)) != source.row_type:
                continue
            picked = _pick_link(links[i], source.file_format)
            if picked is None:
                continue
            url, size_hint = picked
            end = str(table.get("End", [""] * len(types))[i] or "")
            if best is not None and end <= best.end:
                continue
            column_names = table.get("column_names", [None] * len(types))[i]
            best = Release(
                url=url,
                start=str(table.get("Start", [""] * len(types))[i] or ""),
                end=end,
                records=str(table.get("Records", [""] * len(types))[i] or ""),
                columns=(
                    list(column_names["column_name"])
                    if isinstance(column_names, dict)
                    else []
                ),
                size_hint=size_hint,
            )
    if best is None:
        raise RuntimeError(
            f"No '{source.row_type}' row with a {source.file_format} "
            f"{source.link_column.lower()} link found on {source.page_url} — "
            "the page layout may have changed."
        )
    return best


def _download(session: requests.Session, url: str, dest: Path, force: bool) -> bool:
    """Stream ``url`` to ``dest``. Returns True if the file is in place."""
    if dest.exists() and dest.stat().st_size > 0 and not force:
        logger.info("exists, skipping: %s", dest.name)
        return True
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    try:
        with session.get(url, stream=True, timeout=600) as resp:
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


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _extract(archive: Path, stamp: str) -> list[tuple[str, str]]:
    """Flatten ``archive`` into its directory and delete it.

    Returns ``(member_name, written_name)`` pairs. Member basenames are
    prefixed with the release date so the bronze filename records which FOIA
    release produced it, the same way the processed parquet names do.
    """
    written: list[tuple[str, str]] = []
    with zipfile.ZipFile(archive) as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            member = Path(info.filename).name
            if not member or member.startswith("."):
                continue
            out = archive.parent / f"{stamp}_{member}"
            with zf.open(info) as src, out.open("wb") as dst:
                while chunk := src.read(1 << 20):
                    dst.write(chunk)
            logger.info(
                "extracted %s (%.1f MB)", out.name, out.stat().st_size / 1024**2
            )
            written.append((info.filename, out.name))
    archive.unlink()
    return written


def _write_provenance(
    bronze_dir: Path,
    source: Source,
    release: Release,
    data_file: str,
    archive_sha: str | None,
    extracted: list[tuple[str, str]],
) -> None:
    today = dt.date.today().isoformat()
    checksum_rows = "\n".join(
        f"| {p.name} | {_sha256(p)} |"
        for p in sorted(bronze_dir.iterdir())
        if p.is_file() and not p.name.endswith(".md")
    )
    flavor = (
        "as released by ICE under FOIA, with no Deportation Data Project processing"
        if source.link_column == "Original"
        else "lightly processed by the Deportation Data Project"
    )
    extra: list[str] = []
    if archive_sha:
        extra.append(
            f"- **Source archive**: `{data_file}` (SHA-256 `{archive_sha}`), "
            "extracted and then deleted — only the extracted members are kept "
            "in bronze. The checksums below cover the extracted files."
        )
    if extracted:
        members = ", ".join(f"`{orig}` -> `{new}`" for orig, new in extracted)
        extra.append(f"- **Archive members**: {members}")
    if release.columns:
        extra.append(
            f"- **Columns advertised by the source page** ({len(release.columns)}): "
            + ", ".join(f"`{c}`" for c in release.columns)
        )
    extra_lines = "\n".join(extra)

    source_rows = "\n".join(
        [
            f"| {data_file} | Deportation Data Project — {source.row_type} "
            f"({flavor}) | {release.url} |",
            f"| {source.codebook_file} | DDP codebook (archived page) | "
            f"{source.codebook_url} |",
        ]
    )

    text = f"""# {source.topic} — Source Provenance

Regenerated by `src/etl/immigration/deportation_data/download.py` on {today}.

## Sources

| File(s) | Source | URL |
|---------|--------|-----|
{source_rows}

- **Listed on**: {source.page_url}
- **Coverage**: {release.start or "unknown"} to {release.end or "unknown"}
- **Records (per source page)**: {release.records or "unknown"}
- **Retrieved**: {today} (UTC), scripted fetch (re-runnable; existing files
  are skipped, pass `--force` to re-download).
- **Release stamp**: bronze filenames carry `{release.end}`, the coverage end
  date of this release. DDP overwrites its published files in place on each
  release, so the date is what makes a bronze file immutable.
- **Citation**: government data provided by ICE/EOIR in response to a FOIA
  request, processed by the Deportation Data Project, and analyzed by Georgia
  Civic Data.
{extra_lines}

## File Checksums

| File | SHA-256 |
|------|---------|
{checksum_rows}

Note: `_provenance.md` and `bronze-data-structure.md` are documentation
artifacts, excluded from ingestion.
"""
    (bronze_dir / "_provenance.md").write_text(text)
    logger.info("wrote %s/_provenance.md", bronze_dir)


def fetch(session: requests.Session, source: Source, pages: dict, force: bool) -> bool:
    """Download one topic's bronze file(s), codebook, and provenance."""
    release = find_release(pages[source.page_url], source)
    stamp = release.end or dt.date.today().isoformat()
    bronze_dir = BRONZE_ROOT / source.topic
    bronze_dir.mkdir(parents=True, exist_ok=True)

    data_file = f"{source.topic}_{stamp}.{source.file_format}"
    dest = bronze_dir / data_file
    already_extracted = source.unzip and any(
        p.name.startswith(f"{stamp}_") for p in bronze_dir.iterdir()
    )
    if already_extracted and not force:
        logger.info(
            "%s: already extracted for release %s, skipping", source.topic, stamp
        )
    elif not _download(session, release.url, dest, force):
        return False

    archive_sha: str | None = None
    extracted: list[tuple[str, str]] = []
    if source.unzip and dest.exists():
        archive_sha = _sha256(dest)
        extracted = _extract(dest, stamp)

    codebook = bronze_dir / source.codebook_file
    _download(session, source.codebook_url, codebook, force)

    _write_provenance(bronze_dir, source, release, data_file, archive_sha, extracted)
    return True


# ---------------------------------------------------------------------------
# Direct-source topics: DDP companion repos on GitHub + the ICE files behind them
# ---------------------------------------------------------------------------

GITHUB_API = "https://api.github.com"
GITHUB_RAW = "https://raw.githubusercontent.com"
GITHUB_MEDIA = "https://media.githubusercontent.com/media"  # Git LFS mirror
GITHUB_BRANCH = "main"

ICE_287G_PAGE = "https://www.ice.gov/identify-and-arrest/287g"
ICE_DETENTION_PAGE = "https://www.ice.gov/detain/detention-management"

DDP_CITATION = (
    "government data published by ICE, compiled by the Deportation Data Project, "
    "and analyzed by Georgia Civic Data."
)

_LFS_POINTER_PREFIX = b"version https://git-lfs.github.com/spec/"
_PARQUET_MAGIC = b"PAR1"
_ANCHOR_RE = re.compile(r'<a\b[^>]*\bhref="([^"]+)"[^>]*>(.*?)</a>', re.S | re.I)
_MDY_RE = re.compile(r"(\d{2})(\d{2})(\d{4})")  # ICE's MMDDYYYY filename stamp


@dataclass(frozen=True)
class GithubFile:
    """One file in a DDP GitHub repository to archive under a dated name.

    Attributes:
        repo: ``owner/name``.
        path: Path inside the repo on :data:`GITHUB_BRANCH`.
        bronze_stem: Bronze basename prefix; the newest commit date touching
            ``path`` is appended (``{stem}_{YYYY-MM-DD}{suffix}``).
        suffix: Bronze extension. Defaults to the repo file's own. The
            ice-287g README is saved as ``.txt`` because this repo's tooling
            treats ``.md`` files in a bronze directory as its own
            documentation and leaves them out of every checksum table.
        description: Source column of the provenance table.
    """

    repo: str
    path: str
    bronze_stem: str
    description: str
    suffix: str | None = None


@dataclass
class ArchivedFile:
    """A bronze file plus what the provenance must say about it."""

    name: str
    description: str
    url: str
    note: str = ""


def _github_last_commit(
    sess: requests.Session, repo: str, path: str
) -> tuple[str, str]:
    """``(sha, YYYY-MM-DD)`` of the newest commit touching ``path``.

    The date is the committer date in UTC, exactly as the API reports it — a
    reproducible stamp, even when DDP's commit message names the previous
    Eastern-time day.
    """
    resp = sess.get(
        f"{GITHUB_API}/repos/{repo}/commits",
        params={"path": path, "per_page": 1, "sha": GITHUB_BRANCH},
        headers={"Accept": "application/vnd.github+json"},
        timeout=shared.PAGE_TIMEOUT,
    )
    resp.raise_for_status()
    commits = resp.json()
    if not commits:
        raise RuntimeError(f"no commit touches {path} in {repo}@{GITHUB_BRANCH}")
    commit = commits[0]
    return commit["sha"], commit["commit"]["committer"]["date"][:10]


def _starts_with(path: Path, prefix: bytes) -> bool:
    with path.open("rb") as fh:
        return fh.read(len(prefix)) == prefix


def _fetch_github_file(
    sess: requests.Session, gf: GithubFile, bronze_dir: Path, force: bool
) -> ArchivedFile | None:
    """Archive ``gf`` under its commit-dated name; resolve Git LFS pointers.

    The raw endpoint returns the committed bytes, which for an LFS-tracked
    file is a small text pointer rather than the data. When that happens the
    pointer is discarded and the file re-fetched from GitHub's LFS media
    mirror. A ``.parquet`` file is finally checked for the ``PAR1`` magic so a
    truncated or HTML-error body can never land in bronze.
    """
    sha, stamp = _github_last_commit(sess, gf.repo, gf.path)
    suffix = gf.suffix or Path(gf.path).suffix
    dest = bronze_dir / f"{gf.bronze_stem}_{stamp}{suffix}"
    raw_url = f"{GITHUB_RAW}/{gf.repo}/{GITHUB_BRANCH}/{gf.path}"
    media_url = f"{GITHUB_MEDIA}/{gf.repo}/{GITHUB_BRANCH}/{gf.path}"
    url = raw_url
    via_lfs = False
    if not (dest.exists() and dest.stat().st_size > 0 and not force):
        if not shared.download(sess, raw_url, dest, force=force):
            return None
        if _starts_with(dest, _LFS_POINTER_PREFIX):
            logger.info(
                "%s is a Git LFS pointer; fetching from the LFS mirror", dest.name
            )
            dest.unlink()
            if not shared.download(sess, media_url, dest, force=True):
                return None
            via_lfs = True
    elif _starts_with(dest, _LFS_POINTER_PREFIX):
        raise RuntimeError(f"{dest} is a Git LFS pointer, not data — delete and re-run")
    else:
        logger.info("exists, skipping: %s", dest.name)
    if suffix == ".parquet" and not _starts_with(dest, _PARQUET_MAGIC):
        dest.unlink()
        raise RuntimeError(f"{dest.name} did not start with the PAR1 parquet magic")
    if via_lfs:
        url = media_url
    note = (
        f"`{dest.name}` = `{gf.repo}` `{gf.path}` at commit `{sha}` "
        f"(committed {stamp} UTC; the newest commit touching the file)"
        + (", fetched through the Git LFS media mirror" if via_lfs else "")
    )
    return ArchivedFile(dest.name, gf.description, url, note)


def _page_anchors(html: str) -> list[tuple[str, str]]:
    """``(href, visible text)`` for every anchor on an HTML page."""
    out = []
    for match in _ANCHOR_RE.finditer(html):
        href = html_lib.unescape(match.group(1)).strip()
        text = " ".join(html_lib.unescape(_TAG_RE.sub(" ", match.group(2))).split())
        out.append((href, text))
    return out


def _content_disposition_name(sess: requests.Session, url: str) -> str | None:
    """The filename ice.gov announces for a file-download URL, if any."""
    try:
        resp = sess.head(url, allow_redirects=True, timeout=shared.PAGE_TIMEOUT)
    except requests.RequestException:
        return None
    match = re.search(
        r'filename\*?="?([^";]+)"?', resp.headers.get("Content-Disposition", "")
    )
    return match.group(1).strip() if match else None


def _dated_bronze_name(
    publisher_name: str | None, fallback_stem: str, suffix: str
) -> str:
    """Bronze name for a file ICE overwrites in place at a fixed URL.

    ICE stamps most of these files with its own ``MMDDYYYY`` date
    (``ParticipatingAgencies09212026pm.xlsx``, ``FY26_detentionStats07202026.xlsx``).
    When the publisher's filename carries that stamp it is kept verbatim — it
    is the publisher's own release date, and the am/mid/pm token orders
    same-day releases. Otherwise the retrieval date is appended to
    ``fallback_stem`` so a later re-fetch never overwrites an earlier capture.
    """
    if publisher_name and _MDY_RE.search(Path(publisher_name).stem):
        return Path(publisher_name).name
    return f"{fallback_stem}_{dt.date.today().isoformat()}{suffix}"


def _publisher_stamp(name: str) -> str | None:
    """ISO date parsed from an ICE ``MMDDYYYY`` filename stamp, if present."""
    match = _MDY_RE.search(Path(name).stem)
    if not match:
        return None
    month, day, year = match.groups()
    try:
        return dt.date(int(year), int(month), int(day)).isoformat()
    except ValueError:
        return None


def _download_snapshot(
    sess: requests.Session, url: str, dest: Path, force: bool
) -> bool:
    """Download ``url`` to ``dest`` unless an identical earlier capture exists.

    For a retrieval-dated fallback name, a re-run on another day would add a
    byte-identical copy under a new date. Compare against the newest existing
    sibling with the same stem prefix and drop the duplicate.
    """
    if dest.exists() and dest.stat().st_size > 0 and not force:
        logger.info("exists, skipping: %s", dest.name)
        return True
    tmp_dest = dest.with_name(dest.name + ".new")
    if not shared.download(sess, url, tmp_dest, force=True):
        return False
    new_sha = shared.sha256(tmp_dest)
    stem = dest.name.rsplit("_", 1)[0]
    for sibling in sorted(dest.parent.glob(f"{stem}_*{dest.suffix}"), reverse=True):
        if sibling != dest and shared.sha256(sibling) == new_sha:
            logger.info(
                "%s is byte-identical to %s; not adding a duplicate capture",
                dest.name,
                sibling.name,
            )
            tmp_dest.unlink()
            return True
    tmp_dest.rename(dest)
    return True


def fetch_ice_287g_agreements(sess: requests.Session, force: bool) -> bool:
    """``ice_287g_agreements``: DDP's 287(g) tables + ICE's agencies sheet."""
    topic = "ice_287g_agreements"
    bronze_dir = BRONZE_ROOT / topic
    bronze_dir.mkdir(parents=True, exist_ok=True)
    archived: list[ArchivedFile] = []

    github_files = (
        GithubFile(
            repo="deportationdata/ice-287g",
            path="data/agencies.parquet",
            bronze_stem="ice_287g_agencies",
            description=(
                "Deportation Data Project — one row per 287(g) agency across "
                "every era since 2002 (listing windows, signing dates, models, "
                "county FIPS)"
            ),
        ),
        GithubFile(
            repo="deportationdata/ice-287g",
            path="data/agreements-sf.parquet",
            bronze_stem="ice_287g_agreements_sf",
            description=(
                "Deportation Data Project — one row per signed 287(g) agreement "
                "with status, ORI9, FIPS codes and matched geometry (GeoParquet, "
                "GDAL native GEOMETRY type)"
            ),
        ),
        GithubFile(
            repo="deportationdata/ice-287g",
            path="README.md",
            bronze_stem="ddp_ice_287g_readme",
            suffix=".txt",
            description=(
                "Deportation Data Project — ice-287g repository README (the "
                "dataset's codebook: identity rules, status semantics, columns), "
                "saved verbatim with a .txt extension"
            ),
        ),
    )
    for gf in github_files:
        item = _fetch_github_file(sess, gf, bronze_dir, force)
        if item is None:
            return False
        archived.append(item)

    # ICE's own participating-agencies workbook. The file id in the URL changes
    # with every update, so the link is read from the 287(g) page each run. A
    # pending-agencies sheet, if the page ever offers one, is saved the same way.
    page = shared.get_text(sess, ICE_287G_PAGE)
    sheet_links = [
        (href, text)
        for href, text in _page_anchors(page)
        if "agencies" in text.lower()
        and ("participating" in text.lower() or "pending" in text.lower())
    ]
    if not sheet_links:
        raise RuntimeError(
            f"no participating/pending agencies link found on {ICE_287G_PAGE} — "
            "the page layout may have changed"
        )
    for href, text in sheet_links:
        url = href if href.startswith("http") else f"https://www.ice.gov{href}"
        kind = "pending" if "pending" in text.lower() else "participating"
        publisher_name = _content_disposition_name(sess, url)
        name = _dated_bronze_name(publisher_name, f"ice_287g_{kind}_agencies", ".xlsx")
        if not _download_snapshot(sess, url, bronze_dir / name, force):
            return False
        stamp = _publisher_stamp(name)
        archived.append(
            ArchivedFile(
                name,
                f"ICE — 287(g) {kind} agencies workbook (link text: “{text}”)",
                url,
                (
                    f"`{name}` is ICE's own filename (served as "
                    f"`{publisher_name}`); its `MMDDYYYY` stamp is ICE's "
                    f"release date, {stamp}"
                    + (
                        " (the `am`/`mid`/`pm` token orders same-day releases)"
                        if re.search(r"\d(am|mid|pm)$", Path(name).stem)
                        else ""
                    )
                    if stamp
                    else f"`{name}` carries the retrieval date — ICE served the "
                    f"file as `{publisher_name}` with no date of its own"
                ),
            )
        )

    shared.write_provenance(
        bronze_dir,
        topic=topic,
        script="src/etl/immigration/deportation_data/download.py",
        sources=[(a.name, a.description, a.url) for a in archived],
        landing_page=(
            f"https://github.com/deportationdata/ice-287g (DDP tables) and "
            f"{ICE_287G_PAGE} (ICE workbook)"
        ),
        coverage=(
            "DDP agencies/agreements: every 287(g) agreement ICE has listed since "
            "2002 (signing dates 2002-07-02 onward), reconstructed from every "
            "archived ICE participating-agencies list plus ICE/DHS OIG records "
            "for the pre-spreadsheet era. ICE workbook: the agreements active on "
            "its release date only."
        ),
        citation=DDP_CITATION,
        release_stamp=(
            "DDP files carry the UTC date of the newest GitHub commit touching "
            "the file (GitHub overwrites `data/*.parquet` in place on every "
            "weekly rebuild); the ICE workbook keeps ICE's own dated filename. "
            "See the per-file notes."
        ),
        notes=[a.note for a in archived if a.note]
        + [
            "GitHub raw URLs returned the parquet bytes directly (the ice-287g "
            "repo tracks only PDFs, HTML, XLSX and shapefiles in Git LFS); every "
            "`.parquet` was verified to start with the `PAR1` magic.",
            "The ice-287g README describes `data/agreements.parquet`; the "
            "shipped file is `data/agreements-sf.parquet` (same table, GeoParquet).",
            "License: the ice-287g repository is CC0-1.0.",
        ],
    )
    return True


def _latest_detention_workbook(html: str) -> tuple[str, str]:
    """``(url, link text)`` of the newest fiscal-year detention-statistics workbook.

    The page lists one workbook per fiscal year (``FY26_detentionStats07202026.xlsx``,
    ``FY25_detentionStats.xlsx``, …). Pick the highest fiscal year; within it an
    undated name is the locked year-end file and outranks any dated YTD file,
    and among dated files the latest ``MMDDYYYY`` stamp wins.
    """
    best: tuple[tuple[int, int, str], str, str] | None = None
    for href, text in _page_anchors(html):
        match = re.search(
            r"/doclib/detention/FY(\d{2})[_-]detention[Ss]tats(\d{8})?\.xlsx$", href
        )
        if not match:
            continue
        fy = int(match.group(1))
        stamp = _publisher_stamp(href.rsplit("/", 1)[-1]) if match.group(2) else None
        rank = (fy, 1 if stamp is None else 0, stamp or "")
        if best is None or rank > best[0]:
            url = href if href.startswith("http") else f"https://www.ice.gov{href}"
            best = (rank, url, text)
    if best is None:
        raise RuntimeError(
            f"no FY detention-statistics workbook link found on {ICE_DETENTION_PAGE}"
        )
    return best[1], best[2]


def fetch_ice_facilities(sess: requests.Session, force: bool) -> bool:
    """``ice_facilities``: DDP facility tables + ICE's newest detention workbook."""
    topic = "ice_facilities"
    bronze_dir = BRONZE_ROOT / topic
    bronze_dir.mkdir(parents=True, exist_ok=True)
    archived: list[ArchivedFile] = []

    github_files = (
        GithubFile(
            repo="deportationdata/ice-detention-facilities",
            path="data/facilities-augmented.parquet",
            bronze_stem="ice_facilities_augmented",
            description=(
                "Deportation Data Project — one row per ICE detention facility "
                "code (DETLOC) with address, county FIPS, CBSA, type, "
                "coordinates, federal court district and field office"
            ),
        ),
        GithubFile(
            repo="deportationdata/ice-detention-management",
            path="data/facilities.parquet",
            bronze_stem="ice_detention_management_facilities",
            description=(
                "Deportation Data Project — the Facilities sheet of every ICE "
                "detention-statistics workbook since FY2019, parsed into one "
                "long table (one row per facility per workbook release)"
            ),
        ),
    )
    for gf in github_files:
        item = _fetch_github_file(sess, gf, bronze_dir, force)
        if item is None:
            return False
        archived.append(item)

    page = shared.get_text(sess, ICE_DETENTION_PAGE)
    url, text = _latest_detention_workbook(page)
    publisher_name = url.rsplit("/", 1)[-1]
    name = _dated_bronze_name(publisher_name, Path(publisher_name).stem, ".xlsx")
    if not _download_snapshot(sess, url, bronze_dir / name, force):
        return False
    stamp = _publisher_stamp(name)
    archived.append(
        ArchivedFile(
            name,
            f"ICE — fiscal-year detention statistics workbook (link text: “{text}”)",
            url,
            (
                f"`{name}` is ICE's own filename; its `MMDDYYYY` stamp is ICE's "
                f"release date, {stamp}. The Facilities sheet states its own "
                "data-pull date in its header."
                if stamp
                else f"`{name}` carries the retrieval date — ICE's undated "
                f"filename `{publisher_name}` is its locked year-end file"
            ),
        )
    )

    shared.write_provenance(
        bronze_dir,
        topic=topic,
        script="src/etl/immigration/deportation_data/download.py",
        sources=[(a.name, a.description, a.url) for a in archived],
        landing_page=(
            "https://github.com/deportationdata/ice-detention-facilities and "
            "https://github.com/deportationdata/ice-detention-management (DDP "
            f"tables); {ICE_DETENTION_PAGE} (ICE workbook)"
        ),
        coverage=(
            "facilities-augmented: every facility code appearing in ICE's FOIA "
            "detention records, ICE's website, FOIA facility lists and the "
            "detention-statistics workbooks (a snapshot, no time axis). "
            "detention-management facilities: one row per facility per ICE "
            "workbook release, FY2019 through the newest workbook. ICE workbook: "
            "the current fiscal year to date."
        ),
        citation=DDP_CITATION,
        release_stamp=(
            "DDP files carry the UTC date of the newest GitHub commit touching "
            "the file (both repos rebuild their `data/` in place); the ICE "
            "workbook keeps ICE's own dated filename. See the per-file notes."
        ),
        notes=[a.note for a in archived if a.note]
        + [
            "Both DDP parquet files are Git LFS objects (`data/**` in "
            "ice-detention-facilities, `*.parquet` in ice-detention-management); "
            "the raw endpoint returns a pointer, so they were fetched from the "
            "LFS media mirror and verified to start with the `PAR1` magic.",
            "Neither repository has a README or codebook at `main` (GitHub's "
            "readme endpoint returns 404 for both), and deportationdata.org has "
            "no documentation page for these tables, so no codebook is archived.",
        ],
    )
    return True


# ---------------------------------------------------------------------------
# The 2012–2023 ACLU-linked ICE release (four original-file archives)
# ---------------------------------------------------------------------------

ACLU_TOPIC = "aclu_2012_2023"
# The release is identified on the original-data page by its coverage window,
# never by a URL: DDP rewrites the Box links, and the page's other tables
# (the current release, the historical archive) share the same column shape.
ACLU_WINDOW = ("2011-10-01", "2023-09-30")
# Page "Type" label (tag-stripped, lowercased) -> bronze family slug.
ACLU_FAMILY_SLUGS = {
    "arrests": "arrests",
    "detentions": "detentions",
    "removals": "removals",
    "risk classification assessment decisions": "rca_decisions",
}


def _aclu_releases(html: str) -> list[tuple[str, Release]]:
    """``(family slug, release)`` for every row of the 2012–2023 release.

    A row belongs to the release when its ``Start``/``End`` equal
    :data:`ACLU_WINDOW` and its ``Original`` cell carries a ZIP link. The
    ``Type`` label names the family; a label outside :data:`ACLU_FAMILY_SLUGS`
    is slugged from its text so a new family lands rather than being lost.
    """
    found: list[tuple[str, Release]] = []
    for table in _widget_tables(html):
        types = table.get("Type")
        links = table.get("Original")
        if not isinstance(types, list) or not isinstance(links, list):
            continue
        starts = table.get("Start", [""] * len(types))
        ends = table.get("End", [""] * len(types))
        for i, raw_type in enumerate(types):
            if (str(starts[i] or ""), str(ends[i] or "")) != ACLU_WINDOW:
                continue
            picked = _pick_link(links[i], "zip")
            if picked is None:
                continue
            label = _strip_tags(str(raw_type))
            slug = ACLU_FAMILY_SLUGS.get(label)
            if slug is None:
                slug = re.sub(r"[^a-z0-9]+", "_", label).strip("_")
                logger.warning(
                    "unlisted 2012-2023 family %r; using slug %r", label, slug
                )
            column_names = table.get("column_names", [None] * len(types))[i]
            redacted = (
                list(column_names.get("is_blank_or_redacted", []))
                if isinstance(column_names, dict)
                else []
            )
            release = Release(
                url=picked[0],
                start=ACLU_WINDOW[0],
                end=ACLU_WINDOW[1],
                records=str(table.get("Records", [""] * len(types))[i] or ""),
                columns=(
                    list(column_names["column_name"])
                    if isinstance(column_names, dict)
                    else []
                ),
                size_hint=picked[1],
            )
            # The page flags columns ICE left blank or redacted; carry the
            # flags in the column list so the provenance can show them.
            release.columns = [
                f"{c}*" if i < len(redacted) and redacted[i] else c
                for i, c in enumerate(release.columns)
            ]
            found.append((slug, release))
    if not found:
        raise RuntimeError(
            f"no rows with Start/End {ACLU_WINDOW} and a zip Original link on "
            f"{ORIGINAL_ICE_URL} — the page layout may have changed"
        )
    return found


def _assert_unique_members(archive: Path) -> None:
    """Refuse to flatten an archive whose members would overwrite each other."""
    with zipfile.ZipFile(archive) as zf:
        names = [Path(i.filename).name for i in zf.infolist() if not i.is_dir()]
    dupes = sorted({n for n in names if names.count(n) > 1})
    if dupes:
        raise RuntimeError(
            f"{archive.name} has members that share a basename {dupes}; "
            "flattening would overwrite bronze — archive left in place"
        )


def fetch_aclu_2012_2023(sess: requests.Session, force: bool) -> bool:
    """``aclu_2012_2023``: the four ACLU-linked original archives, 2011-10 to 2023-09.

    Each family (arrests, detentions, removals, risk classification
    assessment decisions) ships as its own ZIP on UCLA Box. They are fetched
    one at a time, checksummed, flattened into the topic directory under a
    ``{end}_{family}_`` prefix (the family slug is what keeps four archives'
    members apart in one directory), and deleted, following the original-data
    topics' archive pattern. The archive SHA-256s, member maps, and the page's
    advertised column lists all land in ``_provenance.md``.
    """
    bronze_dir = BRONZE_ROOT / ACLU_TOPIC
    bronze_dir.mkdir(parents=True, exist_ok=True)
    page = shared.get_text(sess, ORIGINAL_ICE_URL)
    releases = _aclu_releases(page)
    stamp = ACLU_WINDOW[1]

    archived: list[ArchivedFile] = []
    notes: list[str] = []
    for slug, release in releases:
        archive_name = f"{ACLU_TOPIC}_{slug}_{stamp}.zip"
        archive = bronze_dir / archive_name
        prefix = f"{stamp}_{slug}"
        already = any(p.name.startswith(f"{prefix}_") for p in bronze_dir.iterdir())
        if already and not force:
            logger.info("%s: %s already extracted, skipping", ACLU_TOPIC, slug)
            archived.append(
                ArchivedFile(
                    f"{prefix}_* (from {archive_name})",
                    f"Deportation Data Project — 2012–2023 {slug} (as released "
                    "by ICE under FOIA, with no DDP processing)",
                    release.url,
                )
            )
            continue
        if not shared.download(sess, release.url, archive, force=force):
            return False
        archive_sha = shared.sha256(archive)
        archive_size = archive.stat().st_size
        _assert_unique_members(archive)
        extracted = _extract(archive, prefix)
        members = ", ".join(f"`{orig}` -> `{new}`" for orig, new in extracted)
        archived.append(
            ArchivedFile(
                f"{prefix}_* (from {archive_name})",
                f"Deportation Data Project — 2012–2023 {slug} (as released by "
                "ICE under FOIA, with no DDP processing)",
                release.url,
            )
        )
        notes.append(
            f"**{slug}** — source archive `{archive_name}` "
            f"(SHA-256 `{archive_sha}`, {archive_size:,} bytes; page size hint "
            f"{release.size_hint or 'n/a'}; records per source page "
            f"{release.records or 'unknown'}), extracted and then deleted — "
            f"only the extracted members are kept in bronze. Members: {members}."
        )
        if release.columns:
            notes.append(
                f"**{slug}** — columns advertised by the source page "
                f"({len(release.columns)}; `*` = blank or redacted per the page): "
                + ", ".join(f"`{c}`" for c in release.columns)
            )

    codebook = bronze_dir / "ddp_ice_codebook.html"
    if not shared.download(sess, ICE_CODEBOOK_URL, codebook, force=force):
        return False
    archived.append(
        ArchivedFile(
            codebook.name,
            "DDP ICE codebook (archived page; the site's core-data codebook — "
            "DDP publishes no codebook specific to the 2012–2023 release)",
            ICE_CODEBOOK_URL,
        )
    )

    shared.write_provenance(
        bronze_dir,
        topic=ACLU_TOPIC,
        script="src/etl/immigration/deportation_data/download.py",
        sources=[(a.name, a.description, a.url) for a in archived],
        landing_page=f"{ORIGINAL_ICE_URL} (section “Linked data from 2012-2023”)",
        coverage=(
            f"{ACLU_WINDOW[0]} to {ACLU_WINDOW[1]} (federal FY2012–FY2023), per "
            "the source page, for all four families."
        ),
        citation=(
            "government data provided by ICE in response to a FOIA request "
            "(ACLU IRP v. ICE, 2018–2023), published as released by the "
            "Deportation Data Project, and analyzed by Georgia Civic Data."
        ),
        release_stamp=(
            f"bronze filenames carry `{stamp}`, the release's coverage end "
            "date, plus the family slug; DDP overwrites its Box archives in "
            "place, so the date is what makes a bronze file immutable."
        ),
        notes=notes
        + [
            "The four families are linked to each other by DDP's anonymized "
            "identifiers, which the source page dates 2025-08-01; they differ "
            "from the current release's identifiers and do not link across the "
            "two releases. The release overlaps the current one for "
            "2022-10-01 to 2023-09-30.",
            "Staging only: this directory is kept apart from the served "
            "`ice_*` topics so their bronze folders never gain unanalyzed "
            "files. DDP also offers the same four archives as one 2.6 GB "
            "bundle; the per-family archives were taken so each family has "
            "its own checksum and can be re-fetched alone.",
        ],
    )
    return True


DIRECT_SOURCES: dict[str, Callable[[requests.Session, bool], bool]] = {
    "ice_287g_agreements": fetch_ice_287g_agreements,
    "ice_facilities": fetch_ice_facilities,
    ACLU_TOPIC: fetch_aclu_2012_2023,
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--topics",
        help="comma-separated topic ids to fetch (default: all)",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="re-download files that already exist (invalidates bronze checksums)",
    )
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    known = [s.topic for s in SOURCES] + list(DIRECT_SOURCES)
    wanted = set(shared.parse_topics(args.topics, known))
    selected = [s for s in SOURCES if s.topic in wanted]
    direct = [t for t in DIRECT_SOURCES if t in wanted]

    failed: list[str] = []
    if selected:
        session = _session()
        pages: dict[str, str] = {}
        for page_url in {s.page_url for s in selected}:
            logger.info("fetching page %s", page_url)
            resp = session.get(page_url, timeout=120)
            resp.raise_for_status()
            pages[page_url] = resp.text
        failed += [
            s.topic for s in selected if not fetch(session, s, pages, args.force)
        ]
    if direct:
        session = shared.session()
        failed += [t for t in direct if not DIRECT_SOURCES[t](session, args.force)]
    if failed:
        raise SystemExit(f"failed topics: {failed}")
    logger.info("done: %d topic(s)", len(selected) + len(direct))


if __name__ == "__main__":
    main()

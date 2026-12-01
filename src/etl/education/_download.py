"""Shared pieces of the GOSA and Georgia Insights bronze downloaders.

Both downloaders work the same way: find what the publisher offers, compare
it with what bronze holds, fetch what is new, and compare (never silently
replace) what may have been reissued. This module holds what they share:

- :class:`Client`, the paced, read-only HTTP boundary (the pacing and retry
  routine is the health downloaders', one request per second per host; a 401
  or 403 is raised, never worked around). Tests pass a fake with the same
  three methods.
- :class:`FetchLog`, a ``_fetch_log.json`` tracked in git beside each
  downloader: for each file the downloader has fetched or verified, the
  publisher URL, the retrieval time, SHA-256, size and the publisher's
  ``Last-Modified``. It is how a later run, on either machine, tells an
  unchanged file from a reissued one without downloading it again.
- :func:`apply`, which carries out a plan of :class:`Action` rows.
- :func:`write_provenance`, the per-directory ``_provenance.md`` built from
  the log.

**Bronze is immutable by default.** A held file whose publisher copy now
differs is reported as ``revised`` and left alone unless the run passes
``--replace-revised``; replacing it is a decision, because it invalidates the
directory's checksum table (the freshness gate then requires
``/bronze-data-structure`` again) and changes gold.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import logging
from dataclasses import dataclass
from pathlib import Path

import requests

from src.etl.health import _download as paced

logger = logging.getLogger(__name__)

NEW = "new"  # the publisher has a file bronze does not hold
UNCHANGED = "unchanged"  # held, and the log shows the publisher's copy is the same
CANDIDATE = "candidate"  # held, but the publisher's copy may differ: compare
VERIFIED = "verified"  # compared: identical
REVISED = "revised"  # compared: the publisher's copy differs
REPLACED = "replaced"  # revised, and replaced because the run asked for it
DOWNLOADED = "downloaded"


@dataclass
class Fetched:
    content: bytes
    last_modified: str | None


class Client:
    """Paced, read-only HTTP for the downloaders."""

    def __init__(self, session: requests.Session | None = None):
        self.session = session or paced.session()

    def text(self, url: str) -> str:
        return paced.get(self.session, url, timeout=120).text

    def fetch(self, url: str) -> Fetched:
        resp = paced.get(self.session, url)
        return Fetched(resp.content, resp.headers.get("Last-Modified"))

    def head(self, url: str) -> str | None:
        """``Last-Modified`` of ``url`` ("" when the server sends none), or
        None when the file does not exist (404). Other failures raise."""
        try:
            resp = paced.request(self.session, "HEAD", url, timeout=120)
        except requests.HTTPError as exc:
            if exc.response is not None and exc.response.status_code == 404:
                return None
            raise
        return resp.headers.get("Last-Modified") or ""


class FetchLog:
    """``_fetch_log.json``: what was fetched from where, keyed by the file's
    path relative to the sub_topic's bronze root."""

    def __init__(self, path: Path):
        self.path = path
        self.entries: dict[str, dict] = {}
        if path.exists():
            self.entries = json.loads(path.read_text(encoding="utf-8"))

    def get(self, key: str) -> dict | None:
        return self.entries.get(key)

    def record(
        self, key: str, *, url: str, content: bytes, last_modified: str | None, how: str
    ) -> None:
        self.entries[key] = {
            "url": url,
            "retrieved_utc": dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "sha256": hashlib.sha256(content).hexdigest(),
            "bytes": len(content),
            "last_modified": last_modified or "",
            "how": how,
        }

    def record_difference(
        self,
        key: str,
        *,
        url: str,
        content: bytes,
        last_modified: str | None,
        held_sha256: str,
    ) -> None:
        """Note that the publisher's copy at ``url`` differs from the held
        file, which was kept. Later runs report it without fetching again."""
        self.entries[key] = {
            "url": url,
            "checked_utc": dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "differs": True,
            "publisher_sha256": hashlib.sha256(content).hexdigest(),
            "held_sha256": held_sha256,
            "last_modified": last_modified or "",
        }

    def state(self, key: str, url: str, last_modified: str | None = None) -> str:
        """``UNCHANGED``, ``REVISED`` or ``CANDIDATE`` for a held file whose
        publisher copy is at ``url`` (and, when given, carries this
        ``Last-Modified``)."""
        entry = self.entries.get(key) or {}
        if entry.get("url") != url:
            return CANDIDATE
        if last_modified is not None and entry.get("last_modified") != last_modified:
            return CANDIDATE
        return REVISED if entry.get("differs") else UNCHANGED

    def write(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_name(self.path.name + ".part")
        tmp.write_text(
            json.dumps(self.entries, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        tmp.replace(self.path)


@dataclass
class Action:
    """One publisher file set beside what bronze holds."""

    kind: str  # NEW | UNCHANGED | CANDIDATE, then the outcome after apply()
    url: str
    dest: Path  # where the file is (or would be) in bronze
    key: str  # dest relative to the sub_topic root (the fetch-log key)
    year: int
    note: str = ""


def sha256_file(path: Path) -> str:
    return paced.sha256(path)


def apply(
    actions: list[Action],
    client: Client,
    log: FetchLog,
    *,
    replace_revised: bool = False,
    verify_only: bool = False,
) -> None:
    """Carry out a plan in place: each action's ``kind`` becomes its outcome.

    ``NEW`` is downloaded (left as ``NEW`` under ``verify_only``).
    ``CANDIDATE`` is fetched and compared with the held bytes: identical is
    logged as verified; different is ``REVISED`` and the held file is kept
    unless ``replace_revised``.
    """
    for action in actions:
        if action.kind == NEW and verify_only:
            continue
        if action.kind == REVISED and not replace_revised:
            continue  # already compared on an earlier run; still different
        if action.kind == NEW:
            got = client.fetch(action.url)
            paced.write_bytes_atomic(action.dest, got.content)
            log.record(
                action.key,
                url=action.url,
                content=got.content,
                last_modified=got.last_modified,
                how="scripted fetch",
            )
            action.kind = DOWNLOADED
            logger.info("downloaded %s", action.key)
        elif action.kind in (CANDIDATE, REVISED):
            got = client.fetch(action.url)
            if hashlib.sha256(got.content).hexdigest() == sha256_file(action.dest):
                log.record(
                    action.key,
                    url=action.url,
                    content=got.content,
                    last_modified=got.last_modified,
                    how="held file verified identical to the publisher's copy",
                )
                action.kind = VERIFIED
            elif replace_revised:
                paced.write_bytes_atomic(action.dest, got.content)
                log.record(
                    action.key,
                    url=action.url,
                    content=got.content,
                    last_modified=got.last_modified,
                    how="scripted fetch (replaced a revised file)",
                )
                action.kind = REPLACED
                logger.warning("replaced revised file %s", action.key)
            else:
                log.record_difference(
                    action.key,
                    url=action.url,
                    content=got.content,
                    last_modified=got.last_modified,
                    held_sha256=sha256_file(action.dest),
                )
                action.kind = REVISED
                logger.warning("publisher copy differs from held %s", action.key)
        log.write()


def summarize(actions: list[Action], *, planned: bool) -> str:
    """A short Markdown report of a plan or a finished run."""
    order = [NEW, DOWNLOADED, REVISED, REPLACED, CANDIDATE, VERIFIED, UNCHANGED]
    lines = []
    for kind in order:
        rows = [a for a in actions if a.kind == kind]
        if not rows:
            continue
        lines.append(f"{kind}: {len(rows)}")
        if kind in (UNCHANGED, VERIFIED) and not planned:
            continue
        if kind == UNCHANGED:
            continue
        lines += [f"  {a.key}  <-  {a.url}" for a in rows]
    if not lines:
        lines.append("nothing to do: the publisher offers nothing bronze lacks")
    if not planned and any(a.kind == NEW for a in actions):
        lines += ["", "NEW files were not downloaded (--verify-held)."]
    revised = [a for a in actions if a.kind == REVISED]
    if revised:
        lines += [
            "",
            "REVISED files were left as held. To take the publisher's copies, "
            "re-run with --replace-revised (this changes bronze: re-run "
            "/bronze-data-structure for each directory, then the transform).",
        ]
    return "\n".join(lines)


def write_provenance(
    bronze_dir: Path,
    *,
    topic: str,
    script: str,
    landing_page: str,
    log: FetchLog,
    root: Path,
    notes: tuple[str, ...] = (),
) -> bool:
    """Write ``_provenance.md`` for a directory from its fetch-log entries.

    Returns False (and writes nothing) when the log has no entry for the
    directory. Files with no entry predate the downloader; their provenance
    is in the directory's ``bronze-data-structure.md``.
    """
    prefix = bronze_dir.relative_to(root).as_posix() + "/"
    rows = []
    for key in sorted(k for k in log.entries if k.startswith(prefix)):
        if not (root / key).exists():
            continue
        e = log.entries[key]
        if e.get("differs"):
            continue
        rows.append(
            f"| {key[len(prefix) :]} | {e['url']} | {e['retrieved_utc']} "
            f"| {e['last_modified'] or 'not sent'} | {e['how']} | {e['sha256']} |"
        )
    if not rows:
        return False
    logged = {r.split(" | ")[0].lstrip("| ") for r in rows}
    others = sorted(
        p.name
        for p in bronze_dir.iterdir()
        if p.is_file()
        and not p.name.endswith((".md", ".part"))
        and p.name not in logged
    )
    note_lines = "".join(f"- {note}\n" for note in notes)
    older = (
        f"- **Files not listed above** ({len(others)}): acquired before this "
        "downloader existed; their provenance is in `bronze-data-structure.md`.\n"
        if others
        else ""
    )
    header = " | ".join(
        [
            "| File",
            "Publisher URL",
            "Retrieved or verified (UTC)",
            "Publisher Last-Modified",
            "Method",
            "SHA-256 |",
        ]
    )
    text = f"""# {topic} — Source Provenance

Regenerated by `{script}` on {dt.datetime.now(dt.UTC).date().isoformat()}.

## Files fetched or verified by the downloader

{header}
|---|---|---|---|---|---|
{chr(10).join(rows)}

- **Listed on**: {landing_page}
- **Re-runnable**: a file bronze already holds is never overwritten unless
  the run passes `--replace-revised`.
{older}{note_lines}
Note: `_provenance.md` and `bronze-data-structure.md` are documentation
artifacts, excluded from ingestion.
"""
    path = bronze_dir / "_provenance.md"
    if path.exists() and _undated(path.read_text(encoding="utf-8")) == _undated(text):
        return True  # nothing but the date would change: leave the file alone
    path.write_text(text, encoding="utf-8")
    return True


def _undated(text: str) -> list[str]:
    """A provenance file's lines without its "Regenerated by ... on <date>"
    line, so a run that changed nothing does not touch the file."""
    return [
        line for line in text.splitlines() if not line.startswith("Regenerated by ")
    ]

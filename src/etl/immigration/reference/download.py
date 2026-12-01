"""Download reference rosters for the immigration domain.

Reference topics are **dimension sources**, not fact topics: each one feeds a
future dimension table and never gets a fact-table gold of its own. They sit
under ``immigration/reference/`` only because bronze needs a domain folder.

Topics:

- ``law_enforcement_agencies`` — the FBI Crime Data Explorer (CDE) roster of
  Georgia law-enforcement agencies, keyed on the nine-character **ORI**
  (Originating Agency Identifier). One JSON document, grouped by county name,
  from ``https://api.usa.gov/crime/fbi/cde/agency/byStateAbbr/GA``. It is the
  source for the future global ``law_enforcement_agencies`` dimension, which
  the 287(g) agreements topic will join on ORI.

**API key.** api.data.gov requires a key. It is read from ``DATA_GOV_API_KEY``
in the environment or ``.env`` (python-dotenv), falling back to the public
``DEMO_KEY``, which is enough for this single call. The key is sent as a
query parameter and **never written anywhere**: not into a filename, the
provenance, a log line, or an exception message (the endpoint URL is recorded
key-free, and transport errors are re-raised with the key stripped).

**Dated filenames.** The endpoint is undated and overwritten in place as
agencies are added or renamed, so the bronze name carries the retrieval date
(``fbi_cde_agencies_ga_2026-09-23.json``). A re-run on a later day fetches
the roster again and keeps it only if its bytes differ from the newest
existing capture, so the directory gains a file exactly when the roster
changed.

Bronze outputs::

    data/bronze/immigration/reference/law_enforcement_agencies/

Usage::

    uv run python -m src.etl.immigration.reference.download
    uv run python -m src.etl.immigration.reference.download \
        --topics law_enforcement_agencies
    uv run python -m src.etl.immigration.reference.download --force
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import logging
import os
from collections.abc import Callable

import requests
from dotenv import load_dotenv

from src.etl.immigration import _download

logger = logging.getLogger(__name__)

BRONZE_ROOT = _download.BRONZE_ROOT / "reference"

FBI_CDE_AGENCY_URL = "https://api.usa.gov/crime/fbi/cde/agency/byStateAbbr/GA"
FBI_CDE_LANDING_PAGE = "https://cde.ucr.cjis.gov/"
FBI_CDE_API_DOCS = "https://api.data.gov/docs/"
DEMO_KEY = "DEMO_KEY"


def _api_key() -> str:
    """``DATA_GOV_API_KEY`` from the environment/.env, else the public DEMO_KEY."""
    load_dotenv()
    key = os.environ.get("DATA_GOV_API_KEY", "").strip()
    if key:
        logger.info("using DATA_GOV_API_KEY from the environment")
        return key
    logger.info("DATA_GOV_API_KEY not set; using the public DEMO_KEY")
    return DEMO_KEY


def _fetch_roster(sess: requests.Session) -> bytes:
    """GET the Georgia roster as served. Never lets the key into an error."""
    try:
        resp = sess.get(
            FBI_CDE_AGENCY_URL,
            params={"API_KEY": _api_key()},
            headers={"Accept": "application/json"},
            timeout=_download.PAGE_TIMEOUT,
        )
    except requests.RequestException as exc:
        # str(exc) can embed the request URL, key included — do not propagate it.
        raise RuntimeError(
            f"{type(exc).__name__} while fetching {FBI_CDE_AGENCY_URL} (key stripped)"
        ) from None
    if resp.status_code != 200:
        raise RuntimeError(
            f"HTTP {resp.status_code} from {FBI_CDE_AGENCY_URL} (key stripped): "
            f"{resp.text[:200]!r}"
        )
    return resp.content


def _validate_roster(payload: bytes) -> tuple[int, int]:
    """``(counties, agencies)`` after checking the document has the expected shape."""
    data = json.loads(payload)
    if not isinstance(data, dict) or not data:
        raise RuntimeError("FBI roster is not a non-empty JSON object keyed by county")
    agencies = [a for rows in data.values() for a in rows]
    if not agencies or any("ori" not in a for a in agencies):
        raise RuntimeError(
            "FBI roster rows lack an `ori` field — response shape changed"
        )
    return len(data), len(agencies)


def fetch_law_enforcement_agencies(sess: requests.Session, force: bool) -> bool:
    """``law_enforcement_agencies``: today's FBI CDE roster of Georgia agencies."""
    topic = "law_enforcement_agencies"
    bronze_dir = BRONZE_ROOT / topic
    bronze_dir.mkdir(parents=True, exist_ok=True)
    stem = "fbi_cde_agencies_ga"
    dest = bronze_dir / f"{stem}_{dt.date.today().isoformat()}.json"

    if dest.exists() and dest.stat().st_size > 0 and not force:
        logger.info("exists, skipping: %s", dest.name)
    else:
        payload = _fetch_roster(sess)
        counties, agencies = _validate_roster(payload)
        logger.info("FBI roster: %d agencies in %d county groups", agencies, counties)
        tmp = dest.with_suffix(".json.part")
        tmp.write_bytes(payload)
        new_sha = _download.sha256(tmp)
        duplicate = next(
            (
                p
                for p in sorted(bronze_dir.glob(f"{stem}_*.json"), reverse=True)
                if p != dest and _download.sha256(p) == new_sha
            ),
            None,
        )
        if duplicate is not None and not force:
            logger.info(
                "roster unchanged since %s; not adding a duplicate capture",
                duplicate.name,
            )
            tmp.unlink()
        else:
            tmp.rename(dest)
            logger.info("wrote %s (%.1f KB)", dest.name, dest.stat().st_size / 1024)

    captures = sorted(p.name for p in bronze_dir.glob(f"{stem}_*.json"))
    _download.write_provenance(
        bronze_dir,
        topic=topic,
        script="src/etl/immigration/reference/download.py",
        sources=[
            (
                f"{stem}_YYYY-MM-DD.json",
                "FBI Crime Data Explorer — agency roster for Georgia (JSON object "
                "keyed by county name; one row per agency with ORI, name, type, "
                "county name(s), coordinates, NIBRS status)",
                FBI_CDE_AGENCY_URL,
            )
        ],
        landing_page=(
            f"{FBI_CDE_LANDING_PAGE} (Crime Data Explorer); API docs {FBI_CDE_API_DOCS}"
        ),
        coverage=(
            "A point-in-time roster of the agencies the FBI's UCR program knows "
            "for Georgia; no time axis. Captures on disk: " + ", ".join(captures)
        ),
        citation=(
            "FBI Crime Data Explorer, Uniform Crime Reporting program agency "
            "roster, retrieved through api.data.gov; analyzed by Georgia Civic Data."
        ),
        release_stamp=(
            "the retrieval date. The endpoint is undated and overwritten in "
            "place; a re-run keeps a new capture only when the bytes changed."
        ),
        notes=[
            "The request carried an `API_KEY` query parameter (`DATA_GOV_API_KEY` "
            "from the environment/.env, else the public `DEMO_KEY`). The URL above "
            "is recorded without it; the key is never written to disk.",
            "The response is saved byte-for-byte as served (no re-serialization).",
        ],
    )
    return True


TOPICS: dict[str, Callable[[requests.Session, bool], bool]] = {
    "law_enforcement_agencies": fetch_law_enforcement_agencies,
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--topics", help="comma-separated topic ids (default: all)")
    parser.add_argument(
        "--force",
        action="store_true",
        help="re-fetch even when today's capture exists (invalidates bronze checksums)",
    )
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    session = _download.session()
    failed = [
        topic
        for topic in _download.parse_topics(args.topics, list(TOPICS))
        if not TOPICS[topic](session, args.force)
    ]
    if failed:
        raise SystemExit(f"failed topics: {failed}")
    logger.info("done")


if __name__ == "__main__":
    main()

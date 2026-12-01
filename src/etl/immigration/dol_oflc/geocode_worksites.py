"""Geocode the Georgia worksite addresses of the DOL OFLC topics into bronze.

Usage (from the repo root)::

    uv run python -m src.etl.immigration.dol_oflc.geocode_worksites h2a_certifications
    uv run python -m src.etl.immigration.dol_oflc.geocode_worksites --all
    uv run python -m src.etl.immigration.dol_oflc.geocode_worksites --all --dry-run

For each topic it reads the Georgia rows through the topic's own bronze
reader (``georgia_worksite_addresses()`` in its ``transform.py``), keeps the
distinct worksite addresses (street, city, 5-digit ZIP), sends every address
not already in the topic's ``census_geocoder_worksites.csv`` to the Census
Geocoder's batch endpoint, and rewrites that file sorted by ``address_key``.
Rows already in the file are never re-asked or changed, so a rerun on
unchanged bronze sends nothing. ``--dry-run`` counts the new addresses and
sends nothing.

Only the worksite street, city, state (``GA``) and ZIP are sent: no case
number, employer, contact or person field. The request id is a hash of the
address, not a case number.

It also fetches, once, the 2020 TIGER/Line county boundaries for Georgia
(``tl_2020_13_county20.zip``) into the topic's bronze: the transforms measure
how far inside its county each geocoded point lies.

A topic in :data:`GEOCODE_SIBLINGS` (``h1b_lca_secondary_worksites``) reads its
sibling's geocode file and boundaries as well as its own: only addresses in
neither geocode file are sent, its own file holds just those (a row the
sibling's file has since gained, with the same answer, is dropped from it), and
no boundaries are fetched into its directory.

Both files are bronze: after a run that added or fetched one, update its
SHA-256 in the topic's ``bronze-data-structure.md`` checksum table (and
``_provenance.md``), or the freshness gate fails. The transforms only read
them (``_oflc_shared.place_by_certain_address``), never call the geocoder.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import importlib
import io
import logging
import sys
import time
from datetime import date
from pathlib import Path

import polars as pl
import requests

from src.etl.immigration.dol_oflc._oflc_shared import (
    COUNTY_BOUNDARIES_FILENAME,
    COUNTY_BOUNDARIES_URL,
    GEOCODE_COLUMNS,
    GEOCODE_FILENAME,
    GEOCODER_BENCHMARK,
    GEOCODER_URL,
    GEOCODER_VINTAGE,
)

logger = logging.getLogger(__name__)

REPO = Path(__file__).resolve().parents[4]
BRONZE_ROOT = REPO / "data" / "bronze" / "immigration" / "dol_oflc"
TOPICS = (
    "h1b_lca_positions",
    "h2a_certifications",
    "h2b_certifications",
    "h1b_lca_secondary_worksites",
)
#: Topic -> the sibling whose geocode file and county boundaries it also reads
#: (its transform concatenates both geocode files; an address is never in both).
GEOCODE_SIBLINGS: dict[str, str] = {"h1b_lca_secondary_worksites": "h1b_lca_positions"}

# The service accepts up to 10,000 addresses a request; smaller batches keep a
# retry cheap and stay well inside its response time.
BATCH_SIZE = 2_000
TIMEOUT_SECONDS = 900
RETRIES = 3

# Response fields after the id, in the service's order. A No_Match or Tie
# record stops after ``match``; the rest are then blank.
_RESPONSE_FIELDS = [
    "input_address",
    "match",
    "match_type",
    "matched_address",
    "coordinates",
    "tiger_line_id",
    "tiger_side",
    "state_fips",
    "county_fips3",
    "tract",
    "block",
]


def geocode_id(address_key: str) -> str:
    """A stable, non-identifying request id for one address."""
    return hashlib.sha256(address_key.encode()).hexdigest()[:16]


def _post(rows: list[tuple[str, str, str, str]]) -> dict[str, list[str]]:
    """One batch request; ``rows`` are (id, street, city, zip5)."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    for gid, street, city, zip5 in rows:
        writer.writerow([gid, street, city, "GA", zip5])
    response = requests.post(
        GEOCODER_URL,
        files={"addressFile": ("addresses.csv", buf.getvalue(), "text/csv")},
        data={"benchmark": GEOCODER_BENCHMARK, "vintage": GEOCODER_VINTAGE},
        timeout=TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    records = {rec[0]: rec for rec in csv.reader(io.StringIO(response.text)) if rec}
    missing = {gid for gid, *_ in rows} - set(records)
    if missing:
        raise RuntimeError(f"{len(missing)} ids missing from the geocoder response")
    return records


def geocode(rows: list[tuple[str, str, str, str]]) -> dict[str, list[str]]:
    """Every batch of ``rows`` through :func:`_post`, retrying a failed batch."""
    out: dict[str, list[str]] = {}
    for start in range(0, len(rows), BATCH_SIZE):
        batch = rows[start : start + BATCH_SIZE]
        for attempt in range(1, RETRIES + 1):
            try:
                began = time.monotonic()
                out.update(_post(batch))
                logger.info(
                    f"  batch {start // BATCH_SIZE + 1}: {len(batch):,} addresses "
                    f"in {time.monotonic() - began:.0f}s"
                )
                break
            except (requests.RequestException, RuntimeError) as exc:
                if attempt == RETRIES:
                    raise
                logger.warning(f"  batch failed ({exc}); retry {attempt}/{RETRIES}")
                time.sleep(30 * attempt)
    return out


def load_existing(path: Path) -> pl.DataFrame:
    if not path.exists():
        return pl.DataFrame(schema={c: pl.Utf8 for c in GEOCODE_COLUMNS})
    existing = pl.read_csv(path, infer_schema=False)
    if existing.columns != GEOCODE_COLUMNS:
        raise ValueError(f"{path}: columns {existing.columns} != {GEOCODE_COLUMNS}")
    return existing


def ensure_county_boundaries(topic: str, *, dry_run: bool) -> None:
    """Fetch the Georgia county boundaries into the topic's bronze, once."""
    path = BRONZE_ROOT / topic / COUNTY_BOUNDARIES_FILENAME
    if path.exists():
        return
    if dry_run:
        logger.info(f"{topic}: would fetch {COUNTY_BOUNDARIES_FILENAME}")
        return
    response = requests.get(COUNTY_BOUNDARIES_URL, timeout=TIMEOUT_SECONDS)
    response.raise_for_status()
    path.write_bytes(response.content)
    sha = hashlib.sha256(response.content).hexdigest()
    logger.info(
        f"{topic}: fetched {path.name} ({len(response.content):,} bytes); "
        f"sha256 {sha} - add it to the structure doc's checksum table"
    )


def run_topic(topic: str, *, dry_run: bool) -> None:
    sibling = GEOCODE_SIBLINGS.get(topic)
    if sibling is None:
        ensure_county_boundaries(topic, dry_run=dry_run)
    module = importlib.import_module(f"src.etl.immigration.dol_oflc.{topic}.transform")
    parts = (
        module.georgia_worksite_addresses()
        .filter(pl.col("address_key").is_not_null())
        .unique("address_key")
        .sort("address_key")
    )
    path = BRONZE_ROOT / topic / GEOCODE_FILENAME
    existing = load_existing(path)
    pruned = 0
    if sibling is not None:
        shared = load_existing(BRONZE_ROOT / sibling / GEOCODE_FILENAME)
        # An address the sibling's file has since gained (its own new
        # addresses are geocoded first) leaves this file: the transform reads
        # both and an address must be in exactly one.
        both = existing.join(shared, on="address_key", how="inner", suffix="_s")
        answer = [c for c in GEOCODE_COLUMNS if c not in ("address_key", "geocoded_on")]
        differ = both.filter(
            pl.any_horizontal([pl.col(c).ne_missing(pl.col(f"{c}_s")) for c in answer])
        )
        if differ.height:
            raise ValueError(
                f"{topic}: {differ.height} addresses in both geocode files with "
                f"different answers (e.g. {differ['address_key'].head(3).to_list()})"
            )
        pruned = both.height
        existing = existing.join(shared, on="address_key", how="anti")
        known = pl.concat([existing, shared]).select("address_key").unique()
        logger.info(
            f"{topic}: also skipping {shared.height:,} {sibling} geocodes"
            + (f"; {pruned:,} of its own now in {sibling}'s file" if pruned else "")
        )
    else:
        known = existing.select("address_key")
    new = parts.join(known, on="address_key", how="anti")
    logger.info(
        f"{topic}: {parts.height:,} distinct Georgia worksite addresses; "
        f"{parts.height - new.height:,} already geocoded; {new.height:,} new"
    )
    if dry_run or (new.height == 0 and not pruned):
        return
    if new.height == 0:
        existing.sort("address_key").write_csv(path)
        sha = hashlib.sha256(path.read_bytes()).hexdigest()
        logger.info(
            f"{topic}: dropped {pruned:,} rows {sibling}'s file answers; "
            f"sha256 {sha} - update the structure doc's checksum row"
        )
        return
    rows = [
        (geocode_id(k), s, c or "", z)
        for k, s, c, z in new.select(
            "address_key", "street", "city", "zip5"
        ).iter_rows()
    ]
    records = geocode(rows)
    today = date.today().isoformat()
    added = []
    for (key, street, city, zip5), (gid, *_rest) in zip(
        new.select("address_key", "street", "city", "zip5").iter_rows(),
        rows,
        strict=True,
    ):
        rec = records[gid]
        fields = dict(zip(_RESPONSE_FIELDS, rec[1:], strict=False))
        added.append(
            {
                "address_key": key,
                "geocode_id": gid,
                "street": street,
                "city": city,
                "zip5": zip5,
                **{c: fields.get(c) or None for c in _RESPONSE_FIELDS[1:]},
                "benchmark": GEOCODER_BENCHMARK,
                "vintage": GEOCODER_VINTAGE,
                "geocoded_on": today,
            }
        )
    combined = pl.concat(
        [existing, pl.DataFrame(added, schema={c: pl.Utf8 for c in GEOCODE_COLUMNS})]
    ).sort("address_key")
    if combined["address_key"].is_duplicated().any():
        raise ValueError(f"{topic}: repeated address_key after merge")
    combined.write_csv(path)
    counts = dict(
        pl.DataFrame(added)
        .group_by("match", "match_type")
        .len()
        .select(pl.concat_str("match", "match_type", separator="/"), "len")
        .iter_rows()
    )
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    logger.info(
        f"{topic}: wrote {combined.height:,} rows to {path.name} (new: {counts}); "
        f"sha256 {sha} - update the structure doc's checksum row"
    )


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("topics", nargs="*", help=f"any of {', '.join(TOPICS)}")
    ap.add_argument("--all", action="store_true", help="every DOL OFLC topic")
    ap.add_argument("--dry-run", action="store_true", help="count, send nothing")
    args = ap.parse_args()
    topics = list(TOPICS) if args.all else args.topics
    if not topics:
        ap.error("name a topic or pass --all")
    unknown = sorted(set(topics) - set(TOPICS))
    if unknown:
        ap.error(f"unknown topics {unknown}; choose from {TOPICS}")
    for topic in topics:
        run_topic(topic, dry_run=args.dry_run)
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Geocode Georgia Medicare clinician practice addresses (Census Geocoder).

Shane's decision 2a (2026-10-29): ``health/cms/medicare_clinicians`` places
each practice address in a county by geocoding its street address with the
U.S. Census Bureau's Geocoder, falling back to the ZIP rule
(``src/etl/health/_zip_county.largest_county``, the 2020 ZCTA's largest
county) only where the Geocoder finds no match. The ZIP rule alone puts
about 5% of addresses in a neighbouring county; HRSA's ZIP-to-ZCTA crosswalk
is never used for these addresses (they are practice and billing addresses).

What it does, per snapshot of the National Downloadable File
(``data/bronze/health/cms/medicare_clinicians/DAC_NationalDownloadableFile_
YYYY-MM-DD.csv``):

1. Extracts the distinct Georgia practice addresses lazily (polars
   ``scan_csv`` with the ``State = 'GA'`` filter pushed down; the file is
   national, ~0.9 GB): street = ``adr_ln_1`` (line 2, the suite, is not
   sent), ``City/Town``, ``State`` and the 5-digit ZIP
   (``_zip_county.normalize_zip``); street, city and state are stripped,
   inner whitespace collapsed and upper-cased (CMS writes "ATLANTA" and
   "Atlanta" for the same city), so one address is sent once. A row with no
   street is not sent (it takes the ZIP rule). Each address gets a stable Unique ID,
   the first 16 hex digits of the SHA-1 of ``street|city|state|zip5``, so
   the same address has the same ID in every snapshot.
2. Sorts the addresses by ID and sends them in batches of at most
   ``--batch-size`` (default 2,500; the Geocoder's limit is 10,000) to the
   batch endpoint ``GEOCODER_URL`` with benchmark ``Public_AR_Current``
   (current address ranges) and vintage ``Census2020_Current`` (2020 Census
   state, county, tract and block, the vintage of the tracts dimension), one
   request at a time through ``_download.request`` (paced, retried, long
   timeout). No token or login is involved.
3. Saves each batch's request file (as sent) and response (as served) in the
   clinicians bronze directory as ``census_geocoder_<snapshot>_batchNN_
   request.csv`` / ``_response.csv``. A batch whose response is on disk is
   skipped unless ``--force``; a request file on disk that differs from the
   one this run would send stops the run (the batches would no longer match
   their responses). A response is written only after it is parsed and
   carries every ID of its request exactly once.
4. Regenerates the directory's ``_provenance.md`` through
   ``download.clinicians_provenance`` (URL, parameters, retrieval date and
   SHA-256 of every file).
5. Reports the match rates (exact, non-exact, no match, tie) and how often
   the geocoded county differs from the ZIP rule, by address and by Georgia
   row (``--report-json`` writes it to a file too).

For the transform: :func:`georgia_rows` gives every Georgia row's address key
and ID, :func:`read_geocodes` the parsed responses (one row per ID), so a row
joins its geocode on ``address_id``.

Usage:
    uv run python -m src.etl.health.cms.geocode_clinicians \\
        [--snapshot YYYY-MM-DD] [--batch-size N] [--force] [--report-only] \\
        [--report-json PATH]
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import logging
import re
from pathlib import Path

import polars as pl

from src.etl.health import _download as dl
from src.etl.health import _zip_county as zc
from src.etl.health.cms.download import (
    CLINICIANS_DIR,
    CLINICIANS_STEM,
    GEOCODER_BENCHMARK,
    GEOCODER_PREFIX,
    GEOCODER_SCRIPT,
    GEOCODER_URL,
    GEOCODER_VINTAGE,
    clinicians_provenance,
)
from src.utils.transformers import TransformManifest

logger = logging.getLogger(__name__)

MAX_BATCH = 10_000  # the Geocoder's batch limit
DEFAULT_BATCH = 2_500
# A 10,000-address batch can take many minutes; wait long before retrying.
TIMEOUT_S = 1_800
GEORGIA = "GA"
GEORGIA_FIPS = "13"
ID_HEX_DIGITS = 16

# National Downloadable File columns read here.
STREET_SRC, CITY_SRC, STATE_SRC, ZIP_SRC = "adr_ln_1", "City/Town", "State", "ZIP Code"
KEY = ["street", "city", "state", "zip5"]

# Response columns (no header). Matched rows have 12 fields; "No_Match" and
# "Tie" rows have 3 (ID, input address, indicator); an address the Geocoder
# could not parse may come back with fewer, which stops the run.
RESPONSE_COLUMNS = [
    "address_id",
    "input_address",
    "match",
    "match_type",
    "matched_address",
    "coordinates",
    "tiger_line_id",
    "side",
    "state_fips",
    "county_code",
    "tract_code",
    "block_code",
]
MATCH, NO_MATCH, TIE = "Match", "No_Match", "Tie"
EXACT, NON_EXACT = "Exact", "Non_Exact"
SNAPSHOT_RE = re.compile(rf"^{CLINICIANS_STEM}_(\d{{4}}-\d{{2}}-\d{{2}})\.csv$")


# =============================================================================
# Snapshots and addresses
# =============================================================================


def snapshots() -> list[str]:
    """Dates (``YYYY-MM-DD``) of the National Downloadable File snapshots."""
    return sorted(
        m.group(1)
        for p in CLINICIANS_DIR.glob(f"{CLINICIANS_STEM}_*.csv")
        if (m := SNAPSHOT_RE.match(p.name))
    )


def snapshot_csv(snapshot: str) -> Path:
    path = CLINICIANS_DIR / f"{CLINICIANS_STEM}_{snapshot}.csv"
    if not path.exists():
        raise FileNotFoundError(path)
    return path


def _clean(col: str) -> pl.Expr:
    """Stripped, inner whitespace collapsed, upper-cased; empty -> NULL."""
    text = pl.col(col).str.strip_chars().str.replace_all(r"\s+", " ").str.to_uppercase()
    return pl.when(text == "").then(None).otherwise(text)


def address_key_exprs() -> list[pl.Expr]:
    """The address key of a National Downloadable File row (see _clean)."""
    return [
        _clean(STREET_SRC).alias("street"),
        _clean(CITY_SRC).alias("city"),
        _clean(STATE_SRC).alias("state"),
        zc.normalize_zip(pl.col(ZIP_SRC)).alias("zip5"),
    ]


def address_id(street: str, city: str, state: str, zip5: str | None) -> str:
    """Stable Unique ID: the first 16 hex digits of SHA-1(street|city|state|zip5)."""
    text = "|".join([street, city, state, zip5 or ""])
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:ID_HEX_DIGITS]


def _with_ids(df: pl.DataFrame) -> pl.DataFrame:
    """Add ``address_id`` to rows with a street (NULL without one)."""
    ids = [
        address_id(s, c, st, z) if s is not None else None
        for s, c, st, z in df.select(KEY).iter_rows()
    ]
    return df.with_columns(pl.Series("address_id", ids, dtype=pl.Utf8))


def georgia_rows(snapshot: str, columns: list[str] | None = None) -> pl.DataFrame:
    """Every Georgia row of a snapshot: its address key, ``address_id`` (NULL
    without a street) and any extra source ``columns`` (all Utf8).

    Lazy scan with the ``State`` filter pushed down; nothing else is read.
    """
    extra = [c for c in (columns or []) if c not in (STREET_SRC, CITY_SRC, STATE_SRC)]
    rows = (
        pl.scan_csv(snapshot_csv(snapshot), infer_schema=False)
        .filter(pl.col(STATE_SRC).str.strip_chars().str.to_uppercase() == GEORGIA)
        .select(*address_key_exprs(), *extra)
        .collect()
    )
    keys = _with_ids(rows.select(KEY).unique())
    return rows.join(keys, on=KEY, how="left", nulls_equal=True)


def distinct_addresses(rows: pl.DataFrame) -> pl.DataFrame:
    """The addresses to geocode: distinct keys with a street, sorted by ID,
    with the number of Georgia rows at each. Stops on an ID collision."""
    addresses = (
        rows.filter(pl.col("address_id").is_not_null())
        .group_by("address_id", *KEY)
        .agg(pl.len().alias("rows"))
        .sort("address_id")
    )
    if addresses["address_id"].n_unique() != addresses.height:
        raise ValueError("two addresses share an address_id: lengthen the ID")
    return addresses


# =============================================================================
# Batches: request files, the POST, responses
# =============================================================================


def batch_paths(snapshot: str, n: int) -> tuple[Path, Path]:
    base = CLINICIANS_DIR / f"{GEOCODER_PREFIX}_{snapshot}_batch{n:02d}"
    return base.with_name(base.name + "_request.csv"), base.with_name(
        base.name + "_response.csv"
    )


def request_bytes(batch: pl.DataFrame) -> bytes:
    """The Geocoder's input format: ``Unique ID, Street address, City, State,
    ZIP`` per line, no header, minimal quoting."""
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    for row in batch.select("address_id", *KEY).iter_rows():
        writer.writerow(["" if v is None else v for v in row])
    return buf.getvalue().encode("utf-8")


def parse_response(body: bytes) -> pl.DataFrame:
    """One row per address: the 12 response fields (missing ones NULL), plus
    ``lon``/``lat`` and the 2020 ``county_fips`` (5), ``tract_geoid`` (11)
    and ``block_geoid`` (15) of a match. Stops on a malformed line."""
    records = []
    for i, fields in enumerate(csv.reader(io.StringIO(body.decode("utf-8")))):
        if not fields:
            continue
        indicator = fields[2] if len(fields) > 2 else None
        expected = 12 if indicator == MATCH else 3
        if indicator not in (MATCH, NO_MATCH, TIE) or len(fields) != expected:
            raise ValueError(f"response line {i + 1}: unexpected fields {fields}")
        records.append(fields + [None] * (len(RESPONSE_COLUMNS) - len(fields)))
    df = pl.DataFrame(records, schema=RESPONSE_COLUMNS, orient="row")
    coords = pl.col("coordinates").str.split_exact(",", 1)
    out = df.with_columns(
        coords.struct.field("field_0").cast(pl.Float64).alias("lon"),
        coords.struct.field("field_1").cast(pl.Float64).alias("lat"),
        (pl.col("state_fips") + pl.col("county_code")).alias("county_fips"),
        (pl.col("state_fips") + pl.col("county_code") + pl.col("tract_code")).alias(
            "tract_geoid"
        ),
        (
            pl.col("state_fips")
            + pl.col("county_code")
            + pl.col("tract_code")
            + pl.col("block_code")
        ).alias("block_geoid"),
    )
    matched = out.filter(pl.col("match") == MATCH)
    bad = matched.filter(
        ~pl.col("match_type").is_in([EXACT, NON_EXACT])
        | ~pl.col("county_fips").str.contains(r"^\d{5}$")
        | ~pl.col("tract_geoid").str.contains(r"^\d{11}$")
        | ~pl.col("block_geoid").str.contains(r"^\d{15}$")
        | pl.col("lon").is_null()
        | pl.col("lat").is_null()
    )
    if bad.height:
        raise ValueError(f"malformed matched rows: {bad.head(5).to_dicts()}")
    return out


def _check_ids(response: pl.DataFrame, batch: pl.DataFrame, label: str) -> None:
    """Every request ID exactly once in the response, and nothing else."""
    sent = set(batch["address_id"])
    got = response["address_id"]
    if got.n_unique() != got.len() or set(got) != sent:
        raise ValueError(
            f"{label}: {got.len()} response rows for {len(sent)} addresses "
            f"({len(sent - set(got))} missing, {len(set(got) - sent)} unexpected, "
            f"{got.len() - got.n_unique()} repeated)"
        )


def geocode_batch(sess, batch: pl.DataFrame, request: Path, response: Path) -> None:
    """POST one batch; write the request and the checked response."""
    body = request_bytes(batch)
    dl.write_bytes_atomic(request, body)
    logger.info("POST %s (%d addresses)", request.name, batch.height)
    resp = dl.request(
        sess,
        "POST",
        GEOCODER_URL,
        files={"addressFile": (request.name, body, "text/csv")},
        data={"benchmark": GEOCODER_BENCHMARK, "vintage": GEOCODER_VINTAGE},
        timeout=TIMEOUT_S,
    )
    parsed = parse_response(resp.content)
    _check_ids(parsed, batch, response.name)
    dl.write_bytes_atomic(response, resp.content)
    logger.info("wrote %s", response.name)


def run_batches(
    snapshot: str, addresses: pl.DataFrame, batch_size: int, force: bool
) -> None:
    """Geocode every batch not yet on disk (or all with ``force``)."""
    if not 1 <= batch_size <= MAX_BATCH:
        raise ValueError(f"batch size must be 1-{MAX_BATCH}")
    sess = dl.session()
    batches = list(addresses.iter_slices(batch_size))
    planned = {batch_paths(snapshot, n)[0].name for n in range(1, len(batches) + 1)}
    stray = sorted(
        p.name
        for p in CLINICIANS_DIR.glob(f"{GEOCODER_PREFIX}_{snapshot}_batch*_request.csv")
        if p.name not in planned
    )
    if stray and not force:
        raise ValueError(f"request files not in this run's batches: {stray}")
    for n, batch in enumerate(batches, start=1):
        request, response = batch_paths(snapshot, n)
        on_disk = request.exists() and response.exists()
        if on_disk and not force:
            if request.read_bytes() != request_bytes(batch):
                raise ValueError(
                    f"{request.name} differs from this run's batch {n} (another "
                    "batch size or address list): pass --force to re-geocode"
                )
            logger.info("exists, skipping: %s", response.name)
            continue
        geocode_batch(sess, batch, request, response)
        clinicians_provenance(GEOCODER_SCRIPT)
    for path in stray:  # only reached with --force: batches no longer sent
        (CLINICIANS_DIR / path).unlink()
        (CLINICIANS_DIR / path.replace("_request.csv", "_response.csv")).unlink(
            missing_ok=True
        )
    clinicians_provenance(GEOCODER_SCRIPT)


def read_geocodes(snapshot: str) -> pl.DataFrame:
    """Every response of a snapshot, parsed, one row per ``address_id``;
    each response's IDs checked against its request file."""
    frames = []
    for request in sorted(
        CLINICIANS_DIR.glob(f"{GEOCODER_PREFIX}_{snapshot}_batch*_request.csv")
    ):
        response = request.with_name(request.name.replace("_request", "_response"))
        if not response.exists():
            raise FileNotFoundError(f"{response.name} (batch not geocoded)")
        sent = pl.DataFrame(
            {
                "address_id": [
                    r[0]
                    for r in csv.reader(io.StringIO(request.read_text("utf-8")))
                    if r
                ]
            }
        )
        parsed = parse_response(response.read_bytes())
        _check_ids(parsed, sent, response.name)
        frames.append(parsed.with_columns(pl.lit(response.name).alias("batch_file")))
    if not frames:
        raise FileNotFoundError(f"no Census Geocoder batches for {snapshot}")
    out = pl.concat(frames)
    if out["address_id"].n_unique() != out.height:
        raise ValueError("an address_id is in two batches")
    return out


# =============================================================================
# Report
# =============================================================================


def _share(n: int, d: int) -> float:
    return round(n / d, 4) if d else 0.0


def report(snapshot: str, rows: pl.DataFrame) -> dict:
    """Match rates and geocoded county vs the ZIP rule (by address and row)."""
    addresses = distinct_addresses(rows)
    geo = read_geocodes(snapshot)
    if set(geo["address_id"]) != set(addresses["address_id"]):
        raise ValueError("the responses do not cover this snapshot's addresses")
    # read_zip_county records its files on a manifest; this one is never written.
    manifest = TransformManifest(
        topic="geocode_clinicians_report", bronze_dir=CLINICIANS_DIR, gold_dir=None
    )
    zip_county = zc.read_zip_county(manifest)
    by_zip = zip_county.largest_county().rename(
        {"zcta": "zip5", "county_fips": "zip_county"}
    )
    joined = addresses.join(
        geo.select("address_id", "match", "match_type", "state_fips", "county_fips"),
        on="address_id",
        how="left",
    ).join(by_zip, on="zip5", how="left")

    def tally(df: pl.DataFrame, weight: str | None) -> dict:
        def n(expr: pl.Expr) -> int:
            sub = df.filter(expr)
            return int(sub[weight].sum()) if weight else sub.height

        total = int(df[weight].sum()) if weight else df.height
        matched = pl.col("match") == MATCH
        in_ga = matched & (pl.col("state_fips") == GEORGIA_FIPS)
        both = in_ga & pl.col("zip_county").is_not_null()
        counts = {
            "total": total,
            "exact": n(matched & (pl.col("match_type") == EXACT)),
            "non_exact": n(matched & (pl.col("match_type") == NON_EXACT)),
            "no_match": n(pl.col("match") == NO_MATCH),
            "tie": n(pl.col("match") == TIE),
            "matched_outside_georgia": n(matched & ~in_ga),
            "matched_in_georgia_with_zip_rule_county": n(both),
            "county_differs_from_zip_rule": n(
                both & (pl.col("county_fips") != pl.col("zip_county"))
            ),
            "matched_in_georgia_no_zip_rule_county": n(
                in_ga & pl.col("zip_county").is_null()
            ),
            "unmatched_with_zip_rule_county": n(
                ~matched & pl.col("zip_county").is_not_null()
            ),
            "unmatched_no_zip_rule_county": n(
                ~matched & pl.col("zip_county").is_null()
            ),
        }
        rates = {
            f"{k}_share": _share(counts[k], total)
            for k in ("exact", "non_exact", "no_match", "tie")
        }
        rates["county_differs_share_of_compared"] = _share(
            counts["county_differs_from_zip_rule"],
            counts["matched_in_georgia_with_zip_rule_county"],
        )
        return {**counts, **rates}

    rows_with_zip = rows.join(by_zip, on="zip5", how="left")
    no_street = rows_with_zip.filter(pl.col("address_id").is_null())
    result = {
        "snapshot": snapshot,
        "benchmark": GEOCODER_BENCHMARK,
        "vintage": GEOCODER_VINTAGE,
        "batches": int(geo["batch_file"].n_unique()),
        "georgia_rows": rows.height,
        "rows_without_street": no_street.height,
        "rows_without_street_with_zip_rule_county": int(
            no_street["zip_county"].is_not_null().sum()
        ),
        "addresses": tally(joined, None),
        "rows": tally(joined, "rows"),
    }
    return result


# =============================================================================
# CLI
# =============================================================================


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--snapshot", help="YYYY-MM-DD (default: the latest)")
    ap.add_argument("--batch-size", type=int, default=DEFAULT_BATCH)
    ap.add_argument("--force", action="store_true", help="re-geocode every batch")
    ap.add_argument("--report-only", action="store_true", help="no requests")
    ap.add_argument("--report-json", type=Path, help="also write the report here")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    available = snapshots()
    if not available:
        raise SystemExit(f"no {CLINICIANS_STEM}_*.csv in {CLINICIANS_DIR}")
    snapshot = args.snapshot or available[-1]
    if snapshot not in available:
        raise SystemExit(f"no snapshot {snapshot}; on disk: {available}")

    rows = georgia_rows(snapshot)
    addresses = distinct_addresses(rows)
    logger.info(
        "%s: %d Georgia rows, %d distinct addresses with a street (%d rows "
        "without one)",
        snapshot,
        rows.height,
        addresses.height,
        int(rows["address_id"].null_count()),
    )
    if not args.report_only:
        run_batches(snapshot, addresses, args.batch_size, args.force)
    result = report(snapshot, rows)
    text = json.dumps(result, indent=2)
    print(text)
    if args.report_json:
        args.report_json.parent.mkdir(parents=True, exist_ok=True)
        args.report_json.write_text(text + "\n")


if __name__ == "__main__":
    main()

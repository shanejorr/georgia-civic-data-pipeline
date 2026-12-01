"""Stage 6 — copy confirmed filings into bronze under stable names and emit the
machine-readable index the transform and the public links doc both read.

Bronze filenames are flat, in one directory. scripts/check_bronze_freshness.py
now walks subdirectories too (keyed by relative path), so the flat layout is a
convention kept for the links doc and the checksum table, not a gate
requirement.
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

import polars as pl

from .paths import BRONZE, COUNTIES_PARQUET  # noqa: E402
from .paths import CACHE as ROOT  # noqa: E402

FIPS = dict(
    pl.read_parquet(COUNTIES_PARQUET).select("county_name", "county_fips").iter_rows()
)


def canonical(url: str) -> str:
    """Scheme-, www- and trailing-slash-insensitive identity for a page."""
    u = re.sub(r"^https?://", "", url.split("#")[0])
    u = re.sub(r"^www\.", "", u)
    return u.rstrip("/").lower()


def _dedupe_by_canonical_url(records: list[dict]) -> list[dict]:
    """Keep one record per canonical URL, preferring the richest capture."""
    best: dict[str, dict] = {}
    for r in records:
        key = canonical(r["url"])
        cur = best.get(key)
        score = (
            r.get("text_method") not in (None, "none"),
            r.get("kind") != "other",
            r.get("data_blocks") or 0,
            r.get("text_len") or 0,
        )
        cur_score = (
            (
                cur.get("text_method") not in (None, "none"),
                cur.get("kind") != "other",
                cur.get("data_blocks") or 0,
                cur.get("text_len") or 0,
            )
            if cur
            else None
        )
        if cur is None or score > cur_score:
            best[key] = r
    return list(best.values())


def _drop_listing_pages(records: list[dict]) -> list[dict]:
    """Drop a host's root or /blog page when its per-quarter posts were kept.

    Jeff Davis publishes one post per quarter and reprints all of them on the
    site root and on /blog; keeping those would triple-count the county.
    """
    posts_by_host: dict[str, int] = {}
    for r in records:
        if r["kind"] != "html":
            continue
        parts = canonical(r["url"]).split("/", 1)
        if len(parts) > 1 and parts[1] not in ("", "blog"):
            posts_by_host[parts[0]] = posts_by_host.get(parts[0], 0) + 1
    out = []
    for r in records:
        if r["kind"] == "html":
            parts = canonical(r["url"]).split("/", 1)
            tail = parts[1] if len(parts) > 1 else ""
            if tail in ("", "blog") and posts_by_host.get(parts[0], 0) > 0:
                continue
        out.append(r)
    return out


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", (s or "").lower()).strip("_")


def main(classified: Path) -> list[dict]:
    rows = [
        json.loads(line) for line in classified.read_text().splitlines() if line.strip()
    ]
    filings = [r for r in rows if r["is_filing"]]

    # Three kinds of duplicate have to collapse, in this order.
    #
    # 1. A saved HTML page is byte-unstable — session tokens, timestamps and
    #    cache-busting query strings differ between fetches — so the same page
    #    reached as `http://x.com/p` and `https://www.x.com/p` yields two
    #    different SHAs. Dedupe on the *canonical URL* first, or one county's
    #    page is counted three times.
    filings = _dedupe_by_canonical_url(filings)
    # 2. A site's root or /blog page reprints the per-quarter posts it links;
    #    drop it when those posts were themselves collected.
    filings = _drop_listing_pages(filings)
    # 3. Identical bytes reachable from two URLs (an index page and a news post
    #    linking the same PDF). Keep one file, keep the other URLs.
    by_sha: dict[str, dict] = {}
    for r in sorted(
        filings, key=lambda x: (str(x.get("county")), len(x["url"]), x["url"])
    ):
        cur = by_sha.get(r["sha256"])
        if cur is None:
            by_sha[r["sha256"]] = {
                **r,
                "alt_urls": list(r.get("alternate_urls") or []),
            }
        elif r["url"] != cur["url"] and r["url"] not in cur["alt_urls"]:
            cur["alt_urls"].append(r["url"])

    if BRONZE.exists():
        for pattern in (
            "*.pdf",
            "*.html",
            "*.docx",
            "*.xlsx",
            "*.jpg",
            "*.jpeg",
            "*.png",
            "*.tif",
            "*.tiff",
        ):
            for stale in BRONZE.glob(pattern):
                stale.unlink()
    BRONZE.mkdir(parents=True, exist_ok=True)

    used: dict[str, int] = {}
    index = []
    for r in sorted(
        by_sha.values(),
        key=lambda x: (
            str(x.get("county")),
            x["year"] or 0,
            x["quarter"] or 0,
            x["sha256"],
        ),
    ):
        county = r.get("county")
        base = slug(county) if county else "unattributed"
        if r["year"] and r["quarter"]:
            period = f"{r['year']}_q{r['quarter']}"
        elif r["year"]:
            period = f"{r['year']}_qunknown"
        else:
            period = "period_unknown"
        stem = f"{base}_{period}"
        n = used.get(stem, 0) + 1
        used[stem] = n
        ext = {
            "html": ".html",
            "docx": ".docx",
            "xlsx": ".xlsx",
        }.get(r["kind"], ".pdf")
        if r["kind"] == "image":
            ext = Path(r["path"]).suffix
        name = f"{stem}{ext}" if n == 1 else f"{stem}_v{n}{ext}"
        dest = BRONZE / name
        shutil.copyfile(r["path"], dest)
        index.append(
            {
                "file": name,
                "county_name": county or "",
                "county_fips": FIPS.get(county, ""),
                "county_source": r["county_source"],
                "facility_name_in_report": r.get("facility_text") or "",
                "stated_year": r["year"] or "",
                "stated_quarter": r["quarter"] or "",
                "year_source": r["year_source"],
                "quarter_source": r["quarter_source"],
                "statutory_row_repeats": r.get("data_blocks", ""),
                "covers_multiple_periods": "yes"
                if r.get("covers_multiple_quarters")
                else "no",
                "file_format": r["kind"],
                "text_extraction": r["text_method"],
                "source_url": r["url"],
                "alternate_urls": " | ".join(r["alt_urls"]),
                "found_on_page": r.get("from") or "",
                "sha256": hashlib.sha256(dest.read_bytes()).hexdigest(),
                "bytes": dest.stat().st_size,
            }
        )

    out = BRONZE / "report_index.csv"
    with out.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(index[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(index)
    counties = {i["county_name"] for i in index if i["county_name"]}
    print(f"bronze files: {len(index)}  counties: {len(counties)}")
    return index


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "classified.jsonl"))

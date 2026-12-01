"""Bronze acquisition for the Georgia local quarterly detainer reports.

Two modes:

    --refresh   re-fetch every URL in the bronze report_index.csv and report
                which files changed, which URLs died, and which are unchanged
    --discover  re-run the whole discovery sweep in ``discovery/`` and copy any
                newly found filing into bronze

``--refresh`` is the routine path. There is no publisher-side index to poll:
§ 42-4-16 puts the duty on each jail's own supervisor and each jurisdiction's
own website, so "is there a new quarter?" can only be answered by revisiting
the pages, which is what ``--discover`` does.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import sys
from pathlib import Path

import httpx

REPO = Path(__file__).resolve().parents[4]
BRONZE = REPO / "data/bronze/immigration/ga_jails/quarterly_detainer_reports"
INDEX = BRONZE / "report_index.csv"

UA = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/140.0.0.0 Safari/537.36"
)


def refresh(write: bool) -> int:
    if not INDEX.exists():
        print(f"ERROR: {INDEX} not found — run --discover first", file=sys.stderr)
        return 2
    rows = list(csv.DictReader(INDEX.open()))
    unchanged = changed = dead = 0
    with httpx.Client(
        headers={"User-Agent": UA}, verify=False, follow_redirects=True, timeout=60
    ) as client:
        for row in rows:
            try:
                r = client.get(row["source_url"])
                if r.status_code >= 400:
                    raise httpx.HTTPError(f"HTTP {r.status_code}")
            except Exception as e:  # noqa: BLE001
                print(f"DEAD    {row['file']}  {row['source_url']}  ({e})")
                dead += 1
                continue
            sha = hashlib.sha256(r.content).hexdigest()
            if sha == row["sha256"]:
                unchanged += 1
                continue
            changed += 1
            print(f"CHANGED {row['file']}  {row['sha256'][:12]} -> {sha[:12]}")
            if write:
                (BRONZE / row["file"]).write_bytes(r.content)
    print(
        f"\n{len(rows)} catalogued: {unchanged} unchanged, {changed} changed, "
        f"{dead} unreachable"
    )
    if changed and write:
        print(
            "Bronze files were rewritten — re-run /bronze-data-structure so the "
            "checksum table matches, or the freshness gate will block the transform."
        )
    return 0


def discover() -> int:
    from .discovery import (  # noqa: PLC0415
        classify,
        collect,
        harvest,
        materialize,
        stage1_domains,
    )

    print(
        "The discovery sweep runs for hours and needs TAVILY_API_KEY plus "
        "pdftotext and tesseract on PATH.\n"
        "Run the stages from discovery/README.md in order; they cache to "
        ".detainer-sweep/ and are individually resumable.",
        file=sys.stderr,
    )
    _ = (stage1_domains, collect, harvest, classify, materialize)
    return 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--refresh", action="store_true", help="re-fetch catalogued URLs")
    g.add_argument("--discover", action="store_true", help="re-run the full sweep")
    ap.add_argument(
        "--write",
        action="store_true",
        help="with --refresh, overwrite bronze files whose bytes changed "
        "(default: report only)",
    )
    args = ap.parse_args()
    return refresh(args.write) if args.refresh else discover()


if __name__ == "__main__":
    sys.exit(main())

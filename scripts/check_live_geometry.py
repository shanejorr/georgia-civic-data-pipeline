"""Check published GeoParquet independently of datacontract-cli.

This checks remote file schema, grain, CRS and valid Georgia MultiPolygons.
The full source-dependent zone validator (coverage, overlaps, school inventory,
and source comparisons) remains a mandatory local transform/approval gate.
No remote objects or local gold files are modified.
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

import numpy as np
import shapely
import yaml

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from src.utils.geo.geoparquet import read_geoparquet  # noqa: E402
from src.utils.s3 import _get_s3_client  # noqa: E402


def check_file(path: Path, schema: dict) -> int:
    frame, geometry = read_geoparquet(path)
    if [*frame.columns, "geometry"] != [p["name"] for p in schema["properties"]]:
        raise ValueError("GeoParquet schema differs from its contract")
    if not frame.height:
        raise ValueError("Empty geometry partition")
    grain = [p["name"] for p in schema["properties"] if p.get("primaryKey")]
    if not grain or frame.select(grain).is_duplicated().any():
        raise ValueError("Missing or duplicate geometry grain")
    if frame.select(grain).null_count().sum_horizontal().sum():
        raise ValueError("Null geometry grain")
    if not np.all(shapely.is_valid(geometry) & ~shapely.is_empty(geometry)):
        raise ValueError("Invalid or empty geometry")
    if not np.all(shapely.get_type_id(geometry) == 6):
        raise ValueError("Expected MultiPolygons")
    bounds = shapely.bounds(geometry)
    if (
        not np.isfinite(bounds).all()
        or not (
            (bounds[:, 0] >= -85.7)
            & (bounds[:, 1] >= 30.3)
            & (bounds[:, 2] <= -80.7)
            & (bounds[:, 3] <= 35.1)
        ).all()
    ):
        raise ValueError("Geometry is outside Georgia lon/lat bounds")
    return frame.height


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog-root", type=Path, default=REPO)
    parser.add_argument("--bucket", required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    status = yaml.safe_load((args.catalog_root / "topic-status.yaml").read_text())[
        "topics"
    ]
    results = []
    try:
        topics = {
            key: entry
            for key, entry in status.items()
            if entry.get("approved") and entry.get("kind") == "geometry"
        }
        client = _get_s3_client() if topics else None
        for key in topics:
            main, _, topic = key.split("/")
            contract = yaml.safe_load(
                (
                    args.catalog_root / "contracts" / main / f"{topic}.odcs.yaml"
                ).read_text()
            )
            schema = contract["schema"][0]
            keys = [
                obj["Key"]
                for page in client.get_paginator("list_objects_v2").paginate(
                    Bucket=args.bucket, Prefix=f"{main}/{topic}/"
                )
                for obj in page.get("Contents", [])
                if obj["Key"].endswith("/zones.parquet")
            ]
            if not keys:
                raise ValueError(f"No geometry partitions for {key}")
            for object_key in keys:
                with tempfile.TemporaryDirectory() as scratch:
                    path = Path(scratch) / "zones.parquet"
                    client.download_file(args.bucket, object_key, str(path))
                    rows = check_file(path, schema)
                results.append({"key": object_key, "rows": rows})
        report = {"passed": True, "bucket": args.bucket, "partitions": results}
    except Exception as exc:  # noqa: BLE001 - preserve concise failure evidence
        report = {"passed": False, "error": type(exc).__name__, "partitions": results}
    report["scope"] = "Published schema/grain/geometry; full source checks run locally"
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2) + "\n")
    print(
        f"Geometry: {'PASS' if report['passed'] else 'FAIL'}, {len(results)} partitions"
    )
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

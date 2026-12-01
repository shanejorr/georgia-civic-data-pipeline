"""CI gate for the generated ODCS contracts. Sibling to check_approved_topics.py.

Covers both **fact** contracts (one per approved topic, discovered
from ``topic-status.yaml``) and the **dimension** contracts under
``contracts/education/_dimensions/`` and ``contracts/_dimensions/`` (discovered
by glob, since dimensions are not in ``topic-status.yaml``).

Two modes:

  Default (fast, no network, no AWS):
    * coverage   -- every approved topic has a committed contract,
                    AND the six expected dimension contracts exist
    * lint       -- `datacontract lint` passes for every contract (fact + dim)
    * type-guard -- every quality check declares a `type` (ODCS defaults to
                    `library`; a SQL check missing `type: sql` is SILENTLY
                    skipped at test time, so guard it statically here)

  --s3-test (heavy, needs R2 creds in env; intended for a scheduled job):
    * runs `datacontract test --server <s3 server> --output-format json` per
      contract (fact + dim; the s3 server is named ``s3_gold`` in both)
    * asserts declared checks pass; replaces unsupported Parquet type and
      generic PK/FK semantics with strict physical-schema, NULL-aware grain,
      and composite FK checks through the platform's R2 query engine
    * CHECK-COUNT ASSERTION: the number of quality checks that actually ran
      (category == "quality") equals the number declared in the contract --
      catching any silent-skip regression on real data.

Exit codes: 0 ok | 1 failures | 2 setup error.

    uv run python scripts/check_contracts.py
    uv run python scripts/check_contracts.py --s3-test [-j 5]
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlparse

import yaml

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
CONTRACTS_DIR = REPO / "contracts"
STATUS_FILE = REPO / "topic-status.yaml"
DC = shutil.which("datacontract")


def check_physical_schema_and_grain(cur, doc: dict) -> int:
    """Check every Parquet footer and NULL-aware full-grain uniqueness.

    datacontract-cli explicitly cannot check Parquet physical types, and its
    generic PK checks reject nullable geography at broader detail levels.
    Neither limitation may silently weaken live conformance.
    """
    physical_types = {
        "int": "INTEGER",
        "bigint": "BIGINT",
        "double": "DOUBLE",
        "float": "FLOAT",
        "string": "VARCHAR",
        "boolean": "BOOLEAN",
        "date": "DATE",
    }
    schema = doc["schema"][0]
    properties = schema["properties"]
    expected = [(p["name"], physical_types[p["physicalType"]]) for p in properties]
    server = next(s for s in doc["servers"] if s["server"] == "s3_gold")
    location = server["location"]
    actual: dict[str, list] = defaultdict(list)
    for file, name, dtype in cur.execute(
        "SELECT file_name, name, duckdb_type FROM parquet_schema(?) "
        "WHERE duckdb_type IS NOT NULL",
        [location],
    ).fetchall():
        actual[file].append((name, dtype))
    if not actual:
        raise ValueError("No Parquet files to validate")
    for columns in actual.values():
        if columns != expected:
            raise ValueError("Physical Parquet schema/type/order differs from contract")
    grain = [p["name"] for p in properties if p.get("primaryKey")]
    if not grain:
        raise ValueError("Contract has no primary-key grain")
    quoted = ", ".join('"' + c.replace('"', '""') + '"' for c in grain)
    duplicate = cur.execute(
        "SELECT 1 FROM read_parquet(?, hive_partitioning=false) "
        f"GROUP BY {quoted} HAVING COUNT(*) > 1 LIMIT 1",
        [location],
    ).fetchone()
    if duplicate:
        raise ValueError("Duplicate full-grain rows (including NULL geography)")
    return len(actual)


def foreign_key_descriptors(schema: dict) -> list[dict]:
    """Resolve fact descriptors and dimension-column ODCS relationships."""
    custom = schema.get("customProperties", [])
    foreign_keys = list(
        next(
            (p["value"] for p in custom if p["property"] == "foreign_keys"),
            [],
        )
    )
    if any(
        p["property"] == "entity_kind" and p["value"] == "dimension" for p in custom
    ):
        for prop in schema.get("properties", []):
            for relationship in prop.get("relationships", []):
                target, separator, column = relationship["to"].rpartition(".")
                if not separator or not target or not column:
                    raise ValueError(
                        "Dimension foreign key has no target object/column"
                    )
                foreign_keys.append(
                    {
                        "column": prop["name"],
                        "source_columns": [prop["name"]],
                        "target_object": target,
                        "target_columns": [column],
                    }
                )
    return foreign_keys


def check_foreign_key_membership(cur, doc: dict, dimensions: dict[str, str]) -> None:
    foreign_keys = foreign_key_descriptors(doc["schema"][0])
    location = next(s["location"] for s in doc["servers"] if s["server"] == "s3_gold")

    def quote(name):
        return '"' + name.replace('"', '""') + '"'

    for fk in foreign_keys:
        target = dimensions.get(fk["target_object"])
        if not target:
            raise ValueError("Foreign key has no dimension contract")
        joins = " AND ".join(
            f"f.{quote(source)} IS NOT DISTINCT FROM d.{quote(target_column)}"
            for source, target_column in zip(
                fk.get("source_columns", fk["target_columns"]),
                fk["target_columns"],
                strict=True,
            )
        )
        orphan = cur.execute(
            "SELECT 1 FROM read_parquet(?, hive_partitioning=false) f "
            f"WHERE f.{quote(fk['column'])} IS NOT NULL AND NOT EXISTS "
            "(SELECT 1 FROM read_parquet(?, hive_partitioning=false) d "
            f"WHERE {joins}) LIMIT 1",
            [location, target],
        ).fetchone()
        if orphan:
            raise ValueError("Foreign key does not resolve on its full target key")


def check_r2_schema_and_grain(doc: dict, bucket: str) -> int:
    from src.api.sql import GoldQueryEngine
    from src.utils.dimension_contracts import iter_dimension_metadata

    endpoint = os.environ.get("DATACONTRACT_S3_ENDPOINT_URL", "")
    if not endpoint:
        raise ValueError("DATACONTRACT_S3_ENDPOINT_URL is required for R2")
    engine = GoldQueryEngine(
        source="s3",
        bucket=None,
        gold_root=None,
        r2_account_id=urlparse(endpoint).hostname.split(".")[0],
        r2_access_key_id=os.environ.get("DATACONTRACT_S3_ACCESS_KEY_ID"),
        r2_secret_access_key=os.environ.get("DATACONTRACT_S3_SECRET_ACCESS_KEY"),
    )
    try:
        dimensions = {}
        for meta in iter_dimension_metadata(CONTRACTS_DIR):
            dimension = yaml.safe_load(contract_for_bucket(meta.source_path, bucket))
            dimensions[meta.name] = next(
                s["location"] for s in dimension["servers"] if s["server"] == "s3_gold"
            )
        cur = engine.cursor()
        files = check_physical_schema_and_grain(cur, doc)
        check_foreign_key_membership(cur, doc, dimensions)
        return files
    finally:
        engine.close()


# Dimension contracts are not in topic-status.yaml; they live in fixed
# locations and have a known, closed set. Coverage fails if any is missing.
DIMENSION_CONTRACTS: dict[str, Path] = {
    "districts": CONTRACTS_DIR / "education" / "_dimensions" / "districts.odcs.yaml",
    "schools": CONTRACTS_DIR / "education" / "_dimensions" / "schools.odcs.yaml",
    "demographics": CONTRACTS_DIR / "_dimensions" / "demographics.odcs.yaml",
    "counties": CONTRACTS_DIR / "_dimensions" / "counties.odcs.yaml",
    "tracts": CONTRACTS_DIR / "_dimensions" / "tracts.odcs.yaml",
    "block_groups": CONTRACTS_DIR / "_dimensions" / "block_groups.odcs.yaml",
    "places": CONTRACTS_DIR / "_dimensions" / "places.odcs.yaml",
    "place_counties": CONTRACTS_DIR / "_dimensions" / "place_counties.odcs.yaml",
}


def approved_topics() -> list[tuple[str, str]]:
    """(main_topic, topic) for every approved topic, any main topic."""
    topics = yaml.safe_load(STATUS_FILE.read_text())["topics"]
    out = []
    for key, meta in sorted(topics.items()):
        if (meta or {}).get("approved"):
            parts = key.split("/")
            out.append((parts[0], "/".join(parts[2:])))
    return out


def contract_path(main: str, topic: str) -> Path:
    return CONTRACTS_DIR / main / f"{topic}.odcs.yaml"


def is_geometry_contract(path: Path) -> bool:
    """True for a geometry-table contract (schema ``contract_kind: geometry``).

    Mirrors ``src.utils.contract_emitter.is_geometry_contract`` without
    importing the package, so this CI script stays dependency-light.
    """
    if not path.exists():
        return False
    doc = yaml.safe_load(path.read_text()) or {}
    for obj in doc.get("schema") or []:
        for cp in obj.get("customProperties") or []:
            if cp.get("property") == "contract_kind":
                return cp.get("value") == "geometry"
    return False


def discover_dimension_contracts() -> list[Path]:
    """Glob the dimension contracts under the two ``_dimensions`` locations."""
    found: list[Path] = []
    dim_dirs = [CONTRACTS_DIR / "_dimensions"]
    dim_dirs.extend(
        sorted(
            p / "_dimensions"
            for p in CONTRACTS_DIR.iterdir()
            if p.is_dir()
            and not p.name.startswith("_")
            and (p / "_dimensions").is_dir()
        )
    )
    for dim_dir in dim_dirs:
        found.extend(sorted(dim_dir.glob("*.odcs.yaml")))
    return found


def declared_quality_count(path: Path) -> int:
    doc = yaml.safe_load(path.read_text())
    return sum(len(s.get("quality", []) or []) for s in doc.get("schema", []))


def s3_server_name(path: Path) -> str:
    """Name of the contract's ``s3``-type server (``s3_gold`` for fact + dim).

    Generalized so the dimension pass works even if a future dim contract
    names its S3 server differently — falls back to ``s3_gold``.
    """
    doc = yaml.safe_load(path.read_text())
    for srv in doc.get("servers", []) or []:
        if srv.get("type") == "s3":
            return srv.get("server", "s3_gold")
    return "s3_gold"


def lint_and_type_guard(path: Path, label: str | None = None) -> list[str]:
    """Run ``datacontract lint`` + the static quality-`type` guard on one contract.

    Contract-shape-agnostic: works on fact and dimension contracts alike.
    Returns a list of failure messages (empty == clean).
    """
    name = label or path.name
    failures: list[str] = []
    res = subprocess.run([DC, "lint", str(path)], capture_output=True, text=True)
    if res.returncode != 0:
        failures.append(f"LINT FAILED: {name}\n{res.stdout[-500:]}{res.stderr[-500:]}")
    doc = yaml.safe_load(path.read_text())
    for s in doc.get("schema", []):
        for q in s.get("quality", []) or []:
            if "type" not in q:
                failures.append(
                    f"SILENT-SKIP RISK: {name} quality check "
                    f"'{q.get('name', '?')}' has no `type` "
                    "(would be skipped at test time)"
                )
    return failures


def discover_all_fact_contracts() -> list[Path]:
    """Every committed fact contract, regardless of approval state.

    Used by ``--all`` during a rebuild window when nothing is approved yet but
    re-emitted contracts should still lint.
    """
    found: list[Path] = []
    for main_dir in sorted(CONTRACTS_DIR.iterdir()):
        if main_dir.is_dir() and not main_dir.name.startswith("_"):
            found.extend(sorted(main_dir.glob("*.odcs.yaml")))
    return found


def fast_checks(all_contracts: bool = False) -> int:
    failures: list[str] = []
    contracts: list[Path] = []

    # 1) fact coverage. Approval-driven by default; --all lints every
    # committed fact contract and skips the coverage assertion (mid-rebuild,
    # coverage of unapproved topics is expected to be partial).
    if all_contracts:
        contracts = discover_all_fact_contracts()
    else:
        for main, topic in approved_topics():
            p = contract_path(main, topic)
            if not p.exists():
                failures.append(
                    f"MISSING contract: {p.relative_to(REPO)} "
                    "(run scripts/generate_contracts.py)"
                )
            else:
                contracts.append(p)

    # 1b) dimension coverage -- the six expected dim contracts must exist
    # (run scripts/generate_dimension_contracts.py to (re)emit them).
    dim_contracts: list[Path] = []
    for dim_name, dim_path in DIMENSION_CONTRACTS.items():
        if not dim_path.exists():
            failures.append(
                f"MISSING dimension contract: {dim_path.relative_to(REPO)} "
                f"({dim_name}; run scripts/generate_dimension_contracts.py)"
            )
        else:
            dim_contracts.append(dim_path)
    # Surface any extra dim contracts we discover but don't expect (lint them too).
    for p in discover_dimension_contracts():
        if p not in dim_contracts and p.exists():
            dim_contracts.append(p)

    # 2) lint + 3) static type-guard (fact + dimension contracts)
    for p in contracts:
        failures.extend(lint_and_type_guard(p))
    for p in dim_contracts:
        failures.extend(lint_and_type_guard(p, label=f"_dimensions/{p.name}"))

    print(
        f"Fast checks: {len(contracts)} fact contracts + "
        f"{len(dim_contracts)} dimension contracts | "
        f"lint+type-guard {'PASS' if not failures else 'FAIL'}"
    )
    for f in failures:
        print(f"  - {f}")
    return 1 if failures else 0


def _test_contract(args: tuple[str, Path, str]) -> tuple[str, bool, str]:
    """Run ``datacontract test`` against the contract's S3 server.

    ``args`` is ``(label, path)``. The s3 server name is detected from the
    contract (``s3_gold`` for both fact and dim contracts today). Asserts the
    overall result is ``passed`` and that the quality-check count run equals
    the count declared (the CHECK-COUNT assertion).
    """
    label, p, bucket = args
    if not p.exists():
        return label, False, "missing contract"
    server = s3_server_name(p)
    # Rewrite only a temporary copy, including quality SQL with explicit S3 paths.
    # Committed contracts always retain their canonical production location.
    with tempfile.NamedTemporaryFile(suffix=".odcs.yaml", delete=False) as tf:
        candidate = Path(tf.name)
    source_doc = yaml.safe_load(contract_for_bucket(p, bucket))
    candidate_doc = yaml.safe_load(contract_for_bucket(p, bucket))
    for schema in candidate_doc["schema"]:
        fk_columns = {fk["column"] for fk in foreign_key_descriptors(schema)}
        for prop in schema["properties"]:
            if prop["name"] in fk_columns:
                # CLI relationships cannot resolve separate dimension contracts
                # and flatten composite joins. Verify every declared FK below.
                prop.pop("relationships", None)
            if prop.get("primaryKey"):
                # Broader detail rows legitimately have NULL geography. The
                # independent full-grain check below retains ALL PK columns;
                # retaining only non-null PKs here would test the wrong grain.
                # Explicit required-column checks remain enabled in the CLI.
                prop.pop("primaryKey", None)
                prop.pop("primaryKeyPosition", None)
    candidate.write_text(yaml.safe_dump(candidate_doc, sort_keys=False))
    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as tf:
        rep = tf.name
    try:
        subprocess.run(
            [
                DC,
                "test",
                "--server",
                server,
                "--output-format",
                "json",
                "--output",
                rep,
                str(candidate),
            ],
            capture_output=True,
            text=True,
        )
        report = json.loads(Path(rep).read_text())
    except Exception as e:  # noqa: BLE001
        return label, False, f"test run/parse error: {e}"
    finally:
        Path(rep).unlink(missing_ok=True)
        candidate.unlink(missing_ok=True)

    overall = report.get("result")
    checks = report.get("checks", [])

    def unsupported_parquet_type(check):
        return (
            check.get("result") == "warning"
            and check.get("type") == "field_type"
            and check.get("reason")
            == "Checking types in parquet files is not supported yet."
        )

    failed = [
        c["name"]
        for c in checks
        if c.get("result") not in ("passed", "info") and not unsupported_parquet_type(c)
    ]
    quality_ran = sum(1 for c in checks if c.get("category") == "quality")
    quality_expected = declared_quality_count(p)

    problems = []
    if overall not in ("passed", "warning"):
        problems.append(f"overall={overall}")
    if failed:
        problems.append(f"{len(failed)} failed: {failed[:3]}")
    if quality_ran != quality_expected:
        problems.append(
            f"CHECK-COUNT MISMATCH: ran {quality_ran} quality checks, "
            f"expected {quality_expected} (silent skip?)"
        )
    schema_files = 0
    try:
        schema_files = check_r2_schema_and_grain(source_doc, bucket)
    except Exception as exc:  # noqa: BLE001 - never include credential-bearing SQL
        problems.append(f"physical schema/grain/FK check: {type(exc).__name__}")
    ok = not problems
    detail = (
        f"{len(checks)} checks ({quality_ran} quality); "
        f"physical schema + grain + FKs verified across {schema_files} Parquet files"
        if ok
        else "; ".join(problems)
    )
    return label, ok, detail


def s3_checks(
    jobs: int, bucket: str = "georgia-data-gold", report_path: Path | None = None
) -> int:
    for suffix in ("ACCESS_KEY_ID", "SECRET_ACCESS_KEY"):
        if value := os.environ.get(f"R2_{suffix}"):
            os.environ.setdefault(f"DATACONTRACT_S3_{suffix}", value)
    if account := os.environ.get("R2_ACCOUNT_ID"):
        os.environ.setdefault(
            "DATACONTRACT_S3_ENDPOINT_URL",
            f"https://{account}.r2.cloudflarestorage.com",
        )
    os.environ.setdefault("DATACONTRACT_S3_REGION", "auto")
    required = ("ACCESS_KEY_ID", "SECRET_ACCESS_KEY", "ENDPOINT_URL")
    if missing := [
        key for key in required if not os.environ.get(f"DATACONTRACT_S3_{key}")
    ]:
        names = ", ".join(f"DATACONTRACT_S3_{key}" for key in missing)
        print(
            f"ERROR: --s3-test missing R2 configuration: {names}",
            file=sys.stderr,
        )
        return 2
    # Fact contracts (labeled by topic) + dimension contracts (labeled
    # _dimensions/<name>), both tested against their s3 server with the same
    # CHECK-COUNT assertion.
    # Geometry-table contracts are linted by the fast checks but not tested
    # here: their WKB geometry column is validated by the topic's own geometry
    # validator, which datacontract-cli has no check for.
    targets: list[tuple[str, Path]] = [
        ("/".join((main, topic)), contract_path(main, topic))
        for main, topic in approved_topics()
        if not is_geometry_contract(contract_path(main, topic))
    ]
    for p in discover_dimension_contracts():
        targets.append((f"_dimensions/{p.stem.replace('.odcs', '')}", p))

    results = list(
        ThreadPoolExecutor(max_workers=jobs).map(
            _test_contract, [(label, path, bucket) for label, path in targets]
        )
    )
    excluded = [
        f"{main}/{topic}"
        for main, topic in approved_topics()
        if is_geometry_contract(contract_path(main, topic))
    ]
    if report_path:
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(
            json.dumps(
                {
                    "bucket": bucket,
                    "results": [
                        {"contract": t, "passed": ok, "detail": d}
                        for t, ok, d in results
                    ],
                    "geometry_requires_separate_validation": excluded,
                },
                indent=2,
            )
            + "\n"
        )
    print(f"Geometry contracts excluded from datacontract-cli: {excluded}")
    failures = [(t, d) for t, ok, d in results if not ok]
    for t, ok, d in sorted(results):
        print(f"  {'PASS' if ok else 'FAIL'}  {t:56s} {d}")
    print(
        f"\nS3 conformance: {len(results) - len(failures)}/{len(results)} "
        "contracts passed "
        f"({len(targets) - len(discover_dimension_contracts())} fact + "
        f"{len(discover_dimension_contracts())} dimension)"
    )
    for t, d in failures:
        print(f"  FAIL {t}: {d}")
    return 1 if failures else 0


def contract_for_bucket(path: Path, bucket: str) -> str:
    """Retarget canonical S3 paths without editing the generated contract."""
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,61}[a-z0-9]", bucket):
        raise ValueError("Invalid R2 bucket name")
    text = path.read_text().replace("s3://georgia-data-gold/", f"s3://{bucket}/")
    if endpoint := os.environ.get("DATACONTRACT_S3_ENDPOINT_URL"):
        url = urlparse(endpoint)
        if (
            url.scheme != "https"
            or not re.fullmatch(r"[a-f0-9]{32}\.r2\.cloudflarestorage\.com", url.netloc)
            or url.path not in ("", "/")
            or url.query
            or url.fragment
        ):
            raise ValueError("Expected the account-scoped HTTPS R2 endpoint")
        doc = yaml.safe_load(text)
        # datacontract-cli 1.2.9 reads the endpoint from server.endpointUrl;
        # DATACONTRACT_S3_ENDPOINT_URL alone is not consumed by its S3 engine.
        for server in doc.get("servers", []):
            if server.get("type") == "s3":
                server["endpointUrl"] = endpoint.rstrip("/")
        text = yaml.safe_dump(doc, sort_keys=False)
    return text


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--s3-test",
        action="store_true",
        help="run datacontract test against S3 (needs creds)",
    )
    ap.add_argument(
        "-j", "--jobs", type=int, default=5, help="parallelism for --s3-test"
    )
    ap.add_argument(
        "--all",
        action="store_true",
        help="lint every committed fact contract (not just approved topics)",
    )
    ap.add_argument(
        "--bucket", default="georgia-data-gold", help="R2 conformance target"
    )
    ap.add_argument(
        "--catalog-root", type=Path, default=REPO, help="Contract/status input tree"
    )
    ap.add_argument("--report", type=Path, help="Write a JSON conformance summary")
    args = ap.parse_args()
    global CONTRACTS_DIR, STATUS_FILE, DIMENSION_CONTRACTS
    args.catalog_root = args.catalog_root.resolve()
    CONTRACTS_DIR = args.catalog_root / "contracts"
    STATUS_FILE = args.catalog_root / "topic-status.yaml"
    DIMENSION_CONTRACTS = {
        name: args.catalog_root / path.relative_to(REPO)
        for name, path in DIMENSION_CONTRACTS.items()
    }

    if DC is None:
        print(
            "ERROR: `datacontract` not on PATH. "
            "Install: uv tool install 'datacontract-cli[all]'",
            file=sys.stderr,
        )
        return 2
    if not STATUS_FILE.exists():
        print(f"ERROR: {STATUS_FILE} not found", file=sys.stderr)
        return 2

    rc = fast_checks(all_contracts=args.all)
    if args.s3_test:
        rc = s3_checks(args.jobs, args.bucket, args.report) or rc
    return rc


if __name__ == "__main__":
    sys.exit(main())

"""Gold is byte-identical at any polars thread count.

The approval hashes in ``topic-status.yaml`` hash gold bytes, so a transform
whose floats change in the last bit with ``POLARS_MAX_THREADS`` reads as drift
on every re-run. Polars ties two things to the thread count: the chunk layout
of a parallel read, sort, filter or join (and a column sum adds per-chunk
partial sums; ``col / literal`` on a one-row chunk is a true division where
longer chunks multiply by the reciprocal), and the partitioned group_by, which
adds one partial aggregate per thread. These tests pin the shared toolkit's
guards: the single-chunk read, ``POLARS_NO_PARTITION``, and an end-to-end run
of the shared read -> aggregate -> harmonize -> export path at two thread
counts in separate processes (the thread pool is fixed per process).

A column-wide float sum over a large frame still adds one partial sum per
thread, so ``src/etl/__init__.py`` also pins the thread pool of every ETL run
to ``ETL_POLARS_THREADS``. The last tests check that pin: an ETL import sizes
the pool to it whatever ``POLARS_MAX_THREADS`` says, even after polars itself
was imported, and the shared toolkit alone does not (so the thread-count
tests above still run at the counts they ask for).
"""

from __future__ import annotations

import hashlib
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import polars as pl
import pytest

from src.utils import transformers
from src.utils.readers import read_bronze_file

REPO = Path(__file__).resolve().parents[1]

# Read -> rate -> low-cardinality float aggregates -> harmonize -> export,
# through the shared functions every transform uses; prints a hash of the
# gold bytes. Before the fix this gave a different hash at 1, 2 and 10 threads.
PIPELINE = """
import hashlib, sys
from pathlib import Path
import polars as pl
from src.utils.readers import read_bronze_file
from src.utils.transformers import export_to_parquet, harmonize_columns

csv, out = Path(sys.argv[1]), Path(sys.argv[2])
df = read_bronze_file(csv).with_columns(rate=pl.col("pct") / 100.0)
aggs = [
    pl.col("v").sum().alias("v_sum"),
    pl.col("v").mean().alias("v_mean"),
    pl.col("rate").sum().alias("rate_sum"),
]
cols = ["year", "k", "v_sum", "v_mean", "rate_sum"]
by_k = df.group_by("year", "k").agg(aggs).select(cols)
total = df.group_by("year").agg(pl.lit("all").alias("k"), *aggs).select(cols)
frames = harmonize_columns([by_k, total], cols, {"k": pl.Utf8})
export_to_parquet(pl.concat(frames), out, cols)
h = hashlib.sha256()
for p in sorted(out.rglob("*.parquet")):
    h.update(p.relative_to(out).as_posix().encode() + p.read_bytes())
print(h.hexdigest())
"""


def _write_bronze_csv(path: Path, n: int = 200_000) -> Path:
    """A CSV big enough for polars to read in many chunks, with floats whose
    sums are sensitive to addition order (magnitudes from 1e-3 to 1e6)."""
    rng = np.random.default_rng(28)
    pl.DataFrame(
        {
            "year": rng.integers(2020, 2023, n),
            "k": rng.integers(0, 8, n).astype(str),
            "v": rng.random(n) * 10.0 ** rng.integers(-3, 7, n),
            "pct": np.round(rng.random(n) * 100, 1),
        }
    ).write_csv(path)
    return path


@pytest.fixture(scope="module")
def bronze_csv(tmp_path_factory) -> Path:
    return _write_bronze_csv(tmp_path_factory.mktemp("determinism") / "bronze.csv")


def test_read_bronze_file_returns_a_single_chunk(bronze_csv: Path) -> None:
    df = read_bronze_file(bronze_csv)
    assert df.n_chunks("all") == [1] * df.width
    df, loss = read_bronze_file(bronze_csv, return_loss=True)
    assert df.n_chunks("all") == [1] * df.width
    assert loss["parsed_rows"] == loss["raw_rows"] == 200_000


def test_transformers_import_disables_partitioned_group_by() -> None:
    assert transformers is not None
    assert os.environ.get("POLARS_NO_PARTITION") == "1"


def test_export_writes_identical_bytes_for_any_chunk_layout(tmp_path: Path) -> None:
    df = pl.DataFrame(
        {"year": [2024] * 6, "k": list("abcdef"), "v": [0.1, 0.2, 0.3, 1e6, 3.1, 7.7]}
    )
    chunked = pl.concat([df.slice(0, 1), df.slice(1, 2), df.slice(3)], rechunk=False)
    assert chunked.n_chunks() == 3
    transformers.export_to_parquet(df, tmp_path / "a", ["year", "k", "v"])
    transformers.export_to_parquet(chunked, tmp_path / "b", ["year", "k", "v"])
    a = (tmp_path / "a/year=2024/data.parquet").read_bytes()
    b = (tmp_path / "b/year=2024/data.parquet").read_bytes()
    assert hashlib.sha256(a).digest() == hashlib.sha256(b).digest()


def test_shared_pipeline_gold_is_identical_across_thread_counts(
    tmp_path: Path, bronze_csv: Path
) -> None:
    digests = []
    for n in ("1", "2", "10"):
        out = tmp_path / f"gold_t{n}"
        env = {**os.environ, "POLARS_MAX_THREADS": n}
        env.pop("POLARS_NO_PARTITION", None)  # the toolkit must set it itself
        run = subprocess.run(
            [sys.executable, "-c", PIPELINE, str(bronze_csv), str(out)],
            cwd=REPO,
            env=env,
            capture_output=True,
            text=True,
            check=True,
        )
        digests.append(run.stdout.strip())
    assert len(set(digests)) == 1, f"gold bytes differ at 1, 2, 10 threads: {digests}"


def _pool_size(code: str, polars_max_threads: str) -> int:
    """Thread pool size polars reports after ``code`` runs in a fresh
    process started with ``POLARS_MAX_THREADS=polars_max_threads``."""
    env = {**os.environ, "POLARS_MAX_THREADS": polars_max_threads}
    run = subprocess.run(
        [
            sys.executable,
            "-c",
            code + "\nimport polars as pl\n"
            "pl.DataFrame({'a': [1]}).sum()\nprint(pl.thread_pool_size())",
        ],
        cwd=REPO,
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    return int(run.stdout.strip().splitlines()[-1])


def test_etl_pin_fits_both_machines() -> None:
    from src import etl

    # Within both machines' physical cores (the Linux box has 6); see the
    # src/etl docstring before changing it: a new pin can change gold bytes.
    assert etl.ETL_POLARS_THREADS == "10"


@pytest.mark.parametrize(
    "code",
    [
        # What ``python -m src.etl...`` does: the package before polars.
        "import src.etl.education.build_dimensions",
        # polars imported (no query run) before the ETL package.
        "import polars\nimport src.etl",
    ],
)
def test_etl_import_pins_the_thread_pool(code: str) -> None:
    assert _pool_size(code, "3") == 10


def test_shared_toolkit_alone_keeps_the_requested_thread_count() -> None:
    code = "import src.utils.transformers\nimport src.utils.readers"
    assert _pool_size(code, "2") == 2

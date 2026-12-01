"""ETL pipeline modules.

Gold must be byte-reproducible on both of Shane's machines (the approval
hashes in ``topic-status.yaml`` hash gold bytes). ``src.utils.transformers``
turns off polars' partitioned group_by and the readers and exporters fix the
chunk layout, so the shared toolkit's results do not depend on the thread
count. A column-wide float sum over a large frame still can: polars splits it
into one partial sum per thread and adds the partials, so the last bit moves
with ``POLARS_MAX_THREADS``. This module pins the thread pool for every ETL
run, so that case is reproducible too.

Every ETL entry point (``python -m src.etl...``, including the transforms
``scripts/generate_contracts.py`` runs) imports this package before any
polars query runs. Polars sizes its thread pool from ``POLARS_MAX_THREADS``
when the first query runs, not at import, so setting the variable here is
early enough even when polars is already imported.

``ETL_POLARS_THREADS`` is 10, the Mac's default pool size (M2 Pro, 10
cores), at which the approved gold was built: any other value moves the last
bit of some approved floats (a 4-thread run changed two untouched
student-growth-model topics by 1e-16) and would force re-approvals. The Dell
XPS (6 cores, 12 threads) runs 10 threads fine. The pin overrides a
``POLARS_MAX_THREADS`` already in the environment: a value set in a shell
profile cannot be told from a deliberate one, and any value other than the
pin can change gold bytes. The pin does not make the bytes
independent of the CPU architecture; it removes the thread count as a cause.
"""

import logging
import os
import sys

ETL_POLARS_THREADS = "10"

_previous = os.environ.get("POLARS_MAX_THREADS")
if _previous not in (None, ETL_POLARS_THREADS):
    logging.getLogger(__name__).warning(
        "POLARS_MAX_THREADS=%s in the environment replaced by the ETL pin %s "
        "(src/etl/__init__.py)",
        _previous,
        ETL_POLARS_THREADS,
    )
os.environ["POLARS_MAX_THREADS"] = ETL_POLARS_THREADS

if "polars" in sys.modules:
    # A query ran before this import only if the caller ran one (an ETL
    # entry point never does): the pool then has the size it was created
    # with, and this pin cannot change it.
    _size = sys.modules["polars"].thread_pool_size()
    if _size != int(ETL_POLARS_THREADS):
        logging.getLogger(__name__).warning(
            "polars thread pool already has %d threads, not the ETL pin %s: "
            "a polars query ran before src.etl was imported",
            _size,
            ETL_POLARS_THREADS,
        )

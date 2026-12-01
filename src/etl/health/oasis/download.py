"""Pull OASIS Data Table Tool responses into bronze (``health/oasis/dtt_<module>``).

OASIS is Georgia DPH's Online Analytical Statistical Information System. Each
Data Table Tool page (``https://oasis.state.ga.us/dtt/<module>``) answers its
Get Data button with ``POST /dtt/<Module>/GetData``. This extractor sends the
same request the page would, built from the page's own script and option
lists (``_dtt.py``), with the session cookie and anti-forgery token the page
gives any visitor; no login is involved.

What it pulls (``docs/health-data-sources.md``, "OASIS" and "Bronze plan"):

- every measure the module offers, for Georgia and its 159 counties (plus
  "Unknown Georgia County" where offered; the Rural and Non-Rural rows are
  skipped), one year per request, 2000 on;
- one request per breakdown, never crossing anything else: none (all
  totals), race x ethnicity (crossed; also carries race-only and
  ethnicity-only rows), sex, SES vulnerability, and where the page offers
  them payer and the birth-specific lists (mother's age, gestational age,
  birthweight). Age and education are not breakdowns; age is pulled only as
  the life-table input (age x sex and age x race x ethnicity, all causes, from
  mortality and population);
- for modules with causes, every cause of every cause grouping, in batches
  sized so a request stays near :data:`CELL_BUDGET` cells (measured:
  a 43,470-row x 8-measure mortality request takes about 85 s).

Each request is saved as two files in ``{dtt_dir}/{year}/``: the raw response,
gzipped as returned (``<stem>.json.gz``), and the exact request body
(``<stem>.request.json``); the response holds row headers and a flat value
list but not the measure names or years, so the request is needed to read it.
``<stem>`` is ``{module}_{year}[_{grouping}_c{NN}][_g{NN}]_{breakdown}``. The
page script and option lists used are saved once under ``{dtt_dir}/config/``.

Re-runnable: a response already on disk is skipped (``--force`` re-pulls).
Requests go one at a time with a long timeout and retries; a request that
still fails is logged to ``failures.jsonl`` and the run moves on, so a re-run
fills the gaps. Logs go to ``data/_scratch/health/oasis/`` (never into
bronze, where a stray file fails the freshness gate).

Usage:
    uv run python -m src.etl.health.oasis.download --stage mortality-none
    uv run python -m src.etl.health.oasis.download --stage all --dry-run
    uv run python -m src.etl.health.oasis.download --provenance-only
"""

from __future__ import annotations

import argparse
import datetime as dt
import gzip
import json
import logging
import math
import time
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path

import requests

from src.etl.health import _download as dl
from src.etl.health.oasis import _dtt

logger = logging.getLogger(__name__)

SCRIPT = "src/etl/health/oasis/download.py"
BASE = "https://oasis.state.ga.us/dtt/"
OASIS_DIR = dl.BRONZE_ROOT / "oasis"
LOG_DIR = Path("data/_scratch/health/oasis")
FIRST_YEAR = 2000

REQUEST_TIMEOUT_S = 900
MAX_ATTEMPTS = 5
RETRY_BACKOFF_S = 30
#: Cells (rows x measures) per request. 43,470 rows x 8 measures took ~85 s.
CELL_BUDGET = 360_000
SKIP_GEOGRAPHIES = frozenset({"Rural", "Nonrural"})

#: Modules pulled (docs "OASIS layout"); ppor and itop are out of scope.
MODULES = (
    "mortality",
    "population",
    "birth",
    "fetaldeath",
    "pregnancy",
    "infantmortality",
    "infantmortcohort",
    "discharge",
    "er",
    "acsc",
    "std",
    "mortalitydrugoverdoses",
    "erinpatientdrugoverdoses",
    "mortalityadrd",
    "dischargeadrd",
    "eradrd",
)
#: Pull order of the "modules" stage: highest value first (docs build order).
MODULE_ORDER = (
    "population",
    "birth",
    "fetaldeath",
    "pregnancy",
    "infantmortality",
    "mortalitydrugoverdoses",
    "erinpatientdrugoverdoses",
    "std",
    "acsc",
    "discharge",
    "er",
    "mortalityadrd",
    "dischargeadrd",
    "eradrd",
    "infantmortcohort",
)
#: Hospital modules whose breakdowns use the OASIS Detailed grouping only.
DETAILED_ONLY_BREAKDOWNS = frozenset({"discharge", "er"})
BIRTH_MODULES = frozenset({"birth", "fetaldeath", "pregnancy", "infantmortcohort"})
#: One-way breakdowns, in pull order; each is used where the page offers it.
DEMOGRAPHIC_BREAKDOWNS = ("none", "race-eth", "sex", "ses", "payer")
BIRTH_BREAKDOWNS = ("mage", "gestation", "birthweight")
LIFE_TABLE_BREAKDOWNS = ("age-sex", "age-race-eth")
LIFE_TABLE_CAUSE = ("OASIS Detailed Causes", "All Causes")

STAGES = ("mortality-none", "mortality-nchs", "mortality-other", "lifetable", "modules")


# --- session + page loading -----------------------------------------------------


class OasisClient:
    """One OASIS session per module page: cookie + anti-forgery token."""

    def __init__(self) -> None:
        self.sess = dl.session()
        self.token: str | None = None
        self.module: str | None = None

    def open_page(self, module: str) -> str:
        """GET the module page (sets the session cookie); returns its HTML."""
        resp = dl.get(self.sess, f"{BASE}{module}", timeout=REQUEST_TIMEOUT_S)
        html = resp.text
        self.token = _dtt.parse_page_html(html).anti_token
        self.module = module
        return html

    def get_bytes(self, rel: str) -> bytes:
        return dl.get(self.sess, f"{BASE}{rel}", timeout=REQUEST_TIMEOUT_S).content

    def post(self, endpoint: str, body: bytes) -> requests.Response:
        headers = {"Content-Type": "application/json; charset=utf-8"}
        if self.token:
            headers["RequestVerificationToken"] = self.token
        return dl.request(
            self.sess,
            "POST",
            f"{BASE}{endpoint}",
            data=body,
            headers=headers,
            timeout=REQUEST_TIMEOUT_S,
            attempts=1,
        )


def load_page(
    client: OasisClient, module: str, config_dir: Path | None
) -> _dtt.DttPage:
    """Parse a module page from the live site; save its config once into bronze."""
    html = client.open_page(module)
    js_rel = f"js/wq.page.{module}.js"
    js = client.get_bytes(js_rel)
    script = _dtt.parse_page_script(js.decode("utf-8-sig"))
    options: dict[str, object] = {}
    raw_options: dict[str, bytes] = {}
    for key, rel in script.catalog.items():
        raw = client.get_bytes(rel)
        raw_options[rel] = raw
        options[key] = json.loads(raw.decode("utf-8-sig"))
    if config_dir is not None:
        _save_config(config_dir, {js_rel: js, **raw_options})
    return _dtt.DttPage(script, _dtt.parse_page_html(html), options)


def _save_config(config_dir: Path, files: dict[str, bytes]) -> None:
    for rel, data in files.items():
        dest = config_dir / rel
        if dest.exists():
            if dest.read_bytes() != data:
                logger.warning(
                    "live %s differs from the saved copy (kept the saved one)", rel
                )
            continue
        dl.write_bytes_atomic(dest, data)


# --- planning -----------------------------------------------------------------


@dataclass(frozen=True)
class Task:
    module: str
    year: str
    breakdown: str
    stem: str
    payload: dict
    expected_rows: int

    @property
    def cells(self) -> int:
        return self.expected_rows * len(self.payload.get("Measure") or [])


def module_dir(module: str) -> Path:
    return OASIS_DIR / f"dtt_{module}"


def module_years(page: _dtt.DttPage, years: Sequence[int] | None) -> list[str]:
    vals = [
        v for v in page.list_values("lstTime") if v.isdigit() and int(v) >= FIRST_YEAR
    ]
    if years:
        vals = [v for v in vals if int(v) in years]
    return sorted(vals, key=int)


def module_geographies(page: _dtt.DttPage) -> list[str]:
    return [
        g for g in page.list_values("lstGeo", "Counties") if g not in SKIP_GEOGRAPHIES
    ]


def breakdowns_for(module: str, page: _dtt.DttPage) -> list[str]:
    wanted = list(DEMOGRAPHIC_BREAKDOWNS)
    if module in BIRTH_MODULES:
        wanted += BIRTH_BREAKDOWNS
    return [b for b in wanted if page.offers(b)]


def _chunks(seq: Sequence[str], n: int) -> list[list[str]]:
    size = math.ceil(len(seq) / n)
    return [list(seq[i : i + size]) for i in range(0, len(seq), size)]


def plan_module(
    module: str,
    page: _dtt.DttPage,
    *,
    breakdowns: Sequence[str],
    cause_sources: Sequence[str] | None = None,
    causes_override: tuple[str, str] | None = None,
    years: Sequence[int] | None = None,
    geographies: Sequence[str] | None = None,
    cell_budget: int = CELL_BUDGET,
) -> Iterator[Task]:
    """Tasks for one module, year by year, then breakdown, then cause batch."""
    geos = list(geographies or module_geographies(page))
    measures = page.list_values("lstMeasure")
    has_causes = page.has_list("lst1")
    if causes_override:
        source_causes = [(causes_override[0], [causes_override[1]])]
    elif has_causes:
        sources = list(cause_sources or page.group_keys("lst1"))
        source_causes = [(s, page.list_values("lst1", s)) for s in sources]
    else:
        source_causes = [(None, [])]
    for year in module_years(page, years):
        for breakdown in breakdowns:
            for source, causes in source_causes:
                yield from _plan_batches(
                    module,
                    page,
                    year,
                    breakdown,
                    source,
                    causes,
                    geos,
                    measures,
                    cell_budget,
                )


def _plan_batches(
    module, page, year, breakdown, source, causes, geos, measures, cell_budget
):
    probe = page.build_payload(
        geographies=geos,
        year=year,
        measures=measures,
        breakdown=breakdown,
        cause_source=source,
        causes=causes[:1] if causes else (),
    )
    rules = page.script.row_dims
    dims = page.row_dims(probe)
    rows_one = _dtt.expected_rows(probe, dims, rules)
    cells_one = rows_one * len(measures)
    if causes:
        per_batch = max(1, cell_budget // cells_one - 1)
        cause_batches = [
            causes[i : i + per_batch] for i in range(0, len(causes), per_batch)
        ]
    else:
        cause_batches = [[]]
    geo_batches = [geos]
    if cells_one > 2 * cell_budget:
        geo_batches = _chunks(geos, math.ceil(cells_one / cell_budget))
    for b, batch in enumerate(cause_batches, start=1):
        for g, geo_batch in enumerate(geo_batches, start=1):
            payload = page.build_payload(
                geographies=geo_batch,
                year=year,
                measures=measures,
                breakdown=breakdown,
                cause_source=source,
                causes=batch,
            )
            stem_bd = breakdown if len(geo_batches) == 1 else f"g{g:02d}_{breakdown}"
            stem = _dtt.file_stem(module, year, stem_bd, source, b if causes else None)
            yield Task(
                module,
                year,
                breakdown,
                stem,
                payload,
                _dtt.expected_rows(payload, page.row_dims(payload), rules),
            )


def plan_stage(
    stage: str, pages: dict[str, _dtt.DttPage], years, modules=None
) -> Iterator[Task]:
    """The staged pull order (docs "Staged mortality pull", then the other modules)."""
    if stage == "mortality-none":
        yield from plan_module(
            "mortality", pages["mortality"], breakdowns=["none"], years=years
        )
    elif stage == "mortality-nchs":
        yield from plan_module(
            "mortality",
            pages["mortality"],
            breakdowns=["race-eth", "sex", "ses"],
            cause_sources=["NCHS Rankable Causes"],
            years=years,
        )
    elif stage == "mortality-other":
        yield from plan_module(
            "mortality",
            pages["mortality"],
            breakdowns=["race-eth", "sex", "ses"],
            cause_sources=["Georgia Rankable Causes", "OASIS Detailed Causes"],
            years=years,
        )
    elif stage == "lifetable":
        yield from plan_module(
            "mortality",
            pages["mortality"],
            breakdowns=LIFE_TABLE_BREAKDOWNS,
            causes_override=LIFE_TABLE_CAUSE,
            years=years,
        )
        yield from plan_module(
            "population",
            pages["population"],
            breakdowns=LIFE_TABLE_BREAKDOWNS,
            years=years,
        )
    elif stage == "modules":
        for module in modules or MODULE_ORDER:
            if module == "mortality":
                continue
            page = pages[module]
            bds = breakdowns_for(module, page)
            if module in DETAILED_ONLY_BREAKDOWNS:
                # Every cause grouping with no breakdown; the breakdowns for
                # OASIS Detailed only (docs B3: the hospital topics start from
                # that grouping; the rankable lists were built for deaths).
                yield from plan_module(module, page, breakdowns=["none"], years=years)
                yield from plan_module(
                    module,
                    page,
                    breakdowns=[b for b in bds if b != "none"],
                    cause_sources=["OASIS Detailed Causes"],
                    years=years,
                )
            else:
                yield from plan_module(module, page, breakdowns=bds, years=years)
    else:
        raise SystemExit(f"unknown stage {stage}; known: {STAGES}")


# --- running ------------------------------------------------------------------


def task_paths(task: Task) -> tuple[Path, Path]:
    out = module_dir(task.module) / task.year
    return out / f"{task.stem}.json.gz", out / f"{task.stem}.request.json"


def check_response(task: Task, page: _dtt.DttPage, content: bytes) -> dict:
    """Parse and sanity-check a response; raises ValueError on any mismatch."""
    body = json.loads(content)
    if not isinstance(body, dict) or "rowHeaders" not in body or "values" not in body:
        raise ValueError(f"unexpected response shape: {str(body)[:200]}")
    rows = len(body["rowHeaders"])
    rules = page.script.row_dims
    allowed = _dtt.allowed_row_counts(task.payload, page.row_dims(task.payload), rules)
    if rows not in allowed:
        raise ValueError(f"{task.stem}: {rows} rows, expected one of {sorted(allowed)}")
    _dtt.decode(task.payload, body, page.script.row_dims)  # value-count check
    return body


def run_task(
    client: OasisClient, page: _dtt.DttPage, task: Task, *, force: bool
) -> str:
    """Run one task; returns 'skipped', 'done' or 'failed'."""
    resp_path, req_path = task_paths(task)
    if resp_path.exists() and not force:
        return "skipped"
    body = _dtt.dumps_request(task.payload)
    error = ""
    for attempt in range(1, MAX_ATTEMPTS + 1):
        started = time.monotonic()
        try:
            resp = client.post(page.script.endpoint, body)
            check_response(task, page, resp.content)
        except (requests.RequestException, ValueError, TypeError, KeyError) as exc:
            error = str(exc)[:500]
            logger.warning(
                "%s attempt %d/%d failed: %s", task.stem, attempt, MAX_ATTEMPTS, error
            )
            if isinstance(exc, requests.HTTPError) and "40" in error[:20]:
                client.open_page(task.module)  # refresh cookie + token
            time.sleep(RETRY_BACKOFF_S * 2 ** (attempt - 1))
            continue
        seconds = time.monotonic() - started
        dl.write_bytes_atomic(req_path, body)
        dl.write_bytes_atomic(resp_path, gzip.compress(resp.content, mtime=0))
        _log_progress(
            {
                "stem": task.stem,
                "module": task.module,
                "rows": task.expected_rows,
                "cells": task.cells,
                "bytes": len(resp.content),
                "seconds": round(seconds, 1),
            }
        )
        logger.info(
            "%s: %d rows, %.1f MB, %.0f s",
            task.stem,
            task.expected_rows,
            len(resp.content) / 1e6,
            seconds,
        )
        return "done"
    _log_failure({"stem": task.stem, "module": task.module, "error": error})
    return "failed"


def _log_progress(record: dict) -> None:
    _append_jsonl(LOG_DIR / "progress.jsonl", record)


def _log_failure(record: dict) -> None:
    _append_jsonl(LOG_DIR / "failures.jsonl", record)


def _append_jsonl(path: Path, record: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    record = {"at": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"), **record}
    with path.open("a") as fh:
        fh.write(json.dumps(record) + "\n")


# --- provenance ---------------------------------------------------------------

MODULE_TITLES: dict[str, str] = {
    "mortality": "Mortality (deaths by underlying cause)",
    "population": "Population (Census estimates; life-table input only)",
    "birth": "Births",
    "fetaldeath": "Fetal deaths",
    "pregnancy": "Pregnancies",
    "infantmortality": "Infant mortality, by year of death",
    "infantmortcohort": "Infant mortality, by year of birth (linked cohort)",
    "discharge": "Hospital discharges",
    "er": "Emergency room visits",
    "acsc": "Ambulatory care sensitive conditions (preventable discharges, ER visits)",
    "std": "Sexually transmitted infections",
    "mortalitydrugoverdoses": "Drug overdose deaths",
    "erinpatientdrugoverdoses": "Drug overdose ER and inpatient visits",
    "mortalityadrd": "Alzheimer's disease and related dementias (ADRD) deaths",
    "dischargeadrd": "ADRD hospital discharges",
    "eradrd": "ADRD emergency room visits",
}


def write_module_provenance(module: str, endpoint: str | None = None) -> None:
    out = module_dir(module)
    if not out.exists():
        return
    requests_by_breakdown: dict[str, int] = {}
    years: set[str] = set()
    for req in out.glob("*/*.request.json"):
        years.add(req.parent.name)
        breakdown = req.name.removesuffix(".request.json").rsplit("_", 1)[-1]
        requests_by_breakdown[breakdown] = requests_by_breakdown.get(breakdown, 0) + 1
    endpoint = endpoint or _endpoint_from_config(out, module)
    counts = ", ".join(f"{k} {v}" for k, v in sorted(requests_by_breakdown.items()))
    dl.write_provenance(
        out,
        topic=f"health/oasis/dtt_{module}",
        script=SCRIPT,
        sources=[
            dl.Source(
                "*/*.json.gz",
                f"OASIS Data Table Tool, {MODULE_TITLES[module]}: raw GetData JSON "
                "response, gzipped exactly as returned",
                f"{BASE}{endpoint} (POST)",
                method="scripted POST, one request at a time",
            ),
            dl.Source(
                "*/*.request.json",
                "The exact JSON request body sent for the response of the same name "
                "(the selections: geographies, year, measures, causes, breakdowns)",
                f"{BASE}{endpoint} (POST body)",
                method="written by the extractor",
            ),
            dl.Source(
                "config/js/*.js",
                "The module page's script (payload builder, row dimensions)",
                f"{BASE}js/wq.page.{module}.js",
            ),
            dl.Source(
                "config/data/*.json",
                "Option lists the page loads (measures, years, geographies, causes, "
                "demographic lists)",
                f"{BASE}data/",
            ),
        ],
        landing_page=f"{BASE}{module}",
        coverage=(
            f"Years {min(years, default='?')}-{max(years, default='?')} (2000 on); "
            "Georgia and every county; requests by breakdown: " + (counts or "none yet")
        ),
        citation=(
            "Georgia Department of Public Health, Office of Health Indicators for "
            "Planning, OASIS (Online Analytical Statistical Information System)."
        ),
        notes=[
            "Access: the module page is loaded first; it sets the session cookie and "
            "embeds the anti-forgery token the page sends with Get Data (no login).",
            "File names: `{module}_{year}[_{grouping}_c{NN}][_g{NN}]_{breakdown}`; "
            "`c{NN}` is a batch of causes of one grouping, `g{NN}` a batch of "
            "geographies (only when one cause would exceed the request budget). "
            "Breakdowns: `none` (all totals), `race-eth` (race x ethnicity crossed, "
            "including the race-only and ethnicity-only rows), `sex`, `ses`, `payer`, "
            "`mage` (mother's age), `gestation`, `birthweight`; `age-sex` and "
            "`age-race-eth` are the life-table inputs (all causes).",
            "Reading a response: `rowHeaders[i]` holds one label per row dimension "
            "(Geography first, then the page's `rowDimsBuilder` order for the lists "
            "with more than one value); `values` is row-major, one value per measure "
            "in request order. `null` means zero. Negative codes are reasons for no "
            "value (`-5` rate on 1-4 events suppressed; `-1`, `-2`, `-3`, `-4`, `-6`, "
            "`-7`, `-8`: see `src/etl/health/oasis/_dtt.py` NEG_CODES). Rows labelled "
            "`Selected ... Total` or `County Summary` are OASIS's totals over the "
            "selected values, not geographies or groups.",
            "Decoder: `src.etl.health.oasis._dtt.decode(request, response, rules)`.",
        ],
    )


def _endpoint_from_config(out: Path, module: str) -> str:
    js = out / "config" / "js" / f"wq.page.{module}.js"
    if js.exists():
        return _dtt.parse_page_script(js.read_text(encoding="utf-8-sig")).endpoint
    return f"{module}/GetData"


# --- CLI ----------------------------------------------------------------------


def _parse_years(arg: str | None) -> list[int] | None:
    if not arg:
        return None
    out: list[int] = []
    for part in arg.split(","):
        if "-" in part:
            a, b = part.split("-")
            out += list(range(int(a), int(b) + 1))
        else:
            out.append(int(part))
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--stage", action="append", choices=(*STAGES, "all"))
    ap.add_argument("--modules", help="comma list (stage 'modules' only)")
    ap.add_argument("--years", help="e.g. 2024 or 2000-2025")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--dry-run", action="store_true", help="print the plan only")
    ap.add_argument("--provenance-only", action="store_true")
    args = ap.parse_args()
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[logging.StreamHandler(), logging.FileHandler(LOG_DIR / "run.log")],
    )
    if args.provenance_only:
        for module in MODULES:
            write_module_provenance(module)
        return
    stages = list(STAGES) if not args.stage or "all" in args.stage else args.stage
    modules = args.modules.split(",") if args.modules else None
    years = _parse_years(args.years)

    client = OasisClient()
    needed = (
        {"mortality"}
        if set(stages) & {"mortality-none", "mortality-nchs", "mortality-other"}
        else set()
    )
    if "lifetable" in stages:
        needed |= {"mortality", "population"}
    if "modules" in stages:
        needed |= set(modules or MODULES) - {"mortality"}
    pages = {}
    for m in sorted(needed, key=MODULES.index):
        pages[m] = load_page(
            client, m, None if args.dry_run else module_dir(m) / "config"
        )

    for stage in stages:
        tasks = list(plan_stage(stage, pages, years, modules))
        todo = [t for t in tasks if args.force or not task_paths(t)[0].exists()]
        logger.info(
            "stage %s: %d requests (%d to do), %.1fM cells to do",
            stage,
            len(tasks),
            len(todo),
            sum(t.cells for t in todo) / 1e6,
        )
        if args.dry_run:
            by = {}
            for t in tasks:
                key = (t.module, t.breakdown)
                n, c = by.get(key, (0, 0))
                by[key] = (n + 1, c + t.cells)
            for (m, b), (n, c) in sorted(by.items()):
                logger.info("  %-26s %-13s %5d requests %7.1fM cells", m, b, n, c / 1e6)
            continue
        status: dict[str, int] = {}
        current = None
        for task in todo:
            if task.module != current:
                if current:
                    write_module_provenance(current, pages[current].script.endpoint)
                client.open_page(task.module)
                current = task.module
            result = run_task(client, pages[task.module], task, force=args.force)
            status[result] = status.get(result, 0) + 1
        if current:
            write_module_provenance(current, pages[current].script.endpoint)
        logger.info("stage %s finished: %s", stage, status)


if __name__ == "__main__":
    main()

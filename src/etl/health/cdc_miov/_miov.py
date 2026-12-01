"""Shared reader and declarations for the CDC MIOV county topics (F1).

CDC's Mapping Injury, Overdose, and Violence (MIOV) county dataset (Socrata
``psx4-wq38``) lands once, in the shared bronze directory
``data/bronze/health/cdc_miov/miov_county/`` (dated snapshots,
``miov_county_psx4-wq38_YYYY-MM-DD.csv``), and feeds four gold topics, one per
intent family (``docs/health-data-sources.md`` F1):

- ``health/cdc_miov/overdose_deaths`` (``Drug_OD``)
- ``health/cdc_miov/suicide_deaths`` (``All_Suicide`` ⊇ ``FA_Suicide``)
- ``health/cdc_miov/homicide_deaths`` (``All_Homicide`` ⊇ ``FA_Homicide``)
- ``health/cdc_miov/firearm_deaths`` (``FA_Deaths``)

This module holds what they share, so the four read and describe the source
the same way. Keep its interface stable; extend it only additively (new
functions, or new keyword arguments with defaults).

Source shape (the shared ``bronze-data-structure.md``): one row per county x
intent x period, every column a string. ``count_sup`` is an integer, ``0``,
or the range ``1-9`` (CDC withholds counts of 1 to 9 and models the rate);
``rate`` is deaths per 100,000 (crude), modeled when ``rate_m`` is 1, and
``-999`` (served as ``-999.0000000000000``) where CDC flags the modeled rate
as unstable and does not publish it (CDC's MIOV data dictionary: "-999:
Unstable Rate"); ``rate_m`` is served as ``0.000000000000000`` /
``1.000000000000000``; ``rate_m_ci`` is the modeled rate's 95% credible
interval ``lo-hi``, NULL on observed rates and ``-999`` where the rate is
``-999``. ``period`` is a calendar year or ``TTM``, the trailing 12 months,
whose window is in ``ttm_date_range`` (``June, 2025 to May, 2026``; it can
differ by intent: ``Drug_OD``'s ends earlier).

Period handling (2026-10-28, the overdose_deaths and suicide_deaths
transforms): **the trailing 12 months are not served.** ``year`` is the
calendar year in the health domain and the window is neither of the years it
spans; CDC replaces those rows monthly, so a served copy goes stale while
sitting as the newest point of a series of final years; and a
``period_type`` categorical with no total would make every no-year question
(MCP ``recommended_query``, Data Talk) default to the provisional window, and
a single-select in the Data Explorer. :func:`drop_trailing_window` removes the
rows, records them as filtered under the year the window ends, and returns
the window (read from ``ttm_date_range`` at run time, never hard-coded) so
``limitations`` can name it. Serving them later would be an additive change
here.

Interface:

- Constants: :data:`BRONZE_DIR`, :data:`SOURCE_URL`, :data:`SOURCE_COLUMNS`,
  :data:`INTENTS`, :data:`COUNT_SUPPRESSED` (``1-9``), :data:`SENTINEL`
  (``-999``), :data:`TTM_PERIOD`, :data:`FIRST_HEALTH_YEAR`,
  :data:`NUM_GEORGIA_COUNTIES`; the gold names :data:`KEY_METRIC`
  (``death_rate_per_100k``), :data:`CI_LOWER`, :data:`CI_UPPER`,
  :data:`COUNT` (``num_deaths``), :data:`FLAG` (``rate_modeled``),
  :data:`METRIC_COLUMNS`.
- :class:`TtmWindow` + :func:`parse_ttm_window` (``"June, 2025 to May, 2026"``
  -> the window; ``.text`` ``"June 2025 to May 2026"``, ``.year`` 2026).
- :class:`Snapshot` + :func:`latest_snapshot` (the newest dated CSV; older
  ones are superseded, since CDC edits the dataset in place).
- :func:`read_snapshot` ``(snapshot, manifest) -> DataFrame``: all-Utf8 read
  with read-loss accounting; the header, null, state, county code, intent,
  period and window checks; adds ``year`` (a TTM row's window end year) and
  ``is_trailing``; records the file, its read loss and the bronze rows per
  year (all intents) and a ``snapshot`` note.
- :func:`ttm_windows` ``(df) -> {intent: TtmWindow}``; :func:`topic_window`
  (the one window of a topic's intents, else stop).
- :func:`select_intents` ``(df, intents, manifest)``: the topic's intents,
  the rest recorded as filtered per year; every county x period present.
- :func:`drop_trailing_window` ``(df, intents, manifest) -> (annual,
  window)``: the topic's TTM rows out, recorded and noted.
- :func:`implied_population_check` ``(raw, manifest)``: on the
  :func:`read_snapshot` frame (every intent), the cross-intent evidence that
  rates are crude over one population (``implied_population_consistency``
  note; a disagreement warns).
- :func:`parse_values` ``(df, manifest) -> DataFrame``: typed metrics
  (sentinels and ``1-9`` NULL, the rate's float noise rounded off), the
  source-pattern checks (hard failures), the manifest notes
  (``source_nulls``, ``rate_float_noise_rounded``) and the ``rate_modeled``
  categorical.
- :func:`map_intents` ``(df, column, mapping, manifest)``: ``intent`` -> the
  topic's categorical (or dropped for a single-intent topic).
- Schema: :func:`standard_columns`, :func:`target_types`,
  :func:`natural_keys`, :func:`dedup_keys` (each takes the topic's
  categorical column name, or None).
- Contract pieces: :func:`column_declarations` (every column but the topic's
  categorical, which the topic authors and passes in),
  :func:`shared_quality_checks`, :func:`subset_quality_checks`,
  :func:`check_pinned_cases` (stop when the modeled-rate cases a topic's
  prose names moved from its pin),
  :func:`coverage`, and the prose :func:`trailing_window_sentence`,
  :data:`CRUDE_SENTENCE`, :data:`SUPPRESSION_SENTENCE`,
  :data:`MODEL_SENTENCE`, :func:`source_text`.

Usage::

    from src.etl.health.cdc_miov import _miov

    intents = ["All_Suicide", "FA_Suicide"]
    raw = _miov.read_snapshot(_miov.latest_snapshot(), manifest)
    family = _miov.select_intents(raw, intents, manifest)
    annual, window = _miov.drop_trailing_window(family, intents, manifest)
    typed = _miov.parse_values(annual, manifest)
    typed = _miov.map_intents(typed, "method", METHOD_MAP, manifest)
"""

from __future__ import annotations

import logging
import re
from collections.abc import Collection, Mapping
from dataclasses import dataclass
from pathlib import Path

import polars as pl

from src.etl.health.cdc_miov.download import MIOV_PAGE
from src.utils.readers import read_bronze_file
from src.utils.transformers import TransformManifest

logger = logging.getLogger(__name__)

# =============================================================================
# Source
# =============================================================================

BRONZE_DIR = Path("data/bronze/health/cdc_miov/miov_county")
DATASET_ID = "psx4-wq38"
SNAPSHOT_GLOB = f"miov_county_{DATASET_ID}_????-??-??.csv"
SOURCE_URL = MIOV_PAGE
ERA = "miov_county_snapshot"  # one layout in every snapshot so far

SOURCE_COLUMNS = [
    "geoid",
    "name",
    "st_geoid",
    "st_name",
    "intent",
    "period",
    "count_sup",
    "rate",
    "rate_m",
    "rate_m_ci",
    "data_as_of",
    "ttm_date_range",
]
# Never NULL in the source (rate_m_ci and ttm_date_range are NULL by design).
REQUIRED_SOURCE_COLUMNS = [
    "geoid",
    "name",
    "st_geoid",
    "st_name",
    "intent",
    "period",
    "count_sup",
    "rate",
    "rate_m",
    "data_as_of",
]
STATE_FIPS = "13"
STATE_NAME = "Georgia"
NUM_GEORGIA_COUNTIES = 159
FIRST_HEALTH_YEAR = 2000  # domain floor (src/etl/health/CLAUDE.md, Year semantics)

# Every intent the dataset serves; an unknown one stops the run.
INTENTS: dict[str, str] = {
    "Drug_OD": "unintentional or undetermined drug overdose deaths",
    "All_Suicide": "suicide deaths",
    "FA_Suicide": "firearm suicide deaths",
    "All_Homicide": "homicide deaths",
    "FA_Homicide": "firearm homicide deaths",
    "FA_Deaths": "firearm deaths of any intent",
}

COUNT_SUPPRESSED = "1-9"
SENTINEL = -999.0  # rate (as -999.0000000000000) and rate_m_ci (as -999)
SENTINEL_TEXT = "-999"
TTM_PERIOD = "TTM"
TRAILING_FILTER_REASON = "trailing_12_months_provisional_not_served"
OTHER_INTENT_FILTER_REASON = "intent_of_another_miov_topic"

# CDC rounds rates to 0.1; Socrata serves them as floats with binary noise
# ("8.800000000000001"). Anything further than this from 0.1 is real
# precision and stops the run instead of being rounded away.
RATE_DECIMALS = 1
FLOAT_NOISE = 1e-9

_MONTH_LIST = [
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
]
_MONTHS = {name: i + 1 for i, name in enumerate(_MONTH_LIST)}
_WINDOW = re.compile(
    r"^(?P<m1>[A-Z][a-z]+), (?P<y1>\d{4}) to (?P<m2>[A-Z][a-z]+), (?P<y2>\d{4})$"
)
_CI = r"^(\d+(?:\.\d+)?)-(\d+(?:\.\d+)?)$"
_COUNT_DIGITS = r"^\d+$"
_YEAR_DIGITS = r"^\d{4}$"
_COUNTY_CODE = rf"^{STATE_FIPS}\d{{3}}$"

# =============================================================================
# Gold names (shared by the four topics)
# =============================================================================

KEY_METRIC = "death_rate_per_100k"
CI_LOWER = f"{KEY_METRIC}_ci_lower"
CI_UPPER = f"{KEY_METRIC}_ci_upper"
COUNT = "num_deaths"
FLAG = "rate_modeled"
METRIC_COLUMNS = [KEY_METRIC, CI_LOWER, CI_UPPER, COUNT]

# =============================================================================
# Trailing 12-month window
# =============================================================================


@dataclass(frozen=True)
class TtmWindow:
    """A trailing 12-month window as ``ttm_date_range`` states it."""

    label: str  # as served, e.g. "June, 2025 to May, 2026"
    start_year: int
    start_month: int
    end_year: int
    end_month: int

    @property
    def text(self) -> str:
        """``"June 2025 to May 2026"``."""
        return (
            f"{_MONTH_LIST[self.start_month - 1]} {self.start_year} to "
            f"{_MONTH_LIST[self.end_month - 1]} {self.end_year}"
        )

    @property
    def year(self) -> int:
        """The year the window ends (its rows' year on the manifest)."""
        return self.end_year


def parse_ttm_window(label: str) -> TtmWindow:
    """Parse ``"June, 2025 to May, 2026"``; anything else stops the run.

    The window must span exactly 12 calendar months.
    """
    m = _WINDOW.fullmatch(label or "")
    if not m or m["m1"] not in _MONTHS or m["m2"] not in _MONTHS:
        raise ValueError(f"ttm_date_range not 'Month, YYYY to Month, YYYY': {label!r}")
    window = TtmWindow(
        label=label,
        start_year=int(m["y1"]),
        start_month=_MONTHS[m["m1"]],
        end_year=int(m["y2"]),
        end_month=_MONTHS[m["m2"]],
    )
    months = (window.end_year * 12 + window.end_month) - (
        window.start_year * 12 + window.start_month
    )
    if months != 11:
        raise ValueError(f"ttm_date_range is not 12 months: {label!r}")
    return window


def ttm_windows(df: pl.DataFrame) -> dict[str, TtmWindow]:
    """One window per intent from the TTM rows' ``ttm_date_range``.

    Stops when an intent's TTM rows carry more than one label (the window is
    a property of the snapshot and intent, not of the county).
    """
    ttm = df.filter(pl.col("period") == TTM_PERIOD)
    labels = ttm.group_by("intent").agg(pl.col("ttm_date_range").unique())
    windows: dict[str, TtmWindow] = {}
    for intent, values in labels.iter_rows():
        if len(values) != 1 or values[0] is None:
            raise ValueError(f"{intent}: TTM rows carry windows {values}, expected one")
        windows[intent] = parse_ttm_window(values[0])
    return dict(sorted(windows.items()))


def topic_window(
    windows: Mapping[str, TtmWindow], intents: Collection[str]
) -> TtmWindow:
    """The one trailing window a topic's intents share, else stop."""
    found = {windows[i] for i in intents if i in windows}
    if len(found) != 1:
        raise ValueError(
            f"intents {sorted(intents)} have windows {found}, expected one"
        )
    return found.pop()


# =============================================================================
# Snapshot read
# =============================================================================


@dataclass(frozen=True)
class Snapshot:
    """The snapshot a run reads, and the older ones it supersedes."""

    path: Path
    retrieved: str  # YYYY-MM-DD from the file name (UTC retrieval date)
    superseded: tuple[Path, ...]


def latest_snapshot(bronze_dir: Path = BRONZE_DIR) -> Snapshot:
    """The newest dated CSV in ``bronze_dir``.

    CDC edits the dataset in place (annual rows replaced when final, the
    trailing window rolled monthly), so the newest snapshot supersedes every
    older one; they stay in bronze as history and are listed on the manifest.
    """
    paths = sorted(bronze_dir.glob(SNAPSHOT_GLOB))
    if not paths:
        raise FileNotFoundError(f"{bronze_dir}: no {SNAPSHOT_GLOB}")
    latest = paths[-1]
    return Snapshot(
        path=latest,
        retrieved=latest.stem.rsplit("_", 1)[1],
        superseded=tuple(paths[:-1]),
    )


def _fail_on(df: pl.DataFrame, condition: pl.Expr, what: str, cols: list[str]) -> None:
    bad = df.filter(condition.fill_null(True))
    if bad.height:
        raise ValueError(f"{bad.height} rows {what}: {bad.select(cols).head(5).rows()}")


def read_snapshot(snapshot: Snapshot, manifest: TransformManifest) -> pl.DataFrame:
    """Read one snapshot (all intents), checked, with ``year`` / ``is_trailing``.

    All columns stay strings (``geoid`` keeps its zero padding; the metric
    columns carry ``1-9`` / ``-999`` markers). Checks (each a hard failure):
    the exact header; no NULL in the always-filled columns (the reader's
    suppression markers would show up here); ``st_geoid`` 13 / ``st_name``
    Georgia on every row; a 5-digit Georgia county code; known intents;
    ``period`` a 4-digit year or ``TTM``; ``ttm_date_range`` present exactly
    on TTM rows, one 12-month window per intent; one row per county x intent
    x period; no year before 2000. ``year`` is the period's year, or for a
    TTM row the year its window ends. Records the file, its read loss and
    the bronze rows per year (all intents: :func:`select_intents` and
    :func:`drop_trailing_window` record what leaves, so bronze = gold +
    filtered per year).
    """
    path = snapshot.path
    df, loss = read_bronze_file(path, infer_schema_length=0, return_loss=True)
    _check_snapshot_shape(df, path.name)
    df, windows = _add_years(df)
    _record_snapshot(df, snapshot, loss, windows, manifest)
    return df


def _check_snapshot_shape(df: pl.DataFrame, name: str) -> None:
    """The structural checks of :func:`read_snapshot` (hard failures)."""
    # Exact header: a renamed or added column stops here, before any value is
    # read through a wrong name (rename coverage, transform-topic §4.1).
    if df.columns != SOURCE_COLUMNS:
        raise ValueError(f"{name}: header {df.columns} != {SOURCE_COLUMNS}")
    nulls = {
        c: n
        for c, n in df.select(REQUIRED_SOURCE_COLUMNS)
        .null_count()
        .row(0, named=True)
        .items()
        if n
    }
    if nulls:
        raise ValueError(f"{name}: NULLs in always-filled columns {nulls}")
    _fail_on(
        df,
        (pl.col("st_geoid") != STATE_FIPS) | (pl.col("st_name") != STATE_NAME),
        "outside Georgia",
        ["geoid", "st_geoid", "st_name"],
    )
    _fail_on(
        df,
        ~pl.col("geoid").str.contains(_COUNTY_CODE),
        "without a 5-digit Georgia county code",
        ["geoid", "name"],
    )
    _fail_on(
        df, ~pl.col("intent").is_in(list(INTENTS)), "of unknown intent", ["intent"]
    )
    is_ttm = pl.col("period") == TTM_PERIOD
    _fail_on(
        df,
        ~(is_ttm | pl.col("period").str.contains(_YEAR_DIGITS)),
        "with a period neither a year nor TTM",
        ["period"],
    )
    _fail_on(
        df,
        is_ttm != pl.col("ttm_date_range").is_not_null(),
        "with ttm_date_range off the TTM rows",
        ["intent", "period", "ttm_date_range"],
    )
    dupes = df.group_by("geoid", "intent", "period").len().filter(pl.col("len") > 1)
    if dupes.height:
        raise ValueError(f"{name}: repeated county x intent x period {dupes.rows()}")


def _add_years(df: pl.DataFrame) -> tuple[pl.DataFrame, dict[str, TtmWindow]]:
    """``year`` and ``is_trailing`` for every row; the per-intent windows."""
    windows = ttm_windows(df)
    is_ttm = pl.col("period") == TTM_PERIOD
    # A TTM row takes the year its window ends (per intent: windows can
    # differ); calendar rows keep their year.
    end_year = pl.col("intent").replace_strict(
        {i: w.year for i, w in windows.items()}, default=None, return_dtype=pl.Int32
    )
    df = df.with_columns(
        pl.when(is_ttm)
        .then(end_year)
        .otherwise(pl.col("period").cast(pl.Int32, strict=False))
        .alias("year"),
        is_ttm.alias("is_trailing"),
    )
    _fail_on(
        df,
        pl.col("year").is_null() | (pl.col("year") < FIRST_HEALTH_YEAR),
        f"with no year or a year before {FIRST_HEALTH_YEAR}",
        ["intent", "period", "year"],
    )
    return df, windows


def _record_snapshot(
    df: pl.DataFrame,
    snapshot: Snapshot,
    loss: dict,
    windows: dict[str, TtmWindow],
    manifest: TransformManifest,
) -> None:
    """File, read loss, bronze rows per year and the ``snapshot`` note."""
    path = snapshot.path
    newest = int(df["year"].max())
    manifest.record_read_loss(newest, path.name, loss["raw_rows"], loss["parsed_rows"])
    manifest.record_file(path, newest, ERA, df.height, SOURCE_COLUMNS)
    for year, n in df.group_by("year").len().sort("year").iter_rows():
        manifest.record_bronze(int(year), int(n))

    as_of = df.group_by("period", "data_as_of").len().sort("period", "data_as_of")
    manifest.add_note(
        "snapshot",
        {
            "file": path.name,
            "retrieved": snapshot.retrieved,
            "superseded_snapshots_not_read": [p.name for p in snapshot.superseded],
            "rows_all_intents": df.height,
            "data_as_of_by_period": [
                {"period": p, "data_as_of": a, "rows": n}
                for p, a, n in as_of.iter_rows()
            ],
            "ttm_windows": {i: w.label for i, w in windows.items()},
            "not_read": "the Socrata metadata JSON beside the CSV (documentation)",
        },
    )
    superseded = (
        f"; {len(snapshot.superseded)} older snapshot(s) superseded"
        if snapshot.superseded
        else ""
    )
    logger.info(
        f"{path.name}: {df.height:,} rows, {df['intent'].n_unique()} intents, "
        f"periods {sorted(df['period'].unique().to_list())}{superseded}"
    )


def select_intents(
    df: pl.DataFrame, intents: Collection[str], manifest: TransformManifest
) -> pl.DataFrame:
    """Keep the topic's intents; record the rest as filtered per year.

    Each kept intent must have every county in every period of the snapshot
    (CDC publishes the full grid, zeros and withheld counts included).
    """
    unknown = set(intents) - set(INTENTS)
    if unknown:
        raise ValueError(f"unknown intents requested: {sorted(unknown)}")
    keep = pl.col("intent").is_in(list(intents))
    dropped = df.filter(~keep)
    for year, n in dropped.group_by("year").len().sort("year").iter_rows():
        manifest.record_filtered(int(year), int(n), OTHER_INTENT_FILTER_REASON)
    logger.info(
        f"Kept intents {sorted(intents)}; dropped {dropped.height:,} rows of "
        f"{sorted(dropped['intent'].unique().to_list())} (other MIOV topics)"
    )
    out = df.filter(keep)
    periods = df["period"].n_unique()
    grid = out.group_by("intent").agg(
        pl.col("geoid").n_unique().alias("counties"),
        pl.col("period").n_unique().alias("periods"),
        pl.len().alias("rows"),
    )
    expected = NUM_GEORGIA_COUNTIES * periods
    bad = grid.filter(
        (pl.col("counties") != NUM_GEORGIA_COUNTIES)
        | (pl.col("periods") != periods)
        | (pl.col("rows") != expected)
    )
    if bad.height or grid.height != len(set(intents)):
        raise ValueError(f"incomplete county x period grid: {grid.rows()}")
    return out


def drop_trailing_window(
    df: pl.DataFrame, intents: Collection[str], manifest: TransformManifest
) -> tuple[pl.DataFrame, TtmWindow]:
    """Remove the topic's trailing 12-month rows; return the annual rows and
    the topic's window (for ``limitations``).

    The rows are recorded as filtered under the year the window ends
    (:data:`TRAILING_FILTER_REASON`) and summarized in a
    ``trailing_12_months_not_served`` note: window, ``data_as_of``, rows per
    intent, and how many of them CDC withheld (``1-9``).
    """
    windows = ttm_windows(df)
    window = topic_window(windows, intents)
    trailing = df.filter(pl.col("is_trailing"))
    for year, n in trailing.group_by("year").len().sort("year").iter_rows():
        manifest.record_filtered(int(year), int(n), TRAILING_FILTER_REASON)
    per_intent = (
        trailing.group_by("intent")
        .agg(
            pl.len().alias("rows"),
            (pl.col("count_sup") == COUNT_SUPPRESSED).sum().alias("count_1_to_9"),
        )
        .sort("intent")
    )
    manifest.add_note(
        "trailing_12_months_not_served",
        {
            "window": window.label,
            "year_recorded_under": window.year,
            "data_as_of": sorted(trailing["data_as_of"].unique().to_list()),
            "rows_by_intent": {
                i: {"rows": int(r), "count_1_to_9": int(s)}
                for i, r, s in per_intent.iter_rows()
            },
            "reason": (
                "Provisional, replaced monthly, and not a calendar year; "
                "year is the calendar year in the health domain (_miov "
                "module docstring)."
            ),
        },
    )
    logger.info(
        f"Left out {trailing.height} trailing 12-month rows ({window.text}, "
        "provisional)"
    )
    return df.filter(~pl.col("is_trailing")), window


def implied_population_check(raw: pl.DataFrame, manifest: TransformManifest) -> None:
    """Cross-intent evidence that the rates are crude over one population.

    Takes :func:`read_snapshot`'s frame (every intent), so every topic that
    calls it records the same note. Each observed calendar-year row with 10
    or more deaths (any intent) implies a population interval, deaths x
    100,000 / (rate +/- 0.05) (the rate is rounded to 0.1). Where a
    county-year has two or more such intents, the intervals overlap if every
    intent divides by the same population, as a crude rate does. Recorded as
    the ``implied_population_consistency`` note; a disagreement is a warning
    (the served values are CDC's, not derived from this).
    """
    observed = raw.filter(
        ~pl.col("is_trailing")
        & (pl.col("count_sup") != COUNT_SUPPRESSED)
        & (pl.col("count_sup") != "0")
    ).with_columns(
        pl.col("count_sup").cast(pl.Float64, strict=True).alias("_deaths"),
        pl.col("rate").cast(pl.Float64, strict=True).alias("_rate"),
    )
    groups = (
        observed.group_by("geoid", "year")
        .agg(
            (pl.col("_deaths") * 1e5 / (pl.col("_rate") + 0.05)).max().alias("_low"),
            (pl.col("_deaths") * 1e5 / (pl.col("_rate") - 0.05)).min().alias("_high"),
            pl.col("intent").n_unique().alias("_intents"),
        )
        .filter(pl.col("_intents") > 1)
    )
    disagree = groups.filter(pl.col("_low") > pl.col("_high")).height
    manifest.add_note(
        "implied_population_consistency",
        {
            "county_years_with_two_or_more_observed_intents": groups.height,
            "county_years_whose_implied_populations_disagree": disagree,
            "method": (
                "calendar-year rows with 10+ deaths, all intents: deaths x "
                "100,000 / (rate +/- 0.05); a county-year's intervals overlap "
                "if every intent divides by one population (crude rates)"
            ),
        },
    )
    if disagree:
        logger.warning(f"Implied populations disagree in {disagree} county-years")
    else:
        logger.info(
            f"Implied populations agree in all {groups.height} county-years "
            "with two or more observed intents (crude rates, one population)"
        )


# =============================================================================
# Value parsing
# =============================================================================


def _count_by(df: pl.DataFrame, condition: pl.Expr) -> dict[str, dict[str, int]]:
    """``{intent: {year: rows}}`` where ``condition`` holds (for the notes)."""
    counts = (
        df.filter(condition).group_by("intent", "year").len().sort("intent", "year")
    )
    out: dict[str, dict[str, int]] = {}
    for intent, year, n in counts.iter_rows():
        out.setdefault(intent, {})[str(year)] = int(n)
    return out


def parse_values(df: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """Typed gold metrics from the string columns, with the source checks.

    Returns ``year``, ``county_fips``, ``tract_geoid`` (NULL), ``intent``,
    :data:`METRIC_COLUMNS`, :data:`FLAG` and ``detail_level`` (``county``).
    Conversions:

    - ``count_sup``: ``1-9`` -> NULL (CDC withholds 1-9); otherwise digits,
      cast strictly (anything else stops the run).
    - ``rate``: cast strictly; ``-999`` -> NULL (a modeled rate CDC flags as
      unstable and does not publish); rounded to 0.1 after checking the
      difference is float noise only.
    - ``rate_m``: 0 / 1 -> boolean (anything else stops the run).
    - ``rate_m_ci``: ``-999`` -> NULL; ``lo-hi`` split on the hyphen (both
      positive); NULL in the source stays NULL.

    Source pattern checks (hard failures; the contract's quality SQL keeps the
    same invariants on gold): count withheld exactly when the rate is modeled;
    ``-999`` only on modeled rows, in rate and interval together; an interval
    exactly on modeled rows; a published count of 0 or at least 10, 0 exactly
    when the rate is 0; modeled rates above 0; no negative rate but the
    sentinel; the rate inside its interval.
    """
    staged = _stage_values(df)
    _check_value_pattern(staged)
    _note_value_nulls(staged, manifest)
    flag_map = {
        s: bool(float(s) == 1.0) for s in staged["rate_m"].unique().sort().to_list()
    }
    out = staged.select(
        pl.col("year").cast(pl.Int32),
        pl.col("geoid").alias("county_fips"),
        pl.lit(None, dtype=pl.Utf8).alias("tract_geoid"),
        pl.col("intent"),
        # -999 -> NULL; the rest at CDC's 0.1 (checked: float noise only).
        pl.when(_RATE_SENTINEL)
        .then(None)
        .otherwise(pl.col("_rate").round(RATE_DECIMALS))
        .alias(KEY_METRIC),
        pl.col("_ci_lo").round(RATE_DECIMALS).alias(CI_LOWER),
        pl.col("_ci_hi").round(RATE_DECIMALS).alias(CI_UPPER),
        _COUNT_VALUE.alias(COUNT),
        _MODELED.alias(FLAG),
        pl.lit("county").alias("detail_level"),
        pl.col("rate_m").alias("_rate_m"),
    )
    manifest.record_categorical(
        column=FLAG,
        map_dict=flag_map,
        bronze_series=out["_rate_m"],
        gold_series=out[FLAG],
    )
    return out.drop("_rate_m")


# Value expressions over the staged frame (string columns plus _rate, _flag,
# _ci_lo, _ci_hi from _stage_values).
_COUNT_WITHHELD = pl.col("count_sup") == COUNT_SUPPRESSED
_CI_SENTINEL = (pl.col("rate_m_ci") == SENTINEL_TEXT).fill_null(False)
_MODELED = pl.col("_flag") == 1.0
_RATE_SENTINEL = pl.col("_rate") == SENTINEL
# '1-9' -> NULL; every other count is digits (checked) and casts exactly.
_COUNT_VALUE = (
    pl.when(_COUNT_WITHHELD).then(None).otherwise(pl.col("count_sup")).cast(pl.Int64)
)


def _stage_values(df: pl.DataFrame) -> pl.DataFrame:
    """Numeric staging columns, with the format checks (hard failures).

    Rate and flag cast strictly (a new marker stops the run instead of
    becoming a silent NULL); the interval is split on its hyphen.
    """
    staged = df.with_columns(
        pl.col("rate").cast(pl.Float64, strict=True).alias("_rate"),
        pl.col("rate_m").cast(pl.Float64, strict=True).alias("_flag"),
        pl.col("rate_m_ci").str.extract(_CI, 1).cast(pl.Float64).alias("_ci_lo"),
        pl.col("rate_m_ci").str.extract(_CI, 2).cast(pl.Float64).alias("_ci_hi"),
    )
    _fail_on(
        staged,
        ~_COUNT_WITHHELD & ~pl.col("count_sup").str.contains(_COUNT_DIGITS),
        "with count_sup neither digits nor '1-9'",
        ["geoid", "intent", "period", "count_sup"],
    )
    _fail_on(
        staged,
        ~pl.col("_flag").is_in([0.0, 1.0]),
        "with rate_m neither 0 nor 1",
        ["geoid", "intent", "period", "rate_m"],
    )
    _fail_on(
        staged,
        (pl.col("_rate") < 0) & (pl.col("_rate") != SENTINEL),
        "with a negative rate other than -999",
        ["geoid", "intent", "period", "rate"],
    )
    _fail_on(
        staged,
        pl.col("rate_m_ci").is_not_null() & ~_CI_SENTINEL & pl.col("_ci_lo").is_null(),
        "with rate_m_ci neither 'lo-hi' nor -999",
        ["geoid", "intent", "period", "rate_m_ci"],
    )
    return staged


def _check_value_pattern(staged: pl.DataFrame) -> None:
    """The source's row-type pattern and 0.1 precision (hard failures)."""
    checks = {
        "count withheld (1-9) but rate not modeled, or the reverse": (
            _COUNT_WITHHELD != _MODELED
        ),
        "rate -999 but interval not -999, or the reverse": (
            _RATE_SENTINEL != _CI_SENTINEL
        ),
        "rate -999 on an observed (unmodeled) row": _RATE_SENTINEL & ~_MODELED,
        "interval present on an observed row, or missing on a modeled one": (
            pl.col("rate_m_ci").is_not_null() != _MODELED
        ),
        "published count between 1 and 9": _COUNT_VALUE.is_between(1, 9),
        "count 0 with a rate other than 0, or rate 0 with deaths": (
            ~_COUNT_WITHHELD & ((_COUNT_VALUE == 0) != (pl.col("_rate") == 0))
        ),
        "modeled rate not above 0": (
            _MODELED & ~_RATE_SENTINEL & (pl.col("_rate") <= 0)
        ),
        "rate outside its credible interval": pl.col("_ci_lo").is_not_null()
        & ((pl.col("_ci_lo") > pl.col("_rate")) | (pl.col("_rate") > pl.col("_ci_hi"))),
    }
    counts = staged.select(
        [expr.fill_null(False).sum().alias(name) for name, expr in checks.items()]
    ).row(0, named=True)
    broken = {k: v for k, v in counts.items() if v}
    if broken:
        raise ValueError(f"MIOV source pattern broken: {broken}")

    # Socrata float noise ("8.800000000000001") is rounded to CDC's 0.1; a
    # larger difference would be real precision and stops the run.
    _fail_on(
        staged,
        ~_RATE_SENTINEL & (_noise("_rate") > FLOAT_NOISE),
        f"with a rate not at {RATE_DECIMALS} decimal",
        ["geoid", "intent", "period", "rate"],
    )
    _fail_on(
        staged,
        pl.col("_ci_lo").is_not_null()
        & ((_noise("_ci_lo") > FLOAT_NOISE) | (_noise("_ci_hi") > FLOAT_NOISE)),
        f"with an interval bound not at {RATE_DECIMALS} decimal",
        ["geoid", "intent", "period", "rate_m_ci"],
    )


def _noise(column: str) -> pl.Expr:
    """Distance from the column's value to its 0.1 rounding."""
    return (pl.col(column) - pl.col(column).round(RATE_DECIMALS)).abs()


def _note_value_nulls(staged: pl.DataFrame, manifest: TransformManifest) -> None:
    """Manifest notes: every source marker that becomes NULL, and the
    rounding of float noise."""
    n_noise = staged.filter(~_RATE_SENTINEL & (_noise("_rate") > 0)).height
    manifest.add_note(
        "source_nulls",
        {
            "num_deaths_null_count_1_to_9": _count_by(staged, _COUNT_WITHHELD),
            f"{KEY_METRIC}_null_rate_minus_999": _count_by(staged, _RATE_SENTINEL),
            "ci_null_rate_m_ci_minus_999": _count_by(staged, _CI_SENTINEL),
            "ci_null_observed_rate_no_interval_published": _count_by(
                staged, pl.col("rate_m_ci").is_null()
            ),
            "note": (
                "Every NULL in gold comes from these source markers; nothing "
                "else is set to NULL. '1-9' is CDC's withheld count, -999 "
                "CDC's 'Unstable Rate' code (a modeled rate CDC flags as "
                "unstable and does not publish; a sentinel, not a §4b "
                "impossible value); CDC publishes intervals only for modeled "
                "rates."
            ),
        },
    )
    manifest.add_note(
        "rate_float_noise_rounded",
        {
            "rows": n_noise,
            "note": (
                "Every rate and interval bound was checked to lie within "
                f"{FLOAT_NOISE} of a {RATE_DECIMALS}-decimal value and rounded "
                "there; 'rows' counts rates the rounding changed. Socrata "
                "prints binary floats (e.g. 8.800000000000001), which "
                "usually parse to the double nearest the 1-decimal value "
                "already, so 0 is expected."
            ),
        },
    )


def map_intents(
    df: pl.DataFrame,
    column: str | None,
    mapping: Mapping[str, str],
    manifest: TransformManifest,
) -> pl.DataFrame:
    """``intent`` -> the topic's categorical ``column`` (``replace_strict``).

    For a single-intent topic pass ``column=None``: ``mapping`` names the one
    intent and ``intent`` is dropped. Recorded on the manifest when a column
    is produced.
    """
    if column is None:
        if set(df["intent"].unique()) != set(mapping) or len(mapping) != 1:
            raise ValueError(f"single-intent topic, found {df['intent'].unique()}")
        return df.drop("intent")
    out = df.with_columns(pl.col("intent").replace_strict(dict(mapping)).alias(column))
    manifest.record_categorical(
        column=column,
        map_dict=dict(mapping),
        bronze_series=out["intent"],
        gold_series=out[column],
    )
    return out.drop("intent")


# =============================================================================
# Schema
# =============================================================================


def _cat(categorical: str | None) -> list[str]:
    return [categorical] if categorical else []


def standard_columns(categorical: str | None = None) -> list[str]:
    """Gold column order (with ``detail_level``, dropped at export)."""
    return [
        "year",
        "county_fips",
        "tract_geoid",
        *_cat(categorical),
        *METRIC_COLUMNS,
        FLAG,
        "detail_level",
    ]


def target_types(categorical: str | None = None) -> dict[str, pl.DataType]:
    return {
        "year": pl.Int32,
        "county_fips": pl.Utf8,
        "tract_geoid": pl.Utf8,
        **{c: pl.Utf8 for c in _cat(categorical)},
        KEY_METRIC: pl.Float64,
        CI_LOWER: pl.Float64,
        CI_UPPER: pl.Float64,
        COUNT: pl.Int64,
        FLAG: pl.Boolean,
        "detail_level": pl.Utf8,
    }


def natural_keys(categorical: str | None = None) -> list[str]:
    return ["year", "county_fips", "tract_geoid", *_cat(categorical)]


def dedup_keys(categorical: str | None = None) -> dict[str, list[str]]:
    """``deduplicate_by_levels`` keys: county rows only."""
    return {"county": ["year", "county_fips", *_cat(categorical)]}


# =============================================================================
# Contract prose and declarations
# =============================================================================

CRUDE_SENTENCE = (
    "Rates are crude (deaths per 100,000 residents of all ages), not "
    "age-adjusted, so places with older or younger populations are not "
    "directly comparable."
)
SUPPRESSION_SENTENCE = (
    "Where a county had 1 to 9 deaths CDC withholds the count (shown as "
    f"'1-9': {COUNT} NULL, never a zero, never backed out of a total)"
)
# CDC's MIOV data dictionary labels -999 "Unstable Rate", and CDC's methods
# page says modeled rates are withheld for instability: the model is not
# said to have produced nothing. Every -999 sentence below uses this wording.
_UNSTABLE = "CDC flags the modeled rate as unstable and does not publish it"
MODEL_SENTENCE = (
    "and publishes instead an estimate from its Bayesian model, which borrows "
    f"strength from neighboring counties ({FLAG} true), with a 95% credible "
    "interval; a modeled rate is not deaths divided by population, and where "
    f"{_UNSTABLE} (-999 in the source) the rate and interval are NULL."
)

# A short sentence each topic puts right after its opening sentence: Data
# Talk keeps `limitations` only up to the last full stop before character 500
# (`answerer._truncate_at_sentence`), and SUPPRESSION_SENTENCE +
# MODEL_SENTENCE form one long sentence that ends past that point.
ESTIMATE_LEAD = (
    "Counties with 1 to 9 deaths get a CDC model estimate in place of an "
    f"observed rate ({FLAG} true), so many county rates are estimates."
)


def trailing_window_sentence(window: TtmWindow) -> str:
    """The trailing window left out, for ``limitations``."""
    return (
        f"Not included: CDC's provisional trailing 12 months ({window.text}), "
        "which CDC revises and rolls forward monthly; every row here is a "
        "calendar year."
    )


def source_text(snapshot: Snapshot) -> str:
    """The contract ``source`` string, dated by the snapshot read."""
    return (
        "Centers for Disease Control and Prevention, National Center for "
        "Injury Prevention and Control, Mapping Injury, Overdose, and Violence "
        f"(MIOV), county dataset (data.cdc.gov {DATASET_ID}), based on National "
        "Center for Health Statistics National Vital Statistics System death "
        f"records, as retrieved {snapshot.retrieved}"
    )


def column_declarations(
    *,
    event: str,
    years: Collection[int],
    window: TtmWindow,
    categorical_column: dict | None,
    rate_label: str,
    rate_example: float,
    count_example: int,
    count_note: str = "",
    rate_note: str = "",
) -> list[dict]:
    """Every gold column's contract declaration, in gold column order.

    ``event`` is the plural noun of what is counted ("suicide deaths").
    ``categorical_column`` is the topic's own categorical (e.g. ``method``),
    authored by the topic, or None for a single-intent topic. ``rate_note`` /
    ``count_note`` append topic-specific sentences to the key metric's and
    the count's descriptions.
    """
    return [
        *_key_declarations(years, window),
        *([categorical_column] if categorical_column is not None else []),
        *_metric_declarations(
            event=event,
            rate_label=rate_label,
            rate_example=rate_example,
            count_example=count_example,
            count_note=count_note,
            rate_note=rate_note,
        ),
    ]


_WITHHELD = (
    "Withheld by CDC: the county had 1 to 9 deaths in the year (shown as "
    f"'1-9'); its rate is CDC's modeled estimate ({FLAG} true). Never a "
    "zero, and never backed out of a total."
)
_NO_RATE = (
    f"No rate: the county had 1 to 9 deaths ({FLAG} true) and {_UNSTABLE} "
    "(-999 in the source). Never a zero."
)
_NO_INTERVAL = (
    f"No interval: the rate is observed ({FLAG} false: 0 or 10 or more "
    "deaths), and CDC publishes credible intervals only for modeled "
    f"rates; or the county had 1 to 9 deaths ({FLAG} true) and "
    f"{_UNSTABLE} or its interval (-999 in the source)."
)


def _key_declarations(years: Collection[int], window: TtmWindow) -> list[dict]:
    """``year``, ``county_fips``, ``tract_geoid``."""
    first, last = min(years), max(years)
    return [
        {
            "name": "year",
            "type": "int32",
            "nullable": False,
            "example": last,
            "description": (
                f"Calendar year of death ({first}-{last}), final as CDC "
                "publishes it. CDC's provisional trailing 12 months "
                f"({window.text}) are not included."
            ),
        },
        {
            "name": "county_fips",
            "type": "string",
            "nullable": False,
            "example": "13121",
            "description": (
                "5-digit county FIPS code as published (FK to the counties "
                "dimension): the decedent's county of residence. Every row is "
                "a county; CDC publishes no Georgia total in this dataset."
            ),
        },
        {
            "name": "tract_geoid",
            "type": "string",
            "description": (
                "Always NULL: this dataset is by county. Kept for the health "
                "domain's standard key shape."
            ),
            "null_meaning": "Always NULL (county rows only).",
        },
    ]


def _metric_declarations(
    *,
    event: str,
    rate_label: str,
    rate_example: float,
    count_example: int,
    count_note: str,
    rate_note: str,
) -> list[dict]:
    """The rate, its interval, the count and the modeled flag."""
    return [
        {
            "name": KEY_METRIC,
            "type": "float64",
            "unit": "rate_per_population",
            "key_metric": True,
            "label": rate_label,
            "example": rate_example,
            "null_meaning": _NO_RATE,
            "short_description": (
                f"{event.capitalize()} per 100,000 residents a year (crude); an "
                "estimate from CDC's model where the county had 1-9 deaths."
            ),
            "description": (
                f"{event.capitalize()} per 100,000 residents of the county in "
                "the year, crude (all ages, not age-adjusted), as CDC "
                "publishes it (rounded to 0.1). With 0 or 10 or more deaths it "
                "is the observed rate (deaths / population x 100,000; 0 with "
                "no deaths). With 1 to 9 deaths it is an estimate from CDC's "
                "Bayesian model, which borrows strength from neighboring "
                f"counties to steady small counts and protect privacy ({FLAG} "
                "true), with a 95% credible interval: not deaths / "
                "population, and never 0. Rates never add or average across "
                "counties, and no population is published to weight them."
                f"{rate_note}"
            ),
        },
        {
            "name": CI_LOWER,
            "type": "float64",
            "unit": "rate_per_population",
            "label": "Modeled Rate 95% Credible Interval Lower Bound",
            "null_meaning": _NO_INTERVAL,
            "description": (
                f"Lower bound of the 95% credible interval of {KEY_METRIC}, "
                f"as CDC publishes it, for modeled rates only ({FLAG} true): "
                "under CDC's model, the true rate lies in the interval with "
                "95% probability. Wide for small counties."
            ),
        },
        {
            "name": CI_UPPER,
            "type": "float64",
            "unit": "rate_per_population",
            "label": "Modeled Rate 95% Credible Interval Upper Bound",
            "null_meaning": _NO_INTERVAL,
            "description": (
                f"Upper bound of the 95% credible interval of {KEY_METRIC}, "
                f"as CDC publishes it, for modeled rates only ({FLAG} true)."
            ),
        },
        {
            "name": COUNT,
            "type": "int64",
            "unit": "count",
            "label": "Deaths",
            "example": count_example,
            "null_meaning": _WITHHELD,
            "description": (
                f"Number of {event} among residents of the county in the "
                "year, as CDC publishes it: 0, or 10 and more; CDC withholds "
                f"1 to 9 (NULL here, {FLAG} true). A published 0 is a real "
                "zero. Adds across counties only where none is NULL, so a sum "
                "over counties with a NULL is an undercount: there is no "
                f"Georgia total in this dataset.{count_note}"
            ),
        },
        {
            "name": FLAG,
            "type": "boolean",
            "exclude_from_grain": True,
            "nullable": False,
            "example": False,
            "label": "Rate Is Modeled",
            "short_description": (
                "True when the rate is CDC's model estimate (1-9 deaths, count "
                "withheld)."
            ),
            "description": (
                "CDC's modeled-rate flag (rate_m): true where the county had 1 "
                f"to 9 deaths, so {COUNT} is withheld and {KEY_METRIC} is an "
                "estimate from CDC's Bayesian model with a 95% credible "
                f"interval (rate and interval NULL where {_UNSTABLE}, -999 "
                "in the source); false where the rate is observed (0 or 10 or "
                "more deaths). Describes the row, not part of its key."
            ),
        },
    ]


def shared_quality_checks(
    *, rows_per_year: int, categorical: str | None = None
) -> list[dict]:
    """Quality checks every MIOV county topic carries (§15b).

    ``rows_per_year``: 159 counties times the number of values of the
    topic's categorical (1 if none).
    """
    return [
        {
            "name": "rate_inside_its_credible_interval",
            "description": (
                f"{CI_LOWER} <= {KEY_METRIC} <= {CI_UPPER} wherever an "
                "interval is published (modeled rates)."
            ),
            "dimension": "accuracy",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {CI_LOWER} IS NOT NULL"
                f" AND ({KEY_METRIC} IS NULL OR {CI_UPPER} IS NULL"
                f" OR {CI_LOWER} > {KEY_METRIC} OR {KEY_METRIC} > {CI_UPPER})"
            ),
            "mustBe": 0,
        },
        {
            "name": "count_withheld_exactly_when_rate_modeled",
            "description": (
                f"{COUNT} is NULL (CDC's '1-9') exactly on the rows whose "
                f"rate is modeled ({FLAG} true)."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {FLAG} IS NULL"
                f" OR ({COUNT} IS NULL) <> {FLAG}"
            ),
            "mustBe": 0,
        },
        {
            "name": "interval_exactly_on_published_modeled_rates",
            "description": (
                "Both interval bounds are published exactly where the rate is "
                "modeled and published: CDC gives intervals only for modeled "
                f"rates, and where {_UNSTABLE} (-999 in the source) there is "
                "neither rate nor interval. An observed rate is never NULL."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE ({CI_LOWER} IS NULL) <>"
                f" ({CI_UPPER} IS NULL) OR ({CI_LOWER} IS NOT NULL) <>"
                f" ({FLAG} AND {KEY_METRIC} IS NOT NULL)"
                f" OR ({KEY_METRIC} IS NULL AND NOT {FLAG})"
            ),
            "mustBe": 0,
        },
        {
            "name": "published_count_zero_or_at_least_10",
            "description": (
                f"A published {COUNT} is 0 or at least 10: CDC withholds 1 to 9."
            ),
            "dimension": "accuracy",
            "query": f"SELECT COUNT(*) FROM {{object}} WHERE {COUNT} BETWEEN 1 AND 9",
            "mustBe": 0,
        },
        {
            "name": "zero_deaths_exactly_when_rate_zero",
            "description": (
                f"{KEY_METRIC} is 0 exactly where {COUNT} is 0 (an observed "
                "rate of no deaths); every other published rate, modeled ones "
                "included, is above 0."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE ({COUNT} = 0 AND"
                f" ({KEY_METRIC} IS NULL OR {KEY_METRIC} <> 0)) OR"
                f" ({KEY_METRIC} IS NOT NULL AND {KEY_METRIC} <= 0 AND"
                f" ({COUNT} IS NULL OR {COUNT} <> 0))"
            ),
            "mustBe": 0,
        },
        {
            "name": "full_county_grid_every_year",
            "description": (
                f"Each year has {rows_per_year} rows: all "
                f"{NUM_GEORGIA_COUNTIES} counties"
                + (f" for every {categorical} value" if categorical else "")
                + " (CDC publishes zeros and withheld counts as rows)."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, COUNT(*) AS n,"
                " COUNT(DISTINCT county_fips) AS c FROM {object} GROUP BY year)"
                f" WHERE n <> {rows_per_year} OR c <> {NUM_GEORGIA_COUNTIES}"
            ),
            "mustBe": 0,
        },
        {
            "name": "year_not_before_2000",
            "description": (
                "Health topics start in calendar year 2000 (the domain floor)."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE year < {FIRST_HEALTH_YEAR}"
            ),
            "mustBe": 0,
        },
        {
            "name": "county_rows_only",
            "description": (
                "Structural fact: MIOV's county dataset has county rows only "
                "(no Georgia total), so county_fips is never NULL and "
                "tract_geoid always is."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object}"
                " WHERE county_fips IS NULL OR tract_geoid IS NOT NULL"
            ),
            "mustBe": 0,
        },
    ]


def subset_quality_checks(
    *,
    column: str,
    whole: str,
    part: str,
    part_noun: str,
    whole_noun: str,
    name_noun: str = "deaths",
) -> list[dict]:
    """Checks for an intent pair where ``part`` deaths are a subset of ``whole``.

    Firearm suicides within all suicides, firearm homicides within all
    homicides (``column`` the topic's categorical). Rates are compared only
    where both are observed: they then share the county's population, so the
    part's rounded rate cannot exceed the whole's. Modeled rates come from
    separate model fits and carry no such guarantee, so they are not checked.
    ``name_noun`` words the check names (``suicides`` ->
    ``firearm_suicides_within_all_suicides``).
    """
    pivot = (
        "SELECT year, county_fips,"
        f" MAX(CASE WHEN {column} = '{whole}' THEN {COUNT} END) AS whole_n,"
        f" MAX(CASE WHEN {column} = '{part}' THEN {COUNT} END) AS part_n,"
        f" MAX(CASE WHEN {column} = '{whole}' AND NOT {FLAG}"
        f" THEN {KEY_METRIC} END) AS whole_r,"
        f" MAX(CASE WHEN {column} = '{part}' AND NOT {FLAG}"
        f" THEN {KEY_METRIC} END) AS part_r"
        " FROM {object} GROUP BY year, county_fips"
    )
    return [
        {
            "name": f"{part}_{name_noun}_within_{whole}_{name_noun}",
            "description": (
                f"{part_noun.capitalize()} are a subset of {whole_noun}: where "
                f"both counts are published, the {part} count is at most the "
                f"{whole} count; a {part} count of 10 or more means the "
                f"{whole} count is published too (it is at least as large); "
                f"and no {whole_noun} means no {part_noun}."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM ({pivot}) WHERE (part_n > whole_n)"
                " OR (part_n >= 10 AND whole_n IS NULL)"
                " OR (whole_n = 0 AND (part_n IS NULL OR part_n <> 0))"
            ),
            "mustBe": 0,
        },
        {
            "name": f"observed_{part}_rate_within_{whole}_rate",
            "description": (
                f"Where both rates are observed (not modeled), the {part} rate "
                f"is at most the {whole} rate: same county, same population, "
                "fewer deaths. Modeled rates are separate model estimates and "
                "are not compared."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM ({pivot}) WHERE part_r IS NOT NULL"
                " AND whole_r IS NOT NULL AND part_r > whole_r"
            ),
            "mustBe": 0,
        },
    ]


def check_pinned_cases(found: object, pinned: object, *, what: str, pin: str) -> None:
    """Stop when the cases a topic's ``limitations`` names have moved.

    A modeled subset rate can exceed its total's rate (separate model fits),
    which no quality check can order, so each topic finds those cases on
    every run and pins the ones its prose names: ``homicide_deaths``'
    firearm rates above the all-homicide rate, ``firearm_deaths``' sibling
    firearm subset rates above its own. ``found`` and ``pinned`` compare
    with ``==`` (a set of keys, or a list of dicts in a fixed order); a
    re-pull that changes them must update the pin (named by ``pin``) and the
    prose together.
    """
    if found != pinned:
        raise ValueError(
            f"{what} moved: {found} (pinned {pinned}). Update {pin} and the prose."
        )


def coverage(gold: pl.DataFrame, categorical: str | None = None) -> dict:
    """Rows, withheld counts and model estimates per year (and categorical
    value), for ``limitations`` and the manifest."""
    keys = ["year", *_cat(categorical)]
    per = (
        gold.group_by(keys)
        .agg(
            pl.len().alias("rows"),
            pl.col(COUNT).is_null().sum().alias("count_withheld"),
            pl.col(FLAG).sum().alias("rate_modeled"),
            (pl.col(FLAG) & pl.col(KEY_METRIC).is_null()).sum().alias("no_rate"),
            (pl.col(COUNT) == 0).sum().alias("zero_deaths"),
        )
        .sort(keys)
    )
    rows = gold.height
    modeled = int(gold[FLAG].sum())
    return {
        "rows": rows,
        "rate_modeled": modeled,
        "rate_modeled_pct": round(100 * modeled / rows) if rows else 0,
        "no_rate": int((gold[FLAG] & gold[KEY_METRIC].is_null()).sum()),
        "per_group": per.to_dicts(),
    }

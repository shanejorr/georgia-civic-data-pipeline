"""Shared reader, pins and prose for the OASIS Mapping Tool tract exports.

Two gold topics read the shared bronze ``health/oasis/maps_mortality``:

- ``health/oasis/deaths_all_causes_tract`` (deaths and average age at death;
  this module was written with it and is owned by it);
- ``health/oasis/premature_death_ypll_tract`` (YPLL 75; imports this module
  and never edits it).

A later tract topic from another Mapping Tool map (the overdose map's
``health/oasis/maps_mortalitydrugoverdoses``) can reuse the reader by passing
its own ``Measure`` and ``bronze_dir``.

What the exports are (``bronze-data-structure.md`` of the shared directory;
``src/etl/health/oasis/maps.py`` pulled them): OASIS Mapping Tool, mortality
map, Mapping Unit = Census Tract, Aggregation = 5-Year Aggregates, Save Data.
One ``.xlsx`` per measure and fixed 5-year window (2001-2005 ... 2021-2025),
named ``{measure}_{start}-{end}.xlsx``, every other control at the page
default (all causes, races, ethnicities, sexes, ages). One sheet, two columns:

- row 1: the title, ``"<measure title> by Census Tract of Residence, All
  Counties, <window>"``;
- row 2: ``Geography`` and the measure label with a leading newline;
- rows 3-2798: the 2,796 2020 tracts (GEOID text, value), sorted;
- then a trailer: the suppression note in column A (``0-4`` for counts,
  ``*`` for the average age), blank rows, and in column B the ``Created:``
  stamp, copyright, DPH/OHIP lines and the suggested citation.

The reader (``read_export``) uses ``openpyxl`` directly, not
``read_bronze_file``: that reader takes the title row as the header and maps
``*`` to NULL, so an average-age marker could not be told from an empty
cell. Here every cell keeps its Excel type: a value is a number or exactly
the measure's marker, and anything else stops the run. It returns the same
read-loss accounting as ``read_bronze_file`` (raw = rows in the data block
between the header and the suppression note, parsed = tract rows kept) for
``TransformManifest.record_read_loss``; any difference stops the run.

Checks on every file (each stops the run): the exact file set of the
directory; one sheet named ``Sheet1``; the title names the measure and the
window of the file name; the header; 2,796 tract rows, unique, sorted,
exactly the tracts dimension's GEOIDs; the trailer's suppression note and
``Created:`` stamp (date pinned: ``EXPORT_CREATED_DATE``); every value a
non-negative number on the measure's step (deaths whole, YPLL half-years,
average age 0.1 year) or exactly its marker. ``check_window_pins`` holds the
per-window marker counts and published sums (``DEATHS_PINS`` for deaths,
``AVG_AGE_MARKER_COUNTS`` for the average age; the YPLL topic pins its own).

Suppression (``src/etl/health/CLAUDE.md``, "Suppression and small cells"):
OASIS shows tract counts under 5 as ``0-4`` and the average age on fewer than
5 deaths as ``*``; both are NULL in gold and never filled in. Complementary
suppression (decision 8, Shane 2026-10-29; extended 2026-10-30 to complete
its intent, never undo a publisher's suppression): OASIS's county deaths and
YPLL equal the sum of the county's tracts, so in a county-window with any
``0-4`` tract the county total minus the published tracts gives the hidden
tracts' total, which with one hidden tract gives it away and with several
can still pin them (DeKalb 2001-2005: two tracts, 8 deaths left over, so
4 each). ``secondary_suppression`` therefore NULLs one more tract in every
county-window with a ``0-4`` tract, the same tract in both tract topics
(``apply_secondary``; 61 county-windows, 2001-2025). The pick is
value-independent (orchestrator decision, 2026-10-30): among the published
tracts with at least ``COMPLEMENTARY_DEATHS`` (20) deaths, the one whose
public hash of (window end year, GEOID) (``pick_hash``) is smallest; a
county-window with no such tract uses the same hash among tracts with at
least ``MIN_COMPLEMENTARY_DEATHS`` (9 = 5 + 4). A rule that sorts by the
hidden tract's own deaths tells a reader who knows it where those deaths
lie (the fewest-deaths pick let 17 of 61 county-windows be narrowed, and
pinned Clarke 2021-2025's ``0-4`` tract at 4); a hash tells nothing beyond
the floor, and a floor of 20 leaves the hidden total at least 15 above
anything a ``0-4`` tract could be read as. ``check_county_residuals`` proves
it every run against the county topics' window totals
(``county_window_totals``). The served prose says only that the extra NULL
holds 5 or more deaths, never how it is picked.
No county or state row is built from tracts (it would leave out, or with
OASIS's county totals reveal, the ``0-4`` cells). ``0-4`` includes true
zeros: the statewide deaths inside the ``0-4`` cells are fewer than the
cells in four of the five windows (bronze report reconciliation), so a NULL
never means "at least one death".

Public API (signatures stable; the sibling topic depends on them):

- constants: ``BRONZE_DIR``, ``TRACTS_DIM``, ``TRACT_COUNT``, ``WINDOWS``,
  ``YEARS``, ``YEAR_WINDOW``, ``SOURCE_URL``, ``DEFINITIONS_URL``, ``RETRIEVED``,
  ``TRACTS_SINCE``, ``NEWEST_YEAR_ADDED``, ``COUNT_MARKER``,
  ``AVG_AGE_MARKER``;
- ``Window``, ``Measure``, ``WindowPin``; ``DEATHS``, ``YPLL75``,
  ``AVG_AGE``, ``MEASURES``; ``DEATHS_PINS``, ``AVG_AGE_MARKER_COUNTS``;
- ``check_file_set``, ``read_export``, ``read_measure``, ``check_tracts``,
  ``check_window_pins``, ``check_same_suppression``,
  ``suppressed_cells``;
- complementary suppression (decision 8 of 2026-10-29, extended
  2026-10-30): ``COMPLEMENTARY_DEATHS``, ``MIN_COMPLEMENTARY_DEATHS``,
  ``pick_hash``, ``COUNTY_DEATHS_GOLD``,
  ``COUNTY_YPLL_GOLD``, ``secondary_suppression``, ``county_window_totals``,
  ``check_county_residuals``, ``apply_secondary``, ``SECONDARY_REASON``,
  ``secondary_null_meaning``, ``secondary_sentence``, ``lone_null_check``;
- prose: ``source_text``, ``year_description``, ``year_meaning``,
  ``key_column_declarations``, ``COUNT_NULL_MEANING``, and the sentences
  ``WINDOW_SENTENCE``, ``TRACT_ROWS_SENTENCE``, ``CONFIDENTIALITY_SENTENCE``,
  ``NOT_SUMMABLE_SENTENCE``, ``GEOGRAPHY_SENTENCE``, ``RESIDENCE_SENTENCE``,
  ``NEWEST_WINDOW_SENTENCE``, ``NO_TRACT_RATES_SENTENCE``,
  ``COUNTY_TOPICS_SENTENCE``;
- ``shared_quality_checks``.
"""

from __future__ import annotations

import hashlib
import logging
import re
from dataclasses import dataclass
from pathlib import Path

import openpyxl
import polars as pl

from src.utils.transformers import TransformManifest

logger = logging.getLogger(__name__)

# =============================================================================
# Pins
# =============================================================================

BRONZE_DIR = Path("data/bronze/health/oasis/maps_mortality")
TRACTS_DIM = Path("data/gold/_dimensions/tracts.parquet")
# Every 2020 Georgia tract, in every window and file (maps.py checks it at
# download; the reader and check_tracts check it again).
TRACT_COUNT = 2796

SOURCE_URL = "https://oasis.state.ga.us/gis/TrendableMaps/agsMortTrend.aspx"
DEFINITIONS_URL = (
    "https://oasis.state.ga.us/gis/TrendableMaps/content/DefTrendMapMort.html"
)
# Bronze _provenance.md (UTC); the workbooks' own "Created:" stamps read
# 10/23/2026 evening, US Eastern, the same moment.
RETRIEVED = "2026-10-24"
EXPORT_CREATED_DATE = "10/23/2026"
# OASIS Latest Updates: "Mapping Tool - now uses 2020 Census Tract boundaries,
# as does CHNA Dashboard Maps. (12/1/2023)".
TRACTS_SINCE = "2023-12-01"
# OASIS update log (catalog A1): 2025 deaths added; OASIS adds a year once
# its data are closed out and marks no year provisional.
NEWEST_YEAR_ADDED = "2026-07-29"

COUNT_MARKER = "0-4"
AVG_AGE_MARKER = "*"

_TRACT_RE = re.compile(r"^13\d{9}$")
_CREATED_RE = re.compile(r"^Created: (\d{1,2}/\d{1,2}/\d{4}) ")
_FILE_RE = re.compile(r"^(?P<slug>[a-z0-9_]+)_(?P<start>\d{4})-(?P<end>\d{4})\.xlsx$")
# Documentation files kept beside the exports (never ingested).
_DOC_FILES = frozenset({"_provenance.md", "bronze-data-structure.md"})


@dataclass(frozen=True)
class Window:
    """One fixed 5-year Mapping Tool window; gold ``year`` is its end year."""

    start: int
    end: int

    @property
    def label(self) -> str:
        return f"{self.start}-{self.end}"

    @property
    def year(self) -> int:
        return self.end


# OASIS's windows are fixed and consecutive (1996-2000 is before the 2000
# start of every health topic, so it was never pulled).
WINDOWS: tuple[Window, ...] = tuple(
    Window(end - 4, end) for end in (2005, 2010, 2015, 2020, 2025)
)
YEARS: tuple[int, ...] = tuple(w.year for w in WINDOWS)
# The contract ``year_window``: every row pools 5 years, named by the
# window's end year. The emitter reads ``overlapping`` (False: the windows
# are back to back) from the gold years, and lists only missing windows as
# ``year_gaps``, never the years inside one.
YEAR_WINDOW: dict[str, int] = {"years": 5}


@dataclass(frozen=True)
class Measure:
    """One Mapping Tool measure as its Save Data export shows it."""

    slug: str  # file-name prefix
    title: str  # title row, before ", All Counties, <window>"
    header: str  # column B header, without its leading newline
    marker: str  # the one non-numeric value cells may hold
    note: str  # the trailer's suppression note, verbatim
    step: float  # every value is a multiple of this (1, 0.5, 0.1)


DEATHS = Measure(
    slug="deaths",
    title="Number of Deaths by Census Tract of Residence",
    header="Number of Deaths",
    marker=COUNT_MARKER,
    note="Numbers based on <5 events are indicated as '0-4'.",
    step=1.0,
)
YPLL75 = Measure(
    slug="ypll75",
    title="Number of YPLL 75 by Census Tract of Residence",
    header="Number of YPLL 75",
    marker=COUNT_MARKER,
    note="Numbers based on <5 events are indicated as '0-4'.",
    # OASIS counts each death at the middle of its year of age.
    step=0.5,
)
AVG_AGE = Measure(
    slug="avg_age",
    title="Average Age at Death by Census Tract of Residence",
    header="Average Age at Death",
    marker=AVG_AGE_MARKER,
    note="AAAD based on <5 deaths are indicated by an *.",
    step=0.1,
)
MEASURES: tuple[Measure, ...] = (DEATHS, YPLL75, AVG_AGE)


@dataclass(frozen=True)
class WindowPin:
    """A window's marker count and the sum of its published values."""

    markers: int
    published_sum: float | None = None


# deaths_*.xlsx, per window end year (bronze report; the catalog's probe is
# the 2021-2025 file: 2,796 tracts, 15 '0-4' cells, published sum 506,154).
DEATHS_PINS: dict[int, WindowPin] = {
    2005: WindowPin(23, 326_758),
    2010: WindowPin(14, 343_179),
    2015: WindowPin(15, 375_152),
    2020: WindowPin(15, 438_388),
    2025: WindowPin(15, 506_154),
}
# avg_age_*.xlsx: the '*' cells (the same tracts as the deaths '0-4' cells,
# checked cell for cell by check_same_suppression).
AVG_AGE_MARKER_COUNTS: dict[int, WindowPin] = {
    2005: WindowPin(23),
    2010: WindowPin(14),
    2015: WindowPin(15),
    2020: WindowPin(15),
    2025: WindowPin(15),
}


class TractMapsError(RuntimeError):
    """A Mapping Tool export does not look as pinned: the run stops."""


def _fail(message: str) -> None:
    logger.error(message)
    raise TractMapsError(message)


# =============================================================================
# Reading
# =============================================================================


def export_path(
    measure: Measure, window: Window, bronze_dir: Path = BRONZE_DIR
) -> Path:
    """The bronze file of one measure and window."""
    return bronze_dir / f"{measure.slug}_{window.label}.xlsx"


def check_file_set(
    measures: tuple[Measure, ...] = MEASURES, bronze_dir: Path = BRONZE_DIR
) -> None:
    """Stop unless the directory holds exactly each measure x window file.

    ``measures`` is every measure the directory holds (all three for
    ``maps_mortality``), not only the ones a topic reads: a new window or
    measure must go through ``/bronze-data-structure`` and these pins first.
    """
    expected = {export_path(m, w, bronze_dir).name for m in measures for w in WINDOWS}
    found = {p.name for p in bronze_dir.iterdir() if p.is_file()} - _DOC_FILES
    if found != expected:
        _fail(
            f"{bronze_dir}: file set differs from the pins: missing "
            f"{sorted(expected - found)}, unexpected {sorted(found - expected)}"
        )
    for name in found:
        match = _FILE_RE.match(name)
        if match is None or int(match["end"]) - int(match["start"]) != 4:
            _fail(f"{bronze_dir}/{name}: not a fixed 5-year window file name")


def _is_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _check_value(value: object, measure: Measure, where: str) -> float | None:
    """A cell's value as a float, None for the marker; anything else stops."""
    if isinstance(value, str):
        if value != measure.marker:
            _fail(f"{where}: unexpected text {value!r} (marker is {measure.marker!r})")
        return None
    if not _is_number(value):
        _fail(f"{where}: unexpected cell {value!r}")
    number = float(value)
    # Every value is non-negative and on the measure's step (whole deaths,
    # half-year YPLL, average age to 0.1): anything else is not this export.
    scaled = number / measure.step
    if number < 0 or abs(scaled - round(scaled)) > 1e-6:
        _fail(f"{where}: {value!r} is negative or off the {measure.step} step")
    return number


def _trailer(rows: list[tuple], measure: Measure, where: str) -> str:
    """Check the trailer after the data block; return the Created: date."""
    texts_a = [r[0] for r in rows if r and isinstance(r[0], str) and r[0].strip()]
    texts_b = [r[1] for r in rows if len(r) > 1 and isinstance(r[1], str)]
    if not texts_a or texts_a[0] != measure.note:
        _fail(f"{where}: trailer note {texts_a[:1]} is not {measure.note!r}")
    created = [m[1] for t in texts_b if (m := _CREATED_RE.match(t))]
    if len(created) != 1:
        _fail(f"{where}: expected one 'Created:' stamp in the trailer, got {created}")
    if created[0] != EXPORT_CREATED_DATE:
        _fail(f"{where}: Created {created[0]}, pinned {EXPORT_CREATED_DATE}")
    return created[0]


def read_export(
    measure: Measure,
    window: Window,
    manifest: TransformManifest,
    bronze_dir: Path = BRONZE_DIR,
) -> pl.DataFrame:
    """Read and check one export.

    Returns one row per tract: ``year`` (Int32, the window's end year),
    ``tract_geoid`` (Utf8), ``value`` (Float64, NULL where the cell is the
    marker) and ``suppressed`` (Boolean, True exactly there). Records the
    file, its bronze rows and its read loss on ``manifest``.
    """
    path = export_path(measure, window, bronze_dir)
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        if wb.sheetnames != ["Sheet1"]:
            _fail(f"{path.name}: sheets {wb.sheetnames}, expected ['Sheet1']")
        rows = [tuple(r) for r in wb["Sheet1"].iter_rows(values_only=True)]
    finally:
        wb.close()

    title = f"{measure.title}, All Counties, {window.label}"
    if not rows or rows[0][0] != title:
        _fail(f"{path.name}: title {rows[0][0] if rows else None!r} is not {title!r}")
    header = ("Geography", f"\n{measure.header}")
    if len(rows) < 2 or tuple(rows[1][:2]) != header:
        _fail(f"{path.name}: header {rows[1][:2] if len(rows) > 1 else None!r}")

    # The data block runs from row 3 to the row holding the suppression note.
    note_at = next(
        (i for i, r in enumerate(rows) if i > 1 and r and r[0] == measure.note), None
    )
    if note_at is None:
        _fail(f"{path.name}: suppression note {measure.note!r} not found")
    block = [r for r in rows[2:note_at] if any(c not in (None, "") for c in r)]
    tract_rows = [r for r in block if isinstance(r[0], str) and _TRACT_RE.match(r[0])]
    created = _trailer(rows[note_at:], measure, path.name)

    if len(tract_rows) != len(block):
        _fail(
            f"{path.name}: {len(block) - len(tract_rows)} non-tract row(s) in the "
            f"data block, e.g. {[r for r in block if r not in tract_rows][:3]}"
        )
    geoids = [r[0] for r in tract_rows]
    if len(geoids) != TRACT_COUNT or len(set(geoids)) != TRACT_COUNT:
        _fail(f"{path.name}: {len(geoids)} tract rows, {len(set(geoids))} unique")
    if geoids != sorted(geoids):
        _fail(f"{path.name}: tract rows are not sorted by GEOID")
    if any(len(r) > 2 and any(c is not None for c in r[2:]) for r in rows):
        _fail(f"{path.name}: a cell beyond column B")

    values = [_check_value(r[1], measure, f"{path.name} {r[0]}") for r in tract_rows]
    frame = pl.DataFrame(
        {
            "year": [window.year] * len(geoids),
            "tract_geoid": geoids,
            "value": values,
        },
        schema={"year": pl.Int32, "tract_geoid": pl.Utf8, "value": pl.Float64},
    ).with_columns(suppressed=pl.col("value").is_null())

    manifest.record_file(
        path, window.year, measure.slug, frame.height, ["Geography", measure.header]
    )
    manifest.record_read_loss(window.year, path.name, len(block), frame.height)
    manifest.notes.setdefault("export_created", {})[path.name] = created
    logger.info(
        f"{path.name}: {frame.height} tracts, "
        f"{int(frame['suppressed'].sum())} {measure.marker!r} cells"
    )
    return frame


def read_measure(
    measure: Measure, manifest: TransformManifest, bronze_dir: Path = BRONZE_DIR
) -> pl.DataFrame:
    """Every window of one measure, stacked (``read_export``'s columns)."""
    return pl.concat(
        [read_export(measure, w, manifest, bronze_dir) for w in WINDOWS],
        how="vertical",
    )


# =============================================================================
# Checks
# =============================================================================


def check_tracts(frame: pl.DataFrame, what: str, tracts_dim: Path = TRACTS_DIM) -> None:
    """Stop unless every year holds exactly the tracts dimension's GEOIDs."""
    dim = set(pl.read_parquet(tracts_dim, columns=["tract_geoid"])["tract_geoid"])
    if len(dim) != TRACT_COUNT:
        _fail(f"{tracts_dim}: {len(dim)} tracts, pinned {TRACT_COUNT}")
    for (year,), part in frame.group_by("year", maintain_order=True):
        got = set(part["tract_geoid"])
        if got != dim or part.height != TRACT_COUNT:
            _fail(
                f"{what} {year}: {part.height} rows; not in the dimension "
                f"{sorted(got - dim)[:5]}, missing {sorted(dim - got)[:5]}"
            )
    if sorted(frame["year"].unique()) != list(YEARS):
        _fail(f"{what}: years {sorted(frame['year'].unique())}, pinned {YEARS}")


def check_window_pins(
    frame: pl.DataFrame, pins: dict[int, WindowPin], what: str
) -> None:
    """Stop unless each window's marker count (and published sum) is pinned."""
    stats = frame.group_by("year").agg(
        markers=pl.col("suppressed").sum(), published_sum=pl.col("value").sum()
    )
    got = {
        row["year"]: (int(row["markers"]), float(row["published_sum"]))
        for row in stats.iter_rows(named=True)
    }
    if set(got) != set(pins):
        _fail(f"{what}: years {sorted(got)}, pinned {sorted(pins)}")
    for year, pin in pins.items():
        markers, total = got[year]
        if markers != pin.markers or (
            pin.published_sum is not None and abs(total - pin.published_sum) > 1e-6
        ):
            _fail(
                f"{what} {year}: {markers} markers, published sum {total:,}; "
                f"pinned {pin.markers}, {pin.published_sum}"
            )


def check_same_suppression(left: pl.DataFrame, right: pl.DataFrame, what: str) -> None:
    """Stop unless two measures' marker cells are the same, cell for cell."""
    keys = ["year", "tract_geoid"]
    joined = left.select(*keys, a=pl.col("suppressed")).join(
        right.select(*keys, b=pl.col("suppressed")), on=keys, how="full", coalesce=True
    )
    bad = joined.filter(
        pl.col("a").is_null() | pl.col("b").is_null() | (pl.col("a") != pl.col("b"))
    )
    if bad.height:
        _fail(f"{what}: {bad.height} cell(s) differ, e.g. {bad.head(5).rows()}")


def suppressed_cells(frame: pl.DataFrame) -> pl.DataFrame:
    """The (``year``, ``tract_geoid``) cells a measure shows as its marker."""
    return frame.filter(pl.col("suppressed")).select("year", "tract_geoid")


# =============================================================================
# Complementary suppression (decision 8: Shane, 2026-10-29; extended 2026-10-30)
# =============================================================================

# The complementary tract's floor. The pick among the tracts at or above it
# is a hash (pick_hash), which says nothing about the tract's deaths, so a
# reader who knows the rule learns only that it holds at least this many.
# With 20 the county total minus the published tracts exceeds what the
# '0-4' tracts can hold by 16 or more, so none is narrowed below 0-4.
COMPLEMENTARY_DEATHS = 20
# A county-window with no published tract of 20+ deaths falls back to 9
# (5 + 4: a reader who knows only that the extra NULL holds 5 or more still
# bounds each '0-4' tract no tighter than 0-4). Such windows are listed on
# the manifest (stats ``fallback_county_windows``).
MIN_COMPLEMENTARY_DEATHS = 9
# The county topics whose window totals the residual check reads (cause and
# demographic 'all', county rows; OASIS's own county figures).
COUNTY_DEATHS_GOLD = Path("data/gold/health/deaths_by_cause_nchs_rankable")
COUNTY_YPLL_GOLD = Path("data/gold/health/premature_death_ypll_nchs_rankable")

SECONDARY_REASON = (
    "complementary suppression (decision 8, Shane 2026-10-29, extended "
    "2026-10-30): in every county and window with a tract whose deaths are "
    "'0-4', the county's total in the county OASIS topics minus the published "
    "tracts would give or narrow the hidden tracts' deaths and YPLL, so one "
    "more of the county's tracts is NULL too, in both tract topics: among the "
    f"published tracts with at least {COMPLEMENTARY_DEATHS} deaths (else "
    f"{MIN_COMPLEMENTARY_DEATHS}), the one with the smallest SHA-256 of "
    "'<window end year>:<GEOID>'"
)


def pick_hash(year: int, tract_geoid: str) -> str:
    """The public, value-independent key of the complementary pick: the
    SHA-256 hex digest of ``"<window end year>:<GEOID>"``. The smallest key
    among the eligible tracts wins; it never depends on any tract's deaths,
    so knowing the rule bounds the hidden tract only by the floor."""
    return hashlib.sha256(f"{year}:{tract_geoid}".encode()).hexdigest()


def secondary_suppression(
    deaths: pl.DataFrame, ypll: pl.DataFrame, tracts_dim: Path = TRACTS_DIM
) -> tuple[pl.DataFrame, dict]:
    """The cells decision 8 (complementary suppression) NULLs beside OASIS's
    ``0-4`` deaths cells, the same in both tract topics.

    ``deaths`` and ``ypll`` are :func:`read_measure` frames (every window).
    OASIS's county deaths and YPLL (the county OASIS topics, summed over a
    window) equal the sum of the county's tracts as OASIS publishes them
    (:func:`check_county_residuals` proves it), so in a county-window with
    any tract whose deaths are ``0-4`` (a primary cell, where deaths and
    YPLL are NULL) the county total minus the published tracts gives the
    hidden tracts' total. With one primary cell that is the cell itself;
    with several it can still pin them (two cells capped at 4 with 8 left
    over) or leave one death's YPLL, its age. So every such county-window
    gets one complementary cell: among the published tracts with at least
    :data:`COMPLEMENTARY_DEATHS` deaths, the one with the smallest
    :func:`pick_hash`; with none, the same among tracts with at least
    :data:`MIN_COMPLEMENTARY_DEATHS` (a fallback, listed in the stats). The
    hash never looks at deaths, so a reader who knows the rule learns only
    the floor; the hidden total is then at least 9 (20 off the fallback)
    more than the primary cells', and each primary cell stays 0-4.

    A county's tract is its GEOID's first five digits; the tracts dimension
    gives each county's tract count. Stops the run if a candidate's YPLL is
    the marker (YPLL ``0-4`` lies only in ``0-4`` deaths tracts), if a
    ``0-4`` tract is its county's only tract, or if a county-window with a
    ``0-4`` tract has no published tract of 9 or more deaths (none of
    either, 2001-2025): nothing this rule picks could protect it.

    Returns the secondary cells (``year``, ``tract_geoid``, ``county_fips``,
    ``deaths``, ``ypll``) and counts for the manifest and prose.
    """
    keys = ["year", "tract_geoid"]
    cells = (
        deaths.select(*keys, pl.col("value").alias("deaths"), "suppressed")
        .join(ypll.select(*keys, pl.col("value").alias("ypll")), on=keys, how="inner")
        .with_columns(pl.col("tract_geoid").str.slice(0, 5).alias("county_fips"))
    )
    if cells.height != deaths.height:
        _fail("secondary_suppression: deaths and YPLL tracts differ")
    dim = pl.read_parquet(tracts_dim, columns=["tract_geoid", "county_fips"])
    if dim.filter(
        pl.col("tract_geoid").str.slice(0, 5) != pl.col("county_fips")
    ).height:
        _fail(f"{tracts_dim}: a GEOID's first five digits are not its county")
    per_county = dim.group_by("county_fips").len().rename({"len": "tracts"})
    windows = (
        cells.group_by("year", "county_fips")
        .agg(primary=pl.col("suppressed").sum())
        .join(per_county, on="county_fips", how="left")
    )
    hidden = windows.filter(pl.col("primary") >= 1)
    alone = hidden.filter(pl.col("tracts") == 1)
    if alone.height:
        _fail(f"a '0-4' tract is its county's only tract: {alone.rows()}")
    candidates = cells.join(
        hidden.select("year", "county_fips"), on=["year", "county_fips"], how="inner"
    ).filter(~pl.col("suppressed") & (pl.col("deaths") >= MIN_COMPLEMENTARY_DEATHS))
    if candidates["ypll"].null_count():
        _fail("secondary_suppression: a candidate tract's YPLL is '0-4'")
    uncovered = hidden.join(
        candidates.select("year", "county_fips").unique(),
        on=["year", "county_fips"],
        how="anti",
    )
    if uncovered.height:
        _fail(
            "county-windows with a '0-4' tract but no published tract of "
            f"{MIN_COMPLEMENTARY_DEATHS}+ deaths (protect them another way): "
            f"{uncovered.sort('year', 'county_fips').rows()}"
        )
    # The floor per window: 20, or 9 where no published tract has 20+.
    floors = candidates.group_by("year", "county_fips").agg(
        floor=pl.when((pl.col("deaths") >= COMPLEMENTARY_DEATHS).any())
        .then(pl.lit(COMPLEMENTARY_DEATHS))
        .otherwise(pl.lit(MIN_COMPLEMENTARY_DEATHS))
    )
    eligible = candidates.join(floors, on=["year", "county_fips"]).filter(
        pl.col("deaths") >= pl.col("floor")
    )
    eligible = eligible.with_columns(
        pl.struct("year", "tract_geoid")
        .map_elements(
            lambda r: pick_hash(r["year"], r["tract_geoid"]), return_dtype=pl.Utf8
        )
        .alias("_hash")
    )
    if eligible["_hash"].n_unique() != eligible.height:
        _fail("secondary_suppression: two candidates share a pick hash")
    secondary = (
        eligible.sort("_hash")
        .group_by("year", "county_fips", maintain_order=True)
        .first()
        .select(*keys, "county_fips", "deaths", "ypll")
        .sort(keys)
    )
    if secondary.height != hidden.height:
        _fail(
            f"secondary_suppression: {secondary.height} cells, {hidden.height} windows"
        )
    fallback = floors.filter(pl.col("floor") == MIN_COMPLEMENTARY_DEATHS).sort(
        "year", "county_fips"
    )
    stats = {
        "county_windows_with_0_4_tract": hidden.height,
        "by_window": {
            str(y): n for y, n in hidden.group_by("year").len().sort("year").iter_rows()
        },
        "county_windows_one_0_4_tract": hidden.filter(pl.col("primary") == 1).height,
        "county_windows_two_or_more_0_4_tracts": hidden.filter(
            pl.col("primary") >= 2
        ).height,
        "pick": (
            f"smallest pick_hash among published tracts with "
            f"{COMPLEMENTARY_DEATHS}+ deaths, else {MIN_COMPLEMENTARY_DEATHS}+"
        ),
        "fallback_county_windows": [
            [int(y), c] for y, c in fallback.select("year", "county_fips").iter_rows()
        ],
        "county_windows_without_a_9_plus_tract": uncovered.height,
        "lone_0_4_tract_alone_in_its_county": alone.height,
        "secondary_deaths_range": [
            int(secondary["deaths"].min()),
            int(secondary["deaths"].max()),
        ],
    }
    return secondary, stats


def county_window_totals(
    deaths_gold: Path = COUNTY_DEATHS_GOLD, ypll_gold: Path = COUNTY_YPLL_GOLD
) -> pl.DataFrame:
    """OASIS's county deaths and YPLL 75 (all causes, everyone) summed over
    each window, from the county topics' gold (county rows, cause and
    demographic ``all``): ``year`` (the window's end year), ``county_fips``,
    ``county_deaths``, ``county_ypll``. Stops unless each county has all
    five years of every window and no NULL (OASIS never suppresses a county
    death count); :func:`check_county_residuals` stops on a county the
    tracts have and the totals lack."""
    frames = []
    for path, col, out in (
        (deaths_gold, "num_deaths", "county_deaths"),
        (ypll_gold, "num_ypll_75", "county_ypll"),
    ):
        files = sorted(path.glob("year=*/counties.parquet"))
        if not files:
            _fail(f"{path}: no county gold (build the county topic first)")
        frame = (
            pl.scan_parquet(files, hive_partitioning=True)
            .filter((pl.col("cause") == "all") & (pl.col("demographic") == "all"))
            .select(pl.col("year").cast(pl.Int32), "county_fips", pl.col(col))
            .collect()
        )
        frames.append((frame, col, out))
    totals = None
    for frame, col, out in frames:
        rows = []
        for w in WINDOWS:
            part = frame.filter(pl.col("year").is_between(w.start, w.end))
            per = part.group_by("county_fips").agg(
                years=pl.col("year").n_unique(),
                nulls=pl.col(col).null_count(),
                total=pl.col(col).sum(),
            )
            bad = per.filter((pl.col("years") != 5) | (pl.col("nulls") > 0))
            if bad.height:
                _fail(f"{col} {w.label}: incomplete counties {bad.head(5).rows()}")
            rows.append(
                per.select(
                    pl.lit(w.year, dtype=pl.Int32).alias("year"),
                    "county_fips",
                    pl.col("total").cast(pl.Float64).alias(out),
                )
            )
        stacked = pl.concat(rows)
        totals = (
            stacked
            if totals is None
            else totals.join(
                stacked, on=["year", "county_fips"], how="full", coalesce=True
            )
        )
    return totals.sort("year", "county_fips")


def check_county_residuals(
    deaths: pl.DataFrame,
    ypll: pl.DataFrame,
    secondary: pl.DataFrame,
    totals: pl.DataFrame,
) -> dict:
    """Prove decision 8 against the county topics' window totals.

    ``deaths`` and ``ypll`` are :func:`read_measure` frames; ``secondary`` is
    :func:`secondary_suppression`'s; ``totals`` is
    :func:`county_window_totals`'. The hidden cells are the ``0-4`` deaths
    tracts and the complementary ones (NULL in both tract topics); the
    residual is the county total minus the tracts published in gold. Stops
    unless, in every county-window:

    - with no hidden tract, both residuals are 0 (the premise: OASIS's
      county figures are its tract sums);
    - with a hidden tract, at least two tracts are hidden, exactly one of
      them complementary with 9 or more deaths; the deaths residual is at
      least 9 (so no sub-5 total and no single hidden tract can be read
      off), and less the complementary tract's deaths and YPLL it lies in
      what the ``0-4`` tracts can hold (0-4 deaths and at most 74.5 years
      each).
    """
    keys = ["year", "tract_geoid"]
    cells = (
        deaths.select(*keys, pl.col("value").alias("d"), pl.col("suppressed"))
        .join(ypll.select(*keys, pl.col("value").alias("y")), on=keys)
        .join(secondary.select(*keys, pl.lit(True).alias("comp")), on=keys, how="left")
        .with_columns(
            comp=pl.col("comp").fill_null(False),
            county_fips=pl.col("tract_geoid").str.slice(0, 5),
        )
        .with_columns(hidden=pl.col("suppressed") | pl.col("comp"))
    )
    shown = ~pl.col("hidden")
    per = cells.group_by("year", "county_fips").agg(
        pub_deaths=pl.col("d").filter(shown).sum(),
        pub_ypll=pl.col("y").filter(shown).sum(),
        primary=pl.col("suppressed").sum(),
        comp=pl.col("comp").sum(),
        comp_deaths=pl.col("d").filter(pl.col("comp")).sum(),
        comp_ypll=pl.col("y").filter(pl.col("comp")).sum(),
    )
    joined = per.join(totals, on=["year", "county_fips"], how="full", coalesce=True)
    if joined.filter(
        pl.col("pub_deaths").is_null() | pl.col("county_deaths").is_null()
    ).height:
        _fail("check_county_residuals: tract and county windows differ")
    r = joined.with_columns(
        rd=pl.col("county_deaths") - pl.col("pub_deaths"),
        ry=pl.col("county_ypll") - pl.col("pub_ypll"),
    ).with_columns(
        rd_primary=pl.col("rd") - pl.col("comp_deaths"),
        ry_primary=pl.col("ry") - pl.col("comp_ypll"),
    )
    eps = 1e-6
    open_ = r.filter(pl.col("primary") == 0)
    bad_open = open_.filter(
        (pl.col("comp") != 0) | (pl.col("rd").abs() > eps) | (pl.col("ry").abs() > eps)
    )
    if bad_open.height:
        _fail(
            "county total != published tracts where no tract is hidden: "
            f"{bad_open.select('year', 'county_fips', 'rd', 'ry').head(5).rows()}"
        )
    shut = r.filter(pl.col("primary") > 0)
    bad = shut.filter(
        (pl.col("comp") != 1)
        | (pl.col("comp_deaths") < MIN_COMPLEMENTARY_DEATHS)
        | (pl.col("rd") < MIN_COMPLEMENTARY_DEATHS)
        | (pl.col("rd_primary") < -eps)
        | (pl.col("rd_primary") > 4 * pl.col("primary") + eps)
        | (pl.col("ry_primary") < -eps)
        | (pl.col("ry_primary") > 4 * 74.5 * pl.col("primary") + eps)
    )
    if bad.height:
        cols = ["year", "county_fips", "primary", "comp", "rd", "rd_primary"]
        _fail(
            "complementary suppression does not hold against the county "
            "totals (year, county, 0-4 tracts, complementary, residual, "
            f"residual less the complementary): {bad.select(cols).head(5).rows()}"
        )
    return {
        "county_windows_checked": r.height,
        "county_windows_no_hidden_tract_residual_0": open_.height,
        "county_windows_with_hidden_tracts": shut.height,
        "min_hidden_deaths_residual": int(shut["rd"].min()),
        "min_hidden_ypll_residual": float(shut["ry"].min()),
    }


def apply_secondary(
    gold: pl.DataFrame,
    secondary: pl.DataFrame,
    columns: list[str],
    manifest: TransformManifest,
) -> pl.DataFrame:
    """NULL ``columns`` on the :func:`secondary_suppression` cells (rows
    kept), one masked-value event per column and window."""
    keys = ["year", "tract_geoid"]
    flag = "_secondary"
    marked = gold.join(
        secondary.select(*keys, pl.lit(True).alias(flag)), on=keys, how="left"
    )
    hit = pl.col(flag).fill_null(False)
    if marked.filter(hit).height != secondary.height:
        _fail("apply_secondary: a secondary cell is not a gold row")
    for col in columns:
        per_year = marked.filter(hit & pl.col(col).is_not_null()).group_by("year").len()
        for year, n in per_year.sort("year").iter_rows():
            manifest.record_masked(col, n, SECONDARY_REASON, years=[int(year)])
    out = marked.with_columns(
        [pl.when(hit).then(None).otherwise(pl.col(c)).alias(c) for c in columns]
    ).drop(flag)
    return out.select(gold.columns)


def secondary_null_meaning(n: int) -> str:
    """The ``null_meaning`` clause for the secondary cells (``n`` of them).

    Served prose: it says the extra NULL holds 5 or more deaths and never how
    it is picked (the pick rule beside the published tracts would bound it).
    """
    return (
        f"Also NULL in {n} tracts with 5 or more deaths (our complementary "
        "suppression): in every county and window with a '0-4' tract, one more "
        "of the county's tracts is withheld, so that the county's total in "
        "the county OASIS topics minus the published tracts is never the "
        "'0-4' tracts' own total."
    )


def secondary_sentence(stats: dict) -> str:
    """Decision 8 for ``limitations`` (after Data Talk's cut)."""
    return (
        "OASIS's county deaths and YPLL (the county OASIS topics, summed over "
        "a window) equal the sum of the county's tracts, so in each of the "
        f"{stats['county_windows_with_0_4_tract']} county-windows with a "
        "'0-4' tract one more tract, with 5 or more deaths, is NULL too (our "
        "complementary suppression, the same tract in both tract topics): a "
        "NULL can hold 5 or more deaths, and a county total minus the "
        "published tracts is never the '0-4' tracts' own total."
    )


def lone_null_check(column: str) -> dict:
    """Quality check keeping decision 8 enforced: no county and window with
    exactly one NULL ``column`` among two or more tracts."""
    return {
        "name": "no_lone_null_tract_in_a_county",
        "description": (
            f"No county and window has exactly one NULL {column} among two or "
            "more tracts (complementary suppression: the county total minus "
            "the published tracts would give it). The run also checks every "
            "county-window against the county topics' totals."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, SUBSTR(tract_geoid, 1, 5) AS c, "
            f"COUNT(*) AS n, COUNT(*) - COUNT({column}) AS nulls FROM {{object}} "
            "GROUP BY year, c) WHERE nulls = 1 AND n > 1"
        ),
        "mustBe": 0,
    }


# =============================================================================
# Prose shared by the tract topics
# =============================================================================


def source_text(measures: str) -> str:
    """The contract ``source``; ``measures`` names what the topic reads."""
    return (
        "Georgia Department of Public Health, Office of Health Indicators for "
        "Planning (OHIP): OASIS (Online Analytical Statistical Information "
        f"System) Mapping Tool, mortality map, {measures} by census tract of "
        "residence, 5-Year Aggregates, Save Data export (all causes, races, "
        f"ethnicities, sexes and ages), retrieved {RETRIEVED}. Definitions: "
        f"{DEFINITIONS_URL}"
    )


def _windows_text() -> str:
    return ", ".join(f"{w.year} = {w.label}" for w in WINDOWS)


def year_description() -> str:
    """The ``year`` column description.

    The machine-readable window is the contract ``year_window``
    (:data:`YEAR_WINDOW`), which ``src/mcp/planning`` reads before any
    wording; this sentence is for people.
    """
    return (
        "End year of the 5-year window the row covers: "
        f"{_windows_text()}. Consecutive windows share no calendar year. "
        "See year_meaning."
    )


def year_meaning() -> str:
    """The contract ``year_meaning`` sentence."""
    return (
        "year is the last calendar year of a fixed 5-year window "
        f"({_windows_text()}): each row covers all five years together, "
        "never the single year named. The windows are OASIS's own, back to "
        "back, sharing no year."
    )


def key_column_declarations(example_tract: str) -> list[dict]:
    """``year``, ``county_fips`` and ``tract_geoid`` column declarations."""
    first, last = WINDOWS[0], WINDOWS[-1]
    return [
        {
            "name": "year",
            "type": "int32",
            "nullable": False,
            "example": last.year,
            "description": year_description(),
        },
        {
            "name": "county_fips",
            "type": "string",
            "description": (
                "Always NULL: tract rows only. The tracts dimension gives each "
                "tract's county (also the first five digits of its GEOID)."
            ),
        },
        {
            "name": "tract_geoid",
            "type": "string",
            "example": example_tract,
            "description": (
                "11-digit 2020 census tract GEOID of the residence of the "
                "people who died (FK to the tracts dimension): all "
                f"{TRACT_COUNT:,} Georgia tracts in every window, "
                f"{first.label} included."
            ),
        },
    ]


COUNT_NULL_MEANING = (
    "OASIS shows '0-4': fewer than 5 in this tract and window, possibly "
    "none. It withholds the exact number for confidentiality; it is never "
    "filled in."
)

WINDOW_SENTENCE = (
    f"Each row covers a fixed 5-year window ({WINDOWS[0].label} to "
    f"{WINDOWS[-1].label}; year is its end year), summed over the five "
    "years, not one year."
)
TRACT_ROWS_SENTENCE = "Tract rows only: no county or Georgia rows."
CONFIDENTIALITY_SENTENCE = (
    "OASIS shows tract counts under 5 as '0-4' and offers only separate "
    "5-year windows, both for confidentiality."
)
NOT_SUMMABLE_SENTENCE = (
    "Tracts never add up to a county or Georgia total: the '0-4' cells are "
    "left out, and the platform builds no total that would reveal them."
)
GEOGRAPHY_SENTENCE = (
    "Every window is on 2020 census tracts: OASIS's Mapping Tool has used 2020 "
    f"tract boundaries since {TRACTS_SINCE}, for its earlier windows too. OASIS "
    "does not say how it placed earlier deaths on 2020 tracts; every count is "
    "a whole number, so each death sits in one tract and none is split "
    "between tracts (our reading)."
)
RESIDENCE_SENTENCE = (
    "Deaths are placed by the tract of residence as OASIS geocodes it, not "
    "where the death happened."
)
NEWEST_WINDOW_SENTENCE = (
    f"{WINDOWS[-1].end}, the newest year of the {WINDOWS[-1].label} window, "
    f"was added to OASIS on {NEWEST_YEAR_ADDED}; OASIS adds a year once its "
    "data are closed out and marks no year provisional."
)
NO_TRACT_RATES_SENTENCE = (
    "OASIS publishes no tract rates (no tract population either), so a raw "
    "count is not comparable across tracts of different sizes."
)
COUNTY_TOPICS_SENTENCE = (
    "Not comparable head to head with the county OASIS topics, which are single "
    "years with rates: use health/oasis/deaths_by_cause_nchs_rankable for "
    "county and state death rates."
)


def shared_quality_checks() -> list[dict]:
    """Quality SQL every tract topic of these exports carries."""
    years = ", ".join(str(y) for y in YEARS)
    return [
        {
            "name": "tract_rows_only",
            "description": (
                "Every row is a tract row: tract_geoid set, county_fips NULL "
                "(no county or Georgia rows are built from tracts)."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} "
                "WHERE tract_geoid IS NULL OR county_fips IS NOT NULL"
            ),
            "mustBe": 0,
        },
        {
            "name": "every_tract_in_every_window",
            "description": (
                f"Each of the {len(YEARS)} window end years ({years}) has one "
                f"row per 2020 tract ({TRACT_COUNT:,}), and no other year "
                "appears."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT (SELECT COUNT(*) FROM (SELECT year FROM {object} "
                f"GROUP BY year HAVING COUNT(*) <> {TRACT_COUNT} "
                f"OR COUNT(DISTINCT tract_geoid) <> {TRACT_COUNT})) "
                "+ (SELECT COUNT(*) FROM {object} "
                f"WHERE year NOT IN ({years})) "
                f"+ ABS({len(YEARS)} - (SELECT COUNT(DISTINCT year) FROM {{object}}))"
            ),
            "mustBe": 0,
        },
    ]

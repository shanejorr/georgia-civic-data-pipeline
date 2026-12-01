"""Shared reader and declarations for the CMS Medicare Monthly Enrollment topics (C3).

CMS's Medicare Monthly Enrollment dataset (data.cms.gov
``d7fabe1e-d19b-4333-9eff-e80e0643f2fd``, the "latest" pointer) lands once,
in the shared bronze directory
``data/bronze/health/cms/medicare_monthly_enrollment/`` (Georgia API pages
``enrollment_county_p001.json`` ... and ``enrollment_state_p001.json``, plus
``dataset_meta.json`` naming the release), and feeds the C3 gold topics
(``docs/health-data-sources.md`` C3; the shared ``bronze-data-structure.md``
proposes the split):

- ``health/cms/medicare_enrollment``: beneficiaries by delivery system,
  Original Medicare vs Medicare Advantage and other health plans, and the
  Medicare Advantage share;
- ``health/cms/medicare_dual_eligibles``: Medicare-Medicaid dual
  eligibility.

This module holds what they share, so they read and describe the source the
same way. Keep its interface stable; extend it only additively (new
functions or constants, or new keyword arguments with defaults).

Source shape: every value is a JSON string. One row per ``YEAR`` x ``MONTH``
x geography; ``MONTH`` is a month name ("January" ... "December") or "Year",
CMS's annual figure. ``BENE_GEO_LVL`` is "State" (``BENE_FIPS_CD`` "13",
``BENE_COUNTY_DESC`` "Total") or "County" (5-digit FIPS; the 159 counties plus
``13999`` "Unknown", whose every count is suppressed). Counts are whole
numbers or ``*`` (suppressed: 1-10 beneficiaries, or counter-suppressed so a
suppressed cell can't be recovered; methodology PDF). Each monthly release
restates the full history from January 2013.

Month handling (settled 2026-10-28 by the ``medicare_enrollment``
transform): a ``month`` grain categorical, ``"01"``-``"12"`` for CMS's
monthly counts (beneficiaries enrolled in that month) and ``"all"`` for CMS's
annual "Year" row. The annual row is **person-years**: each beneficiary's
months enrolled in the year, summed and divided by 12, i.e. average monthly
enrollment. It is never December and never a sum of months. The release year
(2026 in the July 2026 release) is partial: months ``"01"``-``"07"`` and no
``"all"`` row, and nothing here fabricates one. The counts are stocks (the
same people are counted every month), so ``month`` is ``non_additive``
(:func:`month_non_additive`). ``month`` sits after the health domain's
geography prefix (``year``, ``county_fips``, ``tract_geoid``), as a
categorical.

Geography: state rows (``county_fips`` and ``tract_geoid`` NULL) and county
rows (``tract_geoid`` NULL). The Unknown county ``13999`` is not a county: it
is dropped and recorded as filtered (it is fully suppressed; the run stops if
it ever carries a number).

Interface:

- Constants: :data:`BRONZE_DIR`, :data:`SOURCE_URL`, :data:`SOURCE_NAME`,
  :data:`DATASET_ID`, :data:`FIRST_SOURCE_YEAR`, :data:`FIRST_HEALTH_YEAR`,
  :data:`NUM_GEORGIA_COUNTIES`, :data:`STATE_FIPS`,
  :data:`UNKNOWN_COUNTY_FIPS`, :data:`SUPPRESSED`, :data:`MONTH_ALL`,
  :data:`MONTH_TOKENS`, :data:`MONTH_VALUES`, :data:`MONTH_MAP`,
  :data:`ID_COLUMNS`, :data:`ERA`, :data:`NUM_BENEFICIARIES` (gold name of
  ``TOT_BENES``), :data:`KEY_COLUMNS`, :data:`KEY_TYPES`,
  :data:`NATURAL_KEYS`, :data:`DEDUP_KEYS`.
- :class:`Release` + :func:`read_release` (``dataset_meta.json``: the
  release file name, its month and year, the 60 headers).
- :func:`read_enrollment` ``(manifest) -> DataFrame``: every page, all-Utf8,
  with the header, key-uniqueness, level and state checks; records each
  page, its read loss and the bronze rows per year (both levels).
- :func:`add_keys` ``(df, manifest) -> (DataFrame, Coverage)``: ``year``,
  ``month`` (recorded categorical), ``county_fips``, ``tract_geoid``,
  ``detail_level``; drops and records the Unknown county; checks county
  names against the counties dimension and the month/year shape.
- :class:`Coverage`: first/last year, the partial year and its months, the
  release label.
- :func:`select_counts` ``(df, renames, manifest) -> DataFrame``: the keys
  plus the topic's counts, typed (``*`` -> NULL; any other non-digit stops
  the run); notes the suppressed cells per column and level.
- :func:`check_identity` ``(df, total, parts, tolerance, manifest, name)``:
  ``total`` = sum of ``parts`` within ``tolerance`` where all are published
  (stops otherwise); notes the difference distribution.
- :func:`check_annual_is_month_average` ``(df, columns, manifest)``: the
  'all' row is the mean of the year's 12 months within
  :data:`ANNUAL_AVERAGE_TOLERANCE` (stops otherwise); confirms the
  person-year reading on every run.
- :func:`note_state_vs_counties` ``(df, column, manifest)``: state minus the
  sum of counties per year x month, noted for the review and the prose.
- Contract pieces: :func:`key_column_declarations`,
  :func:`beneficiaries_column`, :func:`month_non_additive`,
  :func:`shared_quality_checks`, :func:`annual_average_quality_check`
  ``(column)``, and the prose :func:`person_year_sentence`,
  :func:`partial_year_sentence`, :func:`release_sentence`,
  :data:`SUPPRESSION_SENTENCE`, :data:`UNKNOWN_COUNTY_SENTENCE`,
  :func:`month_usage_sentence`, :func:`source_citation`.
- Prose added 2026-10-28 from the data reviews, which both topics'
  ``limitations`` now use in place of :func:`person_year_sentence` and
  :func:`partial_year_sentence`: :func:`annual_row_lead` (short, for the
  opening Data Talk keeps), :func:`person_year_detail_sentence` (later), and
  :func:`county_reassignment_sentence` with
  :func:`january_reassignment_example` (the December-to-January county step,
  read from the data; stops the run if the example goes stale).
"""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

import polars as pl

from src.etl.health.cms.download import ME_ID, ME_PAGE, META_FILE
from src.utils.transformers import TransformManifest

logger = logging.getLogger(__name__)

# =============================================================================
# Constants
# =============================================================================

BRONZE_DIR = Path("data/bronze/health/cms/medicare_monthly_enrollment")
COUNTIES_DIM = Path("data/gold/_dimensions/counties.parquet")
SOURCE_URL = ME_PAGE
DATASET_ID = ME_ID
SOURCE_NAME = (
    "Centers for Medicare & Medicaid Services (CMS), Medicare Monthly Enrollment"
)

FIRST_HEALTH_YEAR = 2000  # domain floor (src/etl/health/CLAUDE.md, Year semantics)
FIRST_SOURCE_YEAR = 2013  # CMS's series starts January 2013
NUM_GEORGIA_COUNTIES = 159
STATE_FIPS = "13"
UNKNOWN_COUNTY_FIPS = "13999"
SUPPRESSED = "*"
ERA = "era_1"  # one schema, January 2013 - the release month

ANNUAL_LABEL = "Year"
MONTH_ALL = "all"
MONTH_NAMES = [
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
MONTH_TOKENS = [f"{i:02d}" for i in range(1, 13)]
MONTH_VALUES = [MONTH_ALL, *MONTH_TOKENS]
# CMS month label -> gold month token. "Year" is CMS's annual person-year row.
MONTH_MAP: dict[str, str] = {
    **dict(zip(MONTH_NAMES, MONTH_TOKENS, strict=True)),
    ANNUAL_LABEL: MONTH_ALL,
}

ID_COLUMNS = [
    "YEAR",
    "MONTH",
    "BENE_GEO_LVL",
    "BENE_STATE_ABRVTN",
    "BENE_STATE_DESC",
    "BENE_COUNTY_DESC",
    "BENE_FIPS_CD",
]
# BENE_GEO_LVL -> detail level (HEALTH_DETAIL_LEVEL_FILES keys), with the
# page-file prefix each level is saved under.
GEO_LEVELS = {"State": "state", "County": "county"}
PAGE_GLOBS = {
    "state": "enrollment_state_p*.json",
    "county": "enrollment_county_p*.json",
}

TOTAL_SOURCE = "TOT_BENES"
NUM_BENEFICIARIES = "num_beneficiaries"

KEY_COLUMNS = ["year", "county_fips", "tract_geoid", "month"]
KEY_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "tract_geoid": pl.Utf8,
    "month": pl.Utf8,
}
NATURAL_KEYS = list(KEY_COLUMNS)
DEDUP_KEYS = {
    "state": ["year", "month"],
    "county": ["year", "county_fips", "month"],
}

_COUNT_PATTERN = r"^\d+$"
_RELEASE_PATTERN = re.compile(
    r"Medicare Monthly Enrollment Data_(" + "|".join(MONTH_NAMES) + r") (\d{4})\.csv$"
)


# =============================================================================
# Release metadata
# =============================================================================


@dataclass(frozen=True)
class Release:
    """The CMS release the bronze pages came from (``dataset_meta.json``)."""

    file_name: str
    month: int
    year: int
    headers: list[str] = field(hash=False)
    csv_modified: str
    csv_sha1: str

    @property
    def label(self) -> str:
        """``"July 2026"``."""
        return f"{MONTH_NAMES[self.month - 1]} {self.year}"


def read_release(bronze_dir: Path = BRONZE_DIR) -> Release:
    """Parse ``dataset_meta.json``: the release name, month and the headers."""
    meta = json.loads((bronze_dir / META_FILE).read_text())["meta"]
    name = meta["data_file_name"]
    match = _RELEASE_PATTERN.fullmatch(name)
    if match is None:
        raise ValueError(f"{META_FILE}: unrecognized release file name {name!r}")
    file_meta = meta["data_file_meta_data"]
    modified = datetime.fromtimestamp(int(file_meta["csvFileModifiedTime"]), tz=UTC)
    return Release(
        file_name=name,
        month=MONTH_NAMES.index(match.group(1)) + 1,
        year=int(match.group(2)),
        headers=list(meta["headers"]),
        csv_modified=modified.strftime("%Y-%m-%d"),
        csv_sha1=file_meta["csvFileSHA1"],
    )


# =============================================================================
# Reading
# =============================================================================


def _page_paths(level: str, bronze_dir: Path) -> list[Path]:
    """The level's pages, numbered p001, p002, ... with no gap."""
    paths = sorted(bronze_dir.glob(PAGE_GLOBS[level]))
    if not paths:
        raise FileNotFoundError(f"{bronze_dir}: no {PAGE_GLOBS[level]} pages")
    expected = [p.name for p in paths]
    numbered = [
        PAGE_GLOBS[level].replace("*", f"{i:03d}") for i in range(1, len(paths) + 1)
    ]
    if expected != numbered:
        raise ValueError(f"{level} pages are not p001..p{len(paths):03d}: {expected}")
    return paths


def _read_page(path: Path, headers: list[str]) -> tuple[pl.DataFrame, int]:
    """One API page -> all-Utf8 DataFrame; returns it with the raw row count."""
    raw = json.loads(path.read_text())
    if not isinstance(raw, list):
        raise ValueError(f"{path.name}: expected a JSON array of rows")
    for i, row in enumerate(raw):
        if list(row) != headers:
            raise ValueError(
                f"{path.name} row {i}: keys differ from dataset_meta.json headers "
                f"(missing {sorted(set(headers) - set(row))}, "
                f"unexpected {sorted(set(row) - set(headers))})"
            )
        bad = [k for k, v in row.items() if not isinstance(v, str)]
        if bad:
            raise ValueError(f"{path.name} row {i}: non-string values in {bad}")
    df = pl.DataFrame(raw, schema={h: pl.Utf8 for h in headers}, orient="row")
    return df, len(raw)


def read_enrollment(
    manifest: TransformManifest, bronze_dir: Path = BRONZE_DIR
) -> pl.DataFrame:
    """Read every state and county page into one all-Utf8 DataFrame.

    Checks each page's keys against ``dataset_meta.json``'s headers, that
    every row's ``BENE_GEO_LVL`` matches its page's level and its state is
    Georgia, and that (YEAR, MONTH, BENE_FIPS_CD) is unique. Records each page
    (file-level records use the page's newest year, the pages span years),
    its read loss (JSON rows vs parsed rows) and the bronze rows per year,
    both levels together. Adds ``_level`` ("state" / "county").
    """
    release = read_release(bronze_dir)
    if release.headers[: len(ID_COLUMNS)] != ID_COLUMNS:
        raise ValueError(
            f"{META_FILE}: identifier columns changed: {release.headers[:7]}"
        )
    frames = []
    for level in GEO_LEVELS.values():
        for path in _page_paths(level, bronze_dir):
            df, raw_rows = _read_page(path, release.headers)
            newest = int(df["YEAR"].cast(pl.Int32, strict=True).max())
            manifest.record_read_loss(newest, path.name, raw_rows, df.height)
            manifest.record_file(path, newest, ERA, df.height, release.headers)
            frames.append(df.with_columns(pl.lit(level).alias("_level")))
    df = pl.concat(frames)

    level_labels = {v: k for k, v in GEO_LEVELS.items()}
    wrong_level = df.filter(
        pl.col("BENE_GEO_LVL") != pl.col("_level").replace_strict(level_labels)
    )
    if wrong_level.height:
        raise ValueError(f"{wrong_level.height} rows sit on another level's page")
    not_georgia = df.filter(
        (pl.col("BENE_STATE_ABRVTN") != "GA") | (pl.col("BENE_STATE_DESC") != "Georgia")
    )
    if not_georgia.height:
        raise ValueError(f"{not_georgia.height} rows are not Georgia's")
    dupes = df.group_by("YEAR", "MONTH", "BENE_FIPS_CD").len().filter(pl.col("len") > 1)
    if dupes.height:
        raise ValueError(f"(YEAR, MONTH, BENE_FIPS_CD) repeats: {dupes.head(5)}")

    by_year = df.group_by("YEAR").len().sort("YEAR")
    for year, n in by_year.iter_rows():
        manifest.record_bronze(int(year), int(n))
    manifest.add_note(
        "release",
        {
            "file_name": release.file_name,
            "label": release.label,
            "csv_modified_utc": release.csv_modified,
            "csv_sha1": release.csv_sha1,
            "dataset_id": DATASET_ID,
            "rows": {
                lvl: int(df.filter(pl.col("_level") == lvl).height)
                for lvl in GEO_LEVELS.values()
            },
        },
    )
    logger.info(f"Read {df.height:,} rows ({release.label} release) from {bronze_dir}")
    return df


# =============================================================================
# Keys
# =============================================================================


@dataclass(frozen=True)
class Coverage:
    """Years and months in gold, from the release."""

    first_year: int
    last_year: int
    release_label: str
    partial_year: int | None  # the release year when it has no annual row
    partial_months: list[str] = field(hash=False)  # tokens of the partial year

    @property
    def annual_years(self) -> list[int]:
        """Years with an annual ('all') row."""
        last = self.last_year if self.partial_year is None else self.last_year - 1
        return list(range(self.first_year, last + 1))

    @property
    def partial_month_span(self) -> str:
        """``"January-July"`` for the partial year ('' if none)."""
        if not self.partial_months:
            return ""
        first = MONTH_NAMES[int(self.partial_months[0]) - 1]
        last = MONTH_NAMES[int(self.partial_months[-1]) - 1]
        return first if first == last else f"{first}-{last}"


def _check_county_names(county: pl.DataFrame) -> None:
    """CMS's county names agree with the counties dimension (case-insensitive).

    CMS writes "Dekalb", "Mcintosh", "Mcduffie"; the dimension "DeKalb",
    "McIntosh", "McDuffie". A FIPS whose name differs otherwise, or a FIPS
    missing from the dimension, stops the run.
    """
    dim = pl.read_parquet(COUNTIES_DIM)
    names = county.select("county_fips", "BENE_COUNTY_DESC").unique()
    joined = names.join(dim, on="county_fips", how="left")
    missing = joined.filter(pl.col("county_name").is_null())
    mismatched = joined.filter(
        (pl.col("county_name") + " County").str.to_lowercase()
        != pl.col("BENE_COUNTY_DESC").str.to_lowercase()
    )
    if missing.height or mismatched.height:
        raise ValueError(
            f"County FIPS not in the counties dimension: {missing.to_dicts()}; "
            f"names disagreeing with it: {mismatched.to_dicts()}"
        )
    if names["county_fips"].n_unique() != names.height:
        raise ValueError("A county FIPS carries more than one CMS name")


def _check_month_shape(df: pl.DataFrame, release: Release) -> Coverage:
    """Every year before the release year has 12 months + 'all'; the release
    year has months 01..release month and no 'all' unless it is December's.
    Every year x month has the state row and all 159 counties."""
    per_cell = df.group_by("year", "month").agg(
        (pl.col("detail_level") == "state").sum().alias("states"),
        (pl.col("detail_level") == "county").sum().alias("counties"),
    )
    bad_cells = per_cell.filter(
        (pl.col("states") != 1) | (pl.col("counties") != NUM_GEORGIA_COUNTIES)
    )
    if bad_cells.height:
        raise ValueError(f"year x month cells missing places: {bad_cells.head(10)}")

    years = sorted(df["year"].unique().to_list())
    if years[0] != FIRST_SOURCE_YEAR or years[-1] != release.year:
        raise ValueError(
            f"years {years[0]}-{years[-1]} differ from "
            f"{FIRST_SOURCE_YEAR}-{release.year}"
        )
    if years != list(range(years[0], years[-1] + 1)):
        raise ValueError(f"missing years: {years}")
    months = per_cell.group_by("year").agg(pl.col("month").sort()).sort("year")
    by_year = {int(y): list(m) for y, m in months.iter_rows()}
    for year in years[:-1]:
        if sorted(by_year[year]) != sorted(MONTH_VALUES):
            raise ValueError(f"{year}: months {by_year[year]} are not 01-12 + all")
    release_months = MONTH_TOKENS[: release.month]
    last = sorted(by_year[release.year])
    has_annual = MONTH_ALL in last
    if [m for m in last if m != MONTH_ALL] != release_months:
        raise ValueError(f"{release.year}: months {last}, expected {release_months}")
    if has_annual and release.month != 12:
        raise ValueError(f"{release.year}: an annual row in a partial year")
    partial = None if has_annual else release.year
    return Coverage(
        first_year=years[0],
        last_year=years[-1],
        release_label=release.label,
        partial_year=partial,
        partial_months=release_months if partial is not None else [],
    )


def add_keys(
    df: pl.DataFrame, manifest: TransformManifest
) -> tuple[pl.DataFrame, Coverage]:
    """Add the gold keys and ``detail_level``; drop the Unknown county.

    ``year`` from ``YEAR`` (strict cast); ``month`` from ``MONTH`` via
    :data:`MONTH_MAP` (an unknown label stops the run; recorded as a
    categorical); ``county_fips`` = ``BENE_FIPS_CD`` on county rows and NULL
    on the state row (``"13"``, county "Total"); ``tract_geoid`` NULL. The
    Unknown county ``13999`` is dropped and recorded per year as filtered
    (``unknown_county_13999``); every one of its count cells must be ``*``.
    Returns the frame (source columns kept for :func:`select_counts`) and the
    :class:`Coverage`.
    """
    release = read_release()
    count_cols = [c for c in release.headers if c not in ID_COLUMNS]

    state = df.filter(pl.col("_level") == "state")
    bad_state = state.filter(
        (pl.col("BENE_FIPS_CD") != STATE_FIPS) | (pl.col("BENE_COUNTY_DESC") != "Total")
    )
    if bad_state.height:
        raise ValueError(f"state rows not FIPS 13 / 'Total': {bad_state.height}")
    county = df.filter(pl.col("_level") == "county")
    bad_fips = county.filter(~pl.col("BENE_FIPS_CD").str.contains(r"^13\d{3}$"))
    if bad_fips.height:
        raise ValueError(f"county FIPS not 13xxx: {bad_fips['BENE_FIPS_CD'].unique()}")

    # The Unknown county is not a county (no FK target) and CMS suppresses all
    # of it; drop it, but only while it really carries no number.
    unknown = county.filter(pl.col("BENE_FIPS_CD") == UNKNOWN_COUNTY_FIPS)
    published = unknown.select(
        pl.sum_horizontal([(pl.col(c) != SUPPRESSED) for c in count_cols]).sum()
    ).item()
    if published:
        raise ValueError(
            f"Unknown county {UNKNOWN_COUNTY_FIPS} carries {published} published "
            "counts; it was fully suppressed. Decide how to serve it."
        )
    for year, n in unknown.group_by("YEAR").len().sort("YEAR").iter_rows():
        manifest.record_filtered(int(year), int(n), "unknown_county_13999")
    logger.info(f"Dropped {unknown.height} Unknown-county ({UNKNOWN_COUNTY_FIPS}) rows")

    keyed = df.filter(pl.col("BENE_FIPS_CD") != UNKNOWN_COUNTY_FIPS).with_columns(
        pl.col("YEAR").cast(pl.Int32, strict=True).alias("year"),
        pl.col("MONTH").replace_strict(MONTH_MAP, return_dtype=pl.Utf8).alias("month"),
        pl.when(pl.col("_level") == "county")
        .then(pl.col("BENE_FIPS_CD"))
        .otherwise(None)
        .alias("county_fips"),
        pl.lit(None, dtype=pl.Utf8).alias("tract_geoid"),
        pl.col("_level").alias("detail_level"),
    )
    manifest.record_categorical(
        column="month",
        map_dict=MONTH_MAP,
        bronze_series=keyed["MONTH"],
        gold_series=keyed["month"],
    )
    if keyed.filter(pl.col("year") < FIRST_HEALTH_YEAR).height:
        raise ValueError(f"years before the domain floor {FIRST_HEALTH_YEAR}")
    _check_county_names(keyed.filter(pl.col("detail_level") == "county"))
    coverage = _check_month_shape(keyed, release)
    manifest.add_note(
        "coverage",
        {
            "first_year": coverage.first_year,
            "last_year": coverage.last_year,
            "partial_year": coverage.partial_year,
            "partial_months": coverage.partial_months,
            "annual_years": coverage.annual_years,
        },
    )
    return keyed, coverage


# =============================================================================
# Counts
# =============================================================================


def select_counts(
    df: pl.DataFrame, renames: dict[str, str], manifest: TransformManifest
) -> pl.DataFrame:
    """Keys + ``detail_level`` + the topic's counts, typed Int64.

    Every source value must be a whole number or ``*``; anything else stops
    the run (so a NULL in gold is always CMS's suppression, never a parse
    failure). ``*`` -> NULL. The suppressed cells per gold column and level
    are noted (``suppressed_cells``).
    """
    missing = [c for c in renames if c not in df.columns]
    if missing:
        raise ValueError(f"source columns missing: {missing}")
    bad = {
        src: df.filter(
            (pl.col(src) != SUPPRESSED) & ~pl.col(src).str.contains(_COUNT_PATTERN)
        )[src]
        .unique()
        .head(5)
        .to_list()
        for src in renames
    }
    bad = {k: v for k, v in bad.items() if v}
    if bad:
        raise ValueError(f"values neither a whole number nor '*': {bad}")
    out = df.select(
        *KEY_COLUMNS,
        "detail_level",
        *[
            pl.when(pl.col(src) == SUPPRESSED)
            .then(None)
            .otherwise(pl.col(src))
            .cast(pl.Int64, strict=True)
            .alias(gold)
            for src, gold in renames.items()
        ],
    )
    suppressed = (
        out.group_by("detail_level")
        .agg([pl.col(g).null_count() for g in renames.values()])
        .sort("detail_level")
    )
    manifest.add_note(
        "suppressed_cells",
        {r.pop("detail_level"): r for r in suppressed.to_dicts()},
    )
    return out


def check_identity(
    df: pl.DataFrame,
    total: str,
    parts: list[str],
    tolerance: int,
    manifest: TransformManifest,
    name: str,
) -> None:
    """``total`` = sum of ``parts`` within ``tolerance`` where all are published.

    CMS rounds (annual person-years) and counter-suppresses, so identities
    hold to about 1. A larger gap stops the run. The distribution of the
    differences (by row type) is noted under ``name``.
    """
    diff = pl.col(total) - pl.sum_horizontal(parts)
    complete = df.filter(
        pl.all_horizontal([pl.col(c).is_not_null() for c in [total, *parts]])
    )
    stats = (
        complete.with_columns(diff.alias("_diff"))
        .with_columns(
            pl.when(pl.col("month") == MONTH_ALL)
            .then(pl.lit("annual"))
            .otherwise(pl.lit("monthly"))
            .alias("_kind")
        )
        .group_by("detail_level", "_kind")
        .agg(
            pl.len().alias("rows"),
            (pl.col("_diff") != 0).sum().alias("rows_off"),
            pl.col("_diff").min().alias("min_diff"),
            pl.col("_diff").max().alias("max_diff"),
        )
        .sort("detail_level", "_kind")
    )
    manifest.add_note(
        name,
        {
            "identity": f"{total} = {' + '.join(parts)} (tolerance {tolerance})",
            "rows_with_a_null": df.height - complete.height,
            "by_level": stats.to_dicts(),
        },
    )
    over = complete.filter(diff.abs() > tolerance)
    if over.height:
        raise ValueError(f"{name}: {over.height} rows off by more than {tolerance}")


def _annual_vs_month_average(df: pl.DataFrame, column: str) -> pl.DataFrame:
    """Per place x complete year: the annual value, the twelve months' mean,
    and how many months are published (one scan, no self-join)."""
    monthly = pl.col("month") != MONTH_ALL
    return (
        df.group_by("year", "county_fips")
        .agg(
            pl.col(column)
            .filter(pl.col("month") == MONTH_ALL)
            .first()
            .alias("_annual"),
            pl.col(column).filter(monthly).mean().alias("_month_mean"),
            pl.col(column).filter(monthly).count().alias("_months"),
        )
        .filter(pl.col("_annual").is_not_null() & (pl.col("_months") == 12))
        .with_columns((pl.col("_annual") - pl.col("_month_mean")).alias("_diff"))
    )


# Person-years rounded to whole numbers: the annual row is within half a
# beneficiary of the twelve months' mean (exact in the July 2026 release).
ANNUAL_AVERAGE_TOLERANCE = 0.5


def check_annual_is_month_average(
    df: pl.DataFrame, columns: list[str], manifest: TransformManifest
) -> None:
    """The annual ('all') row is the mean of the year's 12 monthly rows.

    CMS's person-year count (months enrolled / 12) equals the average of the
    monthly counts; published rounded, so within
    :data:`ANNUAL_AVERAGE_TOLERANCE`. Checked per place and complete year
    where all 13 values are published; a larger gap stops the run (the
    annual figure would not be what the prose says it is). The largest gap
    per column is noted (``annual_vs_month_average``).
    """
    summary = {}
    for column in columns:
        cells = _annual_vs_month_average(df, column)
        over = cells.filter(pl.col("_diff").abs() > ANNUAL_AVERAGE_TOLERANCE + 1e-9)
        if over.height:
            raise ValueError(
                f"{column}: annual row differs from the month average by more than "
                f"{ANNUAL_AVERAGE_TOLERANCE} on {over.height} cells: {over.head(5)}"
            )
        summary[column] = {
            "cells_checked": cells.height,
            "max_abs_diff": round(float(cells["_diff"].abs().max()), 6),
        }
    manifest.add_note("annual_vs_month_average", summary)


def note_state_vs_counties(
    df: pl.DataFrame, column: str, manifest: TransformManifest
) -> dict:
    """State minus the sum of its counties per year x month, noted.

    Not an identity (suppressed county cells, the dropped Unknown county,
    person-year rounding), so nothing stops the run; the range goes on the
    manifest for the review and is returned for the topic's prose:
    ``{"monthly"|"annual": {"min", "max", "cells_with_suppressed_county"}}``.
    """
    county_sum = (
        df.filter(pl.col("detail_level") == "county")
        .group_by("year", "month")
        .agg(
            pl.col(column).sum().alias("_counties"),
            pl.col(column).null_count().alias("_nulls"),
        )
    )
    state = df.filter(pl.col("detail_level") == "state").select("year", "month", column)
    gap = state.join(county_sum, on=["year", "month"]).with_columns(
        (pl.col(column) - pl.col("_counties")).alias("_gap"),
        (pl.col("month") == MONTH_ALL).alias("_annual"),
    )
    summary = {
        ("annual" if annual else "monthly"): {
            "min": int(sub["_gap"].min()),
            "max": int(sub["_gap"].max()),
            "cells_with_suppressed_county": int((sub["_nulls"] > 0).sum()),
        }
        for (annual,), sub in gap.group_by("_annual")
    }
    manifest.add_note(f"state_minus_counties_{column}", summary)
    return summary


# =============================================================================
# Contract pieces
# =============================================================================


def source_citation(coverage: Coverage) -> str:
    return (
        f"{SOURCE_NAME}, data.cms.gov dataset {DATASET_ID}, "
        f"{coverage.release_label} release"
    )


def person_year_sentence() -> str:
    return (
        "The annual figure (month = 'all') is CMS's person-year count: the "
        "months each beneficiary was enrolled during the calendar year, summed "
        "and divided by 12, so it is average monthly enrollment, not December's "
        "count and not a sum of months; someone enrolled part of the year can "
        "count partly in more than one category."
    )


def partial_year_sentence(coverage: Coverage) -> str:
    if coverage.partial_year is None:
        return ""
    return (
        f"{coverage.partial_year} is partial: the {coverage.release_label} "
        f"release has {coverage.partial_month_span} {coverage.partial_year} "
        f"(months '{coverage.partial_months[0]}'-'{coverage.partial_months[-1]}') "
        f"and no annual row, so {coverage.partial_year} has no month = 'all' row; "
        "never treat its latest month or an average of its months as the year's figure."
    )


def annual_row_lead(coverage: Coverage) -> str:
    """What the default ``month = 'all'`` row is, and the partial year, short.

    For the opening of ``limitations``: Data Talk's narrator keeps it only up
    to the last full stop before character 500
    (``src/datatalk/answerer._truncate_at_sentence``), and every serving
    surface pins ``'all'`` by default. No full stop inside a sentence (the cut
    looks for the last '.'). :func:`person_year_detail_sentence` gives the
    rest later in the text.
    """
    lead = (
        f"The annual row (month = 'all', {coverage.annual_years[0]}-"
        f"{coverage.annual_years[-1]}) is CMS's person-year figure, average "
        "monthly enrollment: not everyone enrolled during the year, and not "
        "December's count."
    )
    if coverage.partial_year is not None:
        lead += (
            f" {coverage.partial_year} is partial ({coverage.partial_month_span}):"
            " monthly rows only, no 'all' row."
        )
    return lead


def person_year_detail_sentence(coverage: Coverage) -> str:
    """How person-years are counted; follows :func:`annual_row_lead` later in
    ``limitations``."""
    text = (
        "Person-years are the months each beneficiary was enrolled during the "
        "calendar year, summed and divided by 12, so the annual row is never a "
        "sum of months, and someone enrolled part of the year can count partly "
        "in more than one category"
    )
    if coverage.partial_year is not None:
        text += (
            f"; never treat {coverage.partial_year}'s latest month or an average "
            "of its months as the year's figure"
        )
    return text + "."


# The December-to-January county step the prose cites (found by both C3 data
# reviews, 2026-10-28): Catoosa loses about what its neighbor Walker gains
# while the state total moves smoothly, most likely CMS reassigning county of
# residence (inferred; CMS does not document it). The changes are read from
# the data on every run (January of this year vs the December before).
REASSIGNMENT_EXAMPLE_YEAR = 2024
REASSIGNMENT_FELL = ("13047", "Catoosa")
REASSIGNMENT_ROSE = ("13295", "Walker")


def january_reassignment_example(df: pl.DataFrame) -> dict[str, int]:
    """The example counties' December-to-January change in beneficiaries.

    ``df`` has one row per place and month (``year``, ``month``,
    ``county_fips``, :data:`NUM_BENEFICIARIES`). Returns ``{"Catoosa": -739,
    "Walker": 709}`` in the July 2026 release. Stops the run if a value is
    missing or the two no longer move in opposite directions (the prose
    would be stale).
    """
    year = REASSIGNMENT_EXAMPLE_YEAR
    cells = df.filter(
        ((pl.col("year") == year - 1) & (pl.col("month") == "12"))
        | ((pl.col("year") == year) & (pl.col("month") == "01"))
    )
    change: dict[str, int] = {}
    for fips, name in (REASSIGNMENT_FELL, REASSIGNMENT_ROSE):
        values = (
            cells.filter(pl.col("county_fips") == fips)
            .sort("year")[NUM_BENEFICIARIES]
            .to_list()
        )
        if len(values) != 2 or None in values:
            raise ValueError(f"{name}: December {year - 1} / January {year} missing")
        change[name] = int(values[1] - values[0])
    if not change[REASSIGNMENT_FELL[1]] < 0 < change[REASSIGNMENT_ROSE[1]]:
        raise ValueError(
            f"The January reassignment example is stale ({change}): update "
            "REASSIGNMENT_* and county_reassignment_sentence."
        )
    return change


def county_reassignment_sentence(example: dict[str, int]) -> str:
    """One ``limitations`` sentence: a county's January change can be CMS
    reassigning residence, with :func:`january_reassignment_example`."""
    year = REASSIGNMENT_EXAMPLE_YEAR
    fell, rose = REASSIGNMENT_FELL[1], REASSIGNMENT_ROSE[1]
    return (
        "A county's change from December to January can partly reflect CMS "
        "reassigning beneficiaries' county of residence, not a change in "
        "enrollment (inferred, since CMS does not document it: the state total "
        "moves smoothly while neighboring counties step in opposite directions; "
        f"from December {year - 1} to January {year}, for example, {fell} lost "
        f"{-example[fell]:,} beneficiaries while {rose} gained {example[rose]:,})."
    )


def release_sentence(coverage: Coverage) -> str:
    return (
        f"From the {coverage.release_label} release. CMS publishes a new "
        "release each month that restates the whole series from January "
        f"{FIRST_SOURCE_YEAR}, so earlier months can be revised and the figures "
        "here are replaced when the data is refreshed."
    )


SUPPRESSION_SENTENCE = (
    "CMS suppresses counts of 1-10 beneficiaries and counter-suppresses others "
    "so a suppressed count can't be recovered (shown as '*'); those cells are "
    "NULL here and are never filled in from other figures. A 0 is a real count."
)

UNKNOWN_COUNTY_SENTENCE = (
    f"CMS's Unknown county ({UNKNOWN_COUNTY_FIPS}) is left out: it is not a "
    "county and CMS suppresses all of it, so the county rows need not add "
    "up to Georgia's state row."
)


def month_usage_sentence() -> str:
    return (
        "Pin month = 'all' for annual figures (person-year averages) or one "
        "month '01'-'12'; never sum months (the same people are counted every "
        "month) and never sum the monthly rows to get 'all'."
    )


def month_non_additive(metrics: list[str] | None = None) -> dict:
    """The ``non_additive`` entry for ``month`` (stock counts)."""
    entry: dict = {
        "column": "month",
        "reason": (
            "Enrollment is a count of people enrolled, not of events: the same "
            "beneficiaries are counted again in every month, so months never "
            "add up to a year. The 'all' row is CMS's person-year figure "
            "(average monthly enrollment), not the sum of the months."
        ),
    }
    if metrics:
        entry["metrics"] = list(metrics)
    return entry


def key_column_declarations(coverage: Coverage) -> list[dict]:
    """Contract declarations for ``year``, ``county_fips``, ``tract_geoid``,
    ``month`` (in :data:`KEY_COLUMNS` order)."""
    partial = ""
    if coverage.partial_year is not None:
        partial = (
            f" {coverage.partial_year} is partial ({coverage.partial_month_span} "
            f"in the {coverage.release_label} release): monthly rows only, no "
            "month = 'all' row."
        )
    month_partial = ""
    if coverage.partial_year is not None:
        month_partial = (
            f" {coverage.partial_year} has months '{coverage.partial_months[0]}'"
            f"-'{coverage.partial_months[-1]}' only and no 'all' row."
        )
    return [
        {
            "name": "year",
            "type": "int32",
            "nullable": False,
            "example": coverage.annual_years[-1],
            "description": (
                "Calendar year of Medicare enrollment, "
                f"{coverage.first_year}-{coverage.last_year} (CMS's series "
                f"starts January {FIRST_SOURCE_YEAR}).{partial}"
            ),
        },
        {
            "name": "county_fips",
            "type": "string",
            "example": "13121",
            "description": (
                "5-digit county FIPS code of the beneficiaries' residence (CMS "
                "BENE_FIPS_CD); NULL on the Georgia state row. CMS's Unknown "
                f"county ({UNKNOWN_COUNTY_FIPS}) is left out."
            ),
        },
        {
            "name": "tract_geoid",
            "type": "string",
            "description": (
                "Always NULL: CMS publishes state and county figures only. Kept "
                "for the health domain's standard key shape."
            ),
        },
        {
            "name": "month",
            "type": "string",
            "nullable": False,
            "validValues": MONTH_VALUES,
            "example": MONTH_ALL,
            "short_description": (
                "'01'-'12' = enrolled in that month; 'all' = the year's "
                "person-year average."
            ),
            "description": (
                "Calendar month, '01'-'12': beneficiaries enrolled in that month. "
                "'all' is CMS's annual figure for the year, in person-years "
                "(months enrolled during the year / 12, i.e. average monthly "
                "enrollment): not December and not a sum of the months, which "
                "never add up (the same people are counted every month)."
                f"{month_partial} Pin 'all' for annual figures."
            ),
        },
    ]


def beneficiaries_column(
    metric_component: str | None = "denominator", extra: str = ""
) -> dict:
    """``num_beneficiaries`` (CMS ``TOT_BENES``), optionally a component."""
    col = {
        "name": NUM_BENEFICIARIES,
        "type": "int64",
        "unit": "count",
        "label": "Medicare Beneficiaries",
        "example": 2033942,
        "null_meaning": (
            "Suppressed by CMS (1-10 beneficiaries, or counter-suppressed). "
            "Not seen on any state or county row in the current release."
        ),
        "description": (
            "All Medicare beneficiaries living in the place (CMS TOT_BENES): "
            "enrolled in the month, or person-years on the month = 'all' row. "
            "A count of people, so never sum it across months."
            + (f" {extra}" if extra else "")
        ),
    }
    if metric_component is not None:
        col["metric_component"] = metric_component
    return col


def annual_average_quality_check(column: str) -> dict:
    """Quality check: the 'all' row is the mean of the year's 12 months
    (within :data:`ANNUAL_AVERAGE_TOLERANCE`) wherever all 13 are published."""
    return {
        "name": f"{column}_annual_is_average_of_months",
        "description": (
            f"The month = 'all' {column} is CMS's person-year count, which "
            "equals the average of the year's twelve monthly counts: within "
            f"{ANNUAL_AVERAGE_TOLERANCE} (CMS rounds to whole numbers) for "
            "every place and complete year where all thirteen are published."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, county_fips,"
            f" MAX(CASE WHEN month = 'all' THEN {column} END) AS annual,"
            f" AVG(CASE WHEN month <> 'all' THEN {column} END) AS month_avg,"
            f" COUNT(CASE WHEN month <> 'all' THEN {column} END) AS months"
            " FROM {object} GROUP BY year, county_fips)"
            " WHERE annual IS NOT NULL AND months = 12"
            f" AND ABS(annual - month_avg) > {ANNUAL_AVERAGE_TOLERANCE + 1e-6}"
        ),
        "mustBe": 0,
    }


def shared_quality_checks(coverage: Coverage) -> list[dict]:
    """Checks every C3 topic's gold satisfies (keys, shape, coverage)."""
    return [
        {
            "name": "year_from_2013",
            "description": (
                f"CMS's series starts in {FIRST_SOURCE_YEAR} (after the health "
                f"domain's {FIRST_HEALTH_YEAR} floor)."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE year < {FIRST_SOURCE_YEAR}"
            ),
            "mustBe": 0,
        },
        {
            "name": "state_and_county_rows_only",
            "description": (
                "Structural fact: CMS publishes Georgia and its counties, so "
                "tract_geoid is always NULL."
            ),
            "dimension": "consistency",
            "query": "SELECT COUNT(*) FROM {object} WHERE tract_geoid IS NOT NULL",
            "mustBe": 0,
        },
        {
            "name": "every_month_has_state_and_all_counties",
            "description": (
                "Each year x month has exactly one state row and one row for "
                f"each of the {NUM_GEORGIA_COUNTIES} counties."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, month,"
                " COUNT(*) FILTER (WHERE county_fips IS NULL) AS states,"
                " COUNT(DISTINCT county_fips) AS counties"
                " FROM {object} GROUP BY year, month)"
                f" WHERE states <> 1 OR counties <> {NUM_GEORGIA_COUNTIES}"
            ),
            "mustBe": 0,
        },
        {
            "name": "annual_row_only_in_complete_years",
            "description": (
                "A month = 'all' (person-year) row exists only in a year with "
                "all twelve monthly rows: it is CMS's published annual figure, "
                "never built from part of a year"
                + (
                    f" ({coverage.partial_year} has months "
                    f"'{coverage.partial_months[0]}'-'{coverage.partial_months[-1]}' "
                    "and no 'all' row)."
                    if coverage.partial_year is not None
                    else "."
                )
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} t WHERE t.month = 'all' AND"
                " (SELECT COUNT(DISTINCT u.month) FROM {object} u"
                " WHERE u.year = t.year AND u.month <> 'all') <> 12"
            ),
            "mustBe": 0,
        },
        {
            "name": "complete_years_have_months_and_annual_row",
            "description": (
                f"Every year {coverage.annual_years[0]}-{coverage.annual_years[-1]} "
                "has its twelve monthly rows and the annual ('all') row."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, COUNT(DISTINCT month) AS n"
                f" FROM {{object}} WHERE year <= {coverage.annual_years[-1]}"
                " GROUP BY year) WHERE n <> 13"
            ),
            "mustBe": 0,
        },
        {
            "name": "num_beneficiaries_never_null",
            "description": (
                "CMS publishes the total on every state and county row (only "
                "the dropped Unknown county is suppressed)."
            ),
            "dimension": "completeness",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {NUM_BENEFICIARIES} IS NULL"
            ),
            "mustBe": 0,
        },
    ]

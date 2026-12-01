"""Shared helpers for the DOL OFLC work-visa transforms.

The Office of Foreign Labor Certification publishes one **disclosure
workbook** per program and federal fiscal year: one row per application
(case), with the determination, the job, and the first worksite. The H-2A
(``h2a_certifications``), H-2B (``h2b_certifications``) and H-1B LCA
(``h1b_lca_positions``) topics all read that shape, so the rules that must
behave identically across them live here:

- **Federal fiscal year on ``DECISION_DATE``.** FY N runs from October 1 of
  N-1 through September 30 of N. A file's fiscal year comes from its filename
  (``FY2025_Q4``; the FY2020/FY2021 annual files carry no quarter), and
  :func:`check_decision_date_window` asserts that every row's decision date
  lies inside that file's window (through the end of its quarter for a
  partial year such as ``FY2026_Q3``).
- **One file per fiscal year; never stack quarters.** OFLC's disclosure
  files are cumulative within a fiscal year, so the Q3 file already contains
  Q1-Q2. :func:`select_fiscal_year_files` parses ``FY(\\d{4})`` and an
  optional ``_Q[1-4]`` from each filename and refuses two files for the same
  year. (The LCA disclosure files are the documented exception — see
  ``download.py`` — and use only :func:`parse_fiscal_year_filename`.)
- **Georgia worksite county → FIPS.** :func:`normalize_worksite_county_expr`
  upper-cases, strips a trailing ``COUNTY`` (FY2026 Q3 appends one), and
  folds the known odd spellings in :data:`GEORGIA_COUNTY_SPELLINGS`;
  :func:`add_georgia_county_fips` then joins through
  :func:`src.utils.crosswalks.add_county_fips` and **raises** on any
  non-null Georgia name that does not resolve, so a new spelling stops the
  run instead of silently NULLing a county.
- **ZIP → county fallback.** Where the county field is NULL (H-2A FY2025
  decisions from 2025-07-08 on), :func:`recover_county_from_zip` assigns each
  5-digit ZIP its **population-dominant** county from the Census crosswalk
  (``data/gold/crosswalks/ga_census_crosswalk.parquet``: ``zip``, ``county``,
  ``population_2020``) and flags the recovered rows so a transform can count
  them. A ZIP that straddles a county line is assigned wholly to its
  majority county, which misplaces the worksites on the other side; the
  flag and the optional share column let a transform quantify that risk.
- **County from the worksite street address, where certain** (Shane,
  2026-09-24: correct a county whenever the right one is certain).
  ``geocode_worksites.py`` stores the Census Geocoder's answer for every
  distinct Georgia worksite address as topic bronze
  (:data:`GEOCODE_FILENAME`); :func:`place_by_certain_address` reads it. A
  match is certain when the geocoder matched the same ZIP, house number and
  street (:func:`classify_geocodes`, :func:`street_core`). A certain address
  county fills a blank DOL county, confirms DOL's, or replaces it - but only
  when a second, independent sign agrees DOL is wrong: DOL's county holds
  under :data:`ADDRESS_OVERRIDE_MAX_STATED_SHARE` of the worksite ZIP's
  residents, or the point lies at least
  :data:`ADDRESS_MIN_BOUNDARY_DISTANCE_M` from DOL's county (2020 TIGER
  boundaries, :func:`geocode_county_distances`) while the address's county
  holds some of the ZIP's residents. A match whose quadrant
  differs (DOL's ``NW`` for ``SE``) counts only with the ZIP test, and
  :data:`ADDRESS_GEOCODE_EXCLUSIONS` lists geocodes independent records
  contradict. Otherwise DOL's county is kept (``disputed``). Rows the address
  settles are exempt from the ZIP rule below (``exempt_col``);
  :func:`zip_rule_address_agreement` records where the two rules would have
  met.
- **Certain-only override of an impossible DOL county** (Shane, 2026-09-24:
  "override when you are certain of the correct answer"), for the rows the
  street address did not settle.
  :func:`override_certain_county_conflicts` replaces a stated county only when
  (a) none of the worksite ZIP's 2020 population lives in it, (b) at least
  99% lives in one other county C, and (c) the normalized worksite city is
  the ZIP's USPS name or a Census place with population in C - and not also
  a USPS name or place with population in the stated county. A row passing
  (a) alone keeps DOL's county and is flagged a known conflict. It never
  touches a NULL county, so the ZIP fallback above is unchanged.
  :func:`county_override_facts` / :func:`county_override_prose` give every
  topic the same manifest record and contract wording.
- **SOC codes.** :func:`normalize_soc_code_expr` reduces ``45-2092.00`` (and
  O*NET detail codes such as ``45-2092.02``) to the 7-character SOC
  ``45-2092``.
- **A safe xlsx reader.** :func:`read_oflc_workbook` reads sheet 0 through
  ``fastexcel`` with a column projection and **every projected column forced
  to string**, so formula-error cells (``#NAME?`` in H-2A FY2020/FY2022
  ``ADDITIONAL_JOB_REQUIREMENTS``) can never abort dtype inference. Column
  names resolve case-insensitively and through per-column alias lists (the
  OFLC layouts rename columns between years). :func:`parse_number_expr` and
  :func:`parse_excel_date_expr` turn the strings back into numbers and
  dates.

Nothing here reads a specific topic's metric columns or decides a topic's
gold shape; each transform maps its own bronze names onto these helpers.
The public names are imported unchanged by the sibling topics — keep them
stable.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import polars as pl

from src.utils.crosswalks import (
    CENSUS_CROSSWALK_FILE,
    CROSSWALK_DIR,
    add_county_fips,
)

logger = logging.getLogger(__name__)

# =============================================================================
# Federal fiscal year
# =============================================================================

#: First month of the federal fiscal year (October).
FISCAL_YEAR_START_MONTH = 10

#: ``FY2025``, ``FY2025_Q4``, ``FY2026_Q3`` (an optional underscore before the
#: quarter; the digits must not continue past the year or the quarter).
FISCAL_YEAR_FILENAME_RE = re.compile(r"FY(\d{4})(?:_?Q([1-4]))?(?!\d)")

# Last (month, day) of each fiscal quarter: Q1 ends December 31, Q2 March 31,
# Q3 June 30, Q4 September 30.
_QUARTER_END: dict[int, tuple[int, int]] = {
    1: (12, 31),
    2: (3, 31),
    3: (6, 30),
    4: (9, 30),
}


class FiscalYearFilenameError(ValueError):
    """A filename carries no (or more than one) ``FY####`` token."""


class DuplicateFiscalYearError(ValueError):
    """Two files resolve to the same fiscal year (quarters must not stack)."""


class FiscalYearWindowError(ValueError):
    """Rows whose decision date lies outside the file's fiscal-year window."""


def parse_fiscal_year_filename(name: str | Path) -> tuple[int, int | None]:
    """Return ``(fiscal_year, quarter)`` from an OFLC filename.

    ``quarter`` is ``None`` for an annual file with no quarter token
    (``H-2A_Disclosure_Data_FY2020.xlsx``), which OFLC's cumulative rule
    treats as the full year (Q4).

    Raises:
        FiscalYearFilenameError: no ``FY####`` token, or more than one
            distinct fiscal year in the name.
    """
    base = Path(name).name
    matches = FISCAL_YEAR_FILENAME_RE.findall(base)
    if not matches:
        raise FiscalYearFilenameError(f"no FY#### token in filename {base!r}")
    years = {int(y) for y, _ in matches}
    if len(years) != 1:
        raise FiscalYearFilenameError(
            f"filename {base!r} names more than one fiscal year: {sorted(years)}"
        )
    year_str, quarter_str = matches[0]
    return int(year_str), (int(quarter_str) if quarter_str else None)


def fiscal_year_window(
    fiscal_year: int, through_quarter: int | None = None
) -> tuple[date, date]:
    """Return the inclusive ``(start, end)`` dates of a federal fiscal year.

    FY N starts on October 1 of N-1. ``through_quarter`` (1-4) ends the window
    at the close of that quarter — the reporting period of a cumulative
    partial-year file such as ``FY2026_Q3`` (2025-10-01 → 2026-06-30).
    ``None`` or ``4`` is the full year, ending September 30 of N.
    """
    quarter = 4 if through_quarter is None else through_quarter
    if quarter not in _QUARTER_END:
        raise ValueError(f"quarter must be 1-4, got {through_quarter!r}")
    start = date(fiscal_year - 1, FISCAL_YEAR_START_MONTH, 1)
    month, day = _QUARTER_END[quarter]
    end_year = fiscal_year - 1 if quarter == 1 else fiscal_year
    return start, date(end_year, month, day)


def fiscal_year_expr(date_col: str | pl.Expr) -> pl.Expr:
    """Federal fiscal year (``Int32``) of a Date/Datetime expression.

    October-December dates belong to the next calendar year's fiscal year.
    NULL in, NULL out.
    """
    expr = pl.col(date_col) if isinstance(date_col, str) else date_col
    return (
        expr.dt.year() + (expr.dt.month() >= FISCAL_YEAR_START_MONTH).cast(pl.Int32)
    ).cast(pl.Int32)


@dataclass(frozen=True)
class FiscalYearFile:
    """One bronze workbook and the fiscal year it reports."""

    path: Path
    fiscal_year: int
    quarter: int | None  # None = annual file (the full year)

    @property
    def is_partial(self) -> bool:
        """True when the file covers only part of the fiscal year (Q1-Q3)."""
        return self.quarter is not None and self.quarter != 4

    @property
    def window(self) -> tuple[date, date]:
        """Inclusive decision-date window this file reports."""
        return fiscal_year_window(self.fiscal_year, self.quarter)

    @property
    def label(self) -> str:
        """``FY2025`` / ``FY2026_Q3`` — the filename token."""
        suffix = f"_Q{self.quarter}" if self.quarter is not None else ""
        return f"FY{self.fiscal_year}{suffix}"


def select_fiscal_year_files(paths: Iterable[str | Path]) -> list[FiscalYearFile]:
    """Map workbooks to fiscal years, one file per year, sorted by year.

    The caller passes only the files of one kind (e.g. the seven main
    disclosure workbooks, not the addendum files, which carry the same
    ``FY####`` tokens). Because OFLC's files are cumulative within a fiscal
    year, two files for the same year are never stacked: that is an error to
    resolve in bronze (retire the superseded quarter), not here.

    Raises:
        DuplicateFiscalYearError: two paths resolve to the same fiscal year.
        FiscalYearFilenameError: a path carries no parseable ``FY####`` token.
    """
    by_year: dict[int, FiscalYearFile] = {}
    for raw in paths:
        path = Path(raw)
        fiscal_year, quarter = parse_fiscal_year_filename(path)
        if fiscal_year in by_year:
            raise DuplicateFiscalYearError(
                f"FY{fiscal_year} has two files: {by_year[fiscal_year].path.name} "
                f"and {path.name}; OFLC files are cumulative within a fiscal "
                "year, so only the newest quarter may be read (never stack "
                "quarters). Retire the superseded file from bronze."
            )
        by_year[fiscal_year] = FiscalYearFile(path, fiscal_year, quarter)
    return [by_year[y] for y in sorted(by_year)]


@dataclass(frozen=True)
class DecisionWindowReport:
    """Outcome of :func:`check_decision_date_window` for one file."""

    label: str
    window_start: date
    window_end: date
    rows: int
    null_dates: int
    min_date: date | None
    max_date: date | None

    def as_dict(self) -> dict[str, object]:
        """JSON-friendly form for the transform manifest."""
        return {
            "file": self.label,
            "window_start": self.window_start.isoformat(),
            "window_end": self.window_end.isoformat(),
            "rows": self.rows,
            "null_decision_dates": self.null_dates,
            "min_decision_date": self.min_date.isoformat() if self.min_date else None,
            "max_decision_date": self.max_date.isoformat() if self.max_date else None,
        }


def check_decision_date_window(
    df: pl.DataFrame,
    fy_file: FiscalYearFile,
    date_col: str = "DECISION_DATE",
    *,
    allow_null: bool = True,
) -> DecisionWindowReport:
    """Assert that every row's decision date lies inside the file's window.

    ``date_col`` must already be a ``Date`` (or ``Datetime``, which is
    truncated to its date). NULL dates cannot be placed and are counted in
    the report; pass ``allow_null=False`` to make them an error too.

    Raises:
        FiscalYearWindowError: any non-null date outside the window (or any
            NULL date when ``allow_null`` is False).
    """
    start, end = fy_file.window
    dates = df.get_column(date_col)
    if dates.dtype == pl.Datetime or isinstance(dates.dtype, pl.Datetime):
        dates = dates.dt.date()
    if dates.dtype != pl.Date:
        raise TypeError(
            f"{date_col} must be Date or Datetime to check the fiscal-year "
            f"window, got {dates.dtype}"
        )
    nulls = dates.null_count()
    outside = dates.filter((dates < start) | (dates > end))
    report = DecisionWindowReport(
        label=fy_file.label,
        window_start=start,
        window_end=end,
        rows=df.height,
        null_dates=nulls,
        min_date=dates.min(),  # type: ignore[arg-type]
        max_date=dates.max(),  # type: ignore[arg-type]
    )
    if outside.len() > 0:
        raise FiscalYearWindowError(
            f"{fy_file.path.name}: {outside.len()} row(s) have {date_col} outside "
            f"the {fy_file.label} window {start} → {end} "
            f"(observed {outside.min()} → {outside.max()})"
        )
    if nulls and not allow_null:
        raise FiscalYearWindowError(
            f"{fy_file.path.name}: {nulls} row(s) have a NULL {date_col}"
        )
    return report


# =============================================================================
# Georgia worksite county → FIPS
# =============================================================================

#: Odd spellings of Georgia county names seen in OFLC worksite fields, keyed
#: by the upper-cased, whitespace-collapsed, ``COUNTY``-stripped value and
#: mapped to the plain county name. Fail-closed: a spelling not listed here
#: and not a county name stops :func:`add_georgia_county_fips`.
GEORGIA_COUNTY_SPELLINGS: dict[str, str] = {
    # H-2B FY2020 (a city in parentheses after the county).
    "FULTON(ATLANTA)": "FULTON",
    "FULTON (ATLANTA)": "FULTON",
    # Spacing variants of the Mc- counties (the Census spells them solid).
    "MC DUFFIE": "MCDUFFIE",
    "MC INTOSH": "MCINTOSH",
}


class UnmatchedGeorgiaCountyError(ValueError):
    """A non-null Georgia worksite county name did not resolve to a FIPS."""


def normalize_worksite_county_expr(col: str | pl.Expr) -> pl.Expr:
    """Upper-case, trim, collapse whitespace, strip ``COUNTY``, fold spellings.

    Blank strings become NULL. The result is the key
    :func:`add_georgia_county_fips` resolves; the crosswalk's own
    normalization (lower-casing, ``county``/``co.`` suffixes, consolidated
    city-county names) is applied on top of it there.
    """
    expr = pl.col(col) if isinstance(col, str) else col
    cleaned = (
        expr.cast(pl.Utf8)
        .str.to_uppercase()
        .str.replace_all(r"\s+", " ")
        .str.strip_chars()
        .str.replace(r" COUNTY$", "")
        .str.strip_chars()
    )
    cleaned = pl.when(cleaned == "").then(None).otherwise(cleaned)
    return cleaned.replace(GEORGIA_COUNTY_SPELLINGS)


def add_georgia_county_fips(
    df: pl.DataFrame,
    county_col: str,
    output_col: str = "county_fips",
    *,
    dimension_path: Path | None = None,
) -> pl.DataFrame:
    """Add a 5-digit Georgia county FIPS column from a worksite county name.

    ``df`` must hold **Georgia rows only** (filtered on the worksite state).
    NULL names stay NULL (a transform may then try
    :func:`recover_county_from_zip`); every non-null name must resolve.

    Raises:
        UnmatchedGeorgiaCountyError: listing each unresolved name and its
            row count.
    """
    key = "__oflc_county_key"
    out = df.with_columns(normalize_worksite_county_expr(county_col).alias(key))
    out = add_county_fips(
        out, key, output_col=output_col, dimension_path=dimension_path
    )
    unmatched = (
        out.filter(pl.col(key).is_not_null() & pl.col(output_col).is_null())
        .group_by(pl.col(county_col).alias("name"))
        .agg(pl.len().alias("rows"))
        .sort("name")
    )
    if unmatched.height:
        listing = ", ".join(f"{n!r} ({r})" for n, r in unmatched.iter_rows())
        raise UnmatchedGeorgiaCountyError(
            f"{unmatched.height} Georgia worksite county name(s) did not resolve "
            f"to a FIPS code: {listing}. Add the spelling to "
            "GEORGIA_COUNTY_SPELLINGS in _oflc_shared.py if it is a real "
            "Georgia county."
        )
    return out.drop(key)


# =============================================================================
# ZIP → county fallback
# =============================================================================

#: The Census crosswalk the ZIP fallback reads (``zip``, ``county``,
#: ``population_2020``; one row per block-level geography combination).
ZIP_CROSSWALK_PATH: Path = CROSSWALK_DIR / CENSUS_CROSSWALK_FILE


def normalize_zip5_expr(col: str | pl.Expr) -> pl.Expr:
    """Return the 5-digit ZIP as a string, or NULL when it is not a ZIP.

    Accepts ``31768``, ``31768-1234``, ``317681234`` (ZIP+4 without the
    dash), integer-typed values that lost leading zeros (``611`` →
    ``00611``) and Excel's float rendering (``31768.0``). Anything else — a
    six-digit typo such as ``317888``, letters, blanks — is NULL.
    """
    expr = pl.col(col) if isinstance(col, str) else col
    s = expr.cast(pl.Utf8).str.strip_chars().str.replace(r"\.0+$", "")
    return (
        pl.when(s.str.contains(r"^\d{5}(-?\d{4})?$"))
        .then(s.str.slice(0, 5))
        .when(s.str.contains(r"^\d{3,4}$"))
        .then(s.str.zfill(5))
        .otherwise(None)
    )


def load_zip_county_lookup(path: Path | None = None) -> pl.DataFrame:
    """Population-dominant county per 5-digit ZIP (ZCTA) from the crosswalk.

    Returns one row per ZIP with ``zip``, ``zip_county_fips`` (the county
    holding the largest share of the ZIP's 2020 population; ties go to the
    lowest FIPS so the choice is deterministic), ``zip_county_share`` (that
    county's share, 1.0 for a ZIP wholly inside one county) and
    ``zip_n_counties``. Crosswalk rows outside any ZCTA (``zip`` not five
    digits) are ignored.
    """
    source = ZIP_CROSSWALK_PATH if path is None else path
    if not source.exists():
        raise FileNotFoundError(f"ZIP crosswalk not found: {source}")
    by_county = (
        pl.read_parquet(source, columns=["zip", "county", "population_2020"])
        .filter(pl.col("zip").str.contains(r"^\d{5}$"))
        .group_by("zip", "county")
        .agg(pl.col("population_2020").sum().alias("pop"))
    )
    totals = by_county.group_by("zip").agg(
        pl.col("pop").sum().alias("zip_pop"),
        pl.len().cast(pl.Int32).alias("zip_n_counties"),
    )
    dominant = by_county.sort(
        ["zip", "pop", "county"], descending=[False, True, False]
    ).unique("zip", keep="first", maintain_order=True)
    return (
        dominant.join(totals, on="zip", how="inner")
        .select(
            "zip",
            pl.col("county").alias("zip_county_fips"),
            pl.when(pl.col("zip_pop") > 0)
            .then(pl.col("pop") / pl.col("zip_pop"))
            .otherwise(None)
            .alias("zip_county_share"),
            "zip_n_counties",
        )
        .sort("zip")
    )


def recover_county_from_zip(
    df: pl.DataFrame,
    zip_col: str,
    county_col: str = "county_fips",
    flag_col: str = "county_from_zip",
    *,
    share_col: str | None = None,
    path: Path | None = None,
) -> pl.DataFrame:
    """Fill NULL ``county_col`` from the worksite ZIP's dominant county.

    Only rows whose ``county_col`` is NULL are touched; a non-null county
    from the source is never overwritten. Adds ``flag_col`` (Boolean, True
    exactly on the recovered rows) so the transform can log the count, and,
    when ``share_col`` is given, the dominant county's population share for
    recovered rows (NULL elsewhere) to quantify straddling-ZIP risk. A row
    whose ZIP is invalid or absent from the crosswalk stays NULL-county.
    """
    lookup = load_zip_county_lookup(path)
    zkey = "__oflc_zip5"
    out = df.with_columns(normalize_zip5_expr(zip_col).alias(zkey)).join(
        lookup, left_on=zkey, right_on="zip", how="left"
    )
    recovered = pl.col(county_col).is_null() & pl.col("zip_county_fips").is_not_null()
    new_cols = [
        pl.when(recovered)
        .then(pl.col("zip_county_fips"))
        .otherwise(pl.col(county_col))
        .alias(county_col),
        recovered.alias(flag_col),
    ]
    if share_col is not None:
        new_cols.append(
            pl.when(recovered)
            .then(pl.col("zip_county_share"))
            .otherwise(None)
            .alias(share_col)
        )
    out = out.with_columns(new_cols)
    return out.drop(zkey, "zip_county_fips", "zip_county_share", "zip_n_counties")


# =============================================================================
# Certain-only override of an impossible DOL county
# =============================================================================

#: Test (b) of :func:`override_certain_county_conflicts`: the share of the
#: worksite ZIP's 2020 population that must live in one county for the ZIP to
#: identify that county.
COUNTY_OVERRIDE_MIN_ZIP_SHARE = 0.99

#: ``{prefix}_status`` values added by :func:`override_certain_county_conflicts`.
COUNTY_OVERRIDDEN = "overridden"
COUNTY_KNOWN_CONFLICT = "known_conflict"

#: ``{prefix}_reason`` values. An override records how the city corroborated
#: the ZIP; a known conflict records the first test that failed.
OVERRIDE_CITY_IS_USPS_ZIP_NAME = "city_is_usps_zip_name"
OVERRIDE_CITY_IS_CENSUS_PLACE = "city_is_census_place_in_zip_county"
CONFLICT_ZIP_SPLIT = "zip_split_across_counties"
CONFLICT_CITY_NOT_CORROBORATED = "city_does_not_corroborate_zip"
CONFLICT_CITY_AMBIGUOUS = "city_also_in_stated_county"

# Consolidated city-county governments carry the city before the hyphen
# ("Macon-Bibb County", "Athens-Clarke County unified government (balance)").
_CONSOLIDATED_PREFIX_RE = r"^([^-]+)-.+ County$"


def normalize_place_text_expr(col: str | pl.Expr) -> pl.Expr:
    """Upper-case, strip punctuation, collapse whitespace; blank -> NULL.

    Apostrophes and periods are deleted (``St. Mary's`` -> ``ST MARYS``); any
    other punctuation becomes a space (``Macon-Bibb`` -> ``MACON BIBB``). Both
    sides of a city comparison go through this, never a fuzzy match.
    """
    expr = pl.col(col) if isinstance(col, str) else col
    s = (
        expr.cast(pl.Utf8)
        .str.to_uppercase()
        .str.replace_all(r"['.\u2019]", "")
        .str.replace_all(r"[^\w\s]|_", " ")
        .str.replace_all(r"\s+", " ")
        .str.strip_chars()
    )
    return pl.when(s == "").then(None).otherwise(s)


def usps_zip_city_expr(col: str | pl.Expr) -> pl.Expr:
    """The crosswalk's ``zip_name`` (``Macon, GA``) as a normalized city.

    Drops the ``, GA`` state suffix and a trailing ``(PO boxes)`` marker.
    """
    expr = pl.col(col) if isinstance(col, str) else col
    city = expr.cast(pl.Utf8).str.replace(r",\s*[A-Z]{2}(?:\s*\(PO boxes\))?\s*$", "")
    return normalize_place_text_expr(city)


def census_place_city_expr(col: str | pl.Expr) -> pl.Expr:
    """A crosswalk ``place_name`` as a normalized city name.

    ``Moultrie city, GA`` -> ``MOULTRIE``; ``Dasher town, GA`` -> ``DASHER``;
    ``Appling CDP, GA`` -> ``APPLING``; the consolidated governments keep the
    city before the hyphen: ``Macon-Bibb County, GA`` -> ``MACON``,
    ``Athens-Clarke County unified government (balance), GA`` -> ``ATHENS``,
    ``Augusta-Richmond County consolidated government (balance), GA`` ->
    ``AUGUSTA``. A county-wide government with no city in its name
    (``Echols County consolidated government, GA``) stays ``ECHOLS COUNTY``,
    which no worksite city equals.
    """
    expr = pl.col(col) if isinstance(col, str) else col
    name = (
        expr.cast(pl.Utf8)
        .str.replace(r",\s*[A-Z]{2}\s*$", "")
        .str.replace(r"\s*\(balance\)$", "")
        .str.replace(r"\s+(?:unified|consolidated) government$", "")
        .str.replace(r"\s+(?:city|town|CDP)$", "")
    )
    prefix = name.str.extract(_CONSOLIDATED_PREFIX_RE, 1)
    return normalize_place_text_expr(
        pl.when(prefix.is_not_null()).then(prefix).otherwise(name)
    )


@dataclass(frozen=True)
class CountyOverrideEvidence:
    """The crosswalk facts :func:`override_certain_county_conflicts` tests.

    - ``zip_county``: ``zip``, ``county``, ``county_pop`` (2020 population of
      the ZIP living in the county, > 0), ``zip_pop``, ``share``.
    - ``zip_dominant``: one row per ZIP - ``zip``, ``zip_pop``,
      ``dominant_county`` (largest share; ties to the lowest FIPS),
      ``dominant_share``, ``usps_city`` (normalized ``zip_name``).
    - ``places``: unique ``place_city`` (normalized ``place_name``) x
      ``county`` pairs - every county a Census place has population in.
    """

    zip_county: pl.DataFrame
    zip_dominant: pl.DataFrame
    places: pl.DataFrame


def load_county_override_evidence(path: Path | None = None) -> CountyOverrideEvidence:
    """Build :class:`CountyOverrideEvidence` from the Census crosswalk.

    Reads ``zip``, ``county``, ``zip_name``, ``place_name`` and
    ``population_2020``; rows outside any ZCTA are ignored.
    """
    source = ZIP_CROSSWALK_PATH if path is None else path
    if not source.exists():
        raise FileNotFoundError(f"ZIP crosswalk not found: {source}")
    raw = pl.read_parquet(
        source, columns=["zip", "county", "zip_name", "place_name", "population_2020"]
    ).filter(pl.col("zip").str.contains(r"^\d{5}$"))
    by_county = (
        raw.group_by("zip", "county")
        .agg(pl.col("population_2020").sum().alias("county_pop"))
        .filter(pl.col("county_pop") > 0)
    )
    zip_pop = by_county.group_by("zip").agg(pl.col("county_pop").sum().alias("zip_pop"))
    zip_county = by_county.join(zip_pop, on="zip").with_columns(
        (pl.col("county_pop") / pl.col("zip_pop")).alias("share")
    )
    names = raw.group_by("zip").agg(pl.col("zip_name").drop_nulls().first())
    dominant = (
        zip_county.sort(["zip", "share", "county"], descending=[False, True, False])
        .unique("zip", keep="first", maintain_order=True)
        .join(names, on="zip", how="left")
        .select(
            "zip",
            "zip_pop",
            pl.col("county").alias("dominant_county"),
            pl.col("share").alias("dominant_share"),
            usps_zip_city_expr("zip_name").alias("usps_city"),
        )
        .sort("zip")
    )
    places = (
        raw.filter(pl.col("place_name").is_not_null() & (pl.col("population_2020") > 0))
        .select(census_place_city_expr("place_name").alias("place_city"), "county")
        .drop_nulls()
        .unique()
        .sort("place_city", "county")
    )
    return CountyOverrideEvidence(
        zip_county=zip_county.sort("zip", "county"),
        zip_dominant=dominant,
        places=places,
    )


def override_certain_county_conflicts(
    df: pl.DataFrame,
    county_col: str = "county_fips",
    zip_col: str = "WORKSITE_POSTAL_CODE",
    city_col: str = "WORKSITE_CITY",
    *,
    prefix: str = "county_override",
    min_share: float = COUNTY_OVERRIDE_MIN_ZIP_SHARE,
    require_unambiguous_city: bool = True,
    evidence: CountyOverrideEvidence | None = None,
    path: Path | None = None,
    exempt_col: str | None = None,
) -> pl.DataFrame:
    """Replace a DOL county only where the ZIP and city make the answer certain.

    A row's stated Georgia county (``county_col``, a FIPS) is replaced by county
    C only when ALL of these hold (2020 Census ZIP-county crosswalk):

    (a) the stated county is certainly wrong: the worksite ZIP is in the
        crosswalk, is populated, and NONE of its 2020 population lives in the
        stated county;
    (b) the ZIP identifies C: at least ``min_share`` (99%) of the ZIP's 2020
        population lives in C;
    (c) the city corroborates the ZIP (ruling out a mistyped ZIP): the
        normalized worksite city equals the ZIP's USPS name, or a Census place
        with population in C; and (``require_unambiguous_city``, the default)
        it is NOT also the USPS name of a ZIP, or a Census place, with
        population in the stated county - a city on both sides of the line
        (Atlanta in Fulton and DeKalb) cannot tell a ZIP typo from a county
        error.

    A row that passes (a) but fails (b) or (c) keeps its stated county and is
    flagged a known conflict. NULL counties, unusable ZIPs and ZIPs absent
    from the crosswalk are untouched and unflagged, and so is every row whose
    boolean ``exempt_col`` is true (a county the worksite street address
    already settled, :func:`place_by_certain_address`). Adds:

    - ``{prefix}_status``: ``overridden`` / ``known_conflict`` / NULL;
    - ``{prefix}_reason``: how the city matched (override) or the first
      failed test (conflict), see the ``OVERRIDE_*`` / ``CONFLICT_*`` names;
    - ``{prefix}_stated_fips``: ``county_col`` as it came in (every row);
    - ``{prefix}_zip_county_fips`` / ``{prefix}_zip_share``: the ZIP's
      dominant county and its population share (flagged rows only).

    Row count and order are preserved.
    """
    ev = load_county_override_evidence(path) if evidence is None else evidence
    status, reason = f"{prefix}_status", f"{prefix}_reason"
    stated, zc, zs = (
        f"{prefix}_stated_fips",
        f"{prefix}_zip_county_fips",
        f"{prefix}_zip_share",
    )
    tmp = "__ovr_"
    zkey, city, pop, dom, share, usps = (
        f"{tmp}zip",
        f"{tmp}city",
        f"{tmp}stated_pop",
        f"{tmp}dom",
        f"{tmp}share",
        f"{tmp}usps",
    )
    stated_ambiguous, place_in_c = f"{tmp}ambiguous", f"{tmp}place_in_c"

    base = df.with_columns(
        pl.col(county_col).alias(stated),
        normalize_zip5_expr(zip_col).alias(zkey),
        normalize_place_text_expr(city_col).alias(city),
    )
    zip_dominant = ev.zip_dominant.select(
        pl.col("zip").alias(zkey),
        pl.col("dominant_county").alias(dom),
        pl.col("dominant_share").alias(share),
        pl.col("usps_city").alias(usps),
    )
    stated_pop = ev.zip_county.select(
        pl.col("zip").alias(zkey),
        pl.col("county").alias(stated),
        pl.col("county_pop").alias(pop),
    )
    places_in_c = ev.places.select(
        pl.col("place_city").alias(city),
        pl.col("county").alias(dom),
        pl.lit(True).alias(place_in_c),
    )
    # City names (USPS ZIP names and Census places) with population in each
    # county: a city that also names the stated county's side is ambiguous.
    usps_by_county = ev.zip_county.join(
        ev.zip_dominant.select("zip", "usps_city"), on="zip"
    ).select(pl.col("usps_city").alias(city), pl.col("county").alias(stated))
    names_in_stated = (
        pl.concat(
            [
                usps_by_county,
                ev.places.select(
                    pl.col("place_city").alias(city), pl.col("county").alias(stated)
                ),
            ]
        )
        .drop_nulls()
        .unique()
        .with_columns(pl.lit(True).alias(stated_ambiguous))
    )
    joined = (
        base.join(zip_dominant, on=zkey, how="left", maintain_order="left")
        .join(stated_pop, on=[zkey, stated], how="left", maintain_order="left")
        .join(places_in_c, on=[city, dom], how="left", maintain_order="left")
        .join(names_in_stated, on=[city, stated], how="left", maintain_order="left")
    )
    certainly_wrong = (
        pl.col(stated).is_not_null()
        & pl.col(dom).is_not_null()
        & pl.col(pop).fill_null(0).eq(0)
    )
    if exempt_col is not None:
        certainly_wrong = certainly_wrong & ~pl.col(exempt_col).fill_null(False)
    zip_identifies = pl.col(share) >= min_share
    usps_match = pl.col(city).is_not_null() & (pl.col(city) == pl.col(usps))
    place_match = pl.col(place_in_c).fill_null(False)
    ambiguous = (
        pl.col(stated_ambiguous).fill_null(False)
        if require_unambiguous_city
        else pl.lit(False)
    )
    override = (
        certainly_wrong
        & zip_identifies
        & (usps_match.fill_null(False) | place_match)
        & ~ambiguous
    )
    out = joined.with_columns(
        pl.when(override)
        .then(pl.lit(COUNTY_OVERRIDDEN))
        .when(certainly_wrong)
        .then(pl.lit(COUNTY_KNOWN_CONFLICT))
        .otherwise(None)
        .alias(status),
        pl.when(override & usps_match.fill_null(False))
        .then(pl.lit(OVERRIDE_CITY_IS_USPS_ZIP_NAME))
        .when(override)
        .then(pl.lit(OVERRIDE_CITY_IS_CENSUS_PLACE))
        .when(certainly_wrong & ~zip_identifies)
        .then(pl.lit(CONFLICT_ZIP_SPLIT))
        .when(certainly_wrong & ~(usps_match.fill_null(False) | place_match))
        .then(pl.lit(CONFLICT_CITY_NOT_CORROBORATED))
        .when(certainly_wrong)
        .then(pl.lit(CONFLICT_CITY_AMBIGUOUS))
        .otherwise(None)
        .alias(reason),
        pl.when(certainly_wrong).then(pl.col(dom)).otherwise(None).alias(zc),
        pl.when(certainly_wrong).then(pl.col(share)).otherwise(None).alias(zs),
        pl.when(override)
        .then(pl.col(dom))
        .otherwise(pl.col(county_col))
        .alias(county_col),
    )
    return out.drop(
        zkey, city, pop, dom, share, usps, stated_ambiguous, place_in_c
    ).select(*df.columns, status, reason, stated, zc, zs)


def county_override_counts(
    df: pl.DataFrame, prefix: str = "county_override", year_col: str = "year"
) -> dict[int, tuple[int, int]]:
    """``{year: (overridden rows, known-conflict rows)}`` for years with either."""
    status = pl.col(f"{prefix}_status")
    rows = (
        df.group_by(year_col)
        .agg(
            (status == COUNTY_OVERRIDDEN).sum().alias("o"),
            (status == COUNTY_KNOWN_CONFLICT).sum().alias("k"),
        )
        .filter((pl.col("o") > 0) | (pl.col("k") > 0))
        .sort(year_col)
    )
    return {int(y): (int(o), int(k)) for y, o, k in rows.iter_rows()}


def _share_band(share: float) -> str:
    return "wholly_in_county" if share >= 1.0 else "99_to_100_pct"


def county_override_facts(
    df: pl.DataFrame,
    years: Iterable[int],
    *,
    prefix: str = "county_override",
    county_col: str = "county_fips",
    county_name_col: str = "WORKSITE_COUNTY",
    zip_col: str = "WORKSITE_POSTAL_CODE",
    city_col: str = "WORKSITE_CITY",
    case_col: str = "CASE_NUMBER",
    certified_col: str = "_certified",
    requested_col: str = "_requested",
    year_col: str = "year",
) -> dict:
    """Manifest record of :func:`override_certain_county_conflicts` on ``df``.

    ``by_year`` (every year in ``years``) and ``totals`` count the overrides,
    the positions they moved, the ZIP share band of the new county (wholly
    inside it vs 99-100%) and the known conflicts by reason; ``overrides``
    and ``known_conflicts`` list every row (case number, fiscal year, stated
    county, ZIP, city, positions). JSON-serializable.
    """
    status, reason = pl.col(f"{prefix}_status"), f"{prefix}_reason"
    stated, zc, zs = (
        f"{prefix}_stated_fips",
        f"{prefix}_zip_county_fips",
        f"{prefix}_zip_share",
    )
    order = [year_col, case_col]
    over = df.filter(status == COUNTY_OVERRIDDEN).sort(order)
    known = df.filter(status == COUNTY_KNOWN_CONFLICT).sort(order)

    def tally(o: pl.DataFrame, k: pl.DataFrame) -> dict:
        bands = [_share_band(v) for v in o[zs].to_list()]
        # Distinct ZIPs per band (an application count is not a ZIP count).
        zips = (
            o.select(normalize_zip5_expr(zip_col).alias("z"), pl.col(zs))
            .unique("z")
            .get_column(zs)
            .to_list()
        )
        zip_bands = [_share_band(v) for v in zips]
        return {
            "overrides": o.height,
            "override_positions_certified": int(o[certified_col].sum()),
            "override_positions_requested": int(o[requested_col].sum()),
            "overrides_zip_wholly_in_county": bands.count("wholly_in_county"),
            "overrides_zip_99_to_100_pct": bands.count("99_to_100_pct"),
            "override_zips": len(zips),
            "override_zips_wholly_in_county": zip_bands.count("wholly_in_county"),
            "override_zips_99_to_100_pct": zip_bands.count("99_to_100_pct"),
            "known_conflicts": k.height,
            "known_conflict_positions_certified": int(k[certified_col].sum()),
            "known_conflicts_by_reason": dict(
                sorted(k.group_by(reason).len().iter_rows())
            ),
        }

    by_year = {
        str(y): tally(
            over.filter(pl.col(year_col) == y), known.filter(pl.col(year_col) == y)
        )
        for y in sorted(years)
    }

    def row(r: dict, *, overridden: bool) -> dict:
        base = {
            "fiscal_year": r[year_col],
            "case_number": r[case_col],
            "stated_county": r[county_name_col],
            "stated_county_fips": r[stated],
        }
        where = {
            "worksite_postal_code": r[zip_col],
            "worksite_city": r[city_col],
            "positions_certified": r[certified_col],
            "positions_requested": r[requested_col],
        }
        if overridden:
            return {
                **base,
                "new_county_fips": r[county_col],
                **where,
                "zip_share_in_new_county": round(float(r[zs]), 4),
                "city_matched_on": r[reason],
            }
        return {
            **base,
            **where,
            "reason": r[reason],
            "zip_dominant_county_fips": r[zc],
            "zip_dominant_share": round(float(r[zs]), 4),
            "handling": "known-conflict, not overridden: the stated county is kept",
        }

    return {
        "rule": (
            "DOL's stated county is replaced by county C only when (a) none of "
            "the worksite ZIP's 2020 population lives in the stated county, (b) "
            f"at least {COUNTY_OVERRIDE_MIN_ZIP_SHARE:.0%} of it lives in C, and "
            "(c) the normalized worksite city is the ZIP's USPS name or a Census "
            "place with population in C, and is not also a USPS ZIP name or "
            "Census place with population in the stated county. (a) without "
            "(b)/(c) = known conflict, kept as stated."
        ),
        "by_year": by_year,
        "totals": tally(over, known),
        "overrides": [row(r, overridden=True) for r in over.iter_rows(named=True)],
        "known_conflicts": [
            row(r, overridden=False) for r in known.iter_rows(named=True)
        ],
    }


def _plural(n: int, word: str) -> str:
    return f"{n:,} {word}" + ("" if n == 1 else "s")


def county_override_prose(
    facts: dict,
    noun: str = "application",
    examples: str | None = None,
    *,
    after_address: bool = False,
) -> str:
    """The contract ``limitations`` passage for the override rule and counts.

    ``facts`` is :func:`county_override_facts`' result; ``noun`` names a row
    (``application``, ``LCA``); ``examples`` is an optional parenthetical of
    the topic's own cases, e.g. ``"Appling, the first county on the form,
    for a Moultrie worksite"``. ``after_address`` says the rule ran only on
    the rows the street address could not settle
    (:func:`address_placement_prose` precedes this passage).
    """
    t = facts["totals"]
    lead = (
        (
            "Where the address could not settle it, DOL's own worksite county is "
            if after_address
            else "DOL's own worksite county is "
        )
        + "sometimes impossible for the worksite ZIP "
        "code - none of the ZIP's 2020 population lives in it"
        + (f" ({examples})" if examples else "")
        + ". Such a county is replaced only when the right one is certain: at "
        f"least {COUNTY_OVERRIDE_MIN_ZIP_SHARE:.0%} of the ZIP's population "
        "lives in one other county, and the worksite city is the ZIP's postal "
        "name or a Census place in that county, and not also a place or postal "
        "name in the stated county."
    )
    if t["overrides"]:
        years = ", ".join(
            f"FY{y} {v['overrides']}"
            for y, v in facts["by_year"].items()
            if v["overrides"]
        )
        moved = (
            f" {_plural(t['overrides'], f'Georgia {noun}')} "
            f"({_plural(t['override_positions_certified'], 'position')} "
            f"certified) {'was' if t['overrides'] == 1 else 'were'} moved to the "
            f"ZIP's county this way ({years}); "
            f"{'it sits' if t['overrides'] == 1 else 'they sit'} in "
            f"{_plural(t['override_zips'], 'ZIP code')}, "
            f"{t['override_zips_wholly_in_county']:,} wholly inside the new county "
            f"and {t['override_zips_99_to_100_pct']:,} at least "
            f"{COUNTY_OVERRIDE_MIN_ZIP_SHARE:.0%} inside it."
        )
    else:
        moved = f" No Georgia {noun} met that test."
    k = t["known_conflicts"]
    if not k:
        return lead + moved
    reasons = t["known_conflicts_by_reason"]
    parts = [
        (reasons.get(CONFLICT_ZIP_SPLIT, 0), "the ZIP straddles a county line"),
        (
            reasons.get(CONFLICT_CITY_NOT_CORROBORATED, 0),
            "the city does not match the ZIP (the ZIP itself may be mistyped)",
        ),
        (
            reasons.get(CONFLICT_CITY_AMBIGUOUS, 0),
            "the city lies on both sides of the county line",
        ),
    ]
    clauses = [f"in {n:,} {text}" for n, text in parts if n]
    why = (
        clauses[0]
        if len(clauses) == 1
        else ", ".join(clauses[:-1]) + " and " + clauses[-1]
    )
    return (
        lead + moved + f" Another {_plural(k, noun)} "
        f"({_plural(t['known_conflict_positions_certified'], 'position')} "
        "certified) keep a stated county that is impossible for their ZIP, "
        f"because the evidence falls short of certain: {why}. Their county may "
        "be wrong."
    )


def county_override_column_prose(facts: dict, noun: str = "application") -> str:
    """One sentence for the ``county_fips`` column description."""
    t = facts["totals"]
    return (
        "Where DOL's stated county is impossible for the worksite ZIP code (none "
        "of the ZIP's 2020 population lives there), it is replaced by the ZIP's "
        "county only when certain - at least "
        f"{COUNTY_OVERRIDE_MIN_ZIP_SHARE:.0%} of the ZIP in that county and the "
        f"city confirming the ZIP ({_plural(t['overrides'], noun)}); "
        f"{_plural(t['known_conflicts'], noun)} that fail the test keep DOL's "
        "county (see limitations)."
    )


# =============================================================================
# Certain county from the worksite street address (Census Geocoder)
# =============================================================================

#: Bronze file, one per topic beside its disclosure workbooks: the Census
#: Geocoder's answer for every distinct Georgia worksite address. Written only
#: by ``geocode_worksites.py`` (incrementally, never by a transform), then
#: checksummed in the topic's structure doc like any other bronze file.
GEOCODE_FILENAME = "census_geocoder_worksites.csv"
GEOCODER_URL = "https://geocoding.geo.census.gov/geocoder/geographies/addressbatch"
#: Current TIGER address ranges, located in 2020 Census geography (the
#: counties and tracts dimensions are 2020-vintage).
GEOCODER_BENCHMARK = "Public_AR_Current"
GEOCODER_VINTAGE = "Census2020_Current"
#: Columns of :data:`GEOCODE_FILENAME`: the request (``address_key`` and its
#: parts), the geocoder's response fields verbatim, and when it was asked.
GEOCODE_COLUMNS: list[str] = [
    "address_key",
    "geocode_id",
    "street",
    "city",
    "zip5",
    "match",
    "match_type",
    "matched_address",
    "coordinates",
    "tiger_line_id",
    "tiger_side",
    "state_fips",
    "county_fips3",
    "tract",
    "block",
    "benchmark",
    "vintage",
    "geocoded_on",
]

#: A certain address replaces DOL's county only when a second, independent
#: sign agrees DOL's county is wrong. Either the ZIP says DOL's county is
#: implausible - it holds under this share of the worksite ZIP's 2020
#: population (0 = impossible for the ZIP) -
ADDRESS_OVERRIDE_MAX_STATED_SHARE = 0.05
#: - or the geocoded point lies at least this far from DOL's county, so a small
#: placement error cannot explain the difference: the geocoder interpolates
#: along a street segment and near a county line can land on the wrong side
#: (Barwick's 1099 E Main St, 109 m inside Thomas, is in Brooks). Otherwise the
#: address alone disputes DOL's county and DOL's county is kept. Distance counts
#: only when the ADDRESS's county holds some of the worksite ZIP's 2020
#: population (or the ZIP is outside the crosswalk): a geocoder that lands on a
#: same-named street in another town is also far from DOL's county, so distance
#: alone cannot vouch for a county the ZIP rules out (2026-09-26, after
#: Eatonton's 110 Industrial Blvd landed on Gray's; it changed no other row).
ADDRESS_MIN_BOUNDARY_DISTANCE_M = 500.0

#: Addresses whose geocode is contradicted by independent records, as
#: (street as written, 5-digit ZIP) -> evidence; the street is compared after
#: :func:`records_street_core`. The address is treated as unmatched, so DOL's
#: county stands (unless :data:`ADDRESS_COUNTY_PINS` settles it) and the address
#: never places a blank county. Found by the
#: 2026-09-24 reviews. Two roads cross a county line with each county
#: numbering its own segment, so the same house number exists on both sides and
#: the geocoder, knowing one, lands kilometers inside the wrong county; the
#: third is a point placed 189 m across the line. The fourth (2026-09-26
#: h1b_wage_offers review) is a street name shared by two towns: the geocoder
#: put Eatonton's Industrial Blvd on Gray's, one county over. A 2026-09-26
#: sweep of every certain geocode in the three topics whose county holds none
#: of the worksite ZIP's population found no other such override.
ADDRESS_GEOCODE_EXCLUSIONS: dict[tuple[str, str], str] = {
    ("1080 Hudson River Church Rd", "30633"): (
        "tax-roll listings put the property in Franklin; the geocoder's point "
        "is 6.1 km inside Madison"
    ),
    ("545 Tarva Rd", "31721"): (
        "a tax-roll listing and DOL's four filings put it in Baker; the "
        "geocoder's point is 6.3 km inside Dougherty"
    ),
    ("1725 Windward Concourse", "30005"): (
        "the OSM building #1725 lies 292 m inside Forsyth and a listing gives "
        "Forsyth County; the geocoder's point is 189 m inside Fulton"
    ),
    ("1725 Windward Concourse", "30004"): "as for ZIP 30005 (same building)",
    ("110 Industrial Blvd", "31024"): (
        "a Putnam tax-roll listing (APN prefix 13237) gives a 327,128 sq ft "
        "building on 19.81 acres zoned I-2 City of Eatonton, the Eatonton-Putnam "
        "chamber directory lists the plant there, DOL's six filings say Putnam, "
        "and ZIP 31024 is 100% Putnam; the geocoder's point is on the Industrial "
        "Blvd in Gray (ZIP 31032), 17.0 km inside Jones"
    ),
}

#: Addresses where independent property records confirm the geocoded county,
#: as (street as written, 5-digit ZIP) -> (county FIPS, evidence), the street
#: compared after :func:`records_street_core`. A disputed
#: row there - the address alone contradicting a DOL county the ZIP makes
#: plausible, within 500 m of it - takes the address's county: the records are
#: the second sign. Only address-specific records count (parcels, address-
#: tagged OpenStreetMap buildings, inspection records), never road geometry,
#: which shares the geocoder's TIGER source. The recorded county must equal
#: the geocoded one or the run stops. From the 2026-09-24 H-1B reviews; the
#: three ZIP 30337 airport-area sites from the 2026-09-26 sweep (Clayton holds
#: none of 30337's residents - the airport side of the ZIP - so DOL's Fulton
#: looked plausible and was kept until Clayton's own records settled it).
ADDRESS_GEOCODE_CONFIRMATIONS: dict[tuple[str, str], tuple[str, str]] = {
    ("4080 McGinnis Ferry Rd", "30005"): (
        "13117",
        "Forsyth tax parcel APN 13117-044 289; OSM building #4080 141 m inside Forsyth",
    ),
    ("4500 McGinnis Ferry Rd", "30005"): (
        "13117",
        "OSM building #4500 278 m inside Forsyth",
    ),
    ("3295 River Exchange Dr", "30092"): (
        "13121",
        "OSM building #3295 165 m inside Fulton",
    ),
    ("1015 Windward Ridge Pkwy", "30005"): (
        "13117",
        "OSM building #1015 185 m inside Forsyth",
    ),
    ("1525 Windward Concourse", "30005"): (
        "13121",
        "Georgia DPH inspection record places it in Fulton",
    ),
    ("1650 Union Hill Rd", "30005"): (
        "13121",
        "OSM building #1650 430 m inside Fulton",
    ),
    ("1025 Lenox Park Blvd NE", "30319"): (
        "13089",
        "OSM building #1025 115 m inside DeKalb",
    ),
    ("2180 Lake Blvd NE", "30319"): (
        "13089",
        "OSM building #2180 61-197 m inside DeKalb",
    ),
    ("1200 Tradeport Blvd", "30354"): (
        "13063",
        "Clayton County parcel 13-0012A-00G-009",
    ),
    ("3980 Tradeport Blvd", "30354"): (
        "13063",
        "Clayton County parcel 13-0012A-00G-009",
    ),
    ("2077 Convention Center Concourse", "30337"): (
        "13063",
        "Clayton County parcel 13006C C001 and its Clayton address point",
    ),
    ("4820 Massachusetts Blvd", "30337"): (
        "13063",
        "Clayton County parcel 13059A D002 and its Clayton address point",
    ),
    ("4849 Massachusetts Blvd", "30337"): (
        "13063",
        "Clayton County parcel 13059A A004 and its Clayton address point",
    ),
}

#: Addresses the geocoder cannot match (or matches in a county records
#: contradict: :data:`ADDRESS_GEOCODE_EXCLUSIONS`) whose county the county's own
#: property records settle, as (street as written, 5-digit ZIP) -> (county FIPS,
#: evidence). The street is compared after :func:`records_street_core`
#: (:func:`street_core`, with ``MC GINNIS`` read as ``MCGINNIS`` and a leading
#: employer name skipped), so one entry covers every suite and spelling that
#: folds to it; a spelling that folds elsewhere (a typo'd ZIP, a missing
#: street type) needs its own entry. Without a certain geocode an address keeps
#: DOL's county (a blank one takes the ZIP's dominant county), and DOL's filings
#: for one busy office building can name three counties. A pinned address is
#: settled at the recorded county whatever DOL wrote: it fills a blank county
#: (``placed``), confirms an equal one (``confirmed``) or replaces a different
#: one (``overridden``), with reason :data:`ADDRESS_PINNED`. Only the county's
#: own parcel or address-point records count, and the neighbouring counties'
#: records must hold no such address (checked for every entry). Should the
#: geocoder later match a pinned address with certainty, it must land in the
#: recorded county (the pin then acts as a confirmation) or the run stops.
#:
#: From the 2026-09-26 h1b_lca_secondary_worksites review (Fix 3: 5400 Laurel
#: Springs Pkwy, 6110 McFarland Station Dr) and a sweep, the same day, of every
#: Georgia worksite in the H-1B, H-2A and H-2B topics with no certain geocode
#: whose DOL filings place it in more than one county with at least 5 rows
#: outside its most common county (plus a few smaller ones at the same
#: complexes; 6495 Shiloh Rd from the focused review of this change, once
#: :func:`records_street_core` let its employer-prefixed spellings meet the
#: criterion). Records read 2026-09-26 from Forsyth's Tax_Parcel and
#: Site_Addresses services (geo.forsythco.com), Fulton's Tax_Parcels
#: (gismaps.fultoncountyga.gov), Gwinnett's Property_and_Tax tax master
#: (services3.arcgis.com, county open data), DeKalb's Parcels
#: (dcgis.dekalbcountyga.gov) and Cobb's taxassessorsdaily
#: (gis.cobbcounty.gov). Parcel IDs as each county writes them.
_FORSYTH, _FULTON, _GWINNETT = "13117", "13121", "13135"
_DEKALB, _COBB = "13089", "13067"
_LAUREL = (
    "72 Forsyth tax parcels 138 299-138 578 at 5400 Laurel Springs Pkwy ('Gates "
    "At Laurel Springs' office condos; 138 299, the common elements, is written "
    "5400 Laurel Springs Dr) and 23 Forsyth address points (Suwanee 30024); no "
    "Laurel Springs Pkwy in Fulton's or Gwinnett's parcels"
)
_MCFARLAND_STATION = (
    "23 Forsyth office-condo tax parcels 019 624-019 678 at 6110 McFarland "
    "Station Dr and 11 Forsyth address points (BLDG 100-1100, Alpharetta 30004); "
    "no McFarland street in Fulton's or Gwinnett's parcels"
)
_MCGINNIS_VILLAGE = (
    "Forsyth tax parcels 090 016-090 297 ('Mcginnis Ferry Village' office "
    "condos at 5440-5490 McGinnis Village Pl); no McGinnis Village Pl in "
    "Fulton's parcels"
)
_DEERFIELD = (
    "Forsyth tax parcels 021 665 and 021 756 (Deerfield Crossing, an apartment "
    "complex) and 200 Forsyth address points (Alpharetta 30004); no 910 "
    "Deerfield in Fulton's or Gwinnett's parcels"
)
_PERIMETER = (
    "no {n} on any Perimeter Center street in DeKalb's parcels (DeKalb's "
    "Perimeter Center W parcels run 115-1040, then 1212)"
)
_PDR = (
    "Fulton tax parcels 17 001800090161 / 090187 (6205 Peachtree Dunwoody Rd "
    "BLDG A / B); none in DeKalb's parcels"
)
_MUSCOGEE = "13215"
_TOWN_SQUARE = (
    "Forsyth site address 6655 Town Sq, Alpharetta 30005 on tax parcel 043 084 "
    "(Halcyon Village Center); no 6655 Town in Fulton's parcels or address points"
)
_WESTSIDE = (
    "Fulton address point 2900 Westside Pkwy, Alpharetta 30004, on tax parcel "
    "22 529011850338; none in Forsyth's or Cobb's parcels"
)
_TECHNOLOGY_PKWY_S = (
    "Gwinnett tax parcel 6285 057, written 40 Innovation Dr (Peachtree Corners "
    "renamed Technology Parkway South to Innovation Drive); no 40 Technology or "
    "40 Innovation in Fulton's or DeKalb's parcels. The spellings without S fold "
    "to the same key; Gwinnett's Technology Pkwy runs 105-475 (no 40)"
)
_WYNNTON = (
    "Columbus tax parcel 184 023 014 (1932 Wynnton Rd, owner American Family Life "
    "Assurance) and its address point (ZIP 31906), 2.95 km inside Muscogee; 31999 "
    "is Aflac's own ZIP"
)
# From the 2026-09-27 follow-up of the h1b_lca_positions and h2a_certifications
# reviews. Records read that day from Clayton's Tyler_Basemap address points and
# parcel polygons (gis.claytoncountyga.gov FeatureServer/14 and /17), Fulton's
# address labels and tax parcels (gismaps.fultoncountyga.gov PropertyMapViewer
# MapServer/8 and /11), and Coffee's and Atkinson's address points, parcels and
# roads on the Southern Georgia Regional Commission's county GIS (sgrcmaps.com).
_CLAYTON, _COFFEE = "13063", "13069"
_SULLIVAN = (
    "Clayton address point 1465 Sullivan Rd, Atlanta (ID 288186; its ZIP field "
    "reads 30303) on tax parcel 13009 009001A (City of Atlanta airport land, site "
    "4300 S Cargo Dr 30337), 2.06 km inside Clayton; 1475 and 1475B Sullivan Rd "
    "are on the same parcel. DOL's B suffix is not in the record. Fulton's "
    "Sullivan Rd parcels and address points run 2144-2888 (no 1465)"
)
_OVEDA_FUSSELL = (
    "Coffee address point 754 Oveda Fussell Rd, Willacoochee, on tax parcel "
    "0001 002 (754 Oveda Fussell Rd, ZIP 31650, 147 ac, zoned AG), 4.26 km inside "
    "Coffee. DOL wrote Russell for Fussell: the same filing's Addendum B "
    "employment record gives 754 OVEDA FUSSELL RD, and neither TIGER nor OSM has "
    "an Oveda Russell road anywhere in Georgia (Oveda Fussell Rd is the only "
    "Oveda road). Atkinson's address points, parcels and roads carry no Oveda "
    "road; its Russell Rd (Axson 31624) has no 754, and its only 754 is 754 Hwy "
    "221, Pearson"
)
ADDRESS_COUNTY_PINS: dict[tuple[str, str], tuple[str, str]] = {
    # Forsyth
    ("5400 Laurel Springs Pkwy", "30024"): (_FORSYTH, _LAUREL),
    ("5400 Laurel Springs", "30024"): (_FORSYTH, _LAUREL),
    ("5400 Laurel Springs Pkwy", "30040"): (_FORSYTH, _LAUREL + " (ZIP typo)"),
    ("6110 McFarland Station Dr", "30004"): (_FORSYTH, _MCFARLAND_STATION),
    ("6110 McFarland Station Dr", "30028"): (
        _FORSYTH,
        _MCFARLAND_STATION + " (ZIP typo)",
    ),
    **{
        (f"{n} McGinnis Village Pl", "30005"): (_FORSYTH, _MCGINNIS_VILLAGE)
        for n in (5440, 5445, 5450, 5455, 5460, 5470, 5480, 5490)
    },
    ("5460 McGinnis Village Pl", "30004"): (_FORSYTH, _MCGINNIS_VILLAGE),
    ("5490 McGinnis Village Pl", "30004"): (_FORSYTH, _MCGINNIS_VILLAGE),
    ("910 Deerfield Crossing Dr", "30004"): (_FORSYTH, _DEERFIELD),
    ("910 Deerfield Crossing", "30004"): (_FORSYTH, _DEERFIELD),
    ("910 Deerfield Crossing Dr", "30005"): (_FORSYTH, _DEERFIELD + " (ZIP typo)"),
    ("1725 Windward Concourse", "30005"): (
        _FORSYTH,
        "Forsyth tax parcel 044 019 (office); none in Fulton's parcels "
        "(see ADDRESS_GEOCODE_EXCLUSIONS)",
    ),
    ("1725 Windward Concourse", "30004"): (_FORSYTH, "as for ZIP 30005"),
    ("1865 McFarland Pkwy", "30005"): (
        _FORSYTH,
        "Forsyth tax parcel 066 001 (flex); no McFarland street in Fulton's parcels",
    ),
    ("6495 Shiloh Rd", "30005"): (
        _FORSYTH,
        "Forsyth office-condo tax parcels 065 055-065 063 and a Forsyth address "
        "point (Alpharetta 30005); none in Fulton's parcels. The geocoder matches "
        "the plain spelling in Forsyth; the pin carries the employer-prefixed ones",
    ),
    # Fulton
    ("5985 State Bridge Rd", "30097"): (
        _FULTON,
        "Fulton tax parcel 11 095000340494; none in Gwinnett's or Forsyth's parcels",
    ),
    ("5985 State Bridge", "30097"): (_FULTON, "as for 5985 State Bridge Rd"),
    ("5955 State Bridge Rd", "30097"): (
        _FULTON,
        "Fulton tax parcel 11 095000340452; none in Gwinnett's parcels",
    ),
    ("1155 Perimeter Center W", "30338"): (
        _FULTON,
        "Fulton tax parcel 17 0019 LL1358; " + _PERIMETER.format(n=1155),
    ),
    ("1155 Perimeter Center W", "30328"): (_FULTON, "as for ZIP 30338"),
    ("1117 Perimeter Center W", "30338"): (
        _FULTON,
        "Fulton tax parcel 17 0019 LL1119; " + _PERIMETER.format(n=1117),
    ),
    ("1117 Perimeter Center W", "30328"): (_FULTON, "as for ZIP 30338"),
    ("6205-A Peachtree Dunwoody Rd", "30338"): (_FULTON, _PDR),
    ("6205-B Peachtree Dunwoody Rd", "30338"): (_FULTON, _PDR),
    ("6205-B Peachtree Dunwoody Rd", "30328"): (_FULTON, _PDR),
    ("1201 West Peachtree Street, One Atlantic Center", "30309"): (
        _FULTON,
        "Fulton tax parcel 17 010600011053 (1201 West Peachtree St NW); none in "
        "Cobb's parcels",
    ),
    ("3 Edison Dr", "30022"): (
        _FULTON,
        "Fulton tax parcel 21 550011761400 (3 Edison Dr); none in Forsyth's parcels",
    ),
    # Gwinnett
    ("3079 Premiere Pkwy", "30097"): (
        _GWINNETT,
        "Gwinnett tax parcel 7157 021 (office warehouse); none in Fulton's parcels",
    ),
    ("3079 Premiere Pkwy", "30096"): (_GWINNETT, "as for ZIP 30097"),
    # DeKalb
    ("2 Ravinia Dr", "30346"): (
        _DEKALB,
        "DeKalb tax parcel 18 347 01 034; no Ravinia in Fulton's or Cobb's parcels",
    ),
    ("1 Ravinia Pkwy NE", "30346"): (
        _DEKALB,
        "DeKalb tax parcel 18 347 01 048 (1 Ravinia Parkway); no Ravinia in "
        "Fulton's parcels",
    ),
    ("1600 Clifton Rd", "30329"): (
        _DEKALB,
        "DeKalb tax parcel 18 058 03 013 (United States of America: the CDC); "
        "none in Fulton's parcels",
    ),
    ("1600 Clifton Rd", "30333"): (_DEKALB, "as for ZIP 30329 (the CDC's own ZIP)"),
    # From the 2026-09-26 landmark sweep (below, ADDRESS_SITE_PINS): these
    # have a county record under the address itself.
    ("6655 Town Square", "30005"): (_FORSYTH, _TOWN_SQUARE),
    ("6655 Town Square", "30004"): (_FORSYTH, _TOWN_SQUARE + " (ZIP typo)"),
    ("6655 Town Square", "30009"): (_FORSYTH, _TOWN_SQUARE + " (ZIP typo)"),
    ("6655 Town Square", "30055"): (_FORSYTH, _TOWN_SQUARE + " (ZIP typo)"),
    ("6655 Townsquare", "30005"): (_FORSYTH, _TOWN_SQUARE),
    ("6655 Town Sqaure", "30005"): (_FORSYTH, _TOWN_SQUARE),
    ("6655 Town Squre", "30005"): (_FORSYTH, _TOWN_SQUARE),
    **{
        (street, "30004"): (_FULTON, _WESTSIDE)
        for street in (
            "2900 Westside Pkwy",
            "2900 West Side Pkwy",
            "2900 Westside Parkwy",
            "2900 Westside Pkway",
            "2900 Westside Pwky",
            "2900 Westsise Pkwy",
            "2900 Westwide Pkwy",
        )
    },
    ("2900 Westside Pkwy", "30008"): (_FULTON, _WESTSIDE + " (ZIP typo)"),
    ("2900 Westside Pkwy", "30041"): (_FULTON, _WESTSIDE + " (ZIP typo)"),
    ("1001 Garden View Dr NE", "30319"): (
        _FULTON,
        "Fulton address point 1001 Garden View Dr NE, Atlanta 30319, on tax "
        "parcel 17 0009 LL0121 (1020 Lenox Park Blvd NE, the MAA Gardens "
        "apartments); DeKalb's only Garden View Dr is in Stone Mountain (30083)",
    ),
    ("40 Technology Pkwy S", "30092"): (_GWINNETT, _TECHNOLOGY_PKWY_S),
    ("40 Technology Park S", "30092"): (_GWINNETT, _TECHNOLOGY_PKWY_S),
    ("1932 Wynnton Rd", "31999"): (_MUSCOGEE, _WYNNTON),
    ("1932 Wynton Rd", "31999"): (_MUSCOGEE, _WYNNTON),
    # Clayton. "1465B" keeps its own key (the geocoder's certain Clayton match,
    # which the pin confirms); "1465-B" covers "1465 B Sullivan Rd/Road".
    ("1465B Sullivan Road", "30337"): (_CLAYTON, _SULLIVAN),
    ("1465-B Sullivan Road", "30337"): (_CLAYTON, _SULLIVAN),
    # Coffee
    ("754 Oveda Russell Rd", "31650"): (_COFFEE, _OVEDA_FUSSELL),
    # Cobb
    ("4200 Wildwood Pkwy", "30339"): (
        _COBB,
        "Cobb tax parcel 17100500020; none in Fulton's parcels",
    ),
    ("3101 Towercreek Pkwy", "30339"): (
        _COBB,
        "Cobb tax parcel 17101100040 (3101 Tower Creek Pkwy); none in Fulton's parcels",
    ),
    ("740 Battery Ave SE", "30339"): (
        _COBB,
        "Cobb tax parcel 17091600200; none in Fulton's parcels",
    ),
}

#: How a landmark site's county parcel was found (:class:`SiteParcel`).
FOUND_BY_OWNER = "owner_name"
FOUND_BY_MAP_LOCATION = "map_location"
SITE_FOUND_BY = (FOUND_BY_OWNER, FOUND_BY_MAP_LOCATION)


@dataclass(frozen=True)
class SiteParcel:
    """The evidence for one :data:`ADDRESS_SITE_PINS` entry.

    ``county`` is the 5-digit county FIPS; ``parcel`` the county's parcel
    ID(s) as the county writes them (with the site and owner it records);
    ``layer`` the county GIS layer queried and how; ``found_by`` which of
    :data:`SITE_FOUND_BY` located the parcel (the owner's name, or a point or
    footprint at the site's map location); ``corroboration`` the independent
    source that places the site in the same county.
    """

    county: str
    parcel: str
    layer: str
    found_by: tuple[str, ...]
    corroboration: str


#: Landmark worksites whose county parcel exists but is not indexed under the
#: street text DOL used, as (street as written, 5-digit ZIP) ->
#: :class:`SiteParcel`, the street compared after :func:`records_street_core`.
#: The second evidence standard beside :data:`ADDRESS_COUNTY_PINS` (which needs
#: a county parcel or address point found UNDER THE ADDRESS): here the county's
#: own parcel is found by OWNER NAME or by MAP LOCATION (a point or footprint at
#: the site), its parcel ID and the layer queried are recorded, and the county
#: is corroborated by at least one independent source (the employer's published
#: address, a permit, a building listing). Nominatim house-number hits never
#: count: its US house numbers are Census-interpolated, not independent. A site
#: pin settles an address exactly as an address pin does (same statuses, same
#: drift stop against a certain geocode); its rows carry reason
#: :data:`ADDRESS_SITE_PINNED` so every count keeps the two standards apart. A
#: ZIP typo of the same street needs its own entry, as for address pins.
#: From the 2026-09-26 landmark sweep; parcels read that day from Bartow's
#: BartowLand services (bartowgis.org), Fulton's Tax_Parcels and address points
#: (gismaps.fultoncountyga.gov, services1.arcgis.com) and DeKalb's Parcels
#: (dcgis.dekalbcountyga.gov).
_QCELLS = SiteParcel(
    "13015",
    "C123-0001-002 (site 751 Great Valley Pkwy, White; owners Bartow Cartersville "
    "JDA and Hanwha Q Cells Georgia Inc; 375.69 ac)",
    "Bartow BartowLand parcels (FeatureServer/2) by owner, and by map location: "
    "Bartow's address point 100 QCells Pkwy, White 30184 (FeatureServer/0) lies "
    "in the parcel",
    (FOUND_BY_OWNER, FOUND_BY_MAP_LOCATION),
    "Georgia Department of Economic Development (2023 release): the Qcells plant "
    "is in the Highland 75 park in Bartow County (Cass-White Rd and Great Valley "
    "Pkwy, White 30184). DOL read the city of White as White County, which holds "
    "none of ZIP 30184",
)
_CNN_CENTER = SiteParcel(
    _FULTON,
    "14 007800100485 (190 Marietta St NW; owner RREF IV P CP III Marietta St "
    "LLC); CNN-owned units 14 007800100642, 14 007800100675 and 14 007800100725",
    "Fulton Tax_Parcels at the CNN Center's coordinates (Fulton's address point "
    "190 Marietta St NW carries the same parcel ID), and by owner CNN",
    (FOUND_BY_MAP_LOCATION, FOUND_BY_OWNER),
    "Central Atlanta Progress (downtownatlantainc.com): The Center, formerly CNN "
    "Center, is at 190 Marietta St NW, Atlanta 30303; Cobb's parcels hold no CNN "
    "Center, 190 Marietta St or CNN-owned parcel",
)
_OMNI_CNN_CENTER = SiteParcel(
    _FULTON,
    "14 007800100501 (190 Marietta St) and 14 007800060762 (220 Marietta St NW), "
    "owner TOJV LLC",
    "Fulton Tax_Parcels within 80 m of the hotel's mapped footprint (every "
    "parcel within 80 m is Fulton's; the site is 4.2 km inside Fulton)",
    (FOUND_BY_MAP_LOCATION,),
    "Omni Hotels (omnihotels.com): the Omni Atlanta Hotel at CNN Center "
    "(100 CNN Center NW) is at 190 Marietta St NW, Atlanta 30303",
)
_EMORY_HOSPITAL = SiteParcel(
    _DEKALB,
    "18 053 01 001 and 18 053 01 002 (owner Emory University)",
    "DeKalb Parcels by map location: the hospital's mapped footprint centres in "
    "18 053 01 001, and Fulton's own address point for 1364 Clifton Rd NE "
    "(which carries no parcel ID) lies in 18 053 01 002; no Fulton parcel within "
    "200 m",
    (FOUND_BY_MAP_LOCATION, FOUND_BY_OWNER),
    "Emory Healthcare (emoryhealthcare.org): Emory University Hospital, 1364 "
    "Clifton Rd NE, Atlanta 30322, on the Emory campus in DeKalb County",
)
ADDRESS_SITE_PINS: dict[tuple[str, str], SiteParcel] = {
    ("100 Qcells Pkwy", "30184"): _QCELLS,
    ("100 Q Cells Pkwy", "30184"): _QCELLS,
    ("100 Qcell Pkwy", "30184"): _QCELLS,
    ("1 CNN Center", "30303"): _CNN_CENTER,
    ("100 CNN Center", "30303"): _OMNI_CNN_CENTER,
    ("100 CNN Center NW", "30313"): _OMNI_CNN_CENTER,
    ("1364 Clifton Rd NE", "30322"): _EMORY_HOSPITAL,
    # ZIP typos: no other 1364 Clifton Rd in DeKalb's or Fulton's records.
    ("1364 Clifton Rd NE", "30303"): _EMORY_HOSPITAL,
    ("1364 Clifton Rd NE", "30307"): _EMORY_HOSPITAL,
    ("1364 Clifton Rd NE", "30308"): _EMORY_HOSPITAL,
}

#: 2020 Census county boundaries for Georgia (TIGER/Line, full resolution),
#: bronze beside each topic's geocode file; the distance test reads it.
COUNTY_BOUNDARIES_FILENAME = "tl_2020_13_county20.zip"
COUNTY_BOUNDARIES_URL = (
    "https://www2.census.gov/geo/tiger/TIGER2020PL/STATE/13_GEORGIA/13/"
    + COUNTY_BOUNDARIES_FILENAME
)

# place_by_certain_address statuses: what the address did to DOL's county.
ADDRESS_OVERRIDDEN = "overridden"  # address + a second sign: the address's county
ADDRESS_PLACED = "placed"  # DOL left the county blank: the address's fills it
ADDRESS_CONFIRMED = "confirmed"  # the address's county is DOL's
ADDRESS_DISPUTED = "disputed"  # the address alone disagrees: DOL's county kept
ADDRESS_UNCERTAIN = "uncertain"  # no certain match: DOL's county stands

# ...and why (certain: how it matched; uncertain: the first failed test).
ADDRESS_EXACT = "exact_match"
ADDRESS_STREET_VERIFIED = "house_number_and_street_verified"
ADDRESS_NO_ADDRESS = "no_usable_address"
ADDRESS_NO_MATCH = "no_match"
ADDRESS_ZIP_DIFFERS = "matched_zip_differs"
ADDRESS_STREET_DIFFERS = "matched_street_differs"
ADDRESS_OUTSIDE_GEORGIA = "matched_outside_georgia"
ADDRESS_EXCLUDED = "geocode_contradicted_by_records"
ADDRESS_RECORDS_CONFIRM = "geocode_confirmed_by_records"
#: No certain geocode (none, or one :data:`ADDRESS_GEOCODE_EXCLUSIONS` sets
#: aside), but the county's property records settle the county
#: (:data:`ADDRESS_COUNTY_PINS`): the pinned county is used.
ADDRESS_PINNED = "county_pinned_by_property_records"
#: ... or a landmark site's county parcel found by owner name or map location
#: (:data:`ADDRESS_SITE_PINS`): the pinned county is used.
ADDRESS_SITE_PINNED = "county_pinned_by_site_parcel"
ADDRESS_PIN_REASONS = (ADDRESS_PINNED, ADDRESS_SITE_PINNED)
#: Same house number and street but a different quadrant (DOL's ``NW`` for the
#: geocoder's ``SE``): usually DOL's typo, sometimes a different street. Such a
#: match may override DOL's county only with the ZIP test; it never confirms,
#: places, or overrides on distance.
ADDRESS_QUADRANT_DIFFERS = "house_number_and_street_verified_quadrant_differs"
ADDRESS_CERTAIN_REASONS = (ADDRESS_EXACT, ADDRESS_STREET_VERIFIED)

# ...and, for an override, which second sign agreed.
CORROBORATED_BY_ZIP = "zip_share"
CORROBORATED_BY_DISTANCE = "distance_from_dol_county"
CORROBORATED_BY_BOTH = "zip_share_and_distance_from_dol_county"
CORROBORATED_BY_RECORDS = "property_records"
#: An overridden pin: the records alone (there is no geocode to corroborate).
CORROBORATED_BY_PIN = "property_records_pin"
#: An overridden site pin: the site parcel and its independent source.
CORROBORATED_BY_SITE_PIN = "site_parcel_pin"


class MissingGeocodeError(ValueError):
    """A Georgia worksite address has no row in the topic's geocode file."""


def _address_text_expr(col: str | pl.Expr) -> pl.Expr:
    """Upper-case, delimiter-safe, whitespace-collapsed text; blank -> NULL."""
    expr = pl.col(col) if isinstance(col, str) else col
    s = (
        expr.cast(pl.Utf8)
        .str.to_uppercase()
        .str.replace_all(r'[,"|\r\n\t]', " ")
        .str.replace_all(r"\s+", " ")
        .str.strip_chars()
    )
    return pl.when(s == "").then(None).otherwise(s)


def worksite_address_parts(
    df: pl.DataFrame, street_col: str, city_col: str, zip_col: str
) -> pl.DataFrame:
    """``address_key``, ``street``, ``city``, ``zip5`` for each row of ``df``.

    The key is ``STREET|CITY|ZIP5`` after :func:`_address_text_expr` (city may
    be blank), the street as sent to the geocoder (:func:`geocoder_street`:
    read from its house number on where DOL wrote a name, a unit or a run-in
    number before it); it is NULL where the street or a 5-digit ZIP is
    missing, since the geocoder cannot place those. Row count and order are
    preserved.
    """
    written = df.select(_address_text_expr(street_col).alias("s")).get_column("s")
    distinct = written.drop_nulls().unique().to_list()
    street = pl.lit(written).replace_strict(
        distinct, [geocoder_street(s) for s in distinct], default=None
    )
    city = _address_text_expr(city_col)
    zip5 = normalize_zip5_expr(zip_col)
    return df.select(
        pl.when(street.is_not_null() & zip5.is_not_null())
        .then(pl.concat_str([street, city.fill_null(""), zip5], separator="|"))
        .alias("address_key"),
        street.alias("street"),
        city.alias("city"),
        zip5.alias("zip5"),
    )


# Street-name spellings folded before an input street is compared with the
# geocoder's matched street (USPS Publication 28 abbreviations and ordinals).
_STREET_WORDS: dict[str, str] = {
    "STREET": "ST",
    "STR": "ST",
    "ROAD": "RD",
    "DRIVE": "DR",
    "DRV": "DR",
    "AVENUE": "AVE",
    "AV": "AVE",
    "AVN": "AVE",
    "BOULEVARD": "BLVD",
    "BLV": "BLVD",
    "PARKWAY": "PKWY",
    "PKY": "PKWY",
    "PKW": "PKWY",
    "HIGHWAY": "HWY",
    "HWAY": "HWY",
    "LANE": "LN",
    "COURT": "CT",
    "CIRCLE": "CIR",
    "PLACE": "PL",
    "TERRACE": "TER",
    "TRAIL": "TRL",
    "EXPRESSWAY": "EXPY",
    "FREEWAY": "FWY",
    "SQUARE": "SQ",
    "CENTER": "CTR",
    "CROSSING": "XING",
    "POINT": "PT",
    "PLAZA": "PLZ",
    "RIDGE": "RDG",
    "ROUTE": "RTE",
    "MOUNT": "MT",
    "MOUNTAIN": "MTN",
    "SAINT": "ST",
    "FORT": "FT",
    "COVE": "CV",
    "NORTH": "N",
    "SOUTH": "S",
    "EAST": "E",
    "WEST": "W",
    "NORTHEAST": "NE",
    "NORTHWEST": "NW",
    "SOUTHEAST": "SE",
    "SOUTHWEST": "SW",
    "FIRST": "1ST",
    "SECOND": "2ND",
    "THIRD": "3RD",
    "FOURTH": "4TH",
    "FIFTH": "5TH",
    "SIXTH": "6TH",
    "SEVENTH": "7TH",
    "EIGHTH": "8TH",
    "NINTH": "9TH",
    "TENTH": "10TH",
}
_DIRECTIONALS = frozenset({"N", "S", "E", "W", "NE", "NW", "SE", "SW"})
# A unit designator ends the street once the house number and a street word are
# read ("... BLVD SE STE 700" -> "... BLVD SE"); before the street name it opens
# a unit block with its value ("SUITE 200 1105 LAKEWOOD PKWY", "551 APT G
# NORTH RIDGE RD"). USPS Publication 28's secondary unit designators as DOL's
# Georgia streets spell them (APARTMENT, FLR, FLOORS and SUITES added
# 2026-09-26 from the bronze).
_UNIT_WORDS = frozenset(
    {
        "STE",
        "SUITE",
        "SUITES",
        "BLDG",
        "BUILDING",
        "UNIT",
        "APT",
        "APARTMENT",
        "FL",
        "FLR",
        "FLOOR",
        "FLOORS",
        "RM",
        "ROOM",
        "DEPT",
        "PMB",
        "LOT",
        "SPC",
        "SPACE",
        "OFC",
        "OFFICE",
    }
)
# A floor's ordinal belongs to the unit: "... ST NW 23RD FLOOR" -> "... ST NW".
_FLOOR_WORDS = frozenset({"FL", "FLR", "FLOOR", "FLOORS"})


_NUMBER = re.compile(r"^\d+[A-Z]?$")
# Georgia state routes are spelled every way (GA-52, SR 33, Hwy 91, State Hwy
# 376); the geocoder writes STATE RTE n. US routes: US HWY n.
_STATE_ROUTE_PREFIXES = (
    ("STATE", "RTE"),
    ("STATE", "HWY"),
    ("GA", "HWY"),
    ("GA", "RTE"),
    ("GEORGIA", "HWY"),
    ("GA",),
    ("SR",),
)
_US_ROUTE_PREFIXES = (("US", "HWY"), ("US", "RTE"), ("U", "S", "HWY"), ("US",))
_QUADRANT_PAIRS = {
    ("N", "E"): "NE",
    ("N", "W"): "NW",
    ("S", "E"): "SE",
    ("S", "W"): "SW",
}


def _canonical_highways(words: list[str]) -> list[str]:
    """``GA 52`` / ``SR 52`` / ``STATE HWY 52`` -> ``STATE RTE 52``; ``US 82``
    -> ``US HWY 82``; a bare ``HWY 82`` stays (it may be either)."""
    out: list[str] = []
    i = 0
    while i < len(words):
        for prefixes, canon in (
            (_STATE_ROUTE_PREFIXES, ["STATE", "RTE"]),
            (_US_ROUTE_PREFIXES, ["US", "HWY"]),
        ):
            hit = next(
                (
                    pre
                    for pre in prefixes
                    if tuple(words[i : i + len(pre)]) == pre
                    and i + len(pre) < len(words)
                    and _NUMBER.match(words[i + len(pre)])
                ),
                None,
            )
            if hit:
                out += [*canon, words[i + len(hit)]]
                i += len(hit) + 1
                break
        else:
            out.append(words[i])
            i += 1
    return out


def _bare_highway_equivalent(a: str, b: str) -> bool:
    """``HWY 376`` on one side, ``STATE RTE 376`` or ``US HWY 376`` on the other."""

    def relax(core: str) -> str:
        return re.sub(r"\b(?:STATE RTE|US HWY) (\d+[A-Z]?)\b", r"HWY \1", core)

    def bare(core: str) -> bool:
        return re.search(r"(?<!US )\bHWY \d", core) is not None

    return (bare(a) or bare(b)) and relax(a) == relax(b)


# At most six digits (leading zeros aside: "04305" is 4305), not zero, with an
# optional unit letter ("1036A").
_HOUSE_NUMBER = re.compile(r"^0*[1-9]\d{0,5}[A-Z]?$")
_ORDINAL = re.compile(r"^\d+(?:ST|ND|RD|TH)$")
# A house number run into the next word ("1001WINDWARD", "740W PEACHTREE");
# ordinals ("10TH"), unit letters ("1036A") and letter-O typos for zeros
# ("16OO PEACHTREE", "1OO TECHNOLOGY") stay whole.
_GLUED_NUMBER = re.compile(r"(?<![\w-])(?<!\d )(\d+)((?!O)[A-Z]{2,}|[NSEW](?=\s))\b")
# A unit designator run into its value ("STE1000", DOL's "STE.1000").
_GLUED_UNIT = re.compile(r"\b(STE|SUITE|APT|UNIT|BLDG|FL|FLR|RM)(\d+[A-Z]?)\b")
# A list-item number before the house number: "1. 5565 GLENRIDGE CONN".
_LIST_MARKER = re.compile(r"^\s*\d{1,2}[.)]\s+(?=\d)")
# A unit value written with a hyphen stays one value: "SUITE 100-301".
_HYPHENATED_UNIT = re.compile(
    r"(\b(?:STE|SUITE|APT|UNIT|BLDG|BUILDING|FL|FLR|FLOOR|RM|ROOM)\s*|#\s*)"
    r"([A-Z0-9]+)-([A-Z0-9]+)\b"
)
# An ordinal written apart from its number: "5 TH ST" -> "5TH ST".
_SPLIT_ORDINAL = re.compile(r"\b(\d+) (TH|ND|RD)\b")
# Coordinates end the street line: 31°09'11.7''N, 31.582036 -82.253635,
# 31.10.18N 82.43.15W.
_COORDINATES = re.compile(
    r"-?\d+(?:\.\d+)?\s*[\u00b0\u00ba\u221e]|-?\d+\.\d{3,}"
    r"|\b\d{1,3}\.\d{1,2}\.\d{1,2}(?!\d)"
)
# A street type after a bare number makes it a numbered street's name
# ("1235 15 STREET"): the house number is the number before it. Route words
# (HWY), MT, FT and the like never make one ("21 1435 HWY 54", "1000 1098 MT
# MORIAH RD").
_STREET_TYPES = frozenset(
    {
        *("ST", "STREET", "STR", "RD", "ROAD", "DR", "DRIVE", "DRV"),
        *("AVE", "AVENUE", "AV", "AVN", "BLVD", "BOULEVARD", "BLV"),
        *("PKWY", "PARKWAY", "PKY", "PKW", "LN", "LANE", "CT", "COURT"),
        *("CIR", "CIRCLE", "PL", "PLACE", "TER", "TERRACE", "TRL", "TRAIL"),
        *("WAY", "SQ", "SQUARE", "CV", "COVE"),
    }
)
# Words that join a list or range of house numbers ("1525 AND 1505 WINDWARD
# CONCOURSE", "100 TO 200 MAIN ST"): the run is read whole, so it is ambiguous.
_NUMBER_JOINERS = frozenset({"AND", "TO", "THRU", "THROUGH"})
# The value a unit designator carries: "200", "G", "A1", "12B".
_UNIT_VALUE = re.compile(r"^(?:[A-Z]|[A-Z]?\d+[A-Z]?)$")
# A leading name ending in one of these is an organization, read past to the
# house number after it ("3H SYSTEMS LLC 5400 LAUREL SPRINGS PKWY").
_NAME_SUFFIXES = frozenset(
    {"LLC", "INC", "LLP", "PLLC", "LTD", "CORP", "CORPORATION", "COMPANY"}
)
# A leading name holding one of these words locates the worksite relative to
# another address (NEAR, OFF, 2 MILES FROM, CORNER OF) or names a mailing one
# (PO BOX, C/O): the house number after it is not the worksite's.
_ELSEWHERE_WORDS = frozenset(
    {
        "NEAR",
        "OFF",
        "BEHIND",
        "ACROSS",
        "BETWEEN",
        "ADJACENT",
        "NEXT",
        "OPPOSITE",
        "BESIDE",
        "PAST",
        "CORNER",
        "INTERSECTION",
        "MILE",
        "MILES",
        "MI",
        "BOX",
        "POBOX",
        "MAIL",
        "MAILING",
        "CARE",
    }
)
# A farm label and its number, closed by punctuation, name a field or a shed,
# not a street address ("FIELD 1: RADFORD ROAD", "SHED 6285, PASTURE 6021");
# dropped before the line is read. Without the punctuation the number is the
# address's ("HOME FIELD: 201 MELROSE RD", "FIELD-764 LAWSON ROAD", "FIELDS
# 2984 LECOUNTE ROAD").
_FARM_LABEL = re.compile(
    r"\b(?:FIELD|PASTURE|SHED|BARN|PLOT|TRACT|PIVOT|GREENHOUSE)\s+\d+[A-Z]?\s*[:,;-]"
)
# A number followed by one of these is a measure or a coordinate label.
_MEASURE_WORDS = frozenset({"ACRE", "ACRES", "AC", "LAT", "LONG", "LATITUDE"})
# A number right after one of these is a route, not a house number.
_ROUTE_WORDS = frozenset(
    {
        "HWY",
        "HIGHWAY",
        "HY",
        "RTE",
        "ROUTE",
        "SR",
        "US",
        "GA",
        "STATE",
        "INTERSTATE",
        "I",
        "EXIT",
        "CR",
        "COUNTY",
    }
)


@dataclass(frozen=True)
class StreetLine:
    """A worksite street line read from its house number on.

    ``house`` is the house number, ``street`` the words from the street name
    to the end of the line (as written: unfolded, unit text kept), and
    ``rewritten`` whether anything before the street name was dropped or split
    to read it (a leading name or unit block, a run-in number, a unit between
    the house number and the street, a glued house number). ``text`` is the
    line from the house number on.
    """

    house: str
    street: tuple[str, ...]
    rewritten: bool

    @property
    def text(self) -> str:
        return re.sub(r"# (?=\S)", "#", " ".join((self.house, *self.street)))


def _street_line_text(street: str) -> str:
    """Upper-case; URL-encoded spaces decoded; a list marker, parenthetical
    and bracketed notes and farm labels removed (an unclosed note cuts the
    line), and the line cut where coordinates start; periods and apostrophes
    dropped; ``#`` spaced out; glued house numbers and units split; ``A-1``
    read as one token."""
    s = _LIST_MARKER.sub("", re.sub(r"%(?:25)*20", " ", street.upper()))
    s = re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", s)
    s = re.sub(r"[(\[].*$", "", s)
    s = _COORDINATES.split(s, maxsplit=1)[0]
    s = _FARM_LABEL.sub(" ", s)
    s = s.replace(".", "").replace("'", "").replace("\u2019", "")
    s = " ".join(s.split())
    s = _HYPHENATED_UNIT.sub(r"\1 \2\3", s)
    s = s.replace("#", " # ")
    s = _SPLIT_ORDINAL.sub(r"\1\2", s)
    s = _GLUED_UNIT.sub(r"\1 \2", s)
    s = _GLUED_NUMBER.sub(
        lambda m: m.group(0) if _ORDINAL.match(m.group(0)) else f"{m[1]} {m[2]}", s
    )
    return re.sub(r"(?<=\b[A-Z])-(?=\d)", "", s)


def _line_tokens(text: str) -> list[str]:
    return re.sub(r"[^\w\s#]|_", " ", text).split()


def _read_block(tokens: list[str]) -> tuple[int, int] | None:
    """(house-number index, street-name index) of a line that opens with a
    house number or a unit block, or None when no single house number reads.

    The leading block is numbers, ``#`` and unit designators with their
    values; the house number is the last number before the street name
    (``400-1725 WINDWARD`` -> 1725, ``#400 1725 ...`` and ``SUITE 200 1105
    ...`` -> the second). A value after ``#`` is the house number when no other
    number is given (``#1100 ABERNATHY RD``: a stray ``#``). A unit value
    between a house number and the street name is dropped when it is a letter
    (``551 APT G NORTH RIDGE RD``); a numeric one (``110 SUITE 2975 GATEWAY
    DR``, ``BUILDING 12 CORPORATE SQUARE``) leaves the house number
    ambiguous: None.
    """
    numbers: list[tuple[int, str]] = []
    i, n = 0, len(tokens)
    while i < n:
        t = tokens[i]
        if t == "#" or t in _UNIT_WORDS:
            j = i + 1
            while j < n and tokens[j] == "#":
                j += 1
            if j < n and _UNIT_VALUE.match(tokens[j]):
                numbers.append((j, "hash" if t == "#" else "unit"))
                i = j + 1
                continue
            if t == "#":
                i = j
                continue
            break  # a designator with no value is a street word: OFFICE PARK DR
        if _HOUSE_NUMBER.match(t):
            numbers.append((i, "number"))
            i += 1
            continue
        if (
            t in _NUMBER_JOINERS
            and numbers
            and i + 1 < n
            and _HOUSE_NUMBER.match(tokens[i + 1])
        ):
            i += 1
            continue
        break
    if i >= n or not numbers:
        return None
    bare = [k for k, how in numbers if how == "number"]
    if len(bare) > 1 and numbers[-1][1] == "number":
        # A numbered street's name ("1235 15 STREET"), a ZIP ("30339 - 3100
        # CUMBERLAND BLVD") or a repeat ("1 1 VERIZON PL") before the house
        # number; any other run is a range or list of sites ("13824-14982 SR
        # 112", "1 & 3 EDISON DR") or a bare suite ("1110 - 400 GALLERIA
        # PKWY"): no single house number.
        if tokens[i] in _STREET_TYPES and bare[-1] == i - 1:
            bare, i = bare[:-1], i - 1
            numbers = [(k, how) for k, how in numbers if k < i]
        rest = [tokens[k] for k in bare[:-1]]
        if not all(t == tokens[bare[-1]] or re.fullmatch(r"3\d{4}", t) for t in rest):
            return None
    last, kind = numbers[-1]
    if kind == "number" or (kind == "hash" and len(numbers) == 1):
        return (last, i) if _HOUSE_NUMBER.match(tokens[last]) else None
    if not tokens[last][0].isdigit():
        earlier = [k for k, how in numbers[:-1] if how == "number"]
        if earlier:
            return earlier[-1], i
    return None


def read_street_line(street: str | None) -> StreetLine | None:
    """The worksite street line from its house number on, or None.

    Reads past what DOL writes before the house number: a unit block
    (:func:`_read_block`), or a leading name - an organization ending in
    LLC/INC/... (:data:`_NAME_SUFFIXES`), a building, "HOME OFFICE:" - up to
    the first house number followed by a street word. A leading name that
    places the worksite relative to another address or names a mailing one
    (:data:`_ELSEWHERE_WORDS`, ``C/O``) is not read past, nor is a number that
    follows a route word (``HWY 82 W``). None when no house number reads (a PO
    box, a bare road name, an intersection).
    """
    if street is None:
        return None
    tokens = _line_tokens(_street_line_text(street))
    plain = _line_tokens(street.upper().replace(".", "").replace("'", ""))

    def line(offset: int, found: tuple[int, int] | None) -> StreetLine | None:
        if found is None:
            return None
        house, begin = offset + found[0], offset + found[1]
        number = tokens[house].lstrip("0")
        return StreetLine(
            number, tuple(tokens[begin:]), plain[:2] != [number, tokens[begin]]
        )

    def unit_or_number(t: str) -> bool:
        return t == "#" or t in _UNIT_WORDS or bool(_HOUSE_NUMBER.match(t))

    suffix = max(
        (k for k, t in enumerate(tokens[:-1]) if t in _NAME_SUFFIXES and k > 0),
        default=None,
    )
    if suffix is not None and unit_or_number(tokens[suffix + 1]):
        found = line(suffix + 1, _read_block(tokens[suffix + 1 :]))
        if found is not None and not _names_elsewhere(tokens[: suffix + 1]):
            return found
    if tokens and unit_or_number(tokens[0]):
        found = _read_block(tokens)
        valueless = tokens[0] in _UNIT_WORDS and (
            len(tokens) < 2 or not _UNIT_VALUE.match(tokens[1])
        )
        if found is not None or not valueless:
            return line(0, found)
        # A designator with no value opens a name ("FLOOR 3RD FLOOR 5985 ...").
    for k in range(1, len(tokens) - 1):
        after = tokens[k + 1]
        if (
            _HOUSE_NUMBER.match(tokens[k])
            and (after[0].isalpha() or _ORDINAL.match(after))
            and after not in _ELSEWHERE_WORDS  # "10 MILES SOUTH OF ..."
            and after not in _MEASURE_WORDS  # "20 ACRES"
            and after not in _NUMBER_JOINERS  # "1 AND 3 EDISON DR"
        ):
            while k > 1 and _HOUSE_NUMBER.match(tokens[k - 1]):
                k -= 1  # a run of numbers is read whole ("TERMINUS 100 3280")
            route = tokens[k - 1] in _ROUTE_WORDS or tokens[:k] == ["GEORGIA"]
            if route or _names_elsewhere(tokens[:k]):
                return None
            return line(k, _read_block(tokens[k:]))
    return None


def _names_elsewhere(prefix: list[str]) -> bool:
    joined = f" {' '.join(prefix)} "
    return bool(_ELSEWHERE_WORDS.intersection(prefix)) or any(
        w in joined for w in (" C O ", " CARE OF ", " P O ", " PO ")
    )


def street_parts(street: str | None) -> tuple[str | None, str | None]:
    """(house number + street name, trailing directional) of a street line.

    Reads the line from its house number on (:func:`read_street_line`: past a
    leading name or unit block, a run-in suite or range number, a glued house
    number), drops parenthetical notes (DOL's ``(Report to Work)``), cuts at a
    ``#`` or a unit designator (``STE``, ``APARTMENT``, ...; a floor's ordinal
    goes with it), folds spellings through :data:`_STREET_WORDS` (``Road`` ->
    ``RD``, ``West`` -> ``W``), writes highways one way
    (:func:`_canonical_highways`), and splits off TRAILING directionals (``...
    BLVD SE`` -> (``... BLVD``, ``SE``); ``N E`` -> ``NE``; several are
    space-joined, ``E NE``); a leading ``E CLIFTON RD`` stays distinct from
    ``CLIFTON RD``. The core is NULL when no house number reads (a PO box, a
    rural route, a bare road name), since such an address cannot be verified;
    the directional is NULL when there is none.
    """
    read = read_street_line(street)
    if read is None:
        return None, None
    words: list[str] = [read.house]
    for token in read.street:
        if (token in _UNIT_WORDS or token == "#") and len(words) >= 2:
            if token in _FLOOR_WORDS and len(words) > 2 and _ORDINAL.match(words[-1]):
                words.pop()
            break
        words.append(_STREET_WORDS.get(token, token))
    words = _canonical_highways(words)
    trailing: list[str] = []
    while len(words) > 2 and words[-1] in _DIRECTIONALS:
        trailing.insert(0, words.pop())
    merged: list[str] = []
    for token in trailing:
        pair = (merged[-1], token) if merged else None
        if pair in _QUADRANT_PAIRS:
            merged[-1] = _QUADRANT_PAIRS[pair]
        else:
            merged.append(token)
    direction = " ".join(merged) or None
    if len(words) < 2:
        return None, direction
    return " ".join(words), direction


def geocoder_street(street: str | None) -> str | None:
    """The street line sent to the Census Geocoder (and keyed in its bronze).

    The line from its house number on (:attr:`StreetLine.text`) where reading
    it dropped or split something before the street name (a leading name or
    unit block, a run-in number, a mid-line unit, a glued house number): the
    geocoder mis-reads those (``BLDG 200 1 AFLAC PKWY``: no match). Every other
    line is sent as written, so its geocode stays put.
    """
    read = read_street_line(street)
    return read.text if read is not None and read.rewritten else street


def street_core(street: str | None) -> str | None:
    """House number + street name (:func:`street_parts` without the quadrant)."""
    return street_parts(street)[0]


def street_match_kind(street: str | None, matched: str | None) -> str | None:
    """How a geocoder's matched street compares with the requested one.

    ``"same"`` when the house number and street name are equal after
    :func:`street_parts` (or equal but for a bare ``HWY n`` against the
    geocoder's ``STATE RTE n`` / ``US HWY n``) and the trailing directionals
    agree - either side may lack one (DOL often omits Atlanta's quadrant), and
    one may extend the other (``EXECUTIVE PARK E`` vs ``... E NE``).
    ``"quadrant_differs"`` when all that holds but the directionals conflict
    (``NW`` vs ``SE``). ``None`` otherwise.
    """
    core, direction = street_parts(street)
    m_core, m_direction = street_parts(matched)
    if core is None or m_core is None:
        return None
    if core != m_core and not _bare_highway_equivalent(core, m_core):
        return None
    if direction is None or m_direction is None:
        return "same"
    a, b = set(direction.split()), set(m_direction.split())
    quadrants = {"NE", "NW", "SE", "SW"}
    if len(a & quadrants) > 1 or len(b & quadrants) > 1:
        # "NW NE" names two quadrants: only an identical spelling is the same.
        return "same" if a == b else "quadrant_differs"
    return "same" if a <= b or b <= a else "quadrant_differs"


def streets_match(street: str | None, matched: str | None) -> bool:
    """Whether a geocoder's matched street is the requested street
    (:func:`street_match_kind` is ``"same"``): ``3446 LAKE DR SW`` is not
    ``3446 LAKE DR SE``."""
    return street_match_kind(street, matched) == "same"


_MC_SPACE = re.compile(r"\bMC\s+(?=[A-Z])")


def records_street_core(street: str | None) -> str | None:
    """:func:`street_core` as the records lists compare it
    (:data:`ADDRESS_GEOCODE_EXCLUSIONS`, :data:`ADDRESS_GEOCODE_CONFIRMATIONS`,
    :data:`ADDRESS_COUNTY_PINS`, :data:`ADDRESS_SITE_PINS`): ``MC GINNIS`` is
    read as ``MCGINNIS``. Like every street line it is read from its house
    number on (DOL's ``ECOVUE SOLUTIONS, LLC, 6110 MCFARLAND STATION DR``,
    ``#400 1725 WINDWARD CONCOURSE``). An entry still needs the house number,
    street and ZIP to match."""
    if street is None:
        return None
    return street_core(_MC_SPACE.sub("MC", street.upper()))


_EXCLUSION_KEYS = {(records_street_core(s), z) for s, z in ADDRESS_GEOCODE_EXCLUSIONS}
_CONFIRMATION_COUNTY = {
    (records_street_core(s), z): county
    for (s, z), (county, _evidence) in ADDRESS_GEOCODE_CONFIRMATIONS.items()
}
_ADDRESS_PIN_COUNTY = {
    (records_street_core(s), z): county
    for (s, z), (county, _evidence) in ADDRESS_COUNTY_PINS.items()
}
_SITE_PIN_COUNTY = {
    (records_street_core(s), z): site.county
    for (s, z), site in ADDRESS_SITE_PINS.items()
}
#: Both pin standards, keyed alike; :func:`classify_geocodes` tells them apart.
_PIN_COUNTY = {**_ADDRESS_PIN_COUNTY, **_SITE_PIN_COUNTY}


def _check_records_lists() -> None:
    """The hand lists key real streets and never contradict one another."""
    for name, table in (
        ("ADDRESS_GEOCODE_EXCLUSIONS", ADDRESS_GEOCODE_EXCLUSIONS),
        ("ADDRESS_GEOCODE_CONFIRMATIONS", ADDRESS_GEOCODE_CONFIRMATIONS),
        ("ADDRESS_COUNTY_PINS", ADDRESS_COUNTY_PINS),
        ("ADDRESS_SITE_PINS", ADDRESS_SITE_PINS),
    ):
        for street, zip5 in table:
            if records_street_core(street) is None or not re.fullmatch(r"\d{5}", zip5):
                raise ValueError(f"{name}: unusable key {(street, zip5)}")
    counties = [
        *(c for c, _evidence in ADDRESS_COUNTY_PINS.values()),
        *(c for c, _evidence in ADDRESS_GEOCODE_CONFIRMATIONS.values()),
        *(site.county for site in ADDRESS_SITE_PINS.values()),
    ]
    if bad := sorted({c for c in counties if not re.fullmatch(r"13\d{3}", c)}):
        raise ValueError(f"records lists: not a Georgia county FIPS {bad}")
    if len(_ADDRESS_PIN_COUNTY) != len(ADDRESS_COUNTY_PINS):
        raise ValueError("ADDRESS_COUNTY_PINS: two entries normalize to one key")
    if len(_SITE_PIN_COUNTY) != len(ADDRESS_SITE_PINS):
        raise ValueError("ADDRESS_SITE_PINS: two entries normalize to one key")
    if both := sorted(_ADDRESS_PIN_COUNTY.keys() & _SITE_PIN_COUNTY.keys()):
        raise ValueError(f"an address is in both pin standards: {both}")
    for (street, zip5), site in ADDRESS_SITE_PINS.items():
        # The second standard's bookkeeping: a parcel ID, the layer queried,
        # how it was found, and an independent source, every entry.
        if not (site.parcel.strip() and site.layer.strip()):
            raise ValueError(f"ADDRESS_SITE_PINS {(street, zip5)}: parcel or layer")
        if not site.found_by or not set(site.found_by) <= set(SITE_FOUND_BY):
            raise ValueError(
                f"ADDRESS_SITE_PINS {(street, zip5)}: found_by {site.found_by} "
                f"must name one or more of {SITE_FOUND_BY}"
            )
        if not site.corroboration.strip():
            raise ValueError(
                f"ADDRESS_SITE_PINS {(street, zip5)}: no independent corroboration"
            )
    for key, county in _PIN_COUNTY.items():
        if _CONFIRMATION_COUNTY.get(key, county) != county:
            raise ValueError(f"a pin and ADDRESS_GEOCODE_CONFIRMATIONS disagree: {key}")


_check_records_lists()


def load_worksite_geocodes(bronze_dir: Path) -> pl.DataFrame:
    """The topic's geocode file, every column a string; one row per address.

    Raises ``FileNotFoundError`` when the file is absent and ``ValueError``
    on a column drift or a repeated ``address_key``.
    """
    path = Path(bronze_dir) / GEOCODE_FILENAME
    if not path.exists():
        raise FileNotFoundError(
            f"{path} not found: run `uv run python -m "
            "src.etl.immigration.dol_oflc.geocode_worksites <topic>` first"
        )
    geocodes = pl.read_csv(path, infer_schema=False)
    if geocodes.columns != GEOCODE_COLUMNS:
        raise ValueError(
            f"{path.name}: columns {geocodes.columns} != {GEOCODE_COLUMNS}"
        )
    if geocodes["address_key"].is_duplicated().any():
        raise ValueError(f"{path.name}: repeated address_key")
    return geocodes


def classify_geocodes(geocodes: pl.DataFrame) -> pl.DataFrame:
    """Per ``address_key``: ``address_reason`` and the certain county, if any.

    A geocode is **certain** when the geocoder returned ``Match``, its matched
    address carries the same 5-digit ZIP as the request, it is ``Exact`` or
    its house number and street equal the request's (:func:`streets_match`),
    and it lies in Georgia. Then
    ``geocode_county_fips`` is the 5-digit county of the matched Census block;
    otherwise it is NULL and ``address_reason`` names the first failed test.
    A match whose trailing quadrant conflicts is not certain; its county is
    returned as ``geocode_weak_county_fips`` (usable only with the ZIP test).
    An address in :data:`ADDRESS_GEOCODE_EXCLUSIONS` is never certain; one
    in :data:`ADDRESS_GEOCODE_CONFIRMATIONS` is flagged
    ``geocode_records_confirm`` (its recorded county must equal the geocode's).
    An address in :data:`ADDRESS_COUNTY_PINS` without a certain match takes
    ``address_reason`` :data:`ADDRESS_PINNED` (:data:`ADDRESS_SITE_PINNED` for
    :data:`ADDRESS_SITE_PINS`) and its recorded county as
    ``geocode_pinned_county_fips``; with a certain match the pin is a
    confirmation, and a certain match in another county stops the run.
    """
    matched_street = pl.col("matched_address").str.split(",").list.first()
    g = geocodes.with_columns(
        pl.col("matched_address")
        .str.extract(r",\s*(\d{5})\s*$", 1)
        .alias("_matched_zip"),
        pl.struct(pl.col("street").alias("s"), matched_street.alias("m"))
        .map_elements(lambda r: street_match_kind(r["s"], r["m"]), return_dtype=pl.Utf8)
        .alias("_street_kind"),
        pl.struct(pl.col("street").alias("s"), pl.col("zip5").alias("z"))
        .map_elements(
            lambda r: (records_street_core(r["s"]), r["z"]) in _EXCLUSION_KEYS,
            return_dtype=pl.Boolean,
        )
        .alias("_excluded"),
        pl.struct(pl.col("street").alias("s"), pl.col("zip5").alias("z"))
        .map_elements(
            lambda r: _CONFIRMATION_COUNTY.get((records_street_core(r["s"]), r["z"])),
            return_dtype=pl.Utf8,
        )
        .alias("_records_county"),
        pl.struct(pl.col("street").alias("s"), pl.col("zip5").alias("z"))
        .map_elements(
            lambda r: _PIN_COUNTY.get((records_street_core(r["s"]), r["z"])),
            return_dtype=pl.Utf8,
        )
        .alias("_pin_county"),
        pl.struct(pl.col("street").alias("s"), pl.col("zip5").alias("z"))
        .map_elements(
            lambda r: (records_street_core(r["s"]), r["z"]) in _SITE_PIN_COUNTY,
            return_dtype=pl.Boolean,
        )
        .alias("_site_pin"),
    )
    is_match = (pl.col("match") == "Match").fill_null(False)
    zip_ok = (pl.col("_matched_zip") == pl.col("zip5")).fill_null(False)
    exact = (pl.col("match_type") == "Exact").fill_null(False)
    street_ok = (pl.col("_street_kind") == "same").fill_null(False)
    quadrant = (pl.col("_street_kind") == "quadrant_differs").fill_null(False)
    excluded = pl.col("_excluded").fill_null(False)
    in_georgia = (
        (pl.col("state_fips") == "13") & pl.col("county_fips3").str.contains(r"^\d{3}$")
    ).fill_null(False)
    reason = (
        pl.when(~is_match)
        .then(pl.lit(ADDRESS_NO_MATCH))
        .when(~zip_ok)
        .then(pl.lit(ADDRESS_ZIP_DIFFERS))
        .when(~(exact | street_ok | quadrant))
        .then(pl.lit(ADDRESS_STREET_DIFFERS))
        .when(~in_georgia)
        .then(pl.lit(ADDRESS_OUTSIDE_GEORGIA))
        .when(excluded)
        .then(pl.lit(ADDRESS_EXCLUDED))
        .when(exact)
        .then(pl.lit(ADDRESS_EXACT))
        .when(street_ok)
        .then(pl.lit(ADDRESS_STREET_VERIFIED))
        .otherwise(pl.lit(ADDRESS_QUADRANT_DIFFERS))
    )
    county = pl.col("state_fips") + pl.col("county_fips3")
    certain = reason.is_in(list(ADDRESS_CERTAIN_REASONS))
    drift = g.filter(
        certain
        & pl.col("_records_county").is_not_null()
        & (pl.col("_records_county") != county)
    )
    if drift.height:
        raise ValueError(
            "ADDRESS_GEOCODE_CONFIRMATIONS county differs from the geocode: "
            f"{drift.select('street', 'zip5', '_records_county').to_dicts()}"
        )
    pin = pl.col("_pin_county")
    pin_drift = g.filter(certain & pin.is_not_null() & (pin != county)).select(
        "street", "zip5", "_pin_county", county.alias("geocode_county")
    )
    if pin_drift.height:
        raise ValueError(
            "ADDRESS_COUNTY_PINS / ADDRESS_SITE_PINS county differs from a certain "
            "geocode of the pinned address (re-check the property records): "
            f"{pin_drift.to_dicts()}"
        )
    pinned = ~certain & pin.is_not_null()
    reason = (
        pl.when(pinned & pl.col("_site_pin").fill_null(False))
        .then(pl.lit(ADDRESS_SITE_PINNED))
        .when(pinned)
        .then(pl.lit(ADDRESS_PINNED))
        .otherwise(reason)
    )
    return g.select(
        "address_key",
        reason.alias("address_reason"),
        pl.when(certain).then(county).otherwise(None).alias("geocode_county_fips"),
        pl.when(reason == ADDRESS_QUADRANT_DIFFERS)
        .then(county)
        .otherwise(None)
        .alias("geocode_weak_county_fips"),
        (certain & (pl.col("_records_county").is_not_null() | pin.is_not_null())).alias(
            "geocode_records_confirm"
        ),
        pl.when(pinned).then(pin).otherwise(None).alias("geocode_pinned_county_fips"),
    )


def geocode_county_distances(
    geocodes: pl.DataFrame, pairs: pl.DataFrame, boundaries: Path
) -> pl.DataFrame:
    """Meters from each address's geocoded point to a given county.

    ``pairs`` holds ``address_key`` and ``county_fips`` (the county to measure
    to - DOL's stated county). Returns them with ``distance_m``: 0 when the
    point lies inside that county, else the distance to its polygon. The point
    (NAD83 lon/lat) and the 2020 TIGER polygons (``boundaries``, the zipped
    shapefile) are projected to CONUS Albers (EPSG:5070, meters). Uses DuckDB's
    spatial extension.
    """
    import duckdb  # local import: only the address stage needs spatial SQL

    if not Path(boundaries).exists():
        raise FileNotFoundError(
            f"{boundaries} not found: run `uv run python -m "
            "src.etl.immigration.dol_oflc.geocode_worksites <topic>` first"
        )
    points = (
        pairs.select("address_key", "county_fips")
        .unique()
        .join(
            geocodes.filter(pl.col("coordinates").is_not_null()).select(
                "address_key",
                pl.col("coordinates")
                .str.split(",")
                .list.get(0)
                .cast(pl.Float64)
                .alias("lon"),
                pl.col("coordinates")
                .str.split(",")
                .list.get(1)
                .cast(pl.Float64)
                .alias("lat"),
            ),
            on="address_key",
            how="inner",
        )
    )
    con = duckdb.connect()
    try:
        con.sql("INSTALL spatial")
        con.sql("LOAD spatial")
        con.register("points", points.to_arrow())
        shp = f"/vsizip/{Path(boundaries).resolve()}/{Path(boundaries).stem}.shp"
        out = con.sql(
            f"""
            WITH counties AS (
                SELECT GEOID20 AS county_fips,
                       ST_Transform(geom, 'EPSG:4269', 'EPSG:5070',
                                    always_xy := true) AS g
                FROM ST_Read('{shp}')
            )
            SELECT p.address_key, p.county_fips,
                   ST_Distance(
                       ST_Transform(ST_Point(p.lon, p.lat), 'EPSG:4269',
                                    'EPSG:5070', always_xy := true),
                       c.g
                   ) AS distance_m
            FROM points p JOIN counties c USING (county_fips)
            """
        ).pl()
    finally:
        con.close()
    if out.height != points.height:
        raise ValueError(f"{points.height - out.height} pairs name no county polygon")
    return out


def place_by_certain_address(
    df: pl.DataFrame,
    geocodes: pl.DataFrame,
    *,
    street_col: str,
    county_col: str = "county_fips",
    city_col: str = "WORKSITE_CITY",
    zip_col: str = "WORKSITE_POSTAL_CODE",
    prefix: str = "address",
    max_stated_share: float = ADDRESS_OVERRIDE_MAX_STATED_SHARE,
    county_distances: Callable[[pl.DataFrame], pl.DataFrame] | None = None,
    min_dol_county_distance_m: float = ADDRESS_MIN_BOUNDARY_DISTANCE_M,
    evidence: CountyOverrideEvidence | None = None,
    path: Path | None = None,
) -> pl.DataFrame:
    """Use the worksite street address's county where two sources agree.

    Each row's address (:func:`worksite_address_parts`) is looked up in
    ``geocodes`` (:func:`load_worksite_geocodes`); :func:`classify_geocodes`
    decides whether the match is certain. A certain address county C then:

    - fills a NULL ``county_col`` (``placed``);
    - equals DOL's county (``confirmed``);
    - replaces a different DOL county (``overridden``) only when a second,
      independent sign agrees DOL's county is wrong: DOL's county holds under
      ``max_stated_share`` of the worksite ZIP's 2020 population (2020 Census
      crosswalk, ``evidence``), or the geocoded point lies at least
      ``min_dol_county_distance_m`` from DOL's county (``county_distances``: a
      callable given ``address_key``/``county_fips`` pairs, returning
      ``distance_m`` - :func:`geocode_county_distances`; without it only the
      ZIP test runs) AND the address's county holds some of the ZIP's 2020
      population (or the ZIP is not in the crosswalk), or independent property
      records confirm the address's
      county (:data:`ADDRESS_GEOCODE_CONFIRMATIONS`). A quadrant-conflict
      match (``geocode_weak_county_fips``) may override on the ZIP test only;
    - otherwise leaves DOL's county (``disputed``: the address alone
      contradicts a county the ZIP makes plausible, or a ZIP outside the
      crosswalk, near a county line - or far from it, in a county holding none
      of the ZIP's residents).

    An address the geocoder cannot match with certainty but whose county
    property records settle (:data:`ADDRESS_COUNTY_PINS`, reason
    :data:`ADDRESS_PINNED`; or a landmark site's parcel found by owner or map
    location, :data:`ADDRESS_SITE_PINS`, reason :data:`ADDRESS_SITE_PINNED`)
    takes the recorded county: ``placed`` over a NULL county, ``confirmed``
    where it equals DOL's, ``overridden`` (corroboration
    :data:`CORROBORATED_BY_PIN` or :data:`CORROBORATED_BY_SITE_PIN`) where it
    differs.

    Adds ``{prefix}_status`` (the above, or ``uncertain`` without a certain
    match or a pin), ``{prefix}_reason`` (how it matched, or the first failed
    test), ``{prefix}_stated_fips`` (``county_col`` as it came in),
    ``{prefix}_geocode_fips`` (the certain address county or the pinned
    county, else NULL) and
    ``{prefix}_stated_zip_share`` (DOL's county's share of the ZIP; 0 where
    it has none, NULL where the ZIP is not in the crosswalk),
    ``{prefix}_dol_county_distance_m`` (the point's distance from DOL's county;
    NULL unless the address disagrees with a stated county) and
    ``{prefix}_corroboration`` (on overrides: which second sign agreed).

    Raises :class:`MissingGeocodeError` when an address the geocoder could
    place has no row in ``geocodes`` - new bronze must be geocoded first.
    Row count and order are preserved.
    """
    status, reason = f"{prefix}_status", f"{prefix}_reason"
    stated, geo = f"{prefix}_stated_fips", f"{prefix}_geocode_fips"
    share = f"{prefix}_stated_zip_share"
    dist, corr = f"{prefix}_dol_county_distance_m", f"{prefix}_corroboration"
    key, zkey, known_zip = f"{prefix}__key", f"{prefix}__zip", f"{prefix}__known_zip"
    geo_share = f"{prefix}__geocode_zip_share"
    ev = load_county_override_evidence(path) if evidence is None else evidence
    base = df.with_columns(
        worksite_address_parts(df, street_col, city_col, zip_col)["address_key"].alias(
            key
        ),
        pl.col(county_col).alias(stated),
        normalize_zip5_expr(zip_col).alias(zkey),
    )
    classified = classify_geocodes(geocodes).rename({"address_key": key})
    missing = (
        base.filter(pl.col(key).is_not_null())
        .join(classified, on=key, how="anti")
        .get_column(key)
        .unique()
    )
    if missing.len():
        raise MissingGeocodeError(
            f"{missing.len()} Georgia worksite addresses are not in "
            f"{GEOCODE_FILENAME} (e.g. {missing.sort().head(3).to_list()}): run "
            "`uv run python -m src.etl.immigration.dol_oflc.geocode_worksites "
            "<topic>`, then re-checksum the bronze"
        )
    joined = (
        base.join(classified, on=key, how="left", maintain_order="left")
        .join(
            ev.zip_dominant.select(
                pl.col("zip").alias(zkey), pl.lit(True).alias(known_zip)
            ),
            on=zkey,
            how="left",
            maintain_order="left",
        )
        .join(
            ev.zip_county.select(
                pl.col("zip").alias(zkey),
                pl.col("county").alias(stated),
                pl.col("share").alias(share),
            ),
            on=[zkey, stated],
            how="left",
            maintain_order="left",
        )
        .join(
            ev.zip_county.select(
                pl.col("zip").alias(zkey),
                pl.col("county").alias("geocode_county_fips"),
                pl.col("share").alias(geo_share),
            ),
            on=[zkey, "geocode_county_fips"],
            how="left",
            maintain_order="left",
        )
        .with_columns(
            pl.when(pl.col(known_zip).fill_null(False))
            .then(pl.col(share).fill_null(0.0))
            .otherwise(None)
            .alias(share)
        )
    )
    # Distance from the geocoded point to DOL's county, where they disagree.
    disagree = joined.filter(
        pl.col(stated).is_not_null()
        & pl.col("geocode_county_fips").is_not_null()
        & (pl.col("geocode_county_fips") != pl.col(stated))
    ).select(pl.col(key).alias("address_key"), pl.col(stated).alias("county_fips"))
    if county_distances is not None and disagree.height:
        measured = county_distances(disagree.unique()).select(
            pl.col("address_key").alias(key),
            pl.col("county_fips").alias(stated),
            pl.col("distance_m").alias(dist),
        )
        joined = joined.join(
            measured, on=[key, stated], how="left", maintain_order="left"
        )
    else:
        joined = joined.with_columns(pl.lit(None, pl.Float64).alias(dist))
    certain = pl.col("geocode_county_fips")
    weak = pl.col("geocode_weak_county_fips")
    pin = pl.col("geocode_pinned_county_fips")
    pinned = pin.is_not_null()
    implausible = (pl.col(share) < max_stated_share).fill_null(False)
    # Distance vouches only for a county the ZIP does not rule out.
    address_county_in_zip = ~pl.col(known_zip).fill_null(False) | (
        pl.col(geo_share).fill_null(0.0) > 0
    )
    far_from_dol = (
        (pl.col(dist) >= min_dol_county_distance_m) & address_county_in_zip
    ).fill_null(False)
    records = pl.col("geocode_records_confirm").fill_null(False)
    weak_override = (
        certain.is_null()
        & weak.is_not_null()
        & pl.col(stated).is_not_null()
        & (weak != pl.col(stated))
        & implausible
    )
    new_status = (
        pl.when(pinned & pl.col(stated).is_null())
        .then(pl.lit(ADDRESS_PLACED))
        .when(pinned & (pin == pl.col(stated)))
        .then(pl.lit(ADDRESS_CONFIRMED))
        .when(pinned)
        .then(pl.lit(ADDRESS_OVERRIDDEN))
        .when(weak_override)
        .then(pl.lit(ADDRESS_OVERRIDDEN))
        .when(certain.is_null())
        .then(pl.lit(ADDRESS_UNCERTAIN))
        .when(pl.col(stated).is_null())
        .then(pl.lit(ADDRESS_PLACED))
        .when(certain == pl.col(stated))
        .then(pl.lit(ADDRESS_CONFIRMED))
        .when(implausible | far_from_dol | records)
        .then(pl.lit(ADDRESS_OVERRIDDEN))
        .otherwise(pl.lit(ADDRESS_DISPUTED))
    )
    new_county = (
        pl.when(pinned).then(pin).when(weak_override).then(weak).otherwise(certain)
    )
    out = joined.with_columns(
        new_status.alias(status),
        pl.when(pl.col(key).is_null())
        .then(pl.lit(ADDRESS_NO_ADDRESS))
        .otherwise(pl.col("address_reason"))
        .alias(reason),
        new_county.alias(geo),
        pl.when(new_status.is_in([ADDRESS_PLACED, ADDRESS_OVERRIDDEN]))
        .then(new_county)
        .otherwise(pl.col(county_col))
        .alias(county_col),
        pl.col(dist),
        pl.when(new_status != ADDRESS_OVERRIDDEN)
        .then(None)
        .when(pinned & (pl.col("address_reason") == ADDRESS_SITE_PINNED))
        .then(pl.lit(CORROBORATED_BY_SITE_PIN))
        .when(pinned)
        .then(pl.lit(CORROBORATED_BY_PIN))
        .when(weak_override)
        .then(pl.lit(CORROBORATED_BY_ZIP))
        .when(implausible & far_from_dol)
        .then(pl.lit(CORROBORATED_BY_BOTH))
        .when(implausible)
        .then(pl.lit(CORROBORATED_BY_ZIP))
        .when(far_from_dol)
        .then(pl.lit(CORROBORATED_BY_DISTANCE))
        .otherwise(pl.lit(CORROBORATED_BY_RECORDS))
        .alias(corr),
    )
    return out.select(*df.columns, status, reason, stated, geo, share, dist, corr)


def address_settled_expr(prefix: str = "address") -> pl.Expr:
    """True where :func:`place_by_certain_address` settled the county.

    Overridden, placed and confirmed counties are settled; the ZIP-based rule
    must not revisit them (a worksite can sit in a part of a ZIP where nobody
    lives, so an address confirming DOL's county outranks the ZIP's residents).
    """
    return pl.col(f"{prefix}_status").is_in(
        [ADDRESS_OVERRIDDEN, ADDRESS_PLACED, ADDRESS_CONFIRMED]
    )


def address_placement_counts(
    df: pl.DataFrame, prefix: str = "address", year_col: str = "year"
) -> dict[int, tuple[int, int, int, int, int]]:
    """``{year: (overridden, placed, confirmed, disputed, uncertain)}``."""
    s = pl.col(f"{prefix}_status")
    rows = (
        df.group_by(year_col)
        .agg(
            (s == ADDRESS_OVERRIDDEN).sum().alias("o"),
            (s == ADDRESS_PLACED).sum().alias("p"),
            (s == ADDRESS_CONFIRMED).sum().alias("c"),
            (s == ADDRESS_DISPUTED).sum().alias("d"),
            (s == ADDRESS_UNCERTAIN).sum().alias("u"),
        )
        .sort(year_col)
    )
    return {
        int(y): (int(o), int(p), int(c), int(d), int(u))
        for y, o, p, c, d, u in rows.iter_rows()
    }


def address_placement_facts(
    df: pl.DataFrame,
    years: Iterable[int],
    *,
    prefix: str = "address",
    county_col: str = "county_fips",
    county_name_col: str = "WORKSITE_COUNTY",
    zip_col: str = "WORKSITE_POSTAL_CODE",
    city_col: str = "WORKSITE_CITY",
    case_col: str = "CASE_NUMBER",
    certified_col: str = "_certified",
    requested_col: str = "_requested",
    year_col: str = "year",
) -> dict:
    """Manifest record of :func:`place_by_certain_address` on ``df``.

    ``by_year`` / ``totals`` count every status, the positions the address
    moved (``overridden``) or placed (``placed``), the uncertain rows by
    reason, and the rows a pin settled (``pinned``, both standards; also
    counted in the status they took: ``pinned_moved`` in ``overridden``,
    ``pinned_filled`` in ``placed``, ``pinned_agrees`` in ``confirmed``), with
    the landmark-site standard's share of each (``site_pinned``,
    ``site_pinned_moved``, ``site_pinned_filled``, ``site_pinned_agrees``);
    ``pinned_by_year_county`` tallies them by (year, evidence standard, DOL
    county -> pinned county); ``county_moves`` tallies (stated -> address county) pairs;
    ``overrides`` lists every overridden row (case number, fiscal year, stated
    and new county, city, ZIP, positions, how it matched). Placed rows are
    tallied by year and county, not listed. JSON-serializable; no street
    address is written.
    """
    status, reason = pl.col(f"{prefix}_status"), f"{prefix}_reason"
    stated = f"{prefix}_stated_fips"

    def tally(frame: pl.DataFrame) -> dict:
        o = frame.filter(status == ADDRESS_OVERRIDDEN)
        p = frame.filter(status == ADDRESS_PLACED)
        u = frame.filter(status == ADDRESS_UNCERTAIN)
        d = frame.filter(status == ADDRESS_DISPUTED)
        certain = frame.filter(pl.col(reason).is_in(list(ADDRESS_CERTAIN_REASONS)))
        weak = o.filter(pl.col(reason) == ADDRESS_QUADRANT_DIFFERS)
        excluded = frame.filter(pl.col(reason) == ADDRESS_EXCLUDED)
        pin = frame.filter(pl.col(reason).is_in(list(ADDRESS_PIN_REASONS)))
        pin_moved = pin.filter(status == ADDRESS_OVERRIDDEN)
        pin_filled = pin.filter(status == ADDRESS_PLACED)
        site = pin.filter(pl.col(reason) == ADDRESS_SITE_PINNED)
        site_moved = site.filter(status == ADDRESS_OVERRIDDEN)
        site_filled = site.filter(status == ADDRESS_PLACED)
        return {
            "rows": frame.height,
            "certain": certain.height,
            "certain_exact": certain.filter(pl.col(reason) == ADDRESS_EXACT).height,
            "overridden": o.height,
            "overridden_positions_certified": int(o[certified_col].sum()),
            "overridden_positions_requested": int(o[requested_col].sum()),
            "overridden_quadrant_differs": weak.height,
            "excluded": excluded.height,
            "excluded_positions_certified": int(excluded[certified_col].sum()),
            "overridden_by_corroboration": dict(
                sorted(o.group_by(f"{prefix}_corroboration").len().iter_rows())
            ),
            "placed": p.height,
            "placed_positions_certified": int(p[certified_col].sum()),
            "placed_positions_requested": int(p[requested_col].sum()),
            "confirmed": frame.filter(status == ADDRESS_CONFIRMED).height,
            "disputed": d.height,
            "disputed_positions_certified": int(d[certified_col].sum()),
            "disputed_zip_not_in_crosswalk": d.filter(
                pl.col(f"{prefix}_stated_zip_share").is_null()
            ).height,
            # Far from DOL's county, but in a county the ZIP rules out: only
            # the population guard kept DOL's county.
            "disputed_far_but_zip_rules_out_address_county": d.filter(
                pl.col(f"{prefix}_dol_county_distance_m")
                >= ADDRESS_MIN_BOUNDARY_DISTANCE_M
            ).height,
            "uncertain": u.height,
            "uncertain_by_reason": dict(sorted(u.group_by(reason).len().iter_rows())),
            "pinned": pin.height,
            "pinned_positions_certified": int(pin[certified_col].sum()),
            "pinned_moved": pin_moved.height,
            "pinned_moved_positions_certified": int(pin_moved[certified_col].sum()),
            "pinned_filled": pin_filled.height,
            "pinned_filled_positions_certified": int(pin_filled[certified_col].sum()),
            "pinned_agrees": pin.filter(status == ADDRESS_CONFIRMED).height,
            "site_pinned": site.height,
            "site_pinned_positions_certified": int(site[certified_col].sum()),
            "site_pinned_moved": site_moved.height,
            "site_pinned_moved_positions_certified": int(
                site_moved[certified_col].sum()
            ),
            "site_pinned_filled": site_filled.height,
            "site_pinned_agrees": site.filter(status == ADDRESS_CONFIRMED).height,
        }

    by_year = {str(y): tally(df.filter(pl.col(year_col) == y)) for y in sorted(years)}
    over = df.filter(status == ADDRESS_OVERRIDDEN).sort(year_col, case_col)
    disputed = (
        df.filter(status == ADDRESS_DISPUTED)
        .group_by(pl.col(stated).alias("stated_county_fips"), f"{prefix}_geocode_fips")
        .agg(
            pl.len().alias("rows"),
            pl.col(certified_col).sum().alias("positions"),
            pl.col(f"{prefix}_stated_zip_share").min().alias("min_share"),
        )
        .sort("rows", "stated_county_fips", descending=[True, False])
    )
    pairs = (
        over.group_by(pl.col(stated).alias("stated_county_fips"), county_col)
        .agg(pl.len().alias("rows"), pl.col(certified_col).sum().alias("positions"))
        .sort("rows", "stated_county_fips", descending=[True, False])
    )
    placed = (
        df.filter(status == ADDRESS_PLACED)
        .group_by(year_col, county_col)
        .agg(pl.len().alias("rows"), pl.col(certified_col).sum().alias("positions"))
        .sort(year_col, county_col)
    )
    pinned = (
        df.filter(pl.col(reason).is_in(list(ADDRESS_PIN_REASONS)))
        .group_by(
            year_col,
            pl.when(pl.col(reason) == ADDRESS_SITE_PINNED)
            .then(pl.lit("site_parcel"))
            .otherwise(pl.lit("address_records"))
            .alias("evidence"),
            pl.col(stated).alias("stated_county_fips"),
            county_col,
        )
        .agg(pl.len().alias("rows"), pl.col(certified_col).sum().alias("positions"))
        .sort(year_col, "evidence", "stated_county_fips", county_col, nulls_last=True)
    )
    return {
        "rule": (
            "Each Georgia worksite street address was located with the Census "
            f"Geocoder ({GEOCODER_BENCHMARK}, {GEOCODER_VINTAGE}). A match is "
            "certain when the geocoder returns Match, its matched ZIP equals the "
            "worksite ZIP, it is Exact or its house number and street equal the "
            "worksite's after normalization, and it lies in Georgia. The matched "
            "block's county fills a blank DOL county, and replaces a different "
            "DOL county only when a second sign agrees DOL is wrong: DOL's "
            f"county holds under {ADDRESS_OVERRIDE_MAX_STATED_SHARE:.0%} of the "
            "worksite ZIP's 2020 population, or the geocoded point lies at least "
            f"{ADDRESS_MIN_BOUNDARY_DISTANCE_M:.0f} m from DOL's county (2020 "
            "TIGER county boundaries) in a county holding some of the ZIP's "
            "population, or independent property records confirm "
            "the address's county (ADDRESS_GEOCODE_CONFIRMATIONS); a match whose "
            "quadrant differs counts only with the ZIP test, and addresses whose "
            "geocode independent records contradict are excluded "
            "(ADDRESS_GEOCODE_EXCLUSIONS). Otherwise DOL's county is kept "
            "(disputed). An address with no certain match (none, or one "
            "ADDRESS_GEOCODE_EXCLUSIONS sets aside) whose county the "
            "county's own parcel or address-point records settle "
            "(ADDRESS_COUNTY_PINS) takes that county whatever DOL wrote "
            "(reason county_pinned_by_property_records); so does a landmark "
            "site whose county parcel is not indexed under DOL's street text "
            "but was found by owner name or map location and is corroborated "
            "by an independent source (ADDRESS_SITE_PINS, reason "
            "county_pinned_by_site_parcel). "
            "Other rows without a certain match keep DOL's county and go to the "
            "ZIP-based rule."
        ),
        "by_year": by_year,
        "totals": tally(df),
        "county_moves": [
            {
                "stated_county_fips": s,
                "new_county_fips": n,
                "rows": int(r),
                "positions_certified": int(pos),
            }
            for s, n, r, pos in pairs.iter_rows()
        ],
        "disputed_county_pairs": [
            {
                "stated_county_fips": s,
                "address_county_fips": a,
                "rows": int(r),
                "positions_certified": int(pos),
                "min_stated_zip_share": None if m is None else round(float(m), 4),
            }
            for s, a, r, pos, m in disputed.iter_rows()
        ],
        "placed_by_year_county": [
            {
                "fiscal_year": int(y),
                "county_fips": c,
                "rows": int(r),
                "positions_certified": int(pos),
            }
            for y, c, r, pos in placed.iter_rows()
        ],
        "pinned_by_year_county": [
            {
                "fiscal_year": int(y),
                "evidence": e,
                "stated_county_fips": s,
                "pinned_county_fips": c,
                "rows": int(r),
                "positions_certified": int(pos),
            }
            for y, e, s, c, r, pos in pinned.iter_rows()
        ],
        "overrides": [
            {
                "fiscal_year": r[year_col],
                "case_number": r[case_col],
                "stated_county": r[county_name_col],
                "stated_county_fips": r[stated],
                "new_county_fips": r[county_col],
                "worksite_city": r[city_col],
                "worksite_postal_code": r[zip_col],
                "positions_certified": r[certified_col],
                "positions_requested": r[requested_col],
                "matched_on": r[reason],
                "stated_county_zip_share": (
                    None
                    if r[f"{prefix}_stated_zip_share"] is None
                    else round(float(r[f"{prefix}_stated_zip_share"]), 4)
                ),
                "distance_to_dol_county_m": (
                    None
                    if r[f"{prefix}_dol_county_distance_m"] is None
                    else round(float(r[f"{prefix}_dol_county_distance_m"]))
                ),
                "corroborated_by": r[f"{prefix}_corroboration"],
            }
            for r in over.iter_rows(named=True)
        ],
    }


def zip_rule_address_agreement(
    df: pl.DataFrame,
    *,
    prefix: str = "address",
    zip_col: str = "WORKSITE_POSTAL_CODE",
    city_col: str = "WORKSITE_CITY",
    certified_col: str = "_certified",
    evidence: CountyOverrideEvidence | None = None,
) -> dict:
    """Where the ZIP rule WOULD have acted on an address-settled row.

    Runs :func:`override_certain_county_conflicts` on DOL's stated county of
    every row the address settled (never applied) and cross-tabulates what
    the ZIP rule would have done against the address's county: agreement with
    the ZIP's dominant county, with DOL's county, or neither. This is the
    independent check of both rules on the rows where both have evidence.
    """
    settled = df.filter(address_settled_expr(prefix)).select(
        pl.col(f"{prefix}_stated_fips").alias("_probe_county"),
        pl.col(f"{prefix}_geocode_fips").alias("_address_county"),
        zip_col,
        city_col,
        certified_col,
    )
    probe = override_certain_county_conflicts(
        settled,
        county_col="_probe_county",
        zip_col=zip_col,
        city_col=city_col,
        prefix="_probe",
        evidence=evidence,
    ).filter(pl.col("_probe_status").is_not_null())
    outcome = (
        pl.when(pl.col("_address_county") == pl.col("_probe_zip_county_fips"))
        .then(pl.lit("address_agrees_with_zip_county"))
        .when(pl.col("_address_county") == pl.col("_probe_stated_fips"))
        .then(pl.lit("address_agrees_with_dol_county"))
        .otherwise(pl.lit("address_agrees_with_neither"))
    )
    tab = (
        probe.group_by(
            pl.col("_probe_status").alias("zip_rule"), outcome.alias("address")
        )
        .agg(pl.len().alias("rows"), pl.col(certified_col).sum().alias("positions"))
        .sort("zip_rule", "address")
    )
    return {
        "rows_where_zip_rule_would_act": probe.height,
        "crosstab": [
            {"zip_rule": z, "address": a, "rows": int(r), "positions_certified": int(p)}
            for z, a, r, p in tab.iter_rows()
        ],
    }


def address_placement_prose(facts: dict, noun: str = "application") -> str:
    """The contract ``limitations`` passage for the address rule and counts."""
    t = facts["totals"]
    share = t["certain"] / t["rows"] if t["rows"] else 0.0
    cap = f"{ADDRESS_OVERRIDE_MAX_STATED_SHARE:.0%}"
    meters = f"{ADDRESS_MIN_BOUNDARY_DISTANCE_M:.0f} m"
    n_records = t["overridden_by_corroboration"].get(CORROBORATED_BY_RECORDS, 0)
    weak = _plural(t["overridden_quadrant_differs"], noun)
    # Pinned rows carry the status they took; the geocoder sentences net them
    # out and the pin sentence reports them.
    pinned = t.get("pinned", 0)
    moved = t["overridden"] - t.get("pinned_moved", 0)
    moved_positions = t["overridden_positions_certified"] - t.get(
        "pinned_moved_positions_certified", 0
    )
    filled = t["placed"] - t.get("pinned_filled", 0)
    filled_positions = t["placed_positions_certified"] - t.get(
        "pinned_filled_positions_certified", 0
    )
    years = ", ".join(
        f"FY{y} {v['overridden'] - v.get('pinned_moved', 0):,}"
        for y, v in facts["by_year"].items()
        if v["overridden"] - v.get("pinned_moved", 0)
    )
    text = (
        "Worksite counties are checked against the worksite street address. The "
        "Census Bureau's geocoder located the Georgia worksite addresses in 2020 "
        "Census geography and matched "
        f"{_plural(t['certain'], noun)} ({share:.0%}) to the same street address "
        "(house number and street, or intersection) in the same ZIP code. For "
        f"{t['confirmed'] - t.get('pinned_agrees', 0):,} of them the address lies "
        "in DOL's county."
    )
    if moved:
        text += (
            f" For {_plural(moved, noun)} "
            f"({_plural(moved_positions, 'position')} "
            f"certified; {years}) it lies in another county and a second sign "
            "agrees DOL's county is wrong - DOL's county holds under "
            f"{cap} of the worksite ZIP's residents, or the address lies at least "
            f"{meters} from DOL's county, too far for a small placement error to "
            "explain, in a county where some of the ZIP's residents live"
            + (
                ", or property records confirm the address's county "
                f"({_plural(n_records, noun)})"
                if n_records
                else ""
            )
            + " - so the address's county is used"
            + (
                f" (for {weak} whose street quadrant differs from DOL's, only on "
                "the ZIP test)"
                if t["overridden_quadrant_differs"]
                else ""
            )
            + "."
        )
    if filled:
        text += (
            f" It also gives a county to {_plural(filled, noun)} DOL left "
            f"blank ({_plural(filled_positions, 'position')} "
            "certified)."
        )
    if t["disputed"]:
        far = t.get("disputed_far_but_zip_rules_out_address_county", 0)
        text += (
            f" For {_plural(t['disputed'], noun)} "
            f"({_plural(t['disputed_positions_certified'], 'position')} "
            "certified) the address points to another county but lies within "
            f"{meters} of DOL's county"
            + (f" (all but {far:,}, below)" if far else "")
            + ", where a geocoder can err, and DOL's "
            f"county holds at least {cap} of the ZIP's residents"
            + (
                " (or the ZIP is not in the Census crosswalk)"
                if t["disputed_zip_not_in_crosswalk"]
                else ""
            )
            + ", so DOL's county is kept; some are DOL errors and some geocoder "
            "errors, and the geocoder alone cannot tell which."
        )
        if far:
            text += (
                f" {_plural(far, noun)} of them "
                f"{'lies' if far == 1 else 'lie'} farther than {meters} from "
                "DOL's county, but in a county where none of the ZIP's residents "
                "live, so distance alone does not overturn DOL's county there."
            )
    if t["excluded"]:
        text += (
            f" {_plural(t['excluded'], noun)} "
            f"({_plural(t['excluded_positions_certified'], 'position')} "
            "certified) at addresses where county tax or property records "
            "contradict the geocoder are set aside, so DOL's county stands."
        )
    if pinned:
        agrees = t.get("pinned_agrees", 0)
        site = t.get("site_pinned", 0)
        p_moved, p_filled = t.get("pinned_moved", 0), t.get("pinned_filled", 0)

        def verb(n: int, plural: str) -> str:  # "1 moves", "0 / 2 move"
            return plural + "s" if n == 1 else plural

        text += (
            f" {_plural(pinned, noun)} "
            f"({_plural(t['pinned_positions_certified'], 'position')} certified) "
            f"{'is' if pinned == 1 else 'are'} at addresses the geocoder "
            "cannot match (or matches in a county the records contradict) "
            "whose county the county's own tax-parcel and address-point "
            "records settle"
            + (
                f" ({site:,} at landmark sites whose county parcel is filed "
                "under another address and was found by owner name or map "
                "location, each confirmed by an independent source)"
                if site
                else ""
            )
            + f", and {verb(pinned, 'take')} that county: "
            f"{p_moved:,} "
            f"({_plural(t.get('pinned_moved_positions_certified', 0), 'position')}"
            f") {verb(p_moved, 'move')} from the county DOL gave, "
            f"{p_filled:,} {verb(p_filled, 'fill')} a county DOL left blank, and "
            f"{agrees:,} {verb(agrees, 'confirm')} DOL's county."
        )
    return text


def address_column_prose(facts: dict, noun: str = "application") -> str:
    """One sentence for the ``county_fips`` column description."""
    t = facts["totals"]
    moved = t["overridden"] - t.get("pinned_moved", 0)
    filled = t["placed"] - t.get("pinned_filled", 0)
    text = (
        "Where the worksite street address geocodes with certainty to another "
        "county and a second sign agrees (DOL's county holds under "
        f"{ADDRESS_OVERRIDE_MAX_STATED_SHARE:.0%} of the worksite ZIP's "
        f"residents, or the address lies at least "
        f"{ADDRESS_MIN_BOUNDARY_DISTANCE_M:.0f} m from DOL's county in a county "
        "holding some of the ZIP's residents), the "
        f"address's county replaces DOL's ({_plural(moved, noun)}); "
        f"it also fills {filled:,} counties DOL left blank."
    )
    if t.get("pinned", 0):
        site = t.get("site_pinned", 0)
        text += (
            " At addresses the geocoder cannot match (or matches in a county "
            "the records contradict), the county's own tax-parcel records set "
            f"the county ({_plural(t['pinned'], noun)}: {t['pinned_moved']:,} "
            f"moved from DOL's county, {t['pinned_filled']:,} filled where DOL "
            "left it blank"
            + (
                f"; at {site:,} of them, landmark sites, a parcel found by owner "
                "name or map location and confirmed by an independent source"
                if site
                else ""
            )
            + ")."
        )
    return text


# =============================================================================
# SOC codes
# =============================================================================


def normalize_soc_code_expr(col: str | pl.Expr) -> pl.Expr:
    """Reduce an OFLC SOC code to the 7-character SOC ``NN-NNNN``.

    ``45-2092.00`` → ``45-2092``; O*NET detail codes (``45-2092.02``) fold
    to their SOC; whitespace anywhere in the code is dropped (``4 7-2061.00``
    → ``47-2061``). The hyphen is required: a hyphen-less ``452092`` is
    NULL, since a bare 6-digit number can be an Excel-mangled date serial or
    an industry code rather than a SOC. Anything that is not a 2+4-digit SOC
    pattern is NULL — the caller must count those as unmapped.
    """
    expr = pl.col(col) if isinstance(col, str) else col
    s = expr.cast(pl.Utf8).str.replace_all(r"\s+", "")
    major = s.str.extract(r"^(\d{2})-\d{4}(?:\.\d{2})?$", 1)
    minor = s.str.extract(r"^\d{2}-(\d{4})(?:\.\d{2})?$", 1)
    return pl.when(major.is_not_null()).then(major + "-" + minor).otherwise(None)


# =============================================================================
# Safe xlsx reader
# =============================================================================


class MissingColumnError(KeyError):
    """A required column is absent from a workbook's header."""


@dataclass(frozen=True)
class OflcSheet:
    """A projected, all-string read of one OFLC workbook's data sheet."""

    df: pl.DataFrame
    path: Path
    sheet_name: str
    sheet_rows: int  # data rows the sheet declares below its header
    blank_rows_dropped: int  # rows NULL in every projected column
    resolved_columns: dict[str, str]  # canonical name -> header as spelled
    header: tuple[str, ...]


def _resolve_columns(
    header: Sequence[str],
    columns: Mapping[str, Sequence[str]],
) -> dict[str, str]:
    by_upper: dict[str, str] = {}
    for name in header:
        by_upper.setdefault(name.strip().upper(), name)
    resolved: dict[str, str] = {}
    for canonical, candidates in columns.items():
        for cand in (canonical, *candidates):
            hit = by_upper.get(cand.strip().upper())
            if hit is not None:
                resolved[canonical] = hit
                break
    return resolved


def read_oflc_workbook(
    path: str | Path,
    columns: Sequence[str] | Mapping[str, Sequence[str]],
    *,
    optional: Iterable[str] = (),
    sheet: int | str = 0,
    drop_blank_rows: bool = True,
) -> OflcSheet:
    """Read the projected columns of an OFLC workbook's sheet as strings.

    ``columns`` is either a list of header names or a mapping of canonical
    name → alternative spellings (``{"TOTAL_WORKSITE_RECORDS":
    ["TOTAL_WORKSITES_RECORDS"]}``); matching is case-insensitive and
    whitespace-trimmed. The output columns carry the canonical names.
    Canonical names in ``optional`` that the header lacks are added as NULL
    string columns; any other missing name raises :class:`MissingColumnError`.

    Every projected column is read as **string** (no dtype inference, so an
    Excel error cell such as ``#NAME?`` becomes NULL instead of aborting the
    read). Convert with :func:`parse_number_expr` / :func:`parse_excel_date_expr`.

    Only one workbook is held in memory per call; the ``fastexcel`` reader is
    released before returning.

    Raises:
        MissingColumnError: a required column is not in the header.
    """
    import fastexcel  # local import: only the OFLC transforms need it

    src = Path(path)
    spec: dict[str, Sequence[str]] = (
        dict(columns) if isinstance(columns, Mapping) else {c: () for c in columns}
    )
    optional_set = set(optional)
    unknown_optional = optional_set - set(spec)
    if unknown_optional:
        raise ValueError(f"optional names not in columns: {sorted(unknown_optional)}")

    reader = fastexcel.read_excel(str(src))
    try:
        peek = reader.load_sheet(sheet, n_rows=0)
        header = tuple(c.name for c in peek.available_columns())
        sheet_name = peek.name
        sheet_rows = int(peek.total_height)
        resolved = _resolve_columns(header, spec)
        missing = [c for c in spec if c not in resolved and c not in optional_set]
        if missing:
            raise MissingColumnError(
                f"{src.name} [{sheet_name}]: required column(s) not in header: "
                f"{missing}"
            )
        use = list(dict.fromkeys(resolved.values()))
        loaded = reader.load_sheet(sheet, use_columns=use, dtypes="string")
        raw = loaded.to_polars()
    finally:
        del reader

    df = raw.select(
        [pl.col(src_name).alias(canon) for canon, src_name in resolved.items()]
    )
    absent = [c for c in spec if c not in resolved]
    if absent:
        df = df.with_columns([pl.lit(None, dtype=pl.Utf8).alias(c) for c in absent])
    df = df.select(list(spec))

    blank = 0
    if drop_blank_rows and df.width:
        all_null = pl.all_horizontal([pl.col(c).is_null() for c in df.columns])
        blank = int(df.select(all_null.sum()).item())
        if blank:
            df = df.filter(~all_null)
    logger.info(
        "Read %s [%s]: %d rows x %d cols (sheet declares %d; %d blank dropped)",
        src.name,
        sheet_name,
        df.height,
        df.width,
        sheet_rows,
        blank,
    )
    return OflcSheet(
        df=df,
        path=src,
        sheet_name=sheet_name,
        sheet_rows=sheet_rows,
        blank_rows_dropped=blank,
        resolved_columns=resolved,
        header=header,
    )


def parse_number_expr(col: str | pl.Expr) -> pl.Expr:
    """String → ``Float64``: trims, drops thousands separators; junk is NULL.

    Callers that need integers check integrality before casting (a count of
    ``2.5`` is a parse problem, not a value to round).
    """
    expr = pl.col(col) if isinstance(col, str) else col
    s = expr.cast(pl.Utf8).str.strip_chars().str.replace_all(",", "")
    return pl.when(s == "").then(None).otherwise(s).cast(pl.Float64, strict=False)


def parse_excel_date_expr(col: str | pl.Expr) -> pl.Expr:
    """String → ``Date`` for the renderings calamine produces for OFLC dates.

    Handles ``2025-08-18``, ``2025-08-18 00:00:00`` / ``2019-10-01 08:08:38``
    / ``… .690`` (the time part is dropped) and Excel serial numbers
    (``45887`` / ``45887.5`` → days after 1899-12-30). Anything else is NULL.
    """
    expr = pl.col(col) if isinstance(col, str) else col
    s = expr.cast(pl.Utf8).str.strip_chars()
    iso = s.str.extract(r"^(\d{4}-\d{2}-\d{2})", 1).str.to_date(
        "%Y-%m-%d", strict=False
    )
    serial = s.str.extract(r"^(\d{4,5})(?:\.\d+)?$", 1).cast(pl.Int64, strict=False)
    from_serial = pl.lit(date(1899, 12, 30)) + pl.duration(days=serial)
    return (
        pl.when(iso.is_not_null())
        .then(iso)
        .when(serial.is_not_null())
        .then(from_serial.cast(pl.Date))
        .otherwise(None)
    )


__all__ = [
    "CONFLICT_CITY_AMBIGUOUS",
    "CONFLICT_CITY_NOT_CORROBORATED",
    "CONFLICT_ZIP_SPLIT",
    "COUNTY_KNOWN_CONFLICT",
    "COUNTY_OVERRIDDEN",
    "COUNTY_OVERRIDE_MIN_ZIP_SHARE",
    "FISCAL_YEAR_FILENAME_RE",
    "FISCAL_YEAR_START_MONTH",
    "GEORGIA_COUNTY_SPELLINGS",
    "ZIP_CROSSWALK_PATH",
    "DecisionWindowReport",
    "DuplicateFiscalYearError",
    "FiscalYearFile",
    "FiscalYearFilenameError",
    "FiscalYearWindowError",
    "OVERRIDE_CITY_IS_CENSUS_PLACE",
    "OVERRIDE_CITY_IS_USPS_ZIP_NAME",
    "CountyOverrideEvidence",
    "MissingColumnError",
    "OflcSheet",
    "UnmatchedGeorgiaCountyError",
    "add_georgia_county_fips",
    "census_place_city_expr",
    "check_decision_date_window",
    "county_override_column_prose",
    "county_override_counts",
    "county_override_facts",
    "county_override_prose",
    "fiscal_year_expr",
    "fiscal_year_window",
    "load_county_override_evidence",
    "load_zip_county_lookup",
    "normalize_place_text_expr",
    "normalize_soc_code_expr",
    "normalize_worksite_county_expr",
    "normalize_zip5_expr",
    "parse_excel_date_expr",
    "parse_fiscal_year_filename",
    "parse_number_expr",
    "override_certain_county_conflicts",
    "read_oflc_workbook",
    "recover_county_from_zip",
    "select_fiscal_year_files",
    "usps_zip_city_expr",
]

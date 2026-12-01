"""Transform NHTSA FARS national crash files into traffic_fatalities.

One row per calendar year for Georgia and per year x county for all 159
counties: the number of people killed in motor-vehicle crashes on public
roads (``num_deaths``, the key metric) and the number of fatal crashes they
died in (``num_fatal_crashes``), by the county where the crash happened,
2000-2024. FARS (the Fatality Analysis Reporting System) is NHTSA's census of
every crash on a trafficway open to the public in which someone died within
30 days.

Bronze: ``data/bronze/health/injury/traffic_fatalities/FARS{YYYY}NationalCSV
.zip``, one national archive per data year (structure doc + catalog entry F2
of ``docs/health-data-sources.md``). The expected files are pinned to the
downloader's ``YEARS``; a missing or an extra zip stops the run. Only the
crash file is read (``accident.csv``; its path and letter case inside the zip
vary by year, so ``read_bronze_file(..., zip_member="accident.csv")`` finds it
by case-insensitive file name). The person, vehicle and auxiliary members are
not read.

Measure-family verdict (§2a; the structure doc's Measure-Family Assessment,
SINGLE TOPIC): one event, the fatal crash. ``num_deaths`` (sum of ``FATALS``)
and ``num_fatal_crashes`` (count of crash records) are two statistics over the
same crash records (criterion 4, same-event variant); every death belongs to
exactly one crash and every crash has at least one death, so deaths >= crashes
on every row. Not in this table: ``PERSONS``, ``PEDS``, ``DRUNK_DR`` and the
other crash-file counts (people and vehicles involved, not deaths), and
person-level splits (pedestrians, alcohol), which would be separate topics.

Key metric (§4c): ``num_deaths`` (``count``), the public-health headline. A
count key metric has no ``metric_component``. No per-100,000 rate: it would
need a county population series for 2000-2024 across three Census vintages,
which this topic does not read (deferred; ``limitations`` says counts are not
comparable across counties without one).

Design (decided at transform time, 2026-10-28):

1. Geography: one Georgia row a year (``county_fips`` and ``tract_geoid``
   NULL), built from every Georgia crash record, and one row per county for
   all 159 counties every year. FARS is a census of fatal crashes, so a
   county with no fatal crash in a year is a real zero: those counties (4 to
   13 a year) get explicit 0 rows (``zero_is_real`` stays true), so county
   trends have no gaps.
2. County codes: FARS ``COUNTY`` is the 3-digit county FIPS code within the
   state, written unpadded (Fulton ``121``); ``county_fips`` = ``'13'`` +
   ``COUNTY`` zero-padded to 3, checked against the global counties
   dimension. Codes ``0`` (2001, 2004, 2005, 2006) and ``999`` (2002) are not
   counties (FARS documents 997-999 as unknown; ``0`` is treated the same):
   those crashes count in the Georgia row only. They are recorded on the
   manifest (``unknown_county_crashes``: year, code, crashes, deaths), named
   in ``limitations``, and pinned by a quality check, so county rows fall
   short of the Georgia row by exactly those crashes and deaths. Any other
   code missing from the dimension stops the run.
3. Final versus preliminary: 2000-2023 are NHTSA Final Files, 2024 is the
   Annual Report File (ARF), preliminary until NHTSA replaces it with the
   2024 Final File. The status is a column, ``file_status`` (``final`` /
   ``annual_report_file``), outside the row grain (``exclude_from_grain``,
   the ``population_mismatch_flag`` / ``ccrpi_flag`` pattern): it describes
   the year's file, so every row of a year carries the same value. Why a
   column and not only prose: it is machine-readable per row (a REST/MCP
   caller can filter ``file_status=final``, and every row served from the
   preliminary year says so), while ``limitations`` and the ``year``
   description alone would be lost on a consumer that reads only rows. Why
   outside the grain: a grain categorical with no total would force every
   Data Explorer and Data Talk query to pick one status and cut the series
   in two; outside the grain it is a filter and an attribute, never a
   breakdown. The years come from the downloader's ``ARF_YEARS`` (the single
   source the provenance is written from); the enum is fixed
   (``validValues``), so a refresh that leaves no ARF year keeps the schema.
4. ``year`` is FARS's ``YEAR``, the crash year, asserted equal to the file
   year; a person who died within 30 days of a late-December crash counts in
   the crash's year. No ``year_meaning``: the year is when the crashes
   happened.
5. Small cells: FARS suppresses nothing and the health domain inherits each
   publisher's rule, so every count is published as is
   (``suppressed_to_null=False``, ``zero_is_real=True``).

Reading: every year is read with ``encoding="utf8-lossy"`` and all columns as
text (``infer_schema_length=0``). The 2019 and 2020 crash files are not valid
UTF-8 (23 and 34 lines with Latin-1 bytes, all in other states' rows); a
strict read fails over to the reader's pandas path, which infers types, so
the lossy read keeps the polars path and turns those bytes into U+FFFD. The
run asserts that every column came back as text and that no Georgia row holds
a U+FFFD (the national count per year is on the manifest). Polars strips the
UTF-8 BOM that starts the 2021 and 2022 files (the first column reads
``STATE``; the era signature would fail otherwise). Read loss is recorded per
file and any loss stops the run (none today: every file parses as many
records as it has data lines). Casts are strict: the five columns used are
integer codes with no suppression markers, so a non-numeric or empty cell is
a source change and stops the run.

Filters: only the state filter (``STATE == 13``), recorded per year via
``record_filtered`` (``state_not_georgia``) with the national row count as
the year's bronze count, so bronze = Georgia crash records + filtered per
year. Gold rows are aggregates (1 state + 159 county rows a year); the
manifest's ``per_year`` note reconciles each year's Georgia crash records and
deaths with the state row, the county rows and the unknown-county crashes.

Dedup tie-break: none needed, and none silent. A crash is one record keyed by
``ST_CASE``, unique within a year (asserted; a duplicate stops the run rather
than being dropped), so aggregation yields one row per key by construction.
The collision guard and ``deduplicate_by_levels(..., sort_col="num_deaths")``
are a documented no-op that would keep the row with more deaths if a key
ever repeated.

§4b masks: none. Every crash record has ``FATALS`` 1-7 (asserted >= 1: a
fatal-crash record with no death is impossible and stops the run instead of
being summed), every ``ST_CASE`` starts with Georgia's state code (13xxxx),
and ``YEAR`` equals the file year in every file.

Quality checks authored (§15b): deaths >= crashes on every row; zero deaths
exactly when zero crashes; a complete grid (one Georgia row and 159 county
rows a year); county rows summing to the Georgia row less exactly the
unknown-county crashes and deaths of each year; metrics never NULL;
``file_status`` constant within a year and ``annual_report_file`` only after
every final year; ``tract_geoid`` always NULL; year >= 2000.

Usage:
    uv run python -m src.etl.health.injury.traffic_fatalities.transform
"""

from __future__ import annotations

import logging
from pathlib import Path

import polars as pl

from src.etl.health.injury.download import ARF_YEARS, LANDING_PAGE, YEARS
from src.utils.crosswalks import load_counties_dimension
from src.utils.metadata import write_data_dictionary
from src.utils.readers import read_bronze_file
from src.utils.transformers import (
    HEALTH_DETAIL_LEVEL_FILES,
    TransformManifest,
    assert_no_natural_key_collisions,
    deduplicate_by_levels,
    detect_era_by_columns,
    export_to_parquet,
    harmonize_columns,
    null_aggregate_geography,
    validate_output,
)
from src.utils.validators import (
    HEALTH_DOMAIN_CONFIG,
    check_null_rate_spikes,
    run_topic_validation,
)

logger = logging.getLogger(__name__)

# =============================================================================
# 1. Configuration
# =============================================================================

TOPIC = "traffic_fatalities"
BRONZE_DIR = Path("data/bronze/health/injury/traffic_fatalities")
GOLD_DIR = Path("data/gold/health/traffic_fatalities")

BRONZE_FILE_TEMPLATE = "FARS{year}NationalCSV.zip"
# The crash file; its path (zip root or FARS{YYYY}NationalCSV/) and letter
# case vary by year, so the reader matches this file name case-insensitively.
ACCIDENT_MEMBER = "accident.csv"
# Lossless for valid UTF-8; turns the 2019/2020 Latin-1 bytes (other states'
# rows only, checked per run) into U+FFFD instead of failing to pandas.
ENCODING = "utf8-lossy"
REPLACEMENT_CHAR = "\ufffd"

GEORGIA_STATE_FIPS = 13
FIRST_HEALTH_YEAR = 2000  # domain floor (src/etl/health/CLAUDE.md, Year semantics)
NUM_GEORGIA_COUNTIES = 159
# FARS county codes that name no county: 997-999 unknown / not reported (FARS
# manual); 0 appears in 2001 and 2004-2006 and is treated the same. Crashes
# with these codes count in the Georgia row only.
UNKNOWN_COUNTY_CODES = (0, 997, 998, 999)

# The five crash-file columns used; present under these names in every year
# (all 13 column-set eras of the structure doc), so one signature guards all.
REQUIRED_COLUMNS = ["STATE", "ST_CASE", "COUNTY", "YEAR", "FATALS"]
ERA_SIGNATURES = {"accident_file": REQUIRED_COLUMNS}

FINAL = "final"
ANNUAL_REPORT_FILE = "annual_report_file"
FILE_STATUS_VALUES = [FINAL, ANNUAL_REPORT_FILE]

# =============================================================================
# 2. Gold schema
# =============================================================================

KEY_METRIC = "num_deaths"
CRASHES = "num_fatal_crashes"
FILE_STATUS = "file_status"

METRIC_COLUMNS = [KEY_METRIC, CRASHES]
STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "tract_geoid",
    *METRIC_COLUMNS,
    FILE_STATUS,
    "detail_level",
]
TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "tract_geoid": pl.Utf8,
    KEY_METRIC: pl.Int64,
    CRASHES: pl.Int64,
    FILE_STATUS: pl.Utf8,
    "detail_level": pl.Utf8,
}

NATURAL_KEYS = ["year", "county_fips", "tract_geoid"]
DEDUP_KEYS = {"state": ["year"], "county": ["year", "county_fips"]}


# =============================================================================
# 3. Quality checks (§15b)
# =============================================================================

_METRICS_NOT_NULL = f"{KEY_METRIC} IS NOT NULL AND {CRASHES} IS NOT NULL"


def _unknown_county_values(unknown: pl.DataFrame) -> str:
    """SQL relation (year, crashes, deaths) of the unknown-county crashes."""
    per_year = (
        unknown.group_by("year")
        .agg(pl.col("crashes").sum(), pl.col("deaths").sum())
        .sort("year")
    )
    if per_year.height == 0:
        return "(SELECT NULL::INTEGER AS year, 0 AS crashes, 0 AS deaths WHERE FALSE)"
    rows = ", ".join(f"({y}, {c}, {d})" for y, c, d in per_year.iter_rows())
    return f"(VALUES {rows}) AS u(year, crashes, deaths)"


def quality_checks(unknown: pl.DataFrame) -> list[dict]:
    """The topic's cross-column invariants, with this run's unknown crashes."""
    unknown_desc = (
        "; ".join(
            f"{y}: {c} crash(es), {d} death(s)"
            for y, c, d in unknown.group_by("year")
            .agg(pl.col("crashes").sum(), pl.col("deaths").sum())
            .sort("year")
            .iter_rows()
        )
        or "none"
    )
    return [
        {
            "name": "deaths_at_least_crashes",
            "description": (
                f"{KEY_METRIC} >= {CRASHES} on every row: every fatal crash "
                "killed at least one person."
            ),
            "dimension": "accuracy",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {_METRICS_NOT_NULL}"
                f" AND {KEY_METRIC} < {CRASHES}"
            ),
            "mustBe": 0,
        },
        {
            "name": "zero_deaths_exactly_when_zero_crashes",
            "description": (
                f"{KEY_METRIC} is 0 exactly when {CRASHES} is 0 (a county "
                "with no fatal crash that year)."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {_METRICS_NOT_NULL}"
                f" AND (({KEY_METRIC} = 0) <> ({CRASHES} = 0))"
            ),
            "mustBe": 0,
        },
        {
            "name": "complete_grid_each_year",
            "description": (
                "Every year has exactly one Georgia row (county_fips NULL) and "
                f"one row for each of the {NUM_GEORGIA_COUNTIES} counties "
                "(zeros included: FARS is a census of fatal crashes)."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year,"
                " COUNT(*) FILTER (WHERE county_fips IS NULL) AS state_rows,"
                " COUNT(DISTINCT county_fips) AS counties, COUNT(*) AS n"
                " FROM {object} GROUP BY year)"
                f" WHERE state_rows <> 1 OR counties <> {NUM_GEORGIA_COUNTIES}"
                f" OR n <> {NUM_GEORGIA_COUNTIES + 1}"
            ),
            "mustBe": 0,
        },
        {
            "name": "county_rows_sum_to_state_less_unknown_county",
            "description": (
                "Per year, the Georgia row minus the sum of the county rows "
                "equals exactly the crashes and deaths whose FARS county code "
                f"names no county (counted in the Georgia row only): "
                f"{unknown_desc}; 0 in every other year."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year,"
                f" MAX(CASE WHEN county_fips IS NULL THEN {CRASHES} END)"
                " AS state_crashes,"
                f" SUM(CASE WHEN county_fips IS NOT NULL THEN {CRASHES} END)"
                " AS county_crashes,"
                f" MAX(CASE WHEN county_fips IS NULL THEN {KEY_METRIC} END)"
                " AS state_deaths,"
                f" SUM(CASE WHEN county_fips IS NOT NULL THEN {KEY_METRIC} END)"
                " AS county_deaths"
                " FROM {object} GROUP BY year) t"
                f" LEFT JOIN {_unknown_county_values(unknown)} USING (year)"
                " WHERE t.state_crashes - t.county_crashes"
                " <> COALESCE(u.crashes, 0)"
                " OR t.state_deaths - t.county_deaths <> COALESCE(u.deaths, 0)"
                " OR t.state_crashes IS NULL OR t.county_crashes IS NULL"
            ),
            "mustBe": 0,
        },
        {
            "name": "metrics_never_null",
            "description": (
                "FARS publishes every crash with no suppression and county "
                "rows with no crash are 0, so a NULL count can only be a "
                "transform defect."
            ),
            "dimension": "completeness",
            "query": f"SELECT COUNT(*) FROM {{object}} WHERE NOT ({_METRICS_NOT_NULL})",
            "mustBe": 0,
        },
        {
            "name": "file_status_constant_within_year",
            "description": (
                f"{FILE_STATUS} describes the year's FARS file, so every row "
                "of a year carries the same, non-NULL value."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year FROM {object} GROUP BY year"
                f" HAVING COUNT(DISTINCT {FILE_STATUS}) <> 1"
                f" OR COUNT(*) FILTER (WHERE {FILE_STATUS} IS NULL) > 0)"
            ),
            "mustBe": 0,
        },
        {
            "name": "annual_report_file_only_after_final_years",
            "description": (
                "NHTSA finalizes years in order, so an Annual Report File "
                "(preliminary) year is later than every Final File year."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object}"
                f" WHERE {FILE_STATUS} = '{ANNUAL_REPORT_FILE}' AND year <="
                " (SELECT COALESCE(MAX(year), 0) FROM {object}"
                f" WHERE {FILE_STATUS} = '{FINAL}')"
            ),
            "mustBe": 0,
        },
        {
            "name": "tract_geoid_always_null",
            "description": (
                "Structural fact: FARS crashes are aggregated to state and "
                "county only, so tract_geoid is NULL on every row."
            ),
            "dimension": "consistency",
            "query": "SELECT COUNT(*) FROM {object} WHERE tract_geoid IS NOT NULL",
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
    ]


# =============================================================================
# 4. Contract prose
# =============================================================================


def _years_text(years: list[int]) -> str:
    """'2001, 2004 and 2006' from a sorted list of years."""
    words = [str(y) for y in years]
    return words[0] if len(words) == 1 else f"{', '.join(words[:-1])} and {words[-1]}"


def _unknown_text(unknown: pl.DataFrame) -> str:
    """Prose for the unknown-county crashes, grouped by code."""
    if unknown.height == 0:
        return "No crash has an unknown county code, so county rows add up to it."
    crashes, deaths = unknown["crashes"].sum(), unknown["deaths"].sum()
    by_code = (
        unknown.group_by("county_code")
        .agg(pl.col("year").sort())
        .sort("county_code")
        .iter_rows()
    )
    codes = "; ".join(f"code {c} in {_years_text(ys)}" for c, ys in by_code)
    return (
        f"County rows fall short of the Georgia row by exactly {crashes} "
        f"crashes ({deaths} deaths) whose county FARS left unknown ({codes}), "
        "counted in the Georgia row only."
    )


def limitations_text(facts: dict) -> str:
    """Contract limitations, with the figures measured in this run.

    Data Talk grounds on a 500-char prefix: crash location, the preliminary
    year and the real zeros lead.
    """
    arf = facts["arf_years"]
    arf_sentence = (
        f"{_years_text(arf)} is NHTSA's preliminary Annual Report File "
        f"({FILE_STATUS} '{ANNUAL_REPORT_FILE}'): its counts will change when "
        "NHTSA replaces it with the Final File, about a year later. "
        if arf
        else "Every year is an NHTSA Final File. "
    )
    return (
        "Counted where the crash happened, not where the people killed lived, "
        "so county figures differ from death-certificate counts by county of "
        "residence (such as DPH OASIS motor vehicle deaths). "
        + arf_sentence
        + "FARS is a census of fatal crashes, so every county has a row every "
        "year and a 0 is a real zero "
        f"({facts['min_zero_counties']} to {facts['max_zero_counties']} "
        "counties a year had no fatal crash). "
        "Final files are revised too: NHTSA re-posts past years' files (the "
        "files read here were posted 2026-02-04 for 2000-2020, 2026-04-01 "
        "for 2022 and 2023, and 2026-06-24 for 2021), and the 2023 national "
        "total moved from 40,901 to 41,025 when it became final. "
        + _unknown_text(facts["unknown"])
        + " Only crashes involving a motor vehicle in transport on a "
        "trafficway open to the public, in which someone (a vehicle occupant "
        "or not, such as a pedestrian or cyclist) died within 30 days, are "
        "counted; crashes on private property such as driveways and parking "
        "lots are not. A death is counted in the year of the crash. Counts "
        "only, no rate: counties differ greatly in population and traffic, "
        "so compare them per resident with a population from the census "
        "topics (a rate so made is our calculation, not NHTSA's). Small "
        "counties have few deaths and swing from year to year. Deaths come "
        f"in clusters (up to {facts['max_fatals']} in one crash, though "
        f"about {facts['one_death_in_ten']} in 10 fatal crashes killed one "
        "person), so they are not independent events and a test that treats "
        "them as such overstates its certainty. These files are as retrieved "
        "2026-10-24. tract_geoid is always NULL."
    )


USAGE = (
    "Star-schema fact table at state and county grain. Join the counties "
    "dimension on county_fips; tract_geoid is always NULL. The Georgia row "
    "(county_fips NULL) is the state total, including crashes whose county "
    "is unknown; never add it to the county rows. County rows cover all 159 "
    f"counties every year, 0 where no fatal crash happened. {KEY_METRIC} and "
    f"{CRASHES} add across counties and years. Filter "
    f"{FILE_STATUS} = '{FINAL}' to leave out the preliminary year. For a "
    "rate per resident, divide by a population from the census topics (our "
    "calculation). Read directly with DuckDB over Parquet."
)

_NEVER_NULL = (
    "Never NULL: FARS publishes every fatal crash with no suppression, and a "
    "county with no fatal crash in a year has a row with 0."
)


def columns() -> list[dict]:
    """The in-code schema declaration (order = gold parquet column order)."""
    return [
        {
            "name": "year",
            "type": "int32",
            "nullable": False,
            "example": 2024,
            "description": (
                "Calendar year of the crash (FARS YEAR, equal to the file's "
                "data year). A person who died within 30 days of a late-"
                "December crash counts in the crash's year. Every year is an "
                "NHTSA Final File except the latest, the preliminary Annual "
                f"Report File (see {FILE_STATUS})."
            ),
        },
        {
            "name": "county_fips",
            "type": "string",
            "example": "13121",
            "description": (
                "5-digit FIPS code of the county where the crash happened "
                "('13' + FARS's 3-digit COUNTY code), NULL on the Georgia "
                "row. Every county has a row every year, 0 when it had no "
                "fatal crash. Crashes whose FARS county code names no county "
                "are counted in the Georgia row only (listed in limitations)."
            ),
            "null_meaning": (
                "Georgia row: the state total, including crashes whose county "
                "is unknown."
            ),
        },
        {
            "name": "tract_geoid",
            "type": "string",
            "description": (
                "Always NULL: crashes are counted by state and county only. "
                "Kept for the health domain's standard key shape."
            ),
            "null_meaning": "Always NULL (no tract figures in this topic).",
        },
        {
            "name": KEY_METRIC,
            "type": "int64",
            "unit": "count",
            "key_metric": True,
            "label": "Traffic Deaths",
            "example": 1403,
            "null_meaning": _NEVER_NULL,
            "short_description": (
                "People killed in motor-vehicle crashes on public roads that "
                "happened in the place during the year."
            ),
            "description": (
                "People killed in motor-vehicle crashes on public roads that "
                "happened in the place (Georgia, or the county) during the "
                "year: the sum of FARS's FATALS, the people who died within 30 "
                "days of the crash, in a vehicle or not (pedestrians and "
                "cyclists included), over the year's crash records. Counted "
                "where the crash happened, not where the person lived. 0 on a "
                "county row is a real zero: no fatal crash in the county that "
                "year."
            ),
        },
        {
            "name": CRASHES,
            "type": "int64",
            "unit": "count",
            "label": "Fatal Crashes",
            "example": 1312,
            "null_meaning": _NEVER_NULL,
            "description": (
                "Fatal crashes that happened in the place during the year: "
                "the number of FARS crash records (one per crash in which at "
                "least one person died within 30 days). Every fatal crash "
                f"killed at least one person, so {KEY_METRIC} is never below "
                "it."
            ),
        },
        {
            "name": FILE_STATUS,
            "type": "string",
            "nullable": False,
            "exclude_from_grain": True,
            "validValues": FILE_STATUS_VALUES,
            "example": FINAL,
            "label": "File Status",
            "short_description": (
                "Whether the year's counts are final or preliminary "
                f"({ANNUAL_REPORT_FILE}: NHTSA's Annual Report File, to be "
                "revised)."
            ),
            "description": (
                "Release status of the year's FARS file, the same on every row "
                f"of a year: {FINAL} (NHTSA's Final File) or "
                f"{ANNUAL_REPORT_FILE} (the Annual Report File, NHTSA's "
                "preliminary release of the latest year, replaced by the "
                "Final File about a year later, when counts change). Describes "
                "the year, not part of the row's key; filter it to "
                f"'{FINAL}' to leave out preliminary counts."
            ),
        },
    ]


# =============================================================================
# 5. Per-file read
# =============================================================================


def _expected_files() -> list[tuple[int, Path]]:
    """Pinned (year, zip) pairs; a missing or an unexpected zip stops the run."""
    expected = {BRONZE_DIR / BRONZE_FILE_TEMPLATE.format(year=y): y for y in YEARS}
    present = set(BRONZE_DIR.glob("*.zip"))
    missing = sorted(p.name for p in set(expected) - present)
    extra = sorted(p.name for p in present - set(expected))
    if missing or extra:
        raise FileNotFoundError(
            f"{BRONZE_DIR}: bronze zips differ from the downloader's YEARS "
            f"(missing {missing}, unexpected {extra})"
        )
    if min(YEARS) < FIRST_HEALTH_YEAR:
        raise ValueError(f"YEARS starts before {FIRST_HEALTH_YEAR}: {min(YEARS)}")
    if not set(ARF_YEARS) <= set(YEARS):
        raise ValueError(f"ARF_YEARS {ARF_YEARS} not all in YEARS")
    return sorted((y, p) for p, y in expected.items())


def _has_replacement_char() -> pl.Expr:
    """Row has a U+FFFD (a byte the lossy UTF-8 decode could not read)."""
    return pl.any_horizontal(
        pl.col(pl.Utf8).str.contains(REPLACEMENT_CHAR, literal=True)
    )


def read_year(
    path: Path, year: int, manifest: TransformManifest
) -> tuple[pl.DataFrame, dict]:
    """Read one year's national crash file; return its Georgia crashes, typed.

    Records the file, its read loss, the national row count as the year's
    bronze count and the non-Georgia rows as a filter. Returns one row per
    Georgia crash (``year``, ``st_case``, ``county_code_raw``,
    ``county_code``, ``fatals``) and the year's read facts.
    """
    df, loss = read_bronze_file(
        path,
        zip_member=ACCIDENT_MEMBER,
        infer_schema_length=0,
        return_loss=True,
        encoding=ENCODING,
    )
    source = f"{path.name}:{loss['member']}"
    manifest.record_read_loss(year, source, loss["raw_rows"], loss["parsed_rows"])
    if loss["parsed_rows"] < loss["raw_rows"]:
        raise ValueError(
            f"{source}: read loss ({loss['raw_rows']:,} data lines, "
            f"{loss['parsed_rows']:,} records parsed); investigate before use"
        )
    era = detect_era_by_columns(df, ERA_SIGNATURES)
    if era is None:
        missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
        raise ValueError(f"{source}: required columns missing {missing}")
    # infer_schema_length=0 reads every column as text; any other dtype means
    # the reader fell back to pandas (which infers types and drops zeros).
    typed_cols = {c: str(t) for c, t in df.schema.items() if t != pl.Utf8}
    if typed_cols:
        raise ValueError(f"{source}: columns not read as text: {typed_cols}")
    manifest.record_file(path, year, era, df.height, df.columns)
    manifest.record_bronze(year, df.height)

    # National file: keep Georgia (STATE is the unpadded state FIPS code).
    # The dropped rows are the other 49 states and DC; bronze stays national.
    df = df.with_columns(pl.col("STATE").cast(pl.Int64, strict=True).alias("_state"))
    is_georgia = pl.col("_state") == GEORGIA_STATE_FIPS
    georgia = df.filter(is_georgia)
    dropped = df.height - georgia.height
    manifest.record_filtered(year, dropped, "state_not_georgia")
    if georgia.height == 0:
        raise ValueError(f"{source}: no Georgia rows")

    # Lossy decoding is safe only while no Georgia row holds a U+FFFD.
    lossy = (
        df.select(_has_replacement_char().alias("_lossy"), is_georgia.alias("_ga"))
        .select(
            pl.col("_lossy").sum().alias("national"),
            (pl.col("_lossy") & pl.col("_ga")).sum().alias("georgia"),
        )
        .row(0, named=True)
    )
    other_states = df.filter(~is_georgia)["_state"].unique().sort().to_list()
    if lossy["georgia"]:
        raise ValueError(f"{source}: {lossy['georgia']} Georgia rows lost bytes")

    crashes = georgia.select(
        pl.col("YEAR").cast(pl.Int32, strict=True).alias("year"),
        pl.col("ST_CASE").cast(pl.Int64, strict=True).alias("st_case"),
        pl.col("COUNTY").alias("county_code_raw"),
        pl.col("COUNTY").cast(pl.Int64, strict=True).alias("county_code"),
        pl.col("FATALS").cast(pl.Int64, strict=True).alias("fatals"),
    )
    _check_crashes(crashes, year, source)
    logger.info(
        f"{source}: {georgia.height:,} Georgia crashes of {df.height:,} "
        f"({dropped:,} rows from {len(other_states)} other states/DC dropped, "
        f"codes {other_states[:3]}...; {lossy['national']} national rows with "
        "undecodable bytes, none in Georgia)"
    )
    facts = {
        "member": loss["member"],
        "national_rows": df.height,
        "national_deaths": int(df["FATALS"].cast(pl.Int64, strict=True).sum()),
        "national_rows_with_undecodable_bytes": int(lossy["national"]),
        "georgia_crash_records": georgia.height,
    }
    return crashes, facts


def _check_crashes(crashes: pl.DataFrame, year: int, source: str) -> None:
    """Hard-fail on a crash record that breaks FARS's structure."""
    nulls = {c: n for c, n in crashes.null_count().row(0, named=True).items() if n}
    if nulls:
        raise ValueError(f"{source}: empty cells in Georgia crashes: {nulls}")
    problems = crashes.select(
        (pl.col("year") != year).sum().alias("year_not_file_year"),
        # ST_CASE = state FIPS x 10,000 + sequence (131101): Georgia's prefix.
        (pl.col("st_case") // 10_000 != GEORGIA_STATE_FIPS)
        .sum()
        .alias("st_case_not_georgia"),
        # A crash is one record: never drop a repeat silently (no tie-break).
        (pl.len() - pl.col("st_case").n_unique()).alias("duplicate_st_case"),
        # A FARS record is a crash in which someone died: FATALS >= 1.
        (pl.col("fatals") < 1).sum().alias("fatals_below_one"),
    ).row(0, named=True)
    bad = {k: v for k, v in problems.items() if v}
    if bad:
        raise ValueError(f"{source}: crash records break FARS structure: {bad}")


# =============================================================================
# 6. County assignment and aggregation
# =============================================================================


def assign_county(
    crashes: pl.DataFrame, counties: list[str], manifest: TransformManifest
) -> tuple[pl.DataFrame, pl.DataFrame]:
    """FARS county code -> 5-digit FIPS; unknown codes -> NULL (state only).

    Returns the crashes with ``county_fips`` and the unknown-county crashes
    per (year, code). Any code that is neither a dimension county nor a FARS
    unknown code stops the run.
    """
    unknown_code = pl.col("county_code").is_in(list(UNKNOWN_COUNTY_CODES))
    # '13' + the 3-digit code: FARS writes the county FIPS unpadded (121).
    fips = (
        pl.when(unknown_code)
        .then(None)
        .otherwise(
            pl.lit(str(GEORGIA_STATE_FIPS))
            + pl.col("county_code").cast(pl.Utf8).str.zfill(3)
        )
    )
    out = crashes.with_columns(fips.alias("county_fips"))
    stray = out.filter(
        pl.col("county_fips").is_not_null() & ~pl.col("county_fips").is_in(counties)
    )
    if stray.height:
        raise ValueError(
            "FARS county codes not in the counties dimension: "
            f"{stray.select('year', 'county_code_raw').unique().sort('year').rows()}"
        )
    code_map = dict(
        out.select("county_code_raw", "county_fips")
        .unique()
        .sort("county_code_raw")
        .iter_rows()
    )
    manifest.record_categorical(
        column="county_fips",
        map_dict=code_map,
        bronze_series=out["county_code_raw"],
        gold_series=out["county_fips"],
    )
    unknown = (
        out.filter(unknown_code)
        .group_by("year", "county_code")
        .agg(pl.len().alias("crashes"), pl.col("fatals").sum().alias("deaths"))
        .sort("year", "county_code")
    )
    manifest.add_note(
        "unknown_county_crashes",
        {
            "rule": (
                f"FARS COUNTY codes {list(UNKNOWN_COUNTY_CODES)} name no "
                "county; these crashes count in the Georgia row only"
            ),
            "crashes": unknown.to_dicts(),
        },
    )
    if unknown.height:
        logger.warning(
            f"{unknown['crashes'].sum()} crashes ({unknown['deaths'].sum()} "
            f"deaths) have an unknown county code, Georgia row only: "
            f"{unknown.rows()}"
        )
    return out, unknown


def _totals(df: pl.DataFrame, keys: list[str]) -> pl.DataFrame:
    """Deaths (sum of FATALS) and crash records per key."""
    return df.group_by(keys).agg(
        pl.col("fatals").sum().cast(pl.Int64).alias(KEY_METRIC),
        pl.len().cast(pl.Int64).alias(CRASHES),
    )


def aggregate(
    crashes: pl.DataFrame, counties: list[str], years: list[int]
) -> pl.DataFrame:
    """One Georgia row a year plus every county every year (0 if no crash)."""
    state = _totals(crashes, ["year"]).with_columns(
        pl.lit(None, dtype=pl.Utf8).alias("county_fips"),
        pl.lit("state").alias("detail_level"),
    )
    # Complete grid: FARS is a census of fatal crashes, so a county-year with
    # no crash record is a real zero, emitted as a 0 row (no gaps in trends).
    grid = pl.DataFrame({"year": years}, schema={"year": pl.Int32}).join(
        pl.DataFrame({"county_fips": counties}, schema={"county_fips": pl.Utf8}),
        how="cross",
    )
    known = crashes.filter(pl.col("county_fips").is_not_null())
    county = grid.join(
        _totals(known, ["year", "county_fips"]),
        on=["year", "county_fips"],
        how="left",
    ).with_columns(
        pl.col(KEY_METRIC, CRASHES).fill_null(0),
        pl.lit("county").alias("detail_level"),
    )
    if county[CRASHES].sum() != known.height:
        raise ValueError("County grid lost crash records in the join")
    return pl.concat([state, county], how="diagonal").with_columns(
        pl.lit(None, dtype=pl.Utf8).alias("tract_geoid")
    )


def add_file_status(df: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """``file_status`` from the downloader's ARF years (all others final)."""
    status_map = {
        str(y): ANNUAL_REPORT_FILE if y in ARF_YEARS else FINAL
        for y in sorted(df["year"].unique().to_list())
    }
    out = df.with_columns(
        pl.col("year").cast(pl.Utf8).replace_strict(status_map).alias(FILE_STATUS)
    )
    manifest.record_categorical(
        column=FILE_STATUS,
        map_dict=status_map,
        bronze_series=out["year"].cast(pl.Utf8),
        gold_series=out[FILE_STATUS],
    )
    return out


def reconcile(
    gold: pl.DataFrame,
    crashes: pl.DataFrame,
    unknown: pl.DataFrame,
    read_facts: dict[int, dict],
    manifest: TransformManifest,
) -> dict:
    """Assert state = counties + unknown per year; note the per-year flow.

    Returns the run facts the limitations prose quotes.
    """
    per_year = (
        gold.group_by("year")
        .agg(
            pl.col(KEY_METRIC)
            .filter(pl.col("detail_level") == "state")
            .sum()
            .alias("state_deaths"),
            pl.col(CRASHES)
            .filter(pl.col("detail_level") == "state")
            .sum()
            .alias("state_crashes"),
            pl.col(KEY_METRIC)
            .filter(pl.col("detail_level") == "county")
            .sum()
            .alias("county_deaths"),
            pl.col(CRASHES)
            .filter(pl.col("detail_level") == "county")
            .sum()
            .alias("county_crashes"),
            ((pl.col("detail_level") == "county") & (pl.col(CRASHES) == 0))
            .sum()
            .alias("counties_without_fatal_crash"),
        )
        .join(
            unknown.group_by("year").agg(
                pl.col("crashes").sum().alias("unknown_county_crashes"),
                pl.col("deaths").sum().alias("unknown_county_deaths"),
            ),
            on="year",
            how="left",
        )
        .with_columns(
            pl.col("unknown_county_crashes", "unknown_county_deaths").fill_null(0)
        )
        .sort("year")
    )
    note: dict[int, dict] = {}
    for row in per_year.iter_rows(named=True):
        year = int(row.pop("year"))
        facts = read_facts[year]
        if (
            row["state_crashes"] != facts["georgia_crash_records"]
            or row["state_crashes"] - row["county_crashes"]
            != row["unknown_county_crashes"]
            or row["state_deaths"] - row["county_deaths"]
            != row["unknown_county_deaths"]
        ):
            raise ValueError(
                f"{year}: state, county and unknown counts disagree: {row}"
            )
        note[year] = {**facts, **{k: int(v) for k, v in row.items()}}
    manifest.add_note("per_year", note)
    manifest.add_note("annual_report_file_years", sorted(ARF_YEARS))

    one_death = crashes.filter(pl.col("fatals") == 1).height / crashes.height
    zero_counties = per_year["counties_without_fatal_crash"]
    return {
        "arf_years": sorted(y for y in ARF_YEARS if y in note),
        "unknown": unknown,
        "min_zero_counties": int(zero_counties.min()),
        "max_zero_counties": int(zero_counties.max()),
        "max_fatals": int(crashes["fatals"].max()),
        "one_death_in_ten": round(one_death * 10),
    }


# =============================================================================
# 7. Contract
# =============================================================================


def _release_text(years: list[int], arf_years: list[int]) -> str:
    """'Final Files 2000-2023 and the 2024 Annual Report File (preliminary)'."""
    final = [y for y in years if y not in arf_years]
    text = f"Final Files {final[0]}-{final[-1]}" if final else ""
    if arf_years:
        arf = f"the {_years_text(arf_years)} Annual Report File (preliminary)"
        text = f"{text} and {arf}" if text else arf
    return text


def emit_contract(years: list[int], facts: dict) -> None:
    """Emit the ODCS contract for the gold this run just wrote."""
    releases = _release_text(years, facts["arf_years"])
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "People killed in motor-vehicle traffic crashes in Georgia and in "
            f"each of its 159 counties, {years[0]}-{years[-1]}, from the "
            "National Highway Traffic Safety Administration's Fatality "
            "Analysis Reporting System (FARS), the census of every crash on a "
            "public road in which someone died within 30 days. The headline "
            "is the number of people killed; the number of fatal crashes they "
            "died in is served beside it. Counted in the county where the "
            f"crash happened. Read from NHTSA's {releases}; {FILE_STATUS} marks "
            "each year's release."
        ),
        title="Traffic Fatalities (NHTSA FARS)",
        summary=(
            "People killed in motor-vehicle crashes on public roads in Georgia "
            "and each county, by crash location, with the number of fatal "
            "crashes."
        ),
        columns=columns(),
        source=(
            "National Highway Traffic Safety Administration (NHTSA), Fatality "
            "Analysis Reporting System (FARS), national CSV files, crash file "
            f"(accident.csv): {releases}"
        ),
        source_url=LANDING_PAGE,
        update_frequency="annual",
        year_range=(years[0], years[-1]),
        limitations=limitations_text(facts),
        usage=USAGE,
        quality_checks=quality_checks(facts["unknown"]),
        # FARS suppresses nothing; a 0 is a county-year with no fatal crash.
        suppressed_to_null=False,
        zero_is_real=True,
        search_aliases={
            "en": [
                "car crash deaths",
                "traffic deaths",
                "road death toll",
                "dying on roads",
                "traffic mortality",
                "fatal crashes",
                "killed in crashes",
                "motor vehicle deaths",
                "FARS",
                "NHTSA crashes",
            ],
            "es": [
                "muertes de tráfico",
                "muertes en carretera",
                "muerte en carretera",
                "accidentes mortales",
                "choques fatales",
                "mortalidad vial",
                "defunciones de tránsito",
                "muertos en choques",
                "FARS",
                "accidentes de carro",
            ],
        },
    )


# =============================================================================
# 8. Pipeline
# =============================================================================


def build_gold(
    crashes: pl.DataFrame, counties: list[str], manifest: TransformManifest
) -> tuple[pl.DataFrame, pl.DataFrame]:
    """Key the crashes, aggregate, add file status, guard and dedup."""
    keyed, unknown = assign_county(crashes, counties, manifest)
    years = sorted(keyed["year"].unique().to_list())
    gold = add_file_status(aggregate(keyed, counties, years), manifest)
    combined = pl.concat(
        harmonize_columns(
            [gold.select(STANDARD_COLUMNS)], STANDARD_COLUMNS, TARGET_TYPES
        )
    )
    assert_no_natural_key_collisions(
        combined, natural_keys=NATURAL_KEYS, metric_cols=METRIC_COLUMNS
    )
    # Tie-break: a no-op by construction (ST_CASE is asserted unique and each
    # key is one aggregate); were a key ever repeated, keep the row with more deaths.
    combined = deduplicate_by_levels(combined, DEDUP_KEYS, sort_col=KEY_METRIC)
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=HEALTH_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    return combined.sort("year", "county_fips", nulls_last=False), unknown


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)
    counties = sorted(load_counties_dimension()["county_fips"].to_list())
    if len(counties) != NUM_GEORGIA_COUNTIES:
        raise ValueError(f"Counties dimension has {len(counties)} rows, not 159")

    frames, read_facts = [], {}
    for year, path in _expected_files():
        crashes, facts = read_year(path, year, manifest)
        frames.append(crashes)
        read_facts[year] = facts
    crashes = pl.concat(frames)

    combined, unknown = build_gold(crashes, counties, manifest)
    run_facts = reconcile(combined, crashes, unknown, read_facts, manifest)
    # No §4b mask: no crash-file value used is impossible (module docstring);
    # _check_crashes hard-fails if one ever is.

    spike_result = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike_result.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike_result.details}")
    validate_output(combined, required_non_null=["year", *METRIC_COLUMNS, FILE_STATUS])

    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    export_to_parquet(
        combined,
        GOLD_DIR,
        STANDARD_COLUMNS,
        detail_level_files=HEALTH_DETAIL_LEVEL_FILES,
    )
    manifest.write(GOLD_DIR)

    emit_contract(sorted(combined["year"].unique().to_list()), run_facts)

    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete: {combined.height} rows")


if __name__ == "__main__":
    main()

"""Shared reading, vocabulary and contract prose for the CDC PLACES topics (B1).

CDC PLACES publishes 40 model-based adult measures in six categories, for
every county and 2020 census tract, in one CSV per geography per release. The
shared bronze directory ``data/bronze/health/cdc_places/places/`` holds the
2025 release's tract (``cwsq-ngmh``) and county (``swc5-untb``) files, Georgia
rows only (structure doc + catalog entry B1 of ``docs/health-data-sources.md``).
Its Measure-Family verdict splits the source into one topic per CDC category,
each with ``measure`` as a grain categorical and county + tract rows:

- ``health/cdc_places/chronic_conditions`` (``HLTHOUT``)
- ``health/cdc_places/prevention_services`` (``PREVENT``)
- ``health/cdc_places/risk_behaviors`` (``RISKBEH``)
- ``health/cdc_places/health_related_social_needs`` (``SOCLNEED``)
- (optional) disability (``DISABLT``) and health status (``HLTHSTAT``)

Everything the category topics share lives here, so a topic's
``transform.py`` only picks its category, pins its measures and years, and
adds its own checks. One gold shape for every category (decided by the
orchestrator for the chronic_conditions build, 2026-10-28): one row per
``year`` x geography x ``measure``, wide crude + age-adjusted prevalence
(``pct_adults`` the key metric, crude; ``pct_adults_age_adjusted`` county rows
only), each with its 95% confidence bounds, as proportions (/100).

Interface (keep it stable; the category topics import it; extend additively):

- Release pin: :data:`RELEASE`, :data:`BRONZE_DIR`, :data:`RELEASE_FILES`
  (level -> file name), :data:`DATASET_IDS`, :data:`RETRIEVED`,
  :data:`SOURCE_URL`, :data:`MEASURE_DEFINITIONS_URL`.
- Vocabulary: :class:`Measure` and :data:`MEASURES` (all 40 measureids ->
  gold enum value, CDC full and short names, the population the measure
  covers, its category and its BRFSS year in this release),
  :data:`CATEGORIES`, :func:`measures_in`, :func:`measure_map`,
  :data:`CRUDE` / :data:`AGE_ADJUSTED` (the ``datavaluetypeid`` codes).
- Coverage facts of the release: :data:`TRACTS_WITHOUT_ESTIMATES` (the 12
  special-use / water tracts), :data:`MISSING_TRACT_ESTIMATES` (tract x
  measure pairs CDC did not estimate), :data:`NUM_COUNTIES`.
- Gold schema: :data:`KEY_METRIC`, :data:`CI_LOWER`, :data:`CI_UPPER`,
  :data:`AGE_ADJUSTED_METRIC`, :data:`AGE_ADJUSTED_CI_LOWER`,
  :data:`AGE_ADJUSTED_CI_UPPER`, :data:`CRUDE_TRIO`,
  :data:`AGE_ADJUSTED_TRIO`, :data:`METRIC_COLUMNS`,
  :data:`STANDARD_COLUMNS`, :data:`TARGET_TYPES`, :data:`NATURAL_KEYS`,
  :data:`DEDUP_KEYS`, :data:`FIRST_HEALTH_YEAR`.
- Pipeline steps: :func:`release_paths` (the pinned files; a missing one
  stops the run), :func:`read_release` (both files, all-string read, every
  stop-the-run guard, manifest file/read-loss/bronze records) ->
  :func:`select_category` (the category's rows; the rest recorded as
  filtered) -> :func:`to_gold` (crude + age-adjusted pivot, /100, geography
  keys, ``measure`` recode) -> :func:`check_coverage` (the full grid per
  level, less the documented gaps; returns the counts for prose, including
  how many county estimates fall outside their own tracts' range).
- Contract pieces: :func:`column_specs`, :func:`quality_checks`,
  :func:`non_additive`, :func:`year_meaning`, :func:`limitations`,
  :func:`usage`, :func:`source_text`, :func:`example_queries`. Every piece
  takes the category: the words that differ by category (what the share
  means, which adults a measure covers, how age moves the crude share, how
  one adult counts in several measures) are :data:`CATEGORY_PROSE`.

Stop-the-run guards (``read_release``): a release file missing; a column
added or removed; any row outside Georgia / BRFSS / unit ``%``; an unknown
``categoryid``, ``measureid`` or ``datavaluetypeid``; a measure whose
category, CDC name, short name or year differs from its pin; a level with an
unexpected value type (tracts: crude only); any non-NULL footnote (CDC
footnotes suppressed estimates; none in the 2025 Georgia rows); a NULL or
non-numeric estimate or bound; a value outside 0-100; a duplicate
geography x measure x value type; a tract GEOID or county FIPS not in its
dimension, or a tract whose county or county name differs from the tracts
dimension; a county name that differs from the counties dimension.
``to_gold`` stops when a county crude row lacks its age-adjusted twin (or
the reverse).
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path

import polars as pl

from src.utils.readers import read_bronze_file
from src.utils.transformers import TransformManifest

logger = logging.getLogger(__name__)

# =============================================================================
# 1. Release pin
# =============================================================================

# The one release this code reads. A new release is a new dataset id and new
# files (download.py): update the pin, the per-measure years, the coverage
# facts and the dated prose together.
RELEASE = "2025"
BRONZE_DIR = Path("data/bronze/health/cdc_places/places")
DATASET_IDS: dict[str, str] = {"tract": "cwsq-ngmh", "county": "swc5-untb"}
RELEASE_FILES: dict[str, str] = {
    level: f"places_{level}_{RELEASE}_release_{dataset}.csv"
    for level, dataset in DATASET_IDS.items()
}
RETRIEVED = "2026-10-24"
SOURCE_URL = "https://www.cdc.gov/places/"
MEASURE_DEFINITIONS_URL = "https://www.cdc.gov/places/measure-definitions/index.html"

TRACTS_DIM = Path("data/gold/_dimensions/tracts.parquet")
COUNTIES_DIM = Path("data/gold/_dimensions/counties.parquet")

FIRST_HEALTH_YEAR = 2000  # domain floor (src/etl/health/CLAUDE.md, Year semantics)
ERA = f"places_{RELEASE}_release"

# Exact column sets per file (order differs between the two files). A column
# added or removed stops the run: an unmatched rename would silently NULL.
_COMMON_COLUMNS = (
    "year",
    "stateabbr",
    "statedesc",
    "locationname",
    "datasource",
    "category",
    "measure",
    "data_value_unit",
    "data_value_type",
    "data_value",
    "data_value_footnote_symbol",
    "data_value_footnote",
    "low_confidence_limit",
    "high_confidence_limit",
    "totalpopulation",
    "totalpop18plus",
    "geolocation",
    "locationid",
    "categoryid",
    "measureid",
    "datavaluetypeid",
    "short_question_text",
)
EXPECTED_COLUMNS: dict[str, frozenset[str]] = {
    "tract": frozenset({*_COMMON_COLUMNS, "countyname", "countyfips"}),
    "county": frozenset(_COMMON_COLUMNS),
}
GEO_ID_LENGTH = {"tract": 11, "county": 5}
STATE_FIPS = "13"

# =============================================================================
# 2. Vocabulary
# =============================================================================

CATEGORIES: dict[str, str] = {
    "HLTHOUT": "Health Outcomes",
    "PREVENT": "Prevention",
    "RISKBEH": "Health Risk Behaviors",
    "SOCLNEED": "Health-Related Social Needs",
    "DISABLT": "Disability",
    "HLTHSTAT": "Health Status",
}

CRUDE = "CrdPrv"
AGE_ADJUSTED = "AgeAdjPrv"
VALUE_TYPE_LABELS: dict[str, str] = {
    CRUDE: "Crude prevalence",
    AGE_ADJUSTED: "Age-adjusted prevalence",
}
# CDC publishes age-adjusted prevalence for counties only.
VALUE_TYPES_BY_LEVEL: dict[str, frozenset[str]] = {
    "tract": frozenset({CRUDE}),
    "county": frozenset({CRUDE, AGE_ADJUSTED}),
}

ADULTS = "adults 18 and older"


@dataclass(frozen=True)
class Measure:
    """One PLACES measure, pinned as the 2025 release serves it.

    ``value`` is the gold ``measure`` enum value; ``cdc_name`` and
    ``short_name`` are CDC's ``measure`` and ``short_question_text`` verbatim
    (checked on every read); ``population`` is the group the share is of, in
    plain words; ``year`` the BRFSS survey year of the estimate in this
    release.
    """

    measure_id: str
    value: str
    category_id: str
    cdc_name: str
    short_name: str
    population: str
    year: int


# All 40 measures, in CDC's measureid order within each category. The five
# 2022 measures are questions BRFSS asks every other year (metadata JSON).
_MEASURE_LIST = (
    # Health Outcomes (chronic_conditions)
    Measure(
        "ARTHRITIS",
        "arthritis",
        "HLTHOUT",
        "Arthritis among adults",
        "Arthritis",
        ADULTS,
        2023,
    ),
    Measure(
        "BPHIGH",
        "high_blood_pressure",
        "HLTHOUT",
        "High blood pressure among adults",
        "High Blood Pressure",
        ADULTS,
        2023,
    ),
    Measure(
        "CANCER",
        "cancer_non_skin_or_melanoma",
        "HLTHOUT",
        "Cancer (non-skin) or melanoma among adults",
        "Cancer (non-skin) or Melanoma",
        ADULTS,
        2023,
    ),
    Measure(
        "CASTHMA",
        "current_asthma",
        "HLTHOUT",
        "Current asthma among adults",
        "Current Asthma",
        ADULTS,
        2023,
    ),
    Measure(
        "CHD",
        "coronary_heart_disease",
        "HLTHOUT",
        "Coronary heart disease among adults",
        "Coronary Heart Disease",
        ADULTS,
        2023,
    ),
    Measure(
        "COPD",
        "copd",
        "HLTHOUT",
        "Chronic obstructive pulmonary disease among adults",
        "COPD",
        ADULTS,
        2023,
    ),
    Measure(
        "DEPRESSION",
        "depression",
        "HLTHOUT",
        "Depression among adults",
        "Depression",
        ADULTS,
        2023,
    ),
    Measure(
        "DIABETES",
        "diagnosed_diabetes",
        "HLTHOUT",
        "Diagnosed diabetes among adults",
        "Diabetes",
        ADULTS,
        2023,
    ),
    Measure(
        "HIGHCHOL",
        "high_cholesterol",
        "HLTHOUT",
        "High cholesterol among adults who have ever been screened",
        "High Cholesterol",
        "adults who have ever had their cholesterol checked",
        2023,
    ),
    Measure(
        "OBESITY", "obesity", "HLTHOUT", "Obesity among adults", "Obesity", ADULTS, 2023
    ),
    Measure(
        "STROKE", "stroke", "HLTHOUT", "Stroke among adults", "Stroke", ADULTS, 2023
    ),
    Measure(
        "TEETHLOST",
        "all_teeth_lost",
        "HLTHOUT",
        "All teeth lost among adults aged >=65 years",
        "All Teeth Lost",
        "adults 65 and older",
        2022,
    ),
    # Prevention (prevention_services)
    Measure(
        "ACCESS2",
        "lack_of_health_insurance",
        "PREVENT",
        "Current lack of health insurance among adults aged 18-64 years",
        "Health Insurance",
        "adults aged 18-64",
        2023,
    ),
    Measure(
        "BPMED",
        "taking_blood_pressure_medication",
        "PREVENT",
        "Taking medicine to control high blood pressure among adults with high "
        "blood pressure",
        "High Blood Pressure Medication",
        "adults with high blood pressure",
        2023,
    ),
    Measure(
        "CHECKUP",
        "annual_checkup",
        "PREVENT",
        "Visits to doctor for routine checkup within the past year among adults",
        "Annual Checkup",
        ADULTS,
        2023,
    ),
    Measure(
        "CHOLSCREEN",
        "cholesterol_screening",
        "PREVENT",
        "Cholesterol screening among adults",
        "Cholesterol Screening",
        ADULTS,
        2023,
    ),
    Measure(
        "COLON_SCREEN",
        "colorectal_cancer_screening",
        "PREVENT",
        "Colorectal cancer screening among adults aged 45–75 years",
        "Colorectal Cancer Screening",
        "adults aged 45-75",
        2022,
    ),
    Measure(
        "DENTAL",
        "dental_visit",
        "PREVENT",
        "Visited dentist or dental clinic in the past year among adults",
        "Dental Visit",
        ADULTS,
        2022,
    ),
    Measure(
        "MAMMOUSE",
        "mammography",
        "PREVENT",
        "Mammography use among women aged 50-74 years",
        "Mammography",
        "women aged 50-74",
        2022,
    ),
    # Health Risk Behaviors (risk_behaviors)
    Measure(
        "BINGE",
        "binge_drinking",
        "RISKBEH",
        "Binge drinking among adults",
        "Binge Drinking",
        ADULTS,
        2023,
    ),
    Measure(
        "CSMOKING",
        "current_cigarette_smoking",
        "RISKBEH",
        "Current cigarette smoking among adults",
        "Current Cigarette Smoking",
        ADULTS,
        2023,
    ),
    Measure(
        "LPA",
        "no_leisure_time_physical_activity",
        "RISKBEH",
        "No leisure-time physical activity among adults",
        "Physical Inactivity",
        ADULTS,
        2023,
    ),
    Measure(
        "SLEEP",
        "short_sleep_duration",
        "RISKBEH",
        "Short sleep duration among adults",
        "Short Sleep Duration",
        ADULTS,
        2022,
    ),
    # Health-Related Social Needs (health_related_social_needs)
    Measure(
        "EMOTIONSPT",
        "lack_of_social_emotional_support",
        "SOCLNEED",
        "Lack of social and emotional support among adults",
        "Lack of Social/Emotional Support",
        ADULTS,
        2023,
    ),
    Measure(
        "FOODINSECU",
        "food_insecurity",
        "SOCLNEED",
        "Food insecurity in the past 12 months among adults",
        "Food Insecurity",
        ADULTS,
        2023,
    ),
    Measure(
        "FOODSTAMP",
        "received_food_stamps",
        "SOCLNEED",
        "Received food stamps in the past 12 months among adults",
        "Food Stamps",
        ADULTS,
        2023,
    ),
    Measure(
        "HOUSINSECU",
        "housing_insecurity",
        "SOCLNEED",
        "Housing insecurity in the past 12 months among adults",
        "Housing Insecurity",
        ADULTS,
        2023,
    ),
    Measure(
        "LACKTRPT",
        "lack_of_reliable_transportation",
        "SOCLNEED",
        "Lack of reliable transportation in the past 12 months among adults",
        "Transportation Barriers",
        ADULTS,
        2023,
    ),
    Measure(
        "LONELINESS",
        "loneliness",
        "SOCLNEED",
        "Loneliness among adults",
        "Loneliness",
        ADULTS,
        2023,
    ),
    Measure(
        "SHUTUTILITY",
        "utility_shutoff_threat",
        "SOCLNEED",
        "Utility services shut-off threat in the past 12 months among adults",
        "Utility Services Threat",
        ADULTS,
        2023,
    ),
    # Disability (optional topic)
    Measure(
        "COGNITION",
        "cognitive_disability",
        "DISABLT",
        "Cognitive disability among adults",
        "Cognitive Disability",
        ADULTS,
        2023,
    ),
    Measure(
        "DISABILITY",
        "any_disability",
        "DISABLT",
        "Any disability among adults",
        "Any Disability",
        ADULTS,
        2023,
    ),
    Measure(
        "HEARING",
        "hearing_disability",
        "DISABLT",
        "Hearing disability among adults",
        "Hearing Disability",
        ADULTS,
        2023,
    ),
    Measure(
        "INDEPLIVE",
        "independent_living_disability",
        "DISABLT",
        "Independent living disability among adults",
        "Independent Living Disability",
        ADULTS,
        2023,
    ),
    Measure(
        "MOBILITY",
        "mobility_disability",
        "DISABLT",
        "Mobility disability among adults",
        "Mobility Disability",
        ADULTS,
        2023,
    ),
    Measure(
        "SELFCARE",
        "self_care_disability",
        "DISABLT",
        "Self-care disability among adults",
        "Self-care Disability",
        ADULTS,
        2023,
    ),
    Measure(
        "VISION",
        "vision_disability",
        "DISABLT",
        "Vision disability among adults",
        "Vision Disability",
        ADULTS,
        2023,
    ),
    # Health Status (optional topic)
    Measure(
        "GHLTH",
        "fair_or_poor_health",
        "HLTHSTAT",
        "Fair or poor self-rated health status among adults",
        "General Health",
        ADULTS,
        2023,
    ),
    Measure(
        "MHLTH",
        "frequent_mental_distress",
        "HLTHSTAT",
        "Frequent mental distress among adults",
        "Frequent Mental Distress",
        ADULTS,
        2023,
    ),
    Measure(
        "PHLTH",
        "frequent_physical_distress",
        "HLTHSTAT",
        "Frequent physical distress among adults",
        "Frequent Physical Distress",
        ADULTS,
        2023,
    ),
)
MEASURES: dict[str, Measure] = {m.measure_id: m for m in _MEASURE_LIST}

if len({m.value for m in _MEASURE_LIST}) != len(_MEASURE_LIST) or len(MEASURES) != 40:
    raise ValueError("PLACES measure vocabulary: duplicate id or gold value")
if {m.category_id for m in _MEASURE_LIST} != set(CATEGORIES):
    raise ValueError("PLACES measure vocabulary: category ids out of step")


def measures_in(category_id: str) -> list[Measure]:
    """The category's measures, in CDC's measureid order (the enum order)."""
    if category_id not in CATEGORIES:
        raise ValueError(f"unknown PLACES category {category_id!r}")
    return [m for m in _MEASURE_LIST if m.category_id == category_id]


def measure_map(category_id: str) -> dict[str, str]:
    """``measureid`` -> gold ``measure`` value for one category."""
    return {m.measure_id: m.value for m in measures_in(category_id)}


# =============================================================================
# 3. Coverage facts of the 2025 release (checked on every run)
# =============================================================================

NUM_COUNTIES = 159
# The 12 special-use / water tracts of the tracts dimension with no estimate
# for any measure (every other tract has every measure, gaps below aside).
TRACTS_WITHOUT_ESTIMATES: tuple[str, ...] = (
    "13029980000",
    "13039990000",
    "13051980000",
    "13051990000",
    "13063980000",
    "13089980000",
    "13121980000",
    "13127990000",
    "13179990000",
    "13183980000",
    "13191980000",
    "13191990000",
)
# Tract x measure estimates CDC did not publish (no row; a missing estimate,
# never a zero): measureid -> {tract GEOID: plain-language place}.
MISSING_TRACT_ESTIMATES: dict[str, dict[str, str]] = {
    "TEETHLOST": {"13053020206": "Fort Benning area, Chattahoochee County"},
}

# =============================================================================
# 4. Gold schema (identical for every category topic)
# =============================================================================

KEY_METRIC = "pct_adults"
CI_LOWER = f"{KEY_METRIC}_ci_lower"
CI_UPPER = f"{KEY_METRIC}_ci_upper"
AGE_ADJUSTED_METRIC = f"{KEY_METRIC}_age_adjusted"
AGE_ADJUSTED_CI_LOWER = f"{AGE_ADJUSTED_METRIC}_ci_lower"
AGE_ADJUSTED_CI_UPPER = f"{AGE_ADJUSTED_METRIC}_ci_upper"
CRUDE_TRIO = [KEY_METRIC, CI_LOWER, CI_UPPER]
AGE_ADJUSTED_TRIO = [AGE_ADJUSTED_METRIC, AGE_ADJUSTED_CI_LOWER, AGE_ADJUSTED_CI_UPPER]
METRIC_COLUMNS = [*CRUDE_TRIO, *AGE_ADJUSTED_TRIO]

STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "tract_geoid",
    "measure",
    *METRIC_COLUMNS,
    "detail_level",
]
TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "tract_geoid": pl.Utf8,
    "measure": pl.Utf8,
    **{c: pl.Float64 for c in METRIC_COLUMNS},
    "detail_level": pl.Utf8,
}
NATURAL_KEYS = ["year", "county_fips", "tract_geoid", "measure"]
DEDUP_KEYS: dict[str, list[str]] = {
    "county": ["year", "county_fips", "measure"],
    "tract": ["year", "tract_geoid", "measure"],
}

# Source value columns (percent, 0-100) -> the trio's position.
_VALUE_COLUMNS = ("data_value", "low_confidence_limit", "high_confidence_limit")

# =============================================================================
# 5. Reading and guards
# =============================================================================


def _fail(message: str, sample: pl.DataFrame | None = None) -> None:
    detail = (
        f": {sample.head(5).rows()}" if sample is not None and sample.height else ""
    )
    raise ValueError(f"CDC PLACES {RELEASE} release: {message}{detail}")


def release_paths() -> dict[str, Path]:
    """The pinned release's file per level; a missing file stops the run."""
    paths = {level: BRONZE_DIR / name for level, name in RELEASE_FILES.items()}
    missing = sorted(str(p) for p in paths.values() if not p.exists())
    if missing:
        _fail(f"release files missing {missing}")
    return paths


def _read_level(level: str, path: Path, manifest: TransformManifest) -> pl.DataFrame:
    """Read one file all-string; record it, its read loss and bronze rows."""
    # All-string read: GEOIDs/FIPS stay zero-padded text and every value is
    # cast explicitly below (a stray marker becomes a guarded NULL).
    df, loss = read_bronze_file(path, infer_schema_length=0, return_loss=True)
    columns = set(df.columns)
    if columns != EXPECTED_COLUMNS[level]:
        _fail(
            f"{path.name} columns changed (missing "
            f"{sorted(EXPECTED_COLUMNS[level] - columns)}, unexpected "
            f"{sorted(columns - EXPECTED_COLUMNS[level])})"
        )
    by_year = df.group_by("year").len().sort("year")
    years = [int(y) for y in by_year["year"]]
    # The file spans the release's BRFSS years; file-level records use the
    # latest one, bronze rows are recorded per data year.
    manifest.record_read_loss(
        max(years), path.name, loss["raw_rows"], loss["parsed_rows"]
    )
    manifest.record_file(path, max(years), ERA, df.height, df.columns)
    for year, n in zip(years, by_year["len"], strict=True):
        manifest.record_bronze(year, n)
    logger.info(f"Read {path.name}: {df.height:,} rows, years {years}")
    return df


def _check_constants(df: pl.DataFrame, level: str) -> None:
    """Georgia BRFSS rows in percent, no footnote, known codes and labels."""
    off = df.filter(
        (pl.col("stateabbr") != "GA")
        | (pl.col("statedesc") != "Georgia")
        | (pl.col("datasource") != "BRFSS")
        | (pl.col("data_value_unit") != "%")
        | pl.any_horizontal(
            pl.col(c).is_null()
            for c in ("stateabbr", "statedesc", "datasource", "data_value_unit")
        )
    )
    if off.height:
        _fail(f"{level}: {off.height} rows not GA/BRFSS/%", off.select("locationid"))
    # CDC footnotes (and blanks) suppressed estimates; none in this release's
    # Georgia rows. A footnote means suppression arrived: decide its handling.
    noted = df.filter(
        pl.col("data_value_footnote_symbol").is_not_null()
        | pl.col("data_value_footnote").is_not_null()
    )
    if noted.height:
        _fail(
            f"{level}: {noted.height} footnoted (suppressed?) estimates",
            noted.select("locationid", "measureid", "data_value_footnote"),
        )
    unknown = {
        "categoryid": set(df["categoryid"].drop_nulls()) - set(CATEGORIES),
        "measureid": set(df["measureid"].drop_nulls()) - set(MEASURES),
        "datavaluetypeid": set(df["datavaluetypeid"].drop_nulls())
        - VALUE_TYPES_BY_LEVEL[level],
    }
    if (
        any(unknown.values())
        or df.select(
            pl.any_horizontal(
                pl.col(c).is_null()
                for c in ("categoryid", "measureid", "datavaluetypeid")
            ).any()
        ).item()
    ):
        _fail(f"{level}: unknown or NULL codes {unknown}")


def _check_measure_pins(df: pl.DataFrame, level: str) -> None:
    """Every row's category, CDC labels and BRFSS year against its pins."""
    pins = pl.DataFrame(
        [
            {
                "measureid": m.measure_id,
                "pin_category": m.category_id,
                "pin_name": m.cdc_name,
                "pin_short": m.short_name,
                "pin_year": str(m.year),
            }
            for m in _MEASURE_LIST
        ]
    )
    labels = pl.DataFrame(
        {
            "datavaluetypeid": list(VALUE_TYPE_LABELS),
            "pin_type_label": list(VALUE_TYPE_LABELS.values()),
        }
    )
    cats = pl.DataFrame(
        {
            "categoryid": list(CATEGORIES),
            "pin_category_label": list(CATEGORIES.values()),
        }
    )
    checked = df.join(pins, on="measureid").join(labels, on="datavaluetypeid")
    checked = checked.join(cats, on="categoryid")
    # ne_missing: a NULL label or year counts as a mismatch, never a pass.
    mismatched = checked.filter(
        pl.col("categoryid").ne_missing(pl.col("pin_category"))
        | pl.col("measure").ne_missing(pl.col("pin_name"))
        | pl.col("short_question_text").ne_missing(pl.col("pin_short"))
        | pl.col("year").ne_missing(pl.col("pin_year"))
        | pl.col("data_value_type").ne_missing(pl.col("pin_type_label"))
        | pl.col("category").ne_missing(pl.col("pin_category_label"))
    )
    if mismatched.height or checked.height != df.height:
        _fail(
            f"{level}: {mismatched.height} rows whose category, labels or year "
            "differ from the measure pins",
            mismatched.select("measureid", "year", "measure", "categoryid"),
        )


def _cast_values(df: pl.DataFrame, level: str) -> pl.DataFrame:
    """Percent strings -> Float64; any NULL, non-number or off-scale stops."""
    typed = df.with_columns(
        pl.col(c).cast(pl.Float64, strict=False) for c in _VALUE_COLUMNS
    )
    bad = typed.filter(
        pl.any_horizontal(pl.col(c).is_null() for c in _VALUE_COLUMNS)
        | pl.any_horizontal((pl.col(c) < 0) | (pl.col(c) > 100) for c in _VALUE_COLUMNS)
    )
    if bad.height:
        keys = ["locationid", "measureid", "datavaluetypeid"]
        raw = df.join(bad.select(keys), on=keys)
        _fail(
            f"{level}: {bad.height} estimates or bounds NULL, non-numeric or "
            "outside 0-100 (a suppression marker or a §4b case to decide)",
            raw.select("locationid", "measureid", *_VALUE_COLUMNS),
        )
    return typed


def _check_geography(df: pl.DataFrame, level: str) -> None:
    """GEOIDs well formed, unique per measure x type, and in their dimension."""
    width = GEO_ID_LENGTH[level]
    # fill_null: a NULL locationid fails the pattern instead of slipping by.
    malformed = df.filter(
        ~pl.col("locationid")
        .fill_null("")
        .str.contains(rf"^{STATE_FIPS}\d{{{width - len(STATE_FIPS)}}}$")
    )
    if malformed.height:
        _fail(f"{level}: malformed locationid", malformed.select("locationid"))
    keys = ["locationid", "measureid", "datavaluetypeid"]
    dupes = df.filter(pl.struct(keys).is_duplicated())
    if dupes.height:
        _fail(
            f"{level}: {dupes.height} duplicate geography x measure x type rows",
            dupes.select(keys),
        )

    if level == "tract":
        dim = pl.read_parquet(TRACTS_DIM).select(
            "tract_geoid", "county_fips", "county_name"
        )
        places = df.select(
            "locationid", "locationname", "countyfips", "countyname"
        ).unique()
        joined = places.join(
            dim, left_on="locationid", right_on="tract_geoid", how="left"
        )
        # locationname repeats the GEOID in the tract file; countyfips and
        # countyname must agree with the dimension's county for the tract.
        wrong = joined.filter(
            pl.col("county_fips").is_null()
            | pl.col("locationname").ne_missing(pl.col("locationid"))
            | pl.col("countyfips").ne_missing(pl.col("county_fips"))
            | pl.col("countyname").ne_missing(pl.col("county_name"))
        )
    else:
        dim = pl.read_parquet(COUNTIES_DIM).select("county_fips", "county_name")
        places = df.select("locationid", "locationname").unique()
        joined = places.join(
            dim, left_on="locationid", right_on="county_fips", how="left"
        )
        # In the county file locationname is the county name.
        wrong = joined.filter(
            pl.col("county_name").is_null()
            | pl.col("locationname").ne_missing(pl.col("county_name"))
        )
    if wrong.height:
        _fail(f"{level}: {wrong.height} places off their dimension", wrong)


def read_release(manifest: TransformManifest) -> pl.DataFrame:
    """Read and guard both files of the pinned release (all 40 measures).

    Returns one long frame, one row per source row: ``level`` (``tract`` /
    ``county``), ``geo_id`` (``locationid``: 11-digit tract GEOID or 5-digit
    county FIPS), ``year`` (Int32, the BRFSS year), ``categoryid``,
    ``measureid``, ``datavaluetypeid`` and the three value columns as
    Float64 percents (0-100). Every guard in the module docstring runs here.
    """
    frames = []
    for level, path in release_paths().items():
        df = _read_level(level, path, manifest)
        _check_constants(df, level)
        _check_measure_pins(df, level)
        _check_geography(df, level)
        df = _cast_values(df, level)
        frames.append(
            df.select(
                pl.lit(level).alias("level"),
                pl.col("locationid").alias("geo_id"),
                pl.col("year").cast(pl.Int32),
                "categoryid",
                "measureid",
                "datavaluetypeid",
                *_VALUE_COLUMNS,
            )
        )
    return pl.concat(frames)


def select_category(
    df: pl.DataFrame, category_id: str, manifest: TransformManifest
) -> pl.DataFrame:
    """Keep one category's rows; record the others as filtered, per year."""
    keep = pl.col("categoryid") == category_id
    others = df.filter(~keep).group_by("year").len().sort("year")
    for year, n in others.iter_rows():
        # Other PLACES categories are sibling topics read from the same files.
        manifest.record_filtered(year, n, "other_places_category")
    kept = df.filter(keep)
    dropped = sorted(df.filter(~keep)["categoryid"].unique())
    logger.info(
        f"Category {category_id}: kept {kept.height:,} of {df.height:,} source "
        f"rows; dropped {df.height - kept.height:,} rows of the other PLACES "
        f"categories {dropped}"
    )
    return kept


def to_gold(
    df: pl.DataFrame, category_id: str, manifest: TransformManifest
) -> pl.DataFrame:
    """Long source rows -> gold rows (STANDARD_COLUMNS, with ``detail_level``).

    Crude rows carry ``pct_adults`` and its bounds; each county's
    age-adjusted row becomes the same row's ``pct_adults_age_adjusted`` trio
    (recorded as filtered, ``age_adjusted_row_pivoted_into_crude_row``, so
    bronze = gold + filtered). Percents /100, rounded to 3 decimals (CDC
    publishes one decimal of a percent). The source ``measureid`` is recoded
    to the gold ``measure`` (``replace_strict``, recorded on the manifest).
    """
    keys = ["level", "geo_id", "year", "measureid"]

    def trio(type_id: str, names: list[str]) -> pl.DataFrame:
        return df.filter(pl.col("datavaluetypeid") == type_id).select(
            *keys,
            *(
                (pl.col(src) / 100).round(3).alias(name)
                for src, name in zip(_VALUE_COLUMNS, names, strict=True)
            ),
        )

    crude = trio(CRUDE, CRUDE_TRIO)
    adjusted = trio(AGE_ADJUSTED, AGE_ADJUSTED_TRIO)
    # Every county estimate comes as a crude + age-adjusted pair; a lone row
    # on either side would be a half-published county.
    county_crude = crude.filter(pl.col("level") == "county")
    unpaired = (
        county_crude.join(adjusted, on=keys, how="anti").height
        + adjusted.join(county_crude, on=keys, how="anti").height
    )
    if unpaired:
        _fail(f"{unpaired} county crude/age-adjusted rows without their pair")
    wide = crude.join(adjusted, on=keys, how="left")
    for year, n in adjusted.group_by("year").len().sort("year").iter_rows():
        manifest.record_filtered(year, n, "age_adjusted_row_pivoted_into_crude_row")

    mapping = measure_map(category_id)
    wide = wide.with_columns(
        pl.col("measureid").replace_strict(mapping).alias("measure")
    )
    manifest.record_categorical(
        column="measure",
        map_dict=mapping,
        bronze_series=wide["measureid"],
        gold_series=wide["measure"],
    )
    is_county = pl.col("level") == "county"
    return wide.select(
        "year",
        pl.when(is_county).then(pl.col("geo_id")).alias("county_fips"),
        pl.when(~is_county).then(pl.col("geo_id")).alias("tract_geoid"),
        "measure",
        *METRIC_COLUMNS,
        pl.col("level").alias("detail_level"),
    )


def check_coverage(
    df: pl.DataFrame, category_id: str, manifest: TransformManifest
) -> dict:
    """Stop unless gold is the full grid per level, less the documented gaps.

    Counties: all 159 x every measure. Tracts: the tracts dimension less
    :data:`TRACTS_WITHOUT_ESTIMATES`, x every measure, less
    :data:`MISSING_TRACT_ESTIMATES`. Returns (and notes on the manifest) the
    counts the prose states.
    """
    measures = measures_in(category_id)
    values = [m.value for m in measures]
    counties = pl.read_parquet(COUNTIES_DIM)["county_fips"]
    tracts = pl.read_parquet(TRACTS_DIM)["tract_geoid"]
    tracts = tracts.filter(~tracts.is_in(list(TRACTS_WITHOUT_ESTIMATES)))
    gaps = {(t, v) for t, vs in _tract_gaps(category_id).items() for v in vs}
    m = pl.DataFrame({"measure": values})
    expected = {
        "county": set(pl.DataFrame({"geo": counties}).join(m, how="cross").iter_rows()),
        "tract": set(pl.DataFrame({"geo": tracts}).join(m, how="cross").iter_rows())
        - gaps,
    }
    geo = {"county": "county_fips", "tract": "tract_geoid"}
    for level, col in geo.items():
        got = set(
            df.filter(pl.col("detail_level") == level)
            .select(col, "measure")
            .iter_rows()
        )
        if got != expected[level]:
            missing = sorted(expected[level] - got)[:5]
            extra = sorted(got - expected[level])[:5]
            _fail(f"{level} grid differs (missing e.g. {missing}, extra e.g. {extra})")
    outside = _counties_outside_tract_range(df)
    coverage = {
        "release": RELEASE,
        "category": category_id,
        "measures": len(values),
        "counties": counties.len(),
        "county_rows": len(expected["county"]),
        "tracts_with_estimates": tracts.len(),
        "tracts_in_dimension": tracts.len() + len(TRACTS_WITHOUT_ESTIMATES),
        "tracts_without_estimates": list(TRACTS_WITHOUT_ESTIMATES),
        "tract_rows": len(expected["tract"]),
        "missing_tract_estimates": [
            {"tract_geoid": t, "measure": v} for t, v in sorted(gaps)
        ],
        "counties_outside_tract_range": outside,
        "rows_by_year": {
            str(y): n for y, n in df.group_by("year").len().sort("year").iter_rows()
        },
    }
    manifest.add_note("coverage", coverage)
    logger.info(
        f"Coverage: {coverage['county_rows']:,} county rows, "
        f"{coverage['tract_rows']:,} tract rows ({coverage['tracts_with_estimates']:,} "
        f"tracts; {len(gaps)} documented tract gaps); {outside} county "
        "estimates outside their own tracts' range"
    )
    return coverage


def _counties_outside_tract_range(df: pl.DataFrame) -> int:
    """County crude estimates outside the min-max of their own tracts'.

    CDC models counties and tracts separately (different population inputs),
    so a county's figure need not sit inside its tracts' range; ``limitations``
    states the count. A tract's county comes from the tracts dimension.
    """
    tract_county = pl.read_parquet(TRACTS_DIM).select("tract_geoid", "county_fips")
    ranges = (
        df.filter(pl.col("detail_level") == "tract")
        .select("tract_geoid", "measure", KEY_METRIC)
        .join(tract_county, on="tract_geoid")
        .group_by("county_fips", "measure")
        .agg(
            pl.col(KEY_METRIC).min().alias("tract_min"),
            pl.col(KEY_METRIC).max().alias("tract_max"),
        )
    )
    counties = df.filter(pl.col("detail_level") == "county").select(
        "county_fips", "measure", KEY_METRIC
    )
    return (
        counties.join(ranges, on=["county_fips", "measure"])
        .filter(
            (pl.col(KEY_METRIC) < pl.col("tract_min"))
            | (pl.col(KEY_METRIC) > pl.col("tract_max"))
        )
        .height
    )


# =============================================================================
# 6. Contract pieces
# =============================================================================


@dataclass(frozen=True)
class CategoryProse:
    """The words of the shared contract prose that differ by category.

    ``share``: what the crude share estimates, in the ``pct_adults``
    description ("It estimates <share> and is the only statistic ...").
    ``share_short``: the same, in ``usage`` ("... in the area: <share_short>,
    and the only statistic ..."). ``groups``: the adults the measures cover,
    in the ``pct_adults`` description ("among the adults the measure covers
    (<groups>)"); ``None`` lists the category's narrower groups from
    :data:`MEASURES` (:func:`_population_text`). ``older``: what a county with
    more older adults shows in its crude share, in the age-adjusted
    description (the directions are those of age-adjusted minus crude in the
    2025 Georgia county rows). ``overlap``: how one adult counts in several
    measures, in the ``non_additive`` reason.
    """

    share: str
    share_short: str
    older: str
    overlap: str
    groups: str | None = None


# Health Outcomes keeps the wording its contract was first emitted with.
CATEGORY_PROSE: dict[str, CategoryProse] = {
    "HLTHOUT": CategoryProse(
        share="the actual burden among the area's adults",
        share_short="the actual burden",
        groups=(
            "18 and older unless its name gives a narrower group, such as adults "
            "65 and older"
        ),
        older="a higher crude share of age-related conditions",
        overlap="an adult can have two conditions",
    ),
    # Higher mostly means more adults got the care; lack of insurance is the
    # one measure where higher is worse.
    "PREVENT": CategoryProse(
        share=(
            "how widely the area's adults actually use the care (for "
            "lack_of_health_insurance, how common lacking coverage actually is)"
        ),
        share_short=(
            "how widely the care is actually used (for lack_of_health_insurance, "
            "how common lacking coverage actually is)"
        ),
        older=(
            "a higher crude share for checkups, screenings and blood pressure "
            "medication, which older adults use more, and a lower one for "
            "lack_of_health_insurance"
        ),
        overlap="an adult can have both a checkup and a dental visit",
    ),
    "RISKBEH": CategoryProse(
        share="how common the behavior actually is among the area's adults",
        share_short="how common the behavior actually is",
        # Not "more common among younger adults": smoking and short sleep
        # peak in middle age (CDC: smoking 18-24 5.3%, 65+ 8.3%), but all
        # three are less common at 65+ than under 65, which is what moves an
        # older county's crude share (risk_behaviors manifest
        # age_adjustment_direction: adjusted above crude for all three).
        older=(
            "a lower crude share of binge drinking, smoking and short sleep, "
            "which are less common among adults 65 and older than among adults "
            "under 65, and a higher one of physical inactivity"
        ),
        overlap="an adult can both smoke and binge drink",
    ),
    "SOCLNEED": CategoryProse(
        share="how common the need actually is among the area's adults",
        share_short="how common the need actually is",
        older=(
            "a lower crude share of these needs, which are more common among "
            "younger adults"
        ),
        overlap="an adult can face two needs, such as food and housing insecurity",
    ),
    "DISABLT": CategoryProse(
        share="how common the disability actually is among the area's adults",
        share_short="how common the disability actually is",
        older=(
            "a higher crude share of most disabilities, such as mobility and "
            "hearing disability, though not of cognitive disability"
        ),
        overlap="an adult can have two disabilities",
    ),
    "HLTHSTAT": CategoryProse(
        share="how common the health status actually is among the area's adults",
        share_short="how common the health status actually is",
        older=(
            "a higher crude share of fair or poor health and frequent physical "
            "distress, and a lower one of frequent mental distress"
        ),
        overlap="an adult can report both frequent physical and mental distress",
    ),
}
if set(CATEGORY_PROSE) != set(CATEGORIES):
    raise ValueError("PLACES category prose: category ids out of step")


def _quoted(values) -> str:
    return ", ".join(f"'{v}'" for v in values)


def _years(category_id: str) -> dict[int, list[Measure]]:
    by_year: dict[int, list[Measure]] = {}
    for m in measures_in(category_id):
        by_year.setdefault(m.year, []).append(m)
    return dict(sorted(by_year.items(), reverse=True))


def _join(words: list[str]) -> str:
    if len(words) <= 2:
        return " and ".join(words)
    return ", ".join(words[:-1]) + " and " + words[-1]


def _gap_text(category_id: str) -> str:
    parts = [
        f"tract {tract} ({place}) has no {MEASURES[mid].value} estimate"
        for mid, places in MISSING_TRACT_ESTIMATES.items()
        if MEASURES[mid].category_id == category_id
        for tract, place in places.items()
    ]
    if not parts:
        return ""
    text = _join(parts)
    return f" {text[0].upper()}{text[1:]}: a missing estimate (no row), never a zero."


def _same_adults(category_id: str) -> bool:
    """True when every measure of the category is a share of all adults.

    Such categories (RISKBEH, SOCLNEED, DISABLT, HLTHSTAT) never add because
    one adult counts in several measures, not because the measures cover
    different adults; the never-add prose says so.
    """
    return all(m.population == ADULTS for m in measures_in(category_id))


_SAME_ADULTS_TEXT = f"every measure covers the same adults (all {ADULTS})"


def _population_text(category_id: str) -> str:
    narrow = [m for m in measures_in(category_id) if m.population != ADULTS]
    if not narrow:
        return f"every measure counts {ADULTS}"
    listed = "; ".join(f"{m.value}: {m.population}" for m in narrow)
    return f"{listed}; every other measure: {ADULTS}"


def _groups_text(category_id: str) -> str:
    """The adults the category's measures cover, for the key metric."""
    groups = CATEGORY_PROSE[category_id].groups
    return groups if groups is not None else _population_text(category_id)


def year_meaning(category_id: str) -> str:
    """``year_meaning``: the BRFSS year per measure, all from one release."""
    by_year = _years(category_id)
    lead = (
        "year is the Behavioral Risk Factor Surveillance System (BRFSS) survey "
        "year each estimate is modeled from, as CDC serves it in its "
        f"{RELEASE} PLACES release (the only release here)"
    )
    if len(by_year) == 1:
        ((year, ms),) = by_year.items()
        return f"{lead}: {year} for all {len(ms)} measures."
    parts = []
    for year, ms in by_year.items():
        if len(ms) > len(measures_in(category_id)) / 2:
            parts.append(f"{year} for {len(ms)} measures")
        else:
            names = _join([m.value for m in ms])
            asked = (
                "a question BRFSS asks every other year"
                if len(ms) == 1
                else "questions BRFSS asks every other year"
            )
            parts.append(f"{year} for {names} ({asked})")
    other = [y for y in by_year if y != max(by_year)]
    left_out = _join([m.value for y in other for m in by_year[y]])
    return (
        f"{lead}: {_join(parts)}. Every row comes from that one release and "
        "each measure has exactly one year, so the years are not a trend. To "
        "compare measures, filter by measure, not by year: "
        f"year={max(by_year)} leaves out {left_out}."
    )


def limitations(category_id: str, coverage: dict) -> str:
    """``limitations`` (Data Talk grounds on its first ~500 characters)."""
    brfss = _join([str(y) for y in _years(category_id)])
    return (
        "Model-based estimates, not survey counts: CDC PLACES "
        f"({RELEASE} release) estimates each county's and census tract's share "
        f"of adults for each measure from BRFSS {brfss} survey answers with "
        "multilevel regression and post-stratification on Census population "
        "data and American Community Survey estimates, so a figure is not a "
        "survey result for that tract or county. CDC cautions against using "
        "them to evaluate programs or policies (the model cannot detect the "
        "effects of local interventions). Releases are not comparable year to "
        "year: each is a new model, so a future release is not a trend point "
        "against this one. "
        f"County rows: all {coverage['counties']} counties, each of the "
        f"{coverage['measures']} measures, with crude and age-adjusted "
        "prevalence. Tract rows: "
        f"{coverage['tracts_with_estimates']:,} of Georgia's "
        f"{coverage['tracts_in_dimension']:,} 2020 census tracts, crude "
        "prevalence only (CDC publishes age-adjusted prevalence for counties "
        "only, so those columns are NULL on tract rows); the "
        f"{len(coverage['tracts_without_estimates'])} special-use and water "
        f"tracts ({', '.join(coverage['tracts_without_estimates'])}) have no "
        f"estimates and no rows.{_gap_text(category_id)} No state row: the "
        "source publishes none, and modeled shares are never added or averaged "
        "into one here; never average tract figures into a county (use the "
        "county row) or county figures into Georgia. Measures never add up: "
        f"{_never_add_text(category_id)} Estimates and their 95% confidence "
        "intervals are CDC's, rounded to 0.1 percentage point (0.001 here). "
        "CDC models counties and tracts separately (counties on Census 2023 "
        "county population estimates, tracts on the 2020 Census), so a "
        "county's estimate can fall outside the range of its own tracts' "
        f"estimates ({coverage['counties_outside_tract_range']:,} of "
        f"{coverage['county_rows']:,} county figures here): compare a tract "
        "with its county only with both intervals in view. CDC "
        "publishes no counts of adults: a share times a population is only an "
        "approximation (the tracts dimension's population_2020 counts all ages)."
    )


def _never_add_text(category_id: str) -> str:
    """Why measures never add, for ``limitations`` (after "never add up: ")."""
    if _same_adults(category_id):
        return (
            "each is a different estimate and one adult can count in several, "
            f"even though {_SAME_ADULTS_TEXT}."
        )
    return (
        "each is a different estimate, one adult can count in several, and "
        f"each covers its own adults ({_population_text(category_id)}), so "
        "denominators differ by measure."
    )


def usage(category_id: str) -> str:
    """``usage``: how to query the topic."""
    by_year = _years(category_id)
    latest = max(by_year)
    earlier = sum(len(ms) for y, ms in by_year.items() if y != latest)
    left_out = (
        "the measure with an earlier BRFSS year"
        if earlier == 1
        else "the measures with an earlier BRFSS year"
    )
    year_hint = (
        ""
        if not earlier
        else f" Filter by measure, not by year (year={latest} leaves out "
        f"{left_out}; see year_meaning)."
    )
    return (
        "Star-schema fact table at county and census-tract grain (each row "
        "carries exactly one of county_fips and tract_geoid; no state row). "
        "Join the counties dimension on county_fips and the tracts dimension "
        "on tract_geoid (it carries each tract's county_fips, name and 2020 "
        "population). Pick one measure: measures have no total and never add."
        f"{year_hint} pct_adults (crude prevalence) is the estimated share of "
        "the measure's adults in the area: "
        f"{CATEGORY_PROSE[category_id].share_short}, and the only statistic "
        "CDC publishes for tracts. Tract and county figures come from separate "
        "models, so compare a tract with its county only with both intervals "
        "in view. To compare counties whose populations differ in age, use "
        "pct_adults_age_adjusted (counties only). Read every figure with its "
        "95% confidence interval: these are model-based estimates, and two "
        "places whose intervals overlap may not differ. Never average tract "
        "figures into a county or county figures into Georgia. Read directly "
        "with DuckDB over Parquet."
    )


def source_text(category_id: str | None = None) -> str:
    """``source`` for the contract.

    With a category, the BRFSS years are that category's; without one, the
    release's (2023 and 2022). CDC's About PLACES page calls PLACES a
    partnership of CDC, the Robert Wood Johnson Foundation and the CDC
    Foundation; the Socrata metadata says it is funded by the Robert Wood
    Johnson Foundation in conjunction with the CDC Foundation.
    """
    brfss = (
        _join([str(y) for y in _years(category_id)])
        if category_id is not None
        else "2023 and 2022"
    )
    return (
        "Centers for Disease Control and Prevention (CDC), National Center for "
        "Chronic Disease Prevention and Health Promotion, Division of "
        "Population Health, in partnership with the Robert Wood Johnson "
        "Foundation (PLACES' funder) and the CDC Foundation: PLACES: Local Data "
        f"for Better Health, {RELEASE} release, census tract "
        f"({DATASET_IDS['tract']}) and county ({DATASET_IDS['county']}) data on "
        "data.cdc.gov; model-based estimates from the Behavioral Risk Factor "
        f"Surveillance System (BRFSS {brfss}), Census Bureau population data "
        "and American Community Survey estimates; Georgia rows as retrieved "
        f"{RETRIEVED}"
    )


def example_queries(topic: str, category_id: str) -> list[dict]:
    """``example_queries`` that filter by measure, never by year.

    Replaces the emitter's derived "latest year" example: each measure has a
    single BRFSS year, so ``year = <latest>`` silently drops the measures of
    an earlier (every-other-year) BRFSS year.
    """
    first = measures_in(category_id)[0].value
    return [
        {
            "description": (
                f"Every county's estimate for one measure ({first}), highest "
                "first; no year filter (each measure has one BRFSS year, see "
                "year_meaning)"
            ),
            "query": (
                f"SELECT * FROM {topic} WHERE measure = '{first}' AND "
                f"county_fips IS NOT NULL ORDER BY {KEY_METRIC} DESC"
            ),
        },
        {
            "description": (
                "Every measure for one county (Fulton, 13121), no year filter"
            ),
            "query": (
                f"SELECT * FROM {topic} WHERE county_fips = '13121' ORDER BY measure"
            ),
        },
        {
            "description": (
                f"Tract estimates for one measure ({first}) in one county "
                "(Fulton: tract GEOIDs start with its county FIPS, 13121)"
            ),
            "query": (
                f"SELECT * FROM {topic} WHERE measure = '{first}' AND "
                "tract_geoid LIKE '13121%' ORDER BY tract_geoid"
            ),
        },
    ]


def non_additive(category_id: str) -> list[dict]:
    """``measure`` rows never add: different estimates over overlapping adults."""
    adults = (
        f", even though {_SAME_ADULTS_TEXT}. "
        if _same_adults(category_id)
        else "; the measures also cover different adults "
        f"({_population_text(category_id)}). "
    )
    return [
        {
            "column": "measure",
            "reason": (
                "Each measure is a different estimate, and one adult can count "
                f"in several ({CATEGORY_PROSE[category_id].overlap}), "
                "so shares summed across measures count people more than once "
                f"and are not the share with any of them{adults}"
                "There is no total: pick one measure."
            ),
        }
    ]


_CI_TEXT = (
    "as CDC publishes it (a proportion, rounded to 0.001): the range CDC's "
    "model gives for the estimate. A wide interval is an uncertain estimate; "
    "two places whose intervals overlap may not differ."
)
_AGE_ADJUSTED_NULL = (
    "Tract row: CDC publishes age-adjusted prevalence for counties only "
    "(use pct_adults on tract rows)."
)


def _measure_description(category_id: str) -> str:
    listed = "; ".join(
        f"{m.value} ({m.measure_id}: {m.cdc_name}; BRFSS {m.year})"
        for m in measures_in(category_id)
    )
    never_add = (
        f"measures never add: one adult can count in several, even though "
        f"{_SAME_ADULTS_TEXT}."
        if _same_adults(category_id)
        else "measures never add (one adult can count in several, and they "
        "cover different adults)."
    )
    return (
        f"PLACES measure in CDC's {CATEGORIES[category_id]} category (CDC's "
        "measureid and full measure name, which names the adults the share is "
        f"of, in parentheses): {listed}. Every measure rests on BRFSS "
        "respondents' own answers; CDC's measure definitions: "
        f"{MEASURE_DEFINITIONS_URL}. No total value: pick one measure; "
        f"{never_add}"
    )


def column_specs(category_id: str) -> list[dict]:
    """The ``columns=[...]`` declaration, in STANDARD_COLUMNS order."""
    return [
        *_key_column_specs(category_id),
        *_crude_column_specs(category_id),
        *_age_adjusted_column_specs(category_id),
    ]


def _key_column_specs(category_id: str) -> list[dict]:
    """``year``, the two geography keys and ``measure``."""
    by_year = _years(category_id)
    latest = max(by_year)
    # Name the measures of the earlier (every-other-year) BRFSS years.
    named = [
        f"{y} for {_join([m.value for m in ms])}"
        for y, ms in by_year.items()
        if y != latest
    ]
    year_text = (
        "; ".join([*named, f"{latest} for every other measure"])
        if named
        else f"{latest} for every measure"
    )
    first = measures_in(category_id)[0]
    return [
        {
            "name": "year",
            "type": "int32",
            "nullable": False,
            "example": first.year,
            "description": (
                "BRFSS survey year the estimate is modeled from, as CDC serves "
                f"it ({year_text}). Every row is from CDC's {RELEASE} PLACES "
                "release and each measure has one year (see year_meaning)."
            ),
        },
        {
            "name": "county_fips",
            "type": "string",
            "example": "13121",
            "description": (
                "5-digit county FIPS code (FK to the counties dimension), set "
                "on county rows. NULL on tract rows: the tracts dimension "
                "gives each tract's county."
            ),
            "null_meaning": "Tract row (the row's geography is tract_geoid).",
        },
        {
            "name": "tract_geoid",
            "type": "string",
            "example": "13121000100",
            "description": (
                "11-digit 2020 census tract GEOID (FK to the tracts dimension), "
                "set on tract rows. NULL on county rows. The 12 special-use and "
                "water tracts of the dimension have no estimates."
            ),
            "null_meaning": "County row (the row's geography is county_fips).",
        },
        {
            "name": "measure",
            "type": "string",
            "nullable": False,
            "validValues": [m.value for m in measures_in(category_id)],
            "example": first.value,
            "label": "Measure",
            "short_description": (
                f"CDC PLACES {CATEGORIES[category_id].lower()} measure; pick "
                "one (measures never add)."
            ),
            "description": _measure_description(category_id),
        },
    ]


def _crude_column_specs(category_id: str) -> list[dict]:
    """The key metric (crude prevalence) and its 95% bounds."""
    prose = CATEGORY_PROSE[category_id]
    return [
        {
            "name": KEY_METRIC,
            "type": "float64",
            "unit": "proportion",
            "key_metric": True,
            "label": "Share of Adults (Crude Prevalence)",
            "example": 0.313,
            "short_description": (
                "Estimated share of the measure's adults in the county or "
                "tract (CDC model-based crude prevalence)."
            ),
            "description": (
                "Crude prevalence: CDC PLACES' model-based estimate of the "
                "share of adults in the county or tract with the measure, among "
                f"the adults the measure covers ({_groups_text(category_id)}), "
                "as a proportion (CDC's percent divided by 100; 0.313 = "
                f"31.3%%). It estimates {prose.share} and is the only statistic "
                "CDC publishes for tracts, so it is on every row; tract and "
                "county figures come from separate models, so compare a tract "
                "with its county only with both intervals in view. An estimate, "
                "not a survey count: modeled from BRFSS answers with multilevel "
                "regression and post-stratification; read it with its 95%% "
                "confidence interval. Never add across measures or average "
                "across places."
            ),
        },
        {
            "name": CI_LOWER,
            "type": "float64",
            "unit": "proportion",
            "label": "Crude Prevalence 95% CI Lower Bound",
            "example": 0.278,
            "description": (
                f"Lower bound of the 95%% confidence interval of {KEY_METRIC}, "
                f"{_CI_TEXT}"
            ),
        },
        {
            "name": CI_UPPER,
            "type": "float64",
            "unit": "proportion",
            "label": "Crude Prevalence 95% CI Upper Bound",
            "example": 0.348,
            "description": (
                f"Upper bound of the 95%% confidence interval of {KEY_METRIC}, "
                f"{_CI_TEXT}"
            ),
        },
    ]


def _age_adjusted_column_specs(category_id: str) -> list[dict]:
    """Age-adjusted prevalence and its 95% bounds (county rows only)."""
    older = CATEGORY_PROSE[category_id].older
    return [
        {
            "name": AGE_ADJUSTED_METRIC,
            "type": "float64",
            "unit": "proportion",
            "label": "Share of Adults (Age-Adjusted Prevalence)",
            "example": 0.265,
            "null_meaning": _AGE_ADJUSTED_NULL,
            "description": (
                "Age-adjusted prevalence, county rows only: CDC's model-based "
                "estimate of the share the county would have with a standard "
                "U.S. adult age distribution, as a proportion. Use it to "
                "compare counties whose populations differ in age (a county "
                f"with more older adults shows {older}); use {KEY_METRIC} for "
                "the actual share. NULL on tract rows: CDC publishes it for "
                "counties only."
            ),
        },
        {
            "name": AGE_ADJUSTED_CI_LOWER,
            "type": "float64",
            "unit": "proportion",
            "label": "Age-Adjusted Prevalence 95% CI Lower Bound",
            "example": 0.234,
            "null_meaning": _AGE_ADJUSTED_NULL,
            "description": (
                "Lower bound of the 95%% confidence interval of "
                f"{AGE_ADJUSTED_METRIC} (county rows only), {_CI_TEXT}"
            ),
        },
        {
            "name": AGE_ADJUSTED_CI_UPPER,
            "type": "float64",
            "unit": "proportion",
            "label": "Age-Adjusted Prevalence 95% CI Upper Bound",
            "example": 0.297,
            "null_meaning": _AGE_ADJUSTED_NULL,
            "description": (
                "Upper bound of the 95%% confidence interval of "
                f"{AGE_ADJUSTED_METRIC} (county rows only), {_CI_TEXT}"
            ),
        },
    ]


def _inside_interval(value: str, lower: str, upper: str) -> str:
    return (
        f"SELECT COUNT(*) FROM {{object}} WHERE {value} IS NOT NULL AND "
        f"{lower} IS NOT NULL AND {upper} IS NOT NULL AND ({lower} > {value} "
        f"OR {value} > {upper})"
    )


def _tract_gaps(category_id: str) -> dict[str, list[str]]:
    """Tract GEOID -> the category's measure values CDC did not estimate."""
    gaps: dict[str, list[str]] = {}
    for mid, places in MISSING_TRACT_ESTIMATES.items():
        if MEASURES[mid].category_id == category_id:
            for tract in places:
                gaps.setdefault(tract, []).append(MEASURES[mid].value)
    return gaps


def _interval_checks() -> list[dict]:
    """Each estimate inside its interval; which trio is published where."""
    return [
        {
            "name": "crude_prevalence_inside_its_confidence_interval",
            "description": (
                f"{CI_LOWER} <= {KEY_METRIC} <= {CI_UPPER} on every row: CDC's "
                "95% interval brackets its estimate (all rounded to 0.001, so "
                "equality is allowed)."
            ),
            "dimension": "accuracy",
            "query": _inside_interval(KEY_METRIC, CI_LOWER, CI_UPPER),
            "mustBe": 0,
        },
        {
            "name": "age_adjusted_prevalence_inside_its_confidence_interval",
            "description": (
                f"{AGE_ADJUSTED_CI_LOWER} <= {AGE_ADJUSTED_METRIC} <= "
                f"{AGE_ADJUSTED_CI_UPPER} wherever published (county rows)."
            ),
            "dimension": "accuracy",
            "query": _inside_interval(
                AGE_ADJUSTED_METRIC, AGE_ADJUSTED_CI_LOWER, AGE_ADJUSTED_CI_UPPER
            ),
            "mustBe": 0,
        },
        {
            "name": "age_adjusted_on_county_rows_only",
            "description": (
                "The age-adjusted estimate and both bounds are NULL on every "
                "tract row (CDC publishes them for counties only) and present "
                "on every county row."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE (tract_geoid IS NOT NULL AND ("
                + " OR ".join(f"{c} IS NOT NULL" for c in AGE_ADJUSTED_TRIO)
                + ")) OR (county_fips IS NOT NULL AND ("
                + " OR ".join(f"{c} IS NULL" for c in AGE_ADJUSTED_TRIO)
                + "))"
            ),
            "mustBe": 0,
        },
        {
            "name": "crude_prevalence_and_interval_on_every_row",
            "description": (
                f"{KEY_METRIC} and both bounds are published on every row: CDC "
                f"suppresses no Georgia estimate in the {RELEASE} release (a "
                "footnoted or blank estimate stops the transform)."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE "
                + " OR ".join(f"{c} IS NULL" for c in CRUDE_TRIO)
            ),
            "mustBe": 0,
        },
    ]


def _grid_checks(category_id: str) -> list[dict]:
    """The full county and tract grids, less the documented tract gaps."""
    n = len(measures_in(category_id))
    gaps = sorted(_tract_gaps(category_id).items())
    # A gap tract has one row fewer per missing measure; the gap pairs never
    # appear, and neither do the special-use tracts.
    expected_n = (
        "CASE "
        + " ".join(f"WHEN tract_geoid = '{t}' THEN {n - len(vs)}" for t, vs in gaps)
        + f" ELSE {n} END"
        if gaps
        else str(n)
    )
    gap_pairs = "".join(
        f" OR (tract_geoid = '{t}' AND measure IN ({_quoted(vs)}))" for t, vs in gaps
    )
    gap_text = (
        "; documented gaps: "
        + ", ".join(f"tract {t} has no {_join(vs)}" for t, vs in gaps)
        if gaps
        else ""
    )
    num_tracts = pl.read_parquet(TRACTS_DIM).height - len(TRACTS_WITHOUT_ESTIMATES)
    return [
        {
            "name": "every_county_has_every_measure",
            "description": (
                f"All {NUM_COUNTIES} counties, each with one row per measure ({n})."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT (SELECT COUNT(*) FROM (SELECT county_fips, COUNT(*) AS n "
                "FROM {object} WHERE county_fips IS NOT NULL GROUP BY county_fips) "
                f"WHERE n <> {n}) + (SELECT ABS(COUNT(DISTINCT county_fips) - "
                f"{NUM_COUNTIES}) FROM {{object}})"
            ),
            "mustBe": 0,
        },
        {
            "name": "every_tract_has_every_measure_but_documented_gaps",
            "description": (
                f"{num_tracts:,} tracts, none of them the "
                f"{len(TRACTS_WITHOUT_ESTIMATES)} special-use and water tracts "
                f"CDC does not estimate, each with one row per measure ({n})"
                f"{gap_text}."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT (SELECT COUNT(*) FROM (SELECT tract_geoid, COUNT(*) AS n "
                "FROM {object} WHERE tract_geoid IS NOT NULL GROUP BY tract_geoid) "
                f"WHERE n <> {expected_n}) + (SELECT ABS(COUNT(DISTINCT "
                f"tract_geoid) - {num_tracts}) FROM {{object}}) + (SELECT "
                "COUNT(*) FROM {object} WHERE tract_geoid IN "
                f"({_quoted(TRACTS_WITHOUT_ESTIMATES)}){gap_pairs})"
            ),
            "mustBe": 0,
        },
    ]


def quality_checks(category_id: str) -> list[dict]:
    """The checks every PLACES category topic carries (§15b)."""
    by_year = _years(category_id)
    year_terms = " OR ".join(
        f"(measure IN ({_quoted(m.value for m in ms)}) AND year = {y})"
        for y, ms in by_year.items()
    )
    return [
        *_interval_checks(),
        {
            "name": "one_geography_key_per_row_no_state_row",
            "description": (
                "Each row is a county (county_fips set, tract_geoid NULL) or a "
                "tract (the reverse); PLACES publishes no state row."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE "
                "(county_fips IS NULL) = (tract_geoid IS NULL)"
            ),
            "mustBe": 0,
        },
        {
            "name": "expected_brfss_year_per_measure",
            "description": (
                f"Each measure carries its BRFSS year in the {RELEASE} release ("
                + "; ".join(
                    f"{y}: {_join([m.value for m in ms])}" for y, ms in by_year.items()
                )
                + ")."
            ),
            "dimension": "consistency",
            "query": f"SELECT COUNT(*) FROM {{object}} WHERE NOT ({year_terms})",
            "mustBe": 0,
        },
        *_grid_checks(category_id),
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

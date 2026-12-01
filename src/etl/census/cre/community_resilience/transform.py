"""Transform the Census Community Resilience Estimates (CRE) into gold.

One row per edition year x geography (county 2016-2024, census tract
2020-2024) carrying the Census Bureau's MODELED estimate of how many residents
have zero, one or two, or three or more of the ten CRE components of social
vulnerability (household and individual risk factors measured in the American
Community Survey: a low income-to-poverty ratio, disability, no health
insurance, age 65 and over, crowding, a communication barrier, employment,
broadband access and others), as counts and as shares of the CRE universe
population, each with its published 90%% margin of error. Key metric:
``pct_three_plus_components`` (the "most socially vulnerable" share).

Measure-family verdict (bronze-data-structure.md, SINGLE TOPIC): one event,
the number of components a resident has. The three bands (0 / 1-2 / 3+)
partition the universe population ``POPUNI`` (criterion 4, same-event bands);
``PRED3_E`` is the key metric's numerator and ``POPUNI`` its denominator
(criterion 2). Served wide, one column family per band, as the structure doc
proposes - a single headline 3+ share is what users ask for, and a long
``vulnerability_components`` categorical with no 'all' total would force every
consumer to pick a band before seeing anything.

Source shape (bronze-data-structure.md): one national county CSV and one
national tract CSV per edition (``CRE_{yy}_{County|Tract}.csv``), the edition
year in the file name only. Identifier columns differ by era, detected by
column signature (``ERA_SIGNATURES``): 2016-2018 and 2020-2023 carry
``WATER_TRACT`` on the tract file, 2019 does not (and pads nothing), 2024 adds
``CBSA``. Measure columns are identical in every edition. Geography comes from
``GEO_ID`` (its last 5 / 11 characters), cross-checked against the zero-padded
``STATE`` / ``COUNTY`` / ``TRACT`` components.

Decisions this module owns
--------------------------

- **Tract vintage.** The 2016-2019 editions are on 2010 census tracts (the
  2019 file layout says so; 709 of Georgia's 1,964-1,969 GEOIDs in those
  editions do not exist in the 2020-vintage tracts dimension). They are NOT
  forced onto the 2020 tracts FK: their tract rows are read, reconciled to
  the county rows, then dropped (``record_filtered``), and those editions are
  served at county level only. From 2020 on, every Georgia tract GEOID is in
  the dimension (2,796 rows each). ``check_tract_vintage`` hard-fails if
  either half of that stops being true (a pre-2020 edition that fully matches
  the 2020 dimension, or a 2020+ edition that does not).
- **No state row.** The Census state file was not pulled and the transform
  computes none: a summed statewide count is exact but has no derivable
  margin. ``limitations`` says how to combine counties.
- **Rates as published.** ``pct_*`` = ``PRED*_PE / 100`` and ``pct_*_moe`` =
  ``PRED*_PM / 100``, rounded to 4 places (the source publishes two decimals
  of a percent; ``check_two_decimals`` hard-fails if a served value carries
  more, so the rounding is lossless and only strips float noise). The
  published rate equals count / ``POPUNI`` within that rounding in every
  served edition (a contract quality check enforces it), and the published
  rate margin equals count margin / ``POPUNI`` within rounding except in the
  2019 county file, where it is within 0.03 points (enforced with a wider
  2019 tolerance).
- **§4b mask - rates over a zero universe.** Twelve tracts per 2020-2024
  edition (five all-water tracts flagged ``WATER_TRACT`` and seven special
  land-use tracts, 98xxxx) have ``POPUNI`` 0. Their counts and count margins
  are 0 (real: no in-universe residents), but a share of nobody is undefined.
  The Census publishes 0 for those rates in 2020 and 2022-2024 ("modeled
  estimates are set to equal zero", 2022 layout) and, in the 2021 edition,
  NONZERO modeled rates (e.g. 39.92 percent with zero population; "Modeled
  estimates are still outputted for these tracts", 2021 layout). The 2019
  edition does the same on its six zero-population 2010 tracts, which are not
  served. So the mask keys on ``POPUNI`` = 0, never on all-zero rows. Both are
  placeholders, not shares, so ``_null_rates_over_zero_population`` NULLs
  the six rate / rate-margin columns on those rows (recorded per column with
  ``record_masked``); the co-null rule is a contract quality check.
- **Count margins are Float64.** The 2021 and 2022 editions publish count
  margins to one decimal; served as published. Point estimates are integers
  in every edition (Int64).
- **Method eras are documented, not corrected.** Each edition is a separate
  model run on its own year's ACS 1-year sample, population estimates and
  decennial base: the 2010 Census for 2016-2019 and the 2020 Census from 2020
  on (the 2016, 2017, 2018 and 2020 quick guides; the 2024 technical
  documentation). The 2016-2018 and 2020 editions are the Census's
  "historical CRE data series", first published 2026-05-28 and "mostly
  mirror[ing]" the 2024 method; 2019 (August 2021, the first release after
  the experimental CRE of 2018 data was redesigned) and 2021-2023 are older
  postings. The 2020 quick guide urges "caution when using CRE 2020
  estimates and comparing them to CRE estimates from other years" (pandemic
  ACS collection, experimental 1-year weights, an adapted variance method).
  The Census's county variance method changed for 2023-2024 and gives
  "consistently smaller" county margins than in 2019 and 2021-2022; the
  observed median county 3+ margin / estimate is 0.37 (2019), 0.34 (2021),
  0.26 (2022) vs 0.18-0.22 in every other edition (``moe_scale_by_edition``
  manifest note). Said in ``limitations``.
- **year** = the edition year (estimates "of social vulnerability for
  {year}"; geography "consistent with the {year} ACS"). It labels the year
  the figures describe, so no ``year_meaning`` is declared. CRE is a
  single-year (ACS 1-year) product, so the ACS 5-year no-differencing rule
  does not apply; the method-era caveat does.
- **Additivity.** No categorical grain column, so no ``non_additive``
  declaration: the band counts add to ``num_population`` and add across
  tracts (tract counts sum exactly to the county row in every edition,
  asserted at build time for all nine editions and enforced on gold for
  2020-2024) and across counties. Rates and margins never add; ``usage``
  gives the pooled-share formula.
- ``zero_is_real=True`` (a published 0 count is real; there is no
  suppression) and ``suppressed_to_null=False``.
- Metric casts use ``strict=True`` deliberately (the census-domain
  convention): the source is verified all-numeric with no suppression
  markers in any Georgia row, so a non-numeric cell is schema drift and must
  hard-fail rather than silently NULL. ``check_no_null_metrics`` hard-fails on
  a NULL that the reader's suppression list could have produced.
- Encoding: every file but 2019 is Latin-1 ("Dona Ana County", New Mexico);
  read with ``utf8-lossy``. Only out-of-state names carry non-ASCII bytes and
  ``NAME`` is never served. The 2019 county file's UTF-8 BOM is stripped by
  the reader (``require_columns`` would fail on ``\\ufeffGEO_ID`` otherwise).
- Dedup tie-break (``sort_col="num_population"``) is a documented no-op: one
  county file and one tract file per edition yield exactly one row per
  (year, geography), which the collision guard proves.

Quality checks authored (§15b): the band counts partition num_population
exactly; band shares sum to 1 within the source's rounding; each share and
each share margin reproduces from its count / num_population; rates NULL
exactly when num_population is 0; zero-population rows carry zero counts and
count margins; counts never NULL; tract counts sum exactly to their county
row; the 159-county / 2,796-tract-from-2020 shape; district_code always NULL.

Usage:
    uv run python -m src.etl.census.cre.community_resilience.transform
"""

from __future__ import annotations

import logging
import re
from pathlib import Path

import polars as pl

from src.etl.census._readers import require_columns
from src.utils.metadata import write_data_dictionary
from src.utils.readers import list_bronze_files, read_bronze_file
from src.utils.transformers import (
    CENSUS_DETAIL_LEVEL_FILES,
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
    CENSUS_DOMAIN_CONFIG,
    check_null_rate_spikes,
    run_topic_validation,
)

logger = logging.getLogger(__name__)

TOPIC = "community_resilience"
BRONZE_DIR = Path("data/bronze/census/cre/community_resilience")
GOLD_DIR = Path("data/gold/census/community_resilience")
TRACTS_DIM = Path("data/gold/_dimensions/tracts.parquet")

SOURCE_URL = (
    "https://www.census.gov/programs-surveys/community-resilience-estimates/"
    "data/datasets.html"
)

GEORGIA_STATE_FIPS = "13"
NUM_GEORGIA_COUNTIES = 159
NUM_GEORGIA_TRACTS_2020 = 2796
# First edition on 2020 census tracts: each edition's geography is
# "consistent with the {year} ACS", and the ACS moved to 2020 tracts with
# data year 2020 (verified against the tracts dimension by check_tract_vintage).
FIRST_2020_TRACT_EDITION = 2020

FILE_PATTERN = re.compile(r"^CRE_(\d{2})_(County|Tract)\.csv$")
FILE_LEVEL = {"County": "county", "Tract": "tract"}

# GEO_ID = summary-level prefix + FIPS / GEOID; the gold key is the suffix.
GEO_ID_PREFIX = {"county": "0500000US", "tract": "1400000US"}
GEO_KEY = {"county": "county_fips", "tract": "tract_geoid"}
GEO_KEY_LENGTH = {"county": 5, "tract": 11}
# Zero-padded widths of the FIPS components the GEO_ID suffix must equal
# (2019's tract file publishes COUNTY / TRACT unpadded, e.g. "1" / "20100").
COMPONENT_WIDTHS = {
    "county": [("STATE", 2), ("COUNTY", 3)],
    "tract": [("STATE", 2), ("COUNTY", 3), ("TRACT", 6)],
}

# Era signatures, most specific first. The era only changes identifier
# columns (CBSA added in 2024; WATER_TRACT absent in 2019) - every edition
# carries the same measure columns - so era drives the WATER_TRACT check and
# the manifest record, never the measure mapping.
ERA_SIGNATURES: dict[str, list[str]] = {
    "tract_cbsa": ["GEO_ID", "STATE", "COUNTY", "TRACT", "CBSA", "WATER_TRACT"],
    "tract_water_flag": ["GEO_ID", "STATE", "COUNTY", "TRACT", "WATER_TRACT"],
    "tract_no_water_flag": ["GEO_ID", "STATE", "COUNTY", "TRACT"],
    "county_cbsa": ["GEO_ID", "STATE", "COUNTY", "CBSA"],
    "county": ["GEO_ID", "STATE", "COUNTY"],
}

# Gold band name -> source PRED{suffix} (0, 1-2, 3+ components).
BANDS: dict[str, str] = {"three_plus": "3", "one_two": "12", "zero": "0"}
SOURCE_MEASURES = ["POPUNI"] + [
    f"PRED{code}_{stat}" for code in BANDS.values() for stat in ("E", "M", "PE", "PM")
]


def _band_columns(band: str) -> list[str]:
    return [
        f"pct_{band}_components",
        f"pct_{band}_components_moe",
        f"num_{band}_components",
        f"num_{band}_components_moe",
    ]


STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "district_code",
    "tract_geoid",
    *[col for band in BANDS for col in _band_columns(band)],
    "num_population",
    "detail_level",
]

TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "district_code": pl.Utf8,
    "tract_geoid": pl.Utf8,
    **{f"pct_{b}_components": pl.Float64 for b in BANDS},
    **{f"pct_{b}_components_moe": pl.Float64 for b in BANDS},
    **{f"num_{b}_components": pl.Int64 for b in BANDS},
    # Float64: the 2021 and 2022 editions publish count margins to one decimal.
    **{f"num_{b}_components_moe": pl.Float64 for b in BANDS},
    "num_population": pl.Int64,
    "detail_level": pl.Utf8,
}

METRIC_COLUMNS = [c for c in STANDARD_COLUMNS[4:] if c != "detail_level"]
RATE_COLUMNS = [c for c in METRIC_COLUMNS if c.startswith("pct_")]
COUNT_COLUMNS = [c for c in METRIC_COLUMNS if c.startswith("num_")]
NATURAL_KEYS = ["year", "county_fips", "district_code", "tract_geoid"]
DEDUP_KEYS = {"county": ["year", "county_fips"], "tract": ["year", "tract_geoid"]}

# Contract tolerances (0-1 scale). The source rounds rates to two decimals of
# a percent (0.005 points = 0.00005); 1e-7 absorbs float noise only.
RATE_ROUNDING_TOLERANCE = 0.0000501
# The three published band rates sum to 100 within +-0.01 points.
BAND_SUM_TOLERANCE = 0.000101
# 2019's county rate margins deviate from count margin / POPUNI by up to 0.0255
# points (an older computation); every other served edition within rounding.
RATE_MOE_TOLERANCE_2019 = 0.0003
# Counts whose tracts must sum exactly to the county row (quality check).
TRACT_SUM_COLUMNS = ["num_population"] + [f"num_{b}_components" for b in BANDS]


# ---------------------------------------------------------------------------
# Contract quality checks (§15b)
# ---------------------------------------------------------------------------


def _any_band(template: str, joiner: str = " OR ") -> str:
    """Repeat a per-band SQL predicate over the three bands."""
    return "(" + joiner.join(template.format(b=b) for b in BANDS) + ")"


QUALITY_CHECKS = [
    {
        "name": "band_counts_partition_num_population",
        "description": (
            "Every resident is in exactly one band: num_zero_components + "
            "num_one_two_components + num_three_plus_components equals "
            "num_population exactly on every row (the source identity, held by "
            "every Georgia county and tract row of all nine editions)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object}"
            " WHERE num_population IS NOT NULL"
            "   AND num_zero_components IS NOT NULL"
            "   AND num_one_two_components IS NOT NULL"
            "   AND num_three_plus_components IS NOT NULL"
            "   AND num_zero_components + num_one_two_components"
            "       + num_three_plus_components <> num_population"
        ),
        "mustBe": 0,
    },
    {
        "name": "band_shares_sum_to_one",
        "description": (
            "Partition-sums-to-one: on rows with residents, the three published "
            "band shares sum to 1 within the source's rounding (each is published "
            "to two decimals of a percent, so the sum is 100 +- 0.01 points)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object}"
            " WHERE num_population > 0"
            "   AND pct_zero_components IS NOT NULL"
            "   AND pct_one_two_components IS NOT NULL"
            "   AND pct_three_plus_components IS NOT NULL"
            "   AND ABS(pct_zero_components + pct_one_two_components"
            f"          + pct_three_plus_components - 1) > {BAND_SUM_TOLERANCE}"
        ),
        "mustBe": 0,
    },
    {
        "name": "band_shares_reproduce_from_counts",
        "description": (
            "Each published share equals its count / num_population within the "
            "source's two-decimal-percent rounding (0.00005 on the 0-1 scale), "
            "so a share paired with the wrong band, row or year fails."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object}"
            " WHERE num_population > 0 AND "
            + _any_band(
                "(pct_{b}_components IS NOT NULL AND num_{b}_components IS NOT NULL"
                " AND ABS(pct_{b}_components - num_{b}_components * 1.0"
                f" / num_population) > {RATE_ROUNDING_TOLERANCE})"
            )
        ),
        "mustBe": 0,
    },
    {
        "name": "share_margins_reproduce_from_count_margins",
        "description": (
            "Each published share margin equals its count margin / "
            "num_population (the universe is treated as exact by the model) "
            "within the source's rounding - except the 2019 edition, whose "
            "county share margins deviate by up to 0.0255 points and get a "
            "0.0003 tolerance. Catches a margin paired with the wrong band."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object}"
            " WHERE num_population > 0 AND "
            + _any_band(
                "(pct_{b}_components_moe IS NOT NULL"
                " AND num_{b}_components_moe IS NOT NULL"
                " AND ABS(pct_{b}_components_moe - num_{b}_components_moe"
                " / num_population) > CASE WHEN year = 2019"
                f" THEN {RATE_MOE_TOLERANCE_2019} ELSE {RATE_ROUNDING_TOLERANCE} END)"
            )
        ),
        "mustBe": 0,
    },
    {
        "name": "shares_null_iff_zero_population",
        "description": (
            "Co-null rule (§4b mask): every share and share margin is NULL "
            "exactly when num_population is 0 (a share of nobody is undefined; "
            "the Census publishes 0, or in 2021 a modeled rate, there) and "
            "present on every row with residents."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object}"
            " WHERE num_population IS NOT NULL AND "
            + _any_band(
                "((num_population = 0) <> (pct_{b}_components IS NULL)"
                " OR (num_population = 0) <> (pct_{b}_components_moe IS NULL))"
            )
        ),
        "mustBe": 0,
    },
    {
        "name": "zero_population_rows_carry_zero_counts_and_margins",
        "description": (
            "Structural fact: a row with no in-universe residents (the "
            "all-water and special land-use tracts) carries 0 in every band "
            "count and every count margin, as published."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object}"
            " WHERE num_population = 0 AND "
            + _any_band("(num_{b}_components <> 0 OR num_{b}_components_moe <> 0)")
        ),
        "mustBe": 0,
    },
    {
        "name": "counts_and_count_margins_never_null",
        "description": (
            "The source publishes every count and count margin for every "
            "geography with no suppression, so a NULL count can only be a "
            "transform defect."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM {object}"
            " WHERE num_population IS NULL OR "
            + _any_band("num_{b}_components IS NULL OR num_{b}_components_moe IS NULL")
        ),
        "mustBe": 0,
    },
    {
        "name": "tract_counts_sum_to_county_row",
        "description": (
            "Strict partition: in every year with tract rows, the tracts of "
            "each county sum EXACTLY to that county's row for num_population "
            "and each band count (the Census builds county estimates from its "
            "tracts). Pivot-style over county = first 5 characters of "
            "tract_geoid, never a self-join; a county with tracts but no county "
            "row also fails."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            "  SELECT year, COALESCE(county_fips, SUBSTR(tract_geoid, 1, 5)) AS cf,"
            "    COUNT(CASE WHEN tract_geoid IS NOT NULL THEN 1 END) AS n_tracts,"
            + "".join(
                f"    MAX(CASE WHEN county_fips IS NOT NULL THEN {col} END) AS c_{i},"
                f"    SUM(CASE WHEN tract_geoid IS NOT NULL THEN {col} END) AS t_{i},"
                for i, col in enumerate(TRACT_SUM_COLUMNS)
            )
            + "    1 AS _end"
            "  FROM {object}"
            "  GROUP BY 1, 2"
            ") WHERE n_tracts > 0 AND ("
            + " OR ".join(
                f"c_{i} IS NULL OR c_{i} <> t_{i}"
                for i in range(len(TRACT_SUM_COLUMNS))
            )
            + ")"
        ),
        "mustBe": 0,
    },
    {
        "name": "geography_shape_per_year",
        "description": (
            f"Every year has exactly {NUM_GEORGIA_COUNTIES} county rows and no "
            "state or other rows; years from 2020 on have exactly "
            f"{NUM_GEORGIA_TRACTS_2020} tract rows (2020 census tracts) and "
            "earlier years none (their 2010-tract rows are not served)."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM ("
            "  SELECT year,"
            "    COUNT(CASE WHEN county_fips IS NOT NULL THEN 1 END) AS n_county,"
            "    COUNT(CASE WHEN tract_geoid IS NOT NULL THEN 1 END) AS n_tract,"
            "    COUNT(CASE WHEN county_fips IS NULL AND tract_geoid IS NULL"
            "          THEN 1 END) AS n_other"
            "  FROM {object}"
            "  GROUP BY year"
            f") WHERE n_county <> {NUM_GEORGIA_COUNTIES} OR n_other <> 0"
            f"  OR n_tract <> CASE WHEN year >= {FIRST_2020_TRACT_EDITION}"
            f"                THEN {NUM_GEORGIA_TRACTS_2020} ELSE 0 END"
        ),
        "mustBe": 0,
    },
    {
        "name": "district_code_always_null",
        "description": (
            "Structural fact: the CRE publishes no school-district geography, "
            "so district_code is NULL on every row."
        ),
        "dimension": "consistency",
        "query": "SELECT COUNT(*) FROM {object} WHERE district_code IS NOT NULL",
        "mustBe": 0,
    },
]


# ---------------------------------------------------------------------------
# Contract prose
# ---------------------------------------------------------------------------

# Leads with what most misleads: Data Talk grounds on the first 500 chars cut
# at a sentence (answerer._truncate_at_sentence), and those must carry the
# modeled-estimate warning, edition-to-edition comparability (with the
# Census's 2020 caution) and the tract years. The opening is 482 chars.
LIMITATIONS = (
    "These are MODEL-BASED ESTIMATES, not counts: the Census Bureau's Community "
    "Resilience Estimates (CRE) model one year's American Community Survey "
    "responses, so every figure has a 90 percent margin of error (the _moe "
    "columns). Each year is a separately modeled edition: compare years with "
    "care, and 2020 (pandemic-era survey data) with extra care. Tract rows "
    "exist only for 2020-2024 (2020 tract boundaries); the 2016-2019 editions "
    "are on 2010 tracts and are served for counties only. A change between "
    "years mixes real change, sampling error in each year's ACS sample and "
    "method change, so never treat a small change as a trend. The population "
    "base is the 2010 Census for 2016-2019 and the 2020 Census from 2020 on. "
    "The 2016-2018 and 2020 editions are a historical series first published "
    "in May 2026 with the 2024 edition's method; 2019 (released in 2021, the "
    "first edition after the experimental CRE of 2018 data was redesigned) "
    "and 2021-2023 are earlier releases. The Census urges particular caution "
    "with the 2020 edition: the pandemic disrupted 2020 ACS collection, its "
    "1-year weights were experimental and its variance method was adapted, so "
    "compare 2020 with other years with extra care. County margins of error "
    "in 2019, 2021 and 2022 come from an older Census variance method and run "
    "much larger than in the other editions (median county margin for the 3+ "
    "count about 26-37 percent of the estimate, versus 18-22 percent), so "
    "margins are not comparable across those editions. Tract estimates are "
    "much less precise than county ones: the median tract margin for the 3+ "
    "count is 55-69 percent of the estimate, so many tract differences are "
    "within the margins. A component of social vulnerability "
    "is one of ten household or individual risk factors measured in the ACS "
    "(including a low income-to-poverty ratio, disability, no health "
    "insurance, age 65 and over, crowding, a communication barrier, "
    "employment and broadband access); the Census publishes only the 0 / 1-2 "
    "/ 3+ groups, never the individual components or which ones apply. "
    "Universe (num_population): residents excluding people in adult "
    "correctional and juvenile facilities and college dormitories; nursing-"
    "home and military-barracks residents are included with components "
    "assumed by the Census (the 2019 file layout calls it total population). "
    "The universe is the Census's own population estimate, treated as exact, "
    "so it has no margin. Shares are served as published (two decimals of a "
    "percent, divided by 100) and equal count / num_population. Twelve tracts "
    "in each 2020-2024 edition (five all-water and seven special land-use "
    "tracts) have no in-universe residents: their counts and count margins "
    "are 0 and their shares and share margins NULL. There is no state or "
    "school-district row: a statewide count is the sum of the 159 county "
    "counts (exact, but with no margin of error)."
)

USAGE = (
    "Star-schema fact table at county (2016-2024) and census-tract (2020-2024) "
    "grain; there are no state or school-district rows. Join the counties "
    "dimension on county_fips and the tracts dimension on tract_geoid (2020 "
    "tract boundaries); district_code is always NULL. pct_three_plus_components "
    "is the headline: the estimated share of residents with three or more "
    "components of social vulnerability. Every figure is a model-based "
    "estimate - quote it with its margin of error (the matching _moe column, "
    "90 percent confidence). The band counts add up to num_population and add "
    "across tracts and counties (a county's tracts sum exactly to its county "
    "row), but shares and margins never add: the estimated share for several "
    "places together is SUM(num_three_plus_components) / SUM(num_population), "
    "never an average of their shares, and no margin can be derived for a "
    "combination. Read directly with DuckDB over Parquet."
)


def _band_column_specs(band: str, label: str, phrase: str, source: str) -> list[dict]:
    """The four contract column dicts of one band (share, its margin, count, margin)."""
    is_key = band == "three_plus"
    share: dict = {
        "name": f"pct_{band}_components",
        "type": "float64",
        "unit": "proportion",
        "label": f"Share With {label} Vulnerability Components",
        "null_meaning": (
            "num_population is 0 (the all-water and special land-use tracts "
            "with no in-universe residents): a share of nobody is undefined. "
            "The Census publishes 0 there (in the 2021 edition a modeled "
            "rate), which is not a 0 percent share, so it is not served."
        ),
        "description": (
            f"Estimated share of the universe population (num_population) with "
            f"{phrase} of the ten CRE components of social vulnerability (0-1). "
            "A model-based estimate, served as published "
            f"({source}_PE / 100; the source rounds to two decimals of a "
            f"percent) and equal to num_{band}_components / num_population "
            "within that rounding. NULL only where num_population is 0 (the "
            "published 0, or the 2021 edition's modeled rate, over no residents "
            "is set to NULL as known-bad)."
        ),
    }
    if is_key:
        share["key_metric"] = True
        share["example"] = 0.189
        share["short_description"] = (
            "Estimated share of residents with three or more social-vulnerability "
            "components."
        )
        share["description"] += (
            " The headline measure: the Census Bureau's 'most socially "
            "vulnerable' group, least able to absorb and recover from a "
            "disaster or other shock."
        )
    share_moe = {
        "name": f"pct_{band}_components_moe",
        "type": "float64",
        "unit": "proportion",
        "null_meaning": (
            f"NULL exactly where pct_{band}_components is NULL (num_population is 0)."
        ),
        "description": (
            f"90 percent margin of error for pct_{band}_components (0-1 scale), "
            f"as published ({source}_PM / 100). Equals num_{band}_components_moe "
            "/ num_population within rounding (2019 county rows: within 0.03 "
            "points). County margins for 2019, 2021 and 2022 come from an older "
            "Census variance method and run larger than in other editions; do "
            "not compare margins across those editions."
        ),
    }
    count: dict = {
        "name": f"num_{band}_components",
        "type": "int64",
        "unit": "count",
        "label": f"People With {label} Vulnerability Components",
        "description": (
            f"Estimated number of people in the universe with {phrase} of the "
            f"ten CRE components of social vulnerability ({source}_E; a "
            "model-based estimate). Adds across tracts (a county's tracts sum "
            "exactly to its county row) and across counties; with the other two "
            "bands it sums exactly to num_population. 0 on tracts with no "
            "in-universe residents."
        ),
    }
    if is_key:
        count["metric_component"] = "numerator"
        count["description"] += " The numerator of pct_three_plus_components."
    count_moe = {
        "name": f"num_{band}_components_moe",
        "type": "float64",
        "unit": "count",
        "description": (
            f"90 percent margin of error for num_{band}_components, as published "
            f"({source}_M; to one decimal in the 2021 and 2022 editions, whole "
            "numbers otherwise). 0 on tracts with no in-universe residents. "
            "Margins never add across places."
        ),
    }
    return [share, share_moe, count, count_moe]


COLUMNS: list[dict] = [
    {
        "name": "year",
        "type": "int32",
        "nullable": False,
        "example": 2024,
        "description": (
            "Edition year: the year the estimates describe, modeled from that "
            "year's American Community Survey 1-year responses and population "
            "estimates (the 2024 edition, released January 2026, uses 2024 ACS "
            "data). One edition per year, 2016-2024; each is a separately "
            "modeled release, not a revision of the others. Tract rows exist "
            "for 2020-2024 only."
        ),
    },
    {
        "name": "county_fips",
        "type": "string",
        "example": "13121",
        "description": (
            "5-digit county FIPS code (state 13 + county), from the source "
            "GEO_ID. Populated on county rows (every year); NULL on tract rows."
        ),
    },
    {
        "name": "district_code",
        "type": "string",
        "description": (
            "Always NULL: the Community Resilience Estimates publish no "
            "school-district geography. Kept for the census domain's standard "
            "key shape."
        ),
    },
    {
        "name": "tract_geoid",
        "type": "string",
        "example": "13121001100",
        "description": (
            "11-digit 2020 census tract GEOID (FK to the tracts dimension), "
            "from the source GEO_ID. Populated on tract rows, which exist for "
            "2020-2024 only (the 2016-2019 editions use 2010 tract boundaries "
            "and are served at county level only); NULL on county rows."
        ),
    },
    *_band_column_specs("three_plus", "3+", "three or more", "PRED3"),
    *_band_column_specs("one_two", "1-2", "one or two", "PRED12"),
    *_band_column_specs("zero", "No", "none", "PRED0"),
    {
        "name": "num_population",
        "type": "int64",
        "unit": "count",
        "metric_component": "denominator",
        "label": "Universe Population",
        "description": (
            "The CRE universe population (POPUNI): residents excluding people "
            "in adult correctional and juvenile facilities and college "
            "dormitories. The Census's own population estimate (decennial "
            "census base updated with the Population Estimates Program and "
            "treated as exact by the model), so no margin is published. The "
            "three band counts sum exactly to it; the denominator of every "
            "share. 0 on tracts with no in-universe residents (all-water and "
            "special land-use tracts)."
        ),
    },
]


# ---------------------------------------------------------------------------
# Reading
# ---------------------------------------------------------------------------


def parse_file_name(path: Path) -> tuple[int, str]:
    """``CRE_{yy}_{County|Tract}.csv`` -> (edition year, detail level)."""
    match = FILE_PATTERN.match(path.name)
    if match is None:
        raise ValueError(f"unexpected bronze file name: {path.name}")
    return 2000 + int(match.group(1)), FILE_LEVEL[match.group(2)]


def read_georgia_rows(
    path: Path, year: int, level: str, manifest: TransformManifest
) -> pl.DataFrame:
    """Read one national CSV (all Utf8) and return its Georgia rows + gold key.

    Records the read loss and the file (national row count) on the manifest,
    hard-fails on a missing measure column or an era/level mismatch, and
    derives the geography key from GEO_ID after checking it against the
    zero-padded FIPS components.
    """
    # All-Utf8 read so zero-padded FIPS codes survive; utf8-lossy because 16
    # of 18 files are Latin-1 (out-of-state names only - NAME is never served).
    df, loss = read_bronze_file(
        path, infer_schema_length=0, return_loss=True, encoding="utf8-lossy"
    )
    manifest.record_read_loss(year, path.name, loss["raw_rows"], loss["parsed_rows"])

    era = detect_era_by_columns(df, ERA_SIGNATURES)
    if era is None or not era.startswith(level):
        raise ValueError(f"{path.name}: era {era!r} does not match level {level!r}")
    manifest.record_file(path, year, era, df.height, df.columns)
    require_columns(df, SOURCE_MEASURES, path.name)

    # National file -> Georgia only, keyed on the GEO_ID summary-level prefix
    # + state FIPS (robust to 2019's unpadded component columns).
    prefix = GEO_ID_PREFIX[level] + GEORGIA_STATE_FIPS
    is_georgia = pl.col("GEO_ID").str.starts_with(prefix)
    georgia = df.filter(is_georgia)
    other_states = (
        df.filter(~is_georgia)["GEO_ID"].str.slice(9, 2).unique().sort().head(3)
    )
    logger.info(
        f"{path.name} ({era}): kept {georgia.height:,} Georgia rows of "
        f"{df.height:,} (dropped {df.height - georgia.height:,} other-state rows, "
        f"e.g. state FIPS {other_states.to_list()})"
    )
    manifest.add_note(
        f"georgia_filter_{path.stem}",
        {"national_rows": df.height, "georgia_rows": georgia.height, "era": era},
    )

    key = GEO_KEY[level]
    georgia = georgia.with_columns(
        pl.col("GEO_ID").str.slice(len(GEO_ID_PREFIX[level])).alias(key)
    )
    _check_geo_ids(georgia, key, level, path.name)
    return georgia


def _check_geo_ids(georgia: pl.DataFrame, key: str, level: str, file_name: str) -> None:
    """Hard-fail unless every GEO_ID suffix is well-formed, unique and agrees
    with the zero-padded STATE / COUNTY (/ TRACT) components."""
    padded = pl.concat_str(
        [pl.col(col).str.zfill(width) for col, width in COMPONENT_WIDTHS[level]]
    )
    bad = georgia.filter(
        (pl.col(key).str.len_chars() != GEO_KEY_LENGTH[level])
        | ~pl.col(key).str.contains(r"^\d+$")
        | (pl.col(key) != padded)
    )
    if bad.height:
        raise ValueError(
            f"{file_name}: {bad.height} GEO_IDs malformed or disagreeing with "
            f"their FIPS components, e.g. {bad['GEO_ID'].head(3).to_list()}"
        )
    if georgia[key].n_unique() != georgia.height:
        raise ValueError(f"{file_name}: duplicate Georgia {key} values")


def cast_measures(georgia: pl.DataFrame, file_name: str) -> pl.DataFrame:
    """Type the measure columns (strict) and hard-fail on any NULL.

    strict=True on purpose (module docstring): the source is all-numeric with
    no suppression, so a non-numeric cell is schema drift. Point estimates
    are integers in every edition; margins and rates are floats.
    """
    exprs = [pl.col("POPUNI").cast(pl.Int64, strict=True)]
    for code in BANDS.values():
        exprs += [
            pl.col(f"PRED{code}_E").cast(pl.Int64, strict=True),
            pl.col(f"PRED{code}_M").cast(pl.Float64, strict=True),
            pl.col(f"PRED{code}_PE").cast(pl.Float64, strict=True),
            pl.col(f"PRED{code}_PM").cast(pl.Float64, strict=True),
        ]
    typed = georgia.with_columns(exprs)
    nulls = {c: n for c in SOURCE_MEASURES if (n := typed[c].null_count())}
    if nulls:
        raise ValueError(f"{file_name}: NULL measure values in Georgia rows: {nulls}")
    return typed


# ---------------------------------------------------------------------------
# Build-time source checks (on every Georgia row, including unserved ones)
# ---------------------------------------------------------------------------


def check_band_partition(typed: pl.DataFrame, file_name: str) -> None:
    """Hard-fail unless PRED0_E + PRED12_E + PRED3_E = POPUNI on every row."""
    total = pl.sum_horizontal([pl.col(f"PRED{c}_E") for c in BANDS.values()])
    bad = typed.filter(total != pl.col("POPUNI")).height
    if bad:
        raise ValueError(f"{file_name}: {bad} rows where the band counts != POPUNI")


def check_water_tracts(typed: pl.DataFrame, file_name: str) -> list[str]:
    """Return the flagged all-water tracts, hard-failing if any has residents."""
    if "WATER_TRACT" not in typed.columns:
        return []
    water = typed.filter(
        pl.col("WATER_TRACT").is_not_null() & (pl.col("WATER_TRACT") != "")
    )
    unexpected = sorted(set(water["WATER_TRACT"].unique()) - {"1"})
    if unexpected:
        raise ValueError(f"{file_name}: unexpected WATER_TRACT values {unexpected}")
    if water.filter(pl.col("POPUNI") != 0).height:
        raise ValueError(f"{file_name}: a WATER_TRACT=1 tract has POPUNI > 0")
    return sorted(water["tract_geoid"].to_list())


def reconcile_tracts_to_counties(
    county: pl.DataFrame, tract: pl.DataFrame, year: int
) -> dict:
    """Hard-fail unless each county's tracts sum exactly to its county row.

    Run on every edition (2010-tract editions included, before their tract
    rows are dropped) so the served county rows are proven to describe the
    same estimates as the tract files.
    """
    count_cols = ["POPUNI"] + [f"PRED{c}_E" for c in BANDS.values()]
    sums = (
        tract.with_columns(pl.col("tract_geoid").str.slice(0, 5).alias("county_fips"))
        .group_by("county_fips")
        .agg(pl.col(c).sum().alias(f"t_{c}") for c in count_cols)
    )
    joined = county.select("county_fips", *count_cols).join(
        sums, on="county_fips", how="full", coalesce=True
    )
    mismatch = joined.filter(
        pl.any_horizontal(
            pl.col(c).is_null()
            | pl.col(f"t_{c}").is_null()
            | (pl.col(c) != pl.col(f"t_{c}"))
            for c in count_cols
        )
    )
    if mismatch.height:
        examples = mismatch["county_fips"].head(3).to_list()
        raise ValueError(
            f"{year}: tract counts do not sum to the county row in "
            f"{mismatch.height} counties, e.g. {examples}"
        )
    return {"counties_reconciled": joined.height, "tracts": tract.height}


def check_tract_vintage(
    tract: pl.DataFrame, year: int, dim_geoids: pl.Series
) -> tuple[bool, dict]:
    """Decide whether an edition's tract rows are served; verify the decision.

    Pinned rule: editions from FIRST_2020_TRACT_EDITION on are on 2020 tracts.
    Verified against the tracts dimension both ways, so a misjudged vintage
    hard-fails instead of loading 2010 GEOIDs onto the 2020 FK (or dropping
    2020 rows).
    """
    absent = tract.filter(~pl.col("tract_geoid").is_in(dim_geoids))[
        "tract_geoid"
    ].to_list()
    serve = year >= FIRST_2020_TRACT_EDITION
    if serve and (absent or tract.height != NUM_GEORGIA_TRACTS_2020):
        raise ValueError(
            f"{year}: expected {NUM_GEORGIA_TRACTS_2020} 2020-vintage tracts, got "
            f"{tract.height} with {len(absent)} absent from the tracts dimension "
            f"(e.g. {absent[:3]})"
        )
    if not serve and not absent:
        raise ValueError(
            f"{year}: every tract GEOID is in the 2020 tracts dimension - the "
            "2010-vintage assumption for this edition no longer holds; review "
            "FIRST_2020_TRACT_EDITION before serving"
        )
    return serve, {
        "georgia_tracts": tract.height,
        "absent_from_2020_tracts_dimension": len(absent),
        "vintage": "2020" if serve else "2010",
        "served": serve,
    }


def check_two_decimals(typed: pl.DataFrame, file_name: str) -> None:
    """Hard-fail if a served rate or rate margin has more than 2 decimals.

    The gold rounds PE/100 and PM/100 to 4 places to strip float noise; that
    is lossless only while the source keeps two decimals of a percent (the
    unserved 2019 tract file is the one with float artifacts like 39.150002).
    """
    cols = [f"PRED{c}_{s}" for c in BANDS.values() for s in ("PE", "PM")]
    worst = typed.select(
        pl.max_horizontal(
            ((pl.col(c) * 100) - (pl.col(c) * 100).round(0)).abs().max() for c in cols
        )
    ).item()
    if worst is not None and worst > 1e-6:
        raise ValueError(
            f"{file_name}: rates carry more than two decimals ({worst:.2e})"
        )


# ---------------------------------------------------------------------------
# Gold shaping
# ---------------------------------------------------------------------------


def to_gold(typed: pl.DataFrame, year: int, level: str) -> pl.DataFrame:
    """Select the gold columns for one (edition, level) frame."""
    null_str = pl.lit(None, dtype=pl.Utf8)
    exprs = [
        pl.lit(year, dtype=pl.Int32).alias("year"),
        (pl.col("county_fips") if level == "county" else null_str).alias("county_fips"),
        null_str.alias("district_code"),
        (pl.col("tract_geoid") if level == "tract" else null_str).alias("tract_geoid"),
    ]
    for band, code in BANDS.items():
        exprs += [
            # 0-100 -> 0-1; round(4) keeps the published two decimals of a
            # percent exactly and strips float noise (check_two_decimals).
            (pl.col(f"PRED{code}_PE") / 100).round(4).alias(f"pct_{band}_components"),
            (pl.col(f"PRED{code}_PM") / 100)
            .round(4)
            .alias(f"pct_{band}_components_moe"),
            pl.col(f"PRED{code}_E").alias(f"num_{band}_components"),
            pl.col(f"PRED{code}_M").alias(f"num_{band}_components_moe"),
        ]
    exprs += [
        pl.col("POPUNI").alias("num_population"),
        pl.lit(level).alias("detail_level"),
    ]
    return typed.select(exprs)


def _null_rates_over_zero_population(
    df: pl.DataFrame, manifest: TransformManifest
) -> pl.DataFrame:
    """§4b: NULL every share and share margin where num_population is 0.

    A share of nobody is undefined. The Census publishes 0 on those rows in
    2020 and 2022-2024 and a nonzero modeled rate in 2021 - placeholders, not
    shares. Counts and count margins (0, real) are kept, as is the row.
    """
    zero = pl.col("num_population") == 0
    # One scan: per rate column, the masked count, the nonzero (2021-style
    # modeled) subset, and the years each touches.
    zero_rows = df.filter(zero)
    years = sorted(zero_rows["year"].unique().to_list())
    stats = zero_rows.select(
        *[pl.col(c).is_not_null().sum().alias(f"{c}|n") for c in RATE_COLUMNS],
        *[(pl.col(c) != 0).sum().alias(f"{c}|nonzero") for c in RATE_COLUMNS],
        *[
            pl.col("year")
            .filter(pl.col(c) != 0)
            .unique()
            .sort()
            .implode()
            .alias(f"{c}|nonzero_years")
            for c in RATE_COLUMNS
        ],
    ).row(0, named=True)
    for col in RATE_COLUMNS:
        manifest.record_masked(
            col,
            stats[f"{col}|n"],
            "share or share margin over a zero universe (num_population = 0: "
            "all-water and special land-use tracts); published as 0, or as a "
            f"nonzero modeled value ({stats[f'{col}|nonzero']} here, years "
            f"{stats[f'{col}|nonzero_years']}), neither a share of anyone",
            years=years,
        )
    return df.with_columns(
        pl.when(zero).then(None).otherwise(pl.col(col)).alias(col)
        for col in RATE_COLUMNS
    )


def note_moe_scale(
    county_frames: dict[int, pl.DataFrame], manifest: TransformManifest
) -> None:
    """Note each edition's median county 3+ margin / estimate (method eras)."""
    note = {
        year: round(
            float(
                (
                    df["num_three_plus_components_moe"]
                    / df["num_three_plus_components"]
                ).median()
            ),
            3,
        )
        for year, df in sorted(county_frames.items())
    }
    logger.info(f"Median county 3+ count margin / estimate by edition: {note}")
    manifest.add_note(
        "moe_scale_by_edition",
        {
            "median_county_three_plus_moe_over_estimate": note,
            "explanation": (
                "The Census's county variance method changed for 2023-2024 "
                "(2024 technical documentation: county margins 'consistently "
                "smaller' than for 2018-2019 and 2021-2022); the 2016-2018 and "
                "2020 editions, issued May 2026, are on the smaller scale too."
            ),
        },
    )


# ---------------------------------------------------------------------------
# Pipeline
# ---------------------------------------------------------------------------


def process_edition(
    year: int,
    paths: dict[str, Path],
    dim_geoids: pl.Series,
    manifest: TransformManifest,
) -> list[pl.DataFrame]:
    """Read, check and shape one edition's county + tract files."""
    typed: dict[str, pl.DataFrame] = {}
    for level in ("county", "tract"):
        georgia = read_georgia_rows(paths[level], year, level, manifest)
        typed[level] = cast_measures(georgia, paths[level].name)
        check_band_partition(typed[level], paths[level].name)
    county, tract = typed["county"], typed["tract"]
    if county.height != NUM_GEORGIA_COUNTIES:
        raise ValueError(f"{year}: {county.height} Georgia counties, expected 159")
    manifest.record_bronze(year, county.height + tract.height)

    reconciliation = reconcile_tracts_to_counties(county, tract, year)
    serve_tracts, vintage = check_tract_vintage(tract, year, dim_geoids)
    water = check_water_tracts(tract, paths["tract"].name)
    zero_pop = sorted(tract.filter(pl.col("POPUNI") == 0)["tract_geoid"].to_list())
    manifest.add_note(
        f"edition_{year}",
        {
            **vintage,
            **reconciliation,
            "water_tracts": water,
            "zero_population_tracts": zero_pop,
        },
    )

    frames = [county]
    if serve_tracts:
        frames.append(tract)
    else:
        # 2010-boundary tracts cannot join the 2020 tracts dimension; the
        # edition is served at county level only (module docstring).
        logger.info(
            f"{year}: dropping {tract.height:,} tract rows on 2010 census tracts "
            f"({vintage['absent_from_2020_tracts_dimension']} GEOIDs absent from "
            f"the 2020 tracts dimension, e.g. {tract['tract_geoid'].head(3).to_list()})"
        )
        manifest.record_filtered(
            year,
            tract.height,
            "tract rows on 2010 census tract boundaries (edition before 2020): "
            "not joinable to the 2020-vintage tracts dimension; the edition's "
            "county rows are served",
        )
    for frame, level in zip(frames, ("county", "tract")):
        check_two_decimals(frame, paths[level].name)
    return [
        to_gold(frame, year, level) for frame, level in zip(frames, ("county", "tract"))
    ]


def collect_bronze_paths() -> dict[int, dict[str, Path]]:
    """Group the bronze CSVs by edition; hard-fail on a missing level."""
    editions: dict[int, dict[str, Path]] = {}
    for path in list_bronze_files(BRONZE_DIR, extensions=[".csv"]):
        year, level = parse_file_name(path)
        editions.setdefault(year, {})[level] = path
    incomplete = {
        y: sorted(p) for y, p in editions.items() if set(p) != {"county", "tract"}
    }
    if incomplete:
        raise ValueError(f"editions missing a county or tract file: {incomplete}")
    return dict(sorted(editions.items()))


def emit_contract(years: list[int]) -> None:
    """Emit the ODCS contract for the gold this run just wrote."""
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "The U.S. Census Bureau's Community Resilience Estimates (CRE) for "
            "Georgia: the estimated number and share of residents with zero, one "
            "or two, or three or more of ten components of social vulnerability "
            "- household and individual risk factors such as low income, "
            "disability, no health insurance, age 65 and over and no broadband - "
            "that make it harder to absorb and recover from a disaster or other "
            f"shock. By county for every edition {years[0]}-{years[-1]} and by "
            f"census tract for {FIRST_2020_TRACT_EDITION}-{years[-1]}. Model-based "
            "estimates (American Community Survey 1-year responses combined with "
            "population estimates in a small-area model) with 90 percent margins "
            "of error; the headline is the share with three or more components."
        ),
        title="Community Resilience Estimates (Census CRE)",
        summary=(
            "Estimated share of residents with 0, 1-2 or 3+ social-vulnerability "
            f"components, by county ({years[0]}-{years[-1]}) and tract "
            f"({FIRST_2020_TRACT_EDITION}-{years[-1]})."
        ),
        columns=COLUMNS,
        source=(
            f"U.S. Census Bureau, Community Resilience Estimates, editions "
            f"{years[0]}-{years[-1]} (county and tract files)"
        ),
        source_url=SOURCE_URL,
        update_frequency="annual",
        year_range=(years[0], years[-1]),
        limitations=LIMITATIONS,
        usage=USAGE,
        quality_checks=QUALITY_CHECKS,
        default_detail="counties",
        # No suppression in the source; a published 0 count is real.
        suppressed_to_null=False,
        zero_is_real=True,
        search_aliases={
            "en": [
                "disaster vulnerability",
                "social vulnerability",
                "disaster resilience",
                "disaster risk",
                "vulnerable residents",
                "at-risk residents",
                "risk factors",
                "recover from disasters",
                "CRE",
            ],
            "es": [
                "vulnerabilidad social",
                "vulnerabilidad ante desastres",
                "resiliencia comunitaria",
                "resiliencia ante desastres",
                "riesgo de desastres",
                "residentes vulnerables",
                "factores de riesgo",
                "recuperación ante desastres",
                "CRE",
            ],
        },
    )


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)
    dim_geoids = pl.read_parquet(TRACTS_DIM, columns=["tract_geoid"])["tract_geoid"]

    frames: list[pl.DataFrame] = []
    for year, paths in collect_bronze_paths().items():
        logger.info(f"Processing CRE edition {year}")
        frames.extend(process_edition(year, paths, dim_geoids, manifest))

    combined = pl.concat(harmonize_columns(frames, STANDARD_COLUMNS, TARGET_TYPES))

    assert_no_natural_key_collisions(
        combined, natural_keys=NATURAL_KEYS, metric_cols=METRIC_COLUMNS
    )
    # Tie-break is a no-op by construction (one county + one tract file per
    # edition, one row per GEO_ID); the explicit sort_col documents it.
    combined = deduplicate_by_levels(combined, DEDUP_KEYS, sort_col="num_population")
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=CENSUS_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    combined = _null_rates_over_zero_population(combined, manifest)

    note_moe_scale(
        {
            y: df
            for (y,), df in combined.filter(pl.col("detail_level") == "county")
            .partition_by("year", as_dict=True)
            .items()
        },
        manifest,
    )
    spike_result = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike_result.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike_result.details}")

    validate_output(combined, required_non_null=["year"])
    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    export_to_parquet(
        combined,
        GOLD_DIR,
        STANDARD_COLUMNS,
        detail_level_files=CENSUS_DETAIL_LEVEL_FILES,
    )
    manifest.write(GOLD_DIR)

    emit_contract(sorted(combined["year"].unique().to_list()))

    run_topic_validation(GOLD_DIR)
    logger.info("community_resilience transform complete")


if __name__ == "__main__":
    main()

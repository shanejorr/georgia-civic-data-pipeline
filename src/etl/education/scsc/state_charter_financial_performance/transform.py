"""Transform bronze state_charter_financial_performance into gold fact tables.

Source: the State Charter Schools Commission of Georgia (SCSC) Comprehensive
Performance Framework (CPF) financial results, published as the "Data
Download" of the Georgia Data Analytics Center's SCSC Accountability
Dashboard (zip member ``scsc_financial_data.csv``, extracted unchanged by
``src/etl/education/scsc/download.py``). The decision record is
``bronze-data-structure.md`` beside the bronze file; this docstring restates
the decisions that shape the code.

Each bronze row is the CPF points one state charter school earned on one
financial measure in one school year, scored by SCSC from the school's
independent audit and its own monitoring against fixed thresholds. The file
has the points only, not the underlying ratios (current ratio, days cash,
debt-to-income percentage), which are only in the per-school PDF reports.

**Measure family (§2a): one family.** ``points_earned`` is the key metric;
the derived indicator totals (``measure = 'all'``) are its subset hierarchy
(each measure's points are part of its indicator's total), and
``points_possible`` is the scale of the same scoring event (each measure's
maximum under the year's framework), context rather than another event.

Design decisions (re-verified against the bronze file while authoring):

- **One file, one column era, six school years.** The 6 columns are the same
  every year; the era signature only guards the shape. ``year`` is the
  ending year of ``school_year`` (``"2024-2025"`` -> 2025), via the
  sub_topic's shared ``_shared.add_year_and_record_file``.
- **Framework eras are row-level.** The financial measures and their maxima
  changed with the framework: 2020-2023 (2019-20 to 2022-23 frameworks), 2024
  (2023-24) and 2025 (2024-25). ``FRAMEWORK_POINTS`` holds each year's
  indicator -> measure -> maximum table from those documents (pages in the
  structure doc's Eras section); every indicator adds to 100, asserted when
  the table is built. Every bronze row must match an (indicator, measure)
  pair of its year's framework, every school-year must carry the full
  measure set, and no ``points_earned`` may exceed its maximum: each failure
  raises (it would mean the file or the framework changed), so a new school
  year cannot load until its framework is added.
- **Indicator.** ``fin_measure_category`` ``Near Term`` and
  ``Sustainability`` -> ``fiscal_viability`` (every year; through 2022-23 the
  frameworks rated Near-Term (70) and Sustainability (30) as one combined
  100-point score, carried here under the 2023-24 name for the same measure
  set); ``-`` -> ``fiscal_management_and_oversight`` (2023-24 on). The shared
  reader treats ``-`` as a suppression marker and reads it as NULL, so the
  transform restores it (``fill_null("-")``) before the strict map; the
  counts restored per year are a manifest note, and the framework check
  above proves every restored row is a 2024+ fiscal management measure.
- **Measure.** ``fin_measure_text`` with the curly apostrophe U+2019 replaced
  by ``'`` and whitespace stripped (one value ends in a space), mapped to
  snake_case by a strict map.
- **Points.** ``measure_value`` -> ``points_earned`` (Int64: CPF points are
  whole numbers and the validator accepts an integer ``score``). The cast is
  ``strict=False`` and then raises on any NULL or unparsed value: the file
  has no suppression, so a missing or fractional value means it changed.
- **Indicator totals are derived** (``measure = 'all'``): per school, year
  and indicator, the sum of its measures' ``points_earned`` and
  ``points_possible`` (always 100, asserted). 337 rows, recorded per year
  with ``record_derived``. Totals are within an indicator only; the two
  indicators are separate 100-point scores and are never added.
- **Detail level: district rows only.** Every row is a state charter school
  keyed by ``system_id``, the 7-digit 782/783 code of its single-school
  charter district (``_shared.add_district_keys`` raises on any other
  shape); ``school_code`` is always NULL.
- **Not in gold:** ``school_name`` (a dimension attribute; 75 spellings of
  51 schools) and ``fin_measure_category`` itself (folded into
  ``indicator``).
- **Dedup tie-break.** ``(system_id, school_year, fin_measure_text)`` is
  unique in bronze (0 duplicate keys), so dedup removes nothing and the
  transform raises if it does. The collision guard still runs;
  ``sort_col="points_earned"`` is the documented defensive choice (keeps the
  higher published points). Totals are derived after dedup.
- **No §4b masks.** Every value is a whole number between 0 and its
  framework maximum; nothing is impossible, so nothing is NULLed.
- **2024-25 New/Old Method.** SCSC's 2024-25 report scored fiscal viability
  under both the 2024-25 and the 2023-24 framework and used the higher; the
  bronze points are the 2024-25 ("New Method") points for all 48 schools, so
  for the 17 schools that scored higher under the Old Method the published
  score is exactly 5 points above the total here (debt to asset ratio, 20
  vs 15 points); for the other 31 the published score is the total here.
  The methods also differ on a 5-point building-related-debt item and on
  days cash (the New Method takes the audit firm's figure), which put two
  schools 15 points higher under the New Method. Published as given and
  stated in the contract (accepted by the project owner, 2026-10-27).
- **Zest and RISE 2023-24.** For Zest Preparatory Academy (7830645) and
  RISE Preparatory (7830647), SCSC's 2023-24 report prints "No Score
  Available" on their financial pages (its covers say neither school had
  submitted its FY2024 independent audit) while its summary table shows
  65/55 and 65/35;
  the data download gives 30/35 and 35/15. For RISE the report also says
  the school earned all its GAAP (2a) points, where the download gives 0.
  Published as given and stated in the contract (accepted by the project
  owner, 2026-10-27); the designation is Does Not Meet in every version.
  (Claude data review, 2026-10-27.)

Quality checks authored (§15b): ``school_code_always_null``; each
indicator total (``all``) equals the sum of its measures' points earned and
points possible (one-scan pivot, exactly one total per indicator);
``all`` rows have ``points_possible = 100``; ``points_earned <=
points_possible``; ``points_possible`` is one value per year and measure;
fiscal management and oversight only from 2024; ``enrollment_variance``
under fiscal viability through 2023 and fiscal management from 2024;
complete measure sets per school-year (7 fiscal viability measures through
2023; 6 and 6 from 2024).
"""

import logging
from pathlib import Path

import polars as pl

from src.etl.education.scsc import SOURCE_NAME, SOURCE_TAGS, SOURCE_URL
from src.etl.education.scsc._shared import (
    add_district_keys,
    add_year_and_record_file,
    map_categorical,
)
from src.utils.metadata import write_data_dictionary
from src.utils.readers import list_bronze_files, read_bronze_file
from src.utils.transformers import (
    TransformManifest,
    assert_no_natural_key_collisions,
    deduplicate_by_detail_level,
    detect_era_by_columns,
    export_to_parquet,
    harmonize_columns,
    null_aggregate_geography,
    validate_output,
)
from src.utils.validators import (
    EDUCATION_DOMAIN_CONFIG,
    check_null_rate_spikes,
    run_topic_validation,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


# =============================================================================
# Configuration
# =============================================================================

TOPIC = "state_charter_financial_performance"
BRONZE_DIR = Path("data/bronze/education/scsc/state_charter_financial_performance")
GOLD_DIR = Path("data/gold/education/state_charter_financial_performance")

# One column era. The signature is the full bronze header: a missing column
# would otherwise surface as a silent NULL in gold.
ERA = "era_1_measure_points"
ERA_SIGNATURES: dict[str, list[str]] = {
    ERA: [
        "school_name",
        "system_id",
        "school_year",
        "fin_measure_category",
        "fin_measure_text",
        "measure_value",
    ],
}

FISCAL_VIABILITY = "fiscal_viability"
FISCAL_MANAGEMENT = "fiscal_management_and_oversight"
# First gold year of the two-indicator framework (school year 2023-24).
FISCAL_MANAGEMENT_FIRST_YEAR = 2024
TOTAL_MEASURE = "all"
# Each indicator's measures add to 100 points under every framework.
INDICATOR_POINTS = 100

# SCSC writes `-` as the category of the 2023-24+ fiscal management and
# oversight measures; the shared reader reads `-` as a suppression NULL, so
# the transform restores the literal before mapping (see _restore_dash_category).
DASH_CATEGORY = "-"
INDICATOR_MAP: dict[str, str] = {
    "Near Term": FISCAL_VIABILITY,
    "Sustainability": FISCAL_VIABILITY,
    DASH_CATEGORY: FISCAL_MANAGEMENT,
}

# Measure text (curly apostrophe straightened, whitespace stripped) ->
# snake_case measure.
CURLY_APOSTROPHE = "’"
MEASURE_MAP: dict[str, str] = {
    "Current Ratio": "current_ratio",
    "Unrestricted Days Cash": "unrestricted_days_cash",
    "Annual Debt to Income (DTI)": "annual_debt_to_income",
    "Default": "default",
    "Efficiency Margin": "efficiency_margin",
    "Debt to Asset Ratio": "debt_to_asset_ratio",
    "Enrollment Variance": "enrollment_variance",
    "Adherence to GAAP Standards": "adherence_to_gaap_standards",
    "Adherence to Federal Financial Requirements": (
        "adherence_to_federal_financial_requirements"
    ),
    "Adherence to the Local Units of Administration Manual": (
        "adherence_to_the_local_units_of_administration_manual"
    ),
    "Adherence to the School's Own Financial Policies and Procedures": (
        "adherence_to_the_schools_own_financial_policies_and_procedures"
    ),
    "Timely Audit Submission": "timely_audit_submission",
}

# Points available per measure under the CPF framework that governed each
# school year (SCSC framework PDFs in ../_reference/: 2019-20 to 2022-23
# pp.7-8, 2023-24 pp.7-11, 2024-25 pp.6-10). Year = gold (ending) year.
_FISCAL_VIABILITY_2020_2023: dict[str, int] = {
    # Near-Term Measures (70) + Sustainability Measures (30), rated together.
    "current_ratio": 15,
    "unrestricted_days_cash": 15,
    "enrollment_variance": 15,
    "annual_debt_to_income": 15,
    "default": 10,
    "efficiency_margin": 15,
    "debt_to_asset_ratio": 15,
}
_FISCAL_VIABILITY_2024: dict[str, int] = {
    "current_ratio": 15,
    "unrestricted_days_cash": 20,
    "annual_debt_to_income": 20,
    "default": 10,
    "efficiency_margin": 15,
    "debt_to_asset_ratio": 20,
}
_FISCAL_VIABILITY_2025: dict[str, int] = {
    **_FISCAL_VIABILITY_2024,
    # 20 + 5 for acquiring "Building Related Debt".
    "annual_debt_to_income": 25,
    "debt_to_asset_ratio": 15,
}
_FISCAL_MANAGEMENT_2024_2025: dict[str, int] = {
    "adherence_to_gaap_standards": 20,
    "adherence_to_federal_financial_requirements": 15,
    "adherence_to_the_local_units_of_administration_manual": 15,
    "adherence_to_the_schools_own_financial_policies_and_procedures": 20,
    "enrollment_variance": 10,
    "timely_audit_submission": 20,
}
FRAMEWORK_POINTS: dict[int, dict[str, dict[str, int]]] = {
    **{
        year: {FISCAL_VIABILITY: _FISCAL_VIABILITY_2020_2023}
        for year in (2020, 2021, 2022, 2023)
    },
    2024: {
        FISCAL_VIABILITY: _FISCAL_VIABILITY_2024,
        FISCAL_MANAGEMENT: _FISCAL_MANAGEMENT_2024_2025,
    },
    2025: {
        FISCAL_VIABILITY: _FISCAL_VIABILITY_2025,
        FISCAL_MANAGEMENT: _FISCAL_MANAGEMENT_2024_2025,
    },
}

DERIVED_TOTAL_REASON = (
    "indicator_total: measure 'all' = sum of the indicator's measure points "
    "(points_earned and points_possible), one per school, year and indicator"
)

# Gold column order. `detail_level` drives the export splitter and is
# dropped by export_to_parquet().
STANDARD_COLUMNS: list[str] = [
    "year",
    "district_code",
    "school_code",
    "detail_level",
    "indicator",
    "measure",
    "points_earned",
    "points_possible",
]

TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "district_code": pl.Utf8,
    "school_code": pl.Utf8,
    "detail_level": pl.Utf8,
    "indicator": pl.Utf8,
    "measure": pl.Utf8,
    "points_earned": pl.Int64,
    "points_possible": pl.Int64,
}

METRIC_COLUMNS: list[str] = ["points_earned", "points_possible"]

NATURAL_KEYS: list[str] = [
    "year",
    "district_code",
    "school_code",
    "detail_level",
    "indicator",
    "measure",
]
SORT_KEYS: list[str] = ["year", "district_code", "indicator", "measure"]


# =============================================================================
# Helpers
# =============================================================================


def _framework_frame() -> pl.DataFrame:
    """Flatten ``FRAMEWORK_POINTS`` to (year, indicator, measure, points_possible).

    Raises if any indicator's measures do not add to 100: every CPF framework
    scores each financial indicator out of 100, so a different sum is a typo.
    """
    rows: list[dict] = []
    for year, indicators in FRAMEWORK_POINTS.items():
        for indicator, measures in indicators.items():
            total = sum(measures.values())
            if total != INDICATOR_POINTS:
                raise ValueError(
                    f"FRAMEWORK_POINTS[{year}][{indicator!r}] adds to {total}, "
                    f"not {INDICATOR_POINTS}"
                )
            rows.extend(
                {
                    "year": year,
                    "indicator": indicator,
                    "measure": measure,
                    "points_possible": points,
                }
                for measure, points in measures.items()
            )
    return pl.DataFrame(
        rows,
        schema={
            "year": pl.Int32,
            "indicator": pl.Utf8,
            "measure": pl.Utf8,
            "points_possible": pl.Int64,
        },
    )


def _restore_dash_category(
    df: pl.DataFrame, manifest: TransformManifest
) -> pl.DataFrame:
    """Turn the reader's NULL ``fin_measure_category`` back into SCSC's ``-``.

    ``read_bronze_file`` treats ``-`` as a suppression marker (shared
    SUPPRESSION_VALUES), but here it is SCSC's category for the fiscal
    management and oversight measures. The bronze file has no empty cells
    (structure doc), so every NULL is a ``-``; the framework check in
    ``_add_points_possible`` then proves each restored row is a 2024+
    fiscal management measure. Restored counts per year go to the manifest.
    """
    restored = (
        df.filter(pl.col("fin_measure_category").is_null())
        .group_by("year")
        .len()
        .sort("year")
    )
    by_year = {str(r["year"]): r["len"] for r in restored.iter_rows(named=True)}
    manifest.add_note(
        "dash_category_restored",
        {
            "meaning": (
                "fin_measure_category cells read as NULL (the shared reader's "
                "'-' suppression marker) and restored to SCSC's '-' category "
                "before mapping to fiscal_management_and_oversight"
            ),
            "by_year": by_year,
        },
    )
    logger.info("Restored '-' fin_measure_category on rows per year: %s", by_year)
    return df.with_columns(pl.col("fin_measure_category").fill_null(DASH_CATEGORY))


def _cast_points(df: pl.DataFrame) -> pl.DataFrame:
    """Cast ``measure_value`` to Int64 ``points_earned``, failing on residue.

    The file publishes a whole number on every row (no suppression), so a
    NULL (an empty or marker cell) or a value the integer cast cannot parse
    (e.g. ``12.5``) means the file changed: both raise rather than reach
    gold as a silent NULL.
    """
    raw = pl.col("measure_value").str.strip_chars()
    df = df.with_columns(raw.cast(pl.Int64, strict=False).alias("points_earned"))
    bad = df.filter(pl.col("points_earned").is_null())
    if bad.height:
        raise ValueError(
            f"measure_value: {bad.height} NULL or non-integer value(s): "
            f"{bad['measure_value'].unique().to_list()[:10]}"
        )
    return df


def _add_points_possible(df: pl.DataFrame) -> pl.DataFrame:
    """Attach each row's framework maximum and check the row against it.

    Raises when a year has no framework table, when a row's (indicator,
    measure) pair is not in its year's framework (an unmapped label, a ``-``
    category before 2024, enrollment variance under the wrong indicator),
    when a school-year lacks part of the measure set, or when points earned
    exceed the maximum.
    """
    unknown_years = sorted(set(df["year"].unique().to_list()) - set(FRAMEWORK_POINTS))
    if unknown_years:
        raise ValueError(
            f"No CPF framework table for gold year(s) {unknown_years}: add the "
            "governing framework's measure maxima to FRAMEWORK_POINTS"
        )
    framework = _framework_frame()
    df = df.join(
        framework, on=["year", "indicator", "measure"], how="left", validate="m:1"
    )
    off_framework = df.filter(pl.col("points_possible").is_null())
    if off_framework.height:
        sample = off_framework.select(
            "year", "fin_measure_category", "fin_measure_text", "indicator", "measure"
        ).unique()
        raise ValueError(
            f"{off_framework.height} row(s) whose (indicator, measure) is not in "
            f"their year's CPF framework: {sample.head(10).to_dicts()}"
        )

    expected = framework.group_by("year").len().rename({"len": "expected"})
    incomplete = (
        df.group_by("year", "district_code")
        .len()
        .join(expected, on="year")
        .filter(pl.col("len") != pl.col("expected"))
    )
    if incomplete.height:
        raise ValueError(
            f"{incomplete.height} school-year(s) without exactly their "
            f"framework's measure set: {incomplete.head(10).to_dicts()}"
        )

    over = df.filter(pl.col("points_earned") > pl.col("points_possible"))
    if over.height:
        sample = over.select(
            "year", "district_code", "measure", "points_earned", "points_possible"
        )
        raise ValueError(
            f"{over.height} row(s) with points_earned above the framework "
            f"maximum: {sample.head(10).to_dicts()}"
        )
    return df


def _add_indicator_totals(
    df: pl.DataFrame, manifest: TransformManifest
) -> pl.DataFrame:
    """Append one ``measure = 'all'`` row per school, year and indicator.

    The total is the sum of the indicator's measure points (SCSC rates this
    total against its 80/70 cutoffs), and its ``points_possible`` is the sum
    of the measures' maxima, which must be 100. Totals never cross
    indicators. Recorded per year with ``record_derived``.
    """
    group_keys = ["year", "district_code", "school_code", "detail_level", "indicator"]
    totals = (
        df.group_by(group_keys)
        .agg(pl.col("points_earned").sum(), pl.col("points_possible").sum())
        .with_columns(pl.lit(TOTAL_MEASURE).alias("measure"))
        .select(STANDARD_COLUMNS)
    )
    not_hundred = totals.filter(pl.col("points_possible") != INDICATOR_POINTS)
    if not_hundred.height:
        raise ValueError(
            f"{not_hundred.height} indicator total(s) whose points_possible is "
            f"not {INDICATOR_POINTS}: {not_hundred.head(10).to_dicts()}"
        )
    per_year = totals.group_by("year").len().sort("year")
    for row in per_year.iter_rows(named=True):
        manifest.record_derived(row["year"], row["len"], DERIVED_TOTAL_REASON)
    return pl.concat([df, totals]).sort(SORT_KEYS)


# =============================================================================
# File transform
# =============================================================================


def transform_file(path: Path, manifest: TransformManifest) -> pl.DataFrame:
    """Read the multi-year bronze CSV and shape it into gold measure rows."""
    # All-string read (infer_schema_length=0): system_id would otherwise be
    # inferred Int64, and the points are cast explicitly below.
    df, loss = read_bronze_file(path, infer_schema_length=0, return_loss=True)
    era = detect_era_by_columns(df, ERA_SIGNATURES)
    if era is None:
        missing = sorted(set(ERA_SIGNATURES[ERA]) - set(df.columns))
        raise ValueError(
            f"{path.name}: bronze columns do not match {ERA}; missing {missing}, "
            f"present {df.columns}"
        )

    # Key columns must be populated on every row before anything is keyed on
    # them. fin_measure_category is excluded: its `-` is read as NULL and
    # restored below.
    key_cols = ["system_id", "school_year", "fin_measure_text", "measure_value"]
    null_keys = df.select(pl.col(c).is_null().sum() for c in key_cols).row(
        0, named=True
    )
    if any(null_keys.values()):
        raise ValueError(f"{path.name}: NULL key values in bronze: {null_keys}")

    # The file spans six years: `year` from school_year, then one read-loss
    # event (attributed to its latest data year) and one file/bronze record
    # per year so the manifest's row accounting is per year.
    df = add_year_and_record_file(df, path, era, loss, manifest)
    df = add_district_keys(df)

    # Indicator from the category (after restoring SCSC's `-`); measure from
    # the text with the curly apostrophe straightened (strip is in the map).
    df = _restore_dash_category(df, manifest)
    df = map_categorical(
        df, "fin_measure_category", "indicator", INDICATOR_MAP, manifest
    )
    df = df.with_columns(
        pl.col("fin_measure_text")
        .str.replace_all(CURLY_APOSTROPHE, "'", literal=True)
        .alias("_measure_text")
    )
    df = map_categorical(df, "_measure_text", "measure", MEASURE_MAP, manifest)

    # Points as published, then each row's framework maximum and the checks
    # that tie the row to its year's framework.
    df = _add_points_possible(_cast_points(df))
    logger.info(
        "Processed %s (%s): %d bronze rows -> %d measure rows",
        path.name,
        era,
        loss["parsed_rows"],
        df.height,
    )
    return df.select(STANDARD_COLUMNS)


# =============================================================================
# Main pipeline
# =============================================================================


def main() -> None:
    """Run the full bronze-to-gold pipeline for state_charter_financial_performance."""
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    # 1. Read + transform the bronze CSV (one multi-year file).
    paths = list_bronze_files(BRONZE_DIR, extensions=[".csv"])
    if len(paths) != 1:
        raise ValueError(f"Expected exactly one bronze CSV in {BRONZE_DIR}: {paths}")
    frames = [transform_file(paths[0], manifest)]

    # 2. Harmonize dtypes (single era; keeps the shared pipeline shape).
    frames = harmonize_columns(frames, STANDARD_COLUMNS, TARGET_TYPES)
    combined = pl.concat(frames)

    # 3. Collision guard, then dedup. Bronze keys are unique (0 duplicates),
    # so dedup removes nothing; the tie-break would keep the higher published
    # points. Totals are derived after dedup, from the deduplicated rows.
    assert_no_natural_key_collisions(
        combined, natural_keys=NATURAL_KEYS, metric_cols=METRIC_COLUMNS
    )
    before = combined.height
    combined = deduplicate_by_detail_level(
        combined,
        school_keys=["year", "district_code", "school_code", "indicator", "measure"],
        district_keys=["year", "district_code", "indicator", "measure"],
        state_keys=["year", "indicator", "measure"],
        sort_col="points_earned",
    )
    if combined.height != before:
        raise ValueError(
            f"Dedup removed {before - combined.height} row(s); bronze keys were "
            "verified unique, so this means a recode collapsed distinct rows"
        )
    combined = _add_indicator_totals(combined, manifest)

    # 4. Geography nulling (district rows: school_code NULL; a no-op beyond
    # what transform_file set). No §4b masks: every value is within 0 and its
    # framework maximum (checked in _add_points_possible).
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=EDUCATION_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    spikes = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spikes.status == "warning":
        logger.warning("NULL-rate spikes: %s", spikes.details)
    validate_output(
        combined,
        required_non_null=[
            "year",
            "detail_level",
            "district_code",
            "indicator",
            "measure",
            "points_earned",
            "points_possible",
        ],
    )

    # 5. Manifest stats on the FINAL DataFrame, then export.
    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    export_to_parquet(combined, GOLD_DIR, STANDARD_COLUMNS)
    manifest.write(GOLD_DIR)

    # 6. Contract from the in-code column declaration.
    _emit_contract(
        year_range=(int(combined["year"].min()), int(combined["year"].max()))
    )

    summary = manifest.tracker.summary()
    logger.info(
        "Done. Bronze rows: %s; gold rows: %s; years: %s",
        f"{summary['total_bronze']:,}",
        f"{summary['total_gold']:,}",
        summary["years_processed"],
    )

    # 7. ALWAYS LAST: validate the gold just written against the contract
    # just emitted. Raises GoldValidationError -> non-zero exit.
    run_topic_validation(GOLD_DIR)


# =============================================================================
# Contract
# =============================================================================

_NOT_ADDITIVE_REASON = (
    "Fiscal viability and fiscal management and oversight are separate "
    "100-point scores, each rated against the 80/70 cutoffs; SCSC never adds "
    "them."
)

_SERIES_BREAKS: list[dict] = [
    {
        "year": 2024,
        "metrics": ["points_earned"],
        "reason": (
            "The 2023-24 CPF split the financial section into two 100-point "
            "indicators, moved Enrollment Variance to the new fiscal "
            "management and oversight indicator and re-weighted the fiscal "
            "viability measures (days cash, debt to income and debt to asset "
            "ratio rose from 15 to 20 points, with stricter days-cash "
            "thresholds), so fiscal viability scores from 2024 on are not "
            "comparable with earlier years."
        ),
    },
    {
        "year": 2025,
        "metrics": ["points_earned"],
        "reason": (
            "The 2024-25 CPF re-weighted fiscal viability again (debt to "
            "income 25 points including 5 for building-related debt, debt to "
            "asset ratio 15), took days cash from the audit firm's "
            "calculation, and scored the 2023-24 method too, rating each "
            "school on whichever was higher; these points follow the 2024-25 "
            "method."
        ),
    },
]


def _total_reconciliation_check(metric: str) -> dict:
    """§15b: each indicator total equals the sum of its measures' ``metric``.

    One scan with conditional aggregation, no self-join (§15b). Also asserts
    exactly one ``all`` row per school, year and indicator.
    """
    return {
        "name": f"indicator_total_{metric}_equals_sum_of_measures",
        "description": (
            f"Per school, year and indicator there is exactly one measure 'all' "
            f"row, and its {metric} equals the sum of the indicator's other "
            "measure rows (the total is derived, never published separately)."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, district_code, indicator, "
            f"COUNT(CASE WHEN measure = 'all' THEN 1 END) AS n_total, "
            f"MAX(CASE WHEN measure = 'all' THEN {metric} END) AS total, "
            f"SUM(CASE WHEN measure <> 'all' THEN {metric} END) AS parts "
            "FROM {object} GROUP BY year, district_code, indicator) "
            "WHERE n_total <> 1 OR total IS DISTINCT FROM parts"
        ),
        "mustBe": 0,
    }


def _quality_checks() -> list[dict]:
    """The topic's cross-column invariants (§15b), from the structure doc."""
    fv, fmo = FISCAL_VIABILITY, FISCAL_MANAGEMENT
    first = FISCAL_MANAGEMENT_FIRST_YEAR
    fv_before = len(FRAMEWORK_POINTS[first - 1][fv])
    fv_after = len(FRAMEWORK_POINTS[first][fv])
    fmo_after = len(FRAMEWORK_POINTS[first][fmo])
    return [
        {
            "name": "school_code_always_null",
            "description": (
                "Structural fact: rows are keyed by the charter's single-school "
                "district code, so school_code (kept for the shared education "
                "key shape) is NULL on every row."
            ),
            "dimension": "consistency",
            "query": "SELECT COUNT(*) FROM {object} WHERE school_code IS NOT NULL",
            "mustBe": 0,
        },
        _total_reconciliation_check("points_earned"),
        _total_reconciliation_check("points_possible"),
        {
            "name": "indicator_total_points_possible_is_100",
            "description": (
                "Every indicator total (measure 'all') is out of 100 points: "
                "each CPF financial indicator's measures add to 100."
            ),
            "dimension": "accuracy",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE measure = 'all' AND "
                f"points_possible IS DISTINCT FROM {INDICATOR_POINTS}"
            ),
            "mustBe": 0,
        },
        {
            "name": "points_earned_at_most_points_possible",
            "description": (
                "No row earns more points than the framework makes available."
            ),
            "dimension": "accuracy",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE points_earned > points_possible"
            ),
            "mustBe": 0,
        },
        {
            "name": "points_possible_one_value_per_year_and_measure",
            "description": (
                "points_possible is the framework maximum, so it is the same "
                "for every school in a year, indicator and measure."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, indicator, measure FROM "
                "{object} GROUP BY year, indicator, measure "
                "HAVING COUNT(DISTINCT points_possible) <> 1)"
            ),
            "mustBe": 0,
        },
        {
            "name": f"{fmo}_only_from_{first}",
            "description": (
                "The fiscal management and oversight indicator begins with the "
                f"2023-24 framework (gold {first})."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE indicator = '{fmo}' "
                f"AND year < {first}"
            ),
            "mustBe": 0,
        },
        {
            "name": "enrollment_variance_indicator_by_era",
            "description": (
                f"Enrollment variance is a {fv} measure through "
                f"{first - 1} and a {fmo} measure from {first}."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE measure = "
                "'enrollment_variance' AND indicator <> CASE WHEN year < "
                f"{first} THEN '{fv}' ELSE '{fmo}' END"
            ),
            "mustBe": 0,
        },
        {
            "name": "complete_measure_sets_per_school_year",
            "description": (
                f"Every school-year carries its framework's full measure set "
                f"besides the totals: {fv_before} {fv} measures through "
                f"{first - 1}; {fv_after} {fv} and {fmo_after} {fmo} measures "
                f"from {first}."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, district_code, "
                f"COUNT(CASE WHEN indicator = '{fv}' AND measure <> 'all' "
                "THEN 1 END) AS fv, "
                f"COUNT(CASE WHEN indicator = '{fmo}' AND measure <> 'all' "
                "THEN 1 END) AS fmo "
                "FROM {object} GROUP BY year, district_code) "
                f"WHERE fv <> CASE WHEN year < {first} THEN {fv_before} "
                f"ELSE {fv_after} END "
                f"OR fmo <> CASE WHEN year < {first} THEN 0 ELSE {fmo_after} END"
            ),
            "mustBe": 0,
        },
    ]


def _emit_contract(year_range: tuple[int, int]) -> None:
    """Emit the ODCS contract via ``write_data_dictionary``.

    Column declaration order MUST match STANDARD_COLUMNS minus
    ``detail_level``: contract properties (and the validator's schema check)
    follow it.
    """
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        title="State Charter Financial Performance",
        summary=(
            "Financial accountability points each Georgia state charter school "
            "earned, by indicator and measure, 2020-2025 (SCSC)."
        ),
        description=(
            "State Charter Schools Commission of Georgia (SCSC) financial "
            "performance results for each state charter school, from the "
            "financial section of SCSC's Comprehensive Performance Framework "
            "(CPF). Each row gives the CPF points a school earned on one "
            "financial measure in one school year (points_earned), beside the "
            "most the measure could earn under that year's framework "
            "(points_possible); measure 'all' is the indicator's total, "
            "derived here as the sum of its measures' points. SCSC scores "
            "each measure from the school's independent audit and its own "
            "monitoring against fixed thresholds (a current ratio above 1.0 "
            "earns all 15 points, 0.9-1.0 earns 10, otherwise 0). The data "
            "has the points only, not the underlying ratios or values (the "
            "current ratio itself, days of cash, the debt-to-income "
            "percentage), which appear only in SCSC's per-school CPF reports. "
            "School years 2019-20 to 2024-25 (gold years 2020-2025). Through "
            "2022-23 the financial section was one 100-point score over seven "
            "measures (the frameworks' Near-Term Measures, 70 points, and "
            "Sustainability Measures, 30 points, rated together), carried "
            "here as indicator fiscal_viability and rated 80-100 Meets, 70-79 "
            "Approaches, 0-69 Does Not Meet. From 2023-24 there are two "
            "separate 100-point indicators: fiscal_viability (six audit-ratio "
            "measures) and fiscal_management_and_oversight (six compliance "
            "measures, including enrollment variance, moved from the "
            "near-term measures). Each is rated against the same cutoffs; a "
            "school Meets financial standards with 80 or more points on both, "
            "Does Not Meet with under 70 on both, and Approaches otherwise. "
            "The two indicators are never added together. The measures and "
            "their points changed in 2023-24 and again in 2024-25, so fiscal "
            "viability scores compare only within 2020-2023, and 2024 and "
            "2025 each stand alone. 2024-25 (gold 2025): SCSC scored fiscal "
            "viability under both the 2024-25 framework (the New Method) and "
            "the 2023-24 framework (the Old Method) and gave each school the "
            "higher score. These rows carry the New Method points for every "
            "school; for the 17 of 48 schools whose Old Method score was "
            "higher, SCSC's published fiscal viability score is exactly 5 "
            "points above the total here (for example Georgia Cyber Academy, "
            "7820120: 95 here, 100 published), because the Old Method gives "
            "20 points rather than 15 for a debt to asset ratio under 95%. "
            "For the other 31 schools SCSC's published score is the total "
            "here. The New Method also adds 5 debt to income points for "
            "building-related debt and takes days cash from the audit "
            "firm's calculation, which can change a school's days-cash "
            "band: 6 schools score 5 points and 2 score 15 points higher "
            "under the New Method. The Old Method's measure points are not "
            "in SCSC's data download; applying the rating rule to these "
            "totals still gives SCSC's published financial designation for "
            "all 48 schools. 2023-24 (gold 2024): for Zest Preparatory "
            "Academy (7830645) and RISE Preparatory Charter School (7830647) "
            "SCSC published three different results. These rows give 30/35 "
            "and 35/15 (fiscal viability / fiscal management and "
            "oversight), as SCSC's data download has them. SCSC's 2023-24 "
            "report says no financial scores are available because each "
            "school had not submitted its independent audit for fiscal "
            "year 2024, leaves the points blank on each school's financial "
            "pages and prints 'No Score Available', yet its summary table "
            "shows 65/55 and 65/35. For RISE the "
            "report also says the school received all 20 adherence to GAAP "
            "standards points, where the download gives 0; with them its "
            "fiscal management and oversight total would be 35, the summary "
            "table's figure. Every version rates both schools Does Not "
            "Meet. 2020-21 (gold 2021): SCSC granted every "
            "school the full 15 enrollment variance points because of COVID "
            "enrollment swings. 2019-20 (gold 2020): SCSC still calculated "
            "financial scores, but they counted toward charter renewal only "
            "if they improved a school's renewal status. Each state charter "
            "school is its own single-school charter district, so rows are "
            "keyed by that district's 7-digit district_code with school_code "
            "NULL."
        ),
        columns=[
            {
                "name": "year",
                "type": "int32",
                "nullable": False,
                "example": 2025,
                "description": (
                    "Ending calendar year of the school year (2025 = "
                    "2024-25), from the bronze school_year. Years 2020-2025. "
                    "In 2020 (2019-20) SCSC calculated financial scores but "
                    "counted them toward charter renewal only if they "
                    "improved a school's renewal status."
                ),
            },
            {
                "name": "district_code",
                "type": "string",
                "nullable": False,
                "example": "7830623",
                "description": (
                    "7-digit GOSA code of the state charter school's "
                    "single-school charter district (FK to the districts "
                    "dimension): 782xxxx for a state charter school, "
                    "783xxxx for a commission charter school. Each district "
                    "has exactly one school, so the code identifies the "
                    "school."
                ),
            },
            {
                "name": "school_code",
                "type": "string",
                "description": (
                    "Always NULL: rows are keyed by the charter's single-school "
                    "district code, and the column is kept for the shared "
                    "education key shape (year, district_code, school_code)."
                ),
            },
            {
                "name": "indicator",
                "type": "string",
                "nullable": False,
                "example": FISCAL_VIABILITY,
                "short_description": (
                    "CPF financial indicator: fiscal viability (every year) or "
                    "fiscal management and oversight (2024 on). Separate "
                    "100-point scores, never added together."
                ),
                "description": (
                    "CPF financial indicator. fiscal_viability: the "
                    "audit-ratio measures (current ratio, unrestricted days "
                    "cash, annual debt to income, default, efficiency margin, "
                    "debt to asset ratio). From 2024 (school year 2023-24) it "
                    "is the framework's Indicator 1: Fiscal Viability. Through "
                    "2023 the frameworks split the same measures, plus "
                    "enrollment variance, into Indicator 1: Near-Term Measures "
                    "(70 points) and Indicator 2: Sustainability Measures (30 "
                    "points) and rated their combined 100 points as the "
                    "financial score; that combined score is carried here "
                    "under the 2023-24 name. fiscal_management_and_oversight "
                    "(2024 on): the framework's Indicator 2: Fiscal Management "
                    "& Oversight (adherence to GAAP, to federal financial "
                    "requirements, to the Local Units of Administration "
                    "manual and to the school's own financial policies, "
                    "enrollment variance, timely audit submission). Before "
                    "2024 those compliance measures, other than enrollment "
                    "variance, were scored in the CPF operations section, "
                    "which this dataset does not include. Each indicator is "
                    "out of 100 points and rated on its own (80-100 Meets, "
                    "70-79 Approaches, 0-69 Does Not Meet); adding the two "
                    "gives no SCSC figure."
                ),
            },
            {
                "name": "measure",
                "type": "string",
                "nullable": False,
                "example": "current_ratio",
                "short_description": (
                    "Financial measure scored, or all: the indicator's total "
                    "points out of 100."
                ),
                "description": (
                    "CPF financial measure, with its points available "
                    "(points_possible gives each row's). all: the indicator's "
                    "total, the sum of its measures' points (derived here; "
                    "SCSC rates this total), so adding a school's measure "
                    "rows to its all row counts the indicator twice. Fiscal "
                    "viability measures: current_ratio (current assets / "
                    "current liabilities; 15 every year), "
                    "unrestricted_days_cash (15 through 2023, 20 from 2024), "
                    "annual_debt_to_income (15 through 2023, 20 in 2024, 25 "
                    "in 2025 including 5 for acquiring building-related "
                    "debt), default (10), efficiency_margin (15) and "
                    "debt_to_asset_ratio (15 through 2023, 20 in 2024, 15 in "
                    "2025). enrollment_variance is a fiscal viability measure "
                    "worth 15 through 2023 and a fiscal management and "
                    "oversight measure worth 10 from 2024. Fiscal management "
                    "and oversight measures from 2024: "
                    "adherence_to_gaap_standards (20), "
                    "adherence_to_federal_financial_requirements (15), "
                    "adherence_to_the_local_units_of_administration_manual "
                    "(15), "
                    "adherence_to_the_schools_own_financial_policies_and_procedures "
                    "(20), enrollment_variance (10) and "
                    "timely_audit_submission (20)."
                ),
            },
            {
                "name": "points_earned",
                "type": "int64",
                "nullable": False,
                "unit": "score",
                "value_min": 0,
                "value_max": INDICATOR_POINTS,
                "key_metric": True,
                "example": 15,
                "short_description": (
                    "CPF points the school earned on the measure; on measure "
                    "all, the indicator's total out of 100."
                ),
                "description": (
                    "CPF points the school earned, as SCSC published them "
                    "(whole numbers). On a measure row: the points awarded "
                    "for that measure under the year's framework, from 0 up "
                    "to points_possible. On a measure 'all' row: the "
                    "indicator's total, the sum of its measure rows, out of "
                    "100, which SCSC rates 80-100 Meets, 70-79 Approaches, "
                    "0-69 Does Not Meet. Points only: the underlying ratios "
                    "and values are in SCSC's per-school CPF reports, not "
                    "here. 2021 (school year 2020-21): SCSC granted every "
                    "school the full 15 enrollment variance points because of "
                    "COVID enrollment swings. 2025 (2024-25): fiscal "
                    "viability points follow the 2024-25 method; SCSC's "
                    "published fiscal viability score is exactly 5 points "
                    "higher for the 17 of 48 schools that scored better "
                    "under the 2023-24 method (for the other 31 the published "
                    "score is the total here). 2024: Zest Preparatory "
                    "Academy (7830645) and RISE Preparatory Charter School "
                    "(7830647) differ from SCSC's 2023-24 report, which "
                    "prints no financial score on their own pages and other "
                    "totals in its summary table (see the table "
                    "description). The framework changed the measures and "
                    "points in 2024 and 2025, so fiscal viability points "
                    "compare only within 2020-2023."
                ),
            },
            {
                "name": "points_possible",
                "type": "int64",
                "nullable": False,
                "unit": "score",
                "value_min": 0,
                "value_max": INDICATOR_POINTS,
                "example": 15,
                "short_description": (
                    "Most points the measure could earn under that year's "
                    "framework; 100 on an indicator total (all)."
                ),
                "description": (
                    "Maximum points available for the measure under the CPF "
                    "framework that governed the year, taken from SCSC's "
                    "framework documents (not the data download) by year and "
                    "measure: 2020-2023 from the 2019-20 to 2022-23 "
                    "frameworks, 2024 from the 2023-24 framework, 2025 from "
                    "the 2024-25 framework. Each indicator's measures add to "
                    "100, so the all rows carry 100. points_earned / "
                    "points_possible is the share of the measure's points "
                    "the school earned."
                ),
            },
        ],
        source=SOURCE_NAME,
        source_url=SOURCE_URL,
        tags=SOURCE_TAGS,
        update_frequency="annual",
        year_range=year_range,
        partitioned_by=["year"],
        suppressed_to_null=False,
        limitations_extra=(
            "Points never add across the two indicators: fiscal viability and "
            "fiscal management and oversight are separate 100-point scores. "
            "Adding a school's measure rows to its all row counts the "
            "indicator twice. The framework changed the measures and their "
            "points in 2024 and 2025, so a fiscal viability trend is only "
            "meaningful within 2020-2023. 2025 fiscal viability points follow "
            "the 2024-25 method; SCSC's published score, the higher of two "
            "methods, is exactly 5 points higher for 17 of 48 schools. In "
            "2024 two schools (7830645, 7830647) differ from SCSC's report, "
            "which prints no financial score on their own pages and other "
            "totals in its summary table. The data "
            "has points only, not the financial ratios they score. Before "
            "2024 the compliance measures of fiscal management and oversight "
            "were scored in the CPF operations section and are not included."
        ),
        non_additive=[
            {
                "column": "indicator",
                "reason": _NOT_ADDITIVE_REASON,
                "metrics": METRIC_COLUMNS,
            }
        ],
        series_breaks=_SERIES_BREAKS,
        quality_checks=_quality_checks(),
        search_aliases={
            "en": [
                "charter finances",
                "fiscal health",
                "financial viability",
                "audit results",
                "current ratio",
                "debt-to-asset ratio",
                "financial management",
                "financial compliance",
                "SCSC financial",
            ],
            "es": [
                "finanzas de chárter",
                "salud financiera",
                "viabilidad financiera",
                "resultados de auditoría",
                "razón corriente",
                "gestión financiera",
                "cumplimiento financiero",
                "presupuesto de chárter",
            ],
        },
    )


if __name__ == "__main__":
    main()

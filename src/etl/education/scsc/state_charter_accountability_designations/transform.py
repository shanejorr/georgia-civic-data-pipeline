"""Transform bronze state_charter_accountability_designations into gold fact tables.

Source: the State Charter Schools Commission of Georgia (SCSC) Comprehensive
Performance Framework (CPF) summary results, published as the "Data Download"
of the Georgia Data Analytics Center's SCSC Accountability Dashboard (zip
member ``scsc_school_summary_data.csv``, extracted unchanged by
``src/etl/education/scsc/download.py``). The decision record is
``bronze-data-structure.md`` beside the bronze file; this docstring restates
the decisions that shape the code.

Each bronze row is one state charter school in one school year, with SCSC's
three CPF designations side by side: academic (did the school outperform the
schools its students would otherwise attend?), financial and operations.
These designations are the basis of SCSC's published headlines (2024-25: 28
of 48 schools exceeded or met the academic standard, 22 met the financial
standard, 42 met the operations standard).

**Measure family (§2a): one family, metric-free.** The table has no numeric
measure: ``designation`` is a grain categorical, so each row is one school,
year, area and designation, and counting rows by ``area`` and
``designation`` answers "how many schools met the standard". By the project
owner's decision there are **no metric columns and no key metric**, and no
numeric column is invented (``topic-status.yaml`` sets ``explorer: false``,
since the Data Explorer charts a key metric).

Design decisions (re-verified against the bronze file while authoring):

- **One file, one column era, six school years.** The 13 columns are the
  same every year; the era signature only guards the shape. ``year`` is the
  ending year of ``school_year`` (``"2024-2025"`` -> 2025), via the
  sub_topic's shared ``_shared.add_year_and_record_file``.
- **Wide -> long.** The three designation columns are unpivoted into
  ``area`` (``academic_designation`` -> ``academic``,
  ``financial_designation`` -> ``financial``, ``ops_designation`` ->
  ``operations``), so each bronze row becomes three gold rows (240 -> 720;
  expansion 3x, recorded as a manifest note) and every school-year has
  exactly one row per area.
- **Designation recode.** Exceeds / Meets / Approaches / Does Not Meet /
  Varied -> ``exceeds`` / ``meets`` / ``approaches`` / ``does_not_meet`` /
  ``varied`` by a strict map. Empty and ``NA`` academic cells ->
  ``not_rated``, so a count of schools keeps its denominator. The shared
  reader reads both an empty cell and ``NA`` as NULL (``NA`` is one of its
  suppression markers), so they cannot be told apart after the read; the
  map records them under one visible label, ``(empty or NA)``, and the
  per-year counts go to a manifest note (structure doc: 32 empty, 30 in
  2019-20 and one each in 2022-23 and 2023-24, plus 1 ``NA`` in 2024-25).
  A NULL financial or operations cell raises: those columns have no empty
  cells, so one would mean the file changed.
- **Area-bound vocabulary.** ``exceeds``, ``varied`` and ``not_rated``
  occur only for ``academic``, and ``exceeds`` / ``varied`` only from 2024
  (the 2023-24 framework introduced them); ``_check_area_vocabulary``
  raises on any breach before export, and the contract repeats the checks.
- **The 33 not_rated academic rows.** 2019-20, all 30 schools (Georgia
  Milestones were not given, COVID); DeKalb Brilliance Academy (7830637)
  2022-23 and Sankofa Montessori (7830646) 2023-24 (SCSC's reports give
  Academic Performance "Not Available"); Excelsior Village Academies
  (7830648) 2024-25, where the download says ``NA`` but SCSC's CPF report
  says "Does Not Meet Standards" while every grade-band designation reads
  NA. Gold follows the download; the contract states the conflict.
- **Detail level: district rows only.** Every row is a state charter school
  keyed by ``system_id``, the 7-digit 782/783 code of its single-school
  charter district (``_shared.add_district_keys`` raises on any other
  shape); ``school_code`` is always NULL.
- **Not in gold:** ``school_name`` (a dimension attribute) and the seven
  school-attribute columns ``grades_served``, ``address``, ``city``,
  ``zip``, ``grade_band``, ``charter_term``, ``attendance_zone``: each holds
  the school's current value repeated on every year row, not a yearly
  outcome (candidate districts-dimension attributes, not changed here).
- **Collision guard and dedup tie-break.** ``(system_id, school_year)`` is
  unique in bronze (0 duplicate keys), so dedup removes nothing and the
  transform raises if it does. The collision guard keys on ``(year,
  district_code, area)`` and treats ``designation`` as the value that must
  agree, so a school-year-area with two different designations raises
  instead of being resolved by dedup. Any surviving duplicate is therefore
  an identical repeat, and ``sort_col="designation"`` is only the
  documented defensive choice.
- **No §4b masks.** There are no numeric values, so nothing is impossible
  and nothing is NULLed. No NULL-rate spike check either: it runs over
  metric columns, and this table has none.

Quality checks authored (§15b): ``school_code_always_null``; exactly one row
per school, year and area; every school-year has all three areas;
``exceeds``, ``varied`` and ``not_rated`` only for ``academic``; ``exceeds``
and ``varied`` only from 2024; every 2020 academic row is ``not_rated``.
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
from src.utils.validators import EDUCATION_DOMAIN_CONFIG, run_topic_validation

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


# =============================================================================
# Configuration
# =============================================================================

TOPIC = "state_charter_accountability_designations"
BRONZE_DIR = Path(
    "data/bronze/education/scsc/state_charter_accountability_designations"
)
GOLD_DIR = Path("data/gold/education/state_charter_accountability_designations")

# One column era. The signature is the full bronze header: a missing column
# would otherwise surface as a silent NULL in gold.
ERA = "era_1_school_summary"
ERA_SIGNATURES: dict[str, list[str]] = {
    ERA: [
        "system_id",
        "school_name",
        "grades_served",
        "address",
        "city",
        "zip",
        "grade_band",
        "charter_term",
        "attendance_zone",
        "school_year",
        "academic_designation",
        "financial_designation",
        "ops_designation",
    ],
}

ACADEMIC = "academic"
# Bronze designation column -> gold area (the unpivot's variable column).
AREA_MAP: dict[str, str] = {
    "academic_designation": ACADEMIC,
    "financial_designation": "financial",
    "ops_designation": "operations",
}
AREAS: list[str] = list(AREA_MAP.values())

NOT_RATED = "not_rated"
# The shared reader reads an empty cell and SCSC's `NA` alike as NULL, so the
# NULL academic cells carry this visible label into the recorded map.
EMPTY_OR_NA_LABEL = "(empty or NA)"
DESIGNATION_MAP: dict[str, str] = {
    "Exceeds": "exceeds",
    "Meets": "meets",
    "Approaches": "approaches",
    "Does Not Meet": "does_not_meet",
    "Varied": "varied",
    EMPTY_OR_NA_LABEL: NOT_RATED,
}
# Contract enum order: best to worst, then the two academic-only outcomes
# that are not a rung on that ladder.
DESIGNATIONS: list[str] = [
    "exceeds",
    "meets",
    "approaches",
    "does_not_meet",
    "varied",
    NOT_RATED,
]
# Designations SCSC gives only in the academic area (financial and
# operations use meets / approaches / does_not_meet every year).
ACADEMIC_ONLY_DESIGNATIONS: list[str] = ["exceeds", "varied", NOT_RATED]
# Exceeds and Varied begin with the 2023-24 framework (gold 2024).
NEW_ACADEMIC_DESIGNATIONS: list[str] = ["exceeds", "varied"]
NEW_ACADEMIC_FIRST_YEAR = 2024
# 2019-20 (gold 2020): Georgia Milestones were not given, so no school has
# an academic designation.
NO_ACADEMIC_YEAR = 2020

# Gold column order. `detail_level` drives the export splitter and is
# dropped by export_to_parquet().
STANDARD_COLUMNS: list[str] = [
    "year",
    "district_code",
    "school_code",
    "detail_level",
    "area",
    "designation",
]

TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "district_code": pl.Utf8,
    "school_code": pl.Utf8,
    "detail_level": pl.Utf8,
    "area": pl.Utf8,
    "designation": pl.Utf8,
}

# No metric columns (project owner's decision): designation is a grain
# categorical. Kept as an explicit empty list for the manifest stats call.
METRIC_COLUMNS: list[str] = []

# A school has exactly one designation per year and area, so the collision
# guard keys on these and treats `designation` as the value that must agree.
NATURAL_KEYS: list[str] = [
    "year",
    "district_code",
    "school_code",
    "detail_level",
    "area",
]
COLLISION_VALUE_COLUMNS: list[str] = ["designation"]
SORT_KEYS: list[str] = ["year", "district_code", "area"]


# =============================================================================
# Helpers
# =============================================================================


def _require_populated(df: pl.DataFrame, path: Path) -> None:
    """Raise on a NULL in a column every bronze row must carry.

    ``academic_designation`` is excluded: its empty and ``NA`` cells (read as
    NULL) are SCSC's "no academic designation" and become ``not_rated``.
    """
    required = ["system_id", "school_year", "financial_designation", "ops_designation"]
    null_counts = df.select(pl.col(c).is_null().sum() for c in required).row(
        0, named=True
    )
    if any(null_counts.values()):
        raise ValueError(f"{path.name}: NULL values in required columns: {null_counts}")


def _unpivot_designations(
    df: pl.DataFrame, manifest: TransformManifest
) -> pl.DataFrame:
    """Reshape the three designation columns into ``area`` + raw designation.

    Each bronze row becomes one row per area (3x). NULL raw designations (an
    empty or ``NA`` academic cell) get :data:`EMPTY_OR_NA_LABEL` so the
    strict map turns them into ``not_rated`` and the manifest records them
    under a visible label; their per-year counts go to a manifest note.
    """
    long = df.unpivot(
        index=["year", "district_code", "school_code", "detail_level"],
        on=list(AREA_MAP),
        variable_name="_designation_column",
        value_name="_raw_designation",
    )
    empty_or_na = (
        long.filter(pl.col("_raw_designation").is_null())
        .group_by("year")
        .len()
        .sort("year")
    )
    by_year = {str(r["year"]): r["len"] for r in empty_or_na.iter_rows(named=True)}
    manifest.add_note(
        "academic_designation_empty_or_na",
        {
            "meaning": (
                "academic_designation cells read as NULL (an empty cell or "
                "SCSC's 'NA', which the shared reader reads as NULL), mapped "
                f"under the label {EMPTY_OR_NA_LABEL!r} to designation "
                f"{NOT_RATED!r}"
            ),
            "by_year": by_year,
        },
    )
    manifest.add_note(
        "wide_to_long",
        {
            "meaning": (
                "each bronze row (one school-year) is unpivoted into one gold "
                "row per area: academic, financial, operations"
            ),
            "expansion_factor": len(AREA_MAP),
        },
    )
    logger.info("Empty or NA academic designations per year: %s", by_year)
    return long.with_columns(pl.col("_raw_designation").fill_null(EMPTY_OR_NA_LABEL))


def _check_area_vocabulary(df: pl.DataFrame) -> None:
    """Raise when a designation appears outside its area or era.

    ``exceeds``, ``varied`` and ``not_rated`` are academic-only (a NULL
    financial or operations cell already raised in ``_require_populated``),
    and ``exceeds`` / ``varied`` begin with the 2023-24 framework. A breach
    means the file or SCSC's vocabulary changed.
    """
    off_area = df.filter(
        pl.col("designation").is_in(ACADEMIC_ONLY_DESIGNATIONS)
        & (pl.col("area") != ACADEMIC)
    )
    early = df.filter(
        pl.col("designation").is_in(NEW_ACADEMIC_DESIGNATIONS)
        & (pl.col("year") < NEW_ACADEMIC_FIRST_YEAR)
    )
    for label, bad in (
        ("outside the academic area", off_area),
        (f"before {NEW_ACADEMIC_FIRST_YEAR}", early),
    ):
        if bad.height:
            sample = bad.select("year", "district_code", "area", "designation")
            raise ValueError(
                f"{bad.height} row(s) with an academic-only or 2023-24 "
                f"designation {label}: {sample.head(10).to_dicts()}"
            )


# =============================================================================
# File transform
# =============================================================================


def transform_file(path: Path, manifest: TransformManifest) -> pl.DataFrame:
    """Read the multi-year bronze CSV and shape it into gold designation rows."""
    # All-string read (infer_schema_length=0): system_id and zip would
    # otherwise be inferred Int64.
    df, loss = read_bronze_file(path, infer_schema_length=0, return_loss=True)
    era = detect_era_by_columns(df, ERA_SIGNATURES)
    if era is None:
        missing = sorted(set(ERA_SIGNATURES[ERA]) - set(df.columns))
        raise ValueError(
            f"{path.name}: bronze columns do not match {ERA}; missing {missing}, "
            f"present {df.columns}"
        )
    _require_populated(df, path)

    # The file spans six years: `year` from school_year, then one read-loss
    # event (attributed to its latest data year) and one file/bronze record
    # per year so the manifest's row accounting is per year.
    df = add_year_and_record_file(df, path, era, loss, manifest)
    df = add_district_keys(df)

    # Wide -> long (one row per area), then both strict recodes; any label
    # outside the maps fails manifest.write() via the unmapped guard.
    df = _unpivot_designations(df, manifest)
    df = map_categorical(df, "_designation_column", "area", AREA_MAP, manifest)
    df = map_categorical(
        df, "_raw_designation", "designation", DESIGNATION_MAP, manifest
    )
    _check_area_vocabulary(df)
    logger.info(
        "Processed %s (%s): %d bronze rows -> %d designation rows",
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
    """Run the bronze-to-gold pipeline for state_charter_accountability_designations."""
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    # 1. Read + transform the bronze CSV (one multi-year file).
    paths = list_bronze_files(BRONZE_DIR, extensions=[".csv"])
    if len(paths) != 1:
        raise ValueError(f"Expected exactly one bronze CSV in {BRONZE_DIR}: {paths}")
    frames = [transform_file(paths[0], manifest)]

    # 2. Harmonize dtypes (single era; keeps the shared pipeline shape).
    frames = harmonize_columns(frames, STANDARD_COLUMNS, TARGET_TYPES)
    combined = pl.concat(frames)

    # 3. Collision guard, then dedup. The guard raises if a school-year-area
    # carries two different designations; bronze keys are unique (0
    # duplicates), so dedup removes nothing and any survivor would be an
    # identical repeat (sort_col only documents the defensive choice).
    assert_no_natural_key_collisions(
        combined, natural_keys=NATURAL_KEYS, metric_cols=COLLISION_VALUE_COLUMNS
    )
    before = combined.height
    combined = deduplicate_by_detail_level(
        combined,
        school_keys=["year", "district_code", "school_code", "area"],
        district_keys=["year", "district_code", "area"],
        state_keys=["year", "area"],
        sort_col="designation",
    )
    if combined.height != before:
        raise ValueError(
            f"Dedup removed {before - combined.height} row(s); bronze keys were "
            "verified unique, so this means a recode collapsed distinct rows"
        )
    combined = combined.sort(SORT_KEYS)

    # 4. Geography nulling (district rows: school_code NULL; a no-op beyond
    # what transform_file set). No §4b masks: there are no numeric values.
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=EDUCATION_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    validate_output(
        combined,
        required_non_null=[
            "year",
            "detail_level",
            "district_code",
            "area",
            "designation",
        ],
    )

    # 5. Manifest stats on the FINAL DataFrame, then export. With no metric
    # columns compute_metric_stats records an empty metric_stats block.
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


def _sql_list(values: list[str]) -> str:
    """Render string values as a SQL ``IN`` list."""
    return ", ".join(f"'{v}'" for v in values)


def _quality_checks() -> list[dict]:
    """The topic's cross-column invariants (§15b), from the structure doc."""
    academic_only = _sql_list(ACADEMIC_ONLY_DESIGNATIONS)
    new_academic = _sql_list(NEW_ACADEMIC_DESIGNATIONS)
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
        {
            "name": "one_designation_per_school_year_area",
            "description": (
                "A school has exactly one designation per year and area, so a "
                "count of rows in one year and area is a count of schools."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, district_code, area FROM "
                "{object} GROUP BY year, district_code, area HAVING COUNT(*) <> 1)"
            ),
            "mustBe": 0,
        },
        {
            "name": "all_three_areas_per_school_year",
            "description": (
                "Every school-year carries all three areas (academic, "
                "financial, operations): a missing academic rating is the row "
                "not_rated, never an absent row."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, district_code FROM {object} "
                "GROUP BY year, district_code "
                f"HAVING COUNT(DISTINCT area) <> {len(AREAS)})"
            ),
            "mustBe": 0,
        },
        {
            "name": "academic_only_designations",
            "description": (
                "exceeds, varied and not_rated occur only in the academic "
                "area; financial and operations designations are meets, "
                "approaches or does_not_meet every year."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE designation IN "
                f"({academic_only}) AND area <> '{ACADEMIC}'"
            ),
            "mustBe": 0,
        },
        {
            "name": f"exceeds_and_varied_only_from_{NEW_ACADEMIC_FIRST_YEAR}",
            "description": (
                "The Exceeds and Varied academic designations begin with the "
                f"2023-24 CPF framework (gold {NEW_ACADEMIC_FIRST_YEAR})."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE designation IN "
                f"({new_academic}) AND year < {NEW_ACADEMIC_FIRST_YEAR}"
            ),
            "mustBe": 0,
        },
        {
            "name": f"academic_not_rated_in_{NO_ACADEMIC_YEAR}",
            "description": (
                "In 2019-20 (gold 2020) Georgia Milestones were not given "
                "(COVID), so every academic row that year is not_rated."
            ),
            "dimension": "accuracy",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE year = {NO_ACADEMIC_YEAR} "
                f"AND area = '{ACADEMIC}' AND designation <> '{NOT_RATED}'"
            ),
            "mustBe": 0,
        },
    ]


def _example_queries(latest_year: int) -> list[dict]:
    """Example queries for a table with no metric: counts of rows (schools).

    The derived examples only select rows; the questions this table answers
    are counts of schools by area and designation, so those lead.
    """
    return [
        {
            "description": (
                f"How many schools got each designation, by area, in {latest_year}"
            ),
            "query": (
                f"SELECT area, designation, COUNT(*) AS num_schools FROM {TOPIC} "
                f"WHERE year = {latest_year} GROUP BY area, designation "
                "ORDER BY area, designation"
            ),
        },
        {
            "description": (
                "Schools that exceeded or met the academic standard, by year, "
                "out of all schools rated that year"
            ),
            "query": (
                "SELECT year, COUNT(*) FILTER (WHERE designation IN "
                "('exceeds', 'meets')) AS num_exceeds_or_meets, "
                f"COUNT(*) FILTER (WHERE designation <> '{NOT_RATED}') AS "
                f"num_rated, COUNT(*) AS num_schools FROM {TOPIC} "
                f"WHERE area = '{ACADEMIC}' GROUP BY year ORDER BY year"
            ),
        },
        {
            "description": "One school's designations in every year and area",
            "query": (
                f"SELECT year, area, designation FROM {TOPIC} "
                "WHERE district_code = '7830623' ORDER BY year, area"
            ),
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
        title="State Charter Accountability Designations",
        summary=(
            "Whether each Georgia state charter school met SCSC's academic, "
            "financial and operations standards each year, 2020-2025."
        ),
        description=(
            "State Charter Schools Commission of Georgia (SCSC) accountability "
            "designations for each state charter school, from SCSC's "
            "Comprehensive Performance Framework (CPF). Each year SCSC rates "
            "each state charter school in three areas and gives one "
            "designation per area: academic (is the school giving students a "
            "better educational opportunity than the traditional local "
            "schools they are zoned to, its comparison zone?), financial (is "
            "the school fiscally viable and responsible?) and operations (is "
            "the organization effective, compliant and well run?). Each row "
            "is one school, school year and area with its designation, so "
            "there is no numeric column: count rows to count schools. In one "
            "year and area every school has exactly one row, so the rows "
            "grouped by designation answer 'how many schools met the "
            "standard?'. For school year 2024-25 (gold 2025), SCSC's "
            "published headline is 28 of 48 schools outperforming their "
            "comparison zone (academic exceeds or meets), 22 of 48 meeting "
            "financial standards and 42 of 48 meeting operational standards; "
            "these rows reproduce those counts. School years 2019-20 to "
            "2024-25 (gold years 2020-2025). Designations are meets, "
            "approaches and does_not_meet in every area and year; from "
            "2023-24 (gold 2024) the academic area adds exceeds (outperforms "
            "the comparison zone by 10 or more points in every grade band "
            "served) and varied (meets in one grade band and does not meet in "
            "another). not_rated (academic only, 33 rows) means SCSC gave no "
            "academic designation: all 30 schools in 2019-20 (Georgia "
            "Milestones were not given because of COVID, so there were no "
            "academic data); DeKalb Brilliance Academy (7830637) in 2022-23 "
            "and Sankofa Montessori (7830646) in 2023-24, whose CPF reports "
            "give Academic Performance 'Not Available' (too new to have the "
            "data); and Excelsior Village Academies (7830648) in 2024-25, "
            "where SCSC's data download has no academic designation (NA) and "
            "no charter scores, but SCSC's 2024-25 CPF report lists the "
            "school as 'Does Not Meet Standards' while every grade-band "
            "designation in it reads NA. These rows follow the data download "
            "(not_rated); either way the school is not counted as exceeding "
            "or meeting the standard. Designations are SCSC's own judgments "
            "under each year's framework, and the frameworks changed over the "
            "years (the academic designation compares a school with its "
            "comparison zone, not with a fixed bar). The scores behind them "
            "are in the sibling datasets State Charter Academic Comparison "
            "and State Charter Financial Performance; when both were built "
            "(2026-10-27) every financial designation here matched the one "
            "implied by that dataset's indicator totals. Two exceptions to "
            "SCSC's printed reports, kept as the download gives them: Zest "
            "Preparatory Academy (7830645) and RISE Preparatory Charter "
            "School (7830647) in 2023-24 (gold 2024) are does_not_meet for "
            "financial here, while SCSC's 2023-24 CPF report covers say "
            "financial 'Not Available' (their FY2024 audits were late); "
            "their points in the financial dataset also give Does Not Meet. "
            "Coverage: SCSC's data download omits schools its CPF reports "
            "rate in the first two years: Coastal Plains, Foothills "
            "Education and Mountain Education Charter High Schools in "
            "2019-20 and 2020-21, and Harriet Tubman School of Science and "
            "Tech in 2020-21, so 2020 has 30 of the 33 schools SCSC rated "
            "and 2021 has 35 of 39; from 2021-22 the download has every "
            "school the reports rate. Each state charter school is its own "
            "single-school charter district, so rows are keyed by that "
            "district's 7-digit district_code with school_code NULL; school "
            "names come from the districts dimension."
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
                    "In 2020 (2019-20) no school has an academic designation "
                    "(not_rated: Georgia Milestones were not given)."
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
                "name": "area",
                "type": "string",
                "nullable": False,
                "example": ACADEMIC,
                "validValues": AREAS,
                "short_description": (
                    "CPF area rated: academic, financial or operations. Every "
                    "school has one row per area each year."
                ),
                "description": (
                    "CPF performance area the designation is for. academic: "
                    "how the school's academic results compared with its "
                    "comparison zone (the schools and districts its students "
                    "are zoned to), grade band by grade band. financial: "
                    "SCSC's financial standard (fiscal viability, and from "
                    "2023-24 also fiscal management and oversight). "
                    "operations: SCSC's operational (organizational) "
                    "standard: is the school effective, compliant and well "
                    "run (in the 2024-25 framework: educational program "
                    "compliance; governance, ethics and transparency; "
                    "obligations to students; employer obligations; school "
                    "environment; other obligations). Every school has "
                    "exactly one row per area "
                    "in each year, so counting rows across areas counts each "
                    "school three times: count within one area."
                ),
            },
            {
                "name": "designation",
                "type": "string",
                "nullable": False,
                "example": "meets",
                "validValues": DESIGNATIONS,
                "short_description": (
                    "SCSC's designation for the area: exceeds, meets, "
                    "approaches, does_not_meet, varied, or not_rated."
                ),
                "description": (
                    "SCSC's CPF designation for the school, year and area, as "
                    "SCSC's data download gives it. meets, approaches, "
                    "does_not_meet: in every area and year (meets = met the "
                    "area's standard). exceeds (academic only, 2024 on): "
                    "outperformed the comparison zone by 10 or more points in "
                    "every grade band served. varied (academic only, 2024 "
                    "on): met the standard in one grade band and did not meet "
                    "it in another. not_rated (academic only): SCSC gave no "
                    "academic designation (an empty or NA cell in the "
                    "download): every school in 2020 (no Georgia Milestones, "
                    "COVID), DeKalb Brilliance Academy (7830637) in 2023 and "
                    "Sankofa Montessori (7830646) in 2024 (no academic data "
                    "available), and Excelsior Village Academies (7830648) "
                    "in 2025, which SCSC's 2024-25 CPF report lists as Does "
                    "Not Meet Standards although its data download and every "
                    "grade-band designation in the report say NA. 'Schools "
                    "outperforming their comparison zone' in SCSC's headlines "
                    "is exceeds plus meets."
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
            "No numeric column: each row is one school, year and area with "
            "its designation, so counts of schools are counts of rows within "
            "one year and area (each school has three rows a year, one per "
            "area). not_rated (academic only) is SCSC giving no academic "
            "designation: every school in 2020 (no Georgia Milestones, "
            "COVID), two new schools in 2023 and 2024, and Excelsior Village "
            "Academies (7830648) in 2025, which SCSC's 2024-25 CPF report "
            "lists as Does Not Meet Standards although its data download says "
            "NA. exceeds and varied begin in 2024, so academic counts of meets "
            "before and after 2024 are not comparable. Designations are "
            "SCSC's judgments under each year's framework, which changed over "
            "the years; SCSC's 2024-25 presentation restates earlier academic "
            "designations under the 2024-25 rules, while these rows keep each "
            "year's own. 2020 and 2021 lack four schools SCSC rated (30 of 33 "
            "and 35 of 39; see the description), so a count for those years "
            "is not SCSC's full count. Zest Preparatory Academy and RISE "
            "Preparatory Charter School 2024 financial: does_not_meet here, "
            "'Not Available' (late audits) in SCSC's report."
        ),
        example_queries=_example_queries(latest_year=year_range[1]),
        quality_checks=_quality_checks(),
        search_aliases={
            "en": [
                "charter ratings",
                "charter report card",
                "meets standards",
                "does not meet",
                "charter oversight",
                "charter accountability",
                "charter school status",
                "outperforming local schools",
                "CPF designation",
            ],
            "es": [
                "calificaciones de chárter",
                "boletín de chárter",
                "cumple los estándares",
                "no cumple",
                "supervisión de chárter",
                "rendición de cuentas",
                "designación de chárter",
                "escuelas autónomas",
            ],
        },
    )


if __name__ == "__main__":
    main()

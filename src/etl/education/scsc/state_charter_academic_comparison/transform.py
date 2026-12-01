"""Transform bronze state_charter_academic_comparison into gold fact tables.

Source: the State Charter Schools Commission of Georgia (SCSC) Comprehensive
Performance Framework (CPF) academic results, published as the "Data
Download" of the Georgia Data Analytics Center's SCSC Accountability
Dashboard (zip member ``scsc_academic_data.csv``, extracted unchanged by
``src/etl/education/scsc/download.py``). The decision record is
``bronze-data-structure.md`` beside the bronze file; this docstring restates
the decisions that shape the code.

Each bronze row compares one state charter school's score on one academic
measure in one grade band with two SCSC "comparison zone" scores: the
school comparison score (the CCRPI scores of the local schools the charter's
students are zoned to, weighted by the share of students zoned to each) and
the district comparison score (the same weighting at district level). SCSC
computes both from GaDOE Student Record addresses; they cannot be rebuilt
from public data.

**Measure family (§2a): one family after a filter.** The topic is the 0-100
CCRPI-scale comparison: ``charter_score`` and ``school_comparison_score`` are
the two terms of the key metric ``margin_over_school_comparison``;
``district_comparison_score`` and ``margin_over_district_comparison`` are the
same comparison against SCSC's second zone (same-event variants). SCSC's
Value-Add rows (``score_type = "decimal"``: a value-added model effect size,
signed, about -0.5 to +0.3) measure a different statistic on a different
unit, so they are filtered here (435 rows: 2022 76, 2023 122, 2024 145, 2025
92), recorded per year on the manifest, and left for their own topic.

Design decisions (re-verified against the bronze file while authoring):

- **One file, one column era, five school years.** The 10 columns are the
  same for every year; the era signature only guards the shape. The data
  year comes from ``school_year`` (``"2024-2025"`` -> 2025), parsed by the
  shared ``parse_school_year`` with a guard that the two years are
  consecutive. 2020 (school year 2019-20) has no rows: Georgia Milestones
  were not given (COVID).
- **All-string read; three missing-value strings.** The file writes every
  missing score as a literal string: ``nan`` (an empty cell in the
  publisher's export), ``TFS`` (too few students) and ``NA`` (not
  available). ``cast(pl.Float64, strict=False)`` would turn the string
  ``nan`` into a floating-point NaN, not NULL, so ``nan`` is passed to the
  shared reader's ``null_values`` (``TFS`` and ``NA`` are already in its
  SUPPRESSION_VALUES): every marker is NULL before the cast. The cast then
  raises on any other non-numeric string (no silent NULLs), and the
  transform raises if a NaN or infinity survives. Per-year NULL counts per
  score column are written to the manifest notes.
- **Detail level: district rows only.** Every row is a state charter school,
  keyed by ``system_id``, the 7-digit GOSA code of its single-school charter
  district (``782xxxx`` state charter, ``783xxxx`` commission charter); all
  51 ids are in the districts dimension. Gold keeps them as district rows
  (``district_code`` = ``system_id``, ``zfill(3)`` a no-op on 7 digits) with
  ``school_code`` always NULL, the education key shape for a district-only
  topic. The transform raises if any id is not a 7-digit 782/783 code.
- **Recodes.** ``grade`` -> ``grade_cluster`` (CCRPI vocabulary, §16):
  ``E``/``M``/``H`` -> ``elementary``/``middle``/``high`` and ``Whole School
  Score`` -> ``all``, SCSC's enrollment-weighted whole-school composite
  (2022-2024 only; a weighted average of the band rows, never their sum).
  ``measure_name`` -> ``measure`` in snake_case (six era-bound values).
  Both maps are strict and recorded on the manifest.
- **Margins are derived, never rounded.** ``margin_over_school_comparison``
  = ``charter_score - school_comparison_score`` and
  ``margin_over_district_comparison`` = ``charter_score -
  district_comparison_score``, NULL when either term is NULL. Scores are
  published as given (full floats through 2023, whole numbers from 2024).
- **Not in gold:** ``determination`` (SCSC's per-row letter codes could not
  be confirmed as one consistent designation across years; the evidence is
  in the structure doc), ``score_type`` (constant ``percentage`` on kept
  rows) and ``school_name`` (a dimension attribute).
- **Rows whose scores are all NULL are kept** (e.g. DeKalb Brilliance
  Academy 2023, Sankofa Montessori 2024): the row records that the school
  served that band and SCSC had no score.
- **Dedup tie-break.** ``(system_id, school_year, grade, measure_name)`` is
  unique in bronze (0 duplicate keys), so dedup removes nothing. The
  collision guard still runs; ``sort_col="charter_score"`` is the
  documented defensive choice (a row with a published charter score beats a
  placeholder twin).
- **§4b masks on whole-school rows** (found by the data review of
  2026-10-27; masking chosen by the project owner, 2026-10-27).
  ``_mask_whole_school_artifacts`` NULLs whole-school values that cannot be
  SCSC's weighted average, before the margins are computed: (1) the charter
  score where a band of the same school, year and measure has no charter
  score, because SCSC counts that band as 0 (reproduced to 16 digits; 15
  cells: 2022 2, 2023 11, 2024 2); (2) any score outside its bands' range
  when every band has a value (Georgia Fugees Academy 2022 content mastery,
  charter and school comparison, consistent with a column shift). The
  comparison scores on rule-1 rows are kept. Recorded with ``record_masked``
  per column, reason and year, and cell by cell in the manifest note
  ``whole_school_masked_cells``. SCSC's own schoolwide designations used the
  unmasked values; the designations topic carries those designations.
- **Float noise snapped to the bound.** Every score lies in
  [0, 100] except one cell that overshoots by 7e-14: Yi Hwang Academy
  (7830625) 2023 whole-school progress, published as
  ``100.00000000000007``. The school has only elementary rows and its
  elementary progress is exactly 100, so the whole-school value (SCSC's
  weighted average over that one band) is 100 plus floating-point noise,
  not an impossible score. ``_snap_float_noise_to_bounds`` sets any score
  within 1e-9 outside [0, 100] to the bound, before the margins are
  computed, and records each snapped cell in the manifest note
  ``float_noise_snapped_to_bound`` (a note, not ``record_masked``, which
  means NULLed). A score further outside [0, 100] raises: that would be a
  real data problem. The contract range checks stay at [0, 100].

Quality checks authored (§15b): ``school_code_always_null``; each margin
equals its difference (1e-9) and is NULL exactly when a term is NULL; 2021
has no district comparison; the 2021 stopgap measures are exactly the 2021
measures; ``grade_cluster = 'all'`` only in 2022-2024; whole-number scores
from 2024; ``grade_band_score`` from 2023; 2022 whole-school rows content
mastery only; school comparison NULL only without a charter score; no
whole-school charter score beside a band with none; and each whole-school
score within its bands' range.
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

TOPIC = "state_charter_academic_comparison"
BRONZE_DIR = Path("data/bronze/education/scsc/state_charter_academic_comparison")
GOLD_DIR = Path("data/gold/education/state_charter_academic_comparison")

# One column era. The signature is the full bronze header: a missing column
# would otherwise surface as a silent NULL in gold.
ERA = "era_1_measure_rows"
ERA_SIGNATURES: dict[str, list[str]] = {
    ERA: [
        "school_name",
        "system_id",
        "school_year",
        "grade",
        "determination",
        "measure_name",
        "score_type",
        "school_score",
        "school_comparison_score",
        "district_comparison_score",
    ],
}

# Missing-score strings beyond the shared reader's SUPPRESSION_VALUES (which
# already holds TFS and NA). `nan` must become NULL at read: a strict=False
# Float64 cast would turn it into a floating NaN, not NULL.
EXTRA_NULL_MARKERS: set[str] = {"nan"}

# Value-Add rows are a different statistic (an effect size), deferred to
# their own topic. Both columns identify them; the transform asserts they
# agree row for row.
VALUE_ADD_MEASURE = "Value-Add"
VALUE_ADD_SCORE_TYPE = "decimal"
KEPT_SCORE_TYPE = "percentage"
VALUE_ADD_FILTER_REASON = "value_add_rows_deferred_to_own_topic"

# Score scale and the floating-point noise tolerance at its bounds. SCSC's
# weighted averages can overshoot a bound by ~1e-13 (100.00000000000007);
# such a value is snapped to the bound, anything further outside raises.
SCORE_MIN = 0.0
SCORE_MAX = 100.0
FLOAT_NOISE_TOLERANCE = 1e-9
FLOAT_NOISE_NOTE = "float_noise_snapped_to_bound"
# Columns that identify one cell in logs and the manifest note.
CELL_KEYS: list[str] = ["year", "district_code", "grade_cluster", "measure"]

# §4b masks on the whole-school (`all`) rows, which SCSC defines as an
# enrollment-weighted average of the band rows of the same school, year and
# measure. Rule 1: SCSC counts a band with no charter score as 0 in the
# whole-school charter score (reproduced to 16 digits), so that charter score
# is NULLed. Rule 2: a whole-school value outside its bands' range, when every
# band has a value, cannot be a weighted average (Georgia Fugees Academy
# 2022 content mastery). Tolerance 1e-6 through 2023, 1.0 from 2024, when
# SCSC rounds every score to a whole number.
WHOLE_SCHOOL_GROUP: list[str] = ["year", "district_code", "measure"]
MISSING_BAND_MASK_REASON = "whole_school_counts_missing_band_as_zero"
OUTSIDE_BAND_MASK_REASON = "whole_school_outside_band_range"
WHOLE_NUMBER_YEAR = 2024
BAND_RANGE_TOLERANCE = 1e-6
BAND_RANGE_TOLERANCE_WHOLE_NUMBERS = 1.0
WHOLE_SCHOOL_MASK_NOTE = "whole_school_masked_cells"

# Grade band -> CCRPI grade_cluster vocabulary (§16). `Whole School Score` is
# SCSC's enrollment-weighted whole-school composite: the `all` row, a
# weighted average of the band rows (not a sum).
GRADE_CLUSTER_MAP: dict[str, str] = {
    "E": "elementary",
    "M": "middle",
    "H": "high",
    "Whole School Score": "all",
}

# Academic measure -> snake_case. Values are era-bound: the three stopgap
# measures are 2021 only (CCRPI waived); grade_band_score starts in 2023.
MEASURE_MAP: dict[str, str] = {
    "Content Mastery": "content_mastery",
    "Progress": "progress",
    "Grade Band Score": "grade_band_score",
    "Content Mastery Adjusted": "content_mastery_adjusted",
    "Content Mastery Non-Adjusted": "content_mastery_non_adjusted",
    "GaDOE Achievement": "gadoe_achievement",
}
STOPGAP_MEASURES_2021: list[str] = [
    "content_mastery_adjusted",
    "content_mastery_non_adjusted",
    "gadoe_achievement",
]

# Bronze score column -> gold metric name. `school_score` is the charter's
# own score; it becomes `charter_score` so it cannot be read as the school
# comparison zone's score.
SCORE_RENAMES: dict[str, str] = {
    "school_score": "charter_score",
    "school_comparison_score": "school_comparison_score",
    "district_comparison_score": "district_comparison_score",
}
SCORE_COLUMNS: list[str] = list(SCORE_RENAMES.values())
MARGIN_COLUMNS: list[str] = [
    "margin_over_school_comparison",
    "margin_over_district_comparison",
]

# Gold column order. `detail_level` drives the export splitter and is
# dropped by export_to_parquet().
STANDARD_COLUMNS: list[str] = [
    "year",
    "district_code",
    "school_code",
    "detail_level",
    "grade_cluster",
    "measure",
    "charter_score",
    "school_comparison_score",
    "district_comparison_score",
    "margin_over_school_comparison",
    "margin_over_district_comparison",
]

TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "district_code": pl.Utf8,
    "school_code": pl.Utf8,
    "detail_level": pl.Utf8,
    "grade_cluster": pl.Utf8,
    "measure": pl.Utf8,
    "charter_score": pl.Float64,
    "school_comparison_score": pl.Float64,
    "district_comparison_score": pl.Float64,
    "margin_over_school_comparison": pl.Float64,
    "margin_over_district_comparison": pl.Float64,
}

METRIC_COLUMNS: list[str] = SCORE_COLUMNS + MARGIN_COLUMNS

NATURAL_KEYS: list[str] = [
    "year",
    "district_code",
    "school_code",
    "detail_level",
    "grade_cluster",
    "measure",
]


# =============================================================================
# Helpers
# =============================================================================


def _cast_scores(df: pl.DataFrame) -> pl.DataFrame:
    """Cast the three score columns to Float64, failing on any residue.

    The missing-value strings (``nan``, ``TFS``, ``NA``) are already NULL from
    the read. A non-NULL string that still fails the cast would be silently
    NULLed by ``strict=False``, so it raises instead; a NaN or infinity
    (e.g. a ``NaN``/``inf`` spelling) raises too, since gold must hold no NaN.
    """
    # Cast into temporary columns first: two bronze names equal their gold
    # names, and the raw strings are needed to report what failed.
    df = df.with_columns(
        pl.col(raw).str.strip_chars().cast(pl.Float64, strict=False).alias(f"_{gold}")
        for raw, gold in SCORE_RENAMES.items()
    )
    for raw, gold in SCORE_RENAMES.items():
        parsed = pl.col(f"_{gold}")
        unparsed = df.filter(pl.col(raw).is_not_null() & parsed.is_null())
        if unparsed.height:
            raise ValueError(
                f"{raw}: {unparsed.height} non-numeric value(s) not in the "
                f"known missing markers: {unparsed[raw].unique().to_list()[:10]}"
            )
        non_finite = df.filter(parsed.is_nan() | parsed.is_infinite())
        if non_finite.height:
            raise ValueError(
                f"{raw}: {non_finite.height} NaN/infinite value(s) after cast: "
                f"{non_finite[raw].unique().to_list()[:10]}"
            )
    return df.drop(list(SCORE_RENAMES)).rename(
        {f"_{gold}": gold for gold in SCORE_RENAMES.values()}
    )


def _snap_float_noise_to_bounds(
    df: pl.DataFrame, manifest: TransformManifest
) -> pl.DataFrame:
    """Snap scores within float noise outside [0, 100] to the bound.

    A value in (100, 100 + 1e-9] becomes exactly 100 and one in [-1e-9, 0)
    exactly 0: SCSC's weighted averages leave floating-point residue (the
    one case is Yi Hwang Academy's 2023 whole-school progress,
    100.00000000000007, an elementary-only school whose elementary progress
    is exactly 100). A value further outside the scale raises, since that is
    a data problem, not noise. Each snapped cell is written to the manifest
    note ``float_noise_snapped_to_bound`` (per column and year, with the
    published value) so the review can verify it; ``record_masked`` is not
    used because it means the value was NULLed.
    """
    for col in SCORE_COLUMNS:
        out_of_scale = df.filter(
            (pl.col(col) > SCORE_MAX + FLOAT_NOISE_TOLERANCE)
            | (pl.col(col) < SCORE_MIN - FLOAT_NOISE_TOLERANCE)
        )
        if out_of_scale.height:
            raise ValueError(
                f"{col}: {out_of_scale.height} value(s) outside "
                f"[{SCORE_MIN}, {SCORE_MAX}] beyond float-noise tolerance: "
                f"{out_of_scale.select(CELL_KEYS + [col]).head(10).to_dicts()}"
            )

    def above(col: str) -> pl.Expr:
        return pl.col(col) > SCORE_MAX

    def below(col: str) -> pl.Expr:
        return pl.col(col) < SCORE_MIN

    cells: list[dict] = []
    counts: dict[str, dict[str, int]] = {}
    for col in SCORE_COLUMNS:
        hits = df.filter(above(col) | below(col)).select(CELL_KEYS + [col])
        for row in hits.iter_rows(named=True):
            value = row.pop(col)
            cells.append(
                {
                    "column": col,
                    **row,
                    "published_value": repr(value),
                    "gold_value": SCORE_MAX if value > SCORE_MAX else SCORE_MIN,
                }
            )
            by_year = counts.setdefault(col, {})
            by_year[str(row["year"])] = by_year.get(str(row["year"]), 0) + 1
    manifest.add_note(
        FLOAT_NOISE_NOTE,
        {
            "meaning": (
                f"Scores within {FLOAT_NOISE_TOLERANCE} outside "
                f"[{SCORE_MIN}, {SCORE_MAX}] (floating-point noise in SCSC's "
                "file) set to the bound before margins are computed; values "
                "are otherwise published as given"
            ),
            "counts_by_column_and_year": counts,
            "cells": cells,
        },
    )
    if cells:
        logger.warning(
            "Snapped %d float-noise score(s) to the [0, 100] bound: %s",
            len(cells),
            cells,
        )
    return df.with_columns(
        pl.when(above(col))
        .then(SCORE_MAX)
        .when(below(col))
        .then(SCORE_MIN)
        .otherwise(pl.col(col))
        .alias(col)
        for col in SCORE_COLUMNS
    )


def _mask_whole_school_artifacts(
    df: pl.DataFrame, manifest: TransformManifest
) -> pl.DataFrame:
    """NULL whole-school scores that cannot be SCSC's weighted average (§4b).

    Rule 1 (``whole_school_counts_missing_band_as_zero``): on an ``all`` row,
    ``charter_score`` is NULLed when a band row of the same (year,
    district_code, measure) has no charter score. SCSC counts that band's
    enrollment share as 0 in the whole-school charter score while its
    whole-school comparison scores still include the band's zone, so the
    charter score and both margins understate the charter (Atlanta Unbound
    Academy 2024 progress: whole 27 against its only scored band's 79). The
    comparison scores on those rows are valid weighted zone scores and stay.

    Rule 2 (``whole_school_outside_band_range``): for each score column, an
    ``all`` value is NULLed when every band row has a value and the
    whole-school value lies outside the bands' [min, max] beyond the
    tolerance (Georgia Fugees Academy 2022 content mastery, consistent with a
    column shift in SCSC's file).

    Runs before the margins are computed, so they go NULL by propagation.
    Each masked cell, with its published value, is written to the manifest
    note ``whole_school_masked_cells``; counts go to ``record_masked`` per
    column, reason and year.
    """
    is_all = pl.col("grade_cluster") == "all"
    is_band = ~is_all
    tolerance = (
        pl.when(pl.col("year") >= WHOLE_NUMBER_YEAR)
        .then(BAND_RANGE_TOLERANCE_WHOLE_NUMBERS)
        .otherwise(BAND_RANGE_TOLERANCE)
    )

    rules: list[tuple[str, str, pl.Expr]] = [
        (
            "charter_score",
            MISSING_BAND_MASK_REASON,
            is_all
            & pl.col("charter_score").is_not_null()
            & (
                (is_band & pl.col("charter_score").is_null())
                .sum()
                .over(WHOLE_SCHOOL_GROUP)
                > 0
            ),
        )
    ]
    for col in SCORE_COLUMNS:
        band_value = pl.when(is_band).then(pl.col(col))
        rules.append(
            (
                col,
                OUTSIDE_BAND_MASK_REASON,
                is_all
                & pl.col(col).is_not_null()
                & (is_band.sum().over(WHOLE_SCHOOL_GROUP) > 0)
                & (
                    (is_band & pl.col(col).is_null()).sum().over(WHOLE_SCHOOL_GROUP)
                    == 0
                )
                & (
                    (
                        pl.col(col)
                        < band_value.min().over(WHOLE_SCHOOL_GROUP) - tolerance
                    )
                    | (
                        pl.col(col)
                        > band_value.max().over(WHOLE_SCHOOL_GROUP) + tolerance
                    )
                ),
            )
        )

    # Evaluate every rule on the published values before nulling any cell, so
    # the rules cannot feed each other.
    flags = [f"_mask_{i}" for i in range(len(rules))]
    df = df.with_columns(
        rule.fill_null(False).alias(flag) for (_, _, rule), flag in zip(rules, flags)
    )
    cells: list[dict] = []
    for (col, reason, _), flag in zip(rules, flags):
        hits = df.filter(pl.col(flag)).select(CELL_KEYS + [col])
        for year, n in sorted(hits.group_by("year").len().iter_rows()):
            manifest.record_masked(col, n, reason, years=[year])
        for row in hits.iter_rows(named=True):
            value = row.pop(col)
            cells.append(
                {"column": col, "reason": reason, **row, "published_value": repr(value)}
            )
    manifest.add_note(
        WHOLE_SCHOOL_MASK_NOTE,
        {
            "meaning": (
                "Whole-school (all) scores set to NULL before margins are "
                "computed: charter scores that count a band with no charter "
                "score as 0, and values outside their bands' range when every "
                "band has a value"
            ),
            "cells": cells,
        },
    )
    masked = {
        col: pl.any_horizontal(
            [pl.col(flag) for (c, _, _), flag in zip(rules, flags) if c == col]
        )
        for col in SCORE_COLUMNS
    }
    return df.with_columns(
        pl.when(masked[col]).then(None).otherwise(pl.col(col)).alias(col)
        for col in SCORE_COLUMNS
    ).drop(flags)


def _drop_value_add_rows(df: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """Filter SCSC's Value-Add rows (a different measure family) per year.

    ``measure_name == "Value-Add"`` and ``score_type == "decimal"`` must pick
    out the same rows, and every kept row must be ``percentage``: either
    failing would mean the filter no longer isolates the effect-size rows.
    """
    is_value_add = pl.col("measure_name") == VALUE_ADD_MEASURE
    is_decimal = pl.col("score_type") == VALUE_ADD_SCORE_TYPE
    disagree = df.filter(is_value_add != is_decimal).height
    if disagree:
        raise ValueError(
            f"{disagree} row(s) where measure_name == {VALUE_ADD_MEASURE!r} and "
            f"score_type == {VALUE_ADD_SCORE_TYPE!r} disagree"
        )

    per_year = (
        df.filter(is_value_add)
        .group_by("year")
        .agg(pl.len().alias("n"), pl.col("system_id").unique().sort().head(3))
        .sort("year")
    )
    for row in per_year.iter_rows(named=True):
        manifest.record_filtered(row["year"], row["n"], VALUE_ADD_FILTER_REASON)
        logger.info(
            "Year %d: filtered %d Value-Add row(s) (%s); sample schools: %s",
            row["year"],
            row["n"],
            VALUE_ADD_FILTER_REASON,
            row["system_id"],
        )

    kept = df.filter(~is_value_add)
    other_types = kept.filter(pl.col("score_type") != KEPT_SCORE_TYPE)
    if other_types.height:
        raise ValueError(
            f"{other_types.height} kept row(s) with score_type other than "
            f"{KEPT_SCORE_TYPE!r}: {other_types['score_type'].unique().to_list()}"
        )
    return kept


def _record_missing_scores(df: pl.DataFrame, manifest: TransformManifest) -> None:
    """Write per-year NULL counts of each score (kept rows) to the manifest.

    Every NULL here is a bronze `nan`, `TFS` or `NA` string (the cast raises
    on anything else), so the counts let the review reconcile gold NULLs with
    the structure doc's per-year missing-value table.
    """
    counts = (
        df.group_by("year")
        .agg(
            pl.len().alias("rows"),
            *[pl.col(c).is_null().sum().alias(c) for c in SCORE_COLUMNS],
        )
        .sort("year")
    )
    manifest.add_note(
        "null_scores_by_year",
        {
            "meaning": (
                "NULL cells per score column on kept (non-Value-Add) rows; "
                "each is a bronze nan, TFS or NA string"
            ),
            "by_year": {
                str(r["year"]): {k: v for k, v in r.items() if k != "year"}
                for r in counts.to_dicts()
            },
        },
    )


# =============================================================================
# File transform
# =============================================================================


def transform_file(path: Path, manifest: TransformManifest) -> pl.DataFrame:
    """Read the multi-year bronze CSV and shape it into gold district rows."""
    # All-string read (infer_schema_length=0): system_id would otherwise be
    # inferred Int64, and the score columns mix numbers with marker strings.
    df, loss = read_bronze_file(
        path,
        null_values=EXTRA_NULL_MARKERS,
        infer_schema_length=0,
        return_loss=True,
    )
    era = detect_era_by_columns(df, ERA_SIGNATURES)
    if era is None:
        missing = sorted(set(ERA_SIGNATURES[ERA]) - set(df.columns))
        raise ValueError(
            f"{path.name}: bronze columns do not match {ERA}; missing {missing}, "
            f"present {df.columns}"
        )

    # Key columns must be populated on every row before anything is keyed
    # on them (a `nan` here would have been nulled by the read).
    key_cols = ["system_id", "school_year", "grade", "measure_name", "score_type"]
    null_keys = df.select(pl.col(c).is_null().sum() for c in key_cols).row(
        0, named=True
    )
    if any(null_keys.values()):
        raise ValueError(f"{path.name}: NULL key values in bronze: {null_keys}")

    # The file spans five years: `year` from school_year, then one read-loss
    # event (attributed to its latest data year; raw == parsed today) and one
    # file/bronze record per year so the manifest's row accounting is per year.
    df = add_year_and_record_file(df, path, era, loss, manifest)

    df = add_district_keys(_drop_value_add_rows(df, manifest))
    df = map_categorical(df, "grade", "grade_cluster", GRADE_CLUSTER_MAP, manifest)
    df = map_categorical(df, "measure_name", "measure", MEASURE_MAP, manifest)

    # Scores as published (never rounded; float noise at a bound snapped
    # first, then the whole-school §4b masks, so the margins use the final
    # scores); margins are charter minus zone, NULL whenever either term is
    # NULL (polars null propagation).
    df = _snap_float_noise_to_bounds(_cast_scores(df), manifest)
    df = _mask_whole_school_artifacts(df, manifest)
    df = df.with_columns(
        (pl.col("charter_score") - pl.col("school_comparison_score")).alias(
            "margin_over_school_comparison"
        ),
        (pl.col("charter_score") - pl.col("district_comparison_score")).alias(
            "margin_over_district_comparison"
        ),
    )
    _record_missing_scores(df, manifest)
    logger.info(
        "Processed %s (%s): %d bronze rows -> %d kept rows",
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
    """Run the full bronze-to-gold pipeline for state_charter_academic_comparison."""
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
    # so dedup removes nothing; the tie-break would keep the row with a
    # published (higher) charter_score over a placeholder twin.
    assert_no_natural_key_collisions(
        combined, natural_keys=NATURAL_KEYS, metric_cols=METRIC_COLUMNS
    )
    grain = ["year", "district_code", "grade_cluster", "measure"]
    before = combined.height
    combined = deduplicate_by_detail_level(
        combined,
        school_keys=[
            "year",
            "district_code",
            "school_code",
            "grade_cluster",
            "measure",
        ],
        district_keys=grain,
        state_keys=["year", "grade_cluster", "measure"],
        sort_col="charter_score",
    )
    if combined.height != before:
        raise ValueError(
            f"Dedup removed {before - combined.height} row(s); bronze keys were "
            "verified unique, so this means a recode collapsed distinct rows"
        )

    # 4. Geography nulling (district rows: school_code NULL; a no-op beyond
    # what transform_file set). The §4b whole-school masks ran in
    # transform_file, before the margins were derived.
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=EDUCATION_DOMAIN_CONFIG["detail_level_geography_rules"],
    )

    # district_comparison_score is NULL for all of 2021 and 115 of 189 rows
    # in 2022 (SCSC published none / few), so spikes there are expected.
    spikes = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spikes.status == "warning":
        logger.warning("NULL-rate spikes (documented bronze gaps): %s", spikes.details)
    validate_output(
        combined,
        required_non_null=[
            "year",
            "detail_level",
            "district_code",
            "grade_cluster",
            "measure",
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

_SCORE_SCALE_NOTE = (
    "On the 0-100 CCRPI point scale, as SCSC published it (never rounded here): "
    "full decimals through 2023, whole numbers from 2024, when SCSC began "
    "calculating every score to the nearest whole number. A value within 1e-9 "
    "outside 0-100 (floating-point noise in SCSC's file) is set to the bound."
)


def _margin_checks(margin: str, comparison: str) -> list[dict]:
    """The two §15b rules for one derived margin column."""
    return [
        {
            "name": f"{margin}_equals_difference",
            "description": (
                f"{margin} equals charter_score - {comparison} (within 1e-9) "
                "wherever all three are present: the margin is derived, "
                "never published separately."
            ),
            "dimension": "accuracy",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {margin} IS NOT NULL "
                f"AND charter_score IS NOT NULL AND {comparison} IS NOT NULL "
                f"AND ABS({margin} - (charter_score - {comparison})) > 1e-9"
            ),
            "mustBe": 0,
        },
        {
            "name": f"{margin}_null_iff_term_null",
            "description": (
                f"{margin} is NULL exactly when charter_score or {comparison} is NULL."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE ({margin} IS NULL) <> "
                f"(charter_score IS NULL OR {comparison} IS NULL)"
            ),
            "mustBe": 0,
        },
    ]


def _whole_school_range_check(col: str) -> dict:
    """§15b: a whole-school value lies within its band values' range.

    Applies where every band row of the same (year, district_code, measure)
    has a value: a weighted average cannot leave [min, max] of what it
    averages. Rows with a missing band are excluded (the comparison scores
    there use the zone's real band score; the charter score is masked by
    rule 1). Tolerance 1e-6 through 2023, 1.0 from 2024, when SCSC rounds
    every score to a whole number (Yi Hwang Academy 2024: whole 76 from bands
    averaging 76.x). Guards the rule-2 mask. One scan with conditional
    aggregation, no self-join (§15b).
    """
    tolerance = (
        f"CASE WHEN year >= {WHOLE_NUMBER_YEAR} "
        f"THEN {BAND_RANGE_TOLERANCE_WHOLE_NUMBERS} ELSE {BAND_RANGE_TOLERANCE} END"
    )
    return {
        "name": f"whole_school_{col}_within_band_range",
        "description": (
            f"Where every band row of a school, year and measure has a {col}, "
            f"the whole-school (all) {col} lies within the band values' range "
            "(tolerance 1e-6, 1.0 from 2024 when scores are whole numbers); "
            "values outside it are masked to NULL (see grade_cluster)."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, district_code, measure, "
            f"MAX(CASE WHEN grade_cluster = 'all' THEN {col} END) AS whole, "
            f"MIN(CASE WHEN grade_cluster <> 'all' THEN {col} END) AS lo, "
            f"MAX(CASE WHEN grade_cluster <> 'all' THEN {col} END) AS hi, "
            f"COUNT(CASE WHEN grade_cluster <> 'all' AND {col} IS NULL "
            "THEN 1 END) AS band_nulls "
            "FROM {object} GROUP BY year, district_code, measure) "
            "WHERE whole IS NOT NULL AND band_nulls = 0 "
            f"AND (whole < lo - {tolerance} OR whole > hi + {tolerance})"
        ),
        "mustBe": 0,
    }


def _emit_contract(year_range: tuple[int, int]) -> None:
    """Emit the ODCS contract via ``write_data_dictionary``.

    Column declaration order MUST match STANDARD_COLUMNS minus
    ``detail_level``: contract properties (and the validator's schema check)
    follow it.
    """
    stopgap_sql = ", ".join(f"'{m}'" for m in STOPGAP_MEASURES_2021)
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        title="State Charter Academic Comparison",
        summary=(
            "How each Georgia state charter school scored against the local "
            "schools its students would otherwise attend, by measure and grade "
            "band, 2021-2025 (SCSC)."
        ),
        description=(
            "State Charter Schools Commission of Georgia (SCSC) academic "
            "comparison for each state charter school, from SCSC's "
            "Comprehensive Performance Framework (CPF) results. Each row "
            "gives the charter's score on one academic measure in one grade "
            "band (elementary, middle, high, or the whole school) beside two "
            "comparison-zone scores, and the charter's margin over each. The "
            "school comparison score is the CCRPI score of the local schools "
            "the charter's students are zoned to attend, weighted by the "
            "share of the charter's students zoned to each; the district "
            "comparison score is the same weighting at district level. SCSC "
            "computes both from student addresses in GaDOE's Student Record, "
            "so they cannot be rebuilt from public data. A positive margin "
            "means the charter scored above its comparison zone. Every score "
            "is on the 0-100 CCRPI point scale. School years 2020-21 to "
            "2024-25 (gold years 2021-2025); 2019-20 has no academic data "
            "because Georgia Milestones were not given (COVID). The measures "
            "change by year: 2021 used three stopgap measures (CCRPI was "
            "waived) and only a school comparison; 2022 has content mastery "
            "and progress, where progress is SCSC's own Student Growth "
            "Percentile replication of CCRPI Progress (calculated by Georgia "
            "Southern University), not GaDOE's CCRPI Progress; 2023-2025 "
            "have CCRPI content mastery, progress and the grade band score. "
            "Whole-school rows exist for 2022-2024 only. Each state charter "
            "school is its own single-school charter district, so rows are "
            "keyed by that district's 7-digit district_code with school_code "
            "NULL. SCSC's Value-Add measure, a statistical effect size on a "
            "different scale, is not included."
        ),
        columns=[
            {
                "name": "year",
                "type": "int32",
                "nullable": False,
                "example": 2025,
                "description": (
                    "Ending calendar year of the school year (2025 = "
                    "2024-25), from the bronze school_year. Years 2021-2025; "
                    "2020 (2019-20) has no rows because testing was "
                    "cancelled (COVID)."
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
                "name": "grade_cluster",
                "type": "string",
                "nullable": False,
                "example": "elementary",
                "short_description": (
                    "Grade band: elementary, middle, high, or all (SCSC's "
                    "enrollment-weighted whole-school score, 2022-2024 only)."
                ),
                "description": (
                    "Grade band the scores describe: elementary, middle, "
                    "high (SCSC's E/M/H), or all, SCSC's Whole School Score, "
                    "which SCSC's framework defines as an enrollment-weighted "
                    "average of the school's band scores (for example 60%% "
                    "elementary plus 40%% middle), compared with the same "
                    "weighting of the comparison-zone scores. It is never a "
                    "sum, and cannot be rebuilt from the band rows because "
                    "SCSC does not publish the weights. Whole-school rows "
                    "exist for 2022 (content mastery only) through 2024; SCSC "
                    "dropped them for 2025. Two kinds of whole-school value "
                    "in SCSC's file cannot be that weighted average and are "
                    "set to NULL here (17 cells), so their margins are NULL "
                    "too. (1) When a band has no charter score (too few "
                    "students, or not available), SCSC's whole-school "
                    "charter score counts that band's enrollment share as 0, "
                    "while the whole-school comparison scores still include "
                    "that band's zone, which understates the charter. The "
                    "whole-school charter score is NULL on those 15 rows "
                    "(2022: 2, 2023: 11, 2024: 2); their comparison scores "
                    "are kept. For example Atlanta Unbound Academy (7830632) "
                    "2024 progress was published as 27 against 82 (margin "
                    "-55), while its only scored band, middle, is 79 against "
                    "80. (2) Georgia Fugees Academy (7830634) 2022 "
                    "whole-school content mastery was published as charter "
                    "40.14 and school comparison 47.74, outside the range of "
                    "its band values (charter 16.7-22.1, comparison "
                    "39.2-42.6) and consistent with a column shift in SCSC's "
                    "file; both are NULL here. SCSC's own schoolwide "
                    "designations used the published values (see the "
                    "state_charter_accountability_designations topic)."
                ),
            },
            {
                "name": "measure",
                "type": "string",
                "nullable": False,
                "example": "content_mastery",
                "short_description": (
                    "Academic measure compared: content mastery, progress or "
                    "grade band score (2022 on), or one of three 2021 "
                    "stopgap measures."
                ),
                "description": (
                    "SCSC academic measure. content_mastery: CCRPI Content "
                    "Mastery (2022-2025). progress: CCRPI Progress "
                    "(2023-2025); in 2022 it is SCSC's own Student Growth "
                    "Percentile replication of CCRPI Progress (calculated by "
                    "Georgia Southern University), because GaDOE published "
                    "no CCRPI Progress that year. grade_band_score: SCSC's "
                    "combination of the CCRPI components with the 2019 CCRPI "
                    "Calculation Guide weights (2023-2025). 2021 only, when "
                    "CCRPI was waived and SCSC built stopgap measures from "
                    "Georgia Milestones files: content_mastery_adjusted "
                    "(SCSC-calculated content mastery adjusted for "
                    "participation), content_mastery_non_adjusted (the same "
                    "without the participation adjustment) and "
                    "gadoe_achievement (GaDOE achievement scores for "
                    "full-academic-year students). Measures are different "
                    "scales of achievement and are never combined."
                ),
            },
            {
                "name": "charter_score",
                "type": "float64",
                "unit": "score",
                "value_min": 0,
                "value_max": 100,
                "example": 93.0,
                "short_description": (
                    "The charter school's own score on the measure and grade "
                    "band (0-100 CCRPI points)."
                ),
                "null_meaning": (
                    "SCSC published no score: TFS (too few students), NA "
                    "(not available) or an empty cell. Some school-years "
                    "have no score for any measure (e.g. DeKalb Brilliance "
                    "Academy 2023, Sankofa Montessori 2024); their rows are "
                    "kept. On 16 whole-school (all) rows SCSC's published "
                    "score is set to NULL here because it cannot be SCSC's "
                    "weighted average of the bands: 15 that count a band "
                    "with no charter score as 0, and Georgia Fugees Academy "
                    "2022 content mastery (see grade_cluster)."
                ),
                "description": (
                    "The charter school's own score on the measure, as SCSC "
                    "reports it. "
                    + _SCORE_SCALE_NOTE
                    + " It is the school's CCRPI score: content mastery "
                    "matches the ccrpi_scoring_by_component topic within 0.5 "
                    "points on 337 of 339 comparable rows (2022-2025), and "
                    "progress on all 256 comparable rows (2023-2025). The "
                    "two exceptions are International Charter School of "
                    "Atlanta (7820614) 2022 elementary (84.7 here, 89.7 "
                    "there) and middle (78.7 vs 94.2): SCSC's figures, "
                    "published as given. One value is set to its bound: "
                    "Yi Hwang Academy of Language Excellence (7830625) 2023 "
                    "whole-school (all) progress, published as "
                    "100.00000000000007, is 100 here. The school has only "
                    "elementary rows and its elementary progress is exactly "
                    "100, so the excess is floating-point noise in SCSC's "
                    "weighted average. Apart from the 16 whole-school "
                    "values set to NULL (see null_meaning), every other "
                    "value is published as given."
                ),
            },
            {
                "name": "school_comparison_score",
                "type": "float64",
                "unit": "score",
                "value_min": 0,
                "value_max": 100,
                "example": 75.0,
                "short_description": (
                    "Score of the local schools the charter's students are "
                    "zoned to, weighted by where they are zoned (0-100)."
                ),
                "null_meaning": (
                    "SCSC published no comparison score (an empty cell); "
                    "through 2024 this happens only on rows where the "
                    "charter itself has no score. One published value is "
                    "set to NULL: Georgia Fugees Academy (7830634) 2022 "
                    "whole-school content mastery, 47.74, outside its band "
                    "values' range (see grade_cluster)."
                ),
                "description": (
                    "SCSC's school comparison zone score: the scores of the "
                    "traditional public schools the charter's students are "
                    "zoned to attend, weighted by the share of the charter's "
                    "students zoned to each (zoning from student addresses "
                    "in GaDOE's Student Record; not reproducible from public "
                    "data). It is the comparison SCSC published for every "
                    "year and grade band (the only one in 2021; the district "
                    "comparison covers only part of 2022). In 2022-2024 SCSC "
                    "credited a charter for outperforming either this or the "
                    "district comparison. " + _SCORE_SCALE_NOTE
                ),
            },
            {
                "name": "district_comparison_score",
                "type": "float64",
                "unit": "score",
                "value_min": 0,
                "value_max": 100,
                "example": 77.0,
                "short_description": (
                    "Score of the districts the charter's students are zoned "
                    "to, weighted by where they are zoned (0-100)."
                ),
                "null_meaning": (
                    "SCSC published no district comparison: none at all in "
                    "2021, none for 115 of 189 rows in 2022 (progress and "
                    "part of content mastery), and otherwise an empty cell "
                    "on rows where the charter has no score."
                ),
                "description": (
                    "SCSC's district comparison zone score: the same "
                    "weighting as the school comparison, at district level. "
                    + _SCORE_SCALE_NOTE
                    + " In 2022-2024 SCSC credited a charter for outperforming "
                    "either the school or the district comparison, in every "
                    "grade band. The 2024-25 framework (gold 2025) uses the "
                    "district comparison only for the middle and high grade "
                    "bands, so the 2025 elementary district comparison scores "
                    "in SCSC's file were not used in its 2025 designations; "
                    "they are published as given."
                ),
            },
            {
                "name": "margin_over_school_comparison",
                "type": "float64",
                "unit": "score",
                "value_min": -100,
                "value_max": 100,
                "key_metric": True,
                "example": 18.0,
                "short_description": (
                    "Charter score minus its school comparison score, in "
                    "CCRPI points; positive means the charter scored higher."
                ),
                "null_meaning": (
                    "NULL when charter_score or school_comparison_score is NULL."
                ),
                "description": (
                    "charter_score minus school_comparison_score, derived "
                    "here and never rounded: how many 0-100 CCRPI points the "
                    "charter scored above (positive) or below (negative) the "
                    "schools its students would otherwise attend. The key "
                    "metric because the school comparison is the one SCSC "
                    "published for every year and grade band; in 2022-2024 "
                    "SCSC also credited a charter for beating the district "
                    "comparison (see margin_over_district_comparison). See "
                    "grade_cluster for the whole-school values set to NULL."
                ),
            },
            {
                "name": "margin_over_district_comparison",
                "type": "float64",
                "unit": "score",
                "value_min": -100,
                "value_max": 100,
                "example": 16.0,
                "null_meaning": (
                    "NULL when charter_score or district_comparison_score is "
                    "NULL (always in 2021)."
                ),
                "description": (
                    "charter_score minus district_comparison_score, derived "
                    "here and never rounded: the charter's margin in 0-100 "
                    "CCRPI points over the districts its students are zoned "
                    "to. See district_comparison_score for its coverage."
                ),
            },
        ],
        source=SOURCE_NAME,
        source_url=SOURCE_URL,
        tags=SOURCE_TAGS,
        update_frequency="annual",
        year_range=year_range,
        partitioned_by=["year"],
        limitations_extra=(
            "Scores and margins never add up: not across measures, grade "
            "bands, schools or years. The whole-school (grade_cluster all) "
            "row is an enrollment-weighted average of the band rows, with "
            "weights SCSC does not publish, and an average across schools is "
            "unweighted. Whole-school values that cannot be that weighted "
            "average are NULL here (17 cells: charter scores that count a "
            "band with no charter score as 0, and Georgia Fugees Academy 2022 "
            "content mastery; see grade_cluster), although SCSC's schoolwide "
            "designations used them. The measures change by year (2021 "
            "stopgap measures; 2022 progress is SCSC's own growth "
            "replication, not CCRPI Progress), so a trend in one measure is "
            "only meaningful within the years it covers. The comparison "
            "scores are SCSC's own and cannot be rebuilt from public data. "
            "SCSC's per-row determination letters are not carried: they "
            "could not be confirmed as one consistent designation across "
            "years. SCSC's Value-Add measure is not included."
        ),
        quality_checks=[
            {
                "name": "school_code_always_null",
                "description": (
                    "Structural fact: rows are keyed by the charter's "
                    "single-school district code, so school_code (kept for "
                    "the shared education key shape) is NULL on every row."
                ),
                "dimension": "consistency",
                "query": "SELECT COUNT(*) FROM {object} WHERE school_code IS NOT NULL",
                "mustBe": 0,
            },
            *_margin_checks("margin_over_school_comparison", "school_comparison_score"),
            *_margin_checks(
                "margin_over_district_comparison", "district_comparison_score"
            ),
            {
                "name": "no_district_comparison_in_2021",
                "description": (
                    "2021 (school year 2020-21) had only a school comparison: "
                    "no row carries a district comparison score."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE year = 2021 AND "
                    "district_comparison_score IS NOT NULL"
                ),
                "mustBe": 0,
            },
            {
                "name": "stopgap_measures_exactly_2021",
                "description": (
                    "The three 2021 stopgap measures (content mastery "
                    "adjusted and non-adjusted, GaDOE achievement) appear "
                    "only in 2021, and 2021 has no other measure."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE (year = 2021) <> "
                    f"(measure IN ({stopgap_sql}))"
                ),
                "mustBe": 0,
            },
            {
                "name": "whole_school_rows_2022_to_2024",
                "description": (
                    "The whole-school (grade_cluster = 'all') rows exist only "
                    "for 2022-2024: SCSC introduced the Whole School Score "
                    "rows in 2021-22 and removed them for 2024-25."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE grade_cluster = 'all' "
                    "AND year NOT BETWEEN 2022 AND 2024"
                ),
                "mustBe": 0,
            },
            {
                "name": "scores_whole_numbers_from_2024",
                "description": (
                    "From 2024 (school year 2023-24) SCSC calculates every "
                    "score to the nearest whole number: charter, school "
                    "comparison and district comparison scores are whole "
                    "numbers when present."
                ),
                "dimension": "accuracy",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE year >= 2024 AND ("
                    "charter_score <> ROUND(charter_score) OR "
                    "school_comparison_score <> ROUND(school_comparison_score) "
                    "OR district_comparison_score <> "
                    "ROUND(district_comparison_score))"
                ),
                "mustBe": 0,
            },
            {
                "name": "grade_band_score_from_2023",
                "description": (
                    "The CCRPI grade band score measure begins in 2023 "
                    "(school year 2022-23)."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE measure = "
                    "'grade_band_score' AND year < 2023"
                ),
                "mustBe": 0,
            },
            {
                "name": "whole_school_2022_content_mastery_only",
                "description": (
                    "In 2022 (school year 2021-22) SCSC published whole-school "
                    "rows for content mastery only."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE year = 2022 AND "
                    "grade_cluster = 'all' AND measure <> 'content_mastery'"
                ),
                "mustBe": 0,
            },
            {
                "name": "school_comparison_null_only_without_charter_score",
                "description": (
                    "Through 2024 a NULL school comparison score occurs only on "
                    "rows where the charter itself has no score (the "
                    "school_comparison_score null_meaning)."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE year <= 2024 AND "
                    "school_comparison_score IS NULL AND charter_score IS NOT NULL"
                ),
                "mustBe": 0,
            },
            {
                "name": "whole_school_charter_score_null_with_missing_band",
                "description": (
                    "No whole-school (all) row has a charter_score while a "
                    "band row of the same school, year and measure has none: "
                    "SCSC counts that band as 0, so such whole-school charter "
                    "scores are masked to NULL (see grade_cluster)."
                ),
                "dimension": "accuracy",
                "query": (
                    "SELECT COUNT(*) FROM (SELECT year, district_code, measure, "
                    "COUNT(CASE WHEN grade_cluster = 'all' AND charter_score "
                    "IS NOT NULL THEN 1 END) AS whole_scored, "
                    "COUNT(CASE WHEN grade_cluster <> 'all' AND charter_score "
                    "IS NULL THEN 1 END) AS band_nulls "
                    "FROM {object} GROUP BY year, district_code, measure) "
                    "WHERE whole_scored > 0 AND band_nulls > 0"
                ),
                "mustBe": 0,
            },
            *(
                _whole_school_range_check(col)
                for col in (
                    "charter_score",
                    "school_comparison_score",
                    "district_comparison_score",
                )
            ),
        ],
        search_aliases={
            "en": [
                "charter vs traditional",
                "charter school performance",
                "charter versus local",
                "comparison zone",
                "charter academic results",
                "CPF scores",
                "do charters outperform",
                "SCSC",
            ],
            "es": [
                "escuelas chárter",
                "chárter frente a tradicionales",
                "desempeño de chárter",
                "comparación académica",
                "resultados de chárter",
                "zona de comparación",
                "escuelas autónomas",
                "rendimiento académico",
            ],
        },
    )


if __name__ == "__main__":
    main()

"""Shared bronze logic for the two FESR-derived topics.

The GOSA Financial Efficiency Star Rating (FESR) downloads — the district
family (rolling-window workbooks, FY2014-FY2025) and the school family
(FY2017-FY2025) — publish two measure families in one source: an ANNUAL
per-pupil-expenditure spending panel (every fiscal year each workbook covers)
and a REPORT-YEAR efficiency evaluation (three-year rolling averages, a PPE
percentile, and the 0.5-step star rating, attached only to each publication's
newest fiscal year). The education §2a restructure (2026-07) split the single
``financial_efficiency_star_rating`` topic into two derived topics that both
read THIS shared bronze source
(``data/bronze/education/gosa/financial_efficiency_star_rating/`` — the bronze
dir keeps the original topic's name, exactly like the
``_certified_personnel_shared`` precedent):

    * ``per_pupil_expenditure`` — the annual spending panel: district rows
      FY2014-FY2025, school rows FY2017-FY2025, with the expenditure /
      enrollment / per-pupil columns.
    * ``financial_efficiency_star_rating`` (same id, slimmed to v2) — the
      report-year rating rows only (district FY2016-FY2019 + FY2024-FY2025,
      school FY2017-FY2019 + FY2024-FY2025) with the rating, the
      rolling-window metrics (district rows every year; the two three-year
      averages also on the 2019/2024/2025 school rows), and
      ``is_non_compliant``.

This module owns the verified bronze processing both topics must agree on —
carried VERBATIM from the merged transform this module was refactored out of
(era detection, per-family reshape, the report-year rolling/rating overlay,
the §4b masks, the per-family fiscal-year overlap merges, the cross-level
union, dedup, and geography nulling). ``build_combined_frame(manifest)``
returns one combined frame containing ALL columns of the former merged topic
(annual panel + report-year overlay + ``is_non_compliant`` +
``ccrpi_single_score`` + ``detail_level``); each derived transform selects its
own rows/columns from it.

Manifest accounting is PASS-THROUGH: every read-loss, file, bronze-count,
masked-value, and filtered-row event recorded here lands on the calling
topic's manifest, so BOTH topics' manifests describe the full shared bronze
processing — including events about columns the calling topic does not keep
(e.g. the district FESR 'Non-Compliant' sentinel mask appears in the
per_pupil_expenditure manifest, and the school placeholder-$0 expenditure
masks appear in the rating topic's manifest). This is intentional: the events
describe shared bronze processing, and each manifest stays an honest record of
what the shared reader did.

``ccrpi_single_score`` is still produced on the combined frame (faithful
shared processing) but is DROPPED by both derived topics — an accepted,
signed-off data loss of the §2a restructure (the annual CCRPI Single Score
belongs to neither the spending panel nor the report-year rating family; CCRPI
scores are served by the dedicated ccrpi_* topics).

Everything below this docstring is the former merged transform's bronze
machinery, unchanged except for renames (STANDARD_COLUMNS ->
COMBINED_COLUMNS, TARGET_TYPES -> COMBINED_TYPES, METRIC_COLUMNS ->
COMBINED_METRIC_COLUMNS), the ``main()`` -> ``build_combined_frame()``
conversion, and the 2026-09 review fixes below. The original
merge/derivation documentation (schema union, federal/state-local split
decisions, per-family value handling, cross-family judgment calls) now lives
in the two derived topics' contracts and this module's function docstrings.

2026-09 review fixes (per_pupil_expenditure Fixes 1-2,
financial_efficiency_star_rating Fixes 1/3) changed the shared processing in
three ledgered ways: ``_merge_school_overlaps`` now restricts each fiscal
year's school-key universe to the keys that fiscal year's OWN publication
lists (later back-window republications only fill NULL cells on those keys;
re-coded restatement keys are dropped and recorded as
``school_code_restated_in_later_publication``); the FY2021 'Non-Compliant'
per-pupil sentinel and the 2017/2018 school FESR sentinels ('.',
'Non-Compliant[ in 20YY]') are recorded as §4b masks; and the 2019/2024
school files' never-mapped rolling columns are recorded as an acknowledged
``read_loss`` entry per file.

A second 2026-09 review round (per_pupil_expenditure Fix 2 /
financial_efficiency_star_rating Fix 3, and financial_efficiency_star_rating
Fix 1) changed no gold bytes: ``_merge_school_overlaps`` now ledgers the
discarded orphan bronze ROWS rather than keys (so every year's ``filtered``
equals ``filtered_explicit``), and the dropped school rolling columns'
``read_loss`` note stated their measured, only-approximate reproducibility
per file instead of claiming exactness.

A third round (financial_efficiency_star_rating Judgment Call 1, confirmed
by the owner; that topic's contract 2.1.0) carries the 2019/2024 school
files' ``PPE_Avg`` / ``SS_Avg`` onto their report-year school frames as
``per_pupil_expenditure_three_year_avg`` / ``ccrpi_three_year_avg``
(``SCHOOL_ROLLING_MAP``): they are the publisher's OWN school rating inputs
and are not reproducible from the sibling topics (the 2019 file restated
FY2017/FY2018; the 2024 file's FY2023/FY2024 single scores are served
nowhere). Only the two ``*_Exp_PPE_Avg`` state-local/federal splits of
``PPE_Avg`` stay dropped and ledgered (``SCHOOL_DROPPED_ROLLING_COLUMNS``).
The per_pupil_expenditure topic never selected these columns, so its gold is
unchanged; only its manifest's ``read_loss`` note moved.

FY2025 refresh (2026-10-24): the two FY2025 workbooks
(``..._fesr_district_2025.xlsx``, ``..._fesr_school_2025.xlsx``; FY2025 =
school year 2024-25) match no earlier signature, so each family gains an
``era_2025`` (district Pattern F: ``District_``-prefixed names with 2-digit
suffixes; school: ``Sch_``-prefixed names) over the contiguous FY23+FY24+FY25
window, and 2025 joins the rating report years at both levels. The FY23/FY24
back-window blocks republish the held values exactly, so the existing overlap
merges leave every earlier fiscal year unchanged; the school file's empty
FY23/FY24 rows for schools new since then fall out under the existing
all-null reason. The district file's new ``District_Excluded_Amt_{yy}``
(FY23-FY25) has no gold column (``excluded_expenditures`` is school-only) and
is ledgered as a dropped-column ``read_loss`` event pending an owner schema
decision (``_record_dropped_district_columns``); the school file's
``*_Exp_PPE_Avg`` split stays dropped as before. The school ``note`` column
only explains missing ratings, so no 2025 school row carries a compliance
status.
"""

import logging
from pathlib import Path
from typing import Callable

import polars as pl

from src.etl.education.gosa import SOURCE_NAME as SOURCE_NAME
from src.etl.education.gosa import SOURCE_URL as SOURCE_URL
from src.utils.readers import (
    extract_year_from_filename,
    list_bronze_files,
    read_bronze_file,
)
from src.utils.transformers import (
    TransformManifest,
    assert_no_natural_key_collisions,
    deduplicate_by_detail_level,
    detect_era_by_columns,
    harmonize_columns,
    null_aggregate_geography,
    validate_output,
)
from src.utils.validators import EDUCATION_DOMAIN_CONFIG

logger = logging.getLogger(__name__)


# =============================================================================
# Configuration
# =============================================================================

# The bronze dir keeps the retired merged topic's name (shared source).
BRONZE_DIR = Path("data/bronze/education/gosa/financial_efficiency_star_rating")

# Fiscal years in which an FESR publication attaches rating/rolling metrics
# (the program paused FY2020-FY2023). The district level starts FY2016, the
# school level FY2017. The slimmed rating topic keeps ONLY these years.
REPORT_YEARS: tuple[int, ...] = (2016, 2017, 2018, 2019, 2024, 2025)
SCHOOL_RATING_REPORT_YEARS: tuple[int, ...] = (2017, 2018, 2019, 2024, 2025)

# Combined-frame column order (all columns of the former merged topic).
# `detail_level` is carried for export splitting and dropped by
# export_to_parquet(). No `demographic` column (no breakdowns).
#
# Block layout: shared key cols, then the shared total/PPE block, then the
# district-only financial split + rolling metrics, then the school-only
# included/excluded split + enrollment share, then the shared rating outcome.
COMBINED_COLUMNS: list[str] = [
    "year",
    "district_code",
    "school_code",
    # --- shared headline financial block (both levels) ---
    "total_expenditures",
    "fte_enrollment",
    "per_pupil_expenditure",
    "federal_per_pupil_expenditure",
    "state_local_per_pupil_expenditure",
    # --- district-only: federal/SL split of total_expenditures ---
    "federal_expenditures",
    "state_local_expenditures",
    # --- school-only: pre-allocation included split + post-allocation total split ---
    "included_expenditures",
    "included_federal_expenditures",
    "included_state_local_expenditures",
    "excluded_expenditures",
    "total_federal_expenditures",
    "total_state_local_expenditures",
    "pct_of_district_enrollment",
    # --- shared annual academic score ---
    "ccrpi_single_score",
    # --- rolling/percentile metrics (report-year rows only; the two averages
    # also on the 2019/2024/2025 school rows, the percentile district-only) ---
    "per_pupil_expenditure_three_year_avg",
    "ccrpi_three_year_avg",
    "per_pupil_expenditure_percentile",
    # --- shared rating outcome ---
    "fesr_star_rating",
    "is_non_compliant",
    # carried through, dropped on export
    "detail_level",
]

COMBINED_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "district_code": pl.Utf8,
    "school_code": pl.Utf8,
    "total_expenditures": pl.Float64,
    "fte_enrollment": pl.Int64,
    "per_pupil_expenditure": pl.Float64,
    "federal_per_pupil_expenditure": pl.Float64,
    "state_local_per_pupil_expenditure": pl.Float64,
    "federal_expenditures": pl.Float64,
    "state_local_expenditures": pl.Float64,
    "included_expenditures": pl.Float64,
    "included_federal_expenditures": pl.Float64,
    "included_state_local_expenditures": pl.Float64,
    "excluded_expenditures": pl.Float64,
    "total_federal_expenditures": pl.Float64,
    "total_state_local_expenditures": pl.Float64,
    "pct_of_district_enrollment": pl.Float64,
    "ccrpi_single_score": pl.Float64,
    "per_pupil_expenditure_three_year_avg": pl.Float64,
    "ccrpi_three_year_avg": pl.Float64,
    "per_pupil_expenditure_percentile": pl.Int64,
    "fesr_star_rating": pl.Float64,
    "is_non_compliant": pl.Boolean,
    "detail_level": pl.Utf8,
}

# Numeric metric columns (manifest stats + NULL-spike checks + collision guard).
# `is_non_compliant` is boolean and excluded from numeric stats.
COMBINED_METRIC_COLUMNS: list[str] = [
    "total_expenditures",
    "fte_enrollment",
    "per_pupil_expenditure",
    "federal_per_pupil_expenditure",
    "state_local_per_pupil_expenditure",
    "federal_expenditures",
    "state_local_expenditures",
    "included_expenditures",
    "included_federal_expenditures",
    "included_state_local_expenditures",
    "excluded_expenditures",
    "total_federal_expenditures",
    "total_state_local_expenditures",
    "pct_of_district_enrollment",
    "ccrpi_single_score",
    "per_pupil_expenditure_three_year_avg",
    "ccrpi_three_year_avg",
    "per_pupil_expenditure_percentile",
    "fesr_star_rating",
]

NATURAL_KEYS: list[str] = ["year", "district_code", "school_code", "detail_level"]

# Columns each family does NOT publish — materialized as typed NULLs so both
# families harmonize to the unioned COMBINED_COLUMNS schema before concat.
DISTRICT_ONLY_COLUMNS: list[str] = [
    "federal_expenditures",
    "state_local_expenditures",
    "per_pupil_expenditure_percentile",
]

# School-level three-year averages (gold column -> bronze header) published
# by the 2019, 2024 and 2025 school files on their report-year rows (the
# 2025 file keeps the same PPE_Avg / SS_Avg headers). Carried since
# the rating topic's 2.1.0 (2026-09 review, Judgment Call 1, owner-confirmed):
# they are the publisher's OWN school rating inputs and are not reproducible
# from the sibling topics — the 2019 file computed them from restated
# FY2017/FY2018 school values the per_pupil_expenditure topic's
# base-publication-wins merge deliberately does not serve (751 of 2,209
# schools' PPE_Avg differ from the served three-year mean by > $0.01, max
# $2,613.60; 42 schools' SS_Avg use single scores that differ from
# ccrpi_scoring_by_component), and the 2024 file's SS_Avg averages
# FY2023/FY2024 school single scores no served topic carries. They start as
# typed NULLs on every school frame (the 2017/2018 files publish no rolling
# averages) and are overlaid by `_school_attach_report_year_metrics` on the
# 2019/2024/2025 report-year frames only.
SCHOOL_ROLLING_MAP: dict[str, str] = {
    "per_pupil_expenditure_three_year_avg": "PPE_Avg",
    "ccrpi_three_year_avg": "SS_Avg",
}
SCHOOL_ROLLING_METRICS: list[str] = list(SCHOOL_ROLLING_MAP)
SCHOOL_ONLY_COLUMNS: list[str] = [
    "included_expenditures",
    "included_federal_expenditures",
    "included_state_local_expenditures",
    "excluded_expenditures",
    "total_federal_expenditures",
    "total_state_local_expenditures",
    "pct_of_district_enrollment",
]


def _null_columns(names: list[str]) -> list[pl.Expr]:
    """Typed-NULL literal expressions for the columns a family does not publish."""
    return [pl.lit(None).cast(COMBINED_TYPES[c]).alias(c) for c in names]


# =============================================================================
# Casting helpers (shared by both families)
# =============================================================================


def _money(col: str) -> pl.Expr:
    """Cast an all-string bronze metric column to Float64 (non-numeric -> NULL)."""
    return pl.col(col).cast(pl.Float64, strict=False)


def _count(col: str) -> pl.Expr:
    """Cast an all-string bronze count column to Int64 via Float64 (e.g. "984.0")."""
    return pl.col(col).cast(pl.Float64, strict=False).cast(pl.Int64, strict=False)


def _num(expr: pl.Expr) -> pl.Expr:
    """Cast an all-string bronze expression to Float64 (non-numeric -> NULL)."""
    return expr.cast(pl.Float64, strict=False)


def _int(expr: pl.Expr) -> pl.Expr:
    """Cast an all-string bronze expression to Int64 via Float64."""
    return expr.cast(pl.Float64, strict=False).cast(pl.Int64, strict=False)


def _append_dropped_column_event(
    manifest: TransformManifest,
    path: Path,
    year: int,
    loss: dict,
    df: pl.DataFrame,
    dropped: list[str],
    note: str,
) -> dict[str, int]:
    """Ledger published-but-unmapped bronze columns as a ``read_loss`` event.

    ``record_read_loss`` is a row-loss no-op for these files (raw ==
    parsed), so the column loss is appended as an explicit, pre-acknowledged
    event (``lost_rows`` 0, ``note`` present) naming the file, the dropped
    columns, and their non-null cell counts. Returns the cell counts.
    """
    non_null_cells = {
        c: int(df.select(_num(pl.col(c)).is_not_null().sum()).item()) for c in dropped
    }
    manifest.read_loss_events.append(
        {
            "year": int(year),
            "file": path.name,
            "raw_rows": int(loss["raw_rows"]),
            "parsed_rows": int(loss["parsed_rows"]),
            "lost_rows": 0,
            "dropped_columns": dropped,
            "dropped_column_non_null_cells": non_null_cells,
            "note": note,
        }
    )
    return non_null_cells


# =============================================================================
# DISTRICT FAMILY — era logic (detail_level "district")
# =============================================================================

# Report years whose workbooks publish rolling averages + percentile + rating.
DISTRICT_RATING_REPORT_YEARS: tuple[int, ...] = (2016, 2017, 2018, 2019, 2024, 2025)

# Non-numeric publisher status in the 2018 FESR column (Talbot County 730).
FESR_NON_COMPLIANT_SENTINELS_DISTRICT: set[str] = {"Non-Compliant"}

# The seven per-fiscal-year financial inputs merged atomically so the federal
# + state_local = total identity stays additive in every gold row.
DISTRICT_FINANCIAL_BLOCK: list[str] = [
    "total_expenditures",
    "federal_expenditures",
    "state_local_expenditures",
    "fte_enrollment",
    "per_pupil_expenditure",
    "federal_per_pupil_expenditure",
    "state_local_per_pupil_expenditure",
]
DISTRICT_PER_YEAR_METRICS: list[str] = DISTRICT_FINANCIAL_BLOCK + ["ccrpi_single_score"]
# Report-level metrics attached only to the report-year row (C-1-renamed).
DISTRICT_ROLLING_METRICS: list[str] = [
    "per_pupil_expenditure_three_year_avg",
    "ccrpi_three_year_avg",
    "per_pupil_expenditure_percentile",
    "fesr_star_rating",
]

# Rolling/rating bronze headers: 2016-2018 use upper-case AVG/PCTL;
# 2019/2024/2025 use mixed-case Avg/pctl. (FESR header is constant.)
DISTRICT_ROLLING_MAP_UPPER: dict[str, str] = {
    "per_pupil_expenditure_three_year_avg": "PPE_AVG",
    "ccrpi_three_year_avg": "SS_AVG",
    "per_pupil_expenditure_percentile": "PPE_PCTL",
    "fesr_star_rating": "FESR",
}
DISTRICT_ROLLING_MAP_MIXED: dict[str, str] = {
    "per_pupil_expenditure_three_year_avg": "PPE_Avg",
    "ccrpi_three_year_avg": "SS_Avg",
    "per_pupil_expenditure_percentile": "PPE_pctl",
    "fesr_star_rating": "FESR",
}


def _district_pattern_a_map(fy: int) -> dict[str, str | None]:
    """2016 workbook: 4-digit suffixes, no federal/state-local breakdown."""
    return {
        "total_expenditures": f"Expenditures_{fy}",
        "federal_expenditures": None,
        "state_local_expenditures": None,
        "fte_enrollment": f"FTE_{fy}",
        "per_pupil_expenditure": f"PPE_{fy}",
        "federal_per_pupil_expenditure": None,
        "state_local_per_pupil_expenditure": None,
        "ccrpi_single_score": f"SingleScore_{fy}",
    }


def _district_pattern_b_map(fy: int) -> dict[str, str | None]:
    """2017-2018 workbooks: 4-digit suffixes with Federal_Exp_*/State_Local_Exp_*."""
    return {
        "total_expenditures": f"Expenditures_{fy}",
        "federal_expenditures": f"Federal_Exp_{fy}",
        "state_local_expenditures": f"State_Local_Exp_{fy}",
        "fte_enrollment": f"FTE_{fy}",
        "per_pupil_expenditure": f"PPE_{fy}",
        "federal_per_pupil_expenditure": f"Federal_Exp_PPE_{fy}",
        "state_local_per_pupil_expenditure": f"State_Local_Exp_PPE_{fy}",
        "ccrpi_single_score": f"SingleScore_{fy}",
    }


def _district_pattern_c_map(fy: int) -> dict[str, str | None]:
    """2019/2024 workbooks: 2-digit suffixes, School_Amt_*/k12_enrollment_* naming."""
    yy = f"{fy % 100:02d}"
    return {
        "total_expenditures": f"School_Amt_{yy}",
        "federal_expenditures": f"Federal_Amt_{yy}",
        "state_local_expenditures": f"State_Local_Amt_{yy}",
        "fte_enrollment": f"k12_enrollment_{yy}",
        "per_pupil_expenditure": f"PPE_{yy}",
        "federal_per_pupil_expenditure": f"Federal_PPE_{yy}",
        "state_local_per_pupil_expenditure": f"State_Local_PPE_{yy}",
        "ccrpi_single_score": f"SingleScore_{fy}",
    }


def _district_pattern_d_map(
    total_prefix: str,
) -> Callable[[int], dict[str, str | None]]:
    """2020-2023 workbooks: single-year PPE inputs, no score/rating columns."""

    def _map(fy: int) -> dict[str, str | None]:
        yy = f"{fy % 100:02d}"
        return {
            "total_expenditures": f"{total_prefix}_{yy}",
            "federal_expenditures": f"Federal_Amt_{yy}",
            "state_local_expenditures": f"State_Local_Amt_{yy}",
            "fte_enrollment": f"k12_enrollment_{yy}",
            "per_pupil_expenditure": f"PPE_{yy}",
            "federal_per_pupil_expenditure": f"PPE_Fed_{yy}",
            "state_local_per_pupil_expenditure": f"PPE_SL_{yy}",
            "ccrpi_single_score": None,
        }

    return _map


def _district_pattern_f_map(fy: int) -> dict[str, str | None]:
    """2025 workbook: `District_`-prefixed names, 2-digit suffixes everywhere.

    Same quantities as Pattern C (the FY23/FY24 blocks republish the 2023 and
    2024 files' values exactly), renamed; the single score drops its 4-digit
    suffix. The block's new `District_Excluded_Amt_{yy}` has no gold column
    and is ledgered instead (`DISTRICT_DROPPED_COLUMNS`).
    """
    yy = f"{fy % 100:02d}"
    return {
        "total_expenditures": f"District_Amt_{yy}",
        "federal_expenditures": f"District_Federal_Amt_{yy}",
        "state_local_expenditures": f"District_State_Local_Amt_{yy}",
        "fte_enrollment": f"District_K12_Enrollment_{yy}",
        "per_pupil_expenditure": f"District_PPE_{yy}",
        "federal_per_pupil_expenditure": f"District_Federal_PPE_{yy}",
        "state_local_per_pupil_expenditure": f"District_State_Local_PPE_{yy}",
        "ccrpi_single_score": f"District_SingleScore_{yy}",
    }


DISTRICT_ERA_SPECS: dict[str, dict] = {
    "era_2016": {
        "report_year": 2016,
        "id_col": "System ID",
        "fiscal_years": (2014, 2015, 2016),
        "per_year_map": _district_pattern_a_map,
        "rolling_map": DISTRICT_ROLLING_MAP_UPPER,
    },
    "era_2017": {
        "report_year": 2017,
        "id_col": "systemid",
        "fiscal_years": (2015, 2016, 2017),
        "per_year_map": _district_pattern_b_map,
        "rolling_map": DISTRICT_ROLLING_MAP_UPPER,
    },
    "era_2018": {
        "report_year": 2018,
        "id_col": "systemid",
        "fiscal_years": (2016, 2017, 2018),
        "per_year_map": _district_pattern_b_map,
        "rolling_map": DISTRICT_ROLLING_MAP_UPPER,
    },
    "era_2019": {
        "report_year": 2019,
        "id_col": "SystemId",
        "fiscal_years": (2017, 2018, 2019),
        "per_year_map": _district_pattern_c_map,
        "rolling_map": DISTRICT_ROLLING_MAP_MIXED,
    },
    "era_2020": {
        "report_year": 2020,
        "id_col": "SystemID",
        "fiscal_years": (2020,),
        "per_year_map": _district_pattern_d_map("School_Amt"),
        "rolling_map": None,
    },
    "era_2021": {
        "report_year": 2021,
        "id_col": "SystemID",
        "fiscal_years": (2021,),
        "per_year_map": _district_pattern_d_map("School_Amt"),
        "rolling_map": None,
    },
    "era_2022": {
        "report_year": 2022,
        "id_col": "DISTRICT_ID",
        "fiscal_years": (2022,),
        "per_year_map": _district_pattern_d_map("amount"),
        "rolling_map": None,
    },
    "era_2023": {
        "report_year": 2023,
        "id_col": "DISTRICT_ID",
        "fiscal_years": (2023,),
        "per_year_map": _district_pattern_d_map("amount"),
        "rolling_map": None,
    },
    "era_2024": {
        "report_year": 2024,
        "id_col": "system_id",
        "fiscal_years": (2019, 2023, 2024),
        "per_year_map": _district_pattern_c_map,
        "rolling_map": DISTRICT_ROLLING_MAP_MIXED,
    },
    "era_2025": {
        "report_year": 2025,
        "id_col": "system_id",
        "fiscal_years": (2023, 2024, 2025),
        "per_year_map": _district_pattern_f_map,
        "rolling_map": DISTRICT_ROLLING_MAP_MIXED,
        # Published, required, never mapped; ledgered by
        # `_record_dropped_district_columns` (see DISTRICT_DROPPED_NOTE).
        "dropped_columns": [f"District_Excluded_Amt_{yy}" for yy in ("23", "24", "25")],
    },
}

# Why the 2025 workbook's District_Excluded_Amt_{yy} (FY23-FY25) is not
# carried: it is the first district-level excluded-expenditure figure in any
# district file, and it is NOT the district total of the school
# `excluded_expenditures` (FY25: the district's schools' excluded amounts
# cover a median ~7% of it; it is a median 2.88x District_Amt_25), so
# folding it into that school-only column (NULL on district rows, enforced by
# a per_pupil_expenditure quality check) would mix two quantities. Carrying
# it (preferably in a new district-only column) is an owner schema decision,
# so the loss is ledgered on the manifest instead of silently ignored.
DISTRICT_DROPPED_NOTE = (
    "no rows lost; the district excluded-expenditure columns "
    "(District_Excluded_Amt_{yy}, FY2023-FY2025, first published by the 2025 "
    "district workbook) are not carried by either derived topic pending an "
    "owner schema decision: no earlier district file publishes the figure, "
    "and it is not the district total of the school excluded_expenditures "
    "(FY2025: summed school excluded amounts cover a median ~7% of it; it is "
    "a median 2.88x the district's included expenditures), so it does not "
    "fit the school-only excluded_expenditures column. Options: a new "
    "district-only column (per_pupil_expenditure minor contract bump), or "
    "leave it unserved"
)

DISTRICT_ERA_SIGNATURES: dict[str, list[str]] = {
    "era_2025": ["system_id", "District_Amt_25"],
    "era_2024": ["system_id", "School_Amt_24"],
    "era_2023": ["DISTRICT_ID", "amount_23"],
    "era_2022": ["DISTRICT_ID", "amount_22"],
    "era_2021": ["SystemID", "School_Amt_21"],
    "era_2020": ["SystemID", "School_Amt_20"],
    "era_2019": ["SystemId", "School_Amt_19"],
    "era_2018": ["systemid", "Expenditures_2018"],
    "era_2017": ["systemid", "Expenditures_2015"],
    "era_2016": ["System ID", "Expenditures_2014"],
}


def _district_require_columns(
    df: pl.DataFrame, required: list[str], label: str
) -> None:
    """Raise if any expected bronze column is absent (rename-coverage guard)."""
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(
            f"{label}: expected bronze column(s) missing: {missing}. "
            f"Present: {df.columns}"
        )


def _record_dropped_district_columns(
    manifest: TransformManifest,
    path: Path,
    year: int,
    loss: dict,
    df: pl.DataFrame,
    dropped: list[str],
) -> None:
    """Ledger a district era's ``dropped_columns`` (no-op when it has none).

    Currently only the 2025 workbook's ``District_Excluded_Amt_{yy}``; the
    event's note (``DISTRICT_DROPPED_NOTE``) states why and the two options
    the owner has for carrying it.
    """
    if not dropped:
        return
    non_null_cells = _append_dropped_column_event(
        manifest, path, year, loss, df, dropped, DISTRICT_DROPPED_NOTE
    )
    logger.info(
        "%s: ledgered unmapped district column(s) %s (non-null cells %s)",
        path.name,
        dropped,
        non_null_cells,
    )


def _district_build_year_frame(
    df: pl.DataFrame,
    fiscal_year: int,
    report_year: int,
    mapping: dict[str, str | None],
) -> pl.DataFrame:
    """Build the long-format MERGED-schema frame for one district fiscal year.

    School-only columns are emitted as typed NULLs (district rows have no
    included/excluded split or enrollment share). Rolling/rating columns +
    is_non_compliant start NULL; _district_attach_rolling overwrites them on
    the report-year frame only. `_report_year` tracks the publishing workbook.
    """
    exprs: list[pl.Expr] = [
        pl.lit(fiscal_year).cast(pl.Int32).alias("year"),
        pl.col("_raw_system_id").cast(pl.Utf8).str.zfill(3).alias("district_code"),
        pl.lit(None).cast(pl.Utf8).alias("school_code"),
        pl.lit("district").alias("detail_level"),
        pl.lit(report_year).cast(pl.Int32).alias("_report_year"),
    ]
    for col in DISTRICT_PER_YEAR_METRICS:
        bronze_col = mapping[col]
        if bronze_col is None:
            exprs.append(pl.lit(None).cast(COMBINED_TYPES[col]).alias(col))
        elif COMBINED_TYPES[col] == pl.Int64:
            exprs.append(_count(bronze_col).alias(col))
        else:
            exprs.append(_money(bronze_col).alias(col))
    for col in DISTRICT_ROLLING_METRICS + ["is_non_compliant"]:
        exprs.append(pl.lit(None).cast(COMBINED_TYPES[col]).alias(col))
    # School-only columns: always NULL on district rows.
    exprs.extend(_null_columns(SCHOOL_ONLY_COLUMNS))
    return df.select(exprs)


def _district_attach_rolling(
    year_frames: list[pl.DataFrame],
    report_year: int,
    df: pl.DataFrame,
    rolling_map: dict[str, str],
    manifest: TransformManifest,
) -> list[pl.DataFrame]:
    """Overwrite the report-year frame's rolling/rating columns with bronze values."""
    raw_fesr = pl.col(rolling_map["fesr_star_rating"]).cast(pl.Utf8)

    n_sentinel = int(
        df.select(
            raw_fesr.is_in(list(FESR_NON_COMPLIANT_SENTINELS_DISTRICT)).sum()
        ).item()
    )
    if n_sentinel:
        manifest.record_masked(
            column="fesr_star_rating",
            count=n_sentinel,
            reason=(
                "bronze FESR='Non-Compliant' publisher status (not a numeric "
                "rating) on a district row — rating NULLed, status preserved "
                "via is_non_compliant=True (Talbot County 730, 2018 report)"
            ),
            years=[report_year],
        )

    rolling = df.select(
        pl.col("_raw_system_id").cast(pl.Utf8).str.zfill(3).alias("district_code"),
        _money(rolling_map["per_pupil_expenditure_three_year_avg"]).alias(
            "per_pupil_expenditure_three_year_avg"
        ),
        _money(rolling_map["ccrpi_three_year_avg"]).alias("ccrpi_three_year_avg"),
        _count(rolling_map["per_pupil_expenditure_percentile"]).alias(
            "per_pupil_expenditure_percentile"
        ),
        _money(rolling_map["fesr_star_rating"]).alias("fesr_star_rating"),
        pl.when(raw_fesr.is_null())
        .then(None)
        .when(raw_fesr.is_in(list(FESR_NON_COMPLIANT_SENTINELS_DISTRICT)))
        .then(True)
        .otherwise(False)
        .cast(pl.Boolean)
        .alias("is_non_compliant"),
    )

    updated: list[pl.DataFrame] = []
    overlay_cols = DISTRICT_ROLLING_METRICS + ["is_non_compliant"]
    for frame in year_frames:
        if int(frame["year"].head(1).item()) != report_year:
            updated.append(frame)
            continue
        merged = (
            frame.drop(overlay_cols)
            .join(rolling, on="district_code", how="left")
            .select(frame.columns)
        )
        updated.append(merged)
    return updated


def _transform_district_file(
    path: Path, manifest: TransformManifest
) -> list[pl.DataFrame]:
    """Read one district workbook, detect its era, unpivot to per-fiscal-year frames."""
    filename_year = extract_year_from_filename(path.name)
    if filename_year is None:
        raise ValueError(f"Cannot extract year from filename: {path.name}")

    df, loss = read_bronze_file(path, return_loss=True)
    manifest.record_read_loss(
        filename_year, path.name, loss["raw_rows"], loss["parsed_rows"]
    )

    # 2018 workbook ships ` FTE_2016 ` / ` FTE_2017 ` headers with stray
    # whitespace — strip every header before era detection and mapping.
    strip_renames = {c: c.strip() for c in df.columns if c != c.strip()}
    if strip_renames:
        logger.info(
            "%s: stripped whitespace from %d column header(s): %s",
            path.name,
            len(strip_renames),
            sorted(strip_renames),
        )
        df = df.rename(strip_renames)

    era = detect_era_by_columns(df, DISTRICT_ERA_SIGNATURES)
    if era is None:
        raise ValueError(
            f"{path.name}: no district era signature matched columns {df.columns}"
        )
    spec = DISTRICT_ERA_SPECS[era]
    if spec["report_year"] != filename_year:
        raise ValueError(
            f"{path.name}: column-detected era {era} disagrees with filename "
            f"year {filename_year}"
        )
    manifest.record_file(path, filename_year, era, df.height, df.columns)
    logger.info(
        "Processing %s as district/%s (report year %d, %d rows)",
        path.name,
        era,
        filename_year,
        df.height,
    )

    # 2023 workbook's constant SCHOOL_YEAR — cross-check then drop.
    if "SCHOOL_YEAR" in df.columns:
        school_years = df["SCHOOL_YEAR"].cast(pl.Utf8).unique().to_list()
        if school_years != [str(filename_year)]:
            raise ValueError(
                f"{path.name}: SCHOOL_YEAR values {school_years} disagree "
                f"with filename year {filename_year}"
            )

    required = [spec["id_col"]]
    structurally_absent: list[str] = []
    for fy in spec["fiscal_years"]:
        for gold_col, bronze_col in spec["per_year_map"](fy).items():
            if bronze_col is None:
                structurally_absent.append(f"{gold_col} (FY{fy})")
            else:
                required.append(bronze_col)
    if spec["rolling_map"] is not None:
        required.extend(spec["rolling_map"].values())
    # Ledgered-but-unmapped columns are required too, so the dropped-column
    # ledger can never name a header the file does not carry.
    required.extend(spec.get("dropped_columns", []))
    _district_require_columns(df, required, f"district/{era} {path.name}")
    _record_dropped_district_columns(
        manifest, path, filename_year, loss, df, spec.get("dropped_columns", [])
    )
    if structurally_absent:
        logger.info(
            "%s: structurally absent in bronze (emitted as NULL): %s",
            path.name,
            structurally_absent,
        )

    df = df.rename({spec["id_col"]: "_raw_system_id"})
    year_frames = [
        _district_build_year_frame(
            df,
            fiscal_year=fy,
            report_year=spec["report_year"],
            mapping=spec["per_year_map"](fy),
        )
        for fy in spec["fiscal_years"]
    ]
    if spec["rolling_map"] is not None:
        year_frames = _district_attach_rolling(
            year_frames,
            report_year=spec["report_year"],
            df=df,
            rolling_map=spec["rolling_map"],
            manifest=manifest,
        )
    else:
        logger.info(
            "%s: Pattern D workbook — no rolling/rating columns (program pause); "
            "rolling metrics + is_non_compliant stay NULL for FY%d.",
            path.name,
            spec["report_year"],
        )
    return year_frames


def _merge_district_overlaps(
    combined: pl.DataFrame, manifest: TransformManifest
) -> pl.DataFrame:
    """Collapse overlapping (year, district_code) district rows via column-wise merge.

    Non-financial columns: report-year-then-newest first-non-null. The seven
    financial-block columns: taken atomically from a row with a complete
    federal+state-local breakdown (then report-year, then newest), keeping
    federal + state_local = total additive in every gold row.
    """
    initial = combined.height
    combined = combined.with_columns(
        (pl.col("year") == pl.col("_report_year")).alias("_is_report_year"),
        (
            pl.col("total_expenditures").is_not_null()
            & pl.col("federal_expenditures").is_not_null()
            & pl.col("state_local_expenditures").is_not_null()
        ).alias("_has_complete_financial_block"),
    )

    main_sorted = combined.sort(
        ["year", "district_code", "_is_report_year", "_report_year"],
        descending=[False, False, True, True],
    )
    block_sorted = combined.sort(
        [
            "year",
            "district_code",
            "_has_complete_financial_block",
            "_is_report_year",
            "_report_year",
        ],
        descending=[False, False, True, True, True],
    )

    merge_cols = [c for c in COMBINED_COLUMNS if c not in ("year", "district_code")]
    non_financial_cols = [c for c in merge_cols if c not in DISTRICT_FINANCIAL_BLOCK]
    main_agg = main_sorted.group_by(["year", "district_code"]).agg(
        [pl.col(c).drop_nulls().first().alias(c) for c in non_financial_cols]
    )
    block_agg = block_sorted.group_by(["year", "district_code"]).agg(
        [pl.col(c).drop_nulls().first().alias(c) for c in DISTRICT_FINANCIAL_BLOCK]
    )
    merged = main_agg.join(block_agg, on=["year", "district_code"], how="inner")

    pre = dict(combined.group_by("year").len().iter_rows())
    post = dict(merged.group_by("year").len().iter_rows())
    for year in sorted(pre):
        removed = pre[year] - post.get(year, 0)
        if removed > 0:
            manifest.record_filtered(
                int(year), int(removed), "district_fiscal_year_overlap_merged"
            )
    logger.info(
        "District fiscal-year overlap merge: %s -> %s rows (%s merged)",
        f"{initial:,}",
        f"{merged.height:,}",
        f"{initial - merged.height:,}",
    )
    return merged.select([c for c in COMBINED_COLUMNS if c != "_report_year"])


# =============================================================================
# SCHOOL FAMILY — era logic (detail_level "school")
# =============================================================================

SCHOOL_ERA_SIGNATURES: dict[str, list[str]] = {
    "era_2025": ["Sch_PPE_25", "Sch_With_CC_25", "Sch_SingleScore_25"],
    "era_2024": ["schoolyear", "single_score_24", "school_ppe_24"],
    "era_2023": ["school_year", "schoolid2", "school_ppe_23"],
    "era_2019": ["singlescore_19", "school_ppe_19", "amount_17", "school_ppe_17"],
    "era_2022": ["included_school_amnt_22", "ppe_22", "fte_enroll_22"],
    "era_2021": ["school_ppe_21", "k12_enrollment_21"],
    "era_2020": ["school_ppe_20", "k12_enrollment_20"],
    "era_2018": ["Included_School_Amt_18", "PPE_18", "FESR"],
    "era_2017": ["Included_School_Amt_17", "PPE_17", "FESR"],
}

SCHOOL_ERA_REPORT_YEAR: dict[str, int] = {
    "era_2017": 2017,
    "era_2018": 2018,
    "era_2019": 2019,
    "era_2020": 2020,
    "era_2021": 2021,
    "era_2022": 2022,
    "era_2023": 2023,
    "era_2024": 2024,
    "era_2025": 2025,
}

# The only `note` text the 2025 school file publishes (on exactly its 63
# unrated rows; the 2024 file carries it on its unrated rows too). It explains
# a missing rating — unlike the 2019 file's non-compliance `note` — so it sets
# no `is_non_compliant` value. `_school_era_2025` stops on any other text.
SCHOOL_MISSING_RATING_NOTE = (
    "This school is missing one or more years of PPE or Single Score data"
)

# 2017/2018 FESR string sentinels that flag non-compliance.
FESR_NON_COMPLIANT_SENTINELS_SCHOOL: set[str] = {
    "Non-Compliant",
    "Non-Compliant in 2017",
    "Non-Compliant in 2018",
}
# 2017/2018 FESR string sentinel for a school listed without a rating.
FESR_UNRATED_SENTINEL_SCHOOL = "."

# The state-local / federal split of the school PPE_Avg, published next to
# it by the 2019, 2024 and 2025 school files and deliberately NOT carried by
# either derived topic (accepted, signed-off loss): the split is no rating
# input, and in 2019/2024 it does not even reconcile to PPE_Avg (2019: 638 of
# 2,220 rows differ from State_Local + Federal by > $0.01, max $2,493.83;
# 2024: 319 of 2,191, max $134.27). The 2025 split DOES reconcile to rounding
# (max $0.02), so for that file the drop rests on the no-rating-input
# rationale alone. The shared reader never maps them;
# `_record_dropped_school_rolling_columns` ledgers the drop on the manifest
# (non-null cell counts per file) so the loss is machine-visible. PPE_Avg and
# SS_Avg themselves are carried (SCHOOL_ROLLING_MAP).
SCHOOL_DROPPED_ROLLING_COLUMNS: list[str] = [
    "State_Local_Exp_PPE_Avg",
    "Federal_Exp_PPE_Avg",
]
# Measured reconciliation of the split against PPE_Avg, per file (2019/2024:
# 2026-09 review; 2025: 2026-10-24 refresh, same float test — |PPE_Avg -
# State_Local - Federal| > 0.01 on the parsed values, so one-cent rounding
# gaps count or not by float noise), carried into each file's read_loss note.
SCHOOL_SPLIT_RECONCILIATION: dict[int, str] = {
    2019: "638 of 2,220 rows differ from PPE_Avg by more than $0.01 (max $2,493.83)",
    2024: "319 of 2,191 rows differ from PPE_Avg by more than $0.01 (max $134.27)",
    2025: (
        "rounded to the cent, 1,549 of 2,239 rows match PPE_Avg exactly, 688 "
        "differ by $0.01 and 2 by $0.02 (max $0.02)"
    ),
}
# Files whose split reconciles to PPE_Avg within cent rounding.
SCHOOL_SPLIT_RECONCILES: frozenset[int] = frozenset({2025})

# Manifest filter reasons of the school key-universe merge.
SCHOOL_OVERLAP_MERGED_REASON = "school_fiscal_year_overlap_merged_first_non_null"
SCHOOL_RESTATED_KEY_REASON = "school_code_restated_in_later_publication"
SCHOOL_ABSENT_KEY_REASON = "all_null_fact_row_dropped_school_absent_from_fiscal_year"

# Per-fiscal-year metrics every school era maps from bronze (fesr_star_rating /
# is_non_compliant are report-year-only and attached separately).
SCHOOL_PER_YEAR_METRICS: list[str] = [
    "included_expenditures",
    "included_federal_expenditures",
    "included_state_local_expenditures",
    "excluded_expenditures",
    "total_expenditures",
    "total_federal_expenditures",
    "total_state_local_expenditures",
    "fte_enrollment",
    "pct_of_district_enrollment",
    "per_pupil_expenditure",
    "federal_per_pupil_expenditure",
    "state_local_per_pupil_expenditure",
    "ccrpi_single_score",
]


def _zfill3(expr: pl.Expr) -> pl.Expr:
    return expr.cast(pl.Utf8).str.zfill(3)


def _zfill4(expr: pl.Expr) -> pl.Expr:
    return expr.cast(pl.Utf8).str.zfill(4)


def _school_prepare_ids(
    df: pl.DataFrame, district_col: str, school_col: str
) -> pl.DataFrame:
    """Attach `_raw_district_code` (zfill3) and `_raw_school_code` (zfill4)."""
    return df.with_columns(
        _zfill3(pl.col(district_col)).alias("_raw_district_code"),
        _zfill4(pl.col(school_col)).alias("_raw_school_code"),
    )


def _school_build_year_frame(
    df: pl.DataFrame,
    fiscal_year: int,
    report_year: int,
    mapping: dict[str, str | None],
) -> pl.DataFrame:
    """Build the long-format MERGED-schema frame for one school fiscal year.

    District-only columns are emitted as typed NULLs. fesr_star_rating /
    is_non_compliant and the two school three-year averages start NULL here;
    the caller overlays them via `_school_attach_report_year_metrics` on the
    appropriate frames (the averages on the 2019/2024/2025 report-year frames
    only).
    """
    missing = [
        bronze for bronze in mapping.values() if bronze and bronze not in df.columns
    ]
    if missing:
        raise ValueError(
            f"FY{fiscal_year} (report {report_year}): mapped bronze columns "
            f"missing from file: {missing}. Present: {df.columns}"
        )

    exprs: list[pl.Expr] = [
        pl.lit(fiscal_year).cast(pl.Int32).alias("year"),
        pl.col("_raw_district_code").alias("district_code"),
        pl.col("_raw_school_code").alias("school_code"),
        pl.lit(report_year).cast(pl.Int32).alias("_report_year"),
    ]
    absent: list[str] = []
    for col in SCHOOL_PER_YEAR_METRICS:
        bronze_col = mapping.get(col)
        target_dtype = COMBINED_TYPES[col]
        if bronze_col is None:
            absent.append(col)
            exprs.append(pl.lit(None).cast(target_dtype).alias(col))
        elif target_dtype == pl.Int64:
            exprs.append(_int(pl.col(bronze_col)).alias(col))
        else:
            exprs.append(_num(pl.col(bronze_col)).alias(col))
    if absent:
        logger.info(
            "FY%d (report %d): metrics not published by this era -> NULL: %s",
            fiscal_year,
            report_year,
            absent,
        )

    exprs.append(pl.lit(None).cast(pl.Float64).alias("fesr_star_rating"))
    exprs.append(pl.lit(None).cast(pl.Boolean).alias("is_non_compliant"))
    exprs.append(pl.lit("school").alias("detail_level"))
    # District-only columns: always NULL on school rows. The two three-year
    # averages start NULL too; the 2019/2024/2025 eras overlay them on their
    # report-year frame.
    exprs.extend(_null_columns(DISTRICT_ONLY_COLUMNS + SCHOOL_ROLLING_METRICS))
    return df.select(exprs)


def _record_school_fesr_sentinel_masks(
    df: pl.DataFrame,
    raw_fesr: pl.Expr,
    report_year: int,
    manifest: TransformManifest,
) -> None:
    """Ledger the string-FESR cells the numeric cast NULLs, per sentinel class.

    Mirrors ``_district_attach_rolling``: one ``masked_values`` event for the
    ``'.'`` listed-without-rating sentinel and one for the
    ``'Non-Compliant[ in 20YY]'`` publisher statuses, so the per-class counts
    the rating contract quotes (103 / 127 unrated) are machine-checkable. Any
    other non-numeric value is an unclassified publisher status that would
    otherwise be NULLed silently — it stops the pipeline instead.
    """
    non_numeric = raw_fesr.is_not_null() & _num(raw_fesr).is_null()
    is_unrated = raw_fesr == FESR_UNRATED_SENTINEL_SCHOOL
    is_non_compliant = raw_fesr.is_in(list(FESR_NON_COMPLIANT_SENTINELS_SCHOOL))
    counts = df.select(
        (non_numeric & is_unrated).sum().alias("unrated"),
        (non_numeric & is_non_compliant).sum().alias("non_compliant"),
        non_numeric.sum().alias("total"),
    ).row(0, named=True)
    n_other = (
        int(counts["total"]) - int(counts["unrated"]) - int(counts["non_compliant"])
    )
    if n_other:
        unexpected = (
            df.filter(non_numeric & ~is_unrated & ~is_non_compliant)
            .select(raw_fesr.alias("FESR"))
            .unique()["FESR"]
            .to_list()
        )
        raise ValueError(
            f"{report_year} school file: {n_other} FESR value(s) are neither "
            f"numeric nor a known sentinel — classify before masking: {unexpected}"
        )
    manifest.record_masked(
        column="fesr_star_rating",
        count=int(counts["unrated"]),
        reason=(
            f"bronze FESR='.' listed-without-rating sentinel on a school row "
            f"({report_year} school file) — rating NULLed, is_non_compliant=False "
            f"(the publisher processed the school without issuing a rating)"
        ),
        years=[report_year],
    )
    manifest.record_masked(
        column="fesr_star_rating",
        count=int(counts["non_compliant"]),
        reason=(
            f"bronze FESR 'Non-Compliant[ in 20YY]' publisher status on a school "
            f"row ({report_year} school file) — rating NULLed, status preserved "
            f"via is_non_compliant=True"
        ),
        years=[report_year],
    )


def _school_attach_report_year_metrics(
    year_frames: list[pl.DataFrame],
    report_year: int,
    df: pl.DataFrame,
    fesr_col: str,
    fesr_is_string: bool,
    manifest: TransformManifest,
    rolling_map: dict[str, str] | None = None,
) -> list[pl.DataFrame]:
    """Overlay fesr_star_rating + is_non_compliant onto the right school frame(s).

    String-FESR eras (2017/2018) publish non-numeric publisher statuses in
    the rating column; those cells are NULLed by the numeric cast and
    recorded on ``manifest`` as §4b masks per sentinel class (see
    ``_record_school_fesr_sentinel_masks``). Numeric eras record nothing.

    ``rolling_map`` (gold column -> bronze header; the 2019/2024/2025 eras pass
    ``SCHOOL_ROLLING_MAP``) additionally overlays the file's school-level
    three-year averages onto the REPORT-YEAR frame only — never onto the
    back-window frames, whose rolling cells stay NULL.
    """
    rolling_map = rolling_map or {}
    missing = [b for b in rolling_map.values() if b not in df.columns]
    if missing:
        raise ValueError(
            f"{report_year} school file: rolling columns missing from file: "
            f"{missing}. Present: {df.columns}"
        )
    rolling_exprs = [_money(bronze).alias(gold) for gold, bronze in rolling_map.items()]

    if fesr_is_string:
        raw_fesr = pl.col(fesr_col)
        _record_school_fesr_sentinel_masks(df, raw_fesr, report_year, manifest)
        sentinel_year_map: dict[str, int] = {
            "Non-Compliant": report_year,
            "Non-Compliant in 2017": 2017,
            "Non-Compliant in 2018": 2018,
        }
        flag_year_expr = pl.lit(None).cast(pl.Int32)
        for sentinel, fy in sentinel_year_map.items():
            flag_year_expr = (
                pl.when(raw_fesr == sentinel)
                .then(pl.lit(fy).cast(pl.Int32))
                .otherwise(flag_year_expr)
            )
        overlay = df.select(
            pl.col("_raw_district_code").alias("district_code"),
            pl.col("_raw_school_code").alias("school_code"),
            _num(raw_fesr).alias("fesr_star_rating"),
            pl.when(raw_fesr.is_null())
            .then(None)
            .when(raw_fesr.is_in(list(FESR_NON_COMPLIANT_SENTINELS_SCHOOL)))
            .then(True)
            .otherwise(False)
            .cast(pl.Boolean)
            .alias("is_non_compliant"),
            *rolling_exprs,
            flag_year_expr.alias("_flag_year"),
        )
    else:
        overlay = df.select(
            pl.col("_raw_district_code").alias("district_code"),
            pl.col("_raw_school_code").alias("school_code"),
            _num(pl.col(fesr_col)).alias("fesr_star_rating"),
            pl.lit(None).cast(pl.Boolean).alias("is_non_compliant"),
            *rolling_exprs,
            pl.lit(None).cast(pl.Int32).alias("_flag_year"),
        )

    report_year_overlay = overlay.drop("_flag_year")
    overlay_cols = ["fesr_star_rating", "is_non_compliant", *rolling_map]

    routed_overlays: dict[int, pl.DataFrame] = {}
    if fesr_is_string:
        frame_years = {int(f["year"].head(1).item()) for f in year_frames}
        for fy in frame_years - {report_year}:
            sub = overlay.filter(pl.col("_flag_year") == fy).select(
                "district_code",
                "school_code",
                pl.col("is_non_compliant").alias("_routed_flag"),
            )
            if sub.height:
                routed_overlays[fy] = sub

    updated: list[pl.DataFrame] = []
    for frame in year_frames:
        fy = int(frame["year"].head(1).item())
        if fy == report_year:
            merged = (
                frame.drop(overlay_cols)
                .join(
                    report_year_overlay, on=["district_code", "school_code"], how="left"
                )
                .select(frame.columns)
            )
            updated.append(merged)
        elif fy in routed_overlays:
            merged = (
                frame.join(
                    routed_overlays[fy], on=["district_code", "school_code"], how="left"
                )
                .with_columns(
                    pl.coalesce("_routed_flag", "is_non_compliant").alias(
                        "is_non_compliant"
                    )
                )
                .select(frame.columns)
            )
            updated.append(merged)
        else:
            updated.append(frame)
    return updated


def _school_null_placeholder_zero_amounts(
    df: pl.DataFrame,
    fiscal_year: int,
    report_year: int,
    fesr_col: str,
    amt_cols: dict[str, str],
    fte_col: str | None,
    ppe_col: str,
    manifest: TransformManifest,
) -> pl.DataFrame:
    """§4b mask: NULL zero-dollar placeholders on unreported school observations."""
    fy_sentinels = [f"Non-Compliant in {fiscal_year}", "Non-Compliant"]

    ppe_null = _num(pl.col(ppe_col)).is_null()
    sentinel_for_fy = pl.col(fesr_col).is_in(fy_sentinels)
    if fte_col is not None:
        fte_null = _num(pl.col(fte_col)).is_null()
        placeholder = (fte_null & ppe_null) | (sentinel_for_fy & ppe_null)
    else:
        placeholder = sentinel_for_fy & ppe_null

    for gold_col, amt_col in amt_cols.items():
        mask = placeholder & (_num(pl.col(amt_col)) == 0)
        count = df.select(mask.sum().alias("n")).item()
        if count:
            manifest.record_masked(
                column=gold_col,
                count=int(count),
                reason=(
                    f"placeholder $0 in bronze '{amt_col}' ({report_year} "
                    f"file) on unreported/non-compliant FY{fiscal_year} school "
                    f"rows (FTE+PPE NULL or non-compliance sentinel with NULL "
                    f"PPE) — §4b NULLed"
                ),
                years=[fiscal_year],
            )
        df = df.with_columns(
            pl.when(mask).then(None).otherwise(pl.col(amt_col)).alias(amt_col)
        )
    return df


def _warn_negative_amounts(df: pl.DataFrame, label: str) -> None:
    """Log preserved negative dollar values (§4b extreme-but-conceivable)."""
    negative_cols = [
        "included_expenditures",
        "excluded_expenditures",
        "total_expenditures",
        "per_pupil_expenditure",
    ]
    for col in negative_cols:
        neg = df.filter(pl.col(col) < 0)
        if neg.height:
            logger.warning(
                "%s: %d negative %s value(s) preserved per §4b. Sample: %s",
                label,
                neg.height,
                col,
                neg.select("year", "district_code", "school_code", col)
                .head(3)
                .to_dicts(),
            )


def _school_era_2017(
    df: pl.DataFrame, manifest: TransformManifest
) -> list[pl.DataFrame]:
    """School era 2017: FY17 block, PascalCase ids, string FESR with sentinels."""
    df = _school_prepare_ids(df, "SystemId", "SchoolId")
    df = _school_null_placeholder_zero_amounts(
        df,
        fiscal_year=2017,
        report_year=2017,
        fesr_col="FESR",
        amt_cols={
            "included_expenditures": "Included_School_Amt_17",
            "included_federal_expenditures": "Included_Federal_Amt_17",
            "included_state_local_expenditures": "Included_State_Local_Amt_17",
            "excluded_expenditures": "Excluded_School_Amt_17",
            "total_expenditures": "Total_Amt_17",
            "total_federal_expenditures": "Total_Federal_Amt_17",
            "total_state_local_expenditures": "Total_State_Local_Amt_17",
        },
        fte_col=None,
        ppe_col="PPE_17",
        manifest=manifest,
    )
    frames = [
        _school_build_year_frame(
            df,
            fiscal_year=2017,
            report_year=2017,
            mapping={
                "included_expenditures": "Included_School_Amt_17",
                "included_federal_expenditures": "Included_Federal_Amt_17",
                "included_state_local_expenditures": "Included_State_Local_Amt_17",
                "excluded_expenditures": "Excluded_School_Amt_17",
                "total_expenditures": "Total_Amt_17",
                "total_federal_expenditures": "Total_Federal_Amt_17",
                "total_state_local_expenditures": "Total_State_Local_Amt_17",
                "fte_enrollment": "FTE_enroll_17",
                "pct_of_district_enrollment": "enroll_pct_17",
                "per_pupil_expenditure": "PPE_17",
                "federal_per_pupil_expenditure": "Federal_PPE_17",
                "state_local_per_pupil_expenditure": "State_Local_PPE_17",
                "ccrpi_single_score": None,
            },
        )
    ]
    return _school_attach_report_year_metrics(
        frames,
        report_year=2017,
        df=df,
        fesr_col="FESR",
        fesr_is_string=True,
        manifest=manifest,
    )


def _school_era_2018(
    df: pl.DataFrame, manifest: TransformManifest
) -> list[pl.DataFrame]:
    """School era 2018: FY17+FY18 blocks; FESR string with year-named sentinels."""
    df = _school_prepare_ids(df, "SystemId", "SchoolId")
    for fy in (2017, 2018):
        yy = f"{fy % 100:02d}"
        df = _school_null_placeholder_zero_amounts(
            df,
            fiscal_year=fy,
            report_year=2018,
            fesr_col="FESR",
            amt_cols={
                "included_expenditures": f"Included_School_Amt_{yy}",
                "included_federal_expenditures": f"Included_Federal_Amt_{yy}",
                "included_state_local_expenditures": f"Included_State_Local_Amt_{yy}",
                "excluded_expenditures": f"Excluded_School_Amt_{yy}",
                "total_expenditures": f"Total_Amt_{yy}",
                "total_federal_expenditures": f"Total_Federal_Amt_{yy}",
                "total_state_local_expenditures": f"Total_State_Local_Amt_{yy}",
            },
            fte_col=f"FTE_enroll_{yy}",
            ppe_col=f"PPE_{yy}",
            manifest=manifest,
        )
    frames = [
        _school_build_year_frame(
            df,
            fiscal_year=fy,
            report_year=2018,
            mapping={
                "included_expenditures": f"Included_School_Amt_{yy}",
                "included_federal_expenditures": f"Included_Federal_Amt_{yy}",
                "included_state_local_expenditures": f"Included_State_Local_Amt_{yy}",
                "excluded_expenditures": f"Excluded_School_Amt_{yy}",
                "total_expenditures": f"Total_Amt_{yy}",
                "total_federal_expenditures": f"Total_Federal_Amt_{yy}",
                "total_state_local_expenditures": f"Total_State_Local_Amt_{yy}",
                "fte_enrollment": f"FTE_enroll_{yy}",
                "pct_of_district_enrollment": f"enroll_pct_{yy}",
                "per_pupil_expenditure": f"PPE_{yy}",
                "federal_per_pupil_expenditure": f"Federal_PPE_{yy}",
                "state_local_per_pupil_expenditure": f"State_Local_PPE_{yy}",
                "ccrpi_single_score": None,
            },
        )
        for fy, yy in ((2017, "17"), (2018, "18"))
    ]
    return _school_attach_report_year_metrics(
        frames,
        report_year=2018,
        df=df,
        fesr_col="FESR",
        fesr_is_string=True,
        manifest=manifest,
    )


def _school_era_2019(
    df: pl.DataFrame, manifest: TransformManifest
) -> list[pl.DataFrame]:
    """School era 2019: FY17+FY18+FY19 blocks, lowercase ids, numeric FESR + note.

    No §4b masks in this era (unreported cells are NULL in bronze). The
    file's PPE_Avg / SS_Avg are overlaid on the FY2019 frame
    (``SCHOOL_ROLLING_MAP``); its two *_Exp_PPE_Avg splits are ledgered by
    the caller.
    """
    df = _school_prepare_ids(df, "systemid", "schoolid")

    note_overlay = (
        df.select(
            pl.col("_raw_district_code").alias("district_code"),
            pl.col("_raw_school_code").alias("school_code"),
            pl.col("note")
            .str.to_lowercase()
            .str.contains("non-compliant")
            .fill_null(False)
            .alias("_noted"),
        )
        .filter(pl.col("_noted"))
        .drop("_noted")
    )
    if note_overlay.height:
        logger.info(
            "2019 school file: %d school(s) flagged non-compliant via note: %s",
            note_overlay.height,
            note_overlay.to_dicts(),
        )

    frames = []
    for fy in (2017, 2018, 2019):
        yy = f"{fy % 100:02d}"
        frames.append(
            _school_build_year_frame(
                df,
                fiscal_year=fy,
                report_year=2019,
                mapping={
                    "included_expenditures": f"amount_{yy}",
                    "included_federal_expenditures": f"Federal_Amt_{yy}",
                    "included_state_local_expenditures": f"State_Local_Amt_{yy}",
                    "excluded_expenditures": (
                        "excluded_19" if fy == 2019 else f"Excluded_Amt_{yy}"
                    ),
                    "total_expenditures": f"school_with_cc_{yy}",
                    "total_federal_expenditures": f"school_with_cc_fed_{yy}",
                    "total_state_local_expenditures": f"school_with_cc_state_{yy}",
                    "fte_enrollment": f"k12_enrollment_{yy}",
                    "pct_of_district_enrollment": f"enroll_pct_{yy}",
                    "per_pupil_expenditure": f"school_ppe_{yy}",
                    "federal_per_pupil_expenditure": f"school_ppe_fed_{yy}",
                    "state_local_per_pupil_expenditure": f"school_ppe_sl_{yy}",
                    "ccrpi_single_score": f"singlescore_{yy}",
                },
            )
        )
    frames = _school_attach_report_year_metrics(
        frames,
        report_year=2019,
        df=df,
        fesr_col="FESR",
        fesr_is_string=False,
        manifest=manifest,
        rolling_map=SCHOOL_ROLLING_MAP,
    )

    if note_overlay.height == 0:
        return frames
    updated = []
    for frame in frames:
        if int(frame["year"].head(1).item()) != 2019:
            updated.append(frame)
            continue
        updated.append(
            frame.join(
                note_overlay.with_columns(pl.lit(True).alias("_flag")),
                on=["district_code", "school_code"],
                how="left",
            )
            .with_columns(
                pl.coalesce("_flag", "is_non_compliant").alias("is_non_compliant")
            )
            .select(frame.columns)
        )
    return updated


def _school_transform_single_year(
    df: pl.DataFrame,
    fiscal_year: int,
    school_col: str,
    mapping: dict[str, str | None],
) -> list[pl.DataFrame]:
    """Shared body for the PPE-only single-fiscal-year school files (2020-2023)."""
    df = _school_prepare_ids(df, "systemid", school_col)
    return [
        _school_build_year_frame(
            df, fiscal_year=fiscal_year, report_year=fiscal_year, mapping=mapping
        )
    ]


def _school_era_2020(
    df: pl.DataFrame, manifest: TransformManifest
) -> list[pl.DataFrame]:
    """School era 2020: PPE-only; unsuffixed amounts, `weight` share, `_20` PPE."""
    del manifest
    return _school_transform_single_year(
        df,
        fiscal_year=2020,
        school_col="schoolid",
        mapping={
            "included_expenditures": "amount",
            "included_federal_expenditures": "Federal_Amt",
            "included_state_local_expenditures": "State_Local_Amt",
            "excluded_expenditures": "excluded",
            "total_expenditures": "school_with_cc",
            "total_federal_expenditures": "school_with_cc_fed",
            "total_state_local_expenditures": "school_with_cc_state",
            "fte_enrollment": "k12_enrollment_20",
            "pct_of_district_enrollment": "weight",
            "per_pupil_expenditure": "school_ppe_20",
            "federal_per_pupil_expenditure": "school_ppe_fed_20",
            "state_local_per_pupil_expenditure": "school_ppe_sl_20",
            "ccrpi_single_score": None,
        },
    )


def _school_era_2021(
    df: pl.DataFrame, manifest: TransformManifest
) -> list[pl.DataFrame]:
    """School era 2021: like 2020 (`_21` PPE) + one PPE-sentinel non-compliance.

    The literal ``'Non-Compliant'`` publisher status in the three per-pupil
    columns is NULLed by the numeric cast (a §4b publisher-status mask on
    three served metric columns) and recorded on the manifest per gold
    column; the status itself is preserved via ``is_non_compliant=True``.
    """
    ppe_cols: dict[str, str] = {
        "per_pupil_expenditure": "school_ppe_21",
        "federal_per_pupil_expenditure": "school_ppe_fed_21",
        "state_local_per_pupil_expenditure": "school_ppe_sl_21",
    }
    present_ppe_cols = [c for c in ppe_cols.values() if c in df.columns]
    non_compliant_expr = pl.any_horizontal(
        [pl.col(c) == "Non-Compliant" for c in present_ppe_cols]
    )
    overlay = (
        _school_prepare_ids(df, "systemid", "schoolid")
        .select(
            pl.col("_raw_district_code").alias("district_code"),
            pl.col("_raw_school_code").alias("school_code"),
            non_compliant_expr.fill_null(False).alias("_flag"),
        )
        .filter(pl.col("_flag"))
        .with_columns(pl.lit(True).alias("_flag"))
    )
    if overlay.height:
        logger.info(
            "2021 school file: %d school(s) with `Non-Compliant` PPE sentinel: %s",
            overlay.height,
            overlay.select("district_code", "school_code").to_dicts(),
        )
    for gold_col, bronze_col in ppe_cols.items():
        if bronze_col not in df.columns:
            continue
        n_sentinel = int(
            df.select((pl.col(bronze_col) == "Non-Compliant").sum()).item()
        )
        manifest.record_masked(
            column=gold_col,
            count=n_sentinel,
            reason=(
                f"bronze 'Non-Compliant' publisher status in {bronze_col} (2021 "
                f"file; the school_ppe_21 / school_ppe_fed_21 / school_ppe_sl_21 "
                f"trio) — per-pupil value NULLed, status preserved via "
                f"is_non_compliant=True"
            ),
            years=[2021],
        )

    frames = _school_transform_single_year(
        df,
        fiscal_year=2021,
        school_col="schoolid",
        mapping={
            "included_expenditures": "amount",
            "included_federal_expenditures": "Federal_Amt",
            "included_state_local_expenditures": "State_Local_Amt",
            "excluded_expenditures": "excluded",
            "total_expenditures": "school_with_cc",
            "total_federal_expenditures": "school_with_cc_fed",
            "total_state_local_expenditures": "school_with_cc_state",
            "fte_enrollment": "k12_enrollment_21",
            "pct_of_district_enrollment": "weight",
            "per_pupil_expenditure": "school_ppe_21",
            "federal_per_pupil_expenditure": "school_ppe_fed_21",
            "state_local_per_pupil_expenditure": "school_ppe_sl_21",
            "ccrpi_single_score": None,
        },
    )
    if overlay.height == 0:
        return frames
    return [
        frame.join(overlay, on=["district_code", "school_code"], how="left")
        .with_columns(
            pl.coalesce("_flag", "is_non_compliant").alias("is_non_compliant")
        )
        .select(frame.columns)
        for frame in frames
    ]


def _school_era_2022(
    df: pl.DataFrame, manifest: TransformManifest
) -> list[pl.DataFrame]:
    """School era 2022: snake_case naming with bronze typos preserved."""
    del manifest
    return _school_transform_single_year(
        df,
        fiscal_year=2022,
        school_col="schoolid",
        mapping={
            "included_expenditures": "included_school_amnt_22",
            "included_federal_expenditures": "included_fed_amt_22",
            "included_state_local_expenditures": "included_sl_amt_22",
            "excluded_expenditures": "excluded_school_amt_22",
            "total_expenditures": "total_exp_22",
            "total_federal_expenditures": "total_fed_exp_22",
            "total_state_local_expenditures": "total_sl_exp_22",
            "fte_enrollment": "fte_enroll_22",
            "pct_of_district_enrollment": "school_enroll_pct_22",
            "per_pupil_expenditure": "ppe_22",
            "federal_per_pupil_expenditure": "fed_ppe_22",
            "state_local_per_pupil_expenditure": "sl_ppe_22",
            "ccrpi_single_score": None,
        },
    )


def _school_era_2023(
    df: pl.DataFrame, manifest: TransformManifest
) -> list[pl.DataFrame]:
    """School era 2023: hybrid naming; `schoolid2` (zero-padded) is canonical."""
    del manifest
    return _school_transform_single_year(
        df,
        fiscal_year=2023,
        school_col="schoolid2",
        mapping={
            "included_expenditures": "included_school_amnt_23",
            "included_federal_expenditures": "included_fed_amnt_23",
            "included_state_local_expenditures": "included_SL_amnt_23",
            "excluded_expenditures": "excluded_school_amnt_23",
            "total_expenditures": "school_with_cc",
            "total_federal_expenditures": "school_with_cc_fed",
            "total_state_local_expenditures": "school_with_cc_state",
            "fte_enrollment": "k12_enrollment_23",
            "pct_of_district_enrollment": "school_enroll_pct_23",
            "per_pupil_expenditure": "school_ppe_23",
            "federal_per_pupil_expenditure": "school_ppe_fed_23",
            "state_local_per_pupil_expenditure": "school_ppe_sl_23",
            "ccrpi_single_score": None,
        },
    )


def _school_era_2024(
    df: pl.DataFrame, manifest: TransformManifest
) -> list[pl.DataFrame]:
    """School era 2024: FESR resumes; FY19+FY23+FY24 blocks, `weight_{yy}` shares.

    No §4b masks in this era. The file's PPE_Avg / SS_Avg are overlaid on
    the FY2024 frame (``SCHOOL_ROLLING_MAP``); its two *_Exp_PPE_Avg splits
    are ledgered by the caller.
    """
    df = _school_prepare_ids(df, "systemid", "schoolid")
    single_score_cols = {
        2019: "singlescore_19",
        2023: "single_score_23",
        2024: "single_score_24",
    }
    frames = []
    for fy in (2019, 2023, 2024):
        yy = f"{fy % 100:02d}"
        frames.append(
            _school_build_year_frame(
                df,
                fiscal_year=fy,
                report_year=2024,
                mapping={
                    "included_expenditures": f"amount_{yy}",
                    "included_federal_expenditures": f"Federal_Amt_{yy}",
                    "included_state_local_expenditures": f"State_Local_Amt_{yy}",
                    "excluded_expenditures": f"excluded_{yy}",
                    "total_expenditures": f"school_with_cc_{yy}",
                    "total_federal_expenditures": f"school_with_cc_fed_{yy}",
                    "total_state_local_expenditures": f"school_with_cc_state_{yy}",
                    "fte_enrollment": f"k12_enrollment_{yy}",
                    "pct_of_district_enrollment": f"weight_{yy}",
                    "per_pupil_expenditure": f"school_ppe_{yy}",
                    "federal_per_pupil_expenditure": f"school_ppe_fed_{yy}",
                    "state_local_per_pupil_expenditure": f"school_ppe_sl_{yy}",
                    "ccrpi_single_score": single_score_cols[fy],
                },
            )
        )
    return _school_attach_report_year_metrics(
        frames,
        report_year=2024,
        df=df,
        fesr_col="FESR",
        fesr_is_string=False,
        manifest=manifest,
        rolling_map=SCHOOL_ROLLING_MAP,
    )


def _school_era_2025_map(fy: int) -> dict[str, str | None]:
    """2025 workbook: era_2024's columns renamed to `Sch_` CamelCase per block.

    `Sch_Amt` is the pre-allocation included amount (era_2024 `amount_{yy}`);
    `Sch_With_CC` / `Sch_With_Fed_CC` / `Sch_With_State_CC` are the
    post-allocation totals (era_2024 `school_with_cc*_{yy}`); `Sch_Weight` is
    the enrollment share (era_2024 `weight_{yy}`). The single score now sits
    inside each block (`Sch_SingleScore_{yy}`).
    """
    yy = f"{fy % 100:02d}"
    return {
        "included_expenditures": f"Sch_Amt_{yy}",
        "included_federal_expenditures": f"Sch_Federal_Amt_{yy}",
        "included_state_local_expenditures": f"Sch_State_Local_Amt_{yy}",
        "excluded_expenditures": f"Sch_Excluded_{yy}",
        "total_expenditures": f"Sch_With_CC_{yy}",
        "total_federal_expenditures": f"Sch_With_Fed_CC_{yy}",
        "total_state_local_expenditures": f"Sch_With_State_CC_{yy}",
        "fte_enrollment": f"Sch_K12_Enrollment_{yy}",
        "pct_of_district_enrollment": f"Sch_Weight_{yy}",
        "per_pupil_expenditure": f"Sch_PPE_{yy}",
        "federal_per_pupil_expenditure": f"Sch_Federal_PPE_{yy}",
        "state_local_per_pupil_expenditure": f"Sch_State_Local_PPE_{yy}",
        "ccrpi_single_score": f"Sch_SingleScore_{yy}",
    }


def _school_era_2025(
    df: pl.DataFrame, manifest: TransformManifest
) -> list[pl.DataFrame]:
    """School era 2025: contiguous FY23+FY24+FY25 blocks, `Sch_` names, numeric FESR.

    No §4b masks in this era (unreported cells are NULL in bronze; the FY23/
    FY24 blocks of schools new since then are entirely empty and fall out in
    the overlap merge). The file's PPE_Avg / SS_Avg are overlaid on the
    FY2025 frame (``SCHOOL_ROLLING_MAP``); its two *_Exp_PPE_Avg splits are
    ledgered by the caller. The `note` column only explains missing ratings
    (``SCHOOL_MISSING_RATING_NOTE``), so like 2024 the file publishes no
    compliance status and ``is_non_compliant`` stays NULL; any other note
    text stops the pipeline for classification.
    """
    other_notes = (
        df.filter(
            pl.col("note").is_not_null()
            & (pl.col("note").str.strip_chars() != SCHOOL_MISSING_RATING_NOTE)
        )["note"]
        .unique()
        .to_list()
    )
    if other_notes:
        raise ValueError(
            f"2025 school file: unclassified `note` text(s) — decide whether "
            f"they flag non-compliance before ingesting: {other_notes}"
        )
    noted = df.filter(pl.col("note").is_not_null())
    noted_rated = int(noted.select(_num(pl.col("FESR")).is_not_null().sum()).item())
    logger.info(
        "2025 school file: %d row(s) carry the missing-rating note (%d of them "
        "rated); it sets no compliance status",
        noted.height,
        noted_rated,
    )

    df = _school_prepare_ids(df, "system_id", "school_id")
    frames = [
        _school_build_year_frame(
            df, fiscal_year=fy, report_year=2025, mapping=_school_era_2025_map(fy)
        )
        for fy in (2023, 2024, 2025)
    ]
    return _school_attach_report_year_metrics(
        frames,
        report_year=2025,
        df=df,
        fesr_col="FESR",
        fesr_is_string=False,
        manifest=manifest,
        rolling_map=SCHOOL_ROLLING_MAP,
    )


SCHOOL_ERA_HANDLERS = {
    "era_2017": _school_era_2017,
    "era_2018": _school_era_2018,
    "era_2019": _school_era_2019,
    "era_2020": _school_era_2020,
    "era_2021": _school_era_2021,
    "era_2022": _school_era_2022,
    "era_2023": _school_era_2023,
    "era_2024": _school_era_2024,
    "era_2025": _school_era_2025,
}


def _transform_school_file(
    path: Path, manifest: TransformManifest
) -> list[pl.DataFrame]:
    """Read one school workbook, detect its era, and transform it."""
    df, loss = read_bronze_file(path, return_loss=True)

    filename_year = extract_year_from_filename(path.name)
    if filename_year is None:
        raise ValueError(f"Cannot extract year from filename: {path.name}")
    manifest.record_read_loss(
        filename_year, path.name, loss["raw_rows"], loss["parsed_rows"]
    )

    era = detect_era_by_columns(df, SCHOOL_ERA_SIGNATURES)
    if era is None:
        raise ValueError(
            f"{path.name}: no school era signature matched columns {df.columns}"
        )
    if SCHOOL_ERA_REPORT_YEAR[era] != filename_year:
        raise ValueError(
            f"{path.name}: filename year {filename_year} but column signature "
            f"matched {era} — investigate before ingesting"
        )

    manifest.record_file(path, filename_year, era, df.height, df.columns)
    _record_dropped_school_rolling_columns(manifest, path, filename_year, loss, df)

    if df.height == 0:
        logger.warning("%s: bronze file is empty, skipping", path.name)
        return []

    logger.info(
        "Processing %s as school/%s (report year %d, %d rows)",
        path.name,
        era,
        filename_year,
        df.height,
    )
    return SCHOOL_ERA_HANDLERS[era](df, manifest)


def _record_dropped_school_rolling_columns(
    manifest: TransformManifest,
    path: Path,
    year: int,
    loss: dict,
    df: pl.DataFrame,
) -> None:
    """Ledger the school PPE_Avg split columns the shared reader never maps.

    Appends an acknowledged dropped-column ``read_loss`` event
    (``_append_dropped_column_event``) naming the file, the dropped columns
    (``SCHOOL_DROPPED_ROLLING_COLUMNS`` — the two ``*_Exp_PPE_Avg`` splits;
    ``PPE_Avg`` / ``SS_Avg`` are carried), and their non-null cell counts —
    the machine-visible record of the accepted loss the rating topic's
    docstring signs off. The note states the file's measured reconciliation
    (``SCHOOL_SPLIT_RECONCILIATION``): "does not reconcile" for 2019/2024,
    "reconciles to rounding" for the files in ``SCHOOL_SPLIT_RECONCILES``.
    No-op for files that do not publish the columns.
    """
    dropped = [c for c in SCHOOL_DROPPED_ROLLING_COLUMNS if c in df.columns]
    if not dropped:
        return
    measured = SCHOOL_SPLIT_RECONCILIATION.get(
        int(year), "reconciliation not measured for this file"
    )
    if int(year) in SCHOOL_SPLIT_RECONCILES:
        reconciliation = (
            "; in this file it reconciles to PPE_Avg to cent rounding ("
            + measured
            + "), so the drop rests on the no-rating-input rationale alone"
        )
    else:
        reconciliation = " and does not reconcile to PPE_Avg (" + measured + ")"
    non_null_cells = _append_dropped_column_event(
        manifest,
        path,
        year,
        loss,
        df,
        dropped,
        note=(
            "no rows lost; the state-local/federal split of the school "
            "PPE_Avg is deliberately not carried by either derived topic "
            "(accepted, signed-off loss): it is no rating input"
            + reconciliation
            + ". PPE_Avg and SS_Avg themselves are carried on the "
            "financial_efficiency_star_rating topic's school rows"
        ),
    )
    logger.info(
        "%s: dropped never-mapped school PPE_Avg split column(s) %s "
        "(non-null cells %s)",
        path.name,
        dropped,
        non_null_cells,
    )


def _merge_school_overlaps(
    combined: pl.DataFrame, manifest: TransformManifest
) -> pl.DataFrame:
    """Collapse overlapping school publications onto each fiscal year's own keys.

    Each fiscal year's school-key universe is the set of ``(district_code,
    school_code)`` keys that fiscal year's OWN publication lists — the
    earliest report-year file covering it (the Y-named canonical file; for
    every FESR fiscal year that is the file of the same year). Later
    rolling-window republications of the fiscal year are LEFT-JOINED onto
    that universe: on keys the base publication already carries they only
    fill NULL cells (sorted by ``_report_year`` ascending, each column takes
    its first non-null value, so the base publication wins and the verified
    FY2018 mask refill of ``730/0190`` / ``7830618/0618`` from the 2019 file
    is preserved); keys only a later publication carries are DISCARDED
    instead of unioned in. GaDOE re-codes schools between publications and
    restates a back-window year under the new codes, so a union serves both
    the superseded and the restated breakout of the same money within one
    district-year (Baldwin County 605 FY2017: the 2018 file restates FY2017
    under 0300-0303 next to the 2017 file's six schools — +52% dollars).

    Discarded keys are classified once each and their bronze ROWS ledgered
    per fiscal year on ``manifest`` (a key republished by two later files
    counts twice, so ``filtered`` equals ``filtered_explicit``): keys that
    carry any fact under ``school_code_restated_in_later_publication``
    (11 FY2017 + 5 FY2018 keys, including the four per-pupil-only rows the
    2019 file annotates as involved in the FY18 code change); keys with no
    fact at all (schools the later file lists that did not exist in the
    earlier fiscal year) under the existing all-null reason.
    """
    key_cols = ["year", "district_code", "school_code"]
    merge_cols = [c for c in COMBINED_COLUMNS if c not in (*key_cols, "_report_year")]
    fact_cols = COMBINED_METRIC_COLUMNS + ["is_non_compliant"]

    base_report_years = combined.group_by("year").agg(
        pl.col("_report_year").min().alias("_base_report_year")
    )
    base_keys = (
        combined.join(base_report_years, on="year", how="inner")
        .filter(pl.col("_report_year") == pl.col("_base_report_year"))
        .select(key_cols)
        .unique()
    )
    in_universe = combined.join(base_keys, on=key_cols, how="semi")
    orphans = combined.join(base_keys, on=key_cols, how="anti")

    merged = (
        in_universe.sort(key_cols + ["_report_year"])
        .group_by(key_cols)
        .agg([pl.col(c).drop_nulls().first().alias(c) for c in merge_cols])
    )

    pre = dict(in_universe.group_by("year").len().iter_rows())
    post = dict(merged.group_by("year").len().iter_rows())
    total_collapsed = 0
    for year in sorted(pre):
        removed = pre[year] - post.get(year, 0)
        if removed > 0:
            manifest.record_filtered(
                int(year), int(removed), SCHOOL_OVERLAP_MERGED_REASON
            )
            total_collapsed += removed

    orphan_keys = (
        orphans.with_columns(
            pl.any_horizontal([pl.col(c).is_not_null() for c in fact_cols]).alias(
                "_has_fact"
            )
        )
        .group_by(key_cols)
        .agg(pl.col("_has_fact").any().alias("_has_fact"))
    )
    restated = orphan_keys.filter(pl.col("_has_fact")).select(key_cols).sort(key_cols)
    absent = orphan_keys.filter(~pl.col("_has_fact"))
    # Ledger the discarded bronze ROWS, not the classified keys (2026-09
    # review: per_pupil_expenditure Fix 2 / financial_efficiency_star_rating
    # Fix 3). A key is classified once across every later file that carries
    # it, but each such file contributes its own bronze row — 23 FY2017 keys
    # sit in BOTH the 2018 and 2019 files' FY17 back-window blocks — so
    # counting keys left 23 dropped rows with no recorded reason (FY2017
    # filtered 4,869 vs filtered_explicit 4,846). Counting rows keeps
    # ``filtered == filtered_explicit`` in every year.
    orphan_rows = orphans.join(orphan_keys, on=key_cols, how="inner")
    restated_rows = orphan_rows.filter(pl.col("_has_fact"))
    absent_rows = orphan_rows.filter(~pl.col("_has_fact"))
    for year, n in sorted(restated_rows.group_by("year").len().iter_rows()):
        manifest.record_filtered(int(year), int(n), SCHOOL_RESTATED_KEY_REASON)
    for year, n in sorted(absent_rows.group_by("year").len().iter_rows()):
        manifest.record_filtered(int(year), int(n), SCHOOL_ABSENT_KEY_REASON)
    if restated.height:
        logger.warning(
            "Dropped %d restated school key(s) carried only by a later "
            "rolling-window publication (superseded/re-coded breakout of money "
            "the fiscal year's own publication already reports): %s",
            restated.height,
            restated.to_dicts(),
        )
    logger.info(
        "School fiscal-year overlap merge: %s -> %s rows (%s collapsed onto the "
        "base publication's keys; %s restated + %s absent key(s) discarded = "
        "%s + %s bronze rows)",
        f"{combined.height:,}",
        f"{merged.height:,}",
        f"{total_collapsed:,}",
        f"{restated.height:,}",
        f"{absent.height:,}",
        f"{restated_rows.height:,}",
        f"{absent_rows.height:,}",
    )
    return merged.select([c for c in COMBINED_COLUMNS if c != "_report_year"])


# =============================================================================
# Per-file dispatch (route by filename family infix)
# =============================================================================


def transform_file(path: Path, manifest: TransformManifest) -> list[pl.DataFrame]:
    """Dispatch one bronze file to the district or school family transform.

    The merged bronze dir holds both download families; the ``_fesr_district_`` /
    ``_fesr_school_`` infix in the filename selects the per-family reader + era
    logic. Anything else is an unrecognized file and must stop the pipeline.
    """
    name = path.name
    if "_fesr_district_" in name:
        return _transform_district_file(path, manifest)
    if "_fesr_school_" in name:
        return _transform_school_file(path, manifest)
    raise ValueError(
        f"{name}: cannot route — filename carries neither '_fesr_district_' "
        f"nor '_fesr_school_' family infix"
    )


# =============================================================================
# Main pipeline
# =============================================================================


def build_combined_frame(manifest: TransformManifest) -> pl.DataFrame:
    """Read all FESR bronze files into one combined, verified frame.

    Runs the full shared bronze pipeline (both families, all eras): per-file
    reshape + report-year overlay, per-family fiscal-year overlap merges, the
    cross-level union, the collision guard + dedup safety net, and geography
    nulling. Returns the frame with every ``COMBINED_COLUMNS`` column
    (including ``detail_level``); each derived transform selects its own
    rows/columns and does its own manifest gold accounting, export, contract
    emission, and validation.

    All shared manifest events (read loss, files, bronze counts, §4b masks,
    overlap-merge filters, the all-null school-row drop) are recorded on the
    caller's ``manifest`` — see the module docstring for the pass-through
    scoping decision.
    """
    # 1. Read + transform every bronze file from BOTH families, tagging each
    # frame's family so the two per-family overlap merges run independently
    # (district keys on district_code; school keys on district+school).
    extended_cols = COMBINED_COLUMNS + ["_report_year"]
    extended_types = {**COMBINED_TYPES, "_report_year": pl.Int32}

    district_frames: list[pl.DataFrame] = []
    school_frames: list[pl.DataFrame] = []
    for path in list_bronze_files(BRONZE_DIR):
        is_district = "_fesr_district_" in path.name
        for frame in transform_file(path, manifest):
            if frame.height == 0:
                continue
            manifest.record_bronze(int(frame["year"].head(1).item()), frame.height)
            (district_frames if is_district else school_frames).append(frame)
    if not district_frames and not school_frames:
        raise ValueError(f"No bronze data produced any rows under {BRONZE_DIR}")

    # 2. Per-family harmonize + concat + within-publication collision guard +
    # the family-specific overlap merge. Both families harmonize to the SAME
    # unioned schema (each emits the other family's columns as typed NULLs).
    merged_parts: list[pl.DataFrame] = []

    if district_frames:
        district_frames = harmonize_columns(
            district_frames, extended_cols, extended_types
        )
        district = pl.concat(district_frames)
        logger.info("District: combined %d rows (pre-merge)", district.height)
        assert_no_natural_key_collisions(
            district,
            natural_keys=NATURAL_KEYS + ["_report_year"],
            metric_cols=COMBINED_METRIC_COLUMNS,
            label="district within single publication",
        )
        district = _merge_district_overlaps(district, manifest)
        merged_parts.append(district)

    if school_frames:
        school_frames = harmonize_columns(school_frames, extended_cols, extended_types)
        school = pl.concat(school_frames, how="vertical")
        logger.info("School: combined %d rows (pre-merge)", school.height)
        assert_no_natural_key_collisions(
            school,
            natural_keys=NATURAL_KEYS + ["_report_year"],
            metric_cols=COMBINED_METRIC_COLUMNS,
            label="school per-publication",
        )
        school = _merge_school_overlaps(school, manifest)
        # Safety net: drop any fully-null school fact row that survives the
        # key-universe merge (a school its own publication lists with no fact
        # at all). Later-file phantom listings are already discarded and
        # ledgered inside the merge under the same reason.
        fact_cols = COMBINED_METRIC_COLUMNS + ["is_non_compliant"]
        null_rows = school.filter(
            ~pl.any_horizontal([pl.col(c).is_not_null() for c in fact_cols])
        )
        if null_rows.height:
            for year, n in sorted(null_rows.group_by("year").len().iter_rows()):
                manifest.record_filtered(int(year), int(n), SCHOOL_ABSENT_KEY_REASON)
            logger.info(
                "Dropped %s fully-null school fact rows", f"{null_rows.height:,}"
            )
            school = school.filter(
                pl.any_horizontal([pl.col(c).is_not_null() for c in fact_cols])
            )
        merged_parts.append(school)

    # 3. Union the two levels into one fact table. detail_level is part of the
    # natural key and the two families share no (year, district, school) keys
    # (every school row has a non-NULL school_code; every district row NULL),
    # so the union never collides across levels.
    combined = pl.concat(merged_parts) if len(merged_parts) > 1 else merged_parts[0]
    combined = combined.select(COMBINED_COLUMNS)
    logger.info("Unioned %d rows across both detail levels", combined.height)

    assert_no_natural_key_collisions(
        combined, natural_keys=NATURAL_KEYS, metric_cols=COMBINED_METRIC_COLUMNS
    )
    # Tie-break (safety net only): the per-family merges already guarantee one
    # row per natural key; prefer the row with reported spending.
    combined = deduplicate_by_detail_level(
        combined,
        school_keys=["year", "district_code", "school_code"],
        district_keys=["year", "district_code"],
        state_keys=["year"],
        sort_col="per_pupil_expenditure",
    )

    # 4. Geography nulling (shared domain rules). school_code is already NULL on
    # district rows; both keys populated on school rows. No further §4b masks
    # here (district sentinel handled in _district_attach_rolling; school
    # placeholder-zero mask at the era seam; negatives preserved per §4b).
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=EDUCATION_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    _warn_negative_amounts(combined, "combined shared bronze frame")

    # Shared pre-return sanity: required keys are populated on every row.
    # Null-rate spike logging runs per derived topic on its own column subset.
    validate_output(
        combined, required_non_null=["year", "detail_level", "district_code"]
    )
    return combined

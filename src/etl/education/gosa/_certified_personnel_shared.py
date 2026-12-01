"""Shared bronze logic for the three certified-personnel derived topics.

The GOSA Certified Personnel report (CPI submissions; 15 CSVs, school years
2010-11 through 2024-25) publishes a complete long grid of 27 measurements
(`DATA_CATEGORY` x `DATA_SUB_CATEGORY`) per employee group at school /
district / state level. The 27 labels mix three measure families with
different units, so the education §2a restructure (2026-07) retired the
single `certified_personnel` topic and split it into three derived topics
that all read THIS shared bronze source
(`data/bronze/education/gosa/certified_personnel/` — the bronze dir keeps the
retired topic's name, exactly like the `enrollment_by_subgroup_programs`
shared-bronze precedent):

    * `certified_personnel_composition` — the 17 pure headcount labels as
      five mutually exclusive staff-attribute axes (long shape).
    * `certified_personnel_experience` — the 6 `Years Experience` labels
      (5 band headcounts + the mean), wide shape.
    * `certified_personnel_compensation` — the 4 `Positions` labels (FTE
      position count + salary/contract-day averages), wide shape.

This module owns everything the three transforms must agree on: bronze
reading (all-string, era detection, per-file year assertion, a hard stop
on any `DATA_CATEGORY` family outside the known 7), the geography
sentinel translation and zfill, the employee-type recode, and the numeric
cast. Each derived transform filters the combined frame to its bronze
`DATA_CATEGORY` families and applies its own label mapping, recording its
own categorical recodes on its own manifest.

Facts shared by all three topics (verified across the 14 bronze files during
the original authoring; re-verified for the split; re-verified on the 15th
file, 2024-25, on 2026-10-24):

    * Two near-identical eras: Era 1 (2023-2025) adds `#RPT_NAME` (constant
      `CERTIFIED_PERSONNEL`, asserted) and `GRADES_SERVED_DESC` (dropped;
      the 2024-25 file writes the literal `N/A` where earlier files left it
      null, which has no gold effect because the column is never read);
      Era 2 (2011-2022) is the bare 9-column schema.
    * Detail level from the `ALL` sentinels: district col `ALL` -> state
      row; school col `ALL` -> district row; both real -> school row. The
      sentinel becomes NULL BEFORE zfill (zfill would mint a bogus `0ALL`).
    * No suppression in any year: every MEASURE parses to a valid number,
      zeros are real. `suppressed_to_null=False` on all three contracts.
    * The natural key is verified unique in every file; files cover
      disjoint school years.
    * The complete 27-label grid holds for every (year, geography,
      employee_type) cell — so after a family filter, each derived topic
      inherits its own complete sub-grid (17 / 6 / 4 labels). A cell exists
      only for an employee group the entity reports staff in (never one with
      0 FTE or 0 staff): 5,894 of 40,860 school-years and 72 of 3,145
      district-years in gold lack at least one group; state years have all
      three. All three topics carry the same cells.
    * District aggregate rows (`INSTN_NUMBER` = `ALL`) are passed through
      as published. The source omits them for some districts that have
      school rows: 30 of 233 in 2024-25 (29 single-school state charters,
      7-digit 782/783 codes, plus `799` State Schools), 6 in 2017-18 and 2
      in 2018-19 (all single-school charters), none in other years. Each
      derived transform copies a single-school charter's school rows to
      its missing district rows after its own reshape
      (`_charter_district_rows.add_single_school_charter_district_rows`,
      D-9), so the manifest counts the copies in that topic's own rows;
      `799` is never rebuilt. State rows are published in every year.
"""

from __future__ import annotations

import logging
from pathlib import Path

import polars as pl

from src.etl.education.gosa import SOURCE_NAME as SOURCE_NAME
from src.etl.education.gosa import SOURCE_TAGS as SOURCE_TAGS
from src.etl.education.gosa import SOURCE_URL as SOURCE_URL
from src.utils.readers import (
    extract_year_from_filename,
    list_bronze_files,
    parse_school_year,
    read_bronze_file,
)
from src.utils.transformers import TransformManifest, detect_era_by_columns

logger = logging.getLogger(__name__)

BRONZE_DIR = Path("data/bronze/education/gosa/certified_personnel")

# EMPLOYEE_TYPE -> employee_type (snake_case per §10). Shared verbatim by all
# three derived topics.
EMPLOYEE_TYPE_MAP: dict[str, str] = {
    "Administrators": "administrators",
    "PK-12 Teachers": "pk_12_teachers",
    "Support Personnel": "support_personnel",
}

# Era-detection signatures (column presence), most specific first: Era 1
# adds #RPT_NAME + GRADES_SERVED_DESC on top of the common 9-column schema.
_COMMON_COLUMNS = [
    "LONG_SCHOOL_YEAR",
    "SCHOOL_DSTRCT_CD",
    "SCHOOL_DSTRCT_NM",
    "INSTN_NUMBER",
    "INSTN_NAME",
    "DATA_CATEGORY",
    "DATA_SUB_CATEGORY",
    "EMPLOYEE_TYPE",
    "MEASURE",
]
ERA_SIGNATURES: dict[str, list[str]] = {
    "era_1_2023_2025_rpt_name": ["#RPT_NAME", "GRADES_SERVED_DESC", *_COMMON_COLUMNS],
    "era_2_2011_2022_base": _COMMON_COLUMNS,
}

# Bronze aggregate-row sentinel in both geography code columns.
ALL_SENTINEL = "ALL"

# The 7 bronze DATA_CATEGORY families (verified identical in all 15 files).
# Each derived topic keeps only its own families, so a NEW family would be
# silently dropped by all three; fail loudly instead, so a future file's new
# family gets a measure-family decision (§2a) before it reaches gold.
KNOWN_DATA_CATEGORIES: frozenset[str] = frozenset(
    {
        "Certificate Level",
        "Certified Personnel",
        "Gender",
        "Personnel",
        "Positions",
        "Race/Ethnicity",
        "Years Experience",
    }
)

# Columns of the combined frame returned by read_combined_bronze(). The
# bronze DATA_CATEGORY / DATA_SUB_CATEGORY labels are passed through RAW so
# each derived transform applies (and manifests) its own topic-local maps.
COMBINED_COLUMNS: list[str] = [
    "year",
    "district_code",
    "school_code",
    "employee_type",
    "DATA_CATEGORY",
    "DATA_SUB_CATEGORY",
    "measure_value",
    "detail_level",
]


def _transform_file(df: pl.DataFrame, year: int, era: str, label: str) -> pl.DataFrame:
    """One bronze file -> the combined-frame shape (raw measure labels)."""
    # Era 1's report-name column is a verified constant; a new value would
    # mean GOSA repurposed the file — fail loudly, never passthrough.
    if era == "era_1_2023_2025_rpt_name":
        observed = set(df["#RPT_NAME"].unique().to_list())
        if observed != {"CERTIFIED_PERSONNEL"}:
            raise ValueError(
                f"{label}: expected #RPT_NAME == 'CERTIFIED_PERSONNEL' only, "
                f"saw {sorted(observed)}"
            )

    unknown = set(df["DATA_CATEGORY"].unique().to_list()) - KNOWN_DATA_CATEGORIES
    if unknown:
        raise ValueError(
            f"{label}: unknown DATA_CATEGORY families {sorted(unknown, key=str)}; "
            "no derived topic owns them — assign each to a topic (§2a) first"
        )

    return df.select(
        pl.lit(year).cast(pl.Int32).alias("year"),
        # Sentinels -> NULL BEFORE zfill: zfill(4) would turn "ALL" into a
        # bogus "0ALL" code. zfill preserves 7-digit charter district codes
        # and is otherwise a defensive no-op (district codes are 3-char and
        # school codes uniformly 4-char in every file).
        pl.when(pl.col("SCHOOL_DSTRCT_CD") == ALL_SENTINEL)
        .then(None)
        .otherwise(pl.col("SCHOOL_DSTRCT_CD").str.zfill(3))
        .alias("district_code"),
        pl.when(pl.col("INSTN_NUMBER") == ALL_SENTINEL)
        .then(None)
        .otherwise(pl.col("INSTN_NUMBER").str.zfill(4))
        .alias("school_code"),
        pl.col("EMPLOYEE_TYPE")
        .replace_strict(EMPLOYEE_TYPE_MAP, default="99999999")
        .alias("employee_type"),
        pl.col("DATA_CATEGORY"),
        pl.col("DATA_SUB_CATEGORY"),
        # No suppression markers exist in any year (verified), so the
        # strict=False cast is purely defensive against future markers.
        pl.col("MEASURE").cast(pl.Float64, strict=False).alias("measure_value"),
        # Detail level from the ALL sentinels (state rows carry ALL in the
        # district column; district aggregates carry ALL only in the school
        # column — verified: no mixed combinations).
        pl.when(pl.col("SCHOOL_DSTRCT_CD") == ALL_SENTINEL)
        .then(pl.lit("state"))
        .when(pl.col("INSTN_NUMBER") == ALL_SENTINEL)
        .then(pl.lit("district"))
        .otherwise(pl.lit("school"))
        .alias("detail_level"),
    )


def read_combined_bronze(manifest: TransformManifest) -> pl.DataFrame:
    """Read every bronze CSV (15: 2010-11 through 2024-25) into one long
    frame with raw measure labels.

    Records read-loss, per-file metadata, bronze row counts, and the shared
    `employee_type` categorical on the caller's manifest. The caller filters
    to its `DATA_CATEGORY` families, maps its own labels (recording its own
    categorical maps), and drops the raw label columns.
    """
    frames: list[pl.DataFrame] = []
    for path in list_bronze_files(BRONZE_DIR, extensions=[".csv"]):
        # All-string read: preserves zero-padded INSTN_NUMBER, the ALL
        # sentinels, and 7-digit charter codes that schema inference would
        # mis-type or strip.
        df, loss = read_bronze_file(path, infer_schema_length=0, return_loss=True)

        era = detect_era_by_columns(df, ERA_SIGNATURES)
        if era is None:
            raise ValueError(f"{path.name}: no era signature matched {df.columns}")

        # LONG_SCHOOL_YEAR is the authoritative year source (ending calendar
        # year); each file carries exactly one school year — assert it.
        school_years = df["LONG_SCHOOL_YEAR"].drop_nulls().unique().to_list()
        if len(school_years) != 1:
            raise ValueError(
                f"{path.name}: expected a single LONG_SCHOOL_YEAR, saw {school_years}"
            )
        year = parse_school_year(school_years[0])
        filename_year = extract_year_from_filename(path.name)
        if filename_year is not None and filename_year != year:
            logger.warning(
                "%s: filename year %d != LONG_SCHOOL_YEAR-derived %d — using "
                "the column",
                path.name,
                filename_year,
                year,
            )

        manifest.record_read_loss(
            year, path.name, loss["raw_rows"], loss["parsed_rows"]
        )
        manifest.record_file(path, year, era, df.height, df.columns)
        manifest.record_bronze(year, df.height)
        if df.height == 0:
            logger.warning("%s: bronze file is empty, skipping", path.name)
            continue

        label = f"{era} {path.name}"
        logger.info("Processing %s (year=%d, rows=%d)", label, year, df.height)
        gold = _transform_file(df, year, era, label)

        # The employee-type recode is shared by every derived topic; record
        # it per file on the calling topic's manifest (same pattern as the
        # per-file categorical recording in single-source transforms).
        manifest.record_categorical(
            column="employee_type",
            map_dict=EMPLOYEE_TYPE_MAP,
            bronze_series=df["EMPLOYEE_TYPE"],
            gold_series=gold["employee_type"],
        )
        frames.append(gold)

    if not frames:
        raise ValueError(f"No bronze data produced any rows under {BRONZE_DIR}")

    return pl.concat(frames)

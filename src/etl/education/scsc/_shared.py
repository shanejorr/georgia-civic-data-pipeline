"""Bronze helpers shared by the ``education/scsc`` transforms.

Every SCSC Comprehensive Performance Framework file in GDAC's data download
has the same shape: one multi-year CSV, a ``school_year`` column written
``"YYYY-YYYY"``, and a ``system_id`` column holding the 7-digit GOSA code of
the state charter school's single-school charter district (``782xxxx`` state
charter, ``783xxxx`` commission charter). These helpers turn that shape into
the education key columns the same way for every topic:

- :func:`add_year_and_record_file` derives ``year`` (the ending year) and
  records the file on the manifest per data year;
- :func:`map_categorical` applies a strict recode map and records it;
- :func:`add_district_keys` keys each row as a district row of the charter's
  single-school district (``school_code`` NULL), after checking the code.
"""

from pathlib import Path

import polars as pl

from src.utils.readers import parse_school_year
from src.utils.transformers import TransformManifest

# Single-school charter district codes: 7 digits, 782 (state charter) or 783
# (commission charter). Anything else would break the district-row shape.
CHARTER_DISTRICT_CODE_PATTERN = r"^78[23]\d{4}$"


def school_year_map(school_years: pl.Series) -> dict[str, int]:
    """Map each distinct ``"YYYY-YYYY"`` school year to its ending year.

    Uses the shared ``parse_school_year`` and raises unless the value is
    exactly two consecutive four-digit years: a malformed or reversed label
    would otherwise land rows in the wrong gold year.
    """
    mapping: dict[str, int] = {}
    for value in school_years.unique().to_list():
        if value is None:
            raise ValueError("school_year is NULL on some bronze row(s)")
        parts = value.split("-")
        valid = (
            len(parts) == 2
            and all(len(p) == 4 and p.isdigit() for p in parts)
            and int(parts[1]) == int(parts[0]) + 1
        )
        if not valid:
            raise ValueError(f"Unexpected school_year format: {value!r}")
        mapping[value] = parse_school_year(value)
    return mapping


def add_year_and_record_file(
    df: pl.DataFrame,
    path: Path,
    era: str,
    loss: dict,
    manifest: TransformManifest,
) -> pl.DataFrame:
    """Add the Int32 ``year`` column and record the multi-year file per year.

    ``year`` is the ending year of ``school_year`` (``"2024-2025"`` -> 2025).
    The file spans several years, so it gets one read-loss event (attributed
    to its latest data year) and one file/bronze record per data year, which
    keeps the manifest's row accounting per year.
    """
    bronze_columns = list(df.columns)
    year_map = school_year_map(df["school_year"])
    df = df.with_columns(
        pl.col("school_year").replace_strict(year_map).cast(pl.Int32).alias("year")
    )
    manifest.record_read_loss(
        max(year_map.values()), path.name, loss["raw_rows"], loss["parsed_rows"]
    )
    for row in df.group_by("year").len().sort("year").iter_rows(named=True):
        manifest.record_file(path, row["year"], era, row["len"], bronze_columns)
        manifest.record_bronze(row["year"], row["len"])
    return df


def map_categorical(
    df: pl.DataFrame,
    raw_col: str,
    gold_col: str,
    mapping: dict[str, str],
    manifest: TransformManifest,
) -> pl.DataFrame:
    """Apply a strict categorical map to stripped bronze values and record it.

    ``default=None`` sends any unmapped label to NULL, and the manifest's
    unmapped guard makes ``manifest.write()`` raise on it, so vocabulary
    drift fails the run instead of reaching gold.
    """
    stripped = pl.col(raw_col).str.strip_chars()
    bronze_series = df.select(stripped.alias("_raw"))["_raw"]
    df = df.with_columns(stripped.replace_strict(mapping, default=None).alias(gold_col))
    manifest.record_categorical(
        column=gold_col,
        map_dict=mapping,
        bronze_series=bronze_series,
        gold_series=df[gold_col],
    )
    return df


def add_district_keys(df: pl.DataFrame) -> pl.DataFrame:
    """Key every row as a district row of its single-school charter district.

    ``system_id`` is the charter's 7-digit GOSA district code (782xxxx state
    charter, 783xxxx commission charter); any other shape raises, since the
    district-row keying would then be wrong. ``zfill(3)`` is the education
    ID rule (a no-op on 7 digits); ``school_code`` is always NULL.
    """
    bad_codes = df.filter(
        ~pl.col("system_id").str.contains(CHARTER_DISTRICT_CODE_PATTERN)
    )
    if bad_codes.height:
        raise ValueError(
            f"{bad_codes.height} row(s) whose system_id is not a 7-digit "
            f"782/783 charter district code: "
            f"{bad_codes['system_id'].unique().to_list()[:10]}"
        )
    return df.with_columns(
        pl.col("system_id").str.zfill(3).alias("district_code"),
        pl.lit(None).cast(pl.Utf8).alias("school_code"),
        pl.lit("district").alias("detail_level"),
    )

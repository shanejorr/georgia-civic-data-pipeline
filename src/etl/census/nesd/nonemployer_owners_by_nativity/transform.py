"""Transform NES-D owner nativity / citizenship bronze into gold.

Topic: ``census/nonemployer_owners_by_nativity``.

One row per reference year x geography (state + county) x industry sector
carrying the number of owners of nonemployer businesses (firms with no paid
employees: sole proprietors, gig workers, independent contractors) other
than C-corporation owners, whom the Census cannot identify ("total
reporting"), the
U.S.-born / not-U.S.-born split (question ``O11``, ``USBORN``), the citizen /
not-a-citizen split (question ``O12``, ``USCITIZEN``), and the Census
Bureau's published shares not U.S.-born (the key metric) and not citizens.
Source: Nonemployer Statistics by Demographics (NES-D), Owner
Characteristics of Nonemployer Firms (``absnesdo``), reference years
2022-2023 - the first ``census/nesd`` topic.

Measure-family verdict (§2a, re-confirmed from the structure doc): SINGLE
TOPIC. Every column counts the same owners: the O11 and O12 "Total
reporting" rows (EJ / EN) are identical in every (geography x sector) cell,
so both questions are subset hierarchies of one total (criterion 3) and the
two shares are same-event variants (criterion 4). The key-metric choice is
not arbitrary: the foreign-born share is the topic's purpose, the
non-citizen share its same-family companion.

Shape decisions (topic guidance, Shane 2026-09-23, + the structure doc):

- **Two overlapping questions -> side-by-side count columns, never one
  categorical.** A naturalized owner is "not U.S.-born" (EI) and "citizen"
  (EL) at once, so the two splits can never share a mutually exclusive axis
  and EI + EM is meaningless. The long bronze (one row per answer code
  ``OWNCHAR``) is pivoted wide on (year, geography, sector):
  EJ -> ``num_owners_reporting`` (denominator), EH -> ``num_owners_us_born``,
  EI -> ``num_owners_not_us_born`` (numerator) + ``pct_not_us_born``
  (key metric), EL -> ``num_owners_citizen``, EM -> ``num_owners_not_citizen``
  + ``pct_not_citizen``. EN (the O12 total) is not served: it must equal EJ
  in every cell, which the transform ASSERTS (hard-fail) before dropping it
  - gold carries one total column, so the identity cannot be a contract
  check; the comparison is recorded on the manifest (``ej_equals_en``).
- **Names follow the §16 registry**, not the structure doc's proposals:
  ``_share`` is a forbidden suffix and counts take the ``num_`` prefix, so
  ``not_us_born_share`` -> ``pct_not_us_born`` and ``owners_*`` ->
  ``num_owners_*``.
- **Proportions are the published ``OWNNOPD_PCT`` / 100** (rounded to the
  source's 3-decimal proportion precision to drop float noise), never a
  recomputation from rounded counts: the Census computes the percent from
  UNROUNDED counts, so it is the canonical figure (Gwinnett 2023: 0.533
  published vs 82,000 / 154,000 = 0.532).
- **Omitted answer rows: the count stays NULL, the share is filled from
  its complement (Shane, 2026-09-24).** NES-D does not publish a small
  answer count: it OMITS the answer row (there is no marker, blank, or null
  anywhere in bronze), so a missing EI / EM leaves a NULL count. The count is
  never filled from EJ - EH, because the counts are rounded. The SHARE is
  filled: the Census still publishes the complement's percent (EH for EI, EL
  for EM), and the two published one-decimal percents sum to exactly 100.0
  in every cell where both appear (asserted by ``fill_withheld_shares``,
  hard-fail otherwise), so 100 minus the complement is the omitted share at
  the published precision. Without the fill the NULLs were the
  lowest-share counties, which biased county minimums and rankings upward.
  Counts per year and column are on the manifest (``withheld_cells``), the
  fills with the largest count they imply are too (``filled_shares``), and
  the contract keeps ``suppressed_to_null=True`` - a NULL count really is a
  publisher omission. Every cell's EJ / EN is present (hard-fail otherwise); EH /
  EL are present in every cell of 2022-2023 (verified, recorded, and would
  be served NULL like EI / EM if a future release withheld them).
- **Sector axis only at state grain.** ``NAICS2022`` becomes the ``sector``
  categorical with ``all`` (= NAICS ``00``) as the total. Categorical values
  must be snake_case, so the ranged publisher codes cannot be served raw:
  each sector is ``naics_`` + its code with the range dash as an underscore
  (``naics_11``, ``naics_31_33``, ``naics_44_45``, ``naics_48_49``, ...),
  keeping the publisher's code recoverable; the NAICS titles live in the
  column description (the emitter has no per-enum-value description slot).
  County files carry ``00`` only, so county rows are always ``all``
  (authored as a structural check; said in ``limitations``).
- **Rounding, no MOEs.** Counts are rounded by the publisher on a
  magnitude-banded scale (observed on every 2022-2023 count: < 100 to the
  nearest 10; 100-999 to 50; 1,000-9,999 to 100; 10,000-99,999 to 500;
  100,000+ to 1,000; re-verified each run into the manifest note
  ``rounding_rule``). Answer rows, sectors, and counties therefore sum to
  their totals only WITHIN ROUNDING: no exact-partition check is authored.
  The tolerance checks bound each discrepancy by the sum of the half
  rounding bands of the values involved (``_half_band_sql``), which is
  tight at county grain, where a flat tolerance such as 1,000 would exceed
  most county totals, yet cannot fail on rounding alone under that rule
  (the half band is read off the rounded value, which never sits in a lower
  band than the unrounded one). NES-D is
  tabulated from administrative records, so there are no margins of error.
- **Geography.** State (``states`` files) and county (``counties`` files)
  only: ``county_fips`` = ``state`` + ``county`` (zero-padded strings, via
  the shared ``_acs.assemble_geography``); ``district_code`` and
  ``tract_geoid`` are NULL on every row.
- **Year** = the ``YEAR`` column (the calendar reference year), asserted
  equal to the filename year. Each served year must have its four files
  (2 levels x 2 questions), hard-fail otherwise.
- **Reader.** Bronze is raw Census API JSON (row 0 = header), which
  ``read_bronze_file`` does not parse; the census-level JSON reader
  ``_readers.read_census_api_json`` returns the same (all-Utf8 DataFrame,
  read-loss dict) pair and every loss is recorded via ``record_read_loss``.
- **Casts are strict** (``strict=True``, the census-domain precedent): the
  source is verified all-numeric with no suppression markers (withholding
  is by row omission), so a non-numeric cell is schema drift and must
  hard-fail rather than silently NULL.
- **No §4b mask applies**: every count is >= 20 and every percent lies in
  0.9-100.0, so nothing is impossible on its scale; the contract's derived
  range checks keep that enforceable.
- **Dedup tie-break** (``sort_col="num_owners_reporting"``) is a documented
  no-op: the pivot is preceded by a hard duplicate-key check on the long
  bronze, so exactly one wide row exists per natural key.

Usage:
    uv run python -m src.etl.census.nesd.nonemployer_owners_by_nativity.transform
"""

from __future__ import annotations

import logging
import re
from pathlib import Path

import polars as pl

from src.etl.census import _readers
from src.etl.census.acs import _acs
from src.etl.census.nesd.nonemployer_owners_by_nativity.download import (
    BRONZE_DIR,
    INDLEVEL,
    LEVELS,
    OWNCHAR_BY_QUESTION,
    QUESTIONS,
    SECTORS,
    YEARS,
)
from src.utils.metadata import write_data_dictionary
from src.utils.transformers import (
    CENSUS_DETAIL_LEVEL_FILES,
    TransformManifest,
    assert_no_natural_key_collisions,
    deduplicate_by_levels,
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

TOPIC = "nonemployer_owners_by_nativity"
GOLD_DIR = Path("data/gold/census/nonemployer_owners_by_nativity")
ERA = "absnesdo"
SOURCE_URL = "https://www.census.gov/data/developers/data-sets/nesd.html"

# absnesdo_{year}_{level}_{qdesc}.json (download.bronze_file_name).
FILE_RE = re.compile(
    r"^absnesdo_(?P<year>\d{4})_(?P<level>[a-z]+)_(?P<qdesc>[A-Z]\d+)\.json$"
)

GEORGIA_STATE_FIPS = "13"
STATE_GEO_ID = "0400000US13"
COUNTY_GEO_ID_PREFIX = "0500000US"
NUM_GEORGIA_COUNTIES = 159

# The other owner axes are pulled at their all-owners total so each file
# proves no sex / ethnicity / race / veteran cross is mixed in.
OWNER_AXES = ("OWNER_SEX", "OWNER_ETH", "OWNER_RACE", "OWNER_VET")
ALL_OWNERS_CODE = "000"

# Pinned bronze columns (get= variables + API-appended predicates + geography
# components); county files add the 3-digit `county` component.
SOURCE_COLUMNS = [
    "GEO_ID",
    "NAICS2022",
    "NAICS2022_LABEL",
    "QDESC_LABEL",
    "OWNCHAR",
    "OWNCHAR_LABEL",
    *OWNER_AXES,
    "OWNNOPD",
    "OWNNOPD_PCT",
    "YEAR",
    "QDESC",
    "INDLEVEL",
    "state",
]

# NAICS2022 -> sector. `00` (all sectors) is the total `all`; every other
# sector keeps its publisher code as a snake_case slug (the ranged codes
# 31-33 / 44-45 / 48-49 swap the dash for an underscore) so the code stays
# recoverable while passing the validator's snake_case categorical check.
TOTAL_SECTOR_CODE = "00"
TOTAL_SECTOR = "all"
SECTOR_MAP: dict[str, str] = {
    code: TOTAL_SECTOR
    if code == TOTAL_SECTOR_CODE
    else f"naics_{code.replace('-', '_')}"
    for code in SECTORS
}
NUM_SECTORS = len(SECTOR_MAP)  # 18 NAICS sectors + the all-sectors total

# Answer code (OWNCHAR) -> wide count column. EN (the O12 total) lands on a
# private column, is asserted equal to EJ, and is then dropped.
EN_CHECK_COL = "_num_owners_reporting_o12"
COUNT_BY_OWNCHAR: dict[str, str] = {
    "EH": "num_owners_us_born",
    "EI": "num_owners_not_us_born",
    "EJ": "num_owners_reporting",
    "EL": "num_owners_citizen",
    "EM": "num_owners_not_citizen",
    "EN": EN_CHECK_COL,
}
# Answer code -> published-share column (the two "not" answers only; the
# complements and the always-100.0 totals are not served).
PCT_BY_OWNCHAR: dict[str, str] = {
    "EI": "pct_not_us_born",
    "EM": "pct_not_citizen",
}
# Share column -> (its answer code, the complement answer code). Where the
# Census omits the answer row, the share is filled as 100 minus the
# complement's published percent (fill_withheld_shares).
COMPLEMENT_BY_SHARE: dict[str, tuple[str, str]] = {
    "pct_not_us_born": ("EI", "EH"),
    "pct_not_citizen": ("EM", "EL"),
}
RAW_PCT_CODES = ("EH", "EI", "EL", "EM")
# Every answer code per (geography x sector) cell; a missing one is a
# withheld (omitted) bronze row.
ANSWERS_PER_CELL = len(COUNT_BY_OWNCHAR)

STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "district_code",
    "tract_geoid",
    "sector",
    "num_owners_reporting",
    "num_owners_us_born",
    "num_owners_not_us_born",
    "pct_not_us_born",
    "num_owners_citizen",
    "num_owners_not_citizen",
    "pct_not_citizen",
    "detail_level",
]

TARGET_TYPES = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "district_code": pl.Utf8,
    "tract_geoid": pl.Utf8,
    "sector": pl.Utf8,
    "num_owners_reporting": pl.Int64,
    "num_owners_us_born": pl.Int64,
    "num_owners_not_us_born": pl.Int64,
    "pct_not_us_born": pl.Float64,
    "num_owners_citizen": pl.Int64,
    "num_owners_not_citizen": pl.Int64,
    "pct_not_citizen": pl.Float64,
    "detail_level": pl.Utf8,
}

COUNT_COLUMNS = [
    "num_owners_reporting",
    "num_owners_us_born",
    "num_owners_not_us_born",
    "num_owners_citizen",
    "num_owners_not_citizen",
]
METRIC_COLUMNS = [c for c in STANDARD_COLUMNS if c.startswith(("num_", "pct_"))]
# The four answer counts a disclosure review can withhold (the totals cannot:
# a missing EJ / EN hard-fails).
ANSWER_COUNT_COLUMNS = [c for c in COUNT_COLUMNS if c != "num_owners_reporting"]
NATURAL_KEYS = ["year", "county_fips", "district_code", "tract_geoid", "sector"]
DEDUP_KEYS = {
    "state": ["year", "sector"],
    "county": ["year", "county_fips", "sector"],
}

# Observed magnitude-banded rounding (structure doc, every 2022-2023 count):
# (exclusive upper bound, rounding band); the last band is open-ended.
ROUNDING_BANDS: tuple[tuple[int | None, int], ...] = (
    (100, 10),
    (1_000, 50),
    (10_000, 100),
    (100_000, 500),
    (None, 1_000),
)
# Published percents carry one decimal, so a served proportion is within
# half a unit of its third decimal of the unrounded share.
PCT_HALF_STEP = 0.0005


def _rounding_band(col: str) -> pl.Expr:
    """Polars: the rounding band (multiple) a published count of this size uses."""
    expr = pl.lit(ROUNDING_BANDS[-1][1], dtype=pl.Int64)
    for upper, band in reversed(ROUNDING_BANDS[:-1]):
        expr = pl.when(pl.col(col) < upper).then(band).otherwise(expr)
    return expr


def _half_band_sql(col: str) -> str:
    """DuckDB: half the rounding band of a published count (max rounding error).

    Evaluated on the ROUNDED value, which never sits in a lower band than the
    unrounded one (rounding within a band cannot cross below its floor), so
    this is always >= the true rounding error. NULL in, NULL out, so SUM()
    over a group ignores withheld cells.
    """
    whens = " ".join(
        f"WHEN {col} < {upper} THEN {band / 2:g}" for upper, band in ROUNDING_BANDS[:-1]
    )
    return (
        f"(CASE WHEN {col} IS NULL THEN NULL {whens} "
        f"ELSE {ROUNDING_BANDS[-1][1] / 2:g} END)"
    )


# --- Reading ----------------------------------------------------------------


def parse_file_name(path: Path) -> tuple[int, str, str]:
    """``absnesdo_{year}_{level}_{qdesc}.json`` -> (year, level, qdesc).

    Hard-fails on any other name or an unpinned level / question.
    """
    m = FILE_RE.match(path.name)
    if m is None:
        raise ValueError(f"unexpected bronze file name: {path.name}")
    level, qdesc = m["level"], m["qdesc"]
    if level not in LEVELS or qdesc not in QUESTIONS:
        raise ValueError(
            f"{path.name}: level {level!r} / question {qdesc!r} outside the pins "
            f"{list(LEVELS)} / {list(QUESTIONS)}"
        )
    return int(m["year"]), level, qdesc


def list_bronze_files() -> list[tuple[Path, int, str, str]]:
    """Every bronze JSON, parsed and checked for a complete per-year file set.

    Each pinned year needs exactly its four files (2 levels x 2 questions):
    a year missing one question would pivot to NULL totals, and a year
    outside the pins would be served without the downloader's code checks.
    """
    files = [(p, *parse_file_name(p)) for p in sorted(BRONZE_DIR.glob("*.json"))]
    expected = {(level, q) for level in LEVELS for q in QUESTIONS}
    by_year: dict[int, set[tuple[str, str]]] = {}
    for _, year, level, qdesc in files:
        by_year.setdefault(year, set()).add((level, qdesc))
    if set(by_year) != set(YEARS):
        raise ValueError(
            f"bronze years {sorted(by_year)} != pinned download.YEARS {list(YEARS)}"
        )
    incomplete = {y: sorted(expected - s) for y, s in by_year.items() if s != expected}
    if incomplete:
        raise ValueError(f"bronze file set incomplete (missing): {incomplete}")
    logger.info(f"Found {len(files)} bronze files for years {sorted(by_year)}")
    return files


def check_codes(df: pl.DataFrame, year: int, level: str, qdesc: str, name: str) -> None:
    """Hard-fail when any code / label / predicate drifts from the pins.

    The downloader checks the same pins before saving; re-checking here keeps
    the transform honest against a hand-placed or re-downloaded file.
    ``OWNCHAR`` must belong to the file's own question, so an O12 answer can
    never be routed into an O11 column.
    """
    answers = OWNCHAR_BY_QUESTION[qdesc]
    violations = {
        "YEAR != filename year": pl.col("YEAR") != str(year),
        "QDESC != filename question": pl.col("QDESC") != qdesc,
        "QDESC_LABEL != pinned": pl.col("QDESC_LABEL") != QUESTIONS[qdesc],
        "OWNCHAR outside question": ~pl.col("OWNCHAR").is_in(list(answers)),
        "OWNCHAR_LABEL != pinned": pl.col("OWNCHAR_LABEL")
        != pl.col("OWNCHAR").replace_strict(answers, default=None),
        "NAICS2022 outside pins": ~pl.col("NAICS2022").is_in(list(SECTORS)),
        "NAICS2022_LABEL != pinned": pl.col("NAICS2022_LABEL")
        != pl.col("NAICS2022").replace_strict(SECTORS, default=None),
        "INDLEVEL != pinned": pl.col("INDLEVEL") != INDLEVEL,
        "state != 13": pl.col("state") != GEORGIA_STATE_FIPS,
        "owner axis not all-owners": pl.any_horizontal(
            [pl.col(a) != ALL_OWNERS_CODE for a in OWNER_AXES]
        ),
        "GEO_ID != geography components": (
            pl.col("GEO_ID")
            != pl.lit(COUNTY_GEO_ID_PREFIX) + pl.col("state") + pl.col("county")
            if level == "counties"
            else pl.col("GEO_ID") != STATE_GEO_ID
        ),
    }
    counts = df.select(
        [expr.fill_null(True).sum().alias(label) for label, expr in violations.items()]
    ).row(0, named=True)
    bad = {label: n for label, n in counts.items() if n}
    if bad:
        raise ValueError(f"{name}: bronze codes drift from the pins: {bad}")


def read_file(
    path: Path, year: int, level: str, qdesc: str, manifest: TransformManifest
) -> pl.DataFrame:
    """Read one (year, level, question) file -> typed long rows (one per answer).

    Returns year, the three geography FKs, ``detail_level``, ``sector``,
    ``OWNCHAR``, and the typed count / percent.
    """
    df, loss = _readers.read_census_api_json(path)
    manifest.record_read_loss(year, path.name, loss["raw_rows"], loss["parsed_rows"])
    manifest.record_file(path, year, ERA, df.height, df.columns)
    manifest.record_bronze(year, df.height)

    # A missing pinned column would silently NULL a metric - hard-fail instead.
    expected = SOURCE_COLUMNS + (["county"] if level == "counties" else [])
    _readers.require_columns(df, expected, path.name)
    check_codes(df, year, level, qdesc, path.name)

    # county_fips = state + county on county files, NULL on the state file;
    # district_code / tract_geoid NULL everywhere (no sub-county geography).
    df = _acs.assemble_geography(df, level)

    # NAICS2022 -> sector (replace_strict: an unpinned code raises).
    df = df.with_columns(
        pl.col("NAICS2022").replace_strict(SECTOR_MAP).alias("sector"),
        pl.lit(year, dtype=pl.Int32).alias("year"),
        pl.col("OWNNOPD").cast(pl.Int64, strict=True).alias("owners"),
        pl.col("OWNNOPD_PCT").cast(pl.Float64, strict=True).alias("owners_pct"),
    )
    manifest.record_categorical("sector", SECTOR_MAP, df["NAICS2022"], df["sector"])
    return df.select(
        "year",
        "county_fips",
        "district_code",
        "tract_geoid",
        "detail_level",
        "sector",
        "OWNCHAR",
        "owners",
        "owners_pct",
    )


def record_ownchar_routing(manifest: TransformManifest) -> None:
    """Check the answer-code -> column routing against the pins, then note it.

    The routing must cover exactly the pinned answer codes, or a pinned
    answer would never reach a column (or a column never be filled). The
    note is the review's map of which bronze row feeds which gold column
    (OWNCHAR is consumed by the pivot, so it is not a gold categorical).
    """
    pinned_answers = {c for codes in OWNCHAR_BY_QUESTION.values() for c in codes}
    if pinned_answers != set(COUNT_BY_OWNCHAR):
        raise ValueError(
            f"OWNCHAR routing {sorted(COUNT_BY_OWNCHAR)} != pins "
            f"{sorted(pinned_answers)}"
        )
    manifest.add_note(
        "ownchar_routing",
        {
            code: {
                "question": q,
                "label": label,
                "count_column": COUNT_BY_OWNCHAR[code],
                "share_column": PCT_BY_OWNCHAR.get(code),
            }
            for q, codes in OWNCHAR_BY_QUESTION.items()
            for code, label in codes.items()
        },
    )


# --- Pivot ------------------------------------------------------------------


def pivot_wide(long: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """One row per (year, geography, sector) with the six answers side by side.

    A duplicate answer row would make the conditional ``first()`` pick one
    silently, so duplicates hard-fail first. A missing answer row (withheld)
    becomes NULL in its column(s) - count AND share, since both come from
    the omitted row.
    """
    cell_keys = [
        "year",
        "county_fips",
        "district_code",
        "tract_geoid",
        "detail_level",
        "sector",
    ]
    dupes = long.group_by([*cell_keys, "OWNCHAR"]).len().filter(pl.col("len") > 1)
    if dupes.height:
        raise ValueError(f"duplicate bronze answer rows: {dupes.head(5).to_dicts()}")

    is_answer = {code: pl.col("OWNCHAR") == code for code in COUNT_BY_OWNCHAR}
    wide = (
        long.group_by(cell_keys, maintain_order=True)
        .agg(
            *[
                pl.col("owners").filter(is_answer[code]).first().alias(col)
                for code, col in COUNT_BY_OWNCHAR.items()
            ],
            # Published percent (0-100, one decimal) -> proportion; round(3)
            # only strips float noise (22.7 / 100 = 0.22699999999999998).
            *[
                (pl.col("owners_pct").filter(is_answer[code]).first() / 100.0)
                .round(3)
                .alias(col)
                for code, col in PCT_BY_OWNCHAR.items()
            ],
            # Raw published percents (0-100) of the four answers, for the
            # complement identity and the share fill.
            *[
                pl.col("owners_pct")
                .filter(is_answer[code])
                .first()
                .alias(f"_pct_{code}")
                for code in RAW_PCT_CODES
            ],
            pl.len().alias("_answer_rows"),
        )
        .sort(["year", "detail_level", "county_fips", "sector"], nulls_last=False)
    )

    verify_totals(wide, manifest)
    record_withheld(wide, manifest)
    record_pivot_accounting(long, wide, manifest)
    wide = fill_withheld_shares(wide, manifest)
    return wide.drop(
        EN_CHECK_COL, "_answer_rows", *[f"_pct_{c}" for c in RAW_PCT_CODES]
    )


def fill_withheld_shares(
    wide: pl.DataFrame, manifest: TransformManifest
) -> pl.DataFrame:
    """Fill an omitted 'not' share as 100 minus its complement's published percent.

    The Census omits a small answer row but still publishes the opposite
    answer's percent. Where both are published they sum to exactly 100.0 (both
    are computed from the same unrounded counts), which this asserts - a
    hard failure otherwise - so the fill is exact at the published one-decimal
    precision. The COUNT is left NULL: counts are rounded, so the total minus
    the complement is not the omitted count. Records, per share, how many
    cells were checked, the fills by year and level, and the largest count a
    filled share implies (share x owners reporting).
    """
    note: dict[str, dict] = {}
    for share, (code, comp) in COMPLEMENT_BY_SHARE.items():
        own, other = pl.col(f"_pct_{code}"), pl.col(f"_pct_{comp}")
        both = wide.filter(own.is_not_null() & other.is_not_null())
        bad = both.filter((own + other - 100).abs() > 1e-6)
        if bad.height:
            raise ValueError(
                f"{share}: the published percents of {code} and {comp} do not "
                f"sum to 100.0 in {bad.height} of {both.height} cells, so the "
                f"complement cannot fill an omitted share: "
                f"{bad.head(5).to_dicts()}"
            )
        to_fill = pl.col(share).is_null() & other.is_not_null()
        filled = wide.filter(to_fill).with_columns(
            ((100 - other) / 100.0).round(3).alias("_filled"),
        )
        implied = filled.select(
            (pl.col("_filled") * pl.col("num_owners_reporting")).max()
        ).item()
        per_year = {
            int(y): {
                "county": int((g["detail_level"] == "county").sum()),
                "state": int((g["detail_level"] == "state").sum()),
            }
            for (y,), g in filled.group_by(["year"], maintain_order=True)
        }
        note[share] = {
            "cells_with_both_percents": both.height,
            "complement_identity": (
                "percent + complement percent == 100.0 in every such cell"
            ),
            "filled_by_year": per_year,
            "filled_total": filled.height,
            "max_implied_owners": None if implied is None else round(float(implied), 1),
            "filled_cells": filled.select(
                "year",
                "detail_level",
                "county_fips",
                "sector",
                "_filled",
                "num_owners_reporting",
            )
            .rename({"_filled": share})
            .to_dicts(),
        }
        wide = wide.with_columns(
            pl.when(to_fill)
            .then(((100 - other) / 100.0).round(3))
            .otherwise(pl.col(share))
            .alias(share)
        )
        still = wide.filter(pl.col(share).is_null()).height
        if still:
            logger.warning(f"{share}: {still} cell(s) have neither answer published")
        logger.info(
            f"{share}: filled {filled.height} omitted share(s) from the complement; "
            f"identity held in all {both.height} cells with both percents"
        )
    manifest.add_note("filled_shares", note)
    return wide


def verify_totals(wide: pl.DataFrame, manifest: TransformManifest) -> None:
    """Assert EJ (O11 total) and EN (O12 total) are present and equal in every cell.

    Gold serves one total column (``num_owners_reporting`` = EJ), so the
    EJ == EN identity cannot be a contract quality check - it is enforced
    here as a hard failure and recorded on the manifest.
    """
    ej, en = pl.col("num_owners_reporting"), pl.col(EN_CHECK_COL)
    stats = wide.select(
        pl.len().alias("cells"),
        ej.is_null().sum().alias("ej_missing"),
        en.is_null().sum().alias("en_missing"),
        (ej != en).sum().alias("ej_ne_en"),
    ).row(0, named=True)
    manifest.add_note("ej_equals_en", {k: int(v) for k, v in stats.items()})
    if stats["ej_missing"] or stats["en_missing"] or stats["ej_ne_en"]:
        bad = wide.filter(ej.is_null() | en.is_null() | (ej != en))
        raise ValueError(
            f"O11 / O12 'Total reporting' rows missing or unequal: {stats}; "
            f"e.g. {bad.head(5).to_dicts()}"
        )
    logger.info(
        f"EJ (O11 total) == EN (O12 total) in all {stats['cells']} cells; "
        "serving EJ as num_owners_reporting"
    )


def record_withheld(wide: pl.DataFrame, manifest: TransformManifest) -> None:
    """Record per-year withheld (omitted -> NULL) answer cells on the manifest.

    For each answer column: NULL count by detail level and the largest total
    among the withheld cells (disclosure review withholds small cells, so
    these are small counties: at most 1,800 owners reporting in 2022-2023).
    EH / EL are expected complete in 2022-2023; a withheld one is served
    NULL like EI / EM, with a warning.
    """
    note: dict[str, dict] = {}
    for col in ANSWER_COUNT_COLUMNS:
        per_year: dict[int, dict] = {}
        for (year,), grp in wide.group_by(["year"], maintain_order=True):
            nulls = grp.filter(pl.col(col).is_null())
            per_year[int(year)] = {
                "county": int((nulls["detail_level"] == "county").sum()),
                "state": int((nulls["detail_level"] == "state").sum()),
                "max_owners_reporting": (
                    int(nulls["num_owners_reporting"].max()) if nulls.height else None
                ),
            }
        note[col] = per_year
        total = sum(v["county"] + v["state"] for v in per_year.values())
        if total and col in ("num_owners_us_born", "num_owners_citizen"):
            logger.warning(f"{col}: {total} withheld cell(s) served NULL: {per_year}")
        else:
            logger.info(f"{col}: withheld (NULL) cells by year: {per_year}")
    manifest.add_note("withheld_cells", note)


def record_pivot_accounting(
    long: pl.DataFrame, wide: pl.DataFrame, manifest: TransformManifest
) -> None:
    """Explain the long -> wide row reduction per year (bronze rows vs gold cells).

    Every cell has six answer rows unless some were withheld, so bronze rows
    == 6 x cells - omitted rows; the identity is asserted (it holds by
    construction once duplicates are excluded) and noted so the data review
    can reconcile ``bronze_rows_by_year`` with ``gold_rows_by_year``.
    """
    per_year = (
        wide.group_by("year")
        .agg(
            pl.len().alias("gold_cells"),
            pl.col("_answer_rows").sum().alias("answer_rows"),
        )
        .join(long.group_by("year").agg(pl.len().alias("bronze_rows")), on="year")
        .sort("year")
    )
    note: dict[int, dict] = {}
    for row in per_year.iter_rows(named=True):
        omitted = ANSWERS_PER_CELL * row["gold_cells"] - row["bronze_rows"]
        if row["answer_rows"] != row["bronze_rows"]:
            raise ValueError(f"pivot lost bronze rows in {row['year']}: {row}")
        note[int(row["year"])] = {
            "bronze_rows": int(row["bronze_rows"]),
            "gold_rows": int(row["gold_cells"]),
            "answer_rows_per_cell": ANSWERS_PER_CELL,
            "omitted_answer_rows": int(omitted),
        }
    logger.info(f"Pivot accounting (bronze = 6 x gold - omitted): {note}")
    manifest.add_note("pivot_row_accounting", note)


# --- Cross-checks (manifest notes; the invariants are also contract SQL) -----


def record_rounding_rule(long: pl.DataFrame, manifest: TransformManifest) -> None:
    """Re-verify the magnitude-banded rounding rule on every bronze count.

    The tolerance quality checks and the ``limitations`` prose rely on it; a
    violation is warned and noted (not fatal) so a changed rule surfaces for
    review instead of silently loosening the checks' meaning.
    """
    violations = long.filter(pl.col("owners") % _rounding_band("owners") != 0)
    note = {
        "bands": [
            {"below": upper, "multiple_of": band} for upper, band in ROUNDING_BANDS
        ],
        "counts_checked": long.height,
        "violations": violations.height,
    }
    manifest.add_note("rounding_rule", note)
    if violations.height:
        logger.warning(
            f"{violations.height} bronze counts break the observed rounding rule: "
            f"{violations.head(5).to_dicts()}"
        )
    else:
        logger.info(f"Rounding rule holds on all {long.height} bronze counts")


def record_sum_cross_checks(wide: pl.DataFrame, manifest: TransformManifest) -> None:
    """Note sector-sum vs all-sector and county-sum vs state figures per year.

    Enforced within rounding by the contract checks
    ``state_sector_rows_sum_to_all_sector_row_within_rounding`` and
    ``county_rows_sum_to_state_row_within_rounding``; this note makes the
    actual discrepancies reviewable.
    """
    state = pl.col("detail_level") == "state"
    is_all = pl.col("sector") == TOTAL_SECTOR
    note: dict[int, dict] = {}
    for (year,), grp in wide.group_by(["year"], maintain_order=True):
        per_col: dict[str, dict] = {}
        for col in COUNT_COLUMNS:
            c = pl.col(col)
            row = grp.select(
                c.filter(state & is_all).first().alias("state_all_sector"),
                c.filter(state & ~is_all).sum().alias("state_sector_sum"),
                c.filter(~state).sum().alias("county_sum"),
                c.filter(~state).is_null().sum().alias("county_nulls"),
            ).row(0, named=True)
            per_col[col] = {k: None if v is None else int(v) for k, v in row.items()}
        note[int(year)] = per_col
    manifest.add_note("sum_cross_checks", note)
    logger.info(f"Sector / county sum cross-checks: {note}")


def record_state_headline(wide: pl.DataFrame, manifest: TransformManifest) -> None:
    """Note the Georgia all-sector row per year (structure-doc sanity values)."""
    rows = (
        wide.filter(
            (pl.col("detail_level") == "state") & (pl.col("sector") == TOTAL_SECTOR)
        )
        .select(["year", *METRIC_COLUMNS])
        .to_dicts()
    )
    headline = {int(r.pop("year")): r for r in rows}
    manifest.add_note("state_all_sector_headline", headline)
    logger.info(f"Georgia all-sector headline: {headline}")


# --- Contract ---------------------------------------------------------------


def _sum_within_rounding_sql(scope: str, part: str, total: str, cols: list[str]) -> str:
    """One-scan (pivot-style, no self-join) sum-vs-total check over ``cols``.

    Per year within ``scope``, the ``part`` rows' sum must match the single
    ``total`` row within the sum of every involved value's half rounding
    band. A column is skipped for a year when any part is NULL (withheld).
    """
    selects = [
        f"SELECT year, '{col}' AS col,"
        f" MAX(CASE WHEN {total} THEN {col} END) AS total_value,"
        f" SUM(CASE WHEN {part} THEN {col} END) AS part_sum,"
        f" COUNT(CASE WHEN {part} AND {col} IS NULL THEN 1 END) AS null_parts,"
        f" SUM({_half_band_sql(col)}) AS tolerance"
        f" FROM {{object}} WHERE {scope} GROUP BY year"
        for col in cols
    ]
    return (
        "SELECT COUNT(*) FROM (" + " UNION ALL ".join(selects) + ")"
        " WHERE total_value IS NOT NULL AND part_sum IS NOT NULL"
        " AND null_parts = 0 AND ABS(part_sum - total_value) > tolerance"
    )


def _answers_within_rounding_sql(answer_a: str, answer_b: str) -> str:
    """|a + b - total| <= half-bands of all three, where all three are published."""
    total = "num_owners_reporting"
    return (
        f"SELECT COUNT(*) FROM {{object}}"
        f" WHERE {answer_a} IS NOT NULL AND {answer_b} IS NOT NULL"
        f" AND {total} IS NOT NULL"
        f" AND ABS({answer_a} + {answer_b} - {total})"
        f" > {_half_band_sql(answer_a)} + {_half_band_sql(answer_b)}"
        f" + {_half_band_sql(total)}"
    )


def _share_reconciles_sql(pct: str, num: str) -> str:
    """|pct x total - num| within the rounding of num, total, and the percent.

    With num_u = p_u x den_u exact before rounding: |p x den - num| <=
    (p + 3 x half-step) x half_band(den) + half-step x den + half_band(num).
    """
    den = "num_owners_reporting"
    return (
        f"({pct} IS NOT NULL AND {num} IS NOT NULL AND {den} IS NOT NULL"
        f" AND ABS({pct} * {den} - {num})"
        f" > {_half_band_sql(num)} + ({pct} + {3 * PCT_HALF_STEP:g})"
        f" * {_half_band_sql(den)} + {PCT_HALF_STEP:g} * {den})"
    )


QUALITY_CHECKS = [
    {
        "name": "sector_is_all_on_county_rows",
        "description": (
            "Structural fact: NES-D publishes the 18 NAICS sectors at STATE "
            "level only; county rows carry the all-sectors total, so every "
            "county row (county_fips IS NOT NULL) has sector = 'all'."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object}"
            f" WHERE county_fips IS NOT NULL AND sector <> '{TOTAL_SECTOR}'"
        ),
        "mustBe": 0,
    },
    {
        "name": (
            f"one_state_row_per_sector_and_{NUM_GEORGIA_COUNTIES}_county_rows_per_year"
        ),
        "description": (
            f"Shape the sum checks assume: every reference year carries "
            f"exactly {NUM_SECTORS} state rows (county_fips IS NULL), one per "
            f"sector value ('all' + 18 NAICS sectors), and exactly "
            f"{NUM_GEORGIA_COUNTIES} county rows, so a missing or duplicated "
            "geography or sector fails instead of silently thinning a sum."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM ("
            "  SELECT year,"
            "    COUNT(CASE WHEN county_fips IS NULL THEN 1 END) AS n_state,"
            "    COUNT(DISTINCT CASE WHEN county_fips IS NULL THEN sector END)"
            "      AS n_state_sectors,"
            "    COUNT(CASE WHEN county_fips IS NOT NULL THEN 1 END) AS n_county"
            "  FROM {object} GROUP BY year"
            f") WHERE n_state <> {NUM_SECTORS} OR n_state_sectors <> {NUM_SECTORS}"
            f"   OR n_county <> {NUM_GEORGIA_COUNTIES}"
        ),
        "mustBe": 0,
    },
    {
        "name": "num_owners_reporting_never_null",
        "description": (
            "Structural fact: both questions' 'Total reporting' rows are "
            "published for every geography and sector (the transform "
            "hard-fails otherwise, and asserts the two totals are equal), so "
            "the denominator is never NULL."
        ),
        "dimension": "completeness",
        "query": "SELECT COUNT(*) FROM {object} WHERE num_owners_reporting IS NULL",
        "mustBe": 0,
    },
    {
        "name": "share_null_only_where_count_null",
        "description": (
            "An omitted answer row leaves its count NULL, and its share is "
            "filled from the published complement (100 minus the opposite "
            "answer's percent), so a share can be NULL only where its count "
            "is NULL too: pct_not_us_born NULL implies num_owners_not_us_born "
            "NULL, and likewise pct_not_citizen and num_owners_not_citizen."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object}"
            " WHERE (pct_not_us_born IS NULL AND num_owners_not_us_born IS NOT NULL)"
            "    OR (pct_not_citizen IS NULL AND num_owners_not_citizen IS NOT NULL)"
        ),
        "mustBe": 0,
    },
    {
        "name": "shares_present_for_every_cell",
        "description": (
            "Both shares are published or filled from the complement in every "
            "geography and sector: the complement answer (born in the U.S., "
            "citizen) is never omitted in 2022-2023. A NULL share means the "
            "Census omitted both answers of a question, which a new release "
            "must be inspected for."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM {object}"
            " WHERE pct_not_us_born IS NULL OR pct_not_citizen IS NULL"
        ),
        "mustBe": 0,
    },
    {
        "name": "nativity_answers_sum_to_total_within_rounding",
        "description": (
            "Partition within rounding: num_owners_us_born + "
            "num_owners_not_us_born equals num_owners_reporting to within the "
            "sum of the three values' half rounding bands (the Census rounds "
            "each count on a magnitude-banded scale: < 100 to 10, 100-999 to "
            "50, 1,000-9,999 to 100, 10,000-99,999 to 500, 100,000+ to 1,000). "
            "Not an exact check: the answers sum to the total only within "
            "rounding. Skipped where an answer is withheld."
        ),
        "dimension": "accuracy",
        "query": _answers_within_rounding_sql(
            "num_owners_us_born", "num_owners_not_us_born"
        ),
        "mustBe": 0,
    },
    {
        "name": "citizenship_answers_sum_to_total_within_rounding",
        "description": (
            "Partition within rounding: num_owners_citizen + "
            "num_owners_not_citizen equals num_owners_reporting (the O12 "
            "total, asserted equal to the O11 total at transform time) to "
            "within the sum of the three values' half rounding bands. Skipped "
            "where an answer is withheld."
        ),
        "dimension": "accuracy",
        "query": _answers_within_rounding_sql(
            "num_owners_citizen", "num_owners_not_citizen"
        ),
        "mustBe": 0,
    },
    {
        "name": "shares_reconcile_with_counts_within_rounding",
        "description": (
            "Component reconciliation: each published share times "
            "num_owners_reporting reproduces its count (pct_not_us_born -> "
            "num_owners_not_us_born, pct_not_citizen -> "
            "num_owners_not_citizen) to within the rounding of the two counts "
            "and of the one-decimal percent - the Census computes the share "
            "from unrounded counts. Guards the pairing of each share with its "
            "own answer row (a complement or other-question share fails)."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE "
            + _share_reconciles_sql("pct_not_us_born", "num_owners_not_us_born")
            + " OR "
            + _share_reconciles_sql("pct_not_citizen", "num_owners_not_citizen")
        ),
        "mustBe": 0,
    },
    {
        "name": "not_citizen_share_at_most_not_us_born_share",
        "description": (
            "Subset bound across the two overlapping questions: people born "
            "in the U.S. are citizens by birth, so non-citizen owners are a "
            "subset of the not-U.S.-born owners of the same total, and "
            "pct_not_citizen never exceeds pct_not_us_born (both are rounded "
            "the same way from the same total, so the bound survives "
            "rounding). The two shares must never be added."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object}"
            " WHERE pct_not_citizen IS NOT NULL AND pct_not_us_born IS NOT NULL"
            "   AND pct_not_citizen > pct_not_us_born + 0.000001"
        ),
        "mustBe": 0,
    },
    {
        "name": "state_sector_rows_sum_to_all_sector_row_within_rounding",
        "description": (
            "Component reconciliation within rounding, per reference year and "
            "count column: the 18 NAICS sector state rows sum to the state "
            "'all' row to within the sum of the 19 values' half rounding "
            "bands (observed discrepancies are a few hundred owners). "
            "Pivot-style single scan; a column is skipped for a year when a "
            "sector value is withheld."
        ),
        "dimension": "accuracy",
        "query": _sum_within_rounding_sql(
            scope="county_fips IS NULL",
            part=f"sector <> '{TOTAL_SECTOR}'",
            total=f"sector = '{TOTAL_SECTOR}'",
            cols=COUNT_COLUMNS,
        ),
        "mustBe": 0,
    },
    {
        "name": "county_rows_sum_to_state_row_within_rounding",
        "description": (
            "Geographic reconciliation within rounding, per reference year "
            f"and count column: the {NUM_GEORGIA_COUNTIES} county rows sum to "
            "the state all-sector row to within the sum of every involved "
            "value's half rounding band. A column is skipped for a year when "
            "any county value is withheld (in 2022-2023 that skips "
            "num_owners_not_us_born and num_owners_not_citizen)."
        ),
        "dimension": "accuracy",
        "query": _sum_within_rounding_sql(
            scope=f"sector = '{TOTAL_SECTOR}'",
            part="county_fips IS NOT NULL",
            total="county_fips IS NULL",
            cols=COUNT_COLUMNS,
        ),
        "mustBe": 0,
    },
    {
        "name": "district_code_always_null",
        "description": (
            "Structural fact: NES-D publishes no school-district geography, "
            "so district_code is NULL on every row."
        ),
        "dimension": "consistency",
        "query": "SELECT COUNT(*) FROM {object} WHERE district_code IS NOT NULL",
        "mustBe": 0,
    },
    {
        "name": "tract_geoid_always_null",
        "description": (
            "Structural fact: NES-D publishes no census-tract geography, so "
            "tract_geoid is NULL on every row."
        ),
        "dimension": "consistency",
        "query": "SELECT COUNT(*) FROM {object} WHERE tract_geoid IS NOT NULL",
        "mustBe": 0,
    },
]


def _withheld_phrase(withheld: dict, col: str) -> str:
    """'22 counties in 2022 and 15 in 2023' from the withheld_cells note.

    State rows are named separately in case a release ever withholds one.
    """
    parts = []
    for i, (year, v) in enumerate(sorted(withheld[col].items())):
        unit = " counties" if i == 0 else ""
        state = f" (+{v['state']} state rows)" if v["state"] else ""
        parts.append(f"{v['county']}{unit} in {year}{state}")
    return " and ".join(parts)


def _withheld_total(withheld: dict, col: str) -> int:
    return sum(v["county"] + v["state"] for v in withheld[col].values())


def _withheld_max_total(withheld: dict, cols: list[str]) -> int | None:
    totals = [
        v["max_owners_reporting"]
        for col in cols
        for v in withheld[col].values()
        if v["max_owners_reporting"] is not None
    ]
    return max(totals) if totals else None


def _withheld_null_meaning(
    withheld: dict, col: str, answer: str, share: str | None, years: str
) -> str:
    """Per-column ``null_meaning``, stated from the withheld_cells note."""
    max_total = _withheld_max_total(withheld, [col])
    size = (
        f", each with at most {max_total:,} owners reporting"
        if max_total is not None
        else ""
    )
    if not _withheld_total(withheld, col):
        return (
            f"Published for every geography and sector in {years}; a NULL in "
            f"a future release would mean the Census withheld the '{answer}' "
            "row (disclosure review), not zero."
        )
    return (
        "Not published: the Census omits the "
        f"'{answer}' row when its count is small "
        f"({_withheld_phrase(withheld, col)}{size}). NOT zero, and not "
        "derivable as num_owners_reporting minus the complement (the counts "
        "are rounded)."
        + (
            f" {share} is still served on these rows: it is filled as 100 "
            "minus the published percent of the opposite answer, exact at the "
            "published one-decimal precision."
            if share
            else ""
        )
    )


def build_limitations(withheld: dict, years: list[int]) -> str:
    """Contract ``limitations``, written from scratch (not the ACS boilerplate).

    The analytically dangerous caveats lead because Data Talk grounds on a
    500-char sentence-truncated prefix of this text.
    """
    max_total = _withheld_max_total(
        withheld, ["num_owners_not_us_born", "num_owners_not_citizen"]
    )
    size = f", all with at most {max_total:,} owners reporting" if max_total else ""
    return (
        "Counts are owners of BUSINESSES, not people or jobs: nonemployer "
        "firms have no paid employees - sole proprietors, gig workers, "
        "independent contractors, and other self-employed owners, many of "
        "them part-time or supplementing a wage job - and one person can own "
        "several such businesses. The two questions OVERLAP and must never be "
        "added or combined: a naturalized owner is in num_owners_not_us_born "
        "AND num_owners_citizen, and non-citizens are a subset of the "
        "not-U.S.-born, so pct_not_citizen is at most pct_not_us_born. "
        "Small answer counts are not published: the Census omits the answer "
        "row, so num_owners_not_us_born is NULL for "
        f"{_withheld_phrase(withheld, 'num_owners_not_us_born')}, and "
        "num_owners_not_citizen for "
        f"{_withheld_phrase(withheld, 'num_owners_not_citizen')}{size}; never "
        "fill those counts from the total minus the complement (the counts "
        "are rounded). The shares are still served for those rows: each is "
        "100 minus the published percent of the opposite answer, exact at the "
        "published one-decimal precision because the two percents sum to "
        "exactly 100.0 wherever both are published. num_owners_reporting "
        "is 'Total reporting': the owners of nonemployer businesses other "
        "than C-corporations (about 2% of nonemployers, whose owners the "
        "Census cannot identify), so it is not every nonemployer owner. Place "
        "of birth and citizenship come from administrative records "
        "(primarily the Census Numident, with decennial census and ACS "
        "responses as secondary sources) for at least 95% of those owners, "
        "and the Census imputes the rest. Both questions share this total in "
        "every cell. Counts are rounded by the "
        "Census on a magnitude-banded scale (observed: under 100 to the "
        "nearest 10, 100-999 to 50, 1,000-9,999 to 100, 10,000-99,999 to "
        "500, 100,000 and over to 1,000), so answers, sectors, and counties "
        "sum to their totals only within rounding; the shares are published "
        "by the Census from unrounded counts and are the canonical figures - "
        "prefer them to dividing the rounded counts. year is the calendar "
        f"reference year of the administrative records ({years[0]}-"
        f"{years[-1]}), each an independent annual release; the statistics "
        "are tabulated from administrative records, not a survey, so there "
        "are no margins of error. Industry sectors (sector values other than "
        "'all') are published at STATE level only; county rows carry the "
        "all-sectors total ('all') only. Nonemployer Statistics exclude crop "
        "and animal production (NAICS 111-112), so farms are in neither "
        "'all' nor naics_11. Geography is Georgia and its 159 "
        "counties; district_code and tract_geoid are always NULL. For the "
        "foreign-born share of all residents rather than business owners, "
        "see the ACS foreign_born_population topic."
    )


def build_columns(withheld: dict, years: list[int]) -> list[dict]:
    """The in-code schema declaration (STANDARD_COLUMNS minus detail_level)."""
    sector_titles = "; ".join(
        f"{SECTOR_MAP[code]} = {label}"
        for code, label in SECTORS.items()
        if code != TOTAL_SECTOR_CODE
    )
    rounded = (
        "Rounded by the Census on a magnitude-banded scale (see limitations), "
        "so it matches sums of other counts only within rounding."
    )
    year_span = f"{years[0]}-{years[-1]}"
    return [
        {
            "name": "year",
            "type": "int32",
            "nullable": False,
            "example": years[-1],
            "description": (
                "Reference year: the calendar year of the administrative "
                "records the statistics are tabulated from (2023 = calendar "
                "2023). Each year is an independent annual release."
            ),
        },
        {
            "name": "county_fips",
            "type": "string",
            "example": "13135",
            "description": (
                "5-digit county FIPS code (state 13 + county). Populated only "
                "on county rows; NULL on state rows."
            ),
        },
        {
            "name": "district_code",
            "type": "string",
            "description": (
                "Always NULL: NES-D publishes no school-district geography. "
                "Kept for the census domain's standard key shape."
            ),
        },
        {
            "name": "tract_geoid",
            "type": "string",
            "description": (
                "Always NULL: NES-D publishes no census-tract geography. Kept "
                "for the census domain's standard key shape."
            ),
        },
        {
            "name": "sector",
            "type": "string",
            "nullable": False,
            "example": TOTAL_SECTOR,
            "validValues": sorted(SECTOR_MAP.values()),
            "short_description": (
                "Industry of the owners' businesses; 'all' is the all-sectors "
                "total and the only value for counties."
            ),
            "description": (
                "Industry sector of the owners' nonemployer businesses (2022 "
                "NAICS sector; each business is classified in one sector). "
                "'all' (NAICS 00) is the all-sectors total and the ONLY value "
                "on county rows - the Census publishes the 18 sectors at "
                "STATE level only, so pin sector = 'all' for any county or "
                "cross-geography comparison. The other values are the NAICS "
                "2022 sector code prefixed naics_, with the range dash as an "
                f"underscore: {sector_titles}. Sectors 55 (management of "
                "companies) and 92 (public administration) are not published "
                "for nonemployers, and crop and animal production (NAICS "
                "111-112) is excluded from every value: naics_11 is forestry, "
                "fishing, hunting and agricultural support only, and 'all' "
                "leaves out farms. The 18 sector rows sum to the 'all' row "
                "only within rounding."
            ),
        },
        {
            "name": "num_owners_reporting",
            "type": "int64",
            "unit": "count",
            "metric_component": "denominator",
            "label": "Owners Reporting",
            "example": 154000,
            "null_meaning": (
                "Never NULL: both questions' 'Total reporting' rows are "
                "published for every geography and sector."
            ),
            "description": (
                "'Total reporting': the number of owners of nonemployer "
                "businesses other than C-corporations (whose owners the Census "
                "cannot identify; about 2% of nonemployers), with place of "
                "birth and citizenship from administrative records or imputed "
                "by the Census - the denominator of "
                "both shares. The two questions' totals (O11 'born in the "
                "U.S.' and O12 'U.S. citizen') are identical in every cell "
                f"({year_span}; asserted by the transform), so one column "
                "serves both. Counts owners of businesses, not distinct "
                f"people or jobs. {rounded}"
            ),
        },
        {
            "name": "num_owners_us_born",
            "type": "int64",
            "unit": "count",
            "label": "Owners Born in the U.S.",
            "example": 72000,
            "null_meaning": _withheld_null_meaning(
                withheld,
                "num_owners_us_born",
                "Owner was born in the U.S.",
                None,
                year_span,
            ),
            "description": (
                "Owners reporting who were born in the United States "
                "(question O11, answer 'Owner was born in the U.S.'). Can "
                "equal num_owners_reporting in a small county whose "
                f"not-U.S.-born count is withheld. {rounded}"
            ),
        },
        {
            "name": "num_owners_not_us_born",
            "type": "int64",
            "unit": "count",
            "metric_component": "numerator",
            "label": "Owners Not Born in the U.S.",
            "example": 82000,
            "null_meaning": _withheld_null_meaning(
                withheld,
                "num_owners_not_us_born",
                "Owner was not born in the U.S.",
                "pct_not_us_born",
                year_span,
            ),
            "description": (
                "Owners reporting who were NOT born in the United States "
                "(question O11, answer 'Owner was not born in the U.S.') - "
                "the numerator of pct_not_us_born. Includes naturalized "
                "citizens, so it overlaps num_owners_citizen and must never "
                f"be added to num_owners_not_citizen. {rounded}"
            ),
        },
        {
            "name": "pct_not_us_born",
            "type": "float64",
            "unit": "proportion",
            "key_metric": True,
            "label": "Share of Owners Not Born in the U.S.",
            "example": 0.533,
            "null_meaning": (
                "Never NULL in 2022-2023. Where the Census omits the 'Owner "
                "was not born in the U.S.' row (a small count; see "
                "num_owners_not_us_born), the share is filled as 100 minus the "
                "published 'born in the U.S.' percent. A NULL would mean both "
                "answers were omitted."
            ),
            "short_description": (
                "Share of nonemployer business owners who were born outside the U.S."
            ),
            "description": (
                "Share of owners reporting who were NOT born in the United "
                "States, as published by the Census (the one-decimal percent "
                "for the 'Owner was not born in the U.S.' row, divided by "
                "100). The Census computes it from UNROUNDED counts, so it is "
                "the canonical figure and can differ slightly from "
                "num_owners_not_us_born / num_owners_reporting (Gwinnett "
                "2023: 0.533 published vs 82,000 / 154,000 = 0.532). Place "
                "of birth is assigned from administrative records (primarily "
                "the Census Numident), so there is no margin of error. Never "
                "smaller than pct_not_citizen (naturalized owners are not "
                "U.S.-born but are citizens); the two shares must never be "
                "added. Where the Census omits the 'not born in the U.S.' "
                "row, this share is 100 minus the published 'born in the "
                "U.S.' percent divided by 100 - exact at the published "
                "precision, because the two percents sum to exactly 100.0 "
                "wherever both are published."
            ),
        },
        {
            "name": "num_owners_citizen",
            "type": "int64",
            "unit": "count",
            "label": "Owners Who Are U.S. Citizens",
            "example": 99500,
            "null_meaning": _withheld_null_meaning(
                withheld,
                "num_owners_citizen",
                "Owner is a citizen of the U.S.",
                None,
                year_span,
            ),
            "description": (
                "Owners reporting who are U.S. citizens (question O12, answer "
                "'Owner is a citizen of the U.S.'), whether by birth or "
                f"naturalization - so it overlaps num_owners_not_us_born. {rounded}"
            ),
        },
        {
            "name": "num_owners_not_citizen",
            "type": "int64",
            "unit": "count",
            "label": "Owners Who Are Not U.S. Citizens",
            "example": 54500,
            "null_meaning": _withheld_null_meaning(
                withheld,
                "num_owners_not_citizen",
                "Owner is not a citizen of the U.S.",
                "pct_not_citizen",
                year_span,
            ),
            "description": (
                "Owners reporting who are NOT U.S. citizens (question O12, "
                "answer 'Owner is not a citizen of the U.S.') - a subset of "
                "num_owners_not_us_born, never to be added to it. Citizenship "
                "comes from administrative records and does not distinguish "
                f"legal status. {rounded}"
            ),
        },
        {
            "name": "pct_not_citizen",
            "type": "float64",
            "unit": "proportion",
            "label": "Share of Owners Not U.S. Citizens",
            "example": 0.353,
            "null_meaning": (
                "Never NULL in 2022-2023. Where the Census omits the 'Owner "
                "is not a citizen of the U.S.' row (a small count; see "
                "num_owners_not_citizen), the share is filled as 100 minus "
                "the published 'citizen' percent. A NULL would mean both "
                "answers were omitted."
            ),
            "description": (
                "Share of owners reporting who are NOT U.S. citizens, as "
                "published by the Census (one-decimal percent divided by "
                "100, computed from unrounded counts). Same-family companion "
                "of pct_not_us_born over the same total: never larger than "
                "it, and never to be added to it. Where the Census omits the "
                "'not a citizen' row, this share is 100 minus the published "
                "'citizen' percent divided by 100."
            ),
        },
    ]


def emit_contract(combined: pl.DataFrame, manifest: TransformManifest) -> None:
    """Emit the ODCS contract from the in-code declaration.

    Prose that names withheld-cell counts is built from the manifest note,
    so it cannot drift from the data it describes.
    """
    withheld = manifest.notes["withheld_cells"]
    years = sorted(int(y) for y in combined["year"].unique())
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "Owners of nonemployer businesses - firms with no paid employees, "
            "such as sole proprietors, gig workers, and independent "
            "contractors - in Georgia and each of its 159 counties, by "
            "whether the owner was born in the United States and whether the "
            "owner is a U.S. citizen, from the U.S. Census Bureau's "
            "Nonemployer Statistics by Demographics (NES-D), reference years "
            f"{years[0]}-{years[-1]}. Each row carries the number of owners "
            "the Census can identify, which excludes C-corporation owners "
            "('total reporting'), the U.S.-born / not-U.S.-born split, the "
            "citizen / "
            "not-a-citizen split, and the published shares not U.S.-born (the "
            "headline metric) and not citizens. State rows are also broken "
            "out by 18 two-digit NAICS industry sectors; county rows cover "
            "all sectors combined."
        ),
        title="Nonemployer Business Owners by Nativity (Census NES-D)",
        summary=(
            "Georgia's self-employed business owners (no paid employees): "
            "share born outside the U.S. and share not citizens, by county."
        ),
        columns=build_columns(withheld, years),
        source=(
            "U.S. Census Bureau, Nonemployer Statistics by Demographics "
            "(NES-D): Owner Characteristics of Nonemployer Firms (absnesdo), "
            "questions O11 (born in the U.S.) and O12 (U.S. citizen)"
        ),
        source_url=SOURCE_URL,
        update_frequency="annual",
        year_range=(years[0], years[-1]),
        limitations=build_limitations(withheld, years),
        # Override the derived usage prose: it would advertise joins on
        # district_code and tract_geoid, which are NULL on every row here.
        usage=(
            "Star-schema fact table at state and county grain. Join the "
            "counties dimension on county_fips (NULL on state rows); "
            "district_code and tract_geoid are always NULL. Pin sector = "
            "'all' for county-level or cross-geography comparisons - county "
            "rows carry only 'all', and the 18 NAICS sectors exist on the "
            "state rows only. Read directly with DuckDB over Parquet."
        ),
        quality_checks=QUALITY_CHECKS,
        default_detail="counties",
        # A NULL answer is a publisher withholding (omitted row); bronze has
        # no zeros (minimum count 20), so any future zero would be real.
        suppressed_to_null=True,
        zero_is_real=True,
        # Rows (counties, sectors) add up to their totals within Census rounding;
        # the two QUESTIONS overlap, so the non-additive pairs are metric columns.
        # num_owners_us_born and num_owners_not_citizen are disjoint (the U.S.-born
        # are citizens), so that pair is not declared.
        non_additive=[
            {
                "column": "num_owners_not_us_born",
                "with": ["num_owners_citizen", "num_owners_not_citizen"],
                "reason": (
                    "Place of birth and citizenship are two questions about the same "
                    "owners: a naturalized owner is both not U.S.-born and a citizen, "
                    "and every non-citizen owner is also not U.S.-born, so these "
                    "counts overlap."
                ),
            },
            {
                "column": "num_owners_us_born",
                "with": ["num_owners_citizen"],
                "reason": (
                    "Everyone born in the U.S. is a citizen, so every U.S.-born owner "
                    "is also counted among the citizen owners."
                ),
            },
            {
                "column": "pct_not_us_born",
                "with": ["pct_not_citizen"],
                "reason": (
                    "Non-citizen owners are a subset of the not-U.S.-born owners of "
                    "the same total, so the two shares overlap."
                ),
            },
        ],
        search_aliases={
            "en": [
                "self-employed",
                "sole proprietors",
                "small business owners",
                "immigrant business owners",
                "immigrant entrepreneurs",
                "entrepreneurs",
                "gig workers",
                "independent contractors",
                "freelancers",
                "immigrants",
            ],
            "es": [
                "trabajadores independientes",
                "autónomos",
                "por cuenta propia",
                "dueños de negocios",
                "empresarios inmigrantes",
                "emprendedores",
                "negocios sin empleados",
                "propietarios inmigrantes",
                "inmigrantes",
                "inmigrante",
            ],
        },
    )


# --- Main -------------------------------------------------------------------


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)
    record_ownchar_routing(manifest)

    # 1. Read every (year, level, question) file into typed long answer rows.
    frames = [
        read_file(path, year, level, qdesc, manifest)
        for path, year, level, qdesc in list_bronze_files()
    ]
    long = pl.concat(frames)
    record_rounding_rule(long, manifest)

    # 2. Pivot the answer rows side by side (one row per year x geo x sector).
    wide = pivot_wide(long, manifest)
    combined = pl.concat(harmonize_columns([wide], STANDARD_COLUMNS, TARGET_TYPES))

    # 3. Collision guard, then dedup. Tie-break is a no-op by construction
    #    (duplicate answer rows hard-fail before the pivot, so each natural
    #    key has one row); the explicit sort_col keeps the decision on record.
    assert_no_natural_key_collisions(
        combined, natural_keys=NATURAL_KEYS, metric_cols=METRIC_COLUMNS
    )
    before = combined.height
    combined = deduplicate_by_levels(
        combined, DEDUP_KEYS, sort_col="num_owners_reporting"
    )
    logger.info(f"Dedup removed {before - combined.height} rows (expected 0)")

    # 4. Geography nulling from the shared census rules. No §4b mask: every
    #    count is >= 20 and every percent within 0-100 (module docstring).
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=CENSUS_DOMAIN_CONFIG["detail_level_geography_rules"],
    )

    record_sum_cross_checks(combined, manifest)
    record_state_headline(combined, manifest)
    spike_result = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike_result.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike_result.details}")

    # 5. Manifest stats on the final frame, then export.
    validate_output(
        combined, required_non_null=["year", "sector", "num_owners_reporting"]
    )
    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    export_to_parquet(
        combined,
        GOLD_DIR,
        STANDARD_COLUMNS,
        detail_level_files=CENSUS_DETAIL_LEVEL_FILES,
    )
    manifest.write(GOLD_DIR)

    # 6. Contract (+ README).
    emit_contract(combined, manifest)

    # 7. ALWAYS LAST: validate against the contract just emitted.
    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete")


if __name__ == "__main__":
    main()

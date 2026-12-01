"""Transform H-1B LCAs whose first worksite is outside Georgia but list a Georgia site.

Source: the U.S. Department of Labor, Employment and Training Administration,
Office of Foreign Labor Certification (OFLC) **LCA program disclosure data** -
the same labor condition applications (Form ETA-9035/9035E; H-1B, H-1B1 Chile
and Singapore, E-3 Australia) as ``h1b_lca_positions`` - plus OFLC's annual
**LCA_Worksites** workbooks, which list every worksite of each application.

``h1b_lca_positions`` counts an LCA once, at its FIRST worksite (DOL's
state-of-employment basis), so an LCA filed for a job in New Jersey that also
lists a Georgia client site is not in it. This topic counts exactly those:
DOL-certified LCAs whose first worksite is outside Georgia and that list at
least one Georgia worksite. The two topics' LCAs are disjoint by construction.

Bronze inputs (``bronze-data-structure.md``; all but one in the sibling dir)
---------------------------------------------------------------------------
- **Read, through ``h1b_lca_positions``' reader and rules**: the 24 FY2020-FY2025
  disclosure workbooks (its DuckDB -> cached-parquet reader, file profiles,
  quarter-file union and CASE_NUMBER dedup, DOL's counting rule and national
  pins all run unchanged, from ``../h1b_lca_positions/``).
- **Read, here**: the six FY2020-FY2025 ``LCA_Worksites`` workbooks (same
  DuckDB streaming, a topic-local 8-column projection, cached beside the
  sibling's under ``$H1B_LCA_XLSX_CACHE_DIR``), the sibling's Census Geocoder
  answers and TIGER county boundaries, and this topic's own
  ``census_geocoder_worksites.csv`` - the secondary-site addresses the sibling's
  file did not already hold (``geocode_worksites.py`` sends only those).
- **Not read**: the FY2026 Q3 disclosure file and ``LCA_Worksites_FY_2026_Q3``.
  DOL's FY2026 Q3 worksites extract is incomplete (rows for 77% of the year's
  cases; 36,805 cases miss their first worksite), so FY2026 is excluded until
  DOL posts the full-year files.

Measure family (data-cleaning-standards §2a): ONE - a certified LCA that lists
a Georgia secondary worksite. ``num_applications`` (unit count) is the KEY
METRIC: it is the only exact count, because every LCA counted demonstrably
lists a Georgia site. ``num_positions_certified`` (the positions DOL certified
on those LCAs, its rule) is a same-event variant and an UPPER BOUND on the
positions that may work in Georgia: an LCA's positions may work at any of its
sites, and DOL's worksite file repeats the LCA's full position count at each
site (``WORKSITE_WORKERS`` = ``TOTAL_WORKER_POSITIONS`` on 99.8% of the
single-Georgia-site LCAs), so no share can be attributed to the Georgia site.
The key-metric choice is not arbitrary (the LCA count is exact, the position
count is a bound), so the two stay together (§4c: a ``count`` key metric has no
``metric_component``).

Gold shape (the sibling's shape without ``case_status``)
--------------------------------------------------------
- ``year`` = the federal fiscal year of DOL's determination (the sibling's
  fiscal-year union and dedup), FY2020-FY2025. No ``month``.
- **Certified LCAs only** - DOL's certified applications (``certified`` and
  ``certified_withdrawn`` in the sibling: certified in the year, including those
  withdrawn later that year). The FY2020 worksites file carries no withdrawn or
  denied cases and FY2021's only some, so a status breakdown would not be
  comparable across years.
- **state rows** (``county_fips`` NULL): ``year`` x ``occupation_group`` (the
  sibling's 6 + ``all``) x ``visa_class`` (4 + ``all``), full cross product (35
  cells a year); every empty cell is a real 0. An LCA counts once.
- **county rows**: the complete 159-county x year grid, categoricals ``all``.
  An LCA counts ONCE IN EACH Georgia county where it lists a worksite, so county
  rows are NOT additive: DOL's worksite file carries no listing order (its
  first row is the LCA's first worksite on only ~53% of multi-site cases, the
  rest arbitrary), so there is no "first Georgia site" to choose, and any other
  single-county rule would be arbitrary. About 2% of the LCAs list Georgia sites
  in two or more counties; the per-year excess of the county sum over the state
  row is pinned and stated in limitations and ``usage``.
- Exempt from the domain's disclosure rule (rows are LCAs, not people); zeros
  are real and nothing is NULL.

Key decisions (each recorded on the manifest)
---------------------------------------------
- **Year join**: each fiscal year's deduplicated certified LCAs join to the SAME
  year's worksites file by CASE_NUMBER. That file holds rows for every
  certified LCA of the year from FY2021 (FY2023: all but 8) and for 98.4% of
  FY2020's (9,095 certified LCAs have no rows): pinned per year
  (``EXPECTED_COVERAGE``) and disclosed. **FY2020 is not comparable with later
  years**: DOL's FY2020 filings list a second worksite on 19.7% of certified
  LCAs (about 10% of those decided October 2019 - March 2020) against 40-44%
  from FY2021, and a Georgia secondary site exists only on a multi-site LCA;
  pinned (``EXPECTED_MULTI_SITE``) and stated first in limitations. The
  FY2024/FY2025 files also carry some cases DOL decided in the next fiscal year;
  they join to nothing here and are counted in their own year.
- **Georgia site** = ``WORKSITE_STATE == 'GEORGIA'`` exactly (the worksites
  files spell states out); a padded or abbreviated variant stops the run. The
  first worksite is outside Georgia = the disclosure file's ``WORKSITE_STATE``
  is not ``GA`` (and is never blank on these LCAs: asserted).
- **County of each Georgia site**, the sibling's chain: ``WORKSITE_COUNTY`` ->
  the shared normalizer and the sibling's local spellings -> the fail-closed
  ``add_georgia_county_fips`` -> the street-address rule
  (``place_by_certain_address``, over both geocode files, with the sibling's
  2020 TIGER boundaries) -> the certain-only ZIP override for rows the address
  did not settle -> for a blank county (DOL's FY2025 Q4 blackout), the ZIP's
  population-dominant county. Counts pinned per year; every move on the
  manifest. A site no rule can place counts at state grain only.
- **occupation_group / visa_class**: the sibling's maps and guards
  (``map_occupation_group``, ``map_visa_class``), from the disclosure row.
- **§4b**: no masks. Positions are integers >= 1 on every LCA (the sibling's
  parse guard); no wage is read.

Quality checks (§15b, ``build_quality_checks``): Georgia totals pinned per year
(LCAs, positions); each categorical's parts sum to its ``all`` (both metrics);
complete grids (35 state + 159 county rows a year); county categoricals ``all``;
no year gaps; metrics never NULL; positions >= LCAs everywhere and no LCAs <=>
no positions; the county sum minus the state row equals the pinned multi-county
excess less the unplaced LCAs, per year and metric.

Usage:
    uv run python -m src.etl.immigration.dol_oflc.h1b_lca_secondary_worksites.transform
"""

from __future__ import annotations

import gc
import hashlib
import json
import logging
import time
from dataclasses import dataclass
from pathlib import Path

import duckdb
import polars as pl

from src.etl.immigration._grid import (
    ALL,
    complete_grid,
    cube_aggregate,
    fill_grid,
    georgia_county_fips,
)
from src.etl.immigration.dol_oflc._oflc_shared import (
    COUNTY_BOUNDARIES_FILENAME,
    GEOCODE_FILENAME,
    add_georgia_county_fips,
    address_column_prose,
    address_placement_counts,
    address_placement_facts,
    address_placement_prose,
    address_settled_expr,
    county_override_column_prose,
    county_override_counts,
    county_override_facts,
    county_override_prose,
    geocode_county_distances,
    load_worksite_geocodes,
    normalize_worksite_county_expr,
    override_certain_county_conflicts,
    parse_number_expr,
    place_by_certain_address,
    recover_county_from_zip,
    worksite_address_parts,
    zip_rule_address_agreement,
)
from src.etl.immigration.dol_oflc.h1b_lca_positions import transform as sibling
from src.utils.metadata import write_data_dictionary
from src.utils.transformers import (
    IMMIGRATION_DETAIL_LEVEL_FILES,
    TransformManifest,
    assert_no_natural_key_collisions,
    deduplicate_by_levels,
    export_to_parquet,
    harmonize_columns,
    null_aggregate_geography,
    validate_output,
)
from src.utils.validators import (
    IMMIGRATION_DOMAIN_CONFIG,
    check_null_rate_spikes,
    run_topic_validation,
)

logger = logging.getLogger(__name__)

# =============================================================================
# 1. Configuration
# =============================================================================

TOPIC = "h1b_lca_secondary_worksites"
# This topic's own bronze: the structure doc (whose checksum table names the
# sibling's files by relative path) and the geocodes of the secondary-site
# addresses the sibling's geocode file did not already hold.
BRONZE_DIR = Path("data/bronze/immigration/dol_oflc/h1b_lca_secondary_worksites")
SIBLING_BRONZE_DIR = sibling.BRONZE_DIR
GOLD_DIR = Path("data/gold/immigration/h1b_lca_secondary_worksites")
SOURCE_URL = sibling.SOURCE_URL

# FY2026 is excluded: DOL's FY2026 Q3 worksites extract is incomplete (module
# docstring), so neither of its files is read.
FISCAL_YEARS: list[int] = [2020, 2021, 2022, 2023, 2024, 2025]
EXCLUDED_YEAR = 2026

# One LCA_Worksites workbook per fiscal year (the filenames are irregular, so
# they are listed, and the set on disk must equal these plus the unread one).
WORKSITES_FILES: dict[int, str] = {
    2020: "LCA_FY2020_Worksites.xlsx",
    2021: "LCA_Worksites_FY2021.xlsx",
    2022: "LCA_Worksites_FY2022_Q4.xlsx",
    2023: "LCA_Worksites_FY2023_Q4.xlsx",
    2024: "LCA_Worksites_FY2024_Q4.xlsx",
    2025: "LCA_Worksites_FY2025_Q4.xlsx",
}
WORKSITES_NOT_READ = "LCA_Worksites_FY_2026_Q3.xlsx"

# The worksites layout: one era, 22 columns in this order in every file
# (structure doc "LCA_Worksites files"); any other header stops the run.
WORKSITES_HEADER: list[str] = [
    "CASE_NUMBER",
    "WORKSITE_WORKERS",
    "SECONDARY_ENTITY",
    "SECONDARY_ENTITY_BUSINESS_NAME",
    "WORKSITE_ADDRESS1",
    "WORKSITE_ADDRESS2",
    "WORKSITE_CITY",
    "WORKSITE_COUNTY",
    "WORKSITE_STATE",
    "WORKSITE_POSTAL_CODE",
    "WAGE_RATE_OF_PAY_FROM",
    "WAGE_RATE_OF_PAY_TO",
    "WAGE_UNIT_OF_PAY",
    "PREVAILING_WAGE",
    "PW_UNIT_OF_PAY",
    "PW_TRACKING_NUMBER",
    "PW_WAGE_LEVEL",
    "PW_OES_YEAR",
    "PW_OTHER_SOURCE",
    "PW_OTHER_YEAR",
    "PW_SURVEY_PUBLISHER",
    "PW_SURVEY_NAME",
]
# The only worksite columns read. The secondary entity's business name, the
# second address line and every wage field are never projected. The street is
# read only to look up its geocode and is dropped before gold.
STREET_COL = "WORKSITE_ADDRESS1"
WORKSITES_READ: list[str] = [
    "CASE_NUMBER",
    "WORKSITE_WORKERS",
    "SECONDARY_ENTITY",
    STREET_COL,
    "WORKSITE_CITY",
    "WORKSITE_COUNTY",
    "WORKSITE_STATE",
    "WORKSITE_POSTAL_CODE",
]
WORKSITES_CACHE_VERSION = "1"
WORKSITES_PROJECTION_TAG = hashlib.sha256(
    json.dumps(["worksites", WORKSITES_CACHE_VERSION, WORKSITES_READ]).encode()
).hexdigest()[:10]
GEORGIA_STATE_NAME = "GEORGIA"  # the worksites files spell the state out

# -----------------------------------------------------------------------------
# Parse assertions, measured on the bronze. A mismatch stops the run.
# -----------------------------------------------------------------------------

# Per worksites file: (rows, distinct CASE_NUMBERs, Georgia rows, Georgia cases)
# - the structure doc's "LCA_Worksites files" table.
EXPECTED_WORKSITES_PROFILE: dict[int, tuple[int, int, int, int]] = {
    2020: (685_327, 549_531, 24_235, 20_653),
    2021: (785_881, 523_692, 27_475, 21_381),
    2022: (936_558, 626_084, 35_334, 27_930),
    2023: (803_849, 543_572, 31_323, 24_741),
    2024: (841_561, 570_641, 34_543, 26_642),
    2025: (897_289, 603_693, 34_345, 26_025),
}
WORKSITES_PROFILE_KEYS = ["rows", "cases", "georgia_rows", "georgia_cases"]

# Per fiscal year: (DOL-certified LCAs nationally under DOL's rule, of them with
# at least one row in the same year's worksites file). FY2020's file misses
# 9,095 certified LCAs and FY2023's 8; every other year is complete.
EXPECTED_COVERAGE: dict[int, tuple[int, int]] = {
    2020: (558_626, 549_531),
    2021: (507_235, 507_235),
    2022: (590_326, 590_326),
    2023: (508_103, 508_095),
    2024: (524_612, 524_612),
    2025: (561_507, 561_507),
}

# Per fiscal year: (DOL-certified LCAs with worksites rows, of them listing two
# or more worksites). DOL's FY2020 filings list additional worksites far less
# often - 19.7% of certified LCAs, about 10% of those decided October 2019 -
# March 2020, rising to 41% by September 2020 - against 40-44% from FY2021 (the
# raw FY2020 TOTAL_WORKSITE_LOCATIONS agrees, so this is how the LCAs were
# filed, not a gap in the extract). Georgia secondary worksites exist only on
# multi-site LCAs, so FY2020 is not comparable with later years (2026-09-26
# data review, Fix 1).
EXPECTED_MULTI_SITE: dict[int, tuple[int, int]] = {
    2020: (549_531, 108_347),
    2021: (507_235, 221_716),
    2022: (590_326, 253_482),
    2023: (508_095, 205_202),
    2024: (524_612, 207_835),
    2025: (561_507, 223_586),
}

# Per fiscal year: (certified LCAs whose first worksite is outside Georgia and
# that list a Georgia worksite, positions certified on them, their Georgia
# worksite rows). The Georgia statewide totals of this topic.
EXPECTED_SECONDARY: dict[int, tuple[int, int, int]] = {
    2020: (1_966, 4_068, 2_082),
    2021: (3_040, 3_833, 3_120),
    2022: (4_297, 5_274, 4_459),
    2023: (3_294, 4_122, 3_400),
    2024: (3_347, 3_600, 3_478),
    2025: (3_196, 3_494, 3_341),
}

# County placement of the Georgia worksite rows (the sibling's chain). Year ->
# (rows with no usable WORKSITE_COUNTY, rows placed by their street address,
# rows recovered from the ZIP, rows left unplaceable). Years not listed are
# (0, 0, 0, 0). FY2025: DOL's fourth-quarter blackout; the 2 unplaceable rows
# carry ZIP 30320 (the airport's unique ZIP, not a ZCTA).
# 2026-09-26: 15 blanks at addresses pinned by property records
# (ADDRESS_COUNTY_PINS) moved from the ZIP recovery to the address - among
# them the 7 at 5400 Laurel Springs Pkwy the ZIP had put in Gwinnett.
# 2026-09-27: 8 more blanks placed by the address (5 by the street parser, 3 by
# new pins), among them the row at 1932 Wynnton Rd (ZIP 31999, Aflac's own),
# which had been unplaceable.
EXPECTED_ZIP_RECOVERY: dict[int, tuple[int, int, int, int]] = {
    2025: (532, 438, 92, 2),
}

# Street-address rule on the Georgia worksite rows: year -> (DOL counties the
# address replaced, blank counties it filled, DOL counties it confirmed, DOL
# counties it disputes but cannot overturn alone, rows with no certain match).
# FY2025 includes 4849 Massachusetts Blvd (ZIP 30337), moved from DOL's Fulton to
# Clayton by Clayton's parcel records (ADDRESS_GEOCODE_CONFIRMATIONS, 2026-09-26).
# Later that day ADDRESS_COUNTY_PINS settled 490 formerly uncertain rows at
# addresses the geocoder cannot match that county tax-parcel records place (127
# moved from DOL's county, 15 blanks filled, 348 DOL counties confirmed).
# 2026-09-27: 276 more formerly uncertain rows settled: 185 by the street parser
# (read_street_line; 162 confirmed, 15 moved, 5 placed, 3 disputed) and 91 by
# the new landmark pins (85 confirmed, 3 moved, 3 placed).
EXPECTED_ADDRESS_PLACEMENT: dict[int, tuple[int, int, int, int, int]] = {
    2020: (97, 0, 1_668, 14, 303),
    2021: (218, 0, 2_386, 45, 471),
    2022: (256, 0, 3_517, 28, 658),
    2023: (200, 0, 2_698, 23, 479),
    2024: (164, 0, 2_891, 34, 389),
    2025: (110, 438, 2_266, 24, 503),
}

# Certain-only ZIP override on the rows the address did not settle: year ->
# (rows moved to the ZIP's county, "known conflicts" kept as stated).
# 2026-09-26: 3 known conflicts (FY2021, FY2023, FY2024) sit at addresses
# pinned by property records, settled before this rule runs.
# 2026-09-27: the FY2021 override's address is now read by the street parser
# and settled before this rule runs.
EXPECTED_COUNTY_OVERRIDES: dict[int, tuple[int, int]] = {
    2020: (2, 9),
    2021: (0, 4),
    2022: (1, 6),
    2023: (1, 6),
    2024: (2, 5),
    2025: (2, 4),
}

# County grain: year -> (LCAs placed in two or more Georgia counties, extra
# county-LCA pairs they add over one per LCA, LCAs with no placeable county).
# 2026-09-26: FY2025 +2 when property-record pins (ADDRESS_COUNTY_PINS) moved
# a worksite out of the county another of the LCA's worksites is in.
# 2026-09-27: FY2025 unplaceable LCAs 3 -> 2 (1932 Wynnton Rd is now pinned).
EXPECTED_MULTI_COUNTY: dict[int, tuple[int, int, int]] = {
    2020: (61, 65, 0),
    2021: (49, 50, 0),
    2022: (87, 87, 0),
    2023: (61, 63, 0),
    2024: (81, 81, 0),
    2025: (79, 86, 2),
}

# =============================================================================
# 2. Categoricals (the sibling's vocabularies)
# =============================================================================

CATEGORICALS = ["occupation_group", "visa_class"]
CATEGORICAL_VALUES: dict[str, list[str]] = {
    "occupation_group": sibling.OCCUPATION_GROUP_VALUES,
    "visa_class": sibling.VISA_CLASS_VALUES,
}
CATEGORICAL_BUDGET = 3_000
CERTIFYING_STATUSES = sibling.CERTIFYING_STATUSES

# =============================================================================
# 3. Gold schema
# =============================================================================

STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "occupation_group",
    "visa_class",
    "num_applications",
    "num_positions_certified",
    "detail_level",
]
TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "occupation_group": pl.Utf8,
    "visa_class": pl.Utf8,
    "num_applications": pl.Int64,
    "num_positions_certified": pl.Int64,
    "detail_level": pl.Utf8,
}
METRIC_COLUMNS = ["num_applications", "num_positions_certified"]
NATURAL_KEYS = ["year", "county_fips", *CATEGORICALS]
STATE_KEYS = ["year", *CATEGORICALS]
N_COUNTIES = 159

COUNT_AGGS = [
    pl.len().cast(pl.Int64).alias("num_applications"),
    pl.col("_certified").sum().cast(pl.Int64).alias("num_positions_certified"),
]


def _grid_size() -> int:
    size = 1
    for values in CATEGORICAL_VALUES.values():
        size *= len(values)
    return size


STATE_CELLS_PER_YEAR = _grid_size()

# =============================================================================
# 4. Worksites workbooks: DuckDB -> cached parquet, one workbook at a time
# =============================================================================


@dataclass(frozen=True)
class WorksitesSheet:
    """One worksites workbook's projected, all-string parquet and its read."""

    year: int
    path: Path
    parquet: Path
    sha256: str
    sheet_name: str
    declared_rows: int | None
    rows_read: int
    header: tuple[str, ...]
    from_cache: bool


def list_worksites_files() -> dict[int, Path]:
    """The six read workbooks by fiscal year; the set on disk is pinned."""
    on_disk = sorted(p.name for p in SIBLING_BRONZE_DIR.glob(sibling.WORKSITES_GLOB))
    expected = sorted([*WORKSITES_FILES.values(), WORKSITES_NOT_READ])
    if on_disk != expected:
        raise ValueError(f"worksites workbooks {on_disk} != expected {expected}")
    return {y: SIBLING_BRONZE_DIR / name for y, name in WORKSITES_FILES.items()}


def _convert_worksites(path: Path, target: Path) -> dict:
    """Stream one worksites workbook's projected columns to ``target``.

    The sibling's approach: ``read_xlsx(all_varchar, stop_at_empty)`` over sheet
    0 (the only sheet, asserted by ``_peek_workbook``), within the sibling's
    DuckDB memory budget. The header must be the 22-column layout exactly.
    """
    sheet_name, declared = sibling._peek_workbook(path)
    tmp = target.with_name(target.name + ".tmp")
    con = duckdb.connect()
    try:
        con.execute(
            f"SET memory_limit = {sibling._sql_str(sibling.DUCKDB_MEMORY_LIMIT)}"
        )
        con.execute(f"SET threads = {sibling.DUCKDB_THREADS}")
        con.execute(
            f"SET temp_directory = {sibling._sql_str(target.parent / 'duckdb_tmp')}"
        )
        con.execute("SET preserve_insertion_order = true")
        scan = (
            f"read_xlsx({sibling._sql_str(path)}, header = true, all_varchar = true, "
            "stop_at_empty = true)"
        )
        header = tuple(
            r[0] for r in con.execute(f"DESCRIBE SELECT * FROM {scan}").fetchall()
        )
        if list(header) != WORKSITES_HEADER:
            raise ValueError(f"{path.name}: header {header} != the worksites layout")
        select = ", ".join(sibling._sql_ident(c) for c in WORKSITES_READ)
        con.execute(
            f"COPY (SELECT {select} FROM {scan}) TO {sibling._sql_str(tmp)} "
            "(FORMAT parquet, COMPRESSION zstd)"
        )
        rows_read = con.execute(
            f"SELECT COUNT(*) FROM read_parquet({sibling._sql_str(tmp)})"
        ).fetchone()[0]
    finally:
        con.close()
    tmp.replace(target)
    return {
        "sheet_name": sheet_name,
        "declared_rows": declared,
        "rows_read": int(rows_read),
        "header": list(header),
    }


def load_worksites(year: int, path: Path) -> WorksitesSheet:
    """The workbook's cached parquet, converting it first on a cache miss."""
    sha = sibling._sha256(path)
    directory = sibling.cache_dir()
    directory.mkdir(parents=True, exist_ok=True)
    stem = f"{path.stem}.{sha[:16]}.{WORKSITES_PROJECTION_TAG}"
    parquet, sidecar = directory / f"{stem}.parquet", directory / f"{stem}.json"
    meta = None
    if parquet.exists() and sidecar.exists():
        meta = json.loads(sidecar.read_text())
        if meta.get("sha256") != sha:
            meta = None
    from_cache = meta is not None
    if meta is None:
        meta = {**_convert_worksites(path, parquet), "sha256": sha}
        tmp = sidecar.with_name(sidecar.name + ".tmp")
        tmp.write_text(json.dumps(meta, indent=1))
        tmp.replace(sidecar)
    return WorksitesSheet(
        year=year,
        path=path,
        parquet=parquet,
        sha256=sha,
        sheet_name=meta["sheet_name"],
        declared_rows=meta["declared_rows"],
        rows_read=meta["rows_read"],
        header=tuple(meta["header"]),
        from_cache=from_cache,
    )


def read_worksites(
    sheet: WorksitesSheet, manifest: TransformManifest, facts: dict
) -> pl.DataFrame:
    """Guard and profile one worksites file; return its Georgia rows.

    Read loss = rows DuckDB returned vs rows with a CASE_NUMBER (both pinned).
    A spelled-differently Georgia state (padded, ``GA``) stops the run - the
    exact match would drop it silently.
    """
    df = pl.read_parquet(sheet.parquet)
    state = pl.col("WORKSITE_STATE")
    stats = df.select(
        pl.len().alias("rows"),
        pl.col("CASE_NUMBER").n_unique().alias("cases"),
        (state == GEORGIA_STATE_NAME).sum().alias("georgia_rows"),
        pl.col("CASE_NUMBER")
        .filter(state == GEORGIA_STATE_NAME)
        .n_unique()
        .alias("georgia_cases"),
        pl.col("CASE_NUMBER").is_null().sum().alias("blank_case_number"),
        (
            state.str.strip_chars().str.to_uppercase().is_in([GEORGIA_STATE_NAME, "GA"])
            & (state != GEORGIA_STATE_NAME)
        )
        .sum()
        .alias("georgia_variants"),
    ).row(0, named=True)
    observed = tuple(stats[k] for k in WORKSITES_PROFILE_KEYS)
    if (
        observed != EXPECTED_WORKSITES_PROFILE[sheet.year]
        or sheet.rows_read != observed[0]
        or stats["blank_case_number"]
        or stats["georgia_variants"]
    ):
        raise ValueError(
            f"{sheet.path.name}: profile {stats} (rows read {sheet.rows_read}) != "
            f"expected {EXPECTED_WORKSITES_PROFILE[sheet.year]}"
        )
    with_case = stats["rows"] - stats["blank_case_number"]
    manifest.record_file(
        sheet.path, sheet.year, "worksites_22_columns", with_case, list(sheet.header)
    )
    manifest.record_read_loss(sheet.year, sheet.path.name, sheet.rows_read, with_case)
    # Bronze per year = disclosure rows (the sibling's profile_file) + these.
    manifest.record_bronze(sheet.year, with_case)
    facts["worksites_files"][str(sheet.year)] = {
        "file": sheet.path.name,
        "sha256": sheet.sha256,
        "sheet_name": sheet.sheet_name,
        "declared_rows": sheet.declared_rows,
        "rows_read": sheet.rows_read,
        **{k: stats[k] for k in WORKSITES_PROFILE_KEYS},
    }
    logger.info(
        f"FY{sheet.year} worksites: {stats['rows']:,} rows, "
        f"{stats['georgia_rows']:,} Georgia "
        f"({'cache' if sheet.from_cache else 'converted'})"
    )
    return df.with_columns(pl.lit(sheet.year, dtype=pl.Int32).alias("year"))


# =============================================================================
# 5. Certified LCAs with a Georgia secondary worksite
# =============================================================================


def certified_cases(
    year: int,
    files: list[sibling.DisclosureFile],
    manifest: TransformManifest,
    facts: dict,
) -> pl.DataFrame:
    """The year's deduplicated LCAs under DOL's rule (the sibling's steps).

    Every file guard, the union-and-deduplicate rule, the case_status rule and
    the national pins of ``h1b_lca_positions`` run unchanged; the year's
    DOL-certified LCAs are returned with the columns this topic needs.
    """
    through_quarter = max(f.quarter for f in files)
    frames = [
        sibling.profile_file(sibling.load_sheet(f), manifest, facts) for f in files
    ]
    cases = sibling.classify_year(
        sibling.dedup_fiscal_year(frames, year, manifest, facts), year, through_quarter
    )
    sibling.national_check(cases, year, facts)
    certified = cases.filter(pl.col("case_status").is_in(CERTIFYING_STATUSES))
    manifest.record_filtered(
        year,
        cases.height - certified.height,
        "not a DOL-certified LCA (withdrawn, denied, or certified in an earlier "
        "fiscal year and withdrawn in this one)",
    )
    out = certified.select(
        pl.lit(year, dtype=pl.Int32).alias("year"),
        "CASE_NUMBER",
        "case_status",
        "VISA_CLASS",
        "SOC_CODE",
        "_certified",
        "_requested",
        "_decision_date",
        pl.col("WORKSITE_STATE").alias("_first_state"),
    )
    del cases, frames
    gc.collect()
    return out


def secondary_sites(
    year: int,
    certified: pl.DataFrame,
    georgia_rows: pl.DataFrame,
    manifest: TransformManifest,
    facts: dict,
) -> pl.DataFrame:
    """Georgia worksite rows of certified LCAs whose first worksite is elsewhere.

    Joins the year's worksites file to the year's certified LCAs on
    CASE_NUMBER. Coverage (certified LCAs with any worksites row) is pinned;
    LCAs whose first worksite is in Georgia are the sibling's and are dropped.
    """
    all_cases = georgia_rows.select("CASE_NUMBER").unique()
    first_state = pl.col("_first_state")
    ga_first_variants = certified.filter(
        first_state.str.strip_chars().str.to_uppercase().is_in(["GA", "GEORGIA"])
        & (first_state != sibling.GEORGIA)
    )
    if ga_first_variants.height:
        raise ValueError(f"FY{year}: Georgia first-worksite spellings in disclosure")
    joined = georgia_rows.join(
        certified, on=["year", "CASE_NUMBER"], how="inner", maintain_order="left"
    )
    blank_first = joined.filter(first_state.is_null())
    if blank_first.height:
        raise ValueError(
            f"FY{year}: {blank_first['CASE_NUMBER'].n_unique()} certified LCAs with "
            "a Georgia worksite have no first-worksite state"
        )
    sites = joined.filter(first_state != sibling.GEORGIA)
    facts["coverage"].setdefault(str(year), {}).update(
        {
            "georgia_listing_cases_in_worksites_file": all_cases.height,
            "of_them_certified_this_year": joined["CASE_NUMBER"].n_unique(),
            "of_them_first_worksite_in_georgia": joined.filter(
                first_state == sibling.GEORGIA
            )["CASE_NUMBER"].n_unique(),
            "of_them_first_worksite_elsewhere": sites["CASE_NUMBER"].n_unique(),
        }
    )
    manifest.record_filtered(
        year,
        joined.height - sites.height,
        "Georgia worksite rows of LCAs whose FIRST worksite is in Georgia "
        "(counted in h1b_lca_positions)",
    )
    return sites


def coverage_check(
    year: int, certified: pl.DataFrame, worksites: pl.DataFrame, facts: dict
) -> None:
    """Certified LCAs with worksites rows, and those listing 2+ sites: pinned.

    The multi-site share is the comparability signal: a Georgia secondary
    worksite exists only on a multi-site LCA, and DOL's FY2020 filings list
    extra worksites far less often (``EXPECTED_MULTI_SITE``).
    """
    sites_per_case = worksites.group_by("CASE_NUMBER").len()
    joined = certified.join(sites_per_case, on="CASE_NUMBER", how="inner")
    observed = (certified.height, joined.height)
    if observed != EXPECTED_COVERAGE[year]:
        raise ValueError(
            f"FY{year}: certified LCAs / with worksites rows {observed} != "
            f"{EXPECTED_COVERAGE[year]}"
        )
    multi = (joined.height, joined.filter(pl.col("len") > 1).height)
    if multi != EXPECTED_MULTI_SITE[year]:
        raise ValueError(
            f"FY{year}: certified LCAs with rows / listing 2+ worksites {multi} != "
            f"{EXPECTED_MULTI_SITE[year]}"
        )
    by_month = (
        joined.group_by(pl.col("_decision_date").dt.strftime("%Y-%m").alias("m"))
        .agg((pl.col("len") > 1).mean().round(3).alias("share"))
        .sort("m")
    )
    facts["coverage"].setdefault(str(year), {}).update(
        {
            "dol_certified_lcas_national": observed[0],
            "with_worksites_rows": observed[1],
            "without_worksites_rows": observed[0] - observed[1],
            "share_with_rows": round(observed[1] / observed[0], 4),
            "listing_two_or_more_worksites": multi[1],
            "share_listing_two_or_more_worksites": round(multi[1] / multi[0], 4),
            "share_listing_two_or_more_by_decision_month": dict(by_month.iter_rows()),
        }
    )


def read_secondary_sites(manifest: TransformManifest, facts: dict) -> pl.DataFrame:
    """Every fiscal year in turn: the Georgia secondary-worksite rows."""
    by_year: dict[int, list[sibling.DisclosureFile]] = {}
    for dfile in sibling.list_disclosure_files():
        by_year.setdefault(dfile.fiscal_year, []).append(dfile)
    worksites_files = list_worksites_files()
    frames = []
    for year in FISCAL_YEARS:
        quarters = sorted(f.quarter for f in by_year[year])
        if quarters != [1, 2, 3, 4]:
            raise ValueError(f"FY{year}: quarter files {quarters}")
        certified = certified_cases(year, by_year[year], manifest, facts)
        worksites = read_worksites(
            load_worksites(year, worksites_files[year]), manifest, facts
        )
        coverage_check(year, certified, worksites, facts)
        georgia_rows = worksites.filter(pl.col("WORKSITE_STATE") == GEORGIA_STATE_NAME)
        manifest.record_filtered(
            year,
            worksites.height - georgia_rows.height,
            "worksites rows outside Georgia (WORKSITE_STATE != 'GEORGIA')",
        )
        frames.append(secondary_sites(year, certified, georgia_rows, manifest, facts))
        del certified, worksites
        gc.collect()
    logger.info(
        f"Skipped FY{EXCLUDED_YEAR}: its Q3 disclosure workbook and "
        f"{WORKSITES_NOT_READ} (incomplete worksites extract)"
    )
    return pl.concat(frames)


def georgia_worksite_addresses() -> pl.DataFrame:
    """Address parts of every Georgia secondary worksite row.

    For ``geocode_worksites`` only (it geocodes the distinct addresses the
    sibling's file does not hold); reads the bronze exactly as a run does and
    writes nothing.
    """
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)
    sites = read_secondary_sites(manifest, new_facts())
    return worksite_address_parts(
        sites, STREET_COL, "WORKSITE_CITY", "WORKSITE_POSTAL_CODE"
    )


def secondary_check(sites: pl.DataFrame, facts: dict) -> None:
    """Georgia totals (LCAs, positions, worksite rows) per year: pinned."""
    got = (
        sites.group_by("year")
        .agg(
            pl.col("CASE_NUMBER").n_unique().alias("lcas"),
            pl.len().alias("rows"),
        )
        .join(
            sites.unique(["year", "CASE_NUMBER"])
            .group_by("year")
            .agg(pl.col("_certified").sum().alias("positions")),
            on="year",
        )
        .sort("year")
    )
    observed = {
        int(y): (int(n), int(p), int(r))
        for y, n, r, p in got.select("year", "lcas", "rows", "positions").iter_rows()
    }
    if observed != EXPECTED_SECONDARY:
        raise ValueError(
            f"Georgia secondary (LCAs, positions, rows) {observed} != pinned "
            f"{EXPECTED_SECONDARY}"
        )
    facts["georgia_totals"] = {
        str(y): {
            "lcas": n,
            "positions_certified": p,
            "georgia_worksite_rows": r,
            "per_10k_certified_lcas_nationally": round(
                n / EXPECTED_COVERAGE[y][0] * 10_000, 1
            ),
        }
        for y, (n, p, r) in observed.items()
    }


def record_site_facts(sites: pl.DataFrame, facts: dict) -> None:
    """How the Georgia sites relate to their LCAs (documentation, not gold)."""
    workers = parse_number_expr("WORKSITE_WORKERS")
    per_lca = (
        sites.with_columns(workers.alias("_workers"))
        .group_by("year", "CASE_NUMBER")
        .agg(
            pl.len().alias("georgia_rows"),
            pl.col("_certified").first().alias("positions"),
            pl.col("_workers").sum().alias("georgia_workers"),
            (pl.col("SECONDARY_ENTITY") == "Y").any().alias("secondary_entity"),
            pl.col("_first_state").first().alias("first_state"),
        )
    )
    single = per_lca.filter(pl.col("georgia_rows") == 1)
    first_states = (
        per_lca.group_by("first_state")
        .len()
        .sort("len", "first_state", descending=[True, False])
        .head(10)
    )
    facts["site_profile"] = {
        "lcas": per_lca.height,
        "lcas_by_georgia_rows": dict(
            per_lca.group_by("georgia_rows")
            .len()
            .sort("georgia_rows")
            .select(pl.col("georgia_rows").cast(pl.Utf8), "len")
            .iter_rows()
        ),
        "single_site_lcas_workers_equal_positions": single.filter(
            pl.col("georgia_workers") == pl.col("positions")
        ).height,
        "single_site_lcas": single.height,
        "lcas_with_positions_1": per_lca.filter(pl.col("positions") == 1).height,
        "max_positions_on_one_lca": int(per_lca["positions"].max()),
        "lcas_placing_workers_with_a_secondary_entity_in_georgia": per_lca.filter(
            pl.col("secondary_entity")
        ).height,
        "first_worksite_states_top10": dict(first_states.iter_rows()),
    }


def new_facts() -> dict:
    """The empty facts record every run fills in (the sibling's keys too)."""
    return {
        **sibling.new_facts(),
        "worksites_files": {},
        "coverage": {},
    }


# =============================================================================
# 6. Categoricals and county placement (the sibling's rules)
# =============================================================================


def add_categoricals(
    sites: pl.DataFrame, manifest: TransformManifest, facts: dict
) -> pl.DataFrame:
    """occupation_group and visa_class per LCA via the sibling's maps + guards."""
    lcas = sites.unique(["year", "CASE_NUMBER"], keep="first").select(
        "year", "CASE_NUMBER", "VISA_CLASS", "SOC_CODE", "_certified"
    )
    lcas = sibling.map_occupation_group(
        sibling.map_visa_class(lcas, manifest, facts), manifest, facts
    )
    return sites.join(
        lcas.select("year", "CASE_NUMBER", *CATEGORICALS),
        on=["year", "CASE_NUMBER"],
        how="left",
        maintain_order="left",
    )


def load_geocodes() -> pl.DataFrame:
    """The sibling's geocode file plus this topic's (new addresses only)."""
    both = pl.concat(
        [load_worksite_geocodes(SIBLING_BRONZE_DIR), load_worksite_geocodes(BRONZE_DIR)]
    )
    if both["address_key"].is_duplicated().any():
        raise ValueError(
            f"{GEOCODE_FILENAME}: an address is in both this topic's and the "
            "sibling's geocode file"
        )
    return both


def place_by_address(
    sites: pl.DataFrame, manifest: TransformManifest, facts: dict
) -> pl.DataFrame:
    """The street-address rule on every Georgia worksite row (counts pinned)."""
    geocodes = load_geocodes()
    out = place_by_certain_address(
        sites,
        geocodes,
        street_col=STREET_COL,
        county_distances=lambda pairs: geocode_county_distances(
            geocodes, pairs, SIBLING_BRONZE_DIR / COUNTY_BOUNDARIES_FILENAME
        ),
    )
    got = address_placement_counts(out)
    if got != EXPECTED_ADDRESS_PLACEMENT:
        raise ValueError(
            "address placement (overridden, placed, confirmed, disputed, "
            f"uncertain) per year {got} != pinned {EXPECTED_ADDRESS_PLACEMENT}"
        )
    record = address_placement_facts(out, FISCAL_YEARS)
    record["zip_rule_agreement"] = zip_rule_address_agreement(out)
    for year, tally in record["by_year"].items():
        if tally["overridden"] - tally["pinned_moved"]:
            manifest.record_reclassified(
                int(year),
                tally["overridden"] - tally["pinned_moved"],
                "county_fips of a Georgia worksite row from its street address (a "
                "certain Census Geocoder match) where it differs from DOL's "
                "WORKSITE_COUNTY and a second sign agrees",
            )
        if tally["placed"] - tally["pinned_filled"]:
            manifest.record_reclassified(
                int(year),
                tally["placed"] - tally["pinned_filled"],
                "county_fips of a Georgia worksite row from its street address "
                "where DOL left WORKSITE_COUNTY blank",
            )
        if tally["pinned_moved"] + tally["pinned_filled"]:
            manifest.record_reclassified(
                int(year),
                tally["pinned_moved"] + tally["pinned_filled"],
                "county_fips of a Georgia worksite row from county tax-parcel "
                "records of a street address the geocoder cannot match "
                "(ADDRESS_COUNTY_PINS, or for a landmark site a parcel found by "
                "owner name or map location, ADDRESS_SITE_PINS) where it differs "
                "from DOL's WORKSITE_COUNTY or DOL left it blank",
            )
    facts["address_placement"] = record
    t = record["totals"]
    logger.info(
        f"Address placement: {t['certain']:,} of {t['rows']:,} Georgia worksite "
        f"rows certain; {t['overridden']} moved, {t['placed']} placed, "
        f"{t['confirmed']:,} confirmed, {t['disputed']} disputed; "
        f"{t['pinned']} pinned by property records"
    )
    return out.with_columns(
        address_settled_expr().alias("_address_settled"),
    ).drop(
        "address_status",
        "address_reason",
        "address_stated_fips",
        "address_geocode_fips",
        "address_stated_zip_share",
        "address_dol_county_distance_m",
        "address_corroboration",
    )


def override_counties(
    sites: pl.DataFrame, manifest: TransformManifest, facts: dict
) -> pl.DataFrame:
    """The certain-only ZIP override on rows the address did not settle."""
    out = override_certain_county_conflicts(sites, exempt_col="_address_settled")
    got = county_override_counts(out)
    if got != EXPECTED_COUNTY_OVERRIDES:
        raise ValueError(
            f"county overrides / known conflicts per year {got} != pinned "
            f"{EXPECTED_COUNTY_OVERRIDES}"
        )
    record = county_override_facts(out, FISCAL_YEARS)
    for year, tally in record["by_year"].items():
        if tally["overrides"]:
            manifest.record_reclassified(
                int(year),
                tally["overrides"],
                "county_fips of a Georgia worksite row overridden: DOL's "
                "WORKSITE_COUNTY has no 2020 population in the worksite ZIP, >= 99% "
                "of the ZIP lives in one other county, and the city confirms the ZIP",
            )
    facts["county_overrides"] = record
    return out.drop(
        "_address_settled",
        "county_override_status",
        "county_override_reason",
        "county_override_stated_fips",
        "county_override_zip_county_fips",
        "county_override_zip_share",
    )


def place_counties(
    sites: pl.DataFrame, manifest: TransformManifest, facts: dict
) -> pl.DataFrame:
    """WORKSITE_COUNTY -> county_fips through the sibling's chain (pinned)."""
    named = sites.with_columns(
        normalize_worksite_county_expr("WORKSITE_COUNTY").alias("_county_key")
    )
    local = named.filter(
        pl.col("_county_key").is_in(
            [*sibling.LOCAL_COUNTY_SPELLINGS, *sibling.NOT_A_COUNTY]
        )
    )
    facts["local_county_spellings"] = dict(
        local.group_by("WORKSITE_COUNTY").len().sort("WORKSITE_COUNTY").iter_rows()
    )
    out = add_georgia_county_fips(
        named.with_columns(sibling._county_name_expr().alias("_county_name")),
        "_county_name",
    ).with_columns(pl.col("county_fips").is_null().alias("_dol_blank"))
    blank = out.filter(pl.col("_dol_blank"))
    out = override_counties(place_by_address(out, manifest, facts), manifest, facts)
    out = recover_county_from_zip(
        out, "WORKSITE_POSTAL_CODE", share_col="_zip_county_share"
    )
    by_address = out.filter(
        pl.col("_dol_blank")
        & ~pl.col("county_from_zip")
        & pl.col("county_fips").is_not_null()
    )
    recovered = out.filter(pl.col("county_from_zip"))
    unplaced = out.filter(pl.col("county_fips").is_null())
    counts = {
        name: dict(frame.group_by("year").len().iter_rows())
        for name, frame in (
            ("b", blank),
            ("a", by_address),
            ("r", recovered),
            ("u", unplaced),
        )
    }
    got = {
        y: tuple(counts[k].get(y, 0) for k in ("b", "a", "r", "u"))
        for y in FISCAL_YEARS
    }
    got = {y: v for y, v in got.items() if any(v)}
    if got != EXPECTED_ZIP_RECOVERY:
        raise ValueError(
            f"blank/address/ZIP-recovered/unplaced rows {got} != pinned "
            f"{EXPECTED_ZIP_RECOVERY}"
        )
    for year, n in recovered.group_by("year").len().sort("year").iter_rows():
        manifest.record_reclassified(
            int(year),
            int(n),
            "county_fips of a Georgia worksite row recovered from its ZIP (the "
            "population-dominant county, 2020 Census crosswalk) where DOL left "
            "WORKSITE_COUNTY blank",
        )
    facts["zip_recovery"] = {
        str(y): {
            "blank_county_rows": v[0],
            "placed_by_address": v[1],
            "recovered_from_zip": v[2],
            "unplaced": v[3],
            "recovered_in_straddling_zips": recovered.filter(
                (pl.col("year") == y) & (pl.col("_zip_county_share") < 1)
            ).height,
            "unplaced_postal_codes": sorted(
                unplaced.filter(pl.col("year") == y)["WORKSITE_POSTAL_CODE"]
                .fill_null("(blank)")
                .unique()
                .to_list()
            ),
        }
        for y, v in got.items()
    }
    return out.drop(
        "county_from_zip", "_zip_county_share", "_county_name", "_dol_blank"
    )


# =============================================================================
# 7. Gold grains
# =============================================================================


def lca_frame(sites: pl.DataFrame) -> pl.DataFrame:
    """One row per LCA (state grain)."""
    return sites.unique(["year", "CASE_NUMBER"], keep="first").select(
        "year", "CASE_NUMBER", *CATEGORICALS, "_certified"
    )


def county_pairs(sites: pl.DataFrame) -> pl.DataFrame:
    """One row per (LCA, Georgia county where it lists a placed worksite)."""
    return (
        sites.filter(pl.col("county_fips").is_not_null())
        .unique(["year", "CASE_NUMBER", "county_fips"], keep="first")
        .select("year", "CASE_NUMBER", "county_fips", "_certified")
    )


def tally_county_grain(sites: pl.DataFrame, years: list[int]) -> dict[str, dict]:
    """Per year: how the county rows relate to the one-LCA-once state row.

    ``lcas_in_two_or_more_counties`` and the extra LCA-county pairs and
    positions they add (an LCA counts once in each county it lists), and the
    LCAs / positions with no placed county at all (state grain only).
    """
    pairs = county_pairs(sites)
    per = pairs.group_by("year", "CASE_NUMBER").agg(
        pl.len().alias("n"), pl.col("_certified").first().alias("pos")
    )
    unplaced = lca_frame(sites).join(
        per.select("year", "CASE_NUMBER"), on=["year", "CASE_NUMBER"], how="anti"
    )
    out: dict[str, dict] = {}
    for year in years:
        p = per.filter(pl.col("year") == year)
        u = unplaced.filter(pl.col("year") == year)
        out[str(year)] = {
            "lcas_in_two_or_more_counties": p.filter(pl.col("n") > 1).height,
            "extra_lca_county_pairs": int((p["n"] - 1).sum()),
            "extra_positions": int(((p["n"] - 1) * p["pos"]).sum()),
            "lcas_with_no_placed_county": u.height,
            "positions_with_no_placed_county": int(u["_certified"].sum()),
        }
    return out


def multi_county(sites: pl.DataFrame, facts: dict) -> None:
    """Record the county-grain tally; (multi, extra pairs, unplaced) pinned."""
    tally = tally_county_grain(sites, FISCAL_YEARS)
    got = {
        int(y): (
            v["lcas_in_two_or_more_counties"],
            v["extra_lca_county_pairs"],
            v["lcas_with_no_placed_county"],
        )
        for y, v in tally.items()
    }
    if got != EXPECTED_MULTI_COUNTY:
        raise ValueError(
            f"multi-county / extra pairs / unplaced LCAs {got} != pinned "
            f"{EXPECTED_MULTI_COUNTY}"
        )
    facts["county_grain"] = tally


def county_gaps(facts: dict) -> dict[int, tuple[int, int]]:
    """Per year: county sum minus state row (LCAs, positions) - the pinned gap."""
    return {
        int(y): (
            v["extra_lca_county_pairs"] - v["lcas_with_no_placed_county"],
            v["extra_positions"] - v["positions_with_no_placed_county"],
        )
        for y, v in facts["county_grain"].items()
    }


def build_state_rows(lcas: pl.DataFrame, years: pl.DataFrame) -> pl.DataFrame:
    """year x occupation_group x visa_class (+ `all`), zero-filled."""
    cube = cube_aggregate(lcas, ["year"], CATEGORICALS, COUNT_AGGS)
    grid = complete_grid(years, CATEGORICAL_VALUES)
    filled = fill_grid(grid, cube, STATE_KEYS, zero_cols=METRIC_COLUMNS)
    return filled.with_columns(
        pl.lit(None).cast(pl.Utf8).alias("county_fips"),
        pl.lit("state").alias("detail_level"),
    )


def build_county_rows(pairs: pl.DataFrame, years: pl.DataFrame) -> pl.DataFrame:
    """year x county_fips on the complete 159-county grid, categoricals `all`."""
    agg = (
        pairs.group_by("year", "county_fips")
        .agg(COUNT_AGGS)
        .with_columns([pl.lit(ALL).alias(c) for c in CATEGORICALS])
    )
    grid = complete_grid(
        years, {c: [ALL] for c in CATEGORICALS}, county_fips=georgia_county_fips()
    )
    filled = fill_grid(grid, agg, NATURAL_KEYS, zero_cols=METRIC_COLUMNS)
    return filled.with_columns(pl.lit("county").alias("detail_level"))


def build_gold(sites: pl.DataFrame) -> pl.DataFrame:
    years = pl.DataFrame({"year": FISCAL_YEARS}, schema={"year": pl.Int32})
    return pl.concat(
        harmonize_columns(
            [
                build_state_rows(lca_frame(sites), years),
                build_county_rows(county_pairs(sites), years),
            ],
            STANDARD_COLUMNS,
            TARGET_TYPES,
        )
    )


def assert_gold_totals(gold: pl.DataFrame, gaps: dict[int, tuple[int, int]]) -> None:
    """State totals = the pins; county sum - state = the pinned gap."""
    totals = (
        gold.filter(pl.all_horizontal([pl.col(c) == ALL for c in CATEGORICALS]))
        .group_by("year")
        .agg(
            [
                pl.col(m).filter(pl.col("county_fips").is_null()).sum().alias(f"s_{m}")
                for m in METRIC_COLUMNS
            ]
            + [
                pl.col(m)
                .filter(pl.col("county_fips").is_not_null())
                .sum()
                .alias(f"c_{m}")
                for m in METRIC_COLUMNS
            ]
        )
    )
    if sorted(totals["year"].to_list()) != FISCAL_YEARS:
        raise ValueError(f"gold years {sorted(totals['year'].to_list())} incomplete")
    for row in totals.iter_rows(named=True):
        y = row["year"]
        lcas, positions, _rows = EXPECTED_SECONDARY[y]
        if (row["s_num_applications"], row["s_num_positions_certified"]) != (
            lcas,
            positions,
        ):
            raise ValueError(f"FY{y}: gold state totals differ from the pins")
        got = tuple(row[f"c_{m}"] - row[f"s_{m}"] for m in METRIC_COLUMNS)
        if got != gaps[y]:
            raise ValueError(f"FY{y}: county minus state {got} != pinned {gaps[y]}")


# =============================================================================
# 8. Contract prose and quality checks
# =============================================================================


def _values_sql(rows: dict[int, tuple]) -> str:
    return ", ".join(
        f"({y}, {', '.join(str(v) for v in vals)})" for y, vals in sorted(rows.items())
    )


ALL_CELLS_SQL = " AND ".join(f"{c} = '{ALL}'" for c in CATEGORICALS)


def _plural(n: int, word: str) -> str:
    return f"{n:,} {word}" + ("" if n == 1 else "s")


def _state_total_check() -> dict:
    pins = {y: (n, p) for y, (n, p, _r) in EXPECTED_SECONDARY.items()}
    prose = "; ".join(f"FY{y} {n:,} / {p:,}" for y, (n, p) in sorted(pins.items()))
    return {
        "name": "state_totals_match_bronze",
        "description": (
            "The Georgia total (state row, every categorical 'all') equals, for "
            f"LCAs / positions certified, {prose}, with no other year - the "
            "certified LCAs whose first worksite is outside Georgia and that list "
            "a Georgia worksite, pinned from the bronze."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM (SELECT e.year IS NULL AS extra, g.n IS NULL AS "
            "missing, g.n <> e.n OR g.p <> e.p AS differs FROM (VALUES "
            f"{_values_sql(pins)}) AS e(year, n, p) FULL OUTER JOIN (SELECT year, "
            "num_applications AS n, num_positions_certified AS p FROM {object} "
            f"WHERE county_fips IS NULL AND {ALL_CELLS_SQL}) AS g ON e.year = "
            "g.year) WHERE extra OR missing OR differs"
        ),
        "mustBe": 0,
    }


def _partition_check(axis: str) -> dict:
    others = [c for c in CATEGORICALS if c != axis]
    n_parts = len(CATEGORICAL_VALUES[axis]) - 1
    totals = ", ".join(
        f"MAX(CASE WHEN {axis} = '{ALL}' THEN {m} END) AS t_{m}, "
        f"SUM(CASE WHEN {axis} <> '{ALL}' THEN {m} END) AS p_{m}"
        for m in METRIC_COLUMNS
    )
    mismatch = " OR ".join(
        f"t_{m} IS NULL OR p_{m} IS NULL OR t_{m} <> p_{m}" for m in METRIC_COLUMNS
    )
    return {
        "name": f"{axis}_parts_sum_to_all",
        "description": (
            f"State rows: for every year and every {', '.join(others)} value, the "
            f"{axis} = 'all' row equals the sum of its {n_parts} parts exactly, for "
            "both metrics (each LCA has exactly one value). Conditional-aggregation "
            "pivot, one scan."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM (SELECT year, {', '.join(others)}, {totals}, "
            f"COUNT(CASE WHEN {axis} <> '{ALL}' THEN 1 END) AS n_parts "
            "FROM {object} WHERE county_fips IS NULL "
            f"GROUP BY year, {', '.join(others)}) "
            f"WHERE n_parts <> {n_parts} OR {mismatch}"
        ),
        "mustBe": 0,
    }


def _county_gap_check(gaps: dict[int, tuple[int, int]]) -> dict:
    prose = "; ".join(f"FY{y} {a:+,} / {p:+,}" for y, (a, p) in sorted(gaps.items()))
    return {
        "name": "county_rows_exceed_state_by_pinned_multi_county_excess",
        "description": (
            "County rows are NOT additive: an LCA counts once in each Georgia "
            "county where it lists a worksite. Per year, the sum of the 159 "
            "county rows minus the state row equals, for LCAs / positions "
            f"certified, {prose} - the extra counts of LCAs listing sites in two "
            "or more counties, less the LCAs with no placeable county (state "
            "grain only)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, "
            + ", ".join(
                f"SUM(CASE WHEN county_fips IS NOT NULL THEN {m} END) - "
                f"MAX(CASE WHEN county_fips IS NULL THEN {m} END) AS d_{m}"
                for m in METRIC_COLUMNS
            )
            + f" FROM {{object}} WHERE {ALL_CELLS_SQL} GROUP BY year) AS t FULL "
            f"OUTER JOIN (VALUES {_values_sql(gaps)}) AS e(year, a, p) ON t.year = "
            "e.year WHERE t.year IS NULL OR e.year IS NULL OR d_num_applications "
            "IS NULL OR d_num_applications <> e.a OR d_num_positions_certified <> "
            "e.p"
        ),
        "mustBe": 0,
    }


def _structure_checks() -> list[dict]:
    return [
        {
            "name": "grids_complete_every_year",
            "description": (
                f"Structural: every year carries {STATE_CELLS_PER_YEAR} state rows "
                "(the full occupation_group x visa_class cross product) and "
                f"{N_COUNTIES} county rows, one per Georgia county."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, "
                "COUNT(CASE WHEN county_fips IS NULL THEN 1 END) AS s, "
                "COUNT(county_fips) AS c, COUNT(DISTINCT county_fips) AS dc "
                "FROM {object} GROUP BY year) "
                f"WHERE s <> {STATE_CELLS_PER_YEAR} OR c <> {N_COUNTIES} "
                f"OR dc <> {N_COUNTIES}"
            ),
            "mustBe": 0,
        },
        {
            "name": "county_rows_categoricals_all",
            "description": (
                "County rows are annual totals: occupation_group and visa_class are "
                "'all' on every county row."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE county_fips IS NOT NULL AND "
                f"NOT ({ALL_CELLS_SQL})"
            ),
            "mustBe": 0,
        },
        {
            "name": "no_year_gaps",
            "description": "Structural: the covered fiscal years are contiguous.",
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM (SELECT COUNT(DISTINCT year) AS n, "
                "MIN(year) AS lo, MAX(year) AS hi FROM {object}) "
                "WHERE n <> hi - lo + 1"
            ),
            "mustBe": 0,
        },
        {
            "name": "metrics_never_null",
            "description": (
                "No suppression and no missing cells: both metrics are published on "
                "every row, and an empty cell is a real zero."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE "
                + " OR ".join(f"{m} IS NULL" for m in METRIC_COLUMNS)
            ),
            "mustBe": 0,
        },
        {
            "name": "positions_at_least_lcas",
            "description": (
                "Every certified LCA covers at least one position, so positions "
                "certified >= LCAs in every cell, and a cell with no LCAs has no "
                "positions."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE num_positions_certified < "
                "num_applications OR (num_applications = 0 AND "
                "num_positions_certified <> 0)"
            ),
            "mustBe": 0,
        },
        {
            "name": "county_cell_at_most_state_total",
            "description": (
                "No county counts more LCAs or positions than the Georgia total of "
                "its year (each LCA counts at most once per county)."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT c.year FROM {object} c JOIN (SELECT "
                "year, num_applications AS n, num_positions_certified AS p FROM "
                f"{{object}} WHERE county_fips IS NULL AND {ALL_CELLS_SQL}) s ON "
                "c.year = s.year WHERE c.county_fips IS NOT NULL AND "
                "(c.num_applications > s.n OR c.num_positions_certified > s.p))"
            ),
            "mustBe": 0,
        },
    ]


def build_quality_checks(gaps: dict[int, tuple[int, int]]) -> list[dict]:
    """The §15b invariants (module docstring)."""
    return [
        _state_total_check(),
        *[_partition_check(axis) for axis in CATEGORICALS],
        _county_gap_check(gaps),
        *_structure_checks(),
    ]


def _fy2020_prose(facts: dict) -> str:
    """The FY2020 comparability break (multi-worksite filing share)."""
    cov = facts["coverage"]
    months = cov["2020"]["share_listing_two_or_more_by_decision_month"]
    first_half = [v for m, v in months.items() if m <= "2020-03"]
    later = [
        cov[str(y)]["share_listing_two_or_more_worksites"] for y in FISCAL_YEARS[1:]
    ]
    return (
        "FY2020 is not comparable with later years and understates Georgia "
        "secondary worksites: DOL's FY2020 filings list a second worksite far "
        "less often - on "
        f"{cov['2020']['share_listing_two_or_more_worksites']:.0%} of certified "
        f"LCAs, about {min(first_half):.0%}-{max(first_half):.0%} of those decided "
        "October 2019 - March 2020, against "
        f"{min(later):.0%}-{max(later):.0%} in every later year - so do not read "
        "the FY2020 to FY2021 rise as growth."
    )


def _coverage_prose(facts: dict) -> str:
    cov = facts["coverage"]
    fy20 = cov["2020"]
    partial = [
        f"FY{y} {v['without_worksites_rows']:,}"
        for y, v in sorted(cov.items())
        if v["without_worksites_rows"] and y != "2020"
    ]
    return (
        "Federal fiscal years (October 1 - September 30), not calendar years: "
        "`year` is the fiscal year of DOL's determination on the labor condition "
        "application (LCA), with each year's quarterly disclosure files unioned "
        "and deduplicated by case number exactly as in h1b_lca_positions. Only "
        "LCAs DOL counts as certified are included (certified in the year, "
        "including those the employer withdrew later that year); withdrawn and "
        "denied LCAs are not, because DOL's FY2020 worksite file lists none of "
        "them. The Georgia worksites come from DOL's separate annual LCA worksite "
        "files, which list every worksite of an LCA. "
        + _fy2020_prose(facts)
        + " The FY2020 worksite file also has no rows for "
        f"{fy20['without_worksites_rows']:,} of the year's "
        f"{fy20['dol_certified_lcas_national']:,} certified LCAs nationally "
        f"({1 - fy20['share_with_rows']:.1%})"
        + (
            f"; the other years are complete (missing: {', '.join(partial)})"
            if partial
            else "; the other years are complete"
        )
        + f". FY{EXCLUDED_YEAR} is not published: DOL's FY{EXCLUDED_YEAR} "
        "(third-quarter) worksite extract lists only about three quarters of the "
        "year's LCAs, so the year will be added when DOL posts the full-year "
        "files."
    )


def _scope_prose(facts: dict) -> str:
    sp = facts["site_profile"]
    top = ", ".join(
        f"{s} {n:,}" for s, n in list(sp["first_worksite_states_top10"].items())[:5]
    )
    return (
        "Scope: an LCA is counted here when its FIRST worksite - the one DOL "
        "reports as the state of employment - is outside Georgia and it lists "
        "at least one other worksite in Georgia. Such LCAs are NOT in "
        "h1b_lca_positions, which counts each LCA once at its first worksite; "
        "the two topics' LCAs never overlap, so h1b_lca_positions' certified "
        "applications (case_status 'certified' plus 'certified_withdrawn') plus "
        "this topic's num_applications are every certified LCA that lists a "
        "Georgia worksite. The first worksites are mostly in "
        f"{top} (LCAs, all years). An LCA is not a visa: certified positions are "
        "employer attestations approved before any USCIS petition, lottery or "
        "hire, and a listed worksite is a place the workers may be employed, not "
        "proof that anyone worked there."
    )


def _positions_prose(facts: dict) -> str:
    sp = facts["site_profile"]
    share = sp["single_site_lcas_workers_equal_positions"] / sp["single_site_lcas"]
    return (
        "`num_applications` (LCAs) is the headline: it is exact. "
        "`num_positions_certified` is the positions DOL certified on those LCAs "
        "and is an UPPER BOUND on the positions that may work in Georgia: an "
        "LCA's positions may work at any of its worksites, and DOL's worksite "
        "file repeats the LCA's full position count at every site (on "
        f"{share:.1%} of the LCAs with one Georgia site the Georgia site's "
        "worker count equals the LCA's positions), so no share of them can be "
        f"attributed to Georgia. {sp['lcas_with_positions_1']:,} of the "
        f"{sp['lcas']:,} LCAs are for one position; the largest is for "
        f"{sp['max_positions_on_one_lca']}. DOL counts these positions in the "
        "first worksite's state."
    )


def _county_prose(facts: dict, gaps: dict[int, tuple[int, int]]) -> str:
    cg = facts["county_grain"]
    multi = sum(v["lcas_in_two_or_more_counties"] for v in cg.values())
    total = sum(v["lcas"] for v in facts["georgia_totals"].values())
    unplaced = sum(v["lcas_with_no_placed_county"] for v in cg.values())
    gap_prose = "; ".join(f"FY{y} {a:+,} LCAs" for y, (a, _p) in sorted(gaps.items()))
    text = (
        "County rows count an LCA once in EACH Georgia county where it lists a "
        f"worksite, so they are not additive: {_plural(multi, 'LCA')} of "
        f"{total:,} ({multi / total:.1%}) list worksites in two or more Georgia "
        "counties and count in each, and the sum of the county rows differs from "
        f"the statewide row by {gap_prose}. DOL's worksite file gives no order "
        "among an LCA's worksites, so there is no 'first Georgia worksite' to "
        "choose. Use the statewide row for Georgia's total, never a sum of "
        "counties."
    )
    if unplaced:
        text += (
            f" {_plural(unplaced, 'LCA')} whose Georgia worksites have no "
            "placeable county count in the statewide rows only."
        )
    return text


def _placement_prose(facts: dict) -> str:
    rec = facts["zip_recovery"]
    blank = sum(v["blank_county_rows"] for v in rec.values())
    by_address = sum(v["placed_by_address"] for v in rec.values())
    recovered = sum(v["recovered_from_zip"] for v in rec.values())
    # county_override_prose writes "Georgia {noun}"; the address prose does not.
    text = (
        "Each Georgia worksite's county is placed with the rules of "
        "h1b_lca_positions, applied to every listed Georgia worksite rather than "
        "to the first worksite. "
        + address_placement_prose(facts["address_placement"], "Georgia worksite row")
        + " "
        + county_override_prose(
            facts["county_overrides"], "worksite row", after_address=True
        )
    )
    if blank:
        text += (
            f" DOL left the county blank on {_plural(blank, 'Georgia worksite row')} "
            "(its FY2025 fourth-quarter files omit counties): "
            f"{by_address:,} are placed by their street address and {recovered:,} "
            "in the county holding most of the population of their ZIP code (2020 "
            "Census crosswalk)."
        )
    return text


# Data Talk's narrator reads only the first 500 characters of limitations
# (src/datatalk/answerer.py), so the three caveats unique to this topic lead,
# in short whole sentences (2026-09-26 data review, Fix 2).
LEAD_CAVEATS = (
    "Three cautions. County rows count an LCA in every Georgia county where it "
    "lists a worksite, so never add counties up: use the statewide row for "
    "Georgia. Positions are an upper bound: an LCA's positions may work at any of "
    "its worksites, in any state. FY2020 is not comparable with later years: "
    "DOL's FY2020 filings list extra worksites about half as often, so the FY2020 "
    "to FY2021 rise is not growth."
)


def build_limitations(facts: dict, gaps: dict[int, tuple[int, int]]) -> str:
    return " ".join(
        [
            LEAD_CAVEATS,
            _scope_prose(facts),
            _coverage_prose(facts),
            _positions_prose(facts),
            _county_prose(facts, gaps),
            _placement_prose(facts),
            "`occupation_group` and `visa_class` are the LCA's, as in "
            "h1b_lca_positions (occupation from the SOC code, 2010 and 2018 SOC "
            "joined for software developers). County rows are totals only (both "
            "categoricals 'all'). No suppression: rows are LCAs (job slots), not "
            "people, so the domain's county small-cell rule does not apply and "
            "every zero is real. Employers, secondary-entity names, wages and "
            "street addresses are not published.",
        ]
    )


CONTRACT_DESCRIPTION = (
    "H-1B labor condition applications (LCAs) - and the H-1B1 (Chile, Singapore) "
    "and E-3 (Australia) applications on the same form - that the U.S. "
    "Department of Labor certified for a job whose FIRST worksite is outside "
    "Georgia but that also list a worksite in Georgia, by federal fiscal year: "
    "statewide by occupation group and visa program, and by the county of each "
    "listed Georgia worksite. These LCAs are the ones h1b_lca_positions (which "
    "counts each LCA at its first worksite) leaves out. From OFLC's LCA "
    "disclosure data and annual worksite files, FY2020-FY2025. The count of "
    "LCAs is exact; their positions are an upper bound on the positions that "
    "may work in Georgia, and a listed worksite is not proof of a hire."
)


def build_columns(facts: dict) -> list[dict]:
    """Contract column declaration - MUST follow STANDARD_COLUMNS minus detail_level."""
    return [
        {
            "name": "year",
            "type": "int32",
            "nullable": False,
            "example": 2025,
            "description": (
                "Federal fiscal year (October 1 - September 30; FY2025 = October 1, "
                "2024 - September 30, 2025) of DOL's determination on the LCA, NOT "
                f"the calendar year. FY{FISCAL_YEARS[0]}-FY{FISCAL_YEARS[-1]}; "
                f"FY{EXCLUDED_YEAR} is withheld until DOL's full-year worksite file "
                "(its partial extract is incomplete). FY2020 is not comparable with "
                "later years: DOL's FY2020 filings list extra worksites about half "
                "as often (see limitations)."
            ),
        },
        {
            "name": "county_fips",
            "type": "string",
            "example": "13121",
            "description": (
                "5-digit FIPS of a Georgia county where the LCA lists a worksite. "
                "NULL on statewide rows. An LCA listing worksites in several "
                "Georgia counties counts in each, so county rows do not sum to the "
                "statewide row (see limitations). "
                + address_column_prose(facts["address_placement"], "worksite row")
                + " "
                + county_override_column_prose(
                    facts["county_overrides"], "worksite row"
                )
                + " Where DOL left the county blank (FY2025 fourth quarter) it "
                "comes from the street address or, failing that, the ZIP code's "
                "population-dominant county."
            ),
        },
        {
            "name": "occupation_group",
            "type": "string",
            "nullable": False,
            "validValues": sibling.OCCUPATION_GROUP_VALUES,
            "example": ALL,
            "label": "Occupation Group",
            "short_description": (
                "Occupation group of the job (SOC): software developers, other "
                "computer/math, engineering, management/business, "
                "education/health, other, all."
            ),
            "description": (
                "Occupation group of the LCA's job, from its SOC code, with the "
                "groups of h1b_lca_positions: 'software_developers' (2018 SOC "
                "15-1252 and its 2010 predecessors 15-1132 / 15-1133), "
                "'other_computer_mathematical' (other SOC 15), "
                "'architecture_engineering' (SOC 17), 'management_business_finance' "
                "(SOC 11 and 13), 'education_health' (SOC 25, 29, 31), 'other', "
                "'all'. Statewide rows only; county rows are 'all'."
            ),
        },
        {
            "name": "visa_class",
            "type": "string",
            "nullable": False,
            "validValues": sibling.VISA_CLASS_VALUES,
            "example": ALL,
            "label": "Visa Program",
            "short_description": (
                "LCA program: H-1B, H-1B1 Chile, H-1B1 Singapore, E-3, all."
            ),
            "description": (
                "The program the LCA supports: 'h1b', 'h1b1_chile', "
                "'h1b1_singapore', 'e3_australia'; 'all' = every program. Filter "
                "to 'h1b' for H-1B alone. Statewide rows only; county rows are "
                "'all'."
            ),
        },
        {
            "name": "num_applications",
            "type": "int64",
            "unit": "count",
            "key_metric": True,
            "example": 3196,
            "label": "LCAs Listing a Georgia Secondary Worksite",
            "short_description": (
                "Certified LCAs whose first worksite is outside Georgia that list "
                "a Georgia worksite."
            ),
            "description": (
                "Number of labor condition applications DOL certified in the "
                "fiscal year (DOL's rule: certified, including those withdrawn "
                "later the same year) whose first worksite is outside Georgia and "
                "that list at least one Georgia worksite; on a county row, those "
                "listing a worksite in that county. Exact. None of these LCAs is "
                "in h1b_lca_positions."
            ),
        },
        {
            "name": "num_positions_certified",
            "type": "int64",
            "unit": "count",
            "example": 3494,
            "label": "Positions on Those LCAs",
            "short_description": (
                "Positions certified on those LCAs - an upper bound on the "
                "positions that may work in Georgia."
            ),
            "description": (
                "Worker positions DOL certified on those LCAs (TOTAL_WORKER_POSITIONS, "
                "DOL's counting rule). An UPPER BOUND on the positions that may "
                "work in Georgia: the positions may work at any of the LCA's "
                "worksites in any state, and DOL lists the full count at each "
                "site, so no Georgia share can be separated. DOL counts these "
                "positions in the first worksite's state, not Georgia."
            ),
        },
    ]


def emit_contract(facts: dict, gaps: dict[int, tuple[int, int]]) -> None:
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        title="H-1B LCAs Listing a Georgia Secondary Worksite",
        summary=(
            "H-1B (and H-1B1/E-3) labor condition applications certified for jobs "
            "based outside Georgia that also list a Georgia worksite, each fiscal "
            "year, statewide and by county."
        ),
        description=CONTRACT_DESCRIPTION,
        usage=(
            "Star-schema fact table. State rows (county_fips NULL) carry the full "
            "occupation_group x visa_class cross product with 'all' totals - "
            "filter both to 'all' for Georgia's total. County rows (both 'all') "
            "are on a complete 159-county grid with real zeros, and are NOT "
            "additive: an LCA listing worksites in two Georgia counties counts in "
            "both, so never sum county rows to get Georgia's total. `year` is the "
            "federal fiscal year. Pair with h1b_lca_positions (LCAs whose first "
            "worksite is in Georgia) for every certified LCA listing a Georgia "
            "worksite. Read directly with DuckDB over Parquet."
        ),
        columns=build_columns(facts),
        source=(
            "U.S. Department of Labor, Employment and Training Administration, "
            "Office of Foreign Labor Certification: LCA (H-1B, H-1B1, E-3) program "
            "disclosure data and LCA worksite files (Performance Data), "
            "FY2020-FY2025"
        ),
        source_url=SOURCE_URL,
        update_frequency="annual",
        year_range=(FISCAL_YEARS[0], FISCAL_YEARS[-1]),
        limitations=build_limitations(facts, gaps),
        quality_checks=build_quality_checks(gaps),
        suppressed_to_null=False,
        zero_is_real=True,
        default_detail="states",
        # County rows overlap (an LCA listing several Georgia counties counts
        # in each), so a sum across counties is never a total: machine-readable
        # for the serving faces (REST/MCP/Data Talk/Data Explorer).
        non_additive=[
            {
                "column": "county_fips",
                "reason": (
                    "An LCA listing worksites in several Georgia counties counts "
                    "in each county, so county rows add up to more LCAs (and "
                    "positions) than the statewide row."
                ),
            }
        ],
        search_aliases={
            "en": [
                "second worksite",
                "additional worksites",
                "out-of-state employers",
                "multi-site H-1B",
                "H-1B visas",
                "work visas",
                "skilled immigrants",
                "migrant tech workers",
                "high-skilled immigration",
                "foreign workers",
            ],
            "es": [
                "segundo lugar de trabajo",
                "sitios de trabajo adicionales",
                "empleadores de otros estados",
                "visas H-1B",
                "visas de trabajo",
                "inmigrantes calificados",
                "migrantes calificados",
                "inmigración laboral",
                "trabajadores extranjeros",
            ],
        },
    )


# =============================================================================
# 9. main()
# =============================================================================


def record_notes(
    manifest: TransformManifest, facts: dict, gaps: dict[int, tuple[int, int]]
) -> None:
    manifest.add_note(
        "categorical_budget",
        {
            **{f"{c}_values_with_all": len(v) for c, v in CATEGORICAL_VALUES.items()},
            "product": STATE_CELLS_PER_YEAR,
            "budget": CATEGORICAL_BUDGET,
            "county_grain": "every categorical pinned to 'all' (no exception)",
        },
    )
    manifest.add_note(
        "county_sum_minus_state",
        {str(y): dict(zip(METRIC_COLUMNS, g, strict=True)) for y, g in gaps.items()},
    )
    manifest.add_note(
        "row_accounting",
        "Bronze per year = the four disclosure workbooks' rows plus the worksites "
        "workbook's rows. The explicit filters are steps over overlapping streams "
        "(quarter-file duplicates, non-certified LCAs, non-Georgia worksite rows, "
        "LCAs whose first worksite is in Georgia), and gold rows are aggregated "
        "cells (35 state + 159 county a year), so bronze minus filtered is not "
        "expected to equal gold.",
    )
    manifest.add_note(
        "key_metric_decision",
        "num_applications (certified LCAs) is exact; num_positions_certified is an "
        "upper bound on positions that may work in Georgia, because DOL's worksite "
        "file repeats the LCA's full position count at each site (site_profile).",
    )
    manifest.add_note(
        "files_not_read",
        f"FY{EXCLUDED_YEAR} Q3 disclosure file and {WORKSITES_NOT_READ} (incomplete "
        "extract; FY2026 excluded), the record-layout and selected-statistics "
        "PDFs, and the sibling's other bronze.",
    )
    for key in sorted(facts):
        manifest.add_note(key, facts[key])


def prepare_sites(manifest: TransformManifest, facts: dict) -> pl.DataFrame:
    """Georgia secondary-worksite rows with categoricals and counties placed."""
    sites = read_secondary_sites(manifest, facts)
    secondary_check(sites, facts)
    record_site_facts(sites, facts)
    sites = add_categoricals(sites, manifest, facts)
    sites = place_counties(sites, manifest, facts)
    # No identifier, address or free-text column survives past gold building.
    return sites.select(
        "year", "CASE_NUMBER", "county_fips", *CATEGORICALS, "_certified"
    )


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    started = time.monotonic()
    if STATE_CELLS_PER_YEAR > CATEGORICAL_BUDGET:
        raise ValueError(f"categorical cross product {STATE_CELLS_PER_YEAR} too big")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)
    facts = new_facts()

    # 1. Georgia secondary-worksite rows of certified LCAs, placed in counties.
    sites = prepare_sites(manifest, facts)
    multi_county(sites, facts)
    gaps = county_gaps(facts)

    # 2. Both grains as complete grids.
    combined = build_gold(sites)

    # 3. Geography nulling, collision guard, dedup (a formality on complete grids).
    combined = null_aggregate_geography(
        combined,
        "detail_level",
        IMMIGRATION_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    assert_no_natural_key_collisions(combined, NATURAL_KEYS, METRIC_COLUMNS)
    combined = deduplicate_by_levels(
        combined,
        {"county": NATURAL_KEYS, "state": STATE_KEYS},
        sort_col="num_applications",
    )

    # 4. No §4b masks. Hard totals, then pre-export sanity.
    assert_gold_totals(combined, gaps)
    spikes = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spikes.status != "pass":
        raise ValueError(f"unexpected NULL-rate spikes: {spikes.details}")
    validate_output(
        combined,
        required_non_null=["year", *CATEGORICALS, *METRIC_COLUMNS, "detail_level"],
    )

    # 5. Manifest, export.
    record_notes(manifest, facts, gaps)
    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    export_to_parquet(
        combined,
        GOLD_DIR,
        STANDARD_COLUMNS,
        detail_level_files=IMMIGRATION_DETAIL_LEVEL_FILES,
    )
    manifest.write(GOLD_DIR)

    # 6. Contract, then ALWAYS LAST: validate the gold against it.
    emit_contract(facts, gaps)
    run_topic_validation(GOLD_DIR)
    logger.info(
        f"{TOPIC} transform complete: {combined.height:,} rows in "
        f"{time.monotonic() - started:.0f}s"
    )


if __name__ == "__main__":
    main()

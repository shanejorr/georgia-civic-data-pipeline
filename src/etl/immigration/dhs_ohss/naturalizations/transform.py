"""Transform the DHS OHSS naturalization tables into a Georgia gold series.

Source: the DHS Office of Homeland Security Statistics (OHSS) Yearbook of
Immigration Statistics 2024, Naturalizations data tables. Bronze is one
workbook, `2026_0604_ohss_yearbook_naturalizations_fy2024.xlsx`. Two of its
nine sheets are read by name: `Table 23` (persons naturalized by state or
territory of residence, FY2015-FY2024) and `NATZSuppTable1` (Naturalizations
Supplemental Table 1: persons naturalized by state or territory of residence
and region and country of birth, FY2024). The other seven are national, CBSA
or demographic tables outside this topic's geography (structure doc, Gold
Schema Classification); they are listed on the manifest (`sheets_not_read`).

Measure family (data-cleaning-standards §2a): **ONE** (structure doc verdict
SINGLE TOPIC). Both sheets count the same event, a person naturalized (N-400
approved, oath taken) in the fiscal year at their state of residence, from
the same OHSS System of Record. Supplemental Table 1's totals equal Table
23's (818,570 nationally and 24,790 for Georgia in FY2024). The country rows
and the region rows are each a partition of that total. `num_naturalizations`
(unit count; the topic IS the headcount) is the key and only metric. It has
no components.

Gold shape (topic guidance, Shane 2026-09-23)
---------------------------------------------
`year` (federal fiscal year, no `month`) x `county_fips` (always NULL) x
`country_of_birth` x `region_of_birth`. State rows only (`states.parquet`):

- FY2015-FY2024: one row a year with `country_of_birth = region_of_birth =
  'all'`, the Table 23 Georgia value (OHSS's own rounded total).
- FY2024 adds the 28 served `country_of_birth` values (26 named countries,
  `other` and `unknown`) from the COUNTRY block of Supplemental Table 1, with
  `region_of_birth = 'all'`, and the 7 OHSS world regions from its REGION
  block, with `country_of_birth = 'all'`.

That is 45 rows. Georgia is Table 23's `Georgia` row and Supplemental Table
1's `Georgia` header column. It is never the COUNTRY-block row `Georgia`,
which is the country of birth (served as `other`). `Total`, `Other1`,
`Unknown` and every other state row or column are dropped. The national total
is read only as a parse cross-check.

`region_of_birth` (optional per the guidance; added)
----------------------------------------------------
The REGION block is a second, coarser partition of the same FY2024 total, and
the served country vocabulary cannot reproduce it: `other` (6,290) spans every
region, so Africa (3,740) or South America (2,290) cannot be rebuilt from the
served countries. Keeping the block preserves bronze granularity (the batch
rule). It also follows the census `foreign_born_population` precedent of
non-crossed `place_of_birth` / `region_of_birth` axes. The two axes are NEVER
crossed. Country rows carry `region_of_birth = 'all'` and region rows carry
`country_of_birth = 'all'`, because OHSS publishes no country x region cross.
`unknown` is on both axes and counts the same people: both are OHSS's
`Unknown` row (290). OHSS's `North America` holds Mexico, Central America and
the Caribbean as well as Canada. Georgia's FY2024 served Caribbean and Central
American countries alone (3,850) exceed its whole South America figure
(2,290), so they cannot sit there. `north_america` is therefore not the ACS
topic's `northern_america`, and the two slugs stay distinct on purpose.

Categoricals
------------
- `country_of_birth` comes from the shared `dhs_ohss/_countries.py`
  vocabulary, imported unchanged. `new_permanent_residents` uses it too, so
  the two legal-status topics serve the same enum. `served_country_map`
  resolves all 168 COUNTRY-block labels and fails closed: an unseen OHSS label
  stops the run. 26 labels map to served countries and `Unknown` maps to
  `unknown`. The other 141 map to `other`: OHSS's residual `All other
  countries2`, the country `Georgia`, dissolved states, `United States` and
  the rest. The effective per-label map is recorded on the manifest, so the
  `other` bucket is auditable.
- `region_of_birth` uses `REGION_OF_BIRTH_MAP`, which is strict.

Rounding, the `all` value and the `other` bucket
------------------------------------------------
OHSS rounds every cell to the nearest 10 and withholds nothing. A published 0
means 0-4; 21 of Georgia's 168 FY2024 country cells are 0. The contract says
`suppressed_to_null=False` (there is no NULL anywhere) and
`zero_is_real=False`.

- The `all` value is always OHSS's published total from Table 23, never a
  recomputed sum. Georgia's FY2024 country cells sum to 24,820 against the
  published 24,790. `country_rows_reconcile_to_total` bounds the gap by the
  worst-case rounding error: 5 per OHSS cell summed plus 5 for the total,
  5 x 169 = 845. The actual gap is 30 and is recorded on the manifest.
- A named country or `unknown` row is a single OHSS cell (asserted). The
  `other` row is the SUM of 141 rounded OHSS cells. It is not an
  OHSS-published figure, so its rounding error accumulates; `limitations`
  says so.
- The REGION block's 7 Georgia cells sum exactly to the published total in
  FY2024. The check allows 5 x 8 = 40.

Parse assertions (every figure the structure doc publishes)
-----------------------------------------------------------
Headers are located by their column-A text (`State or territory of residence`
/ `Region and country of birth`), never by row number. Table 23's year headers
must equal the span in its title, and Supplemental Table 1's fiscal year comes
from its title. Pinned values:

- Table 23: the Georgia and national series FY2015-FY2024 and the 56 data
  rows. Every cell is a multiple of 10.
- Supplemental Table 1: the 10,089 value cells (every one a multiple of 10),
  the Georgia total in both blocks, the 7 region values, and the 168 country
  rows with their sum, zero cells and the doc's top 15. The national total
  must equal Table 23's.

A mismatch stops the run.

Read-loss accounting: `read_bronze_file` reads only a workbook's first sheet,
so each in-scope sheet is read whole by name (`pl.read_excel`, all-string).
Its parsed row count is reconciled through `manifest.record_read_loss` to an
independent openpyxl count of the sheet's non-blank rows. A difference stops
the run.

Dedup tie-break
---------------
No two bronze sources emit the same gold key. Table 23 owns the (`all`,
`all`) rows, the COUNTRY block the (country, `all`) rows and the REGION block
the (`all`, region) rows. Both Supplemental Table 1 `Total` rows are
cross-checks and are never emitted. If two sources ever collided, Table 23,
the series of record, would win: `deduplicate_by_levels(...,
sort_col="source_rank")` ranks it highest. It runs after the collision guard
as a safety net and must remove nothing.

§4b: no masks. Every value is a non-negative published count (asserted at
parse).

Disclosure: exempt by name in
`IMMIGRATION_DOMAIN_CONFIG["disclosure_control"]["exempt_topics"]`. It is an
OHSS-published aggregate at state grain only, rounded to 10 by the publisher.

Quality checks authored (§15b): `county_fips` is always NULL; the `all` rows
are exactly Table 23's Georgia series, so the `all` value is the published
total; country and region are never crossed; a breakdown year carries the
complete country AND region sets; the country rows and the region rows each
reconcile to the total within rounding; `unknown` is equal on both axes;
every count is a multiple of 10; no count is NULL.

Usage:
    uv run python -m src.etl.immigration.dhs_ohss.naturalizations.transform
"""

from __future__ import annotations

import logging
import re
from pathlib import Path

import openpyxl
import polars as pl

from src.etl.immigration.dhs_ohss._countries import (
    ALL,
    COUNTRY_OF_BIRTH_VALUES,
    OTHER,
    SERVED_COUNTRIES,
    UNKNOWN,
    clean_label,
    country_slug,
    is_total_label,
    served_country_map,
)
from src.utils.metadata import write_data_dictionary
from src.utils.readers import list_bronze_files
from src.utils.transformers import (
    IMMIGRATION_DETAIL_LEVEL_FILES,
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
    IMMIGRATION_DOMAIN_CONFIG,
    check_null_rate_spikes,
    run_topic_validation,
)

logger = logging.getLogger(__name__)

# =============================================================================
# 1. Configuration
# =============================================================================

TOPIC = "naturalizations"
BRONZE_DIR = Path("data/bronze/immigration/dhs_ohss/naturalizations")
GOLD_DIR = Path("data/gold/immigration/naturalizations")
YEARBOOK_URL = "https://ohss.dhs.gov/topics/immigration/yearbook/2024"

GEORGIA = "Georgia"
NATIONAL = "Total"

# Yearbook sheets, addressed by name; headers located by their column-A text.
TABLE23_SHEET = "Table 23"
TABLE23_HEADER = "State or territory of residence"
TABLE23_TITLE_YEARS = re.compile(r"FISCAL YEARS (\d{4}) TO (\d{4})")
SUPP_SHEET = "NATZSuppTable1"
SUPP_HEADER = "Region and country of birth"
SUPP_TITLE_YEAR = re.compile(r"FISCAL YEAR (\d{4})\s*$")
SUPP_BLOCKS = ("REGION", "COUNTRY")
# Supplemental Table 1 layout: the three columns the reader selects by name
# (label, national total, the Georgia state column) must all be present.
SUPP_LAYOUT: dict[str, list[str]] = {
    "state_x_region_country": [SUPP_HEADER, NATIONAL, GEORGIA]
}

# OHSS rounds every cell to the nearest 10, so a cell is off by at most 5.
ROUNDING_UNIT = 10
MAX_CELL_ROUNDING_ERROR = ROUNDING_UNIT // 2

# =============================================================================
# 2. Normalization maps
# =============================================================================

# OHSS world region of birth (REGION block) -> gold value, in OHSS's order.
# OHSS's `North America` includes Mexico, Central America and the Caribbean
# (module docstring), so it keeps its own slug, distinct from the ACS
# topic's `northern_america`.
REGION_OF_BIRTH_MAP: dict[str, str] = {
    "Africa": "africa",
    "Asia": "asia",
    "Europe": "europe",
    "North America": "north_america",
    "Oceania": "oceania",
    "South America": "south_america",
    "Unknown": UNKNOWN,
}
REGION_OF_BIRTH_VALUES: list[str] = [ALL, *REGION_OF_BIRTH_MAP.values()]
COUNTRY_VALUES: list[str] = [ALL, *COUNTRY_OF_BIRTH_VALUES]
# Breakdown sizes (excluding `all`): 28 served countries, 7 OHSS regions.
N_COUNTRY_PARTS = len(COUNTRY_OF_BIRTH_VALUES)
N_REGION_PARTS = len(REGION_OF_BIRTH_MAP)

# =============================================================================
# 3. Output schema
# =============================================================================

METRIC_COLUMNS = ["num_naturalizations"]
STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "country_of_birth",
    "region_of_birth",
    *METRIC_COLUMNS,
    "detail_level",
]
TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "country_of_birth": pl.Utf8,
    "region_of_birth": pl.Utf8,
    "num_naturalizations": pl.Int64,
    "detail_level": pl.Utf8,
    "source_rank": pl.Int8,
}
NATURAL_KEYS = ["year", "county_fips", "country_of_birth", "region_of_birth"]
LEVEL_KEYS = {"state": ["year", "country_of_birth", "region_of_birth"]}
# Dedup safety net: Table 23, the series of record, wins (see docstring).
SOURCE_RANK = {"supp_region_block": 0, "supp_country_block": 1, "table_23": 2}

# =============================================================================
# 4. Expected values (from bronze-data-structure.md; the parse assertion)
# =============================================================================

# Table 23: Georgia and the national `Total` row, FY2015-FY2024.
EXPECTED_TABLE23_GEORGIA: dict[int, int] = {
    2015: 20_790,
    2016: 18_870,
    2017: 16_460,
    2018: 16_590,
    2019: 25_860,
    2020: 18_690,
    2021: 16_480,
    2022: 28_440,
    2023: 20_900,
    2024: 24_790,
}
EXPECTED_TABLE23_US: dict[int, int] = {
    2015: 730_260,
    2016: 753_060,
    2017: 707_270,
    2018: 761_900,
    2019: 843_590,
    2020: 628_250,
    2021: 813_860,
    2022: 969_380,
    2023: 878_460,
    2024: 818_570,
}
# `Total`, 50 states, DC, Guam, Puerto Rico, `Other1`, `Unknown`.
EXPECTED_TABLE23_ROWS = 56
# NATZSuppTable1: the Georgia column of both blocks, the whole sheet's value
# cells (rows 8-185 x 57 columns), and the national total cross-check.
EXPECTED_SUPP = {
    "year": 2024,
    "total": 24_790,
    "national_total": 818_570,
    "value_cells": 10_089,
    "country_rows": 168,
    "country_sum": 24_820,
    "zero_cells": 21,
}
EXPECTED_SUPP_REGIONS: dict[str, int] = {
    "Africa": 3_740,
    "Asia": 9_290,
    "Europe": 1_750,
    "North America": 7_360,
    "Oceania": 70,
    "South America": 2_290,
    "Unknown": 290,
}
EXPECTED_SUPP_TOP15: dict[str, int] = {
    "India": 2_520,
    "Mexico": 2_500,
    "Vietnam": 1_690,
    "Jamaica": 1_490,
    "Nigeria": 1_000,
    "Korea, South": 880,
    "Colombia": 640,
    "China, People's Republic": 580,
    "Brazil": 570,
    "Dominican Republic": 540,
    "Ethiopia": 520,
    "El Salvador": 500,
    "Philippines": 490,
    "Pakistan": 480,
    "Burma": 420,
}

# =============================================================================
# 5. Small helpers
# =============================================================================


def _clean(cell: object) -> str:
    """Collapse whitespace (incl. no-break spaces) in a cell; '' for None."""
    return re.sub(r"[\s\xa0]+", " ", str(cell) if cell is not None else "").strip()


def _clean_expr(expr: pl.Expr) -> pl.Expr:
    """`_clean` as a native polars string expression."""
    return expr.str.replace_all(r"[\s\xa0]+", " ").str.strip_chars()


def _to_count(expr: pl.Expr) -> pl.Expr:
    """All-string cell -> Int64; non-numeric text becomes NULL (then rejected)."""
    return expr.str.strip_chars().cast(pl.Int64, strict=False)


def sheet_row_counts(path: Path, sheets: list[str]) -> tuple[list[str], dict]:
    """Every sheet name, and each named sheet's non-blank rows (openpyxl).

    The row counts are the raw side of the read-loss reconciliation. They come
    from a second, independent reader, so a row the polars/fastexcel read
    dropped (or invented) shows up as a difference.
    """
    workbook = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        names = list(workbook.sheetnames)
        counts = {
            sheet: sum(
                1
                for row in workbook[sheet].iter_rows(values_only=True)
                if any(_clean(cell) for cell in row)
            )
            for sheet in sheets
            if sheet in names
        }
    finally:
        workbook.close()
    return names, counts


def read_sheet(path: Path, sheet: str) -> pl.DataFrame:
    """One sheet by name, headerless and all-string (codes and counts intact)."""
    return pl.read_excel(
        path, sheet_name=sheet, has_header=False, infer_schema_length=0
    )


def account_read_loss(
    path: Path,
    sheet: str,
    grid: pl.DataFrame,
    raw_rows: int,
    year: int,
    manifest: TransformManifest,
) -> None:
    """Parsed rows vs the independent non-blank count; any difference stops."""
    manifest.record_read_loss(year, f"{path.name} [{sheet}]", raw_rows, grid.height)
    if grid.height != raw_rows:
        raise ValueError(
            f"{path.name} [{sheet}]: parsed {grid.height} rows, openpyxl counts "
            f"{raw_rows} non-blank rows"
        )


def header_index(grid: pl.DataFrame, label: str, where: str) -> int:
    """Row index of the one row whose first cell is `label`."""
    first = grid.get_column(grid.columns[0]).to_list()
    hits = [i for i, v in enumerate(first) if _clean(v) == label]
    if len(hits) != 1:
        raise ValueError(f"{where}: expected one {label!r} header row, got {hits}")
    return hits[0]


def title_text(grid: pl.DataFrame, header_row: int) -> str:
    """The sheet's title lines: column A above the header row."""
    above = grid.get_column(grid.columns[0]).head(header_row).drop_nulls()
    return " ".join(_clean(v) for v in above)


def assert_rounded_counts(cells: pl.DataFrame, where: str) -> int:
    """Every cell numeric, non-negative and a multiple of 10; returns the count.

    OHSS publishes no suppression marker, so any non-numeric text is a misread
    cell. The multiple-of-10 test is what shows the rounding regime that
    `zero_is_real=False` rests on.
    """
    values = cells.unpivot()["value"]
    problems = {
        "non_numeric": values.null_count(),
        "negative": int((values < 0).sum()),
        "not_multiple_of_10": int((values % ROUNDING_UNIT != 0).sum()),
    }
    if any(problems.values()):
        raise ValueError(f"{where}: value cells fail the rounding regime {problems}")
    return values.len()


# =============================================================================
# 6. Table 23: Georgia's total per fiscal year
# =============================================================================


def _table23_values(
    grid: pl.DataFrame, header_row: int, year_cols: list[str], where: str
) -> pl.DataFrame:
    """The data rows (header to first footnote), labels cleaned, counts cast."""
    header = [_clean(c) for c in grid.row(header_row)]
    body = grid.slice(header_row + 1)
    body.columns = header
    # Rename coverage: the label column and one header per title year. The
    # workbook's year headers are integers, read here as their strings.
    layout = {"state_x_fiscal_year": [TABLE23_HEADER, *year_cols]}
    if detect_era_by_columns(body, layout) is None or header[1:] != year_cols:
        raise ValueError(f"{where}: header {header} != label + {year_cols}")
    body = body.rename({TABLE23_HEADER: "label"}).with_columns(
        _clean_expr(pl.col("label")).alias("label")
    )
    # Data rows fill every year column; the footnote rows below them carry
    # text in column A only. The data block is the leading run of full rows.
    is_full = pl.all_horizontal(pl.col(year_cols).is_not_null())
    full = body.select(is_full.alias("full"))["full"]
    n_data = int(full.cast(pl.Int8).cum_prod().sum())
    if full.slice(n_data).any():
        raise ValueError(f"{where}: a data row follows the footnotes")
    values = body.head(n_data).with_columns(_to_count(pl.col(year_cols)))
    assert_rounded_counts(values.select(year_cols), where)
    n_labels = values["label"].n_unique()
    if values.height != EXPECTED_TABLE23_ROWS or n_labels != values.height:
        raise ValueError(
            f"{where}: {values.height} data rows ({n_labels} distinct labels), "
            f"expected {EXPECTED_TABLE23_ROWS} distinct"
        )
    return values


def _series(values: pl.DataFrame, label: str, years: list[int], where: str) -> dict:
    """{year: value} for the one row labelled `label`."""
    hit = values.filter(pl.col("label") == label)
    if hit.height != 1:
        raise ValueError(f"{where}: {hit.height} {label!r} rows")
    return {y: int(hit[str(y)][0]) for y in years}


def read_table23(
    path: Path, raw_rows: int, manifest: TransformManifest, notes: dict
) -> pl.DataFrame:
    """Georgia's Table 23 row, unpivoted: one state total per fiscal year."""
    where = f"{path.name} [{TABLE23_SHEET}]"
    grid = read_sheet(path, TABLE23_SHEET)
    h = header_index(grid, TABLE23_HEADER, where)
    span = TABLE23_TITLE_YEARS.search(title_text(grid, h))
    if not span:
        raise ValueError(f"{where}: no 'FISCAL YEARS YYYY TO YYYY' in the title")
    years = list(range(int(span[1]), int(span[2]) + 1))
    year_cols = [str(y) for y in years]
    account_read_loss(path, TABLE23_SHEET, grid, raw_rows, years[-1], manifest)
    values = _table23_values(grid, h, year_cols, where)

    georgia = _series(values, GEORGIA, years, where)
    national = _series(values, NATIONAL, years, where)
    if georgia != EXPECTED_TABLE23_GEORGIA or national != EXPECTED_TABLE23_US:
        raise ValueError(f"{where}: Georgia {georgia} / U.S. {national} differ")
    # Rounding evidence: the 55 non-total rows vs OHSS's published total.
    parts = values.filter(pl.col("label") != NATIONAL).select(pl.col(year_cols).sum())
    notes["table_23"] = {
        "fiscal_years": [years[0], years[-1]],
        "data_rows": values.height,
        "georgia": {str(y): v for y, v in georgia.items()},
        "national_total": {str(y): v for y, v in national.items()},
        "national_rows_sum_minus_total": {
            str(y): int(parts[str(y)][0]) - national[y] for y in years
        },
    }

    # Row accounting: each fiscal year is one Table 23 column of 56 cells, of
    # which only Georgia's is kept (the national total is a cross-check).
    dropped = values.filter(pl.col("label") != GEORGIA)["label"]
    reason = (
        f"{TABLE23_SHEET} non-Georgia rows: the national Total, Other1 (other "
        "territories and Armed Forces posts), Unknown, and every other state"
    )
    logger.info(
        f"{TABLE23_SHEET}: FY{years[0]}-FY{years[-1]}, kept Georgia, dropped "
        f"{dropped.len()} rows per year (e.g. {dropped.head(5).to_list()})"
    )
    manifest.record_file(path, years[-1], TABLE23_SHEET, grid.height, [TABLE23_HEADER])
    for year in years:
        manifest.record_bronze(year, values.height)
        manifest.record_filtered(year, dropped.len(), reason)

    # Wide -> long: one row per fiscal year.
    return (
        values.filter(pl.col("label") == GEORGIA)
        .unpivot(on=year_cols, index="label", variable_name="year")
        .select(
            pl.col("year").cast(pl.Int32),
            pl.lit(None, dtype=pl.Utf8).alias("county_fips"),
            pl.lit(ALL).alias("country_of_birth"),
            pl.lit(ALL).alias("region_of_birth"),
            pl.col("value").alias("num_naturalizations"),
            pl.lit("state").alias("detail_level"),
            pl.lit(SOURCE_RANK["table_23"], dtype=pl.Int8).alias("source_rank"),
        )
    )


# =============================================================================
# 7. Supplemental Table 1: Georgia x region and x country of birth (FY2024)
# =============================================================================


def _supp_body(
    grid: pl.DataFrame, header_row: int, where: str
) -> tuple[pl.DataFrame, int]:
    """Georgia's block-tagged value rows, and the sheet's checked value cells."""
    header = [_clean(c) for c in grid.row(header_row)]
    if len(set(header)) != len(header):
        raise ValueError(f"{where}: duplicate header cells {header}")
    body = grid.slice(header_row + 1)
    body.columns = header
    # Rename coverage: label, national total and the Georgia column by name.
    if detect_era_by_columns(body, SUPP_LAYOUT) is None:
        raise ValueError(f"{where}: header lacks {SUPP_LAYOUT}")
    # Each row belongs to the block whose label row (REGION / COUNTRY) is the
    # last one above it. Value rows carry a national Total; the block-label
    # and footnote rows do not.
    label = _clean_expr(pl.col(SUPP_HEADER))
    body = body.with_row_index("row").with_columns(
        label.alias("label"),
        pl.when(label.is_in(SUPP_BLOCKS)).then(label).forward_fill().alias("block"),
    )
    data = body.filter(pl.col(NATIONAL).is_not_null())
    value_cols = header[1:]
    cells = assert_rounded_counts(
        data.select(_to_count(pl.col(value_cols))), f"{where} value cells"
    )
    # Every block is one contiguous run directly below its label row.
    runs = data.group_by("block").agg(
        pl.col("row").min().alias("first"),
        pl.col("row").max().alias("last"),
        pl.len().alias("n"),
    )
    starts = dict(
        body.filter(pl.col("label").is_in(SUPP_BLOCKS)).select("label", "row").rows()
    )
    if len(starts) != len(SUPP_BLOCKS) or any(
        r["block"] not in starts
        or r["first"] != starts[r["block"]] + 1
        or r["last"] - r["first"] + 1 != r["n"]
        for r in runs.iter_rows(named=True)
    ):
        raise ValueError(f"{where}: blocks {runs.to_dicts()} vs label rows {starts}")
    georgia = data.select(
        "block",
        "label",
        _to_count(pl.col(GEORGIA)).alias("value"),
        _to_count(pl.col(NATIONAL)).alias("national"),
    )
    return georgia, cells


def _split_blocks(ga: pl.DataFrame, where: str) -> dict[str, dict]:
    """Each block's opening `Total` and its member rows (label, value)."""
    blocks = {}
    for block in SUPP_BLOCKS:
        rows = ga.filter(pl.col("block") == block)
        labels = rows["label"].to_list()
        totals = [lab for lab in labels if is_total_label(lab)]
        if not labels or not is_total_label(labels[0]) or len(totals) != 1:
            raise ValueError(f"{where}: {block} block does not open with one Total")
        blocks[block] = {
            "total": int(rows["value"][0]),
            "national_total": int(rows["national"][0]),
            "rows": rows.slice(1).select("label", "value"),
        }
    return blocks


def _assert_supp(year: int, blocks: dict, value_cells: int, where: str) -> None:
    """The structure doc's figures for the Georgia column and the sheet."""
    regions, countries = blocks["REGION"]["rows"], blocks["COUNTRY"]["rows"]
    got = {
        "year": year,
        "total": blocks["COUNTRY"]["total"],
        "national_total": blocks["COUNTRY"]["national_total"],
        "value_cells": value_cells,
        "country_rows": countries.height,
        "country_sum": int(countries["value"].sum()),
        "zero_cells": int((countries["value"] == 0).sum()),
    }
    region_values = dict(regions.rows())
    top = {lab: v for lab, v in countries.rows() if lab in EXPECTED_SUPP_TOP15}
    problems = []
    if got != EXPECTED_SUPP:
        problems.append(f"{got} != {EXPECTED_SUPP}")
    if blocks["REGION"]["total"] != EXPECTED_SUPP["total"]:
        problems.append(f"REGION Total {blocks['REGION']['total']}")
    if region_values != EXPECTED_SUPP_REGIONS or regions.height != len(region_values):
        problems.append(f"regions {region_values}")
    if top != EXPECTED_SUPP_TOP15:
        problems.append(f"top 15 {top}")
    if countries["label"].n_unique() != countries.height:
        problems.append("duplicate country labels")
    if problems:
        raise ValueError(f"{where}: differs from the structure doc: {problems}")


def serve_countries(
    countries: pl.DataFrame, year: int, manifest: TransformManifest, notes: dict
) -> pl.DataFrame:
    """The 168 COUNTRY-block cells -> the 28 served values (shared vocabulary)."""
    country_map = served_country_map(countries["label"])
    mapped = countries.with_columns(
        pl.col("label")
        .replace_strict(country_map, return_dtype=pl.Utf8)
        .alias("country_of_birth")
    )
    manifest.record_categorical(
        "country_of_birth", country_map, mapped["label"], mapped["country_of_birth"]
    )
    served = (
        mapped.group_by("country_of_birth")
        .agg(
            pl.col("value").sum().alias("num_naturalizations"),
            pl.len().alias("ohss_cells"),
            (pl.col("value") == 0).sum().alias("zero_cells"),
        )
        .sort("country_of_birth")
    )
    if sorted(served["country_of_birth"]) != sorted(COUNTRY_OF_BIRTH_VALUES):
        raise ValueError(f"{SUPP_SHEET}: served values incomplete: {served}")
    # A named country or `unknown` must be exactly one OHSS cell (its own
    # figure); only `other` may be a sum of cells.
    multi = served.filter(
        (pl.col("country_of_birth") != OTHER) & (pl.col("ohss_cells") != 1)
    )
    if multi.height:
        raise ValueError(f"{SUPP_SHEET}: served values from several cells: {multi}")
    other = served.filter(pl.col("country_of_birth") == OTHER).row(0, named=True)
    residual = {lab: v for lab, v in countries.rows() if country_slug(lab) == OTHER}
    notes["country_of_birth_served"] = {
        "year": year,
        "ohss_country_cells": countries.height,
        "served_rows": served.height,
        "named_countries": len(SERVED_COUNTRIES),
        "other_bucket": {
            "cells": int(other["ohss_cells"]),
            "sum": int(other["num_naturalizations"]),
            "zero_cells": int(other["zero_cells"]),
            "ohss_residual_rows": residual,
            "note": "a sum of rounded OHSS cells, not an OHSS-published figure",
        },
        "born_in_country_of_georgia": dict(countries.rows()).get(GEORGIA),
    }
    logger.info(
        f"{SUPP_SHEET}: {countries.height} country cells -> {served.height} "
        f"served values; 'other' = {other['ohss_cells']} cells, "
        f"{other['num_naturalizations']:,}"
    )
    return served.select(
        pl.lit(year, dtype=pl.Int32).alias("year"),
        pl.lit(None, dtype=pl.Utf8).alias("county_fips"),
        "country_of_birth",
        pl.lit(ALL).alias("region_of_birth"),
        "num_naturalizations",
        pl.lit("state").alias("detail_level"),
        pl.lit(SOURCE_RANK["supp_country_block"], dtype=pl.Int8).alias("source_rank"),
    )


def serve_regions(
    regions: pl.DataFrame, year: int, manifest: TransformManifest
) -> pl.DataFrame:
    """The 7 REGION-block cells -> region_of_birth rows (country = 'all')."""
    unmapped = sorted(set(regions["label"]) - set(REGION_OF_BIRTH_MAP))
    if unmapped:
        raise ValueError(f"{SUPP_SHEET}: unmapped region labels {unmapped}")
    region_map = {lab: REGION_OF_BIRTH_MAP[lab] for lab in regions["label"]}
    mapped = regions.with_columns(
        pl.col("label")
        .replace_strict(region_map, return_dtype=pl.Utf8)
        .alias("region_of_birth")
    )
    manifest.record_categorical(
        "region_of_birth", region_map, mapped["label"], mapped["region_of_birth"]
    )
    return mapped.select(
        pl.lit(year, dtype=pl.Int32).alias("year"),
        pl.lit(None, dtype=pl.Utf8).alias("county_fips"),
        pl.lit(ALL).alias("country_of_birth"),
        "region_of_birth",
        pl.col("value").alias("num_naturalizations"),
        pl.lit("state").alias("detail_level"),
        pl.lit(SOURCE_RANK["supp_region_block"], dtype=pl.Int8).alias("source_rank"),
    )


def read_supp_table1(
    path: Path, raw_rows: int, manifest: TransformManifest, notes: dict
) -> tuple[pl.DataFrame, pl.DataFrame]:
    """Georgia's FY2024 country rows and region rows, served."""
    where = f"{path.name} [{SUPP_SHEET}]"
    grid = read_sheet(path, SUPP_SHEET)
    h = header_index(grid, SUPP_HEADER, where)
    year_match = SUPP_TITLE_YEAR.search(title_text(grid, h))
    if not year_match:
        raise ValueError(f"{where}: no 'FISCAL YEAR YYYY' at the end of the title")
    year = int(year_match[1])
    account_read_loss(path, SUPP_SHEET, grid, raw_rows, year, manifest)
    ga, value_cells = _supp_body(grid, h, where)
    blocks = _split_blocks(ga, where)
    _assert_supp(year, blocks, value_cells, where)

    # Row accounting: the Georgia column's cells in both blocks; the two
    # `Total` cells are cross-checks (the `all` row comes from Table 23).
    # The other 56 columns (national total, other states) are not read.
    manifest.record_file(
        path, year, SUPP_SHEET, grid.height, [SUPP_HEADER, NATIONAL, GEORGIA]
    )
    logger.info(
        f"{SUPP_SHEET} FY{year}: read the Georgia column ({ga.height} cells);"
        f" {grid.width - 3} other state/territory columns and the national"
        " Total column (cross-check only) are not served"
    )
    manifest.record_bronze(year, ga.height)
    manifest.record_filtered(
        year,
        len(SUPP_BLOCKS),
        f"{SUPP_SHEET} 'Total' rows (REGION and COUNTRY blocks): equal to Table"
        " 23's Georgia total, cross-check only - the 'all' row comes from Table 23",
    )
    countries, regions = blocks["COUNTRY"]["rows"], blocks["REGION"]["rows"]
    notes["supp_table_1"] = {
        "year": year,
        "georgia_region_block_total": blocks["REGION"]["total"],
        "georgia_country_block_total": blocks["COUNTRY"]["total"],
        "national_total": blocks["COUNTRY"]["national_total"],
        "sheet_value_cells": value_cells,
        "georgia_country_rows": countries.height,
        "georgia_country_rows_sum": int(countries["value"].sum()),
        "georgia_country_zero_cells": int((countries["value"] == 0).sum()),
        "georgia_region_rows": regions.height,
        "georgia_region_rows_sum": int(regions["value"].sum()),
        "top_country": list(countries.sort("value", descending=True).row(0)),
    }
    return (
        serve_countries(countries, year, manifest, notes),
        serve_regions(regions, year, manifest),
    )


# =============================================================================
# 8. Gold assembly
# =============================================================================


def read_bronze(manifest: TransformManifest, notes: dict) -> list[pl.DataFrame]:
    """The one Yearbook workbook: Table 23 totals + FY2024 country/region rows."""
    paths = list_bronze_files(BRONZE_DIR, extensions=[".xlsx"])
    if len(paths) != 1:
        raise ValueError(f"Expected one naturalizations workbook, found {paths}")
    path = paths[0]
    sheets, raw_rows = sheet_row_counts(path, [TABLE23_SHEET, SUPP_SHEET])
    if set(raw_rows) != {TABLE23_SHEET, SUPP_SHEET}:
        raise ValueError(f"{path.name}: sheets {sheets} lack the in-scope tables")
    notes["sheets_not_read"] = {
        s: "national, CBSA or demographic table (structure doc: not_in_gold)"
        for s in sheets
        if s not in raw_rows
    }
    table23 = read_table23(path, raw_rows[TABLE23_SHEET], manifest, notes)
    countries, regions = read_supp_table1(path, raw_rows[SUPP_SHEET], manifest, notes)

    # The two sheets are the same population: Supplemental Table 1's totals
    # must equal Table 23's for its fiscal year, nationally and for Georgia.
    supp, t23 = notes["supp_table_1"], notes["table_23"]
    same_year = str(supp["year"])
    if (supp["georgia_country_block_total"], supp["national_total"]) != (
        t23["georgia"].get(same_year),
        t23["national_total"].get(same_year),
    ):
        raise ValueError("Table 23 and NATZSuppTable1 totals disagree")
    notes["country_rows_vs_total"] = {
        "year": supp["year"],
        "sum_of_served_country_rows": int(countries["num_naturalizations"].sum()),
        "published_total": supp["georgia_country_block_total"],
        "sum_of_region_rows": int(regions["num_naturalizations"].sum()),
        "decision": "the 'all' row is OHSS's published total, never the sum",
    }
    return [table23, countries, regions]


def build_gold(frames: list[pl.DataFrame]) -> pl.DataFrame:
    """Concat, guard, dedup safety net, geography nulling, pre-export checks."""
    frames = harmonize_columns(
        [f.select(*STANDARD_COLUMNS, "source_rank") for f in frames],
        [*STANDARD_COLUMNS, "source_rank"],
        TARGET_TYPES,
    )
    combined = pl.concat(frames)
    # Guard, then dedup. Tie-break: highest source_rank wins (Table 23 >
    # COUNTRY block > REGION block). No two sources share a key, so this is
    # a safety net that must remove nothing.
    assert_no_natural_key_collisions(combined, NATURAL_KEYS, METRIC_COLUMNS)
    before = combined.height
    combined = deduplicate_by_levels(combined, LEVEL_KEYS, sort_col="source_rank").drop(
        "source_rank"
    )
    if combined.height != before:
        raise ValueError(f"dedup removed {before - combined.height} rows; expected 0")
    combined = null_aggregate_geography(
        combined,
        "detail_level",
        IMMIGRATION_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    # §4b: no masks - every value is a non-negative published count or sum.
    spikes = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spikes.status != "pass":
        logger.warning(f"NULL-rate spikes: {spikes.details}")
    validate_output(
        combined,
        required_non_null=[
            "year",
            "country_of_birth",
            "region_of_birth",
            "num_naturalizations",
            "detail_level",
        ],
        log_only=False,
    )
    return combined.sort("year", "country_of_birth", "region_of_birth")


# =============================================================================
# 9. Contract
# =============================================================================


def build_limitations(notes: dict) -> str:
    t23, supp = notes["table_23"], notes["supp_table_1"]
    other = notes["country_of_birth_served"]["other_bucket"]
    first, last = t23["fiscal_years"]
    residual = ", ".join(
        f"'{clean_label(lab)}' {v:,}" for lab, v in other["ohss_residual_rows"].items()
    )
    return " ".join(
        [
            "year is the FEDERAL FISCAL YEAR (October 1 - September 30; FY2024 ="
            " 2023-10-01 to 2024-09-30), as OHSS publishes it; there is no month."
            " Figures match OHSS's published fiscal-year tables, not calendar-year"
            " counts - the reverse of the calendar-year enforcement topics in this"
            " domain.",
            "Georgia statewide only: county_fips is always NULL, because OHSS"
            " publishes naturalizations by state of residence and no county"
            " figures exist. The Yearbook also ranks core based statistical areas"
            " (the Atlanta-Sandy Springs-Roswell metro area among them); they are"
            " not included because this domain has no CBSA geography.",
            "People are counted at their state of residence when naturalized."
            " OHSS bases these tables on N-400 data for persons aged 18 and over:"
            " children who derive U.S. citizenship through a parent (with no N-400"
            " of their own) are NOT counted, so this is not every new citizen.",
            f"Coverage: Georgia's total for FY{first}-FY{last} from the Yearbook of"
            " Immigration Statistics 2024, Table 23 (country_of_birth and"
            " region_of_birth = 'all'). The country-of-birth and region-of-birth"
            f" breakdowns exist for FY{supp['year']} only (Supplemental Table 1);"
            f" FY{first}-FY{supp['year'] - 1} carry only the 'all' total. Earlier"
            " Yearbook editions publish the same supplemental table for their own"
            " year and were not collected.",
            "Rounding: OHSS rounds every published cell to the nearest 10 and"
            " withholds nothing, so a 0 means 0-4 people"
            f" ({supp['georgia_country_zero_cells']} of Georgia's"
            f" {supp['georgia_country_rows']} FY{supp['year']} country cells are"
            " 0), and a total need not equal the sum of its parts. The 'all' value"
            " is always OHSS's own published total, never a recomputed sum:"
            f" Georgia's FY{supp['year']} country cells sum to"
            f" {supp['georgia_country_rows_sum']:,} against the published"
            f" {supp['georgia_country_block_total']:,}, while its region cells sum"
            f" to {supp['georgia_region_rows_sum']:,}.",
            f"'other' (FY{supp['year']}: {other['sum']:,}) is NOT an"
            " OHSS-published figure: it is this platform's sum of"
            f" {other['cells']} rounded OHSS country cells ({other['zero_cells']}"
            " of them 0), so its rounding error accumulates (up to 5 per cell in"
            " principle). It holds every country outside the 26 served, including"
            " the country of Georgia (the Caucasus nation), the United States and"
            " American Samoa as countries of birth, dissolved states recorded as"
            " they stood at birth, and OHSS's residual row of countries with fewer"
            f" than 100 naturalizations nationally ({residual}). Each named"
            " country and 'unknown' is a single OHSS cell.",
            "country_of_birth serves 26 named countries: the union of Georgia's 20"
            " leading countries of birth among FY2024 new LPRs statewide, FY2024"
            " naturalizations statewide, and new LPRs in Georgia's top-200"
            " counties FY2007-FY2024. The new_permanent_residents topic serves the"
            " same vocabulary, so the two compare country by country. 'china' is"
            " OHSS's \"China, People's Republic\" (mainland only): Hong Kong and"
            " Taiwan are separate OHSS countries in 'other'. Likewise"
            " 'united_kingdom' leaves out Guernsey, Jersey and the Isle of Man,"
            " which OHSS lists separately. The census"
            " foreign_born_by_country_of_birth topic's china and united_kingdom"
            " include them, so compare with care.",
            "region_of_birth is OHSS's world-region breakdown of the same total,"
            " published separately from the country breakdown and never crossed"
            " with it: country rows carry region_of_birth = 'all' and region rows"
            " carry country_of_birth = 'all', so never sum across both axes."
            " OHSS's North America includes Mexico, Central America and the"
            " Caribbean as well as Canada (it is not the ACS 'Northern America')."
            " 'unknown' appears on both axes and is the same people.",
            "These are OHSS-published aggregates. This platform applies no"
            " suppression of its own, and no value is NULL.",
            "Source: U.S. Department of Homeland Security, Office of Homeland"
            " Security Statistics (OHSS), Yearbook of Immigration Statistics 2024,"
            f" Table 23 and Naturalizations Supplemental Table 1 ({YEARBOOK_URL}).",
        ]
    )


def contract_columns(notes: dict) -> list[dict]:
    supp_year = notes["supp_table_1"]["year"]
    first, last = notes["table_23"]["fiscal_years"]
    return [
        {
            "name": "year",
            "type": "int32",
            "nullable": False,
            "example": last,
            "description": (
                "Federal fiscal year (October 1 - September 30) in which the"
                " people were naturalized, as OHSS publishes it (FY2024 ="
                f" 2023-10-01 to 2024-09-30). Georgia's total FY{first}-FY{last};"
                f" the country and region breakdowns FY{supp_year} only."
            ),
        },
        {
            "name": "county_fips",
            "type": "string",
            "example": None,
            "description": (
                "Always NULL: OHSS publishes naturalizations by state of"
                " residence, not by county, so every row is the Georgia"
                " statewide row. Kept for the immigration domain's shared key"
                " shape."
            ),
        },
        *_categorical_columns(notes),
        _metric_column(notes),
    ]


def _categorical_columns(notes: dict) -> list[dict]:
    """country_of_birth and region_of_birth (never crossed)."""
    other = notes["country_of_birth_served"]["other_bucket"]
    supp_year = notes["supp_table_1"]["year"]
    first = notes["table_23"]["fiscal_years"][0]
    return [
        {
            "name": "country_of_birth",
            "type": "string",
            "nullable": False,
            "validValues": COUNTRY_VALUES,
            "example": ALL,
            "label": "Country of Birth",
            "short_description": (
                "Country of birth: 26 leading countries, other, unknown, or all."
            ),
            "description": (
                "Country of birth as OHSS records it. 'all' = every country (the"
                f" total; the only value FY{first}-FY{supp_year - 1}). The 26"
                " named countries are the union of Georgia's 20 leading"
                " countries of birth in three OHSS rankings (FY2024 new LPRs and"
                " naturalizations statewide, and new LPRs in Georgia's top-200"
                " counties FY2007-FY2024). 'other' = every other country,"
                " including the country of Georgia, the United States, dissolved"
                " states and OHSS's residual row; it is the sum of"
                f" {other['cells']} rounded OHSS cells. 'unknown' = country of"
                " birth not recorded. Country rows carry region_of_birth = 'all'"
                " (never crossed). 'china' is mainland China only (Hong Kong and"
                " Taiwan are in 'other') and 'united_kingdom' excludes the Crown"
                " Dependencies, unlike the census country-of-birth topic. Shared"
                " with the new_permanent_residents topic."
            ),
        },
        {
            "name": "region_of_birth",
            "type": "string",
            "nullable": False,
            "validValues": REGION_OF_BIRTH_VALUES,
            "example": ALL,
            "label": "Region of Birth",
            "short_description": "OHSS world region of birth, or all.",
            "description": (
                f"OHSS world region of birth, FY{supp_year} only: africa, asia,"
                " europe, north_america (OHSS's North America: Canada, Mexico,"
                " Central America and the Caribbean - not the ACS 'Northern"
                " America'), oceania, south_america, unknown. 'all' = every region"
                " (the total). Region rows carry country_of_birth = 'all': OHSS"
                " publishes regions and countries as two separate breakdowns of"
                " the same total, never crossed. 'unknown' here and"
                " country_of_birth = 'unknown' are the same people."
            ),
        },
    ]


def _metric_column(notes: dict) -> dict:
    """num_naturalizations, the key (and only) metric."""
    other = notes["country_of_birth_served"]["other_bucket"]
    last = notes["table_23"]["fiscal_years"][1]
    return {
        "name": "num_naturalizations",
        "type": "int64",
        "unit": "count",
        "key_metric": True,
        "example": EXPECTED_TABLE23_GEORGIA[last],
        "label": "Persons Naturalized",
        "short_description": (
            "Georgia residents aged 18 and over who became U.S. citizens by"
            " naturalization in the fiscal year."
        ),
        "null_meaning": (
            "Never NULL here: OHSS withholds no cell in these tables (its"
            " disclosure control is rounding to the nearest 10)."
        ),
        "description": (
            "Number of people naturalized as U.S. citizens (N-400 approved and"
            " oath taken) in the fiscal year while living in Georgia; persons"
            " aged 18 and over (children deriving citizenship through a parent"
            " are not counted). OHSS rounds every cell to the nearest 10, so a"
            " 0 means 0-4. The 'all' x 'all' row is OHSS's published Georgia"
            " total (Yearbook Table 23). Each FY2024 named-country, 'unknown'"
            " and region row is a single Supplemental Table 1 cell; the FY2024"
            f" 'other' country row is the sum of {other['cells']} rounded OHSS"
            " cells, not an OHSS figure."
        ),
    }


# The §15b invariants that need no data-derived value (module docstring).
STATIC_QUALITY_CHECKS: list[dict] = [
    {
        "name": "county_fips_always_null",
        "description": (
            "Structural: OHSS publishes naturalizations by state of residence"
            " only, so every row is the Georgia statewide row."
        ),
        "dimension": "consistency",
        "query": "SELECT COUNT(*) FROM {object} WHERE county_fips IS NOT NULL",
        "mustBe": 0,
    },
    {
        "name": "country_and_region_never_crossed",
        "description": (
            "OHSS publishes country of birth and region of birth as two"
            " separate breakdowns of the total: a country row carries"
            " region_of_birth = 'all' and a region row country_of_birth ="
            " 'all'."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE country_of_birth <>"
            f" '{ALL}' AND region_of_birth <> '{ALL}'"
        ),
        "mustBe": 0,
    },
    {
        "name": "breakdowns_complete_together",
        "description": (
            "A fiscal year either has no breakdown rows or has all"
            f" {N_COUNTRY_PARTS} served country_of_birth values AND all"
            f" {N_REGION_PARTS} region_of_birth values (Supplemental Table 1"
            " publishes both blocks)."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, COUNT(DISTINCT CASE WHEN"
            f" country_of_birth <> '{ALL}' THEN country_of_birth END) AS nc,"
            f" COUNT(DISTINCT CASE WHEN region_of_birth <> '{ALL}' THEN"
            " region_of_birth END) AS nr FROM {object} GROUP BY year) WHERE"
            f" NOT ((nc = 0 AND nr = 0) OR (nc = {N_COUNTRY_PARTS} AND"
            f" nr = {N_REGION_PARTS}))"
        ),
        "mustBe": 0,
    },
    {
        "name": "unknown_same_on_both_axes",
        "description": (
            "country_of_birth = 'unknown' and region_of_birth = 'unknown' are"
            " the same OHSS 'Unknown' row (the same people), so in a year that"
            " has both they are equal."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, MAX(CASE WHEN country_of_birth"
            f" = '{UNKNOWN}' THEN num_naturalizations END) AS c, MAX(CASE WHEN"
            f" region_of_birth = '{UNKNOWN}' THEN num_naturalizations END) AS r"
            f" FROM {{object}} WHERE country_of_birth = '{UNKNOWN}' OR"
            f" region_of_birth = '{UNKNOWN}' GROUP BY year) WHERE c IS NOT"
            " NULL AND r IS NOT NULL AND c <> r"
        ),
        "mustBe": 0,
    },
    {
        "name": "counts_rounded_to_ten",
        "description": (
            "OHSS rounds every cell to the nearest 10, so every value (and"
            " the 'other' sum of cells) is a multiple of 10; anything else is"
            " a misread cell."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE num_naturalizations IS NOT"
            " NULL AND num_naturalizations % 10 <> 0"
        ),
        "mustBe": 0,
    },
    {
        "name": "num_naturalizations_never_null",
        "description": (
            "OHSS withholds no cell in these tables (disclosure control is"
            " rounding), so no count is NULL."
        ),
        "dimension": "completeness",
        "query": ("SELECT COUNT(*) FROM {object} WHERE num_naturalizations IS NULL"),
        "mustBe": 0,
    },
]


def build_quality_checks(notes: dict) -> list[dict]:
    """The static §15b checks plus the data-derived ones (pins, tolerances)."""
    supp = notes["supp_table_1"]
    t23_values = ", ".join(
        f"({y}, {v})" for y, v in sorted(notes["table_23"]["georgia"].items())
    )
    # Worst-case rounding: 5 per OHSS cell summed, plus 5 for the total.
    country_tol = MAX_CELL_ROUNDING_ERROR * (supp["georgia_country_rows"] + 1)
    region_tol = MAX_CELL_ROUNDING_ERROR * (supp["georgia_region_rows"] + 1)
    return [
        *STATIC_QUALITY_CHECKS,
        {
            "name": "all_totals_match_table23",
            "description": (
                "The country_of_birth = region_of_birth = 'all' rows are exactly"
                " Yearbook 2024 Table 23's Georgia series, one per fiscal year and"
                " no other year: the 'all' value is OHSS's published total, never"
                " a recomputed sum of the country rows."
            ),
            "dimension": "accuracy",
            "query": (
                "SELECT COUNT(*) FROM (SELECT e.year IS NULL AS extra, g.v IS NULL"
                " AS missing, g.v <> e.v AS differs FROM (VALUES"
                f" {t23_values}) AS e(year, v) FULL OUTER JOIN (SELECT year,"
                " num_naturalizations AS v FROM {object} WHERE country_of_birth ="
                f" '{ALL}' AND region_of_birth = '{ALL}') AS g ON e.year = g.year)"
                " WHERE extra OR missing OR differs"
            ),
            "mustBe": 0,
        },
        _reconcile_check(
            "country_of_birth",
            country_tol,
            f"{supp['georgia_country_rows']} OHSS country cells",
            f"FY{supp['year']}: {supp['georgia_country_rows_sum']:,} vs"
            f" {supp['georgia_country_block_total']:,}",
        ),
        _reconcile_check(
            "region_of_birth",
            region_tol,
            f"{supp['georgia_region_rows']} OHSS region cells",
            f"FY{supp['year']}: {supp['georgia_region_rows_sum']:,} vs"
            f" {supp['georgia_region_block_total']:,}",
        ),
    ]


def _reconcile_check(axis: str, tolerance: int, cells: str, observed: str) -> dict:
    """The `axis` parts sum to the year's 'all' total within rounding.

    One scan with conditional aggregation (never a self-join). Only rows with
    the other axis at 'all' exist for a part, so `axis <> 'all'` selects the
    partition.
    """
    other_axis = "region_of_birth" if axis == "country_of_birth" else "country_of_birth"
    return {
        "name": f"{axis}_rows_reconcile_to_total",
        "description": (
            f"In a year with {axis} rows, their sum is within rounding of OHSS's"
            f" published 'all' total: at most 5 per summed cell plus 5 for the"
            f" total ({cells}, tolerance {tolerance:,}). {observed}. The total"
            " is never replaced by the sum."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM (SELECT year, MAX(CASE WHEN {axis} = '{ALL}' AND"
            f" {other_axis} = '{ALL}' THEN num_naturalizations END) AS total,"
            f" SUM(CASE WHEN {axis} <> '{ALL}' THEN num_naturalizations END) AS"
            f" parts, COUNT(CASE WHEN {axis} <> '{ALL}' THEN 1 END) AS n_parts"
            " FROM {object} GROUP BY year) WHERE n_parts > 0 AND (total IS NULL"
            f" OR parts IS NULL OR ABS(parts - total) > {tolerance})"
        ),
        "mustBe": 0,
    }


def emit_contract(gold: pl.DataFrame, notes: dict) -> None:
    years = gold["year"]
    supp_year = notes["supp_table_1"]["year"]
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        title="Naturalizations",
        summary=(
            "Georgia residents who became U.S. citizens by naturalization each"
            f" federal fiscal year, with FY{supp_year} country and region of birth."
        ),
        description=(
            "Number of people aged 18 and over naturalized as U.S. citizens while"
            " living in Georgia, by federal fiscal year, from the DHS Office of"
            " Homeland Security Statistics (OHSS) Yearbook of Immigration"
            f" Statistics 2024: Georgia's statewide total FY{years.min()}-"
            f"FY{years.max()} (Table 23) and, for FY{supp_year}, the same total"
            " broken down by country of birth (26 leading countries, other,"
            " unknown) and, separately, by world region of birth (Supplemental"
            " Table 1). Rounded by OHSS to the nearest 10."
        ),
        usage=(
            "Star-schema fact table at Georgia statewide grain only (county_fips"
            " is always NULL). Filter country_of_birth = 'all' and region_of_birth"
            " = 'all' for Georgia's total in each fiscal year. For"
            f" FY{supp_year}, break down by country_of_birth (keeping"
            " region_of_birth = 'all') or by region_of_birth (keeping"
            " country_of_birth = 'all') - never both at once. Read directly with"
            " DuckDB over Parquet."
        ),
        columns=contract_columns(notes),
        source=(
            "DHS Office of Homeland Security Statistics (OHSS) - Yearbook of"
            " Immigration Statistics 2024, Table 23 and Naturalizations"
            " Supplemental Table 1"
        ),
        source_url=YEARBOOK_URL,
        update_frequency="annual",
        year_range=(int(years.min()), int(years.max())),
        limitations=build_limitations(notes),
        # No cell is withheld (no NULL); a rounded 0 means 0-4 people.
        suppressed_to_null=False,
        zero_is_real=False,
        quality_checks=build_quality_checks(notes),
        default_detail="states",
        search_aliases={
            "en": [
                "new citizens",
                "becoming a citizen",
                "citizenship",
                "naturalized citizens",
                "citizenship grants",
                "foreign-born citizens",
                "citizens by birthplace",
                "immigrants becoming citizens",
                "migrants becoming citizens",
                "immigration to citizenship",
            ],
            "es": [
                "nuevos ciudadanos",
                "ciudadanía",
                "obtener la ciudadanía",
                "ciudadanos naturalizados",
                "nacidos en el extranjero",
                "inmigrantes nuevos ciudadanos",
                "migrantes que obtienen ciudadanía",
                "de inmigración a ciudadanía",
            ],
        },
    )


# =============================================================================
# 10. Pipeline
# =============================================================================


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)
    notes: dict = {}

    # 1-2. Read both sheets (parse-asserted, read-loss reconciled), serve the
    #      categoricals.
    frames = read_bronze(manifest, notes)

    # 3-4. Concat, collision guard, dedup safety net, geography nulling.
    gold = build_gold(frames)

    # 5. Manifest, export.
    for key in sorted(notes):
        manifest.add_note(key, notes[key])
    manifest.add_note(
        "region_of_birth_decision",
        "added (optional per the topic guidance): the REGION block is a"
        " published partition the served country vocabulary cannot rebuild"
        " ('other' spans every region); never crossed with country_of_birth",
    )
    manifest.add_note(
        "read_loss_by_format",
        "xlsx: each in-scope sheet read whole by name (pl.read_excel,"
        " all-string); parsed rows reconciled to openpyxl's non-blank row count",
    )
    manifest.record_gold_from_dataframe(gold)
    manifest.compute_metric_stats(gold, METRIC_COLUMNS)
    export_to_parquet(
        gold,
        GOLD_DIR,
        STANDARD_COLUMNS,
        detail_level_files=IMMIGRATION_DETAIL_LEVEL_FILES,
    )
    manifest.write(GOLD_DIR)

    # 6. Contract.
    emit_contract(gold, notes)

    # 7. ALWAYS LAST: validate the gold against the contract just emitted.
    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete: {gold.height:,} rows")


if __name__ == "__main__":
    main()

"""Shared reading for the USDA SNAP-authorized Retailer Access Map topics (G3).

USDA ERS's 2025 SNAP-authorized Retailer Access Map (SRAM, the July 2026
restructure of the Food Access Research Atlas) ships as one national zip of
three tract tables on 2020 census tracts. The shared bronze directory
``data/bronze/health/usda/food_access_sram/`` holds it as served
(structure doc + catalog entry G3 of ``docs/health-data-sources.md``). Its
Measure-Family verdict splits it into two gold topics that both read it
through this module:

- ``health/usda/food_access``: people living beyond a distance from the
  nearest SNAP-authorized store (family 1);
- ``health/usda/low_income_low_access_tracts``: people living in a tract USDA
  flags as low-income and low-access (family 2).

Interface (keep it stable; both topics import it; extend additively):

- Release pin: :data:`BRONZE_DIR`, :data:`ZIP_NAME`, :data:`ZIP_MEMBERS`,
  :data:`GENERAL_MEMBER`, :data:`STRAIGHT_LINE_MEMBER`,
  :data:`DRIVING_MEMBER`, :data:`LOOKUP_MEMBERS`, :data:`README_MEMBER`,
  :data:`NUM_COLUMNS`, :data:`RELEASE`, :data:`YEAR` (2025, the store-list
  year), :data:`STORE_LIST_DATE`, :data:`RELEASE_DATE`, :data:`RETRIEVED`,
  :data:`SOURCE_URL`, :data:`GUIDE_URL`, :data:`CITATION`, :data:`ERA`.
- Georgia facts of the release (each checked on every read):
  :data:`NUM_GEORGIA_TRACTS` (2,791), :data:`NUM_GEORGIA_COUNTIES`,
  :data:`GEORGIA_POPULATION_2020` (10,711,908, the sum of ``POP2020``),
  :data:`ZERO_POPULATION_TRACTS` (the 7 special-use ``98xxxx`` tracts),
  :data:`DIMENSION_TRACTS_NOT_IN_SRAM` (the 5 water ``99xxxx`` tracts).
- Distance methods: :data:`DISTANCE_METHODS` (gold value -> column prefix,
  straight-line first), :data:`METHOD_MEMBERS`, :data:`METHOD_LOOKUP_LEADS`.
- Pipeline steps: :func:`check_bronze_files` -> :func:`check_zip_members` ->
  :func:`read_general` (General Tract Characteristics: ``POP2020``,
  ``OHU2020``, ``Urban``, ``LowIncomeTracts`` and group quarters, typed) and
  :func:`read_distance` (one method's Georgia rows, prefix stripped, still
  text) -> :func:`join_general` (1:1 on ``tract_geoid``) ->
  :func:`add_county_fips`. Lower-level: :func:`read_member`,
  :func:`check_lookup`, :func:`georgia_rows`, :func:`to_int`,
  :func:`to_flag`.

Stop-the-run guards: the bronze file set or the zip's members differ from the
pins; any read loss; a column not read as text; a member's column count or
the SD/DD column lists (after the prefix) differ; a Georgia row holding a
byte the lossy decode could not read (U+FFFD; only New Mexico's "Doña Ana
County" has one nationally); ``State == "Georgia"`` and the ``13`` tract
prefix disagree; a Georgia tract listed twice or a count other than 2,791;
``County20`` != ``County24``; a cell that is neither blank nor a whole
number in a count or 0/1 column; ``POP2020`` not summing to Georgia's 2020
Census count or differing from the tracts dimension's ``population_2020``; a
zero-population tract set other than the pinned seven; a tract missing from
the tracts dimension, or a dimension tract missing from SRAM other than the
five water tracts; a county name that disagrees with the counties dimension
for its FIPS; a lookup that does not document every data column or whose
pinned long names changed (the caller passes its pins).

Reading: the three data CSVs are Latin-1, which polars cannot decode, so they
are read with ``encoding="utf8-lossy"`` (all columns as text; the reader
extracts the member under ``data/_scratch/``) and Georgia rows are checked
for U+FFFD, as ``health/injury/traffic_fatalities`` does. The General file
writes ``CensusTract20`` unpadded (10 digits for states 01-09); the SD/DD files
zero-pad it. Both are padded to 11 before the Georgia filter and the join.
Blank cells (ERS: "intentionally left blank when data are unavailable or not
applicable") stay NULL; this module never fills them.

Not read: ``SRAM Read Me.txt`` (prose; its member is pinned) and the
reference guide HTML (read by hand; the file is pinned by glob).
"""

from __future__ import annotations

import logging
import zipfile
from pathlib import Path

import polars as pl

from src.etl.health.usda.download import FARA_PAGE, SRAM_GUIDE, SRAM_ZIP
from src.utils.readers import read_bronze_file
from src.utils.transformers import TransformManifest

logger = logging.getLogger(__name__)

# =============================================================================
# Release pin
# =============================================================================

BRONZE_DIR = Path("data/bronze/health/usda/food_access_sram")
TRACTS_DIM = Path("data/gold/_dimensions/tracts.parquet")
COUNTIES_DIM = Path("data/gold/_dimensions/counties.parquet")

ZIP_NAME = SRAM_ZIP[0]  # 2025-sram-fara-data.zip
GUIDE_GLOB = f"{SRAM_GUIDE[0]}_*.html"  # sram_reference_guide_{date}.html
DOC_FILES = frozenset({"_provenance.md", "bronze-data-structure.md"})

GENERAL_MEMBER = "SRAM General Tract Characteristics Data.csv"
STRAIGHT_LINE_MEMBER = "SRAM Straight Line Distance Data.csv"
DRIVING_MEMBER = "SRAM Driving Distance Data.csv"
LOOKUP_MEMBERS: dict[str, str] = {
    GENERAL_MEMBER: "SRAM Variable Lookup General Tract Characteristics.csv",
    STRAIGHT_LINE_MEMBER: "SRAM Variable Lookup Straight Line Distance.csv",
    DRIVING_MEMBER: "SRAM Variable Lookup Driving Distance.csv",
}
README_MEMBER = "SRAM Read Me.txt"
ZIP_MEMBERS = frozenset(
    {GENERAL_MEMBER, STRAIGHT_LINE_MEMBER, DRIVING_MEMBER, README_MEMBER}
    | set(LOOKUP_MEMBERS.values())
)
NUM_COLUMNS: dict[str, int] = {
    GENERAL_MEMBER: 27,
    STRAIGHT_LINE_MEMBER: 135,
    DRIVING_MEMBER: 135,
}
LOOKUP_COLUMNS = ["Field", "LongName", "Description"]

RELEASE = "2025"
YEAR = 2025  # the store-list year (SNAP-authorized stores as of June 2025)
STORE_LIST_DATE = "June 2025"
RELEASE_DATE = "July 2026"
RETRIEVED = "2026-10-24"
SOURCE_URL = FARA_PAGE
GUIDE_URL = SRAM_GUIDE[1]
CITATION = (
    "Rhone, Alana, et al. Food Access Research Atlas: SNAP-authorized "
    "Retailer Access Map (SRAM) data, U.S. Department of Agriculture, "
    "Economic Research Service, 2026."
)
ERA = f"sram_{RELEASE}"  # one release, one layout

ENCODING = "utf8-lossy"  # the data CSVs are Latin-1 (module docstring)
REPLACEMENT_CHAR = "�"

# =============================================================================
# Georgia facts of the release (checked on every read)
# =============================================================================

GEORGIA = "Georgia"
GEORGIA_FIPS = "13"
NUM_GEORGIA_TRACTS = 2_791
NUM_GEORGIA_COUNTIES = 159
# Georgia's 2020 Census population: the sum of POP2020 over its SRAM tracts.
GEORGIA_POPULATION_2020 = 10_711_908
# The special-use 98xxxx tracts, POP2020 = 0 (ERS leaves their shares blank).
ZERO_POPULATION_TRACTS: tuple[str, ...] = (
    "13029980000",  # Bryan
    "13051980000",  # Chatham
    "13063980000",  # Clayton
    "13089980000",  # DeKalb
    "13121980000",  # Fulton
    "13183980000",  # Long
    "13191980000",  # McIntosh
)
# Tracts dimension rows SRAM leaves out: the water-only 99xxxx tracts.
DIMENSION_TRACTS_NOT_IN_SRAM: tuple[str, ...] = (
    "13039990000",
    "13051990000",
    "13127990000",
    "13179990000",
    "13191990000",
)

# =============================================================================
# Source columns
# =============================================================================

TRACT_COL = "CensusTract20"
STATE_COL = "State"
COUNTY_COL = "County20"
COUNTY24_COL = "County24"
URBAN_COL = "Urban"
POP_COL = "POP2020"
OHU_COL = "OHU2020"
LOW_INCOME_TRACT_COL = "LowIncomeTracts"
GQ_FLAG_COL = "GroupQuartersFlag"
GQ_COUNT_COL = "NUMGQTRS"
ID_COLUMNS = (TRACT_COL, STATE_COL, COUNTY_COL, COUNTY24_COL)

# Gold distance_method value -> column prefix in its member. Straight-line
# first: it is USDA's main measure and the default pin.
DISTANCE_METHODS: dict[str, str] = {
    "straight_line": "SD_SRAM_",
    "driving": "DD_SRAM_",
}
METHOD_MEMBERS: dict[str, str] = {
    "straight_line": STRAIGHT_LINE_MEMBER,
    "driving": DRIVING_MEMBER,
}
# Every lookup long name of a method's member starts with this.
METHOD_LOOKUP_LEADS: dict[str, str] = {
    "straight_line": "Straight-line Distance, SNAP-authorized Retailer Access Map, ",
    "driving": "Driving Distance, SNAP-authorized Retailer Access Map, ",
}

# General-file columns read_general types, with their pinned lookup long
# names (a re-defined column cannot slip through under the same name).
GENERAL_LOOKUP_PINS: dict[str, str] = {
    TRACT_COL: "Census tract 2020",
    URBAN_COL: "Urban tract",
    POP_COL: "Population, tract total",
}

# =============================================================================
# Small helpers
# =============================================================================


def _fail(message: str, sample: pl.DataFrame | None = None) -> None:
    if sample is not None and sample.height:
        message = f"{message}\n{sample.head(10)}"
    raise ValueError(message)


def to_int(column: str, alias: str | None = None) -> pl.Expr:
    """Text -> Int64, strictly: a blank stays NULL, a non-integer stops the run."""
    return pl.col(column).cast(pl.Int64, strict=True).alias(alias or column)


def to_flag(column: str, alias: str | None = None) -> pl.Expr:
    """Text 0/1 flag -> Int8, strictly (blank stays NULL); callers check 0/1."""
    return pl.col(column).cast(pl.Int8, strict=True).alias(alias or column)


def _check_flags(df: pl.DataFrame, columns: list[str], source: str) -> None:
    for col in columns:
        values = set(df[col].drop_nulls().unique().to_list())
        if not values <= {0, 1}:
            _fail(f"{source}: {col} values {sorted(values)} outside 0/1")


# =============================================================================
# Files and members
# =============================================================================


def check_bronze_files() -> Path:
    """The bronze directory holds exactly the pinned zip, guide and docs.

    Returns the zip's path. A missing or extra file stops the run.
    """
    present = {p.name for p in BRONZE_DIR.iterdir() if p.is_file()}
    guides = {n for n in present if Path(n).match(GUIDE_GLOB)}
    expected = {ZIP_NAME, *DOC_FILES}
    missing = sorted(expected - present)
    extra = sorted(present - expected - guides)
    if missing or extra or len(guides) != 1:
        raise FileNotFoundError(
            f"{BRONZE_DIR}: bronze files differ from the pinned set (missing "
            f"{missing}, unexpected {extra}, reference guides {sorted(guides)})"
        )
    return BRONZE_DIR / ZIP_NAME


def check_zip_members(path: Path) -> None:
    """The archive holds exactly the seven members ERS ships."""
    with zipfile.ZipFile(path) as zf:
        names = set(zf.namelist())
    if names != ZIP_MEMBERS:
        _fail(
            f"{path.name}: members differ from the pins (unexpected "
            f"{sorted(names - ZIP_MEMBERS)}, missing {sorted(ZIP_MEMBERS - names)})"
        )


def read_member(
    path: Path,
    member: str,
    manifest: TransformManifest,
    *,
    record_bronze: bool = False,
) -> tuple[pl.DataFrame, str]:
    """One zip member, all text (lossy UTF-8), read loss recorded and blocking.

    Data members are checked against their pinned column count and recorded on
    the manifest as files; ``record_bronze`` also adds the member's national
    row count to the year's bronze count (the caller decides which members
    are its bronze rows). Returns the frame and a ``zip:member`` source label.
    """
    df, loss = read_bronze_file(
        path,
        zip_member=member,
        infer_schema_length=0,
        return_loss=True,
        encoding=ENCODING,
    )
    source = f"{path.name}:{loss['member']}"
    manifest.record_read_loss(YEAR, source, loss["raw_rows"], loss["parsed_rows"])
    if loss["parsed_rows"] < loss["raw_rows"]:
        _fail(f"{source}: read loss {loss}; investigate before use")
    # infer_schema_length=0 reads every column as text; any other dtype means
    # the reader fell back to pandas (which infers types and drops zeros).
    typed = {c: str(t) for c, t in df.schema.items() if t != pl.Utf8}
    if typed:
        _fail(f"{source}: columns not read as text: {typed}")
    if member in NUM_COLUMNS:
        if df.width != NUM_COLUMNS[member]:
            _fail(f"{source}: {df.width} columns, expected {NUM_COLUMNS[member]}")
        manifest.record_file(BRONZE_DIR / source, YEAR, ERA, df.height, df.columns)
        if record_bronze:
            manifest.record_bronze(YEAR, df.height)
    return df, source


def check_lookup(
    path: Path,
    data_member: str,
    data_columns: list[str],
    manifest: TransformManifest,
    pins: dict[str, str],
) -> None:
    """The member's variable lookup documents exactly its data columns.

    ``pins`` maps a field (as the lookup spells it, prefix included) to its
    expected ``LongName``; any drift stops the run.
    """
    lookup_member = LOOKUP_MEMBERS[data_member]
    lookup, source = read_member(path, lookup_member, manifest)
    if lookup.columns != LOOKUP_COLUMNS:
        _fail(f"{source}: header {lookup.columns} != {LOOKUP_COLUMNS}")
    manifest.record_file(
        BRONZE_DIR / source, YEAR, "variable_lookup", lookup.height, lookup.columns
    )
    fields = lookup["Field"].to_list()
    undocumented = sorted(set(data_columns) - set(fields))
    not_in_data = sorted(set(fields) - set(data_columns))
    if undocumented or not_in_data or len(fields) != len(data_columns):
        _fail(
            f"{source}: lookup and {data_member} header differ (undocumented "
            f"{undocumented}, not in data {not_in_data})"
        )
    long_names = dict(zip(lookup["Field"], lookup["LongName"], strict=True))
    drift = {
        f: (long_names.get(f), pinned)
        for f, pinned in pins.items()
        if long_names.get(f) != pinned
    }
    if drift:
        _fail(f"{source}: pinned long names changed (found, pinned): {drift}")
    logger.info(f"{source}: documents all {lookup.height} columns; pins hold")


# =============================================================================
# Georgia rows
# =============================================================================


def georgia_rows(
    df: pl.DataFrame,
    source: str,
    manifest: TransformManifest,
    *,
    record_filtered: bool = True,
) -> pl.DataFrame:
    """Keep Georgia's tracts of a national data member, keyed ``tract_geoid``.

    Pads ``CensusTract20`` to the 11-digit GEOID, checks that the state name
    and the ``13`` prefix pick the same rows, that no Georgia row lost a byte
    to the lossy decode, that each of the 2,791 tracts appears once and that
    ``County20`` equals ``County24``. With ``record_filtered`` (pass the
    same value as the member's ``record_bronze``, so the manifest's filtered
    rows never exceed its bronze rows) the other states' rows are recorded as
    filtered (``state_not_georgia``). Adds ``tract_geoid`` and
    ``county_name_source`` (``County20``) in front.
    """
    bad_ids = df.filter(~pl.col(TRACT_COL).str.contains(r"^\d{10,11}$"))
    if bad_ids.height:
        _fail(f"{source}: malformed tract ids", bad_ids.select(ID_COLUMNS))
    df = df.with_columns(pl.col(TRACT_COL).str.zfill(11).alias("tract_geoid"))
    is_georgia = pl.col(STATE_COL) == GEORGIA
    by_prefix = pl.col("tract_geoid").str.starts_with(GEORGIA_FIPS)
    disagree = df.filter(is_georgia != by_prefix)
    if disagree.height:
        _fail(f"{source}: state name and tract prefix disagree", disagree)

    lossy = df.select(
        pl.any_horizontal(
            pl.col(pl.Utf8).str.contains(REPLACEMENT_CHAR, literal=True)
        ).alias("_lossy"),
        is_georgia.alias("_ga"),
    ).select(
        pl.col("_lossy").sum().alias("national"),
        (pl.col("_lossy") & pl.col("_ga")).sum().alias("georgia"),
    )
    national_lossy, georgia_lossy = lossy.row(0)
    if georgia_lossy:
        _fail(f"{source}: {georgia_lossy} Georgia rows hold undecodable bytes")

    georgia = df.filter(is_georgia)
    dropped = df.height - georgia.height
    if record_filtered:
        manifest.record_filtered(YEAR, dropped, "state_not_georgia")
    if georgia.height != NUM_GEORGIA_TRACTS:
        _fail(
            f"{source}: {georgia.height} Georgia tracts, expected {NUM_GEORGIA_TRACTS}"
        )
    if georgia["tract_geoid"].n_unique() != georgia.height:
        _fail(f"{source}: a Georgia tract is listed twice")
    renamed = georgia.filter(pl.col(COUNTY_COL) != pl.col(COUNTY24_COL))
    if renamed.height:
        _fail(f"{source}: County20 and County24 differ", renamed.select(ID_COLUMNS))
    others = df.filter(~is_georgia)[STATE_COL].n_unique()
    logger.info(
        f"{source}: kept {georgia.height:,} Georgia tracts of {df.height:,} "
        f"(dropped {dropped:,} rows of {others} other states/DC; "
        f"{national_lossy} national rows with undecodable bytes, none in Georgia)"
    )
    return georgia.select(
        "tract_geoid",
        pl.col(COUNTY_COL).alias("county_name_source"),
        pl.exclude("tract_geoid", *ID_COLUMNS),
    )


def read_general(path: Path, manifest: TransformManifest) -> pl.DataFrame:
    """Georgia's General Tract Characteristics rows, the columns both topics use.

    Returns ``tract_geoid``, ``county_name_source``, ``Urban`` (Int8),
    ``POP2020`` and ``OHU2020`` (Int64), ``LowIncomeTracts`` (Int8),
    ``GroupQuartersFlag`` (Int8, NULL on the zero-population tracts) and
    ``NUMGQTRS`` (Int64). The lookup is checked; the population pins hold or
    the run stops: ``POP2020`` never blank, sums to Georgia's 2020 Census
    count, equals the tracts dimension's ``population_2020`` on every tract,
    and is 0 exactly on :data:`ZERO_POPULATION_TRACTS`. The member is not
    recorded as bronze rows (``record_bronze=False``): it supplies the
    denominators of the access files' rows.
    """
    df, source = read_member(path, GENERAL_MEMBER, manifest)
    check_lookup(path, GENERAL_MEMBER, df.columns, manifest, GENERAL_LOOKUP_PINS)
    georgia = georgia_rows(df, source, manifest, record_filtered=False)
    typed = georgia.select(
        "tract_geoid",
        "county_name_source",
        to_flag(URBAN_COL),
        to_int(POP_COL),
        to_int(OHU_COL),
        to_flag(LOW_INCOME_TRACT_COL),
        to_flag(GQ_FLAG_COL),
        to_int(GQ_COUNT_COL),
    )
    _check_flags(typed, [URBAN_COL, LOW_INCOME_TRACT_COL, GQ_FLAG_COL], source)
    never_blank = [URBAN_COL, POP_COL, OHU_COL, LOW_INCOME_TRACT_COL, GQ_COUNT_COL]
    blanks = {
        c: n
        for c, n in typed.select(never_blank).null_count().row(0, named=True).items()
        if n
    }
    if blanks:
        _fail(f"{source}: blank cells in Georgia rows {blanks}")
    if typed[POP_COL].min() < 0 or typed[OHU_COL].min() < 0:
        _fail(f"{source}: a negative population or housing count")

    total = int(typed[POP_COL].sum())
    if total != GEORGIA_POPULATION_2020:
        _fail(
            f"{source}: POP2020 sums to {total:,}, pinned {GEORGIA_POPULATION_2020:,}"
        )
    zero_pop = tuple(sorted(typed.filter(pl.col(POP_COL) == 0)["tract_geoid"]))
    if zero_pop != ZERO_POPULATION_TRACTS:
        _fail(
            f"{source}: zero-population tracts {zero_pop} != {ZERO_POPULATION_TRACTS}"
        )

    dim = pl.read_parquet(TRACTS_DIM).select("tract_geoid", "population_2020")
    joined = typed.join(dim, on="tract_geoid", how="full", coalesce=True)
    not_in_dim = joined.filter(
        pl.col("population_2020").is_null() & pl.col(POP_COL).is_not_null()
    )
    if not_in_dim.height:
        _fail(f"{source}: tracts not in the tracts dimension", not_in_dim)
    dim_only = tuple(sorted(joined.filter(pl.col(POP_COL).is_null())["tract_geoid"]))
    if dim_only != DIMENSION_TRACTS_NOT_IN_SRAM:
        _fail(
            f"{source}: tracts dimension rows missing from SRAM {dim_only} != "
            f"{DIMENSION_TRACTS_NOT_IN_SRAM}"
        )
    pop_differs = joined.filter(
        pl.col(POP_COL).is_not_null() & (pl.col(POP_COL) != pl.col("population_2020"))
    )
    if pop_differs.height:
        _fail(f"{source}: POP2020 differs from the tracts dimension", pop_differs)
    logger.info(
        f"{source}: {typed.height:,} Georgia tracts, POP2020 {total:,} (= the "
        "tracts dimension's population_2020 on every tract)"
    )
    return typed


def read_distance(
    path: Path,
    method: str,
    manifest: TransformManifest,
    *,
    pins: dict[str, str] | None = None,
    record_bronze: bool = True,
) -> pl.DataFrame:
    """Georgia's rows of one distance member, the method prefix stripped.

    ``method`` is a key of :data:`DISTANCE_METHODS`. Returns ``tract_geoid``,
    ``county_name_source`` and every ``{prefix}*`` column renamed without the
    prefix (``SD_SRAM_LAPOP1_10`` -> ``LAPOP1_10``), still text: cast what you
    use with :func:`to_int` / :func:`to_flag`. ``pins`` (field without the
    prefix -> lookup ``LongName`` *after* the method lead) are checked against
    the member's lookup; every long name must start with the method's lead.
    The member's national rows count as the year's bronze rows unless
    ``record_bronze`` is False.
    """
    if method not in DISTANCE_METHODS:
        _fail(f"unknown distance method {method!r}; one of {list(DISTANCE_METHODS)}")
    prefix = DISTANCE_METHODS[method]
    member = METHOD_MEMBERS[method]
    lead = METHOD_LOOKUP_LEADS[method]
    df, source = read_member(path, member, manifest, record_bronze=record_bronze)
    access_cols = [c for c in df.columns if c not in ID_COLUMNS]
    unprefixed = [c for c in access_cols if not c.startswith(prefix)]
    if unprefixed or len(access_cols) + len(ID_COLUMNS) != df.width:
        _fail(f"{source}: columns without the {prefix} prefix {unprefixed}")
    full_pins = {f"{prefix}{f}": f"{lead}{name}" for f, name in (pins or {}).items()}
    full_pins[TRACT_COL] = GENERAL_LOOKUP_PINS[TRACT_COL]
    check_lookup(path, member, df.columns, manifest, full_pins)
    georgia = georgia_rows(df, source, manifest, record_filtered=record_bronze)
    return georgia.rename({c: c.removeprefix(prefix) for c in access_cols})


def check_same_columns(frames: dict[str, pl.DataFrame]) -> None:
    """The straight-line and driving frames carry the same columns, in order."""
    columns = {method: df.columns for method, df in frames.items()}
    first = next(iter(columns.values()))
    differ = {m: c for m, c in columns.items() if c != first}
    if differ:
        _fail(f"distance members differ after the prefix: {sorted(differ)}")


def join_general(distance: pl.DataFrame, general: pl.DataFrame) -> pl.DataFrame:
    """Join :func:`read_general`'s columns onto a distance frame, 1:1.

    Every tract must be in both, with the same county name; otherwise the run
    stops. Returns the distance frame's columns followed by the General
    columns (``county_name_source`` once).
    """
    joined = distance.join(
        general, on="tract_geoid", how="full", coalesce=True, suffix="_general"
    )
    unmatched = joined.filter(
        pl.col("county_name_source").is_null()
        | pl.col("county_name_source_general").is_null()
    )
    if unmatched.height:
        _fail("tracts in only one of the General and distance members", unmatched)
    differ = joined.filter(
        pl.col("county_name_source") != pl.col("county_name_source_general")
    )
    if differ.height:
        _fail("General and distance members name different counties", differ)
    return joined.drop("county_name_source_general")


def add_county_fips(
    tracts: pl.DataFrame, manifest: TransformManifest, *, record: bool = True
) -> pl.DataFrame:
    """Add ``county_fips`` (the GEOID prefix), checked against the counties dim.

    ERS's ``"<name> County"`` must equal the dimension's name for the FIPS,
    and all 159 counties must have a tract. With ``record`` the name -> FIPS
    map is recorded as the ``county_fips`` categorical (record it once per
    run, not once per method).
    """
    dim = pl.read_parquet(COUNTIES_DIM).select(
        "county_fips", (pl.col("county_name") + " County").alias("expected_name")
    )
    if dim.height != NUM_GEORGIA_COUNTIES:
        _fail(f"{COUNTIES_DIM}: {dim.height} counties, expected {NUM_GEORGIA_COUNTIES}")
    keyed = tracts.with_columns(
        pl.col("tract_geoid").str.slice(0, 5).alias("county_fips")
    )
    joined = keyed.join(dim, on="county_fips", how="left")
    unknown = joined.filter(pl.col("expected_name").is_null())["county_fips"].unique()
    mismatch = (
        joined.filter(pl.col("expected_name") != pl.col("county_name_source"))
        .select("county_fips", "county_name_source", "expected_name")
        .unique()
    )
    missing = dim.join(
        keyed.select("county_fips").unique(), on="county_fips", how="anti"
    )
    if unknown.len() or mismatch.height or missing.height:
        _fail(
            f"County keys: FIPS not in the dimension {unknown.to_list()}; name "
            f"mismatches {mismatch.rows()}; counties with no tract "
            f"{missing['county_fips'].to_list()}"
        )
    if record:
        name_to_fips = dict(
            joined.select("county_name_source", "county_fips").unique().iter_rows()
        )
        manifest.record_categorical(
            column="county_fips",
            map_dict=name_to_fips,
            bronze_series=joined["county_name_source"],
            gold_series=joined["county_fips"],
        )
    return joined.drop("expected_name")

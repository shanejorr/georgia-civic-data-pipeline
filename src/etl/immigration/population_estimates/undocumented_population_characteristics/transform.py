"""Transform CMS's profile of Georgia's undocumented population into gold.

Source: the Center for Migration Studies of New York (CMS) State and National
Data Tool, undocumented population by state, data year 2024
(`cms_undoc_2024.csv` + its JSON label lookup). The files live in the sibling
topic's bronze directory, `undocumented_population_estimates/`, which the
population-estimates downloader fetches as one CMS release; this topic's own
bronze directory holds only its structure doc, whose checksum table names
those files by relative path so the freshness gate pins the bytes read here.

Measure family (data-cleaning-standards §2a): ONE, and the SAME family as
`undocumented_population_estimates` - the modeled undocumented stock. Every
category count is a partition (country of birth: a subset) of the CMS
headline, so `estimated_population` (unit count) is the only metric and the
key metric. The topic is split from its sibling for SHAPE, not family:

- The sibling's grain is `estimator` x `year` x geography and its purpose is
  comparing four estimators. Only CMS's collected file carries breakdowns
  (MPI's web profiles are not collected), for one year, so
  new categoricals there would be `all` on 52 of 53 rows (§2a coverage test)
  and every breakdown filter under Pew, MPI or DHS would return nothing.
- CMS publishes each breakdown as a margin; crossed with the sibling's
  required single-select `estimator`, most filter combinations would be empty.
- The served sibling stays byte-identical.
The one shared value is CMS's 2024 total (502,000): the `all` row here, the
`cms` row there, read from the same bronze cell (`yrsusa_tot`).

Gold shape
----------
State rows only (`county_fips` NULL). `year` = CMS's data year (2024, from the
filename). `estimator` = `cms` (the sibling's vocabulary; no `all`, kept so a
later estimator's profile is an additive enum value). Five breakdowns, each a
MARGIN published on its own and NEVER crossed with another - a breakdown row
carries `all` in the other four columns:

- `demographic` (sex, the shared FK): `female`, `male`;
- `age_bracket`: `under_5`, `5_17`, `18_20`, `21_24`, `25_34`, `35_44`,
  `45_64`, `65_plus`;
- `region_of_birth`: CMS's eight regions (its `north_america` is Mexico and
  Canada; Central America and the Caribbean are separate regions);
- `country_of_birth`: the 31 countries CMS lists (chosen nationally; NOT
  exhaustive, no `other` row: a residual would carry up to +/-16,000 of
  rounding);
- `years_in_us`: `under_5`, `5_9`, `10_14`, `15_19`, `20_plus`.
Plus one total row with every breakdown `all`. 1 + 2 + 8 + 8 + 31 + 5 = 55
rows.

How the values are read
-----------------------
The JSON codebook is read first and every code this topic uses is asserted to
carry its expected label (`TOTAL_CODES`, `BREAKDOWNS`), so a recoded release
stops the run.
The CSV is read all-string through `read_bronze_file`. Georgia is the single
`statefips = 13` row. The four universe totals (`yrsusa_tot`, `age_tot`,
`sex_tot`, `bpl_tot`) must be equal; they are the one `all` row. `entry_tot`
is a different, undefined universe (130,000) and is not read. CMS's `--`
(fewer than 1,000, not shown) becomes NULL and is allowed only in the
birthplace columns; Georgia has none in the 2024 file.

Checks at transform time (all hard failures): each breakdown's parts sum to
the total within rounding (500 per rounded cell, total included); the listed
countries sum to no more than the total; every country sits inside its CMS
region (`COUNTRY_REGION`), checked on all 52 rows of the file, so the mapping
itself is verified; and every gold cell equals `EXPECTED_GEORGIA` (the
structure doc's values).

Dedup tie-break: none needed - each cell is one bronze cell. The collision
guard runs, and `deduplicate_by_levels(..., sort_col="_source_rank")` runs as
a safety net that must remove nothing.

§4b: no masks. Every value is a non-negative published count.

Suppression and disclosure: CMS's `--` is its own withholding (NULL, with a
`null_meaning`); this platform suppresses nothing. The topic is listed in
`IMMIGRATION_DOMAIN_CONFIG["disclosure_control"]["exempt_topics"]` (modeled
estimates published as aggregates, not records of people).

Quality checks authored (§15b): state rows only; breakdowns never crossed;
one total row per estimator-year; every breakdown complete; each breakdown's
parts reconcile to the total within rounding; countries within the total and
within their region; multiples of 1,000; NULL only on birthplace rows.

Usage:
    uv run python -m \
        src.etl.immigration.population_estimates.undocumented_population_characteristics.transform
"""

from __future__ import annotations

import json
import logging
from pathlib import Path

import polars as pl

from src.utils.demographics import DEMOGRAPHIC_ALIASES, normalize_demographic_column
from src.utils.metadata import write_data_dictionary
from src.utils.readers import read_bronze_file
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

TOPIC = "undocumented_population_characteristics"
SIBLING_TOPIC = "undocumented_population_estimates"
# Shared bronze: the CMS release is archived in the sibling's directory.
BRONZE_DIR = Path(
    "data/bronze/immigration/population_estimates/undocumented_population_estimates"
)
GOLD_DIR = Path("data/gold/immigration/undocumented_population_characteristics")
CSV_NAME = "cms_undoc_2024.csv"
CODEBOOK_NAME = "cms_undoc_2024.json"
ABOUT_NAME = "cms_about_2026-09-23.html"
DATA_YEAR = 2024  # CMS's data-year label, from the filename (`_2024`)
SOURCE_URL = "https://data.cmsny.org/"

GEORGIA_FIPS = "13"
GEORGIA = "Georgia"
NATIONAL = "NATIONWIDE"
ID_COLUMNS = ["statefips", "statename"]
ALL = "all"
ESTIMATOR = "cms"
SUPPRESSED = "--"  # CMS: fewer than 1,000; not shown
ROUNDING = 1_000
HALF_ROUNDING = ROUNDING // 2

# =============================================================================
# 2. Codebook: code -> (expected CMS label, gold token), per gold column
# =============================================================================

# The four universe totals - one population, one `all` row. Each label is
# asserted against the JSON before the CSV is read.
TOTAL_CODES: dict[str, str] = {
    "yrsusa_tot": "Total",
    "age_tot": "Total",
    "sex_tot": "Total",
    "bpl_tot": "Total: All Countries",
}
HEADLINE = "yrsusa_tot"

BREAKDOWNS: dict[str, dict[str, tuple[str, str]]] = {
    "demographic": {
        "sex_catp1": ("Female", "female"),
        "sex_catp2": ("Male", "male"),
    },
    "age_bracket": {
        "age_catp1": ("Under 5", "under_5"),
        "age_catp2": ("5 to 17", "5_17"),
        "age_catp3": ("18 to 20", "18_20"),
        "age_catp4": ("21 to 24", "21_24"),
        "age_catp5": ("25 to 34", "25_34"),
        "age_catp6": ("35 to 44", "35_44"),
        "age_catp7": ("45 to 64", "45_64"),
        "age_catp8": ("65 and over", "65_plus"),
    },
    "region_of_birth": {
        "bpl_cat_contp1": ("Africa", "africa"),
        "bpl_cat_contp2": ("Asia", "asia"),
        "bpl_cat_contp3": ("Caribbean", "caribbean"),
        "bpl_cat_contp4": ("Central America", "central_america"),
        "bpl_cat_contp5": ("Europe", "europe"),
        "bpl_cat_contp6": ("North America", "north_america"),
        "bpl_cat_contp7": ("Oceania", "oceania"),
        "bpl_cat_contp8": ("South America", "south_america"),
    },
    "country_of_birth": {
        "bpl_cat_ctryp1": ("Argentina", "argentina"),
        "bpl_cat_ctryp2": ("Brazil", "brazil"),
        "bpl_cat_ctryp3": ("Canada", "canada"),
        "bpl_cat_ctryp4": ("China", "china"),
        "bpl_cat_ctryp5": ("Colombia", "colombia"),
        "bpl_cat_ctryp6": ("Dominican Republic", "dominican_republic"),
        "bpl_cat_ctryp7": ("Ecuador", "ecuador"),
        "bpl_cat_ctryp8": ("El Salvador", "el_salvador"),
        "bpl_cat_ctryp9": ("Ethiopia", "ethiopia"),
        "bpl_cat_ctryp10": ("Bangladesh", "bangladesh"),
        "bpl_cat_ctryp11": ("Guatemala", "guatemala"),
        "bpl_cat_ctryp12": ("Haiti", "haiti"),
        "bpl_cat_ctryp13": ("Honduras", "honduras"),
        "bpl_cat_ctryp14": ("India", "india"),
        "bpl_cat_ctryp15": ("Jamaica", "jamaica"),
        # CMS's label is bare "Korea": not split into North and South, so it
        # does not take the domain's `south_korea` token.
        "bpl_cat_ctryp16": ("Korea", "korea"),
        "bpl_cat_ctryp17": ("Mexico", "mexico"),
        "bpl_cat_ctryp18": ("Nicaragua", "nicaragua"),
        "bpl_cat_ctryp19": ("Nigeria", "nigeria"),
        "bpl_cat_ctryp20": ("Pakistan", "pakistan"),
        "bpl_cat_ctryp21": ("Peru", "peru"),
        "bpl_cat_ctryp22": ("Philippines", "philippines"),
        "bpl_cat_ctryp23": ("Poland", "poland"),
        "bpl_cat_ctryp24": ("Venezuela", "venezuela"),
        "bpl_cat_ctryp25": ("Vietnam", "vietnam"),
        "bpl_cat_ctryp26": ("Nepal", "nepal"),
        "bpl_cat_ctryp27": ("Afghanistan", "afghanistan"),
        "bpl_cat_ctryp28": ("Ukraine", "ukraine"),
        "bpl_cat_ctryp29": ("Russia", "russia"),
        "bpl_cat_ctryp30": ("Ghana", "ghana"),
        "bpl_cat_ctryp31": ("Chile", "chile"),
    },
    "years_in_us": {
        "yrsusa_catp1": ("Less than 5 years", "under_5"),
        "yrsusa_catp2": ("5 to 9 years", "5_9"),
        "yrsusa_catp3": ("10 to 14 years", "10_14"),
        "yrsusa_catp4": ("15 to 19 years", "15_19"),
        "yrsusa_catp5": ("20 years and over", "20_plus"),
    },
}
BREAKDOWN_COLUMNS = list(BREAKDOWNS)
# Breakdowns whose parts partition the total (countries are a subset).
PARTITIONS = ["demographic", "age_bracket", "region_of_birth", "years_in_us"]
# CMS withholds (`--`) only birthplace cells.
SUPPRESSIBLE = {"region_of_birth", "country_of_birth"}

# Each listed country's CMS region. Verified on all 52 rows of the 2024 file
# (countries <= their region + rounding in every state and nationally), which
# also shows CMS's North America is Mexico + Canada.
COUNTRY_REGION: dict[str, str] = {
    **dict.fromkeys(["ethiopia", "ghana", "nigeria"], "africa"),
    **dict.fromkeys(
        [
            "afghanistan",
            "bangladesh",
            "china",
            "india",
            "korea",
            "nepal",
            "pakistan",
            "philippines",
            "vietnam",
        ],
        "asia",
    ),
    **dict.fromkeys(["dominican_republic", "haiti", "jamaica"], "caribbean"),
    **dict.fromkeys(
        ["el_salvador", "guatemala", "honduras", "nicaragua"], "central_america"
    ),
    **dict.fromkeys(["poland", "russia", "ukraine"], "europe"),
    **dict.fromkeys(["canada", "mexico"], "north_america"),
    **dict.fromkeys(
        ["argentina", "brazil", "chile", "colombia", "ecuador", "peru", "venezuela"],
        "south_america",
    ),
}

# =============================================================================
# 3. Output schema
# =============================================================================

METRIC_COLUMNS = ["estimated_population"]
STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "demographic",
    "estimator",
    "region_of_birth",
    "country_of_birth",
    "years_in_us",
    "age_bracket",
    *METRIC_COLUMNS,
    "detail_level",
]
TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "demographic": pl.Utf8,
    "estimator": pl.Utf8,
    "region_of_birth": pl.Utf8,
    "country_of_birth": pl.Utf8,
    "years_in_us": pl.Utf8,
    "age_bracket": pl.Utf8,
    "estimated_population": pl.Int64,
    "detail_level": pl.Utf8,
}
NATURAL_KEYS = [
    "year",
    "county_fips",
    "demographic",
    "estimator",
    "region_of_birth",
    "country_of_birth",
    "years_in_us",
    "age_bracket",
]
STATE_KEYS = [k for k in NATURAL_KEYS if k != "county_fips"]

# =============================================================================
# 4. The expected cells (bronze-data-structure.md; the parse assertion)
# =============================================================================

# (breakdown column, token) -> persons; the total row is (None, ALL).
# fmt: off
EXPECTED_GEORGIA: dict[tuple[str | None, str], int] = {
    (None, ALL): 502_000,
    ("demographic", "female"): 223_000, ("demographic", "male"): 279_000,
    ("age_bracket", "under_5"): 11_000, ("age_bracket", "5_17"): 59_000,
    ("age_bracket", "18_20"): 21_000, ("age_bracket", "21_24"): 34_000,
    ("age_bracket", "25_34"): 122_000, ("age_bracket", "35_44"): 126_000,
    ("age_bracket", "45_64"): 124_000, ("age_bracket", "65_plus"): 4_000,
    ("region_of_birth", "africa"): 28_000, ("region_of_birth", "asia"): 78_000,
    ("region_of_birth", "caribbean"): 24_000,
    ("region_of_birth", "central_america"): 107_000,
    ("region_of_birth", "europe"): 8_000,
    ("region_of_birth", "north_america"): 169_000,
    ("region_of_birth", "oceania"): 1_000,
    ("region_of_birth", "south_america"): 87_000,
    ("years_in_us", "under_5"): 184_000, ("years_in_us", "5_9"): 102_000,
    ("years_in_us", "10_14"): 58_000, ("years_in_us", "15_19"): 40_000,
    ("years_in_us", "20_plus"): 118_000,
    ("country_of_birth", "mexico"): 168_000,
    ("country_of_birth", "guatemala"): 52_000,
    ("country_of_birth", "venezuela"): 51_000,
    ("country_of_birth", "india"): 40_000,
    ("country_of_birth", "el_salvador"): 24_000,
    ("country_of_birth", "honduras"): 21_000,
    ("country_of_birth", "colombia"): 14_000,
    ("country_of_birth", "haiti"): 14_000,
    ("country_of_birth", "china"): 9_000, ("country_of_birth", "korea"): 9_000,
    ("country_of_birth", "brazil"): 8_000,
    ("country_of_birth", "nicaragua"): 8_000,
    ("country_of_birth", "vietnam"): 8_000, ("country_of_birth", "peru"): 7_000,
    ("country_of_birth", "ethiopia"): 6_000,
    ("country_of_birth", "jamaica"): 6_000,
    ("country_of_birth", "nigeria"): 4_000,
    ("country_of_birth", "bangladesh"): 3_000,
    ("country_of_birth", "chile"): 3_000,
    ("country_of_birth", "philippines"): 3_000,
    ("country_of_birth", "dominican_republic"): 2_000,
    ("country_of_birth", "ghana"): 2_000, ("country_of_birth", "ukraine"): 2_000,
    ("country_of_birth", "argentina"): 1_000,
    ("country_of_birth", "canada"): 1_000,
    ("country_of_birth", "ecuador"): 1_000,
    ("country_of_birth", "pakistan"): 1_000,
    ("country_of_birth", "poland"): 1_000, ("country_of_birth", "nepal"): 1_000,
    ("country_of_birth", "afghanistan"): 1_000,
    ("country_of_birth", "russia"): 1_000,
}
# fmt: on

# =============================================================================
# 5. Reading
# =============================================================================


def _cell(value: str | None, code: str, where: str) -> int | None:
    """A CMS count cell: an integer, or None for CMS's `--` (birthplace only)."""
    text = (value or "").strip()
    if text == SUPPRESSED:
        return None
    try:
        number = float(text)
    except ValueError as exc:
        raise ValueError(f"{where} {code}: non-numeric cell {value!r}") from exc
    if number < 0 or number != int(number):
        raise ValueError(f"{where} {code}: not a non-negative integer: {value!r}")
    return int(number)


def read_codebook(manifest: TransformManifest) -> dict[str, str]:
    """The JSON label lookup, with every code this topic reads asserted."""
    path = BRONZE_DIR / CODEBOOK_NAME
    codebook: dict[str, str] = json.loads(path.read_text(encoding="utf-8"))
    manifest.record_file(path, DATA_YEAR, "cms_codebook_json", len(codebook), [])
    expected = {
        **TOTAL_CODES,
        **{c: lab for parts in BREAKDOWNS.values() for c, (lab, _) in parts.items()},
    }
    wrong = {
        c: codebook.get(c) for c, lab in expected.items() if codebook.get(c) != lab
    }
    if wrong:
        raise ValueError(f"{path.name}: codebook labels changed: {wrong}")
    return codebook


def read_csv(manifest: TransformManifest) -> pl.DataFrame:
    """The CMS CSV, all-string, with its read loss and file record."""
    path = BRONZE_DIR / CSV_NAME
    df, loss = read_bronze_file(path, infer_schema_length=0, return_loss=True)
    manifest.record_read_loss(
        DATA_YEAR, path.name, loss["raw_rows"], loss["parsed_rows"]
    )
    manifest.record_file(path, DATA_YEAR, "cms_state_tool_csv", df.height, df.columns)
    needed = [*ID_COLUMNS, *TOTAL_CODES, *(c for p in BREAKDOWNS.values() for c in p)]
    missing = [c for c in needed if c not in df.columns]
    if missing:
        raise ValueError(f"{path.name}: columns missing from the CSV: {missing}")
    manifest.record_bronze(DATA_YEAR, df.height)
    return df


def row_values(row: dict, where: str) -> dict[str, int | None]:
    """Every code this topic reads, parsed; `--` allowed on birthplace only."""
    values: dict[str, int | None] = {}
    for code in TOTAL_CODES:
        values[code] = _cell(row[code], code, where)
    for column, parts in BREAKDOWNS.items():
        for code in parts:
            values[code] = _cell(row[code], code, where)
            if values[code] is None and column not in SUPPRESSIBLE:
                raise ValueError(f"{where} {code}: `--` outside the birthplace columns")
    if any(values[c] is None for c in TOTAL_CODES):
        raise ValueError(f"{where}: a universe total is withheld")
    return values


def check_country_regions(df: pl.DataFrame, notes: dict) -> None:
    """Every country's CMS region, verified on all 52 rows of the file.

    Countries in a region must not exceed the region by more than rounding;
    this is what shows the COUNTRY_REGION mapping (and CMS's North America =
    Mexico + Canada) is right. Withheld cells are skipped.
    """
    token = {
        col: {code: tok for code, (_, tok) in parts.items()}
        for col, parts in BREAKDOWNS.items()
    }
    region_code = {tok: c for c, tok in token["region_of_birth"].items()}
    worst: dict[str, int] = {}
    violations = []
    for row in df.iter_rows(named=True):
        values = row_values(row, row["statename"] or row["statefips"])
        for region, rcode in region_code.items():
            if values[rcode] is None:
                continue
            parts = [
                values[c]
                for c, tok in token["country_of_birth"].items()
                if COUNTRY_REGION[tok] == region and values[c] is not None
            ]
            excess = sum(parts) - values[rcode]
            worst[region] = max(worst.get(region, excess), excess)
            if excess > HALF_ROUNDING * (len(parts) + 1):
                violations.append((row["statefips"], region, values[rcode], sum(parts)))
    if violations:
        raise ValueError(f"countries exceed their CMS region: {violations[:10]}")
    notes["country_region_check"] = {
        "rows_checked": df.height,
        "max_countries_minus_region_by_region": worst,
        "mapping": COUNTRY_REGION,
    }


def georgia_rows(
    df: pl.DataFrame, manifest: TransformManifest, notes: dict
) -> pl.DataFrame:
    """Georgia's CMS row unpivoted into the 55 margin rows (never crossed)."""
    ga = df.filter(pl.col("statefips").str.strip_chars() == GEORGIA_FIPS)
    if ga.height != 1 or (ga["statename"][0] or "").strip() != GEORGIA:
        raise ValueError(f"{CSV_NAME}: expected one statefips 13 (Georgia) row")
    manifest.record_filtered(
        DATA_YEAR, df.height - 1, "other states and the NATIONWIDE row (Georgia only)"
    )
    row = ga.row(0, named=True)
    values = row_values(row, GEORGIA)

    totals = {c: values[c] for c in TOTAL_CODES}
    if len(set(totals.values())) != 1:
        raise ValueError(f"Georgia universe totals disagree: {totals}")
    total = totals[HEADLINE]

    records = [{"breakdown": None, "code": HEADLINE, "label": ALL, "value": total}]
    for column, parts in BREAKDOWNS.items():
        labels = pl.Series("label", [lab for lab, _ in parts.values()])
        tokens = pl.Series("token", [tok for _, tok in parts.values()])
        map_dict = {lab: tok for lab, tok in parts.values()}
        if column == "demographic":
            # Sex goes through the shared normalizer (standards §5); the
            # codebook table only pins what it must produce. The recorded map
            # is the effective slice of DEMOGRAPHIC_ALIASES.
            normalized = labels.to_frame().select(
                normalize_demographic_column("label").alias("label")
            )["label"]
            if normalized.to_list() != tokens.to_list():
                raise ValueError(f"sex labels normalize to {normalized.to_list()}")
            map_dict = {lab: DEMOGRAPHIC_ALIASES[lab.upper()] for lab in labels}
        manifest.record_categorical(
            column=column,
            map_dict=map_dict,
            bronze_series=labels,
            gold_series=tokens,
        )
        for code, (label, tok) in parts.items():
            records.append(
                {"breakdown": column, "code": code, "label": tok, "value": values[code]}
            )
        _check_parts(column, parts, values, total)

    withheld = [r["code"] for r in records if r["value"] is None]
    notes["georgia"] = {
        "universe_totals": totals,
        "withheld_cells": withheld,
        "country_sum": sum(values[c] or 0 for c in BREAKDOWNS["country_of_birth"]),
        "not_read": {
            "entry_tot": "a different, undefined universe (130,000 for Georgia)",
            "race_*": "CMS does not say whether Pacific Islanders are in 'Asian"
            " non-Hispanic' or 'Other non-Hispanic' (standards §5b)",
            "lim_*": "liminal statuses overlap (Georgia: parts 253,000 vs lim_tot"
            " 193,000), so they cannot be one categorical",
            "yrimmig_*": "year of immigration re-bands years_in_us",
            "socio-economic families": "marital status, English ability,"
            " language, school, education, computer access, health insurance,"
            " employment, occupation, poverty, family size, income",
        },
    }
    return pl.DataFrame(records, schema_overrides={"value": pl.Int64})


def _check_parts(
    column: str, parts: dict, values: dict[str, int | None], total: int
) -> None:
    """Partitions reconcile to the total within rounding; countries stay under it."""
    got = [values[c] for c in parts if values[c] is not None]
    tolerance = HALF_ROUNDING * (len(got) + 1)
    gap = sum(got) - total
    if column in PARTITIONS and len(got) == len(parts) and abs(gap) > tolerance:
        raise ValueError(f"Georgia {column}: parts sum {sum(got):,} vs total {total:,}")
    if column == "country_of_birth" and gap > tolerance:
        raise ValueError(f"Georgia countries sum {sum(got):,} exceeds {total:,}")
    logger.info(
        f"Georgia {column}: {len(got)} parts sum {sum(got):,} (total {total:,})"
    )


# =============================================================================
# 6. Gold assembly
# =============================================================================


def build_gold(cells: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """Margin rows -> the gold columns; guard, dedup safety net, geography."""
    breakdown_cols = [
        pl.when(pl.col("breakdown") == col)
        .then(pl.col("label"))
        .otherwise(pl.lit(ALL))
        .alias(col)
        for col in BREAKDOWN_COLUMNS
    ]
    gold = cells.with_columns(
        pl.lit(DATA_YEAR).alias("year"),
        pl.lit(None, dtype=pl.Utf8).alias("county_fips"),
        pl.lit(ESTIMATOR).alias("estimator"),
        *breakdown_cols,
        pl.col("value").alias("estimated_population"),
        pl.lit("state").alias("detail_level"),
        pl.lit(0).alias("_source_rank"),
    )
    manifest.record_categorical(
        column="estimator",
        map_dict={CSV_NAME: ESTIMATOR},
        bronze_series=pl.Series([CSV_NAME]),
        gold_series=pl.Series([ESTIMATOR]),
    )
    gold = harmonize_columns(
        [gold.select([*STANDARD_COLUMNS, "_source_rank"])],
        STANDARD_COLUMNS,
        TARGET_TYPES,
    )[0]

    # Guard, then dedup. Each cell is one bronze cell, so there is no
    # tie-break to make: the safety net must remove nothing.
    assert_no_natural_key_collisions(gold, NATURAL_KEYS, METRIC_COLUMNS)
    before = gold.height
    gold = deduplicate_by_levels(
        gold, {"state": STATE_KEYS}, sort_col="_source_rank"
    ).drop("_source_rank")
    if gold.height != before:
        raise ValueError(f"dedup removed {before - gold.height} rows; expected 0")
    gold = null_aggregate_geography(
        gold, "detail_level", IMMIGRATION_DOMAIN_CONFIG["detail_level_geography_rules"]
    )
    assert_expected(gold)
    spikes = check_null_rate_spikes(gold, METRIC_COLUMNS)
    if spikes.status != "pass":
        logger.warning(f"NULL-rate spikes: {spikes.details}")
    validate_output(
        gold,
        # The metric may be NULL on a birthplace row CMS withholds ('--').
        required_non_null=[
            c for c in STANDARD_COLUMNS if c not in ("county_fips", *METRIC_COLUMNS)
        ],
        log_only=False,
    )
    return gold.sort(STATE_KEYS)


def _cell_key(row: dict) -> tuple[str | None, str]:
    """(breakdown column, token) of a gold row; (None, 'all') for the total."""
    off = [c for c in BREAKDOWN_COLUMNS if row[c] != ALL]
    if len(off) > 1:
        raise ValueError(f"crossed breakdowns in one row: {row}")
    return (off[0], row[off[0]]) if off else (None, ALL)


def assert_expected(gold: pl.DataFrame) -> None:
    """Every gold cell must equal EXPECTED_GEORGIA, and vice versa."""
    got = {_cell_key(r): r["estimated_population"] for r in gold.iter_rows(named=True)}
    problems = [
        f"{k}: parsed {got.get(k)}, expected {v}"
        for k, v in EXPECTED_GEORGIA.items()
        if got.get(k) != v
    ]
    problems += [
        f"{k}: parsed {v}, no expected entry"
        for k, v in got.items()
        if k not in EXPECTED_GEORGIA
    ]
    if problems:
        raise ValueError("Expected-cell assertion failed:\n  " + "\n  ".join(problems))
    logger.info(f"All {len(got)} gold cells match EXPECTED_GEORGIA exactly")


# =============================================================================
# 7. Contract
# =============================================================================


def _values_sql(pairs: list[tuple[str, str]]) -> str:
    return ", ".join(f"('{a}', '{b}')" for a, b in pairs)


def _parts_reconcile_check(column: str) -> dict:
    """One breakdown's parts sum to the total within 500 per rounded cell."""
    n = len(BREAKDOWNS[column])
    others = " AND ".join(f"{c} = '{ALL}'" for c in BREAKDOWN_COLUMNS if c != column)
    return {
        "name": f"{column}_parts_reconcile_to_total",
        "description": (
            f"The {n} {column} rows sum to the total row within CMS's rounding"
            f" (each cell is rounded to 1,000, so up to 500 per cell, the total"
            f" included: {HALF_ROUNDING * (n + 1):,}). The total is CMS's"
            " published figure, never a recomputed sum."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM (SELECT estimator, year, "
            f"MAX(CASE WHEN {column} = '{ALL}' THEN estimated_population END) AS t, "
            f"SUM(CASE WHEN {column} <> '{ALL}' THEN estimated_population END) AS p, "
            f"COUNT(CASE WHEN {column} <> '{ALL}' THEN estimated_population END) AS n "
            f"FROM {{object}} WHERE {others} GROUP BY estimator, year) "
            f"WHERE t IS NULL OR (n = {n} AND ABS(p - t) > {HALF_ROUNDING * (n + 1)})"
        ),
        "mustBe": 0,
    }


def quality_checks() -> list[dict]:
    not_all = " + ".join(
        f"CASE WHEN {c} <> '{ALL}' THEN 1 ELSE 0 END" for c in BREAKDOWN_COLUMNS
    )
    all_all = " AND ".join(f"{c} = '{ALL}'" for c in BREAKDOWN_COLUMNS)
    counts = ", ".join(
        f"COUNT(DISTINCT CASE WHEN {c} <> '{ALL}' THEN {c} END) AS n_{c}"
        for c in BREAKDOWN_COLUMNS
    )
    complete = " OR ".join(f"n_{c} <> {len(BREAKDOWNS[c])}" for c in BREAKDOWN_COLUMNS)
    n_countries = len(BREAKDOWNS["country_of_birth"])
    region_pairs = _values_sql(sorted(COUNTRY_REGION.items()))
    return [
        {
            "name": "county_fips_always_null",
            "description": (
                "Structural: CMS publishes states only; every row is Georgia."
            ),
            "dimension": "consistency",
            "query": "SELECT COUNT(*) FROM {object} WHERE county_fips IS NOT NULL",
            "mustBe": 0,
        },
        {
            "name": "breakdowns_never_crossed",
            "description": (
                "CMS publishes each breakdown as a margin: a row sets at most one"
                " of demographic, region_of_birth, country_of_birth, years_in_us"
                " and age_bracket to a value other than 'all'."
            ),
            "dimension": "consistency",
            "query": f"SELECT COUNT(*) FROM {{object}} WHERE ({not_all}) > 1",
            "mustBe": 0,
        },
        {
            "name": "one_total_row_per_estimator_year",
            "description": (
                "Each (estimator, year) has exactly one row with every breakdown"
                " 'all' - the estimator's published total."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM (SELECT estimator, year, SUM(CASE WHEN "
                f"{all_all} THEN 1 ELSE 0 END) AS n FROM {{object}} GROUP BY "
                "estimator, year) WHERE n <> 1"
            ),
            "mustBe": 0,
        },
        {
            "name": "every_breakdown_complete",
            "description": (
                "Each (estimator, year) carries every published category of every"
                " breakdown: 2 sexes, 8 regions, "
                f"{n_countries} countries, 5 years-in-U.S. bands and 8 age"
                " brackets."
            ),
            "dimension": "completeness",
            "query": (
                f"SELECT COUNT(*) FROM (SELECT estimator, year, {counts} FROM"
                f" {{object}} GROUP BY estimator, year) WHERE {complete}"
            ),
            "mustBe": 0,
        },
        *[_parts_reconcile_check(c) for c in PARTITIONS],
        {
            "name": "countries_within_total",
            "description": (
                f"The {n_countries} listed countries are a subset of the"
                " population (CMS lists no 'other'), so they sum to no more"
                " than the total plus rounding."
            ),
            "dimension": "accuracy",
            "query": (
                "SELECT COUNT(*) FROM (SELECT estimator, year, "
                f"MAX(CASE WHEN {all_all} THEN estimated_population END) AS t, "
                f"SUM(CASE WHEN country_of_birth <> '{ALL}' THEN "
                "estimated_population END) AS c FROM {object} GROUP BY estimator,"
                f" year) WHERE c > t + {HALF_ROUNDING * (n_countries + 1)}"
            ),
            "mustBe": 0,
        },
        {
            "name": "countries_within_their_region",
            "description": (
                "Each listed country lies in one CMS region (North America is"
                " Mexico and Canada; Central America and the Caribbean are"
                " separate), so a region's countries sum to no more than the"
                " region plus rounding."
            ),
            "dimension": "accuracy",
            "query": (
                "SELECT COUNT(*) FROM (SELECT g.estimator, g.year, m.region, "
                "SUM(g.estimated_population) AS c, COUNT(*) AS k FROM {object} g "
                f"JOIN (VALUES {region_pairs}) AS m(country, region) ON "
                "g.country_of_birth = m.country GROUP BY g.estimator, g.year, "
                "m.region) AS c JOIN (SELECT estimator, year, region_of_birth AS "
                "region, estimated_population AS r FROM {object} WHERE "
                f"region_of_birth <> '{ALL}') AS r ON c.estimator = r.estimator "
                "AND c.year = r.year AND c.region = r.region "
                f"WHERE c.c > r.r + {HALF_ROUNDING} * (c.k + 1)"
            ),
            "mustBe": 0,
        },
        {
            "name": "rounded_to_thousand",
            "description": (
                "CMS rounds every published cell to the nearest 1,000; a value"
                " off that grid is a misread cell."
            ),
            "dimension": "accuracy",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE estimated_population IS NOT"
                f" NULL AND estimated_population % {ROUNDING} <> 0"
            ),
            "mustBe": 0,
        },
        {
            "name": "null_only_on_birthplace_rows",
            "description": (
                "CMS withholds ('--', fewer than 1,000) only birthplace cells, so"
                " a NULL may appear only on a region_of_birth or country_of_birth"
                " row; the total and the other breakdowns are never NULL."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE estimated_population IS NULL"
                f" AND region_of_birth = '{ALL}' AND country_of_birth = '{ALL}'"
            ),
            "mustBe": 0,
        },
    ]


def build_limitations(notes: dict) -> str:
    ga = notes["georgia"]
    total = ga["universe_totals"][HEADLINE]
    countries = ga["country_sum"]
    return " ".join(
        [
            "A MODELED ESTIMATE, not a count of people: the Center for Migration"
            " Studies of New York (CMS) estimates the undocumented population"
            " from American Community Survey microdata (logical edits that"
            " remove likely legal residents, population controls by country,"
            " and an undercount adjustment; method: Robert Warren, Journal on"
            " Migration and Human Security, 2021). CMS labels the release data"
            " year 2024 and does not state the underlying ACS vintage. CMS"
            " publishes no margin of error; the figures are uncertain by an"
            " unquantified amount.",
            f"The 'all' row ({total:,}) is the same CMS figure served as"
            f" estimator = 'cms', year = 2024 in {SIBLING_TOPIC}, which compares"
            " CMS with Pew, MPI and DHS. Of the four estimators' files collected"
            " here, only CMS's state file carries breakdowns, so this topic has"
            " CMS alone; MPI publishes state profiles with differently banded"
            " breakdowns on its website, which are not collected. For the size of"
            " Georgia's undocumented population, and how the estimators differ"
            f" (340,000-502,000 for the latest years), use {SIBLING_TOPIC}.",
            "BREAKDOWNS ARE NEVER CROSSED: CMS publishes each one separately"
            " (sex, age, region of birth, country of birth, years in the U.S.)."
            " A breakdown row carries 'all' in the other four columns, so filter"
            " one breakdown at a time, keep the rest at 'all', and never sum"
            " across two breakdowns (there is no 'women from Mexico' cell).",
            "Rounding: CMS rounds every cell to the nearest 1,000, so each value"
            " is within 500 of CMS's unrounded estimate, and a breakdown's parts"
            " need not add to the total: the age brackets sum to 501,000 against"
            " 502,000. On birthplace rows CMS also withholds values under 1,000"
            " (below), and it does not say whether it applies that rule before or"
            " after rounding, so a published birthplace 1,000 means roughly"
            " 500-1,499 or 1,000-1,499.",
            "region_of_birth uses CMS's eight regions. CMS's north_america is"
            " Mexico and Canada, with central_america and caribbean as separate"
            " regions - unlike the DHS OHSS north_america in the naturalizations"
            " and new_permanent_residents topics (which includes Central America"
            " and the Caribbean) and the ACS regions in the census topics.",
            f"country_of_birth lists the {len(BREAKDOWNS['country_of_birth'])}"
            " countries CMS publishes, chosen by CMS nationally; it is NOT"
            f" exhaustive: the listed countries sum to {countries:,} of"
            f" {total:,}, and there is no 'other' row (a residual would carry up"
            " to +/-16,000 of rounding). 'korea' is CMS's unsplit 'Korea';"
            " 'china' is CMS's 'China' (CMS does not say whether Hong Kong and"
            " Taiwan are included). CMS does not show a country or region with"
            " fewer than 1,000 undocumented residents in a state ('--' in its"
            " file, NULL here); no Georgia cell is withheld in the 2024 release.",
            "years_in_us is years since arrival in the United States at the data"
            " year: under_5 (184,000) matches CMS's own 'arrived 2020 onward'"
            " count. demographic carries sex (female, male) as the ACS records"
            " it; age_bracket follows CMS's eight age bands.",
            "Not included: CMS's race and Hispanic-origin breakdown (CMS does not"
            " say whether Pacific Islanders fall in 'Asian non-Hispanic' or"
            " 'Other non-Hispanic'); its liminal-status flags (DACA, TPS,"
            " parole, SIJS, U/T visa, pending asylum), whose categories overlap"
            " (Georgia's sum to 253,000 against 193,000 people with any liminal"
            " status) and so cannot be one breakdown; its period-of-entry table"
            " (an undefined smaller universe); its year-of-immigration table"
            " (the same information as years_in_us); and its socio-economic"
            " tables (marital status, English ability, language, school"
            " enrollment, education, computer access, health insurance,"
            " employment, occupation, poverty, family size, income).",
            "Georgia statewide only: CMS publishes states, not counties, and the"
            " other states and the national row are not included. Every value"
            " is CMS's published aggregate; this platform applies no suppression"
            " or adjustment. CMS's term is 'undocumented'.",
        ]
    )


def contract_columns() -> list[dict]:
    def tokens(column: str) -> list[str]:
        return [ALL, *sorted(tok for _, tok in BREAKDOWNS[column].values())]

    margin = (
        " A margin: never crossed with another breakdown, so on these rows"
        " every other breakdown column is 'all'."
    )
    return [
        {
            "name": "year",
            "type": "int32",
            "nullable": False,
            "example": DATA_YEAR,
            "description": (
                "CMS's data year as labeled by its State and National Data Tool"
                " (2024); the underlying ACS vintage is not stated. Not a federal"
                " fiscal year."
            ),
        },
        {
            "name": "county_fips",
            "type": "string",
            "example": None,
            "description": (
                "Always NULL: CMS publishes states only. Kept for the immigration"
                " domain's shared key shape."
            ),
        },
        {
            "name": "demographic",
            "type": "string",
            "nullable": False,
            "validValues": [ALL, "female", "male"],
            "example": "female",
            "short_description": "Sex (female, male); 'all' = everyone.",
            "description": "Sex as the ACS records it: female or male; 'all' = total."
            + margin,
        },
        {
            "name": "estimator",
            "type": "string",
            "nullable": False,
            "validValues": [ESTIMATOR],
            "example": ESTIMATOR,
            "short_description": "Who produced the estimate (cms).",
            "description": (
                "The organization whose model produced the estimate: cms = Center"
                " for Migration Studies of New York, the only one of the four"
                f" estimators in {SIBLING_TOPIC} whose collected state file"
                " carries breakdowns. No 'all' total: estimators are never"
                " summed."
            ),
        },
        {
            "name": "region_of_birth",
            "type": "string",
            "nullable": False,
            "validValues": tokens("region_of_birth"),
            "example": "central_america",
            "short_description": "CMS world region of birth; 'all' = everyone.",
            "description": (
                "CMS's region of birth: africa, asia, caribbean, central_america,"
                " europe, north_america (Mexico and Canada), oceania,"
                " south_america; 'all' = total. Not the DHS OHSS or ACS regions."
                + margin
            ),
        },
        {
            "name": "country_of_birth",
            "type": "string",
            "nullable": False,
            "validValues": tokens("country_of_birth"),
            "example": "mexico",
            "short_description": "Country of birth (31 CMS-listed); 'all' = everyone.",
            "description": (
                "Country of birth, for the 31 countries CMS lists (not"
                " exhaustive; no 'other'); 'all' = total. korea is CMS's unsplit"
                " 'Korea'." + margin
            ),
        },
        {
            "name": "years_in_us",
            "type": "string",
            "nullable": False,
            "validValues": tokens("years_in_us"),
            "example": "under_5",
            "short_description": "Years lived in the U.S.; 'all' = everyone.",
            "description": (
                "Years since arrival in the United States: under_5, 5_9, 10_14,"
                " 15_19, 20_plus; 'all' = total." + margin
            ),
        },
        {
            "name": "age_bracket",
            "type": "string",
            "nullable": False,
            "validValues": tokens("age_bracket"),
            "example": "25_34",
            "short_description": "Age group; 'all' = everyone.",
            "description": (
                "Age: under_5, 5_17, 18_20, 21_24, 25_34, 35_44, 45_64, 65_plus;"
                " 'all' = total." + margin
            ),
        },
        {
            "name": "estimated_population",
            "type": "int64",
            "unit": "count",
            "key_metric": True,
            "example": 168000,
            "label": "Estimated Undocumented Population",
            "short_description": (
                "CMS's modeled estimate of undocumented Georgia residents in the group."
            ),
            "null_meaning": (
                "withheld by CMS ('--'): fewer than 1,000 people, not shown -"
                " birthplace rows only; none in the 2024 Georgia release"
            ),
            "description": (
                "CMS's estimate of the undocumented residents of Georgia in the"
                " row's group (every breakdown 'all' = the whole population),"
                " rounded to the nearest 1,000. A modeled stock, not a count."
            ),
        },
    ]


def emit_contract(notes: dict) -> None:
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        title="Undocumented Immigrant Population Characteristics",
        summary=(
            "The Center for Migration Studies' 2024 profile of Georgia's"
            " undocumented population by sex, age, birthplace and years in the"
            " U.S."
        ),
        description=(
            "Characteristics of Georgia's undocumented immigrant population from"
            " the Center for Migration Studies of New York (CMS), data year 2024:"
            " CMS's modeled estimate of 502,000 broken down, one breakdown at a"
            " time, by sex, age bracket, world region of birth, country of birth"
            " (31 countries) and years in the United States. For the size of"
            " the population and how Pew, MPI, CMS and DHS compare, use"
            f" {SIBLING_TOPIC}."
        ),
        usage=(
            "Star-schema fact table of Georgia statewide rows (county_fips always"
            " NULL). Keep every breakdown column at 'all' for the total; to break"
            " down, set ONE of demographic, age_bracket, region_of_birth,"
            " country_of_birth or years_in_us and keep the others at 'all' -"
            " never two at once. Sum only within one breakdown. Read directly"
            " with DuckDB over Parquet."
        ),
        columns=contract_columns(),
        source=(
            "Center for Migration Studies of New York, State and National Data"
            " Tool (undocumented population, data year 2024)"
        ),
        source_url=SOURCE_URL,
        update_frequency="irregular",
        year_range=(DATA_YEAR, DATA_YEAR),
        limitations=build_limitations(notes),
        # CMS withholds birthplace cells under 1,000 ('--' -> NULL); a zero
        # would be a real (rounded) zero. No Georgia cell is withheld today.
        suppressed_to_null=True,
        zero_is_real=True,
        quality_checks=quality_checks(),
        default_detail="states",
        search_aliases={
            "en": [
                "unauthorized immigrants",
                "undocumented migrants",
                "undocumented demographics",
                "undocumented by age",
                "birthplace of undocumented",
                "length of residence",
                "CMS estimates",
                "unauthorized population profile",
            ],
            "es": [
                "inmigrantes sin papeles",
                "indocumentados",
                "migrantes indocumentados",
                "perfil de indocumentados",
                "indocumentados por edad",
                "años de residencia",
                "estimaciones del CMS",
                "población sin papeles",
            ],
        },
    )


# =============================================================================
# 8. Pipeline
# =============================================================================


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)
    notes: dict = {}

    # 1. Codebook (asserted), CSV, the country->region mapping on every row.
    read_codebook(manifest)
    df = read_csv(manifest)
    check_country_regions(df, notes)

    # 2. Georgia's row -> the 55 margin rows, reconciled; gold assembly.
    cells = georgia_rows(df, manifest, notes)
    gold = build_gold(cells, manifest)

    # 3. Manifest, export.
    manifest.add_note(
        "shared_bronze",
        f"reads {CSV_NAME} and {CODEBOOK_NAME} from the {SIBLING_TOPIC} bronze"
        f" directory ({ABOUT_NAME} is cited, not parsed); the sibling serves the"
        " same headline cell as estimator = 'cms'",
    )
    for key in sorted(notes):
        manifest.add_note(key, notes[key])
    manifest.add_note(
        "row_flow",
        "bronze = the 52 CSV rows (51 states + NATIONWIDE); 51 filtered (Georgia"
        " only); Georgia's row unpivots into 55 gold rows (1 total + 2 + 8 + 8 +"
        " 31 + 5 margin rows)",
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

    # 4. Contract, then ALWAYS LAST: validate against it.
    emit_contract(notes)
    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete: {gold.height} rows")


if __name__ == "__main__":
    main()

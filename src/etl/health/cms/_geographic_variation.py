"""Shared reader and declarations for the CMS Medicare Geographic Variation topics (C4).

CMS's Original Medicare Geographic Variation public use file (data.cms.gov
``6219697b-8f6c-4164-bed4-cd9317c58ebc``, the "latest" pointer) lands once, in
the shared bronze directory ``data/bronze/health/cms/geographic_variation/``
(``gv_county_ga.json``, ``gv_state_ga.json``: the data API's Georgia county and
state rows as served, plus ``dataset_meta.json`` naming the release and the
dictionary and methods PDFs), and feeds the four C4 gold topics
(``docs/health-data-sources.md`` C4; the shared ``bronze-data-structure.md``
proposes the split):

- ``health/cms/medicare_spending_per_capita``: Medicare payment, per capita
  and in total, actual and standardized, by service;
- ``health/cms/medicare_service_utilization``: the volume of use by service
  (stays, days, visits, episodes and events per 1,000 beneficiaries). CMS's
  users per service and their share of beneficiaries are a separate family
  (people, not volume), not built;
- ``health/cms/medicare_readmissions`` and ``health/cms/medicare_er_visits``.

This module holds what they share, so they read and describe the source the
same way. Keep its interface stable; extend it only additively (new
functions or constants, or new keyword arguments with defaults).

Source shape: two JSON arrays of row objects, every value a string, the same
246 keys in the same order as ``dataset_meta.json``'s headers. One row per
``YEAR`` x geography x ``BENE_AGE_LVL``: county rows (``BENE_GEO_LVL``
"County", ``BENE_GEO_DESC`` "GA-Appling", ``BENE_GEO_CD`` the 5-digit county
FIPS) carry age level "All" only, 160 a year (the 159 counties plus
"GA-UNKNOWN" ``13000``); state rows ("State", "GA", "13") carry "All", "<65"
and ">=65". Calendar years of service 2014 to the release's last year.

Markers: ``*`` is CMS's suppression (any figure built on fewer than 11
beneficiaries or service users; data dictionary notes). ``NA`` is "not
produced": the 22 PQI (preventable admission) columns on every county row
and, on Georgia's under-65 and 65-and-over rows, in the age bands outside
the row's age group (CMS publishes PQI rates for Georgia's state rows only:
482 numeric cells in the 2014-2024 release), and the Population-Based
Payment reduction columns before 2017. :func:`cast_values` turns both into
NULL but counts them separately (``marker_counts``) so each topic's
``null_meaning`` can say which one a NULL is.

Population (methods paper, "Study Population"): every figure covers Original
Medicare (fee-for-service) beneficiaries with Part A and Part B and Original
Medicare for every month they were entitled (``BENES_OM_CNT``); anyone in
Medicare Advantage at any point in the year, or with Part A or Part B alone,
is left out. Per-capita and per-1,000 figures divide by ``BENES_OM_CNT``.
Georgia's Medicare Advantage share is high (:func:`medicare_advantage_facts`),
so in many counties the figures describe a fee-for-service minority.

Geography: state rows (``county_fips`` and ``tract_geoid`` NULL) and county
rows (``tract_geoid`` NULL). GA-UNKNOWN (``13000``) is not a county and is
fully suppressed: dropped and recorded as filtered (the run stops if it ever
carries a number). Georgia's state row is CMS's own figure; it equals the sum
of the 159 counties plus the few beneficiaries CMS places in no county
(:func:`note_state_vs_counties`, manifest only). That gap is, in effect, the
suppressed GA-UNKNOWN row, so served prose never states it, in beneficiaries,
dollars or percent (the health domain's rule: no residual that reveals a
suppressed cell); :func:`state_row_sentence` says it in words.

State age levels: ``add_keys(keep_age_brackets=...)`` maps
``BENE_AGE_LVL`` to the ``age_bracket`` categorical (``all``, ``under_65``,
``65_plus``, the census topics' bracket vocabulary) or drops the two state-only
bracket rows (recorded as filtered). Under-65 and 65-and-over partition
``all`` (beneficiary counts exactly, dollar amounts within CMS's rounding).
County rows are ``all`` only.

Interface:

- Constants: :data:`BRONZE_DIR`, :data:`SOURCE_URL`, :data:`SOURCE_NAME`,
  :data:`DATASET_ID`, :data:`SUPPRESSED`, :data:`NOT_PRODUCED`,
  :data:`UNKNOWN_COUNTY_FIPS`, :data:`NUM_GEORGIA_COUNTIES`,
  :data:`MIN_CELL`, :data:`ID_COLUMNS`, :data:`ERA`, :data:`AGE_COLUMN`,
  :data:`AGE_ALL`, :data:`AGE_MAP`, :data:`AGE_VALUES`,
  :data:`OM_BENEFICIARIES_SOURCE`, :data:`NUM_OM_BENEFICIARIES`,
  :data:`SERVICE_COLUMN`, :data:`SERVICE_ALL`, :data:`TOTAL_PREFIX`.
- The service-prefix map: :class:`Service`, :data:`SERVICES` (the 17
  categories with per-service payment, users and volume columns, in CMS's
  column order), :data:`OTHER_PART_B` (payment amounts only),
  :data:`SERVICES_BY_PREFIX`; :data:`COLUMN_EXCEPTIONS` +
  :func:`source_column` (the regular ``<PREFIX>_<SUFFIX>`` name -> CMS's
  actual column, e.g. ``FQHC_RHC_MDCR_STDZD_PYMT_PU``).
- :class:`Release` + :func:`read_release` (``dataset_meta.json``).
- :func:`read_geographic_variation` ``(manifest) -> (DataFrame, Release)``:
  both files, all-Utf8, with ``_level``; header, string, level, key,
  year and row-count checks; records files, read loss, bronze rows per year.
- :func:`key_columns` ``(keep_age_brackets)``, :func:`key_types`,
  :func:`dedup_keys`.
- :func:`add_keys` ``(df, manifest, keep_age_brackets=...)``: ``year``,
  ``county_fips``, ``tract_geoid``, ``age_bracket`` (when kept),
  ``detail_level``; drops GA-UNKNOWN (and the state bracket rows when not
  kept), recorded; checks county names against the counties dimension.
- :func:`unpivot_services` (wide -> long by ``service``).
- :func:`marker_counts`, :func:`cast_values` (``*`` / ``NA`` -> NULL,
  counted separately; anything else non-numeric stops the run).
- :class:`MedicareAdvantageFacts` + :func:`medicare_advantage_facts`.
- :func:`note_state_vs_counties` (the gap, on the manifest only).
- Contract pieces: :func:`key_column_declarations`,
  :func:`om_beneficiaries_column`, :func:`shared_quality_checks`, and the
  prose :data:`ORIGINAL_MEDICARE_SENTENCE`, :func:`ma_share_sentence`,
  :data:`SUPPRESSION_SENTENCE`, :data:`UNKNOWN_COUNTY_SENTENCE`,
  :func:`state_row_sentence` (:data:`STATE_ROW_SENTENCE`: Georgia vs its
  counties in words, never a figure; checks the beneficiary gap first),
  :func:`release_sentence`,
  :data:`AGE_BRACKET_SENTENCE`, :func:`source_citation`; the short lead
  :data:`ORIGINAL_MEDICARE_LEAD` (fits Data Talk's 500-character cut beside
  :func:`ma_share_sentence`) and :data:`POPULATION_SENTENCE`.

Changed 2026-10-28, when only the spending and utilization topics used
them: ``state_gap_sentence``, which printed the gap, is gone, and
:func:`state_row_sentence` takes only the beneficiary gap and prints no
figure.
"""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

import polars as pl

from src.etl.health.cms.download import GV_ID, GV_PAGE, META_FILE
from src.utils.transformers import TransformManifest

logger = logging.getLogger(__name__)

# =============================================================================
# Constants
# =============================================================================

BRONZE_DIR = Path("data/bronze/health/cms/geographic_variation")
COUNTIES_DIM = Path("data/gold/_dimensions/counties.parquet")
SOURCE_URL = GV_PAGE
DATASET_ID = GV_ID
SOURCE_NAME = (
    "Centers for Medicare & Medicaid Services (CMS), Medicare Geographic "
    "Variation - by National, State & County"
)

FIRST_HEALTH_YEAR = 2000  # domain floor (src/etl/health/CLAUDE.md, Year semantics)
NUM_GEORGIA_COUNTIES = 159
STATE_FIPS = "13"
STATE_DESC = "GA"
UNKNOWN_COUNTY_FIPS = "13000"
UNKNOWN_COUNTY_DESC = "GA-UNKNOWN"
SUPPRESSED = "*"  # fewer than MIN_CELL beneficiaries or users
# CMS does not produce the figure: PQI on county rows (and outside a state
# row's age band), PBP before 2017.
NOT_PRODUCED = "NA"
MIN_CELL = 11  # CMS suppresses figures built on fewer than 11 (data dictionary)
ERA = "gv_puf"  # one 246-column schema in every year of the release

ID_COLUMNS = ["YEAR", "BENE_GEO_LVL", "BENE_GEO_DESC", "BENE_GEO_CD", "BENE_AGE_LVL"]
# BENE_GEO_LVL -> detail level (HEALTH_DETAIL_LEVEL_FILES keys) and the file
# each level was saved to by src/etl/health/cms/download.py.
GEO_LEVELS = {"State": "state", "County": "county"}
LEVEL_FILES = {"state": "gv_state_ga.json", "county": "gv_county_ga.json"}

# BENE_AGE_LVL -> gold age_bracket (the census topics' bracket vocabulary:
# 'under_5', '65_plus'). County rows are "All" only.
AGE_COLUMN = "age_bracket"
AGE_ALL = "all"
AGE_MAP: dict[str, str] = {"All": AGE_ALL, "<65": "under_65", ">=65": "65_plus"}
AGE_VALUES = [AGE_ALL, "under_65", "65_plus"]
STATE_AGE_LEVELS = set(AGE_MAP)
COUNTY_AGE_LEVELS = {"All"}

OM_BENEFICIARIES_SOURCE = "BENES_OM_CNT"
NUM_OM_BENEFICIARIES = "num_om_beneficiaries"

SERVICE_COLUMN = "service"
SERVICE_ALL = "all"
TOTAL_PREFIX = "TOT"  # TOT_MDCR_* : all services together

_NUMBER_PATTERN = r"^-?\d+(\.\d+)?$"
_RELEASE_PATTERN = re.compile(
    r"^(\d{4})-(\d{4}) Original Medicare Geographic Variation Public Use File\.csv$"
)


# =============================================================================
# The service-prefix map
# =============================================================================


@dataclass(frozen=True)
class Service:
    """One CMS service category: its column prefix and gold vocabulary."""

    prefix: str  # CMS column prefix (IP_MDCR_PYMT_AMT -> "IP")
    value: str  # gold `service` value
    label: str  # plain-language name
    definition: str  # what CMS counts in it (data dictionary / methods paper)
    users_column: str | None  # Original Medicare beneficiaries using it


# The 17 categories CMS publishes payment, users and volume for, in the
# file's column order. Definitions follow the data dictionary; the Part B
# physician categories (E&M, procedures, tests, imaging, DME, ambulance,
# treatments) are RBCS groups (methods paper, Appendix 2).
SERVICES: list[Service] = [
    Service(
        "IP",
        "inpatient",
        "Inpatient hospital",
        "hospital inpatient stays: acute care hospitals paid under the IPPS, "
        "critical access hospitals, inpatient psychiatric facilities and "
        "other inpatient Part A services",
        "BENES_IP_CVRD_STAY_CNT",
    ),
    Service(
        "OP",
        "outpatient",
        "Hospital outpatient",
        "hospital outpatient department services (OPPS hospitals and "
        "critical access hospital outpatient departments); outpatient "
        "dialysis facilities are their own category",
        "BENES_OP_CNT",
    ),
    Service(
        "ASC",
        "ambulatory_surgery_center",
        "Ambulatory surgery center",
        "ambulatory surgery center services",
        "BENES_ASC_CNT",
    ),
    Service(
        "SNF",
        "skilled_nursing_facility",
        "Skilled nursing facility",
        "post-acute skilled nursing facility stays",
        "BENES_SNF_CNT",
    ),
    Service(
        "IRF",
        "inpatient_rehabilitation_facility",
        "Inpatient rehabilitation facility",
        "inpatient rehabilitation facility stays",
        "BENES_IRF_CNT",
    ),
    Service(
        "LTCH",
        "long_term_care_hospital",
        "Long-term care hospital",
        "long-term care hospital stays",
        "BENES_LTCH_CNT",
    ),
    Service(
        "HH",
        "home_health",
        "Home health",
        "home health agency services",
        "BENES_HH_CNT",
    ),
    Service(
        "HOSPC",
        "hospice",
        "Hospice",
        "hospice care",
        "BENES_HOSPC_CNT",
    ),
    Service(
        "EM",
        "evaluation_and_management",
        "Evaluation and management",
        "evaluation and management visits by physicians and other "
        "practitioners (office, hospital, nursing facility, emergency "
        "department and other E&M services; RBCS)",
        "BENES_EM_CNT",
    ),
    Service(
        "PRCDRS",
        "procedures",
        "Procedures",
        "procedures billed by physicians and other practitioners, "
        "anesthesia included (RBCS)",
        "BENES_PRCDRS_CNT",
    ),
    Service(
        "TESTS",
        "tests",
        "Tests",
        "laboratory and other tests (RBCS)",
        "BENES_TESTS_CNT",
    ),
    Service(
        "IMGNG",
        "imaging",
        "Imaging",
        "imaging: CT, MRI, nuclear medicine, ultrasound, X-ray (RBCS)",
        "BENES_IMGNG_CNT",
    ),
    Service(
        "DME",
        "durable_medical_equipment",
        "Durable medical equipment",
        "durable medical equipment, supplies, oxygen, orthotics and drugs "
        "given through DME (RBCS)",
        "BENES_DME_CNT",
    ),
    Service(
        "OP_DLYS",
        "outpatient_dialysis_facility",
        "Outpatient dialysis facility",
        "outpatient dialysis facility services",
        "BENES_OP_DLYS_CNT",
    ),
    Service(
        "FQHC_RHC",
        "fqhc_and_rural_health_clinic",
        "Federally qualified health center and rural health clinic",
        "federally qualified health center and rural health clinic visits",
        "BENES_FQHC_RHC_CNT",
    ),
    Service(
        "AMBLNC",
        "ambulance",
        "Ambulance",
        "ambulance services",
        "BENES_AMBLNC_CNT",
    ),
    Service(
        "TRTMNTS",
        "treatments",
        "Treatments",
        "Part B treatments: chemotherapy, other injections and infusions, "
        "radiation oncology, physician dialysis services, and physical, "
        "occupational and speech therapy (RBCS)",
        "BENES_TRTMNTS_CNT",
    ),
]
# CMS's "other Part B services": payment amounts only (no per capita, share,
# per user, users or volume). RBCS "Other": spinal manipulation, vision,
# hearing and speech services (methods paper; ambulance is its own category).
OTHER_PART_B = Service(
    "PTB_OTHR_SRVCS",
    "other_part_b_services",
    "Other Part B services",
    "other Part B services that fit no category above (RBCS 'Other': spinal "
    "manipulation, vision, hearing and speech services)",
    None,
)
SERVICES_BY_PREFIX: dict[str, Service] = {
    s.prefix: s for s in [*SERVICES, OTHER_PART_B]
}

# Regular "<PREFIX>_<SUFFIX>" name -> CMS's actual column, where CMS departs
# from its own pattern. source_column() applies these and checks the result
# against the release headers.
COLUMN_EXCEPTIONS: dict[str, str] = {
    "FQHC_RHC_MDCR_STDZD_PYMT_PER_USER": "FQHC_RHC_MDCR_STDZD_PYMT_PU",
    "PTB_OTHR_SRVCS_MDCR_STDZD_PYMT_AMT": "PTB_OTHR_SRVCS_MDCR_STDZD_PYMT",
    "PRCDRS_EVNTS_PER_1000_BENES": "PRCDR_EVNTS_PER_1000_BENES",
    "BENES_IP_CNT": "BENES_IP_CVRD_STAY_CNT",
}


def source_column(name: str, headers: list[str]) -> str:
    """CMS's column for a regular ``<PREFIX>_<SUFFIX>`` name.

    Applies :data:`COLUMN_EXCEPTIONS`; a name that is not in ``headers``
    after that stops the run (a rename would otherwise NULL a gold column).
    """
    actual = COLUMN_EXCEPTIONS.get(name, name)
    if actual not in headers:
        raise ValueError(f"source column {actual!r} (for {name!r}) not in release")
    return actual


# =============================================================================
# Release metadata
# =============================================================================


@dataclass(frozen=True)
class Release:
    """The CMS release the bronze rows came from (``dataset_meta.json``)."""

    file_name: str
    first_year: int
    last_year: int
    headers: list[str] = field(hash=False)
    csv_modified: str
    csv_sha1: str

    @property
    def label(self) -> str:
        """``"2014-2024"``."""
        return f"{self.first_year}-{self.last_year}"


def read_release(bronze_dir: Path = BRONZE_DIR) -> Release:
    """Parse ``dataset_meta.json``: the release file name, its years, headers."""
    meta = json.loads((bronze_dir / META_FILE).read_text())["meta"]
    name = meta["data_file_name"]
    match = _RELEASE_PATTERN.fullmatch(name)
    if match is None:
        raise ValueError(f"{META_FILE}: unrecognized release file name {name!r}")
    file_meta = meta["data_file_meta_data"]
    modified = datetime.fromtimestamp(int(file_meta["csvFileModifiedTime"]), tz=UTC)
    return Release(
        file_name=name,
        first_year=int(match.group(1)),
        last_year=int(match.group(2)),
        headers=list(meta["headers"]),
        csv_modified=modified.strftime("%Y-%m-%d"),
        csv_sha1=file_meta["csvFileSHA1"],
    )


# =============================================================================
# Reading
# =============================================================================


def _read_file(path: Path, headers: list[str]) -> tuple[pl.DataFrame, int]:
    """One API response -> all-Utf8 DataFrame; returns it with the raw rows."""
    raw = json.loads(path.read_text())
    if not isinstance(raw, list):
        raise ValueError(f"{path.name}: expected a JSON array of rows")
    for i, row in enumerate(raw):
        if list(row) != headers:
            raise ValueError(
                f"{path.name} row {i}: keys differ from dataset_meta.json headers "
                f"(missing {sorted(set(headers) - set(row))}, "
                f"unexpected {sorted(set(row) - set(headers))})"
            )
        bad = [k for k, v in row.items() if not isinstance(v, str)]
        if bad:
            raise ValueError(f"{path.name} row {i}: non-string values in {bad}")
    df = pl.DataFrame(raw, schema={h: pl.Utf8 for h in headers}, orient="row")
    return df, len(raw)


def _check_shape(df: pl.DataFrame, release: Release) -> None:
    """Levels, keys, years and per-year row counts are what the release has."""
    level_labels = {v: k for k, v in GEO_LEVELS.items()}
    wrong = df.filter(
        pl.col("BENE_GEO_LVL") != pl.col("_level").replace_strict(level_labels)
    )
    if wrong.height:
        raise ValueError(f"{wrong.height} rows sit in another level's file")
    state = df.filter(pl.col("_level") == "state")
    bad_state = state.filter(
        (pl.col("BENE_GEO_CD") != STATE_FIPS)
        | (pl.col("BENE_GEO_DESC") != STATE_DESC)
        | ~pl.col("BENE_AGE_LVL").is_in(sorted(STATE_AGE_LEVELS))
    )
    if bad_state.height:
        raise ValueError(f"unexpected state rows: {bad_state.select(ID_COLUMNS)}")
    county = df.filter(pl.col("_level") == "county")
    bad_county = county.filter(
        ~pl.col("BENE_GEO_CD").str.contains(r"^13\d{3}$")
        | ~pl.col("BENE_GEO_DESC").str.starts_with("GA-")
        | ~pl.col("BENE_AGE_LVL").is_in(sorted(COUNTY_AGE_LEVELS))
    )
    if bad_county.height:
        raise ValueError(f"unexpected county rows: {bad_county.select(ID_COLUMNS)}")
    dupes = (
        df.group_by("YEAR", "BENE_GEO_CD", "BENE_AGE_LVL")
        .len()
        .filter(pl.col("len") > 1)
    )
    if dupes.height:
        raise ValueError(f"(YEAR, BENE_GEO_CD, BENE_AGE_LVL) repeats: {dupes}")
    if not df["YEAR"].str.contains(r"^\d{4}$").all():
        raise ValueError("YEAR is not a 4-digit year on every row")
    years = sorted(int(y) for y in df["YEAR"].unique())
    if years != list(range(release.first_year, release.last_year + 1)):
        raise ValueError(f"years {years} differ from the {release.label} release")
    per_year = df.group_by("YEAR").agg(
        (pl.col("_level") == "state").sum().alias("states"),
        (pl.col("_level") == "county").sum().alias("counties"),
    )
    expected_states = len(STATE_AGE_LEVELS)
    expected_counties = NUM_GEORGIA_COUNTIES + 1  # + GA-UNKNOWN
    off = per_year.filter(
        (pl.col("states") != expected_states)
        | (pl.col("counties") != expected_counties)
    )
    if off.height:
        raise ValueError(
            f"years without {expected_states} state rows and {expected_counties} "
            f"county rows: {off.sort('YEAR')}"
        )


def read_geographic_variation(
    manifest: TransformManifest, bronze_dir: Path = BRONZE_DIR
) -> tuple[pl.DataFrame, Release]:
    """Read both files into one all-Utf8 DataFrame (plus ``_level``).

    Checks each row's keys against ``dataset_meta.json``'s headers and that
    every value is a string, then the levels, keys, years and per-year row
    counts (:func:`_check_shape`). Records each file (under the release's
    last year; the files span every year), its read loss (JSON rows vs
    parsed rows), the bronze rows per year (both levels) and a ``release``
    note.
    """
    release = read_release(bronze_dir)
    if release.headers[: len(ID_COLUMNS)] != ID_COLUMNS:
        raise ValueError(f"{META_FILE}: identifier columns changed")
    frames = []
    for level, name in LEVEL_FILES.items():
        path = bronze_dir / name
        df, raw_rows = _read_file(path, release.headers)
        manifest.record_read_loss(release.last_year, name, raw_rows, df.height)
        manifest.record_file(path, release.last_year, ERA, df.height, release.headers)
        frames.append(df.with_columns(pl.lit(level).alias("_level")))
    df = pl.concat(frames)
    _check_shape(df, release)

    for year, n in df.group_by("YEAR").len().sort("YEAR").iter_rows():
        manifest.record_bronze(int(year), int(n))
    manifest.add_note(
        "release",
        {
            "file_name": release.file_name,
            "label": release.label,
            "csv_modified_utc": release.csv_modified,
            "csv_sha1": release.csv_sha1,
            "dataset_id": DATASET_ID,
            "rows": {
                lvl: int(df.filter(pl.col("_level") == lvl).height)
                for lvl in LEVEL_FILES
            },
        },
    )
    logger.info(f"Read {df.height:,} rows ({release.label} release) from {bronze_dir}")
    return df, release


# =============================================================================
# Keys
# =============================================================================


def key_columns(keep_age_brackets: bool) -> list[str]:
    """Gold key columns: the health geography prefix (+ ``age_bracket``)."""
    keys = ["year", "county_fips", "tract_geoid"]
    return [*keys, AGE_COLUMN] if keep_age_brackets else keys


def key_types(keep_age_brackets: bool) -> dict[str, pl.DataType]:
    types: dict[str, pl.DataType] = {
        "year": pl.Int32,
        "county_fips": pl.Utf8,
        "tract_geoid": pl.Utf8,
    }
    if keep_age_brackets:
        types[AGE_COLUMN] = pl.Utf8
    return types


def dedup_keys(keep_age_brackets: bool, extra: list[str] | None = None) -> dict:
    """``deduplicate_by_levels`` keys per detail level (+ a topic's categoricals)."""
    extra = list(extra or [])
    state = ["year", AGE_COLUMN] if keep_age_brackets else ["year"]
    county = (
        ["year", "county_fips", AGE_COLUMN]
        if keep_age_brackets
        else ["year", "county_fips"]
    )
    return {"state": [*state, *extra], "county": [*county, *extra]}


def _check_county_names(county: pl.DataFrame) -> None:
    """CMS's "GA-<name>" agrees with the counties dimension (case-insensitive:
    CMS writes "Dekalb", "Mcintosh"); a FIPS missing from the dimension, or a
    name that differs otherwise, stops the run."""
    dim = pl.read_parquet(COUNTIES_DIM)
    names = county.select("county_fips", "BENE_GEO_DESC").unique()
    joined = names.join(dim, on="county_fips", how="left")
    missing = joined.filter(pl.col("county_name").is_null())
    mismatched = joined.filter(
        ("GA-" + pl.col("county_name")).str.to_lowercase()
        != pl.col("BENE_GEO_DESC").str.to_lowercase()
    )
    if missing.height or mismatched.height:
        raise ValueError(
            f"County FIPS not in the counties dimension: {missing.to_dicts()}; "
            f"names disagreeing with it: {mismatched.to_dicts()}"
        )
    if names["county_fips"].n_unique() != NUM_GEORGIA_COUNTIES:
        raise ValueError(
            f"{names['county_fips'].n_unique()} counties, "
            f"expected {NUM_GEORGIA_COUNTIES}"
        )


def add_keys(
    df: pl.DataFrame, manifest: TransformManifest, *, keep_age_brackets: bool
) -> pl.DataFrame:
    """Add the gold keys and ``detail_level``; drop GA-UNKNOWN.

    ``year`` from ``YEAR`` (strict cast); ``county_fips`` = ``BENE_GEO_CD`` on
    county rows, NULL on the state rows; ``tract_geoid`` NULL; ``age_bracket``
    from ``BENE_AGE_LVL`` via :data:`AGE_MAP` (recorded categorical) when
    ``keep_age_brackets``, else the state "<65" / ">=65" rows are dropped and
    recorded per year as filtered (``state_age_bracket_rows_not_served``).
    GA-UNKNOWN (``13000``) is dropped and recorded per year as filtered
    (``unknown_county_13000``); every one of its non-key cells must be ``*``
    or ``NA``. Source columns are kept for the topic's selection.
    """
    data_cols = [c for c in df.columns if c not in ID_COLUMNS and c != "_level"]
    unknown = df.filter(pl.col("BENE_GEO_CD") == UNKNOWN_COUNTY_FIPS)
    if not (unknown["BENE_GEO_DESC"] == UNKNOWN_COUNTY_DESC).all():
        raise ValueError(f"{UNKNOWN_COUNTY_FIPS} is not {UNKNOWN_COUNTY_DESC}")
    published = unknown.select(
        pl.sum_horizontal(
            [~pl.col(c).is_in([SUPPRESSED, NOT_PRODUCED]) for c in data_cols]
        ).sum()
    ).item()
    if published:
        raise ValueError(
            f"{UNKNOWN_COUNTY_DESC} ({UNKNOWN_COUNTY_FIPS}) carries {published} "
            "published values; it was fully suppressed. Decide how to serve it."
        )
    for year, n in unknown.group_by("YEAR").len().sort("YEAR").iter_rows():
        manifest.record_filtered(int(year), int(n), "unknown_county_13000")
    df = df.filter(pl.col("BENE_GEO_CD") != UNKNOWN_COUNTY_FIPS)
    logger.info(f"Dropped {unknown.height} {UNKNOWN_COUNTY_DESC} rows")

    if not keep_age_brackets:
        brackets = df.filter(pl.col("BENE_AGE_LVL") != "All")
        for year, n in brackets.group_by("YEAR").len().sort("YEAR").iter_rows():
            manifest.record_filtered(
                int(year), int(n), "state_age_bracket_rows_not_served"
            )
        df = df.filter(pl.col("BENE_AGE_LVL") == "All")

    keyed = df.with_columns(
        pl.col("YEAR").cast(pl.Int32, strict=True).alias("year"),
        pl.when(pl.col("_level") == "county")
        .then(pl.col("BENE_GEO_CD"))
        .otherwise(None)
        .alias("county_fips"),
        pl.lit(None, dtype=pl.Utf8).alias("tract_geoid"),
        pl.col("_level").alias("detail_level"),
    )
    if keep_age_brackets:
        keyed = keyed.with_columns(
            pl.col("BENE_AGE_LVL")
            .replace_strict(AGE_MAP, return_dtype=pl.Utf8)
            .alias(AGE_COLUMN)
        )
        manifest.record_categorical(
            column=AGE_COLUMN,
            map_dict=AGE_MAP,
            bronze_series=keyed["BENE_AGE_LVL"],
            gold_series=keyed[AGE_COLUMN],
        )
    if keyed.filter(pl.col("year") < FIRST_HEALTH_YEAR).height:
        raise ValueError(f"years before the domain floor {FIRST_HEALTH_YEAR}")
    _check_county_names(keyed.filter(pl.col("detail_level") == "county"))
    return keyed


# =============================================================================
# Reshaping and values
# =============================================================================


def unpivot_services(
    df: pl.DataFrame,
    keys: list[str],
    column_maps: dict[str, dict[str, str | None]],
) -> pl.DataFrame:
    """Wide -> long: one row per input row x ``service`` value.

    ``column_maps`` is ``{service value: {gold measure: source column or
    None}}``; every map names the same measures in the same order. A None
    source becomes a NULL Utf8 cell (the measure is not published for that
    service). Values stay Utf8 so :func:`cast_values` sees the markers.
    """
    measures = None
    frames = []
    for value, cmap in column_maps.items():
        if measures is None:
            measures = list(cmap)
        elif list(cmap) != measures:
            raise ValueError(f"service {value!r}: measures {list(cmap)} != {measures}")
        frames.append(
            df.select(
                *keys,
                pl.lit(value).alias(SERVICE_COLUMN),
                *[
                    (
                        pl.col(src).alias(gold)
                        if src is not None
                        else pl.lit(None, dtype=pl.Utf8).alias(gold)
                    )
                    for gold, src in cmap.items()
                ],
            )
        )
    return pl.concat(frames)


def marker_counts(
    df: pl.DataFrame, columns: list[str], by: list[str] | None = None
) -> pl.DataFrame:
    """Per column (and ``by`` group): cells holding ``*`` and ``NA``."""
    by = list(by or [])
    parts = []
    for col in columns:
        agg = df.group_by(by) if by else None
        exprs = [
            (pl.col(col) == SUPPRESSED).sum().alias("suppressed"),
            (pl.col(col) == NOT_PRODUCED).sum().alias("not_produced"),
        ]
        out = agg.agg(exprs) if agg is not None else df.select(exprs)
        parts.append(out.with_columns(pl.lit(col).alias("column")))
    result = pl.concat(parts).select("column", *by, "suppressed", "not_produced")
    return result.sort(["column", *by])


def cast_values(
    df: pl.DataFrame,
    types: dict[str, pl.DataType],
    manifest: TransformManifest,
    *,
    note_key: str = "source_markers",
    by: list[str] | None = None,
) -> tuple[pl.DataFrame, pl.DataFrame]:
    """Cast the Utf8 ``types`` columns: ``*`` and ``NA`` -> NULL.

    Every other value must be a plain number (anything else stops the run, so
    a NULL in gold is always one of CMS's two markers, never a parse
    failure). Returns the typed frame and the :func:`marker_counts` table
    (nonzero groups noted on the manifest under ``note_key``), so the topic
    can word each column's ``null_meaning`` from what actually occurs.
    """
    bad = {
        col: df.filter(
            pl.col(col).is_not_null()
            & ~pl.col(col).is_in([SUPPRESSED, NOT_PRODUCED])
            & ~pl.col(col).str.contains(_NUMBER_PATTERN)
        )[col]
        .unique()
        .head(5)
        .to_list()
        for col in types
    }
    bad = {k: v for k, v in bad.items() if v}
    if bad:
        raise ValueError(f"values neither a number nor '*' / 'NA': {bad}")
    counts = marker_counts(df, list(types), by)
    nonzero = counts.filter((pl.col("suppressed") > 0) | (pl.col("not_produced") > 0))
    manifest.add_note(note_key, nonzero.to_dicts())
    typed = df.with_columns(
        [
            pl.when(pl.col(col).is_in([SUPPRESSED, NOT_PRODUCED]))
            .then(None)
            .otherwise(pl.col(col))
            .cast(dtype, strict=True)
            .alias(col)
            for col, dtype in types.items()
        ]
    )
    return typed, counts


# =============================================================================
# Medicare Advantage context and the state row
# =============================================================================


@dataclass(frozen=True)
class MedicareAdvantageFacts:
    """How much of each place's Medicare population the figures describe.

    From the latest year's 'All' rows: CMS's MA participation rate
    (``MA_PRTCPTN_RATE``, Medicare Advantage beneficiaries / beneficiaries
    with Parts A and B) and the Original Medicare share of all beneficiaries
    (``BENES_OM_CNT`` / ``BENES_TOTAL_CNT``, our calculation).
    """

    year: int
    state_ma_rate: float
    county_ma_max: float
    county_ma_max_name: str
    state_om_share: float
    county_om_share_min: float
    county_om_share_max: float
    counties_om_below_half: int


def medicare_advantage_facts(keyed: pl.DataFrame) -> MedicareAdvantageFacts:
    """:class:`MedicareAdvantageFacts` from :func:`add_keys`' frame."""
    year = int(keyed["year"].max())
    rows = keyed.filter(
        (pl.col("year") == year) & (pl.col("BENE_AGE_LVL") == "All")
    ).select(
        "detail_level",
        "BENE_GEO_DESC",
        pl.col("MA_PRTCPTN_RATE").cast(pl.Float64, strict=True).alias("ma"),
        (
            pl.col(OM_BENEFICIARIES_SOURCE).cast(pl.Float64, strict=True)
            / pl.col("BENES_TOTAL_CNT").cast(pl.Float64, strict=True)
        ).alias("om_share"),
    )
    state = rows.filter(pl.col("detail_level") == "state")
    county = rows.filter(pl.col("detail_level") == "county")
    if state.height != 1 or county.height != NUM_GEORGIA_COUNTIES:
        raise ValueError(f"{year}: expected 1 state and 159 county 'All' rows")
    top = county.sort("ma", descending=True).row(0, named=True)
    return MedicareAdvantageFacts(
        year=year,
        state_ma_rate=float(state["ma"][0]),
        county_ma_max=float(top["ma"]),
        county_ma_max_name=str(top["BENE_GEO_DESC"]).removeprefix("GA-"),
        state_om_share=float(state["om_share"][0]),
        county_om_share_min=float(county["om_share"].min()),
        county_om_share_max=float(county["om_share"].max()),
        counties_om_below_half=int((county["om_share"] < 0.5).sum()),
    )


def note_state_vs_counties(
    df: pl.DataFrame,
    column: str,
    manifest: TransformManifest,
    filters: pl.Expr | None = None,
) -> dict:
    """Georgia's row minus the sum of its counties per year, noted.

    Not an identity (GA-UNKNOWN's suppressed beneficiaries and rounding), so
    nothing stops the run here; the range goes on the manifest under
    ``state_minus_counties_<column>`` and is returned (``{"min", "max",
    "max_relative", ...}``) for :func:`state_row_sentence`'s check. Never
    print it in served prose: it is, in effect, CMS's suppressed GA-UNKNOWN
    row. ``filters`` narrows the rows first (e.g. one service, age_bracket
    'all').
    """
    rows = df.filter(filters) if filters is not None else df
    if AGE_COLUMN in rows.columns:
        rows = rows.filter(pl.col(AGE_COLUMN) == AGE_ALL)
    county = (
        rows.filter(pl.col("detail_level") == "county")
        .group_by("year")
        .agg(
            pl.col(column).sum().alias("_counties"),
            pl.col(column).null_count().alias("_nulls"),
        )
    )
    state = rows.filter(pl.col("detail_level") == "state").select("year", column)
    gap = state.join(county, on="year").with_columns(
        (pl.col(column) - pl.col("_counties")).alias("_gap"),
    )
    if gap.height != rows["year"].n_unique():
        raise ValueError(f"{column}: state or county rows missing for some year")
    summary = {
        "min": float(gap["_gap"].min()),
        "max": float(gap["_gap"].max()),
        "max_relative": float((gap["_gap"] / gap[column]).abs().max()),
        "years_with_suppressed_county": int((gap["_nulls"] > 0).sum()),
    }
    manifest.add_note(f"state_minus_counties_{column}", summary)
    return summary


# =============================================================================
# Contract pieces
# =============================================================================


def _pct(x: float) -> str:
    """0.3518 -> '35%%' (the contract prose escapes a literal %)."""
    return f"{round(x * 100):.0f}%%"


def source_citation(release: Release) -> str:
    return (
        f"{SOURCE_NAME}, data.cms.gov dataset {DATASET_ID}, {release.label} "
        f"release ({release.file_name})"
    )


ORIGINAL_MEDICARE_SENTENCE = (
    "Original Medicare (fee-for-service) only: CMS counts beneficiaries with "
    "Part A, Part B and Original Medicare for every month they were entitled "
    "(num_om_beneficiaries); anyone in Medicare Advantage at any point in the "
    "year, or with Part A or Part B alone, is left out."
)


def ma_share_sentence(facts: MedicareAdvantageFacts) -> str:
    """The Medicare Advantage caveat, in figures from the release."""
    return (
        f"In {facts.year} those beneficiaries were {_pct(facts.state_om_share)} "
        f"of Georgia's Medicare beneficiaries and "
        f"{round(facts.county_om_share_min * 100):.0f}-"
        f"{_pct(facts.county_om_share_max)} "
        "of each county's (Medicare Advantage up to "
        f"{_pct(facts.county_ma_max)}, {facts.county_ma_max_name} County), so "
        "county figures can describe a fee-for-service minority."
    )


SUPPRESSION_SENTENCE = (
    f"CMS suppresses figures built on fewer than {MIN_CELL} beneficiaries or "
    "service users ('*'); they are NULL here and never filled in from other "
    "figures."
)

UNKNOWN_COUNTY_SENTENCE = (
    f"CMS's {UNKNOWN_COUNTY_DESC} row ({UNKNOWN_COUNTY_FIPS}), beneficiaries "
    "placed in no county, is fully suppressed and left out."
)


STATE_ROW_SENTENCE = (
    "Georgia's row is CMS's own figure, not a sum of the county rows: it "
    "also counts the handful of beneficiaries CMS places in no county "
    f"({UNKNOWN_COUNTY_DESC}), so the {NUM_GEORGIA_COUNTIES} counties need "
    "not add up to it exactly."
)


def state_row_sentence(beneficiaries: dict) -> str:
    """Georgia's row vs its counties, in words: :data:`STATE_ROW_SENTENCE`.

    ``beneficiaries`` is :func:`note_state_vs_counties`' result for
    ``num_om_beneficiaries`` (age 'all'). Georgia minus its counties is, in
    effect, CMS's suppressed GA-UNKNOWN row, so no figure of it (count,
    dollars or percent) is printed; "a handful" holds while the gap is 0 to
    ``MIN_CELL - 1`` a year (GA-UNKNOWN is suppressed, so under 11). Outside
    that the run stops: re-check the source and the prose.
    """
    if beneficiaries["min"] < 0 or beneficiaries["max"] >= MIN_CELL:
        raise ValueError(
            "Georgia minus its counties is outside 0 to "
            f"{MIN_CELL - 1} beneficiaries in some year ({beneficiaries}); "
            "STATE_ROW_SENTENCE ('a handful') no longer fits: re-check"
        )
    return STATE_ROW_SENTENCE


def release_sentence(release: Release) -> str:
    return (
        f"From CMS's {release.label} release (file updated "
        f"{release.csv_modified}); each release restates earlier years, so the "
        "figures here are replaced when the data is refreshed."
    )


AGE_BRACKET_SENTENCE = (
    "age_bracket 'under_65' (beneficiaries entitled by disability or "
    "end-stage renal disease) and '65_plus' exist for Georgia only; county "
    "rows are 'all'."
)


def key_column_declarations(release: Release, keep_age_brackets: bool) -> list[dict]:
    """Contract declarations for :func:`key_columns` (in order)."""
    cols = [
        {
            "name": "year",
            "type": "int32",
            "nullable": False,
            "example": release.last_year,
            "description": (
                "Calendar year of service (claims by date of service, January "
                f"to December), {release.first_year}-{release.last_year} "
                f"(CMS's {release.label} release)."
            ),
        },
        {
            "name": "county_fips",
            "type": "string",
            "example": "13121",
            "description": (
                "5-digit county FIPS code of the beneficiaries' residence (CMS "
                "BENE_GEO_CD); NULL on the Georgia state row. CMS's "
                f"{UNKNOWN_COUNTY_DESC} ({UNKNOWN_COUNTY_FIPS}) is left out."
            ),
        },
        {
            "name": "tract_geoid",
            "type": "string",
            "description": (
                "Always NULL: CMS publishes state and county figures only. Kept "
                "for the health domain's standard key shape."
            ),
        },
    ]
    if keep_age_brackets:
        cols.append(
            {
                "name": AGE_COLUMN,
                "type": "string",
                "nullable": False,
                "validValues": AGE_VALUES,
                "example": AGE_ALL,
                "short_description": (
                    "'all' = every beneficiary; 'under_65' / '65_plus' (Georgia only)."
                ),
                "description": (
                    "Beneficiary age group (CMS BENE_AGE_LVL): 'all' (every "
                    "age), 'under_65' (entitled by disability or end-stage "
                    "renal disease) and '65_plus'. CMS publishes the two "
                    "brackets for Georgia only; county rows are 'all'. The "
                    "brackets partition 'all' (beneficiary counts exactly, "
                    "dollar amounts within CMS's rounding). Pin 'all' to "
                    "compare places."
                ),
            }
        )
    return cols


def om_beneficiaries_column(
    metric_component: str | None = "denominator", extra: str = ""
) -> dict:
    """``num_om_beneficiaries`` (CMS ``BENES_OM_CNT``), optionally a component."""
    col = {
        "name": NUM_OM_BENEFICIARIES,
        "type": "int64",
        "unit": "count",
        "label": "Original Medicare Beneficiaries",
        "example": 716088,
        "null_meaning": (
            f"Suppressed by CMS (fewer than {MIN_CELL} beneficiaries). Not seen "
            "on any state or county row in the current release."
        ),
        "description": (
            "Original Medicare (fee-for-service) beneficiaries living in the "
            "place: Part A, Part B and Original Medicare for every month they "
            "were entitled, new enrollees and people who died during the year "
            "included (CMS BENES_OM_CNT). Not every Medicare beneficiary: "
            "Medicare Advantage enrollees and people with Part A or B alone "
            "are left out." + (f" {extra}" if extra else "")
        ),
    }
    if metric_component is not None:
        col["metric_component"] = metric_component
    return col


def shared_quality_checks(release: Release, keep_age_brackets: bool) -> list[dict]:
    """Checks every C4 topic's gold satisfies (keys, geography, coverage)."""
    checks = [
        {
            "name": "years_within_release",
            "description": (
                f"Years run {release.first_year}-{release.last_year}, the "
                f"{release.label} release (after the health domain's "
                f"{FIRST_HEALTH_YEAR} floor)."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE year < {release.first_year}"
                f" OR year > {release.last_year}"
            ),
            "mustBe": 0,
        },
        {
            "name": "state_and_county_rows_only",
            "description": (
                "Structural fact: CMS publishes Georgia and its counties, so "
                "tract_geoid is always NULL."
            ),
            "dimension": "consistency",
            "query": "SELECT COUNT(*) FROM {object} WHERE tract_geoid IS NOT NULL",
            "mustBe": 0,
        },
        {
            "name": "every_year_has_all_counties",
            "description": (
                f"Each year has rows for all {NUM_GEORGIA_COUNTIES} counties "
                f"(CMS's {UNKNOWN_COUNTY_DESC} row is left out)."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, COUNT(DISTINCT county_fips)"
                " AS n FROM {object} GROUP BY year)"
                f" WHERE n <> {NUM_GEORGIA_COUNTIES}"
            ),
            "mustBe": 0,
        },
    ]
    if keep_age_brackets:
        checks += [
            {
                "name": "every_year_has_state_rows_for_each_age_bracket",
                "description": (
                    "Each year has Georgia rows for 'all', 'under_65' and '65_plus'."
                ),
                "dimension": "completeness",
                "query": (
                    "SELECT COUNT(*) FROM (SELECT year, COUNT(DISTINCT"
                    f" {AGE_COLUMN}) FILTER (WHERE county_fips IS NULL) AS n"
                    " FROM {object} GROUP BY year)"
                    f" WHERE n <> {len(AGE_VALUES)}"
                ),
                "mustBe": 0,
            },
            {
                "name": "age_brackets_state_only",
                "description": (
                    "CMS publishes the under-65 and 65-and-over rows for "
                    "Georgia only: county rows are age_bracket 'all'."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE county_fips IS NOT NULL"
                    f" AND {AGE_COLUMN} <> '{AGE_ALL}'"
                ),
                "mustBe": 0,
            },
        ]
    else:
        checks.append(
            {
                "name": "every_year_has_the_state_row",
                "description": "Each year has the Georgia row.",
                "dimension": "completeness",
                "query": (
                    "SELECT COUNT(*) FROM (SELECT DISTINCT year FROM {object}) y"
                    " WHERE NOT EXISTS (SELECT 1 FROM {object} s"
                    " WHERE s.year = y.year AND s.county_fips IS NULL)"
                ),
                "mustBe": 0,
            }
        )
    return checks


# =============================================================================
# Added by medicare_spending_per_capita (2026-10-28): short lead prose
# =============================================================================

# Data Talk keeps only a topic's limitations up to the last full stop before
# character 500: this short form of the population caveat fits there beside
# ma_share_sentence(); POPULATION_SENTENCE gives the full definition later
# without repeating the "only:" lead.
# CMS counts every month a beneficiary was entitled (new enrollees and people
# who died in the year are included), so not "all year" (2026-10-28).
ORIGINAL_MEDICARE_LEAD = (
    "Original Medicare (fee-for-service) only: beneficiaries in Original "
    "Medicare Parts A and B, counted for each month entitled, not all "
    "enrollees."
)

POPULATION_SENTENCE = (
    "Who is covered: CMS counts beneficiaries with Part A, Part B and "
    "Original Medicare for every month they were entitled "
    "(num_om_beneficiaries), new enrollees and people who died during the "
    "year included; anyone in Medicare Advantage at any point in the year, "
    "or with Part A or Part B alone, is left out."
)

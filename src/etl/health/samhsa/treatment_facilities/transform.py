"""Transform SAMHSA's National Directories into treatment_facilities.

How many behavioral health treatment facilities SAMHSA's National Directories
list in each Georgia county and the state, by directory (substance use, mental
health, or either) and by five key services (a federally certified opioid
treatment program, buprenorphine, naltrexone, accepts Medicaid, telehealth),
survey years 2021-2024. Each facility is placed in one county by its ZIP code.

Bronze: ``data/bronze/health/samhsa/treatment_facilities/`` (structure doc +
catalog entry C6.4 of ``docs/health-data-sources.md``): one substance-use (SU)
and one mental-health (MH) workbook per directory year 2022-2025, national, as
served; each has a ``Facilities List`` sheet (one row per listed facility:
name, address, ZIP, phones, ``service_code_info``) and a ``Service Code
Reference`` sheet. ZIP-to-county placement reads ``census/reference/zcta``,
``census/reference/blocks`` and ``health/reference/hrsa_zip_zcta_crosswalk``
through ``src/etl/health/_zip_county.py`` (this topic's ``bronze:`` list).
Any file not pinned in ``FILES`` stops the run.

Measure-family verdict (§2a; the structure doc's Measure-Family Assessment,
SINGLE TOPIC): one event, a treatment facility listed in a directory. Every
service count is a subset of the same listings (criterion 3).

Key metric (§4c): ``num_facilities`` (``count``): the topic is a headcount of
places. No ``metric_component``, no ``pooled_rates``. No per-resident rate:
bronze holds no population series (a 2020 Census denominator for 2021-2024
would be our calculation); recommended later, with OASIS's county population.

Design decisions (the caller's design, 2026-10-28; judgment items in the run
report):

1. **``year`` is the N-SUMHSS survey year,** the directory year minus one.
   SAMHSA states that every facility's information in the 2025 directories
   (published March 2026) was provided in response to the 2024 N-SUMHSS, and
   so on back to the 2022 directories (2021 survey). ``year`` 2024 therefore
   describes facilities as they answered the survey in 2024, which matches
   the domain's calendar-year rule; ``year_meaning`` names the directory
   edition of every year.
2. **``directory``**: ``substance_use`` (the National Directory of Drug and
   Alcohol Use Treatment Facilities: facilities approved by their State
   Substance Use Agency), ``mental_health`` (the National Directory of Mental
   Health Treatment Facilities) and ``all`` (a facility listed in either,
   counted once). Each listing row is one facility, SAMHSA's own unit: rows
   sharing a name and street but differing in program name (``name2``) are
   separate programs, counted separately (asserted unique per directory).
3. **Matching the two directories for ``all``** (there is no facility id).
   Pass 1 pairs an SU and an MH listing with the same name, program name,
   street and ZIP; pass 2 pairs the remaining listings with the same name,
   street and ZIP where exactly one listing on each side is left and one of
   them has no program name; pass 3 pairs the ``MANUAL_PAIRS`` pins, one
   facility whose two listings spell its name or street differently (10
   pairs, 2021-2022, found by the data reviews; a pin that matches no
   unpaired listing, or several, stops the run). Names and streets are compared
   lower-cased with every character but letters and digits removed
   (``- - -`` and an empty street are the same withheld address). Paired
   listings share a ZIP, so a pair is one facility in one county. A facility
   in both directories offers a service in ``all`` when either listing shows
   it (the two listings disagree on Medicaid or telehealth for a few pairs a
   year; counted on the manifest). The match is our rule: a facility listed
   under different names or street spellings and not pinned counts twice in
   ``all``. Five more pairs that share a provider, street and ZIP but carry
   different program names are left unpaired (a judgment for Shane).
4. **``service``**: ``all`` (every listing) plus five services, one code each,
   pinned with the reference sheet's category and name in every file
   (``SERVICES``): ``OTP`` (Federally-certified Opioid Treatment Program),
   ``BU`` (Buprenorphine used in Treatment), ``NU`` (Naltrexone used in
   Treatment), ``MD`` (Medicaid accepted) and ``TELE`` (Telemedicine/telehealth
   therapy). The five codes keep their code, category and name in all eight
   files (checked); other codes are renamed between years and are not used.
   The MH directory records no opioid treatment codes (asserted: its reference
   sheets lack them), so ``mental_health`` has no rows for the three opioid
   services, and ``all`` for those services counts SU listings only.
5. **Unknown codes stop the run.** Every code in a Georgia listing's
   ``service_code_info`` must be on that file's reference sheet, except the
   pinned ``STALE_CODES``: in the 2025 directories ``MI`` (federal military
   insurance on the 2024 sheets) is renamed ``TRICARE``, yet 441 MH and 456
   SU listings nationally (6 and 9 in Georgia) still carry ``MI`` in their
   payment group, and the 2025 SU sheet reuses ``MI`` for motivational
   interviewing. A stale code is accepted only in a group of its pinned
   category (payment). Each served code's group must hold only codes of the
   served code's category (stale codes aside), so a code is never read in
   another category's sense.
6. **One facility, one county** (the ZCTA bronze report's facility rule):
   ``_zip_county.largest_county``, the county holding most of the ZIP's ZCTA's
   2020 residents. A Georgia ZIP that is not a 2020 ZCTA (a PO box or
   hospital ZIP) takes the ZCTA HRSA's ZIP Code to ZCTA crosswalk assigns it
   (the ZCTA around its ZIP point; the points are Esri's, via HRSA; Shane,
   2026-10-30), through ``_zip_county.resolve_zcta``: the survey year's own
   edition, 2022 for 2021 (the 2021 edition is on 2010-based ZCTAs). Three
   such ZIPs occur, and ``CROSSWALK_PLACEMENT_PINS`` checks they still place
   where their records put them (the hand pins they replaced): ``31799``
   Archbold Northside, Thomasville -> ZCTA 31792 -> Thomas; ``30459``
   Pineland BHDD Johns Place, Statesboro -> 30458 -> Bulloch; ``30061``
   Extension Inc Womens Campus, a Marietta PO box -> 30060 -> Cobb. Another
   crosswalk-placed ZIP is allowed and recorded; a listing whose ZIP neither
   source places stops the run (every listing is placed).
7. **Rows**: 159 counties plus a Georgia row (both FKs NULL) per year x
   ``directory`` x ``service`` (15 cells: 3 x 6 minus the MH opioid three),
   zero-filled: the directories are complete lists of what they list, so a
   county with no listing is a real 0. Every listing is placed, so county rows
   sum to the state row, which equals SAMHSA's Georgia listing counts.
   ``tract_geoid`` is always NULL. ``directory`` and ``service`` are
   ``non_additive``.
8. **The 2024 MH listings jump** (Georgia 138 -> 232; the national MH
   directory grows about 70%, 8,319 -> 14,103 listings, while SU grows 10%):
   a change in who is listed, not real growth. ``limitations`` says so inside
   Data Talk's cut, with "directory listings, not a census" and the one-county
   ZIP placement (``check_limitations_cut``).

Georgia filter: ``state == "GA"`` (asserted: every Georgia row's ZIP is a
Georgia ZIP, and no other state's row has one); the rest of the nation is
recorded per year via ``record_filtered`` (``facility_not_in_georgia``).

Reading: both sheets with ``pl.read_excel(engine="calamine",
infer_schema_length=0)`` (every value a string), not ``read_bronze_file``,
which reads only the first sheet and would turn markers such as ``-`` into
NULL. 2023's capitalized headers are lower-cased; both headers are pinned
exactly. Read loss: rows read against the sheet's declared XML dimension and
the pinned national row count (structure doc); any difference stops the run.

Dedup tie-break: a documented no-op. Every gold cell is one group-by of the
listings, as the collision guard and grain-uniqueness check confirm;
``sort_col="num_facilities"`` would keep the larger count if a key repeated.

§4b masks: none. Counts are built from the listings.

Personal data: bronze holds facility names, addresses and the facilities'
business phone numbers (no emails; names are organizations). Names and
streets are read only to match the directories, and never leave this module;
cities and phones are never read.

Quality checks authored (§15b): counties sum to the state row; a complete
cube (15 cells, one state and 159 county rows each, every year); every service
within its ``all`` row; ``directory = 'all'`` between the larger directory and
their sum (equal to SU for the opioid services); counts never NULL;
``tract_geoid`` always NULL; years within the survey years.

Usage:
    uv run python -m src.etl.health.samhsa.treatment_facilities.transform
"""

from __future__ import annotations

import logging
import re
import zipfile
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import unquote

import polars as pl

from src.etl.health import _zip_county as zc
from src.etl.health.samhsa.download import (
    DIRECTORIES_PAGE,
    DIRECTORY_FILES,
    KIND_NAME,
    REPORTS_ROOT,
)
from src.utils.crosswalks import load_counties_dimension
from src.utils.metadata import write_data_dictionary
from src.utils.transformers import (
    HEALTH_DETAIL_LEVEL_FILES,
    TransformManifest,
    assert_no_natural_key_collisions,
    deduplicate_by_levels,
    export_to_parquet,
    harmonize_columns,
    null_aggregate_geography,
    validate_output,
)
from src.utils.validators import (
    HEALTH_DOMAIN_CONFIG,
    check_null_rate_spikes,
    run_topic_validation,
)

logger = logging.getLogger(__name__)

# =============================================================================
# 1. Configuration and bronze pins (from the structure doc)
# =============================================================================

TOPIC = "treatment_facilities"
BRONZE_DIR = Path("data/bronze/health/samhsa/treatment_facilities")
GOLD_DIR = Path("data/gold/health/treatment_facilities")
DOC_FILES = frozenset({"_provenance.md", "bronze-data-structure.md"})
NUM_GEORGIA_COUNTIES = 159
GEORGIA = "GA"

FACILITY_SHEET = "Facilities List"
REFERENCE_SHEET = "Service Code Reference"
# Lower-cased (2023 capitalizes them); identical in order in all eight files.
FACILITY_COLUMNS = [
    "name1", "name2", "street1", "street2", "city", "state", "zip", "phone",
    "intake1", "intake2", "intake1a", "intake2a", "service_code_info",
]  # fmt: skip
REFERENCE_COLUMNS = [
    "category_code", "category_name", "service_code", "service_name",
    "service_description",
]  # fmt: skip

SU, MH = "SU", "MH"
DIRECTORY_MAP = {SU: "substance_use", MH: "mental_health"}


@dataclass(frozen=True)
class FileSpec:
    """One pinned workbook: its directory year, kind and structure-doc counts."""

    name: str
    directory_year: int
    kind: str  # SU or MH
    url: str
    national_rows: int
    georgia_rows: int
    reference_codes: int

    @property
    def year(self) -> int:
        """The N-SUMHSS survey year whose answers the directory lists."""
        return self.directory_year - 1


# (directory year, kind) -> (national rows, Georgia rows, reference codes),
# from the structure doc.
_COUNTS = {
    (2022, SU): (12_176, 238, 225), (2022, MH): (9_037, 163, 176),
    (2023, SU): (12_744, 263, 224), (2023, MH): (8_707, 166, 176),
    (2024, SU): (12_200, 240, 224), (2024, MH): (8_319, 138, 176),
    (2025, SU): (13_460, 278, 223), (2025, MH): (14_103, 232, 174),
}  # fmt: skip
FILES = {
    unquote(path.rsplit("/", 1)[1]): FileSpec(
        unquote(path.rsplit("/", 1)[1]),
        year,
        kind,
        f"{REPORTS_ROOT}/{path}",
        *_COUNTS[(year, kind)],
    )
    for year, kind, path in DIRECTORY_FILES
}
YEARS = sorted({s.year for s in FILES.values()})


@dataclass(frozen=True)
class Service:
    """One served service: its code, reference category and name (all files)."""

    value: str
    code: str
    category: str
    name: str
    kinds: tuple[str, ...]  # the directories whose reference sheets carry it


SERVICES = [
    Service(
        "opioid_treatment_program", "OTP", "OT",
        "Federally-certified Opioid Treatment Program", (SU,),
    ),
    Service("buprenorphine", "BU", "OM", "Buprenorphine used in Treatment", (SU,)),
    Service("naltrexone", "NU", "OM", "Naltrexone used in Treatment", (SU,)),
    Service("accepts_medicaid", "MD", "PAY", "Medicaid", (SU, MH)),
    Service("telehealth", "TELE", "TAP", "Telemedicine/telehealth therapy", (SU, MH)),
]  # fmt: skip
ALL = "all"
SERVICE_MAP = {s.code: s.value for s in SERVICES}
SERVICE_VALUES = [s.value for s in SERVICES]
OPIOID_SERVICES = [s.value for s in SERVICES if s.kinds == (SU,)]
DIRECTORY_VALUES = [ALL, DIRECTORY_MAP[SU], DIRECTORY_MAP[MH]]
# Every served (directory, service) cell: the MH directory records no opioid
# treatment codes, so mental_health has no row for those three services.
CELLS = [
    (d, s)
    for d in DIRECTORY_VALUES
    for s in [ALL, *SERVICE_VALUES]
    if not (d == DIRECTORY_MAP[MH] and s in OPIOID_SERVICES)
]

# Codes listings still carry under a meaning the file's reference sheet no
# longer gives them: (directory year, kind) -> code -> (the category of the
# group they sit in, meaning). Accepted only in a group of that category;
# any other code missing from the sheet stops the run.
_STALE_MI = (
    "PAY",
    "federal military insurance (MI on the 2024 reference sheets; the 2025 "
    "sheets name it TRICARE, and the 2025 SU sheet reuses MI for motivational "
    "interviewing); not a served service",
)
STALE_CODES = {(2025, MH): {"MI": _STALE_MI}, (2025, SU): {"MI": _STALE_MI}}

# The catalog's 2025-directory figures (docs/health-data-sources.md C6.4;
# structure doc): Georgia listings by directory and service, survey year 2024.
PINNED_COUNTS = {
    (2024, "substance_use", ALL): 278,
    (2024, "substance_use", "opioid_treatment_program"): 62,
    (2024, "substance_use", "buprenorphine"): 146,
    (2024, "substance_use", "naltrexone"): 122,
    (2024, "substance_use", "accepts_medicaid"): 168,
    (2024, "substance_use", "telehealth"): 215,
    (2024, "mental_health", ALL): 232,
    (2024, "mental_health", "accepts_medicaid"): 173,
    (2024, "mental_health", "telehealth"): 185,
}


@dataclass(frozen=True)
class CrosswalkPin:
    """Where a known non-ZCTA ZIP must still place through HRSA's crosswalk."""

    zcta: str
    county_fips: str
    county_name: str
    label: str  # the facility, for prose and the manifest


# ZIP -> its crosswalk ZCTA and county: the three hand pins (by each listing's
# own record: street, city and county seat) that the crosswalk replaced, kept
# as a check that it still places them there.
CROSSWALK_PLACEMENT_PINS = {
    "31799": CrosswalkPin(
        "31792", "13275", "Thomas", "Archbold Northside (Thomasville)"
    ),
    "30459": CrosswalkPin(
        "30458", "13031", "Bulloch", "Pineland BHDD Johns Place (Statesboro)"
    ),
    "30061": CrosswalkPin(
        "30060", "13067", "Cobb", "Extension Inc Womens Campus (a Marietta PO box)"
    ),
}
# SU and MH listings of one facility that the two match passes miss because
# the two directories spell its name or street differently (data review
# 2026-10-28): survey year -> [(SU, MH, evidence)], each listing given as its
# bronze (name1, name2, street1, ZIP). Pass 3 of match_directories pairs them;
# a pin that finds no unpaired listing, or several, stops the run.
ListingKey = tuple[str, str | None, str, str]
MANUAL_PAIRS: dict[int, list[tuple[ListingKey, ListingKey, str]]] = {
    2021: [
        (
            ("Floyd Behavioral Health", None, "306 Shorter Avenue", "30165"),
            ("Floyd Behavioral Health", None, "306 Shorter Avenue NW", "30165"),
            "same name and ZIP; the MH street adds the NW suffix",
        ),
        (
            ("View Point Health", "Newton Mental Health Center",
             "8201 Hazelbrand Road", "30014"),
            ("View Point Health", "Newton Center", "8201 Hazelbrand Road NE",
             "30014"),
            "same provider, Newton center and ZIP; the MH street adds NE",
        ),
        (
            ("ASFC Outreach Therapeutic Counseling", "Services LLC",
             "4146 Highway 278 NE", "30014"),
            ("ASFC Outreach Therapeutic", None, "4146 Highway 278 NE ", "30014"),
            "same street and ZIP; the MH name is the SU name cut short",
        ),
        (
            ("Bethany Christian Servs of Georgia Inc", None,
             "6645 Peachtree Dunwoody Road NE", "30328"),
            ("Bethany Christian Services of", "Georgia Inc",
             "6645 Peachtree Dunwoody Road NE", "30328"),
            "same street and ZIP; one name, abbreviated and split differently",
        ),
        (
            ("ABHS", "Elbert County Mental Health Center", "50 Chestnut Street",
             "30635"),
            ("Advantage Behavioral Health Systems",
             "Elbert County Mental Health Center", "50 Chestnut Street", "30635"),
            "same program name, street and ZIP; ABHS abbreviates Advantage "
            "Behavioral Health Systems",
        ),
        (
            ("Heritage Foundation", "Sycamore Centre",
             "14382 U.S. Highway 19 South", "31757"),
            ("Heritage Foundation Inc", None, "14382 U.S. Highway 19 South",
             "31757"),
            "same street, ZIP and business phone; the MH name adds Inc and "
            "gives no program name (Codex review 2026-10-30)",
        ),
        (
            ("Pineland BHDD", "Toombs Counseling Center", "204 Durden Street",
             "30474"),
            ("Pineland Area MH/DD/AD/CSB ", "Toombs Csl Ctr Outpatient Clinic",
             "204 Durden Street", "30474"),
            "same street, ZIP and business phone; one Toombs counseling "
            "clinic, the agency name expanded and the center name abbreviated "
            "(Codex review 2026-10-30)",
        ),
    ],
    2022: [
        (
            ("Saint Illa Center", None, "3455 Harris Road", "31503"),
            ("Unison Behavioral Health", "Saint Illa Center", "3455 Harris Road",
             "31503"),
            "same street and ZIP; the SU name is the MH program name",
        ),
        (
            ("View Point Health", "Newton Mental Health Center",
             "8201 Hazelbrand Road", "30014"),
            ("View Point Health", "Newton Center", "8201 Hazelbrand Road NE",
             "30014"),
            "same provider, Newton center and ZIP; the MH street adds NE",
        ),
        (
            ("Bethany Christian Servs of Georgia Inc", None,
             "6645 Peachtree Dunwoody Road NE", "30328"),
            ("Bethany Christian Services of", "Georgia Inc",
             "6645 Peachtree Dunwoody Road NE", "30328"),
            "same street and ZIP; one name, abbreviated and split differently",
        ),
    ],
}  # fmt: skip

# A ZCTA's largest county holding less than this share of its residents is
# counted on the manifest (structure doc: none of Georgia's facility ZIPs is
# under 50%).
LOW_LARGEST_SHARE = 0.75

# =============================================================================
# 2. Gold schema
# =============================================================================

KEY_METRIC = "num_facilities"
METRIC_COLUMNS = [KEY_METRIC]
CATEGORICAL_COLUMNS = ["directory", "service"]
STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "tract_geoid",
    *CATEGORICAL_COLUMNS,
    KEY_METRIC,
    "detail_level",
]
TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "tract_geoid": pl.Utf8,
    "directory": pl.Utf8,
    "service": pl.Utf8,
    KEY_METRIC: pl.Int64,
    "detail_level": pl.Utf8,
}
NATURAL_KEYS = ["year", "county_fips", "tract_geoid", *CATEGORICAL_COLUMNS]
CELL_KEYS = ["year", "detail_level", "county_fips", *CATEGORICAL_COLUMNS]
DEDUP_KEYS = {
    "county": ["year", "county_fips", *CATEGORICAL_COLUMNS],
    "state": ["year", *CATEGORICAL_COLUMNS],
}

# =============================================================================
# 3. Quality checks (§15b)
# =============================================================================

_SU_SQL, _MH_SQL = DIRECTORY_MAP[SU], DIRECTORY_MAP[MH]
_OPIOID_SQL = ", ".join(f"'{s}'" for s in OPIOID_SERVICES)
_CELLS_SQL = ", ".join(f"('{d}', '{s}')" for d, s in CELLS)

QUALITY_CHECKS = [
    {
        "name": "counties_sum_to_state_row",
        "description": (
            "For every year, directory and service, the 159 county rows sum "
            "exactly to the Georgia row: every listing is placed in one county."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, directory, service,"
            f" SUM(CASE WHEN county_fips IS NOT NULL THEN {KEY_METRIC} END) AS c,"
            f" MAX(CASE WHEN county_fips IS NULL THEN {KEY_METRIC} END) AS s"
            " FROM {object} GROUP BY year, directory, service)"
            " WHERE c IS DISTINCT FROM s"
        ),
        "mustBe": 0,
    },
    {
        "name": "complete_cube_every_place",
        "description": (
            f"Every year has exactly the {len(CELLS)} directory x service cells "
            "(mental_health has no opioid treatment program, buprenorphine or "
            "naltrexone row, since its directory does not record them), each "
            "with one Georgia row and one row for each of the 159 counties: a "
            "county with no listing has a 0 row, never a missing one."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT (SELECT COUNT(*) FROM (SELECT year, directory, service,"
            " COUNT(*) FILTER (WHERE county_fips IS NULL) AS n_state,"
            " COUNT(DISTINCT county_fips) AS n_counties,"
            " COUNT(*) FILTER (WHERE county_fips IS NOT NULL) AS n_county_rows"
            " FROM {object} GROUP BY year, directory, service)"
            f" WHERE n_state <> 1 OR n_counties <> {NUM_GEORGIA_COUNTIES}"
            f" OR n_county_rows <> {NUM_GEORGIA_COUNTIES})"
            " + (SELECT COUNT(*) FROM {object}"
            f" WHERE (directory, service) NOT IN ({_CELLS_SQL}))"
            " + (SELECT COUNT(*) FROM (SELECT year,"
            " COUNT(DISTINCT directory || '|' || service) AS n FROM {object}"
            f" GROUP BY year) WHERE n <> {len(CELLS)})"
        ),
        "mustBe": 0,
    },
    {
        "name": "services_within_all",
        "description": (
            "For every year, place and directory, each service's count is at "
            "most the service = 'all' count (every listing): a service is "
            "offered by some of the listed facilities."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} f JOIN {object} t"
            " ON f.year = t.year AND f.directory = t.directory"
            " AND f.county_fips IS NOT DISTINCT FROM t.county_fips"
            f" AND t.service = '{ALL}'"
            f" WHERE f.service <> '{ALL}' AND f.{KEY_METRIC} > t.{KEY_METRIC}"
        ),
        "mustBe": 0,
    },
    {
        "name": "directory_all_between_larger_directory_and_sum",
        "description": (
            "For every year, place and service, directory = 'all' (facilities "
            "in either directory, counted once) is at least each directory's "
            "count and at most their sum (the overlap is the facilities listed "
            "in both); for the three opioid services, which only the "
            "substance-use directory records, it equals the substance-use "
            "count."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, county_fips, service,"
            f" MAX(CASE WHEN directory = '{ALL}' THEN {KEY_METRIC} END) AS a,"
            f" MAX(CASE WHEN directory = '{_SU_SQL}' THEN {KEY_METRIC} END) AS su,"
            f" MAX(CASE WHEN directory = '{_MH_SQL}' THEN {KEY_METRIC} END) AS mh"
            " FROM {object} GROUP BY year, county_fips, service)"
            " WHERE a IS NULL OR su IS NULL"
            f" OR (service IN ({_OPIOID_SQL}) AND (mh IS NOT NULL OR a <> su))"
            f" OR (service NOT IN ({_OPIOID_SQL}) AND (mh IS NULL"
            " OR a < su OR a < mh OR a > su + mh))"
        ),
        "mustBe": 0,
    },
    {
        "name": "counts_never_null",
        "description": (
            "The directories suppress nothing, so num_facilities is never NULL "
            "(a county or cell with no listing is 0)."
        ),
        "dimension": "completeness",
        "query": f"SELECT COUNT(*) FROM {{object}} WHERE {KEY_METRIC} IS NULL",
        "mustBe": 0,
    },
    {
        "name": "tract_geoid_always_null",
        "description": (
            "Structural fact: facilities are counted by county, so every row is "
            "a county row or the Georgia row and tract_geoid is always NULL."
        ),
        "dimension": "consistency",
        "query": "SELECT COUNT(*) FROM {object} WHERE tract_geoid IS NOT NULL",
        "mustBe": 0,
    },
    {
        "name": "year_within_survey_years",
        "description": (
            f"year is an N-SUMHSS survey year of the directories in bronze "
            f"({YEARS[0]}-{YEARS[-1]}: the 2022-2025 directories)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object}"
            f" WHERE year < {YEARS[0]} OR year > {YEARS[-1]}"
        ),
        "mustBe": 0,
    },
]

# =============================================================================
# 4. Reading the workbooks
# =============================================================================


def discover_files() -> list[FileSpec]:
    """Every pinned workbook, in (year, kind) order; any other file stops."""
    present = {
        p.name for p in BRONZE_DIR.iterdir() if p.is_file() and p.name not in DOC_FILES
    }
    unexpected = sorted(present - set(FILES))
    missing = sorted(set(FILES) - present)
    if unexpected or missing:
        raise FileNotFoundError(
            f"{BRONZE_DIR}: unexpected files {unexpected}, missing {missing}"
        )
    return sorted(FILES.values(), key=lambda s: (s.year, s.kind))


def _declared_rows(path: Path, sheet: str) -> int:
    """Data rows the sheet's XML declares (its ``dimension``, minus the header)."""
    with zipfile.ZipFile(path) as z:
        workbook = z.read("xl/workbook.xml").decode()
        rels = z.read("xl/_rels/workbook.xml.rels").decode()
        rid = re.search(
            rf'<sheet [^>]*name="{re.escape(sheet)}"[^>]*r:id="([^"]+)"', workbook
        ).group(1)
        target = re.search(
            rf'<Relationship [^>]*(?:Id="{rid}"[^>]*Target="([^"]+)"'
            rf'|Target="([^"]+)"[^>]*Id="{rid}")',
            rels,
        )
        member = (target.group(1) or target.group(2)).lstrip("/")
        member = member if member.startswith("xl/") else f"xl/{member}"
        with z.open(member) as f:
            head = f.read(65_536).decode(errors="ignore")
    dim = re.search(r'<dimension ref="[A-Z]+\d+(?::[A-Z]+(\d+))?"', head)
    if dim is None or dim.group(1) is None:
        raise ValueError(f"{path.name}:{sheet}: no sheet dimension")
    return int(dim.group(1)) - 1


def _read_sheet(
    spec: FileSpec, sheet: str, columns: list[str], manifest: TransformManifest
) -> pl.DataFrame:
    """One sheet, every value a string, headers lower-cased and pinned."""
    path = BRONZE_DIR / spec.name
    df = pl.read_excel(path, sheet_name=sheet, engine="calamine", infer_schema_length=0)
    df.columns = [c.strip().lower() for c in df.columns]
    if df.columns != columns:
        raise ValueError(f"{spec.name}:{sheet}: header {df.columns} != {columns}")
    declared = _declared_rows(path, sheet)
    manifest.record_read_loss(spec.year, f"{spec.name}:{sheet}", declared, df.height)
    if declared != df.height:
        raise ValueError(
            f"{spec.name}:{sheet}: read {df.height:,} rows, sheet declares {declared:,}"
        )
    return df


@dataclass
class Workbook:
    """One file's Georgia listings (typed) and its reference sheet."""

    spec: FileSpec
    georgia: pl.DataFrame
    reference: pl.DataFrame


def read_workbook(spec: FileSpec, manifest: TransformManifest) -> Workbook:
    """Read one directory: the national listing and its code reference.

    Keeps the Georgia rows (``state == GA``); checks the national row count
    and Georgia count against the structure doc, every Georgia ZIP a Georgia
    ZIP and no other state's row with one.
    """
    df = _read_sheet(spec, FACILITY_SHEET, FACILITY_COLUMNS, manifest)
    ref = _read_sheet(spec, REFERENCE_SHEET, REFERENCE_COLUMNS, manifest)
    if df.height != spec.national_rows or ref.height != spec.reference_codes:
        raise ValueError(
            f"{spec.name}: {df.height:,} listings and {ref.height} codes, expected "
            f"{spec.national_rows:,} and {spec.reference_codes}"
        )
    if ref["service_code"].n_unique() != ref.height:
        raise ValueError(f"{spec.name}: a service code repeats on the reference sheet")
    manifest.record_file(
        BRONZE_DIR / spec.name,
        spec.year,
        f"directory_{spec.directory_year}_{spec.kind}",
        df.height,
        FACILITY_COLUMNS,
    )
    manifest.record_bronze(spec.year, df.height)

    df = df.with_columns(zc.normalize_zip(pl.col("zip")).alias("zip5"))
    is_ga = pl.col("state") == GEORGIA
    ga_zip = zc.is_georgia_zip(pl.col("zip5")) & (pl.col("zip5") != "36855")
    stray = df.filter(is_ga.fill_null(False) != ga_zip)
    if stray.height:
        raise ValueError(
            f"{spec.name}: {stray.height} rows where state and ZIP disagree on "
            f"Georgia: {stray.select('state', 'city', 'zip').rows()[:10]}"
        )
    georgia = df.filter(is_ga)
    if georgia.height != spec.georgia_rows:
        raise ValueError(
            f"{spec.name}: {georgia.height} Georgia listings, expected "
            f"{spec.georgia_rows}"
        )
    # National file: keep Georgia's listings; the rest are other states and
    # territories (recorded and logged with a sample).
    manifest.record_filtered(
        spec.year, df.height - georgia.height, "facility_not_in_georgia"
    )
    others = df.filter(~is_ga)["state"].unique().drop_nulls().sort()
    logger.info(
        f"{spec.name}: kept {georgia.height} Georgia listings of {df.height:,} "
        f"(dropped {df.height - georgia.height:,} in {others.len()} other "
        f"states/areas, e.g. {others.head(3).to_list()})"
    )
    needed = ["name1", "zip", "service_code_info"]
    nulls = {c: georgia[c].null_count() for c in needed if georgia[c].null_count()}
    if nulls or georgia["zip5"].null_count():
        raise ValueError(f"{spec.name}: NULLs in Georgia {nulls} or a malformed ZIP")
    return Workbook(spec, georgia, ref)


# =============================================================================
# 5. Service codes
# =============================================================================


def _groups(service_code_info: pl.Expr) -> pl.Expr:
    """``A B * C D`` -> [[A, B], [C, D]] (category groups of codes)."""
    return (
        service_code_info.str.strip_chars()
        .str.split(" * ")
        .list.eval(pl.element().str.strip_chars().str.split(" "))
    )


def _check_reference(spec: FileSpec, ref: pl.DataFrame) -> dict[str, str]:
    """Each served code on the sheet with its pinned category and name (an MH
    sheet must lack the SU-only codes); returns code -> category."""
    ref_rows = {r["service_code"]: r for r in ref.iter_rows(named=True)}
    for s in SERVICES:
        row = ref_rows.get(s.code)
        if spec.kind not in s.kinds:
            if row is not None:
                raise ValueError(f"{spec.name}: {s.code} is on an {spec.kind} sheet")
            continue
        if (
            row is None
            or row["category_code"] != s.category
            or (row["service_name"] or "").strip() != s.name
        ):
            raise ValueError(f"{spec.name}: pinned code {s.code} changed: {row}")
    return {c: r["category_code"] for c, r in ref_rows.items()}


def _code_rows(ga: pl.DataFrame, category: dict, stale: dict) -> pl.DataFrame:
    """One row per (listing, group, code) with the code's sheet category."""
    return (
        ga.select(
            pl.int_range(pl.len()).alias("_row"),
            _groups(pl.col("service_code_info")).alias("_groups"),
        )
        .explode("_groups")
        .with_columns(pl.int_range(pl.len()).over("_row").alias("_g"))
        .explode("_groups")
        .rename({"_groups": "code"})
        .filter(pl.col("code") != "")
        .with_columns(
            pl.col("code").replace_strict(category, default=None).alias("_cat"),
            pl.col("code").is_in(list(stale)).alias("_stale"),
        )
    )


def _check_groups(spec: FileSpec, groups: pl.DataFrame, stale: dict) -> dict:
    """Served and stale codes sit in groups of the right category.

    A group holding a served or stale code has one category among its other
    (non-stale) codes; a served code's group has the served code's category;
    a stale code's group has its pinned category (the stale meaning) or its
    sheet category (the current one). Returns each stale code's count of
    Georgia listings carrying it in its stale meaning.
    """
    stale_cat = {c: cat for c, (cat, _) in stale.items()}
    # The category of each group that holds a served or stale code, read from
    # its other (non-stale) codes: exactly one.
    watched = set(SERVICE_MAP) | set(stale)
    group_keys = ["_row", "_g"]
    group_cat = (
        groups.group_by(group_keys)
        .agg(
            pl.col("code").is_in(list(watched)).any().alias("_watched"),
            pl.col("_cat").filter(~pl.col("_stale")).unique().alias("_cats"),
        )
        .filter(pl.col("_watched"))
    )
    impure = group_cat.filter(pl.col("_cats").list.len() != 1)
    if impure.height:
        raise ValueError(
            f"{spec.name}: {impure.height} groups holding a served or stale code "
            f"have no single category: {impure['_cats'].to_list()[:3]}"
        )
    in_groups = groups.join(
        group_cat.select(*group_keys, pl.col("_cats").list.first().alias("_gcat")),
        on=group_keys,
    )
    served = {s.code: s.category for s in SERVICES}
    wrong = in_groups.filter(
        pl.col("code").is_in(list(served))
        & (pl.col("_gcat") != pl.col("code").replace_strict(served, default=None))
    )
    stale_rows = in_groups.filter(pl.col("_stale"))
    stale_bad = stale_rows.filter(
        (pl.col("_gcat") != pl.col("code").replace_strict(stale_cat, default=None))
        & (pl.col("_gcat") != pl.col("_cat")).fill_null(True)
    )
    if wrong.height or stale_bad.height:
        raise ValueError(
            f"{spec.name}: a served code outside its category group "
            f"({wrong.height}) or a stale code in a foreign group "
            f"({stale_bad.height})"
        )
    stale_seen = {
        c: stale_rows.filter((pl.col("code") == c) & (pl.col("_gcat") == stale_cat[c]))[
            "_row"
        ].n_unique()
        for c in stale
    }
    return stale_seen


def check_codes(wb: Workbook, manifest: TransformManifest) -> pl.DataFrame:
    """Parse each Georgia listing's codes; pin the services; unknown codes stop.

    Returns the Georgia listings with a ``codes`` list. Checks (decision 5):
    the served codes' reference rows (``_check_reference``); every code a
    listing carries is on the sheet or a ``STALE_CODES`` pin; each code
    appears once per listing; a group holding a served or stale code has one
    category among its other codes (the served code's own, for a served
    code), and a stale code sits only in a group of its pinned category or of
    its sheet category.
    """
    spec, ref = wb.spec, wb.reference
    category = _check_reference(spec, ref)
    stale = STALE_CODES.get((spec.directory_year, spec.kind), {})
    ga = wb.georgia
    groups = _code_rows(ga, category, stale)
    if groups["code"].str.contains(r"[^A-Za-z0-9/]").any():
        raise ValueError(f"{spec.name}: a code with an unexpected character")
    unknown = sorted(
        groups.filter(pl.col("_cat").is_null() & ~pl.col("_stale"))["code"].unique()
    )
    if unknown:
        raise ValueError(f"{spec.name}: codes on no reference sheet: {unknown}")
    if groups.select("_row", "code").is_duplicated().any():
        raise ValueError(f"{spec.name}: a listing carries a code twice")

    stale_seen = _check_groups(spec, groups, stale)

    codes = groups.group_by("_row").agg(pl.col("code")).sort("_row")
    if codes.height != ga.height:
        raise ValueError(f"{spec.name}: a Georgia listing has no service codes")
    mapped = groups.filter(pl.col("code").is_in(list(SERVICE_MAP)))
    manifest.record_categorical(
        column="service",
        map_dict={s.code: s.value for s in SERVICES if spec.kind in s.kinds},
        bronze_series=mapped["code"],
        gold_series=mapped["code"].replace_strict(SERVICE_MAP),
    )
    manifest.add_note(
        f"codes_{spec.directory_year}_{spec.kind}",
        {
            "reference_codes": ref.height,
            "distinct_codes_in_georgia_listings": groups["code"].n_unique(),
            "stale_codes_in_georgia_listings": stale_seen,
        },
    )
    return ga.with_columns(codes["code"].alias("codes"))


def listing_rows(wb: Workbook, manifest: TransformManifest) -> pl.DataFrame:
    """One typed row per Georgia listing: identity keys and service flags."""
    spec = wb.spec
    ga = check_codes(wb, manifest)
    directory = DIRECTORY_MAP[spec.kind]
    manifest.record_categorical(
        column="directory",
        map_dict={spec.kind: directory},
        bronze_series=pl.Series([spec.kind] * ga.height),
        gold_series=pl.Series([directory] * ga.height),
    )
    # Compact name and street: the keys that match the directories (never
    # carried toward gold).
    out = ga.select(
        pl.lit(spec.year, dtype=pl.Int32).alias("year"),
        pl.lit(spec.kind).alias("kind"),
        pl.format("{}-{}-{}", spec.year, pl.lit(spec.kind), pl.int_range(pl.len()))
        .alias("listing_id"),
        "zip5",
        *(_compact(c).alias(f"_{c}") for c in ["name1", "name2", "street1"]),
        _compact("street2").alias("_street2"),
        *(pl.col("codes").list.contains(s.code).alias(s.value) for s in SERVICES),
    )  # fmt: skip
    identity = ["_name1", "_name2", "_street1", "_street2", "zip5"]
    if out.select(identity).is_duplicated().any():
        raise ValueError(f"{spec.name}: two listings share name, street and ZIP")
    return out


def _compact(column: str) -> pl.Expr:
    """Lower-cased, letters and digits only ('' for NULL or ``- - -``)."""
    return (
        pl.col(column)
        .fill_null("")
        .str.to_lowercase()
        .str.replace_all(r"[^a-z0-9]", "")
    )


# =============================================================================
# 6. County placement
# =============================================================================


def _note_placement(
    manifest: TransformManifest,
    placed: pl.DataFrame,
    crosswalk: zc.ZipZctaCrosswalk,
    names: dict[str, str],
) -> dict:
    """The placement rule and counts on the manifest; facts for the prose."""
    by_zcta = placed.filter(pl.col("zcta_source") == zc.ZCTA_SOURCE_ZCTA)
    by_xwalk = placed.filter(pl.col("zcta_source") == zc.ZCTA_SOURCE_CROSSWALK)
    low = by_zcta.filter(pl.col("_county_share") < LOW_LARGEST_SHARE)
    xwalk_zips = {}
    for (zip5,), g in by_xwalk.sort("zip5").group_by("zip5", maintain_order=True):
        pin = CROSSWALK_PLACEMENT_PINS.get(zip5)
        xwalk_zips[zip5] = {
            "zcta": g["zcta"].unique().to_list(),
            "county_fips": g["county_fips"].unique().to_list(),
            "county": [names[c] for c in g["county_fips"].unique().sort()],
            "pinned": pin is not None,
            "facility": pin.label if pin else None,
            "editions": g["xwalk_edition"].unique().sort().to_list(),
            "listings": g.group_by("year", "kind").len().sort("year", "kind").rows(),
        }
    facts = {
        "listings": placed.height,
        "listings_by_zcta": by_zcta.height,
        "listings_by_crosswalk": by_xwalk.height,
        "crosswalk_zips": xwalk_zips,
        "unplaced_listings_by_year": {int(y): 0 for y in YEARS},
        "crosswalk_edition_by_year": {int(y): crosswalk.edition_for(y) for y in YEARS},
    }
    manifest.add_note(
        "county_placement",
        {
            "rule": (
                "one facility, one county: the Georgia county holding most of "
                "the 2020 residents of the listing ZIP's ZCTA "
                "(_zip_county.largest_county); a ZIP that is not a 2020 ZCTA "
                "takes the ZCTA HRSA's ZIP Code to ZCTA crosswalk assigns it "
                "(_zip_county.resolve_zcta: the survey year's own edition, else "
                "the nearest usable one); a listing in neither source stops the run"
            ),
            **facts,
            "min_share_of_zip_residents_in_its_county": round(
                by_zcta["_county_share"].min(), 4
            ),
            f"listings_where_county_holds_under_{LOW_LARGEST_SHARE:.0%}": low.height,
            "zips_where_county_holds_under_75pct": sorted(low["zip5"].unique()),
        },
    )
    return facts


def place_listings(
    listings: pl.DataFrame,
    zip_county: zc.ZipCounty,
    crosswalk: zc.ZipZctaCrosswalk,
    counties: pl.DataFrame,
    manifest: TransformManifest,
) -> tuple[pl.DataFrame, dict]:
    """Each listing's county: the largest county of its ZIP's ZCTA.

    The ZCTA is the ZIP itself, or for a ZIP that is not a 2020 ZCTA the one
    HRSA's crosswalk assigns it (decision 6). A listing whose ZIP neither
    source places stops the run; a ``CROSSWALK_PLACEMENT_PINS`` ZIP must
    place in its pinned ZCTA and county, and each pin must be used. Records
    the placement on the manifest, with the share of each ZIP's residents its
    county holds; returns the placed listings and the placement facts.
    """
    largest = zip_county.largest_county()
    share = largest.join(
        zip_county.shares.select("zcta", "county_fips", "share"),
        on=["zcta", "county_fips"],
        how="left",
    )
    names = dict(counties.select("county_fips", "county_name").iter_rows())
    for p in CROSSWALK_PLACEMENT_PINS.values():
        if names.get(p.county_fips) != p.county_name:
            raise ValueError(f"Pinned county {p.county_fips} is not {p.county_name}")

    resolved = zc.resolve_zcta(listings, "zip5", "year", zip_county, crosswalk)
    unplaced = resolved.filter(pl.col("zcta").is_null())
    if unplaced.height:
        raise ValueError(
            f"{unplaced.height} listings whose ZIP is neither a Georgia 2020 ZCTA "
            "nor placed by HRSA's crosswalk: "
            f"{unplaced.select('year', 'kind', 'zip5').rows()[:10]}"
        )
    placed = resolved.join(
        share.rename({"share": "_county_share"}), on="zcta", how="left"
    )
    if placed["county_fips"].null_count() or placed.height != listings.height:
        bad = placed.filter(pl.col("county_fips").is_null())["zcta"].unique()
        raise ValueError(f"ZCTAs with no Georgia county: {bad.to_list()}")
    by_xwalk = placed.filter(pl.col("zcta_source") == zc.ZCTA_SOURCE_CROSSWALK)
    wrong = [
        (z, zcta, c)
        for z, zcta, c in by_xwalk.select("zip5", "zcta", "county_fips").unique().rows()
        if z in CROSSWALK_PLACEMENT_PINS
        and (zcta, c)
        != (CROSSWALK_PLACEMENT_PINS[z].zcta, CROSSWALK_PLACEMENT_PINS[z].county_fips)
    ]
    unused = set(CROSSWALK_PLACEMENT_PINS) - set(by_xwalk["zip5"])
    if wrong or unused:
        raise ValueError(
            f"HRSA's crosswalk no longer places the pinned ZIPs as pinned: {wrong}; "
            f"pins with no listing: {sorted(unused)}"
        )
    facts = _note_placement(manifest, placed, crosswalk, names)
    return placed.select(*listings.columns, "county_fips"), facts


# =============================================================================
# 7. Matching the two directories (directory = all)
# =============================================================================


def _pair(su: pl.DataFrame, mh: pl.DataFrame, keys: list[str]) -> pl.DataFrame:
    """One-to-one pairs on ``keys`` (a key held by one listing on each side)."""
    one = pl.len().over(keys) == 1
    joined = su.filter(one).join(mh.filter(one), on=keys, suffix="_mh")
    if "_name2_mh" not in joined.columns:  # name2 is a key: equal on both sides
        joined = joined.with_columns(pl.col("_name2").alias("_name2_mh"))
    return joined.select("listing_id", "listing_id_mh", "_name2", "_name2_mh")


def _compact_text(value: str | None) -> str:
    """``_compact`` for one Python string."""
    return re.sub(r"[^a-z0-9]", "", (value or "").lower())


def _manual_pairs(year: int, su: pl.DataFrame, mh: pl.DataFrame) -> pl.DataFrame:
    """Pass 3: the year's ``MANUAL_PAIRS``, each matching exactly one unpaired
    listing on each side (else the run stops)."""
    keys = ["_name1", "_name2", "_street1", "zip5"]
    out = []
    for su_key, mh_key, _evidence in MANUAL_PAIRS.get(year, []):
        ids = []
        for side, key in ((su, su_key), (mh, mh_key)):
            name1, name2, street1, zip5 = key
            want = dict(zip(keys, [*map(_compact_text, (name1, name2, street1)), zip5]))
            hit = side.filter(
                pl.all_horizontal(pl.col(k) == v for k, v in want.items())
            )
            if hit.height != 1:
                raise ValueError(
                    f"{year}: MANUAL_PAIRS pin {key} matches {hit.height} unpaired "
                    "listings, not 1"
                )
            ids.append(hit["listing_id"].item())
        out.append({"listing_id": ids[0], "listing_id_mh": ids[1]})
    return pl.DataFrame(out, schema={"listing_id": pl.Utf8, "listing_id_mh": pl.Utf8})


def match_directories(
    placed: pl.DataFrame, manifest: TransformManifest
) -> tuple[pl.DataFrame, dict[int, dict]]:
    """Map each listing to a facility id; a pair shares the SU listing's id.

    Pass 1: same name, program name, street and ZIP. Pass 2 (the rest): same
    name, street (not withheld) and ZIP, one listing each side, one of them
    with no program name. Pass 3: the ``MANUAL_PAIRS`` pins. Records pairs
    and the pairs' disagreements on the shared services per year.
    """
    facility = []
    by_year = {}
    for year in YEARS:
        y = placed.filter(pl.col("year") == year)
        su, mh = y.filter(pl.col("kind") == SU), y.filter(pl.col("kind") == MH)
        p1 = _pair(su, mh, ["_name1", "_name2", "_street1", "zip5"])
        su2 = su.filter(~pl.col("listing_id").is_in(p1["listing_id"].implode()))
        mh2 = mh.filter(~pl.col("listing_id").is_in(p1["listing_id_mh"].implode()))
        p2 = _pair(
            su2.filter(pl.col("_street1") != ""),
            mh2.filter(pl.col("_street1") != ""),
            ["_name1", "_street1", "zip5"],
        ).filter((pl.col("_name2") == "") | (pl.col("_name2_mh") == ""))
        paired = pl.concat([p1, p2])
        p3 = _manual_pairs(
            year,
            su2.filter(~pl.col("listing_id").is_in(paired["listing_id"].implode())),
            mh2.filter(~pl.col("listing_id").is_in(paired["listing_id_mh"].implode())),
        )
        pairs = pl.concat([paired.select("listing_id", "listing_id_mh"), p3])
        if (
            pairs["listing_id"].n_unique() != pairs.height
            or pairs["listing_id_mh"].n_unique() != pairs.height
        ):
            raise ValueError(f"{year}: a listing is paired twice")
        both = pairs.join(
            y.select("listing_id", "county_fips", *SERVICE_VALUES), on="listing_id"
        ).join(
            y.select(
                pl.col("listing_id").alias("listing_id_mh"),
                pl.col("county_fips").alias("county_mh"),
                *(pl.col(s).alias(f"{s}_mh") for s in SERVICE_VALUES),
            ),
            on="listing_id_mh",
        )
        if (both["county_fips"] != both["county_mh"]).any():
            raise ValueError(f"{year}: a paired facility spans two counties")
        shared = [s.value for s in SERVICES if s.kinds == (SU, MH)]
        by_year[year] = {
            "substance_use_listings": su.height,
            "mental_health_listings": mh.height,
            "pairs_same_name_program_street_zip": p1.height,
            "pairs_same_name_street_zip_one_without_program_name": p2.height,
            "pairs_pinned_spelling_variants": p3.height,
            "facilities_in_both": pairs.height,
            "facilities_in_either": su.height + mh.height - pairs.height,
            "pairs_disagreeing_on": {
                s: both.filter(pl.col(s) != pl.col(f"{s}_mh")).height for s in shared
            },
        }
        to_su = dict(pairs.select("listing_id_mh", "listing_id").iter_rows())
        facility.append(
            y.with_columns(pl.col("listing_id").replace(to_su).alias("facility_id"))
        )
    manifest.add_note(
        "directory_match",
        {
            "rule": (
                "an SU and an MH listing are one facility when name1, name2, "
                "street1 and ZIP agree (lower-cased, letters and digits only), "
                "or, for the listings left, when name1, street1 (not withheld) "
                "and ZIP agree with one listing on each side and one of them "
                "has no name2, or, last, when a MANUAL_PAIRS pin names them (one "
                "facility whose two listings spell its name or street "
                "differently); a facility offers a service in directory 'all' "
                "when either listing shows it"
            ),
            "manual_pairs": {
                int(y): [
                    {
                        "substance_use": list(su),
                        "mental_health": list(mh),
                        "evidence": e,
                    }
                    for su, mh, e in pins
                ]
                for y, pins in MANUAL_PAIRS.items()
            },
            "by_year": {int(y): f for y, f in by_year.items()},
        },
    )
    return pl.concat(facility), by_year


# =============================================================================
# 8. The county x directory x service cube
# =============================================================================


def _expand(facilities: pl.DataFrame) -> pl.DataFrame:
    """One row per (listing or facility) x served cell it belongs to.

    Directory rows count listings; ``all`` counts facility ids once with each
    service flag OR'd across its listings. Service ``all`` counts every one.
    """
    by_directory = facilities.with_columns(
        pl.col("kind").replace_strict(DIRECTORY_MAP).alias("directory"),
        pl.col("listing_id").alias("unit"),
    )
    union = (
        facilities.group_by("year", "facility_id")
        .agg(pl.col("county_fips").first(), *(pl.col(s).any() for s in SERVICE_VALUES))
        .with_columns(
            pl.lit(ALL).alias("directory"), pl.col("facility_id").alias("unit")
        )
    )
    keep = ["year", "county_fips", "directory", "unit"]
    units = pl.concat(
        [
            by_directory.select(*keep, *SERVICE_VALUES),
            union.select(*keep, *SERVICE_VALUES),
        ]
    )
    parts = [units.select(*keep, pl.lit(ALL).alias("service"))]
    for s in SERVICE_VALUES:
        parts.append(units.filter(pl.col(s)).select(*keep, pl.lit(s).alias("service")))
    return pl.concat(parts)


def build_cube(facilities: pl.DataFrame, counties: list[str]) -> pl.DataFrame:
    """Every year x place x served cell, 0 where nothing is listed."""
    cells = _expand(facilities)
    bad = cells.join(
        pl.DataFrame(CELLS, schema=["directory", "service"], orient="row"),
        on=["directory", "service"],
        how="anti",
    )
    if bad.height:
        raise ValueError(f"Listings in unserved cells: {bad.head(5).to_dicts()}")
    levels = pl.concat(
        [
            cells.with_columns(pl.lit("county").alias("detail_level")),
            cells.with_columns(
                pl.lit("state").alias("detail_level"),
                pl.lit(None, dtype=pl.Utf8).alias("county_fips"),
            ),
        ]
    )
    totals = levels.group_by(CELL_KEYS).agg(
        pl.col("unit").n_unique().cast(pl.Int64).alias(KEY_METRIC),
        pl.len().alias("_rows"),
    )
    if (totals[KEY_METRIC] != totals["_rows"]).any():
        raise ValueError("A listing or facility counts twice in one cell")
    places = pl.DataFrame(
        {
            "detail_level": ["county"] * len(counties) + ["state"],
            "county_fips": [*counties, None],
        },
        schema={"detail_level": pl.Utf8, "county_fips": pl.Utf8},
    )
    scaffold = (
        pl.DataFrame({"year": YEARS}, schema={"year": pl.Int32})
        .join(places, how="cross")
        .join(
            pl.DataFrame(CELLS, schema=["directory", "service"], orient="row"),
            how="cross",
        )
    )
    cube = scaffold.join(
        totals.drop("_rows"), on=CELL_KEYS, how="left", nulls_equal=True
    )
    matched = cube.filter(pl.col(KEY_METRIC).is_not_null()).height
    if matched != totals.height:
        raise ValueError(f"Cube scaffold kept {matched} of {totals.height} cells")
    # An unmatched cell has no listing: a real 0 (the directories are complete
    # lists of what they list).
    return cube.with_columns(
        pl.col(KEY_METRIC).fill_null(0),
        pl.lit(None, dtype=pl.Utf8).alias("tract_geoid"),
    )


def build_gold(facilities: pl.DataFrame, counties: list[str]) -> pl.DataFrame:
    """Listings -> the cube with state rows, collision-guarded and nulled."""
    cube = build_cube(facilities, counties)
    combined = pl.concat(
        harmonize_columns(
            [cube.select(STANDARD_COLUMNS)], STANDARD_COLUMNS, TARGET_TYPES
        )
    )
    assert_no_natural_key_collisions(
        combined, natural_keys=NATURAL_KEYS, metric_cols=METRIC_COLUMNS
    )
    # Tie-break: a no-op by construction (each cell is one group-by of the
    # listings); were a key ever repeated, keep the larger count.
    combined = deduplicate_by_levels(combined, DEDUP_KEYS, sort_col=KEY_METRIC)
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=HEALTH_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    order = {d: i for i, d in enumerate(DIRECTORY_VALUES)}
    s_order = {s: i for i, s in enumerate([ALL, *SERVICE_VALUES])}
    return combined.sort(
        "year",
        "county_fips",
        pl.col("directory").replace_strict(order),
        pl.col("service").replace_strict(s_order),
        nulls_last=False,
    )


# =============================================================================
# 9. Reconciliation and run facts
# =============================================================================


def _state(gold: pl.DataFrame, year: int, directory: str, service: str) -> int:
    row = gold.filter(
        (pl.col("year") == year)
        & pl.col("county_fips").is_null()
        & (pl.col("directory") == directory)
        & (pl.col("service") == service)
    )
    return int(row[KEY_METRIC].item())


def reconcile(
    gold: pl.DataFrame, match: dict[int, dict], manifest: TransformManifest
) -> dict:
    """Gold equals the listings; the catalog's figures hold; facts for prose."""
    per_year = {}
    for year in YEARS:
        m = match[year]
        expected = {
            "substance_use": m["substance_use_listings"],
            "mental_health": m["mental_health_listings"],
            ALL: m["facilities_in_either"],
        }
        got = {d: _state(gold, year, d, ALL) for d in expected}
        if got != expected:
            raise ValueError(f"{year}: state rows {got} != listings {expected}")
        county_all = gold.filter(
            (pl.col("year") == year)
            & pl.col("county_fips").is_not_null()
            & (pl.col("directory") == ALL)
            & (pl.col("service") == ALL)
        )
        per_year[year] = {
            **m,
            "by_cell": {f"{d}|{s}": _state(gold, year, d, s) for d, s in CELLS},
            "counties_with_no_listing": county_all.filter(
                pl.col(KEY_METRIC) == 0
            ).height,
        }
    for (year, d, s), n in PINNED_COUNTS.items():
        if per_year[year]["by_cell"][f"{d}|{s}"] != n:
            raise ValueError(f"{year} {d} {s}: {per_year[year]['by_cell']} != pin {n}")
    national = {(spec.year, spec.kind): spec.national_rows for spec in FILES.values()}
    last, prev = YEARS[-1], YEARS[-2]
    facts = {
        "per_year": per_year,
        "last": last,
        "prev": prev,
        "mh_national": (national[(prev, MH)], national[(last, MH)]),
        "su_national": (national[(prev, SU)], national[(last, SU)]),
    }
    manifest.add_note(
        "per_year_reconciliation", {int(y): f for y, f in per_year.items()}
    )
    return facts


def note_gold_shape(manifest: TransformManifest) -> None:
    """Manifest notes on the cube and what stays in bronze."""
    manifest.add_note(
        "gold_rows",
        "Gold rows are a cube of counts, not facilities: per year, every place "
        "(159 counties + the Georgia row) x the 15 served directory x service "
        "cells (mental_health has no opioid_treatment_program, buprenorphine or "
        "naltrexone row: the MH directory does not record them). 'all' in both "
        "columns is added by the transform, so it is in the contract enums but "
        "not in the recorded categorical maps; the service map records only the "
        "five pinned codes (every other code is checked against its reference "
        "sheet and not used).",
    )
    manifest.add_note(
        "not_in_gold",
        {
            "name1, name2, street1, street2": (
                "used only to match the two directories; facility grain is deferred"
            ),
            "city": "never read (a ZIP is placed by its ZCTA or HRSA's crosswalk)",
            "phone, intake1, intake2, intake1a, intake2a": (
                "facilities' business numbers; never read"
            ),
            "service codes other than OTP, BU, NU, MD, TELE": (
                "renamed between years; checked against each year's reference "
                "sheet, not served"
            ),
        },
    )


# =============================================================================
# 10. Contract text
# =============================================================================


def _pct(a: int, b: int) -> str:
    return f"{(b - a) / a:.0%}"


def year_meaning_text() -> str:
    editions = "; ".join(f"{y} = the {y + 1} directories" for y in reversed(YEARS))
    return (
        "year is the N-SUMHSS survey year: each of SAMHSA's National "
        "Directories lists the facilities that answered SAMHSA's National "
        "Substance Use and Mental Health Services Survey of the year before, "
        f"with the information they gave in it ({editions}; the "
        f"{YEARS[-1] + 1} directories were published in March {YEARS[-1] + 2}). "
        "Counts describe the listed facilities as of that survey, not every "
        "facility open during the year."
    )


def _crosswalk_editions(facts: dict) -> str:
    eds = sorted(set(facts["placement"]["crosswalk_edition_by_year"].values()))
    return f"{eds[0]}-{eds[-1]}" if len(eds) > 1 else str(eds[0])


def _crosswalk_sentences(facts: dict) -> str:
    """How the non-ZCTA ZIPs are placed, what share that covers, and what
    stays unplaced (figures from the run)."""
    place = facts["placement"]
    n, total = place["listings_by_crosswalk"], place["listings"]
    by_year = place["crosswalk_edition_by_year"]
    early = [y for y, e in by_year.items() if e != y]
    pins = CROSSWALK_PLACEMENT_PINS
    parts = [
        f"{pins[z].label if z in pins else 'a listing'}, ZIP {z}, in "
        f"{' and '.join(c + ' County' for c in info['county'])}"
        for z, info in place["crosswalk_zips"].items()
    ]
    early_text = (
        f"; {', '.join(map(str, early))} "
        f"{'uses' if len(early) == 1 else 'use'} the {by_year[early[0]]} "
        "edition, the nearest on 2020 ZCTAs, since the 2021 edition is on 2010 "
        "ZCTAs"
        if early
        else ""
    )
    return (
        "A facility whose ZIP is not a ZCTA (a PO box or hospital ZIP; "
        f"{n} of {total:,} listings over the four years, {100 * n / total:.1f}%) "
        "is placed through HRSA's ZIP Code to ZCTA crosswalk, which assigns the "
        "ZIP the ZCTA around its ZIP point (the ZIP points are Esri's, via "
        "HRSA), from the edition of the survey year "
        f"({_crosswalk_editions(facts)}{early_text}): "
        + "; ".join(parts)
        + ". No listing stays unplaced. "
    )


def limitations_text(facts: dict) -> str:
    """Data Talk reads a 500-character cut: listings-not-census, the MH jump
    and the one-county ZIP placement lead (``check_limitations_cut``)."""
    last, prev = facts["last"], facts["prev"]
    py = facts["per_year"]
    mh_prev = py[prev]["mental_health_listings"]
    mh_last = py[last]["mental_health_listings"]
    mh_nat, su_nat = facts["mh_national"], facts["su_national"]
    m = py[last]
    return (
        "Directory listings, not a census of providers: counts are the "
        "facilities in SAMHSA's National Directories, which list only "
        "facilities that answered its annual N-SUMHSS survey and agreed to be "
        "listed, so a 0 means none listed. "
        f"The {last} mental-health count jumps (Georgia {mh_prev} to {mh_last}) "
        f"because SAMHSA's {last + 1} directory lists about {_pct(*mh_nat)} more "
        "facilities nationally: a listing change, not real growth. "
        "Each facility is counted in one county, chosen by its ZIP code. "
        # --- after Data Talk's cut ---
        f"The national mental-health directory grows from {mh_nat[0]:,} to "
        f"{mh_nat[1]:,} listings ({prev} to {last}) while the substance-use "
        f"directory grows {_pct(*su_nat)}, so compare mental_health counts "
        f"(and directory = 'all') across {prev} and {last} with care. "
        "Substance-use listings also need approval by the State Substance Use "
        "Agency. The placement: a facility's ZIP code is matched to the Census "
        "Bureau's 2020 ZIP Code Tabulation Area (ZCTA) and the facility is "
        "counted in the Georgia county holding most of that ZCTA's 2020 "
        "residents, never split, so a facility near a county line can be "
        f"counted in the neighboring county. {_crosswalk_sentences(facts)}"
        "Each listing is one facility as "
        "SAMHSA lists it: programs at one address with different program names "
        "count separately. directory = 'all' counts a facility listed in both "
        "directories once, matched by us on name, program name, street and ZIP "
        "(plus a few pinned pairs whose two listings spell the name or street "
        f"differently; {m['facilities_in_both']} in both in {last}); a "
        "facility listed under different names or street spellings that we "
        "have not pinned counts twice there, and "
        "it offers a service there when either of its listings shows it (the "
        "two listings of a facility disagree on Medicaid or telehealth for "
        f"{m['pairs_disagreeing_on']['accepts_medicaid']} and "
        f"{m['pairs_disagreeing_on']['telehealth']} of them in {last}). "
        "Services come from the codes each facility reported: "
        "opioid_treatment_program, buprenorphine and naltrexone are recorded "
        "only in the substance-use directory, so mental_health has no rows for "
        "them and their directory = 'all' rows equal the substance-use rows. "
        "accepts_medicaid means Medicaid is among the payments accepted; "
        "telehealth that the facility offers telemedicine or telehealth "
        "therapy. Facilities are a count of places, not of capacity or "
        "patients. Counts are a stock as of each survey, so never add them "
        "across years. Nothing is suppressed; tract_geoid is always NULL."
    )


def check_limitations_cut(limitations: str) -> None:
    """Data Talk sees limitations cut at the last full stop before 500
    characters (``src/etl/health/CLAUDE.md``): the three lead caveats must
    survive it."""
    from src.datatalk.answerer import _truncate_at_sentence

    cut = _truncate_at_sentence(limitations, 500)
    for needle in ("not a census", "listing change", "one county", "ZIP code"):
        if needle not in cut:
            raise ValueError(f"limitations: {needle!r} falls outside Data Talk's cut")


USAGE = (
    "Star-schema fact table at state and county grain, one survey year per "
    "year. Join the counties dimension on county_fips (NULL on the Georgia "
    "row, which is the sum of the 159 counties); tract_geoid is always NULL. "
    "directory and service each have an all total, but neither adds up: a "
    "facility in both directories is counted in each (directory = 'all' counts "
    "it once), and one facility offers several services. Pin directory and "
    "service to one value each and never sum across their values. Every "
    "county has every served cell, 0 where nothing is listed. Counts add "
    "across counties, never across years. Read directly with DuckDB over "
    "Parquet."
)


def _columns(facts: dict) -> list[dict]:
    """The column declaration (order = gold parquet order)."""
    last = facts["last"]
    py = facts["per_year"][last]["by_cell"]
    place = facts["placement"]
    service_desc = {
        "opioid_treatment_program": (
            "a federally certified opioid treatment program (OTP, code OTP: "
            "certified by SAMHSA; OTPs are the only facilities that may "
            "dispense methadone for opioid use disorder)"
        ),
        "buprenorphine": "buprenorphine used in treatment (code BU)",
        "naltrexone": "naltrexone used in treatment (code NU)",
        "accepts_medicaid": "accepts Medicaid as payment (code MD)",
        "telehealth": "offers telemedicine or telehealth therapy (code TELE)",
    }
    return [
        {
            "name": "year",
            "type": "int32",
            "nullable": False,
            "example": last,
            "description": (
                "N-SUMHSS survey year whose answers the directory lists: "
                f"{last} = SAMHSA's {last + 1} National Directories (published "
                f"March {last + 2}), back to {YEARS[0]} = the {YEARS[0] + 1} "
                "directories. See year_meaning."
            ),
        },
        {
            "name": "county_fips",
            "type": "string",
            "example": "13121",
            "description": (
                "5-digit FIPS code of the county the facility is placed in: the "
                "Georgia county holding most of the 2020 residents of its ZIP "
                "code's ZCTA (for a PO box or hospital ZIP, which is not a ZCTA, "
                "the ZCTA HRSA's ZIP Code to ZCTA crosswalk assigns it; ZIP "
                f"points: Esri, via HRSA: {place['listings_by_crosswalk']} of "
                f"{place['listings']:,} listings over the four years, "
                f"{100 * place['listings_by_crosswalk'] / place['listings']:.1f}%; "
                "every listing is placed). NULL on the Georgia (state) row. All 159 "
                "counties have rows, 0 where nothing is listed."
            ),
        },
        {
            "name": "tract_geoid",
            "type": "string",
            "description": (
                "Always NULL: facilities are counted by county. Kept for the "
                "health domain's standard key shape."
            ),
        },
        {
            "name": "directory",
            "type": "string",
            "nullable": False,
            "validValues": DIRECTORY_VALUES,
            "example": ALL,
            "short_description": (
                "Substance-use directory, mental-health directory, or either."
            ),
            "description": (
                "Which SAMHSA National Directory lists the facility. "
                "substance_use = the National Directory of Drug and Alcohol Use "
                "Treatment Facilities (facilities approved by their State "
                "Substance Use Agency); mental_health = the National Directory "
                "of Mental Health Treatment Facilities; all = listed in either, "
                "a facility in both counted once (matched by us on name, "
                "program name, street and ZIP, plus a few pinned spelling "
                "variants; "
                f"{facts['per_year'][last]['facilities_in_both']} in both in "
                f"{last}). Not additive: substance_use + mental_health exceeds "
                "all by the facilities in both."
            ),
        },
        {
            "name": "service",
            "type": "string",
            "nullable": False,
            "validValues": [ALL, *SERVICE_VALUES],
            "example": ALL,
            "short_description": (
                "Every listed facility, or those offering a key service."
            ),
            "description": (
                "all = every listed facility; otherwise the facilities whose "
                "listing shows the service: "
                + "; ".join(f"{s} = {service_desc[s]}" for s in SERVICE_VALUES)
                + ". The three opioid services are recorded only in the "
                "substance-use directory, so mental_health has no rows for them. "
                "Under directory = 'all', a facility listed in both directories "
                "offers a service when either listing shows it. "
                "Not additive: one facility offers several services."
            ),
        },
        {
            "name": KEY_METRIC,
            "type": "int64",
            "unit": "count",
            "key_metric": True,
            "label": "Treatment Facilities Listed",
            "example": 3,
            "null_meaning": (
                "Never NULL: the directories suppress nothing, so a county or "
                "cell with nothing listed is 0."
            ),
            "short_description": (
                "Behavioral health treatment facilities SAMHSA lists in the county."
            ),
            "description": (
                "Number of treatment facilities SAMHSA's National Directories "
                "list in the county (or Georgia) for the directory and service: "
                f"in {last}, Georgia {py['substance_use|all']} substance-use and "
                f"{py['mental_health|all']} mental-health listings, "
                f"{py['all|all']} facilities in either. A facility counts once "
                "whatever its size. The Georgia row is the sum of the counties."
            ),
        },
    ]


def emit_contract(facts: dict) -> None:
    """Emit the ODCS contract for the gold this run just wrote."""
    limitations = limitations_text(facts)
    check_limitations_cut(limitations)
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "How many behavioral health treatment facilities SAMHSA's National "
            "Directories list in each Georgia county and the state: facilities "
            "treating substance use, mental illness, or either, and those "
            "offering five key services (a federally certified opioid "
            "treatment program, buprenorphine, naltrexone, accepting Medicaid, "
            f"telehealth), survey years {YEARS[0]}-{YEARS[-1]}. Each facility "
            "is placed in one county by its ZIP code."
        ),
        title="Behavioral Health Treatment Facilities (SAMHSA)",
        summary=(
            "Substance use and mental health treatment facilities listed by "
            "SAMHSA in each Georgia county, by key service."
        ),
        columns=_columns(facts),
        source=(
            "Substance Abuse and Mental Health Services Administration "
            "(SAMHSA), Center for Behavioral Health Statistics and Quality: "
            f"{KIND_NAME[SU]} and {KIND_NAME[MH]}, Excel editions, directories "
            f"{YEARS[0] + 1}-{YEARS[-1] + 1} (N-SUMHSS {YEARS[0]}-{YEARS[-1]}). "
            "Public domain. ZIP-to-county placement: U.S. Census Bureau 2020 "
            "ZCTAs, ZCTA-to-county relationship file and 2020 Census "
            "populations; ZIPs that are not ZCTAs through HRSA's GeoCare "
            "Navigator ZIP Code to ZCTA Crosswalk, "
            f"{_crosswalk_editions(facts)} editions (ZIP points: Esri, U.S. ZIP "
            "Code Points, via HRSA)."
        ),
        source_url=DIRECTORIES_PAGE,
        update_frequency="annual",
        year_range=(YEARS[0], YEARS[-1]),
        limitations=limitations,
        usage=USAGE,
        quality_checks=QUALITY_CHECKS,
        year_meaning=year_meaning_text(),
        # The directories suppress nothing; a 0 is a real count of listings.
        suppressed_to_null=False,
        zero_is_real=True,
        non_additive=[
            {
                "column": "directory",
                "reason": (
                    "A facility listed in both the substance-use and the "
                    "mental-health directory is counted in each, so "
                    "substance_use + mental_health exceeds the facilities in "
                    "either; directory = 'all' counts each facility once."
                ),
            },
            {
                "column": "service",
                "reason": (
                    "One facility offers several services (buprenorphine, "
                    "Medicaid and telehealth, say) and is counted under each, "
                    "so services never add up to the facilities; service = "
                    "'all' counts each facility once."
                ),
            },
        ],
        search_aliases={
            "en": [
                "rehab centers",
                "drug rehab",
                "treatment for drugs",
                "addiction treatment",
                "methadone clinics",
                "suboxone providers",
                "opioid treatment programs",
                "mental health clinics",
                "medicaid accepted treatment",
                "SAMHSA directory",
            ],
            "es": [
                "centros de rehabilitación",
                "tratamiento de adicciones",
                "tratamiento para drogas",
                "clínicas de metadona",
                "buprenorfina",
                "tratamiento de opioides",
                "clínicas de salud mental",
                "acepta medicaid",
                "telemedicina",
                "directorio SAMHSA",
            ],
        },
    )


# =============================================================================
# 11. Pipeline
# =============================================================================


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)
    counties_dim = load_counties_dimension()
    if counties_dim.height != NUM_GEORGIA_COUNTIES:
        raise ValueError(f"Counties dimension has {counties_dim.height} rows, not 159")
    counties = sorted(counties_dim["county_fips"].to_list())

    listings = pl.concat(
        [
            listing_rows(read_workbook(spec, manifest), manifest)
            for spec in discover_files()
        ]
    )
    zip_county = zc.read_zip_county(manifest)
    crosswalk = zc.read_zip_zcta_crosswalk(manifest, zip_county)
    placed, placement = place_listings(
        listings, zip_county, crosswalk, counties_dim, manifest
    )
    facilities, match = match_directories(placed, manifest)

    combined = build_gold(facilities, counties)
    facts = reconcile(combined, match, manifest)
    facts["placement"] = placement
    note_gold_shape(manifest)
    # No §4b mask: counts are built from the listings.
    spike = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike.details}")
    validate_output(
        combined, required_non_null=["year", *CATEGORICAL_COLUMNS, KEY_METRIC]
    )

    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    export_to_parquet(
        combined,
        GOLD_DIR,
        STANDARD_COLUMNS,
        detail_level_files=HEALTH_DETAIL_LEVEL_FILES,
    )
    manifest.write(GOLD_DIR)

    emit_contract(facts)

    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete: {combined.height} rows")


if __name__ == "__main__":
    main()

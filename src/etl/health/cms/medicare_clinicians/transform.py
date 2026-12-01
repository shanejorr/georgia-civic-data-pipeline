"""Transform CMS's Doctors and Clinicians file into medicare_clinicians.

How many clinicians enrolled in Medicare list a practice address in each
Georgia county and in the state, in all and in four specialty groups (primary
care, OB-GYN, behavioral health, nurse practitioners and physician
assistants), on one snapshot date a year.

Bronze: ``data/bronze/health/cms/medicare_clinicians/`` (structure doc +
catalog entry C6 item 3 of ``docs/health-data-sources.md``): dated snapshots of
the national Doctors and Clinicians National Downloadable File
(``DAC_NationalDownloadableFile_YYYY-MM-DD.csv``, the pull date in UTC; phone
column removed at download), each with its Provider Data Catalog metastore
record (``..._metadata_YYYY-MM-DD.json``, read for CMS's ``modified`` and
``released`` dates) and its Census Geocoder batches
(``census_geocoder_YYYY-MM-DD_batchNN_request.csv`` / ``_response.csv``,
written by ``src/etl/health/cms/geocode_clinicians.py``, decision 2a). ZIP
placement reads ``census/reference/zcta`` and ``census/reference/blocks``
through ``src/etl/health/_zip_county.py`` (this topic's ``bronze:`` list). Any
other file in the directory stops the run.

Measure-family verdict (§2a; the structure doc's Measure-Family Assessment,
SINGLE TOPIC): one event, a Medicare-enrolled clinician listing a practice
address on the snapshot date. Bronze has no metric column; the topic counts
distinct clinicians.

Key metric (§4c): ``num_clinicians`` (``count``): distinct NPIs, a headcount,
like the sibling ZIP topics' ``num_patients`` and ``num_facilities``. No
``metric_component``, no ``pooled_rates``. No per-10,000-residents rate in this
build (a judgment item: the denominator would be our calculation, and the
count is by practice location, not residence).

Design decisions (Shane and the orchestrator, 2026-10-29; judgment items in
the run report):

1. **``year`` = the calendar year of the snapshot (pull) date; the latest
   snapshot of each year is used.** CMS replaces the file monthly and keeps no
   history, so a year's figures are the clinicians listed on one date, not a
   count over the year. ``year_meaning`` names each year's snapshot date and
   CMS's release dates (metastore ``modified`` / ``released``). Superseded
   snapshots are not read (the file is ~0.9 GB); they are listed on the
   manifest (``snapshot_selection``).
2. **Grain: ``year`` x ``county_fips`` x ``specialty_group``** (``tract_geoid``
   always NULL). A Georgia row (both FKs NULL) plus all 159 counties,
   zero-filled: 160 places x 5 groups = 800 rows a year. A 0 is real (no
   Medicare-enrolled clinician of the group lists a practice address placed in
   the county); CMS suppresses nothing.
3. **``specialty_group`` from each row's primary specialty (``pri_spec``):**
   ``all`` (every clinician), ``primary_care`` (family practice, internal
   medicine, general practice, pediatric medicine, geriatric medicine),
   ``ob_gyn`` (obstetrics/gynecology), ``behavioral_health`` (psychiatry,
   geriatric psychiatry, neuropsychiatry, addiction medicine, clinical
   psychologists, clinical social workers, mental health counselors, marriage
   and family therapists) and ``np_pa`` (nurse practitioners, physician
   assistants). All 89 Georgia ``pri_spec`` values are pinned
   (``GROUP_SPECIALTIES`` + ``ALL_ONLY_SPECIALTIES``): a value in no list stops
   the run. The groups are a selection, not a partition (other specialties
   count only in ``all``), and some clinicians list different primary
   specialties across enrollments (68 in the 2026-10-24 snapshot, one of them
   in two groups), so a clinician can count in two groups: ``specialty_group``
   is ``non_additive``. Secondary specialties are not used.
4. **Counting: distinct NPIs per place x group.** A clinician counts once in
   each county where they have at least one placed practice address in the
   group, so county rows do not add up to Georgia (``county_fips`` is
   ``non_additive``). Georgia's row counts the distinct NPIs with at least one
   Georgia row (step 5), not the county sum.
5. **Placement, per Georgia row, joined to its geocode on ``address_id``:**
   (a) a Geocoder ``Match`` in Georgia (state FIPS 13): the geocoded 2020
   county (exact or non-exact); (b) a ``Match`` outside Georgia (CMS rows with
   ``State`` GA but an Alabama, Tennessee or Florida ZIP): not a Georgia
   practice, excluded and counted, never sent to the ZIP rule; (c)
   ``No_Match``, ``Tie`` or no street (``address_id`` NULL): the ZIP rule,
   ``_zip_county.largest_county`` on the 5-digit ZIP (never HRSA's
   ZIP-to-ZCTA crosswalk); (d) still no county: a Georgia ZIP
   (``is_georgia_zip``) counts in Georgia's row but in no county ("Georgia,
   unplaced": mostly Atlanta billing lockbox ZIPs), any other ZIP is not
   Georgia and is excluded and counted. The run stops if a used snapshot has
   no geocoder responses, if the responses' addresses differ from the
   snapshot's, or if any row with a street has no geocode. Placement tallies
   (rows, clinicians, addresses per method) and how often the geocoded county
   differs from the ZIP rule are manifest notes.
6. **Bronze-report pins:** for a snapshot in ``PINNED_FACTS`` the run
   reproduces the structure doc's figures (national and Georgia rows, match
   tallies by address and row, the ZIP-rule comparison, the group
   specialties' rows and NPIs) or stops. A new snapshot without pins runs
   (logged), so a monthly refresh needs only the downloader, the geocoder,
   ``/bronze-data-structure`` and a re-run.

Georgia filter: ``State`` = ``GA`` (``geocode_clinicians.georgia_rows``, a lazy
scan with the filter pushed down); the rest of the nation is recorded per year
via ``record_filtered`` (``row_state_not_georgia``), and the rows step 5
excludes as ``row_geocoded_outside_georgia`` and ``row_zip_not_georgia``.

Reading: the national CSV is never read eagerly. The header is pinned exactly
(rename coverage, 30 columns); ``georgia_rows`` projects only ``NPI``,
``pri_spec``, ``ZIP Code`` and the address key. ``read_bronze_file`` is not
used (it reads a whole file); read loss is accounted directly: the raw data
lines (newlines minus the header) against a lazy row count of the file, and
each geocoder response's lines against its parsed rows; any loss stops the
run.

Dedup tie-break: a documented no-op. Every gold cell is one distinct count of
the placed rows, as the collision guard and grain-uniqueness check confirm;
``sort_col="num_clinicians"`` would keep the larger count if a key repeated.

§4b masks: none. Counts are built from the rows.

Personal data: bronze holds clinician names (the public Medicare directory)
and practice addresses; neither is read except the address key, which only
joins each row to its geocode. NPIs are read to count distinct clinicians.
Gold holds counts only: no name, NPI, address, coordinate, tract or block.

Quality checks authored (§15b): each county x group at most Georgia's same
group; each group at most ``all`` for the same place; a complete cube (one
Georgia row and 159 county rows per group, five groups, every year); counts
never NULL; ``tract_geoid`` always NULL; no year before the first snapshot.
Transform-side: Georgia's ``all`` (and each group) equals the statewide
distinct-NPI count of the placed rows, every county row equals its own
distinct count, and the bronze-report pins.

Usage:
    uv run python -m src.etl.health.cms.medicare_clinicians.transform
"""

from __future__ import annotations

import csv
import json
import logging
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import polars as pl

from src.etl.health import _zip_county as zc
from src.etl.health.cms import geocode_clinicians as gc
from src.etl.health.cms.download import (
    CLINICIANS_DIR,
    CLINICIANS_ID,
    CLINICIANS_STEM,
    GEOCODER_BENCHMARK,
    GEOCODER_PREFIX,
    GEOCODER_VINTAGE,
    PDC_ROOT,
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

TOPIC = "medicare_clinicians"
BRONZE_DIR = CLINICIANS_DIR
GOLD_DIR = Path("data/gold/health/medicare_clinicians")
DOC_FILES = frozenset({"_provenance.md", "bronze-data-structure.md"})
LANDING_PAGE = f"{PDC_ROOT}/dataset/{CLINICIANS_ID}"
NUM_GEORGIA_COUNTIES = 159
FIRST_SNAPSHOT_YEAR = 2026
GEORGIA_STATE_FIPS = "13"

METADATA_RE = re.compile(
    rf"^{CLINICIANS_STEM}_metadata_(\d{{4}}-\d{{2}}-\d{{2}})\.json$"
)
GEOCODER_RE = re.compile(
    rf"^{GEOCODER_PREFIX}_(\d{{4}}-\d{{2}}-\d{{2}})_batch\d{{2}}_(request|response)\.csv$"
)

# The served header minus the phone column (dropped at download), in order.
EXPECTED_COLUMNS = [
    "NPI", "Ind_PAC_ID", "Ind_enrl_ID", "Provider Last Name",
    "Provider First Name", "Provider Middle Name", "suff", "gndr", "Cred",
    "Med_sch", "Grd_yr", "pri_spec", "sec_spec_1", "sec_spec_2", "sec_spec_3",
    "sec_spec_4", "sec_spec_all", "Telehlth", "Facility Name", "org_pac_id",
    "num_org_mem", "adr_ln_1", "adr_ln_2", "ln_2_sprs", "City/Town", "State",
    "ZIP Code", "ind_assgn", "grp_assgn", "adrs_id",
]  # fmt: skip
NPI_SRC, SPEC_SRC, ZIP_SRC = "NPI", "pri_spec", "ZIP Code"

# --- specialty groups (decision 3) ------------------------------------------

ALL = "all"
GROUP_SPECIALTIES: dict[str, tuple[str, ...]] = {
    "primary_care": (
        "FAMILY PRACTICE", "INTERNAL MEDICINE", "GENERAL PRACTICE",
        "PEDIATRIC MEDICINE", "GERIATRIC MEDICINE",
    ),
    "ob_gyn": ("OBSTETRICS/GYNECOLOGY",),
    "behavioral_health": (
        "PSYCHIATRY", "GERIATRIC PSYCHIATRY", "NEUROPSYCHIATRY",
        "ADDICTION MEDICINE", "CLINICAL PSYCHOLOGIST", "CLINICAL SOCIAL WORKER",
        "MENTAL HEALTH COUNSELOR", "MARRIAGE AND FAMILY THERAPIST",
    ),
    "np_pa": ("NURSE PRACTITIONER", "PHYSICIAN ASSISTANT"),
}  # fmt: skip
# Every other primary specialty seen in Georgia: counted in 'all' only. A
# pri_spec in neither list stops the run (a new or renamed CMS specialty).
ALL_ONLY_SPECIALTIES = (
    "ADULT CONGENITAL HEART DISEASE (ACHD)",
    "ADVANCED HEART FAILURE AND TRANSPLANT CARDIOLOGY",
    "ALLERGY/IMMUNOLOGY", "ANESTHESIOLOGY", "ANESTHESIOLOGY ASSISTANT",
    "CARDIAC ELECTROPHYSIOLOGY", "CARDIAC SURGERY",
    "CARDIOVASCULAR DISEASE (CARDIOLOGY)",
    "CERTIFIED CLINICAL NURSE SPECIALIST (CNS)", "CERTIFIED NURSE MIDWIFE (CNM)",
    "CERTIFIED REGISTERED NURSE ANESTHETIST (CRNA)", "CHIROPRACTIC",
    "COLORECTAL SURGERY (PROCTOLOGY)", "CRITICAL CARE (INTENSIVISTS)", "DENTIST",
    "DERMATOLOGY", "DIAGNOSTIC RADIOLOGY", "EMERGENCY MEDICINE", "ENDOCRINOLOGY",
    "ENDODONTICS", "EPILEPTOLOGISTS", "GASTROENTEROLOGY", "GENERAL SURGERY",
    "GYNECOLOGICAL ONCOLOGY", "HAND SURGERY", "HEMATOLOGY", "HEMATOLOGY/ONCOLOGY",
    "HEMATOPOIETIC CELL TRANSPLANTATION AND CELLULAR THERAPY",
    "HOSPICE/PALLIATIVE CARE", "HOSPITALIST", "INFECTIOUS DISEASE",
    "INTERVENTIONAL CARDIOLOGY", "INTERVENTIONAL PAIN MANAGEMENT",
    "INTERVENTIONAL RADIOLOGY", "MAXILLOFACIAL SURGERY",
    "MEDICAL GENETICS AND GENOMICS", "MEDICAL ONCOLOGY",
    "MICROGRAPHIC DERMATOLOGIC SURGERY (MDS)", "NEPHROLOGY", "NEUROLOGY",
    "NEUROSURGERY", "NUCLEAR MEDICINE",
    "OCCUPATIONAL THERAPIST IN PRIVATE PRACTICE", "OPHTHALMOLOGY", "OPTOMETRY",
    "ORAL AND MAXILLOFACIAL PATHOLOGY", "ORAL SURGERY", "ORTHOPEDIC SURGERY",
    "OSTEOPATHIC MANIPULATIVE MEDICINE", "OTOLARYNGOLOGY", "PAIN MANAGEMENT",
    "PATHOLOGY", "PERIODONTICS", "PHYSICAL MEDICINE AND REHABILITATION",
    "PHYSICAL THERAPIST IN PRIVATE PRACTICE",
    "PLASTIC AND RECONSTRUCTIVE SURGERY", "PODIATRY", "PREVENTIVE MEDICINE",
    "PULMONARY DISEASE", "QUALIFIED AUDIOLOGIST",
    "QUALIFIED SPEECH LANGUAGE PATHOLOGIST", "RADIATION ONCOLOGY",
    "REGISTERED DIETITIAN OR NUTRITION PROFESSIONAL", "RHEUMATOLOGY",
    "SLEEP MEDICINE", "SPORTS MEDICINE", "SURGICAL ONCOLOGY", "THORACIC SURGERY",
    "UNDEFINED NON-PHYSICIAN TYPE (SPECIFY)", "UNDEFINED PHYSICIAN TYPE (SPECIFY)",
    "UNDERSEA AND HYPERBARIC MEDICINE", "UROLOGY", "VASCULAR SURGERY",
)  # fmt: skip
# pri_spec -> the group it adds besides 'all' ('all' = counted in 'all' only).
SPECIALTY_MAP: dict[str, str] = {
    **{s: g for g, specs in GROUP_SPECIALTIES.items() for s in specs},
    **dict.fromkeys(ALL_ONLY_SPECIALTIES, ALL),
}
GROUP_VALUES = [ALL, *GROUP_SPECIALTIES]
NUM_PINNED_SPECIALTIES = 89
if len(SPECIALTY_MAP) != NUM_PINNED_SPECIALTIES or len(SPECIALTY_MAP) != (
    sum(len(v) for v in GROUP_SPECIALTIES.values()) + len(ALL_ONLY_SPECIALTIES)
):
    raise ValueError("specialty pins overlap or are not the 89 Georgia values")

# --- placement methods (decision 5) -----------------------------------------

GEOCODED_EXACT = "geocoded_exact"
GEOCODED_NON_EXACT = "geocoded_non_exact"
ZIP_RULE_NO_MATCH = "zip_rule_after_no_match"
ZIP_RULE_TIE = "zip_rule_after_tie"
ZIP_RULE_NO_STREET = "zip_rule_no_street"
GEORGIA_UNPLACED = "georgia_unplaced"
MATCHED_OUTSIDE_GEORGIA = "matched_outside_georgia"
NOT_GEORGIA_ZIP = "not_georgia_zip"
PLACEMENT_METHODS = {
    GEOCODED_EXACT: "Census Geocoder exact match in Georgia: its 2020 county",
    GEOCODED_NON_EXACT: "Census Geocoder non-exact match in Georgia: its 2020 county",
    ZIP_RULE_NO_MATCH: "no Geocoder match: the ZIP rule (largest county of the ZCTA)",
    ZIP_RULE_TIE: "Geocoder tie: the ZIP rule (largest county of the ZCTA)",
    ZIP_RULE_NO_STREET: "no street, not geocoded: the ZIP rule",
    GEORGIA_UNPLACED: (
        "no match, tie or street and a Georgia ZIP that is not a 2020 ZCTA: "
        "counted in Georgia's row, in no county"
    ),
    MATCHED_OUTSIDE_GEORGIA: (
        "Geocoder match in another state (State GA, other-state ZIP): not a "
        "Georgia practice, excluded"
    ),
    NOT_GEORGIA_ZIP: "no county and a ZIP that is not Georgia's: excluded",
}
GEOCODED = (GEOCODED_EXACT, GEOCODED_NON_EXACT)
ZIP_RULE = (ZIP_RULE_NO_MATCH, ZIP_RULE_TIE, ZIP_RULE_NO_STREET)
GEORGIA_METHODS = (*GEOCODED, *ZIP_RULE, GEORGIA_UNPLACED)
EXCLUDED_REASON = {
    MATCHED_OUTSIDE_GEORGIA: "row_geocoded_outside_georgia",
    NOT_GEORGIA_ZIP: "row_zip_not_georgia",
}

# Figures of the structure doc, reproduced on every run of a pinned snapshot
# (decision 6). group_specialties: pri_spec -> (Georgia rows, distinct NPIs).
PINNED_FACTS: dict[str, dict] = {
    "2026-10-24": {
        "national_rows": 3_630_233,
        "georgia_rows": 100_548,
        "georgia_clinicians": 48_854,
        "pri_spec_values": 89,
        "addresses_sent": 9_435,
        "addresses_by_match": {
            "exact": 6_576, "non_exact": 1_781, "no_match": 1_000, "tie": 78,
        },
        "rows_by_match": {
            "exact": 62_196, "non_exact": 25_203, "no_match": 12_299, "tie": 478,
        },
        "rows_without_street": 372,
        "rows_matched_outside_georgia": 5,
        "rows_unmatched_no_zip_county": 1_400,
        "compared_addresses": [8_336, 334],
        "compared_rows": [87_329, 2_814],
        "group_specialties": {
            "NURSE PRACTITIONER": [17_344, 9_595],
            "PHYSICIAN ASSISTANT": [11_612, 4_160],
            "INTERNAL MEDICINE": [6_821, 3_470],
            "FAMILY PRACTICE": [6_003, 2_778],
            "OBSTETRICS/GYNECOLOGY": [2_072, 1_101],
            "MENTAL HEALTH COUNSELOR": [1_547, 1_201],
            "CLINICAL SOCIAL WORKER": [1_340, 1_042],
            "PSYCHIATRY": [1_178, 702],
            "CLINICAL PSYCHOLOGIST": [681, 466],
            "PEDIATRIC MEDICINE": [486, 309],
            "GENERAL PRACTICE": [170, 90],
            "MARRIAGE AND FAMILY THERAPIST": [158, 120],
            "GERIATRIC MEDICINE": [52, 32],
            "NEUROPSYCHIATRY": [17, 7],
            "ADDICTION MEDICINE": [17, 12],
            "GERIATRIC PSYCHIATRY": [5, 4],
        },
    },
}  # fmt: skip

# =============================================================================
# 2. Gold schema
# =============================================================================

KEY_METRIC = "num_clinicians"
METRIC_COLUMNS = [KEY_METRIC]
STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "tract_geoid",
    "specialty_group",
    KEY_METRIC,
    "detail_level",
]
TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "tract_geoid": pl.Utf8,
    "specialty_group": pl.Utf8,
    KEY_METRIC: pl.Int64,
    "detail_level": pl.Utf8,
}
NATURAL_KEYS = ["year", "county_fips", "tract_geoid", "specialty_group"]
CELL_KEYS = ["year", "detail_level", "county_fips", "specialty_group"]
DEDUP_KEYS = {
    "county": ["year", "county_fips", "specialty_group"],
    "state": ["year", "specialty_group"],
}

# =============================================================================
# 3. Quality checks (§15b)
# =============================================================================

_GROUPS_SQL = ", ".join(f"'{g}'" for g in GROUP_VALUES)
QUALITY_CHECKS = [
    {
        "name": "county_rows_within_georgia",
        "description": (
            "For every year and specialty group, no county's count exceeds "
            "Georgia's: Georgia's row counts every clinician with a Georgia "
            "practice address once, and a county counts only those with an "
            "address placed in it."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, specialty_group,"
            f" MAX(CASE WHEN county_fips IS NULL THEN {KEY_METRIC} END) AS ga,"
            f" MAX(CASE WHEN county_fips IS NOT NULL THEN {KEY_METRIC} END) AS top"
            " FROM {object} GROUP BY year, specialty_group)"
            " WHERE ga IS NULL OR top > ga"
        ),
        "mustBe": 0,
    },
    {
        "name": "groups_within_all",
        "description": (
            "For every year and place, each specialty group's count is at most "
            "the specialty_group = 'all' count: the groups are subsets of every "
            "clinician."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, county_fips,"
            f" MAX(CASE WHEN specialty_group = '{ALL}' THEN {KEY_METRIC} END) AS a,"
            f" MAX(CASE WHEN specialty_group <> '{ALL}' THEN {KEY_METRIC} END) AS g"
            " FROM {object} GROUP BY year, county_fips)"
            " WHERE a IS NULL OR g > a"
        ),
        "mustBe": 0,
    },
    {
        "name": "complete_cube_every_place",
        "description": (
            f"Every year has exactly the {len(GROUP_VALUES)} specialty groups, "
            "each with one Georgia row and one row for each of the 159 counties: "
            "a county with no clinician has a 0 row, never a missing one."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT (SELECT COUNT(*) FROM (SELECT year, specialty_group,"
            " COUNT(*) FILTER (WHERE county_fips IS NULL) AS n_state,"
            " COUNT(DISTINCT county_fips) AS n_counties,"
            " COUNT(*) FILTER (WHERE county_fips IS NOT NULL) AS n_county_rows"
            " FROM {object} GROUP BY year, specialty_group)"
            f" WHERE n_state <> 1 OR n_counties <> {NUM_GEORGIA_COUNTIES}"
            f" OR n_county_rows <> {NUM_GEORGIA_COUNTIES})"
            " + (SELECT COUNT(*) FROM {object}"
            f" WHERE specialty_group NOT IN ({_GROUPS_SQL}))"
            " + (SELECT COUNT(*) FROM (SELECT year,"
            " COUNT(DISTINCT specialty_group) AS n FROM {object}"
            f" GROUP BY year) WHERE n <> {len(GROUP_VALUES)})"
        ),
        "mustBe": 0,
    },
    {
        "name": "counts_never_null",
        "description": (
            "CMS suppresses nothing, so num_clinicians is never NULL (a county "
            "or group with no clinician is 0)."
        ),
        "dimension": "completeness",
        "query": f"SELECT COUNT(*) FROM {{object}} WHERE {KEY_METRIC} IS NULL",
        "mustBe": 0,
    },
    {
        "name": "tract_geoid_always_null",
        "description": (
            "Structural fact: clinicians are counted by county, so every row is "
            "a county row or the Georgia row and tract_geoid is always NULL."
        ),
        "dimension": "consistency",
        "query": "SELECT COUNT(*) FROM {object} WHERE tract_geoid IS NOT NULL",
        "mustBe": 0,
    },
    {
        "name": "year_not_before_first_snapshot",
        "description": (
            "CMS keeps no history of the file, so the series starts with the "
            f"first snapshot ({FIRST_SNAPSHOT_YEAR})."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE year < {FIRST_SNAPSHOT_YEAR}"
        ),
        "mustBe": 0,
    },
]

# =============================================================================
# 4. Bronze snapshots
# =============================================================================


@dataclass(frozen=True)
class Snapshot:
    """One dated pull of the National Downloadable File (UTC pull date)."""

    date: str  # YYYY-MM-DD, the file name's
    csv: Path
    metadata: Path

    @property
    def year(self) -> int:
        return int(self.date[:4])


def discover_snapshots() -> list[Snapshot]:
    """Every snapshot with its metastore record; unknown files stop the run."""
    csvs: dict[str, Path] = {}
    metas: dict[str, Path] = {}
    batches: set[str] = set()
    unexpected: list[str] = []
    for path in sorted(BRONZE_DIR.iterdir()):
        if not path.is_file() or path.name in DOC_FILES:
            continue
        if m := gc.SNAPSHOT_RE.match(path.name):
            csvs[m.group(1)] = path
        elif m := METADATA_RE.match(path.name):
            metas[m.group(1)] = path
        elif m := GEOCODER_RE.match(path.name):
            batches.add(m.group(1))
        else:
            unexpected.append(path.name)
    if unexpected:
        raise FileNotFoundError(f"{BRONZE_DIR}: unexpected bronze files {unexpected}")
    if not csvs:
        raise FileNotFoundError(f"{BRONZE_DIR}: no {CLINICIANS_STEM}_YYYY-MM-DD.csv")
    if set(metas) != set(csvs):
        raise FileNotFoundError(
            f"{BRONZE_DIR}: snapshots {sorted(csvs)} vs metastore records "
            f"{sorted(metas)}"
        )
    orphans = sorted(batches - set(csvs))
    if orphans:
        raise FileNotFoundError(
            f"{BRONZE_DIR}: geocoder batches for no snapshot {orphans}"
        )
    return [Snapshot(d, csvs[d], metas[d]) for d in sorted(csvs)]


def select_snapshots(
    snapshots: list[Snapshot], manifest: TransformManifest
) -> dict[int, Snapshot]:
    """The latest snapshot of each calendar year (decision 1); the rest are
    listed on the manifest and not read."""
    chosen: dict[int, Snapshot] = {}
    for snap in snapshots:  # sorted by date: later snapshots overwrite earlier
        chosen[snap.year] = snap
    used = {s.date for s in chosen.values()}
    superseded = {
        s.csv.name: chosen[s.year].csv.name for s in snapshots if s.date not in used
    }
    manifest.add_note(
        "snapshot_selection",
        {
            "rule": (
                "year = calendar year of the snapshot (pull) date; the latest "
                "snapshot of each year is used; superseded snapshots are not read"
            ),
            "used": {int(y): s.csv.name for y, s in sorted(chosen.items())},
            "snapshots_superseded": superseded,
        },
    )
    if superseded:
        logger.info(f"Superseded snapshots (not read): {sorted(superseded)}")
    if min(chosen) < FIRST_SNAPSHOT_YEAR:
        raise ValueError(f"A snapshot is dated before {FIRST_SNAPSHOT_YEAR}")
    return dict(sorted(chosen.items()))


def read_metadata(snap: Snapshot, manifest: TransformManifest) -> dict:
    """CMS's release dates from the snapshot's metastore record."""
    meta = json.loads(snap.metadata.read_text("utf-8"))
    if meta.get("identifier") != CLINICIANS_ID:
        raise ValueError(f"{snap.metadata.name}: identifier {meta.get('identifier')}")
    modified = date.fromisoformat(meta["modified"])
    released = date.fromisoformat(meta["released"])
    if modified > date.fromisoformat(snap.date):
        raise ValueError(f"{snap.metadata.name}: modified {modified} after the pull")
    manifest.record_file(snap.metadata, snap.year, "pdc_metastore", 1, sorted(meta))
    return {
        "snapshot": snap.date,
        "modified": modified.isoformat(),
        "released": released.isoformat(),
        "title": meta["title"],
    }


def check_header(snap: Snapshot) -> list[str]:
    """Rename coverage (§4.1): the served header (phone dropped), exactly."""
    with snap.csv.open(encoding="utf-8", newline="") as fh:
        header = next(csv.reader(fh))
    if header != EXPECTED_COLUMNS:
        raise ValueError(
            f"{snap.csv.name}: header differs from the pinned one (missing "
            f"{[c for c in EXPECTED_COLUMNS if c not in header]}, unexpected "
            f"{[c for c in header if c not in EXPECTED_COLUMNS]})"
        )
    return header


def count_national_rows(
    snap: Snapshot, manifest: TransformManifest
) -> tuple[int, pl.DataFrame]:
    """Read-loss accounting for the national CSV without reading it eagerly.

    Raw data lines are the file's newlines minus the header (a quoted
    multi-line field would show as a loss to investigate); parsed rows are a
    lazy count by ``State`` (returned, for the Georgia filter's log and
    cross-check). Any difference stops the run.
    """
    newlines, last = 0, b"\n"
    with snap.csv.open("rb") as fh:
        while chunk := fh.read(1 << 24):
            newlines += chunk.count(b"\n")
            last = chunk[-1:]
    raw = newlines - 1 + (last != b"\n")
    by_state = (
        pl.scan_csv(snap.csv, infer_schema=False)
        .group_by(gc.STATE_SRC)
        .agg(pl.len().alias("rows"))
        .collect()
        .sort("rows", descending=True)
    )
    parsed = int(by_state["rows"].sum())
    manifest.record_read_loss(snap.year, snap.csv.name, raw, parsed)
    if parsed != raw:
        raise ValueError(f"{snap.csv.name}: {raw:,} data lines, {parsed:,} rows parsed")
    manifest.record_file(snap.csv, snap.year, "ndf_snapshot", parsed, EXPECTED_COLUMNS)
    manifest.record_bronze(snap.year, parsed)
    return parsed, by_state


def read_georgia_rows(
    snap: Snapshot, national: int, by_state: pl.DataFrame, manifest: TransformManifest
) -> tuple[pl.DataFrame, pl.DataFrame]:
    """The snapshot's Georgia rows (``State`` GA) and their distinct addresses.

    Lazy scan through ``georgia_rows``: only the NPI, primary specialty, raw
    ZIP and the address key are read. Returns the rows (address key dropped
    once ``address_id`` is set) and the distinct addresses with a street.
    """
    rows = gc.georgia_rows(snap.date, columns=[NPI_SRC, SPEC_SRC, ZIP_SRC])
    addresses = gc.distinct_addresses(rows)  # stops on an address_id collision
    bad_npi = rows.filter(~pl.col(NPI_SRC).str.contains(r"^\d{10}$").fill_null(False))
    if bad_npi.height or rows[SPEC_SRC].null_count():
        raise ValueError(
            f"{snap.csv.name}: {bad_npi.height} Georgia rows without a 10-digit "
            f"NPI, {rows[SPEC_SRC].null_count()} without a primary specialty"
        )
    # National file: keep Georgia's rows; the rest are other states and
    # territories (counted and sampled from the by-State count; never loaded).
    is_ga = pl.col(gc.STATE_SRC).str.strip_chars().str.to_uppercase() == gc.GEORGIA
    ga_count = int(by_state.filter(is_ga)["rows"].sum())
    if ga_count != rows.height:
        raise ValueError(f"{snap.csv.name}: {rows.height:,} Georgia rows, {ga_count:,}")
    others = by_state.filter(~is_ga.fill_null(False))
    manifest.record_filtered(snap.year, national - rows.height, "row_state_not_georgia")
    malformed = rows.filter(pl.col("zip5").is_null())[ZIP_SRC].to_list()
    logger.info(
        f"{snap.csv.name}: dropped {national - rows.height:,} rows in "
        f"{others.height} other states/areas (largest: "
        f"{others.head(3).rows()}); kept {rows.height:,} Georgia rows of {national:,} "
        f"({rows[NPI_SRC].n_unique():,} clinicians, {addresses.height:,} "
        f"addresses with a street, {rows['address_id'].null_count()} rows "
        f"without one); malformed ZIPs (zip5 NULL): {malformed}"
    )
    keep = ["address_id", "zip5", NPI_SRC, SPEC_SRC]
    return rows.select(keep), addresses.select("address_id", "rows")


def _line_count(path: Path) -> int:
    return sum(1 for line in path.read_text("utf-8").splitlines() if line)


def read_geocodes_checked(
    snap: Snapshot, addresses: pl.DataFrame, manifest: TransformManifest
) -> pl.DataFrame:
    """The snapshot's Census Geocoder responses, one row per address.

    ``read_geocodes`` stops if a response is missing or does not hold exactly
    its request's IDs; here the responses must also cover exactly the
    snapshot's addresses, and each response's lines must all parse.
    """
    geo = gc.read_geocodes(snap.date)  # FileNotFoundError when not geocoded
    got, want = set(geo["address_id"]), set(addresses["address_id"])
    if got != want:
        raise ValueError(
            f"{snap.date}: geocodes for {len(got):,} addresses, snapshot has "
            f"{len(want):,} ({len(want - got)} not geocoded, {len(got - want)} "
            "stray): re-run geocode_clinicians"
        )
    for name, n in geo.group_by("batch_file").len().sort("batch_file").iter_rows():
        response = BRONZE_DIR / name
        request = response.with_name(name.replace("_response", "_request"))
        raw = _line_count(response)
        manifest.record_read_loss(snap.year, name, raw, n)
        if raw != n:
            raise ValueError(f"{name}: {raw} lines, {n} parsed")
        manifest.record_file(
            request,
            snap.year,
            "census_geocoder_request",
            _line_count(request),
            ["address_id", *gc.KEY],
        )
        manifest.record_file(
            response, snap.year, "census_geocoder_response", n, gc.RESPONSE_COLUMNS
        )
    return geo.select(
        "address_id",
        "match",
        "match_type",
        pl.col("state_fips").alias("geo_state_fips"),
        pl.col("county_fips").alias("geo_county"),
    )


# =============================================================================
# 5. County placement (decision 5) and specialty groups (decision 3)
# =============================================================================


def placement_method() -> pl.Expr:
    """The placement method of a row joined to its geocode and ZIP-rule county."""
    match = pl.col("match")
    in_ga = pl.col("geo_state_fips") == GEORGIA_STATE_FIPS
    zip_county = pl.col("zip_county").is_not_null()
    return (
        pl.when((match == gc.MATCH) & in_ga & (pl.col("match_type") == gc.EXACT))
        .then(pl.lit(GEOCODED_EXACT))
        .when((match == gc.MATCH) & in_ga)
        .then(pl.lit(GEOCODED_NON_EXACT))
        # A match in another state is never sent to the ZIP rule: the row's
        # address is not a Georgia practice whatever its ZIP says.
        .when(match == gc.MATCH)
        .then(pl.lit(MATCHED_OUTSIDE_GEORGIA))
        .when(zip_county & (match == gc.NO_MATCH))
        .then(pl.lit(ZIP_RULE_NO_MATCH))
        .when(zip_county & (match == gc.TIE))
        .then(pl.lit(ZIP_RULE_TIE))
        .when(zip_county & pl.col("address_id").is_null())
        .then(pl.lit(ZIP_RULE_NO_STREET))
        # No county either way: a Georgia ZIP (mostly Atlanta lockbox ZIPs)
        # stays in Georgia's row; any other ZIP is not a Georgia practice.
        .when(zc.is_georgia_zip(pl.col("zip5")))
        .then(pl.lit(GEORGIA_UNPLACED))
        .otherwise(pl.lit(NOT_GEORGIA_ZIP))
    )


def place_rows(
    rows: pl.DataFrame, geo: pl.DataFrame, largest: pl.DataFrame, counties: set[str]
) -> pl.DataFrame:
    """Each Georgia row's placement method, county (NULL if none) and whether
    it counts in Georgia's row. Stops on a row with a street but no geocode."""
    by_zip = largest.select(
        pl.col("zcta").alias("zip5"), pl.col("county_fips").alias("zip_county")
    )
    joined = rows.join(geo, on="address_id", how="left").join(
        by_zip, on="zip5", how="left"
    )
    ungeocoded = joined.filter(
        pl.col("address_id").is_not_null() & pl.col("match").is_null()
    )
    if joined.height != rows.height or ungeocoded.height:
        raise ValueError(
            f"Join kept {joined.height:,} of {rows.height:,} rows; "
            f"{ungeocoded.height} rows with a street have no geocode"
        )
    placed = joined.with_columns(placement_method().alias("method"))
    placed = placed.with_columns(
        pl.when(pl.col("method").is_in(GEOCODED))
        .then(pl.col("geo_county"))
        .when(pl.col("method").is_in(ZIP_RULE))
        .then(pl.col("zip_county"))
        .alias("county_fips"),
        pl.col("method").is_in(GEORGIA_METHODS).alias("in_georgia"),
    )
    stray = set(placed["county_fips"].drop_nulls()) - counties
    if stray:
        raise ValueError(f"Placed counties not in the counties dimension: {stray}")
    return placed


def map_specialty(
    placed: pl.DataFrame, year: int, manifest: TransformManifest
) -> pl.DataFrame:
    """Add ``group`` (the specialty group a row adds besides 'all'; NULL for an
    all-only specialty). An unpinned primary specialty stops the run."""
    unknown = sorted(set(placed[SPEC_SRC]) - set(SPECIALTY_MAP))
    if unknown:
        raise ValueError(f"{year}: primary specialties in no pinned list: {unknown}")
    absent = sorted(set(SPECIALTY_MAP) - set(placed[SPEC_SRC]))
    if absent:
        logger.info(f"{year}: pinned specialties with no Georgia row: {absent}")
    out = placed.with_columns(
        pl.col(SPEC_SRC).replace_strict(SPECIALTY_MAP).alias("_mapped")
    )
    manifest.record_categorical(
        column="specialty_group",
        map_dict=SPECIALTY_MAP,
        bronze_series=out[SPEC_SRC],
        gold_series=out["_mapped"],
    )
    # 'all' in the map means "counted in all only": no group column value.
    mapped = pl.col("_mapped")
    return out.with_columns(
        pl.when(mapped == ALL).then(None).otherwise(mapped).alias("group")
    ).drop("_mapped")


def _tally(df: pl.DataFrame) -> dict:
    return {
        "rows": df.height,
        "clinicians": df[NPI_SRC].n_unique(),
        "addresses": df["address_id"].drop_nulls().n_unique(),
    }


def placement_facts(
    placed: pl.DataFrame, year: int, manifest: TransformManifest
) -> dict:
    """Tallies by method, the ZIP-rule comparison; excluded rows recorded."""
    by_method = {
        m: _tally(placed.filter(pl.col("method") == m)) for m in PLACEMENT_METHODS
    }
    for method, reason in EXCLUDED_REASON.items():
        n = by_method[method]["rows"]
        if n:
            sample = placed.filter(pl.col("method") == method)["zip5"].unique().sort()
            logger.info(
                f"{year}: excluded {n} rows ({reason}), ZIPs {sample.to_list()}"
            )
        manifest.record_filtered(year, n, reason)
    # A note only: how often the geocoded county differs from the ZIP rule
    # where both exist (the ZIP rule alone would misplace these).
    compared = placed.filter(
        pl.col("method").is_in(GEOCODED) & pl.col("zip_county").is_not_null()
    )
    differ = compared.filter(pl.col("geo_county") != pl.col("zip_county"))
    ga = placed.filter(pl.col("in_georgia"))
    return {
        "by_method": by_method,
        "georgia_rows": ga.height,
        "geocoded_county_vs_zip_rule": {
            "addresses_compared": compared["address_id"].n_unique(),
            "addresses_differ": differ["address_id"].n_unique(),
            "rows_compared": compared.height,
            "rows_differ": differ.height,
        },
    }


def bronze_report_facts(
    national: int, placed: pl.DataFrame, geo: pl.DataFrame, facts: dict
) -> dict:
    """The structure doc's figures, recomputed (decision 6)."""
    matched = pl.col("match") == gc.MATCH

    def by_match(df: pl.DataFrame) -> dict:
        return {
            "exact": df.filter(matched & (pl.col("match_type") == gc.EXACT)).height,
            "non_exact": df.filter(
                matched & (pl.col("match_type") == gc.NON_EXACT)
            ).height,
            "no_match": df.filter(pl.col("match") == gc.NO_MATCH).height,
            "tie": df.filter(pl.col("match") == gc.TIE).height,
        }

    cmp = facts["geocoded_county_vs_zip_rule"]
    groups = (
        placed.filter(pl.col("group").is_not_null())
        .group_by(SPEC_SRC)
        .agg(pl.len(), pl.col(NPI_SRC).n_unique())
    )
    return {
        "national_rows": national,
        "georgia_rows": placed.height,
        "georgia_clinicians": placed[NPI_SRC].n_unique(),
        "pri_spec_values": placed[SPEC_SRC].n_unique(),
        "addresses_sent": geo.height,
        "addresses_by_match": by_match(geo),
        "rows_by_match": by_match(placed),
        "rows_without_street": placed["address_id"].null_count(),
        "rows_matched_outside_georgia": facts["by_method"][MATCHED_OUTSIDE_GEORGIA][
            "rows"
        ],
        "rows_unmatched_no_zip_county": placed.filter(
            pl.col("match").is_in([gc.NO_MATCH, gc.TIE])
            & pl.col("zip_county").is_null()
        ).height,
        "compared_addresses": [cmp["addresses_compared"], cmp["addresses_differ"]],
        "compared_rows": [cmp["rows_compared"], cmp["rows_differ"]],
        "group_specialties": {s: [n, c] for s, n, c in groups.iter_rows()},
    }


def check_pins(snap: Snapshot, recomputed: dict) -> None:
    """A pinned snapshot must reproduce its structure-doc figures."""
    pins = PINNED_FACTS.get(snap.date)
    if pins is None:
        logger.warning(f"{snap.date}: no pinned structure-doc figures; not checked")
        return
    off = {k: (recomputed[k], v) for k, v in pins.items() if recomputed[k] != v}
    if off:
        raise ValueError(f"{snap.date}: figures differ from the structure doc: {off}")
    logger.info(f"{snap.date}: all {len(pins)} structure-doc figures reproduced")


def read_snapshot(
    snap: Snapshot,
    largest: pl.DataFrame,
    counties: set[str],
    manifest: TransformManifest,
) -> tuple[pl.DataFrame, dict]:
    """One snapshot: Georgia rows placed and grouped, plus its facts."""
    info = read_metadata(snap, manifest)
    check_header(snap)
    national, by_state = count_national_rows(snap, manifest)
    rows, addresses = read_georgia_rows(snap, national, by_state, manifest)
    geo = read_geocodes_checked(snap, addresses, manifest)
    placed = place_rows(rows, geo, largest, counties)
    placed = map_specialty(placed, snap.year, manifest)
    facts = placement_facts(placed, snap.year, manifest)
    check_pins(snap, bronze_report_facts(national, placed, geo, facts))
    info.update(facts)
    specs = placed.group_by(NPI_SRC).agg(pl.col(SPEC_SRC).n_unique().alias("n"))
    info["clinicians_with_two_or_more_primary_specialties"] = specs.filter(
        pl.col("n") >= 2
    ).height
    out = placed.select(
        pl.lit(snap.year, dtype=pl.Int32).alias("year"),
        NPI_SRC,
        "county_fips",
        "group",
        "in_georgia",
    )
    return out, info


# =============================================================================
# 6. The cube
# =============================================================================


def _cells(placed: pl.DataFrame) -> pl.DataFrame:
    """Distinct clinicians per year x level x place x group.

    A county cell counts the NPIs with a row placed in it; Georgia's cell the
    NPIs with any Georgia row (placed or Georgia-unplaced). 'all' takes every
    row, a group the rows whose primary specialty is in it.
    """
    ga = placed.filter(pl.col("in_georgia"))
    every = ga.select(
        "year", "county_fips", NPI_SRC, pl.lit(ALL).alias("specialty_group")
    )
    grouped = ga.filter(pl.col("group").is_not_null()).select(
        "year", "county_fips", NPI_SRC, pl.col("group").alias("specialty_group")
    )
    units = pl.concat([every, grouped])
    levels = pl.concat(
        [
            units.filter(pl.col("county_fips").is_not_null()).with_columns(
                pl.lit("county").alias("detail_level")
            ),
            units.with_columns(
                pl.lit(None, dtype=pl.Utf8).alias("county_fips"),
                pl.lit("state").alias("detail_level"),
            ),
        ]
    )
    return levels.group_by(CELL_KEYS).agg(
        pl.col(NPI_SRC).n_unique().cast(pl.Int64).alias(KEY_METRIC)
    )


def build_cube(
    placed: pl.DataFrame, years: list[int], counties: list[str]
) -> pl.DataFrame:
    """Every year x place x group, 0 where no clinician is placed."""
    cells = _cells(placed)
    places = pl.DataFrame(
        {
            "detail_level": ["county"] * len(counties) + ["state"],
            "county_fips": [*counties, None],
        },
        schema={"detail_level": pl.Utf8, "county_fips": pl.Utf8},
    )
    scaffold = (
        pl.DataFrame({"year": years}, schema={"year": pl.Int32})
        .join(places, how="cross")
        .join(pl.DataFrame({"specialty_group": GROUP_VALUES}), how="cross")
    )
    cube = scaffold.join(cells, on=CELL_KEYS, how="left", nulls_equal=True)
    kept = cube.filter(pl.col(KEY_METRIC).is_not_null()).height
    if kept != cells.height:
        raise ValueError(f"Cube scaffold kept {kept} of {cells.height} cells")
    # A cell with no placed row is a real 0: the file lists every enrolled
    # clinician, and CMS suppresses nothing.
    return cube.with_columns(
        pl.col(KEY_METRIC).fill_null(0),
        pl.lit(None, dtype=pl.Utf8).alias("tract_geoid"),
    )


def build_gold(
    placed: pl.DataFrame, years: list[int], counties: list[str]
) -> pl.DataFrame:
    """Placed rows -> the cube, collision-guarded, deduplicated and nulled."""
    cube = build_cube(placed, years, counties)
    combined = pl.concat(
        harmonize_columns(
            [cube.select(STANDARD_COLUMNS)], STANDARD_COLUMNS, TARGET_TYPES
        )
    )
    assert_no_natural_key_collisions(
        combined, natural_keys=NATURAL_KEYS, metric_cols=METRIC_COLUMNS
    )
    # Tie-break: a no-op by construction (each cell is one distinct count of
    # the placed rows); were a key ever repeated, keep the larger count.
    combined = deduplicate_by_levels(combined, DEDUP_KEYS, sort_col=KEY_METRIC)
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=HEALTH_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    order = {g: i for i, g in enumerate(GROUP_VALUES)}
    return combined.sort(
        "year",
        "county_fips",
        pl.col("specialty_group").replace_strict(order),
        nulls_last=False,
    )


# =============================================================================
# 7. Reconciliation and run facts
# =============================================================================


def _clinician_facts(p: pl.DataFrame) -> dict:
    """Clinician-level facts of one year's placed rows (for checks and prose)."""
    ga = p.filter(pl.col("in_georgia"))
    in_county = ga.filter(pl.col("county_fips").is_not_null())
    per_npi = in_county.group_by(NPI_SRC).agg(
        pl.col("county_fips").n_unique().alias("n")
    )
    groups = (
        ga.filter(pl.col("group").is_not_null())
        .group_by(NPI_SRC)
        .agg(pl.col("group").n_unique().alias("n"))
    )
    return {
        "georgia_clinicians": ga[NPI_SRC].n_unique(),
        "clinicians_placed_in_a_county": in_county[NPI_SRC].n_unique(),
        "clinicians_only_in_georgia_row": ga[NPI_SRC].n_unique()
        - in_county[NPI_SRC].n_unique(),
        "clinicians_excluded_entirely": p[NPI_SRC].n_unique() - ga[NPI_SRC].n_unique(),
        "clinicians_in_two_or_more_counties": per_npi.filter(pl.col("n") >= 2).height,
        "max_counties_per_clinician": int(per_npi["n"].max() or 0),
        "clinicians_in_two_or_more_groups": groups.filter(pl.col("n") >= 2).height,
        "georgia_by_group": {
            ALL: ga[NPI_SRC].n_unique(),
            **{
                g: ga.filter(pl.col("group") == g)[NPI_SRC].n_unique()
                for g in GROUP_SPECIALTIES
            },
        },
        "by_county_all": in_county.group_by("county_fips").agg(
            pl.col(NPI_SRC).n_unique().cast(pl.Int64).alias("n")
        ),
    }


def reconcile(
    gold: pl.DataFrame,
    placed: pl.DataFrame,
    info: dict[int, dict],
    manifest: TransformManifest,
) -> dict[int, dict]:
    """Gold equals independent counts of the placed rows; facts for prose."""
    facts: dict[int, dict] = {}
    for year in sorted(info):
        cf = _clinician_facts(placed.filter(pl.col("year") == year))
        g = gold.filter(pl.col("year") == year)
        state_rows = g.filter(pl.col("county_fips").is_null())
        state = dict(state_rows.select("specialty_group", KEY_METRIC).iter_rows())
        if state != cf["georgia_by_group"]:
            raise ValueError(
                f"{year}: Georgia rows {state} != {cf['georgia_by_group']}"
            )
        county_all = g.filter(
            pl.col("county_fips").is_not_null() & (pl.col("specialty_group") == ALL)
        )
        check = county_all.join(cf.pop("by_county_all"), on="county_fips", how="left")
        off = check.filter(pl.col(KEY_METRIC) != pl.col("n").fill_null(0))
        if off.height:
            raise ValueError(f"{year}: county rows differ: {off.head(5).to_dicts()}")
        top = county_all.sort(KEY_METRIC, descending=True).head(5)
        facts[year] = {
            **info[year],
            **cf,
            "county_sum_all": int(county_all[KEY_METRIC].sum()),
            "counties_with_no_clinician": county_all.filter(
                pl.col(KEY_METRIC) == 0
            ).height,
            "largest_counties_all": dict(
                top.select("county_fips", KEY_METRIC).iter_rows()
            ),
        }
    manifest.add_note("per_year", {int(y): f for y, f in facts.items()})
    return facts


def note_rules(manifest: TransformManifest) -> None:
    """Manifest notes on the rules, the gold shape and what stays in bronze."""
    manifest.add_note(
        "specialty_group_rule",
        {
            "rule": (
                "each Georgia row's primary specialty (pri_spec) maps to the one "
                "group it adds besides 'all' (the categorical map); a specialty "
                "mapped to 'all' counts in 'all' only. Every row counts in 'all'. "
                "A clinician counts in a group in a place when any of their rows "
                "placed there has a primary specialty in the group (per_year: "
                "clinicians_with_two_or_more_primary_specialties). Secondary "
                "specialties are not used."
            ),
            "groups": {g: list(s) for g, s in GROUP_SPECIALTIES.items()},
            "all_only_specialties": len(ALL_ONLY_SPECIALTIES),
        },
    )
    manifest.add_note("placement_methods", PLACEMENT_METHODS)
    manifest.add_note(
        "gold_rows",
        "Gold rows are a cube of distinct-NPI counts, not clinicians: per year, "
        "every place (159 counties + the Georgia row) x 5 specialty groups, "
        "zero-filled. A clinician counts once per county with a placed address, "
        "so counties do not sum to Georgia; Georgia's row also counts the "
        "'georgia_unplaced' rows' clinicians.",
    )
    manifest.add_note(
        "not_in_gold",
        {
            "NPI": "counted distinct; never written",
            "names, credentials, school, graduation year, group, assignment flags": (
                "never read"
            ),
            "adr_ln_1, City/Town, ZIP Code": (
                "the address key joins each row to its geocode; the 5-digit ZIP "
                "drives the ZIP rule; never written"
            ),
            "geocoder coordinates, tract, block": (
                "not used: county only (a tract topic would need its own decision)"
            ),
        },
    )


# =============================================================================
# 8. Contract text (dated prose derived from the snapshots used)
# =============================================================================


def _pct(n: int, d: int) -> str:
    return f"{n / d:.1%}" if d else "0%"


def year_meaning_text(facts: dict[int, dict]) -> str:
    dates = "; ".join(
        f"{y}: pulled {f['snapshot']}, CMS release modified {f['modified']} "
        f"and released {f['released']}"
        for y, f in sorted(facts.items(), reverse=True)
    )
    return (
        "year is the calendar year of the snapshot: each year's figures are "
        "the clinicians enrolled in Medicare with a Georgia practice address "
        "in CMS's Doctors and Clinicians National Downloadable File as pulled "
        f"on one date ({dates}). CMS replaces the file monthly and keeps no "
        "history, so the latest snapshot of each year is used. A count on that "
        "date, not of everyone enrolled during the year."
    )


def limitations_text(facts: dict[int, dict]) -> str:
    """Data Talk reads a 500-character cut: Medicare-only, the snapshot date,
    practice or billing addresses and the county overlap lead
    (``check_limitations_cut``)."""
    last = max(facts)
    f = facts[last]
    bm = f["by_method"]
    rows = f["georgia_rows"]
    geocoded = sum(bm[m]["rows"] for m in GEOCODED)
    by_zip = sum(bm[m]["rows"] for m in ZIP_RULE)
    unplaced = bm[GEORGIA_UNPLACED]["rows"]
    excluded = sum(bm[m]["rows"] for m in EXCLUDED_REASON)
    return (
        "Medicare-enrolled clinicians only: those who do not enroll in "
        "Medicare, as in many pediatric and Medicaid-only practices, are "
        f"missing, so those practices are undercounted. {last} is one snapshot "
        f"of CMS's list, as pulled on {f['snapshot']}, not a count over the "
        "year. Addresses are the practice or billing addresses clinicians give "
        "CMS, not where or how much they work. A clinician counts once in every "
        "county where they list a practice address, so county rows do not add "
        "up to Georgia's row. "
        # --- after Data Talk's cut ---
        "Placement: a listing (one clinician's enrollment at one group practice "
        "address) is counted in the 2020 county the U.S. Census Bureau's "
        f"Geocoder matched its street address to ({_pct(geocoded, rows)} of "
        f"Georgia listings in {last}; {_pct(bm[GEOCODED_EXACT]['rows'], rows)} "
        "matched exactly). Where the Geocoder found no match or a tie, or the "
        f"listing has no street ({_pct(by_zip, rows)}), it is placed by its ZIP "
        "code in the Georgia county holding most of the ZIP's 2020 ZIP Code "
        f"Tabulation Area residents. {unplaced:,} listings ({_pct(unplaced, rows)}), "
        "mostly Atlanta billing lockbox ZIPs, fit neither and count in "
        f"Georgia's row but in no county: {f['clinicians_only_in_georgia_row']:,} "
        "clinicians are counted only there. Georgia's row counts each clinician "
        f"once ({f['georgia_clinicians']:,} in {last}, against "
        f"{f['county_sum_all']:,} summed over counties, since "
        f"{f['clinicians_in_two_or_more_counties']:,} clinicians list addresses "
        "in two or more counties), so Georgia minus the sum of counties means "
        f"nothing. {excluded} listings recorded as Georgia but matched to an "
        "address in another state, or with another state's ZIP code, are left "
        "out. The specialty groups are a selection by primary specialty: "
        "primary_care is family practice, internal medicine, general practice, "
        "pediatric medicine and geriatric medicine (hospitalists, preventive "
        "medicine and nurse practitioners are not in it); ob_gyn is "
        "obstetrics/gynecology (certified nurse midwives and gynecological "
        "oncologists are not); behavioral_health is psychiatry (with geriatric "
        "psychiatry, neuropsychiatry and addiction medicine), clinical "
        "psychologists, clinical social workers, mental health counselors and "
        "marriage and family therapists; np_pa is nurse practitioners and "
        "physician assistants in any field. Other specialties (physical "
        "therapists, nurse anesthetists, surgeons and so on) count only in all, "
        "and a "
        "clinician enrolled under primary specialties in two groups counts in "
        "both. The Georgia Board of Health Care Workforce's license counts are "
        "the fuller count of physicians; this is the better count of nurse "
        "practitioners, physician assistants and therapists. Counts are a "
        "stock on the snapshot date: never add them across years. CMS "
        "refreshes the file monthly and keeps no history, so the series starts "
        f"with the first snapshot ({facts[min(facts)]['snapshot']}) and each "
        "year uses its latest "
        "snapshot. Nothing is suppressed; tract_geoid is always NULL."
    )


def check_limitations_cut(limitations: str) -> None:
    """Data Talk sees limitations cut at the last full stop before 500
    characters (``src/etl/health/CLAUDE.md``): the lead caveats must survive."""
    from src.datatalk.answerer import _truncate_at_sentence

    cut = _truncate_at_sentence(limitations, 500)
    for needle in (
        "Medicare-enrolled clinicians only",
        "pediatric and Medicaid-only",
        "snapshot",
        "practice or billing addresses",
        "every county",
        "do not add up",
    ):
        if needle not in cut:
            raise ValueError(f"limitations: {needle!r} falls outside Data Talk's cut")


USAGE = (
    "Star-schema fact table at state and county grain, one snapshot per year. "
    "Join the counties dimension on county_fips (NULL on the Georgia row); "
    "tract_geoid is always NULL. Pin specialty_group to one value ('all' for "
    "every clinician) and never sum across its values: the groups are a "
    "selection of primary specialties and a clinician can be in two. Never sum "
    "across counties either: a clinician with practice addresses in several "
    "counties counts in each, and Georgia's row counts each clinician once, so "
    "use it for statewide figures. Every county has every group, 0 where no "
    "clinician's address is placed. No per-resident rate is published: "
    "clinicians are counted where they practice, in every county they practice "
    "in, not where patients live. Read directly with DuckDB over Parquet."
)

GROUP_DESCRIPTIONS = {
    ALL: "every Medicare-enrolled clinician, whatever the specialty",
    "primary_care": (
        "primary specialty family practice, internal medicine, general practice, "
        "pediatric medicine or geriatric medicine (physicians; hospitalists are "
        "not included)"
    ),
    "ob_gyn": "primary specialty obstetrics/gynecology",
    "behavioral_health": (
        "primary specialty psychiatry, geriatric psychiatry, neuropsychiatry, "
        "addiction medicine, clinical psychologist, clinical social worker, "
        "mental health counselor or marriage and family therapist"
    ),
    "np_pa": (
        "primary specialty nurse practitioner or physician assistant, in any "
        "field (they are not also counted in primary_care)"
    ),
}


def _columns(facts: dict[int, dict]) -> list[dict]:
    """The column declaration (order = gold parquet order)."""
    last = max(facts)
    f = facts[last]
    by_group = f["georgia_by_group"]
    return [
        {
            "name": "year",
            "type": "int32",
            "nullable": False,
            "example": last,
            "description": (
                "Calendar year of the snapshot of CMS's National Downloadable "
                f"File: {last} = pulled {f['snapshot']} (CMS release modified "
                f"{f['modified']}). Clinicians enrolled on that date, not over "
                "the year. See year_meaning."
            ),
        },
        {
            "name": "county_fips",
            "type": "string",
            "example": "13121",
            "description": (
                "5-digit FIPS code of a county where the clinician lists a "
                "practice address: the 2020 county the Census Geocoder matched "
                "the street address to, or, with no match, a tie or no street, "
                "the Georgia county holding most of the ZIP's 2020 ZCTA "
                "residents. NULL on the Georgia (state) row. All 159 counties "
                "have rows, 0 where no clinician's address is placed. A "
                "clinician counts in every county with an address: not additive."
            ),
        },
        {
            "name": "tract_geoid",
            "type": "string",
            "description": (
                "Always NULL: clinicians are counted by county. Kept for the "
                "health domain's standard key shape."
            ),
        },
        {
            "name": "specialty_group",
            "type": "string",
            "nullable": False,
            "validValues": GROUP_VALUES,
            "example": ALL,
            "short_description": (
                "All clinicians, or primary care, OB-GYN, behavioral health or NP/PA."
            ),
            "description": (
                "The clinician's primary specialty group in CMS's file: "
                + "; ".join(f"{g} = {GROUP_DESCRIPTIONS[g]}" for g in GROUP_VALUES)
                + ". Not additive: the four groups are a selection (other "
                "specialties count only in all), and a clinician enrolled under "
                "primary specialties in two groups counts in both "
                f"({f['clinicians_in_two_or_more_groups']:,} clinician(s) "
                f"statewide in {last})."
            ),
        },
        {
            "name": KEY_METRIC,
            "type": "int64",
            "unit": "count",
            "key_metric": True,
            "label": "Medicare-Enrolled Clinicians",
            "example": 120,
            "null_meaning": (
                "Never NULL: CMS suppresses nothing, so a county or group with "
                "no clinician is 0."
            ),
            "short_description": (
                "Clinicians enrolled in Medicare with a practice address in the county."
            ),
            "description": (
                "Number of distinct clinicians (National Provider Identifiers) "
                "enrolled in Medicare who list at least one practice address in "
                "the county (on the Georgia row, anywhere in Georgia) under a "
                "primary specialty in the group, on the snapshot date: in "
                f"{last}, Georgia {by_group[ALL]:,} in all, "
                f"{by_group['primary_care']:,} primary care, "
                f"{by_group['ob_gyn']:,} OB-GYN, "
                f"{by_group['behavioral_health']:,} behavioral health and "
                f"{by_group['np_pa']:,} nurse practitioners and physician "
                "assistants. A clinician counts once per county however many "
                "addresses, groups or enrollments they list there."
            ),
        },
    ]


def emit_contract(facts: dict[int, dict]) -> None:
    """Emit the ODCS contract for the gold this run just wrote."""
    last = max(facts)
    f = facts[last]
    limitations = limitations_text(facts)
    check_limitations_cut(limitations)
    multi = _pct(
        f["clinicians_in_two_or_more_counties"], f["clinicians_placed_in_a_county"]
    )
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "How many clinicians enrolled in Medicare list a practice address "
            "in each Georgia county and in the state, in all and in four "
            "specialty groups (primary care physicians, OB-GYNs, behavioral "
            "health clinicians, and nurse practitioners and physician "
            "assistants), from CMS's monthly Doctors and Clinicians file, one "
            "snapshot a year. Addresses are placed in counties by the U.S. "
            "Census Bureau's Geocoder, or by ZIP code where it finds no match."
        ),
        title="Medicare-Enrolled Clinicians (CMS)",
        summary=(
            "Clinicians enrolled in Medicare with a practice address in each "
            "Georgia county: all, primary care, OB-GYN, behavioral health, NP/PA."
        ),
        columns=_columns(facts),
        source=(
            "Centers for Medicare & Medicaid Services (CMS), Provider Data "
            f"Catalog: Doctors and Clinicians National Downloadable File "
            f"({CLINICIANS_ID}), snapshots "
            + ", ".join(facts[y]["snapshot"] for y in sorted(facts))
            + ". County placement: U.S. Census Bureau Geocoder (benchmark "
            f"{GEOCODER_BENCHMARK}, vintage {GEOCODER_VINTAGE}) and, where it "
            "finds no match, 2020 ZCTAs, the ZCTA-to-county relationship file "
            "and 2020 Census populations."
        ),
        source_url=LANDING_PAGE,
        update_frequency="monthly (CMS); the latest snapshot of each year is used",
        year_range=(min(facts), last),
        limitations=limitations,
        usage=USAGE,
        quality_checks=QUALITY_CHECKS,
        year_meaning=year_meaning_text(facts),
        # CMS suppresses nothing; a 0 is a real count of clinicians.
        suppressed_to_null=False,
        zero_is_real=True,
        non_additive=[
            {
                "column": "county_fips",
                "reason": (
                    "A clinician counts once in every county where they list a "
                    f"practice address ({multi} "
                    f"of the clinicians placed in a county in {last} list "
                    "addresses in two or more), so a sum across counties counts "
                    "them more than once and is not Georgia's count; the "
                    "Georgia row counts each clinician once."
                ),
            },
            {
                "column": "specialty_group",
                "reason": (
                    "The groups are a selection of primary specialties, not a "
                    "partition (other specialties count only in 'all'), and a "
                    "clinician enrolled under primary specialties in two groups "
                    "counts in both, so the groups never add up to 'all'."
                ),
            },
        ],
        search_aliases={
            "en": [
                "medicare doctors",
                "medicare providers",
                "number of doctors",
                "primary care doctors",
                "OB-GYN providers",
                "behavioral health providers",
                "nurse practitioners",
                "physician assistants",
                "doctor supply",
                "medical providers",
            ],
            "es": [
                "médicos de medicare",
                "proveedores de medicare",
                "número de médicos",
                "médicos de atención primaria",
                "ginecólogos obstetras",
                "proveedores de salud mental",
                "enfermeras practicantes",
                "asistentes médicos",
                "oferta de médicos",
                "personal médico",
            ],
        },
    )


# =============================================================================
# 9. Pipeline
# =============================================================================


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)
    counties_dim = load_counties_dimension()
    if counties_dim.height != NUM_GEORGIA_COUNTIES:
        raise ValueError(f"Counties dimension has {counties_dim.height} rows, not 159")
    counties = sorted(counties_dim["county_fips"].to_list())

    snapshots = select_snapshots(discover_snapshots(), manifest)
    largest = zc.read_zip_county(manifest).largest_county()
    frames, info = [], {}
    for year, snap in snapshots.items():
        frame, info[year] = read_snapshot(snap, largest, set(counties), manifest)
        frames.append(frame)
    placed = pl.concat(frames)

    combined = build_gold(placed, list(snapshots), counties)
    facts = reconcile(combined, placed, info, manifest)
    note_rules(manifest)
    # No §4b mask: counts are built from the rows.
    spike = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike.details}")
    validate_output(combined, required_non_null=["year", "specialty_group", KEY_METRIC])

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

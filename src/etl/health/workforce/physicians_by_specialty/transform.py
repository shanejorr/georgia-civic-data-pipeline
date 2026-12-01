"""Transform the Georgia physician workforce files into physicians_by_specialty.

How many actively licensed physicians practice in each Georgia county, all
specialties together and in the board's core specialties (family medicine,
internal medicine, pediatrics, OB/GYN, general surgery, emergency medicine,
psychiatry), with the county's population and the key metric, physicians per
100,000 residents. From the Georgia Board of Health Care Workforce (formerly
the Georgia Board for Physician Workforce), which counts physicians from
their license-renewal surveys: 2006, 2008, 2013, 2015 and 2017 from its
"Physicians by Specialty by County" PDF tables, and 2020, 2022 and 2024 (the
2019-2020, 2021-2022 and 2023-2024 renewal cycles) from the Physician
Workforce dashboard's data download.

Bronze: ``data/bronze/health/workforce/physicians_by_specialty/`` (structure
doc + catalog entry C2 of ``docs/health-data-sources.md``): five county-table
PDFs, the 2010 profile PDF (no county table; not read), and
``physician_data.zip`` (members ``physician_individual.csv`` and
``physician_summary.csv``). The expected file set is pinned to the
downloader's ``PHYSICIAN_FILES``; a missing or an extra file stops the run.

Measure-family verdict (§2a; the structure doc's Measure-Family Assessment,
SINGLE TOPIC): one event, a licensed physician practicing in the county. The
specialty counts are a subset split of the all-physicians count (criterion
3, served long by a ``specialty`` grain categorical with an ``all`` total),
and the rate is the count over the population (criterion 2).

Key metric (§4c): ``physicians_per_100k`` (``rate_per_population``) =
``num_physicians`` / ``num_population`` x 100,000, our calculation on every
row, with ``num_physicians`` (numerator) and ``num_population``
(denominator) as its ``metric_component`` counts. Both are published by the
board (the population is the board's own figure beside each count: the PDFs
print it, the zip's summary file carries it), so neither is a derived
denominator. A per-100,000 rate is also the scale Data Talk's Poisson fit
reports in.

Design decisions (judgment items; the run report lists them):

1. **Physician demographics and Medicare/Medicaid acceptance stay in
   bronze.** The zip crosses race x age group x gender x four acceptance
   flags on every row. A count of, say, female physicians divided by the
   whole county's population is not a rate for any group (the health
   domain's OASIS precedent ruled SES and payer "rates" on the whole-place
   denominator invalid), and a valid measure for those splits is a share
   of the county's physicians (female, accepting Medicaid, ...), a
   different key metric: by the §2a key-metric test a separate topic. The
   splits also fail the coverage test: race and the four flags are "Not
   Available" for the whole 2021-2022 cycle and absent from every PDF
   year. So this topic aggregates them away; a sibling topic (share of a
   county's physicians by sex, age group, race, Medicaid/Medicare
   acceptance; 2020 and 2024, sex and age also 2022) can read the same zip.
2. **Specialty vocabulary: the board's core specialties plus ``all``.** The
   PDFs carry only the core specialties; the zip carries 180 labels whose
   spellings drift between cycles (CARDIOTHORACIC / CARDIO THORACIC
   SURGERY, ORTHOPEDICS / ORTHOPEDIC SURGERY, ...), so a wider vocabulary
   would show label changes as trends. Each core value maps to exactly the
   zip label(s) that reproduce the board's own 2020 rate-and-rank report
   (24,914 physicians; family medicine 3,176, internal medicine 4,059,
   pediatrics 2,048, OB/GYN 1,363, general surgery 788 = the label
   SURGERY, emergency medicine 1,453, psychiatry 1,075; asserted here):
   subspecialty labels (PEDIATRIC CARDIOLOGY, CHILD AND ADOLESCENT
   PSYCHIATRY, GYNECOLOGIC ONCOLOGY, ...) are not in the core values, and
   ``limitations`` says so. FAMILY PRACTICE (2 physicians, 2021-2022 only;
   absent from 2019-2020, so the 2020 report cannot settle it) is mapped
   to ``family_medicine``: it is the specialty's former name, the one the
   2006 and 2008 tables print over the same column. GENERAL PRACTICE (3
   physicians, 2021-2022) is not family medicine and counts only in
   ``all``. Every other label is pinned (``ZIP_OTHER_LABELS``) and counts
   only in ``all``, so a new label in a refreshed zip stops the run.
   Specialty coverage follows the editions and is never filled with 0:
   emergency medicine from 2013, psychiatry from 2017, ``all`` in every
   year but 2013 and 2015.
3. **Zip years are a complete count, so a missing county x core specialty
   is a true 0.** The zip's period totals equal the board's published
   all-physicians totals, its 2019-2020 core sums equal the board's 2020
   report, every county appears in every cycle, and the 9-10 counties with
   no physician carry an explicit "Not Applicable" zero row. So every
   county gets every core specialty in zip years, absent cells filled with
   0 (counted on the manifest). The PDFs print every county x specialty.
4. **``year``**: the PDF year as printed (title = file name); for the zip,
   the end year of the license-renewal cycle (2020, 2022, 2024), the
   board's own label for a cycle (its "2020" report reproduces the
   2019-2020 totals). ``year_meaning`` says so. No PDF year overlaps a zip
   cycle (2006-2017 vs 2020-2024), so the two sources never compete for a
   row.
5. **Rates are recomputed** from the published count and population on
   every row: the board prints no rate for the 2006/2008 all-specialty
   count or for any zip specialty, and one formula keeps the key metric
   equal to numerator / denominator everywhere. Every printed PDF rate is
   checked against the recomputed one (to the printed 0.1) and every zip
   summary rate likewise (exact for 2022/2024, to 0.1 for 2020); the two
   publisher inconsistencies the structure doc found are pinned and
   recorded on the manifest (``printed_rate_mismatches``): Barrow 2006
   family practice (14 physicians, population 59,437, printed 21.9,
   computed 23.6; the printed GEORGIA total of 2,391 includes the 14) and
   Union 2013 pediatrics (1 physician, printed 0.0 and given the zero
   rank). Any other mismatch stops the run (it would be a parse error).
6. **State rows** are the sum of the 159 county rows for every year and
   specialty, asserted equal to every printed state total (GEORGIA 2006 and
   2008, Totals 2015 and 2017; 2013 prints none) except the 2006 pediatrics
   cell printed ``####`` (an Excel overflow, pinned; county sum 1,548).
   There is no suppression to undo: the board prints every small count.
7. **Not in gold:** ranks (a derived ordering with inconsistent tie
   rules), printed rates (replaced by the recomputed rate, after the check),
   the zip's ``total_hours_worked`` (hours, a different statistic, only for
   all physicians in 2020 and 2024, with unstated handling of physicians who
   report none), ``census_population`` (the 2020 Census count, constant),
   ``pcsa`` and ``msa`` (county attributes, not facts), and the 2010
   profile (state, MSA and PCSA figures only).

PDF extraction: ``pdftotext -layout`` lines (the immigration domain's shared
``pdf_layout_lines``), one line per county. A row is a line starting with
one of the 159 county names (the counties dimension, case-insensitive:
2013-2017 print "Dekalb", "Mcduffie", "Mcintosh") or the edition's total
label, then numbers. Values are read in printed order (population, then
count / rate / rank per specialty, then the all-specialty count or
count / rate / rank) with a strict token pattern per field; a token left
over or missing stops the run. Three count cells are printed blank (Murray
2013 pediatrics; Jenkins and Jones 2015 internal medicine): a rate where a
count is expected; each sits beside a printed 0.0 rate and the zero rank,
and the 2015 Totals row equals the county sum only with them at 0, so they
are read as 0 (pinned; any other blank stops the run; noted on the
manifest). Each edition's title must name its year and its header must
carry every specialty label; each edition must yield 159 distinct counties
once each, and a line with ten or more numbers that is not a county or
total row stops the run. Read-loss accounting: a PDF has no row count, so
raw = candidate table lines found, parsed = rows parsed (equal, or the run
stops), as in ``immigration/gdc/deportation_detainers``.

Zip reading: ``read_bronze_file(path, zip_member=..., infer_schema_length=0,
return_loss=True)`` (all-Utf8), one call per member, read loss recorded
against ``physician_data.zip [member]`` (any loss stops the run). Columns are
pinned both ways (``detect_era_by_columns`` + an exact-header check). Casts
are strict: the files carry no suppression (missing information is spelled
"Unknown" / "Not Available"), so a non-numeric count is a source change. The
17 duplicate-key row pairs (34 rows, identical on all 11 categorical columns,
different counts) are summed by the county x specialty aggregation, which is
right: the period totals including them equal the board's published totals
and the 2019-2020 core sums including them reproduce its 2020 report. They
are counted on the manifest (``zip_duplicate_key_rows``).

County names -> FIPS: ``add_county_fips`` against the global counties
dimension (both spellings, title case and capitals); the name -> FIPS map is
recorded as the ``county_fips`` categorical, and an unresolved name stops the
run.

Dedup tie-break: a documented no-op. Every county x specialty x year is
built once (PDF years and zip cycles never overlap; zip rows are aggregated
to the key), as the collision guard and the grain-uniqueness check confirm;
``sort_col="num_physicians"`` would keep the larger count if a key ever
repeated.

§4b masks: none. Every count is a non-negative integer, every population is
positive, and the two printed-rate inconsistencies concern a rate gold does
not serve (the recomputed rate replaces it).

Quality checks authored (§15b): the key metric as numerator x 100,000 /
denominator, one population per county-year across its specialty rows,
county rows summing to the state row (physicians and population), the
specialties within the all-physicians count, 159 county rows and one state
row per year and specialty, the specialty set per edition, metrics never
NULL, population positive, year >= 2000, and tract_geoid always NULL.

Usage:
    uv run python -m src.etl.health.workforce.physicians_by_specialty.transform
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from pathlib import Path

import polars as pl

from src.etl.health.workforce.download import (
    LANDING_PAGE,
    PDF_PAGE,
    PHYSICIAN_FILES,
)
from src.etl.immigration._readers import pdf_layout_lines, require_pdftotext
from src.utils.crosswalks import (
    add_county_fips,
    load_counties_dimension,
    normalize_county_name_expr,
)
from src.utils.metadata import write_data_dictionary
from src.utils.readers import read_bronze_file
from src.utils.transformers import (
    HEALTH_DETAIL_LEVEL_FILES,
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
    HEALTH_DOMAIN_CONFIG,
    check_null_rate_spikes,
    run_topic_validation,
)

logger = logging.getLogger(__name__)

# =============================================================================
# 1. Configuration
# =============================================================================

TOPIC = "physicians_by_specialty"
BRONZE_DIR = Path("data/bronze/health/workforce/physicians_by_specialty")
GOLD_DIR = Path("data/gold/health/physicians_by_specialty")

FIRST_HEALTH_YEAR = 2000  # domain floor (src/etl/health/CLAUDE.md, Year semantics)
NUM_GEORGIA_COUNTIES = 159
PER_100K = 100_000

ZIP_NAME = "physician_data.zip"
PROFILE_2010 = "Physician Workforce Primary Care Core Specialties 2010.pdf"

# =============================================================================
# 2. Specialty vocabulary
# =============================================================================

ALL = "all"
FAMILY_MEDICINE = "family_medicine"
INTERNAL_MEDICINE = "internal_medicine"
PEDIATRICS = "pediatrics"
OBSTETRICS_GYNECOLOGY = "obstetrics_gynecology"
GENERAL_SURGERY = "general_surgery"
EMERGENCY_MEDICINE = "emergency_medicine"
PSYCHIATRY = "psychiatry"

# Served enum order: the total first (the serving layer's default pin), then
# the core specialties in the board's printed order.
SPECIALTY_ORDER = [
    ALL,
    FAMILY_MEDICINE,
    INTERNAL_MEDICINE,
    PEDIATRICS,
    OBSTETRICS_GYNECOLOGY,
    GENERAL_SURGERY,
    EMERGENCY_MEDICINE,
    PSYCHIATRY,
]
CORE_SPECIALTIES = SPECIALTY_ORDER[1:]

# Zip labels that ARE a core specialty. The single labels reproduce the
# board's 2020 report exactly (BOARD_2020_STATE_TOTALS); FAMILY PRACTICE is
# family medicine's former name (2 physicians, 2021-2022 only).
ZIP_CORE_LABELS: dict[str, str] = {
    "FAMILY MEDICINE": FAMILY_MEDICINE,
    "FAMILY PRACTICE": FAMILY_MEDICINE,
    "INTERNAL MEDICINE": INTERNAL_MEDICINE,
    "PEDIATRICS": PEDIATRICS,
    "OBSTETRICS AND GYNECOLOGY": OBSTETRICS_GYNECOLOGY,
    "SURGERY": GENERAL_SURGERY,
    "EMERGENCY MEDICINE": EMERGENCY_MEDICINE,
    "PSYCHIATRY": PSYCHIATRY,
}
# A county with no active physician: one row, every categorical "Not
# Applicable", physician_count 0 (a real zero, counted in `all` as 0).
NO_PHYSICIAN_LABEL = "Not Applicable"
UNKNOWN_SPECIALTY_LABEL = "UNKNOWN"
# Every other zip label (171, as served, double spaces included): counted in
# `all` only. Pinned so a new or renamed label stops the run instead of
# silently leaving a core specialty.
ZIP_OTHER_LABELS: frozenset[str] = frozenset(
    {
        "ABDOMINAL RADIOLOGY", "ABDOMINAL SURGERY", "ADDICTION PSYCHIATRY",
        "ADOLESCENT MEDICINE", "ADULT CARDIOTHORACIC ANESTHESIOLOGY",
        "ADULT RECONSTRUCTIVE ORTHOPAEDICS",
        "ADVANCED HEART FAILURE AND TRANSPLANT CARDIOLOGY", "AEROSPACE MEDICINE",
        "ALLERGY, ASTHMA, IMMUNOLOGY", "ANATOMIC & CLINICAL PATHOLOGY",
        "ANESTHESIOLOGY", "ANESTHESIOLOGY CRITICAL CARE MEDICINE",
        "BARIATRIC SURGERY", "BIOCHEMICAL GENETICS",
        "BLOOD  BANKING/TRANSFUSION MEDICINE", "BRAIN INJURY MEDICINE",
        "CARDIO THORACIC SURGERY", "CARDIOLOGY", "CARDIOTHORACIC SURGERY",
        "CARDIOVASCULAR DISEASE", "CARDIOVASCULAR DISEASE/CARDIOLOGY",
        "CARDIOVASCULAR SURGERY", "CHEMICAL PATHOLOGY", "CHILD ABUSE PEDIATRICS",
        "CHILD AND ADOLESCENT PSYCHIATRY", "CHILD NEUROLOGY", "CHILD PSYCHIATRY",
        "CLINICAL CARDIAC ELECTROPHYSIOLOGY", "CLINICAL INFORMATICS",
        "CLINICAL NEUROPHYSIOLOGY", "CLINICAL PHARMACOLOGY",
        "COLON AND RECTAL SURGERY", "COMPLEX GENERAL SURGICAL ONCOLOGY",
        "CONGENITAL CARDIAC SURGERY", "CRANIOFACIAL SURGERY",
        "CRITICAL CARE MEDICINE", "CYTOPATHOLOGY", "DERMATOLOGY",
        "DERMATOPATHOLOGY", "DEVELOPMENTAL AND BEHAVIORAL PEDIATRICS",
        "DIAGNOSTIC RADIOLOGY", "ENDOCRINE SURGERY", "ENDOCRINOLOGY/DIABETES",
        "EPIDEMIOLOGY", "EPILEPSY",
        "FEMALE PELVIC MEDICINE AND RECONSTRUCTIVE SURGERY",
        "FOOT AND ANKLE ORTHOPAEDICS", "FORENSIC PATHOLOGY", "FORENSIC PSYCHIATRY",
        "GASTROENTEROLOGY", "GENERAL PRACTICE", "GERIATRIC MEDICINE",
        "GERIATRIC PSYCHIATRY", "GYNECOLOGIC ONCOLOGY", "HAND SURGERY",
        "HEAD AND NECK", "HEAD AND NECK SURGERY", "HEMATOLOGY",
        "HEMATOLOGY AND ONCOLOGY", "HOSPICE AND PALLIATIVE MEDICINE",
        "HOSPITALIST", "INFECTIOUS DISEASE", "INTERNAL MEDICINE - CRITICAL CARE",
        "INTERVENTIONAL CARDIOLOGY", "INTERVENTIONAL RADIOLOGY", "LEGAL MEDICINE",
        "MATERNAL AND FETAL MEDICINE", "MAXILLOFACIAL SURGERY",
        "MEDICAL BIOCHEMICAL GENETICS", "MEDICAL GENETICS", "MEDICAL TOXICOLOGY",
        "MOLECULAR GENETIC PATHOLOGY", "MUSCULOSKELETAL ONCOLOGY",
        "MUSCULOSKELETAL RADIOLOGY", "NEONATAL-PERINATAL MEDICINE", "NEPHROLOGY",
        "NEUROLOGICAL SURGERY", "NEUROLOGY", "NEUROMUSCULAR MEDICINE",
        "NEUROMUSKULOSKELETAL MEDICINE", "NEUROPATHOLOGY",
        "NEURORADIOLOGICAL DIAGNOSTIC / ENDOVASCULAR  SURGERY",
        "NEURORADIOLOGICAL ENDOVASCULAR SURGERY", "NEURORADIOLOGY",
        "NEUROSURGERY", "NEUROSURGERY CRITICAL CARE", "NEUROTOLOGY",
        "NUCLEAR CARDIOLOGY", "NUCLEAR MEDICINE", "NUCLEAR RADIOLOGY", "NUTRITION",
        "OCCUPATIONAL MEDICINE", "ONCOLOGY",
        "OPHTHALMIC PLASTIC AND RECONSTRUCTIVE SURGERY", "OPHTHALMOLOGY",
        "ORTHOPEDIC SPINE", "ORTHOPEDIC SPORTS MEDICINE", "ORTHOPEDIC SURGERY",
        "ORTHOPEDIC TRAUMA", "ORTHOPEDICS", "OTHER", "OTOLARYNGOLOGY", "OTOLOGY",
        "OTORHINOLARYNGOLOGY ENT", "PAIN MANAGEMENT", "PAIN MEDICINE",
        "PATHOLOGICAL HEMATOLOGY", "PATHOLOGY", "PATHOLOGY-ANATOMIC AND CLINICAL",
        "PEDIATRIC ALLERGY/IMMUNOLOGY", "PEDIATRIC ANESTHESIOLOGY",
        "PEDIATRIC CARDIOLOGY", "PEDIATRIC CRITICAL CARE MEDICINE",
        "PEDIATRIC DERMATOLOGY", "PEDIATRIC EMERGENCY MEDICINE",
        "PEDIATRIC ENDOCRINOLOGY", "PEDIATRIC GASTROENTEROLOGY",
        "PEDIATRIC HEMATOLOGY/ONCOLOGY", "PEDIATRIC INFECTIOUS DISEASES",
        "PEDIATRIC NEPHROLOGY", "PEDIATRIC NEUROLOGY", "PEDIATRIC OPHTHALMOLOGY",
        "PEDIATRIC ORTHOPAEDIC SURGERY", "PEDIATRIC ORTHOPAEDICS",
        "PEDIATRIC OTOLARYNGOLOGY", "PEDIATRIC PATHOLOGY",
        "PEDIATRIC PLASTIC SURGERY", "PEDIATRIC PULMONOLOGY", "PEDIATRIC RADIOLOGY",
        "PEDIATRIC REHABILITATION", "PEDIATRIC RHEUMATOLOGY",
        "PEDIATRIC SPORTS MEDICINE", "PEDIATRIC SURGERY",
        "PEDIATRIC TRANSPLANT HEPATOLOGY", "PEDIATRIC UROLOGY",
        "PHYSICAL MEDICINE AND REHABILITATION", "PLASTIC SURGERY",
        "PLASTIC SURGERY - INTEGRATED", "PREVENTIVE MEDICINE",
        "PROCEDURAL DERMATOLOGY", "PSYCHOSOMATIC MEDICINE", "PUBLIC HEALTH",
        "PUBLIC HEALTH AND GENERAL PREVENTIVE MED", "PULMONARY CRITICAL CARE",
        "PULMONARY DISEASE AND CRITICAL CARE MEDICINE", "PULMONARY DISEASES",
        "RADIATION ONCOLOGY", "RADIOLOGY", "RADIOLOGY - DIAGNOSTIC",
        "REHABILITATIVE NEUROMUSCULAR MEDICINE",
        "REPRODUCTIVE ENDOCRINOLOGY/INFERTILITY", "RESIDENT", "RHEUMATOLOGY",
        "SLEEP MEDICINE", "SPINAL CORD INJURY MEDICINE", "SPORTS MEDICINE",
        "SURGICAL CRITICAL CARE", "SURGICAL ONCOLOGY", "THERAPEUTIC RADIOLOGY",
        "THORACIC SURGERY", "TRANSFUSION MEDICINE", "TRANSPLANT HEPATOLOGY",
        "TRANSPLANT SURGERY", "TRAUMATIC SURGERY",
        "UNDERSEA AND HYPERBARIC MEDICINE", UNKNOWN_SPECIALTY_LABEL, "UROLOGY",
        "VASCULAR AND INTERVENTIONAL RADIOLOGY", "VASCULAR NEUROLOGY",
        "VASCULAR RADIOLOGY", "VASCULAR SURGERY",
    }
)  # fmt: skip
# Each zip label's destination, for the manifest's unmapped guard: a core
# label -> its specialty; every other label (and the no-physician marker)
# -> `all` (counted in the all-physicians total only).
ZIP_SPECIALTY_MAP: dict[str, str] = {
    **ZIP_CORE_LABELS,
    **{label: ALL for label in sorted(ZIP_OTHER_LABELS)},
    NO_PHYSICIAN_LABEL: ALL,
}

# The board's 2020 rate-and-rank report (on the PDF page, not pulled; figures
# from the structure doc's "Filename-to-data year offset") reproduced by the
# zip's 2019-2020 cycle: asserted, so the label mapping above stays verified.
BOARD_2020_STATE_TOTALS: dict[str, int] = {
    ALL: 24_914,
    FAMILY_MEDICINE: 3_176,
    INTERNAL_MEDICINE: 4_059,
    PEDIATRICS: 2_048,
    OBSTETRICS_GYNECOLOGY: 1_363,
    GENERAL_SURGERY: 788,
    EMERGENCY_MEDICINE: 1_453,
    PSYCHIATRY: 1_075,
}
# Physicians with specialty UNKNOWN per cycle (counted in `all` only); the
# limitations prose quotes these, so a refreshed zip that moves them stops
# the run until the prose is updated.
UNKNOWN_SPECIALTY_PHYSICIANS = {2020: 0, 2022: 2_195, 2024: 1_860}

# =============================================================================
# 3. PDF editions (pinned layouts)
# =============================================================================


@dataclass(frozen=True)
class PdfEdition:
    """One county-table PDF: its printed specialty columns and total row.

    ``columns`` are the count / rate / rank groups in printed order, as
    (printed header label, gold specialty). ``all_label`` is the
    all-physicians column (count only in 2006 and 2008; count / rate / rank
    in 2017); ``total_label`` the state row's label (none in 2013).
    """

    year: int
    file: str
    era: str
    columns: tuple[tuple[str, str], ...]
    all_label: str | None
    all_has_rate: bool
    total_label: str | None
    total_has_population: bool


_CORE_2006 = (
    ("Family Practice", FAMILY_MEDICINE),
    ("Internal Medicine", INTERNAL_MEDICINE),
    ("Pediatrics", PEDIATRICS),
    ("OB/GYN", OBSTETRICS_GYNECOLOGY),
    ("General Surgery", GENERAL_SURGERY),
)
_CORE_2013 = (
    ("Family Medicine", FAMILY_MEDICINE),
    *_CORE_2006[1:],
    ("Emergency Medicine", EMERGENCY_MEDICINE),
)

PDF_EDITIONS: tuple[PdfEdition, ...] = (
    PdfEdition(
        2006, "2006 Specialty by County Spreadsheet.pdf", "pdf_2006_2008",
        _CORE_2006, "TOTAL ALL SPEC.", False, "GEORGIA", True,
    ),
    PdfEdition(
        2008, "Physicians by County_Specialty2008.pdf", "pdf_2006_2008",
        _CORE_2006, "TOTAL ALL SPEC.", False, "GEORGIA", True,
    ),
    PdfEdition(
        2013, "2013 Rate and Rank Data.pdf", "pdf_2013_2015",
        _CORE_2013, None, False, None, False,
    ),
    PdfEdition(
        2015, "2015 Rate and Rank Data.pdf", "pdf_2013_2015",
        _CORE_2013, None, False, "Totals", False,
    ),
    PdfEdition(
        2017, "2017 Physicians Rate and Rank Report.pdf", "pdf_2017",
        (*_CORE_2013, ("Psychiatry", PSYCHIATRY)), "All Physicians", True,
        "Totals", True,
    ),
)  # fmt: skip

# Source anomalies the structure doc documents (pinned: any other stops the run).
# Count cells printed blank beside a 0.0 rate and the zero rank -> read as 0.
BLANK_COUNT_CELLS = {
    (2013, "Murray", PEDIATRICS),
    (2015, "Jenkins", INTERNAL_MEDICINE),
    (2015, "Jones", INTERNAL_MEDICINE),
}
# Printed rates that disagree with the printed count / population.
PRINTED_RATE_MISMATCHES = {
    (2006, "Barrow", FAMILY_MEDICINE): 21.9,
    (2013, "Union", PEDIATRICS): 0.0,
}
# Printed state totals that cannot be read (Excel's column-too-narrow fill).
UNREADABLE_PRINTED_TOTALS = {(2006, PEDIATRICS): "####"}
# Rates are printed to one decimal: half a unit of the last place.
PRINTED_RATE_TOLERANCE = 0.05 + 1e-6

ROW_RE = re.compile(r"^\s*([A-Za-z][A-Za-z.' ]*[A-Za-z.])\s+([\d#].*)$")
COUNT_RE = re.compile(r"^(?:\d+|\d{1,3}(?:,\d{3})+)$")
RATE_RE = re.compile(r"^\d+(?:\.\d+)?$")
RANK_RE = re.compile(r"^\d+$")
NUMBER_RE = re.compile(r"^[\d,]+(?:\.\d+)?$")
# A line with this many numbers that is not a county or total row would be a
# table row the name match missed.
MISSED_ROW_MIN_NUMBERS = 10

# =============================================================================
# 4. Zip members (pinned columns)
# =============================================================================

INDIVIDUAL_MEMBER = "physician_individual.csv"
SUMMARY_MEMBER = "physician_summary.csv"
INDIVIDUAL_COLUMNS = [
    "survey_period", "race", "age_group", "gender", "county_name", "pcsa",
    "specialty", "accept_medicaid", "new_medicaid", "accept_medicare",
    "new_medicare", "physician_count",
]  # fmt: skip
SUMMARY_COLUMNS = [
    "survey_period", "county_name", "msa", "pcsa", "total_hours_worked",
    "physician_rate_per_100K_resident", "census_population",
    "estimated_population",
]  # fmt: skip
INDIVIDUAL_SIGNATURES = {"zip_individual": INDIVIDUAL_COLUMNS}
SUMMARY_SIGNATURES = {"zip_summary": SUMMARY_COLUMNS}
# Survey period -> end year of the two-year license-renewal cycle.
SURVEY_PERIOD_YEAR = {"2019-2020": 2020, "2021-2022": 2022, "2023-2024": 2024}
# The summary's rate is rounded to 0.1 in the 2019-2020 cycle, unrounded after.
SUMMARY_RATE_TOLERANCE = {2020: 0.05 + 1e-9, 2022: 1e-6, 2024: 1e-6}

# =============================================================================
# 5. Gold schema
# =============================================================================

KEY_METRIC = "physicians_per_100k"
NUMERATOR = "num_physicians"
DENOMINATOR = "num_population"
METRIC_COLUMNS = [NUMERATOR, DENOMINATOR, KEY_METRIC]

STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "tract_geoid",
    "specialty",
    *METRIC_COLUMNS,
    "detail_level",
]
TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "tract_geoid": pl.Utf8,
    "specialty": pl.Utf8,
    NUMERATOR: pl.Int64,
    DENOMINATOR: pl.Int64,
    KEY_METRIC: pl.Float64,
    "detail_level": pl.Utf8,
}
NATURAL_KEYS = ["year", "county_fips", "tract_geoid", "specialty"]
DEDUP_KEYS = {
    "county": ["year", "county_fips", "specialty"],
    "state": ["year", "specialty"],
}

# Specialties each year carries (editions differ; never filled with 0).
EDITION_SPECIALTIES: dict[int, list[str]] = {
    **{
        e.year: [ALL] * (e.all_label is not None) + [s for _, s in e.columns]
        for e in PDF_EDITIONS
    },
    **{y: list(SPECIALTY_ORDER) for y in SURVEY_PERIOD_YEAR.values()},
}

RATE_TOLERANCE = 1e-9  # key metric vs its recomputation in SQL

_METRICS_NOT_NULL = " AND ".join(f"{c} IS NOT NULL" for c in METRIC_COLUMNS)
_SPECIALTY_COUNT_CASE = " ".join(
    f"WHEN year = {y} THEN {len(s)}" for y, s in sorted(EDITION_SPECIALTIES.items())
)

QUALITY_CHECKS = [
    {
        "name": "key_metric_is_physicians_per_100k_residents",
        "description": (
            f"{KEY_METRIC} equals {NUMERATOR} x 100,000 / {DENOMINATOR} on every "
            f"row (within {RATE_TOLERANCE}): our calculation from the board's "
            "published count and population."
        ),
        "dimension": "accuracy",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE {_METRICS_NOT_NULL}"
            f" AND ABS({KEY_METRIC} - {NUMERATOR} * {PER_100K}.0 / {DENOMINATOR})"
            f" > {RATE_TOLERANCE}"
        ),
        "mustBe": 0,
    },
    {
        "name": "population_positive",
        "description": (
            f"{DENOMINATOR} is at least 1 on every row, so the rate is defined "
            "(the smallest county population is 1,387)."
        ),
        "dimension": "accuracy",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE {DENOMINATOR} IS NOT NULL"
            f" AND {DENOMINATOR} < 1"
        ),
        "mustBe": 0,
    },
    {
        "name": "one_population_per_place_year",
        "description": (
            f"{DENOMINATOR} is the same on every specialty row of a county "
            "(or the state) and year: one population divides every specialty, "
            "so it never adds across specialties."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, county_fips FROM {object}"
            f" GROUP BY year, county_fips HAVING MIN({DENOMINATOR})"
            f" <> MAX({DENOMINATOR}))"
        ),
        "mustBe": 0,
    },
    {
        "name": "counties_sum_to_state_row",
        "description": (
            "For every year and specialty, the 159 county rows sum exactly to "
            f"the state row, for both {NUMERATOR} and {DENOMINATOR} (the state "
            "row is the county sum, equal to every total the board prints)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, specialty,"
            f" SUM(CASE WHEN county_fips IS NOT NULL THEN {NUMERATOR} END) AS cn,"
            f" MAX(CASE WHEN county_fips IS NULL THEN {NUMERATOR} END) AS sn,"
            f" SUM(CASE WHEN county_fips IS NOT NULL THEN {DENOMINATOR} END) AS cp,"
            f" MAX(CASE WHEN county_fips IS NULL THEN {DENOMINATOR} END) AS sp"
            " FROM {object} GROUP BY year, specialty)"
            " WHERE cn IS DISTINCT FROM sn OR cp IS DISTINCT FROM sp"
        ),
        "mustBe": 0,
    },
    {
        "name": "specialties_within_all_physicians",
        "description": (
            "Where the all-physicians count exists, the core specialties of "
            "a county (or the state) and year sum to no more than it: each "
            "physician has one specialty, and the core specialties are a "
            "subset of all."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, county_fips,"
            f" SUM(CASE WHEN specialty <> '{ALL}' THEN {NUMERATOR} END) AS core,"
            f" MAX(CASE WHEN specialty = '{ALL}' THEN {NUMERATOR} END) AS total"
            " FROM {object} GROUP BY year, county_fips)"
            " WHERE total IS NOT NULL AND core > total"
        ),
        "mustBe": 0,
    },
    {
        "name": "state_row_and_159_county_rows_per_year_specialty",
        "description": (
            "Every year and specialty present has exactly one state row and "
            "one row for each of Georgia's 159 counties (the board's tables "
            "and the zip cover every county; zip cells with no physician of a "
            "core specialty are a true 0)."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, specialty,"
            " COUNT(*) FILTER (WHERE county_fips IS NULL) AS n_state,"
            " COUNT(DISTINCT county_fips) AS n_counties,"
            " COUNT(*) FILTER (WHERE county_fips IS NOT NULL) AS n_county_rows"
            " FROM {object} GROUP BY year, specialty)"
            f" WHERE n_state <> 1 OR n_counties <> {NUM_GEORGIA_COUNTIES}"
            f" OR n_county_rows <> {NUM_GEORGIA_COUNTIES}"
        ),
        "mustBe": 0,
    },
    {
        "name": "specialty_coverage_by_edition",
        "description": (
            "Each year carries exactly its edition's specialties: emergency "
            "medicine only from 2013, psychiatry only from 2017, no "
            "all-physicians total in 2013 or 2015 (the board printed none), "
            "and the five original core specialties every year. A specialty "
            "an edition did not publish is absent, never 0."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT (SELECT COUNT(*) FROM {object} WHERE"
            f" (specialty = '{EMERGENCY_MEDICINE}' AND year < 2013)"
            f" OR (specialty = '{PSYCHIATRY}' AND year < 2017)"
            f" OR (specialty = '{ALL}' AND year IN (2013, 2015)))"
            " + (SELECT COUNT(*) FROM (SELECT year, COUNT(DISTINCT specialty) AS n"
            " FROM {object} GROUP BY year)"
            f" WHERE n <> CASE {_SPECIALTY_COUNT_CASE} ELSE -1 END)"
        ),
        "mustBe": 0,
    },
    {
        "name": "metrics_never_null",
        "description": (
            "The board prints every county's count and population with no "
            "suppression (small counts included), so a NULL metric can only "
            "be a transform defect."
        ),
        "dimension": "completeness",
        "query": "SELECT COUNT(*) FROM {object} WHERE NOT (" + _METRICS_NOT_NULL + ")",
        "mustBe": 0,
    },
    {
        "name": "year_not_before_2000",
        "description": "Health topics start in calendar year 2000 (the domain floor).",
        "dimension": "consistency",
        "query": f"SELECT COUNT(*) FROM {{object}} WHERE year < {FIRST_HEALTH_YEAR}",
        "mustBe": 0,
    },
    {
        "name": "tract_geoid_always_null",
        "description": (
            "Structural fact: the board reports by county, so every row is a "
            "county row or the state row and tract_geoid is always NULL."
        ),
        "dimension": "consistency",
        "query": "SELECT COUNT(*) FROM {object} WHERE tract_geoid IS NOT NULL",
        "mustBe": 0,
    },
]

YEAR_MEANING = (
    "year is the year the Georgia Board of Health Care Workforce gives the "
    "figures. For 2020, 2022 and 2024 it is the end year of a two-year "
    "license-renewal survey cycle (2019-2020, 2021-2022, 2023-2024), the "
    "board's own label for a cycle: its 2020 county report reproduces the "
    "2019-2020 cycle's totals. A cycle's figures describe physicians as they "
    "reported at renewal during the cycle, not on one date. For 2006, 2008, "
    "2013, 2015 and 2017 it is the year printed on the board's county table. "
    "The population beside the counts is the board's estimate for the year it "
    "used: the 2024 rows divide by the July 1, 2023 estimate, as the board's "
    "2024 county report does. No county figures exist for the years between."
)

# Data Talk grounds on a 500-char prefix of this text: coverage first.
LIMITATIONS = (
    "Only 2006, 2008, 2013, 2015, 2017, 2020, 2022 and 2024: no county "
    "table from the board is available for the years between. Counts come from "
    "license-renewal surveys (self-reported). Specialties are the board's "
    "core list, which grew: emergency medicine from 2013, psychiatry from "
    "2017, and no all-physicians total in 2013 or 2015. In 2022 and 2024, "
    "2,195 and 1,860 physicians (7.9%% and 6.7%%) have no recorded specialty: "
    "they count in all but in no specialty, so specialty counts in those "
    "years may be low and a drop from 2020 (when every physician had one) "
    "can partly reflect missing specialties. A physician counts in one "
    "specialty, the primary one reported: subspecialists are not in the core "
    "values (child and adolescent psychiatrists are not in psychiatry, "
    "pediatric subspecialists not in pediatrics, gynecologic oncologists not "
    "in obstetrics_gynecology), and the core specialties add up to about half "
    "of all physicians, not to all. Physicians per 100,000 residents is our "
    "calculation from the board's counts and the board's own population "
    "figures (its estimate for the year: the Census Bureau's county estimates "
    "as first published in 2022 and 2024, which use the July 1, 2022 and July "
    "1, 2023 estimates, and apparently in 2013 and 2017; 2008 from the "
    "Governor's Office of Planning and Budget), so it can differ from a rate "
    "on the latest Census estimates, which later vintages revise. It matches every "
    "rate the board printed to the printed 0.1 except two board "
    "inconsistencies: Barrow County 2006 family medicine (14 physicians, "
    "printed 21.9, computed 23.6) and Union County 2013 pediatrics (1 "
    "physician, printed 0.0). Three count cells printed blank in 2013 and "
    "2015 (Murray pediatrics; Jenkins and Jones internal medicine) are read "
    "as 0, as their printed 0.0 rates and the 2015 totals show. State rows "
    "are the sum of all 159 counties, equal to the totals the board prints. "
    "In a small county one or two physicians move the rate a lot, and some "
    "county counts jump between editions (Chattahoochee, home of Fort "
    "Benning: 0 in 2020 and 2022, 92 in 2024); the source also changed from "
    "the board's county PDF tables (through 2017) to its dashboard file "
    "(2020 on), so compare the two eras with care. The board "
    "suppresses nothing: there are no NULLs, and a 0 is a real count (9 or 10 "
    "counties had no physician at all in 2020-2024). Physician demographics "
    "and Medicaid/Medicare acceptance are in the board's file but not in "
    "this table. tract_geoid is always NULL."
)

USAGE = (
    "Star-schema fact table at state and county grain. Join the counties "
    "dimension on county_fips (NULL on the Georgia row); tract_geoid is "
    "always NULL. Pin specialty: all is every physician; each other value is "
    "one core specialty, and the core values do not add up to all. To pool "
    "several counties or years, compute SUM(num_physicians) * 100000 / "
    "SUM(num_population) within one specialty, never an average of county "
    "rates; num_population repeats on every specialty row of a place and "
    "year, so never add it across specialties. Read directly with DuckDB "
    "over Parquet."
)

NON_ADDITIVE = [
    {
        "column": "specialty",
        "metrics": [DENOMINATOR],
        "reason": (
            "num_population is the place's whole population, repeated on "
            "every specialty row as the denominator of that row's rate, so a "
            "sum across specialties counts the same residents again."
        ),
    },
]

_NEVER_NULL = (
    "Never NULL: the board publishes every county's figures with no "
    "suppression. A specialty the board did not publish in a year has no row "
    "(emergency medicine before 2013, psychiatry before 2017, all in 2013 "
    "and 2015)."
)

COLUMNS: list[dict] = [
    {
        "name": "year",
        "type": "int32",
        "nullable": False,
        "example": 2024,
        "description": (
            "Year the board gives the figures: the year printed on its county "
            "table (2006, 2008, 2013, 2015, 2017) or the end year of its "
            "two-year license-renewal survey cycle (2020 = 2019-2020, 2022 = "
            "2021-2022, 2024 = 2023-2024). See year_meaning."
        ),
    },
    {
        "name": "county_fips",
        "type": "string",
        "example": "13121",
        "description": (
            "5-digit FIPS code of the county where the physicians practice, "
            "matched from the board's county name through the counties "
            "dimension. NULL on the Georgia (state) row."
        ),
    },
    {
        "name": "tract_geoid",
        "type": "string",
        "description": (
            "Always NULL: the board reports by county. Kept for the health "
            "domain's standard key shape."
        ),
    },
    {
        "name": "specialty",
        "type": "string",
        "nullable": False,
        "validValues": SPECIALTY_ORDER,
        "example": PEDIATRICS,
        "short_description": (
            "Physician specialty: all physicians, or one of the board's core "
            "specialties."
        ),
        "description": (
            "Physician specialty. all = every practicing physician, whatever "
            "the specialty (or none recorded); the other values are the "
            "board's core specialties, each the physician's primary reported "
            "specialty: family_medicine (printed Family Practice in 2006 and "
            "2008), internal_medicine, pediatrics, obstetrics_gynecology "
            "(OB/GYN), general_surgery, emergency_medicine (from 2013) and "
            "psychiatry (from 2017). Subspecialties are not included (child "
            "and adolescent psychiatry is not psychiatry; pediatric "
            "cardiology is not pediatrics). The core specialties do not "
            "overlap but do not add up to all. all is missing in 2013 and "
            "2015, when the board printed no all-physicians count."
        ),
    },
    {
        "name": NUMERATOR,
        "type": "int64",
        "unit": "count",
        "metric_component": "numerator",
        "label": "Number of Physicians",
        "example": 42,
        "null_meaning": _NEVER_NULL,
        "description": (
            "Actively licensed physicians practicing in the county in the "
            "specialty, as the board counts them from license renewals: "
            "printed in its county tables (2006-2017; three blank cells in "
            "2013 and 2015 read as 0) or summed from its dashboard file "
            "(2020-2024; a county with no physician of a core specialty is 0). "
            "The state row is the sum of the 159 counties. The numerator of "
            f"{KEY_METRIC}."
        ),
    },
    {
        "name": DENOMINATOR,
        "type": "int64",
        "unit": "count",
        "metric_component": "denominator",
        "label": "Population",
        "example": 152862,
        "null_meaning": _NEVER_NULL,
        "description": (
            "The county's population as the board gives it beside the counts: "
            "its population estimate for the year. For 2022 and 2024 it is the "
            "U.S. Census Bureau's county estimate as first published, for July "
            "1, 2022 and July 1, 2023 (the 2024 rows divide by the 2023 "
            "estimate, which the board's 2024 county report labels 2023 "
            "Population); the 2013 and 2017 state totals also equal the Census "
            "Bureau's estimates for those years as first published. 2008 is "
            "from the Governor's Office of Planning and Budget; the board names "
            "no source for 2006, 2015 or 2020. Later Census vintages revise "
            "these estimates. The same on every specialty row of a county "
            "and year: never add it across specialties. The state row is the "
            f"sum of the counties. The denominator of {KEY_METRIC}."
        ),
    },
    {
        "name": KEY_METRIC,
        "type": "float64",
        "unit": "rate_per_population",
        "key_metric": True,
        "label": "Physicians per 100,000 Residents",
        "example": 27.5,
        "null_meaning": _NEVER_NULL,
        "short_description": (
            "Practicing physicians in the specialty per 100,000 county residents."
        ),
        "description": (
            f"Physicians per 100,000 residents: our calculation, {NUMERATOR} x "
            f"100,000 / {DENOMINATOR}, unrounded. Matches every rate the board "
            "printed (2006-2017) and its dashboard's all-physicians rate "
            "(2020-2024) to the published precision, except two board "
            "inconsistencies: Barrow 2006 family medicine (printed 21.9, "
            "computed 23.6 from 14 physicians) and Union 2013 pediatrics "
            "(printed 0.0 for 1 physician). For several counties or years, "
            f"pool as SUM({NUMERATOR}) x 100,000 / SUM({DENOMINATOR}). In a "
            "small county one physician moves the rate a lot."
        ),
    },
]


# =============================================================================
# 6. Bronze file set
# =============================================================================


def check_bronze_files() -> None:
    """The bronze files must be exactly the downloader's PHYSICIAN_FILES."""
    present = {
        p.name
        for p in BRONZE_DIR.iterdir()
        if p.is_file() and p.suffix.lower() in {".pdf", ".zip"}
    }
    expected = set(PHYSICIAN_FILES)
    if present != expected:
        raise FileNotFoundError(
            f"{BRONZE_DIR}: bronze files differ from the downloader's "
            f"PHYSICIAN_FILES (missing {sorted(expected - present)}, "
            f"unexpected {sorted(present - expected)})"
        )
    read = {e.file for e in PDF_EDITIONS} | {ZIP_NAME}
    if expected - read != {PROFILE_2010}:
        raise ValueError(f"Unread bronze files: {sorted(expected - read)}")


# =============================================================================
# 7. PDF extraction
# =============================================================================


def _norm_name(name: str) -> str:
    return " ".join(name.split()).lower()


def georgia_county_names() -> set[str]:
    """Normalized names of the 159 counties in the counties dimension."""
    names = load_counties_dimension().select(
        normalize_county_name_expr("county_name").alias("n")
    )["n"]
    if names.n_unique() != NUM_GEORGIA_COUNTIES:
        raise ValueError(f"Counties dimension has {names.n_unique()} names")
    return set(names.to_list())


class _Tokens:
    """Sequential reader over one row's value tokens, with strict patterns."""

    def __init__(self, tokens: list[str], where: str) -> None:
        self.tokens = tokens
        self.pos = 0
        self.where = where

    def peek(self) -> str | None:
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def take(self, pattern: re.Pattern, field: str) -> str:
        tok = self.peek()
        if tok is None or not pattern.match(tok):
            raise ValueError(
                f"{self.where}: expected {field} at token {self.pos}, got {tok!r} "
                f"(tokens {self.tokens})"
            )
        self.pos += 1
        return tok

    def done(self) -> None:
        if self.pos != len(self.tokens):
            raise ValueError(
                f"{self.where}: {len(self.tokens) - self.pos} token(s) left over "
                f"({self.tokens[self.pos :]})"
            )


def _int(tok: str) -> int:
    return int(tok.replace(",", ""))


def parse_county_row(
    tokens: list[str], edition: PdfEdition, county: str
) -> tuple[int, list[tuple[str, int | None, float | None]]]:
    """Population and (specialty, count, printed rate) cells of a county row.

    A count of ``None`` was printed blank (a rate where a count is due); the
    caller checks it against the pinned blanks. Ranks are read and dropped.
    """
    reader = _Tokens(tokens, f"{edition.file} {county}")
    population = _int(reader.take(COUNT_RE, "population"))
    groups = list(edition.columns)
    if edition.all_label and edition.all_has_rate:
        groups.append((edition.all_label, ALL))
    cells: list[tuple[str, int | None, float | None]] = []
    for label, specialty in groups:
        nxt = reader.peek()
        # A count is a whole number; a token with a decimal point here is the
        # rate, so the count cell was printed blank (None; checked by caller).
        count: int | None = None
        if nxt is None or "." not in nxt:
            count = _int(reader.take(COUNT_RE, f"{label} count"))
        rate = float(reader.take(RATE_RE, f"{label} rate"))
        reader.take(RANK_RE, f"{label} rank")
        cells.append((specialty, count, rate))
    if edition.all_label and not edition.all_has_rate:
        cells.append((ALL, _int(reader.take(COUNT_RE, "all-specialty count")), None))
    reader.done()
    return population, cells


def parse_total_row(
    tokens: list[str], edition: PdfEdition
) -> dict[str, int | str | None]:
    """The printed state totals: population (if printed) and each count."""
    reader = _Tokens(tokens, f"{edition.file} {edition.total_label}")
    totals: dict[str, int | str | None] = {}
    if edition.total_has_population:
        totals[DENOMINATOR] = _int(reader.take(COUNT_RE, "population"))
    specialties = [s for _, s in edition.columns]
    if edition.all_label:
        specialties.append(ALL)
    for specialty in specialties:
        tok = reader.peek()
        pinned = UNREADABLE_PRINTED_TOTALS.get((edition.year, specialty))
        if pinned is not None and tok == pinned:
            reader.pos += 1
            totals[specialty] = tok
        else:
            totals[specialty] = _int(reader.take(COUNT_RE, f"{specialty} total"))
    reader.done()
    return totals


def _check_title_and_header(lines: list[str], first_row: int, edition: PdfEdition):
    """The title names the edition's year; the header carries every label."""
    head = " ".join(lines[:first_row])
    title = rf"PHYSICIANS BY SPECIALTY BY COUNTY, GEORGIA,? {edition.year}\b"
    if not re.search(title, head):
        raise ValueError(f"{edition.file}: title does not name {edition.year}")
    labels = [label for label, _ in edition.columns]
    if edition.all_label:
        labels.append(edition.all_label)
    words = set(head.split())
    missing = [lab for lab in labels if not set(lab.split()) <= words]
    if missing:
        raise ValueError(f"{edition.file}: header lacks {missing}")


def extract_edition(
    edition: PdfEdition, county_names: set[str]
) -> tuple[pl.DataFrame, dict | None, int]:
    """Read one county-table PDF into long county cells + its printed totals.

    Returns (cells, printed totals or None, candidate table lines). Cells
    carry ``county_name`` as printed, ``specialty``, ``label`` (the printed
    header), ``num_physicians`` (None where blank), ``num_population`` and
    ``printed_rate`` (None for the 2006/2008 all-specialty count).
    """
    lines = pdf_layout_lines(BRONZE_DIR / edition.file)
    records: list[dict] = []
    totals: dict | None = None
    seen: set[str] = set()
    candidates = 0
    first_row: int | None = None
    labels = dict((s, lab) for lab, s in edition.columns)
    if edition.all_label:
        labels[ALL] = edition.all_label
    for i, line in enumerate(lines):
        match = ROW_RE.match(line)
        if match is None:
            continue
        name, values = " ".join(match.group(1).split()), match.group(2).split()
        if name == edition.total_label:
            candidates += 1
            if totals is not None:
                raise ValueError(f"{edition.file}: two {name} rows")
            totals = parse_total_row(values, edition)
            continue
        if _norm_name(name) not in county_names:
            numbers = sum(bool(NUMBER_RE.match(t)) for t in values)
            if numbers >= MISSED_ROW_MIN_NUMBERS:
                raise ValueError(f"{edition.file}: unrecognized table row {line!r}")
            continue
        candidates += 1
        first_row = i if first_row is None else first_row
        if _norm_name(name) in seen:
            raise ValueError(f"{edition.file}: county {name!r} printed twice")
        seen.add(_norm_name(name))
        population, cells = parse_county_row(values, edition, name)
        records.extend(
            {
                "county_name": name,
                "specialty": specialty,
                "label": labels[specialty],
                NUMERATOR: count,
                DENOMINATOR: population,
                "printed_rate": rate,
            }
            for specialty, count, rate in cells
        )
    if first_row is None:
        raise ValueError(f"{edition.file}: no county rows found")
    _check_title_and_header(lines, first_row, edition)
    if len(seen) != NUM_GEORGIA_COUNTIES:
        raise ValueError(f"{edition.file}: {len(seen)} counties, expected 159")
    if (totals is None) != (edition.total_label is None):
        raise ValueError(f"{edition.file}: total row presence differs from pin")
    cells = pl.DataFrame(
        records,
        schema={
            "county_name": pl.Utf8,
            "specialty": pl.Utf8,
            "label": pl.Utf8,
            NUMERATOR: pl.Int64,
            DENOMINATOR: pl.Int64,
            "printed_rate": pl.Float64,
        },
    )
    return cells, totals, candidates


def fill_blank_counts(cells: pl.DataFrame, year: int) -> tuple[pl.DataFrame, list]:
    """Read the pinned blank count cells as 0; any other blank stops the run.

    Each blank sits beside a printed 0.0 rate (and the zero rank), so the
    count is 0; the 2015 Totals row confirms it for Jenkins and Jones.
    """
    blanks = cells.filter(pl.col(NUMERATOR).is_null())
    found = {(year, r["county_name"], r["specialty"]) for r in blanks.to_dicts()}
    expected = {b for b in BLANK_COUNT_CELLS if b[0] == year}
    if found != expected:
        raise ValueError(
            f"{year}: blank count cells {sorted(found)} differ from the pinned "
            f"{sorted(expected)}"
        )
    if blanks.filter(pl.col("printed_rate") != 0.0).height:
        raise ValueError(f"{year}: a blank count sits beside a nonzero rate")
    filled = cells.with_columns(pl.col(NUMERATOR).fill_null(0))
    return filled, [
        {"county": c, "specialty": s, "printed_rate": 0.0, "read_as": 0}
        for _, c, s in sorted(found)
    ]


def check_printed_rates(cells: pl.DataFrame, year: int) -> tuple[float, list]:
    """Printed rates vs count x 100,000 / population, to the printed 0.1.

    Returns the largest difference outside the pinned mismatches, and the
    pinned mismatches found (each must still disagree, or the pin is stale).
    """
    checked = cells.filter(pl.col("printed_rate").is_not_null()).with_columns(
        (pl.col(NUMERATOR) * PER_100K / pl.col(DENOMINATOR)).alias("computed")
    )
    diff = (pl.col("computed") - pl.col("printed_rate")).abs()
    bad = checked.filter(diff > PRINTED_RATE_TOLERANCE)
    found = {(year, r["county_name"], r["specialty"]): r for r in bad.to_dicts()}
    expected = {k: v for k, v in PRINTED_RATE_MISMATCHES.items() if k[0] == year}
    if set(found) != set(expected):
        raise ValueError(
            f"{year}: printed-rate mismatches {sorted(found)} differ from the "
            f"pinned {sorted(expected)}"
        )
    mismatches = []
    for key, row in sorted(found.items()):
        if row["printed_rate"] != expected[key]:
            raise ValueError(
                f"{key}: printed {row['printed_rate']}, pinned {expected[key]}"
            )
        mismatches.append(
            {
                "year": year,
                "county": key[1],
                "specialty": key[2],
                "num_physicians": row[NUMERATOR],
                "num_population": row[DENOMINATOR],
                "printed_rate": row["printed_rate"],
                "computed_rate": round(row["computed"], 4),
            }
        )
    rest = checked.filter(diff <= PRINTED_RATE_TOLERANCE)
    max_diff = rest.select(diff.max()).item() if rest.height else 0.0
    return float(max_diff), mismatches


def check_printed_totals(
    cells: pl.DataFrame, totals: dict | None, year: int
) -> dict[str, dict]:
    """Every printed state total equals the county sum (pinned #### excepted)."""
    county_sums = dict(
        cells.group_by("specialty").agg(pl.col(NUMERATOR).sum()).iter_rows()
    )
    population = cells.group_by("county_name").agg(pl.col(DENOMINATOR).first())
    county_sums[DENOMINATOR] = int(population[DENOMINATOR].sum())
    if totals is None:
        return {}
    result = {}
    for column, printed in totals.items():
        computed = county_sums[column]
        if isinstance(printed, str):
            result[column] = {"printed": printed, "county_sum": computed}
            continue
        if printed != computed:
            raise ValueError(
                f"{year}: printed total {column} {printed} != county sum {computed}"
            )
        result[column] = {"printed": printed, "county_sum": computed}
    return result


def read_pdf_edition(
    edition: PdfEdition, county_names: set[str], manifest: TransformManifest
) -> pl.DataFrame:
    """One edition's county cells, checked, with its manifest records."""
    path = BRONZE_DIR / edition.file
    cells, totals, candidates = extract_edition(edition, county_names)
    parsed = NUM_GEORGIA_COUNTIES + (totals is not None)
    # A PDF has no row count: raw = candidate table lines (county or total
    # label + numbers), parsed = rows parsed. A parse failure raises instead.
    manifest.record_read_loss(edition.year, path.name, candidates, parsed)
    manifest.record_file(
        path,
        edition.year,
        edition.era,
        parsed,
        ["County", "Population", *sorted(set(cells["label"]))],
    )
    manifest.record_bronze(edition.year, parsed)

    cells, blanks = fill_blank_counts(cells, edition.year)
    max_diff, mismatches = check_printed_rates(cells, edition.year)
    printed = check_printed_totals(cells, totals, edition.year)
    population_per_county = cells.group_by("county_name").agg(
        pl.col(DENOMINATOR).n_unique().alias("n")
    )
    if population_per_county.filter(pl.col("n") != 1).height:
        raise ValueError(f"{edition.file}: a county row carries two populations")
    manifest.notes.setdefault("pdf_extraction", {})[edition.file] = {
        "year": edition.year,
        "era": edition.era,
        "county_rows": NUM_GEORGIA_COUNTIES,
        "total_row": edition.total_label,
        "specialties": [s for _, s in edition.columns]
        + ([ALL] if edition.all_label else []),
        "cells": cells.height,
        "blank_count_cells_read_as_zero": blanks,
        "printed_rates_checked": int(cells["printed_rate"].is_not_null().sum()),
        "printed_rate_max_abs_diff_outside_pins": round(max_diff, 6),
        "printed_totals_vs_county_sums": printed,
    }
    if mismatches:
        manifest.notes.setdefault("printed_rate_mismatches", []).extend(mismatches)
    logger.info(
        f"{edition.file}: 159 counties x {cells['specialty'].n_unique()} "
        f"specialties; total row {edition.total_label}; {len(blanks)} blank "
        f"count(s) read as 0; printed rates within {max_diff:.4f} outside "
        f"{len(mismatches)} pinned mismatch(es)"
    )
    manifest.record_categorical(
        column="specialty",
        map_dict=dict(zip(cells["label"], cells["specialty"], strict=True)),
        bronze_series=cells["label"],
        gold_series=cells["specialty"],
    )
    return cells.select(
        pl.lit(edition.year, dtype=pl.Int32).alias("year"),
        "county_name",
        "specialty",
        NUMERATOR,
        DENOMINATOR,
    )


# =============================================================================
# 8. Zip reading
# =============================================================================


def read_zip_member(
    member: str, signatures: dict[str, list[str]], manifest: TransformManifest
) -> pl.DataFrame:
    """One zip member, all-Utf8, header pinned both ways, loss recorded."""
    path = BRONZE_DIR / ZIP_NAME
    df, loss = read_bronze_file(
        path, zip_member=member, infer_schema_length=0, return_loss=True
    )
    label = f"{ZIP_NAME} [{member}]"
    latest = max(SURVEY_PERIOD_YEAR.values())
    # One file spans all three cycles; its read loss is recorded once, under
    # the latest cycle, and any loss stops the run below.
    manifest.record_read_loss(latest, label, loss["raw_rows"], loss["parsed_rows"])
    if loss["parsed_rows"] < loss["raw_rows"]:
        raise ValueError(f"{label}: read loss {loss}")
    era = detect_era_by_columns(df, signatures)
    expected = next(iter(signatures.values()))
    if era is None or df.columns != expected:
        raise ValueError(f"{label}: header {df.columns} != pinned {expected}")
    manifest.record_file(BRONZE_DIR / label, latest, era, df.height, df.columns)
    periods = set(df["survey_period"].unique())
    if periods != set(SURVEY_PERIOD_YEAR):
        raise ValueError(f"{label}: survey periods {sorted(periods)}")
    return df.with_columns(
        pl.col("survey_period")
        .replace_strict(SURVEY_PERIOD_YEAR, return_dtype=pl.Int32)
        .alias("year")
    )


def _whole_numbers(df: pl.DataFrame, column: str, label: str) -> pl.Series:
    """Strict float cast of a "N.0" text column, asserted whole and >= 0."""
    values = df[column].cast(pl.Float64, strict=True)
    if (values != values.round(0)).any() or (values < 0).any():
        raise ValueError(f"{label}: {column} has a negative or fractional value")
    return values.cast(pl.Int64)


def note_zip_duplicates(ind: pl.DataFrame, manifest: TransformManifest) -> None:
    """Rows repeating all 11 categorical columns: summed, counted here."""
    keys = [c for c in INDIVIDUAL_COLUMNS if c != "physician_count"]
    dups = ind.filter(pl.len().over(keys) > 1)
    per_year = dict(dups.group_by("year").len().iter_rows())
    groups = dups.select(keys).unique().height
    manifest.add_note(
        "zip_duplicate_key_rows",
        {
            "rows": dups.height,
            "key_groups": groups,
            "rows_by_year": {int(k): int(v) for k, v in sorted(per_year.items())},
            "specialty_labels": sorted(dups["specialty"].unique()),
            "handling": (
                "summed into the county x specialty totals: the period totals "
                "including them equal the board's published totals, and the "
                "2019-2020 core sums including them reproduce its 2020 report"
            ),
        },
    )
    logger.info(f"Zip: {dups.height} rows in {groups} duplicate-key groups, summed")


def prepare_zip_rows(ind: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """Typed individual rows with each label's gold destination, checked.

    Adds ``n`` (the count, Int64) and ``gold_specialty`` (a core specialty,
    or ``all`` for a label counted in the total only); records the label map
    and the duplicate-key rows on the manifest.
    """
    ind = ind.with_columns(
        _whole_numbers(ind, "physician_count", INDIVIDUAL_MEMBER).alias("n"),
        pl.col("specialty")
        .replace_strict(ZIP_SPECIALTY_MAP, default=None)
        .alias("gold_specialty"),
    )
    # Unmapped guard: a label outside the pinned map is recorded as unmapped
    # (the manifest write would then fail) and stops the run here first.
    manifest.record_categorical(
        column="specialty",
        map_dict=ZIP_SPECIALTY_MAP,
        bronze_series=ind["specialty"],
        gold_series=ind["gold_specialty"],
    )
    unknown = ind.filter(pl.col("gold_specialty").is_null())["specialty"].unique()
    if unknown.len():
        raise ValueError(f"Unpinned zip specialty labels: {unknown.to_list()}")

    # The no-physician marker: count 0, and the county's only row that cycle.
    marker = pl.col("specialty") == NO_PHYSICIAN_LABEL
    if ind.filter(marker != (pl.col("n") == 0)).height:
        raise ValueError("A zero count outside the no-physician marker, or vice versa")
    marked = ind.filter(marker).select("year", "county_name")
    if marked.join(ind.filter(~marker), on=["year", "county_name"]).height:
        raise ValueError("A no-physician county also has physician rows")
    note_zip_duplicates(ind, manifest)
    return ind


def aggregate_zip(ind: pl.DataFrame) -> tuple[pl.DataFrame, dict[int, int]]:
    """Typed rows -> county x specialty counts (all + core), per cycle.

    ``all`` sums every row; each core specialty sums its label(s). Core
    cells a county lacks are a true 0 (complete count), filled from the
    159-county grid; returns the counts and the zero-filled cells per year.
    """
    totals = ind.group_by("year", "county_name").agg(pl.col("n").sum().alias(NUMERATOR))
    core = (
        ind.filter(pl.col("gold_specialty") != ALL)
        .group_by("year", "county_name", "gold_specialty")
        .agg(pl.col("n").sum().alias(NUMERATOR))
        .rename({"gold_specialty": "specialty"})
    )
    grid = totals.select("year", "county_name").join(
        pl.DataFrame({"specialty": CORE_SPECIALTIES}), how="cross"
    )
    core_full = grid.join(core, on=["year", "county_name", "specialty"], how="left")
    zero_filled = dict(
        core_full.group_by("year").agg(pl.col(NUMERATOR).null_count()).iter_rows()
    )
    counts = pl.concat(
        [
            totals.with_columns(pl.lit(ALL).alias("specialty")),
            core_full.with_columns(pl.col(NUMERATOR).fill_null(0)),
        ],
        how="diagonal",
    ).select("year", "county_name", "specialty", NUMERATOR)
    return counts, zero_filled


def note_zip_aggregation(
    ind: pl.DataFrame, zero_filled: dict[int, int], manifest: TransformManifest
) -> None:
    """Per-cycle bronze rows and how the physicians split, for the review.

    Also guards the figures LIMITATIONS quotes (UNKNOWN-specialty physicians,
    9-10 counties with no physician), so a refreshed zip that moves them
    stops the run until the prose is updated.
    """
    by_year = ind.group_by("year").agg(
        pl.len().alias("rows"),
        pl.col("n").sum().alias("physicians"),
        pl.col("n").filter(pl.col("gold_specialty") != ALL).sum().alias("core"),
        pl.col("n")
        .filter(pl.col("specialty") == UNKNOWN_SPECIALTY_LABEL)
        .sum()
        .alias("unknown_specialty"),
        (pl.col("specialty") == NO_PHYSICIAN_LABEL)
        .sum()
        .alias("no_physician_counties"),
    )
    summary: dict[int, dict] = {}
    for r in by_year.sort("year").to_dicts():
        year = r.pop("year")
        # Bronze rows are physician-group cells (race x age x gender x flags x
        # specialty); gold aggregates them, so bronze - gold is not row loss.
        manifest.record_bronze(year, r["rows"])
        if r["unknown_specialty"] != UNKNOWN_SPECIALTY_PHYSICIANS[year]:
            raise ValueError(
                f"{year}: {r['unknown_specialty']} UNKNOWN-specialty physicians, "
                f"pinned {UNKNOWN_SPECIALTY_PHYSICIANS[year]}: update LIMITATIONS"
            )
        if r["no_physician_counties"] not in (9, 10):
            raise ValueError(f"{year}: no-physician counties moved: update LIMITATIONS")
        r["other_labels_in_all_only"] = r["physicians"] - r["core"]
        r["core_cells_zero_filled"] = int(zero_filled[year])
        summary[year] = r
    manifest.add_note(
        "zip_aggregation",
        {
            "row_accounting": (
                "bronze rows are physician-group cells (survey period x county "
                "x specialty x race x age group x gender x four acceptance "
                "flags); gold sums them to county x specialty, so the derived "
                "bronze - gold 'filtered' figure is aggregation, not row loss"
            ),
            "survey_period_to_year": SURVEY_PERIOD_YEAR,
            "by_year": summary,
        },
    )


def read_zip(manifest: TransformManifest) -> pl.DataFrame:
    """The zip's county x specialty counts with the summary's population."""
    ind = read_zip_member(INDIVIDUAL_MEMBER, INDIVIDUAL_SIGNATURES, manifest)
    summ = read_zip_member(SUMMARY_MEMBER, SUMMARY_SIGNATURES, manifest)
    ind = prepare_zip_rows(ind, manifest)
    counts, zero_filled = aggregate_zip(ind)
    note_zip_aggregation(ind, zero_filled, manifest)

    summ = summ.with_columns(
        _whole_numbers(summ, "estimated_population", SUMMARY_MEMBER).alias(DENOMINATOR),
        pl.col("physician_rate_per_100K_resident")
        .cast(pl.Float64, strict=True)
        .alias("published_rate"),
    )
    per_year = summ.group_by("year").agg(
        pl.len().alias("rows"), pl.col("county_name").n_unique().alias("counties")
    )
    if per_year.filter(
        (pl.col("rows") != NUM_GEORGIA_COUNTIES)
        | (pl.col("counties") != NUM_GEORGIA_COUNTIES)
    ).height:
        raise ValueError(f"{SUMMARY_MEMBER}: not 159 counties once per cycle")
    joined = counts.join(
        summ.select("year", "county_name", DENOMINATOR, "published_rate"),
        on=["year", "county_name"],
        how="left",
    )
    if joined[DENOMINATOR].null_count():
        raise ValueError("Zip counties missing from the summary file")
    if joined.select("year", "county_name").unique().height != summ.height:
        raise ValueError("Summary counties missing from the individual file")
    check_zip_rates(joined, manifest)
    check_board_2020_totals(joined, manifest)
    return joined.drop("published_rate")


def check_zip_rates(joined: pl.DataFrame, manifest: TransformManifest) -> None:
    """The summary's all-physicians rate = our count x 100,000 / population."""
    rows = joined.filter(pl.col("specialty") == ALL).with_columns(
        (pl.col(NUMERATOR) * PER_100K / pl.col(DENOMINATOR) - pl.col("published_rate"))
        .abs()
        .alias("diff")
    )
    worst = dict(rows.group_by("year").agg(pl.col("diff").max()).iter_rows())
    for year, diff in worst.items():
        if diff > SUMMARY_RATE_TOLERANCE[year]:
            raise ValueError(f"{year}: summary rate differs by {diff} from ours")
    manifest.add_note(
        "zip_summary_rate_reproduction",
        {int(y): round(float(d), 9) for y, d in sorted(worst.items())},
    )


def check_board_2020_totals(joined: pl.DataFrame, manifest: TransformManifest) -> None:
    """The 2019-2020 cycle's state sums equal the board's 2020 report."""
    sums = dict(
        joined.filter(pl.col("year") == 2020)
        .group_by("specialty")
        .agg(pl.col(NUMERATOR).sum())
        .iter_rows()
    )
    if sums != BOARD_2020_STATE_TOTALS:
        raise ValueError(
            f"2020 state sums {sums} != board report {BOARD_2020_STATE_TOTALS}"
        )
    manifest.add_note("board_2020_report_reproduced", BOARD_2020_STATE_TOTALS)


# =============================================================================
# 9. Gold assembly
# =============================================================================


def resolve_county_fips(df: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """County name (title case or capitals) -> 5-digit FIPS via the dimension."""
    names = df.select(pl.col("county_name").unique().sort())
    resolved = add_county_fips(names, "county_name")
    unresolved = resolved.filter(pl.col("county_fips").is_null())["county_name"]
    if unresolved.len() or resolved.height != names.height:
        raise ValueError(f"County names not in the dimension: {unresolved.to_list()}")
    out = df.join(resolved, on="county_name", how="left")
    manifest.record_categorical(
        column="county_fips",
        map_dict=dict(resolved.iter_rows()),
        bronze_series=out["county_name"],
        gold_series=out["county_fips"],
    )
    per_year = out.group_by("year").agg(pl.col("county_fips").n_unique().alias("n"))
    if per_year.filter(pl.col("n") != NUM_GEORGIA_COUNTIES).height:
        raise ValueError("A year does not resolve to 159 distinct counties")
    return out.drop("county_name")


def add_state_rows(counties: pl.DataFrame) -> pl.DataFrame:
    """State row per year x specialty = the sum of the 159 county rows."""
    state = (
        counties.group_by("year", "specialty")
        .agg(pl.col(NUMERATOR).sum(), pl.col(DENOMINATOR).sum())
        .with_columns(
            pl.lit(None, dtype=pl.Utf8).alias("county_fips"),
            pl.lit("state").alias("detail_level"),
        )
    )
    return pl.concat(
        [counties.with_columns(pl.lit("county").alias("detail_level")), state],
        how="diagonal",
    )


def build_gold(frames: list[pl.DataFrame], manifest: TransformManifest) -> pl.DataFrame:
    """County cells -> keyed, state rows added, rate computed, deduplicated."""
    counties = resolve_county_fips(pl.concat(frames, how="diagonal"), manifest)
    rows = add_state_rows(counties).with_columns(
        pl.lit(None, dtype=pl.Utf8).alias("tract_geoid"),
        (pl.col(NUMERATOR) * PER_100K / pl.col(DENOMINATOR)).alias(KEY_METRIC),
    )
    combined = pl.concat(
        harmonize_columns(
            [rows.select(STANDARD_COLUMNS)], STANDARD_COLUMNS, TARGET_TYPES
        )
    )
    assert_no_natural_key_collisions(
        combined, natural_keys=NATURAL_KEYS, metric_cols=METRIC_COLUMNS
    )
    # Tie-break: a no-op by construction (PDF years and zip cycles never
    # overlap; zip rows are aggregated to the key); keep the larger count.
    combined = deduplicate_by_levels(combined, DEDUP_KEYS, sort_col=NUMERATOR)
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=HEALTH_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    check_edition_coverage(combined)
    return combined.sort("year", "specialty", "county_fips", nulls_last=False)


def check_edition_coverage(df: pl.DataFrame) -> None:
    """Each year carries exactly its edition's specialties, 160 rows each."""
    for year, specialties in EDITION_SPECIALTIES.items():
        got = df.filter(pl.col("year") == year)
        if set(got["specialty"]) != set(specialties):
            raise ValueError(f"{year}: specialties {sorted(set(got['specialty']))}")
        if got.height != len(specialties) * (NUM_GEORGIA_COUNTIES + 1):
            raise ValueError(f"{year}: {got.height} rows")
    if set(df["year"]) != set(EDITION_SPECIALTIES):
        raise ValueError(f"Years {sorted(set(df['year']))}")


# =============================================================================
# 10. Contract
# =============================================================================


def emit_contract(years: list[int]) -> None:
    """Emit the ODCS contract for the gold this run just wrote."""
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "How many actively licensed physicians practice in each Georgia "
            "county and statewide, and physicians per 100,000 residents: all "
            "physicians, and the core specialties family medicine, internal "
            "medicine, pediatrics, obstetrics and gynecology, general surgery, "
            "emergency medicine (from 2013) and psychiatry (from 2017), from "
            "the Georgia Board of Health Care Workforce's license-renewal "
            f"surveys, for {', '.join(map(str, years[:-1]))} and {years[-1]}. "
            "No county figures are available for the years between."
        ),
        title="Physicians by Specialty",
        summary=(
            "Practicing physicians per 100,000 residents in each Georgia "
            "county, all physicians and core specialties, 2006-2024."
        ),
        columns=COLUMNS,
        source=(
            "Georgia Board of Health Care Workforce (formerly the Georgia Board "
            "for Physician Workforce): Physicians by Specialty by County tables "
            "2006, 2008, 2013, 2015 and 2017 (PDF), and the Physician Workforce "
            "dashboard data download (physician_data.zip, license-renewal "
            "cycles 2019-2020, 2021-2022 and 2023-2024, files dated "
            "2025-04-28), retrieved 2026-10-24"
        ),
        source_url=f"{PDF_PAGE}; {LANDING_PAGE}",
        update_frequency="biennial",
        year_range=(years[0], years[-1]),
        limitations=LIMITATIONS,
        usage=USAGE,
        quality_checks=QUALITY_CHECKS,
        non_additive=NON_ADDITIVE,
        year_meaning=YEAR_MEANING,
        # The board suppresses nothing; a 0 is a real count.
        suppressed_to_null=False,
        zero_is_real=True,
        search_aliases={
            "en": [
                "number of doctors",
                "doctors per capita",
                "doctor supply",
                "family doctors",
                "pediatricians",
                "OB-GYN doctors",
                "psychiatrists",
                "ER doctors",
                "surgeons",
                "medical workforce",
            ],
            "es": [
                "número de médicos",
                "médicos por habitante",
                "médico de familia",
                "pediatras",
                "ginecólogos obstetras",
                "psiquiatras",
                "médicos de emergencias",
                "cirujanos",
                "personal médico",
                "oferta de médicos",
            ],
        },
    )


# =============================================================================
# 11. Pipeline
# =============================================================================


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    require_pdftotext()
    check_bronze_files()
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    county_names = georgia_county_names()
    frames = [read_pdf_edition(e, county_names, manifest) for e in PDF_EDITIONS]
    frames.append(read_zip(manifest))
    manifest.add_note(
        "files_not_read",
        {
            PROFILE_2010: (
                "narrative profile with no county table (state rates by "
                "specialty 1998-2010, MSA/non-MSA and PCSA figures)"
            )
        },
    )
    manifest.add_note(
        "pdf_zip_overlap",
        "none: the PDF years are 2006-2017 and the zip cycles end 2020-2024",
    )
    manifest.add_note(
        "not_in_gold",
        {
            "ranks": "derived ordering of the printed rate; inconsistent tie rules",
            "printed_rates": "checked, then replaced by the recomputed rate",
            "zip race, age_group, gender, accept/new medicaid/medicare": (
                "physician splits: a share of physicians, not a rate on the "
                "county population; race and flags unavailable 2021-2022 "
                "(candidate sibling topic)"
            ),
            "zip total_hours_worked": "hours, all physicians only, 2020 and 2024",
            "zip census_population": "2020 Census count, constant across cycles",
            "pcsa, msa": "county attributes, not facts",
            "zip specialty labels outside the core": "counted in all only",
        },
    )

    combined = build_gold(frames, manifest)
    # No §4b mask: every count is a non-negative integer and every population
    # positive (module docstring); the printed-rate inconsistencies are not
    # served (the recomputed rate replaces the printed one).
    spike_result = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike_result.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike_result.details}")
    validate_output(combined, required_non_null=["year", "specialty", *METRIC_COLUMNS])

    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    export_to_parquet(
        combined,
        GOLD_DIR,
        STANDARD_COLUMNS,
        detail_level_files=HEALTH_DETAIL_LEVEL_FILES,
    )
    manifest.write(GOLD_DIR)

    emit_contract(sorted(combined["year"].unique().to_list()))

    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete: {combined.height} rows")


if __name__ == "__main__":
    main()

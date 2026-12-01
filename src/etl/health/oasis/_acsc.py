"""Shared logic for OASIS's ambulatory care sensitive condition (ACSC) topics.

OASIS's ACSC module (``/dtt/acsc``; docs/health-data-sources.md B3) counts
hospital stays and ER visits of Georgia residents for 28 ambulatory care
sensitive conditions in three groups (avoidable, acute, chronic), and gives
each as a percent of all stays (or visits). Its shared bronze,
``data/bronze/health/oasis/dtt_acsc``, holds two measure families (the
structure report's verdict), one gold topic each:
``preventable_hospitalizations`` (inpatient stays; built 2026-10-29, the
first user) and ``preventable_er_visits`` (ER visits). This module holds
everything they share; a topic supplies an :class:`AcscSetting`
(:data:`DISCHARGES` or :data:`ER_VISITS`), its pins, prose and own quality
checks, and calls :func:`build_gold` and :func:`export_by_year`. It reads
through ``_rate_topic``'s and ``_payer``'s public functions only and never
edits them.

What the data shows, each checked on every run (the run stops otherwise):

1. **Decoding** goes through ``_rate_topic.decode_file`` (``_dtt.decode``):
   ``null`` is zero, a negative value is a code. **First copy.** The module
   returns its whole value list twice; the decoder reads the first copy and
   requires the second (a display copy: floats rounded, ``null`` as 0,
   ``-5`` as ``*``) to agree. :func:`value_copies` counts the copies of every
   response read (manifest note ``value_copies``).
2. **The percent** (OASIS's DefACSC.html: "[ACSC discharges (or ER visits)
   / the total number of discharges (or ER visits)] * 100", the same groups
   in numerator and denominator) is the condition's stays over **every stay
   of the same place, year and group**, all causes: the denominator module's
   (discharges or ER visits) ``All Causes`` count of OASIS Detailed, which
   :func:`check_percent` proves reproduces every published percent (2024:
   to the last digit, all breakdowns). So both counts are published, and
   they are the key metric's numerator and denominator. Gold stores
   OASIS's percent / 100.
3. **Withheld percents.** OASIS codes the percent ``-5`` exactly on 1-4
   events (NULL in gold) and no other code appears; counts are never coded,
   NULL or fractional (:func:`check_counts`). So the ``race_unknown``
   residuals undo no suppression.
4. **No stays, no percent** (our mask, the ACSC form of the rate topics'
   decision 7). A group with no stays at all in a place (denominator 0)
   shows a percent of 0 (OASIS's ``null``); a percent of nothing is
   undefined, so it is NULL, counted per year on the manifest
   (:data:`NO_EVENTS_REASON`). The run stops if such a row has events or a
   percent other than 0.
5. **The condition list** (``config/data/causesACSC.json``, pinned as
   :data:`CONDITION_TREE` by :func:`check_page_conditions`): OASIS's total,
   three groups and 28 conditions. A stay counts in one condition at most
   (DefACSC: "Some records may have more than one ACSC, in which case the
   first discovered is reported"), so the conditions never overlap, each
   group is exactly the sum of its conditions, and the three groups add up
   to the total exactly (contract checks, :func:`hierarchy_checks`). The
   module adds no all-causes row: ``condition = 'all'`` is OASIS's own
   ``Total Ambulatory Care Sensitive Conditions``, never computed.
   ``Selected Causes Total`` equals the sum of the response's selected
   conditions (groups and total left out), checked on every response.
6. **Breakdowns** (one request each, never crossed): none, sex, race x
   ethnicity (platform race groups, ``_rate_topic.race_eth_rows``) and payer
   (``_payer.PAYER_CODES``). Payer rows carry ``demographic = 'all'`` and the
   demographic rows ``payer = 'all'``. Each breakdown's own total row (All
   Sexes, All Races x All Ethnicities, All Payors) must equal the ``none``
   response, in both modules; summary rows (``County Summary``, ``Selected
   ... Total``) are cross-checks only (:func:`check_summary_rows`).
7. **Payer and SES percents are valid here**, unlike OASIS's payer and SES
   *rates*: each group's percent divides by that group's own stays (the
   implied-denominator check of the 2026-10-27 decision, run on every row:
   :func:`check_percent` for payer, :func:`check_ses_percents` for SES). SES
   rows still stay in bronze until the demographics dimension has an SES
   category (Shane's call; the manifest note ``ses_percent_check`` carries
   the evidence).
8. **Race groups only from 2016** (:data:`RACE_FROM`): OASIS's hospital data
   records no ethnicity before 2016 (KDIACSC.html), so every earlier stay is
   unknown ethnicity and the platform race groups would be 0 with a percent
   of 0. Earlier years carry ``all``, ``male``, ``female`` and the payers;
   :func:`check_ethnicity_unrecorded` proves it for each earlier year on the
   ACSC total's race x ethnicity rows (a re-pull with back-filled ethnicity
   stops the run).
9. **race_unknown** = ``all`` minus the seven race groups, for both counts
   (unknown ethnicity, or non-Hispanic of unknown race), so the groups add
   up. From 2016 OASIS records no non-Hispanic event of unknown race in
   either module, so the residual is exactly OASIS's own All Races x Unknown
   ethnicity cell, whose percent OASIS publishes: the run proves both
   (:func:`_unknown_ethnicity_cells`, :func:`_add_race_unknown`) and serves
   that percent (data-review-claude Fix 1, 2026-10-29).
10. **Rows that cannot hold a value are dropped** (Shane, 2026-10-29,
    decisions 1 and 5a: drop a row when no value can exist; keep it with
    NULLs when a value exists but is withheld). Pinned per setting
    (:data:`UNRECORDED_FROM`, :data:`REMOVED`): conditions in years no
    stay or visit can carry them, conditions an ER visit can never carry
    (left out of the ER topic), and PeachCare's one-way payer rows before
    OASIS recorded it (``_payer.PEACHCARE_RECORDED_FROM``). Each dropped
    row is proved to have no events (:func:`build_year`, through
    ``_hospital.drop_rules``) and recorded as filtered.
11. **Race rows where race or ethnicity is mostly unknown** (Shane,
    2026-10-29, decision 3): the topic NULLs both counts and the percent of
    every known race group in a place-year whose race_unknown share of all
    stays (visits) is above 20% (``_hospital.mask_unknown_race`` on the
    denominator, so a place-year is masked exactly where the cause topic's
    is); :func:`quality_checks` skips those rows in the sums and checks the
    mask both ways.

What a sibling wires (``preventable_hospitalizations`` is the worked
example): ``rt.check_bronze_years(setting, years)`` (an :class:`AcscSetting`
carries ``bronze_dir`` and ``first_year``) and :func:`check_denominator_years`,
:func:`check_page_conditions` and :func:`check_page_payers`,
:func:`build_gold`, its pins (:func:`state_pin`, :func:`assert_pins`) and
facts (:func:`ethnicity_facts`), :func:`export_by_year`; the contract from
:func:`demographic_column`, :func:`payer_column`, :func:`condition_column`,
:func:`percent_column`, :func:`count_column`, :func:`total_column`,
:func:`quality_checks` (which includes :func:`hierarchy_checks`),
:func:`condition_non_additive`, and the shared prose. Not here: the coding
breaks a module shows (ER's differ from discharges'), its pinned figures,
and its coverage sentence (``_hospital.COVERAGE_SENTENCE`` is
discharge-worded).

ER visits (:data:`ER_VISITS`): ACSC ER visits start in 2002 (2000 and 2001
return 0 on every row: not collected; catalog B3), so its ``first_year`` is
2002; its denominators are the ER module's (``dtt_er``) ``All Causes``. The
sibling must prove decision 2 on its own data before relying on it.
"""

from __future__ import annotations

import gc
import gzip
import json
import logging
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from types import SimpleNamespace

import polars as pl

from src.etl.health.oasis import _hospital as hosp
from src.etl.health.oasis import _payer as pay
from src.etl.health.oasis import _rate_topic as rt
from src.utils.demographics import DEMOGRAPHIC_ALIASES
from src.utils.transformers import (
    HEALTH_DETAIL_LEVEL_FILES,
    TransformManifest,
    assert_no_natural_key_collisions,
    deduplicate_by_levels,
    export_to_parquet,
    harmonize_columns,
    null_aggregate_geography,
)
from src.utils.validators import HEALTH_DOMAIN_CONFIG

logger = logging.getLogger(__name__)

# =============================================================================
# Constants
# =============================================================================

ACSC_DIR = rt.OASIS_ROOT / "dtt_acsc"
MODULE = "acsc"  # file-name prefix and page script name
SLUG = "ambulatoryca"  # file-name part of the cause grouping
CAUSE_SOURCE = "Ambulatory Care Sensitive Conditions"  # request CauseSource
TOTAL_LABEL = "Total Ambulatory Care Sensitive Conditions"
PAGE_TOTAL_GROUP = "Ambulatory Care Sensitive Conditions"  # its key in the page
CONDITION_COL = "condition"
PAYER_COL = pay.PAYER_COL
SOURCE_URL = "https://oasis.state.ga.us/dtt/acsc"
DEFINITIONS_URL = "https://oasis.state.ga.us/dtt/content/DefACSC.html"
ISSUES_URL = "https://oasis.state.ga.us/dtt/content/KDIACSC.html"
# The payer glosses' source (DefACSC.html defines no payers).
PAYER_DEFINITIONS_URL = hosp.HOSPITAL_DEFINITIONS_URL

# The denominator: the hospital module's every stay (visit), OASIS Detailed's
# All Causes (decision 2).
DENOMINATOR_SLUG = "detailed"
DENOMINATOR_SOURCE = "OASIS Detailed Causes"
DENOMINATOR_TOTAL = "All Causes"

RACE_FROM = 2016  # decision 8
BREAKDOWNS: tuple[str, ...] = ("none", "sex", "race-eth", "payer")
SES_BREAKDOWN = "ses"
SES_DIM = "SES Vulnerability"
SES_TOTALS = ("All Social Vulnerability Indexes", "Selected SES Vulnerability Total")

# Every list's "All ..." row and "Selected ... Total" row.
LIST_TOTALS: dict[str, tuple[str, str]] = {
    **rt.LIST_TOTALS,
    pay.PAYER_DIM: (pay.PAYER_TOTAL_LABEL, pay.SELECTED_PAYERS),
    SES_DIM: SES_TOTALS,
}
ROW_DIMS: tuple[str, ...] = (rt.GEO, "Race", "Ethnicity", "Sex", pay.PAYER_DIM, SES_DIM)

# The page's condition tree (config/data/causesACSC.json, pinned; decision
# 5): page group -> [(OASIS label, gold code), ...], the group itself first,
# then its conditions in the page's order.
CONDITION_TREE: dict[str, list[tuple[str, str]]] = {
    "Avoidable Illnesses": [
        ("Avoidable conditions", "avoidable_conditions"),
        ("Congenital syphilis", "congenital_syphilis"),
        ("Failure to thrive", "failure_to_thrive"),
        ("Dental conditions", "dental_conditions"),
        ("Vaccine preventable conditions", "vaccine_preventable_conditions"),
        ("Iron deficiency anemia", "iron_deficiency_anemia"),
        ("Nutritional deficiencies", "nutritional_deficiencies"),
    ],
    "Acute Conditions": [
        ("Acute conditions", "acute_conditions"),
        ("Bacterial pneumonia", "bacterial_pneumonia"),
        ("Cancer of the cervix", "cervical_cancer"),
        ("Cellulitis", "cellulitis"),
        ("Convulsions", "convulsions"),
        ("Dehydration volume depletion", "dehydration"),
        ("Gastroenteritis", "gastroenteritis"),
        ("Hypoglycemia", "hypoglycemia"),
        ("Kidney or urinary infection", "kidney_or_urinary_infection"),
        ("Pelvic inflammatory disease", "pelvic_inflammatory_disease"),
        (
            "Severe ear nose and throat infections",
            "severe_ear_nose_and_throat_infections",
        ),
        ("Skin grafts with cellulitis", "skin_grafts_with_cellulitis"),
    ],
    "Chronic Conditions": [
        ("Chronic conditions", "chronic_conditions"),
        ("Angina", "angina"),
        ("Asthma", "asthma"),
        (
            "Chronic obstructive pulmonary disease",
            "chronic_obstructive_pulmonary_disease",
        ),
        ("Congestive heart failure", "congestive_heart_failure"),
        (
            "Diabetes mellitus wo mention of comp or unspec hypoglycemia",
            "diabetes_without_complications",
        ),
        (
            "Diabetes wth ketoacidosis or hyperosmolar coma or other coma",
            "diabetes_with_ketoacidosis_or_coma",
        ),
        (
            "Diabetes wth oth spec or unspec complications",
            "diabetes_with_other_complications",
        ),
        ("Grand mal and other epileptic conditions", "epilepsy"),
        ("Hypertension", "hypertension"),
        ("Pulmonary tuberculosis", "pulmonary_tuberculosis"),
        ("Tuberculosis nonpulmonary", "nonpulmonary_tuberculosis"),
    ],
}
CONDITION_CODES: dict[str, str] = {
    TOTAL_LABEL: "all",
    **{label: code for entries in CONDITION_TREE.values() for label, code in entries},
}
CONDITION_VALUES: list[str] = list(CONDITION_CODES.values())  # gold enum, all first
GROUPS: dict[str, tuple[str, ...]] = {
    entries[0][1]: tuple(code for _, code in entries[1:])
    for entries in CONDITION_TREE.values()
}
CONDITIONS: tuple[str, ...] = tuple(c for listed in GROUPS.values() for c in listed)
LISTED_LABELS: tuple[str, ...] = tuple(
    label for entries in CONDITION_TREE.values() for label, _ in entries[1:]
)

# Each code's definition (DefACSC.html, V1.7 of 2024-01-04): ICD-10-CM codes,
# the ICD-9-CM codes before October 2015 in brackets, and OASIS's notes. By
# principal diagnosis unless a note says otherwise.
CONDITION_GLOSS: dict[str, str] = {
    "congenital_syphilis": "A50 [090], a secondary diagnosis of newborns only",
    "failure_to_thrive": "R62.0, R62.50-R62.52 [783.41], under age 1",
    "dental_conditions": (
        "K02-K05, K06.0-K06.2, K08, K09.8, K12, K13, M27.6, A69.0 [521-523, 525, 528]"
    ),
    "vaccine_preventable_conditions": (
        "A33-A35, A37, A80, G00.0, I01, and G00.2 at ages 1-5 [032, 033, 037, "
        "041.5, 045, 052.1, 052.9, 055-056, 070.0-070.3, 072, 320.2-320.3, 390, "
        "391, 771.0]"
    ),
    "iron_deficiency_anemia": (
        "D50.1, D50.8, D50.9 [280.1, 280.8, 280.9], ages 0-5, principal or "
        "secondary diagnosis"
    ),
    "nutritional_deficiencies": (
        "E40, E41, E43, E55.0, E64.3 [260-262, 268.0, 268.1], principal or "
        "secondary diagnosis"
    ),
    "bacterial_pneumonia": (
        "J13, J14, J15.3, J15.4, J15.7, J15.9, J16, J18 [481, 482.2, 482.3, "
        "482.9, 483, 485, 486], excluding stays with a secondary diagnosis of "
        "sickle cell disease and patients under 2 months"
    ),
    "cervical_cancer": (
        "[180.0-180.1, 180.8-180.9]; OASIS: no longer an ACSC in ICD-10-CM"
    ),
    "cellulitis": (
        "L03, L04, L08, L88, L98.0 [681-683, 686], without most surgical procedures"
    ),
    "convulsions": "R56 [780.3]",
    "dehydration": (
        "E86 [276.5] (OASIS: dehydration - volume depletion), principal or "
        "secondary diagnosis"
    ),
    "gastroenteritis": "K52.89, K52.9 [558.9]",
    "hypoglycemia": "E16.2 [251.2]",
    "kidney_or_urinary_infection": "N10-N12 [590.0, 599.0, 599.9]",
    "pelvic_inflammatory_disease": "N70, N73 [614], without a hysterectomy",
    "severe_ear_nose_and_throat_infections": (
        "H66, J02, J03, J06, J31.2 [382, 462, 463, 465, 472.1], without ear "
        "tubes inserted for otitis media"
    ),
    "skin_grafts_with_cellulitis": (
        "by DRG (263-264; MS-DRG 573-575 from 2008), not admitted from a "
        "nursing facility"
    ),
    "angina": (
        "I20, I24.0, I24.8, I24.9 [411.1, 411.8, 413], without a surgical procedure"
    ),
    "asthma": "J45 [493]",
    "chronic_obstructive_pulmonary_disease": (
        "J40-J44, J47, and acute bronchitis (J20) only with one of those as a "
        "secondary diagnosis [491, 492, 494, 496, 466.0]"
    ),
    "congestive_heart_failure": (
        "I50, I11.0, J81.0 [402.01, 402.11, 402.91, 428, 518.4], without "
        "certain heart procedures"
    ),
    "diabetes_without_complications": (
        "E10.9, E11.9 [250-250.04] (OASIS: diabetes mellitus without mention "
        "of complications or unspecified hypoglycemia)"
    ),
    "diabetes_with_ketoacidosis_or_coma": (
        "E10.1, E11.0, E13.0, E13.1, E10.641, E11.641 [250.1-250.33]"
    ),
    "diabetes_with_other_complications": ("E10.6, E11.6, E10.8, E11.8 [250.8-250.93]"),
    "epilepsy": "G40 [345] (OASIS: grand mal and other epileptic conditions)",
    "hypertension": (
        "I10, I11.9 [401.0, 401.9, 402.00, 402.10, 402.90], without certain "
        "heart procedures"
    ),
    "pulmonary_tuberculosis": "A15.0, A15.5, A15.9 [011]",
    "nonpulmonary_tuberculosis": "A15.4, A15.6, A15.8, A17-A19 [012-018]",
}

# Decision 10 (Shane, 2026-10-29): rows that cannot hold a value. A condition
# in years no stay or visit can carry it (first such year, per setting) ...
UNRECORDED_FROM: dict[str, dict[str, int]] = {
    "stays": {
        "cervical_cancer": 2016,
        "congenital_syphilis": 2016,
        "pulmonary_tuberculosis": 2017,
    },
    "visits": {"cervical_cancer": 2016, "pulmonary_tuberculosis": 2017},
}
# ... and conditions an ER visit can never carry (left out of the ER topic).
REMOVED: dict[str, tuple[str, ...]] = {
    "stays": (),
    "visits": ("skin_grafts_with_cellulitis", "congenital_syphilis"),
}
UNRECORDED_REASONS: dict[str, str] = {
    "cervical_cancer": (
        "condition_not_an_acsc_in_icd10cm (decision 1, Shane 2026-10-29): OASIS "
        "says cervical cancer is no longer an ACSC in ICD-10-CM (from October "
        "2015); 0 in every place, group and payer from 2016, so its rows are "
        "dropped, not served as zeros"
    ),
    "congenital_syphilis": (
        "condition_not_recorded_in_icd10cm (decision 1, Shane 2026-10-29): no "
        "stay carries OASIS's congenital syphilis definition (A50, a newborn's "
        "secondary diagnosis) in the ICD-10-CM years; 0 in every place, group and "
        "payer from 2016, so its rows are dropped, not served as zeros"
    ),
    "pulmonary_tuberculosis": (
        "condition_not_recorded (decision 1, Shane 2026-10-29): no stay or visit "
        "carries OASIS's pulmonary tuberculosis definition (A15.0, A15.5, A15.9) "
        "from 2017; 0 in every place, group and payer, so its rows are dropped, "
        "not served as zeros"
    ),
}
REMOVED_REASONS: dict[str, str] = {
    "skin_grafts_with_cellulitis": (
        "condition_cannot_count_an_er_visit (decision 1, Shane 2026-10-29): OASIS "
        "defines skin grafts with cellulitis by inpatient DRG, so no ER visit can "
        "carry it (0 in every row of every year); left out of the ER topic"
    ),
    "congenital_syphilis": (
        "condition_cannot_count_an_er_visit (decision 1, Shane 2026-10-29): OASIS "
        "defines congenital syphilis as a newborn's secondary diagnosis, so no ER "
        "visit carries it (0 in every row of every year); left out of the ER topic"
    ),
}

# Decision 4: the reason on each masked-value event (and how
# no_events_masked finds them again).
NO_EVENTS_REASON = (
    "no stays or visits at all for the group in the place (all-cause "
    "denominator 0): OASIS shows a percent of 0 (its null, zero), but a "
    "percent of nothing is undefined; NULL, counts kept as published (0)"
)
PCT_CODE = rt.CODE  # suffix of the percent's code column while reading


# =============================================================================
# The setting (what a topic supplies)
# =============================================================================


@dataclass(frozen=True)
class AcscSetting:
    """One ACSC topic: the event it counts, its gold names and its
    denominator module.

    ``measure`` is the OASIS count measure, the same name in the ACSC module
    and in the denominator module ("Hospital Discharges"); ``pct_measure``
    the ACSC module's percent. ``bronze_dir`` and ``first_year`` let
    ``_rate_topic.check_bronze_years`` take a setting.
    """

    measure: str
    pct_measure: str
    count_col: str  # the condition's events, the percent's numerator
    total_col: str  # every event of the place and group, its denominator
    pct_col: str  # the key metric (proportion)
    denominator_dir: Path
    denominator_module: str
    event: str  # plural noun the prose uses ("stays", "visits")
    first_year: int = rt.FIRST_YEAR
    race_from: int = RACE_FROM
    bronze_dir: Path = ACSC_DIR

    @property
    def natural_keys(self) -> list[str]:
        return [
            "year",
            "county_fips",
            "tract_geoid",
            "demographic",
            PAYER_COL,
            CONDITION_COL,
        ]

    @property
    def metric_columns(self) -> list[str]:
        """Key metric, numerator, denominator."""
        return [self.pct_col, self.count_col, self.total_col]

    @property
    def standard_columns(self) -> list[str]:
        """Gold column order (``detail_level`` last; export drops it)."""
        return [*self.natural_keys, *self.metric_columns, "detail_level"]

    @property
    def target_types(self) -> dict[str, pl.DataType]:
        return {
            "year": pl.Int32,
            "county_fips": pl.Utf8,
            "tract_geoid": pl.Utf8,
            "demographic": pl.Utf8,
            PAYER_COL: pl.Utf8,
            CONDITION_COL: pl.Utf8,
            self.pct_col: pl.Float64,
            self.count_col: pl.Int64,
            self.total_col: pl.Int64,
            "detail_level": pl.Utf8,
        }

    @property
    def dedup_keys(self) -> dict[str, list[str]]:
        keys = ["demographic", PAYER_COL, CONDITION_COL]
        return {
            "state": ["year", *keys],
            "county": ["year", "county_fips", *keys],
        }

    def demographics(self, year: int) -> tuple[str, ...]:
        """The year's demographic values (race groups from ``race_from``)."""
        if year >= self.race_from:
            return rt.DEMOGRAPHICS
        return ("all", *rt.SEX_GROUPS)

    @property
    def removed(self) -> tuple[str, ...]:
        """Conditions this setting never serves (decision 10)."""
        return REMOVED[self.event]

    @property
    def groups(self) -> dict[str, tuple[str, ...]]:
        """:data:`GROUPS` without the removed conditions."""
        return {
            g: tuple(c for c in listed if c not in self.removed)
            for g, listed in GROUPS.items()
        }

    @property
    def conditions(self) -> tuple[str, ...]:
        return tuple(c for listed in self.groups.values() for c in listed)

    @property
    def condition_values(self) -> list[str]:
        """The gold enum: ``all`` first, the page's order, removed ones out."""
        return [c for c in CONDITION_VALUES if c not in self.removed]

    def drop_rules(self, years: Sequence[int]) -> tuple[hosp.DropRule, ...]:
        """Decision 10 as ``_hospital.DropRule`` s over ``years``: removed
        conditions (every year), conditions from the year they cannot be
        recorded, and PeachCare's payer rows before OASIS recorded it (both
        counts 0)."""
        years = tuple(years)
        n, d = self.count_col, self.total_col
        rules = [
            hosp.DropRule(CONDITION_COL, c, years, REMOVED_REASONS[c], (n,))
            for c in self.removed
        ]
        for condition, first in UNRECORDED_FROM[self.event].items():
            late = tuple(y for y in years if y >= first)
            rules.append(
                hosp.DropRule(
                    CONDITION_COL, condition, late, UNRECORDED_REASONS[condition], (n,)
                )
            )
        rules += [
            hosp.DropRule(r.column, r.value, r.years, r.reason, (n, d))
            for r in pay.peachcare_rules(years)
        ]
        return tuple(rules)

    def rows_in(self, year: int, rules: Sequence[hosp.DropRule]) -> int:
        """Gold rows of ``year``: 160 places x the year's conditions x its
        demographic and payer slices."""
        conditions = len(CONDITION_VALUES) - sum(
            1 for r in rules if r.column == CONDITION_COL and r.applies(year)
        )
        payers = len(pay.PAYERS) - sum(
            1 for r in rules if r.column == PAYER_COL and r.applies(year)
        )
        return 160 * conditions * (len(self.demographics(year)) + payers)


DISCHARGES = AcscSetting(
    measure="Hospital Discharges",
    pct_measure="Percent Ambulatory Care Sensitive Conditions",
    count_col="num_discharges",
    total_col="num_discharges_all_causes",
    pct_col="pct_of_all_discharges",
    denominator_dir=rt.OASIS_ROOT / "dtt_discharge",
    denominator_module="discharge",
    event="stays",
)
ER_VISITS = AcscSetting(
    measure="Emergency Room Visits",
    pct_measure="Percent ER Ambulatory Care Sensitive Conditions",
    count_col="num_er_visits",
    total_col="num_er_visits_all_causes",
    pct_col="pct_of_all_er_visits",
    denominator_dir=rt.OASIS_ROOT / "dtt_er",
    denominator_module="er",
    event="visits",
    first_year=2002,
)


@dataclass
class YearCounts:
    """Row accounting for one year, recorded on the manifest by the caller."""

    acsc_rows: int = 0  # decoded ACSC rows read into the build
    summary_rows: int = 0
    unused_race_eth_rows: int = 0
    duplicate_total_rows: int = 0
    race_unknown_rows: int = 0
    denominator_rows: int = 0  # All Causes rows of the denominator module
    ses_rows: int = 0  # ACSC SES rows checked, not served (decision 7)
    race_eth_not_read: int = 0  # race x ethnicity responses before race_from
    pct_codes: Counter = field(default_factory=Counter)
    no_events_masked: int = 0
    files: list[tuple[str, str, int, list[str]]] = field(default_factory=list)


# =============================================================================
# Page checks
# =============================================================================


def check_page_conditions() -> dict[str, list[str]]:
    """Stop unless the page's condition list is :data:`CONDITION_TREE`
    exactly (groups, members, order). Returns it, for the manifest."""
    catalog = rt.page_script(ACSC_DIR, MODULE).catalog
    path = ACSC_DIR / "config" / catalog["causes"]
    page = json.loads(path.read_text(encoding="utf-8-sig"))
    if list(page) != [CAUSE_SOURCE]:
        raise ValueError(f"{path.name}: cause groupings {list(page)}")
    served = {g: [i["value"] for i in items] for g, items in page[CAUSE_SOURCE].items()}
    pinned = {PAGE_TOTAL_GROUP: [TOTAL_LABEL]} | {
        g: [label for label, _ in entries] for g, entries in CONDITION_TREE.items()
    }
    if served != pinned or list(served) != list(pinned):
        raise ValueError(
            "the page's ACSC list differs from CONDITION_TREE; update the tree, "
            f"the glosses and the prose. Page: {served}"
        )
    return served


def check_page_payers(setting: AcscSetting) -> dict[str, list[str]]:
    """``_payer.check_page_payers`` on the ACSC page and the denominator
    module's page: both must list ``_payer.PAYER_CODES`` in order."""
    return {
        module: pay.check_page_payers(SimpleNamespace(bronze_dir=d, module=module))
        for d, module in (
            (ACSC_DIR, MODULE),
            (setting.denominator_dir, setting.denominator_module),
        )
    }


def check_denominator_years(setting: AcscSetting, years: Sequence[int]) -> None:
    """Stop unless the denominator module has every year the topic reads."""
    have = {int(p.name) for p in setting.denominator_dir.iterdir() if p.name.isdigit()}
    missing = sorted(set(years) - have)
    if missing:
        raise ValueError(f"{setting.denominator_dir}: no responses for {missing}")


# =============================================================================
# Reading (one response at a time)
# =============================================================================


def _request(path: Path) -> dict:
    stem = path.name.removesuffix(".json.gz")
    return json.loads(path.with_name(f"{stem}.request.json").read_bytes())


def value_copies(path: Path, request: dict) -> int:
    """How many times the response repeats its value list (decision 1; the
    decoder has already proved the copies agree)."""
    response = json.loads(gzip.decompress(path.read_bytes()))
    per_copy = len(response["rowHeaders"]) * len(request["Measure"])
    copies, rest = divmod(len(response["values"]), per_copy)
    if rest or copies < 1:
        raise ValueError(
            f"{path.name}: {len(response['values'])} values, {per_copy} a copy"
        )
    return copies


def check_counts(frame: pl.DataFrame, count: str, where: str) -> None:
    """Stop unless every count is published, whole and >= 0 (decision 3)."""
    coded = frame.filter(pl.col(count + rt.CODE).is_not_null()).height
    bad = frame.filter(
        pl.col(count).is_null()
        | (pl.col(count) < 0)
        | (pl.col(count) != pl.col(count).round(0))
    ).height
    if coded or bad:
        raise ValueError(
            f"{where}: {coded} coded / {bad} NULL, negative or fractional {count}"
        )


def _require_equal(
    left: pl.DataFrame, right: pl.DataFrame, on: list[str], cols: list[str], what: str
) -> int:
    """Stop unless ``left`` and ``right`` hold the same keys and values
    (NULL-aware); returns the rows compared."""
    if left.height != right.height:
        raise ValueError(f"{what}: {left.height} rows vs {right.height}")
    if not on:  # one row a side (a response with no other dimension)
        on = ["_row"]
        left, right = (f.with_row_index("_row") for f in (left, right))
    joined = left.join(right, on=on, how="full", suffix="_r", coalesce=True)
    bad = pl.lit(False)
    for c in cols:
        a, b = pl.col(c), pl.col(f"{c}_r")
        bad = (
            bad
            | (a.is_null() != b.is_null())
            | (
                a.is_not_null()
                & ((a - b).abs() > 1e-9 * pl.max_horizontal(1.0, a.abs()))
            )
        )
    rows = joined.filter(bad)
    if rows.height:
        raise ValueError(f"{what} differs on {rows.height} rows: {rows.head(5)}")
    return left.height


def _add(checks: dict[str, int], key: str, n: int) -> None:
    checks[key] = checks.get(key, 0) + n


def check_summary_rows(
    frame: pl.DataFrame,
    count: str,
    values: list[str],
    where: str,
    checks: dict[str, int],
) -> None:
    """Cross-check one response's summary rows (decisions 5 and 6).

    ``County Summary`` equals ``Georgia`` on ``values``; each ``Selected ...
    Total`` of a demographic, payer or SES list equals the list's ``All ...``
    row (``count``); ``Selected Causes Total`` equals the sum of the
    response's selected ACSC conditions (groups and total left out; only for
    an ACSC frame, whose ``Cause`` holds ACSC labels).
    """
    dims = [c for c in frame.columns if c in (*ROW_DIMS, "Cause")]
    others = [d for d in dims if d != rt.GEO]
    if (frame[rt.GEO] == rt.COUNTY_SUMMARY).any():
        n = _require_equal(
            frame.filter(pl.col(rt.GEO) == rt.COUNTY_SUMMARY).select(others + values),
            frame.filter(pl.col(rt.GEO) == rt.STATE).select(others + values),
            others,
            values,
            f"{where}: County Summary vs Georgia",
        )
        _add(checks, "county_summary_equals_georgia", n)
    for dim, (total, selected) in LIST_TOTALS.items():
        if dim not in frame.columns or not (frame[dim] == selected).any():
            continue
        rest = [d for d in dims if d != dim]
        if dim == SES_DIM:
            # Some events have no SES group (no tract placed): the quintiles
            # add to no more than All; the gap is noted, never served.
            joined = (
                frame.filter(pl.col(dim) == selected)
                .select(rest + [count])
                .join(
                    frame.filter(pl.col(dim) == total).select(rest + [count]),
                    on=rest,
                    how="full",
                    suffix="_all",
                    coalesce=True,
                )
            )
            gap = pl.col(f"{count}_all") - pl.col(count)
            if joined.filter(gap.is_null() | (gap < 0)).height:
                raise ValueError(f"{where}: SES groups exceed (or miss) All")
            state = (
                joined.filter(
                    (pl.col(rt.GEO) == rt.STATE) & (pl.col("Cause") == TOTAL_LABEL)
                )
                if "Cause" in joined.columns
                else joined.filter(pl.col(rt.GEO) == rt.STATE)
            )
            _add(
                checks,
                "ses_unassigned_georgia_events",
                int(state.select(gap).sum().item()),
            )
            continue
        n = _require_equal(
            frame.filter(pl.col(dim) == selected).select(rest + [count]),
            frame.filter(pl.col(dim) == total).select(rest + [count]),
            rest,
            [count],
            f"{where}: {selected} vs {total}",
        )
        _add(checks, f"selected_total_equals_all_{dim.lower().replace(' ', '_')}", n)
    if "Cause" not in frame.columns or not frame["Cause"].is_in(LISTED_LABELS).any():
        return
    has_total = bool((frame["Cause"] == rt.SELECTED_CAUSES).any())
    if not has_total:
        if frame["Cause"].n_unique() > 1:
            raise ValueError(f"{where}: several conditions and no {rt.SELECTED_CAUSES}")
        return
    rest = [d for d in dims if d != "Cause"]
    total = frame.filter(pl.col("Cause") == rt.SELECTED_CAUSES).select(rest + [count])
    listed = (
        frame.filter(pl.col("Cause").is_in(LISTED_LABELS))
        .group_by(rest)
        .agg(pl.col(count).sum().alias("_listed"))
    )
    joined = total.join(listed, on=rest, how="left").with_columns(
        pl.col("_listed").fill_null(0)
    )
    bad = joined.filter(pl.col(count) != pl.col("_listed"))
    if bad.height:
        raise ValueError(
            f"{where}: {rt.SELECTED_CAUSES} is not the sum of the selected "
            f"conditions on {bad.height} rows: {bad.head(5)}"
        )
    _add(checks, "selected_causes_total_equals_sum_of_conditions", joined.height)


def check_payers_add_up(
    frame: pl.DataFrame, keys: list[str], count: str, where: str, checks: dict
) -> None:
    """The seven payers add up to All Payors (non-summary rows)."""
    rows = frame.filter(~pl.col("is_summary"))
    wide = rows.group_by(keys).agg(
        total=pl.col(count)
        .filter(pl.col(pay.PAYER_DIM) == pay.PAYER_TOTAL_LABEL)
        .sum(),
        parts=pl.col(count)
        .filter(pl.col(pay.PAYER_DIM) != pay.PAYER_TOTAL_LABEL)
        .sum(),
        n=pl.len(),
    )
    bad = wide.filter(
        (pl.col("total") != pl.col("parts")) | (pl.col("n") != len(pay.PAYER_CODES))
    )
    if bad.height:
        raise ValueError(f"{where}: payers do not add to All Payors: {bad.head(5)}")
    _add(checks, "payers_add_to_all_payors", wide.height)


def _read_acsc(
    setting: AcscSetting,
    year: int,
    breakdown: str,
    rules,
    checks: dict[str, int],
    counts: YearCounts,
) -> pl.DataFrame:
    """Every ACSC response of one breakdown, checked, summaries dropped.
    Columns: the row dimensions, ``Cause``, the count and the percent with
    its code column."""
    n, pct = setting.count_col, setting.pct_col
    cols = {setting.measure: n, setting.pct_measure: pct}
    frames = []
    for path in rt.response_files(ACSC_DIR, MODULE, year, breakdown, SLUG):
        frame, request = rt.decode_file(
            path, rules, cols, year=year, fill_dims=["Cause"]
        )
        if (
            request.get("CauseSource") != CAUSE_SOURCE
            or request.get("CauseParentFirstItem") != TOTAL_LABEL
        ):
            raise ValueError(
                f"{path.name}: not the ACSC list: {request.get('CauseSource')}"
            )
        copies = value_copies(path, request)
        _add(checks, f"value_copies_{copies}", 1)
        check_counts(frame, n, path.name)
        check_summary_rows(frame, n, [n, pct], path.name, checks)
        if breakdown == "race-eth":
            _add(
                checks,
                "race_eth_identities",
                rt.check_race_eth_identities(
                    frame.filter(~pl.col("is_summary")), [rt.GEO, "Cause"], n, path.name
                ),
            )
        if breakdown == "payer":
            check_payers_add_up(frame, [rt.GEO, "Cause"], n, path.name, checks)
        counts.acsc_rows += frame.height
        counts.files.append(
            (f"{year}/{path.name}", breakdown, frame.height, list(cols))
        )
        counts.summary_rows += int(frame["is_summary"].sum())
        frames.append(
            frame.filter(~pl.col("is_summary")).drop("is_summary", n + rt.CODE)
        )
    return pl.concat(frames, how="vertical")


def _read_denominator(
    setting: AcscSetting,
    year: int,
    breakdown: str,
    rules,
    checks: dict[str, int],
    counts: YearCounts,
) -> pl.DataFrame:
    """The denominator module's All Causes rows of one breakdown (the one
    response whose request selects it), checked, summaries dropped."""
    d = setting.total_col
    cols = {setting.measure: d}
    frames = []
    module = setting.denominator_module
    for path in rt.response_files(
        setting.denominator_dir, module, year, breakdown, DENOMINATOR_SLUG
    ):
        request = _request(path)
        if DENOMINATOR_TOTAL not in request.get("CauseTypes", []):
            continue
        if request.get("CauseSource") != DENOMINATOR_SOURCE:
            raise ValueError(f"{path.name}: CauseSource {request.get('CauseSource')}")
        frame, _ = rt.decode_file(path, rules, cols, year=year, fill_dims=["Cause"])
        frame = frame.filter(pl.col("Cause") == DENOMINATOR_TOTAL).drop("Cause")
        check_counts(frame, d, path.name)
        check_summary_rows(frame, d, [d], path.name, checks)
        if breakdown == "race-eth":
            _add(
                checks,
                "denominator_race_eth_identities",
                rt.check_race_eth_identities(
                    frame.filter(~pl.col("is_summary")), [rt.GEO], d, path.name
                ),
            )
        if breakdown == "payer":
            check_payers_add_up(frame, [rt.GEO], d, path.name, checks)
        counts.denominator_rows += frame.height
        counts.files.append(
            (
                f"{year}/{path.name}",
                f"denominator {breakdown}",
                frame.height,
                list(cols),
            )
        )
        frames.append(
            frame.filter(~pl.col("is_summary")).drop("is_summary", d + rt.CODE)
        )
    if len(frames) != 1:
        raise ValueError(
            f"{module} {year} {breakdown}: {len(frames)} responses select "
            f"{DENOMINATOR_TOTAL!r}, not 1"
        )
    return frames[0]


def _platform_rows(frame: pl.DataFrame, breakdown: str) -> pl.DataFrame:
    """``demographic`` and ``payer`` for one breakdown's rows, the
    breakdown's own total kept (as ``all``) for the cross-check."""
    if breakdown == "none":
        return frame.with_columns(
            pl.lit("all").alias("demographic"), pl.lit("all").alias(PAYER_COL)
        )
    if breakdown == "sex":
        return rt.sex_rows(frame).with_columns(pl.lit("all").alias(PAYER_COL))
    if breakdown == "race-eth":
        return rt.race_eth_rows(frame).with_columns(pl.lit("all").alias(PAYER_COL))
    if breakdown == "payer":
        unknown = sorted(set(frame[pay.PAYER_DIM].unique()) - set(pay.PAYER_CODES))
        if unknown:
            raise ValueError(f"payer labels not in PAYER_CODES: {unknown}")
        return frame.with_columns(
            pl.col(pay.PAYER_DIM).replace_strict(pay.PAYER_CODES).alias(PAYER_COL),
            pl.lit("all").alias("demographic"),
        ).drop(pay.PAYER_DIM)
    raise ValueError(f"unknown breakdown {breakdown}")


def _record_categoricals(
    manifest: TransformManifest, frame: pl.DataFrame, breakdown: str
) -> None:
    """The effective demographic slice (transform-topic 4.3a) and the payer
    map, on the bronze labels this breakdown read."""
    if breakdown == "race-eth":
        labels = sorted(set(rt.RACE_ETH_LABELS.values()) | {rt.RACE_UNKNOWN_LABEL})
    elif breakdown == "sex":
        labels = [rt.LIST_TOTALS["Sex"][0], *rt.SEX_LABELS]
    elif breakdown == "payer":
        bronze = frame[pay.PAYER_DIM]
        manifest.record_categorical(
            PAYER_COL, pay.PAYER_CODES, bronze, bronze.replace_strict(pay.PAYER_CODES)
        )
        return
    else:
        return
    slice_ = {lab: DEMOGRAPHIC_ALIASES[lab.upper()] for lab in labels}
    bronze = pl.Series(labels)
    manifest.record_categorical(
        "demographic", slice_, bronze, bronze.replace_strict(slice_)
    )


def check_ethnicity_unrecorded(
    setting: AcscSetting, year: int, rules, checks: dict[str, int]
) -> int:
    """Stop unless OASIS recorded no ethnicity for any ACSC stay of ``year``
    (decision 8).

    Reads the race x ethnicity response that selects the ACSC total (found
    from the request; the others are not decoded) and requires, in Georgia
    and every county, the All Races row's Hispanic and Not Hispanic counts to
    be 0 and its Unknown count to equal All Ethnicities. Returns the year's
    race x ethnicity responses (none read into gold).
    """
    files = rt.response_files(ACSC_DIR, MODULE, year, "race-eth", SLUG)
    n = setting.count_col
    parts = []
    for path in files:
        if TOTAL_LABEL not in _request(path).get("CauseTypes", []):
            continue
        frame, _ = rt.decode_file(
            path, rules, {setting.measure: n}, year=year, fill_dims=["Cause"]
        )
        rows = frame.filter(
            (pl.col("Race") == rt.LIST_TOTALS["Race"][0])
            & (pl.col("Cause") == TOTAL_LABEL)
            & (pl.col(rt.GEO) != rt.COUNTY_SUMMARY)
        )
        parts.append(rows.select(rt.GEO, "Ethnicity", n))
    if not parts:
        raise ValueError(f"{year}: no race x ethnicity response selects the ACSC total")
    wide = pl.concat(parts).pivot(on="Ethnicity", index=rt.GEO, values=n)
    bad = wide.filter(
        (pl.col("Hispanic") != 0)
        | (pl.col("Not Hispanic") != 0)
        | (pl.col("Unknown") != pl.col("All Ethnicities"))
    )
    if bad.height or wide.height != 160:
        raise ValueError(
            f"{year}: OASIS records ethnicity for some ACSC {setting.event} "
            f"({bad.height} of {wide.height} places): race groups may start "
            f"before {setting.race_from}; revisit race_from and the prose. "
            f"{bad.head(5)}"
        )
    _add(checks, "ethnicity_unrecorded_places", wide.height)
    return len(files)


# =============================================================================
# The percent (decisions 2-4)
# =============================================================================


def check_percent(
    frame: pl.DataFrame, setting: AcscSetting, where: str
) -> tuple[pl.DataFrame, Counter, int, int]:
    """Prove OASIS's percent and finish it as a proportion.

    On rows with a published percent (code ``None``): count <=
    denominator, and percent = 100 x count / denominator
    wherever the denominator is above 0 (stop otherwise). Codes: only
    ``-5``, exactly on 1-4 events. A denominator of 0 must carry no events
    and a percent of 0 (OASIS's zero display): NULL (decision 4). Returns the
    frame (percent / 100), the codes, the masked cells and the percents
    proved.
    """
    n, d, pct = setting.count_col, setting.total_col, setting.pct_col
    code = pl.col(pct + PCT_CODE)
    over = frame.filter(pl.col(d).is_null() | (pl.col(n) > pl.col(d)))
    if over.height:
        raise ValueError(f"{where}: count above (or no) denominator: {over.head(5)}")
    codes = Counter(
        {
            int(k): int(v)
            for k, v in frame[pct + PCT_CODE].drop_nulls().value_counts().iter_rows()
        }
    )
    if set(codes) - {-5}:
        raise ValueError(
            f"{where}: percent codes {dict(codes)}: word them in the prose"
        )
    mismatch = frame.filter(
        (code.is_not_null() & ~pl.col(n).is_between(1, 4))
        | (code.is_null() & pl.col(n).is_between(1, 4))
    )
    if mismatch.height:
        raise ValueError(f"{where}: -5 is not exactly 1-4 events: {mismatch.head(5)}")
    zero = pl.col(d) == 0
    odd = frame.filter(
        zero & ((pl.col(n) != 0) | (pl.col(pct).is_not_null() & (pl.col(pct) != 0)))
    )
    if odd.height:
        raise ValueError(
            f"{where}: no {setting.event} but events or a percent: {odd.head(5)}"
        )
    proof = frame.filter(pl.col(pct).is_not_null() & (pl.col(d) > 0))
    calc = pl.col(n) * 100.0 / pl.col(d)
    bad = proof.filter(
        (calc - pl.col(pct)).abs() > 1e-9 * pl.max_horizontal(1.0, pl.col(pct))
    )
    if bad.height:
        raise ValueError(
            f"{where}: the percent is not 100 x {n} / {d} on {bad.height} rows "
            f"(the denominator is not this module's All Causes?): {bad.head(5)}"
        )
    masked = frame.filter(zero & pl.col(pct).is_not_null()).height
    frame = frame.with_columns(
        pl.when(zero).then(None).otherwise(pl.col(pct) / 100.0).alias(pct)
    ).drop(pct + PCT_CODE)
    return frame, codes, masked, proof.height


def check_ses_percents(
    setting: AcscSetting,
    year: int,
    rules,
    den_rules,
    checks: dict[str, int],
    counts: YearCounts,
) -> None:
    """Prove OASIS's SES percents divide by each SES group's own stays
    (decision 7), then leave them in bronze. Notes the rows proved and the
    groups' share check; records the rows as not served."""
    a = _read_acsc(setting, year, SES_BREAKDOWN, rules, checks, counts)
    t = _read_denominator(setting, year, SES_BREAKDOWN, den_rules, checks, counts)
    # The SES list's own total repeats the none request: checked below by
    # the percent proof on its All row, which divides by All Causes.
    frame = a.join(t, on=[rt.GEO, SES_DIM], how="left").with_columns(
        pl.lit("ses").alias("demographic")
    )
    _, codes, masked, proved = check_percent(frame, setting, f"{year} ses")
    counts.ses_rows += a.height
    _add(checks, "ses_percent_reproduced_rows", proved)
    _add(checks, "ses_percent_zero_denominator_rows", masked)
    _add(checks, "ses_percent_withheld_rows", codes.get(-5, 0))


# =============================================================================
# One year
# =============================================================================


def _residual(
    frame: pl.DataFrame, group: list[str], cols: list[str], where: str
) -> pl.DataFrame:
    """``race_unknown`` rows: ``all`` minus the seven race groups for each of
    ``cols`` (decision 9), NULL wherever a part is missing or NULL."""
    parts = frame.filter(pl.col("demographic").is_in(["all", *rt.KNOWN_RACE_GROUPS]))
    resid = parts.group_by(group).agg(
        [
            pl.when(
                pl.col(c).is_null().any() | (pl.len() != 1 + len(rt.KNOWN_RACE_GROUPS))
            )
            .then(None)
            .otherwise(
                pl.col(c).filter(pl.col("demographic") == "all").sum()
                - pl.col(c).filter(pl.col("demographic") != "all").sum()
            )
            .alias(c)
            for c in cols
        ]
    )
    negative = resid.filter(pl.any_horizontal([pl.col(c) < 0 for c in cols]))
    if (
        negative.height
        or resid.select(
            pl.any_horizontal([pl.col(c).is_null() for c in cols]).any()
        ).item()
    ):
        raise ValueError(
            f"{where}: race groups exceed (or miss) all: {negative.head(5)}"
        )
    return resid.with_columns(
        pl.lit(rt.RACE_UNKNOWN).alias("demographic"), pl.lit("all").alias(PAYER_COL)
    )


def _read_breakdown(
    setting: AcscSetting,
    year: int,
    breakdown: str,
    manifest: TransformManifest,
    rules,
    den_rules,
    checks: dict[str, int],
    counts: YearCounts,
) -> tuple[pl.DataFrame, pl.DataFrame, tuple[pl.DataFrame, pl.DataFrame] | None]:
    """One breakdown's ACSC rows (``Geography``, ``Cause``, ``demographic``,
    ``payer``, count, percent and its code) and its denominators
    (``Geography``, ``demographic``, ``payer``, denominator), both modules'
    responses checked, the breakdown's own total row still in; for race x
    ethnicity also OASIS's unknown-ethnicity cells of both modules
    (:func:`_unknown_ethnicity_cells`), else None."""
    n, d, pct = setting.count_col, setting.total_col, setting.pct_col
    raw = _read_acsc(setting, year, breakdown, rules, checks, counts)
    _record_categoricals(manifest, raw, breakdown)
    acsc = _platform_rows(raw, breakdown)
    raw_den = _read_denominator(setting, year, breakdown, den_rules, checks, counts)
    den = _platform_rows(raw_den, breakdown)
    unknown = None
    if breakdown == "race-eth":
        counts.unused_race_eth_rows += raw.height - acsc.height
        unknown = (
            _unknown_ethnicity_cells(
                raw, [rt.GEO, "Cause"], [n, pct, pct + PCT_CODE], n, f"{year} acsc"
            ),
            _unknown_ethnicity_cells(
                raw_den, [rt.GEO], [d], d, f"{year} {setting.denominator_module}"
            ),
        )
    return (
        acsc.select(rt.GEO, "Cause", "demographic", PAYER_COL, n, pct, pct + PCT_CODE),
        den.select(rt.GEO, "demographic", PAYER_COL, d),
        unknown,
    )


def _unknown_ethnicity_cells(
    raw: pl.DataFrame, keys: list[str], cols: list[str], count: str, where: str
) -> pl.DataFrame:
    """OASIS's All Races x Unknown ethnicity cells of one race x ethnicity
    frame (summaries dropped), after proving its Unknown race x Not Hispanic
    cells are all 0 (decision 9: then ``race_unknown`` is that cell)."""
    nh_unknown = raw.filter(
        (pl.col("Race") == "Unknown") & (pl.col("Ethnicity") == "Not Hispanic")
    )
    if not nh_unknown.height or nh_unknown.filter(pl.col(count) != 0).height:
        raise ValueError(
            f"{where}: non-Hispanic events of unknown race exist, so race_unknown "
            "is not OASIS's unknown-ethnicity cell; revisit decision 9"
        )
    return raw.filter(
        (pl.col("Race") == rt.LIST_TOTALS["Race"][0])
        & (pl.col("Ethnicity") == "Unknown")
    ).select(*keys, *cols)


def _drop_breakdown_total(
    setting: AcscSetting,
    label: str,
    parts: tuple[pl.DataFrame, pl.DataFrame],
    none: tuple[pl.DataFrame, pl.DataFrame],
    checks: dict[str, int],
    counts: YearCounts,
) -> tuple[pl.DataFrame, pl.DataFrame]:
    """A breakdown's own total row (All Sexes, All Races x All Ethnicities,
    All Payors) proved equal to the ``none`` request, in both modules, then
    dropped (decision 6)."""
    n, d, pct = setting.count_col, setting.total_col, setting.pct_col
    acsc, den = parts
    total = (pl.col("demographic") == "all") & (pl.col(PAYER_COL) == "all")
    dup = acsc.filter(total)
    on = [rt.GEO, "Cause"]
    _add(
        checks,
        f"{label}_all_equals_none",
        _require_equal(
            dup.select(*on, n, pct),
            none[0].select(*on, n, pct),
            on,
            [n, pct],
            f"{label} total vs none",
        ),
    )
    _add(
        checks,
        f"denominator_{label}_all_equals_none",
        _require_equal(
            den.filter(total).select(rt.GEO, d),
            none[1].select(rt.GEO, d),
            [rt.GEO],
            [d],
            f"{label} denominator total vs none",
        ),
    )
    counts.duplicate_total_rows += dup.height
    return acsc.filter(~total), den.filter(~total)


def _map_conditions(frame: pl.DataFrame, manifest: TransformManifest, year: int):
    """``Cause`` -> ``condition``: every label of the list present, no other."""
    seen = set(frame["Cause"].unique())
    if seen != set(CONDITION_CODES):
        raise ValueError(
            f"{year}: conditions not in the map {sorted(seen - set(CONDITION_CODES))}, "
            f"missing {sorted(set(CONDITION_CODES) - seen)}"
        )
    frame = frame.with_columns(
        pl.col("Cause").replace_strict(CONDITION_CODES).alias(CONDITION_COL)
    )
    manifest.record_categorical(
        CONDITION_COL, CONDITION_CODES, frame["Cause"], frame[CONDITION_COL]
    )
    return frame.drop("Cause")


def _add_race_unknown(
    setting: AcscSetting,
    frame: pl.DataFrame,
    den: pl.DataFrame,
    unknown: tuple[pl.DataFrame, pl.DataFrame],
    year: int,
    checks: dict[str, int],
) -> tuple[pl.DataFrame, pl.DataFrame, int]:
    """Append ``race_unknown`` to the ACSC rows and to the denominators
    (decision 9): the residual counts, each proved equal to OASIS's
    unknown-ethnicity cell (``unknown``, from :func:`_read_breakdown`), with
    that cell's published percent and code. Returns both frames and the
    ACSC rows added."""
    n, d, pct = setting.count_col, setting.total_col, setting.pct_col
    code = pct + PCT_CODE
    cells = unknown[0].with_columns(
        pl.col("Cause").replace_strict(CONDITION_CODES).alias(CONDITION_COL)
    )
    resid = _residual(
        frame.filter(pl.col(PAYER_COL) == "all"),
        [rt.GEO, CONDITION_COL],
        [n],
        f"{year} {n}",
    ).join(
        cells.select(rt.GEO, CONDITION_COL, pl.col(n).alias("_cell"), pct, code),
        on=[rt.GEO, CONDITION_COL],
        how="left",
    )
    den_resid = _residual(
        den.filter(pl.col(PAYER_COL) == "all"), [rt.GEO], [d], f"{year} {d}"
    ).join(unknown[1].select(rt.GEO, pl.col(d).alias("_cell")), on=rt.GEO, how="left")
    for part, col, cell_rows in (
        (resid, n, cells.height),
        (den_resid, d, unknown[1].height),
    ):
        bad = part.filter(pl.col("_cell").is_null() | (pl.col(col) != pl.col("_cell")))
        if bad.height or part.height != cell_rows:
            raise ValueError(
                f"{year}: race_unknown {col} is not OASIS's unknown-ethnicity "
                f"cell on {bad.height} rows: {bad.head(5)}"
            )
        _add(checks, f"race_unknown_equals_unknown_ethnicity_cell_{col}", part.height)
    resid, den_resid = resid.drop("_cell"), den_resid.drop("_cell")
    return (
        pl.concat([frame, resid.select(frame.columns)], how="vertical_relaxed"),
        pl.concat([den, den_resid.select(den.columns)], how="vertical_relaxed"),
        resid.height,
    )


def build_year(
    setting: AcscSetting,
    year: int,
    manifest: TransformManifest,
    rules,
    den_rules,
    checks: dict[str, int],
    drop: Sequence[hosp.DropRule] = (),
) -> tuple[pl.DataFrame, YearCounts]:
    """One year's rows at the platform grain (``Geography`` still a name).

    Columns: ``Geography``, ``demographic``, ``payer``, ``condition``, the
    percent (a proportion), the count and the denominator. Per breakdown
    (race x ethnicity from ``race_from``; before it
    :func:`check_ethnicity_unrecorded`), the ACSC and denominator responses
    are read and checked (:func:`_read_breakdown`) and the breakdown's own
    total row is proved equal to the ``none`` request and dropped; then the
    condition map, the ``race_unknown`` residuals, the denominator join, the
    year's ``drop`` rules (decision 10; before the percent's no-events mask,
    so the mask counts served rows only) and :func:`check_percent`. The SES
    rows are proved and left out (:func:`check_ses_percents`).
    """
    counts = YearCounts()
    pct = setting.pct_col
    keys = [rt.GEO, "demographic", PAYER_COL]
    acsc_parts, den_parts = [], []
    none = unknown = None
    for breakdown in BREAKDOWNS:
        if breakdown == "race-eth" and year < setting.race_from:
            counts.race_eth_not_read = check_ethnicity_unrecorded(
                setting, year, rules, checks
            )
            continue
        *parts, cells = _read_breakdown(
            setting, year, breakdown, manifest, rules, den_rules, checks, counts
        )
        unknown = cells if cells is not None else unknown
        if none is None:  # "none" is read first (BREAKDOWNS)
            none = parts
        else:
            label = f"{year} {breakdown}"
            parts = _drop_breakdown_total(setting, label, parts, none, checks, counts)
        acsc_parts.append(parts[0])
        den_parts.append(parts[1])
    check_ses_percents(setting, year, rules, den_rules, checks, counts)

    frame = _map_conditions(pl.concat(acsc_parts, how="vertical"), manifest, year)
    den = pl.concat(den_parts, how="vertical")
    if year >= setting.race_from:
        frame, den, counts.race_unknown_rows = _add_race_unknown(
            setting, frame, den, unknown, year, checks
        )
    dup_keys = den.select(keys).is_duplicated().sum()
    if dup_keys:
        raise ValueError(f"{year}: {dup_keys} duplicate denominator keys")
    frame = frame.join(den, on=keys, how="left")
    frame, _ = hosp.drop_rules(frame, drop, manifest, year=year, rates=[pct])
    frame, counts.pct_codes, counts.no_events_masked, proved = check_percent(
        frame, setting, str(year)
    )
    _add(checks, "percent_reproduced_rows", proved)
    if counts.no_events_masked:
        manifest.record_masked(
            pct, counts.no_events_masked, NO_EVENTS_REASON, years=[year]
        )
    return frame, counts


def record_year(
    manifest: TransformManifest,
    setting: AcscSetting,
    year: int,
    counts: YearCounts,
    skipped: int,
) -> None:
    """Row accounting: ACSC rows read, every one not carried to gold named;
    the denominator module's All Causes rows and the SES rows in notes."""
    manifest.record_bronze(year, counts.acsc_rows)
    for name, era, rows, columns in counts.files:
        manifest.record_file(Path(name), year, era, rows, columns)
    manifest.record_filtered(
        year, counts.summary_rows, "oasis_summary_rows_cross_check_only"
    )
    manifest.record_filtered(
        year,
        counts.unused_race_eth_rows,
        "oasis_race_eth_cells_not_a_platform_group (race-only groups including "
        "Hispanic people, ethnicity-only and unknown cells; the unknown cells are "
        "counted in race_unknown)",
    )
    manifest.record_filtered(
        year,
        counts.duplicate_total_rows,
        "sex_race_eth_and_payer_all_rows_duplicate_the_none_request (cross-checked)",
    )
    manifest.record_filtered(
        year,
        counts.ses_rows,
        "ses_rows_not_served (percents proved valid; await an SES demographic "
        "category, Shane's decision)",
    )
    manifest.record_filtered(year, skipped, "not_georgia_or_a_county")
    notes = manifest.notes
    notes.setdefault("denominator_rows_read", {})[str(year)] = counts.denominator_rows
    notes.setdefault("derived_rows", {})[str(year)] = {
        rt.RACE_UNKNOWN: counts.race_unknown_rows
    }
    notes.setdefault("source_nulls", {}).setdefault(setting.pct_col, {})[str(year)] = {
        str(k): v for k, v in sorted(counts.pct_codes.items())
    }
    if counts.race_eth_not_read:
        notes.setdefault("race_eth_responses_not_read", {})[str(year)] = (
            counts.race_eth_not_read
        )


def finish_year(setting: AcscSetting, frame: pl.DataFrame) -> pl.DataFrame:
    """One year's rows (geography attached, ``year`` set) as gold: counts
    cast, the gold layout, the collision guard, the dedup and geography
    nulling. Every key includes ``year``, so per-year checks are full
    checks. Dedup tie-break: a no-op by construction (each key is built
    once); were a key repeated, the row with the larger count would be kept."""
    frame = frame.with_columns(
        pl.col(setting.count_col).cast(pl.Int64),
        pl.col(setting.total_col).cast(pl.Int64),
    )
    columns = setting.standard_columns
    (frame,) = harmonize_columns([frame.select(columns)], columns, setting.target_types)
    assert_no_natural_key_collisions(
        frame, natural_keys=setting.natural_keys, metric_cols=setting.metric_columns
    )
    frame = deduplicate_by_levels(frame, setting.dedup_keys, sort_col=setting.count_col)
    return null_aggregate_geography(
        frame,
        detail_level_col="detail_level",
        geography_rules=HEALTH_DOMAIN_CONFIG["detail_level_geography_rules"],
    )


def build_gold(
    setting: AcscSetting, years: Sequence[int], manifest: TransformManifest
) -> pl.DataFrame:
    """Every year read, checked and finished before the next is read (one
    response in memory at a time). Notes ``summary_row_checks`` (every
    cross-check's rows, the value copies and the SES proof) and
    ``race_eth_not_read_before_ethnicity_recorded``."""
    rules = rt.page_rules(ACSC_DIR, MODULE)
    den_rules = rt.page_rules(setting.denominator_dir, setting.denominator_module)
    fips = rt.county_fips_map(ACSC_DIR)
    drop = setting.drop_rules(years)
    checks: dict[str, int] = {}
    parts = []
    for year in years:
        frame, counts = build_year(
            setting, year, manifest, rules, den_rules, checks, drop
        )
        frame, skipped = rt.attach_geography(frame, fips)
        frame = frame.with_columns(pl.lit(year, dtype=pl.Int32).alias("year"))
        record_year(manifest, setting, year, counts, skipped)
        part = finish_year(setting, frame)
        expected = setting.rows_in(year, drop)
        if part.height != expected:
            raise ValueError(
                f"{year}: {part.height:,} gold rows, expected {expected:,}"
            )
        logger.info(
            f"{year}: {part.height:,} rows from {len(counts.files)} responses "
            f"({counts.acsc_rows:,} ACSC rows, {counts.denominator_rows:,} "
            "denominator rows)"
        )
        parts.append(part)
        del frame, part
        gc.collect()
    manifest.add_note("summary_row_checks", checks)
    manifest.add_note(
        "race_eth_not_read_before_ethnicity_recorded",
        {
            "reason": (
                "OASIS recorded no ethnicity for any ACSC stay or visit of these "
                "years (check_ethnicity_unrecorded: every place's All Races x "
                "Hispanic and Not Hispanic counts are 0 on the ACSC total), so "
                "the platform race groups do not exist; the years carry all, "
                "male, female and the payers"
            ),
            "race_eth_responses_by_year": manifest.notes.pop(
                "race_eth_responses_not_read", {}
            ),
        },
    )
    gold = pl.concat(parts, how="vertical", rechunk=False)
    for column in (CONDITION_COL, PAYER_COL):
        hosp.prune_gold_values(manifest, column, gold)
    manifest.add_note(
        "rows_dropped_rules",
        [{"column": r.column, "value": r.value, "years": r.span} for r in drop],
    )
    return gold


def export_by_year(
    gold: pl.DataFrame, gold_dir: Path, setting: AcscSetting, years: Sequence[int]
) -> None:
    """``export_to_parquet`` one year at a time (it sorts a full copy)."""
    for year in years:
        export_to_parquet(
            gold.filter(pl.col("year") == year),
            gold_dir,
            setting.standard_columns,
            detail_level_files=HEALTH_DETAIL_LEVEL_FILES,
        )


def percent_codes(manifest: TransformManifest, setting: AcscSetting) -> dict[str, int]:
    """OASIS's percent codes over all years (from the manifest's
    ``source_nulls``): ``{"-5": rows}``."""
    total: dict[str, int] = {}
    for codes in manifest.notes["source_nulls"][setting.pct_col].values():
        for code, n in codes.items():
            total[code] = total.get(code, 0) + n
    return total


def no_events_masked(manifest: TransformManifest, setting: AcscSetting) -> int:
    """Cells NULLed by decision 4 (from the manifest's events)."""
    return sum(
        int(e["count"])
        for e in manifest.masked_values
        if e["reason"] == NO_EVENTS_REASON and e["column"] == setting.pct_col
    )


# =============================================================================
# Pins and facts
# =============================================================================


def state_pin(
    year: int,
    demographic: str = "all",
    payer: str = "all",
    condition: str = "all",
    **values,
) -> dict:
    """A pin on Georgia's row for :func:`assert_pins`."""
    return {
        "county_fips": None,
        "year": year,
        "demographic": demographic,
        PAYER_COL: payer,
        CONDITION_COL: condition,
    } | values


def county_pin(fips: str, year: int, condition: str = "all", **values) -> dict:
    return state_pin(year, condition=condition, **values) | {"county_fips": fips}


def assert_pins(gold: pl.DataFrame, pins: Sequence[dict], setting: AcscSetting) -> None:
    """Stop unless each pinned row has its documented values: counts
    exactly, the percent (a proportion) rounded to 4 decimals (OASIS's
    percent to 2), None for NULL."""
    keys = ("year", "demographic", PAYER_COL, CONDITION_COL)
    for pin in pins:
        cond = pl.lit(True)
        for k in keys:
            cond = cond & (pl.col(k) == pin[k])
        fips = pin["county_fips"]
        cond = cond & (
            pl.col("county_fips").is_null()
            if fips is None
            else pl.col("county_fips") == fips
        )
        rows = gold.filter(cond)
        if rows.height != 1:
            raise ValueError(f"pin {pin}: {rows.height} rows")
        row = rows.row(0, named=True)
        for col, want in pin.items():
            if col in keys or col == "county_fips":
                continue
            got = row[col]
            if col == setting.pct_col and got is not None:
                got = round(got, 4)
            if got != want:
                raise ValueError(f"pin {pin}: {col} is {got}, documented {want}")


def ethnicity_facts(gold: pl.DataFrame, setting: AcscSetting) -> dict:
    """Unknown-ethnicity shares of the ACSC total from ``race_from``:
    ``race_unknown`` / ``all`` for Georgia per year, and the largest county
    share (counties with at least 100 ACSC events in the year)."""
    n = setting.count_col
    rows = gold.filter(
        (pl.col("year") >= setting.race_from)
        & (pl.col(CONDITION_COL) == "all")
        & (pl.col(PAYER_COL) == "all")
        & pl.col("demographic").is_in(["all", rt.RACE_UNKNOWN])
    )
    wide = rows.pivot(
        on="demographic", index=["year", "county_fips"], values=n
    ).with_columns(share=pl.col(rt.RACE_UNKNOWN) / pl.col("all"))
    state = wide.filter(pl.col("county_fips").is_null()).sort("year")
    counties = wide.filter(pl.col("county_fips").is_not_null() & (pl.col("all") >= 100))
    worst = counties.sort(
        ["share", "year", "county_fips"], descending=[True, False, False]
    ).row(0, named=True)
    shares = dict(state.select("year", "share").iter_rows())
    return {
        "georgia_unknown_share_by_year": {
            str(y): round(s, 6) for y, s in shares.items()
        },
        "georgia_unknown_share_min": round(min(shares.values()), 6),
        "georgia_unknown_share_max": round(max(shares.values()), 6),
        "county_unknown_share_max": {
            "year": worst["year"],
            "county_fips": worst["county_fips"],
            "share": round(worst["share"], 6),
            "all": worst["all"],
        },
    }


# =============================================================================
# Contract pieces
# =============================================================================


def condition_description(setting: AcscSetting) -> str:
    """The ``condition`` column description: every value with its codes."""

    def _value(code: str) -> str:
        return f"{code} ({CONDITION_GLOSS[code]})"

    groups = "; ".join(
        f"{g} contains {', '.join(_value(c) for c in listed)}"
        for g, listed in setting.groups.items()
    )
    return (
        f"OASIS's ambulatory care sensitive condition of the {setting.event[:-1]}: "
        f"all (every ACSC {setting.event[:-1]}, OASIS's Total Ambulatory Care "
        f"Sensitive Conditions), the {len(GROUPS)} groups and the "
        f"{len(setting.conditions)} conditions in them. {groups}. Codes are "
        "ICD-10-CM, ICD-9-CM before "
        "October 2015 in brackets, by principal diagnosis unless noted. A "
        f"{setting.event[:-1]} counts in one condition at most (OASIS reports the "
        "first one found), so each group is exactly the sum of its conditions and "
        "the three groups add up to all; never sum across groups and conditions "
        f"together. Definitions: {DEFINITIONS_URL}."
    )


def condition_column(setting: AcscSetting) -> dict:
    return {
        "name": CONDITION_COL,
        "type": "string",
        "nullable": False,
        "example": "asthma",
        # 30-32 values: above the emitter's 20-value inference, so authored
        # (it declares the `all` total consumers pin).
        "validValues": setting.condition_values,
        "short_description": "Preventable condition (OASIS ACSC list, nested)",
        "description": condition_description(setting),
    }


def demographic_column(setting: AcscSetting) -> dict:
    return {
        "name": "demographic",
        "type": "string",
        "nullable": False,
        "example": "all",
        "description": (
            "The group: all; gender male and female; and from "
            f"{setting.race_from} (OASIS's hospital data has no ethnicity before) "
            "the race groups hispanic (any race) and non-Hispanic white, black, "
            "asian, native_american (American Indian or Alaska Native), "
            "pacific_islander (Native Hawaiian or Other Pacific Islander) and "
            "multiracial, plus race_unknown (all minus those seven, which in "
            f"every row is OASIS's own group of {setting.event} of unknown "
            f"ethnicity: OASIS records no non-Hispanic {setting.event[:-1]} of "
            "unknown race). "
            f"{hosp.RACE_ADD_UP_CLAUSE}, as do male and female. Rows with a "
            "payer other than all have demographic all (OASIS's breakdowns are "
            "never crossed). Where race or ethnicity is unknown for more than "
            f"20% of a county-year's {setting.event} (all causes), the race "
            "groups' counts and percents are NULL (limitations)."
        ),
    }


def payer_column(setting: AcscSetting) -> dict:
    """``_payer``'s payer list and glosses, with this module's one-way rule."""
    return {
        "name": PAYER_COL,
        "type": "string",
        "nullable": False,
        "example": "all",
        "validValues": pay.PAYER_VALUES,
        "short_description": "Primary payer (Medicaid, Medicare, private, ...)",
        "description": (
            pay.payer_description(
                f"the hospital recorded for the {setting.event[:-1]}",
                PAYER_DEFINITIONS_URL,
            )
            + " Payer rows exist only for demographic all, and every demographic "
            "row has payer all (OASIS's breakdowns are never crossed). A payer's "
            f"percent divides by that payer's own {setting.event}."
        ),
    }


def percent_column(
    setting: AcscSetting,
    *,
    label: str,
    codes: Mapping[str, int],
    masked: int,
    example: str,
    race_mask: Mapping | None = None,
) -> dict:
    """The key metric. ``codes``: OASIS's percent codes over all years
    (``{"-5": rows}``); ``masked``: decision 4's cells; ``example``: a
    sentence quoting pinned figures; ``race_mask``: decision 11's figures
    (``_hospital.mask_unknown_race``)."""
    race = " " + race_mask_null_meaning(race_mask, setting.event) if race_mask else ""
    n, d = setting.count_col, setting.total_col
    ev = setting.event
    return {
        "name": setting.pct_col,
        "type": "float64",
        "unit": "proportion",
        "key_metric": True,
        "label": label,
        "short_description": (
            f"Share of all hospital {ev} that are for a preventable condition"
        ),
        "null_meaning": (
            f"OASIS withholds the percent on 1-4 {ev} (code -5, "
            f"{codes.get('-5', 0):,} rows over all years); and where "
            f"the group had no {ev} at all in the place ({d} 0), OASIS shows 0 "
            f"but a percent of nothing is undefined (our mask, {masked:,} rows). "
            f"Never recompute a withheld percent from the counts.{race}"
        ),
        "description": (
            f"OASIS's percent of the group's {ev} that are for the condition, as a "
            f"proportion: {n} / {d}, every {ev[:-1]} of the place, year and group "
            "(all causes) in the denominator, the same group in both (a payer's "
            f"percent divides by that payer's {ev}). It measures how much of the "
            f"group's hospital use is preventable, not how many residents are "
            f"hospitalized: there is no population rate. Combine places, years or "
            f"groups within one condition as SUM({n}) / SUM({d}), never an "
            f"average of percents. {RACE_POOL_SENTENCE} {example}"
        ),
    }


def race_mask_null_meaning(race_mask: Mapping, event: str) -> str:
    """``_hospital.race_mask_null_meaning`` for an ACSC topic: no population
    column, both counts and the percent NULL, the payer rows kept."""
    return hosp.race_mask_null_meaning(
        race_mask,
        event,
        kept=(
            "both counts and the percent are NULL there, and the all, sex, payer "
            "and race_unknown rows are kept"
        ),
    )


# The SUM/SUM sentence's race clause (decision 11): both counts are NULL on a
# masked race row, so a pool over counties leaves it out whole.
RACE_POOL_SENTENCE = (
    "The race mask NULLs both counts of a race group in the county-years it "
    "covers (not Georgia's), so a race group pooled over counties leaves those "
    "county-years out and is not Georgia's figure; use Georgia's own row."
)


def _count_nulls(setting: AcscSetting, race_mask: Mapping | None) -> dict:
    """``nullable``/``null_meaning`` of a count: NULL only by decision 11."""
    if not race_mask:
        return {"nullable": False}
    return {"null_meaning": race_mask_null_meaning(race_mask, setting.event)}


def count_column(
    setting: AcscSetting, what: str, race_mask: Mapping | None = None
) -> dict:
    """The numerator. ``what``: one sentence on what an event is;
    ``race_mask``: decision 11's figures."""
    ev = setting.event
    published = (
        "OASIS publishes every count, however small; NULL only by the race mask"
        if race_mask
        else "OASIS publishes every count, however small; never NULL"
    )
    return {
        "name": setting.count_col,
        "type": "int64",
        "unit": "count",
        "metric_component": "numerator",
        **_count_nulls(setting, race_mask),
        "description": (
            f"{what} The {ev} of residents of the place and group for the "
            f"condition (all: every ACSC one). {published}. A group's count "
            "includes its conditions, so never "
            "sum across groups and conditions together. race_unknown is our "
            "subtraction from OASIS's counts."
        ),
    }


def total_column(
    setting: AcscSetting,
    cause_topic: str,
    payer_topic: str,
    race_mask: Mapping | None = None,
) -> dict:
    """The denominator (every event of the place and group, all causes).
    ``cause_topic`` / ``payer_topic``: the gold topics that publish the same
    counts (their ``cause = 'all'`` rows and all-payer counts);
    ``race_mask``: decision 11's figures."""
    ev = setting.event
    return {
        "name": setting.total_col,
        "type": "int64",
        "unit": "count",
        "metric_component": "denominator",
        **_count_nulls(setting, race_mask),
        "description": (
            f"Every {ev[:-1]} of residents of the place and group, all causes: "
            f"OASIS's All Causes count from its {setting.denominator_module} "
            f"module (the same figures as the cause = 'all' rows of {cause_topic} "
            f"and, for payers, {payer_topic}'s all-payer counts), the percent's "
            "denominator, repeated "
            "on every condition row, so never sum it across conditions. "
            "race_unknown is our subtraction (all minus the seven race groups)."
        ),
    }


def condition_non_additive(setting: AcscSetting) -> dict:
    return {
        "column": CONDITION_COL,
        "reason": (
            "Conditions nest: each of the three groups contains its conditions "
            f"and all contains every ACSC {setting.event[:-1]}, so {setting.event} "
            "summed across groups and conditions together count the same "
            f"{setting.event} twice or three times; {setting.total_col} is every "
            f"{setting.event[:-1]} of the place and group, repeated on every "
            "condition row."
        ),
    }


def _group_sums_sql(setting: AcscSetting, count: str) -> str:
    """Per place, year, group and payer: each ACSC group's count and its
    conditions' sum (``n`` rows)."""
    pairs = ", ".join(
        f"('{code}', '{group}')"
        for group, children in setting.groups.items()
        for code in (group, *children)
    )
    return (
        "SELECT year, county_fips, demographic, payer, h.grp, "
        f"SUM(CASE WHEN condition = h.grp THEN {count} END) AS total, "
        f"SUM(CASE WHEN condition <> h.grp THEN {count} END) AS listed, "
        "COUNT(CASE WHEN condition <> h.grp THEN 1 END) AS n "
        f"FROM {{object}} JOIN (VALUES {pairs}) AS h(code, grp) "
        "ON condition = h.code GROUP BY year, county_fips, demographic, payer, h.grp"
    )


def hierarchy_checks(
    setting: AcscSetting, drop: Sequence[hosp.DropRule] = ()
) -> list[dict]:
    """Decision 5 as contract checks: conditions add up to their group, the
    groups to all, exactly, in every place, year, group and payer (every
    condition of the year present: ``drop``, decision 10). Race rows the
    mask NULLs (decision 11) are left out."""
    n = setting.count_col
    groups_in = ", ".join(f"'{g}'" for g in GROUPS)
    sizes = " ".join(
        f"WHEN grp = '{g}' THEN {hosp.present_count_sql(c, drop, CONDITION_COL)}"
        for g, c in setting.groups.items()
    )
    checks = [
        {
            "name": "conditions_add_up_to_their_group",
            "description": (
                "In every place, year, demographic and payer, each group's "
                f"conditions add up to the group's {setting.event} exactly (a "
                f"{setting.event[:-1]} counts in one condition at most)."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM ({_group_sums_sql(setting, n)}) WHERE "
                "total IS NULL "
                f"OR listed IS NULL OR listed <> total OR n <> CASE {sizes} END"
            ),
            "mustBe": 0,
        },
        {
            "name": "groups_add_up_to_all",
            "description": (
                f"The {len(GROUPS)} groups add up to condition = 'all' exactly."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, county_fips, demographic, payer, "
                f"SUM(CASE WHEN condition = 'all' THEN {n} END) AS total, "
                f"SUM(CASE WHEN condition IN ({groups_in}) THEN {n} END) AS grps, "
                f"COUNT(CASE WHEN condition IN ({groups_in}) THEN 1 END) AS k "
                "FROM {object} GROUP BY year, county_fips, demographic, payer) "
                "WHERE total IS NULL OR grps IS NULL OR grps <> total "
                f"OR k <> {len(GROUPS)}"
            ),
            "mustBe": 0,
        },
    ]
    return [hosp.skip_null_rows(c, n) for c in checks]


def _partition(
    name: str,
    setting: AcscSetting,
    parts: Sequence[str],
    column: str,
    where: str,
    *,
    expected: str | None = None,
) -> dict:
    """``column`` of the ``parts`` rows adds up to the ``all`` row's, per
    place, year and condition, on the rows ``where`` selects; ``expected``
    (SQL) is how many parts each group has (default all of them). Groups
    with a NULL part (decision 11's race mask) are left out."""
    in_list = ", ".join(f"'{p}'" for p in parts)
    dim = PAYER_COL if parts[0] in pay.PAYERS else "demographic"
    return {
        "name": name,
        "description": (
            f"{column}: the {dim} values {', '.join(parts)} add up to all "
            "exactly in every place, year and condition."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, county_fips, condition, "
            f"SUM(CASE WHEN {dim} = 'all' THEN {column} END) AS total, "
            f"SUM(CASE WHEN {dim} IN ({in_list}) THEN {column} END) AS parts, "
            f"COUNT(CASE WHEN {dim} IN ({in_list}) THEN 1 END) AS n, "
            f"COUNT(CASE WHEN {dim} IN ({in_list}) AND {column} IS NULL THEN 1 END) "
            "AS masked "
            f"FROM {{object}} WHERE {where} GROUP BY year, county_fips, condition) "
            "WHERE masked = 0 AND (total IS NULL OR parts IS NULL OR total <> parts "
            f"OR n <> {expected or len(parts)})"
        ),
        "mustBe": 0,
    }


def quality_checks(setting: AcscSetting, years: Sequence[int]) -> list[dict]:
    """The checks every ACSC topic shares (decisions 2-11: the hierarchy, the
    partitions, the grid of each year, the dropped rows and the race mask).
    A topic adds its own coding-break checks."""
    n, d, pct = setting.count_col, setting.total_col, setting.pct_col
    ev = setting.event
    race_from = setting.race_from
    early = ", ".join(f"'{g}'" for g in ("all", *rt.SEX_GROUPS))
    races = [*rt.KNOWN_RACE_GROUPS, rt.RACE_UNKNOWN]
    drop = setting.drop_rules(years)
    conditions = hosp.present_count_sql(setting.condition_values, drop, CONDITION_COL)
    payers = hosp.present_count_sql(pay.PAYERS, drop, PAYER_COL)
    checks = [
        {
            "name": "percent_is_count_over_all_causes",
            "description": (
                f"{pct} = {n} / {d} wherever published (OASIS's percent / 100; "
                "the transform proves it on every bronze row)."
            ),
            "dimension": "accuracy",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {pct} IS NOT NULL AND "
                f"({d} IS NULL OR {d} = 0 OR ABS({pct} - {n} * 1.0 / {d}) > 1e-9)"
            ),
            "mustBe": 0,
        },
        {
            "name": f"percent_withheld_on_1_to_4_{ev}",
            "description": f"OASIS withholds the percent on 1-4 {ev}: NULL.",
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {n} BETWEEN 1 AND 4 AND "
                f"{pct} IS NOT NULL"
            ),
            "mustBe": 0,
        },
        {
            "name": "percent_published_otherwise",
            "description": (
                f"Every other row with {ev} in the denominator has the percent "
                "(race_unknown's is OASIS's unknown-ethnicity cell's)."
            ),
            "dimension": "completeness",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {d} > 0 AND ({n} = 0 OR "
                f"{n} >= 5) AND {pct} IS NULL"
            ),
            "mustBe": 0,
        },
        {
            "name": f"no_percent_without_{ev}",
            "description": (
                f"Where the group had no {ev} at all ({d} 0) the percent is NULL "
                "(OASIS shows 0; our mask)."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {d} = 0 AND {pct} IS NOT NULL"
            ),
            "mustBe": 0,
        },
        {
            "name": "count_never_exceeds_all_causes",
            "description": f"{n} <= {d} on every row.",
            "dimension": "consistency",
            "query": f"SELECT COUNT(*) FROM {{object}} WHERE {n} > {d}",
            "mustBe": 0,
        },
        {
            "name": "denominator_same_on_every_condition",
            "description": (
                f"{d} is the place and group's every {ev[:-1]}, the same on every "
                "condition row, with every condition of the year present (NULL "
                "on every condition of a race-masked row)."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, county_fips, demographic, payer, "
                f"COUNT(DISTINCT {d}) AS k, COUNT(*) AS rows_ FROM {{object}} "
                "GROUP BY year, county_fips, demographic, payer) "
                f"WHERE k > 1 OR rows_ <> {conditions}"
            ),
            "mustBe": 0,
        },
        *hierarchy_checks(setting, drop),
        {
            "name": "one_breakdown_per_row",
            "description": (
                "OASIS's breakdowns are never crossed: a row has a payer other "
                "than all or a demographic other than all, not both."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE demographic <> 'all' AND "
                "payer <> 'all'"
            ),
            "mustBe": 0,
        },
        {
            "name": f"no_race_groups_before_{race_from}",
            "description": (
                f"Before {race_from} OASIS's hospital data has no ethnicity, so "
                "only all, male and female rows exist."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE year < {race_from} AND "
                f"demographic NOT IN ({early})"
            ),
            "mustBe": 0,
        },
    ]
    for col in (n, d):
        checks += [
            _partition(
                f"race_groups_add_to_all_{col}",
                setting,
                races,
                col,
                f"year >= {race_from} AND payer = 'all'",
            ),
            _partition(
                f"sexes_add_to_all_{col}",
                setting,
                list(rt.SEX_GROUPS),
                col,
                "payer = 'all'",
            ),
            _partition(
                f"payers_add_to_all_{col}",
                setting,
                list(pay.PAYERS),
                col,
                "demographic = 'all'",
                expected=payers,
            ),
            {
                "name": f"counties_add_to_georgia_{col}",
                "description": (
                    f"County {col} adds up to Georgia's row (a race group with a "
                    f"masked county is left out: race_group_counties_bounded_by_"
                    f"georgia_{col} and race_groups_masked_counties_exact_{col} "
                    "test it)."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM (SELECT year, demographic, payer, condition, "
                    f"SUM(CASE WHEN county_fips IS NULL THEN {col} END) AS state, "
                    f"SUM(CASE WHEN county_fips IS NOT NULL THEN {col} END) "
                    "AS counties, "
                    "COUNT(CASE WHEN county_fips IS NOT NULL THEN 1 END) AS k, "
                    f"COUNT(CASE WHEN {col} IS NULL THEN 1 END) AS nulls "
                    "FROM {object} GROUP BY year, demographic, payer, condition) "
                    "WHERE nulls = 0 AND (state IS NULL OR counties IS NULL OR "
                    "state <> counties OR k <> 159)"
                ),
                "mustBe": 0,
            },
            *hosp.race_county_checks(
                col,
                ev,
                grain=(CONDITION_COL,),
                where=f"{PAYER_COL} = 'all'",
                suffix=f"_{col}",
            ),
        ]
    rows = {y: setting.rows_in(y, drop) for y in years}
    checks += [
        hosp.full_grid_check(
            rows,
            (
                f"Every year has 160 places x the year's conditions (of "
                f"{len(setting.condition_values)}) x (demographics + payers): "
                f"{min(rows.values()):,}-{max(rows.values()):,} rows a year."
            ),
        ),
        *(
            hosp.dropped_rows_check(
                rules,
                f"no_{column}_rows_where_not_recordable",
                (
                    "No rows of "
                    + "; ".join(f"{r.value} {r.span}" for r in rules)
                    + ": no stay or visit can carry them then, so the rows are "
                    "dropped, not served as zeros."
                ),
            )
            for column in (CONDITION_COL, PAYER_COL)
            if (rules := [r for r in drop if r.column == column])
        ),
        *hosp.race_mask_checks(
            d,
            [pct, n, d],
            [n, d],
            total_where="condition = 'all' AND payer = 'all'",
        ),
        {
            "name": "tract_geoid_always_null",
            "description": "State and county rows only.",
            "dimension": "consistency",
            "query": "SELECT COUNT(*) FROM {object} WHERE tract_geoid IS NOT NULL",
            "mustBe": 0,
        },
        {
            "name": f"year_from_{setting.first_year}",
            "description": f"Years start in {setting.first_year}.",
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE year < {setting.first_year}"
            ),
            "mustBe": 0,
        },
    ]
    return checks


# Decision 11: the race mask on a finished ACSC gold frame.
def mask_unknown_race(
    gold: pl.DataFrame, manifest: TransformManifest, setting: AcscSetting
) -> tuple[pl.DataFrame, dict]:
    """``_hospital.mask_unknown_race`` with the share on the denominator
    (every stay or visit of the place-year, condition and payer all), so the
    place-years masked are the cause topic's; NULLs the percent and both
    counts of every known race group there."""
    return hosp.mask_unknown_race(
        gold,
        manifest,
        count=setting.total_col,
        columns=[setting.pct_col, setting.count_col, setting.total_col],
        total=(pl.col(CONDITION_COL) == "all") & (pl.col(PAYER_COL) == "all"),
    )


# Decision 11's limitations sentence (``_rate_topic.UNKNOWN_RACE_SENTENCE``,
# worded for counts and percents); ``{events}`` is the setting's noun.
RACE_MASK_SENTENCE = (
    "Where race or ethnicity is unknown for more than 20% of a place-year's "
    "{events} (race_unknown / all, all causes), the race groups' counts and "
    "percents for that place and year are NULL (our mask, OASIS's own 20% "
    "threshold for missing items): each group's counts would miss its share of "
    "the unknowns, so its figures follow the recording, not the group. The all, "
    "sex, payer and race_unknown rows are kept, so the unknown share stays "
    "visible."
)


# =============================================================================
# Shared prose
# =============================================================================

LIST_SENTENCE = (
    "The conditions are OASIS's own list (its ACSC definitions page): conditions "
    "that timely, effective outpatient care can often keep out of the hospital, "
    "used as prevention quality indicators. It is not AHRQ's Prevention Quality "
    "Indicators (our reading: it includes dental conditions, failure to thrive "
    "and iron deficiency anemia, sets age limits only on a few conditions, and "
    "gives a percent, not a rate per resident)."
)
RACE_SENTENCE = (
    "Race groups follow the platform convention from OASIS's race x ethnicity "
    "cross: hispanic is Hispanic of any race; white, black, asian, "
    "native_american (American Indian or Alaska Native), pacific_islander "
    "(Native Hawaiian or Other Pacific Islander) and multiracial are "
    "non-Hispanic."
)
SES_SENTENCE = (
    "Not served: OASIS's SES-vulnerability rows (their percents are valid, each "
    "dividing by the SES group's own stays or visits, but the platform has no "
    "SES group yet), age and education breakdowns."
)
ISSUES_SENTENCE = (
    "OASIS's reporting-issues page notes: no 2012 data from Hart County Hospital "
    "(Hart and nearby counties low); Candler County's hospital did not report in "
    "2013 (Candler low; Bulloch, Evans, Emanuel and Tattnall slightly); and the "
    "ICD-10-CM switch (October 2015), after which some conditions 'appear to be "
    f"out of trend' ({ISSUES_URL})."
)

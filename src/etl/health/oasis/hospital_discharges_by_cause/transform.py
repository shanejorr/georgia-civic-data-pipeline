"""Transform OASIS hospital discharges into hospital_discharges_by_cause.

Inpatient hospital stays (discharges) of Georgia residents by principal
diagnosis, in OASIS's Detailed cause list (nested): 15 cause groups and the
68 causes listed under them, plus the all-causes total, for Georgia and its
159 counties, 2000-2025: OASIS's age-adjusted discharge rate per 100,000
(key metric), its crude discharge rate per 100,000, the number of discharges
and OASIS's population, overall, by sex, and (from 2016) by race and
ethnicity (platform race groups).

Bronze: the shared directories ``data/bronze/health/oasis/dtt_discharge``
(the Discharge module's GetData responses: the ``detailed`` cause batches of
the ``none``, ``race-eth`` and ``sex`` requests) and
``data/bronze/health/oasis/dtt_population`` (the Population module, for
``num_population``), both in this topic's ``bronze:`` field. The OASIS
rate-topic helper ``src/etl/health/oasis/_rate_topic.py`` does the reading,
decoding, race mapping, summary-row cross-checks, cell codes, population join
and no-population mask; the hospital module ``_hospital.py`` (new with this
topic, for the ER and dementia siblings too) adds the measures, the year loop
with race groups only from 2016, the withheld all-causes age-adjusted rate,
the hospital cause tree and glosses, and the shared hospital prose. This file
supplies the pins, facts, prose and quality checks.

Measure-family verdict (§2a; the structure doc's Measure-Family Assessment,
SPLIT REQUIRED: this topic is family 1, "hospital discharge (principal
diagnosis)"): discharges, the crude discharge rate and the age-adjusted
discharge rate measure the same event; the population is the crude rate's
denominator. Family 2, the deduplicated measures (people, not stays), stays
in bronze (decided by Shane 2026-10-27), as do the significance flags and the
percent measures. Payer rows are the separate ``hospital_discharges_by_payer``
topic; SES rows stay in bronze (decided 2026-10-27).

Key metric (§4c): ``age_adjusted_discharge_rate_per_100k``
(``rate_per_population``), with **no ``metric_component``** (decided by Shane
2026-10-27, the precedent for every age-adjusted rate). ``pooled_rates``
declares ``discharge_rate_per_100k`` = ``num_discharges`` / ``num_population``
(x 100,000), which ``_rate_topic.check_crude_rate`` proves on every published
crude rate.

Decisions (the run report lists each as made here):

1. **Years 2000-2025**, everything bronze holds from 2000 (OASIS starts in
   1999; no health topic goes back before 2000), pinned as
   ``EXPECTED_YEARS``. OASIS marks no year provisional; 2025 was added on
   2026-09-03 (catalog B3).
2. **A discharge is one inpatient stay** in a Georgia non-federal acute-care
   hospital, of a Georgia resident, by county of residence, in the year of
   discharge (OASIS's DefMorb.html): stays, not people (a readmission counts
   again), living or dead at discharge, newborns' birth stays and deliveries
   included; stays in other states' hospitals and federal hospitals are not.
   Said in ``description`` and inside Data Talk's cut.
3. **The state row is OASIS's ``Georgia`` row**; ``County Summary`` and the
   ``Selected ... Total`` rows are cross-checks only (helper decision 3;
   manifest note ``summary_row_checks``). For this nested list ``Selected
   Causes Total`` equals the sum of the selected listed causes (DefMorb:
   "refers only to the subcategories"), checked on every response.
4. **Causes nest** (``CauseList.nested``; the page's tree is mortality's
   exactly, checked by ``rt.check_page_cause_tree`` on the module's own
   ``causeGDDS.json``). ``cause`` is ``non_additive``; there is no residual.
   Codes follow OASIS's discharge definitions (``_hospital``): the self-harm
   and assault causes are ``self_harm`` and ``assault`` (hospital stays,
   mostly survived), not mortality's ``suicide`` / ``homicide``.
5. **Race groups only from 2016.** OASIS's hospital data has no ethnicity
   before 2016 (every stay ``Unknown``; KDIMorb.html), so the race x
   ethnicity groups would be 0 stays with a published rate of 0: not data.
   2000-2015 carry ``all``, ``male`` and ``female`` only; their race x
   ethnicity responses are not read (``_hospital.build_gold``), and
   ``_hospital.check_ethnicity_unrecorded`` proves on every run that no
   place has a Hispanic or non-Hispanic stay in those years. Recorded on the
   manifest (note ``race_eth_not_read_before_ethnicity_recorded``); a
   judgment item in the run report (alternative: keep the rows, NULL).
6. **Unknown ethnicity from 2016** (3.2%-13.3% of Georgia's stays a year;
   over half of some counties' stays in some years) counts only in
   ``race_unknown`` (all minus the seven groups), so the race groups' counts
   and rates are low, unevenly; caveated inside Data Talk's cut, with the
   figures (``_hospital.ethnicity_facts``) after it. Where it is more than
   20% of a county-year's stays, the race groups are masked (decision 13).
7. **The age-adjusted rate of all causes is withheld** by OASIS (code -3)
   for Georgia every year and for most counties (decided by Shane
   2026-10-27): NULL, with a ``null_meaning`` and a ``limitations`` sentence
   inside the cut saying OASIS withholds it (``_hospital``); the crude rate
   is published there. ``withheld_total_facts`` stops the run if Georgia's
   is ever published or another code appears on the total.
8. **OASIS never suppresses a discharge count** (0 coded counts in every
   response; ``rt.finish_year`` stops otherwise), so ``race_unknown`` undoes
   no suppression.
9. **Demographics, cell codes, the no-population mask** as in the pilot
   (helper decisions 2, 4 and 7).
10. **Pinned figures**: every number the prose quotes is pinned
    (``PINS``, ``ICD_SHIFT``) or computed from gold and checked (``facts``).
11. **``cause`` declares its 84 values** (``CauseList.valid_values``).
12. **ICD-10-CM breaks** (data-review-claude Fixes 1-2): the shifting causes
    are pinned and named in ``limitations`` (``ICD_SHIFT``).
    ``lack_of_oxygen_to_the_fetus`` (P20-P21, absent from ICD-10-CM) has no
    rows from 2016 (Shane, 2026-10-29, decision 1: drop a row when no value
    can exist). ``_hospital.no_icd10cm_rules`` pins the years;
    ``_hospital.build_gold`` proves every dropped row has 0 stays and no rate
    other than 0, re-records the no-population mask for the rows kept, and
    records the rows as filtered. The full-grid check counts 83 causes from
    2016.
13. **Race rows where race or ethnicity is mostly unknown** (Shane,
    2026-10-29, decision 3): in a county-year whose race_unknown share of
    all stays (cause = 'all') is above 20%, every known race group's count
    and both rates are NULL, on every cause (``_hospital.mask_unknown_race``
    over ``_rate_topic``'s shared mask; manifest note
    ``unknown_race_masked_place_years``). The row, its population and the
    all, sex and race_unknown rows stay. Georgia is never masked. The
    partition, county and hierarchy checks leave the masked rows out; two
    checks hold the mask both ways, and two more keep the race groups' county
    stays tested (Georgia minus the unmasked counties lies between 0 and the
    masked counties' known-race stays per group, and equals them summed over
    the seven groups).

Reading: bronze is gzipped JSON API responses, which ``read_bronze_file``
does not read; each response goes through the shared decoder
(``_dtt.decode``), which raises unless the value count is exactly rows x
measures. Rows per response are on the manifest (``files_processed``), and
every decoded row not carried to gold is recorded as filtered with its
reason.

Memory: one response is decoded at a time and each year is finished before
the next is read (``_hospital.build_gold``, the helper's ``build_gold`` with
the race era); gold is exported a year at a time.

Dedup tie-break: a documented no-op. Each (year, place, group, cause) is
built once; ``sort_col`` = ``num_discharges`` would keep the published count
if a key ever repeated, and the collision guard runs first.

§4b masks: the helper's no-population mask, and the race mask (decision
13; a quality mask like OASIS's own suppression). Rates above 100,000 cannot
occur (OASIS codes a count above its population -3); counts are whole and
>= 0. Extreme-but-conceivable values are preserved as published (manifest
note ``prose_facts``).

Quality checks authored (§15b): crude rate = discharges / population x
100,000; rates NULL on 1-4 discharges; zero discharges -> rates 0 where
published; no rate where the population is 0; race_unknown has no
population or rate; population present and the same on every cause; the
hierarchy (``rt.cause_hierarchy_checks``); race groups (2016 on) and sexes,
and their populations, add to all; no race group before 2016; counties add
to Georgia (a race group with a masked county is bounded, and the seven
summed exactly, instead); the full grid of each year; covid_19 0 before 2020; Georgia's
all-causes age-adjusted rate withheld; no lack_of_oxygen_to_the_fetus row
from 2016; the race mask both ways; tract_geoid NULL; year >= 2000. The
sums leave out the rows the race mask NULLs.

Usage:
    uv run python -m src.etl.health.oasis.hospital_discharges_by_cause.transform
"""

from __future__ import annotations

import gc
import logging
from pathlib import Path

import polars as pl

from src.etl.health.oasis import _hospital as hosp
from src.etl.health.oasis import _rate_topic as rt
from src.utils.metadata import write_data_dictionary
from src.utils.transformers import TransformManifest, validate_output
from src.utils.validators import check_null_rate_spikes, run_topic_validation

logger = logging.getLogger(__name__)

# =============================================================================
# 1. Configuration
# =============================================================================

TOPIC = "hospital_discharges_by_cause"
BRONZE_DIR = rt.OASIS_ROOT / "dtt_discharge"
GOLD_DIR = Path("data/gold/health/hospital_discharges_by_cause")

# Every year bronze holds from 2000 on; a new year stops the run until the
# dated prose (2025 is the newest year) is updated.
EXPECTED_YEARS = tuple(range(2000, 2026))
YEARS_TEXT = f"{EXPECTED_YEARS[0]}-{EXPECTED_YEARS[-1]}"
NEWEST_YEAR_ADDED = "2026-09-03"  # catalog B3 (OASIS update log)
RACE_FROM = hosp.ETHNICITY_FROM  # decision 5

MEASURES = hosp.DISCHARGE_MEASURES
KEY_METRIC = MEASURES.adjusted_col
CRUDE = MEASURES.crude_col
COUNT = MEASURES.count_col
POPULATION = rt.POPULATION_COL
EVENT = "stays"  # the plural noun the shared prose uses

# =============================================================================
# 2. The cause list (the hospital Detailed list, nested)
# =============================================================================

CAUSES = hosp.hospital_detailed_causes()
GROUPS: dict[str, list[str]] = {g: list(c) for g, c in CAUSES.groups.items()}
NUM_GROUPS = len(GROUPS)  # 15
NUM_CHILDREN = len(CAUSES.listed_codes)  # 68
NUM_CAUSES = len(CAUSES.codes)  # 84, all included
RATE_TOPIC = rt.RateTopic(
    module="discharge", bronze_dir=BRONZE_DIR, measures=MEASURES, causes=CAUSES
)
# Decision 12: the cause ICD-10-CM cannot record, dropped from 2016.
DROP = hosp.no_icd10cm_rules(EXPECTED_YEARS)

# =============================================================================
# 3. Gold schema
# =============================================================================

METRIC_COLUMNS = RATE_TOPIC.metric_columns  # key metric, crude, count, population
STANDARD_COLUMNS = RATE_TOPIC.standard_columns
TARGET_TYPES = RATE_TOPIC.target_types
NATURAL_KEYS = RATE_TOPIC.natural_keys
NUM_PLACES = 160  # Georgia + 159 counties
EARLY_DEMOGRAPHICS = ("all", *rt.SEX_GROUPS)  # before RACE_FROM (decision 5)


def _rows_in(year: int) -> int:
    """Gold rows of a year: places x groups of the era x causes kept."""
    groups = len(rt.DEMOGRAPHICS) if year >= RACE_FROM else len(EARLY_DEMOGRAPHICS)
    causes = NUM_CAUSES - sum(1 for r in DROP if r.applies(year))
    return NUM_PLACES * groups * causes


ROWS_BY_YEAR = {y: _rows_in(y) for y in EXPECTED_YEARS}

# Pinned figures the prose quotes (Georgia unless a FIPS is given; rates at
# OASIS's 0.1). A re-pull that moves one stops the run.
DADE, CATOOSA, WALKER, COBB, WASHINGTON = "13083", "13047", "13295", "13067", "13303"
PICKENS, RABUN = "13227", "13241"
# The border counties next to Chattanooga, Tennessee, whose all-cause crude
# rates limitations quotes (2024, all causes, rate at OASIS's 0.1).
BORDER_2024 = {
    DADE: ("Dade", 458.4),
    CATOOSA: ("Catoosa", 1_159.2),
    WALKER: ("Walker", 2_062.4),
}
# Washington County's all-cause stays nearly double in 2007-2008: the highest
# all-cause crude rates of any county-year (kept as published).
WASHINGTON_STAYS = {2005: 3_117, 2007: 6_050, 2008: 5_949, 2009: 3_448}
# Pickens County's stays jump for one year (all causes; kept as published).
PICKENS_STAYS = {2012: 3_588, 2013: 5_703, 2014: 3_548}
# Twelve small counties whose stays together are far lower in 2000 than in
# 2001 (all causes; kept as published): FIPS -> name, and their summed stays.
LOW_2000_COUNTIES = {
    "13007": "Baker",
    "13053": "Chattahoochee",
    "13061": "Clay",
    "13191": "McIntosh",
    "13197": "Marion",
    "13209": "Montgomery",
    "13249": "Schley",
    "13259": "Stewart",
    "13263": "Talbot",
    "13269": "Taylor",
    "13289": "Twiggs",
    "13307": "Webster",
}
LOW_2000_STAYS = {2000: 5_954, 2001: 9_656}
# A small race group whose stays nearly equal its residents: Rabun County's
# non-Hispanic American Indian residents in 2021 (unmasked; checked again on
# the served gold).
RABUN_NATIVE_AMERICAN_2021 = {COUNT: 37, POPULATION: 38, CRUDE: 97_368.4}


# OASIS defines lack_of_oxygen_to_the_fetus as P20-P21, codes ICD-10-CM does
# not have: no rows from 2016 (decision 12). Georgia's last stays, quoted in
# limitations.
NO_ICD10CM_CAUSE = hosp.NO_ICD10CM_CAUSE
NO_ICD10CM_LAST = {2014: 44, 2015: 36}
# Emphysema moves with no documented cause (Georgia stays; limitations).
EMPHYSEMA_SWINGS = {2017: 171, 2023: 1_487, 2025: 386}


def _county_pin(fips: str, year: int, demographic: str = "all", **values) -> dict:
    return {
        "county_fips": fips,
        "year": year,
        "demographic": demographic,
        "cause": "all",
    } | values


# Pinned figures the prose quotes (Georgia unless a FIPS is given; rates at
# OASIS's 0.1). A re-pull that moves one stops the run.
PINS = [
    rt.state_pin(2024, "all", **{COUNT: 1_105_975, CRUDE: 9_871.1, KEY_METRIC: None}),
    _county_pin(COBB, 2024, **{COUNT: 68_232, CRUDE: 8_649.2, KEY_METRIC: None}),
    *(_county_pin(f, 2024, **{CRUDE: rate}) for f, (_, rate) in BORDER_2024.items()),
    *(_county_pin(WASHINGTON, y, **{COUNT: n}) for y, n in WASHINGTON_STAYS.items()),
    *(_county_pin(PICKENS, y, **{COUNT: n}) for y, n in PICKENS_STAYS.items()),
    _county_pin(RABUN, 2021, "native_american", **RABUN_NATIVE_AMERICAN_2021),
    rt.state_pin(2021, "all", "covid_19", **{COUNT: 58_726}),
    rt.state_pin(2024, "all", "asthma", **{COUNT: 5_257}),
    rt.state_pin(2024, "all", "diabetes", **{COUNT: 26_839}),
    *(
        rt.state_pin(y, "all", NO_ICD10CM_CAUSE, **{COUNT: n})
        for y, n in NO_ICD10CM_LAST.items()
    ),
    *(
        rt.state_pin(y, "all", "emphysema", **{COUNT: n})
        for y, n in EMPHYSEMA_SWINGS.items()
    ),
]

# The ICD-10-CM switch (October 2015): causes OASIS's reporting-issues page
# names as shifting, Georgia stays in 2014 (ICD-9-CM) and 2017 (ICD-10-CM).
ICD_SHIFT: dict[str, tuple[int, int]] = {
    "hypertensive_heart_disease": (937, 13_937),
    "hypertension": (7_459, 2_843),
    "other_chronic_lower_respiratory_diseases": (579, 4_114),
    "perinatal_infections": (55, 425),
    "accidental_shooting": (272, 719),
    "hypertensive_heart_and_chronic_kidney_disease": (2_329, 19_789),
    "respiratory_distress_syndrome": (190, 452),
}

# =============================================================================
# 4. Pipeline steps
# =============================================================================


def build_gold(
    manifest: TransformManifest, years: tuple[int, ...]
) -> tuple[pl.DataFrame, dict[str, dict[str, int]]]:
    """The cause tree checked, then every year read and finished one at a time
    (``_hospital.build_gold``: race groups from ``RACE_FROM``). Returns gold
    and the code totals."""
    manifest.add_note(
        "cause_hierarchy_oasis_labels", rt.check_page_cause_tree(RATE_TOPIC)
    )
    manifest.add_note("cause_groups", GROUPS)
    if (NUM_GROUPS, NUM_CHILDREN) != (15, 68):
        raise ValueError(f"{NUM_GROUPS} groups / {NUM_CHILDREN} causes, not 15 / 68")
    return hosp.build_gold(RATE_TOPIC, years, manifest, race_from=RACE_FROM, drop=DROP)


def _state_all(gold: pl.DataFrame) -> pl.DataFrame:
    return gold.filter(
        pl.col("county_fips").is_null() & (pl.col("demographic") == "all")
    )


def facts(gold: pl.DataFrame, manifest: TransformManifest) -> dict:
    """Data-derived figures the prose quotes, checked and put on the manifest."""
    rt.assert_pins(gold, PINS, MEASURES)
    rt.assert_pins(
        gold,
        [
            rt.state_pin(year, "all", cause, **{COUNT: n})
            for cause, values in ICD_SHIFT.items()
            for year, n in zip((2014, 2017), values, strict=True)
        ],
        MEASURES,
    )
    state_all = _state_all(gold)
    # Stays in none of the 15 groups (Georgia): all minus the groups.
    ungrouped = (
        state_all.group_by("year")
        .agg(
            total=pl.col(COUNT).filter(pl.col("cause") == "all").first(),
            groups=pl.col(COUNT).filter(pl.col("cause").is_in(list(GROUPS))).sum(),
        )
        .with_columns(share=(pl.col("total") - pl.col("groups")) / pl.col("total"))
        .sort("year")
    )
    # Share of each group's stays its listed causes cover (Georgia, all years).
    coverage = {}
    for group, children in GROUPS.items():
        if not children:
            continue
        g = state_all.filter(pl.col("cause") == group)[COUNT].sum()
        c = state_all.filter(pl.col("cause").is_in(children))[COUNT].sum()
        coverage[group] = round(c / g, 4) if g else None
    # The no-population mask: the manifest's crude-rate total is exactly the
    # gold rows with no population and no stays, all NULL now. Unlike the
    # mortality module, OASIS codes the age-adjusted rate -2 on those rows
    # (no population in some age group) instead of showing 0, so the mask
    # finds nothing to NULL there (0 is checked, so a change shows).
    masked = rt.no_population_masked(manifest, MEASURES)
    no_pop = gold.filter((pl.col(POPULATION) == 0) & (pl.col(COUNT) == 0))
    left = no_pop.filter(pl.col(KEY_METRIC).is_not_null() | pl.col(CRUDE).is_not_null())
    if left.height or masked != {CRUDE: no_pop.height, KEY_METRIC: 0}:
        raise ValueError(
            f"no-population mask: manifest {masked}, gold {no_pop.height} rows "
            f"({left.height} still with a rate)"
        )
    # Washington County 2007-2008 are the highest all-cause crude rates of any
    # county and year (limitations says so).
    top_two = (
        gold.filter(
            pl.col("county_fips").is_not_null()
            & (pl.col("demographic") == "all")
            & (pl.col("cause") == "all")
        )
        .sort([CRUDE, "year", "county_fips"], descending=[True, False, False])
        .head(2)
    )
    if set(top_two.select("county_fips", "year").rows()) != {
        (WASHINGTON, 2007),
        (WASHINGTON, 2008),
    }:
        raise ValueError(f"highest all-cause county rates moved: {top_two}")
    low_2000 = dict(
        gold.filter(
            pl.col("county_fips").is_in(list(LOW_2000_COUNTIES))
            & (pl.col("demographic") == "all")
            & (pl.col("cause") == "all")
            & pl.col("year").is_in(list(LOW_2000_STAYS))
        )
        .group_by("year")
        .agg(pl.col(COUNT).sum())
        .iter_rows()
    )
    if low_2000 != LOW_2000_STAYS:
        raise ValueError(f"the 12 counties' 2000-2001 stays moved: {low_2000}")
    out = {
        "withheld": hosp.withheld_total_facts(manifest, state_every_year=True),
        **hosp.ethnicity_facts(gold, MEASURES),
        "ungrouped_share_min": round(float(ungrouped["share"].min()), 4),
        "ungrouped_share_max": round(float(ungrouped["share"].max()), 4),
        "ungrouped_share_by_year": {
            str(y): round(s, 4)
            for y, s in ungrouped.select("year", "share").iter_rows()
        },
        "listed_share_of_group_georgia_all_years": coverage,
        "no_population_masked": masked,
        "no_population_masked_by_demographic": dict(
            sorted(no_pop.group_by("demographic").len().iter_rows())
        ),
    }
    manifest.add_note("prose_facts", out)
    return out


def served_facts(gold: pl.DataFrame) -> dict:
    """Figures the prose quotes about the served (race-masked) gold."""
    # Rows with stays whose key metric OASIS withholds or cannot compute
    # (race_unknown never has a rate), all causes left out (decision 7).
    published = gold.filter(
        (pl.col(COUNT) > 0)
        & (pl.col("demographic") != rt.RACE_UNKNOWN)
        & (pl.col("cause") != "all")
    )
    # The race-group pins the prose quotes must still be served.
    hosp.served_race_pins(gold, PINS, MEASURES)
    top = hosp.highest_row(gold, KEY_METRIC, NATURAL_KEYS)
    return {
        "nonzero_rows_not_all_causes": published.height,
        "nonzero_rows_not_all_causes_without_rate": published[KEY_METRIC].null_count(),
        "highest_key_metric": {
            k: top[k]
            for k in (
                "year",
                "county_fips",
                "demographic",
                "cause",
                KEY_METRIC,
                COUNT,
                POPULATION,
                "tied",
            )
        },
    }


def mask_race(gold: pl.DataFrame, manifest: TransformManifest) -> tuple:
    """Decision 13 on the finished gold: the share on all causes."""
    return hosp.mask_unknown_race(
        gold,
        manifest,
        count=COUNT,
        columns=[KEY_METRIC, CRUDE, COUNT],
        total=pl.col("cause") == "all",
    )


# =============================================================================
# 5. Contract prose
# =============================================================================

TITLE = "Hospital Discharges by Cause (OASIS Detailed Causes, Nested)"
SUMMARY = (
    "Age-adjusted and crude hospital discharge rates and inpatient stays by "
    "principal diagnosis (OASIS detailed causes: 15 groups and the causes within "
    "them), sex, and race and ethnicity from 2016, Georgia and its counties, "
    f"{YEARS_TEXT} (DPH OASIS)."
)
SOURCE_URL = "https://oasis.state.ga.us/dtt/discharge"


def description_text() -> str:
    return (
        "Inpatient hospital stays (discharges) of Georgia residents by principal "
        "diagnosis, in Georgia DPH OASIS's Detailed cause list, nested: "
        f"{NUM_GROUPS} cause groups (such as cancers, major cardiovascular "
        f"diseases or external causes) and the {NUM_CHILDREN} specific causes "
        "listed within them, plus all causes. Groups contain their causes, so "
        "causes never add up. A discharge is one stay in a Georgia non-federal "
        "hospital, by the patient's county of residence: a person admitted twice "
        f"counts twice. Georgia and each of its 159 counties, {YEARS_TEXT}, "
        "overall and by sex, and by race and ethnicity from "
        f"{RACE_FROM}: the age-adjusted discharge rate per 100,000 (key metric), "
        "the crude discharge rate per 100,000, the number of discharges and the "
        "population. Use it to look up hospitalizations for one condition, such "
        "as asthma, diabetes, heart attacks, stroke, falls or COVID-19. Payer "
        "mix is hospital_discharges_by_payer, which counts the same stays: never "
        "add across the two."
    )


def limitations_text(f: dict) -> str:
    """Topic sentences first: Data Talk reads the start (a 500-character cut)."""
    w = f["withheld"]
    without = (
        f["nonzero_rows_not_all_causes_without_rate"] / f["nonzero_rows_not_all_causes"]
    )
    lo, hi = f["ungrouped_share_min"], f["ungrouped_share_max"]
    shift = "; ".join(
        f"{cause} {a:,} in 2014 and {b:,} in 2017"
        for cause, (a, b) in ICD_SHIFT.items()
    )
    border = ", ".join(f"{name} {rate:,}" for name, rate in BORDER_2024.values())
    ws = WASHINGTON_STAYS
    return (
        "Inpatient stays of Georgia residents in Georgia's non-federal hospitals "
        "by principal diagnosis and home county: a person admitted twice counts "
        "twice; stays in other states are missing, so border counties look low. "
        f"Causes nest: never add them. {hosp.withheld_total_sentence(w, CRUDE)} "
        f"Race groups start in {RACE_FROM} and run low (unknown ethnicity is only "
        "in race_unknown; NULL above 20%). OASIS withholds rates on "
        f"1-4 stays (NULL here). {rt.AGE_ADJUSTED_SENTENCE} {rt.SUPPRESSION_SENTENCE} "
        f"{hosp.NO_POPULATION_SENTENCE} {hosp.withheld_total_reason('discharge', w)} "
        f"{without:.0%} of the other rows with at least one stay have no "
        "age-adjusted rate, mostly 1-4 stays in small counties, small groups and "
        f"rare causes. {hosp.COVERAGE_SENTENCE} The counties next to Chattanooga, "
        "Tennessee show it most: all-cause crude rates per 100,000 in 2024 of "
        f"{border}, against Georgia's {PINS[0][CRUDE]:,} (our reading: their "
        f"residents use Tennessee hospitals). {hosp.ethnicity_sentence(f, EVENT)} "
        f"{race_mask_sentence(f)} {SMALL_GROUP_SENTENCE} "
        f"{RACE_DETAIL} {hosp.ICD10CM_SENTENCE}, 2015 mixing both: Georgia's "
        f"{shift}. {NO_ICD10CM_CAUSE} has no rows from {hosp.NO_ICD10CM_FROM} "
        f"(Georgia: {NO_ICD10CM_LAST[2014]} stays in 2014, "
        f"{NO_ICD10CM_LAST[2015]} in 2015): OASIS defines it as P20-P21, codes "
        "ICD-10-CM does not have, so no stay can carry it (rows dropped, not "
        "served as zeros) and it has no series after 2015. emphysema moves with "
        "no documented cause ("
        f"{EMPHYSEMA_SWINGS[2017]:,} stays in 2017, {EMPHYSEMA_SWINGS[2023]:,} in "
        f"2023, {EMPHYSEMA_SWINGS[2025]:,} in 2025). Within a group the listed "
        "causes never overlap but need not "
        "add up to it: they do exactly only in "
        f"{', '.join(CAUSES.complete_groups)}; elsewhere the rest of the group is "
        "in no listed cause (heart failure in major_cardiovascular_diseases, for "
        f"example). The {NUM_GROUPS} groups never overlap either, and {lo:.0%} to "
        f"{hi:.0%} of Georgia's stays a year are in none of them, such as "
        "childbirth and newborns' birth stays (our reading: OASIS's list has no "
        "group for them). Washington County's stays nearly doubled for two years "
        f"({ws[2005]:,} in 2005, {ws[2007]:,} in 2007, {ws[2008]:,} in 2008, "
        f"{ws[2009]:,} in 2009), the highest all-cause rates of any county and "
        "year: kept as published, probably a reporting change (our reading). "
        f"{reporting_problems_sentence()} "
        f"{SEX_SPECIFIC_SENTENCE} {POPULATION_SENTENCE} "
        f"{hosp.REPORTING_GAPS_SENTENCE} {EXPECTED_YEARS[-1]}, the newest year, "
        f"was added to OASIS on {NEWEST_YEAR_ADDED}; OASIS marks no year "
        f"provisional. {hosp.counties_add_up_sentence(RACE_FROM)} "
        f"{hosp.NOT_SERVED_SENTENCE} tract_geoid is always NULL."
    )


def reporting_problems_sentence() -> str:
    """Two more county series that look like reporting problems (pinned;
    after the cut)."""
    p, low = PICKENS_STAYS, LOW_2000_STAYS
    names = list(LOW_2000_COUNTIES.values())
    return (
        f"Pickens County's stays jump for one year ({p[2012]:,} in 2012, "
        f"{p[2013]:,} in 2013, {p[2014]:,} in 2014), and {len(names)} small "
        f"counties ({', '.join(names[:-1])} and {names[-1]}) have {low[2000]:,} "
        f"stays together in 2000 against {low[2001]:,} in 2001: both kept as "
        "published, probably reporting problems (our reading)."
    )


def race_mask_sentence(f: dict) -> str:
    """Decision 13 (after the cut): the shared sentence and its figures."""
    m = f["race_mask"]
    return (
        f"{rt.UNKNOWN_RACE_SENTENCE.format(events=EVENT)} It applies to "
        f"{m['place_years']:,} county-years ({m['counties']} counties, never "
        "Georgia)."
    )


_RN = RABUN_NATIVE_AMERICAN_2021
SMALL_GROUP_SENTENCE = (
    "A small race group's rates can also run implausibly high where hospital "
    "records and the Census estimates classify race differently: Rabun "
    f"County's native_american crude rate in 2021 is {_RN[CRUDE]:,} per "
    f"100,000 ({_RN[COUNT]} stays among {_RN[POPULATION]} residents), kept as "
    "published."
)
RACE_DETAIL = (
    "race_unknown is our calculation, all minus the seven race groups (unknown "
    "ethnicity, or non-Hispanic of unknown race): a count with no population or "
    "rate."
)
SEX_SPECIFIC_SENTENCE = (
    "On all rows, OASIS's rates of breast, cervical, uterine, ovarian, prostate "
    "and testicular cancer divide by the whole population, both sexes; the male "
    "and female rows divide by that sex's population."
)
POPULATION_SENTENCE = (
    f"{POPULATION} is OASIS's own population (its population module) for the "
    f"place, year and group, the denominator of every crude rate ({COUNT} / "
    f"{POPULATION} x 100,000 reproduces each published crude rate); the race "
    "groups' populations add to all, as do male and female."
)

USAGE = (
    "Look up one cause or group in a place and year, or follow it over time, "
    f"with {KEY_METRIC}: it removes differences in age mix, and never adds or "
    "averages across rows. For all causes OASIS withholds it in Georgia and most "
    f"counties: use {CRUDE}. Causes nest, so never sum {COUNT} or {POPULATION} "
    "across causes; for one cause, combine places or groups by adding the "
    f"counts of rows that have one: SUM({COUNT}) * 100000 / SUM({POPULATION}) "
    f"over rows where {COUNT} is not NULL is their crude rate (pooled_rates), "
    f"equal to {CRUDE} on a single row where OASIS publishes it. "
    f"{hosp.RACE_POOL_SENTENCE} Compare causes only within "
    "one level: the 15 groups with each other, or the causes listed in one "
    f"group. Pin demographic = 'all' and cause = 'all' for totals; race groups "
    f"exist from {RACE_FROM}. These are stays, not people. "
    "hospital_discharges_by_payer counts the same stays by payer: never add "
    "figures across the two. Read directly with DuckDB over Parquet."
)


def column_specs(codes: dict[str, dict[str, int]], f: dict) -> list[dict]:
    """The columns, in STANDARD_COLUMNS order (minus detail_level)."""
    top = f["highest_key_metric"]
    masked = f["no_population_masked"]
    w = f["withheld"]
    return [
        {
            "name": "year",
            "type": "int32",
            "nullable": False,
            "example": 2024,
            "description": f"Calendar year of discharge, {YEARS_TEXT}.",
        },
        {
            "name": "county_fips",
            "type": "string",
            "example": "13067",
            "description": (
                "5-digit FIPS of the patient's county of residence (FK to the "
                "counties dimension); NULL on Georgia's statewide row."
            ),
        },
        {
            "name": "tract_geoid",
            "type": "string",
            "description": "Always NULL: state and county rows only.",
        },
        {
            "name": "demographic",
            "type": "string",
            "nullable": False,
            "example": "all",
            "description": (
                "The group: all; gender male and female; and from "
                f"{RACE_FROM} (OASIS's hospital data has no ethnicity before) the "
                "race groups hispanic (any race) and non-Hispanic white, black, "
                "asian, native_american (American Indian or Alaska Native), "
                "pacific_islander (Native Hawaiian or Other Pacific Islander) and "
                "multiracial, plus race_unknown (our calculation: all minus those "
                "seven; mostly stays of unknown ethnicity). "
                f"{hosp.RACE_ADD_UP_CLAUSE}, and so do male and female. Where "
                "race or ethnicity "
                "is unknown for more than 20% of a county-year's stays, the race "
                "groups' counts and rates are NULL (limitations)."
            ),
        },
        {
            "name": "cause",
            "type": "string",
            "nullable": False,
            "example": "all",
            # 84 values: above the emitter's 20-value inference, so authored
            # (it declares the `all` total consumers pin).
            "validValues": CAUSES.valid_values,
            "short_description": "Principal diagnosis (OASIS detailed cause, nested)",
            "description": hosp.cause_description(CAUSES, "discharge"),
        },
        {
            "name": KEY_METRIC,
            "type": "float64",
            "unit": "rate_per_population",
            "key_metric": True,
            "short_description": (
                "Hospital stays per 100,000 residents, adjusted for age"
            ),
            "null_meaning": hosp.adjusted_null_meaning(
                codes[KEY_METRIC],
                w,
                module="discharge",
                no_population=masked[KEY_METRIC],
            )
            + " "
            + hosp.race_mask_null_meaning(f["race_mask"], EVENT),
            "description": (
                "OASIS's age-adjusted discharge rate: inpatient stays per 100,000 "
                "residents of the place and group, weighted by the year 2000 U.S. "
                "standard million, the fair comparison across places, groups and "
                "years with different age mixes. Never add or average it across "
                "rows. NULL on cause = 'all' for Georgia and "
                f"{w['counties_withheld_min']}-{w['counties_withheld_max']} "
                f"counties a year (OASIS withholds it; use {CRUDE}). 0 where the "
                "group had no stays; NULL where it has no residents in the place "
                f"({POPULATION} 0). The highest, {top[KEY_METRIC]:,.1f} "
                f"({hosp.tied_text(top)}, {top['demographic']}, county "
                f"{top['county_fips']}, {top['year']}: {top[COUNT]:,} stays"
                f"{' each' if top['tied'] else ''}), is preserved as published "
                "(limitations)."
            ),
        },
        {
            "name": CRUDE,
            "type": "float64",
            "unit": "rate_per_population",
            "null_meaning": rt.rate_null_meaning(
                codes[CRUDE],
                adjusted=False,
                residual=None,
                event=EVENT,
                no_population=masked[CRUDE],
            )
            + " "
            + hosp.race_mask_null_meaning(f["race_mask"], EVENT),
            "description": (
                "OASIS's crude discharge rate: stays per 100,000 residents of the "
                f"place and group ({COUNT} / {POPULATION} x 100,000). Combine "
                f"places or groups as SUM({COUNT}) * 100000 / SUM({POPULATION}) "
                "over rows with a count, within one cause (a race group pooled "
                "over counties leaves out the county-years the race mask NULLs, "
                "so it is not Georgia's). 0 where the group had no stays; NULL "
                "where it "
                f"has no residents in the place ({POPULATION} 0). Georgia 2024, "
                "all causes: 9,871.1."
            ),
        },
        {
            "name": COUNT,
            "type": "int64",
            "unit": "count",
            "null_meaning": hosp.race_mask_null_meaning(f["race_mask"], EVENT),
            "description": (
                "Inpatient stays (discharges) of residents of the place and group "
                "whose principal diagnosis is in the cause or group: a person "
                "admitted twice counts twice. OASIS publishes every count, "
                "however small; NULL only by the race mask. A group's count "
                "includes its listed "
                "causes, so never sum across causes. race_unknown is our "
                "subtraction from OASIS's counts. Georgia 2024, all causes: "
                "1,105,975."
            ),
        },
        {
            "name": POPULATION,
            "type": "int64",
            "unit": "count",
            "null_meaning": (
                "NULL only on race_unknown rows: OASIS has no population for "
                "unknown race or ethnicity."
            ),
            "description": (
                "OASIS's population of the place and group (all ages; OASIS's "
                "population module), the crude rate's denominator. The same on "
                "every cause row of a place and group, so never sum it across "
                "causes. 0 for a group with no residents in the place, whose "
                "rates are then NULL."
            ),
        },
    ]


# =============================================================================
# 6. Quality checks (§15b)
# =============================================================================


def quality_checks() -> list[dict]:
    known = list(rt.KNOWN_RACE_GROUPS)
    race_era = f"year >= {RACE_FROM}"
    rates = f"({CRUDE} IS NOT NULL OR {KEY_METRIC} IS NOT NULL)"
    early = ", ".join(f"'{d}'" for d in EARLY_DEMOGRAPHICS)
    return [
        {
            "name": "crude_rate_is_discharges_over_population",
            "description": (
                f"{CRUDE} = {COUNT} / {POPULATION} x 100,000 wherever published "
                "and the population is positive (the pooled_rates declaration)."
            ),
            "dimension": "accuracy",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {CRUDE} IS NOT NULL AND "
                f"{POPULATION} > 0 AND ABS({CRUDE} - {COUNT} * 100000.0 / "
                f"{POPULATION}) > 1e-6 * GREATEST(1, {CRUDE})"
            ),
            "mustBe": 0,
        },
        {
            "name": "rates_withheld_on_1_to_4_stays",
            "description": "OASIS withholds rates on 1-4 stays: both rates NULL.",
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {COUNT} BETWEEN 1 AND 4 "
                f"AND {rates}"
            ),
            "mustBe": 0,
        },
        {
            "name": "zero_stays_zero_rates",
            "description": (
                "A group with no stays has rates of 0 where published; where it "
                "has no residents they are NULL (no_rate_without_population)."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {COUNT} = 0 AND "
                f"(COALESCE({CRUDE}, 0) <> 0 OR COALESCE({KEY_METRIC}, 0) <> 0)"
            ),
            "mustBe": 0,
        },
        rt.no_population_check(MEASURES),
        {
            "name": "georgia_all_causes_age_adjusted_rate_withheld",
            "description": (
                "OASIS withholds the age-adjusted rate of all causes for Georgia "
                "every year (code -3): NULL, the crude rate published."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE county_fips IS NULL AND "
                f"cause = 'all' AND demographic = 'all' AND ({KEY_METRIC} IS NOT "
                f"NULL OR {CRUDE} IS NULL)"
            ),
            "mustBe": 0,
        },
        {
            "name": "race_unknown_has_no_population_or_rate",
            "description": "race_unknown is a count only: no population, no rate.",
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE demographic = 'race_unknown' "
                f"AND ({POPULATION} IS NOT NULL OR {rates})"
            ),
            "mustBe": 0,
        },
        {
            "name": "population_present_except_race_unknown",
            "description": f"Every row but race_unknown carries {POPULATION}.",
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE demographic <> "
                f"'race_unknown' AND {POPULATION} IS NULL"
            ),
            "mustBe": 0,
        },
        {
            "name": "population_same_on_every_cause",
            "description": (
                f"{POPULATION} is the place and group's, the same on every cause."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, county_fips, demographic, "
                f"COUNT(DISTINCT {POPULATION}) AS n FROM {{object}} "
                "GROUP BY year, county_fips, demographic) WHERE n > 1"
            ),
            "mustBe": 0,
        },
        *(
            hosp.skip_null_rows(check, COUNT)
            for check in rt.cause_hierarchy_checks(CAUSES, MEASURES, EVENT)
        ),
        {
            "name": "no_race_groups_before_2016",
            "description": (
                f"Before {RACE_FROM} OASIS's hospital data has no ethnicity, so "
                "only all, male and female rows exist."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE year < {RACE_FROM} AND "
                f"demographic NOT IN ({early})"
            ),
            "mustBe": 0,
        },
        hosp.partition_check(
            "race_groups_add_to_all",
            [*known, rt.RACE_UNKNOWN],
            f"From {RACE_FROM}, the seven race groups plus race_unknown add up to all "
            "(county-years the race mask NULLs left out).",
            COUNT,
            count_col=COUNT,
            where=race_era,
            skip_null=True,
        ),
        hosp.partition_check(
            "sexes_add_to_all",
            list(rt.SEX_GROUPS),
            "male + female = all (OASIS has no unknown sex).",
            COUNT,
            count_col=COUNT,
        ),
        hosp.partition_check(
            "race_group_populations_add_to_all",
            known,
            f"From {RACE_FROM}, the seven race groups' populations add up to all's.",
            POPULATION,
            count_col=COUNT,
            where=race_era,
        ),
        hosp.partition_check(
            "sex_populations_add_to_all",
            list(rt.SEX_GROUPS),
            "male + female populations = all's.",
            POPULATION,
            count_col=COUNT,
        ),
        hosp.counties_add_check(
            "counties_add_to_georgia",
            "County stays add up to Georgia's row (a race group with a masked "
            "county is left out: the two race-group checks below test it).",
            COUNT,
            skip_null=True,
        ),
        *hosp.race_county_checks(COUNT, EVENT, where=race_era),
        hosp.counties_add_check(
            "county_populations_add_to_georgia",
            (
                "County populations add up to Georgia's for every group but "
                "race_unknown (the race mask keeps them), so the pooled crude "
                "rate of all counties is Georgia's for all, male and female."
            ),
            POPULATION,
            where="demographic <> 'race_unknown'",
        ),
        hosp.full_grid_check(
            ROWS_BY_YEAR,
            (
                f"Every year has {NUM_PLACES} places x {NUM_CAUSES} causes x "
                f"{len(EARLY_DEMOGRAPHICS)} groups before {RACE_FROM} and x "
                f"{len(rt.DEMOGRAPHICS)} groups from {RACE_FROM}, less "
                f"{NO_ICD10CM_CAUSE} from {hosp.NO_ICD10CM_FROM}."
            ),
        ),
        hosp.dropped_rows_check(
            DROP,
            f"no_{NO_ICD10CM_CAUSE}_rows_from_{hosp.NO_ICD10CM_FROM}",
            (
                f"{NO_ICD10CM_CAUSE} (P20-P21, codes ICD-10-CM does not have) has no "
                f"rows from {hosp.NO_ICD10CM_FROM}: no stay can carry it; a "
                "re-pull with stays must revisit the drop."
            ),
        ),
        *hosp.race_mask_checks(
            COUNT, [KEY_METRIC, CRUDE, COUNT], [COUNT], total_where="cause = 'all'"
        ),
        {
            "name": "covid_19_zero_before_2020",
            "description": "covid_19 has no stays before 2020.",
            "dimension": "accuracy",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE cause = 'covid_19' AND "
                f"year < 2020 AND {COUNT} <> 0"
            ),
            "mustBe": 0,
        },
        {
            "name": "tract_geoid_always_null",
            "description": "State and county rows only.",
            "dimension": "consistency",
            "query": "SELECT COUNT(*) FROM {object} WHERE tract_geoid IS NOT NULL",
            "mustBe": 0,
        },
        {
            "name": "year_from_2000",
            "description": "No health topic goes back before 2000.",
            "dimension": "consistency",
            "query": "SELECT COUNT(*) FROM {object} WHERE year < 2000",
            "mustBe": 0,
        },
    ]


def emit_contract(codes: dict[str, dict[str, int]], f: dict) -> None:
    """Emit the ODCS contract for the gold this run just wrote."""
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=description_text(),
        title=TITLE,
        summary=SUMMARY,
        columns=column_specs(codes, f),
        source=(
            f"{rt.SOURCE}, Hospital Discharges (OASIS Detailed Causes; Georgia "
            f"Hospital Association billing data); {rt.POPULATION_SOURCE}"
        ),
        source_url=SOURCE_URL,
        update_frequency="annual",
        year_range=(EXPECTED_YEARS[0], EXPECTED_YEARS[-1]),
        limitations=limitations_text(f),
        usage=USAGE,
        quality_checks=quality_checks(),
        # OASIS withholds rates (never counts): NULL means withheld or not
        # computable; a 0 count is a real zero (OASIS's null cell).
        suppressed_to_null=True,
        zero_is_real=True,
        pooled_min_count=rt.pooled_min_count("stays"),
        non_additive=[
            {
                "column": "cause",
                "reason": (
                    f"Causes nest: each of the {NUM_GROUPS} groups contains the "
                    "causes listed in it and all contains every stay, so stays "
                    "summed across causes count the same stays more than once; "
                    f"{POPULATION} is the place and group's whole population, "
                    "repeated on every cause row."
                ),
            }
        ],
        pooled_rates=[{"column": CRUDE, "numerator": COUNT, "denominator": POPULATION}],
        search_aliases={
            "en": [
                "hospital stays",
                "hospital admissions",
                "inpatient stays",
                "reasons for hospitalization",
                "asthma hospitalizations",
                "heart attack hospitalizations",
                "stroke hospitalizations",
                "diabetes hospitalizations",
                "cancer hospitalizations",
                "medical admissions",
            ],
            "es": [
                "estadías en hospitales",
                "hospitalizaciones",
                "ingresos hospitalarios",
                "motivos de hospitalización",
                "hospitalizaciones por asma",
                "ataque al corazón",
                "derrame cerebral",
                "hospitalizaciones por diabetes",
                "hospitalizaciones por cáncer",
                "cuidado médico hospital",
            ],
        },
    )


# =============================================================================
# 7. Pipeline
# =============================================================================


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    years = rt.check_bronze_years(RATE_TOPIC, EXPECTED_YEARS)
    combined, codes = build_gold(manifest, years)
    # The one §4b mask (rates on no population) ran in the helper's year
    # build and is on the manifest; nothing else is impossible on its scale.
    f = facts(combined, manifest)
    # Decision 13, after the pins and the no-population proof (they read the
    # published counts); the prose's figures about served rows follow it.
    combined, f["race_mask"] = mask_race(combined, manifest)
    f |= served_facts(combined)
    manifest.add_note("prose_facts", f)

    spike_result = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike_result.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike_result.details}")
    validate_output(combined, required_non_null=["year", "demographic", "cause"])

    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    # A year at a time: export_to_parquet sorts the frame it gets (a full
    # copy), and every file is one year's, so the bytes are the same.
    rt.export_by_year(combined, GOLD_DIR, RATE_TOPIC, years)
    manifest.write(GOLD_DIR)

    emit_contract(codes, f)

    # Free the gold frame first: the validator's DuckDB pass would otherwise
    # stack on it (the machine is shared).
    rows = combined.height
    del combined
    gc.collect()
    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete: {rows:,} rows")


if __name__ == "__main__":
    main()

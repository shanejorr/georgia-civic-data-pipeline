"""Transform OASIS emergency room visits into er_visits_by_cause.

Emergency room visits of Georgia residents that did not end in an inpatient
admission, by principal diagnosis, in OASIS's Detailed cause list (nested):
15 cause groups and the 68 causes listed under them, plus the all-causes
total, for Georgia and its 159 counties, 2002-2025: OASIS's age-adjusted ER
visit rate per 100,000 (key metric), its crude ER visit rate per 100,000, the
number of visits and OASIS's population, overall, by sex, and (from 2016) by
race and ethnicity (platform race groups).

Bronze: the shared directories ``data/bronze/health/oasis/dtt_er`` (the ER
module's GetData responses: the ``detailed`` cause batches of the ``none``,
``race-eth`` and ``sex`` requests) and ``data/bronze/health/oasis/
dtt_population`` (the Population module, for ``num_population``), both in
this topic's ``bronze:`` field. ``er_visits_by_payer`` reads the same ER
directory. The OASIS rate-topic helper ``_rate_topic.py`` does the reading,
decoding, race mapping, summary-row cross-checks, cell codes, population join
and no-population mask; the hospital module ``_hospital.py`` adds the ER
measures, the year loop with race groups only from 2016, the withheld
all-causes tally, the hospital cause tree and the shared hospital prose. This
file supplies the pins, facts, prose and quality checks, and the ER wording
where ``_hospital.py``'s is the discharge module's (below).

Measure-family verdict (§2a; the structure doc's Measure-Family Assessment,
SPLIT REQUIRED: this topic is family 1, "emergency room visit"): visits, the
crude ER visit rate and the age-adjusted ER visit rate measure the same event;
the population is the crude rate's denominator. Family 2, the deduplicated
measures (people, not visits), stays in bronze (decided by Shane 2026-10-27),
as do the significance flags and the percent measures. Payer rows are the
separate ``er_visits_by_payer`` topic; SES rows stay in bronze (decided
2026-10-27).

Key metric (§4c): ``age_adjusted_er_visit_rate_per_100k``
(``rate_per_population``), with **no ``metric_component``** (decided by Shane
2026-10-27, the precedent for every age-adjusted rate). ``pooled_rates``
declares ``er_visit_rate_per_100k`` = ``num_er_visits`` / ``num_population``
(x 100,000), which ``_rate_topic.check_crude_rate`` proves on every published
crude rate.

Decisions (the run report lists each as made here):

1. **Years 2002-2025**, everything bronze holds (OASIS's ER module starts in
   2002; ``RateTopic.first_year`` 2002), pinned as ``EXPECTED_YEARS``. OASIS
   marks no year provisional; 2025 was added on 2026-09-03 (catalog B3).
2. **An ER visit is one visit** to the emergency room of a Georgia
   non-federal hospital by a Georgia resident, by county of residence, that
   did **not** end in an inpatient admission: OASIS's definitions
   (DefMorb.html) count a patient "initially seen in an ER and ... admitted
   as an inpatient" as a discharge and say "Discharge data and ER data are
   mutually exclusive", so no visit here is a stay in
   ``hospital_discharges_by_cause``. Visits, not people (a person who visits
   twice counts twice); visits to other states' hospitals are not counted.
   Said in ``description`` and inside Data Talk's cut.
3. **The state row is OASIS's ``Georgia`` row**; ``County Summary`` and the
   ``Selected ... Total`` rows are cross-checks only (helper decision 3;
   manifest note ``summary_row_checks``).
4. **Causes nest** (``CauseList.nested``; the page's tree is checked by
   ``rt.check_page_cause_tree`` on the module's own ``causeGDDS.json``, the
   same tree as discharges). ``cause`` is ``non_additive``; there is no
   residual. Codes follow the hospital definitions (``_hospital``):
   ``self_harm`` and ``assault``, not ``suicide`` / ``homicide``.
5. **Race groups only from 2016.** OASIS's ER data has no ethnicity before
   2016 (every visit ``Unknown``), so 2002-2015 carry ``all``, ``male`` and
   ``female`` only; their race x ethnicity responses are not read
   (``_hospital.build_gold``), and ``_hospital.check_ethnicity_unrecorded``
   proves on every run that no place has a Hispanic or non-Hispanic visit in
   those years. A judgment item (alternative: keep the rows, NULL).
6. **Unknown ethnicity from 2016** (5.9%-16.4% of Georgia's visits a year; up
   to 98% of a county's) counts only in ``race_unknown``, so race-group counts
   and rates run low; caveated inside Data Talk's cut. Where it is more than
   20% of a county-year's visits, the race groups are masked (decision 14).
7. **The age-adjusted rate of all causes is withheld** by OASIS (code -3) for
   2-84 counties a year, never for Georgia (decided by Shane 2026-10-27 for
   both hospital modules): NULL, with an ER ``null_meaning`` and a
   ``limitations`` sentence inside the cut; the crude rate is published
   there on every all, male and female row but Clinch County's women in
   2012-2014, whose visits outnumber them (OASIS withholds both rates; pinned
   and checked, data-review-claude Fix 1). ``_hospital.withheld_total_facts``
   stops the run on any other code; ``facts`` stops it if Georgia's is ever
   withheld.
8. **OASIS never suppresses a visit count** (``rt.finish_year`` stops
   otherwise), so ``race_unknown`` undoes no suppression.
9. **Demographics, cell codes, the no-population mask** as in the pilot
   (helper decisions 2, 4 and 7). As for discharges, OASIS codes the
   age-adjusted rate itself (``-2``) on no-population rows, so the mask
   touches only the crude rate (checked in ``facts``).
10. **Pinned figures**: every number the prose quotes is pinned (``PINS``,
    ``ICD_SHIFT``, ``ONE_YEAR_DROPS``) or computed from gold and checked
    (``facts``).
11. **``cause`` declares its 84 values** (``CauseList.valid_values``).
12. **ICD-10-CM breaks** (October 2015): the shifting causes are pinned and
    named in ``limitations`` (``ICD_SHIFT``, chosen from the ER data: they
    differ from the discharge module's). ``lack_of_oxygen_to_the_fetus``
    (P20-P21, absent from ICD-10-CM) has no rows from 2016 (Shane,
    2026-10-29, decision 1: drop a row when no value can exist;
    ``_hospital.no_icd10cm_rules``, as in the discharge topic). ``sids`` is
    also 0 in every place from 2016, but R95 is in ICD-10-CM, so a visit
    could carry it: kept as published (0), caveated and held by a check.
13. **Reporting gaps kept as published** (inherit the publisher): eleven
    county-years whose all-cause visits fall below half the mean of the years
    either side (``ONE_YEAR_DROPS``: Walker, Catoosa and Dade 2007 the
    largest), and Washington County's level through 2006, look like a
    hospital's ER records missing (our reading; OASIS documents only Hart
    2012 and Candler 2013, for discharges). Pinned
    (``_hospital.ER_ONE_YEAR_DROPS``, shared with preventable_er_visits) and
    caveated, not masked; a judgment item.
14. **Race rows where race or ethnicity is mostly unknown** (Shane,
    2026-10-29, decision 3): in a county-year whose race_unknown share of
    all visits (cause = 'all') is above 20%, every known race group's count
    and both rates are NULL, on every cause (``_hospital.mask_unknown_race``;
    manifest note ``unknown_race_masked_place_years``); the row, its
    population and the all, sex and race_unknown rows stay. Georgia is never
    masked. The sums leave the masked rows out; two checks hold the mask,
    and two more keep the race groups' county visits tested (Georgia minus
    the unmasked counties lies between 0 and the masked counties' known-race
    visits per group, and equals them summed over the seven groups).

The ER wording is ``_hospital``'s, module-aware: the coverage sentence (an ER
visit; admitted visits are discharges), the withheld total's sentence,
reason and ``null_meaning`` lead (Georgia's ER rate is published every year;
no newborn birth stays) and the ``cause`` glosses. The reporting-gaps
sentence is this topic's (OASIS's issues page is about discharge data).

Reading: bronze is gzipped JSON API responses, which ``read_bronze_file``
does not read; each response goes through the shared decoder
(``_dtt.decode``), which raises unless the value count is exactly rows x
measures. Rows per response are on the manifest (``files_processed``), and
every decoded row not carried to gold is recorded as filtered with its
reason.

Memory: one response is decoded at a time and each year is finished before
the next is read (``_hospital.build_gold``); gold is exported a year at a
time (peak about 0.9 GB).

Dedup tie-break: a documented no-op. Each (year, place, group, cause) is
built once; ``sort_col`` = ``num_er_visits`` would keep the published count
if a key ever repeated, and the collision guard runs first.

§4b masks: the helper's no-population mask and the race mask (decision 14,
a quality mask like OASIS's suppression). Rates above 100,000 cannot
occur (OASIS codes a count above its population -3); counts are whole and
>= 0. Extreme-but-conceivable values are preserved as published (manifest
note ``prose_facts``).

Quality checks authored (§15b): crude rate = visits / population x 100,000;
rates NULL on 1-4 visits; zero visits -> rates 0 where published; no rate
where the population is 0; race_unknown has no population or rate;
population present and the same on every cause; the hierarchy
(``rt.cause_hierarchy_checks``); race groups (2016 on) and sexes, and their
populations, add to all; no race group before 2016; counties add to Georgia
(a race group with a masked county is bounded, and the seven summed exactly,
instead); the full grid of each year; covid_19 0 before 2020; Georgia's all-causes
age-adjusted rate published; no lack_of_oxygen_to_the_fetus row and sids 0
from 2016; the race mask both ways; tract_geoid NULL; year >= 2002. The sums
leave out the rows the race mask NULLs.

Usage:
    uv run python -m src.etl.health.oasis.er_visits_by_cause.transform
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

TOPIC = "er_visits_by_cause"
BRONZE_DIR = rt.OASIS_ROOT / "dtt_er"
GOLD_DIR = Path("data/gold/health/er_visits_by_cause")

# OASIS's ER module starts in 2002 (decision 1); a new year stops the run
# until the dated prose (2025 is the newest year) is updated.
FIRST_YEAR = 2002
EXPECTED_YEARS = tuple(range(FIRST_YEAR, 2026))
YEARS_TEXT = f"{EXPECTED_YEARS[0]}-{EXPECTED_YEARS[-1]}"
NEWEST_YEAR_ADDED = "2026-09-03"  # catalog B3 (OASIS update log)
RACE_FROM = hosp.ETHNICITY_FROM  # decision 5

MEASURES = hosp.ER_MEASURES
KEY_METRIC = MEASURES.adjusted_col
CRUDE = MEASURES.crude_col
COUNT = MEASURES.count_col
POPULATION = rt.POPULATION_COL
EVENT = "visits"  # the plural noun the shared prose uses

# =============================================================================
# 2. The cause list (the hospital Detailed list, nested)
# =============================================================================

CAUSES = hosp.hospital_detailed_causes()
GROUPS: dict[str, list[str]] = {g: list(c) for g, c in CAUSES.groups.items()}
NUM_GROUPS = len(GROUPS)  # 15
NUM_CHILDREN = len(CAUSES.listed_codes)  # 68
NUM_CAUSES = len(CAUSES.codes)  # 84, all included
RATE_TOPIC = rt.RateTopic(
    module="er",
    bronze_dir=BRONZE_DIR,
    measures=MEASURES,
    causes=CAUSES,
    first_year=FIRST_YEAR,
)

# =============================================================================
# 3. Gold schema
# =============================================================================

METRIC_COLUMNS = RATE_TOPIC.metric_columns  # key metric, crude, count, population
STANDARD_COLUMNS = RATE_TOPIC.standard_columns
TARGET_TYPES = RATE_TOPIC.target_types
NATURAL_KEYS = RATE_TOPIC.natural_keys
NUM_PLACES = 160  # Georgia + 159 counties
EARLY_DEMOGRAPHICS = ("all", *rt.SEX_GROUPS)  # before RACE_FROM (decision 5)
# Decision 12: the cause ICD-10-CM cannot record, dropped from 2016.
DROP = hosp.no_icd10cm_rules(EXPECTED_YEARS)


def _rows_in(year: int) -> int:
    """Gold rows of a year: places x groups of the era x causes kept."""
    groups = len(rt.DEMOGRAPHICS) if year >= RACE_FROM else len(EARLY_DEMOGRAPHICS)
    causes = NUM_CAUSES - sum(1 for r in DROP if r.applies(year))
    return NUM_PLACES * groups * causes


ROWS_BY_YEAR = {y: _rows_in(y) for y in EXPECTED_YEARS}

# =============================================================================
# 4. Pinned figures (Georgia unless a FIPS is given; rates at OASIS's 0.1).
#    A re-pull that moves one stops the run.
# =============================================================================

DADE, CATOOSA, QUITMAN, WALKER = "13083", "13047", "13239", "13295"
HART, CANDLER, WASHINGTON, HOUSTON = "13147", "13043", "13303", "13153"
THOMAS = "13275"

GEORGIA_2024 = {COUNT: 4_030_949, CRUDE: 35_977.1, KEY_METRIC: 36_150.7}
# Counties beside out-of-state hospitals (Chattanooga, Tennessee; Eufaula,
# Alabama): all-cause crude rates in 2024, quoted in limitations.
BORDER_2024 = {
    DADE: ("Dade", 3_122.1),
    CATOOSA: ("Catoosa", 10_455.7),
    QUITMAN: ("Quitman", 7_146.0),
}
# The COVID-19 drop in visits (Georgia, all causes).
COVID_DROP = {2019: 4_159_155, 2020: 3_246_307}

# County-years whose all-cause visits fall below half the mean of the years
# either side: pinned in _hospital.ER_ONE_YEAR_DROPS (shared with
# preventable_er_visits) and checked in `facts`, so a re-pull that changes the
# set stops the run (decision 13).
ONE_YEAR_DROPS = hosp.ER_ONE_YEAR_DROPS
WALKER_VISITS = {2006: 15_713, 2007: 1_512, 2008: 15_927}
CANDLER_VISITS = {2012: 5_481, 2013: 1_854, 2014: 6_918}
HART_VISITS = {2011: 9_654, 2012: 5_124}
# Washington County's visits run 1,525-1,992 a year through 2006 and
# 7,999-12,088 from 2007 (checked in `facts`).
WASHINGTON_THROUGH_2006 = (1_525, 1_992)
WASHINGTON_FROM_2007 = (7_999, 12_088)
# Six southwest Georgia counties whose cancer and anemia visits run many times
# their other years' in 2011-2013 (kept as published; checked in `facts`):
# Thomas County's cancer visits, and the six's share of Georgia's in 2011.
SOUTHWEST_COUNTIES = {
    "13027": "Brooks",
    "13071": "Colquitt",
    "13087": "Decatur",
    "13131": "Grady",
    "13205": "Mitchell",
    THOMAS: "Thomas",
}
THOMAS_CANCERS = {2010: 12, 2012: 510, 2014: 31}
SOUTHWEST_CANCERS_2011 = 1_353
GEORGIA_CANCERS_2011 = 3_606

# Small race groups whose visits outnumber their Census population: OASIS
# withholds the crude rate (-3). Houston County's multiracial residents in
# 2017; Georgia's native_american crude rate in 2021 against 2024.
HOUSTON_MULTIRACIAL_2017 = {COUNT: 35_151, POPULATION: 5_559, CRUDE: None}
NATIVE_AMERICAN_RATE = {2021: 65_505.3, 2024: 36_640.3}
# The only all, male or female rows whose visits outnumber the group (OASIS
# withholds both rates, -3): Clinch County's women, 2012-2014 (visits,
# population). Checked in `facts` (data-review-claude Fix 1), so the crude
# rate stands beside every other withheld all-cause age-adjusted rate of
# those groups.
CLINCH = "13065"
CLINCH_WOMEN = {2012: (3_647, 3_441), 2013: (3_470, 3_466), 2014: (3_513, 3_499)}
CLINCH_WOMEN_TEXT = (
    f"Clinch County's women in {min(CLINCH_WOMEN)}-{max(CLINCH_WOMEN)} "
    f"({CLINCH_WOMEN[2013][0]:,} visits, {CLINCH_WOMEN[2013][1]:,} women in 2013)"
)

# lack_of_oxygen_to_the_fetus (P20-P21, codes ICD-10-CM does not have) and
# sids are 0 in every place from 2016 (quality checks hold it); Georgia's
# last visits, quoted in limitations.
NO_ICD10CM_CAUSE = hosp.NO_ICD10CM_CAUSE
NO_ICD10CM_LAST = {2014: 1, 2015: 3}
SIDS_LAST = {2014: 4, 2015: 3}


def _county_pin(fips: str, year: int, demographic: str = "all", **values) -> dict:
    return {
        "county_fips": fips,
        "year": year,
        "demographic": demographic,
        "cause": "all",
    } | values


PINS = [
    rt.state_pin(2024, "all", **GEORGIA_2024),
    *(rt.state_pin(y, "all", **{COUNT: n}) for y, n in COVID_DROP.items()),
    *(_county_pin(f, 2024, **{CRUDE: rate}) for f, (_, rate) in BORDER_2024.items()),
    *(_county_pin(WALKER, y, **{COUNT: n}) for y, n in WALKER_VISITS.items()),
    *(_county_pin(CANDLER, y, **{COUNT: n}) for y, n in CANDLER_VISITS.items()),
    *(_county_pin(HART, y, **{COUNT: n}) for y, n in HART_VISITS.items()),
    _county_pin(HOUSTON, 2017, "multiracial", **HOUSTON_MULTIRACIAL_2017),
    *(
        _county_pin(
            CLINCH,
            y,
            "female",
            **{COUNT: n, POPULATION: p, CRUDE: None, KEY_METRIC: None},
        )
        for y, (n, p) in CLINCH_WOMEN.items()
    ),
    *(
        rt.state_pin(y, "native_american", **{CRUDE: rate})
        for y, rate in NATIVE_AMERICAN_RATE.items()
    ),
    rt.state_pin(2021, "all", "covid_19", **{COUNT: 163_781}),
    *(
        _county_pin(THOMAS, y, **{COUNT: n}) | {"cause": "cancers"}
        for y, n in THOMAS_CANCERS.items()
    ),
    rt.state_pin(2011, "all", "cancers", **{COUNT: GEORGIA_CANCERS_2011}),
    *(
        rt.state_pin(y, "all", NO_ICD10CM_CAUSE, **{COUNT: n})
        for y, n in NO_ICD10CM_LAST.items()
    ),
    *(rt.state_pin(y, "all", "sids", **{COUNT: n}) for y, n in SIDS_LAST.items()),
]

# The ICD-10-CM switch (October 2015): Georgia ER visits in 2014 (ICD-9-CM)
# and 2017 (ICD-10-CM) for the causes whose series break in the ER data
# (they differ from the discharge module's: hypertension and perinatal
# infections do not break here; substance use and HIV do).
ICD_SHIFT: dict[str, tuple[int, int]] = {
    "substance_use_disorders": (4_329, 38_036),
    "other_mental_and_behavioral_disorders": (102_578, 76_127),
    "hypertensive_heart_disease": (221, 4_654),
    "hypertensive_heart_and_chronic_kidney_disease": (106, 3_242),
    "hiv_disease": (593, 293),
    "respiratory_distress_syndrome": (16, 88),
    "accidental_shooting": (1_272, 2_005),
    "other_chronic_lower_respiratory_diseases": (
        hosp.ER_CLRD_VISITS[2014],
        hosp.ER_CLRD_VISITS[2017],
    ),
    # Steps in 2016 that stay (part of the poisoning rise may be the real
    # 2016-2017 overdose rise).
    "unintentional_poisoning": (8_806, 13_361),
    "alcoholic_liver_disease": (312, 567),
}

# =============================================================================
# 5. Pipeline steps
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


def _all_cause(gold: pl.DataFrame, *, counties: bool) -> pl.DataFrame:
    """The ``all`` group's all-cause rows of Georgia or of the counties."""
    place = pl.col("county_fips").is_not_null()
    return gold.filter(
        (place if counties else ~place)
        & (pl.col("demographic") == "all")
        & (pl.col("cause") == "all")
    )


def one_year_drops(gold: pl.DataFrame) -> pl.DataFrame:
    """County-years whose all-cause visits fall below half the mean of the
    years either side (decision 13; ``_hospital.one_year_drops``), with those
    neighbors' mean."""
    return hosp.one_year_drops(_all_cause(gold, counties=True), COUNT)


def _check_reporting_gaps(gold: pl.DataFrame) -> None:
    """Stop unless the pinned drop set and Washington's level are as quoted."""
    hosp.check_one_year_drops(_all_cause(gold, counties=True), COUNT)
    washington = _all_cause(gold, counties=True).filter(
        pl.col("county_fips") == WASHINGTON
    )
    for early, span in ((True, WASHINGTON_THROUGH_2006), (False, WASHINGTON_FROM_2007)):
        part = washington.filter((pl.col("year") <= 2006) == early)[COUNT]
        if (int(part.min()), int(part.max())) != span:
            raise ValueError(f"Washington visits moved: {part.to_list()} not {span}")


def _crude_over_population(
    gold: pl.DataFrame, codes: dict[str, dict[str, int]]
) -> dict[str, int]:
    """Rows whose visits outnumber the group (crude rate withheld, -3): all of
    the crude -3 codes, and only Clinch County's women among the all, male
    and female rows (data-review-claude Fix 1). Stops the run otherwise."""
    over = gold.filter(
        pl.col(CRUDE).is_null()
        & (pl.col(POPULATION) > 0)
        & (pl.col(COUNT) > pl.col(POPULATION))
    )
    big = over.filter(pl.col("demographic").is_in(EARLY_DEMOGRAPHICS))
    found = set(big.select("county_fips", "year", "demographic").iter_rows())
    want = {(CLINCH, y, "female") for y in CLINCH_WOMEN}
    if over.height != codes[CRUDE].get("-3", 0) or found != want:
        raise ValueError(
            f"crude rates withheld on visits over population: {over.height} rows "
            f"against {codes[CRUDE].get('-3', 0)} -3 codes; all/sex rows {found}, "
            f"not {want}: revisit CLINCH_WOMEN and the prose"
        )
    return {
        "crude_rate_count_over_population_rows": over.height,
        "crude_rate_count_over_population_race_group_rows": over.height - big.height,
    }


def facts(
    gold: pl.DataFrame, manifest: TransformManifest, codes: dict[str, dict[str, int]]
) -> dict:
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
    _check_reporting_gaps(gold)
    southwest = gold.filter(
        pl.col("county_fips").is_in(list(SOUTHWEST_COUNTIES))
        & (pl.col("year") == 2011)
        & (pl.col("demographic") == "all")
        & (pl.col("cause") == "cancers")
    )[COUNT].sum()
    if southwest != SOUTHWEST_CANCERS_2011:
        raise ValueError(f"southwest Georgia's 2011 cancer visits moved: {southwest}")
    state_all = gold.filter(
        pl.col("county_fips").is_null() & (pl.col("demographic") == "all")
    )
    # Visits in none of the 15 groups (Georgia): all minus the groups.
    ungrouped = (
        state_all.group_by("year")
        .agg(
            total=pl.col(COUNT).filter(pl.col("cause") == "all").first(),
            groups=pl.col(COUNT).filter(pl.col("cause").is_in(list(GROUPS))).sum(),
        )
        .with_columns(share=(pl.col("total") - pl.col("groups")) / pl.col("total"))
        .sort("year")
    )
    # Share of each group's visits its listed causes cover (Georgia, all years).
    coverage = {}
    for group, children in GROUPS.items():
        if not children:
            continue
        g = state_all.filter(pl.col("cause") == group)[COUNT].sum()
        c = state_all.filter(pl.col("cause").is_in(children))[COUNT].sum()
        coverage[group] = round(c / g, 4) if g else None
    # The no-population mask: the manifest's crude-rate total is exactly the
    # gold rows with no population and no visits, all NULL now. OASIS codes
    # the age-adjusted rate -2 on those rows (no population in some age
    # group) instead of showing 0, so the mask finds nothing to NULL there (0
    # is checked, so a change shows).
    masked = rt.no_population_masked(manifest, MEASURES)
    no_pop = gold.filter((pl.col(POPULATION) == 0) & (pl.col(COUNT) == 0))
    left = no_pop.filter(pl.col(KEY_METRIC).is_not_null() | pl.col(CRUDE).is_not_null())
    if left.height or masked != {CRUDE: no_pop.height, KEY_METRIC: 0}:
        raise ValueError(
            f"no-population mask: manifest {masked}, gold {no_pop.height} rows "
            f"({left.height} still with a rate)"
        )
    over = _crude_over_population(gold, codes)
    out = {
        "withheld": hosp.withheld_total_facts(manifest, state_every_year=False),
        **hosp.ethnicity_facts(gold, MEASURES),
        "ungrouped_share_min": round(float(ungrouped["share"].min()), 4),
        "ungrouped_share_max": round(float(ungrouped["share"].max()), 4),
        "ungrouped_share_by_year": {
            str(y): round(s, 4)
            for y, s in ungrouped.select("year", "share").iter_rows()
        },
        "listed_share_of_group_georgia_all_years": coverage,
        **over,
        "no_population_masked": masked,
        "no_population_masked_by_demographic": dict(
            sorted(no_pop.group_by("demographic").len().iter_rows())
        ),
        "one_year_drops": [
            {"county_fips": f, "year": y, COUNT: n, "neighbors_mean": m}
            for f, y, n, m in one_year_drops(gold)
            .select("county_fips", "year", COUNT, "neighbors")
            .iter_rows()
        ],
    }
    manifest.add_note("prose_facts", out)
    return out


def served_facts(gold: pl.DataFrame) -> dict:
    """Figures the prose quotes about the served (race-masked) gold."""
    # Rows with visits whose key metric OASIS withholds or cannot compute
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
    """Decision 14 on the finished gold: the share on all causes."""
    return hosp.mask_unknown_race(
        gold,
        manifest,
        count=COUNT,
        columns=[KEY_METRIC, CRUDE, COUNT],
        total=pl.col("cause") == "all",
    )


# =============================================================================
# 6. Contract prose
# =============================================================================

TITLE = "Emergency Room Visits by Cause (OASIS Detailed Causes, Nested)"
SUMMARY = (
    "Age-adjusted and crude emergency room visit rates and ER visits not ending "
    "in admission, by principal diagnosis (OASIS detailed causes: 15 groups and "
    "the causes within them), sex, and race and ethnicity from 2016, Georgia and "
    f"its counties, {YEARS_TEXT} (DPH OASIS)."
)
SOURCE_URL = "https://oasis.state.ga.us/dtt/er"


def _drops_text() -> str:
    """The pinned one-year drops, grouped by year: 'Walker, Catoosa and Dade
    2007'."""
    by_year: dict[int, list[str]] = {}
    for (_, year), name in ONE_YEAR_DROPS.items():
        by_year.setdefault(year, []).append(name)

    def _names(names: list[str]) -> str:
        return (
            names[0] if len(names) == 1 else f"{', '.join(names[:-1])} and {names[-1]}"
        )

    return ", ".join(f"{_names(n)} {y}" for y, n in sorted(by_year.items()))


def reporting_gaps_sentence() -> str:
    """The ER counterpart of ``hosp.REPORTING_GAPS_SENTENCE`` (whose gaps are
    OASIS's notes on discharge data): the gaps the ER data shows, pinned."""
    w, c, h = WALKER_VISITS, CANDLER_VISITS, HART_VISITS
    lo, hi = WASHINGTON_THROUGH_2006
    lo2, hi2 = WASHINGTON_FROM_2007
    return (
        "Some counties' visits drop for one year and recover, which looks like a "
        "hospital's ER records missing (our reading; kept as published, and in "
        f"Georgia's total): the {len(ONE_YEAR_DROPS)} county-years under half the "
        f"mean of the years either side are {_drops_text()} (Walker: {w[2006]:,} "
        f"visits in 2006, {w[2007]:,} in 2007, {w[2008]:,} in 2008; Candler: "
        f"{c[2012]:,}, {c[2013]:,} and {c[2014]:,} in 2012-2014, and OASIS notes "
        "Candler's hospital did not report discharges in 2013); Washington's visits "
        f"run {lo:,}-{hi:,} a year through 2006 and {lo2:,}-{hi2:,} from 2007. "
        "OASIS also notes, for discharges, that Hart County Hospital closed in "
        "July 2012 without reporting that year; Hart's ER visits drop too "
        f"({h[2011]:,} in 2011, {h[2012]:,} in 2012). Compare a county's years "
        f"with care ({hosp.HOSPITAL_ISSUES_URL})."
    )


def southwest_sentence() -> str:
    """The 2011-2013 cancer and anemia spike in six southwest Georgia
    counties (pinned; after the cut)."""
    names = sorted(SOUTHWEST_COUNTIES.values())
    t = THOMAS_CANCERS
    if len(names) != 6:
        raise ValueError("the southwest sentence says six counties")
    return (
        f"Six southwest Georgia counties ({', '.join(names[:-1])} and "
        f"{names[-1]}) show cancer and anemia visits many times their other "
        f"years' in 2011-2013 (Thomas County's cancer visits: {t[2010]} in 2010, "
        f"{t[2012]} in 2012, {t[2014]} in 2014; the six had "
        f"{SOUTHWEST_CANCERS_2011:,} of Georgia's {GEORGIA_CANCERS_2011:,} cancer "
        "visits in 2011): kept as published, probably a recording change (our "
        "reading)."
    )


def description_text() -> str:
    return (
        "Emergency room visits of Georgia residents that did not end in an "
        "inpatient admission, by principal diagnosis, in Georgia DPH OASIS's "
        f"Detailed cause list, nested: {NUM_GROUPS} cause groups (such as "
        "respiratory diseases, mental and behavioral disorders or external "
        f"causes) and the {NUM_CHILDREN} specific causes listed within them, plus "
        "all causes. Groups contain their causes, so causes never add up. A visit "
        "is one ER visit at a Georgia non-federal hospital, by the patient's "
        "county of residence: a person who visits twice counts twice. A visit "
        "that ends in admission is counted only as a hospital discharge "
        "(hospital_discharges_by_cause): OASIS keeps the two mutually exclusive. "
        f"Georgia and each of its 159 counties, {YEARS_TEXT}, overall and by sex, "
        f"and by race and ethnicity from {RACE_FROM}: the age-adjusted ER visit "
        "rate per 100,000 (key metric), the crude ER visit rate per 100,000, the "
        "number of visits and the population. Use it to look up ER visits for one "
        "condition, such as asthma, diabetes, falls, motor vehicle crashes, "
        "assault, self-harm, poisoning or COVID-19. Payer mix is "
        "er_visits_by_payer, which counts the same visits: never add across the "
        "two."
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
    na = NATIVE_AMERICAN_RATE
    hm = HOUSTON_MULTIRACIAL_2017
    return (
        "ER visits by Georgia residents at Georgia's non-federal hospitals, by "
        "home county, not ending in admission (those are "
        "hospital_discharges_by_cause): a person who visits twice counts twice; "
        "out-of-state visits are missing, so border counties look low. Causes "
        f"nest: never add them. {hosp.withheld_total_sentence(w, CRUDE)} Race "
        f"groups start "
        f"in {RACE_FROM} and run low (unknown ethnicity is only in race_unknown; "
        "NULL above 20%). "
        "Some counties' visits drop for a year (missing hospital "
        "records, our reading): compare a county's years with care. OASIS "
        "withholds rates on 1-4 visits (NULL here). "
        f"{rt.AGE_ADJUSTED_SENTENCE} {rt.SUPPRESSION_SENTENCE} "
        f"{hosp.NO_POPULATION_SENTENCE} {hosp.withheld_total_reason('er', w)} "
        f"{without:.0%} of the other rows with at least one visit have no "
        "age-adjusted rate, mostly 1-4 visits in small counties, small groups and "
        f"rare causes. {hosp.ER_COVERAGE_SENTENCE} Counties beside out-of-state "
        "hospitals "
        "(Chattanooga, Tennessee; Eufaula, Alabama) show it most: all-cause crude "
        f"rates per 100,000 in 2024 of {border}, against Georgia's "
        f"{GEORGIA_2024[CRUDE]:,} (our reading: their residents use those "
        f"hospitals). {reporting_gaps_sentence()} {southwest_sentence()} "
        f"{hosp.ethnicity_sentence(f, EVENT)} Small race groups' rates can also "
        "run implausibly high where hospital records and the Census estimates "
        f"classify race differently: OASIS withholds the crude rate on "
        f"{f['crude_rate_count_over_population_race_group_rows']:,} race-group "
        "rows whose visits outnumber the group's residents (Houston County's "
        f"multiracial residents in 2017: {hm[COUNT]:,} visits, population "
        f"{hm[POPULATION]:,}), and Georgia's native_american crude rate is "
        f"{na[2021]:,} in 2021 against {na[2024]:,} in 2024. Visits outnumber "
        f"the group on no all, male or female row but {CLINCH_WOMEN_TEXT}: OASIS "
        "withholds both rates there. "
        f"{race_mask_sentence(f)} "
        f"{RACE_DETAIL} {hosp.ICD10CM_SENTENCE}, 2015 mixing "
        f"both: Georgia's {shift}. {NO_ICD10CM_CAUSE} has no rows from "
        f"{hosp.NO_ICD10CM_FROM} (Georgia: {NO_ICD10CM_LAST[2014]} visit in 2014, "
        f"{NO_ICD10CM_LAST[2015]} in 2015): OASIS defines it as P20-P21, codes "
        "ICD-10-CM does not have, so no visit can carry it (rows dropped, not "
        "served as zeros). sids is 0 in every place from 2016 (Georgia: "
        f"{SIDS_LAST[2014]} visits in 2014, {SIDS_LAST[2015]} in 2015; the break "
        "is undocumented, and ICD-10-CM has R95, so its 0s are kept as "
        "published): its 0s from 2016 are probably not real absences (our "
        "reading). Neither has a series after 2015. Within a group the "
        "listed causes never overlap but need not add up to it: they do exactly "
        f"only in {', '.join(CAUSES.complete_groups)}; elsewhere the rest of the "
        "group is in no listed cause (heart failure in "
        f"major_cardiovascular_diseases, for example). The {NUM_GROUPS} groups "
        f"never overlap either, and {lo:.0%} to {hi:.0%} of Georgia's visits a "
        "year are in none of them, such as symptoms without a diagnosis (chest "
        "or abdominal pain), pregnancy, and skin, eye and ear conditions (our "
        "reading: OASIS's list has no group for them). Visits fell from "
        f"{COVID_DROP[2019]:,} in 2019 to {COVID_DROP[2020]:,} in 2020 (the "
        f"COVID-19 pandemic). {SEX_SPECIFIC_SENTENCE} {POPULATION_SENTENCE} "
        f"{EXPECTED_YEARS[-1]}, the newest year, was added to OASIS on "
        f"{NEWEST_YEAR_ADDED}; OASIS marks no year provisional. "
        f"{hosp.counties_add_up_sentence(RACE_FROM)} {hosp.NOT_SERVED_SENTENCE} "
        "tract_geoid is always NULL."
    )


def race_mask_sentence(f: dict) -> str:
    """Decision 14 (after the cut): the shared sentence and its figures."""
    m = f["race_mask"]
    return (
        f"{rt.UNKNOWN_RACE_SENTENCE.format(events=EVENT)} It applies to "
        f"{m['place_years']:,} county-years ({m['counties']} counties, never "
        "Georgia)."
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
    "averages across rows. For all causes OASIS withholds it in some counties: "
    f"use {CRUDE} there (published on every all, male and female row but "
    "Clinch County's women in 2012-2014). Causes nest, so never sum "
    f"{COUNT} or {POPULATION} "
    "across causes; for one cause, combine places or groups by adding the "
    f"counts of rows that have one: SUM({COUNT}) * 100000 / SUM({POPULATION}) "
    f"over rows where {COUNT} is not NULL is their crude rate (pooled_rates), "
    f"equal to {CRUDE} on a single row where OASIS publishes it. "
    f"{hosp.RACE_POOL_SENTENCE} Compare causes only within "
    "one level: the 15 groups with each other, or the causes listed in one "
    f"group. Pin demographic = 'all' and cause = 'all' for totals; race groups "
    f"exist from {RACE_FROM}. These are visits, not people, and leave out visits "
    "that ended in admission (hospital_discharges_by_cause has those). "
    "er_visits_by_payer counts the same visits by payer: never add figures "
    "across the two. Read directly with DuckDB over Parquet."
)


def cause_description() -> str:
    """The ``cause`` column description with the ER glosses
    (``_hospital.cause_description``, shared with er_visits_by_payer)."""
    return hosp.cause_description(CAUSES, "er")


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
            "description": f"Calendar year of the visit, {YEARS_TEXT}.",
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
                f"{RACE_FROM} (OASIS's ER data has no ethnicity before) the race "
                "groups hispanic (any race) and non-Hispanic white, black, asian, "
                "native_american (American Indian or Alaska Native), "
                "pacific_islander (Native Hawaiian or Other Pacific Islander) and "
                "multiracial, plus race_unknown (our calculation: all minus those "
                "seven; mostly visits of unknown ethnicity). "
                f"{hosp.RACE_ADD_UP_CLAUSE}, and so do male and female. Where "
                "race or ethnicity "
                "is unknown for more than 20% of a county-year's visits, the race "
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
            "description": cause_description(),
        },
        {
            "name": KEY_METRIC,
            "type": "float64",
            "unit": "rate_per_population",
            "key_metric": True,
            "short_description": "ER visits per 100,000 residents, adjusted for age",
            "null_meaning": hosp.adjusted_null_meaning(
                codes[KEY_METRIC],
                w,
                module="er",
                no_population=masked[KEY_METRIC],
                crude_exceptions=CLINCH_WOMEN_TEXT,
            )
            + " "
            + hosp.race_mask_null_meaning(f["race_mask"], EVENT),
            "description": (
                "OASIS's age-adjusted ER visit rate: ER visits not ending in "
                "admission per 100,000 residents of the place and group, weighted "
                "by the year 2000 U.S. standard million, the fair comparison "
                "across places, groups and years with different age mixes. Never "
                "add or average it across rows. NULL on cause = 'all' for "
                f"{w['counties_withheld_min']}-{w['counties_withheld_max']} "
                f"counties a year (OASIS withholds it; use {CRUDE}); Georgia's is "
                f"published (2024, all causes: {GEORGIA_2024[KEY_METRIC]:,}). 0 "
                "where the group had no visits; NULL where it has no residents "
                f"in the place ({POPULATION} 0). The highest, "
                f"{top[KEY_METRIC]:,.1f} ({hosp.tied_text(top)}, "
                f"{top['demographic']}, county {top['county_fips']}, "
                f"{top['year']}: {top[COUNT]:,} visits"
                f"{' each' if top['tied'] else ''}), is preserved as published."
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
                "OASIS's crude ER visit rate: visits per 100,000 residents of the "
                f"place and group ({COUNT} / {POPULATION} x 100,000). Combine "
                f"places or groups as SUM({COUNT}) * 100000 / SUM({POPULATION}) "
                "over rows with a count, within one cause (a race group pooled "
                "over counties leaves out the county-years the race mask NULLs, "
                "so it is not Georgia's). 0 where the group had no visits; NULL "
                "where it "
                f"has no residents in the place ({POPULATION} 0). Georgia 2024, "
                f"all causes: {GEORGIA_2024[CRUDE]:,}."
            ),
        },
        {
            "name": COUNT,
            "type": "int64",
            "unit": "count",
            "null_meaning": hosp.race_mask_null_meaning(f["race_mask"], EVENT),
            "description": (
                "ER visits of residents of the place and group that did not end "
                "in admission, whose principal diagnosis is in the cause or "
                "group: a person who visits twice counts twice. OASIS publishes "
                "every count, however small; NULL only by the race mask. A "
                "group's count includes "
                "its listed causes, so never sum across causes. race_unknown is "
                "our subtraction from OASIS's counts. Georgia 2024, all causes: "
                f"{GEORGIA_2024[COUNT]:,}."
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
# 7. Quality checks (§15b)
# =============================================================================


def _zero_from_2016_check(cause: str, why: str) -> dict:
    return {
        "name": f"{cause}_zero_from_2016",
        "description": (
            f"{cause} ({why}) is 0 in every place and group from 2016; a re-pull "
            "that fills it must revisit the prose."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE cause = '{cause}' "
            f"AND year >= 2016 AND {COUNT} <> 0"
        ),
        "mustBe": 0,
    }


def quality_checks() -> list[dict]:
    known = list(rt.KNOWN_RACE_GROUPS)
    race_era = f"year >= {RACE_FROM}"
    rates = f"({CRUDE} IS NOT NULL OR {KEY_METRIC} IS NOT NULL)"
    early = ", ".join(f"'{d}'" for d in EARLY_DEMOGRAPHICS)
    return [
        {
            "name": "crude_rate_is_visits_over_population",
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
            "name": "rates_withheld_on_1_to_4_visits",
            "description": "OASIS withholds rates on 1-4 visits: both rates NULL.",
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {COUNT} BETWEEN 1 AND 4 "
                f"AND {rates}"
            ),
            "mustBe": 0,
        },
        {
            "name": "zero_visits_zero_rates",
            "description": (
                "A group with no visits has rates of 0 where published; where it "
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
            "name": "georgia_all_causes_rates_published",
            "description": (
                "Georgia's all-cause age-adjusted and crude rates are published "
                "every year, overall and for each sex (OASIS withholds the "
                "age-adjusted one only for some counties)."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE county_fips IS NULL AND "
                "cause = 'all' AND demographic IN ('all', 'male', 'female') AND "
                f"({KEY_METRIC} IS NULL OR {CRUDE} IS NULL)"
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
                f"Before {RACE_FROM} OASIS's ER data has no ethnicity, so only "
                "all, male and female rows exist."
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
            "County visits add up to Georgia's row (a race group with a masked "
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
                f"rows from {hosp.NO_ICD10CM_FROM}: no visit can carry it; a "
                "re-pull with visits must revisit the drop."
            ),
        ),
        *hosp.race_mask_checks(
            COUNT, [KEY_METRIC, CRUDE, COUNT], [COUNT], total_where="cause = 'all'"
        ),
        _zero_from_2016_check("sids", "an undocumented break"),
        {
            "name": "covid_19_zero_before_2020",
            "description": "covid_19 has no visits before 2020.",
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
            "name": "year_from_2002",
            "description": "OASIS's ER module starts in 2002.",
            "dimension": "consistency",
            "query": f"SELECT COUNT(*) FROM {{object}} WHERE year < {FIRST_YEAR}",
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
            f"{rt.SOURCE}, Emergency Room Visits (OASIS Detailed Causes; Georgia "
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
        pooled_min_count=rt.pooled_min_count("ER visits"),
        non_additive=[
            {
                "column": "cause",
                "reason": (
                    f"Causes nest: each of the {NUM_GROUPS} groups contains the "
                    "causes listed in it and all contains every visit, so visits "
                    "summed across causes count the same visits more than once; "
                    f"{POPULATION} is the place and group's whole population, "
                    "repeated on every cause row."
                ),
            }
        ],
        pooled_rates=[{"column": CRUDE, "numerator": COUNT, "denominator": POPULATION}],
        search_aliases={
            "en": [
                "ER visits by diagnosis",
                "reasons for ER visits",
                "emergency room diagnoses",
                "ED visits",
                "hospital ER visits",
                "medical emergencies",
                "ER injuries",
                "asthma ER visits",
                "mental health ER visits",
            ],
            "es": [
                "visitas a emergencias",
                "visitas a urgencias",
                "sala de emergencias",
                "motivos de urgencias",
                "diagnósticos de emergencias",
                "emergencias en hospitales",
                "cuidado médico urgente",
                "urgencias por asma",
                "urgencias por lesiones",
                "urgencias de salud mental",
            ],
        },
    )


# =============================================================================
# 8. Pipeline
# =============================================================================


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    years = rt.check_bronze_years(RATE_TOPIC, EXPECTED_YEARS)
    combined, codes = build_gold(manifest, years)
    # The one §4b mask (rates on no population) ran in the helper's year
    # build and is on the manifest; nothing else is impossible on its scale.
    f = facts(combined, manifest, codes)
    # Decision 14, after the pins and the no-population proof (they read the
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

"""Transform OASIS ADRD mortality into dementia_deaths.

Deaths of Georgia residents whose underlying cause is Alzheimer's disease or a
related dementia, in OASIS's ADRD cause list (nested): the all-ADRD total, 7
cause groups and the subtypes listed in two of them, for Georgia and its 159
counties, 2000-2025: OASIS's age-adjusted death rate per 100,000 (key
metric), its crude death rate per 100,000, the number of deaths and OASIS's
population, overall, by race and ethnicity (platform race groups) and by sex.

Bronze: the shared directories ``data/bronze/health/oasis/dtt_mortalityadrd``
(the ADRD Mortality module's GetData responses, ``adrdcauses`` batches of the
``none``, ``race-eth`` and ``sex`` requests; 5 responses a year) and
``data/bronze/health/oasis/dtt_population`` (the Population module's
``none``, ``race-eth`` and ``sex`` responses, for ``num_population``), both in
this topic's ``bronze:`` field. Reading, decoding, the race mapping, the
summary-row cross-checks, the cell-code handling, the population join, the
no-population mask and the shared prose are the OASIS rate-topic helper
``src/etl/health/oasis/_rate_topic.py``; the ADRD cause list (shared by the
deaths, discharge and ER modules) is ``src/etl/health/oasis/_adrd.py``; this
file supplies the served causes, pins and prose.

Measure-family verdict (§2a; the structure doc's Measure-Family Assessment,
SINGLE TOPIC, family "dementia (ADRD) death"): deaths, the crude death rate
and the age-adjusted death rate measure the same event; the population is the
crude rate's denominator. ``Percent of Deaths by Cause`` is computable and not
served; SES rows stay in bronze (decided 2026-10-27).

Key metric (§4c): ``age_adjusted_death_rate_per_100k`` (``rate_per_population``),
with **no ``metric_component``** (decided by Shane 2026-10-27, the precedent
for every age-adjusted rate). ``pooled_rates`` declares
``death_rate_per_100k`` = ``num_deaths`` / ``num_population`` (x 100,000, the
factor its name spells), which ``_rate_topic.check_crude_rate`` proves on
every published crude rate.

Decisions (the run report lists each as made here):

1. **Years 2000-2025**, everything bronze holds from 2000 (pinned:
   ``EXPECTED_YEARS``). 2025 is kept: OASIS marks no year provisional, and this
   module's alzheimers_disease equals the Mortality module's (which added 2025
   on 2026-07-29) in every place, year and group, 2025 included: deaths, both
   rates and population on all 45,760 rows of ``deaths_by_cause_detailed``,
   ``deaths_by_cause_nchs_rankable`` and ``deaths_by_cause_georgia_rankable``
   (checked 2026-10-28 against their gold).
2. **Underlying cause only.** The page says so ("Reported causes of death are
   based on the Underlying Cause", ``config/js/wq.page.mortalityadrd.js``), and
   alzheimers_disease equals the Mortality module's underlying-cause
   Alzheimer's (G30) deaths and age-adjusted rates exactly, all 4,160
   place-years. A death dementia only contributed to is not counted.
3. **Causes nest, and there is a published total.** ``All ADRD Causes`` is a
   listed entry with its own counts and rates (the request's
   ``CauseParentFirstItem``), so ``all`` is OASIS's, never computed. The page
   lists 8 groups (CJD, vascular dementia, dementia in other diseases,
   unspecified dementia, Huntington's, Parkinson's, Alzheimer's, other
   degenerative diseases of the nervous system), three with causes listed
   under them. The data shows (none breakdown, every place and year): the 8
   groups never overlap and add up to ``all`` exactly; the listed causes never
   exceed their group; Alzheimer's subtypes fall 1-24 deaths short of it on
   some place-years, all in 2009-2014; the other degenerative subtypes fall
   short every year. ``cause`` is ``non_additive``; the contract checks the
   exact group sum (``groups_add_up_to_all``) and the helper's hierarchy.
4. **OASIS's ``Selected Causes Total`` exists in this module** (the helper's
   docstring and the domain CLAUDE.md say the ADRD modules add none: not so
   for deaths): it equals the sum of the selected *listed* causes, the nested
   rule, on every response (``_rate_topic.check_summary_rows``;
   ``selected_total=True``, so a response without it stops the run). Georgia
   2024: 7,796, not the 10,815 total.
5. **Nine causes are left out** (judgment item, reversible: empty
   ``UNUSED_CAUSES``). They have no death in any place, year, breakdown or
   batch, 2000-2025 (checked on every run): dementia_in_other_diseases (F02,
   a manifestation code that is never an underlying cause) and its five
   subtypes, frontotemporal_dementia, neurocognitive_disorder_with_lewy_bodies
   and corticobasal_degeneration (ICD-10-CM codes, used by the hospital
   modules; deaths are coded in ICD-10, where those deaths fall in other
   categories). Served as 0 they would read as "no one died of Lewy body
   dementia". The bronze report says to keep them "only if a gold topic wants
   the full list". They are read (the helper maps every label and checks the
   summary rows with them) and dropped after the build; the rows are recorded
   as filtered, and the helper's no-population masked-value events are
   re-recorded for the served rows only (note
   ``no_population_masked_on_unused_causes``).
6. **Codes**: snake_case of OASIS's labels (``_adrd.TREE``), except
   ``parkinsons_disease_only`` keeps OASIS's "only" (a few deaths a year below
   deaths_by_cause_detailed's parkinsons_disease, G20-G21, so probably G20
   alone: our reading). alzheimers_disease is the same code and the same
   deaths as in the three mortality cause topics.
7. **Demographics, cell codes, the no-population mask** as in the mortality
   cause topics (helper decisions 2, 4 and 7): ``race_unknown`` = all minus the
   seven race groups (deaths only); rate codes become NULL with a
   ``null_meaning`` worded from the codes present; rates NULL where the
   population is 0.
8. **Dementia coding shift, 2014-2016** (the topic is mostly about it): this
   module shows both sides. alzheimers_disease rose from 2,042 (2013) to 4,017
   (2016) while unspecified_dementia fell from 4,225 to 2,354, and all kept
   its course (7,356 and 8,093 deaths; age-adjusted 90.7, 94.7, 90.9, 90.9 in
   2013-2016). From 2014 on, deaths also moved into senile_degeneration_of_brain
   (G31.1, inside other_degenerative_nervous_system_diseases; data-review-claude
   Fix 1): 5 Georgia deaths in 2013, 3,947 in 2025, while Alzheimer's
   age-adjusted rate fell from 47.8 (2018) to 30.9 (2025) and the three causes
   together stayed between 73.9 and 80.2 (86.9 in 2020). So none of the three,
   nor their group, is a trend after 2013; ``all`` is. A short caveat sits
   inside Data Talk's 500-character cut, the pinned detail after it.
9. **Other coding caveats**, pinned: vascular_dementia is erratic before 2008
   (0 deaths in 2002-2004, 207 in 2006, 73 in 2007); Alzheimer's subtypes
   follow how specifically causes are written (late onset 44 in 2015, 806 in
   2025).
10. **Pinned probe values**: Georgia 2024 all ADRD 10,815 deaths, crude 96.5,
   age-adjusted 89.4 (the bronze report's probe); Georgia 2000; Fulton and
   Cobb 2024; the small race groups' 2024 counts and multiracial's rate.
11. **Race rows where race or ethnicity is mostly unknown** (Shane,
   2026-10-29, decision 3, every OASIS topic with race rows): where
   race_unknown is more than 20% of a county-year's ADRD deaths (cause
   ``all``, this topic's own total), each race group's deaths and both rates
   are NULL on every cause of that county-year (``_hospital.mask_unknown_race``
   over ``_rate_topic``'s shared mask; manifest note
   ``unknown_race_masked_place_years``). The rows, their population and the
   all, sex and race_unknown rows stay; Georgia is never masked (35
   county-years, 2000-2006). Applied after the pins, the group sums and the
   no-population proof, which read the published counts; ``served_facts``
   after it. The hierarchy, race-group and county sums leave the masked rows
   out, ``race_group_counties_bounded_by_georgia`` bounds them, and two
   checks hold the mask both ways.

Reading: bronze is gzipped JSON API responses, which ``read_bronze_file``
does not read. Each response goes through the shared decoder (``_dtt.decode``),
which raises unless the value count is exactly rows x measures. Rows per
response are on the manifest (``files_processed``), and every decoded row not
carried to gold is recorded as filtered with its reason.

Memory: one response is decoded at a time and each year is finished before
the next is read (``_rate_topic.build_gold``); gold is about 1.1 million rows
before the unused causes are dropped, exported a year at a time.

Dedup tie-break: a documented no-op. Each (year, place, group, cause) is
built once; ``sort_col`` = ``num_deaths`` would keep the published count if a
key ever repeated, and the collision guard runs first.

§4b masks: the helper's no-population mask (decision 7) and the race mask
(decision 11, a quality mask like OASIS's own 20% rule). Otherwise
counts are whole numbers >= 0, rates >= 0 and the crude rate is exactly
deaths / population x 100,000 wherever published. Extreme-but-conceivable
values are preserved as published (manifest note ``prose_facts``).

Quality checks authored (§15b): crude rate = deaths / population x 100,000;
rates NULL on 1-4 deaths; zero deaths -> rates 0 where published; no rate
where the population is 0; race_unknown has no population or rate;
population present and the same on every cause; listed causes never exceed
their group; the 7 groups add up to all exactly; Alzheimer's subtypes add up
outside 2009-2014; race groups, sexes and their populations add to all;
counties add to Georgia; full grid of 160 places x 11 groups x 16 causes
every year; tract_geoid NULL; year >= 2000. The race mask both ways (no race
group's figure in a masked county-year, deaths NULL nowhere else); the sums
of deaths leave the masked rows out, and the race groups' county deaths are
bounded by Georgia's.

Usage:
    uv run python -m src.etl.health.oasis.dementia_deaths.transform
"""

from __future__ import annotations

import gc
import logging
from pathlib import Path

import polars as pl

from src.etl.health.oasis import _adrd as adrd
from src.etl.health.oasis import _hospital as hosp
from src.etl.health.oasis import _rate_topic as rt
from src.utils.metadata import write_data_dictionary
from src.utils.transformers import TransformManifest, validate_output
from src.utils.validators import check_null_rate_spikes, run_topic_validation

logger = logging.getLogger(__name__)

# =============================================================================
# 1. Configuration
# =============================================================================

TOPIC = "dementia_deaths"
MODULE = "mortalityadrd"
BRONZE_DIR = rt.OASIS_ROOT / "dtt_mortalityadrd"
GOLD_DIR = Path("data/gold/health/dementia_deaths")

# Every year bronze holds from 2000 on; a new year stops the run until the
# dated prose (2025 is the newest year) is updated.
EXPECTED_YEARS = tuple(range(2000, 2026))
YEARS_TEXT = f"{EXPECTED_YEARS[0]}-{EXPECTED_YEARS[-1]}"
NEWEST_YEAR_ADDED = "2026-07-29"  # the Mortality module's update (catalog A1)

MEASURES = rt.DEATH_MEASURES
KEY_METRIC = MEASURES.adjusted_col
CRUDE = MEASURES.crude_col
COUNT = MEASURES.count_col
POPULATION = rt.POPULATION_COL

# =============================================================================
# 2. The ADRD cause list: read in full, served without the unused causes
# =============================================================================

# Decision 5: causes with no death anywhere, 2000-2025 (the run stops unless
# this is exactly the set of causes with no death).
UNUSED_CAUSES: tuple[str, ...] = (
    "dementia_in_other_diseases",
    "dementia_with_anxiety",
    "dementia_with_behavioral_disturbance",
    "dementia_with_mood_disturbance",
    "dementia_with_psychotic_disturbance",
    "dementia_without_behavioral_disturbance",
    "frontotemporal_dementia",
    "neurocognitive_disorder_with_lewy_bodies",
    "corticobasal_degeneration",
)
UNUSED_REASON = (
    "adrd_cause_with_no_death_2000_2025 (dementia in other diseases, F02, is "
    "never an underlying cause; the others are ICD-10-CM codes deaths are not "
    "coded to): left out rather than served as zeros"
)

# Read with every label OASIS returns (the helper maps them all and checks
# Selected Causes Total = the sum of the selected listed causes).
READ_CAUSES = adrd.cause_list()
SERVED_CAUSES = adrd.cause_list(UNUSED_CAUSES)
GROUPS: dict[str, list[str]] = {g: list(c) for g, c in SERVED_CAUSES.groups.items()}
NUM_GROUPS = len(GROUPS)  # 7
NUM_CAUSES = len(SERVED_CAUSES.codes)  # 16, all included
RATE_TOPIC = rt.RateTopic(
    module=MODULE, bronze_dir=BRONZE_DIR, measures=MEASURES, causes=READ_CAUSES
)
ALZHEIMERS = "alzheimers_disease"
OTHER_DEGENERATIVE = "other_degenerative_nervous_system_diseases"

# =============================================================================
# 3. Gold schema
# =============================================================================

# The gold layout every OASIS rate topic shares (from the helper's RateTopic).
METRIC_COLUMNS = RATE_TOPIC.metric_columns  # key metric, crude, count, population
STANDARD_COLUMNS = RATE_TOPIC.standard_columns
TARGET_TYPES = RATE_TOPIC.target_types
NATURAL_KEYS = RATE_TOPIC.natural_keys
NUM_PLACES = 160  # Georgia + 159 counties
ROWS_PER_YEAR = NUM_PLACES * len(rt.DEMOGRAPHICS) * NUM_CAUSES

# Decision 8: the coding shift. Georgia deaths in rt.DEMENTIA_SHIFT_YEARS
# (2013, 2016) of unspecified dementia (alzheimers_disease is the helper's
# shared pin), and the ADRD total in 2013-2016: (deaths, age-adjusted rate).
DEMENTIA_COUNTERPART = {"unspecified_dementia": (4_225, 2_354)}
ALL_ACROSS_SHIFT = {
    2013: (7_356, 90.7),
    2014: (7_888, 94.7),
    2015: (7_834, 90.9),
    2016: (8_093, 90.9),
}
# Decision 9: Georgia's vascular_dementia deaths, and the Alzheimer's subtypes
# in 2015 and 2025, quoted in limitations.
VASCULAR = {2001: 7, 2002: 0, 2003: 0, 2004: 0, 2005: 48, 2006: 207, 2007: 73}
SUBTYPES = {
    "alzheimers_disease_late_onset": (44, 806),
    "alzheimers_disease_unspecified": (3_557, 3_043),
}
SUBTYPE_YEARS = (2015, 2025)
# The second move (data-review-claude Fix 1): Georgia's senile degeneration
# deaths, and Alzheimer's and unspecified dementia's age-adjusted rates in
# 2018 and 2025, quoted in limitations.
SENILE = {2013: 5, 2014: 75, 2016: 354, 2025: 3_947}
SENILE_RATE_YEARS = (2018, 2025)
SENILE_RATES = {
    "alzheimers_disease": (47.8, 30.9),
    "unspecified_dementia": (21.7, 11.4),
}
# The three causes deaths moved among, summed (age-adjusted rates add within a
# year: one standard population), and the first year of the move.
MOVED_AMONG = (
    "alzheimers_disease",
    "unspecified_dementia",
    "senile_degeneration_of_brain",
)
MOVE_FROM = 2013
COVID_YEAR = 2020
# Years in which Alzheimer's subtypes fall short of alzheimers_disease
# somewhere (decision 3); they add up in every other year (a quality check).
ALZ_SHORT_YEARS = (2009, 2014)
# The small race groups' 2024 Georgia deaths, and multiracial's age-adjusted
# rate against all's, quoted in limitations.
SMALL_GROUPS_2024 = {"native_american": 7, "pacific_islander": 5, "multiracial": 23}
MULTIRACIAL_RATE_2024 = 11.1
GEORGIA_2024 = {COUNT: 10_815, CRUDE: 96.5, KEY_METRIC: 89.4}

# Decision 11: the race mask's share is on all ADRD causes; it NULLs the race
# groups' deaths and both rates on every cause.
EVENT = "ADRD deaths"
RACE_MASK_COLUMNS = [KEY_METRIC, CRUDE, COUNT]
RACE_MASK_TOTAL = "cause = 'all'"

# Probe values and every figure the prose quotes: a re-pull that moves one
# stops the run. Rates compare at OASIS's 0.1.
PINS = [
    rt.state_pin(2024, "all", **GEORGIA_2024),
    rt.state_pin(2000, "all", **{COUNT: 2_537, CRUDE: 30.8, KEY_METRIC: 43.1}),
    {
        "county_fips": "13121",
        "year": 2024,
        "demographic": "all",
        "cause": "all",
        COUNT: 871,
        KEY_METRIC: 83.3,
    },
    {
        "county_fips": "13067",
        "year": 2024,
        "demographic": "all",
        "cause": "all",
        COUNT: 644,
    },
    *rt.dementia_shift_pins(DEMENTIA_COUNTERPART),
    *[
        rt.state_pin(y, "all", **{COUNT: n, KEY_METRIC: aa})
        for y, (n, aa) in ALL_ACROSS_SHIFT.items()
    ],
    *[
        rt.state_pin(y, "all", "vascular_dementia", **{COUNT: n})
        for y, n in VASCULAR.items()
    ],
    *[
        rt.state_pin(y, "all", cause, **{COUNT: n})
        for cause, values in SUBTYPES.items()
        for y, n in zip(SUBTYPE_YEARS, values, strict=True)
    ],
    *[rt.state_pin(2024, g, **{COUNT: n}) for g, n in SMALL_GROUPS_2024.items()],
    rt.state_pin(2024, "multiracial", **{KEY_METRIC: MULTIRACIAL_RATE_2024}),
    *[
        rt.state_pin(y, "all", "senile_degeneration_of_brain", **{COUNT: n})
        for y, n in SENILE.items()
    ],
    *[
        rt.state_pin(y, "all", cause, **{KEY_METRIC: rate})
        for cause, rates in SENILE_RATES.items()
        for y, rate in zip(SENILE_RATE_YEARS, rates, strict=True)
    ],
]

# =============================================================================
# 4. Pipeline steps
# =============================================================================


def build_gold(
    manifest: TransformManifest, years: tuple[int, ...]
) -> tuple[pl.DataFrame, dict[str, dict[str, int]]]:
    """The page's cause tree checked (``_adrd.check_page_cause_tree``), every
    year read and finished one at a time with the full list
    (``rt.build_gold``), then the unused causes dropped (decision 5).
    Returns gold and the code totals."""
    manifest.add_note(
        "cause_hierarchy_oasis_labels",
        adrd.check_page_cause_tree(BRONZE_DIR, MODULE),
    )
    manifest.add_note("cause_groups_served", GROUPS)
    gold, codes = rt.build_gold(RATE_TOPIC, years, manifest)
    return drop_unused_causes(gold, manifest), codes


def drop_unused_causes(gold: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """Decision 5: drop the causes with no death anywhere, after proving it.

    Stops unless ``UNUSED_CAUSES`` is exactly the set of causes with no death
    in any place, year and group, and their rates are 0 where the group has
    residents and NULL otherwise (the no-population mask, or race_unknown):
    no OASIS code sits on them, so the code totals need no change. The
    helper recorded its no-population mask on every row it read; those
    events are re-recorded for the served rows only.
    """
    totals = gold.group_by("cause").agg(pl.col(COUNT).sum())
    no_deaths = set(totals.filter(pl.col(COUNT) == 0)["cause"])
    if no_deaths != set(UNUSED_CAUSES):
        raise ValueError(
            f"causes with no death {sorted(no_deaths)} != UNUSED_CAUSES "
            f"{sorted(UNUSED_CAUSES)}: update decision 5 and the prose."
        )
    unused = gold.filter(pl.col("cause").is_in(UNUSED_CAUSES))
    pop = pl.col(POPULATION)
    rates = [pl.col(c) for c in MEASURES.rate_cols]
    expected = (
        pl.when(pop > 0)
        .then(pl.all_horizontal([r.is_not_null() & (r == 0) for r in rates]))
        .otherwise(pl.all_horizontal([r.is_null() for r in rates]))
    )
    odd = unused.filter(~expected)
    if odd.height:
        raise ValueError(f"unused-cause rows with unexpected rates: {odd.head(5)}")
    by_year = dict(sorted(unused.group_by("year").len().iter_rows()))
    masked_by_year = dict(
        sorted(unused.filter(pop == 0).group_by("year").len().iter_rows())
    )
    for year, n in by_year.items():
        manifest.record_filtered(year, n, UNUSED_REASON)
    # The helper's no-population events counted these rows too: re-record
    # them per rate column and year for the served rows only.
    helper_events = [
        e for e in manifest.masked_values if e["reason"] == rt.NO_POPULATION_REASON
    ]
    manifest.masked_values = [
        e for e in manifest.masked_values if e["reason"] != rt.NO_POPULATION_REASON
    ]
    for event in helper_events:
        (year,) = event["years"]
        manifest.record_masked(
            event["column"],
            event["count"] - masked_by_year.get(year, 0),
            rt.NO_POPULATION_REASON,
            years=[year],
        )
    manifest.add_note(
        "unused_causes_dropped",
        {
            "causes": list(UNUSED_CAUSES),
            "rows_by_year": {str(y): n for y, n in by_year.items()},
        },
    )
    manifest.add_note(
        "no_population_masked_on_unused_causes",
        {str(y): n for y, n in masked_by_year.items()},
    )
    # The helper recorded the cause map on the frame it read: gold keeps the
    # served codes only (data-review-claude Fix 2). map_used and
    # bronze_values_seen still say what was read.
    mapping = manifest.categorical_mappings["cause"]
    mapping.gold_values_produced = [
        v for v in mapping.gold_values_produced if v not in UNUSED_CAUSES
    ]
    return gold.filter(~pl.col("cause").is_in(UNUSED_CAUSES))


def withheld_rate_facts(gold: pl.DataFrame) -> None:
    """Every row with residents whose age-adjusted rate is NULL has 1-4 deaths,
    and its crude rate is NULL too (data-review-claude Fix 3): what the prose
    and the ``-2`` null_meaning say. Stops otherwise."""
    rows = gold.filter(
        (pl.col("demographic") != rt.RACE_UNKNOWN)
        & (pl.col(POPULATION) > 0)
        & pl.col(KEY_METRIC).is_null()
    )
    off = rows.filter(~pl.col(COUNT).is_between(1, 4) | pl.col(CRUDE).is_not_null())
    if off.height:
        raise ValueError(
            "age-adjusted rate NULL beside 0 or 5+ deaths, or beside a crude "
            f"rate: update the prose and null_meaning: {off.head(5)}"
        )


def moved_among_facts(gold: pl.DataFrame) -> dict:
    """The sum of MOVED_AMONG's age-adjusted rates, Georgia, from MOVE_FROM on
    (rates of non-overlapping causes add within a year: one standard
    population): its range without COVID_YEAR, and COVID_YEAR's."""
    rates = (
        gold.filter(
            pl.col("county_fips").is_null()
            & (pl.col("demographic") == "all")
            & pl.col("cause").is_in(MOVED_AMONG)
            & (pl.col("year") >= MOVE_FROM)
        )
        .group_by("year")
        .agg(
            pl.col(KEY_METRIC).sum().alias("rate"),
            pl.col(KEY_METRIC).count().alias("n"),
        )
    )
    if rates.filter(pl.col("n") != len(MOVED_AMONG)).height:
        raise ValueError(f"a withheld rate among {MOVED_AMONG} since {MOVE_FROM}")
    rest = rates.filter(pl.col("year") != COVID_YEAR)["rate"]
    return {
        "moved_among_rate_min": round(rest.min(), 1),
        "moved_among_rate_max": round(rest.max(), 1),
        "moved_among_rate_covid_year": round(
            rates.filter(pl.col("year") == COVID_YEAR)["rate"].item(), 1
        ),
    }


def multiracial_lowest_from(gold: pl.DataFrame) -> int:
    """The first year from which Georgia's multiracial age-adjusted rate (all
    ADRD), where published, is below every other race group's with deaths in
    every later year (data-review-claude Fix 3: not true in 2008 and 2012)."""
    rows = gold.filter(
        pl.col("county_fips").is_null()
        & (pl.col("cause") == "all")
        & pl.col("demographic").is_in(list(rt.KNOWN_RACE_GROUPS))
        & (pl.col(COUNT) > 0)
        & pl.col(KEY_METRIC).is_not_null()
    )
    by_year = rows.group_by("year").agg(
        multi=pl.col(KEY_METRIC).filter(pl.col("demographic") == "multiracial").first(),
        others=pl.col(KEY_METRIC).filter(pl.col("demographic") != "multiracial").min(),
    )
    above = by_year.filter(
        pl.col("multi").is_not_null() & (pl.col("multi") >= pl.col("others"))
    )
    return int(above["year"].max()) + 1 if above.height else EXPECTED_YEARS[0]


def facts(gold: pl.DataFrame, manifest: TransformManifest) -> dict:
    """Data-derived figures the prose quotes, checked and put on the manifest."""
    rt.assert_pins(gold, PINS, MEASURES)
    keys = ["year", "county_fips", "demographic"]

    # Decision 3: the groups add up to all exactly, every place, year, group.
    sums = gold.group_by(keys).agg(
        total=pl.col(COUNT).filter(pl.col("cause") == "all").first(),
        groups=pl.col(COUNT).filter(pl.col("cause").is_in(list(GROUPS))).sum(),
    )
    off = sums.filter(pl.col("total") != pl.col("groups"))
    if off.height:
        raise ValueError(f"the {NUM_GROUPS} groups do not add to all: {off.head(5)}")

    def shortfall(group: str) -> pl.DataFrame:
        """Rows where the listed causes fall short of their group."""
        part = gold.group_by(keys).agg(
            group=pl.col(COUNT).filter(pl.col("cause") == group).first(),
            listed=pl.col(COUNT).filter(pl.col("cause").is_in(GROUPS[group])).sum(),
        )
        return part.with_columns(gap=pl.col("group") - pl.col("listed")).filter(
            pl.col("gap") != 0
        )

    alz = shortfall(ALZHEIMERS)
    lo, hi = ALZ_SHORT_YEARS
    outside = alz.filter((pl.col("year") < lo) | (pl.col("year") > hi))
    if outside.height or alz["gap"].min() < 0:
        raise ValueError(
            f"Alzheimer's subtypes fall short outside {lo}-{hi} or exceed it: "
            f"{outside.head(5)}"
        )
    odd = shortfall(OTHER_DEGENERATIVE)
    odd_ga = odd.filter(
        pl.col("county_fips").is_null() & (pl.col("demographic") == "all")
    )
    if sorted(odd_ga["year"]) != list(EXPECTED_YEARS) or odd["gap"].min() < 0:
        raise ValueError(
            "the other degenerative subtypes no longer fall short of their group "
            "in Georgia every year: update the prose."
        )
    # The no-population mask: the manifest's masked-value totals (what
    # null_meaning quotes) are exactly the served rows with no population and
    # no deaths, all NULL now.
    masked = rt.no_population_masked(manifest, MEASURES)
    no_pop = gold.filter((pl.col(POPULATION) == 0) & (pl.col(COUNT) == 0))
    left = no_pop.filter(pl.col(KEY_METRIC).is_not_null() | pl.col(CRUDE).is_not_null())
    if left.height or set(masked.values()) != {no_pop.height}:
        raise ValueError(
            f"no-population mask: manifest {masked}, gold {no_pop.height} rows "
            f"({left.height} still with a rate)"
        )
    withheld_rate_facts(gold)
    out = {
        **moved_among_facts(gold),
        "multiracial_lowest_from": multiracial_lowest_from(gold),
        "alzheimers_subtypes_short_rows": alz.height,
        "alzheimers_subtypes_short_max": int(alz["gap"].max()),
        "alzheimers_subtypes_short_years": sorted(set(alz["year"])),
        "other_degenerative_short_georgia_min": int(odd_ga["gap"].min()),
        "other_degenerative_short_georgia_max": int(odd_ga["gap"].max()),
        "no_population_masked": masked,
        "no_population_masked_by_demographic": dict(
            sorted(no_pop.group_by("demographic").len().iter_rows())
        ),
    }
    manifest.add_note("prose_facts", out)
    return out


def mask_race(gold: pl.DataFrame, manifest: TransformManifest) -> tuple:
    """Decision 11 on the finished gold: the share on all ADRD causes."""
    return hosp.mask_unknown_race(
        gold,
        manifest,
        count=COUNT,
        columns=RACE_MASK_COLUMNS,
        total=pl.col("cause") == "all",
    )


def served_no_population(gold: pl.DataFrame) -> dict:
    """The no-population rows as served: no residents and no deaths. The race
    mask NULLs the count of those in its county-years, so the null_meaning
    figure and the limitations' "the count stays 0" are taken after it
    (round-2 review); ``main`` checks the two parts add up to the mask's."""
    no_pop = gold.filter(pl.col(POPULATION) == 0)
    return {
        "no_population_rows": no_pop.filter(pl.col(COUNT) == 0).height,
        "no_population_race_masked": no_pop[COUNT].null_count(),
    }


def check_served_no_population(f: dict) -> None:
    """Every no-population row the mask NULLed is served with a count of 0 or,
    in the race mask's county-years, a NULL count: nothing else."""
    masked = set(f["no_population_masked"].values())
    served = f["no_population_rows"] + f["no_population_race_masked"]
    if masked != {served}:
        raise ValueError(
            f"no-population rows: mask {masked}, served {f['no_population_rows']} "
            f"with 0 deaths + {f['no_population_race_masked']} race-masked"
        )


def served_facts(gold: pl.DataFrame) -> dict:
    """Figures the prose quotes about the served (race-masked) gold."""
    # Rows with deaths whose key metric OASIS withholds or cannot compute
    # (race_unknown never has a rate; masked race rows have no count).
    published = gold.filter(
        (pl.col(COUNT) > 0) & (pl.col("demographic") != rt.RACE_UNKNOWN)
    )
    top = gold.sort(KEY_METRIC, descending=True, nulls_last=True).row(0, named=True)
    return {
        **served_no_population(gold),
        "nonzero_rows": published.height,
        "nonzero_rows_without_rate": published[KEY_METRIC].null_count(),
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
            )
        },
    }


# =============================================================================
# 5. Contract prose
# =============================================================================

TITLE = "Dementia Deaths (Alzheimer's Disease and Related Dementias)"
SUMMARY = (
    "Age-adjusted and crude death rates and deaths from Alzheimer's disease and "
    "related dementias (OASIS's ADRD causes, nested), by race and ethnicity and "
    f"sex, Georgia and its counties, {YEARS_TEXT} (DPH OASIS)."
)
SOURCE_URL = "https://oasis.state.ga.us/dtt/mortalityadrd"
KNOWN_ISSUES_URL = "https://oasis.state.ga.us/dtt/content/KDIADRDMort.htm"

# What a code covers where the code alone is not enough (the OASIS label where
# it differs; ICD-10 codes are our reading of the labels, _adrd.ICD10).
CAUSE_GLOSS = {
    "all": "every ADRD death: OASIS's All ADRD Causes",
    "creutzfeldt_jakob_disease": "A81.0",
    "vascular_dementia": "F01",
    "unspecified_dementia": "F03",
    "huntingtons_disease": "G10",
    "parkinsons_disease_only": (
        "OASIS: Parkinson's Disease Only, probably G20 alone (our reading: "
        "never above deaths_by_cause_detailed's parkinsons_disease, G20-G21, "
        "and a few deaths a year below it); every death from Parkinson's "
        "disease counts, whether or not dementia is recorded"
    ),
    "alzheimers_disease": "G30; the same deaths as alzheimers_disease in the "
    "mortality cause topics",
    "alzheimers_disease_early_onset": "G30.0",
    "alzheimers_disease_late_onset": "G30.1",
    "other_alzheimers_disease": "G30.8",
    "alzheimers_disease_unspecified": "G30.9",
    "other_degenerative_nervous_system_diseases": (
        "OASIS: Other Degenerative Diseases of the Nervous System, G31"
    ),
    "senile_degeneration_of_brain": "G31.1",
    "alcoholic_degeneration_of_nervous_system": (
        "OASIS: Degeneration of Nervous System Due to Alcohol, G31.2"
    ),
    "other_specified_degenerative_nervous_system_diseases": (
        "G31.8, which in death coding includes Lewy body dementia"
    ),
    "degenerative_nervous_system_disease_unspecified": (
        "OASIS: Degenerative Disease of Nervous System, G31.9"
    ),
}


def description_text() -> str:
    return (
        "Deaths of Georgia residents whose underlying cause is Alzheimer's "
        "disease or a related dementia, in Georgia DPH OASIS's ADRD cause list: "
        f"all (every ADRD death), {NUM_GROUPS} cause groups (Alzheimer's "
        "disease, unspecified dementia, vascular dementia, Parkinson's disease, "
        "other degenerative diseases of the nervous system such as senile "
        "degeneration of the brain, Huntington's disease and Creutzfeldt-Jakob "
        "disease) and the subtypes listed in two of them. Georgia and each of "
        f"its 159 counties, {YEARS_TEXT}, overall, by race and ethnicity and by "
        "sex: the age-adjusted death rate per 100,000 (key metric), the crude "
        "death rate per 100,000, the number of deaths and the population. "
        "Underlying cause only: a death dementia contributed to, but that "
        "another disease started, is not counted. Use cause = 'all' to follow "
        "dementia deaths over time: it shows no break across the coding changes "
        "since 2014 that moved deaths from unspecified dementia to Alzheimer's "
        "and then to senile degeneration of the brain. "
        "alzheimers_disease is the same deaths as in deaths_by_cause_detailed "
        "and the two rankable lists: never add across those topics."
    )


def limitations_text(f: dict) -> str:
    """Topic sentences first: Data Talk reads the start (a 500-character cut)."""
    without = f["nonzero_rows_without_rate"] / f["nonzero_rows"]
    alz_before, alz_after = rt.DEMENTIA_SHIFT_ALZHEIMERS
    un_before, un_after = DEMENTIA_COUNTERPART["unspecified_dementia"]
    (y0, (n0, _)), (y3, (n3, _)) = (
        list(ALL_ACROSS_SHIFT.items())[0],
        list(ALL_ACROSS_SHIFT.items())[-1],
    )
    aa = ", ".join(f"{v[1]}" for v in ALL_ACROSS_SHIFT.values())
    lo, hi = ALZ_SHORT_YEARS
    late, unspec = SUBTYPES.values()
    sy0, sy1 = SUBTYPE_YEARS
    vascular = VASCULAR
    small = SMALL_GROUPS_2024
    senile = SENILE
    ry0, ry1 = SENILE_RATE_YEARS
    alz_r, un_r = (
        SENILE_RATES["alzheimers_disease"],
        SENILE_RATES["unspecified_dementia"],
    )
    unused = (
        ", ".join(UNUSED_CAUSES[:1])
        + " and its five subtypes, "
        + ", ".join(UNUSED_CAUSES[6:])
    )
    return (
        "Deaths whose underlying cause (not a contributing one) is in OASIS's "
        "ADRD list (Alzheimer's and related dementias, plus Parkinson's, "
        "Huntington's, CJD), by home county. Causes nest: never add them. From "
        "2014 coding moved deaths from unspecified_dementia to "
        "alzheimers_disease, then to senile_degeneration_of_brain: only cause "
        "all is a trend. OASIS withholds rates on 1-4 deaths. race_unknown is "
        f"our count, with no rate. {race_mask_lead(f)}. "
        f"{rt.AGE_ADJUSTED_SENTENCE} {fitted(rt.SUPPRESSION_SENTENCE, SMALL_CELL)} "
        f"{no_population_sentence(f)} {without:.0%} of rows with at least one "
        "death have no age-adjusted rate, every one of them on 1-4 deaths (small "
        f"counties, small groups and rare causes). {rt.dementia_shift_lead()}, "
        "while "
        f"unspecified_dementia fell from {un_before:,} to {un_after:,}; all, every "
        f"ADRD death, kept its course ({n0:,} deaths in {y0}, {n3:,} in {y3}; "
        f"age-adjusted {aa} in {y0}-{y3}). From 2014 on, deaths also moved into "
        "senile_degeneration_of_brain (G31.1, in "
        f"{OTHER_DEGENERATIVE}): {senile[2013]} Georgia deaths in 2013, "
        f"{senile[2014]} in 2014, {senile[2016]} in 2016 and {senile[2025]:,} in "
        f"2025, while alzheimers_disease's age-adjusted rate fell from {alz_r[0]} "
        f"({ry0}) to {alz_r[1]} ({ry1}) and unspecified_dementia's from "
        f"{un_r[0]} to {un_r[1]}; the three together stayed between "
        f"{f['moved_among_rate_min']} and {f['moved_among_rate_max']} a year in "
        f"{MOVE_FROM}-{EXPECTED_YEARS[-1]} ({f['moved_among_rate_covid_year']} in "
        f"{COVID_YEAR}, the COVID-19 year), so this is probably coding too (our "
        "reading). Read none of the three, nor "
        f"{OTHER_DEGENERATIVE}, as a trend after {MOVE_FROM}: follow dementia "
        f"over time with cause = 'all'. The {NUM_GROUPS} groups never overlap "
        "and add up to all "
        "exactly. Within alzheimers_disease and "
        f"{OTHER_DEGENERATIVE} the listed subtypes never overlap but need not "
        "add up: Alzheimer's subtypes fall 1 to "
        f"{f['alzheimers_subtypes_short_max']} deaths short of it on "
        f"{f['alzheimers_subtypes_short_rows']:,} rows, all in {lo}-{hi}; the "
        "other degenerative subtypes fall short every year (Georgia: "
        f"{f['other_degenerative_short_georgia_min']} to "
        f"{f['other_degenerative_short_georgia_max']} deaths a year), probably "
        "mostly frontotemporal dementia (ICD-10 G31.0), which has no subtype "
        "here (our reading). The subtypes follow how specifically the cause was "
        "written: alzheimers_disease_late_onset rose from "
        f"{late[0]:,} deaths in {sy0} to {late[1]:,} in {sy1} while "
        f"alzheimers_disease_unspecified went from {unspec[0]:,} to "
        f"{unspec[1]:,}, so don't read subtypes as trends. vascular_dementia is "
        f"erratic before 2008 (Georgia: {vascular[2001]} deaths in 2001, none in "
        f"2002-2004, {vascular[2005]} in 2005, {vascular[2006]} in 2006, "
        f"{vascular[2007]} in 2007), probably coding too (our reading). OASIS's "
        f"list has {len(UNUSED_CAUSES)} more causes with no death in any place, "
        f"year or group, left out here rather than served as zeros: {unused}. "
        "They name codes deaths are not coded to (F02, never an underlying "
        "cause, and ICD-10-CM codes used for hospital records); Lewy body "
        "deaths are in other_specified_degenerative_nervous_system_diseases "
        "(G31.8) and frontotemporal dementia in the group's unlisted remainder "
        f"(our reading). {race_sentence()} Hispanic ethnicity is under-reported "
        "on death certificates (OASIS's known-issues note cites a 35% drop "
        "between Hispanic at birth and Hispanic at death in linked Georgia "
        "records), so hispanic counts and rates may be low. Few ADRD deaths "
        "fall in the smaller race groups "
        f"(Georgia 2024: native_american {small['native_american']}, "
        f"pacific_islander {small['pacific_islander']}, multiracial "
        f"{small['multiracial']}), so their rates swing widely, and the smaller "
        "groups' death series have recording breaks before "
        f"{rt.RACE_BREAKS_STABLE_FROM} (deaths_by_cause_nchs_rankable). "
        f"From {f['multiracial_lowest_from']} on, multiracial rates (where "
        "published) stay far below every other group's (Georgia 2024: "
        f"{MULTIRACIAL_RATE_2024} against {GEORGIA_2024[KEY_METRIC]} for all), "
        "probably because death certificates record more than one race far less "
        "often than population estimates do (our reading). "
        f"{race_mask_sentence(f)} OASIS also warns that "
        "2008 deaths may mismatch cause and demographics (collection and "
        f"processing issues; {KNOWN_ISSUES_URL}). {rt.POPULATION_SENTENCE} "
        "Deaths are placed by county of residence as OASIS geocodes it. "
        f"{EXPECTED_YEARS[-1]}, the newest year, carries the same Alzheimer's "
        "deaths as OASIS's Mortality module, which added it on "
        f"{NEWEST_YEAR_ADDED}; OASIS marks no year provisional. "
        f"{COUNTIES_SENTENCE} {NOT_SERVED_SENTENCE} tract_geoid is always NULL."
    )


def year_runs(years) -> str:
    """Years as prose runs: 2000-2006 and 2013."""
    runs: list[list[int]] = []
    for year in sorted(int(y) for y in years):
        if runs and year == runs[-1][-1] + 1:
            runs[-1].append(year)
        else:
            runs.append([year])
    parts = [str(r[0]) if len(r) == 1 else f"{r[0]}-{r[-1]}" for r in runs]
    return parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]


def race_mask_lead(f: dict) -> str:
    """Decision 11 in a clause, inside Data Talk's cut (no full stop)."""
    m = f["race_mask"]
    return (
        f"Race groups are NULL in {m['place_years']} county-years "
        f"({year_runs(m['place_years_by_year'])}) with over 20% unknown race"
    )


def race_mask_sentence(f: dict) -> str:
    """Decision 11 (after the cut): the shared sentence and its figures."""
    m = f["race_mask"]
    return (
        f"{rt.UNKNOWN_RACE_SENTENCE.format(events=EVENT)} It applies to "
        f"{m['place_years']:,} county-years ({m['counties']} counties, "
        f"{year_runs(m['place_years_by_year'])}, never Georgia), on every "
        "cause: in those years a race group's county deaths can add up to less "
        "than Georgia's race row, which counts every county."
    )


# The helper's race sentence says the race groups add up to all: true wherever
# the race mask leaves them (decision 11).
RACE_ADD_UP = (
    "so the race groups add up to all;",
    "so the race groups add up to all wherever the race mask (below) leaves them;",
)
COUNTIES_SENTENCE = (
    "Counties add up to Georgia, except a race group's deaths in a year the "
    "race mask NULLs some of its county rows."
)
# The helper's suppression and no-population sentences, fitted to the race
# mask (round-2 review; helper-pass candidates): the mask is a quality mask,
# not small-cell suppression, and it NULLs the count of the no-population
# race rows in its county-years.
SMALL_CELL = (
    "adds no suppression of its own",
    "adds no small-cell suppression of its own",
)
NO_POPULATION_COUNT = (
    "(our mask; the count stays 0)",
    "(our mask; the count stays 0 unless the race mask NULLs it)",
)


def fitted(text: str, change: tuple[str, str]) -> str:
    """``text`` with ``change``'s old clause replaced; stops if the helper's
    wording moved."""
    old, new = change
    if text.count(old) != 1:
        raise ValueError(f"the helper's wording changed: {text}")
    return text.replace(old, new)


def no_population_sentence(f: dict) -> str:
    """The helper's no-population sentence, its count clause fitted to the
    race mask where the mask NULLs a no-population row's count."""
    if not f["no_population_race_masked"]:
        return rt.NO_POPULATION_SENTENCE
    return fitted(rt.NO_POPULATION_SENTENCE, NO_POPULATION_COUNT)


def race_sentence() -> str:
    """The helper's race sentence, its add-up clause fitted to the race mask
    (``RACE_ADD_UP``)."""
    old, new = RACE_ADD_UP
    if rt.RACE_SENTENCE.count(old) != 1:
        raise ValueError(f"the helper's race sentence changed: {rt.RACE_SENTENCE}")
    return rt.RACE_SENTENCE.replace(old, new)


# The helper's NOT_SERVED_SENTENCE names significance-flag measures this page
# does not offer (data-review-claude Fix 4; config/data/measureMortalityADRD.json
# lists Deaths, Death Rate, Age-Adjusted Death Rate, Percent of Deaths by Cause).
NOT_SERVED_SENTENCE = (
    "Not served: OASIS's SES-vulnerability rows (its SES 'rates' divide by the "
    "whole place's population), age and education breakdowns, and the "
    "percent-of-deaths-by-cause measure."
)


USAGE = (
    "Follow dementia deaths in a place over time, or compare counties, race "
    f"groups or sexes, with {KEY_METRIC} on cause = 'all': it removes "
    "differences in age mix, and never adds or averages across rows. Never "
    "read alzheimers_disease, unspecified_dementia, senile_degeneration_of_brain "
    "or other_degenerative_nervous_system_diseases as a trend after 2013: "
    "coding has moved deaths among them since 2014. Causes nest, so never sum "
    "num_deaths or "
    f"{POPULATION} across causes; for one cause, combine places or groups by "
    f"adding the counts of the rows that have one: SUM({COUNT}) * 100000 / "
    f"SUM({POPULATION}) over rows where {COUNT} is not NULL is their crude "
    f"death rate (pooled_rates), which equals {CRUDE} wherever OASIS "
    "publishes that rate. Never compute it for a single row: where OASIS "
    "withholds a rate (1-4 deaths), that would rebuild what OASIS withholds. "
    "Race rows the race mask NULLs (county-years with over 20% of ADRD deaths "
    "of unknown race or ethnicity) are left out of both sums, so a race "
    "group pooled over counties in those years is not Georgia's: use "
    "Georgia's own row. "
    f"Compare causes only within one level: the {NUM_GROUPS} groups with each "
    "other, or the subtypes of one group. Pin demographic = 'all' and cause = "
    "'all' for totals. The mortality cause topics count the same deaths: never "
    "add figures across them. Read directly with DuckDB over Parquet."
)


def cause_description() -> str:
    """Every value, with the hierarchy: each group, then the causes in it."""

    def _value(code: str) -> str:
        return f"{code} ({CAUSE_GLOSS[code]})" if code in CAUSE_GLOSS else code

    groups = "; ".join(
        (
            f"{_value(group)} contains {', '.join(_value(c) for c in children)}"
            if children
            else _value(group)
        )
        for group, children in GROUPS.items()
    )
    return (
        "Underlying cause of death in OASIS's ADRD list, nested: "
        f"{_value('all')}, then {NUM_GROUPS} groups, two of them containing "
        f"the subtypes listed after them. {groups}. The groups never overlap and "
        "add up to all exactly. A group's subtypes never overlap and never add "
        "to more than it, but need not add up to it. Never sum across causes. "
        f"OASIS's other {len(UNUSED_CAUSES)} ADRD causes never have a death and "
        "are not served (see limitations). ICD-10 codes are our reading of "
        "OASIS's labels (it publishes no code list for this module)."
    )


# The helper words -2 on an age-adjusted rate as allowing a crude rate beside
# it; here every such row has 1-4 deaths and a withheld crude rate
# (withheld_rate_facts checks it; data-review-claude Fix 3).
ADJUSTED_MINUS_2_NOTE = (
    ", so a crude rate can exist where this one does not",
    ", here only on rows with 1-4 deaths, where the crude rate is withheld too",
)


def adjusted_null_meaning(codes: dict[str, dict[str, int]], no_population: int) -> str:
    """The key metric's null_meaning: the helper's wording, with the -2 note
    fitted to this topic (``ADJUSTED_MINUS_2_NOTE``)."""
    text = rt.rate_null_meaning(
        codes[KEY_METRIC],
        adjusted=True,
        residual=None,
        event="deaths",
        no_population=no_population,
    )
    old, new = ADJUSTED_MINUS_2_NOTE
    if "-2" in codes[KEY_METRIC]:
        if text.count(old) != 1:
            raise ValueError(f"the helper's -2 wording changed: {text}")
        text = text.replace(old, new)
    return text


def column_specs(codes: dict[str, dict[str, int]], f: dict) -> list[dict]:
    """The columns, in STANDARD_COLUMNS order (minus detail_level)."""
    top = f["highest_key_metric"]
    no_pop = f["no_population_rows"]
    race_masked = hosp.race_mask_null_meaning(f["race_mask"], EVENT)
    ga = GEORGIA_2024
    return [
        {
            "name": "year",
            "type": "int32",
            "nullable": False,
            "example": 2024,
            "description": f"Calendar year of death, {YEARS_TEXT}.",
        },
        {
            "name": "county_fips",
            "type": "string",
            "example": "13121",
            "description": (
                "5-digit FIPS of the decedent's county of residence (FK to the "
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
                "The group: all; race groups hispanic (any race) and "
                "non-Hispanic white, black, asian, native_american (American "
                "Indian or Alaska Native), pacific_islander (Native Hawaiian or "
                "Other Pacific Islander) and multiracial, plus race_unknown "
                "(our calculation: all minus those seven; unknown ethnicity, or "
                "non-Hispanic of unknown race); gender male and female. The "
                "race groups add up to all (except in the county-years the race "
                "mask NULLs), and so do male and female."
            ),
        },
        {
            "name": "cause",
            "type": "string",
            "nullable": False,
            "example": "all",
            # Authored so the `all` total comes first and is declared.
            "validValues": SERVED_CAUSES.valid_values,
            "short_description": "Alzheimer's or related dementia cause (nested)",
            "description": cause_description(),
        },
        {
            "name": KEY_METRIC,
            "type": "float64",
            "unit": "rate_per_population",
            "key_metric": True,
            "short_description": "Deaths per 100,000 residents, adjusted for age",
            "null_meaning": f"{adjusted_null_meaning(codes, no_pop)} Also "
            f"{race_masked}",
            "description": (
                "OASIS's age-adjusted death rate per 100,000 residents of the "
                "place and group (weighted by the year 2000 U.S. standard "
                "million): the fair comparison across places, groups and years "
                "with different age mixes. Never add or average it across rows. "
                "0 where the group had no deaths; NULL where it has no residents "
                f"in the place ({POPULATION} 0). Georgia 2024, all ADRD: "
                f"{ga[KEY_METRIC]}. The highest, {top[KEY_METRIC]:,.1f} "
                f"({top['cause']}, {top['demographic']}, county "
                f"{top['county_fips']}, {top['year']}: {top[COUNT]} deaths), is "
                "preserved as published: a small group's rate on few deaths."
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
                event="deaths",
                no_population=no_pop,
            )
            + f" Also {race_masked}",
            "description": (
                "OASIS's crude death rate: deaths per 100,000 residents of the "
                f"place and group ({COUNT} / {POPULATION} x 100,000). Combine "
                f"places or groups as SUM({COUNT}) * 100000 / SUM({POPULATION}), "
                f"within one cause, over the rows with a {COUNT} (race rows the "
                "race mask NULLs left out). 0 where the group had no deaths; NULL "
                "where "
                f"it has no residents in the place ({POPULATION} 0). Georgia "
                f"2024, all ADRD: {ga[CRUDE]}."
            ),
        },
        {
            "name": COUNT,
            "type": "int64",
            "unit": "count",
            "null_meaning": race_masked,
            "description": (
                "Deaths of residents of the place and group whose underlying "
                "cause is the cause or group. OASIS publishes every count, "
                "however small; NULL only by the race mask. A group's count "
                "includes its "
                "subtypes and all includes every group, so never sum across "
                "causes. race_unknown is our subtraction from OASIS's counts. "
                f"Georgia 2024, all ADRD: {ga[COUNT]:,}."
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


def race_counties_bounded_check() -> dict:
    """Decision 11 keeps the race groups' county deaths tested: per race
    group, year and cause, Georgia's deaths minus the unmasked counties' lie
    between 0 and the masked counties' known-race deaths (all minus
    race_unknown), so exactly 0 where no county is masked; every county row
    present."""
    groups = ", ".join(f"'{g}'" for g in rt.KNOWN_RACE_GROUPS)
    county = "f.county_fips IS NOT NULL"
    hidden = f"{county} AND f.{COUNT} IS NULL"
    return {
        "name": "race_group_counties_bounded_by_georgia",
        "description": (
            "For each race group, year and cause, Georgia's deaths minus the "
            "unmasked counties' are at least 0 and at most the masked counties' "
            "known-race deaths (all minus race_unknown): 0 where the race mask "
            "NULLs no county, so the race groups' counties add up to Georgia "
            "there."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT f.year, f.demographic, f.cause, "
            f"SUM(CASE WHEN f.county_fips IS NULL THEN f.{COUNT} END) AS state, "
            f"COALESCE(SUM(CASE WHEN {county} THEN f.{COUNT} END), 0) AS shown, "
            f"COALESCE(SUM(CASE WHEN {hidden} THEN k.known END), 0) AS hidden, "
            f"COUNT(CASE WHEN {hidden} AND k.known IS NULL THEN 1 END) AS open, "
            f"COUNT(CASE WHEN {county} THEN 1 END) AS n "
            "FROM {object} f LEFT JOIN (SELECT year, county_fips, cause, "
            f"SUM(CASE WHEN demographic = 'all' THEN {COUNT} END) - "
            f"SUM(CASE WHEN demographic = '{rt.RACE_UNKNOWN}' THEN {COUNT} END) "
            "AS known FROM {object} WHERE county_fips IS NOT NULL "
            "GROUP BY year, county_fips, cause) k ON f.year = k.year AND "
            "f.county_fips = k.county_fips AND f.cause = k.cause "
            f"WHERE f.demographic IN ({groups}) "
            "GROUP BY f.year, f.demographic, f.cause) "
            f"WHERE state IS NULL OR open > 0 OR n <> {NUM_PLACES - 1} OR "
            "state - shown < 0 OR state - shown > hidden"
        ),
        "mustBe": 0,
    }


# Populations add up in every year; deaths do not for a race group in a year
# the race mask NULLs some of its county rows (round-2 review).
COUNTY_POPULATIONS_DESCRIPTION = (
    "County populations add up to Georgia's for every group but race_unknown "
    "(the race mask keeps them), so the pooled crude rate of all counties is "
    "Georgia's for all, male and female, and for a race group in a year the "
    "race mask NULLs none of its county rows."
)


def quality_checks() -> list[dict]:
    known = list(rt.KNOWN_RACE_GROUPS)
    rates = f"({CRUDE} IS NOT NULL OR {KEY_METRIC} IS NOT NULL)"
    groups_in = ", ".join(f"'{g}'" for g in GROUPS)
    alz_in = ", ".join(f"'{c}'" for c in GROUPS[ALZHEIMERS])
    lo, hi = ALZ_SHORT_YEARS
    # The helper's hierarchy checks, its "groups never exceed all" replaced by
    # the exact sum this module shows (groups_add_up_to_all).
    hierarchy = [
        c
        for c in rt.cause_hierarchy_checks(SERVED_CAUSES, MEASURES, "deaths")
        if c["name"] != "groups_never_exceed_all"
    ]
    return [
        {
            "name": "crude_rate_is_deaths_over_population",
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
            "name": "rates_withheld_on_1_to_4_deaths",
            "description": "OASIS withholds rates on 1-4 deaths: both rates NULL.",
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {COUNT} BETWEEN 1 AND 4 "
                f"AND {rates}"
            ),
            "mustBe": 0,
        },
        {
            "name": "zero_deaths_zero_rates",
            "description": (
                "A group with no deaths has rates of 0 where published; where "
                "it has no residents they are NULL (no_rate_without_population)."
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
        *(hosp.skip_null_rows(check, COUNT) for check in hierarchy),
        hosp.skip_null_rows(
            {
                "name": "groups_add_up_to_all",
                "description": (
                    f"The {NUM_GROUPS} groups never overlap and add up to cause = "
                    "'all' exactly, in every place, year and group (every group "
                    "present)."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM (SELECT year, county_fips, demographic, "
                    f"SUM(CASE WHEN cause = 'all' THEN {COUNT} END) AS total, "
                    f"SUM(CASE WHEN cause IN ({groups_in}) THEN {COUNT} END) AS grps, "
                    f"COUNT(CASE WHEN cause IN ({groups_in}) THEN 1 END) AS n "
                    "FROM {object} GROUP BY year, county_fips, demographic) "
                    "WHERE total IS NULL OR grps IS NULL OR grps <> total "
                    f"OR n <> {NUM_GROUPS}"
                ),
                "mustBe": 0,
            },
            COUNT,
        ),
        hosp.skip_null_rows(
            {
                "name": f"alzheimers_subtypes_add_up_outside_{lo}_{hi}",
                "description": (
                    f"The four Alzheimer's subtypes add up to {ALZHEIMERS} in every "
                    f"place, year and group outside {lo}-{hi} (OASIS's subtypes fall "
                    "short of it on some rows in those years)."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM (SELECT year, county_fips, demographic, "
                    f"SUM(CASE WHEN cause = '{ALZHEIMERS}' THEN {COUNT} END) AS grp, "
                    f"SUM(CASE WHEN cause IN ({alz_in}) THEN {COUNT} END) AS listed "
                    f"FROM {{object}} WHERE year < {lo} OR year > {hi} "
                    "GROUP BY year, county_fips, demographic) "
                    "WHERE grp IS NULL OR listed IS NULL OR grp <> listed"
                ),
                "mustBe": 0,
            },
            COUNT,
        ),
        hosp.partition_check(
            "race_groups_add_to_all",
            [*known, rt.RACE_UNKNOWN],
            "The seven race groups plus race_unknown add up to all "
            "(county-years the race mask NULLs left out).",
            COUNT,
            count_col=COUNT,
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
            "The seven race groups' populations add up to all's.",
            POPULATION,
            count_col=COUNT,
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
            "County deaths add up to Georgia's row (groups the race mask NULLs "
            "left out: race_group_counties_bounded_by_georgia bounds them).",
            COUNT,
            skip_null=True,
        ),
        race_counties_bounded_check(),
        hosp.race_counties_exact_check(COUNT, "deaths"),
        *hosp.race_mask_checks(
            COUNT, RACE_MASK_COLUMNS, [COUNT], total_where=RACE_MASK_TOTAL
        ),
        {
            "name": "county_populations_add_to_georgia",
            "description": COUNTY_POPULATIONS_DESCRIPTION,
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, demographic, cause, "
                f"SUM(CASE WHEN county_fips IS NULL THEN {POPULATION} END) "
                "AS state, "
                f"SUM(CASE WHEN county_fips IS NOT NULL THEN {POPULATION} END) "
                "AS counties FROM {object} WHERE demographic <> 'race_unknown' "
                "GROUP BY year, demographic, cause) "
                "WHERE state IS NULL OR counties IS NULL OR state <> counties"
            ),
            "mustBe": 0,
        },
        {
            "name": "full_grid_every_year",
            "description": (
                f"Every year has {NUM_PLACES} places x {len(rt.DEMOGRAPHICS)} "
                f"groups x {NUM_CAUSES} causes = {ROWS_PER_YEAR:,} rows."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, COUNT(*) AS n FROM {object} "
                f"GROUP BY year) WHERE n <> {ROWS_PER_YEAR}"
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


# What Data Talk must read of limitations (its 500-character cut).
CUT_NEEDLES = [
    "Parkinson's, Huntington's, CJD",
    "not a contributing one",
    "only cause all is a trend",
    "1-4 deaths",
    "20% unknown race",
]


def check_limitations_cut(limitations: str) -> None:
    """Stop unless every ``CUT_NEEDLES`` entry falls inside what Data Talk
    reads of ``limitations`` (``_truncate_at_sentence`` at 500 characters)."""
    from src.datatalk.answerer import _truncate_at_sentence

    cut = _truncate_at_sentence(limitations, 500)
    missing = [n for n in CUT_NEEDLES if n not in cut]
    if missing:
        raise ValueError(f"limitations: {missing} fall outside Data Talk's cut")


def emit_contract(codes: dict[str, dict[str, int]], f: dict) -> None:
    """Emit the ODCS contract for the gold this run just wrote."""
    limitations = limitations_text(f)
    check_limitations_cut(limitations)
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=description_text(),
        title=TITLE,
        summary=SUMMARY,
        columns=column_specs(codes, f),
        source=(
            f"{rt.SOURCE}, Alzheimer's Disease and Related Dementia (ADRD) "
            f"Mortality; {rt.POPULATION_SOURCE}"
        ),
        source_url=SOURCE_URL,
        update_frequency="annual",
        year_range=(EXPECTED_YEARS[0], EXPECTED_YEARS[-1]),
        limitations=limitations,
        usage=USAGE,
        quality_checks=quality_checks(),
        # OASIS withholds rates (never counts): NULL means withheld or not
        # computable; a 0 count is a real zero (OASIS's null cell).
        suppressed_to_null=True,
        zero_is_real=True,
        pooled_min_count=rt.pooled_min_count("deaths"),
        non_additive=[
            {
                "column": "cause",
                "reason": (
                    f"Causes nest: all contains the {NUM_GROUPS} groups and "
                    "alzheimers_disease and "
                    f"{OTHER_DEGENERATIVE} contain their subtypes, so "
                    "deaths summed across causes count the same deaths more than "
                    f"once; {POPULATION} is the place and group's whole "
                    "population, repeated on every cause row."
                ),
            }
        ],
        pooled_rates=[{"column": CRUDE, "numerator": COUNT, "denominator": POPULATION}],
        search_aliases={
            "en": [
                "alzheimer's deaths",
                "dying of dementia",
                "dementia mortality",
                "dementia death rates",
                "ADRD deaths",
                "parkinson's deaths",
                "vascular dementia",
                "senile dementia",
                "huntington's disease",
            ],
            "es": [
                "muertes por alzheimer",
                "morir de demencia",
                "mortalidad por demencia",
                "defunciones por demencia",
                "muerte por alzheimer",
                "muertes por parkinson",
                "demencia vascular",
                "demencia senil",
                "enfermedad de alzheimer",
                "enfermedades neurodegenerativas",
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
    # The one §4b mask (rates on no population) ran in the helper's
    # build_year and is on the manifest (re-recorded for the served rows);
    # nothing else is impossible on its scale. The decoder's negative-value
    # guard and the crude-rate proof stop otherwise.
    f = facts(combined, manifest)
    # Decision 11, after the pins, the group sums and the no-population proof
    # (they read the published counts); the prose's figures about served rows
    # follow it.
    combined, f["race_mask"] = mask_race(combined, manifest)
    f |= served_facts(combined)
    check_served_no_population(f)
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

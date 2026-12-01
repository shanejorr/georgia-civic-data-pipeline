"""Transform OASIS drug overdose deaths into drug_overdose_deaths.

Drug overdose deaths of Georgia residents (underlying cause a drug poisoning
of any intent), overall and by the drugs involved (any opioid and four opioid
types), for Georgia and its 159 counties, 2000-2025: OASIS's age-adjusted
death rate per 100,000 (key metric), its crude death rate per 100,000, the
number of deaths and OASIS's population, overall, by race and ethnicity
(platform race groups) and by sex.

Bronze: the shared directories
``data/bronze/health/oasis/dtt_mortalitydrugoverdoses`` (the Drug Overdose
Mortality module's GetData responses: one ``drugoverdose`` batch of all six
drug types per year for each of the ``none``, ``race-eth`` and ``sex``
requests) and ``data/bronze/health/oasis/dtt_population`` (the Population
module's ``none``, ``race-eth`` and ``sex`` responses, for
``num_population``), both in this topic's ``bronze:`` field. Reading,
decoding, the race mapping, the summary-row cross-checks, the cell codes, the
population join, the no-population mask and the shared prose are the OASIS
rate-topic helper ``src/etl/health/oasis/_rate_topic.py``; what the two
overdose modules share and the helper does not cover (the page's drug tree,
the Selected Causes Total check, the ``drug_type`` column, the subset checks)
is ``src/etl/health/oasis/_overdose.py``, written with this topic.

Measure-family verdict (§2a; the structure doc's Measure-Family Assessment:
SINGLE TOPIC, family 1 "drug overdose death (all intents)"): deaths, the
crude death rate and the age-adjusted death rate measure the same event; the
population is the crude rate's denominator. ``Percent of Deaths by Cause`` is
not served (computable from the counts).

Key metric (§4c): ``age_adjusted_death_rate_per_100k`` (``rate_per_population``),
with **no ``metric_component``** (decided by Shane 2026-10-27, the precedent
for every age-adjusted rate). ``pooled_rates`` declares
``death_rate_per_100k`` = ``num_deaths`` / ``num_population`` (x 100,000, the
factor its name spells), which ``_rate_topic.check_crude_rate`` proves on
every published crude rate. Pooled crude rates are correct only once
``fix-weighted-rate-scale`` reaches ``health_data``: not servable before.

Decisions (the run report lists each as made here):

1. **Years 2000-2025**, everything bronze holds from 2000 (pinned:
   ``EXPECTED_YEARS``). OASIS marks no year provisional; ``limitations``
   names 2025 the newest year.
2. **Intents.** OASIS's case definition (DefMortDrugOD.html, NCHS
   specifications): underlying cause X40-X44 (unintentional), X60-X64
   (suicide), X85 (assault) or Y10-Y14 (undetermined intent), alcohol
   excluded; the module's labels say "Without F-Codes" (deaths coded to drug
   use disorders, F11-F16 and F18-F19, are not counted). CDC MIOV's
   ``overdose_deaths`` counts unintentional and undetermined only and
   processes records separately (Fulton 2024: 229 here, 222 there; 2021: 255
   here, 263 there): never compared head to head. Both said inside Data
   Talk's first 500 characters of ``limitations``.
3. **The drug types overlap and nest** (OASIS: "not mutually exclusive";
   poly-drug deaths count in several). ``drug_type`` (not ``cause``: the
   underlying cause is always a drug poisoning, and the types are the drugs
   listed among the other causes, ICD-10 T40) is ``all`` (every overdose
   death), ``any_opioid`` (T40.0-T40.4, T40.6), and within it
   ``natural_semisynthetic_or_synthetic_opioid`` (T40.2-T40.4),
   ``synthetic_opioid_other_than_methadone`` (T40.4, mostly fentanyl) and
   ``methadone`` (T40.3), both within the former, and ``heroin`` (T40.1).
   The page's tree is pinned (``DRUGS.page``; the run stops if it changes).
   Every subset relation holds on every place, year and group (contract
   checks, ``_overdose.subset_checks``); heroin and the natural/semi-synthetic/
   synthetic opioids overlap (their sum exceeds any_opioid in Georgia from
   2014). So ``drug_type`` is ``non_additive`` (every count metric), and
   there is **no residual**: no partition to complete, and a non-opioid
   residual (all minus any_opioid) would be our calculation, not built.
   No stimulant types: OASIS's module has none.
4. **Selected Causes Total is the list's total.** In this module OASIS's
   ``Selected Causes Total`` row equals ``all`` (Drug Overdoses Without
   F-Codes), not a sum of the selected types: checked on every row (count
   and both rates) of every response, 2000-2025
   (``_overdose.check_selected_total_is_total``; manifest note). It is a
   cross-check only, as are ``County Summary`` and the demographic
   ``Selected ... Total`` rows (the helper's summary-row checks).
5. **Demographics, cell codes, no-population mask** as in every OASIS rate
   topic (helper decisions 2, 4 and 7): ``race_unknown`` = all minus the seven
   race groups (deaths only: no population, so no rate); rate codes become
   NULL with a ``null_meaning`` worded from the codes present; both rates
   NULL where the group has no residents in the place (our mask, recorded
   per column and year). OASIS never codes a death count here (the helper
   stops otherwise).
6. **Pinned probe values**: Georgia 2025 (newest year) 1,679 deaths, crude
   14.9, age-adjusted 14.8; Georgia 2022 (the peak) 2,678 and 25.0; Fulton
   2024 229 and 2021 255 (the figures the MIOV topic quotes), Fulton 2025 199;
   the overlap example (Georgia 2020: any_opioid 1,300,
   natural/semi-synthetic/synthetic 1,165, heroin 393) and synthetic opioids
   2025 (785). ``_rate_topic.assert_pins`` stops the run if any moves.
7. **Race series**: the smaller race groups' all-cause series break before
   2015 (the mortality topics' caveat; the same death records). Here the
   counts are small; ``limitations`` quotes this topic's own figures
   (``race_facts``) and names 2015 inside Data Talk's cut.
8. **Drug reporting caveat** (our reading, not masked): a drug type counts
   only the drugs a death certificate names. In 2006 every opioid type but
   heroin (3, 3, 7) dips (any_opioid 237, 181, 321 in 2005-2007) while all
   overdose deaths rise
   (622, 705, 819), and race_unknown peaks (23): probably how records were
   completed that year. One sentence after the cut, the figures pinned
   (``DIP``).
9. **Race rows where race or ethnicity is mostly unknown** (Shane,
   2026-10-29, decision 3, every OASIS topic with race rows): where
   race_unknown is more than 20% of a county-year's overdose deaths
   (``drug_type = 'all'``, this topic's own total), each race group's deaths
   and both rates are NULL on every drug type of that county-year
   (``_hospital.mask_unknown_race`` over ``_rate_topic``'s shared mask;
   manifest note ``unknown_race_masked_place_years``). The rows, their
   population and the all, sex and race_unknown rows stay; Georgia is never
   masked (33 county-years, 2000-2006 and 2013). Applied after the pins and
   the no-population proof, which read the published counts;
   ``served_facts`` after it. The subset, race-group and county sums leave
   the masked rows out, ``race_group_counties_bounded_by_georgia`` bounds
   them, and two checks hold the mask both ways.

Reading: bronze is gzipped JSON API responses, which ``read_bronze_file``
does not read. Each response goes through the shared decoder (``_dtt.decode``),
which raises unless the value count is exactly rows x measures, so no row is
lost silently; ``decode_file`` also stops on a missing measure or a negative
value left after decoding. Rows per response are on the manifest
(``files_processed``), and every decoded row not carried to gold is recorded
as filtered with its reason.

Dedup tie-break: a documented no-op. Each (year, place, group, drug type) is
built once; ``sort_col`` = ``num_deaths`` would keep the published count if a
key ever repeated, and the collision guard runs first
(``_rate_topic.finish_year``).

§4b masks: the helper's no-population mask (decision 5) and the race mask
(decision 9, a quality mask like OASIS's own 20% rule). Otherwise
counts are whole numbers >= 0, rates >= 0 and the crude rate is exactly
deaths / population x 100,000 wherever published. Extreme-but-conceivable
values (a small group's rate on 5+ deaths) are preserved as published.

Quality checks authored (§15b): crude rate = deaths / population x 100,000;
rates NULL on 1-4 deaths; zero deaths -> rates 0 where published; no rate
where the population is 0; race_unknown has no population or rate;
population present and the same on every drug type; each drug type never
exceeds its parent (any_opioid <= all; the natural/semi-synthetic/synthetic
opioids and heroin <= any_opioid; synthetic opioids other than methadone
and methadone <= the natural/semi-synthetic/synthetic opioids); race groups,
sexes and their populations add to all; counties add to Georgia (deaths and
populations); the full grid (160 places x 11 groups x 6 drug types) every
year; tract_geoid NULL; year >= 2000. The race mask both ways (no race group's
figure in a masked county-year, deaths NULL nowhere else); the sums of deaths
leave the masked rows out, and the race groups' county deaths are bounded by
Georgia's.

Usage:
    uv run python -m src.etl.health.oasis.drug_overdose_deaths.transform
"""

from __future__ import annotations

import gc
import logging
from pathlib import Path

import polars as pl

from src.etl.health.oasis import _hospital as hosp
from src.etl.health.oasis import _overdose as od
from src.etl.health.oasis import _rate_topic as rt
from src.utils.metadata import write_data_dictionary
from src.utils.transformers import TransformManifest, validate_output
from src.utils.validators import check_null_rate_spikes, run_topic_validation

logger = logging.getLogger(__name__)

# =============================================================================
# 1. Configuration
# =============================================================================

TOPIC = "drug_overdose_deaths"
MODULE = "mortalitydrugoverdoses"
BRONZE_DIR = rt.OASIS_ROOT / "dtt_mortalitydrugoverdoses"
GOLD_DIR = Path("data/gold/health/drug_overdose_deaths")

# Every year bronze holds from 2000 on; a new year stops the run until the
# dated prose (2025 is the newest year) and the pins are updated.
EXPECTED_YEARS = tuple(range(2000, 2026))
YEARS_TEXT = f"{EXPECTED_YEARS[0]}-{EXPECTED_YEARS[-1]}"
NEWEST = EXPECTED_YEARS[-1]

MEASURES = rt.DEATH_MEASURES
KEY_METRIC = MEASURES.adjusted_col
CRUDE = MEASURES.crude_col
COUNT = MEASURES.count_col
POPULATION = rt.POPULATION_COL
DRUG = od.DRUG_COL

# =============================================================================
# 2. The drug list (OASIS label -> gold code), pinned to the page
# =============================================================================

TOTAL_LABEL = "Drug Overdoses Without F-Codes"
NSS = "natural_semisynthetic_or_synthetic_opioid"
SYNTHETIC = "synthetic_opioid_other_than_methadone"

# The page's option file (config/data/causesDrugODMortality.json), as served:
# the total under "All Drug Overdoses", then the opioid group (its own entry
# first, then the four opioid types). Codes name the drug a death involved
# (deaths "involving" it); parents follow OASIS's ICD-10 definitions
# (DefMortDrugOD.html) and are checked on the data (subset_checks).
DRUGS = od.DrugTree(
    page={
        "All Drug Overdoses": [TOTAL_LABEL],
        "All Opioids Without F-Codes": [
            "All Opioids Without F-Codes",
            "Natural, Semi-synthetic, Synthetic Opioids Without F-Codes",
            "Synthetic Opioids other than Methadone Without F-Codes",
            "Heroin Without F-Codes",
            "Methadone Without F-Codes",
        ],
    },
    total_label=TOTAL_LABEL,
    codes={
        TOTAL_LABEL: "all",
        "All Opioids Without F-Codes": "any_opioid",
        "Natural, Semi-synthetic, Synthetic Opioids Without F-Codes": NSS,
        "Synthetic Opioids other than Methadone Without F-Codes": SYNTHETIC,
        "Heroin Without F-Codes": "heroin",
        "Methadone Without F-Codes": "methadone",
    },
    parents={
        "any_opioid": "all",
        NSS: "any_opioid",
        SYNTHETIC: NSS,
        "heroin": "any_opioid",
        "methadone": NSS,
    },
)
RATE_TOPIC = rt.RateTopic(
    module=MODULE, bronze_dir=BRONZE_DIR, measures=MEASURES, causes=DRUGS.cause_list()
)

# =============================================================================
# 3. Gold schema
# =============================================================================

# The rate helper's layout with its `cause` column renamed `drug_type`.
STANDARD_COLUMNS, TARGET_TYPES, NATURAL_KEYS = od.gold_layout(RATE_TOPIC)
METRIC_COLUMNS = RATE_TOPIC.metric_columns  # key metric, crude, count, population
NUM_PLACES = 160  # Georgia + 159 counties
ROWS_PER_YEAR = NUM_PLACES * len(rt.DEMOGRAPHICS) * len(DRUGS.codes)

# Probe values the prose quotes (pinned on the helper's `cause` column, before
# the rename). Rates compare at OASIS's 0.1.
FULTON = "13121"
OVERLAP_YEAR = 2020
# The small race groups' series: the mortality topics' break year (the same
# death records), quoted inside Data Talk's cut.
STABLE_FROM = rt.RACE_BREAKS_STABLE_FROM
# Georgia's opioid dip of 2006 against all overdose deaths (years before,
# during, after), quoted in limitations as a probable recording artifact.
DIP_YEAR = 2006
DIP = {"any_opioid": (237, 181, 321), "all": (622, 705, 819)}
# Decision 9: the race mask's share is on every overdose death (drug_type
# all); it NULLs the race groups' deaths and both rates on every drug type.
EVENT = "overdose deaths"
RACE_MASK_COLUMNS = [KEY_METRIC, CRUDE, COUNT]
RACE_MASK_TOTAL = f"{DRUG} = 'all'"
PINS = [
    rt.state_pin(NEWEST, "all", **{COUNT: 1_679, CRUDE: 14.9, KEY_METRIC: 14.8}),
    rt.state_pin(2022, "all", **{COUNT: 2_678, KEY_METRIC: 25.0}),
    rt.state_pin(2019, "all", **{COUNT: 1_390}),
    rt.state_pin(NEWEST, "all", "any_opioid", **{COUNT: 958}),
    rt.state_pin(NEWEST, "all", SYNTHETIC, **{COUNT: 785}),
    rt.state_pin(OVERLAP_YEAR, "all", "any_opioid", **{COUNT: 1_300}),
    rt.state_pin(OVERLAP_YEAR, "all", NSS, **{COUNT: 1_165}),
    rt.state_pin(OVERLAP_YEAR, "all", "heroin", **{COUNT: 393}),
    *(
        rt.state_pin(DIP_YEAR - 1 + i, "all", cause, **{COUNT: n})
        for cause, values in DIP.items()
        for i, n in enumerate(values)
    ),
    *(
        {"county_fips": FULTON, "year": y, "demographic": "all", "cause": "all", **v}
        for y, v in (
            (2021, {COUNT: 255}),
            (2024, {COUNT: 229}),
            (NEWEST, {COUNT: 199, KEY_METRIC: 16.7}),
        )
    ),
]

# =============================================================================
# 4. Pipeline steps
# =============================================================================


def build_gold(
    manifest: TransformManifest, years: tuple[int, ...]
) -> tuple[pl.DataFrame, dict[str, dict[str, int]]]:
    """The page's drug tree and OASIS's Selected Causes Total checked, then
    every year read and finished one at a time (``rt.build_gold``), the pins
    asserted, and ``cause`` renamed ``drug_type``. Returns gold and the code
    totals per rate column."""
    manifest.add_note(
        "drug_tree_oasis_labels", od.check_page_drug_tree(RATE_TOPIC, DRUGS)
    )
    manifest.add_note("drug_type_parents", DRUGS.parents)
    manifest.add_note(
        "selected_causes_total_equals_all_rows_compared",
        od.check_selected_total_is_total(RATE_TOPIC, years, TOTAL_LABEL),
    )
    gold, codes = rt.build_gold(RATE_TOPIC, years, manifest)
    rt.assert_pins(gold, PINS, MEASURES)
    return od.rename_cause(gold, manifest), codes


def race_facts(gold: pl.DataFrame) -> dict:
    """Georgia's overdose deaths of the smaller race groups and race_unknown,
    by year (the series ``limitations`` quotes)."""
    state = gold.filter(
        pl.col("county_fips").is_null() & (pl.col(DRUG) == "all")
    ).select("year", "demographic", COUNT)

    def _series(demographic: str) -> dict[int, int]:
        rows = state.filter(pl.col("demographic") == demographic).sort("year")
        return dict(rows.select("year", COUNT).iter_rows())

    unknown = _series(rt.RACE_UNKNOWN)
    return {
        "race_unknown_by_year": unknown,
        "race_unknown_2000_2006": [
            min(unknown[y] for y in range(2000, 2007)),
            max(unknown[y] for y in range(2000, 2007)),
        ],
        "race_unknown_max_since_2007": max(v for y, v in unknown.items() if y >= 2007),
        "multiracial_by_year": _series("multiracial"),
        "native_american_by_year": _series("native_american"),
    }


def withheld_rate_facts(gold: pl.DataFrame) -> None:
    """Every row with residents whose age-adjusted rate is NULL has 1-4 deaths,
    and its crude rate is NULL too (round-2 review, as dementia_deaths): what
    the ``-2`` null_meaning says. Stops otherwise."""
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


def facts(gold: pl.DataFrame, manifest: TransformManifest) -> dict:
    """Data-derived figures the prose quotes, checked and put on the manifest."""
    state_all = gold.filter(
        pl.col("county_fips").is_null() & (pl.col("demographic") == "all")
    )
    wide = state_all.pivot(on=DRUG, index="year", values=COUNT).sort("year")
    opioid_share = wide.select(
        "year", (pl.col("any_opioid") / pl.col("all")).alias("share")
    )
    peak = wide.sort("all", descending=True).row(0, named=True)
    # Overlap: heroin + the natural/semi-synthetic/synthetic opioids above
    # any_opioid means at least that many deaths involved both.
    overlap = od.overlap_counts(gold, {"any_opioid": [NSS, "heroin"]}, COUNT)
    both = overlap["any_opioid"]
    first_overlap = min(y for y, d in both.items() if d > 0)
    if any(d <= 0 for y, d in both.items() if y >= first_overlap):
        raise ValueError(f"heroin overlap not positive every year from {first_overlap}")
    newest_counties = gold.filter(
        (pl.col("year") == NEWEST)
        & pl.col("county_fips").is_not_null()
        & (pl.col("demographic") == "all")
        & (pl.col(DRUG) == "all")
    )
    # Of the counties with an overdose death in the newest year, those with a
    # published age-adjusted rate (review fix: a county with no death has a
    # published 0, so it is left out). The rest must be OASIS's 1-4 rule.
    with_deaths = newest_counties.filter(pl.col(COUNT) > 0)
    with_rate = with_deaths[KEY_METRIC].drop_nulls().len()
    few = with_deaths.filter(pl.col(COUNT) <= 4).height
    if with_rate + few != with_deaths.height:
        raise ValueError(
            f"{NEWEST}: {with_deaths.height} counties with deaths, {with_rate} "
            f"with a rate, {few} with 1-4 deaths: the prose assumes they add up"
        )
    # The no-population mask: the manifest's masked-value totals (what
    # null_meaning quotes) are exactly the gold rows with no population and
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
        "peak_year": peak["year"],
        "peak_deaths": peak["all"],
        "opioid_share_by_year": {
            str(y): round(s, 4) for y, s in opioid_share.iter_rows()
        },
        "opioid_share_newest": opioid_share.filter(pl.col("year") == NEWEST)[
            "share"
        ].item(),
        "opioid_share_max": opioid_share.sort("share", descending=True).row(0),
        "heroin_and_nss_above_any_opioid_by_year": {str(y): d for y, d in both.items()},
        "first_overlap_year": first_overlap,
        "newest_counties_with_deaths": with_deaths.height,
        "newest_counties_with_deaths_and_rate": with_rate,
        "newest_counties_with_1_to_4_deaths": few,
        "newest_counties_without_deaths": newest_counties.filter(
            pl.col(COUNT) == 0
        ).height,
        "no_population_masked": masked,
        "no_population_masked_by_demographic": dict(
            sorted(no_pop.group_by("demographic").len().iter_rows())
        ),
        **race_facts(gold),
    }
    manifest.add_note("prose_facts", out)
    return out


def mask_race(gold: pl.DataFrame, manifest: TransformManifest) -> tuple:
    """Decision 9 on the finished gold: the share on every overdose death."""
    return hosp.mask_unknown_race(
        gold,
        manifest,
        count=COUNT,
        columns=RACE_MASK_COLUMNS,
        total=pl.col(DRUG) == "all",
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
                DRUG,
                KEY_METRIC,
                COUNT,
                POPULATION,
            )
        },
    }


# =============================================================================
# 5. Contract prose
# =============================================================================

TITLE = "Drug Overdose Deaths"
SUMMARY = (
    "Age-adjusted and crude drug overdose death rates and deaths, all intents, "
    "overall and by opioid type, race and ethnicity, and sex, Georgia and its "
    f"counties, {YEARS_TEXT} (DPH OASIS)."
)
SOURCE_URL = "https://oasis.state.ga.us/dtt/mortalitydrugoverdoses"
DEFINITIONS_URL = "https://oasis.state.ga.us/dtt/content/DefMortDrugOD.html"

# What each drug type covers (OASIS's definitions page), for the drug_type
# description.
DRUG_GLOSS = {
    "all": (
        "every drug overdose death, OASIS's All Drug Overdoses: underlying "
        "cause X40-X44, X60-X64, X85 or Y10-Y14, any drug, alcohol excluded"
    ),
    "any_opioid": (
        "OASIS's All Opioids: any opioid (T40.0-T40.4, T40.6) among the other "
        "causes listed"
    ),
    NSS: (
        "T40.2-T40.4: prescription opioid pain relievers such as oxycodone, "
        "hydrocodone and morphine, methadone, and synthetic opioids such as "
        "fentanyl and tramadol"
    ),
    SYNTHETIC: (
        "T40.4: synthetic opioids other than methadone, such as fentanyl "
        "(prescription or illicitly made) and tramadol; OASIS's Synthetic "
        "Opioids (e.g. Fentanyl) other than Methadone"
    ),
    "heroin": "T40.1",
    "methadone": "T40.3",
}


def description_text() -> str:
    return (
        "Drug overdose deaths of Georgia residents: deaths whose underlying "
        "cause is a drug poisoning of any intent (unintentional, suicide, "
        "assault or undetermined; alcohol excluded), as Georgia DPH's OASIS "
        "publishes them. All overdoses, and those involving any opioid, "
        "natural, semi-synthetic or synthetic opioids, synthetic opioids other "
        "than methadone (mostly fentanyl), heroin and methadone; the drug types "
        "overlap. Georgia and each of its 159 counties, "
        f"{YEARS_TEXT}, overall, by race and ethnicity and by sex: the "
        "age-adjusted death rate per 100,000 (key metric), the crude death "
        "rate per 100,000, the number of deaths and the population. Unlike CDC "
        "MIOV's overdose_deaths (unintentional and undetermined intent only), "
        "it counts drug suicides and assaults, so the two never compare head "
        "to head."
    )


def limitations_text(f: dict) -> str:
    """Topic sentences first: Data Talk reads the start (a 500-character cut)."""
    without = f["nonzero_rows_without_rate"] / f["nonzero_rows"]
    ru_lo, ru_hi = f["race_unknown_2000_2006"]
    share_year, share_max = f["opioid_share_max"]
    both = f["heroin_and_nss_above_any_opioid_by_year"][str(OVERLAP_YEAR)]
    return (
        "Overdose deaths of every intent (unintentional, suicide, assault, "
        "undetermined) by home county: not comparable with CDC MIOV's "
        "overdose_deaths (unintentional and undetermined only). drug_type rows "
        "overlap (a death counts under each drug involved; opioid types nest): "
        "never add across them. OASIS withholds rates on 1-4 deaths. "
        f"race_unknown is our count, with no rate. {race_mask_lead(f)}; small "
        f"groups are not trends before {STABLE_FROM}. CDC MIOV also processes "
        "its records separately. "
        f"{rt.AGE_ADJUSTED_SENTENCE} {fitted(rt.SUPPRESSION_SENTENCE, SMALL_CELL)} "
        f"{no_population_sentence(f)} {without:.0%} of rows with at least one "
        "death have no age-adjusted rate, mostly 1-4 deaths in small counties "
        f"and groups: in {NEWEST}, {f['newest_counties_with_deaths_and_rate']} "
        f"of the {f['newest_counties_with_deaths']} counties with an overdose "
        "death have a published age-adjusted rate, and the other "
        f"{f['newest_counties_with_1_to_4_deaths']} had 1-4 deaths. The case "
        "definition is OASIS's "
        "(NCHS specifications): underlying cause X40-X44, X60-X64, X85 or "
        "Y10-Y14, any drug, alcohol excluded, and deaths coded to drug use "
        "disorders (ICD-10 F codes) not counted. The drug types are the drugs "
        "listed among the death's other causes (ICD-10 T40): any_opioid "
        f"contains {NSS} (which contains {SYNTHETIC} and methadone) and "
        f"heroin, and a death involving two counts in both (Georgia "
        f"{OVERLAP_YEAR}: {NSS} 1,165 and heroin 393 against 1,300 any_opioid "
        f"deaths, so at least {both} involved both). Deaths involving no "
        "opioid (stimulants such as cocaine or methamphetamine, or other "
        "drugs) are in all only: OASIS publishes no stimulant type. A drug "
        "type counts only drugs the death certificate names, so part of a "
        "type's change can be reporting, not deaths (our reading): in "
        f"{DIP_YEAR} any_opioid fell to {DIP['any_opioid'][1]} "
        f"({DIP['any_opioid'][0]} in {DIP_YEAR - 1}, {DIP['any_opioid'][2]} in "
        f"{DIP_YEAR + 1}) while all overdose deaths rose ({DIP['all'][0]}, "
        f"{DIP['all'][1]}, {DIP['all'][2]}). Opioids "
        f"were involved in {f['opioid_share_newest']:.0%} of Georgia's "
        f"overdose deaths in {NEWEST} ({share_max:.0%} at most, {share_year}); "
        f"deaths peaked at {f['peak_deaths']:,} in {f['peak_year']}. "
        f"{race_sentence()} Hispanic ethnicity is under-reported on death "
        f"certificates, so hispanic counts and rates may be low. {ru_lo}-{ru_hi} "
        "overdose deaths a year in 2000-2006 are race_unknown, against at most "
        f"{f['race_unknown_max_since_2007']} since (the all-cause death topics "
        "show the same break), so the non-Hispanic groups are undercounted "
        "then, and the small groups' series (multiracial, "
        "native_american, pacific_islander) are too small and too unevenly "
        f"recorded before {STABLE_FROM} to read as trends. {race_mask_sentence(f)} "
        f"{rt.POPULATION_SENTENCE} Deaths are placed by county of residence as "
        f"OASIS geocodes it. {NEWEST} is the newest year; OASIS marks no year "
        f"provisional. {COUNTIES_SENTENCE} Not served: OASIS's "
        "SES-vulnerability rows (its SES 'rates' "
        "divide by the whole place's population), age and education "
        "breakdowns, and the percent-of-deaths measure. tract_geoid is always "
        "NULL."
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
    """Decision 9 in a clause, inside Data Talk's cut (no full stop)."""
    m = f["race_mask"]
    return (
        f"Race groups are NULL in {m['place_years']} county-years "
        f"({year_runs(m['place_years_by_year'])}) with over 20% unknown race"
    )


def race_mask_sentence(f: dict) -> str:
    """Decision 9 (after the cut): the shared sentence and its figures."""
    m = f["race_mask"]
    return (
        f"{rt.UNKNOWN_RACE_SENTENCE.format(events=EVENT)} It applies to "
        f"{m['place_years']:,} county-years ({m['counties']} counties, "
        f"{year_runs(m['place_years_by_year'])}, never Georgia), on every "
        "drug type: in those years a race group's county deaths can add up to less "
        "than Georgia's race row, which counts every county."
    )


# The helper's race sentence says the race groups add up to all: true wherever
# the race mask leaves them (decision 9).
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


USAGE = (
    "Compare counties, race groups or sexes, or follow a place over time, with "
    f"{KEY_METRIC} within one drug_type: it removes differences in age mix, "
    "and never adds or averages across rows. Pin drug_type = 'all' and "
    "demographic = 'all' for total overdose deaths. To combine places or "
    "groups, add the counts within one drug_type, over the rows that have "
    f"one: SUM({COUNT}) * 100000 / SUM({POPULATION}) over rows where {COUNT} "
    "is not NULL is their crude death rate (pooled_rates), which equals "
    f"{CRUDE} wherever OASIS publishes that rate. Never compute it for a "
    "single row: where OASIS withholds a rate (1-4 deaths), that would "
    "rebuild what OASIS withholds. Race rows the race mask NULLs "
    "(county-years with over 20% of overdose deaths of unknown race or "
    "ethnicity) are left out of both sums, so a race group pooled over "
    "counties in those years is not Georgia's: use Georgia's own row. "
    f"Never sum {COUNT} or {POPULATION} across "
    "drug_type values: the types overlap and nest, and the population repeats "
    "on every row. The share of overdose deaths involving a drug is that "
    "drug_type's deaths divided by drug_type = 'all' deaths for the same "
    "place, year and group. CDC MIOV's overdose_deaths counts fewer intents: "
    "never mix the two in one series. Read directly with DuckDB over Parquet."
)


# The helper words -2 on an age-adjusted rate as allowing a crude rate beside
# it; here every such row has 1-4 deaths and a withheld crude rate
# (withheld_rate_facts checks it; round-2 review, as dementia_deaths).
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
    drug_values = "; ".join(f"{c} ({DRUG_GLOSS[c]})" for c in DRUGS.valid_values)
    top = f["highest_key_metric"]
    race_masked = hosp.race_mask_null_meaning(f["race_mask"], EVENT)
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
            "example": FULTON,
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
            "name": DRUG,
            "type": "string",
            "nullable": False,
            "example": "all",
            "validValues": DRUGS.valid_values,
            "short_description": "Drug involved in the overdose death",
            "description": (
                "Which overdose deaths the row counts, by the drugs involved "
                f"(ICD-10 codes as OASIS defines them): {drug_values}. The "
                "types overlap: a death involving several drugs counts under "
                f"each, and they nest: any_opioid is within all; {NSS} and "
                f"heroin are within any_opioid; {SYNTHETIC} and methadone are "
                f"within {NSS}. Never sum across drug_type. Definitions: "
                f"{DEFINITIONS_URL}."
            ),
        },
        {
            "name": KEY_METRIC,
            "type": "float64",
            "unit": "rate_per_population",
            "key_metric": True,
            "short_description": (
                "Overdose deaths per 100,000 residents, adjusted for age"
            ),
            "null_meaning": adjusted_null_meaning(codes, f["no_population_rows"])
            + f" Also {race_masked}",
            "description": (
                "OASIS's age-adjusted drug overdose death rate per 100,000 "
                "residents of the place and group (weighted by the year 2000 "
                "U.S. standard million): the fair comparison across places, "
                "groups and years with different age mixes. Never add or "
                "average it across rows. 0 where the group had no such deaths; "
                f"NULL where it has no residents in the place ({POPULATION} 0). "
                f"Georgia {NEWEST}, all overdoses: 14.8. The highest, "
                f"{top[KEY_METRIC]:,.1f} ({top[DRUG]}, {top['demographic']}, "
                f"county {top['county_fips']}, {top['year']}: {top[COUNT]} "
                "deaths), is preserved as published: a small group's rate on "
                "few deaths."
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
                no_population=f["no_population_rows"],
            )
            + f" Also {race_masked}",
            "description": (
                "OASIS's crude drug overdose death rate: deaths per 100,000 "
                f"residents of the place and group ({COUNT} / {POPULATION} x "
                f"100,000). Combine places or groups as SUM({COUNT}) * 100000 / "
                f"SUM({POPULATION}), within one drug_type, over the rows with a "
                f"{COUNT} (race rows the race mask NULLs left out). 0 where the "
                "group had "
                "no such deaths; NULL where it has no residents in the place "
                f"({POPULATION} 0). Georgia {NEWEST}, all overdoses: 14.9."
            ),
        },
        {
            "name": COUNT,
            "type": "int64",
            "unit": "count",
            "null_meaning": race_masked,
            "description": (
                "Drug overdose deaths of residents of the place and group "
                "involving the drug type (drug_type = 'all': every overdose "
                "death). OASIS publishes every count, however small; NULL only "
                "by the race mask. The types overlap, so never sum across drug_type. "
                "race_unknown is our subtraction from OASIS's counts. Georgia "
                f"{NEWEST}, all overdoses: 1,679."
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
                "every drug_type row of a place and group, so never sum it "
                "across drug types. 0 for a group with no residents in the "
                "place, whose rates are then NULL."
            ),
        },
    ]


# =============================================================================
# 6. Quality checks (§15b)
# =============================================================================


def race_counties_bounded_check() -> dict:
    """Decision 9 keeps the race groups' county deaths tested: per race
    group, year and drug type, Georgia's deaths minus the unmasked counties'
    lie between 0 and the masked counties' known-race deaths (all minus
    race_unknown), so exactly 0 where no county is masked; every county row
    present."""
    groups = ", ".join(f"'{g}'" for g in rt.KNOWN_RACE_GROUPS)
    county = "f.county_fips IS NOT NULL"
    hidden = f"{county} AND f.{COUNT} IS NULL"
    return {
        "name": "race_group_counties_bounded_by_georgia",
        "description": (
            "For each race group, year and drug type, Georgia's deaths minus "
            "the unmasked counties' are at least 0 and at most the masked "
            "counties' known-race deaths (all minus race_unknown): 0 where the "
            "race mask NULLs no county, so the race groups' counties add up to "
            "Georgia there."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM (SELECT f.year, f.demographic, f.{DRUG}, "
            f"SUM(CASE WHEN f.county_fips IS NULL THEN f.{COUNT} END) AS state, "
            f"COALESCE(SUM(CASE WHEN {county} THEN f.{COUNT} END), 0) AS shown, "
            f"COALESCE(SUM(CASE WHEN {hidden} THEN k.known END), 0) AS hidden, "
            f"COUNT(CASE WHEN {hidden} AND k.known IS NULL THEN 1 END) AS open, "
            f"COUNT(CASE WHEN {county} THEN 1 END) AS n "
            f"FROM {{object}} f LEFT JOIN (SELECT year, county_fips, {DRUG}, "
            f"SUM(CASE WHEN demographic = 'all' THEN {COUNT} END) - "
            f"SUM(CASE WHEN demographic = '{rt.RACE_UNKNOWN}' THEN {COUNT} END) "
            "AS known FROM {object} WHERE county_fips IS NOT NULL "
            f"GROUP BY year, county_fips, {DRUG}) k ON f.year = k.year AND "
            f"f.county_fips = k.county_fips AND f.{DRUG} = k.{DRUG} "
            f"WHERE f.demographic IN ({groups}) "
            f"GROUP BY f.year, f.demographic, f.{DRUG}) "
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
            "name": "population_same_on_every_drug_type",
            "description": (
                f"{POPULATION} is the place and group's, the same on every drug_type."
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
            for check in od.subset_checks(DRUGS, COUNT, "deaths")
        ),
        hosp.partition_check(
            "race_groups_add_to_all",
            [*known, rt.RACE_UNKNOWN],
            "The seven race groups plus race_unknown add up to all "
            "(county-years the race mask NULLs left out).",
            COUNT,
            count_col=COUNT,
            grain=(DRUG,),
            skip_null=True,
        ),
        hosp.partition_check(
            "sexes_add_to_all",
            list(rt.SEX_GROUPS),
            "male + female = all (OASIS has no unknown sex).",
            COUNT,
            count_col=COUNT,
            grain=(DRUG,),
        ),
        hosp.partition_check(
            "race_group_populations_add_to_all",
            known,
            "The seven race groups' populations add up to all's.",
            POPULATION,
            count_col=COUNT,
            grain=(DRUG,),
        ),
        hosp.partition_check(
            "sex_populations_add_to_all",
            list(rt.SEX_GROUPS),
            "male + female populations = all's.",
            POPULATION,
            count_col=COUNT,
            grain=(DRUG,),
        ),
        hosp.counties_add_check(
            "counties_add_to_georgia",
            "County deaths add up to Georgia's row (groups the race mask NULLs "
            "left out: race_group_counties_bounded_by_georgia bounds them).",
            COUNT,
            grain=(DRUG,),
            skip_null=True,
        ),
        race_counties_bounded_check(),
        hosp.race_counties_exact_check(COUNT, "deaths", grain=("drug_type",)),
        *hosp.race_mask_checks(
            COUNT, RACE_MASK_COLUMNS, [COUNT], total_where=RACE_MASK_TOTAL
        ),
        {
            "name": "county_populations_add_to_georgia",
            "description": COUNTY_POPULATIONS_DESCRIPTION,
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM (SELECT year, demographic, {DRUG}, "
                f"SUM(CASE WHEN county_fips IS NULL THEN {POPULATION} END) "
                "AS state, "
                f"SUM(CASE WHEN county_fips IS NOT NULL THEN {POPULATION} END) "
                "AS counties FROM {object} WHERE demographic <> 'race_unknown' "
                f"GROUP BY year, demographic, {DRUG}) "
                "WHERE state IS NULL OR counties IS NULL OR state <> counties"
            ),
            "mustBe": 0,
        },
        {
            "name": "full_grid_every_year",
            "description": (
                f"Every year has {NUM_PLACES} places x {len(rt.DEMOGRAPHICS)} "
                f"groups x {len(DRUGS.codes)} drug types = {ROWS_PER_YEAR:,} rows."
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
    "not comparable with CDC MIOV",
    "unintentional and undetermined only",
    "never add across them",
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
        source=f"{rt.SOURCE}, Drug Overdose Mortality; {rt.POPULATION_SOURCE}",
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
                "column": DRUG,
                "reason": (
                    "The drug types overlap and nest: a death involving several "
                    "drugs counts under each, all contains every overdose death "
                    "and any_opioid every opioid one, so deaths summed across "
                    f"drug types count the same deaths more than once; "
                    f"{POPULATION} is the place and group's whole population, "
                    "repeated on every drug_type row."
                ),
            }
        ],
        pooled_rates=[{"column": CRUDE, "numerator": COUNT, "denominator": POPULATION}],
        search_aliases={
            "en": [
                "overdose deaths",
                "opioid deaths",
                "fentanyl deaths",
                "heroin deaths",
                "dying of overdose",
                "opioid epidemic",
                "drug death rates",
                "opioid mortality",
                "deaths from drugs",
                "methadone deaths",
            ],
            "es": [
                "muertes por sobredosis",
                "muertes por opioides",
                "muertes por fentanilo",
                "muertes por heroína",
                "muertes por drogas",
                "morir de sobredosis",
                "epidemia de opioides",
                "mortalidad por opioides",
                "defunciones por sobredosis",
                "muerte por drogas",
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
    # build_year and is on the manifest; nothing else is impossible on its
    # scale. The decoder's negative-value guard and the crude-rate proof stop
    # otherwise.
    f = facts(combined, manifest)
    # Decision 9, after the pins and the no-population proof (they read the
    # published counts); the prose's figures about served rows follow it.
    combined, f["race_mask"] = mask_race(combined, manifest)
    f |= served_facts(combined)
    check_served_no_population(f)
    manifest.add_note("prose_facts", f)

    spike_result = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike_result.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike_result.details}")
    validate_output(combined, required_non_null=["year", "demographic", DRUG])

    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    od.export_by_year(combined, GOLD_DIR, STANDARD_COLUMNS, years)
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

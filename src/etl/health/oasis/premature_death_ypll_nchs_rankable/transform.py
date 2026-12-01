"""Transform OASIS mortality into premature_death_ypll_nchs_rankable.

Years of potential life lost before age 75 (YPLL 75) by Georgia residents,
by underlying cause grouped into the National Center for Health Statistics
(NCHS) rankable causes as OASIS publishes them (48 categories), for Georgia
and its 159 counties, 2000-2025: OASIS's YPLL rate per 100,000 residents
under 75 (key metric), the years lost and OASIS's population under 75,
overall, by race and ethnicity (platform race groups) and by sex.

Bronze: the shared directories ``data/bronze/health/oasis/dtt_mortality``
(the Mortality module's GetData responses, ``nchs`` cause batches of the
``none``, ``race-eth`` and ``sex`` requests; 12 responses a year) and
``data/bronze/health/oasis/dtt_population`` (the Population module's
``age-sex`` and ``age-race-eth`` responses, for the population under 75).
``topic-status.yaml`` lists both in this topic's own ``bronze:`` field.
Reading, decoding, the race mapping and residuals, the summary-row
cross-checks and the per-year export are the OASIS rate-topic helper
``src/etl/health/oasis/_rate_topic.py`` (used as it is); the population
under 75, the checks against deaths, the rate proof, the no-population mask,
the shared pins, prose and quality checks are the YPLL helper
``src/etl/health/oasis/_ypll.py`` (written with this topic, for it and
``premature_death_ypll_georgia_rankable``). This file supplies the cause
list, pins and prose. The cause list (labels -> codes, glosses) is
``deaths_by_cause_nchs_rankable``'s, imported so both topics share codes.

Measure-family verdict (§2a; the structure doc's Measure-Family Assessment,
SPLIT REQUIRED: this topic is family 2, "years of potential life lost before
75"): YPLL 75 and the YPLL rate measure the same thing (years lost); the
population under 75 is the rate's denominator. Deaths, the crude and
age-adjusted death rates are family 1 (the ``deaths_by_cause_*`` topics):
deaths are decoded here for checks only and never reach gold.

Key metric (§4c): ``ypll_rate_per_100k`` (``rate_per_population``; OASIS's
rate is per 100,000: Georgia 2024, 811,127 / 10,454,609 x 100,000 = 7,758.56,
as published), with **no ``metric_component``** (decided by Shane
2026-10-27): ``num_ypll_75`` is ``count`` in half-years and never a
component, since years come in clumps and Data Talk's Poisson comparison
would treat each as an independent event. ``pooled_rates`` declares
``ypll_rate_per_100k`` = ``num_ypll_75`` / ``num_population_under_75``
(x 100,000), which ``_ypll.check_ypll_rate`` proves on every published rate.

Decisions (the run report lists each as made here):

1. **Years 2000-2025**, everything bronze holds from 2000 (pinned:
   ``EXPECTED_YEARS``). 2025 is kept, as in the death topics: OASIS marks no
   year provisional; it was added on 2026-07-29 (OASIS update log).
2. **Rows: the death topics' rows** (Georgia, OASIS's own ``Georgia`` row,
   plus 159 counties x all, seven race groups, ``race_unknown``, male,
   female x 48 categories, ``all`` and ``all_other_causes``: 88,000 a year).
   Summary rows are cross-checks only (``summary_row_checks``).
3. **Which breakdowns carry YPLL and a population under 75.** OASIS
   publishes YPLL and its rate on the ``none``, race x ethnicity and sex
   responses; its population module gives the population under 75 by age x
   sex (all, male, female) and age x race x ethnicity (the seven race
   groups). Every group but ``race_unknown`` has both, and the rate
   reproduces on every published row. ``race_unknown`` (our residual: all
   minus the seven groups) and ``all_other_causes`` (all minus the 48) are
   years lost only, with no rate: OASIS has no population for unknown race,
   and publishes no rate for a residual.
4. **Population under 75** = the 17 age groups under 75 summed (``_ypll``
   decision 3). It reproduces every published YPLL rate exactly, 2000-2025;
   pinned: Georgia 2024 10,454,609, Fulton 1,028,058, Appling 17,214.
5. **Rate withheld on 1-4 deaths.** OASIS's ``-5`` on the YPLL rate falls
   exactly on rows with 1-4 deaths in the cause, whatever the years lost
   (``-2`` and ``-3`` take its place on a few); checked against OASIS's
   deaths every run (``_ypll.check_against_deaths``), counted on the
   manifest note ``deaths_checks``. Withheld rates are NULL, never
   recomputed.
6. **No rate on no population under 75** (``_ypll`` decision 4, the
   helper's decision 7 on this topic's denominator): where the group has no
   residents under 75 (num_population_under_75 0), OASIS shows a rate of 0;
   NULL here, years kept (0), each cell a masked-value event; rows with
   years lost and no population under 75 keep OASIS's ``-2``.
7. **Pinned figures**: the catalog's probes (``_ypll.ALL_CAUSES_YPLL_PINS``),
   the catalog's top three causes of years lost in 2024 (``TOP_CAUSES_2024``,
   checked as the top three), the residual in 2024, the race-series breaks
   (``_ypll.RACE_BREAK_YPLL_PINS``), the dementia shift
   (``DEMENTIA_COUNTERPART``) and the residual's jumps (``RESIDUAL_SPIKES``).
8. **Cause-coding caveats** (the death topics', decided 2026-10-28; worded
   from this topic's years lost, after Data Talk's cut). Dementia: most
   dementia deaths are at 75 and over and add no years, so the 2014-2016
   shift is small here: alzheimers_disease nearly doubles (861.5 to 1,753.5
   years, 0.1% to 0.2% of Georgia's), while all_other_causes, which holds
   unspecified dementia, shows no matching fall (110,729.5 to 111,579; its
   deaths fall 14,382 to 12,726). The second move, 2014-2025, into senile
   degeneration of the brain (G31.1, also in all_other_causes here;
   ``_ypll.dementia_second_move_ypll_sentence``, pinned) is caveated after
   it (Shane, 2026-10-29). Residual jumps: all_other_causes' years lost jump
   in 2008, 2012 and 2015 as its deaths do (about 10,100 to 15,200 years
   above the neighbouring years' average).
9. **``cause`` declares its 50 values** (the emitter infers an enum only up
   to 20, and without one the contract declares no ``all`` total).
10. **Race rows where race or ethnicity is mostly unknown** (Shane,
   2026-10-29, decision 3, every OASIS topic with race rows; ``_ypll``
   decision 5): the county-years ``deaths_by_cause_nchs_rankable`` masks,
   measured the same way, on deaths: where race_unknown is more than 20% of
   a county-year's all-cause deaths (OASIS's ``Deaths``, decoded beside YPLL
   in the same responses, check-only), each race group's years lost and
   rate are NULL on every cause of that county-year
   (``_ypll.mask_unknown_race`` over ``_rate_topic``'s shared mask). The
   rows, the population under 75 and the all, sex and race_unknown rows
   stay; Georgia is never masked (52 county-years, 2000-2006). Applied after
   the pins and the no-population proof; ``served_facts`` after it. The
   contract lists the masked county-years in its two mask checks (this
   table has no deaths to measure the share on); the cause, race-group and
   county sums leave the masked rows out and
   ``race_group_counties_bounded_by_georgia`` bounds them.

Reading: bronze is gzipped JSON API responses, which ``read_bronze_file``
(CSV/XLS/XLSX) does not read. Each response goes through the shared decoder
(``_dtt.decode``), which raises unless the value count is exactly rows x
measures, so no row can be lost silently; ``decode_file`` also stops on a
missing measure or a negative value left after decoding. Rows per response
are on the manifest (``files_processed``), and every decoded row not carried
to gold is recorded as filtered with its reason.

Memory: one response is decoded at a time, and each year is finished before
the next is read (``_ypll.build_gold``), then exported a year at a time
(``_rate_topic.export_by_year``).

Dedup tie-break: a documented no-op. Each (year, place, group, cause) is
built once; ``sort_col`` = ``num_ypll_75`` would keep the published row if a
key ever repeated, and the collision guard runs first (``_ypll.finish_year``).

§4b masks: decision 6 (a rate on no population is undefined) and the race
mask (decision 10, a quality mask like OASIS's own 20% rule).
Otherwise years lost are non-negative half-years within 74.5 per death and
the rate is exactly years / population under 75 x 100,000 wherever
published. Extreme-but-conceivable values are preserved as published (a
small group's rate on 5+ deaths can be very high; the highest is recorded
on the manifest note ``prose_facts``).

Quality checks authored (§15b): ``_ypll.shared_quality_checks`` (rate =
years / population under 75 x 100,000; no rate on no population under 75;
no year lost -> rate 0 where published; half-years; race_unknown and the
residual have no rate; population on every other row and the same on every
cause; causes, race groups, sexes and counties add up in years lost, and the
populations in race groups, sexes and counties; the race mask both ways and
the race groups' county years lost bounded by Georgia's; the full grid;
tract_geoid NULL; year >= 2000; the sums of years lost leave the masked rows
out) plus covid_19 0 before 2020. Rates withheld on 1-4
deaths cannot be a contract check (deaths are not in this table): the run
checks it (decision 5).

Usage:
    uv run python -m src.etl.health.oasis.premature_death_ypll_nchs_rankable.transform
"""

from __future__ import annotations

import gc
import logging
from pathlib import Path

import polars as pl

from src.etl.health.oasis import _rate_topic as rt
from src.etl.health.oasis import _ypll as yp
from src.etl.health.oasis.deaths_by_cause_nchs_rankable import transform as deaths
from src.utils.metadata import write_data_dictionary
from src.utils.transformers import TransformManifest, validate_output
from src.utils.validators import check_null_rate_spikes, run_topic_validation

logger = logging.getLogger(__name__)

# =============================================================================
# 1. Configuration
# =============================================================================

TOPIC = "premature_death_ypll_nchs_rankable"
BRONZE_DIR = yp.MORTALITY_DIR
GOLD_DIR = Path("data/gold/health/premature_death_ypll_nchs_rankable")

# Every year bronze holds from 2000 on; a new year stops the run until the
# dated prose (2025 is the newest year) is updated.
EXPECTED_YEARS = tuple(range(2000, 2026))
YEARS_TEXT = f"{EXPECTED_YEARS[0]}-{EXPECTED_YEARS[-1]}"
NEWEST_YEAR_ADDED = "2026-07-29"  # OASIS update log (catalog A1)

KEY_METRIC = yp.YPLL_RATE_COL
YPLL = yp.YPLL_COL
POPULATION = yp.POPULATION_UNDER_75_COL

# =============================================================================
# 2. The NCHS rankable cause list (shared with deaths_by_cause_nchs_rankable)
# =============================================================================

CAUSES = deaths.CAUSES
RESIDUAL = CAUSES.residual  # all_other_causes
NUM_CATEGORIES = len(CAUSES.codes) - 1  # 48, without the "all" total
YPLL_TOPIC = yp.YpllTopic(causes=CAUSES)

# =============================================================================
# 3. Gold schema
# =============================================================================

METRIC_COLUMNS = YPLL_TOPIC.metric_columns  # key metric, years, population
STANDARD_COLUMNS = YPLL_TOPIC.standard_columns
TARGET_TYPES = YPLL_TOPIC.target_types
NATURAL_KEYS = YPLL_TOPIC.natural_keys

# The catalog's NCHS top three causes of years lost, Georgia 2024 (checked as
# the top three, in this order).
TOP_CAUSES_2024 = {
    "unintentional_injuries": 130_136.5,
    "diseases_of_heart": 128_819,
    "malignant_neoplasms": 126_930.5,
}
# all_other_causes for Georgia 2024, quoted in limitations.
RESIDUAL_2024 = 131_143.5
# Dementia coding shift (decision 8): the residual holds unspecified
# dementia, which NCHS does not rank. Georgia years lost in
# rt.DEMENTIA_SHIFT_YEARS (2013, 2016).
DEMENTIA_COUNTERPART = {RESIDUAL: (110_729.5, 111_579)}
# all_other_causes years lost in the spike years and the years either side
# (decision 8), Georgia.
RESIDUAL_SPIKES = {
    2007: 106_136.5,
    2008: 117_831.5,
    2009: 101_733,
    2011: 97_980.5,
    2012: 114_458,
    2013: 110_729.5,
    2014: 112_605,
    2015: 127_337,
    2016: 111_579,
}

PINS = [
    *yp.ALL_CAUSES_YPLL_PINS,
    *yp.RACE_BREAK_YPLL_PINS,
    *[rt.state_pin(2024, "all", c, **{YPLL: v}) for c, v in TOP_CAUSES_2024.items()],
    rt.state_pin(2024, "all", RESIDUAL, **{YPLL: RESIDUAL_2024}),
    *yp.dementia_shift_ypll_pins(DEMENTIA_COUNTERPART),
    *yp.dementia_second_move_ypll_pins(),
    *yp.residual_spike_ypll_pins(RESIDUAL, RESIDUAL_SPIKES),
]
STABLE_FROM = rt.RACE_BREAKS_STABLE_FROM

# =============================================================================
# 4. Pipeline steps
# =============================================================================


def _deaths_check_totals(manifest: TransformManifest) -> dict:
    """The per-year ``deaths_checks`` counts summed over the years."""
    totals: dict = {}
    for per_year in manifest.notes["deaths_checks"].values():
        for key, value in per_year.items():
            if isinstance(value, dict):  # rate codes on 1-4 deaths
                codes = totals.setdefault(key, {})
                for code, n in value.items():
                    codes[code] = codes.get(code, 0) + n
            else:
                totals[key] = totals.get(key, 0) + value
    return totals


def facts(gold: pl.DataFrame, manifest: TransformManifest) -> dict:
    """Data-derived figures the prose quotes, checked and put on the manifest."""
    rt.assert_pins(gold, PINS, yp.YPLL_MEASURES)
    state = gold.filter(
        pl.col("county_fips").is_null() & (pl.col("demographic") == "all")
    )
    top = (
        state.filter(
            (pl.col("year") == 2024) & ~pl.col("cause").is_in(["all", RESIDUAL])
        )
        .sort(YPLL, descending=True)
        .head(len(TOP_CAUSES_2024))["cause"]
        .to_list()
    )
    if top != list(TOP_CAUSES_2024):
        raise ValueError(f"Georgia 2024 top causes of years lost are {top}")
    shares = (
        state.group_by("year")
        .agg(
            resid=pl.col(YPLL).filter(pl.col("cause") == RESIDUAL).first(),
            total=pl.col(YPLL).filter(pl.col("cause") == "all").first(),
        )
        .with_columns(share=pl.col("resid") / pl.col("total"))
    )
    # Decision 6: the manifest's masked-value total (what null_meaning
    # quotes) is exactly the gold rows of published causes with no population
    # under 75 and no year lost, all NULL now.
    masked = yp.no_population_masked(manifest)
    no_pop = gold.filter(
        (pl.col(POPULATION) == 0) & (pl.col(YPLL) == 0) & (pl.col("cause") != RESIDUAL)
    )
    if no_pop[KEY_METRIC].null_count() != no_pop.height or masked != no_pop.height:
        raise ValueError(
            f"no-population mask: manifest {masked}, gold {no_pop.height} rows"
        )
    out = {
        "residual_share_min": shares["share"].min(),
        "residual_share_max": shares["share"].max(),
        "no_population_masked": masked,
        "no_population_masked_by_demographic": dict(
            sorted(no_pop.group_by("demographic").len().iter_rows())
        ),
        "deaths_checks": _deaths_check_totals(manifest),
        **yp.race_break_ypll_facts(gold),
        **yp.dementia_shift_facts(gold),
    }
    manifest.add_note("prose_facts", out)
    return out


def served_facts(gold: pl.DataFrame) -> dict:
    """Figures the prose quotes about the served (race-masked) gold."""
    # Rows with years lost whose rate OASIS withholds or cannot compute
    # (published groups and causes only: race_unknown and the residual never
    # have a rate; masked race rows have no years lost).
    published = gold.filter(
        (pl.col(YPLL) > 0)
        & (pl.col("demographic") != rt.RACE_UNKNOWN)
        & (pl.col("cause") != RESIDUAL)
    )
    highest = gold.sort(KEY_METRIC, descending=True, nulls_last=True).row(0, named=True)
    return {
        **yp.served_no_population(gold, residual=RESIDUAL),
        "rows_with_years_lost": published.height,
        "rows_with_years_lost_without_rate": published[KEY_METRIC].null_count(),
        "highest_key_metric": {
            k: highest[k]
            for k in ("year", "county_fips", "demographic", "cause", KEY_METRIC, YPLL)
        },
    }


# =============================================================================
# 5. Contract prose
# =============================================================================

TITLE = "Years of Potential Life Lost by Cause (NCHS Rankable Causes)"
SUMMARY = (
    "Years of potential life lost before 75 and their rate per 100,000 "
    "residents under 75, by NCHS rankable cause, race and ethnicity, and sex, "
    f"Georgia and its counties, {YEARS_TEXT} (DPH OASIS)."
)
SOURCE_URL = "https://oasis.state.ga.us/dtt/mortality"
DEFINITIONS_URL = deaths.DEFINITIONS_URL


def description_text() -> str:
    return (
        "Years of potential life lost before age 75 (YPLL 75) by Georgia "
        "residents, by underlying cause grouped into the NCHS rankable causes: "
        "the National Center for Health Statistics list used to rank the "
        f"leading causes of death nationally ({NUM_CATEGORIES} categories as "
        "Georgia DPH's OASIS publishes them), plus "
        f"{RESIDUAL} (years lost to causes in none of them; our calculation) "
        f"and the all-causes total. Georgia and each of its 159 counties, "
        f"{YEARS_TEXT}, overall, by race and ethnicity and by sex: the YPLL "
        "rate per 100,000 residents under 75 (key metric), the years lost and "
        "the population under 75. Each death before 75 adds 75 minus the age "
        "at death, so early deaths weigh most: use it for which causes take "
        "people young. The same deaths' counts and death rates are in "
        "deaths_by_cause_nchs_rankable; premature_death_ypll_georgia_rankable "
        "splits injuries and cancers more finely (accidental poisoning, mostly "
        "drug overdoses, is its own cause there); premature_death_ypll_tract "
        "has all-cause years lost by census tract in 5-year windows."
    )


def limitations_text(f: dict) -> str:
    """Topic sentences first: Data Talk reads the start (a 500-character cut,
    checked by ``_ypll.check_limitations_cut``)."""
    lo, hi = f["residual_share_min"], f["residual_share_max"]
    without = f["rows_with_years_lost_without_rate"] / f["rows_with_years_lost"]
    resid_2013, resid_2016 = DEMENTIA_COUNTERPART[RESIDUAL]
    top = ", ".join(
        f"{cause} ({yp.fmt_years(years)} years)"
        for cause, years in TOP_CAUSES_2024.items()
    )
    return (
        # Data Talk's window: no decimal point before the cut.
        "Years of potential life lost before 75 by NCHS rankable cause and "
        "county of residence; the Georgia Rankable YPLL topic counts the same "
        "deaths, so never add across them. The rate is years lost per 100,000 "
        "residents under 75, not age-adjusted. OASIS withholds rates on 1-4 "
        "deaths (NULL). race_unknown and all_other_causes are our "
        "calculations, with no rate. "
        f"{yp.race_mask_lead(f['race_mask'], or_ethnicity=True)}; "
        f"small groups' series break before {STABLE_FROM}, not trends. "
        f"{yp.YPLL_SENTENCE} {yp.RATE_SENTENCE} {yp.WITHHELD_SENTENCE} "
        f"{yp.no_population_sentence(f)} {without:.0%} of rows with years lost "
        "have no rate, mostly 1-4 deaths in small counties, small groups and "
        f"rare causes. {yp.NOT_EVENTS_SENTENCE} {yp.race_break_ypll_prose(f)} "
        f"{yp.race_mask_sentence(f['race_mask'])} "
        f"{yp.POPULATION_SENTENCE} Georgia 2024's top causes of years lost: "
        f"{top}; {RESIDUAL} held {yp.fmt_years(RESIDUAL_2024)}, more than any "
        f"category, but it is not one cause. {RESIDUAL} is "
        f"all minus the {NUM_CATEGORIES} categories: {lo:.0%} to {hi:.0%} of "
        f"Georgia's years lost a year, {YEARS_TEXT}. "
        f"{yp.residual_spike_ypll_sentence(RESIDUAL, RESIDUAL_SPIKES)} NCHS "
        "ranks 52 causes; OASIS's list lacks four (Clostridium difficile "
        "infection, pregnancy and childbirth, complications of medical and "
        "surgical care, operations of war), whose years are in "
        f"{RESIDUAL}, as are drug overdoses of undetermined intent (OASIS's "
        "list has no such category). unintentional_injuries includes "
        "unintentional drug overdoses, falls and motor vehicle crashes; "
        "suicide includes drug suicides; covid_19 is 0 before 2020. "
        f"{yp.dementia_shift_ypll_lead(f)}, while {RESIDUAL}, which holds "
        "unspecified dementia (the NCHS list does not rank it), shows no "
        f"matching fall ({yp.fmt_years(resid_2013)} to "
        f"{yp.fmt_years(resid_2016)} years): don't read alzheimers_disease "
        "across 2014-2016 as a trend. "
        f"{yp.dementia_second_move_ypll_sentence(RESIDUAL)} "
        "Deaths are placed by county of residence "
        "as OASIS geocodes it, so about 4% land in a different county than in "
        f"the federal NCHS files. {EXPECTED_YEARS[-1]}, the newest year, was "
        f"added to OASIS on {NEWEST_YEAR_ADDED}; OASIS marks no year "
        f"provisional. {yp.COUNTIES_SENTENCE} {yp.NOT_SERVED_SENTENCE} "
        "tract_geoid is always NULL."
    )


USAGE = (
    "Compare counties, race groups or sexes, or follow a place over time, with "
    f"{KEY_METRIC} (years lost per 100,000 residents under 75); never add or "
    "average it across rows. To combine places or groups, add the parts of the "
    f"rows that have them: SUM({YPLL}) * 100000 / SUM({POPULATION}) over rows "
    f"where {YPLL} is not NULL is their YPLL rate (pooled_rates), which "
    f"equals {KEY_METRIC} wherever OASIS publishes that rate. Never compute it "
    "for a single row: where OASIS withholds a rate (1-4 deaths), that would "
    "rebuild what OASIS withholds. Race rows the race mask NULLs "
    "(county-years with over 20% of deaths of unknown race or ethnicity) are "
    "left out of both sums, so a race group pooled over counties in those years is not "
    f"Georgia's: use Georgia's own row. {POPULATION} "
    "repeats on every cause row: never sum it across causes. Rank causes of "
    f"years lost within one place and year over the {NUM_CATEGORIES} "
    f"categories, leaving out cause = 'all' and '{RESIDUAL}' (not one cause). "
    "Pin demographic = 'all' and cause = 'all' for totals. For deaths and "
    "death rates by the same causes use deaths_by_cause_nchs_rankable; the "
    "Georgia Rankable YPLL topic counts the same years: never add figures "
    "across them. Read directly with DuckDB over Parquet."
)


def column_specs(codes: dict[str, dict[str, int]], f: dict) -> list[dict]:
    """The columns, in STANDARD_COLUMNS order (minus detail_level)."""
    cause_values = ", ".join(
        f"{c} ({deaths.CAUSE_GLOSS[c]})" if c in deaths.CAUSE_GLOSS else c
        for c in CAUSES.codes.values()
        if c != "all"
    )
    top = f["highest_key_metric"]
    ga = yp.ALL_CAUSES_YPLL_PINS[0]
    race_masked = yp.race_mask_null_meaning(f["race_mask"])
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
                "race groups' years lost add up to all (except in the "
                "county-years the race mask NULLs), and so do male and "
                "female's."
            ),
        },
        {
            "name": "cause",
            "type": "string",
            "nullable": False,
            "example": "all",
            # 50 values: above the emitter's 20-value inference, so authored
            # (it declares the `all` total consumers pin).
            "validValues": CAUSES.valid_values,
            "short_description": "NCHS rankable cause of death",
            "description": (
                "Underlying cause of death, the NCHS rankable categories as "
                f"OASIS lists them: {cause_values}. Plus all (every death: "
                "OASIS's 'All NCHS Rankable Causes', shown as All Causes) and "
                f"{RESIDUAL} (years lost to causes in none of the "
                f"{NUM_CATEGORIES} categories; our calculation, all minus the "
                f"{NUM_CATEGORIES}). The categories never overlap, and with "
                f"{RESIDUAL} they add up to all. ICD-10 codes of each: "
                f"{DEFINITIONS_URL}."
            ),
        },
        {
            "name": KEY_METRIC,
            "type": "float64",
            "unit": "rate_per_population",
            "key_metric": True,
            "label": "YPLL Rate per 100,000 Residents Under 75",
            "short_description": "Years of life lost before 75 per 100,000 under 75",
            "null_meaning": yp.ypll_rate_null_meaning(
                codes[KEY_METRIC],
                residual=RESIDUAL,
                no_population=f["no_population_rows"],
                withheld_without_years=f["deaths_checks"][
                    "rows_with_1_4_deaths_and_no_year_lost"
                ],
            )
            + f" Also {race_masked}",
            "description": (
                "OASIS's YPLL rate: years of potential life lost before 75 per "
                "100,000 residents under 75 of the place and group "
                f"({YPLL} / {POPULATION} x 100,000). Not age-adjusted (OASIS "
                "publishes no age-adjusted YPLL rate). Never add or average it "
                f"across rows; combine places or groups as SUM({YPLL}) * "
                f"100000 / SUM({POPULATION}) over the rows with {YPLL} (race "
                "rows the race mask NULLs left out). 0 where the group lost no "
                "year: no "
                "deaths, or 5 or more deaths all at 75 and over. NULL where "
                "OASIS withholds it (1-4 deaths), the group has no residents "
                "under 75, or the race mask applies. Georgia 2024, all causes: "
                f"{ga[KEY_METRIC]:,}. The highest, {top[KEY_METRIC]:,.1f} "
                f"({top['cause']}, {top['demographic']}, county "
                f"{top['county_fips']}, {top['year']}: "
                f"{yp.fmt_years(top[YPLL])} years), is preserved as published: "
                "a small group's rate."
            ),
        },
        {
            "name": YPLL,
            "type": "float64",
            "unit": "count",
            "null_meaning": race_masked,
            "label": "Years of Potential Life Lost Before 75",
            "short_description": "Years of potential life lost before 75",
            "description": (
                "Years of potential life lost before 75 by residents of the "
                "place and group who died of the cause: each death before 75 "
                "adds 75 minus the age at death, counted at the middle of the "
                "year of age, so values end in .0 or .5 (an infant death adds "
                "74.5; a death at 75 or over adds nothing). OASIS publishes "
                "every value, however small; NULL only by the race mask. "
                "race_unknown and "
                f"{RESIDUAL} are our subtractions from OASIS's figures. Years, "
                "not deaths, and not independent events. Georgia 2024, all "
                f"causes: {yp.fmt_years(ga[YPLL])}."
            ),
        },
        {
            "name": POPULATION,
            "type": "int64",
            "unit": "count",
            "label": "Population Under 75",
            "null_meaning": (
                "NULL only on race_unknown rows: OASIS has no population for "
                "unknown race or ethnicity."
            ),
            "description": (
                "OASIS's population under 75 of the place and group (its "
                "population module, the age groups under 75 summed), the YPLL "
                "rate's denominator. The same on every cause row of a place and "
                "group, so never sum it across causes. 0 for a group with no "
                "residents under 75 in the place, whose rate is then NULL. "
                f"Georgia 2024: {ga[POPULATION]:,}."
            ),
        },
    ]


def quality_checks(f: dict) -> list[dict]:
    return [
        *yp.shared_quality_checks(CAUSES, race_masked=f["race_mask"]["masked"]),
        {
            "name": "covid_19_zero_before_2020",
            "description": "covid_19 has no years lost before 2020.",
            "dimension": "accuracy",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE cause = 'covid_19' AND "
                f"year < 2020 AND {YPLL} <> 0"
            ),
            "mustBe": 0,
        },
    ]


def emit_contract(codes: dict[str, dict[str, int]], f: dict) -> None:
    """Emit the ODCS contract for the gold this run just wrote."""
    limitations = limitations_text(f)
    yp.check_limitations_cut(
        limitations,
        [
            "Georgia Rankable",
            "under 75, not age-adjusted",
            "1-4 deaths",
            "20% unknown race",
            "not trends",
        ],
    )
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=description_text(),
        title=TITLE,
        summary=SUMMARY,
        columns=column_specs(codes, f),
        source=(
            f"{rt.SOURCE}, Mortality (NCHS Rankable Causes; YPLL 75 and YPLL "
            "Rate); population under 75: OASIS population module (Census "
            "Bureau estimates as OASIS publishes them)"
        ),
        source_url=SOURCE_URL,
        update_frequency="annual",
        year_range=(EXPECTED_YEARS[0], EXPECTED_YEARS[-1]),
        limitations=limitations,
        usage=USAGE,
        quality_checks=quality_checks(f),
        # OASIS withholds rates (never years lost): NULL means withheld or not
        # computable; a 0 is a real zero (OASIS's null cell).
        suppressed_to_null=True,
        zero_is_real=True,
        non_additive=[
            {
                "column": "cause",
                "reason": (
                    f"{POPULATION} is the place and group's whole population "
                    "under 75, repeated on every cause row as the denominator "
                    "of that row's rate, so a sum across causes counts the "
                    "same residents again."
                ),
                "metrics": [POPULATION],
            }
        ],
        pooled_rates=[
            {"column": KEY_METRIC, "numerator": YPLL, "denominator": POPULATION}
        ],
        search_aliases={
            "en": [
                "years of life lost",
                "YPLL",
                "premature deaths",
                "causes of early death",
                "dying young",
                "premature mortality",
                "lifespan lost",
                "heart disease years lost",
                "suicide years lost",
                "CDC cause list",
            ],
            "es": [
                "años de vida perdidos",
                "YPLL",
                "muertes prematuras",
                "muerte prematura",
                "defunciones prematuras",
                "mortalidad prematura",
                "morir joven",
                "años perdidos corazón",
                "años perdidos por suicidio",
                "lista de causas CDC",
            ],
        },
    )


# =============================================================================
# 6. Pipeline
# =============================================================================


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    years = rt.check_bronze_years(YPLL_TOPIC, EXPECTED_YEARS)
    combined, codes, death_shares = yp.build_gold(YPLL_TOPIC, years, manifest)
    # The one §4b mask (rates on no population under 75, decision 6) ran in
    # _ypll.build_year and is on the manifest; nothing else is impossible on
    # its scale (the checks against deaths and the rate proof stop otherwise).
    f = facts(combined, manifest)
    # Decision 10, after the pins and the no-population proof (they read the
    # published years); the prose's figures about served rows follow it.
    combined, f["race_mask"] = yp.mask_unknown_race(combined, death_shares, manifest)
    f |= served_facts(combined)
    yp.check_served_no_population(f)
    manifest.add_note("prose_facts", f)

    spike_result = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike_result.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike_result.details}")
    validate_output(combined, required_non_null=["year", "demographic", "cause"])

    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    rt.export_by_year(combined, GOLD_DIR, YPLL_TOPIC, years)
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

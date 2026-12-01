"""Transform OASIS mortality into premature_death_ypll_georgia_rankable.

Years of potential life lost before age 75 (YPLL 75) by Georgia residents,
by underlying cause grouped into OASIS's Georgia Rankable Causes (Georgia
DPH's own list of 55 mutually exclusive categories), for Georgia and its 159
counties, 2000-2025: OASIS's YPLL rate per 100,000 residents under 75 (key
metric), the years lost and OASIS's population under 75, overall, by race
and ethnicity (platform race groups) and by sex.

Bronze: the shared directories ``data/bronze/health/oasis/dtt_mortality``
(the Mortality module's GetData responses, ``garank`` cause batches of the
``none``, ``race-eth`` and ``sex`` requests; 14 responses a year: one
``none``, twelve race x ethnicity batches, one ``sex``) and
``data/bronze/health/oasis/dtt_population`` (the Population module's
``age-sex`` and ``age-race-eth`` responses, for the population under 75).
``topic-status.yaml`` lists both in this topic's own ``bronze:`` field. Each
year's NCHS ``none`` response, in the same directory, is read for the
cross-checks of decision 8 only. Reading, decoding, the race mapping and residuals, the
summary-row cross-checks and the per-year export are the OASIS rate-topic
helper ``src/etl/health/oasis/_rate_topic.py``; the population under 75, the
checks against deaths, the rate proof, the no-population mask, the shared
pins, prose and quality checks are the YPLL helper
``src/etl/health/oasis/_ypll.py``; this file supplies the cause list,
pins, prose and the NCHS cross-check. The cause list (labels -> codes,
glosses, the injury and sex-specific cancer groups) is
``deaths_by_cause_georgia_rankable``'s, imported so both topics share codes.

Measure-family verdict (§2a; the structure doc's Measure-Family Assessment,
SPLIT REQUIRED: this topic is family 2, "years of potential life lost before
75"): YPLL 75 and the YPLL rate measure the same thing (years lost); the
population under 75 is the rate's denominator. Deaths, the crude and
age-adjusted death rates are family 1 (the ``deaths_by_cause_*`` topics):
deaths are decoded here for checks only and never reach gold.

Key metric (§4c): ``ypll_rate_per_100k`` (``rate_per_population``; OASIS's
rate is per 100,000), with **no ``metric_component``** (decided by Shane
2026-10-27): ``num_ypll_75`` is ``count`` in half-years and never a
component, since years come in clumps and Data Talk's Poisson comparison
would treat each as an independent event. ``pooled_rates`` declares
``ypll_rate_per_100k`` = ``num_ypll_75`` / ``num_population_under_75``
(x 100,000), which ``_ypll.check_ypll_rate`` proves on every published rate.
Pooled rates are correct only once ``fix-weighted-rate-scale`` reaches
``health_data``: the topic is not served before that.

Decisions (the run report lists each as made here):

1. **Years 2000-2025**, everything bronze holds from 2000 (pinned:
   ``EXPECTED_YEARS``). 2025 is kept, as in the death topics: OASIS marks no
   year provisional; it was added on 2026-07-29 (OASIS update log).
2. **Rows: the Georgia death topic's rows** (Georgia, OASIS's own
   ``Georgia`` row, plus 159 counties x all, seven race groups,
   ``race_unknown``, male, female x 55 categories, ``all`` and
   ``all_other_causes``: 100,320 a year). Summary rows are cross-checks only
   (``summary_row_checks``). The list's total is labelled ``All`` (shown as
   All Causes); the 55 categories are mutually exclusive (OASIS's
   ``Selected Causes Total`` equals their sum on every response).
3. **Which breakdowns carry YPLL and a population under 75** (as the NCHS
   YPLL topic): every group but ``race_unknown`` has both, and the rate
   reproduces on every published row. ``race_unknown`` (all minus the seven
   race groups) and ``all_other_causes`` (all minus the 55) are years lost
   only, with no rate.
4. **Population under 75** = the 17 age groups under 75 summed (``_ypll``
   decision 3). It reproduces every published YPLL rate exactly, 2000-2025.
5. **Rate withheld on 1-4 deaths.** OASIS's ``-5`` on the YPLL rate falls
   exactly on rows with 1-4 deaths in the cause, whatever the years lost;
   checked against OASIS's deaths every run (``_ypll.check_against_deaths``),
   counted on the manifest note ``deaths_checks``. Withheld rates are NULL,
   never recomputed. OASIS's ``-3`` (2 rows) fires where the deaths exceed
   the population under 75; ``null_meaning`` says so (data-review-claude Fix
   1; the wording moved into ``_ypll.RATE_CODE_REASONS`` at the 2026-10-29
   helper pass, which retired this topic's local override).
6. **No rate on no population under 75** (``_ypll`` decision 4): where the
   group has no residents under 75, OASIS shows a rate of 0; NULL here,
   years kept (0), each cell a masked-value event; rows with years lost and
   no population under 75 keep OASIS's ``-2``.
7. **Sex-specific cancers.** OASIS divides breast, cervix/uterus/ovary and
   prostate/testis cancer rates by both sexes unless a sex is selected
   (OASIS's definitions page, "Sex-Specific rates"), and the YPLL rate
   follows the same rule: the rate proof (decision 4) reproduces every
   published rate from the row's own population under 75, so the ``all``
   and race rows' rates for these causes are per 100,000 residents under 75
   of both sexes, the ``female`` / ``male`` rows' per 100,000 of that sex
   (pinned: ``SEX_CANCER_PINS``). Kept as published; said in the ``cause``
   description and ``limitations``, as the Georgia death topic does.
8. **Same years lost as the NCHS YPLL topic.** Both rankable lists' ``all``
   rows are every death, so this topic's ``all`` rows are
   ``premature_death_ypll_nchs_rankable``'s. Checked while designing on
   every all-cause row (160 places x 11 groups x 26 years: years lost, rate
   and population identical), and every run against each year's NCHS
   ``none`` response (``_check_against_nchs``: the years lost and rate of
   ``All NCHS Rankable Causes`` equal this topic's ``all`` row in all 160
   places). The run also compares the eight unintentional-injury
   categories, summed, with the NCHS list's ``Unintentional Injuries``
   (Georgia, all groups): OASIS's own figures differ slightly in a few
   years (``INJURY_GAPS``, pinned, quoted in ``limitations``).
9. **Pinned figures**: the catalog's all-cause probes
   (``_ypll.ALL_CAUSES_YPLL_PINS``), the catalog's top four causes of years
   lost in 2024 (``TOP_CAUSES_2024``, checked as the top four, in order:
   accidental poisoning, mostly overdoses, is the largest), the residual in
   2024, the sex-specific cancer rates, the race-series breaks
   (``_ypll.RACE_BREAK_YPLL_PINS``), the dementia shift
   (``DEMENTIA_COUNTERPART``) and the residual's jumps (``RESIDUAL_SPIKES``).
10. **Cause-coding caveats** (the death topics', decided 2026-10-28; worded
   from this topic's years lost, after Data Talk's cut). Dementia: in this
   list unspecified dementia (F03) sits in
   ``other_mental_behavioral_disorders``, not the residual (as in the
   Georgia death topic); most dementia deaths are at 75 and over, so the
   2014-2016 shift is small in years lost (figures in
   ``DEMENTIA_COUNTERPART``). The second move, 2014-2025, into senile
   degeneration of the brain (G31.1, in ``other_nervous_system_diseases``
   here; ``_ypll.dementia_second_move_ypll_sentence``, pinned) is caveated
   after it (Shane, 2026-10-29). Residual jumps: ``RESIDUAL_SPIKES``.
11. **``cause`` declares its 57 values** (the emitter infers an enum only up
   to 20, and without one the contract declares no ``all`` total).
12. **Race rows where race or ethnicity is mostly unknown** (Shane,
   2026-10-29, decision 3, every OASIS topic with race rows; ``_ypll``
   decision 5), as the NCHS YPLL topic: the county-years
   ``deaths_by_cause_georgia_rankable`` masks, measured on all-cause deaths
   (OASIS's ``Deaths``, decoded beside YPLL in the same responses,
   check-only); each race group's years lost and rate are NULL on every
   cause of those county-years (``_ypll.mask_unknown_race``). The rows, the
   population under 75 and the all, sex and race_unknown rows stay; Georgia
   is never masked (52 county-years, 2000-2006). Applied after the pins, the
   NCHS cross-check and the no-population proof; ``served_facts`` after it.

Reading: bronze is gzipped JSON API responses, which ``read_bronze_file``
(CSV/XLS/XLSX) does not read. Each response goes through the shared decoder
(``_dtt.decode``), which raises unless the value count is exactly rows x
measures, so no row can be lost silently; ``decode_file`` also stops on a
missing measure or a negative value left after decoding. Rows per response
are on the manifest (``files_processed``), and every decoded row not carried
to gold is recorded as filtered with its reason. The NCHS ``none``
responses read for decision 8 are listed on the manifest note
``nchs_cross_check_files``.

Memory: one response is decoded at a time, and each year is finished before
the next is read (``_ypll.build_gold``), then exported a year at a time
(``_rate_topic.export_by_year``).

Dedup tie-break: a documented no-op. Each (year, place, group, cause) is
built once; ``sort_col`` = ``num_ypll_75`` would keep the published row if a
key ever repeated, and the collision guard runs first (``_ypll.finish_year``).

§4b masks: decision 6 (a rate on no population is undefined) and the race
mask (decision 12, a quality mask like OASIS's own 20% rule).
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
    uv run python -m \
        src.etl.health.oasis.premature_death_ypll_georgia_rankable.transform
"""

from __future__ import annotations

import gc
import logging
from pathlib import Path

import polars as pl

from src.etl.health.oasis import _rate_topic as rt
from src.etl.health.oasis import _ypll as yp
from src.etl.health.oasis.deaths_by_cause_georgia_rankable import transform as deaths
from src.etl.health.oasis.deaths_by_cause_nchs_rankable import transform as nchs
from src.utils.metadata import write_data_dictionary
from src.utils.transformers import TransformManifest, validate_output
from src.utils.validators import check_null_rate_spikes, run_topic_validation

logger = logging.getLogger(__name__)

# =============================================================================
# 1. Configuration
# =============================================================================

TOPIC = "premature_death_ypll_georgia_rankable"
BRONZE_DIR = yp.MORTALITY_DIR
GOLD_DIR = Path("data/gold/health/premature_death_ypll_georgia_rankable")

# Every year bronze holds from 2000 on; a new year stops the run until the
# dated prose (2025 is the newest year) is updated.
EXPECTED_YEARS = tuple(range(2000, 2026))
YEARS_TEXT = f"{EXPECTED_YEARS[0]}-{EXPECTED_YEARS[-1]}"
NEWEST_YEAR_ADDED = "2026-07-29"  # OASIS update log (catalog A1)

KEY_METRIC = yp.YPLL_RATE_COL
YPLL = yp.YPLL_COL
POPULATION = yp.POPULATION_UNDER_75_COL

# =============================================================================
# 2. The Georgia rankable cause list (shared with deaths_by_cause_georgia_rankable)
# =============================================================================

CAUSES = deaths.CAUSES
RESIDUAL = CAUSES.residual  # all_other_causes
NUM_CATEGORIES = len(CAUSES.codes) - 1  # 55, without the "all" total
YPLL_TOPIC = yp.YpllTopic(causes=CAUSES)
INJURY_CAUSES = deaths.INJURY_CAUSES
SEX_SPECIFIC_CANCERS = deaths.SEX_SPECIFIC_CANCERS
NCHS_INJURY_LABEL = deaths.NCHS_INJURY_LABEL
NCHS_TOTAL_LABEL = nchs.CAUSES.total_label  # "All NCHS Rankable Causes"

# The death topic's glosses, with the two that speak of deaths reworded for
# years lost (its ischemic gloss names the largest category of deaths, and
# its injury gloss points at its own limitations figures).
CAUSE_GLOSS = {
    **deaths.CAUSE_GLOSS,
    "ischemic_heart_and_vascular_disease": (
        "coronary heart disease, including heart attacks, plus "
        "atherosclerosis, aortic aneurysm and other arterial disease"
    ),
    "other_unintentional_injury": (
        "every other unintentional injury; with the seven before it, OASIS's "
        "unintentional injuries (slightly off the NCHS list's total in a few "
        "years; see limitations)"
    ),
}

# =============================================================================
# 3. Gold schema
# =============================================================================

METRIC_COLUMNS = YPLL_TOPIC.metric_columns  # key metric, years, population
STANDARD_COLUMNS = YPLL_TOPIC.standard_columns
TARGET_TYPES = YPLL_TOPIC.target_types
NATURAL_KEYS = YPLL_TOPIC.natural_keys

# The catalog's Georgia Rankable top four causes of years lost, Georgia 2024
# (checked as the top four, in this order).
TOP_CAUSES_2024 = {
    "accidental_poisoning": 58_118.5,
    "ischemic_heart_and_vascular_disease": 52_027.5,
    "suicide": 49_163,
    "motor_vehicle_crashes": 45_928.5,
}
# Georgia's largest category of years lost is ischemic_heart_and_vascular_disease
# every year except these (cause in that year): limitations says so, and
# facts() checks every year, so the 2024 lead is never read as every year's.
LARGEST_NOT_ISCHEMIC = {
    2006: "motor_vehicle_crashes",
    2007: "motor_vehicle_crashes",
    2020: "accidental_poisoning",
    2021: "covid_19",
    2022: "accidental_poisoning",
    2023: "accidental_poisoning",
    2024: "accidental_poisoning",
}
# all_other_causes for Georgia 2024, quoted in limitations.
RESIDUAL_2024 = 149_575
# Sex-specific cancers' Georgia 2024 YPLL rates on the all row and on the
# sex's own row (decision 7), quoted in limitations: the all row divides by
# both sexes under 75, so it runs about half the per-sex rate.
SEX_CANCER_PINS = [
    rt.state_pin(2024, "all", "cancer_breast", **{KEY_METRIC: 125.1}),
    rt.state_pin(2024, "female", "cancer_breast", **{KEY_METRIC: 241.5}),
    rt.state_pin(2024, "all", "cancer_prostate_testis", **{KEY_METRIC: 35.2}),
    rt.state_pin(2024, "male", "cancer_prostate_testis", **{KEY_METRIC: 72.2}),
]
# Georgia's eight unintentional-injury categories summed, minus the NCHS
# list's Unintentional Injuries, in years lost (both OASIS's own figures,
# Georgia, all groups), in the years they differ, and 2009's two totals
# (decision 8; _check_against_nchs reads the NCHS responses).
INJURY_GAPS = {2006: -56.5, 2008: -53.5, 2009: -587.0, 2013: -102.0}
INJURY_2009 = (90_255, 90_842)
# Dementia coding shift (decision 10): unspecified dementia (F03) is in
# other_mental_behavioral_disorders. Georgia years lost in
# rt.DEMENTIA_SHIFT_YEARS (2013, 2016); its deaths are the death topic's
# pinned DEMENTIA_COUNTERPART.
DEMENTIA_COUNTERPART = {"other_mental_behavioral_disorders": (3_663.5, 2_354.5)}
DEMENTIA_COUNTERPART_DEATHS = deaths.DEMENTIA_COUNTERPART
# all_other_causes years lost in the spike years and the years either side
# (decision 10), Georgia.
RESIDUAL_SPIKES = {
    2007: 137_752.5,
    2008: 149_382.5,
    2009: 136_051,
    2011: 127_390.5,
    2012: 140_515.5,
    2013: 136_947.5,
    2014: 137_253,
    2015: 153_956.5,
    2016: 140_462.5,
}

PINS = [
    *yp.ALL_CAUSES_YPLL_PINS,
    *yp.RACE_BREAK_YPLL_PINS,
    *[rt.state_pin(2024, "all", c, **{YPLL: v}) for c, v in TOP_CAUSES_2024.items()],
    rt.state_pin(2024, "all", RESIDUAL, **{YPLL: RESIDUAL_2024}),
    *SEX_CANCER_PINS,
    *yp.dementia_shift_ypll_pins(DEMENTIA_COUNTERPART),
    *yp.dementia_second_move_ypll_pins(),
    *yp.residual_spike_ypll_pins(RESIDUAL, RESIDUAL_SPIKES),
]
STABLE_FROM = rt.RACE_BREAKS_STABLE_FROM

# The cause that holds senile degeneration of the brain (G31.1) in this list
# (the second dementia move's caveat; G31 is in it, as in the death topic).
SENILE_HOLDER = "other_nervous_system_diseases"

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


def _check_against_nchs(gold: pl.DataFrame, manifest: TransformManifest) -> dict:
    """Decision 8: each year's NCHS ``none`` response against this topic.

    ``All NCHS Rankable Causes`` must equal this topic's ``all`` row in years
    lost and rate (OASIS's published figures, NULL-safe) in Georgia and all
    159 counties, every year; the eight unintentional-injury categories,
    summed for Georgia, are compared with the NCHS ``Unintentional
    Injuries`` and must differ exactly in ``INJURY_GAPS`` (2009's totals:
    ``INJURY_2009``). Reads one response a year (the same shared directory; a
    cross-check only, listed on the manifest note ``nchs_cross_check_files``).
    Returns the injury gaps.
    """
    rules = rt.page_rules(BRONZE_DIR, yp.MORTALITY_MODULE)
    fips = rt.county_fips_map(BRONZE_DIR)
    ours_all = gold.filter(
        (pl.col("demographic") == "all") & (pl.col("cause") == "all")
    ).select("year", "county_fips", YPLL, KEY_METRIC)
    ours_injury = dict(
        gold.filter(
            pl.col("county_fips").is_null()
            & (pl.col("demographic") == "all")
            & pl.col("cause").is_in(INJURY_CAUSES)
        )
        .group_by("year")
        .agg(pl.col(YPLL).sum())
        .iter_rows()
    )
    measures = {yp.YPLL_MEASURE: YPLL, yp.YPLL_RATE_MEASURE: KEY_METRIC}
    files, gaps, compared, nchs_2009 = [], {}, 0, None
    for year in EXPECTED_YEARS:
        (path,) = rt.response_files(
            BRONZE_DIR, yp.MORTALITY_MODULE, year, "none", "nchs"
        )
        frame, _ = rt.decode_file(path, rules, measures, year=year, fill_dims=["Cause"])
        frame = frame.filter(~pl.col("is_summary"))
        totals, _ = rt.attach_geography(
            frame.filter(pl.col("Cause") == NCHS_TOTAL_LABEL), fips
        )
        theirs = totals.select("county_fips", YPLL, KEY_METRIC)
        mine = ours_all.filter(pl.col("year") == year).drop("year")
        joined = mine.join(
            theirs, on="county_fips", how="full", nulls_equal=True, suffix="_nchs"
        )
        same = pl.col(YPLL).eq_missing(pl.col(f"{YPLL}_nchs")) & pl.col(
            KEY_METRIC
        ).eq_missing(pl.col(f"{KEY_METRIC}_nchs"))
        bad = joined.filter(~same)
        if joined.height != yp.NUM_PLACES or bad.height:
            raise ValueError(
                f"{year}: all-cause rows differ from the NCHS list's "
                f"{NCHS_TOTAL_LABEL} ({joined.height} places): {bad.head(5)}"
            )
        compared += joined.height
        nchs_injury = frame.filter(
            (pl.col(rt.GEO) == rt.STATE) & (pl.col("Cause") == NCHS_INJURY_LABEL)
        )[YPLL].item()
        if ours_injury[year] != nchs_injury:
            gaps[year] = ours_injury[year] - nchs_injury
        if year == 2009:
            nchs_2009 = nchs_injury
        files.append(f"{year}/{path.name}")
    if gaps != INJURY_GAPS or (ours_injury[2009], nchs_2009) != INJURY_2009:
        raise ValueError(
            f"Unintentional injuries vs NCHS, years lost: gaps {gaps}, 2009 "
            f"{(ours_injury[2009], nchs_2009)}; documented {INJURY_GAPS}, "
            f"{INJURY_2009}: update the pins and the prose."
        )
    manifest.add_note("nchs_cross_check_files", files)
    manifest.add_note("nchs_all_cause_rows_equal", compared)
    return {str(k): v for k, v in gaps.items()}


def _check_largest_category(state: pl.DataFrame) -> None:
    """Stop unless ischemic_heart_and_vascular_disease is Georgia's largest
    category of years lost every year but those ``LARGEST_NOT_ISCHEMIC``
    names, with the category it names (limitations says so)."""
    largest = (
        state.filter(~pl.col("cause").is_in(["all", RESIDUAL]))
        .sort(YPLL, descending=True)
        .group_by("year", maintain_order=True)
        .first()
    )
    exceptions = dict(
        largest.filter(pl.col("cause") != "ischemic_heart_and_vascular_disease")
        .select("year", "cause")
        .iter_rows()
    )
    if exceptions != LARGEST_NOT_ISCHEMIC:
        raise ValueError(
            "Years in which ischemic_heart_and_vascular_disease is not Georgia's "
            f"largest category of years lost: {exceptions}, documented "
            f"{LARGEST_NOT_ISCHEMIC}: update LARGEST_NOT_ISCHEMIC and the prose."
        )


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
    _check_largest_category(state)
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
        "injury_gaps_vs_nchs": _check_against_nchs(gold, manifest),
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

TITLE = "Years of Potential Life Lost by Cause (Georgia Rankable Causes)"
SUMMARY = (
    "Years of potential life lost before 75 and their rate per 100,000 "
    "residents under 75, by Georgia rankable cause (DPH's list: drug "
    "poisoning, crashes, suicide, cancer sites and more), race and ethnicity, "
    f"and sex, Georgia and its counties, {YEARS_TEXT} (DPH OASIS)."
)
SOURCE_URL = "https://oasis.state.ga.us/dtt/mortality"
DEFINITIONS_URL = deaths.DEFINITIONS_URL


def description_text() -> str:
    (poisoning, years), *rest = TOP_CAUSES_2024.items()
    other_years = [
        y for y, c in LARGEST_NOT_ISCHEMIC.items() if c == poisoning and y != 2024
    ]
    return (
        "Years of potential life lost before age 75 (YPLL 75) by Georgia "
        "residents, by underlying cause grouped into OASIS's Georgia rankable "
        f"causes: Georgia DPH's own list of {NUM_CATEGORIES} mutually exclusive "
        "categories, finer than the national NCHS list for injuries and "
        f"cancers, plus {RESIDUAL} (years lost to causes in none of them; our "
        f"calculation) and the all-causes total. Georgia and each of its 159 "
        f"counties, {YEARS_TEXT}, overall, by race and ethnicity and by sex: "
        "the YPLL rate per 100,000 residents under 75 (key metric), the years "
        "lost and the population under 75. Each death before 75 adds 75 minus "
        "the age at death, so early deaths weigh most: use it for which "
        "specific causes take people young. Accidental poisoning (mostly drug "
        "overdoses) is its own cause here, where the NCHS list folds it into "
        "unintentional injuries: it was the largest single cause of Georgia's "
        f"years lost in 2024 ({yp.fmt_years(years)}), ahead of "
        + ", ".join(c.replace("_", " ") for c, _ in rest[:-1])
        + f" and {rest[-1][0].replace('_', ' ')}; it was also the largest in "
        + ", ".join(str(y) for y in other_years[:-1])
        + f" and {other_years[-1]} (ischemic heart and vascular disease is the "
        f"largest in most other years, {EXPECTED_YEARS[-1]} included). Motor "
        "vehicle crashes, falls, firearm accidents, drowning, fires and "
        "suffocation are each their own cause too. There is no heart disease "
        "or all-cancer total: use premature_death_ypll_nchs_rankable for those "
        "and for comparisons with other states. The NCHS and Georgia Rankable "
        "YPLL topics count the same years lost: never add across them. The "
        "same deaths' counts and death rates are in "
        "deaths_by_cause_georgia_rankable; premature_death_ypll_tract has "
        "all-cause years lost by census tract in 5-year windows."
    )


# What Data Talk must read of limitations (its 500-character cut).
LIMITATIONS_CUT_NEEDLES = [
    "NCHS Rankable",
    "not age-adjusted",
    "1-4 deaths",
    "both sexes",
    "20% unknown race",
    "not trends",
]


def _year_runs(years) -> str:
    """Years as prose runs: 2006-2007, 2020 and 2022-2024."""
    runs: list[list[int]] = []
    for year in sorted(years):
        if runs and year == runs[-1][-1] + 1:
            runs[-1].append(year)
        else:
            runs.append([year])
    parts = [str(r[0]) if len(r) == 1 else f"{r[0]}-{r[-1]}" for r in runs]
    return parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]


def largest_category_sentence() -> str:
    """Which category was Georgia's largest in years lost, by year (checked
    by ``_check_largest_category``)."""
    by_cause: dict[str, list[int]] = {}
    for year, cause in LARGEST_NOT_ISCHEMIC.items():
        by_cause.setdefault(cause, []).append(year)
    parts = [f"{cause} in {_year_runs(years)}" for cause, years in by_cause.items()]
    return (
        "Georgia's largest category of years lost is "
        "ischemic_heart_and_vascular_disease in every year, "
        f"{EXPECTED_YEARS[-1]} included, except: " + "; ".join(parts) + "."
    )


def limitations_text(f: dict) -> str:
    """Topic sentences first: Data Talk reads the start (a 500-character cut,
    checked by ``_ypll.check_limitations_cut``)."""
    lo, hi = f["residual_share_min"], f["residual_share_max"]
    without = f["rows_with_years_lost_without_rate"] / f["rows_with_years_lost"]
    sex = {(p["demographic"], p["cause"]): p[KEY_METRIC] for p in SEX_CANCER_PINS}
    ((om_cause, (om_before, om_after)),) = DEMENTIA_COUNTERPART.items()
    om_deaths_before, om_deaths_after = DEMENTIA_COUNTERPART_DEATHS[om_cause]
    top = ", ".join(
        f"{cause} ({yp.fmt_years(years)} years)"
        for cause, years in TOP_CAUSES_2024.items()
    )
    gap_years = sorted(INJURY_GAPS)
    return (
        # Data Talk's window: no decimal point before the cut.
        "Years of potential life lost before 75 by Georgia rankable cause and "
        "home county; the NCHS Rankable YPLL topic counts the same years: "
        "never add across them. The rate is per 100,000 residents under 75, "
        "not age-adjusted. OASIS withholds rates on 1-4 deaths. race_unknown "
        "and all_other_causes have no rate. Sex-specific cancer rates on all "
        f"and race rows divide by both sexes. {yp.race_mask_lead(f['race_mask'])}; "
        f"small groups break before {STABLE_FROM}, not trends. "
        "Breast, cervix/uterus/ovary and prostate/testis cancer YPLL rates on "
        "the all and race rows are per 100,000 residents under 75 of both "
        "sexes (OASIS's rule for these causes, which its YPLL rate follows: "
        "every published rate is the row's years lost over the row's own "
        "population under 75), so they run well below the per-woman or "
        "per-man rates, about half in Georgia (2024: breast "
        f"{sex[('all', 'cancer_breast')]} on the all row against "
        f"{sex[('female', 'cancer_breast')]} on the female row; prostate and "
        f"testis {sex[('all', 'cancer_prostate_testis')]} against "
        f"{sex[('male', 'cancer_prostate_testis')]} on the male row): use the "
        "female or male row for those. "
        f"{yp.YPLL_SENTENCE} {yp.RATE_SENTENCE} {yp.WITHHELD_SENTENCE} "
        f"{yp.no_population_sentence(f)} {without:.0%} of rows with years lost "
        "have no rate, mostly 1-4 deaths in small counties, small groups and "
        f"rare causes. {yp.NOT_EVENTS_SENTENCE} {yp.race_break_ypll_prose(f)} "
        f"{yp.race_mask_sentence(f['race_mask'])} "
        f"{yp.POPULATION_SENTENCE} Georgia 2024's top causes of years lost: "
        f"{top}; {RESIDUAL} held {yp.fmt_years(RESIDUAL_2024)}, more than any "
        f"category, but it is not one cause. {largest_category_sentence()} "
        f"{RESIDUAL} is all minus the {NUM_CATEGORIES} categories: {lo:.0%} to "
        f"{hi:.0%} of Georgia's years lost a year, {YEARS_TEXT}. It holds what "
        "the list leaves out: heart failure and other heart disease (beyond "
        "ischemic, hypertensive and rheumatic), ill-defined causes, most "
        "digestive and skin disease, cancer sites not listed, in situ and "
        "benign neoplasms, injuries of undetermined intent (including drug "
        "overdoses of undetermined intent), complications of medical care and "
        f"pregnancy. {yp.residual_spike_ypll_sentence(RESIDUAL, RESIDUAL_SPIKES)} "
        "For all heart disease or all cancers use the NCHS list's "
        "diseases_of_heart and malignant_neoplasms "
        "(premature_death_ypll_nchs_rankable); never sum this list's "
        "categories for them. The eight unintentional-injury categories "
        "(motor_vehicle_crashes through other_unintentional_injury) together "
        "cover unintentional injuries by OASIS's definitions; their Georgia "
        "years lost match the NCHS list's unintentional_injuries except in "
        + ", ".join(str(y) for y in gap_years[:-1])
        + f" and {gap_years[-1]} (2009: {yp.fmt_years(INJURY_2009[0])} against "
        f"{yp.fmt_years(INJURY_2009[1])} years), so OASIS's own figures differ "
        "slightly between the lists. accidental_poisoning excludes drug "
        "suicides (in suicide) and homicides (in homicide). "
        "hypertension_and_hypertensive_heart_and_renal_disease includes "
        "hypertensive heart disease, which NCHS counts in heart disease, and "
        "ischemic_heart_and_vascular_disease includes atherosclerosis and "
        "aortic aneurysm. covid_19 is 0 before 2020. "
        f"{yp.dementia_shift_ypll_lead(f)}, while {om_cause}, which holds "
        f"unspecified dementia, fell from {yp.fmt_years(om_before)} to "
        f"{yp.fmt_years(om_after)} years (its deaths: {om_deaths_before:,} to "
        f"{om_deaths_after:,}, deaths_by_cause_georgia_rankable): don't read "
        "either series across 2014-2016 as a trend. "
        f"{yp.dementia_second_move_ypll_sentence(SENILE_HOLDER)} Deaths are "
        "placed by county of residence as OASIS geocodes it, so about 4% land in a "
        "different county than in the federal NCHS files. "
        f"{EXPECTED_YEARS[-1]}, the newest year, was added to OASIS on "
        f"{NEWEST_YEAR_ADDED}; OASIS marks no year provisional. "
        f"{yp.COUNTIES_SENTENCE} {yp.NOT_SERVED_SENTENCE} tract_geoid is always "
        "NULL."
    )


def rate_null_meaning(codes: dict[str, int], f: dict) -> str:
    """The YPLL rate's ``null_meaning`` (``_ypll.ypll_rate_null_meaning``,
    then the race mask's clause)."""
    text = yp.ypll_rate_null_meaning(
        codes,
        residual=RESIDUAL,
        no_population=f["no_population_rows"],
        withheld_without_years=f["deaths_checks"][
            "rows_with_1_4_deaths_and_no_year_lost"
        ],
    )
    return f"{text} Also {yp.race_mask_null_meaning(f['race_mask'])}"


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
    "For breast, cervix/uterus/ovary or prostate/testis cancer rates, pin "
    "demographic = 'female' or 'male'. Pin demographic = 'all' and cause = "
    "'all' for totals. For all heart disease or all cancers use "
    "premature_death_ypll_nchs_rankable; it counts the same years lost: never "
    "add figures across the two. For deaths and death rates by the same "
    "causes use deaths_by_cause_georgia_rankable. Read directly with DuckDB "
    "over Parquet."
)


def column_specs(codes: dict[str, dict[str, int]], f: dict) -> list[dict]:
    """The columns, in STANDARD_COLUMNS order (minus detail_level)."""
    cause_values = ", ".join(
        f"{c} ({CAUSE_GLOSS[c]})" if c in CAUSE_GLOSS else c
        for c in CAUSES.codes.values()
        if c != "all"
    )
    top = f["highest_key_metric"]
    ga = yp.ALL_CAUSES_YPLL_PINS[0]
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
            # 57 values: above the emitter's 20-value inference, so authored
            # (it declares the `all` total consumers pin).
            "validValues": CAUSES.valid_values,
            "short_description": "Georgia rankable cause of death",
            "description": (
                "Underlying cause of death, the Georgia rankable categories "
                "(Georgia DPH's own list, finer than NCHS's for injuries and "
                f"cancers) as OASIS lists them: {cause_values}. Plus all (every "
                "death: OASIS's 'All', shown as All Causes) and "
                f"{RESIDUAL} (years lost to causes in none of the "
                f"{NUM_CATEGORIES} categories; our calculation, all minus the "
                f"{NUM_CATEGORIES}). The categories never overlap, and with "
                f"{RESIDUAL} they add up to all. There is no heart disease or "
                "all-cancer category. Breast, cervix/uterus/ovary and "
                "prostate/testis cancer rates divide by both sexes except on "
                f"the male and female rows. ICD-10 codes of each: {DEFINITIONS_URL}."
            ),
        },
        {
            "name": KEY_METRIC,
            "type": "float64",
            "unit": "rate_per_population",
            "key_metric": True,
            "label": "YPLL Rate per 100,000 Residents Under 75",
            "short_description": "Years of life lost before 75 per 100,000 under 75",
            "null_meaning": rate_null_meaning(codes[KEY_METRIC], f),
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
                "under 75, or the race mask applies. The sex-specific cancers' "
                "rates on the all and race "
                "rows divide by both sexes. Georgia 2024, all causes: "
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
            "null_meaning": yp.race_mask_null_meaning(f["race_mask"]),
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
    yp.check_limitations_cut(limitations, LIMITATIONS_CUT_NEEDLES)
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=description_text(),
        title=TITLE,
        summary=SUMMARY,
        columns=column_specs(codes, f),
        source=(
            f"{rt.SOURCE}, Mortality (Georgia Rankable Causes; YPLL 75 and YPLL "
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
                "overdose years lost",
                "suicide years lost",
                "cancer years lost",
            ],
            "es": [
                "años de vida perdidos",
                "YPLL",
                "muertes prematuras",
                "muerte prematura",
                "defunciones prematuras",
                "mortalidad prematura",
                "morir joven",
                "años perdidos por sobredosis",
                "años perdidos por suicidio",
                "muertes prematuras por cáncer",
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
    # Decision 12, after the pins, the NCHS cross-check and the no-population
    # proof (they read the published years); the prose's figures about served
    # rows follow it.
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

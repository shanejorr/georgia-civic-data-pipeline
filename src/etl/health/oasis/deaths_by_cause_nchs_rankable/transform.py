"""Transform OASIS mortality into deaths_by_cause_nchs_rankable.

Deaths of Georgia residents by underlying cause, grouped into the National
Center for Health Statistics (NCHS) rankable causes as OASIS publishes them
(48 categories), for Georgia and its 159 counties, 2000-2025: OASIS's
age-adjusted death rate per 100,000 (key metric), its crude death rate per
100,000, the number of deaths and OASIS's population, overall, by race and
ethnicity (platform race groups) and by sex.

Bronze: the shared directories ``data/bronze/health/oasis/dtt_mortality``
(the Mortality module's GetData responses, ``nchs`` cause batches of the
``none``, ``race-eth`` and ``sex`` requests; 12 responses a year) and
``data/bronze/health/oasis/dtt_population`` (the Population module's
``none``, ``race-eth`` and ``sex`` responses, for ``num_population``).
``topic-status.yaml`` lists both in this topic's own ``bronze:`` field; the
two sibling cause topics keep the shared ``&id008`` anchor. Reading,
decoding, the race mapping and residual, the summary-row cross-checks, the
cell-code handling, the population join and the shared prose are the OASIS
rate-topic helper ``src/etl/health/oasis/_rate_topic.py`` (written with this
topic, the pilot); this file supplies the cause list, pins and prose.

Measure-family verdict (§2a; the structure doc's Measure-Family Assessment,
SPLIT REQUIRED: this topic is family 1, "death (underlying cause)"): deaths,
the crude death rate and the age-adjusted death rate measure the same event;
the population is the crude rate's denominator. YPLL 75 and its rate are
family 2 (the ``premature_death_ypll_*`` topics); SMR significance flags and
the two percent measures are not served.

Key metric (§4c): ``age_adjusted_death_rate_per_100k`` (``rate_per_population``),
with **no ``metric_component``** (decided by Shane 2026-10-27, the
precedent for every age-adjusted rate: deaths and population compose the
crude rate, not the age-adjusted one). ``pooled_rates`` declares
``death_rate_per_100k`` = ``num_deaths`` / ``num_population`` (x 100,000, the
factor its name spells), which ``_rate_topic.check_crude_rate`` proves on
every published crude rate.

Decisions (the run report lists each as made here):

1. **Years 2000-2025**, everything bronze holds from 2000 (pinned:
   ``EXPECTED_YEARS``). 2025 is kept: OASIS marks no year provisional, it
   was added to OASIS on 2026-07-29 (OASIS update log, catalog A1), and its
   total (97,802 deaths) is in line with 2024 (96,886); ``limitations`` names
   it the newest year.
2. **The state row is OASIS's ``Georgia`` row**, an ordinary entry of the
   geography list. ``County Summary`` (equal to it on every count and rate,
   checked on every response) and the ``Selected ... Total`` rows are
   cross-checks only (``_rate_topic.check_summary_rows``; counts on the
   manifest note ``summary_row_checks``).
3. **Causes.** ``All NCHS Rankable Causes`` (the page labels it "All
   Causes") is every death: it equals the OASIS Detailed list's "All Causes"
   in every county (checked 2000, 2020, 2024, 2025 while designing; the
   ``all`` pin holds 2024). The 48 categories never overlap (NCHS's
   definition): OASIS's ``Selected Causes Total`` equals their sum on every
   response, and their sum never exceeds ``all``. ``all_other_causes`` = all
   minus the 48 (82% coverage in 2024, as the catalog found for 2023) is a
   count only; its rates are NULL (OASIS publishes none; computing them is
   a judgment item in the run report).
4. **Demographics.** ``all`` from the ``none`` request; the seven platform
   race groups from race x ethnicity; ``race_unknown`` = all minus those
   seven (deaths only: no population, so no rate); ``male`` / ``female``
   (OASIS has no unknown sex: Selected Sexes Total = All Sexes, and male +
   female = all, a quality check).
5. **Cell codes.** OASIS never codes a death count (no count is suppressed
   in this module, all years: the run stops otherwise, since the
   residuals and prose depend on it). Rate codes become NULL with a
   ``null_meaning`` worded from the codes present (``-5`` rate on 1-4
   deaths; ``-2`` zero population, which for the age-adjusted rate also
   occurs where any age group of the place and group has no population,
   even one with no deaths, so a crude rate can exist beside it; ``-3``
   deaths above population). ``null`` is zero: a group with no deaths has rates of
   0 where it has residents.
5a. **No rate on no population** (decided by Shane 2026-10-28, data-review-
   claude Judgment Call 1; the helper's decision 7, for every OASIS rate
   topic): where the group has no residents in the place (population 0, as
   OASIS publishes it) OASIS shows rates of 0, which are undefined. The
   helper NULLs both rates there (29,922 cells in each rate column,
   2000-2025: 611 place-group-years, mostly pacific_islander), keeps the
   deaths (0) and records each column
   and year as a masked-value event; ``null_meaning`` quotes the totals.
   The 18 rows with deaths and no population (9 place-group-years) keep
   OASIS's own NULLs (``-2``, and the residual's no-rate), counted on the
   manifest note ``no_population_rows_with_events``.
6. **Pinned probe values** (catalog, OASIS section): Georgia 2024 all causes
   96,886 deaths, crude rate 864.7, age-adjusted 762.2; Cobb 2024 4,952
   deaths (``_rate_topic.ALL_CAUSES_DEATH_PINS``, shared by the three cause
   lists). ``_rate_topic.assert_pins`` stops the run if any moves.
7. **Race series breaks are caveated, not masked** (data-review-claude Fix
   2 and Judgment Call 2): the smaller race groups' early series reproduce
   OASIS but break in ways that look like recording changes (multiracial
   deaths 10, 253, 8 in 2007-2009; native_american's age-adjusted rate
   1,227.8 in 2005, 89.3 in 2008). ``limitations`` says so inside Data
   Talk's first 500 characters and in detail later; the quoted figures are
   pinned (``_rate_topic.RACE_BREAK_DEATH_PINS``, the sentence
   ``race_break_death_prose``: the same deaths in every cause list).
8. **``cause`` declares its 50 values** (``CauseList.valid_values``; review
   fix): the emitter infers an enum only up to 20 values, and without one the
   contract declares no ``all`` total for consumers to pin.
9. **Dementia coding shift, 2014-2016, caveated** (decided by Shane
   2026-10-28; the Detailed review's Judgment Call 1). alzheimers_disease
   rose from 2,042 (2013) to 4,017 (2016) while unspecified dementia, which
   NCHS does not rank, fell; here it shows through all_other_causes (14,382
   to 12,726). One sentence after Data Talk's cut, the figures pinned
   (``DEMENTIA_COUNTERPART``). Then the second move, 2014-2025 (Shane,
   2026-10-29): deaths also moved into senile degeneration of the brain
   (G31.1, 5 deaths in 2013, 3,947 in 2025; also in all_other_causes here)
   while Alzheimer's age-adjusted rate fell from 47.8 (2018) to 30.9 (2025)
   (``rt.dementia_second_move_sentence``, pinned).
10. **all_other_causes jumps in 2008, 2012 and 2015** (13,166, 14,897,
   14,864; decided by Shane 2026-10-28): one sentence says that in OASIS's
   Detailed list those extra deaths are in none of its groups, mostly
   ill-defined or unknown causes (R codes), and that why is our reading, not
   documented. The spike years and the years either side are pinned
   (``RESIDUAL_SPIKES``).
11. **Race rows where race or ethnicity is mostly unknown** (Shane,
   2026-10-29, decision 3, every OASIS topic with race rows): where
   race_unknown is more than 20% of a county-year's deaths (cause ``all``),
   each race group's deaths and both rates are NULL on every cause of that
   county-year (``_hospital.mask_unknown_race`` over ``_rate_topic``'s shared
   mask; manifest note ``unknown_race_masked_place_years``). The rows, their
   population and the all, sex and race_unknown rows stay; Georgia is never
   masked (52 county-years, 2000-2006, when race_unknown was large: decision
   7). Applied after the pins and the no-population proof, which read the
   published counts; the figures the prose quotes about served rows
   (``served_facts``) follow it. The cause, race-group and county sums leave
   the masked rows out, ``race_group_counties_bounded_by_georgia`` bounds
   them, and two checks hold the mask both ways.

Reading: bronze is gzipped JSON API responses, which ``read_bronze_file``
(CSV/XLS/XLSX) does not read. Each response goes through the shared decoder
(``_dtt.decode``), which raises unless the value count is exactly rows x
measures, so no row can be lost silently; ``decode_file`` also stops on a
missing measure or a negative value left after decoding. Rows per response
are on the manifest (``files_processed``), and every decoded row not carried
to gold is recorded as filtered with its reason (summary rows, OASIS race
cells that are not a platform group, the duplicate total rows).

Memory: one response is decoded at a time, and each year is finished
(counts checked, codes counted and dropped, crude rates proved, harmonized,
collision-guarded, deduplicated, geography nulled) before the next is read
(``_rate_topic.build_gold``), then exported a year at a time
(``_rate_topic.export_by_year``).

Dedup tie-break: a documented no-op. Each (year, place, group, cause) is
built once (one ``none`` row, one race x ethnicity cell, one sex row, one
residual); ``sort_col`` = ``num_deaths`` would keep the published count if a
key ever repeated, and the collision guard runs first
(``_rate_topic.finish_year``).

§4b masks: decision 5a (the helper's ``mask_no_population_rates``: a rate
on no population is undefined) and the race mask (decision 11, a quality
mask like OASIS's own 20% rule). Otherwise counts are whole numbers
>= 0, rates >= 0 and the crude rate is exactly deaths / population x 100,000
wherever published; nothing else is impossible on its scale.
Extreme-but-conceivable values are preserved as
published (small groups' rates on 5+ deaths can be very high; the highest
key-metric value is recorded on the manifest note ``extremes``).

Quality checks authored (§15b): crude rate = deaths / population x 100,000;
rates NULL on 1-4 deaths; zero deaths -> rates 0 where published; no rate
where the population is 0 (``_rate_topic.no_population_check``);
race_unknown has no population or rate; all_other_causes has no rate;
population present on every other row and the same on every cause row of a
place and group; the 48 causes plus all_other_causes add to all; the race
groups add to all; male + female add to all; the race groups' and the
sexes' populations add to all; counties' deaths and populations add to
Georgia's; the full grid
(160 places x 11 groups x 50 causes) every year; tract_geoid NULL; year >=
2000. The race mask both ways (no race group's figure in a masked
county-year, deaths NULL nowhere else); the sums of deaths leave the masked
rows out, and the race groups' county deaths are bounded by Georgia's.

Usage:
    uv run python -m src.etl.health.oasis.deaths_by_cause_nchs_rankable.transform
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

TOPIC = "deaths_by_cause_nchs_rankable"
BRONZE_DIR = rt.OASIS_ROOT / "dtt_mortality"
GOLD_DIR = Path("data/gold/health/deaths_by_cause_nchs_rankable")

# Every year bronze holds from 2000 on; a new year stops the run until the
# dated prose (2025 is the newest year) is updated.
EXPECTED_YEARS = tuple(range(2000, 2026))
YEARS_TEXT = f"{EXPECTED_YEARS[0]}-{EXPECTED_YEARS[-1]}"
NEWEST_YEAR_ADDED = "2026-07-29"  # OASIS update log (catalog A1)

MEASURES = rt.DEATH_MEASURES
KEY_METRIC = MEASURES.adjusted_col
CRUDE = MEASURES.crude_col
COUNT = MEASURES.count_col
POPULATION = rt.POPULATION_COL
RESIDUAL = "all_other_causes"

# =============================================================================
# 2. The NCHS rankable cause list (OASIS label -> gold code)
# =============================================================================

# OASIS's NCHS Rankable Causes, in the page's order (config/data/causes.json).
# Codes are short snake_case names of NCHS's categories; the description
# lists the OASIS label of each.
NCHS_CAUSES: dict[str, str] = {
    "All NCHS Rankable Causes": "all",
    "Septicemia": "septicemia",
    "Human Immunodeficiency Virus (HIV) Disease": "hiv_disease",
    "Tuberculosis": "tuberculosis",
    "Meningococcal Infection": "meningococcal_infection",
    "Salmonella Infections": "salmonella_infections",
    "Shigellosis and Amebiasis": "shigellosis_and_amebiasis",
    "Whooping Cough": "whooping_cough",
    "Scarlet Fever and Erysipelas": "scarlet_fever_and_erysipelas",
    "Syphilis": "syphilis",
    "Acute Poliomyelitis": "acute_poliomyelitis",
    "Arthropod-Borne Viral Encephalitis": "arthropod_borne_viral_encephalitis",
    "Measles": "measles",
    "Viral Hepatitis": "viral_hepatitis",
    "Malaria": "malaria",
    "COVID-19": "covid_19",
    "Malignant Neoplasms": "malignant_neoplasms",
    "In Situ Neoplasms, Benign Neoplasms and Neoplasms of Uncertain or Unknown "
    "Behavior": "in_situ_benign_and_uncertain_neoplasms",
    "Anemias": "anemias",
    "Diabetes Mellitus": "diabetes_mellitus",
    "Nutritional Deficiencies": "nutritional_deficiencies",
    "Alzheimer's Disease": "alzheimers_disease",
    "Parkinson's Disease": "parkinsons_disease",
    "Meningitis": "meningitis",
    "Essential (Primary) Hypertension and Hypertensive Renal Disease": (
        "hypertension_and_hypertensive_renal_disease"
    ),
    "Diseases of Heart": "diseases_of_heart",
    "Cerebrovascular Diseases": "cerebrovascular_diseases",
    "Atherosclerosis": "atherosclerosis",
    "Aortic Aneurysm and Dissection": "aortic_aneurysm_and_dissection",
    "Influenza and Pneumonia": "influenza_and_pneumonia",
    "Acute Bronchitis and Bronchiolitis": "acute_bronchitis_and_bronchiolitis",
    "Chronic Lower Respiratory Diseases (CLRD)": "chronic_lower_respiratory_diseases",
    "Pneumoconioses and Chemical Effects": "pneumoconioses_and_chemical_effects",
    "Pneumonitis Due to Solids and Liquids": "pneumonitis_due_to_solids_and_liquids",
    "Chronic Liver Disease and Cirrhosis": "chronic_liver_disease_and_cirrhosis",
    "Peptic Ulcer": "peptic_ulcer",
    "Diseases of Appendix": "diseases_of_appendix",
    "Hernia": "hernia",
    "Cholelithiasis and Other Disorders of Gallbladder": (
        "cholelithiasis_and_gallbladder_disorders"
    ),
    "Nephritis, Nephrotic Syndrome and Nephrosis": (
        "nephritis_nephrotic_syndrome_and_nephrosis"
    ),
    "Infections of Kidney": "infections_of_kidney",
    "Hyperplasia of Prostate": "hyperplasia_of_prostate",
    "Inflammatory Diseases of Female Pelvic Organs": (
        "inflammatory_diseases_of_female_pelvic_organs"
    ),
    "Certain Conditions Originating in the Perinatal Period": "perinatal_conditions",
    "Congenital Malformations, Deformations and Chromosomal Abnormalities": (
        "congenital_malformations"
    ),
    "Unintentional Injuries": "unintentional_injuries",
    "Intentional Self-Harm (Suicide)": "suicide",
    "Assault (Homicide)": "homicide",
    "Legal Intervention": "legal_intervention",
}
NUM_CATEGORIES = len(NCHS_CAUSES) - 1  # 48, without the "all" total

CAUSES = rt.CauseList(
    source="NCHS Rankable Causes",
    slug="nchs",
    total_label="All NCHS Rankable Causes",
    codes=NCHS_CAUSES,
    exclusive=True,
    residual=RESIDUAL,
)
RATE_TOPIC = rt.RateTopic(
    module="mortality", bronze_dir=BRONZE_DIR, measures=MEASURES, causes=CAUSES
)

# =============================================================================
# 3. Gold schema
# =============================================================================

# The gold layout every OASIS rate topic shares (from the helper's RateTopic).
METRIC_COLUMNS = RATE_TOPIC.metric_columns  # key metric, crude, count, population
STANDARD_COLUMNS = RATE_TOPIC.standard_columns
TARGET_TYPES = RATE_TOPIC.target_types
NATURAL_KEYS = RATE_TOPIC.natural_keys
NUM_PLACES = 160  # Georgia + 159 counties
ROWS_PER_YEAR = NUM_PLACES * len(rt.DEMOGRAPHICS) * (len(NCHS_CAUSES) + 1)

# all_other_causes for Georgia 2024, quoted in limitations (pinned).
RESIDUAL_2024 = 17_404

# Dementia coding shift (decision 9): the residual holds unspecified
# dementia, which NCHS does not rank. Georgia deaths in
# rt.DEMENTIA_SHIFT_YEARS (2013, 2016), quoted in limitations.
DEMENTIA_COUNTERPART = {RESIDUAL: (14_382, 12_726)}
# all_other_causes in the spike years and the years either side (decision
# 10), Georgia, quoted in limitations.
RESIDUAL_SPIKES = {
    2007: 10_737,
    2008: 13_166,
    2009: 11_741,
    2011: 12_782,
    2012: 14_897,
    2013: 14_382,
    2014: 13_865,
    2015: 14_864,
    2016: 12_726,
}

# Probe values (the catalog's all-cause figures), the race-series breaks, and
# the figures of the dementia and residual caveats: a re-pull that moves one
# stops the run. Rates compare at OASIS's 0.1.
PINS = [
    *rt.ALL_CAUSES_DEATH_PINS,
    *rt.RACE_BREAK_DEATH_PINS,
    *rt.dementia_shift_pins(DEMENTIA_COUNTERPART),
    *rt.dementia_second_move_pins(),
    *rt.residual_spike_pins(RESIDUAL, RESIDUAL_SPIKES),
]
STABLE_FROM = rt.RACE_BREAKS_STABLE_FROM

# Decision 11: the race mask's share is on all causes; it NULLs the race
# groups' deaths and both rates on every cause.
EVENT = "deaths"
RACE_MASK_COLUMNS = [KEY_METRIC, CRUDE, COUNT]
RACE_MASK_TOTAL = "cause = 'all'"

# =============================================================================
# 4. Pipeline steps
# =============================================================================


def facts(gold: pl.DataFrame, manifest: TransformManifest) -> dict:
    """Data-derived figures the prose quotes, checked and put on the manifest."""
    rt.assert_pins(gold, PINS, MEASURES)
    state = gold.filter(
        pl.col("county_fips").is_null() & (pl.col("demographic") == "all")
    )
    shares = (
        state.group_by("year")
        .agg(
            resid=pl.col(COUNT).filter(pl.col("cause") == RESIDUAL).first(),
            total=pl.col(COUNT).filter(pl.col("cause") == "all").first(),
        )
        .with_columns(share=pl.col("resid") / pl.col("total"))
        .sort("year")
    )
    resid_2024 = shares.filter(pl.col("year") == 2024)["resid"].item()
    if resid_2024 != RESIDUAL_2024:
        raise ValueError(
            f"Georgia 2024 {RESIDUAL} is {resid_2024}, documented "
            f"{RESIDUAL_2024}: update RESIDUAL_2024 and the prose."
        )
    # Decision 5a: the manifest's masked-value totals (what null_meaning
    # quotes) are exactly the gold rows of published causes with no
    # population and no deaths, all NULL now.
    masked = rt.no_population_masked(manifest, MEASURES)
    no_pop = gold.filter(
        (pl.col(POPULATION) == 0) & (pl.col(COUNT) == 0) & (pl.col("cause") != RESIDUAL)
    )
    left = no_pop.filter(pl.col(KEY_METRIC).is_not_null() | pl.col(CRUDE).is_not_null())
    if left.height or set(masked.values()) != {no_pop.height}:
        raise ValueError(
            f"no-population mask: manifest {masked}, gold {no_pop.height} rows "
            f"({left.height} still with a rate)"
        )
    out = {
        "residual_share_min": shares["share"].min(),
        "residual_share_max": shares["share"].max(),
        "residual_2024": resid_2024,
        "no_population_masked": masked,
        "no_population_masked_by_demographic": dict(
            sorted(no_pop.group_by("demographic").len().iter_rows())
        ),
        **rt.race_break_death_facts(gold),
    }
    manifest.add_note("prose_facts", out)
    return out


def mask_race(gold: pl.DataFrame, manifest: TransformManifest) -> tuple:
    """Decision 11 on the finished gold: the share on all causes."""
    return hosp.mask_unknown_race(
        gold,
        manifest,
        count=COUNT,
        columns=RACE_MASK_COLUMNS,
        total=pl.col("cause") == "all",
    )


def served_no_population(gold: pl.DataFrame) -> dict:
    """Decision 5a's rows as served: no residents and no deaths. The race
    mask NULLs the count of those in its county-years, so the null_meaning
    figure and the limitations' "the count stays 0" are taken after it
    (round-2 review); ``main`` checks the two parts add up to the mask's."""
    no_pop = gold.filter((pl.col(POPULATION) == 0) & (pl.col("cause") != RESIDUAL))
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
    # (published groups and causes only: race_unknown and the residual never
    # have a rate; masked race rows have no count).
    published = gold.filter(
        (pl.col(COUNT) > 0)
        & (pl.col("demographic") != rt.RACE_UNKNOWN)
        & (pl.col("cause") != RESIDUAL)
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

TITLE = "Deaths by Cause (NCHS Rankable Causes)"
SUMMARY = (
    "Age-adjusted and crude death rates and deaths by NCHS rankable cause, "
    f"race and ethnicity, and sex, Georgia and its counties, {YEARS_TEXT} "
    "(DPH OASIS)."
)
SOURCE_URL = "https://oasis.state.ga.us/dtt/mortality"
DEFINITIONS_URL = "https://oasis.state.ga.us/dtt/content/DefMort.html"

# Glosses worth giving in the cause description (other codes read as named).
CAUSE_GLOSS = {
    "hiv_disease": "HIV disease",
    "malignant_neoplasms": "every cancer",
    "in_situ_benign_and_uncertain_neoplasms": (
        "in situ, benign and uncertain or unknown behavior neoplasms"
    ),
    "hypertension_and_hypertensive_renal_disease": (
        "essential hypertension and hypertensive renal disease"
    ),
    "diseases_of_heart": "heart disease",
    "cerebrovascular_diseases": "stroke",
    "chronic_lower_respiratory_diseases": "CLRD",
    "perinatal_conditions": "certain conditions originating in the perinatal period",
    "congenital_malformations": (
        "congenital malformations, deformations and chromosomal abnormalities"
    ),
    "unintentional_injuries": (
        "accidents, including unintentional drug overdoses, falls and motor "
        "vehicle crashes"
    ),
    "suicide": "intentional self-harm",
    "homicide": "assault",
}


def description_text() -> str:
    return (
        "Deaths of Georgia residents by underlying cause, grouped into the NCHS "
        "rankable causes: the National Center for Health Statistics list used "
        f"to rank the leading causes of death nationally ({NUM_CATEGORIES} "
        "categories as Georgia DPH's OASIS publishes them), plus "
        f"{RESIDUAL} (deaths in none of them; our calculation) and the "
        f"all-causes total. Georgia and each of its 159 counties, {YEARS_TEXT}, "
        "overall, by race and ethnicity and by sex: the age-adjusted death rate "
        "per 100,000 (key metric), the crude death rate per 100,000, the number "
        "of deaths and the population. Use it for leading causes and for "
        "comparisons with other states and CDC figures. OASIS's Georgia "
        "Rankable list (deaths_by_cause_georgia_rankable) splits injuries and "
        "cancers more finely: accidental poisoning (mostly unintentional drug "
        "overdoses; 94% drugs per OASIS's definitions page), accidental "
        "firearm discharge and motor vehicle crashes are each their own cause, "
        "while firearm suicides and homicides stay in suicide and homicide. "
        "OASIS Detailed (deaths_by_cause_detailed) has nested cause groups; all "
        "three count the same deaths."
    )


def limitations_text(f: dict) -> str:
    """Topic sentences first: Data Talk reads the start (a 500-character cut)."""
    lo, hi = f["residual_share_min"], f["residual_share_max"]
    without = f["nonzero_rows_without_rate"] / f["nonzero_rows"]
    resid_2013, resid_2016 = DEMENTIA_COUNTERPART[RESIDUAL]
    return (
        "Deaths by NCHS rankable cause and county of residence; the Georgia "
        "Rankable and Detailed topics count the same deaths: never add across "
        "them. OASIS withholds rates on 1-4 deaths (NULL). race_unknown "
        "and all_other_causes (deaths in no category; Georgia 2024: "
        f"{f['residual_2024']:,}) are our counts, with no rate. Compare with "
        f"the age-adjusted rate, never by adding rates. {race_mask_lead(f)}; "
        f"small groups' series break before {STABLE_FROM}, not trends. "
        f"{rt.AGE_ADJUSTED_SENTENCE} {fitted(rt.SUPPRESSION_SENTENCE, SMALL_CELL)} "
        f"{no_population_sentence(f)} {without:.0%} of rows with at least one "
        "death have no age-adjusted rate, mostly 1-4 deaths in small "
        f"counties, small groups and rare causes. {race_prose(f)} "
        f"{rt.POPULATION_SENTENCE} all_other_causes is all minus the "
        f"{NUM_CATEGORIES} categories: {lo:.0%} to {hi:.0%} of Georgia's deaths "
        f"a year, {YEARS_TEXT}. "
        f"{rt.residual_spike_sentence(RESIDUAL, RESIDUAL_SPIKES)} NCHS ranks 52 "
        "causes; OASIS's list lacks four "
        "(Clostridium difficile infection, pregnancy and childbirth, "
        "complications of medical and surgical care, operations of war), whose "
        "deaths are in all_other_causes, as are drug overdoses of undetermined "
        "intent (OASIS's list has no such category). unintentional_injuries "
        "includes unintentional drug overdoses, falls and motor vehicle "
        "crashes; suicide includes drug suicides; covid_19 is 0 before 2020. "
        f"{rt.dementia_shift_lead()}, while {RESIDUAL}, which holds unspecified "
        "dementia (the NCHS list does not rank it), fell from "
        f"{resid_2013:,} to {resid_2016:,}: don't read either series across "
        f"2014-2016 as a trend. {rt.dementia_second_move_sentence(RESIDUAL)} "
        "Deaths are placed by county of residence as OASIS geocodes it, so "
        "about 4%% land in a different county than in the federal NCHS files. "
        f"{EXPECTED_YEARS[-1]}, the newest year, was added to OASIS on "
        f"{NEWEST_YEAR_ADDED}; OASIS marks no year provisional. "
        f"{COUNTIES_SENTENCE} {rt.NOT_SERVED_SENTENCE} tract_geoid is always NULL."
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
        f"({year_runs(m['place_years_by_year'])}) with over 20% unknown race "
        "or ethnicity"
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


def race_prose(f: dict) -> str:
    """The helper's race prose, its add-up clause fitted to the race mask,
    then the mask's sentence (after Data Talk's cut)."""
    text = rt.race_break_death_prose(f)
    old, new = RACE_ADD_UP
    if text.count(old) != 1:
        raise ValueError(f"the helper's race sentence changed: {text[:300]}")
    return f"{text.replace(old, new)} {race_mask_sentence(f)}"


USAGE = (
    "Compare counties, race groups or sexes, or follow a place over time, with "
    f"{KEY_METRIC}: it removes differences in age mix, and never adds or "
    "averages across rows. To combine places or groups, add the counts of the "
    f"rows that have one: SUM({COUNT}) * 100000 / SUM({POPULATION}) over rows "
    f"where {COUNT} is not NULL is their crude death rate (pooled_rates), "
    f"which equals {CRUDE} wherever OASIS publishes that rate. Never compute "
    "it for a single row: where OASIS withholds a rate (1-4 deaths), that "
    "would rebuild what OASIS withholds. Race rows the race mask NULLs "
    "(county-years with over 20% of deaths of unknown race or ethnicity) are "
    "left out of both sums, so a race group pooled over counties in those years is not "
    "Georgia's: use Georgia's own row. "
    f"{POPULATION} repeats "
    "on every cause row: never sum it across causes. Rank leading causes "
    f"within one place and year over the {NUM_CATEGORIES} categories, leaving "
    f"out cause = 'all' and '{RESIDUAL}' (not one cause). Pin demographic = "
    "'all' and cause = 'all' for totals. The Georgia Rankable and Detailed "
    "topics count the same deaths: never add figures across them. Read "
    "directly with DuckDB over Parquet."
)


def column_specs(codes: dict[str, dict[str, int]], f: dict) -> list[dict]:
    """The columns, in STANDARD_COLUMNS order (minus detail_level)."""
    cause_values = ", ".join(
        f"{c} ({CAUSE_GLOSS[c]})" if c in CAUSE_GLOSS else c
        for c in NCHS_CAUSES.values()
        if c != "all"
    )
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
            "example": "13067",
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
            # 50 values: above the emitter's 20-value inference, so authored
            # (it declares the `all` total consumers pin; review fix).
            "validValues": CAUSES.valid_values,
            "short_description": "NCHS rankable cause of death",
            "description": (
                "Underlying cause of death, the NCHS rankable categories as "
                f"OASIS lists them: {cause_values}. Plus all (every death: "
                "OASIS's 'All NCHS Rankable Causes', shown as All Causes) and "
                f"{RESIDUAL} (deaths in none of the {NUM_CATEGORIES} "
                f"categories; our calculation, all minus the {NUM_CATEGORIES}). "
                f"The categories never overlap, and with {RESIDUAL} they add "
                f"up to all. ICD-10 codes of each: {DEFINITIONS_URL}."
            ),
        },
        {
            "name": KEY_METRIC,
            "type": "float64",
            "unit": "rate_per_population",
            "key_metric": True,
            "short_description": "Deaths per 100,000 residents, adjusted for age",
            "null_meaning": rt.rate_null_meaning(
                codes[KEY_METRIC],
                adjusted=True,
                residual=RESIDUAL,
                event="deaths",
                no_population=f["no_population_rows"],
            )
            + f" Also {race_masked}",
            "description": (
                "OASIS's age-adjusted death rate per 100,000 residents of the "
                "place and group (weighted by the year 2000 U.S. standard "
                "million): the fair comparison across places, groups and years "
                "with different age mixes. Never add or average it across rows. "
                "0 where the group had no deaths; NULL where it has no residents "
                f"in the place ({POPULATION} 0). Georgia 2024, all causes: "
                f"762.2. The highest, {top[KEY_METRIC]:,.1f} ({top['cause']}, "
                f"{top['demographic']}, county {top['county_fips']}, "
                f"{top['year']}: {top[COUNT]} deaths), is preserved as "
                "published: a small group's rate on few deaths."
            ),
        },
        {
            "name": CRUDE,
            "type": "float64",
            "unit": "rate_per_population",
            "null_meaning": rt.rate_null_meaning(
                codes[CRUDE],
                adjusted=False,
                residual=RESIDUAL,
                event="deaths",
                no_population=f["no_population_rows"],
            )
            + f" Also {race_masked}",
            "description": (
                "OASIS's crude death rate: deaths per 100,000 residents of the "
                f"place and group ({COUNT} / {POPULATION} x 100,000). Combine "
                f"places or groups as SUM({COUNT}) * 100000 / SUM({POPULATION}) "
                f"over the rows with a {COUNT} (race rows the race mask NULLs "
                "left out). "
                "0 where the group had no deaths; NULL where it has no residents "
                f"in the place ({POPULATION} 0). Georgia 2024, all causes: "
                "864.7."
            ),
        },
        {
            "name": COUNT,
            "type": "int64",
            "unit": "count",
            "null_meaning": race_masked,
            "description": (
                "Deaths of residents of the place and group whose underlying "
                "cause is in the category. OASIS publishes every count, however "
                f"small; NULL only by the race mask. race_unknown and {RESIDUAL} "
                "are our "
                "subtractions from OASIS's counts. Georgia 2024, all causes: "
                "96,886."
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
            "name": "all_other_causes_has_no_rate",
            "description": f"{RESIDUAL} is our residual count: no rate.",
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE cause = '{RESIDUAL}' "
                f"AND {rates}"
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
        hosp.skip_null_rows(
            {
                "name": "causes_add_to_all",
                "description": (
                    f"The {NUM_CATEGORIES} categories plus {RESIDUAL} add up to "
                    "cause = 'all' for every place, year and group."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM (SELECT year, county_fips, demographic, "
                    f"SUM(CASE WHEN cause = 'all' THEN {COUNT} END) AS total, "
                    f"SUM(CASE WHEN cause <> 'all' THEN {COUNT} END) AS parts, "
                    "COUNT(CASE WHEN cause <> 'all' THEN 1 END) AS n "
                    "FROM {object} GROUP BY year, county_fips, demographic) "
                    "WHERE total IS NULL OR parts IS NULL OR total <> parts "
                    f"OR n <> {NUM_CATEGORIES + 1}"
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
                f"groups x {len(NCHS_CAUSES) + 1} causes = {ROWS_PER_YEAR:,} rows."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, COUNT(*) AS n FROM {object} "
                f"GROUP BY year) WHERE n <> {ROWS_PER_YEAR}"
            ),
            "mustBe": 0,
        },
        {
            "name": "covid_19_zero_before_2020",
            "description": "covid_19 has no deaths before 2020.",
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


# What Data Talk must read of limitations (its 500-character cut).
CUT_NEEDLES = ["Rankable and Detailed", "1-4 deaths", "20% unknown race", "not trends"]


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
            f"{rt.SOURCE}, Mortality (NCHS Rankable Causes); {rt.POPULATION_SOURCE}"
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
                    f"{POPULATION} is the place and group's whole population, "
                    "repeated on every cause row as the denominator of that "
                    "row's rate, so a sum across causes counts the same "
                    "residents again."
                ),
                "metrics": [POPULATION],
            }
        ],
        pooled_rates=[{"column": CRUDE, "numerator": COUNT, "denominator": POPULATION}],
        search_aliases={
            "en": [
                "leading causes of death",
                "top killers",
                "heart disease deaths",
                "cancer deaths",
                "stroke deaths",
                "diabetes deaths",
                "suicide deaths",
                "people dying",
                "mortality by cause",
                "CDC cause list",
            ],
            "es": [
                "principales causas de muerte",
                "enfermedad del corazón",
                "muertes por cáncer",
                "derrame cerebral",
                "muertes por diabetes",
                "suicidio",
                "enfermedades mortales",
                "mortalidad por causa",
                "defunciones por causa",
                "lista de causas CDC",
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
    combined, codes = rt.build_gold(RATE_TOPIC, years, manifest)
    # The one §4b mask (rates on no population, decision 5a) ran in the
    # helper's build_year and is on the manifest; nothing else is impossible
    # on its scale. The decoder's negative-value guard and the crude-rate
    # proof stop otherwise.
    f = facts(combined, manifest)
    # Decision 11, after the pins and the no-population proof (they read the
    # published counts); the prose's figures about served rows follow it.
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

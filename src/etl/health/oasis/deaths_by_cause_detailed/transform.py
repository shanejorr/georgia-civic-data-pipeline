"""Transform OASIS mortality into deaths_by_cause_detailed.

Deaths of Georgia residents by underlying cause, in OASIS's Detailed cause
list (nested): 15 cause groups (ICD-10 chapters such as cancers or major
cardiovascular diseases) and the 68 specific causes listed under them, plus
the all-causes total, for Georgia and its 159 counties, 2000-2025: OASIS's
age-adjusted death rate per 100,000 (key metric), its crude death rate per
100,000, the number of deaths and OASIS's population, overall, by race and
ethnicity (platform race groups) and by sex.

Bronze: the shared directories ``data/bronze/health/oasis/dtt_mortality``
(the Mortality module's GetData responses, ``detailed`` cause batches of the
``none``, ``race-eth`` and ``sex`` requests; 20 responses a year) and
``data/bronze/health/oasis/dtt_population`` (the Population module's
``none``, ``race-eth`` and ``sex`` responses, for ``num_population``), both
in this topic's ``bronze:`` field. Reading, decoding, the race mapping, the
summary-row cross-checks, the cell-code handling, the population join, the
no-population mask and the shared prose are the OASIS rate-topic helper
``src/etl/health/oasis/_rate_topic.py`` (the pilot,
``deaths_by_cause_nchs_rankable``, set the pattern); this file supplies the
cause list and its hierarchy, the Detailed list's own cross-check, pins and
prose.

Measure-family verdict (§2a; the structure doc's Measure-Family Assessment,
SPLIT REQUIRED: this topic is family 1, "death (underlying cause)"): deaths,
the crude death rate and the age-adjusted death rate measure the same event;
the population is the crude rate's denominator. YPLL 75 and its rate are
family 2 (the ``premature_death_ypll_*`` topics); SMR significance flags and
the two percent measures are not served.

Key metric (§4c): ``age_adjusted_death_rate_per_100k`` (``rate_per_population``),
with **no ``metric_component``** (decided by Shane 2026-10-27, the
precedent for every age-adjusted rate). ``pooled_rates`` declares
``death_rate_per_100k`` = ``num_deaths`` / ``num_population`` (x 100,000, the
factor its name spells), which ``_rate_topic.check_crude_rate`` proves on
every published crude rate.

Decisions (the run report lists each as made here):

1. **Years 2000-2025**, everything bronze holds from 2000 (pinned:
   ``EXPECTED_YEARS``), as in the pilot: OASIS marks no year provisional and
   2025 was added on 2026-07-29.
2. **The state row is OASIS's ``Georgia`` row.** ``County Summary`` and the
   ``Selected ... Total`` rows are cross-checks only (manifest note
   ``summary_row_checks``).
3. **Causes nest** (``CauseList.nested``): OASIS lists 15 groups, each
   followed by the causes it contains (the page's ``config/data/causes.json``
   keys each group to its members; the response itself carries no parent
   code or indentation). ``CAUSE_TREE`` pins that hierarchy and the run stops
   if the page's list differs (``_rate_topic.check_page_cause_tree``).
   ``cause`` is declared ``non_additive`` (every count metric) and there is
   no residual row. What the data shows, on every place, year and group
   (``_rate_topic.cause_hierarchy_checks``): a listed cause never exceeds its
   group, and the causes of a group never add to more than it (they never
   overlap); they add up to the group exactly in four groups (endocrine,
   mental, nervous, genitourinary, whose "all other" cause covers the rest of
   the chapter); the 15 groups never add to more than ``all``. ``all`` is
   every death: Georgia 2024 is 96,886, the pilot's figure.
4. **Selected Causes Total**: for a nested list OASIS's row is the sum of
   the selected *listed causes* (the groups and the total are left out),
   checked on every response of every year by the helper's summary-row
   check as it reads them (``_rate_topic.check_summary_rows``; this topic
   read every response a second time for it until 2026-10-28).
5. **Codes are OASIS's meaning, not its label**, where the label misleads:
   "Meningitis" is A39 (meningococcal infection) only, so
   ``meningococcal_infection``; "Throat Cancer" is C15, ``esophageal_cancer``;
   "Skin Cancer" is C43, ``melanoma``; "Disorders Related to Drug Use" is
   F10-F19, alcohol included, ``substance_use_disorders`` (not overdoses);
   "Neural Tube Defects" is Q00-Q07, every nervous-system malformation,
   ``nervous_system_malformations`` (data-review-claude Fix 1); and so on (
``CAUSE_TREE``; the ``cause`` description gives every OASIS
   label that differs).
6. **Demographics, cell codes, the no-population mask** as in the pilot
   (helper decisions 2, 4 and 7): ``race_unknown`` = all minus the seven race
   groups (deaths only); rate codes become NULL with a ``null_meaning`` worded
   from the codes present; rates NULL where the population is 0.
7. **Pinned probe values**: Georgia 2024 all causes 96,886 deaths, crude
   864.7, age-adjusted 762.2, and Cobb 4,952 (the pilot's,
   ``_rate_topic.ALL_CAUSES_DEATH_PINS``); Georgia 2024 cancers, covid_19 and
   poisoning; the race-series breaks quoted in ``limitations`` (the
   all-causes rows, identical to the pilot's:
   ``_rate_topic.RACE_BREAK_DEATH_PINS``); and the deaths in none of the 15
   groups that ``limitations`` quotes.
8. **``cause`` declares its 84 values** (``CauseList.valid_values``): the
   emitter infers an enum only up to 20 values.
9. **Dementia coding shift, 2014-2016, caveated** (decided by Shane
   2026-10-28; data-review-claude Judgment Call 1): alzheimers_disease rose
   from 2,042 (2013) to 4,017 (2016) while
   other_mental_and_behavioral_disorders, mostly unspecified dementia, fell
   from 4,626 to 2,716, their sum nearly flat; the mental and nervous-system
   groups shift with them (4,925 to 3,062; 3,888 to 6,694). One sentence
   after Data Talk's cut, the figures pinned (``DEMENTIA_COUNTERPART``).
   Then the second move, 2014-2025 (Shane, 2026-10-29): deaths also moved
   into senile degeneration of the brain (G31.1, 5 deaths in 2013, 3,947 in
   2025), so other_nervous_system_diseases rose from 1,215 to 5,849 while
   Alzheimer's age-adjusted rate fell from 47.8 (2018) to 30.9 (2025)
   (``rt.dementia_second_move_sentence``; ``SENILE_HOLDER``, pinned).
10. **Race rows where race or ethnicity is mostly unknown** (Shane,
   2026-10-29, decision 3, every OASIS topic with race rows), as the pilot
   (its decision 11): where race_unknown is more than 20% of a county-year's
   deaths (cause ``all``), each race group's deaths and both rates are NULL
   on every cause of that county-year (``_hospital.mask_unknown_race``;
   manifest note ``unknown_race_masked_place_years``). The rows, their
   population and the all, sex and race_unknown rows stay; Georgia is never
   masked (52 county-years, 2000-2006, the pilot's: ``all`` is every death).
   Applied after the pins and the no-population proof; ``served_facts``
   after it. The hierarchy, race-group and county sums leave the masked
   rows out, ``race_group_counties_bounded_by_georgia`` bounds them, and two
   checks hold the mask both ways.

Reading: bronze is gzipped JSON API responses, which ``read_bronze_file``
does not read. Each response goes through the shared decoder (``_dtt.decode``),
which raises unless the value count is exactly rows x measures. Rows per
response are on the manifest (``files_processed``), and every decoded row
not carried to gold is recorded as filtered with its reason.

Memory: one response is decoded at a time and each year is finished (codes
counted, crude rate proved, harmonized, collision-guarded, deduplicated,
geography nulled) before the next is read (``_rate_topic.build_gold``), so
the run holds one copy of the gold frame; it is exported a year at a time
(``_rate_topic.export_by_year``: ``export_to_parquet`` sorts the frame it
gets).

Dedup tie-break: a documented no-op. Each (year, place, group, cause) is
built once; ``sort_col`` = ``num_deaths`` would keep the published count if a
key ever repeated, and the collision guard runs first.

§4b masks: the helper's no-population mask (decision 6) and the race mask
(decision 10, a quality mask like OASIS's own 20% rule). Otherwise
counts are whole numbers >= 0, rates >= 0 and the crude rate is exactly
deaths / population x 100,000 wherever published. Extreme-but-conceivable
values are preserved as published (manifest note ``prose_facts``).

Quality checks authored (§15b): the pilot's (crude rate = deaths /
population x 100,000; rates NULL on 1-4 deaths; zero deaths -> rates 0 where
published; no rate where the population is 0; race_unknown has no
population or rate; population present and the same on every cause; race
groups, sexes and their populations add to all; counties add to Georgia;
full grid of 160 places x 11 groups x 84 causes every year; covid_19 0
before 2020; tract_geoid NULL; year >= 2000) without the residual's, plus the
hierarchy (``_rate_topic.cause_hierarchy_checks``): no group's listed causes
add to more than it, the four complete groups add exactly, and the 15 groups
add to no more than all. The race mask both ways (no race group's figure in
a masked county-year, deaths NULL nowhere else); the sums of deaths leave the
masked rows out, and the race groups' county deaths are bounded by Georgia's.

Usage:
    uv run python -m src.etl.health.oasis.deaths_by_cause_detailed.transform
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

TOPIC = "deaths_by_cause_detailed"
BRONZE_DIR = rt.OASIS_ROOT / "dtt_mortality"
GOLD_DIR = Path("data/gold/health/deaths_by_cause_detailed")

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

# =============================================================================
# 2. The OASIS Detailed cause list (OASIS label -> gold code), by group
# =============================================================================

CAUSE_SOURCE = "OASIS Detailed Causes"
TOTAL_LABEL = "All Causes"

# The page's list (config/data/causes.json, "OASIS Detailed Causes"), in its
# order: each group's first entry is the group itself, the rest are the
# causes it contains. ICD-10 codes from DefMort.html (OASIS's definitions).
# A code follows OASIS's label unless the label misleads (decision 5).
CAUSE_TREE: dict[str, list[tuple[str, str]]] = {
    "Infectious and Parasitic Diseases": [
        ("Infectious and Parasitic Diseases", "infectious_and_parasitic_diseases"),
        ("Blood Poisoning", "septicemia"),
        ("HIV/AIDS", "hiv_disease"),
        ("TB", "tuberculosis"),
        ("Meningitis", "meningococcal_infection"),
        ("COVID-19", "covid_19"),
    ],
    "Cancers": [
        ("Cancers", "cancers"),
        ("Oral Cancer", "oral_cancer"),
        ("Throat Cancer", "esophageal_cancer"),
        ("Stomach Cancer", "stomach_cancer"),
        ("Colon Cancer", "colorectal_cancer"),
        ("Liver Cancer", "liver_cancer"),
        ("Pancreatic Cancer", "pancreatic_cancer"),
        ("Lung Cancer", "lung_cancer"),
        ("Skin Cancer", "melanoma"),
        ("Breast Cancer", "breast_cancer"),
        ("Cervical Cancer", "cervical_cancer"),
        ("Uterine Cancer", "uterine_cancer"),
        ("Ovarian Cancer", "ovarian_cancer"),
        ("Prostate Cancer", "prostate_cancer"),
        ("Testicular Cancer", "testicular_cancer"),
        ("Bladder Cancer", "bladder_cancer"),
        ("Kidney Cancer", "kidney_cancer"),
        ("Brain Cancer", "brain_cancer"),
        ("Lymph Cancer (Hodgkin's Disease)", "hodgkin_lymphoma"),
        ("Leukemia", "leukemia"),
    ],
    "Blood Diseases (Anemias)": [
        ("Blood Diseases (Anemias)", "anemias"),
        ("Sickle Cell Anemia", "sickle_cell_anemia"),
    ],
    "Endocrine, Nutritional and Metabolic Diseases": [
        (
            "Endocrine, Nutritional and Metabolic Diseases",
            "endocrine_nutritional_and_metabolic_diseases",
        ),
        ("Diabetes", "diabetes"),
        (
            "All other Endocrine, Nutritional and Metabolic Diseases",
            "other_endocrine_nutritional_and_metabolic_diseases",
        ),
    ],
    "Mental and Behavioral Disorders": [
        ("Mental and Behavioral Disorders", "mental_and_behavioral_disorders"),
        ("Disorders Related to Drug Use", "substance_use_disorders"),
        (
            "All other Mental and Behavioral Disorders",
            "other_mental_and_behavioral_disorders",
        ),
    ],
    "Nervous System Diseases": [
        ("Nervous System Diseases", "nervous_system_diseases"),
        ("Alzheimer's Disease", "alzheimers_disease"),
        ("Parkinson's Disease", "parkinsons_disease"),
        ("All other Diseases of the Nervous System", "other_nervous_system_diseases"),
    ],
    "Major Cardiovascular Diseases": [
        ("Major Cardiovascular Diseases", "major_cardiovascular_diseases"),
        ("High Blood Pressure (Hypertension)", "hypertension"),
        ("Rheumatic Fever and Heart Diseases", "rheumatic_heart_disease"),
        ("Hypertensive Heart Disease", "hypertensive_heart_disease"),
        ("Obstructive Heart Disease (incl. Heart Attack)", "ischemic_heart_disease"),
        ("Stroke", "stroke"),
        ("Hardening of the Arteries", "atherosclerosis"),
        ("Aortic Aneurysm and Dissection", "aortic_aneurysm_and_dissection"),
        (
            "Hypertensive Heart and Chronic Kidney Disease",
            "hypertensive_heart_and_chronic_kidney_disease",
        ),
        ("All other Other Diseases of Circulatory System", "other_arterial_diseases"),
    ],
    "Respiratory Diseases": [
        ("Respiratory Diseases", "respiratory_diseases"),
        ("Flu", "influenza"),
        ("Pneumonia", "pneumonia"),
        ("Bronchitis", "bronchitis"),
        ("Emphysema", "emphysema"),
        ("Asthma", "asthma"),
        (
            "All other Chronic Lower Respiratory Diseases",
            "other_chronic_lower_respiratory_diseases",
        ),
    ],
    "Digestive System Diseases": [
        ("Digestive System Diseases", "digestive_diseases"),
        ("Alcoholic Liver Disease", "alcoholic_liver_disease"),
        (
            "All other Chronic Liver Disease and Cirrhosis",
            "other_chronic_liver_disease_and_cirrhosis",
        ),
    ],
    "Reproductive and Urinary System Diseases": [
        ("Reproductive and Urinary System Diseases", "genitourinary_diseases"),
        ("Kidney Diseases", "kidney_diseases"),
        ("Kidney Infections", "kidney_infections"),
        (
            "All other Diseases of the Genitourinary System",
            "other_genitourinary_diseases",
        ),
    ],
    "Bone and Muscle Diseases": [
        ("Bone and Muscle Diseases", "musculoskeletal_diseases"),
    ],
    "Fetal and Infant Conditions": [
        ("Fetal and Infant Conditions", "perinatal_conditions"),
        ("Prematurity", "prematurity_and_low_birth_weight"),
        ("Lack of Oxygen to the Fetus", "lack_of_oxygen_to_the_fetus"),
        ("Respiratory Distress Syndrome", "respiratory_distress_syndrome"),
        ("Birth-Related Infections", "perinatal_infections"),
    ],
    "Birth Defects": [
        ("Birth Defects", "birth_defects"),
        ("Neural Tube Defects", "nervous_system_malformations"),
    ],
    "SIDS": [
        ("SIDS", "sids"),
    ],
    "External Causes": [
        ("External Causes", "external_causes"),
        ("Motor Vehicle Crashes (MVC)", "motor_vehicle_crashes"),
        ("Falls", "falls"),
        ("Accidental Shooting", "accidental_shooting"),
        ("Drowning", "drowning"),
        ("Fire and Smoke Exposure", "fire_and_smoke_exposure"),
        ("Poisoning", "unintentional_poisoning"),
        ("Suffocation", "suffocation"),
        ("All Other Unintentional Injury", "other_unintentional_injuries"),
        ("Intentional Self-Harm (Suicide)", "suicide"),
        ("Assault (Homicide)", "homicide"),
        ("Legal Intervention", "legal_intervention"),
    ],
}
# Groups whose listed causes cover the whole group (the "all other" cause is
# the rest of the chapter, per DefMort.html): they add up exactly.
COMPLETE_GROUPS = (
    "endocrine_nutritional_and_metabolic_diseases",
    "mental_and_behavioral_disorders",
    "nervous_system_diseases",
    "genitourinary_diseases",
)

CAUSES = rt.CauseList.nested(
    CAUSE_SOURCE,
    "detailed",
    TOTAL_LABEL,
    CAUSE_TREE,
    complete_groups=COMPLETE_GROUPS,
)
DETAILED_CAUSES = CAUSES.codes  # OASIS label -> gold code, "all" first
# Group code -> the codes of the causes listed under it (empty for the two
# groups with none: musculoskeletal_diseases and sids).
GROUPS: dict[str, list[str]] = {g: list(c) for g, c in CAUSES.groups.items()}
NUM_GROUPS = len(GROUPS)  # 15
NUM_CHILDREN = len(CAUSES.listed_codes)  # 68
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
ROWS_PER_YEAR = NUM_PLACES * len(rt.DEMOGRAPHICS) * len(DETAILED_CAUSES)


# Dementia coding shift (decision 9): unspecified dementia is in
# other_mental_and_behavioral_disorders, and the groups follow. Georgia deaths
# in rt.DEMENTIA_SHIFT_YEARS (2013, 2016), quoted in limitations.
DEMENTIA_COUNTERPART = {
    "other_mental_and_behavioral_disorders": (4_626, 2_716),
    "mental_and_behavioral_disorders": (4_925, 3_062),
    "nervous_system_diseases": (3_888, 6_694),
}
# The second dementia move (rt.dementia_second_move_sentence): senile
# degeneration of the brain (G31.1) is in other_nervous_system_diseases,
# inside nervous_system_diseases; its Georgia deaths in
# rt.DEMENTIA_SECOND_MOVE_YEARS (2013, 2025).
SENILE_HOLDER = {"other_nervous_system_diseases": (1_215, 5_849)}

# The catalog's all-cause probes (the pilot's: all causes is every death, the
# same in all three lists), Detailed causes the prose names, the race-series
# breaks and the dementia caveat. A re-pull that moves one stops the run.
# Rates compare at OASIS's 0.1.
PINS = [
    *rt.ALL_CAUSES_DEATH_PINS,
    rt.state_pin(2024, "all", "cancers", **{COUNT: 18_852}),
    rt.state_pin(2024, "all", "covid_19", **{COUNT: 888}),
    rt.state_pin(2021, "all", "covid_19", **{COUNT: 15_790}),
    rt.state_pin(2021, "all", "infectious_and_parasitic_diseases", **{COUNT: 18_446}),
    rt.state_pin(2024, "all", "unintentional_poisoning", **{COUNT: 1_944}),
    *rt.RACE_BREAK_DEATH_PINS,
    *rt.dementia_shift_pins(DEMENTIA_COUNTERPART),
    *rt.dementia_second_move_pins(SENILE_HOLDER),
]
STABLE_FROM = rt.RACE_BREAKS_STABLE_FROM

# Decision 10: the race mask's share is on all causes; it NULLs the race
# groups' deaths and both rates on every cause.
EVENT = "deaths"
RACE_MASK_COLUMNS = [KEY_METRIC, CRUDE, COUNT]
RACE_MASK_TOTAL = "cause = 'all'"

# Georgia's deaths in none of the 15 groups (all minus the groups), quoted in
# limitations: one-year spikes against the years around them (pinned).
UNGROUPED_SPIKES = {2008: 5_034, 2012: 4_646, 2015: 4_551}
UNGROUPED_AROUND = {2007: 2_872, 2009: 3_278, 2011: 3_032, 2013: 3_227, 2016: 2_488}

# =============================================================================
# 4. Pipeline steps
# =============================================================================


def check_cause_tree() -> dict[str, list[str]]:
    """The page's Detailed list must be ``CAUSE_TREE`` exactly (groups, members,
    order; ``rt.check_page_cause_tree``), with its 15 groups and 68 causes.
    Returns the hierarchy as OASIS labels, for the manifest."""
    served = rt.check_page_cause_tree(RATE_TOPIC)
    if (NUM_GROUPS, NUM_CHILDREN) != (15, 68):
        raise ValueError(f"{NUM_GROUPS} groups / {NUM_CHILDREN} causes, not 15 / 68")
    return served


def build_gold(
    manifest: TransformManifest, years: tuple[int, ...]
) -> tuple[pl.DataFrame, dict[str, dict[str, int]]]:
    """The cause tree checked, then every year read and finished one at a time
    (``rt.build_gold``; the helper's summary-row check also proves OASIS's
    Selected Causes Total = the sum of the selected listed causes on every
    response). Returns gold and the code totals."""
    manifest.add_note("cause_hierarchy_oasis_labels", check_cause_tree())
    manifest.add_note("cause_groups", GROUPS)
    return rt.build_gold(RATE_TOPIC, years, manifest)


def facts(gold: pl.DataFrame, manifest: TransformManifest) -> dict:
    """Data-derived figures the prose quotes, checked and put on the manifest."""
    rt.assert_pins(gold, PINS, MEASURES)
    state_all = gold.filter(
        pl.col("county_fips").is_null() & (pl.col("demographic") == "all")
    )

    # Deaths in none of the 15 groups (Georgia): all minus the groups.
    ungrouped = (
        state_all.group_by("year")
        .agg(
            total=pl.col(COUNT).filter(pl.col("cause") == "all").first(),
            groups=pl.col(COUNT).filter(pl.col("cause").is_in(list(GROUPS))).sum(),
        )
        .with_columns(ungrouped=pl.col("total") - pl.col("groups"))
        .sort("year")
    )
    values = dict(zip(ungrouped["year"], ungrouped["ungrouped"], strict=True))
    for year, want in (UNGROUPED_SPIKES | UNGROUPED_AROUND).items():
        if values[year] != want:
            raise ValueError(
                f"Georgia {year}: {values[year]} deaths in no group, documented "
                f"{want}: update UNGROUPED_SPIKES / UNGROUPED_AROUND and the prose."
            )
    # Share of each group's deaths its listed causes cover (Georgia, all years).
    coverage = {}
    for group, children in GROUPS.items():
        if not children:
            continue
        g = state_all.filter(pl.col("cause") == group)[COUNT].sum()
        c = state_all.filter(pl.col("cause").is_in(children))[COUNT].sum()
        coverage[group] = round(c / g, 4)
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
    out = {
        "ungrouped_min": int(ungrouped["ungrouped"].min()),
        "ungrouped_max": int(ungrouped["ungrouped"].max()),
        "ungrouped_by_year": {str(y): int(v) for y, v in values.items()},
        "listed_share_of_group_georgia_all_years": coverage,
        "no_population_masked": masked,
        "no_population_masked_by_demographic": dict(
            sorted(no_pop.group_by("demographic").len().iter_rows())
        ),
        **rt.race_break_death_facts(gold),
    }
    manifest.add_note("prose_facts", out)
    return out


def mask_race(gold: pl.DataFrame, manifest: TransformManifest) -> tuple:
    """Decision 10 on the finished gold: the share on all causes."""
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

TITLE = "Deaths by Cause (OASIS Detailed Causes, Nested)"
SUMMARY = (
    "Age-adjusted and crude death rates and deaths by OASIS detailed cause "
    "(15 cause groups and the causes within them), race and ethnicity, and "
    f"sex, Georgia and its counties, {YEARS_TEXT} (DPH OASIS)."
)
SOURCE_URL = "https://oasis.state.ga.us/dtt/mortality"
DEFINITIONS_URL = "https://oasis.state.ga.us/dtt/content/DefMort.html"

# What each code covers, given in the cause description where the code alone
# is not enough: the OASIS label where it differs, ICD-10 codes where they
# matter (DefMort.html).
CAUSE_GLOSS = {
    "infectious_and_parasitic_diseases": "A00-B99, and COVID-19 from 2020",
    "septicemia": "OASIS: Blood Poisoning",
    "hiv_disease": "OASIS: HIV/AIDS",
    "tuberculosis": "OASIS: TB",
    "meningococcal_infection": (
        "OASIS: Meningitis, but its codes are A39 only; bacterial and other "
        "meningitis (G00-G03) is in other_nervous_system_diseases, and viral "
        "meningitis (A87) in infectious_and_parasitic_diseases with no listed "
        "cause"
    ),
    "cancers": "malignant neoplasms, C00-C97",
    "oral_cancer": "lip, oral cavity and pharynx",
    "esophageal_cancer": "OASIS: Throat Cancer, C15",
    "colorectal_cancer": "OASIS: Colon Cancer; colon, rectum and anus",
    "lung_cancer": "trachea, bronchus and lung",
    "melanoma": "OASIS: Skin Cancer, C43 only",
    "uterine_cancer": "corpus uteri and uterus, part unspecified",
    "kidney_cancer": "kidney and renal pelvis",
    "brain_cancer": "brain, meninges and central nervous system",
    "hodgkin_lymphoma": (
        "OASIS: Lymph Cancer (Hodgkin's Disease), C81 only; no non-Hodgkin lymphoma"
    ),
    "anemias": "OASIS: Blood Diseases (Anemias), D50-D64",
    "sickle_cell_anemia": (
        "D57.0-D57.3, D57.8 and D58.2: sickle-cell disease and sickle-cell trait"
    ),
    "other_endocrine_nutritional_and_metabolic_diseases": "OASIS: All other ...",
    "substance_use_disorders": (
        "OASIS: Disorders Related to Drug Use, F10-F19: mental and behavioral "
        "disorders due to alcohol and other drug use, not overdoses"
    ),
    "other_mental_and_behavioral_disorders": (
        "OASIS: All other ..., including vascular and unspecified dementia"
    ),
    "other_nervous_system_diseases": "OASIS: All other ...",
    "major_cardiovascular_diseases": "I00-I78",
    "hypertension": "OASIS: High Blood Pressure (Hypertension), I10, I12 and I1A.0",
    "rheumatic_heart_disease": "OASIS: Rheumatic Fever and Heart Diseases, I00-I09",
    "hypertensive_heart_disease": "I11",
    "ischemic_heart_disease": (
        "OASIS: Obstructive Heart Disease (incl. Heart Attack), I20-I25, "
        "including heart attacks"
    ),
    "stroke": "I60-I69",
    "atherosclerosis": "OASIS: Hardening of the Arteries, I70",
    "hypertensive_heart_and_chronic_kidney_disease": "I13",
    "other_arterial_diseases": (
        "OASIS: All other Other Diseases of Circulatory System, I72-I78"
    ),
    "influenza": "OASIS: Flu",
    "bronchitis": (
        "J40-J42: chronic and unspecified bronchitis; acute bronchitis "
        "(J20-J21) is only in respiratory_diseases"
    ),
    "other_chronic_lower_respiratory_diseases": (
        "OASIS: All other Chronic Lower Respiratory Diseases, J44 and J47"
    ),
    "digestive_diseases": "OASIS: Digestive System Diseases, K00-K93",
    "other_chronic_liver_disease_and_cirrhosis": "OASIS: All other ..., K73-K74",
    "genitourinary_diseases": (
        "OASIS: Reproductive and Urinary System Diseases, N00-N99"
    ),
    "other_genitourinary_diseases": "OASIS: All other ...",
    "musculoskeletal_diseases": "OASIS: Bone and Muscle Diseases, M00-M99",
    "perinatal_conditions": "OASIS: Fetal and Infant Conditions, P00-P96",
    "prematurity_and_low_birth_weight": "OASIS: Prematurity, P07",
    "perinatal_infections": "OASIS: Birth-Related Infections, P35-P39",
    "birth_defects": "Q00-Q99",
    "nervous_system_malformations": (
        "OASIS: Neural Tube Defects, but its codes are Q00-Q07: every congenital "
        "malformation of the nervous system (spina bifida, anencephaly and "
        "encephalocele, and also microcephaly, hydrocephalus and other brain and "
        "spinal cord malformations)"
    ),
    "sids": "sudden infant death syndrome, R95",
    "external_causes": (
        "injuries of every intent, V00-Y97, including undetermined intent and "
        "complications of medical care"
    ),
    "motor_vehicle_crashes": "OASIS: Motor Vehicle Crashes (MVC)",
    "unintentional_poisoning": (
        "OASIS: Poisoning, X40-X49: unintentional poisoning, mostly drug overdoses"
    ),
    "other_unintentional_injuries": "OASIS: All Other Unintentional Injury",
    "suicide": "intentional self-harm",
    "homicide": "assault",
}


def description_text() -> str:
    return (
        "Deaths of Georgia residents by underlying cause, OASIS detailed causes, "
        f"nested: Georgia DPH OASIS's Detailed list of {NUM_GROUPS} cause groups "
        "(ICD-10 chapters such as cancers or major cardiovascular diseases) and "
        f"the {NUM_CHILDREN} specific causes listed within them, plus the "
        "all-causes total. Groups contain their causes, so causes never add up. "
        f"Georgia and each of its 159 counties, {YEARS_TEXT}, overall, by race "
        "and ethnicity and by sex: the age-adjusted death rate per 100,000 (key "
        "metric), the crude death rate per 100,000, the number of deaths and the "
        "population. Use it to look up one cause, such as lung cancer, stroke, "
        "falls, unintentional poisoning or substance use disorders. To rank "
        "leading causes use the NCHS rankable list "
        "(deaths_by_cause_nchs_rankable) or Georgia's rankable list "
        "(deaths_by_cause_georgia_rankable), whose categories do not overlap; "
        "all three count the same deaths, so never add across them."
    )


def limitations_text(f: dict) -> str:
    """Topic sentences first: Data Talk reads the start (a 500-character cut)."""
    without = f["nonzero_rows_without_rate"] / f["nonzero_rows"]
    complete = ", ".join(COMPLETE_GROUPS)
    alz_before, alz_after = rt.DEMENTIA_SHIFT_ALZHEIMERS
    om_before, om_after = DEMENTIA_COUNTERPART["other_mental_and_behavioral_disorders"]
    ((senile_holder, senile_deaths),) = SENILE_HOLDER.items()
    mental = DEMENTIA_COUNTERPART["mental_and_behavioral_disorders"]
    nervous = DEMENTIA_COUNTERPART["nervous_system_diseases"]
    spikes = ", ".join(f"{y} ({v:,})" for y, v in UNGROUPED_SPIKES.items())
    return (
        "Deaths by OASIS detailed cause (nested) and county of residence. Causes "
        f"nest: each of the {NUM_GROUPS} groups contains the causes listed in it "
        "and all is every death, so never add causes together. The NCHS and "
        "Georgia rankable topics count the same deaths: never add across them. "
        "OASIS withholds rates on 1-4 deaths (NULL). race_unknown is our count, "
        f"with no rate. {race_mask_lead(f)}; small groups' series break before "
        f"{STABLE_FROM}, not trends. "
        f"{rt.AGE_ADJUSTED_SENTENCE} {fitted(rt.SUPPRESSION_SENTENCE, SMALL_CELL)} "
        f"{no_population_sentence(f)} {without:.0%} of rows with at least one "
        "death have no age-adjusted rate, mostly 1-4 deaths in small counties, "
        "small groups and rare causes. Within a group the listed causes never "
        "overlap but need not add up to it: they do exactly only in "
        f"{complete}; elsewhere the rest of the group is in no listed cause "
        "(heart failure in major_cardiovascular_diseases, undetermined-intent "
        "injuries and complications of medical care in external_causes). The "
        f"{NUM_GROUPS} groups never overlap either, and some deaths are in none "
        "of them (ill-defined and unknown causes, skin diseases, pregnancy, "
        "diseases of veins, in situ and benign neoplasms): "
        f"{f['ungrouped_min']:,} to {f['ungrouped_max']:,} of Georgia's deaths a "
        f"year, {YEARS_TEXT}. That number jumps for one year in {spikes}, against "
        "about 2,500 to 3,300 in the years around them, probably deaths whose "
        "cause was still pending or unknown (our reading); the NCHS and Georgia "
        "rankable topics' all_other_causes jump with it. OASIS's labels are kept "
        "in the "
        "cause description, but some codes say what the label hides: "
        "meningococcal_infection is OASIS's Meningitis (A39 only); "
        "nervous_system_malformations is OASIS's Neural Tube Defects (Q00-Q07, "
        "every malformation of the nervous system, not only neural tube "
        "defects); "
        "substance_use_disorders (OASIS: Disorders Related to Drug Use) counts "
        "deaths from alcohol and drug use disorders, not overdoses, which are in "
        "unintentional_poisoning, suicide and homicide or, when the intent is "
        "undetermined, only in external_causes; covid_19 is 0 before "
        "2020 and counted inside infectious_and_parasitic_diseases. "
        f"{rt.dementia_shift_lead()}, while other_mental_and_behavioral_disorders, "
        f"mostly unspecified dementia, fell from {om_before:,} to {om_after:,}, so "
        f"their sum barely changed ({alz_before + om_before:,} and "
        f"{alz_after + om_after:,}); their groups shift with them "
        f"(mental_and_behavioral_disorders {mental[0]:,} to {mental[1]:,}, "
        f"nervous_system_diseases {nervous[0]:,} to {nervous[1]:,}), so don't "
        "read these series across 2014-2016 as trends. "
        f"{rt.dementia_second_move_sentence(senile_holder, senile_deaths)} "
        f"{race_prose(f)} {rt.POPULATION_SENTENCE} "
        "Deaths are placed by county of residence as OASIS geocodes it, so "
        "about 4% land in a different county than in the federal NCHS files. "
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
    """Decision 10 in a clause, inside Data Talk's cut (no full stop)."""
    m = f["race_mask"]
    return (
        f"Race groups are NULL in {m['place_years']} county-years "
        f"({year_runs(m['place_years_by_year'])}) with over 20% unknown race "
        "or ethnicity"
    )


def race_mask_sentence(f: dict) -> str:
    """Decision 10 (after the cut): the shared sentence and its figures."""
    m = f["race_mask"]
    return (
        f"{rt.UNKNOWN_RACE_SENTENCE.format(events=EVENT)} It applies to "
        f"{m['place_years']:,} county-years ({m['counties']} counties, "
        f"{year_runs(m['place_years_by_year'])}, never Georgia), on every "
        "cause: in those years a race group's county deaths can add up to less "
        "than Georgia's race row, which counts every county."
    )


# The helper's race sentence says the race groups add up to all: true wherever
# the race mask leaves them (decision 10).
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
    "Look up one cause or group in a place and year, or follow it over time, "
    f"with {KEY_METRIC}: it removes differences in age mix, and never adds or "
    "averages across rows. Causes nest, so never sum num_deaths or "
    f"{POPULATION} across causes; for one cause, combine places or groups by "
    f"adding the counts of the rows that have one: SUM({COUNT}) * 100000 / "
    f"SUM({POPULATION}) over rows where {COUNT} is not NULL is their crude "
    f"death rate (pooled_rates), which equals {CRUDE} wherever OASIS "
    "publishes that rate. Never compute it for a single row: where OASIS "
    "withholds a rate (1-4 deaths), that would rebuild what OASIS withholds. "
    "Race rows the race mask NULLs (county-years with over 20% of deaths of "
    "unknown race or ethnicity) are left out of both sums, so a race group "
    "pooled over counties in those years is not Georgia's: use Georgia's own "
    "row. "
    "Compare causes only within one level: the 15 groups with each other, or "
    "the causes listed in one group; for leading causes use "
    "deaths_by_cause_nchs_rankable or deaths_by_cause_georgia_rankable. Pin "
    "demographic = 'all' and cause = 'all' for totals. Those two topics count "
    "the same deaths: never add figures across them. Read directly with DuckDB "
    "over Parquet."
)


def cause_description() -> str:
    """Every value, with the hierarchy: each group, then the causes in it."""

    def _value(code: str) -> str:
        return f"{code} ({CAUSE_GLOSS[code]})" if code in CAUSE_GLOSS else code

    groups = "; ".join(
        (
            f"{_value(group)} contains {', '.join(_value(c) for c in children)}"
            if children
            else f"{_value(group)} (no causes listed in it)"
        )
        for group, children in GROUPS.items()
    )
    return (
        "Underlying cause of death in OASIS's Detailed list, nested: all (every "
        f"death, OASIS's All Causes), then {NUM_GROUPS} groups, each containing "
        f"the causes listed after it ({NUM_CHILDREN} in all). {groups}. A "
        "group's listed causes never overlap and never add to more than the "
        "group; they add up to it exactly only in "
        f"{', '.join(COMPLETE_GROUPS)}. The groups never overlap and add to no "
        "more than all (some deaths are in none of them). Never sum across "
        f"causes. ICD-10 codes of each: {DEFINITIONS_URL}."
    )


def column_specs(codes: dict[str, dict[str, int]], f: dict) -> list[dict]:
    """The columns, in STANDARD_COLUMNS order (minus detail_level)."""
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
            # 84 values: above the emitter's 20-value inference, so authored
            # (it declares the `all` total consumers pin).
            "validValues": CAUSES.valid_values,
            "short_description": "OASIS detailed cause of death (nested)",
            "description": cause_description(),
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
                residual=None,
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
                residual=None,
                event="deaths",
                no_population=f["no_population_rows"],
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
                "2024, all causes: 864.7."
            ),
        },
        {
            "name": COUNT,
            "type": "int64",
            "unit": "count",
            "null_meaning": race_masked,
            "description": (
                "Deaths of residents of the place and group whose underlying "
                "cause is in the cause or group. OASIS publishes every count, "
                "however small; NULL only by the race mask. A group's count "
                "includes its listed "
                "causes, so never sum across causes. race_unknown is our "
                "subtraction from OASIS's counts. Georgia 2024, all causes: "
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
    """Decision 10 keeps the race groups' county deaths tested: per race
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
            for check in rt.cause_hierarchy_checks(CAUSES, MEASURES, "deaths")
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
                f"groups x {len(DETAILED_CAUSES)} causes = {ROWS_PER_YEAR:,} rows."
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
CUT_NEEDLES = [
    "never add causes together",
    "1-4 deaths",
    "20% unknown race",
    "not trends",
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
            f"{rt.SOURCE}, Mortality (OASIS Detailed Causes); {rt.POPULATION_SOURCE}"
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
                    "Causes nest: each of the 15 groups contains the causes "
                    "listed in it and all contains every death, so deaths "
                    "summed across causes count the same deaths more than once; "
                    f"{POPULATION} is the place and group's whole population, "
                    "repeated on every cause row."
                ),
            }
        ],
        pooled_rates=[{"column": CRUDE, "numerator": COUNT, "denominator": POPULATION}],
        search_aliases={
            "en": [
                "cause of death",
                "mortality by cause",
                "death rates by cause",
                "people dying",
                "lung cancer deaths",
                "heart disease deaths",
                "stroke deaths",
                "diabetes deaths",
                "COVID-19 deaths",
                "substance use deaths",
            ],
            "es": [
                "causa de muerte",
                "causas de muerte",
                "mortalidad por causa",
                "defunciones por causa",
                "muertes por cáncer",
                "enfermedad del corazón",
                "derrame cerebral",
                "muertes por diabetes",
                "muertes por COVID-19",
                "enfermedades infecciosas",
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
    # Decision 10, after the pins and the no-population proof (they read the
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
